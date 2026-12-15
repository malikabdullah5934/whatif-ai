"""REST API endpoints for What-If Scenario and Monte Carlo Risk Simulations."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.simulation import SimulationRun
from app.schemas.simulation import (
    SimulationDeleteResponse,
    SimulationDetailResponse,
    SimulationListResponse,
    SimulationRunRequest,
    SimulationSummarySchema,
)
from app.services import simulation_service

router = APIRouter(prefix="/simulations", tags=["Simulations"])


def _to_detail(sim: SimulationRun) -> SimulationDetailResponse:
    summary = SimulationSummarySchema.model_validate(sim)
    return SimulationDetailResponse(
        **summary.model_dump(),
        result=sim.result_json or {},
    )


@router.post(
    "/run",
    response_model=SimulationDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute a What-If Monte Carlo simulation against a trained demand model",
)
def run_simulation(
    payload: SimulationRunRequest,
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    sim = simulation_service.execute_simulation(db=db, payload=payload)
    return _to_detail(sim)


@router.get(
    "",
    response_model=SimulationListResponse,
    summary="List persisted Monte Carlo simulation runs",
)
def list_simulations(
    dataset_id: uuid.UUID | None = Query(default=None),
    model_run_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> SimulationListResponse:
    items, total = simulation_service.list_simulations(
        db=db,
        dataset_id=dataset_id,
        model_run_id=model_run_id,
        limit=limit,
        offset=offset,
    )
    return SimulationListResponse(
        items=[SimulationSummarySchema.model_validate(s) for s in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{simulation_id}",
    response_model=SimulationDetailResponse,
    summary="Get full simulation fan bands, histogram bins, and risk metrics",
)
def get_simulation(
    simulation_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> SimulationDetailResponse:
    sim = simulation_service.get_simulation_or_404(db=db, simulation_id=simulation_id)
    return _to_detail(sim)


@router.delete(
    "/{simulation_id}",
    response_model=SimulationDeleteResponse,
    summary="Delete a saved simulation run",
)
def delete_simulation(
    simulation_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> SimulationDeleteResponse:
    deleted_id = simulation_service.delete_simulation(db=db, simulation_id=simulation_id)
    return SimulationDeleteResponse(deleted=True, simulation_id=deleted_id)
