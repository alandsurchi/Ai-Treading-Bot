from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.schemas.audit_log import AuditLogRead
from app.services.audit_logs import list_audit_logs

router = APIRouter(prefix="/audit-logs", dependencies=[Depends(require_roles("admin", "trader", "analyst"))])


@router.get("/", response_model=list[AuditLogRead])
async def get_audit_logs(
    limit: int = 100, db: AsyncSession = Depends(get_db)
) -> list[AuditLogRead]:
    return await list_audit_logs(db, limit=limit)
