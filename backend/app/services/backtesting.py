from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Awaitable
import math
from statistics import mean

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.market_data.constants import normalize_timeframe
from app.models.backtest_run import BacktestRun
from app.schemas.backtest import BacktestRequest
from app.services.market_data import list_candles
from app.strategies.ma_rsi_strategy import StrategyConfig, evaluate_ma_rsi
from app.core.config import settings
from app.services.audit_log import write_audit_log


def _simulate_trades(prices: list[float], config: StrategyConfig) -> list[dict]:
    trades: list[dict] = []
    position = None

    for idx in range(config.min_confidence, len(prices)):
        window = prices[: idx + 1]
        signal = evaluate_ma_rsi(window, config)
        if position is None:
            if signal.bias in {"buy", "sell"} and signal.confidence >= config.min_confidence:
                position = {
                    "side": signal.bias,
                    "entry": window[-1],
                    "entry_index": idx,
                }
        else:
            if signal.bias in {"buy", "sell"} and signal.bias != position["side"]:
                exit_price = window[-1]
                pnl = (
                    exit_price - position["entry"]
                    if position["side"] == "buy"
                    else position["entry"] - exit_price
                )
                trades.append(
                    {
                        "side": position["side"],
                        "entry": position["entry"],
                        "exit": exit_price,
                        "pnl": pnl,
                    }
                )
                position = None

    if position:
        exit_price = prices[-1]
        pnl = (
            exit_price - position["entry"]
            if position["side"] == "buy"
            else position["entry"] - exit_price
        )
        trades.append(
            {
                "side": position["side"],
                "entry": position["entry"],
                "exit": exit_price,
                "pnl": pnl,
            }
        )

    return trades


def _metrics_from_trades(trades: list[dict]) -> dict:
    if not trades:
        return {
            "trade_count": 0,
            "win_rate": 0.0,
            "total_pnl": 0.0,
            "avg_pnl": 0.0,
            "max_drawdown": 0.0,
            "sharpe": 0.0,
        }

    pnls = [trade["pnl"] for trade in trades]
    wins = [pnl for pnl in pnls if pnl > 0]
    equity_curve: list[float] = []
    running_total = 0.0
    for pnl in pnls:
        running_total += pnl
        equity_curve.append(running_total)

    peak = float("-inf")
    max_drawdown = 0.0
    for equity in equity_curve:
        peak = max(peak, equity)
        max_drawdown = min(max_drawdown, equity - peak)

    win_rate = len(wins) / len(pnls) if pnls else 0.0
    avg_pnl = mean(pnls) if pnls else 0.0
    total_pnl = sum(pnls)

    sharpe = 0.0
    if len(pnls) > 1:
        avg_return = mean(pnls)
        variance = sum((pnl - avg_return) ** 2 for pnl in pnls) / len(pnls)
        stdev = math.sqrt(variance)
        if stdev > 0:
            sharpe = float(avg_return / stdev * math.sqrt(252))

    return {
        "trade_count": len(pnls),
        "win_rate": win_rate,
        "total_pnl": total_pnl,
        "avg_pnl": avg_pnl,
        "max_drawdown": max_drawdown,
        "sharpe": sharpe,
    }


async def run_backtest(
    db: AsyncSession,
    payload: BacktestRequest,
    progress_cb: Callable[[str, int, str], Awaitable[None]] | None = None,
) -> BacktestRun:
    timeframe = normalize_timeframe(payload.timeframe)
    started = datetime.now(timezone.utc)

    if payload.strategy != "ma_rsi_trend":
        raise ValueError("Unsupported strategy. Use ma_rsi_trend.")

    run = BacktestRun(
        symbol=payload.symbol,
        timeframe=timeframe,
        strategy=payload.strategy,
        status="running",
        started_at=started,
        metrics={},
    )
    db.add(run)
    await db.flush()

    candles = await list_candles(
        db,
        symbol=payload.symbol,
        timeframe=timeframe,
        limit=payload.limit,
    )
    # Report progress: data fetched
    if progress_cb:
        await progress_cb("data_fetched", 30, f"Fetched {len(candles)} candles")
    if len(candles) < 50:
        raise ValueError("Not enough candles to run backtest")

    prices = [float(candle.close) for candle in reversed(candles)]

    config = StrategyConfig(
        fast_period=settings.strategy_ma_fast,
        slow_period=settings.strategy_ma_slow,
        rsi_period=settings.strategy_rsi_period,
        rsi_overbought=settings.strategy_rsi_overbought,
        rsi_oversold=settings.strategy_rsi_oversold,
        min_confidence=settings.strategy_min_confidence,
    )

    # Run simulation
    if progress_cb:
        await progress_cb("simulation_start", 50, "Running simulation")
    trades = _simulate_trades(prices, config)
    # Report simulation complete
    if progress_cb:
        await progress_cb("simulation_complete", 75, f"Simulated {len(trades)} trades")

    metrics = _metrics_from_trades(trades)
    # Metrics calculated
    if progress_cb:
        await progress_cb("metrics", 90, "Metrics calculated")

    run.metrics = metrics
    run.status = "complete"
    run.completed_at = datetime.now(timezone.utc)
    run.summary = (
        f"Trades: {metrics['trade_count']}, Win rate: {metrics['win_rate']:.0%}"
    )
    await db.commit()
    await db.refresh(run)
    await write_audit_log(
        db,
        event_type="backtest.complete",
        message=f"Backtest complete: {payload.symbol} {timeframe}",
    )
    # Final progress update
    if progress_cb:
        await progress_cb("complete", 100, "Backtest complete")
    return run


async def list_backtests(db: AsyncSession, limit: int = 50) -> list[BacktestRun]:
    result = await db.execute(
        select(BacktestRun).order_by(BacktestRun.created_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def latest_backtest(
    db: AsyncSession, symbol: str, timeframe: str, strategy: str
) -> BacktestRun | None:
    result = await db.execute(
        select(BacktestRun)
        .where(
            BacktestRun.symbol == symbol,
            BacktestRun.timeframe == timeframe,
            BacktestRun.strategy == strategy,
        )
        .order_by(BacktestRun.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()
