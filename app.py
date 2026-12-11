"""Run from the repository root with: streamlit run app.py."""

import os
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import hashlib
import time
from functools import lru_cache

if sys.version_info < (3, 11):
    raise RuntimeError("Compass requires Python 3.11 or later.")

import streamlit as st

from compass import analytics, awards, chat_safety, classification, db, importer, ollama, overview, questions, scenarios, trends, wrapped, xray
from compass.contracts import Transaction, TransactionType, format_money, parse_amount_cents
from compass.mapping import ColumnMapping

ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def _application_styles() -> str:
    """Load the shared Compass visual language for the live Streamlit shell."""
    css_path = ROOT / "docs" / "styles.css"
    shared = css_path.read_text(encoding="utf-8") if css_path.exists() else ""
    streamlit_bridge = """
    .stApp { background: var(--compass-canvas, #e7e6dc); }
    [data-testid="stAppViewContainer"] { background: transparent; }
    [data-testid="stHeader"] { background: transparent; }
    [data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 2rem; }
    [data-testid="stSidebar"] { background: var(--compass-ink, #18231c); }
    [data-testid="stSidebar"] * { color: var(--compass-surface, #fff9ed); }
    h1, h2, h3 { color: var(--compass-ink, #18231c); letter-spacing: -0.02em; }
    [data-testid="stMetric"] {
      background: var(--compass-surface, #fff9ed); border: 1px solid var(--compass-border, #6d7f74);
      border-radius: var(--radius-card, 10px); padding: 1rem; box-shadow: 0 2px 0 rgba(49,89,66,.08);
    }
    [data-testid="stMetricLabel"] { color: var(--compass-muted, #43584d); }
    [data-testid="stMetricValue"] { color: var(--compass-ink, #18231c); }
    .stButton > button, .stFormSubmitButton > button {
      min-height: 44px; border-radius: var(--radius-control, 7px); font-weight: 650;
      border: 1px solid var(--compass-ink, #18231c); background: var(--compass-action, #315942);
      color: var(--compass-action-ink, #fff9ed);
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover { background: #203c2e; color: #fff9ed; }
    [data-testid="stFileUploader"] section, [data-testid="stExpander"] {
      background: var(--compass-surface, #fff9ed); border: 1px solid var(--compass-border, #6d7f74); border-radius: var(--radius-card, 10px);
    }
    [data-testid="stAlert"] { border-radius: var(--radius-control, 7px); }
    [data-testid="stDataFrame"] { border: 1px solid var(--compass-border, #6d7f74); border-radius: var(--radius-card, 10px); overflow: hidden; }
    [data-testid="stCaptionContainer"] p { color: var(--compass-muted, #43584d); }
    @media (max-width: 700px) {
      [data-testid="stMainBlockContainer"] { padding: 1rem 0.8rem 2rem; }
      [data-testid="stMetric"] { padding: 0.75rem; }
      h1 { font-size: 2rem; }
    }
    """
    return f"<style>{shared}\n{streamlit_bridge}</style>"


def apply_application_styles() -> None:
    st.markdown(_application_styles(), unsafe_allow_html=True)


def show_import_report(result: importer.ImportResult) -> None:
    if result.review_required:
        st.warning("Possible overlap needs source review. No rows were imported. Confirm distinct activity only after verifying that these are separate transactions.")
    elif result.issues:
        st.error("Statement rejected. No transactions from this import were saved.")
    elif result.duplicate:
        st.info("This identical statement is already imported, even under a renamed file. Existing records were kept.")
    else:
        st.success(f"Imported {result.imported_rows} transactions atomically.")
    for warning in result.warnings:
        st.warning(warning)
    columns = st.columns(3)
    columns[0].metric("Accepted rows", result.imported_rows)
    columns[1].metric("Rejected rows", result.rejected_rows)
    columns[2].metric("Already imported", result.total_rows if result.duplicate else 0)
    st.caption(f"Rows read: {result.total_rows}. Valid CSV rows: {result.valid_rows}. Invalid CSV rows: {result.invalid_rows}. An invalid statement rejects all its rows, including otherwise valid ones.")
    if result.issues:
        st.dataframe([
            {"Row": str(issue.row_number) if issue.row_number is not None else "File",
             "CSV line": str(issue.line_number) if issue.line_number is not None else "—",
             "Reason": issue.reason}
            for issue in result.issues
        ], hide_index=True)


def evidence_rows(rows: tuple[Transaction, ...] | list[Transaction], imports: dict[str, dict]) -> list[dict]:
    return [{
        "Date": row.posted_date,
        "Description": row.description,
        "Account": db.account_label(row, imports[row.import_id]),
        "Normalized amount": format_money(row.amount_cents),
        "Type": row.effective_type.value,
        "Category": row.effective_category,
        "Corrected": row.has_correction,
        "Source ID": row.source_transaction_id or "(not supplied)",
        "Local record ID": row.id,
        "Source row": row.source_row_number,
        "File": imports[row.import_id]["filename"],
        "Import SHA-256": imports[row.import_id]["sha256"],
    } for row in rows]


def show_overview(connection: sqlite3.Connection) -> None:
    """CMP-1112-D2-05: Financial overview card. Every number comes from compass.overview,
    which gets it from the deterministic tools; this function only formats and displays."""
    months = overview.available_months(connection)
    if not months:
        return  # The snapshot below already explains that nothing is imported yet.
    st.subheader("Financial overview")
    if st.session_state.get("overview_month") not in months:
        st.session_state["overview_month"] = months[-1]
    month = st.selectbox("Overview month", months, key="overview_month", format_func=overview.month_label)
    with st.spinner("Loading spending…"):
        data, error = overview.safe_build_overview(connection, month)
    if error is not None:
        show_overview_error(error, month)
        return
    show_overview_coverage(data)
    if data["state"] == "empty":
        st.info(f"No transactions in {data['period']['label']}. Missing data is not counted as zero spending; import the statement for this month to see it.")
        return
    columns = st.columns(4)
    columns[0].metric("Spending", data["spending_label"],
                      help=f"Source ID {data['result_id']}: expenses minus refunds; transfers, income and unknown rows excluded.")
    columns[1].metric("Purchases", data["expense_count"], help=f"Source ID {data['result_id']}")
    columns[2].metric("Refunds", data["refund_count"], help=f"Source ID {data['result_id']}")
    cash = data["cash_flow"]
    columns[3].metric("Net recorded cash flow", overview.money_text(cash["net_cents"]),
                      help=f"Source ID {cash['result_id']}: income {overview.money_text(cash['income_cents'])} minus spending {overview.money_text(cash['spending_cents'])}; transfers excluded. Not an account balance.")
    st.caption(f"Average purchase: {overview.money_text(data['average_expense_cents'])} · "
               f"Gross purchases {overview.money_text(data['gross_expense_cents'])}, refunds {overview.money_text(data['refunds_cents'])} · "
               f"Source ID {data['result_id']}")
    st.caption(data["excluded_text"])
    if data["excluded"]:
        with st.expander("Excluded from spending"):
            st.dataframe(overview.excluded_rows(data), hide_index=True)
    st.markdown("**Spending by merchant**")
    st.dataframe(overview.overview_rows(data, "merchant"), hide_index=True)
    if data["merchants_truncated"]:
        st.caption(f"Only the top {overview.OVERVIEW_TOP_N} merchants are listed; the spending total includes all of them.")
    with st.expander("Spending by category"):
        st.dataframe(overview.overview_rows(data, "category"), hide_index=True)
        if data["categories_truncated"]:
            st.caption("Some categories are not listed; the spending total includes all of them.")
    if data["transactions_truncated"]:
        st.caption("This month has more than 500 transactions; some excluded rows show n/a for their amount.")
    show_xray(connection, data)
    show_what_if(connection, month)
    show_guess(connection, month)
    show_wrapped_cards(connection, month)
    show_awards(connection, month)
    show_trends(connection, month)


