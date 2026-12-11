import json
from pathlib import Path

from evaluation.paired import load_cases, paired_report


ROOT = Path(__file__).parents[2]


def test_paired_interim_evaluation_uses_identical_synthetic_cases():
    report = paired_report(
        ROOT / "evaluation/heldout_cases.json",
        ROOT / "evaluation/fixtures/base_outputs.json",
        ROOT / "evaluation/fixtures/tuned_outputs.json",
    )

    assert report["protocol"]["same_cases"] is True
    assert report["protocol"]["case_count"] == 6
    assert report["metrics"]["base"]["exact_request"] == 4
    assert report["metrics"]["tuned"]["exact_request"] == 6
    assert len(report["paired_failure_examples"]) == 2
    assert report["data_policy"]["synthetic_only"] is True
    assert report["data_policy"]["transaction_rows_sent_to_model"] is False


def test_heldout_fixture_is_json_and_has_unique_case_ids():
    cases = load_cases(ROOT / "evaluation/heldout_cases.json")
    assert len({case.case_id for case in cases}) == len(cases)
    assert all(case.expected.month.startswith("2026-") for case in cases)


def test_report_rejects_a_missing_paired_output(tmp_path):
    base = json.loads((ROOT / "evaluation/fixtures/base_outputs.json").read_text())
    tuned = json.loads((ROOT / "evaluation/fixtures/tuned_outputs.json").read_text())
    del tuned["holdout-006"]
    base_path, tuned_path = tmp_path / "base.json", tmp_path / "tuned.json"
    base_path.write_text(json.dumps(base))
    tuned_path.write_text(json.dumps(tuned))

    import pytest
    with pytest.raises(ValueError, match="exactly the held-out case IDs"):
        paired_report(ROOT / "evaluation/heldout_cases.json", base_path, tuned_path)

