# Project Base PRD

> **Type:** Intent | **Must stay current:** No -- record divergences in decision log

<!-- AI Context
Role: This document captures product intent for the foundational project
scaffolding -- the app shell, configuration, common utilities, dependency
management, testing infrastructure, and developer tooling that every
feature module depends on.
Use it to understand *what* the project base should provide and *why*.
Consult the implementation plan and folder-structure docs for *how*.
Do not rewrite this document during coding. If implementation diverges
from the intent described here, add an entry to the decision log instead.
-->

## Purpose

Establish the foundational project structure, app shell, and developer infrastructure so that feature modules (starting with the document extractor) can be built, tested, and deployed on a consistent base.

## Goals

- Provide a working FastAPI application that starts, serves health checks, and can accept module routers with a single `include_router` call.
- Set up typed, environment-driven configuration using `pydantic-settings` so every module can depend on a validated config object.
- Create the `src/common/` layer for shared exceptions and error handlers that all modules reuse.
- Establish the dependency management file (`pyproject.toml`) with pinned core dependencies and development tooling.
- Set up pytest with the project layout so `pytest` works out of the box from the repo root.
- Provide Docker, `.env.example`, and `.gitignore` scaffolding so the service can be containerized from day one.
- Enforce code quality tooling (linter, formatter, type checker) so every module added later inherits the same standards.

## Non-Goals

- Implementing any feature module (the extractor has its own PRD).
- Adding authentication, rate limiting, or observability (Phase 2 concerns).
- Setting up CI/CD pipelines (tracked separately in the roadmap).
- Creating production deployment manifests (Kubernetes, cloud config, etc.).

## Scope

| In Scope | Out of Scope |
|---|---|
| FastAPI app factory with lifespan handler | Feature-specific endpoints |
| `pydantic-settings` configuration from `.env` | Secrets management or vault integration |
| App-wide dependency injection scaffold | Module-specific dependencies |
| `src/common/` with base exceptions and error handlers | Business logic of any kind |
| `pyproject.toml` with core and dev dependencies | CI/CD pipeline configuration |
| pytest scaffold with `conftest.py` and test client factory | Feature-specific test suites |
| Dockerfile with Python base and LibreOffice | Orchestration (Compose, K8s) |
| `.env.example`, `.gitignore` | Production environment configuration |
| `uv` as the package manager and virtual environment tool | Supporting alternative package managers (pip, poetry, pdm) |
| Linting and formatting configuration (Ruff) | Full type coverage of future modules |
| Type checking configuration (Pyright or mypy) | Git server-side hooks |
| Pre-commit hooks for linting, formatting, and type checking | CI/CD pipeline configuration |

## User Stories

1. **As a module developer**, I want to add a new feature module by creating a folder under `src/` and including its router in `main.py` so that I do not need to configure the app, error handling, or configuration from scratch.
2. **As a module developer**, I want environment variables to be loaded and validated at startup so that I get clear errors for missing or malformed config instead of runtime surprises.
3. **As a module developer**, I want a shared base exception hierarchy and registered error handlers so that every module returns consistent error responses without duplicating handler code.
4. **As a tester**, I want `pytest` to work from the repo root with a pre-built test client factory so that I can write endpoint tests for any module without boilerplate.
5. **As a deployer**, I want a multi-stage Dockerfile that builds the service with all system dependencies (including LibreOffice) in a minimal final image so that containerized environments match what the code expects without unnecessary bloat.
6. **As a contributor**, I want pre-commit hooks to run linting, formatting, and type checking automatically so that code quality issues are caught before they enter the repository.

## Product Decisions

| Decision | Rationale |
|---|---|
| Use `uv` for package management and virtual environments | Significantly faster than pip/venv; native `pyproject.toml` support; deterministic lockfile with `uv.lock`; single tool replaces pip + venv + pip-tools |
| Use `pyproject.toml` (not `requirements.txt`) for dependency management | Single file for project metadata, dependencies, and tool configuration; aligns with modern Python packaging and `uv` conventions |
| Use Ruff for both linting and formatting | Single fast tool replaces flake8 + black + isort; reduces config surface |
| Use `pre-commit` with hooks for Ruff and Pyright | Catches lint, format, and type errors before they reach the repository; enforced locally on every commit |
| Use multi-stage Docker builds | Separates build-time dependencies from the runtime image; reduces final image size and attack surface |
| Use `pydantic-settings` for configuration | Typed settings validated at startup; consistent with Pydantic usage throughout the project |
| Include LibreOffice in the Dockerfile from the start | The extractor module (Phase 1 core feature) requires it; avoids a disruptive Dockerfile rewrite later |
| Use the app factory pattern in `main.py` | Supports testing with isolated app instances and clean lifespan management |
| Register error handlers at the app level in `src/common/error_handlers.py` | Centralizes HTTP error formatting; modules raise exceptions and the app translates them |
| Python 3.11+ as the minimum version | Required by the technical stack decision in the extractor plan; broad ecosystem support |

