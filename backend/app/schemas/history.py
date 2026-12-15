"""Pydantic v2 schemas for Scenario History & Executive Export endpoints."""

from datetime import datetime
import uuid

from pydantic import BaseModel


class ModelAccuracyPoint(BaseModel):
    model_run_id: uuid.UUID
    dataset_id: uuid.UUID
    dataset_name: str | None
    model_type: str
    horizon_days: int
    mae: float
    rmse: float
    mape: float | None
    r2_score: float
    baseline_mae: float
    baseline_rmse: float
    created_at: datetime


class HistorySummaryResponse(BaseModel):
    total_datasets: int
    total_model_runs: int
    total_simulations: int
    total_optimizations: int
    feasible_optimizations: int
    model_accuracy_trend: list[ModelAccuracyPoint]
