from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.account import Account
from app.models.trade import Trade
from app.schemas.trade import TradeCreate, TradeJournalRead, TradeRead


async def list_trades(
    db: AsyncSession, account_id: int | None = None, limit: int = 500
) -> list[Trade]:
    query = select(Trade).order_by(Trade.opened_at.desc()).limit(limit)
    if account_id is not None:
        query = query.where(Trade.account_id == account_id)

    result = await db.execute(query)
    return result.scalars().all()


async def list_trades_journal(
    db: AsyncSession,
    *,
    account_id: int | None = None,
    symbol: str | None = None,
    environment: str | None = None,
    result: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = 500,
) -> list[TradeJournalRead]:
    stmt = (
        select(Trade, Account.environment)
        .join(Account, Trade.account_id == Account.id)
        .order_by(Trade.opened_at.desc())
        .limit(limit)
    )
    if account_id is not None:
        stmt = stmt.where(Trade.account_id == account_id)
    if symbol:
        stmt = stmt.where(Trade.symbol == symbol.upper())
    if environment in {"demo", "live"}:
        stmt = stmt.where(Account.environment == environment)
    if result == "win":
        stmt = stmt.where(and_(Trade.closed_at.isnot(None), Trade.pnl > 0))
    elif result == "loss":
        stmt = stmt.where(and_(Trade.closed_at.isnot(None), Trade.pnl < 0))
    if date_from is not None:
        stmt = stmt.where(Trade.opened_at >= date_from)
    if date_to is not None:
        stmt = stmt.where(Trade.opened_at <= date_to)

    rows = await db.execute(stmt)
    out: list[TradeJournalRead] = []
    for trade, env in rows.all():
        base = TradeRead.model_validate(trade)
        out.append(
            TradeJournalRead(
                **base.model_dump(),
                account_environment=env,
            )
        )
    return out


async def create_trade(db: AsyncSession, payload: TradeCreate) -> Trade:
    trade = Trade(**payload.model_dump())
    db.add(trade)
    await db.commit()
    await db.refresh(trade)
    return trade
