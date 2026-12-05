- **Author:**
- **Status:** Draft
- **Date:** 2026-12-24
- **Sprint:** sprint-01_2026-12-24 (M1 tables); sprint-02_2027-01-07 (M2 tables)
- **Milestone:** M1, extended in M2 (`docs/architecture/09-build-order.md`)

# RAG catalogue (PostgreSQL)

<!-- Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

The PostgreSQL catalogue is the permanent record of RAG corpora, documents and chunks. It is the system of record that every vector index is built from and checked against. It does **not** store embeddings (no pgvector, ADR-0007).

The design covers:
- the full RAG schema;
- the ORM and driver choice;
- migrations;
- an async repository layer.

Tables are introduced in two steps: the M1 slice in Sprint 01 and the ingestion and index tables in Sprint 02 (M2). Workflow, checkpoint and audit tables are M6.

## The Problem

The vector index can be thrown away. A model change means re-embedding into a new index, and FAISS is cleared on every restart. S3 Vectors metadata is limited by quotas. Retrieval still needs a permanent, queryable record that it can use to:

- hydrate and validate results ("hydrate/validate from catalogue", `02-rag.md`);
- supply the explicit timestamps the freshness checks read;
- provide stable IDs for citations and audit;
- rebuild any index from scratch, and track whether a persistent index is in sync;
- pin evaluations to a frozen corpus snapshot (`05-evaluation.md`: stable dataset versions).

## Goals

- A schema for corpus snapshots, filings (source pointers), section documents and chunks, including chunk text. Added in M2: vector-index registry, per-index sync state and ingestion runs.
- `DataScope` columns on every content table, with filtering on every query (D2).
- Reversible Alembic migrations in `infra/migrations/`. They apply cleanly on an empty database, and a CI check blocks `CREATE EXTENSION vector`.
- An async repository layer that returns Pydantic contracts and never ORM objects.
- Idempotent writes: re-running ingestion for the same corpus version never duplicates rows.

## Non-Goals

- LangGraph checkpoints, workflow records and audit tables (M6).
- Embeddings or vector columns of any kind. The embedding cache is files on disk (`rag-embedding-cache`, Sprint 02).
- Raw or normalised filing bodies (object store; only keys are stored here).
- Row-level security (deferred auth, M14).
- A company/entity master table (deferred; `companies.json` holds it until a consumer needs relational queries).
- PostgreSQL full-text search as a retrieval path (see Open Questions).

## Open Questions

Resolved in this draft (proposed; confirm in review):

| Question | Proposed answer |
|---|---|
| Migration tool | **Alembic 1.20.1** (already pinned in the `persistence` group). |
| Driver and ORM | **SQLAlchemy 2.1 + psycopg 3 (async)**. See *ORM and driver analysis*. |
| Chunk text in the catalogue? | **Yes**, in `chunks.text`. Hydration is then a single query; about 60k paragraphs at 200 companies is small. The object store keeps raw and normalised bodies. |
| Soft or hard deletes? | **Soft by default** (`status`), so snapshots stay replayable for audit. A documented hard purge exists for retention or legal requests only (`08-compliance-au-in.md`). |
| Document granularity | **One document per filing section** (matches `source.json`, citations and freshness). The filing is the parent row in `source_pointers`. |

Still open:

- PostgreSQL major version: compose pins `postgres:17`. Record the exact version in ADR-0007 Verification.
- Should we use PostgreSQL `tsvector` for the local lexical path instead of an in-memory BM25? It is tempting, but it would be a third retrieval behaviour that differs from S3 BM25. Defer to `rag-local-faiss`.
- ~~DB-level trigger for frozen corpus versions?~~ **Yes** (see *Integrity rules*). A planned admin path writes to the catalogue ([commentary-mcp](../sprint-02_2027-01-07/commentary-mcp.md)), so an application check alone is not enough.

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack (PostgreSQL, no pgvector) | Accepted | Proposed |
| 0005 S3 Vectors | Not required. `vector_indexes.location` is opaque text; no S3 limits are assumed | Proposed |
| 0006 Embedding model | Not required. Model and dimension are data in `vector_indexes`, not schema | Proposed |

## Project: Binding-decision compliance

