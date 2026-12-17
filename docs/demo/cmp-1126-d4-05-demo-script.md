# CMP-1126-D4-05 · 10-minute release-candidate demo

Use a fresh browser profile and the local `docs/` server. The demo uses only the bundled fictional statements.

| Time | Scripted action | Expected evidence |
|---|---|---|
| 0:00–1:00 | Open the app with empty browser storage. | Starting-point empty state shows the three-step local onboarding path and no invented totals. |
| 1:00–2:00 | Activate **Explore fictional demo**. | Buttons become busy; progress announces preparation, local validation, and rendering; both statements load together. |
| 2:00–3:00 | Select May 2026 and review Overview. | Verified metrics appear with the persistent coverage warning; the page remains browser-local. |
| 3:00–4:00 | Open Transactions and inspect a source row. | Source values and classification are visible; no source data is rewritten by navigation. |
| 4:00–5:30 | Open Ask Compass and ask “What were my expenses?” | Loading state resolves to deterministic result, formula, warning, and source evidence. |
| 5:30–6:30 | Open What If? and submit the default rent scenario. | Scenario is labeled illustrative and does not claim a bank balance or financial advice. |
| 6:30–7:30 | Open Wrapped and advance through cards. | Story progress is navigable and remains tied to imported activity. |
| 7:30–8:30 | Resize to a narrow viewport and use keyboard Tab/Enter. | Navigation, onboarding actions, tables, and chat controls remain reachable and readable. |
| 8:30–9:15 | Trigger a failed/unsupported question or unavailable import. | Error state is announced, no amount is estimated, and recovery guidance remains visible. |
| 9:15–10:00 | Open privacy, clear browser data, and reload. | Data clears locally; the empty onboarding state returns without external calls. |

## Verification

Run `npm test`. The release gate requires all tests to pass; attach the resulting test output and the JSON artifact alongside reviewer sign-off.
