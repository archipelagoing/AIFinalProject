# Dev 3 — Gate 3 and Gate 4 Todo

This checklist covers Dev 3 work for the Wrapped Alpha and release-candidate gates.
It is derived from the authoritative engineering plan and complements [`g2d3todo.md`](g2d3todo.md).

## Non-negotiable safeguards

- [ ] Use synthetic or explicitly consented data only; never train on real private financial statements.
- [ ] Keep monetary calculations, eligibility, and evidence selection deterministic and tool-backed.
- [ ] Keep the model advisory: it may select approved tools and write non-numeric narration, but may not invent or modify facts.
- [ ] Validate every model-produced tool call against the shared schema and approved allowlist.
- [ ] Preserve local-first operation; no arbitrary filesystem, network, or telemetry access.
- [ ] Keep base-model fallback available for diagnosis and never silently claim tuned-model behavior.
- [ ] Record PR, test output, JSON/log artifact, screenshots where relevant, and reviewer sign-off for each completed ticket.

## Gate 3 — Wrapped Alpha

### CMP-1119-D3-01 — SFT/QLoRA training run

- [x] Pin dataset version, seed, LoRA/QLoRA hyperparameters, privacy policy, and training configuration in `training/qlora_config.json`.
- [ ] Pin the exact base-model and tokenizer revision before the GPU run.
- [x] Implement regular LoRA training on MPS and run a local smoke pass; full training remains pending.
- [x] Confirm ARM64 MPS availability: `torch 2.15.0`, `mps_available=True`.
- [x] Complete local smoke run: 1 step, loss `4.569`, 6.4M trainable parameters.
- [x] Save smoke adapter output under `training/artifacts/g3d3_qwen3_1_7b_qlora_smoke`.
- [x] Record rerun command: `PYTORCH_ENABLE_MPS_FALLBACK=1 python -m training.run_qlora --smoke`.
- [ ] Save adapter/checkpoint and training logs outside the source dataset.
- [ ] Save loss/learning-curve data and GPU/VRAM/runtime metadata.
- [x] Verify that validation and test examples are excluded from training inputs with `python -m training.prepare_qlora_run`.
- [x] Document reproducible setup and rerun command in the generated run manifest.
- [ ] Obtain Dev 2 review of reproducibility and numeric-grounding boundaries.

### CMP-1119-D3-02 — Tool and conversation specialization

- [ ] Include approved tool traces, correction dialogue, context use, uncertainty, abstention, and nonjudgmental tone examples.
- [ ] Include negative examples for unsupported, ambiguous, unavailable-data, and malformed requests.
- [ ] Verify held-out questions and fixture rows do not leak into training.
- [ ] Test tool selection, argument validity, abstention, grounding, and tone on the locked held-out set.
- [ ] Record failure examples and an error taxonomy.
- [ ] Obtain Dev 2 review of financial examples and leakage checks.

### CMP-1119-D3-03 — Model adapter inference service

- [ ] Load the adapter through the validated local inference path.
- [ ] Expose explicit base-model, adapter, tokenizer, and configuration identity.
- [ ] Confirm model logs contain identity/configuration metadata but no raw financial statements.
- [ ] Verify adapter inference on the approved fixture and deterministic fallback when unavailable.
- [ ] Test timeout, malformed output, context overflow, and invalid tool-call recovery.
- [ ] Add automated regression coverage for tuned-model loading and fallback behavior.

### CMP-1119-D3-04 — SLM-generated Wrapped commentary

- [ ] Define a versioned narration input contract for structured insight objects.
- [ ] Generate commentary only from approved metrics, labels, evidence references, and eligibility flags.
- [ ] Prevent the model from generating or changing monetary amounts, dates, rankings, or evidence IDs.
- [ ] Add claim/evidence validation before narration is displayed.
- [ ] Support missing-data, low-confidence, and insufficient-evidence copy.
- [ ] Verify all seven story-card narration paths against synthetic fixtures.

### CMP-1119-D3-05 — Model-driven chat tone UI

- [ ] Implement Gentle, Direct, and Roast tone selection through constrained templates/prompts.
- [ ] Verify that tone changes wording only; facts, amounts, tools, and evidence remain identical.
- [ ] Add safety rules preventing shame, harassment, crisis claims, or unsupported judgments.
- [ ] Preserve selected tone across chat/story handoff where consented.
- [ ] Test keyboard access, focus behavior, labels, contrast, and reduced motion.

### Gate 3 integration exit criteria

