# Sprint 02 — 2027-01-07 → 2027-01-20

- **Milestone(s):** M2 Local RAG path
- **Status:** Planned

## Sprint goal

Load the EDGAR sample corpus end to end on the local path: fetch → section → chunk → PostgreSQL catalogue → embed (with on-disk cache) → in-memory FAISS. Rebuilds must be deterministic and must not re-embed, and Tier-1 offline tests must be green.

## Prerequisites (from Sprint 01, must be true at sprint start)

| Prerequisite | From | Why Sprint 02 needs it |
|---|---|---|
| `SourceDocument`, `Chunk`, `RetrievalResult`, `DataScope` at 1.0.0, **including `source_type`** | rag-contracts | Every ingestion and catalogue write uses these shapes |
| `VectorStore` + `EmbeddingProvider` protocols and capability model | rag-vector-store-protocol | FAISS adapter and embedding cache implement them |
| Catalogue M1 tables + migration `0001` (corpus_versions, source_pointers, documents, chunks) | rag-catalogue | Ingestion writes here first |
| Freshness classes and `expires_at` rules (pure functions, `as_of` passed in) | freshness-module | Ingestion stamps `freshness_class`/`expires_at` on documents and chunks |
| ADR-0007 Accepted | M0 | PostgreSQL (no pgvector) and FAISS local-only |
| EDGAR feed: `source.json` + `companies.json` (10 companies) | Done, `evals/datasets/corpora/edgar/` | What to load |

If a prerequisite slips, `rag-ingestion` can start on fetch and sectioning (no DB), but nothing may write to PostgreSQL until migration `0001` is merged.

## Features in scope

| Feature | Design doc | Design status | Implementation status | Notes |
|---|---|---|---|---|
| RAG catalogue, M2 tables | [rag-catalogue.md](../sprint-01_2026-12-24/rag-catalogue.md) | Draft | Not started | Migration `0002`: `vector_indexes`, `index_entries`, `ingestion_runs` |
| RAG ingestion (EDGAR) | [rag-ingestion.md](rag-ingestion.md) | Draft (stub) | Not started | Fetch, section, chunk, catalogue; idempotent per filing |
| Embedding cache | [rag-embedding-cache.md](rag-embedding-cache.md) | Draft (stub) | Not started | On-disk vectors keyed by `embed_hash`; shared by FAISS and later S3 |
| Local FAISS vector store | [rag-local-faiss.md](rag-local-faiss.md) | Draft (stub) | Not started | `FaissInMemoryVectorStore`, startup rebuild from catalogue + cache, hydration |

### Dependency graph

```
Sprint 01:  rag-contracts ──┬── rag-vector-store-protocol ──┐
                            ├── freshness-module ───────────┤
                            └── rag-catalogue (M1, 0001) ───┤
                                                            │
Sprint 02:  rag-catalogue (M2, 0002) ◄──────────────────────┤
                 │                                          │
                 ▼                                          ▼
            rag-ingestion ───────► rag-embedding-cache ───► rag-local-faiss
            (fetch/section/         (embed + cache;         (rebuild, query,
             chunk/catalogue)        fake provider in CI)    hydrate, Tier-1)
```

Suggested order:
1. Migration `0002` and `rag-embedding-cache`, in parallel; both are small.
2. `rag-ingestion`. Fetch and sectioning can start on day 1 because they don't touch the DB.
3. `rag-local-faiss`, then the end-to-end Tier-1 test on the 10-company corpus.

## ADR dependencies

| ADR | Needed for | Status |
|---|---|---|
| 0007 Baseline stack | Catalogue, FAISS local-only | Proposed. **Blocking** |
| 0006 Embedding model | Real embeddings in dev. **Not blocking:** CI and Tier-1 use a deterministic fake provider; dimension is configuration | Proposed |
| 0004 Provider data handling | Sending EDGAR text to an external embedding provider. Public disclosures are allowed under D3, but the provider itself must be approved | Proposed |
| 0005 S3 Vectors | Not Sprint 02 (M3/M4). Nothing here may assume S3 behaviour | Proposed |

**Architecture doc change to raise:** `02-rag.md` and ADR-0007 say FAISS is "rebuilt from the approved sample corpus on startup". This sprint makes that "rebuilt from the catalogue and the embedding cache; the provider is called only for cache misses". Update both in the `rag-embedding-cache` PR.

## New library dependencies to decide (pin before implementation)

| Need | Candidates | Decide in |
|---|---|---|
| HTML → text and section extraction from filings | `selectolax`, `lxml`, `beautifulsoup4`; or a filing-aware library such as `edgartools` (check licence, maintenance and pin) | rag-ingestion |
| Vector array I/O for the cache | `numpy` (already pinned in `rag-local`) | rag-embedding-cache |
| HTTP client for EDGAR (async) | stdlib `urllib` (as `build_feed.py`) or `httpx` (check whether it is already a transitive pin) | rag-ingestion |

These are libraries, not infrastructure, so no ADR is needed (CLAUDE.md §6). Each must still be pinned in `pyproject.toml` with a stated need.

## Exit criteria (09-build-order, M2)

- Tier-1 offline tests green: chunking, dimensions, upsert/delete, dense ranking, normalisation, hydration, freshness annotation, citations.
- The 10-company EDGAR corpus is ingested into a `frozen` corpus version locally, and ingesting it again inserts nothing.
- FAISS rebuild from a warm cache makes **zero** provider calls (asserted in a test).
- Hydration fails closed for out-of-scope, superseded and foreign-version chunks.
- The lexical/RRF approximation, if built, is labelled approximate and tested separately.
- Each feature passes its Definition of Done checklist.

## Carried over / out of scope

- Requirements captured, implementation at M8: [commentary-mcp.md](commentary-mcp.md). Sprint 02 builds the `CommentaryReadService` boundary in-process so the MCP server is a thin adapter later. The corpus CLI is the admin path until then.
- Out of scope: S3 Vectors (M3/M4), reranking and RAG evaluation (M5), policy corpus, growing the feed to 200 companies (do it once ingestion is stable, using `build_feed.py fetch --limit 200 --headroom`).

## Retro (fill at sprint close)
