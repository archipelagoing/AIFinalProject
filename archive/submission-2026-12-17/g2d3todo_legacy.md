# Gate 2 — Dev 3 Todo

Gate 2 is the **Vertical Slice** milestone for Dev 3. The implementation must preserve Compass’s local-first, evidence-backed guarantees.

## Shared safeguards

- [ ] The SLM only routes approved tools and writes non-numeric language.
- [ ] Tool arguments are schema-validated.
- [ ] Exact monetary calculations remain deterministic and tool-backed.
- [ ] No arbitrary tool or network access is introduced.
- [ ] No real user statements are used for training.
- [ ] Confirm dependencies:
  - [ ] `CMP-1112-D1-01` — Repository and shared API contract
  - [ ] `CMP-1112-D3-05` — Previous gate integration for Dev 3

## CMP-1114-D3-01 — End-to-end tool conversation

- **Priority/type/estimate:** P0 · Feature · 5 hours
- **Goal:** Connect the SLM to approved tools, grounded responses, and the chat UI.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria

- [ ] Three representative questions are answered.
- [ ] Each question produces the correct approved tool call.
- [ ] Responses are grounded in the tool result.
- [ ] Numerical claims come from deterministic calculations rather than model generation.
- [ ] The complete flow works: SLM → approved tool → grounded response → chat UI.

### Verification and evidence

- [ ] Run `python -m pytest -q`.
- [ ] Attach the PR.
- [ ] Attach test results.
- [ ] Attach a screenshot or JSON artifact showing the conversation/tool trace.
- [ ] Obtain reviewer sign-off.

## CMP-1114-D3-02 — Training data pipeline

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Build an SFT JSONL pipeline containing tool traces, empathetic responses, uncertainty, and tone variants.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`
- **Risk partner:** Dev 2, for financial examples, leakage boundaries, and deterministic tool-trace correctness.

### Acceptance criteria

- [ ] Generate or review at least 500 examples.
- [ ] Examples include valid tool traces.
- [ ] Examples include empathetic response variants.
- [ ] Examples include uncertainty and tone variants.
- [ ] All examples pass the dataset schema checks.
- [ ] Leakage checks pass.
- [ ] No real user statements are included.

### Verification and evidence

- [ ] Run `python -m pytest -q`.
- [ ] Attach the PR.
- [ ] Attach test results.
- [ ] Attach the generated dataset summary or validation artifact.
- [ ] Obtain Dev 2’s review of financial examples and leakage boundaries.
- [ ] Obtain reviewer sign-off.

## CMP-1114-D3-03 — Chat safety UX

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Implement safe frontend states for invalid tools, unavailable data, and uncertainty.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria

- [ ] The UI displays a clear state for an invalid tool request.
- [ ] The UI displays a clear state when required data is unavailable.
- [ ] The UI displays a clear uncertainty or abstention state.
- [ ] The UI does not fabricate an answer when the model fails.
- [ ] Failure states preserve the local-first and evidence-backed interaction contract.

### Verification and evidence

- [ ] Run `python -m pytest -q`.
- [ ] Attach the PR.
- [ ] Attach test results.
- [ ] Attach screenshots or JSON artifacts for invalid-tool, unavailable-data, and uncertainty states.
- [ ] Obtain reviewer sign-off.

## Gate 2 completion checklist

- [ ] All three P0 tickets meet their acceptance criteria.
- [ ] The end-to-end synthetic-fixture journey is reproducible.
- [ ] No numerical answer is produced without deterministic tool grounding.
- [ ] Invalid, unavailable, and uncertain cases are handled without fabrication.
- [ ] All required PRs, tests, artifacts, and reviewer sign-offs are attached.
