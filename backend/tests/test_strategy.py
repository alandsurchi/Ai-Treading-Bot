from app.strategies.ma_rsi_strategy import StrategyConfig, evaluate_ma_rsi


def test_ma_rsi_no_data():
    config = StrategyConfig(
        fast_period=5,
        slow_period=10,
        rsi_period=14,
        rsi_overbought=70,
        rsi_oversold=30,
        min_confidence=60,
    )
    result = evaluate_ma_rsi([1, 2, 3], config)
    assert result.bias == "no_trade"
