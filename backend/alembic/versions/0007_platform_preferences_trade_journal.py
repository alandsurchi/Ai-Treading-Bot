"""platform preferences and trade journal columns

Revision ID: 0007_platform_prefs
Revises: 0006_backtest_risk_state
Create Date: 2026-05-13
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0007_platform_prefs"
down_revision = "0006_backtest_risk_state"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("data", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
            nullable=False,
        ),
    )
    op.execute(
        "INSERT INTO platform_preferences (id, data) "
        "SELECT 1, '{}'::jsonb WHERE NOT EXISTS (SELECT 1 FROM platform_preferences WHERE id = 1)"
    )

    op.add_column("trades", sa.Column("stop_loss", sa.Numeric(18, 8), nullable=True))
    op.add_column("trades", sa.Column("take_profit", sa.Numeric(18, 8), nullable=True))
    op.add_column("trades", sa.Column("strategy_name", sa.String(length=64), nullable=True))
    op.add_column("trades", sa.Column("confidence", sa.Integer(), nullable=True))
    op.add_column("trades", sa.Column("reasoning", sa.Text(), nullable=True))
    op.add_column("trades", sa.Column("screenshot_url", sa.String(length=512), nullable=True))
    op.add_column(
        "trades",
        sa.Column("execution_mode", sa.String(length=16), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("trades", "execution_mode")
    op.drop_column("trades", "screenshot_url")
    op.drop_column("trades", "reasoning")
    op.drop_column("trades", "confidence")
    op.drop_column("trades", "strategy_name")
    op.drop_column("trades", "take_profit")
    op.drop_column("trades", "stop_loss")
    op.drop_table("platform_preferences")
