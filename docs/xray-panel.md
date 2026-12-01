# Financial X-Ray panel (CMP-1114-D2-02)

**Acceptance:** every displayed total opens a verifiable breakdown.

## What the user sees

Below the overview card, **Inspect an amount** lists every dollar amount on the card. Picking one opens a panel:

```
Spending, October 2026 — $37.00
Included (4)
  2026-10-03  Starbucks  Coffee      $5.75
  2026-10-10  Starbucks  Coffee      $6.25
  2026-10-15  Amazon     Shopping   $40.00
  2026-10-20  Amazon     Shopping  -$15.00   refund
Excluded (2)
  2026-10-25  Transfer to Savings   -$200.00   transfer between your accounts
  2026-10-31  Paycheck            $2,000.00    income, not spending
Coverage: Oct 1 - Oct 31, 2026 · 1 account
✓ Included rows add up to $37.00
```

## Panel states

| State | When | What is shown |
|---|---|---|
| `ready` | Rows add up exactly to the headline | The full breakdown |
| `no_data` | No `result_id` (missing period, covered $0, name > 80 chars) | "Nothing to break down"; missing data is never shown as $0 |
| `stale` | Data changed since the amount was made | A warning listing the changed rows, plus a Recompute button. No rows or total |
| `error` | `evidence_not_found` or `xray_reconciliation_failed` | An error message and code. No rows or total |

## Rules

1. **Rebuild from stored evidence.** `explain_total(result_id)` (ticket 3) provides the receipts. The panel never runs a fresh query that could silently disagree with what was shown.
2. **Server-side reconciliation on every open.** All three of these must hold:
   - `spending.py`'s total of the included rows equals the displayed headline.
   - It also equals `explain_total`'s signed sum.
   - Every receipt is dated inside the period.

   If any one fails, the panel is blocked.
3. **Spending terms for display.** Purchases are shown positive and refunds negative, so the column visibly sums to the headline. Raw signed cents stay in the JSON (`amount_cents`).
4. **Exclusions use plain-language reasons**, and show "None" when there are none.
5. **Coverage is always shown.** Partial or unverified periods are flagged.
6. **Rows the user corrected** show "(changed by you)".
7. **Pagination:** 50 rows per page. Counts and sums always cover the full set.

## Stale detection (DRAFT, no schema change)

A result is stale when either of these is true:

- **Classification changed:** an included row is no longer a counted type, or an excluded row's type no longer matches its reason.
- **Rows changed:** the result's period and scope now contain a different set of rows. This happens after a new import, or after a category change such as T3 Shopping → Gifts.

When Dev 1 approves a stored `data_version` per `result_id`, that check can replace this one.

## Targets

- **`overview_targets(card)`** covers the spending total, net recorded cash flow, and every merchant row and category row.
- **`compare_targets(result)`** covers ticket 6's two period totals (`source_result_id`).
- **Gate 4** (CMP-1121-D2-01) adds targets for Wrapped cards in the same shape: `{key, label, result_id, headline_cents, measure, scope, period}`.
