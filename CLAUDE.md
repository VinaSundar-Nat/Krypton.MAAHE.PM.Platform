# Portfolio Agent Platform — Claude Code Rules

Source of truth for Claude Code and contributors. This file holds **rules, invariants and pointers only**.
Detail lives in `docs/architecture/`. Read the relevant doc **before** working in that area (do not load them all).

**Current phase: M0 (Phase 0).** The repo holds documentation plus the M0 scaffold: the directory layout from `docs/architecture/10-repository-layout.md` (empty packages and placeholders), `pyproject.toml`/`uv.lock` with pinned per-milestone dependency groups, the `settings.py` stub and CI. No product code exists yet. All ADRs are Proposed.

## 1. Product intent

An auditable, human-supervised portfolio research and allocation workflow. Inputs: voice/ASR transcripts with confidence metadata, portfolio and risk data, timestamped investment commentary. Output: a sourced draft plan, checked by deterministic policy, explicitly approved by a human, and only then eligible for (paper) execution.

This is decision support. Never silently convert an LLM suggestion into an executable order.

## 2. Non-negotiable architecture decisions

1. **LangGraph is the only workflow orchestrator** (state, routing, retries, checkpointing, resume, human interrupts). No second top-level orchestrator.
2. **Google ADK is the specialist-agent runtime**; agents are independently deployable Python services.
3. **A2A is the agent boundary.** LangGraph calls agents through an A2A client adapter; Agent Cards are versioned. **Agents do not call other agents** (see §5, D4); all inter-agent data flows through LangGraph.
4. **MCP is the tool boundary** (market data, portfolio, commentary, policy, broker, audit). One server process and identity per trust boundary.
5. **LLMs extract, classify, draft, critique, explain. Deterministic code computes final weights and enforces every financial, security and execution limit.**
6. Contracts are typed, versioned Pydantic v2 models. No A2A/MCP payload may depend on unvalidated free text.
7. Persist every material decision with source IDs, source timestamps, model/prompt versions, policy version, reviewer (operator) ID and approval status.
8. **Fail closed.** Missing/stale data, failed guardrails, missing approval, failed critical critic check or ambiguous approval blocks execution. (This workflow execution authorization is distinct from end-user login/authorization, which is deferred.)
9. **Prompty is the prompt-asset format** (`prompts/`). ADK owns model invocation; never use Prompty's `run`/`invoke` by default.

## 3. Workflow (one line per step; detail in `docs/architecture/01-workflow-and-agents.md`)

1. Accept transcript + ASR confidence, portfolio/risk data, commentary feed → create run + correlation ID.
2. Intent agent → `InvestmentIntent` with per-field confidence; low confidence/missing → LangGraph clarification interrupt.
3. Hybrid retrieval of commentary/policy with full provenance.
4. Commentary agent → cited `CommentarySignal`.
5. **Deterministic** staleness checker (never an LLM).
6. Decision agent → non-executable `DraftPlan` (tilts/intents and rationale, **no final weights**).
7. **Deterministic** allocator → `AllocationPlan`; deterministic guardrails → `GuardrailReport`.
8. Critic agent → `CritiqueReport`; a failed critical check blocks the review path (bounded retry, §5 D5).
9. Review composer → review packet; LangGraph interrupt for approve / edit / reject. Edits re-enter at the allocator (step 7), so guardrails and critic re-run.
10. Execution gateway re-reads authoritative state and policy, verifies approval + guardrails, applies idempotency key. **Paper mode only; broker writes disabled by default.**
11. Append-only audit events. A cached value is never authoritative for the final execution check.

## 4. Agent responsibilities (hard limits)

| Component | Runtime | Must not |
|---|---|---|
| Intent | ADK + A2A | Invent missing preferences |
| Retrieval | Service (optionally agent-wrapped) | Strip provenance; bypass scope filters |
| Commentary | ADK + A2A | Allocate; assert uncited facts |
| Decision | ADK + A2A | Compute/authorize final weights; bypass guardrails |
| Critic | ADK + A2A | Approve an order |
| Review composer | ADK + A2A | Alter deterministic results |
| Clarifier / human review | LangGraph interrupt | Auto-approve |
| Staleness checker | Pure Python | Delegate freshness to an LLM |
| Allocator + guardrails | Pure Python | Accept LLM-computed weights as truth |
| Execution gateway | Python + MCP | Submit without current checks + approval |

