"""
Database session management with async SQLAlchemy.

This module provides:
- Async database engine with connection pooling
- AsyncSession factory for database operations
- get_db() dependency for FastAPI endpoints
- Connection retry logic with exponential backoff
"""

import time
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.exc import OperationalError

from app.core.config import get_settings

settings = get_settings()

# Create async engine with NullPool for pgbouncer compatibility
# NullPool creates a new connection for each checkout and closes it on return
# This avoids pgbouncer prepared statement caching issues in transaction mode
# connect_args: disable ALL statement caching for pgbouncer compatibility
from sqlalchemy.pool import NullPool

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    poolclass=NullPool,  # Disable connection pooling (create fresh connections)
    connect_args={
        "server_settings": {"jit": "off"},  # Disable JIT for pgbouncer
        "statement_cache_size": 0,  # Disable prepared statements for pgbouncer
        "prepared_statement_cache_size": 0,  # Also disable this cache
        "prepared_statement_name_func": lambda: None,  # Force inline queries (no prepared statements)
    },
)

# Create AsyncSession factory
# expire_on_commit=False allows us to access object attributes after commit
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a database session.

    This dependency:
    - Creates a new AsyncSession for each request
    - Automatically closes the session after the request
    - Implements retry logic with exponential backoff

    Usage:
        @app.get("/items/")
        async def read_items(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(Item))
            return result.scalars().all()
    """
    max_retries = 3
    retry_delay = 1  # Initial delay in seconds

    for attempt in range(max_retries):
        try:
            async with AsyncSessionLocal() as session:
                yield session
                return
        except OperationalError as e:
            if attempt < max_retries - 1:
                # Exponential backoff: 1s, 2s, 4s
                wait_time = retry_delay * (2 ** attempt)
                print(f"Database connection failed (attempt {attempt + 1}/{max_retries}). "
                      f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                # Final attempt failed, raise the error
                print(f"Database connection failed after {max_retries} attempts.")
                raise


async def test_connection() -> bool:
    """
    Test database connection.

    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            return True
    except Exception as e:
        print(f"Database connection test failed: {e}")
        return False
