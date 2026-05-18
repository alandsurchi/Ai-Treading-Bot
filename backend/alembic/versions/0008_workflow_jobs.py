"""workflow jobs and logs

Revision ID: 0008_workflow_jobs
Revises: 0007_platform_prefs
Create Date: 2026-05-18
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008_workflow_jobs"
down_revision = "0007_platform_prefs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workflow_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workflow_type", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("parameters", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("result_summary", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_workflow_jobs_workflow_type", "workflow_jobs", ["workflow_type"])
    op.create_index("ix_workflow_jobs_status", "workflow_jobs", ["status"])

    op.create_table(
        "workflow_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("workflow_jobs.id"), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=False, server_default="info"),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("context", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_workflow_logs_job_id", "workflow_logs", ["job_id"])
    op.create_index("ix_workflow_logs_event_type", "workflow_logs", ["event_type"])


def downgrade() -> None:
    op.drop_index("ix_workflow_logs_event_type", table_name="workflow_logs")
    op.drop_index("ix_workflow_logs_job_id", table_name="workflow_logs")
    op.drop_table("workflow_logs")

    op.drop_index("ix_workflow_jobs_status", table_name="workflow_jobs")
    op.drop_index("ix_workflow_jobs_workflow_type", table_name="workflow_jobs")
    op.drop_table("workflow_jobs")
