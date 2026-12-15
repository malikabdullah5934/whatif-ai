"""SQLAlchemy 2.0 ORM model for persisted What-If Monte Carlo simulation runs."""

from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JSONBType


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SimulationRun(Base):
    """Persisted What-If scenario and residual-calibrated Monte Carlo risk run."""

    __tablename__ = "simulation_runs"
    __table_args__ = (
        Index("ix_simulation_runs_dataset_created", "dataset_id", "created_at"),
        Index("ix_simulation_runs_model_created", "model_run_id", "created_at"),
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
    horizon_days: Mapped[int] = mapped_column(Integer, nullable=False, default=14)
    n_simulations: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)

    # User-specified decision levers
    price_change_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    target_unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_discount_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unit_cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    demand_shock_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    revenue_target: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Baseline (ml_forecast) totals over the same horizon
    baseline_total_units: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_total_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Monte Carlo outcome quantiles & risk metrics
    p10_units: Mapped[float] = mapped_column(Float, nullable=False)
    p50_units: Mapped[float] = mapped_column(Float, nullable=False)
    p90_units: Mapped[float] = mapped_column(Float, nullable=False)
    p10_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    p50_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    p90_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)
    var_95_revenue: Mapped[float | None] = mapped_column(Float, nullable=True)

    p10_profit: Mapped[float | None] = mapped_column(Float, nullable=True)
    p50_profit: Mapped[float | None] = mapped_column(Float, nullable=True)
    p90_profit: Mapped[float | None] = mapped_column(Float, nullable=True)

    prob_beat_baseline: Mapped[float | None] = mapped_column(Float, nullable=True)
    prob_shortfall: Mapped[float | None] = mapped_column(Float, nullable=True)

    provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="monte_carlo_simulation"
    )
    result_json: Mapped[dict[str, Any]] = mapped_column(
        JSONBType, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
