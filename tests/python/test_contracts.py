# tests/python/test_contracts.py
#
# Ticket CMP-1114-D2-03 (Gate 2 exit): tool-to-UI contract tests.
# Acceptance: "No schema mismatch in CI."
#
# What fails here, and what it protects:
#   1. Committed JSON Schemas (contracts/) differ from the Pydantic models -> someone changed a
#      model without regenerating; the UI's view of the contract is stale.
#   2. Committed fixtures (tests/contracts/) differ from what the seeded app produces now ->
#      a shape OR a number changed; the PR must show the new fixture so reviewers see it.
#   3. A fixture no longer validates against its model -> backend and UI disagree on a shape.
#   4. Contract hygiene: no float money, decimals/dates as text, nullable-not-optional,
#      every evidence ID resolves, every tool and UI shape has at least one fixture.
#   5. The UI helpers (the code app.py renders with) consume every recorded fixture.
#   6. The guide's drift example (SummaryResult.total_spending_cents renamed) is caught.
# These run inside the existing `python -m pytest -q` CI step, so no new CI job is needed
# for the checks to block a merge.
#
# HOW THIS FILE RELATES TO THE REPO
#   Goes to:   git_repo/tests/python/test_contracts.py (NEW file)
#   Tests:     compass/export_schema.py, compass/record_contracts.py, compass/ui_contracts.py,
#              and the shapes from tickets 3-7 (tool_contracts.py, overview.py, xray.py)
#   Reads:     contracts/*.schema.json, tests/contracts/<contract>/<case>.json
#
# HOW TO RUN
#   python -m pytest -v tests/python/test_contracts.py
# HOW TO FIX A FAILURE (docs/contracts.md)
#   python -m compass.export_schema && python -m compass.record_contracts, review the diff, commit.

import json
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from compass import export_schema, overview, record_contracts, xray
from compass.export_schema import CONTRACTS
from compass.seed_synthetic import load_fixture
from compass.tool_contracts import TOOLS, SummaryResult

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "contracts"
FIXTURE_DIR = ROOT / "tests" / "contracts"
FIXTURES = sorted(FIXTURE_DIR.glob("*/*.json"))
SEEDED_IDS = {t["id"] for t in load_fixture()["transactions"]}


def fixture_id(path: Path) -> str:
    return f"{path.parent.name}/{path.stem}"


def contract_of(path: Path) -> export_schema.Contract:
    return CONTRACTS[path.parent.name]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def recorded() -> dict[str, str]:
    """Fixtures recorded right now from a fresh seeded DB (once per test run)."""
    return record_contracts.record_all()


# ---------------------------------------------------------------------------
# 1-2. Drift: committed files == what the code produces now
# ---------------------------------------------------------------------------

def test_committed_schemas_match_models():
    problems = export_schema.diff_dir(SCHEMA_DIR, export_schema.render_all())
    assert not problems, (
        "contracts/ is out of date - run `python -m compass.export_schema`:\n  " + "\n  ".join(problems))


def test_committed_fixtures_match_seeded_app(recorded):
    problems = record_contracts.diff_dir(FIXTURE_DIR, recorded)
    assert not problems, (
        "tests/contracts/ is out of date - run `python -m compass.record_contracts`:\n  "
        + "\n  ".join(problems))


def test_recording_is_deterministic(recorded):
    # Same seed -> same result_ids and bytes. Without this, every run would "drift".
    assert record_contracts.record_all() == recorded


def test_check_mode_reports_drift(tmp_path, capsys):
    # The --check flags used by scripts/check_contracts.py exit 1 on an empty/out-of-date folder.
    assert export_schema.main(["--out", str(tmp_path / "schemas"), "--check"]) == 1
    assert "missing" in capsys.readouterr().out
    assert export_schema.main(["--out", str(tmp_path / "schemas")]) == 0
    assert export_schema.main(["--out", str(tmp_path / "schemas"), "--check"]) == 0
    (tmp_path / "schemas" / "ui.overview.schema.json").write_text("{}\n", encoding="utf-8")
    assert export_schema.main(["--out", str(tmp_path / "schemas"), "--check"]) == 1
    assert "changed  ui.overview.schema.json" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# 3. Every fixture validates against its Pydantic model (strict, from raw JSON text)
