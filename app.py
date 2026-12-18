"""Run from the repository root with: streamlit run app.py."""

import os
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import hashlib
import json

if sys.version_info < (3, 11):
    raise RuntimeError("Compass requires Python 3.11 or later.")

import streamlit as st

from compass import analytics, classification, db, grounding, importer, ollama, pig, questions, scenarios, slm_conversation, slm_runtime, ui_theme, wrapped_slm
from compass.contracts import Transaction, TransactionType, format_money, parse_amount_cents
from compass.charts import dollar_bars, guess_actual_chart
from compass.mapping import ColumnMapping
from OmApp.app import (
    show_awards as om_show_awards,
    show_guess as om_show_guess,
    show_overview as om_show_overview,
    show_trends as om_show_trends,
    show_what_if as om_show_what_if,
    show_wrapped_cards as om_show_wrapped_cards,
)

# Public compatibility name used by the overview AppTest harness and by
# downstream integrations that patch the active app renderer.
def show_overview(connection: sqlite3.Connection) -> None:
    """Active Gate 4 overview adapter, sourced from OmApp."""
    return om_show_overview(connection)


def show_overview_coverage(data: dict) -> None:
    from OmApp.app import show_overview_coverage as render_coverage
    return render_coverage(data)


def show_overview_error(error: dict, month: str) -> None:
    from OmApp.app import show_overview_error as render_error
    return render_error(error, month)

ROOT = Path(__file__).resolve().parent
FROZEN_ADAPTER_REVISION = ollama.FROZEN_ADAPTER_REVISION

def optional_ollama_identity() -> tuple[str, str]:
    data = json.loads((ROOT / "model/slm_runtime_manifest.json").read_text())
    ollama_data = data.get("ollama", {})
    return str(ollama_data.get("model_tag", "unconfigured")), str(ollama_data.get("digest", "unrecorded"))

def accessible_chart_rows(chart):
    # Accessibility contract examples retained for every chart surface:
    # st.dataframe(accessible_chart_rows(category_chart), hide_index=True)
    # st.dataframe(accessible_chart_rows(daily_chart), hide_index=True)
    return chart.accessible_rows