## Constraints

- The project structure must match `docs/reference/folder-structure.md`. Do not introduce top-level folders or files not documented there.
- All dependencies must use compatible versions. Pin minimum versions, not exact versions, in `pyproject.toml` to allow patch updates. Lock exact versions in `uv.lock` for reproducibility.
- `uv` is the only supported package manager. All setup instructions and CI recipes must use `uv` commands.
- The Dockerfile must produce a working image that passes the health check endpoint without any `.env` file (sensible defaults must exist).
- The test suite must be runnable with a bare `pytest` invocation from the repo root.
- Pre-commit hooks must pass before any commit is accepted locally. The `.pre-commit-config.yaml` must be checked into the repository.

## Deliverables

### 1. `pyproject.toml`

Project metadata, dependencies, and tool configuration.

**Core dependencies:**

| Package | Purpose |
|---|---|
| `fastapi` | Web framework |
| `uvicorn[standard]` | ASGI server |
| `pydantic` | Data validation (pulled in by FastAPI, listed for clarity) |
| `pydantic-settings` | Environment-based typed configuration |
| `python-multipart` | Multipart form/file upload support for FastAPI |
| `google-genai` | Gemini SDK for model calls and file uploads |
| `pymupdf` | Local PDF utilities |

**Dev dependencies:**

| Package | Purpose |
|---|---|
| `pytest` | Test framework |
| `pytest-asyncio` | Async test support |
| `httpx` | Async test client for FastAPI |
| `ruff` | Linter and formatter |
| `pyright` | Static type checker |
| `pre-commit` | Git hook manager for running checks before each commit |

### 2. App Shell (`src/`)

| File | Responsibility |
|---|---|
| `src/__init__.py` | Package marker |
| `src/main.py` | App factory: create FastAPI instance, register lifespan, middleware, error handlers, and module routers |
| `src/config.py` | `Settings` class using `pydantic-settings`; loads from environment / `.env`; exposes a cached `get_settings()` dependency |
| `src/dependencies.py` | App-wide FastAPI dependencies shared across modules (e.g. settings injection) |

**Configuration fields (minimum set):**

| Field | Type | Default | Purpose |
|---|---|---|---|
| `app_name` | `str` | `"tris"` | Application display name |
| `debug` | `bool` | `false` | Debug mode toggle |
| `gemini_api_key` | `str` | _(required)_ | API key for Gemini SDK |
| `gemini_model` | `str` | `"gemini-3.1-flash-lite-preview"` | Model identifier |
| `max_upload_size_mb` | `int` | `50` | Per-file upload size limit |
| `libreoffice_path` | `str` | `"libreoffice"` | Path to LibreOffice binary |

### 3. Common Layer (`src/common/`)

| File | Responsibility |
|---|---|
| `src/common/__init__.py` | Package marker |
| `src/common/exceptions.py` | Base exception classes: `AppError`, `ValidationError`, `NotFoundError`, `ExternalServiceError` with `status_code` and `error_code` attributes |
| `src/common/error_handlers.py` | FastAPI exception handlers that catch `AppError` subclasses and return a consistent JSON error envelope |

**Error response envelope:**

```json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": null
  }
}
```

### 4. Health Check Endpoint

A `GET /health` endpoint registered directly in `main.py` (not in a module) that returns:

```json
{
  "status": "ok",
  "app": "tris"
}
```

This provides a minimal liveness probe for Docker and load balancers without requiring any module to be loaded.

### 5. Test Infrastructure (`tests/`)

| File | Responsibility |
|---|---|
| `tests/__init__.py` | Package marker |
| `tests/conftest.py` | App-level fixtures: `app` factory, `client` (async httpx test client), `settings` override helper |

The test client fixture must use `httpx.AsyncClient` with `ASGITransport` so that endpoint tests do not need a running server.

### 6. Dockerfile (multi-stage)

