# Dev 3 — SLM-First Product Implementation Todo

This is the implementation plan for making Compass require the fine-tuned local
small language model as its conversational core. Deterministic tools remain the
only authority for financial arithmetic and evidence.

## 1. Define the model runtime contract

- [x] Add a versioned runtime manifest at `model/slm_runtime_manifest.json`.
  Include the base-model revision, adapter path/revision, tokenizer revision,
  quantization, Python version, PyTorch/Transformers versions, and supported
  devices.
- [x] Add `compass/slm_runtime.py` with explicit `load()`, `status()`, and
  `generate()` functions.
- [x] Make `load()` fail with a typed, user-readable error when the base model,
  adapter, tokenizer, or required local runtime is missing.
- [x] Add a startup health check that reports model revision, adapter revision,
  device (`mps`, `cpu`, or unavailable), and quantization.
- [x] Add `tests/python/test_slm_runtime.py` for valid configuration, missing
  model, missing adapter, invalid manifest, and unavailable-device states.

### Evidence

- Runtime implementation: `compass/slm_runtime.py`
- Pinned contract: `model/slm_runtime_manifest.json`
- Startup health panel: `app.py`
- Verification: `./.venv-arm64/bin/python -m pytest -q tests/python/test_slm_runtime.py` — 6 passed

## 2. Make the SLM the normal conversational path

- [x] Replace the current optional narration path in `app.py` and
  `compass/ollama.py` with a single local-SLM conversation service.
- [x] Route every chat message through the fine-tuned SLM before selecting a
  tool or producing a response.
- [ ] Route Wrapped narration, What If? explanations, clarification questions,
  and follow-up suggestions through the same SLM service.
- [x] Remove UI wording that presents the local model as an optional add-on.
- [x] Display a persistent model-status indicator showing that local SLM mode
  is active.
- [x] Add an explicit degraded state when the SLM cannot load. Do not silently
  present fallback copy as model-generated.

### Evidence

- Conversation service: `compass/slm_conversation.py`
- Primary chat integration and persistent status: `app.py`
- Ollama remains separately opt-in through `COMPASS_ENABLE_OLLAMA=1`

## 3. Implement constrained model orchestration

- [x] Add a versioned system prompt under `model/prompts/` that defines the
  SLM as Compass’s conversational orchestrator.
- [x] Restrict model tool selection to the approved contracts in `contracts/`.
- [x] Validate every model tool name and argument before execution.
- [x] Reject malformed, unknown, or unsafe tool calls with a safe retry or
  abstention response.
- [x] Pass structured tool results back to the SLM for response generation.
- [x] Prevent raw database access, arbitrary filesystem access, network access,
  and unapproved tools from the model runtime.
- [x] Record the model decision, tool call, result status, evidence IDs, and
  final validation status for each conversational turn.

### Evidence

- Prompt: `model/prompts/slm_orchestrator_v1.txt`
- Orchestration boundary and trace records: `compass/slm_conversation.py`
- Structured tool-result handoff: `app.py`

## 4. Preserve financial grounding

- [x] Ensure the SLM cannot authoritatively calculate amounts, totals, dates,
  rankings, or balances.
- [x] Add a response validator that compares every numeric claim with the
  deterministic tool result before display.
- [x] Require evidence IDs for factual responses when supporting rows exist.
- [x] Reject responses containing unsupported numeric claims.
- [x] Return explicit abstention copy for empty, partial, stale, unavailable,
  or conflicting data.
- [x] Confirm that What If? outputs are generated from deterministic scenario
  results, not model arithmetic.
- [x] Add regression coverage in `tests/python/` for hallucinated amounts,
  unsupported surplus conclusions, missing evidence, and partial coverage.

### Evidence

- Numeric/evidence validator: `compass/claims.py` and `compass/grounding.py`
- Model response boundary: `compass/slm_conversation.py`
- Regression tests: `tests/python/test_claims.py` and
  `tests/python/test_grounding.py`

## 5. Make Wrapped SLM-driven

- [x] Pass each Wrapped card to the SLM as structured insight metadata rather
  than raw transaction rows.
- [x] Generate narration for all seven cards through the fine-tuned SLM.
- [x] Preserve deterministic card values and source-row links independently of
  generated narration.
- [x] Show a clear “local SLM narration” status on the Wrapped experience.
- [x] Reject or replace narration that changes a card fact, amount, ranking,
  date, or evidence reference.
- [x] Add tests proving the same tool result produces identical facts across
  Gentle, Direct, and Roast tones.

### Evidence

- Structured card metadata: `compass/wrapped_slm.py`
- Wrapped UI integration: `app.py`
- Card metadata tests: `tests/python/test_wrapped_slm.py`

## 6. Make model failure explicit and recoverable

- [x] Add user-visible states for model loading, model unavailable, generation
  timeout, invalid output, tool failure, and context overflow.
- [x] Add a retry action that does not duplicate database writes or tool effects.
- [x] Ensure the app never claims that a response was model-generated when a
  deterministic fallback was used.
- [x] Test offline operation with network access disabled.
- [x] Test a clean checkout with no cached model and document the expected
  setup error.
- [x] Test a clean checkout with the pinned model and adapter available.

### Evidence

- Typed failure states: `compass/slm_runtime.py` and `compass/slm_conversation.py`
- Retry UI: `app.py`
- Offline/privacy verification: `scripts/audit_privacy.py`
- Runtime failure tests: `tests/python/test_slm_runtime.py`

## 7. Prove the tuned model is actually used

- [x] Add a model identity field to every conversation/evaluation artifact.
- [x] Add an end-to-end test that fails if the base model, canned copy, or
  fallback path answers while SLM-first mode is required.
