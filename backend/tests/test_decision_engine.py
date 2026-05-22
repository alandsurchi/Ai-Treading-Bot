import pytest
from app.ai_models.decision_engine import decide
from app.strategies.ma_rsi_strategy import StrategySignal


@pytest.mark.asyncio
async def test_decision_no_trade():
    signal = StrategySignal("no_trade", 40, "No setup")
    decision = await decide(None, signal, min_confidence=60, symbol="XAUUSD", timeframe="H1")
    assert decision.action == "no_trade"

