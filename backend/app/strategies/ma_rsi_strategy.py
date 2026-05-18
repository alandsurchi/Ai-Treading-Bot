from dataclasses import dataclass

from app.technical_analysis.indicators import rsi, sma


@dataclass
class StrategySignal:
    bias: str
    confidence: int
    rationale: str


@dataclass
class StrategyConfig:
    fast_period: int
    slow_period: int
    rsi_period: int
    rsi_overbought: float
    rsi_oversold: float
    min_confidence: int


def evaluate_ma_rsi(values: list[float], config: StrategyConfig) -> StrategySignal:
    fast_ma = sma(values, config.fast_period)
    slow_ma = sma(values, config.slow_period)
    momentum = rsi(values, config.rsi_period)

    if fast_ma is None or slow_ma is None or momentum is None:
        return StrategySignal("no_trade", 0, "Insufficient market data")

    trend_bias = "bull" if fast_ma > slow_ma else "bear"
    diff = abs(fast_ma - slow_ma) / values[-1]
    strength = min(diff * 1000, 20)

    if trend_bias == "bull" and momentum <= config.rsi_oversold:
        confidence = int(min(95, config.min_confidence + strength + 10))
        return StrategySignal(
            "buy",
            confidence,
            "Trend up + RSI oversold reversal",
        )

    if trend_bias == "bear" and momentum >= config.rsi_overbought:
        confidence = int(min(95, config.min_confidence + strength + 10))
        return StrategySignal(
            "sell",
            confidence,
            "Trend down + RSI overbought reversal",
        )

    confidence = int(max(10, config.min_confidence - 15 + strength))
    return StrategySignal("no_trade", confidence, "No qualified setup")
