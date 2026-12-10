# Compass — Complete Project Scope and Final Product

## 1. Project overview

Compass is a local-first financial wellness application. A user imports a synthetic financial statement, reviews and corrects the imported records, asks evidence-backed questions, and receives a personalized “Money Wrapped” story.

Compass combines:

- Deterministic financial calculations for every monetary result.
- A constrained local small language model (SLM) for intent routing, conversational language, tone, and story narration.
- Evidence links that connect displayed claims to source transactions.
- Privacy-oriented local storage, deletion, and offline behavior.
- An accessible, responsive chat and Wrapped experience.

The SLM is not the financial authority. It may select an approved tool and produce non-numeric language, but approved deterministic tools calculate all amounts.

## 2. Team structure

The engineering plan contains **96 tickets: 24 per developer**. Every ticket requires an implementation, automated or documented manual verification, an evidence artifact, a reviewer, and a PR or linked change.

### Dev 1 — Data integrity, imports, privacy, and analytics UI

Dev 1 owns the data entering and moving through Compass:

- Repository and shared API contracts.
- Synthetic fixtures and golden totals.
- CSV/PDF import, normalization, mapping, and unsupported-file handling.
- Duplicate detection, idempotent re-import, and correction behavior.
- Immutable source provenance.
- Coverage, missing-period, partial-account, refund, transfer, and unknown handling.
- Local database, export, deletion, privacy warnings, and no-telemetry behavior.
- Calendar, heatmap, merchant-alias, and source-completeness UI.
- Import fuzzing, privacy regression, and data-quality benchmarks.
- Final provenance, privacy, and ethics documentation.

Success means imported data is accurate, traceable, correctable, deletable, and never silently double-counted.

### Dev 2 — Financial intelligence, tools, calculations, and charts

Dev 2 owns deterministic financial reasoning:

- SQLite migrations and seed data.
- Integer-cent, sign, refund, transfer, and category rules.
- Income, expense, surplus, merchant, category, comparison, and evidence tools.
- Typed tool contracts and evidence IDs.
- Financial X-Ray drilldowns.
- Ranked insights, awards, guessing-game arithmetic, and What If? scenarios.
- Spending trends, cumulative charts, and chart/award correctness.
- Golden financial suite, grounding validator, and numeric-claim verification.
- Property-based, stress, benchmark, and final numerical-audit work.
- Financial methods, equations, validation, and reported-number sections of the final paper.

Success means every financial number is exact, reproducible, explainable, and traceable to transaction evidence.

### Dev 3 — SLM training, grounded conversation, and model evaluation

Dev 3 owns model-science-to-interaction work:

- Local model/GPU decision record and held-out evaluation set.
- Untuned baseline measurement.
- Approved intent and tool-routing schema.
- Local Ollama routing and validated tool arguments.
- Grounded responses, uncertainty, abstention, and chat safety behavior.
- Synthetic SFT JSONL generation and validation.
- LoRA/QLoRA fine-tuning, adapter/checkpoint management, and reproducibility.
- Base-versus-tuned evaluation, grounding, hallucination, tone, and tool-call metrics.
- Contextual Confessional memory with opt-out and forgetting.
- Chat-to-Wrapped follow-ups.
- Flying ceramic pig prototype and accessibility integration.
- Offline/privacy inference checks, usability pilot, ablations, confidence intervals, and error taxonomy.
- Model, fine-tuning, experiments, results, and reproducibility sections of the final paper.

Success means the SLM selects only approved tools, never invents financial facts, handles uncertainty safely, and shows measurable behavior on a locked evaluation set.

### Dev 4 — Product runtime, UX, accessibility, and integration

Dev 4 owns the user-facing runtime:

- Brand tokens, accessible components, navigation, and import/review UI.
- Chat visual language, tone selector, and constrained tool-call parser.
- Browser smoke and Playwright coverage.
- Model adapter and inference runtime.
- Model identity/status, story shell, transitions, and responsive navigation.
- Chat/story handoff, Confessional, What If?, and flying-pig states.
- Reduced-motion, keyboard, screen-reader, contrast, and responsive behavior.
- End-to-end QA, quantization latency/RAM benchmarks, onboarding, and empty states.
- Cross-platform smoke testing, release hardening, demo packaging, and final presentation integration.

