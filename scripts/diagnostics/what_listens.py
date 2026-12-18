#!/usr/bin/env python3
"""Show which local process and service own each listening socket.

Read-only Linux diagnostic. It reads /proc/net/* and /proc/<pid>/fd directly,
then joins sockets to processes, cgroups, systemd units, and container IDs.

Examples:
    sudo python3 scripts/what_listens.py
    python3 scripts/what_listens.py --json

Requires Linux procfs. Some process owners are only visible to root.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import struct
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Iterable

__version__ = "1.0.0"

PROC = Path("/proc")


@dataclass(frozen=True)
class Owner:
    pid: int
    process: str
    uid: int | None
    cgroup: str | None
    unit: str | None
    container: str | None


@dataclass(frozen=True)
class Listener:
    protocol: str
    address: str
    port: int
    inode: str
    owners: tuple[Owner, ...] = ()


_CONTAINER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("docker", re.compile(r"(?:^|/)docker-([0-9a-f]{12,64})\.scope$")),
    ("docker", re.compile(r"^/docker/([0-9a-f]{12,64})(?:/|$)")),
    ("podman", re.compile(r"libpod(?:-payload)?-([0-9a-f]{12,64})\.scope$")),
    ("containerd", re.compile(r"cri-containerd-([0-9a-f]{12,64})\.scope$")),
    ("cri-o", re.compile(r"crio-([0-9a-f]{12,64})\.scope$")),
)


def _decode_ipv4(value: str) -> str:
    """Decode the little-endian IPv4 hex format used by /proc/net."""
    if len(value) != 8:
        raise ValueError("an IPv4 proc address has exactly 8 hex digits")
    return socket.inet_ntoa(struct.pack("<I", int(value, 16)))


def _decode_ipv6(value: str) -> str:
    """Decode /proc/net/tcp6's four little-endian 32-bit words."""
    if len(value) != 32:
        raise ValueError("an IPv6 proc address has exactly 32 hex digits")
    raw = b"".join(bytes.fromhex(value[i : i + 8])[::-1] for i in range(0, 32, 8))
    return socket.inet_ntop(socket.AF_INET6, raw)


def _decode_endpoint(value: str, family: int) -> tuple[str, int]:
    host_hex, port_hex = value.rsplit(":", 1)
    host = _decode_ipv6(host_hex) if family == 6 else _decode_ipv4(host_hex)
    return host, int(port_hex, 16)


def parse_proc_net(text: str, protocol: str, family: int) -> list[Listener]:
    """Parse one of /proc/net/{tcp,tcp6,udp,udp6} into listener records."""
    listeners: list[Listener] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("sl"):
            continue
        fields = line.split()
        if len(fields) < 10:
            continue
        local, remote, state, inode = fields[1], fields[2], fields[3], fields[9]
        if protocol.startswith("tcp") and state != "0A":
            continue
        if protocol.startswith("udp"):
            # A UDP socket with a remote peer is connected, not a listener.
            _, remote_port_hex = remote.rsplit(":", 1)
            if int(remote_port_hex, 16) != 0:
                continue
        try:
            address, port = _decode_endpoint(local, family)
        except (ValueError, OSError):
            continue
        if port == 0:
            continue
        listeners.append(Listener(protocol, address, port, inode))
    return listeners


def classify_cgroup(text: str) -> tuple[str | None, str | None, str | None]:
    """Return (cgroup path, systemd unit, container) for /proc/<pid>/cgroup text."""
    cgroup_path: str | None = None
    for line in text.splitlines():
        parts = line.split(":", 2)
        if len(parts) != 3:
            continue
        path = parts[2].strip()
        if not path or path == "/":
            continue
        cgroup_path = cgroup_path or path
        for runtime, pattern in _CONTAINER_PATTERNS:
            match = pattern.search(path)
            if match:
                return path, None, f"{runtime}:{match.group(1)[:12]}"
        components = [part for part in path.split("/") if part]
        for component in reversed(components):
            if component.endswith((".service", ".scope")):
                return path, component, None
    return cgroup_path, None, None


def _pid_owner(pid_dir: Path) -> Owner | None:
    try:
        pid = int(pid_dir.name)
        uid = pid_dir.stat().st_uid
        process = (pid_dir / "comm").read_text(encoding="utf-8").strip() or "?"
        cgroup_text = (pid_dir / "cgroup").read_text(encoding="utf-8")
        cgroup, unit, container = classify_cgroup(cgroup_text)
    except (OSError, ValueError):
        return None
    return Owner(pid, process, uid, cgroup, unit, container)


