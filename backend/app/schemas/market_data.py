from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.market_data.constants import normalize_timeframe


class MarketCandleBase(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    timeframe: str = Field(min_length=1, max_length=16)
    open_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int

    @field_validator("timeframe")
    @classmethod
    def validate_timeframe(cls, value: str) -> str:
        return normalize_timeframe(value)


class MarketCandleCreate(MarketCandleBase):
    pass


class MarketCandleRead(MarketCandleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
