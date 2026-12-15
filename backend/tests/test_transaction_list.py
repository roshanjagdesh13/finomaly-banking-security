from decimal import Decimal
import unittest
from types import SimpleNamespace

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.main import app
from app.models.transaction import Transaction


class TransactionListTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        self.addAsyncCleanup(engine.dispose)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        async with engine.begin() as connection:
            await connection.run_sync(Transaction.__table__.create)
        async with sessions.begin() as db:
            db.add_all([
                Transaction(transaction_id="ZERO", transaction_type="deposit", amount=Decimal("0.00")),
                Transaction(transaction_id="POSITIVE", transaction_type="deposit", amount=Decimal("0.30")),
            ])

        async def test_db():
            async with sessions() as db:
                yield db

        async def test_user():
            return SimpleNamespace(id=1)

        previous_overrides = app.dependency_overrides.copy()
        self.addCleanup(setattr, app, "dependency_overrides", previous_overrides)
        app.dependency_overrides = {
            **previous_overrides,
            get_db: test_db,
            get_current_user: test_user,
        }
        self.client = await self.enterAsyncContext(
            AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")
        )

    async def test_invalid_pagination_and_sort_return_query_errors(self):
        for params, field in [
            ({"page": 0}, "page"),
            ({"page_size": 0}, "page_size"),
            ({"page_size": 101}, "page_size"),
            ({"sort_order": "sideways"}, "sort_order"),
        ]:
            with self.subTest(params=params):
                response = await self.client.get("/api/v1/transactions", params=params)
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["detail"][0]["loc"], ["query", field])

    async def test_zero_maximum_filters_items_and_total(self):
        response = await self.client.get("/api/v1/transactions", params={"max_amount": "0.00", "page_size": 1})
        self.assertEqual(response.status_code, 200, response.text)
        results = response.json()
        self.assertEqual(results["total"], 1)
        self.assertEqual(results["total_pages"], 1)
        self.assertEqual([item["transaction_id"] for item in results["items"]], ["ZERO"])

    async def test_valid_pages_keep_sort_order(self):
        params = {"sort_by": "amount", "sort_order": "ASC", "page": 2, "page_size": 1}
        response = await self.client.get("/api/v1/transactions", params=params)
        self.assertEqual(response.status_code, 200, response.text)
        results = response.json()
        self.assertEqual(results["total"], 2)
        self.assertEqual(results["total_pages"], 2)
        self.assertEqual([item["transaction_id"] for item in results["items"]], ["POSITIVE"])
