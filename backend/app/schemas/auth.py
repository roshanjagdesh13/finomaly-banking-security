"""
Authentication Schemas
Pydantic models for authentication and user management
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserLogin(BaseModel):
    """User login request schema"""
    email: EmailStr
    password: str = Field(..., min_length=1)
    remember_me: bool = False
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "analyst@bankshield.ai",
                "password": "SecurePass123!",
                "remember_me": False
            }
        }


class UserRegister(BaseModel):
    """User registration schema"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=12)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = None
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username contains only allowed characters"""
        if not v.replace('_', '').replace('-', '').isalnum():
            raise ValueError('Username can only contain letters, numbers, hyphens, and underscores')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "new.analyst@bankshield.ai",
                "username": "new_analyst",
                "password": "SecurePassword123!",
                "first_name": "John",
                "last_name": "Doe",
                "phone": "+1234567890"
            }
        }


class TokenResponse(BaseModel):
    """Authentication token response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    
    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
                "expires_in": 1800
            }
        }


class TokenRefresh(BaseModel):
    """Token refresh request"""
    refresh_token: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
            }
        }


class RoleResponse(BaseModel):
    """Role response schema"""
    id: int
    name: str
    description: Optional[str]
    
    class Config:
        from_attributes = True


class UserResponse(BaseModel):
    """User response schema"""
    id: int
    email: str
    username: str
    first_name: str
    last_name: str
    phone: Optional[str]
    is_active: bool
    is_verified: bool
    roles: List[RoleResponse]
    last_login_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "email": "analyst@bankshield.ai",
                "username": "fraud_analyst",
                "first_name": "Jane",
                "last_name": "Smith",
                "phone": "+1234567890",
                "is_active": True,
                "is_verified": True,
                "roles": [
                    {
                        "id": 2,
                        "name": "Fraud Analyst",
                        "description": "Investigates suspicious transactions"
                    }
                ],
                "last_login_at": "2024-01-15T10:30:00",
                "created_at": "2024-01-01T00:00:00"
            }
        }


class PasswordChange(BaseModel):
    """Password change request"""
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=12)
    confirm_password: str = Field(..., min_length=12)
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate passwords match"""
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError('Passwords do not match')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "current_password": "OldPassword123!",
                "new_password": "NewSecurePass456!",
                "confirm_password": "NewSecurePass456!"
            }
        }


class PasswordReset(BaseModel):
    """Password reset request"""
    email: EmailStr
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@bankshield.ai"
            }
        }


class PasswordResetConfirm(BaseModel):
    """Password reset confirmation"""
    token: str
    new_password: str = Field(..., min_length=12)
    confirm_password: str = Field(..., min_length=12)
    
    @field_validator('confirm_password')
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate passwords match"""
        if 'new_password' in info.data and v != info.data['new_password']:
            raise ValueError('Passwords do not match')
        return v
