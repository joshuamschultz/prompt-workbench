"""
Google Gemini provider implementation.

Supports Gemini models with streaming completion.
"""

import google.generativeai as genai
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


class GoogleProvider(BaseProvider):
    """Google Gemini provider implementation with streaming support."""

    # Model pricing (per 1M tokens) as of 2025
    MODEL_CONFIG = {
        "gemini-pro": {
            "context_window": 32768,
            "input_price": 0.50 / 1000,   # Convert to per 1K tokens
            "output_price": 1.50 / 1000,
            "supports_streaming": True
        },
        "gemini-pro-vision": {
            "context_window": 16384,
            "input_price": 0.50 / 1000,
            "output_price": 1.50 / 1000,
            "supports_streaming": True
        },
        "gemini-1.5-pro": {
            "context_window": 1000000,
            "input_price": 3.50 / 1000,
            "output_price": 10.50 / 1000,
            "supports_streaming": True
        },
        "gemini-1.5-flash": {
            "context_window": 1000000,
            "input_price": 0.35 / 1000,
            "output_price": 1.05 / 1000,
            "supports_streaming": True
        }
    }

    def __init__(self, api_key: str):
        """
        Initialize Google provider.

        Args:
            api_key: Google API key
        """
        super().__init__(api_key)
        genai.configure(api_key=api_key)

    async def stream_completion(
        self,
        prompt: str,
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion from Google Gemini.

        Args:
            prompt: The prompt text
            model: Model name (e.g., "gemini-pro", "gemini-1.5-pro")
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate (max_output_tokens in Gemini)
            **kwargs: Additional Gemini parameters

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
            model_instance = genai.GenerativeModel(model)

            generation_config = genai.GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
                **kwargs
            )

            response = await model_instance.generate_content_async(
                prompt,
                generation_config=generation_config,
                stream=True
            )

            async for chunk in response:
                if chunk.text:
                    yield chunk.text

        except Exception as e:
            # Classify the error
            classified = self.classify_error(e)
            raise classified

    def get_token_count(self, text: str, model: str) -> int:
        """
        Get approximate token count for Google Gemini.

        Google doesn't provide a public tokenizer for Gemini, so we use an approximation.
        Based on testing: ~4 characters per token on average.

        Args:
            text: Text to count tokens for
            model: Model name (not used for estimation)

        Returns:
            int: Approximate token count
        """
        # Google Gemini approximation: ~4 chars per token
        return len(text) // 4

    def get_model_config(self, model: str) -> Dict[str, Any]:
        """
        Get configuration for Google Gemini model.

        Args:
            model: Model name

        Returns:
            Dict with model configuration
        """
        if model in self.MODEL_CONFIG:
            return self.MODEL_CONFIG[model]

        # Try to match base model name
        for config_model in self.MODEL_CONFIG:
            if model.startswith(config_model):
                return self.MODEL_CONFIG[config_model]

        # Default config for unknown models (use gemini-pro pricing)
        return {
            "context_window": 32768,
            "input_price": 0.50 / 1000,
            "output_price": 1.50 / 1000,
            "supports_streaming": True
        }

    def classify_error(self, error: Exception) -> ProviderAPIError:
        """
        Classify Google-specific errors.

        Args:
            error: The original exception

        Returns:
            ProviderError: Classified error
        """
        error_str = str(error).lower()

        if "api key" in error_str or "unauthorized" in error_str or "401" in error_str:
            return InvalidAPIKeyError(f"Invalid API key: {error}")
        elif "rate limit" in error_str or "429" in error_str or "quota" in error_str:
            return RateLimitError(f"Rate limit exceeded: {error}")
        elif "timeout" in error_str:
            return TimeoutError(f"Request timed out: {error}")
        elif "connection" in error_str or "network" in error_str:
            return NetworkError(f"Network error: {error}")
        elif "invalid" in error_str or "400" in error_str:
            return InvalidRequestError(f"Invalid request: {error}")
        else:
            return ProviderAPIError(f"Google API error: {error}")
