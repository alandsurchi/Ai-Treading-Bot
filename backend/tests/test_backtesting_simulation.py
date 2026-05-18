from app.services.backtesting import _simulate_trades
from app.strategies.ma_rsi_strategy import StrategyConfig


def test_simulation_runs():
    prices = [100 + idx * 0.1 for idx in range(200)]
    config = StrategyConfig(
        fast_period=10,
        slow_period=20,
        rsi_period=14,
        rsi_overbought=70,
        rsi_oversold=30,
        min_confidence=60,
    )
    trades = _simulate_trades(prices, config)
    assert isinstance(trades, list)
