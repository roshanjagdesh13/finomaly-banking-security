from datetime import timedelta
import unittest

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.security import create_access_token, create_refresh_token, decode_token, verify_token_type
from app.main import app
from app.models.transaction import Transaction


class RuntimeDependenciesTest(unittest.TestCase):
    def test_access_token_round_trip_keeps_numeric_user_identity(self):
        payload = decode_token(create_access_token({"sub": 42, "email": "local@example.invalid"}))
        verify_token_type(payload, "access")
        self.assertEqual(payload["sub"], 42)
        self.assertEqual(payload["email"], "local@example.invalid")
        self.assertGreater(payload["exp"], payload["iat"])

    def test_refresh_token_keeps_its_type(self):
        payload = decode_token(create_refresh_token({"sub": 42}))
        verify_token_type(payload, "refresh")
        with self.assertRaises(HTTPException) as rejected:
            verify_token_type(payload, "access")
        self.assertEqual(rejected.exception.status_code, 401)

    def test_expired_and_malformed_tokens_are_rejected(self):
        expired = create_access_token({"sub": 42}, expires_delta=timedelta(seconds=-10))
        for token in (expired, "invalid"):
            with self.subTest(token_type=type(token).__name__):
                with self.assertRaises(HTTPException) as rejected:
                    decode_token(token)
                self.assertEqual(rejected.exception.status_code, 401)

    def test_app_serves_health_and_openapi(self):
        with TestClient(app) as client:
            health = client.get("/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["status"], "healthy")
            schema = client.get("/openapi.json")
            self.assertEqual(schema.status_code, 200)
            self.assertIn("/api/v1/auth/login", schema.json()["paths"])
            transaction = schema.json()["components"]["schemas"]["TransactionDetailResponse"]
            self.assertIn("metadata", transaction["properties"])
            self.assertNotIn("metadata_json", transaction["properties"])
            self.assertIn("metadata", Transaction.__table__.columns)
