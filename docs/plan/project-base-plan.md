# Project Base Implementation Plan

> **Type:** Plan | **Must stay current:** No -- record divergences in decision log, rewrite only during re-planning

<!-- AI Context
Role: This document describes *how* to build the project foundation, not *what* or *why*.
Read docs/prd/project-base-prd.md first for intent and constraints, then use this plan
to guide implementation order, component boundaries, and technical decisions.
Do not rewrite this document during coding. If the implementation diverges from
this plan, add an entry to the decision log instead. Only rewrite during a
deliberate re-planning session.
-->

## Overview

Build the project foundation in six phases, each producing a verifiable artifact. Phases are ordered by dependency: package management and configuration first, then the common layer, the app shell, test infrastructure, code quality tooling, and finally Docker packaging. Each phase can be validated independently before moving on.

## Technical Approach

- **App factory pattern** -- `src/main.py` exposes a `create_app()` function that assembles the FastAPI instance, registers lifespan, error handlers, and module routers. This supports creating isolated app instances in tests.
- **Typed configuration** -- `src/config.py` defines a `Settings` class extending `pydantic_settings.BaseSettings`. A cached `get_settings()` function is used as a FastAPI dependency. Required fields with no default (e.g. `gemini_api_key`) cause a startup validation error when missing.
- **Centralized error handling** -- `src/common/exceptions.py` defines a base `AppError` with `status_code` and `error_code` attributes. Subclasses map to specific HTTP statuses. `src/common/error_handlers.py` registers a handler that catches `AppError` and returns a standard JSON envelope.
- **Dependency injection scaffold** -- `src/dependencies.py` provides app-wide FastAPI dependencies (e.g. settings). Module-specific dependencies live inside each module.
- **Multi-stage Docker build** -- Builder stage uses `uv` for fast dependency resolution; runtime stage carries only the virtual environment, application code, LibreOffice, and minimal system packages.

## System Components

| Component | File | Responsibility |
|---|---|---|
| Package manifest | `pyproject.toml` | Project metadata, core/dev dependencies, tool configuration for Ruff and Pyright |
| Lockfile | `uv.lock` | Deterministic dependency resolution |
| Configuration | `src/config.py` | `Settings` class, `get_settings()` dependency |
| Base exceptions | `src/common/exceptions.py` | `AppError`, `ValidationError`, `NotFoundError`, `ExternalServiceError` |
| Error handlers | `src/common/error_handlers.py` | FastAPI exception handlers returning the standard error envelope |
| App factory | `src/main.py` | `create_app()` assembling the FastAPI instance, health check endpoint |
| Shared dependencies | `src/dependencies.py` | App-wide FastAPI dependencies |
| Test fixtures | `tests/conftest.py` | `app`, `client`, `settings` override fixtures |
| Container image | `Dockerfile` | Multi-stage build with LibreOffice |
| Git hooks | `.pre-commit-config.yaml` | Ruff format, Ruff check, Pyright |
| Environment template | `.env.example` | Documents all environment variables |
| Git ignore rules | `.gitignore` | Python, IDE, env, cache exclusions |

## Processing Flow

There is no runtime processing flow for the project base. The app factory is the central assembly point:

1. `create_app()` is called (by `uvicorn` or by test fixtures).
2. Settings are loaded and validated from environment / `.env`.
3. Error handlers from `src/common/error_handlers.py` are registered.
4. Module routers are included (none in this plan; the extractor plan adds the first one).
5. The health check endpoint is available at `GET /health`.

## Dependencies

| Dependency | Purpose |
|---|---|
| `fastapi` | Web framework |
| `uvicorn[standard]` | ASGI server |
| `pydantic` | Data validation (transitive via FastAPI, listed for clarity) |
| `pydantic-settings` | Environment-based typed configuration |
| `python-multipart` | Multipart form/file upload support |
| `google-genai` | Gemini SDK (needed by extractor, installed now to avoid lockfile churn) |
| `pymupdf` | PDF utilities (needed by extractor, installed now to avoid lockfile churn) |
| `pytest` | Test framework (dev) |
| `pytest-asyncio` | Async test support (dev) |
| `httpx` | Async test client (dev) |
| `ruff` | Linter and formatter (dev) |
| `pyright` | Static type checker (dev) |
| `pre-commit` | Git hook manager (dev) |

