"""
Security module for JWT token verification and authentication.

This module provides:
- JWT token verification using Supabase JWT public key (ECC P-256)
- Token payload extraction (user_id, email)
- Authentication dependency for FastAPI endpoints
"""

import json
from typing import Dict

from jose import jwt, JWTError
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.config import get_settings

settings = get_settings()

# HTTP Bearer security scheme for FastAPI
# This will automatically extract the "Authorization: Bearer <token>" header
security = HTTPBearer()

# Parse the JWK public key from settings
try:
    jwk_public_key = json.loads(settings.SUPABASE_JWT_SECRET)
except json.JSONDecodeError:
    # Fallback for backward compatibility (if still using old secret format)
    jwk_public_key = None


async def verify_token(token: str) -> Dict[str, str]:
    """
    Verify Supabase JWT token and return payload.

    This function:
    - Decodes the JWT using the Supabase JWT secret
    - Verifies the token signature and expiration
    - Extracts user_id (sub) and email from the payload
    - Raises HTTPException if token is invalid or expired

    Args:
        token: JWT token string (without "Bearer " prefix)

    Returns:
        Dict containing:
        - user_id: User's unique identifier (UUID as string)
        - email: User's email address

    Raises:
        HTTPException: 401 Unauthorized if token is invalid or expired

    Example:
        >>> token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
        >>> payload = await verify_token(token)
        >>> print(payload)
        {'user_id': '123e4567-e89b-12d3-a456-426614174000', 'email': 'user@example.com'}
    """
    try:
        # Decode JWT token using ECC public key (ES256)
        # - The public key is a JWK from Supabase project settings
        # - Algorithm is ES256 (ECDSA with P-256 curve)
        # - Audience should be "authenticated" for user tokens
        payload = jwt.decode(
            token,
            jwk_public_key,
            algorithms=["ES256"],
            audience="authenticated"
        )

        # Extract user_id from 'sub' (subject) claim
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user ID",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Extract email from token payload
        email = payload.get("email")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing email",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return {
            "user_id": user_id,
            "email": email
        }

    except JWTError as e:
        # Token is invalid, expired, or signature doesn't match
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        # Catch any other unexpected errors
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token verification failed: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, str]:
    """
    FastAPI dependency to get the current authenticated user.

    This dependency:
    - Extracts the JWT token from the Authorization header
    - Verifies the token using verify_token()
    - Returns user information (user_id, email)
    - Raises 401 if token is missing or invalid

    Usage:
        @app.get("/protected")
        async def protected_route(user: dict = Depends(get_current_user)):
            return {"message": f"Hello {user['email']}"}

    Args:
        credentials: HTTPAuthorizationCredentials from HTTPBearer

    Returns:
        Dict containing:
        - user_id: User's unique identifier (UUID as string)
        - email: User's email address

    Raises:
        HTTPException: 401 Unauthorized if token is missing or invalid
    """
    # Extract the token from credentials
    # credentials.credentials contains the actual token string
    token = credentials.credentials

    # Verify the token and return user payload
    user = await verify_token(token)

    return user


# Note: Token creation has been removed since we use asymmetric keys (ES256)
# Tokens must be created by Supabase using the private key
# We only verify tokens using the public key
