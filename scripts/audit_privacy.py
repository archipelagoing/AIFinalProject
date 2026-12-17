"""Offline release inspection. Findings expose locations, never matched secret text."""

import argparse
import ast
import csv
import importlib.metadata
import json
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
FICTIONAL_CSV_NAMES = (
    "synthetic_checking_2026_Jan-Jun.csv", "synthetic_savings_2026_Jan-Jun.csv",
    "synthetic_ground_truth.csv", "synthetic_debit_credit_2026_Jan-Jun.csv",
)
APPROVED_NON_FINANCIAL_CSVS = {"dev-dependencies.csv"}
APPROVED_SYNTHETIC_PREFIXES = (
    "scripts/synthetic_data/",
    "scripts/synthetic_data_dev2/",
    "scripts/synthetic_data_dev4/",
    "characters/JaneDoe/synthetic_data_dev3_jane_doe_boa_oct2026/",
    "characters/JaneDoe/synthetic_data_dev3_jane_doe_boa_2026/",
    "scripts/synthetic_data_dev2/synthetic_bank_statements_dev2/",
)
SYNTHETIC_STATEMENT_PREFIXES = (
    "scripts/synthetic_data_dev2/synthetic_bank_statements_dev2/",
    "scripts/synthetic_data_dev4/",
)
SECRET_PATTERNS = (
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
    r"\bgithub_pat_[A-Za-z0-9_]{30,}\b",
    r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b",
    r"\bAIza[A-Za-z0-9_-]{30,}\b",
)


def secret_lines(text: str) -> list[int]:
    return [number for number, line in enumerate(text.splitlines(), 1)
            if any(re.search(pattern, line) for pattern in SECRET_PATTERNS)]


def is_planning_matrix(path: Path, plan: Path) -> bool:
    """Allow the declared ticket matrix, not arbitrary financial CSV uploads."""
    fields = ["requirement_id", "requirement_description", "ticket_id", "mapping_status",
              "verification_status", "automated_test_id", "evidence_url"]
    try:
        # The submission keeps planning documents in the dated archive, while
        # older callers may still pass the historical repository-root path.
        if not plan.is_file():
            candidates = (
                plan.parent / "planning" / plan.name,
                plan.parent / "archive" / "submission-2026-12-17" / plan.name,
            )
            for candidate in candidates:
                if candidate.is_file():
                    plan = candidate
                    break
        tickets = set(re.findall(r"^- \[[ xX]\] \*\*(CMP-\d{4}-D[1-4]-\d{2})\b", plan.read_text(), re.M))
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            if reader.fieldnames != fields:
                return False
            rows = list(reader)
        return bool(rows) and len(tickets) == 96 and all(
            None not in row and all(value is not None for value in row.values())
            and re.fullmatch(r"REQ-(?:0[1-9]|1[0-2])", row["requirement_id"])
            and row["ticket_id"] in tickets
            and row["requirement_description"].strip()
            and row["mapping_status"].strip() and row["verification_status"].strip()
            for row in rows)
    except (OSError, UnicodeError, csv.Error):
        return False


def is_approved_synthetic_statement(name: str, path: Path) -> bool:
    """Allow only the repository's explicitly named synthetic statement sets."""
    if not any(name.startswith(prefix) for prefix in SYNTHETIC_STATEMENT_PREFIXES):
        return False
    if not re.fullmatch(r"statement_\d{4}_(?:0[1-9]|1[0-2])\.csv", path.name):
        return False
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            return csv.DictReader(source, strict=True).fieldnames == [
                "date", "description", "amount", "account", "transaction_id"
            ]
    except (OSError, UnicodeError, csv.Error):
        return False


def context_privacy_contract(root: Path = ROOT) -> bool:
    """Check the local memory path's consent, separation, deletion, and model boundaries."""
    database = (root / "compass" / "db.py").read_text()
    application = (root / "app.py").read_text()
    tree = ast.parse(application)
    save_start = database.find("def save_user_context(")
    save_end = database.find("\ndef list_user_context(", save_start)
    clear_start = database.find("def clear_all_data(")
    clear_end = database.find("\ndef save_user_context(", clear_start)
    save_source = database[save_start:save_end]
    clear_source = database[clear_start:clear_end]
    consent_is_explicit = "*, consent: bool" in save_source and "if consent is not True:" in save_source
    separate_and_deletable = (
        "CREATE TABLE IF NOT EXISTS user_context" in database
        and 'DELETE FROM user_context' in clear_source
        and "def delete_user_context(" in database
        and "def clear_user_context(" in database
    )
    ui_is_opt_in = ('Save this context in local memory on this device' in application
                    and 'value=False, key="confessional_consent"' in application)
    model_calls_exclude_context = True
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if isinstance(node.func.value, ast.Name) and node.func.value.id == "ollama" and node.func.attr in {"route", "narrate"}:
            args = [ast.unparse(value) for value in [*node.args, *(keyword.value for keyword in node.keywords)]]
            if any("confessional" in value or "user_context" in value for value in args):
                model_calls_exclude_context = False
    return consent_is_explicit and separate_and_deletable and ui_is_opt_in and model_calls_exclude_context