| Decision | Applies? | How this design complies |
|---|---|---|
| D1 Operator identity | Yes (M2) | `ingestion_runs.operator_id` holds the configured `OPERATOR_ID` as attribution, not authentication. |
| D2 `DataScope` | Yes | `tenant_id`, `portfolio_id` and `access_class` on documents and chunks. Each repository method takes a `DataScope` and filters on it. A composite index supports the filter. |
| D3 Synthetic data only | Yes | The catalogue holds the EDGAR sample corpus only (public issuer disclosures). No transcripts, portfolios or holdings. |
| D4 No agent-to-agent calls | No | No agents. |
| D5 Critic loop | No | — |
| D6 Prompt layout | No | No prompts. |
| D7 Evals vs tests | Yes | Repository tests live in `tests/`. Eval suites pin `corpus_version`. |
| Fail closed (§2.8) | Yes | Hydration drops any hit whose chunk is missing, not `active`, out of scope or from another corpus version. An unknown corpus version raises an error. |
| Security baseline (§7) | Yes | DB bound to `127.0.0.1`. Credentials come from settings and never appear in migrations. No chunk text in logs or spans. |

## Project: Contracts

Defined by `rag-contracts`. This design maps them; it adds none.

| Contract | Table | Notes |
|---|---|---|
| `SourceDocument` | `documents` (+ parent `source_pointers`) | `source_uri` comes from the parent filing. |
| `Chunk` | `chunks` | Filter fields are copied from the parent document (see *Denormalisation*). |
| `DataScope` | Scope columns | Not a table. |
| `RetrievalResult` | Not stored | Assembled from `chunks` at hydration time. |

**Relationship of `schema_version` to migrations:** every row records the `schema_version` of the contract that wrote it. A breaking contract change (new major version) ships with an Alembic migration and a mapping test. A migration that changes no contract does not bump `schema_version`.

**Needed from `rag-contracts`:**
- a `source_type` field (e.g. `issuer_disclosure`, later `policy`) on `SourceDocument` and `Chunk`;
- UTC-aware datetimes only.

## Critical User Journeys (CUJs)

### CUJ 1: Ingest a corpus snapshot
- **Given** an empty catalogue and `companies.json` for `edgar-sample-v0.1`
- **When** ingestion runs twice
- **Then** the catalogue holds exactly one set of filings, documents and chunks for that version, and the second run inserts nothing.

### CUJ 2: Hydrate a retrieval hit
- **Given** a vector hit `(index_id, chunk_id)`
- **When** retrieval hydrates it with the caller's `DataScope`
- **Then** it returns chunk text and provenance only if the chunk is `active`, belongs to the index's corpus version and matches the scope; otherwise the hit is dropped and counted.

### CUJ 3: Rebuild FAISS without re-embedding
- **Given** a frozen corpus version and a filled embedding cache
- **When** the app starts with `VECTOR_STORE_BACKEND=faiss`
- **Then** it reads `active` chunks (`chunk_id`, `embed_hash`, filter fields) from the catalogue, loads the vectors from the cache and builds the index without calling the provider.

### CUJ 4: An amendment supersedes a section
- **Given** a 10-K/A that replaces Item 1A in a new corpus version
- **When** it is ingested
- **Then** the new document is `active`, the old one is `superseded` with `superseded_by` set, and persistent indexes get a delete for the old chunks.

## Technical Plan (Architecture)

### Entity relationships

```mermaid
erDiagram
    corpus_versions ||--o{ source_pointers : "contains"
    corpus_versions ||--o{ vector_indexes : "indexed as (M2)"
    corpus_versions ||--o{ ingestion_runs : "built by (M2)"
    source_pointers ||--o{ documents : "sectioned into"
    documents ||--o{ chunks : "split into"
    documents |o--o| documents : "superseded_by"
    vector_indexes ||--o{ index_entries : "tracks (M2, persistent only)"
    chunks ||--o{ index_entries : "synced as (M2)"

    corpus_versions {
        text corpus_version PK
        text status "building|frozen|retired"
        timestamptz as_of
    }
    source_pointers {
        text corpus_version PK
        text source_pointer_id PK "edgar:{accession}"
        text accession_number
        text form
    }
    documents {
        text corpus_version PK
        text document_id PK "edgar:{accession}:{section}"
        text source_pointer_id FK
        text status "active|superseded|retired"
    }
    chunks {
        text corpus_version PK
        text chunk_id PK
        text document_id FK
        text text
        char64 embed_hash
    }
    vector_indexes {
        text index_id PK
        text corpus_version FK
        text embedding_model
        int embedding_dimension
    }
    index_entries {
        text index_id PK
        text chunk_id PK
        text status "pending|indexed|failed|deleted"
    }
    ingestion_runs {
        uuid run_id PK
        text corpus_version FK
        text operator_id
    }
```