Success means a first-time user can complete the supported journey without developer intervention in an accessible, responsive interface.

## 3. Delivery gates

### Gate 1 — Trustworthy foundations

The team establishes the contracts and data foundation:

- Import synthetic CSV/PDF statements.
- Normalize records into the local database.
- Calculate exact totals from integer cents.
- Preserve source provenance and evidence IDs.
- Correct records without overwriting original source values.
- Detect duplicate or conflicting imports.
- Delete local data safely.
- Define the approved SLM/tool contract.
- Establish the untuned model baseline and held-out evaluation set.
- Build the initial chat, loading, and error states.

Gate 1 succeeds when the team can run `import → preview → total → ask → X-Ray` from a clean checkout without fabricated numbers.

### Gate 2 — Vertical Slice

Gate 2 connects the core system end to end:

- SLM routing to approved tools.
- Deterministic tool execution.
- Grounded chat response.
- Synthetic SFT data pipeline.
- Invalid-tool, unavailable-data, uncertainty, timeout, and abstention states.
- Evidence-bearing conversation traces.

The full Gate 2 Dev 3 scope is documented in [`dev3/g2d3todo.md`](dev3/g2d3todo.md). It contains three tickets:

1. `CMP-1114-D3-01` — End-to-end tool conversation.
2. `CMP-1114-D3-02` — Training data pipeline.
3. `CMP-1114-D3-03` — Chat safety UX.

Gate 2 succeeds when a synthetic-fixture question produces a validated approved-tool call, a deterministic result, a grounded response, and safe behavior for invalid or unavailable requests.

### Gate 3 — Wrapped Alpha

Gate 3 turns the vertical slice into the main product experience:

- Fine-tuned local SLM checkpoint.
- Base-versus-tuned smoke comparison.
- Seven-card Wrapped story schema.
- Calendar/heatmap, insights, charts, awards, guessing game, receipts, Confessional, and What If? integration.
- Grounded narration generated from real synthetic fixture facts.
- Accessible flying ceramic pig prototype.
- Contextual follow-up conversation.
- Full import/chat/Wrapped beta journey.

Gate 3 succeeds when all major Wrapped contributions render together and the first tuned checkpoint is reproducible.

### Gate 4 — Release candidate and research evidence

The final engineering gate focuses on reliability and measured claims:

- Locked base-versus-tuned benchmark.
- Tool-selection, argument, grounding, tone, and abstention metrics.
- Financial golden-suite and numerical audit.
- Import precision/recall and coverage metrics.
- Privacy, deletion, and offline network audit.
- Quantized-device latency, memory, and model-size measurements.
- Accessibility and responsive audit.
- Fictional-data usability pilot.
- Ablations, confidence intervals, and failure categories.
- Final end-to-end demo, reproducibility scripts, and release documentation.

Gate 4 succeeds when a clean supported machine can run the full product journey with no unresolved P0/P1 issues and all important claims have measured evidence.

## 4. How the SLM is built

### Contract first

Compass defines a small approved intent set:

- `get_income`
- `get_expenses`
- `get_category_spending`
- `get_largest_expenses`
- `get_surplus`

Requests contain only `tool`, `month`, nullable `category`, and bounded `limit` fields. The request is validated against a JSON schema, and the model cannot change the deterministic interpretation of the question.

### Deterministic parsing before model routing

Supported questions are parsed first by `compass.questions.parse_question`. Unsupported, ambiguous, multi-period, malformed, or unavailable-period questions are rejected before a model call.

No transaction amounts, descriptions, source rows, or private user statements are sent to the model for routing.

### Local model routing

The router in `compass/ollama.py`:

- Uses only loopback Ollama at `127.0.0.1:11434`.
- Requires a local GGUF model.
- Rejects cloud or remote model metadata.
- Requests structured JSON with bounded generation settings.
- Validates the returned schema and exact filters.
- Falls back to deterministic routing on timeout, invalid output, or unavailable Ollama.

