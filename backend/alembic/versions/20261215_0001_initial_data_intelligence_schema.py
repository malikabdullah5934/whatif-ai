"""Initial data intelligence schema (datasets, columns, quality reports, sales records)

Revision ID: 20261215_0001
Revises:
Create Date: 2026-12-15 00:00:00+00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261215_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONB_TYPE = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "datasets",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("column_count", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_datasets")),
    )
    op.create_index("ix_datasets_created_at", "datasets", ["created_at"], unique=False)
    op.create_index("ix_datasets_status", "datasets", ["status"], unique=False)

    op.create_table(
        "dataset_columns",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("column_name", sa.String(length=255), nullable=False),
        sa.Column("column_index", sa.Integer(), nullable=False),
        sa.Column("inferred_type", sa.String(length=32), nullable=False),
        sa.Column("semantic_role", sa.String(length=32), nullable=False),
        sa.Column("missing_count", sa.Integer(), nullable=False),
        sa.Column("missing_pct", sa.Float(), nullable=False),
        sa.Column("unique_count", sa.Integer(), nullable=False),
        sa.Column("invalid_numeric_count", sa.Integer(), nullable=False),
        sa.Column("invalid_date_count", sa.Integer(), nullable=False),
        sa.Column("stats_json", JSONB_TYPE, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_dataset_columns_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_columns")),
        sa.UniqueConstraint("dataset_id", "column_name", name="uq_dataset_columns_name"),
    )
    op.create_index(
        "ix_dataset_columns_dataset_index",
        "dataset_columns",
        ["dataset_id", "column_index"],
        unique=False,
    )

    op.create_table(
        "data_quality_reports",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("total_rows", sa.Integer(), nullable=False),
        sa.Column("total_columns", sa.Integer(), nullable=False),
        sa.Column("total_missing_cells", sa.Integer(), nullable=False),
        sa.Column("missing_pct", sa.Float(), nullable=False),
        sa.Column("duplicate_rows", sa.Integer(), nullable=False),
        sa.Column("unique_products", sa.Integer(), nullable=True),
        sa.Column("unique_stores", sa.Integer(), nullable=True),
        sa.Column("date_min", sa.Date(), nullable=True),
        sa.Column("date_max", sa.Date(), nullable=True),
        sa.Column("invalid_numeric_cells", sa.Integer(), nullable=False),
        sa.Column("invalid_date_cells", sa.Integer(), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False),
        sa.Column("score_breakdown_json", JSONB_TYPE, nullable=False),
        sa.Column("warnings_json", JSONB_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_data_quality_reports_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_data_quality_reports")),
        sa.UniqueConstraint("dataset_id", name="uq_data_quality_reports_dataset_id"),
    )

    op.create_table(
        "sales_records",
        sa.Column("id", BIGINT_PK, autoincrement=True, nullable=False),
        sa.Column("dataset_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=True),
        sa.Column("product_id", sa.String(length=255), nullable=True),
        sa.Column("store_id", sa.String(length=255), nullable=True),
        sa.Column("units_sold", sa.Float(), nullable=True),
        sa.Column("unit_price", sa.Float(), nullable=True),
        sa.Column("discount", sa.Float(), nullable=True),
        sa.Column("revenue", sa.Float(), nullable=True),
        sa.Column("cost", sa.Float(), nullable=True),
        sa.Column("is_duplicate", sa.Boolean(), nullable=False),
        sa.Column("has_validation_issue", sa.Boolean(), nullable=False),
        sa.Column("raw_row_json", JSONB_TYPE, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_sales_records_dataset_id_datasets"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sales_records")),
    )
    op.create_index(
        "ix_sales_records_dataset_row",
        "sales_records",
        ["dataset_id", "row_number"],
        unique=False,
    )
    op.create_index(
        "ix_sales_records_dataset_date",
        "sales_records",
        ["dataset_id", "transaction_date"],
        unique=False,
    )
    op.create_index(
        "ix_sales_records_dataset_product",
        "sales_records",
        ["dataset_id", "product_id"],
        unique=False,
    )
    op.create_index(
        "ix_sales_records_dataset_store",
        "sales_records",
        ["dataset_id", "store_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_sales_records_dataset_store", table_name="sales_records")
    op.drop_index("ix_sales_records_dataset_product", table_name="sales_records")
    op.drop_index("ix_sales_records_dataset_date", table_name="sales_records")
    op.drop_index("ix_sales_records_dataset_row", table_name="sales_records")
    op.drop_table("sales_records")

    op.drop_table("data_quality_reports")

    op.drop_index("ix_dataset_columns_dataset_index", table_name="dataset_columns")
    op.drop_table("dataset_columns")

    op.drop_index("ix_datasets_status", table_name="datasets")
    op.drop_index("ix_datasets_created_at", table_name="datasets")
    op.drop_table("datasets")