**Snapshot scoping:** content rows belong to exactly one `corpus_version`. A refresh copies unchanged rows into the new version, so a snapshot is self-contained and frozen. Duplicate rows don't cost re-embedding, because the embedding cache is keyed on `embed_hash`, not on the chunk ID.

**Index scoping:** a vector index is built for exactly one corpus version and one embedding model. `02-rag.md` requires that a model change goes to a new index. A vector record's key is the `chunk_id`, which is unique within its index.

### Tables

Conventions:
- `timestamptz` for every timestamp (UTC);
- `text` + `CHECK` constraints instead of PostgreSQL `ENUM` types, so migrations stay simple;
- SHA-256 hashes stored as 64-char lowercase hex with a `CHECK`;
- no floating-point columns;
- natural text IDs for anything a contract, citation or vector record references;
- `created_at` default `now()` on every table.

#### `corpus_versions` (M1)

| Column | Type | Notes |
|---|---|---|
| `corpus_version` | text PK | e.g. `edgar-sample-v0.1` |
| `source_id` | text not null | `source.json` `source_id` |
| `status` | text not null | `building` → `frozen` → `retired` |
| `as_of` | timestamptz not null | Fixed evaluation clock for freshness |
| `feed_sha256` | char(64) not null | Hash of `companies.json` |
| `source_spec_sha256` | char(64) not null | Hash of `source.json` |
| `chunker_version` | text not null | Part of the chunk ID |
| `frozen_at` | timestamptz null | Set when status becomes `frozen` |

#### `source_pointers` (M1): one row per filing

| Column | Type | Notes |
|---|---|---|
| `corpus_version` | text FK | PK part |
| `source_pointer_id` | text | PK part; `edgar:{accession_number}` |
| `source_id` | text not null | |
| `entity_id` | text not null | `cik:{cik10}` |
| `form` | text not null | `10-K`, `10-Q`, `8-K`, `10-K/A`… |
| `accession_number` | text not null | |
| `source_uri` | text not null | Primary document URL |
| `filing_index_uri` | text not null | |
| `filing_date` | date not null | |
| `report_date` | date null | |
| `accepted_at` | timestamptz not null | EDGAR acceptance time |
| `raw_object_key` | text not null | Object store key for the original |
| `raw_sha256` | char(64) not null | |
| `fetched_at` | timestamptz not null | |

Unique: (`corpus_version`, `accession_number`).

#### `documents` (M1): one row per filing section, maps to `SourceDocument`

| Column | Type | Notes |
|---|---|---|
| `corpus_version` | text | PK part; FK |
| `document_id` | text | PK part; `edgar:{accession}:{section_key}` |
| `source_pointer_id` | text not null | FK (`corpus_version`, `source_pointer_id`) |
| `source_type` | text not null | `issuer_disclosure` |
| `section_key` | text not null | `item_1a`, `item_7`, `ex_99_1`… |
| `title` | text not null | Section heading |
| `entity_id` | text not null | |
| `ticker` | text null | Primary ticker |
| `author` | text not null | Issuer legal name, never a person |
| `published_at` | timestamptz not null | = `accepted_at` |
| `updated_at` | timestamptz null | Superseding amendment time |
| `effective_at` | timestamptz not null | Report date, else filing date |
| `ingested_at` | timestamptz not null | |
| `freshness_class` | text not null | From the freshness module, never an LLM |
| `expires_at` | timestamptz null | |
| `content_hash` | char(64) not null | Normalised section text |
| `normalised_object_key` | text not null | |
| `jurisdiction` | text not null | `US` |
| `tenant_id` / `portfolio_id` / `access_class` | text not null | D2 |
| `status` | text not null | `active`, `superseded`, `retired` |
| `superseded_by` | text null | `document_id` in the same corpus version |
| `schema_version` | text not null | Contract version that wrote the row |

#### `chunks` (M1): one row per paragraph chunk, maps to `Chunk`

| Column | Type | Notes |
|---|---|---|
| `corpus_version` | text | PK part |
| `chunk_id` | text | PK part; `{document_id}:{chunker_version}:{ordinal:04d}` |
| `document_id` | text not null | FK (`corpus_version`, `document_id`) |
| `ordinal` | integer not null | ≥ 0; unique per document |
| `text` | text not null | Raw paragraph text for citations (no header) |
| `char_start` / `char_end` | integer not null | Offsets into the normalised section |
| `token_count` | integer null | Null until the tokenizer is fixed by ADR-0006 |
| `content_hash` | char(64) not null | Of `text` |
| `embed_hash` | char(64) not null | Of header + text + header template version; embedding-cache key |
| Copied filter fields | | `source_type`, `entity_id`, `ticker`, `form`, `section_key`, `published_at`, `effective_at`, `expires_at`, `freshness_class`, `jurisdiction`, scope columns |
| `status` | text not null | `active`, `superseded`, `retired` |
| `schema_version` | text not null | |

