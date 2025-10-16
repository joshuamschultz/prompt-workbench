"""
CRUD operations for prompts.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.schemas.prompt import Prompt, PromptVersion
from app.models.prompt import PromptCreate, PromptUpdate


class PromptCRUD:
    """CRUD operations for prompts."""

    async def create(
        self,
        db: AsyncSession,
        prompt_in: PromptCreate,
        workspace_id: UUID,
        user_id: UUID,
        variables: List[str]
    ) -> Prompt:
        """Create a new prompt."""
        prompt = Prompt(
            workspace_id=workspace_id,
            user_id=user_id,
            name=prompt_in.name,
            description=prompt_in.description,
            content=prompt_in.content,
            tags=prompt_in.tags,
            variables=variables,
            version=1
        )

        db.add(prompt)
        await db.commit()
        await db.refresh(prompt)

        return prompt

    async def get_by_id(
        self,
        db: AsyncSession,
        prompt_id: UUID,
        workspace_id: UUID
    ) -> Optional[Prompt]:
        """Get prompt by ID (workspace-scoped)."""
        query = select(Prompt).where(
            and_(
                Prompt.id == prompt_id,
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        db: AsyncSession,
        workspace_id: UUID,
        *,
        search: Optional[str] = None,
        tags: Optional[List[str]] = None,
        sort_by: str = "updated_at",
        sort_desc: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[Prompt], int]:
        """
        Get multiple prompts with filtering and pagination.

        Returns:
            Tuple of (prompts list, total count)
        """
        # Base query
        query = select(Prompt).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        # Count query (before pagination)
        count_query = select(func.count()).select_from(Prompt).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        )

        # Full-text search
        if search:
            search_filter = func.to_tsvector(
                'english',
                func.coalesce(Prompt.name, '') + ' ' +
                func.coalesce(Prompt.description, '') + ' ' +
                func.coalesce(Prompt.content, '')
            ).match(search)

            query = query.where(search_filter)
            count_query = count_query.where(search_filter)

        # Tag filtering (AND logic)
        if tags:
            query = query.where(Prompt.tags.contains(tags))
            count_query = count_query.where(Prompt.tags.contains(tags))

        # Sorting
        sort_column = getattr(Prompt, sort_by, Prompt.updated_at)
        if sort_desc:
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        # Pagination
        query = query.limit(limit).offset(offset)

        # Execute queries
        result = await db.execute(query)
        prompts = result.scalars().all()

        count_result = await db.execute(count_query)
        total = count_result.scalar_one()

        return list(prompts), total

    async def update(
        self,
        db: AsyncSession,
        prompt: Prompt,
        prompt_update: PromptUpdate,
        variables: Optional[List[str]] = None
    ) -> Prompt:
        """Update a prompt."""
        update_data = prompt_update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            if hasattr(prompt, field):
                setattr(prompt, field, value)

        # Update variables if content changed
        if variables is not None:
            prompt.variables = variables

        # Increment version
        prompt.version += 1

        await db.commit()
        await db.refresh(prompt)

        return prompt

    async def delete(
        self,
        db: AsyncSession,
        prompt: Prompt
    ) -> None:
        """Soft-delete a prompt."""
        prompt.deleted_at = func.now()
        await db.commit()

    async def get_all_tags(
        self,
        db: AsyncSession,
        workspace_id: UUID
    ) -> List[str]:
        """Get all unique tags across workspace prompts."""
        query = select(func.unnest(Prompt.tags).label('tag')).where(
            and_(
                Prompt.workspace_id == workspace_id,
                Prompt.deleted_at.is_(None)
            )
        ).distinct()

        result = await db.execute(query)
        tags = [row[0] for row in result.all()]

        return sorted(tags)


prompt_crud = PromptCRUD()
