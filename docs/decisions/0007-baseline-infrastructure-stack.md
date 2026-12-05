# 0007 — Baseline infrastructure stack: PostgreSQL (no pgvector), FAISS local-only, OpenTelemetry

- Status: Proposed
- Date: 2026-12-02
- Owners:

## Context
The architecture docs already assume a baseline stack, but no ADR records why. `CLAUDE.md` §6 requires an ADR for every infrastructure dependency. This ADR records three choices that are made now and are costly to reverse later. The AWS vector store is covered separately (ADR-0005). Redis and Phoenix are deferred to the milestones that need them (ADR-0008, ADR-0009).

## Decision
1. **PostgreSQL is the relational system of record, and it does not store embeddings.**
   - It holds the document/chunk catalogue, source pointers and provenance, LangGraph checkpoints, workflow and application records, and audit references (`02-rag.md`, `09-build-order.md` M1 and M6).
   - **pgvector is not used.** Embeddings live only in the vector store chosen in ADR-0005, behind the `VectorStore` protocol.
2. **FAISS (`faiss-cpu`) is used only for local development and tests.**
   - It runs in memory and is rebuilt from the approved sample corpus at startup.
   - It is never persistent and never used in production.
   - Integration tests never fall back silently from AWS to FAISS.
   - FAISS results never certify S3 hybrid retrieval.
3. **OpenTelemetry is the instrumentation standard** for traces, metrics and structured logs.
   - Instrumentation sits behind thin adapters in `observability/`.
   - Business logic has no dependency on any telemetry backend.
   - The backend is chosen separately (ADR-0009).

## Alternatives considered
- **PostgreSQL + pgvector as the only store.** This would mean one database and transactional joins between catalogue and vectors. It was rejected for these reasons, which the owners should confirm:
  - It would create a second production vector store next to S3 Vectors, with its own capabilities to keep in step.
  - Index tuning and scaling would land on the system-of-record database.
  - It has no native hybrid BM25 + RRF that matches the AWS path.
- **Another relational or document database.** No requirement justifies leaving PostgreSQL, which LangGraph's checkpointer already supports.
- **A persistent local vector store (Chroma, Qdrant, LanceDB, persisted FAISS).** Each adds a stateful dependency for dev only. An in-memory index rebuilt from fixtures keeps tests deterministic and keeps local data from drifting away from the corpus.
- **Vendor-specific tracing SDKs.** They lock telemetry to one backend. OTel keeps the backend replaceable.

## Consequences (including tests, evals, telemetry and compliance impact)
- Two data stores to keep in step: catalogue IDs in PostgreSQL must match vector record IDs. Hydration validates this (`02-rag.md` S3 flow), and contract tests cover it.
- Migrations live in `infra/migrations/`. A check should block any migration that enables the `vector` extension.
- The `VectorStore` capability model must state plainly what the FAISS adapter lacks: native hybrid, server-side filters and persistence. Unit tests assert those capabilities as unsupported.
- Telemetry privacy rules (`06-observability.md`) apply at the OTel adapter layer, whatever backend is used.
- No compliance change: PostgreSQL location and backups follow the residency rules in `08-compliance-au-in.md`.

## Verification (evidence, versions pinned)
_Pin PostgreSQL major version, `psycopg`/SQLAlchemy, the LangGraph PostgreSQL checkpointer, `faiss-cpu` and the OpenTelemetry SDK in `pyproject.toml`, and record the versions here at M0._

### Migration tool: Alembic 1.20.1 (Liquibase rejected)

Pinned in the `persistence` group: `alembic==1.20.1`, `sqlalchemy[asyncio]==2.1.9`, `psycopg[binary]==3.3.9`. The design that first uses it is `docs/designs/sprint-01_2026-12-24/rag-catalogue.md`.

| Factor | Alembic 1.20.1 | Liquibase Community 5.x |
|---|---|---|
| Runtime | Python; installed with uv like the rest of the stack | Needs a JVM in CI, compose and images: a new infrastructure dependency (§6) |
| Schema source of truth | Autogenerates from the typed SQLAlchemy 2.1 models | Cannot read SQLAlchemy models; needs a second, hand-kept changelog |
| License | MIT | FSL-1.1-ALv2 since 5.0 (Sept 2025): not OSI open source; each release becomes Apache 2.0 after two years |
| Grants, triggers, views | `op.execute()` | `sql` changesets |
| Rollback | Hand-written `downgrade()`, tested | Generated for simple changes; raw SQL needs explicit rollback |
| Tamper detection of applied migrations | None built in | Per-changeset checksums |
| Concurrent-run lock | None built in | `DATABASECHANGELOGLOCK` table |
| Drift detection | `alembic check` (models vs DB) | `diff`; governance and drift reports are in the commercial Secure edition |
| Multi-database support | Weaker; not needed (PostgreSQL only) | Strong; not needed |

**Decision:** Alembic. Both tools meet the requirements: reversible migrations, apply on an empty DB, hand-written grants and views, and blocking `CREATE EXTENSION vector`. Liquibase's advantages are support for many databases and enterprise governance, neither of which is a measured need. Its costs are a JVM, two schema definitions and an FSL license review.

**Required controls**, which close the gaps Liquibase would otherwise fill:
1. `env.py` takes `pg_advisory_xact_lock` before running migrations (replaces the lock table).
2. CI fails if a migration file already on `main` is modified; only added files are allowed (replaces checksums).
3. CI runs `alembic check` against compose PostgreSQL (drift).
4. CI runs `upgrade head` → `downgrade base` → `upgrade head` on an empty DB.
5. CI fails unless `alembic heads` returns exactly one head (single history line).
6. Tables owned by the LangGraph PostgreSQL checkpointer (created by its `.setup()`, M10) live in a separate schema and are excluded from autogenerate.

**To verify before Acceptance:** the official changelog entries for Alembic 1.20.0/1.20.1. A secondary source says 1.20.0 dropped SQLAlchemy 1.4 support, which does not affect the 2.1.9 pin.
