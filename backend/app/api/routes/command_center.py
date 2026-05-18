from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.command_center import (
    CommandResult,
    CommandTextRequest,
    QuickActionRequest,
    UiPreferencesUpdate,
)
from app.services.command_center import (
    build_activity_feed,
    build_status_payload,
    handle_chat_command,
    handle_quick_action,
)
from app.services.platform_preferences import update_preferences_data

router = APIRouter(
    prefix="/command-center",
    dependencies=[Depends(require_roles("admin", "trader", "analyst"))],
)


@router.get("/status")
async def command_status(db: AsyncSession = Depends(get_db)):
    return await build_status_payload(db)


@router.get("/activity")
async def command_activity(limit: int = 40, db: AsyncSession = Depends(get_db)):
    return await build_activity_feed(db, limit=limit)


@router.post("/chat", response_model=CommandResult)
async def command_chat(
    payload: CommandTextRequest, db: AsyncSession = Depends(get_db)
) -> CommandResult:
    return await handle_chat_command(db, payload.text)


@router.post("/quick-action", response_model=CommandResult)
async def command_quick_action(
    payload: QuickActionRequest, db: AsyncSession = Depends(get_db)
) -> CommandResult:
    return await handle_quick_action(db, payload.action)


@router.patch("/ui-preferences")
async def patch_ui_preferences(
    payload: UiPreferencesUpdate, db: AsyncSession = Depends(get_db)
):
    patch: dict = {}
    if payload.selected_symbols is not None:
        patch["selected_symbols"] = [
            str(s).strip().upper() for s in payload.selected_symbols if str(s).strip()
        ]
    if payload.account_type_preference is not None:
        patch["account_type_preference"] = payload.account_type_preference
    if patch:
        await update_preferences_data(db, patch)
    return await build_status_payload(db)
