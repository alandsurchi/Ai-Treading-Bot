from __future__ import annotations

from typing import Any, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trade import Trade as TradeModel
from app.models.strategy_performance import StrategyPerformance


def _clip01(value: Any, default: float = 0.35) -> float:
    try:
        score = float(value)
    except Exception:
        return default
    if score > 1.0:
        score /= 100.0
    return max(0.0, min(1.0, score))


async def calculate_confidence(
    db: AsyncSession,
    symbol: str,
    strategy: str,
    lookback: int = 200,
    context: dict[str, Any] | None = None,
) -> Tuple[float, dict]:
    context = context or {}

    trade_stmt = (
        select(TradeModel)
        .where(
            TradeModel.symbol == symbol,
            TradeModel.strategy_name == strategy,
            TradeModel.closed_at.isnot(None),
        )
        .order_by(TradeModel.opened_at.desc())
        .limit(lookback)
    )
    trade_rows = (await db.execute(trade_stmt)).scalars().all()
    wins = sum(1 for row in trade_rows if (row.pnl or 0) > 0)
    total = len(trade_rows)
    win_rate = (wins / total) if total else 0.0

    perf_stmt = (
        select(StrategyPerformance)
        .where(StrategyPerformance.strategy_name == strategy)
        .order_by(StrategyPerformance.created_at.desc())
        .limit(5)
    )
    perf_rows = (await db.execute(perf_stmt)).scalars().all()
    perf_scores = [float(row.score or 0.0) / 100.0 for row in perf_rows]
    strategy_history = sum(perf_scores) / len(perf_scores) if perf_scores else win_rate

    trend_alignment = _clip01(context.get("trend_alignment"), default=0.35)
    support_resistance = _clip01(context.get("support_resistance"), default=0.35)
    rsi_momentum = _clip01(context.get("rsi_momentum"), default=0.35)
    risk_reward = _clip01(context.get("risk_reward"), default=0.35)
    knowledge_similarity = _clip01(context.get("knowledge_similarity"), default=0.2)
    llm_reasoning_quality = _clip01(context.get("llm_reasoning_quality"), default=0.35)

    weighted_score = (
        trend_alignment * 25.0
        + support_resistance * 20.0
        + rsi_momentum * 15.0
        + risk_reward * 15.0
        + knowledge_similarity * 15.0
        + llm_reasoning_quality * 10.0
    )

    history_bonus = strategy_history * 12.0
    final_confidence = max(0.0, min(100.0, weighted_score + history_bonus))

    explanation = {
        "win_rate": round(win_rate, 4),
        "samples": total,
        "strategy_history": round(strategy_history, 4),
        "trend_alignment": round(trend_alignment, 4),
        "support_resistance": round(support_resistance, 4),
        "rsi_momentum": round(rsi_momentum, 4),
        "risk_reward": round(risk_reward, 4),
        "knowledge_similarity": round(knowledge_similarity, 4),
        "llm_reasoning_quality": round(llm_reasoning_quality, 4),
        "reason": "Weighted confidence from trend, structure, momentum, risk, knowledge, and reasoning quality",
    }
    return final_confidence, explanation
