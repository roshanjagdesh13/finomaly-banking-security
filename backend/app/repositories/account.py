"""
Account Repository
Database operations for accounts and customers
"""
from typing import Optional, List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.customer import Account, Customer
from app.repositories.base import BaseRepository


class AccountRepository(BaseRepository[Account]):
    """Repository for account operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Account, db)
    
    async def get_by_account_number(self, account_number: str) -> Optional[Account]:
        """Get account by account number"""
        return await self.get_by(account_number=account_number)
    
    async def get_by_account_reference(self, account_reference: str) -> Optional[Account]:
        """Get account by account reference"""
        result = await self.db.execute(
            select(Account)
            .options(selectinload(Account.customer))
            .where(Account.account_reference == account_reference)
        )
        return result.scalar_one_or_none()
    
    async def get_customer_accounts(self, customer_id: int) -> List[Account]:
        """Get all accounts for a customer"""
        result = await self.db.execute(
            select(Account)
            .where(Account.customer_id == customer_id)
            .where(Account.status == "active")
        )
        return list(result.scalars().all())
    
    async def get_active_accounts(self, limit: int = 1000) -> List[Account]:
        """Get active accounts"""
        return await self.get_all(limit=limit, status="active")


class CustomerRepository(BaseRepository[Customer]):
    """Repository for customer operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Customer, db)
    
    async def get_by_customer_reference(self, customer_reference: str) -> Optional[Customer]:
        """Get customer by reference"""
        result = await self.db.execute(
            select(Customer)
            .options(selectinload(Customer.accounts))
            .where(Customer.customer_reference == customer_reference)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[Customer]:
        """Get customer by email"""
        return await self.get_by(email=email)
