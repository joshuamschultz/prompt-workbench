"""
CRUD operations for runs.
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.schemas.run import Run
from datetime import datetime


async def create(
    db: AsyncSession,
    workspace_id: UUID,
    user_id: UUID,
    provider: str,
    model: str,
    variables: Dict[str, Any],
    prompt_text: str,
    prompt_id: Optional[UUID] = None,
    flow_id: Optional[UUID] = None,
    status: str = "running"
) -> Run:
    """
    Create a new run.

    Args:
        db: Database session
        workspace_id: Workspace ID
        user_id: User ID
        provider: Provider name
        model: Model name
        variables: Variable values
        prompt_text: Final prompt text
        prompt_id: Optional prompt ID
        flow_id: Optional flow ID
        status: Initial status

    Returns:
        Run: Created run
    """
    run = Run(
        workspace_id=workspace_id,
        user_id=user_id,
        prompt_id=prompt_id,
        flow_id=flow_id,
        provider=provider,
        model=model,
        variables=variables,
        prompt_text=prompt_text,
        status=status
    )

    db.add(run)
    await db.commit()
    await db.refresh(run)

    return run


async def get(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID
) -> Optional[Run]:
    """
    Get run by ID.

    Args:
        db: Database session
        id: Run ID
        workspace_id: Workspace ID (for access control)

    Returns:
        Optional[Run]: Run if found
    """
    result = await db.execute(
        select(Run).where(
            and_(
                Run.id == id,
                Run.workspace_id == workspace_id
            )
        )
    )
    return result.scalar_one_or_none()


async def list_runs(
    db: AsyncSession,
    workspace_id: UUID,
    status: Optional[str] = None,
    prompt_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 20,
    offset: int = 0
) -> tuple[List[Run], int]:
    """
    List runs with filters and pagination.

    Args:
        db: Database session
        workspace_id: Workspace ID
        status: Optional status filter
        prompt_id: Optional prompt ID filter
        user_id: Optional user ID filter
        start_date: Optional start date filter
        end_date: Optional end date filter
        limit: Results per page
        offset: Page offset

    Returns:
        Tuple of (List[Run], total_count)
    """
    query = select(Run).where(Run.workspace_id == workspace_id)

    # Apply filters
    if status:
        query = query.where(Run.status == status)

    if prompt_id:
        query = query.where(Run.prompt_id == prompt_id)

    if user_id:
        query = query.where(Run.user_id == user_id)

    if start_date:
        query = query.where(Run.created_at >= start_date)

    if end_date:
        query = query.where(Run.created_at <= end_date)

    # Get total count
    count_query = select(Run.id).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = len(list(count_result.scalars().all()))

    # Apply pagination and ordering
    query = query.order_by(Run.created_at.desc()).limit(limit).offset(offset)

    result = await db.execute(query)
    runs = list(result.scalars().all())

    return runs, total_count


async def update_run(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID,
    **kwargs
) -> Optional[Run]:
    """
    Update run.

    Args:
        db: Database session
        id: Run ID
        workspace_id: Workspace ID (for access control)
        **kwargs: Fields to update

    Returns:
        Optional[Run]: Updated run if found
    """
    run = await get(db, id, workspace_id)
    if not run:
        return None

    # Update fields
    for key, value in kwargs.items():
        if hasattr(run, key):
            setattr(run, key, value)

    await db.commit()
    await db.refresh(run)

    return run


async def complete_run(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID,
    response_text: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    cost_usd: float,
    duration_ms: int
) -> Optional[Run]:
    """
    Complete a run with results.

    Args:
        db: Database session
        id: Run ID
        workspace_id: Workspace ID
        response_text: LLM response
        prompt_tokens: Prompt tokens used
        completion_tokens: Completion tokens used
        total_tokens: Total tokens used
        cost_usd: Cost in USD
        duration_ms: Duration in milliseconds

    Returns:
        Optional[Run]: Updated run if found
    """
    run = await get(db, id, workspace_id)
    if not run:
        return None

    run.status = "completed"
    run.response_text = response_text
    run.prompt_tokens = prompt_tokens
    run.completion_tokens = completion_tokens
    run.total_tokens = total_tokens
    run.cost_usd = cost_usd
    run.duration_ms = duration_ms
    run.completed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(run)

    return run


async def fail_run(
    db: AsyncSession,
    id: UUID,
    workspace_id: UUID,
    error_message: str,
    error_type: str
) -> Optional[Run]:
    """
    Mark a run as failed.

    Args:
        db: Database session
        id: Run ID
        workspace_id: Workspace ID
        error_message: Error message
        error_type: Error type

    Returns:
        Optional[Run]: Updated run if found
    """
    run = await get(db, id, workspace_id)
    if not run:
        return None

    run.status = "failed"
    run.error_message = error_message
    run.error_type = error_type
    run.completed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(run)

    return run
