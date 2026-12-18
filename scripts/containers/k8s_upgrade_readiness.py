#!/usr/bin/env python3
"""Gate a Kubernetes upgrade using a normalized cluster snapshot JSON.

Checks version step, node readiness, deprecated APIs, addon compatibility,
workload/PDB risk, backup restore, quota capacity, and rollback plan. Read-only;
it never patches, drains, or upgrades a cluster.

Example:
    python3 scripts/k8s_upgrade_readiness.py --snapshot upgrade-snapshot.json --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_VERSION = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    subject: str
    detail: str


@dataclass(frozen=True)
class Decision:
    ready: bool
    blockers: tuple[str, ...]
    warnings: tuple[str, ...]
    findings: tuple[Finding, ...]


def _version(value: object) -> tuple[int, int, int]:
    match = _VERSION.match(str(value or ""))
    if not match:
        raise ValueError(f"invalid Kubernetes version {value!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3) or 0)


def assess(snapshot: dict) -> Decision:
    findings: list[Finding] = []
    cluster = snapshot.get("cluster")
    if not isinstance(cluster, dict):
        raise ValueError("snapshot needs a cluster object")
    current = _version(cluster.get("current_version"))
    target = _version(cluster.get("target_version"))
    if target <= current:
        findings.append(Finding("block", "target-not-newer", "cluster", "target_version must be newer than current_version"))
    elif target[0] != current[0] or target[1] - current[1] > 1:
        findings.append(Finding("block", "unsupported-version-step", "cluster", "upgrade crosses more than one minor or major version"))

    for node in snapshot.get("nodes", []):
        name = str(node.get("name") or "node")
        if node.get("ready") is not True:
            findings.append(Finding("block", "node-not-ready", name, "node is not Ready"))
        try:
            version = _version(node.get("version"))
            if version not in {current, target}:
                findings.append(Finding("warn", "node-version-skew", name, f"node version {node.get('version')} is not current or target"))
        except ValueError:
            findings.append(Finding("block", "node-version-invalid", name, "node version cannot be parsed"))

    for api in snapshot.get("deprecated_apis", []):
        findings.append(
            Finding("block", "deprecated-api", str(api.get("owner") or "unknown"), f"{api.get('api')} has {api.get('instances', '?')} instance(s)")
        )
    for addon in snapshot.get("addons", []):
        name = str(addon.get("name") or "addon")
        if addon.get("compatible") is not True:
            findings.append(Finding("block", "addon-incompatible", str(addon.get("owner") or name), f"{name} is not marked compatible"))
        if not str(addon.get("owner") or "").strip():
            findings.append(Finding("block", "addon-owner-missing", name, "addon has no owner"))
    for workload in snapshot.get("workloads", []):
        name = f"{workload.get('namespace', '?')}/{workload.get('name', '?')}"
        if not str(workload.get("owner") or "").strip():
            findings.append(Finding("block", "workload-owner-missing", name, "workload has no owner"))
        if workload.get("replicas") is not None and int(workload["replicas"]) < 2:
            findings.append(Finding("block", "single-replica-workload", name, "workload has fewer than two replicas"))
        if workload.get("local_storage") is True:
            findings.append(Finding("block", "local-storage-workload", name, "workload uses node-local storage"))
        pdbs = workload.get("pdbs")
        if isinstance(pdbs, list) and any(item.get("allows_drain") is False for item in pdbs if isinstance(item, dict)):
            findings.append(Finding("block", "pdb-blocks-drain", name, "a PodDisruptionBudget may block drain"))
    backup = snapshot.get("backup")
    if not isinstance(backup, dict) or not str(backup.get("etcd_snapshot") or "").strip() or backup.get("restore_tested") is not True:
        findings.append(Finding("block", "backup-unproven", "cluster", "etcd snapshot or restore proof is missing"))
    if not str(snapshot.get("rollback_plan") or "").strip():
        findings.append(Finding("block", "rollback-plan-missing", "cluster", "rollback plan is not recorded"))
    if snapshot.get("quotas_sufficient") is not True:
        findings.append(Finding("block", "quota-insufficient", "cluster", "quota capacity is not confirmed"))
    blockers = tuple(f"{item.code}:{item.subject}" for item in findings if item.severity == "block")
    warnings = tuple(f"{item.code}:{item.subject}" for item in findings if item.severity == "warn")
    return Decision(not blockers, blockers, warnings, tuple(findings))


def render_human(decision: Decision) -> str:
    lines = [f"Kubernetes upgrade readiness: {'READY' if decision.ready else 'BLOCKED'}", ""]
    for item in decision.findings:
        lines.append(f"  [{item.severity}] {item.subject} [{item.code}]: {item.detail}")
    if not decision.findings:
        lines.append("  No blockers or warnings found in the snapshot.")
    lines.extend(["", "Read-only gate. No cluster object was modified."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate a normalized Kubernetes upgrade snapshot for version skew, "
            "nodes, deprecated APIs, addons, PDBs, backups, and rollback. Read-only."
        ),
        epilog="Exit codes: 0 = ready, 1 = blocked or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--snapshot", type=Path, required=True, help="normalized cluster upgrade snapshot JSON")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if not isinstance(snapshot, dict):
            raise ValueError("snapshot must be a JSON object")
        decision = assess(snapshot)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"k8s_upgrade_readiness: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(decision), indent=2, sort_keys=True))
    else:
        print(render_human(decision))
    return 0 if decision.ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
