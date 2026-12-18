#!/usr/bin/env python3
"""Explain where disk space and inodes have gone on a Linux host.

Read-only diagnostic. Shows filesystem and inode pressure, the largest
top-level entries, deleted-but-open files, and journald disk usage.

Examples:
    sudo python3 scripts/disk_detective.py /
    python3 scripts/disk_detective.py /var --top 15
    python3 scripts/disk_detective.py / --json

The tool never deletes anything. Paths it cannot read are counted and reported.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"

PROC = Path("/proc")
_SUFFIXES = {
    "": 1,
    "K": 1024,
    "M": 1024**2,
    "G": 1024**3,
    "T": 1024**4,
    "P": 1024**5,
}


@dataclass(frozen=True)
class EntryUsage:
    path: str
    bytes: int
    files: int
    errors: int


@dataclass(frozen=True)
class DeletedFile:
    pid: int
    process: str
    fd: int
    path: str
    bytes: int | None


@dataclass(frozen=True)
class Filesystem:
    total_bytes: int
    used_bytes: int
    available_bytes: int
    total_inodes: int
    used_inodes: int
    available_inodes: int


def human_bytes(value: int | None) -> str:
    """Format a byte count with binary units (for example '1.5 GiB')."""
    if value is None:
        return "unknown"
    if value < 1024:
        return f"{value} B"
    size = float(value)
    for unit in ("KiB", "MiB", "GiB", "TiB", "PiB"):
        size /= 1024
        if size < 1024 or unit == "PiB":
            return f"{size:.1f} {unit}"
    return f"{value} B"


def _percent(used: int, total: int) -> float | None:
    if total <= 0:
        return None
    return round(used * 100 / total, 1)


def get_filesystem(path: Path) -> Filesystem:
    """Read block and inode totals from statvfs."""
    stats = os.statvfs(path)
    block_size = stats.f_frsize or stats.f_bsize
    total_bytes = stats.f_blocks * block_size
    used_bytes = (stats.f_blocks - stats.f_bfree) * block_size
    available_bytes = stats.f_bavail * block_size
    total_inodes = stats.f_files
    used_inodes = max(total_inodes - stats.f_ffree, 0) if total_inodes else 0
    available_inodes = stats.f_favail if total_inodes else 0
    return Filesystem(
        total_bytes,
        used_bytes,
        available_bytes,
        total_inodes,
        used_inodes,
        available_inodes,
    )


def scan_tree(root: Path, *, one_file_system: bool = True) -> EntryUsage:
    """Sum allocated bytes below root without following directory symlinks."""
    root = Path(root)
    total = 0
    files = 0
    errors = 0
    seen_inodes: set[tuple[int, int]] = set()
    try:
        root_device = root.lstat().st_dev
    except OSError:
        return EntryUsage(str(root), 0, 0, 1)
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        stats = entry.stat(follow_symlinks=False)
                        if one_file_system and stats.st_dev != root_device:
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            inode = (stats.st_dev, stats.st_ino)
                            if stats.st_nlink > 1:
                                if inode in seen_inodes:
                                    continue
                                seen_inodes.add(inode)
                            total += stats.st_blocks * 512
                            files += 1
                    except OSError:
                        errors += 1
        except OSError:
            errors += 1
    return EntryUsage(str(root), total, files, errors)


def top_level_entries(
    root: Path, *, limit: int = 10, one_file_system: bool = True
) -> tuple[list[EntryUsage], int]:
    """Measure immediate children of root and return the largest entries."""
    root = Path(root)
    root_device = os.stat(root).st_dev
    results: list[EntryUsage] = []
    errors = 0
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                try:
                    stats = entry.stat(follow_symlinks=False)
                    if one_file_system and stats.st_dev != root_device:
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        usage = scan_tree(
                            Path(entry.path), one_file_system=one_file_system
                        )
                        results.append(usage)
                        errors += usage.errors
                    elif entry.is_file(follow_symlinks=False):
                        results.append(
                            EntryUsage(entry.path, stats.st_blocks * 512, 1, 0)
                        )
                except OSError:
                    errors += 1
    except OSError as exc:
        raise OSError(f"cannot read {root}: {exc}") from exc
    results.sort(key=lambda item: item.bytes, reverse=True)
    return results[:limit], errors


def scan_deleted_open(proc_root: Path = PROC) -> list[DeletedFile]:
    """Return files that have been unlinked but are still held open by a process."""
    results: list[DeletedFile] = []
    seen: set[tuple[int, str]] = set()
    try:
        pid_dirs = [entry for entry in proc_root.iterdir() if entry.name.isdigit()]
    except OSError:
        return results
    for pid_dir in pid_dirs:
        try:
            pid = int(pid_dir.name)
            process = (pid_dir / "comm").read_text(encoding="utf-8").strip() or "?"
            for fd in (pid_dir / "fd").iterdir():
                try:
                    target = os.readlink(fd)
                except OSError:
                    continue
                if not target.endswith(" (deleted)"):
                    continue
                key = (pid, target)
                if key in seen:
                    continue
                seen.add(key)
                size: int | None
                try:
                    size = os.stat(fd).st_size
                except OSError:
                    size = None
                results.append(
                    DeletedFile(pid, process, int(fd.name), target.removesuffix(" (deleted)"), size)
                )
        except (OSError, ValueError):
            continue
    results.sort(key=lambda item: item.bytes if item.bytes is not None else -1, reverse=True)
    return results


def parse_journal_usage(output: str) -> int | None:
    """Parse 'journalctl --disk-usage' output into bytes."""
    match = re.search(r"take up\s+([0-9.]+)\s*([KMGTP]?)(?:i?B)?", output, re.IGNORECASE)
    if not match:
        return None
    try:
        return int(float(match.group(1)) * _SUFFIXES[match.group(2).upper()])
    except (KeyError, ValueError):
        return None


def journald_usage() -> int | None:
    try:
        result = subprocess.run(
            ["journalctl", "--disk-usage"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_journal_usage(result.stdout)


def render_human(
    root: Path,
    filesystem: Filesystem,
    entries: list[EntryUsage],
    deleted: list[DeletedFile],
    journal_bytes: int | None,
    scan_errors: int,
) -> str:
    lines = [f"Disk detective: {root}", ""]
    block_pct = _percent(filesystem.used_bytes, filesystem.total_bytes)
    inode_pct = _percent(filesystem.used_inodes, filesystem.total_inodes)
    lines.append(
        "Blocks: "
        f"{human_bytes(filesystem.used_bytes)} used of {human_bytes(filesystem.total_bytes)}"
        + (f" ({block_pct:.1f}%); {human_bytes(filesystem.available_bytes)} available" if block_pct is not None else "")
    )
    if filesystem.total_inodes:
        lines.append(
            f"Inodes: {filesystem.used_inodes:,} used of {filesystem.total_inodes:,}"
            + (f" ({inode_pct:.1f}%); {filesystem.available_inodes:,} available" if inode_pct is not None else "")
        )
    else:
        lines.append("Inodes: not reported by this filesystem")

    lines.extend(["", "Largest top-level entries (same filesystem only):"])
    if entries:
        max_bytes = max(item.bytes for item in entries) or 1
        for item in entries:
            bar = "#" * int(20 * item.bytes / max_bytes)
            files = f"{item.files:,} files"
            errors = f", {item.errors} unreadable" if item.errors else ""
            suffix = f"  {bar}" if bar else ""
            lines.append(f"  {human_bytes(item.bytes):>9}  {files:<16}  {item.path}{errors}{suffix}")
    else:
        lines.append("  (no regular top-level entries found)")

    lines.extend(["", "Deleted but still open (space is released only when the process closes it):"])
    if deleted:
        for item in deleted[:15]:
            lines.append(
                f"  {human_bytes(item.bytes):>9}  pid {item.pid} ({item.process}) "
                f"fd {item.fd}  {item.path}"
            )
        if len(deleted) > 15:
            lines.append(f"  ... and {len(deleted) - 15} more")
    else:
        lines.append("  none found")

    lines.extend(["", "journald disk usage: " + (human_bytes(journal_bytes) if journal_bytes is not None else "unavailable")])
    if scan_errors:
        lines.append(
            f"{scan_errors} path(s) could not be read; run with elevated privileges "
            "for a complete attribution."
        )
    lines.extend(
        [
            "",
            "Next step: if one top-level entry dominates, run this tool again on that path "
            "for a smaller view. Inspect before deleting; open handles and snapshots can "
            "keep space allocated after a file is removed.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain disk or inode pressure. Read-only: reports the largest top-level "
            "entries, deleted-but-open files, and journald usage."
        ),
        epilog="Exit codes: 0 = scan completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("path", nargs="?", default="/", help="filesystem path to inspect (default: /)")
    parser.add_argument("--top", type=int, default=10, help="number of top-level entries to show (default: 10)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print("disk_detective: --top must be at least 1", file=sys.stderr)
        return 2
    root = Path(args.path)
    try:
        filesystem = get_filesystem(root)
        entries, scan_errors = top_level_entries(root, limit=args.top)
    except OSError as exc:
        print(f"disk_detective: {exc}", file=sys.stderr)
        return 1
    deleted = scan_deleted_open()
    journal_bytes = journald_usage()
    if args.json:
        payload = {
            "path": str(root),
            "filesystem": asdict(filesystem),
            "block_percent_used": _percent(filesystem.used_bytes, filesystem.total_bytes),
            "inode_percent_used": _percent(filesystem.used_inodes, filesystem.total_inodes),
            "top_entries": [asdict(item) for item in entries],
            "deleted_open_files": [asdict(item) for item in deleted],
            "journald_bytes": journal_bytes,
            "scan_errors": scan_errors,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_human(root, filesystem, entries, deleted, journal_bytes, scan_errors))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
