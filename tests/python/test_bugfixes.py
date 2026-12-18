# tests/python/test_bugfixes.py
#
# Ticket CMP-1126-D2-04 (Gate 5): one regression test per scenario/award/import bug.
# The full bug table is in docs/bugfixes-d2-04.md. Data is fictional.

import json
import sys
from pathlib import Path

import pytest

from compass import awards, scenarios, xray
from compass.analytics import LedgerRow, ledger
from compass.classification import classify
from compass.db import connect
from compass.seed_synthetic import load_fixture, seed

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
LABELS = json.loads((FIXTURES / "golden_import_labels.json").read_text(encoding="utf-8"))["cases"]


@pytest.fixture
def con(tmp_path):
    """T1-T7: October 2026 is a full month with Starbucks x2, Amazon, and an Amazon refund."""
    c = connect(tmp_path / "bugfixes.db")
    seed(c, load_fixture())
    yield c
    c.close()


@pytest.fixture
def october(con):
    return ledger(con, "2026-10-01", "2026-11-01")


def row(id_, cents, kind="expense", merchant="Cafe", category="Coffee", day="2026-10-05"):
    return LedgerRow(id_, day, kind, category, merchant, cents)


# ---------- D2-19-01..04: import labels that made totals wrong (P0/P1) ----------

@pytest.mark.parametrize("case", LABELS, ids=lambda c: f"{c['bug']}-{c['description']}-{c['amount_cents']}")
def test_import_label(case):
    result = classify(case["description"], case["amount_cents"])
    assert (result.kind.value, result.category) == (case["type"], case["category"])


def test_benchmark_has_no_failures():
    """D2-19-01..04 together: every finance benchmark case passes."""
    sys.path.insert(0, str(ROOT / "scripts" / "benchmark"))
    try:
        import run_benchmark
    finally:
        sys.path.pop(0)
    report = run_benchmark.run(ROOT)
    assert [r["id"] for r in report["cases"] if not r["pass"]] == []
    assert report["summary"]["total"] == 100


# ---------- D2-19-05: privacy audit crashed on Windows (P1) ----------

def test_privacy_audit_reads_files_as_utf8(monkeypatch):
    """Simulates a Windows default encoding, so this also fails on Mac/Linux if the bug returns."""
    from scripts import audit_privacy
    real = Path.read_text

    def windows_default(self, encoding=None, *args, **kwargs):
        return real(self, encoding or "cp1252", *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", windows_default)
    assert audit_privacy.audit()["ok"]


# ---------- Known edges from the guide: already correct, locked here ----------

def test_edge_1_big_ticket_is_the_largest_expense(october):
    award = awards.big_ticket(october)
    assert (award.winner, award.value, award.evidence_ids) == ("Amazon", 4000, ("T3",))


def test_edge_2_what_if_zero_change(october):
    result = scenarios.what_if(october, entity_field="merchant", entity="Starbucks", k=0, weeks=4)
    assert (scenarios.what_if_label(result), scenarios.what_if_amount_text(result)) == ("You'd save", "$0.00")


def test_edge_3_what_if_without_purchases_is_no_data(october):
    result = scenarios.what_if(october, entity_field="merchant", entity="Nobody", k=2, weeks=4)
    assert result["status"] == "no_data" and "change_cents" not in result


def test_edge_4_what_if_negative_k_is_extra_spending(october):
    result = scenarios.what_if(october, entity_field="merchant", entity="Starbucks", k=-1, weeks=2)
    assert result["change_cents"] == -1200
    assert (scenarios.what_if_label(result), scenarios.what_if_amount_text(result)) == ("You'd spend extra", "$12.00")


def test_edge_5_guess_with_zero_actual_has_no_percentage():
    assert scenarios.score_guess("$5", 0)["rel_error_text"] == "n/a"


def test_edge_6_net_refund_month_is_not_offered():
    target = scenarios.guess_target_from_rows([row("a", -1000), row("b", 2500, "refund")], "full")
    assert target["status"] == "not_offered"


def test_edge_7_no_most_loyal_when_every_merchant_has_one_visit():
    assert awards.most_loyal([row("a", -500, merchant="A"), row("b", -900, merchant="B")]) is None


def test_edge_8_award_ties_do_not_depend_on_row_order():
    rows = [row("a1", -500, merchant="A"), row("b1", -500, merchant="B"),
            row("a2", -500, merchant="A"), row("b2", -500, merchant="B")]
    assert awards.pick_awards(rows) == awards.pick_awards(rows[::-1])
    assert awards.most_loyal(rows).winner == "A"


# ---------- Edge 9: every result has a source that resolves and adds up ----------

def test_edge_9_every_award_has_resolvable_sources(con, october):
    by_id = {r.id: r for r in october}
    picked = awards.awards_for_month(con, "2026-10").picked
    every_rule = [award for fn in awards.AWARDS if (award := fn(october))]
    assert picked and len(every_rule) == 4
    for award in [*picked, *every_rule]:
        assert award.evidence_ids, award.name
        assert set(award.evidence_ids) <= by_id.keys(), award.name
        assert awards.value_from_evidence(award, october) == award.value, award.name


@pytest.mark.parametrize("field", ["merchant", "category"])
def test_edge_9_every_what_if_has_resolvable_sources(october, field):
    by_id = {r.id: r for r in october}
    options = scenarios.what_if_options(october, field)
    assert options
    for entity in options:
        result = scenarios.what_if(october, entity_field=field, entity=entity, k=2, weeks=4)
        rows = [by_id[i] for i in result["evidence_ids"]]
        assert rows and -sum(r.amount_cents for r in rows) == result["gross_cents"]
        assert xray.check_rows("count", rows, result["based_on"])["matches"]


def test_edge_9_every_guess_has_resolvable_sources(con, october):
    by_id = {r.id: r for r in october}
    for category in [None, *scenarios.guess_categories(october)]:
        result = scenarios.play_guess(scenarios.guess_target(con, "2026-10", category), "$10")
        rows = [by_id[i] for i in result["evidence_ids"]]
        assert rows and xray.check_rows("money", rows, result["actual_cents"])["matches"]
