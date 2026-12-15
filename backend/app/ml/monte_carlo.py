"""Residual-calibrated Monte Carlo What-If simulation engine."""

from dataclasses import dataclass
from datetime import date, timedelta
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.ml.feature_engineering import FEATURE_COLUMNS, build_feature_row

PROVENANCE_MONTE_CARLO = "monte_carlo_simulation"


@dataclass
class SimulationOutput:
    horizon_days: int
    n_simulations: int
    price_change_pct: float
    target_unit_price: float | None
    target_discount_pct: float
    unit_cost: float | None
    demand_shock_pct: float
    revenue_target: float | None
    baseline_total_units: float
    baseline_total_revenue: float | None
    p10_units: float
    p50_units: float
    p90_units: float
    p10_revenue: float | None
    p50_revenue: float | None
    p90_revenue: float | None
    var_95_revenue: float | None
    p10_profit: float | None
    p50_profit: float | None
    p90_profit: float | None
    prob_beat_baseline: float | None
    prob_shortfall: float | None
    result_json: dict[str, Any]
    provenance: str = PROVENANCE_MONTE_CARLO


def _forecast_deterministic_path(
    model: Any,
    feature_columns: list[str],
    last_date: date,
    cadence_days: int,
    n_steps: int,
    initial_history: list[float],
    unit_price: float,
    discount_rate: float,
    initial_prev_eff_price: float,
    demand_shock_pct: float = 0.0,
) -> tuple[list[date], np.ndarray]:
    """Generate deterministic recursive demand predictions for a given pricing policy."""
    history = list(initial_history)
    prev_eff = initial_prev_eff_price
    shock_mult = max(0.0, 1.0 + (demand_shock_pct / 100.0))

    dates: list[date] = []
    preds: list[float] = []

    for step in range(1, n_steps + 1):
        next_date = last_date + timedelta(days=step * cadence_days)
        feat = build_feature_row(
            dt=next_date,
            history_units=history,
            unit_price=unit_price,
            discount_rate=discount_rate,
            prev_effective_price=prev_eff,
        )
        step_df = pd.DataFrame([feat], columns=feature_columns)
        raw_pred = float(max(0.0, model.predict(step_df)[0]))
        adj_pred = max(0.0, raw_pred * shock_mult)

        dates.append(next_date)
        preds.append(adj_pred)

        history.append(adj_pred)
        prev_eff = max(0.0, unit_price * (1.0 - discount_rate))

    return dates, np.asarray(preds, dtype=float)


def _build_histogram(values: np.ndarray, bins: int = 20) -> list[dict[str, Any]]:
    """Build JSON-safe histogram bins for Recharts outcome distribution charts."""
    if len(values) == 0:
        return []
    if float(np.min(values)) == float(np.max(values)):
        center = round(float(values[0]), 2)
        return [
            {
                "bin_start": center,
                "bin_end": center,
                "label": f"{center:,.0f}",
                "count": int(len(values)),
                "pct": 100.0,
            }
        ]

    counts, edges = np.histogram(values, bins=bins)
    total = float(len(values))
    result = []
    for i, cnt in enumerate(counts):
        lo = round(float(edges[i]), 2)
        hi = round(float(edges[i + 1]), 2)
        mid = (lo + hi) / 2.0
        result.append(
            {
                "bin_start": lo,
                "bin_end": hi,
                "label": f"{mid:,.0f}",
                "count": int(cnt),
                "pct": round((float(cnt) / total) * 100.0, 2),
            }
        )
    return result


