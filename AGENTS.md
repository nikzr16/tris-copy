# AGENTS.md

## Purpose

Docs-first repo. Treat `docs/` as source of truth. Read `docs/product-roadmap.md` before starting any feature work and follow `docs/documentation-standard.md` for all doc maintenance rules.

## Architecture

FastAPI modular-monolith.

- App shell is thin: `src/main.py`, `src/config.py`, `src/dependencies.py` wire the app only.
- Shared utilities live in `src/common/`.
- Features live in self-contained modules under `src/<module>/`.
- Tests mirror source layout under `tests/`.

## Module Layout

```text
src/<module>/
  __init__.py
  router.py          # endpoints
  dependencies.py    # module-scoped DI
  exceptions.py      # module-specific errors
  schemas/           # Pydantic request/response models
  services/          # business logic, one file per responsibility
  models/            # enums and domain data models
```

Register each module in `src/main.py` with a single router include.

## Off-Limits

- **`docs/draft/`** is the user's personal brain-dump space. Never read, reference, or act on anything inside it unless the user explicitly mentions or attaches a draft file in the conversation.

## Guardrails

- Read the roadmap and relevant PRD/plan docs before starting a feature.
- Follow `docs/reference/folder-structure.md` before creating new files.
- Prefer extending an existing module over creating parallel patterns.
- Do not couple modules; move shared code to `src/common/`.
- Keep imports at file top; no inline imports unless a documented circular dep requires it.
- Treat tests as part of implementation (TDD where practical), not a follow-up task.
- Mirror `src/<module>/services/foo.py` with `tests/<module>/services/test_foo.py`.
- Never rewrite intent docs (PRDs/plans). Record divergences in `docs/decisions/` instead.
- After a coding task, run the session-close checklist in `docs/documentation-standard.md`.

## Roadmap Update Safety

**When to update status:**

- After executing a plan: mark the plan **and** its parent PRD as `shipped` when all deliverables are implemented and all acceptance criteria pass in the test suite. Tests with mocked external services (e.g. Gemini) count as verified — mocking is by design, not an environment limitation.
- After registering a new PRD: add it to the roadmap under the correct phase with status `not-started`.
- After a phase graduates: update its status and trigger field.

**When NOT to mark `shipped`:**

- Verification is genuinely blocked by an environment limit that the test suite was not designed to cover (e.g. Docker daemon unavailable for a Dockerfile smoke test). In this case keep `in-progress` and document the specific blocker in the Notes column.
- Only partial implementation happened (some plan phases remain). Update notes/log entries without changing status.

**General rules:**

- Always update both the Phase table and the PRD Registry table — they must stay in sync.
- When in doubt about whether acceptance criteria are met, ask the user before changing status.
- Add a Prioritization Log entry for every status change.
