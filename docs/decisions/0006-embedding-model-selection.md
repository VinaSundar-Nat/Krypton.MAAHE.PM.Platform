# 0006 — Embedding model selection

- Status: Proposed
- Date:
- Owners:

## Context
Candidate: Voyage voyage-finance-2 (1024 dims) vs a general-purpose baseline on one versioned relevance dataset.

The vector stores are set by ADR-0005 and ADR-0007 (both Proposed): FAISS for local runs and S3 Vectors on AWS. This ADR chooses only the embedding model. Changing the model does not change the store.

### Vendor status (checked 2026-12-03)
- MongoDB acquired Voyage AI in February 2025. MongoDB says the Voyage models remain available through a standalone API that works with any vector-capable database, and through the AWS and Azure marketplaces. No restriction to MongoDB Atlas has been reported. Re-check before this ADR is Accepted.
- The embedding API is operated by MongoDB, so document and query text sent for embedding is processed by MongoDB. ADR-0004 must cover this vendor, including data residency (AU/IN) and the AWS Marketplace route. Until ADR-0004 is Accepted, only synthetic or anonymised text may be sent (D3).
- Lock-in risk sits in the embedding API, not the store. If standalone access were withdrawn, the fallback is another model behind `EmbeddingProvider`, re-embedded into a new versioned index (`docs/architecture/02-rag.md`). FAISS and S3 Vectors are unaffected.
- Sources disagree on the free-token allowance (50M vs 200M). Confirm on Voyage's pricing page for the cost table.

### Compatibility requirements for both stores
Voyage returns plain float vectors, so FAISS and S3 Vectors both accept them. Keep these settings the same in both stores so FAISS results stay comparable with AWS:

| Concern | Requirement |
|---|---|
| Dimension | 1024 for `voyage-finance-2`. Set the index dimension to match and reject vectors of any other length. |
| Data type | float32. Request Voyage's default float output, not int8 or binary: S3 Vectors stores float32 only. |
| Distance metric | Voyage vectors are unit length, so cosine and inner product rank identically. Use `cosine` on the S3 index and `IndexFlatIP` (or an equivalent inner-product index) in FAISS. |
| Input type | `input_type="document"` at ingestion, `input_type="query"` at retrieval. Record it with the index version: a mismatch silently lowers recall. |
| Hybrid retrieval | The BM25 and RRF parts of the S3 `ENHANCED` index work on chunk text and are independent of the embedding model. |

## Decision
_To be completed when the spike or decision concludes._

## Alternatives considered
_TBD._

## Consequences
_TBD (tests, evals, telemetry, compliance)._

## Verification
_Exact versions pinned and evidence links. See `docs/phase0-spikes.md` (Spike 5)._
