from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.market_data.constants import normalize_timeframe
from app.market_data.ingestion import fetch_historical_candles
from app.schemas.ingestion import IngestionRequest, IngestionResponse
from app.services.market_data import upsert_candles

router = APIRouter(prefix="/ingestion", dependencies=[Depends(require_roles("admin", "trader"))])


@router.post("/historical", response_model=IngestionResponse)
async def ingest_historical(
    payload: IngestionRequest, db: AsyncSession = Depends(get_db)
) -> IngestionResponse:
    try:
        timeframe = normalize_timeframe(payload.timeframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    candles = await fetch_historical_candles(
        symbol=payload.symbol,
        timeframe=timeframe,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    upserted = await upsert_candles(db, candles)
    return IngestionResponse(
        symbol=payload.symbol, timeframe=timeframe, upserted=upserted
    )
