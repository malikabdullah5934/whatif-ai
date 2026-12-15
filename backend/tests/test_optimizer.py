"""Automated tests for Milestone 5 Steps 5.1 & 5.2 (SciPy Constrained Optimizer & TreeSHAP XAI)."""

from datetime import date, timedelta
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import reset_db_state
from app.main import app

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _build_price_elastic_csv(n_days: int = 50) -> bytes:
    lines = ["date,product_id,store_id,units_sold,unit_price,discount"]
    start = date(2026, 1, 1)
    for i in range(n_days):
        dt = start + timedelta(days=i)
        price = 40.0 if i % 3 == 0 else (45.0 if i % 3 == 1 else 50.0)
        discount = 0.15 if i % 5 == 0 else 0.05
        eff_price = price * (1.0 - discount)
        weekend = 12.0 if dt.weekday() >= 5 else 0.0
        units = max(
            10.0,
            round(100.0 - 1.1 * (eff_price - 40.0) + weekend + 3.0 * math.sin(i), 2),
        )
        lines.append(f"{dt.isoformat()},SKU-OPT,ST-1,{units},{price},{discount}")
    return ("\n".join(lines) + "\n").encode("utf-8")


class TestDecisionOptimizerAndExplainability(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp_dir.name) / "test_optimizer.db"
        self.artifacts_dir = Path(self._tmp_dir.name) / "models"
        self.db_url = f"sqlite:///{db_file.as_posix()}"

        self.alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
        self.alembic_cfg.set_main_option(
            "script_location", str(BACKEND_ROOT / "alembic")
        )
        self.alembic_cfg.set_main_option("sqlalchemy.url", self.db_url)
        command.upgrade(self.alembic_cfg, "head")

        self._env_patch = patch.dict(
            os.environ,
            {
                "DATABASE_URL": self.db_url,
                "DIRECT_DATABASE_URL": self.db_url,
                "MODEL_ARTIFACTS_DIR": str(self.artifacts_dir),
            },
        )
        self._env_patch.start()
        get_settings.cache_clear()
        reset_db_state()
        self.client = TestClient(app)

    def tearDown(self) -> None:
        reset_db_state()
        get_settings.cache_clear()
        self._env_patch.stop()
        self._tmp_dir.cleanup()

    def _seed_trained_model(self) -> str:
        up = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("elastic_opt.csv", _build_price_elastic_csv(50), "text/csv")},
        )
        self.assertEqual(up.status_code, 201)
        dataset_id = up.json()["dataset"]["id"]

        train = self.client.post(
            "/api/v1/forecast/train",
            json={"dataset_id": dataset_id, "horizon_days": 14},
        )
        self.assertEqual(train.status_code, 201)
        return train.json()["id"]

    def test_end_to_end_profit_and_revenue_optimization_with_treeshap(self) -> None:
        model_run_id = self._seed_trained_model()

        # 1. Maximize revenue (no unit_cost required)
        rev_resp = self.client.post(
            "/api/v1/optimizer/run",
            json={
                "model_run_id": model_run_id,
                "name": "Q1 Revenue Max",
                "objective": "maximize_revenue",
                "horizon_days": 14,
                "min_price_change_pct": -15.0,
                "max_price_change_pct": 20.0,
                "min_discount_pct": 0.0,
                "max_discount_pct": 20.0,
                "min_volume_ratio": 0.75,
            },
        )
        self.assertEqual(rev_resp.status_code, 201)
        rev_body = rev_resp.json()
        self.assertEqual(rev_body["provenance"], "constrained_optimization")
        self.assertTrue(rev_body["constraints_satisfied"])
        self.assertIsNotNone(rev_body["optimal_revenue"])
        self.assertGreaterEqual(
            rev_body["optimal_revenue"], rev_body["baseline_revenue"] - 1e-2
        )
        self.assertIsNone(rev_body["optimal_profit"])

        rev_res = rev_body["result"]
        self.assertEqual(len(rev_res["sensitivity_frontier"]), 15)
        self.assertEqual(
            rev_res["baseline_explanation"]["method"], "xgboost_exact_treeshap"
        )
        self.assertLess(rev_res["baseline_explanation"]["additivity_error"], 0.05)
        self.assertIsNotNone(rev_res["optimal_explanation"])
        self.assertLess(rev_res["optimal_explanation"]["additivity_error"], 0.05)
        self.assertGreater(len(rev_res["optimal_explanation"]["attributions"]), 0)

        # 2. Maximize profit with unit_cost + margin & volume guardrails
        prof_resp = self.client.post(
            "/api/v1/optimizer/run",
            json={
                "model_run_id": model_run_id,
                "name": "Margin-Protected Profit Max",
                "objective": "maximize_profit",
                "horizon_days": 14,
                "min_price_change_pct": -15.0,
                "max_price_change_pct": 25.0,
                "min_discount_pct": 0.0,
                "max_discount_pct": 20.0,
                "unit_cost": 20.0,
                "min_margin_pct": 35.0,
                "min_volume_ratio": 0.75,
            },
        )
        self.assertEqual(prof_resp.status_code, 201)
        prof_body = prof_resp.json()
        opt_id = prof_body["id"]

        self.assertTrue(prof_body["constraints_satisfied"])
        self.assertIsNotNone(prof_body["optimal_profit"])
        self.assertGreaterEqual(
            prof_body["optimal_profit"], prof_body["baseline_profit"] - 1e-2
        )
        self.assertGreaterEqual(
            prof_body["optimal_units"], 0.75 * prof_body["baseline_units"] - 1e-2
        )
        self.assertGreaterEqual(prof_body["result"]["optimal_margin_pct"], 35.0 - 1e-2)

        # 3. Standalone TreeSHAP explain endpoint
        explain_resp = self.client.get(
            f"/api/v1/optimizer/explain/{model_run_id}", params={"horizon_days": 14}
        )
        self.assertEqual(explain_resp.status_code, 200)
        ex_body = explain_resp.json()
        self.assertEqual(ex_body["provenance"], "ml_explainability")
        self.assertEqual(ex_body["explanation"]["method"], "xgboost_exact_treeshap")
        self.assertLess(ex_body["explanation"]["additivity_error"], 0.05)

        # 4. List, Get, Delete lifecycle
        list_resp = self.client.get(
            "/api/v1/optimizer", params={"model_run_id": model_run_id}
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()["total"], 2)

        get_resp = self.client.get(f"/api/v1/optimizer/{opt_id}")
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.json()["id"], opt_id)

        del_resp = self.client.delete(f"/api/v1/optimizer/{opt_id}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.json()["deleted"])

        missing_resp = self.client.get(f"/api/v1/optimizer/{opt_id}")
        self.assertEqual(missing_resp.status_code, 404)

    def test_infeasible_constraints_and_validation_errors(self) -> None:
        model_run_id = self._seed_trained_model()

        # Missing unit_cost for maximize_profit -> 422
        no_cost = self.client.post(
            "/api/v1/optimizer/run",
            json={
                "model_run_id": model_run_id,
                "objective": "maximize_profit",
            },
        )
        self.assertEqual(no_cost.status_code, 422)

        # Impossible margin floor -> constraints_satisfied=False, no fabricated optimum
        infeasible = self.client.post(
            "/api/v1/optimizer/run",
            json={
                "model_run_id": model_run_id,
                "objective": "maximize_profit",
                "min_price_change_pct": -10.0,
                "max_price_change_pct": 10.0,
                "min_discount_pct": 5.0,
                "max_discount_pct": 20.0,
                "unit_cost": 40.0,
                "min_margin_pct": 90.0,
                "min_volume_ratio": 0.5,
            },
        )
        self.assertEqual(infeasible.status_code, 201)
        inf_body = infeasible.json()
        self.assertFalse(inf_body["constraints_satisfied"])
        self.assertIsNone(inf_body["optimal_price_change_pct"])
        self.assertIsNone(inf_body["optimal_revenue"])
        self.assertGreater(len(inf_body["result"]["warnings"]), 0)

        # Nonexistent model_run_id -> 404
        not_found = self.client.post(
            "/api/v1/optimizer/run",
            json={"model_run_id": str(uuid.uuid4()), "objective": "maximize_revenue"},
        )
        self.assertEqual(not_found.status_code, 404)


if __name__ == "__main__":
    unittest.main()
