"""REST API endpoints for Constrained Decision Optimizer & Explainable AI."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.optimization import OptimizationRun
from app.schemas.optimizer import (
    ModelExplainResponse,
    OptimizationDeleteResponse,
    OptimizationDetailResponse,
    OptimizationListResponse,
    OptimizationRunRequest,
    OptimizationSummaryResponse,
)
from app.services.optimizer_service import (
    delete_optimization,
    execute_optimization,
    explain_model_run,
    get_optimization_or_404,
    list_optimizations,
)

router = APIRouter(prefix="/optimizer", tags=["Decision Optimizer & XAI"])


def _to_detail(opt: OptimizationRun) -> OptimizationDetailResponse:
    summary = OptimizationSummaryResponse.model_validate(opt)
    return OptimizationDetailResponse(
        **summary.model_dump(),
        result=opt.result_json or {},
    )


@router.post(
    "/run",
    response_model=OptimizationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run SciPy constrained price/discount optimization with TreeSHAP explanations",
)
def run_optimization_endpoint(
    payload: OptimizationRunRequest,
    db: Session = Depends(get_db),
) -> OptimizationDetailResponse:
    opt_run = execute_optimization(db, payload)
    return _to_detail(opt_run)


@router.get(
    "",
    response_model=OptimizationListResponse,
    summary="List saved decision optimization runs",
)
def list_optimizations_endpoint(
    dataset_id: uuid.UUID | None = Query(default=None),
    model_run_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> OptimizationListResponse:
    items, total = list_optimizations(
        db,
        dataset_id=dataset_id,
        model_run_id=model_run_id,
        limit=limit,
        offset=offset,
    )
    return OptimizationListResponse(
        items=[OptimizationSummaryResponse.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/explain/{model_run_id}",
    response_model=ModelExplainResponse,
    summary="Get exact TreeSHAP feature attributions for a trained demand forecast model",
)
def explain_model_endpoint(
    model_run_id: uuid.UUID,
    horizon_days: int | None = Query(default=None, ge=7, le=90),
    db: Session = Depends(get_db),
) -> ModelExplainResponse:
    result = explain_model_run(db, model_run_id=model_run_id, horizon_days=horizon_days)
    return ModelExplainResponse(**result)


@router.get(
    "/{optimization_id}",
    response_model=OptimizationDetailResponse,
    summary="Get full optimization details, sensitivity frontier, and TreeSHAP attributions",
)
def get_optimization_endpoint(
    optimization_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> OptimizationDetailResponse:
    opt_run = get_optimization_or_404(db, optimization_id)
    return _to_detail(opt_run)


@router.delete(
    "/{optimization_id}",
    response_model=OptimizationDeleteResponse,
    summary="Delete a saved optimization run",
)
def delete_optimization_endpoint(
    optimization_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> OptimizationDeleteResponse:
    deleted_id = delete_optimization(db, optimization_id)
    return OptimizationDeleteResponse(deleted=True, optimization_id=deleted_id)
