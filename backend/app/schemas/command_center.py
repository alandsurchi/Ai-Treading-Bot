from typing import Any, Literal

from pydantic import BaseModel, Field


class CommandTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class QuickActionRequest(BaseModel):
    action: Literal[
        "start_study",
        "start_demo_trading",
        "start_live_trading",
        "run_backtest",
        "stop_all",
        "refresh_status",
    ]


class CommandResult(BaseModel):
    ok: bool
    message: str
    detail: dict[str, Any] | None = None


class ActivityItem(BaseModel):
    id: str
    kind: str
    title: str
    subtitle: str | None = None
    created_at: str


class UiPreferencesUpdate(BaseModel):
    selected_symbols: list[str] | None = None
    account_type_preference: str | None = None


class CommandStatusPayload(BaseModel):
    operational_mode: str
    account_type_preference: str
    selected_symbols: list[str]
    knowledge_documents: int
    github_repos_analyzed: int
    strategies_available: int
    backtests_completed: int
    signals_generated: int
    trades_executed: int
    closed_trades: int
    win_rate: float
    balance_estimate: float | None
    equity_estimate: float | None
    risk_kill_switch: bool
    execution_mode: str
    auto_trading_enabled: bool
    last_command: str | None = None
    workflow_job_id: int | None = None
    workflow_status: str | None = None
    workflow_progress: int = 0
    workflow_current_task: str | None = None