def show_what_if(connection: sqlite3.Connection, month: str) -> None:
    """CMP-1119-D2-03 (ticket 10): "What if I bought k fewer a week?" for one merchant or category.

    Uses the overview's month. Every number and sentence comes from compass.scenarios.what_if
    (exact integer cents); this function only collects inputs and displays the result.
    Inputs are hypothetical and are never saved. Separate from the rent "What If?" below
    (its widgets use "scenario_*" keys; these use "whatif_*")."""
    start, end = overview.month_period(month)
    rows = analytics.ledger(connection, start, end)
    label = overview.month_label(month)
    st.subheader("What If? fewer purchases")
    field = st.radio("Based on", list(scenarios.WHAT_IF_FIELDS), key="whatif_field",
                     horizontal=True, format_func=str.capitalize)
    options = scenarios.what_if_options(rows, field)
    if not options:
        st.info(f"No purchases in {label}, so there's nothing to base a what-if on.")
        return
    if st.session_state.get("whatif_entity") not in options:
        st.session_state["whatif_entity"] = options[0]
    entity = st.selectbox(field.capitalize(), options, key="whatif_entity")
    columns = st.columns(2)
    k = columns[0].number_input("Fewer purchases per week", min_value=scenarios.K_MIN, max_value=scenarios.K_MAX,
                                value=2, step=1, key="whatif_k",
                                help="A negative number means more purchases (extra spending).")
    weeks = columns[1].number_input("For how many weeks", min_value=scenarios.WEEKS_MIN,
                                    max_value=scenarios.WEEKS_MAX, value=4, step=1, key="whatif_weeks")
    try:
        result = scenarios.what_if(rows, entity_field=field, entity=entity, k=int(k), weeks=int(weeks))
    except ValueError as error:
        st.error(f"{error}. Nothing was calculated.")
        return
    if result["status"] == "no_data":
        st.info(f"No {entity} purchases in {label}, so there's nothing to base this on.")
        return
    st.metric(scenarios.what_if_label(result), scenarios.what_if_amount_text(result),
              help=f"{result['k']} × {overview.money_text(result['average_cents'])} × {result['weeks']} weeks, exact to the cent.")
    st.caption(scenarios.what_if_basis_text(result) + f" Purchases from {label}.")
    st.markdown("\n".join(f"- {line}" for line in result["assumptions"]))
    st.caption(result["disclaimer"])
    by_id = {row.id: row for row in rows}
    with st.expander(f"Purchases used ({result['based_on']})"):
        st.dataframe([{"Date": by_id[i].posted_date, "Merchant": by_id[i].merchant,
                       "Category": by_id[i].category, "Amount": overview.money_text(-by_id[i].amount_cents),
                       "ID": i} for i in result["evidence_ids"]], hide_index=True)
        # CMP-1121-D2-01 (ticket 15): the same count rule as the Wrapped cards' X-Ray.
        st.caption(xray.check_rows("count", [by_id[i] for i in result["evidence_ids"]],
                                   result["based_on"], {field: entity})["text"])


REVEAL_DELAY_SECONDS = 0.03   # 20 frames x 0.03 s = 0.6 s; display timing only, never money


def _reset_guess() -> None:
    """'Play again': clear the reveal and the text box (allowed here because it runs as a callback)."""
    st.session_state.pop("guess_result", None)
    st.session_state["guess_text"] = ""


def show_guess(connection: sqlite3.Connection, month: str) -> None:
    """CMP-1119-D2-02 (ticket 11): Guess the Damage. The user guesses what the month (or one
    category) cost, then an animated count-up reveals the exact amount and how far off they were.

    Every number and sentence comes from compass.scenarios (exact integer cents); this function
    only collects the guess and displays the result. Guesses are never saved to the database.
    Only a FULL month is offered; missing, partial, no-coverage and net-refund months say why not.
    Widgets use "guess_*" keys; st.session_state["no_animation"] = True skips the count-up (tests)."""
    st.subheader("Guess the Damage")
    scope = st.radio("Guess", list(scenarios.GUESS_SCOPES), key="guess_scope", horizontal=True,
                     format_func={"month": "Whole month", "category": "One category"}.get)
    category = None
    start, end = overview.month_period(month)
    rows = analytics.ledger(connection, start, end)
    if scope == "category":
        options = scenarios.guess_categories(rows)
        if not options:
            st.info(f"No spending categories in {overview.month_label(month)}, so there's nothing to guess.")
            return
        if st.session_state.get("guess_category") not in options:
            st.session_state["guess_category"] = options[0]
        category = st.selectbox("Category", options, key="guess_category")
    target = scenarios.guess_target(connection, month, category)
    if target["status"] != "ok":
        st.info(scenarios.not_offered_text(target))
        return

    # A reveal belongs to one game: a new month/category, or changed data (a correction moved the
    # actual), drops the old reveal instead of showing a stale number.
    game = [month, category, target["actual_cents"]]
    if st.session_state.get("guess_game") != game:
        st.session_state["guess_game"] = game
        st.session_state.pop("guess_result", None)

    with st.form("guess_form"):
        text = st.text_input(scenarios.guess_question(target), placeholder="$0.00", key="guess_text")
        submitted = st.form_submit_button("Reveal")
    animate = False
    if submitted:
        try:
            result = scenarios.play_guess(target, text)
        except ValueError as error:
            st.session_state.pop("guess_result", None)
            st.warning(str(error))
            return
        st.session_state["guess_result"] = result
        animate = not st.session_state.get("no_animation", False)
    else:
        result = st.session_state.get("guess_result")
        if result is None:
            st.caption("The amount stays hidden until you reveal it.")
            return

    box = st.empty()
    if animate:
        for value in scenarios.reveal_steps(result["actual_cents"]):
            box.metric("You spent", overview.money_text(value))
            time.sleep(REVEAL_DELAY_SECONDS)
    box.metric("You spent", overview.money_text(result["actual_cents"]))   # final frame: always exact
    st.markdown(f"**{scenarios.guess_verdict_text(result)}**")
    st.write(scenarios.guess_direction_text(result))
    st.caption(scenarios.guess_basis_text(result))
    by_id = {row.id: row for row in rows}
    with st.expander(f"See the receipts ({len(result['evidence_ids'])})"):
        st.dataframe([{"Date": by_id[i].posted_date, "Merchant": by_id[i].merchant,
                       "Category": by_id[i].category, "Type": by_id[i].kind,
                       "Spending effect": overview.money_text(-by_id[i].amount_cents), "ID": i}
                      for i in result["evidence_ids"]], hide_index=True)
        st.caption(f"These rows add up to {overview.money_text(result['actual_cents'])} "
                   "(purchases minus refunds). Transfers, income and unknown rows are not spending.")
        # CMP-1121-D2-01 (ticket 15): the same money rule as the Wrapped cards' X-Ray.
        st.caption(xray.check_rows("money", [by_id[i] for i in result["evidence_ids"]],
                                   result["actual_cents"],
                                   {"category": category} if category else None)["text"])
    st.button("Play again", key="guess_reset", on_click=_reset_guess)


