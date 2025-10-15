"""
Authentication API endpoints.

This module provides REST API endpoints for user authentication:
- POST /register: Register a new user
- POST /login: Authenticate an existing user
- POST /logout: Sign out the current user
- GET /me: Get current user information
"""

from typing import Dict

from fastapi import APIRouter, HTTPException, status, Depends

from app.models.user import RegisterRequest, LoginRequest, TokenResponse, UserResponse
from app.services.auth_service import auth_service
from app.core.security import get_current_user

# Create API router with authentication tag
router = APIRouter(tags=["authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with email and password. Returns authentication tokens."
)
async def register(request: RegisterRequest) -> TokenResponse:
    """
    Register a new user.

    This endpoint:
    - Creates a new user in Supabase Auth
    - Automatically creates a profile and default workspace (via database trigger)
    - Returns access and refresh tokens

    Args:
        request: RegisterRequest with email and password

    Returns:
        TokenResponse with access_token, refresh_token, and token_type

    Raises:
        HTTPException: 400 Bad Request if:
            - Email already exists
            - Password is too weak
            - Invalid email format
            - Other validation errors

    Example:
        ```
        POST /api/v1/auth/register
        {
            "email": "user@example.com",
            "password": "password123"
        }
        ```

        Response:
        ```
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer"
        }
        ```
    """
    try:
        # Call auth service to register user
        tokens = await auth_service.sign_up(request.email, request.password)

        # Return tokens with bearer type
        return TokenResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type="bearer"
        )

    except HTTPException:
        # Re-raise HTTPException from auth service
        raise
    except Exception as e:
        # Catch any unexpected errors
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Registration failed: {str(e)}"
        )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Login user",
    description="Authenticate a user with email and password. Returns authentication tokens."
)
async def login(request: LoginRequest) -> TokenResponse:
    """
    Authenticate an existing user.

    This endpoint:
    - Verifies user credentials against Supabase Auth
    - Returns access and refresh tokens if credentials are valid

    Args:
        request: LoginRequest with email and password

    Returns:
        TokenResponse with access_token, refresh_token, and token_type

    Raises:
        HTTPException: 401 Unauthorized if:
            - Email or password is incorrect
            - Account doesn't exist

    Example:
        ```
        POST /api/v1/auth/login
        {
            "email": "user@example.com",
            "password": "password123"
        }
        ```

        Response:
        ```
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer"
        }
        ```
    """
    try:
        # Call auth service to authenticate user
        tokens = await auth_service.sign_in(request.email, request.password)

        # Return tokens with bearer type
        return TokenResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type="bearer"
        )

    except HTTPException:
        # Re-raise HTTPException from auth service
        raise
    except Exception as e:
        # Catch any unexpected errors
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Logout user",
    description="Sign out the current user and invalidate their session."
)
async def logout(current_user: Dict[str, str] = Depends(get_current_user)) -> Dict[str, str]:
    """
    Sign out the current user.

    This endpoint:
    - Requires authentication (JWT token in Authorization header)
    - Invalidates the current session in Supabase Auth

    Args:
        current_user: Current authenticated user (injected by dependency)

    Returns:
        Success message

    Raises:
        HTTPException: 401 Unauthorized if token is missing or invalid

    Example:
        ```
        POST /api/v1/auth/logout
        Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
        ```

        Response:
        ```
        {
            "message": "Logged out successfully"
        }
        ```
    """
    try:
        # Call auth service to sign out user
        await auth_service.sign_out()

        return {"message": "Logged out successfully"}

    except Exception as e:
        # Log error but still return success
        # Sign out failures are not critical
        print(f"Logout warning: {str(e)}")
        return {"message": "Logged out successfully"}


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user",
    description="Get information about the currently authenticated user."
)
async def get_me(current_user: Dict[str, str] = Depends(get_current_user)) -> UserResponse:
    """
    Get current user information.

    This endpoint:
    - Requires authentication (JWT token in Authorization header)
    - Returns user information from the JWT token

    Args:
        current_user: Current authenticated user (injected by dependency)

    Returns:
        UserResponse with user id and email

    Raises:
        HTTPException: 401 Unauthorized if token is missing or invalid

    Example:
        ```
        GET /api/v1/auth/me
        Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
        ```

        Response:
        ```
        {
            "id": "123e4567-e89b-12d3-a456-426614174000",
            "email": "user@example.com"
        }
        ```
    """
    # Return user information from token payload
    return UserResponse(
        id=current_user["user_id"],
        email=current_user["email"]
    )
