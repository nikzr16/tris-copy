# Document Extractor Implementation Plan

> **Type:** Plan | **Must stay current:** No -- record divergences in decision log, rewrite only during re-planning

<!-- AI Context
Role: This document describes *how* to build the document extraction module, not *what* or *why*.
Read docs/prd/document-extractor-prd.md first for intent and constraints, then use this plan
to guide implementation order, component boundaries, and technical decisions.
Do not rewrite this document during coding. If the implementation diverges from
this plan, add an entry to the decision log instead. Only rewrite during a
deliberate re-planning session.
-->

## Overview

Build the document extraction module in eight phases, each producing verifiable artifacts. The module accepts uploaded files through `POST /extract`, validates and normalizes them, optionally chunks oversized inputs, sends content to Gemini 3.1 Flash-Lite, and returns structured results. Phases are ordered by pipeline dependency: data contracts and scaffolding first, then intake/validation, native input handling, Office conversion, chunking, Gemini integration, extraction modes, and finally end-to-end integration.

The project-base layer (app factory, config, shared error handling) is already shipped. This plan builds on top of it.

## Technical Approach

- **Single normalized pipeline** -- Every input type (PDF, text, image, Office) is normalized to one of three canonical forms (`pdf`, `text`, `image`) before reaching Gemini. Office formats convert to PDF; native formats pass through directly.
- **Service-per-responsibility** -- Each stage of the workflow lives in its own service file under `src/extractor/services/`. Services are stateless functions; state flows through typed data models.
- **Pydantic everywhere** -- Request options, chunking policy, internal file metadata, and all response shapes are Pydantic models. Validation happens at data boundaries, not scattered through business logic.
- **Retry with self-correction** -- Gemini calls use bounded exponential backoff. On the final retry for an output-validation failure, the prompt includes the validation error reason so the model can self-correct.
- **Per-document independence** -- In a multi-document request, each file is processed independently. One document's failure does not abort the others.
- **Module isolation** -- The extractor registers with the app through a single `include_router` call in `src/main.py`. All schemas, services, and exceptions are module-scoped.

## System Components

| Component | File | Responsibility |
|---|---|---|
| Router | `src/extractor/router.py` | `POST /extract` endpoint, file reception, response assembly |
| Module DI | `src/extractor/dependencies.py` | Gemini client factory, module-scoped settings access |
| Module exceptions | `src/extractor/exceptions.py` | `ExtractorError` subclasses for all 10 error states |
| Request schemas | `src/extractor/schemas/options.py` | `ExtractMode`, `OutputFormat`, `ChunkUnit`, `ChunkMergeStrategy`, `ChunkingPolicy`, `ExtractOptions` |
| Response schemas | `src/extractor/schemas/response.py` | `DocumentResult`, `ExtractResponse` |
| Internal models | `src/extractor/models/enums.py` | `SourceKind`, `FileCategory` enums |
| Internal models | `src/extractor/models/file_info.py` | `FileInfo` — internal metadata for a received file |
| Intake service | `src/extractor/services/intake.py` | Request/document ID generation, file reception |
| Validation service | `src/extractor/services/validation.py` | File readability, emptiness, type support, encryption detection |
| Routing service | `src/extractor/services/routing.py` | Map file extension to processing path (`pdf`, `text`, `image`, `office`) |
| Preparation service | `src/extractor/services/preparation.py` | Normalize native inputs into canonical form for Gemini |
| Conversion service | `src/extractor/services/conversion.py` | LibreOffice headless PDF conversion and fallback handling |
| Chunking service | `src/extractor/services/chunking.py` | Size/complexity guard, chunk splitting, chunk merging |
| Gemini service | `src/extractor/services/gemini.py` | Gemini API calls, prompt construction, retry logic, response validation |
| Extraction service | `src/extractor/services/extraction.py` | Per-document orchestration across all pipeline stages |
| Output service | `src/extractor/services/output.py` | Mode-specific output formatting and validation |

## Processing Flow

The pipeline follows the stages defined in `docs/draft/document-extractor-workflow.md`:

