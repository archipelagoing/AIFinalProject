# tests/python/test_trends.py
#
# Ticket CMP-1121-D2-02 (ticket 16, Gate 4): Spending insights and trend charts.
# Acceptance: "Comparisons handle missing baseline."
# Guide success: August shows as missing and September's change says "no baseline"; the
# series, slope and cumulative tables pass as tests; chart spec tests confirm a zero-based
# y-axis, gaps for missing months and dashing for partial months.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_trends.py (NEW file)
#   Tests:     compass/trends.py (all sections)
#   Data:      fixtures/synthetic_oct.json (T1-T7) + fixtures/synthetic_sep.json (S1-S4)
#   Expected values are worked out by hand from the Week 2 guide (pages 35-36), never copied
#   from the code's output.

from datetime import date
from pathlib import Path

import pytest

from compass import trends
from compass.analytics import LedgerRow
from compass.db import connect, correct_classification
from compass.periods import month_bounds
from compass.seed_synthetic import load_fixture, seed
from compass.tools import compare_periods
from compass.wrapped import mom_for_months

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Guide page 35: monthly series, August to November (extended fixture).
GOLDEN_SERIES = [
    ("2026-08", None, "missing"),
    ("2026-09", 8550, "full"),
    ("2026-10", 3700, "full"),
    ("2026-11", 600, "partial"),
]
# Guide page 35: change from previous month.
GOLDEN_CHANGES = [
    ("2026-08", None, None, "no baseline (no earlier month in the chart)"),
    ("2026-09", None, None, "no baseline (August missing)"),
    ("2026-10", -4850, "-56.7", None),
    ("2026-11", -3100, "-83.8", None),
]
# Guide page 36: cumulative October spending.
GOLDEN_OCTOBER = [("2026-10-03", 575), ("2026-10-10", 1200), ("2026-10-15", 5200),
                  ("2026-10-20", 3700)]
# Guide page 36: what the user sees under the trend chart.
GOLDEN_SENTENCES = [
    "Your spending fell by $48.50 a month (September to October).",
    "November only has data through Nov 4, so it's shown dashed and left out of the trend.",
    "No data for August.",
]


@pytest.fixture
def con(tmp_path):
    c = connect(tmp_path / "compass_trends.db")
    seed(c, load_fixture())
    seed(c, load_fixture(FIXTURES / "synthetic_sep.json"), allow_other_data=True)
    yield c
    c.close()


@pytest.fixture
def con_oct_only(tmp_path):
    c = connect(tmp_path / "compass_trends_oct.db")
    seed(c, load_fixture())
    yield c
    c.close()


def point(month, cents, coverage="full"):
    return {"month": month, "total_cents": cents, "coverage": coverage,
            "covered_from": None, "covered_through": None, "evidence_ids": []}


def row(id_, day, cents, kind="expense"):
    return LedgerRow(id_, day, kind, "Coffee", "Cafe", cents)


# ---------------------------------------------------------------------------
# 1. Monthly series
# ---------------------------------------------------------------------------

def test_monthly_series_matches_guide_table(con):
    series = trends.monthly_series(con, "2026-11", 4)
    assert [(p["month"], p["total_cents"], p["coverage"]) for p in series] == GOLDEN_SERIES


def test_missing_month_is_none_never_zero(con):
    august = trends.monthly_series(con, "2026-11", 4)[0]
    assert august["total_cents"] is None
    assert august["evidence_ids"] == [] and august["source_result_id"] is None


def test_partial_month_knows_how_far_it_goes(con):
    november = trends.monthly_series(con, "2026-11", 4)[-1]
    assert (november["covered_from"], november["covered_through"]) == ("2026-11-01", "2026-11-04")


def test_series_keeps_receipts_and_exclusions(con):
    series = {p["month"]: p for p in trends.monthly_series(con, "2026-11", 4)}
    assert series["2026-10"]["evidence_ids"] == ["T1", "T2", "T3", "T4"]
    assert series["2026-10"]["excluded"] == [{"id": "T5", "reason": "transfer"},
                                             {"id": "T6", "reason": "income"}]
    assert series["2026-09"]["evidence_ids"] == ["S1", "S2", "S3"]
    assert series["2026-10"]["source_result_id"].startswith("res_")


