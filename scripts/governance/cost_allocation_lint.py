#!/usr/bin/env python3
"""Validate ownership and cost-center labels in a cloud billing/inventory export.

Attributes recurring monthly spend to teams, lists unallocated or orphaned
resources, and reports totals by owner and cost center. Read-only; not a
billing system.

Example:
    python3 scripts/cost_allocation_lint.py --input billing.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    resource: str
    detail: str


def validate(payload: dict) -> tuple[dict, list[Finding]]:
    required = payload.get("required_labels")
    if not isinstance(required, list) or not required or not all(isinstance(item, str) for item in required):
        raise ValueError("required_labels must be a non-empty list of label names")
    records = payload.get("records")
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise ValueError("records must be a list of resource objects")
    known_owners = set(map(str, payload.get("known_owners", [])))
    valid_centers = set(map(str, payload.get("valid_cost_centers", [])))
    findings: list[Finding] = []
    summary = {
        "total_monthly_cost": 0.0,
        "allocated_monthly_cost": 0.0,
        "unallocated_monthly_cost": 0.0,
        "by_owner": {},
        "by_cost_center": {},
        "resource_count": len(records),
        "unallocated_count": 0,
    }
    seen: set[str] = set()
    for index, record in enumerate(records):
        resource_id = str(record.get("id") or f"row-{index + 1}")
        if resource_id in seen:
            findings.append(Finding("error", "duplicate-resource-id", resource_id, "duplicate resource id"))
        seen.add(resource_id)
        try:
            cost = float(record.get("monthly_cost_usd", 0))
            if cost < 0:
                raise ValueError
        except (TypeError, ValueError):
            findings.append(Finding("error", "invalid-cost", resource_id, "monthly_cost_usd must be a non-negative number"))
            cost = 0.0
        labels = record.get("labels") if isinstance(record.get("labels"), dict) else {}
        missing = [label for label in required if not str(labels.get(label) or "").strip()]
        for label in missing:
            findings.append(Finding("error", "missing-label", resource_id, f"missing required label {label!r}"))
        owner = str(labels.get("owner") or "").strip()
        center = str(labels.get("cost_center") or "").strip()
        if known_owners and owner and owner not in known_owners:
            findings.append(Finding("warning", "unknown-owner", resource_id, f"owner {owner!r} is not in known_owners"))
        if valid_centers and center and center not in valid_centers:
            findings.append(Finding("warning", "unknown-cost-center", resource_id, f"cost center {center!r} is not in valid_cost_centers"))
        summary["total_monthly_cost"] += cost
        if missing:
            summary["unallocated_monthly_cost"] += cost
            summary["unallocated_count"] += 1
        else:
            summary["allocated_monthly_cost"] += cost
            if owner:
                summary["by_owner"][owner] = summary["by_owner"].get(owner, 0.0) + cost
            if center:
                summary["by_cost_center"][center] = summary["by_cost_center"].get(center, 0.0) + cost
    return summary, findings


def render_human(summary: dict, findings: list[Finding]) -> str:
    lines = [
        f"Cost allocation: {summary['resource_count']} resource(s), "
        f"${summary['total_monthly_cost']:.2f}/month total",
        f"  allocated: ${summary['allocated_monthly_cost']:.2f}; "
        f"unallocated: ${summary['unallocated_monthly_cost']:.2f} across {summary['unallocated_count']} resource(s)",
    ]
    if summary["by_owner"]:
        lines.append("  by owner: " + ", ".join(f"{key}=${value:.2f}" for key, value in sorted(summary["by_owner"].items())))
    if summary["by_cost_center"]:
        lines.append("  by cost center: " + ", ".join(f"{key}=${value:.2f}" for key, value in sorted(summary["by_cost_center"].items())))
    for item in findings:
        lines.append(f"  [{item.severity}] {item.resource} [{item.code}]: {item.detail}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate mandatory ownership/cost-center labels and attribute "
            "monthly spend. Read-only; not a billing system."
        ),
        epilog="Exit codes: 0 = fully allocated, 1 = unallocated/findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--input", type=Path, required=True, help="billing or inventory JSON export")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        summary, findings = validate(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"cost_allocation_lint: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"summary": summary, "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(summary, findings))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
