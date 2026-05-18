from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.market_data import MarketCandle
from app.schemas.market_data import MarketCandleCreate


async def list_candles(
    db: AsyncSession,
    symbol: str,
    timeframe: str,
    limit: int = 500,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> list[MarketCandle]:
    query = select(MarketCandle).where(
        MarketCandle.symbol == symbol,
        MarketCandle.timeframe == timeframe,
    )

    if start_time:
        query = query.where(MarketCandle.open_time >= start_time)

    if end_time:
        query = query.where(MarketCandle.open_time <= end_time)

    query = query.order_by(MarketCandle.open_time.desc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_recent_candles(
    db: AsyncSession,
    symbol: str,
    timeframe: str,
    limit: int = 200,
) -> list[MarketCandle]:
    query = (
        select(MarketCandle)
        .where(MarketCandle.symbol == symbol, MarketCandle.timeframe == timeframe)
        .order_by(MarketCandle.open_time.desc())
        .limit(limit)
    )
    result = await db.execute(query)
    candles = list(result.scalars().all())
    candles.reverse()
    return candles


async def create_candle(
    db: AsyncSession, payload: MarketCandleCreate
) -> MarketCandle:
    candle = MarketCandle(**payload.model_dump())
    db.add(candle)
    await db.commit()
    await db.refresh(candle)
    return candle


async def upsert_candles(
    db: AsyncSession, candles: list[MarketCandleCreate]
) -> int:
    if not candles:
        return 0

    values = [candle.model_dump() for candle in candles]
    stmt = insert(MarketCandle).values(values)
    stmt = stmt.on_conflict_do_update(
        index_elements=["symbol", "timeframe", "open_time"],
        set_={
            "open": stmt.excluded.open,
            "high": stmt.excluded.high,
            "low": stmt.excluded.low,
            "close": stmt.excluded.close,
            "volume": stmt.excluded.volume,
        },
    )

    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount or 0
