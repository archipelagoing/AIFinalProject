# Gate 3 — Dev 3 Todo

Gate 3 is Dev 3’s Wrapped Alpha model and conversation milestone. All narration must remain grounded in deterministic Compass results.

## Shared safeguards

- [ ] The SLM routes only approved tools and never calculates monetary values.
- [ ] Every factual or numerical claim is supplied by deterministic tools and evidence IDs.
- [ ] Training and evaluation data are synthetic only and split by persona/scenario family.
- [ ] Model, adapter, dataset, seed, hardware, quantization, and runtime metadata are recorded.
- [ ] Missing, partial, or uncertain evidence is disclosed rather than estimated.
- [ ] Tone changes wording only; it cannot change facts, amounts, or safety behavior.

## CMP-1119-D3-01 — SFT/QLoRA training run

- [ ] Run a reproducible SFT/QLoRA job using the approved synthetic dataset.
- [ ] Save the adapter/checkpoint, configuration, model license, seed, hardware, and dependency metadata.
- [ ] Verify approved-tool exact match, numerical grounding, uncertainty, and refusal behavior on held-out cases.
- [ ] Compare tuned and base models and publish training/evaluation artifacts.
- [ ] Attach PR and reviewer sign-off.

## CMP-1119-D3-02 — Tool and conversation specialization

- [ ] Specialize routing for Wrapped, evidence, uncertainty, and follow-up intents.
- [ ] Keep tool arguments schema-valid and bounded; exact values remain tool-backed.
- [ ] Test unsupported, ambiguous, unavailable, malformed, and correction-aware requests.
- [ ] Confirm no regression against Gate 2 chat safety and grounding tests.
- [ ] Attach conversation traces and reviewer sign-off.

## CMP-1119-D3-03 — Piggy bank HTML/CSS prototype

- [ ] Build the piggy-bank visual prototype and documented state model.
- [ ] Define neutral, celebratory, surprised, uncertain, and failure states.
- [ ] Provide accessible labels, keyboard behavior, reduced-motion, static fallback, and opt-out behavior.
- [ ] Keep humor respectful and attach visual/accessibility review evidence.

## CMP-1119-D3-04 — SLM-generated Wrapped commentary

- [ ] Generate commentary only from structured verified card facts.
- [ ] Prevent unsupported claims and invented motives.
- [ ] Preserve evidence references and uncertainty language.
- [ ] Verify identical underlying facts across all supported tones.
- [ ] Evaluate groundedness, empathy, uncertainty, tone, and failures on held-out cases.

## CMP-1119-D3-05 — Model-driven chat tone UI

- [ ] Connect tone controls to chat and Wrapped narration.
- [ ] Support the approved gentle/direct/roast tone constraints.
- [ ] Keep sensitive-topic safeguards active in every tone.
- [ ] Prove tone changes style, not facts, amounts, evidence, or refusals.
- [ ] Add accessibility, mobile, regression, screenshots, and reviewer sign-off.

## Dev 3 Gate 3 closeout

- [ ] Adapter/checkpoint is reproducible from a clean checkout.
- [ ] Base-versus-tuned evaluation is complete on locked held-out data.
- [ ] Wrapped commentary is evidence-backed and numerically grounded.
- [ ] Piggy-bank states work with accessibility and reduced-motion fallback.
- [ ] Tone variants preserve identical facts.
- [ ] Full Python, model, and browser suites pass.
- [ ] PR, logs, evaluations, screenshots, and cross-owner sign-offs are attached.

