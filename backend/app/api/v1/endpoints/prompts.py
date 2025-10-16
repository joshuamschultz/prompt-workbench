"""
Prompts API endpoints.
"""

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_workspace, get_current_user_id
from app.models.prompt import (
    PromptCreate,
    PromptUpdate,
    PromptResponse,
    PromptListResponse,
    PromptVersionResponse
)
from app.services.prompt_service import prompt_service
from app.services.version_service import version_service

router = APIRouter(tags=["prompts"])


@router.post(
    "/",
    response_model=PromptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new prompt"
)
async def create_prompt(
    prompt_in: PromptCreate,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Create a new prompt with automatic variable detection."""
    return await prompt_service.create_prompt(db, prompt_in, workspace_id, user_id)


@router.get(
    "/",
    response_model=PromptListResponse,
    summary="List prompts"
)
async def list_prompts(
    workspace_id: UUID = Depends(get_current_workspace),
    search: Optional[str] = Query(None, description="Full-text search query"),
    tags: Optional[str] = Query(None, description="Comma-separated tags"),
    sort: str = Query("updated_at", description="Sort field: name, created_at, updated_at"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
) -> PromptListResponse:
    """List prompts with filtering, search, and pagination."""
    # Parse tags
    tag_list = None
    if tags:
        tag_list = [t.strip().lower() for t in tags.split(',') if t.strip()]

    return await prompt_service.list_prompts(
        db,
        workspace_id=workspace_id,
        search=search,
        tags=tag_list,
        sort_by=sort,
        sort_desc=True,
        limit=limit,
        offset=offset
    )


@router.get(
    "/tags",
    response_model=List[str],
    summary="Get all tags"
)
async def get_tags(
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> List[str]:
    """Get all unique tags across workspace prompts."""
    return await prompt_service.get_all_tags(db, workspace_id)


@router.get(
    "/{prompt_id}",
    response_model=PromptResponse,
    summary="Get prompt by ID"
)
async def get_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Get a specific prompt by ID."""
    prompt = await prompt_service.get_prompt(db, prompt_id, workspace_id)

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.patch(
    "/{prompt_id}",
    response_model=PromptResponse,
    summary="Update prompt"
)
async def update_prompt(
    prompt_id: UUID,
    prompt_update: PromptUpdate,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Update a prompt (creates version history)."""
    prompt = await prompt_service.update_prompt(
        db, prompt_id, workspace_id, user_id, prompt_update
    )

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.delete(
    "/{prompt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete prompt"
)
async def delete_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> None:
    """Soft-delete a prompt."""
    success = await prompt_service.delete_prompt(db, prompt_id, workspace_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )


@router.post(
    "/{prompt_id}/duplicate",
    response_model=PromptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate prompt"
)
async def duplicate_prompt(
    prompt_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> PromptResponse:
    """Create a copy of an existing prompt."""
    prompt = await prompt_service.duplicate_prompt(db, prompt_id, workspace_id, user_id)

    if not prompt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found"
        )

    return prompt


@router.get(
    "/{prompt_id}/versions",
    response_model=List[PromptVersionResponse],
    summary="Get version history"
)
async def get_prompt_versions(
    prompt_id: UUID,
    db: AsyncSession = Depends(get_db)
) -> List[PromptVersionResponse]:
    """Get version history for a prompt."""
    versions = await version_service.get_versions(db, prompt_id)
    return [PromptVersionResponse.model_validate(v) for v in versions]


@router.get(
    "/{prompt_id}/versions/{version}",
    response_model=PromptVersionResponse,
    summary="Get specific version"
)
async def get_prompt_version(
    prompt_id: UUID,
    version: int,
    db: AsyncSession = Depends(get_db)
) -> PromptVersionResponse:
    """Get a specific version of a prompt."""
    prompt_version = await version_service.get_version(db, prompt_id, version)

    if not prompt_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Version not found"
        )

    return PromptVersionResponse.model_validate(prompt_version)
