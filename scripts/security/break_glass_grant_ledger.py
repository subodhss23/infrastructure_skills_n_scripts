#!/usr/bin/env python3
"""Validate time-boxed emergency-access grants in a JSON or TOML ledger.

Read-only. Checks approval, scope, incident link, start/expiry times, revocation
evidence, and status at a chosen instant. It never grants or revokes access.

Example:
    python3 scripts/break_glass_grant_ledger.py --ledger grants.json
    python3 scripts/break_glass_grant_ledger.py --ledger grants.toml --as-of 2026-12-18T12:00:00Z --json
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

__version__ = "1.0.0"
_REQUIRED = ("id", "principal", "scope", "incident", "approver", "starts", "expires")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    record: str
    detail: str


@dataclass(frozen=True)
class Grant:
    id: str
    status: str
    findings: tuple[Finding, ...]


def read_ledger(path: Path) -> list[dict]:
    if path.suffix.lower() == ".toml":
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
    records = payload if isinstance(payload, list) else payload.get("grants") if isinstance(payload, dict) else None
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("ledger must be a list or an object with a grants list")
    return records


def parse_time(value: object) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _time_or_none(value: object) -> datetime | None:
    if not value:
        return None
    try:
        return parse_time(value)
    except (TypeError, ValueError):
        return None


def evaluate(records: list[dict], *, as_of: datetime | None = None) -> tuple[list[Grant], list[Finding]]:
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    global_findings: list[Finding] = []
    grants: list[Grant] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        record_id = str(record.get("id") or f"row-{index + 1}")
        findings: list[Finding] = []
        if record_id in seen:
            findings.append(Finding("error", "duplicate-id", record_id, "duplicate grant id"))
        seen.add(record_id)
        missing = [key for key in _REQUIRED if not str(record.get(key) or "").strip()]
        if missing:
            findings.append(Finding("error", "missing-fields", record_id, "missing: " + ", ".join(missing)))
        starts = _time_or_none(record.get("starts"))
        expires = _time_or_none(record.get("expires"))
        revoked = _time_or_none(record.get("revoked_at"))
        if starts is None or expires is None:
            findings.append(Finding("error", "invalid-time", record_id, "starts/expires must be ISO-8601"))
            grants.append(Grant(record_id, "invalid", tuple(findings)))
            continue
        if expires <= starts:
            findings.append(Finding("error", "invalid-window", record_id, "expires must be after starts"))
        if str(record.get("approver") or "") == str(record.get("principal") or ""):
            findings.append(Finding("warning", "self-approved", record_id, "principal and approver are the same"))
        if revoked is not None and not str(record.get("revocation_evidence") or "").strip():
            findings.append(Finding("error", "revocation-without-evidence", record_id, "revoked_at has no revocation evidence"))
        if revoked is not None and revoked > expires:
            findings.append(Finding("warning", "late-revocation", record_id, "revoked after expiry"))
        active = starts <= now < expires and revoked is None
        if now >= expires and revoked is None:
            findings.append(Finding("error", "expired-not-revoked", record_id, "grant is past expiry with no revocation record"))
            status = "expired"
        elif now < starts and revoked is None:
            status = "scheduled"
        elif revoked is not None:
            status = "revoked"
        elif active:
            status = "active"
            if expires - now <= timedelta(hours=24):
                findings.append(Finding("warning", "expiring-soon", record_id, "active grant expires within 24 hours"))
        else:
            status = "unknown"
        grants.append(Grant(record_id, status, tuple(findings)))
        global_findings.extend(findings)
    return grants, global_findings


def render_human(grants: list[Grant], findings: list[Finding]) -> str:
    lines = [f"Break-glass grant ledger: {len(grants)} grant(s), {len(findings)} finding(s)"]
    for grant in grants:
        lines.append(f"  {grant.id}: {grant.status}")
        lines.extend(f"    [{item.severity}] {item.code}: {item.detail}" for item in grant.findings)
    if not findings:
        lines.append("All grants have valid records for the selected instant.")
    return "\n".join(lines)


def parse_as_of(value: str | None) -> datetime | None:
    return parse_time(value) if value else None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate emergency-access grant records and their revocation state. "
            "Read-only; never grants or revokes access."
        ),
        epilog="Exit codes: 0 = no errors, 1 = errors or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--ledger", type=Path, required=True, help="JSON or TOML grant ledger")
    parser.add_argument("--as-of", type=parse_as_of, help="evaluate at this ISO-8601 time (default: now)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        records = read_ledger(args.ledger)
        grants, findings = evaluate(records, as_of=args.as_of)
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"break_glass_grant_ledger: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "as_of": (args.as_of or datetime.now(timezone.utc)).isoformat(),
                    "grants": [asdict(item) for item in grants],
                    "findings": [asdict(item) for item in findings],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(grants, findings))
    return 1 if any(item.severity == "error" for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
