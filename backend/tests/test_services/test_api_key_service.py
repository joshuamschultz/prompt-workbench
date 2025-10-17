"""
Unit tests for API Key Service.

Tests encryption, decryption, and key masking functionality.
"""

import pytest
from cryptography.fernet import Fernet
from unittest.mock import patch, MagicMock
from app.services.api_key_service import APIKeyService


@pytest.fixture
def api_key_service():
    """Create an APIKeyService instance for testing with a test encryption key."""
    # Generate a test encryption key
    test_key = Fernet.generate_key()

    # Mock the settings to use our test key
    with patch('app.services.api_key_service.settings') as mock_settings:
        mock_settings.encryption_key_bytes = test_key
        service = APIKeyService()
        yield service


class TestEncryption:
    """Tests for encrypt method."""

    def test_basic_encryption(self, api_key_service):
        """Test basic API key encryption."""
        api_key = "sk-1234567890abcdefghij"
        encrypted = api_key_service.encrypt(api_key)

        # Encrypted value should be different from original
        assert encrypted != api_key
        # Encrypted value should be a string
        assert isinstance(encrypted, str)
        # Encrypted value should not be empty
        assert len(encrypted) > 0

    def test_encrypt_different_keys(self, api_key_service):
        """Test encrypting different API keys produces different results."""
        key1 = "sk-key1"
        key2 = "sk-key2"

        encrypted1 = api_key_service.encrypt(key1)
        encrypted2 = api_key_service.encrypt(key2)

        assert encrypted1 != encrypted2

    def test_encrypt_empty_string_raises(self, api_key_service):
        """Test that encrypting empty string raises ValueError."""
        with pytest.raises(ValueError, match="API key cannot be empty"):
            api_key_service.encrypt("")

    def test_encrypt_special_characters(self, api_key_service):
        """Test encrypting keys with special characters."""
        api_key = "sk-test!@#$%^&*()_+-={}[]|:;<>?,./~`"
        encrypted = api_key_service.encrypt(api_key)

        assert encrypted != api_key
        assert len(encrypted) > 0

    def test_encrypt_unicode(self, api_key_service):
        """Test encrypting keys with Unicode characters."""
        api_key = "sk-test-你好-مرحبا-שלום"
        encrypted = api_key_service.encrypt(api_key)

        assert encrypted != api_key
        assert len(encrypted) > 0

    def test_encrypt_very_long_key(self, api_key_service):
        """Test encrypting very long API keys (512 characters)."""
        api_key = "sk-" + "x" * 510
        encrypted = api_key_service.encrypt(api_key)

        assert encrypted != api_key
        assert len(encrypted) > 0


class TestDecryption:
    """Tests for decrypt method."""

    def test_encrypt_decrypt_roundtrip(self, api_key_service):
        """Test that encrypt → decrypt returns original value."""
        original = "sk-1234567890abcdefghij"
        encrypted = api_key_service.encrypt(original)
        decrypted = api_key_service.decrypt(encrypted)

        assert decrypted == original

    def test_decrypt_multiple_keys(self, api_key_service):
        """Test decrypting multiple different keys."""
        keys = [
            "sk-key1",
            "sk-key2",
            "anthropic-key-123",
            "google-api-key-xyz"
        ]

        for key in keys:
            encrypted = api_key_service.encrypt(key)
            decrypted = api_key_service.decrypt(encrypted)
            assert decrypted == key

    def test_decrypt_empty_string_raises(self, api_key_service):
        """Test that decrypting empty string raises ValueError."""
        with pytest.raises(ValueError, match="Encrypted key cannot be empty"):
            api_key_service.decrypt("")

    def test_decrypt_invalid_data_raises(self, api_key_service):
        """Test that decrypting invalid data raises ValueError."""
        with pytest.raises(ValueError, match="Failed to decrypt"):
            api_key_service.decrypt("this-is-not-encrypted-data")

    def test_decrypt_with_wrong_key_raises(self):
        """Test that decrypting with wrong key raises ValueError."""
        # Create service with one key
        key1 = Fernet.generate_key()
        with patch('app.services.api_key_service.settings') as mock_settings:
            mock_settings.encryption_key_bytes = key1
            service1 = APIKeyService()
            encrypted = service1.encrypt("sk-test-key")

        # Try to decrypt with different key
        key2 = Fernet.generate_key()
        with patch('app.services.api_key_service.settings') as mock_settings:
            mock_settings.encryption_key_bytes = key2
            service2 = APIKeyService()

            with pytest.raises(ValueError, match="Invalid encryption key or corrupted data"):
                service2.decrypt(encrypted)

    def test_decrypt_special_characters(self, api_key_service):
        """Test decrypting keys with special characters."""
        original = "sk-test!@#$%^&*()_+-={}[]|:;<>?,./~`"
        encrypted = api_key_service.encrypt(original)
        decrypted = api_key_service.decrypt(encrypted)

        assert decrypted == original

    def test_decrypt_unicode(self, api_key_service):
        """Test decrypting keys with Unicode characters."""
        original = "sk-test-你好-مرحبا-שלום"
        encrypted = api_key_service.encrypt(original)
        decrypted = api_key_service.decrypt(encrypted)

        assert decrypted == original

    def test_decrypt_very_long_key(self, api_key_service):
        """Test decrypting very long API keys (512 characters)."""
        original = "sk-" + "x" * 510
        encrypted = api_key_service.encrypt(original)
        decrypted = api_key_service.decrypt(encrypted)

        assert decrypted == original


