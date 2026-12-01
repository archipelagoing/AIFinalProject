# Gate 3 — Wrapped Alpha Todo

This is the cross-developer Gate 3 rubric. Gate 3 is complete only when the Wrapped alpha is engaging, deterministic, evidence-backed, accessible, reproducible, and reviewed.

## Shared safeguards

- [ ] Every monetary metric comes from deterministic tools and source evidence.
- [ ] The SLM may narrate or route approved tools but may not invent or alter numbers.
- [ ] Train/dev/test data is synthetic and split by persona and scenario family.
- [ ] Model, adapter, dataset, seed, quantization, runtime, and evaluation metadata are recorded.
- [ ] Missing or partial data is disclosed rather than treated as zero.
- [ ] Sensitive categories are handled respectfully; humor never mocks hardship or essential spending.
- [ ] No unapproved network access or financial-data transmission is introduced.
- [ ] Accessibility, reduced motion, privacy, and deletion behavior remain intact.

## Dev 1 — Data and provenance

### CMP-1119-D1-01 — Wrapped data provenance API

- [ ] Provide deterministic Wrapped metrics with source result IDs and transaction evidence.
- [ ] Expose coverage, exclusions, correction state, and provenance for every card.
- [ ] Add contract fixtures and API tests.
- [ ] Attach artifact and reviewer sign-off.

### CMP-1119-D1-02 — Merchant normalization and correction feedback

- [ ] Normalize merchants without changing original source descriptions.
- [ ] Persist correction feedback separately from source records.
- [ ] Recompute dependent Wrapped cards after a correction.
- [ ] Add duplicate/normalization edge cases and evidence.

### CMP-1119-D1-03 — Spending calendar data + UI

- [ ] Provide deterministic calendar data for daily/monthly spending.
- [ ] Show empty, partial, excluded, and corrected states.
- [ ] Make calendar responsive and accessible.
- [ ] Add visual and contract verification.

### CMP-1119-D1-04 — Data quality badges and coverage UX

- [ ] Show coverage and data-quality status on every affected Wrapped card.
- [ ] Distinguish verified, partial, missing, stale, and unavailable evidence.
- [ ] Never style an unverified result as a verified success.
- [ ] Add screenshots and accessibility checks.

### CMP-1119-D1-05 — Wrapped contribution integration test

- [ ] Exercise imported data through corrections, metrics, Wrapped cards, and evidence.
- [ ] Verify exact cents, source IDs, and stale-result invalidation.
- [ ] Record reproducible JSON/browser evidence and sign-off.

## Dev 2 — Deterministic insights and scenarios

### CMP-1119-D2-01 — Insight ranking and deduplication

- [ ] Rank eligible insights deterministically.
- [ ] Enforce evidence thresholds, diversity rules, and same-merchant deduplication.
- [ ] Reject unsupported or repeated claims.
- [ ] Add golden fixtures and reviewer sign-off.

### CMP-1119-D2-02 — Guess the Damage engine and UI

- [ ] Implement estimate submission, absolute/relative error, and deterministic reveal.
- [ ] Connect the result to verified metrics and evidence.
- [ ] Add accessible animation and reduced-motion fallback.
- [ ] Verify no user estimate changes the underlying financial facts.

### CMP-1119-D2-03 — What If? tool and scenario widget

- [ ] Support explicit scenario assumptions and deterministic arithmetic.
- [ ] Show baseline, changed inputs, delta, and limitations.
- [ ] Preserve the actual imported data and avoid presenting scenarios as balances or guarantees.
- [ ] Add boundary tests and UI evidence.

### CMP-1119-D2-04 — Money Awards generator

- [ ] Generate awards only from eligible, evidence-backed metrics.
- [ ] Prevent sensitive or judgmental awards.
- [ ] Provide provenance and deterministic tie-breaking.
- [ ] Add fixtures, accessibility checks, and review.

### CMP-1119-D2-05 — Wrapped metrics tests

- [ ] Add golden tests for every Wrapped metric and edge case.
- [ ] Test refunds, transfers, unknowns, partial periods, corrections, and empty data.
- [ ] Verify all card values reconcile to source evidence.
- [ ] Publish the metrics artifact.

