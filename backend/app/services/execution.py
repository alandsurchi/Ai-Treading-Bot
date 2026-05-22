from datetime import datetime, timezone
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.market_data.mt5_client import MT5Client, to_utc_datetime
from app.models.trade import Trade
from app.schemas.execution import ExecutionOrderRequest
from app.risk_management.checks import evaluate_order_risk

logger = logging.getLogger(__name__)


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
        payload.spread = spread

        # Order-level risk gates
        ok, reason, notional = evaluate_order_risk(payload)
        if not ok:
            return None, reason, {"spread": spread, "notional": notional}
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
        retcode = int(result.get("retcode", 0) or 0)
        ticket = result.get("order") or result.get("ticket") or result.get("deal")
        if not client.retcode_is_success(retcode):
            logger.warning("MT5 rejected order: %s", result)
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
            mt5_ticket=int(ticket) if ticket is not None else None,
            execution_mode=mode,
        )
        db.add(trade)
        try:
            await db.commit()
            await db.refresh(trade)
        except Exception:
            await db.rollback()
            logger.exception("Failed to commit trade to DB")
            return None, "DB commit failed", {"mt5": result}

        return trade, None, {"mt5": result, "spread": spread}
    except Exception as exc:
        logger.exception("execute_order failed")
        try:
            await db.rollback()
        except Exception:
            pass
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
        stmt = select(Trade).where(Trade.status.in_("executed", "executed_demo"))
        result = await db.execute(stmt)
        open_trades = result.scalars().all()

        # get open positions from MT5
        mt5_positions = client.get_positions()
        mt5_pos_map = {int(p.get("ticket") or p.get("order") or p.get("deal")): p for p in mt5_positions if p and (p.get("ticket") or p.get("order") or p.get("deal"))}

        updated_trades = []
        for trade in open_trades:
            matched = False
            # Primary: match by mt5_ticket
            if trade.mt5_ticket:
                pos = mt5_pos_map.get(int(trade.mt5_ticket))
                if pos:
                    matched = True
                    # ensure trade still marked executed
                    updated_trades.append(trade)
                    continue

            # Secondary: try to match by symbol + side + similar volume
            for p_ticket, pos in mt5_pos_map.items():
                try:
                    pos_symbol = pos.get("symbol")
                    pos_volume = float(pos.get("volume") or 0)
                    pos_type = int(pos.get("type")) if pos.get("type") is not None else None
                except Exception:
                    continue

                if pos_symbol != trade.symbol:
                    continue

                # map pos_type to side: 0/1 depending on MT5 client; infer via buy/sell keywords if available
                side_matches = False
                if hasattr(client._mt5, "POSITION_TYPE_BUY") and pos_type is not None:
                    if pos_type == client._mt5.POSITION_TYPE_BUY and trade.side.lower() == "buy":
                        side_matches = True
                    if pos_type == client._mt5.POSITION_TYPE_SELL and trade.side.lower() == "sell":
                        side_matches = True

                if not side_matches:
                    # best-effort: compare by sign of volume or absence
                    if trade.side.lower() == "buy" and pos_volume > 0:
                        side_matches = True
                    if trade.side.lower() == "sell" and pos_volume > 0:
                        side_matches = True

                if not side_matches:
                    continue

                # volume within tolerance
                if abs(float(trade.quantity) - pos_volume) / max(pos_volume, 1e-6) < 0.2:
                    # bind mt5_ticket to trade for future reconciliations
                    trade.mt5_ticket = int(p_ticket)
                    updated_trades.append(trade)
                    matched = True
                    break

            if not matched:
                # position missing on MT5: try to find an exit deal in history for exact P&L
                deal = None
                try:
                    if trade.mt5_ticket:
                        deal = client.get_deal_by_ticket(int(trade.mt5_ticket))
                except Exception:
                    deal = None

                if deal is None:
                    # search recent deals heuristically
                    try:
                        deals = client.get_history_deals()
                        candidates = []
                        for d in deals:
                            try:
                                if d.get("symbol") != trade.symbol:
                                    continue
                                d_time = d.get("time")
                                if d_time is None:
                                    continue
                                d_dt = to_utc_datetime(int(d_time))
                                if d_dt <= trade.opened_at:
                                    continue
                                d_vol = float(d.get("volume") or 0)
                                if d_vol <= 0:
                                    continue
                                # volume similar within 25%
                                if abs(d_vol - float(trade.quantity)) / max(d_vol, 1e-6) < 0.25:
                                    candidates.append(d)
                            except Exception:
                                continue

                        if candidates:
                            # pick the most recent candidate
                            deal = max(candidates, key=lambda x: int(x.get("time") or 0))
                    except Exception:
                        deal = None

                exit_price = None
                pnl = None
                if deal is not None:
                    try:
                        exit_price = float(deal.get("price") or deal.get("price_open") or deal.get("price_close"))
                    except Exception:
                        exit_price = None

                    try:
                        vol = float(deal.get("volume") or trade.quantity)
                        if trade.side.lower() == "buy":
                            pnl = (exit_price - float(trade.entry_price)) * vol
                        else:
                            pnl = (float(trade.entry_price) - exit_price) * vol
                    except Exception:
                        pnl = None

                if exit_price is None:
                    # fallback to tick
                    try:
                        tick = client.get_tick(trade.symbol)
                        exit_price = float(tick.get("bid") if trade.side.lower() == "buy" else tick.get("ask"))
                    except Exception:
                        exit_price = None

                    if exit_price is not None:
                        try:
                            if trade.side.lower() == "buy":
                                pnl = (exit_price - float(trade.entry_price)) * float(trade.quantity)
                            else:
                                pnl = (float(trade.entry_price) - exit_price) * float(trade.quantity)
                        except Exception:
                            pnl = None

                from datetime import datetime, timezone as _tz

                trade.exit_price = exit_price
                trade.pnl = pnl
                trade.status = "closed"
                trade.closed_at = datetime.now(_tz.utc)
                db.add(trade)
                try:
                    await db.commit()
                except Exception:
                    await db.rollback()
                updated_trades.append(trade)

        return updated_trades
    except Exception as e:
        print(f"Error syncing positions: {e}")
        return []
    finally:
        client.shutdown()
