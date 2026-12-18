#!/usr/bin/env python3
"""Read a Terraform/OpenTofu JSON plan and report risky changes.

Generate the input without applying:
    terraform show -json tfplan > plan.json
    tofu show -json tfplan > plan.json

The report is read-only and uses a small, explicit set of risk heuristics. It
does not replace policy-as-code review and never runs Terraform or applies a
plan.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Iterator

__version__ = "1.0.0"

_STATEFUL_MARKERS = (
    "db_instance",
    "database",
    "sql_instance",
    "sql_database",
    "cloud_sql",
    "dynamodb",
    "cosmosdb",
    "elasticache",
    "redis",
    "memcached",
    "bucket",
    "volume",
    "kms_key",
    "secretsmanager_secret",
    "key_vault",
    "elasticsearch",
    "opensearch",
    "kafka",
    "backup_vault",
)
_IAM_MARKERS = ("iam", "role_policy", "policy", "key_vault_access_policy")
_SEVERITY_ORDER = {"info": 0, "medium": 1, "high": 2}


@dataclass(frozen=True)
class Finding:
    severity: str
    category: str
    address: str
    detail: str


def change_kind(actions: Iterable[str]) -> str:
    """Normalize Terraform action lists into create/update/destroy/replace/no-op."""
    actions = tuple(actions)
    if not actions or actions == ("no-op",):
        return "no-op"
    if set(actions) == {"delete", "create"}:
        return "replace"
    if actions == ("create",):
        return "create"
    if actions == ("update",):
        return "update"
    if actions == ("delete",):
        return "destroy"
    return "+".join(actions)


def is_stateful(resource_type: str) -> bool:
    lowered = resource_type.lower()
    return any(marker in lowered for marker in _STATEFUL_MARKERS)


def _walk(value: object, path: str = "") -> Iterator[tuple[str, object]]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _walk(item, f"{path}.{key}" if path else str(key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk(item, f"{path}[{index}]")
    else:
        yield path, value


def _public_paths(after: object) -> list[str]:
    paths = []
    for path, value in _walk(after):
        if isinstance(value, str) and value.lower() in {"0.0.0.0/0", "::/0"}:
            paths.append(path)
    return paths


def _wildcard_paths(after: object) -> list[str]:
    paths = []
    for path, value in _walk(after):
        leaf = path.rsplit(".", 1)[-1].split("[", 1)[0].lower()
        if leaf in {"action", "resource", "principal"} and value == "*":
            paths.append(path)
    return paths


def analyze_plan(plan: dict) -> list[Finding]:
    """Apply deterministic heuristics to Terraform plan JSON."""
    findings: list[Finding] = []
    changes = plan.get("resource_changes") or []
    for change in changes:
        address = str(change.get("address") or change.get("name") or "(unknown)")
        resource_type = str(change.get("type") or "")
        details = change.get("change") or {}
        actions = details.get("actions") or []
        kind = change_kind(actions)
        before = details.get("before") or {}
        after = details.get("after") or {}
        stateful = is_stateful(resource_type)

        if kind == "replace" and stateful:
            findings.append(
                Finding("high", "stateful-replace", address, "stateful resource would be replaced")
            )
        elif kind == "destroy" and stateful:
            findings.append(
                Finding("high", "stateful-delete", address, "stateful resource would be destroyed")
            )
        elif kind in {"destroy", "replace"}:
            findings.append(Finding("medium", "resource-" + kind, address, "resource would be " + kind))
        elif kind == "update" and stateful:
            findings.append(Finding("medium", "stateful-update", address, "stateful resource updated in place"))

        public = _public_paths(after)
        if public and kind != "destroy":
            findings.append(
                Finding(
                    "high",
                    "public-exposure",
                    address,
                    "after-state contains " + ", ".join(public[:4]),
                )
            )

        wildcards = _wildcard_paths(after)
        if wildcards and kind != "destroy":
            findings.append(
                Finding(
                    "high",
                    "wildcard-access",
                    address,
                    "after-state grants wildcard at " + ", ".join(wildcards[:4]),
                )
            )

        # An IAM grant that is new or changed deserves review even without "*".
        if kind in {"create", "update"} and any(marker in resource_type.lower() for marker in _IAM_MARKERS):
            old_repr = json.dumps(before, sort_keys=True, default=str)
            new_repr = json.dumps(after, sort_keys=True, default=str)
            if kind == "create" or old_repr != new_repr:
                findings.append(
                    Finding("medium", "iam-change", address, "IAM or policy resource would change")
                )

    for output in plan.get("output_changes", {}).values():
        if not isinstance(output, dict) or output.get("actions") == ["no-op"]:
            continue
        address = str(output.get("address") or "output")
        if output.get("after_sensitive") or output.get("before_sensitive"):
            findings.append(
                Finding("medium", "sensitive-output", address, "sensitive output would change; value not shown")
            )

    return findings


def summarize(plan: dict, findings: Iterable[Finding]) -> dict[str, object]:
    findings = list(findings)
    kinds = Counter(
        change_kind(((change.get("change") or {}).get("actions") or []))
        for change in (plan.get("resource_changes") or [])
    )
    counts = Counter(item.severity for item in findings)
    return {
        "resource_changes": kinds,
        "findings_by_severity": dict(counts),
        "findings": [asdict(item) for item in findings],
    }


def render_human(plan: dict, findings: list[Finding]) -> str:
    kinds = Counter(
        change_kind(((change.get("change") or {}).get("actions") or []))
        for change in (plan.get("resource_changes") or [])
    )
    lines = [
        "Terraform/OpenTofu plan risk report",
        "Actions: " + ", ".join(f"{key}={value}" for key, value in sorted(kinds.items())),
        "",
    ]
    if not findings:
        lines.append("No risk findings from the built-in heuristics. Review the plan and policy-as-code too.")
        return "\n".join(lines)
    for severity in ("high", "medium"):
        selected = [item for item in findings if item.severity == severity]
        if not selected:
            continue
        lines.append(f"{severity.upper()} ({len(selected)})")
        for item in selected:
            lines.append(f"  [{item.category}] {item.address}: {item.detail}")
        lines.append("")
    lines.append("Heuristic review only: it does not apply or prove the plan.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Report risky Terraform/OpenTofu plan changes from `terraform show -json` "
            "output. Never applies the plan."
        ),
        epilog=(
            "Use --fail-on high or --fail-on medium to return 1 when a finding meets "
            "the threshold. Bad usage returns 2."
        ),
    )
    parser.add_argument("plan", help="path to plan JSON, or - for stdin")
    parser.add_argument(
        "--fail-on", choices=("none", "high", "medium"), default="none",
        help="return 1 if any finding meets this severity (default: none)",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        raw = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text(encoding="utf-8")
        plan = json.loads(raw)
        if not isinstance(plan, dict):
            raise ValueError("plan JSON must be an object")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"iac_plan_risk_report: {exc}", file=sys.stderr)
        return 1
    findings = analyze_plan(plan)
    if args.json:
        print(json.dumps(summarize(plan, findings), indent=2, sort_keys=True))
    else:
        print(render_human(plan, findings))
    if args.fail_on != "none":
        threshold = _SEVERITY_ORDER[args.fail_on]
        if any(_SEVERITY_ORDER[item.severity] >= threshold for item in findings):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