## Implementation Phases

### Phase 1: Package & Configuration Foundation

**Goal:** Establish the package manifest, environment template, git ignore rules, and the typed configuration module so that `uv sync` produces a working environment and settings load from `.env`.

**Deliverables:**

| File | Key details |
|---|---|
| `pyproject.toml` | `[project]` metadata with `name = "tris"`, `requires-python = ">=3.11"`, all core and dev dependencies with minimum version pins. `[tool.ruff]` and `[tool.pyright]` sections (configured but not enforced until Phase 5). |
| `.gitignore` | Python bytecode, `.venv`, `.env`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, IDE folders |
| `.env.example` | Every `Settings` field with placeholder values and comments |
| `src/__init__.py` | Empty package marker |
| `src/config.py` | `Settings(BaseSettings)` with all fields from the PRD. `model_config` pointing to `.env`. Cached `get_settings()` function. |

**Tasks:**

1. Create `pyproject.toml` with project metadata and all dependencies.
   - Core: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `python-multipart`, `google-genai`, `pymupdf`.
   - Dev: `pytest`, `pytest-asyncio`, `httpx`, `ruff`, `pyright`, `pre-commit`.
   - Add `[tool.ruff]` with `target-version = "py311"`, `line-length = 88`, `select` rules, and `[tool.ruff.format]`.
   - Add `[tool.pyright]` with `pythonVersion = "3.11"`, `typeCheckingMode = "basic"`.
   - Add `[tool.pytest.ini_options]` with `asyncio_mode = "auto"`.
2. Create `.gitignore`.
3. Create `.env.example` documenting all configuration fields.
4. Create `src/__init__.py`.
5. Create `src/config.py` with the `Settings` class and `get_settings()`.
6. Run `uv sync` to generate `uv.lock` and verify the environment.

**Verification:**

- `uv sync` completes without errors.
- `uv.lock` is generated.
- `uv run python -c "from src.config import get_settings"` succeeds (with `GEMINI_API_KEY` set).
- Missing `GEMINI_API_KEY` raises a validation error.

---

### Phase 2: Common Layer

**Goal:** Create the shared exception hierarchy and error handlers that all modules will reuse.

**Deliverables:**

| File | Key details |
|---|---|
| `src/common/__init__.py` | Package marker |
| `src/common/exceptions.py` | `AppError(Exception)` base with `status_code`, `error_code`, `message`, `details` attributes. Subclasses: `ValidationError` (422), `NotFoundError` (404), `ExternalServiceError` (502). |
| `src/common/error_handlers.py` | `register_error_handlers(app)` function that adds a handler for `AppError` returning the standard JSON envelope: `{"error": {"code": ..., "message": ..., "details": ...}}` |

**Tasks:**

1. Create `src/common/__init__.py`.
2. Create `src/common/exceptions.py` with `AppError` and its subclasses.
   - `AppError` accepts `message: str`, optional `details: Any = None`.
   - Each subclass sets `status_code` and `error_code` as class-level defaults.
   - `ValidationError`: `status_code=422`, `error_code="VALIDATION_ERROR"`.
   - `NotFoundError`: `status_code=404`, `error_code="NOT_FOUND"`.
   - `ExternalServiceError`: `status_code=502`, `error_code="EXTERNAL_SERVICE_ERROR"`.
3. Create `src/common/error_handlers.py` with `register_error_handlers(app)`.
   - Register a handler for `AppError` that returns `JSONResponse` with the error envelope.
   - Register a fallback handler for unhandled `Exception` that returns a 500 envelope with `error_code="INTERNAL_ERROR"` and a generic message (no stack trace in the response body).

**Verification:**

- `uv run python -c "from src.common.exceptions import AppError, ValidationError, NotFoundError, ExternalServiceError"` succeeds.
- `uv run python -c "from src.common.error_handlers import register_error_handlers"` succeeds.

