"""End-to-end API tests for Milestone 3 Step 3.3 (/api/v1/forecast endpoints)."""

from datetime import date, timedelta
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
        weekend = 15 if dt.weekday() >= 5 else 0
        discount = 0.10 if i % 7 == 5 else 0.05
        price = 40.0
        units = round(60 + weekend + 0.25 * i + 3 * math.sin(i / 2.0), 2)
        lines.append(f"{dt.isoformat()},SKU-A,ST-1,{units},{price},{discount}")
    return ("\n".join(lines) + "\n").encode("utf-8")


class TestForecastAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp_dir.name) / "test_forecast_api.db"
        self.artifacts_dir = Path(self._tmp_dir.name) / "models"
        self.db_url = f"sqlite:///{db_file.as_posix()}"

        alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
        alembic_cfg.set_main_option("sqlalchemy.url", self.db_url)
        command.upgrade(alembic_cfg, "head")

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

    def test_train_list_get_and_delete_forecast_run(self) -> None:
        # 1. Upload 45-day dataset
        up = self.client.post(
            "/api/v1/datasets/upload",
            data={"name": "45-Day Retail"},
            files={"file": ("retail_45d.csv", _build_retail_csv(45), "text/csv")},
        )
        self.assertEqual(up.status_code, 201)
        dataset_id = up.json()["dataset"]["id"]

        # 2. Fetch distinct products
        prod_resp = self.client.get(f"/api/v1/forecast/datasets/{dataset_id}/products")
        self.assertEqual(prod_resp.status_code, 200)
        self.assertEqual(prod_resp.json()["products"], ["SKU-A"])

        # 3. Train XGBoost & generate 14-day forecast
        train_resp = self.client.post(
            "/api/v1/forecast/train",
            json={"dataset_id": dataset_id, "horizon_days": 14, "product_id": "SKU-A"},
        )
        self.assertEqual(train_resp.status_code, 201)
        run = train_resp.json()
        run_id = run["id"]

        self.assertEqual(run["model_type"], "xgboost_regressor")
        self.assertEqual(run["provenance"], "ml_forecast")
        self.assertEqual(run["horizon_days"], 14)
        self.assertGreater(len(run["feature_importance"]), 0)

        future_pts = [p for p in run["points"] if p["segment"] == "future"]
        self.assertEqual(len(future_pts), 14)

        # 4. List runs
        list_resp = self.client.get(f"/api/v1/forecast/runs?dataset_id={dataset_id}")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()["total"], 1)

        # 5. Get run detail
        detail_resp = self.client.get(f"/api/v1/forecast/runs/{run_id}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.json()["id"], run_id)

        # 6. Delete run & verify artifact cleanup
        expected_artifact = self.artifacts_dir / f"demand_model_{run_id}.joblib"
        self.assertTrue(expected_artifact.exists())

        del_resp = self.client.delete(f"/api/v1/forecast/runs/{run_id}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.json()["deleted"])
        self.assertFalse(expected_artifact.exists())
        self.assertEqual(
            self.client.get(f"/api/v1/forecast/runs/{run_id}").status_code, 404
        )

    def test_insufficient_history_returns_422(self) -> None:
        up = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("short.csv", _build_retail_csv(7), "text/csv")},
        )
        self.assertEqual(up.status_code, 201)
        dataset_id = up.json()["dataset"]["id"]

        resp = self.client.post(
            "/api/v1/forecast/train",
            json={"dataset_id": dataset_id, "horizon_days": 14},
        )
        self.assertEqual(resp.status_code, 422)
        self.assertIn("Insufficient historical time periods", resp.json()["detail"])


if __name__ == "__main__":
    unittest.main()
