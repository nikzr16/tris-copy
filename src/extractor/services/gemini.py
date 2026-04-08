"""Gemini API client with prompt construction, retry, and response validation."""

from __future__ import annotations

import asyncio
import json
import random
from typing import Any

from google import genai
from google.genai import types as genai_types

from src.config import Settings
from src.extractor.exceptions import GeminiResponseError
from src.extractor.models.enums import SourceKind
from src.extractor.models.normalized import NormalizedInput
from src.extractor.schemas.options import ExtractMode, ExtractOptions

_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}

_VISUAL_CONTENT_INSTRUCTION = (
    "For any images, photographs, charts, graphs, diagrams, figures, or other "
    "visual elements, include a concise inline description in square brackets "
    "(for example: [Image: Bar chart of quarterly revenue with Q3 highest]). "
    "Do not skip visual content."
)

_MODE_PROMPTS: dict[ExtractMode, str] = {
    ExtractMode.FULL_TEXT: (
        "Extract the full text content from this document. "
        "Preserve headings, sections, and readable structure. "
        "Reproduce every word, character, and number exactly as it appears. "
        "Do not paraphrase, abbreviate, or omit any content. "
        "When visual elements carry meaning, include their descriptions inline. "
        "Return the result in Markdown format."
    ),
    ExtractMode.SUMMARY: (
        "Produce a concise summary of this document. "
        "Capture the main points and key information. "
        "Include key visual findings when they affect the document meaning. "
        "Return the result in Markdown format."
    ),
    ExtractMode.STRUCTURED: (
        "Extract structured data from this document according to the "
        "provided JSON schema. "
        "Transcribe field values character-for-character from the source. "
        "Do not infer, abbreviate, or rephrase values. "
        "Include relevant visual details in schema fields "
        "when applicable. Return ONLY valid JSON matching the schema."
    ),
    ExtractMode.METADATA: (
        "Extract metadata from this document including title, author, dates, "
        "document type, language, and any other available metadata fields. "
        "Copy values exactly as they appear in the document. "
        "If inferable, include visual-signal metadata such as has_images, "
        "has_charts, or figure_count. "
        "Return ONLY valid JSON with these fields."
    ),
    ExtractMode.TABLE: (
        "Extract all visible tables from this document, including image-based "
        "or scanned tables when present. "
        "Transcribe every cell value exactly as written. "
        "Do not round numbers, abbreviate text, or drop characters. "
        "Return ONLY a valid JSON array where each element represents a table. "
        "Each table should have 'headers' (list of column names) and "
        "'rows' (list of row arrays)."
    ),
}


def _build_prompt(
    mode: ExtractMode,
    source_kind: SourceKind,
    options: ExtractOptions,
    is_converted_office: bool = False,
    validation_error: str | None = None,
) -> str:
    """Construct the mode-specific prompt."""
    parts: list[str] = []

    if is_converted_office:
        parts.append(
            "Note: This PDF was converted from a Microsoft Office or "
            "OpenDocument file. Interpret it as an office document artifact."
        )

    parts.append(_MODE_PROMPTS[mode])
    if source_kind != SourceKind.TEXT:
        parts.append(_VISUAL_CONTENT_INSTRUCTION)

    if mode == ExtractMode.STRUCTURED and options.schema_:
        schema_str = json.dumps(options.schema_, indent=2)
        parts.append(
            f"\nRequired JSON schema:\n```json\n{schema_str}\n```"
        )

    if validation_error:
        parts.append(
            f"\nIMPORTANT: The previous attempt produced invalid output. "
            f"Error: {validation_error}\n"
            f"Please correct the output to fix this error."
        )

    return "\n\n".join(parts)


def _is_retryable_exception(exc: Exception) -> bool:
    """Determine if an exception from the Gemini SDK is retryable."""
    exc_str = str(exc).lower()
    if any(term in exc_str for term in ("timeout", "connection", "reset")):
        return True
    for code in _RETRYABLE_STATUS_CODES:
        if str(code) in exc_str:
            return True
    return False


async def call_gemini(
    normalized: NormalizedInput,
    options: ExtractOptions,
    settings: Settings,
    client: genai.Client,
    is_converted_office: bool = False,
) -> str:
    """Call Gemini with retry and return the raw response text.

    Raises GeminiResponseError after retry exhaustion.
    """
    max_retries = options.max_retries
    last_validation_error: str | None = None
    timeout_retry_count = 0

    for attempt in range(max_retries + 1):
        is_final_attempt = attempt == max_retries
        validation_feedback = last_validation_error if is_final_attempt else None

        prompt = _build_prompt(
            mode=options.mode,
            source_kind=normalized.source_kind,
            options=options,
            is_converted_office=is_converted_office,
            validation_error=validation_feedback,
        )

        try:
            response_text = await _send_request(
                client=client,
                model=settings.gemini_model,
                normalized=normalized,
                prompt=prompt,
                temperature=settings.gemini_temperature,
                request_timeout_seconds=settings.gemini_request_timeout_seconds,
            )
        except GeminiResponseError:
            raise
        except Exception as exc:
            is_timeout = isinstance(exc, TimeoutError)
            if is_timeout:
                timeout_message = (
                    "Gemini request timed out after "
                    f"{settings.gemini_request_timeout_seconds:g}s."
                )
                if is_final_attempt or timeout_retry_count >= 1:
                    raise GeminiResponseError(timeout_message) from exc
                timeout_retry_count += 1
                await _backoff(attempt)
                continue

            if not _is_retryable_exception(exc) or is_final_attempt:
                raise GeminiResponseError(
                    f"Gemini API call failed: {exc}"
                ) from exc
            await _backoff(attempt)
            continue

        if not response_text or not response_text.strip():
            last_validation_error = "Empty response from model."
            if is_final_attempt:
                raise GeminiResponseError(
                    "Gemini returned an empty response after all retries."
                )
            await _backoff(attempt)
            continue

        return response_text

    raise GeminiResponseError("Gemini call failed after exhausting all retries.")


async def _send_request(
    client: genai.Client,
    model: str,
    normalized: NormalizedInput,
    prompt: str,
    temperature: float,
    request_timeout_seconds: float,
) -> str:
    """Send a single request to Gemini and return the response text."""
    contents: list[Any] = []

    if normalized.source_kind == SourceKind.TEXT:
        text_content = normalized.content.decode("utf-8", errors="replace")
        contents.append(f"Document content:\n\n{text_content}")
    else:
        contents.append(
            genai_types.Part.from_bytes(
                data=normalized.content,
                mime_type=normalized.media_type,
            )
        )

    contents.append(prompt)

    response = await asyncio.wait_for(
        asyncio.to_thread(
            client.models.generate_content,
            model=model,
            contents=contents,
            config=genai_types.GenerateContentConfig(
                temperature=temperature,
            ),
        ),
        timeout=request_timeout_seconds,
    )

    if response.text is None:
        return ""
    return response.text


async def _backoff(attempt: int) -> None:
    """Exponential backoff with jitter: 1s, 2s, 4s, ..."""
    base = min(2**attempt, 8)
    jitter = random.uniform(0, 0.5)
    await asyncio.sleep(base + jitter)
