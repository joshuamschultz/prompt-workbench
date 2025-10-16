from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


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

    # Test User Credentials (optional, for testing)
    TEST_USER_EMAIL: str = ""
    TEST_USER_PASSWORD: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Create singleton instance for convenience
settings = get_settings()
