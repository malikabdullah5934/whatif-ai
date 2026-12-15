"""Pydantic v2 request and response schemas for What-If Monte Carlo Simulation endpoints."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field


class SimulationRunRequest(BaseModel):
    model_run_id: uuid.UUID
    name: str | None = Field(default=None, max_length=255)
    horizon_days: int | None = Field(default=None, ge=7, le=90)
    n_simulations: int = Field(default=1000, ge=500, le=5000)
    price_change_pct: float = Field(default=0.0, ge=-50.0, le=100.0)
    target_discount_pct: float | None = Field(default=None, ge=0.0, le=80.0)
    unit_cost: float | None = Field(default=None, ge=0.0)
    demand_shock_pct: float = Field(default=0.0, ge=-50.0, le=50.0)
    revenue_target: float | None = Field(default=None, ge=0.0)


class SimulationSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    model_run_id: uuid.UUID
    name: str
    horizon_days: int
    n_simulations: int
    price_change_pct: float
    target_unit_price: float | None = None
    target_discount_pct: float
    unit_cost: float | None = None
    demand_shock_pct: float
    revenue_target: float | None = None
    baseline_total_units: float
    baseline_total_revenue: float | None = None
    p10_units: float
    p50_units: float
    p90_units: float
    p10_revenue: float | None = None
    p50_revenue: float | None = None
    p90_revenue: float | None = None
    var_95_revenue: float | None = None
    p10_profit: float | None = None
    p50_profit: float | None = None
    p90_profit: float | None = None
    prob_beat_baseline: float | None = None
    prob_shortfall: float | None = None
    provenance: str
    created_at: datetime


class SimulationDetailResponse(SimulationSummarySchema):
    result: dict[str, Any]


class SimulationListResponse(BaseModel):
    items: list[SimulationSummarySchema]
    total: int
    limit: int
    offset: int


class SimulationDeleteResponse(BaseModel):
    deleted: bool
    simulation_id: uuid.UUID
