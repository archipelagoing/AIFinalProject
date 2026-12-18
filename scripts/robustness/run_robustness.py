"""Ticket 22 - CMP-1128-D2-01: how sure are we of the benchmark score, and where do errors happen?

  python scripts/robustness/run_robustness.py     writes docs/data/robustness_results.json,
                                                  docs/robustness.md and raw/bootstrap_counts.csv
  --out DIR      write under DIR instead of this repo

intervals   95% bootstrap and Wilson intervals for the saved benchmark results (ticket 18)
routing     confusion matrix: the tool a question needs vs the tool the router picks
grounding   confusion matrix: the state an answer should get vs the state shown (ticket 17)

Everything is deterministic and runs offline; no language model is involved. The same inputs and
seed give the same output. Exits 1 if an answer is wrongly shown as source-backed or the router
uses a wrong tool. Expected labels are set by hand in cases.json and conversation_cases.json.
"""

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import logging
import math
import platform
import random
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from compass import db, grounding, questions  # noqa: E402

SEED, RESAMPLES, CONFIDENCE, Z = 42, 10_000, 95, 1.959963984540054
SMALL_SAMPLE = 30
BENCHMARK = ROOT / "docs" / "data" / "benchmark_results.json"
CASES = HERE / "cases.json"
FIXTURES = ROOT / "tests" / "python" / "fixtures"
CONVERSATIONS = FIXTURES / "conversation_cases.json"
OUTPUTS = FIXTURES / "conversation_outputs.json"
RAW_REL = Path("scripts/robustness/raw/bootstrap_counts.csv")

TOOLS = (*questions.SUPPORTED_INTENTS, "unsupported", "missing_month")
EXPECTED_STATE = {"unsupported": grounding.UNSUPPORTED_QUESTION, "missing_month": grounding.MISSING_COVERAGE}
DISPLAY_STATE = {"answer": grounding.SOURCE_BACKED, "fallback": grounding.INSUFFICIENT_EVIDENCE,
                 "no_evidence": grounding.INSUFFICIENT_EVIDENCE}
FULL_COVERAGE = {"status": "full", "label": "October 2026", "note": None}

LIMITATIONS = [
    "The benchmark is not a fresh test: import rules were corrected after its first run, using the same cases.",
    "The intervals describe a different set of similar questions, not errors in bank data or other kinds of questions.",
    "When every case passes, the bootstrap can only return 100%. The Wilson interval is the one to use.",
    "The router questions were written by one developer, so their score is not an estimate for real users.",
]


