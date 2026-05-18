from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkflowLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    level: str
    message: str
    event_type: str
    context: dict = Field(default_factory=dict)
    created_at: datetime


class WorkflowJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workflow_type: str
    status: str
    progress_percent: int
    started_at: datetime | None = None
    completed_at: datetime | None = None
    parameters: dict = Field(default_factory=dict)
    result_summary: str | None = None
    error_message: str | None = None
    created_at: datetime
    logs: list[WorkflowLogRead] = Field(default_factory=list)