---

### Phase 3: App Shell

**Goal:** Wire the FastAPI application factory with lifespan, error handlers, shared dependencies, and the health check endpoint.

**Deliverables:**

| File | Key details |
|---|---|
| `src/main.py` | `create_app()` function returning a configured `FastAPI` instance. Registers error handlers via `register_error_handlers()`. Defines `GET /health` inline. Exports `app = create_app()` for uvicorn. |
| `src/dependencies.py` | `get_settings` re-exported or aliased for use as a FastAPI `Depends()` across modules. |

**Tasks:**

1. Create `src/dependencies.py` exposing `get_settings` for dependency injection.
2. Create `src/main.py`:
   - Import `register_error_handlers` from `src.common.error_handlers`.
   - Define an async lifespan context manager (empty body for now; provides the hook for future startup/shutdown logic).
   - Define `create_app()` that:
     - Creates `FastAPI(title=settings.app_name, lifespan=lifespan)`.
     - Calls `register_error_handlers(app)`.
     - Registers `GET /health` returning `{"status": "ok", "app": "tris"}`.
   - Export `app = create_app()` at module level so `uvicorn src.main:app` works.

**Verification:**

- `uv run uvicorn src.main:app --host 127.0.0.1 --port 8000` starts (with `GEMINI_API_KEY` set).
- `GET http://127.0.0.1:8000/health` returns `200 {"status": "ok", "app": "tris"}`.
- Startup fails with a clear validation error when `GEMINI_API_KEY` is not set.

---

### Phase 4: Test Infrastructure

**Goal:** Set up pytest so that `uv run pytest` works from the repo root. Provide fixtures for an async test client and settings overrides. Write tests that validate the acceptance criteria.

**Deliverables:**

| File | Key details |
|---|---|
| `tests/__init__.py` | Package marker |
| `tests/conftest.py` | `app` fixture calling `create_app()` with overridden settings. `client` fixture using `httpx.AsyncClient` with `ASGITransport`. `override_settings` helper. |
| `tests/test_health.py` | Tests for the health check endpoint |
| `tests/test_config.py` | Tests for configuration validation |
| `tests/test_error_handling.py` | Tests for the error envelope |

**Tasks:**

1. Create `tests/__init__.py`.
2. Create `tests/conftest.py`:
   - `test_settings` fixture returning a `Settings` instance with test-safe defaults (dummy `gemini_api_key`).
   - `app` fixture that creates an app with `get_settings` overridden to return `test_settings`.
   - `client` fixture yielding an `httpx.AsyncClient(transport=ASGITransport(app=app))`.
3. Create `tests/test_health.py`:
   - Test: `GET /health` returns 200 with `{"status": "ok", "app": "tris"}`.
4. Create `tests/test_config.py`:
   - Test: `Settings` loads with valid env vars.
   - Test: missing `gemini_api_key` raises `ValidationError`.
   - Test: default values are applied correctly.
5. Create `tests/test_error_handling.py`:
   - Register a temporary test route that raises each `AppError` subclass.
   - Test: `AppError` subclass returns the correct status code and error envelope.
   - Test: unhandled exception returns 500 with `INTERNAL_ERROR` code.

**Verification:**

- `uv run pytest` passes from the repo root with zero configuration.
- All acceptance criteria related to tests (AC 5, 6, 7, 9) are covered.

---

### Phase 5: Code Quality & Dev Tooling

**Goal:** Finalize Ruff and Pyright configuration, create the pre-commit config, and verify all checks pass across the codebase.

**Deliverables:**

| File | Key details |
|---|---|
| `.pre-commit-config.yaml` | Hooks for `ruff-format`, `ruff check --fix`, and `pyright` |

**Tasks:**

1. Create `.pre-commit-config.yaml` with:
   - `ruff-pre-commit` repo for `ruff-format` and `ruff` (check with `--fix`) hooks.
   - A `local` hook for `pyright` running `uv run pyright src/` at the `basic` level.
