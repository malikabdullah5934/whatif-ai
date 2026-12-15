"""Service layer orchestrating demand model training, persistence, and retrieval."""

from pathlib import Path
import uuid

from fastapi import HTTPException, status
from sqlalchemy import distinct, func, insert, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.ml.demand_forecaster import train_and_forecast
from app.models.dataset import Dataset, SalesRecord
from app.models.forecast import ForecastPoint, ModelRun


def _ensure_dataset_exists(db: Session, dataset_id: uuid.UUID) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' was not found.",
        )
    return dataset


def list_dataset_products(db: Session, dataset_id: uuid.UUID) -> list[str]:
    """Return sorted distinct non-null product IDs for a dataset (capped at 200)."""
    _ensure_dataset_exists(db, dataset_id)
    stmt = (
        select(distinct(SalesRecord.product_id))
        .where(
            SalesRecord.dataset_id == dataset_id,
            SalesRecord.product_id.is_not(None),
        )
        .order_by(SalesRecord.product_id.asc())
        .limit(200)
    )
    return [str(p) for p in db.scalars(stmt).all() if p]


def train_forecast_for_dataset(
    db: Session,
    dataset_id: uuid.UUID,
    horizon_days: int,
    product_id: str | None,
    settings: Settings,
) -> ModelRun:
    """Load dataset sales records, train XGBoost + Ridge, and persist run & points."""
    _ensure_dataset_exists(db, dataset_id)

    stmt = select(
        SalesRecord.transaction_date,
        SalesRecord.product_id,
        SalesRecord.units_sold,
        SalesRecord.unit_price,
        SalesRecord.discount,
        SalesRecord.revenue,
    ).where(SalesRecord.dataset_id == dataset_id)

    cleaned_product = product_id.strip() if product_id and product_id.strip() else None
    if cleaned_product:
        stmt = stmt.where(SalesRecord.product_id == cleaned_product)

    rows = db.execute(stmt).mappings().all()
    records = [dict(r) for r in rows]

    run_id = uuid.uuid4()
    try:
        result = train_and_forecast(
            records=records,
            horizon_days=horizon_days,
            product_filter=cleaned_product,
            artifacts_dir=settings.resolved_model_artifacts_dir,
            run_id=run_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    model_run = ModelRun(
        id=run_id,
        dataset_id=dataset_id,
        product_filter=cleaned_product,
        model_type=result.model_type,
        baseline_model_type=result.baseline_model_type,
        target_column="units_sold",
        horizon_days=result.horizon_days,
        cadence_days=result.cadence_days,
        training_rows=result.training_rows,
        validation_rows=result.validation_rows,
        excluded_rows=result.excluded_rows,
        mae=result.mae,
        rmse=result.rmse,
        mape=result.mape,
        r2_score=result.r2_score,
        baseline_mae=result.baseline_mae,
        baseline_rmse=result.baseline_rmse,
        residual_std=result.residual_std,
        residuals_json=result.residuals,
        feature_importance_json=result.feature_importance,
        artifact_path=result.artifact_path,
        status="ready",
        provenance=result.provenance,
    )

    try:
        db.add(model_run)
        db.flush()

        point_rows = [
            {
                "model_run_id": run_id,
                "forecast_date": pt.forecast_date,
                "product_id": cleaned_product,
                "segment": pt.segment,
                "actual_units": pt.actual_units,
                "predicted_units": pt.predicted_units,
                "predicted_revenue": pt.predicted_revenue,
                "unit_price_used": pt.unit_price_used,
                "discount_used": pt.discount_used,
                "provenance": pt.provenance,
            }
            for pt in result.points
        ]
        if point_rows:
            db.execute(insert(ForecastPoint), point_rows)

        db.commit()
    except Exception:
        db.rollback()
        if result.artifact_path:
            art = Path(result.artifact_path)
            if art.exists():
                try:
                    art.unlink()
                except OSError:
                    pass
        raise

    return get_model_run_or_404(db, run_id)


def list_model_runs(
    db: Session,
    dataset_id: uuid.UUID | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[ModelRun], int]:
    """List persisted forecast runs newest-first, optionally filtered by dataset."""
    count_stmt = select(func.count(ModelRun.id))
    list_stmt = select(ModelRun).order_by(ModelRun.created_at.desc())

    if dataset_id is not None:
        count_stmt = count_stmt.where(ModelRun.dataset_id == dataset_id)
        list_stmt = list_stmt.where(ModelRun.dataset_id == dataset_id)

    total = int(db.scalar(count_stmt) or 0)
    items = list(db.scalars(list_stmt.limit(limit).offset(offset)).all())
    return items, total


def get_model_run_or_404(db: Session, run_id: uuid.UUID) -> ModelRun:
    """Fetch a ModelRun with its ordered ForecastPoint series or raise 404."""
    stmt = (
        select(ModelRun)
        .options(selectinload(ModelRun.points))
        .where(ModelRun.id == run_id)
    )
    run = db.scalar(stmt)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model run '{run_id}' was not found.",
        )
    return run


def delete_model_run(db: Session, run_id: uuid.UUID) -> uuid.UUID:
    """Delete a ModelRun, cascade its ForecastPoints, and remove its .joblib artifact."""
    run = db.get(ModelRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model run '{run_id}' was not found.",
        )

    artifact_path = run.artifact_path
    db.delete(run)
    db.commit()

    if artifact_path:
        art = Path(artifact_path)
        if art.exists():
            try:
                art.unlink()
            except OSError:
                pass

    return run_id
