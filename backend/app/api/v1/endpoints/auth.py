"""
Authentication API Endpoints
User authentication, registration, and token management
"""
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    validate_password_strength,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type
)
from app.core.dependencies import get_current_user
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import (
    UserLogin,
    TokenResponse,
    UserResponse,
    PasswordChange
)
from app.schemas.common import MessageResponse

router = APIRouter()


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User Login",
    description="Authenticate user and get access tokens"
)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """
    User login with email and password
    
    Returns JWT access token and refresh token
    """
    user_repo = UserRepository(db)
    
    # Get user by email
    user = await user_repo.get_by_email(credentials.email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Check if account is locked
    if user.is_locked and user.locked_until:
        if datetime.utcnow() < user.locked_until:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is locked. Please try again later."
            )
        else:
            # Unlock account
            await user_repo.update(
                user.id,
                is_locked=False,
                locked_until=None,
                failed_login_attempts=0
            )
            await db.commit()
    
    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        # Increment failed attempts
        await user_repo.increment_failed_login(user.id)
        
        # Lock account if too many failures
        if user.failed_login_attempts + 1 >= settings.MAX_LOGIN_ATTEMPTS:
            lockout_until = datetime.utcnow() + timedelta(
                minutes=settings.ACCOUNT_LOCKOUT_DURATION_MINUTES
            )
            await user_repo.update(
                user.id,
                is_locked=True,
                locked_until=lockout_until
            )
            await db.commit()
            
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account locked due to too many failed login attempts"
            )
        
        await db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Reset failed attempts on successful login
    await user_repo.update(
        user.id,
        failed_login_attempts=0,
        last_login_at=datetime.utcnow()
    )
    await db.commit()
    
    # Generate tokens
    token_data = {
        "sub": user.id,
        "email": user.email,
        "username": user.username
    }
    
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Token",
    description="Get new access token using refresh token"
)
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token
    
    Provide refresh token to get a new access token
    """
    # Decode and validate refresh token
    try:
        payload = decode_token(refresh_token)
        verify_token_type(payload, "refresh")
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    # Get user
    user_repo = UserRepository(db)
    user = await user_repo.get(user_id)
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Generate new tokens
    token_data = {
        "sub": user.id,
        "email": user.email,
        "username": user.username
    }
    
    new_access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="User Logout",
    description="Logout current user and invalidate tokens"
)
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user
    
    In a production system, this would revoke the refresh token
    """
    # In production, revoke refresh token from database
    # For now, just return success
    return MessageResponse(
        message="Successfully logged out",
        detail="Tokens should be removed from client storage"
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Current User",
    description="Get information about the currently authenticated user"
)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current user information
    
    Returns user profile including roles and permissions
    """
    return UserResponse.model_validate(current_user)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change Password",
    description="Change password for current user"
)
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Change user password
    
    Requires current password for verification
    """
    # Verify current password
    if not verify_password(password_data.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password"
        )
    
    # Validate new password strength
    is_valid, error_message = validate_password_strength(password_data.new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_message
        )
    
    # Update password
    user_repo = UserRepository(db)
    await user_repo.update(
        current_user.id,
        hashed_password=get_password_hash(password_data.new_password),
        password_changed_at=datetime.utcnow()
    )
    await db.commit()
    
    return MessageResponse(
        message="Password changed successfully",
        detail="Please login again with your new password"
    )
