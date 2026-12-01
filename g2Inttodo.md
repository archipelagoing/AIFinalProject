# Gate 1 & Gate 2 Integration Rubric

This is the integration checklist for the four development tracks. A checked item means the implementation or verification is present in the current `gate2all` worktree. A remaining unchecked item is a real integration, evidence, review, or polish task—not a claim that the underlying code does not exist.

## Integration rules

- [x] Local-first storage and synthetic fixtures remain the source of truth.
- [x] Monetary values use deterministic integer-cent calculations.
- [x] The SLM may route only approved tools; it does not calculate monetary values.
- [x] Tool arguments and results are schema-validated.
- [x] Evidence IDs/source rows are retained for displayed financial claims.
- [x] No arbitrary network or tool access is introduced.
- [x] No real user statements are used for training or fixtures.
- [ ] Final cross-owner sign-offs, PR links, and evidence links are recorded for every ticket.

## Gate 1 — Foundations

### Dev 1 — Data, imports, privacy

#### CMP-1112-D1-01 — Repository and shared API contract

- [x] Repository structure and shared contracts established.
- [x] Shared data/API expectations documented for all developers.
- [x] Contract compatibility checked by the current test suite.
- [ ] Record formal cross-owner sign-off and PR/evidence links.

#### CMP-1112-D1-02 — Synthetic two-persona dataset

- [x] Synthetic checking/savings fixtures exist.
- [x] Fixtures support deterministic monthly spending and cash-flow journeys.
- [x] Fixture data is fictional-only and suitable for browser smoke tests.
- [ ] Attach the final dataset artifact and review record.

#### CMP-1112-D1-03 — CSV import and preview endpoint

- [x] CSV import and validation are implemented.
- [x] Atomic rejection prevents invalid statements from partially importing.
- [x] Import reporting exposes accepted, rejected, duplicate, and warning states.
- [x] Imported source-row identity is preserved for evidence.
- [ ] Complete formal API-contract sign-off.

#### CMP-1112-D1-04 — PDF import and unsupported-file UX

- [x] Unsupported-file and import-failure paths are represented in the application.
- [x] Failure states avoid fabricating imported records.
- [ ] Re-run and attach explicit PDF/unsupported-file screenshots or JSON evidence.
- [ ] Record reviewer sign-off.

#### CMP-1112-D1-05 — Privacy and deletion vertical slice

- [x] Local database and privacy controls are present.
- [x] Clear/delete flow is implemented and exercised by smoke coverage.
- [x] Deletion survives reload/restart verification.
- [ ] Attach the final deletion artifact and sign-off.

### Dev 2 — Deterministic finance and overview

#### CMP-1112-D2-01 — SQLite schema and seed

- [x] SQLite schema, migrations/initialization, foreign keys, and seed paths exist.
- [x] Account, import, transaction, correction, conversation, and evidence data can be persisted.
- [x] Synthetic seed data supports the Gate 1/Gate 2 journey.
- [ ] Record schema review and final artifact link.

#### CMP-1112-D2-02 — Monetary conventions and golden tests

- [x] Signed integer cents and transaction-type conventions are implemented.
- [x] Income, refunds, transfers, exclusions, periods, and currencies have deterministic handling.
- [x] Golden/edge-case tests cover the monetary rules.
- [ ] Attach the reviewer-approved golden-fixture report.

#### CMP-1112-D2-03 — Core spending tool endpoints

- [x] Merchant/category totals, counts, averages, and net cash flow are implemented.
- [x] Results reconcile to source transactions.
- [x] Tool results expose deterministic result/evidence identifiers.
- [ ] Record formal cross-owner sign-off.

#### CMP-1112-D2-04 — Tool schemas and evidence IDs

- [x] Approved tool schemas exist for transaction, merchant, category, and explanation flows.
- [x] Invalid arguments and unknown tools are rejected.
- [x] Evidence references resolve to local source rows.
- [x] User-visible invalid-tool/evidence error behavior exists.
- [ ] Attach the final schema-validation artifact and sign-off.

#### CMP-1112-D2-05 — Financial overview frontend card

