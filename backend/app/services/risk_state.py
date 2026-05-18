from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.risk_state import RiskState


async def get_risk_state(db: AsyncSession) -> RiskState:
    result = await db.execute(select(RiskState).limit(1))
    state = result.scalar_one_or_none()
    if state is None:
        state = RiskState(kill_switch_enabled=settings.risk_kill_switch_default)
        db.add(state)
        await db.commit()
        await db.refresh(state)
    return state


async def set_kill_switch(db: AsyncSession, enabled: bool) -> RiskState:
    state = await get_risk_state(db)
    state.kill_switch_enabled = enabled
    await db.commit()
    await db.refresh(state)
    return state
