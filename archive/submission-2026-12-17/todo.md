# Gate 3–4 Test Repair TODO

## Root cause found

- [x] Repair the local Python environment before changing application code.
  The first failure occurs while importing `compass.tool_contracts`, before the
  Streamlit app renders:
  `pydantic_core/_pydantic_core.cpython-312-darwin.so` is an `x86_64` binary,
  but the current Python process requires `arm64/arm64e`.
- [x] Use the existing project ARM64 virtual environment at `.venv-arm64`.
- [x] Confirm that Python, pip, and the installed `pydantic-core` all use the
  same architecture; `pip check` reports no broken requirements.

Suggested checks:

```bash
python -c "import platform, sys; print(platform.machine()); print(sys.executable)"
python -c "import pydantic_core; print(pydantic_core.__file__)"
file "$(python -c 'import pydantic_core; print(pydantic_core.__file__)')"
```

## Verification order

- [x] Run the first test again:
  `pytest -x -vv tests/python/test_awards_app.py`
- [x] Fix the initial month-selector contract mismatch: the test requests
  Streamlit widget key `overview_month`, but the rendered app exposes
  `summary_month`. The main app now uses the canonical `overview_month` key.
- [x] Run the focused Gate 3 suites:
  `pytest -q tests/python/test_awards_app.py tests/python/test_guess_app.py tests/python/test_what_if_app.py tests/python/test_claims.py tests/python/test_confessional.py`
  Result: **115 passed, 28 failed**. The month selector is found; remaining
  failures are missing Wrapped/Guess/What If UI and Confessional database APIs.
- [x] Run the Gate 4/UI suites:
  `pytest -q tests/python/test_card_xray_app.py tests/python/test_xray_app.py tests/python/test_overview_app.py tests/python/test_trends_app.py tests/python/test_contracts_app.py`
-  Result: **3 passed, 38 failed**. The app renders the legacy Monthly snapshot
  instead of the expected Wrapped/X-Ray/Overview/Trends surfaces.
- [x] Run the complete Python test suite and record remaining failures.
  Result: **1,520 passed, 72 failed**.

## Newly confirmed blockers

- [x] Restore the Gate 3/4 renderers in `app.py` by reusing OmApp's Overview,
  Wrapped cards, Awards, Guess, What If?, Trends, and X-Ray implementation.
- [x] Integrate the Gate 4 Overview/Trends/X-Ray surfaces into the active Home
  route and expose `show_overview` for the AppTest contract.
- [x] Implement the missing Confessional database API (`list_user_context`,
  `save_user_context`, deletion, and clear-all integration). Confessional tests
  now pass: **4 passed**.
- [x] Reconcile legacy Phase 1–5 widget keys and routes with the Gate 3/4
  canonical UI without breaking existing passing tests.
- [x] Resolve the remaining focused UI failures and rerun the complete suite.

## If failures remain after the environment fix

- [x] Capture the first complete traceback; do not infer a schema mismatch from
  the redacted Streamlit exception alone.
- [x] Compare the producer/consumer contracts for `overview`, `sources`,
  `result_id`, `amount`, `period`, and evidence status.
- [x] Fix the remaining contract mismatches in the shared result adapters rather than
  adapter, rather than adding per-screen fallbacks.
- [x] Preserve fail-closed behavior for missing, stale, partial, or invalid
  evidence; never display fabricated monetary values.
- [x] Re-run all Gate 3–4 tests and attach the passing test output as evidence:
  **1,592 passed in 38.74s**.

## Definition of done

- [x] The app imports and renders under the supported local Python/CPU
  architecture.
- [x] No Streamlit import exception occurs in AppTest.
- [x] All Gate 3 Wrapped features pass their tests.
- [x] All Gate 4 provenance, reconciliation, privacy, partial-period, and
  failure-state tests pass.
- [x] Any remaining failures have a documented traceback, owner, and fix.
  No failures remain: the full suite reports **1,592 passed**.
