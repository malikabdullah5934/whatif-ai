"""SQLAlchemy 2.0 ORM models for trained demand forecast runs and forecast points."""

from datetime import date, datetime, timezone
from typing import Any
import uuid

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.types import BigIntPK, JSONBType


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ModelRun(Base):
    """Persisted demand forecasting model run, evaluation metrics, and artifact pointer."""

    __tablename__ = "model_runs"
    __table_args__ = (
        Index("ix_model_runs_dataset_created", "dataset_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_filter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default="xgboost_regressor"
    )
    baseline_model_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default="ridge_regression"
    )
    target_column: Mapped[str] = mapped_column(
        String(64), nullable=False, default="units_sold"
    )
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)
    cadence_days: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    training_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    validation_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    excluded_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Out-of-sample validation metrics (strictly chronological holdout)
    mae: Mapped[float] = mapped_column(Float, nullable=False)
    rmse: Mapped[float] = mapped_column(Float, nullable=False)
    mape: Mapped[float | None] = mapped_column(Float, nullable=True)
    r2_score: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_mae: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_rmse: Mapped[float] = mapped_column(Float, nullable=False)
    residual_std: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    residuals_json: Mapped[list[float]] = mapped_column(
        JSONBType, nullable=False, default=list
    )
    feature_importance_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONBType, nullable=False, default=list
    )
    artifact_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ready")
    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ml_forecast"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    points: Mapped[list["ForecastPoint"]] = relationship(
        back_populates="model_run",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ForecastPoint.forecast_date",
    )


class ForecastPoint(Base):
    """Individual chronological point (train, validation, or future ML forecast)."""

    __tablename__ = "forecast_points"
    __table_args__ = (
        Index("ix_forecast_points_run_date", "model_run_id", "forecast_date"),
    )

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    model_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("model_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False)
    product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    segment: Mapped[str] = mapped_column(String(24), nullable=False)  # train | validation | future
    actual_units: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_units: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_price_used: Mapped[float | None] = mapped_column(Float, nullable=True)
    discount_used: Mapped[float | None] = mapped_column(Float, nullable=True)
    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="ml_forecast"
    )

    model_run: Mapped["ModelRun"] = relationship(back_populates="points")
