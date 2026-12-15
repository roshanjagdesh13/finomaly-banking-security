"""
Audit Log Model
Comprehensive audit trail for compliance and security
"""
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class AuditLog(BaseModel):
    """
    Audit log model
    Records all significant system activities for compliance
    """
    __tablename__ = 'audit_logs'
    
    # User who performed the action
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    username = Column(String(100), nullable=True)  # Denormalized for historical record
    
    # Action details
    action = Column(String(100), nullable=False, index=True)
    # Actions: login, logout, create, read, update, delete, approve, reject, etc.
    
    resource_type = Column(String(100), nullable=False, index=True)
    # e.g., transaction, alert, investigation, user, rule
    
    resource_id = Column(String(100), nullable=True, index=True)
    
    # Action details
    description = Column(Text, nullable=True)
    
    # Request information
    http_method = Column(String(10), nullable=True)
    endpoint = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    
    # Changes tracking (for update actions)
    changes_made = Column(JSON, nullable=True)
    # Format: {"field": {"old": value, "new": value}}
    
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    
    # Outcome
    status = Column(String(50), default='success', nullable=False)
    # Status: success, failure, partial
    
    error_message = Column(Text, nullable=True)
    
    # Timing
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    duration_ms = Column(Integer, nullable=True)
    
    # Additional context
    session_id = Column(String(100), nullable=True)
    request_id = Column(String(100), nullable=True, index=True)
    
    # Additional metadata
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self) -> str:
        return f"<AuditLog {self.action} on {self.resource_type}>"
    
    @property
    def is_security_event(self) -> bool:
        """Check if this is a security-related event"""
        security_actions = [
            'login', 'logout', 'failed_login', 'password_change',
            'permission_change', 'role_assignment', 'account_lock',
            'mfa_enable', 'mfa_disable'
        ]
        return self.action in security_actions
