from datetime import datetime

from pydantic import BaseModel, Field


class IngestionRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    timeframe: str = Field(min_length=1, max_length=16)
    start_time: datetime
    end_time: datetime


class IngestionResponse(BaseModel):
    symbol: str
    timeframe: str
    upserted: int
