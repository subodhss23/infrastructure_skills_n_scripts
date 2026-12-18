#!/usr/bin/env python3
"""Validate postmortem action items for ownership, dates, and verified evidence.

Reads a JSON or TOML tracker export. Reports overdue open actions, missing
owners, bare done status, and missing measured evidence. It never closes or
edits a tracker.

Example:
    python3 scripts/postmortem_action_check.py --actions actions.json --today 2026-12-18
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

__version__ = "1.0.0"
_REQUIRED = ("id", "title", "owner", "due", "ticket", "status")
_OPEN = {"open", "in_progress"}
_DONE = {"done", "verified"}
_STATUSES = _OPEN | _DONE | {"cancelled"}


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    action: str
    detail: str


def read_actions(path: Path) -> list[dict]:
    if path.suffix.lower() == ".toml":
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
    actions = payload if isinstance(payload, list) else payload.get("actions") if isinstance(payload, dict) else None
    if not isinstance(actions, list) or not all(isinstance(item, dict) for item in actions):
        raise ValueError("actions file must be a list or an object with an actions list")
    return actions


def _date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def validate_actions(actions: list[dict], *, today: date | None = None) -> list[Finding]:
    current = today or date.today()
    findings: list[Finding] = []
    seen: set[str] = set()
    for index, action in enumerate(actions):
        action_id = str(action.get("id") or f"row-{index + 1}")
        if action_id in seen:
            findings.append(Finding("error", "duplicate-id", action_id, "duplicate action id"))
        seen.add(action_id)
        missing = [key for key in _REQUIRED if not str(action.get(key) or "").strip()]
        if missing:
            findings.append(Finding("error", "missing-fields", action_id, "missing: " + ", ".join(missing)))
        status = str(action.get("status") or "").strip().lower()
        if status and status not in _STATUSES:
            findings.append(Finding("error", "invalid-status", action_id, f"unknown status {status!r}"))
        due = _date(action.get("due"))
        expected_due = str(action.get("due") or "").strip()
        if expected_due and due is None:
            findings.append(Finding("error", "invalid-due", action_id, "due must be YYYY-MM-DD"))
        if due is not None and status in _OPEN and due < current:
            findings.append(Finding("error", "overdue", action_id, f"overdue since {due.isoformat()}"))
        if status in _DONE:
            for field, code in (("evidence", "missing-evidence"), ("verification", "missing-verification")):
                if not str(action.get(field) or "").strip():
                    findings.append(Finding("error", code, action_id, f"status {status} requires {field}"))
            if status == "verified" and not str(action.get("verified_at") or "").strip():
                findings.append(Finding("error", "missing-verified-at", action_id, "verified status requires verified_at"))
            if not str(action.get("verified_at") or "").strip():
                findings.append(Finding("warning", "unverified-completion", action_id, "tracker says done but no verified_at is recorded"))
            if action.get("verified_at") and _date(action.get("verified_at")) is None:
                findings.append(Finding("error", "invalid-verified-at", action_id, "verified_at must be YYYY-MM-DD"))
        if status == "cancelled" and not str(action.get("cancel_reason") or "").strip():
            findings.append(Finding("warning", "cancelled-without-reason", action_id, "cancelled action has no reason"))
        verified = _date(action.get("verified_at"))
        if verified is not None and verified > current:
            findings.append(Finding("error", "future-verification", action_id, "verified_at is in the future"))
    return findings


def render_human(findings: list[Finding], count: int) -> str:
    lines = [f"Postmortem action check: {count} action(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.action} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("All actions are owned, current, and supported by verification evidence.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate postmortem actions for owners, due dates, tickets, and "
            "measured verification. Read-only; never closes a tracker."
        ),
        epilog="Exit codes: 0 = no findings, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--actions", type=Path, required=True, help="JSON or TOML action tracker export")
    parser.add_argument("--today", type=date.fromisoformat, help="override today (YYYY-MM-DD)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        actions = read_actions(args.actions)
    except (OSError, ValueError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"postmortem_action_check: {exc}", file=sys.stderr)
        return 1
    findings = validate_actions(actions, today=args.today)
    if args.json:
        print(json.dumps({"action_count": len(actions), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(actions)))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
