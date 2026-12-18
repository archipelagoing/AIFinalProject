# Compass release notes

## Dev 3 ARM verification — 2026-12-17

Supported local verification target:

- Hardware: Apple M5, 10-core GPU, Metal 4; native `arm64` process.
- Operating system: macOS 26.6.
- Python: 3.12.2 in `.venv-arm64`.
- Accelerator: PyTorch MPS and MLX GPU. MPS and MLX were both verified from a normal local Terminal session.
- SLM setup: `source .venv-arm64/bin/activate && python -m pip install -r requirements.txt`; verify the pinned base snapshot and adapter are available, then run `streamlit run app.py`.
- Normal conversational mode requires the local Qwen3-1.7B + Compass LoRA adapter. Ollama is an alternate developer mode only: `COMPASS_ENABLE_OLLAMA=1 streamlit run app.py`.
- Model: `Qwen/Qwen3-1.7B`.
- Base model revision: `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`.
- Tokenizer revision: `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`.
- Fine-tuning: LoRA adapter, rank 16, alpha 32, dropout 0.05, targeting `q_proj`, `k_proj`, `v_proj`, and `o_proj`.
- Quantization: `none-mps-lora`; the stored adapter is not a quantized model.

Key ARM dependency versions are captured by the active environment and
`requirements.txt` / `requirements-dev.txt`:

```text
torch==2.15.0
transformers==5.27.0
peft==0.22.0
pydantic==2.14.4
streamlit==1.67.0
mlx==0.32.5
mlx-lm==0.32.2
sentencepiece==0.2.3
safetensors==0.8.0
accelerate==1.16.0
```

The full base-versus-tuned synthetic evaluation produced 80 cases per
condition, 100% groundedness, zero possible numeric inventions, and mean
latencies of 1.8392 seconds (base) and 1.9241 seconds (tuned). Outputs are in
`model/gate4/base_results.jsonl` and `model/gate4/tuned_results.jsonl`.

## Clean-checkout verification

On 2026-12-17, a local Git clone of commit `20848d8` ran:

```text
./.venv-arm64/bin/python -m pytest -q
```

Result: **1,599 passed in 40.46s**. Full output is recorded in
`artifacts/release/clean-checkout-pytest-20261217.txt`.
