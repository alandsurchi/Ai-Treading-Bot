from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class TradeBase(BaseModel):
    account_id: int
    symbol: str = Field(min_length=1, max_length=20)
    side: str = Field(min_length=1, max_length=8)
    quantity: Decimal
    entry_price: Decimal
    status: str = Field(default="open", max_length=16)


class TradeCreate(TradeBase):
    opened_at: datetime


class TradeRead(TradeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    exit_price: Decimal | None = None
    closed_at: datetime | None = None
    pnl: Decimal | None = None
    created_at: datetime
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    strategy_name: str | None = None
    confidence: int | None = None
    reasoning: str | None = None
    screenshot_url: str | None = None
    execution_mode: str | None = None


class TradeJournalRead(TradeRead):
    account_environment: str | None = None
