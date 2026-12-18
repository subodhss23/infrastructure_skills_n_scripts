#!/usr/bin/env python3
"""Validate a small, Git-owned service catalog written as TOML files.

Each services/<id>.toml file describes one service: owner, tier, repository,
runbook, health endpoint, on-call rotation, and dependencies. The linter checks
required fields, tiers, links, and dependency references.

Example:
    python3 scripts/service_catalog_lint.py --catalog services
    python3 scripts/service_catalog_lint.py --catalog services --json
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class Service:
    id: str
    owner: str
    tier: int
    dependencies: tuple[str, ...] = ()
    repo: str = ""
    runbook: str = ""
    health_url: str = ""
    oncall_rotation: str = ""
    source: str = ""


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    service: str
    message: str


def load_services(directory: Path) -> tuple[dict[str, Service], list[Finding]]:
    """Read *.toml service records; return valid services and findings."""
    findings: list[Finding] = []
    services: dict[str, Service] = {}
    for path in sorted(directory.glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            findings.append(Finding("error", "parse-error", path.stem, f"{path.name}: {exc}"))
            continue
        service_id = data.get("id")
        if not isinstance(service_id, str) or not service_id.strip():
            findings.append(Finding("error", "invalid-id", path.stem, f"{path.name}: id must be a non-empty string"))
            continue
        if path.stem != service_id:
            findings.append(
                Finding("error", "filename-mismatch", service_id, f"{path.name}: filename must match id {service_id!r}")
            )
        if service_id in services:
            findings.append(Finding("error", "duplicate-id", service_id, f"{path.name}: duplicate service id"))
            continue
        dependencies = data.get("dependencies", [])
        if not isinstance(dependencies, list) or not all(isinstance(item, str) for item in dependencies):
            findings.append(Finding("error", "invalid-dependencies", service_id, "dependencies must be a list of service ids"))
            dependencies = []
        tier = data.get("tier")
        if isinstance(tier, bool) or not isinstance(tier, int) or tier not in {1, 2, 3}:
            findings.append(Finding("error", "invalid-tier", service_id, "tier must be 1, 2, or 3"))
            tier = 3
        missing = [key for key in ("owner", "repo") if not isinstance(data.get(key), str) or not data.get(key, "").strip()]
        if missing:
            findings.append(Finding("error", "missing-field", service_id, "missing or empty: " + ", ".join(missing)))
        services[service_id] = Service(
            id=service_id,
            owner=str(data.get("owner") or "").strip(),
            tier=tier,
            dependencies=tuple(dependencies),
            repo=str(data.get("repo") or "").strip(),
            runbook=str(data.get("runbook") or "").strip(),
            health_url=str(data.get("health_url") or "").strip(),
            oncall_rotation=str(data.get("oncall_rotation") or "").strip(),
            source=str(path),
        )
    return services, findings


def validate_services(
    services: dict[str, Service], findings: list[Finding] | None = None
) -> list[Finding]:
    findings = list(findings or [])
    for service in services.values():
        for dependency in service.dependencies:
            if dependency == service.id:
                findings.append(Finding("error", "self-dependency", service.id, "service depends on itself"))
            elif dependency not in services:
                findings.append(
                    Finding("error", "unknown-dependency", service.id, f"dependency {dependency!r} is not in the catalog")
                )
        if service.tier in {1, 2}:
            for field, code in (
                ("runbook", "runbook-missing"),
                ("health_url", "health-url-missing"),
                ("oncall_rotation", "oncall-missing"),
            ):
                if not getattr(service, field):
                    findings.append(Finding("error", code, service.id, f"tier-{service.tier} service has no {field}"))
    return findings


def render_human(services: dict[str, Service], findings: list[Finding]) -> str:
    lines = [f"Service catalog: {len(services)} service(s), {len(findings)} finding(s)"]
    if not findings:
        lines.append("Catalog is consistent.")
        return "\n".join(lines)
    lines.append("")
    for item in findings:
        lines.append(f"  [{item.severity}] {item.service} [{item.code}]: {item.message}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate a TOML service catalog for ownership, tiers, required "
            "links, and dependency references. Read-only."
        ),
        epilog="Exit codes: 0 = clean catalog, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="directory of service TOML files")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.catalog.is_dir():
        print(f"service_catalog_lint: not a directory: {args.catalog}", file=sys.stderr)
        return 1
    try:
        services, findings = load_services(args.catalog)
        findings = validate_services(services, findings)
    except OSError as exc:
        print(f"service_catalog_lint: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "services": [asdict(item) for item in sorted(services.values(), key=lambda s: s.id)],
                    "findings": [asdict(item) for item in findings],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(services, findings))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
