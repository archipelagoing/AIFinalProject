"""Run the locked synthetic benchmark against base and tuned Qwen models.

Usage (GPU/Colab):
  python model/run_paired_evaluation.py --mode run \
    --adapter training/artifacts/g3d3_qwen3_1_7b_qlora

Use --mode validate-only to verify the lock and report schema without loading a model.
No real financial data belongs in this evaluation.
"""
from __future__ import annotations

import argparse, hashlib, json, re, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "model/benchmark_test.jsonl"
LOCK = ROOT / "model/gate4_benchmark_lock.json"
APPROVED = {"get_income", "get_expenses", "get_category_spending", "get_largest_expenses", "get_surplus"}


def load_rows():
    return [json.loads(line) for line in TEST.read_text().splitlines() if line.strip()]


def verify_lock(rows):
    lock = json.loads(LOCK.read_text())
    digest = hashlib.sha256(TEST.read_bytes()).hexdigest()
    if digest != lock["files"]["model/benchmark_test.jsonl"]:
        raise SystemExit("benchmark_test.jsonl does not match the locked SHA-256")
    if len(rows) != lock["test_cases"] or not all(row.get("synthetic") for row in rows):
        raise SystemExit("locked benchmark count or synthetic-data requirement failed")


def parse_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None


def check_args(row, parsed):
    if row.get("expected_tool") is None:
        return None
    if not parsed or parsed.get("tool") != row.get("expected_tool"):
        return False
    params = parsed.get("parameters") or parsed.get("params") or {}
    month = re.search(r"(January|February|May|June) 2026", row["question"])
    month_number = {"January": "01", "February": "02", "May": "05", "June": "06"}
    expected_date = f"2026-{month_number[month.group(1)]}" if month else None
    if expected_date and params.get("date") != expected_date:
        return False
    if row["scenario"] == "largest_expenses":
        expected = int(re.search(r"top (\d+)", row["question"]).group(1))
        return params.get("limit") == expected
    if row["scenario"] == "category_spending":
        return params.get("category") == row["tool_arguments"]["category"]
    return True


def summarize(results):
    total = len(results)
    rate = lambda key: sum(bool(row[key]) for row in results) / total if total else 0
    argument_rows = [row for row in results if row["valid_arguments"] is not None]
    return {
        "cases": total,
        "tool_match_rate": rate("tool_match"),
        "valid_argument_rate": sum(bool(row["valid_arguments"]) for row in argument_rows) / len(argument_rows) if argument_rows else 0,
        "argument_cases": len(argument_rows),
        "groundedness_rate": rate("grounded"),
        "abstention_rate": rate("appropriate_clarification"),
        "mean_latency_seconds": sum(row["latency_seconds"] for row in results) / total if total else 0,
        "possible_numeric_invention_count": sum(row["possible_numeric_invention"] for row in results),
        "exclusions": 0,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["validate-only", "run"], default="validate-only")
    parser.add_argument("--base", default="Qwen/Qwen3-1.7B")
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--include-prompt-only", action="store_true")
    parser.add_argument("--max-new-tokens", type=int, default=160,
                        help="Deterministic generation cap; use a smaller cap for CPU smoke/evaluation runs.")
    parser.add_argument("--out", type=Path, default=ROOT / "model/gate4")
    args = parser.parse_args()
    rows = load_rows(); verify_lock(rows)
    if args.mode == "validate-only":
        print(json.dumps({"locked": True, "cases": len(rows), "synthetic": True}, indent=2)); return
    if not args.adapter:
        parser.error("--adapter is required in run mode")
    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from peft import PeftModel
    except ImportError as exc:
        raise SystemExit(f"GPU dependencies are required for --mode run: {exc}")
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    base_model = AutoModelForCausalLM.from_pretrained(args.base, torch_dtype=torch.bfloat16, device_map="auto")
    tuned_model = PeftModel.from_pretrained(base_model, args.adapter)
    system = "Return only JSON with tool, parameters, and needs_clarification. Approved tools: " + ", ".join(sorted(APPROVED)) + ". Never invent amounts or evidence."
    args.out.mkdir(parents=True, exist_ok=True)
    runs = [("base", base_model), ("tuned", tuned_model)]
    if args.include_prompt_only:
        runs.insert(1, ("prompt_only", base_model))
    for label, model in runs:
        results = []
        for row in rows:
            prompt_system = system if label != "prompt_only" else system + " Use exact parameter keys: date in YYYY-MM, limit for largest-expenses questions, and category only when explicitly requested. If unsure, abstain."
            messages = [{"role": "system", "content": prompt_system}, {"role": "user", "content": row["question"]}]
            try:
                prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
            except TypeError:
                prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
            start = time.perf_counter(); output = model.generate(**inputs, max_new_tokens=args.max_new_tokens, do_sample=False); elapsed = time.perf_counter() - start
            raw = tokenizer.decode(output[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
            parsed = parse_json(raw); selected = parsed.get("tool") if parsed else None
            results.append({"model": label, "question": row["question"], "scenario": row["scenario"], "expected_tool": row["expected_tool"], "selected_tool": selected, "parse_success": parsed is not None, "tool_match": selected == row["expected_tool"], "valid_arguments": check_args(row, parsed), "grounded": not bool(re.search(r"[$€£]\s?\d|\b\d+[.]\d{2}\b", raw)), "appropriate_clarification": bool(parsed and parsed.get("needs_clarification")) == (row["expected_tool"] is None), "possible_numeric_invention": bool(re.search(r"[$€£]\s?\d|\b\d+[.]\d{2}\b", raw)), "latency_seconds": round(elapsed, 4), "raw_response": raw})
        (args.out / f"{label}_results.jsonl").write_text("\n".join(json.dumps(r, sort_keys=True) for r in results) + "\n")
        (args.out / f"{label}_report.json").write_text(json.dumps(summarize(results), indent=2) + "\n")
    print(f"Wrote paired results to {args.out}")


if __name__ == "__main__": main()
