import json
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.knowledge_base.embeddings import embed_text
from app.knowledge_base.vector_store import search_embeddings
from app.services.confidence_engine import calculate_confidence
from app.services.learning_brain import collect_learning_context
from app.strategies.ma_rsi_strategy import StrategySignal


@dataclass
class Decision:
    action: str
    confidence: int
    rationale: str


async def decide(db: AsyncSession, signal: StrategySignal, min_confidence: int, symbol: str, timeframe: str) -> Decision:
    """
    Make a trading decision based on the strategy signal.
    
    Primary: Use the technical strategy signal directly (fast, reliable).
    Optional: Try to call Ollama for AI confirmation if it's fast enough.
    Fallback: Always returns a valid decision so the bot never stalls.
    """
    # If the technical strategy already says no_trade, respect it
    if signal.bias == "no_trade":
        return Decision("no_trade", signal.confidence, signal.rationale)

    # Use the strategy signal directly — it already encodes MA + RSI logic
    action = signal.bias  # "buy" or "sell"
    confidence = signal.confidence
    rationale = signal.rationale

    # Search knowledge vector store for similar patterns to boost or reduce confidence
    knowledge_hits: list[Any] = []
    try:
        query_vec = embed_text(f"{symbol} {timeframe} {signal.rationale}", settings.knowledge_embedding_dim)
        knowledge_hits = search_embeddings(query_vec, limit=6)
        if knowledge_hits:
            # simple heuristic: if hits reference successful docs, add small boost
            confidence += 5
            rationale = f"{rationale} | Knowledge matches: {knowledge_hits[0].payload.get('title','')[:80]}"
    except Exception:
        knowledge_hits = []

    learning_context = {}
    try:
        learning_context = await collect_learning_context(
            db,
            symbol=symbol,
            timeframe=timeframe,
            strategy="ma_rsi_trend",
            rationale=signal.rationale,
        )
    except Exception:
        learning_context = {}

    # Optionally try Ollama for AI boost and reasoning (with a short timeout so it never blocks)
    ollama_result: dict[str, Any] = {}
    try:
        import asyncio
        ollama_result = await asyncio.wait_for(_ask_ollama(db, signal, symbol, timeframe), timeout=20.0)
        if ollama_result:
            # Blend: trust strategy 70%, Ollama 30%
            ai_action = ollama_result.get("action", action)
            ai_conf = int(ollama_result.get("confidence", confidence))
            if ai_action == action:
                # AI agrees — boost confidence slightly
                confidence = min(95, int(confidence * 0.7 + ai_conf * 0.3))
                rationale = f"{rationale} | AI: {ollama_result.get('rationale', '')[:120]}"
            elif ai_action == "no_trade":
                # AI disagrees — reduce confidence but still allow trade if above threshold
                confidence = max(0, confidence - 10)
                rationale = f"{rationale} | AI cautious: {ollama_result.get('rationale', '')[:80]}"
    except Exception:
        # Ollama is slow/unavailable — not a problem, use pure technical signal
        pass

    confidence_context = {
        "trend_alignment": learning_context.get("market", {}).get("trend_score", 0.35) if isinstance(learning_context, dict) else 0.35,
        "support_resistance": _support_resistance_score(learning_context, action),
        "rsi_momentum": min(1.0, max(0.0, signal.confidence / 100.0)),
        "risk_reward": _risk_reward_score(learning_context),
        "knowledge_similarity": min(1.0, len(knowledge_hits) / 5.0),
        "llm_reasoning_quality": min(1.0, float(ollama_result.get("confidence", confidence)) / 100.0) if ollama_result else 0.25,
    }

    try:
        conf_score, conf_expl = await calculate_confidence(db, symbol, "ma_rsi_trend", context=confidence_context)
        confidence = int(min(100, max(0, round(conf_score))))
        rationale = (
            f"{rationale} | ConfEngine: trend={conf_expl.get('trend_alignment',0):.2f}, "
            f"structure={conf_expl.get('support_resistance',0):.2f}, momentum={conf_expl.get('rsi_momentum',0):.2f}, "
            f"risk={conf_expl.get('risk_reward',0):.2f}, knowledge={conf_expl.get('knowledge_similarity',0):.2f}"
        )
    except Exception:
        pass

    threshold = max(min_confidence, 75)
    if confidence < threshold:
        return Decision("no_trade", confidence, f"Confidence {confidence} < min {threshold}. {rationale}")

    return Decision(action, confidence, rationale)


def _support_resistance_score(learning_context: dict[str, Any], action: str) -> float:
    market = learning_context.get("market") or {}
    position = float(market.get("position_in_range", 0.5) or 0.5)
    if action == "buy":
        return max(0.0, min(1.0, 1.0 - position))
    return max(0.0, min(1.0, position))


def _risk_reward_score(learning_context: dict[str, Any]) -> float:
    related_trades = learning_context.get("related_trades") or []
    if not related_trades:
        return 0.35
    wins = sum(1 for row in related_trades if (row.get("pnl") or 0) > 0)
    total = len(related_trades)
    return max(0.0, min(1.0, wins / total if total else 0.35))


async def _ask_ollama(db: AsyncSession, signal: StrategySignal, symbol: str, timeframe: str) -> dict | None:
    """Try Ollama with a tight timeout. Returns None on any failure."""
    from app.ai_models.ollama_client import ollama_client
    try:
        # Enrich prompt with recent knowledge and trade history
        prompt = (
            f"Trading signal for {symbol} {timeframe}: bias={signal.bias}, confidence={signal.confidence}%, "
            f"rationale={signal.rationale}.\nProvide action (buy/sell/no_trade), confidence 0-100, and short rationale.\n"
        )
        # Attach top kb hits if available
        try:
            query_vec = embed_text(f"{symbol} {timeframe} {signal.rationale}", settings.knowledge_embedding_dim)
            hits = search_embeddings(query_vec, limit=3)
            if hits:
                prompt += "\nRelated knowledge snippets:\n"
                for h in hits:
                    payload = h.payload or {}
                    prompt += f"- {payload.get('title','snippet')} ({payload.get('snippet','')[:200]})\n"
        except Exception:
            pass
        try:
            from app.services.learning_brain import collect_learning_context

            context = await collect_learning_context(db, symbol=symbol, timeframe=timeframe, strategy="ma_rsi_trend", rationale=signal.rationale)
            prompt += "\nRelated memories and trade reflections:\n"
            prompt += json.dumps({
                "related_reflections": context.get("related_reflections", [])[:3],
                "related_memories": context.get("related_memories", [])[:3],
            }, default=str)
        except Exception:
            pass
        result = await ollama_client.generate_json(
            model=settings.ollama_model,
            prompt=prompt,
            system="You are a disciplined trading analyst. Output ONLY valid JSON. Be concise.",
            temperature=settings.ollama_temperature,
        )
        if result and "action" in result:
            return result
    except Exception:
        pass
    return None