- [x] Overview displays deterministic spending, purchase, refund, and cash-flow values.
- [x] Merchant/category tables and exclusions are exposed.
- [x] Coverage and source IDs are shown.
- [x] Overview is connected to imported data rather than mocked values.
- [x] Finish visual integration of the Dev 2 design system in the live Streamlit shell.

### Dev 3 — SLM and chat foundation

#### CMP-1112-D3-01 — Colab hardware and training decision

- [x] Local/ARM64 environment decision is documented.
- [x] `.venv-arm64` is available for the supported runtime.
- [ ] Attach final reproducibility/environment metadata.

#### CMP-1112-D3-02 — Benchmark set and leakage policy

- [x] Synthetic benchmark/leakage boundaries are documented.
- [x] No real user statements are used.
- [ ] Attach the final benchmark and leakage review artifact.

#### CMP-1112-D3-03 — Baseline SLM runtime

- [x] Local Ollama/SLM routing surface exists.
- [x] Routing is constrained to approved tools and non-numeric language generation.
- [x] Deterministic tools remain responsible for exact numbers.
- [ ] Record final model/runtime reproducibility evidence.

#### CMP-1112-D3-04 — Wrapped story specification

- [x] Story/tone expectations are documented in the planning materials.
- [ ] Validate the specification against the current Gate 2 chat and future Gate 3 work.

#### CMP-1112-D3-05 — Chat frontend first slice

- [x] Chat question submission and deterministic result rendering exist.
- [x] Tone selector and local-router status are present.
- [x] Chat evidence/source-row display is present.
- [x] Complete final visual polish in the live Streamlit shell.

### Dev 4 — Design, navigation, parser, smoke

#### CMP-1112-D4-01 — Compass design system

- [x] Design tokens, typography, color, responsive rules, and accessibility conventions exist in the repository.
- [x] Wire the polished design system into the live Streamlit app through the shared CSS and Streamlit bridge in `app.py`.

#### CMP-1112-D4-02 — Navigation and import flow

- [x] Application navigation/import flow exists in the current shell.
- [x] Empty, imported, duplicate, invalid, and privacy states are represented.
- [x] Complete visual consistency pass across all states covered by the live shell and browser smoke.

#### CMP-1112-D4-03 — Chat visual language

- [x] Chat message, evidence, loading, uncertainty, and error styles are defined.
- [x] Current app has safe chat states and tone controls.
- [x] Apply and visually verify the intended styles in the live Streamlit rendering.

#### CMP-1112-D4-04 — Constrained tool-call parser

- [x] Tool routing is constrained and schema-validated.
- [x] Unsupported/malformed requests fail closed.
- [ ] Attach parser contract artifact and reviewer sign-off.

#### CMP-1112-D4-05 — End-to-end smoke harness

- [x] Browser smoke harness exists and records evidence.
- [x] ARM64 Playwright Chromium setup is documented.
- [x] Local fictional-data smoke journey passes.
- [ ] Attach the latest recorded smoke artifact to the integration PR.

## Gate 2 — Vertical Slice

### Dev 1 — Review, correction, duplicate handling

#### CMP-1114-D1-01 — Transaction review and correction UI

- [x] Imported rows can be reviewed and corrected.
- [x] Corrections preserve original source data and source identity.
- [x] Corrected values flow through overview, chat, and X-Ray evidence.
- [x] Browser smoke verifies correction behavior.
- [x] Complete final visual polish; reviewer sign-off remains tracked separately.

#### CMP-1114-D1-02 — Duplicate import detection

- [x] Identical statement detection is implemented, including renamed-file handling.
- [x] Duplicate imports retain existing records and report the duplicate state.
- [x] Smoke coverage exercises duplicate-safe behavior.
- [ ] Attach the dedicated duplicate-import artifact.

#### CMP-1114-D1-03 — Integration test: upload to chart

- [x] Upload/import results feed deterministic overview/chart data.
- [x] Gate 2 browser smoke covers import through chart/overview behavior.
- [x] Temporary database and fictional-only guarantees are recorded.
- [ ] Attach final integration screenshot/JSON and sign-off.

