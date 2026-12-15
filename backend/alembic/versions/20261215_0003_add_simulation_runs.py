"""Add simulation_runs table for Milestone 4 What-If Monte Carlo simulations

Revision ID: 20261215_0003
Revises: 20261215_0002
Create Date: 2026-12-15 15:00:00+00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0003"
down_revision: Union[str, None] = "20261215_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB_TYPE = sa.JSON().with_variant(
    postgresql.JSONB(astext_type=sa.Text()), "postgresql"
)


def upgrade() -> None:
    op.create_table(
        "simulation_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("model_run_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("n_simulations", sa.Integer(), nullable=False),
        sa.Column("price_change_pct", sa.Float(), nullable=False),
        sa.Column("target_unit_price", sa.Float(), nullable=True),
        sa.Column("target_discount_pct", sa.Float(), nullable=False),
        sa.Column("unit_cost", sa.Float(), nullable=True),
        sa.Column("demand_shock_pct", sa.Float(), nullable=False),
        sa.Column("revenue_target", sa.Float(), nullable=True),
        sa.Column("baseline_total_units", sa.Float(), nullable=False),
        sa.Column("baseline_total_revenue", sa.Float(), nullable=True),
        sa.Column("p10_units", sa.Float(), nullable=False),
        sa.Column("p50_units", sa.Float(), nullable=False),
        sa.Column("p90_units", sa.Float(), nullable=False),
        sa.Column("p10_revenue", sa.Float(), nullable=True),
        sa.Column("p50_revenue", sa.Float(), nullable=True),
        sa.Column("p90_revenue", sa.Float(), nullable=True),
        sa.Column("var_95_revenue", sa.Float(), nullable=True),
        sa.Column("p10_profit", sa.Float(), nullable=True),
        sa.Column("p50_profit", sa.Float(), nullable=True),
        sa.Column("p90_profit", sa.Float(), nullable=True),
        sa.Column("prob_beat_baseline", sa.Float(), nullable=True),
        sa.Column("prob_shortfall", sa.Float(), nullable=True),
        sa.Column("provenance", sa.String(length=32), nullable=False),
        sa.Column("result_json", JSONB_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_simulation_runs_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["model_run_id"],
            ["model_runs.id"],
            name=op.f("fk_simulation_runs_model_run_id_model_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_simulation_runs")),
    )
    op.create_index(
        "ix_simulation_runs_dataset_created",
        "simulation_runs",
        ["dataset_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_simulation_runs_model_created",
        "simulation_runs",
        ["model_run_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_simulation_runs_model_created", table_name="simulation_runs")
    op.drop_index("ix_simulation_runs_dataset_created", table_name="simulation_runs")
    op.drop_table("simulation_runs")
