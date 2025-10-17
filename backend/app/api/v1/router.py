"""
Main API router for version 1.

This module aggregates all API endpoint routers and provides a single
api_router that can be included in the FastAPI application.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, prompts, api_keys, runs

# Create main API router
api_router = APIRouter()

# Include authentication endpoints with /auth prefix
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["authentication"]
)

# Include prompts endpoints with /prompts prefix
api_router.include_router(
    prompts.router,
    prefix="/prompts",
    tags=["prompts"]
)

# Include API keys endpoints with /api-keys prefix
api_router.include_router(
    api_keys.router,
    prefix="/api-keys",
    tags=["api-keys"]
)

# Include runs endpoints with /runs prefix
api_router.include_router(
    runs.router,
    prefix="/runs",
    tags=["runs"]
)
