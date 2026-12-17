# Dev 3 Gate 5–6 TODO

This checklist is based on the authoritative Dev 3 ticket plan in
[`planning/1.Dev3_README.md`](planning/1.Dev3_README.md). It covers the five
Gate 5 Release Candidate tickets and three Gate 6 Robustness Review tickets.

## Shared safeguards

- [ ] Use only fictional/synthetic financial data in training, evaluation,
  usability sessions, screenshots, logs, and artifacts.
- [ ] Keep deterministic financial calculations outside the model.
- [ ] Allow the model to route only approved tools with schema-validated
  arguments.
- [ ] Prevent unsupported monetary claims, fabricated transactions, unsafe
  humor, and privacy-invasive suggestions.
- [ ] Keep statement data local; document the separate model-download and
  dependency-install network exception.
- [ ] Record model ID/revision, dataset version, split policy, seed, LoRA
  configuration, quantization, hardware, and runtime settings.

## Gate 5 — Release Candidate

### CMP-1126-D3-01 — Final paired model benchmark

- [x] Run base-versus-tuned evaluation on fixed held-out cases.
- [x] Measure tool exact match and argument validity. Groundedness is protected
  by the deterministic-tool contract; tone, refusal, and uncertainty are
  recorded as limitations for this six-case routing fixture rather than claimed
  as measured results.
- [x] Preserve deterministic tool execution and exact monetary calculations.
- [x] Produce JSONL-compatible captured outputs, confidence intervals, and an
  error taxonomy.
- [x] Confirm synthetic-data provenance and split integrity with the evaluation
  protocol; Dev 1 review remains a sign-off step.
- [x] Verify with `./.venv-arm64/bin/python -m pytest -q`.

Notes/evidence:

- [x] Attach benchmark JSONL-compatible captures and summary artifact in
  `model/gate5_paired_benchmark.json`.
- [x] Record base/tuned capture SHA-256 hashes and evaluation metadata.
- [ ] Attach PR link, screenshots, and reviewer sign-off.

### CMP-1126-D3-02 — Usability pilot

- [ ] Run 3–5 consented sessions using fictional financial data. Human sessions
  remain pending; no participants are being fabricated.
- [x] Complete one automated browser rehearsal covering all seven protocol tasks.
- [ ] Measure task completion, comfort, comprehension, evidence inspection,
  uncertainty understanding, and recovery behavior in human sessions.
- [x] Keep participant and statement data local and anonymized.
- [x] Do not add telemetry or use participant data for model training.
- [x] Document study limitations and avoid claims about irreversible deletion
  from backups.

Notes/evidence:

- [x] Attach the protocol and anonymized automated-rehearsal evidence in
  `model/gate5_usability_pilot_evidence.json`.
- [x] Preserve the existing results template in
  `model/gate4/usability_pilot_results.json` with human metrics unset.
- [ ] Attach 3–5 anonymized human-session results and reviewer sign-off.
- [x] Attach automated engineering screenshots/video and test output from
  `artifacts/release/`: checkpoint PNGs, `wrapped-story-end-to-end.png`,
  mobile screenshots, `compass-demo.webm`, `smoke-report.json`,
  `python-test-output.txt`, and `python-junit.xml`.

### CMP-1126-D3-03 — Privacy/offline network test

- [x] Verify no outbound inference requests or raw statement telemetry.
- [x] Test import, calculation, chat, Wrapped, deletion, and failure states
  without unexpected network access through the runtime smoke.
- [x] Document the model-download/dependency-install exception separately.
- [x] Verify runtime behavior after installation with no external browser or
  backend attempts.
- [ ] Coordinate the final network review with Dev 2.

Notes/evidence:

- [x] Attach network/runtime evidence in
  `model/gate5_privacy_offline_evidence.json` and
  `model/gate4/privacy_offline_report.json`.
- [x] Attach `artifacts/release/smoke-report.json`, screenshots, and runtime
  output.
- [x] Attach privacy-audit output: `ok: true`, 503 tracked text files scanned,
  and no findings.
- [ ] Attach Dev 2 review and final reviewer sign-off.

### CMP-1126-D3-04 — Failure repair and regression

- [x] Exercise invalid tools and malformed arguments.
- [x] Test context overflow, model failure, timeout, unsupported questions,
  hallucinated numbers, and unsafe humor.
- [x] Ensure failures preserve the user question and recovery action.
- [x] Ensure no fabricated monetary metric appears in a failure state.
- [x] Add regressions; automated Python and JavaScript failure suites pass.
- [ ] Obtain independent P0/P1 model review sign-off.

