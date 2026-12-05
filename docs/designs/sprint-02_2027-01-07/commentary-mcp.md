- **Author:**
- **Status:** Draft (requirements)
- **Date:** 2027-01-07
- **Sprint:** sprint-02_2027-01-07 (requirements captured); implementation targets M8
- **Milestone:** M8 Read-only MCP + audit (`docs/architecture/09-build-order.md`)

# Commentary MCP servers (read, and gated admin)

<!-- Requirements draft. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

These are the MCP servers that expose the commentary catalogue (`rag-catalogue`) as tools. There are two servers, because reads and writes are separate trust boundaries (CLAUDE.md §2.4: one server process and identity per trust boundary):

| Server | Package | DB role | Who may connect | Default |
|---|---|---|---|---|
| **`commentary`** (read-only) | `mcp/servers/commentary/` | `rag_read` | LangGraph retrieval node, ADK agents (Commentary, Critic, Review composer), eval harness | Enabled from M8 |
| **`commentary_admin`** (write, gated) | `mcp/servers/commentary_admin/` | `rag_admin` + ingestion service | Operator tooling only (e.g. Claude Code session, operator CLI). **Never registered with any runtime agent** | **Disabled** (`ENABLE_COMMENTARY_ADMIN_MCP=false`) |

Until M8, catalogue management is done with a CLI (`portfolio-platform corpus …`). The CLI calls the same service layer that `commentary_admin` will wrap, so the MCP server is a thin adapter with no logic of its own.

## The Problem

Agents need controlled, auditable, scope-filtered access to commentary sources. The Commentary agent needs cited passages, and the Critic checks claims against source text. Operators need to manage corpus versions: ingest, supersede, retire, freeze.

Giving agents general CRUD on the system of record would break several rules:
- §2.5: LLMs draft, deterministic code owns state;
- §2.8: fail closed;
- the agent "must not" limits in §4;
- M8's read-only scope.

## Goals

- A read-only tool set that covers everything agents and the workflow need, with `DataScope` on every input (D2).
- An admin tool set for corpus lifecycle operations that is:
  - off by default;
  - a separate process with a separate DB identity;
  - audited on every call;
  - idempotent;
  - unable to edit content in place.
- Typed, versioned Pydantic v2 input and output models for every tool (§2.6). No free-text payloads drive behaviour.
- The same hydration, freshness and fail-closed behaviour as the in-process retrieval path. Both call one service layer.

## Non-Goals

- Hard deletes or purges through MCP (owner-run procedure only; `rag-catalogue` Integrity rules).
- In-place edits of chunk or document text. A change is always a new row or a new corpus version.
- Bulk ingestion over MCP. The admin `ingest_*` tools start a pipeline run and return its `run_id`; they never carry document bodies.
- Policy, market-data, portfolio, broker and audit MCP servers (separate designs).
- Authentication: deferred auth phase. Until then both servers are loopback-only.

## Recommendation: which calls go through MCP

**Not all calls.** MCP is the boundary for **tool use during a workflow** (CLAUDE.md §2.4). It is not a general data-access layer. Trusted, offline data-plane jobs call the service and repository layer in-process.

| Caller | Path | Why |
|---|---|---|
| ADK agents (Commentary, Critic, Review composer) | **`commentary` MCP (read)** | Tool boundary; scope and audit enforced; agents never hold DB credentials |
| LangGraph retrieval node (workflow step 3) | **`commentary` MCP (read)** | Same boundary as agents; one traced, audited path for workflow-time reads |
| Ingestion pipeline (M2) | **In-process** repositories (`rag_ingest`) | Bulk, transactional, latency-sensitive; not a tool call; MCP would add serialisation and per-row overhead |
| FAISS startup rebuild, embedding cache | **In-process** (`rag_read`) | Single scan of 60k rows at startup; not tool use |
| S3 Vectors sync / reconcile (M3/M4) | **In-process** (`rag_ingest`) | Batch job |
| Eval harness (M5) | In-process for corpus setup. **MCP** when evaluating agent tool use | Evals must exercise the real tool path the agents use |
| Operator corpus management | **CLI now**; `commentary_admin` MCP optional from M8 | Human-initiated, audited; off by default |
| Execution gateway | Not a caller | Commentary is never an input to the execution checks |

Rules that follow from this:
- No runtime agent's tool list contains a `commentary_admin` tool. A contract test asserts this against every Agent Card and tool registry.
- Agents never get DB credentials or SQL tools.
- The in-process and MCP read paths share one `CommentaryReadService`, so behaviour cannot drift between them.

