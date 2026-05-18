from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.trade import TradeCreate, TradeJournalRead, TradeRead
from app.services.trades import create_trade, list_trades, list_trades_journal

router = APIRouter(prefix="/trades")


@router.get(
    "/",
    response_model=list[TradeRead],
    dependencies=[Depends(require_roles("admin", "trader", "analyst"))],
)
async def get_trades(
    account_id: int | None = Query(None, ge=1),
    limit: int = Query(500, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
) -> list[TradeRead]:
    return await list_trades(db, account_id=account_id, limit=limit)


@router.get(
    "/journal",
    response_model=list[TradeJournalRead],
    dependencies=[Depends(require_roles("admin", "trader", "analyst"))],
)
async def get_trades_journal(
    account_id: int | None = Query(None, ge=1),
    symbol: str | None = Query(None, max_length=20),
    environment: str | None = Query(None, pattern="^(demo|live)$"),
    result: str | None = Query(None, pattern="^(win|loss)$"),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    limit: int = Query(500, ge=1, le=5000),
    db: AsyncSession = Depends(get_db),
) -> list[TradeJournalRead]:
    return await list_trades_journal(
        db,
        account_id=account_id,
        symbol=symbol,
        environment=environment,
        result=result,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
    )


@router.post(
    "/",
    response_model=TradeRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "trader"))],
)
async def post_trade(
    payload: TradeCreate, db: AsyncSession = Depends(get_db)
) -> TradeRead:
    return await create_trade(db, payload)
