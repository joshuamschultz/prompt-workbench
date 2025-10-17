"""
Base provider interface for LLM providers.

This module defines the abstract base class that all LLM providers must implement.
"""

from abc import ABC, abstractmethod
from typing import AsyncGenerator, Dict, Any, Optional
from enum import Enum


class ProviderError(Exception):
    """Base exception for provider errors."""
    pass


class RateLimitError(ProviderError):
    """Raised when rate limit is exceeded."""
    pass


class InvalidAPIKeyError(ProviderError):
    """Raised when API key is invalid or expired."""
    pass


class NetworkError(ProviderError):
    """Raised when network connectivity issues occur."""
    pass


class TimeoutError(ProviderError):
    """Raised when request times out."""
    pass


class InvalidRequestError(ProviderError):
    """Raised when request parameters are invalid."""
    pass


class ProviderAPIError(ProviderError):
    """Raised when provider API returns an error."""
    pass


class ModelProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"


class BaseProvider(ABC):
    """
    Abstract base class for LLM providers.

    All provider implementations must extend this class and implement
    the abstract methods for streaming completion and token counting.
    """

    def __init__(self, api_key: str):
        """
        Initialize provider with API key.

        Args:
            api_key: Decrypted API key for the provider
        """
        self.api_key = api_key

    @abstractmethod
    async def stream_completion(
        self,
        prompt: str,
        model: str,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion from the LLM.

        Args:
            prompt: The prompt text to send to the LLM
            model: The model name to use (e.g., "gpt-4", "claude-3-opus")
            **kwargs: Additional provider-specific parameters

        Yields:
            str: Text chunks as they are generated

        Raises:
            RateLimitError: If rate limit is exceeded
            InvalidAPIKeyError: If API key is invalid
            NetworkError: If network connectivity fails
            TimeoutError: If request times out
            InvalidRequestError: If request parameters are invalid
            ProviderAPIError: For other provider-specific errors

        Example:
            async for chunk in provider.stream_completion("Hello", "gpt-4"):
                print(chunk, end="")
        """
        pass

    @abstractmethod
    def get_token_count(self, text: str, model: str) -> int:
        """
        Get token count for text with specific model.

        Args:
            text: The text to count tokens for
            model: The model name (affects tokenization)

        Returns:
            int: Number of tokens

        Example:
            >>> provider.get_token_count("Hello world", "gpt-4")
            2
        """
        pass

    @abstractmethod
    def get_model_config(self, model: str) -> Dict[str, Any]:
        """
        Get configuration for a specific model.

        Args:
            model: The model name

        Returns:
            Dict containing:
                - context_window: Maximum context size in tokens
                - input_price: Price per 1K input tokens (USD)
                - output_price: Price per 1K output tokens (USD)
                - supports_streaming: Whether streaming is supported

        Example:
            >>> config = provider.get_model_config("gpt-4")
            >>> config["context_window"]
            8192
        """
        pass

    def calculate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """
        Calculate cost for a completion.

        Args:
            model: The model name
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens

        Returns:
            float: Cost in USD

        Example:
            >>> provider.calculate_cost("gpt-4", 100, 50)
            0.0045
        """
        config = self.get_model_config(model)
        input_cost = (prompt_tokens / 1000) * config["input_price"]
        output_cost = (completion_tokens / 1000) * config["output_price"]
        return round(input_cost + output_cost, 6)

    def classify_error(self, error: Exception) -> ProviderError:
        """
        Classify provider-specific errors into common error types.

        Args:
            error: The original exception

        Returns:
            ProviderError: Classified error

        Example:
            >>> classified = provider.classify_error(some_api_error)
            >>> isinstance(classified, RateLimitError)
            True
        """
        # Default implementation - providers should override for specific error handling
        error_str = str(error).lower()

        if "rate limit" in error_str or "429" in error_str:
            return RateLimitError(f"Rate limit exceeded: {error}")
        elif "api key" in error_str or "401" in error_str or "unauthorized" in error_str:
            return InvalidAPIKeyError(f"Invalid API key: {error}")
        elif "timeout" in error_str:
            return TimeoutError(f"Request timed out: {error}")
        elif "network" in error_str or "connection" in error_str:
            return NetworkError(f"Network error: {error}")
        elif "invalid" in error_str or "400" in error_str:
            return InvalidRequestError(f"Invalid request: {error}")
        else:
            return ProviderAPIError(f"Provider API error: {error}")