## Tool requirements

Conventions for every tool:
- Pydantic v2 models with `schema_version`.
- A required `scope: DataScope`.
- An optional `corpus_version`, defaulting to the latest `frozen` version. A `building` version is never served to agents.
- `run_id`/correlation ID propagated into traces.
- Errors use typed codes (`not_found`, `out_of_scope`, `corpus_not_frozen`, `invalid_argument`, `limit_exceeded`, `unavailable`), never stack traces or SQL.
- Results are bounded (`limit` ≤ 50 hits, ≤ 200 list rows, cursor pagination).

### `commentary` (read-only, `rag_read`)

| Tool | Input (beyond `scope`, `corpus_version`) | Output | Used by |
|---|---|---|---|
| `search_commentary` | `query` (≤ 1,000 chars), `tickers[]`, `forms[]`, `published_after/before`, `top_k` (≤ 50) | `RetrievalResult[]`: chunk text, citation ID, provenance, freshness annotation, backend and capability flags | LangGraph retrieval node, Commentary agent |
| `get_chunks` | `chunk_ids[]` (≤ 50) | Chunks with text and provenance. Missing, out-of-scope or inactive IDs are listed separately, never silently dropped | Critic (citation verification), Review composer |
| `get_document` | `document_id` | Document metadata and its chunk IDs, status, `superseded_by` | Critic, operator |
| `list_documents` | `entity_id` or `ticker`, `forms[]`, `since`, `status`, `cursor`, `limit` | Document summaries (no text) | Commentary agent, operator |
| `get_freshness` | `document_ids[]` or `chunk_ids[]`, `as_of` (defaults to the corpus `as_of`) | Freshness class, age and stale flag, **computed by the deterministic freshness module** | Staleness checker inputs, Review composer |
| `list_corpus_versions` | — | Versions, status, `as_of`, counts | Operator, eval harness |

The read tools never return `raw_object_key`, `normalised_object_key`, ingestion errors or anything not in the `v_*` views.

### `commentary_admin` (write, gated, `rag_admin` + ingestion service)

| Tool | Effect | Guard rails |
|---|---|---|
| `create_corpus_version` | New `building` version from a feed (`companies.json` hash + `source.json` hash) | Rejects an existing ID. Records `as_of` |
| `start_ingestion` | Starts an ingestion run for a `building` version (whole feed or listed accessions). Returns `run_id` | Rejects `frozen`/`retired`. Idempotency key required. No document bodies in the payload |
| `get_ingestion_run` | Run status and stage counts | Read-only |
| `freeze_corpus_version` | `building → frozen` | Only if the last run `succeeded`, or `partial` with an explicit `accept_partial=true` and a reason |
| `supersede_document` | Marks a document and its chunks `superseded` by a newer document | Target must exist in the same version. Calls the `supersede_document` DB function. Queues index deletes |
| `retire_document` | `active → retired` (e.g. bad extraction, licence issue) | Reason code required. Queues index deletes |
| `retire_corpus_version` | `frozen → retired` | Rejected while it is the latest frozen version, unless a replacement exists |
| `reconcile_index` | Starts catalogue ↔ persistent-index reconcile for one `index_id` | Report only, unless `apply=true` |

There are deliberately **no** `update_chunk`, `update_document_text`, `delete_*` or `execute_sql` tools.

Every admin call:
1. writes an append-only audit event (actor = `OPERATOR_ID` (D1), tool, arguments with no text, result, `run_id`);
2. requires an idempotency key;
3. is rejected when `ENABLE_COMMENTARY_ADMIN_MCP=false`. Settings validation fails closed.

## Open Questions

- Should `search_commentary` call the vector store directly inside the MCP process, or call a separate retrieval service? This decides whether the MCP process needs vector-store credentials (retrieval role only).
- MCP transport: stdio (spawned per client) or streamable HTTP on `127.0.0.1`? Pin the `mcp` SDK version (already `mcp==2.3.0`) and confirm transport support.
- Is `commentary_admin` needed at all, or is the CLI enough until the deferred auth phase? Recommendation: build the CLI first and add the admin MCP only on demand.
- Audit store: the M8 append-only audit table, or OTel logs before M8?
- Read-tool response caching (Redis, M12): only `get_chunks`/`get_document` on frozen versions are safe candidates (`03-caching.md`).

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| 0007 Baseline stack | Accepted | Proposed |
| 0004 Provider data handling | Accepted before `search_commentary` embeds queries with an external provider | Proposed |
| 0005 S3 Vectors | Accepted before `search_commentary` runs on the hosted backend | Proposed |

