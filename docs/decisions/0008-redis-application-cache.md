# 0008 — Redis as the application cache

- Status: Proposed (to be decided at M12, with measurements)
- Date: 2026-12-02
- Owners:

## Context
`03-caching.md` plans a Redis cache for scope-keyed, safe, read-only results: retrieval results, embedding lookups and idempotent MCP reads. `CLAUDE.md` §6 requires a measured need before adding infrastructure. Caching is milestone M12, so the evidence won't exist until the workflow runs end to end.

From day one, regardless of this ADR, cache keys take `DataScope` (D2).

## Decision
_To be completed at M12. Record the latency and cost measurements that justify a cache, the hit rates expected, and whether Redis or no cache is chosen._

The draft position is Redis with async `redis-py`, used only for the safe reads listed in `03-caching.md`. The never-cache list applies: approvals, execution authorization, final guardrail decisions, broker writes and replayable personalized plans.

## Alternatives considered
- **No cache.** This stays the default if measurements show no material gain.
- **In-process cache (for example an LRU).** Simpler, but it isn't shared across services and loses everything on restart.
- **Valkey or another Redis-compatible store.** Assess licensing and managed-service availability at decision time.

## Consequences (including tests, evals, telemetry and compliance impact)
_TBD. At minimum:_
- _a test that enforces the never-cache list;_
- _scope isolation tests;_
- _cache hit/miss as an allowlisted telemetry attribute;_
- _no PII in cached values unless policy approves it (`03-caching.md` Safety)._

## Verification (evidence, versions pinned)
_Measurements, Redis and `redis-py` versions pinned._
