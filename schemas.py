"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime
from typing import Optional


class UserRegisterRequest(BaseModel):
    """
    User registration request schema.
    
    Validates:
    - Email format (RFC 5322 compliant)
    - Password strength (minimum 12 characters)
    - Optional name fields
    """
    
    email: EmailStr = Field(
        ...,
        description="User email address",
        example="user@example.com",
    )
    password: str = Field(
        ...,
        min_length=12,
        max_length=128,
        description="Password must be at least 12 characters",
        example="SecurePass123!",
    )
    first_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Optional first name",
    )
    last_name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=100,
        description="Optional last name",
    )

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password has at least one uppercase, lowercase, and digit.
        """
        if not any(char.isupper() for char in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(char.islower() for char in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(char.isdigit() for char in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def sanitize_names(cls, v: Optional[str]) -> Optional[str]:
        """Sanitize name fields by stripping whitespace."""
        if v is None:
            return None
        return v.strip()

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "password": "SecurePassword123!",
                "first_name": "John",
                "last_name": "Doe",
            }
        }


class UserResponse(BaseModel):
    """User response schema (excludes sensitive data)."""
    
    id: str = Field(description="User unique identifier")
    email: str = Field(description="User email address")
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: bool = Field(description="Whether the account is active")
    is_verified: bool = Field(description="Whether the email is verified")
    created_at: datetime = Field(description="Account creation timestamp")

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "john.doe@example.com",
                "first_name": "John",
                "last_name": "Doe",
                "is_active": True,
                "is_verified": False,
                "created_at": "2024-01-15T10:30:00",
            }
        }


class UserRegisterResponse(BaseModel):
    """Registration response with user data."""
    
    message: str = Field(description="Success message")
    user: UserResponse = Field(description="Created user data")

    class Config:
        json_schema_extra = {
            "example": {
                "message": "User registered successfully",
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "email": "john.doe@example.com",
                    "first_name": "John",
                    "last_name": "Doe",
                    "is_active": True,
                    "is_verified": False,
                    "created_at": "2024-01-15T10:30:00",
                }
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response."""
    
    detail: str = Field(description="Error message")
    error_code: Optional[str] = Field(None, description="Error code for categorization")

    class Config:
        json_schema_extra = {
            "example": {
                "detail": "Email already registered",
                "error_code": "EMAIL_EXISTS",
            }
        }
