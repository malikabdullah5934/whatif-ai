"""Dataset persistence, chunked ingestion, preview, profiling, and deletion service."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.models.dataset import (
    DataQualityReport,
    Dataset,
    DatasetColumn,
    SalesRecord,
)
from app.services.data_profiler import (
    ProfileResult,
    is_missing_value,
    profile_dataframe,
    serialize_raw_value,
    try_parse_date,
    try_parse_float,
)
from app.services.file_parser import validate_and_parse_upload


def _extract_string_cell(raw_val: Any) -> str | None:
    if is_missing_value(raw_val):
        return None
    val = str(serialize_raw_value(raw_val)).strip()
    return val[:255] if val else None


async def ingest_dataset(
    db: Session,
    upload_file: UploadFile,
    dataset_name: str | None,
    settings: Settings,
) -> Dataset:
    """Validate, parse, profile, and persist a retail dataset in memory-conscious batches."""
    parsed = await validate_and_parse_upload(upload_file, settings.max_upload_size_mb)
    df = parsed.dataframe
    profile: ProfileResult = profile_dataframe(df)

    resolved_name = (
        dataset_name.strip()[:255]
        if dataset_name and dataset_name.strip()
        else Path(parsed.original_filename).stem[:255]
    )

    dataset = Dataset(
        name=resolved_name,
        original_filename=parsed.original_filename,
        file_format=parsed.file_format,
        file_size_bytes=parsed.file_size_bytes,
        status="processing",
        row_count=profile.total_rows,
        column_count=profile.total_columns,
    )

    try:
        db.add(dataset)
        db.flush()  # Assigns dataset.id

        for col in profile.columns:
            db.add(
                DatasetColumn(
                    dataset_id=dataset.id,
                    column_name=col.column_name,
                    column_index=col.column_index,
                    inferred_type=col.inferred_type,
                    semantic_role=col.semantic_role,
                    missing_count=col.missing_count,
                    missing_pct=col.missing_pct,
                    unique_count=col.unique_count,
                    invalid_numeric_count=col.invalid_numeric_count,
                    invalid_date_count=col.invalid_date_count,
                    stats_json=col.stats_json,
                )
            )

        db.add(
            DataQualityReport(
                dataset_id=dataset.id,
                total_rows=profile.total_rows,
                total_columns=profile.total_columns,
                total_missing_cells=profile.total_missing_cells,
                missing_pct=profile.missing_pct,
                duplicate_rows=profile.duplicate_rows,
                unique_products=profile.unique_products,
                unique_stores=profile.unique_stores,
                date_min=profile.date_min,
                date_max=profile.date_max,
                invalid_numeric_cells=profile.invalid_numeric_cells,
                invalid_date_cells=profile.invalid_date_cells,
                quality_score=profile.quality_score,
                score_breakdown_json=profile.score_breakdown,
                warnings_json=profile.warnings,
            )
        )

        # Prepare column role lookup for normalized SalesRecord fields
        role_map = profile.role_map
        date_col = role_map.get("date")
        product_col = role_map.get("product")
        store_col = role_map.get("store")
        qty_col = role_map.get("quantity")
        price_col = role_map.get("price")
        discount_col = role_map.get("discount")
        revenue_col = role_map.get("revenue")
        cost_col = role_map.get("cost")

        col_names = list(df.columns)
        col_lists = {c: df[c].tolist() for c in col_names}
        batch_size = max(100, settings.upload_batch_size)
        now_utc = datetime.now(timezone.utc)

        batch: list[dict[str, Any]] = []
        for idx in range(profile.total_rows):
            raw_row = {c: serialize_raw_value(col_lists[c][idx]) for c in col_names}

            tx_date = (
                profile.parsed_dates[date_col][idx]
                if date_col and date_col in profile.parsed_dates
                else (try_parse_date(col_lists[date_col][idx]) if date_col else None)
            )
            units_sold = (
                profile.parsed_numerics[qty_col][idx]
                if qty_col and qty_col in profile.parsed_numerics
                else (try_parse_float(col_lists[qty_col][idx]) if qty_col else None)
            )
            unit_price = (
                profile.parsed_numerics[price_col][idx]
                if price_col and price_col in profile.parsed_numerics
                else (try_parse_float(col_lists[price_col][idx]) if price_col else None)
            )
            discount = (
                profile.parsed_numerics[discount_col][idx]
                if discount_col and discount_col in profile.parsed_numerics
                else (
                    try_parse_float(col_lists[discount_col][idx])
                    if discount_col
                    else None
                )
            )
            revenue = (
                profile.parsed_numerics[revenue_col][idx]
                if revenue_col and revenue_col in profile.parsed_numerics
                else (
                    try_parse_float(col_lists[revenue_col][idx])
                    if revenue_col
                    else None
                )
            )
            cost = (
                profile.parsed_numerics[cost_col][idx]
                if cost_col and cost_col in profile.parsed_numerics
                else (try_parse_float(col_lists[cost_col][idx]) if cost_col else None)
            )

            batch.append(
                {
                    "dataset_id": dataset.id,
                    "row_number": idx + 1,
                    "transaction_date": tx_date,
                    "product_id": (
                        _extract_string_cell(col_lists[product_col][idx])
                        if product_col
                        else None
                    ),
                    "store_id": (
                        _extract_string_cell(col_lists[store_col][idx])
                        if store_col
                        else None
                    ),
                    "units_sold": units_sold,
                    "unit_price": unit_price,
                    "discount": discount,
                    "revenue": revenue,
                    "cost": cost,
                    "is_duplicate": profile.duplicate_mask[idx],
                    "has_validation_issue": profile.row_issue_mask[idx],
                    "raw_row_json": raw_row,
                    "created_at": now_utc,
                }
            )

            if len(batch) >= batch_size:
                db.execute(insert(SalesRecord), batch)
                batch.clear()

        if batch:
            db.execute(insert(SalesRecord), batch)
            batch.clear()

        dataset.status = "ready"
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_dataset_with_relations(db, dataset.id)


def list_datasets(
    db: Session, limit: int = 20, offset: int = 0
) -> tuple[list[Dataset], int]:
    """Return paginated datasets ordered newest-first alongside total count."""
    total = int(db.scalar(select(func.count(Dataset.id))) or 0)
    stmt = (
        select(Dataset)
        .options(selectinload(Dataset.quality_report))
        .order_by(Dataset.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(stmt).all())
    return items, total


def get_dataset_with_relations(db: Session, dataset_id: uuid.UUID) -> Dataset:
    """Fetch a Dataset with columns and quality_report or raise HTTP 404."""
    stmt = (
        select(Dataset)
        .options(
            selectinload(Dataset.columns),
            selectinload(Dataset.quality_report),
        )
        .where(Dataset.id == dataset_id)
    )
    dataset = db.scalar(stmt)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' was not found.",
        )
    return dataset


def get_dataset_preview(
    db: Session, dataset_id: uuid.UUID, limit: int = 50, offset: int = 0
) -> dict[str, Any]:
    """Return paginated raw rows (preserving exact nulls) and row-level flags."""
    dataset = get_dataset_with_relations(db, dataset_id)
    columns = [col.column_name for col in dataset.columns]

    stmt = (
        select(SalesRecord)
        .where(SalesRecord.dataset_id == dataset_id)
        .order_by(SalesRecord.row_number.asc())
        .limit(limit)
        .offset(offset)
    )
    records = list(db.scalars(stmt).all())

    rows = [
        {
            "row_number": rec.row_number,
            "is_duplicate": rec.is_duplicate,
            "has_validation_issue": rec.has_validation_issue,
            "data": rec.raw_row_json,
        }
        for rec in records
    ]

    return {
        "dataset_id": dataset.id,
        "columns": columns,
        "rows": rows,
        "total_rows": dataset.row_count,
        "limit": limit,
        "offset": offset,
    }


def delete_dataset(db: Session, dataset_id: uuid.UUID) -> uuid.UUID:
    """Delete a Dataset and cascade-remove all columns, report, and sales records."""
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' was not found.",
        )
    db.delete(dataset)
    db.commit()
    return dataset_id
