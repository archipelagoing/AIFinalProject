"""Reproducible loopback benchmark for a local quantized Ollama model.

The benchmark sends only synthetic routing/narration prompts. It never sends
transaction rows, amounts, descriptions, or user statements to the model.
"""

import argparse
from datetime import datetime, timezone
from dataclasses import asdict
import json
import math
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Support both `python -m scripts.benchmark_local_quantization` and the
# repository's documented `python scripts/benchmark_local_quantization.py`.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from compass import ollama
from compass.questions import Request


DEFAULT_MODEL = "qwen3:1.7b-q4_K_M"
DEFAULT_SAMPLES = 20
DEFAULT_WARMUPS = 3
BENCHMARK_CONFIG = {
    "temperature": 0,
    "stream": False,
    "route_num_predict": 160,
    "route_num_ctx": 2048,
    "narration_num_predict": 64,
    "narration_num_ctx": 1024,
}


def percentile(values: list[float], probability: float) -> float:
    """Nearest-rank percentile, deterministic for small benchmark samples."""
    if not values or not 0 < probability <= 1:
        raise ValueError("Percentile requires nonempty values and probability in (0, 1].")
    return sorted(values)[max(0, math.ceil(len(values) * probability) - 1)]


def hardware_profile() -> dict[str, str | int | None]:
    """Collect reproducible host facts without requiring a third-party package."""
    profile: dict[str, str | int | None] = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "ollama_binary": shutil.which("ollama"),
        "memory_bytes": None,
        "cpu_model": None,
    }
    if sys.platform == "darwin":
        profile["memory_bytes"] = _sysctl_int("hw.memsize")
        profile["cpu_model"] = _sysctl_text("machdep.cpu.brand_string") or _sysctl_text("hw.model")
    elif Path("/proc/meminfo").is_file():
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                profile["memory_bytes"] = int(line.split()[1]) * 1024
                break
    return profile


