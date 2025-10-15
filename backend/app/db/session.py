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

# Create async engine with connection pooling
# pool_size: minimum number of connections to keep in the pool
# max_overflow: maximum number of connections that can be created beyond pool_size
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    pool_size=5,  # Minimum connections in pool
    max_overflow=15,  # Maximum additional connections (total max = 20)
    pool_pre_ping=True,  # Verify connections before using them
    pool_recycle=3600,  # Recycle connections after 1 hour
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
        async with AsyncSessionLocal() as session:
            await session.execute("SELECT 1")
            return True
    except Exception as e:
        print(f"Database connection test failed: {e}")
        return False
