# Document Extractor PRD

> **Type:** Intent | **Must stay current:** No -- record divergences in decision log

<!-- AI Context
Role: This document captures product intent for the document extraction module.
Use it to understand *what* the extractor should do and *why*.
Consult the implementation plan (`document-extractor-plan.md`) and workflow
(`draft/document-extractor-workflow.md`) for *how*.
Do not rewrite this document during coding. If implementation diverges
from the intent described here, add an entry to the decision log instead.
-->

## Purpose

Build a document extraction module that uses Gemini 3.1 Flash-Lite to extract content from business documents. The module accepts uploaded files through a single API endpoint, validates them, normalizes unsupported office formats into PDF, sends the result to Gemini, and returns extracted content in a consistent output format.

The extractor is the first feature module in the Tris platform and the core value proposition that must be proven before expanding into infrastructure or platform capabilities.

## Goals

- Support real document ingestion across PDF, plain text, images, and Microsoft Office / OpenDocument formats -- not just PDF-only input.
- Make Microsoft Office and OpenDocument files usable through automated PDF conversion with a clear manual fallback.
- Keep the first version operationally simple and predictable with a single normalized extraction pipeline.
- Support single-document and multi-document extraction through one endpoint.
- Return extraction results suitable for downstream automation in multiple output modes.

## Non-Goals

- Native parsing of Microsoft Office binary formats inside Gemini.
- Local semantic parsing fallback for `.docx`, `.xlsx`, `.pptx`.
- Full OCR engine development with Tesseract or custom ML pipelines.
- High-fidelity recreation of original document layout in output.
- Per-file option overrides within a single request (v1 uses shared options).

## Scope

| In Scope | Out of Scope |
|---|---|
| Native extraction for PDF, plain text, and image inputs | Custom OCR subsystem |
| Automated Office/OpenDocument to PDF conversion via LibreOffice | Local structured-extraction fallback for Office files |
| Manual PDF export fallback when automated conversion is unavailable | Advanced legacy Office (`.doc`, `.xls`, `.ppt`) recovery workflows |
| Five extraction modes: `full-text`, `summary`, `structured`, `metadata`, `table` | Batch/async extraction with webhook delivery |
| Three output formats: JSON, Markdown, plain text | Streaming extraction output |
| Schema-based structured output with validation | User-managed extraction templates |
| Multi-document upload in a single request | Per-file option overrides within a request |
| Standardized chunking for oversized or complex documents | Custom chunking algorithms beyond the built-in policy |
| Bounded retry with exponential backoff | Unlimited or user-managed retry orchestration |
| Explicit error states for every known failure class | Silent failure or partial success without per-document status |
| Legacy `.doc`, `.xls`, `.ppt` as best-effort only | Guaranteed fidelity for legacy Office formats |

## User Stories

1. **As an API consumer**, I want to upload a PDF and receive its extracted text content so that I can feed it into downstream processing without manual transcription.
2. **As an API consumer**, I want to upload a `.docx` or `.xlsx` file and have it automatically converted and extracted so that I do not need to manually export to PDF first.
3. **As an API consumer**, I want to upload multiple documents in a single request and receive per-document results so that I can process batches without multiple API calls.
4. **As an API consumer**, I want to request a specific extraction mode (full-text, summary, structured, metadata, or table) so that I get the output shape my application needs.
5. **As an API consumer**, I want to provide a JSON schema for structured mode so that I receive extraction output that matches my application's data contract.
6. **As an API consumer**, I want clear error responses when a file is unsupported, encrypted, or too large so that I can take corrective action without guessing what went wrong.
7. **As an API consumer**, I want the service to handle transient Gemini failures with bounded retries so that occasional API instability does not require me to build retry logic.
8. **As an API consumer**, I want the service to chunk oversized documents automatically so that large files are extracted without me needing to split them manually.
9. **As an operator**, I want LibreOffice-based conversion to be the only external system dependency so that deployment remains simple and predictable.
10. **As an operator**, I want the manual PDF fallback to re-enter the same validation pipeline as any other upload so that there is one code path to maintain and monitor.

