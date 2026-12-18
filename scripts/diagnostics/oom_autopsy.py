#!/usr/bin/env python3
"""Explain recent Linux OOM kills from kernel logs and cgroup evidence.

Read-only. It reads kernel messages from journalctl (or a saved text file),
parses OOM killer lines, and optionally inspects cgroup v2 memory counters.

Examples:
    sudo python3 scripts/oom_autopsy.py
    sudo python3 scripts/oom_autopsy.py --since "2 hours ago"
    python3 scripts/oom_autopsy.py --file oom.log --json
    sudo python3 scripts/oom_autopsy.py --cgroup /system.slice/myapp.service
"""

from __future__ import annotations

import argparse
import json
import re
import socket
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

__version__ = "1.0.0"

PROC_VMSTAT = Path("/proc/vmstat")
CGROUP_ROOT = Path("/sys/fs/cgroup")

_KILLED = re.compile(r"Killed process\s+(?P<pid>\d+)\s+\((?P<name>[^)]+)\)(?P<rest>.*)")
_MEMORY = re.compile(r"(?P<key>total-vm|anon-rss|file-rss|shmem-rss):(?P<value>\d+)kB")
_UID = re.compile(r"\bUID:(?P<uid>\d+)\b")
_ISO_TS = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2}T\S+)")
_SYSLOG_TS = re.compile(r"^(?P<ts>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})")


@dataclass(frozen=True)
class OomEvent:
    timestamp: str | None
    pid: int | None
    process: str | None
    uid: int | None
    constraint: str | None
    cgroup: str | None
    total_vm_kb: int | None
    anon_rss_kb: int | None
    file_rss_kb: int | None
    shmem_rss_kb: int | None
    evidence_kind: str


@dataclass(frozen=True)
class CgroupEvidence:
    path: str
    events: dict[str, int]
    current_bytes: int | None
    peak_bytes: int | None
    max_value: str | None


def _timestamp(line: str) -> str | None:
    for pattern in (_ISO_TS, _SYSLOG_TS):
        match = pattern.match(line)
        if match:
            return match.group("ts")
    return None


def _oom_kill_fields(line: str) -> dict[str, str]:
    if "oom-kill:" not in line:
        return {}
    body = line.split("oom-kill:", 1)[1]
    fields: dict[str, str] = {}
    for item in body.split(","):
        if "=" in item:
            key, value = item.split("=", 1)
            fields[key.strip()] = value.strip()
    return fields


def _int_or_none(value: object) -> int | None:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def parse_oom_events(lines: Iterable[str]) -> list[OomEvent]:
    """Parse journal/dmesg lines into OOM kill records.

    Kernel logs can contain an ``oom-kill:`` key/value line, a ``Killed
    process ...`` line, or both. We merge metadata by PID. If only the
    key/value line exists, it is still emitted as an event.
    """
    pending: dict[int, dict[str, str]] = {}
    events: list[OomEvent] = []
    seen: set[tuple[int | None, str | None, str]] = set()

    def add(event: OomEvent) -> None:
        key = (event.pid, event.timestamp, event.evidence_kind)
        if key not in seen:
            seen.add(key)
            events.append(event)

    for line in lines:
        if "oom-kill:" in line:
            fields = _oom_kill_fields(line)
            pid = _int_or_none(fields.get("pid"))
            if pid is not None:
                fields["_timestamp"] = _timestamp(line) or ""
                pending[pid] = fields
            continue
        if "Killed process" not in line:
            continue
        match = _KILLED.search(line)
        if not match:
            continue
        pid = int(match.group("pid"))
        rest = match.group("rest")
        memory = {key: int(value) for key, value in _MEMORY.findall(rest)}
        uid_match = _UID.search(rest)
        meta = pending.pop(pid, {})
        uid = _int_or_none(meta.get("uid"))
        if uid is None and uid_match:
            uid = int(uid_match.group("uid"))
        constraint = meta.get("constraint")
        if not constraint and "memory cgroup out of memory" in line.lower():
            constraint = "MEMCG"
        add(
            OomEvent(
                timestamp=_timestamp(line) or meta.get("_timestamp") or None,
                pid=pid,
                process=match.group("name"),
                uid=uid,
                constraint=constraint,
                cgroup=meta.get("oom_memcg") or None,
                total_vm_kb=memory.get("total-vm"),
                anon_rss_kb=memory.get("anon-rss"),
                file_rss_kb=memory.get("file-rss"),
                shmem_rss_kb=memory.get("shmem-rss"),
                evidence_kind="killed-process",
            )
        )

    # Some kernels/loglevels produce only the compact oom-kill record.
    for pid, meta in pending.items():
        add(
            OomEvent(
                timestamp=meta.get("_timestamp") or None,
                pid=pid,
                process=meta.get("task"),
                uid=_int_or_none(meta.get("uid")),
                constraint=meta.get("constraint"),
                cgroup=meta.get("oom_memcg") or None,
                total_vm_kb=None,
                anon_rss_kb=None,
                file_rss_kb=None,
                shmem_rss_kb=None,
                evidence_kind="oom-kill-record",
            )
        )
    return events


def _read_optional_int(path: Path) -> int | None:
    try:
        return int(path.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


def read_cgroup_evidence(path: Path) -> CgroupEvidence | None:
    """Read cgroup v2 memory counters, returning None if nothing is readable."""
    if path.is_file() and path.name == "memory.events":
        path = path.parent
    events: dict[str, int] = {}
    try:
        for line in (path / "memory.events").read_text(encoding="ascii").splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1].isdigit():
                events[parts[0]] = int(parts[1])
    except OSError:
        return None
    current = _read_optional_int(path / "memory.current")
    peak = _read_optional_int(path / "memory.peak")
    try:
        max_value = (path / "memory.max").read_text(encoding="ascii").strip()
    except OSError:
        max_value = None
    return CgroupEvidence(str(path), events, current, peak, max_value)