## 5. Binding decisions (changed only by an ADR)

Detail: D1–D5 in `01-workflow-and-agents.md`, D6 in `04-skills-and-prompts.md`, D7 in `05-evaluation.md` and `10-repository-layout.md`.


- **D1 Operator identity.** The initial phase is single-operator with no OIDC. `HumanApproval.reviewer` and audit `actor` carry a configured `OPERATOR_ID` (setting). It is *attribution, not authentication*. Never fabricate per-user identities.
- **D2 Scope stub.** Every retrieval, cache and MCP call accepts a `DataScope` (`tenant_id`, `portfolio_id`, `access_class`) defaulting to one local scope. Filters and cache keys use it from day one; real enforcement arrives in the deferred auth phase.
- **D3 LLM data handling.** Until ADR-0004 is Accepted, only **synthetic or anonymised** transcripts/portfolios may be sent to any external LLM, embedding or reranker provider. No raw PII, account IDs or real holdings.
- **D4 No agent-to-agent calls.** Specialist agents are leaf services. Any exception requires an ADR and an explicit A2A contract.
- **D5 Critic loop.** Critical finding ⇒ at most `MAX_CRITIC_REVISIONS` (default 2) decision→allocator→guardrails→critic revisions; if still critical, the run ends `BLOCKED`: operator may reject or edit inputs and start a new run, but cannot approve it. Non-critical findings appear as warnings in the review packet.
- **D6 Prompt layout.** `prompts/agents/<agent>/`, `prompts/shared/`, `prompts/retrieval/`. No prompt strings in Python.
- **D7 Evals vs tests.** Root `evals/` = datasets, evaluators, eval-suite tests, reports. `src/portfolio_platform/evals/` = reusable eval library. Root `tests/` = ordinary software tests. See `docs/architecture/10-repository-layout.md`.

## 6. Repository conventions

- Business logic in services/packages, never in route handlers. External I/O behind adapters. Async I/O for network/DB/Redis.
- `Decimal` for money and percentages; never binary float for financial maths. Deterministic rules are pure and unit-testable.
- Prompts live in `prompts/` as `.prompty`; render with Prompty `load`/`prepare`, adapt into ADK. Prompts never define allocation, freshness, policy, authorization or execution rules.
- Two skill systems — keep separate: ADK runtime skills (`src/portfolio_platform/agents/<agent>/skills/`) vs Claude Code skills (`.claude/skills/`).
- Contracts: one module per contract under `src/portfolio_platform/contracts/`, each with `schema_version` and `run_id` where applicable.
- No new infrastructure dependency without an ADR and a measured need. Pin versions. Each infrastructure component has an ADR: PostgreSQL (no pgvector), FAISS local-only and OpenTelemetry in ADR-0007; S3 Vectors in ADR-0005; Redis in ADR-0008 (decided at M12); Phoenix in ADR-0009 (decided at M11). Bring each service up only at the milestone that needs it (`09-build-order.md`).
- Vector stores: `VectorStore` protocol + explicit capability model. FAISS is local-only and in-memory; S3 Vectors is the AWS backend. Never use pgvector. Never silently fall back from AWS to FAISS in integration tests.
- Caching: Redis only for safe, scope-keyed reads. Never cache approvals, execution authorization, final guardrail decisions, broker writes or replayable personalized plans.

## 7. Security baseline (always on, even in the private phase)

- **No public endpoint.** FastAPI, ADK, A2A and MCP stay on loopback/private networking. Compose host ports bind `127.0.0.1`.
- Broker writes disabled (`ENABLE_BROKER_WRITES=false`, `TRADING_MODE=paper`). Read-only MCP separate from broker MCP.
- Secrets never in source, logs, traces or prompts. Allowlisted span attributes; bounded metric labels; redact transcripts, names, account IDs, holdings.
- Audit events are append-only and secret-free.
- Private networking is not authorization. Do not expose anything until `docs/architecture/07-security-and-deployment.md` §Deferred auth is implemented and independently reviewed.

## 8. Required contracts (in `contracts/`)

