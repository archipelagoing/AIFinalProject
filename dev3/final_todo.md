# Dev 3 Final Todo — Gates 1–6

This is the consolidated Dev 3 checklist. It supersedes the duplicated
historical Gate 1–6 checklists for day-to-day tracking. Reviewer/sign-off work
is intentionally excluded because it depends on other people.

## Current status

- Core Dev 3 implementation is complete through Gates 3–6.
- ARM/MPS base-versus-tuned evaluation completed: 80 synthetic cases per
  condition, 100% groundedness, zero possible numeric inventions.
- Clean ARM checkout passed **1,599 tests**.
- The remaining actionable work is primarily human usability research and one
  deferred evaluation slice.

## Gate 1 — Foundations

- [x] Record native ARM hardware and local model decision.
- [x] Create the synthetic benchmark and leakage policy.
- [x] Establish the baseline model evidence.
- [x] Define the bounded tool-call/parser contract and safe abstention behavior.
- [x] Build the first chat slice with deterministic tool-backed answers.

### Optional historical follow-up

- [ ] Decide whether Qwen3-4B feasibility is worth measuring; not required for
  the Qwen3-1.7B release path.
- [ ] Add any missing historical loading-state screenshot if a Gate 1 evidence
  packet is still required.

## Gate 2 — Vertical slice and safety

- [x] Validate approved tools, bounded arguments, deterministic calculations,
  evidence IDs, unsupported requests, unavailable data, timeout, and runtime
  failure states.
- [x] Preserve the submitted question and fail closed without financial output
  when routing or execution fails.
- [x] Verify correction, deletion, privacy, mobile, keyboard, and reduced-motion
  behavior through the release smoke artifacts.
- [x] Run the clean-checkout Python suite and browser smoke flow.

## Gate 3 — Wrapped Alpha

- [x] Complete the SFT/QLoRA smoke/full adapter artifacts and metadata.
- [x] Complete specialization data, leakage audit, held-out evaluation, and
  failure taxonomy.
- [x] Complete piggy-bank states, static fallback, and accessibility behavior.
- [x] Complete structured Wrapped narration with claim/evidence validation.
- [x] Complete tone variants with fact-invariance and safety constraints.
- [x] Complete chat-to-Wrapped handoff and source inspection.

## Gate 4 — Release candidate and research evidence

- [x] Complete paired base-versus-tuned evaluation on the locked synthetic set.
- [x] Complete privacy/offline and financial-data leakage audits.
- [x] Complete failure regression and fail-closed behavior checks.
- [x] Complete explanation UI, uncertainty, evidence, accessibility, and
  reduced-motion checks.
- [x] Complete follow-up suggestions and story transitions.
- [x] Publish release notes, evidence matrix, pending-field dispositions, and
  clean-checkout output.

## Remaining actionable work

### Human usability pilot — CMP-1126-D3-02

- [ ] Run 3–5 consented sessions using fictional data only.
- [ ] Measure task completion and comprehension.
- [ ] Measure comfort/perceived judgment and uncertainty understanding.
- [ ] Record evidence-inspection and recovery behavior, assistance needed, and
  observed issues.
- [ ] Anonymize the results and update `model/gate5_usability_pilot_evidence.json`.
- [ ] Record limitations; make no product-market-fit, retention, or behavior
  change claims.

Session worksheet: `model/gate4/usability_session_sheet.md`.

### Tone and memory evaluation

- [ ] If this research slice is required, run a separate presentation/context
  evaluation for tone safety, memory interpretation boundaries, and user agency.
- [ ] Otherwise retain the documented deferral: the locked routing benchmark
  does not measure tone, memory, comfort, or human judgment.

### Release hygiene

- [ ] Commit and push the current release-evidence updates.
- [ ] Reconcile stale historical notes that still say benchmark generation,
  privacy testing, or full-suite verification is pending.
- [ ] Keep `model/pending_fields_disposition.json` current when new evidence
  fields are added.

## Explicitly deferred or optional

- Independent reviewer and cross-owner sign-offs.
- Qwen3-4B feasibility comparison.
- Production context-window capacity measurement beyond recoverable overflow
  regression coverage.
- Human usability conclusions before the consented sessions occur.
- Tone/memory conclusions beyond automated fact-invariance and storage-contract
  tests.

## Evidence index

- `model/dev3_ticket_evidence_audit.json`
- `model/pending_fields_disposition.json`
- `model/gate6_release_self_audit.json`
- `model/gate4/base_results.jsonl`
- `model/gate4/tuned_results.jsonl`
- `model/privacy_data_leakage_audit.json`
- `docs/RELEASE_NOTES.md`
- `artifacts/release/clean-checkout-pytest-20261217.txt`
- `artifacts/release/smoke-report.json`
