- **Author:**
- **Status:** Draft
- **Date:** 2026-12-24
- **Sprint:** sprint-01_2026-12-24
- **Milestone:** M1 (`docs/architecture/09-build-order.md`)

# VectorStore and EmbeddingProvider protocols

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

Provider-neutral protocols for vector storage and embeddings:

- the `VectorStore` protocol;
- an explicit **capability model** covering dense search, native hybrid, metadata filters and persistence;
- the `EmbeddingProvider` protocol;
- `factory.py` selection driven by typed settings (`VECTOR_STORE_BACKEND`).

Location: `src/portfolio_platform/rag/vector_store/{base.py, schemas.py, factory.py}` and `rag/embeddings/` (`02-rag.md`, Package layout).

## The Problem

FAISS (M2) and S3 Vectors (M4) differ a lot. FAISS has no native BM25, no server-side filters and no persistence. Without a capability model, callers would assume features an adapter lacks, or would fall back silently from AWS to FAISS. CLAUDE.md §6 forbids that.

## Goals

- Async `VectorStore` protocol: upsert, query (dense, plus optional text and filter), delete, and describe capabilities.
- A capability model that adapters declare and callers check. Asking for an unsupported capability is an explicit error, never a silent downgrade.
- An `EmbeddingProvider` protocol that exposes model ID, version and dimension, with dimension validated on upsert and query.
- The factory raises an error for unknown or misconfigured backends and never falls back to another one.
- Each operation takes `DataScope` (D2).

## Non-Goals

- Concrete adapters: FAISS comes in M2 and S3 Vectors in M4.
- Choosing the embedding model (ADR-0006).
- Reranking and hybrid fusion logic.

## Open Questions

- Does the S3 hybrid response shape (fused RRF score) fit one `query` signature, or is a separate `hybrid_query` needed? This waits for Spike 4, so keep the protocol extensible.
- How do batch operations report partial failures?
- Is "never mix models or dimensions in one index" enforced at the protocol level (index metadata check) or only in the adapters?

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0005 S3 Vectors | Not required; the design must stay neutral to S3 limits | Proposed |
| 0006 Embedding model | Not required; the dimension stays configurable | Proposed |

## Project: Binding-decision compliance

_To draft. D2, fail-closed (no silent fallback) and §6 vector-store rules apply._

## Project: Contracts

_To draft: uses `Chunk` and `RetrievalResult` from rag-contracts._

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