def read_journal(since: str) -> list[str]:
    result = subprocess.run(
        ["journalctl", "-k", "--no-pager", "-o", "short-iso", "--since", since],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.stdout.splitlines()


def read_oom_kill_counter() -> int | None:
    """Return the kernel's lifetime oom_kill counter from /proc/vmstat."""
    try:
        for line in PROC_VMSTAT.read_text(encoding="ascii").splitlines():
            fields = line.split()
            if len(fields) == 2 and fields[0] == "oom_kill":
                return int(fields[1])
    except (OSError, ValueError):
        pass
    return None


def _human_kb(kb: int | None) -> str:
    return _human_bytes(None if kb is None else kb * 1024)


def _human_bytes(value: int | None) -> str:
    if value is None:
        return "unknown"
    if value < 1024:
        return f"{value} B"
    size = float(value)
    for unit in ("KiB", "MiB", "GiB", "TiB"):
        size /= 1024
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}"
    return f"{value} B"


def _interpret(event: OomEvent) -> str:
    if event.constraint and "MEMCG" in event.constraint.upper():
        return "Kernel evidence points to a cgroup memory limit being reached."
    if event.cgroup:
        return "Kernel evidence includes a cgroup path; inspect its memory limit."
    if event.constraint:
        return f"Kernel constraint is {event.constraint}; inspect host or policy limits."
    return "Kernel reports an OOM kill without a cgroup constraint; inspect host memory and logs."


def render_human(
    events: list[OomEvent],
    source: str,
    hostname: str,
    lifetime_kills: int | None,
    cgroup_evidence: list[CgroupEvidence],
) -> str:
    lines = [f"OOM autopsy: {hostname}", f"Source: {source}"]
    if lifetime_kills is not None:
        lines.append(f"Kernel lifetime oom_kill counter: {lifetime_kills}")
    lines.append("")
    if not events:
        lines.append("No OOM kill lines found in this source.")
        return "\n".join(lines)

    lines.append(f"{len(events)} OOM kill event(s) found.")
    for index, event in enumerate(events, 1):
        lines.extend(
            [
                "",
                f"[{index}] {event.timestamp or 'timestamp unknown'}",
                f"    process: {event.process or 'unknown'} (pid {event.pid}, uid {event.uid})",
                f"    constraint: {event.constraint or 'unknown'}",
                f"    cgroup: {event.cgroup or 'unknown'}",
                "    memory: "
                f"anon-rss {_human_kb(event.anon_rss_kb)}; "
                f"file-rss {_human_kb(event.file_rss_kb)}; "
                f"total-vm {_human_kb(event.total_vm_kb)}",
                f"    reading: {_interpret(event)}",
            ]
        )

    if cgroup_evidence:
        lines.extend(["", "Cgroup evidence:"])
        for evidence in cgroup_evidence:
            lines.append(f"  {evidence.path}")
            if evidence.events:
                lines.append(
                    "    memory.events: "
                    + ", ".join(f"{key}={value}" for key, value in sorted(evidence.events.items()))
                )
            lines.append(
                "    "
                f"current={_human_bytes(evidence.current_bytes)}; "
                f"peak={_human_bytes(evidence.peak_bytes)}; "
                f"max={evidence.max_value or 'unknown'}"
            )

    lines.extend(
        [
            "",
            "Next checks:",
            "  1. Compare memory.current and memory.peak with the documented limit.",
            "  2. Check recent workload, configuration, or deployment changes and memory-growth history.",
            "  3. Confirm whether the limit is intentional before raising it; identify why demand grew.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain recent Linux OOM kills from kernel logs and optional cgroup v2 "
            "memory evidence. Read-only."
        ),
        epilog="Exit codes: 0 = analysis completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument(
        "--since",
        default="24 hours ago",
        help='journalctl time window (default: "24 hours ago")',
    )
    parser.add_argument("--file", help="read saved journal text instead of calling journalctl; use - for stdin")
    parser.add_argument("--cgroup", help="cgroup v2 directory (for example /system.slice/foo.service)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.file:
            lines = (
                sys.stdin.read().splitlines()
                if args.file == "-"
                else Path(args.file).read_text(encoding="utf-8").splitlines()
            )
            source = args.file
        else:
            lines = read_journal(args.since)
            source = f"journalctl kernel log (since {args.since})"
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"oom_autopsy: cannot read kernel log: {exc}", file=sys.stderr)
        return 1

    events = parse_oom_events(lines)
    evidence: list[CgroupEvidence] = []
    seen_paths: set[str] = set()
    explicit = Path(args.cgroup) if args.cgroup else None
    candidates = [explicit] if explicit else []
    for event in events:
        if event.cgroup:
            candidate = CGROUP_ROOT / event.cgroup.lstrip("/")
            candidates.append(candidate)
    for candidate in candidates:
        if candidate is None or str(candidate) in seen_paths:
            continue
        seen_paths.add(str(candidate))
        item = read_cgroup_evidence(candidate)
        if item is not None:
            evidence.append(item)
    if explicit is not None and not evidence:
        print(f"oom_autopsy: no readable cgroup v2 memory.events at {explicit}", file=sys.stderr)

    lifetime = read_oom_kill_counter()
    if args.json:
        payload = {
            "hostname": socket.gethostname(),
            "source": source,
            "events": [asdict(event) for event in events],
            "cgroup_evidence": [asdict(item) for item in evidence],
            "lifetime_oom_kill": lifetime,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_human(events, source, socket.gethostname(), lifetime, evidence))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