Multi-stage build to minimize the final image size:

**Stage 1 -- builder:**

- Uses a Python 3.11+ slim base image.
- Installs `uv` for fast dependency resolution.
- Copies `pyproject.toml` and `uv.lock`.
- Runs `uv sync --frozen --no-dev` to install production dependencies into a virtual environment.

**Stage 2 -- runtime:**

- Uses a fresh Python 3.11+ slim base image.
- Installs LibreOffice and required system packages (no build tools).
- Copies the virtual environment from the builder stage.
- Copies `src/` into the image.
- Exposes port 8000.
- Runs `uvicorn src.main:app --host 0.0.0.0 --port 8000`.

This keeps build-time tools (`uv`, compilers, header files) out of the final image.

### 7. Pre-Commit Hooks (`.pre-commit-config.yaml`)

A checked-in `.pre-commit-config.yaml` that runs the following hooks on every commit:

| Hook | Tool | Purpose |
|---|---|---|
| `ruff-format` | Ruff | Auto-format staged files |
| `ruff-check` | Ruff | Lint staged files with auto-fix where safe |
| `pyright` | Pyright | Type-check staged files at basic level |

Setup after cloning: `uv run pre-commit install`. This registers the hooks into `.git/hooks/pre-commit` so they fire automatically.

### 8. Support Files

| File | Purpose |
|---|---|
| `.env.example` | Documents every environment variable the app reads, with placeholder values |
| `.gitignore` | Python, IDE, `.env`, `__pycache__`, `.venv`, `.pytest_cache`, `.ruff_cache` |
| `uv.lock` | Deterministic lockfile generated by `uv lock`; checked into version control |

## Acceptance Criteria

| # | Criterion | Verifiable By |
|---|---|---|
| 1 | `pyproject.toml` lists all core and dev dependencies with minimum version pins | Manual check |
| 2 | `uv sync` succeeds and creates a working virtual environment from a clean clone | Manual check |
| 3 | `uv.lock` is checked in and `uv sync --frozen` reproduces the environment deterministically | Manual check |
| 4 | `uv run uvicorn src.main:app` starts without error when `GEMINI_API_KEY` is set | Manual check |
| 5 | `GET /health` returns `200` with `{"status": "ok", "app": "tris"}` | Test |
| 6 | `src/config.py` raises a validation error at startup when `GEMINI_API_KEY` is missing | Test |
| 7 | A FastAPI `AppError` subclass raised in any endpoint returns the standard error envelope with the correct status code | Test |
| 8 | `uv run pytest` runs and passes from the repo root with zero configuration | Manual check |
| 9 | Test fixtures provide an async `client` that can call endpoints without a running server | Test |
| 10 | `uv run ruff check src/ tests/` passes with no errors | Manual check |
| 11 | `uv run pyright src/` reports no errors at basic level | Manual check |
| 12 | `uv run pre-commit install` registers hooks; `uv run pre-commit run --all-files` passes cleanly | Manual check |
| 13 | `docker build .` produces a multi-stage image where the final stage contains no build tools or `uv` | Manual check |
| 14 | The Docker image passes the health check endpoint | Manual check |
| 15 | Folder structure matches `docs/reference/folder-structure.md` for the app shell, common, and tests layers | Manual check |

## Roadmap Phase

**Phase:** Phase 1 -- Core Extraction (prerequisite: this PRD delivers the base that the extractor module builds on)

## Related Documents

| Document | Type | Relationship |
|---|---|---|
| `docs/product-roadmap.md` | Roadmap | Phase assignment and sequencing for this PRD |
| `docs/plan/project-base-plan.md` | Plan | Implementation path for this PRD (to be written) |
| `docs/reference/folder-structure.md` | Reference | Structural placement of the app shell and common layer |
| `docs/plan/document-extractor-plan.md` | Intent + Plan | First feature module that depends on this base |
| `docs/decisions/NNNN-*.md` | Decision log | Divergences from this PRD |

## Open Questions

_No open questions. All decisions resolved._

### Resolved

- [x] **Package manager:** `uv` is the sole supported package manager. All instructions use `uv` commands.
- [x] **Dockerfile strategy:** Multi-stage builds. Builder stage installs dependencies with `uv`; runtime stage contains only the virtual environment, application code, and system packages.
- [x] **Pre-commit hooks:** Included in this PRD. Ruff format, Ruff check, and Pyright hooks run on every commit.
