from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.backtest import BacktestRequest, BacktestRunRead
from app.services.backtesting import list_backtests, run_backtest

router = APIRouter(prefix="/backtests", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.post("/run", response_model=BacktestRunRead)
async def start_backtest(
    payload: BacktestRequest, db: AsyncSession = Depends(get_db)
) -> BacktestRunRead:
    try:
        return await run_backtest(db, payload)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/runs", response_model=list[BacktestRunRead])
async def get_backtests(
    limit: int = 50, db: AsyncSession = Depends(get_db)
) -> list[BacktestRunRead]:
    return await list_backtests(db, limit=limit)
