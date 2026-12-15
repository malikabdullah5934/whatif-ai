"""XGBoost + Scikit-learn demand forecasting engine with chronological validation."""

from dataclasses import dataclass
from datetime import date, timedelta
import math
from pathlib import Path
from typing import Any
import uuid

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from app.ml.feature_engineering import (
    FEATURE_COLUMNS,
    PreparedSeries,
    build_feature_row,
    prepare_demand_features,
)

MIN_OBSERVED_PERIODS = 14
PROVENANCE_ML_FORECAST = "ml_forecast"


@dataclass
class ForecastPointData:
    forecast_date: date
    segment: str  # train | validation | future
    actual_units: float | None
    predicted_units: float
    predicted_revenue: float | None
    unit_price_used: float | None
    discount_used: float | None
    provenance: str = PROVENANCE_ML_FORECAST


@dataclass
class TrainingResult:
    model_type: str
    baseline_model_type: str
    horizon_days: int
    cadence_days: int
    training_rows: int
    validation_rows: int
    excluded_rows: int
    mae: float
    rmse: float
    mape: float | None
    r2_score: float
    baseline_mae: float
    baseline_rmse: float
    residual_std: float
    residuals: list[float]
    feature_importance: list[dict[str, Any]]
    artifact_path: str
    points: list[ForecastPointData]
    provenance: str = PROVENANCE_ML_FORECAST


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray) -> float | None:
    mask = y_true > 0.0
    if not np.any(mask):
        return None
    pct_errors = np.abs((y_true[mask] - y_pred[mask]) / y_true[mask]) * 100.0
    val = float(np.mean(pct_errors))
    return None if math.isnan(val) or math.isinf(val) else round(val, 2)


def _safe_r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(y_true) < 2 or float(np.std(y_true)) == 0.0:
        return 0.0
    val = float(r2_score(y_true, y_pred))
    return 0.0 if math.isnan(val) or math.isinf(val) else round(val, 4)


def _build_xgb_model(n_train: int) -> XGBRegressor:
    n_estimators = 120 if n_train >= 30 else 60
    max_depth = 4 if n_train >= 30 else 3
    return XGBRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=0.06,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_lambda=1.0,
        random_state=42,
        objective="reg:squarederror",
        n_jobs=1,
    )


def _compute_revenue(
    units: float, unit_price: float | None, discount_rate: float
) -> float | None:
    if unit_price is None:
        return None
    eff_price = max(0.0, unit_price * (1.0 - discount_rate))
    return round(units * eff_price, 2)


