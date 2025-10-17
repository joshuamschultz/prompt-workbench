"""
Anthropic provider implementation.

Supports Claude models with streaming completion.
"""

from anthropic import AsyncAnthropic, AnthropicError, RateLimitError as AnthropicRateLimitError, AuthenticationError as AnthropicAuthError
from typing import AsyncGenerator, Dict, Any
from app.services.providers.base import (
    BaseProvider,
    RateLimitError,
    InvalidAPIKeyError,
    NetworkError,
    TimeoutError,
    InvalidRequestError,
    ProviderAPIError
)


class AnthropicProvider(BaseProvider):
    """Anthropic provider implementation with streaming support."""

    # Model pricing (per 1M tokens) as of 2025
    MODEL_CONFIG = {
        "claude-3-opus-20240229": {
            "context_window": 200000,
            "input_price": 15.00 / 1000,   # Convert to per 1K tokens
            "output_price": 75.00 / 1000,
            "supports_streaming": True
        },
        "claude-3-sonnet-20240229": {
            "context_window": 200000,
            "input_price": 3.00 / 1000,
            "output_price": 15.00 / 1000,
            "supports_streaming": True
        },
        "claude-3-haiku-20240307": {
            "context_window": 200000,
            "input_price": 0.25 / 1000,
            "output_price": 1.25 / 1000,
            "supports_streaming": True
        },
        "claude-2.1": {
            "context_window": 200000,
            "input_price": 8.00 / 1000,
            "output_price": 24.00 / 1000,
            "supports_streaming": True
        },
        "claude-2.0": {
            "context_window": 100000,
            "input_price": 8.00 / 1000,
            "output_price": 24.00 / 1000,
            "supports_streaming": True
        }
    }

    def __init__(self, api_key: str):
        """
        Initialize Anthropic provider.

        Args:
            api_key: Anthropic API key
        """
        super().__init__(api_key)
        self.client = AsyncAnthropic(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion from Anthropic.

        Args:
            prompt: The prompt text
            model: Model name (e.g., "claude-3-opus-20240229")
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Anthropic parameters

        Yields:
            str: Text chunks

        Raises:
            RateLimitError: If rate limit exceeded
            InvalidAPIKeyError: If API key is invalid
            NetworkError: If network error occurs
            TimeoutError: If request times out
            InvalidRequestError: If request is invalid
            ProviderAPIError: For other API errors
        """
        try:
            async with self.client.messages.stream(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            ) as stream:
                async for text in stream.text_stream:
                    yield text

        except AnthropicAuthError as e:
            raise InvalidAPIKeyError(f"Invalid Anthropic API key: {e}")
        except AnthropicRateLimitError as e:
            raise RateLimitError(f"Anthropic rate limit exceeded: {e}")
        except AnthropicError as e:
            # Classify the error
            classified = self.classify_error(e)
            raise classified
        except Exception as e:
            raise ProviderAPIError(f"Anthropic API error: {e}")

    def get_token_count(self, text: str, model: str) -> int:
        """
        Get approximate token count for Anthropic.

        Anthropic doesn't provide a public tokenizer, so we use an approximation.
        Based on Anthropic documentation: ~3.5 characters per token on average.

        Args:
            text: Text to count tokens for
            model: Model name (not used for estimation)

        Returns:
            int: Approximate token count
        """
        # Anthropic approximation: ~3.5 chars per token
        return int(len(text) / 3.5)

    def get_model_config(self, model: str) -> Dict[str, Any]:
        """
        Get configuration for Anthropic model.

        Args:
            model: Model name

        Returns:
            Dict with model configuration

        Raises:
            ValueError: If model is not supported
        """
        if model in self.MODEL_CONFIG:
            return self.MODEL_CONFIG[model]

        # Try to match base model name
        for config_model in self.MODEL_CONFIG:
            if model.startswith(config_model.split("-2024")[0]):
                return self.MODEL_CONFIG[config_model]

        # Default config for unknown models (use Claude 3 Sonnet pricing)
        return {
            "context_window": 200000,
            "input_price": 3.00 / 1000,
            "output_price": 15.00 / 1000,
            "supports_streaming": True
        }

    def classify_error(self, error: Exception) -> ProviderAPIError:
        """
        Classify Anthropic-specific errors.

        Args:
            error: The original exception

        Returns:
            ProviderError: Classified error
        """
        error_str = str(error).lower()

        if isinstance(error, AnthropicAuthError):
            return InvalidAPIKeyError(f"Invalid API key: {error}")
        elif isinstance(error, AnthropicRateLimitError):
            return RateLimitError(f"Rate limit exceeded: {error}")
        elif "timeout" in error_str:
            return TimeoutError(f"Request timed out: {error}")
        elif "connection" in error_str or "network" in error_str:
            return NetworkError(f"Network error: {error}")
        elif "invalid" in error_str or "400" in error_str:
            return InvalidRequestError(f"Invalid request: {error}")
        else:
            return ProviderAPIError(f"Anthropic API error: {error}")
