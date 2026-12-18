#!/usr/bin/env python3
"""Inventory AI-agent and automation identities from a metadata export.

Reports ownerless agents, stale credentials, unused identities, missing
approval paths, and broad/wildcard tool scopes. Metadata only; never exports
secrets or changes permissions.

Example:
    python3 scripts/agent_permission_inventory.py --export agents.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    agent: str
    detail: str


def _date(value: object) -> date | None:
    if isinstance(value, date):
        return value
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def assess(payload: dict, *, today: date, max_age_days: int = 90, unused_days: int = 30) -> list[Finding]:
    agents = payload.get("agents")
    if not isinstance(agents, list) or not all(isinstance(item, dict) for item in agents):
        raise ValueError("export must be an object with an agents list")
    findings: list[Finding] = []
    seen: set[str] = set()
    for index, agent in enumerate(agents):
        agent_id = str(agent.get("id") or f"agent-{index + 1}")
        if agent_id in seen:
            findings.append(Finding("error", "duplicate-id", agent_id, "duplicate agent id"))
        seen.add(agent_id)
        if not str(agent.get("owner") or "").strip():
            findings.append(Finding("error", "owner-missing", agent_id, "agent has no named owner"))
        if not str(agent.get("purpose") or "").strip():
            findings.append(Finding("warning", "purpose-missing", agent_id, "agent has no purpose"))
        if not str(agent.get("approval_path") or "").strip():
            findings.append(Finding("error", "approval-path-missing", agent_id, "no human approval path is recorded"))
        last_used = _date(agent.get("last_used"))
        if last_used is None:
            findings.append(Finding("warning", "usage-unknown", agent_id, "last_used is missing or invalid"))
        elif last_used > today:
            findings.append(Finding("error", "future-last-used", agent_id, "last_used is in the future"))
        elif (today - last_used).days > unused_days:
            findings.append(Finding("warning", "unused-agent", agent_id, f"last used {(today - last_used).days} days ago"))
        credentials = agent.get("credentials")
        if not isinstance(credentials, list) or not credentials:
            findings.append(Finding("warning", "no-credentials", agent_id, "no credential metadata recorded"))
            continue
        for credential in credentials:
            if not isinstance(credential, dict):
                continue
            kind = str(credential.get("type") or "unknown")
            try:
                age = int(credential.get("age_days"))
                if age < 0:
                    raise ValueError
            except (TypeError, ValueError):
                findings.append(Finding("error", "invalid-credential-age", agent_id, f"{kind}: age_days must be a non-negative integer"))
                age = None
            if age is not None and age > max_age_days:
                findings.append(Finding("error", "stale-credential", agent_id, f"{kind} is {age} days old (limit {max_age_days})"))
            scopes = credential.get("scopes")
            if not isinstance(scopes, list) or not scopes:
                findings.append(Finding("warning", "missing-scopes", agent_id, f"{kind}: no scope metadata"))
                continue
            for scope in scopes:
                text = str(scope).lower()
                if "*" in text or text in {"all", "admin", "root"} or text.endswith((":admin", ":owner")):
                    findings.append(Finding("error", "broad-scope", agent_id, f"{kind}: overbroad scope {scope!r}"))
    return findings


def render_human(findings: list[Finding], agent_count: int) -> str:
    lines = [f"Agent permission inventory: {agent_count} agent(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.agent} [{item.code}]: {item.detail}")
    if not findings:
        lines.append("All agents are owned, current, and have bounded credentials and approval paths.")
    lines.append("Metadata only; no secret values were exported.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory agent identities, credential age, scopes, usage, and "
            "approval paths from a metadata export. Read-only."
        ),
        epilog="Exit codes: 0 = clean, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--export", type=Path, required=True, help="agent metadata JSON export")
    parser.add_argument("--today", type=date.fromisoformat, help="override today (YYYY-MM-DD)")
    parser.add_argument("--max-age-days", type=int, default=90)
    parser.add_argument("--unused-days", type=int, default=30)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.export.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("export must be a JSON object")
        findings = assess(payload, today=args.today or date.today(), max_age_days=args.max_age_days, unused_days=args.unused_days)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"agent_permission_inventory: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"agent_count": len(payload["agents"]), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(payload["agents"])))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
