"""
Investigation Management Models
Tracks fraud investigations, notes, and evidence
"""
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class Investigation(BaseModel):
    """
    Investigation case model
    Represents a formal fraud investigation
    """
    __tablename__ = 'investigations'
    
    # Investigation identification
    case_number = Column(String(100), unique=True, nullable=False, index=True)
    
    # Alert reference
    alert_id = Column(
        Integer,
        ForeignKey('fraud_alerts.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Investigation details
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    investigation_type = Column(String(50), default='fraud', nullable=False)
    
    # Status tracking
    status = Column(String(50), default='open', nullable=False, index=True)
    # Status: open, in_progress, pending_info, escalated, closed
    
    priority = Column(String(20), default='medium', nullable=False)
    # Priority: low, medium, high, urgent
    
    # Assignment
    assigned_to = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)
    
    # Investigation timeline
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    opened_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # Investigation outcome
    outcome = Column(String(50), nullable=True)
    # Outcomes: confirmed_fraud, false_positive, inconclusive, requires_escalation
    
    outcome_details = Column(Text, nullable=True)
    financial_loss = Column(String(50), nullable=True)
    
    # Actions taken
    actions_taken = Column(JSON, nullable=True)
    recommendations = Column(Text, nullable=True)
    
    # Escalation
    escalated = Column(Boolean, default=False, nullable=False)
    escalated_to = Column(Integer, ForeignKey('users.id'), nullable=True)
    escalation_reason = Column(Text, nullable=True)
    
    # Additional data
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Relationships
    alert = relationship("FraudAlert", back_populates="investigations")
    
    assigned_analyst = relationship(
        "User",
        foreign_keys=[assigned_to],
        back_populates="investigations_assigned"
    )
    
    opened_by_user = relationship(
        "User",
        foreign_keys=[opened_by],
        backref="investigations_opened"
    )
    
    closed_by_user = relationship(
        "User",
        foreign_keys=[closed_by],
        backref="investigations_closed"
    )
    
    notes = relationship(
        "InvestigationNote",
        back_populates="investigation",
        cascade="all, delete-orphan",
        order_by="InvestigationNote.created_at"
    )
    
    evidence = relationship(
        "InvestigationEvidence",
        back_populates="investigation",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Investigation {self.case_number}>"
    
    @property
    def is_open(self) -> bool:
        """Check if investigation is still open"""
        return self.status not in ('closed',)
    
    @property
    def duration_days(self) -> int:
        """Calculate investigation duration in days"""
        end_time = self.closed_at or datetime.utcnow()
        return (end_time - self.opened_at).days


class InvestigationNote(BaseModel):
    """
    Investigation notes and comments
    Records analyst observations and updates
    """
    __tablename__ = 'investigation_notes'
    
    investigation_id = Column(
        Integer,
        ForeignKey('investigations.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Note details
    note_type = Column(String(50), default='observation', nullable=False)
    # Types: observation, finding, action, communication, update
    
    content = Column(Text, nullable=False)
    
    # Note metadata
    is_important = Column(Boolean, default=False, nullable=False)
    is_internal = Column(Boolean, default=True, nullable=False)
    
    # Author
    created_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # Additional data
    attachments = Column(JSON, nullable=True)
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Relationships
    investigation = relationship("Investigation", back_populates="notes")
    
    author = relationship("User", backref="investigation_notes_created")
    
    def __repr__(self) -> str:
        return f"<InvestigationNote id={self.id} case={self.investigation_id}>"


class InvestigationEvidence(BaseModel):
    """
    Evidence collected during investigation
    Documents, records, and artifacts related to investigation
    """
    __tablename__ = 'investigation_evidence'
    
    investigation_id = Column(
        Integer,
        ForeignKey('investigations.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Evidence details
    evidence_type = Column(String(50), nullable=False)
    # Types: document, screenshot, log, communication, transaction_record
    
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Evidence source
    source = Column(String(255), nullable=True)
    collected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    collected_by = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # File information (if applicable)
    file_path = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size = Column(Integer, nullable=True)
    file_hash = Column(String(64), nullable=True)
    
    # Evidence data (for structured data)
    data = Column(JSON, nullable=True)
    
    # Chain of custody
    chain_of_custody = Column(JSON, nullable=True)
    
    # Relationships
    investigation = relationship("Investigation", back_populates="evidence")
    
    collector = relationship("User", backref="evidence_collected")
    
    def __repr__(self) -> str:
        return f"<InvestigationEvidence {self.title}>"
