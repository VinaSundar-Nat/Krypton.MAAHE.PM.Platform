- **Author:**
- **Status:** Draft
- **Date:** 2027-01-07
- **Sprint:** sprint-02_2027-01-07
- **Milestone:** M2 (`docs/architecture/09-build-order.md`)

# RAG ingestion (EDGAR sample corpus)

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

Turns the EDGAR feed (`evals/datasets/corpora/edgar/companies.json` + `source.json`) into catalogue rows and index-ready chunks. The pipeline runs these steps:
1. fetch the filing;
2. store the raw file in the object store;
3. extract the target sections;
4. normalise;
5. chunk by paragraph;
6. stamp freshness;
7. write to the PostgreSQL catalogue;
8. hand off to the embedding cache and vector store.

It lives in `src/portfolio_platform/rag/ingestion/`.

## The Problem

The feed only lists pointers. Retrieval needs section-level documents and paragraph chunks with full provenance, written to the catalogue before any vector exists. That way an index can always be rebuilt or checked against the catalogue (`rag-catalogue`).

## Goals

- Source connector for EDGAR behind an adapter. It obeys `source.json` access rules: `SEC_USER_AGENT`, < 10 req/s, backoff on 429/503, TLS verified, fail closed on partial responses.
- Object store adapter: local folder `.dev/corpus/{raw,normalised}/` now, S3 general-purpose bucket later.
- Section extraction for 10-K Items 1/1A/7/7A, 10-Q Part I Item 2 / Part II Item 1A, 8-K Items 2.02/7.01 and Exhibit 99.1. Excluded content per `source.json`.
- Source-aware chunking: paragraphs within a section, never across sections, filings or issuers. Deterministic `chunk_id` and `embed_hash`.
- Freshness stamped by the freshness module, using the corpus version's `as_of`.
- Catalogue writes in one transaction per filing, idempotent (`ON CONFLICT DO NOTHING`). Progress is recorded in an `ingestion_runs` row.
- An explicit `freeze` step that moves a corpus version from `building` to `frozen`.

## Non-Goals

- Embedding and indexing (`rag-embedding-cache`, `rag-local-faiss`).
- Policy corpus, licensed production feeds, S3 Vectors.
- Scheduled or automatic refresh. Refreshes are manual and quarterly (see `source.json`).

## Open Questions

- HTML parser or filing-aware library? Evaluate `edgartools` (does it extract items reliably; licence; pin) against `selectolax`/`lxml` plus our own item-heading rules.
- Chunk size target and overlap, in characters, until the tokenizer is fixed by ADR-0006?
- Context-header template (`{issuer} ({ticker}) | {form}, {period} | {section}`) and its version string.
- How should a section that fails extraction be handled: skip it and record the error, or fail the whole filing?
- Async HTTP: stdlib or `httpx`?

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack | Accepted | Proposed |

Depends on designs: rag-contracts, rag-catalogue (M1 and M2 tables), freshness-module.

## Project: Binding-decision compliance

_To draft. D1 (`operator_id` on runs), D2 (scope on every write), D3 (public disclosures only), fail closed (partial fetch, failed extraction), §7 (SEC contact from settings, never logged) apply._

## Project: Contracts

_To draft: produces `SourceDocument` and `Chunk` at 1.0.0; no new contracts._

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