@pytest.mark.parametrize("a_month,b_month", [("2026-09", "2026-10"), ("2026-10", "2026-11")])
def test_trend_point_equals_compare_periods(con, a_month, b_month):
    series = {p["month"]: p for p in trends.monthly_series(con, "2026-11", 4)}
    a_start, a_end = month_bounds(trends.parse_month(a_month))
    b_start, b_end = month_bounds(trends.parse_month(b_month))
    result = compare_periods(con, a_start, a_end, b_start, b_end)
    assert result.a.total_cents == series[a_month]["total_cents"]
    assert result.b.total_cents == series[b_month]["total_cents"]


def test_unknown_coverage_month_is_shown_but_flagged(con):
    con.execute("DELETE FROM import_coverage WHERE import_id = 'imp_synth_sep'")
    con.commit()
    september = trends.monthly_series(con, "2026-11", 4)[1]
    assert (september["total_cents"], september["coverage"]) == (8550, "unknown")


@pytest.mark.parametrize("bad", ["2026-11-04", date(2026, 11, 4), 202611, "Nov"])
def test_bad_end_month_raises(con, bad):
    with pytest.raises(ValueError):
        trends.monthly_series(con, bad, 4)


@pytest.mark.parametrize("months", [1, 25])
def test_month_count_outside_2_to_24_raises(con, months):
    with pytest.raises(ValueError):
        trends.monthly_series(con, "2026-11", months)


def test_parse_month_forms():
    assert trends.parse_month("2026-11") == date(2026, 11, 1)
    assert trends.parse_month("2026-11-01") == date(2026, 11, 1)
    assert trends.parse_month(date(2026, 11, 1)) == date(2026, 11, 1)


# ---------------------------------------------------------------------------
# 2. Slope and month-over-month changes
# ---------------------------------------------------------------------------

def test_slope_uses_full_months_only(con):
    slope = trends.mom_slope(trends.monthly_series(con, "2026-11", 4))
    assert slope["slope_cents"] == -4850                  # (3700 - 8550) / 1
    assert (slope["first"], slope["last"]) == ("2026-09", "2026-10")
    assert slope["months_used"] == ["2026-09", "2026-10"]
    assert slope["left_out"] == [{"month": "2026-08", "why": "missing"},
                                 {"month": "2026-11", "why": "partial"}]


def test_one_full_month_is_no_baseline(con_oct_only):
    series = trends.monthly_series(con_oct_only, "2026-11", 3)   # Sep missing, Oct full, Nov partial
    assert trends.mom_slope(series)["slope_cents"] is None


@pytest.mark.parametrize("series", [
    [],
    [point("2026-10", 3700)],
    [point("2026-09", None, "missing"), point("2026-10", None, "missing")],
    [point("2026-09", 8550, "partial"), point("2026-10", 3700, "unknown")],
])
def test_not_enough_full_months_gives_none_never_zero(series):
    assert trends.mom_slope(series)["slope_cents"] is None


def test_gap_between_full_months_divides_by_months_elapsed():
    series = [point("2026-09", 8550), point("2026-10", None, "missing"), point("2026-11", 3700)]
    assert trends.mom_slope(series)["slope_cents"] == -2425   # -4850 / 2, not / 1


@pytest.mark.parametrize("change,expected", [(-4851, -2426), (4851, 2426), (-4849, -2425),
                                             (4849, 2425)])
def test_slope_rounds_half_up_away_from_zero(change, expected):
    series = [point("2026-09", 10000), point("2026-10", None, "missing"),
              point("2026-11", 10000 + change)]
    assert trends.mom_slope(series)["slope_cents"] == expected


def test_slope_across_a_year_end():
    series = [point("2026-12", 1000), point("2027-01", 4000)]
    assert trends.mom_slope(series)["slope_cents"] == 3000


def test_month_changes_match_guide_table(con):
    changes = trends.month_changes(trends.monthly_series(con, "2026-11", 4))
    assert [(c["month"], c["delta_cents"], c["pct"], c["note"]) for c in changes] == GOLDEN_CHANGES
    assert changes[1]["warnings"] == ["missing_period"]
    assert changes[3]["warnings"] == ["partial_period"]


def test_october_change_agrees_with_wrapped_mom_card(con):
    changes = {c["month"]: c for c in trends.month_changes(trends.monthly_series(con, "2026-11", 4))}
    mom = mom_for_months(con, "2026-09", "2026-10")
    assert (changes["2026-10"]["delta_cents"], changes["2026-10"]["pct"]) == \
        (mom["delta_cents"], mom["pct"])


