#!/usr/bin/env python3
"""Join agent events into one chronological, redacted action timeline.

Accepts exported IdP, gateway/tool, cloud audit, and approval events for one
agent identity and time window. Reports time gaps and incomplete events.
Read-only; it does not modify any log or record.

Example:
    python3 scripts/agent_action_timeline.py --events events.json --actor agent-1
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

__version__ = "1.0.0"
_BEARER = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+")
_AWS_KEY = re.compile(r"\bAKIA[0-9A-Z]{16}\b")
_GITHUB = re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")


@dataclass(frozen=True)
class TimelineEvent:
    time: str
    source: str
    action: str
    target: str
    outcome: str
    request_id: str
    detail: str


@dataclass(frozen=True)
class TimelineGap:
    after: str
    before: str
    minutes: float


@dataclass(frozen=True)
class Timeline:
    actor: str
    events: tuple[TimelineEvent, ...]
    gaps: tuple[TimelineGap, ...]
    warnings: tuple[str, ...]
    included: int
    excluded: int


def redact(text: object) -> str:
    value = str(text or "")
    value = _BEARER.sub(r"\1[REDACTED]", value)
    value = _AWS_KEY.sub("[REDACTED-AWS-KEY]", value)
    return _GITHUB.sub("[REDACTED-GITHUB-TOKEN]", value)


def _parse_time(value: object, label: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{label} is not a valid ISO-8601 time") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def build_timeline(
    payload: dict,
    *,
    actor: str,
    start: datetime | None = None,
    end: datetime | None = None,
    gap_minutes: float = 30.0,
) -> Timeline:
    events = payload.get("events")
    if not isinstance(events, list):
        raise ValueError("events export must be an object with an events list")
    included: list[tuple[datetime, int, TimelineEvent]] = []
    warnings: list[str] = []
    seen_ids: set[str] = set()
    excluded = 0
    for index, raw in enumerate(events, 1):
        if not isinstance(raw, dict):
            warnings.append(f"row {index}: not an object; skipped")
            continue
        if str(raw.get("actor") or "") != actor:
            excluded += 1
            continue
        try:
            moment = _parse_time(raw.get("time"), f"row {index} time")
        except ValueError as exc:
            warnings.append(f"{exc}; skipped")
            continue
        if start and moment < start:
            excluded += 1
            continue
        if end and moment >= end:
            excluded += 1
            continue
        event_id = str(raw.get("id") or "")
        if event_id and event_id in seen_ids:
            warnings.append(f"row {index}: duplicate event id {event_id!r}")
        seen_ids.add(event_id)
        source = str(raw.get("source") or "unknown")
        action = str(raw.get("action") or "unknown")
        if source == "unknown":
            warnings.append(f"row {index}: source is missing")
        if action == "unknown":
            warnings.append(f"row {index}: action is missing")
        included.append(
            (
                moment,
                index,
                TimelineEvent(
                    moment.isoformat(),
                    source,
                    action,
                    redact(raw.get("target")),
                    redact(raw.get("outcome")),
                    str(raw.get("request_id") or ""),
                    redact(raw.get("detail")),
                ),
            )
        )
    included.sort(key=lambda item: (item[0], item[1]))
    gaps: list[TimelineGap] = []
    for previous, current in zip(included, included[1:]):
        minutes = (current[0] - previous[0]).total_seconds() / 60
        if minutes > gap_minutes:
            gaps.append(TimelineGap(previous[2].time, current[2].time, round(minutes, 1)))
    return Timeline(
        actor,
        tuple(item[2] for item in included),
        tuple(gaps),
        tuple(warnings),
        len(included),
        excluded,
    )


def render_human(timeline: Timeline) -> str:
    lines = [f"Agent action timeline: {timeline.actor} ({timeline.included} event(s))"]
    for item in timeline.events:
        lines.append(f"  {item.time} {item.source}/{item.action} target={item.target or '-'} outcome={item.outcome or '-'} request={item.request_id or '-'}")
        if item.detail:
            lines.append(f"    {item.detail}")
    for gap in timeline.gaps:
        lines.append(f"  GAP {gap.minutes} min: {gap.after} -> {gap.before}")
    for warning in timeline.warnings:
        lines.append(f"  WARNING: {warning}")
    lines.extend(["", "Read-only timeline. Logs were not modified."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Join exported agent events into a chronological, redacted timeline "
            "with gaps and incomplete-event warnings. Read-only."
        ),
        epilog="Exit codes: 0 = timeline built, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--events", type=Path, required=True, help="exported events JSON")
    parser.add_argument("--actor", required=True, help="agent identity to include")
    parser.add_argument("--start", help="inclusive ISO-8601 window start")
    parser.add_argument("--end", help="exclusive ISO-8601 window end")
    parser.add_argument("--gap-minutes", type=float, default=30.0, help="report gaps larger than this (default: 30)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.events.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("events export must be a JSON object")
        start = _parse_time(args.start, "--start") if args.start else None
        end = _parse_time(args.end, "--end") if args.end else None
        if start and end and start >= end:
            raise ValueError("--start must be before --end")
        timeline = build_timeline(payload, actor=args.actor, start=start, end=end, gap_minutes=args.gap_minutes)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"agent_action_timeline: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(timeline), indent=2, sort_keys=True))
    else:
        print(render_human(timeline))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
