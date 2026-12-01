# Gate 2 Re-integration TODO

## Integration decision

The current branch keeps the newer Gate 2 application shell as the source of truth. Preserve these Gate 2 systems when re-integrating later work:

- `compass/overview.py` and `show_overview()` in `app.py`.
- `compass/xray.py` and `show_xray()` in `app.py`.
- `compass/tool_contracts.py`, `compass/tools.py`, `compass/evidence.py`, and the JSON contracts under `contracts/`.
- Period comparison, coverage, reconciliation, chart, and source-evidence behavior.
- The `ask_tone` selector and current deterministic chat result flow.
- Existing Gate 2 app/integration tests and browser artifacts.

The earlier standalone Dev 3 `chat_safety.py` implementation and test were removed from this integration branch because they conflicted with the newer Gate 2 `app.py` shell. Dev 3 work is not discarded conceptually; it is documented here for a later focused port.

## Re-integrate Dev 3 chat safety into the Gate 2 app

- [ ] Add safe failure-state helpers to the current app without replacing `app.py` wholesale.
- [ ] Preserve the existing overview, X-Ray, tool-contract, evidence, period, chart, and tone integrations.
- [ ] Add explicit states for invalid tool, unavailable data, uncertainty/abstention, timeout, and runtime failure.
- [ ] Add a loading state around local routing.
- [ ] Preserve the submitted question after failure.
- [ ] Never render a monetary metric when routing or execution fails.
- [ ] Keep the current `Local AI router off; deterministic routing` caption behavior.
- [ ] Keep the current `ask_tone` selector and deterministic answer amount unchanged when tone changes.
- [ ] Add focused safety tests to the current test suite, preferably as pure state-classification tests plus Streamlit AppTest coverage.
- [ ] Re-run the full suite and browser smoke after integration.

## Gate 2 verification baseline

- [ ] Run `.venv-arm64/bin/python -m pytest -q`.
- [ ] Run `python scripts/release_smoke.py --record` with the arm64 Playwright environment.
- [ ] Verify overview, X-Ray, period comparison, evidence IDs, chat, tone, correction, deletion, and mobile/reduced-motion behavior.
- [ ] Attach the smoke report, screenshots/recording, test output, and reviewer sign-off.

## Remaining project work

- [ ] Complete Dev 2 human review and cross-owner sign-off for Dev 3 SFT examples.
- [ ] Complete Gate 3 Wrapped Alpha work.
- [ ] Run the actual LoRA/QLoRA fine-tuning job and save the adapter/checkpoint.
- [ ] Run locked base-versus-tuned evaluation.
- [ ] Complete Wrapped, Confessional, What If?, pig, and full beta integration.
- [ ] Complete final release benchmarks, privacy/offline audit, usability pilot, accessibility review, and ACL report.
