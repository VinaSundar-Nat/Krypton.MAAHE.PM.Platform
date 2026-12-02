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
| [rag-catalogue](sprint-01_2026-12-24/rag-catalogue.md) | 01 | M1 | 2026-12-24 | | Draft | `persistence/`, `infra/migrations/` | Minimal PostgreSQL catalogue: documents, chunks, source pointers |
| [freshness-module](sprint-01_2026-12-24/freshness-module.md) | 01 | M1 | 2026-12-24 | | Draft | `freshness/` | Deterministic freshness windows, time decay, freshness classes |

## Planned (not yet started)

| Feature | Target sprint | Milestone | Blocked by |
|---|---|---|---|
| rag-ingestion | 02 | M2 | rag-contracts, rag-catalogue |
| rag-local-faiss | 02 | M2 | rag-vector-store-protocol |
| rag-s3-vectors | 03–04 | M3/M4 | ADR-0005 (Spike 4) |
| rag-evaluation | 04–05 | M5 | ADR-0006 (Spike 5), ADR-0004 |