# ---------------------------------------------------------------------------

def test_fixtures_exist():
    assert FIXTURES, "no contract fixtures - run `python -m compass.record_contracts`"


@pytest.mark.parametrize("path", FIXTURES, ids=fixture_id)
def test_fixture_matches_model(path):
    assert path.parent.name in CONTRACTS, f"fixture folder {path.parent.name!r} is not a contract"
    contract_of(path).model.model_validate_json(path.read_text(encoding="utf-8"))
    # model_validate_json (not model_validate(dict)): strict mode accepts ISO date text only
    # from raw JSON - the same way the UI receives it.


def test_every_contract_has_a_fixture():
    covered = {p.parent.name for p in FIXTURES}
    missing = sorted(set(CONTRACTS) - covered)
    assert not missing, f"contracts with no recorded fixture: {missing}"


def test_every_tool_is_a_contract():
    for name in TOOLS:
        assert f"args.{name}" in CONTRACTS and f"result.{name}" in CONTRACTS


def test_every_ui_state_is_recorded():
    states = {load(p)["state"] for p in FIXTURE_DIR.glob("ui.xray/*.json")}
    assert states == {"ready", "no_data", "stale", "error"}
    assert {load(p)["state"] for p in FIXTURE_DIR.glob("ui.overview/*.json")} == {"ready", "empty"}
    codes = {load(p)["error"] for p in FIXTURE_DIR.glob("error.envelope/*.json")}
    assert codes == {"unknown_tool", "invalid_tool_arguments", "evidence_not_found"}


# ---------------------------------------------------------------------------
# 4. Contract hygiene
# ---------------------------------------------------------------------------

def walk(node, path=()):
    """Yield (path, value) for every value in a JSON tree."""
    yield path, node
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, path + (i,))


@pytest.mark.parametrize("name", list(CONTRACTS))
def test_schema_has_no_json_number(name):
    # "number" = float in every generated client. Money is "integer" cents; pct_change is text.
    schema = export_schema.schema_for(CONTRACTS[name])
    floats = [p for p, v in walk(schema) if isinstance(v, dict) and v.get("type") == "number"]
    assert not floats, f"{name}: JSON number at {floats}"


@pytest.mark.parametrize("name", list(CONTRACTS))
def test_dates_and_percentages_are_strings(name):
    schema = export_schema.schema_for(CONTRACTS[name])
    for path, v in walk(schema):
        if isinstance(v, dict) and v.get("format") == "date":
            assert v.get("type") == "string", f"{name}: date at {path} is not a string"
    props = {p[-1]: v for p, v in walk(schema) if len(p) >= 2 and p[-2] == "properties"}
    if "pct_change" in props:
        assert {"type": "string"} in [{"type": o.get("type")} for o in props["pct_change"].get("anyOf", [])]


@pytest.mark.parametrize("name", [n for n, c in CONTRACTS.items() if c.mode == "serialization"])
def test_results_are_nullable_not_optional(name):
    # Every field Compass sends is always present (null when empty): `x: number | null`,
    # never `x?: number`. Checked on every object in the serialization schema.
    schema = export_schema.schema_for(CONTRACTS[name])
    for path, v in walk(schema):
        if isinstance(v, dict) and v.get("type") == "object" and "properties" in v:
            optional = set(v["properties"]) - set(v.get("required", []))
            assert not optional, f"{name}: optional (sometimes-missing) fields {sorted(optional)} at {path}"