**Denormalisation:** chunks carry copies of their document's filter fields. Building a vector record or applying a retrieval filter then needs no join, and the FAISS rebuild is a single scan. A repository test asserts that copies match the parent.

#### `vector_indexes` (M2)

| Column | Type | Notes |
|---|---|---|
| `index_id` | text PK | e.g. `faiss-local:edgar-sample-v0.1:voyage-finance-2` |
| `corpus_version` | text FK not null | |
| `backend` | text not null | `faiss`, `s3vectors` |
| `persistent` | boolean not null | false for FAISS |
| `location` | text null | Bucket/index name; null for FAISS |
| `embedding_model` | text not null | |
| `embedding_dimension` | integer not null | Validated against the provider |
| `input_type` | text not null | e.g. `document` |
| `header_template_version` | text not null | |
| `status` | text not null | `building`, `ready`, `retired` |
| `built_at` | timestamptz null | |
| `chunk_count` | integer null | |

#### `index_entries` (M2): sync state for **persistent** indexes only

| Column | Type | Notes |
|---|---|---|
| `index_id` | text FK | PK part |
| `chunk_id` | text | PK part |
| `corpus_version` | text not null | FK with `chunk_id` to `chunks` |
| `status` | text not null | `pending`, `indexed`, `failed`, `deleted` |
| `attempts` | integer not null | |
| `error_code` | text null | Code only, never text from the chunk |
| `indexed_at` | timestamptz null | |

FAISS gets no `index_entries` rows. It is rebuilt from `active` chunks on every start, so per-row state would be churn. The row in `vector_indexes` records the build. For S3 Vectors, these rows drive retries and the catalogue ↔ index reconcile job.

#### `ingestion_runs` (M2)

| Column | Type | Notes |
|---|---|---|
| `run_id` | uuid PK | Also the trace correlation ID |
| `corpus_version` | text FK not null | |
| `operator_id` | text not null | D1 |
| `status` | text not null | `running`, `succeeded`, `partial`, `failed` |
| `started_at` / `finished_at` | timestamptz | |
| `stage_counts` | jsonb not null | Fetched, sectioned, chunked, catalogued, embedded, indexed, failed |
| `errors` | jsonb not null | At most 100 entries `{ref, stage, code}`; no document text |

### Indexes

- `chunks (corpus_version, status) WHERE status = 'active'`: FAISS rebuild scan.
- `chunks (corpus_version, ticker)`, `chunks (corpus_version, entity_id, published_at DESC)`: filters and freshness queries.
- `chunks (tenant_id, portfolio_id, access_class)` and the same on `documents`: D2.
- `chunks (embed_hash)`: embedding-cache lookups.
- `index_entries (index_id, status)`: retry and reconcile.

### Integrity rules (enforced in the database)

Every write path must obey these rules, including ingestion, the admin tooling and any future MCP. So they live in PostgreSQL, not only in application code:

1. **Frozen snapshots are read-only.** A trigger on `source_pointers`, `documents` and `chunks` rejects `INSERT`/`UPDATE`/`DELETE` when the row's corpus version is not `building`. There is one exception: status changes to `superseded`/`retired`, made by `rag_admin` through the `retire_*`/`supersede_*` functions.
2. **Content is immutable.** A trigger rejects any `UPDATE` of `chunks.text`, `chunks.content_hash`, `chunks.embed_hash`, `documents.content_hash` or any ID column. A changed text is a new row (new chunk ID or new corpus version), never an edit.
3. **Status only moves forward:**
   - `corpus_versions`: `building → frozen → retired`;
   - `documents`/`chunks`: `active → superseded | retired`.

   This is enforced by a trigger. Nothing goes back to `active`.
4. **No `DELETE` for application roles.** Hard purge (retention or legal request) is an owner-run, scripted procedure that writes an audit record. No application role and no MCP tool can run it.
5. **Scope columns are `NOT NULL`** and have `CHECK` constraints on their format. Their vocabulary comes from `rag-contracts`.

### Database roles and grants (one identity per trust boundary)

