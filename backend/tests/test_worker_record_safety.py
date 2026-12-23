import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class WorkerRecordSafetyTest(unittest.TestCase):
    def test_unavailable_ml_does_not_invent_risk_or_overwrite_existing_assessment(self):
        backend = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as td:
            env = {**os.environ, "PYTHONPATH": str(backend.parent),
                   "DATABASE_URL": f"sqlite+aiosqlite:///{td}/worker.sqlite",
                   "SECRET_KEY": "unit-test-only-key-for-isolated-worker-data",
                   "DEBUG": "false", "ML_MODELS_ENABLED": "false",
                   "RULES_ENGINE_ENABLED": "true",
                   "REVIEW_AMOUNT_CURRENCY": "USD", "REVIEW_AMOUNT_THRESHOLD": "500"}
            code = """
import asyncio
from sqlalchemy import select
from app.core.database import init_db, close_db, async_session_maker
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate
from app.services.transaction_service import TransactionService
from app.workers.fraud_tasks import process_transaction_fraud_check
from app.workers.ml_tasks import batch_predict_fraud
from app.workers.analytics_tasks import generate_daily_fraud_report

async def seed():
    await init_db()
    async with async_session_maker() as s:
        svc = TransactionService(s)
        for ref, currency in [('foreign', 'EUR'), ('rule', 'USD')]:
            await svc.create_transaction(TransactionCreate(
                transaction_id=ref, transaction_type='deposit', amount='600.00', currency=currency))
        await s.commit()
    await close_db()

async def check():
    async with async_session_maker() as s:
        foreign, rule = (await s.scalars(select(Transaction).order_by(Transaction.id))).all()
        if foreign.fraud_checked or not rule.fraud_checked or not rule.is_suspicious:
            raise AssertionError('The worker altered the recorded risk states')
    await close_db()

asyncio.run(seed())
if process_transaction_fraud_check('foreign')['status'] != 'not_assessed':
    raise AssertionError('Missing model was falsely treated as an evaluation')
if process_transaction_fraud_check('rule')['status'] != 'already_assessed':
    raise AssertionError('Rule result was not preserved')
batch = batch_predict_fraud(["foreign", "rule"])
if batch["status"] != "incomplete" or [r["status"] for r in batch["predictions"]] != ["not_assessed", "not_assessed"]:
    raise AssertionError("Batch runner falsely claimed unavailable predictions")
daily = generate_daily_fraud_report()
if daily["transactions"]["total"] != 0:
    raise AssertionError("Previous-day report incorrectly includes today's records")
asyncio.run(check())
"""
            result = subprocess.run([sys.executable, "-c", code], cwd=backend,
                                    env=env, capture_output=True, text=True, timeout=45)
            self.assertEqual(result.returncode, 0, result.stderr)
