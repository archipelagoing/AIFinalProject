# Final numerical audit (CMP-1128-D2-03)

<!-- Written by scripts/audit/run_audit.py. Edit the script, not this file. -->

**526 of 528 checks match.** Known and still open: 2. Unexpected: 0.

- Audited code: commit `9ae0b620558d6ca090d8f9ede648c500a9862094` with uncommitted changes. Run this again after committing.
- Screens: the Streamlit app (`app.py`), the public demo (`docs/index.html`) and the dashboard (`docs/benchmark.html`).
- Flow: load demo, Wrapped, evidence, correct a transaction, Wrapped again, What If?. Steps 2 to 6 use June 2026, the only demo month with an unresolved row to correct.
- The correction: ATM CASH WITHDRAWAL, June 27, $80.00, from unknown to expense / Cash.
- Golden values: `golden_demo.json`, added up from the two demo statements and the hand-written labels in `fixtures/synthetic_ground_truth.csv`. No Compass code is used. The sum behind each merchant and category is in its `working` field.
- "N rows" means every row of that table was compared, not only the count. "Every amount on the page" looks for amounts that match no golden value.

## Still open

- Streamlit: Ask Compass, "What was my largest expense in June 2026?": The question asks for one expense, but the app adds up the 5 largest. The fix is in compass/questions.py, which Dev 3's open branch also changes. Shown: $1,706.00. Golden: $1,275.00.
- Awards, Guess the Damage and the Wrapped cards on the Streamlit Home page hold back for every demo month, because CSV import records no coverage (OPEN-01). They show no number, so there is nothing to compare yet. Audit them when that bug is closed.

## Sign-off

| Role | Name | Date | Commit checked | Result |
|---|---|---|---|---|
| Dev 2 (audit) | | | | |
| Dev 1 (independent recheck, `dev1_recheck.md`) | | | | |

## All checks

### Streamlit

