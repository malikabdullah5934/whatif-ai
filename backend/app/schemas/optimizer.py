"""Pydantic v2 schemas for Constrained Decision Optimizer & Explainable AI endpoints."""

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field


class OptimizationRunRequest(BaseModel):
    model_run_id: uuid.UUID
    name: str | None = Field(default=None, max_length=255)
    objective: Literal["maximize_revenue", "maximize_profit"] = "maximize_revenue"
    horizon_days: int | None = Field(default=None, ge=7, le=90)
    min_price_change_pct: float = Field(default=-25.0, ge=-50.0, le=100.0)
    max_price_change_pct: float = Field(default=25.0, ge=-50.0, le=100.0)
    min_discount_pct: float = Field(default=0.0, ge=0.0, le=80.0)
    max_discount_pct: float = Field(default=30.0, ge=0.0, le=80.0)
    unit_cost: float | None = Field(default=None, ge=0.0)
    min_margin_pct: float | None = Field(default=None, ge=0.0, le=95.0)
    min_volume_ratio: float = Field(default=0.8, ge=0.0, le=2.0)


class OptimizationSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    model_run_id: uuid.UUID
    name: str
    objective: str
    horizon_days: int
    min_price_change_pct: float
    max_price_change_pct: float
    min_discount_pct: float
    max_discount_pct: float
    unit_cost: float | None
    min_margin_pct: float | None
    min_volume_ratio: float
    optimal_price_change_pct: float | None
    optimal_discount_pct: float | None
    optimal_effective_price: float | None
    baseline_units: float
    baseline_revenue: float | None
    baseline_profit: float | None
    optimal_units: float | None
    optimal_revenue: float | None
    optimal_profit: float | None
    revenue_lift_pct: float | None
    profit_lift_pct: float | None
    constraints_satisfied: bool
    provenance: str
    created_at: datetime


class OptimizationDetailResponse(OptimizationSummaryResponse):
    result: dict[str, Any] = Field(default_factory=dict)


class OptimizationListResponse(BaseModel):
    items: list[OptimizationSummaryResponse]
    total: int
    limit: int
    offset: int


class OptimizationDeleteResponse(BaseModel):
    deleted: bool
    optimization_id: uuid.UUID


class ModelExplainResponse(BaseModel):
    model_run_id: uuid.UUID
    dataset_id: uuid.UUID
    horizon_days: int
    provenance: str = "ml_explainability"
    explanation: dict[str, Any]
