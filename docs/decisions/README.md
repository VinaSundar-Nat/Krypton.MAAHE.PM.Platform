# Architecture Decision Records

Format: `NNNN-title.md`, copied from `0000-template.md`. Statuses: Proposed · Accepted · Rejected · Superseded.
An ADR is required for any new infrastructure dependency, any change to a binding decision in `CLAUDE.md` §5, and each Phase 0 spike.

| ADR | Title | Status |
|---|---|---|
| 0001 | Prompty → ADK prompt rendering boundary | Proposed (Spike 1) |
| 0002 | ADK `SkillToolset` support and runtime skill loading | Proposed (Spike 2) |
| 0003 | LangGraph → ADK via A2A client adapter | Proposed (Spike 3) |
| 0004 | Approved model providers and sensitive-data handling | Proposed (decision, not a spike) |
| 0005 | S3 Vectors `ENHANCED` index, hybrid query and metadata design | Proposed (Spike 4) |
| 0006 | Embedding model selection | Proposed (Spike 5) |
| 0007 | Baseline infrastructure stack: PostgreSQL (no pgvector), FAISS local-only, OpenTelemetry | Proposed (decision, M0) |
| 0008 | Redis as the application cache | Proposed (decide at M12) |
| 0009 | Arize Phoenix as the AI-observability backend | Proposed (decide at M11) |
