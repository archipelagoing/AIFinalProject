# Gate 4 — Dev 3 Todo

Gate 4 is Dev 3’s End-to-End Beta and model-release-hardening milestone.

## Shared safeguards

- [ ] No model output changes deterministic financial calculations.
- [ ] No real user statements are used in training or evaluation.
- [ ] Local/offline behavior and the model-download exception are documented.
- [ ] No unexpected outbound network requests occur during inference or evaluation.
- [ ] All uncertainty, failure, and unavailable-model states fail closed.
- [ ] Model, dataset, licenses, configuration, and limitations are recorded.

## CMP-1121-D3-01 — Pig integration and accessibility

- [ ] Integrate the pig into final chat and Wrapped flows.
- [ ] Support keyboard navigation, screen-reader labels, contrast, and reduced motion.
- [ ] Provide static fallback when animation or model output is unavailable.
- [ ] Test sensitive-topic and opt-out behavior; attach audit evidence.

## CMP-1121-D3-02 — Confessional contextual memory

- [ ] Implement explicit, user-controlled conversation context.
- [ ] Keep context local and scoped to the current user/session.
- [ ] Provide clear, delete, and reset behavior.
- [ ] Never infer sensitive facts or motives without user input.
- [ ] Add memory isolation, deletion, and failure tests.

## CMP-1121-D3-03 — Conversation-to-Wrapped integration

- [ ] Carry approved conversation context into Wrapped without losing provenance.
- [ ] Let users inspect deterministic sources behind narrated claims.
- [ ] Preserve corrections, uncertainty, and partial-coverage warnings.
- [ ] Verify chat → Wrapped → X-Ray handoff with end-to-end traces.

## CMP-1126-D3-01 — Final paired model benchmark

- [ ] Run base-versus-tuned evaluation on locked held-out data.
- [ ] Measure tool exact match, argument validity, groundedness, refusal, uncertainty, empathy, and tone.
- [ ] Report confidence intervals, error taxonomy, model hashes, and runtime metadata.
- [ ] Publish reproducible benchmark artifacts.

## CMP-1126-D3-02 — Usability pilot

- [ ] Prepare a fictional-data usability protocol.
- [ ] Evaluate comprehension, trust, uncertainty, evidence inspection, tone, and recovery.
- [ ] Record consent/privacy boundaries and document limitations.
- [ ] Do not use participant financial statements as training data.

## CMP-1126-D3-03 — Privacy/offline network test

- [ ] Verify no financial-data transmission during import, calculation, chat, Wrapped, or deletion.
- [ ] Verify blocked external hosts and record attempted connections.
- [ ] Document the separate model-download/dependency-install exception.
- [ ] Test offline startup/inference and attach network logs/sign-off.

## CMP-1126-D3-04 — Failure repair and regression

- [ ] Exercise invalid tool, malformed arguments, missing data, timeout, model failure, and stale evidence.
- [ ] Confirm no fabricated monetary metric appears in any failure state.
- [ ] Preserve the submitted question and recovery action.
- [ ] Add regressions and rerun the complete suite/browser smoke.

## CMP-1126-D3-05 — SLM explanation UI improvement

- [ ] Explain local routing, tool use, evidence, uncertainty, and limitations plainly.
- [ ] Keep technical details in an accessible disclosure.
- [ ] Never imply that the model calculated the amount.
- [ ] Verify explanations across tones and failure states.

## CMP-1128-D3-01 — Model ablation and uncertainty

- [ ] Run approved model, prompt, tool, and evidence ablations.
- [ ] Measure uncertainty calibration and unsupported-claim rates.
- [ ] Document limitations, confidence intervals, and release thresholds.

## CMP-1128-D3-02 — Stretch: smarter follow-up suggestions

- [ ] Generate follow-ups only from available evidence and supported intents.
- [ ] Avoid leading, judgmental, or privacy-invasive suggestions.
- [ ] Provide opt-out; do not block core beta if time is constrained.

## CMP-1128-D3-03 — Stretch: polished story transitions

- [ ] Improve transitions without changing card facts.
- [ ] Preserve accessibility, reduced motion, and failure fallbacks.
- [ ] Verify mobile/low-performance behavior; do not block core beta if time is constrained.

## Dev 3 Gate 4 closeout

- [ ] Final model and adapter configuration are frozen and reproducible.
- [ ] Benchmark, ablation, usability, privacy, and offline artifacts are complete.
- [ ] Full end-to-end beta passes with no fabricated financial claims.
- [ ] Accessibility and failure-repair regressions pass.
- [ ] Final PRs, reports, logs, limitations, and reviewer sign-offs are attached.

