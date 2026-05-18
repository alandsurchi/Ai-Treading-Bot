from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def write_audit_log(db: AsyncSession, event_type: str, message: str) -> None:
    log = AuditLog(event_type=event_type, message=message)
    db.add(log)
    await db.commit()
