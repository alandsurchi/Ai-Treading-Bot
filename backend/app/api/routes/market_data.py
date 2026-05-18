from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.market_data.constants import normalize_timeframe
from app.schemas.market_data import MarketCandleCreate, MarketCandleRead
from app.services.market_data import create_candle, list_candles, upsert_candles

router = APIRouter(prefix="/market-data")


@router.get(
    "/candles",
    response_model=list[MarketCandleRead],
    dependencies=[Depends(require_roles("admin", "trader", "analyst"))],
)
async def get_candles(
    symbol: str = Query(..., min_length=1, max_length=20),
    timeframe: str = Query(..., min_length=1, max_length=16),
    limit: int = Query(500, ge=1, le=5000),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[MarketCandleRead]:
    try:
        timeframe = normalize_timeframe(timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return await list_candles(
        db,
        symbol=symbol,
        timeframe=timeframe,
        limit=limit,
        start_time=start_time,
        end_time=end_time,
    )


@router.post(
    "/candles",
    response_model=MarketCandleRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "trader"))],
)
async def post_candle(
    payload: MarketCandleCreate, db: AsyncSession = Depends(get_db)
) -> MarketCandleRead:
    return await create_candle(db, payload)


@router.post(
    "/candles/batch",
    dependencies=[Depends(require_roles("admin", "trader"))],
)
async def post_candles_batch(
    payload: list[MarketCandleCreate], db: AsyncSession = Depends(get_db)
) -> dict:
    upserted = await upsert_candles(db, payload)
    return {"upserted": upserted}