def test_zero_previous_month_has_delta_but_no_percent():
    changes = trends.month_changes([point("2026-10", 0), point("2026-11", 3000)])
    assert (changes[1]["delta_cents"], changes[1]["pct"]) == (3000, None)
    assert changes[1]["note"] == "no baseline (October was $0.00)"
    assert "no_baseline" in changes[1]["warnings"]


def test_missing_current_month_has_no_delta():
    changes = trends.month_changes([point("2026-10", 3700), point("2026-11", None, "missing")])
    assert (changes[1]["delta_cents"], changes[1]["pct"]) == (None, None)
    assert changes[1]["note"] == "no data for November"


# ---------------------------------------------------------------------------
# 3. Cumulative spend
# ---------------------------------------------------------------------------

def test_october_cumulative_matches_guide_table(con):
    result = trends.month_cumulative(con, "2026-10")
    assert result["state"] == "ready"
    assert [(p["date"], p["cents"]) for p in result["points"]] == GOLDEN_OCTOBER


def test_refund_makes_the_line_go_down(con):
    points = trends.month_cumulative(con, "2026-10")["points"]
    assert points[3]["cents"] < points[2]["cents"]
    assert points[3]["evidence_ids"] == ["T4"]


def test_transfer_and_paycheck_never_move_the_line(con):
    result = trends.month_cumulative(con, "2026-10")
    ids = [i for p in result["points"] for i in p["evidence_ids"]]
    assert "T5" not in ids and "T6" not in ids
    assert result["points"][-1]["cents"] == result["total_cents"] == 3700


def test_same_day_rows_merge_into_one_point():
    rows = [row("A", "2026-10-03", -500), row("B", "2026-10-03", -250), row("C", "2026-10-04", -100)]
    assert trends.cumulative(rows) == [
        {"date": "2026-10-03", "cents": 750, "evidence_ids": ["A", "B"]},
        {"date": "2026-10-04", "cents": 850, "evidence_ids": ["C"]},
    ]


def test_order_is_by_date_then_id_not_input_order():
    rows = [row("B", "2026-10-05", -100), row("A", "2026-10-05", -200), row("C", "2026-10-01", -50)]
    assert [p["evidence_ids"] for p in trends.cumulative(rows)] == [["C"], ["A", "B"]]


def test_net_refund_month_goes_below_zero():
    rows = [row("A", "2026-10-02", -500), row("B", "2026-10-09", 2000, "refund")]
    assert [p["cents"] for p in trends.cumulative(rows)] == [500, -1500]


def test_unknown_rows_never_count():
    assert trends.cumulative([row("U", "2026-10-02", -999, "unknown")]) == []


def test_missing_month_has_no_cumulative_chart(con):
    result = trends.month_cumulative(con, "2026-08")
    assert result["state"] == "missing" and result["points"] == []
    assert result["total_cents"] is None


def test_partial_month_cumulative(con):
    result = trends.month_cumulative(con, "2026-11")
    assert result["state"] == "ready"
    assert [(p["date"], p["cents"]) for p in result["points"]] == [("2026-11-04", 600)]
    assert result["covered_through"] == "2026-11-04"


def test_month_with_data_but_no_spending_is_empty(con):
    correct_classification(con, "T7", "transfer", "Transfer")
    result = trends.month_cumulative(con, "2026-11")
    assert result["state"] == "empty" and result["total_cents"] == 0


def test_cumulative_that_does_not_reconcile_is_hidden(con, monkeypatch):
    real = trends.cumulative
    monkeypatch.setattr(trends, "cumulative",
                        lambda rows: [{**p, "cents": p["cents"] + 1} for p in real(rows)])
    result = trends.month_cumulative(con, "2026-10")
    assert result["state"] == "hidden" and result["points"] == []
    assert result["recomputed_cents"] == 3701
    assert trends.cumulative_sentences(result) == [
        "October's running total doesn't add up, so this chart is hidden."]


