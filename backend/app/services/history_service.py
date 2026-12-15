"""Service layer for Scenario History summaries and executive CSV/JSON audit exports."""

import csv
import io
import json
from typing import Any, Literal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.forecast import ModelRun
from app.models.optimization import OptimizationRun
from app.models.simulation import SimulationRun


def get_history_summary(db: Session, limit_models: int = 30) -> dict[str, Any]:
    """Return workspace counts and chronological model accuracy trend."""
    total_datasets = int(db.scalar(select(func.count(Dataset.id))) or 0)
    total_model_runs = int(db.scalar(select(func.count(ModelRun.id))) or 0)
    total_simulations = int(db.scalar(select(func.count(SimulationRun.id))) or 0)
    total_optimizations = int(db.scalar(select(func.count(OptimizationRun.id))) or 0)
    feasible_optimizations = int(
        db.scalar(
            select(func.count(OptimizationRun.id)).where(
                OptimizationRun.constraints_satisfied.is_(True)
            )
        )
        or 0
    )

    # Map dataset names for readability
    dataset_names = {
        row[0]: row[1]
        for row in db.execute(select(Dataset.id, Dataset.name)).all()
    }

    # Fetch most recent model runs, then reverse into chronological order for trend charts
    recent_models = list(
        db.scalars(
            select(ModelRun)
            .order_by(ModelRun.created_at.desc())
            .limit(limit_models)
        ).all()
    )
    recent_models.reverse()

    accuracy_trend = [
        {
            "model_run_id": m.id,
            "dataset_id": m.dataset_id,
            "dataset_name": dataset_names.get(m.dataset_id),
            "model_type": m.model_type,
            "horizon_days": m.horizon_days,
            "mae": m.mae,
            "rmse": m.rmse,
            "mape": m.mape,
            "r2_score": m.r2_score,
            "baseline_mae": m.baseline_mae,
            "baseline_rmse": m.baseline_rmse,
            "created_at": m.created_at,
        }
        for m in recent_models
    ]

    return {
        "total_datasets": total_datasets,
        "total_model_runs": total_model_runs,
        "total_simulations": total_simulations,
        "total_optimizations": total_optimizations,
        "feasible_optimizations": feasible_optimizations,
        "model_accuracy_trend": accuracy_trend,
    }