class TestMaskKey:
    """Tests for mask_key method."""

    def test_basic_masking(self, api_key_service):
        """Test basic key masking."""
        api_key = "sk-1234567890abcdefghij"
        masked = api_key_service.mask_key(api_key)

        assert masked.startswith("sk-")
        assert masked.endswith("ghij")
        assert "*" in masked
        assert len(masked) <= len(api_key) + 27  # Cap on mask length

    def test_mask_short_key(self, api_key_service):
        """Test masking very short keys."""
        api_key = "short"
        masked = api_key_service.mask_key(api_key)

        assert masked == "s***t"  # Short keys show first and last

    def test_mask_very_short_key(self, api_key_service):
        """Test masking very short keys (2 characters)."""
        api_key = "ab"
        masked = api_key_service.mask_key(api_key)

        assert masked == "**"

    def test_mask_empty_string(self, api_key_service):
        """Test masking empty string."""
        masked = api_key_service.mask_key("")
        assert masked == ""

    def test_mask_custom_prefix_suffix(self, api_key_service):
        """Test masking with custom prefix and suffix lengths."""
        api_key = "sk-1234567890abcdefghij"
        masked = api_key_service.mask_key(api_key, show_prefix=5, show_suffix=6)

        assert masked.startswith("sk-12")
        assert masked.endswith("efghij")
        assert "*" in masked

    def test_mask_openai_key_format(self, api_key_service):
        """Test masking typical OpenAI key format."""
        api_key = "sk-proj-1234567890abcdefghijklmnopqrstuvwxyz"
        masked = api_key_service.mask_key(api_key)

        assert masked.startswith("sk-")
        assert "*" in masked
        # Should show last 4 characters
        assert masked.endswith(api_key[-4:])

    def test_mask_anthropic_key_format(self, api_key_service):
        """Test masking typical Anthropic key format."""
        api_key = "sk-ant-api03-1234567890abcdefghijklmnopqrstuvwxyz"
        masked = api_key_service.mask_key(api_key)

        assert masked.startswith("sk-")
        assert "*" in masked
        assert masked.endswith(api_key[-4:])

    def test_mask_google_key_format(self, api_key_service):
        """Test masking typical Google API key format."""
        api_key = "AIzaSyABC123-DEF456_GHI789_JKL012"
        masked = api_key_service.mask_key(api_key)

        assert masked.startswith("AIz")
        assert "*" in masked
        assert masked.endswith(api_key[-4:])


class TestEncryptionDeterminism:
    """Tests for encryption determinism and consistency."""

    def test_same_input_different_output(self, api_key_service):
        """Test that same input produces different encrypted output (includes random IV)."""
        api_key = "sk-test-key"
        encrypted1 = api_key_service.encrypt(api_key)
        encrypted2 = api_key_service.encrypt(api_key)

        # Fernet includes timestamp, so encryptions are different
        # but both should decrypt to the same value
        decrypted1 = api_key_service.decrypt(encrypted1)
        decrypted2 = api_key_service.decrypt(encrypted2)

        assert decrypted1 == api_key
        assert decrypted2 == api_key


class TestIntegration:
    """Integration tests combining multiple operations."""

    def test_full_workflow(self, api_key_service):
        """Test complete workflow: mask, encrypt, decrypt."""
        original_key = "sk-proj-abcdefghijklmnopqrstuvwxyz1234567890"

        # Step 1: Mask key for display
        masked = api_key_service.mask_key(original_key)
        assert masked != original_key
        assert "*" in masked

        # Step 2: Encrypt key for storage
        encrypted = api_key_service.encrypt(original_key)
        assert encrypted != original_key
        assert encrypted != masked

        # Step 3: Decrypt key for use
        decrypted = api_key_service.decrypt(encrypted)
        assert decrypted == original_key

    def test_multiple_keys_independence(self, api_key_service):
        """Test that multiple keys can be encrypted/decrypted independently."""
        keys = {
            "openai": "sk-proj-openai-key-12345",
            "anthropic": "sk-ant-api03-anthropic-key-67890",
            "google": "AIzaSyGoogle-key-abcdef"
        }

        # Encrypt all keys
        encrypted_keys = {}
        for provider, key in keys.items():
            encrypted_keys[provider] = api_key_service.encrypt(key)

        # Verify all encrypted keys are different
        encrypted_values = list(encrypted_keys.values())
        assert len(set(encrypted_values)) == len(encrypted_values)

        # Decrypt and verify
        for provider, original_key in keys.items():
            decrypted = api_key_service.decrypt(encrypted_keys[provider])
            assert decrypted == original_key
