"""Ticket 18 - CMP-1126-D2-01: the benchmark itself is sound and reproducible.

These tests do not require 100/100. A failing case is a finding for ticket 19, recorded in
docs/data/benchmark_results.json. They do require every failure to be explained.
"""

import ast
import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "scripts" / "benchmark"
MIX = {"monthly_totals": 15, "merchant_totals": 10, "category_totals": 10, "refunds": 10, "transfers": 10,
       "unknown_rows": 8, "rounding": 10, "boundaries": 7, "missing_partial": 10, "corrections": 5, "what_if_guess": 5}


def load(name):
    spec = importlib.util.spec_from_file_location(f"benchmark_{name}", BENCH / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner, builder = load("run_benchmark"), load("build_cases")
CASES = json.loads((BENCH / "cases.json").read_text(encoding="utf-8"))["cases"]


@pytest.fixture(scope="module")
def report():
    return runner.run(ROOT)


def test_100_cases_with_permanent_ids_and_the_agreed_mix():
    assert [c["id"] for c in CASES] == [f"B{n:03d}" for n in range(1, 101)]
    assert Counter(c["category"] for c in CASES) == MIX
    questions = {json.dumps([c.get(k) for k in ("tool", "data", "args", "coverage", "corrections", "expected")])
                 for c in CASES}
    assert len(questions) == 100


def test_answer_key_never_imports_the_code_it_checks():
    tree = ast.parse((BENCH / "build_cases.py").read_text(encoding="utf-8"))
    names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    names += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not [n for n in names if n.split(".")[0] == "compass"]


def test_cases_file_matches_its_builder():
    assert (BENCH / "cases.json").read_text(encoding="utf-8") == builder.render(builder.build(ROOT))


@pytest.mark.parametrize("case_id, expected", [
    # Worked out from the CSV rows separately, as a check on the answer key itself.
    ("B016", {"total_spending_cents": 6451, "expense_count": 5, "average_expense_cents": 1290}),
    ("B036", {"total_spending_cents": 7000, "gross_expense_cents": 8245, "refunds_cents": 1245}),
    ("B038", {"total_spending_cents": -2000, "gross_expense_cents": 1000, "refunds_cents": 3000}),
    ("B043", {"total_spending_cents": 2500, "gross_expense_cents": 4000, "refunds_cents": 1500}),
    ("B064", {"average_expense_cents": 1001}),
    ("B071", {"delta_cents": -1, "pct_change": "-0.1"}),
])
def test_answers_worked_out_separately(case_id, expected):
    assert next(c for c in CASES if c["id"] == case_id)["expected"] == expected


def test_every_failure_is_explained(report):
    assert [r for r in report["cases"] if r.get("cause") == "unexplained"] == []


def test_two_runs_match_except_the_time(report):
    def without_time(result):
        return {**result, "meta": {k: v for k, v in result["meta"].items() if k != "generated_at"}}
    assert without_time(runner.run(ROOT)) == without_time(report)


def test_saved_results_describe_these_cases_and_this_data(report):
    saved = json.loads((ROOT / "docs" / "data" / "benchmark_results.json").read_text(encoding="utf-8"))
    for key in ("data_sha256", "cases_sha256"):
        assert saved["meta"][key] == report["meta"][key]
    assert saved["cases"] == report["cases"], "results changed: rerun scripts/benchmark/run_benchmark.py"


@pytest.mark.parametrize("actual, expected", [
    (100.0, 100), (True, 1), ("100", 100), (None, 0), (6450, 6451), ([1], [1, 2]), ({"a": 1}, {"a": 2})])
def test_comparison_has_no_tolerance(actual, expected):
    assert not runner.same(actual, expected)


def test_line_endings_do_not_change_the_data_hash(tmp_path):
    for name, ending in (("unix", b"\n"), ("windows", b"\r\n")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "s.csv").write_bytes(b"date,amount" + ending + b"2026-10-01,-5.75" + ending)
    assert runner.data_sha256([tmp_path / "unix"]) == runner.data_sha256([tmp_path / "windows"])
