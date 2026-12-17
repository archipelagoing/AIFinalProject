"""Contract tests for the Gate 6 pilot artifact and judgment survey."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_pilot_artifact_records_scripted_outcomes_and_non_participant_judgments():
    artifact = ROOT / "docs/demo/cmp-1128-d4-02-pilot.json"
    report = json.loads(artifact.read_text())
    assert report["ticket"] == "CMP-1128-D4-02"
    assert report["fictional_only"] is True
    assert report["participant_data_collected"] is False
    assert report["failure_evidence"] == []
    assert report["task_outcomes"] == {"passed": 3, "failed": 0}
    assert len(report["judgment_survey"]["responses"]) == 5
    assert all(1 <= item["score"] <= 5 for item in report["judgment_survey"]["responses"])


def test_pilot_does_not_change_fixtures_or_evaluation_boundaries():
    report = json.loads((ROOT / "docs/demo/cmp-1128-d4-02-pilot.json").read_text())
    assert report["constraints"] == {
        "fixtures_changed": False,
        "thresholds_changed": False,
        "evaluation_splits_changed": False,
        "real_financial_data_used": False,
        "external_model_or_telemetry_used": False,
    }
