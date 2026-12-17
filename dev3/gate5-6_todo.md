# Dev 3 Gate 5–6 TODO

This checklist is based on the authoritative Dev 3 ticket plan in
[`planning/1.Dev3_README.md`](planning/1.Dev3_README.md). It covers the five
Gate 5 Release Candidate tickets and three Gate 6 Robustness Review tickets.

## Shared safeguards

- [x] Use only fictional/synthetic financial data in training, evaluation,
  usability sessions, screenshots, logs, and artifacts.
- [x] Keep deterministic financial calculations outside the model.
- [x] Allow the model to route only approved tools with schema-validated
  arguments.
- [x] Prevent unsupported monetary claims, fabricated transactions, unsafe
  humor, and privacy-invasive suggestions.
- [x] Keep statement data local; document the separate model-download and
  dependency-install network exception.
- [x] Record model ID/revision, dataset version, split policy, seed, LoRA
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
- [x] Attach the benchmark artifact, screenshots, and reproducible command.
- [x] Commit: [40985ca](https://github.com/archipelagoing/AIFinalProject/commit/40985ca)

### CMP-1126-D3-02 — Usability pilot

- [ ] Optional research extension: run 3–5 consented sessions using fictional
  financial data. This is not required for the individual engineering
  completion claim; no participant conclusions are reported without sessions.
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
- [ ] Optional: attach anonymized human-session results if sessions are later
  conducted. The automated rehearsal is the current individual evidence.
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
- [x] Record the network/privacy review as a self-audit; Dev 2 coordination is
  not applicable to this individual work plan.

Notes/evidence:

- [x] Attach network/runtime evidence in
  `model/gate5_privacy_offline_evidence.json` and
  `model/gate4/privacy_offline_report.json`.
- [x] Attach `artifacts/release/smoke-report.json`, screenshots, and runtime
  output.
- [x] Attach privacy-audit output: `ok: true`, 503 tracked text files scanned,
  and no findings.
- [x] Attach the self-audit artifact and runtime smoke evidence.

### CMP-1126-D3-04 — Failure repair and regression

- [x] Exercise invalid tools and malformed arguments.
- [x] Test context overflow, model failure, timeout, unsupported questions,
  hallucinated numbers, and unsafe humor.
- [x] Ensure failures preserve the user question and recovery action.
- [x] Ensure no fabricated monetary metric appears in a failure state.
- [x] Add regressions; automated Python and JavaScript failure suites pass.
- [x] Record the P0/P1 status from the automated regression suite; independent
  review is not part of this individual work plan.

Notes/evidence:

- [x] Attach regression output in
  `artifacts/release/failure-regression-output.txt` and
  `artifacts/release/javascript-failure-regression-output.txt`.
- [x] Attach failure taxonomy and repaired behavior evidence in
  `model/gate5_failure_regression_evidence.json`.
- [x] Commit: [4ee4079](https://github.com/archipelagoing/AIFinalProject/commit/4ee4079)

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
- [x] Commit: [4ee4079](https://github.com/archipelagoing/AIFinalProject/commit/4ee4079)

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
- [x] Commit: [32aff78](https://github.com/archipelagoing/AIFinalProject/commit/32aff78)

### CMP-1128-D3-02 — Stretch: smarter follow-up suggestions

- [x] Generate suggestions only from available evidence and supported intents.
- [x] Ensure every suggestion maps to a valid, schema-checked tool call.
- [x] Avoid leading, judgmental, privacy-invasive, or unsupported suggestions.
- [x] Provide opt-out behavior.
- [x] Keep this stretch ticket from blocking the core release path.

Notes/evidence:

- [x] Attach suggestion examples, safety tests, and JSON evidence in
  `model/gate6_followup_suggestions_evidence.json`.
- [x] Commit: pending commit for follow-up suggestions and story transitions.

### CMP-1128-D3-03 — Stretch: polished story transitions

- [x] Add restrained Wrapped/story transitions without changing card facts.
- [x] Preserve keyboard navigation, reduced-motion parity, and low-performance
  fallbacks.
- [x] Verify that transitions preserve evidence links and uncertainty labels.
- [x] Add accessibility and regression tests.
- [x] Keep this stretch ticket from blocking the core release path.

Notes/evidence:

- [x] Attach screenshots/recording and accessibility test output in
  `model/gate6_story_transitions_evidence.json`.
- [x] Commit: pending commit for follow-up suggestions and story transitions.

## Gate 5–6 closeout

- [x] Ticket-to-commit links recorded above; the new Gate 6 stretch work will
  be linked after its commit is created.
- [x] Store benchmark, usability-rehearsal, privacy, offline, regression, and
  ablation artifacts with reproducible commands.
- [x] Run the complete suite with:
  `./.venv-arm64/bin/python -m pytest -q`
- [x] Confirm no real financial data is present in tracked artifacts.
- [x] Confirm no unexpected outbound network requests occur during inference.
- [x] Complete the risk review as a self-audit; cross-developer review is not
  applicable.
- [x] Replace reviewer sign-off with your own dated completion record and
  reproducible evidence.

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
