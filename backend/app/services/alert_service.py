"""
Alert Service
Business logic for fraud alert management
"""
from datetime import datetime
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.fraud import FraudAlert
from app.repositories.fraud import FraudAlertRepository


class AlertService:
    """
    Alert management service
    Handles fraud alert workflows
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.alert_repo = FraudAlertRepository(db)
    
    async def get_alert(self, alert_id: int) -> FraudAlert:
        """Get alert by ID"""
        alert = await self.alert_repo.get(alert_id)
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        return alert
    
    async def get_alert_by_alert_id(self, alert_id: str) -> FraudAlert:
        """Get alert by alert ID string"""
        alert = await self.alert_repo.get_by_alert_id(alert_id)
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        return alert
    
    async def get_alerts(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        assigned_to: Optional[int] = None,
        priority: Optional[int] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[FraudAlert], int]:
        """
        Get paginated alerts with filtering
        
        Returns:
            Tuple of (alerts, total_count)
        """
        filters = {}
        if status:
            filters["status"] = status
        if severity:
            filters["severity"] = severity
        if assigned_to:
            filters["assigned_to"] = assigned_to
        if priority:
            filters["priority"] = priority
        
        alerts, total = await self.alert_repo.get_alerts_paginated(
            page=page,
            page_size=page_size,
            filters=filters
        )
        
        return alerts, total
    
    async def get_unresolved_alerts(self, limit: int = 100) -> List[FraudAlert]:
        """Get unresolved alerts"""
        return await self.alert_repo.get_unresolved_alerts(limit=limit)
    
    async def assign_alert(
        self,
        alert_id: int,
        analyst_id: int,
        assigning_user_id: int
    ) -> FraudAlert:
        """Assign alert to an analyst"""
        alert = await self.alert_repo.update(
            alert_id,
            assigned_to=analyst_id,
            assigned_at=datetime.utcnow(),
            status="under_investigation" if await self.alert_repo.get(alert_id).status == "new" else None
        )
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        await self.db.commit()
        return alert
    
    async def update_alert_status(
        self,
        alert_id: int,
        new_status: str,
        user_id: int,
        resolution_notes: Optional[str] = None
    ) -> FraudAlert:
        """
        Update alert status
        
        Valid statuses: new, under_investigation, escalated, 
                        confirmed_fraud, false_positive, resolved
        """
        valid_statuses = [
            "new", "under_investigation", "escalated",
            "confirmed_fraud", "false_positive", "resolved"
        ]
        
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        update_data = {"status": new_status}
        
        # If resolving, add resolution data
        if new_status in ["confirmed_fraud", "false_positive", "resolved"]:
            update_data["resolved_at"] = datetime.utcnow()
            update_data["resolved_by"] = user_id
            if resolution_notes:
                update_data["resolution_notes"] = resolution_notes
        
        alert = await self.alert_repo.update(alert_id, **update_data)
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        await self.db.commit()
        return alert
    
    async def escalate_alert(
        self,
        alert_id: int,
        escalated_to_user_id: int,
        reason: str,
        user_id: int
    ) -> FraudAlert:
        """Escalate alert to senior analyst"""
        alert = await self.alert_repo.update(
            alert_id,
            status="escalated",
            escalated=True,
            escalated_to=escalated_to_user_id,
            escalated_at=datetime.utcnow(),
            escalation_reason=reason
        )
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        await self.db.commit()
        return alert
    
    async def update_alert_priority(
        self,
        alert_id: int,
        priority: int,
        user_id: int
    ) -> FraudAlert:
        """Update alert priority (1-5)"""
        if priority < 1 or priority > 5:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Priority must be between 1 and 5"
            )
        
        alert = await self.alert_repo.update(alert_id, priority=priority)
        
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        await self.db.commit()
        return alert
    
    async def get_alert_statistics(self) -> Dict[str, Any]:
        """Get alert statistics for dashboard"""
        stats = await self.alert_repo.get_alert_statistics()
        return stats
