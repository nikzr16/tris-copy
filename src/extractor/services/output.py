"""Mode gate and per-mode output processing."""

from __future__ import annotations

import json
import re
from typing import Any

from src.extractor.exceptions import (
    MetadataValidationError,
    ModeNotApplicableError,
    StructuredOutputSchemaError,
    TableValidationError,
)
from src.extractor.models.enums import SourceKind
from src.extractor.schemas.options import ExtractMode, ExtractOptions, OutputFormat


def validate_mode_applicability(
    mode: ExtractMode,
    source_kind: SourceKind,
    options: ExtractOptions,
) -> None:
    """Enforce mode/input compatibility rules.

    Raises ModeNotApplicableError when the mode is invalid for the input type.
    """
    if mode == ExtractMode.STRUCTURED and options.schema_ is None:
        raise ModeNotApplicableError(
            "Structured mode requires a 'schema' parameter."
        )

    if mode == ExtractMode.TABLE and source_kind == SourceKind.TEXT:
        raise ModeNotApplicableError(
            "Table extraction is not supported for native text files. "
            "Use PDF, image, or Office inputs."
        )


def process_output(
    raw: str,
    mode: ExtractMode,
    output_format: OutputFormat,
    options: ExtractOptions,
) -> tuple[str | None, dict[str, Any] | list[Any] | None]:
    """Format and validate raw Gemini output per mode.

    Returns (output_text, output_json). One will be set; the other will be None.
    """
    if mode == ExtractMode.FULL_TEXT:
        return _process_text_output(raw, output_format), None

    if mode == ExtractMode.SUMMARY:
        return _process_text_output(raw, output_format), None

    if mode == ExtractMode.STRUCTURED:
        return None, _process_structured_output(raw, options)

    if mode == ExtractMode.METADATA:
        return None, _process_metadata_output(raw)

    if mode == ExtractMode.TABLE:
        return None, _process_table_output(raw)

    return raw, None


def _process_text_output(raw: str, output_format: OutputFormat) -> str:
    if output_format == OutputFormat.TEXT:
        return _strip_markdown(raw)
    if output_format == OutputFormat.JSON:
        return json.dumps({"content": raw})
    return raw


def _strip_markdown(text: str) -> str:
    """Remove common markdown formatting markers."""
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    return text.strip()


def _extract_json(raw: str) -> Any:
    """Extract JSON from raw text, handling markdown code fences."""
    stripped = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", stripped, re.DOTALL)
    if fence_match:
        stripped = fence_match.group(1).strip()
    return json.loads(stripped)


def _process_structured_output(
    raw: str, options: ExtractOptions
) -> dict[str, Any] | list[Any]:
    try:
        parsed = _extract_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        raise StructuredOutputSchemaError(
            f"Structured output is not valid JSON: {exc}"
        ) from exc

    if options.schema_:
        _validate_basic_schema(parsed, options.schema_)

    return parsed


def _validate_basic_schema(data: Any, schema: dict[str, Any]) -> None:
    """Lightweight schema check: verify top-level required keys exist."""
    if not isinstance(data, dict):
        if schema.get("type") == "object":
            raise StructuredOutputSchemaError(
                "Expected a JSON object but received a different type."
            )
        return

    required = schema.get("required", [])
    properties = schema.get("properties", {})
    missing = [k for k in required if k not in data]
    if missing:
        raise StructuredOutputSchemaError(
            f"Missing required fields: {', '.join(missing)}"
        )

    for key in properties:
        if key in data and "type" in properties[key]:
            expected_type = properties[key]["type"]
            _check_field_type(key, data[key], expected_type)


def _check_field_type(field: str, value: Any, expected: str) -> None:
    type_map = {
        "string": str,
        "integer": int,
        "number": (int, float),
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    python_type = type_map.get(expected)
    if python_type and not isinstance(value, python_type):
        raise StructuredOutputSchemaError(
            f"Field '{field}' expected type '{expected}' "
            f"but got '{type(value).__name__}'."
        )


def _process_metadata_output(raw: str) -> dict[str, Any]:
    try:
        parsed = _extract_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        raise MetadataValidationError(
            f"Metadata output is not valid JSON: {exc}"
        ) from exc

    if not isinstance(parsed, dict):
        raise MetadataValidationError(
            "Metadata output must be a JSON object."
        )

    return parsed


def _process_table_output(raw: str) -> list[Any]:
    try:
        parsed = _extract_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        raise TableValidationError(
            f"Table output is not valid JSON: {exc}"
        ) from exc

    if not isinstance(parsed, list):
        raise TableValidationError(
            "Table output must be a JSON array of table objects."
        )

    for i, table in enumerate(parsed):
        if not isinstance(table, dict):
            raise TableValidationError(
                f"Table at index {i} must be a JSON object."
            )
        if "headers" not in table or "rows" not in table:
            raise TableValidationError(
                f"Table at index {i} must have 'headers' and 'rows' keys."
            )

    return parsed
