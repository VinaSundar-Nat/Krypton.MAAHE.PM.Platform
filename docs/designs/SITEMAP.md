# Design sitemap

Index of EGM feature designs. Each design sits in the folder of the sprint where it started (`sprint-NN_YYYY-MM-DD/`, two-week sprints starting on that date). Templates: [`_templates/`](_templates/).

Workflow per feature:

1. `/egm:egm-brainstorm` (optional).
2. `/egm:egm-draft` into the stub in the sprint folder.
3. `/egm:egm-review <file>`.
4. Human review in a PR. Status → Approved.
5. Implement.

Commit the final review report to `sprint-NN_…/reviews/<feature>/`.

| Link | Sprint | Milestone | Date | Author | Status | Components | Description |
|---|---|---|---|---|---|---|---|
| [rag-contracts](sprint-01_2026-12-24/rag-contracts.md) | 01 | M1 | 2026-12-24 | | Draft | `contracts/` | VersionedContract, DataScope, SourceDocument, Chunk, RetrievalResult |
| [rag-vector-store-protocol](sprint-01_2026-12-24/rag-vector-store-protocol.md) | 01 | M1 | 2026-12-24 | | Draft | `rag/vector_store/`, `rag/embeddings/` | VectorStore + EmbeddingProvider protocols, capability model, factory |
| [rag-catalogue](sprint-01_2026-12-24/rag-catalogue.md) | 01–02 | M1, M2 | 2026-12-24 | | Draft | `persistence/`, `infra/migrations/` | PostgreSQL catalogue: corpus versions, filings, documents, chunks (M1); vector indexes, index entries, ingestion runs (M2); ORM/driver choice |
| [freshness-module](sprint-01_2026-12-24/freshness-module.md) | 01 | M1 | 2026-12-24 | | Draft | `freshness/` | Deterministic freshness windows, time decay, freshness classes |
| [rag-ingestion](sprint-02_2027-01-07/rag-ingestion.md) | 02 | M2 | 2027-01-07 | | Draft | `rag/ingestion/` | EDGAR fetch, section extraction, chunking, catalogue writes |
| [rag-embedding-cache](sprint-02_2027-01-07/rag-embedding-cache.md) | 02 | M2 | 2027-01-07 | | Draft | `rag/embeddings/` | On-disk embedding cache keyed by `embed_hash`; no re-embedding on rebuild |
| [rag-local-faiss](sprint-02_2027-01-07/rag-local-faiss.md) | 02 | M2 | 2027-01-07 | | Draft | `rag/vector_store/`, `rag/retrieval/` | In-memory FAISS adapter, startup rebuild, hydration |
| [commentary-mcp](sprint-02_2027-01-07/commentary-mcp.md) | 02 (reqs) | M8 | 2027-01-07 | | Draft | `mcp/servers/commentary/`, `mcp/servers/commentary_admin/` | Read-only commentary MCP for agents; gated admin MCP (off by default) for corpus lifecycle; what goes via MCP vs in-process |

## Planned (not yet started)

| Feature | Target sprint | Milestone | Blocked by |
|---|---|---|---|
| rag-s3-vectors | 03–04 | M3/M4 | ADR-0005 (Spike 4) |
| rag-evaluation | 04–05 | M5 | ADR-0006 (Spike 5), ADR-0004 |
