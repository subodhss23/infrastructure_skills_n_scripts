#!/usr/bin/env python3
"""Audit secret metadata for ownership, rotation age, expiry, and consumers.

Reads a normalized metadata export (never secret values) and reports secrets
without owners, rotation or expiry, orphaned secrets, and secrets shared
across environments. Read-only; it does not retrieve or rotate values.

Example:
    python3 scripts/secret_ownership_inventory.py --export secrets-meta.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    secret: str
    detail: str


def _date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def evaluate(payload: dict, *, today: date, expiring_days: int = 30) -> list[Finding]:
    findings: list[Finding] = []
    secrets = payload.get("secrets") if isinstance(payload.get("secrets"), list) else []
    workloads = payload.get("workloads") if isinstance(payload.get("workloads"), list) else []
    refs: dict[str, list[dict]] = {}
    for workload in workloads:
        if not isinstance(workload, dict):
            continue
        workload_secrets = workload.get("secrets", [])
        if not isinstance(workload_secrets, list):
            continue
        for secret_name in workload_secrets:
            refs.setdefault(str(secret_name), []).append(workload)
    seen: set[str] = set()
    for index, secret in enumerate(secrets):
        if not isinstance(secret, dict):
            continue
        name = str(secret.get("name") or f"row-{index + 1}")
        if name in seen:
            findings.append(Finding("error", "duplicate-secret", name, "duplicate secret name"))
        seen.add(name)
        if not str(secret.get("owner") or "").strip():
            findings.append(Finding("error", "owner-missing", name, "secret has no owner"))
        raw_consumers = secret.get("consumers", [])
        consumers = [str(item) for item in raw_consumers if str(item).strip()] if isinstance(raw_consumers, list) else []
        referenced = refs.get(name, [])
        if not consumers and not referenced:
            findings.append(Finding("warning", "orphan-secret", name, "no consumer or workload reference"))
        environments = sorted({str(item.get("environment") or "unknown") for item in referenced})
        if len(environments) > 1:
            findings.append(Finding("warning", "shared-across-environments", name, "used in environments: " + ", ".join(environments)))
        try:
            rotation_days = int(secret.get("rotation_days"))
            if rotation_days <= 0:
                raise ValueError
        except (TypeError, ValueError):
            findings.append(Finding("error", "invalid-rotation-policy", name, "rotation_days must be a positive integer"))
            rotation_days = None
        rotated = _date(secret.get("last_rotated"))
        if rotated is None:
            findings.append(Finding("error", "missing-last-rotated", name, "last_rotated must be YYYY-MM-DD"))
        else:
            age = (today - rotated).days
            if age < 0:
                findings.append(Finding("error", "future-rotation-date", name, "last_rotated is in the future"))
            elif rotation_days is not None and age > rotation_days:
                findings.append(Finding("error", "rotation-overdue", name, f"last rotated {age} days ago (limit {rotation_days})"))
        expires = _date(secret.get("expires"))
        if expires is not None:
            remaining = (expires - today).days
            if remaining < 0:
                findings.append(Finding("error", "expired", name, f"expired {-remaining} day(s) ago"))
            elif remaining <= expiring_days:
                findings.append(Finding("warning", "expiring-soon", name, f"expires in {remaining} day(s)"))
    for name in sorted(set(refs) - seen):
        findings.append(Finding("warning", "unknown-secret-reference", name, "a workload references a secret not in the metadata export"))
    return findings


def render_human(findings: list[Finding], count: int) -> str:
    lines = [f"Secret ownership inventory: {count} secret(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.secret} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("All exported secrets have an owner and a valid rotation record.")
    lines.append("Metadata only; no secret values were requested or printed.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit secret ownership, rotation age, expiry, and consumers using "
            "metadata only. Never retrieves values or rotates secrets."
        ),
        epilog="Exit codes: 0 = clean, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--export", type=Path, required=True, help="secret metadata JSON export")
    parser.add_argument("--today", type=date.fromisoformat, help="override today (YYYY-MM-DD)")
    parser.add_argument("--expiring-days", type=int, default=30, help="warn when expiry is within N days (default: 30)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.export.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or not isinstance(payload.get("secrets"), list):
            raise ValueError("export must be an object with a secrets list")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"secret_ownership_inventory: {exc}", file=sys.stderr)
        return 1
    findings = evaluate(payload, today=args.today or date.today(), expiring_days=args.expiring_days)
    if args.json:
        print(json.dumps({"secret_count": len(payload["secrets"]), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(payload["secrets"])))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
