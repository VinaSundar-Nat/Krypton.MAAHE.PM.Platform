# 03 — Caching (three distinct caches)

1. **Redis application cache.** Async `redis-py`. Cache stable read-only retrieval results, embedding lookups and safe idempotent MCP reads. Keys include `DataScope` (tenant/portfolio/access class), query hash, retrieval version, embedding-model version and source-data revision. TTLs plus explicit invalidation. Never share portfolio-specific entries across scopes. Prefer exact keys over semantic caching for financial decisions.
2. **Provider prompt cache / inference KV cache.** Use provider-native prompt caching for stable system instructions and tool schemas; if self-hosting, the inference server's KV/prefix cache (e.g. vLLM Automatic Prefix Caching). The serving engine owns attention KV tensors — never store them in Redis.
3. **Never cache:** broker writes, approvals, execution authorization, final guardrail decisions, or a personalized draft plan replayable for a different user/portfolio. Before execution, re-read authoritative holdings, prices and policy.

**Safety.** Keep PII and sensitive financial records out of semantic response caches. If any user/portfolio context caching is approved: strict per-scope isolation, short TTLs, encryption at rest, auditable invalidation.

Layout: `cache/redis_cache.py` (adapter), `cache/keys.py` (scope-aware key construction), `cache/policy.py` (TTL, invalidation, safety). Introduced at build milestone M12, but keys must already take `DataScope` (D2).
