from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BacktestRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    timeframe: str = Field(min_length=1, max_length=16)
    strategy: str = Field(default="ma_rsi_trend", max_length=64)
    limit: int = Field(default=2000, ge=100, le=10000)


class BacktestRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    timeframe: str
    strategy: str
    status: str
    summary: str | None = None
    metrics: dict
    started_at: datetime
    completed_at: datetime | None = None
    created_at: datetime
