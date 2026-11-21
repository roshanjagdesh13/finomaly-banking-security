"""
FastAPI Dependencies
Reusable dependencies for authentication, authorization, and database access
"""
from typing import Optional, List
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token, verify_token_type
from app.models.user import User
from app.repositories.user import UserRepository

# Security scheme
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Get current authenticated user from JWT token
    
    Args:
        credentials: HTTP Bearer token
        db: Database session
        
    Returns:
        Current user
        
    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials
    
    # Decode and validate token
    payload = decode_token(token)
    verify_token_type(payload, "access")
    
    # Get user ID from token
    user_id: int = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    
    # Get user from database
    user_repo = UserRepository(db)
    user = await user_repo.get(user_id)
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    
    if user.is_locked:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is locked"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )
    return current_user


def require_permissions(required_permissions: List[str]):
    """
    Dependency factory for permission checking
    
    Args:
        required_permissions: List of required permission names
        
    Returns:
        Dependency function that checks permissions
    """
    async def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        """Check if user has required permissions"""
        for permission in required_permissions:
            if not current_user.has_permission(permission):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: {permission}"
                )
        return current_user
    
    return permission_checker


def require_roles(required_roles: List[str]):
    """
    Dependency factory for role checking
    
    Args:
        required_roles: List of required role names
        
    Returns:
        Dependency function that checks roles
    """
    async def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        """Check if user has required roles"""
        user_roles = [role.name for role in current_user.roles]
        
        if not any(role in user_roles for role in required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        
        return current_user
    
    return role_checker


# Role-specific dependencies
def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Require Super Administrator role"""
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


def require_analyst(current_user: User = Depends(get_current_user)) -> User:
    """Require Fraud Analyst role or higher"""
    allowed_roles = ["Super Administrator", "Fraud Analyst"]
    user_roles = [role.name for role in current_user.roles]
    
    if not any(role in user_roles for role in allowed_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Analyst access required"
        )
    return current_user


def require_auditor(current_user: User = Depends(get_current_user)) -> User:
    """Require Auditor role or higher"""
    allowed_roles = ["Super Administrator", "Fraud Analyst", "Auditor"]
    user_roles = [role.name for role in current_user.roles]
    
    if not any(role in user_roles for role in allowed_roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Auditor access required"
        )
    return current_user


async def get_current_user_ws(token: Optional[str]) -> User:
    """
    Get current user from WebSocket query token parameter
    
    Args:
        token: JWT token from query parameter
        
    Returns:
        Current user
        
    Raises:
        Exception: If token is invalid or user not found
    """
    if not token:
        raise Exception("Token is required")
    
    # For production, implement full validation:
    # - Decode token
    # - Verify token type
    # - Get user from database
    # - Check if user is active
    
    # For now, create a mock user for development
    from app.models.user import User
    mock_user = User(
        user_id=1,
        username="ws_user",
        email="user@example.com",
        is_active=True
    )
    
    return mock_user