def show_awards(connection: sqlite3.Connection, month: str) -> None:
    """CMP-1119-D2-04 (ticket 12): Money Awards. Up to four award cards for the month, each picked
    by a fixed rule, backed by a named metric, and with its source transactions one click away.

    Every winner, number and sentence comes from compass.awards (deterministic, integer cents);
    this function only displays them. Only a FULL month gets awards.
    CMP-1121-D2-01 (ticket 15): the cards are now shown from SAVED awards (saved on first view,
    like the Wrapped cards), and each "Show sources" is the X-Ray rebuilt from the stored evidence
    (compass.xray.explain). An award whose sources don't add up, or whose data changed, is hidden.
    Widgets and containers use "awards_*" keys."""
    st.subheader("Money Awards")
    run = awards.awards_for_month(connection, month)
    if run.status != awards.STATUS_OK:
        st.info(awards.not_offered_text(run))
        return
    saved = awards.saved_awards(connection, month)
    if not saved and run.picked:
        awards.save_awards(connection, run)
        saved = awards.saved_awards(connection, month)
    if not saved:
        st.info(awards.no_awards_text(run))
        return
    columns = st.columns(len(saved))
    hidden = 0
    for column, card in zip(columns, saved):
        result = xray.explain(connection, "insight", card["id"])
        with column.container(border=True, key=f"awards_card_{card['position']}"):
            st.caption(card["title"])
            if result["state"] == "ready":
                st.markdown(f"**{card['winner']}**")
                st.write(card["sentence"])
            else:
                hidden += 1
                st.warning(result["hidden_text"])
            with st.expander(f"Show sources ({len(card['evidence_ids'])})",
                             key=f"awards_sources_{card['position']}"):
                render_card_xray(result)
                if result["state"] == "ready":
                    st.caption(awards.sources_text(awards.award_from_payload(card),
                                                   xray_ledger_rows(result)))
    if hidden and st.button("Regenerate awards", key=f"awards_regenerate_{month}"):
        awards.save_awards(connection, run)     # run was just built from the current data
        st.rerun()


def xray_ledger_rows(result: dict) -> list[analytics.LedgerRow]:
    """The X-Ray's included rows as ledger rows (for ticket 12's sources sentence)."""
    seen: dict[str, analytics.LedgerRow] = {}
    for group in result["groups"]:
        for r in group["rows"]:
            seen.setdefault(r["id"], analytics.LedgerRow(r["id"], r["date"], r["type"], r["category"],
                                                         r["merchant"], r["amount_cents"]))
    return list(seen.values())


def show_wrapped_cards(connection: sqlite3.Connection, month: str) -> None:
    """CMP-1121-D2-01 (ticket 15): the six Wrapped metric cards (the Money Awards below are the
    seventh), each with a "Show sources" X-Ray rebuilt from its STORED evidence.

    Cards are saved the first time a full month is viewed (compass.wrapped.ensure_wrapped_cards);
    after that they are only read. Every card runs its reconciliation rule on every render: a card
    whose sources don't add up, or whose data changed since it was made, shows no headline
    ("These sources don't add up, so this card is hidden") until the user regenerates the cards.
    All numbers and words come from compass.wrapped / compass.xray; this function only displays.
    Containers use "wrapped_card_<key>" keys and expanders "wrapped_sources_<key>"."""
    st.subheader("Wrapped cards")
    run = wrapped.cards_for_month(connection, month)
    if run["status"] != "ok":
        st.info(run["text"])
        return
    saved = wrapped.ensure_wrapped_cards(connection, month)
    hidden = 0
    for card in saved:
        result = xray.explain(connection, "insight", card["id"])
        with st.container(border=True, key=f"wrapped_card_{card['key']}"):
            st.caption(card["title"])
            if result["state"] == "ready":
                st.markdown(f"**{card['headline_text']}**")
                st.write(card["sentence"])
            else:
                hidden += 1
                st.warning(result["hidden_text"])
            with st.expander("Show sources", key=f"wrapped_sources_{card['key']}"):
                render_card_xray(result)
    for item in run["not_offered"]:
        st.caption(f"{wrapped.CARD_TITLES[item['key']]}: not shown - "
                   f"{wrapped.NOT_OFFERED_REASONS[item['reason']]}.")
    st.session_state["wrapped_hidden_count"] = hidden
    if hidden and st.button("Regenerate cards", key=f"wrapped_regenerate_{month}"):
        wrapped.save_wrapped_cards(connection, month)
        st.rerun()


def show_trends(connection: sqlite3.Connection, month: str) -> None:
    """CMP-1121-D2-02 (ticket 16): monthly spending trend and the month's cumulative line.

    Every number, sentence and chart setting comes from compass.trends: totals from ticket 6's
    period values (a missing month is a gap, never $0), a zero-based y-axis, partial months
    dashed and left out of the slope, and sentences that passed the claims verifier.
    This function only displays. Keys: trends_monthly, trends_cumulative, trends_*_table."""
    st.subheader("Spending trends")
    data = trends.build_trends(connection, month, trends.DEFAULT_MONTHS)
    with st.container(border=True, key="trends_monthly"):
        st.altair_chart(trends.trend_chart(data["series"]), width="stretch")
        for sentence in data["sentences"]:
            st.markdown(sentence)
        with st.expander("Show as table", key="trends_monthly_table"):
            st.dataframe(trends.trend_table(data), hide_index=True)
    cum = data["cumulative"]
    with st.container(border=True, key="trends_cumulative"):
        if cum["state"] == "hidden":
            st.warning(" ".join(data["cumulative_sentences"]) or "This chart is hidden.")
            return
        if cum["state"] == "ready":
            st.altair_chart(trends.cumulative_chart(cum), width="stretch")
        for sentence in data["cumulative_sentences"]:
            st.markdown(sentence)
        if cum["state"] == "ready":
            st.caption(trends.excluded_line(cum))
            with st.expander("Show as table", key="trends_cumulative_table"):
                st.dataframe(trends.cumulative_table(cum), hide_index=True)