def _owner_map(proc_root: Path) -> dict[str, tuple[Owner, ...]]:
    """Map socket inode to visible owners by scanning /proc/<pid>/fd symlinks."""
    found: dict[str, dict[int, Owner]] = {}
    try:
        pid_dirs = [entry for entry in proc_root.iterdir() if entry.name.isdigit()]
    except OSError:
        return {}
    for pid_dir in pid_dirs:
        try:
            owner = _pid_owner(pid_dir)
            if owner is None:
                continue
            fd_dir = pid_dir / "fd"
            for fd in fd_dir.iterdir():
                try:
                    target = os.readlink(fd)
                except OSError:
                    continue
                if not target.startswith("socket:[") or not target.endswith("]"):
                    continue
                inode = target[8:-1]
                found.setdefault(inode, {})[owner.pid] = owner
        except OSError:
            continue
    return {
        inode: tuple(sorted(owners.values(), key=lambda item: item.pid))
        for inode, owners in found.items()
    }


def collect_listeners(proc_root: Path = PROC) -> list[Listener]:
    """Collect all listening TCP sockets and unconnected bound UDP sockets."""
    tables = (
        ("tcp", "tcp", 4),
        ("tcp6", "tcp6", 6),
        ("udp", "udp", 4),
        ("udp6", "udp6", 6),
    )
    listeners: list[Listener] = []
    readable = 0
    for filename, protocol, family in tables:
        try:
            text = (proc_root / "net" / filename).read_text(encoding="ascii")
        except OSError:
            continue
        readable += 1
        listeners.extend(parse_proc_net(text, protocol, family))
    if readable == 0:
        raise RuntimeError(
            "cannot read /proc/net; this tool needs Linux procfs. "
            "Try: sudo python3 scripts/what_listens.py"
        )
    owners = _owner_map(proc_root)
    listeners = [replace(item, owners=owners.get(item.inode, ())) for item in listeners]
    return sorted(listeners, key=lambda item: (item.port, item.protocol, item.address))


def format_address(listener: Listener) -> str:
    if ":" in listener.address:
        return f"[{listener.address}]:{listener.port}"
    return f"{listener.address}:{listener.port}"


def _table(rows: Iterable[Iterable[str]]) -> str:
    materialized = [list(row) for row in rows]
    if not materialized:
        return ""
    widths = [max(len(row[i]) for row in materialized) for i in range(len(materialized[0]))]
    return "\n".join(
        "  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip()
        for row in materialized
    )


def render_human(listeners: list[Listener], hostname: str) -> str:
    """Render a compact terminal table, one owner per row."""
    if not listeners:
        return f"Listening sockets on {hostname}\n\nNo listening TCP or UDP sockets found."
    rows: list[list[str]] = [["PROTO", "ADDRESS", "PID", "PROCESS", "UNIT / CONTAINER"]]
    unresolved = 0
    for listener in listeners:
        if not listener.owners:
            unresolved += 1
            rows.append(
                [listener.protocol, format_address(listener), "-", "?", "(owner not visible)"]
            )
            continue
        for index, owner in enumerate(listener.owners):
            scope = owner.container or owner.unit or "-"
            rows.append(
                [
                    listener.protocol if index == 0 else "",
                    format_address(listener) if index == 0 else "",
                    str(owner.pid),
                    owner.process,
                    scope,
                ]
            )
    lines = [
        f"Listening sockets on {hostname}",
        "",
        _table(rows),
        "",
        f"{len(listeners)} socket(s); {len(listeners) - unresolved} mapped to a visible process.",
    ]
    if unresolved:
        lines.append(
            f"{unresolved} socket(s) could not be mapped. "
            "Run with sudo for complete ownership (review output before sharing it)."
        )
    return "\n".join(lines)


def build_json(listeners: list[Listener], hostname: str) -> dict[str, object]:
    return {
        "hostname": hostname,
        "listeners": [asdict(listener) for listener in listeners],
        "unmapped": sum(1 for listener in listeners if not listener.owners),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Map local listening sockets to PID, process, cgroup, systemd unit, "
            "and container. Read-only; requires Linux /proc."
        ),
        epilog=(
            "Exit codes: 0 = scan completed, 1 = runtime error, 2 = bad usage. "
            "The JSON output includes address, port, inode, and visible owners."
        ),
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        listeners = collect_listeners()
    except (RuntimeError, OSError) as exc:
        print(f"what_listens: {exc}", file=sys.stderr)
        return 1
    hostname = socket.gethostname()
    if args.json:
        print(json.dumps(build_json(listeners, hostname), indent=2, sort_keys=True))
    else:
        print(render_human(listeners, hostname))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
