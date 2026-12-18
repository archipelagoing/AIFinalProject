"""Ticket 20 - CMP-1126-D2-03: the ablation is fair, reproducible and matches its write-up."""

import importlib.util
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from compass import insights
from compass.insights import Candidate, Card

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("run_ablation", ROOT / "scripts" / "ablation" / "run_ablation.py")
ablation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ablation)
DOCS = ROOT / "docs"


@pytest.fixture(scope="module")
def report():
    return ablation.run()


@pytest.fixture(scope="module")
def saved():
    return json.loads((DOCS / "data" / "ablation_results.json").read_text(encoding="utf-8"))


def card(kind, entity, *ids):
    return Card(1, Decimal(0), Candidate(kind, entity, 100, 200, ids), "")


def test_21_month_pairs():
    pairs = ablation.month_pairs()
    assert len(pairs) == 21
    assert pairs[0] == (date(2025, 1, 1), date(2025, 2, 1))
    assert pairs[-1] == (date(2026, 9, 1), date(2026, 10, 1))


def test_each_config_changes_exactly_one_rule():
    full = ablation.CONFIGS["A_full"]
    changed = {name: [rule for rule in full if config[rule] != full[rule]]
               for name, config in ablation.CONFIGS.items()}
    assert changed == {"A_full": [], "B_no_diversity": ["diversity"],
                       "C_no_evidence_min": ["min_evidence"], "D_size_only": ["weights"]}


def test_every_config_ranks_the_same_candidates(monkeypatch):
    seen, real = [], insights.rank
    monkeypatch.setattr(insights, "rank", lambda cands, **kw: seen.append((id(cands), tuple(cands))) or real(cands, **kw))
    ablation.run()
    assert len(seen) == 21 * 4
    for i in range(0, len(seen), 4):
        assert len(set(seen[i:i + 4])) == 1


def test_config_a_is_what_the_app_shows(report):
    bench = ablation.load_benchmark()
    con = bench.load_db(ROOT / bench.BASE_REL, {})
    for (_, month), entry in zip(ablation.month_pairs(), report["by_month"], strict=True):
        shown = [f"{c.candidate.kind}: {c.candidate.entity}" for c in insights.wrapped_insights(con, month).cards]
        assert entry["configs"]["A_full"]["cards"] == shown
    con.close()


def test_production_weights_are_unchanged():
    assert insights.WEIGHTS == (Decimal("0.5"), Decimal("0.3"), Decimal("0.2"))
    assert insights.rules_used()["weights"] == {"delta": "0.5", "pct": "0.3", "evidence": "0.2"}
    size_only = insights.rules_used(weights=(Decimal(1), Decimal(0), Decimal(0)))
    assert size_only["weights"] == {"delta": "1", "pct": "0", "evidence": "0"}


def test_weights_change_the_score():
    big = Candidate("category_change", "Big", 10000, 15000, ("a", "b", "c"))
    steep = Candidate("category_change", "Steep", 100, 400, ("d", "e", "f"))
    size_only = insights.score([big, steep], (Decimal(1), Decimal(0), Decimal(0)))
    assert [s for s, _ in size_only] == [Decimal("1.000"), Decimal("0.000")]
    assert [s for s, _ in insights.score([big, steep])] == [Decimal("0.500"), Decimal("0.300")]


def test_metrics_worked_out_by_hand():
    coffee = card("category_change", "Coffee", "1", "2", "3")
    starbucks = card("merchant_change", "Starbucks", "1", "2", "3")
    gym = card("category_change", "Gym", "9")
    assert ablation.measure([coffee, starbucks, gym], [coffee]) == {
        "duplicate_pairs": 1, "same_merchant_repeats": 1, "weak_cards": 1,
        "agreement_with_a": Decimal(1) / 3, "cards_shown": 3}
    assert ablation.measure([], [])["agreement_with_a"] == 1


def test_overlap_of_exactly_half_is_a_duplicate():
    total = card("total_change", "All", "1", "2", "3", "4")
    half, less = card("category_change", "Half", "1", "2"), card("category_change", "Less", "1")
    assert ablation.measure([total, half], [])["duplicate_pairs"] == 1
    assert ablation.measure([total, less], [])["duplicate_pairs"] == 0
    assert ablation.measure([total, half], [])["same_merchant_repeats"] == 0


def test_two_runs_match_except_the_time(report):
    def without_time(result):
        return {**result, "meta": {k: v for k, v in result["meta"].items() if k != "generated_at"}}
    assert without_time(ablation.run()) == without_time(report)


def test_saved_results_are_up_to_date(report, saved):
    assert saved["meta"]["data_sha256"] == report["meta"]["data_sha256"]
    for part in ("configs", "summary", "by_month", "limitations"):
        assert saved[part] == report[part], "results changed: rerun scripts/ablation/run_ablation.py"


def test_write_up_and_charts_come_from_the_saved_results(saved):
    assert (DOCS / "ablation.md").read_text(encoding="utf-8") == ablation.markdown(saved)
    for metric in ablation.METRICS:
        path = DOCS / "assets" / "ablation" / f"{metric}.svg"
        assert path.read_text(encoding="utf-8") == ablation.chart(metric, saved["summary"])


def test_the_conclusions_still_hold(saved):
    """If this fails, the numbers moved: rewrite the Result section in run_ablation.py."""
    s = saved["summary"]
    value = lambda config, metric: Decimal(s[config][metric]["average"])  # noqa: E731
    assert value("A_full", "duplicate_pairs") == value("A_full", "weak_cards") == 0
    assert value("B_no_diversity", "agreement_with_a") < value("C_no_evidence_min", "agreement_with_a")
    assert value("B_no_diversity", "duplicate_pairs") >= 1
    assert 0 < s["C_no_evidence_min"]["months_with_different_cards"] <= 7
    assert s["D_size_only"]["months_reordered_only"] > s["D_size_only"]["months_with_different_cards"]


def test_stated_data_limits_are_true():
    """One merchant per category, and never more different stories than card slots."""
    bench = ablation.load_benchmark()
    con = bench.load_db(ROOT / bench.BASE_REL, {})
    for months in ablation.month_pairs():
        cands, _, _ = insights.build_candidates(con, *map(insights.month_bounds, months))
        rows = {kind: sorted(c.evidence_ids for c in cands if c.kind == kind) for kind in insights.CHANGE_KINDS}
        assert rows[insights.KIND_CATEGORY] == rows[insights.KIND_MERCHANT]
        assert len(rows[insights.KIND_CATEGORY]) == 4
        assert len(insights.rank(cands, max_cards=99)[0]) <= insights.MAX_CARDS
    con.close()


def test_missing_relevance_signal_is_stated(saved):
    assert any("relevance" in item for item in saved["limitations"])
    assert "relevance" in (DOCS / "ablation.md").read_text(encoding="utf-8")
