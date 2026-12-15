"""Causal time-series aggregation and retail feature engineering for demand forecasting."""

from dataclasses import dataclass
from datetime import date
import math
from typing import Any

import numpy as np
import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "day_of_week",
    "day_of_month",
    "month",
    "quarter",
    "is_weekend",
    "day_of_year_sin",
    "day_of_year_cos",
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_3",
    "rolling_mean_7",
    "rolling_std_7",
    "rolling_mean_14",
    "unit_price",
    "discount_rate",
    "effective_price",
    "price_change_pct",
]


@dataclass
class PreparedSeries:
    """Aggregated chronological retail series and engineered causal feature matrix."""

    aggregated: pd.DataFrame
    features: pd.DataFrame
    target: pd.Series
    dates: list[date]
    cadence_days: int
    excluded_rows: int
    has_price_data: bool
    baseline_price: float | None
    baseline_discount: float


def normalize_discount_rate(value: float | None) -> float:
    """Convert raw discount (0-1 rate or 0-100 percentage) into a clamped [0, 0.95] rate."""
    if value is None or math.isnan(value):
        return 0.0
    rate = float(value)
    if rate < 0.0:
        return 0.0
    if rate > 1.0:
        rate = rate / 100.0
    return min(rate, 0.95)


def compute_calendar_features(dt: date) -> dict[str, float]:
    """Compute cyclical and calendar indicators for a given date."""
    doy = dt.timetuple().tm_yday
    angle = 2.0 * math.pi * (doy / 365.25)
    return {
        "day_of_week": float(dt.weekday()),
        "day_of_month": float(dt.day),
        "month": float(dt.month),
        "quarter": float((dt.month - 1) // 3 + 1),
        "is_weekend": 1.0 if dt.weekday() >= 5 else 0.0,
        "day_of_year_sin": math.sin(angle),
        "day_of_year_cos": math.cos(angle),
    }


def build_feature_row(
    dt: date,
    history_units: list[float],
    unit_price: float,
    discount_rate: float,
    prev_effective_price: float,
) -> dict[str, float]:
    """Build a single strictly causal feature vector from past demand history and pricing."""
    n = len(history_units)
    fallback_mean = float(np.mean(history_units)) if n > 0 else 0.0

    def _lag(k: int) -> float:
        return float(history_units[-k]) if n >= k else fallback_mean

    window_3 = history_units[-3:] if n > 0 else [0.0]
    window_7 = history_units[-7:] if n > 0 else [0.0]
    window_14 = history_units[-14:] if n > 0 else [0.0]

    effective_price = max(0.0, unit_price * (1.0 - discount_rate))
    if prev_effective_price > 0.0:
        price_change_pct = (effective_price - prev_effective_price) / prev_effective_price
    else:
        price_change_pct = 0.0

    row = compute_calendar_features(dt)
    row.update(
        {
            "lag_1": _lag(1),
            "lag_2": _lag(2),
            "lag_3": _lag(3),
            "lag_7": _lag(7),
            "lag_14": _lag(14),
            "rolling_mean_3": float(np.mean(window_3)),
            "rolling_mean_7": float(np.mean(window_7)),
            "rolling_std_7": float(np.std(window_7, ddof=0)) if len(window_7) > 1 else 0.0,
            "rolling_mean_14": float(np.mean(window_14)),
            "unit_price": float(unit_price),
            "discount_rate": float(discount_rate),
            "effective_price": float(effective_price),
            "price_change_pct": float(price_change_pct),
        }
    )
    return row


def prepare_demand_features(
    records: list[dict[str, Any]],
    product_filter: str | None = None,
) -> PreparedSeries:
    """Aggregate sales records by date and engineer strictly causal ML features."""
    if not records:
        raise ValueError("Dataset contains no sales records to train on.")

    valid_rows: list[dict[str, Any]] = []
    excluded_rows = 0

    for rec in records:
        if product_filter and rec.get("product_id") != product_filter:
            continue

        tx_date = rec.get("transaction_date")
        units = rec.get("units_sold")
        if tx_date is None or units is None:
            excluded_rows += 1
            continue

        try:
            units_f = float(units)
        except (TypeError, ValueError):
            excluded_rows += 1
            continue

        if math.isnan(units_f) or units_f < 0.0:
            excluded_rows += 1
            continue

        price = rec.get("unit_price")
        revenue = rec.get("revenue")
        discount = rec.get("discount")

        price_f: float | None = None
        if price is not None and not math.isnan(float(price)) and float(price) >= 0.0:
            price_f = float(price)
        elif (
            revenue is not None
            and not math.isnan(float(revenue))
            and units_f > 0.0
            and float(revenue) >= 0.0
        ):
            price_f = float(revenue) / units_f

        valid_rows.append(
            {
                "date": tx_date,
                "units_sold": units_f,
                "unit_price": price_f,
                "discount_rate": normalize_discount_rate(
                    float(discount) if discount is not None else None
                ),
            }
        )

    if not valid_rows:
        raise ValueError(
            "No valid rows with both a parsed date and non-negative units_sold were found."
        )

    raw_df = pd.DataFrame(valid_rows)
    has_price_data = bool(raw_df["unit_price"].notna().any())

    # Aggregate chronologically by date (volume-weighted average price & discount)
    grouped_rows: list[dict[str, Any]] = []
    for dt, grp in raw_df.groupby("date", sort=True):
        total_units = float(grp["units_sold"].sum())
        weights = grp["units_sold"].to_numpy(dtype=float)
        weight_sum = float(np.sum(weights))

        valid_prices = grp.dropna(subset=["unit_price"])
        if not valid_prices.empty:
            p_weights = valid_prices["units_sold"].to_numpy(dtype=float)
            p_vals = valid_prices["unit_price"].to_numpy(dtype=float)
            avg_price = (
                float(np.average(p_vals, weights=p_weights))
                if float(np.sum(p_weights)) > 0.0
                else float(np.mean(p_vals))
            )
        else:
            avg_price = None

        d_vals = grp["discount_rate"].to_numpy(dtype=float)
        avg_discount = (
            float(np.average(d_vals, weights=weights))
            if weight_sum > 0.0
            else float(np.mean(d_vals))
        )

        grouped_rows.append(
            {
                "date": dt,
                "units_sold": total_units,
                "unit_price": avg_price,
                "discount_rate": avg_discount,
            }
        )

    agg_df = pd.DataFrame(grouped_rows).sort_values("date").reset_index(drop=True)

    # Infer dominant period cadence (e.g., 1 day for daily, 7 days for weekly)
    if len(agg_df) >= 2:
        diffs = [
            (agg_df["date"].iloc[i] - agg_df["date"].iloc[i - 1]).days
            for i in range(1, len(agg_df))
        ]
        positive_diffs = [d for d in diffs if d > 0]
        cadence_days = int(max(1, round(float(np.median(positive_diffs))))) if positive_diffs else 1
    else:
        cadence_days = 1

    # Forward-fill occasional missing daily prices using past prices only (causal)
    if has_price_data:
        agg_df["unit_price_filled"] = agg_df["unit_price"].ffill().bfill().fillna(0.0)
    else:
        agg_df["unit_price_filled"] = 0.0

    # Build strictly causal feature matrix starting at index 1 (lag_1 requires index 0)
    feature_rows: list[dict[str, float]] = []
    targets: list[float] = []
    feature_dates: list[date] = []

    history_units: list[float] = [float(agg_df["units_sold"].iloc[0])]
    prev_eff_price = float(agg_df["unit_price_filled"].iloc[0]) * (
        1.0 - float(agg_df["discount_rate"].iloc[0])
    )

    for idx in range(1, len(agg_df)):
        dt = agg_df["date"].iloc[idx]
        u_price = float(agg_df["unit_price_filled"].iloc[idx])
        disc = float(agg_df["discount_rate"].iloc[idx])
        actual_y = float(agg_df["units_sold"].iloc[idx])

        feat = build_feature_row(
            dt=dt,
            history_units=history_units,
            unit_price=u_price,
            discount_rate=disc,
            prev_effective_price=prev_eff_price,
        )
        feature_rows.append(feat)
        targets.append(actual_y)
        feature_dates.append(dt)

        history_units.append(actual_y)
        prev_eff_price = max(0.0, u_price * (1.0 - disc))

    features_df = pd.DataFrame(feature_rows, columns=FEATURE_COLUMNS)
    target_series = pd.Series(targets, name="units_sold", dtype=float)

    # Recent baseline pricing/discount (last 7 observed periods) for baseline forecasts
    recent_slice = agg_df.tail(min(7, len(agg_df)))
    baseline_price = (
        float(recent_slice["unit_price_filled"].mean()) if has_price_data else None
    )
    baseline_discount = float(recent_slice["discount_rate"].mean())

    return PreparedSeries(
        aggregated=agg_df,
        features=features_df,
        target=target_series,
        dates=feature_dates,
        cadence_days=cadence_days,
        excluded_rows=excluded_rows,
        has_price_data=has_price_data,
        baseline_price=baseline_price,
        baseline_discount=baseline_discount,
    )
