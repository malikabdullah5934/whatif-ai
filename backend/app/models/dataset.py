"""SQLAlchemy 2.0 ORM models for dataset ingestion, profiling, and sales records."""

from datetime import date, datetime, timezone
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import BigIntPK, JSONBType


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Dataset(Base):
    """Represents an uploaded historical sales file and its ingestion lifecycle."""

    __tablename__ = "datasets"
    __table_args__ = (
        Index("ix_datasets_created_at", "created_at"),
        Index("ix_datasets_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="processing"
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    column_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

    columns: Mapped[list["DatasetColumn"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="DatasetColumn.column_index",
    )
    quality_report: Mapped["DataQualityReport | None"] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    sales_records: Mapped[list["SalesRecord"]] = relationship(
        back_populates="dataset",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DatasetColumn(Base):
    """Detected schema metadata, semantic role, and per-column quality diagnostics."""

    __tablename__ = "dataset_columns"
    __table_args__ = (
        UniqueConstraint("dataset_id", "column_name", name="uq_dataset_columns_name"),
        Index("ix_dataset_columns_dataset_index", "dataset_id", "column_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    column_name: Mapped[str] = mapped_column(String(255), nullable=False)
    column_index: Mapped[int] = mapped_column(Integer, nullable=False)
    inferred_type: Mapped[str] = mapped_column(String(32), nullable=False)
    semantic_role: Mapped[str] = mapped_column(
        String(32), nullable=False, default="other"
    )
    missing_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unique_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_numeric_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    invalid_date_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stats_json: Mapped[dict[str, Any] | None] = mapped_column(JSONBType, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    dataset: Mapped["Dataset"] = relationship(back_populates="columns")


class DataQualityReport(Base):
    """Dataset-level profiling summary and transparent data quality score."""

    __tablename__ = "data_quality_reports"
    __table_args__ = (
        UniqueConstraint("dataset_id", name="uq_data_quality_reports_dataset_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    total_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_columns: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_missing_cells: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    missing_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unique_products: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unique_stores: Mapped[int | None] = mapped_column(Integer, nullable=True)
    date_min: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_max: Mapped[date | None] = mapped_column(Date, nullable=True)
    invalid_numeric_cells: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    invalid_date_cells: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    score_breakdown_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType, nullable=False, default=dict
    )
    warnings_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONBType, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    dataset: Mapped["Dataset"] = relationship(back_populates="quality_report")


class SalesRecord(Base):
    """Normalized retail sales row preserving the exact unedited raw source values."""

    __tablename__ = "sales_records"
    __table_args__ = (
        Index("ix_sales_records_dataset_row", "dataset_id", "row_number"),
        Index("ix_sales_records_dataset_date", "dataset_id", "transaction_date"),
        Index("ix_sales_records_dataset_product", "dataset_id", "product_id"),
        Index("ix_sales_records_dataset_store", "dataset_id", "store_id"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    store_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    units_sold: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    discount: Mapped[float | None] = mapped_column(Float, nullable=True)
    revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_validation_issue: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    raw_row_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    dataset: Mapped["Dataset"] = relationship(back_populates="sales_records")
