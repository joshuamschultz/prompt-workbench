"""
Tests for JWT token verification and security functions.
"""

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.security import verify_token, create_test_token, get_current_user


@pytest.mark.asyncio
async def test_verify_valid_token():
    """Test that verify_token() correctly verifies a valid JWT token."""
    # Create a test token
    user_id = "123e4567-e89b-12d3-a456-426614174000"
    email = "test@example.com"
    token = create_test_token(user_id, email)

    # Verify the token
    payload = await verify_token(token)

    # Assert payload contains correct data
    assert payload["user_id"] == user_id
    assert payload["email"] == email


@pytest.mark.asyncio
async def test_verify_token_extracts_user_id():
    """Test that verify_token() extracts user_id from token."""
    user_id = "abc123-def456-ghi789"
    email = "user@test.com"
    token = create_test_token(user_id, email)

    payload = await verify_token(token)

    assert "user_id" in payload
    assert payload["user_id"] == user_id


@pytest.mark.asyncio
async def test_verify_token_extracts_email():
    """Test that verify_token() extracts email from token."""
    user_id = "test-user-id"
    email = "testuser@example.com"
    token = create_test_token(user_id, email)

    payload = await verify_token(token)

    assert "email" in payload
    assert payload["email"] == email


@pytest.mark.asyncio
async def test_verify_invalid_token():
    """Test that verify_token() raises HTTPException for invalid token."""
    invalid_token = "invalid.jwt.token"

    with pytest.raises(HTTPException) as exc_info:
        await verify_token(invalid_token)

    assert exc_info.value.status_code == 401
    assert "Invalid token" in exc_info.value.detail


@pytest.mark.asyncio
async def test_verify_token_with_wrong_signature():
    """Test that verify_token() raises HTTPException for token with wrong signature."""
    # Create a token with a different secret
    from jose import jwt

    payload = {
        "sub": "user-id",
        "email": "test@example.com",
        "aud": "authenticated"
    }

    # Use a different secret to create an invalid signature
    wrong_token = jwt.encode(payload, "wrong-secret", algorithm="HS256")

    with pytest.raises(HTTPException) as exc_info:
        await verify_token(wrong_token)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_verify_token_missing_user_id():
    """Test that verify_token() raises HTTPException when token is missing user_id."""
    from jose import jwt
    from app.core.config import get_settings

    settings = get_settings()

    # Create token without 'sub' (user_id)
    payload = {
        "email": "test@example.com",
        "aud": "authenticated"
    }
    token = jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")

    with pytest.raises(HTTPException) as exc_info:
        await verify_token(token)

    assert exc_info.value.status_code == 401
    assert "missing user ID" in exc_info.value.detail


@pytest.mark.asyncio
async def test_verify_token_missing_email():
    """Test that verify_token() raises HTTPException when token is missing email."""
    from jose import jwt
    from app.core.config import get_settings

    settings = get_settings()

    # Create token without email
    payload = {
        "sub": "user-id",
        "aud": "authenticated"
    }
    token = jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm="HS256")

    with pytest.raises(HTTPException) as exc_info:
        await verify_token(token)

    assert exc_info.value.status_code == 401
    assert "missing email" in exc_info.value.detail


@pytest.mark.asyncio
async def test_create_test_token():
    """Test that create_test_token() generates a valid token."""
    user_id = "test-id"
    email = "test@example.com"

    token = create_test_token(user_id, email)

    # Token should be a string
    assert isinstance(token, str)

    # Token should have 3 parts separated by dots (header.payload.signature)
    assert len(token.split('.')) == 3

    # Verify the created token works
    payload = await verify_token(token)
    assert payload["user_id"] == user_id
    assert payload["email"] == email


@pytest.mark.asyncio
async def test_get_current_user_with_valid_token():
    """Test that get_current_user() returns user data with valid token."""
    user_id = "test-user-123"
    email = "user@example.com"
    token = create_test_token(user_id, email)

    # Create mock credentials
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    # Get current user
    user = await get_current_user(credentials)

    assert user["user_id"] == user_id
    assert user["email"] == email


@pytest.mark.asyncio
async def test_get_current_user_with_invalid_token():
    """Test that get_current_user() raises HTTPException with invalid token."""
    # Create mock credentials with invalid token
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid_token")

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(credentials)

    assert exc_info.value.status_code == 401
