#!/usr/bin/env python3
"""Explain the next runs of a cron expression or a systemd calendar timer.

Cron mode is pure Python and timezone-aware. systemd mode delegates to
`systemd-analyze calendar` (the expression uses the host timezone).

Examples:
    python3 scripts/cron_explainer.py "*/15 * * * *" --timezone UTC
    python3 scripts/cron_explainer.py "0 2 * * 1-5" --count 3 --json
    python3 scripts/cron_explainer.py "Mon *-*-* 02:00:00" --systemd
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__version__ = "1.0.0"
_MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}
_MONTHS = {name: i + 1 for i, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
)}
_DAYS = {name: i for i, name in enumerate(("sun", "mon", "tue", "wed", "thu", "fri", "sat"))}


@dataclass(frozen=True)
class CronSpec:
    expression: str
    minute: frozenset[int]
    hour: frozenset[int]
    day: frozenset[int]
    month: frozenset[int]
    weekday: frozenset[int]
    day_any: bool
    weekday_any: bool


def _parse_value(token: str, names: dict[str, int]) -> int:
    lowered = token.lower()
    if lowered in names:
        return names[lowered]
    return int(lowered)


def _field(expression: str, low: int, high: int, names: dict[str, int]) -> frozenset[int]:
    values: set[int] = set()
    for part in expression.lower().split(","):
        step = 1
        if "/" in part:
            part, step_text = part.split("/", 1)
            step = int(step_text)
            if step < 1:
                raise ValueError("step must be positive")
        if part in {"*", "?"}:
            start, end = low, high
        elif "-" in part:
            start_text, end_text = part.split("-", 1)
            start, end = _parse_value(start_text, names), _parse_value(end_text, names)
        else:
            start = end = _parse_value(part, names)
        if not low <= start <= high or not low <= end <= high or start > end:
            raise ValueError(f"field value out of range: {part!r}")
        values.update(range(start, end + 1, step))
    if not values:
        raise ValueError("empty cron field")
    return frozenset(values)


def parse_cron(expression: str) -> CronSpec:
    """Parse a standard 5-field cron expression (no @reboot)."""
    original = expression.strip()
    expression = _MACROS.get(original.lower(), original)
    fields = expression.split()
    if len(fields) != 5:
        raise ValueError("cron expressions need exactly five fields")
    minutes = _field(fields[0], 0, 59, {})
    hours = _field(fields[1], 0, 23, {})
    days = _field(fields[2], 1, 31, {})
    months = _field(fields[3], 1, 12, _MONTHS)
    raw_weekdays = _field(fields[4], 0, 7, _DAYS)
    weekdays = frozenset(0 if item == 7 else item for item in raw_weekdays)
    return CronSpec(
        original,
        minutes,
        hours,
        days,
        months,
        weekdays,
        fields[2].strip() == "*",
        fields[4].strip() == "*",
    )


def _day_matches(spec: CronSpec, moment: datetime) -> bool:
    day = moment.day in spec.day
    cron_weekday = (moment.weekday() + 1) % 7  # Python Monday=0; cron Sunday=0
    weekday = cron_weekday in spec.weekday
    if spec.day_any and spec.weekday_any:
        return True
    if spec.day_any:
        return weekday
    if spec.weekday_any:
        return day
    return day or weekday


def next_runs(spec: CronSpec, start: datetime, *, count: int = 5) -> list[str]:
    """Return the next matching local instants as offset-aware ISO strings."""
    if count < 1:
        raise ValueError("count must be at least 1")
    if start.tzinfo is None:
        raise ValueError("start must be timezone-aware")
    tz = start.tzinfo
    # Start at the first whole minute after the supplied instant.
    cursor = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    limit = 366 * (count + 2)
    end_ts = int(cursor.timestamp()) + limit * 86400
    timestamp = int(cursor.timestamp())
    matches: list[str] = []
    while timestamp <= end_ts and len(matches) < count:
        moment = datetime.fromtimestamp(timestamp, tz)
        if (
            moment.month in spec.month
            and moment.hour in spec.hour
            and moment.minute in spec.minute
            and _day_matches(spec, moment)
        ):
            matches.append(moment.isoformat())
        timestamp += 60
    if len(matches) < count:
        raise ValueError(f"fewer than {count} matches found within {limit} days")
    return matches


def parse_cron_file(text: str) -> list[tuple[str, str]]:
    """Read user-crontab style lines; return (expression, command) pairs."""
    entries: list[tuple[str, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("@reboot"):
            continue
        if line.startswith("@"):
            parts = line.split(None, 1)
            if len(parts) == 2:
                entries.append((parts[0], parts[1]))
            continue
        fields = line.split(None, 5)
        if len(fields) == 6 and "=" not in fields[0]:
            entries.append((" ".join(fields[:5]), fields[5]))
    return entries


def _system_timezone() -> ZoneInfo | timezone:
    try:
        name = Path("/etc/timezone").read_text(encoding="ascii").strip()
        if name:
            return ZoneInfo(name)
    except (OSError, ZoneInfoNotFoundError):
        pass
    try:
        link = Path("/etc/localtime").resolve()
        text = str(link)
        if "zoneinfo/" in text:
            return ZoneInfo(text.split("zoneinfo/", 1)[1])
    except (OSError, ZoneInfoNotFoundError):
        pass
    return datetime.now().astimezone().tzinfo or timezone.utc


def parse_systemd_calendar(text: str) -> list[str]:
    """Extract displayed 'Next elapse' lines from systemd-analyze calendar."""
    matches = re.findall(r"Next elapse:\s*(.+)", text)
    return [item.strip() for item in matches]


def systemd_runs(expression: str, count: int) -> list[str]:
    if shutil.which("systemd-analyze") is None:
        raise RuntimeError("systemd-analyze is not installed")
    result = subprocess.run(
        ["systemd-analyze", "calendar", f"--iterations={count}", expression],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "systemd-analyze calendar failed")
    values = parse_systemd_calendar(result.stdout)
    if not values:
        raise RuntimeError("systemd-analyze returned no next-elapse records")
    return values


def _parse_from(value: str | None, tz: ZoneInfo | timezone) -> datetime:
    if not value:
        return datetime.now(tz)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(tz) if parsed.tzinfo else parsed.replace(tzinfo=tz)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Show the next cron or systemd-calendar runs with timezone and DST awareness. "
            "Read-only; it never edits cron or timers."
        ),
        epilog=(
            "Examples: '*/15 * * * *' --timezone UTC; 'Mon *-*-* 02:00:00' --systemd. "
            "Exit codes: 0 = success, 1 = runtime error, 2 = bad usage."
        ),
    )
    parser.add_argument("expression", nargs="?", help="cron expression or systemd OnCalendar expression")
    parser.add_argument("--file", type=Path, help="user-crontab style file to explain")
    parser.add_argument("--systemd", action="store_true", help="treat expression as a systemd calendar expression")
    parser.add_argument("--count", type=int, default=5, help="number of next runs (default: 5)")
    parser.add_argument("--timezone", help="IANA timezone such as UTC or America/Los_Angeles")
    parser.add_argument("--from", dest="start", help="ISO start instant; default: now")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if bool(args.expression) == bool(args.file):
        print("cron_explainer: provide one expression or --file", file=sys.stderr)
        return 2
    if args.count < 1:
        print("cron_explainer: --count must be at least 1", file=sys.stderr)
        return 2
    try:
        if args.timezone:
            tz: ZoneInfo | timezone = ZoneInfo(args.timezone)
        else:
            tz = _system_timezone()
        start = _parse_from(args.start, tz)
        if args.file:
            items = parse_cron_file(args.file.read_text(encoding="utf-8"))
            output = [
                {
                    "expression": expression,
                    "command": command,
                    "next": next_runs(parse_cron(expression), start, count=args.count),
                }
                for expression, command in items
            ]
            if args.json:
                print(json.dumps({"timezone": str(tz), "schedules": output}, indent=2))
            else:
                for item in output:
                    print(f"{item['expression']}  {item['command']}")
                    print("  " + " | ".join(item["next"]))
        elif args.systemd:
            values = systemd_runs(args.expression, args.count)
            if args.json:
                print(json.dumps({"expression": args.expression, "next": values}, indent=2))
            else:
                print("\n".join(values))
        else:
            spec = parse_cron(args.expression)
            values = next_runs(spec, start, count=args.count)
            if args.json:
                print(json.dumps({"expression": spec.expression, "timezone": str(tz), "next": values}, indent=2))
            else:
                print(f"Expression: {spec.expression}")
                print(f"Timezone: {tz}")
                print("\n".join(f"  {value}" for value in values))
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, ZoneInfoNotFoundError) as exc:
        print(f"cron_explainer: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