1. **Intake** — Receive uploaded files, generate `request_id` and per-file `document_id`, parse shared `ExtractOptions`.
2. **Validation** — For each file: check readable, non-empty, supported type, not encrypted. Reject with the appropriate error on failure.
3. **Routing** — Classify each file into a processing path: `pdf`, `text`, `image`, or `office`.
4. **Preparation / Conversion** — Native files pass through. Office files convert to PDF via LibreOffice; on failure, respond with manual-fallback-required.
5. **Complexity guard** — Check file size and estimated complexity against limits. If oversized and `allow_chunking` is enabled, split according to `ChunkingPolicy`. Reject if chunk count exceeds `max_chunks`.
6. **Gemini request** — Upload normalized input, apply mode-specific prompt, call Gemini with retry.
7. **Response validation** — Verify response is non-empty and mode-appropriate. On failure, retry if budget remains (with validation error in prompt on final attempt).
8. **Mode gate** — Confirm the requested mode is applicable to the input type (e.g., reject `table` for native text).
9. **Output processing** — Format and validate per-mode output. Structured/metadata/table modes validate JSON shape.
10. **Completion** — Assemble `ExtractResponse` with one `DocumentResult` per file.

Terminal error states at any stage produce a `DocumentResult` with `status="error"` and the corresponding error code. Processing continues for remaining documents.

## Dependencies

| Dependency | Purpose |
|---|---|
| `google-genai` | Gemini SDK for model inference (already installed) |
| `pymupdf` | PDF page counting and content inspection for chunking (already installed) |
| `python-multipart` | Multipart file upload parsing (already installed) |
| LibreOffice (system) | Headless Office/OpenDocument/RTF to PDF conversion |

No new Python packages are required. All dependencies were pre-installed during the project-base phase.

## Implementation Phases

### Phase 1: Module Scaffold & Data Contracts

**Goal:** Create the extractor module directory structure, define all Pydantic schemas and enums, define module exceptions, wire a stub router into `src/main.py`, and verify the module loads.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/__init__.py` | Package marker |
| `src/extractor/router.py` | Stub `POST /extract` returning 501 Not Implemented |
| `src/extractor/dependencies.py` | Re-export settings dependency; Gemini client placeholder |
| `src/extractor/exceptions.py` | `ExtractorError(AppError)` base and 10 error subclasses matching PRD error states |
| `src/extractor/schemas/__init__.py` | Package marker |
| `src/extractor/schemas/options.py` | `ExtractMode`, `OutputFormat`, `ChunkUnit`, `ChunkMergeStrategy`, `ChunkingPolicy`, `ExtractOptions` |
| `src/extractor/schemas/response.py` | `DocumentResult`, `ExtractResponse` |
| `src/extractor/models/__init__.py` | Package marker |
| `src/extractor/models/enums.py` | `SourceKind` (`pdf`, `text`, `image`, `office`), `FileCategory` (native-pdf, native-text, native-image, office) |
| `src/extractor/models/file_info.py` | `FileInfo` with `document_id`, `filename`, `media_type`, `extension`, `file_category`, `source_kind`, `content_bytes` |
| `src/extractor/services/__init__.py` | Package marker |
| `src/main.py` | Add `include_router` for extractor |

**Tasks:**

1. Create module directories: `src/extractor/`, `src/extractor/schemas/`, `src/extractor/services/`, `src/extractor/models/`.
2. Create `src/extractor/schemas/options.py` with all request enums and models:
   - `ExtractMode` enum: `full-text`, `summary`, `structured`, `metadata`, `table`.
   - `OutputFormat` enum: `json`, `markdown`, `text`.
   - `ChunkUnit` enum: `auto`, `page`, `section`, `character`.
   - `ChunkMergeStrategy` enum: `concat_text`, `concat_markdown`, `json_object`, `json_array`.
   - `ChunkingPolicy` model with `enabled`, `unit`, `target_size`, `overlap`, `max_chunks`, `merge_strategy`.
   - `ExtractOptions` model with `mode`, `format`, `schema`, `max_retries`, `allow_chunking`, `chunking`.
3. Create `src/extractor/schemas/response.py` with `DocumentResult` and `ExtractResponse`.
4. Create `src/extractor/models/enums.py` with `SourceKind` and `FileCategory`.
5. Create `src/extractor/models/file_info.py` with the internal `FileInfo` model.
6. Create `src/extractor/exceptions.py`:
   - `ExtractorError(AppError)` base class.
   - One subclass per PRD error state: `EmptyOrCorruptedError`, `UnsupportedFileTypeError`, `EncryptedFileError`, `ManualFallbackUnavailableError`, `SizeOrComplexityLimitError`, `GeminiResponseError`, `ModeNotApplicableError`, `StructuredOutputSchemaError`, `MetadataValidationError`, `TableValidationError`.
   - Each maps to a `status_code` and `error_code` matching the PRD error table.
7. Create `src/extractor/dependencies.py` with module-scoped dependency helpers.
8. Create `src/extractor/router.py` with a stub `POST /extract` endpoint that accepts `UploadFile` list and `ExtractOptions` form field, returns 501.
9. Register the extractor router in `src/main.py` via `app.include_router(extractor_router, prefix="/extract", tags=["extractor"])`.

**Verification:**

- `uv run python -c "from src.extractor.schemas.options import ExtractOptions"` succeeds.
- `uv run python -c "from src.extractor.schemas.response import ExtractResponse"` succeeds.
- `uv run python -c "from src.extractor.exceptions import ExtractorError"` succeeds.
- `POST /extract` returns 501 with proper error envelope.
- `uv run pyright src/extractor/` reports no errors.

**PRD acceptance criteria addressed:** AC 19 (response schema), AC 20 (module structure).

---

### Phase 2: File Intake & Validation

**Goal:** Implement the intake and validation stages. Uploaded files are received, assigned IDs, and validated. Invalid files produce the correct error responses.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/intake.py` | `receive_files()` — accepts `UploadFile` list, generates `request_id` (UUID) and per-file `document_id` (UUID), reads bytes, returns list of `FileInfo` |
| `src/extractor/services/validation.py` | `validate_file(file_info)` — checks readability, emptiness, supported extension, and encryption; raises the appropriate `ExtractorError` subclass on failure |
| `tests/extractor/__init__.py` | Package marker |
| `tests/extractor/conftest.py` | Shared fixtures: sample file factories (valid PDF, empty file, unsupported extension, encrypted PDF) |
| `tests/extractor/services/test_intake.py` | Tests for ID generation and file reception |
| `tests/extractor/services/test_validation.py` | Tests for all four validation checks |

