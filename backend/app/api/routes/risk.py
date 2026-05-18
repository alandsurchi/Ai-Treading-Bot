from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import require_roles
from app.core.database import get_db
from app.schemas.risk import RiskLimitsResponse
from app.services.risk_state import get_risk_state

router = APIRouter(prefix="/risk", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.get("/limits", response_model=RiskLimitsResponse)
async def get_risk_limits(db: AsyncSession = Depends(get_db)) -> RiskLimitsResponse:
    state = await get_risk_state(db)
    return RiskLimitsResponse(
        risk_max_notional=settings.risk_max_notional,
        risk_min_quantity=settings.risk_min_quantity,
        risk_max_spread=settings.risk_max_spread,
        risk_max_slippage=settings.risk_max_slippage,
        execution_mode=settings.execution_mode,
        kill_switch_enabled=state.kill_switch_enabled,
    )
