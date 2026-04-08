"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings with environment-backed values."""

    app_name: str = "tris"
    debug: bool = False
    gemini_api_key: str
    gemini_model: str = "gemini-3.1-flash-lite-preview"
    gemini_temperature: float = 0.0
    gemini_request_timeout_seconds: float = 30.0
    extract_batch_concurrency: int = 3
    extract_chunk_concurrency: int = 2
    max_upload_size_mb: int = 50
    libreoffice_path: str = "libreoffice"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached settings instance for dependency injection."""
    # BaseSettings resolves required values from env/.env at runtime.
    return Settings()  # pyright: ignore[reportCallIssue]
