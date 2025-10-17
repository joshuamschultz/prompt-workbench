"""
CRUD operations for API keys.
"""

from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
from app.schemas.api_key import APIKey
from datetime import datetime


async def create(
    db: AsyncSession,
    workspace_id: UUID,
    provider: str,
    name: str,
    encrypted_key: str,
    is_default: bool = False
) -> APIKey:
    """
    Create a new API key.

    Args:
        db: Database session
        workspace_id: Workspace ID
        provider: Provider name
        name: Key name
        encrypted_key: Encrypted API key
        is_default: Whether this is the default key

    Returns:
        APIKey: Created API key

    Raises:
        IntegrityError: If unique constraints are violated
    """
    # If this is set as default, unset other defaults for this provider
    if is_default:
        await _unset_defaults(db, workspace_id, provider)

    api_key = APIKey(
        workspace_id=workspace_id,
        provider=provider,
        name=name,
        encrypted_key=encrypted_key,
        is_default=is_default,
        is_active=True,
        connection_status="untested"
    )

    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)

    return api_key


async def get(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID
) -> Optional[APIKey]:
    """
    Get API key by ID.

    Args:
        db: Database session
        id: API key ID
        workspace_id: Workspace ID (for access control)

    Returns:
        Optional[APIKey]: API key if found
    """
    result = await db.execute(
        select(APIKey).where(
            and_(
                APIKey.id == id,
                APIKey.workspace_id == workspace_id
            )
        )
    )
    return result.scalar_one_or_none()


async def get_default(
    db: AsyncSession,
    workspace_id: UUID,
    provider: str
) -> Optional[APIKey]:
    """
    Get default API key for a provider.

    Args:
        db: Database session
        workspace_id: Workspace ID
        provider: Provider name

    Returns:
        Optional[APIKey]: Default API key if found
    """
    result = await db.execute(
        select(APIKey).where(
            and_(
                APIKey.workspace_id == workspace_id,
                APIKey.provider == provider,
                APIKey.is_default == True,
                APIKey.is_active == True
            )
        )
    )
    return result.scalar_one_or_none()


async def list(
    db: AsyncSession,
    workspace_id: UUID,
    provider: Optional[str] = None,
    is_active: Optional[bool] = None
) -> List[APIKey]:
    """
    List API keys for a workspace.

    Args:
        db: Database session
        workspace_id: Workspace ID
        provider: Optional provider filter
        is_active: Optional active status filter

    Returns:
        List[APIKey]: List of API keys
    """
    query = select(APIKey).where(APIKey.workspace_id == workspace_id)

    if provider:
        query = query.where(APIKey.provider == provider)

    if is_active is not None:
        query = query.where(APIKey.is_active == is_active)

    query = query.order_by(APIKey.created_at.desc())

    result = await db.execute(query)
    return list(result.scalars().all())


async def update_key(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID,
    **kwargs
) -> Optional[APIKey]:
    """
    Update API key.

    Args:
        db: Database session
        id: API key ID
        workspace_id: Workspace ID (for access control)
        **kwargs: Fields to update

    Returns:
        Optional[APIKey]: Updated API key if found
    """
    # Get existing key
    api_key = await get(db, id, workspace_id)
    if not api_key:
        return None

    # If setting as default, unset other defaults
    if kwargs.get("is_default"):
        await _unset_defaults(db, workspace_id, api_key.provider)

    # Update fields
    for key, value in kwargs.items():
        if hasattr(api_key, key):
            setattr(api_key, key, value)

    # Update updated_at
    api_key.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(api_key)

    return api_key


async def delete(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID
) -> bool:
    """
    Delete (deactivate) an API key.

    This is a soft delete - we set is_active to False.

    Args:
        db: Database session
        id: API key ID
        workspace_id: Workspace ID (for access control)

    Returns:
        bool: True if deleted, False if not found
    """
    api_key = await get(db, id, workspace_id)
    if not api_key:
        return False

    api_key.is_active = False
    api_key.updated_at = datetime.utcnow()

    await db.commit()

    return True


async def update_connection_status(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID,
    status: str
) -> Optional[APIKey]:
    """
    Update connection status for an API key.

    Args:
        db: Database session
        id: API key ID
        workspace_id: Workspace ID
        status: New status ("active", "error", "untested")

    Returns:
        Optional[APIKey]: Updated API key if found
    """
    api_key = await get(db, id, workspace_id)
    if not api_key:
        return None

    api_key.connection_status = status
    api_key.last_tested_at = datetime.utcnow()
    api_key.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(api_key)

    return api_key


async def _unset_defaults(
    db: AsyncSession,
    workspace_id: UUID,
    provider: str
) -> None:
    """
    Unset is_default for all keys of a provider in a workspace.

    Args:
        db: Database session
        workspace_id: Workspace ID
        provider: Provider name
    """
    await db.execute(
        update(APIKey)
        .where(
            and_(
                APIKey.workspace_id == workspace_id,
                APIKey.provider == provider,
                APIKey.is_default == True
            )
        )
        .values(is_default=False, updated_at=datetime.utcnow())
    )
    await db.commit()
