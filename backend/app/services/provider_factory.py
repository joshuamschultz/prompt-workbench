"""
Provider factory for creating LLM provider instances.

This module provides a factory for instantiating the correct provider
based on the provider name.
"""

from app.services.providers.base import BaseProvider, ModelProvider
from app.services.providers.openai_provider import OpenAIProvider
from app.services.providers.anthropic_provider import AnthropicProvider
from app.services.providers.google_provider import GoogleProvider


class ProviderFactory:
    """Factory for creating LLM provider instances."""

    @staticmethod
    def create_provider(provider: str, api_key: str) -> BaseProvider:
        """
        Create a provider instance based on provider name.

        Args:
            provider: Provider name ("openai", "anthropic", "google")
            api_key: Decrypted API key for the provider

        Returns:
            BaseProvider: Provider instance

        Raises:
            ValueError: If provider is not supported

        Example:
            >>> factory = ProviderFactory()
            >>> provider = factory.create_provider("openai", "sk-...")
            >>> isinstance(provider, OpenAIProvider)
            True
        """
        # Normalize provider name
        provider = provider.lower().strip()

        if provider == ModelProvider.OPENAI.value:
            return OpenAIProvider(api_key)
        elif provider == ModelProvider.ANTHROPIC.value:
            return AnthropicProvider(api_key)
        elif provider == ModelProvider.GOOGLE.value:
            return GoogleProvider(api_key)
        else:
            raise ValueError(
                f"Unsupported provider: {provider}. "
                f"Supported providers: {[p.value for p in ModelProvider]}"
            )

    @staticmethod
    def get_supported_providers() -> list[str]:
        """
        Get list of supported provider names.

        Returns:
            list[str]: List of supported provider names

        Example:
            >>> ProviderFactory.get_supported_providers()
            ['openai', 'anthropic', 'google']
        """
        return [p.value for p in ModelProvider]

    @staticmethod
    def is_provider_supported(provider: str) -> bool:
        """
        Check if a provider is supported.

        Args:
            provider: Provider name to check

        Returns:
            bool: True if provider is supported

        Example:
            >>> ProviderFactory.is_provider_supported("openai")
            True
            >>> ProviderFactory.is_provider_supported("invalid")
            False
        """
        provider = provider.lower().strip()
        return provider in [p.value for p in ModelProvider]


# Convenience function for creating providers
def create_provider(provider: str, api_key: str) -> BaseProvider:
    """
    Convenience function to create a provider.

    Args:
        provider: Provider name
        api_key: API key for the provider

    Returns:
        BaseProvider: Provider instance
    """
    return ProviderFactory.create_provider(provider, api_key)
