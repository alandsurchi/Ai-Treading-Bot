from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import mean
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_models.ollama_client import ollama_client
from app.core.config import settings
from app.knowledge_base.embeddings import embed_text
from app.knowledge_base.vector_store import search_embeddings
from app.market_data.constants import normalize_timeframe
from app.models.ai_memory import AIMemory
from app.models.confidence_history import ConfidenceHistory
from app.models.skill import Skill
from app.models.strategy_performance import StrategyPerformance
from app.models.trade import Trade
from app.models.trade_reflection import TradeReflection
from app.services.market_data import get_recent_candles
from app.services.skill_service import create_or_update_skill


REFLECTION_LABELS = {
    "excellent_trade",
    "good_trade",
    "acceptable_trade",
    "bad_trade",
    "late_entry",
    "early_entry",
    "revenge_trade",
    "weak_confirmation",
    "high_risk_trade",
    "emotional_trade",
    "breakout_failure",
    "trend_follow_success",
    "low_liquidity_entry",
    "fake_breakout",
    "strong_confirmation",
}


def _normalize_confidence(value: float | int | None) -> float:
    if value is None:
        return 0.0
    score = float(value)
    if 0.0 <= score <= 1.0:
        score *= 100.0
    return max(0.0, min(100.0, score))


def _safe_load_json(payload: Any) -> dict:
    if isinstance(payload, dict):
        return payload
    if not payload:
        return {}
    text = str(payload)
    start = text.find("{")
    if start == -1:
        return {}
    try:
        return json.loads(text[start:])
    except Exception:
        return {}


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for value in values:
        if value and value not in seen:
            ordered.append(value)
            seen.add(value)
    return ordered


async def _market_snapshot(db: AsyncSession, symbol: str, timeframe: str) -> dict[str, Any]:
    timeframe = normalize_timeframe(timeframe)
    candles = await get_recent_candles(
        db=db,
        symbol=symbol,
        timeframe=timeframe,
        limit=80,
    )
    return _summarize_candles(candles, timeframe)


def _summarize_candles(candles: list[Any], timeframe: str) -> dict[str, Any]:
    if not candles:
        return {"timeframe": timeframe, "available": False}

    closes = [float(c.close) for c in candles]
    highs = [float(c.high) for c in candles]
    lows = [float(c.low) for c in candles]
    last_close = closes[-1]
    first_close = closes[0]
    price_range = max(highs) - min(lows) if highs and lows else 0.0
    trend_score = 0.0
    if first_close:
        trend_score = (last_close - first_close) / first_close
    avg_volatility = mean([(h - l) / max(c, 1e-9) for h, l, c in zip(highs, lows, closes)])
    position_in_range = 0.5
    if price_range > 0:
        position_in_range = (last_close - min(lows)) / price_range
    return {
        "timeframe": timeframe,
        "available": True,
        "last_close": last_close,
        "first_close": first_close,
        "trend_score": round(trend_score, 6),
        "avg_volatility": round(avg_volatility, 6),
        "range_high": max(highs),
        "range_low": min(lows),
        "position_in_range": round(max(0.0, min(1.0, position_in_range)), 6),
        "recent_high": max(highs[-20:]) if len(highs) >= 20 else max(highs),
        "recent_low": min(lows[-20:]) if len(lows) >= 20 else min(lows),
    }


