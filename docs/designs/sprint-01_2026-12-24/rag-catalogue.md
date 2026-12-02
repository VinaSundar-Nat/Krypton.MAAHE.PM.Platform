- **Author:**
- **Status:** Draft
- **Date:** 2026-12-24
- **Sprint:** sprint-01_2026-12-24
- **Milestone:** M1 (`docs/architecture/09-build-order.md`)

# RAG catalogue (PostgreSQL, minimal slice)

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

A minimal PostgreSQL catalogue that serves as the permanent record of RAG documents and chunks: three tables (documents, chunks, source pointers), migrations, and an async repository layer. It does **not** store embeddings (no pgvector, ADR-0007). It covers the M1 slice only; the full persistence work comes in M6.

## The Problem

The vector index can be thrown away. A model change means re-embedding into a new index, and FAISS is cleared on every restart. S3 Vectors metadata is limited by quotas. Retrieval still needs a permanent, queryable record that it can use to:

- hydrate and validate results ("hydrate/validate from catalogue", `02-rag.md`);
- supply the explicit timestamps the freshness checks read;
- provide stable IDs for citations and audit;
- rebuild any index from scratch.

## Goals

- `documents` table: source ID, source URI, author, published, updated and ingested timestamps, content hash, jurisdiction, access class, corpus version, `DataScope` columns.
- `chunks` table: immutable chunk ID, document ID, ticker or entity ID, ordinal, content hash, the freshness fields `effective_at` and `expires_at`/freshness class, corpus version.
- `source_pointers` table: location of the original in S3 or the approved source system.
- Migrations under `infra/migrations/`. They are reversible, apply cleanly on an empty database, and a CI check blocks the `vector` extension.
- An async repository with `DataScope` filtering on every query (D2).

## Non-Goals

- LangGraph checkpoints, workflow records and audit tables (M6).
- Embeddings or vector columns of any kind.
- Ingestion pipelines (M2).
- Row-level security (deferred auth, M14).

## Open Questions

- Migration tool: Alembic, or something else? It needs a version pin and is recorded in ADR-0007 Verification.
- Which DB driver and ORM: SQLAlchemy 2.0 async with `asyncpg`, or `psycopg` 3? Align with the LangGraph PostgreSQL checkpointer.
- Is chunk text stored in the catalogue, only in the object store, or both? This affects hydration and the data-handling rules in D3.
- Are deletes soft or hard? This affects retention and deletion obligations (`08-compliance-au-in.md`).

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack (PostgreSQL, no pgvector) | Accepted | Proposed |

## Project: Binding-decision compliance

_To draft. D2 (scope columns and filters), D3 (synthetic corpus only), §6 (no pgvector), §7 (bind to 127.0.0.1, no secrets in migrations) apply._

## Project: Contracts

_To draft: maps `SourceDocument` and `Chunk` from rag-contracts to tables. Describe how contract `schema_version` relates to the migration version._

## Critical User Journeys (CUJs)

## Technical Plan (Architecture)

## Alternatives Considered

### Alternative A: File manifest (JSON or Parquet) for M1–M2, PostgreSQL from M3 or M6
- **Pros:** No database is needed for the local RAG path, so local RAG works sooner.
- **Cons:** No constraints, transactions or migrations early on. The data has to be moved to PostgreSQL later, and hydration code has to be written twice.
- **Reason for Rejection:** Rejected by author: PostgreSQL is already required (ADR-0007), and keeping it in M1 was decided on 2026-12-02.

### Alternative B: Store everything in vector-store metadata
- **Pros:** Only one store.
- **Cons:** S3 Vectors metadata quotas. Lost on every re-index. FAISS doesn't persist. No relational queries.
- **Reason for Rejection:** Rejected by author: conflicts with `02-rag.md` Storage separation.

### Alternative C: DynamoDB or another store
- **Pros:** Managed and serverless on AWS.
- **Cons:** New infrastructure that needs its own ADR, and PostgreSQL is still needed for checkpoints.
- **Reason for Rejection:** Rejected by author: no measured need (CLAUDE.md §6).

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
