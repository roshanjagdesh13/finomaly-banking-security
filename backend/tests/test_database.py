import os
import unittest

from sqlalchemy import text
from sqlalchemy.pool import AsyncAdaptedQueuePool

from app.core.database import engine


class DatabaseSmokeTest(unittest.IsolatedAsyncioTestCase):
    async def asyncTearDown(self):
        await engine.dispose()

    async def test_configured_database_accepts_a_query(self):
        if os.environ.get("FINOMALY_TEST_POSTGRES") == "1":
            self.assertEqual(engine.url.drivername, "postgresql+asyncpg")
            self.assertIsInstance(engine.pool, AsyncAdaptedQueuePool)
        else:
            self.assertEqual(engine.url.get_backend_name(), "sqlite")

        async with engine.connect() as connection:
            self.assertEqual(await connection.scalar(text("SELECT 1")), 1)
