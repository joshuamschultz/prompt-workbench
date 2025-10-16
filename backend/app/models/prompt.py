"""
Pydantic models for prompt management.
"""

from uuid import UUID
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class ModelProvider(str, Enum):
    """Supported AI model providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class PromptBase(BaseModel):
    """Base prompt fields used in create/update."""
    name: str = Field(..., max_length=255, min_length=1)
    description: Optional[str] = None
    content: str = Field(..., min_length=1)
    tags: List[str] = Field(default_factory=list)


class PromptCreate(PromptBase):
    """Request model for creating a new prompt."""

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v: List[str]) -> List[str]:
        """Validate and normalize tags."""
        # Limit to 20 tags
        if len(v) > 20:
            raise ValueError('Maximum 20 tags allowed')

        # Normalize: lowercase, trim, limit length
        normalized = []
        for tag in v:
            tag = tag.strip().lower()
            if len(tag) > 30:
                raise ValueError('Tag length cannot exceed 30 characters')
            if tag and tag not in normalized:  # Remove duplicates
                normalized.append(tag)

        return normalized


class PromptUpdate(BaseModel):
    """Request model for updating an existing prompt (partial)."""
    name: Optional[str] = Field(None, max_length=255, min_length=1)
    description: Optional[str] = None
    content: Optional[str] = Field(None, min_length=1)
    tags: Optional[List[str]] = None

    @field_validator('tags')
    @classmethod
    def validate_tags(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        """Validate and normalize tags."""
        if v is None:
            return None

        if len(v) > 20:
            raise ValueError('Maximum 20 tags allowed')

        normalized = []
        for tag in v:
            tag = tag.strip().lower()
            if len(tag) > 30:
                raise ValueError('Tag length cannot exceed 30 characters')
            if tag and tag not in normalized:
                normalized.append(tag)

        return normalized


class PromptResponse(PromptBase):
    """Response model for prompt."""
    id: UUID
    workspace_id: UUID
    user_id: UUID
    variables: List[str]
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "workspace_id": "123e4567-e89b-12d3-a456-426614174001",
                "user_id": "123e4567-e89b-12d3-a456-426614174002",
                "name": "Blog Post Generator",
                "description": "Generate engaging blog posts on any topic",
                "content": "Write a blog post about {{topic}} in a {{tone}} tone...",
                "tags": ["content", "marketing"],
                "variables": ["topic", "tone"],
                "version": 1,
                "created_at": "2025-10-15T10:30:00Z",
                "updated_at": "2025-10-15T10:30:00Z"
            }
        }
    }


class PromptListResponse(BaseModel):
    """Response model for paginated prompt list."""
    prompts: List[PromptResponse]
    total: int
    limit: int
    offset: int


class PromptVersionResponse(BaseModel):
    """Response model for prompt version."""
    id: UUID
    prompt_id: UUID
    version: int
    name: str
    description: Optional[str]
    content: str
    tags: List[str]
    variables: List[str]
    updated_by: UUID
    updated_at: datetime

    model_config = {"from_attributes": True}