Depends on designs: rag-catalogue (roles, views, integrity rules), rag-contracts, rag-ingestion, rag-local-faiss, freshness-module. Requires the M8 audit design.

## Project: Binding-decision compliance

| Decision | Applies? | How this design complies |
|---|---|---|
| D1 Operator identity | Yes | Admin audit `actor` = `OPERATOR_ID`, documented as attribution only |
| D2 `DataScope` | Yes | Required on every tool input; enforced in `CommentaryReadService` and by the view filters |
| D3 Synthetic data only | Yes | Catalogue holds public EDGAR disclosures only. Query text goes to an embedding provider only once ADR-0004 approves it |
| D4 No agent-to-agent calls | Yes | MCP is agent→tool, not agent→agent. No tool calls an agent |
| D5 Critic loop | Indirect | `get_chunks` reports missing or inactive citations explicitly, so the Critic can raise a `critical` finding |
| D6 Prompt layout | Yes | Tool descriptions are code metadata, not prompts. No prompt strings in Python |
| D7 Evals vs tests | Yes | Tool contract tests in `tests/contract/`; agent tool-use evals in `evals/` |
| Fail closed (§2.8) | Yes | Unknown or `building` corpus, out-of-scope IDs, disabled admin server and stale data are explicit errors or flags |
| Security baseline (§7) | Yes | Loopback only; separate processes and DB roles; no secrets, chunk text or officer names in logs and spans |

## Project: Contracts

New, at 1.0.0:
- tool input/output models in `contracts/mcp/commentary.py`: `SearchCommentaryRequest`, `GetChunksRequest`/`GetChunksResult`, `DocumentSummary`, `FreshnessAnnotation`, `CorpusVersionInfo`, and the admin request/response models;
- a typed error envelope.

Reused: `DataScope`, `RetrievalResult`, `Chunk`, `SourceDocument`.

## Critical User Journeys (CUJs)

### CUJ 1: Critic verifies a citation
- **Given** a `DraftPlan` citing `chunk_id` X
- **When** the Critic calls `get_chunks([X])`
- **Then** it gets the text and provenance, or X listed under `inactive`/`out_of_scope`/`not_found`, which the Critic treats as a failed citation.

### CUJ 2: An agent attempts a write
- **Given** a runtime agent's tool registry
- **When** the agent tries to call any `commentary_admin` tool
- **Then** the tool is not in its registry. The registry contract test fails the build if one is ever added.

### CUJ 3: Operator retires a bad section
- **Given** the admin server is enabled and a document with a broken extraction
- **When** the operator calls `retire_document(id, reason="extraction_error", idempotency_key=…)`
- **Then** the document and its chunks become `retired`, index deletes are queued, an audit event is written, and repeating the call changes nothing.

## Technical Plan (Architecture)

_To draft at M8: service layer (`CommentaryReadService`, `CorpusAdminService`), MCP adapters, transport, OTel instrumentation (`observability/instrumentation/mcp.py`)._

## Alternatives Considered

### Alternative A: One commentary MCP server with full CRUD
- **Pros:** One process; simple to wire.
- **Cons:** Agents could get write tools; one identity spans two trust boundaries (§2.4); conflicts with M8 read-only scope; any prompt injection in commentary could reach write tools.
- **Reason for Rejection:** Proposed by author.

### Alternative B: Route all data access, ingestion included, through MCP
- **Pros:** Single access path.
- **Cons:** Bulk ingestion through tool calls is slow and non-transactional; the FAISS rebuild becomes thousands of calls; MCP turns into a generic data API, which it is not meant to be.
- **Reason for Rejection:** Proposed by author.

### Alternative C: Agents query PostgreSQL directly (SQL tool)
- **Pros:** Flexible.
- **Cons:** Unbounded queries, scope bypass, credentials in agent processes, injection risk.
- **Reason for Rejection:** Proposed by author.

## Non-Functional Requirements

- `get_chunks` (50 IDs) p95 under 50 ms locally. `search_commentary` p95 is bounded by the retrieval backend and measured at M8.
- All tools are idempotent. Reads are side-effect free apart from traces.
- Every tool call emits an OTel span with allowlisted attributes: tool name, scope IDs, counts, error code. No query text or chunk text.

## Detailed Implementation Plan

### Target Files to Create/Modify

_To draft at M8._

### Verification Plan

_To draft at M8. Must include:_
- role-denial tests (`rag_read` cannot write);
- the agent-registry test (no admin tools);
- idempotency tests;
- frozen-version and disabled-server rejections;
- scope-filter tests.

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
