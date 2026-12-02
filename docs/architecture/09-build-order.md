# 09 — Build order (revised to remove dependency gaps)

RAG is the first product milestone. The initial codebase is private/local only; no public endpoint.

**What changed from the original order:** the RAG milestones depend on (a) the document/chunk catalogue in PostgreSQL, (b) deterministic freshness checks, and (c) the RAG contracts. These were previously built after RAG (steps 6–7). They are now pulled forward into M1 as *minimal* slices; the full versions stay in their original milestones.

| # | Milestone | Scope | Exit criteria |
|---|---|---|---|
| M0 | **Phase 0: spikes, ADRs, CI scaffold** | Spikes 1–5 (`docs/phase0-spikes.md`); pin versions; approved sample corpus; ADR-0004 provider/data decision; ADR-0007 baseline stack; `OPERATOR_ID` + `DataScope` stubs; CI workflows | ADRs 0001–0007 Accepted; `uv sync` + offline CI green |
| M1 | **RAG prerequisites (minimal slices)** | RAG contracts (`SourceDocument`, `Chunk`, `RetrievalResult`, `DataScope`); `EmbeddingProvider` and `VectorStore` protocols + capability model; **minimal PostgreSQL catalogue + migrations** (documents, chunks, source pointers); **pure-Python freshness module** (windows, time decay, freshness classes) with Hypothesis tests | Contracts versioned; migrations apply cleanly; freshness invariants tested |
| M2 | Local RAG path | Source normalization, source-aware chunking, provenance/timestamps, embeddings, `FaissInMemoryVectorStore`, startup rebuild from fixtures; optional lexical + local RRF (labelled approximate) | Tier-1 tests green |
| M3 | AWS S3 Vectors backend | Regional bucket + `ENHANCED` index; filterable and full-text metadata; separate ingestion/retrieval IAM; `infra/aws/s3-vectors/` | Provisioned in dev; IAM least-privilege reviewed |
| M4 | S3 Vectors adapter | `PutVectors`/`QueryVectors`/`DeleteVectors`; float32 + dimension validation; native hybrid; filters; hydration; pagination; retry/throttle; normalized output | Tier-2 contract tests green; Tier-3 smoke passes |
| M5 | Complete and evaluate RAG | Optional Cohere rerank; freshness/provenance checks wired in; citation assembly; human-reviewed golden relevance set; Voyage vs general baseline; Ragas + deterministic checks; versioned corpus/model/index/evaluator configs | Authoritative results from AWS dev index; decision recorded in ADR |
| M6 | Full persistence and contracts | Remaining contracts; LangGraph checkpoint store; workflow/application records; audit references | Checkpoint/resume proven |
| M7 | Deterministic financial services | Full freshness policy; `Decimal` allocator; guardrails (position/sector caps, cash floor, turnover, eligibility) | pytest + Hypothesis invariants green |
| M8 | Read-only MCP + audit | Market-data, portfolio, commentary, policy tools; append-only audit; broker tools disabled | Tool scopes/identities separated; audit append-only test |
| M9 | ADK agents, runtime skills, A2A | Start with commentary/RAG; versioned Agent Cards and contracts; leaf agents only (D4) | A2A contract tests; per-agent evals baseline |
| M10 | LangGraph orchestration | A2A client adapter; typed state; PostgreSQL checkpointing; clarification/review interrupts; critic loop and `BLOCKED` path (D5); recovery | Workflow tests for every route |
| M11 | Agent/workflow evaluation + observability | ADK Evaluation; workflow tests; finance evaluators; Phoenix + OTel; CI gates on reviewed datasets | Gates enforced in CI |
| M12 | Caching | Redis scope-keyed safe reads; provider prompt/KV caching | Never-cache list enforced by test |
| M13 | Paper execution | Approval-gated gateway; idempotency; authoritative recheck; live broker stays disabled | Fail-closed tests green |
| M14 | Deferred auth | See `07-security-and-deployment.md` | Independent review before any shared/public exposure |

Rule: do not start M9 before M5 results exist; do not enable anything beyond paper mode without a separately approved milestone.
