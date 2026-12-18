#!/usr/bin/env python3
"""Validate time-boxed risk-acceptance records for vulnerabilities.

Reads a JSON or TOML ledger and checks required ownership, approval, scope,
justification, compensating control, ticket, and expiry fields. Expired or
unapproved exceptions fail; expiring exceptions warn. It never changes a
finding, scanner, or ticket.

Example:
    python3 scripts/vuln_exception_ledger.py --ledger exceptions.toml
    python3 scripts/vuln_exception_ledger.py --ledger exceptions.json --today 2026-12-18 --json
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

__version__ = "1.0.0"
_REQUIRED = (
    "id",
    "finding",
    "scope",
    "justification",
    "compensating_control",
    "owner",
    "approver",
    "ticket",
    "expires",
)
_WARN_DAYS = 14


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    record: str
    detail: str


def read_ledger(path: Path) -> list[dict]:
    if path.suffix.lower() == ".toml":
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        records = payload
    elif isinstance(payload, dict):
        records = payload.get("exceptions")
    else:
        records = None
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("ledger must be a list or an object with an exceptions list")
    return records


def validate(records: list[dict], *, today: date | None = None) -> list[Finding]:
    current = today or date.today()
    findings: list[Finding] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        record_id = str(record.get("id") or f"row-{index + 1}")
        if record_id in seen:
            findings.append(Finding("error", "duplicate-id", record_id, "duplicate exception id"))
        seen.add(record_id)
        missing = [key for key in _REQUIRED if not str(record.get(key) or "").strip()]
        if missing:
            findings.append(
                Finding("error", "missing-fields", record_id, "missing: " + ", ".join(missing))
            )
        expires_raw = record.get("expires")
        if isinstance(expires_raw, date):
            expires = expires_raw
        elif isinstance(expires_raw, str):
            try:
                expires = date.fromisoformat(expires_raw)
            except ValueError:
                findings.append(Finding("error", "invalid-expiry", record_id, "expires must be YYYY-MM-DD"))
                continue
        else:
            continue
        days = (expires - current).days
        if days < 0:
            findings.append(Finding("error", "expired", record_id, f"expired {abs(days)} day(s) ago"))
        elif days <= _WARN_DAYS:
            findings.append(Finding("warning", "expiring-soon", record_id, f"expires in {days} day(s)"))
        if record.get("owner") and record.get("approver") and record.get("owner") == record.get("approver"):
            findings.append(Finding("warning", "self-approved", record_id, "owner and approver are the same"))
    return findings


def render_human(findings: list[Finding], record_count: int) -> str:
    lines = [f"Vulnerability exception ledger: {record_count} record(s), {len(findings)} finding(s)"]
    if not findings:
        lines.append("All exceptions are valid and not expiring within the warning window.")
        return "\n".join(lines)
    for item in findings:
        lines.append(f"  [{item.severity}] {item.record} [{item.code}]: {item.detail}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate risk-acceptance records for vulnerabilities. Read-only; "
            "requires a JSON or TOML ledger."
        ),
        epilog="Exit codes: 0 = valid or warnings only, 1 = errors or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--ledger", type=Path, required=True, help="JSON or TOML exceptions ledger")
    parser.add_argument("--today", type=date.fromisoformat, help="override current date (YYYY-MM-DD)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        records = read_ledger(args.ledger)
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"vuln_exception_ledger: {exc}", file=sys.stderr)
        return 1
    findings = validate(records, today=args.today)
    if args.json:
        print(
            json.dumps(
                {"record_count": len(records), "findings": [asdict(item) for item in findings]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(findings, len(records)))
    return 1 if any(item.severity == "error" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