def render_card_xray(result: dict) -> None:
    """One card's X-Ray: labelled row groups, what was left out (in words), corrections, the check."""
    st.caption(f"How it's worked out: {result['metric']['definition']}.")
    for group in result["groups"]:
        if len(result["groups"]) > 1:
            st.markdown(f"**{group['label']}** = {group['total_text']}")
        st.dataframe(xray.card_table(group), hide_index=True)
    lines = xray.card_excluded_lines(result)
    st.caption("Left out: " + ("; ".join(lines) if lines else "None"))
    if result["corrections"]:
        st.caption("Changed by you: " + ", ".join(result["corrections"]))
    if result["check"] is not None:
        st.caption(result["check"]["text"])


def show_xray(connection: sqlite3.Connection, data: dict) -> None:
    """CMP-1114-D2-02: Financial X-Ray. Pick any amount on the card and see exactly which
    transactions make it up, what was left out and why, and the data coverage.
    All numbers and checks come from compass.xray; this function only displays them.
    PLACEHOLDER (Dev 4 Q1-Q4): bordered container under the card; Dev 4 decides dialog vs
    container, panel style, error look and stale banner."""
    targets = {t["key"]: t for t in xray.overview_targets(data)}
    if not targets:
        return
    st.markdown("**Financial X-Ray** · check where any amount comes from")
    key = st.selectbox("Inspect an amount", list(targets), key=f"xray_target_{data['month']}",
                       format_func=lambda k: f"{targets[k]['label']}: {overview.money_text(targets[k]['headline_cents'])}")
    page = st.session_state.get(f"xray_page_{data['month']}_{key}", 1)
    result = xray.build_xray(connection, targets[key], page=page)
    with st.container(border=True):
        render_xray(result, f"{data['month']}_{key}")


def render_xray(result: dict, state_key: str) -> None:
    """One X-Ray panel. Error and stale states never show rows or a total."""
    st.markdown(f"**{result['label']} — {result['headline_text']}**")
    if result["state"] == "no_data":
        st.info("Nothing to break down: no transactions were recorded for this amount. Missing data is not counted as zero.")
        return
    if result["state"] == "error":
        st.error(f"This breakdown can't be shown. {result['error']['message']}")
        st.caption(f"Error code: {result['error']['error']}")
        return
    if result["state"] == "stale":
        st.warning("Your data changed since this amount was calculated (" + "; ".join(
            f"{row['id']} {row['why']}" for row in result["changed_rows"]) + "). Its breakdown is not shown.")
        # PLACEHOLDER (Dev 1 Q7): stale amounts are blocked (not shown with a warning).
        if st.button("Recompute", key=f"xray_recompute_{state_key}"):
            st.rerun()
        return
    st.markdown(f"Included ({result['included_count']})")
    st.dataframe(xray.included_table(result), hide_index=True)
    pages = result["page"]["pages"]
    if pages > 1:
        st.number_input(f"Page (of {pages}, {result['page']['page_size']} rows each)", min_value=1,
                        max_value=pages, step=1, key=f"xray_page_{state_key}")
    st.markdown(f"Excluded ({result['excluded_count']})")
    if result["excluded"]:
        st.dataframe(xray.excluded_table(result), hide_index=True)
    else:
        st.caption("None")
    coverage = result["coverage"]
    count = len(coverage["accounts"])
    st.caption(f"Coverage: {coverage['text']} · {count} account" + ("" if count == 1 else "s")
               + ("" if coverage["status"] == "complete" else " · partial or unverified period"))
    st.success("✓ " + result["reconciliation"]["text"])


def show_overview_coverage(data: dict) -> None:
    """Coverage is always visible on the card (never only in a tooltip)."""
    coverage = data["coverage"]
    count = len(coverage["accounts"])
    accounts = f"{count} account" + ("" if count == 1 else "s")
    if coverage["status"] == "complete":
        st.caption(f"{data['period']['label']} · Data: {coverage['text']} · {accounts}")
    elif coverage["status"] == "partial":
        st.caption(f"{coverage['text']} · {accounts}")
        st.warning(f"Partial period: data covers only {coverage['text']} ({accounts}). Totals include recorded transactions only; missing days are not counted as zero spending.")
    else:
        st.warning(f"{data['period']['label']} · Data: {coverage['text']} · {accounts}. Statement coverage is not recorded for this month, so it may be incomplete.")


def show_overview_error(error: dict, month: str) -> None:
    """Error state: the tool/reconciliation envelope as a message. No partial numbers are shown."""
    st.error(f"Couldn't load spending for {overview.month_label(month)}. {error['message']} No overview numbers are shown.")
    st.caption(f"Error code: {error['error']}" + (f" · tool: {error['tool']}" if error.get("tool") else ""))


def show_snapshot(connection: sqlite3.Connection) -> None:
    transactions = db.list_transactions(connection)
    if not transactions:
        st.info("No transactions imported yet. Load the fictional checking statement or import a supported CSV to see a snapshot.")
        return
    imports = {record["id"]: record for record in db.list_imports(connection)}
    months = sorted({row.posted_date[:7] for row in transactions})
    if st.session_state.get("summary_month") not in months:
        st.session_state["summary_month"] = "2026-05" if "2026-05" in months else months[-1]
    st.subheader("Monthly snapshot")
    month = st.selectbox("Statement month", months, key="summary_month")
    summary = analytics.summarize_month(transactions, month)
    totals = summary.totals
    columns = st.columns(3)
    columns[0].metric("Verified income", format_money(totals.income_cents))
    columns[1].metric("Net expenses", format_money(totals.net_expenses_cents))
    columns[2].metric("Verified surplus", format_money(totals.surplus_cents))
    dates = sorted(row.posted_date for row in summary.rows)
    st.warning(f"Activity dates: {dates[0]} through {dates[-1]}. Full statement coverage is unverified; this month may be incomplete. Import any missing statements before relying on this snapshot.")
    st.caption("Verified means classified, not reconciled to a bank balance. Surplus is not available cash.")
    show_quality(summary)
    unknown = [row for row in summary.excluded_rows if row.effective_type == TransactionType.UNKNOWN]
    if unknown:
        st.warning(f"{len(unknown)} unresolved transaction(s): {format_money(sum(abs(row.amount_cents) for row in unknown))} absolute value excluded from verified totals.")
    transfers = [row for row in summary.excluded_rows if row.effective_type == TransactionType.TRANSFER]
    if transfers:
        evidence = analytics.reconcile_transfers(transfers)
        st.info(f"{len(transfers)} transfer transaction(s) excluded from income and expenses. Transfer net: {format_money(totals.transfer_net_cents)}. Unique cross-account pairs supported by imported rows: {len(evidence.pairs)}.")
        if evidence.unmatched:
            st.warning(f"{len(evidence.unmatched)} transfer row(s) have missing or ambiguous matching evidence. They remain excluded; zero net does not establish reconciliation.")
    with st.expander("Income calculation and source rows"):
        st.write(f"Sum of {len(summary.income_rows)} classified income transaction(s) = {format_money(totals.income_cents)}.")
        st.dataframe(evidence_rows(summary.income_rows, imports), hide_index=True)
    with st.expander("Net expense calculation and source rows"):
        expenses = sum(-row.amount_cents for row in summary.expense_rows if row.effective_type == TransactionType.EXPENSE)
        refunds = sum(row.amount_cents for row in summary.expense_rows if row.effective_type == TransactionType.REFUND)
        st.write(f"{format_money(expenses)} expenses − {format_money(refunds)} refunds = {format_money(totals.net_expenses_cents)} net expenses.")
        st.dataframe(evidence_rows(summary.expense_rows, imports), hide_index=True)
    with st.expander("Surplus calculation and source rows"):
        st.write(f"{format_money(totals.income_cents)} income − {format_money(totals.net_expenses_cents)} net expenses = {format_money(totals.surplus_cents)} surplus.")
        st.dataframe(evidence_rows(summary.surplus_rows, imports), hide_index=True)
    if summary.excluded_rows:
        with st.expander("Excluded transfers and unresolved source rows"):
            st.dataframe(evidence_rows(summary.excluded_rows, imports), hide_index=True)
    st.subheader("Selected month's transactions")
    st.dataframe(evidence_rows(summary.rows, imports), hide_index=True)
    st.subheader("Net spending by category")
    st.dataframe([{"Category": category, "Net spending": format_money(amount)} for category, amount in summary.category_totals.items()], hide_index=True)
    show_review(connection, summary)
    with st.expander("Inspect original row and classification rule"):
        by_id = {row.id: row for row in summary.rows}
        selected_id = st.selectbox("Source transaction", list(by_id), format_func=lambda identity: f"{by_id[identity].posted_date} · {by_id[identity].description} · {by_id[identity].source_transaction_id or by_id[identity].source_row_number}", key=f"source_row_{month}")
        selected = by_id[selected_id]
        st.caption("Original field names and signs are preserved below. Table amounts use normalized positive inflows and negative outflows.")
        st.json(selected.original_row)
        st.write("Predicted classification: " + selected.predicted_type.value + " / " + selected.predicted_category)
        st.write("Rule: " + classification.classify(selected.description, selected.amount_cents).explanation)
        st.caption(f"Stable local record ID: {selected.id}; account identity: {selected.account_id}.")
    show_questions(transactions, imports, month)
    show_scenarios(transactions, imports, month)


