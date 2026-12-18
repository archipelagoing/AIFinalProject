# Benchmark robustness (CMP-1128-D2-01)

<!-- Written by scripts/robustness/run_robustness.py. Edit the script, not this file. -->

## Finance accuracy

95% intervals. Wilson: Wilson score interval. Bootstrap: percentile method, resampling cases with replacement, 10,000 resamples, seed 42. Raw counts: `scripts/robustness/raw/bootstrap_counts.csv`.

| Category | Passed | Wilson | Bootstrap | Small sample |
|---|---:|---:|---:|---|
| **overall** | 100/100 | 96.3-100.0% | 100.0-100.0% |  |
| monthly_totals | 15/15 | 79.6-100.0% | 100.0-100.0% | yes |
| merchant_totals | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| category_totals | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| refunds | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| transfers | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| unknown_rows | 8/8 | 67.6-100.0% | 100.0-100.0% | yes |
| rounding | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| boundaries | 7/7 | 64.6-100.0% | 100.0-100.0% | yes |
| missing_partial | 10/10 | 72.2-100.0% | 100.0-100.0% | yes |
| corrections | 5/5 | 56.6-100.0% | 100.0-100.0% | yes |
| what_if_guess | 5/5 | 56.6-100.0% | 100.0-100.0% | yes |

## Router: tool needed vs tool picked

44/56 correct, Wilson 66.2-87.3%. Wrong tool used: 0. Right tool, wrong month, category or count: 1. Answerable questions turned away: 12.

| Expected \ actual | get_income | get_expenses | get_category_spending | get_largest_expenses | get_surplus | unsupported | missing_month |
|---|---:|---:|---:|---:|---:|---:|---:|
| get_income | 5 | 0 | 0 | 0 | 0 | 3 | 0 |
| get_expenses | 0 | 6 | 0 | 0 | 0 | 2 | 0 |
| get_category_spending | 0 | 0 | 5 | 0 | 0 | 3 | 0 |
| get_largest_expenses | 0 | 0 | 0 | 6 | 0 | 2 | 0 |
| get_surplus | 0 | 0 | 0 | 0 | 6 | 2 | 0 |
| unsupported | 0 | 0 | 0 | 0 | 0 | 10 | 0 |
| missing_month | 0 | 0 | 0 | 0 | 0 | 0 | 6 |

| Case | Question | Expected | Picked |
|---|---|---|---|
| Q05 | What were my earnings in March 2026? | get_income | unsupported |
| Q06 | How much money came in during June 2026? | get_income | unsupported |
| Q07 | How much was I paid in April 2026? | get_income | unsupported |
| Q13 | What did I spend in July 2026? | get_expenses | unsupported |
| Q14 | How much money went out in August 2026? | get_expenses | unsupported |
| Q22 | What did I spend on Groceries in May 2026? | get_category_spending | unsupported |
| Q23 | How much went to restaurants in September 2026? | get_category_spending | unsupported |
| Q24 | Grocery spending in May 2026 | get_category_spending | unsupported |
| Q29 | What was my largest expense in June 2026? | get_largest_expenses | get_largest_expenses |
| Q30 | Show me my 5 biggest expenses in July 2026 | get_largest_expenses | unsupported |
| Q31 | What did I spend the most on in May 2026? | get_largest_expenses | unsupported |
| Q37 | How much did I have left over in May 2026? | get_surplus | unsupported |
| Q38 | What did I save in April 2026? | get_surplus | unsupported |

## Grounding: state expected vs state shown

95/107 correct. Wrongly shown as source-backed: 0 (must be 0). Held back although answerable: 12.

| Expected \ actual | source_backed | insufficient_evidence | unsupported_question | missing_coverage |
|---|---:|---:|---:|---:|
| source_backed | 50 | 0 | 12 | 0 |
| insufficient_evidence | 0 | 21 | 0 | 0 |
| unsupported_question | 0 | 0 | 14 | 0 |
| missing_coverage | 0 | 0 | 0 | 10 |

## Limitations

- The benchmark is not a fresh test: import rules were corrected after its first run, using the same cases.
- The intervals describe a different set of similar questions, not errors in bank data or other kinds of questions.
- When every case passes, the bootstrap can only return 100%. The Wilson interval is the one to use.
- The router questions were written by one developer, so their score is not an estimate for real users.

## Run

- Commit `9ae0b620558d6ca090d8f9ede648c500a9862094`
- Data `8276c565e5f83cc78492a91400355c3af7a37a5210afb7170ce6c2e66d472981`
- Python 3.14.8, Windows AMD64, 2026-12-17T07:46:24+00:00