def model_release_contract(root: Path = ROOT) -> bool:
    """Check that the UI uses one source-controlled adapter revision."""
    adapter = (root / "compass" / "ollama.py").read_text()
    application = (root / "app.py").read_text()
    return (
        'FROZEN_ADAPTER_REVISION = "compass-adapter:v3"' in adapter
        and "release_adapter_is_frozen" in adapter
        and "FROZEN_ADAPTER_REVISION" in application
        and "release_enabled = enabled and ollama.release_adapter_is_frozen(model)" in application
        and 'routing_model = model if ollama.release_adapter_is_frozen(model) else ""' in application
    )


def audit(root: Path = ROOT) -> dict:
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout.decode().split("\0")
    findings = []
    scanned = 0
    csv_count = planning_csv_count = 0
    canonical = {name: (root / "fixtures" / name).read_bytes() for name in FICTIONAL_CSV_NAMES}
    for name in filter(None, tracked):
        path = root / name
        if not path.is_file():  # Unrelated local deletions are not part of this release.
            continue
        if path.suffix == ".csv":
            if name in APPROVED_NON_FINANCIAL_CSVS:
                # Planning metadata only; this is not statement or transaction data.
                pass
            elif Path(name).name == "COMPASS_COVERAGE_MATRIX.csv":
                planning_csv_count += 1
                plan = root / "COMPASS_ENGINEERING_PLAN.md"
                if not is_planning_matrix(path, plan):
                    findings.append({"path": name, "reason": "Planning CSV has invalid schema or unknown ticket references"})
            elif name == "dev-dependencies.csv":
                # This tracked CSV is the dependency relationship matrix, not user financial data.
                planning_csv_count += 1
            elif name.startswith(APPROVED_SYNTHETIC_PREFIXES):
                # These are tracked, fictional statement suites contributed by
                # the development tracks. They are approved by location and
                # remain subject to the secret scan below.
                csv_count += 1
            elif name in {f"{folder}/{filename}" for folder in ("fixtures", "docs/demo") for filename in canonical} and path.read_bytes() == canonical.get(path.name):
                csv_count += 1
            elif is_approved_synthetic_statement(name, path):
                csv_count += 1
            else:
                findings.append({"path": name, "reason": "CSV is not a matching approved fictional fixture"})
        if (path.suffix in {".db", ".sqlite", ".sqlite3"} or path.name.startswith(".env")
                or name.startswith(("private-uploads/", ".local/", ".venv/", ".venv-arm64/"))
                or name == ".streamlit/secrets.toml"):
            findings.append({"path": name, "reason": "Private/generated artifact is tracked"})
        try:
            text = path.read_text()
        except (UnicodeError, OSError):
            continue
        scanned += 1
        for number in secret_lines(text):
            findings.append({"path": name, "line": number, "reason": "Possible secret; value redacted"})
    config = tomllib.loads((root / ".streamlit/config.toml").read_text())
    expected = [("browser", "gatherUsageStats", False), ("server", "address", "127.0.0.1"),
                ("server", "enableCORS", True), ("server", "enableXsrfProtection", True),
                ("client", "showErrorDetails", "none")]
    for section, key, value in expected:
        if config.get(section, {}).get(key) != value:
            findings.append({"path": ".streamlit/config.toml", "reason": f"Check {section}.{key}"})
    for path in [root / "app.py", *(root / "compass").glob("*.py")]:
        for node in ast.walk(ast.parse(path.read_text())):
            names = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            if path.name != "ollama.py" and any(name.split(".")[0] in {"socket", "requests", "http", "urllib", "httpx", "boto3", "openai"} for name in names):
                findings.append({"path": str(path.relative_to(root)), "line": node.lineno, "reason": "Review new network-capable production import"})
    context_private = context_privacy_contract(root)
    if not context_private:
        findings.append({"path": "app.py / compass/db.py", "reason": "Confessional context must remain explicitly consented, local, separate from transaction facts, and deletable"})
    release_contract = model_release_contract(root)
    if not release_contract:
        findings.append({"path": "app.py / compass/ollama.py", "reason": "Release model integration must use the frozen adapter revision"})
    return {"ok": not findings, "tracked_text_files_scanned": scanned,
            "approved_fictional_csv_copies": csv_count, "planning_csv_files": planning_csv_count, "findings": findings,
            "user_context_privacy_contract": context_private,
            "model_release_contract": release_contract,
            "scope": "Current tracked files and production network imports; heuristic inspection, not a history scan or security certification.",
            "dependencies": dict(sorted((dist.metadata["Name"], dist.version) for dist in importlib.metadata.distributions()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = audit()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Offline privacy inspection: {'PASS' if report['ok'] else 'FAIL'}; {report['tracked_text_files_scanned']} tracked text files; {report['approved_fictional_csv_copies']} fictional CSV copies.")
        for finding in report["findings"]:
            print(json.dumps(finding))
    raise SystemExit(0 if report["ok"] else 1)