**Tasks:**

1. Create `src/extractor/services/intake.py`:
   - Generate `request_id` using `uuid4`.
   - For each `UploadFile`: generate `document_id`, read bytes, detect extension, determine `media_type`, build `FileInfo`.
2. Create `src/extractor/services/validation.py`:
   - **Readable check:** file bytes were read successfully.
   - **Empty check:** file has > 0 bytes; raise `EmptyOrCorruptedError` if empty.
   - **Supported type check:** extension is in the supported format list from the PRD; raise `UnsupportedFileTypeError` if not.
   - **Encryption check:** for PDF files, use `pymupdf` to detect encryption; raise `EncryptedFileError` if encrypted. For Office files, attempt to detect encrypted OLE/ZIP markers.
3. Define the supported extension map as a constant:
   - Native PDF: `.pdf`
   - Native text: `.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.html`
   - Native image: `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`, `.webp`
   - Office: `.docx`, `.doc`, `.xlsx`, `.xls`, `.pptx`, `.ppt`, `.odt`, `.ods`, `.odp`, `.rtf`
4. Write tests covering:
   - Valid files pass validation.
   - Empty file raises `EmptyOrCorruptedError`.
   - Unsupported extension raises `UnsupportedFileTypeError`.
   - Encrypted PDF raises `EncryptedFileError`.

**Verification:**

- `uv run pytest tests/extractor/services/test_intake.py` passes.
- `uv run pytest tests/extractor/services/test_validation.py` passes.

**PRD acceptance criteria addressed:** AC 7 (encrypted), AC 8 (unsupported type), AC 9 (empty/corrupted).

---

### Phase 3: File Routing & Native Input Preparation