- [ ] Seven-card Wrapped flow can request grounded narration from structured insights.
- [ ] Every factual card claim opens the relevant evidence/source rows.
- [ ] Chat can hand off from a card and retain the current insight context.
- [ ] Base-versus-tuned interim results are reproducible on a locked held-out set.
- [ ] No open P0/P1 Dev 3 model or grounding defect remains.
- [ ] Live demo, screenshots, traces, benchmark artifact, and cross-owner review are stored.

## Gate 4 — Release Candidate and Research Evidence

### CMP-1126-D3-01 — Final paired model benchmark

- [ ] Freeze the held-out benchmark before running the final comparison.
- [ ] Run identical cases/prompts/configuration conditions for base and tuned models.
- [ ] Report tool exact match, argument validity, groundedness, abstention, tone, latency, and memory.
- [ ] Compute confidence intervals where sample size supports them and report N and exclusions.
- [ ] Save per-example JSONL, aggregate metrics, failure taxonomy, and representative failures.
- [ ] Do not change evaluation rules after inspecting results.
- [ ] Obtain independent review of split integrity and metric calculations.

### CMP-1126-D3-02 — Local quantization benchmark

- [ ] Select and document the target consumer device and operating-system/runtime versions.
- [ ] Benchmark the packaged quantized model and record model size, RAM/VRAM, load time, and p50/p95 latency.
- [ ] Measure cold-start and warm-request behavior separately.
- [ ] Confirm numerical/evidence behavior matches the unquantized path on the fixture suite.
- [ ] Save reproducible commands, raw measurements, and hardware metadata.
- [ ] Obtain Dev 4 reproduction of device measurements.

### CMP-1126-D3-03 — Privacy/offline network test

- [ ] Verify inference succeeds after installation with network access disabled.
- [ ] Capture and inspect outbound connection attempts during inference and normal chat use.
- [ ] Document the model-download exception separately from runtime behavior.
- [ ] Verify raw statements, source rows, prompts, and responses are not sent to remote services.
- [ ] Check logs, caches, exports, and temporary files for unintended financial-data leakage.
- [ ] Save the privacy/offline test report and known limitations.

### CMP-1126-D3-04 — Failure repair and regression

- [ ] Test invalid tools, malformed arguments, prompt injection, context overflow, timeout, unavailable data, and model load failure.
- [ ] Test unsupported numeric claims and fabricated evidence IDs.
- [ ] Test unsafe humor, shame, sensitive inferences, and tone-boundary violations.
- [ ] Ensure every failure state is recoverable and preserves the user’s question.
- [ ] Add regression tests for every repaired failure.
- [ ] Confirm no P0/P1 model defects remain.

### CMP-1126-D3-05 — SLM explanation UI improvement

- [ ] Show whether the answer used deterministic tools, local model narration, or fallback routing.
- [ ] Show local-processing disclosure and model status without exposing sensitive prompts or rows.
- [ ] Show uncertainty, incomplete coverage, and evidence availability in user-facing language.
- [ ] Ensure model status never implies that generated narration is financial truth.
- [ ] Test responsive layout, keyboard navigation, screen-reader labels, contrast, and reduced motion.

### Gate 4 release evidence

- [ ] Freeze model, adapter, tokenizer, prompt/configuration, dataset, and benchmark revisions.
- [ ] Complete financial golden-suite and grounding verification with zero unsupported numeric claims.
- [ ] Complete clean-checkout setup and end-to-end import → chat → Wrapped → What If? → deletion smoke test.
- [ ] Publish benchmark, quantization, privacy/offline, failure-regression, and accessibility artifacts.
- [ ] Record open defects, deferred scope, limitations, and exact supported hardware/configuration.
- [ ] Obtain Dev 1, Dev 2, Dev 4, and final reviewer sign-off.

## Suggested execution order

1. Finish Gate 2 review/evidence blockers that Gate 3 depends on.
2. Complete D3-01 and D3-02 dataset/training freeze.
3. Complete D3-03 adapter inference and D3-04 grounded narration contracts.
4. Complete D3-05 tone and chat/story handoff.
5. Run D3-01 interim benchmark and repair failures before Gate 3 demo.
6. Freeze the final benchmark, then complete Gate 4 quantization, privacy, regression, and explanation UI work.

## Definition of Done

- [ ] All Gate 3 and Gate 4 Dev 3 tickets have implementation, verification, evidence, and review records.
- [ ] Numerical claims remain deterministic and source-backed across chat, Wrapped, and tone variants.
- [ ] Tuned-model gains and failures are reported honestly against the locked base baseline.
- [ ] Local/offline and privacy claims are backed by observed tests, not assumptions.
- [ ] Release artifacts reproduce from a clean checkout using documented commands.
