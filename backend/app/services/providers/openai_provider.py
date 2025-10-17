"""
OpenAI provider implementation.

Supports GPT-3.5, GPT-4, and other OpenAI models with streaming completion.
"""

import tiktoken
from openai import AsyncOpenAI, OpenAIError, APIError, RateLimitError as OpenAIRateLimitError, AuthenticationError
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


class OpenAIProvider(BaseProvider):
    """OpenAI provider implementation with streaming support."""

    # Model pricing (per 1K tokens) as of 2025
    MODEL_CONFIG = {
        "gpt-4": {
            "context_window": 8192,
            "input_price": 0.03,
            "output_price": 0.06,
            "supports_streaming": True
        },
        "gpt-4-32k": {
            "context_window": 32768,
            "input_price": 0.06,
            "output_price": 0.12,
            "supports_streaming": True
        },
        "gpt-4-turbo": {
            "context_window": 128000,
            "input_price": 0.01,
            "output_price": 0.03,
            "supports_streaming": True
        },
        "gpt-4-turbo-preview": {
            "context_window": 128000,
            "input_price": 0.01,
            "output_price": 0.03,
            "supports_streaming": True
        },
        "gpt-3.5-turbo": {
            "context_window": 16385,
            "input_price": 0.0005,
            "output_price": 0.0015,
            "supports_streaming": True
        },
        "gpt-3.5-turbo-16k": {
            "context_window": 16385,
            "input_price": 0.001,
            "output_price": 0.002,
            "supports_streaming": True
        }
    }

    def __init__(self, api_key: str):
        """
        Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
        """
        super().__init__(api_key)
        self.client = AsyncOpenAI(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion from OpenAI.

        Args:
            prompt: The prompt text
            model: Model name (e.g., "gpt-4", "gpt-3.5-turbo")
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional OpenAI parameters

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
            stream = await self.client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                **kwargs
            )

            async for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield delta.content

        except AuthenticationError as e:
            raise InvalidAPIKeyError(f"Invalid OpenAI API key: {e}")
        except OpenAIRateLimitError as e:
            raise RateLimitError(f"OpenAI rate limit exceeded: {e}")
        except OpenAIError as e:
            # Classify the error
            classified = self.classify_error(e)
            raise classified
        except Exception as e:
            raise ProviderAPIError(f"OpenAI API error: {e}")

    def get_token_count(self, text: str, model: str) -> int:
        """
        Get accurate token count using tiktoken.

        Args:
            text: Text to count tokens for
            model: Model name

        Returns:
            int: Token count
        """
        try:
            # Get encoding for model
            encoding = tiktoken.encoding_for_model(model)
            tokens = encoding.encode(text)
            return len(tokens)
        except KeyError:
            # Fallback to cl100k_base for newer models
            encoding = tiktoken.get_encoding("cl100k_base")
            tokens = encoding.encode(text)
            return len(tokens)
        except Exception:
            # Rough estimate if tiktoken fails: ~4 chars per token
            return len(text) // 4

    def get_model_config(self, model: str) -> Dict[str, Any]:
        """
        Get configuration for OpenAI model.

        Args:
            model: Model name

        Returns:
            Dict with model configuration

        Raises:
            ValueError: If model is not supported
        """
        # Handle model aliases and variants
        base_model = model.split("-preview")[0].split("-0")[0]

        if base_model in self.MODEL_CONFIG:
            return self.MODEL_CONFIG[base_model]

        # Try exact match
        if model in self.MODEL_CONFIG:
            return self.MODEL_CONFIG[model]

        # Default config for unknown models
        return {
            "context_window": 8192,
            "input_price": 0.03,
            "output_price": 0.06,
            "supports_streaming": True
        }

    def classify_error(self, error: Exception) -> ProviderAPIError:
        """
        Classify OpenAI-specific errors.

        Args:
            error: The original exception

        Returns:
            ProviderError: Classified error
        """
        error_str = str(error).lower()

        if isinstance(error, AuthenticationError):
            return InvalidAPIKeyError(f"Invalid API key: {error}")
        elif isinstance(error, OpenAIRateLimitError):
            return RateLimitError(f"Rate limit exceeded: {error}")
        elif "timeout" in error_str:
            return TimeoutError(f"Request timed out: {error}")
        elif "connection" in error_str or "network" in error_str:
            return NetworkError(f"Network error: {error}")
        elif "invalid" in error_str or "400" in error_str:
            return InvalidRequestError(f"Invalid request: {error}")
        else:
            return ProviderAPIError(f"OpenAI API error: {error}")