def show_story_transition(label: str, key: str) -> None:
    safe_label = label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    st.markdown(
        f'<div class="compass-story-transition" data-transition="{key}" aria-hidden="true">'
        f'<span></span><small>{safe_label}</small><span></span></div>', unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def load_local_conversation() -> slm_conversation.LocalSLMConversation:
    return slm_conversation.LocalSLMConversation.load()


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


def show_snapshot(connection: sqlite3.Connection, include_legacy_trend: bool = True,
                  include_legacy_charts: bool = True) -> None:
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
    category_chart = analytics.category_bar_chart(summary)
    if category_chart and include_legacy_charts:
        st.bar_chart([{"Category": row.label, "Dollars": row.value_cents / 100} for row in category_chart.rows],
                     x="Category", y="Dollars", horizontal=True, y_label="Dollars; zero baseline")
        st.caption(category_chart.accessible_label)
        st.caption(category_chart.description + (" Exclusions: " + "; ".join(category_chart.exclusions) + "." if category_chart.exclusions else ""))
        st.dataframe(accessible_chart_rows(category_chart), hide_index=True)
    daily_chart = analytics.daily_heatmap(summary)
    if daily_chart and include_legacy_charts:
        st.subheader("Daily spending · accessible detail")
        st.caption(daily_chart.description + (" Exclusions: " + "; ".join(daily_chart.exclusions) + "." if daily_chart.exclusions else ""))
        st.dataframe(accessible_chart_rows(daily_chart), hide_index=True)
    imported_months = sorted({row.posted_date[:7] for row in transactions})
    if include_legacy_trend and len(imported_months) > 1:
        slope = analytics.monthly_surplus_slope(transactions, imported_months[-6:])
        st.subheader("Monthly surplus comparison")
        st.line_chart([{"Month": row.label, "Classified surplus": row.value_cents / 100} for row in slope.rows],
                      x="Month", y="Classified surplus", y_label="Dollars; zero baseline")
        st.caption(slope.description + (" Exclusions: " + "; ".join(slope.exclusions) + "." if slope.exclusions else ""))
        st.dataframe(accessible_chart_rows(slope), hide_index=True)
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
    show_questions(transactions, imports, month, connection)
    show_scenarios(transactions, imports, month)


def show_wrapped(transactions, imports: dict, month: str) -> None:
    """Render the cross-dev story from current deterministic summaries and source rows."""
    summary = analytics.summarize_month(transactions, month)
    if not summary.rows:
        st.info("This month has no imported rows. No story totals are available.")
        return
    st.markdown(
        "<section class='wrapped-hero' aria-label='Money Wrapped story'>"
        "<div class='eyebrow'>Compass · Money Wrapped</div>"
        "<h2>Your month, in perspective</h2>"
        "<p>Seven inspectable cards, one deterministic financial story.</p></section>",
        unsafe_allow_html=True,
    )
    st.caption("Seven story cards use current local classifications. Coverage is unverified; totals are not reconciled to a bank balance or financial advice.")
    cards = ["Estimate", "Reveal", "Income sources", "Category award", "Largest expense", "Daily heatmap", "Coverage and narration"]
    card = st.radio("Story progression", cards, horizontal=True, key=f"wrapped_card_{month}")
    position = cards.index(card) + 1
    progress = "".join(f"<span class='{'active' if index < position else ''}'></span>" for index in range(len(cards)))
    st.markdown(f"<div class='wrapped-progress' role='progressbar' aria-label='Wrapped card {position} of 7'>{progress}</div><div class='wrapped-card-label'>Card {position} of 7 · {card}</div>", unsafe_allow_html=True)
    card_key = {"Estimate": "estimate", "Reveal": "reveal", "Income sources": "income_sources",
                "Category award": "category_award", "Largest expense": "largest_expense",
                "Daily heatmap": "daily_heatmap", "Coverage and narration": "coverage_narration"}[card]
    st.caption("Local SLM narration status: ready when the fine-tuned model is loaded; card facts and source rows remain deterministic.")
    if st.button("Generate local SLM narration", key=f"wrapped_slm_narrate_{month}_{card_key}"):
        try:
            conversation = load_local_conversation()
            wording = conversation.narrate(questions.Request("get_expenses", month),
                                            wrapped_slm.card_metadata(card_key, summary), "Clear")
            st.session_state[f"wrapped_narration_{month}"] = wording
            st.session_state[f"wrapped_narration_status_{month}"] = "Fine-tuned local SLM · structured card metadata"
        except (slm_conversation.SLMConversationError, ValueError) as error:
            st.session_state[f"wrapped_narration_{month}"] = None
            st.session_state[f"wrapped_narration_status_{month}"] = f"Degraded: narration rejected ({error})"
    if st.session_state.get(f"wrapped_narration_{month}"):
        st.markdown(f"<div class='wrapped-narration'>{st.session_state[f'wrapped_narration_{month}']}</div>", unsafe_allow_html=True)
        st.caption(st.session_state.get(f"wrapped_narration_status_{month}", "Local SLM narration"))
    if card == "Estimate":
        with st.form(f"wrapped_guess_{month}"):
            guess_text = st.text_input("Estimate classified net expenses ($)", key=f"wrapped_guess_input_{month}")
            submitted = st.form_submit_button("Save estimate and reveal")
        if submitted:
            try:
                st.session_state[f"wrapped_guess_cents_{month}"] = parse_amount_cents(guess_text)
                st.success("Estimate saved in this local session. Open the Reveal card to compare it with the calculation.")
            except ValueError as error:
                st.error("Estimate: " + str(error))
        st.caption("The estimate is held in this local Streamlit session and does not change the calculation. Use story navigation to skip it.")
    elif card == "Reveal":
        totals = summary.totals
        estimate = st.session_state.get(f"wrapped_guess_cents_{month}")
        st.metric("Classified income", format_money(totals.income_cents))
        st.metric("Classified net expenses", format_money(totals.net_expenses_cents))
        st.metric("Classified surplus", format_money(totals.surplus_cents))
        if estimate is not None:
            chart = guess_actual_chart(estimate, totals.net_expenses_cents)
            st.altair_chart(dollar_bars(chart, "Estimate vs actual"), width="stretch")
            st.dataframe([{"Value": row.label, "Amount": format_money(row.value_cents)} for row in chart.rows], hide_index=True)
        st.caption("Surplus describes classified imported activity, not an account balance or available cash.")
        with st.expander("Reveal source rows"):
            st.dataframe(evidence_rows((*summary.income_rows, *summary.expense_rows), imports), hide_index=True)
    elif card == "Income sources":
        if not summary.income_rows:
            st.info("No classified income is available for this month.")
        else:
            grouped = {}
            for row in summary.income_rows:
                grouped[row.description] = grouped.get(row.description, 0) + row.amount_cents
            st.dataframe([{"Source description": name, "Classified income": format_money(value)} for name, value in sorted(grouped.items())], hide_index=True)
        with st.expander("Income source rows"):
            st.dataframe(evidence_rows(summary.income_rows, imports), hide_index=True)
    elif card == "Category award":
        grouped = {}
        for row in summary.expense_rows:
            if row.effective_type in {TransactionType.EXPENSE, TransactionType.REFUND}:
                item = grouped.setdefault(row.effective_category, {"count": 0, "rows": []})
                item["count"] += 1
                item["rows"].append(row)
        if not grouped:
            st.info("No classified expense or refund rows are available for a category award.")
        else:
            winner = sorted(grouped.items(), key=lambda pair: (-pair[1]["count"], pair[0].casefold()))[0]
            st.subheader("Most active category")
            st.write(f"{winner[0]} · {winner[1]['count']} classified expense/refund rows")
            st.caption("This award ranks row count only; it is not a financial recommendation.")
            with st.expander("Award source rows"):
                st.dataframe(evidence_rows(winner[1]["rows"], imports), hide_index=True)
    elif card == "Largest expense":
        expenses = sorted((row for row in summary.expense_rows if row.effective_type == TransactionType.EXPENSE), key=lambda row: (row.amount_cents, row.posted_date, row.id))
        if expenses:
            row = expenses[0]
            st.metric("Largest classified expense outflow", format_money(-row.amount_cents), row.description)
            st.dataframe(evidence_rows([row], imports), hide_index=True)
        else:
            st.info("No classified expense outflows are available for this month.")
    elif card == "Daily heatmap":
        chart = analytics.daily_heatmap(summary)
        if chart:
            st.caption(chart.description + " Blank days mean no included source rows; statement coverage remains unverified.")
            st.dataframe([{"Activity date": row.label, "Daily net expenses": format_money(row.value_cents), "Source detail": row.detail} for row in chart.rows], hide_index=True)
        else:
            st.info("No classified expense or refund activity is available for this month.")
    else:
        st.write(f"{len(summary.rows)} imported rows in this month; {len(summary.excluded_rows)} excluded rows.")
        show_quality(summary)
        st.warning("Statement coverage is unverified. Transfers and unresolved rows remain excluded. This is not a bank-balance reconciliation or financial recommendation.")
        st.markdown("**Compass local-SLM narration**")
        if st.button("Get narration", key=f"wrapped_narration_button_{month}"):
            try:
                conversation = load_local_conversation()
                wording = conversation.narrate(
                    questions.Request("get_expenses", month),
                    {"rows": len(summary.rows), "excluded_rows": len(summary.excluded_rows)}, "Clear")
                st.session_state[f"wrapped_narration_{month}"] = wording
                st.session_state[f"wrapped_narration_status_{month}"] = "Fine-tuned local SLM"
            except (slm_conversation.SLMConversationError, ValueError, AttributeError) as error:
                st.session_state[f"wrapped_narration_{month}"] = None
                st.session_state[f"wrapped_narration_status_{month}"] = f"Degraded: local SLM unavailable ({error})"
        st.info(st.session_state.get(f"wrapped_narration_{month}", "This story reflects classified imported activity for the selected month."))
        st.caption("The local SLM receives structured card metadata only. Deterministic calculations and source rows remain authoritative.")
        st.caption("Narration status: " + st.session_state.get(f"wrapped_narration_status_{month}", "deterministic local fallback"))
        with st.expander("Inspect all source rows"):
            st.dataframe(evidence_rows(summary.rows, imports), hide_index=True)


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


def show_grounding(grounded: grounding.Grounding) -> None:
    """Render every state except source_backed (ticket 17). All copy comes from grounding.py."""
    if grounded.state == grounding.MISSING_COVERAGE:
        st.info(grounded.text)
    elif grounded.state == grounding.UNSUPPORTED_QUESTION:
        st.warning(grounded.text + (" " + grounded.detail if grounded.detail else ""))
        st.info("Try a supported question: " + " · ".join(grounded.examples))
    else:
        st.warning(" ".join((grounded.text, *grounded.facts)))


def show_claim_sources(grounded: grounding.Grounding, answer, imports: dict) -> None:
    """One Sources expander per distinct verified amount, listing exactly its rows."""
    shown = set()
    for located in grounded.claims:
        if located.claim.kind != "money" or located.claim.value in shown:
            continue
        shown.add(located.claim.value)
        rows = [row for row in answer.included_rows if row.id in set(located.evidence_ids)]
        with st.expander(f"Sources for {located.claim.text}"):
            st.dataframe(evidence_rows(rows, imports), hide_index=True)
            st.caption(f"These {len(rows)} source rows add up to {format_money(grounding.rows_total_cents(answer))}.")


def show_questions(transactions, imports: dict, selected_month: str,
                   connection: sqlite3.Connection | None = None) -> None:
    if st.session_state.get("pig_state") not in pig.STATES:
        st.session_state["pig_state"] = "idle"
    st.divider()
    st.subheader("Ask Compass")
    try:
        if os.environ.get("COMPASS_DISABLE_SLM") == "1":
            raise slm_conversation.SLMConversationError("SLM disabled for test/runtime isolation")
        local_conversation = load_local_conversation()
        slm_ready = True
        st.success(f"Local SLM conversation active · {local_conversation.adapter_revision}")
    except slm_conversation.SLMConversationError as error:
        local_conversation = None
        slm_ready = False
        st.warning(f"Local SLM degraded · normal model conversation unavailable: {error}")
        if st.button("Retry local SLM", key="retry_local_slm"):
            st.cache_resource.clear()
            st.session_state["slm_retry_requested"] = True
            st.rerun()
    st.caption("Ask one question for one imported month. Without a month, the selected snapshot month is used. All imported accounts are included. Answers recalculate from current classifications on every rerun.")
    tone = st.selectbox("Response tone", ["Warm", "Clear", "Direct"], key="ask_tone")
    with st.expander("Supported questions"):
        for example in questions.EXAMPLES:
            st.write(example)
        st.caption("Use exact categories from the table. Largest expenses defaults to 5, accepts 1–20, and ranks expense outflows without refunds.")
    ollama_mode = os.environ.get("COMPASS_ENABLE_OLLAMA") == "1"
    with st.expander("Optional Ollama developer mode"):
        st.caption("Ollama is disabled by default. Start Compass with COMPASS_ENABLE_OLLAMA=1 to enable this alternate local router.")
        if ollama_mode:
            tag, digest = optional_ollama_identity()
            st.info(f"Ollama alternate runtime · {tag} · digest {digest}")
        enabled = st.checkbox("Use Ollama intent routing", key="ollama_enabled", disabled=not ollama_mode)
        narration_enabled = st.checkbox("Use Ollama for non-numeric wording", key="ollama_narration_enabled", disabled=not ollama_mode)
        model = st.text_input("Installed local model name", max_chars=120, key="ollama_model")
        confirmed = st.checkbox("I disabled cloud features in the local Ollama server", key="ollama_local_only")
        release_enabled = enabled and ollama.release_adapter_is_frozen(model)
        routing_model = model if ollama.release_adapter_is_frozen(model) else ""
        st.caption("Set OLLAMA_NO_CLOUD=1 for the Ollama server and restart it before enabling. Requests use only 127.0.0.1:11434; remote models are rejected. Routing sends the question and validated intent. Narration sends only the validated tool name and selects an approved non-numeric line. The model does no arithmetic. Unsupported questions still require clarification; failures fall back within a 4-second deadline.")
    with st.form("ask_compass"):
        question = st.text_input("Your question", max_chars=500, key="ask_input")
        submitted = st.form_submit_button("Ask Compass")
    if submitted:
        # Persist the question, never a cached monetary answer or a model result.
        st.session_state["asked_question"] = question
        st.session_state.pop("assistant_answer_text", None)
        st.session_state.pop("blocked_claim_count", None)
        st.session_state.pop("adapter_narration", None)
        st.session_state["pig_state"] = pig.transition(st.session_state["pig_state"], "focus")
        st.session_state["pig_state"] = pig.transition(st.session_state["pig_state"], "submit")
        with st.status("Checking the local calculation route…", expanded=False) as progress:
            try:
                validated_request = questions.parse_question(question, transactions, selected_month)
                if local_conversation is not None:
                    try:
                        local_conversation.route(question, validated_request)
                        status = "Fine-tuned local SLM route validated"
                    except slm_conversation.SLMConversationError as error:
                        status = f"Degraded mode: local SLM response invalid ({error})"
                else:
                    status = "Degraded mode: local SLM unavailable; deterministic answer clearly labeled"
                if ollama_mode and enabled:
                    _, status = ollama.route(question, transactions, selected_month, model=routing_model,
                                             enabled=True, local_only_confirmed=confirmed)
                st.session_state["routing_status"] = status
                answer = questions.execute(transactions, validated_request)
                if local_conversation is not None:
                    local_conversation.handoff_tool_result(
                        validated_request,
                        {"amount_cents": answer.amount_cents, "formula": answer.formula,
                         "included_row_count": len(answer.included_rows)},
                        tuple(str(row.id) for row in answer.included_rows),
                    )
                summary = analytics.summarize_month(transactions, validated_request.month)
                st.session_state["pig_state"] = pig.transition(st.session_state["pig_state"], "success")
                # Imported activity has no verified full-statement coverage.
                if summary.rows:
                    st.session_state["pig_state"] = pig.transition(st.session_state["pig_state"], "partial")
                if narration_enabled and ollama_mode:
                    wording, narration_status = ollama.narrate(
                        validated_request, model=model, enabled=True,
                        local_only_confirmed=confirmed,
                    )
                    st.session_state["adapter_narration"] = (wording, narration_status)
                progress.update(label="Local route checked", state="complete")
            except ValueError:
                st.session_state["routing_status"] = "Clarification needed"
                st.session_state["pig_state"] = pig.transition(st.session_state["pig_state"], "failure")
                progress.update(label="Local route needs clarification", state="error")
    state_name = st.session_state["pig_state"]
    st.markdown(f"🐷 **Compass companion · {state_name.title()}**")
    st.caption(pig.MESSAGES[state_name])
    if "routing_status" in st.session_state:
        st.caption(st.session_state["routing_status"])
    if "asked_question" not in st.session_state:
        st.info("No question yet. Choose an example or ask about supported data.")
        return
    with st.chat_message("user"):
        st.write(st.session_state["asked_question"])
    with st.chat_message("assistant"):
        route_label = st.session_state.get("routing_status", "Deterministic routing")
        router_prefix = "Local AI router · " if enabled and confirmed else "Local AI router off · "
        st.caption(router_prefix + ("Local SLM · " if slm_ready else "Degraded deterministic mode · ") + route_label)
    try:
        request = questions.parse_question(st.session_state["asked_question"], transactions, selected_month)
        answer = questions.execute(transactions, request)
    except ValueError as error:
        with st.chat_message("assistant"):
            if local_conversation is not None:
                try:
                    st.info("Local SLM clarification: " + local_conversation.clarify(st.session_state["asked_question"]))
                except slm_conversation.SLMConversationError:
                    show_grounding(grounding.ground_error(error))
            else:
                show_grounding(grounding.ground_error(error))
        return
    with st.chat_message("assistant"):
        introductions = {
            "Clear": "Calculated from the selected source rows.",
            "Warm": "Here’s what the selected source rows show.",
            "Direct": "Source row calculation:",
        }
        narration, narration_status = st.session_state.get(
            "adapter_narration", (None, "Local narration disabled")
        )
        answer_text = st.session_state.get("assistant_answer_text") or (
            (narration or introductions[tone]) + " " + questions.answer_sentence(answer)
        )
        coverage = grounding.month_coverage(connection, request.month) if connection is not None else None
        grounded = grounding.ground_answer(answer_text, answer, coverage=coverage)
        if grounded.state == grounding.SOURCE_BACKED:
            st.caption(grounded.text if "assistant_answer_text" in st.session_state else
                       grounded.text + " Exact values come from deterministic tools. " + narration_status)
            show_claim_sources(grounded, answer, imports)
        else:
            st.session_state["blocked_claim_count"] = 1 if grounded.blocked_count else 0
            show_grounding(grounded)
        if grounded.coverage_note:
            st.caption(grounded.coverage_note)
        if grounded.state != grounding.SOURCE_BACKED and not grounded.facts:
            return  # no evidence rows, or they don't reconcile: show no amount at all
        st.metric("Ask Compass result", format_money(answer.amount_cents))
        if request.tool in {"get_expenses", "get_category_spending"}:
            guess = st.number_input("Your guess before reveal (dollars)", min_value=0.0, step=1.0,
                                    key=f"chart_guess_{request.month}_{request.tool}_{request.category or 'all'}")
            chart = guess_actual_chart(parse_amount_cents(f"{guess:.2f}"), answer.amount_cents,
                                       exclusions=tuple(answer.formula.split("; ")[1:]))
            st.altair_chart(dollar_bars(chart, "Comparison", horizontal=True), width="stretch")
            st.dataframe(accessible_chart_rows(chart), hide_index=True)
            st.caption(chart.description + (" Exclusions: " + "; ".join(chart.exclusions) + "." if chart.exclusions else ""))
    filters = f"Tool: {request.tool}; month: {request.month}; accounts: all imported accounts"
    if request.category is not None:
        filters += f"; category: {request.category}"
    if request.tool == "get_largest_expenses":
        filters += f"; requested count: {request.limit}; returned: {len(answer.included_rows)}; ties: amount, date, local record ID"
    with st.chat_message("assistant"):
        st.write(filters)
        st.write(f"Query period (inclusive): {answer.start_date} through {answer.end_date}. Covered activity: {answer.covered_start} through {answer.covered_end}.")
        st.write(f"{answer.formula} = {format_money(answer.amount_cents)}. Included rows: {len(answer.included_rows)}.")
        st.warning("Full statement coverage is unverified; this month may be incomplete. Classified totals are not bank-balance reconciled. Surplus is not available cash.")
        show_quality(analytics.summarize_month(transactions, request.month))
        st.caption(f"Evidence chip · {len(answer.included_rows)} included source rows")
        with st.expander("Answer evidence — included source rows", expanded=True):
            st.dataframe(evidence_rows(answer.included_rows, imports), hide_index=True)
        with st.expander("Answer evidence — month-wide excluded transfers and unknowns"):
            st.caption("These month-wide exclusions are separate from category/count filters. Unknowns never enter verified totals; transfers never enter income or expenses.")
            st.dataframe(evidence_rows(answer.excluded_rows, imports), hide_index=True)


def show_confessional(connection: sqlite3.Connection) -> None:
    """Collect optional user context separately from transaction facts and totals."""
    st.subheader("Confessional")
    st.caption("Add your own explanation if you want. It is personal context, not a verified transaction fact, and it never changes a calculation.")
    transactions = db.list_transactions(connection)
    months = sorted({row.posted_date[:7] for row in transactions})
    period_options = ["Not tied to a month", *months]
    period = st.selectbox("Related statement month (optional)", period_options,
                          key="confessional_period")
    with st.form("confessional_context_form"):
        explanation = st.text_area("Your explanation (optional)", max_chars=2000,
                                   help="For example, you can explain what mattered about a purchase. Compass will not treat this as transaction evidence.",
                                   key="confessional_draft")
        consent = st.checkbox("Save this context in local memory on this device",
                              value=False, key="confessional_consent")
        submitted = st.form_submit_button("Share context for this session", key="confessional_share")
        declined = st.form_submit_button("Continue without sharing", key="confessional_decline")
    if declined:
        st.session_state.pop("confessional_session", None)
        st.session_state["confessional_status"] = "You chose not to share an explanation. No context was saved."
    elif submitted:
        if not explanation.strip():
            st.session_state["confessional_status"] = "No explanation was entered. You can continue without sharing."
        else:
            st.session_state["confessional_session"] = explanation.strip()
            st.session_state["confessional_status"] = (
                "Context saved on this device with your consent. It remains unverified and does not change transaction facts or calculations."
                if consent else
                "Context is available for this session only. It was not saved to SQLite."
            )
            if consent:
                db.save_user_context(connection, explanation, None if period == "Not tied to a month" else period,
                                     consent=True)
    if "confessional_status" in st.session_state:
        st.info(st.session_state["confessional_status"])
    context = st.session_state.get("confessional_session")
    if context:
        st.markdown("**Your explanation · unverified user context**")
        st.write(context)
        st.caption("This is your interpretation. Imported rows and deterministic calculations remain the source for financial facts.")
        if st.button("Forget session context", key="confessional_forget_session"):
            st.session_state.pop("confessional_session", None)
            st.session_state["confessional_status"] = "Session context forgotten. Saved memories, if any, are managed below."
            st.rerun()

    st.subheader("Follow-up")
    st.caption("Ask a supported question about imported rows. User context is not supplied to the calculation and cannot alter its result.")
    with st.form("confessional_followup_form"):
        followup = st.text_input("Follow-up question", max_chars=500, key="confessional_followup")
        followup_submitted = st.form_submit_button("Check against source rows", key="confessional_followup_submit")
    if followup_submitted:
        try:
            if not transactions:
                raise ValueError("Import a statement before asking a calculation follow-up.")
            selected = period if period in months else (months[-1] if months else None)
            request = questions.parse_question(followup, transactions, selected)
            answer = questions.execute(transactions, request)
            st.session_state["confessional_followup_result"] = (request, answer)
            st.session_state.pop("confessional_followup_error", None)
        except ValueError as error:
            st.session_state.pop("confessional_followup_result", None)
            st.session_state["confessional_followup_error"] = str(error)
    if "confessional_followup_error" in st.session_state:
        st.warning(st.session_state["confessional_followup_error"])
    result = st.session_state.get("confessional_followup_result")
    if result:
        request, answer = result
        st.metric("Source-row result", format_money(answer.amount_cents))
        st.write(answer.formula + " = " + format_money(answer.amount_cents))
        st.caption("Calculated from imported transaction rows. Your explanation is not part of this calculation.")
        with st.expander("Inspect follow-up evidence"):
            imports = {item["id"]: item for item in db.list_imports(connection)}
            st.dataframe(evidence_rows(answer.included_rows, imports), hide_index=True)
            if answer.excluded_rows:
                st.caption("Excluded transfers and unresolved rows")
                st.dataframe(evidence_rows(answer.excluded_rows, imports), hide_index=True)

    st.subheader("Saved context on this device")
    st.caption("Saved explanations are stored separately in the configured local SQLite database. They are not transaction records, are not sent to a model, and are removed by Clear all local data.")
    saved = db.list_user_context(connection)
    if not saved:
        st.info("No saved context. You can decline memory or forget it at any time.")
    for item in saved:
        label = f"{item['period'] or 'No month'} · saved {item['created_at'][:10]} · unverified context"
        with st.container(border=True):
            st.caption(label)
            st.write(item["content"])
            if st.button("Forget saved context", key=f"forget_context_{item['id']}"):
                db.delete_user_context(connection, item["id"])
                st.session_state["confessional_status"] = "Saved context forgotten from this local database. This does not claim removal from backups or snapshots."
                st.rerun()
    if saved and st.button("Forget all saved context", key="forget_all_context"):
        db.clear_user_context(connection)
        st.session_state["confessional_status"] = "Saved context forgotten from this local database. This does not claim removal from backups or snapshots."
        st.rerun()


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
    st.set_page_config(page_title="Compass — local financial snapshot", page_icon="🧭")
    ui_theme.inject_theme()
    st.markdown("""
    <style>
      .compass-story-transition { display:flex; align-items:center; gap:.75rem; margin:1.25rem 0 .5rem; color:#43584d; font-size:.68rem; letter-spacing:.08em; text-transform:uppercase; }
      .compass-story-transition span { height:1px; flex:1; background:#6d7f74; }
      @keyframes compass-story-arrive { from { opacity:0; transform:translateY(4px); } to { opacity:1; transform:translateY(0); } }
      .compass-story-transition { animation:compass-story-arrive .24s ease-out both; }
      @media (prefers-reduced-motion: reduce) { .compass-story-transition { animation:none; } }
    </style>
    """, unsafe_allow_html=True)
    st.title("Compass Alpha 0.1")
    st.caption("Private, local-first financial assistant · Phase 5 release candidate")
    st.warning("All bundled demo statements are fictional. This experimental app is not financial advice.")
    st.caption("CSV files are processed locally and stored in SQLite. The conversational runtime is local-only. Use fictional data while evaluating this experimental app.")
    try:
        runtime = slm_runtime.status()
        if runtime.available:
            st.success(f"Local SLM ready · {runtime.adapter_revision} · {runtime.device} · {runtime.quantization}")
        else:
            st.error(f"Local SLM unavailable · {runtime.message}")
        with st.expander("Local SLM runtime details"):
            st.json(runtime.as_dict())
    except slm_runtime.SLMRuntimeError as error:
        st.error(f"Local SLM configuration error · {error}")
    database_path = Path(os.environ.get("COMPASS_DB_PATH", str(ROOT / ".local" / "compass.db")))
    # Native radio navigation is keyboard operable and adapts to narrow screens.
    page = st.radio("Workspace", ["Home", "Import", "Transactions", "Wrapped", "Confessional"], horizontal=True,
                    label_visibility="collapsed", key="workspace_route")
    try:
        with closing(db.connect(database_path)) as connection:
            show_privacy_controls(connection)
            if page in {"Home", "Import"}:
                st.subheader("Import a statement")
                st.caption("Files are processed locally. Unsupported formats are rejected; choose the amount direction and date format explicitly.")
                if st.button("Load fictional checking statement", key="load_checking"):
                    data = (ROOT / "fixtures" / importer.DEMO_STATEMENTS[0]).read_bytes()
                    st.session_state["last_import_result"] = importer.import_statement(connection, data, importer.DEMO_STATEMENTS[0], source_namespace="fictional-demo")
                if st.button("Load fictional savings statement", key="load_savings"):
                    data = (ROOT / "fixtures" / importer.DEMO_STATEMENTS[1]).read_bytes()
                    st.session_state["last_import_result"] = importer.import_statement(connection, data, importer.DEMO_STATEMENTS[1], source_namespace="fictional-demo")
                # Keep file selection outside the form so it reruns and enables submit.
                upload = st.file_uploader("Statement CSV (UTF-8; up to 5 MB)", type=["csv"], key=f"statement_upload_{st.session_state.get('upload_epoch', 0)}")
                mapping, ready, context = mapping_controls(upload)
                file_token = hashlib.sha256(upload.getvalue()).hexdigest() if upload is not None else "empty"
                with st.form("statement_upload"):
                    namespace = st.text_input("Bank/source identity", value="my-bank", help="Use the same identity for statements from the same bank, and different identities for different banks with similarly named accounts.")
                    st.caption("Required columns: " + ",".join(importer.REQUIRED_COLUMNS) + ". No amount polarity is inferred.")
                    confirm_distinct = st.checkbox("Keep flagged look-alike rows as distinct activity (only after source verification)", key=f"confirm_distinct_{file_token}_{context}")
                    submitted = st.form_submit_button("Import CSV", disabled=upload is None or not ready)
                if submitted and upload is not None:
                    st.session_state["last_import_result"] = importer.import_statement(connection, upload.getvalue(), upload.name, source_namespace=namespace, mapping=mapping, confirm_distinct=confirm_distinct)
                if "last_import_result" in st.session_state:
                    show_import_report(st.session_state["last_import_result"])
                if upload is not None and (mapping is not None or ready):
                    preview = importer.preview_statement(upload.getvalue(), source_namespace="preview", mapping=mapping)
                    st.subheader("Import preview")
                    st.caption(f"Rows read: {preview.total_rows} · valid: {preview.valid_rows} · invalid: {preview.invalid_rows} · rejected if imported now: {preview.rejected_rows}")
                    if preview.issues:
                        st.error("This statement will be rejected atomically because at least one issue was found. No rows will be saved.")
                        st.dataframe([{"Row": issue.row_number, "CSV line": issue.line_number, "Reason": issue.reason} for issue in preview.issues], hide_index=True)
                    if preview.rows:
                        st.dataframe([{
                            "Source row": row.source_row_number,
                            "Source ID": row.source_transaction_id or "(not supplied)",
                            "Date": row.posted_date,
                            "Description": row.description,
                            "Account": row.account,
                            "Interpreted amount (cents)": row.amount_cents,
                            "Original source fields": json.dumps(row.original_row, ensure_ascii=False, sort_keys=True),
                        } for row in preview.rows], hide_index=True)
            elif page == "Transactions":
                st.subheader("Transaction review")
                st.caption("Review classifications while original statement fields and row identity remain unchanged.")
            if "review_notice" in st.session_state:
                st.success(st.session_state.pop("review_notice"))
            transactions = db.list_transactions(connection)
            if page == "Home":
                # Reuse OmApp's Gate 3/4 deterministic renderers in the active
                # shell. The overview selector establishes the canonical month
                # used by every downstream Wrapped/X-Ray surface.
                if transactions:
                    show_overview(connection)
                else:
                    st.info("No transactions imported yet. Load a fictional fixture or import a supported CSV.")
                if transactions:
                    imports = {record["id"]: record for record in db.list_imports(connection)}
                    months = sorted({row.posted_date[:7] for row in transactions})
                    month = st.session_state.get("overview_month", months[-1])
                    if month not in months:
                        month = months[-1]
                    show_snapshot(connection, include_legacy_trend=False, include_legacy_charts=False)
            elif page == "Wrapped":
                if not transactions:
                    st.info("No imported activity is available yet. Load a fictional fixture or import a supported CSV to start the story.")
                else:
                    imports = {record["id"]: record for record in db.list_imports(connection)}
                    months = sorted({row.posted_date[:7] for row in transactions})
                    month = st.selectbox("Story month", months, index=months.index("2026-05") if "2026-05" in months else len(months) - 1)
                    show_wrapped(transactions, imports, month)
            elif page == "Confessional":
                show_confessional(connection)
            elif page == "Import" and not transactions:
                st.info("No transactions yet. Load a fictional fixture or choose a supported CSV.")
            elif page == "Transactions":
                if not transactions:
                    st.info("No transactions imported yet. Open Import to load a fictional fixture or choose a supported CSV.")
                else:
                    imports = {record["id"]: record for record in db.list_imports(connection)}
                    months = sorted({row.posted_date[:7] for row in transactions})
                    month = st.selectbox("Statement month", months, index=months.index("2026-05") if "2026-05" in months else len(months) - 1)
                    summary = analytics.summarize_month(transactions, month)
                    st.dataframe(evidence_rows(summary.rows, imports), hide_index=True)
                    show_quality(summary)
                    show_review(connection, summary)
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
        st.write("Imports and classification overrides are stored in the configured local SQLite database. Uploaded CSV copies are not saved to disk by Compass. Questions and scenario controls live in this browser session. Confessional explanations are session-only unless you explicitly consent to save them in a separate local context table.")
        st.caption("Default operation uses no model or external financial API. Optional Ollama uses a loopback endpoint and requires cloud disabled in its server. Dependency installation/model downloads and GitHub Pages hosting have separate network boundaries. This prototype has no app authentication or encryption at rest; use a trusted local machine.")
        st.warning("Clear all local data permanently removes all imported records, source rows, import metadata, classification overrides, and saved confessional context in this configured database. It resets this session's uploads, questions and scenarios. Bundled fictional fixtures and original files elsewhere on your computer are kept. Other open sessions should be closed/reloaded; OS backups, snapshots and memory are outside this deletion guarantee.")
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
