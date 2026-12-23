from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
import unittest

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.main import app
from app.models.fraud import FraudAlert
from app.models.transaction import Transaction


class MonitoringDashboardTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.addAsyncCleanup(engine.dispose)
        self.sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with engine.begin() as conn:
            for table in (Transaction.__table__, FraudAlert.__table__):
                await conn.run_sync(table.create)

        async def test_db():
            async with self.sessions() as db:
                yield db

        async def test_user():
            return SimpleNamespace(id=1)

        self.addCleanup(setattr, app, "dependency_overrides", app.dependency_overrides.copy())
        app.dependency_overrides = {
            **app.dependency_overrides,
            get_db: test_db,
            get_current_user: test_user,
        }
        self.client = await self.enterAsyncContext(
            AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")
        )

    async def test_empty_database_returns_empty_summary(self):
        response = await self.client.get("/api/v1/analytics/dashboard")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual(data["transactions"], 0)
        self.assertEqual(data["open_alerts"], 0)
        self.assertEqual(data["recent_alerts"], [])
        self.assertEqual(data["risk_distribution"], {})

    async def test_only_current_records_are_counted_and_alert_amounts_keep_currency(self):
        now = datetime.utcnow()
        async with self.sessions.begin() as db:
            risk = Transaction(
                transaction_id="DEMO-RISK", transaction_type="transfer", amount=Decimal("38.75"),
                currency="GBP", transaction_timestamp=now - timedelta(minutes=1),
                fraud_checked=True, risk_level="high", risk_score=81, is_suspicious=True,
                is_fraud=True,
            )
            db.add_all([
                risk,
                Transaction(transaction_id="DEMO-PENDING", transaction_type="deposit",
                            amount=Decimal("5"), transaction_timestamp=now - timedelta(minutes=2)),
                Transaction(transaction_id="DEMO-OLD", transaction_type="deposit",
                            amount=Decimal("9"), transaction_timestamp=now - timedelta(hours=25),
                            is_suspicious=True, is_fraud=True, fraud_checked=True),
            ])
            await db.flush()
            for identifier, severity, status, age in [
                ("ACTIVE", "high", "new", 3),
                ("CLOSED", "critical", "resolved", 2),
                ("LOW", "low", "new", 1),
                ("OLD", "critical", "new", 1501),
            ]:
                db.add(FraudAlert(
                    alert_id=identifier, transaction_id=risk.id, alert_type="manual",
                    severity=severity, status=status, risk_score=81, title=identifier,
                    detection_reasons=[], alert_timestamp=now - timedelta(minutes=age),
                ))

        response = await self.client.get("/api/v1/analytics/dashboard")
        self.assertEqual(response.status_code, 200, response.text)
        data = response.json()
        self.assertEqual([data[k] for k in ("transactions", "flagged", "confirmed_fraud",
                                            "assessed", "open_alerts")], [2, 1, 1, 1, 2])
        self.assertEqual(data["risk_distribution"], {"high": 1})
        self.assertEqual([a["id"] for a in data["recent_alerts"]], ["CLOSED", "ACTIVE"])
        self.assertEqual(data["recent_alerts"][0]["currency"], "GBP")
        self.assertEqual(data["recent_alerts"][0]["amount"], "38.75")
