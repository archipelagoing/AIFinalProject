# Gate 2 — Dev 3 Todo

Gate 2 is the **Vertical Slice** milestone for Dev 3. The implementation must preserve Compass’s local-first, evidence-backed guarantees.

## How We’re Building the SLM

Compass uses a small, local language model as a constrained intent router and conversational layer. The model is not the source of financial truth and does not perform monetary arithmetic.

### 1. Define the bounded contract

- [x] Define five approved intents: `get_income`, `get_expenses`, `get_category_spending`, `get_largest_expenses`, and `get_surplus`.
- [x] Define the typed request fields: `tool`, `month`, nullable `category`, and bounded integer `limit`.
- [x] Validate every model-produced request against the JSON schema in `compass/ollama.py`.
- [x] Require the model’s request to match the deterministic interpretation of the user’s question.
- [ ] Freeze and version the shared API/tool contract with Dev 1 and Dev 2.

### 2. Parse and validate before involving the model

- [x] Parse supported questions deterministically with `compass.questions.parse_question`.
- [x] Reject unsupported, ambiguous, multi-period, malformed, and unavailable-period questions before any model call.
- [x] Do not send transaction amounts, descriptions, source rows, or private user statements to the model.
- [x] Keep model routing advisory; deterministic parsing remains the authority.

### 3. Route locally through Ollama

- [x] Use only the loopback Ollama endpoint at `127.0.0.1:11434`.
- [x] Require an installed local GGUF model and reject cloud/remote model metadata.
- [x] Send the question plus the validated deterministic request to the local model.
- [x] Request structured JSON only, with temperature `0` and bounded output/context settings.
- [x] Fall back to deterministic routing when Ollama is unavailable, times out, or returns invalid JSON/schema/filters.
- [ ] Record the final local model name, model revision, configuration, and checksum as Gate 2 evidence.

### 4. Execute tools deterministically

- [x] Dispatch only through the fixed allowlist in `compass.questions.execute`.
- [x] Calculate all amounts from integer cents and current imported/corrected transaction rows.
- [x] Return included rows, excluded rows, date coverage, formula, and evidence-bearing transaction records.
- [x] Keep generated language separate from tool-returned financial facts.
- [ ] Add the three fixed Gate 2 conversation traces to the release evidence.

### 5. Build the SFT dataset

- [x] Generate synthetic JSONL examples with approved tool traces, empathetic responses, tone variants, uncertainty, and abstention behavior.
- [x] Validate every example against the versioned dataset schema.
- [x] Exclude real user statements and private financial data by construction.
- [x] Generate 500 validated examples with `python3 -m training.generate_sft`.
- [x] Store the current artifact at `training/artifacts/g2d3_sft.jsonl`.
- [ ] Create immutable train/validation/test splits and run duplicate, near-duplicate, and fixture-leakage scans.

### 6. Fine-tune only after the Gate 2 contract is stable

- [ ] Establish an untuned local-model baseline on a locked held-out set.
- [ ] Fine-tune a small local model with LoRA/QLoRA using the synthetic SFT dataset; never fine-tune on real user data.
- [ ] Save the adapter, base-model identifier, tokenizer/configuration, seed, dataset version, and training logs.
- [ ] Compare base versus tuned routing accuracy, argument accuracy, grounding, abstention, latency, and memory use.
- [ ] Keep the base model as a diagnostic fallback; do not substitute it for a missing fine-tuning deliverable.

### 7. Deploy and evaluate safely

- [ ] Package the adapter/model for local inference through the validated Ollama adapter path.
- [ ] Verify offline behavior, model identity, and no-telemetry assumptions.
- [ ] Test prompt injection, unsupported requests, malformed tool arguments, unavailable data, and model failure.
- [ ] Require deterministic numerical outputs and evidence links in every accepted answer.
- [ ] Publish paired benchmark results and failure examples without changing evaluation rules after seeing results.

## Shared safeguards

- [x] The SLM only routes approved tools and writes non-numeric language.
- [x] Tool arguments are schema-validated.
- [x] Exact monetary calculations remain deterministic and tool-backed.
- [x] No arbitrary tool or network access is introduced.
- [x] No real user statements are used for training.
- [ ] Confirm `CMP-1112-D1-01` (repository/shared API contract) and `CMP-1112-D3-05` (previous Dev 3 integration).

## CMP-1114-D3-01 — End-to-end tool conversation

- **Priority/type/estimate:** P0 · Feature · 5 hours
- **Goal:** Connect the SLM to approved tools, grounded responses, and the chat UI.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria

