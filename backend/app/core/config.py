from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache
import base64


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Prompt Workbench"
    DEBUG: bool = True
    ENV: str = "development"

    # Supabase
    SUPABASE_URL: str
    SUPABASE_KEY: str                    # anon public key
    SUPABASE_SERVICE_KEY: str            # service_role key
    SUPABASE_JWT_SECRET: str             # JWT verification

    # Database
    DATABASE_URL: str                    # PostgreSQL connection string

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # Encryption (for API keys)
    ENCRYPTION_KEY: str                  # Base64-encoded Fernet key

    # Test User Credentials (optional, for testing)
    TEST_USER_EMAIL: str = ""
    TEST_USER_PASSWORD: str = ""

    @property
    def encryption_key_bytes(self) -> bytes:
        """
        Get encryption key as bytes for use with Fernet.

        Fernet keys are base64-encoded, so we just need to encode the string to bytes.

        Returns:
            bytes: Encryption key as bytes

        Raises:
            ValueError: If ENCRYPTION_KEY is invalid
        """
        try:
            return self.ENCRYPTION_KEY.encode('utf-8')
        except Exception as e:
            raise ValueError(f"Invalid ENCRYPTION_KEY format. Must be base64-encoded Fernet key. Error: {e}")

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Create singleton instance for convenience
settings = get_settings()
