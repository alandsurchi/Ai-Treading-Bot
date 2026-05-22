from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel
from typing import Any, List


class SkillCreate(BaseModel):
    name: str
    category: str | None = None
    source_type: str | None = None
    source_path: str | None = None
    summary: str | None = None
    extracted_rules: dict | None = None
    extracted_patterns: List[str] | None = None
    confidence_score: float | None = 0.0
    related_symbols: List[str] | None = None
    related_timeframes: List[str] | None = None


class SkillRead(BaseModel):
    id: int
    name: str
    category: str | None
    source_type: str | None
    source_path: str | None
    summary: str | None
    extracted_rules: dict | None
    extracted_patterns: List[str] | None
    confidence_score: float
    successful_usage_count: int
    failed_usage_count: int
    embedding_id: str | None
    related_symbols: List[str] | None
    related_timeframes: List[str] | None
    created_at: datetime | None
    updated_at: datetime | None

    class Config:
        orm_mode = True
