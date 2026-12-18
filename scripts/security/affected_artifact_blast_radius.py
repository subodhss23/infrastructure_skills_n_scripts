#!/usr/bin/env python3
"""Find workloads and hosts affected by a CVE, package, digest, or dependency.

Queries a normalized SBOM/running-artifact inventory and returns affected
assets, owners, services, evidence links, and component-level fix versions.
Read-only; it never remediates an asset.

Example:
    python3 scripts/affected_artifact_blast_radius.py --inventory sbom.json --kind cve --query CVE-2026-0001
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class MatchedComponent:
    name: str
    version: str
    fixed_version: str
    remediation: str
    evidence: str


@dataclass(frozen=True)
class AffectedAsset:
    id: str
    kind: str
    owner: str
    service: str
    image_digest: str
    evidence: str
    matched_components: tuple[MatchedComponent, ...]


def _component_matches(component: dict, kind: str, query: str) -> bool:
    needle = query.casefold()
    if kind == "cve":
        return any(str(item).casefold() == needle for item in component.get("cves", []))
    if kind == "package":
        return str(component.get("name") or "").casefold() == needle
    if kind == "dependency":
        return needle in {str(component.get("name") or "").casefold(), str(component.get("dependency") or "").casefold()}
    return str(component.get("digest") or "").casefold() == needle


def blast_radius(payload: dict, *, kind: str, query: str) -> tuple[list[AffectedAsset], list[str]]:
    assets = payload.get("assets")
    if not isinstance(assets, list):
        raise ValueError("inventory must be an object with an assets list")
    affected: list[AffectedAsset] = []
    warnings: list[str] = []
    for index, asset in enumerate(assets):
        if not isinstance(asset, dict):
            continue
        asset_id = str(asset.get("id") or f"asset-{index + 1}")
        matched: list[MatchedComponent] = []
        for component in asset.get("components", []):
            if isinstance(component, dict) and _component_matches(component, kind, query):
                matched.append(
                    MatchedComponent(
                        str(component.get("name") or "unknown"),
                        str(component.get("version") or ""),
                        str(component.get("fixed_version") or ""),
                        str(component.get("remediation") or ""),
                        str(component.get("evidence") or ""),
                    )
                )
        if kind == "digest" and str(asset.get("image_digest") or "").casefold() == query.casefold():
            matched.append(MatchedComponent("image", "", "", "", str(asset.get("evidence") or "")))
        if matched:
            evidence = str(asset.get("evidence") or "")
            if not evidence and not all(item.evidence for item in matched):
                warnings.append(f"{asset_id}: no evidence link recorded")
            affected.append(
                AffectedAsset(
                    asset_id,
                    str(asset.get("kind") or "asset"),
                    str(asset.get("owner") or "unknown"),
                    str(asset.get("service") or "unknown"),
                    str(asset.get("image_digest") or ""),
                    evidence,
                    tuple(matched),
                )
            )
    return sorted(affected, key=lambda item: item.id), warnings


def suggested_fixes(affected: list[AffectedAsset]) -> list[str]:
    fixes: set[str] = set()
    for asset in affected:
        for component in asset.matched_components:
            if component.fixed_version:
                fixes.add(f"{component.name}>={component.fixed_version}")
            if component.remediation:
                fixes.add(component.remediation)
    return sorted(fixes)


def render_human(kind: str, query: str, affected: list[AffectedAsset], warnings: list[str]) -> str:
    lines = [f"Artifact blast radius: {kind} {query} -> {len(affected)} affected asset(s)"]
    owners = sorted({asset.owner for asset in affected})
    services = sorted({asset.service for asset in affected})
    if owners:
        lines.append("Owners: " + ", ".join(owners))
    if services:
        lines.append("Services: " + ", ".join(services))
    for asset in affected:
        lines.append(f"  {asset.id} ({asset.kind}) owner={asset.owner} service={asset.service} evidence={asset.evidence or '-'}")
        for component in asset.matched_components:
            lines.append(
                f"    {component.name} {component.version} fixed={component.fixed_version or '-'} "
                f"remediation={component.remediation or '-'}"
            )
    for fix in suggested_fixes(affected):
        lines.append(f"  suggested fix: {fix}")
    lines.extend(f"  warning: {warning}" for warning in warnings)
    lines.append("Read-only; no artifact or host was changed.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Query a normalized SBOM/running-artifact inventory for affected "
            "workloads/hosts, owners, evidence, and fix versions. Read-only."
        ),
        epilog="Exit codes: 0 = query completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--inventory", type=Path, required=True, help="SBOM/running artifact inventory JSON")
    parser.add_argument("--kind", choices=("cve", "package", "digest", "dependency"), required=True)
    parser.add_argument("--query", required=True, help="CVE id, package, dependency, or image digest to look for")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.inventory.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("inventory must be a JSON object")
        affected, warnings = blast_radius(payload, kind=args.kind, query=args.query)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"affected_artifact_blast_radius: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "kind": args.kind,
                    "query": args.query,
                    "affected_count": len(affected),
                    "affected": [asdict(item) for item in affected],
                    "suggested_fixes": suggested_fixes(affected),
                    "warnings": warnings,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(args.kind, args.query, affected, warnings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