**Goal:** Route each validated file to its processing path and prepare native inputs in their canonical form for downstream consumption.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/routing.py` | `route_file(file_info)` — sets `file_category` and `source_kind` based on extension |
| `src/extractor/services/preparation.py` | `prepare_native(file_info)` — returns a `NormalizedInput` dataclass containing the content bytes, source kind, and media type ready for Gemini |
| `src/extractor/models/normalized.py` | `NormalizedInput` dataclass with `content: bytes`, `source_kind: SourceKind`, `media_type: str`, `original_filename: str` |
| `tests/extractor/services/test_routing.py` | Tests for routing correctness per extension |
| `tests/extractor/services/test_preparation.py` | Tests for native input pass-through |

**Tasks:**

1. Create `src/extractor/services/routing.py`:
   - Map extensions to `FileCategory`: `native-pdf`, `native-text`, `native-image`, `office`.
   - Set `source_kind` accordingly: `pdf`, `text`, `image`, `office`.
2. Create `src/extractor/models/normalized.py` with `NormalizedInput`.
3. Create `src/extractor/services/preparation.py`:
   - PDF: wrap raw bytes as `NormalizedInput(source_kind="pdf")`.
   - Text: wrap raw bytes as `NormalizedInput(source_kind="text")`.
   - Image: wrap raw bytes as `NormalizedInput(source_kind="image")`.
4. Write routing tests covering every extension group.
5. Write preparation tests confirming pass-through for each native type.

**Verification:**

- `uv run pytest tests/extractor/services/test_routing.py` passes.
- `uv run pytest tests/extractor/services/test_preparation.py` passes.

**PRD acceptance criteria addressed:** AC 2 (PDF path), AC 3 (text path), AC 4 (image path).

---

### Phase 4: Office Conversion Pipeline

**Goal:** Implement LibreOffice headless conversion for Office, OpenDocument, and RTF files. When LibreOffice is unavailable or conversion fails, return the manual-fallback-required response.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/conversion.py` | `convert_to_pdf(file_info, settings)` — runs LibreOffice headless, returns `NormalizedInput(source_kind="pdf")` on success, raises `ManualFallbackUnavailableError` on failure |
| `tests/extractor/services/test_conversion.py` | Tests for conversion success, LibreOffice unavailable, and conversion failure |

**Tasks:**

1. Create `src/extractor/services/conversion.py`:
   - Write file bytes to a temporary directory.
   - Run `subprocess` calling `{settings.libreoffice_path} --headless --convert-to pdf --outdir {tmpdir} {input_path}`.
   - On success: read the output PDF, return `NormalizedInput`.
   - On failure (non-zero exit, missing binary, timeout): raise `ManualFallbackUnavailableError` with guidance to export to PDF manually.
   - The conversion prompt to Gemini will later tag converted-office PDFs so the model knows they originated from office documents (handled in Phase 6 prompt construction).
2. Handle legacy formats (`.doc`, `.xls`, `.ppt`) the same way — best-effort through LibreOffice.
3. Write tests:
   - Mock subprocess for successful conversion.
   - Mock subprocess raising `FileNotFoundError` (LibreOffice not installed) — verify `ManualFallbackUnavailableError`.
   - Mock subprocess with non-zero return code — verify `ManualFallbackUnavailableError`.

**Verification:**

- `uv run pytest tests/extractor/services/test_conversion.py` passes.

**PRD acceptance criteria addressed:** AC 5 (Office conversion), AC 6 (LibreOffice unavailable fallback).

---

### Phase 5: Complexity Guard & Chunking

**Goal:** Implement the size/complexity guard and the chunking pipeline. Oversized documents are split according to `ChunkingPolicy`; documents exceeding `max_chunks` are rejected.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/chunking.py` | `complexity_guard(normalized, options)` — checks size limits, decides whether to chunk; `chunk_input(normalized, policy)` — splits input; `merge_chunks(chunk_outputs, policy)` — reassembles outputs |
| `tests/extractor/services/test_chunking.py` | Tests for pass-through, chunking trigger, max_chunks rejection, merge strategies |

**Tasks:**

1. Create `src/extractor/services/chunking.py`:
   - **Size check:** compare file size against `settings.max_upload_size_mb`. Raise `SizeOrComplexityLimitError` if exceeded and chunking is disabled.
   - **Chunking decision:** if `allow_chunking` is true and the document exceeds a single-pass target size, split into chunks.
   - **Chunk splitting by source kind:**
     - `pdf` / converted office PDF: page-based using `pymupdf` (one chunk = `policy.target_size` pages with `policy.overlap` page overlap).
     - `image`: page-based (multi-page TIFF) or single chunk for single images.
     - `text`: section-based splitting (detect headings/blank-line boundaries); fall back to character-based splitting when sections cannot be inferred.
   - **Max chunks guard:** if estimated chunk count exceeds `policy.max_chunks`, raise `SizeOrComplexityLimitError`.
   - **Merge strategies:** `concat_text`, `concat_markdown` (join with section breaks), `json_object` (merge dicts), `json_array` (concatenate lists).
2. Write tests:
   - Small file passes through without chunking.
   - Oversized PDF is split into page-based chunks.
   - Oversized text is split into section/character chunks.
   - Document exceeding `max_chunks` raises `SizeOrComplexityLimitError`.
   - Chunking disabled + oversized file raises `SizeOrComplexityLimitError`.
   - Merge strategies produce expected output shapes.

**Verification:**

- `uv run pytest tests/extractor/services/test_chunking.py` passes.

**PRD acceptance criteria addressed:** AC 10 (size limit), AC 16 (chunking), AC 17 (max_chunks rejection).

---

### Phase 6: Gemini Integration & Retry

**Goal:** Implement the Gemini API client with prompt construction, bounded exponential backoff, and response validation. This is the core inference layer.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/gemini.py` | `call_gemini(normalized, options, settings)` — uploads input, constructs mode-specific prompt, calls Gemini, retries on retryable failures, validates response |
| `src/extractor/dependencies.py` | Gemini client factory using `google.genai` |
| `tests/extractor/services/test_gemini.py` | Tests for prompt construction, retry behavior, response validation |

