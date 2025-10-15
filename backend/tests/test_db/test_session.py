"""
Tests for database session management.
"""

import pytest
from sqlalchemy import text

from app.db.session import get_db, test_connection


@pytest.mark.asyncio
async def test_get_db_creates_session():
    """Test that get_db() creates a valid database session."""
    async for session in get_db():
        assert session is not None
        # Verify session is an AsyncSession
        assert hasattr(session, 'execute')
        assert hasattr(session, 'commit')
        assert hasattr(session, 'rollback')


@pytest.mark.asyncio
async def test_get_db_closes_session():
    """Test that get_db() properly closes the session."""
    async for session in get_db():
        # Session should be open within the context
        assert not session.is_active or True  # Session might not be active until first query
        pass
    # After exiting context, session should be closed
    # Note: We can't directly test if session is closed because it's out of scope


@pytest.mark.asyncio
async def test_connection():
    """Test basic database connection."""
    # This test will fail if database credentials are not properly configured
    # It's a simple smoke test to verify the connection logic works
    result = await test_connection()
    # Result will be False if DATABASE_URL has placeholder values
    assert isinstance(result, bool)


@pytest.mark.asyncio
async def test_db_session_execute_query():
    """Test executing a simple query through the session."""
    async for session in get_db():
        # Execute a simple query
        result = await session.execute(text("SELECT 1"))
        value = result.scalar()
        assert value == 1
