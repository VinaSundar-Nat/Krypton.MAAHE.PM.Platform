# 07 — Security, private deployment and deferred auth

## Initial private deployment

- **No public endpoint.** FastAPI, ADK services, A2A endpoints and MCP servers are not exposed to the internet: loopback or private Docker/VPC networking only; no public ingress, DNS or internet-facing load balancer. Compose host-port mappings bind `127.0.0.1`.
- Broker write tools disabled by default; read-only MCP separate from broker MCP. No live broker in the initial phase.
- Secrets out of source control, logs, traces and prompts. Local env/secret files for dev only; managed secret store when deployed.
- Least-privilege infra permissions, input validation, allowlisted tools, dependency pinning, secure defaults.
- Audit events append-only, secret-free; preserve auditability for material decisions, approvals, execution attempts.
- Single-operator local trust model. Private networking alone is **not** authorization for any future multi-user or public deployment.

## Mandatory even before auth (not deferred)

Human approval · deterministic guardrails · fail-closed execution checks · idempotency · current-state recheck · private networking · secret handling · telemetry redaction · append-only audit. These are workflow safety controls, not end-user authentication.

## Single-operator interim controls

- `OPERATOR_ID` attribution (D1), `DataScope` stub (D2), and LLM-provider data restriction until ADR-0004 (D3).

## Deferred authentication and authorization (final phase)

`src/portfolio_platform/auth/` is reserved; it must not block the RAG milestone. **Before** multi-user/tenant access, a shared environment or any public endpoint, implement and test:

- End-user OIDC/OAuth2 and JWT validation (signature, issuer, audience, expiry, key rotation/JWKS).
- RBAC/ABAC with user/tenant/portfolio checks at every API, agent, retrieval and MCP boundary.
- Service identities and service-to-service authentication for LangGraph, ADK/A2A and MCP (workload identity and/or mTLS). Full service identity is part of this phase (until then, A2A/MCP are private/local).
- Row-level security or equivalent DB isolation; scope-keyed caches and invalidation.
- Auditable consent, access, retention and deletion controls per jurisdiction and contract.

Do not expose a public endpoint until this phase is implemented and independently reviewed.
