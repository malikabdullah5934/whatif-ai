"""Non-destructive retail data profiling and transparent data quality scoring."""

from dataclasses import dataclass
from datetime import date, datetime
import math
import re
from typing import Any

import numpy as np
import pandas as pd

MISSING_TOKENS = {"", "na", "n/a", "null", "none", "nan", "nil", "-"}
BOOLEAN_TOKENS = {"true", "false", "yes", "no", "0", "1"}

NUMERIC_CLEAN_RE = re.compile(r"[,$€£%\s]")
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

SEMANTIC_PATTERNS: dict[str, tuple[str, ...]] = {
    "date": (
        "transaction_date",
        "order_date",
        "sale_date",
        "sales_date",
        "invoice_date",
        "date",
        "timestamp",
    ),
    "product": (
        "product_id",
        "product_name",
        "product",
        "sku",
        "item_id",
        "item_name",
        "item",
    ),
    "store": (
        "store_id",
        "store_name",
        "store",
        "branch",
        "outlet",
        "warehouse",
        "location",
    ),
    "quantity": (
        "units_sold",
        "quantity",
        "qty",
        "units",
        "volume",
        "order_qty",
    ),
    "price": (
        "unit_price",
        "selling_price",
        "sale_price",
        "list_price",
        "price",
        "msrp",
    ),
    "discount": (
        "discount_pct",
        "discount_rate",
        "promo_discount",
        "discount",
        "markdown",
    ),
    "revenue": (
        "total_revenue",
        "net_revenue",
        "gross_revenue",
        "revenue",
        "total_sales",
        "net_sales",
        "sales_amount",
        "sales",
        "amount",
    ),
    "cost": (
        "unit_cost",
        "total_cost",
        "cogs",
        "cost",
    ),
}

NUMERIC_ROLES = {"quantity", "price", "discount", "revenue", "cost"}

QUALITY_WEIGHTS = {
    "completeness": 0.35,
    "uniqueness": 0.20,
    "numeric_validity": 0.25,
    "date_validity": 0.20,
}


@dataclass
class ColumnProfile:
    column_name: str
    column_index: int
    inferred_type: str
    semantic_role: str
    missing_count: int
    missing_pct: float
    unique_count: int
    invalid_numeric_count: int
    invalid_date_count: int
    stats_json: dict[str, Any] | None


@dataclass
class ProfileResult:
    total_rows: int
    total_columns: int
    total_missing_cells: int
    missing_pct: float
    duplicate_rows: int
    unique_products: int | None
    unique_stores: int | None
    date_min: date | None
    date_max: date | None
    invalid_numeric_cells: int
    invalid_date_cells: int
    quality_score: float
    score_breakdown: dict[str, Any]
    warnings: list[dict[str, Any]]
    columns: list[ColumnProfile]
    role_map: dict[str, str]
    duplicate_mask: list[bool]
    row_issue_mask: list[bool]
    parsed_dates: dict[str, list[date | None]]
    parsed_numerics: dict[str, list[float | None]]


