# tests/python/test_xray.py
#
# Ticket CMP-1114-D2-02 (Gate 2): the Financial X-Ray's DATA, without Streamlit.
# Acceptance covered here: "Every displayed total opens verifiable breakdown."
#   - golden breakdowns on the seeded T1-T7 database (no mocks);
#   - every amount on the overview card opens an X-Ray whose included rows sum to it;
#   - reconciliation mismatch, missing evidence and stale data are handled, never shown;
#   - exclusions and coverage are always present; corrected rows are marked.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_xray.py (NEW file)
#   Tests:     compass/xray.py
#   Uses:      tests/python/fixtures/golden_xray.json (expected values, worked by hand)
#              compass/seed_synthetic.py + synthetic_oct.json (the T1-T7 database, ticket 2)
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_xray.py

import json
from pathlib import Path

import pytest

from compass import overview, tools, xray
from compass.db import connect, correct_classification
from compass.seed_synthetic import load_fixture, seed
from compass.tool_contracts import ERROR_EVIDENCE_NOT_FOUND

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden_xray.json"
CASES = json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]


@pytest.fixture
def con(tmp_path):
    """A brand-new database seeded with T1-T7. Closed after the test."""
    c = connect(tmp_path / "xray_test.db")
    seed(c, load_fixture())
    yield c
    c.close()


def targets(con, month: str) -> dict:
    return {t["key"]: t for t in xray.overview_targets(overview.build_overview(con, month))}


# ---------------------------------------------------------------------------
# 1. Golden breakdowns
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_xray_matches_golden(con, case):
    for fix in case["corrections"]:
        correct_classification(con, fix["transaction_id"], fix["type"], fix["category"])
    data = xray.build_xray(con, targets(con, case["month"])[case["target"]])
    exp = case["expected"]

    assert data["state"] == "ready"
    assert data["headline_cents"] == exp["headline_cents"]
    assert data["reconciliation"]["matches"] is True
    assert data["reconciliation"]["sum_included_cents"] == exp["headline_cents"]
    assert data["reconciliation"]["text"] == exp["reconciliation_text"]
    assert [[r["id"], r["display_cents"], r["corrected"]] for r in data["included"]] == exp["included"]
    assert data["included_count"] == len(exp["included"])
    assert [[r["id"], r["reason"], r["reason_text"]] for r in data["excluded"]] == exp["excluded"]
    assert data["excluded_text"] == exp["excluded_text"]
    assert data["coverage"]["status"] == exp["coverage_status"]
    assert data["coverage"]["text"] == exp["coverage_text"]


def test_raw_signed_cents_stay_in_json(con):
    data = xray.build_xray(con, targets(con, "2026-10")["spending"])
    assert {r["id"]: r["amount_cents"] for r in data["included"]} == \
        {"T1": -575, "T2": -625, "T3": -4000, "T4": 1500}
    assert [r["amount_cents"] for r in data["excluded"]] == [-20000, 200000]


def test_changed_by_you_text(con):
    correct_classification(con, "T3", "expense", "Gifts")
    data = xray.build_xray(con, targets(con, "2026-10")["spending"])
    texts = {r["id"]: r["category_text"] for r in data["included"]}
    assert texts["T3"] == "Gifts (changed by you)"
    assert texts["T1"] == "Coffee"


# ---------------------------------------------------------------------------
# 2. Every amount on the card opens a breakdown that sums to it
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("month", ["2026-10", "2026-11"])
def test_every_overview_amount_opens_and_reconciles(con, month):
    found = xray.overview_targets(overview.build_overview(con, month))
    assert found, "the card shows amounts, so it must have X-Ray targets"
    for target in found:
        data = xray.build_xray(con, target)
        assert data["state"] == "ready", (target["key"], data["error"])
        assert data["reconciliation"]["sum_included_cents"] == target["headline_cents"]
        assert data["coverage"] is not None
        assert isinstance(data["excluded"], list)


def test_targets_cover_every_card_amount(con):
    data = overview.build_overview(con, "2026-10")
    keys = [t["key"] for t in xray.overview_targets(data)]
    assert keys == ["spending", "net_cash_flow", "merchant:Amazon", "merchant:Starbucks",
                    "category:Shopping", "category:Coffee"]


def test_empty_card_has_no_targets():
    assert xray.overview_targets({"state": "empty"}) == []


# ---------------------------------------------------------------------------
# 3. Reconciliation blocks any mismatch
# ---------------------------------------------------------------------------

def test_wrong_headline_blocks_panel(con):
    target = dict(targets(con, "2026-10")["spending"], headline_cents=3800)
    data = xray.build_xray(con, target)
    assert data["state"] == "error"
    assert data["error"]["error"] == xray.ERROR_RECONCILIATION
    assert data["included"] == [] and data["reconciliation"] is None


def test_tampered_evidence_blocks_panel(con):
    target = targets(con, "2026-10")["category:Coffee"]
    con.execute("UPDATE evidence SET transaction_id = 'T3' WHERE owner_id = ? AND transaction_id = 'T2'",
                (target["result_id"],))
    con.commit()
    data = xray.build_xray(con, target)
    assert data["state"] in ("error", "stale")
    assert data["included"] == []


