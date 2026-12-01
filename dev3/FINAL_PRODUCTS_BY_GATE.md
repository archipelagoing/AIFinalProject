# Compass Final Product by Gate

This document defines the expected product outcome at the end of each gate. A gate is complete only when the user-visible product, deterministic guarantees, verification evidence, and cross-owner review all agree.

## Gate 1 — Foundations

The final Gate 1 product is a trustworthy local financial-data foundation.

- A local Streamlit application stores data in SQLite.
- Synthetic checking and savings statements can be imported, validated, reviewed, corrected, and deleted.
- Duplicate, malformed, unsupported, and suspicious imports fail safely.
- Transaction classification and signed integer-cent calculations are deterministic.
- Approved finance tools have strict schemas and source/evidence IDs.
- A first bounded chat slice routes questions without generating financial facts.
- Privacy, deletion, accessibility, design-system, and smoke-test foundations exist.

User outcome: a user can import fictional financial activity locally, inspect and correct it, and trust that every displayed amount comes from deterministic source data.

## Gate 2 — Vertical Slice

The final Gate 2 product is an end-to-end evidence-backed Compass journey.

- Overview cards show spending, purchases, refunds, cash flow, merchants, categories, exclusions, and coverage.
- Period comparisons and category trends disclose missing or partial data.
- X-Ray drills displayed amounts into included/excluded source rows and reconciliation evidence.
- Chat routes only to approved tools and wraps deterministic results in grounded language.
- Tone changes wording only; it never changes facts or amounts.
- Invalid tools, unavailable data, uncertainty, timeouts, and runtime errors fail closed.
- Corrections refresh derived results while preserving original source records.
- Responsive UI, charts, privacy messaging, and desktop/mobile browser smoke evidence are complete.

User outcome: a user can ask a financial question, inspect the calculation and source rows behind the answer, correct mistakes safely, and understand when evidence is incomplete.

## Gate 3 — Wrapped Alpha

The final Gate 3 product is a personalized, grounded Money Wrapped alpha.

- A reproducible LoRA/QLoRA adapter/checkpoint is trained and documented.
- Base-versus-tuned evaluation is run on locked held-out data for tool accuracy, groundedness, uncertainty, and tone.
- Seven Wrapped cards are generated from deterministic metrics with provenance.
- Insights are ranked, deduplicated, eligibility-filtered, diverse, and evidence-backed.
- Guess the Damage, reveal, Money Awards, receipts, charts, and What If? connect to the verified data layer.
- Confessional and conversation-to-Wrapped handoffs work without losing context or evidence.
- The flying ceramic pig has accessible states and reduced-motion fallback.
- Model-driven tone variation preserves identical underlying facts.

User outcome: a user receives an engaging personal spending story and playful exploration experience without the model changing, inventing, or obscuring financial facts.

## Gate 4 — End-to-End Beta

The final Gate 4 product is a release-candidate beta with reproducible research evidence.

- Supported statement formats, correction behavior, onboarding, responsive layouts, and fallbacks are reliable.
- Full Wrapped, chat, import, privacy, deletion, and recovery journeys pass end-to-end regression.
- Final model benchmarks, ablations, confidence intervals, numerical audits, and error taxonomy are complete.
- Offline/network, privacy, latency, RAM, quantization, accessibility, and device audits are complete.
- A fictional-data usability pilot documents findings and limitations.
- Model/configuration is frozen and the release can be installed, demonstrated, and reproduced.

User outcome: a new user can complete the full import-to-Wrapped journey reliably and accessibly, understand provenance and limitations, and use Compass without unapproved financial-data transmission.

