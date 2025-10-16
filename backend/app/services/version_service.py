"""
Service for managing prompt version history.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.schemas.prompt import Prompt, PromptVersion


class VersionHistoryService:
    """Service for prompt version history."""

    async def save_version(
        self,
        db: AsyncSession,
        prompt: Prompt,
        user_id: UUID
    ) -> PromptVersion:
        """
        Save current prompt state as a version.

        Args:
            db: Database session
            prompt: Current prompt to save
            user_id: User making the change

        Returns:
            Created version record
        """
        version = PromptVersion(
            prompt_id=prompt.id,
            version=prompt.version,
            name=prompt.name,
            description=prompt.description,
            content=prompt.content,
            tags=prompt.tags,
            model_provider=prompt.model_provider,
            model_name=prompt.model_name,
            variables=prompt.variables,
            updated_by=user_id
        )

        db.add(version)
        await db.commit()
        await db.refresh(version)

        return version

    async def get_versions(
        self,
        db: AsyncSession,
        prompt_id: UUID
    ) -> List[PromptVersion]:
        """
        Get all versions for a prompt (newest first).

        Args:
            db: Database session
            prompt_id: Prompt ID

        Returns:
            List of versions
        """
        query = select(PromptVersion).where(
            PromptVersion.prompt_id == prompt_id
        ).order_by(PromptVersion.version.desc())

        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_version(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        version: int
    ) -> Optional[PromptVersion]:
        """Get specific version of a prompt."""
        query = select(PromptVersion).where(
            PromptVersion.prompt_id == prompt_id,
            PromptVersion.version == version
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()


version_service = VersionHistoryService()
