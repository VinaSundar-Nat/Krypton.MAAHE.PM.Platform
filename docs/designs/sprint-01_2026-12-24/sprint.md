# Sprint 01 — 2026-12-24 → 2027-01-06

- **Milestone(s):** M1 RAG prerequisites (minimal slices). The M0 items listed below run alongside it.
- **Status:** Planned

## Sprint goal

Get the four M1 feature designs Approved through EGM review and PR, and implement the parts that don't depend on any spike: contracts, protocols, catalogue and freshness.

## Prerequisites (from M0, delivered early in the sprint)

- **Code scaffold:**
  - `pyproject.toml` with pinned versions, `uv sync` and offline CI green;
  - `docker-compose.yml` running PostgreSQL only, bound to `127.0.0.1`;
  - `.env.example`.
- **ADR-0007 Accepted** (PostgreSQL without pgvector, FAISS local-only, OTel). The M1 catalogue depends on it.
- **`OPERATOR_ID` and `DataScope` stubs** in `settings.py` and `contracts/scope.py` (`DataScope` is delivered by `rag-contracts`).

Spikes 1–5 and ADR-0004 can run in parallel and don't block M1. Two constraints follow from that:

- **Embedding dimension:** M1 must not assume a fixed embedding dimension, because the model choice waits for Spike 5 / ADR-0006.
- **S3 Vectors behaviour:** M1 must not rely on S3 Vectors behaviour, which waits for Spike 4 / ADR-0005.

## Features in scope

| Feature | Design doc | Design status | Implementation status | Notes |
|---|---|---|---|---|
| RAG contracts | [rag-contracts.md](rag-contracts.md) | Draft | Not started | First: the other three depend on it |
| VectorStore / EmbeddingProvider protocols | [rag-vector-store-protocol.md](rag-vector-store-protocol.md) | Draft | Not started | Protocols only; no adapters (those come in M2 and M4) |
| RAG catalogue (PostgreSQL) | [rag-catalogue.md](rag-catalogue.md) | Draft | Not started | Minimal: documents, chunks, source pointers, migrations |
| Freshness module | [freshness-module.md](freshness-module.md) | Draft | Not started | Pure Python, tested with Hypothesis; never an LLM |

Suggested order:

1. `rag-contracts`.
2. `rag-vector-store-protocol` and `freshness-module`, in parallel.
3. `rag-catalogue`, which needs the contract IDs.

## ADR dependencies

| ADR | Needed for | Status |
|---|---|---|
| 0007 Baseline stack | rag-catalogue | Proposed |
| 0005 S3 Vectors | Not M1. The protocol's capability model must not assume S3 limits | Proposed |
| 0006 Embedding model | Not M1. The protocols must not fix the dimension | Proposed |

## Exit criteria (09-build-order, M1)

- Contracts versioned (`schema_version`).
- Migrations apply cleanly on an empty database and are reversible.
- Freshness invariants tested (pytest + Hypothesis).
- Each feature passes its Definition of Done checklist.

## Carried over / out of scope

- Out of scope for M1: ingestion, chunking, FAISS (M2), and S3 Vectors (M3 and M4).

## Retro (fill at sprint close)