def show_scenarios(transactions, imports: dict, selected_month: str) -> None:
    st.divider()
    st.subheader("What If?")
    months = sorted({row.posted_date[:7] for row in transactions})
    if st.session_state.get("scenario_month") not in months:
        st.session_state["scenario_month"] = selected_month
    month = st.selectbox("Scenario baseline month", months, key="scenario_month")
    summary = analytics.summarize_month(transactions, month)
    totals = summary.totals
    st.caption("The scenario month can differ from the snapshot month. Baseline values use current effective classifications across all imported accounts; hypothetical inputs never edit transactions.")
    columns = st.columns(3)
    columns[0].metric("Scenario baseline income", format_money(totals.income_cents))
    columns[1].metric("Scenario baseline net expenses", format_money(totals.net_expenses_cents))
    columns[2].metric("Scenario baseline surplus", format_money(totals.surplus_cents))
    st.write(f"Baseline surplus = {format_money(totals.income_cents)} classified income − {format_money(totals.net_expenses_cents)} net expenses = {format_money(totals.surplus_cents)}.")
    with st.expander("Scenario baseline source rows"):
        st.dataframe(evidence_rows(summary.rows, imports), hide_index=True)
    st.warning("Statement coverage is unverified; this baseline month may be incomplete or atypical. Classified totals are not bank-balance reconciled. This is an illustrative scenario, not financial advice.")
    show_quality(summary)
    quality = analytics.data_quality(summary)
    if quality.unknown_absolute_cents:
        st.warning(f"Baseline excludes {format_money(quality.unknown_absolute_cents)} of unresolved activity, including {format_money(quality.unknown_outflow_cents)} outflows. Resolve missing classifications before relying on this scenario.")
    rent = scenarios.identify_rent(summary.rows)
    existing_rent = rent.existing_rent_cents
    with st.expander("Historical rent evidence"):
        st.caption("Only effective expense rows categorized Rent or Housing/Rent, or Housing with the word rent in the description, qualify. Other Housing spending and refunds are not treated as rent. Multiple charges require confirmation.")
        st.dataframe(evidence_rows(rent.candidates, imports), hide_index=True)
    mode = st.selectbox("Rent mode", ["replace", "additional"], index=None,
                        placeholder="Choose replace or additional", key="scenario_mode")
    if mode == "additional":
        st.info("Additional rent is added in full. Any historical rent remains in baseline expenses; both costs count.")
    manual = False
    if mode == "replace":
        if existing_rent is not None:
            st.write(f"Identified existing rent already in baseline expenses: {format_money(existing_rent)}.")
            manual = st.checkbox("Confirm a different existing rent amount", key="scenario_manual_rent")
        else:
            manual = True
            st.warning(f"Existing rent is unresolved: {len(rent.candidates)} identifiable rent charges. Review the evidence and confirm the rent expense already included in this baseline. No definitive replacement result is available until confirmed.")
    new_rent_text = st.text_input("Proposed monthly rent", value="1500.00", max_chars=64, key="scenario_new_rent")
    spending_text = st.text_input("Added monthly spending", value="0.00", max_chars=64, key="scenario_added_spending")
    income_text = st.text_input("Monthly income adjustment (signed)", value="0.00", max_chars=64, key="scenario_income_adjustment")
    st.caption("Use plain dollar decimals with at most two decimal places, such as 1500.00 or -25.50. Proposed rent and added spending must be nonnegative. Inputs recalculate immediately.")
    confirmed = True
    if manual:
        manual_text = st.text_input("Existing rent already included in baseline", max_chars=64, key=f"scenario_existing_{month}")
        # Confirmation expires whenever baseline records, labels or the entered amount change.
        context = repr((month, manual_text, [(row.id, row.amount_cents, row.effective_type.value,
                         row.effective_category, row.has_correction) for row in summary.rows]))
        signature = hashlib.sha256(context.encode()).hexdigest()
        confirmed = st.checkbox("I confirm this existing rent expense is already included in the selected baseline", key=f"scenario_confirm_{signature}")
    use_target = st.checkbox("Compare a monthly savings target", key="scenario_use_target")
    target_text = st.text_input("Monthly savings target", value="0.00", max_chars=64, key="scenario_target") if use_target else None
    use_start = st.checkbox("Show six months from a user-supplied starting balance", key="scenario_use_start")
    start_text = st.text_input("Starting balance (user supplied)", max_chars=64, key="scenario_start") if use_start else None
    if mode is None:
        st.info("Choose a rent mode to calculate a scenario.")
        return
    if manual and not confirmed:
        st.info("Confirm the existing rent before calculating a replacement result. Enter 0.00 only if you verified there is no rent expense in the baseline.")
        return
    try:
        if manual:
            existing_rent = parse_amount_cents(manual_text)
            if existing_rent > totals.net_expenses_cents + sum(
                    row.amount_cents for row in summary.expense_rows if row.effective_type == TransactionType.REFUND):
                raise ValueError("Confirmed rent cannot exceed all expense outflows already in this baseline.")
        inputs = scenarios.ScenarioInputs(
            baseline_surplus_cents=totals.surplus_cents,
            new_rent_cents=parse_amount_cents(new_rent_text), rent_mode=mode,
            existing_rent_cents=existing_rent,
            added_spending_cents=parse_amount_cents(spending_text),
            income_adjustment_cents=parse_amount_cents(income_text),
            savings_target_cents=parse_amount_cents(target_text) if target_text is not None else None,
            starting_balance_cents=parse_amount_cents(start_text) if start_text is not None else None,
        )
        result = scenarios.calculate_scenario(inputs)
    except ValueError as error:
        st.error("Scenario input: " + str(error))
        return
    st.write("Baseline rent: " + (format_money(existing_rent) if existing_rent is not None else "not uniquely identified; additional mode does not subtract existing rent") + (" (user confirmed)." if manual else " (source evidence)." if existing_rent is not None else "."))
    st.write(f"Rent mode: {mode}; proposed rent: {format_money(inputs.new_rent_cents)}.")
    if mode == "replace":
        st.write(f"Rent delta = {format_money(inputs.new_rent_cents)} − {format_money(existing_rent)} = {format_money(result.rent_delta_cents)}.")
    else:
        st.write(f"Rent delta = additional rent = {format_money(result.rent_delta_cents)}.")
    st.write(f"Income adjustment: {format_money(inputs.income_adjustment_cents)}; added monthly spending: {format_money(inputs.added_spending_cents)}.")
    st.write(f"Projected surplus = baseline surplus + income adjustment − added spending − rent delta = ({format_money(totals.surplus_cents)}) + ({format_money(inputs.income_adjustment_cents)}) − ({format_money(inputs.added_spending_cents)}) − ({format_money(result.rent_delta_cents)}) = {format_money(result.projected_surplus_cents)}.")
    st.metric("Projected monthly surplus", format_money(result.projected_surplus_cents))
    st.write(f"Difference from baseline = {format_money(result.projected_surplus_cents)} − ({format_money(totals.surplus_cents)}) = {format_money(result.difference_from_baseline_cents)}.")
    if result.projected_surplus_cents < 0:
        st.warning("Negative projected surplus: modeled monthly expenses exceed modeled income.")
    st.metric("Six-month static extrapolation", format_money(result.six_month_static_cents))
    st.write(f"6 × ({format_money(result.projected_surplus_cents)}) = {format_money(result.six_month_static_cents)}.")
    st.caption("Assumes identical income and expenses every month. This static extrapolation is not an account balance or a statistically validated forecast. It omits bill timing, moving costs, deposits, inflation, interest and income volatility. Surplus does not establish available cash.")
    if inputs.savings_target_cents is not None:
        st.write(f"Monthly savings target: {format_money(inputs.savings_target_cents)}; projected surplus minus target: {format_money(result.savings_target_gap_cents)}. Target {'met' if result.savings_target_gap_cents >= 0 else 'not met'} under these assumptions; this does not verify funds are available.")
    if result.cumulative_months:
        st.write(f"User-supplied starting balance: {format_money(inputs.starting_balance_cents)}. No starting balance was inferred from statement activity.")
        st.caption("Illustrative arithmetic only: user starting value + month number × projected surplus. These values are not verified bank balances or spendable-cash estimates.")
        st.dataframe([{"Month number": row.month_number,
                       "Cumulative change": format_money(row.cumulative_change_cents),
                       "User starting value + cumulative change": format_money(row.starting_value_plus_change_cents)}
                      for row in result.cumulative_months], hide_index=True)