def test_receipt_outside_period_blocks_panel(con):
    target = targets(con, "2026-10")["spending"]
    # Same rows, but claimed for a different (November) period -> not this total's receipts.
    moved = dict(target, period={"start": "2026-11-01", "end": "2026-12-01"})
    data = xray.build_xray(con, moved)
    assert data["state"] in ("error", "stale")
    assert data["included"] == []


def test_missing_evidence_is_error_state(con):
    target = dict(targets(con, "2026-10")["spending"], result_id="res_000000000000")
    data = xray.build_xray(con, target)
    assert data["state"] == "error"
    assert data["error"]["error"] == ERROR_EVIDENCE_NOT_FOUND


def test_no_result_id_is_no_data(con):
    target = dict(targets(con, "2026-10")["spending"], result_id=None)
    assert xray.build_xray(con, target)["state"] == "no_data"


# ---------------------------------------------------------------------------
# 4. Stale data
# ---------------------------------------------------------------------------

def test_reclassified_row_makes_old_result_stale(con):
    old = targets(con, "2026-10")["spending"]
    correct_classification(con, "T1", "transfer", "Transfer")
    data = xray.build_xray(con, old)
    assert data["state"] == "stale" and data["stale"] is True
    assert data["changed_rows"][0]["id"] == "T1"
    assert data["included"] == []


def test_category_change_makes_old_category_result_stale(con):
    old = targets(con, "2026-10")["category:Shopping"]
    correct_classification(con, "T3", "expense", "Gifts")
    data = xray.build_xray(con, old)
    assert data["state"] == "stale"
    assert data["changed_rows"] == [{"id": "T3", "why": "no longer belongs to this total"}]


def test_recompute_after_stale_is_ready(con):
    correct_classification(con, "T1", "transfer", "Transfer")
    fresh = targets(con, "2026-10")["spending"]
    data = xray.build_xray(con, fresh)
    assert data["state"] == "ready"
    assert data["headline_cents"] == 3125
    assert [r["id"] for r in data["excluded"]] == ["T1", "T5", "T6"]


# ---------------------------------------------------------------------------
# 5. Pagination keeps counts and sums over the full set
# ---------------------------------------------------------------------------

def test_pagination(con):
    target = targets(con, "2026-10")["spending"]
    first = xray.build_xray(con, target, page=1, page_size=3)
    second = xray.build_xray(con, target, page=2, page_size=3)
    assert [r["id"] for r in first["included"]] == ["T1", "T2", "T3"]
    assert [r["id"] for r in second["included"]] == ["T4"]
    for page in (first, second):
        assert page["included_count"] == 4
        assert page["page"]["pages"] == 2
        assert page["reconciliation"]["sum_included_cents"] == 3700


def test_page_past_end_clamps(con):
    data = xray.build_xray(con, targets(con, "2026-10")["spending"], page=9, page_size=50)
    assert data["page"] == {"page": 1, "page_size": 50, "pages": 1}


def test_bad_inputs_raise(con):
    target = targets(con, "2026-10")["spending"]
    with pytest.raises(ValueError):
        xray.build_xray(con, dict(target, measure="average"))
    with pytest.raises(ValueError):
        xray.build_xray(con, target, page_size=0)


# ---------------------------------------------------------------------------
# 6. Ticket 6 comparison points
# ---------------------------------------------------------------------------

def test_compare_targets_open_or_say_no_data(con):
    result = tools.compare_periods(con, "2026-10-01", "2026-11-01", "2026-11-01", "2026-12-01",
                                   scope="category", name="Coffee")
    a, b = (xray.build_xray(con, t) for t in xray.compare_targets(result))
    assert (a["state"], a["headline_cents"]) == ("ready", 1200)
    assert (b["state"], b["headline_cents"]) == ("ready", 600)
    assert b["coverage"]["status"] == "partial"

    missing = tools.compare_periods(con, "2026-09-01", "2026-10-01", "2026-10-01", "2026-11-01")
    a, b = (xray.build_xray(con, t) for t in xray.compare_targets(missing))
    assert a["state"] == "no_data"
    assert b["state"] == "ready" and b["headline_cents"] == 3700


# ---------------------------------------------------------------------------
# 7. Display helpers
# ---------------------------------------------------------------------------

def test_tables(con):
    data = xray.build_xray(con, targets(con, "2026-10")["spending"])
    inc = xray.included_table(data)
    assert [r["Amount"] for r in inc] == ["$5.75", "$6.25", "$40.00", "-$15.00"]
    assert inc[3]["Note"] == "refund"
    exc = xray.excluded_table(data)
    assert [r["Why not counted"] for r in exc] == ["transfer between your accounts", "income, not spending"]


def test_excluded_summary():
    assert xray.excluded_summary([]) == "None"
    assert xray.excluded_summary([{"reason": "unknown"}]) == "1 excluded (1 unknown)"