def _sysctl_text(name: str) -> str | None:
    try:
        result = subprocess.run(["sysctl", "-n", name], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    value = result.stdout.strip()
    return value or None


def _sysctl_int(name: str) -> int | None:
    value = _sysctl_text(name)
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def ollama_rss_mb() -> float | None:
    """Return total RSS of local Ollama processes, when the OS exposes it."""
    try:
        result = subprocess.run(["ps", "-axo", "pid=,rss=,command="], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    rss_kb = 0
    for line in result.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) == 3 and "ollama" in parts[2].casefold():
            try:
                rss_kb += int(parts[1])
            except ValueError:
                continue
    return round(rss_kb / 1024, 2) if rss_kb else None


def _valid_model_name(model: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_.:/-]{1,120}", model)) and "cloud" not in model.casefold()


def _local_metadata(model: str) -> dict:
    details = ollama._post("/api/show", {"model": model}, time.monotonic() + ollama.TIMEOUT_SECONDS)
    if details.get("remote_host") or details.get("remote_model"):
        raise ValueError("Remote Ollama model metadata is not allowed.")
    if details.get("details", {}).get("format") != "gguf":
        raise ValueError("A local GGUF model is required for this benchmark.")
    metadata = details.get("details", {})
    return {
        "format": metadata.get("format"),
        "family": metadata.get("family"),
        "parameter_size": metadata.get("parameter_size"),
        "quantization_level": metadata.get("quantization_level"),
    }


def _route_payload(model: str) -> dict:
    expected = Request("get_income", "2026-05")
    return {
        "model": model,
        "stream": False,
        "format": ollama.INTENT_SCHEMA,
        "options": {"temperature": 0, "num_predict": 160, "num_ctx": 2048},
        "messages": [
            {"role": "system", "content": "Route the synthetic question to the supplied JSON schema. Do not calculate money. Return only JSON."},
            {"role": "user", "content": json.dumps({"question": "What was my income in May 2026?", "validated_request": asdict(expected)})},
        ],
    }


def _narration_payload(model: str) -> dict:
    return {
        "model": model,
        "stream": False,
        "format": ollama.NARRATION_SCHEMA,
        "options": {"temperature": 0, "num_predict": 64, "num_ctx": 1024},
        "messages": [
            {"role": "system", "content": "Select one approved non-numeric response line. Return only the required JSON object."},
            {"role": "user", "content": json.dumps({"tool": "get_income"})},
        ],
    }


def _validate_response(name: str, response: dict) -> None:
    if response.get("done") is not True:
        raise ValueError(f"{name} returned an incomplete response.")
    message = response.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if name == "validated_route":
        ollama.parse_model_output(content, Request("get_income", "2026-05"))
        return
    if name == "approved_narration":
        candidate = json.loads(content, parse_constant=ollama._reject_constant)
        ollama.NARRATION_VALIDATOR.validate(candidate)
        return
    raise ValueError(f"Unknown benchmark workload: {name}")


def _measure(name: str, model: str, payload: dict, warmups: int, samples: int) -> dict:
    for _ in range(warmups):
        response = ollama._post("/api/chat", payload, time.monotonic() + ollama.TIMEOUT_SECONDS)
        _validate_response(name, response)
    latencies = []
    peak_rss = 0.0
    for _ in range(samples):
        started = time.perf_counter_ns()
        response = ollama._post("/api/chat", payload, time.monotonic() + ollama.TIMEOUT_SECONDS)
        elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000
        _validate_response(name, response)
        latencies.append(round(elapsed_ms, 3))
        rss = ollama_rss_mb()
        if rss is not None:
            peak_rss = max(peak_rss, rss)
    return {
        "samples": samples,
        "warmups": warmups,
        "latency_ms": {
            "min": min(latencies),
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "max": max(latencies),
        },
        "peak_ollama_rss_mb": peak_rss or None,
    }


def run(model: str, warmups: int = DEFAULT_WARMUPS, samples: int = DEFAULT_SAMPLES) -> dict:
    if not _valid_model_name(model):
        raise ValueError("Model must be a local, non-cloud Ollama model name.")
    if type(warmups) is not int or warmups < 0 or type(samples) is not int or samples < 1:
        raise ValueError("Warmups must be nonnegative and samples must be positive integers.")
    metadata = _local_metadata(model)
    return {
        "status": "complete",
        "model": model,
        "model_metadata": metadata,
        "hardware": hardware_profile(),
        "configuration": BENCHMARK_CONFIG,
        "workloads": {
            "validated_route": _measure("validated_route", model, _route_payload(model), warmups, samples),
            "approved_narration": _measure("approved_narration", model, _narration_payload(model), warmups, samples),
        },
        "data_policy": {
            "transaction_rows_sent_to_model": False,
            "real_statements_sent_to_model": False,
            "network_scope": "127.0.0.1:11434 only",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--warmups", type=int, default=DEFAULT_WARMUPS)
    parser.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-unavailable", action="store_true",
                        help="Emit a blocked artifact and exit 0 when Ollama/model is unavailable.")
    args = parser.parse_args()
    started = datetime.now(timezone.utc).isoformat()
    try:
        report = run(args.model, args.warmups, args.samples)
    except (OSError, ValueError, TimeoutError) as error:
        report = {
            "status": "blocked",
            "model": args.model,
            "hardware": hardware_profile(),
            "configuration": BENCHMARK_CONFIG,
            "reason": str(error),
            "data_policy": {
                "transaction_rows_sent_to_model": False,
                "real_statements_sent_to_model": False,
                "network_scope": "127.0.0.1:11434 only",
            },
        }
    report["started_at_utc"] = started
    rendered = json.dumps(report, indent=2, sort_keys=True)
    print(rendered)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["status"] == "complete" or args.allow_unavailable else 2


if __name__ == "__main__":
    raise SystemExit(main())
