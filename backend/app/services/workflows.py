from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workflow_job import WorkflowJob
from app.models.workflow_log import WorkflowLog


async def create_workflow_job(
    db: AsyncSession,
    workflow_type: str,
    parameters: dict | None = None,
) -> WorkflowJob:
    """Create a new workflow job."""
    job = WorkflowJob(
        workflow_type=workflow_type,
        status="pending",
        parameters=parameters or {},
    )
    db.add(job)
    await db.flush()
    await db.commit()
    return job


async def start_workflow_job(db: AsyncSession, job_id: int) -> WorkflowJob:
    """Mark a workflow job as started."""
    stmt = select(WorkflowJob).where(WorkflowJob.id == job_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job:
        job.status = "running"
        job.started_at = datetime.utcnow()
        await db.commit()
    return job


async def log_workflow_event(
    db: AsyncSession,
    job_id: int,
    event_type: str,
    message: str,
    level: str = "info",
    context: dict | None = None,
) -> WorkflowLog:
    """Log a workflow event."""
    log = WorkflowLog(
        job_id=job_id,
        event_type=event_type,
        message=message,
        level=level,
        context=context or {},
    )
    db.add(log)
    await db.flush()
    await db.commit()
    return log


async def update_workflow_progress(
    db: AsyncSession,
    job_id: int,
    progress_percent: int,
) -> WorkflowJob:
    """Update workflow job progress."""
    stmt = select(WorkflowJob).where(WorkflowJob.id == job_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job:
        job.progress_percent = min(100, max(0, progress_percent))
        await db.commit()
    return job


async def complete_workflow_job(
    db: AsyncSession,
    job_id: int,
    result_summary: str | None = None,
) -> WorkflowJob:
    """Mark a workflow job as completed."""
    stmt = select(WorkflowJob).where(WorkflowJob.id == job_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job:
        job.status = "completed"
        job.progress_percent = 100
        job.completed_at = datetime.utcnow()
        job.result_summary = result_summary
        await db.commit()
    return job


async def fail_workflow_job(
    db: AsyncSession,
    job_id: int,
    error_message: str,
) -> WorkflowJob:
    """Mark a workflow job as failed."""
    stmt = select(WorkflowJob).where(WorkflowJob.id == job_id)
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job:
        job.status = "failed"
        job.completed_at = datetime.utcnow()
        job.error_message = error_message
        await db.commit()
    return job


async def get_workflow_job(db: AsyncSession, job_id: int) -> WorkflowJob | None:
    """Get a workflow job by ID."""
    stmt = select(WorkflowJob).where(WorkflowJob.id == job_id)
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_latest_workflow_job(
    db: AsyncSession,
    workflow_type: str,
) -> WorkflowJob | None:
    """Get the most recent workflow job of a given type."""
    stmt = (
        select(WorkflowJob)
        .where(WorkflowJob.workflow_type == workflow_type)
        .order_by(WorkflowJob.created_at.desc())
        .limit(1)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


async def get_workflow_logs(
    db: AsyncSession,
    job_id: int,
    limit: int = 100,
) -> list[WorkflowLog]:
    """Get logs for a workflow job."""
    stmt = (
        select(WorkflowLog)
        .where(WorkflowLog.job_id == job_id)
        .order_by(WorkflowLog.created_at.asc())
        .limit(limit)
    )
    return (await db.execute(stmt)).scalars().all()
