# 06 — Observability

- **OpenTelemetry** is the instrumentation standard (traces, metrics, structured logs) — not the UI or backend. Instrument LangGraph nodes, ADK runs, A2A client/server, MCP calls, embedding/retrieval/reranking, cache ops, guardrail checks, execution-gateway decisions. Propagate trace context across services; correlate with a non-sensitive run ID.
- **Arize Phoenix** is the AI-observability backend/UI (traces, LLM spans, tool calls, retrieval context, latency, datasets/experiments). Configure it as an OTLP destination in the exporter layer; keep the app portable to any OTel backend and business logic Phoenix-free.
- **OTel Collector:** optional locally, recommended in shared environments (batching, retry, filtering/redaction, routing). Direct SDK→Phoenix export stays available for local dev.
- **Prometheus/Grafana:** optional infrastructure metrics; complement, not replace, Phoenix.
- Evaluate retrieval and generation separately. Never use judge scores as the sole release approval for deterministic financial controls.

## Privacy

Redact ASR transcripts, names, account identifiers, holdings, sensitive prompts/responses and secrets from routine telemetry. Prefer allowlisted attributes: source/document IDs, model and prompt versions/hashes, token counts, latency, cache hit/miss, policy outcomes. No raw prompts, full portfolio payloads, secrets or user identifiers in metric labels. Apply access control, sampling and retention to telemetry.

## Package layout (thin adapters only; no business logic)

```text
src/portfolio_platform/observability/
  instrumentation/ {common, langgraph, adk, a2a, mcp, rag, cache, guardrails, execution}.py
  context/         {correlation, propagation}.py
  exporters/otel.py
  collectors/otel-collector.yaml
  metrics/         {instruments, prometheus}.py   # bounded-cardinality labels
  logging/         {config, redaction, filters}.py
  dashboards/grafana/
  runbooks/        {tracing.md, telemetry-privacy.md}
```

Instrumentation modules wrap OTel APIs; no second tracing abstraction. Phoenix is not the evaluation pipeline: `pytest` + Hypothesis, Ragas, golden datasets and custom evaluators stay in `evals/`; send run IDs and aggregates to observability where useful.
