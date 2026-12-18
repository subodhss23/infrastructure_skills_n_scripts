#!/usr/bin/env python3
"""Compare two normalized cloud IAM snapshots for newly granted privileges.

Reports added wildcard/admin grants, privilege-escalation-capable actions,
and new trust across accounts. Shows the exact added policy statement.
Read-only; snapshots are normalized JSON, not provider credentials.

Example:
    python3 scripts/cloud_iam_privilege_diff.py --before old.json --after new.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_ESCALATION_ACTIONS = {
    "iam:attachrolepolicy",
    "iam:putrolepolicy",
    "iam:createpolicyversion",
    "iam:setdefaultpolicyversion",
    "iam:createaccesskey",
    "iam:passrole",
    "sts:assumerole",
}
_ACCOUNT = re.compile(r"arn:aws(?:-us-gov|-cn)?:iam::(\d{12}):")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    role: str
    detail: str
    statement: str = ""


def _normal_statement(statement: dict) -> dict:
    raw_actions = statement.get("actions", statement.get("Action", []))
    raw_resources = statement.get("resources", statement.get("Resource", []))
    actions = [raw_actions] if isinstance(raw_actions, str) else list(raw_actions or [])
    resources = [raw_resources] if isinstance(raw_resources, str) else list(raw_resources or [])
    return {
        "effect": str(statement.get("effect", statement.get("Effect", "Allow"))).lower(),
        "actions": sorted(str(item) for item in actions),
        "resources": sorted(str(item) for item in resources),
        "principal": statement.get("principal", statement.get("Principal")),
        "conditions": statement.get("conditions", statement.get("Condition")),
    }


def _principal_list(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [str(item) for group in value.values() if isinstance(group, list) for item in group]
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def _role_view(snapshot: dict) -> dict[str, dict]:
    roles = snapshot.get("roles")
    if not isinstance(roles, dict):
        raise ValueError("snapshot must be an object with a roles map")
    view: dict[str, dict] = {}
    for role, body in roles.items():
        if not isinstance(body, dict):
            raise ValueError(f"role {role!r} must be an object")
        statements = body.get("statements", [])
        if not isinstance(statements, list):
            raise ValueError(f"role {role!r} statements must be a list")
        view[str(role)] = {
            "statements": [json.dumps(_normal_statement(item), sort_keys=True) for item in statements if isinstance(item, dict)],
            "trust": set(_principal_list(body.get("trusted_principals", []))),
            "trust_external": set(_principal_list(body.get("trusted_external_principals", []))),
        }
    return view


def compare(before: dict, after: dict) -> list[Finding]:
    old, new = _role_view(before), _role_view(after)
    account = str(after.get("account") or "")
    findings: list[Finding] = []
    for role in sorted(set(new) | set(old)):
        new_role = new.get(role, {"statements": [], "trust": set(), "trust_external": set()})
        old_role = old.get(role, {"statements": [], "trust": set(), "trust_external": set()})
        for statement_text in sorted(set(new_role["statements"]) - set(old_role["statements"])):
            statement = json.loads(statement_text)
            if statement["effect"] != "allow":
                continue
            actions = [item.lower() for item in statement["actions"]]
            if any("*" in action for action in actions):
                findings.append(
                    Finding("high", "wildcard-action-granted", role, "; ".join(statement["actions"]), statement_text)
                )
            if any(action in _ESCALATION_ACTIONS for action in actions):
                findings.append(
                    Finding("high", "privilege-escalation-capability", role, "; ".join(statement["actions"]), statement_text)
                )
            if statement["resources"] == ["*"] and any(action.endswith(":*") or "*" in action for action in actions):
                findings.append(Finding("high", "wildcard-resource-granted", role, "Allow on all resources", statement_text))
        for principal in sorted(new_role["trust"] - old_role["trust"]):
            match = _ACCOUNT.search(principal)
            cross = principal in new_role["trust_external"] or (match is not None and account and match.group(1) != account)
            findings.append(
                Finding(
                    "high" if cross else "medium",
                    "cross-account-trust-added" if cross else "trust-added",
                    role,
                    principal,
                )
            )
    return findings


def render_human(findings: list[Finding]) -> str:
    lines = [f"Cloud IAM privilege diff: {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.role} [{item.code}]: {item.detail}")
        if item.statement:
            lines.append(f"    statement: {item.statement}")
    if not findings:
        lines.append("No newly granted wildcard, escalation, or trust principals found.")
    lines.extend(["", "Read-only change review. No IAM policy was modified."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compare two normalized cloud IAM snapshots for newly added "
            "wildcard/admin actions, escalation capabilities, and trust."
        ),
        epilog="Exit codes: 0 = no new privilege findings, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--before", type=Path, required=True, help="previous IAM snapshot JSON")
    parser.add_argument("--after", type=Path, required=True, help="new IAM snapshot JSON")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        before = json.loads(args.before.read_text(encoding="utf-8"))
        after = json.loads(args.after.read_text(encoding="utf-8"))
        if not isinstance(before, dict) or not isinstance(after, dict):
            raise ValueError("before and after must be JSON objects")
        findings = compare(before, after)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"cloud_iam_privilege_diff: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"finding_count": len(findings), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
