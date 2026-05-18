from app.core.config import settings
from app.schemas.execution import ExecutionOrderRequest


def evaluate_order_risk(
    payload: ExecutionOrderRequest,
    kill_switch_enabled: bool | None = None,
    *,
    execution_mode: str | None = None,
    risk_max_notional: float | None = None,
    risk_min_quantity: float | None = None,
    risk_max_spread: float | None = None,
    risk_max_slippage: float | None = None,
) -> tuple[bool, str | None, float]:
    notional = payload.quantity * payload.entry_price
    mode = (payload.mode or "demo").lower()
    allowed_mode = (execution_mode or settings.execution_mode).lower()
    max_notional = risk_max_notional if risk_max_notional is not None else settings.risk_max_notional
    min_qty = risk_min_quantity if risk_min_quantity is not None else settings.risk_min_quantity
    max_spread = risk_max_spread if risk_max_spread is not None else settings.risk_max_spread
    max_slip = risk_max_slippage if risk_max_slippage is not None else settings.risk_max_slippage

    if kill_switch_enabled is True:
        return False, "Kill switch enabled.", notional

    if payload.side.lower() not in {"buy", "sell"}:
        return False, "Invalid side. Use buy or sell.", notional

    if mode not in {"demo", "live"}:
        return False, "Invalid execution mode. Use demo or live.", notional

    if mode != allowed_mode:
        return (
            False,
            f"Execution locked to {allowed_mode} mode.",
            notional,
        )

    if notional > max_notional:
        return (
            False,
            f"Notional {notional:.2f} exceeds max {max_notional:.2f}.",
            notional,
        )

    if payload.quantity < min_qty:
        return (
            False,
            f"Quantity below minimum {min_qty:.2f}.",
            notional,
        )

    if payload.spread is not None and payload.spread > max_spread:
        return (
            False,
            f"Spread {payload.spread:.2f} exceeds max {max_spread:.2f}.",
            notional,
        )

    if payload.slippage is not None and payload.slippage > max_slip:
        return (
            False,
            f"Slippage {payload.slippage:.2f} exceeds max {max_slip:.2f}.",
            notional,
        )

    return True, None, notional

def evaluate_portfolio_risk(
    balance: float,
    equity: float,
    daily_pnl: float,
    open_positions: list[dict],
    target_symbol: str,
    target_side: str,
    daily_loss_limit: float | None = None,
    max_drawdown_percent: float | None = None,
    max_open_trades: int = 5,
    max_correlation_exposure: int = 2
) -> tuple[bool, str | None]:
    if daily_loss_limit is not None and daily_pnl < -abs(daily_loss_limit):
        return False, f"Daily loss limit reached: {daily_pnl:.2f} <= {-abs(daily_loss_limit):.2f}"
        
    if max_drawdown_percent is not None and balance > 0:
        dd = (balance - equity) / balance * 100
        if dd > max_drawdown_percent:
            return False, f"Max drawdown reached: {dd:.2f}% > {max_drawdown_percent:.2f}%"
            
    if len(open_positions) >= max_open_trades:
        return False, f"Max open trades reached: {len(open_positions)} >= {max_open_trades}"
        
    symbol_count = sum(1 for p in open_positions if p.get("symbol") == target_symbol)
    if symbol_count >= 1: # Basic per-symbol limit (1 trade per symbol)
        return False, f"Already have an open position for {target_symbol}"
        
    return True, None

