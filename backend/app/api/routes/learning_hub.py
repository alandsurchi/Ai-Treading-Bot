from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.services.learning_hub import learning_feed

router = APIRouter(
    prefix="/learning-hub",
    dependencies=[Depends(require_roles("admin", "trader", "analyst"))],
)


@router.get("/feed")
async def get_learning_feed(
    search: str | None = Query(None, max_length=200),
    db: AsyncSession = Depends(get_db),
):
    return await learning_feed(db, search=search)
