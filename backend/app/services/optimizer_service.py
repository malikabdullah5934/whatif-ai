"""Service layer orchestrating SciPy constrained optimization and TreeSHAP explainability."""

from pathlib import Path
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ml.decision_optimizer import run_constrained_optimization
from app.ml.explainability import explain_model_artifact
from app.models.forecast import ModelRun
from app.models.optimization import OptimizationRun
from app.schemas.optimizer import OptimizationRunRequest

HTTP_422_STATUS = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)


def execute_optimization(
    db: Session, payload: OptimizationRunRequest
) -> OptimizationRun:
    """Load trained ModelRun artifact, run SciPy constrained optimization, and persist."""
    model_run = db.get(ModelRun, payload.model_run_id)
    if model_run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model run '{payload.model_run_id}' was not found.",
        )

    if not model_run.artifact_path:
        raise HTTPException(
            status_code=HTTP_422_STATUS,
            detail="Selected model run does not have a saved model artifact. Please retrain.",
        )

    horizon = payload.horizon_days or model_run.horizon_days

    try:
        output = run_constrained_optimization(
            artifact_path=Path(model_run.artifact_path),
            objective=payload.objective,
            horizon_days=horizon,
            min_price_change_pct=payload.min_price_change_pct,
            max_price_change_pct=payload.max_price_change_pct,
            min_discount_pct=payload.min_discount_pct,
            max_discount_pct=payload.max_discount_pct,
            unit_cost=payload.unit_cost,
            min_margin_pct=payload.min_margin_pct,
            min_volume_ratio=payload.min_volume_ratio,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(
            status_code=HTTP_422_STATUS,
            detail=str(exc),
        ) from exc

    obj_label = "Max Profit" if payload.objective == "maximize_profit" else "Max Revenue"
    auto_name = f"{obj_label} ({horizon}d)"
    resolved_name = (
        payload.name.strip()[:255] if payload.name and payload.name.strip() else auto_name
    )

    opt_run = OptimizationRun(
        dataset_id=model_run.dataset_id,
        model_run_id=model_run.id,
        name=resolved_name,
        objective=output.objective,
        horizon_days=output.horizon_days,
        min_price_change_pct=output.min_price_change_pct,
        max_price_change_pct=output.max_price_change_pct,
        min_discount_pct=output.min_discount_pct,
        max_discount_pct=output.max_discount_pct,
        unit_cost=output.unit_cost,
        min_margin_pct=output.min_margin_pct,
        min_volume_ratio=output.min_volume_ratio,
        optimal_price_change_pct=output.optimal_price_change_pct,
        optimal_discount_pct=output.optimal_discount_pct,
        optimal_effective_price=output.optimal_effective_price,
        baseline_units=output.baseline_units,
        baseline_revenue=output.baseline_revenue,
        baseline_profit=output.baseline_profit,
        optimal_units=output.optimal_units,
        optimal_revenue=output.optimal_revenue,
        optimal_profit=output.optimal_profit,
        revenue_lift_pct=output.revenue_lift_pct,
        profit_lift_pct=output.profit_lift_pct,
        constraints_satisfied=output.constraints_satisfied,
        provenance=output.provenance,
        result_json=output.result_json,
    )

    db.add(opt_run)
    db.commit()
    db.refresh(opt_run)
    return opt_run


def list_optimizations(
    db: Session,
    dataset_id: uuid.UUID | None = None,
    model_run_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[OptimizationRun], int]:
    """Return paginated optimization runs ordered newest-first."""
    count_stmt = select(func.count(OptimizationRun.id))
    list_stmt = select(OptimizationRun).order_by(OptimizationRun.created_at.desc())

    if dataset_id is not None:
        count_stmt = count_stmt.where(OptimizationRun.dataset_id == dataset_id)
        list_stmt = list_stmt.where(OptimizationRun.dataset_id == dataset_id)
    if model_run_id is not None:
        count_stmt = count_stmt.where(OptimizationRun.model_run_id == model_run_id)
        list_stmt = list_stmt.where(OptimizationRun.model_run_id == model_run_id)

    total = int(db.scalar(count_stmt) or 0)
    items = list(db.scalars(list_stmt.limit(limit).offset(offset)).all())
    return items, total


def get_optimization_or_404(
    db: Session, optimization_id: uuid.UUID
) -> OptimizationRun:
    opt = db.get(OptimizationRun, optimization_id)
    if opt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Optimization run '{optimization_id}' was not found.",
        )
    return opt


def delete_optimization(db: Session, optimization_id: uuid.UUID) -> uuid.UUID:
    opt = get_optimization_or_404(db, optimization_id)
    db.delete(opt)
    db.commit()
    return optimization_id


def explain_model_run(
    db: Session, model_run_id: uuid.UUID, horizon_days: int | None = None
) -> dict[str, Any]:
    """Compute standalone TreeSHAP feature attributions for a trained ModelRun."""
    model_run = db.get(ModelRun, model_run_id)
    if model_run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model run '{model_run_id}' was not found.",
        )
    if not model_run.artifact_path:
        raise HTTPException(
            status_code=HTTP_422_STATUS,
            detail="Selected model run does not have a saved model artifact. Please retrain.",
        )

    horizon = horizon_days or model_run.horizon_days
    try:
        explanation = explain_model_artifact(
            artifact_path=Path(model_run.artifact_path), horizon_days=horizon
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(
            status_code=HTTP_422_STATUS,
            detail=str(exc),
        ) from exc

    return {
        "model_run_id": model_run.id,
        "dataset_id": model_run.dataset_id,
        "horizon_days": horizon,
        "provenance": "ml_explainability",
        "explanation": explanation,
    }
