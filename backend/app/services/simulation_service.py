"""Service layer orchestrating What-If Monte Carlo simulations and persistence."""

from pathlib import Path
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ml.monte_carlo import run_monte_carlo_simulation
from app.models.forecast import ModelRun
from app.models.simulation import SimulationRun
from app.schemas.simulation import SimulationRunRequest

HTTP_422_STATUS = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)


def execute_simulation(db: Session, payload: SimulationRunRequest) -> SimulationRun:
    """Load trained ModelRun artifact, execute Monte Carlo simulation, and persist."""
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
        output = run_monte_carlo_simulation(
            artifact_path=Path(model_run.artifact_path),
            horizon_days=horizon,
            n_simulations=payload.n_simulations,
            price_change_pct=payload.price_change_pct,
            target_discount_pct=payload.target_discount_pct,
            unit_cost=payload.unit_cost,
            demand_shock_pct=payload.demand_shock_pct,
            revenue_target=payload.revenue_target,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(
            status_code=HTTP_422_STATUS,
            detail=str(exc),
        ) from exc

    auto_name = (
        f"Price {payload.price_change_pct:+.0f}% · "
        f"Disc {output.target_discount_pct:.0f}% ({horizon}d)"
    )
    resolved_name = (
        payload.name.strip()[:255] if payload.name and payload.name.strip() else auto_name
    )

    sim_run = SimulationRun(
        dataset_id=model_run.dataset_id,
        model_run_id=model_run.id,
        name=resolved_name,
        horizon_days=output.horizon_days,
        n_simulations=output.n_simulations,
        price_change_pct=output.price_change_pct,
        target_unit_price=output.target_unit_price,
        target_discount_pct=output.target_discount_pct,
        unit_cost=output.unit_cost,
        demand_shock_pct=output.demand_shock_pct,
        revenue_target=output.revenue_target,
        baseline_total_units=output.baseline_total_units,
        baseline_total_revenue=output.baseline_total_revenue,
        p10_units=output.p10_units,
        p50_units=output.p50_units,
        p90_units=output.p90_units,
        p10_revenue=output.p10_revenue,
        p50_revenue=output.p50_revenue,
        p90_revenue=output.p90_revenue,
        var_95_revenue=output.var_95_revenue,
        p10_profit=output.p10_profit,
        p50_profit=output.p50_profit,
        p90_profit=output.p90_profit,
        prob_beat_baseline=output.prob_beat_baseline,
        prob_shortfall=output.prob_shortfall,
        provenance=output.provenance,
        result_json=output.result_json,
    )

    db.add(sim_run)
    db.commit()
    db.refresh(sim_run)
    return sim_run


def list_simulations(
    db: Session,
    dataset_id: uuid.UUID | None = None,
    model_run_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[SimulationRun], int]:
    """Return paginated simulation runs ordered newest-first."""
    count_stmt = select(func.count(SimulationRun.id))
    list_stmt = select(SimulationRun).order_by(SimulationRun.created_at.desc())

    if dataset_id is not None:
        count_stmt = count_stmt.where(SimulationRun.dataset_id == dataset_id)
        list_stmt = list_stmt.where(SimulationRun.dataset_id == dataset_id)
    if model_run_id is not None:
        count_stmt = count_stmt.where(SimulationRun.model_run_id == model_run_id)
        list_stmt = list_stmt.where(SimulationRun.model_run_id == model_run_id)

    total = int(db.scalar(count_stmt) or 0)
    items = list(db.scalars(list_stmt.limit(limit).offset(offset)).all())
    return items, total


def get_simulation_or_404(db: Session, simulation_id: uuid.UUID) -> SimulationRun:
    sim = db.get(SimulationRun, simulation_id)
    if sim is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' was not found.",
        )
    return sim


def delete_simulation(db: Session, simulation_id: uuid.UUID) -> uuid.UUID:
    sim = get_simulation_or_404(db, simulation_id)
    db.delete(sim)
    db.commit()
    return simulation_id
