"""
API Key Management Endpoints

This module provides REST API endpoints for managing LLM provider API keys.
All keys are encrypted using AES-256 before storage and masked when returned.

Supported providers:
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude 3)
- Google (Gemini)
"""

from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.deps import get_current_workspace
from app.models.api_key import (
    APIKeyCreate,
    APIKeyUpdate,
    APIKeyResponse,
    APIKeyTestResponse
)
from app.crud import api_key as api_key_crud
from app.services.api_key_service import api_key_service
from app.services.provider_factory import ProviderFactory


router = APIRouter()


@router.post("/", response_model=APIKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    api_key_data: APIKeyCreate,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> APIKeyResponse:
    """
    Create a new API key for the workspace.

    The API key will be encrypted using AES-256 encryption before storage.
    The key is masked in the response for security.

    **Example Request:**
    ```json
    {
        "provider": "openai",
        "name": "My OpenAI Key",
        "api_key": "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "is_default": true
    }
    ```

    **Example Response:**
    ```json
    {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "workspace_id": "workspace-uuid",
        "provider": "openai",
        "name": "My OpenAI Key",
        "masked_key": "sk-***************************xxxx",
        "is_default": true,
        "is_active": true,
        "connection_status": "untested",
        "last_tested_at": null,
        "created_at": "2025-10-17T10:30:00Z",
        "updated_at": "2025-10-17T10:30:00Z"
    }
    ```

    **Security:**
    - API keys are encrypted using Fernet (AES-256) before storage
    - Only masked keys are returned in responses
    - Keys are never logged or exposed in error messages
    """
    try:
        # Encrypt the API key
        encrypted_key = api_key_service.encrypt(api_key_data.api_key)

        # Create in database
        api_key = await api_key_crud.create(
            db=db,
            workspace_id=workspace_id,
            provider=api_key_data.provider.value,
            name=api_key_data.name,
            encrypted_key=encrypted_key,
            is_default=api_key_data.is_default
        )

        # Mask the key for response
        masked_key = api_key_service.mask_key(api_key_data.api_key)

        return APIKeyResponse(
            id=api_key.id,
            workspace_id=api_key.workspace_id,
            provider=api_key.provider,
            name=api_key.name,
            masked_key=masked_key,
            is_default=api_key.is_default,
            is_active=api_key.is_active,
            connection_status=api_key.connection_status,
            last_tested_at=api_key.last_tested_at,
            created_at=api_key.created_at,
            updated_at=api_key.updated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create API key: {str(e)}"
        )


@router.get("/", response_model=List[APIKeyResponse])
async def list_api_keys(
    provider: str | None = None,
    is_active: bool | None = None,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> List[APIKeyResponse]:
    """
    List all API keys for the workspace.

    Keys are returned with masked values for security.
    """
    api_keys = await api_key_crud.list(
        db=db,
        workspace_id=workspace_id,
        provider=provider,
        is_active=is_active
    )

    # Build responses with masked keys
    responses = []
    for api_key in api_keys:
        # Decrypt to mask (we don't return decrypted value)
        try:
            decrypted = api_key_service.decrypt(api_key.encrypted_key)
            masked_key = api_key_service.mask_key(decrypted)
        except Exception:
            masked_key = "***ERROR***"

        responses.append(APIKeyResponse(
            id=api_key.id,
            workspace_id=api_key.workspace_id,
            provider=api_key.provider,
            name=api_key.name,
            masked_key=masked_key,
            is_default=api_key.is_default,
            is_active=api_key.is_active,
            connection_status=api_key.connection_status,
            last_tested_at=api_key.last_tested_at,
            created_at=api_key.created_at,
            updated_at=api_key.updated_at
        ))

    return responses


@router.get("/{api_key_id}", response_model=APIKeyResponse)
async def get_api_key(
    api_key_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> APIKeyResponse:
    """
    Get a specific API key by ID.

    Key is returned with masked value for security.
    """
    api_key = await api_key_crud.get(db=db, id=api_key_id, workspace_id=workspace_id)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

    # Decrypt to mask
    try:
        decrypted = api_key_service.decrypt(api_key.encrypted_key)
        masked_key = api_key_service.mask_key(decrypted)
    except Exception:
        masked_key = "***ERROR***"

    return APIKeyResponse(
        id=api_key.id,
        workspace_id=api_key.workspace_id,
        provider=api_key.provider,
        name=api_key.name,
        masked_key=masked_key,
        is_default=api_key.is_default,
        is_active=api_key.is_active,
        connection_status=api_key.connection_status,
        last_tested_at=api_key.last_tested_at,
        created_at=api_key.created_at,
        updated_at=api_key.updated_at
    )


@router.patch("/{api_key_id}", response_model=APIKeyResponse)
async def update_api_key(
    api_key_id: UUID,
    api_key_update: APIKeyUpdate,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> APIKeyResponse:
    """
    Update an API key.

    Can update name, is_default, or is_active status.
    Cannot update the actual key value or provider.
    """
    # Prepare update data
    update_data = api_key_update.model_dump(exclude_unset=True)

    # If updating the key itself, encrypt it
    if "api_key" in update_data and update_data["api_key"]:
        update_data["encrypted_key"] = api_key_service.encrypt(update_data["api_key"])
        del update_data["api_key"]

    api_key = await api_key_crud.update_key(
        db=db,
        id=api_key_id,
        workspace_id=workspace_id,
        **update_data
    )

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

    # Decrypt to mask
    try:
        decrypted = api_key_service.decrypt(api_key.encrypted_key)
        masked_key = api_key_service.mask_key(decrypted)
    except Exception:
        masked_key = "***ERROR***"

    return APIKeyResponse(
        id=api_key.id,
        workspace_id=api_key.workspace_id,
        provider=api_key.provider,
        name=api_key.name,
        masked_key=masked_key,
        is_default=api_key.is_default,
        is_active=api_key.is_active,
        connection_status=api_key.connection_status,
        last_tested_at=api_key.last_tested_at,
        created_at=api_key.created_at,
        updated_at=api_key.updated_at
    )


@router.delete("/{api_key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    api_key_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete (deactivate) an API key.

    This is a soft delete - the key is marked as inactive.
    """
    success = await api_key_crud.delete(db=db, id=api_key_id, workspace_id=workspace_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

    return None


@router.post("/{api_key_id}/test", response_model=APIKeyTestResponse)
async def test_api_key_connection(
    api_key_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> APIKeyTestResponse:
    """
    Test an API key by making a minimal API call to the provider.

    Updates the connection_status field based on the result.
    """
    # Get the API key
    api_key = await api_key_crud.get(db=db, id=api_key_id, workspace_id=workspace_id)

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )

    # Decrypt the key
    try:
        decrypted_key = api_key_service.decrypt(api_key.encrypted_key)
    except Exception as e:
        await api_key_crud.update_connection_status(
            db=db,
            id=api_key_id,
            workspace_id=workspace_id,
            status="error"
        )
        return APIKeyTestResponse(
            success=False,
            message=f"Failed to decrypt API key: {str(e)}"
        )

    # Test the connection by making a minimal request
    try:
        factory = ProviderFactory()
        provider = factory.create_provider(api_key.provider, decrypted_key)

        # Get model config to verify the provider is properly configured
        # This doesn't make an API call but validates the setup
        config = provider.get_model_config("test")

        # Try a minimal streaming request with very low tokens
        test_prompt = "Hi"
        chunk_received = False

        async for chunk in provider.stream_completion(
            prompt=test_prompt,
            model=_get_test_model(api_key.provider),
            max_tokens=1,
            temperature=0
        ):
            chunk_received = True
            break  # Just need to verify we can get one chunk

        if chunk_received:
            # Success - update status
            await api_key_crud.update_connection_status(
                db=db,
                id=api_key_id,
                workspace_id=workspace_id,
                status="active"
            )
            return APIKeyTestResponse(
                success=True,
                message="Connection successful"
            )
        else:
            await api_key_crud.update_connection_status(
                db=db,
                id=api_key_id,
                workspace_id=workspace_id,
                status="error"
            )
            return APIKeyTestResponse(
                success=False,
                message="No response received from provider"
            )

    except Exception as e:
        # Update status to error
        await api_key_crud.update_connection_status(
            db=db,
            id=api_key_id,
            workspace_id=workspace_id,
            status="error"
        )

        error_message = str(e)
        if "api key" in error_message.lower() or "unauthorized" in error_message.lower():
            error_message = "Invalid API key"
        elif "rate limit" in error_message.lower():
            error_message = "Rate limit exceeded"
        elif "network" in error_message.lower() or "connection" in error_message.lower():
            error_message = "Network error"

        return APIKeyTestResponse(
            success=False,
            message=error_message
        )


def _get_test_model(provider: str) -> str:
    """Get the cheapest/fastest model for testing connection."""
    if provider == "openai":
        return "gpt-3.5-turbo"
    elif provider == "anthropic":
        return "claude-3-haiku-20240307"
    elif provider == "google":
        return "gemini-pro"
    else:
        raise ValueError(f"Unknown provider: {provider}")
