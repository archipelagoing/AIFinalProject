# Dev 3 Gate 5–6 Todo Grading Rubric

This rubric grades the Gate 5 and Gate 6 Dev 3 sections in [`g34d3todo.md`](g34d3todo.md) against the authoritative ticketing file [`planning/developers/1.Dev3_README.md`](../planning/developers/1.Dev3_README.md) and [`COMPASS_ENGINEERING_PLAN.md`](../COMPASS_ENGINEERING_PLAN.md).

## Scope being graded

The original Dev 3 ticket set is:

### Gate 5 — Release Candidate

- `CMP-1126-D3-01` — Final paired model benchmark
- `CMP-1126-D3-02` — Usability pilot
- `CMP-1126-D3-03` — Privacy/offline network test
- `CMP-1126-D3-04` — Failure repair and regression
- `CMP-1126-D3-05` — SLM explanation UI improvement

### Gate 6 — Robustness Review

- `CMP-1128-D3-01` — Model ablation and uncertainty
- `CMP-1128-D3-02` — Stretch: smarter follow-up suggestions
- `CMP-1128-D3-03` — Model release hardening

## Scoring rubric

| Criterion | Weight | Full-credit standard |
|---|---:|---|
| Ticket coverage | 25 | All 8 original tickets appear exactly once. |
| Ticket identity and gate assignment | 20 | IDs, titles, and Gate 5/Gate 6 assignments match the original file. |
| Scope and acceptance fidelity | 25 | Tasks preserve the original implementation and acceptance criteria. |
| Evidence and Notes sections | 15 | Every ticket has Notes plus required PR/test/JSON/screenshot/reviewer evidence. |
| Robustness, privacy, and release safeguards | 10 | Offline, failure recovery, uncertainty, local-first, and no-fabrication requirements are explicit. |
| Stretch-scope clarity | 5 | Stretch tickets are clearly optional and cannot replace core release work. |
| **Total** | **100** |  |

## Grade bands

- **A (90–100):** Faithful Gate 5–6 execution rubric.
- **B (80–89):** Mostly faithful with minor omissions or labeling issues.
- **C (70–79):** Usable checklist with material corrections needed.
- **D (60–69):** Significant ticket, scope, or gate-assignment problems.
- **F (<60):** Not reliable for release planning.

## Current grading

### Ticket coverage — 25/25

All eight original Gate 5–6 Dev 3 tickets are represented in `g34d3todo.md`.

### Ticket identity and gate assignment — 14/20

The ticket IDs and titles are correct. However, the current todo labels the `CMP-1126` tickets as **Gate 4** and the `CMP-1128` tickets as **Gate 4 — Final Research and Release Hardening**. The authoritative file labels these as **Gate 5 — Release Candidate** and **Gate 6 — Robustness Review**.

### Scope and acceptance fidelity — 23/25

The checklist captures the intended benchmark, usability, privacy, regression, explanation UI, ablation, follow-up, and transition work. Two points are withheld because `CMP-1128-D3-03` is titled “Stretch: polished story transitions” in the todo, while the original Dev 3 ticket is **Model release hardening**.

### Evidence and Notes sections — 15/15

Each ticket has a Notes section and includes evidence-oriented tasks or limitations.

### Robustness, privacy, and release safeguards — 10/10

The checklist covers locked evaluation, offline behavior, privacy, failure recovery, uncertainty, local processing, accessibility, and no unsupported claims.

### Stretch-scope clarity — 5/5

Stretch work is explicitly marked optional and cannot block the core release path.

## Current score: 92/100 — A-

The Gate 5/Gate 6 headings and `CMP-1128-D3-03` title now match the authoritative planning file.

## Changes needed for 100

- Gate 5 is **Release Candidate** and Gate 6 is **Robustness Review**.
- `CMP-1128-D3-03` is **Model release hardening** with freeze, offline recovery, adapter identity, error-handling, and recoverability criteria.