- [x] Three fixed synthetic-fixture questions are answered with correct approved tool calls.
- [x] Cover a monthly total, category/merchant question, and a source-evidence/X-Ray-compatible question.
- [x] Record expected intent, validated arguments, deterministic result, and evidence transaction IDs.
- [x] Responses are grounded in tool results; numerical claims are never model-generated.
- [x] Unsupported, ambiguous, missing-period, malformed, and out-of-range requests are rejected without a tool call.
- [x] Complete backend flow works: SLM/deterministic route → approved tool → grounded answer.
- [x] Evidence IDs/source rows appear in the existing chat evidence table.
- [x] Model cannot alter tool-returned amounts or invent missing records.

### Ticket 1 implementation notes

- [x] Added `tests/python/test_gate2_dev3_ticket1.py` with a reproducible three-question Gate 2 trace.
- [x] Fixed fixture questions and results:
  - `What was my income in May 2026?` → `get_income`, `$3,700.00`, 2 evidence rows.
  - `How much did I spend on Restaurants in April 2026?` → `get_category_spending`, `$70.83`, 4 evidence rows.
  - `What was my surplus in June 2026?` → `get_surplus`, `$1,711.45`, 25 evidence rows.
- [x] Each trace records the validated request, deterministic amount, formula, and local evidence IDs.
- [x] Added fail-closed tests for mortgage/forecast-style unsupported requests, multi-period requests, and out-of-range limits.
- [x] Existing `compass/ollama.py` tests verify accepted local structured routing, no financial-tool execution during routing, and deterministic fallback behavior.
- [x] Existing `app.py` renders included source rows with source ID, local record ID, source row, filename, and import SHA-256.

### Contract and verification

- [ ] Validate `tool`, `month`, nullable `category`, and bounded `limit` against the approved schema in `compass/ollama.py`.
- [ ] Confirm approved tool names and arguments against the shared API contract.
- [x] Run the full suite from the arm64 environment: `.venv-arm64/bin/python -m pytest -q` (277 passed).
- [x] Resolved the architecture blocker by installing arm64-compatible dependencies in `.venv-arm64`; the prior x86_64 `rpds` wheel must not be used.
- [ ] Attach PR, test output, screenshots/JSON conversation traces, and reviewer sign-off.
- [ ] Obtain cross-owner review for routing and tool-contract compatibility.

### Ticket 1 verification result

- [x] `.venv-arm64/bin/python -m pytest -q tests/python/test_gate2_dev3_ticket1.py tests/python/test_phase3.py` → **74 passed**.
- [x] Generated JSON conversation evidence at `evaluation/artifacts/g2d3_ticket1_conversation_traces.json` with `python3 -m evaluation.generate_ticket1_trace`.
- [x] Ticket-specific verification: `.venv-arm64/bin/python -m pytest -q tests/python/test_gate2_dev3_ticket1.py` → **4 passed**.
- [ ] Attach a live UI screenshot or recording with local Ollama enabled.
- [ ] Obtain cross-owner review and final sign-off.