### Deterministic execution

`compass.questions.execute` dispatches only approved intents. Tools calculate from imported and corrected transaction rows using integer cents and return evidence-bearing answers. The SLM does not calculate, mutate, or override financial facts.

### SFT and fine-tuning

The training pipeline generates synthetic examples containing approved tool traces, empathetic responses, uncertainty, abstention, and tone variants. The current artifact is [`training/artifacts/g2d3_sft.jsonl`](training/artifacts/g2d3_sft.jsonl), generated with:

```bash
python3 -m training.generate_sft
```

The pipeline currently produces 500 validated examples. Before fine-tuning, the team must create immutable train/validation/test splits, run duplicate and leakage scans, and lock the held-out evaluation set. The later model-training stage uses LoRA/QLoRA on a small local model and records the base model, adapter, tokenizer/configuration, seed, dataset version, hardware, and training logs.

## 5. Final working product

The final product should be a local desktop/browser-on-localhost MVP that allows a user to:

1. Launch Compass locally.
2. Import a supported synthetic CSV or PDF statement.
3. See import results, unsupported-file warnings, coverage, and provenance.
4. Review and correct classifications while retaining original source values.
5. Avoid duplicate counting on re-import.
6. Ask supported financial questions in chat.
7. See loading, validated tool activity, grounded answers, formulas, and source evidence.
8. Receive safe clarification or abstention when the request is unsupported, ambiguous, unavailable, or uncertain.
9. Open X-Ray details for every important financial claim.
10. Play through Money Wrapped with seven cards, charts, awards, guessing, reveal, receipts, and evidence.
11. Ask contextual follow-ups and use the Confessional without fabricated motives or judgment.
12. Run What If? scenarios with explicit assumptions and deterministic arithmetic.
13. See the flying ceramic pig in supported interaction states, with an accessible reduced-motion fallback.
14. Export or delete local records and understand the privacy/offline limitations.
15. Complete the experience with keyboard navigation and supported responsive layouts.

The core product journey is:

```text
Import → Preview → Correct → Ask → Validate → Tool trace → Grounded answer
  → X-Ray → Guess → Reveal → Receipts → Confessional → What If? → Delete
```

## 6. Final acceptance criteria

The product is ready only when:

- All supported monetary values match deterministic golden fixtures.
- Every displayed numeric claim has source evidence or an explicit deterministic calculation.
- Unsupported or unsafe model/tool requests cannot produce fabricated financial answers.
- The full journey works from a clean supported installation.
- Import, correction, duplicate, deletion, and privacy behaviors are tested.
- The local model identity, adapter/configuration, dataset version, and benchmark commands are recorded.
- Base-versus-tuned results are reported on a locked held-out set with sample sizes and limitations.
- Offline/local processing behavior is verified on the target machine.
- Accessibility, reduced-motion, keyboard, and responsive checks are documented.
- No unresolved P0/P1 issues remain at freeze.
- Screenshots, JSON traces, test outputs, benchmark artifacts, PRs, and reviewer sign-offs are archived.

## 7. Evidence and research deliverables

The final repository should include:

- Source code and setup instructions.
- Synthetic fixtures and golden expected results.
- Passing test output and clean-install verification.
- Tool schemas and evidence contracts.
- SFT dataset, split manifest, validators, and leakage report.
- Base/tuned benchmark JSONL and summary tables.
- Financial accuracy, grounding, import, privacy, latency, and usability results.
- Failure examples, limitations, ethics notes, and reproducibility instructions.
- Screenshots and final demo recording.
- ACL-style report with system, dataset, model training, experiments, results, ablations, ethics, limitations, and appendix sections.

## 8. Explicit non-goals

Compass is a functional research-grade local MVP, not a commercially certified banking product. The following are outside the current scope:

- Automatic bank synchronization.
- Real SMS ingestion.
- Native mobile deployment.
- Commercial billing or subscriptions.
- Voice interaction.
- Full-scale commercial security certification.
- Claims of financial advice, guaranteed savings, or market-scale product validation.

Stretch features may be implemented only after core P0/P1 work is green and must be explicitly marked as stretch or descoped.
