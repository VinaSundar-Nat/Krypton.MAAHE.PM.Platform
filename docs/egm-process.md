# Design process: Elephant-Goldfish Model (EGM)

Implementation follows Google's [Elephant-Goldfish Model](https://github.com/google/elephant-goldfish-model). An "Elephant" agent with full project context drafts a design document. Fresh "Goldfish" subagents, which have no prior context, then review it. If a reviewer with no background can't follow the design, the design isn't ready to build.

## Per feature

1. **Draft:** `/egm:egm-draft` fills the feature's design doc section by section, with approval gates. `/egm:egm-brainstorm` is an optional step before it.
2. **Review:** `/egm:egm-review <design>` runs the Goldfish review: zoom-out, comprehension check, critic, and implementation-readiness.
3. **Approve:** a human reviews the design in a PR, and its status becomes Approved.
4. **Implement:** build from the approved design's implementation plan.
5. **Check for drift:** `/egm:egm-drift-report docs/designs/` compares the designs with the code, ideally weekly.

## Conventions

- **Location:** one design doc per feature, in two-week sprint folders: `docs/designs/sprint-NN_YYYY-MM-DD/<feature>.md`. Sprint 01 starts 2026-12-24.
- **Index and templates:** every design is listed in [`designs/SITEMAP.md`](designs/SITEMAP.md). Templates live in [`designs/_templates/`](designs/_templates/).
- **Project sections:** on top of the EGM template, each design records:
  - its milestone and ADR dependencies;
  - how it complies with the binding decisions in `CLAUDE.md`;
  - the contracts it adds or changes;
  - the Definition of Done checklist.
- **When to build:** nothing is implemented before its design is Approved, and not until the ADRs it depends on are Accepted. Small fixes may use `/egm:egm-lite`.
- **Drafts and reports:**
  - EGM drafts and intermediate reports go to `.dev/docs/`, which git ignores.
  - The final review report is committed under `docs/designs/sprint-NN_…/reviews/<feature>/`.

## Setup (Claude Code)

Run these in a terminal, then start a new session:

```bash
claude plugin marketplace add google/elephant-goldfish-model
claude plugin install egm@egm
```

Install the whole plugin, not individual skills: the skills load the plugin's `agents/` and `resources/` folders at run time.

EGM is published by Google but isn't an officially supported Google product.
