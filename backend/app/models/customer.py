"""
Customer and Account Models
Represents bank customers and their accounts
"""
from sqlalchemy import Column, String, Boolean, Integer, ForeignKey, DateTime, Text, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime

from app.models.base import BaseModel


class Customer(BaseModel):
    """
    Customer model representing bank customers
    Contains customer information and behavioral patterns
    """
    __tablename__ = 'customers'
    
    # Customer identification
    customer_reference = Column(String(100), unique=True, nullable=False, index=True)
    
    # Personal information (minimal for privacy)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=True, index=True)
    phone = Column(String(20), nullable=True)
    
    # Customer status
    status = Column(String(50), default='active', nullable=False)  # active, suspended, closed
    kyc_verified = Column(Boolean, default=False, nullable=False)
    risk_rating = Column(String(20), default='low', nullable=False)  # low, medium, high
    
    # Registration information
    registration_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    registration_channel = Column(String(50), nullable=True)  # online, branch, mobile
    
    # Geographic information
    country_code = Column(String(3), nullable=True)
    city = Column(String(100), nullable=True)
    
    # Behavioral flags
    is_flagged = Column(Boolean, default=False, nullable=False)
    flag_reason = Column(Text, nullable=True)
    flagged_at = Column(DateTime, nullable=True)
    
    # Relationships
    accounts = relationship(
        "Account",
        back_populates="customer",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Customer {self.customer_reference}>"
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Account(BaseModel):
    """
    Bank Account model
    Represents customer accounts that perform transactions
    """
    __tablename__ = 'accounts'
    
    # Account identification
    account_number = Column(String(50), unique=True, nullable=False, index=True)
    account_reference = Column(String(100), unique=True, nullable=False, index=True)
    
    # Customer relationship
    customer_id = Column(Integer, ForeignKey('customers.id', ondelete='CASCADE'), nullable=False)
    
    # Account details
    account_type = Column(String(50), nullable=False)  # checking, savings, credit
    currency = Column(String(3), default='USD', nullable=False)
    status = Column(String(50), default='active', nullable=False)  # active, frozen, closed
    
    # Balance information (for reference)
    current_balance = Column(Numeric(15, 2), default=0.00, nullable=False)
    available_balance = Column(Numeric(15, 2), default=0.00, nullable=False)
    
    # Account dates
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    closed_at = Column(DateTime, nullable=True)
    last_transaction_at = Column(DateTime, nullable=True)
    
    # Risk indicators
    is_monitored = Column(Boolean, default=False, nullable=False)
    monitoring_reason = Column(Text, nullable=True)
    risk_score = Column(Integer, default=0, nullable=False)
    
    # Transaction limits
    daily_transaction_limit = Column(Numeric(15, 2), nullable=True)
    monthly_transaction_limit = Column(Numeric(15, 2), nullable=True)
    
    # Relationships
    customer = relationship("Customer", back_populates="accounts")
    
    transactions_from = relationship(
        "Transaction",
        back_populates="sender_account",
        foreign_keys="Transaction.sender_account_id",
        cascade="all, delete-orphan"
    )
    
    transactions_to = relationship(
        "Transaction",
        back_populates="receiver_account",
        foreign_keys="Transaction.receiver_account_id"
    )
    
    def __repr__(self) -> str:
        return f"<Account {self.account_reference}>"
    
    @property
    def masked_account_number(self) -> str:
        """Return masked account number for security"""
        if len(self.account_number) > 4:
            return f"****{self.account_number[-4:]}"
        return "****"
