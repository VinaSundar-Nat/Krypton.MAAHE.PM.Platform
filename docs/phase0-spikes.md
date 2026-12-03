# Phase 0 — verification spikes

These items were assumed, not verified, in the original specification. Each spike is time-boxed, produces working code in `spikes/` (deleted or promoted afterwards) and ends in an ADR. **Nothing below may be relied on in production code until its ADR is Accepted.**

| # | Question | Method | Exit criteria | ADR |
|---|---|---|---|---|
| 1 | Does Prompty v2 `load`/`prepare` render messages that map cleanly into an ADK agent (system instruction + messages), with missing variables failing fast? | Render one `.prompty` from each layout location; adapter into a minimal ADK agent; confirm no use of `run`/`invoke` | Adapter + tests; hash/version capture works; failure on missing var | 0001 |
| 2 | Does the pinned ADK Python release support `SkillToolset` and filesystem skill loading (name must match directory)? | Load one skill, confirm explicit activation and on-demand loading | Supported version pinned, or fallback documented | 0002 |
| 3 | Can a LangGraph node call an ADK agent over A2A 1.x (Agent Card fetch, task contract) with typed Pydantic payloads and trace propagation? | Minimal graph → A2A client adapter → one ADK agent; checkpoint + resume across the call | Round trip works; Agent Card contract test; versions pinned | 0003 |
| 4 | Do S3 Vectors `ENHANCED` indexes, hybrid `queryVector` + `queryTexts`, filterable vs searchable metadata, chunk-text size limits, quotas and region availability work as specified? Does the pinned Boto3/Botocore include the `s3vectors` client? | Stubber test; dev bucket/index in `ap-southeast-2`; ingest sample corpus; run vector-only, text-only, hybrid, filtered queries | Behaviour and limits documented against current AWS docs; metadata design adjusted if limits differ | 0005 |
| 5 | Which embedding model wins on a small human-labelled financial relevance set (Voyage `voyage-finance-2` vs a general baseline, plus a current Voyage general-purpose model)? Is the standalone Voyage API (operated by MongoDB) still available for use with non-MongoDB stores? | Same dataset, same index config (1024-dim float32, cosine on S3 / inner product on FAISS, correct `input_type`), synthetic/licensed corpus only | Recall/precision/latency/cost table; vendor and API availability confirmed; recommendation | 0006 |

## Decisions that must be taken (not spikes)

- **ADR-0004 — approved LLM/embedding/reranker providers and transcript/portfolio data handling.** Until Accepted, only synthetic or anonymised data is allowed externally (D3). Owner: engineering + compliance.
- **Approved sample corpus:** who supplies it, licensing, and the retention rule.
- **Version pins:** record exact versions of ADK, A2A SDK, Prompty, LangGraph, Boto3/Botocore, `faiss-cpu`, Ragas in `pyproject.toml` and the ADRs.

- **ADR-0007 — baseline infrastructure stack** (PostgreSQL without pgvector, FAISS local-only, OpenTelemetry). Confirm the rationale and record version pins.

Exit gate for M0: all spikes concluded, ADR-0001…0007 Accepted (or explicitly rejected with a documented fallback). ADR-0008 (Redis) and ADR-0009 (Phoenix) are decided at M12 and M11.