@pytest.mark.parametrize("path", FIXTURES, ids=fixture_id)
def test_fixture_has_no_float(path):
    data = load(path)
    floats = [p for p, v in walk(data) if type(v) is float and "input" not in p]
    # error details[].input echoes what the caller sent (e.g. limit 5.0) - that is the point.
    assert not floats, f"float values at {floats}"


@pytest.mark.parametrize("path", FIXTURES, ids=fixture_id)
def test_evidence_ids_resolve_to_seeded_transactions(path):
    data = load(path)
    for p, v in walk(data):
        if p and p[-1] in ("evidence_ids",) and isinstance(v, list):
            assert set(v) <= SEEDED_IDS, f"{p}: unknown IDs {set(v) - SEEDED_IDS}"
        if p and p[-1] == "transaction_id" and isinstance(v, str):
            assert v in SEEDED_IDS


def test_fixture_numbers_match_golden_values():
    # Spot-check that fixtures carry the hand-worked October numbers from tickets 1-7.
    assert load(FIXTURE_DIR / "result.category_summary" / "oct.json")["total_spending_cents"] == 3700
    cash = load(FIXTURE_DIR / "result.net_cash_flow" / "oct.json")
    assert (cash["income_cents"], cash["spending_cents"], cash["net_cents"]) == (200000, 3700, 196300)
    cmp_ = load(FIXTURE_DIR / "result.compare_periods" / "coffee_oct_vs_nov.json")
    assert (cmp_["delta_cents"], cmp_["pct_change"], cmp_["warnings"]) == (-600, "-50.0", ["partial_period"])
    xr = load(FIXTURE_DIR / "ui.xray" / "oct_spending.json")
    assert xr["reconciliation"]["sum_included_cents"] == xr["headline_cents"] == 3700


# ---------------------------------------------------------------------------
# 5. The UI helpers consume every recorded fixture (what app.py renders with)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("path", sorted(FIXTURE_DIR.glob("ui.overview/*.json")), ids=fixture_id)
def test_overview_helpers_render_fixture(path):
    data = load(path)
    for group, key in (("merchant", "merchants"), ("category", "categories")):
        assert len(overview.overview_rows(data, group)) == len(data[key])
    assert len(overview.excluded_rows(data)) == len(data["excluded"])
    targets = xray.overview_targets(data)
    assert targets == load(FIXTURE_DIR / "ui.xray_targets" / path.name)


@pytest.mark.parametrize("path", sorted(FIXTURE_DIR.glob("ui.xray/*.json")), ids=fixture_id)
def test_xray_helpers_render_fixture(path):
    data = load(path)
    assert len(xray.included_table(data)) == len(data["included"])
    assert len(xray.excluded_table(data)) == len(data["excluded"])
    if data["state"] != "ready":
        assert data["included"] == [] and data["reconciliation"] is None


# ---------------------------------------------------------------------------
# 6. The guide's drift example is caught
# ---------------------------------------------------------------------------

def test_rename_is_caught_by_schema_and_fixtures():
    """Backend renames SummaryResult.total_spending_cents -> total. Both checks must fail."""
    fields = {name: (f.annotation, f) for name, f in SummaryResult.model_fields.items()}
    fields["total"] = fields.pop("total_spending_cents")
    Renamed = create_model("SummaryResult", __base__=SummaryResult.__base__, **fields)

    # (a) schema diff: the exported file would change
    contract = CONTRACTS["result.category_summary"]
    renamed = export_schema.Contract(contract.name, Renamed, contract.mode)
    assert export_schema.dump(export_schema.schema_for(renamed)) != \
        (SCHEMA_DIR / "result.category_summary.schema.json").read_text(encoding="utf-8")

    # (b) the recorded fixture no longer validates: extra 'total_spending_cents', missing 'total'
    text = (FIXTURE_DIR / "result.category_summary" / "oct.json").read_text(encoding="utf-8")
    with pytest.raises(ValidationError) as exc:
        Renamed.model_validate_json(text)
    locs = {e["loc"][0] for e in exc.value.errors()}
    assert {"total", "total_spending_cents"} <= locs
