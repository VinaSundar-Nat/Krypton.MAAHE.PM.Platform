# 10 — Repository layout and conventions

```text
portfolio-agent-monorepo/
├── CLAUDE.md  README.md  pyproject.toml  docker-compose.yml  Makefile  .env.example
├── .github/workflows/        # ci.yml (offline), aws-integration.yml (opt-in)
├── .claude/skills/           # Claude Code dev skills (5) — NOT runtime skills
├── prompts/                  # Prompty assets; ADK executes
│   ├── README.md  shared/  agents/{intent,commentary,decision,critic,review_composer}/  retrieval/
├── apps/api/main.py          # private entry point only; no public ingress
├── src/portfolio_platform/
│   ├── agents/{shared,intent,commentary,decision,critic,review_composer}/   # each with skills/
│   ├── orchestrator/         # graph.py, state.py, checkpointing.py, A2A_BOUNDARY.md
│   ├── contracts/            # one module per contract + versions; see below
│   ├── mcp/servers/{market_data,portfolio,commentary,policy,broker,audit}/
│   ├── rag/                  # see 02-rag.md
│   ├── cache/                # redis_cache.py, keys.py, policy.py
│   ├── guardrails/           # engine.py (deterministic allocator + controls)
│   ├── freshness/            # pure-Python staleness rules (pulled forward to M1)
│   ├── execution/            # gateway.py
│   ├── evals/                # reusable eval LIBRARY (schemas, loader, adapters, runners, reporting)
│   ├── observability/        # see 06-observability.md
│   ├── persistence/          # PostgreSQL sessions, repositories, checkpoint support
│   ├── settings.py           # typed settings (OPERATOR_ID, VECTOR_STORE_BACKEND, MAX_CRITIC_REVISIONS...)
│   └── auth/                 # reserved for deferred auth phase
├── evals/                    # datasets/, evaluators/, tests/, reports/
├── tests/                    # unit/, integration/, contract/, e2e/
├── infra/                    # docker/, aws/s3-vectors/, migrations/ (no pgvector)
└── docs/                     # architecture/, decisions/ (ADRs), phase0-spikes.md
```

## Contracts package (fixes "directory vs single file" ambiguity)

```text
src/portfolio_platform/contracts/
  __init__.py            # re-exports public contracts
  base.py                # VersionedContract: schema_version, run_id
  scope.py               # DataScope
  intent.py  commentary.py  plan.py  allocation.py
  critique.py  guardrail.py  approval.py  execution.py
  rag.py                 # SourceDocument, Chunk, RetrievalResult
```

## Test directories: who owns what

| Directory | Contains | Model calls? |
|---|---|---|
| `tests/` | Software tests: unit, integration, contract, e2e | No by default |
| `evals/tests/` | Eval-suite tests against datasets (agent, workflow, rag, regression) | Yes, where required |
| `evals/datasets,evaluators,reports/` | Data, scorers, outputs | n/a |
| `src/.../evals/` | Reusable eval infrastructure | n/a |

## Conventions

Business logic in packages, not route handlers; adapters for all external I/O; async I/O; `Decimal` for money; pure deterministic rules; no prompt strings in Python; add unit, integration, contract and e2e tests for changed flows; ADR before any new infrastructure dependency; pytest markers: `aws_integration` (opt-in), `eval` (model-calling).