def _collect_export_rows(
    db: Session,
    scope: Literal["simulations", "optimizations", "models"],
    dataset_id: uuid.UUID | None = None,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Build flat audit rows for CSV/JSON executive export."""
    if scope == "simulations":
        stmt = select(SimulationRun).order_by(SimulationRun.created_at.desc())
        if dataset_id is not None:
            stmt = stmt.where(SimulationRun.dataset_id == dataset_id)
        runs = list(db.scalars(stmt).all())
        columns = [
            "id",
            "name",
            "dataset_id",
            "model_run_id",
            "horizon_days",
            "n_simulations",
            "price_change_pct",
            "target_discount_pct",
            "demand_shock_pct",
            "unit_cost",
            "revenue_target",
            "baseline_total_units",
            "baseline_total_revenue",
            "p10_units",
            "p50_units",
            "p90_units",
            "p10_revenue",
            "p50_revenue",
            "p90_revenue",
            "var_95_revenue",
            "p10_profit",
            "p50_profit",
            "p90_profit",
            "prob_beat_baseline",
            "prob_shortfall",
            "provenance",
            "created_at",
        ]
        rows = [
            {
                "id": str(r.id),
                "name": r.name,
                "dataset_id": str(r.dataset_id),
                "model_run_id": str(r.model_run_id),
                "horizon_days": r.horizon_days,
                "n_simulations": r.n_simulations,
                "price_change_pct": r.price_change_pct,
                "target_discount_pct": r.target_discount_pct,
                "demand_shock_pct": r.demand_shock_pct,
                "unit_cost": r.unit_cost,
                "revenue_target": r.revenue_target,
                "baseline_total_units": r.baseline_total_units,
                "baseline_total_revenue": r.baseline_total_revenue,
                "p10_units": r.p10_units,
                "p50_units": r.p50_units,
                "p90_units": r.p90_units,
                "p10_revenue": r.p10_revenue,
                "p50_revenue": r.p50_revenue,
                "p90_revenue": r.p90_revenue,
                "var_95_revenue": r.var_95_revenue,
                "p10_profit": r.p10_profit,
                "p50_profit": r.p50_profit,
                "p90_profit": r.p90_profit,
                "prob_beat_baseline": r.prob_beat_baseline,
                "prob_shortfall": r.prob_shortfall,
                "provenance": r.provenance,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ]
        return columns, rows

    if scope == "optimizations":
        stmt = select(OptimizationRun).order_by(OptimizationRun.created_at.desc())
        if dataset_id is not None:
            stmt = stmt.where(OptimizationRun.dataset_id == dataset_id)
        runs = list(db.scalars(stmt).all())
        columns = [
            "id",
            "name",
            "dataset_id",
            "model_run_id",
            "objective",
            "horizon_days",
            "constraints_satisfied",
            "optimal_price_change_pct",
            "optimal_discount_pct",
            "optimal_effective_price",
            "baseline_units",
            "optimal_units",
            "baseline_revenue",
            "optimal_revenue",
            "revenue_lift_pct",
            "unit_cost",
            "baseline_profit",
            "optimal_profit",
            "profit_lift_pct",
            "min_margin_pct",
            "min_volume_ratio",
            "provenance",
            "created_at",
        ]
        rows = [
            {
                "id": str(r.id),
                "name": r.name,
                "dataset_id": str(r.dataset_id),
                "model_run_id": str(r.model_run_id),
                "objective": r.objective,
                "horizon_days": r.horizon_days,
                "constraints_satisfied": r.constraints_satisfied,
                "optimal_price_change_pct": r.optimal_price_change_pct,
                "optimal_discount_pct": r.optimal_discount_pct,
                "optimal_effective_price": r.optimal_effective_price,
                "baseline_units": r.baseline_units,
                "optimal_units": r.optimal_units,
                "baseline_revenue": r.baseline_revenue,
                "optimal_revenue": r.optimal_revenue,
                "revenue_lift_pct": r.revenue_lift_pct,
                "unit_cost": r.unit_cost,
                "baseline_profit": r.baseline_profit,
                "optimal_profit": r.optimal_profit,
                "profit_lift_pct": r.profit_lift_pct,
                "min_margin_pct": r.min_margin_pct,
                "min_volume_ratio": r.min_volume_ratio,
                "provenance": r.provenance,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ]
        return columns, rows

    # scope == "models"
    stmt = select(ModelRun).order_by(ModelRun.created_at.desc())
    if dataset_id is not None:
        stmt = stmt.where(ModelRun.dataset_id == dataset_id)
    runs = list(db.scalars(stmt).all())
    columns = [
        "id",
        "dataset_id",
        "model_type",
        "baseline_model_type",
        "horizon_days",
        "training_rows",
        "validation_rows",
        "mae",
        "rmse",
        "mape",
        "r2_score",
        "baseline_mae",
        "baseline_rmse",
        "residual_std",
        "created_at",
    ]
    rows = [
        {
            "id": str(m.id),
            "dataset_id": str(m.dataset_id),
            "model_type": m.model_type,
            "baseline_model_type": m.baseline_model_type,
            "horizon_days": m.horizon_days,
            "training_rows": m.training_rows,
            "validation_rows": m.validation_rows,
            "mae": m.mae,
            "rmse": m.rmse,
            "mape": m.mape,
            "r2_score": m.r2_score,
            "baseline_mae": m.baseline_mae,
            "baseline_rmse": m.baseline_rmse,
            "residual_std": m.residual_std,
            "created_at": m.created_at.isoformat(),
        }
        for m in runs
    ]
    return columns, rows


def build_export_payload(
    db: Session,
    scope: Literal["simulations", "optimizations", "models"],
    export_format: Literal["csv", "json"],
    dataset_id: uuid.UUID | None = None,
) -> tuple[str, str, str]:
    """Return (content_string, media_type, filename) for executive audit download."""
    columns, rows = _collect_export_rows(db, scope=scope, dataset_id=dataset_id)

    if export_format == "json":
        payload = json.dumps(
            {"scope": scope, "count": len(rows), "records": rows}, indent=2
        )
        return payload, "application/json", f"whatif-ai-{scope}-audit.json"

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue(), "text/csv; charset=utf-8", f"whatif-ai-{scope}-audit.csv"
