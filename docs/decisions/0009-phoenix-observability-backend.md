# 0009 — Arize Phoenix as the AI-observability backend

- Status: Proposed (to be decided at M11)
- Date: 2026-12-02
- Owners:

## Context
OpenTelemetry is the instrumentation standard (ADR-0007), and the backend is a separate choice. `06-observability.md` plans Arize Phoenix as the OTLP destination for traces, LLM spans, tool calls and retrieval context. Observability is milestone M11. Because the app only talks OTel, this decision is easy to reverse.

## Decision
_To be completed at M11._

The draft position is Phoenix, self-hosted and bound to `127.0.0.1`, receiving data by direct SDK export in local dev. An optional OTel Collector would sit in front of it in shared environments, handling redaction, batching and routing. Prometheus/Grafana would be optional, for infrastructure metrics only.

## Alternatives considered
_Assess at M11, for example:_
- _Langfuse;_
- _a generic OTel backend (Jaeger or Tempo, with Grafana);_
- _a managed vendor APM._

_Criteria:_
- _LLM-span and retrieval views;_
- _whether it can be self-hosted (for data handling under D3 and ADR-0004);_
- _retention and access controls;_
- _cost._

## Consequences (including tests, evals, telemetry and compliance impact)
_TBD. At minimum:_
- _redaction is verified before export (`06-observability.md` Privacy);_
- _Phoenix is not used as the evaluation pipeline (`05-evaluation.md`);_
- _telemetry retention is set to meet `08-compliance-au-in.md`._

## Verification (evidence, versions pinned)
_Phoenix and OTel exporter versions pinned; a redaction test against exported spans._
