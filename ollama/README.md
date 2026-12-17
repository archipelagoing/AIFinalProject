# Optional Ollama runtime

This directory is an optional developer path. It is not the default Compass
runtime and must not silently replace the direct Hugging Face/PEFT SLM.

Observed ARM64 environment on 2026-12-17:

- Ollama client: `0.40.22`
- Ollama daemon: not running during verification
- Supported base tag documented by Ollama: `qwen3:1.7b` (Q4_K_M, 1.4GB)
- PEFT adapter conversion: completed locally to merged F16 and Q4_K_M GGUF

The checked-in adapter is `adapter_model.safetensors`, which Ollama cannot
consume directly as an `ADAPTER` input. It was merged into the pinned base
model and converted locally to `model/ollama/qwen3-1.7b-compass-q4_k_m.gguf`.
The generated model files are local build artifacts and are not committed.

The versioned [`Modelfile`](Modelfile) points at the locally generated tuned
GGUF. Ollama 0.40.x requires the absolute local path shown in that file; update
it when using a different checkout. Run `ollama create compass-qwen3-17b-v1 -f
ollama/Modelfile` after generating the GGUF.

Run the preflight check with:

```sh
python scripts/ollama/preflight.py
```

Do not run the Ollama path as the normal app launch. If the converted model is
ever verified, use:

```sh
COMPASS_ENABLE_OLLAMA=1 streamlit run app.py
```
