# Compass Final Report — ACL Format TODO

The final report must use the official ACL LaTeX template and document the
Compass local-first financial assistant, its deterministic financial engine,
model-assisted interaction, and Gate 3–4 evaluation.

## Shared setup

- [ ] Download or copy the official ACL template files into a separate report
  directory: `acl.sty`, bibliography style, and the appropriate `.tex`
  template.
- [ ] Use `\documentclass[11pt]{article}` and `\usepackage[review]{acl}` for
  the review version.
- [ ] Confirm the required venue, year, page limit, anonymity rules, and
  supplementary-material rules before writing the final version.
- [ ] Create a shared bibliography file with DOI or URL fields wherever
  available.
- [ ] Keep all figures, tables, metrics, and claims tied to reproducible
  Compass artifacts; do not invent results.
- [ ] Use fictional/synthetic financial data only.
- [ ] Run the full test suite with:
  `./.venv-arm64/bin/python -m pytest -q`

## Dev 1 — Product and system architecture

### Owned ACL sections

- [ ] `1 Introduction`
- [ ] `3 Compass System Overview`
- [ ] `8 Conclusion` (co-owner with Dev 4)
- [ ] `Figure 1: Compass architecture`

### Writing

- [ ] Draft the Abstract: problem, Compass approach, local-first contribution,
  and measured result.
- [ ] Draft the Introduction:
  - [ ] Explain the problem of trustworthy personal-finance assistance.
  - [ ] State why deterministic calculations and evidence provenance matter.
  - [ ] Summarize Compass's contributions in three to four precise bullets.
- [ ] Draft the System Overview section:
  - [ ] Import and normalization pipeline.
  - [ ] Deterministic calculation layer.
  - [ ] Conversation and Wrapped interfaces.
  - [ ] Evidence/X-Ray path.
- [ ] Create the main architecture figure showing import → database → tools →
  UI/model narration → evidence.

### Evidence

- [ ] Link the architecture figure to the relevant repository modules.
- [ ] Record the supported user journey and the final passing test count.
- [ ] Verify every numerical statement against the current code or artifact.

## Dev 2 — Data, financial correctness, and provenance

### Owned ACL sections

- [ ] `4 Data and Synthetic Financial Records`
- [ ] `5 Deterministic Financial Engine`
- [ ] `6 Evidence, Provenance, and Financial X-Ray`
- [ ] `9 Privacy and Data Protection` (co-owner with Dev 4)
- [ ] `Table 1: Metric-to-source-row mapping`

### Writing

- [ ] Draft the Data and Synthetic Fixtures section.
- [ ] Describe transaction schema, classification, corrections, coverage, and
  partial-month handling.
- [ ] Draft the Deterministic Financial Engine section:
  - [ ] Integer-cent arithmetic.
  - [ ] Income, expense, refund, transfer, and unknown rules.
  - [ ] Exclusion and reconciliation behavior.
- [ ] Draft the Evidence and Financial X-Ray section:
  - [ ] Source rows and result IDs.
  - [ ] Card/source inspection.
  - [ ] Fail-closed behavior for stale or broken evidence.
- [ ] Create a table mapping each displayed metric to its source rows and
  validation rule.

### Evidence

- [ ] Export or link the overview, X-Ray, reconciliation, and coverage test
  artifacts.
- [ ] Include representative synthetic transaction examples, clearly labelled
  as fictional.
- [ ] Confirm that no real financial records or secrets appear in the report.

## Dev 3 — Model, tool routing, and evaluation

### Owned ACL sections

- [ ] `2 Background and Related Work`
- [ ] `7 Model and Tool Routing`
- [ ] `10 Evaluation and Results`
- [ ] `11 Ablations and Error Analysis`
- [ ] `Table 2: Base-versus-tuned benchmark`
- [ ] `Table 3: Error categories and ablations`

### Writing

- [ ] Draft the Model and Tool-Routing section:
  - [ ] Base model and tuned/QLoRA configuration.
  - [ ] Supported intents and tool contracts.
  - [ ] Separation between model narration and deterministic calculations.
  - [ ] Unsupported-question and uncertainty behavior.
