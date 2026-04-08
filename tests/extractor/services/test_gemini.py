"""Tests for the Gemini service."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from google.genai import types as genai_types
from src.config import Settings
from src.extractor.exceptions import GeminiResponseError
from src.extractor.models.enums import SourceKind
from src.extractor.models.normalized import NormalizedInput
from src.extractor.schemas.options import ExtractMode, ExtractOptions
from src.extractor.services.gemini import _build_prompt, call_gemini


@pytest.fixture
def settings() -> Settings:
    return Settings(gemini_api_key="test-key")


@pytest.fixture
def text_input() -> NormalizedInput:
    return NormalizedInput(
        content=b"Hello world",
        source_kind=SourceKind.TEXT,
        media_type="text/plain",
        original_filename="test.txt",
    )


@pytest.fixture
def pdf_input() -> NormalizedInput:
    return NormalizedInput(
        content=b"%PDF-fake",
        source_kind=SourceKind.PDF,
        media_type="application/pdf",
        original_filename="test.pdf",
    )


def _mock_client(response_text: str | None = "extracted content") -> MagicMock:
    client = MagicMock()
    response = SimpleNamespace(text=response_text)
    client.models.generate_content.return_value = response
    return client


def test_prompt_includes_mode_instruction() -> None:
    prompt = _build_prompt(
        mode=ExtractMode.FULL_TEXT,
        source_kind=SourceKind.TEXT,
        options=ExtractOptions(),
    )
    assert "full text content" in prompt.lower()
    assert "do not paraphrase, abbreviate, or omit any content" in prompt.lower()


def test_prompt_includes_strict_instruction_for_structured() -> None:
    prompt = _build_prompt(
        mode=ExtractMode.STRUCTURED,
        source_kind=SourceKind.TEXT,
        options=ExtractOptions(mode=ExtractMode.STRUCTURED),
    )
    assert "transcribe field values character-for-character" in prompt.lower()
    assert "do not infer, abbreviate, or rephrase values" in prompt.lower()


def test_prompt_includes_office_tag_for_converted() -> None:
    prompt = _build_prompt(
        mode=ExtractMode.FULL_TEXT,
        source_kind=SourceKind.PDF,
        options=ExtractOptions(),
        is_converted_office=True,
    )
    assert "office" in prompt.lower()


def test_prompt_includes_schema_for_structured() -> None:
    options = ExtractOptions(
        mode=ExtractMode.STRUCTURED,
        schema={"type": "object", "properties": {"name": {"type": "string"}}},
    )
    prompt = _build_prompt(
        mode=ExtractMode.STRUCTURED,
        source_kind=SourceKind.PDF,
        options=options,
    )
    assert "schema" in prompt.lower()
    assert '"name"' in prompt


def test_prompt_includes_validation_error_on_final_retry() -> None:
    prompt = _build_prompt(
        mode=ExtractMode.METADATA,
        source_kind=SourceKind.TEXT,
        options=ExtractOptions(),
        validation_error="Missing 'title' field",
    )
    assert "Missing 'title' field" in prompt


async def test_successful_call(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = _mock_client("Extracted text content")
    result = await call_gemini(text_input, ExtractOptions(), settings, client)
    assert result == "Extracted text content"
    kwargs = client.models.generate_content.call_args.kwargs
    assert isinstance(kwargs["config"], genai_types.GenerateContentConfig)
    assert kwargs["config"].temperature == settings.gemini_temperature


async def test_retryable_error_is_retried(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = [
        Exception("connection reset"),
        SimpleNamespace(text="success after retry"),
    ]
    options = ExtractOptions(max_retries=2)

    with patch("src.extractor.services.gemini._backoff"):
        result = await call_gemini(text_input, options, settings, client)

    assert result == "success after retry"


async def test_timeout_is_retried_once_then_succeeds(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = [
        TimeoutError(),
        SimpleNamespace(text="success after timeout retry"),
    ]
    options = ExtractOptions(max_retries=5)

    with patch("src.extractor.services.gemini._backoff"):
        result = await call_gemini(text_input, options, settings, client)

    assert result == "success after timeout retry"
    assert client.models.generate_content.call_count == 2


async def test_timeout_error_has_clear_message_and_caps_retries(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = [
        TimeoutError(),
        TimeoutError(),
        SimpleNamespace(text="would-have-succeeded-later"),
    ]
    options = ExtractOptions(max_retries=5)

    with patch("src.extractor.services.gemini._backoff"):
        with pytest.raises(GeminiResponseError, match=r"timed out after 30s"):
            await call_gemini(text_input, options, settings, client)

    assert client.models.generate_content.call_count == 2


async def test_empty_response_triggers_retry(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = [
        SimpleNamespace(text=""),
        SimpleNamespace(text="valid response"),
    ]
    options = ExtractOptions(max_retries=2)

    with patch("src.extractor.services.gemini._backoff"):
        result = await call_gemini(text_input, options, settings, client)

    assert result == "valid response"


async def test_exhausted_retries_raises_gemini_error(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = [
        SimpleNamespace(text=""),
        SimpleNamespace(text=""),
        SimpleNamespace(text=""),
    ]
    options = ExtractOptions(max_retries=2)

    with patch("src.extractor.services.gemini._backoff"):
        with pytest.raises(GeminiResponseError, match="empty response"):
            await call_gemini(text_input, options, settings, client)


async def test_non_retryable_failure_raises_immediately(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = ValueError("non-retryable")
    options = ExtractOptions(max_retries=2)

    with pytest.raises(GeminiResponseError, match="non-retryable"):
        await call_gemini(text_input, options, settings, client)


async def test_zero_retries_no_retry_on_error(
    text_input: NormalizedInput, settings: Settings
) -> None:
    client = MagicMock()
    client.models.generate_content.side_effect = Exception("timeout")
    options = ExtractOptions(max_retries=0)

    with pytest.raises(GeminiResponseError):
        await call_gemini(text_input, options, settings, client)
