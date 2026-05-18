from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.core.database import get_db
from app.schemas.signals import SignalRead
from app.services.signals import get_live_signals

router = APIRouter(prefix="/signals", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.get("/live", response_model=list[SignalRead])
async def read_live_signals(db: AsyncSession = Depends(get_db)) -> list[SignalRead]:
    return await get_live_signals(db)
