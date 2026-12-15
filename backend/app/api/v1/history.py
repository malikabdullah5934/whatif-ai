"""REST API endpoints for Scenario History summaries and Executive Audit Exports."""

from typing import Literal
import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.history import HistorySummaryResponse
from app.services.history_service import build_export_payload, get_history_summary

router = APIRouter(prefix="/history", tags=["Scenario History & Export"])


@router.get(
    "/summary",
    response_model=HistorySummaryResponse,
    summary="Get unified workspace counts and chronological model accuracy archive",
)
def get_history_summary_endpoint(
    limit_models: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
) -> HistorySummaryResponse:
    data = get_history_summary(db, limit_models=limit_models)
    return HistorySummaryResponse(**data)


@router.get(
    "/export",
    summary="Download executive audit report as CSV or JSON",
)
def export_history_endpoint(
    scope: Literal["simulations", "optimizations", "models"] = Query(
        default="simulations"
    ),
    format: Literal["csv", "json"] = Query(default="csv"),
    dataset_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    content, media_type, filename = build_export_payload(
        db=db,
        scope=scope,
        export_format=format,
        dataset_id=dataset_id,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
