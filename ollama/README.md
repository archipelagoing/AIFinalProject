# Optional Ollama runtime

This directory is an optional developer path. It is not the default Compass
runtime and must not silently replace the direct Hugging Face/PEFT SLM.

Observed ARM64 environment on 2026-12-17:

- Ollama client: `0.40.22`
- Ollama daemon: not running during verification
- Supported base tag documented by Ollama: `qwen3:1.7b` (Q4_K_M, 1.4GB)
- PEFT adapter conversion: not completed

The checked-in adapter is `adapter_model.safetensors`, which Ollama cannot
consume directly as an `ADAPTER` input. A PEFT-to-GGUF conversion and parity
check are required before building `compass-qwen3-1.7b:v1`.

The versioned [`Modelfile`](Modelfile) is valid for the Qwen3 base runtime. It
does not include the Compass fine-tune and must not be presented as the tuned
release model.

Run the preflight check with:

```sh
python scripts/ollama/preflight.py
```

Do not run the Ollama path as the normal app launch. If the converted model is
ever verified, use:

```sh
COMPASS_ENABLE_OLLAMA=1 streamlit run app.py
```