## Dev 3 — Model and conversation

### CMP-1119-D3-01 — SFT/QLoRA training run

- [ ] Run a reproducible SFT/QLoRA job with synthetic data only.
- [ ] Save adapter/checkpoint, configuration, seed, hardware, and dependency metadata.
- [ ] Verify numeric grounding and approved-tool exact match on held-out cases.
- [ ] Record training logs and model license/distribution decision.

### CMP-1119-D3-02 — Tool and conversation specialization

- [ ] Specialize routing for Wrapped, evidence, uncertainty, and follow-up intents.
- [ ] Keep tool arguments schema-valid and monetary values tool-backed.
- [ ] Test unsupported questions, ambiguous requests, and recovery states.
- [ ] Compare base and tuned behavior without regressing Gate 2 guarantees.

### CMP-1119-D3-03 — Piggy bank HTML/CSS prototype

- [ ] Build the piggy-bank visual prototype with explicit states.
- [ ] Provide accessible labels, keyboard behavior, and reduced-motion fallback.
- [ ] Keep humor respectful and opt-out capable.
- [ ] Attach visual review evidence.

### CMP-1119-D3-04 — SLM-generated Wrapped commentary

- [ ] Generate commentary only from structured, verified card facts.
- [ ] Preserve exact facts across tones and refuse unsupported claims.
- [ ] Add held-out groundedness, uncertainty, and tone evaluation.
- [ ] Record failure taxonomy and reviewer approval.

### CMP-1119-D3-05 — Model-driven chat tone UI

- [ ] Connect model tone controls to Wrapped/chat narration.
- [ ] Prove tone changes style, not facts, amounts, evidence, or safety behavior.
- [ ] Provide gentle/direct/roast constraints and sensitive-topic safeguards.
- [ ] Add accessibility and regression evidence.

## Dev 4 — Product shell and Wrapped experience

### CMP-1119-D4-01 — Model adapter inference service

- [ ] Integrate the adapter behind a bounded local inference interface.
- [ ] Provide loading, timeout, unavailable-model, and fallback states.
- [ ] Keep cloud/network behavior disabled unless explicitly configured.
- [ ] Benchmark latency and memory.

### CMP-1119-D4-02 — Pig state machine and chat integration

- [ ] Implement deterministic pig states driven by approved product events.
- [ ] Connect states to chat and Wrapped transitions.
- [ ] Support keyboard, screen-reader, and reduced-motion behavior.
- [ ] Add state-machine tests.

### CMP-1119-D4-03 — Wrapped seven-card flow

- [ ] Implement the seven-card sequence with progress, navigation, pause, and restart.
- [ ] Connect every card to verified metrics and X-Ray evidence.
- [ ] Handle empty, partial, unavailable, and corrected data.
- [ ] Verify desktop/mobile browser flow.

### CMP-1119-D4-04 — Confessional screen and context controls

- [ ] Provide context controls, privacy disclosure, and clear opt-outs.
- [ ] Preserve user autonomy and avoid inferring motives or sensitive attributes.
- [ ] Keep conversation context local and deletable.
- [ ] Add accessibility and privacy evidence.

### CMP-1119-D4-05 — Cross-dev Wrapped integration

- [ ] Integrate Dev 1 provenance, Dev 2 metrics, Dev 3 model narration, and Dev 4 shell.
- [ ] Run the complete import → overview → chat → Wrapped → X-Ray → What If? journey.
- [ ] Verify exact values, evidence, corrections, privacy, and failure states.
- [ ] Attach demo recording, test output, screenshots, JSON traces, and cross-owner sign-off.

## Gate 3 closeout

- [ ] All 20 Gate 3 tickets/acceptance packages are reviewed.
- [ ] Seven-card Wrapped alpha is reproducible from synthetic fixtures.
- [ ] Base-versus-tuned model evaluation is complete on held-out scenarios.
- [ ] No model-generated monetary claim lacks deterministic evidence.
- [ ] Accessibility, reduced-motion, privacy, and offline checks pass.
- [ ] Full Python, browser, model, and integration suites pass from a clean checkout.
- [ ] PRs, artifacts, screenshots, logs, and reviewer sign-offs are attached.

