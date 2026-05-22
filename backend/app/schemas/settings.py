from pydantic import BaseModel, ConfigDict, Field


class SettingsRead(BaseModel):
    execution_mode: str
    auto_trading_enabled: bool
    research_allowlist_domains: str
    research_allowlist_github: str
    knowledge_storage_dir: str
    research_workspace_dir: str
    research_reports_dir: str
    ollama_url: str
    ollama_model: str
    ollama_temperature: float
    ollama_timeout_seconds: int
    kill_switch_enabled: bool
    mt5_login: int | None = None
    mt5_password_set: bool = False
    mt5_server: str | None = None
    
    risk_max_notional: float
    risk_min_quantity: float
    risk_max_spread: float
    risk_max_slippage: float
    risk_daily_loss_limit: float | None = None
    risk_max_drawdown_percent: float | None = None
    operational_mode: str = "idle"
    selected_symbols: list[str] = Field(default_factory=list)
    account_type_preference: str = "demo"
    auto_learning_enabled: bool = True
    study_schedule_cron: str | None = None
    strategy_symbols: str = ""
    strategy_timeframes: str = ""
    strategy_min_confidence: int = 65
    strategy_default_quantity: float = 0.1


class PlatformPreferencesPatch(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mt5_login: int | None = None
    mt5_password: str | None = None
    mt5_server: str | None = None
    ollama_url: str | None = None
    ollama_model: str | None = None
    ollama_temperature: float | None = None
    ollama_timeout_seconds: int | None = None
    execution_mode: str | None = Field(default=None, max_length=16)
    auto_trading_enabled: bool | None = None
    auto_learning_enabled: bool | None = None
    study_schedule_cron: str | None = Field(default=None, max_length=120)
    research_allowlist_domains: str | None = None
    research_allowlist_github: str | None = None
    knowledge_storage_dir: str | None = None
    research_workspace_dir: str | None = None
    research_reports_dir: str | None = None
    strategy_symbols: str | None = None
    strategy_timeframes: str | None = None
    strategy_min_confidence: int | None = None
    strategy_default_quantity: float | None = None
    risk_max_notional: float | None = None
    risk_min_quantity: float | None = None
    risk_max_spread: float | None = None
    risk_max_slippage: float | None = None
    risk_daily_loss_limit: float | None = None
    risk_max_drawdown_percent: float | None = None
    operational_mode: str | None = None
    selected_symbols: list[str] | None = None
    account_type_preference: str | None = None


class KillSwitchUpdate(BaseModel):
    enabled: bool
