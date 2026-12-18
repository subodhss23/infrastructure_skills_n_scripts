#!/usr/bin/env python3
"""Report the service blast radius of a planned change from the service catalog.

Reads the TOML service catalog and computes upstream dependents, downstream
dependencies, tier-1 services, owners, and the direct rollback boundary for
one target service. Read-only; it does not schedule or apply a change.

Example:
    python3 scripts/change_impact_report.py payments-api --catalog services
    python3 scripts/change_impact_report.py payments-api --catalog services --json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path

from service_catalog_lint import Service, load_services, validate_services

__version__ = "1.0.0"


@dataclass(frozen=True)
class Impact:
    target: str
    upstream_dependents: tuple[str, ...]
    downstream_dependencies: tuple[str, ...]
    tier1_affected: tuple[str, ...]
    owners: tuple[str, ...]
    direct_dependents: tuple[str, ...]
    catalog_findings: tuple[str, ...]


def _reverse_edges(services: dict[str, Service]) -> dict[str, set[str]]:
    reverse: dict[str, set[str]] = {service_id: set() for service_id in services}
    for service in services.values():
        for dependency in service.dependencies:
            if dependency in reverse:
                reverse[dependency].add(service.id)
    return reverse


def _closure(start: str, graph: dict[str, set[str]]) -> set[str]:
    seen: set[str] = set()
    queue = deque(graph.get(start, ()))
    while queue:
        current = queue.popleft()
        if current in seen or current == start:
            continue
        seen.add(current)
        queue.extend(graph.get(current, ()))
    return seen


def compute_impact(
    services: dict[str, Service], target: str, findings: list | None = None
) -> Impact:
    if target not in services:
        raise ValueError(f"unknown service {target!r}")
    reverse = _reverse_edges(services)
    forward = {service.id: set(service.dependencies) for service in services.values()}
    upstream = _closure(target, reverse)
    downstream = _closure(target, forward)
    affected = upstream | downstream | {target}
    tier1 = sorted(service_id for service_id in affected if services[service_id].tier == 1)
    owners = sorted({services[service_id].owner for service_id in affected if services[service_id].owner})
    direct = sorted(reverse.get(target, set()))
    catalogue_findings = validate_services(services, findings)
    return Impact(
        target=target,
        upstream_dependents=tuple(sorted(upstream)),
        downstream_dependencies=tuple(sorted(downstream)),
        tier1_affected=tuple(tier1),
        owners=tuple(owners),
        direct_dependents=tuple(direct),
        catalog_findings=tuple(f"{item.service}: {item.code}" for item in catalogue_findings),
    )


def render_human(impact: Impact) -> str:
    lines = [f"Change impact: {impact.target}", ""]
    lines.append("Upstream dependents (could be affected): " + (", ".join(impact.upstream_dependents) or "none"))
    lines.append("Downstream dependencies (target needs): " + (", ".join(impact.downstream_dependencies) or "none"))
    lines.append("Tier-1 services affected: " + (", ".join(impact.tier1_affected) or "none"))
    lines.append("Owners to notify: " + (", ".join(impact.owners) or "none"))
    lines.append("Direct rollback boundary: " + (", ".join(impact.direct_dependents) or "none"))
    if impact.catalog_findings:
        lines.extend(["", "Catalog findings (resolve before scheduling):"])
        lines.extend(f"  - {finding}" for finding in impact.catalog_findings)
    lines.extend(["", "Read-only planning evidence; no change was scheduled."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compute the blast radius of a service change from the TOML service "
            "catalog. Read-only."
        ),
        epilog="Exit codes: 0 = impact computed, 1 = runtime or catalog error, 2 = bad usage.",
    )
    parser.add_argument("target", help="service id being changed")
    parser.add_argument("--catalog", type=Path, default=Path("services"), help="directory of service TOML files")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.catalog.is_dir():
        print(f"change_impact_report: not a directory: {args.catalog}", file=sys.stderr)
        return 1
    try:
        services, findings = load_services(args.catalog)
        impact = compute_impact(services, args.target, findings)
    except (OSError, ValueError) as exc:
        print(f"change_impact_report: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(impact), indent=2, sort_keys=True))
    else:
        print(render_human(impact))
    return 1 if impact.catalog_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
