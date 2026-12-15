"""REST API endpoints for dataset upload, listing, preview, profiling, and deletion."""

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.dataset import Dataset
from app.schemas.dataset import (
    DatasetColumnSchema,
    DatasetDeleteResponse,
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetSummarySchema,
    DatasetUploadResponse,
    DateRangeSchema,
    ValidationWarningSchema,
)
from app.services import dataset_service

router = APIRouter(prefix="/datasets", tags=["Datasets"])


def _to_summary(dataset: Dataset) -> DatasetSummarySchema:
    return DatasetSummarySchema(
        id=dataset.id,
        name=dataset.name,
        original_filename=dataset.original_filename,
        file_format=dataset.file_format,
        file_size_bytes=dataset.file_size_bytes,
        status=dataset.status,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        quality_score=(
            dataset.quality_report.quality_score if dataset.quality_report else None
        ),
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


def _to_detail(dataset: Dataset) -> DatasetDetailResponse:
    return DatasetDetailResponse(
        id=dataset.id,
        name=dataset.name,
        original_filename=dataset.original_filename,
        file_format=dataset.file_format,
        file_size_bytes=dataset.file_size_bytes,
        status=dataset.status,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        error_message=dataset.error_message,
        quality_score=(
            dataset.quality_report.quality_score if dataset.quality_report else None
        ),
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
        columns=[DatasetColumnSchema.model_validate(c) for c in dataset.columns],
    )


def _to_profile(dataset: Dataset) -> DatasetProfileResponse:
    report = dataset.quality_report
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Data quality profile not found for dataset '{dataset.id}'.",
        )
    return DatasetProfileResponse(
        dataset_id=dataset.id,
        dataset_name=dataset.name,
        status=dataset.status,
        total_rows=report.total_rows,
        total_columns=report.total_columns,
        total_missing_cells=report.total_missing_cells,
        missing_pct=report.missing_pct,
        duplicate_rows=report.duplicate_rows,
        unique_products=report.unique_products,
        unique_stores=report.unique_stores,
        date_range=DateRangeSchema(min=report.date_min, max=report.date_max),
        invalid_numeric_cells=report.invalid_numeric_cells,
        invalid_date_cells=report.invalid_date_cells,
        quality_score=report.quality_score,
        score_breakdown=report.score_breakdown_json,
        warnings=[ValidationWarningSchema(**w) for w in (report.warnings_json or [])],
        columns=[DatasetColumnSchema.model_validate(c) for c in dataset.columns],
        created_at=report.created_at,
    )


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and profile a CSV, XLSX, or XLS sales dataset",
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> DatasetUploadResponse:
    settings = get_settings()
    dataset = await dataset_service.ingest_dataset(
        db=db,
        upload_file=file,
        dataset_name=name,
        settings=settings,
    )
    return DatasetUploadResponse(
        dataset=_to_detail(dataset),
        profile=_to_profile(dataset),
    )


@router.get(
    "",
    response_model=DatasetListResponse,
    summary="List uploaded datasets",
)
def list_datasets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DatasetListResponse:
    items, total = dataset_service.list_datasets(db=db, limit=limit, offset=offset)
    return DatasetListResponse(
        items=[_to_summary(d) for d in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{dataset_id}",
    response_model=DatasetDetailResponse,
    summary="Get dataset metadata and column schema",
)
def get_dataset(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DatasetDetailResponse:
    dataset = dataset_service.get_dataset_with_relations(db=db, dataset_id=dataset_id)
    return _to_detail(dataset)


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Preview raw dataset rows with pagination",
)
def get_dataset_preview(
    dataset_id: uuid.UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DatasetPreviewResponse:
    preview = dataset_service.get_dataset_preview(
        db=db, dataset_id=dataset_id, limit=limit, offset=offset
    )
    return DatasetPreviewResponse(**preview)


@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse,
    summary="Get full data intelligence and quality profile",
)
def get_dataset_profile(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DatasetProfileResponse:
    dataset = dataset_service.get_dataset_with_relations(db=db, dataset_id=dataset_id)
    return _to_profile(dataset)


@router.delete(
    "/{dataset_id}",
    response_model=DatasetDeleteResponse,
    summary="Delete a dataset and all associated records",
)
def delete_dataset(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DatasetDeleteResponse:
    deleted_id = dataset_service.delete_dataset(db=db, dataset_id=dataset_id)
    return DatasetDeleteResponse(deleted=True, dataset_id=deleted_id)