async def collect_learning_context(
    db: AsyncSession,
    *,
    symbol: str,
    timeframe: str,
    strategy: str,
    rationale: str,
) -> dict[str, Any]:
    timeframe = normalize_timeframe(timeframe)
    candles = await get_recent_candles(db, symbol=symbol, timeframe=timeframe, limit=80)
    market = _summarize_candles(candles, timeframe)

    trade_rows = await db.execute(
        select(Trade)
        .where(Trade.symbol == symbol, Trade.strategy_name == strategy)
        .order_by(Trade.opened_at.desc())
        .limit(12)
    )
    related_trades = []
    for trade in trade_rows.scalars().all():
        related_trades.append(
            {
                "id": trade.id,
                "side": trade.side,
                "status": trade.status,
                "pnl": float(trade.pnl) if trade.pnl is not None else None,
                "confidence": float(trade.confidence or 0.0),
                "opened_at": trade.opened_at.isoformat() if trade.opened_at else None,
                "closed_at": trade.closed_at.isoformat() if trade.closed_at else None,
            }
        )

    reflection_rows = await db.execute(
        select(TradeReflection, Trade)
        .join(Trade, Trade.id == TradeReflection.trade_id)
        .where(Trade.symbol == symbol)
        .order_by(TradeReflection.created_at.desc())
        .limit(6)
    )
    related_reflections = []
    for reflection, trade in reflection_rows.all():
        related_reflections.append(
            {
                "trade_id": trade.id,
                "outcome": "win" if (trade.pnl or 0) > 0 else "loss",
                "labels": reflection.quality_labels or [],
                "lesson": reflection.lesson_learned,
                "should_have_waited": reflection.should_have_waited,
            }
        )

    memory_rows = await db.execute(select(AIMemory).order_by(AIMemory.created_at.desc()).limit(12))
    related_memories: list[dict[str, Any]] = []
    for memory in memory_rows.scalars().all():
        tags = [str(tag).lower() for tag in (memory.tags or [])]
        content = memory.content or {}
        content_blob = json.dumps(content, default=str).lower()
        if symbol.lower() in tags or strategy.lower() in tags or symbol.lower() in content_blob or strategy.lower() in content_blob:
            related_memories.append(
                {
                    "memory_type": memory.memory_type,
                    "tags": memory.tags or [],
                    "content": content,
                }
            )
        if len(related_memories) >= 6:
            break

    kb_hits: list[dict[str, Any]] = []
    try:
        vector = embed_text(f"{symbol} {timeframe} {strategy} {rationale}", settings.knowledge_embedding_dim)
        hits = search_embeddings(vector, limit=5)
        for hit in hits:
            payload = hit.payload or {}
            kb_hits.append(
                {
                    "title": payload.get("title") or payload.get("skill_name") or "knowledge",
                    "snippet": (payload.get("snippet") or payload.get("summary") or "")[:300],
                    "score": getattr(hit, "score", None),
                }
            )
    except Exception:
        pass

    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "strategy": strategy,
        "rationale": rationale,
        "market": market,
        "related_trades": related_trades,
        "related_reflections": related_reflections,
        "related_memories": related_memories,
        "knowledge_hits": kb_hits,
    }


def _derive_labels(outcome: str, confidence_accuracy: float, market: dict[str, Any], payload: dict[str, Any]) -> list[str]:
    labels = list(payload.get("quality_labels") or [])
    if outcome == "win":
        labels.append("good_trade" if confidence_accuracy >= 0.55 else "acceptable_trade")
        if market.get("trend_score", 0.0) > 0:
            labels.append("trend_follow_success")
    else:
        labels.append("bad_trade")
        if market.get("avg_volatility", 0.0) > 0.008:
            labels.append("high_risk_trade")
        if market.get("position_in_range", 0.5) > 0.85:
            labels.append("late_entry")
        if market.get("position_in_range", 0.5) < 0.15:
            labels.append("early_entry")
    if payload.get("should_have_waited"):
        labels.append("weak_confirmation")
    return _unique([label for label in labels if label in REFLECTION_LABELS])


