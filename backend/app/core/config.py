from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Always resolve backend/.env from this package so imports work from any CWD
# (pytest from repo root, uvicorn from backend/, Docker WORKDIR /app/backend).
_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    database_url: str = (
        "postgresql+asyncpg://apex:apex_password@postgres:5432/apex_trading"
    )
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:14b"
    ollama_temperature: float = 0.2
    ollama_timeout_seconds: int = 120

    mt5_login: int | None = None
    mt5_password: str | None = None
    mt5_server: str | None = None

    jwt_secret_key: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    risk_max_notional: float = 200000.0
    risk_min_quantity: float = 0.01
    risk_max_spread: float = 1.5
    risk_max_slippage: float = 1.0
    risk_kill_switch_default: bool = False
    risk_daily_loss_limit: float | None = None
    risk_max_drawdown_percent: float | None = None
    execution_mode: str = "demo"

    auto_trading_enabled: bool = False
    auto_learning_enabled: bool = True
    study_schedule_cron: str | None = None
    auto_trading_account_id: int = 1
    strategy_symbols: str = "XAUUSD,EURUSD,GBPUSD,USDJPY"
    strategy_timeframes: str = "H1"
    strategy_ma_fast: int = 20
    strategy_ma_slow: int = 50
    strategy_rsi_period: int = 14
    strategy_rsi_overbought: float = 70.0
    strategy_rsi_oversold: float = 30.0
    strategy_min_confidence: int = 65
    strategy_min_candles: int = 120
    strategy_default_quantity: float = 0.1
    execution_default_slippage: float = 1.0

    knowledge_storage_dir: str = "knowledge"
    research_workspace_dir: str = "research_workspace"
    research_reports_dir: str = "research_reports"
    knowledge_chunk_size: int = 800
    knowledge_chunk_overlap: int = 100
    knowledge_embedding_dim: int = 128
    knowledge_embedding_model: str = "nomic-embed-text"

    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: str | None = None
    qdrant_collection: str = "apex_knowledge"

    research_allowlist_domains: str = (
        "babypips.com,investopedia.com,tradingview.com,lean.io"
    )
    research_allowlist_github: str = (
        "kernc/backtesting.py,abiodunaremu/openea,"
        "jimtin/how_to_build_a_metatrader5_trading_bot_expert_advisor,"
        "tauricresearch/tradingagents,TradeMaster-NTU/TradeMaster,"
        "TomatoFT/Forex-Trading-Automation-with-Deep-Reinforcement-Learning,"
        "joshyattridge/smart-money-concepts"
    )
    research_require_approval: bool = True
    research_user_agent: str = "ApexAIResearchBot/1.0"

    @field_validator("mt5_login", mode="before")
    @classmethod
    def _empty_login_to_none(cls, value):
        if value == "":
            return None
        return value


settings = Settings()
