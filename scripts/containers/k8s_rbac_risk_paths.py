#!/usr/bin/env python3
"""Find risky Kubernetes RBAC paths in a normalized RBAC and workload snapshot.

Evaluates role rules, bindings, subjects, and workload service accounts for
wildcard permissions, secret reads, pod creation, impersonation, bind, and
escalate paths. Read-only; never changes a cluster.

Example:
    python3 scripts/k8s_rbac_risk_paths.py --snapshot rbac-snapshot.json --json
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
    subject: str
    path: str
    owner: str
    detail: str


def _subject_label(subject: dict) -> str:
    kind = str(subject.get("kind") or "Subject")
    name = str(subject.get("name") or "?")
    namespace = subject.get("namespace")
    return f"{kind}:{namespace}/{name}" if namespace else f"{kind}:{name}"


def _risks(rule: dict) -> set[str]:
    api_groups = rule.get("apiGroups", []) or []
    resources = rule.get("resources", []) or []
    verbs = rule.get("verbs", []) or []
    resources = {str(item) for item in resources}
    verbs = {str(item) for item in verbs}
    risks: set[str] = set()
    if "*" in api_groups or "*" in resources or "*" in verbs:
        risks.add("wildcard-permissions")
    if (resources & {"secrets", "*"}) and (verbs & {"get", "list", "watch", "*"}):
        risks.add("secret-read")
    if (resources & {"pods", "*"}) and (verbs & {"create", "*"}):
        risks.add("pod-create")
    if "impersonate" in verbs:
        risks.add("impersonation")
    if "bind" in verbs:
        risks.add("rbac-bind")
    if "escalate" in verbs:
        risks.add("rbac-escalate")
    if (resources & {"serviceaccounts/token"}) and (verbs & {"create", "*"}):
        risks.add("serviceaccount-token-create")
    return risks


def analyze(snapshot: dict) -> list[Finding]:
    roles = snapshot.get("roles", [])
    bindings = snapshot.get("bindings", [])
    if not isinstance(roles, list) or not isinstance(bindings, list):
        raise ValueError("snapshot needs roles and bindings lists")
    role_index: dict[tuple[str, str | None, str], dict] = {}
    for role in roles:
        if not isinstance(role, dict):
            continue
        kind = str(role.get("kind") or "ClusterRole")
        metadata = role.get("metadata") or {}
        role_index[(kind, metadata.get("namespace"), str(metadata.get("name") or ""))] = role
    workload_map: dict[tuple[str | None, str], list[dict]] = {}
    for workload in snapshot.get("workloads", []):
        if not isinstance(workload, dict):
            continue
        key = (workload.get("namespace"), str(workload.get("serviceAccountName") or ""))
        workload_map.setdefault(key, []).append(workload)
    findings: list[Finding] = []
    for binding in bindings:
        if not isinstance(binding, dict):
            continue
        binding_kind = str(binding.get("kind") or "RoleBinding")
        metadata = binding.get("metadata") or {}
        namespace = metadata.get("namespace") if binding_kind == "RoleBinding" else None
        ref = binding.get("roleRef") or {}
        ref_kind = str(ref.get("kind") or "ClusterRole")
        ref_name = str(ref.get("name") or "")
        role = role_index.get((ref_kind, namespace if ref_kind == "Role" else None, ref_name))
        if role is None:
            if ref_name == "cluster-admin":
                risks = {"cluster-admin-binding"}
            else:
                continue
        else:
            risks = {"cluster-admin-binding"} if ref_name == "cluster-admin" else set()
            for rule in role.get("rules", []):
                if isinstance(rule, dict):
                    risks.update(_risks(rule))
        if not risks:
            continue
        binding_path = f"{binding_kind}:{metadata.get('namespace', '')}/{metadata.get('name', '')} -> {ref_kind}:{ref_name}"
        for subject in binding.get("subjects", []) or []:
            if not isinstance(subject, dict):
                continue
            label = _subject_label(subject)
            owners: list[str] = []
            if str(subject.get("kind")) == "ServiceAccount":
                workloads = workload_map.get((subject.get("namespace"), str(subject.get("name") or "")), [])
                owners = sorted({str(item.get("owner") or "unknown") for item in workloads})
            for code in sorted(risks):
                findings.append(
                    Finding(
                        "high",
                        code,
                        label,
                        binding_path,
                        ", ".join(owners) or "unknown",
                        f"subject can {code.replace('-', ' ')} via {ref_kind}/{ref_name}",
                    )
                )
    return sorted(findings, key=lambda item: (item.severity != "high", item.subject, item.code))


def render_human(findings: list[Finding]) -> str:
    lines = [f"Kubernetes RBAC risk paths: {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.subject} via {item.path} [{item.code}; owner={item.owner}]")
    if not findings:
        lines.append("No wildcard, admin, secret, pod-create, or escalation RBAC path found in the snapshot.")
    lines.extend(["", "Read-only analysis. No RBAC object was modified."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze a normalized Kubernetes RBAC snapshot for wildcard/admin, "
            "secret, pod-create, and escalation paths. Read-only."
        ),
        epilog="Exit codes: 0 = no findings, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--snapshot", type=Path, required=True, help="normalized RBAC + workload JSON")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        if not isinstance(snapshot, dict):
            raise ValueError("snapshot must be a JSON object")
        findings = analyze(snapshot)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"k8s_rbac_risk_paths: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"finding_count": len(findings), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
