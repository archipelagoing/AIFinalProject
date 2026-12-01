# Gate 2 Dev 3 training evidence

Generated on the current `gate2all` branch with the ARM64 environment.

## Automated result

- Dataset: `training/artifacts/g2d3_sft.jsonl`
- Examples: 500
- Split: 400 train / 50 validation / 50 test
- Schema version: `g2-d3-sft-1`
- Unique IDs: 500
- Unique normalized questions: 500
- Leakage errors: 0
- Source policy: `synthetic-template` only
- Semantic near-duplicate scan: passed with review warnings emitted
- Tool intents: income, expenses, category spending, largest expenses, surplus
- Tone variants: gentle, direct, neutral, supportive
- Uncertainty variants: present and schema-valid

## Commands run

```bash
source .venv-arm64/bin/activate
python -m pytest -q tests/python/test_training_pipeline.py
python -m training.generate_sft training/artifacts/g2d3_sft.jsonl --count 500
python -m training.generate_review_packet
```

The focused training tests passed: `3 passed`.

## Artifacts

- `training/artifacts/g2d3_sft.jsonl`
- `training/artifacts/g2d3_sft_split_manifest.json`
- `training/artifacts/g2d3_dev2_review_packet.json`

The generated artifacts are intentionally kept under the ignored `training/artifacts/` directory because they are reproducible build outputs. The review packet remains `pending-human-review` until Dev 2 or another independent reviewer records a decision.

## Review boundary

The semantic scanner combines normalized token-set overlap, bigram overlap, and character similarity. Warnings identify examples for reviewer inspection; they are not silently treated as leakage failures. Human review is still required for:

- financial appropriateness of tool intents and arguments;
- deterministic-number and no-hand-authored-result guarantees;
- leakage boundaries across personas/scenarios;
- empathy, uncertainty, and tone safety.

