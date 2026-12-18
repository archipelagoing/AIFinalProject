# Streamlit ↔ GitHub Pages Frontend Parity Todo

Goal: make the local Streamlit application visually consistent with the
polished GitHub Pages Compass frontend while preserving the existing Python
services, deterministic financial calculations, local SLM runtime, evidence
links, accessibility behavior, and offline operation.

## 1. Establish the visual contract

- [ ] Treat `docs/styles.css`, `docs/index.html`, and the current product
  screenshots as the visual source of truth.
- [ ] Record the shared Compass tokens in one place: colors, typography,
  spacing, borders, radii, shadows, focus rings, breakpoints, and motion.
- [ ] Do not copy text that implies unsupported financial, privacy, or model
  capabilities.
- [ ] Keep the Streamlit app clearly labeled as the functional local app and
  the GitHub Pages site clearly labeled as the browser demo.

## 2. Add a scoped Streamlit theme layer

- [x] Add `app/theme.py` or `compass/ui_theme.py` containing the shared design
  tokens and a single `inject_theme()` function.
- [x] Inject scoped CSS from one file; do not scatter large style strings
  throughout `app.py`.
- [x] Style the Streamlit shell to match the website: warm background, dark
  ink, teal accents, coral highlights, soft card surfaces, and consistent
  content width.
- [x] Style buttons, tabs, expanders, forms, alerts, metrics, tables, and
  chat messages with the same radii, spacing, and focus treatment.
- [ ] Hide or visually de-emphasize Streamlit chrome only where this does not
  remove keyboard or screen-reader access.
- [x] Add visible `:focus-visible` styling for every interactive control.

## 3. Rebuild the application shell

- [ ] Replace the current workspace presentation with a branded Compass header
  containing logo/name, current dataset status, local-model status, and the
  active workspace.
- [ ] Use a consistent navigation treatment for Home, Import, Transactions,
  Wrapped, and Confessional.
- [ ] Add a compact responsive navigation fallback for narrow screens.
- [ ] Add a persistent status row showing fictional/local data state, model
  state, and degraded state when applicable.
- [ ] Keep all navigation controls keyboard reachable and logically ordered.

## 4. Match the main surfaces

### Home / Overview

- [ ] Recreate the website’s hero and summary-card hierarchy using Streamlit
  containers and columns.
- [ ] Keep every displayed amount sourced from the existing deterministic
  result object.
- [ ] Preserve coverage warnings and missing-data states.
- [ ] Add the same section labels, explanatory copy, and visual emphasis as the
  current website without changing facts.

### Import

- [ ] Present fictional demo loading and CSV import as two clearly separated
  actions.
- [ ] Match the website’s upload panel, preview panel, validation messages,
  and success state.
- [ ] Preserve atomic import behavior, duplicate detection, local-only storage,
  and source-row provenance.

### Ask Compass / Evidence

- [ ] Style the question composer as the website’s primary conversation panel.
- [ ] Present the validated answer, formula, evidence IDs, and source rows in a
  visually distinct evidence section.
- [ ] Keep deterministic facts visually separate from SLM wording.
- [ ] Show explicit local SLM active, loading, unavailable, invalid-output, and
  degraded states.
- [ ] Keep unsupported questions and partial data visibly abstained or marked
  as requiring clarification.

### Wrapped

- [ ] Recreate the website’s seven-card story rhythm with one primary card at a
  time, progress state, concise labels, and consistent reveal actions.
- [ ] Preserve the existing seven-card order, facts, source-row links,
  estimates, awards, trends, heatmap, coverage, and narration behavior.
- [ ] Keep tone controls and local SLM narration status explicit.
- [ ] Ensure reduced-motion mode disables nonessential transitions.

### What If?

- [ ] Match the website’s scenario input layout, assumption summary, result
  card, and explanation hierarchy.
- [ ] Keep scenario arithmetic entirely in deterministic tools.
- [ ] Show assumptions and source facts before any generated explanation.
- [ ] Preserve empty, partial, stale, unavailable, and conflicting-data states.

### Transactions / Confessional

- [ ] Apply the same table/card styling to transaction review and corrections.
- [ ] Make original source values and saved overrides visually distinguishable.
- [ ] Present Confessional as optional session context, not authoritative
  financial evidence.
- [ ] Preserve deletion controls, confirmation text, and local-only behavior.

## 5. Responsive and accessibility parity

- [ ] Verify desktop layout at 1280×900 and 1440×900.
- [ ] Verify mobile layout at 390×844 and  iPad-sized width.
- [ ] Confirm no horizontal scrolling or clipped metrics at narrow widths.
- [ ] Preserve semantic headings, labels, button names, table headers, and live
  status announcements.
- [ ] Verify keyboard-only navigation through import, chat, evidence, Wrapped,
  What If?, correction, and deletion.
- [ ] Verify contrast for text, muted text, borders, focus rings, warnings, and
  success states.
- [ ] Verify `prefers-reduced-motion` removes nonessential animation.
- [ ] Verify browser zoom at 200% remains usable.

## 6. Screenshot and regression evidence

- [ ] Add or update a browser smoke capture for Streamlit that records Home,
  Import, Ask Compass/evidence, Wrapped, and What If?.
- [ ] Capture fresh screenshots from the current Streamlit app, not the static
  GitHub Pages prototype.
- [ ] Compare each capture with the corresponding website surface.
- [ ] Record the exact capture command, viewport, reduced-motion setting,
  fictional fixture, database path, model mode, and commit beside the assets.
- [ ] Confirm screenshots contain no real financial data, credentials, or
  unsupported claims.

## 7. Tests and release checks

- [ ] Add UI tests for the theme injection and required status indicators.
- [ ] Add regression tests proving card facts, formulas, evidence IDs, and
  source rows are unchanged by styling work.
- [ ] Add tests for local SLM active and explicit degraded states.
- [ ] Run the focused Python UI and grounding tests.
- [ ] Run `npm test` for the browser prototype.
- [ ] Run the full release smoke flow with fictional data and a temporary
  database.
- [ ] Confirm no external hosts are contacted during the local smoke flow.
- [ ] Update `README.md` to distinguish the functional Streamlit app from the
  static GitHub Pages demo and link to current screenshots.

## Definition of done

- [ ] Streamlit and GitHub Pages visibly share the same Compass visual system.
- [ ] All five Streamlit workspaces remain functional.
- [ ] Keyboard navigation, responsive behavior, contrast, and reduced motion
  remain intact.
- [ ] Numerical claims, evidence references, SLM identity, and degraded states
  remain correct.
- [ ] Fresh screenshots and passing smoke/test artifacts are committed.
