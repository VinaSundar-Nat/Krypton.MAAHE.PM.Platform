# 01 — Workflow, agents and contracts

## Workflow

1. **Intake.** Accept voice/ASR transcript + confidence, portfolio/holdings/risk limits, commentary feed. ASR itself is out of scope: the platform receives transcripts.
2. **Run creation.** LangGraph creates a run with a correlation ID and stores the minimum approved portfolio/source context. Single-operator phase: no OIDC or multi-tenant identity; carry `DataScope` fields (D2) and the configured `OPERATOR_ID` (D1).
3. **Intent.** Intent agent → `InvestmentIntent` with per-field confidence. Low confidence or missing required values → LangGraph clarification interrupt.
4. **Retrieval.** Hybrid retrieval of commentary and policy context. Every passage keeps source ID, source URI, published-at, ingested-at and ticker/entity metadata.
5. **Commentary.** Commentary agent → `CommentarySignal` (thesis, stance, risks, catalysts, as-of date, citations).
6. **Staleness.** Deterministic freshness policy and time decay. An LLM never decides freshness.
7. **Decision.** Decision agent → `DraftPlan`: proposed tilts/intents and rationale. **It emits no final weights** (avoids anchoring the allocator and keeps the draft explicitly non-executable).
8. **Allocation + guardrails.** Deterministic allocator → `AllocationPlan`. Guardrails enforce position caps, sector caps, cash floor, turnover, eligibility and portfolio-specific rules → `GuardrailReport`.
9. **Critic.** Critic agent checks claims against retrieved sources → `CritiqueReport`. See *Critic loop*.
10. **Review.** Review composer builds the packet. LangGraph pauses for approve / edit / reject. Edits re-enter at step 8.
11. **Execution.** Gateway re-reads current portfolio/market/policy state, verifies approval and guardrails, applies an idempotency key. Paper mode only; broker writes disabled by default.
12. **Audit.** Append events at every material step. Cached values are never authoritative for the final execution check.

## Critic loop (binding, decision D5)

- Severity levels: `critical`, `warning`, `info`.
- Any `critical` finding triggers a revision: back to the Decision agent with the findings, then allocator, guardrails, critic again.
- Maximum `MAX_CRITIC_REVISIONS` revisions (default **2**, configurable, recorded in the run).
- If a critical finding persists, the run ends in status `BLOCKED`. The operator may reject, or correct inputs and start a **new** run. A `BLOCKED` run can never be approved or executed.
- `warning`/`info` findings never block; they are shown in the review packet.
- Every revision, its findings and the revision count are audit events.

## Agent responsibilities

| Agent / service | Runtime | Responsibility | Must not do |
|---|---|---|---|
| Intent | ADK + A2A | Transcript → preferences; field confidence; missing slots | Invent missing preferences |
| Retrieval | Retrieval service (optionally agent-wrapped) | Hybrid search, filters, reranking, provenance | Remove provenance or bypass scope filters |
| Commentary | ADK + A2A | Thesis, stance, risks, catalysts, citations per ticker | Allocate; claim uncited facts |
| Decision | ADK + A2A | Draft tilts and rationale | Compute final weights; bypass guardrails |
| Critic | ADK + A2A | Verify rationale against sources | Approve an order |
| Review composer | ADK + A2A | Explain plan, warnings, audit context | Alter deterministic results |
| Clarifier / human review | LangGraph interrupt | Confirmation, edit, approve, reject | Auto-approve |
| Staleness checker | Pure Python | Freshness windows and time decay | Delegate to an LLM |
| Allocator + guardrails | Pure Python | Weights; caps/floors/turnover | Accept LLM weights as truth |
| Execution gateway | Python + MCP | Paper-first execution after approvals | Submit without current checks + approval |

## Agent-to-agent rule (decision D4)

Agents are leaf services. They do not call each other. LangGraph passes one agent's validated contract output to the next. An exception needs an ADR, an explicit A2A contract and a LangGraph-visible trace. This removes the previous tension between "LangGraph is the only orchestrator" and "A2A collaboration allowed".

## Resolved single-operator decisions

- **D1 `OPERATOR_ID`.** Setting, default `local-operator`. Written to `HumanApproval.reviewer` and audit `actor`. Documented as unauthenticated attribution. Replaced by real identity in the auth phase.
- **D2 `DataScope`.**
  ```python
  class DataScope(BaseModel):
      schema_version: str
      tenant_id: str = "local"
      portfolio_id: str = "default"
      access_class: str = "internal"
  ```
  Required parameter on retrieval, cache-key construction and MCP tool inputs. Single local value now; enforcement later.
- **D3 LLM data handling.** Until ADR-0004 is Accepted, only synthetic/anonymised data may reach external model providers.

## Other binding decisions

- **D6 Prompt layout** — see `04-skills-and-prompts.md`.
- **D7 Evals vs tests** — see `05-evaluation.md` and `10-repository-layout.md`.

## Contracts

One module per contract in `src/portfolio_platform/contracts/`, each with `schema_version` and `run_id` where applicable.

- `InvestmentIntent` — preference values, per-field confidence, clarification requirements.
- `CommentarySignal` — ticker, thesis, stance, risks, catalysts, source IDs, temporal fields.
- `DraftPlan` — proposed intents/tilts and rationale; explicitly non-executable.
- `AllocationPlan` — deterministic target weights, policy version.
- `CritiqueReport` — findings, severity, source references, pass/block status, revision count.
- `GuardrailReport` — evaluated limits, values, violations.
- `HumanApproval` — decision, `reviewer` (operator ID), edits, timestamp, immutable approval ID.
- `ExecutionRequest` / `ExecutionResult` — environment, idempotency key, broker response references.
- `DataScope`; RAG `SourceDocument`, `Chunk`, `RetrievalResult` (see `02-rag.md`).

Contract versioning: semantic `schema_version`; breaking change = new major + migration note + contract tests updated. A2A Agent Cards reference contract versions.