def train_and_forecast(
    records: list[dict[str, Any]],
    horizon_days: int = 14,
    product_filter: str | None = None,
    artifacts_dir: Path | None = None,
    run_id: uuid.UUID | None = None,
) -> TrainingResult:
    """Train XGBoost + Ridge baseline on chronological retail data and forecast future demand."""
    if horizon_days < 1 or horizon_days > 90:
        raise ValueError("horizon_days must be between 1 and 90.")

    prepared: PreparedSeries = prepare_demand_features(
        records=records, product_filter=product_filter
    )

    n_periods = len(prepared.aggregated)
    if n_periods < MIN_OBSERVED_PERIODS:
        raise ValueError(
            f"Insufficient historical time periods for ML demand forecasting: "
            f"found {n_periods} unique dated period(s), require at least {MIN_OBSERVED_PERIODS}."
        )

    X = prepared.features
    y = prepared.target
    n_samples = len(X)

    # Strictly chronological 80/20 split (minimum 3 validation periods)
    val_size = max(3, int(round(n_samples * 0.20)))
    if n_samples - val_size < 8:
        val_size = max(2, n_samples - 8)
    split_idx = n_samples - val_size

    X_train, X_val = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_val = y.iloc[:split_idx], y.iloc[split_idx:]

    # 1. Scikit-learn Ridge baseline
    baseline_model = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=1.0)),
        ]
    )
    baseline_model.fit(X_train, y_train)
    baseline_val_pred = np.clip(baseline_model.predict(X_val), 0.0, None)
    baseline_mae = round(float(mean_absolute_error(y_val, baseline_val_pred)), 4)
    baseline_rmse = round(
        float(math.sqrt(mean_squared_error(y_val, baseline_val_pred))), 4
    )

    # 2. Primary XGBoost model evaluated strictly out-of-sample
    xgb_val_model = _build_xgb_model(len(X_train))
    xgb_val_model.fit(X_train, y_train)

    train_pred = np.clip(xgb_val_model.predict(X_train), 0.0, None)
    val_pred = np.clip(xgb_val_model.predict(X_val), 0.0, None)

    y_val_arr = y_val.to_numpy(dtype=float)
    mae = round(float(mean_absolute_error(y_val_arr, val_pred)), 4)
    rmse = round(float(math.sqrt(mean_squared_error(y_val_arr, val_pred))), 4)
    mape = _safe_mape(y_val_arr, val_pred)
    r2 = _safe_r2(y_val_arr, val_pred)

    # Empirical out-of-sample residuals (persisted for Milestone 4 Monte Carlo)
    residuals_arr = y_val_arr - val_pred
    residual_std = (
        round(float(np.std(residuals_arr, ddof=1)), 4)
        if len(residuals_arr) > 1
        else round(float(np.std(residuals_arr)), 4)
    )
    residuals_list = [round(float(r), 4) for r in residuals_arr.tolist()]

    # 3. Refit final XGBoost on full history for maximum forecast recency
    final_model = _build_xgb_model(len(X))
    final_model.fit(X, y)

    raw_importances = final_model.feature_importances_
    total_imp = float(np.sum(raw_importances))
    feature_importance = sorted(
        [
            {
                "feature": col,
                "importance": round(
                    float(imp) / total_imp if total_imp > 0.0 else 0.0, 4
                ),
            }
            for col, imp in zip(FEATURE_COLUMNS, raw_importances)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    # 4. Build historical train + validation points (using honest holdout predictions)
    points: list[ForecastPointData] = []
    agg_df = prepared.aggregated

    for idx in range(n_samples):
        dt = prepared.dates[idx]
        actual_val = round(float(y.iloc[idx]), 4)
        pred_val = round(
            float(train_pred[idx] if idx < split_idx else val_pred[idx - split_idx]),
            4,
        )
        segment = "train" if idx < split_idx else "validation"
        price_used = (
            round(float(agg_df["unit_price_filled"].iloc[idx + 1]), 4)
            if prepared.has_price_data
            else None
        )
        disc_used = round(float(agg_df["discount_rate"].iloc[idx + 1]), 4)

        points.append(
            ForecastPointData(
                forecast_date=dt,
                segment=segment,
                actual_units=actual_val,
                predicted_units=pred_val,
                predicted_revenue=_compute_revenue(pred_val, price_used, disc_used),
                unit_price_used=price_used,
                discount_used=disc_used,
                provenance=PROVENANCE_ML_FORECAST,
            )
        )

    # 5. Recursive multi-step future forecast using baseline recent pricing/discount
    history_units = [float(u) for u in agg_df["units_sold"].tolist()]
    last_date: date = agg_df["date"].iloc[-1]
    base_price = prepared.baseline_price
    base_price_num = base_price if base_price is not None else 0.0
    base_discount = prepared.baseline_discount
    prev_eff_price = float(agg_df["unit_price_filled"].iloc[-1]) * (
        1.0 - float(agg_df["discount_rate"].iloc[-1])
    )

    n_future_steps = max(1, int(math.ceil(horizon_days / prepared.cadence_days)))
    for step in range(1, n_future_steps + 1):
        next_date = last_date + timedelta(days=step * prepared.cadence_days)
        feat_dict = build_feature_row(
            dt=next_date,
            history_units=history_units,
            unit_price=base_price_num,
            discount_rate=base_discount,
            prev_effective_price=prev_eff_price,
        )
        step_df = pd.DataFrame([feat_dict], columns=FEATURE_COLUMNS)
        pred_units = round(float(max(0.0, final_model.predict(step_df)[0])), 4)

        points.append(
            ForecastPointData(
                forecast_date=next_date,
                segment="future",
                actual_units=None,
                predicted_units=pred_units,
                predicted_revenue=_compute_revenue(
                    pred_units, base_price, base_discount
                ),
                unit_price_used=round(base_price, 4) if base_price is not None else None,
                discount_used=round(base_discount, 4),
                provenance=PROVENANCE_ML_FORECAST,
            )
        )

        history_units.append(pred_units)
        prev_eff_price = max(0.0, base_price_num * (1.0 - base_discount))

    # 6. Persist model bundle for Milestone 4 simulations
    artifact_path_str = ""
    if artifacts_dir is not None:
        artifacts_dir.mkdir(parents=True, exist_ok=True)
        file_stem = str(run_id or uuid.uuid4())
        artifact_file = artifacts_dir / f"demand_model_{file_stem}.joblib"
        joblib.dump(
            {
                "model": final_model,
                "feature_columns": FEATURE_COLUMNS,
                "cadence_days": prepared.cadence_days,
                "has_price_data": prepared.has_price_data,
                "baseline_price": base_price,
                "baseline_discount": base_discount,
                "residual_std": residual_std,
                "residuals": residuals_list,
                "last_date": last_date.isoformat(),
                "recent_history_units": history_units[: len(agg_df)][-30:],
                "provenance": PROVENANCE_ML_FORECAST,
            },
            artifact_file,
        )
        artifact_path_str = str(artifact_file)

    return TrainingResult(
        model_type="xgboost_regressor",
        baseline_model_type="ridge_regression",
        horizon_days=horizon_days,
        cadence_days=prepared.cadence_days,
        training_rows=int(len(X_train)),
        validation_rows=int(len(X_val)),
        excluded_rows=prepared.excluded_rows,
        mae=mae,
        rmse=rmse,
        mape=mape,
        r2_score=r2,
        baseline_mae=baseline_mae,
        baseline_rmse=baseline_rmse,
        residual_std=residual_std,
        residuals=residuals_list,
        feature_importance=feature_importance,
        artifact_path=artifact_path_str,
        points=points,
        provenance=PROVENANCE_ML_FORECAST,
    )
