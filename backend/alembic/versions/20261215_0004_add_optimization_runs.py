"""Add optimization_runs table for Milestone 5 Constrained Decision Optimizer

Revision ID: 20261215_0004
Revises: 20261215_0003
Create Date: 2026-12-15 16:00:00+00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0004"
down_revision: Union[str, None] = "20261215_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB_TYPE = sa.JSON().with_variant(
    postgresql.JSONB(astext_type=sa.Text()), "postgresql"
)


def upgrade() -> None:
    op.create_table(
        "optimization_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("model_run_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("objective", sa.String(length=32), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("min_price_change_pct", sa.Float(), nullable=False),
        sa.Column("max_price_change_pct", sa.Float(), nullable=False),
        sa.Column("min_discount_pct", sa.Float(), nullable=False),
        sa.Column("max_discount_pct", sa.Float(), nullable=False),
        sa.Column("unit_cost", sa.Float(), nullable=True),
        sa.Column("min_margin_pct", sa.Float(), nullable=True),
        sa.Column("min_volume_ratio", sa.Float(), nullable=False),
        sa.Column("optimal_price_change_pct", sa.Float(), nullable=True),
        sa.Column("optimal_discount_pct", sa.Float(), nullable=True),
        sa.Column("optimal_effective_price", sa.Float(), nullable=True),
        sa.Column("baseline_units", sa.Float(), nullable=False),
        sa.Column("baseline_revenue", sa.Float(), nullable=True),
        sa.Column("baseline_profit", sa.Float(), nullable=True),
        sa.Column("optimal_units", sa.Float(), nullable=True),
        sa.Column("optimal_revenue", sa.Float(), nullable=True),
        sa.Column("optimal_profit", sa.Float(), nullable=True),
        sa.Column("revenue_lift_pct", sa.Float(), nullable=True),
        sa.Column("profit_lift_pct", sa.Float(), nullable=True),
        sa.Column("constraints_satisfied", sa.Boolean(), nullable=False),
        sa.Column("provenance", sa.String(length=32), nullable=False),
        sa.Column("result_json", JSONB_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_optimization_runs_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["model_run_id"],
            ["model_runs.id"],
            name=op.f("fk_optimization_runs_model_run_id_model_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_optimization_runs")),
    )
    op.create_index(
        "ix_optimization_runs_dataset_created",
        "optimization_runs",
        ["dataset_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_optimization_runs_model_created",
        "optimization_runs",
        ["model_run_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_optimization_runs_model_created", table_name="optimization_runs")
    op.drop_index("ix_optimization_runs_dataset_created", table_name="optimization_runs")
    op.drop_table("optimization_runs")
