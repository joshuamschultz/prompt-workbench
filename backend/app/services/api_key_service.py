"""
API Key Service for encrypting and decrypting LLM provider API keys.

This service uses Fernet (AES-256) encryption to securely store API keys.
"""

from cryptography.fernet import Fernet, InvalidToken
from app.core.config import settings


class APIKeyService:
    """Service for encrypting and decrypting API keys."""

    def __init__(self):
        """Initialize the service with encryption key from settings."""
        try:
            self.cipher = Fernet(settings.encryption_key_bytes)
        except Exception as e:
            raise ValueError(f"Failed to initialize encryption cipher: {e}")

    def encrypt(self, api_key: str) -> str:
        """
        Encrypt an API key for secure storage.

        Args:
            api_key: Plain text API key to encrypt

        Returns:
            str: Base64-encoded encrypted API key

        Raises:
            ValueError: If encryption fails

        Examples:
            >>> svc = APIKeyService()
            >>> encrypted = svc.encrypt("sk-1234567890")
            >>> isinstance(encrypted, str)
            True
            >>> encrypted != "sk-1234567890"  # Encrypted value differs
            True
        """
        if not api_key:
            raise ValueError("API key cannot be empty")

        try:
            encrypted_bytes = self.cipher.encrypt(api_key.encode('utf-8'))
            return encrypted_bytes.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Failed to encrypt API key: {e}")

    def decrypt(self, encrypted_key: str) -> str:
        """
        Decrypt an API key for use.

        Args:
            encrypted_key: Base64-encoded encrypted API key

        Returns:
            str: Decrypted plain text API key

        Raises:
            ValueError: If decryption fails (wrong key, corrupted data, etc.)

        Examples:
            >>> svc = APIKeyService()
            >>> original = "sk-1234567890"
            >>> encrypted = svc.encrypt(original)
            >>> decrypted = svc.decrypt(encrypted)
            >>> decrypted == original
            True
        """
        if not encrypted_key:
            raise ValueError("Encrypted key cannot be empty")

        try:
            decrypted_bytes = self.cipher.decrypt(encrypted_key.encode('utf-8'))
            return decrypted_bytes.decode('utf-8')
        except InvalidToken:
            raise ValueError("Failed to decrypt API key: Invalid encryption key or corrupted data")
        except Exception as e:
            raise ValueError(f"Failed to decrypt API key: {e}")

    def mask_key(self, api_key: str, show_prefix: int = 3, show_suffix: int = 4) -> str:
        """
        Mask an API key for display (e.g., "sk-***************abc").

        Args:
            api_key: Plain text API key to mask
            show_prefix: Number of characters to show at the start (default: 3)
            show_suffix: Number of characters to show at the end (default: 4)

        Returns:
            str: Masked API key

        Examples:
            >>> svc = APIKeyService()
            >>> svc.mask_key("sk-1234567890abcdefgh")
            'sk-***************efgh'

            >>> svc.mask_key("short")
            'sho***ort'
        """
        if not api_key:
            return ""

        key_length = len(api_key)

        # If key is very short, mask everything except first and last char
        if key_length <= show_prefix + show_suffix:
            if key_length <= 2:
                return "*" * key_length
            return api_key[0] + "*" * (key_length - 2) + api_key[-1]

        # Normal masking
        prefix = api_key[:show_prefix]
        suffix = api_key[-show_suffix:]
        mask_length = key_length - show_prefix - show_suffix
        mask = "*" * min(mask_length, 27)  # Cap mask length for readability

        return f"{prefix}{mask}{suffix}"


# Singleton instance for convenient usage
api_key_service = APIKeyService()
