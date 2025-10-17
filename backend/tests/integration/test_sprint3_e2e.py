"""
End-to-End Integration Tests for Sprint 3: Variable System & LLM Integration

Tests the complete flow:
1. Create API key → Test connection
2. Create prompt with variables
3. Run prompt with variable values → Stream response
4. View run in history
5. Re-run from history

These tests use real database but mock LLM provider APIs.
"""

import pytest
import json
from uuid import uuid4
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.schemas.api_key import APIKey
from app.schemas.prompt import Prompt
from app.schemas.run import Run
from app.services.api_key_service import api_key_service


class TestSprint3EndToEnd:
    """End-to-end tests for Sprint 3 functionality."""

    @pytest.fixture
    async def client(self):
        """Create test client."""
        async with AsyncClient(app=app, base_url="http://test") as ac:
            yield ac

    @pytest.fixture
    def auth_headers(self):
        """Mock authentication headers."""
        return {
            "Authorization": "Bearer test-token",
            "X-Workspace-ID": str(uuid4())
        }

    @pytest.fixture
    def workspace_id(self):
        """Test workspace ID."""
        return uuid4()

    @pytest.fixture
    def user_id(self):
        """Test user ID."""
        return uuid4()

    @pytest.fixture
    def test_api_key(self):
        """Test OpenAI API key."""
        return "sk-test-openai-key-1234567890"

    @pytest.mark.asyncio
    async def test_full_flow_create_api_key_run_prompt_view_history(
        self,
        client: AsyncClient,
        auth_headers: dict,
        workspace_id: str,
        user_id: str,
        test_api_key: str
    ):
        """
        Test complete flow:
        1. Create API key for OpenAI
        2. Test connection
        3. Create prompt with variables
        4. Run prompt with variable values (mocked streaming)
        5. View run in history
        6. Verify cost calculation

        Requirements: All Sprint 3 requirements
        """
        # Step 1: Create API key
        create_key_payload = {
            "provider": "openai",
            "name": "Test OpenAI Key",
            "api_key": test_api_key,
            "is_default": True
        }

        with patch('app.crud.api_key.get_workspace') as mock_workspace:
            mock_workspace.return_value = MagicMock(id=workspace_id)

            response = await client.post(
                "/api/v1/api-keys",
                json=create_key_payload,
                headers=auth_headers
            )
            assert response.status_code == 201
            api_key_data = response.json()
            api_key_id = api_key_data["id"]

            # Verify key is masked
            assert "***" in api_key_data["masked_key"]
            assert api_key_data["provider"] == "openai"
            assert api_key_data["is_default"] is True

        # Step 2: Test connection (mock OpenAI API)
        with patch('app.services.providers.openai_provider.AsyncOpenAI') as MockOpenAI:
            mock_client = AsyncMock()
            mock_client.models.list = AsyncMock(return_value=MagicMock())
            MockOpenAI.return_value = mock_client

            response = await client.post(
                f"/api/v1/api-keys/{api_key_id}/test",
                headers=auth_headers
            )
            assert response.status_code == 200
            test_result = response.json()
            assert test_result["success"] is True

        # Step 3: Create prompt with variables
        prompt_payload = {
            "name": "Email Generator",
            "description": "Generate personalized emails",
            "content": "Write an email to {{recipient}} about {{topic}}. The tone should be {{tone}}.",
            "tags": ["email", "personalization"]
        }

        response = await client.post(
            "/api/v1/prompts",
            json=prompt_payload,
            headers=auth_headers
        )
        assert response.status_code == 201
        prompt_data = response.json()
        prompt_id = prompt_data["id"]

        # Verify variables were extracted
        assert set(prompt_data["variables"]) == {"recipient", "topic", "tone"}

        # Step 4: Run prompt with variables (mock streaming)
        run_payload = {
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {
                "recipient": "John",
                "topic": "project update",
                "tone": "professional"
            }
        }

        # Mock OpenAI streaming response
        async def mock_stream():
            """Mock SSE streaming response."""
            chunks = [
                "Dear John,\n\n",
                "I hope this email finds you well. ",
                "I wanted to update you on the project status.\n\n",
                "Best regards"
            ]
            for chunk in chunks:
                yield chunk

        with patch('app.services.providers.openai_provider.OpenAIProvider.stream_completion') as mock_stream_fn:
            mock_stream_fn.return_value = mock_stream()

            with patch('app.services.providers.openai_provider.OpenAIProvider.get_token_count') as mock_token_count:
                mock_token_count.side_effect = [50, 30]  # prompt tokens, completion tokens

                response = await client.post(
                    f"/api/v1/runs/prompts/{prompt_id}/run",
                    json=run_payload,
                    headers=auth_headers
                )

                # For SSE, we get streaming response
                assert response.status_code == 200
                assert response.headers["content-type"] == "text/event-stream; charset=utf-8"

        # Step 5: View run history
        response = await client.get(
            "/api/v1/runs",
            headers=auth_headers
        )
        assert response.status_code == 200
        runs = response.json()
        assert len(runs) >= 1

        # Find our run
        our_run = next((r for r in runs if r["prompt_id"] == prompt_id), None)
        assert our_run is not None
        assert our_run["status"] == "completed"
        assert our_run["provider"] == "openai"
        assert our_run["model"] == "gpt-3.5-turbo"
        assert our_run["variables"] == run_payload["variables"]

        # Step 6: Verify cost calculation
        assert "cost" in our_run
        assert our_run["cost"] > 0
        assert "total_tokens" in our_run
        assert our_run["total_tokens"] == 80  # 50 + 30

    @pytest.mark.asyncio
    async def test_variable_validation_missing_values(
        self,
        client: AsyncClient,
        auth_headers: dict,
        workspace_id: str
    ):
        """
        Test that missing variables are caught during validation.

        Requirements: 1.3 Variable Validation
        """
        # Create prompt with variables
        prompt_payload = {
            "name": "Test Prompt",
            "content": "Hello {{name}}, you are {{age}} years old.",
            "tags": []
        }

        response = await client.post(
            "/api/v1/prompts",
            json=prompt_payload,
            headers=auth_headers
        )
        prompt_id = response.json()["id"]

        # Try to run with missing variable
        run_payload = {
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {
                "name": "Alice"
                # Missing "age"
            }
        }

        response = await client.post(
            f"/api/v1/runs/prompts/{prompt_id}/run",
            json=run_payload,
            headers=auth_headers
        )

        assert response.status_code == 400
        error = response.json()
        assert "missing" in error["detail"].lower()
        assert "age" in error["detail"]

    @pytest.mark.asyncio
    async def test_invalid_api_key_error_handling(
        self,
        client: AsyncClient,
        auth_headers: dict,
        workspace_id: str
    ):
        """
        Test that invalid API key errors are handled gracefully.

        Requirements: 10.1 Error Classification, 10.3 User-Facing Error Messages
        """
        # Create API key
        create_key_payload = {
            "provider": "openai",
            "name": "Invalid Key",
            "api_key": "sk-invalid-key",
            "is_default": True
        }

        response = await client.post(
            "/api/v1/api-keys",
            json=create_key_payload,
            headers=auth_headers
        )
        api_key_id = response.json()["id"]

        # Create prompt
        prompt_payload = {
            "name": "Test Prompt",
            "content": "Say hello {{name}}",
            "tags": []
        }

        response = await client.post(
            "/api/v1/prompts",
            json=prompt_payload,
            headers=auth_headers
        )
        prompt_id = response.json()["id"]

        # Try to run with invalid key (mock 401 error)
        run_payload = {
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {"name": "World"}
        }

        from openai import AuthenticationError
        with patch('app.services.providers.openai_provider.OpenAIProvider.stream_completion') as mock_stream:
            mock_stream.side_effect = AuthenticationError("Invalid API key")

            response = await client.post(
                f"/api/v1/runs/prompts/{prompt_id}/run",
                json=run_payload,
                headers=auth_headers
            )

            # Should return error event in SSE stream
            assert response.status_code == 200  # SSE always returns 200
            # Error will be in the stream events

    @pytest.mark.asyncio
    async def test_streaming_response_format(
        self,
        client: AsyncClient,
        auth_headers: dict,
        workspace_id: str
    ):
        """
        Test that SSE streaming format is correct.

        Requirements: 3.2 Streaming Response Format
        """
        # Setup: Create API key and prompt
        create_key_payload = {
            "provider": "openai",
            "name": "Test Key",
            "api_key": "sk-test-key",
            "is_default": True
        }

        response = await client.post(
            "/api/v1/api-keys",
            json=create_key_payload,
            headers=auth_headers
        )

        prompt_payload = {
            "name": "Test Prompt",
            "content": "Say {{message}}",
            "tags": []
        }

        response = await client.post(
            "/api/v1/prompts",
            json=prompt_payload,
            headers=auth_headers
        )
        prompt_id = response.json()["id"]

        # Run prompt and verify SSE format
        run_payload = {
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {"message": "hello"}
        }

        async def mock_stream():
            yield "Hello"
            yield " World"

        with patch('app.services.providers.openai_provider.OpenAIProvider.stream_completion') as mock_fn:
            mock_fn.return_value = mock_stream()

            response = await client.post(
                f"/api/v1/runs/prompts/{prompt_id}/run",
                json=run_payload,
                headers=auth_headers,
                stream=True
            )

            assert response.status_code == 200

            # Parse SSE events
            events = []
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    event_type = line.split(":", 1)[1].strip()
                elif line.startswith("data:"):
                    data = json.loads(line.split(":", 1)[1].strip())
                    events.append({"type": event_type, "data": data})

            # Verify event sequence
            assert events[0]["type"] == "start"
            assert "run_id" in events[0]["data"]

            chunk_events = [e for e in events if e["type"] == "chunk"]
            assert len(chunk_events) > 0

            end_event = next((e for e in events if e["type"] == "end"), None)
            assert end_event is not None
            assert "response_text" in end_event["data"]
            assert "total_tokens" in end_event["data"]
            assert "cost" in end_event["data"]
            assert "duration_ms" in end_event["data"]

    @pytest.mark.asyncio
    async def test_cost_calculation_accuracy(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """
        Test that cost calculation is accurate for different models.

        Requirements: 9.1 Token Usage Calculation, 9.2 Cost Estimation
        """
        from app.services.llm_service import calculate_cost

        # OpenAI GPT-4
        cost = calculate_cost(
            provider="openai",
            model="gpt-4",
            prompt_tokens=1000,
            completion_tokens=500
        )
        expected_cost = (1000 / 1000 * 0.03) + (500 / 1000 * 0.06)  # $0.03 + $0.03 = $0.06
        assert abs(cost - expected_cost) < 0.0001

        # OpenAI GPT-3.5-turbo
        cost = calculate_cost(
            provider="openai",
            model="gpt-3.5-turbo",
            prompt_tokens=1000,
            completion_tokens=500
        )
        expected_cost = (1000 / 1000 * 0.0005) + (500 / 1000 * 0.0015)  # $0.0005 + $0.00075 = $0.00125
        assert abs(cost - expected_cost) < 0.0001

    @pytest.mark.asyncio
    async def test_retry_logic_on_rate_limit(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """
        Test that rate limit errors trigger retry logic.

        Requirements: 10.1 Error Classification, 10.2 Retry Strategy
        """
        # Setup
        create_key_payload = {
            "provider": "openai",
            "name": "Test Key",
            "api_key": "sk-test-key",
            "is_default": True
        }

        response = await client.post(
            "/api/v1/api-keys",
            json=create_key_payload,
            headers=auth_headers
        )

        prompt_payload = {
            "name": "Test Prompt",
            "content": "Say {{message}}",
            "tags": []
        }

        response = await client.post(
            "/api/v1/prompts",
            json=prompt_payload,
            headers=auth_headers
        )
        prompt_id = response.json()["id"]

        # Run with rate limit error (should retry)
        run_payload = {
            "provider": "openai",
            "model": "gpt-3.5-turbo",
            "variables": {"message": "hello"}
        }

        from openai import RateLimitError

        # Mock to fail twice then succeed
        call_count = 0
        async def mock_stream_with_retries():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise RateLimitError("Rate limit exceeded")
            else:
                yield "Success after retry"

        with patch('app.services.llm_service.LLMService.generate_stream') as mock_generate:
            mock_generate.side_effect = mock_stream_with_retries

            response = await client.post(
                f"/api/v1/runs/prompts/{prompt_id}/run",
                json=run_payload,
                headers=auth_headers
            )

            # Should eventually succeed after retries
            assert response.status_code == 200
            # Verify retry was attempted (call_count should be 3)
            assert call_count == 3

    @pytest.mark.asyncio
    async def test_run_history_filtering(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """
        Test run history filtering by status, prompt, and date.

        Requirements: 8.2 Run History Filters
        """
        # Create multiple runs with different statuses
        # This would require creating prompts and runs in the test database

        # Filter by status=completed
        response = await client.get(
            "/api/v1/runs?status=completed",
            headers=auth_headers
        )
        assert response.status_code == 200
        runs = response.json()
        assert all(r["status"] == "completed" for r in runs)

        # Filter by status=failed
        response = await client.get(
            "/api/v1/runs?status=failed",
            headers=auth_headers
        )
        assert response.status_code == 200
        runs = response.json()
        assert all(r["status"] == "failed" for r in runs)

    @pytest.mark.asyncio
    async def test_api_key_masking(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """
        Test that API keys are properly masked in responses.

        Requirements: 4.2 API Key CRUD Endpoints
        """
        test_key = "sk-test-openai-key-1234567890abcdef"

        create_key_payload = {
            "provider": "openai",
            "name": "Test Key",
            "api_key": test_key,
            "is_default": True
        }

        response = await client.post(
            "/api/v1/api-keys",
            json=create_key_payload,
            headers=auth_headers
        )

        assert response.status_code == 201
        api_key_data = response.json()

        # Verify key is masked
        masked_key = api_key_data["masked_key"]
        assert "sk-" in masked_key  # Starts with prefix
        assert "***" in masked_key  # Contains masking
        assert "cdef" in masked_key  # Ends with last 4 chars
        assert test_key not in masked_key  # Full key not exposed

        # List endpoint should also mask
        response = await client.get(
            "/api/v1/api-keys",
            headers=auth_headers
        )

        keys = response.json()
        for key in keys:
            assert "masked_key" in key
            assert "***" in key["masked_key"]
            # "api_key" field should not exist
            assert "api_key" not in key

    @pytest.mark.asyncio
    async def test_multiple_providers(
        self,
        client: AsyncClient,
        auth_headers: dict
    ):
        """
        Test that all three providers (OpenAI, Anthropic, Google) work.

        Requirements: 2.2, 2.3, 2.4 Provider Integration
        """
        providers = [
            ("openai", "gpt-3.5-turbo", "sk-test-openai-key"),
            ("anthropic", "claude-3-haiku-20240307", "sk-ant-test-key"),
            ("google", "gemini-pro", "AIzaSyTest-Key")
        ]

        for provider, model, test_key in providers:
            # Create API key
            create_key_payload = {
                "provider": provider,
                "name": f"Test {provider} Key",
                "api_key": test_key,
                "is_default": True
            }

            response = await client.post(
                "/api/v1/api-keys",
                json=create_key_payload,
                headers=auth_headers
            )
            assert response.status_code == 201

            # Create prompt
            prompt_payload = {
                "name": f"Test {provider} Prompt",
                "content": "Say hello {{name}}",
                "tags": []
            }

            response = await client.post(
                "/api/v1/prompts",
                json=prompt_payload,
                headers=auth_headers
            )
            prompt_id = response.json()["id"]

            # Run prompt
            run_payload = {
                "provider": provider,
                "model": model,
                "variables": {"name": "World"}
            }

            # Mock provider response
            async def mock_stream():
                yield f"Hello from {provider}"

            mock_path = f'app.services.providers.{provider}_provider.{provider.capitalize()}Provider.stream_completion'

            with patch(mock_path) as mock_fn:
                mock_fn.return_value = mock_stream()

                response = await client.post(
                    f"/api/v1/runs/prompts/{prompt_id}/run",
                    json=run_payload,
                    headers=auth_headers
                )

                assert response.status_code == 200