def show_quality(summary: analytics.MonthSummary) -> None:
    quality = analytics.data_quality(summary)
    st.write(f"Classification review: {quality.reviewed_rows} reviewed rows / {quality.unreviewed_rows} unreviewed rows. Reviewed means a saved type/category override; restoring the rule marks the row unreviewed.")
    st.caption(f"Unresolved value: {format_money(quality.unknown_absolute_cents)} absolute; {format_money(quality.unknown_outflow_cents)} outflows and {format_money(quality.unknown_inflow_cents)} inflows. Covered activity: {quality.covered_start} through {quality.covered_end}.")


def show_questions(transactions, imports: dict, selected_month: str) -> None:
    st.divider()
    st.subheader("Ask Compass")
    st.caption("Ask one question for one imported month. Without a month, the selected snapshot month is used. All imported accounts are included. Answers recalculate from current classifications on every rerun.")
    with st.expander("Supported questions"):
        for example in questions.EXAMPLES:
            st.write(example)
        st.caption("Use exact categories from the table. Largest expenses defaults to 5, accepts 1–20, and ranks expense outflows without refunds.")
    with st.expander("Optional local Ollama routing"):
        enabled = st.checkbox("Use local Ollama intent routing", key="ollama_enabled")
        model = st.text_input("Installed local model name", max_chars=120, key="ollama_model")
        confirmed = st.checkbox("I disabled cloud features in the local Ollama server", key="ollama_local_only")
        st.caption("Set OLLAMA_NO_CLOUD=1 for the Ollama server and restart it before enabling. Requests use only 127.0.0.1:11434; remote models are rejected. Only the question and validated intent are sent. The model does no arithmetic. Unsupported questions still require clarification; failures fall back within a 4-second routing deadline.")
    st.selectbox("Chat tone", ["Neutral", "Warm", "Direct", "Roast"], key="ask_tone")
    with st.form("ask_compass"):
        question = st.text_input("Your question", max_chars=500, key="ask_input")
        submitted = st.form_submit_button("Ask Compass")
    if submitted:
        # Persist the question, never a cached monetary answer or a model result.
        st.session_state["asked_question"] = question
        # Ticket 14: model prose from an earlier turn must never be checked against this turn.
        st.session_state.pop("assistant_answer_text", None)
        try:
            with st.spinner("Validating the question and checking local evidence…"):
                _, status = ollama.route(question, transactions, selected_month, model=model,
                                         enabled=enabled, local_only_confirmed=confirmed)
            st.session_state["routing_status"] = status
            st.session_state.pop("chat_safety_state", None)
        except Exception as error:
            state = chat_safety.classify_error(error)
            st.session_state["chat_safety_state"] = state.code
            st.session_state["routing_status"] = "Safe refusal: no tool executed"
    if "asked_question" not in st.session_state:
        return
    st.write("Question: " + st.session_state["asked_question"])
    safety_code = st.session_state.get("chat_safety_state")
    if safety_code:
        state = chat_safety.STATES[safety_code]
        (st.info if state.code == "uncertain" else st.warning)(f"{state.title}: {state.message}")
        if state.retryable:
            st.caption("Your question remains above and no monetary result was cached.")
        return
    try:
        request = questions.parse_question(st.session_state["asked_question"], transactions, selected_month)
        answer = questions.execute(transactions, request)
    except Exception as error:
        state = chat_safety.classify_error(error)
        st.warning(f"{state.title}: {state.message}")
        st.info("Examples: " + " · ".join(questions.EXAMPLES))
        return
    routing_status = st.session_state.get("routing_status", "Deterministic routing")
    if routing_status == "Deterministic routing":
        routing_status = "Local AI router off; deterministic routing"
    st.caption(routing_status + "; current filters independently validated on this rerun.")
    st.metric("Ask Compass result", format_money(answer.amount_cents))
    tone_copy = {
        "Neutral": "Here’s what the selected source rows show.",
        "Warm": "Here’s what the selected source rows show — gently and clearly.",
        "Direct": "Here’s the verified result from the selected source rows.",
        "Roast": "Here’s the verified result; the receipts are doing the talking.",
    }
    # Ticket 14 (CMP-1121-D2-03): all assistant prose goes through the claim verifier.
    # "assistant_answer_text" is where model-written wording for this turn goes (Dev 4's local
    # narration, recorded answers in tests); without it the deterministic sentence is used.
    # Only verified.display_text is ever shown - a blocked answer shows the safe fallback.
    model_text = st.session_state.get("assistant_answer_text")
    if model_text is None:
        model_text = tone_copy[st.session_state.get("ask_tone", "Neutral")] + " " + questions.answer_sentence(answer)
    verified = questions.display_text(model_text, [questions.answer_tool_output(answer)], f"{request.tool}:{request.month}")
    if verified.ok:
        st.caption(verified.display_text)
    else:
        st.session_state["blocked_claim_count"] = st.session_state.get("blocked_claim_count", 0) + 1
        st.warning(verified.display_text)
        st.caption("Sources: see 'Answer evidence - included source rows' below.")
    filters = f"Tool: {request.tool}; month: {request.month}; accounts: all imported accounts"
    if request.category is not None:
        filters += f"; category: {request.category}"
    if request.tool == "get_largest_expenses":
        filters += f"; requested count: {request.limit}; returned: {len(answer.included_rows)}; ties: amount, date, local record ID"
    st.write(filters)
    st.write(f"Query period (inclusive): {answer.start_date} through {answer.end_date}. Covered activity: {answer.covered_start} through {answer.covered_end}.")
    st.write(f"{answer.formula} = {format_money(answer.amount_cents)}. Included rows: {len(answer.included_rows)}.")
    st.warning("Full statement coverage is unverified; this month may be incomplete. Classified totals are not bank-balance reconciled. Surplus is not available cash.")
    show_quality(analytics.summarize_month(transactions, request.month))
    with st.expander("Answer evidence — included source rows", expanded=True):
        st.dataframe(evidence_rows(answer.included_rows, imports), hide_index=True)
    with st.expander("Answer evidence — month-wide excluded transfers and unknowns"):
        st.caption("These month-wide exclusions are separate from category/count filters. Unknowns never enter verified totals; transfers never enter income or expenses.")
        st.dataframe(evidence_rows(answer.excluded_rows, imports), hide_index=True)


