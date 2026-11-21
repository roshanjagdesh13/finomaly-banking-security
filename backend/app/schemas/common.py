"""
Common Schemas
Shared Pydantic models used across the application
"""
from typing import Optional, Generic, TypeVar, List
from pydantic import BaseModel, Field


T = TypeVar('T')


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response"""
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool


class MessageResponse(BaseModel):
    """Simple message response"""
    message: str
    detail: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "Operation completed successfully",
                "detail": "Additional information about the operation"
            }
        }


class ErrorResponse(BaseModel):
    """Error response schema"""
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "Validation Error",
                "detail": "Invalid input provided",
                "code": "VALIDATION_ERROR"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    app: str
    version: str
    environment: str
    timestamp: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "app": "Finomaly",
                "version": "1.0.0",
                "environment": "production",
                "timestamp": "2024-01-15T12:00:00Z"
            }
        }
