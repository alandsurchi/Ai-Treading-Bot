from app.services.backtesting import _metrics_from_trades


def test_metrics_with_trades():
    trades = [
        {"pnl": 10},
        {"pnl": -5},
        {"pnl": 7},
    ]
    metrics = _metrics_from_trades(trades)
    assert metrics["trade_count"] == 3
    assert metrics["win_rate"] > 0
