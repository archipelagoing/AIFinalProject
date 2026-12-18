# Compass

Compass is a local-first financial companion for turning fictional bank
statements into understandable, evidence-backed stories. The current Streamlit
app provides Home, Import, Transactions, Wrapped, and Confessional workspaces.
Deterministic tools calculate every financial fact; the local SLM handles
conversation and narration when its pinned runtime is available.

![Compass Financial X-Ray](docs/demo/cmp-1114-d4-03-xray.png)

### Product screens

![Compass overview](docs/assets/screenshots/02-checkpoint.png)
![Ask Compass and evidence](docs/assets/screenshots/04-checkpoint.png)
![Wrapped story](docs/assets/screenshots/wrapped-story-end-to-end.png)
![What If? scenario](docs/assets/screenshots/05-checkpoint.png)

Captured from the current app with:
`COMPASS_DISABLE_SLM=1 python scripts/release_smoke.py --output docs/assets/screenshots`
using fictional data, a temporary database, desktop/mobile checks, reduced
motion, restart persistence, deletion, evidence, Wrapped, and What If? flows.

Compass makes the source behind a result visible: inspect the rows, understand
the calculation, then explore a story or scenario from the same local data.

## What is included

- CSV import, classification, corrections, duplicate detection, and deletion
- Local SQLite storage with privacy controls
- Evidence-backed chat and Financial X-Ray source rows
- Seven-card Wrapped story with estimates, reveals, awards, trends, and heatmaps
- What If? scenarios with explicit assumptions
- Local ARM/MPS SLM runtime with pinned model and adapter metadata
- Accessibility, reduced-motion, offline, privacy, and failure-regression tests

## Run locally

Requirements: Python 3.11+ and, on Apple Silicon, an ARM64 Python environment.

```sh
python3 -m venv .venv-arm64
source .venv-arm64/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit, normally
`http://127.0.0.1:8501`. Load one of the fictional fixtures or import a CSV
with columns `date, description, amount, account, transaction_id`.

The normal conversational experience uses the pinned local SLM and adapter
described in [`model/slm_runtime_manifest.json`](model/slm_runtime_manifest.json).
If that runtime cannot load, Compass shows an explicit degraded state and keeps
deterministic answers clearly labeled. Compass never sends financial data to a
cloud model. Deterministic tools remain authoritative for amounts and evidence.

### Optional Ollama developer mode

Ollama is disabled during the normal launch. To intentionally use the separate
loopback router, start Compass with:

```sh
COMPASS_ENABLE_OLLAMA=1 streamlit run app.py
```

The Ollama controls then become available. Use only a local adapter and disable
cloud features in the Ollama server.

## Verify the current app

```sh
source .venv-arm64/bin/activate
python -m pytest -q
npm test
python scripts/audit_fixtures.py
python scripts/audit_privacy.py
COMPASS_DISABLE_SLM=1 python scripts/release_smoke.py --output docs/assets/screenshots
```

The smoke report records the verified current journey in
`docs/assets/screenshots/smoke-report.json`. It uses fictional data and a
temporary database only.

## Privacy and limitations

Data is stored locally in `.local/compass.db` and uploaded CSV copies are not
persisted. Use fictional data for demonstrations. Compass has no authentication
or encryption at rest. Deletion removes the local database records and session
state, but cannot erase backups or operating-system snapshots.

## Project surfaces

- Main application: [`app.py`](app.py)
- Financial and evidence tools: [`compass/`](compass/)
- Static presentation demo: [`docs/`](docs/)
- Release notes: [`docs/RELEASE_NOTES.md`](docs/RELEASE_NOTES.md)
- SLM-first implementation plan: [`docs/slm_first_todo.md`](docs/slm_first_todo.md)
- Product website: [Compass on GitHub Pages](https://archipelagoing.github.io/AIFinalProject/)
- Archived planning and historical documentation: [`archive/submission-2026-12-17/`](archive/submission-2026-12-17/)
