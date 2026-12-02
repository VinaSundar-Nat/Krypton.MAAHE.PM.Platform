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
