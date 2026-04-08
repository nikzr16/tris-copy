# Folder Structure

Current structure after extractor module implementation:

```text
tris/
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── dependencies.py
│   ├── common/
│   │   ├── __init__.py
│   │   ├── exceptions.py
│   │   └── error_handlers.py
│   └── extractor/
│       ├── __init__.py
│       ├── router.py
│       ├── dependencies.py
│       ├── exceptions.py
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── options.py
│       │   └── response.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── enums.py
│       │   ├── file_info.py
│       │   └── normalized.py
│       └── services/
│           ├── __init__.py
│           ├── intake.py
│           ├── validation.py
│           ├── routing.py
│           ├── preparation.py
│           ├── conversion.py
│           ├── chunking.py
│           ├── gemini.py
│           ├── extraction.py
│           └── output.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_config.py
│   ├── test_error_handling.py
│   └── extractor/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_router.py
│       └── services/
│           ├── __init__.py
│           ├── test_intake.py
│           ├── test_validation.py
│           ├── test_routing.py
│           ├── test_preparation.py
│           ├── test_conversion.py
│           ├── test_chunking.py
│           ├── test_gemini.py
│           ├── test_extraction.py
│           └── test_output.py
├── docs/
│   ├── product-roadmap.md
│   ├── documentation-standard.md
│   ├── prd/
│   │   ├── project-base-prd.md
│   │   └── document-extractor-prd.md
│   ├── plan/
│   │   ├── project-base-plan.md
│   │   └── document-extractor-plan.md
│   ├── reference/
│   │   └── folder-structure.md
│   ├── draft/
│   │   └── document-extractor-workflow.md
│   ├── decisions/
│   │   └── .gitkeep
│   └── templates/
│       ├── roadmap-template.md
│       ├── prd-template.md
│       ├── implementation-plan-template.md
│       ├── workflow-template.md
│       ├── reference-template.md
│       └── decision-log-template.md
├── pyproject.toml
├── uv.lock
├── Dockerfile
├── .pre-commit-config.yaml
├── .env.example
└── .gitignore
```

## Module Reference

### App Shell

Top-level application files. Owns the FastAPI instance and shared app wiring.

| File | Purpose |
|---|---|
| `src/main.py` | FastAPI app factory, lifespan hook, error-handler registration, router includes, and `GET /health` |
| `src/config.py` | `pydantic-settings` configuration loaded from environment variables and `.env` (includes Gemini model, temperature, timeout, and extraction concurrency controls) |
| `src/dependencies.py` | App-wide dependency exports (currently settings dependency) |

### `src/common/`

Shared utilities that any module can import.

| File | Purpose |
|---|---|
| `src/common/exceptions.py` | Base exception hierarchy (`AppError` and shared subclasses) |
| `src/common/error_handlers.py` | App-level FastAPI exception handlers with standard error envelope |

### `src/extractor/`

Document extraction module. Accepts uploaded files via `POST /extract`, validates, normalizes, sends to Gemini, and returns structured results.

| File | Purpose |
|---|---|
| `src/extractor/router.py` | `POST /extract` endpoint — file reception, options parsing, response assembly |
| `src/extractor/dependencies.py` | Module-scoped DI — Gemini client factory, settings re-export |
| `src/extractor/exceptions.py` | `ExtractorError` base and 10 error subclasses matching PRD error states |
| `src/extractor/schemas/options.py` | Request enums and models: `ExtractMode`, `OutputFormat`, `ChunkUnit`, `ChunkMergeStrategy`, `ChunkingPolicy`, `ExtractOptions` |
| `src/extractor/schemas/response.py` | Response models: `DocumentResult`, `ExtractResponse` |
| `src/extractor/models/enums.py` | Internal enums: `SourceKind`, `FileCategory` |
| `src/extractor/models/file_info.py` | `FileInfo` — internal metadata for a received file |
| `src/extractor/models/normalized.py` | `NormalizedInput` — content normalized for Gemini consumption |
| `src/extractor/services/intake.py` | Request/document ID generation, file reception |
| `src/extractor/services/validation.py` | File readability, emptiness, type support, encryption detection |
| `src/extractor/services/routing.py` | Map file extension to processing path (pdf, text, image, office) |
| `src/extractor/services/preparation.py` | Normalize native inputs into canonical form for Gemini |
| `src/extractor/services/conversion.py` | LibreOffice headless PDF conversion and fallback handling |
| `src/extractor/services/chunking.py` | Size/complexity guard, chunk splitting, chunk merging |
| `src/extractor/services/gemini.py` | Gemini API calls, strict mode prompts, generation config (temperature), retry logic, response validation |
| `src/extractor/services/extraction.py` | Per-document orchestration across all pipeline stages, including bounded file/chunk concurrency |
| `src/extractor/services/output.py` | Mode-specific output formatting and validation |

### `tests/`

Test layout mirrors source layout.

| File | Purpose |
|---|---|
| `tests/conftest.py` | App and async HTTP client fixtures with settings overrides |
| `tests/test_health.py` | Verifies `GET /health` response contract |
| `tests/test_config.py` | Verifies settings validation and default behavior |
| `tests/test_error_handling.py` | Verifies shared error envelope and status code mapping |
| `tests/extractor/conftest.py` | Shared extractor fixtures: sample file factories |
| `tests/extractor/test_router.py` | Integration tests for `POST /extract` endpoint |
| `tests/extractor/services/test_intake.py` | Tests for ID generation and file reception |
| `tests/extractor/services/test_validation.py` | Tests for all four validation checks |
| `tests/extractor/services/test_routing.py` | Tests for routing correctness per extension |
| `tests/extractor/services/test_preparation.py` | Tests for native input pass-through |
| `tests/extractor/services/test_conversion.py` | Tests for conversion success, missing binary, and failure |
| `tests/extractor/services/test_chunking.py` | Tests for chunking trigger, merge strategies, max_chunks |
| `tests/extractor/services/test_gemini.py` | Tests for prompt construction, retry behavior, response validation |
| `tests/extractor/services/test_extraction.py` | Orchestration tests with mocked services |
| `tests/extractor/services/test_output.py` | Tests for mode applicability, output formatting, schema validation |
