# Gate 2 — Dev 3 Todo

Gate 2 is the **Vertical Slice** milestone for Dev 3. The implementation must preserve Compass’s local-first, evidence-backed guarantees.

## Shared safeguards

- [ ] The SLM only routes approved tools and writes non-numeric language.
- [ ] Tool arguments are schema-validated.
- [ ] Exact monetary calculations remain deterministic and tool-backed.
- [ ] No arbitrary tool or network access is introduced.
- [ ] No real user statements are used for training.
- [ ] Confirm `CMP-1112-D1-01` (repository/shared API contract) and `CMP-1112-D3-05` (previous Dev 3 integration).

## CMP-1114-D3-01 — End-to-end tool conversation

- **Priority/type/estimate:** P0 · Feature · 5 hours
- **Goal:** Connect the SLM to approved tools, grounded responses, and the chat UI.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria

- [ ] Three fixed synthetic-fixture questions are answered with correct approved tool calls.
- [ ] Cover a monthly total, category/merchant question, and period comparison or X-Ray question.
- [ ] Record expected intent, validated arguments, deterministic result, and evidence transaction IDs.
- [ ] Responses are grounded in tool results; numerical claims are never model-generated.
- [ ] Unsupported, ambiguous, missing-period, malformed, and out-of-range requests are rejected without a tool call.
- [ ] Complete flow works: SLM → approved tool → grounded response → chat UI.
- [ ] Evidence IDs/source links appear wherever supported by the UI contract.
- [ ] Model cannot alter tool-returned amounts or invent missing records.

### Contract and verification

- [ ] Validate `tool`, `month`, nullable `category`, and bounded `limit` against the approved schema in `compass/ollama.py`.
- [ ] Confirm approved tool names and arguments against the shared API contract.
- [ ] Run `python -m pytest -q` from a clean checkout.
- [ ] Attach PR, test output, screenshots/JSON conversation traces, and reviewer sign-off.
- [ ] Obtain cross-owner review for routing and tool-contract compatibility.

## CMP-1114-D3-02 — Training data pipeline

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Build SFT JSONL with tool traces, empathetic responses, uncertainty, and tone variants.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`
- **Risk partner:** Dev 2, for financial examples, leakage boundaries, and deterministic traces.

### Acceptance criteria

- [ ] Generate or review at least 500 examples.
- [ ] Examples include valid tool traces, empathy, uncertainty, abstention, and tone variants.
- [ ] All examples pass schema checks and use approved tools/arguments.
- [ ] No real user statements or private financial data are included.
- [ ] Train/validation/test splits are created before evaluation and held-out examples do not leak into training.
- [ ] Duplicate, near-duplicate, fixture-leakage, and real-data scans pass.
- [ ] Dataset version, counts by intent/tone, generator/reviewer, and validation results are recorded.

### Verification and evidence

- [ ] Run `python -m pytest -q`.
- [ ] Attach PR, test output, dataset summary, schema report, and leakage/duplicate-scan results.
- [ ] Document representative leakage failures and confirm validators reject them.
- [ ] Obtain Dev 2 and reviewer sign-off.

## CMP-1114-D3-03 — Chat safety UX

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Implement safe frontend states for invalid tools, unavailable data, and uncertainty.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria and UI behavior

- [ ] Invalid tool: explain that the request cannot be safely executed; show no guessed result.
- [ ] Unavailable data: identify missing period/account/source and offer a supported next step.
- [ ] Uncertainty/abstention: clearly state that reliable evidence is unavailable.
- [ ] Timeout/runtime failure: show a recoverable error and preserve the user’s question.
- [ ] Tool-validation failure: show a safe error without executing a fallback tool.
- [ ] Loading state communicates progress and prevents duplicate submission.
- [ ] UI never fabricates an answer when the model fails.
- [ ] Verify keyboard navigation, labels, focus order, contrast, reduced motion, and narrow/mobile layouts.

### Verification and evidence

- [ ] Run `python -m pytest -q` and relevant browser/regression tests.
- [ ] Attach PR, test output, screenshots/JSON artifacts for every safety state, and reviewer sign-off.
- [ ] Obtain cross-owner review for interaction, safety wording, and accessibility.

## Definition of Done

- [ ] All three P0 tickets are implemented and linked to merged PRs.
- [ ] Code review is complete; no unresolved P0/P1 defects remain.
- [ ] Tests pass from a clean checkout.
- [ ] Dataset generator and validators run reproducibly from documented commands.
- [ ] Model identity, configuration, schema version, and fixture version are recorded.
- [ ] Numerical answers reproduce from the same fixture and evidence IDs.
- [ ] Failure behavior is tested and never fabricates content.
- [ ] Accessibility and reduced-motion checks are complete.
- [ ] All screenshots, traces, reports, PRs, and sign-offs are stored as Gate 2 evidence.

## Non-goals and scope limits

- [ ] No arbitrary tool, filesystem, or network access.
- [ ] No SLM-generated financial calculations or mutation of financial facts.
- [ ] No training on real user statements/private financial data.
- [ ] Do not expand scope at the expense of the working synthetic-fixture journey.
- [ ] Do not change evaluation rules after observing results.

## Integrated Gate 2 demo script

- [ ] Start from a clean checkout using documented setup.
- [ ] Load the approved synthetic statement fixture.
- [ ] Submit the three fixed questions and show loading state.
- [ ] Show each validated tool call, arguments, deterministic result, evidence IDs, and grounded response.
- [ ] Submit an unsupported/malformed question and show safe rejection.
- [ ] Simulate unavailable data and show the missing-data state.
- [ ] Simulate model timeout/failure and show non-fabricating recovery.
- [ ] Demonstrate keyboard navigation and reduced-motion behavior.
- [ ] Capture screen recording or screenshots plus JSON traces.
- [ ] Record demo result, open defects, owners, and final approval.

## Required evidence index

- [ ] PR link for each ticket.
- [ ] Passing test command and output.
- [ ] Three-question conversation/tool traces.
- [ ] Dataset version and validation report.
- [ ] Leakage and duplicate-scan results.
- [ ] Safety-state screenshots or UI-test artifacts.
- [ ] Accessibility/regression results.
- [ ] Cross-owner review and final Gate 2 sign-off.
