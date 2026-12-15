"""
Fraud Detection Models
Includes rules, alerts, and risk assessments
"""
from sqlalchemy import (
    Column, String, Integer, ForeignKey, DateTime, Text, Boolean, JSON, Numeric
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class FraudRule(BaseModel):
    """
    Fraud detection rule model
    Defines configurable rules for identifying suspicious transactions
    """
    __tablename__ = 'fraud_rules'
    
    # Rule identification
    rule_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Rule configuration
    rule_type = Column(String(50), nullable=False)
    # Types: threshold, velocity, behavioral, geographic, merchant, device
    
    parameters = Column(JSON, nullable=False)
    # Flexible JSON to store rule-specific parameters
    # Example: {"field": "amount", "operator": "greater_than", "value": 10000}
    
    # Rule metadata
    severity = Column(String(20), default='medium', nullable=False)
    # Severity: low, medium, high, critical
    
    category = Column(String(100), nullable=True)
    risk_weight = Column(Numeric(5, 2), default=1.0, nullable=False)
    
    # Rule status
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_system_rule = Column(Boolean, default=False, nullable=False)
    
    # Performance tracking
    execution_count = Column(Integer, default=0, nullable=False)
    trigger_count = Column(Integer, default=0, nullable=False)
    false_positive_count = Column(Integer, default=0, nullable=False)
    
    # Temporal configuration
    valid_from = Column(DateTime, nullable=True)
    valid_until = Column(DateTime, nullable=True)
    
    # Audit
    created_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    updated_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    
    # Relationships
    executions = relationship(
        "FraudRuleExecution",
        back_populates="rule",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<FraudRule {self.rule_code}>"
    
    @property
    def trigger_rate(self) -> float:
        """Calculate rule trigger rate"""
        if self.execution_count == 0:
            return 0.0
        return (self.trigger_count / self.execution_count) * 100
    
    @property
    def false_positive_rate(self) -> float:
        """Calculate false positive rate"""
        if self.trigger_count == 0:
            return 0.0
        return (self.false_positive_count / self.trigger_count) * 100


class FraudRuleExecution(BaseModel):
    """
    Records of fraud rule executions
    Tracks when rules are evaluated and their results
    """
    __tablename__ = 'fraud_rule_executions'
    
    rule_id = Column(
        Integer,
        ForeignKey('fraud_rules.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    transaction_id = Column(
        Integer,
        ForeignKey('transactions.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Execution result
    triggered = Column(Boolean, default=False, nullable=False)
    execution_time_ms = Column(Integer, nullable=True)
    
    # Rule output
    rule_output = Column(JSON, nullable=True)
    evidence = Column(JSON, nullable=True)
    confidence_score = Column(Numeric(5, 2), nullable=True)
    
    # Execution metadata
    executed_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    rule_version = Column(String(50), nullable=True)
    
    # Relationships
    rule = relationship("FraudRule", back_populates="executions")
    
    def __repr__(self) -> str:
        return f"<FraudRuleExecution rule_id={self.rule_id} triggered={self.triggered}>"


class FraudAlert(BaseModel):
    """
    Fraud alert model
    Generated when suspicious activity is detected
    """
    __tablename__ = 'fraud_alerts'
    
    # Alert identification
    alert_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Transaction reference
    transaction_id = Column(
        Integer,
        ForeignKey('transactions.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Alert details
    alert_type = Column(String(50), nullable=False)
    # Types: rule_based, ml_based, behavioral, velocity, manual
    
    severity = Column(String(20), default='medium', nullable=False, index=True)
    # Severity: low, medium, high, critical
    
    risk_score = Column(Integer, nullable=False, index=True)
    confidence_score = Column(Numeric(5, 2), nullable=True)
    
    # Alert reason and evidence
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    detection_reasons = Column(JSON, nullable=False)
    # List of reasons why this was flagged
    
    triggered_rules = Column(JSON, nullable=True)
    # List of rule IDs that triggered
    
    ml_predictions = Column(JSON, nullable=True)
    # ML model predictions and probabilities
    
    behavioral_signals = Column(JSON, nullable=True)
    # Behavioral anomalies detected
    
    # Investigation workflow
    status = Column(String(50), default='new', nullable=False, index=True)
    # Status: new, under_investigation, escalated, confirmed_fraud, false_positive, resolved
    
    assigned_to = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    assigned_at = Column(DateTime, nullable=True)
    
    priority = Column(Integer, default=2, nullable=False, index=True)
    # Priority: 1 (lowest) to 5 (highest)
    
    # Resolution
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Escalation
    escalated = Column(Boolean, default=False, nullable=False)
    escalated_at = Column(DateTime, nullable=True)
    escalated_to = Column(Integer, ForeignKey('users.id'), nullable=True)
    escalation_reason = Column(Text, nullable=True)
    
    # Alert metadata
    alert_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    detection_model_version = Column(String(50), nullable=True)
    
    # Additional metadata
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="fraud_alerts")
    
    assigned_analyst = relationship(
        "User",
        foreign_keys=[assigned_to],
        backref="assigned_alerts"
    )
    
    resolved_by_user = relationship(
        "User",
        foreign_keys=[resolved_by],
        backref="resolved_alerts"
    )
    
    investigations = relationship(
        "Investigation",
        back_populates="alert",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<FraudAlert {self.alert_id} severity={self.severity}>"
    
    @property
    def is_critical(self) -> bool:
        """Check if alert is critical"""
        return self.severity == 'critical' or self.risk_score >= 85
    
    @property
    def is_resolved(self) -> bool:
        """Check if alert is resolved"""
        return self.status in ('confirmed_fraud', 'false_positive', 'resolved')


class RiskAssessment(BaseModel):
    """
    Detailed risk assessment for transactions
    Stores comprehensive risk analysis and scoring breakdown
    """
    __tablename__ = 'risk_assessments'
    
    transaction_id = Column(
        Integer,
        ForeignKey('transactions.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    # Overall risk
    overall_risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(20), nullable=False)
    # Levels: low, moderate, high, critical
    
    # Component scores
    ml_fraud_probability = Column(Numeric(5, 4), nullable=True)
    ml_anomaly_score = Column(Numeric(10, 6), nullable=True)
    rule_based_score = Column(Integer, nullable=True)
    behavioral_score = Column(Integer, nullable=True)
    velocity_score = Column(Integer, nullable=True)
    
    # Scoring breakdown
    score_components = Column(JSON, nullable=True)
    # Detailed breakdown of how score was calculated
    
    scoring_weights = Column(JSON, nullable=True)
    # Weights used in score calculation
    
    # Risk factors
    risk_factors = Column(JSON, nullable=False)
    # List of identified risk factors
    
    protective_factors = Column(JSON, nullable=True)
    # Factors that reduce risk
    
    # Assessment metadata
    assessment_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    assessment_version = Column(String(50), nullable=True)
    model_versions = Column(JSON, nullable=True)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="risk_assessments")
    
    def __repr__(self) -> str:
        return f"<RiskAssessment txn_id={self.transaction_id} score={self.overall_risk_score}>"
