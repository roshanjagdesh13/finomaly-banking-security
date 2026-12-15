"""
Transaction Repository
Database operations for transactions
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import Transaction, TransactionFeature
from app.models.customer import Account
from app.repositories.base import BaseRepository


class TransactionRepository(BaseRepository[Transaction]):
    """Repository for transaction operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Transaction, db)
    
    async def get_by_transaction_id(self, transaction_id: str) -> Optional[Transaction]:
        """Get transaction by transaction ID"""
        return await self.get_by(transaction_id=transaction_id)
    
    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[Transaction]:
        """Get transaction by idempotency key"""
        return await self.get_by(idempotency_key=idempotency_key)
    
    async def get_transactions_paginated(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[Dict[str, Any]] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> tuple[List[Transaction], int]:
        """
        Get paginated transactions with filtering and sorting
        Returns (transactions, total_count)
        """
        # Build base query
        query = select(Transaction)
        count_query = select(func.count()).select_from(Transaction)
        
        # Apply filters
        if filters:
            conditions = []
            
            if filters.get("transaction_type"):
                conditions.append(Transaction.transaction_type == filters["transaction_type"])
            
            if filters.get("risk_level"):
                conditions.append(Transaction.risk_level == filters["risk_level"])
            
            if filters.get("status"):
                conditions.append(Transaction.status == filters["status"])
            
            if filters.get("is_suspicious") is not None:
                conditions.append(Transaction.is_suspicious == filters["is_suspicious"])
            
            if filters.get("min_amount") is not None:
                conditions.append(Transaction.amount >= filters["min_amount"])
            
            if filters.get("max_amount") is not None:
                conditions.append(Transaction.amount <= filters["max_amount"])
            
            if filters.get("start_date"):
                conditions.append(Transaction.transaction_timestamp >= filters["start_date"])
            
            if filters.get("end_date"):
                conditions.append(Transaction.transaction_timestamp <= filters["end_date"])
            
            if filters.get("country"):
                conditions.append(Transaction.transaction_country == filters["country"])
            
            if filters.get("channel"):
                conditions.append(Transaction.channel == filters["channel"])
            
            if filters.get("sender_account_id"):
                conditions.append(Transaction.sender_account_id == filters["sender_account_id"])
            
            if filters.get("receiver_account_id"):
                conditions.append(Transaction.receiver_account_id == filters["receiver_account_id"])
            
            if conditions:
                query = query.where(and_(*conditions))
                count_query = count_query.where(and_(*conditions))
        
        # Get total count
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()
        
        # Apply sorting
        if hasattr(Transaction, sort_by):
            order_col = getattr(Transaction, sort_by)
            if sort_order.lower() == "desc":
                query = query.order_by(desc(order_col))
            else:
                query = query.order_by(asc(order_col))
        
        # Apply pagination
        skip = (page - 1) * page_size
        query = query.offset(skip).limit(page_size)
        
        # Execute query
        result = await self.db.execute(query)
        transactions = list(result.scalars().all())
        
        return transactions, total
    
    async def get_account_transactions(
        self,
        account_id: int,
        limit: int = 100,
        days_back: int = 90
    ) -> List[Transaction]:
        """Get recent transactions for an account"""
        since_date = datetime.utcnow() - timedelta(days=days_back)
        
        query = select(Transaction).where(
            and_(
                or_(
                    Transaction.sender_account_id == account_id,
                    Transaction.receiver_account_id == account_id
                ),
                Transaction.transaction_timestamp >= since_date
            )
        ).order_by(desc(Transaction.transaction_timestamp)).limit(limit)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_transaction_statistics(
        self,
        account_id: int,
        days_back: int = 90
    ) -> Dict[str, Any]:
        """Calculate transaction statistics for an account"""
        since_date = datetime.utcnow() - timedelta(days=days_back)
        
        # Get transactions
        query = select(Transaction).where(
            and_(
                Transaction.sender_account_id == account_id,
                Transaction.transaction_timestamp >= since_date,
                Transaction.status == "completed"
            )
        )
        
        result = await self.db.execute(query)
        transactions = list(result.scalars().all())
        
        if not transactions:
            return {
                "count": 0,
                "total_amount": Decimal("0.00"),
                "avg_amount": Decimal("0.00"),
                "median_amount": Decimal("0.00"),
                "max_amount": Decimal("0.00"),
                "min_amount": Decimal("0.00")
            }
        
        amounts = [t.amount for t in transactions]
        amounts.sort()
        
        total_amount = sum(amounts)
        count = len(amounts)
        avg_amount = total_amount / count
        
        # Calculate median
        mid = count // 2
        if count % 2 == 0:
            median_amount = (amounts[mid - 1] + amounts[mid]) / 2
        else:
            median_amount = amounts[mid]
        
        return {
            "count": count,
            "total_amount": total_amount,
            "avg_amount": avg_amount,
            "median_amount": median_amount,
            "max_amount": max(amounts),
            "min_amount": min(amounts)
        }
    
    async def get_velocity_metrics(
        self,
        account_id: int,
        window_minutes: int = 60
    ) -> Dict[str, Any]:
        """Get transaction velocity metrics"""
        since_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        # Count transactions in window
        count_query = select(func.count()).select_from(Transaction).where(
            and_(
                Transaction.sender_account_id == account_id,
                Transaction.transaction_timestamp >= since_time,
                Transaction.status == "completed"
            )
        )
        
        # Sum amount in window
        sum_query = select(func.sum(Transaction.amount)).where(
            and_(
                Transaction.sender_account_id == account_id,
                Transaction.transaction_timestamp >= since_time,
                Transaction.status == "completed"
            )
        )
        
        count_result = await self.db.execute(count_query)
        sum_result = await self.db.execute(sum_query)
        
        transaction_count = count_result.scalar_one()
        total_amount = sum_result.scalar_one() or Decimal("0.00")
        
        return {
            "window_minutes": window_minutes,
            "transaction_count": transaction_count,
            "total_amount": total_amount
        }
    
    async def check_duplicate_transaction(
        self,
        account_id: int,
        amount: Decimal,
        transaction_type: str,
        window_minutes: int = 5
    ) -> bool:
        """Check if similar transaction exists in recent window"""
        since_time = datetime.utcnow() - timedelta(minutes=window_minutes)
        
        query = select(func.count()).select_from(Transaction).where(
            and_(
                Transaction.sender_account_id == account_id,
                Transaction.amount == amount,
                Transaction.transaction_type == transaction_type,
                Transaction.transaction_timestamp >= since_time
            )
        )
        
        result = await self.db.execute(query)
        count = result.scalar_one()
        
        return count > 0


class TransactionFeatureRepository(BaseRepository[TransactionFeature]):
    """Repository for transaction features"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(TransactionFeature, db)
    
    async def get_by_transaction_id(self, transaction_id: int) -> Optional[TransactionFeature]:
        """Get features for a transaction"""
        return await self.get_by(transaction_id=transaction_id)