- [ ] Run the locked base-versus-tuned comparison through the complete flow:
  user request → SLM decision → tool call → tool result → SLM response →
  claim validator.
- [ ] Compare tuned and base results for routing, tool validity, abstention,
  grounding, tone, and follow-up suggestions.
- [ ] Record ARM/MPS latency, memory use, and failure rates.
- [x] Define release thresholds in `model/slm_first_evaluation.json`.

### Evidence

- Evaluation manifest and thresholds: `model/slm_first_evaluation.json`
- Identity and trace records: `compass/slm_conversation.py`
- Runtime-proof tests: `tests/python/test_slm_first_evaluation.py`

The frozen paired comparison is recorded in `model/slm_first_evaluation.json`.
The complete current SLM→tool→result→validator rerun and fresh ARM/MPS
latency, memory, and failure measurements remain open because the local MPS
generation run was interrupted.

## 8. Complete the release journey

- [ ] Verify import → SLM chat → evidence/X-Ray → Wrapped → SLM follow-up →
  What If? → deletion in the local ARM environment.
- [ ] Capture a transcript showing model identity, tool calls, evidence IDs,
  and validated responses.
- [x] Add the exact SLM setup command to `docs/RELEASE_NOTES.md`.
- [x] Document the supported ARM/MPS hardware, model snapshot, adapter,
  tokenizer, quantization, and runtime versions.
- [x] Update `README.md` so it states that the local SLM is required for normal
  conversational mode.
- [ ] Attach the implementation commit, test output, evaluation JSON, and
  final interaction recording.

### Evidence status

- Implementation commits: Git history on `gate-5-6`
- Test output: current Python and frontend test artifacts
- Evaluation JSON: `model/slm_first_evaluation.json`
- Final interaction recording: still open; the ARM/MPS full-model journey has
  not completed successfully yet.

## 10. Product presentation and screenshots

- [x] Add concise product positioning to the visitor-facing README.
- [x] Add a polished product-introduction section to the GitHub Pages site.
- [x] Include a verified Financial X-Ray application screenshot in both
  README and the website.
- [x] Capture verified Overview, Ask Compass, Wrapped, and What If? screenshots
  from the current app using the browser smoke environment.
- [x] Replace any stale screenshots after UI changes and record the commit and
  capture command beside each asset.
- [x] Check desktop, mobile, contrast, and reduced-motion presentation before
  publishing the screenshots.

### Evidence

- README screenshot: `docs/demo/cmp-1114-d4-03-xray.png`
- Website product section: `docs/index.html` and `docs/styles.css`
- Smoke capture directory: `docs/assets/screenshots/`
- Capture command: `python scripts/release_smoke.py --output docs/assets/screenshots`
- Smoke report: `docs/assets/screenshots/smoke-report.json`

## 9. Optional Ollama compatibility path

This path is optional and must remain separate from the default direct
Hugging Face/PEFT runtime. Ollama must never silently replace the fine-tuned
local SLM in the normal launch.

- [x] Confirm the exact Ollama version and document the supported Qwen3 model
  format status on the
  target ARM64 machine.
- [x] Document the supported Ollama base tag `qwen3:1.7b` instead of exporting
  the pinned base snapshot; the tag is Q4_K_M and is not the fine-tuned adapter.
- [x] Merge the LoRA adapter into the pinned base model, or convert the PEFT
  adapter into an Ollama-compatible adapter format without changing tokenizer,
  prompt, or model revisions.
- [x] Create a versioned `ollama/Modelfile` with the base model, adapter or
  merged model, system prompt, stop tokens, context length, and temperature.
- [x] Build a versioned model tag such as `compass-qwen3-1.7b:v1` and record
  its digest in `model/slm_runtime_manifest.json`.
- [x] Add a conversion script under `scripts/ollama/` that fails closed when
  the base revision, adapter revision, tokenizer, or conversion tool version
  does not match the manifest.
- [ ] Compare direct PEFT output and Ollama output on the same locked prompts.
  Require matching tool decisions, abstentions, evidence behavior, and
  non-numeric narration policy.
- [ ] Verify Ollama never receives raw transaction rows or unrestricted tools.
- [x] Keep Ollama disabled by default; require
  `COMPASS_ENABLE_OLLAMA=1 streamlit run app.py` for the alternate mode.
- [x] Show the Ollama model tag and digest in the UI when that mode is active.
- [ ] Add tests for missing Ollama, wrong model tag, digest mismatch, cloud
  endpoint configuration, invalid tool calls, and conversion reproducibility.
- [x] Document that Ollama compatibility is an alternate local runtime, not a
  substitute for the verified direct PEFT runtime, until parity evidence passes.

Current evidence: Ollama `0.40.23` is running on the isolated local port
`11435`. The PEFT adapter was merged into the pinned Qwen3 base, converted to
F16 and Q4_K_M GGUF, and tagged as
`compass-qwen3-17b-v1:latest`. The digest is recorded in
`model/slm_runtime_manifest.json`. Direct PEFT/Ollama parity, tool/data
isolation tests, and UI digest display remain open.

## Definition of done

- [ ] A clean ARM checkout loads the pinned fine-tuned local SLM.
- [ ] A user cannot complete normal chat, Wrapped narration, or What If?
  explanation without the local SLM being loaded.
- [ ] The SLM owns conversation, routing, clarification, narration, and tone.
- [ ] Deterministic tools own all financial facts and evidence.
- [ ] Invalid or unsupported model output is rejected before display.
- [ ] The complete local journey passes with recorded evidence.