**Tasks:**

1. Update `src/extractor/dependencies.py`:
   - Create a `get_gemini_client(settings)` factory that returns a configured `google.genai.Client` with the API key from settings.
2. Create `src/extractor/services/gemini.py`:
   - **Prompt construction:** build mode-specific prompts per `ExtractMode` and `SourceKind`. For converted-office PDFs, tag the prompt to indicate the source was an Office document (per PRD decision).
   - **Input upload:** use the Gemini SDK to upload content with appropriate MIME type.
   - **API call:** call `generate_content` with the constructed prompt and uploaded file.
   - **Retry policy:**
     - Default `max_retries=2`, configurable 0–5 via `ExtractOptions`.
     - Retryable API failures: connection reset, timeout, HTTP 408, 429, 5xx.
     - Retryable output failures: empty response, truncated response, invalid JSON, schema validation failure.
     - Non-retryable: unsupported type, encrypted input, conversion failure, mode not applicable, chunk limit rejection.
     - Backoff: 1s + jitter, 2s + jitter (exponential base).
     - On final retry for output-validation failure: include the validation error reason in the corrective prompt.
   - **Response validation:** check response is non-empty and parseable for the requested mode. Return raw response text on success; raise `GeminiResponseError` after retry exhaustion.
3. Write tests (mock the Gemini SDK):
   - Successful call returns response.
   - Retryable API error is retried up to budget, then raises `GeminiResponseError`.
   - Empty response triggers retry.
   - Final retry includes validation error in prompt.
   - Non-retryable failure is raised immediately.

**Verification:**

- `uv run pytest tests/extractor/services/test_gemini.py` passes.

**PRD acceptance criteria addressed:** AC 14 (transient failure retry), AC 15 (unusable response retry with feedback).

---

### Phase 7: Extraction Modes & Output Processing

