- **Author:**
- **Status:** Draft
- **Date:** 2026-12-24
- **Sprint:** sprint-01_2026-12-24
- **Milestone:** M1 (`docs/architecture/09-build-order.md`)

# RAG contracts

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

Typed, versioned Pydantic v2 contracts for the RAG layer: `VersionedContract` base, `DataScope`, `SourceDocument`, `Chunk`, `RetrievalResult`. They live in `src/portfolio_platform/contracts/` (`base.py`, `scope.py`, `rag.py`), as laid out in `10-repository-layout.md`.

## The Problem

Every later RAG feature depends on these shapes: the catalogue, the vector-store protocol, ingestion, FAISS, S3 Vectors and evaluation. CLAUDE.md §2.6 forbids payloads that depend on unvalidated free text. Without agreed contracts, each feature would invent its own shapes, and provenance or scope fields would be dropped.

## Goals

- `VersionedContract` base with `schema_version` (semantic) and `run_id` where applicable.
- `DataScope` (`tenant_id="local"`, `portfolio_id="default"`, `access_class="internal"`) as in `01-workflow-and-agents.md` (D2).
- `SourceDocument` and `Chunk` carry full provenance and the freshness timestamps listed in `02-rag.md` (Chunking and Freshness):
  - IDs, ticker/entity, source URI, author, content hash, access class, jurisdiction, corpus version;
  - `published_at`, `ingested_at`, `effective_at`, `expires_at`/freshness class.
- `RetrievalResult` carries the score, retrieval backend and capability flags, the citation ID and provenance.
- Contract tests, plus property tests for validation rules.

## Non-Goals

- Workflow contracts (`InvestmentIntent`, `DraftPlan` and the others), which come in M6.
- Persistence mapping, which belongs to `rag-catalogue`.
- Any embedding-dimension constant (waits for ADR-0006).

## Open Questions

- Are monetary or percentage fields needed in any RAG contract? If so, they must use `Decimal`.
- Timezone policy: UTC-aware datetimes only, with naive datetimes rejected?
- Is `run_id` required on `RetrievalResult` from M1, or only once LangGraph runs exist (M10)?
- What vocabulary does `access_class` use: a free string or an enum?

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| None | — | — |

## Project: Binding-decision compliance

_To draft. D2 and D7 apply directly._

## Project: Contracts

_To draft: this feature introduces the contracts listed in Goals at `schema_version` 1.0.0._

## Critical User Journeys (CUJs)

## Technical Plan (Architecture)

## Alternatives Considered

## Non-Functional Requirements

## Detailed Implementation Plan

### Target Files to Create/Modify

### Verification Plan

## Project: Definition of Done (CLAUDE.md §9)

- [ ] Typed contract + schema version added/updated
- [ ] Private-deployment boundary intact
- [ ] Deterministic controls tested independently of LLM behaviour (pytest + Hypothesis)
- [ ] Golden/adversarial/regression eval cases updated (if behaviour or retrieval changed)
- [ ] Tracing carries correlation IDs and redacts sensitive content
- [ ] Failure paths fail closed and are tested
- [ ] Docs, config, migrations, and (if architectural) an ADR included

---
*Drafted with EGM*
