"""
Business logic service for prompt management.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prompt import PromptCreate, PromptUpdate, PromptResponse, PromptListResponse
from app.crud.prompt import prompt_crud
from app.services.variable_service import variable_service
from app.services.version_service import version_service
from app.schemas.prompt import Prompt


class PromptService:
    """Service layer for prompt operations."""

    async def create_prompt(
        self,
        db: AsyncSession,
        prompt_in: PromptCreate,
        workspace_id: UUID,
        user_id: UUID
    ) -> PromptResponse:
        """Create a new prompt with variable detection."""
        # Extract variables
        variables = variable_service.extract_variables(prompt_in.content)

        # Create prompt
        prompt = await prompt_crud.create(
            db,
            prompt_in=prompt_in,
            workspace_id=workspace_id,
            user_id=user_id,
            variables=variables
        )

        return PromptResponse.model_validate(prompt)

    async def get_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> Optional[PromptResponse]:
        """Get prompt by ID."""
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return None

        return PromptResponse.model_validate(prompt)

    async def list_prompts(
        self,
        db: AsyncSession,
        workspace_id: UUID,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> PromptListResponse:
        """List prompts with filtering and pagination."""
        prompts, total = await prompt_crud.get_multi(
            db,
            workspace_id=workspace_id,
            search=search,
            tags=tags,
            sort_by=sort_by,
            sort_desc=sort_desc,
            limit=limit,
            offset=offset
        )

        prompt_responses = [PromptResponse.model_validate(p) for p in prompts]

        return PromptListResponse(
            prompts=prompt_responses,
            total=total,
            limit=limit,
            offset=offset
        )

    async def update_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID,
        user_id: UUID,
        prompt_update: PromptUpdate
    ) -> Optional[PromptResponse]:
        """Update prompt and save version history."""
        # Get current prompt
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return None

        # Save current version before updating
        await version_service.save_version(db, prompt, user_id)

        # Extract variables if content changed
        variables = None
        if prompt_update.content:
            variables = variable_service.extract_variables(prompt_update.content)

        # Update prompt
        updated_prompt = await prompt_crud.update(
            db,
            prompt=prompt,
            prompt_update=prompt_update,
            variables=variables
        )

        return PromptResponse.model_validate(updated_prompt)

    async def delete_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> bool:
        """Soft-delete a prompt."""
        prompt = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not prompt:
            return False

        await prompt_crud.delete(db, prompt)
        return True

    async def duplicate_prompt(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID,
        user_id: UUID
    ) -> Optional[PromptResponse]:
        """Duplicate an existing prompt."""
        # Get original prompt
        original = await prompt_crud.get_by_id(db, prompt_id, workspace_id)

        if not original:
            return None

        # Create duplicate with modified name
        duplicate_data = PromptCreate(
            name=f"{original.name} (Copy)",
            description=original.description,
            content=original.content,
            tags=original.tags
        )

        return await self.create_prompt(db, duplicate_data, workspace_id, user_id)

    async def get_all_tags(
        self,
        db: AsyncSession,
        workspace_id: UUID
    ) -> List[str]:
        """Get all unique tags in workspace."""
        return await prompt_crud.get_all_tags(db, workspace_id)


prompt_service = PromptService()
