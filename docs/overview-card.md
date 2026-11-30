# Financial overview card (CMP-1112-D2-05)

The first screen after an import: how much was spent, where it went, and how complete the
data is. Built in Streamlit (`app.py` → `show_overview`). The data comes from
`compass.overview.build_overview(con, "YYYY-MM")`.

## Data contract

`build_overview` returns the dict the Week 1 guide planned for `GET /api/overview`. There is
no HTTP route, because tools are plain Python functions (Dev 1, Q3).

| Field | Meaning | Source |
|---|---|---|
| `state` | `ready` or `empty` (no rows at all in the month) | merchant_summary |
| `period` | `{start, end (exclusive), label}` | month |
| `result_id` | Source ID of the headline total (open with `explain_total`) | merchant_summary |
| `spending_cents`, `spending_label` | Net spending; label is "$37.00 spent" or "Net refund $3.00" | merchant_summary |
| `expense_count`, `refund_count`, `average_expense_cents`, `gross_expense_cents`, `refunds_cents` | Counts and average purchase (null when there are no purchases) | merchant_summary |
| `cash_flow` | `{result_id, income_cents, spending_cents, net_cents, income_count, excluded}` | net_cash_flow |
| `coverage` | `{status: complete/partial/unknown, text, covered_first_day, covered_last_day, accounts}` | import_coverage |
| `excluded`, `excluded_text` | Rows left out of spending, with reason and their own signed amount | merchant_summary + get_transactions |
| `merchants`, `categories` | Rows sorted by spending (desc), then name; each has its own `result_id` | merchant_summary / category_totals |
| `*_truncated` | Rows were cut off for display; totals still include them | tools |

## The four states

| State | When | What the user sees |
|---|---|---|
| Loading | While the data is built | `st.spinner("Loading spending…")` |
| Data | Month has rows | 4 metrics, coverage line, exclusions line, merchant table, category expander |
| Empty | Month has no rows | "No transactions in December 2026", never "$0.00 spent" with no context |
| Error | A tool rejected the call, or the tools disagreed | `st.error` with the envelope message and code; **no numbers at all** |

## Rules

- The card never adds, subtracts or averages money. `_check()` *compares* the tools' totals
  (merchant = category = cash-flow spending; rows add up to the total; net = income − spending).
  If they disagree, the error state is shown (`overview_reconciliation_failed`). This code is
  card-only and is not part of `tool_contracts.ERROR_CODES`.
- Coverage end is exclusive in the data and inclusive on screen ("Oct 1 - Oct 31", not "Oct 1 - Nov 1").
- CSVs from the repo importer have no `import_coverage` row yet. For those months coverage is
  `unknown`: the card shows the activity dates and warns that coverage is unverified.
- Every amount shows its Source ID (`res_…`), ready for ticket 7's X-Ray panel.
- One formatting helper: `overview.money_text` → `money.format_cents`.
- Production code has no hardcoded dollar amounts. A test checks this.

## Responsive layout

`st.columns(4)` stacks vertically on narrow screens. `st.dataframe` scrolls horizontally
inside its own box, so the page itself never scrolls sideways. Check at 375px and 1280px.
