from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, Boolean, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TradeReflection(Base):
    __tablename__ = "trade_reflections"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    trade_id: Mapped[int] = mapped_column(Integer, index=True)
    outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    quality_label: Mapped[str | None] = mapped_column(String(50), nullable=True)
    quality_labels: Mapped[list[str]] = mapped_column(JSONB, default=list)
    confidence_before: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_after: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    market_conditions: Mapped[dict] = mapped_column(JSONB, default=dict)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    successful_elements: Mapped[list[str]] = mapped_column(JSONB, default=list)
    mistakes: Mapped[list[str]] = mapped_column(JSONB, default=list)
    indicators: Mapped[dict] = mapped_column(JSONB, default=dict)
    pnl: Mapped[float | None] = mapped_column(Float, nullable=True)
    execution_quality: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lesson_learned: Mapped[str | None] = mapped_column(Text, nullable=True)
    future_improvement: Mapped[str | None] = mapped_column(Text, nullable=True)
    should_have_waited: Mapped[bool] = mapped_column(Boolean, default=False)
    skill_updates: Mapped[list[dict]] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
