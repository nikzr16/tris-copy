"""Unit tests for settings validation and defaults."""

import pytest
from pydantic import ValidationError as PydanticValidationError
from src.config import Settings


def test_settings_load_with_valid_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_NAME", "tris-test")
    monkeypatch.setenv("DEBUG", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "abc123")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setenv("GEMINI_TEMPERATURE", "0.2")
    monkeypatch.setenv("GEMINI_REQUEST_TIMEOUT_SECONDS", "15")
    monkeypatch.setenv("EXTRACT_BATCH_CONCURRENCY", "4")
    monkeypatch.setenv("EXTRACT_CHUNK_CONCURRENCY", "3")
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "99")
    monkeypatch.setenv("LIBREOFFICE_PATH", "/usr/bin/libreoffice")

    settings = Settings(_env_file=None)

    assert settings.app_name == "tris-test"
    assert settings.debug is True
    assert settings.gemini_api_key == "abc123"
    assert settings.gemini_model == "gemini-test"
    assert settings.gemini_temperature == 0.2
    assert settings.gemini_request_timeout_seconds == 15
    assert settings.extract_batch_concurrency == 4
    assert settings.extract_chunk_concurrency == 3
    assert settings.max_upload_size_mb == 99
    assert settings.libreoffice_path == "/usr/bin/libreoffice"


def test_settings_missing_gemini_api_key_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(PydanticValidationError):
        Settings(_env_file=None)


def test_settings_defaults_apply(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "abc123")
    monkeypatch.delenv("APP_NAME", raising=False)
    monkeypatch.delenv("DEBUG", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_TEMPERATURE", raising=False)
    monkeypatch.delenv("GEMINI_REQUEST_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("EXTRACT_BATCH_CONCURRENCY", raising=False)
    monkeypatch.delenv("EXTRACT_CHUNK_CONCURRENCY", raising=False)
    monkeypatch.delenv("MAX_UPLOAD_SIZE_MB", raising=False)
    monkeypatch.delenv("LIBREOFFICE_PATH", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "tris"
    assert settings.debug is False
    assert settings.gemini_model == "gemini-3.1-pro-preview"  # updated model
    assert settings.gemini_temperature == 0.0
    assert settings.gemini_request_timeout_seconds == 30.0
    assert settings.extract_batch_concurrency == 3
    assert settings.extract_chunk_concurrency == 2
    assert settings.max_upload_size_mb == 50
    assert settings.libreoffice_path == "libreoffice"
    # Analyzer defaults
    assert settings.claude_model == "claude-sonnet-4-6-20260217"
    assert settings.claude_max_tokens == 16384
    assert settings.gpt_model == "gpt-5.4"
    assert settings.gpt_max_tokens == 128000
    assert settings.analyze_max_review_iterations == 3
    assert settings.analyze_parse_model == "gemini"
