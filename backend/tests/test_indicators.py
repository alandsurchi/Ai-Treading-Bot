from app.technical_analysis.indicators import rsi, sma


def test_sma_basic():
    values = [1, 2, 3, 4, 5]
    assert sma(values, 3) == 4.0


def test_rsi_flat():
    values = [100.0] * 20
    assert rsi(values, 14) == 50.0
