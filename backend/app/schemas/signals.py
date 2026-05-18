from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SignalCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    bias: str = Field(min_length=1, max_length=12)
    confidence: int = Field(ge=0, le=100)
    timeframe: str = Field(min_length=1, max_length=16)
    rationale: str | None = None
    strategy: str
    generated_at: datetime


class SignalRead(SignalCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
