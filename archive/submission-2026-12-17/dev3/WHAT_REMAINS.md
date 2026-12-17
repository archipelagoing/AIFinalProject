# Compass — What Remains

This is the high-level remaining-work summary after the Gate 1 and Gate 2 integration on `main` and `archisa`.

## Current position

- Gate 1 foundations are implemented and integrated.
- Gate 2 vertical-slice implementation is integrated, including overview, X-Ray, deterministic tools, grounded chat, safety states, responsive styling, training-data checks, and browser smoke coverage.
- The latest verified Gate 2 state passed the full Python suite and local ARM64 browser smoke.
- Remaining Gate 2 work is mainly independent review, evidence packaging, and formal sign-off.

## Highest-priority remaining work

1. Finish Gate 2 approval work: Dev 2/cross-owner review, PR links, screenshots, JSON traces, dataset review, and formal sign-offs.
2. Decide and document the deployment model: local Streamlit only, or a separately hosted Streamlit demo linked from the static website.
3. Complete the Dev 3 Gate 3 SFT/QLoRA training run and save a reproducible adapter/checkpoint.
4. Build and evaluate the grounded Money Wrapped alpha.
5. Complete the Dev 3 Gate 4 model hardening, privacy/offline validation, usability evidence, and release documentation.

## Gate 3 — Dev 3

- [ ] Run reproducible SFT/QLoRA training on the synthetic dataset.
- [ ] Save adapter/checkpoint, configuration, seed, hardware, dependencies, and license metadata.
- [ ] Run base-versus-tuned evaluation on locked held-out data.
- [ ] Specialize routing for Wrapped, evidence, uncertainty, and follow-up intents.
- [ ] Build the piggy-bank prototype with accessibility and reduced-motion fallback.
- [ ] Generate evidence-backed Wrapped commentary.
- [ ] Add model-driven tone behavior that preserves identical facts.
- [ ] Attach training logs, evaluation JSON, screenshots, PRs, and reviewer sign-offs.

## Gate 4 — Dev 3

- [ ] Integrate the pig into final chat/Wrapped flows.
- [ ] Add user-controlled contextual memory with local deletion/reset behavior.
- [ ] Complete conversation-to-Wrapped provenance handoff.
- [ ] Run final paired benchmarks, confidence intervals, ablations, and error taxonomy.
- [ ] Run a fictional-data usability pilot and document limitations.
- [ ] Complete privacy/offline network testing and document model-download exceptions.
- [ ] Repair and regress all model/tool/evidence failure states.
- [ ] Improve plain-language SLM explanations without implying model-generated amounts.
- [ ] Freeze the final model/configuration and package release artifacts.

## Cross-team product work still ahead

- [ ] Complete the full seven-card Wrapped experience and cross-developer integration.
- [ ] Connect Dev 1 provenance, Dev 2 metrics, Dev 3 narration, and Dev 4 presentation.
- [ ] Complete final accessibility, responsive, latency, memory, quantization, and device audits.
- [ ] Run the full end-to-end beta journey from import through Wrapped, X-Ray, chat, What If?, privacy, and deletion.
- [ ] Write the final report with dataset provenance, model details, evaluation results, ethics, privacy, failures, limitations, and reproduction instructions.

## What does not need to be rebuilt

- Gate 1 local storage, import, correction, deletion, and deterministic finance foundations.
- Gate 2 overview, period comparison, X-Ray, tool contracts, evidence, chat grounding, safety states, and smoke harness.
- The ARM64 development environment and current test infrastructure.
- The static website prototype under `docs/`; it is separate from the Streamlit application.

## Definition of done

Compass is finished when a user can import local data, receive a deterministic and evidence-backed overview, ask grounded questions, explore a complete Wrapped story, inspect every important claim, recover safely from uncertainty or failure, delete local data, and use the product with documented privacy, accessibility, and reproducibility guarantees.

