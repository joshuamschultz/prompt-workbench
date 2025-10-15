"""
Pydantic models for user authentication.

This module defines request and response models for authentication endpoints:
- RegisterRequest: User registration data
- LoginRequest: User login data
- TokenResponse: Authentication tokens
- UserResponse: User information
"""

from uuid import UUID
from pydantic import BaseModel, EmailStr, field_validator


class RegisterRequest(BaseModel):
    """
    Request model for user registration.

    Attributes:
        email: User's email address (validated format)
        password: User's password (minimum 6 characters)
    """
    email: EmailStr
    password: str

    @field_validator('password')
    @classmethod
    def validate_password_length(cls, v: str) -> str:
        """Validate that password is at least 6 characters long."""
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "user@example.com",
                    "password": "password123"
                }
            ]
        }
    }


class LoginRequest(BaseModel):
    """
    Request model for user login.

    Attributes:
        email: User's email address (validated format)
        password: User's password
    """
    email: EmailStr
    password: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "email": "user@example.com",
                    "password": "password123"
                }
            ]
        }
    }


class TokenResponse(BaseModel):
    """
    Response model for authentication tokens.

    Attributes:
        access_token: JWT access token (valid for 1 hour)
        refresh_token: JWT refresh token (valid for 7 days)
        token_type: Token type (always "bearer")
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                    "token_type": "bearer"
                }
            ]
        }
    }


class UserResponse(BaseModel):
    """
    Response model for user information.

    Attributes:
        id: User's unique identifier (UUID)
        email: User's email address
    """
    id: UUID
    email: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "email": "user@example.com"
                }
            ]
        }
    }