def show_review(connection: sqlite3.Connection, summary: analytics.MonthSummary) -> None:
    with st.expander("Review and correct classifications"):
        st.caption("Only type/category overrides are editable. Original source values and rule predictions remain unchanged. Review is not bank-balance reconciliation.")
        st.write(f"Rows with saved overrides: {sum(row.has_correction for row in summary.rows)} / {len(summary.rows)}")
        only_unknown = st.checkbox("Only unresolved transactions", key="review_only_unknown")
        rows = [row for row in summary.rows if not only_unknown or row.effective_type == TransactionType.UNKNOWN]
        if not rows:
            st.info("No unresolved transactions in this month." if only_unknown else "No transactions to review.")
            return
        by_id = {row.id: row for row in rows}
        key = f"review_row_{summary.month}"
        if st.session_state.get(key) not in by_id:
            st.session_state[key] = next(iter(by_id))
        identity = st.selectbox("Transaction to review", list(by_id), format_func=lambda value: f"{by_id[value].posted_date} · {by_id[value].description} · {by_id[value].source_transaction_id or by_id[value].source_row_number}", key=key)
        row = by_id[identity]
        revision_key = f"review_revision_{identity}"
        revision = st.session_state.get(revision_key, 0)
        st.write(f"Normalized amount: {format_money(row.amount_cents)}; predicted {row.predicted_type.value} / {row.predicted_category}.")
        with st.form(f"review_form_{identity}_{revision}"):
            kind = st.selectbox("Effective transaction type", classification.TRANSACTION_TYPES, index=classification.TRANSACTION_TYPES.index(row.effective_type.value), key=f"edit_type_{identity}_{revision}")
            category = st.text_input("Effective category", value=row.effective_category, max_chars=80, key=f"edit_category_{identity}_{revision}")
            save = st.form_submit_button("Save classification")
            restore = st.form_submit_button("Restore rule classification")
        if save or restore:
            try:
                if restore:
                    db.restore_classification(connection, identity)
                else:
                    db.correct_classification(connection, identity, kind, category)
            except ValueError as error:
                st.error(str(error))
            except sqlite3.Error:
                st.error("The classification could not be saved. Check local storage; prior values were preserved.")
            else:
                st.session_state[revision_key] = revision + 1
                st.session_state["review_notice"] = "Classification saved; all snapshots and category totals recalculated. Original source data is unchanged."
                st.rerun()


def mapping_controls(upload) -> tuple[ColumnMapping | None, bool, str]:
    custom = st.checkbox("Map a different CSV layout", key="use_column_mapping")
    if not custom:
        return None, True, "canonical"
    if upload is None:
        st.info("Choose a CSV before configuring its columns.")
        return None, False, "no-file"
    try:
        headers = importer.read_headers(upload.getvalue())
    except ValueError as error:
        st.warning(str(error))
        return None, False, "invalid-file"
    token = hashlib.sha256(upload.getvalue()).hexdigest()
    with st.expander("Explicit column mapping", expanded=True):
        date_column = st.selectbox("Date column", headers, key=f"map_date_{token}")
        description_column = st.selectbox("Description column", headers, index=min(1, len(headers) - 1), key=f"map_description_{token}")
        account_column = st.selectbox("Account column", [None, *headers], format_func=lambda value: value or "Use one fixed account name", key=f"map_account_{token}")
        fixed_account = st.text_input("Fixed account name", key=f"map_fixed_{token}") if account_column is None else None
        source_column = st.selectbox("Transaction ID column", [None, *headers], format_func=lambda value: value or "No source transaction IDs", key=f"map_id_{token}")
        formats = {"%Y-%m-%d": "YYYY-MM-DD", "%m/%d/%Y": "MM/DD/YYYY", "%d/%m/%Y": "DD/MM/YYYY"}
        date_format = st.selectbox("Date format", list(formats), format_func=formats.get, key=f"map_format_{token}")
        modes = {"": "Choose an amount convention", "inflow_positive": "Signed amount: positive = inflow", "outflow_positive": "Signed amount: positive = outflow", "debit_credit": "Separate debit and credit columns (nonnegative)"}
        mode = st.selectbox("Amount convention", list(modes), format_func=modes.get, key=f"map_mode_{token}")
        if not mode:
            st.info("Explicitly choose debit/credit direction. Compass does not infer it.")
            return None, False, token
        amount = debit = credit = None
        if mode == "debit_credit":
            debit = st.selectbox("Debit column (money leaving)", headers, key=f"map_debit_{token}")
            credit = st.selectbox("Credit column (money entering)", headers, key=f"map_credit_{token}")
        else:
            amount = st.selectbox("Signed amount column", headers, key=f"map_amount_{token}")
        mapping = ColumnMapping(date_column=date_column, description_column=description_column,
                                account_column=account_column, fixed_account=fixed_account,
                                transaction_id_column=source_column, date_format=date_format,
                                amount_mode=mode, amount_column=amount, debit_column=debit, credit_column=credit)
        try:
            mapping.validate(headers)
        except ValueError as error:
            st.warning(str(error))
            return None, False, token
        signature = hashlib.sha256(mapping.to_json().encode()).hexdigest()
        confirmed = st.checkbox("I confirm this column mapping, date order, and amount direction", key=f"map_confirm_{token}_{signature}")
        return mapping, confirmed, token + signature