## Product Decisions

| Decision | Rationale |
|---|---|
| LibreOffice is required for all automated Office and OpenDocument handling | Only practical headless conversion tool with broad format coverage; avoids building custom parsers |
| `POST /extract` is the only extraction endpoint | Simplifies the API surface; one endpoint handles single and multi-document requests |
| One shared options object per request (no per-file overrides in v1) | Reduces complexity and edge cases in the first version; per-file overrides can be added later |
| Legacy `.doc`, `.xls`, `.ppt` are best-effort only | LibreOffice conversion quality varies for legacy binary formats; setting expectations avoids false confidence |
| `full-text` is the default extraction mode | Most common use case; callers who need specific modes opt in explicitly |
| Native image support is included in v1 | Gemini natively supports image input; enables OCR-style extraction with no additional infrastructure |
| `structured` mode requires a caller-provided schema | Prevents ambiguous output; the caller defines exactly what they expect |
| `table` mode is rejected for native text files | Tables in plain text lack the visual structure that Gemini uses for table extraction; avoids misleading results |
| Chunking is governed by a validated policy object | Standardizes chunking behavior across all input types; avoids ad hoc per-handler logic |
| Response validation distinguishes API success from usable output | A 200 from Gemini does not guarantee useful content; explicit validation catches empty, truncated, or malformed responses |
| Office conversion prompt explicitly identifies the source | Helps Gemini interpret converted PDFs as office artifacts rather than born-digital PDFs, improving extraction quality |

## Supported Input Formats

### Native inputs (sent directly to Gemini)

| Format Group | Extensions |
|---|---|
| PDF | `.pdf` |
| Plain text | `.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.html` |
| Images | `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`, `.webp` |

### Office inputs (converted to PDF before extraction)

| Format Group | Extensions | Fallback |
|---|---|---|
| Microsoft Word | `.docx`, `.doc` | Manual export to PDF |
| Microsoft Excel | `.xlsx`, `.xls` | Manual export to PDF |
| Microsoft PowerPoint | `.pptx`, `.ppt` | Manual export to PDF |
| OpenDocument Text | `.odt` | Manual export to PDF |
| OpenDocument Spreadsheet | `.ods` | Manual export to PDF |
| OpenDocument Presentation | `.odp` | Manual export to PDF |
| Rich Text Format | `.rtf` | Manual export to PDF |

## Extraction Modes

| Mode | Purpose | Default Output | Applicability |
|---|---|---|---|
| `full-text` | Extract readable content preserving structure | Markdown | All supported inputs |
| `summary` | Produce a concise document summary | Markdown | All supported inputs |
| `structured` | Return controlled JSON output using a caller-provided schema | JSON | All supported inputs; requires `schema` parameter |
| `metadata` | Return title, dates, author-like fields, and document signals | JSON | All supported inputs |
| `table` | Extract visible tables from visually rendered documents | JSON | PDF, images, and converted Office PDFs only; rejected for native text |

## Error States

The extractor must return explicit, actionable error responses for every known failure class:

| Error | Trigger |
|---|---|
| `empty_or_corrupted` | File is unreadable or has zero content |
| `unsupported_file_type` | File extension is not in the supported format list |
| `action_required_unlock_or_export_pdf` | File is encrypted or password-protected |
| `manual_fallback_unavailable` | Automated conversion failed and no manual PDF was provided |
| `size_or_complexity_limit` | File exceeds configured size or complexity gates |
| `gemini_or_model_response_failure` | Gemini API or model output failed after retry exhaustion |
| `mode_not_applicable` | Requested mode is not valid for the input type |
| `structured_output_schema_error` | Structured JSON output failed schema validation after retries |
| `metadata_validation_error` | Metadata JSON output failed validation after retries |
| `table_validation_error` | Table extraction JSON output failed validation after retries |

## Constraints

