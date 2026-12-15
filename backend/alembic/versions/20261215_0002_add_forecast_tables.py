"""Add model_runs and forecast_points tables for Milestone 3 demand forecasting

Revision ID: 20261215_0002
Revises: 20261215_0001
Create Date: 2026-12-15 12:00:00+00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0002"
down_revision: Union[str, None] = "20261215_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB_TYPE = sa.JSON().with_variant(
    postgresql.JSONB(astext_type=sa.Text()), "postgresql"
)
BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "model_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_filter", sa.String(length=255), nullable=True),
        sa.Column("model_type", sa.String(length=64), nullable=False),
        sa.Column("baseline_model_type", sa.String(length=64), nullable=False),
        sa.Column("target_column", sa.String(length=64), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("cadence_days", sa.Integer(), nullable=False),
        sa.Column("training_rows", sa.Integer(), nullable=False),
        sa.Column("validation_rows", sa.Integer(), nullable=False),
        sa.Column("excluded_rows", sa.Integer(), nullable=False),
        sa.Column("mae", sa.Float(), nullable=False),
        sa.Column("rmse", sa.Float(), nullable=False),
        sa.Column("mape", sa.Float(), nullable=True),
        sa.Column("r2_score", sa.Float(), nullable=False),
        sa.Column("baseline_mae", sa.Float(), nullable=False),
        sa.Column("baseline_rmse", sa.Float(), nullable=False),
        sa.Column("residual_std", sa.Float(), nullable=False),
        sa.Column("residuals_json", JSONB_TYPE, nullable=False),
        sa.Column("feature_importance_json", JSONB_TYPE, nullable=False),
        sa.Column("artifact_path", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("provenance", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_model_runs_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_model_runs")),
    )
    op.create_index(
        "ix_model_runs_dataset_created",
        "model_runs",
        ["dataset_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "forecast_points",
        sa.Column("id", BIGINT_PK, autoincrement=True, nullable=False),
        sa.Column("model_run_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("forecast_date", sa.Date(), nullable=False),
        sa.Column("product_id", sa.String(length=255), nullable=True),
        sa.Column("segment", sa.String(length=24), nullable=False),
        sa.Column("actual_units", sa.Float(), nullable=True),
        sa.Column("predicted_units", sa.Float(), nullable=False),
        sa.Column("predicted_revenue", sa.Float(), nullable=True),
        sa.Column("unit_price_used", sa.Float(), nullable=True),
        sa.Column("discount_used", sa.Float(), nullable=True),
        sa.Column("provenance", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(
            ["model_run_id"],
            ["model_runs.id"],
            name=op.f("fk_forecast_points_model_run_id_model_runs"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_forecast_points")),
    )
    op.create_index(
        "ix_forecast_points_run_date",
        "forecast_points",
        ["model_run_id", "forecast_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_forecast_points_run_date", table_name="forecast_points")
    op.drop_table("forecast_points")
    op.drop_index("ix_model_runs_dataset_created", table_name="model_runs")
    op.drop_table("model_runs")
