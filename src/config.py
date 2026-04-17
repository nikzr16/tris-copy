"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings with environment-backed values."""

    app_name: str = "tris"
    debug: bool = False
    gemini_api_key: str
    gemini_model: str = "gemini-3.1-pro-preview"
    gemini_temperature: float = 0.0
    gemini_request_timeout_seconds: float = 600.0
    extract_batch_concurrency: int = 3
    extract_chunk_concurrency: int = 2
    max_upload_size_mb: int = 50
    libreoffice_path: str = "libreoffice"

    # Main agent (Claude Opus 4.6)
    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-4-6-20260217"
    claude_temperature: float = 0.0
    claude_max_tokens: int = 32768

    # Sub-agent: GPT 5.4
    openai_api_key: str = ""
    gpt_model: str = "gpt-5.4"
    gpt_temperature: float = 0.0
    gpt_max_tokens: int = 128000

    # Orchestration
    analyze_max_review_iterations: int = 3
    analyze_parse_model: str = "gemini"
    analyze_parse_gemini_model: str = "gemini-3.1-flash-lite-preview"
    analyze_agent_concurrency: int = 4
    analyze_gemini_timeout_seconds: float = 600.0
    analyze_output_dir: str = "output"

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