### Dev 2 — Periods, X-Ray, UI contracts

#### CMP-1114-D2-01 — Period comparison tools

- [x] Period comparison and category trend tools exist.
- [x] Missing, partial, and no-baseline periods are disclosed.
- [x] Zero-denominator behavior is deterministic.
- [x] Contract fixtures and tests pass.
- [x] Finish presentation polish in the live Streamlit shell.

#### CMP-1114-D2-02 — Financial X-Ray panel

- [x] X-Ray lists included source transactions, exclusions, coverage, and reconciliation.
- [x] Stale, missing-evidence, and reconciliation-error states exist.
- [x] Source IDs and source rows are available where supported.
- [x] Browser smoke verifies X-Ray after correction.
- [x] Replace the current utilitarian rendering with the intended Dev 2/Dev 4 visual panel treatment.

#### CMP-1114-D2-03 — Tool-to-UI contract tests

- [x] JSON schemas and recorded contract fixtures exist.
- [x] Contract drift checks are implemented.
- [x] Full Python suite passes on ARM64 (`941 passed` at last verification).
- [ ] Attach CI output, contract artifact links, and reviewer sign-off.

### Dev 3 — Tool conversation, data pipeline, safety

#### CMP-1114-D3-01 — End-to-end tool conversation

- [x] SLM → approved tool → deterministic result → grounded response → chat UI flow works.
- [x] Monthly total, category/merchant, and comparison/X-Ray question shapes are covered.
- [x] Tool arguments are validated and numerical claims are tool-backed.
- [x] Unsupported, ambiguous, malformed, unavailable, and out-of-range requests fail safely.
- [x] Browser smoke records a successful chat/evidence flow.
- [ ] Attach conversation traces, PR, and cross-owner review.

#### CMP-1114-D3-02 — Training data pipeline

- [x] SFT JSONL pipeline/schema work is present in the project planning and training areas.
- [x] Tool traces, empathetic variants, uncertainty, and tone variants are specified.
- [x] Complete deeper semantic near-duplicate scanning using token, bigram, and character similarity.
- [ ] Complete independent human/Dev 2 review of financial examples.
- [x] Generate dataset summary, split manifest, leakage report, and Dev 2 review packet.
- [ ] Attach PR and obtain independent human/Dev 2 review and sign-offs.

#### CMP-1114-D3-03 — Chat safety UX

- [x] Invalid-tool, unavailable-data, uncertainty, timeout, and runtime-failure states are classified.
- [x] Loading state and fail-closed rendering are integrated without replacing the Gate 2 shell.
- [x] Submitted questions are preserved on failure.
- [x] Monetary metrics are not rendered when routing/execution fails.
- [x] Focused safety tests and full suite pass.
- [ ] Add final screenshots/JSON for every safety state and obtain reviewer sign-off.

### Dev 4 — Gate 2 navigation, charts, integrated demo

#### CMP-1114-D4-01 — Home-to-Wrapped navigation

- [x] Gate 2 home/overview navigation exists.
- [x] Import, overview, chat, X-Ray, and scenario paths are reachable.
- [x] Verify the final visual hierarchy and navigation affordances after CSS integration.

#### CMP-1114-D4-02 — Chart primitives

- [x] Chart primitives and responsive chart behavior exist.
- [x] Charts use deterministic application data.
- [x] Chart behavior is covered by tests/browser artifacts.
- [x] Finish styling parity with the intended design system in Streamlit.

#### CMP-1114-D4-03 — Cross-team integrated demo

- [x] Integrated Gate 2 demo path exists.
- [x] Import, correction, chart/overview, chat, X-Ray, restart persistence, and deletion smoke checkpoints pass.
- [x] Smoke result records fictional-only, temporary-database, no-external-host, and no-backend-attempt guarantees.
- [ ] Attach the final demo recording/artifact and cross-team sign-off.

## Gate 2 integration closeout

