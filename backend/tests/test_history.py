"""Automated tests for Milestone 6 Step 6.1 (Scenario History & Executive Export API)."""

import csv
from datetime import date, timedelta
import io
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import reset_db_state
from app.main import app

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _build_retail_csv(n_days: int = 45) -> bytes:
    lines = ["date,product_id,store_id,units_sold,unit_price,discount"]
    start = date(2026, 1, 1)
    for i in range(n_days):
        dt = start + timedelta(days=i)
        price = 40.0 if i % 2 == 0 else 48.0
        discount = 0.1 if i % 4 == 0 else 0.0
        units = max(10.0, round(95.0 - 0.9 * (price - 40.0) + 4.0 * math.sin(i), 2))
        lines.append(f"{dt.isoformat()},SKU-HIST,ST-1,{units},{price},{discount}")
    return ("\n".join(lines) + "\n").encode("utf-8")


class TestHistoryAndExportAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp_dir.name) / "test_history.db"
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

    def test_empty_history_summary_and_exports(self) -> None:
        summary = self.client.get("/api/v1/history/summary")
        self.assertEqual(summary.status_code, 200)
        body = summary.json()
        self.assertEqual(body["total_datasets"], 0)
        self.assertEqual(body["total_model_runs"], 0)
        self.assertEqual(body["total_simulations"], 0)
        self.assertEqual(body["total_optimizations"], 0)
        self.assertEqual(body["model_accuracy_trend"], [])

        csv_resp = self.client.get(
            "/api/v1/history/export",
            params={"scope": "simulations", "format": "csv"},
        )
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("text/csv", csv_resp.headers["content-type"])
        self.assertIn("whatif-ai-simulations-audit.csv", csv_resp.headers["content-disposition"])

    def test_populated_history_summary_and_csv_json_exports(self) -> None:
        # Seed dataset -> forecast -> simulation -> optimization
        up = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("hist.csv", _build_retail_csv(45), "text/csv")},
        )
        self.assertEqual(up.status_code, 201)
        dataset_id = up.json()["dataset"]["id"]

        tr = self.client.post(
            "/api/v1/forecast/train",
            json={"dataset_id": dataset_id, "horizon_days": 14},
        )
        self.assertEqual(tr.status_code, 201)
        model_run_id = tr.json()["id"]

        sim = self.client.post(
            "/api/v1/simulations/run",
            json={
                "model_run_id": model_run_id,
                "name": "Hist Sim 1",
                "price_change_pct": 5.0,
                "n_simulations": 500,
            },
        )
        self.assertEqual(sim.status_code, 201)

        opt = self.client.post(
            "/api/v1/optimizer/run",
            json={
                "model_run_id": model_run_id,
                "name": "Hist Opt 1",
                "objective": "maximize_revenue",
            },
        )
        self.assertEqual(opt.status_code, 201)

        # Verify summary
        summary = self.client.get("/api/v1/history/summary")
        self.assertEqual(summary.status_code, 200)
        s_body = summary.json()
        self.assertEqual(s_body["total_datasets"], 1)
        self.assertEqual(s_body["total_model_runs"], 1)
        self.assertEqual(s_body["total_simulations"], 1)
        self.assertEqual(s_body["total_optimizations"], 1)
        self.assertEqual(s_body["feasible_optimizations"], 1)
        self.assertEqual(len(s_body["model_accuracy_trend"]), 1)
        self.assertEqual(s_body["model_accuracy_trend"][0]["dataset_name"], "hist")

        # Verify CSV export for simulations
        sim_csv = self.client.get(
            "/api/v1/history/export",
            params={"scope": "simulations", "format": "csv"},
        )
        self.assertEqual(sim_csv.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(sim_csv.text)))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Hist Sim 1")
        self.assertEqual(rows[0]["provenance"], "monte_carlo_simulation")

        # Verify JSON export for optimizations
        opt_json = self.client.get(
            "/api/v1/history/export",
            params={"scope": "optimizations", "format": "json"},
        )
        self.assertEqual(opt_json.status_code, 200)
        parsed = json.loads(opt_json.text)
        self.assertEqual(parsed["scope"], "optimizations")
        self.assertEqual(parsed["count"], 1)
        self.assertEqual(parsed["records"][0]["name"], "Hist Opt 1")

        # Verify CSV export for models
        mod_csv = self.client.get(
            "/api/v1/history/export",
            params={"scope": "models", "format": "csv"},
        )
        self.assertEqual(mod_csv.status_code, 200)
        mod_rows = list(csv.DictReader(io.StringIO(mod_csv.text)))
        self.assertEqual(len(mod_rows), 1)
        self.assertEqual(mod_rows[0]["id"], model_run_id)


if __name__ == "__main__":
    unittest.main()
