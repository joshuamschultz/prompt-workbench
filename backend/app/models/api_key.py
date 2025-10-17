"""
Pydantic models for API key management.
"""

from uuid import UUID
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class ModelProvider(str, Enum):
    """Supported AI model providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class ConnectionStatus(str, Enum):
    """API key connection status."""
    ACTIVE = "active"
    ERROR = "error"
    UNTESTED = "untested"


class APIKeyCreate(BaseModel):
    """Request model for creating a new API key."""
    provider: ModelProvider = Field(..., description="Provider (openai, anthropic, google)")
    name: str = Field(..., min_length=1, max_length=255, description="Key name")
    api_key: str = Field(..., min_length=10, description="The actual API key")
    is_default: bool = Field(default=False, description="Set as default for provider")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate and normalize name."""
        v = v.strip()
        if not v:
            raise ValueError('Name cannot be empty')
        return v

    @field_validator('api_key')
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate API key format."""
        v = v.strip()
        if not v:
            raise ValueError('API key cannot be empty')
        if len(v) < 10:
            raise ValueError('API key appears to be invalid (too short)')
        return v

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "provider": "openai",
                    "name": "My OpenAI Key",
                    "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
                    "is_default": True
                }
            ]
        }
    }


class APIKeyUpdate(BaseModel):
    """Request model for updating an existing API key."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Validate and normalize name."""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Name cannot be empty')
        return v


class APIKeyResponse(BaseModel):
    """Response model for API key (key is masked)."""
    id: UUID
    workspace_id: UUID
    provider: ModelProvider
    name: str
    masked_key: str = Field(..., description="Masked API key (e.g., 'sk-***************abc')")
    is_default: bool
    is_active: bool
    connection_status: Optional[ConnectionStatus]
    last_tested_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "workspace_id": "workspace-uuid",
                    "provider": "openai",
                    "name": "My OpenAI Key",
                    "masked_key": "sk-***************************xxxx",
                    "is_default": True,
                    "is_active": True,
                    "connection_status": "active",
                    "last_tested_at": "2025-10-16T10:30:00Z",
                    "created_at": "2025-10-16T10:30:00Z",
                    "updated_at": "2025-10-16T10:30:00Z"
                }
            ]
        }
    }


class APIKeyTestResponse(BaseModel):
    """Response model for API key connection test."""
    success: bool
    message: str

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "success": True,
                    "message": "Connection successful"
                },
                {
                    "success": False,
                    "message": "Invalid API key"
                }
            ]
        }
    }