def _skill_changes_from_labels(labels: list[str]) -> list[dict[str, Any]]:
    mapping = {
        "late_entry": {"skill": "Entry Timing", "change": -3},
        "early_entry": {"skill": "Pullback Confirmation", "change": -3},
        "revenge_trade": {"skill": "Emotional Discipline", "change": -5},
        "weak_confirmation": {"skill": "Confirmation Discipline", "change": -4},
        "high_risk_trade": {"skill": "Risk Control", "change": -4},
        "emotional_trade": {"skill": "Patience", "change": -5},
        "breakout_failure": {"skill": "Breakout Confirmation", "change": -5},
        "trend_follow_success": {"skill": "Trend Continuation", "change": 3},
        "low_liquidity_entry": {"skill": "Liquidity Filter", "change": -4},
        "fake_breakout": {"skill": "Breakout Confirmation", "change": -5},
        "strong_confirmation": {"skill": "Confirmation Discipline", "change": 3},
        "excellent_trade": {"skill": "Execution Quality", "change": 4},
        "good_trade": {"skill": "Execution Quality", "change": 2},
    }
    updates: list[dict[str, Any]] = []
    for label in labels:
        if label in mapping:
            updates.append(mapping[label])
    return updates


async def _call_reflection_model(context: dict[str, Any]) -> dict[str, Any]:
    prompt = (
        "You are Apex AI's trade reflection engine. Analyze the trade using the context below and return ONLY JSON with keys: "
        "trade_id, outcome, quality_label, quality_labels, confidence_accuracy, mistakes, successful_elements, lesson_learned, future_improvement, should_have_waited, skill_updates. "
        "quality_labels must be a list from this set: excellent_trade, good_trade, acceptable_trade, bad_trade, late_entry, early_entry, revenge_trade, weak_confirmation, high_risk_trade, emotional_trade, breakout_failure, trend_follow_success, low_liquidity_entry, fake_breakout, strong_confirmation. "
        "skill_updates must be a list of objects with skill and change fields.\n\nContext:\n"
        + json.dumps(context, default=str)
    )
    models = [settings.ollama_model, "llama3.1:8b"]
    for model in models:
        try:
            response = await ollama_client.generate_json(
                model=model,
                prompt=prompt,
                system="Return valid JSON only.",
                temperature=0.0,
            )
            if response:
                return response
        except Exception:
            continue
    return {}


async def _critique_reflection(context: dict[str, Any], reflection: dict[str, Any]) -> dict[str, Any]:
    prompt = (
        "You are a strict trading critic. Review this reflection and point out mistakes, missing caution, and whether the AI should have waited. "
        "Return ONLY JSON with keys: confidence_adjustment, note, extra_mistakes, extra_labels, should_have_waited.\n\n"
        f"Context:\n{json.dumps(context, default=str)}\n\nReflection:\n{json.dumps(reflection, default=str)}"
    )
    try:
        critique = await ollama_client.generate_json(
            model="deepseek-r1:14b",
            prompt=prompt,
            system="Return valid JSON only.",
            temperature=0.0,
        )
        return critique or {}
    except Exception:
        return {}


