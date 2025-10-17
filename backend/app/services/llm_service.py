"""
LLM Service Orchestrator.

This service orchestrates LLM provider calls with retry logic, error handling,
and cost calculation.
"""

import asyncio
from typing import AsyncGenerator, Optional, Dict, Any
from datetime import datetime
from app.services.provider_factory import ProviderFactory
from app.services.providers.base import (
    BaseProvider,
    RateLimitError,
    InvalidAPIKeyError,
    NetworkError,
    TimeoutError as ProviderTimeoutError,
    InvalidRequestError,
    ProviderAPIError
)


class LLMService:
    """Service for orchestrating LLM provider calls."""

    # Retry configuration
    MAX_RETRIES = 3
    INITIAL_RETRY_DELAY = 1.0  # seconds
    MAX_RETRY_DELAY = 60.0     # seconds
    BACKOFF_MULTIPLIER = 2.0

    # Errors that should trigger retry
    RETRYABLE_ERRORS = (RateLimitError, NetworkError, ProviderTimeoutError)

    # Errors that should NOT trigger retry
    NON_RETRYABLE_ERRORS = (InvalidAPIKeyError, InvalidRequestError)

    def __init__(self, provider_factory: Optional[ProviderFactory] = None):
        """
        Initialize LLM service.

        Args:
            provider_factory: Factory for creating providers (defaults to singleton)
        """
        self.provider_factory = provider_factory or ProviderFactory()

    async def generate_stream(
        self,
        provider_name: str,
        api_key: str,
        model: str,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Generate streaming completion with retry logic.

        Args:
            provider_name: Provider name ("openai", "anthropic", "google")
            api_key: Decrypted API key
            model: Model name
            prompt: Prompt text
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters

        Yields:
            str: Text chunks

        Raises:
            InvalidAPIKeyError: If API key is invalid (no retry)
            InvalidRequestError: If request is invalid (no retry)
            RateLimitError: If rate limit exceeded after retries
            NetworkError: If network error after retries
            ProviderTimeoutError: If timeout after retries
            ProviderAPIError: For other errors after retries
        """
        provider = self.provider_factory.create_provider(provider_name, api_key)

        retry_count = 0
        delay = self.INITIAL_RETRY_DELAY

        while retry_count <= self.MAX_RETRIES:
            try:
                async for chunk in provider.stream_completion(
                    prompt=prompt,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    **kwargs
                ):
                    yield chunk

                # Success - break out of retry loop
                break

            except self.NON_RETRYABLE_ERRORS as e:
                # Don't retry for these errors
                raise e

            except self.RETRYABLE_ERRORS as e:
                retry_count += 1

                if retry_count > self.MAX_RETRIES:
                    # Max retries exceeded
                    raise e

                # Calculate backoff delay with exponential increase
                current_delay = min(delay, self.MAX_RETRY_DELAY)

                # Wait before retrying
                await asyncio.sleep(current_delay)

                # Increase delay for next retry
                delay *= self.BACKOFF_MULTIPLIER

            except Exception as e:
                # Unexpected error - classify and raise
                classified = provider.classify_error(e)
                raise classified

    def calculate_cost(
        self,
        provider_name: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        api_key: str = "dummy"  # Not used for cost calc, but needed for provider creation
    ) -> float:
        """
        Calculate cost for a completion.

        Args:
            provider_name: Provider name
            model: Model name
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens
            api_key: Dummy API key (not used for calculation)

        Returns:
            float: Cost in USD (rounded to 6 decimal places)

        Example:
            >>> service = LLMService()
            >>> cost = service.calculate_cost("openai", "gpt-4", 100, 50)
            >>> cost
            0.006
        """
        # Create provider to get pricing config
        provider = self.provider_factory.create_provider(provider_name, api_key)

        # Use provider's calculate_cost method
        return provider.calculate_cost(model, prompt_tokens, completion_tokens)

    def get_model_config(
        self,
        provider_name: str,
        model: str,
        api_key: str = "dummy"
    ) -> Dict[str, Any]:
        """
        Get model configuration.

        Args:
            provider_name: Provider name
            model: Model name
            api_key: Dummy API key (not used for config lookup)

        Returns:
            Dict with model configuration (context_window, pricing, etc.)
        """
        provider = self.provider_factory.create_provider(provider_name, api_key)
        return provider.get_model_config(model)

    def count_tokens(
        self,
        provider_name: str,
        model: str,
        text: str,
        api_key: str = "dummy"
    ) -> int:
        """
        Count tokens for text.

        Args:
            provider_name: Provider name
            model: Model name
            text: Text to count
            api_key: Dummy API key (not used for token counting)

        Returns:
            int: Token count
        """
        provider = self.provider_factory.create_provider(provider_name, api_key)
        return provider.get_token_count(text, model)


# Singleton instance
llm_service = LLMService()