`InvestmentIntent`, `CommentarySignal`, `DraftPlan` (non-executable), `AllocationPlan`, `CritiqueReport`, `GuardrailReport`, `HumanApproval`, `ExecutionRequest`/`ExecutionResult`, plus `DataScope` and the RAG source/document/chunk schemas. Fields: `schema_version`, `run_id`/correlation ID.

## 9. Definition of done

- Typed contract + schema version added/updated.
- Private-deployment boundary intact.
- Deterministic controls tested independently of LLM behaviour (pytest + Hypothesis).
- Golden/adversarial/regression eval cases updated when behaviour or retrieval changes.
- Tracing carries correlation IDs and redacts sensitive content.
- Failure paths fail closed and are tested.
- Docs, config, migrations, and (if architectural) an ADR included.

## 10. Build order

Phase 0 (spikes, ADRs, CI scaffold) → M1 RAG prerequisites → local RAG → AWS backend → S3 adapter → RAG evaluation → persistence → deterministic services → MCP/audit → ADK agents + A2A → LangGraph → eval/observability → caching → paper execution → deferred auth. **Full ordering and dependencies: `docs/architecture/09-build-order.md`.** RAG is the first product milestone; do not start agents before it is evaluated.

## 11. Docs index (read on demand)

| Working on… | Read |
|---|---|
| Workflow, agents, contracts, decisions D1–D5 | `docs/architecture/01-workflow-and-agents.md` |
| RAG, vector stores, embeddings, retrieval, RAG tests | `docs/architecture/02-rag.md` |
| Redis / prompt / KV caching | `docs/architecture/03-caching.md` |
| Prompty, ADK runtime skills, Claude Code skills | `docs/architecture/04-skills-and-prompts.md` |
| Evals, golden datasets, financial-control tests | `docs/architecture/05-evaluation.md` |
| OTel, Phoenix, metrics, telemetry privacy | `docs/architecture/06-observability.md` |
| Private deployment, secrets, deferred auth | `docs/architecture/07-security-and-deployment.md` |
| AU/IN compliance baseline | `docs/architecture/08-compliance-au-in.md` |
| Milestone order and exit criteria | `docs/architecture/09-build-order.md` |
| Directory layout and conventions | `docs/architecture/10-repository-layout.md` |
| Unverified assumptions / pre-build spikes | `docs/phase0-spikes.md` |
| Decisions (ADRs) | `docs/decisions/` |
| Feature designs, sprint plans | `docs/designs/SITEMAP.md` |

## 12. Design process (EGM)

Design-first using the Elephant-Goldfish Model plugin (`/egm:*`).

- **One design doc per feature**, in `docs/designs/sprint-NN_YYYY-MM-DD/<feature>.md`.
  - Sprints are two weeks long; Sprint 01 starts 2026-12-24.
  - Every design is indexed in `docs/designs/SITEMAP.md`.
  - Templates are in `docs/designs/_templates/`.
- **Required sections:** each design includes the `Project:` sections (milestone and ADR dependencies, binding-decision compliance, contracts, Definition of Done). Reviewers check the design against §2, §5, §6 and §7 of this file.
- **No implementation before approval:** a design must be Approved (EGM review + PR) before implementation, and only once the ADRs it depends on are Accepted. Small fixes may use `/egm:egm-lite` or skip design.
- **Artifacts:**
  - EGM artifact directory: .dev/docs
  - Drafts and intermediate reports go there and are git-ignored.
  - The final review report is committed under `docs/designs/sprint-NN_…/reviews/<feature>/`.

## 13. Unverified assumptions (do not rely on until the spike's ADR is Accepted)

Prompty v2 `load`/`prepare` → ADK mapping (Spike 1, ADR-0001); ADK `SkillToolset` support in the pinned version (Spike 2, ADR-0002); A2A 1.x client from LangGraph (Spike 3, ADR-0003); S3 Vectors `ENHANCED` index and hybrid-query behaviour and limits (Spike 4, ADR-0005); embedding model choice, Voyage `voyage-finance-2` vs a general baseline (Spike 5, ADR-0006). Open decision, not a spike: approved model providers and data handling (ADR-0004, governs D3). See `docs/phase0-spikes.md`.
