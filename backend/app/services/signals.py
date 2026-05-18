from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.signal import Signal
from app.schemas.signals import SignalCreate, SignalRead


async def create_signal(db: AsyncSession, payload: SignalCreate) -> Signal:
    record = Signal(**payload.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def list_latest_signals(db: AsyncSession, limit: int = 8) -> list[Signal]:
    result = await db.execute(
        select(Signal).order_by(Signal.generated_at.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def get_live_signals(db: AsyncSession) -> list[SignalRead]:
    signals = await list_latest_signals(db)
    if signals:
        return signals

    now = datetime.now(timezone.utc)
    return [
        SignalRead(
            id=0,
            symbol="XAUUSD",
            bias="buy",
            confidence=86,
            timeframe="H1",
            rationale="Liquidity sweep + bullish structure",
            strategy="ma_rsi_trend",
            generated_at=now,
            created_at=now,
        ),
        SignalRead(
            id=0,
            symbol="EURUSD",
            bias="no_trade",
            confidence=62,
            timeframe="H1",
            rationale="Range compression near session open",
            strategy="ma_rsi_trend",
            generated_at=now,
            created_at=now,
        ),
        SignalRead(
            id=0,
            symbol="GBPUSD",
            bias="sell",
            confidence=78,
            timeframe="H4",
            rationale="Supply zone rejection",
            strategy="ma_rsi_trend",
            generated_at=now,
            created_at=now,
        ),
    ]
