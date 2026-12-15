"""SQLAlchemy 2.0 ORM model for persisted Constrained Decision Optimization runs."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JSONBType


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class OptimizationRun(Base):
    """Persisted SciPy constrained pricing/discount optimization run with TreeSHAP explanations."""

    __tablename__ = "optimization_runs"
    __table_args__ = (
        Index("ix_optimization_runs_dataset_created", "dataset_id", "created_at"),
        Index("ix_optimization_runs_model_created", "model_run_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
    )
    model_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("model_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    objective: Mapped[str] = mapped_column(
        String(32), nullable=False, default="maximize_revenue"
    )
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)

    # Search bounds & business guardrails
    min_price_change_pct: Mapped[float] = mapped_column(Float, nullable=False, default=-25.0)
    max_price_change_pct: Mapped[float] = mapped_column(Float, nullable=False, default=25.0)
    min_discount_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    max_discount_pct: Mapped[float] = mapped_column(Float, nullable=False, default=30.0)
    unit_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_margin_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_volume_ratio: Mapped[float] = mapped_column(Float, nullable=False, default=0.8)

    # Optimal decision variables
    optimal_price_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    optimal_discount_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    optimal_effective_price: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Baseline vs. Optimal outcomes
    baseline_units: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    baseline_profit: Mapped[float | None] = mapped_column(Float, nullable=True)

    optimal_units: Mapped[float | None] = mapped_column(Float, nullable=True)
    optimal_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    optimal_profit: Mapped[float | None] = mapped_column(Float, nullable=True)

    revenue_lift_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    profit_lift_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    constraints_satisfied: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="constrained_optimization"
    )
    result_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