| Role | Used by | Grants |
|---|---|---|
| `catalogue_owner` | Alembic migrations, purge procedure | Owns schema; not used at runtime |
| `rag_ingest` | Ingestion pipeline (M2), index sync | `INSERT` on content, index and run tables. `UPDATE` only on `index_entries`, `vector_indexes`, `ingestion_runs` and `corpus_versions.status` (`building → frozen`). No `DELETE` |
| `rag_read` | Retrieval service, FAISS rebuild, read-only commentary MCP (M8), eval harness | `SELECT` on the `v_*` read views only, not the base tables |
| `rag_admin` | Commentary admin tooling (CLI now, optional admin MCP later) | `EXECUTE` on `supersede_document`, `retire_document`, `retire_corpus_version`. `SELECT` on views. No direct table writes |

Each role has its own credentials from settings, and each process connects as exactly one role. The read-only MCP server physically cannot write: it holds `rag_read` credentials.

### Read views (the stable read contract)

Readers query views, not tables, so the base tables can change behind a stable interface.

- `v_active_chunks`: `active` chunks joined to their document and filing provenance (`source_uri`, `accession_number`, `form`, `published_at`, `effective_at`, freshness fields, scope). Used for hydration, the FAISS rebuild and MCP reads.
- `v_documents`: documents with filing provenance and chunk counts, all statuses (for listing and audit).
- `v_corpus_versions`: versions with counts and status.

### Size estimate

At 200 companies:
- about 60k chunks of about 2.5 KB text each, roughly 150 MB plus indexes;
- documents about 2k rows; filings about 600.

All comfortably small.

### Write and read paths

- **Write (ingestion):** in one transaction per filing:
  1. upsert `source_pointers`;
  2. upsert `documents`;
  3. upsert `chunks` with `INSERT … ON CONFLICT DO NOTHING`, keyed on the natural PK.

  Then, outside the transaction, embed and index. For persistent backends, `index_entries` moves from `pending` to `indexed`. Freezing a corpus version is a separate, explicit step.
- **Read (hydration):** one `SELECT … WHERE corpus_version = :v AND chunk_id = ANY(:ids) AND status = 'active' AND <scope>`. Hits not returned are dropped and counted (fail closed).

### ORM and driver analysis

Criteria:
- mypy `--strict` support;
- async support;
- driver shared with `langgraph-checkpoint-postgres` (M10), which uses psycopg 3;
- migration story;
- bulk-insert performance;
- separation from the Pydantic contracts (contracts are versioned API shapes, not tables);
- no unpinned or new dependency.

| Option | Typing / async | Fit | Verdict |
|---|---|---|---|
| **SQLAlchemy 2.1 ORM (typed `Mapped[]`) + psycopg 3 async + Alembic** | Native PEP 484 typing, no plugin; mature `AsyncSession` | Already pinned. Same driver as the LangGraph checkpointer. Alembic autogenerate from models. PostgreSQL `insert().on_conflict_do_nothing()`. | **Recommended** |
| SQLAlchemy 2.1 Core only (no ORM classes) | Typed, async | Explicit SQL and no identity map, but schema and relationships are written by hand, and autogenerate is weaker | Viable fallback |
| SQLModel | Weaker under mypy strict; trails SQLAlchemy releases | Merges contracts and tables, which conflicts with versioned contracts. New dependency. | Rejected |
| Raw psycopg 3 + hand SQL | Untyped rows | Fastest (`COPY`), but hand mapping everywhere, and migrations need another tool | Rejected (keep `COPY` as a measured optimisation) |
| asyncpg driver | Fast; async only | A second driver next to psycopg 3 for the checkpointer. Not pinned. | Rejected |
| Tortoise ORM / Piccolo / Django ORM | Async-native or framework-bound | New dependency, smaller ecosystem, own migrations | Rejected (§6: no measured need) |

**Recommended usage rules:**
- Typed declarative models in `persistence/models/` are the source of truth for Alembic. Repositories in `persistence/repositories/` use explicit `select()`/`insert()` statements.
- Relationships use `lazy="raise"`. Async sessions cannot lazy-load safely, and this makes N+1 queries fail loudly.
- Repositories map rows to and from Pydantic contracts at the boundary. ORM objects never leave the repository.
- One `AsyncEngine` per process (URL `postgresql+psycopg://`), built from settings. The pool size comes from settings.
- Bulk chunk inserts are batched (for example 500 rows) with `ON CONFLICT DO NOTHING`. Switch to psycopg `COPY` only if a benchmark shows ingestion is DB-bound.
- Alembic migrations are hand-reviewed after autogenerate. One migration covers the M1 tables and one the M2 tables, and each has a tested `downgrade`.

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

