"""Disposable acceptance fixture: real DB/Redis smoke or local SQLite dry run.

This script refuses all database targets except its explicitly named CI databases,
or the local synthetic SQLite test path. Never use against an existing database.
"""
import argparse
import asyncio
import os
import sys
from pathlib import Path

from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
url = make_url(os.environ["DATABASE_URL"])
if url.get_backend_name() == "postgresql":
    if (url.host not in {"127.0.0.1", "localhost"}
            or url.database not in {"finomaly", "finomaly_restore"}
            or os.environ.get("FINOMALY_TEST_POSTGRES") != "1"):
        raise SystemExit("Refusing non-disposable PostgreSQL target")
elif (url.get_backend_name() != "sqlite"
      or not url.database or not Path(url.database).name.startswith("finomaly-ci-")
      or os.environ.get("FINOMALY_TEST_POSTGRES") != "0"):
    raise SystemExit("Refusing non-disposable database target")

from httpx import AsyncClient, ASGITransport
from sqlalchemy import select, func
from app.core.database import async_session_maker, close_db
from app.models.transaction import Transaction
from app.models.fraud import FraudAlert, RiskAssessment
from app.models.investigation import Investigation
from app.main import app
from scripts.init_db import initialize_database

PASSWORD = os.environ["FINOMALY_TEST_PASSWORD"]

async def browser_api_seed():
    await initialize_database("release-reviewer", "reviewer@example.com", PASSWORD)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/api/v1/auth/login", json={"email": "reviewer@example.com", "password": PASSWORD})
        r.raise_for_status()
        headers = {"Authorization": "Bearer " + r.json()["access_token"]}
        for ref, currency in [("release-flag", "USD"), ("release-unassessed", "EUR")]:
            r = await client.post("/api/v1/transactions", headers=headers, json={
                "transaction_id": ref, "amount": "600.00", "currency": currency,
                "transaction_type": "deposit"})
            r.raise_for_status()
        r = await client.get("/api/v1/alerts", headers=headers)
        r.raise_for_status()
        alert = r.json()["items"][0]
        r = await client.post("/api/v1/investigations", headers=headers, json={
            "alert_id": alert["id"], "title": "Synthetic backup case"})
        r.raise_for_status()
        case = r.json()
        r = await client.post(f"/api/v1/investigations/{case['id']}/close", headers=headers,
                              json={"outcome": "false_positive", "outcome_details": "Synthetic restore proof"})
        r.raise_for_status()
    await close_db()

async def verify_records():
    async with async_session_maker() as session:
        rows = (await session.scalars(select(Transaction).order_by(Transaction.id))).all()
        if [(r.transaction_id, str(r.amount), r.currency, r.fraud_checked, r.is_suspicious)
            for r in rows] != [
                ("release-flag", "600.00", "USD", True, True),
                ("release-unassessed", "600.00", "EUR", False, False)]:
            raise AssertionError("Unexpected transaction or risk state")
        if await session.scalar(select(func.count()).select_from(RiskAssessment)) != 1:
            raise AssertionError("Unexpected assessment count")
        case = await session.scalar(select(Investigation))
        alert = await session.scalar(select(FraudAlert))
        if not case or not alert or case.alert_id != alert.id or (
                case.status, case.outcome, case.outcome_details, alert.status
        ) != ("closed", "false_positive", "Synthetic restore proof", "false_positive"):
            raise AssertionError("Case/alert relationship or outcome was lost")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/api/v1/auth/login", json={"email":"reviewer@example.com","password":PASSWORD})
        r.raise_for_status()
        r = await client.get("/api/v1/analytics/dashboard", headers={"Authorization":"Bearer "+r.json()["access_token"]})
        r.raise_for_status()
        if r.json()["transactions"] != 2 or r.json()["flagged"] != 1:
            raise AssertionError("Dashboard count mismatch")
    await close_db()
    print("PASS: two persistent transactions, one assessment, linked closed case/alert, and authenticated dashboard.")

def verify_broker():
    from app.workers.celery_app import celery_app
    from app.workers.fraud_tasks import process_transaction_fraud_check
    if celery_app.conf.task_always_eager:
        raise AssertionError("Eager execution is not broker verification")
    for key in ("broker_url", "result_backend"):
        broker_url = getattr(celery_app.conf, key)
        if not broker_url.startswith("redis://127.0.0.1:"):
            raise AssertionError("Broker smoke only supports the isolated loopback Redis instance")
    for ref, expected in [("release-unassessed", "not_assessed"),
                          ("release-flag", "already_assessed"),
                          ("release-unassessed", "not_assessed")]:
        result = process_transaction_fraud_check.apply_async(args=[ref], queue="fraud_detection")
        data = result.get(timeout=45)
        if data.get("status") != expected:
            raise AssertionError(f"Unexpected broker result: {data}")
        result.forget()
    print("PASS: three actual Redis/Celery task round trips; existing policy and no-model states preserved.")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["seed", "verify", "broker"])
    mode = p.parse_args().mode
    if mode == "seed":
        asyncio.run(browser_api_seed())
    if mode == "broker":
        verify_broker()
    asyncio.run(verify_records())
