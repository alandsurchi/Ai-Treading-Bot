"""add AI tables: skills, trade_reflections, ai_memories, strategy_performance, confidence_history

Revision ID: 0010_add_ai_tables
Revises: 0009_add_mt5_ticket
Create Date: 2026-05-22
"""

from alembic import op
import sqlalchemy as sa

revision = "0010_add_ai_tables"
down_revision = "0009_add_mt5_ticket"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False, index=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("source_type", sa.String(length=40), nullable=True),
        sa.Column("source_path", sa.String(length=255), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("extracted_rules", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("extracted_patterns", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("successful_usage_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_usage_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("embedding_id", sa.String(length=64), nullable=True, index=True),
        sa.Column("related_symbols", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("related_timeframes", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "trade_reflections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trade_id", sa.Integer(), nullable=False, index=True),
        sa.Column("outcome", sa.String(length=20), nullable=True),
        sa.Column("quality_label", sa.String(length=50), nullable=True),
        sa.Column("quality_labels", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("confidence_before", sa.Float(), nullable=False, server_default="0"),
        sa.Column("confidence_after", sa.Float(), nullable=False, server_default="0"),
        sa.Column("confidence_accuracy", sa.Float(), nullable=True),
        sa.Column("market_conditions", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("successful_elements", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("mistakes", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("indicators", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("pnl", sa.Float(), nullable=True),
        sa.Column("execution_quality", sa.String(length=100), nullable=True),
        sa.Column("lesson_learned", sa.Text(), nullable=True),
        sa.Column("future_improvement", sa.Text(), nullable=True),
        sa.Column("should_have_waited", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("skill_updates", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "ai_memories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("memory_type", sa.String(length=80), nullable=False, index=True),
        sa.Column("content", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("tags", sa.JSON(), nullable=True, server_default=sa.text("'[]'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "strategy_performance",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("strategy_name", sa.String(length=120), nullable=False, index=True),
        sa.Column("backtest_id", sa.Integer(), nullable=True),
        sa.Column("metrics", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "confidence_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("skill_id", sa.Integer(), nullable=True, index=True),
        sa.Column("trade_id", sa.Integer(), nullable=True, index=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("confidence_history")
    op.drop_table("strategy_performance")
    op.drop_table("ai_memories")
    op.drop_table("trade_reflections")
    op.drop_table("skills")