| # | Step | Screen | Element | Shown | Golden | Source | Match |
|---:|---|---|---|---|---|---|---|
| 1 | 1 load demo | Financial overview | Spending (Jan) | $2,273.84 spent | $2,273.84 spent | statements + labels | Yes |
| 2 | 1 load demo | Financial overview | Purchases (Jan) | 22 | 22 | statements + labels | Yes |
| 3 | 1 load demo | Financial overview | Refunds (Jan) | 0 | 0 | statements + labels | Yes |
| 4 | 1 load demo | Financial overview | Net recorded cash flow (Jan) | $1,426.16 | $1,426.16 | statements + labels | Yes |
| 5 | 1 load demo | Financial overview | average, gross and refunds (Jan) | Average purchase: $103.36 · Gross purchases $2,273.84, refunds $0.00 | Average purchase: $103.36 · Gross purchases $2,273.84, refunds $0.00 | statements + labels | Yes |
| 6 | 1 load demo | Financial overview | items left out (Jan) | 4 items excluded from spending (2 income, 2 transfer) | 4 items excluded from spending (2 income, 2 transfer) | statements + labels | Yes |
| 7 | 1 load demo | Financial overview | activity dates (Jan) | Data: Jan 1 - Jan 24, 2026 | Data: Jan 1 - Jan 24, 2026 | statements + labels | Yes |
| 8 | 1 load demo | Financial overview | spending by merchant (Jan) | 10 rows | 10 rows | statements + labels | Yes |
| 9 | 1 load demo | Financial overview | spending by category (Jan) | 12 rows | 12 rows | statements + labels | Yes |
| 10 | 1 load demo | Financial X-Ray | headline (Jan) | Spending, January 2026 — $2,273.84 | Spending, January 2026 — $2,273.84 | statements + labels | Yes |
| 11 | 1 load demo | Financial X-Ray | included rows (Jan) | 22 rows | 22 rows | statements + labels | Yes |
| 12 | 1 load demo | Financial X-Ray | excluded rows (Jan) | 4 rows | 4 rows | statements + labels | Yes |
| 13 | 1 load demo | Financial X-Ray | check line (Jan) | Included rows add up to $2,273.84 | Included rows add up to $2,273.84 | statements + labels | Yes |
| 14 | 1 load demo | Financial X-Ray | coverage dates (Jan) | Coverage: Jan 1 - Jan 24, 2026 | Coverage: Jan 1 - Jan 24, 2026 | statements + labels | Yes |
| 15 | 1 load demo | What If? fewer purchases | You'd save (Jan) | $412.88 | $412.88 | statements + labels | Yes |
| 16 | 1 load demo | What If? fewer purchases | average used (Jan) | average ALDI GROCERY purchase of $51.61 | average ALDI GROCERY purchase of $51.61 | statements + labels | Yes |
| 17 | 1 load demo | Spending trends | monthly chart: $0 on the axis (Jan) | yes | yes | chart rule | Yes |
| 18 | 1 load demo | Spending trends | monthly chart: axis labels (Jan) | dollars | dollars | chart rule | Yes |
| 19 | 1 load demo | Spending trends | monthly chart: empty values (Jan) | gap | gap | chart rule | Yes |
| 20 | 1 load demo | Spending trends | monthly chart: drawn values (Jan) | 4 match | 4 match | statements + labels | Yes |
| 21 | 1 load demo | Spending trends | monthly chart: months not known to be complete (Jan) | dashed | dashed | chart rule | Yes |
| 22 | 1 load demo | Spending trends | monthly table with changes (Jan) | 4 rows | 4 rows | statements + labels | Yes |
| 23 | 1 load demo | Spending trends | running total chart: $0 on the axis (Jan) | yes | yes | chart rule | Yes |
| 24 | 1 load demo | Spending trends | running total chart: axis labels (Jan) | dollars | dollars | chart rule | Yes |
| 25 | 1 load demo | Spending trends | running total chart: empty values (Jan) | gap | gap | chart rule | Yes |
| 26 | 1 load demo | Spending trends | running total chart: drawn values (Jan) | 16 match | 16 match | statements + labels | Yes |
| 27 | 1 load demo | Spending trends | running total table (Jan) | 16 rows | 16 rows | statements + labels | Yes |
| 28 | 1 load demo | Spending trends | month total sentence (Jan) | spending came to $2,273.84 | spending came to $2,273.84 | statements + labels | Yes |
| 29 | 1 load demo | Monthly snapshot | Verified income (Jan) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 30 | 1 load demo | Monthly snapshot | Net expenses (Jan) | $2,273.84 | $2,273.84 | statements + labels | Yes |
| 31 | 1 load demo | Monthly snapshot | Verified surplus (Jan) | $1,426.16 | $1,426.16 | statements + labels | Yes |
| 32 | 1 load demo | Monthly snapshot | net expenses formula (Jan) | $2,273.84 expenses - $0.00 refunds = $2,273.84 | $2,273.84 expenses - $0.00 refunds = $2,273.84 | statements + labels | Yes |
| 33 | 1 load demo | Monthly snapshot | unresolved value (Jan) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 34 | 1 load demo | Selected month's transactions | all rows (Jan) | 26 rows | 26 rows | statements + labels | Yes |
| 35 | 1 load demo | What If? | Scenario baseline income (Jan) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 36 | 1 load demo | What If? | Scenario baseline net expenses (Jan) | $2,273.84 | $2,273.84 | statements + labels | Yes |
| 37 | 1 load demo | What If? | Scenario baseline surplus (Jan) | $1,426.16 | $1,426.16 | statements + labels | Yes |
| 38 | 1 load demo | Guess the Damage | held back, coverage not recorded (Jan) | not shown | not shown | missing coverage rule | Yes |
| 39 | 1 load demo | Wrapped cards | held back, coverage not recorded (Jan) | not shown | not shown | missing coverage rule | Yes |
| 40 | 1 load demo | Money Awards | held back, coverage not recorded (Jan) | not shown | not shown | missing coverage rule | Yes |
| 41 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Jan) | none | none | statements + labels | Yes |
| 42 | 1 load demo | Financial overview | Spending (Feb) | $2,373.11 spent | $2,373.11 spent | statements + labels | Yes |
| 43 | 1 load demo | Financial overview | Purchases (Feb) | 23 | 23 | statements + labels | Yes |
| 44 | 1 load demo | Financial overview | Refunds (Feb) | 0 | 0 | statements + labels | Yes |
| 45 | 1 load demo | Financial overview | Net recorded cash flow (Feb) | $1,326.89 | $1,326.89 | statements + labels | Yes |
| 46 | 1 load demo | Financial overview | average, gross and refunds (Feb) | Average purchase: $103.18 · Gross purchases $2,373.11, refunds $0.00 | Average purchase: $103.18 · Gross purchases $2,373.11, refunds $0.00 | statements + labels | Yes |
| 47 | 1 load demo | Financial overview | items left out (Feb) | 4 items excluded from spending (2 income, 2 transfer) | 4 items excluded from spending (2 income, 2 transfer) | statements + labels | Yes |
| 48 | 1 load demo | Financial overview | activity dates (Feb) | Data: Feb 1 - Feb 26, 2026 | Data: Feb 1 - Feb 26, 2026 | statements + labels | Yes |
| 49 | 1 load demo | Financial overview | spending by merchant (Feb) | 10 rows | 10 rows | statements + labels | Yes |
| 50 | 1 load demo | Financial overview | spending by category (Feb) | 13 rows | 13 rows | statements + labels | Yes |
| 51 | 1 load demo | Financial X-Ray | headline (Feb) | Spending, February 2026 — $2,373.11 | Spending, February 2026 — $2,373.11 | statements + labels | Yes |
| 52 | 1 load demo | Financial X-Ray | included rows (Feb) | 23 rows | 23 rows | statements + labels | Yes |
| 53 | 1 load demo | Financial X-Ray | excluded rows (Feb) | 4 rows | 4 rows | statements + labels | Yes |
| 54 | 1 load demo | Financial X-Ray | check line (Feb) | Included rows add up to $2,373.11 | Included rows add up to $2,373.11 | statements + labels | Yes |
| 55 | 1 load demo | Financial X-Ray | coverage dates (Feb) | Coverage: Feb 1 - Feb 26, 2026 | Coverage: Feb 1 - Feb 26, 2026 | statements + labels | Yes |
| 56 | 1 load demo | What If? fewer purchases | You'd save (Feb) | $549.68 | $549.68 | statements + labels | Yes |
| 57 | 1 load demo | What If? fewer purchases | average used (Feb) | average ALDI GROCERY purchase of $68.71 | average ALDI GROCERY purchase of $68.71 | statements + labels | Yes |
| 58 | 1 load demo | Spending trends | monthly chart: $0 on the axis (Feb) | yes | yes | chart rule | Yes |
| 59 | 1 load demo | Spending trends | monthly chart: axis labels (Feb) | dollars | dollars | chart rule | Yes |
| 60 | 1 load demo | Spending trends | monthly chart: empty values (Feb) | gap | gap | chart rule | Yes |
| 61 | 1 load demo | Spending trends | monthly chart: drawn values (Feb) | 4 match | 4 match | statements + labels | Yes |
| 62 | 1 load demo | Spending trends | monthly chart: months not known to be complete (Feb) | dashed | dashed | chart rule | Yes |
| 63 | 1 load demo | Spending trends | monthly table with changes (Feb) | 4 rows | 4 rows | statements + labels | Yes |
| 64 | 1 load demo | Spending trends | running total chart: $0 on the axis (Feb) | yes | yes | chart rule | Yes |
| 65 | 1 load demo | Spending trends | running total chart: axis labels (Feb) | dollars | dollars | chart rule | Yes |
| 66 | 1 load demo | Spending trends | running total chart: empty values (Feb) | gap | gap | chart rule | Yes |
| 67 | 1 load demo | Spending trends | running total chart: drawn values (Feb) | 17 match | 17 match | statements + labels | Yes |
| 68 | 1 load demo | Spending trends | running total table (Feb) | 17 rows | 17 rows | statements + labels | Yes |
| 69 | 1 load demo | Spending trends | month total sentence (Feb) | spending came to $2,373.11 | spending came to $2,373.11 | statements + labels | Yes |
| 70 | 1 load demo | Monthly snapshot | Verified income (Feb) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 71 | 1 load demo | Monthly snapshot | Net expenses (Feb) | $2,373.11 | $2,373.11 | statements + labels | Yes |
| 72 | 1 load demo | Monthly snapshot | Verified surplus (Feb) | $1,326.89 | $1,326.89 | statements + labels | Yes |
| 73 | 1 load demo | Monthly snapshot | net expenses formula (Feb) | $2,373.11 expenses - $0.00 refunds = $2,373.11 | $2,373.11 expenses - $0.00 refunds = $2,373.11 | statements + labels | Yes |
| 74 | 1 load demo | Monthly snapshot | unresolved value (Feb) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 75 | 1 load demo | Selected month's transactions | all rows (Feb) | 27 rows | 27 rows | statements + labels | Yes |
| 76 | 1 load demo | What If? | Scenario baseline income (Feb) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 77 | 1 load demo | What If? | Scenario baseline net expenses (Feb) | $2,373.11 | $2,373.11 | statements + labels | Yes |
| 78 | 1 load demo | What If? | Scenario baseline surplus (Feb) | $1,326.89 | $1,326.89 | statements + labels | Yes |
| 79 | 1 load demo | Guess the Damage | held back, coverage not recorded (Feb) | not shown | not shown | missing coverage rule | Yes |
| 80 | 1 load demo | Wrapped cards | held back, coverage not recorded (Feb) | not shown | not shown | missing coverage rule | Yes |
| 81 | 1 load demo | Money Awards | held back, coverage not recorded (Feb) | not shown | not shown | missing coverage rule | Yes |
| 82 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Feb) | none | none | statements + labels | Yes |
| 83 | 1 load demo | Financial overview | Spending (Mar) | $2,259.09 spent | $2,259.09 spent | statements + labels | Yes |
| 84 | 1 load demo | Financial overview | Purchases (Mar) | 22 | 22 | statements + labels | Yes |
| 85 | 1 load demo | Financial overview | Refunds (Mar) | 0 | 0 | statements + labels | Yes |
| 86 | 1 load demo | Financial overview | Net recorded cash flow (Mar) | $1,440.91 | $1,440.91 | statements + labels | Yes |
| 87 | 1 load demo | Financial overview | average, gross and refunds (Mar) | Average purchase: $102.69 · Gross purchases $2,259.09, refunds $0.00 | Average purchase: $102.69 · Gross purchases $2,259.09, refunds $0.00 | statements + labels | Yes |
| 88 | 1 load demo | Financial overview | items left out (Mar) | 6 items excluded from spending (2 income, 4 transfer) | 6 items excluded from spending (2 income, 4 transfer) | statements + labels | Yes |
| 89 | 1 load demo | Financial overview | activity dates (Mar) | Data: Mar 1 - Mar 24, 2026 | Data: Mar 1 - Mar 24, 2026 | statements + labels | Yes |
| 90 | 1 load demo | Financial overview | spending by merchant (Mar) | 10 rows | 10 rows | statements + labels | Yes |
| 91 | 1 load demo | Financial overview | spending by category (Mar) | 12 rows | 12 rows | statements + labels | Yes |
| 92 | 1 load demo | Financial X-Ray | headline (Mar) | Spending, March 2026 — $2,259.09 | Spending, March 2026 — $2,259.09 | statements + labels | Yes |
| 93 | 1 load demo | Financial X-Ray | included rows (Mar) | 22 rows | 22 rows | statements + labels | Yes |
| 94 | 1 load demo | Financial X-Ray | excluded rows (Mar) | 6 rows | 6 rows | statements + labels | Yes |
| 95 | 1 load demo | Financial X-Ray | check line (Mar) | Included rows add up to $2,259.09 | Included rows add up to $2,259.09 | statements + labels | Yes |
| 96 | 1 load demo | Financial X-Ray | coverage dates (Mar) | Coverage: Mar 1 - Mar 24, 2026 | Coverage: Mar 1 - Mar 24, 2026 | statements + labels | Yes |
| 97 | 1 load demo | What If? fewer purchases | You'd save (Mar) | $393.12 | $393.12 | statements + labels | Yes |
| 98 | 1 load demo | What If? fewer purchases | average used (Mar) | average ALDI GROCERY purchase of $49.14 | average ALDI GROCERY purchase of $49.14 | statements + labels | Yes |
| 99 | 1 load demo | Spending trends | monthly chart: $0 on the axis (Mar) | yes | yes | chart rule | Yes |
| 100 | 1 load demo | Spending trends | monthly chart: axis labels (Mar) | dollars | dollars | chart rule | Yes |
| 101 | 1 load demo | Spending trends | monthly chart: empty values (Mar) | gap | gap | chart rule | Yes |
| 102 | 1 load demo | Spending trends | monthly chart: drawn values (Mar) | 4 match | 4 match | statements + labels | Yes |
| 103 | 1 load demo | Spending trends | monthly chart: months not known to be complete (Mar) | dashed | dashed | chart rule | Yes |
| 104 | 1 load demo | Spending trends | monthly table with changes (Mar) | 4 rows | 4 rows | statements + labels | Yes |
| 105 | 1 load demo | Spending trends | running total chart: $0 on the axis (Mar) | yes | yes | chart rule | Yes |
| 106 | 1 load demo | Spending trends | running total chart: axis labels (Mar) | dollars | dollars | chart rule | Yes |
| 107 | 1 load demo | Spending trends | running total chart: empty values (Mar) | gap | gap | chart rule | Yes |
| 108 | 1 load demo | Spending trends | running total chart: drawn values (Mar) | 16 match | 16 match | statements + labels | Yes |
| 109 | 1 load demo | Spending trends | running total table (Mar) | 16 rows | 16 rows | statements + labels | Yes |
| 110 | 1 load demo | Spending trends | month total sentence (Mar) | spending came to $2,259.09 | spending came to $2,259.09 | statements + labels | Yes |
| 111 | 1 load demo | Monthly snapshot | Verified income (Mar) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 112 | 1 load demo | Monthly snapshot | Net expenses (Mar) | $2,259.09 | $2,259.09 | statements + labels | Yes |
| 113 | 1 load demo | Monthly snapshot | Verified surplus (Mar) | $1,440.91 | $1,440.91 | statements + labels | Yes |
| 114 | 1 load demo | Monthly snapshot | net expenses formula (Mar) | $2,259.09 expenses - $0.00 refunds = $2,259.09 | $2,259.09 expenses - $0.00 refunds = $2,259.09 | statements + labels | Yes |
| 115 | 1 load demo | Monthly snapshot | unresolved value (Mar) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 116 | 1 load demo | Selected month's transactions | all rows (Mar) | 28 rows | 28 rows | statements + labels | Yes |
| 117 | 1 load demo | What If? | Scenario baseline income (Mar) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 118 | 1 load demo | What If? | Scenario baseline net expenses (Mar) | $2,259.09 | $2,259.09 | statements + labels | Yes |
| 119 | 1 load demo | What If? | Scenario baseline surplus (Mar) | $1,440.91 | $1,440.91 | statements + labels | Yes |
| 120 | 1 load demo | Guess the Damage | held back, coverage not recorded (Mar) | not shown | not shown | missing coverage rule | Yes |
| 121 | 1 load demo | Wrapped cards | held back, coverage not recorded (Mar) | not shown | not shown | missing coverage rule | Yes |
| 122 | 1 load demo | Money Awards | held back, coverage not recorded (Mar) | not shown | not shown | missing coverage rule | Yes |
| 123 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Mar) | none | none | statements + labels | Yes |
| 124 | 1 load demo | Financial overview | Spending (Apr) | $2,239.12 spent | $2,239.12 spent | statements + labels | Yes |
| 125 | 1 load demo | Financial overview | Purchases (Apr) | 22 | 22 | statements + labels | Yes |
| 126 | 1 load demo | Financial overview | Refunds (Apr) | 1 | 1 | statements + labels | Yes |
| 127 | 1 load demo | Financial overview | Net recorded cash flow (Apr) | $1,460.88 | $1,460.88 | statements + labels | Yes |
| 128 | 1 load demo | Financial overview | average, gross and refunds (Apr) | Average purchase: $102.91 · Gross purchases $2,264.11, refunds $24.99 | Average purchase: $102.91 · Gross purchases $2,264.11, refunds $24.99 | statements + labels | Yes |
| 129 | 1 load demo | Financial overview | items left out (Apr) | 4 items excluded from spending (2 income, 2 transfer) | 4 items excluded from spending (2 income, 2 transfer) | statements + labels | Yes |
| 130 | 1 load demo | Financial overview | activity dates (Apr) | Data: Apr 1 - Apr 24, 2026 | Data: Apr 1 - Apr 24, 2026 | statements + labels | Yes |
| 131 | 1 load demo | Financial overview | spending by merchant (Apr) | 10 rows | 10 rows | statements + labels | Yes |
| 132 | 1 load demo | Financial overview | spending by category (Apr) | 12 rows | 12 rows | statements + labels | Yes |
| 133 | 1 load demo | Financial X-Ray | headline (Apr) | Spending, April 2026 — $2,239.12 | Spending, April 2026 — $2,239.12 | statements + labels | Yes |
| 134 | 1 load demo | Financial X-Ray | included rows (Apr) | 23 rows | 23 rows | statements + labels | Yes |
| 135 | 1 load demo | Financial X-Ray | excluded rows (Apr) | 4 rows | 4 rows | statements + labels | Yes |
| 136 | 1 load demo | Financial X-Ray | check line (Apr) | Included rows add up to $2,239.12 | Included rows add up to $2,239.12 | statements + labels | Yes |
| 137 | 1 load demo | Financial X-Ray | coverage dates (Apr) | Coverage: Apr 1 - Apr 24, 2026 | Coverage: Apr 1 - Apr 24, 2026 | statements + labels | Yes |
| 138 | 1 load demo | What If? fewer purchases | You'd save (Apr) | $289.68 | $289.68 | statements + labels | Yes |
| 139 | 1 load demo | What If? fewer purchases | average used (Apr) | average ALDI GROCERY purchase of $36.21 | average ALDI GROCERY purchase of $36.21 | statements + labels | Yes |
| 140 | 1 load demo | Spending trends | monthly chart: $0 on the axis (Apr) | yes | yes | chart rule | Yes |
| 141 | 1 load demo | Spending trends | monthly chart: axis labels (Apr) | dollars | dollars | chart rule | Yes |
| 142 | 1 load demo | Spending trends | monthly chart: empty values (Apr) | gap | gap | chart rule | Yes |
| 143 | 1 load demo | Spending trends | monthly chart: drawn values (Apr) | 4 match | 4 match | statements + labels | Yes |
| 144 | 1 load demo | Spending trends | monthly chart: months not known to be complete (Apr) | dashed | dashed | chart rule | Yes |
| 145 | 1 load demo | Spending trends | monthly table with changes (Apr) | 4 rows | 4 rows | statements + labels | Yes |
| 146 | 1 load demo | Spending trends | running total chart: $0 on the axis (Apr) | yes | yes | chart rule | Yes |
| 147 | 1 load demo | Spending trends | running total chart: axis labels (Apr) | dollars | dollars | chart rule | Yes |
| 148 | 1 load demo | Spending trends | running total chart: empty values (Apr) | gap | gap | chart rule | Yes |
| 149 | 1 load demo | Spending trends | running total chart: drawn values (Apr) | 16 match | 16 match | statements + labels | Yes |
| 150 | 1 load demo | Spending trends | running total table (Apr) | 16 rows | 16 rows | statements + labels | Yes |
| 151 | 1 load demo | Spending trends | month total sentence (Apr) | spending came to $2,239.12 | spending came to $2,239.12 | statements + labels | Yes |
| 152 | 1 load demo | Monthly snapshot | Verified income (Apr) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 153 | 1 load demo | Monthly snapshot | Net expenses (Apr) | $2,239.12 | $2,239.12 | statements + labels | Yes |
| 154 | 1 load demo | Monthly snapshot | Verified surplus (Apr) | $1,460.88 | $1,460.88 | statements + labels | Yes |
| 155 | 1 load demo | Monthly snapshot | net expenses formula (Apr) | $2,264.11 expenses - $24.99 refunds = $2,239.12 | $2,264.11 expenses - $24.99 refunds = $2,239.12 | statements + labels | Yes |
| 156 | 1 load demo | Monthly snapshot | unresolved value (Apr) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 157 | 1 load demo | Selected month's transactions | all rows (Apr) | 27 rows | 27 rows | statements + labels | Yes |
| 158 | 1 load demo | What If? | Scenario baseline income (Apr) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 159 | 1 load demo | What If? | Scenario baseline net expenses (Apr) | $2,239.12 | $2,239.12 | statements + labels | Yes |
| 160 | 1 load demo | What If? | Scenario baseline surplus (Apr) | $1,460.88 | $1,460.88 | statements + labels | Yes |
| 161 | 1 load demo | Guess the Damage | held back, coverage not recorded (Apr) | not shown | not shown | missing coverage rule | Yes |
| 162 | 1 load demo | Wrapped cards | held back, coverage not recorded (Apr) | not shown | not shown | missing coverage rule | Yes |
| 163 | 1 load demo | Money Awards | held back, coverage not recorded (Apr) | not shown | not shown | missing coverage rule | Yes |
| 164 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Apr) | none | none | statements + labels | Yes |
| 165 | 1 load demo | Financial overview | Spending (May) | $2,952.94 spent | $2,952.94 spent | statements + labels | Yes |
| 166 | 1 load demo | Financial overview | Purchases (May) | 24 | 24 | statements + labels | Yes |
| 167 | 1 load demo | Financial overview | Refunds (May) | 0 | 0 | statements + labels | Yes |
| 168 | 1 load demo | Financial overview | Net recorded cash flow (May) | $747.06 | $747.06 | statements + labels | Yes |
| 169 | 1 load demo | Financial overview | average, gross and refunds (May) | Average purchase: $123.04 · Gross purchases $2,952.94, refunds $0.00 | Average purchase: $123.04 · Gross purchases $2,952.94, refunds $0.00 | statements + labels | Yes |
| 170 | 1 load demo | Financial overview | items left out (May) | 4 items excluded from spending (2 income, 2 transfer) | 4 items excluded from spending (2 income, 2 transfer) | statements + labels | Yes |
| 171 | 1 load demo | Financial overview | activity dates (May) | Data: May 1 - May 28, 2026 | Data: May 1 - May 28, 2026 | statements + labels | Yes |
| 172 | 1 load demo | Financial overview | spending by merchant (May) | 10 rows | 10 rows | statements + labels | Yes |
| 173 | 1 load demo | Financial overview | spending by category (May) | 14 rows | 14 rows | statements + labels | Yes |
| 174 | 1 load demo | Financial X-Ray | headline (May) | Spending, May 2026 — $2,952.94 | Spending, May 2026 — $2,952.94 | statements + labels | Yes |
| 175 | 1 load demo | Financial X-Ray | included rows (May) | 24 rows | 24 rows | statements + labels | Yes |
| 176 | 1 load demo | Financial X-Ray | excluded rows (May) | 4 rows | 4 rows | statements + labels | Yes |
| 177 | 1 load demo | Financial X-Ray | check line (May) | Included rows add up to $2,952.94 | Included rows add up to $2,952.94 | statements + labels | Yes |
| 178 | 1 load demo | Financial X-Ray | coverage dates (May) | Coverage: May 1 - May 28, 2026 | Coverage: May 1 - May 28, 2026 | statements + labels | Yes |
| 179 | 1 load demo | What If? fewer purchases | You'd save (May) | $703.68 | $703.68 | statements + labels | Yes |
| 180 | 1 load demo | What If? fewer purchases | average used (May) | average ALDI GROCERY purchase of $87.96 | average ALDI GROCERY purchase of $87.96 | statements + labels | Yes |
| 181 | 1 load demo | Spending trends | monthly chart: $0 on the axis (May) | yes | yes | chart rule | Yes |
| 182 | 1 load demo | Spending trends | monthly chart: axis labels (May) | dollars | dollars | chart rule | Yes |
| 183 | 1 load demo | Spending trends | monthly chart: empty values (May) | gap | gap | chart rule | Yes |
| 184 | 1 load demo | Spending trends | monthly chart: drawn values (May) | 4 match | 4 match | statements + labels | Yes |
| 185 | 1 load demo | Spending trends | monthly chart: months not known to be complete (May) | dashed | dashed | chart rule | Yes |
| 186 | 1 load demo | Spending trends | monthly table with changes (May) | 4 rows | 4 rows | statements + labels | Yes |
| 187 | 1 load demo | Spending trends | running total chart: $0 on the axis (May) | yes | yes | chart rule | Yes |
| 188 | 1 load demo | Spending trends | running total chart: axis labels (May) | dollars | dollars | chart rule | Yes |
| 189 | 1 load demo | Spending trends | running total chart: empty values (May) | gap | gap | chart rule | Yes |
| 190 | 1 load demo | Spending trends | running total chart: drawn values (May) | 18 match | 18 match | statements + labels | Yes |
| 191 | 1 load demo | Spending trends | running total table (May) | 18 rows | 18 rows | statements + labels | Yes |
| 192 | 1 load demo | Spending trends | month total sentence (May) | spending came to $2,952.94 | spending came to $2,952.94 | statements + labels | Yes |
| 193 | 1 load demo | Monthly snapshot | Verified income (May) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 194 | 1 load demo | Monthly snapshot | Net expenses (May) | $2,952.94 | $2,952.94 | statements + labels | Yes |
| 195 | 1 load demo | Monthly snapshot | Verified surplus (May) | $747.06 | $747.06 | statements + labels | Yes |
| 196 | 1 load demo | Monthly snapshot | net expenses formula (May) | $2,952.94 expenses - $0.00 refunds = $2,952.94 | $2,952.94 expenses - $0.00 refunds = $2,952.94 | statements + labels | Yes |
| 197 | 1 load demo | Monthly snapshot | unresolved value (May) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 198 | 1 load demo | Selected month's transactions | all rows (May) | 28 rows | 28 rows | statements + labels | Yes |
| 199 | 1 load demo | What If? | Scenario baseline income (May) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 200 | 1 load demo | What If? | Scenario baseline net expenses (May) | $2,952.94 | $2,952.94 | statements + labels | Yes |
| 201 | 1 load demo | What If? | Scenario baseline surplus (May) | $747.06 | $747.06 | statements + labels | Yes |
| 202 | 1 load demo | Guess the Damage | held back, coverage not recorded (May) | not shown | not shown | missing coverage rule | Yes |
| 203 | 1 load demo | Wrapped cards | held back, coverage not recorded (May) | not shown | not shown | missing coverage rule | Yes |
| 204 | 1 load demo | Money Awards | held back, coverage not recorded (May) | not shown | not shown | missing coverage rule | Yes |
| 205 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (May) | none | none | statements + labels | Yes |
| 206 | 1 load demo | Financial overview | Spending (Jun) | $2,213.55 spent | $2,213.55 spent | statements + labels | Yes |
| 207 | 1 load demo | Financial overview | Purchases (Jun) | 22 | 22 | statements + labels | Yes |
| 208 | 1 load demo | Financial overview | Refunds (Jun) | 0 | 0 | statements + labels | Yes |
| 209 | 1 load demo | Financial overview | Net recorded cash flow (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 210 | 1 load demo | Financial overview | average, gross and refunds (Jun) | Average purchase: $100.62 · Gross purchases $2,213.55, refunds $0.00 | Average purchase: $100.62 · Gross purchases $2,213.55, refunds $0.00 | statements + labels | Yes |
| 211 | 1 load demo | Financial overview | items left out (Jun) | 6 items excluded from spending (3 income, 2 transfer, 1 unknown) | 6 items excluded from spending (3 income, 2 transfer, 1 unknown) | statements + labels | Yes |
| 212 | 1 load demo | Financial overview | activity dates (Jun) | Data: Jun 1 - Jun 27, 2026 | Data: Jun 1 - Jun 27, 2026 | statements + labels | Yes |
| 213 | 1 load demo | Financial overview | spending by merchant (Jun) | 10 rows | 10 rows | statements + labels | Yes |
| 214 | 1 load demo | Financial overview | spending by category (Jun) | 12 rows | 12 rows | statements + labels | Yes |
| 215 | 1 load demo | Financial X-Ray | headline (Jun) | Spending, June 2026 — $2,213.55 | Spending, June 2026 — $2,213.55 | statements + labels | Yes |
| 216 | 1 load demo | Financial X-Ray | included rows (Jun) | 22 rows | 22 rows | statements + labels | Yes |
| 217 | 1 load demo | Financial X-Ray | excluded rows (Jun) | 6 rows | 6 rows | statements + labels | Yes |
| 218 | 1 load demo | Financial X-Ray | check line (Jun) | Included rows add up to $2,213.55 | Included rows add up to $2,213.55 | statements + labels | Yes |
| 219 | 1 load demo | Financial X-Ray | coverage dates (Jun) | Coverage: Jun 1 - Jun 27, 2026 | Coverage: Jun 1 - Jun 27, 2026 | statements + labels | Yes |
| 220 | 1 load demo | What If? fewer purchases | You'd save (Jun) | $376.32 | $376.32 | statements + labels | Yes |
| 221 | 1 load demo | What If? fewer purchases | average used (Jun) | average ALDI GROCERY purchase of $47.04 | average ALDI GROCERY purchase of $47.04 | statements + labels | Yes |
| 222 | 1 load demo | Spending trends | monthly chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 223 | 1 load demo | Spending trends | monthly chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 224 | 1 load demo | Spending trends | monthly chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 225 | 1 load demo | Spending trends | monthly chart: drawn values (Jun) | 4 match | 4 match | statements + labels | Yes |
| 226 | 1 load demo | Spending trends | monthly chart: months not known to be complete (Jun) | dashed | dashed | chart rule | Yes |
| 227 | 1 load demo | Spending trends | monthly table with changes (Jun) | 4 rows | 4 rows | statements + labels | Yes |
| 228 | 1 load demo | Spending trends | running total chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 229 | 1 load demo | Spending trends | running total chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 230 | 1 load demo | Spending trends | running total chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 231 | 1 load demo | Spending trends | running total chart: drawn values (Jun) | 17 match | 17 match | statements + labels | Yes |
| 232 | 1 load demo | Spending trends | running total table (Jun) | 17 rows | 17 rows | statements + labels | Yes |
| 233 | 1 load demo | Spending trends | month total sentence (Jun) | spending came to $2,213.55 | spending came to $2,213.55 | statements + labels | Yes |
| 234 | 1 load demo | Monthly snapshot | Verified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 235 | 1 load demo | Monthly snapshot | Net expenses (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 236 | 1 load demo | Monthly snapshot | Verified surplus (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 237 | 1 load demo | Monthly snapshot | net expenses formula (Jun) | $2,213.55 expenses - $0.00 refunds = $2,213.55 | $2,213.55 expenses - $0.00 refunds = $2,213.55 | statements + labels | Yes |
| 238 | 1 load demo | Monthly snapshot | unresolved value (Jun) | Unresolved value: $80.00 absolute | Unresolved value: $80.00 absolute | statements + labels | Yes |
| 239 | 1 load demo | Selected month's transactions | all rows (Jun) | 28 rows | 28 rows | statements + labels | Yes |
| 240 | 1 load demo | What If? | Scenario baseline income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 241 | 1 load demo | What If? | Scenario baseline net expenses (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 242 | 1 load demo | What If? | Scenario baseline surplus (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 243 | 1 load demo | Guess the Damage | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 244 | 1 load demo | Wrapped cards | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 245 | 1 load demo | Money Awards | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 246 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 247 | 4 after correction | Financial overview | Spending (Jun) | $2,293.55 spent | $2,293.55 spent | statements + labels | Yes |
| 248 | 4 after correction | Financial overview | Purchases (Jun) | 23 | 23 | statements + labels | Yes |
| 249 | 4 after correction | Financial overview | Refunds (Jun) | 0 | 0 | statements + labels | Yes |
| 250 | 4 after correction | Financial overview | Net recorded cash flow (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 251 | 4 after correction | Financial overview | average, gross and refunds (Jun) | Average purchase: $99.72 · Gross purchases $2,293.55, refunds $0.00 | Average purchase: $99.72 · Gross purchases $2,293.55, refunds $0.00 | statements + labels | Yes |
| 252 | 4 after correction | Financial overview | items left out (Jun) | 5 items excluded from spending (3 income, 2 transfer) | 5 items excluded from spending (3 income, 2 transfer) | statements + labels | Yes |
| 253 | 4 after correction | Financial overview | activity dates (Jun) | Data: Jun 1 - Jun 27, 2026 | Data: Jun 1 - Jun 27, 2026 | statements + labels | Yes |
| 254 | 4 after correction | Financial overview | spending by merchant (Jun) | 10 rows | 10 rows | statements + labels | Yes |
| 255 | 4 after correction | Financial overview | spending by category (Jun) | 13 rows | 13 rows | statements + labels | Yes |
| 256 | 4 after correction | Financial X-Ray | headline (Jun) | Spending, June 2026 — $2,293.55 | Spending, June 2026 — $2,293.55 | statements + labels | Yes |
| 257 | 4 after correction | Financial X-Ray | included rows (Jun) | 23 rows | 23 rows | statements + labels | Yes |
| 258 | 4 after correction | Financial X-Ray | excluded rows (Jun) | 5 rows | 5 rows | statements + labels | Yes |
| 259 | 4 after correction | Financial X-Ray | check line (Jun) | Included rows add up to $2,293.55 | Included rows add up to $2,293.55 | statements + labels | Yes |
| 260 | 4 after correction | Financial X-Ray | coverage dates (Jun) | Coverage: Jun 1 - Jun 27, 2026 | Coverage: Jun 1 - Jun 27, 2026 | statements + labels | Yes |
| 261 | 4 after correction | What If? fewer purchases | You'd save (Jun) | $376.32 | $376.32 | statements + labels | Yes |
| 262 | 4 after correction | What If? fewer purchases | average used (Jun) | average ALDI GROCERY purchase of $47.04 | average ALDI GROCERY purchase of $47.04 | statements + labels | Yes |
| 263 | 4 after correction | Spending trends | monthly chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 264 | 4 after correction | Spending trends | monthly chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 265 | 4 after correction | Spending trends | monthly chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 266 | 4 after correction | Spending trends | monthly chart: drawn values (Jun) | 4 match | 4 match | statements + labels | Yes |
| 267 | 4 after correction | Spending trends | monthly chart: months not known to be complete (Jun) | dashed | dashed | chart rule | Yes |
| 268 | 4 after correction | Spending trends | monthly table with changes (Jun) | 4 rows | 4 rows | statements + labels | Yes |
| 269 | 4 after correction | Spending trends | running total chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 270 | 4 after correction | Spending trends | running total chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 271 | 4 after correction | Spending trends | running total chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 272 | 4 after correction | Spending trends | running total chart: drawn values (Jun) | 18 match | 18 match | statements + labels | Yes |
| 273 | 4 after correction | Spending trends | running total table (Jun) | 18 rows | 18 rows | statements + labels | Yes |
| 274 | 4 after correction | Spending trends | month total sentence (Jun) | spending came to $2,293.55 | spending came to $2,293.55 | statements + labels | Yes |
| 275 | 4 after correction | Monthly snapshot | Verified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 276 | 4 after correction | Monthly snapshot | Net expenses (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 277 | 4 after correction | Monthly snapshot | Verified surplus (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 278 | 4 after correction | Monthly snapshot | net expenses formula (Jun) | $2,293.55 expenses - $0.00 refunds = $2,293.55 | $2,293.55 expenses - $0.00 refunds = $2,293.55 | statements + labels | Yes |
| 279 | 4 after correction | Monthly snapshot | unresolved value (Jun) | Unresolved value: $0.00 absolute | Unresolved value: $0.00 absolute | statements + labels | Yes |
| 280 | 4 after correction | Selected month's transactions | all rows (Jun) | 28 rows | 28 rows | statements + labels | Yes |
| 281 | 4 after correction | What If? | Scenario baseline income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 282 | 4 after correction | What If? | Scenario baseline net expenses (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 283 | 4 after correction | What If? | Scenario baseline surplus (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 284 | 4 after correction | Guess the Damage | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 285 | 4 after correction | Wrapped cards | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 286 | 4 after correction | Money Awards | held back, coverage not recorded (Jun) | not shown | not shown | missing coverage rule | Yes |
| 287 | 4 after correction | Ask Compass | What was my income in June 2026? (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 288 | 4 after correction | Ask Compass | What were my expenses in June 2026? (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 289 | 4 after correction | Ask Compass | chart for "What were my expenses in June 2026?": $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 290 | 4 after correction | Ask Compass | chart for "What were my expenses in June 2026?": axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 291 | 4 after correction | Ask Compass | chart for "What were my expenses in June 2026?": empty values (Jun) | gap | gap | chart rule | Yes |
| 292 | 4 after correction | Ask Compass | chart for "What were my expenses in June 2026?": drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 293 | 4 after correction | Ask Compass | How much did I spend on Groceries in June 2026? (Jun) | $233.89 | $233.89 | statements + labels | Yes |
| 294 | 4 after correction | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 295 | 4 after correction | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 296 | 4 after correction | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": empty values (Jun) | gap | gap | chart rule | Yes |
| 297 | 4 after correction | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 298 | 4 after correction | Ask Compass | Show my top 5 expenses in June 2026 (Jun) | $1,706.00 | $1,706.00 | statements + labels | Yes |
| 299 | 4 after correction | Ask Compass | What was my largest expense in June 2026? (Jun) | $1,706.00 | $1,275.00 | statements + labels | No (open) |
| 300 | 4 after correction | Ask Compass | What was my surplus in June 2026? (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 301 | 4 after correction | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 302 | 3 evidence | Ask Compass | What was my income in June 2026? (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 303 | 3 evidence | Ask Compass | What were my expenses in June 2026? (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 304 | 3 evidence | Ask Compass | chart for "What were my expenses in June 2026?": $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 305 | 3 evidence | Ask Compass | chart for "What were my expenses in June 2026?": axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 306 | 3 evidence | Ask Compass | chart for "What were my expenses in June 2026?": empty values (Jun) | gap | gap | chart rule | Yes |
| 307 | 3 evidence | Ask Compass | chart for "What were my expenses in June 2026?": drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 308 | 3 evidence | Ask Compass | How much did I spend on Groceries in June 2026? (Jun) | $233.89 | $233.89 | statements + labels | Yes |
| 309 | 3 evidence | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 310 | 3 evidence | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 311 | 3 evidence | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": empty values (Jun) | gap | gap | chart rule | Yes |
| 312 | 3 evidence | Ask Compass | chart for "How much did I spend on Groceries in June 2026?": drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 313 | 3 evidence | Ask Compass | Show my top 5 expenses in June 2026 (Jun) | $1,702.95 | $1,702.95 | statements + labels | Yes |
| 314 | 3 evidence | Ask Compass | What was my largest expense in June 2026? (Jun) | $1,702.95 | $1,275.00 | statements + labels | No (open) |
| 315 | 3 evidence | Ask Compass | What was my surplus in June 2026? (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 316 | 3 evidence | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 317 | 2 Wrapped | Wrapped | Classified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 318 | 2 Wrapped | Wrapped | Classified net expenses (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 319 | 2 Wrapped | Wrapped | Classified surplus (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 320 | 2 Wrapped | Wrapped | estimate chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 321 | 2 Wrapped | Wrapped | estimate chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 322 | 2 Wrapped | Wrapped | estimate chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 323 | 2 Wrapped | Wrapped | estimate chart: drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 324 | 2 Wrapped | Wrapped | estimate table (Jun) | 2 rows | 2 rows | statements + labels | Yes |
| 325 | 2 Wrapped | Wrapped | income sources (Jun) | 2 rows | 2 rows | statements + labels | Yes |
| 326 | 2 Wrapped | Wrapped | category award (Jun) | Groceries · 5 classified | Groceries · 5 classified | statements + labels | Yes |
| 327 | 2 Wrapped | Wrapped | Largest classified expense outflow (Jun) | $1,275.00 | $1,275.00 | statements + labels | Yes |
| 328 | 2 Wrapped | Wrapped | daily totals (Jun) | 17 rows | 17 rows | statements + labels | Yes |
| 329 | 2 Wrapped | Wrapped | row counts (Jun) | 28 imported rows in this month; 3 excluded | 28 imported rows in this month; 3 excluded | statements + labels | Yes |
| 330 | 2 Wrapped | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 331 | 5 Wrapped again | Wrapped | Classified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 332 | 5 Wrapped again | Wrapped | Classified net expenses (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 333 | 5 Wrapped again | Wrapped | Classified surplus (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 334 | 5 Wrapped again | Wrapped | estimate chart: $0 on the axis (Jun) | yes | yes | chart rule | Yes |
| 335 | 5 Wrapped again | Wrapped | estimate chart: axis labels (Jun) | dollars | dollars | chart rule | Yes |
| 336 | 5 Wrapped again | Wrapped | estimate chart: empty values (Jun) | gap | gap | chart rule | Yes |
| 337 | 5 Wrapped again | Wrapped | estimate chart: drawn values (Jun) | 2 match | 2 match | statements + labels | Yes |
| 338 | 5 Wrapped again | Wrapped | estimate table (Jun) | 2 rows | 2 rows | statements + labels | Yes |
| 339 | 5 Wrapped again | Wrapped | income sources (Jun) | 2 rows | 2 rows | statements + labels | Yes |
| 340 | 5 Wrapped again | Wrapped | category award (Jun) | Groceries · 5 classified | Groceries · 5 classified | statements + labels | Yes |
| 341 | 5 Wrapped again | Wrapped | Largest classified expense outflow (Jun) | $1,275.00 | $1,275.00 | statements + labels | Yes |
| 342 | 5 Wrapped again | Wrapped | daily totals (Jun) | 18 rows | 18 rows | statements + labels | Yes |
| 343 | 5 Wrapped again | Wrapped | row counts (Jun) | 28 imported rows in this month; 2 excluded | 28 imported rows in this month; 2 excluded | statements + labels | Yes |
| 344 | 5 Wrapped again | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 345 | 6 What If? | What If? | rent delta (Jun) | Rent delta = $1,475.00 - $1,275.00 = $200.00 | Rent delta = $1,475.00 - $1,275.00 = $200.00 | statements + labels | Yes |
| 346 | 6 What If? | What If? | Projected monthly surplus (Jun) | $1,431.45 | $1,431.45 | statements + labels | Yes |
| 347 | 6 What If? | What If? | difference from baseline (Jun) | ($1,631.45) = -$200.00. | ($1,631.45) = -$200.00. | statements + labels | Yes |
| 348 | 6 What If? | What If? | Six-month static extrapolation (Jun) | $8,588.70 | $8,588.70 | statements + labels | Yes |
| 349 | 6 What If? | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |

### Public demo

| # | Step | Screen | Element | Shown | Golden | Source | Match |
|---:|---|---|---|---|---|---|---|
| 350 | 1 load demo | Overview | Verified income (Jan) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 351 | 1 load demo | Overview | Net expenses (Jan) | $2,273.84 | $2,273.84 | statements + labels | Yes |
| 352 | 1 load demo | Overview | Verified surplus (Jan) | $1,426.16 | $1,426.16 | statements + labels | Yes |
| 353 | 1 load demo | Where it went | Net spending (Jan) | $2,273.84 | $2,273.84 | statements + labels | Yes |
| 354 | 1 load demo | Where it went | category list (Jan) | 6 rows | 6 rows | statements + labels | Yes |
| 355 | 1 load demo | Where it went | ring segments (Jan) | correct | correct | each category's share | Yes |
| 356 | 1 load demo | Surplus bars | amounts (Jan) | 6 match | 6 match | statements + labels | Yes |
| 357 | 1 load demo | Surplus bars | length and direction from $0 (Jan) | correct | correct | chart rule, measured on the page | Yes |
| 358 | 1 load demo | Surplus bars | missing months (Jan) | none | none | chart rule | Yes |
| 359 | 1 load demo | Overview | transfers left out (Jan) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 360 | 1 load demo | Overview | activity dates (Jan) | Activity dates 2026-01-01–2026-01-24 | Activity dates 2026-01-01–2026-01-24 | statements + labels | Yes |
| 361 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Jan) | none | none | statements + labels | Yes |
| 362 | 1 load demo | Overview | Verified income (Feb) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 363 | 1 load demo | Overview | Net expenses (Feb) | $2,373.11 | $2,373.11 | statements + labels | Yes |
| 364 | 1 load demo | Overview | Verified surplus (Feb) | $1,326.89 | $1,326.89 | statements + labels | Yes |
| 365 | 1 load demo | Where it went | Net spending (Feb) | $2,373.11 | $2,373.11 | statements + labels | Yes |
| 366 | 1 load demo | Where it went | category list (Feb) | 6 rows | 6 rows | statements + labels | Yes |
| 367 | 1 load demo | Where it went | ring segments (Feb) | correct | correct | each category's share | Yes |
| 368 | 1 load demo | Surplus bars | amounts (Feb) | 6 match | 6 match | statements + labels | Yes |
| 369 | 1 load demo | Surplus bars | length and direction from $0 (Feb) | correct | correct | chart rule, measured on the page | Yes |
| 370 | 1 load demo | Surplus bars | missing months (Feb) | none | none | chart rule | Yes |
| 371 | 1 load demo | Overview | transfers left out (Feb) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 372 | 1 load demo | Overview | activity dates (Feb) | Activity dates 2026-02-01–2026-02-26 | Activity dates 2026-02-01–2026-02-26 | statements + labels | Yes |
| 373 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Feb) | none | none | statements + labels | Yes |
| 374 | 1 load demo | Overview | Verified income (Mar) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 375 | 1 load demo | Overview | Net expenses (Mar) | $2,259.09 | $2,259.09 | statements + labels | Yes |
| 376 | 1 load demo | Overview | Verified surplus (Mar) | $1,440.91 | $1,440.91 | statements + labels | Yes |
| 377 | 1 load demo | Where it went | Net spending (Mar) | $2,259.09 | $2,259.09 | statements + labels | Yes |
| 378 | 1 load demo | Where it went | category list (Mar) | 6 rows | 6 rows | statements + labels | Yes |
| 379 | 1 load demo | Where it went | ring segments (Mar) | correct | correct | each category's share | Yes |
| 380 | 1 load demo | Surplus bars | amounts (Mar) | 6 match | 6 match | statements + labels | Yes |
| 381 | 1 load demo | Surplus bars | length and direction from $0 (Mar) | correct | correct | chart rule, measured on the page | Yes |
| 382 | 1 load demo | Surplus bars | missing months (Mar) | none | none | chart rule | Yes |
| 383 | 1 load demo | Overview | transfers left out (Mar) | 4 transfer(s) between your accounts, $680.00 in absolute value | 4 transfer(s) between your accounts, $680.00 in absolute value | statements + labels | Yes |
| 384 | 1 load demo | Overview | activity dates (Mar) | Activity dates 2026-03-01–2026-03-24 | Activity dates 2026-03-01–2026-03-24 | statements + labels | Yes |
| 385 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Mar) | none | none | statements + labels | Yes |
| 386 | 1 load demo | Overview | Verified income (Apr) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 387 | 1 load demo | Overview | Net expenses (Apr) | $2,239.12 | $2,239.12 | statements + labels | Yes |
| 388 | 1 load demo | Overview | Verified surplus (Apr) | $1,460.88 | $1,460.88 | statements + labels | Yes |
| 389 | 1 load demo | Where it went | Net spending (Apr) | $2,239.12 | $2,239.12 | statements + labels | Yes |
| 390 | 1 load demo | Where it went | category list (Apr) | 6 rows | 6 rows | statements + labels | Yes |
| 391 | 1 load demo | Where it went | ring segments (Apr) | correct | correct | each category's share | Yes |
| 392 | 1 load demo | Surplus bars | amounts (Apr) | 6 match | 6 match | statements + labels | Yes |
| 393 | 1 load demo | Surplus bars | length and direction from $0 (Apr) | correct | correct | chart rule, measured on the page | Yes |
| 394 | 1 load demo | Surplus bars | missing months (Apr) | none | none | chart rule | Yes |
| 395 | 1 load demo | Overview | transfers left out (Apr) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 396 | 1 load demo | Overview | activity dates (Apr) | Activity dates 2026-04-01–2026-04-24 | Activity dates 2026-04-01–2026-04-24 | statements + labels | Yes |
| 397 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Apr) | none | none | statements + labels | Yes |
| 398 | 1 load demo | Overview | Verified income (May) | $3,700.00 | $3,700.00 | statements + labels | Yes |
| 399 | 1 load demo | Overview | Net expenses (May) | $2,952.94 | $2,952.94 | statements + labels | Yes |
| 400 | 1 load demo | Overview | Verified surplus (May) | $747.06 | $747.06 | statements + labels | Yes |
| 401 | 1 load demo | Where it went | Net spending (May) | $2,952.94 | $2,952.94 | statements + labels | Yes |
| 402 | 1 load demo | Where it went | category list (May) | 6 rows | 6 rows | statements + labels | Yes |
| 403 | 1 load demo | Where it went | ring segments (May) | correct | correct | each category's share | Yes |
| 404 | 1 load demo | Surplus bars | amounts (May) | 6 match | 6 match | statements + labels | Yes |
| 405 | 1 load demo | Surplus bars | length and direction from $0 (May) | correct | correct | chart rule, measured on the page | Yes |
| 406 | 1 load demo | Surplus bars | missing months (May) | none | none | chart rule | Yes |
| 407 | 1 load demo | Overview | transfers left out (May) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 408 | 1 load demo | Overview | activity dates (May) | Activity dates 2026-05-01–2026-05-28 | Activity dates 2026-05-01–2026-05-28 | statements + labels | Yes |
| 409 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (May) | none | none | statements + labels | Yes |
| 410 | 1 load demo | Overview | Verified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 411 | 1 load demo | Overview | Net expenses (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 412 | 1 load demo | Overview | Verified surplus (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 413 | 1 load demo | Where it went | Net spending (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 414 | 1 load demo | Where it went | category list (Jun) | 6 rows | 6 rows | statements + labels | Yes |
| 415 | 1 load demo | Where it went | ring segments (Jun) | correct | correct | each category's share | Yes |
| 416 | 1 load demo | Surplus bars | amounts (Jun) | 6 match | 6 match | statements + labels | Yes |
| 417 | 1 load demo | Surplus bars | length and direction from $0 (Jun) | correct | correct | chart rule, measured on the page | Yes |
| 418 | 1 load demo | Surplus bars | missing months (Jun) | none | none | chart rule | Yes |
| 419 | 1 load demo | Overview | unresolved rows (Jun) | 1 unresolved transaction(s), $80.00 excluded | 1 unresolved transaction(s), $80.00 excluded | statements + labels | Yes |
| 420 | 1 load demo | Overview | transfers left out (Jun) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 421 | 1 load demo | Overview | activity dates (Jun) | Activity dates 2026-06-01–2026-06-27 | Activity dates 2026-06-01–2026-06-27 | statements + labels | Yes |
| 422 | 1 load demo | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 423 | 4 after correction | Overview | Verified income (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 424 | 4 after correction | Overview | Net expenses (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 425 | 4 after correction | Overview | Verified surplus (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 426 | 4 after correction | Where it went | Net spending (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 427 | 4 after correction | Where it went | category list (Jun) | 6 rows | 6 rows | statements + labels | Yes |
| 428 | 4 after correction | Where it went | ring segments (Jun) | correct | correct | each category's share | Yes |
| 429 | 4 after correction | Surplus bars | amounts (Jun) | 6 match | 6 match | statements + labels | Yes |
| 430 | 4 after correction | Surplus bars | length and direction from $0 (Jun) | correct | correct | chart rule, measured on the page | Yes |
| 431 | 4 after correction | Surplus bars | missing months (Jun) | none | none | chart rule | Yes |
| 432 | 4 after correction | Overview | transfers left out (Jun) | 2 transfer(s) between your accounts, $600.00 in absolute value | 2 transfer(s) between your accounts, $600.00 in absolute value | statements + labels | Yes |
| 433 | 4 after correction | Overview | activity dates (Jun) | Activity dates 2026-06-01–2026-06-27 | Activity dates 2026-06-01–2026-06-27 | statements + labels | Yes |
| 434 | 4 after correction | Source rows | income formula (Jun) | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | statements + labels | Yes |
| 435 | 4 after correction | Source rows | income rows (Jun) | 3 rows | 3 rows | statements + labels | Yes |
| 436 | 4 after correction | Source rows | expenses formula (Jun) | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | statements + labels | Yes |
| 437 | 4 after correction | Source rows | expenses rows (Jun) | 23 rows | 23 rows | statements + labels | Yes |
| 438 | 4 after correction | Source rows | surplus formula (Jun) | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | $3,925.00 income - $2,293.55 net expenses = $1,631.45 | statements + labels | Yes |
| 439 | 4 after correction | Source rows | surplus rows (Jun) | 26 rows | 26 rows | statements + labels | Yes |
| 440 | 4 after correction | Ask Compass | How much did I earn? (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 441 | 4 after correction | Ask Compass | What were my expenses? (Jun) | $2,293.55 | $2,293.55 | statements + labels | Yes |
| 442 | 4 after correction | Ask Compass | How much did I spend on groceries? (Jun) | $233.89 | $233.89 | statements + labels | Yes |
| 443 | 4 after correction | Ask Compass | What were my five largest expenses? (Jun) | $1,706.00 | $1,706.00 | statements + labels | Yes |
| 444 | 4 after correction | Ask Compass | What was my surplus? (Jun) | $1,631.45 | $1,631.45 | statements + labels | Yes |
| 445 | 4 after correction | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 446 | 3 evidence | Source rows | income formula (Jun) | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | statements + labels | Yes |
| 447 | 3 evidence | Source rows | income rows (Jun) | 3 rows | 3 rows | statements + labels | Yes |
| 448 | 3 evidence | Source rows | expenses formula (Jun) | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | statements + labels | Yes |
| 449 | 3 evidence | Source rows | expenses rows (Jun) | 22 rows | 22 rows | statements + labels | Yes |
| 450 | 3 evidence | Source rows | surplus formula (Jun) | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | $3,925.00 income - $2,213.55 net expenses = $1,711.45 | statements + labels | Yes |
| 451 | 3 evidence | Source rows | surplus rows (Jun) | 25 rows | 25 rows | statements + labels | Yes |
| 452 | 3 evidence | Ask Compass | How much did I earn? (Jun) | $3,925.00 | $3,925.00 | statements + labels | Yes |
| 453 | 3 evidence | Ask Compass | What were my expenses? (Jun) | $2,213.55 | $2,213.55 | statements + labels | Yes |
| 454 | 3 evidence | Ask Compass | How much did I spend on groceries? (Jun) | $233.89 | $233.89 | statements + labels | Yes |
| 455 | 3 evidence | Ask Compass | What were my five largest expenses? (Jun) | $1,702.95 | $1,702.95 | statements + labels | Yes |
| 456 | 3 evidence | Ask Compass | What was my surplus? (Jun) | $1,711.45 | $1,711.45 | statements + labels | Yes |
| 457 | 3 evidence | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 458 | 2 Wrapped | Wrapped | Classified income (Jun) | Classified income $3,925.00 | Classified income $3,925.00 | statements + labels | Yes |
| 459 | 2 Wrapped | Wrapped | Net expenses (Jun) | Net expenses $2,213.55 | Net expenses $2,213.55 | statements + labels | Yes |
| 460 | 2 Wrapped | Wrapped | Classified surplus (Jun) | Classified surplus $1,711.45 | Classified surplus $1,711.45 | statements + labels | Yes |
| 461 | 2 Wrapped | Wrapped | estimate result (Jun) | Under by $213.55. | Under by $213.55. | statements + labels | Yes |
| 462 | 2 Wrapped | Wrapped | income from NORTHSTAR DESIGN PAYROLL (Jun) | NORTHSTAR DESIGN PAYROLL$3,700.00 | NORTHSTAR DESIGN PAYROLL$3,700.00 | statements + labels | Yes |
| 463 | 2 Wrapped | Wrapped | income from FREELANCE LOGO PROJECT (Jun) | FREELANCE LOGO PROJECT$225.00 | FREELANCE LOGO PROJECT$225.00 | statements + labels | Yes |
| 464 | 2 Wrapped | Wrapped | card 4: Expense outflows (Jun) | Expense outflows $2,213.55 | Expense outflows $2,213.55 | statements + labels | Yes |
| 465 | 2 Wrapped | Wrapped | card 4: Refunds (Jun) | Refunds $0.00 | Refunds $0.00 | statements + labels | Yes |
| 466 | 2 Wrapped | Wrapped | card 4: Net expenses (Jun) | Net expenses $2,213.55 | Net expenses $2,213.55 | statements + labels | Yes |
| 467 | 2 Wrapped | Wrapped | award row count (Jun) | 5 classified expense/refund rows | 5 classified expense/refund rows | statements + labels | Yes |
| 468 | 2 Wrapped | Wrapped | largest expense (Jun) | OAK TERRACE APARTMENTS RENT · $1,275.00 | OAK TERRACE APARTMENTS RENT · $1,275.00 | statements + labels | Yes |
| 469 | 2 Wrapped | Wrapped | daily table (Jun) | 17 rows | 17 rows | statements + labels | Yes |
| 470 | 2 Wrapped | Wrapped | heatmap days (Jun) | 30 days match | 30 days match | statements + labels | Yes |
| 471 | 2 Wrapped | Wrapped | row count (Jun) | 28 imported transaction rows | 28 imported transaction rows | statements + labels | Yes |
| 472 | 2 Wrapped | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 473 | 5 Wrapped again | Wrapped | Classified income (Jun) | Classified income $3,925.00 | Classified income $3,925.00 | statements + labels | Yes |
| 474 | 5 Wrapped again | Wrapped | Net expenses (Jun) | Net expenses $2,293.55 | Net expenses $2,293.55 | statements + labels | Yes |
| 475 | 5 Wrapped again | Wrapped | Classified surplus (Jun) | Classified surplus $1,631.45 | Classified surplus $1,631.45 | statements + labels | Yes |
| 476 | 5 Wrapped again | Wrapped | estimate result (Jun) | Under by $293.55. | Under by $293.55. | statements + labels | Yes |
| 477 | 5 Wrapped again | Wrapped | income from NORTHSTAR DESIGN PAYROLL (Jun) | NORTHSTAR DESIGN PAYROLL$3,700.00 | NORTHSTAR DESIGN PAYROLL$3,700.00 | statements + labels | Yes |
| 478 | 5 Wrapped again | Wrapped | income from FREELANCE LOGO PROJECT (Jun) | FREELANCE LOGO PROJECT$225.00 | FREELANCE LOGO PROJECT$225.00 | statements + labels | Yes |
| 479 | 5 Wrapped again | Wrapped | card 4: Expense outflows (Jun) | Expense outflows $2,293.55 | Expense outflows $2,293.55 | statements + labels | Yes |
| 480 | 5 Wrapped again | Wrapped | card 4: Refunds (Jun) | Refunds $0.00 | Refunds $0.00 | statements + labels | Yes |
| 481 | 5 Wrapped again | Wrapped | card 4: Net expenses (Jun) | Net expenses $2,293.55 | Net expenses $2,293.55 | statements + labels | Yes |
| 482 | 5 Wrapped again | Wrapped | award row count (Jun) | 5 classified expense/refund rows | 5 classified expense/refund rows | statements + labels | Yes |
| 483 | 5 Wrapped again | Wrapped | largest expense (Jun) | OAK TERRACE APARTMENTS RENT · $1,275.00 | OAK TERRACE APARTMENTS RENT · $1,275.00 | statements + labels | Yes |
| 484 | 5 Wrapped again | Wrapped | daily table (Jun) | 18 rows | 18 rows | statements + labels | Yes |
| 485 | 5 Wrapped again | Wrapped | heatmap days (Jun) | 30 days match | 30 days match | statements + labels | Yes |
| 486 | 5 Wrapped again | Wrapped | row count (Jun) | 28 imported transaction rows | 28 imported transaction rows | statements + labels | Yes |
| 487 | 5 Wrapped again | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 488 | 6 What If? | What If? | projected surplus (Jun) | $1,431.45 | $1,431.45 | statements + labels | Yes |
| 489 | 6 What If? | What If? | six months (Jun) | $8,588.70 | $8,588.70 | statements + labels | Yes |
| 490 | 6 What If? | What If? | change from baseline (Jun) | -$200.00 change from your historical baseline | -$200.00 change from your historical baseline | statements + labels | Yes |
| 491 | 6 What If? | What If? | rent delta (Jun) | Rent delta (subtract)$200.00 | Rent delta (subtract)$200.00 | statements + labels | Yes |
| 492 | 6 What If? | Every amount on the page | unknown or badly formatted amounts (Jun) | none | none | statements + labels | Yes |
| 493 | surplus bar test file | Surplus bars | amounts (Jun) | 4 match | 4 match | statements + labels | Yes |
| 494 | surplus bar test file | Surplus bars | length and direction from $0 (Jun) | correct | correct | chart rule, measured on the page | Yes |
| 495 | surplus bar test file | Surplus bars | missing months (Jun) | No data, 2 mo. | No data, 2 mo. | chart rule | Yes |
| 496 | phone width | overview at 390 px | amounts cut off or overlapping (Jun) | none | none | measured on the page | Yes |
| 497 | phone width | wrapped at 390 px | amounts cut off or overlapping (Jun) | none | none | measured on the page | Yes |
| 498 | phone width | ask at 390 px | amounts cut off or overlapping (Jun) | none | none | measured on the page | Yes |
| 499 | phone width | whatif at 390 px | amounts cut off or overlapping (Jun) | none | none | measured on the page | Yes |

### Dashboard

| # | Step | Screen | Element | Shown | Golden | Source | Match |
|---:|---|---|---|---|---|---|---|
| 500 | dashboard | Scores | finance accuracy | 100/100 | 100/100 | counted from the cases | Yes |
| 501 | dashboard | Scores | finance accuracy interval | 96.3–100.0% | 96.3–100.0% | Wilson formula | Yes |
| 502 | dashboard | Scores | unverified numbers shown | 0 | 0 | release_checks.json | Yes |
| 503 | dashboard | Scores | answers checked and claims blocked | across 43 recorded test answers; 20 unsupported claims blocked | across 43 recorded test answers; 20 unsupported claims blocked | release_checks.json | Yes |
| 504 | dashboard | Scores | open P0/P1 finance bugs | 2 | 2 | counted in finance_bugs.json | Yes |
| 505 | dashboard | Accuracy by category | number of categories | 11 | 11 | counted from the cases | Yes |
| 506 | dashboard | Accuracy by category | Monthly totals | 15/15, 79.6–100.0% | 15/15, 79.6–100.0% | counted from the cases + Wilson formula | Yes |
| 507 | dashboard | Accuracy by category | Merchant totals | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 508 | dashboard | Accuracy by category | Category totals | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 509 | dashboard | Accuracy by category | Refunds | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 510 | dashboard | Accuracy by category | Transfers | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 511 | dashboard | Accuracy by category | Unknown rows | 8/8, 67.6–100.0% | 8/8, 67.6–100.0% | counted from the cases + Wilson formula | Yes |
| 512 | dashboard | Accuracy by category | Rounding | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 513 | dashboard | Accuracy by category | Boundaries | 7/7, 64.6–100.0% | 7/7, 64.6–100.0% | counted from the cases + Wilson formula | Yes |
| 514 | dashboard | Accuracy by category | Missing and partial months | 10/10, 72.2–100.0% | 10/10, 72.2–100.0% | counted from the cases + Wilson formula | Yes |
| 515 | dashboard | Accuracy by category | Corrections | 5/5, 56.6–100.0% | 5/5, 56.6–100.0% | counted from the cases + Wilson formula | Yes |
| 516 | dashboard | Accuracy by category | What If? and Guess | 5/5, 56.6–100.0% | 5/5, 56.6–100.0% | counted from the cases + Wilson formula | Yes |
| 517 | dashboard | Error tables | question router cells | match | match | robustness_results.json | Yes |
| 518 | dashboard | Error tables | question router score | 44 of 56 | 44 of 56 | added up from the cells | Yes |
| 519 | dashboard | Error tables | answer state cells | match | match | robustness_results.json | Yes |
| 520 | dashboard | Error tables | answer state score | 95 of 107 | 95 of 107 | added up from the cells | Yes |
| 521 | dashboard | Ranking test | A: full rules | 0.00 / 0.00 / 4.43 / 0 of 21 | 0.00 / 0.00 / 4.43 / 0 of 21 | averaged from its months | Yes |
| 522 | dashboard | Ranking test | B: no duplicate removal | 2.29 / 0.00 / 5.00 / 21 of 21 | 2.29 / 0.00 / 5.00 / 21 of 21 | averaged from its months | Yes |
| 523 | dashboard | Ranking test | C: no evidence minimum | 0.00 / 0.29 / 4.71 / 5 of 21 | 0.00 / 0.29 / 4.71 / 5 of 21 | averaged from its months | Yes |
| 524 | dashboard | Ranking test | D: size of change only | 0.00 / 0.00 / 4.43 / 0 of 21 | 0.00 / 0.00 / 4.43 / 0 of 21 | averaged from its months | Yes |
| 525 | dashboard | Run details | commit 1 | 8a0f8d847d96b4049f5cf366c5f41fca5673a176 | 8a0f8d847d96b4049f5cf366c5f41fca5673a176 | its results file | Yes |
| 526 | dashboard | Run details | commit 2 | 8a0f8d847d96b4049f5cf366c5f41fca5673a176 | 8a0f8d847d96b4049f5cf366c5f41fca5673a176 | its results file | Yes |
| 527 | dashboard | Run details | commit 3 | 461dd6a9f2955602162cb03a7542469de7f34a3f | 461dd6a9f2955602162cb03a7542469de7f34a3f | its results file | Yes |
| 528 | dashboard | Run details | commit 4 | 9ae0b620558d6ca090d8f9ede648c500a9862094 | 9ae0b620558d6ca090d8f9ede648c500a9862094 | its results file | Yes |
