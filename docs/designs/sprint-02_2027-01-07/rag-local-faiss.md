- **Author:**
- **Status:** Draft
- **Date:** 2027-01-07
- **Sprint:** sprint-02_2027-01-07
- **Milestone:** M2 (`docs/architecture/09-build-order.md`)

# Local FAISS vector store

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

`FaissInMemoryVectorStore` implements the `VectorStore` protocol for local dev and Tier-1 tests (`rag/vector_store/adapters/faiss_inmemory.py`). At startup it builds the index from `active` catalogue chunks and cached embeddings. Queries are dense-only, with an optional in-memory lexical + RRF approximation. Every hit is hydrated and validated against the catalogue.

## The Problem

The local path needs real retrieval behaviour without AWS: provenance, scope filtering, freshness annotation and citations. It must not claim capabilities FAISS lacks (native hybrid, server-side filters, persistence).

## Goals

- Capabilities: dense = yes; native hybrid, server-side metadata filter and persistence = no. Unit tests assert these.
- Startup rebuild:
  1. read the `vector_indexes` row for (corpus version, model);
  2. scan `active` chunks;
  3. load vectors from the embedding cache;
  4. build a flat inner-product index on normalised float32 vectors;
  5. record the build in `vector_indexes`.

  No `index_entries` rows.
- Filtering by scope, ticker, form and date runs in the application, after the dense search, with over-fetching to protect recall. It is documented as different from S3 server-side filters.
- Hydration through the catalogue, failing closed. Freshness annotation by the freshness module at the corpus `as_of`. `RetrievalResult` carries citation IDs.
- `VECTOR_STORE_BACKEND=faiss` selected by the factory, with no fallback from `s3vectors`.

## Non-Goals

- Persisting the index, S3 parity claims, reranking (M5).

## Open Questions

- Flat index vs IVF/HNSW: flat is exact and fast enough at 60k × 1024. Revisit only if that is measured to be too slow.
- Lexical approximation: in-memory BM25 (new dependency, e.g. `rank-bm25`) vs PostgreSQL `tsvector` vs none in M2?
- Over-fetch factor for post-filtering (e.g. `topK × 5`) and how recall loss is reported.
- One process-wide index, or one per `DataScope`? A single local scope makes this moot now.

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack | Accepted | Proposed |
| 0005 S3 Vectors | Not required. Must not assume S3 behaviour | Proposed |

Depends on designs: rag-vector-store-protocol, rag-catalogue (M2 tables), rag-embedding-cache, freshness-module.

## Project: Binding-decision compliance

_To draft. D2 (scope filtering in the application), D7 (Tier-1 tests in `tests/`, RAG evals in `evals/`), fail closed (hydration, missing cache in offline mode), §7 apply._

## Project: Contracts

_To draft: produces `RetrievalResult` 1.0.0 with backend = `faiss` and capability flags._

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
