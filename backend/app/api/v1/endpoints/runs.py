"""
Run Execution and History Endpoints

This module provides REST API endpoints for executing prompts with LLMs
and managing run history.

**Key Features:**
- Server-Sent Events (SSE) streaming for real-time responses
- Variable injection with validation
- Token and cost tracking
- Automatic retry logic for transient failures
- Complete run history with metadata
"""

import json
import asyncio
from typing import List, Optional, AsyncGenerator
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.deps import get_current_workspace, get_current_user_id
from app.models.run import RunCreate, RunResponse, SSEEvent, RunStatus
from app.crud import run as run_crud
from app.crud import api_key as api_key_crud
from app.crud.prompt import prompt_crud
from app.services.template_service import template_service
from app.services.api_key_service import api_key_service
from app.services.llm_service import llm_service
from app.services.providers.base import (
    InvalidAPIKeyError,
    InvalidRequestError,
    RateLimitError,
    NetworkError,
    TimeoutError as ProviderTimeoutError,
    ProviderAPIError
)


router = APIRouter()


@router.post("/prompts/{prompt_id}/run")
async def run_prompt(
    prompt_id: UUID,
    run_data: RunCreate,
    workspace_id: UUID = Depends(get_current_workspace),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    """
    Execute a prompt with variables and stream the response via Server-Sent Events (SSE).

    **Process Flow:**
    1. Validates the prompt exists
    2. Extracts and validates variables
    3. Injects variables into prompt template
    4. Fetches and decrypts API key for provider
    5. Streams LLM response via SSE
    6. Tracks token usage and cost
    7. Saves run history with complete metadata

    **Example Request:**
    ```json
    {
        "provider": "openai",
        "model": "gpt-3.5-turbo",
        "variables": {
            "name": "Alice",
            "topic": "AI"
        },
        "temperature": 0.7,
        "max_tokens": 2000
    }
    ```

    **SSE Event Format:**

    The response is streamed using Server-Sent Events. Each event has a type and data:

    **Start Event:**
    ```
    event: start
    data: {"run_id": "123e4567-e89b-12d3-a456-426614174000", "status": "running"}
    ```

    **Chunk Events (multiple):**
    ```
    event: chunk
    data: {"text": "Hello"}

    event: chunk
    data: {"text": " world"}
    ```

    **End Event:**
    ```
    event: end
    data: {
        "run_id": "123e4567-e89b-12d3-a456-426614174000",
        "status": "completed",
        "metadata": {
            "prompt_tokens": 50,
            "completion_tokens": 150,
            "total_tokens": 200,
            "cost": 0.0004,
            "duration_ms": 1250
        }
    }
    ```

    **Error Event:**
    ```
    event: error
    data: {"message": "Invalid API key"}
    ```

    **Client Implementation:**

    JavaScript example:
    ```javascript
    const eventSource = new EventSource('/api/v1/runs/prompts/{prompt_id}/run');

    eventSource.addEventListener('start', (e) => {
        const data = JSON.parse(e.data);
        console.log('Started:', data.run_id);
    });

    eventSource.addEventListener('chunk', (e) => {
        const data = JSON.parse(e.data);
        console.log('Chunk:', data.text);
    });

    eventSource.addEventListener('end', (e) => {
        const data = JSON.parse(e.data);
        console.log('Completed:', data.metadata);
        eventSource.close();
    });

    eventSource.addEventListener('error', (e) => {
        const data = JSON.parse(e.data);
        console.error('Error:', data.message);
        eventSource.close();
    });
    ```

    **Error Handling:**
    - Invalid API key: Returns error event immediately
    - Missing variables: Returns error event before execution
    - Rate limits: Retries automatically (max 3 attempts)
    - Network errors: Retries with exponential backoff
    """
    # Create the streaming response generator
    async def generate_stream() -> AsyncGenerator[str, None]:
        run_id = None
        prompt_text = None
        full_response = ""
        start_time = datetime.utcnow()

        try:
            # 1. Fetch prompt from database
            prompt = await prompt_crud.get_by_id(db=db, prompt_id=prompt_id, workspace_id=workspace_id)
            if not prompt:
                yield _format_sse_event("error", {"message": "Prompt not found"})
                return

            prompt_text = prompt.content

            # 2. Validate variables
            is_valid, missing_vars = template_service.validate_variables(
                content=prompt_text,
                variables=run_data.variables
            )

            if not is_valid:
                yield _format_sse_event("error", {
                    "message": f"Missing required variables: {', '.join(missing_vars)}"
                })
                return

            # 3. Inject variables into prompt
            final_prompt = template_service.inject_variables(
                content=prompt_text,
                variables=run_data.variables
            )

            # 4. Get API key for provider
            api_key = await api_key_crud.get_default(
                db=db,
                workspace_id=workspace_id,
                provider=run_data.provider.value
            )

            if not api_key:
                yield _format_sse_event("error", {
                    "message": f"No default API key found for provider: {run_data.provider.value}"
                })
                return

            if not api_key.is_active:
                yield _format_sse_event("error", {
                    "message": "API key is inactive"
                })
                return

            # 5. Decrypt API key
            try:
                decrypted_key = api_key_service.decrypt(api_key.encrypted_key)
            except Exception as e:
                yield _format_sse_event("error", {
                    "message": f"Failed to decrypt API key: {str(e)}"
                })
                return

            # 6. Create run record
            run = await run_crud.create(
                db=db,
                workspace_id=workspace_id,
                prompt_id=prompt_id,
                user_id=user_id,
                provider=run_data.provider.value,
                model=run_data.model,
                variables=run_data.variables,
                prompt_text=final_prompt,
                status=RunStatus.RUNNING.value
            )
            run_id = run.id

            # 7. Send start event
            yield _format_sse_event("start", {
                "run_id": str(run_id),
                "status": "running"
            })

            # 8. Stream LLM response
            try:
                async for chunk in llm_service.generate_stream(
                    provider_name=run_data.provider.value,
                    api_key=decrypted_key,
                    model=run_data.model,
                    prompt=final_prompt,
                    temperature=run_data.temperature,
                    max_tokens=run_data.max_tokens
                ):
                    full_response += chunk
                    yield _format_sse_event("chunk", {"text": chunk})

                # 9. Calculate metadata
                end_time = datetime.utcnow()
                duration_ms = int((end_time - start_time).total_seconds() * 1000)

                prompt_tokens = llm_service.count_tokens(
                    provider_name=run_data.provider.value,
                    model=run_data.model,
                    text=final_prompt
                )
                completion_tokens = llm_service.count_tokens(
                    provider_name=run_data.provider.value,
                    model=run_data.model,
                    text=full_response
                )
                total_tokens = prompt_tokens + completion_tokens

                cost = llm_service.calculate_cost(
                    provider_name=run_data.provider.value,
                    model=run_data.model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens
                )

                # 10. Update run record
                await run_crud.complete_run(
                    db=db,
                    id=run_id,
                    workspace_id=workspace_id,
                    response_text=full_response,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    cost=cost,
                    duration_ms=duration_ms
                )

                # 11. Send end event
                yield _format_sse_event("end", {
                    "run_id": str(run_id),
                    "status": "completed",
                    "metadata": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": total_tokens,
                        "cost": cost,
                        "duration_ms": duration_ms
                    }
                })

            except InvalidAPIKeyError as e:
                error_msg = "Invalid API key. Please check your API key configuration."
                if run_id:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="invalid_api_key"
                    )
                yield _format_sse_event("error", {"message": error_msg})

            except RateLimitError as e:
                error_msg = "Rate limit exceeded. Please try again later."
                if run_id:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="rate_limit"
                    )
                yield _format_sse_event("error", {"message": error_msg})

            except (NetworkError, ProviderTimeoutError) as e:
                error_msg = "Network error or timeout. Please try again."
                if run_id:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="network_error"
                    )
                yield _format_sse_event("error", {"message": error_msg})

            except InvalidRequestError as e:
                error_msg = f"Invalid request: {str(e)}"
                if run_id:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="invalid_request"
                    )
                yield _format_sse_event("error", {"message": error_msg})

            except ProviderAPIError as e:
                error_msg = f"Provider API error: {str(e)}"
                if run_id:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="provider_error"
                    )
                yield _format_sse_event("error", {"message": error_msg})

        except Exception as e:
            # Unexpected error
            error_msg = f"Unexpected error: {str(e)}"
            if run_id:
                try:
                    await run_crud.fail_run(
                        db=db,
                        id=run_id,
                        workspace_id=workspace_id,
                        error_message=error_msg,
                        error_code="internal_error"
                    )
                except Exception:
                    pass  # Don't fail if we can't update the run
            yield _format_sse_event("error", {"message": error_msg})

    # Return streaming response with SSE headers
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        }
    )


