# Dev 4 UX decisions for Dev 3 handoff

**Status:** Dev 4 implementation guidance, based on the current prototype and canonical product spec. Product and cross-owner review is still required for new Gate 4 story content or changes to product promises.

## Responses

1. **X-Ray presentation:** Use an inline expandable evidence section in the main flow. The web prototype already uses `<details>` evidence disclosures, and the Streamlit prototype uses expanders for evidence. Avoid `st.dialog` for this content: it interrupts reading, complicates mobile sizing and focus handling, and hides the receipts from the result they support. A dialog is suitable only for a short, blocking confirmation. If an inline section becomes too long, make its row list paginated inside the section.

2. **Shared cards and panels:** Follow the canonical design tokens and existing `.card` / `.metric` / `.card-heading` styles in `docs/styles.css`; do not invent a parallel color palette. Use a clear heading, one short explanatory line, consistent card padding and gaps, and tabular numerals with amounts right-aligned. Keep the current warm paper, green brand, muted text, border, and radius tokens. The canonical spec's D4 brand table is authoritative for product colors; Streamlit should approximate those same roles, not choose new semantic colors ad hoc.

3. **Invalid evidence / reconciliation failure:** Reuse one shared error pattern for invalid tool calls, missing evidence IDs, and failed reconciliation. Show a plain title, what could not be verified, the affected amount/result as unavailable (never zero), and a recovery action such as retry or inspect source rows. Keep technical details in a disclosure/log for developers. Do not style a failed reconciliation as a successful verified total. Reuse the invalid-tool/evidence state from CMP-1112-D2-04, with the same severity and accessible alert semantics.

4. **Stale data:** Show a warning banner immediately above the affected result: “This result may be out of date because transaction classifications changed.” Put **Recompute** beside the message, in the result panel's action area; on narrow screens stack the button below the text. Recompute from current persisted inputs, replace the result only after success, and keep the old result visibly marked stale if recomputation fails. Do not imply the underlying source statement changed.

5. **Exclusion wording:** Prefer specific, neutral labels: “Transfers between your accounts” and “Unclassified transactions.” Use “Income (excluded from spending)” only where a spending-only total excludes income. “Not classified yet” is friendly and acceptable in explanatory copy; use “Unclassified” as the compact status label. Always state the consequence, e.g. “excluded from this spending total,” and disclose any ambiguity. This matches the existing UI's “unresolved” and “excluded” language.

6. **Corrected rows:** Use both a visible text label and a small icon if desired, but text must carry the meaning: **“Changed by you”** (or “Category changed by you” where space permits). Do not rely on color or an icon alone. Keep the original imported value inspectable and distinguish a user correction from the source value.

7. **Long lists:** A 50-row initial page with **Show 50 more** is a reasonable default for transaction/evidence tables, provided totals and counts continue to describe the full filtered dataset. Preserve sorting/filtering across pages and provide an accessible row count and button label. For small summary tables, show all rows; do not paginate just for consistency. “Show more” is preferable to numbered pagination for this product's receipt lists.

8. **Accessibility:** Verify visible focus, logical focus order, keyboard operation, meaningful headings and table headers, screen-reader announcement of result/error/stale updates, and a keyboard-operable disclosure. If any modal is used, test focus enters it, Escape closes it when safe, and focus returns to its trigger. Check 200% zoom, narrow mobile widths, contrast, reduced motion, and that charts have text/table equivalents. These are explicit release checks in the engineering plan; Streamlit defaults alone are not evidence that they pass.

9. **Gate 4 Wrapped/X-Ray cards:** The canonical spec does not freeze seven named cards. It specifies a narrative sequence and a menu of metrics, while the current web prototype implements three moments (“month at a glance,” “where spending was classified,” and “coverage is part of the story”). For a seven-card Gate 4 proposal, use these evidence-capable candidates, subject to Dev 1/2/3 review and data availability:

   1. Guess vs. actual (user estimate and eligible total)
   2. Spending mix (category share)
   3. Top merchant and visit frequency
   4. Daily pattern / most expensive day
   5. Change since a comparable prior month
   6. Recurring pattern candidate (clearly labeled as detected, not confirmed subscription)
   7. User interpretation and optional What If? takeaway

   Each card should accept the same evidence payload: period and coverage, metric definition/calculation, displayed value(s), included source-row IDs, excluded rows/reasons, and user corrections applied. Missing prerequisites should produce a clear unavailable/partial state, not a fabricated fallback. The narrative sequence in the spec has eight beats; it is not itself a seven-card list. Treat this list as an implementation proposal, not a locked product decision.

## Scope note

The source-of-truth product UI is currently the browser prototype in `docs/`; `app.py` is also maintained as a Streamlit flow. The evidence interaction should remain consistent across both. The current browser prototype has three Wrapped moments, so expanding it to seven is a product-scope/integration change rather than a UI-only fit adjustment.
