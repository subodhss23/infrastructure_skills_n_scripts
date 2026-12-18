#!/usr/bin/env python3
"""Check a requested workload's Kubernetes quota headroom before provisioning.

Reads ResourceQuota objects from kubectl (or a saved JSON export), compares
requested CPU, memory, storage, pods, and other quota-tracked resources with
hard minus used limits, and returns allow or deny. Read-only; never creates,
scales, or evicts anything.

Example:
    python3 scripts/capacity_quota_gate.py --namespace payments --request request.json
    python3 scripts/capacity_quota_gate.py --quota-file quota.json --request request.json --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

__version__ = "1.0.0"
_QUANTITY = re.compile(
    r"^\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*"
    r"(n|u|m|k|K|M|G|T|P|E|Ki|Mi|Gi|Ti|Pi|Ei)?\s*$"
)
_MULTIPLIERS = {
    None: Decimal(1),
    "n": Decimal("1e-9"),
    "u": Decimal("1e-6"),
    "m": Decimal("0.001"),
    "k": Decimal(1000),
    "K": Decimal(1000),
    "M": Decimal(1000) ** 2,
    "G": Decimal(1000) ** 3,
    "T": Decimal(1000) ** 4,
    "P": Decimal(1000) ** 5,
    "E": Decimal(1000) ** 6,
    "Ki": Decimal(1024),
    "Mi": Decimal(1024) ** 2,
    "Gi": Decimal(1024) ** 3,
    "Ti": Decimal(1024) ** 4,
    "Pi": Decimal(1024) ** 5,
    "Ei": Decimal(1024) ** 6,
}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    outcome: str
    resource: str
    requested: str
    headroom: str | None
    hard: str | None
    used: str | None
    quotas: tuple[str, ...]
    detail: str


def parse_quantity(value: str | int | float) -> Decimal:
    """Parse a Kubernetes resource quantity into a Decimal base unit."""
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    match = _QUANTITY.match(str(value))
    if not match:
        raise ValueError(f"invalid resource quantity {value!r}")
    try:
        number = Decimal(match.group(1))
    except InvalidOperation as exc:
        raise ValueError(f"invalid resource quantity {value!r}") from exc
    return number * _MULTIPLIERS[match.group(2)]


def load_request(path: Path) -> dict[str, str]:
    if path.suffix.lower() == ".toml":
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    else:
        raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("request must be an object of resource quantities")
    return {str(key): str(value) for key, value in raw.items()}


def quota_items(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("items"), list):
        return [item for item in payload["items"] if isinstance(item, dict)]
    if isinstance(payload, dict):
        return [payload]
    raise ValueError("quota JSON must be a ResourceQuota, list, or List with items")


def _quota_map(quota: dict, key: str) -> dict:
    status = quota.get("status") if isinstance(quota.get("status"), dict) else {}
    value = status.get(key)
    if not value:
        spec = quota.get("spec") if isinstance(quota.get("spec"), dict) else {}
        value = spec.get("hard", {}) if key == "hard" else {}
    return value if isinstance(value, dict) else {}


def evaluate(quotas: list[dict], request: dict[str, str]) -> list[Decision]:
    decisions: list[Decision] = []
    for resource, requested_raw in request.items():
        requested = parse_quantity(requested_raw)
        options: list[tuple[Decimal, dict, dict, str]] = []
        for quota in quotas:
            hard_map = _quota_map(quota, "hard")
            used_map = _quota_map(quota, "used")
            if resource not in hard_map:
                continue
            try:
                hard = parse_quantity(hard_map[resource])
                used = parse_quantity(used_map.get(resource, "0"))
            except ValueError:
                continue
            name = str((quota.get("metadata") or {}).get("name") or "?")
            options.append((hard - used, hard_map, used_map, name))
        if not options:
            decisions.append(
                Decision(False, "deny", resource, requested_raw, None, None, None, (), "resource is not covered by any ResourceQuota")
            )
            continue
        headroom, hard_map, used_map, quota_name = min(options, key=lambda item: item[0])
        ok = requested <= headroom
        decisions.append(
            Decision(
                ok,
                "allow" if ok else "deny",
                resource,
                requested_raw,
                str(headroom),
                str(hard_map.get(resource)),
                str(used_map.get(resource, "0")),
                (quota_name,),
                "requested fits within headroom" if ok else "requested exceeds available headroom",
            )
        )
    return decisions


def load_quotas_from_kubectl(namespace: str, context: str | None) -> list[dict]:
    if shutil.which("kubectl") is None:
        raise RuntimeError("kubectl is not installed")
    command = ["kubectl"]
    if context:
        command.extend(["--context", context])
    command.extend(["get", "resourcequota", "-n", namespace, "-o", "json"])
    result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "kubectl get resourcequota failed")
    try:
        return quota_items(json.loads(result.stdout))
    except (ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"kubectl returned invalid JSON: {exc}") from exc


def render_human(decisions: list[Decision]) -> str:
    allowed = all(item.allowed for item in decisions)
    lines = [f"Quota gate: {'ALLOW' if allowed else 'DENY'}"]
    for item in decisions:
        lines.append(
            f"  [{item.outcome}] {item.resource}: requested {item.requested}; "
            f"headroom {item.headroom or 'unknown'} (hard {item.hard or '?'}, used {item.used or '?'}) — {item.detail}"
        )
    lines.extend(
        [
            "",
            "Read-only preflight. Quota changes, scale-ups, and eviction require owner approval.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check Kubernetes ResourceQuota headroom for a requested set of "
            "resources. Read-only; exits 1 when the request does not fit."
        ),
        epilog="Exit codes: 0 = allow, 1 = deny or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--request", type=Path, required=True, help="JSON or TOML resource quantities to add")
    parser.add_argument("--namespace", "-n", help="namespace to query with kubectl")
    parser.add_argument("--context", help="kubectl context")
    parser.add_argument("--quota-file", type=Path, help="saved ResourceQuota JSON instead of querying kubectl")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.namespace and not args.quota_file:
        print("capacity_quota_gate: provide --namespace or --quota-file", file=sys.stderr)
        return 2
    try:
        request = load_request(args.request)
        if args.quota_file:
            quotas = quota_items(json.loads(args.quota_file.read_text(encoding="utf-8")))
        else:
            quotas = load_quotas_from_kubectl(args.namespace, args.context)
        decisions = evaluate(quotas, request)
    except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"capacity_quota_gate: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {"allowed": all(item.allowed for item in decisions), "decisions": [asdict(item) for item in decisions]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(decisions))
    return 0 if all(item.allowed for item in decisions) else 1


if __name__ == "__main__":
    raise SystemExit(main())
