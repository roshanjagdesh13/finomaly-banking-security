"""
Fraud Alert API Endpoints
REST API for fraud alert management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_analyst
from app.models.user import User
from app.schemas.fraud import (
    FraudAlertResponse,
    FraudAlertListResponse,
    FraudAlertAssignment,
    FraudAlertEscalation,
    FraudAlertStatusUpdate
)
from app.schemas.common import MessageResponse
from app.services.alert_service import AlertService

router = APIRouter()


@router.get(
    "",
    response_model=FraudAlertListResponse,
    summary="List Fraud Alerts",
    description="Get paginated list of fraud alerts with filtering"
)
async def list_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    assigned_to: Optional[int] = None,
    priority: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of fraud alerts with filtering
    
    Filters:
    - status: new, under_investigation, escalated, confirmed_fraud, false_positive, resolved
    - severity: low, medium, high, critical
    - assigned_to: User ID
    - priority: 1-5
    """
    service = AlertService(db)
    
    alerts, total = await service.get_alerts(
        status=status,
        severity=severity,
        assigned_to=assigned_to,
        priority=priority,
        page=page,
        page_size=page_size
    )
    
    total_pages = (total + page_size - 1) // page_size
    
    return FraudAlertListResponse(
        items=[FraudAlertResponse.model_validate(a) for a in alerts],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/unresolved",
    response_model=List[FraudAlertResponse],
    summary="Get Unresolved Alerts",
    description="Get all unresolved fraud alerts"
)
async def get_unresolved_alerts(
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Get unresolved alerts (new, under_investigation, escalated)"""
    service = AlertService(db)
    alerts = await service.get_unresolved_alerts(limit=limit)
    
    return [FraudAlertResponse.model_validate(a) for a in alerts]


@router.get(
    "/{alert_id}",
    response_model=FraudAlertResponse,
    summary="Get Alert Details",
    description="Get detailed information about a specific alert"
)
async def get_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get alert by ID"""
    service = AlertService(db)
    alert = await service.get_alert(alert_id)
    
    return FraudAlertResponse.model_validate(alert)


@router.post(
    "/{alert_id}/assign",
    response_model=FraudAlertResponse,
    summary="Assign Alert",
    description="Assign alert to an analyst",
    dependencies=[Depends(require_analyst)]
)
async def assign_alert(
    alert_id: int,
    assignment: FraudAlertAssignment,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Assign alert to analyst"""
    service = AlertService(db)
    alert = await service.assign_alert(
        alert_id=alert_id,
        analyst_id=assignment.analyst_id,
        assigning_user_id=current_user.id
    )
    
    return FraudAlertResponse.model_validate(alert)


@router.post(
    "/{alert_id}/status",
    response_model=FraudAlertResponse,
    summary="Update Alert Status",
    description="Update alert status and resolution",
    dependencies=[Depends(require_analyst)]
)
async def update_alert_status(
    alert_id: int,
    status_update: FraudAlertStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Update alert status"""
    service = AlertService(db)
    alert = await service.update_alert_status(
        alert_id=alert_id,
        new_status=status_update.status,
        user_id=current_user.id,
        resolution_notes=status_update.resolution_notes
    )
    
    return FraudAlertResponse.model_validate(alert)


@router.post(
    "/{alert_id}/escalate",
    response_model=FraudAlertResponse,
    summary="Escalate Alert",
    description="Escalate alert to senior analyst",
    dependencies=[Depends(require_analyst)]
)
async def escalate_alert(
    alert_id: int,
    escalation: FraudAlertEscalation,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Escalate alert to senior analyst"""
    service = AlertService(db)
    alert = await service.escalate_alert(
        alert_id=alert_id,
        escalated_to_user_id=escalation.escalated_to_user_id,
        reason=escalation.reason,
        user_id=current_user.id
    )
    
    return FraudAlertResponse.model_validate(alert)


@router.get(
    "/statistics/overview",
    response_model=dict,
    summary="Get Alert Statistics",
    description="Get overview statistics for alerts"
)
async def get_alert_statistics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get alert statistics for dashboard"""
    service = AlertService(db)
    stats = await service.get_alert_statistics()
    
    return stats