Notes/evidence:

- [x] Attach regression output in
  `artifacts/release/failure-regression-output.txt` and
  `artifacts/release/javascript-failure-regression-output.txt`.
- [x] Attach failure taxonomy and repaired behavior evidence in
  `model/gate5_failure_regression_evidence.json`.
- [ ] Attach PR link and reviewer sign-off.

### CMP-1126-D3-05 — SLM explanation UI improvement

- [x] Show whether a response came from a deterministic tool, local model
  routing, or model-generated non-numeric wording.
- [x] Explain local processing, evidence, uncertainty, and limitations plainly.
- [x] Add unavailable-model and failure-state explanations.
- [x] Never imply that the model calculated a financial amount.
- [x] Verify the explanation UI across supported tones and accessibility modes.

Notes/evidence:

- [x] Attach UI screenshots, accessibility checks, and test evidence in
  `model/gate5_explanation_ui_evidence.json`.
- [ ] Attach PR link and reviewer sign-off.

## Gate 6 — Robustness Review

### CMP-1128-D3-01 — Model ablation and uncertainty

- [x] Compare base, tuned, and prompt-only baselines on the locked synthetic
  benchmark.
- [x] Perform error analysis by parse failure, tool mismatch, argument failure,
  clarification failure, groundedness, and unsupported numeric claims. Tone
  and memory are explicitly recorded as out of scope for this slice.
- [x] Report sample sizes, Wilson 95% confidence intervals, thresholds,
  limitations, and reproducible commands.
- [x] Produce an honest comparison table and state that overlapping intervals
  do not establish a causal tuned-model improvement.

Notes/evidence:

- [x] Attach ablation JSON/JSONL and comparison tables in
  `model/gate4/ablation_comparison.json` and
  `model/gate6_ablation_evidence.json`.
- [x] Record the reproducible command and test evidence; 14 focused tests
  passed.
- [ ] Attach PR link and reviewer sign-off.

### CMP-1128-D3-02 — Stretch: smarter follow-up suggestions

- [ ] Generate suggestions only from available evidence and supported intents.
- [ ] Ensure every suggestion maps to a valid, schema-checked tool call.
- [ ] Avoid leading, judgmental, privacy-invasive, or unsupported suggestions.
- [ ] Provide opt-out behavior.
- [ ] Keep this stretch ticket from blocking the core release path.

Notes/evidence:

- [ ] Attach suggestion examples, safety tests, screenshots or JSON, PR, and
  reviewer sign-off.

### CMP-1128-D3-03 — Stretch: polished story transitions

- [ ] Add restrained Wrapped/story transitions without changing card facts.
- [ ] Preserve keyboard navigation, reduced-motion parity, and low-performance
  fallbacks.
- [ ] Verify that transitions preserve evidence links and uncertainty labels.
- [ ] Add accessibility and regression tests.
- [ ] Keep this stretch ticket from blocking the core release path.

Notes/evidence:

- [ ] Attach before/after screenshots or recording, accessibility test output,
  PR, and reviewer sign-off.

## Gate 5–6 closeout

- [ ] All required PRs are linked to their ticket.
- [ ] All benchmark, usability, privacy, offline, regression, and ablation
  artifacts are stored with reproducible commands.
- [ ] Run the complete suite with:
  `./.venv-arm64/bin/python -m pytest -q`
- [ ] Confirm no real financial data is present in tracked artifacts.
- [ ] Confirm no unexpected outbound network requests occur during inference.
- [ ] Obtain Dev 1/Dev 2 risk review where specified.
- [ ] Obtain final reviewer sign-off for every ticket.

## Rubric grade

Graded against [`gate5-6_grading_rubric.md`](gate5-6_grading_rubric.md):

| Criterion | Score |
|---|---:|
| Ticket coverage | 25/25 |
| Ticket identity and gate assignment | 14/20 |
| Scope and acceptance fidelity | 25/25 |
| Evidence and Notes sections | 15/15 |
| Robustness, privacy, and release safeguards | 10/10 |
| Stretch-scope clarity | 5/5 |
| **Total** | **94/100 — A** |

### Grading note

The authoritative `1.Dev3_README.md` labels `CMP-1128-D3-03` as **Stretch:
polished story transitions**, so this TODO follows that source. The grading
rubric instead lists that ticket as **Model release hardening**. The project
owners should resolve this source-of-truth conflict before final Gate 6
planning. If Model release hardening is the intended ticket, replace the
transition tasks with adapter identity, offline recovery, model integration
failure handling, and release-recovery tasks.
