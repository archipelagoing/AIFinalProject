"""Ticket 23 - CMP-1128-D2-03: records every number the Streamlit app shows on the demo data.

Drives app.py with Streamlit's AppTest on a temporary database, through the audit's six steps:
load demo, Wrapped, evidence, correct a transaction, Wrapped again, What If?. It only records; golden
values are compared in run_audit.py.

Run from the repository root: python scripts/audit/collect_displayed.py   (about a minute)
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "audit" / "displayed_streamlit.json"
sys.path.insert(0, str(ROOT))

from streamlit.dataframe_util import convert_arrow_bytes_to_pandas_df  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

MONTHS = [f"2026-{n:02}" for n in range(1, 7)]
FLOW_MONTH = "2026-06"                       # the only demo month with an unresolved row to correct
GUESS = "2000.00"
WRAPPED_CARDS = ("Reveal", "Income sources", "Category award", "Largest expense", "Daily heatmap", "Coverage and narration")
QUESTIONS = ("What was my income in June 2026?", "What were my expenses in June 2026?",
             "How much did I spend on Groceries in June 2026?", "Show my top 5 expenses in June 2026",
             "What was my largest expense in June 2026?", "What was my surplus in June 2026?")
# Record ids and file details, not amounts. They would only make the saved file long.
HIDDEN_COLUMNS = {"Transaction", "Source ID", "Local record ID", "Source row", "File", "Import SHA-256", "ID"}
RECORD_ID = re.compile(r"\b(?:res_)?[0-9a-f]{12,64}\b")
# Help text also holds digits ("1–20", "127.0.0.1"). Keep text with an amount, a count or a coverage date.
STATES_A_NUMBER = re.compile(r"\$\d|\d+ (?:\w+ ){0,3}(?:rows?|transactions?|purchases?|items?)\b|Coverage:|Data:|expense/refund rows|isn't offered|isn't fully imported|no awards")
TEXT_KINDS = {"markdown", "caption", "info", "warning", "success", "error"}


def elements(block):
    for child in block.children.values():
        if getattr(child, "children", None):
            yield from elements(child)
        else:
            yield child


def capture(app, step, month):
    """Every visible number, tagged with the heading above it."""
    if app.exception:
        raise RuntimeError(f"{step}: the app raised {app.exception[0].value}")
    items, section = [], ""
    for element in elements(app.main):
        kind = element.type
        if kind == "subheader":
            section = element.value
            continue
        item = {"step": step, "month": month, "section": section, "kind": kind}
        if kind == "metric":
            item |= {"label": element.label, "text": element.value}
        elif kind in ("arrow_data_frame", "dataframe", "table"):
            frame = element.value.drop(columns=[c for c in element.value if c in HIDDEN_COLUMNS])
            item |= {"kind": "table", "columns": list(map(str, frame.columns)),
                     "rows": [[RECORD_ID.sub("(id)", str(cell)) for cell in row] for row in frame.itertuples(index=False)]}
        elif kind.endswith("vega_lite_chart"):
            spec = json.loads(element.proto.spec)
            spec.pop("$schema", None)                # names the Altair version, not anything shown
            item |= {"kind": "chart", "spec": spec}
            if element.proto.data.data:          # Streamlit sends a single-layer chart's values separately
                frame = convert_arrow_bytes_to_pandas_df(element.proto.data.data)
                item["data"] = json.loads(frame.to_json(orient="records"))
        elif kind in TEXT_KINDS:
            item["text"] = RECORD_ID.sub("(id)", element.value)
        else:
            continue
        if kind not in TEXT_KINDS or STATES_A_NUMBER.search(item["text"]):
            items.append(item)
    return items


def run():
    from compass import db
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        before = os.environ.get("COMPASS_DB_PATH")
        os.environ["COMPASS_DB_PATH"] = str(Path(folder) / "audit.db")
        try:
            return drive(db)
        finally:
            os.environ.pop("COMPASS_DB_PATH")
            if before is not None:
                os.environ["COMPASS_DB_PATH"] = before


def drive(db):
    items = []
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120)
    app.session_state["no_animation"] = True
    app.run()
    app.button(key="load_checking").click().run()
    app.button(key="load_savings").click().run()

    def home(step, month):
        # Home has a separate selector for each part; all three are set so one month is on screen.
        for key in ("overview_month", "summary_month", "scenario_month"):
            app.selectbox(key=key).set_value(month).run()
        items.extend(capture(app, step, month))

    def page(name):
        app.radio(key="workspace_route").set_value(name).run()

    def wrapped(step, month):
        page("Wrapped")
        next(box for box in app.selectbox if box.label == "Story month").set_value(month).run()
        story = f"wrapped_card_{month}"
        app.radio(key=story).set_value("Estimate").run()
        app.text_input(key=f"wrapped_guess_input_{month}").set_value(GUESS)
        next(b for b in app.button if b.label == "Save estimate and reveal").click().run()
        for card in WRAPPED_CARDS:
            app.radio(key=story).set_value(card).run()
            for item in capture(app, step, month):
                items.append(item | {"section": f"Wrapped: {card}"})
        page("Home")

    def ask(step, month):
        for question in QUESTIONS:
            app.text_input(key="ask_input").set_value(question)
            next(b for b in app.button if b.label == "Ask Compass").click().run()
            for item in capture(app, step, month):
                if item["section"] == "Ask Compass":
                    items.append(item | {"section": f"Ask: {question}"})

    for month in MONTHS:
        home("1 load demo", month)
    wrapped("2 Wrapped", FLOW_MONTH)
    for name in ("overview_month", "summary_month", "scenario_month"):
        app.selectbox(key=name).set_value(FLOW_MONTH).run()
    ask("3 evidence", FLOW_MONTH)

    correction = json.loads((ROOT / "docs" / "audit" / "golden_demo.json").read_text(encoding="utf-8"))["correction"]
    con = db.connect(Path(os.environ["COMPASS_DB_PATH"]))
    try:
        row = next(r.id for r in db.list_transactions(con) if r.source_transaction_id == correction["transaction_id"])
    finally:
        con.close()
    app.selectbox(key=f"review_row_{FLOW_MONTH}").set_value(row).run()
    app.selectbox(key=f"edit_type_{row}_0").set_value(correction["type"])
    app.text_input(key=f"edit_category_{row}_0").set_value(correction["category"])
    next(b for b in app.button if b.label == "Save classification").click().run()
    home("4 after correction", FLOW_MONTH)
    ask("4 after correction", FLOW_MONTH)
    wrapped("5 Wrapped again", FLOW_MONTH)
    app.selectbox(key="scenario_month").set_value(FLOW_MONTH).run()
    app.selectbox(key="scenario_mode").set_value("replace").run()
    app.text_input(key="scenario_new_rent").set_value("1475.00").run()
    items.extend(i for i in capture(app, "6 What If?", FLOW_MONTH) if i["section"] == "What If?")
    return items


def save(path, items, **details):
    body = ",\n".join(json.dumps(item, ensure_ascii=False) for item in items)
    head = json.dumps(details, ensure_ascii=False)[1:-1]
    path.write_text(f"{{{head + ', ' if head else ''}\"items\": [\n{body}\n]}}\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    found = run()
    save(OUTPUT, found)
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {len(found)} items")
