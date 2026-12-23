"""
Investigation Service
Business logic for fraud investigation management
"""
from datetime import datetime
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.investigation import Investigation, InvestigationNote, InvestigationEvidence
from app.models.fraud import FraudAlert
from app.repositories.investigation import (
    InvestigationRepository,
    InvestigationNoteRepository,
    InvestigationEvidenceRepository
)
from app.repositories.fraud import FraudAlertRepository
from app.repositories.transaction import TransactionRepository


class InvestigationService:
    """
    Investigation management service
    Handles fraud investigation workflows
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.investigation_repo = InvestigationRepository(db)
        self.note_repo = InvestigationNoteRepository(db)
        self.evidence_repo = InvestigationEvidenceRepository(db)
        self.alert_repo = FraudAlertRepository(db)
    
    async def create_investigation(
        self,
        alert_id: int,
        title: str,
        description: Optional[str],
        investigation_type: str,
        priority: str,
        user_id: int
    ) -> Investigation:
        """
        Create a new fraud investigation
        
        Args:
            alert_id: Alert to investigate
            title: Investigation title
            description: Investigation description
            investigation_type: Type of investigation
            priority: Investigation priority
            user_id: User creating investigation
            
        Returns:
            Created investigation
        """
        # Verify alert exists
        alert = await self.alert_repo.get(alert_id)
        if not alert:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        # Generate case number
        case_number = self._generate_case_number()
        
        # Create investigation
        investigation = await self.investigation_repo.create(
            case_number=case_number,
            alert_id=alert_id,
            title=title,
            description=description,
            investigation_type=investigation_type,
            status="open",
            priority=priority,
            opened_at=datetime.utcnow(),
            opened_by=user_id
        )
        
        # Update alert status
        await self.alert_repo.update(
            alert_id,
            status="under_investigation"
        )
        
        await self.db.commit()
        await self.db.refresh(investigation)
        
        return investigation
    
    async def get_investigation(self, investigation_id: int) -> Investigation:
        """Get investigation by ID"""
        investigation = await self.investigation_repo.get(investigation_id)
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        return investigation
    
    async def get_investigation_by_case_number(self, case_number: str) -> Investigation:
        """Get investigation by case number"""
        investigation = await self.investigation_repo.get_by_case_number(case_number)
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        return investigation
    
    async def get_investigations(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[int] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[Investigation], int]:
        """
        Get paginated investigations with filtering
        
        Returns:
            Tuple of (investigations, total_count)
        """
        filters = {}
        if status:
            filters["status"] = status
        if priority:
            filters["priority"] = priority
        if assigned_to:
            filters["assigned_to"] = assigned_to
        
        investigations, total = await self.investigation_repo.get_investigations_paginated(
            page=page,
            page_size=page_size,
            filters=filters
        )
        
        return investigations, total
    
    async def assign_investigation(
        self,
        investigation_id: int,
        analyst_id: int,
        assigning_user_id: int
    ) -> Investigation:
        """Assign investigation to an analyst"""
        investigation = await self.investigation_repo.update(
            investigation_id,
            assigned_to=analyst_id,
            assigned_at=datetime.utcnow()
        )
        
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        
        # Add note about assignment
        await self.add_note(
            investigation_id=investigation_id,
            content=f"Investigation assigned to analyst ID {analyst_id}",
            note_type="update",
            user_id=assigning_user_id
        )
        
        await self.db.commit()
        return investigation
    
    async def update_investigation_status(
        self,
        investigation_id: int,
        new_status: str,
        user_id: int,
        notes: Optional[str] = None
    ) -> Investigation:
        """
        Update investigation status
        
        Valid statuses: open, in_progress, pending_info, escalated, closed
        """
        valid_statuses = ["open", "in_progress", "pending_info", "escalated", "closed"]
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
            )
        
        investigation = await self.investigation_repo.get(investigation_id)
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        
        # Update investigation
        update_data = {"status": new_status}
        
        if new_status == "closed":
            update_data["closed_at"] = datetime.utcnow()
            update_data["closed_by"] = user_id
        
        investigation = await self.investigation_repo.update(
            investigation_id,
            **update_data
        )
        
        # Add status change note
        note_content = f"Status changed to: {new_status}"
        if notes:
            note_content += f"\n{notes}"
        
        await self.add_note(
            investigation_id=investigation_id,
            content=note_content,
            note_type="update",
            user_id=user_id
        )
        
        await self.db.commit()
        return investigation
    
    async def close_investigation(
        self,
        investigation_id: int,
        outcome: str,
        outcome_details: Optional[str],
        user_id: int
    ) -> Investigation:
        """
        Close investigation with outcome
        
        Valid outcomes: confirmed_fraud, false_positive, inconclusive, requires_escalation
        """
        valid_outcomes = ["confirmed_fraud", "false_positive", "inconclusive", "requires_escalation"]
        if outcome not in valid_outcomes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid outcome. Must be one of: {', '.join(valid_outcomes)}"
            )
        
        investigation = await self.investigation_repo.update(
            investigation_id,
            status="closed",
            outcome=outcome,
            outcome_details=outcome_details,
            closed_at=datetime.utcnow(),
            closed_by=user_id
        )
        
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        
        # Load the alert explicitly instead of triggering async ORM lazy loading.
        alert = await self.alert_repo.get(investigation.alert_id)
        if alert is not None:
            if outcome == "confirmed_fraud":
                alert_status = "confirmed_fraud"
            elif outcome == "false_positive":
                alert_status = "false_positive"
            else:
                alert_status = "resolved"
            
            await self.alert_repo.update(
                alert.id,
                status=alert_status,
                resolved_at=datetime.utcnow(),
                resolved_by=user_id
            )
            if outcome in {"confirmed_fraud", "false_positive"}:
                await TransactionRepository(self.db).update(
                    alert.transaction_id, is_fraud=(outcome == "confirmed_fraud")
                )
        
        await self.db.commit()
        return investigation
    
    async def escalate_investigation(
        self,
        investigation_id: int,
        escalated_to_user_id: int,
        reason: str,
        user_id: int
    ) -> Investigation:
        """Escalate investigation to senior analyst"""
        investigation = await self.investigation_repo.update(
            investigation_id,
            escalated=True,
            escalated_to=escalated_to_user_id,
            escalation_reason=reason
        )
        
        if not investigation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation not found"
            )
        
        # Add escalation note
        await self.add_note(
            investigation_id=investigation_id,
            content=f"Investigation escalated: {reason}",
            note_type="update",
            user_id=user_id,
            is_important=True
        )
        
        await self.db.commit()
        return investigation
    
    async def add_note(
        self,
        investigation_id: int,
        content: str,
        note_type: str,
        user_id: int,
        is_important: bool = False,
        is_internal: bool = True
    ) -> InvestigationNote:
        """Add note to investigation"""
        note = await self.note_repo.create(
            investigation_id=investigation_id,
            note_type=note_type,
            content=content,
            is_important=is_important,
            is_internal=is_internal,
            created_by=user_id
        )
        
        await self.db.flush()
        return note
    
    async def get_investigation_notes(
        self,
        investigation_id: int
    ) -> List[InvestigationNote]:
        """Get all notes for an investigation"""
        return await self.note_repo.get_by_investigation(investigation_id)
    
    async def add_evidence(
        self,
        investigation_id: int,
        evidence_type: str,
        title: str,
        description: Optional[str],
        source: Optional[str],
        data: Optional[Dict[str, Any]],
        user_id: int
    ) -> InvestigationEvidence:
        """Add evidence to investigation"""
        evidence = await self.evidence_repo.create(
            investigation_id=investigation_id,
            evidence_type=evidence_type,
            title=title,
            description=description,
            source=source,
            data=data,
            collected_at=datetime.utcnow(),
            collected_by=user_id
        )
        
        await self.db.flush()
        return evidence
    
    async def get_investigation_evidence(
        self,
        investigation_id: int
    ) -> List[InvestigationEvidence]:
        """Get all evidence for an investigation"""
        return await self.evidence_repo.get_by_investigation(investigation_id)
    
    def _generate_case_number(self) -> str:
        """Generate unique case number"""
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        return f"CASE{timestamp}"
