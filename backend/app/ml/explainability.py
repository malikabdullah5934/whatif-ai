"""Exact Explainable AI (native XGBoost TreeSHAP) for demand forecasting models."""

from datetime import date, timedelta
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from app.ml.feature_engineering import FEATURE_COLUMNS, build_feature_row

FEATURE_LABELS: dict[str, str] = {
    "lag_1": "Prior-Period Demand (Lag 1)",
    "lag_7": "7-Period Demand (Lag 7)",
    "rolling_mean_7": "7-Period Rolling Avg Demand",
    "rolling_std_7": "7-Period Demand Volatility",
    "unit_price": "List Unit Price",
    "discount_rate": "Discount Rate",
    "effective_price": "Effective Net Price",
    "price_change_pct": "Step Price Change %",
    "day_of_week": "Day of Week",
    "is_weekend": "Weekend Indicator",
    "month": "Calendar Month",
    "day_of_month": "Day of Month",
}


def compute_treeshap_matrix(
    model: Any, feature_df: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray]:
    """Return (shap_values[n_rows, n_features], base_values[n_rows]) via exact XGBoost TreeSHAP.

    XGBoost's native `pred_contribs=True` implements exact TreeSHAP (Lundberg et al.)
    in C++ so `base_value + sum(shap_values) == raw_prediction` with zero extra dependencies.
    """
    if hasattr(model, "get_booster"):
        booster = model.get_booster()
        dmat = xgb.DMatrix(feature_df, feature_names=list(feature_df.columns))
        contribs = booster.predict(dmat, pred_contribs=True)
        shap_vals = np.asarray(contribs[:, :-1], dtype=float)
        base_vals = np.asarray(contribs[:, -1], dtype=float)
        return shap_vals, base_vals

    # Fallback for linear sklearn Pipeline (e.g. Ridge)
    preds = np.asarray(model.predict(feature_df), dtype=float)
    n_rows, n_cols = feature_df.shape
    return np.zeros((n_rows, n_cols), dtype=float), preds


def explain_policy_path(
    model: Any,
    feature_columns: list[str],
    last_date: date,
    cadence_days: int,
    n_steps: int,
    initial_history: list[float],
    unit_price: float,
    discount_rate: float,
    initial_prev_eff_price: float,
) -> dict[str, Any]:
    """Roll a policy forward and aggregate exact TreeSHAP contributions across the horizon."""
    history = list(initial_history)
    prev_eff = initial_prev_eff_price
    rows: list[dict[str, float]] = []
    raw_preds: list[float] = []

    for step in range(1, n_steps + 1):
        next_date = last_date + timedelta(days=step * cadence_days)
        feat = build_feature_row(
            dt=next_date,
            history_units=history,
            unit_price=unit_price,
            discount_rate=discount_rate,
            prev_effective_price=prev_eff,
        )
        rows.append(feat)
        step_df = pd.DataFrame([feat], columns=feature_columns)
        pred = float(max(0.0, model.predict(step_df)[0]))
        raw_preds.append(pred)
        history.append(pred)
        prev_eff = max(0.0, unit_price * (1.0 - discount_rate))

    horizon_df = pd.DataFrame(rows, columns=feature_columns)
    shap_matrix, base_values = compute_treeshap_matrix(model, horizon_df)

    mean_base = float(np.mean(base_values))
    mean_contribs = np.mean(shap_matrix, axis=0)
    mean_abs_contribs = np.mean(np.abs(shap_matrix), axis=0)
    total_abs = float(np.sum(mean_abs_contribs))

    mean_feature_vals = horizon_df.mean(axis=0).to_dict()
    reconstructed_mean = float(mean_base + np.sum(mean_contribs))
    actual_mean_pred = float(np.mean(raw_preds))

    attributions: list[dict[str, Any]] = []
    for idx, col in enumerate(feature_columns):
        contrib = float(mean_contribs[idx])
        abs_c = float(mean_abs_contribs[idx])
        attributions.append(
            {
                "feature": col,
                "label": FEATURE_LABELS.get(col, col),
                "mean_shap_value": round(contrib, 4),
                "mean_abs_shap": round(abs_c, 4),
                "share_pct": round((abs_c / total_abs) * 100.0, 2)
                if total_abs > 0.0
                else 0.0,
                "mean_feature_value": round(float(mean_feature_vals.get(col, 0.0)), 4),
                "direction": "positive"
                if contrib > 1e-6
                else ("negative" if contrib < -1e-6 else "neutral"),
            }
        )

    attributions.sort(key=lambda item: item["mean_abs_shap"], reverse=True)

    return {
        "method": "xgboost_exact_treeshap"
        if hasattr(model, "get_booster")
        else "model_fallback",
        "n_steps": n_steps,
        "base_value_units_per_step": round(mean_base, 4),
        "reconstructed_units_per_step": round(reconstructed_mean, 4),
        "predicted_units_per_step": round(actual_mean_pred, 4),
        "additivity_error": round(abs(reconstructed_mean - actual_mean_pred), 6),
        "attributions": attributions,
    }


def explain_model_artifact(
    artifact_path: Path, horizon_days: int = 14
) -> dict[str, Any]:
    """Compute standalone exact TreeSHAP explanation for a trained model run's baseline forecast."""
    if not artifact_path.exists():
        raise FileNotFoundError(
            f"Trained model artifact not found at '{artifact_path.name}'. "
            "Retrain the demand forecast model before requesting explanations."
        )

    bundle = joblib.load(artifact_path)
    model = bundle["model"]
    feature_columns = bundle.get("feature_columns", FEATURE_COLUMNS)
    cadence_days = int(bundle.get("cadence_days", 1))
    baseline_price = bundle.get("baseline_price")
    base_price_num = float(baseline_price) if baseline_price is not None else 0.0
    baseline_discount = float(bundle.get("baseline_discount", 0.0))
    base_eff_price = max(0.0, base_price_num * (1.0 - baseline_discount))
    last_date = date.fromisoformat(bundle["last_date"])
    recent_history = [float(u) for u in bundle.get("recent_history_units", [])]

    if not recent_history:
        raise ValueError("Model artifact is missing recent demand history.")

    n_steps = max(1, int(math.ceil(horizon_days / cadence_days)))
    return explain_policy_path(
        model=model,
        feature_columns=feature_columns,
        last_date=last_date,
        cadence_days=cadence_days,
        n_steps=n_steps,
        initial_history=recent_history,
        unit_price=base_price_num,
        discount_rate=baseline_discount,
        initial_prev_eff_price=base_eff_price,
    )
