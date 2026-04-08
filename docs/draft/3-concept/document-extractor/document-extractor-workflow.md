# Document Extractor Workflow

This document translates the extraction workflow from `document-extractor-plan.md` into a clean pseudo-YAML format.

It is intended to describe the API-driven processing stages, decision points, and failure exits in a compact implementation-friendly structure.

## Current Runtime Status

As of the extractor module implementation:

- The app exposes `GET /health` and `POST /extract`.
- `POST /extract` accepts one or more files via multipart upload with a shared `ExtractOptions` JSON form field.
- The full extraction pipeline is wired: intake, validation, routing, preparation/conversion, complexity guard, chunking, Gemini inference, output processing, and response assembly.
- All five extraction modes (`full-text`, `summary`, `structured`, `metadata`, `table`) are operational.
- Office/OpenDocument/RTF conversion uses LibreOffice headless; fallback guidance is returned when unavailable.
- Retry with bounded exponential backoff and self-correction prompt on final attempt is implemented.
- Gemini requests include deterministic generation config by default (`temperature=0.0`) via settings.
- Extraction prompts for `full-text`, `structured`, `metadata`, and `table` modes include strict transcription instructions to reduce missed words/characters.
- File-level and chunk-level extraction can run concurrently with bounded limits from settings.
- Per-document independence is maintained in multi-document requests.
- The workflow below matches the current runtime behavior.

## Pseudo-YAML Workflow

```yaml
workflow:
  name: document-extraction
  purpose: extract content from supported business documents through a single normalized pipeline
  defaults:
    mode: full-text
    format: markdown
    max_retries: 2
    gemini_temperature: 0.0
    gemini_request_timeout_seconds: 30
    extract_batch_concurrency: 3
    extract_chunk_concurrency: 2
  api_endpoints:
    extract:
      shape: one-or-more-document request
      upload_field: files
  design_note: one request can contain one or more documents, and every document passes through the same per-document extraction stages
  request_contract:
    options_model: ExtractOptions
    response_model: ExtractResponse

  stages:
    - id: intake
      name: accept-input
      actions:
        - receive one or more uploaded files from API request
        - create one request id and one document id per uploaded file
        - default requested mode to full-text when omitted
        - capture requested mode when provided: full-text | summary | structured | metadata | table
        - capture requested output format: markdown | json | text
        - validate shared request options with Pydantic
        - require one shared options object for all uploaded files in the request

    - id: validation
      name: validate-input
      checks:
        - file is readable
        - file is non-empty
        - file type is supported
        - file is not encrypted or password-protected
      on_failure:
        unreadable_or_empty: return error.empty_or_corrupted
        unsupported_type: return error.unsupported_file_type
        encrypted: return error.action_required_unlock_or_export_pdf

    - id: routing
      name: determine-processing-path
      branches:
        pdf:
          next: native-pdf
        text:
          next: native-text
        image:
          next: native-image
        office_or_opendocument_or_rtf:
          next: conversion
        other:
          next: error.unsupported_file_type

    - id: native-pdf
      name: prepare-pdf-input
      result:
        normalized_input: pdf
      next: complexity-guard

    - id: native-text
      name: prepare-text-input
      result:
        normalized_input: text
      next: complexity-guard

    - id: native-image
      name: prepare-image-input
      result:
        normalized_input: image
      next: complexity-guard

    - id: conversion
      name: convert-office-to-pdf
      requirement:
        - LibreOffice headless must be available for automated Office handling
      actions:
        - convert source file to PDF using LibreOffice headless
      on_success:
        normalized_input: pdf
        next: complexity-guard
      on_failure:
        next: manual-pdf-fallback

    - id: manual-pdf-fallback
      name: request-user-export
      actions:
        - ask user to export the original file to PDF manually
        - accept uploaded exported PDF
      on_success:
        next: validation
      on_failure:
        next: error.manual_fallback_unavailable

    - id: complexity-guard
      name: size-and-complexity-check
      checks:
        - file size within configured limit
        - document complexity within supported scope
        - chunking policy is valid for the selected mode and file type
      on_pass:
        next: gemini-request
      on_fail:
        options:
          - chunk input according to ChunkingPolicy
          - reject with guidance
      if_not_recoverable:
        next: error.size_or_complexity_limit
      chunking_defaults:
        pdf: page
        converted_office_pdf: page
        image: page
        text: section_then_character_fallback
      chunking_rules:
        - run chunking only when allow_chunking=true and the document exceeds the single-pass target
        - reject the document if estimated chunk count exceeds max_chunks
        - merge chunk outputs in document order before final validation

    - id: gemini-request
      name: submit-to-gemini
      model: gemini-3.1-flash-lite-preview
      actions:
        - upload normalized input
        - apply prompt based on source type and requested mode
        - apply strict transcription directives for full-text structured metadata and table modes
        - send generation config with configured temperature (default 0.0) for deterministic extraction behavior
        - bound each model call with a request timeout (default 30s) and treat timeout as retryable
        - for non-text inputs (pdf, image, converted-office-pdf), include explicit instructions to describe visual content inline in square brackets
        - retry on retryable API or output failures using bounded exponential backoff
      retry_policy:
        default_max_retries: 2
        allowed_range: 0..5
        retryable_api_failures:
          - connection_reset
          - timeout (single retry cap to avoid long stall loops)
          - http_408
          - http_429
          - http_5xx
        retryable_output_failures:
          - empty_response
          - truncated_response
          - invalid_json
          - schema_validation_failure
        non_retryable_failures:
          - unsupported_type
          - encrypted_input
          - conversion_failure
          - mode_not_applicable
          - chunk_limit_rejection
        backoff:
          - 1s plus small jitter
          - 2s plus small jitter
        final_retry_behavior:
          - include validation error reason in the corrective prompt when output validation failed
      next: response-validation

    - id: response-validation
      name: validate-model-response
      checks:
        - response is non-empty
        - response matches expected mode behavior
      on_failure:
        if_retry_budget_available: retry gemini-request
        else: return error.gemini_or_model_response_failure
      on_success:
        next: mode-gate

    - id: mode-gate
      name: validate-mode-applicability
      checks:
        - full-text is valid for all supported inputs
        - summary is valid for all supported inputs
        - structured requires a caller-provided schema
        - metadata is valid for all supported inputs
        - table is valid only for pdf image and converted-office-pdf inputs
        - table is rejected for native text files including txt md json xml html csv and tsv
        - legacy doc xls and ppt follow converted-office rules only when conversion succeeds
      on_failure:
        next: error.mode_not_applicable
      on_success:
        next: output-processing

    - id: output-processing
      name: format-and-validate-output
      branches:
        full-text:
          actions:
            - preserve headings, sections, and readable structure where possible
            - for non-text inputs, include inline descriptions for meaningful visual elements such as images charts and diagrams
            - return markdown by default
        summary:
          actions:
            - produce concise document summary
            - include key visual findings for non-text inputs when they affect document meaning
            - return markdown by default
        structured:
          actions:
            - validate schema-based JSON output
          on_failure:
            if_retry_budget_available: retry gemini-request
            else: return error.structured_output_schema_error
        metadata:
          actions:
            - validate metadata JSON output
          on_failure:
            if_retry_budget_available: retry gemini-request
            else: return error.metadata_validation_error
        table:
          actions:
            - validate table extraction JSON output
          on_failure:
            if_retry_budget_available: retry gemini-request
            else: return error.table_validation_error

    - id: completion
      name: return-result
      outputs:
        - ExtractResponse with one DocumentResult per uploaded document

  errors:
    - error.empty_or_corrupted
    - error.unsupported_file_type
    - error.action_required_unlock_or_export_pdf
    - error.manual_fallback_unavailable
    - error.size_or_complexity_limit
    - error.gemini_or_model_response_failure
    - error.mode_not_applicable
    - error.structured_output_schema_error
    - error.metadata_validation_error
    - error.table_validation_error
```

