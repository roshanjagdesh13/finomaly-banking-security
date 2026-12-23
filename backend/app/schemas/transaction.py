"""
Transaction Schemas
Pydantic models for transaction management
"""
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any
from pydantic import AliasChoices, BaseModel, Field, field_validator


class TransactionCreate(BaseModel):
    """Transaction creation request"""
    transaction_id: str = Field(..., min_length=1, max_length=100)
    sender_account_reference: Optional[str] = None
    receiver_account_reference: Optional[str] = None
    amount: Decimal = Field(..., gt=0, max_digits=15, decimal_places=2)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    transaction_type: str = Field(..., max_length=50)
    description: Optional[str] = None
    
    # Optional fields
    channel: Optional[str] = None
    payment_method: Optional[str] = None
    merchant_id: Optional[str] = None
    merchant_name: Optional[str] = None
    merchant_category: Optional[str] = None
    merchant_country: Optional[str] = None
    
    device_id: Optional[str] = None
    device_type: Optional[str] = None
    ip_address: Optional[str] = None
    
    transaction_country: Optional[str] = None
    transaction_city: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    
    metadata: Optional[Dict[str, Any]] = None
    idempotency_key: Optional[str] = None
    
    @field_validator('transaction_type')
    @classmethod
    def validate_transaction_type(cls, v: str) -> str:
        """Validate transaction type"""
        valid_types = [
            'transfer', 'withdrawal', 'deposit', 'payment',
            'card_payment', 'online_payment', 'atm_withdrawal',
            'mobile_payment', 'international_transfer'
        ]
        if v.lower() not in valid_types:
            raise ValueError(f'Transaction type must be one of: {", ".join(valid_types)}')
        return v.lower()
    
    class Config:
        json_schema_extra = {
            "example": {
                "transaction_id": "TXN20240115123456",
                "sender_account_reference": "ACC001",
                "receiver_account_reference": "ACC002",
                "amount": 5000.00,
                "currency": "USD",
                "transaction_type": "transfer",
                "description": "Payment for invoice #12345",
                "channel": "online",
                "payment_method": "bank_transfer",
                "device_id": "device_12345",
                "ip_address": "192.168.1.100",
                "transaction_country": "USA",
                "transaction_city": "New York"
            }
        }


class TransactionResponse(BaseModel):
    """Transaction response schema"""
    id: int
    transaction_id: str
    amount: Decimal
    currency: str
    transaction_type: str
    status: str
    risk_score: int
    risk_level: str
    is_suspicious: bool
    fraud_checked: bool = False
    transaction_timestamp: datetime
    created_at: datetime
    
    # Optional fields
    description: Optional[str] = None
    channel: Optional[str] = None
    merchant_name: Optional[str] = None
    transaction_country: Optional[str] = None
    transaction_city: Optional[str] = None
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "transaction_id": "TXN20240115123456",
                "amount": 5000.00,
                "currency": "USD",
                "transaction_type": "transfer",
                "status": "completed",
                "risk_score": 35,
                "risk_level": "moderate",
                "is_suspicious": False,
                "transaction_timestamp": "2024-01-15T12:34:56",
                "created_at": "2024-01-15T12:34:56"
            }
        }


class TransactionDetailResponse(TransactionResponse):
    """Detailed transaction response"""
    external_reference: Optional[str]
    sender_account_id: Optional[int]
    receiver_account_id: Optional[int]
    payment_method: Optional[str]
    merchant_id: Optional[str]
    merchant_category: Optional[str]
    merchant_country: Optional[str]
    device_id: Optional[str]
    device_type: Optional[str]
    ip_address: Optional[str]
    latitude: Optional[Decimal]
    longitude: Optional[Decimal]
    is_fraud: Optional[bool]
    fraud_checked_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]] = Field(validation_alias=AliasChoices("metadata_json", "metadata"))
class TransactionListResponse(BaseModel):
    """Paginated transaction list response"""
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 1500,
                "page": 1,
                "page_size": 20,
                "total_pages": 75
            }
        }


class TransactionFilterParams(BaseModel):
    """Transaction filter parameters"""
    transaction_type: Optional[str] = None
    risk_level: Optional[str] = None
    status: Optional[str] = None
    is_suspicious: Optional[bool] = None
    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    country: Optional[str] = None
    channel: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: str = Field(default="created_at")
    sort_order: str = Field(default="desc")
    
    @field_validator('sort_order')
    @classmethod
    def validate_sort_order(cls, v: str) -> str:
        if v.lower() not in ['asc', 'desc']:
            raise ValueError('sort_order must be "asc" or "desc"')
        return v.lower()
