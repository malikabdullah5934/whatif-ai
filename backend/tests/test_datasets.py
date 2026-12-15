"""Automated tests for Milestone 2 Steps 2.3 & 2.4 (ingestion, profiling, and dataset APIs)."""

import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import openpyxl
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import get_session_factory, reset_db_state
from app.main import app
from app.models.dataset import DataQualityReport, DatasetColumn, SalesRecord

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class TestDatasetIngestionAndAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp_dir.name) / "test_datasets.db"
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
                "MAX_UPLOAD_SIZE_MB": "1",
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

    def test_valid_csv_upload_profile_preview_list_and_delete(self) -> None:
        csv_content = (
            "date,product_id,store_id,units_sold,unit_price,discount\n"
            "2026-01-01,SKU-1,ST-A,10,25.00,0.05\n"
            "2026-01-02,SKU-2,ST-A,15,40.00,0.10\n"
            "2026-01-03,SKU-1,ST-B,8,25.00,0.00\n"
        ).encode("utf-8")

        upload_resp = self.client.post(
            "/api/v1/datasets/upload",
            data={"name": "January Retail"},
            files={"file": ("jan_sales.csv", csv_content, "text/csv")},
        )
        self.assertEqual(upload_resp.status_code, 201)
        body = upload_resp.json()
        dataset_id = body["dataset"]["id"]

        self.assertEqual(body["dataset"]["name"], "January Retail")
        self.assertEqual(body["dataset"]["status"], "ready")
        self.assertEqual(body["profile"]["total_rows"], 3)
        self.assertEqual(body["profile"]["total_columns"], 6)
        self.assertEqual(body["profile"]["total_missing_cells"], 0)
        self.assertEqual(body["profile"]["duplicate_rows"], 0)
        self.assertEqual(body["profile"]["unique_products"], 2)
        self.assertEqual(body["profile"]["unique_stores"], 2)
        self.assertEqual(body["profile"]["date_range"]["min"], "2026-01-01")
        self.assertEqual(body["profile"]["date_range"]["max"], "2026-01-03")
        self.assertEqual(body["profile"]["quality_score"], 100.0)

        # GET /datasets
        list_resp = self.client.get("/api/v1/datasets")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(list_resp.json()["total"], 1)
        self.assertEqual(list_resp.json()["items"][0]["id"], dataset_id)

        # GET /datasets/{id}
        detail_resp = self.client.get(f"/api/v1/datasets/{dataset_id}")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(len(detail_resp.json()["columns"]), 6)

        # GET /datasets/{id}/preview with pagination
        preview_resp = self.client.get(
            f"/api/v1/datasets/{dataset_id}/preview?limit=2&offset=1"
        )
        self.assertEqual(preview_resp.status_code, 200)
        preview = preview_resp.json()
        self.assertEqual(preview["total_rows"], 3)
        self.assertEqual(len(preview["rows"]), 2)
        self.assertEqual(preview["rows"][0]["row_number"], 2)
        self.assertEqual(preview["rows"][0]["data"]["product_id"], "SKU-2")

        # GET /datasets/{id}/profile
        profile_resp = self.client.get(f"/api/v1/datasets/{dataset_id}/profile")
        self.assertEqual(profile_resp.status_code, 200)
        self.assertEqual(profile_resp.json()["quality_score"], 100.0)

        # DELETE /datasets/{id} + verify cascade
        del_resp = self.client.delete(f"/api/v1/datasets/{dataset_id}")
        self.assertEqual(del_resp.status_code, 200)
        self.assertTrue(del_resp.json()["deleted"])

        self.assertEqual(
            self.client.get(f"/api/v1/datasets/{dataset_id}").status_code, 404
        )
        factory = get_session_factory()
        assert factory is not None
        with factory() as session:
            self.assertEqual(len(session.scalars(select(SalesRecord)).all()), 0)
            self.assertEqual(len(session.scalars(select(DatasetColumn)).all()), 0)
            self.assertEqual(len(session.scalars(select(DataQualityReport)).all()), 0)

    def test_duplicate_missing_and_invalid_values_preserved_and_flagged(self) -> None:
        csv_content = (
            "order_date,sku,store,units_sold,unit_price\n"
            "2026-02-01,SKU-1,ST-1,10,20.0\n"
            "2026-02-01,SKU-1,ST-1,10,20.0\n"
            "not-a-date,SKU-2,,bad_num,35.5\n"
            "2026-02-05,SKU-3,ST-2,5,N/A\n"
        ).encode("utf-8")

        resp = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("dirty_sales.csv", csv_content, "text/csv")},
        )
        self.assertEqual(resp.status_code, 201)
        profile = resp.json()["profile"]
        dataset_id = resp.json()["dataset"]["id"]

        # Non-destructive: all 4 rows preserved
        self.assertEqual(profile["total_rows"], 4)
        self.assertEqual(profile["duplicate_rows"], 1)
        self.assertEqual(profile["total_missing_cells"], 2)  # empty store + N/A unit_price
        self.assertEqual(profile["invalid_numeric_cells"], 1)  # "bad_num"
        self.assertEqual(profile["invalid_date_cells"], 1)  # "not-a-date"
        self.assertLess(profile["quality_score"], 100.0)
        self.assertIn("components", profile["score_breakdown"])

        # Preview preserves raw invalid strings and explicit nulls
        preview = self.client.get(f"/api/v1/datasets/{dataset_id}/preview").json()
        self.assertEqual(len(preview["rows"]), 4)
        self.assertTrue(preview["rows"][1]["is_duplicate"])
        self.assertTrue(preview["rows"][2]["has_validation_issue"])
        self.assertEqual(preview["rows"][2]["data"]["units_sold"], "bad_num")
        self.assertIsNone(preview["rows"][2]["data"]["store"])
        self.assertIsNone(preview["rows"][3]["data"]["unit_price"])

    def test_valid_xlsx_upload(self) -> None:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["date", "product_id", "unit_price", "quantity"])
        ws.append(["2026-03-01", "P-100", 12.5, 4])
        ws.append(["2026-03-02", "P-200", 18.0, 7])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        resp = self.client.post(
            "/api/v1/datasets/upload",
            files={
                "file": (
                    "march.xlsx",
                    buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )
        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(body["dataset"]["file_format"], "xlsx")
        self.assertEqual(body["profile"]["total_rows"], 2)
        self.assertEqual(body["profile"]["unique_products"], 2)
        self.assertIsNone(body["profile"]["unique_stores"])  # No store column -> None, not 0

    def test_invalid_extension_empty_and_oversized_uploads_rejected(self) -> None:
        # Unsupported file extension
        r_ext = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
        )
        self.assertEqual(r_ext.status_code, 400)

        # Fake .xlsx with wrong magic bytes
        r_fake_xlsx = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("spoof.xlsx", b"not a zip archive", "application/octet-stream")},
        )
        self.assertEqual(r_fake_xlsx.status_code, 400)

        # Empty file
        r_empty = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        self.assertEqual(r_empty.status_code, 400)

        # Oversized file (> 1 MB test limit)
        oversized = b"a,b\n" + (b"1,2\n" * 300_000)
        r_big = self.client.post(
            "/api/v1/datasets/upload",
            files={"file": ("huge.csv", oversized, "text/csv")},
        )
        self.assertEqual(r_big.status_code, 413)

        # Nonexistent dataset UUID -> 404
        r_404 = self.client.get(f"/api/v1/datasets/{uuid.uuid4()}")
        self.assertEqual(r_404.status_code, 404)


if __name__ == "__main__":
    unittest.main()