- The extractor module must live under `src/extractor/` and follow the module layout defined in `AGENTS.md` and `docs/reference/folder-structure.md`.
- The extractor registers with the app through a single `include_router` call in `src/main.py`.
- All request and response schemas are module-scoped under `src/extractor/schemas/`.
- Chunking behavior is controlled through a Pydantic-validated `ChunkingPolicy` object, not ad hoc per-handler logic.
- The retry policy uses exponential backoff (1s, 2s with jitter) with a default budget of 2 retries per document (configurable 0--5).
- On the final retry for output-validation failure, the prompt must include the validation error reason for model self-correction.
- Gemini model name must be configurable to accommodate preview model changes.
- LibreOffice is a required system dependency for automated Office handling; its absence triggers the manual fallback path, not an application error.

## Acceptance Criteria

| # | Criterion | Verifiable By |
|---|---|---|
| 1 | `POST /extract` accepts one or more files via multipart upload and returns one `DocumentResult` per file | Test |
| 2 | Native PDF files are sent directly to Gemini and extracted successfully | Test |
| 3 | Native text files (`.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.html`) are sent as text content and extracted | Test |
| 4 | Native image files (`.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`, `.webp`) are sent as image input and extracted | Test |
| 5 | Office and OpenDocument files are converted to PDF via LibreOffice and extracted | Test |
| 6 | When LibreOffice is unavailable, the response indicates the manual PDF fallback is required | Test |
| 7 | Encrypted or password-protected files return `action_required_unlock_or_export_pdf` | Test |
| 8 | Unsupported file types return `unsupported_file_type` | Test |
| 9 | Empty or corrupted files return `empty_or_corrupted` | Test |
| 10 | Files exceeding the configured size limit return `size_or_complexity_limit` | Test |
| 11 | All five extraction modes (`full-text`, `summary`, `structured`, `metadata`, `table`) produce mode-appropriate output | Test |
| 12 | `structured` mode rejects requests missing the `schema` parameter | Test |
| 13 | `table` mode rejects native text inputs with `mode_not_applicable` | Test |
| 14 | Transient Gemini failures (timeout, 429, 5xx) are retried within the configured budget | Test |
| 15 | Unusable model responses (empty, truncated, invalid JSON) trigger retries with validation error feedback on the final attempt | Test |
| 16 | Oversized documents are chunked according to `ChunkingPolicy` when `allow_chunking` is enabled | Test |
| 17 | Documents exceeding `max_chunks` are rejected instead of partially processed | Test |
| 18 | Multi-document requests process each file independently with per-document status in the response | Test |
| 19 | The response includes `request_id`, `document_count`, `success_count`, `error_count`, and per-document `results` | Test |
| 20 | The extractor module structure matches `docs/reference/folder-structure.md` | Manual check |

## Roadmap Phase

**Phase:** Phase 1 -- Core Extraction

## Related Documents

| Document | Type | Relationship |
|---|---|---|
| `docs/product-roadmap.md` | Roadmap | Phase assignment and sequencing for this PRD |
| `docs/plan/document-extractor-plan.md` | Plan | Implementation path and technical architecture |
| `docs/draft/document-extractor-workflow.md` | Workflow | Runtime processing stages and decision points |
| `docs/reference/folder-structure.md` | Reference | Structural placement of the extractor module |
| `docs/prd/project-base-prd.md` | Intent | Prerequisite app shell and infrastructure this module depends on |
| `docs/decisions/NNNN-*.md` | Decision log | Divergences from this PRD |

## Open Questions

_No open questions. All decisions resolved in the plan document._

### Resolved

- [x] **Office handling strategy:** LibreOffice headless conversion to PDF with manual export fallback.
- [x] **Endpoint design:** Single `POST /extract` endpoint accepting one or more files.
- [x] **Legacy Office support:** Best-effort only for `.doc`, `.xls`, `.ppt`.
- [x] **Default mode:** `full-text` with Markdown output.
- [x] **Image support:** Included in v1 via Gemini native image input.
- [x] **Per-file overrides:** Excluded from v1; one shared options object per request.
- [x] **Chunking approach:** Standardized through Pydantic-validated `ChunkingPolicy`.
- [x] **Retry policy:** Bounded exponential backoff with self-correction prompt on final attempt.
