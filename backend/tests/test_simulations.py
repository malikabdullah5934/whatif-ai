"""Automated tests for Milestone 4 Steps 4.1 & 4.2 (Monte Carlo simulation & APIs)."""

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
        units = max(10.0, round(100.0 - 1.1 * (eff_price - 40.0) + weekend + 3.0 * math.sin(i), 2))
        lines.append(f"{dt.isoformat()},SKU-ELASTIC,ST-1,{units},{price},{discount}")
    return ("\n".join(lines) + "\n").encode("utf-8")


class TestMonteCarloSimulations(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp_dir.name) / "test_simulations.db"
        self.artifacts_dir = Path(self._tmp_dir.name) / "models"
        self.db_url = f"sqlite:///{db_file.as_posix()}"

        self.alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
        self.alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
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

    def test_end_to_end_monte_carlo_simulation_and_lifecycle(self) -> None:
        # 1. Upload dataset + train XGBoost model
        up = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("elastic.csv", _build_price_elastic_csv(50), "text/csv")},
        )
        self.assertEqual(up.status_code, 201)
        dataset_id = up.json()["dataset"]["id"]

        train = self.client.post(
            "/api/v1/forecast/train",
            json={"dataset_id": dataset_id, "horizon_days": 14},
        )
        self.assertEqual(train.status_code, 201)
        model_run_id = train.json()["id"]

        # 2. Run Monte Carlo without unit_cost -> profit must be None
        sim_no_cost = self.client.post(
            "/api/v1/simulations/run",
            json={
                "model_run_id": model_run_id,
                "name": "Price +10% Promo Test",
                "price_change_pct": 10.0,
                "target_discount_pct": 12.0,
                "n_simulations": 1000,
                "revenue_target": 40000.0,
            },
        )
        self.assertEqual(sim_no_cost.status_code, 201)
        body = sim_no_cost.json()
        sim_id = body["id"]

        self.assertEqual(body["provenance"], "monte_carlo_simulation")
        self.assertEqual(body["n_simulations"], 1000)
        self.assertLessEqual(body["p10_units"], body["p50_units"])
        self.assertLessEqual(body["p50_units"], body["p90_units"])
        self.assertLessEqual(body["var_95_revenue"], body["p10_revenue"])
        self.assertLessEqual(body["p10_revenue"], body["p50_revenue"])
        self.assertLessEqual(body["p50_revenue"], body["p90_revenue"])
        self.assertIsNone(body["p50_profit"])  # No unit_cost supplied -> None
        self.assertIsNotNone(body["prob_shortfall"])
        self.assertEqual(len(body["result"]["fan_series"]), 14)
        self.assertGreater(len(body["result"]["revenue_histogram"]), 0)

        # 3. Run Monte Carlo with unit_cost -> profit computed accurately
        sim_with_cost = self.client.post(
            "/api/v1/simulations/run",
            json={
                "model_run_id": model_run_id,
                "price_change_pct": -5.0,
                "target_discount_pct": 10.0,
                "unit_cost": 22.0,
                "n_simulations": 500,
            },
        )
        self.assertEqual(sim_with_cost.status_code, 201)
        cost_body = sim_with_cost.json()
        self.assertIsNotNone(cost_body["p50_profit"])
        self.assertLessEqual(cost_body["p10_profit"], cost_body["p50_profit"])
        self.assertLessEqual(cost_body["p50_profit"], cost_body["p90_profit"])

        # 4. List & detail
        list_resp = self.client.get(f"/api/v1/simulations?model_run_id={model_run_id}")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()["total"], 2)

        detail_resp = self.client.get(f"/api/v1/simulations/{sim_id}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.json()["id"], sim_id)

        # 5. Delete one simulation, then cascade delete remaining via ModelRun delete
        del_resp = self.client.delete(f"/api/v1/simulations/{sim_id}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(self.client.get(f"/api/v1/simulations/{sim_id}").status_code, 404)

        self.client.delete(f"/api/v1/forecast/runs/{model_run_id}")
        after_cascade = self.client.get(f"/api/v1/simulations?model_run_id={model_run_id}")
        self.assertEqual(after_cascade.json()["total"], 0)

    def test_missing_model_run_returns_404(self) -> None:
        resp = self.client.post(
            "/api/v1/simulations/run",
            json={"model_run_id": str(uuid.uuid4())},
        )
        self.assertEqual(resp.status_code, 404)


if __name__ == "__main__":
    unittest.main()
