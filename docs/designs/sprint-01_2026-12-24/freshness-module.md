- **Author:**
- **Status:** Draft
- **Date:** 2026-12-24
- **Sprint:** sprint-01_2026-12-24
- **Milestone:** M1 (`docs/architecture/09-build-order.md`)

# Freshness module (pure Python)

<!-- Seeded stub. Complete with /egm:egm-draft, then review with /egm:egm-review. -->

## Overview

Deterministic freshness rules: freshness windows, time decay and freshness classes. It lives in `src/portfolio_platform/freshness/` and is pure Python with no I/O. It was moved earlier into M1 because RAG annotates results with freshness (`09-build-order.md`). The full freshness policy follows in M7.

## The Problem

Commentary and policy sources go stale. CLAUDE.md §3 step 5 and §4 require a **deterministic** staleness checker; an LLM must never decide freshness. RAG in M2–M5 needs a freshness annotation on each retrieved chunk, based on its explicit timestamps.

## Goals

- Pure functions over explicit timestamps (`published_at`, `effective_at`, `expires_at`, `as_of`). No calls to the system clock inside the rules: `now` is passed in.
- Freshness classes, with windows configured per source type, as versioned config rather than prompt text.
- A time-decay weight that is deterministic and bounded.
- Fail closed: missing or invalid timestamps produce `stale` or `unknown`, never `fresh`.
- Hypothesis property tests: decay never increases with age, results stay within bounds, the same input always gives the same output, and missing data never yields `fresh`.

## Non-Goals

- Wiring into retrieval (M5) or the LangGraph staleness node (M10).
- The full M7 policy, which includes portfolio-specific rules.
- Any LLM involvement.

## Open Questions

- Decay function: exponential half-life per source type, or a step function? Write it into config.
- Should decay weights use `Decimal`, or are floats acceptable because they aren't financial maths? CLAUDE.md §6 says `Decimal` for money and percentages, so decide explicitly.
- Where does the freshness policy version live, and how is it recorded on results for audit (CLAUDE.md §2.7)?

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|
| None | — | — |

## Project: Binding-decision compliance

_To draft. Fail closed (§2.8), deterministic rules (§2.5, §6), audit versioning (§2.7) apply._

## Project: Contracts

_To draft: freshness fields come from `SourceDocument` and `Chunk` (rag-contracts). Does the output annotation need its own versioned type?_

## Critical User Journeys (CUJs)

## Technical Plan (Architecture)

## Alternatives Considered

## Non-Functional Requirements

## Detailed Implementation Plan

### Target Files to Create/Modify

### Verification Plan

## Project: Definition of Done (CLAUDE.md §9)

- [ ] Typed contract + schema version added/updated
- [ ] Private-deployment boundary intact
- [ ] Deterministic controls tested independently of LLM behaviour (pytest + Hypothesis)
- [ ] Golden/adversarial/regression eval cases updated (if behaviour or retrieval changed)
- [ ] Tracing carries correlation IDs and redacts sensitive content
- [ ] Failure paths fail closed and are tested
- [ ] Docs, config, migrations, and (if architectural) an ADR included

---
*Drafted with EGM*
