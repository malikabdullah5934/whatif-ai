"""Pydantic v2 request/response schemas for Dataset Data Intelligence endpoints."""

from datetime import date, datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict


class DatasetColumnSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    column_name: str
    column_index: int
    inferred_type: str
    semantic_role: str
    missing_count: int
    missing_pct: float
    unique_count: int
    invalid_numeric_count: int
    invalid_date_count: int
    stats_json: dict[str, Any] | None = None


class ValidationWarningSchema(BaseModel):
    code: str
    severity: str
    column: str | None = None
    message: str


class DateRangeSchema(BaseModel):
    min: date | None = None
    max: date | None = None


class DatasetSummarySchema(BaseModel):
    id: uuid.UUID
    name: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    status: str
    row_count: int
    column_count: int
    quality_score: float | None = None
    created_at: datetime
    updated_at: datetime


class DatasetListResponse(BaseModel):
    items: list[DatasetSummarySchema]
    total: int
    limit: int
    offset: int


class DatasetProfileResponse(BaseModel):
    dataset_id: uuid.UUID
    dataset_name: str
    status: str
    total_rows: int
    total_columns: int
    total_missing_cells: int
    missing_pct: float
    duplicate_rows: int
    unique_products: int | None = None
    unique_stores: int | None = None
    date_range: DateRangeSchema
    invalid_numeric_cells: int
    invalid_date_cells: int
    quality_score: float
    score_breakdown: dict[str, Any]
    warnings: list[ValidationWarningSchema]
    columns: list[DatasetColumnSchema]
    created_at: datetime


class DatasetDetailResponse(BaseModel):
    id: uuid.UUID
    name: str
    original_filename: str
    file_format: str
    file_size_bytes: int
    status: str
    row_count: int
    column_count: int
    error_message: str | None = None
    quality_score: float | None = None
    created_at: datetime
    updated_at: datetime
    columns: list[DatasetColumnSchema]


class DatasetUploadResponse(BaseModel):
    dataset: DatasetDetailResponse
    profile: DatasetProfileResponse


class PreviewRowSchema(BaseModel):
    row_number: int
    is_duplicate: bool
    has_validation_issue: bool
    data: dict[str, Any]


class DatasetPreviewResponse(BaseModel):
    dataset_id: uuid.UUID
    columns: list[str]
    rows: list[PreviewRowSchema]
    total_rows: int
    limit: int
    offset: int


class DatasetDeleteResponse(BaseModel):
    deleted: bool
    dataset_id: uuid.UUID