### Alternative D: Shared content rows across corpus versions (membership table)
- **Pros:** No duplicated rows for unchanged sections between snapshots.
- **Cons:** Every query joins through membership. Freezing and replaying a snapshot is harder to reason about. Supersede logic becomes cross-version.
- **Reason for Rejection:** Proposed by author: the corpus is small, and the embedding cache already removes the real cost of duplication.

### Alternative E: Index sync status as a column on `chunks`
- **Pros:** One table fewer.
- **Cons:** Cannot express one chunk in several indexes (Spike 5 compares two models; hosted dev has FAISS and S3).
- **Reason for Rejection:** Proposed by author.

## Non-Functional Requirements

- Hydration of 50 hits: one query, p95 under 20 ms locally.
- FAISS rebuild scan of 60k active chunks: under 2 s locally (excluding vector load).
- Ingestion is idempotent and restartable at filing granularity.
- No chunk text, officer names or SEC contact in logs, spans or error payloads.

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `src/portfolio_platform/persistence/engine.py` (Create)
- **Type / Scope:** Async engine and session factory from settings.

#### 2. `src/portfolio_platform/persistence/models/rag.py` (Create)
- **Type / Scope:** Typed declarative models for the tables above (M1 set in Sprint 01; M2 set in Sprint 02).

#### 3. `src/portfolio_platform/persistence/repositories/rag_catalogue.py` (Create)
- **Type / Scope:** `CorpusRepository`, `DocumentRepository`, `ChunkRepository` (Sprint 01); `VectorIndexRepository`, `IngestionRunRepository` (Sprint 02). All methods take `DataScope` where content is read.

#### 4. `infra/migrations/` (Create)
- **Type / Scope:** `alembic.ini`, `env.py` (async), `versions/0001_rag_catalogue_m1.py`, `versions/0002_rag_catalogue_m2.py`.

#### 5. `src/portfolio_platform/settings.py` (Modify)
- **Type / Scope:** `DATABASE_URL` (or the parts of it) and pool size; no default password.

#### 6. `tests/unit/persistence/`, `tests/integration/persistence/` (Create)
- **Type / Scope:** Mapping and copy-consistency tests (unit); migrations, idempotency, scope filtering and hydration fail-closed tests (integration, against compose PostgreSQL).

### Verification Plan
- **Build:** `uv sync --group persistence`; `alembic upgrade head` then `downgrade base` on an empty DB.
- **Unit Tests:** Row ↔ contract mapping; ID formats; status transitions; Hypothesis over ID and hash validators.
- **Static Analysis & Linting:** ruff, mypy strict; CI grep blocks `vector` extension in migrations.
- **Test Coverage Requirement:** Repository and mapping code at least 90% branch.
- **E2E/Integration:**
  - Idempotent double ingest (CUJ 1).
  - Hydration drops out-of-scope, superseded and foreign-version chunks (CUJ 2).
  - The triggers reject writes to frozen versions, content edits and backward status moves.
  - Each role is denied everything outside its grants (`rag_read` cannot `INSERT`; `rag_ingest` cannot `DELETE`).

## Appendix: reference DDL

Reference only. It shows the intended PostgreSQL 17 schema. After approval, Alembic migrations (`0001` M1, `0002` M2) are the source of truth, generated from the SQLAlchemy models and reviewed against this appendix. Grants, triggers and views go into the migrations by hand.

