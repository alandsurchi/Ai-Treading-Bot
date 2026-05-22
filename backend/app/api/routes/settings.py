from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.settings import (
    KillSwitchUpdate,
    PlatformPreferencesPatch,
    SettingsRead,
)
from app.services.platform_preferences import (
    build_merged_settings,
    get_preferences_data,
    update_preferences_data,
)
from app.services.risk_state import get_risk_state, set_kill_switch

router = APIRouter(prefix="/settings", dependencies=[Depends(require_roles("admin"))])


def _settings_read(db_prefs: dict, cfg, risk) -> SettingsRead:
    sel = db_prefs.get("selected_symbols")
    if not isinstance(sel, list):
        sel = []
    auto_learn = db_prefs.get("auto_learning_enabled")
    if auto_learn is None:
        auto_learn = cfg.auto_learning_enabled
    return SettingsRead(
        execution_mode=cfg.execution_mode,
        auto_trading_enabled=cfg.auto_trading_enabled,
        research_allowlist_domains=cfg.research_allowlist_domains,
        research_allowlist_github=cfg.research_allowlist_github,
        knowledge_storage_dir=cfg.knowledge_storage_dir,
        research_workspace_dir=cfg.research_workspace_dir,
        research_reports_dir=cfg.research_reports_dir,
        ollama_url=cfg.ollama_url,
        ollama_model=cfg.ollama_model,
        ollama_temperature=cfg.ollama_temperature,
        ollama_timeout_seconds=cfg.ollama_timeout_seconds,
        kill_switch_enabled=risk.kill_switch_enabled,
        mt5_login=cfg.mt5_login,
        mt5_password_set=bool(cfg.mt5_password),
        mt5_server=cfg.mt5_server,
        
        risk_max_notional=cfg.risk_max_notional,
        risk_min_quantity=cfg.risk_min_quantity,
        risk_max_spread=cfg.risk_max_spread,
        risk_max_slippage=cfg.risk_max_slippage,
        risk_daily_loss_limit=cfg.risk_daily_loss_limit,
        risk_max_drawdown_percent=cfg.risk_max_drawdown_percent,
        operational_mode=str(db_prefs.get("operational_mode", "idle")),
        selected_symbols=[str(x).upper() for x in sel],
        account_type_preference=str(db_prefs.get("account_type_preference", "demo")),
        auto_learning_enabled=bool(auto_learn),
        study_schedule_cron=db_prefs.get("study_schedule_cron") or cfg.study_schedule_cron,
        strategy_symbols=cfg.strategy_symbols,
        strategy_timeframes=cfg.strategy_timeframes,
        strategy_min_confidence=cfg.strategy_min_confidence,
        strategy_default_quantity=cfg.strategy_default_quantity,
    )


@router.get("/", response_model=SettingsRead)
async def get_settings(db: AsyncSession = Depends(get_db)) -> SettingsRead:
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    risk = await get_risk_state(db)
    return _settings_read(prefs, cfg, risk)


@router.patch("/preferences", response_model=SettingsRead)
async def patch_preferences(
    payload: PlatformPreferencesPatch, db: AsyncSession = Depends(get_db)
) -> SettingsRead:
    patch = payload.model_dump(exclude_unset=True)
    await update_preferences_data(db, patch)
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    risk = await get_risk_state(db)
    return _settings_read(prefs, cfg, risk)


@router.post("/kill-switch", response_model=SettingsRead)
async def update_kill_switch(
    payload: KillSwitchUpdate, db: AsyncSession = Depends(get_db)
) -> SettingsRead:
    risk = await set_kill_switch(db, payload.enabled)
    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    return _settings_read(prefs, cfg, risk)


from pydantic import BaseModel

class MT5TestRequest(BaseModel):
    mt5_login: int | None = None
    mt5_password: str | None = None
    mt5_server: str | None = None
    

class MT5TestResponse(BaseModel):
    success: bool
    message: str

@router.post("/test-mt5", response_model=MT5TestResponse)
async def test_mt5_connection(
    payload: MT5TestRequest, db: AsyncSession = Depends(get_db)
) -> MT5TestResponse:
    from app.market_data.mt5_client import MT5Client
    from app.core.config import settings

    prefs = await get_preferences_data(db)
    cfg = build_merged_settings(prefs)
    
    # Override with payload if provided
    update_dict = {}
    if payload.mt5_login is not None: update_dict["mt5_login"] = payload.mt5_login
    if payload.mt5_password is not None: update_dict["mt5_password"] = payload.mt5_password
    if payload.mt5_server is not None: update_dict["mt5_server"] = payload.mt5_server
    
    test_cfg = cfg.model_copy(update=update_dict)
    
    client = MT5Client(test_cfg)
    try:
        client.connect()
        # Fetch account info to verify login
        info = client._mt5.account_info()
        if info is None:
            return MT5TestResponse(success=False, message="Connected to terminal, but failed to retrieve account info. Check login and password.")
        return MT5TestResponse(success=True, message=f"Successfully connected to account {info.login} ({info.name}) on {info.server}")
    except Exception as e:
        return MT5TestResponse(success=False, message=str(e))
    finally:
        client.shutdown()