## Notes

- `full-text` is the default extraction mode.
- `markdown` is the default output format.
- `max_retries=2` is the default per-document retry budget.
- `gemini_temperature=0.0` is the default model generation temperature.
- `gemini_request_timeout_seconds=30` is the default per-call timeout.
- `extract_batch_concurrency=3` and `extract_chunk_concurrency=2` are default bounded concurrency limits.
- `POST /extract` is the only extraction endpoint and accepts one or more files under `files`.
- Shared request options apply to every file in the request.
- Native image support is included in v1.
- LibreOffice is required for automated Office, OpenDocument, and RTF conversion.
- Office, OpenDocument, and RTF files are normalized to PDF before extraction.
- Chunking is governed by a Pydantic-validated `ChunkingPolicy`.
- Manual PDF fallback re-enters the same validation path as any other upload.
- Response success means both API success and usable output validation.
- Structured outputs require validation before being returned.

## Pydantic Contracts

Recommended request and response models:

```python
from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChunkUnit(str, Enum):
    AUTO = "auto"
    PAGE = "page"
    SECTION = "section"
    CHARACTER = "character"


class ChunkMergeStrategy(str, Enum):
    CONCAT_TEXT = "concat_text"
    CONCAT_MARKDOWN = "concat_markdown"
    JSON_OBJECT = "json_object"
    JSON_ARRAY = "json_array"


class ChunkingPolicy(BaseModel):
    enabled: bool = True
    unit: ChunkUnit = ChunkUnit.AUTO
    target_size: int = Field(default=10, ge=1)
    overlap: int = Field(default=1, ge=0)
    max_chunks: int = Field(default=20, ge=1, le=100)
    merge_strategy: ChunkMergeStrategy = ChunkMergeStrategy.CONCAT_MARKDOWN


class ExtractMode(str, Enum):
    FULL_TEXT = "full-text"
    SUMMARY = "summary"
    STRUCTURED = "structured"
    METADATA = "metadata"
    TABLE = "table"


class OutputFormat(str, Enum):
    JSON = "json"
    MARKDOWN = "markdown"
    TEXT = "text"


class ExtractOptions(BaseModel):
    mode: ExtractMode = ExtractMode.FULL_TEXT
    format: OutputFormat = OutputFormat.MARKDOWN
    schema: dict[str, Any] | None = None
    max_retries: int = Field(default=2, ge=0, le=5)
    allow_chunking: bool = True
    chunking: ChunkingPolicy = ChunkingPolicy()


class DocumentResult(BaseModel):
    document_id: str
    filename: str
    media_type: str
    source_kind: Literal["pdf", "text", "image", "office"]
    status: Literal["success", "error"]
    mode: ExtractMode
    format: OutputFormat
    output_text: str | None = None
    output_json: dict[str, Any] | list[Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    chunk_count: int = Field(default=1, ge=1)
    error_code: str | None = None
    error_message: str | None = None


class ExtractResponse(BaseModel):
    request_id: str
    document_count: int = Field(ge=1)
    success_count: int = Field(ge=0)
    error_count: int = Field(ge=0)
    results: list[DocumentResult]
```

## Policy Summary

- `structured` requires a caller-provided schema.
- `table` is allowed only for visually rendered inputs: PDF, image, and converted Office PDF.
- Native text inputs are never eligible for `table`.
- Chunking is page-based for PDF, converted Office PDF, and image inputs.
- Chunking is section-based for native text with character fallback when sections cannot be inferred.
- Requests use one shared `ExtractOptions` object across all uploaded files in v1.
