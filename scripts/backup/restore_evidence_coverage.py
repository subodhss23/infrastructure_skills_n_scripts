#!/usr/bin/env python3
"""Check that in-scope services have recent, owned, successful restore evidence.

Joins a TOML service catalog with a restore-drill evidence ledger. Reads
metadata only and reports missing, stale, failed, or owner-mismatched tests.
Never restores data or edits a backup system.

Example:
    python3 scripts/restore_evidence_coverage.py --catalog services --evidence restores.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

# This backup helper joins the shared governance service catalog.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "governance"))
from service_catalog_lint import load_services

__version__ = "1.0.0"
_REQUIRED = ("service", "owner", "rpo_minutes", "rto_minutes", "last_tested", "result", "evidence")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    service: str
    detail: str


def _date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def read_evidence(path: Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    records = payload if isinstance(payload, list) else payload.get("evidence") if isinstance(payload, dict) else None
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("evidence file must be a list or an object with an evidence list")
    return records


def evaluate(services: dict, records: list[dict], *, today: date, max_age_days: int = 90) -> list[Finding]:
    findings: list[Finding] = []
    by_service: dict[str, dict] = {}
    for record in records:
        service_id = str(record.get("service") or "?")
        if service_id in by_service:
            findings.append(Finding("error", "duplicate-service", service_id, "more than one restore evidence record"))
        by_service[service_id] = record
    for service_id, service in sorted(services.items()):
        if service.tier not in {1, 2}:
            continue
        record = by_service.get(service_id)
        if record is None:
            findings.append(Finding("error", "missing-evidence", service_id, f"tier-{service.tier} service has no restore evidence"))
            continue
        missing = [key for key in _REQUIRED if record.get(key) in (None, "")]
        if missing:
            findings.append(Finding("error", "missing-fields", service_id, "missing: " + ", ".join(missing)))
            continue
        if service.owner and str(record.get("owner")) != service.owner:
            findings.append(
                Finding("error", "owner-mismatch", service_id, f"evidence owner {record.get('owner')!r} differs from catalog owner {service.owner!r}")
            )
        for field in ("rpo_minutes", "rto_minutes"):
            try:
                value = float(record[field])
                if value < 0:
                    raise ValueError
            except (TypeError, ValueError):
                findings.append(Finding("error", "invalid-objective", service_id, f"{field} must be a non-negative number"))
        tested = _date(record.get("last_tested"))
        if tested is None:
            findings.append(Finding("error", "invalid-last-tested", service_id, "last_tested must be YYYY-MM-DD"))
        else:
            if tested > today:
                findings.append(Finding("error", "future-drill", service_id, "last_tested is in the future"))
            elif (today - tested).days > max_age_days:
                findings.append(
                    Finding("error", "stale-drill", service_id, f"last restore test was {(today - tested).days} days ago (limit {max_age_days})")
                )
        if str(record.get("result")).lower() != "pass":
            findings.append(Finding("error", "drill-not-passing", service_id, "restore test result must be pass"))
        if not str(record.get("evidence") or "").strip():
            findings.append(Finding("error", "evidence-missing", service_id, "no evidence link is recorded"))
        if record.get("next_due"):
            due = _date(record["next_due"])
            if due is None:
                findings.append(Finding("error", "invalid-next-due", service_id, "next_due must be YYYY-MM-DD"))
            elif due < today:
                findings.append(Finding("error", "review-overdue", service_id, f"next_due {due.isoformat()} has passed"))
    in_scope = {service_id for service_id, service in services.items() if service.tier in {1, 2}}
    for service_id in sorted(set(by_service) - in_scope):
        findings.append(Finding("warning", "out-of-scope-record", service_id, "evidence record is not a tier-1/2 catalog service"))
    return findings


def render_human(findings: list[Finding], scope_count: int) -> str:
    lines = [f"Restore evidence coverage: {scope_count} in-scope service(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.service} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("Every in-scope service has current, owned, passing restore evidence.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify tier-1/2 services have a recent passing restore drill, RPO/RTO, "
            "owner, and evidence link. Read-only; not a restore runner."
        ),
        epilog="Exit codes: 0 = covered, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="TOML service catalog directory")
    parser.add_argument("--evidence", type=Path, required=True, help="restore-drill evidence JSON")
    parser.add_argument("--max-age-days", type=int, default=90, help="maximum age of the last passing drill (default: 90)")
    parser.add_argument("--today", type=date.fromisoformat, help="override today (YYYY-MM-DD)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        services, catalog_findings = load_services(args.catalog)
        records = read_evidence(args.evidence)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"restore_evidence_coverage: {exc}", file=sys.stderr)
        return 1
    findings = evaluate(services, records, today=args.today or date.today(), max_age_days=args.max_age_days)
    for item in catalog_findings:
        findings.append(Finding(item.severity, item.code, item.service, item.message))
    scope = sum(1 for service in services.values() if service.tier in {1, 2})
    if args.json:
        print(json.dumps({"scope_count": scope, "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, scope))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