def load_benchmark_runner():
    """Ticket 18's runner: its database loader, Git state and line-ending-safe hashing are reused."""
    spec = importlib.util.spec_from_file_location("benchmark_runner", ROOT / "scripts/benchmark/run_benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


# --- intervals -------------------------------------------------------------------------------

def bootstrap_counts(outcomes, resamples=RESAMPLES, seed=SEED):
    """{passed in resample: how many resamples}. Only random() is promised to stay the same across
    Python versions, so choice() is not used."""
    rng, n = random.Random(seed), len(outcomes)
    return dict(sorted(Counter(
        sum(outcomes[int(rng.random() * n)] for _ in range(n)) for _ in range(resamples)).items()))


def percentile_interval(counts, n):
    """The 2.5th and 97.5th percentiles (nearest rank), as shares of n."""
    resamples = sum(counts.values())
    tail = resamples * (100 - CONFIDENCE) // 200

    def at(index):
        for passed in sorted(counts):
            index -= counts[passed]
            if index < 0:
                return passed / n
        raise ValueError("no resamples")
    return at(tail), at(resamples - tail - 1)


def wilson_interval(passed, n, z=Z):
    p = passed / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def percent(value):
    return f"{100 * value:.1f}"


def pair(interval):
    return {"low": percent(interval[0]), "high": percent(interval[1])}


def measure(outcomes):
    """One group's score with both intervals, plus its raw resample counts."""
    n, passed = len(outcomes), sum(outcomes)
    counts = bootstrap_counts(outcomes)
    return {"passed": passed, "total": n, "accuracy": percent(passed / n),
            "wilson": pair(wilson_interval(passed, n)), "bootstrap": pair(percentile_interval(counts, n)),
            "small_sample": n < SMALL_SAMPLE}, counts


def check_benchmark(benchmark):
    """The per-case list must agree with the file's own totals."""
    cases, summary = benchmark["cases"], benchmark["summary"]
    if any(type(case["pass"]) is not bool for case in cases):
        raise ValueError("benchmark: every case needs pass true or false")
    if not cases or (summary["total"], summary["passed"]) != (len(cases), sum(c["pass"] for c in cases)):
        raise ValueError("benchmark: cases and summary disagree")
    found = {}
    for case in cases:
        row = found.setdefault(case["category"], {"passed": 0, "total": 0})
        row["passed"] += case["pass"]
        row["total"] += 1
    if found != benchmark["by_category"]:
        raise ValueError("benchmark: cases and categories disagree")
    return cases


def intervals(benchmark):
    groups = {"overall": []}
    for case in check_benchmark(benchmark):
        groups["overall"].append(int(case["pass"]))
        groups.setdefault(case["category"], []).append(int(case["pass"]))
    measured = {name: measure(outcomes) for name, outcomes in groups.items()}
    results = {name: result for name, (result, _) in measured.items()}
    raw = {name: counts for name, (_, counts) in measured.items()}
    return results.pop("overall"), results, raw


# --- confusion matrices ----------------------------------------------------------------------

def matrix(pairs, labels):
    """Rows are expected, columns are what happened. Unknown labels are an error, never dropped."""
    for expected, actual in pairs:
        if expected not in labels or actual not in labels:
            raise ValueError(f"unknown label: {expected} / {actual}")
    counts = Counter(pairs)
    return {e: {a: counts[e, a] for a in labels} for e in labels}


def ask(question, transactions):
    """One question through the same steps as Ask Compass: (tool, request or None, state shown)."""
    try:
        # A month is named in every answerable question, so the app's selected month must not matter.
        request = questions.parse_question(question, transactions, "1900-01")
        answer = questions.execute(transactions, request)
    except questions.MissingMonthError as error:
        return "missing_month", {"month": error.month}, grounding.ground_error(error).state
    except questions.QuestionError as error:
        return "unsupported", None, grounding.ground_error(error).state
    state = grounding.ground_answer(questions.answer_sentence(answer), answer).state
    got = {"month": request.month, "category": request.category, "limit": request.limit}
    return request.tool, got, state


def run_questions(cases, transactions):
    rows = []
    for case in cases:
        expected = case["expected"]
        tool, got, state = ask(case["question"], transactions)
        details = {k: v for k, v in expected.items() if k != "tool"}
        right_details = tool == expected["tool"] and all(got[k] == v for k, v in details.items())
        rows.append({"id": case["id"], "question": case["question"], "expected_tool": expected["tool"],
                     "actual_tool": tool, "details_match": right_details,
                     "expected_state": EXPECTED_STATE.get(expected["tool"], grounding.SOURCE_BACKED),
                     "actual_state": state})
    return rows


def routing_report(rows):
    tools = questions.SUPPORTED_INTENTS
    wrong = [r for r in rows if r["actual_tool"] != r["expected_tool"]]
    result, _ = measure([int(r["actual_tool"] == r["expected_tool"]) for r in rows])
    return {
        **{k: result[k] for k in ("passed", "total", "accuracy", "wilson")},
        "labels": list(TOOLS),
        "matrix": matrix([(r["expected_tool"], r["actual_tool"]) for r in rows], TOOLS),
        # The unsafe direction: some other calculation is run and shown as the answer.
        "wrong_tool_used": sum(r["actual_tool"] in tools for r in wrong),
        "wrong_details": sum(r["actual_tool"] == r["expected_tool"] and not r["details_match"] for r in rows),
        # The safe direction: a question Compass could answer was turned away.
        "turned_away": sum(r["expected_tool"] in tools and r["actual_tool"] not in tools for r in rows),
        "errors": [{k: r[k] for k in ("id", "question", "expected_tool", "actual_tool")} for r in rows
                   if r in wrong or not r["details_match"]],
    }


def run_answers(conversations, extra, recorded):
    """(expected state, state shown) for every recorded and hand-labelled answer."""
    def outputs(case):
        return [recorded[o] if isinstance(o, str) else o for o in case["outputs"]]

    pairs = [(DISPLAY_STATE[c["expected_display"]],
              grounding.ground(c["answer"], outputs(c), coverage=FULL_COVERAGE).state) for c in conversations]
    return pairs + [(c["expected"], grounding.ground(
        c["answer"], outputs(c), coverage=c.get("coverage", FULL_COVERAGE),
        question_supported=c.get("question_supported", True)).state) for c in extra]


def grounding_report(answer_pairs):
    backed = grounding.SOURCE_BACKED
    return {
        "passed": sum(e == a for e, a in answer_pairs), "total": len(answer_pairs),
        "labels": list(grounding.STATES), "matrix": matrix(answer_pairs, grounding.STATES),
        "wrongly_shown_as_backed": sum(e != backed and a == backed for e, a in answer_pairs),
        "held_back": sum(e == backed and a != backed for e, a in answer_pairs),
    }


# --- report ----------------------------------------------------------------------------------

def run():
    runner = load_benchmark_runner()
    benchmark, cases = read(BENCHMARK), read(CASES)
    overall, by_category, raw = intervals(benchmark)

    con = runner.load_db(ROOT / runner.BASE_REL, {})
    try:
        transactions = db.list_transactions(con)
    finally:
        con.close()
    logger, level = logging.getLogger("compass"), logging.getLogger("compass").level
    logger.setLevel(logging.CRITICAL)      # blocked answers are expected here, not news
    try:
        asked = run_questions(cases["questions"], transactions)
        answers = run_answers(read(CONVERSATIONS)["cases"], cases["answers"], read(OUTPUTS)["outputs"])
    finally:
        logger.setLevel(level)

    digest = hashlib.sha256()
    for path in (CASES, CONVERSATIONS, OUTPUTS):
        digest.update(path.name.encode() + b"\0" + runner.text_bytes(path) + b"\0")
    digest.update(runner.data_sha256([ROOT / runner.BASE_REL]).encode())
    # The outcomes, not the file: its date changes on every rerun.
    digest.update(json.dumps([[c["id"], c["category"], c["pass"]] for c in benchmark["cases"]]).encode())
    commit, dirty = runner.git_state(ROOT)
    report = {
        "ticket": "CMP-1128-D2-01 Benchmark robustness",
        "meta": {"git_commit": commit, "uncommitted_changes": dirty, "data_sha256": digest.hexdigest(),
                 "python": platform.python_version(), "os": platform.system(), "machine": platform.machine(),
                 "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "method": {"confidence": CONFIDENCE, "seed": SEED, "resamples": RESAMPLES,
                   "bootstrap": "percentile method, resampling cases with replacement",
                   "wilson": "Wilson score interval", "raw_counts": RAW_REL.as_posix()},
        "finance": {"overall": overall, "by_category": by_category},
        "routing": routing_report(asked),
        "grounding": grounding_report(answers + [(r["expected_state"], r["actual_state"]) for r in asked]),
        "limitations": LIMITATIONS,
    }
    return report, raw


# --- output ----------------------------------------------------------------------------------

def raw_csv(raw):
    """Enough to recompute every bootstrap interval without a rerun."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["group", "passed_in_resample", "resamples"])
    for group, counts in raw.items():
        writer.writerows([group, passed, times] for passed, times in counts.items())
    return out.getvalue()


def markdown(report):
    def score(name, row):
        return (f"| {name} | {row['passed']}/{row['total']} | {row['wilson']['low']}-{row['wilson']['high']}% "
                f"| {row['bootstrap']['low']}-{row['bootstrap']['high']}% | {'yes' if row['small_sample'] else ''} |")

    def table(part):
        labels = part["labels"]
        return ["| Expected \\ actual | " + " | ".join(labels) + " |", "|---|" + "---:|" * len(labels),
                *[f"| {e} | " + " | ".join(str(part["matrix"][e][a]) for a in labels) + " |" for e in labels]]

    meta, method, finance = report["meta"], report["method"], report["finance"]
    routing, states = report["routing"], report["grounding"]
    lines = [
        "# Benchmark robustness (CMP-1128-D2-01)", "",
        "<!-- Written by scripts/robustness/run_robustness.py. Edit the script, not this file. -->", "",
        "## Finance accuracy", "",
        f"{method['confidence']}% intervals. Wilson: {method['wilson']}. Bootstrap: {method['bootstrap']}, "
        f"{method['resamples']:,} resamples, seed {method['seed']}. Raw counts: `{method['raw_counts']}`.", "",
        "| Category | Passed | Wilson | Bootstrap | Small sample |", "|---|---:|---:|---:|---|",
        score("**overall**", finance["overall"]),
        *[score(name, row) for name, row in finance["by_category"].items()], "",
        "## Router: tool needed vs tool picked", "",
        f"{routing['passed']}/{routing['total']} correct, Wilson {routing['wilson']['low']}-{routing['wilson']['high']}%. "
        f"Wrong tool used: {routing['wrong_tool_used']}. Right tool, wrong month, category or count: "
        f"{routing['wrong_details']}. Answerable questions turned away: {routing['turned_away']}.", "",
        *table(routing), "", "| Case | Question | Expected | Picked |", "|---|---|---|---|",
        *[f"| {r['id']} | {r['question']} | {r['expected_tool']} | {r['actual_tool']} |" for r in routing["errors"]], "",
        "## Grounding: state expected vs state shown", "",
        f"{states['passed']}/{states['total']} correct. Wrongly shown as source-backed: "
        f"{states['wrongly_shown_as_backed']} (must be 0). Held back although answerable: {states['held_back']}.", "",
        *table(states), "", "## Limitations", "", *[f"- {note}" for note in report["limitations"]], "", "## Run", "",
        f"- Commit `{meta['git_commit']}`" + (" with uncommitted changes" if meta["uncommitted_changes"] else ""),
        f"- Data `{meta['data_sha256']}`",
        f"- Python {meta['python']}, {meta['os']} {meta['machine']}, {meta['generated_at']}", ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Intervals and confusion matrices for the finance benchmark.")
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    report, raw = run()
    files = {Path("docs/data/robustness_results.json"): json.dumps(report, indent=2, ensure_ascii=False) + "\n",
             Path("docs/robustness.md"): markdown(report), RAW_REL: raw_csv(raw)}
    for relative, content in files.items():
        path = args.out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")

    overall, routing, states = report["finance"]["overall"], report["routing"], report["grounding"]
    print(f"Finance    {overall['passed']}/{overall['total']}, Wilson {overall['wilson']['low']}-{overall['wilson']['high']}%")
    print(f"Router     {routing['passed']}/{routing['total']}, wrong tool used {routing['wrong_tool_used']}")
    print(f"Grounding  {states['passed']}/{states['total']}, wrongly shown as backed {states['wrongly_shown_as_backed']}")
    return 1 if states["wrongly_shown_as_backed"] or routing["wrong_tool_used"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
