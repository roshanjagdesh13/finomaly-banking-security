"""
User Repository
Database operations for users, roles, and permissions
"""
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import User, Role, Permission
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for user operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(User, db)
    
    async def get(self, id: int) -> Optional[User]:
        """Get user by ID with roles loaded"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.id == id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email with roles loaded"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username with roles loaded"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.username == username)
        )
        return result.scalar_one_or_none()
    
    async def increment_failed_login(self, user_id: int) -> None:
        """Increment failed login attempts"""
        user = await self.get(user_id)
        if user:
            user.failed_login_attempts += 1
            await self.db.flush()
    
    async def reset_failed_login(self, user_id: int) -> None:
        """Reset failed login attempts"""
        await self.update(user_id, failed_login_attempts=0)


class RoleRepository(BaseRepository[Role]):
    """Repository for role operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Role, db)
    
    async def get_by_name(self, name: str) -> Optional[Role]:
        """Get role by name"""
        return await self.get_by(name=name)
    
    async def get_with_permissions(self, role_id: int) -> Optional[Role]:
        """Get role with permissions loaded"""
        result = await self.db.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.id == role_id)
        )
        return result.scalar_one_or_none()


class PermissionRepository(BaseRepository[Permission]):
    """Repository for permission operations"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(Permission, db)
    
    async def get_by_name(self, name: str) -> Optional[Permission]:
        """Get permission by name"""
        return await self.get_by(name=name)
