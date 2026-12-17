"""Ticket 22 - CMP-1128-D2-01: "Scripts and raw outputs reproducible." """

import copy
import csv
import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("run_robustness", ROOT / "scripts" / "robustness" / "run_robustness.py")
robustness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(robustness)
SAVED = robustness.read(ROOT / "docs" / "data" / "robustness_results.json")


def without_run_details(report):
    report = copy.deepcopy(report)
    report["meta"] = {"data_sha256": report["meta"]["data_sha256"]}
    return report


def shown(interval):
    return [robustness.percent(value) for value in interval]


@pytest.fixture(scope="module")
def fresh():
    return robustness.run()


# --- reproducible ----------------------------------------------------------------------------

def test_same_seed_gives_identical_output_and_matches_the_saved_files(fresh):
    report, raw = fresh
    again, raw_again = robustness.run()
    assert without_run_details(report) == without_run_details(again) == without_run_details(SAVED)
    assert raw == raw_again
    saved_raw = (ROOT / robustness.RAW_REL).read_text(encoding="utf-8")
    assert robustness.raw_csv(raw) == saved_raw


def test_saved_bootstrap_intervals_can_be_recomputed_from_the_raw_csv():
    counts = {}
    with (ROOT / robustness.RAW_REL).open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            counts.setdefault(row["group"], {})[int(row["passed_in_resample"])] = int(row["resamples"])
    finance = SAVED["finance"]
    groups = {"overall": finance["overall"], **finance["by_category"]}
    assert counts.keys() == groups.keys()
    for name, group in groups.items():
        assert sum(counts[name].values()) == SAVED["method"]["resamples"] == 10_000
        assert robustness.pair(robustness.percentile_interval(counts[name], group["total"])) == group["bootstrap"]


def test_all_three_files_are_written(tmp_path):
    robustness.main(["--out", str(tmp_path)])
    written = json.loads((tmp_path / "docs/data/robustness_results.json").read_text(encoding="utf-8"))
    assert without_run_details(written) == without_run_details(SAVED)
    assert (tmp_path / robustness.RAW_REL).is_file()
    assert "seed 42" in (tmp_path / "docs/robustness.md").read_text(encoding="utf-8")


# --- intervals -------------------------------------------------------------------------------

@pytest.mark.parametrize("passed, n, expected", [
    (97, 100, ["91.5", "99.0"]),        # the Gate 6 guide's worked example
    (100, 100, ["96.3", "100.0"]),
    (0, 100, ["0.0", "3.7"]),
    (5, 5, ["56.6", "100.0"]),
])
def test_wilson(passed, n, expected):
    assert shown(robustness.wilson_interval(passed, n)) == expected


def test_bootstrap_matches_the_guides_example_and_depends_on_the_seed():
    outcomes = [1] * 97 + [0] * 3
    counts = robustness.bootstrap_counts(outcomes)
    assert shown(robustness.percentile_interval(counts, 100)) == ["93.0", "100.0"]
    assert robustness.bootstrap_counts(outcomes) == counts
    assert robustness.bootstrap_counts(outcomes, seed=43) != counts


def test_percentiles_drop_the_same_number_from_each_end():
    ordered = {value: 1 for value in range(1000)}       # 2.5% of 1,000 resamples is 25
    assert robustness.percentile_interval(ordered, 1) == (25, 974)


@pytest.mark.parametrize("outcome, expected", [(1, ["100.0", "100.0"]), (0, ["0.0", "0.0"])])
def test_bootstrap_has_no_width_when_every_case_agrees(outcome, expected):
    counts = robustness.bootstrap_counts([outcome] * 10)
    assert shown(robustness.percentile_interval(counts, 10)) == expected


def break_summary(b): b["summary"]["passed"] -= 1
def break_category(b): b["by_category"]["refunds"]["total"] += 1
def break_type(b): b["cases"][0]["pass"] = 1
def break_length(b): b["cases"].pop()


@pytest.mark.parametrize("damage", [break_summary, break_category, break_type, break_length])
def test_a_benchmark_file_that_disagrees_with_itself_is_rejected(damage):
    benchmark = robustness.read(robustness.BENCHMARK)
    robustness.check_benchmark(benchmark)
    damage(benchmark)
    with pytest.raises(ValueError):
        robustness.check_benchmark(benchmark)


# --- confusion matrices ----------------------------------------------------------------------

def test_no_answer_is_wrongly_shown_as_source_backed(fresh):
    states = fresh[0]["grounding"]
    backed = "source_backed"
    assert states["wrongly_shown_as_backed"] == 0
    assert all(states["matrix"][row][backed] == 0 for row in states["labels"] if row != backed)


def test_router_never_uses_a_wrong_tool(fresh):
    assert fresh[0]["routing"]["wrong_tool_used"] == 0


def test_every_expected_outcome_has_enough_cases(fresh):
    for part in ("routing", "grounding"):
        for label, row in fresh[0][part]["matrix"].items():
            assert sum(row.values()) >= 5, f"{part}: {label}"


def test_matrices_add_up(fresh):
    for part in (fresh[0]["routing"], fresh[0]["grounding"]):
        assert sum(sum(row.values()) for row in part["matrix"].values()) == part["total"]
        assert sum(part["matrix"][label][label] for label in part["labels"]) == part["passed"]


def test_unsafe_and_safe_errors_are_counted_apart():
    backed, missing = "source_backed", "missing_coverage"
    result = robustness.grounding_report([(backed, backed), (missing, backed), (backed, missing), (backed, missing)])
    assert (result["passed"], result["wrongly_shown_as_backed"], result["held_back"]) == (1, 1, 2)

    def row(expected, actual, details=True):
        return {"id": "Q", "question": "q", "expected_tool": expected, "actual_tool": actual, "details_match": details}
    result = robustness.routing_report([
        row("get_income", "get_income"), row("get_income", "get_income", details=False),
        row("get_income", "get_expenses", False), row("unsupported", "get_income", False),
        row("get_income", "unsupported", False)])
    assert (result["passed"], result["wrong_tool_used"], result["wrong_details"], result["turned_away"]) == (2, 2, 1, 1)
    assert len(result["errors"]) == 4


def test_an_unknown_label_is_an_error_not_a_dropped_case():
    with pytest.raises(ValueError):
        robustness.matrix([("get_income", "typo")], robustness.TOOLS)


def test_labelled_cases_are_unique_and_use_known_labels():
    cases = robustness.read(robustness.CASES)
    for key, text in (("questions", "question"), ("answers", "id")):
        assert max(Counter(case["id"] for case in cases[key]).values()) == 1
        assert max(Counter(case[text] for case in cases[key]).values()) == 1
    assert {case["expected"]["tool"] for case in cases["questions"]} == set(robustness.TOOLS)
