# Period comparison tools: `compare_periods` and `category_trend`

Ticket CMP-1114-D2-01 (Gate 2). This doc is for Dev 1 (the contract), Dev 4 (the UI) and
ticket 7 (the X-Ray panel).

## Why they exist
"Did I spend more than last month?" goes wrong in three ways if answered naively:

| Trap | What Compass does |
|---|---|
| A full month compared with a partial one | Shows the numbers with the warning `partial_period` |
| A month with no data treated as $0 | Sets the total to `null` with the warning `missing_period`. It is never `0` |
| Dividing by a $0 baseline | Sets `pct_change` to `null` with the warning `no_baseline`. The code never divides by zero |

## Period status
The status comes from `import_coverage` (ticket 2), through `evidence.coverage_for`.

| Status | Meaning | Total | Warning |
|---|---|---|---|
| `full` | An import covers the whole period | the recorded total | none |
| `partial` | Imports cover only part of the period | the recorded total (may still grow) | `partial_period` |
| `unknown` | Transactions exist but no coverage is recorded (CSVs from the repo's importer) | the recorded total | `unverified_period` |
| `missing` | No import covers the period and it has no transactions | `null` | `missing_period` |

`0` means "covered, and nothing was spent". `null` means "we don't know".

## `compare_periods`
Arguments:
```json
{"scope": "category", "name": "Coffee",
 "a": {"start": "2026-10-01", "end": "2026-11-01"},
 "b": {"start": "2026-11-01", "end": "2026-12-01"}}
```
- `scope` is one of `all` (the default), `category` or `merchant`. `name` is required for
  `category` and `merchant`, and must be left out for `all`.
- `a` is the baseline. `b` is compared with it. Both are half-open `[start, end)` periods,
  and they must not overlap.

Result (key fields):
```json
{"result_id": "res_…", "tool": "compare_periods", "scope": "category", "name": "Coffee",
 "a": {"status": "full", "total_cents": 1200, "source_result_id": "res_…",
       "evidence_ids": ["T1", "T2"], "excluded": [], "coverage": {…}},
 "b": {"status": "partial", "total_cents": 600, "source_result_id": "res_…",
       "evidence_ids": ["T7"], "excluded": [], "coverage": {…}},
 "delta_cents": -600, "pct_change": "-50.0", "warnings": ["partial_period"],
 "evidence_ids": ["T1", "T2", "T7"], "excluded": []}
```
- `delta_cents` is `b - a` in integer cents. A positive value means more was spent in `b`.
  It is `null` if either period is missing.
- `pct_change` is `(b - a) * 100 / abs(a)`, rounded half-up to 0.1 (`money.pct_change`). It is
  sent as **text**, so parse it with a decimal type, never as a float. It is `null` when a
  period is missing or when `a` is 0.
- The warnings always come in this order: `missing_period`, `partial_period`,
  `unverified_period`, `no_baseline`.

## `category_trend`
Arguments: `{"category": "Coffee", "end_month": "2026-11-01", "months": 3}`. `end_month` must
be the first day of a month. `months` is 2–24 (default 6).

The result has one point per calendar month, oldest first:
```json
{"series": [
  {"month": "2026-09", "status": "missing", "total_cents": null, "source_result_id": null, "evidence_ids": []},
  {"month": "2026-10", "status": "full",    "total_cents": 1200, "source_result_id": "res_…", "evidence_ids": ["T1","T2"]},
  {"month": "2026-11", "status": "partial", "total_cents": 600,  "source_result_id": "res_…", "evidence_ids": ["T7"]}],
 "warnings": ["missing_period", "partial_period"]}
```
Month boundaries are always the first day of the next month, never "+30 days".

## Rules for the UI (Dev 4) and the model
- **Show every warning** next to the numbers it affects. They are part of the result, not a log line.
- **A missing month is a gap** in a chart, never a point at $0.
- A partial month should be labelled ("Nov 1 – Nov 4") using `coverage.covered_start` /
  `covered_end`.
- A negative total is a net refund. Use `money.spending_label`, e.g. "net refund $15.00".
- **The X-Ray (ticket 7):** every non-null `source_result_id` opens through `explain_total`,
  and the negated `included_sum_cents` from those receipts equals `total_cents`.
  `source_result_id` is `null` when there is nothing to explain: either a missing period, or
  a known $0 with no rows (e.g. Shopping in November). The comparison's own `result_id`
  opens the receipts for both periods together.

## How it reconciles
Each period's total comes from ticket 4's `category_summary` / `merchant_summary` for that
period, and `source_result_id` is that summary's `result_id`. A comparison, a trend point and
a summary of the same period can never disagree. The tests check this.

## Known limits and follow-ups
- **Partial month compared with the same days of the prior month** (e.g. Nov 1–4 vs Oct 1–4):
  not in scope. The caller can do it today by passing custom periods.
- **Gaps between two imports** inside one period are not detected (same draft limit as
  `coverage_for`).
- **No currency column yet**, so every total is assumed to be in one currency (deferred item #5).
- **A comparison where both periods are empty saves no evidence** (ticket 3 limit), so its
  `result_id` returns `evidence_not_found`. There are no amounts to show in that case.
