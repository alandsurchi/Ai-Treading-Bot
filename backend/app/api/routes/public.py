from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.trades import list_trades

router = APIRouter(prefix="/public")


@router.get("/trades", response_model=list)
async def public_trades(limit: int = Query(100, ge=1, le=1000), db: AsyncSession = Depends(get_db)):
    """Public endpoint returning recent trades (minimal fields)."""
    trades = await list_trades(db, limit=limit)
    # Simplify fields for public consumption
    simplified = [
        {
            "id": t.id,
            "symbol": t.symbol,
            "side": t.side,
            "quantity": float(t.quantity),
            "entry_price": float(t.entry_price),
            "status": t.status,
            "opened_at": t.opened_at.isoformat() if t.opened_at else None,
            "closed_at": t.closed_at.isoformat() if t.closed_at else None,
            "pnl": float(t.pnl) if t.pnl is not None else None,
        }
        for t in trades
    ]
    return simplified
