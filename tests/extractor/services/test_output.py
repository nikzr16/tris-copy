"""Tests for mode gate and output processing."""

from __future__ import annotations

import json

import pytest
from src.extractor.exceptions import (
    MetadataValidationError,
    ModeNotApplicableError,
    StructuredOutputSchemaError,
    TableValidationError,
)
from src.extractor.models.enums import SourceKind
from src.extractor.schemas.options import ExtractMode, ExtractOptions, OutputFormat
from src.extractor.services.output import process_output, validate_mode_applicability


class TestModeApplicability:
    def test_table_rejects_text_input(self) -> None:
        with pytest.raises(
            ModeNotApplicableError, match="not supported for native text"
        ):
            validate_mode_applicability(
                ExtractMode.TABLE, SourceKind.TEXT, ExtractOptions()
            )

    def test_table_allows_pdf(self) -> None:
        validate_mode_applicability(
            ExtractMode.TABLE, SourceKind.PDF, ExtractOptions()
        )

    def test_table_allows_image(self) -> None:
        validate_mode_applicability(
            ExtractMode.TABLE, SourceKind.IMAGE, ExtractOptions()
        )

    def test_table_allows_office(self) -> None:
        validate_mode_applicability(
            ExtractMode.TABLE, SourceKind.OFFICE, ExtractOptions()
        )

    def test_structured_rejects_missing_schema(self) -> None:
        with pytest.raises(ModeNotApplicableError, match="requires a 'schema'"):
            validate_mode_applicability(
                ExtractMode.STRUCTURED, SourceKind.PDF, ExtractOptions()
            )

    def test_structured_allows_with_schema(self) -> None:
        options = ExtractOptions(
            mode=ExtractMode.STRUCTURED,
            schema={"type": "object", "properties": {}},
        )
        validate_mode_applicability(
            ExtractMode.STRUCTURED, SourceKind.PDF, options
        )

    def test_fulltext_valid_for_all(self) -> None:
        for sk in SourceKind:
            validate_mode_applicability(
                ExtractMode.FULL_TEXT, sk, ExtractOptions()
            )

    def test_summary_valid_for_all(self) -> None:
        for sk in SourceKind:
            validate_mode_applicability(
                ExtractMode.SUMMARY, sk, ExtractOptions()
            )

    def test_metadata_valid_for_all(self) -> None:
        for sk in SourceKind:
            validate_mode_applicability(
                ExtractMode.METADATA, sk, ExtractOptions()
            )


class TestFullTextOutput:
    def test_markdown_by_default(self) -> None:
        text, json_out = process_output(
            "# Title\n\nContent",
            ExtractMode.FULL_TEXT,
            OutputFormat.MARKDOWN,
            ExtractOptions(),
        )
        assert text == "# Title\n\nContent"
        assert json_out is None

    def test_text_format_strips_markdown(self) -> None:
        text, _ = process_output(
            "# Title\n\n**bold**",
            ExtractMode.FULL_TEXT,
            OutputFormat.TEXT,
            ExtractOptions(),
        )
        assert "#" not in text
        assert "**" not in text
        assert "bold" in text

    def test_json_format_wraps_content(self) -> None:
        text, _ = process_output(
            "Hello world", ExtractMode.FULL_TEXT, OutputFormat.JSON, ExtractOptions()
        )
        parsed = json.loads(text)
        assert parsed == {"content": "Hello world"}


class TestSummaryOutput:
    def test_markdown_format(self) -> None:
        text, _ = process_output(
            "Summary here", ExtractMode.SUMMARY, OutputFormat.MARKDOWN, ExtractOptions()
        )
        assert text == "Summary here"

    def test_text_format(self) -> None:
        text, _ = process_output(
            "**Bold summary**", ExtractMode.SUMMARY, OutputFormat.TEXT, ExtractOptions()
        )
        assert "**" not in text


class TestStructuredOutput:
    def test_valid_json_with_schema(self) -> None:
        options = ExtractOptions(
            mode=ExtractMode.STRUCTURED,
            schema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        )
        _, json_out = process_output(
            '{"name": "John"}',
            ExtractMode.STRUCTURED,
            OutputFormat.JSON,
            options,
        )
        assert json_out == {"name": "John"}

    def test_invalid_json_raises(self) -> None:
        options = ExtractOptions(
            mode=ExtractMode.STRUCTURED,
            schema={"type": "object"},
        )
        with pytest.raises(StructuredOutputSchemaError, match="not valid JSON"):
            process_output(
                "not json",
                ExtractMode.STRUCTURED,
                OutputFormat.JSON,
                options,
            )

    def test_missing_required_field_raises(self) -> None:
        options = ExtractOptions(
            mode=ExtractMode.STRUCTURED,
            schema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        )
        with pytest.raises(StructuredOutputSchemaError, match="Missing required"):
            process_output(
                '{"age": 30}',
                ExtractMode.STRUCTURED,
                OutputFormat.JSON,
                options,
            )

    def test_json_in_code_fence(self) -> None:
        options = ExtractOptions(
            mode=ExtractMode.STRUCTURED,
            schema={"type": "object", "properties": {"x": {"type": "integer"}}},
        )
        _, json_out = process_output(
            '```json\n{"x": 42}\n```',
            ExtractMode.STRUCTURED,
            OutputFormat.JSON,
            options,
        )
        assert json_out == {"x": 42}


class TestMetadataOutput:
    def test_valid_metadata(self) -> None:
        _, json_out = process_output(
            '{"title": "Report", "author": "Jane"}',
            ExtractMode.METADATA, OutputFormat.JSON, ExtractOptions(),
        )
        assert json_out == {"title": "Report", "author": "Jane"}

    def test_non_object_raises(self) -> None:
        with pytest.raises(MetadataValidationError, match="must be a JSON object"):
            process_output(
                '[1, 2]', ExtractMode.METADATA, OutputFormat.JSON, ExtractOptions()
            )

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(MetadataValidationError, match="not valid JSON"):
            process_output(
                "not json", ExtractMode.METADATA, OutputFormat.JSON, ExtractOptions()
            )


class TestTableOutput:
    def test_valid_table(self) -> None:
        table_json = json.dumps([
            {"headers": ["Name", "Age"], "rows": [["Alice", "30"], ["Bob", "25"]]}
        ])
        _, json_out = process_output(
            table_json, ExtractMode.TABLE, OutputFormat.JSON, ExtractOptions()
        )
        assert isinstance(json_out, list)
        assert len(json_out) == 1

    def test_non_array_raises(self) -> None:
        with pytest.raises(TableValidationError, match="must be a JSON array"):
            process_output(
                '{"headers": []}',
                ExtractMode.TABLE,
                OutputFormat.JSON,
                ExtractOptions(),
            )

    def test_missing_headers_raises(self) -> None:
        with pytest.raises(
            TableValidationError, match="must have 'headers' and 'rows'"
        ):
            process_output(
                '[{"rows": []}]',
                ExtractMode.TABLE,
                OutputFormat.JSON,
                ExtractOptions(),
            )

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(TableValidationError, match="not valid JSON"):
            process_output(
                "not json", ExtractMode.TABLE, OutputFormat.JSON, ExtractOptions()
            )
