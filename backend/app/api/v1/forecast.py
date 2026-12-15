"""REST API endpoints for ML demand forecasting."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.forecast import ModelRun
from app.schemas.forecast import (
    DatasetProductsResponse,
    FeatureImportanceItem,
    ForecastPointSchema,
    ForecastTrainRequest,
    ModelRunDeleteResponse,
    ModelRunDetailResponse,
    ModelRunListResponse,
    ModelRunSummarySchema,
)
from app.services import forecast_service

router = APIRouter(prefix="/forecast", tags=["Forecasting"])


def _to_detail(run: ModelRun) -> ModelRunDetailResponse:
    return ModelRunDetailResponse(
        id=run.id,
        dataset_id=run.dataset_id,
        product_filter=run.product_filter,
        model_type=run.model_type,
        baseline_model_type=run.baseline_model_type,
        target_column=run.target_column,
        horizon_days=run.horizon_days,
        cadence_days=run.cadence_days,
        training_rows=run.training_rows,
        validation_rows=run.validation_rows,
        excluded_rows=run.excluded_rows,
        mae=run.mae,
        rmse=run.rmse,
        mape=run.mape,
        r2_score=run.r2_score,
        baseline_mae=run.baseline_mae,
        baseline_rmse=run.baseline_rmse,
        residual_std=run.residual_std,
        status=run.status,
        provenance=run.provenance,
        created_at=run.created_at,
        feature_importance=[
            FeatureImportanceItem(**item)
            for item in (run.feature_importance_json or [])
        ],
        points=[ForecastPointSchema.model_validate(pt) for pt in run.points],
    )


@router.post(
    "/train",
    response_model=ModelRunDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Train XGBoost demand forecaster and generate baseline future forecast",
)
def train_forecast(
    payload: ForecastTrainRequest,
    db: Session = Depends(get_db),
) -> ModelRunDetailResponse:
    settings = get_settings()
    run = forecast_service.train_forecast_for_dataset(
        db=db,
        dataset_id=payload.dataset_id,
        horizon_days=payload.horizon_days,
        product_id=payload.product_id,
        settings=settings,
    )
    return _to_detail(run)


@router.get(
    "/runs",
    response_model=ModelRunListResponse,
    summary="List trained demand forecasting model runs",
)
def list_forecast_runs(
    dataset_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ModelRunListResponse:
    items, total = forecast_service.list_model_runs(
        db=db, dataset_id=dataset_id, limit=limit, offset=offset
    )
    return ModelRunListResponse(
        items=[ModelRunSummarySchema.model_validate(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/runs/{run_id}",
    response_model=ModelRunDetailResponse,
    summary="Get full model run metrics, feature importances, and forecast series",
)
def get_forecast_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ModelRunDetailResponse:
    run = forecast_service.get_model_run_or_404(db=db, run_id=run_id)
    return _to_detail(run)


@router.delete(
    "/runs/{run_id}",
    response_model=ModelRunDeleteResponse,
    summary="Delete a forecast model run and its serialized model artifact",
)
def delete_forecast_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ModelRunDeleteResponse:
    deleted_id = forecast_service.delete_model_run(db=db, run_id=run_id)
    return ModelRunDeleteResponse(deleted=True, run_id=deleted_id)


@router.get(
    "/datasets/{dataset_id}/products",
    response_model=DatasetProductsResponse,
    summary="List distinct product IDs available for forecasting in a dataset",
)
def list_dataset_products(
    dataset_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> DatasetProductsResponse:
    products = forecast_service.list_dataset_products(db=db, dataset_id=dataset_id)
    return DatasetProductsResponse(dataset_id=dataset_id, products=products)
