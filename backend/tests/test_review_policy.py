from decimal import Decimal
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import Settings, settings
from app.core.database import Base
from app.models.fraud import FraudAlert, RiskAssessment
from app.schemas.transaction import TransactionCreate
from app.services.transaction_service import TransactionService


class AmountPolicyTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.addAsyncCleanup(engine.dispose)
        self.sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def test_rule_uses_configured_currency_and_inclusive_threshold(self):
        with patch.multiple(settings, REVIEW_AMOUNT_THRESHOLD=Decimal("731.05"),
                            REVIEW_AMOUNT_CURRENCY="GBP", RULES_ENGINE_ENABLED=True):
            async with self.sessions() as db:
                service = TransactionService(db)
                async def ingest(reference, amount, currency, key=None):
                    return await service.create_transaction(TransactionCreate(
                        transaction_id=reference, amount=amount, currency=currency,
                        transaction_type="deposit", idempotency_key=key,
                    ))

                low = await ingest("below", "731.04", "GBP")
                flag = await ingest("at", "731.05", "GBP", "at-once")
                foreign = await ingest("foreign", "900.00", "USD")
                replay = await ingest("at", "731.05", "GBP", "at-once")

                self.assertTrue(low.fraud_checked)
                self.assertFalse(low.is_suspicious)
                self.assertTrue(flag.fraud_checked)
                self.assertTrue(flag.is_suspicious)
                self.assertFalse(foreign.fraud_checked)
                self.assertEqual(flag.id, replay.id)
                self.assertEqual(await db.scalar(select(func.count()).select_from(RiskAssessment)), 2)
                alerts = list((await db.scalars(select(FraudAlert))).all())
                self.assertEqual(len(alerts), 1)
                self.assertEqual(alerts[0].transaction_id, flag.id)
                self.assertIn("GBP 731.05", alerts[0].detection_reasons[0])

    async def test_partial_configuration_fails_early(self):
        with self.assertRaisesRegex(ValueError, "Set both REVIEW_AMOUNT_THRESHOLD"):
            Settings(_env_file=None, SECRET_KEY="test-only-policy-validation-signing-key",
                     REVIEW_AMOUNT_THRESHOLD="500.00", REVIEW_AMOUNT_CURRENCY=None)
