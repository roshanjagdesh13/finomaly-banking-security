"""
Transaction Service
Business logic for transaction processing
"""
import hashlib
import uuid
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.transaction import Transaction
from app.models.fraud import FraudAlert, RiskAssessment
from app.repositories.transaction import TransactionRepository, TransactionFeatureRepository
from app.repositories.account import AccountRepository
from app.schemas.transaction import TransactionCreate, TransactionFilterParams
from app.core.config import settings


class TransactionService:
    """
    Transaction processing service
    Handles transaction validation, creation, and management
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.transaction_repo = TransactionRepository(db)
        self.account_repo = AccountRepository(db)
        self.feature_repo = TransactionFeatureRepository(db)
    
    async def create_transaction(
        self,
        transaction_data: TransactionCreate,
        user_id: Optional[int] = None
    ) -> Transaction:
        """
        Create a new transaction with validation and idempotency
        
        Args:
            transaction_data: Transaction creation data
            user_id: ID of user creating transaction (optional)
            
        Returns:
            Created transaction
            
        Raises:
            HTTPException: If validation fails or duplicate detected
        """
        # Check idempotency
        if transaction_data.idempotency_key:
            existing = await self._check_idempotency(transaction_data.idempotency_key)
            if existing:
                return existing
        
        # Check for duplicate transaction ID
        existing_txn = await self.transaction_repo.get_by_transaction_id(
            transaction_data.transaction_id
        )
        if existing_txn:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Transaction with ID {transaction_data.transaction_id} already exists"
            )
        
        # Validate and get accounts
        sender_account = None
        receiver_account = None
        
        if transaction_data.sender_account_reference:
            sender_account = await self.account_repo.get_by_account_reference(
                transaction_data.sender_account_reference
            )
            if not sender_account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Sender account {transaction_data.sender_account_reference} not found"
                )
            
            # Check account status
            if sender_account.status != "active":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Sender account is not active"
                )
        
        if transaction_data.receiver_account_reference:
            receiver_account = await self.account_repo.get_by_account_reference(
                transaction_data.receiver_account_reference
            )
            if not receiver_account:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Receiver account {transaction_data.receiver_account_reference} not found"
                )
        
        # Validate transaction amount
        if transaction_data.amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Transaction amount must be greater than zero"
            )
        
        # Check daily limits (if applicable)
        if sender_account and sender_account.daily_transaction_limit:
            await self._check_daily_limit(sender_account.id, transaction_data.amount)
        
        # Create transaction
        transaction = await self.transaction_repo.create(
            transaction_id=transaction_data.transaction_id,
            external_reference=transaction_data.transaction_id,  # Can be different
            sender_account_id=sender_account.id if sender_account else None,
            receiver_account_id=receiver_account.id if receiver_account else None,
            amount=transaction_data.amount,
            currency=transaction_data.currency,
            transaction_type=transaction_data.transaction_type,
            description=transaction_data.description,
            channel=transaction_data.channel,
            payment_method=transaction_data.payment_method,
            merchant_id=transaction_data.merchant_id,
            merchant_name=transaction_data.merchant_name,
            merchant_category=transaction_data.merchant_category,
            merchant_country=transaction_data.merchant_country,
            device_id=transaction_data.device_id,
            device_type=transaction_data.device_type,
            ip_address=transaction_data.ip_address,
            transaction_country=transaction_data.transaction_country,
            transaction_city=transaction_data.transaction_city,
            latitude=transaction_data.latitude,
            longitude=transaction_data.longitude,
            transaction_timestamp=datetime.utcnow(),
            status="completed",
            metadata_json=transaction_data.metadata,
            idempotency_key=transaction_data.idempotency_key
        )
        
        self._apply_amount_policy(transaction)
        
        await self.db.commit()
        await self.db.refresh(transaction)
        
        return transaction
    
    async def get_transaction(self, transaction_id: int) -> Optional[Transaction]:
        """Get transaction by ID"""
        transaction = await self.transaction_repo.get(transaction_id)
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        return transaction
    
    async def get_transaction_by_reference(self, transaction_id: str) -> Optional[Transaction]:
        """Get transaction by transaction ID"""
        transaction = await self.transaction_repo.get_by_transaction_id(transaction_id)
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        return transaction
    
    async def get_transactions(
        self,
        filters: TransactionFilterParams
    ) -> Tuple[List[Transaction], int]:
        """
        Get paginated transactions with filtering
        
        Returns:
            Tuple of (transactions, total_count)
        """
        filter_dict = {
            "transaction_type": filters.transaction_type,
            "risk_level": filters.risk_level,
            "status": filters.status,
            "is_suspicious": filters.is_suspicious,
            "min_amount": filters.min_amount,
            "max_amount": filters.max_amount,
            "start_date": filters.start_date,
            "end_date": filters.end_date,
            "country": filters.country,
            "channel": filters.channel,
        }
        
        # Remove None values
        filter_dict = {k: v for k, v in filter_dict.items() if v is not None}
        
        transactions, total = await self.transaction_repo.get_transactions_paginated(
            page=filters.page,
            page_size=filters.page_size,
            filters=filter_dict,
            sort_by=filters.sort_by,
            sort_order=filters.sort_order
        )
        
        return transactions, total
    
    async def get_account_transactions(
        self,
        account_id: int,
        limit: int = 100
    ) -> List[Transaction]:
        """Get transactions for an account"""
        return await self.transaction_repo.get_account_transactions(
            account_id=account_id,
            limit=limit
        )
    
    async def _check_idempotency(self, idempotency_key: str) -> Optional[Transaction]:
        """Check if transaction with idempotency key already exists"""
        existing = await self.transaction_repo.get_by_idempotency_key(idempotency_key)
        return existing
    
    def _apply_amount_policy(self, transaction: Transaction) -> None:
        """Persist an explainable rule result in the same unit of work as ingestion."""
        threshold = settings.REVIEW_AMOUNT_THRESHOLD
        currency = settings.REVIEW_AMOUNT_CURRENCY
        if not settings.RULES_ENGINE_ENABLED or threshold is None or transaction.currency.upper() != currency:
            return
        triggered = transaction.amount >= threshold
        score = settings.RISK_THRESHOLD_HIGH if triggered else 0
        level = "high" if triggered else "low"
        checked_at = datetime.utcnow()
        version = "amount-threshold-v1"
        reason = f"Amount meets or exceeds the configured {currency} {threshold:.2f} review threshold."
        transaction.risk_score = score
        transaction.risk_level = level
        transaction.is_suspicious = triggered
        transaction.fraud_checked = True
        transaction.fraud_checked_at = checked_at
        self.db.add(RiskAssessment(
            transaction_id=transaction.id,
            overall_risk_score=score,
            risk_level=level,
            rule_based_score=score,
            risk_factors=[reason] if triggered else [],
            score_components={
                "policy": version, "currency": currency, "threshold": str(threshold),
                "amount": str(transaction.amount), "matched": triggered,
            },
            assessment_timestamp=checked_at,
            assessment_version=version,
        ))
        if triggered:
            self.db.add(FraudAlert(
                alert_id=f"FA-{uuid.uuid4().hex}",
                transaction_id=transaction.id,
                alert_type="rule_based",
                severity=level,
                risk_score=score,
                title="Amount threshold exceeded",
                description=reason,
                detection_reasons=[reason],
                triggered_rules=[version],
                alert_timestamp=checked_at,
            ))

    async def _check_daily_limit(
        self,
        account_id: int,
        amount: Decimal
    ) -> None:
        """Check if transaction would exceed daily limit"""
        # Get today's transactions
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        stats = await self.transaction_repo.get_transaction_statistics(
            account_id=account_id,
            days_back=1
        )
        
        account = await self.account_repo.get(account_id)
        if account and account.daily_transaction_limit:
            total_today = stats["total_amount"]
            if total_today + amount > account.daily_transaction_limit:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Transaction would exceed daily limit"
                )
    
    async def update_transaction_risk(
        self,
        transaction_id: int,
        risk_score: int,
        risk_level: str,
        is_suspicious: bool
    ) -> Transaction:
        """Update transaction risk assessment"""
        transaction = await self.transaction_repo.update(
            transaction_id,
            risk_score=risk_score,
            risk_level=risk_level,
            is_suspicious=is_suspicious,
            fraud_checked=True,
            fraud_checked_at=datetime.utcnow()
        )
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        
        await self.db.commit()
        return transaction
    
    async def mark_as_fraud(
        self,
        transaction_id: int,
        is_fraud: bool
    ) -> Transaction:
        """Mark transaction as confirmed fraud or false positive"""
        transaction = await self.transaction_repo.update(
            transaction_id,
            is_fraud=is_fraud
        )
        
        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found"
            )
        
        await self.db.commit()
        return transaction
