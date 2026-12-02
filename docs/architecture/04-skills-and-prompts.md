# 04 — Skills and prompts

## Two skill systems (never conflate)

| | ADK runtime skills | Claude Code project skills |
|---|---|---|
| Location | `src/portfolio_platform/agents/<agent>/skills/`, shared in `agents/shared/skills/` | `.claude/skills/<name>/SKILL.md` |
| Purpose | Reusable procedures/context an ADK agent loads on demand | Repeatable development workflows for Claude Code |
| Activation | Explicit via ADK `SkillToolset` (a folder alone is not active) | Claude Code loads by description match |
| Production? | Yes (agent capability) | **No** — developer tooling only |

Runtime skill = self-contained directory with `SKILL.md` (frontmatter `name` equals directory name, concise `description`) and optional `references/`, `assets/`, `scripts/`. **Verify the pinned ADK supports `SkillToolset` first (Spike 2).**

Use skills for procedures and domain guidance; MCP for controlled tool access; deterministic Python for calculations, freshness, policy, authorization and execution. A skill may explain *when* to call a deterministic service but must never replace it. Risk limits, cash floors, caps and broker-approval rules live in versioned code/config with tests, not skill prose.

Runtime skill examples: `preference-extraction`, `commentary-analysis`, `catalyst-risk-extraction`, `allocation-rationale`, `evidence-verification`, `review-summary`, plus shared `citation-grounding`, `source-provenance`.

Claude Code skills (this repo): `architecture-review`, `add-adk-agent`, `add-mcp-server`, `add-evaluation`, `observability-review`.

## Prompty (prompt assets)

- Author `.prompty` files: YAML frontmatter (name, description, version, tags, typed inputs/outputs) + Markdown body with Jinja2 and role markers (`system:`, `user:`, `assistant:`).
- Layout (decision D6):
  ```text
  prompts/
    README.md
    shared/ {citation-grounding.prompty, financial-safety-boundaries.prompty}
    agents/<agent>/*.prompty        # intent, commentary, decision, critic, review_composer
    retrieval/rewrite-commentary-query.prompty
  ```
- Load/render with Prompty Python `load`/`prepare`; a small tested adapter maps rendered messages into ADK. **Do not use Prompty `run`/`invoke`** by default (second model-execution path). Validate the mapping in Spike 1 first. Pin a compatible Prompty v2 package with the Jinja2 extra; omit model-provider extras.
- Model selection, credentials, ADK tools and permissions live in ADK/app config, not prompts.
- Missing required template variables must fail fast. Prompt inputs are rendering parameters, not replacements for Pydantic contracts.
- Never commit secrets, PII, raw holdings or confidential source text in prompts.
- Prompt changes are application changes: PR review; record `prompt_name`, `prompt_version`, content hash in traces and eval results; rerun the owning agent's golden/adversarial/regression suites.
- Prompts may say when to call a deterministic service but never define allocation, freshness, policy, authorization or execution rules.
- Evaluation datasets stay in `evals/datasets/`, never under `prompts/`.
