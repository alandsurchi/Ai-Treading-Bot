from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.market_data.mt5_client import MT5Client
from app.models.trade import Trade
from app.schemas.execution import ExecutionOrderRequest


async def execute_order(
    db: AsyncSession,
    payload: ExecutionOrderRequest,
    cfg: Settings | None = None,
) -> tuple[Trade | None, str | None, dict]:
    cfg = cfg or settings
    client = MT5Client(cfg)
    spread: float | None = None
    result: dict = {}
    try:
        client.connect()
        spread = client.get_spread(payload.symbol)
        if spread > cfg.risk_max_spread:
            return (
                None,
                f"Spread {spread:.4f} exceeds max {cfg.risk_max_spread:.4f}.",
                {"spread": spread},
            )
            
        # evaluate portfolio risk
        from app.risk_management.checks import evaluate_portfolio_risk
        info = client._mt5.account_info()
        positions = client.get_positions()
        if info:
            # mock daily pnl for now, realistically fetched from db or MT5 history
            ok, reason = evaluate_portfolio_risk(
                balance=info.balance,
                equity=info.equity,
                daily_pnl=0,
                open_positions=positions,
                target_symbol=payload.symbol,
                target_side=payload.side,
                daily_loss_limit=cfg.risk_daily_loss_limit,
                max_drawdown_percent=cfg.risk_max_drawdown_percent
            )
            if not ok:
                return None, reason, {"spread": spread}

        result = client.place_market_order(
            symbol=payload.symbol,
            side=payload.side,
            volume=payload.quantity,
            slippage=payload.slippage or cfg.execution_default_slippage,
            sl=payload.stop_loss,
            tp=payload.take_profit,
        )
        retcode = int(result.get("retcode", 0))
        if not client.retcode_is_success(retcode):
            return (
                None,
                f"MT5 rejected order: {result.get('comment') or retcode}",
                result,
            )

        mode = (payload.mode or "demo").lower()
        status = "executed" if mode == "live" else "executed_demo"
        price = float(result.get("price") or payload.entry_price)

        trade = Trade(
            account_id=payload.account_id,
            symbol=payload.symbol,
            side=payload.side.lower(),
            quantity=payload.quantity,
            entry_price=price,
            status=status,
            opened_at=datetime.now(timezone.utc),
            stop_loss=payload.stop_loss,
            take_profit=payload.take_profit,
            strategy_name=payload.strategy_name,
            confidence=payload.confidence,
            reasoning=payload.reasoning,
            mt5_ticket=result.get("order"),
            execution_mode=mode,
        )
        db.add(trade)
        await db.commit()
        await db.refresh(trade)
        return trade, None, {"mt5": result, "spread": spread}
    except Exception as exc:
        return None, str(exc), {}
    finally:
        client.shutdown()

async def sync_positions(db: AsyncSession, cfg: Settings | None = None) -> list[Trade]:
    from sqlalchemy import select
    from app.services.platform_preferences import get_preferences_data, build_merged_settings

    if cfg is None:
        prefs = await get_preferences_data(db)
        cfg = build_merged_settings(prefs)

    client = MT5Client(cfg)
    try:
        client.connect()
        # get open trades from DB
        stmt = select(Trade).where(Trade.status.in_(["executed", "executed_demo"]))
        result = await db.execute(stmt)
        open_trades = result.scalars().all()
        
        # get open positions from MT5
        mt5_positions = client.get_positions()
        mt5_pos_map = {p["ticket"]: p for p in mt5_positions if "ticket" in p}
        
        updated_trades = []
        for trade in open_trades:
            # We match by mt5_order_id if stored, else just try to match by symbol for demo if we don't have magic matching logic yet
            pass # TODO: Better mapping, for now we will just use it if trade has mt5_order_id
            
        return updated_trades
    except Exception as e:
        print(f"Error syncing positions: {e}")
        return []
    finally:
        client.shutdown()
