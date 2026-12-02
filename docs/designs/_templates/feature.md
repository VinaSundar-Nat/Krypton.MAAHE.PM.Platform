- **Author:**
- **Status:** Draft <!-- Draft | Proposed | In Review | Approved -->
- **Date:** YYYY-MM-DD
- **Sprint:** sprint-NN_YYYY-MM-DD
- **Milestone:** MN (`docs/architecture/09-build-order.md`)

# [Feature Name]

<!--
EGM design doc. Sections follow the EGM egm-draft template.
The four "Project:" sections are additions required by CLAUDE.md.
Draft with /egm:egm-draft, review with /egm:egm-review <this file>.
-->

## Overview

## The Problem

## Goals

## Non-Goals

## Open Questions

## Project: Milestone and ADR dependencies

| ADR | Required status before this design is Approved | Current status |
|---|---|---|

## Project: Binding-decision compliance

| Decision | Applies? | How this design complies |
|---|---|---|
| D1 Operator identity | | |
| D2 `DataScope` | | |
| D3 Synthetic data only (until ADR-0004) | | |
| D4 No agent-to-agent calls | | |
| D5 Critic loop | | |
| D6 Prompt layout | | |
| D7 Evals vs tests | | |
| Fail closed (CLAUDE.md §2.8) | | |
| Security baseline (CLAUDE.md §7) | | |

## Project: Contracts

Contracts added or changed, `schema_version` change, and a migration note for any breaking change.

## Critical User Journeys (CUJs)

### CUJ 1: [Journey Title]
- **Given**
- **When**
- **Then**

## Technical Plan (Architecture)

## Alternatives Considered

### Alternative A: [Title]
- **Pros:**
- **Cons:**
- **Reason for Rejection:** Rejected by author: …

## Non-Functional Requirements

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `[File Path]` ([Create | Modify])
- **Type / Scope:**
- **Proposed Changes:**

### Verification Plan
- **Build:**
- **Unit Tests:**
- **Static Analysis & Linting:**
- **Test Coverage Requirement:**
- **E2E/Integration:**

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
