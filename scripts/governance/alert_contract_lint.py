#!/usr/bin/env python3
"""Validate alert metadata against the service catalog and routing targets.

Reads a JSON alert contract export: alert name, service, owner, severity,
runbook, human action, and routing target. Reports missing fields, owner
mismatches, orphaned alerts, duplicate names, and unknown routing targets.
Read-only; never changes a monitoring system.

Example:
    python3 scripts/alert_contract_lint.py --catalog services --alerts alerts.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from service_catalog_lint import load_services

__version__ = "1.0.0"
_REQUIRED = ("name", "service", "owner", "severity", "runbook", "human_action", "routing_target")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    alert: str
    detail: str


def validate(alerts: list[dict], services: dict, routing_targets: set[str] | None = None) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[str] = set()
    for index, alert in enumerate(alerts):
        if not isinstance(alert, dict):
            continue
        name = str(alert.get("name") or f"alert-{index + 1}")
        if name in seen:
            findings.append(Finding("error", "duplicate-alert", name, "duplicate alert name"))
        seen.add(name)
        missing = [field for field in _REQUIRED if not str(alert.get(field) or "").strip()]
        if missing:
            findings.append(Finding("error", "missing-fields", name, "missing: " + ", ".join(missing)))
        service_id = str(alert.get("service") or "")
        service = services.get(service_id)
        if service_id and service is None:
            findings.append(Finding("error", "orphaned-alert", name, f"service {service_id!r} is not in the catalog"))
        elif service is not None:
            if alert.get("owner") and str(alert["owner"]) != service.owner:
                findings.append(
                    Finding("error", "owner-mismatch", name, f"alert owner {alert['owner']!r} differs from catalog owner {service.owner!r}")
                )
            if not str(alert.get("tier") or "") and service.tier not in {1, 2, 3}:
                findings.append(Finding("error", "invalid-tier", name, "catalog tier is invalid"))
        target = str(alert.get("routing_target") or "")
        if routing_targets and target and target not in routing_targets:
            findings.append(Finding("error", "routing-target-not-found", name, f"routing target {target!r} is not in the export"))
        if str(alert.get("severity") or "").lower() in {"none", "silent"}:
            findings.append(Finding("warning", "non-actionable-severity", name, "severity suggests a non-actionable alert"))
        if str(alert.get("human_action") or "").strip().lower() in {"none", "n/a", "tbd"}:
            findings.append(Finding("warning", "no-human-action", name, "human action is not specific"))
    return findings


def render_human(findings: list[Finding], count: int) -> str:
    lines = [f"Alert contract: {count} alert(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.alert} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("All alerts have a service, owner, runbook, action, severity, and routing target.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate alert metadata against a TOML service catalog and routing "
            "targets. Read-only."
        ),
        epilog="Exit codes: 0 = clean, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="TOML service catalog directory")
    parser.add_argument("--alerts", type=Path, required=True, help="alert contract JSON export")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        services, catalog_findings = load_services(args.catalog)
        payload = json.loads(args.alerts.read_text(encoding="utf-8"))
        alerts = payload.get("alerts") if isinstance(payload, dict) else None
        if not isinstance(alerts, list) or not all(isinstance(item, dict) for item in alerts):
            raise ValueError("alerts export must be an object with an alerts list")
        routing = payload.get("routing_targets")
        targets = set(map(str, routing)) if isinstance(routing, list) else None
        findings = validate(alerts, services, targets)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"alert_contract_lint: {exc}", file=sys.stderr)
        return 1
    for item in catalog_findings:
        findings.append(Finding(item.severity, item.code, item.service, item.message))
    if args.json:
        print(json.dumps({"finding_count": len(findings), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(alerts)))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
