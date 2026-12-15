"""Tests for Step 2.1 (Neon DB foundation) and Step 2.2 (ORM models & Alembic)."""

from datetime import date
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select

from app.core.config import Settings, get_settings, normalize_database_url
from app.db.base import Base
from app.db.session import (
    build_engine_kwargs,
    check_database_connection,
    get_session_factory,
    reset_db_state,
)
from app.main import app
from app.models import DataQualityReport, Dataset, DatasetColumn, SalesRecord

BACKEND_ROOT = Path(__file__).resolve().parents[1]


class TestDatabaseFoundationAndModels(unittest.TestCase):
    def tearDown(self) -> None:
        reset_db_state()
        get_settings.cache_clear()

    def test_database_url_normalization_and_ssl_enforcement(self) -> None:
        self.assertEqual(
            normalize_database_url("postgres://user:pass@host/db"),
            "postgresql+psycopg2://user:pass@host/db",
        )
        self.assertEqual(
            normalize_database_url("postgresql://user:pass@host/db"),
            "postgresql+psycopg2://user:pass@host/db",
        )
        settings = Settings(
            database_url="postgresql://user:pass@ep-pooler.neon.tech/db",
            direct_database_url="postgresql://user:pass@ep-direct.neon.tech/db",
            db_ssl_mode="require",
            db_pool_size=5,
            db_max_overflow=10,
            db_pool_recycle_seconds=300,
        )
        kwargs = build_engine_kwargs(settings, settings.normalized_database_url)
        self.assertTrue(kwargs["pool_pre_ping"])
        self.assertEqual(kwargs["pool_size"], 5)
        self.assertEqual(kwargs["max_overflow"], 10)
        self.assertEqual(kwargs["pool_recycle"], 300)
        self.assertEqual(kwargs["connect_args"].get("sslmode"), "require")
        self.assertEqual(
            settings.migration_database_url,
            "postgresql+psycopg2://user:pass@ep-direct.neon.tech/db",
        )

    def test_app_health_without_database_credentials_does_not_crash(self) -> None:
        with patch.dict(os.environ, {"DATABASE_URL": "", "DIRECT_DATABASE_URL": ""}):
            get_settings.cache_clear()
            reset_db_state()
            client = TestClient(app)
            response = client.get("/api/v1/health")
            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload["status"], "ok")
            self.assertFalse(payload["database_connected"])

    def test_orm_models_registered_on_metadata(self) -> None:
        tables = set(Base.metadata.tables.keys())
        self.assertTrue(
            {"datasets", "dataset_columns", "data_quality_reports", "sales_records"}.issubset(
                tables
            )
        )

    def test_alembic_migration_and_orm_crud_with_cascade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_file = Path(tmp_dir) / "test_whatif.db"
            sqlite_url = f"sqlite:///{db_file.as_posix()}"

            alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
            alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
            alembic_cfg.set_main_option("sqlalchemy.url", sqlite_url)

            # 1. Run Alembic upgrade head
            command.upgrade(alembic_cfg, "head")

            # 2. Verify live SELECT 1 & /api/v1/health with active DB
            with patch.dict(
                os.environ,
                {"DATABASE_URL": sqlite_url, "DIRECT_DATABASE_URL": sqlite_url},
            ):
                get_settings.cache_clear()
                reset_db_state()
                self.assertTrue(check_database_connection())

                client = TestClient(app)
                health = client.get("/api/v1/health")
                self.assertEqual(health.status_code, 200)
                self.assertTrue(health.json()["database_connected"])

                # 3. Verify ORM persistence, raw_row_json preservation, and cascade delete
                session_factory = get_session_factory()
                self.assertIsNotNone(session_factory)
                assert session_factory is not None

                with session_factory() as session:
                    ds = Dataset(
                        name="Q4 Retail Sample",
                        original_filename="q4_sales.csv",
                        file_format="csv",
                        file_size_bytes=1024,
                        status="ready",
                        row_count=1,
                        column_count=3,
                    )
                    ds.columns.append(
                        DatasetColumn(
                            column_name="unit_price",
                            column_index=0,
                            inferred_type="numeric",
                            semantic_role="price",
                            missing_count=0,
                            missing_pct=0.0,
                            unique_count=1,
                            stats_json={"min": 19.99, "max": 19.99},
                        )
                    )
                    ds.quality_report = DataQualityReport(
                        total_rows=1,
                        total_columns=3,
                        total_missing_cells=0,
                        missing_pct=0.0,
                        duplicate_rows=0,
                        unique_products=1,
                        unique_stores=1,
                        date_min=date(2026, 10, 1),
                        date_max=date(2026, 10, 1),
                        quality_score=100.0,
                        score_breakdown_json={"completeness": 1.0},
                        warnings_json=[],
                    )
                    ds.sales_records.append(
                        SalesRecord(
                            row_number=1,
                            transaction_date=date(2026, 10, 1),
                            product_id="SKU-001",
                            store_id="ST-01",
                            units_sold=5.0,
                            unit_price=19.99,
                            raw_row_json={"sku": "SKU-001", "price": "19.99", "extra": "raw"},
                        )
                    )
                    session.add(ds)
                    session.commit()
                    dataset_id = ds.id

                with session_factory() as session:
                    loaded = session.get(Dataset, dataset_id)
                    self.assertIsNotNone(loaded)
                    assert loaded is not None
                    self.assertEqual(len(loaded.columns), 1)
                    self.assertEqual(loaded.quality_report.quality_score, 100.0)
                    self.assertEqual(loaded.sales_records[0].raw_row_json["extra"], "raw")

                    session.delete(loaded)
                    session.commit()

                with session_factory() as session:
                    self.assertEqual(
                        len(session.scalars(select(DatasetColumn)).all()), 0
                    )
                    self.assertEqual(
                        len(session.scalars(select(DataQualityReport)).all()), 0
                    )
                    self.assertEqual(
                        len(session.scalars(select(SalesRecord)).all()), 0
                    )

                reset_db_state()

            # 4. Verify Alembic downgrade base cleanly removes all tables
            command.downgrade(alembic_cfg, "base")
            from sqlalchemy import create_engine

            check_engine = create_engine(sqlite_url)
            remaining = set(inspect(check_engine).get_table_names()) - {"alembic_version"}
            check_engine.dispose()
            self.assertEqual(remaining, set())


if __name__ == "__main__":
    unittest.main()
