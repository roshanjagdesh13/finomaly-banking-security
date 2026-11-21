"""
API Router Aggregation
Combines all v1 API endpoints
"""
from fastapi import APIRouter

from app.api.v1.endpoints import auth, transactions, alerts, investigations, websocket, analytics

api_router = APIRouter()

# Authentication endpoints
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"]
)

# Transaction endpoints
api_router.include_router(
    transactions.router,
    prefix="/transactions",
    tags=["Transactions"]
)

# Fraud alert endpoints
api_router.include_router(
    alerts.router,
    prefix="/alerts",
    tags=["Fraud Alerts"]
)

# Investigation endpoints
api_router.include_router(
    investigations.router,
    prefix="/investigations",
    tags=["Investigations"]
)

# Analytics endpoints
api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["Analytics & Reporting"]
)

# WebSocket endpoints
api_router.include_router(
    websocket.router,
    tags=["WebSocket"]
)

# Additional endpoints to be added:
# - Analytics
# - Fraud rules
# - ML models
# - Users & roles
# - Audit logs
