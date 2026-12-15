"""Pydantic v2 request and response schemas for Demand Forecasting endpoints."""

from datetime import date, datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ForecastTrainRequest(BaseModel):
    dataset_id: uuid.UUID
    horizon_days: int = Field(default=14, ge=7, le=90)
    product_id: str | None = Field(default=None, max_length=255)


class FeatureImportanceItem(BaseModel):
    feature: str
    importance: float


class ForecastPointSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    forecast_date: date
    product_id: str | None = None
    segment: str
    actual_units: float | None = None
    predicted_units: float
    predicted_revenue: float | None = None
    unit_price_used: float | None = None
    discount_used: float | None = None
    provenance: str


class ModelRunSummarySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    product_filter: str | None = None
    model_type: str
    baseline_model_type: str
    target_column: str
    horizon_days: int
    cadence_days: int
    training_rows: int
    validation_rows: int
    excluded_rows: int
    mae: float
    rmse: float
    mape: float | None = None
    r2_score: float
    baseline_mae: float
    baseline_rmse: float
    residual_std: float
    status: str
    provenance: str
    created_at: datetime


class ModelRunDetailResponse(ModelRunSummarySchema):
    feature_importance: list[FeatureImportanceItem]
    points: list[ForecastPointSchema]


class ModelRunListResponse(BaseModel):
    items: list[ModelRunSummarySchema]
    total: int
    limit: int
    offset: int


class ModelRunDeleteResponse(BaseModel):
    deleted: bool
    run_id: uuid.UUID


class DatasetProductsResponse(BaseModel):
    dataset_id: uuid.UUID
    products: list[str]
