"""
Fraud Detection Schemas
Pydantic models for fraud rules, alerts, and risk assessments
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from decimal import Decimal
from pydantic import BaseModel, Field


class FraudRuleCreate(BaseModel):
    """Fraud rule creation schema"""
    rule_code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    rule_type: str
    parameters: Dict[str, Any]
    severity: str = Field(default="medium")
    category: Optional[str] = None
    risk_weight: Decimal = Field(default=1.0, ge=0, le=10)
    is_enabled: bool = True
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_code": "HIGH_AMOUNT_ALERT",
                "name": "High Transaction Amount Alert",
                "description": "Triggers when transaction exceeds threshold",
                "rule_type": "threshold",
                "parameters": {
                    "field": "amount",
                    "operator": "greater_than",
                    "value": 50000
                },
                "severity": "high",
                "category": "amount_based",
                "risk_weight": 2.5,
                "is_enabled": True
            }
        }


class FraudRuleResponse(BaseModel):
    """Fraud rule response schema"""
    id: int
    rule_code: str
    name: str
    description: Optional[str]
    rule_type: str
    parameters: Dict[str, Any]
    severity: str
    category: Optional[str]
    risk_weight: Decimal
    is_enabled: bool
    is_system_rule: bool
    execution_count: int
    trigger_count: int
    false_positive_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FraudRuleUpdate(BaseModel):
    """Fraud rule update schema"""
    name: Optional[str] = None
    description: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    severity: Optional[str] = None
    risk_weight: Optional[Decimal] = None
    is_enabled: Optional[bool] = None


class FraudAlertResponse(BaseModel):
    """Fraud alert response schema"""
    id: int
    alert_id: str
    transaction_id: int
    alert_type: str
    severity: str
    risk_score: int
    confidence_score: Optional[Decimal]
    title: str
    description: Optional[str]
    detection_reasons: List[str]
    triggered_rules: Optional[List[str]]
    status: str
    assigned_to: Optional[int]
    priority: int
    escalated: bool
    alert_timestamp: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "alert_id": "ALERT20240115001",
                "transaction_id": 123,
                "alert_type": "rule_based",
                "severity": "high",
                "risk_score": 78,
                "confidence_score": 0.85,
                "title": "Suspicious Large Transaction",
                "description": "Transaction amount significantly exceeds normal patterns",
                "detection_reasons": [
                    "Amount exceeds $50,000 threshold",
                    "Transaction from new device",
                    "Unusual time of day"
                ],
                "triggered_rules": ["HIGH_AMOUNT_ALERT", "NEW_DEVICE_ALERT"],
                "status": "new",
                "assigned_to": None,
                "priority": 4,
                "escalated": False,
                "alert_timestamp": "2024-01-15T12:35:00",
                "created_at": "2024-01-15T12:35:00"
            }
        }


class FraudAlertUpdate(BaseModel):
    """Fraud alert update schema"""
    status: Optional[str] = None
    assigned_to: Optional[int] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    resolution_notes: Optional[str] = None


class FraudAlertAssignment(BaseModel):
    """Alert assignment schema"""
    analyst_id: int


class FraudAlertEscalation(BaseModel):
    """Alert escalation schema"""
    escalated_to_user_id: int
    reason: str = Field(..., min_length=1)


class FraudAlertStatusUpdate(BaseModel):
    """Alert status update schema"""
    status: str
    resolution_notes: Optional[str] = None


class FraudAlertListResponse(BaseModel):
    """Paginated alert list response"""
    items: List[FraudAlertResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class RiskAssessmentResponse(BaseModel):
    """Risk assessment response schema"""
    id: int
    transaction_id: int
    overall_risk_score: int
    risk_level: str
    ml_fraud_probability: Optional[Decimal]
    ml_anomaly_score: Optional[Decimal]
    rule_based_score: Optional[int]
    behavioral_score: Optional[int]
    velocity_score: Optional[int]
    risk_factors: List[Dict[str, Any]]
    protective_factors: Optional[List[Dict[str, Any]]]
    assessment_timestamp: datetime
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "transaction_id": 123,
                "overall_risk_score": 78,
                "risk_level": "high",
                "ml_fraud_probability": 0.75,
                "ml_anomaly_score": 0.82,
                "rule_based_score": 75,
                "behavioral_score": 65,
                "velocity_score": 80,
                "risk_factors": [
                    {
                        "factor": "high_amount",
                        "description": "Transaction amount exceeds normal range",
                        "severity": "high",
                        "contribution": 25
                    },
                    {
                        "factor": "new_device",
                        "description": "Transaction from previously unseen device",
                        "severity": "medium",
                        "contribution": 15
                    }
                ],
                "protective_factors": [
                    {
                        "factor": "verified_merchant",
                        "description": "Merchant is verified and trusted"
                    }
                ],
                "assessment_timestamp": "2024-01-15T12:35:00"
            }
        }
