# Bug table: CMP-1126-D2-04 (scenario and award bug fixes)

Severity: **P0** = wrong dollar amount. **P1** = crash, missing source, wrong label or unstable result.

## Fixed

| ID | Severity | Bug | Fix | Test |
|---|---|---|---|---|
| D2-19-01 | P1 | "Transfer to Savings" was imported as unknown, not as a transfer. Totals were right, but the exclusion reason was wrong. | Match "transfer to/from savings" | `test_import_label[D2-19-01…]`, B046–B051 |
| D2-19-02 | P0 | Uber was imported as unknown, so it was missing from spending. | Uber = Transportation. Uber Eats stays unknown until reviewed. | `test_import_label[D2-19-02…]`, B022, B025, B030 |
| D2-19-03 | P0 | Whole Foods was imported as unknown, so it was missing from spending. | Whole Foods = Groceries | `test_import_label[D2-19-03…]`, B023, B031 |
| D2-19-04 | P0 | Amazon refunds were imported as unknown, so spending was too high. | Positive "Amazon refund/return" = refund, Shopping | `test_import_label[D2-19-04…]`, B043, B044 |
| D2-19-05 | P1 | The privacy audit crashed on Windows. | Read files as UTF-8 | `test_privacy_audit_reads_files_as_utf8` |

Cases B006–B015 and B035 failed because of D2-19-02 and D2-19-03 together.

The label fixes are in both `compass/classification.py` and `docs/engine.js`. Both are tested against the same list, `tests/python/fixtures/golden_import_labels.json`.

Labels are set at import. Rows that are already in a database keep their old label until they are corrected, or deleted and imported again.

## Known edges from the guide: already correct, now locked by tests

| Edge | Result | Test |
|---|---|---|
| 1. Big Ticket picks the largest expense | Amazon $40.00 (T3) | `test_edge_1_…` |
| 2. What If? with k = 0 | "You'd save $0.00" | `test_edge_2_…` |
| 3. What If? with no purchases | `no_data`, no amount | `test_edge_3_…` |
| 4. What If? with k = -1 | "You'd spend extra $12.00" | `test_edge_4_…` |
| 5. Guess with $0 actual | Relative error "n/a" | `test_edge_5_…` |
| 6. Guess in a net-refund month | Not offered | `test_edge_6_…` |
| 7. Most Loyal with one visit each | No award | `test_edge_7_…` |
| 8. Award ties | Same winner in any row order | `test_edge_8_…` |
| 9. Every result has a source | Sources exist and add up | `test_edge_9_…` |
| 10. Rent +$200 in the browser demo | $747.06 becomes $547.06 | `tests/bugfixes.test.js` |

## Still open

| Item | Severity | Who decides |
|---|---|---|
| CSV import saves no coverage record, so awards and Guess are not offered for imported months. | P1 | Dev 1 |
| What If? and Guess show their source rows but do not save evidence rows. | P1 if saving is required | Dev 2 + reviewers |
| `test_clean_ui_release_story_and_confirmed_delete` fails on Windows only (see the Dev 4 question in the ticket log). | Test only | Dev 4 |
