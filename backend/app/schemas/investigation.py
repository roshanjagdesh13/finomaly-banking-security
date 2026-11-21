"""
Investigation Schemas
Pydantic models for investigation management
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class InvestigationCreate(BaseModel):
    """Investigation creation schema"""
    alert_id: int
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    investigation_type: str = Field(default="fraud")
    priority: str = Field(default="medium")
    
    class Config:
        json_schema_extra = {
            "example": {
                "alert_id": 1,
                "title": "Investigation of Large Suspicious Transfer",
                "description": "Investigating $75,000 transfer to new account",
                "investigation_type": "fraud",
                "priority": "high"
            }
        }


class InvestigationResponse(BaseModel):
    """Investigation response schema"""
    id: int
    case_number: str
    alert_id: int
    title: str
    description: Optional[str]
    investigation_type: str
    status: str
    priority: str
    assigned_to: Optional[int]
    assigned_at: Optional[datetime]
    opened_at: datetime
    opened_by: int
    closed_at: Optional[datetime]
    closed_by: Optional[int]
    outcome: Optional[str]
    outcome_details: Optional[str]
    escalated: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class InvestigationStatusUpdate(BaseModel):
    """Investigation status update schema"""
    status: str
    notes: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "in_progress",
                "notes": "Started reviewing transaction details"
            }
        }


class InvestigationCloseRequest(BaseModel):
    """Investigation close request schema"""
    outcome: str
    outcome_details: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "outcome": "confirmed_fraud",
                "outcome_details": "Confirmed unauthorized access. Law enforcement contacted."
            }
        }


class InvestigationAssignment(BaseModel):
    """Investigation assignment schema"""
    analyst_id: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "analyst_id": 5
            }
        }


class InvestigationEscalation(BaseModel):
    """Investigation escalation schema"""
    escalated_to_user_id: int
    reason: str = Field(..., min_length=1)
    
    class Config:
        json_schema_extra = {
            "example": {
                "escalated_to_user_id": 3,
                "reason": "Requires senior analyst review due to complexity and amount involved"
            }
        }


class InvestigationNoteCreate(BaseModel):
    """Investigation note creation schema"""
    content: str = Field(..., min_length=1)
    note_type: str = Field(default="observation")
    is_important: bool = False
    is_internal: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Contacted customer. They confirmed transaction was unauthorized.",
                "note_type": "finding",
                "is_important": True,
                "is_internal": True
            }
        }


class InvestigationNoteResponse(BaseModel):
    """Investigation note response schema"""
    id: int
    investigation_id: int
    note_type: str
    content: str
    is_important: bool
    is_internal: bool
    created_by: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class InvestigationEvidenceCreate(BaseModel):
    """Investigation evidence creation schema"""
    evidence_type: str
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    source: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "evidence_type": "transaction_record",
                "title": "Original Transaction Details",
                "description": "Complete transaction record from database",
                "source": "Transaction Database",
                "data": {
                    "transaction_id": "TXN123",
                    "amount": 75000,
                    "timestamp": "2024-01-15T10:30:00Z"
                }
            }
        }


class InvestigationEvidenceResponse(BaseModel):
    """Investigation evidence response schema"""
    id: int
    investigation_id: int
    evidence_type: str
    title: str
    description: Optional[str]
    source: Optional[str]
    collected_at: datetime
    collected_by: int
    data: Optional[Dict[str, Any]]
    
    class Config:
        from_attributes = True


class InvestigationListResponse(BaseModel):
    """Paginated investigation list response"""
    items: List[InvestigationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
