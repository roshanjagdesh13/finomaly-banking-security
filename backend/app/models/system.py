"""
System Models
Configuration, tokens, and system-level entities
"""
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime, Text, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class SystemConfiguration(BaseModel):
    """
    System configuration model
    Stores application-wide settings
    """
    __tablename__ = 'system_configurations'
    
    # Configuration identification
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=False)
    
    # Configuration metadata
    category = Column(String(50), nullable=False, index=True)
    # Categories: fraud_detection, risk_scoring, alerting, ml, security, general
    
    description = Column(Text, nullable=True)
    data_type = Column(String(20), default='string', nullable=False)
    # Types: string, integer, float, boolean, json
    
    # Validation
    validation_rules = Column(JSON, nullable=True)
    default_value = Column(Text, nullable=True)
    
    # Access control
    is_sensitive = Column(Boolean, default=False, nullable=False)
    is_editable = Column(Boolean, default=True, nullable=False)
    
    # Audit
    last_modified_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    last_modified_at = Column(DateTime, onupdate=datetime.utcnow, nullable=True)
    
    def __repr__(self) -> str:
        return f"<SystemConfiguration {self.key}>"
    
    def get_typed_value(self):
        """Return value in appropriate type"""
        if self.data_type == 'integer':
            return int(self.value)
        elif self.data_type == 'float':
            return float(self.value)
        elif self.data_type == 'boolean':
            return self.value.lower() in ('true', '1', 'yes')
        elif self.data_type == 'json':
            import json
            return json.loads(self.value)
        return self.value


class RefreshToken(BaseModel):
    """
    Refresh token model
    Manages long-lived refresh tokens for authentication
    """
    __tablename__ = 'refresh_tokens'
    
    # Token identification
    token = Column(String(500), unique=True, nullable=False, index=True)
    jti = Column(String(100), unique=True, nullable=False, index=True)  # JWT ID
    
    # User association
    user_id = Column(
        Integer,
        ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Token status
    is_revoked = Column(Boolean, default=False, nullable=False, index=True)
    is_used = Column(Boolean, default=False, nullable=False)
    
    # Token lifecycle
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    revoked_at = Column(DateTime, nullable=True)
    last_used_at = Column(DateTime, nullable=True)
    
    # Request information
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    device_id = Column(String(100), nullable=True)
    
    # Token family (for rotation)
    token_family = Column(String(100), nullable=True, index=True)
    parent_token_jti = Column(String(100), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="refresh_tokens")
    
    def __repr__(self) -> str:
        return f"<RefreshToken user_id={self.user_id} revoked={self.is_revoked}>"
    
    @property
    def is_expired(self) -> bool:
        """Check if token is expired"""
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_valid(self) -> bool:
        """Check if token is valid (not revoked, not expired, not used)"""
        return not self.is_revoked and not self.is_expired and not self.is_used


class IdempotencyRecord(BaseModel):
    """
    Idempotency record model
    Prevents duplicate transaction processing
    """
    __tablename__ = 'idempotency_records'
    
    # Idempotency key
    idempotency_key = Column(String(100), unique=True, nullable=False, index=True)
    
    # Request information
    endpoint = Column(String(255), nullable=False)
    http_method = Column(String(10), nullable=False)
    
    # User/client identification
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    client_id = Column(String(100), nullable=True)
    ip_address = Column(String(45), nullable=True)
    
    # Request payload (hashed for comparison)
    request_hash = Column(String(64), nullable=False)
    
    # Response information
    status_code = Column(Integer, nullable=True)
    response_data = Column(JSON, nullable=True)
    
    # Resource created (if applicable)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(100), nullable=True)
    
    # Processing information
    processed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Expiration
    expires_at = Column(DateTime, nullable=False, index=True)
    
    # Additional metadata
    metadata_json = Column("metadata", JSON, nullable=True)
    
    def __repr__(self) -> str:
        return f"<IdempotencyRecord {self.idempotency_key}>"
    
    @property
    def is_expired(self) -> bool:
        """Check if record is expired"""
        return datetime.utcnow() > self.expires_at