def is_missing_value(value: Any) -> bool:
    """Return True if a raw cell represents a missing value without modifying it."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return bool(pd.isna(value))
    if isinstance(value, str):
        return value.strip().lower() in MISSING_TOKENS
    return bool(pd.isna(value))


def serialize_raw_value(value: Any) -> Any:
    """Convert raw cell value to JSON-safe representation, preserving nulls explicitly."""
    if is_missing_value(value):
        return None
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if math.isnan(float(value)) or math.isinf(float(value)) else float(value)
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    return str(value).strip()


def detect_semantic_role(column_name: str) -> str:
    """Map column header to a canonical retail semantic role when unambiguously matched."""
    normalized = NON_ALNUM_RE.sub("_", column_name.strip().lower()).strip("_")
    for role, candidates in SEMANTIC_PATTERNS.items():
        if normalized in candidates:
            return role
    for role, candidates in SEMANTIC_PATTERNS.items():
        for token in candidates:
            if len(token) >= 4 and token in normalized:
                return role
    return "other"


def try_parse_float(value: Any) -> float | None:
    """Parse a non-missing cell as float (stripping currency/commas/%), or return None."""
    if is_missing_value(value):
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float, np.integer, np.floating)):
        num = float(value)
        return None if math.isnan(num) or math.isinf(num) else num
    text = NUMERIC_CLEAN_RE.sub("", str(value).strip())
    if not text:
        return None
    try:
        num = float(text)
        return None if math.isnan(num) or math.isinf(num) else num
    except ValueError:
        return None


def try_parse_date(value: Any) -> date | None:
    """Parse a non-missing cell as a calendar date, or return None."""
    if is_missing_value(value):
        return None
    if isinstance(value, pd.Timestamp):
        return None if pd.isna(value) else value.date()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float, np.integer, np.floating)):
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = pd.to_datetime(text, errors="raise")
        if pd.isna(parsed):
            return None
        return parsed.date()
    except Exception:
        return None


def _compute_numeric_stats(values: list[float]) -> dict[str, Any] | None:
    if not values:
        return None
    arr = np.asarray(values, dtype=float)
    std_val = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
    return {
        "count": int(len(arr)),
        "min": round(float(np.min(arr)), 4),
        "max": round(float(np.max(arr)), 4),
        "mean": round(float(np.mean(arr)), 4),
        "median": round(float(np.median(arr)), 4),
        "std": round(std_val, 4),
        "p25": round(float(np.percentile(arr, 25)), 4),
        "p75": round(float(np.percentile(arr, 75)), 4),
    }


def profile_dataframe(df: pd.DataFrame) -> ProfileResult:
    """Generate a non-destructive profiling report and transparent quality score."""
    total_rows, total_columns = int(df.shape[0]), int(df.shape[1])
    total_cells = total_rows * total_columns

    # Exact full-row duplicate detection using JSON-normalized cell representations
    normalized_rows = pd.DataFrame(
        {
            col: [serialize_raw_value(v) for v in df[col].tolist()]
            for col in df.columns
        }
    )
    dup_series = normalized_rows.duplicated(keep="first")
    duplicate_mask = [bool(x) for x in dup_series.tolist()]
    duplicate_rows = int(sum(duplicate_mask))

    row_issue_mask = [False] * total_rows
    column_profiles: list[ColumnProfile] = []
    role_map: dict[str, str] = {}
    parsed_dates: dict[str, list[date | None]] = {}
    parsed_numerics: dict[str, list[float | None]] = {}

    total_missing_cells = 0
    invalid_numeric_cells = 0
    evaluated_numeric_cells = 0
    invalid_date_cells = 0
    evaluated_date_cells = 0
    warnings: list[dict[str, Any]] = []

    for col_idx, col_name in enumerate(df.columns):
        raw_values = df[col_name].tolist()
        role = detect_semantic_role(col_name)
        if role != "other" and role not in role_map:
            role_map[role] = col_name

        missing_flags = [is_missing_value(v) for v in raw_values]
        missing_count = int(sum(missing_flags))
        total_missing_cells += missing_count
        missing_pct = round((missing_count / total_rows) * 100.0, 2) if total_rows else 0.0

        non_missing_indices = [i for i, m in enumerate(missing_flags) if not m]
        non_missing_raw = [raw_values[i] for i in non_missing_indices]
        unique_count = len({serialize_raw_value(v) for v in non_missing_raw})

        inferred_type = "unknown"
        invalid_num_count = 0
        invalid_dt_count = 0
        stats_json: dict[str, Any] | None = None

        if non_missing_raw:
            num_results = [try_parse_float(v) for v in non_missing_raw]
            num_valid = [x for x in num_results if x is not None]
            num_ratio = len(num_valid) / len(non_missing_raw)

            dt_results = [try_parse_date(v) for v in non_missing_raw]
            dt_valid = [x for x in dt_results if x is not None]
            dt_ratio = len(dt_valid) / len(non_missing_raw)

            bool_valid = sum(
                1 for v in non_missing_raw if str(v).strip().lower() in BOOLEAN_TOKENS
            )
            bool_ratio = bool_valid / len(non_missing_raw)

            if role == "date" or (role not in NUMERIC_ROLES and dt_ratio >= 0.6):
                inferred_type = "date"
            elif role in NUMERIC_ROLES or num_ratio >= 0.6:
                inferred_type = "numeric"
            elif bool_ratio == 1.0 and unique_count <= 2:
                inferred_type = "boolean"
            else:
                inferred_type = "categorical"

            if inferred_type == "numeric":
                evaluated_numeric_cells += len(non_missing_raw)
                col_nums: list[float | None] = [None] * total_rows
                for idx_pos, parsed_val in zip(non_missing_indices, num_results):
                    if parsed_val is None:
                        invalid_num_count += 1
                        row_issue_mask[idx_pos] = True
                    else:
                        col_nums[idx_pos] = parsed_val
                invalid_numeric_cells += invalid_num_count
                parsed_numerics[col_name] = col_nums
                stats_json = _compute_numeric_stats(num_valid)

            elif inferred_type == "date":
                evaluated_date_cells += len(non_missing_raw)
                col_dates: list[date | None] = [None] * total_rows
                for idx_pos, parsed_dt in zip(non_missing_indices, dt_results):
                    if parsed_dt is None:
                        invalid_dt_count += 1
                        row_issue_mask[idx_pos] = True
                    else:
                        col_dates[idx_pos] = parsed_dt
                invalid_date_cells += invalid_dt_count
                parsed_dates[col_name] = col_dates
        else:
            if role == "date":
                inferred_type = "date"
            elif role in NUMERIC_ROLES:
                inferred_type = "numeric"

        if missing_count > 0:
            warnings.append(
                {
                    "code": "MISSING_VALUES",
                    "severity": "warning" if missing_pct >= 5.0 else "info",
                    "column": col_name,
                    "message": f"Column '{col_name}' has {missing_count} missing value(s) ({missing_pct}%).",
                }
            )
        if invalid_num_count > 0:
            warnings.append(
                {
                    "code": "INVALID_NUMERIC",
                    "severity": "error",
                    "column": col_name,
                    "message": f"Column '{col_name}' has {invalid_num_count} non-numeric value(s).",
                }
            )
        if invalid_dt_count > 0:
            warnings.append(
                {
                    "code": "INVALID_DATE",
                    "severity": "error",
                    "column": col_name,
                    "message": f"Column '{col_name}' has {invalid_dt_count} unparseable date value(s).",
                }
            )

        column_profiles.append(
            ColumnProfile(
                column_name=col_name,
                column_index=col_idx,
                inferred_type=inferred_type,
                semantic_role=role,
                missing_count=missing_count,
                missing_pct=missing_pct,
                unique_count=unique_count,
                invalid_numeric_count=invalid_num_count,
                invalid_date_count=invalid_dt_count,
                stats_json=stats_json,
            )
        )

    if duplicate_rows > 0:
        warnings.append(
            {
                "code": "DUPLICATE_ROWS",
                "severity": "warning",
                "column": None,
                "message": f"Detected {duplicate_rows} exact duplicate row(s). Original rows were preserved.",
            }
        )

    for core_role in ("date", "product", "price", "quantity"):
        if core_role not in role_map:
            warnings.append(
                {
                    "code": "MISSING_SEMANTIC_ROLE",
                    "severity": "info",
                    "column": None,
                    "message": f"No standard '{core_role}' column was automatically detected.",
                }
            )

    # Unique products & stores (None if role column absent — never fabricated)
    unique_products: int | None = None
    if "product" in role_map:
        p_col = role_map["product"]
        unique_products = len(
            {
                serialize_raw_value(v)
                for v in df[p_col].tolist()
                if not is_missing_value(v)
            }
        )

    unique_stores: int | None = None
    if "store" in role_map:
        s_col = role_map["store"]
        unique_stores = len(
            {
                serialize_raw_value(v)
                for v in df[s_col].tolist()
                if not is_missing_value(v)
            }
        )

    # Date range from primary date column (or first inferred date column)
    date_min: date | None = None
    date_max: date | None = None
    primary_date_col = role_map.get("date") or next(iter(parsed_dates.keys()), None)
    if primary_date_col and primary_date_col in parsed_dates:
        valid_dates = [d for d in parsed_dates[primary_date_col] if d is not None]
        if valid_dates:
            date_min = min(valid_dates)
            date_max = max(valid_dates)

    # Transparent Data Quality Score (0–100)
    completeness_score = (
        1.0 - (total_missing_cells / total_cells) if total_cells > 0 else 0.0
    )
    uniqueness_score = (
        1.0 - (duplicate_rows / total_rows) if total_rows > 0 else 0.0
    )
    numeric_validity_score = (
        1.0 - (invalid_numeric_cells / evaluated_numeric_cells)
        if evaluated_numeric_cells > 0
        else 1.0
    )
    date_validity_score = (
        1.0 - (invalid_date_cells / evaluated_date_cells)
        if evaluated_date_cells > 0
        else 1.0
    )

    quality_score = round(
        100.0
        * (
            QUALITY_WEIGHTS["completeness"] * completeness_score
            + QUALITY_WEIGHTS["uniqueness"] * uniqueness_score
            + QUALITY_WEIGHTS["numeric_validity"] * numeric_validity_score
            + QUALITY_WEIGHTS["date_validity"] * date_validity_score
        ),
        2,
    )

    score_breakdown = {
        "formula": (
            "100 * (0.35*completeness + 0.20*uniqueness + "
            "0.25*numeric_validity + 0.20*date_validity)"
        ),
        "components": {
            "completeness": {
                "weight": QUALITY_WEIGHTS["completeness"],
                "score": round(completeness_score * 100.0, 2),
                "missing_cells": total_missing_cells,
                "total_cells": total_cells,
            },
            "uniqueness": {
                "weight": QUALITY_WEIGHTS["uniqueness"],
                "score": round(uniqueness_score * 100.0, 2),
                "duplicate_rows": duplicate_rows,
                "total_rows": total_rows,
            },
            "numeric_validity": {
                "weight": QUALITY_WEIGHTS["numeric_validity"],
                "score": round(numeric_validity_score * 100.0, 2),
                "invalid_cells": invalid_numeric_cells,
                "evaluated_cells": evaluated_numeric_cells,
            },
            "date_validity": {
                "weight": QUALITY_WEIGHTS["date_validity"],
                "score": round(date_validity_score * 100.0, 2),
                "invalid_cells": invalid_date_cells,
                "evaluated_cells": evaluated_date_cells,
            },
        },
    }

    missing_pct_total = (
        round((total_missing_cells / total_cells) * 100.0, 2) if total_cells > 0 else 0.0
    )

    return ProfileResult(
        total_rows=total_rows,
        total_columns=total_columns,
        total_missing_cells=total_missing_cells,
        missing_pct=missing_pct_total,
        duplicate_rows=duplicate_rows,
        unique_products=unique_products,
        unique_stores=unique_stores,
        date_min=date_min,
        date_max=date_max,
        invalid_numeric_cells=invalid_numeric_cells,
        invalid_date_cells=invalid_date_cells,
        quality_score=quality_score,
        score_breakdown=score_breakdown,
        warnings=warnings,
        columns=column_profiles,
        role_map=role_map,
        duplicate_mask=duplicate_mask,
        row_issue_mask=row_issue_mask,
        parsed_dates=parsed_dates,
        parsed_numerics=parsed_numerics,
    )