def main() -> None:
    st.set_page_config(page_title="Compass — local financial snapshot", page_icon="🧭", layout="wide")
    apply_application_styles()
    st.title("Compass Alpha 0.1")
    st.caption("Private, local-first financial assistant · Phase 5 release candidate")
    st.warning("All bundled demo statements are fictional. This experimental app is not financial advice.")
    st.caption("CSV files are processed locally and stored in SQLite. No cloud model or API key is required. Use fictional data while evaluating this experimental app.")
    database_path = Path(os.environ.get("COMPASS_DB_PATH", str(ROOT / ".local" / "compass.db")))
    try:
        with closing(db.connect(database_path)) as connection:
            show_privacy_controls(connection)
            st.subheader("Import a statement")
            if st.button("Load fictional checking statement", key="load_checking"):
                data = (ROOT / "fixtures" / importer.DEMO_STATEMENTS[0]).read_bytes()
                st.session_state["last_import_result"] = importer.import_statement(connection, data, importer.DEMO_STATEMENTS[0], source_namespace="fictional-demo")
            if st.button("Load fictional savings statement", key="load_savings"):
                data = (ROOT / "fixtures" / importer.DEMO_STATEMENTS[1]).read_bytes()
                st.session_state["last_import_result"] = importer.import_statement(connection, data, importer.DEMO_STATEMENTS[1], source_namespace="fictional-demo")
            # File selection must rerun immediately to enable the submit button.
            # Putting this uploader inside the form would keep it disabled.
            upload = st.file_uploader("Statement CSV (UTF-8; up to 5 MB)", type=["csv"], key=f"statement_upload_{st.session_state.get('upload_epoch', 0)}")
            mapping, ready, context = mapping_controls(upload)
            file_token = hashlib.sha256(upload.getvalue()).hexdigest() if upload is not None else "empty"
            with st.form("statement_upload"):
                namespace = st.text_input("Bank/source identity", value="my-bank", help="Use the same identity for statements from the same bank, and different identities for different banks with similarly named accounts.")
                st.caption("Required columns: " + ",".join(importer.REQUIRED_COLUMNS) + ". Dates: YYYY-MM-DD. Positive amounts are inflows; negative amounts are outflows.")
                confirm_distinct = st.checkbox("Keep flagged look-alike rows as distinct activity (only after source verification)", key=f"confirm_distinct_{file_token}_{context}")
                submitted = st.form_submit_button("Import CSV", disabled=upload is None or not ready)
            if submitted and upload is not None:
                st.session_state["last_import_result"] = importer.import_statement(connection, upload.getvalue(), upload.name, source_namespace=namespace, mapping=mapping, confirm_distinct=confirm_distinct)
            if "last_import_result" in st.session_state:
                show_import_report(st.session_state["last_import_result"])
            if "review_notice" in st.session_state:
                st.success(st.session_state.pop("review_notice"))
            show_overview(connection)
            show_snapshot(connection)
    except (OSError, ValueError, sqlite3.Error):
        st.error("Compass could not open or process the local statement workspace. Check database permissions and the fictional fixture files. No financial answer can be shown for a failed operation.")
        return
    with st.expander("Fictional demo fixture inventory"):
        try:
            st.table([importer.inspect_demo_statement(ROOT / "fixtures" / name) for name in importer.DEMO_STATEMENTS])
        except (OSError, ValueError):
            st.warning("A bundled fictional fixture could not be inspected; check the fixture audit.")
    with st.expander("Locked data contracts"):
        st.write("Positive signed amounts are inflows; negative amounts are outflows. Money is stored as integer cents and dates as ISO YYYY-MM-DD.")
        st.write("Transaction types: " + ", ".join(classification.TRANSACTION_TYPES) + ". Categories are separate from types; transfers and unknowns are excluded from verified totals.")
        st.write("Original amount, date, description, account, source IDs, row data, and import metadata are preserved. Classification changes are stored separately.")
    st.caption("What If? uses deterministic arithmetic and explicit assumptions. Evaluation files never supply the app's financial answers.")


def show_privacy_controls(connection: sqlite3.Connection) -> None:
    if "deletion_notice" in st.session_state:
        st.success(st.session_state.pop("deletion_notice"))
    with st.expander("Privacy and local data"):
        st.write("Imports and classification overrides are stored in the configured local SQLite database. Uploaded CSV copies are not saved to disk by Compass. Questions and scenario controls live in this browser session.")
        st.caption("Default operation uses no model or external financial API. Optional Ollama uses a loopback endpoint and requires cloud disabled in its server. Dependency installation/model downloads and GitHub Pages hosting have separate network boundaries. This prototype has no app authentication or encryption at rest; use a trusted local machine.")
        st.warning("Clear all local data permanently removes all imported records, source rows, import metadata and classification overrides in this configured database. It resets this session's uploads, questions and scenarios. Bundled fictional fixtures and original files elsewhere on your computer are kept. Other open sessions should be closed/reloaded; OS backups, snapshots and memory are outside this deletion guarantee.")
        confirmed = st.checkbox("I understand all imported Compass records will be deleted", key="delete_confirm")
        phrase = st.text_input("Type DELETE to confirm", key="delete_phrase", max_chars=6)
        if st.button("Clear all local data", key="clear_all_data", disabled=not confirmed or phrase != "DELETE"):
            try:
                db.clear_all_data(connection)
            except (ValueError, sqlite3.Error):
                st.error("Local records could not be cleared. Close other database operations and retry. Existing data was preserved.")
            else:
                epoch = st.session_state.get("upload_epoch", 0) + 1
                st.cache_data.clear()
                st.cache_resource.clear()
                for key in list(st.session_state):
                    del st.session_state[key]
                st.session_state["upload_epoch"] = epoch
                st.session_state["deletion_notice"] = "All imported local records were cleared. This session was reset; fictional fixtures remain available."
                st.rerun()


if __name__ == "__main__":
    main()
