from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_models.decision_engine import decide
from app.core.config import Settings, settings
from app.market_data.constants import normalize_timeframe
from app.risk_management.checks import evaluate_order_risk
from app.services.risk_state import get_risk_state
from app.schemas.execution import ExecutionOrderRequest
from app.schemas.signals import SignalCreate
from app.services.execution import execute_order
from app.services.backtesting import latest_backtest
from app.services.learning import record_signal_event
from app.services.research import compute_demo_stats
from app.services.market_data import get_recent_candles, upsert_candles
from app.market_data.ingestion import fetch_latest_candles
from app.services.knowledge import search_knowledge
from app.services.platform_preferences import (
    build_merged_settings,
    get_preferences_data,
)
from app.services.signals import create_signal
from app.strategies.ma_rsi_strategy import StrategyConfig, evaluate_ma_rsi


def _parse_list(value: str) -> list[str]:
    return [item.strip().upper() for item in value.split(",") if item.strip()]


def _symbols_from_prefs(prefs: dict, cfg: Settings) -> list[str]:
    raw = prefs.get("selected_symbols")
    if isinstance(raw, list) and raw:
        return [str(s).strip().upper() for s in raw if str(s).strip()]
    return _parse_list(cfg.strategy_symbols)


async def evaluate_symbol(
    db: AsyncSession, symbol: str, timeframe: str, cfg: Settings
) -> tuple[SignalCreate, dict | None]:
    timeframe = normalize_timeframe(timeframe)
    candles = await get_recent_candles(
        db,
        symbol=symbol,
        timeframe=timeframe,
        limit=cfg.strategy_min_candles,
    )
    prices = [float(candle.close) for candle in candles]

    strat_cfg = StrategyConfig(
        fast_period=cfg.strategy_ma_fast,
        slow_period=cfg.strategy_ma_slow,
        rsi_period=cfg.strategy_rsi_period,
        rsi_overbought=cfg.strategy_rsi_overbought,
        rsi_oversold=cfg.strategy_rsi_oversold,
        min_confidence=cfg.strategy_min_confidence,
    )

    strategy_signal = evaluate_ma_rsi(prices, strat_cfg)
    decision = await decide(db, strategy_signal, cfg.strategy_min_confidence, symbol, timeframe)

    knowledge_hits = await search_knowledge(
        db, f"{symbol} {timeframe} {decision.action} {strategy_signal.rationale}", limit=3
    )
    knowledge_boost = 5 if knowledge_hits else 0

    backtest = await latest_backtest(db, symbol=symbol, timeframe=timeframe, strategy="ma_rsi_trend")
    backtest_adjust = 0
    if backtest and backtest.metrics:
        win_rate = float(backtest.metrics.get("win_rate", 0))
        if win_rate >= 0.55:
            backtest_adjust = 5
        elif win_rate <= 0.45:
            backtest_adjust = -5

    demo_stats = await compute_demo_stats(db)
    demo_adjust = 0
    if demo_stats.get("count", 0) >= 10:
        if demo_stats.get("win_rate", 0) >= 0.55:
            demo_adjust = 3
        elif demo_stats.get("win_rate", 0) <= 0.45:
            demo_adjust = -3

    adjusted_confidence = min(
        100,
        max(0, decision.confidence + knowledge_boost + backtest_adjust + demo_adjust),
    )
    rationale = decision.rationale
    if knowledge_hits:
        rationale = f"{rationale} | Knowledge hits: {knowledge_hits[0].title}"
    if backtest_adjust != 0:
        rationale = f"{rationale} | Backtest adj: {backtest_adjust:+d}"
    if demo_adjust != 0:
        rationale = f"{rationale} | Demo adj: {demo_adjust:+d}"

    signal = SignalCreate(
        symbol=symbol,
        timeframe=timeframe,
        bias=decision.action,
        confidence=adjusted_confidence,
        rationale=rationale,
        strategy="ma_rsi_trend",
        generated_at=datetime.now(timezone.utc),
    )

    await create_signal(db, signal)
    await record_signal_event(db, signal)

    if (
        not cfg.auto_trading_enabled
        or decision.action == "no_trade"
        or decision.confidence < cfg.strategy_min_confidence
    ):
        return signal, None

    order = ExecutionOrderRequest(
        account_id=cfg.auto_trading_account_id,
        symbol=symbol,
        side=decision.action,
        quantity=cfg.strategy_default_quantity,
        entry_price=prices[-1],
        slippage=cfg.execution_default_slippage,
        mode=cfg.execution_mode,
        strategy_name="ma_rsi_trend",
        confidence=adjusted_confidence,
        reasoning=rationale[:4000] if rationale else None,
    )

    state = await get_risk_state(db)
    ok, reason, notional = evaluate_order_risk(
        order,
        kill_switch_enabled=state.kill_switch_enabled,
        execution_mode=cfg.execution_mode,
        risk_max_notional=cfg.risk_max_notional,
        risk_min_quantity=cfg.risk_min_quantity,
        risk_max_spread=cfg.risk_max_spread,
        risk_max_slippage=cfg.risk_max_slippage,
    )
    if not ok:
        return signal, {"status": "rejected", "reason": reason, "notional": notional}

    trade, exec_reason, details = await execute_order(db, order, cfg)
    if trade is None:
        return signal, {"status": "failed", "reason": exec_reason}

    return signal, {"status": trade.status, "trade_id": trade.id, **details}


async def evaluate_universe(db: AsyncSession) -> list[dict]:
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    symbols = _symbols_from_prefs(prefs, cfg)
    timeframes = _parse_list(cfg.strategy_timeframes)

    results: list[dict] = []
    for symbol in symbols:
        for timeframe in timeframes:
            try:
                try:
                    live_candles = await fetch_latest_candles(symbol, timeframe, limit=cfg.strategy_min_candles + 50)
                    await upsert_candles(db, live_candles)
                except Exception as sync_exc:
                    print(f"Failed to sync candles for {symbol} {timeframe}: {sync_exc}")

                signal, execution = await evaluate_symbol(db, symbol, timeframe, cfg)
                results.append(
                    {
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "bias": signal.bias,
                        "confidence": signal.confidence,
                        "execution": execution,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "error": str(exc),
                    }
                )

    return results
