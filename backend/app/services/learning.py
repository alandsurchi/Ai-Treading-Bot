from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learning_event import LearningEvent
from app.schemas.signals import SignalCreate


async def record_signal_event(db: AsyncSession, signal: SignalCreate) -> None:
    payload = {
        "symbol": signal.symbol,
        "timeframe": signal.timeframe,
        "bias": signal.bias,
        "confidence": signal.confidence,
        "rationale": signal.rationale,
        "strategy": signal.strategy,
        "generated_at": signal.generated_at.isoformat(),
    }
    event = LearningEvent(event_type="signal", payload=payload)
    db.add(event)
    await db.commit()
