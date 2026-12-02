# Portfolio Agent Platform

Modular Python monorepo for a human-supervised portfolio research and allocation workflow. **Decision support only** — no live trading.

> **Status: Phase 0 (M0).** The code scaffold is in place: target layout, `uv` project with pinned dependency groups, typed settings stub and offline CI. No product code yet. Verification spikes and ADRs are M0 work in progress; see [09-build-order](docs/architecture/09-build-order.md).

> Contributors and Claude Code: read [`CLAUDE.md`](CLAUDE.md) first. Detailed design lives in [`docs/architecture/`](docs/architecture/).

## Architecture at a glance

| Concern | Choice | Verification |
|---|---|---|
| Workflow orchestration | **LangGraph** (only orchestrator) + PostgreSQL checkpointer | A2A adapter: Spike 3 / ADR-0003 |
| Specialist agents | **Google ADK** services exposed via **A2A** | `SkillToolset`: Spike 2 / ADR-0002 |
| Tools | **MCP** servers, one scope/identity each | — |
| Prompts | **Prompty** `.prompty` assets in `prompts/` (ADK executes) | Spike 1 / ADR-0001 |
| Vector store | **Amazon S3 Vectors** (AWS, `ENHANCED` index, native hybrid) / **FAISS** in-memory (local only) | Spike 4 / ADR-0005 |
| Embeddings | Voyage `voyage-finance-2` vs general-purpose baseline | Spike 5 / ADR-0006 |
| Model providers / data handling | Synthetic or anonymised data only until accepted | ADR-0004 (decision) |
| Relational | PostgreSQL (no pgvector) | ADR-0007 |
| Local vector index | FAISS in-memory, dev/tests only | ADR-0007 |
| Cache | Redis, scope-keyed, safe reads only | ADR-0008 (decide at M12) |
| Evaluation | ADK Evaluation, Ragas, LangGraph + pytest, Hypothesis, custom finance evaluators | — |
| Observability | OpenTelemetry (ADR-0007) → Arize Phoenix; optional Prometheus/Grafana | ADR-0009 (decide at M11) |

Rows with an ADR are **not settled** until that ADR is Accepted ([ADRs](docs/decisions/README.md), [phase0-spikes](docs/phase0-spikes.md)).

**Deployment boundary:** private/local only. No public endpoint. End-user auth/authorization is a deferred final phase; human approval, guardrails, fail-closed checks, redaction and audit are **not** deferred.

## Quickstart (planned — works once the M0 scaffold lands)

Requirements: Python 3.12+, `uv`, Docker + Compose.

```bash
cp .env.example .env
uv sync --all-groups
docker compose up -d
uv run pytest -m "not aws_integration and not eval"
```

- The default test run is offline: `aws_integration` (live AWS) and `eval` (model-calling) suites are opt-in.
- Services by milestone: PostgreSQL from M1, Phoenix from M11, Redis from M12. Start only what the current milestone needs.
- Phoenix UI: http://localhost:6006 · PostgreSQL: `localhost:5432` · Redis: `localhost:6379` (all bound to `127.0.0.1`).
- Safe defaults: `VECTOR_STORE_BACKEND=faiss`, `TRADING_MODE=paper`, `ENABLE_BROKER_WRITES=false`, `OPERATOR_ID=local-operator`. Do not change these to connect a live brokerage.
- Live S3 Vectors tests are opt-in: set `VECTOR_STORE_BACKEND=s3vectors`, a region, bucket and index, and use a development AWS profile.

## How we build: design-first with EGM

Every feature is designed before it's built, using Google's [Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model). An agent with full project context drafts a design document, and fresh agents with no prior context review it. A human then approves it in a PR before any code is written. Designs are grouped in two-week sprint folders and indexed in [`docs/designs/SITEMAP.md`](docs/designs/SITEMAP.md). Workflow, conventions and setup: [`docs/egm-process.md`](docs/egm-process.md).

## Documentation map

| Topic | Doc |
|---|---|
| Workflow, agents, contracts, decisions D1–D5 | [01-workflow-and-agents](docs/architecture/01-workflow-and-agents.md) |
| RAG and vector stores | [02-rag](docs/architecture/02-rag.md) |
| Caching | [03-caching](docs/architecture/03-caching.md) |
| Prompty and skills (D6) | [04-skills-and-prompts](docs/architecture/04-skills-and-prompts.md) |
| Evaluation strategy (D7) | [05-evaluation](docs/architecture/05-evaluation.md) |
| Observability | [06-observability](docs/architecture/06-observability.md) |
| Security, deployment, deferred auth | [07-security-and-deployment](docs/architecture/07-security-and-deployment.md) |
| Australia / India compliance baseline | [08-compliance-au-in](docs/architecture/08-compliance-au-in.md) |
| Milestones and build order | [09-build-order](docs/architecture/09-build-order.md) |
| Repository layout | [10-repository-layout](docs/architecture/10-repository-layout.md) |
| Phase 0 spikes | [phase0-spikes](docs/phase0-spikes.md) |
| ADRs | [docs/decisions](docs/decisions/README.md) |
| EGM design process and setup | [egm-process](docs/egm-process.md) |
| Feature designs and sprint plans | [docs/designs/SITEMAP.md](docs/designs/SITEMAP.md) |

## Status and scope

An architecture specification for a starter platform, not a production trading system. Provider credentials, real market data, formal risk policy, deployment policy and any live broker integration require independent review. Nothing here establishes regulatory compliance.
