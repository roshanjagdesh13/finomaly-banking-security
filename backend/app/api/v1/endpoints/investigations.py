"""
Investigation API Endpoints
REST API for investigation management
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_analyst
from app.models.user import User
from app.schemas.investigation import (
    InvestigationCreate,
    InvestigationResponse,
    InvestigationListResponse,
    InvestigationStatusUpdate,
    InvestigationCloseRequest,
    InvestigationAssignment,
    InvestigationEscalation,
    InvestigationNoteCreate,
    InvestigationNoteResponse,
    InvestigationEvidenceCreate,
    InvestigationEvidenceResponse
)
from app.schemas.common import MessageResponse
from app.services.investigation_service import InvestigationService

router = APIRouter()


@router.post(
    "",
    response_model=InvestigationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Investigation",
    description="Create a new fraud investigation",
    dependencies=[Depends(require_analyst)]
)
async def create_investigation(
    investigation: InvestigationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Create new investigation from alert"""
    service = InvestigationService(db)
    
    created_investigation = await service.create_investigation(
        alert_id=investigation.alert_id,
        title=investigation.title,
        description=investigation.description,
        investigation_type=investigation.investigation_type,
        priority=investigation.priority,
        user_id=current_user.id
    )
    
    return InvestigationResponse.model_validate(created_investigation)


@router.get(
    "",
    response_model=InvestigationListResponse,
    summary="List Investigations",
    description="Get paginated list of investigations"
)
async def list_investigations(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get list of investigations with filtering
    
    Filters:
    - status: open, in_progress, pending_info, escalated, closed
    - priority: low, medium, high, urgent
    - assigned_to: User ID
    """
    service = InvestigationService(db)
    
    investigations, total = await service.get_investigations(
        status=status,
        priority=priority,
        assigned_to=assigned_to,
        page=page,
        page_size=page_size
    )
    
    total_pages = (total + page_size - 1) // page_size
    
    return InvestigationListResponse(
        items=[InvestigationResponse.model_validate(i) for i in investigations],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/{investigation_id}",
    response_model=InvestigationResponse,
    summary="Get Investigation",
    description="Get detailed information about an investigation"
)
async def get_investigation(
    investigation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get investigation by ID"""
    service = InvestigationService(db)
    investigation = await service.get_investigation(investigation_id)
    
    return InvestigationResponse.model_validate(investigation)


@router.post(
    "/{investigation_id}/assign",
    response_model=InvestigationResponse,
    summary="Assign Investigation",
    description="Assign investigation to analyst",
    dependencies=[Depends(require_analyst)]
)
async def assign_investigation(
    investigation_id: int,
    assignment: InvestigationAssignment,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Assign investigation to analyst"""
    service = InvestigationService(db)
    investigation = await service.assign_investigation(
        investigation_id=investigation_id,
        analyst_id=assignment.analyst_id,
        assigning_user_id=current_user.id
    )
    
    return InvestigationResponse.model_validate(investigation)


@router.post(
    "/{investigation_id}/status",
    response_model=InvestigationResponse,
    summary="Update Status",
    description="Update investigation status",
    dependencies=[Depends(require_analyst)]
)
async def update_investigation_status(
    investigation_id: int,
    status_update: InvestigationStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Update investigation status"""
    service = InvestigationService(db)
    investigation = await service.update_investigation_status(
        investigation_id=investigation_id,
        new_status=status_update.status,
        user_id=current_user.id,
        notes=status_update.notes
    )
    
    return InvestigationResponse.model_validate(investigation)


@router.post(
    "/{investigation_id}/close",
    response_model=InvestigationResponse,
    summary="Close Investigation",
    description="Close investigation with outcome",
    dependencies=[Depends(require_analyst)]
)
async def close_investigation(
    investigation_id: int,
    close_request: InvestigationCloseRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Close investigation with outcome"""
    service = InvestigationService(db)
    investigation = await service.close_investigation(
        investigation_id=investigation_id,
        outcome=close_request.outcome,
        outcome_details=close_request.outcome_details,
        user_id=current_user.id
    )
    
    return InvestigationResponse.model_validate(investigation)


@router.post(
    "/{investigation_id}/escalate",
    response_model=InvestigationResponse,
    summary="Escalate Investigation",
    description="Escalate investigation to senior analyst",
    dependencies=[Depends(require_analyst)]
)
async def escalate_investigation(
    investigation_id: int,
    escalation: InvestigationEscalation,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Escalate investigation"""
    service = InvestigationService(db)
    investigation = await service.escalate_investigation(
        investigation_id=investigation_id,
        escalated_to_user_id=escalation.escalated_to_user_id,
        reason=escalation.reason,
        user_id=current_user.id
    )
    
    return InvestigationResponse.model_validate(investigation)


@router.post(
    "/{investigation_id}/notes",
    response_model=InvestigationNoteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Note",
    description="Add note to investigation",
    dependencies=[Depends(require_analyst)]
)
async def add_investigation_note(
    investigation_id: int,
    note: InvestigationNoteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Add note to investigation"""
    service = InvestigationService(db)
    created_note = await service.add_note(
        investigation_id=investigation_id,
        content=note.content,
        note_type=note.note_type,
        user_id=current_user.id,
        is_important=note.is_important,
        is_internal=note.is_internal
    )
    
    await service.db.commit()
    
    return InvestigationNoteResponse.model_validate(created_note)


@router.get(
    "/{investigation_id}/notes",
    response_model=List[InvestigationNoteResponse],
    summary="Get Notes",
    description="Get all notes for investigation"
)
async def get_investigation_notes(
    investigation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all notes for investigation"""
    service = InvestigationService(db)
    notes = await service.get_investigation_notes(investigation_id)
    
    return [InvestigationNoteResponse.model_validate(n) for n in notes]


@router.post(
    "/{investigation_id}/evidence",
    response_model=InvestigationEvidenceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Evidence",
    description="Add evidence to investigation",
    dependencies=[Depends(require_analyst)]
)
async def add_investigation_evidence(
    investigation_id: int,
    evidence: InvestigationEvidenceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_analyst)
):
    """Add evidence to investigation"""
    service = InvestigationService(db)
    created_evidence = await service.add_evidence(
        investigation_id=investigation_id,
        evidence_type=evidence.evidence_type,
        title=evidence.title,
        description=evidence.description,
        source=evidence.source,
        data=evidence.data,
        user_id=current_user.id
    )
    
    await service.db.commit()
    
    return InvestigationEvidenceResponse.model_validate(created_evidence)


@router.get(
    "/{investigation_id}/evidence",
    response_model=List[InvestigationEvidenceResponse],
    summary="Get Evidence",
    description="Get all evidence for investigation"
)
async def get_investigation_evidence(
    investigation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all evidence for investigation"""
    service = InvestigationService(db)
    evidence = await service.get_investigation_evidence(investigation_id)
    
    return [InvestigationEvidenceResponse.model_validate(e) for e in evidence]
