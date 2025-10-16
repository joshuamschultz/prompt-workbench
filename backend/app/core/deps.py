"""
FastAPI dependencies for request handling.

This module provides reusable dependencies for:
- Database session injection
- Current user authentication
- Workspace context
"""

from typing import Dict
from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.core.security import get_current_user
from app.schemas.workspace import Workspace
from app.schemas.user import Profile  # Import to register with SQLAlchemy


async def get_current_user_id(
    current_user: Dict[str, str] = Depends(get_current_user)
) -> UUID:
    """
    FastAPI dependency to get the current user's UUID.

    Args:
        current_user: User dictionary from get_current_user

    Returns:
        UUID: Current user's ID
    """
    return UUID(current_user["user_id"])


async def get_current_workspace(
    current_user: Dict[str, str] = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> UUID:
    """
    FastAPI dependency to get the current user's default workspace ID.

    For MVP, we assume each user has exactly one workspace (created on signup).
    In future phases, this could be expanded to support multiple workspaces
    with workspace selection.

    Args:
        current_user: User dictionary from get_current_user
        db: Database session

    Returns:
        UUID: Current workspace ID

    Raises:
        HTTPException: 404 if user has no workspace
    """
    from fastapi import HTTPException, status

    user_id = UUID(current_user["user_id"])

    # Get user's first workspace (MVP: one workspace per user)
    query = select(Workspace).where(Workspace.user_id == user_id).limit(1)
    result = await db.execute(query)
    workspace = result.scalar_one_or_none()

    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No workspace found for user"
        )

    return workspace.id
