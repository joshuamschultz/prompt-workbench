"""
Pydantic models for run management.
"""

from uuid import UUID
from typing import Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum
from decimal import Decimal


class RunStatus(str, Enum):
    """Run execution status."""
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ErrorType(str, Enum):
    """Error type classification."""
    RATE_LIMIT = "rate_limit"
    INVALID_API_KEY = "invalid_api_key"
    NETWORK_ERROR = "network_error"
    TIMEOUT = "timeout"
    INVALID_REQUEST = "invalid_request"
    PROVIDER_ERROR = "provider_error"
    UNKNOWN = "unknown"


class RunCreate(BaseModel):
    """Request model for creating a run execution."""
    provider: str = Field(..., description="LLM provider (openai, anthropic, google)")
    model: str = Field(..., description="Model name")
    variables: Dict[str, str] = Field(..., description="Variable values")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "provider": "openai",
                    "model": "gpt-4",
                    "variables": {
                        "topic": "AI in healthcare",
                        "tone": "professional"
                    }
                }
            ]
        }
    }


class RunTokenUsage(BaseModel):
    """Token usage information."""
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class RunMetadata(BaseModel):
    """Run execution metadata."""
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[Decimal] = None
    duration_ms: Optional[int] = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "prompt_tokens": 150,
                    "completion_tokens": 300,
                    "total_tokens": 450,
                    "cost_usd": 0.0135,
                    "duration_ms": 2340
                }
            ]
        }
    }


class RunResponse(BaseModel):
    """Response model for run execution."""
    id: UUID
    workspace_id: UUID
    prompt_id: Optional[UUID]
    flow_id: Optional[UUID]
    user_id: UUID
    provider: str
    model: str
    variables: Dict[str, str]
    prompt_text: str
    response_text: Optional[str]
    status: RunStatus
    error_message: Optional[str]
    error_type: Optional[ErrorType]
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    total_tokens: Optional[int]
    cost_usd: Optional[Decimal]
    duration_ms: Optional[int]
    started_at: datetime
    completed_at: Optional[datetime]
    created_at: datetime

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "examples": [
                {
                    "id": "123e4567-e89b-12d3-a456-426614174000",
                    "workspace_id": "workspace-uuid",
                    "prompt_id": "prompt-uuid",
                    "flow_id": None,
                    "user_id": "user-uuid",
                    "provider": "openai",
                    "model": "gpt-4",
                    "variables": {"topic": "AI in healthcare"},
                    "prompt_text": "Write about AI in healthcare",
                    "response_text": "AI is transforming healthcare...",
                    "status": "completed",
                    "error_message": None,
                    "error_type": None,
                    "prompt_tokens": 150,
                    "completion_tokens": 300,
                    "total_tokens": 450,
                    "cost_usd": 0.0135,
                    "duration_ms": 2340,
                    "started_at": "2025-10-16T10:30:00Z",
                    "completed_at": "2025-10-16T10:30:02Z",
                    "created_at": "2025-10-16T10:30:00Z"
                }
            ]
        }
    }


class RunListResponse(BaseModel):
    """Response model for paginated run list."""
    runs: list[RunResponse]
    total: int
    limit: int
    offset: int

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "runs": [],
                    "total": 42,
                    "limit": 20,
                    "offset": 0
                }
            ]
        }
    }


class SSEEvent(BaseModel):
    """Server-Sent Event model for streaming."""
    event: str = Field(..., description="Event type (start, chunk, end, error)")
    data: Dict[str, Any] = Field(..., description="Event data")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "event": "start",
                    "data": {"run_id": "123e4567-e89b-12d3-a456-426614174000"}
                },
                {
                    "event": "chunk",
                    "data": {"content": "The future of AI..."}
                },
                {
                    "event": "end",
                    "data": {
                        "run_id": "123e4567-e89b-12d3-a456-426614174000",
                        "status": "completed",
                        "metadata": {
                            "prompt_tokens": 150,
                            "completion_tokens": 300,
                            "total_tokens": 450,
                            "cost_usd": 0.0135,
                            "duration_ms": 2340
                        }
                    }
                },
                {
                    "event": "error",
                    "data": {
                        "error_type": "rate_limit",
                        "message": "Rate limit exceeded"
                    }
                }
            ]
        }
    }