- [x] `gate2all` is the current integration branch.
- [x] Gate 1 and Gate 2 developer implementations are merged into the branch.
- [x] Current Gate 2 application launches locally with `streamlit run app.py`.
- [x] Full Python suite passed at last verification: 941 tests.
- [x] ARM64 browser smoke passed.
- [ ] Apply Dev 2/Dev 4 visual CSS and layout work to the live Streamlit app.
- [x] Re-run full suite and browser smoke after visual integration.
- [x] Capture/record browser-smoke evidence including the 390×844 mobile viewport.
- [ ] Attach PRs, test output, smoke JSON, screenshots, and all reviewer sign-offs.
- [ ] Merge `gate2all` to `main` only after the closeout checklist is complete.

## Current remaining work, in priority order

1. **Live UI integration:** wire the polished design system from `docs/styles.css` into `app.py`/Streamlit and repair the visual hierarchy of overview, X-Ray, charts, import, and chat.
2. **Visual verification:** inspect desktop and mobile rendering, then update browser smoke assertions/artifacts where the UI contract intentionally changes.
3. **Gate 2 evidence:** finish dataset near-duplicate review, Dev 2 review, screenshots/JSON traces, PR links, and cross-owner sign-offs.
4. **Gate 2 release merge:** rerun tests and smoke from a clean checkout, then merge the verified branch to `main`.

## Definition of the full Gate 1 + Gate 2 integration

The completed integration is a local-first Compass application that takes a fictional user's financial statement from import through evidence-backed decisions:

1. **Import and protect the data**
   - The user imports a supported CSV statement into the local SQLite database.
   - The application previews and validates rows before saving them atomically.
   - Duplicate files, malformed files, unsupported files, and suspicious overlaps receive explicit safe states.
   - The user can review, correct, export, or delete local data without changing the original source transaction record.

2. **Compute deterministic financial facts**
   - The application classifies transactions using approved conventions for expenses, income, refunds, transfers, unknown rows, dates, periods, and currencies.
   - Spending, cash flow, merchant totals, category totals, counts, averages, comparisons, and trends are calculated by deterministic code.
   - No model-generated text or estimate is allowed to create or alter a monetary amount.

3. **Present the financial overview**
   - The home view shows the selected period's spending, purchases, refunds, net recorded cash flow, merchant/category breakdowns, coverage, exclusions, and data-quality warnings.
   - Every displayed figure identifies the relevant result or source evidence where the UI contract supports it.
   - Charts and cards use the same deterministic results as the tools and do not contain mocked values.

4. **Explain every important result with X-Ray evidence**
   - Selecting an amount opens a usable X-Ray view.
   - The X-Ray lists included source transactions, excluded rows and reasons, coverage, reconciliation checks, source IDs, and stale/error/no-data states.
   - Corrections refresh the evidence so the user can see what changed while the original source row remains intact.

5. **Support grounded conversation**
   - The user can ask a monthly-total, merchant/category, comparison, or X-Ray question in the chat UI.
   - The SLM performs constrained intent routing only to an approved, schema-validated tool.
   - The deterministic tool returns the exact result and evidence; the SLM supplies only grounded, non-numeric language around that result.
   - The response includes evidence/source-row access wherever supported by the UI contract.

6. **Fail safely**
   - Invalid tools, malformed arguments, unsupported questions, ambiguous requests, unavailable data, missing periods, timeouts, and runtime errors produce clear recovery states.
   - Failed routing or execution never renders a monetary metric, invents a record, alters a tool-returned amount, or silently treats missing data as zero.
   - Loading, uncertainty, and abstention states preserve the submitted question and the local-first/evidence-backed contract.

7. **Be reproducible and reviewable**
   - The full journey runs against synthetic fixtures in a temporary local database.
   - ARM64 setup, test commands, browser-smoke commands, artifacts, PRs, and reviewer sign-offs are documented.
   - A clean checkout passes the full Python suite and the desktop/mobile browser smoke journey before `gate2all` is merged to `main`.

### Final user-visible outcome

The user should experience Compass as a trustworthy local financial companion: import fictional or local statement data, inspect a clear overview, ask a natural-language question, receive a deterministic and source-backed answer, drill into the exact rows behind it, correct mistakes safely, explore scenarios, and understand when Compass cannot verify an answer.

