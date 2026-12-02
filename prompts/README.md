# Prompts (Prompty assets)

Prompt assets for the ADK agents, in `.prompty` format (decision D6). ADK owns model invocation:
render with Prompty `load`/`prepare` and adapt into ADK; never call Prompty `run`/`invoke`.
The mapping is unverified until Spike 1 / ADR-0001 is Accepted.

```text
prompts/
  shared/      citation-grounding.prompty, financial-safety-boundaries.prompty
  agents/      intent/ commentary/ decision/ critic/ review_composer/
  retrieval/   rewrite-commentary-query.prompty
```

Rules (see `docs/architecture/04-skills-and-prompts.md`):

- No prompt strings in Python.
- Prompts never define allocation, freshness, policy, authorization or execution rules.
- No secrets, PII, raw holdings or confidential source text.
- Missing template variables fail fast.
- Prompt changes are application changes: record `prompt_name`, `prompt_version` and content hash; rerun the owning agent's evals.
- Eval datasets live in `evals/datasets/`, never here.
