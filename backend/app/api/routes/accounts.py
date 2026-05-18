from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.account import AccountCreate, AccountRead
from app.services.accounts import create_account, list_accounts

router = APIRouter(prefix="/accounts")


@router.get(
    "/",
    response_model=list[AccountRead],
    dependencies=[Depends(require_roles("admin", "trader"))],
)
async def get_accounts(db: AsyncSession = Depends(get_db)) -> list[AccountRead]:
    return await list_accounts(db)


@router.post(
    "/",
    response_model=AccountRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin"))],
)
async def post_account(
    payload: AccountCreate, db: AsyncSession = Depends(get_db)
) -> AccountRead:
    return await create_account(db, payload)