@router.get("/", response_model=List[RunResponse])
async def list_runs(
    status: Optional[str] = None,
    prompt_id: Optional[UUID] = None,
    limit: int = 50,
    offset: int = 0,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> List[RunResponse]:
    """
    List runs for the workspace with optional filters.

    Filters:
    - status: Filter by run status (running, completed, failed)
    - prompt_id: Filter by prompt ID
    - limit: Maximum number of runs to return (default: 50, max: 100)
    - offset: Number of runs to skip for pagination (default: 0)

    Results are sorted by created_at DESC (newest first).
    """
    # Validate limit
    if limit > 100:
        limit = 100

    # Build filters
    filters = {}
    if status:
        filters["status"] = status
    if prompt_id:
        filters["prompt_id"] = prompt_id

    runs = await run_crud.list_runs(
        db=db,
        workspace_id=workspace_id,
        filters=filters,
        limit=limit,
        offset=offset
    )

    return [
        RunResponse(
            id=run.id,
            workspace_id=run.workspace_id,
            prompt_id=run.prompt_id,
            flow_id=run.flow_id,
            user_id=run.user_id,
            provider=run.provider,
            model=run.model,
            variables=run.variables,
            prompt_text=run.prompt_text,
            response_text=run.response_text,
            status=run.status,
            error_message=run.error_message,
            error_code=run.error_code,
            prompt_tokens=run.prompt_tokens,
            completion_tokens=run.completion_tokens,
            total_tokens=run.total_tokens,
            cost=run.cost,
            duration_ms=run.duration_ms,
            created_at=run.created_at,
            updated_at=run.updated_at
        )
        for run in runs
    ]


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: UUID,
    workspace_id: UUID = Depends(get_current_workspace),
    db: AsyncSession = Depends(get_db)
) -> RunResponse:
    """
    Get a single run by ID.
    """
    run = await run_crud.get(db=db, id=run_id, workspace_id=workspace_id)

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found"
        )

    return RunResponse(
        id=run.id,
        workspace_id=run.workspace_id,
        prompt_id=run.prompt_id,
        flow_id=run.flow_id,
        user_id=run.user_id,
        provider=run.provider,
        model=run.model,
        variables=run.variables,
        prompt_text=run.prompt_text,
        response_text=run.response_text,
        status=run.status,
        error_message=run.error_message,
        error_code=run.error_code,
        prompt_tokens=run.prompt_tokens,
        completion_tokens=run.completion_tokens,
        total_tokens=run.total_tokens,
        cost=run.cost,
        duration_ms=run.duration_ms,
        created_at=run.created_at,
        updated_at=run.updated_at
    )


def _format_sse_event(event_type: str, data: dict) -> str:
    """
    Format a Server-Sent Event.

    Format:
        event: <event_type>
        data: <json_data>
        \n
    """
    return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"