async def analyze_closed_trade(db: AsyncSession, trade: Trade) -> TradeReflection:
    timeframe = normalize_timeframe((settings.strategy_timeframes.split(",") or ["H1"])[0])
    context = await collect_learning_context(
        db,
        symbol=trade.symbol,
        timeframe=timeframe,
        strategy=trade.strategy_name or "unknown",
        rationale=trade.reasoning or "",
    )

    context.update(
        {
            "trade": {
                "id": trade.id,
                "side": trade.side,
                "entry_price": float(trade.entry_price),
                "exit_price": float(trade.exit_price) if trade.exit_price is not None else None,
                "pnl": float(trade.pnl) if trade.pnl is not None else None,
                "confidence": float(trade.confidence or 0.0),
                "reasoning": trade.reasoning or "",
            }
        }
    )

    payload = _safe_load_json(await _call_reflection_model(context))
    critique = _safe_load_json(await _critique_reflection(context, payload))

    pnl = float(trade.pnl) if trade.pnl is not None else 0.0
    outcome = "win" if pnl > 0 else "loss" if pnl < 0 else "flat"
    realized = 100.0 if outcome == "win" else 0.0 if outcome == "loss" else 50.0
    expected = _normalize_confidence(trade.confidence)
    confidence_accuracy = payload.get("confidence_accuracy")
    if confidence_accuracy is None:
        confidence_accuracy = max(0.0, 1.0 - abs(expected - realized) / 100.0)
    confidence_accuracy = float(max(0.0, min(1.0, confidence_accuracy)))

    mistakes = _unique([
        *[str(item) for item in (payload.get("mistakes") or [])],
        *[str(item) for item in (critique.get("extra_mistakes") or [])],
    ])
    successful_elements = _unique([str(item) for item in (payload.get("successful_elements") or [])])
    if outcome == "win" and not successful_elements:
        successful_elements = ["Trade closed profitably."]

    should_have_waited = bool(payload.get("should_have_waited") or critique.get("should_have_waited"))
    quality_labels = _derive_labels(outcome, confidence_accuracy, context.get("market") or {}, payload)
    if should_have_waited and "weak_confirmation" not in quality_labels:
        quality_labels.append("weak_confirmation")
    if outcome == "win" and confidence_accuracy >= 0.7 and "excellent_trade" not in quality_labels:
        quality_labels.append("excellent_trade")

    skill_updates = payload.get("skill_updates") or _skill_changes_from_labels(quality_labels)
    if isinstance(skill_updates, list):
        normalized_skill_updates = []
        for item in skill_updates:
            if isinstance(item, dict) and item.get("skill"):
                normalized_skill_updates.append(
                    {
                        "skill": str(item["skill"]),
                        "change": int(item.get("change") or 0),
                    }
                )
        skill_updates = normalized_skill_updates
    else:
        skill_updates = []

    lesson = payload.get("lesson_learned") or payload.get("lesson") or ""
    future_improvement = payload.get("future_improvement") or ""
    if not lesson:
        lesson = "Wait for higher-quality confirmation before entering."
    if not future_improvement:
        future_improvement = "Prefer WAIT over forced execution when confirmation is weak."

    reflection = TradeReflection(
        trade_id=trade.id,
        outcome=outcome,
        quality_label=(payload.get("quality_label") or (quality_labels[0] if quality_labels else outcome)),
        quality_labels=quality_labels,
        confidence_before=float(trade.confidence or 0.0),
        confidence_after=max(0.0, min(100.0, float(trade.confidence or 0.0) + float(critique.get("confidence_adjustment") or 0.0) * 10.0)),
        confidence_accuracy=confidence_accuracy,
        market_conditions=context.get("market") or {},
        reasoning=str(payload.get("reasoning") or trade.reasoning or ""),
        successful_elements=successful_elements,
        mistakes=mistakes,
        indicators={"knowledge_hits": context.get("knowledge_hits") or [], "related_reflections": context.get("related_reflections") or []},
        pnl=pnl,
        execution_quality=payload.get("execution_quality") or critique.get("note"),
        lesson_learned=lesson,
        future_improvement=future_improvement,
        should_have_waited=should_have_waited,
        skill_updates=skill_updates,
    )

    db.add(reflection)
    await db.flush()

    memory_payload = {
        "trade_id": trade.id,
        "symbol": trade.symbol,
        "strategy": trade.strategy_name,
        "outcome": outcome,
        "quality_labels": quality_labels,
        "confidence_accuracy": confidence_accuracy,
        "market": context.get("market") or {},
        "mistakes": mistakes,
        "successful_elements": successful_elements,
        "lesson_learned": lesson,
        "future_improvement": future_improvement,
        "should_have_waited": should_have_waited,
    }
    db.add(
        AIMemory(
            memory_type="trade_reflection",
            content=memory_payload,
            tags=_unique([trade.symbol.lower(), (trade.strategy_name or "strategy").lower(), outcome, *quality_labels]),
        )
    )

    db.add(
        AIMemory(
            memory_type="skill_learning",
            content={
                "trade_id": trade.id,
                "labels": quality_labels,
                "lesson": lesson,
                "future_improvement": future_improvement,
            },
            tags=_unique([trade.symbol.lower(), (trade.strategy_name or "strategy").lower(), "skill_learning"]),
        )
    )

    for update in skill_updates:
        skill_name = update["skill"]
        delta = int(update.get("change") or 0)
        target_score = max(0.0, min(100.0, 50.0 + delta * 5.0))
        skill = await create_or_update_skill(
            db=db,
            name=skill_name,
            category="trade_learning",
            source_type="trade_reflection",
            source_path="trade_reflection",
            summary=f"{lesson} | {future_improvement}"[:1000],
            extracted_rules={
                "trade_id": trade.id,
                "outcome": outcome,
                "quality_labels": quality_labels,
                "delta": delta,
            },
            extracted_patterns=quality_labels,
            confidence_score=target_score,
            related_symbols=[trade.symbol],
            related_timeframes=[timeframe],
        )
        db.add(
            ConfidenceHistory(
                skill_id=skill.id,
                trade_id=trade.id,
                confidence=skill.confidence_score,
                explanation={
                    "skill": skill_name,
                    "delta": delta,
                    "trade_id": trade.id,
                    "outcome": outcome,
                    "labels": quality_labels,
                    "confidence_accuracy": confidence_accuracy,
                },
            )
        )

    recent_closed = await db.execute(
        select(Trade)
        .where(Trade.strategy_name == trade.strategy_name, Trade.closed_at.isnot(None))
        .order_by(Trade.closed_at.desc())
        .limit(20)
    )
    closed_rows = recent_closed.scalars().all()
    total = len(closed_rows)
    wins = sum(1 for row in closed_rows if (row.pnl or 0) > 0)
    avg_pnl = mean([float(row.pnl or 0.0) for row in closed_rows]) if closed_rows else 0.0
    strategy_metrics = {
        "symbol": trade.symbol,
        "strategy": trade.strategy_name,
        "sample_count": total,
        "win_rate": round(wins / total, 4) if total else 0.0,
        "avg_pnl": round(avg_pnl, 6),
        "quality_labels": quality_labels,
        "should_have_waited": should_have_waited,
        "confidence_accuracy": confidence_accuracy,
    }
    db.add(
        StrategyPerformance(
            strategy_name=trade.strategy_name or "unknown",
            backtest_id=None,
            metrics=strategy_metrics,
            score=round(strategy_metrics["win_rate"] * 100.0, 2),
        )
    )

    await db.commit()
    await db.refresh(reflection)
    return reflection


