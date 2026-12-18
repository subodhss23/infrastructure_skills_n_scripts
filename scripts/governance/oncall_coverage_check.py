#!/usr/bin/env python3
"""Check tier-1/tier-2 on-call coverage against exported rotation schedules.

Joins a TOML service catalog with a normalized rotation export and reports
unowned services, missing rotations, coverage gaps in the next N days, and
missing escalation targets. Read-only; never pages or changes a schedule.

Example:
    python3 scripts/oncall_coverage_check.py --catalog services --rotations rotations.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from service_catalog_lint import load_services, validate_services

__version__ = "1.0.0"


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    service: str
    detail: str


def _time(value: object, name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} is not ISO-8601") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def coverage_gaps(shifts: list[dict], start: datetime, end: datetime) -> list[tuple[datetime, datetime]]:
    intervals: list[tuple[datetime, datetime]] = []
    for shift in shifts:
        shift_start = _time(shift.get("start"), "shift.start")
        shift_end = _time(shift.get("end"), "shift.end")
        if shift_end <= shift_start:
            continue
        clipped_start = max(shift_start, start)
        clipped_end = min(shift_end, end)
        if clipped_start < clipped_end:
            intervals.append((clipped_start, clipped_end))
    intervals.sort()
    gaps: list[tuple[datetime, datetime]] = []
    cursor = start
    for interval_start, interval_end in intervals:
        if interval_start > cursor:
            gaps.append((cursor, interval_start))
        cursor = max(cursor, interval_end)
    if cursor < end:
        gaps.append((cursor, end))
    return gaps


def evaluate(services: dict, rotations: dict, *, now: datetime, days: int = 7) -> list[Finding]:
    findings: list[Finding] = []
    end = now + timedelta(days=days)
    for service_id, service in sorted(services.items()):
        if service.tier not in {1, 2}:
            continue
        if not service.owner:
            findings.append(Finding("error", "unowned-service", service_id, f"tier-{service.tier} service has no owner"))
        if not service.oncall_rotation:
            findings.append(Finding("error", "missing-rotation-reference", service_id, "no oncall_rotation in the catalog"))
            continue
        rotation = rotations.get(service.oncall_rotation)
        if not isinstance(rotation, dict):
            findings.append(Finding("error", "rotation-not-found", service_id, f"rotation {service.oncall_rotation!r} is not in the export"))
            continue
        shifts = rotation.get("shifts") if isinstance(rotation.get("shifts"), list) else []
        if not shifts:
            findings.append(Finding("error", "no-shifts", service_id, f"rotation {service.oncall_rotation!r} has no shifts"))
        else:
            for shift in shifts:
                try:
                    shift_start = _time(shift.get("start"), "shift.start")
                    shift_end = _time(shift.get("end"), "shift.end")
                except ValueError:
                    findings.append(Finding("error", "invalid-shift", service_id, "shift has invalid start/end"))
                    continue
                if shift_end <= shift_start:
                    findings.append(Finding("error", "invalid-shift", service_id, "shift ends before it starts"))
                if not str(shift.get("user") or "").strip():
                    findings.append(Finding("error", "shift-without-user", service_id, "shift has no assigned user"))
            try:
                gaps = coverage_gaps(shifts, now, end)
            except ValueError:
                gaps = []
            for gap_start, gap_end in gaps:
                findings.append(
                    Finding(
                        "error",
                        "coverage-gap",
                        service_id,
                        f"no on-call from {gap_start.isoformat()} to {gap_end.isoformat()}",
                    )
                )
        escalation = rotation.get("escalation")
        targets = []
        if isinstance(escalation, list):
            for item in escalation:
                target = item.get("target") if isinstance(item, dict) else item
                if str(target or "").strip():
                    targets.append(str(target))
        if not targets:
            findings.append(Finding("error", "missing-escalation", service_id, "rotation has no escalation target"))
    return findings


def render_human(findings: list[Finding], service_count: int, days: int) -> str:
    lines = [f"On-call coverage check: {service_count} tier-1/2 service(s), next {days} day(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.service} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("Coverage and escalation targets are present for the whole window.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check tier-1/2 on-call coverage against exported rotation schedules. "
            "Read-only; never pages or mutates a schedule."
        ),
        epilog="Exit codes: 0 = covered, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="TOML service catalog directory")
    parser.add_argument("--rotations", type=Path, required=True, help="normalized rotation/export JSON")
    parser.add_argument("--days", type=int, default=7, help="next N days to check (default: 7)")
    parser.add_argument("--now", help="override current UTC time (ISO-8601)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.days < 1:
        print("oncall_coverage_check: --days must be at least 1", file=sys.stderr)
        return 2
    try:
        now = _time(args.now, "now") if args.now else datetime.now(timezone.utc)
        services, catalog_findings = load_services(args.catalog)
        all_findings = validate_services(services, catalog_findings)
        data = json.loads(args.rotations.read_text(encoding="utf-8"))
        rotations = data.get("rotations") if isinstance(data, dict) else None
        if not isinstance(rotations, dict):
            raise ValueError("rotation export must be an object with a rotations map")
        coverage_findings = evaluate(services, rotations, now=now, days=args.days)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"oncall_coverage_check: {exc}", file=sys.stderr)
        return 1
    for item in all_findings:
        coverage_findings.append(Finding(item.severity, item.code, item.service, item.message))
    if args.json:
        print(json.dumps({"findings": [asdict(item) for item in coverage_findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(coverage_findings, len(services), args.days))
    return 1 if coverage_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