```sql
-- ---------------------------------------------------------------- M1 (0001)
CREATE TABLE corpus_versions (
    corpus_version      text PRIMARY KEY CHECK (corpus_version ~ '^[a-z0-9][a-z0-9.-]{2,63}$'),
    source_id           text        NOT NULL,
    status              text        NOT NULL DEFAULT 'building'
                        CHECK (status IN ('building', 'frozen', 'retired')),
    as_of               timestamptz NOT NULL,
    feed_sha256         char(64)    NOT NULL CHECK (feed_sha256 ~ '^[0-9a-f]{64}$'),
    source_spec_sha256  char(64)    NOT NULL CHECK (source_spec_sha256 ~ '^[0-9a-f]{64}$'),
    chunker_version     text        NOT NULL,
    frozen_at           timestamptz,
    created_at          timestamptz NOT NULL DEFAULT now(),
    CHECK ((status = 'building') = (frozen_at IS NULL) OR status = 'retired')
);

CREATE TABLE source_pointers (
    corpus_version      text        NOT NULL REFERENCES corpus_versions,
    source_pointer_id   text        NOT NULL,
    source_id           text        NOT NULL,
    entity_id           text        NOT NULL CHECK (entity_id ~ '^cik:[0-9]{10}$'),
    form                text        NOT NULL,
    accession_number    text        NOT NULL CHECK (accession_number ~ '^[0-9]{10}-[0-9]{2}-[0-9]{6}$'),
    source_uri          text        NOT NULL CHECK (source_uri LIKE 'https://%'),
    filing_index_uri    text        NOT NULL CHECK (filing_index_uri LIKE 'https://%'),
    filing_date         date        NOT NULL,
    report_date         date,
    accepted_at         timestamptz NOT NULL,
    raw_object_key      text        NOT NULL,
    raw_sha256          char(64)    NOT NULL CHECK (raw_sha256 ~ '^[0-9a-f]{64}$'),
    fetched_at          timestamptz NOT NULL,
    created_at          timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (corpus_version, source_pointer_id),
    UNIQUE (corpus_version, accession_number)
);

CREATE TABLE documents (
    corpus_version        text        NOT NULL,
    document_id           text        NOT NULL,
    source_pointer_id     text        NOT NULL,
    source_type           text        NOT NULL,
    section_key           text        NOT NULL,
    title                 text        NOT NULL,
    entity_id             text        NOT NULL,
    ticker                text,
    author                text        NOT NULL,
    published_at          timestamptz NOT NULL,
    updated_at            timestamptz,
    effective_at          timestamptz NOT NULL,
    ingested_at           timestamptz NOT NULL,
    freshness_class       text        NOT NULL,
    expires_at            timestamptz,
    content_hash          char(64)    NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    normalised_object_key text        NOT NULL,
    jurisdiction          text        NOT NULL,
    tenant_id             text        NOT NULL,
    portfolio_id          text        NOT NULL,
    access_class          text        NOT NULL,
    status                text        NOT NULL DEFAULT 'active'
                          CHECK (status IN ('active', 'superseded', 'retired')),
    superseded_by         text,
    schema_version        text        NOT NULL,
    created_at            timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (corpus_version, document_id),
    FOREIGN KEY (corpus_version, source_pointer_id) REFERENCES source_pointers,
    FOREIGN KEY (corpus_version, superseded_by) REFERENCES documents (corpus_version, document_id),
    CHECK ((status = 'superseded') = (superseded_by IS NOT NULL))
);

CREATE TABLE chunks (
    corpus_version   text        NOT NULL,
    chunk_id         text        NOT NULL,
    document_id      text        NOT NULL,
    ordinal          integer     NOT NULL CHECK (ordinal >= 0),
    text             text        NOT NULL CHECK (length(text) > 0),
    char_start       integer     NOT NULL CHECK (char_start >= 0),
    char_end         integer     NOT NULL,
    token_count      integer     CHECK (token_count > 0),
    content_hash     char(64)    NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
    embed_hash       char(64)    NOT NULL CHECK (embed_hash ~ '^[0-9a-f]{64}$'),
    -- copied from the parent document (filter fields; consistency tested)
    source_type      text        NOT NULL,
    entity_id        text        NOT NULL,
    ticker           text,
    form             text        NOT NULL,
    section_key      text        NOT NULL,
    published_at     timestamptz NOT NULL,
    effective_at     timestamptz NOT NULL,
    expires_at       timestamptz,
    freshness_class  text        NOT NULL,
    jurisdiction     text        NOT NULL,
    tenant_id        text        NOT NULL,
    portfolio_id     text        NOT NULL,
    access_class     text        NOT NULL,
    status           text        NOT NULL DEFAULT 'active'
                     CHECK (status IN ('active', 'superseded', 'retired')),
    schema_version   text        NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (corpus_version, chunk_id),
    FOREIGN KEY (corpus_version, document_id) REFERENCES documents,
    UNIQUE (corpus_version, document_id, ordinal),
    CHECK (char_end > char_start)
);

CREATE INDEX chunks_active_scan   ON chunks (corpus_version) WHERE status = 'active';
CREATE INDEX chunks_ticker        ON chunks (corpus_version, ticker);
CREATE INDEX chunks_entity_time   ON chunks (corpus_version, entity_id, published_at DESC);
CREATE INDEX chunks_scope         ON chunks (tenant_id, portfolio_id, access_class);
CREATE INDEX chunks_embed_hash    ON chunks (embed_hash);
CREATE INDEX documents_scope      ON documents (tenant_id, portfolio_id, access_class);
CREATE INDEX documents_entity     ON documents (corpus_version, entity_id, published_at DESC);

-- ---------------------------------------------------------------- M2 (0002)
CREATE TABLE vector_indexes (
    index_id                 text PRIMARY KEY,
    corpus_version           text        NOT NULL REFERENCES corpus_versions,
    backend                  text        NOT NULL CHECK (backend IN ('faiss', 's3vectors')),
    persistent               boolean     NOT NULL,
    location                 text,
    embedding_model          text        NOT NULL,
    embedding_dimension      integer     NOT NULL CHECK (embedding_dimension > 0),
    input_type               text        NOT NULL,
    header_template_version  text        NOT NULL,
    status                   text        NOT NULL DEFAULT 'building'
                             CHECK (status IN ('building', 'ready', 'retired')),
    built_at                 timestamptz,
    chunk_count              integer     CHECK (chunk_count >= 0),
    created_at               timestamptz NOT NULL DEFAULT now(),
    CHECK (persistent = (backend = 's3vectors')),
    CHECK ((backend = 'faiss') = (location IS NULL))
);

CREATE TABLE index_entries (
    index_id        text        NOT NULL REFERENCES vector_indexes,
    corpus_version  text        NOT NULL,
    chunk_id        text        NOT NULL,
    status          text        NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'indexed', 'failed', 'deleted')),
    attempts        integer     NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    error_code      text,
    indexed_at      timestamptz,
    created_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (index_id, chunk_id),
    FOREIGN KEY (corpus_version, chunk_id) REFERENCES chunks
);
CREATE INDEX index_entries_status ON index_entries (index_id, status);

CREATE TABLE ingestion_runs (
    run_id          uuid PRIMARY KEY,
    corpus_version  text        NOT NULL REFERENCES corpus_versions,
    operator_id     text        NOT NULL,
    status          text        NOT NULL DEFAULT 'running'
                    CHECK (status IN ('running', 'succeeded', 'partial', 'failed')),
    started_at      timestamptz NOT NULL DEFAULT now(),
    finished_at     timestamptz,
    stage_counts    jsonb       NOT NULL DEFAULT '{}'::jsonb,
    errors          jsonb       NOT NULL DEFAULT '[]'::jsonb
                    CHECK (jsonb_typeof(errors) = 'array' AND jsonb_array_length(errors) <= 100)
);

-- ---------------------------------------------------------------- read views
CREATE VIEW v_active_chunks AS
SELECT c.corpus_version, c.chunk_id, c.document_id, c.ordinal, c.text,
       c.content_hash, c.embed_hash, c.source_type, c.entity_id, c.ticker, c.form,
       c.section_key, c.published_at, c.effective_at, c.expires_at, c.freshness_class,
       c.jurisdiction, c.tenant_id, c.portfolio_id, c.access_class,
       d.title, d.author, sp.accession_number, sp.source_uri, sp.filing_date, sp.report_date
FROM chunks c
JOIN documents d        ON d.corpus_version = c.corpus_version AND d.document_id = c.document_id
JOIN source_pointers sp ON sp.corpus_version = d.corpus_version
                       AND sp.source_pointer_id = d.source_pointer_id
WHERE c.status = 'active' AND d.status = 'active';

-- v_documents, v_corpus_versions: analogous; defined in the migration.

-- ---------------------------------------------------------------- roles (sketch)
-- CREATE ROLE rag_ingest; CREATE ROLE rag_read; CREATE ROLE rag_admin;  (NOLOGIN groups;
-- per-environment LOGIN users are members, credentials from settings, never in migrations)
-- REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
-- GRANT SELECT ON v_active_chunks, v_documents, v_corpus_versions TO rag_read, rag_admin;
-- GRANT INSERT ON corpus_versions, source_pointers, documents, chunks,
--                 vector_indexes, index_entries, ingestion_runs TO rag_ingest;
-- GRANT UPDATE (status, attempts, error_code, indexed_at) ON index_entries TO rag_ingest;
-- GRANT UPDATE (status, built_at, chunk_count) ON vector_indexes TO rag_ingest;
-- GRANT UPDATE (status, finished_at, stage_counts, errors) ON ingestion_runs TO rag_ingest;
-- GRANT UPDATE (status, frozen_at) ON corpus_versions TO rag_ingest;
-- GRANT EXECUTE ON FUNCTION supersede_document, retire_document, retire_corpus_version
--       TO rag_admin;   -- SECURITY DEFINER functions owned by catalogue_owner
-- Triggers: frozen-version guard, content immutability, forward-only status (see Integrity rules).
```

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
