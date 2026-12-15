"""Unit tests for Milestone 3 Steps 3.1 & 3.2 (forecast schema, migrations, features, XGBoost)."""

from datetime import date, timedelta
import math
from pathlib import Path
import tempfile
import unittest
import uuid

from alembic import command
from alembic.config import Config
import joblib
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.orm import sessionmaker

from app.ml.demand_forecaster import PROVENANCE_ML_FORECAST, train_and_forecast
from app.ml.feature_engineering import FEATURE_COLUMNS, prepare_demand_features
from app.models import Dataset, ForecastPoint, ModelRun

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _generate_synthetic_retail_records(n_days: int = 45) -> list[dict]:
    """Generate deterministic daily retail rows with weekly seasonality and price sensitivity."""
    start = date(2026, 1, 1)
    records = []
    for i in range(n_days):
        dt = start + timedelta(days=i)
        is_weekend = 1.0 if dt.weekday() >= 5 else 0.0
        discount = 0.15 if i % 7 == 5 else 0.05
        price = 50.0 if i % 10 != 0 else 55.0
        eff_price = price * (1.0 - discount)
        # Demand responds to weekend lift, trend, and effective price
        units = max(
            5.0,
            round(
                80.0
                + 18.0 * is_weekend
                + 0.3 * i
                - 0.6 * (eff_price - 45.0)
                + 4.0 * math.sin(i / 3.0),
                2,
            ),
        )
        records.append(
            {
                "transaction_date": dt,
                "product_id": "SKU-100",
                "store_id": "ST-01",
                "units_sold": units,
                "unit_price": price,
                "discount": discount,
                "revenue": round(units * eff_price, 2),
            }
        )
    return records


class TestMLForecastingAndSchema(unittest.TestCase):
    def test_feature_engineering_causality_and_excluded_rows(self) -> None:
        records = _generate_synthetic_retail_records(25)
        # Inject invalid rows (missing date and negative units)
        records.append({"transaction_date": None, "units_sold": 10.0, "unit_price": 50.0})
        records.append({"transaction_date": date(2026, 2, 1), "units_sold": -5.0, "unit_price": 50.0})

        prepared = prepare_demand_features(records)
        self.assertEqual(prepared.excluded_rows, 2)
        self.assertEqual(prepared.cadence_days, 1)
        self.assertEqual(list(prepared.features.columns), FEATURE_COLUMNS)
        # Row 0 of features corresponds to day 1, so its lag_1 must equal day 0's units_sold
        self.assertAlmostEqual(
            prepared.features["lag_1"].iloc[0],
            prepared.aggregated["units_sold"].iloc[0],
            places=4,
        )

    def test_insufficient_history_raises_clear_error(self) -> None:
        short_records = _generate_synthetic_retail_records(8)
        with self.assertRaises(ValueError) as ctx:
            train_and_forecast(short_records, horizon_days=14)
        self.assertIn("Insufficient historical time periods", str(ctx.exception))

    def test_xgboost_training_metrics_forecast_and_artifact_serialization(self) -> None:
        records = _generate_synthetic_retail_records(60)
        with tempfile.TemporaryDirectory() as tmp_dir:
            artifacts_dir = Path(tmp_dir) / "models"
            run_id = uuid.uuid4()
            result = train_and_forecast(
                records=records,
                horizon_days=14,
                artifacts_dir=artifacts_dir,
                run_id=run_id,
            )

            self.assertEqual(result.model_type, "xgboost_regressor")
            self.assertEqual(result.baseline_model_type, "ridge_regression")
            self.assertEqual(result.provenance, PROVENANCE_ML_FORECAST)
            self.assertGreater(result.training_rows, 0)
            self.assertGreaterEqual(result.validation_rows, 3)
            self.assertGreaterEqual(result.mae, 0.0)
            self.assertGreaterEqual(result.rmse, result.mae)
            self.assertEqual(len(result.residuals), result.validation_rows)
            self.assertEqual(len(result.feature_importance), len(FEATURE_COLUMNS))

            future_pts = [p for p in result.points if p.segment == "future"]
            self.assertEqual(len(future_pts), 14)
            for pt in future_pts:
                self.assertIsNone(pt.actual_units)
                self.assertGreaterEqual(pt.predicted_units, 0.0)
                self.assertIsNotNone(pt.predicted_revenue)
                self.assertEqual(pt.provenance, PROVENANCE_ML_FORECAST)

            # Verify joblib model artifact exists and reloads cleanly
            artifact_path = Path(result.artifact_path)
            self.assertTrue(artifact_path.exists())
            bundle = joblib.load(artifact_path)
            self.assertEqual(bundle["feature_columns"], FEATURE_COLUMNS)
            self.assertIn("model", bundle)

    def test_alembic_migration_0002_and_cascade_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_file = Path(tmp_dir) / "test_m3.db"
            sqlite_url = f"sqlite:///{db_file.as_posix()}"

            alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
            alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
            alembic_cfg.set_main_option("sqlalchemy.url", sqlite_url)

            command.upgrade(alembic_cfg, "head")

            engine = create_engine(sqlite_url)

            @event.listens_for(engine, "connect")
            def _fk_on(dbapi_conn, _rec):
                cur = dbapi_conn.cursor()
                cur.execute("PRAGMA foreign_keys=ON")
                cur.close()

            tables = set(inspect(engine).get_table_names())
            self.assertTrue({"model_runs", "forecast_points"}.issubset(tables))

            SessionLocal = sessionmaker(bind=engine)
            with SessionLocal() as session:
                ds = Dataset(
                    name="Forecast Test DS",
                    original_filename="f.csv",
                    file_format="csv",
                    file_size_bytes=512,
                    status="ready",
                    row_count=1,
                    column_count=2,
                )
                session.add(ds)
                session.flush()

                run = ModelRun(
                    dataset_id=ds.id,
                    horizon_days=7,
                    training_rows=30,
                    validation_rows=8,
                    mae=3.2,
                    rmse=4.1,
                    r2_score=0.82,
                    baseline_mae=4.5,
                    baseline_rmse=5.3,
                    residual_std=3.9,
                )
                run.points.append(
                    ForecastPoint(
                        forecast_date=date(2026, 3, 1),
                        segment="future",
                        predicted_units=92.5,
                        predicted_revenue=4162.5,
                    )
                )
                session.add(run)
                session.commit()

                # Deleting parent dataset cascades to model_runs and forecast_points
                session.delete(ds)
                session.commit()

                self.assertEqual(len(session.scalars(select(ModelRun)).all()), 0)
                self.assertEqual(len(session.scalars(select(ForecastPoint)).all()), 0)

            engine.dispose()

            # Verify clean downgrade back to 20261215_0001
            command.downgrade(alembic_cfg, "20261215_0001")
            check_engine = create_engine(sqlite_url)
            after_tables = set(inspect(check_engine).get_table_names())
            check_engine.dispose()
            self.assertNotIn("model_runs", after_tables)
            self.assertNotIn("forecast_points", after_tables)
            self.assertIn("datasets", after_tables)


if __name__ == "__main__":
    unittest.main()
