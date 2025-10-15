"""
Main API router for version 1.

This module aggregates all API endpoint routers and provides a single
api_router that can be included in the FastAPI application.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth

# Create main API router
api_router = APIRouter()

# Include authentication endpoints with /auth prefix
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["authentication"]
)

# Future routers will be included here
# Example:
# from app.api.v1.endpoints import prompts
# api_router.include_router(
#     prompts.router,
#     prefix="/prompts",
#     tags=["prompts"]
# )
