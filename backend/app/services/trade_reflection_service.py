from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trade import Trade
from app.models.trade_reflection import TradeReflection
from app.services.learning_brain import analyze_closed_trade


async def reflect_on_trade(db: AsyncSession, trade: Trade) -> TradeReflection:
    return await analyze_closed_trade(db, trade)