def run_monte_carlo_simulation(
    artifact_path: Path,
    horizon_days: int = 14,
    n_simulations: int = 1000,
    price_change_pct: float = 0.0,
    target_discount_pct: float | None = None,
    unit_cost: float | None = None,
    demand_shock_pct: float = 0.0,
    revenue_target: float | None = None,
    random_seed: int = 42,
) -> SimulationOutput:
    """Run vectorized residual-calibrated Monte Carlo simulation from a trained XGBoost bundle."""
    if not artifact_path.exists():
        raise FileNotFoundError(
            f"Trained model artifact not found at '{artifact_path.name}'. "
            "Retrain the demand forecast model before running simulations."
        )

    bundle = joblib.load(artifact_path)
    model = bundle["model"]
    feature_columns = bundle.get("feature_columns", FEATURE_COLUMNS)
    cadence_days = int(bundle.get("cadence_days", 1))
    has_price_data = bool(bundle.get("has_price_data", False))
    baseline_price: float | None = bundle.get("baseline_price")
    baseline_discount = float(bundle.get("baseline_discount", 0.0))
    residual_std = float(bundle.get("residual_std", 0.0))
    raw_residuals = [float(r) for r in bundle.get("residuals", [])]
    last_date = date.fromisoformat(bundle["last_date"])
    recent_history = [float(u) for u in bundle.get("recent_history_units", [])]

    if not recent_history:
        raise ValueError("Model artifact is missing recent demand history.")

    n_steps = max(1, int(math.ceil(horizon_days / cadence_days)))
    warnings: list[str] = []

    base_price_num = float(baseline_price) if baseline_price is not None else 0.0
    if has_price_data and baseline_price is not None:
        target_unit_price: float | None = round(
            max(0.01, baseline_price * (1.0 + price_change_pct / 100.0)), 4
        )
        target_price_num = float(target_unit_price)
    else:
        target_unit_price = None
        target_price_num = 0.0
        warnings.append(
            "Historical dataset had no unit_price column; revenue and profit metrics are omitted."
        )

    if target_discount_pct is None:
        resolved_discount_pct = round(baseline_discount * 100.0, 2)
    else:
        resolved_discount_pct = float(target_discount_pct)
    target_discount_rate = min(max(resolved_discount_pct / 100.0, 0.0), 0.95)

    base_eff_price = max(0.0, base_price_num * (1.0 - baseline_discount))
    scen_eff_price = max(0.0, target_price_num * (1.0 - target_discount_rate))

    # 1. Baseline ML trajectory (ml_forecast reference)
    dates, baseline_units = _forecast_deterministic_path(
        model=model,
        feature_columns=feature_columns,
        last_date=last_date,
        cadence_days=cadence_days,
        n_steps=n_steps,
        initial_history=recent_history,
        unit_price=base_price_num,
        discount_rate=baseline_discount,
        initial_prev_eff_price=base_eff_price,
        demand_shock_pct=0.0,
    )

    # 2. Scenario deterministic trajectory under modified levers
    _, scenario_mean_units = _forecast_deterministic_path(
        model=model,
        feature_columns=feature_columns,
        last_date=last_date,
        cadence_days=cadence_days,
        n_steps=n_steps,
        initial_history=recent_history,
        unit_price=target_price_num,
        discount_rate=target_discount_rate,
        initial_prev_eff_price=base_eff_price,
        demand_shock_pct=demand_shock_pct,
    )

    # Detect whether price/discount change moved model predictions (flat-price transparency)
    if (
        (abs(price_change_pct) >= 5.0 or abs(target_discount_rate - baseline_discount) >= 0.05)
        and abs(demand_shock_pct) < 1e-6
        and float(np.max(np.abs(scenario_mean_units - baseline_units))) < 1e-4
    ):
        warnings.append(
            "Demand volume did not shift with price/discount changes. This typically indicates "
            "the historical dataset had little or no price/discount variation for XGBoost to learn elasticity."
        )

    # 3. Residual-calibrated Monte Carlo sampling (vectorized NumPy)
    rng = np.random.default_rng(random_seed)
    empirical_arr = np.asarray(raw_residuals, dtype=float)
    if len(empirical_arr) >= 3 and float(np.std(empirical_arr)) > 0.0:
        centered_residuals = empirical_arr - float(np.mean(empirical_arr))
        noise = rng.choice(centered_residuals, size=(n_simulations, n_steps), replace=True)
        calibration_method = "empirical_residual_bootstrap"
    elif residual_std > 0.0:
        noise = rng.normal(loc=0.0, scale=residual_std, size=(n_simulations, n_steps))
        calibration_method = "normal_residual_std"
    else:
        noise = np.zeros((n_simulations, n_steps), dtype=float)
        calibration_method = "zero_residual_variance"
        warnings.append(
            "Out-of-sample validation residual variance is zero; confidence bands collapse to the deterministic path."
        )

    sim_units = np.clip(scenario_mean_units[np.newaxis, :] + noise, 0.0, None)
    sim_total_units = np.sum(sim_units, axis=1)

    baseline_total_units = round(float(np.sum(baseline_units)), 2)
    p10_units = round(float(np.percentile(sim_total_units, 10)), 2)
    p50_units = round(float(np.percentile(sim_total_units, 50)), 2)
    p90_units = round(float(np.percentile(sim_total_units, 90)), 2)

    units_delta_pct = (
        round(((p50_units - baseline_total_units) / baseline_total_units) * 100.0, 2)
        if baseline_total_units > 0.0
        else None
    )

    # Revenue & profit distributions (only when price/cost exist)
    baseline_total_revenue: float | None = None
    p10_revenue: float | None = None
    p50_revenue: float | None = None
    p90_revenue: float | None = None
    var_95_revenue: float | None = None
    revenue_delta_pct: float | None = None
    prob_beat_baseline: float | None = None
    prob_shortfall: float | None = None
    p10_profit: float | None = None
    p50_profit: float | None = None
    p90_profit: float | None = None
    revenue_histogram: list[dict[str, Any]] = []

    if has_price_data and target_unit_price is not None:
        baseline_rev_series = baseline_units * base_eff_price
        baseline_total_revenue = round(float(np.sum(baseline_rev_series)), 2)

        sim_rev = sim_units * scen_eff_price
        sim_total_rev = np.sum(sim_rev, axis=1)

        p10_revenue = round(float(np.percentile(sim_total_rev, 10)), 2)
        p50_revenue = round(float(np.percentile(sim_total_rev, 50)), 2)
        p90_revenue = round(float(np.percentile(sim_total_rev, 90)), 2)
        var_95_revenue = round(float(np.percentile(sim_total_rev, 5)), 2)

        if baseline_total_revenue > 0.0:
            revenue_delta_pct = round(
                ((p50_revenue - baseline_total_revenue) / baseline_total_revenue) * 100.0,
                2,
            )
        prob_beat_baseline = round(
            float(np.mean(sim_total_rev > baseline_total_revenue)) * 100.0, 2
        )
        if revenue_target is not None:
            prob_shortfall = round(
                float(np.mean(sim_total_rev < revenue_target)) * 100.0, 2
            )

        revenue_histogram = _build_histogram(sim_total_rev, bins=20)

        if unit_cost is not None:
            unit_margin = scen_eff_price - float(unit_cost)
            sim_total_profit = sim_total_units * unit_margin
            p10_profit = round(float(np.percentile(sim_total_profit, 10)), 2)
            p50_profit = round(float(np.percentile(sim_total_profit, 50)), 2)
            p90_profit = round(float(np.percentile(sim_total_profit, 90)), 2)
            if unit_margin < 0:
                warnings.append(
                    f"Effective unit price (${scen_eff_price:.2f}) is below unit cost (${unit_cost:.2f}); projected gross margin is negative."
                )

    # Per-date fan chart series
    fan_series: list[dict[str, Any]] = []
    for idx, dt in enumerate(dates):
        step_u = sim_units[:, idx]
        u_p10 = round(float(np.percentile(step_u, 10)), 2)
        u_p50 = round(float(np.percentile(step_u, 50)), 2)
        u_p90 = round(float(np.percentile(step_u, 90)), 2)
        b_u = round(float(baseline_units[idx]), 2)

        point: dict[str, Any] = {
            "date": dt.isoformat(),
            "baseline_units": b_u,
            "p10_units": u_p10,
            "p50_units": u_p50,
            "p90_units": u_p90,
        }
        if has_price_data and target_unit_price is not None:
            point.update(
                {
                    "baseline_revenue": round(b_u * base_eff_price, 2),
                    "p10_revenue": round(u_p10 * scen_eff_price, 2),
                    "p50_revenue": round(u_p50 * scen_eff_price, 2),
                    "p90_revenue": round(u_p90 * scen_eff_price, 2),
                }
            )
        else:
            point.update(
                {
                    "baseline_revenue": None,
                    "p10_revenue": None,
                    "p50_revenue": None,
                    "p90_revenue": None,
                }
            )
        fan_series.append(point)

    result_json = {
        "provenance": PROVENANCE_MONTE_CARLO,
        "calibration_method": calibration_method,
        "residual_std": residual_std,
        "empirical_residual_count": len(raw_residuals),
        "baseline_unit_price": round(baseline_price, 4) if baseline_price is not None else None,
        "baseline_discount_pct": round(baseline_discount * 100.0, 2),
        "baseline_effective_price": round(base_eff_price, 4) if has_price_data else None,
        "scenario_effective_price": round(scen_eff_price, 4) if has_price_data else None,
        "units_delta_pct": units_delta_pct,
        "revenue_delta_pct": revenue_delta_pct,
        "warnings": warnings,
        "fan_series": fan_series,
        "revenue_histogram": revenue_histogram,
    }

    return SimulationOutput(
        horizon_days=horizon_days,
        n_simulations=n_simulations,
        price_change_pct=price_change_pct,
        target_unit_price=target_unit_price,
        target_discount_pct=resolved_discount_pct,
        unit_cost=unit_cost,
        demand_shock_pct=demand_shock_pct,
        revenue_target=revenue_target,
        baseline_total_units=baseline_total_units,
        baseline_total_revenue=baseline_total_revenue,
        p10_units=p10_units,
        p50_units=p50_units,
        p90_units=p90_units,
        p10_revenue=p10_revenue,
        p50_revenue=p50_revenue,
        p90_revenue=p90_revenue,
        var_95_revenue=var_95_revenue,
        p10_profit=p10_profit,
        p50_profit=p50_profit,
        p90_profit=p90_profit,
        prob_beat_baseline=prob_beat_baseline,
        prob_shortfall=prob_shortfall,
        result_json=result_json,
        provenance=PROVENANCE_MONTE_CARLO,
    )
