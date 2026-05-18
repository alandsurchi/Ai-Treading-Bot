from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WebResearchRequest(BaseModel):
    url: str = Field(min_length=5, max_length=500)
    tags: list[str] = Field(default_factory=list)
    notes: str | None = None


class GitHubIngestRequest(BaseModel):
    repo_url: str = Field(min_length=5, max_length=500)
    purpose_tag: str | None = None
    tags: list[str] = Field(default_factory=list)


class ResearchActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action_type: str
    target: str
    status: str
    message: str | None = None
    meta: dict
    created_at: datetime


class ResearchReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_type: str
    title: str
    summary: str | None = None
    content: str
    meta: dict
    created_at: datetime


class RepoIngestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repo_url: str
    local_path: str | None = None
    status: str
    summary: str | None = None
    purpose_tag: str | None = None
    meta: dict
    created_at: datetime


class VisionAnalysis(BaseModel):
    trend: str | None = None
    support_levels: list[float] = Field(default_factory=list)
    resistance_levels: list[float] = Field(default_factory=list)
    entry: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    outcome: str | None = None
    raw_text: str | None = None


class DemoEvaluationCreate(BaseModel):
    trade_id: int
    signal_id: int | None = None
    expected_bias: str = Field(min_length=1, max_length=12)
    actual_outcome: str = Field(min_length=1, max_length=40)
    pnl: float | None = None
    notes: str | None = None
    context: dict = Field(default_factory=dict)


class StrategySuggestion(BaseModel):
    title: str
    recommendation: str
    confidence: int = Field(ge=0, le=100)
    rationale: str
