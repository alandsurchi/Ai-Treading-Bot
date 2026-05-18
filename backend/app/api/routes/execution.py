from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.risk_management.checks import evaluate_order_risk
from app.services.risk_state import get_risk_state
from app.schemas.execution import ExecutionOrderRequest, ExecutionOrderResponse
from app.services.audit_log import write_audit_log
from app.services.execution import execute_order
from app.services.platform_preferences import build_merged_settings, get_preferences_data
from app.api.routes.ws import manager

router = APIRouter(prefix="/execution", dependencies=[Depends(require_roles("admin", "trader"))])


@router.post("/orders", response_model=ExecutionOrderResponse)
async def submit_order(
    payload: ExecutionOrderRequest, db: AsyncSession = Depends(get_db)
) -> ExecutionOrderResponse:
    state = await get_risk_state(db)
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    ok, reason, notional = evaluate_order_risk(
        payload,
        kill_switch_enabled=state.kill_switch_enabled,
        execution_mode=cfg.execution_mode,
        risk_max_notional=cfg.risk_max_notional,
        risk_min_quantity=cfg.risk_min_quantity,
        risk_max_spread=cfg.risk_max_spread,
        risk_max_slippage=cfg.risk_max_slippage,
    )
    mode = (payload.mode or "demo").lower()
    if not ok:
        await write_audit_log(
            db,
            event_type="execution.rejected",
            message=(
                f"{payload.symbol} {payload.side} ({mode}) rejected: {reason}"
            ),
        )
        return ExecutionOrderResponse(
            accepted=False, status="rejected", reason=reason, notional=notional
        )

    trade, exec_reason, details = await execute_order(db, payload, cfg)
    if trade is None:
        await write_audit_log(
            db,
            event_type="execution.failed",
            message=(
                f"{payload.symbol} {payload.side} ({mode}) failed: {exec_reason}"
            ),
        )
        await manager.broadcast(
            {
                "type": "execution",
                "status": "failed",
                "symbol": payload.symbol,
                "side": payload.side,
                "mode": mode,
                "reason": exec_reason,
            }
        )
        return ExecutionOrderResponse(
            accepted=False,
            status="failed",
            reason=exec_reason,
            notional=notional,
        )

    mt5_result = details.get("mt5", {}) if isinstance(details, dict) else {}
    mt5_order_id = mt5_result.get("order") or mt5_result.get("deal")
    mt5_retcode = mt5_result.get("retcode")

    await write_audit_log(
        db,
        event_type="execution.executed",
        message=(
            f"{payload.symbol} {payload.side} ({mode}) executed as trade {trade.id}"
        ),
    )
    await manager.broadcast(
        {
            "type": "execution",
            "status": trade.status,
            "symbol": payload.symbol,
            "side": payload.side,
            "mode": mode,
            "trade_id": trade.id,
            "mt5_order_id": mt5_order_id,
            "mt5_retcode": mt5_retcode,
        }
    )
    return ExecutionOrderResponse(
        accepted=True,
        status=trade.status,
        trade_id=trade.id,
        notional=notional,
        mt5_order_id=mt5_order_id,
        mt5_retcode=mt5_retcode,
    )
