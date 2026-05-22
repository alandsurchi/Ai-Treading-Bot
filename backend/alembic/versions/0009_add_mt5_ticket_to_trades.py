"""add mt5_ticket to trades

Revision ID: 0009_add_mt5_ticket
Revises: 0008_workflow_jobs
Create Date: 2026-05-18
"""

from alembic import op
import sqlalchemy as sa

revision = "0009_add_mt5_ticket"
down_revision = "0008_workflow_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("trades", sa.Column("mt5_ticket", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("trades", "mt5_ticket")
