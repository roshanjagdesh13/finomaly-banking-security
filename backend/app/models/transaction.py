"""
Transaction Models
Represents banking transactions and their features
"""
from decimal import Decimal
from sqlalchemy import (
    Column, String, Integer, ForeignKey, DateTime, Numeric, Text, Boolean, JSON
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class Transaction(BaseModel):
    """
    Transaction model representing banking transactions
    Core entity for fraud detection analysis
    """
    __tablename__ = 'transactions'
    
    # Transaction identification
    transaction_id = Column(String(100), unique=True, nullable=False, index=True)
    external_reference = Column(String(100), nullable=True, index=True)
    
    # Account relationships
    sender_account_id = Column(
        Integer,
        ForeignKey('accounts.id', ondelete='SET NULL'),
        nullable=True,
        index=True
    )
    receiver_account_id = Column(
        Integer,
        ForeignKey('accounts.id', ondelete='SET NULL'),
        nullable=True,
        index=True
    )
    
    # Transaction details
    amount = Column(Numeric(15, 2), nullable=False)
    currency = Column(String(3), default='USD', nullable=False)
    transaction_type = Column(String(50), nullable=False, index=True)
    # Types: transfer, withdrawal, deposit, payment, card_payment, online_payment
    
    # Transaction metadata
    description = Column(Text, nullable=True)
    transaction_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    processed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Payment channel information
    channel = Column(String(50), nullable=True)  # atm, pos, online, mobile, branch
    payment_method = Column(String(50), nullable=True)  # card, transfer, cash
    
    # Merchant information (if applicable)
    merchant_id = Column(String(100), nullable=True, index=True)
    merchant_name = Column(String(255), nullable=True)
    merchant_category = Column(String(100), nullable=True)
    merchant_country = Column(String(3), nullable=True)
    
    # Device and location information
    device_id = Column(String(100), nullable=True, index=True)
    device_type = Column(String(50), nullable=True)  # mobile, desktop, atm, pos
    ip_address = Column(String(45), nullable=True)
    
    # Geographic information
    transaction_country = Column(String(3), nullable=True)
    transaction_city = Column(String(100), nullable=True)
    latitude = Column(Numeric(10, 8), nullable=True)
    longitude = Column(Numeric(11, 8), nullable=True)
    
    # Transaction status
    status = Column(String(50), default='completed', nullable=False, index=True)
    # Status: pending, completed, failed, cancelled, reversed
    
    # Risk assessment
    risk_score = Column(Integer, default=0, nullable=False, index=True)
    risk_level = Column(String(20), default='low', nullable=False, index=True)
    # Levels: low, moderate, high, critical
    
    is_suspicious = Column(Boolean, default=False, nullable=False, index=True)
    is_fraud = Column(Boolean, nullable=True)  # Confirmed fraud (can be null if unknown)
    
    # Fraud detection metadata
    fraud_checked = Column(Boolean, default=False, nullable=False)
    fraud_checked_at = Column(DateTime, nullable=True)
    
    # Additional metadata (flexible JSON field)
    metadata_json = Column("metadata", JSON, nullable=True)
    
    # Idempotency
    idempotency_key = Column(String(100), unique=True, nullable=True, index=True)
    
    # Relationships
    sender_account = relationship(
        "Account",
        back_populates="transactions_from",
        foreign_keys=[sender_account_id]
    )
    
    receiver_account = relationship(
        "Account",
        back_populates="transactions_to",
        foreign_keys=[receiver_account_id]
    )
    
    features = relationship(
        "TransactionFeature",
        back_populates="transaction",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    fraud_alerts = relationship(
        "FraudAlert",
        back_populates="transaction",
        cascade="all, delete-orphan"
    )
    
    risk_assessments = relationship(
        "RiskAssessment",
        back_populates="transaction",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Transaction {self.transaction_id} ${self.amount}>"
    
    @property
    def is_high_risk(self) -> bool:
        """Check if transaction is high or critical risk"""
        return self.risk_level in ('high', 'critical')
    
    @property
    def is_cross_border(self) -> bool:
        """Check if transaction crosses borders"""
        if not self.sender_account or not self.transaction_country:
            return False
        # Would need to check sender's country vs transaction country
        return False  # Simplified for now


class TransactionFeature(BaseModel):
    """
    Engineered features for ML fraud detection
    Stores computed features used by machine learning models
    """
    __tablename__ = 'transaction_features'
    
    transaction_id = Column(
        Integer,
        ForeignKey('transactions.id', ondelete='CASCADE'),
        unique=True,
        nullable=False,
        index=True
    )
    
    # Temporal features
    hour_of_day = Column(Integer, nullable=True)
    day_of_week = Column(Integer, nullable=True)
    is_weekend = Column(Boolean, nullable=True)
    is_night_transaction = Column(Boolean, nullable=True)
    
    # Amount-based features
    amount_normalized = Column(Numeric(10, 6), nullable=True)
    amount_deviation_from_avg = Column(Numeric(10, 2), nullable=True)
    amount_percentile = Column(Numeric(5, 2), nullable=True)
    
    # Velocity features
    transactions_last_hour = Column(Integer, default=0, nullable=True)
    transactions_last_day = Column(Integer, default=0, nullable=True)
    transactions_last_week = Column(Integer, default=0, nullable=True)
    
    amount_last_hour = Column(Numeric(15, 2), default=0.00, nullable=True)
    amount_last_day = Column(Numeric(15, 2), default=0.00, nullable=True)
    
    # Historical patterns
    avg_transaction_amount = Column(Numeric(15, 2), nullable=True)
    median_transaction_amount = Column(Numeric(15, 2), nullable=True)
    max_transaction_amount = Column(Numeric(15, 2), nullable=True)
    std_transaction_amount = Column(Numeric(15, 2), nullable=True)
    
    # Account age and activity
    days_since_account_opening = Column(Integer, nullable=True)
    days_since_last_transaction = Column(Integer, nullable=True)
    total_transaction_count = Column(Integer, default=0, nullable=True)
    
    # Behavioral features
    is_new_merchant = Column(Boolean, nullable=True)
    is_new_device = Column(Boolean, nullable=True)
    is_new_location = Column(Boolean, nullable=True)
    is_unusual_time = Column(Boolean, nullable=True)
    
    # Geographic features
    distance_from_last_transaction_km = Column(Numeric(10, 2), nullable=True)
    is_foreign_transaction = Column(Boolean, nullable=True)
    
    # Device features
    device_trust_score = Column(Numeric(5, 2), nullable=True)
    transactions_from_device = Column(Integer, default=0, nullable=True)
    
    # Additional ML features (JSON for flexibility)
    additional_features = Column(JSON, nullable=True)
    
    # Feature computation metadata
    feature_version = Column(String(20), nullable=True)
    computed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="features")
    
    def __repr__(self) -> str:
        return f"<TransactionFeature txn_id={self.transaction_id}>"
