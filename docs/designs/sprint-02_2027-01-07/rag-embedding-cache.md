- **Author:**
- **Status:** Draft
- **Date:** 2027-01-07
- **Sprint:** sprint-02_2027-01-07
- **Milestone:** M2 (`docs/architecture/09-build-order.md`)

# Embedding cache

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

An on-disk cache of chunk embeddings, so that FAISS rebuilds and repeat runs never re-embed unchanged text. It sits in front of any `EmbeddingProvider` in `src/portfolio_platform/rag/embeddings/`. Later, the S3 Vectors ingestion uses it too, so the corpus is embedded once per model.

## The Problem

FAISS is in-memory and rebuilt on every start (ADR-0007). Re-embedding the corpus each time costs money, is slow, needs the network and could give slightly different vectors. Persisting the FAISS index itself would break the "never persistent" rule.

## Goals

- Layout: `{EMBEDDING_CACHE_DIR}/{corpus_version}/{model}_{dimension}_{input_type}/` holding `manifest.json`, `vectors.npy` (float32 `[n, dim]`) and `ids.json` (`chunk_id`, `embed_hash` per row).
- Key per vector: `embed_hash` from the catalogue (header + text + header template version), together with the model, dimension and input type in the path.
- Incremental: only cache misses go to the provider. A warm cache means zero provider calls.
- Fail closed: if the manifest's model, dimension or input type doesn't match settings, the cache directory is rejected. Models are never mixed. Corrupt or short files are rejected, never partly used.
- `EMBEDDING_CACHE_DIR` setting (default `.dev/embeddings`, git-ignored). An option disables provider calls (offline mode), so misses become errors.
- Tests use a deterministic fake provider and never touch a real cache.

## Non-Goals

- Persisting the FAISS index.
- Caching query embeddings in normal operation. An eval run may cache golden-set queries separately.
- Sharing the cache across machines. A dev S3 bucket may come later.
- Storing vectors in PostgreSQL (ADR-0007: no embeddings there).

## Open Questions

- One `vectors.npy` per corpus version, or append-only shards to make incremental writes atomic?
- Atomic write strategy: write to a temp file, then rename. Is a file lock needed for concurrent runs?
- Can the cache for corpus v0.2 reuse vectors from v0.1 by `embed_hash` (shared pool keyed by model), or does each version keep its own directory?
- Wording change for `02-rag.md` and ADR-0007 ("rebuilt from the catalogue and the embedding cache").

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack | Accepted (and amended wording, see Open Questions) | Proposed |
| 0006 Embedding model | Not required. Model and dimension are configuration | Proposed |

Depends on designs: rag-vector-store-protocol (`EmbeddingProvider`), rag-catalogue (`chunks.embed_hash`).

## Project: Binding-decision compliance

_To draft. D3 (only public EDGAR text goes to a provider, and only an approved one), fail closed (manifest mismatch, corrupt cache, offline-mode miss), §7 (no chunk text in logs) apply._

## Project: Contracts

_To draft: no new contracts; manifest schema is a versioned file format._

## Critical User Journeys (CUJs)

## Technical Plan (Architecture)

## Alternatives Considered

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
