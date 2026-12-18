#!/usr/bin/env python3
"""Read-only deployment gate for freeze windows, incidents, SLO burn, and approvals.

Evaluates a signed policy and a current-state JSON snapshot. It returns allow
or deny with evidence and never deploys, approves, or changes a ticket.

Example:
    python3 scripts/deploy_policy_gate.py --policy policy.json --input state.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__version__ = "1.0.0"
_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


@dataclass(frozen=True)
class Decision:
    decision: str
    change_id: str
    service: str
    checks: tuple[Check, ...]
    blockers: tuple[str, ...]


def _dt(value: object, name: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name} is not an ISO-8601 time") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _window_matches(window: dict, now: datetime) -> bool:
    zone = ZoneInfo(str(window.get("timezone") or "UTC"))
    local = now.astimezone(zone)
    days = [str(day).lower()[:3] for day in window.get("days", _DAYS)]
    if _DAYS[local.weekday()] not in days:
        return False
    try:
        start = time.fromisoformat(str(window["start"]))
        end = time.fromisoformat(str(window["end"]))
    except (KeyError, ValueError) as exc:
        raise ValueError("allowed window needs valid HH:MM start and end") from exc
    return start <= local.time().replace(tzinfo=None) < end


def evaluate(policy: dict, state: dict) -> Decision:
    """Evaluate policy rules against one state snapshot."""
    now = _dt(state.get("now"), "now")
    change = state.get("change")
    if not isinstance(change, dict):
        raise ValueError("state.change must be an object")
    change_id = str(change.get("id") or "unknown")
    service = str(change.get("service") or "unknown")
    checks: list[Check] = []

    approvals = [str(item) for item in state.get("approvals", [])]
    missing = [item for item in policy.get("required_approvals", []) if item not in approvals]
    checks.append(
        Check(
            "required-approvals",
            "block" if missing else "pass",
            "missing: " + ", ".join(missing) if missing else "all required approvals present",
        )
    )

    active_freeze = [
        item for item in policy.get("freeze_windows", [])
        if _dt(item.get("start"), "freeze.start") <= now < _dt(item.get("end"), "freeze.end")
    ]
    checks.append(
        Check(
            "change-freeze",
            "block" if active_freeze else "pass",
            "; ".join(str(item.get("reason") or "freeze window") for item in active_freeze)
            if active_freeze else "not in a freeze window",
        )
    )

    allowed = policy.get("allowed_windows", [])
    if allowed:
        matched = any(_window_matches(window, now) for window in allowed)
        checks.append(
            Check(
                "allowed-window",
                "pass" if matched else "block",
                "now is inside an allowed window" if matched else "now is outside all allowed windows",
            )
        )

    incidents = [item for item in state.get("incidents", []) if item.get("active")]
    deny_incident = bool(policy.get("deny_on_active_incident", True))
    if deny_incident and incidents:
        checks.append(
            Check(
                "active-incident",
                "block",
                "active: " + ", ".join(str(item.get("id") or "?") for item in incidents),
            )
        )
    else:
        checks.append(Check("active-incident", "pass", "no active blocking incident" if deny_incident else "policy allows incidents"))

    max_burn = policy.get("max_slo_burn")
    if max_burn is not None:
        for service_name, details in sorted((state.get("slo") or {}).items()):
            burn = details.get("burn_rate") if isinstance(details, dict) else details
            try:
                exceeded = float(burn) > float(max_burn)
            except (TypeError, ValueError):
                checks.append(Check("slo-burn", "block", f"{service_name}: invalid burn rate"))
                continue
            if exceeded:
                checks.append(
                    Check("slo-burn", "block", f"{service_name}: burn rate {burn} exceeds {max_burn}")
                )
        if not any(item.name == "slo-burn" for item in checks):
            checks.append(Check("slo-burn", "pass", f"all reported services below {max_burn}"))

    limit = policy.get("max_inflight_changes")
    if limit is not None:
        inflight = [
            item for item in state.get("inflight_changes", [])
            if str(item.get("id") or "") != change_id
        ]
        checks.append(
            Check(
                "inflight-changes",
                "block" if len(inflight) > int(limit) else "pass",
                f"{len(inflight)} in-flight change(s), limit {limit}",
            )
        )

    blockers = tuple(item.name for item in checks if item.status == "block")
    return Decision(
        "allow" if not blockers else "deny",
        change_id,
        service,
        tuple(checks),
        blockers,
    )


def render_human(decision: Decision) -> str:
    lines = [
        f"Deployment policy gate: {decision.decision.upper()}",
        f"Change: {decision.change_id} ({decision.service})",
        "",
    ]
    for check in decision.checks:
        lines.append(f"  [{check.status}] {check.name}: {check.detail}")
    lines.extend(
        [
            "",
            "Read-only decision. This helper never deploys, approves, or edits a ticket.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate a deployment against freeze, incident, SLO-burn, in-flight "
            "change, and approval policy. Read-only."
        ),
        epilog="Exit codes: 0 = allow, 1 = deny or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--policy", type=Path, required=True, help="policy JSON")
    parser.add_argument("--input", type=Path, required=True, help="current-state JSON snapshot")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        state = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(policy, dict) or not isinstance(state, dict):
            raise ValueError("policy and input must be JSON objects")
        decision = evaluate(policy, state)
    except (OSError, ValueError, json.JSONDecodeError, ZoneInfoNotFoundError) as exc:
        print(f"deploy_policy_gate: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(decision), indent=2, sort_keys=True))
    else:
        print(render_human(decision))
    return 0 if decision.decision == "allow" else 1


if __name__ == "__main__":
    raise SystemExit(main())
