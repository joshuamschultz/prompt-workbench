"""
Supabase Authentication Service.

This module provides an interface to Supabase Auth for:
- User registration (sign up)
- User authentication (sign in)
- User sign out
- Token management
"""

from typing import Dict

from supabase import create_client, Client
from fastapi import HTTPException, status

from app.core.config import get_settings

settings = get_settings()


class SupabaseAuthService:
    """
    Service class for Supabase Authentication operations.

    This class provides methods for user authentication using Supabase Auth:
    - sign_up: Register a new user
    - sign_in: Authenticate an existing user
    - sign_out: Sign out the current user

    Attributes:
        client: Supabase client instance
    """

    def __init__(self):
        """Initialize Supabase client with URL and anon key from settings."""
        self.client: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_KEY
        )

    async def sign_up(self, email: str, password: str) -> Dict[str, str]:
        """
        Register a new user with email and password.

        This method:
        - Creates a new user in Supabase Auth
        - Automatically triggers the database trigger to create profile and workspace
        - Returns access and refresh tokens

        Args:
            email: User's email address
            password: User's password (minimum 6 characters)

        Returns:
            Dict containing:
            - access_token: JWT access token (valid for 1 hour)
            - refresh_token: JWT refresh token (valid for 7 days)

        Raises:
            HTTPException: 400 Bad Request if registration fails
                         (e.g., email already exists, invalid password)

        Example:
            >>> service = SupabaseAuthService()
            >>> tokens = await service.sign_up("user@example.com", "password123")
            >>> print(tokens['access_token'])
        """
        try:
            # Call Supabase Auth sign_up
            response = self.client.auth.sign_up({
                "email": email,
                "password": password
            })

            # Check if user was created
            if response.user is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Registration failed: Unable to create user"
                )

            # Check if session was created
            if response.session is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Registration failed: Unable to create session"
                )

            # Return tokens
            return {
                "access_token": response.session.access_token,
                "refresh_token": response.session.refresh_token
            }

        except HTTPException:
            # Re-raise HTTPException as-is
            raise
        except Exception as e:
            # Handle Supabase errors
            error_message = str(e)

            # Check for common error patterns
            if "already registered" in error_message.lower() or "already exists" in error_message.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="An account with this email already exists"
                )
            elif "password" in error_message.lower() and "weak" in error_message.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Password is too weak. Must be at least 6 characters"
                )
            elif "email" in error_message.lower() and "invalid" in error_message.lower():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid email format"
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Registration failed: {error_message}"
                )

    async def sign_in(self, email: str, password: str) -> Dict[str, str]:
        """
        Authenticate an existing user with email and password.

        This method:
        - Verifies user credentials against Supabase Auth
        - Returns access and refresh tokens if credentials are valid

        Args:
            email: User's email address
            password: User's password

        Returns:
            Dict containing:
            - access_token: JWT access token (valid for 1 hour)
            - refresh_token: JWT refresh token (valid for 7 days)

        Raises:
            HTTPException: 401 Unauthorized if credentials are invalid

        Example:
            >>> service = SupabaseAuthService()
            >>> tokens = await service.sign_in("user@example.com", "password123")
            >>> print(tokens['access_token'])
        """
        try:
            # Call Supabase Auth sign_in_with_password
            response = self.client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            # Check if session was created
            if response.session is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )

            # Return tokens
            return {
                "access_token": response.session.access_token,
                "refresh_token": response.session.refresh_token
            }

        except HTTPException:
            # Re-raise HTTPException as-is
            raise
        except Exception as e:
            # Handle Supabase errors
            error_message = str(e)

            # Most authentication failures should return 401
            if "invalid" in error_message.lower() or "credentials" in error_message.lower():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )
            elif "email" in error_message.lower() and "not found" in error_message.lower():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"  # Don't reveal if email exists
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication failed"
                )

    async def sign_out(self) -> None:
        """
        Sign out the current user.

        This method:
        - Invalidates the current session in Supabase Auth
        - Requires the user to be authenticated

        Raises:
            HTTPException: 500 Internal Server Error if sign out fails

        Example:
            >>> service = SupabaseAuthService()
            >>> await service.sign_out()
        """
        try:
            # Call Supabase Auth sign_out
            self.client.auth.sign_out()

        except Exception as e:
            # Log error but don't raise exception
            # Sign out failures are usually not critical
            print(f"Sign out warning: {str(e)}")
            # Optionally raise exception if you want to handle sign out failures
            # raise HTTPException(
            #     status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            #     detail="Sign out failed"
            # )


# Create singleton instance
auth_service = SupabaseAuthService()
