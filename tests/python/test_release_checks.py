"""Ticket 21 - CMP-1126-D2-05: the page's grounding and bug counts are measured, not typed in."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "run_release_checks", ROOT / "scripts" / "release_checks" / "run_release_checks.py")
checks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checks)
DATA = ROOT / "docs" / "data"


def bug(**changes):
    return {"id": "X-1", "severity": "P1", "status": "open", "owner": "Dev 2", "title": "t", **changes}


def test_saved_results_match_a_fresh_run():
    saved, fresh = checks.read(DATA / "release_checks.json"), checks.run()
    assert (saved["grounding"], saved["bugs"]) == (fresh["grounding"], fresh["bugs"])
    assert saved["meta"]["data_sha256"] == fresh["meta"]["data_sha256"]


def test_release_suite_shows_no_unsupported_claims_and_blocks_some():
    result = checks.check_grounding(checks.read(checks.CASES)["cases"], checks.read(checks.OUTPUTS)["outputs"])
    assert result["answers_checked"] > 0
    assert result["unsupported_claims_shown"] == 0
    assert result["unsupported_claims_blocked"] > 0


def test_an_unsupported_claim_that_is_shown_gets_counted():
    """If grounding let an answer through unchanged, the count must not stay 0."""
    def let_through(answer, outputs, coverage):
        return SimpleNamespace(text=answer, facts=(), blocked_count=0)

    cases = [{"answer": "You spent $99.99.", "outputs": []}]
    assert checks.check_grounding(cases, {}, ground=let_through)["unsupported_claims_shown"] == 1


def test_only_open_p0_and_p1_bugs_are_counted():
    result = checks.check_bugs([bug(), bug(id="X-2", severity="P0"), bug(id="X-3", severity="P2"),
                                bug(id="X-4", status="fixed")])
    assert (result["listed"], result["open_p0_p1"]) == (4, 2)
    assert [b["id"] for b in result["open"]] == ["X-1", "X-2"]


@pytest.mark.parametrize("bugs", [[bug(status="Open")], [bug(severity="p1")], [bug(), bug()]])
def test_bad_bug_list_is_rejected(bugs):
    with pytest.raises(ValueError):
        checks.check_bugs(bugs)


def test_bug_list_has_every_fixed_bug_in_the_ticket_19_table():
    table = (ROOT / "docs" / "bugfixes-d2-04.md").read_text(encoding="utf-8")
    in_table = {line.split("|")[1].strip() for line in table.splitlines() if line.startswith("| D2-19-")}
    fixed = {b["id"] for b in checks.read(checks.BUGS)["bugs"] if b["status"] == "fixed"}
    assert in_table and in_table <= fixed