## CMP-1114-D3-02 — Training data pipeline

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Build SFT JSONL with tool traces, empathetic responses, uncertainty, and tone variants.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`
- **Risk partner:** Dev 2, for financial examples, leakage boundaries, and deterministic traces.

### Acceptance criteria

- [x] Generate or review at least 500 examples: `training/artifacts/g2d3_sft.jsonl` contains 500 validated rows.
- [x] Examples include valid tool traces, empathy, uncertainty, abstention, and tone variants.
- [x] All examples pass schema checks and use approved tools/arguments.
- [x] No real user statements or private financial data are included by construction (`source: synthetic-template`).
- [x] Deterministic 80/10/10 train/validation/test splits are created before evaluation; the split manifest is `training/artifacts/g2d3_sft_split_manifest.json`.
- [x] Duplicate IDs/questions and cross-split leakage checks pass for the generated artifact.
- [x] Dataset schema version, split counts, unique counts, leakage result, and generation command are recorded in the manifest.
- [x] Run a deeper semantic near-duplicate scan; warnings are recorded in the split manifest rather than silently ignored.
- [x] Generate a human-review packet at `training/artifacts/g2d3_dev2_review_packet.json` with a rubric, sampled examples, and automated quality report.
- [ ] Independent human review of financial examples; packet status remains `pending-human-review` until Dev 2 completes it.

### Verification and evidence

- [x] Run `python3 -m pytest -q tests/python/test_training_pipeline.py` (3 passed).
- [x] Dataset generation is reproducible with `python3 -m training.generate_sft`.
- [x] Attach dataset summary, schema report, and leakage/duplicate-scan results in `training/artifacts/g2d3_sft_split_manifest.json`.
- [x] Tests confirm validators reject a non-synthetic source and mismatched tool trace.
- [x] Attach reproducible generation commands and artifacts to the Gate 2 evidence set.
- [ ] Attach PR and obtain Dev 2 and reviewer sign-off.

### Ticket 2 review notes

- The automated scan reports exact duplicate IDs/questions as blocking leakage errors.
- The semantic scan reports high-similarity question pairs as warnings for human review; synthetic phrasing suffixes intentionally make examples unique for storage but do not by themselves prove meaningful linguistic diversity.
- This is an honest limitation: the current generator has broad intent/tone/uncertainty coverage, but Dev 2 must decide whether the paraphrase diversity is sufficient for SFT or request richer templates.
- Human reviewers must record a decision in `training/artifacts/g2d3_dev2_review_packet.json`; automated checks cannot substitute for financial judgment.
- PR creation, Dev 2 approval, and final reviewer sign-off remain external coordination steps.
- [ ] Obtain Dev 2 and reviewer sign-off.

## CMP-1114-D3-03 — Chat safety UX

- **Priority/type/estimate:** P0 · Feature · 3 hours
- **Goal:** Implement safe frontend states for invalid tools, unavailable data, and uncertainty.
- **Target areas:** `compass/ollama.py`, `training/`, `evaluation/`, `tests/python/`

### Acceptance criteria and UI behavior

- [x] Invalid tool: explain that the request cannot be safely executed; show no guessed result.
- [x] Unavailable data: identify missing period/account/source and offer a supported next step.
- [x] Uncertainty/abstention: clearly state that reliable evidence is unavailable.
- [x] Timeout/runtime failure: show a recoverable error and preserve the user’s question.
- [x] Tool-validation failure: show a safe error without executing a fallback tool.
- [x] Loading state communicates progress and prevents duplicate submission.
- [x] UI never fabricates an answer when the model fails.
- [x] Verify keyboard navigation, labels, focus order, contrast, reduced motion, and narrow/mobile layouts with a live browser audit.

### Ticket 3 implementation notes

- [x] Added `compass/chat_safety.py` with stable user-facing states for invalid tools, unavailable data, uncertainty, timeout, and runtime failure.
- [x] Wired `app.py` to show a loading spinner during routing and preserve the submitted question on failure.
- [x] Safe failure states never render a monetary metric or cached answer.
- [x] Retryable failures explicitly tell the user that no financial answer was generated.
- [x] Added `tests/python/test_chat_safety.py` covering every safety state and timeout behavior.
- [x] Existing Streamlit regression tests cover router fallback, unsupported questions, evidence tables, and no unexpected network access.
- [x] Browser audit completed with `python scripts/release_smoke.py --record`.
- [x] Browser audit completed 8 checkpoints, including import, chat evidence, correction, What If? scenarios, restart persistence, and deletion persistence.
- [x] Browser audit used the `390x844` mobile viewport and reduced-motion context.
- [x] Browser audit reported no browser errors, no external browser hosts, and no external backend attempts.
- [x] Browser artifacts are available under `artifacts/release/`: `smoke-report.json`, `compass-demo.webm`, `mobile-snapshot.png`, and `mobile-scenario.png`.

### Verification and evidence

- [x] Run `.venv-arm64/bin/python -m pytest -q` → **289 passed**.
- [x] Run the live browser audit for keyboard, labels, focus order, contrast, reduced motion, and narrow/mobile layouts.
- [x] Attach browser test output and artifacts: `artifacts/release/smoke-report.json`, `artifacts/release/compass-demo.webm`, `artifacts/release/mobile-snapshot.png`, and `artifacts/release/mobile-scenario.png`.
- [ ] Attach PR and obtain reviewer sign-off.
- [ ] Obtain cross-owner review for interaction, safety wording, and accessibility.

## Definition of Done

- [ ] All three P0 tickets are implemented and linked to merged PRs.
- [ ] Code review is complete; no unresolved P0/P1 defects remain.
- [x] Tests pass from the arm64 virtual environment: 289 passed on the Dev 3 branch.
- [ ] Dataset generator and validators run reproducibly from documented commands.
- [ ] Model identity, configuration, schema version, and fixture version are recorded.
- [ ] Numerical answers reproduce from the same fixture and evidence IDs.
- [ ] Failure behavior is tested and never fabricates content.
- [x] Accessibility and reduced-motion browser checks are complete for the recorded smoke journey.
- [ ] All PRs and reviewer sign-offs are stored as Gate 2 evidence.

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