def test_correction_moves_both_series_and_cumulative_together(con):
    correct_classification(con, "T3", "transfer", "Transfer")      # $40.00 no longer spending
    october = trends.monthly_series(con, "2026-10", 2)[-1]
    result = trends.month_cumulative(con, "2026-10")
    assert october["total_cents"] == -300                          # 575 + 625 - 1500
    assert result["state"] == "ready" and result["points"][-1]["cents"] == -300


# ---------------------------------------------------------------------------
# 4. Sentences
# ---------------------------------------------------------------------------

def test_sentences_match_guide_word_for_word(con):
    assert trends.build_trends(con, "2026-11", 4)["sentences"] == GOLDEN_SENTENCES


def test_cumulative_sentences_for_october(con):
    assert trends.build_trends(con, "2026-10", 4)["cumulative_sentences"] == [
        "October spending came to $37.00.",
        "It dropped by $15.00 on Oct 20 because of refunds.",
    ]


def test_cumulative_sentence_for_partial_month(con):
    assert trends.build_trends(con, "2026-11", 4)["cumulative_sentences"] == [
        "November spending was $6.00 through Nov 4."]


def test_one_full_month_says_not_enough(con_oct_only):
    sentences = trends.build_trends(con_oct_only, "2026-11", 3)["sentences"]
    assert sentences[0] == "Not enough full months to show a trend yet."
    assert "No data for September." in sentences


def test_rising_and_flat_trends():
    up = trends.trend_sentences([point("2026-09", 1000), point("2026-10", 2550)],
                                {"slope_cents": 1550, "first": "2026-09", "last": "2026-10"})
    flat = trends.trend_sentences([point("2026-09", 1000), point("2026-10", 1000)],
                                  {"slope_cents": 0, "first": "2026-09", "last": "2026-10"})
    assert up == ["Your spending rose by $15.50 a month (September to October)."]
    assert flat == ["Your spending stayed the same (September to October)."]


def test_year_is_named_when_the_trend_crosses_a_year():
    out = trends.trend_sentences([point("2026-12", 1000), point("2027-01", 4000)],
                                 {"slope_cents": 3000, "first": "2026-12", "last": "2027-01"})
    assert out == ["Your spending rose by $30.00 a month (December 2026 to January 2027)."]


def test_several_missing_months_in_one_sentence():
    series = [point("2026-07", None, "missing"), point("2026-08", None, "missing")]
    out = trends.trend_sentences(series, trends.mom_slope(series))
    assert out[-1] == "No data for July and August."


def test_unknown_month_sentence(con):
    con.execute("DELETE FROM import_coverage WHERE import_id = 'imp_synth_sep'")
    con.commit()
    sentences = trends.build_trends(con, "2026-11", 4)["sentences"]
    assert sentences[0] == "Not enough full months to show a trend yet."
    assert ("September's coverage isn't recorded, so it's shown dashed and left out of the "
            "trend.") in sentences


def test_no_sentence_ever_shows_zero_for_a_missing_month(con):
    data = trends.build_trends(con, "2026-11", 4)
    assert all("$0.00" not in s for s in data["sentences"] + data["cumulative_sentences"])


def test_every_shown_sentence_passes_the_claims_verifier(con):
    data = trends.build_trends(con, "2026-11", 4)
    assert data["dropped_sentences"] == []


def test_unsupported_number_is_dropped(con):
    payload = trends._claim_values(*[trends.build_trends(con, "2026-10", 4)[k]
                                     for k in ("series", "changes", "slope", "cumulative")])
    assert trends.verified(["Your spending fell by $99.00 a month (September to October)."],
                           payload) == []
    assert trends.verified(["October spending came to $37.00."], payload) == [
        "October spending came to $37.00."]


# ---------------------------------------------------------------------------
# 5. Chart settings, checked through chart.to_dict()
# ---------------------------------------------------------------------------

def layers(chart):
    return chart.to_dict()["layer"]


