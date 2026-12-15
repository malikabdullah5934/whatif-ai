"""SciPy Constrained Decision Optimizer with TreeSHAP explainability."""

from dataclasses import dataclass
from datetime import date
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from scipy.optimize import minimize

from app.ml.explainability import explain_policy_path
from app.ml.feature_engineering import FEATURE_COLUMNS
from app.ml.monte_carlo import _forecast_deterministic_path

PROVENANCE_OPTIMIZATION = "constrained_optimization"


@dataclass
class OptimizationOutput:
    objective: str
    horizon_days: int
    min_price_change_pct: float
    max_price_change_pct: float
    min_discount_pct: float
    max_discount_pct: float
    unit_cost: float | None
    min_margin_pct: float | None
    min_volume_ratio: float
    optimal_price_change_pct: float | None
    optimal_discount_pct: float | None
    optimal_effective_price: float | None
    baseline_units: float
    baseline_revenue: float | None
    baseline_profit: float | None
    optimal_units: float | None
    optimal_revenue: float | None
    optimal_profit: float | None
    revenue_lift_pct: float | None
    profit_lift_pct: float | None
    constraints_satisfied: bool
    result_json: dict[str, Any]
    provenance: str = PROVENANCE_OPTIMIZATION


def run_constrained_optimization(
    artifact_path: Path,
    objective: str = "maximize_revenue",
    horizon_days: int = 14,
    min_price_change_pct: float = -25.0,
    max_price_change_pct: float = 25.0,
    min_discount_pct: float = 0.0,
    max_discount_pct: float = 30.0,
    unit_cost: float | None = None,
    min_margin_pct: float | None = None,
    min_volume_ratio: float = 0.8,
) -> OptimizationOutput:
    """Find optimal (price_change_pct, discount_pct) under business guardrails via grid + SciPy."""
    if objective not in ("maximize_revenue", "maximize_profit"):
        raise ValueError(
            "Objective must be either 'maximize_revenue' or 'maximize_profit'."
        )
    if objective == "maximize_profit" and unit_cost is None:
        raise ValueError(
            "unit_cost is required when objective is 'maximize_profit'."
        )
    if min_price_change_pct > max_price_change_pct:
        raise ValueError("min_price_change_pct cannot exceed max_price_change_pct.")
    if min_discount_pct > max_discount_pct:
        raise ValueError("min_discount_pct cannot exceed max_discount_pct.")

    if not artifact_path.exists():
        raise FileNotFoundError(
            f"Trained model artifact not found at '{artifact_path.name}'. "
            "Retrain the demand forecast model before running optimization."
        )

    bundle = joblib.load(artifact_path)
    model = bundle["model"]
    feature_columns = bundle.get("feature_columns", FEATURE_COLUMNS)
    cadence_days = int(bundle.get("cadence_days", 1))
    has_price_data = bool(bundle.get("has_price_data", False))
    baseline_price: float | None = bundle.get("baseline_price")
    baseline_discount = float(bundle.get("baseline_discount", 0.0))
    last_date = date.fromisoformat(bundle["last_date"])
    recent_history = [float(u) for u in bundle.get("recent_history_units", [])]

    if not recent_history:
        raise ValueError("Model artifact is missing recent demand history.")
    if not has_price_data or baseline_price is None or baseline_price <= 0.0:
        raise ValueError(
            "Pricing optimization requires a historical dataset with a positive unit_price column."
        )

    n_steps = max(1, int(math.ceil(horizon_days / cadence_days)))
    base_price_num = float(baseline_price)
    base_discount_pct = round(baseline_discount * 100.0, 2)
    base_eff_price = max(0.0, base_price_num * (1.0 - baseline_discount))

    warnings: list[str] = []
    if min_margin_pct is not None and unit_cost is None:
        warnings.append(
            "min_margin_pct was ignored because unit_cost was not provided."
        )

    # 1. Baseline forecast evaluation
    _, base_units_arr = _forecast_deterministic_path(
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
    baseline_units = float(np.sum(base_units_arr))
    baseline_revenue = float(baseline_units * base_eff_price)
    baseline_profit = (
        float(baseline_units * (base_eff_price - float(unit_cost)))
        if unit_cost is not None
        else None
    )
    min_required_units = baseline_units * float(min_volume_ratio)

    eval_cache: dict[tuple[float, float], dict[str, Any]] = {}

    def evaluate_candidate(price_pct: float, disc_pct: float) -> dict[str, Any]:
        key = (round(float(price_pct), 3), round(float(disc_pct), 3))
        if key in eval_cache:
            return eval_cache[key]

        p_pct, d_pct = key
        target_price = max(0.01, base_price_num * (1.0 + p_pct / 100.0))
        disc_rate = min(max(d_pct / 100.0, 0.0), 0.95)
        eff_price = max(0.0, target_price * (1.0 - disc_rate))

        _, units_arr = _forecast_deterministic_path(
            model=model,
            feature_columns=feature_columns,
            last_date=last_date,
            cadence_days=cadence_days,
            n_steps=n_steps,
            initial_history=recent_history,
            unit_price=target_price,
            discount_rate=disc_rate,
            initial_prev_eff_price=base_eff_price,
            demand_shock_pct=0.0,
        )
        total_units = float(np.sum(units_arr))
        total_revenue = float(total_units * eff_price)
        total_profit: float | None = None
        margin_pct: float | None = None

        if unit_cost is not None:
            total_profit = float(total_units * (eff_price - float(unit_cost)))
            margin_pct = (
                ((eff_price - float(unit_cost)) / eff_price) * 100.0
                if eff_price > 0.0
                else -100.0
            )

        volume_ok = total_units + 1e-6 >= min_required_units
        margin_ok = True
        if min_margin_pct is not None and unit_cost is not None and margin_pct is not None:
            margin_ok = margin_pct + 1e-6 >= float(min_margin_pct)

        feasible = volume_ok and margin_ok
        score = (
            total_profit
            if (objective == "maximize_profit" and total_profit is not None)
            else total_revenue
        )

        res = {
            "price_change_pct": p_pct,
            "discount_pct": d_pct,
            "target_unit_price": target_price,
            "effective_price": eff_price,
            "units": total_units,
            "revenue": total_revenue,
            "profit": total_profit,
            "margin_pct": margin_pct,
            "volume_ok": volume_ok,
            "margin_ok": margin_ok,
            "feasible": feasible,
            "score": score,
        }
        eval_cache[key] = res
        return res

    # 2. Coarse 2D grid search (handles piecewise-constant XGBoost trees cleanly)
    n_price_pts = 11 if max_price_change_pct > min_price_change_pct else 1
    n_disc_pts = 7 if max_discount_pct > min_discount_pct else 1
    price_grid = np.linspace(min_price_change_pct, max_price_change_pct, n_price_pts)
    disc_grid = np.linspace(min_discount_pct, max_discount_pct, n_disc_pts)

    candidates: list[dict[str, Any]] = []
    for p_val in price_grid:
        for d_val in disc_grid:
            candidates.append(evaluate_candidate(float(p_val), float(d_val)))

    # Ensure baseline point is tested if inside bounds
    if (
        min_price_change_pct <= 0.0 <= max_price_change_pct
        and min_discount_pct <= base_discount_pct <= max_discount_pct
    ):
        candidates.append(evaluate_candidate(0.0, base_discount_pct))

    feasible_candidates = [c for c in candidates if c["feasible"]]
    best_candidate: dict[str, Any] | None = None
    solver_method = "grid_plus_scipy_nelder_mead"
    scipy_iterations = 0

    if feasible_candidates:
        best_candidate = max(feasible_candidates, key=lambda c: c["score"])

        # 3. SciPy local refinement (Nelder-Mead with bound & constraint penalty)
        if n_price_pts > 1 or n_disc_pts > 1:
            def penalized_loss(x: np.ndarray) -> float:
                p_x = float(x[0])
                d_x = float(x[1])
                if (
                    p_x < min_price_change_pct
                    or p_x > max_price_change_pct
                    or d_x < min_discount_pct
                    or d_x > max_discount_pct
                ):
                    return 1e18
                ev = evaluate_candidate(p_x, d_x)
                if not ev["feasible"]:
                    return 1e15 - ev["score"]
                return -ev["score"]

            x0 = np.array(
                [best_candidate["price_change_pct"], best_candidate["discount_pct"]],
                dtype=float,
            )
            opt_res = minimize(
                penalized_loss,
                x0=x0,
                method="Nelder-Mead",
                options={"maxiter": 35, "xatol": 0.25, "fatol": 1e-2},
            )
            scipy_iterations = int(getattr(opt_res, "nit", 0))
            p_ref = float(np.clip(opt_res.x[0], min_price_change_pct, max_price_change_pct))
            d_ref = float(np.clip(opt_res.x[1], min_discount_pct, max_discount_pct))
            refined = evaluate_candidate(p_ref, d_ref)
            if refined["feasible"] and refined["score"] > best_candidate["score"]:
                best_candidate = refined

    constraints_satisfied = best_candidate is not None
    if not constraints_satisfied:
        margin_fail_count = sum(1 for c in candidates if not c["margin_ok"])
        volume_fail_count = sum(1 for c in candidates if not c["volume_ok"])
        reasons: list[str] = []
        if margin_fail_count == len(candidates) and min_margin_pct is not None:
            reasons.append(
                f"no price/discount combination achieved the {min_margin_pct:.1f}% minimum gross margin floor"
            )
        if volume_fail_count == len(candidates):
            reasons.append(
                f"no combination retained at least {min_volume_ratio * 100.0:.0f}% of baseline unit volume"
            )
        if not reasons:
            reasons.append(
                "margin and volume guardrails could not be satisfied simultaneously within the given bounds"
            )
        warnings.append(
            "No feasible policy found: " + "; ".join(reasons) + ". Widen price/discount bounds or relax guardrails."
        )

    # Check if unit volume was completely invariant across candidates (flat-price transparency)
    unit_spread = max(c["units"] for c in candidates) - min(c["units"] for c in candidates)
    if unit_spread < 1e-3 and (max_price_change_pct - min_price_change_pct) >= 5.0:
        warnings.append(
            "Predicted unit volume did not vary across the price search range. "
            "The historical dataset likely had little or no price variation for XGBoost to learn price elasticity."
        )

    # 4. Build 15-point Price Sensitivity Frontier at optimal discount (or midpoint if infeasible)
    frontier_discount_pct = (
        best_candidate["discount_pct"]
        if best_candidate is not None
        else round((min_discount_pct + max_discount_pct) / 2.0, 2)
    )
    frontier_prices = np.linspace(
        min_price_change_pct,
        max_price_change_pct,
        15 if max_price_change_pct > min_price_change_pct else 1,
    )
    sensitivity_frontier: list[dict[str, Any]] = []
    for p_val in frontier_prices:
        ev = evaluate_candidate(float(p_val), frontier_discount_pct)
        sensitivity_frontier.append(
            {
                "price_change_pct": round(ev["price_change_pct"], 2),
                "effective_price": round(ev["effective_price"], 4),
                "units": round(ev["units"], 2),
                "revenue": round(ev["revenue"], 2),
                "profit": round(ev["profit"], 2) if ev["profit"] is not None else None,
                "margin_pct": round(ev["margin_pct"], 2)
                if ev["margin_pct"] is not None
                else None,
                "feasible": ev["feasible"],
            }
        )

    # 5. Exact TreeSHAP explainability (baseline + optimal policy)
    baseline_explanation = explain_policy_path(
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

    optimal_explanation: dict[str, Any] | None = None
    if best_candidate is not None:
        optimal_explanation = explain_policy_path(
            model=model,
            feature_columns=feature_columns,
            last_date=last_date,
            cadence_days=cadence_days,
            n_steps=n_steps,
            initial_history=recent_history,
            unit_price=best_candidate["target_unit_price"],
            discount_rate=min(max(best_candidate["discount_pct"] / 100.0, 0.0), 0.95),
            initial_prev_eff_price=base_eff_price,
        )

    # Summary outcome metrics
    optimal_price_change_pct = (
        round(best_candidate["price_change_pct"], 2) if best_candidate else None
    )
    optimal_discount_pct = (
        round(best_candidate["discount_pct"], 2) if best_candidate else None
    )
    optimal_effective_price = (
        round(best_candidate["effective_price"], 4) if best_candidate else None
    )
    optimal_units = round(best_candidate["units"], 2) if best_candidate else None
    optimal_revenue = round(best_candidate["revenue"], 2) if best_candidate else None
    optimal_profit = (
        round(best_candidate["profit"], 2)
        if (best_candidate and best_candidate["profit"] is not None)
        else None
    )

    revenue_lift_pct = (
        round(((optimal_revenue - baseline_revenue) / baseline_revenue) * 100.0, 2)
        if (optimal_revenue is not None and baseline_revenue > 0.0)
        else None
    )
    profit_lift_pct = (
        round(((optimal_profit - baseline_profit) / abs(baseline_profit)) * 100.0, 2)
        if (
            optimal_profit is not None
            and baseline_profit is not None
            and abs(baseline_profit) > 1e-6
        )
        else None
    )

    result_json = {
        "provenance": PROVENANCE_OPTIMIZATION,
        "solver_method": solver_method,
        "candidates_evaluated": len(eval_cache),
        "scipy_iterations": scipy_iterations,
        "baseline_unit_price": round(base_price_num, 4),
        "baseline_discount_pct": base_discount_pct,
        "baseline_effective_price": round(base_eff_price, 4),
        "optimal_margin_pct": round(best_candidate["margin_pct"], 2)
        if (best_candidate and best_candidate["margin_pct"] is not None)
        else None,
        "frontier_discount_pct": frontier_discount_pct,
        "sensitivity_frontier": sensitivity_frontier,
        "baseline_explanation": baseline_explanation,
        "optimal_explanation": optimal_explanation,
        "warnings": warnings,
    }

    return OptimizationOutput(
        objective=objective,
        horizon_days=horizon_days,
        min_price_change_pct=min_price_change_pct,
        max_price_change_pct=max_price_change_pct,
        min_discount_pct=min_discount_pct,
        max_discount_pct=max_discount_pct,
        unit_cost=unit_cost,
        min_margin_pct=min_margin_pct,
        min_volume_ratio=min_volume_ratio,
        optimal_price_change_pct=optimal_price_change_pct,
        optimal_discount_pct=optimal_discount_pct,
        optimal_effective_price=optimal_effective_price,
        baseline_units=round(baseline_units, 2),
        baseline_revenue=round(baseline_revenue, 2),
        baseline_profit=round(baseline_profit, 2)
        if baseline_profit is not None
        else None,
        optimal_units=optimal_units,
        optimal_revenue=optimal_revenue,
        optimal_profit=optimal_profit,
        revenue_lift_pct=revenue_lift_pct,
        profit_lift_pct=profit_lift_pct,
        constraints_satisfied=constraints_satisfied,
        result_json=result_json,
        provenance=PROVENANCE_OPTIMIZATION,
    )
