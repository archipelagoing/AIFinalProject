# Dev 3 Gate 3–4 Todo Grading Rubric

This rubric grades `dev3/g34d3todo.md` against the authoritative Dev 3 ticketing file:
[`planning/developers/1.Dev3_README.md`](../planning/developers/1.Dev3_README.md)
and the corresponding sections of [`COMPASS_ENGINEERING_PLAN.md`](../COMPASS_ENGINEERING_PLAN.md).

## Scope being graded

The original Dev 3 Gate 3–4 ticket set contains 16 tickets:

- Gate 3 / Wrapped Alpha: `CMP-1119-D3-01` through `CMP-1119-D3-05`
- Integrated beta: `CMP-1121-D3-01` through `CMP-1121-D3-03`
- Gate 4 validation: `CMP-1126-D3-01` through `CMP-1126-D3-05`
- Final research/stretch: `CMP-1128-D3-01` through `CMP-1128-D3-03`

## Scoring rubric

| Criterion | Weight | Full-credit standard |
|---|---:|---|
| Ticket coverage | 30 | All 16 original Dev 3 tickets appear exactly once. |
| Ticket identity and ordering | 15 | Every ticket ID and title match the original; tickets are grouped in gate/phase order. |
| Scope fidelity | 25 | Checklist tasks preserve the original implementation scope and acceptance intent; no Dev 4 work is substituted for Dev 3 work. |
| Evidence and notes | 15 | Each ticket has a Notes section and records required artifacts, verification, dependencies, or limitations. |
| Gate goals and exit criteria | 10 | Gate goals, integration exits, release constraints, and stretch boundaries are explicit. |
| Safeguards and execution clarity | 5 | Local-first, synthetic-data, deterministic-finance, review, and execution-order safeguards are explicit. |
| **Total** | **100** |  |

## Grade bands

- **A (90–100):** Faithful release-ready rubric; no material ticket or scope gaps.
- **B (80–89):** Mostly faithful; minor omissions or wording issues remain.
- **C (70–79):** Usable working checklist but material ticket/scope corrections are needed.
- **D (60–69):** Significant omissions, misassigned tickets, or weak acceptance coverage.
- **F (<60):** Not reliable as a Dev 3 execution rubric.

## Current grading

### Ticket coverage — 30/30

All 16 original Dev 3 tickets are present:

- `CMP-1119-D3-01`–`D3-05`
- `CMP-1121-D3-01`–`D3-03`
- `CMP-1126-D3-01`–`D3-05`
- `CMP-1128-D3-01`–`D3-03`

### Ticket identity and ordering — 15/15

The IDs and titles now match the original Dev 3 ticketing file, including the corrected Piggy Bank prototype and Usability Pilot tickets.

### Scope fidelity — 23/25

The ticket scopes and safeguards are aligned. Two points are withheld because some tickets are summarized rather than carrying every original target-area, dependency, risk-partner, and verification detail.

### Evidence and notes — 15/15

Every ticket has a Notes section. Ticket 1 includes the ARM64/MPS smoke result, loss, trainable-parameter count, output path, and rerun command.

### Gate goals and exit criteria — 10/10

Gate 3, integrated beta, Gate 4 release validation, and final research/stretch goals are labeled. Integration exit criteria and a definition of done are included.

### Safeguards and execution clarity — 5/5

The checklist explicitly covers synthetic-only data, deterministic financial truth, constrained model behavior, local-first operation, review evidence, and execution order.

## Current score: 98/100 — A

The checklist is now a faithful Dev 3 Gate 3–4 working rubric. It is not a substitute for ticket closure: a ticket should only be marked complete when its implementation, verification output, evidence artifact, and required review are actually present.

## Remaining improvement for a 100

- Add each original ticket’s exact target code areas, dependencies, risk partner, and verification command.
- Add direct links to the resulting PRs, test artifacts, screenshots, benchmark JSONL, and reviewer decisions as work is completed.