**Goal:** Implement the mode gate and per-mode output processing. Each mode produces validated, format-appropriate output.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/output.py` | `validate_mode_applicability(mode, source_kind)` — enforces mode/input compatibility; `process_output(raw, mode, format, options)` — formats and validates per-mode output |
| `tests/extractor/services/test_output.py` | Tests for mode applicability, output formatting, schema validation |

**Tasks:**

1. Create `src/extractor/services/output.py`:
   - **Mode gate (`validate_mode_applicability`):**
     - `full-text`: valid for all inputs.
     - `summary`: valid for all inputs.
     - `structured`: valid for all inputs; requires `options.schema` to be non-null (raise `ModeNotApplicableError` if missing).
     - `metadata`: valid for all inputs.
     - `table`: valid for `pdf`, `image`, and `office` (converted) source kinds only. Raise `ModeNotApplicableError` for `text` source kind.
   - **Output processing per mode:**
     - `full-text`: preserve headings and structure; default output is Markdown. If `format=text`, strip markdown markers. If `format=json`, wrap in `{"content": "..."}`.
     - `summary`: concise summary; same format handling as full-text.
     - `structured`: parse Gemini response as JSON; validate against `options.schema` using a JSON schema validator or Pydantic model construction. Raise `StructuredOutputSchemaError` if validation fails after retries.
     - `metadata`: parse Gemini response as JSON; validate expected metadata fields. Raise `MetadataValidationError` if invalid after retries.
     - `table`: parse Gemini response as JSON array of table objects; validate table structure. Raise `TableValidationError` if invalid after retries.
2. Write tests:
   - `table` mode with text input raises `ModeNotApplicableError`.
   - `structured` mode without schema raises `ModeNotApplicableError`.
   - `full-text` mode returns Markdown by default.
   - `structured` mode with valid schema returns validated JSON.
   - `metadata` mode returns expected JSON shape.
   - All three output formats work for `full-text` and `summary`.

**Verification:**

- `uv run pytest tests/extractor/services/test_output.py` passes.

**PRD acceptance criteria addressed:** AC 11 (five modes), AC 12 (structured requires schema), AC 13 (table rejects text).

---

### Phase 8: End-to-End Orchestration & Integration

**Goal:** Wire all services into the extraction orchestrator and the router endpoint. Process multi-document requests with per-document independence. Verify all acceptance criteria end-to-end.

**Deliverables:**

| File | Key details |
|---|---|
| `src/extractor/services/extraction.py` | `extract_document(file_info, options, settings)` — orchestrates the full pipeline for a single document; `extract_batch(file_infos, options, settings)` — runs extraction for each document independently |
| `src/extractor/router.py` | Replace 501 stub with full implementation: parse options, call intake, run `extract_batch`, assemble `ExtractResponse` |
| `tests/extractor/test_router.py` | Integration tests for the endpoint |
| `tests/extractor/services/test_extraction.py` | Orchestration tests with mocked services |

**Tasks:**

1. Create `src/extractor/services/extraction.py`:
   - `extract_document(file_info, options, settings)`:
     - Run `validate_file`.
     - Run `route_file`.
     - Run `prepare_native` or `convert_to_pdf` based on route.
     - Run `validate_mode_applicability`.
     - Run `complexity_guard`; if chunking is triggered, iterate chunks through Gemini and merge.
     - Run `call_gemini` (or per-chunk calls).
     - Run `process_output`.
     - Return `DocumentResult` with `status="success"`.
     - On any `ExtractorError`: catch and return `DocumentResult` with `status="error"`, `error_code`, and `error_message`.
   - `extract_batch(file_infos, options, settings)`:
     - Process each `FileInfo` independently via `extract_document`.
     - Collect results, compute `success_count` and `error_count`.
2. Update `src/extractor/router.py`:
   - Accept `files: list[UploadFile]` and `options: str` (JSON string in form field, parsed to `ExtractOptions`).
   - Call `receive_files` to get `FileInfo` list.
   - Call `extract_batch`.
   - Assemble and return `ExtractResponse` with `request_id`, `document_count`, `success_count`, `error_count`, and `results`.
3. Write orchestration tests (mock individual services):
   - Single valid PDF produces a success `DocumentResult`.
   - Encrypted file produces an error `DocumentResult` without aborting.
   - Multi-document request with one valid and one invalid file returns mixed results.
4. Write integration tests (mock Gemini only):
   - `POST /extract` with a valid PDF returns 200 with expected response shape.
   - `POST /extract` with multiple files returns per-document results.
   - `POST /extract` with unsupported file returns error in `results`.
   - Response includes `request_id`, correct counts, and per-document `DocumentResult`.

**Verification:**

- `uv run pytest tests/extractor/` passes with all tests green.
- `uv run pyright src/extractor/` reports no errors.
- `uv run ruff check src/extractor/ tests/extractor/` passes.

**PRD acceptance criteria addressed:** AC 1 (endpoint accepts files, returns per-file results), AC 18 (multi-document independence), AC 19 (response shape).

## Acceptance Criteria Traceability

Every PRD acceptance criterion is covered by at least one implementation phase:

| AC # | Criterion | Phase |
|---|---|---|
| 1 | `POST /extract` accepts files, returns per-file `DocumentResult` | 1, 8 |
| 2 | Native PDF sent to Gemini and extracted | 3, 6 |
| 3 | Native text files sent as text and extracted | 3, 6 |
| 4 | Native image files sent as image and extracted | 3, 6 |
| 5 | Office/OpenDocument converted via LibreOffice | 4 |
| 6 | LibreOffice unavailable triggers manual fallback response | 4 |
| 7 | Encrypted files return `action_required_unlock_or_export_pdf` | 2 |
| 8 | Unsupported types return `unsupported_file_type` | 2 |
| 9 | Empty/corrupted files return `empty_or_corrupted` | 2 |
| 10 | Files exceeding size limit return `size_or_complexity_limit` | 5 |
| 11 | All five extraction modes produce mode-appropriate output | 7 |
| 12 | `structured` mode rejects missing schema | 7 |
| 13 | `table` mode rejects native text with `mode_not_applicable` | 7 |
| 14 | Transient Gemini failures retried within budget | 6 |
| 15 | Unusable model responses trigger retries with error feedback | 6 |
| 16 | Oversized documents chunked per `ChunkingPolicy` | 5 |
| 17 | Documents exceeding `max_chunks` rejected | 5 |
| 18 | Multi-document requests process files independently | 8 |
| 19 | Response includes `request_id`, counts, per-document `results` | 1, 8 |
| 20 | Module structure matches `folder-structure.md` | 1 |

## Testing Strategy

| Layer | Scope | Approach |
|---|---|---|
| Schema validation | `src/extractor/schemas/` | Unit tests instantiating models with valid/invalid data, verifying defaults and constraints |
| Validation service | `src/extractor/services/validation.py` | Unit tests with crafted file bytes (empty, encrypted PDF, unknown extension) |
| Routing service | `src/extractor/services/routing.py` | Unit tests mapping every supported extension to the correct category |
| Conversion service | `src/extractor/services/conversion.py` | Unit tests with mocked subprocess (success, failure, missing binary) |
| Chunking service | `src/extractor/services/chunking.py` | Unit tests with controlled file sizes; mock `pymupdf` for page counting |
| Gemini service | `src/extractor/services/gemini.py` | Unit tests with mocked Gemini SDK; verify prompt construction, retry counts, backoff timing, self-correction prompt |
| Output service | `src/extractor/services/output.py` | Unit tests for mode applicability rules and output format transformations |
| Extraction orchestrator | `src/extractor/services/extraction.py` | Integration tests with mocked services; verify pipeline stage ordering and error propagation |
| Router endpoint | `src/extractor/router.py` | Integration tests via `httpx.AsyncClient` with `ASGITransport`; mock Gemini only |

All tests use `pytest` with `pytest-asyncio` and `httpx.AsyncClient` via `ASGITransport`. Gemini is always mocked in tests — no real API calls. Test file layout mirrors source layout under `tests/extractor/`.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| LibreOffice headless conversion is slow or unreliable for complex Office files | Degraded user experience for Office inputs | Set a subprocess timeout (30s default); return the manual-fallback error promptly on timeout; consider async subprocess if blocking becomes an issue |
| Gemini model name changes during preview period | Broken inference calls | `gemini_model` is configurable via `Settings`; no hardcoded model name in service code |
| Gemini SDK API surface changes | Import or method call breakage | Pin `google-genai` version in `pyproject.toml`; isolate SDK usage to `gemini.py` so changes are localized |
| Chunking produces too many small fragments for certain document types | Poor extraction quality from fragmented context | Tune `target_size` defaults per source kind; provide `ChunkingPolicy.overlap` to maintain context across chunk boundaries |
| Multi-page TIFF images require special handling | Unexpected failures for image chunking | Use `pymupdf` or Pillow for multi-page image detection; treat single images as one-chunk pass-through |
| Large multipart uploads exceed server memory | Out-of-memory on file reception | Enforce `max_upload_size_mb` at the validation stage before buffering; consider streaming reads for very large files in a future iteration |
| Structured mode schema validation is too strict or too lenient | False rejections or invalid output passed through | Use JSON Schema validation for `structured` mode; metadata and table modes validate a minimal expected shape rather than strict schema |

## Roadmap Phase

**Phase:** Phase 1 -- Core Extraction

## Related Documents

| Document | Type | Relationship |
|---|---|---|
| `docs/product-roadmap.md` | Roadmap | Phase assignment and sequencing for this plan |
| `docs/prd/document-extractor-prd.md` | Intent | Product goals and constraints this plan implements |
| `docs/draft/document-extractor-workflow.md` | Workflow | Runtime processing stages and decision points |
| `docs/reference/folder-structure.md` | Reference | Structural placement of the extractor module |
| `docs/prd/project-base-prd.md` | Intent | Prerequisite app shell this module builds on |
| `docs/plan/project-base-plan.md` | Plan | Prerequisite implementation this module depends on |
| `docs/decisions/NNNN-*.md` | Decision log | Divergences from this plan |

## Open Questions

_No open questions. All decisions resolved in the PRD._
