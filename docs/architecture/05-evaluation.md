# 05 — Evaluation (test the application, not train a model)

Existing foundation models are used via provider APIs. Datasets are **test datasets, not training or fine-tuning data**; running an evaluation never updates weights.

## Datasets (`evals/datasets/`)

- **golden/** — reviewed expected behaviour: `intent/`, `commentary/`, `decision/`, `critic/`, `review_composer/`, `rag/`, `multi_agent_workflows/`.
- **adversarial/** — `prompt_injection/`, `incorrect_sources/`, `conflicting_preferences/`.
- **regression/** — previously failing cases, kept permanently.

Cases define expected fields, required checks, prohibited behaviours and scoring criteria; they need not prescribe exact wording. Use synthetic/anonymised scenarios; use only licensed commentary. Keep dataset versions stable so model/prompt/tool/retrieval changes compare fairly (record dataset, corpus, model, prompt, index and evaluator versions).

## Responsibilities

| Area | Approach | Checks |
|---|---|---|
| Individual ADK agents | Google ADK Evaluation | Response quality, tool selection/use, trajectory, goal completion, safety |
| RAG | Ragas + deterministic retrieval checks | Relevance, context precision/recall, faithfulness, groundedness (FAISS fast; S3 authoritative) |
| LangGraph workflows | LangGraph harness + pytest | Routing, transitions, retries, checkpoint/resume, interrupts, human-review and `BLOCKED` paths |
| Financial controls | pytest + Hypothesis + deterministic evaluators | Allocation arithmetic, caps, cash floor, turnover, approval and execution-authorization invariants |
| Finance-specific AI behaviour | Custom evaluators + human-reviewed references | Freshness, citation validity, ticker/entity correctness, unsupported claims, policy adherence |
| Trace/debug | Phoenix + OTel | Inspect traces and experiments; **not** a substitute for the suites above |

Ragas is not the sole agent-evaluation framework. LLM-as-judge may assess language quality and grounding, is calibrated against human labels, and **never** decides allocation validity, limit breaches or order authorization.

## Where things live (decision D7)

- `evals/` (root): datasets, evaluators (`rag/`, `agents/`, `workflows/`, `finance/`), eval-suite tests (`evals/tests/`: agent, workflow, rag, regression), `reports/`.
- `src/portfolio_platform/evals/`: reusable library only — schemas, dataset loader, adapters (ADK, Ragas, LangGraph, Phoenix), runners, reporting.
- `tests/`: ordinary software tests (`unit/`, `integration/`, `contract/`, `e2e/`) that run without model calls by default.

## Scope of evaluation

Evaluate the whole configured system: model/version + prompt + tools + RAG corpus/retrieval config + orchestration + deterministic controls. Re-run relevant suites when any changes. Select models per agent on quality, safety, latency, cost, data-handling terms — not on a generic claim of "financial compliance".

Compliance is three separate areas: (1) provider/contract controls (data use, retention, privacy, security, region); (2) application obligations (regulation, approved sources, disclosures, suitability/authorization, auditability); (3) AI behaviour (hallucination resistance, provenance, freshness, citation accuracy, refusal/escalation).

CI gates use reviewed versioned datasets (introduced at milestone M11; scaffold exists from Phase 0).