2. Run `uv run ruff check src/ tests/` and fix any issues.
3. Run `uv run ruff format src/ tests/` and verify no changes.
4. Run `uv run pyright src/` and fix any type errors.
5. Run `uv run pre-commit install` to register hooks.
6. Run `uv run pre-commit run --all-files` and verify clean output.

**Verification:**

- `uv run ruff check src/ tests/` passes with no errors.
- `uv run pyright src/` reports no errors at basic level.
- `uv run pre-commit run --all-files` passes cleanly.

---

### Phase 6: Docker

**Goal:** Create a multi-stage Dockerfile that builds a minimal runtime image with LibreOffice and passes the health check.

**Deliverables:**

| File | Key details |
|---|---|
| `Dockerfile` | Two-stage build: builder (Python 3.11-slim + uv + dependency install) and runtime (Python 3.11-slim + LibreOffice + venv + src). |

**Tasks:**

1. Create the `Dockerfile`:
   - **Stage 1 (builder):** Base `python:3.11-slim`. Install `uv` via the official installer or pip. Copy `pyproject.toml` and `uv.lock`. Run `uv sync --frozen --no-dev` to install production deps into `.venv`.
   - **Stage 2 (runtime):** Fresh `python:3.11-slim`. Install `libreoffice-nogui` (or `libreoffice`) and minimal runtime system packages via `apt-get`. Copy `.venv` from builder. Copy `src/`. Set `PATH` to include `.venv/bin`. Expose port 8000. `CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]`.
2. Build the image: `docker build -t tris .`.
3. Run the container: `docker run -e GEMINI_API_KEY=test -p 8000:8000 tris`.
4. Verify `GET http://localhost:8000/health` returns `200 {"status": "ok", "app": "tris"}`.
5. Verify the final image does not contain `uv` or build tools: `docker run tris which uv` should fail.

**Verification:**

- `docker build .` completes successfully.
- Container starts and the health check endpoint responds with 200.
- Final image has no `uv` binary or compiler toolchains.

## Testing Strategy

| Layer | Scope | Approach |
|---|---|---|
| Config validation | `src/config.py` | Unit tests instantiating `Settings` with various env combinations |
| Error handling | `src/common/` | Unit tests raising each `AppError` subclass through a temporary test route and asserting status codes and envelope shape |
| Health check | `src/main.py` | Integration test hitting `GET /health` via the async test client |
| Docker | `Dockerfile` | Manual verification: build, run, curl health check |
| Tooling | `.pre-commit-config.yaml` | Manual verification: `pre-commit run --all-files` |

All automated tests use `pytest` with `pytest-asyncio` and `httpx.AsyncClient` via `ASGITransport`. No running server is needed.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| LibreOffice package size inflates the Docker image beyond practical limits | Slow builds and deploys | Use `libreoffice-nogui` or `libreoffice-core` to minimize installed components; investigate Alpine as a base if Debian slim is too large |
| `google-genai` SDK introduces transitive dependency conflicts | Blocked `uv sync` | Pin a known-good version; check compatibility before upgrading |
| Pyright strict mode flags too many issues in third-party stubs | Noisy CI, developer frustration | Use `typeCheckingMode = "basic"` as specified in the PRD; promote to standard only when the team is ready |
| Pre-commit hooks slow down the commit cycle | Developer friction | Use Ruff (sub-second) for lint/format; scope Pyright to `src/` only; consider making Pyright a CI-only check if local performance is unacceptable |

## Roadmap Phase

**Phase:** Phase 1 -- Core Extraction (prerequisite: this plan delivers the base that the extractor module builds on)

## Related Documents

| Document | Type | Relationship |
|---|---|---|
| `docs/product-roadmap.md` | Roadmap | Phase assignment and sequencing for this plan |
| `docs/prd/project-base-prd.md` | Intent | Product goals and constraints this plan implements |
| `docs/reference/folder-structure.md` | Reference | Structural placement of planned components |
| `docs/plan/document-extractor-plan.md` | Plan | First feature module that depends on this base |
| `docs/decisions/NNNN-*.md` | Decision log | Divergences from this plan |

## Open Questions

_No open questions. All decisions resolved in the PRD._
