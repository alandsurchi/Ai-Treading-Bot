from dataclasses import dataclass

from app.strategies.ma_rsi_strategy import StrategySignal
from app.core.config import settings


@dataclass
class Decision:
    action: str
    confidence: int
    rationale: str


async def decide(signal: StrategySignal, min_confidence: int, symbol: str, timeframe: str) -> Decision:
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

    # Optionally try Ollama for AI boost (with a short timeout so it never blocks)
    try:
        import asyncio
        ollama_result = await asyncio.wait_for(
            _ask_ollama(signal, symbol, timeframe),
            timeout=15.0  # 15-second max — if Ollama is slow, skip it
        )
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

    if confidence < min_confidence:
        return Decision("no_trade", confidence, f"Confidence {confidence} < min {min_confidence}. {rationale}")

    return Decision(action, confidence, rationale)


async def _ask_ollama(signal: StrategySignal, symbol: str, timeframe: str) -> dict | None:
    """Try Ollama with a tight timeout. Returns None on any failure."""
    from app.ai_models.ollama_client import ollama_client
    try:
        prompt = (
            f"Trading signal for {symbol} {timeframe}: bias={signal.bias}, "
            f"confidence={signal.confidence}%, rationale={signal.rationale}. "
            f"Should we execute? Return JSON: {{\"action\": \"buy\"|\"sell\"|\"no_trade\", "
            f"\"confidence\": 0-100, \"rationale\": \"brief reason\"}}"
        )
        result = await ollama_client.generate_json(
            model=settings.ollama_model,
            prompt=prompt,
            system="You are a trading AI. Output ONLY valid JSON. Be concise.",
        )
        if result and "action" in result:
            return result
    except Exception:
        pass
    return None