async def generate_daily_summary(db: AsyncSession, when: datetime | None = None) -> dict[str, Any]:
    when = when or datetime.now(timezone.utc)
    start = when.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    rows = await db.execute(
        select(Trade).where(Trade.closed_at.isnot(None), Trade.closed_at >= start, Trade.closed_at < end)
    )
    trades = rows.scalars().all()
    wins = [trade for trade in trades if (trade.pnl or 0) > 0]
    losses = [trade for trade in trades if (trade.pnl or 0) < 0]
    strategies = Counter(trade.strategy_name or "unknown" for trade in trades)
    symbols = Counter(trade.symbol for trade in trades)
    best_setup = strategies.most_common(1)[0][0] if strategies else None
    worst_symbol = symbols.most_common()[-1][0] if symbols else None
    recommendation = "Avoid entries before major session overlap; prioritize wait states." if losses else "Maintain current filters and stay selective."

    summary = {
        "date": start.date().isoformat(),
        "trades_taken": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "best_setup": best_setup,
        "biggest_mistake": "Entered with insufficient confirmation" if losses else "None",
        "improved_skill": "Trend confirmation" if wins else None,
        "degraded_skill": "Countertrend scalping" if losses else None,
        "recommendation_tomorrow": recommendation,
        "symbol_performance": dict(symbols),
        "strategy_performance": dict(strategies),
    }

    db.add(
        AIMemory(
            memory_type="daily_summary",
            content=summary,
            tags=["daily_summary", start.date().isoformat()],
        )
    )

    db.add(
        StrategyPerformance(
            strategy_name=best_setup or "daily_portfolio",
            backtest_id=None,
            metrics=summary,
            score=float(len(wins) / len(trades) * 100.0) if trades else 0.0,
        )
    )
    await db.commit()
    return summary
