"""Engineering tests only; these are not representative fraud accuracy evidence."""
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings
from app.core.database import Base
from app.models.transaction import Transaction
from app.ml.model_features import model_features
from scripts.train_models import MLModelTrainer
from scripts.evaluate_models import load_test_data


class FeatureContractTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.addAsyncCleanup(self.engine.dispose)
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.session = async_sessionmaker(self.engine, expire_on_commit=False)
        self.now = datetime.now().replace(microsecond=0)
        def entry(ref, label, days, metadata=None):
            return Transaction(transaction_id=ref, is_fraud=label, transaction_type="deposit",
                               amount=Decimal("12.50"), currency="USD",
                               transaction_timestamp=self.now-timedelta(days=days), metadata_json=metadata)
        async with self.session() as session:
            session.add_all([entry("fixture-old-legit", False, 4), entry("fixture-old-fraud", True, 3),
                             entry("fixture-unknown", None, 1), entry("synthetic-prefixed", True, 1),
                             entry("fixture-marked", False, 1, {"synthetic": True}),
                             entry("fixture-new-legit", False, 1), entry("fixture-new-fraud", True, 1)])
            await session.commit()

    async def test_feature_schema_and_confirmed_labels(self):
        with TemporaryDirectory() as directory, patch.object(settings, "ML_MIN_TRAINING_SAMPLES", 4):
            async with self.session() as session:
                trainer = MLModelTrainer(directory)
                rows = await trainer.load_training_data(session)
                self.assertEqual(list(rows["is_fraudulent"]), [False, True, False, True])
                self.assertEqual(list(rows.columns)[:-2], list(model_features(Transaction(
                    amount=Decimal("12.50"), transaction_timestamp=self.now,
                    transaction_type="deposit")).keys()))
                features, labels = await load_test_data(session, 10, self.now-timedelta(days=2))
                self.assertEqual(labels.tolist(), [False, True])
                self.assertEqual(features.columns.tolist(), list(rows.columns)[:-2])

    async def test_missing_real_labels_or_independent_records_fails(self):
        with TemporaryDirectory() as directory, patch.object(settings, "ML_MIN_TRAINING_SAMPLES", 100):
            async with self.session() as session:
                with self.assertRaisesRegex(ValueError, "Insufficient training data"):
                    await MLModelTrainer(directory).load_training_data(session)
                with self.assertRaisesRegex(ValueError, "No labeled evaluation"):
                    await load_test_data(session, 30, self.now)

    async def test_actual_model_input_matches_shared_contract(self):
        from sklearn.preprocessing import StandardScaler
        from sklearn.ensemble import RandomForestClassifier
        import pandas as pd
        with TemporaryDirectory() as directory:
            async with self.session() as session:
                with patch.object(settings, "ML_MIN_TRAINING_SAMPLES", 4):
                    frame = await MLModelTrainer(directory).load_training_data(session)
                X = frame.drop(columns=["is_fraudulent", "transaction_timestamp"])
                y = frame["is_fraudulent"]
                scaler = StandardScaler().fit(X)
                clf = RandomForestClassifier(n_estimators=3, random_state=42).fit(scaler.transform(X), y)
                from app.ml.inference import MLInferenceService
                with patch.object(settings, "ML_MODEL_PATH", directory):
                    model = MLInferenceService()
                model.fraud_classifier = clf
                model.feature_scaler = scaler
                model.feature_names = X.columns.tolist()
                example = model_features(Transaction(
                    amount=Decimal("12.50"), transaction_timestamp=self.now,
                    transaction_type="deposit"))
                prediction = model.predict_fraud(example)
                self.assertIsNotNone(prediction)
                self.assertLessEqual(0, prediction["fraud_probability"])
                self.assertLessEqual(prediction["fraud_probability"], 1)
                self.assertEqual(list(Path(directory).iterdir()), [])  # Never publish test artifacts


class SyntheticFixtureGenerationTest(IsolatedAsyncioTestCase):
    async def test_generator_exact_count_and_no_dangling_references(self):
        import os
        import sqlite3
        import subprocess
        import sys
        backend = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            db = Path(directory) / "isolated.sqlite"
            env = {**os.environ, "DATABASE_URL": f"sqlite+aiosqlite:///{db}",
                   "SECRET_KEY":"isolated-test-only-qa-key-no-production-secrets",
                   "DEBUG":"false", "ENVIRONMENT":"testing", "ML_MIN_TRAINING_SAMPLES":"1"}
            def run(args):
                return subprocess.run([sys.executable, *args], cwd=backend,
                                      env=env, capture_output=True, text=True, timeout=40)
            r = run(["-m","alembic","upgrade","head"])
            self.assertEqual(r.returncode, 0, r.stderr)
            command = ["scripts/generate_synthetic_data.py", "--customers", "4",
                       "--transactions", "31", "--fraud-rate", "0.2"]
            self.assertNotEqual(run(command).returncode, 0)
            r = run([*command, "--confirm-synthetic"])
            self.assertEqual(r.returncode, 0, r.stderr)
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM customers").fetchone(), (4,))
                self.assertEqual(conn.execute(
                    "SELECT count(*) FROM transactions WHERE transaction_id LIKE 'synthetic-%'").fetchone(), (31,))
                self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            training = run(["scripts/train_models.py", "--lookback-days", "100"])
            self.assertNotEqual(training.returncode, 0)
            self.assertIn("Insufficient training data. Found 0", training.stderr)