- [ ] Draft the Evaluation section:
  - [ ] Dataset split and synthetic-data policy.
  - [ ] Base-versus-tuned comparison.
  - [ ] Tool selection and argument validity.
  - [ ] Groundedness, refusal, uncertainty, tone, and latency metrics.
- [ ] Draft the Ablation and Error Analysis section.
- [ ] Create tables for benchmark results, failure categories, and ablations.

### Evidence

- [ ] Freeze model/checkpoint hashes and runtime metadata.
- [ ] Attach benchmark JSON/JSONL artifacts and reproducible commands.
- [ ] Report confidence intervals or clearly document why a metric is
  descriptive only.
- [ ] Ensure every reported number can be regenerated from the repository.

## Dev 4 — UX, privacy, usability, and release

### Owned ACL sections

- [ ] `3.1 User Experience and Money Wrapped`
- [ ] `9 Privacy, Safety, and Offline Operation` (co-owner with Dev 2)
- [ ] `12 Usability and Accessibility`
- [ ] `13 Limitations`
- [ ] `8 Conclusion` (co-owner with Dev 1)
- [ ] `Figure 2: Wrapped user journey`

### Writing

- [ ] Draft the User Experience section:
  - [ ] Wrapped seven-card storytelling.
  - [ ] Awards, Guess the Damage, What If?, and conversational follow-up.
  - [ ] Evidence inspection and uncertainty messaging.
- [ ] Draft the Privacy, Safety, and Offline Operation section:
  - [ ] Consent-controlled Confessional memory.
  - [ ] Local deletion behavior.
  - [ ] No unexpected financial-data transmission.
  - [ ] Model-download/network exception boundaries.
- [ ] Draft the Usability and Accessibility section.
- [ ] Draft the Limitations section with concrete unresolved risks and scope
  boundaries.
- [ ] Draft the Conclusion and future work.

### Evidence

- [ ] Add usability-pilot protocol and results.
- [ ] Add accessibility, responsive-layout, privacy, and offline audit results.
- [ ] Capture final UI screenshots using only fictional data.
- [ ] Verify reduced-motion, keyboard, contrast, and failure-state behavior.

## Shared paper outline

- [ ] `Abstract` — Dev 1, reviewed by all developers.
- [ ] `1 Introduction` — Dev 1.
- [ ] `2 Background and Related Work` — Dev 3, with citations reviewed by Dev 1.
- [ ] `3 Compass System Overview` — Dev 1.
- [ ] `3.1 User Experience and Money Wrapped` — Dev 4.
- [ ] `4 Data and Synthetic Financial Records` — Dev 2.
- [ ] `5 Deterministic Financial Engine` — Dev 2.
- [ ] `6 Evidence, Provenance, and Financial X-Ray` — Dev 2.
- [ ] `7 Model and Tool Routing` — Dev 3.
- [ ] `10 Evaluation and Results` — Dev 3, with artifacts from Devs 1–4.
- [ ] `11 Ablations and Error Analysis` — Dev 3.
- [ ] `9 Privacy, Safety, and Offline Operation` — Devs 2 and 4.
- [ ] `12 Usability and Accessibility` — Dev 4.
- [ ] `13 Limitations` — Dev 4.
- [ ] `8 Conclusion` — Devs 1 and 4.
- [ ] `References` — Dev 4.

## Final ACL formatting and release pass

- [ ] Remove author-identifying information for anonymous review if required.
- [ ] Use ACL-compatible citations and bibliography commands.
- [ ] Check title, author block, abstract, section numbering, captions, and
  references against the official template.
- [ ] Ensure figures and tables fit the ACL column layout and remain readable.
- [ ] Check that captions explain figures/tables without requiring the main
  text.
- [ ] Add a required Limitations section.
- [ ] Check for overfull boxes, clipped figures, missing references, and broken
  hyperlinks.
- [ ] Compile with the approved engine, preferably `pdflatex` unless the venue
  requires LuaLaTeX/XeLaTeX.
- [ ] Run a clean compile from a fresh checkout or documented environment.
- [ ] Confirm the final PDF page count and anonymization.
- [ ] Run `./.venv-arm64/bin/python -m pytest -q` before submission.
- [ ] Attach the final PDF, source archive, bibliography, figures, benchmark
  artifacts, and reproducibility instructions.
