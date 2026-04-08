# Product Roadmap

> **Type:** Roadmap | **Must stay current:** Yes -- update when phases, features, or priorities change

<!-- AI Context
Role: This is the top-level sequencing document for the entire product.
It defines development phases, maps PRDs to phases, and captures the
rationale for ordering. Use it to understand *what is being built when*
and *why that order was chosen*.

When a new PRD is created, register it here under the appropriate phase.
When a feature ships or a phase graduates, update the status columns.
When priorities shift, update phase assignments and record the reasoning
in the Prioritization Log below.

Individual PRDs hold feature-level detail. This document holds the
cross-feature ordering logic. Do not duplicate PRD content here.
-->

## Product Vision

Tris is a modular document intelligence service. It starts with reliable document extraction and grows into a platform that can ingest, understand, and act on business documents at scale.

## Phasing Strategy

Phases are defined by **capability tiers and user base readiness**:

- **Phase 1** delivers core value with zero user management overhead -- prove the extraction pipeline works.
- **Phase 2** adds the infrastructure needed once real users depend on the service.
- **Phase 3** expands capabilities based on what users actually request after using Phases 1-2.

A phase graduates when its graduation criteria are met. Features within a phase ship incrementally, but the phase is not considered complete until all its PRDs reach shipped status.

## Phases

### Phase 1: Core Extraction

**Trigger:** Project kickoff.
**Graduation criteria:** The extractor handles PDF, text, image, and Office inputs end-to-end with all five extraction modes operational and tested.

| PRD | Module | Status | Notes |
|---|---|---|---|
| `docs/prd/project-base-prd.md` | `src/`, `src/common/`, `tests/` | shipped | Project base scope delivered: app shell, config, common layer, tests, tooling, and Dockerfile implemented |
| `docs/plan/project-base-plan.md` | `src/`, `src/common/`, `tests/` | shipped | Plan execution completed for base scaffolding and quality verification (local daemon-dependent Docker run pending) |
| `docs/prd/document-extractor-prd.md` | `src/extractor/` | shipped | All 20 acceptance criteria verified by test suite; full pipeline operational |
| `docs/plan/document-extractor-plan.md` | `src/extractor/` | shipped | All 8 implementation phases executed; 116 tests passing; pyright and ruff clean |

### Phase 2: Service Foundation

**Trigger:** Phase 1 graduated; service is deployed and handling real documents.
**Graduation criteria:** _Defined when Phase 2 PRDs are written._

| PRD | Module | Status | Notes |
|---|---|---|---|
| | | | _PRDs to be written based on Phase 1 learnings and early user needs_ |

Likely candidates (not yet committed):
- API key authentication and usage tracking
- Operational logging and observability
- Rate limiting and quota management

### Phase 3: Platform Expansion

**Trigger:** Phase 2 graduated; stable user base with recurring usage patterns.
**Graduation criteria:** _Defined when Phase 3 PRDs are written._

| PRD | Module | Status | Notes |
|---|---|---|---|
| | | | _PRDs to be written based on Phase 2 learnings and user requests_ |

Likely candidates (not yet committed):
- Batch/async extraction for large document sets
- Webhook notifications for completed extractions
- Template library for common document types
- Multi-model support beyond Gemini

## Cross-Cutting Concerns

| Concern | Introduced In | Matured In | Current State |
|---|---|---|---|
| Docker packaging | Phase 1 | Phase 2 | Dockerfile implemented in project base; runtime validation pending local daemon |
| Error handling patterns | Phase 1 | Phase 1 | Implemented in `src/common/` with shared handlers and envelope |
| Configuration management | Phase 1 | Phase 2 | Implemented in `src/config.py` with `pydantic-settings` |
| CI/CD pipeline | Phase 1 | Phase 2 | Not started |
| Authentication | Phase 2 | Phase 2 | Not started |
| Observability | Phase 2 | Phase 3 | Not started |

## PRD Registry

| PRD | Phase | Module | Status |
|---|---|---|---|
| `docs/prd/project-base-prd.md` | Phase 1 | `src/`, `src/common/`, `tests/` | shipped |
| `docs/plan/project-base-plan.md` | Phase 1 | `src/`, `src/common/`, `tests/` | shipped |
| `docs/prd/document-extractor-prd.md` | Phase 1 | `src/extractor/` | shipped |
| `docs/plan/document-extractor-plan.md` | Phase 1 | `src/extractor/` | shipped |

## Prioritization Log

| Date | Change | Reason |
|---|---|---|
| 2026-04-01 | Created roadmap; placed document extractor as sole Phase 1 feature | Extraction is the core value proposition and must be proven before adding infrastructure or platform features |
| 2026-04-01 | Added `document-extractor-prd.md` to Phase 1; split intent from plan | PRD captures product intent separately so the plan document focuses on implementation |
| 2026-04-01 | Moved PRD files into `docs/prd/` subfolder | Keeps all PRDs organized in a dedicated folder as the number of PRDs grows |
| 2026-04-01 | Moved plans into `docs/plan/` and references into `docs/reference/` | Type-based subfolder organization for all doc categories |
| 2026-04-01 | Added `project-base-plan.md` to Phase 1 | Implementation plan for the project base PRD |
| 2026-04-02 | Started executing `project-base-plan.md`; scaffold, tests, and tooling added | Establishes the shared app foundation before completing extractor module delivery |
| 2026-04-02 | Marked `project-base-prd.md` and `project-base-plan.md` as shipped in Phase 1 | Project base implementation is complete and ready for extractor module integration |
| 2026-04-02 | Executed all 8 phases of `document-extractor-plan.md`; marked PRD and plan as shipped | Full extractor pipeline implemented with 108 module tests (116 total); all 20 ACs verified by tests; pyright and ruff clean |

## Related Documents

| Document | Type | Relationship |
|---|---|---|
| `docs/documentation-standard.md` | Standard | Governs how all docs are maintained |
| `docs/reference/folder-structure.md` | Reference | Structural placement of modules |
| `docs/plan/document-extractor-plan.md` | Plan | Phase 1 implementation path |
| `docs/draft/document-extractor-workflow.md` | Workflow | Phase 1 runtime behavior |
| `docs/decisions/NNNN-*.md` | Decision log | Deviations that may affect roadmap |
