from functools import lru_cache

from pydantic import ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env."""

    app_name: str = "OpsHub API"
    app_version: str = "1.0.0"
    environment: str = "development"

    database_url: str
    test_database_url: str | None = None

    db_pool_min_size: int = 1
    db_pool_max_size: int = 10
    db_pool_timeout: float = 10.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings, raising a clear error if configuration is bad."""
    try:
        return Settings()
    except ValidationError as error:
        raise RuntimeError(
            f"Application configuration is invalid: {error}"
        ) from error
