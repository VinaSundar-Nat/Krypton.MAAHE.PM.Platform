# 02 — RAG architecture (S3 Vectors in AWS, FAISS locally)

> **Verification status:** S3 Vectors `ENHANCED` index, native hybrid (`queryVector` + `queryTexts`, BM25 + RRF), metadata limits, and the pinned Boto3 service model are **unverified** until Spike 4 (`docs/phase0-spikes.md`) is complete and ADR-0005 is Accepted. Confirm against the AWS references below.

References: [hybrid search](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-hybrid-search.html) · [QueryVectors](https://docs.aws.amazon.com/boto3/latest/reference/services/s3vectors/client/query_vectors.html) · [PutVectors](https://docs.aws.amazon.com/boto3/latest/reference/services/s3vectors/client/put_vectors.html) · [regions and quotas](https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-regions-quotas.html)

## Storage separation

- **Amazon S3 Vectors** = AWS vector store: chunk embeddings plus the searchable/filterable metadata needed for RAG, in regional vector buckets/indexes. No pgvector.
- **PostgreSQL** = relational system of record and LangGraph checkpoints: document/chunk **catalogue**, source pointers/provenance, audit references, workflow records. It does not host embeddings.
- **FAISS (`faiss-cpu`)** = local-only in-memory dense adapter for offline dev and fast unit tests. Rebuilt from the approved local sample corpus on startup; never persistent, never production.
- **Original documents** live in general-purpose S3 buckets or approved source systems. Vector records hold vectors and selected metadata/chunk text, not the archive. PostgreSQL holds pointers.

## Implementation

- Provider-neutral `VectorStore` protocol + explicit **capability model** (dense, native hybrid, metadata filter, persistence). Do not claim a capability an adapter lacks; unit tests assert unsupported capabilities.
- Adapters: `rag/vector_store/adapters/s3_vectors.py` (Boto3 S3 Vectors client) and `.../faiss_inmemory.py`; chosen by `factory.py` and typed settings.
- S3 adapter: `PutVectors` (upsert), `QueryVectors` (retrieval), `DeleteVectors`. float32 values; validate dimension against index config. Handle pagination, throttling, retries, validation errors and partial/batch failures explicitly.
- Index: regional vector bucket and an **`ENHANCED`** index; configure full-text-searchable metadata keys at provisioning. Keep filterable metadata small and stable (ticker, entity ID, source type, publication date, jurisdiction, access class, corpus/version IDs). Put searchable chunk text in the configured full-text field; keep immutable chunk/source IDs. Check quota limits on metadata size for chunk text.
- Hybrid: send both `queryVector` and `queryTexts`; S3 fuses BM25 and vector rankings with RRF. Do **not** add application-side RRF over an already-fused response unless a benchmarked multi-index use case requires it.
- IAM: retrieval role gets `s3vectors:QueryVectors` and `s3vectors:GetVectors` (needed for `queryTexts`, filters, returned metadata). Ingestion role is separate (`s3vectors:PutVectors` + minimum describe). Separate dev/prod resources.
- Regions: candidates Sydney `ap-southeast-2` and Mumbai `ap-south-1`. Validate availability, embedding-provider processing locations, transfer paths, contracts and law first. A vector bucket's region alone does not establish end-to-end residency.

## Local adapter differences

- FAISS: dense similarity only, process memory, cleared on restart.
- No native BM25, S3 filter semantics or managed RRF. If useful, pair FAISS with a lightweight in-memory lexical index and local RRF, **labelled as an approximation**, with parity tested against a real `ENHANCED` index.

## Embeddings, chunking, retrieval

- **Embeddings:** evaluate Voyage `voyage-finance-2` (1024 dims) against a general-purpose baseline (e.g. `text-embedding-3-large`) on the same versioned relevance dataset. Behind `EmbeddingProvider`. Never mix models/dimensions in one index; a model change means re-embedding into a new versioned index/corpus snapshot.
- **Chunking:** source-aware sections/paragraphs over fixed windows. Preserve ticker, entity ID, source ID, author, published/updated time, source URI, content hash, access class, jurisdiction, corpus version. Never merge across issuers or documents.
- **Freshness:** store `published_at`, `ingested_at`, `effective_at`, `expires_at`/freshness class, source version in the catalogue (and vector metadata where useful). Filtering and staleness use explicit timestamps; never an LLM.
- **S3 flow:** validate corpus + `DataScope` → embed query → `QueryVectors` (`queryVector`, `queryTexts`, filter, `topK`) → hydrate/validate from catalogue/object store → optional rerank → deterministic freshness annotation → assemble context with citation IDs. Do not send restricted text to a reranker or telemetry before access filters apply.
- **Local flow:** FAISS dense (+ optional lexical/RRF approximation) → same normalization, provenance, freshness and context assembly as the AWS path.

## Package layout

```text
src/portfolio_platform/rag/
  vector_store/ {base.py, factory.py, schemas.py, adapters/{s3_vectors.py, faiss_inmemory.py}}
  ingestion/    # connectors, normalization, provenance, chunking
  embeddings/   # EmbeddingProvider + implementations
  retrieval/    # orchestration, filters, hydration, local lexical/RRF path
  reranking/    # optional Cohere / cross-encoder adapters
```

Config: `VECTOR_STORE_BACKEND=faiss` (default) or `s3vectors` + region, bucket, index. Credentials never in source control. The application stays loopback/private; AWS SDK calls from tests do not need a public app endpoint.

## RAG test tiers

1. **Offline unit** (default in dev and CI): FAISS, deterministic embedding fixtures, in-memory metadata. Chunking, dimensions, upsert/delete, dense ranking, normalization, hydration, freshness, citations. Lexical/RRF approximation tested separately and labelled approximate.
2. **AWS SDK contract:** `botocore.stub.Stubber` against the S3 Vectors client: request params, response mapping, service errors. Requires a Boto3/Botocore pin whose service model includes `s3vectors`.
3. **AWS integration** (separate opt-in job, isolated resources, cleanup): real `ENHANCED` behaviour, BM25, native RRF, filters, metadata, pagination, delete/upsert, throttling/retries, latency, cost. No silent FAISS fallback; fail clearly when credentials/resources are missing. Mark `@pytest.mark.aws_integration`.

Golden evaluation: fast checks on FAISS; authoritative hybrid/filter/latency/cost checks on a dedicated AWS dev index. Never certify S3 hybrid retrieval from FAISS results.
