#!/usr/bin/env python3
"""Require every tier-1/2 service to declare an SLI, SLO, window, and budget links.

Joins a TOML service catalog with a JSON contract export. Validates required
fields, targets, window syntax, owners, and reference presence. Read-only;
it does not recompute SLOs or change monitoring.

Example:
    python3 scripts/slo_contract_lint.py --catalog services --contracts slos.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from service_catalog_lint import load_services

__version__ = "1.0.0"
_REQUIRED = ("sli", "slo_target", "slo_window", "error_budget_policy", "dashboard", "burn_rate_alert")
_WINDOW = re.compile(r"^\d+[dhw]$")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    service: str
    detail: str


def validate(contracts: dict, services: dict) -> list[Finding]:
    findings: list[Finding] = []
    for service_id, service in sorted(services.items()):
        contract = contracts.get(service_id)
        if contract is None:
            if service.tier in {1, 2}:
                findings.append(Finding("error", "missing-contract", service_id, f"tier-{service.tier} service has no SLO contract"))
            continue
        if not isinstance(contract, dict):
            findings.append(Finding("error", "invalid-contract", service_id, "contract must be an object"))
            continue
        missing = [key for key in _REQUIRED if contract.get(key) in (None, "")]
        if missing:
            findings.append(Finding("error", "missing-fields", service_id, "missing: " + ", ".join(missing)))
        try:
            target = float(contract["slo_target"])
            if not 0 < target < 100:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            findings.append(Finding("error", "invalid-target", service_id, "slo_target must be a number between 0 and 100"))
        window = str(contract.get("slo_window") or "")
        if window and not _WINDOW.fullmatch(window):
            findings.append(Finding("error", "invalid-window", service_id, "slo_window must be a number followed by d, h, or w"))
        if contract.get("owner") and str(contract["owner"]) != service.owner:
            findings.append(Finding("error", "owner-mismatch", service_id, "contract owner differs from catalog owner"))
        if service.tier in {1, 2}:
            for field in ("dashboard", "burn_rate_alert"):
                if not str(contract.get(field) or "").strip():
                    findings.append(Finding("error", "missing-reference", service_id, f"no {field} link"))
    for service_id in sorted(set(contracts) - set(services)):
        findings.append(Finding("error", "unknown-service", service_id, "contract names a service not in the catalog"))
    return findings


def render_human(findings: list[Finding], count: int) -> str:
    lines = [f"SLO contract lint: {count} contract(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.service} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("Every tier-1/2 service has a measured SLI/SLO contract with owner links.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check that tier-1/2 services declare SLI, SLO target/window, "
            "error-budget policy, dashboard, and burn-rate alert links. Read-only."
        ),
        epilog="Exit codes: 0 = clean, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="TOML service catalog directory")
    parser.add_argument("--contracts", type=Path, required=True, help="SLO contract JSON export")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        services, catalog_findings = load_services(args.catalog)
        payload = json.loads(args.contracts.read_text(encoding="utf-8"))
        contracts = payload.get("contracts") if isinstance(payload, dict) else None
        if not isinstance(contracts, dict):
            raise ValueError("contracts export must be an object with a contracts map")
        findings = validate(contracts, services)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"slo_contract_lint: {exc}", file=sys.stderr)
        return 1
    for item in catalog_findings:
        findings.append(Finding(item.severity, item.code, item.service, item.message))
    if args.json:
        print(json.dumps({"contract_count": len(contracts), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(contracts)))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
