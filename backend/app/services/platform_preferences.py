from __future__ import annotations

from copy import deepcopy

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.models.platform_preference import PlatformPreference

PREFS_ROW_ID = 1


async def _get_or_create_row(db: AsyncSession) -> PlatformPreference:
    result = await db.execute(
        select(PlatformPreference).where(PlatformPreference.id == PREFS_ROW_ID)
    )
    row = result.scalar_one_or_none()
    if row is None:
        row = PlatformPreference(id=PREFS_ROW_ID, data={})
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


async def get_preferences_data(db: AsyncSession) -> dict:
    row = await _get_or_create_row(db)
    return deepcopy(row.data or {})


async def update_preferences_data(
    db: AsyncSession, patch: dict, *, merge: bool = True
) -> dict:
    row = await _get_or_create_row(db)
    data = deepcopy(row.data or {})
    if merge:
        for key, value in patch.items():
            if value is None:
                data.pop(key, None)
            else:
                data[key] = value
    else:
        data = patch
    row.data = data
    await db.commit()
    await db.refresh(row)
    return deepcopy(data)


def build_merged_settings(prefs: dict) -> Settings:
    allowed = set(Settings.model_fields)
    update: dict = {}
    for key, value in prefs.items():
        if key not in allowed or value is None:
            continue
        update[key] = value
    return settings.model_copy(update=update)