def test_trend_chart_y_axis_starts_at_zero(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-11", 4)))
    for layer in spec:
        scale = layer["encoding"]["y"]["scale"]
        assert scale["zero"] is True
        assert scale["domain"] == [0, 8550]


def test_trend_chart_missing_month_is_a_gap(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-11", 4)))
    solid = spec[0]
    assert solid["mark"]["type"] == "line" and solid["mark"]["invalid"] == "break-paths-show-path-domains"
    august = solid["data"]["values"][0]
    assert august["month"] == "2026-08" and august["solid_cents"] is None


def test_trend_chart_partial_month_is_dashed_and_not_solid(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-11", 4)))
    solid, dashed = spec[0], spec[1]
    assert solid["data"]["values"][3]["solid_cents"] is None          # November
    assert dashed["mark"]["strokeDash"] == [4, 4]
    assert [(v["month"], v["total_cents"]) for v in dashed["data"]["values"]] == \
        [("2026-10", 3700), ("2026-11", 600)]


def test_trend_chart_without_partial_month_has_no_dashed_layer(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-10", 3)))
    assert all("strokeDash" not in layer["mark"] for layer in spec)


def test_axis_labels_are_dollars_formatted_in_vega(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-11", 4)))
    assert spec[0]["encoding"]["y"]["axis"]["labelExpr"] == trends.DOLLAR_LABEL
    assert "'$'" in trends.DOLLAR_LABEL and "/ 100" in trends.DOLLAR_LABEL


def test_months_keep_their_order_and_slot(con):
    spec = layers(trends.trend_chart(trends.monthly_series(con, "2026-11", 4)))
    assert spec[0]["encoding"]["x"]["sort"] == ["2026-08", "2026-09", "2026-10", "2026-11"]
    assert spec[0]["encoding"]["x"]["type"] == "ordinal"


def _numbers(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from _numbers(v)
    elif isinstance(node, list):
        for v in node:
            yield from _numbers(v)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        yield node


def test_chart_data_is_integer_cents_only(con):
    data = trends.build_trends(con, "2026-10", 4)
    for chart in (trends.trend_chart(data["series"]), trends.cumulative_chart(data["cumulative"])):
        spec = chart.to_dict()
        values = [l["data"]["values"] for l in spec.get("layer", [spec])]
        assert all(type(n) is int for n in _numbers(values))


def test_cumulative_chart_steps_and_starts_at_zero(con):
    spec = trends.cumulative_chart(trends.month_cumulative(con, "2026-10")).to_dict()
    assert spec["mark"]["interpolate"] == "step-after"
    assert spec["encoding"]["y"]["scale"] == {"domain": [0, 5200], "zero": True}
    assert [v["cents"] for v in spec["data"]["values"]] == [575, 1200, 5200, 3700]


def test_cumulative_chart_axis_goes_below_zero_for_net_refunds():
    result = {"month": "2026-10", "points": trends.cumulative(
        [row("A", "2026-10-02", -500), row("B", "2026-10-09", 2000, "refund")])}
    spec = trends.cumulative_chart(result).to_dict()
    assert spec["encoding"]["y"]["scale"]["domain"] == [-1500, 500]


# ---------------------------------------------------------------------------
# 6. Tables (screen-reader equivalents) and exclusions
# ---------------------------------------------------------------------------

def test_trend_table_matches_guide(con):
    table = trends.trend_table(trends.build_trends(con, "2026-11", 4))
    assert table == [
        {"Month": "August 2026", "Spending": "no data", "Coverage": "no data",
         "Change from previous month": "no baseline (no earlier month in the chart)"},
        {"Month": "September 2026", "Spending": "$85.50", "Coverage": "full month",
         "Change from previous month": "no baseline (August missing)"},
        {"Month": "October 2026", "Spending": "$37.00", "Coverage": "full month",
         "Change from previous month": "-$48.50 (-56.7%)"},
        {"Month": "November 2026", "Spending": "$6.00", "Coverage": "partial month (through Nov 4)",
         "Change from previous month": "-$31.00 (-83.8%), partial month"},
    ]


def test_cumulative_table(con):
    table = trends.cumulative_table(trends.month_cumulative(con, "2026-10"))
    assert table[-1] == {"Day": "Oct 20", "Running total": "$37.00", "Transactions": "T4"}


def test_excluded_rows_read_as_words(con):
    line = trends.excluded_line(trends.month_cumulative(con, "2026-10"))
    assert line == ("Not counted: T5 (transfer between your accounts), "
                    "T6 (income, not spending)")
    assert trends.excluded_line({"excluded": []}) == "Not counted: None"


def test_building_trends_does_not_change_transactions(con):
    before = con.execute("SELECT * FROM transactions ORDER BY id").fetchall()
    trends.build_trends(con, "2026-11", 4)
    assert con.execute("SELECT * FROM transactions ORDER BY id").fetchall() == before
