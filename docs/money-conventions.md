# Compass Money Conventions and Golden Test Cases

## Money rules

### Storage
Signed integer cents (`amount_cents`), never float.
floats do not store exact decimals after operations such as +, -, etc; hence integer cents

### Spending
`-(sum of purchase + refund amounts)` in the period, reported as a positive number.

### Refunds
Net against their merchant/category in the period they post. A period can be a "net refund".

### Transfers
Excluded from spending and from net cash flow. Always listed as excluded.
transfers are redundant transactions as money is just circulated among various user accounts
they do not give any cash-in/cash-out insignt

### Income
Excluded from spending. Included in net recorded cash flow.

### Periods
Half-open range `[start, end)` on posted date. A month is a calendar month.

### Currency
Never summed across currencies. One total per currency.
our demo has only USD, hence only one currency in use

### Rounding
Only at display or for ratios, using ROUND_HALF_UP. Percentages show 1 decimal.
ROUND_HALF_UP always rounds away from origin ie 0
eg 2.5 -> 3, -2.5 -> -3

### Empty sets
Average of 0 transactions = None ("no data"), never 0.
to avoid average of $0.00 confusion

## Spending tool definitions (CMP-1112-D2-03, ticket 4)

The spending tools (`merchant_summary`, `category_summary`, `net_cash_flow`) compute these numbers in `compass/spending.py`. The calculations use only the money rules above. Expected values are in `tests/python/fixtures/golden_spending.json`.

| Field | Definition | October, T1–T4 |
|---|---|---|
| `total_spending_cents` | `-(expenses + refunds)`. Positive means money spent; negative means a net refund. | 3700 |
| `gross_expense_cents` | `-(expenses)`, before refunds | 5200 |
| `refunds_cents` | Sum of refunds | 1500 |
| `expense_count` | Number of expenses. A refund is not a visit. | 3 |
| `refund_count` | Number of refunds | 1 |
| `count` | Rows behind a line: `expense_count + refund_count` | 4 |
| `average_expense_cents` | `gross_expense_cents / expense_count`, ROUND_HALF_UP. `null` if there are no expenses. | 1733 |
| `net_cents` (net cash flow) | `income - spending`. Transfers and unknown are excluded and listed. | 196300 |

### Why the average is per purchase, not net spending per visit
Amazon in October: one $40.00 purchase and a $15.00 refund. Spending is **$25.00**, but the average purchase is **$40.00**. Dividing net spending by the number of visits would report a $25.00 order that never happened.

### Empty periods
Total 0, counts 0, average `null`. This is not an error. `coverage.complete` tells the UI whether the period was missing or partly loaded.

### Partial periods
Net cash flow is *recorded* cash flow: nothing is estimated for missing days. For example, November with data only to Nov 4 shows `net_cents = -600` and `coverage.complete = false`. The UI must label it as partial.

### Currency
The `transactions` table has no currency column yet (deferred with Dev 1), so the tools assume one currency. The `mixed_currency` check will be added together with that column.

## The 10 golden cases

1. Parse "-5.75"
   - Expected: -575

2. Parse "-0.10" + parse "-0.20"
   - Expected: -30
   - Note: float math would give -0.30000000000000004

3. Parse "1.005"
   - Expected: ValueError (more than 2 decimals)

4. October Shopping: T3 -4000, T4 +1500
   - Expected: spending 2500

5. Refund +1500 with no purchase in that period
   - Expected: spending -1500, labeled "net refund $15.00"

6. October fixture including the T5 transfer
   - Expected: spending 3700, with T5 in the excluded list

7. October net recorded cash flow
   - Expected: 196300
   - Note: 200000 income - 3700 spending; transfer excluded

8. Period Oct 1 to Nov 1, with one transaction on Nov 1 and T7 on Nov 4
   - Expected: both Nov 1 and Nov 4 excluded (end date is exclusive)

9. USD -1000 and EUR -500
   - Expected: two totals {USD: 1000, EUR: 500} plus a mixed-currency warning

10. Average of 0 transactions, and pct_change(0, 3000)
    - Expected: None and None