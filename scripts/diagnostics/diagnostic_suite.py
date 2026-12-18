#!/usr/bin/env python3
"""Run declared read-only triage checks and print a compact host summary.

Checks are selected explicitly; there is no remediation. A check that lacks
its required OS interface is reported as skipped rather than treated as a
pass. Python implementation of the #15 read-only triage/readiness runner.

Example:
    python3 scripts/diagnostic_suite.py
    python3 scripts/diagnostic_suite.py --checks memory,disk --disk-path /var --json
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
CHECKS = ("os", "memory", "disk", "systemd", "listeners")


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    summary: str
    detail: str


def parse_os_release(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        if "=" not in line or line.startswith("#"):
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def parse_meminfo(text: str) -> tuple[int | None, int | None]:
    values: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        parts = raw.split()
        if parts and parts[0].isdigit():
            values[key] = int(parts[0])
    total = values.get("MemTotal")
    available = values.get("MemAvailable", values.get("MemFree"))
    return total, available


def usage_status(percent: float) -> str:
    if percent >= 95:
        return "block"
    if percent >= 90:
        return "warn"
    return "pass"


def check_os() -> Check:
    release: dict[str, str] = {}
    try:
        release = parse_os_release(Path("/etc/os-release").read_text(encoding="utf-8"))
    except OSError:
        pass
    pretty = release.get("PRETTY_NAME") or platform.system()
    return Check("os", "pass", pretty, f"kernel {platform.release()}")


def check_memory() -> Check:
    try:
        total, available = parse_meminfo(Path("/proc/meminfo").read_text(encoding="utf-8"))
    except OSError:
        return Check("memory", "skip", "no /proc/meminfo", "not a Linux proc filesystem")
    if not total:
        return Check("memory", "skip", "memory total unavailable", "MemTotal not present")
    total_mib = total / 1024
    if available is None:
        return Check("memory", "pass", f"{total_mib:.0f} MiB total", "available memory not reported")
    pct = available / total * 100
    status = "block" if pct < 5 else "warn" if pct < 15 else "pass"
    return Check("memory", status, f"{total_mib:.0f} MiB total, {available / 1024:.0f} MiB available", f"{pct:.1f}% available")


def check_disk(paths: list[Path]) -> Check:
    if not paths:
        paths = [Path("/")]
    parts: list[str] = []
    worst_status = "pass"
    for path in paths:
        try:
            usage = shutil.disk_usage(path)
        except OSError as exc:
            return Check("disk", "block", f"{path}: unreadable", str(exc))
        percent = usage.used / usage.total * 100 if usage.total else 0
        state = usage_status(percent)
        parts.append(f"{path} {percent:.1f}% used ({usage.free / 1024**3:.1f} GiB free)")
        if state == "block":
            worst_status = "block"
        elif state == "warn" and worst_status != "block":
            worst_status = "warn"
    return Check("disk", worst_status, "; ".join(parts), "warn >=90%, block >=95% used")


def check_systemd() -> Check:
    if shutil.which("systemctl") is None:
        return Check("systemd", "skip", "systemctl not installed", "systemd check skipped")
    try:
        state = subprocess.run(
            ["systemctl", "is-system-running"], capture_output=True, text=True, timeout=10, check=False
        )
        failed = subprocess.run(
            ["systemctl", "list-units", "--failed", "--no-legend", "--plain"],
            capture_output=True, text=True, timeout=10, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return Check("systemd", "skip", "systemctl unavailable", str(exc))
    failed_lines = [line for line in failed.stdout.splitlines() if line.strip()]
    running = ((state.stdout or state.stderr).strip().splitlines() or ["unknown"])[-1]
    if failed_lines:
        return Check("systemd", "block", f"{len(failed_lines)} failed unit(s)", failed_lines[0].strip())
    if running == "running":
        return Check("systemd", "pass", "systemd running", "no failed units")
    return Check("systemd", "warn", f"system state: {running}", "review systemd state")


def check_listeners() -> Check:
    if shutil.which("ss") is None:
        return Check("listeners", "skip", "ss not installed", "listener count skipped")
    try:
        result = subprocess.run(
            ["ss", "-H", "-lntu"], capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return Check("listeners", "skip", "ss unavailable", str(exc))
    if result.returncode != 0:
        return Check("listeners", "skip", "ss failed", result.stderr.strip() or "no output")
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    return Check("listeners", "pass", f"{len(lines)} listening socket(s)", "read-only socket list")


def run_checks(names: list[str], disk_paths: list[Path] | None = None) -> list[Check]:
    functions = {
        "os": check_os,
        "memory": check_memory,
        "disk": lambda: check_disk(disk_paths or []),
        "systemd": check_systemd,
        "listeners": check_listeners,
    }
    unknown = [name for name in names if name not in functions]
    if unknown:
        raise ValueError("unknown check(s): " + ", ".join(unknown))
    return [functions[name]() for name in names]


def render_human(checks: list[Check]) -> str:
    lines = ["Read-only host diagnostic suite"]
    for item in checks:
        lines.append(f"  [{item.status.upper()}] {item.name}: {item.summary} — {item.detail}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run declared read-only host triage checks. No remediation, restarts, "
            "or configuration changes are performed."
        ),
        epilog="Exit codes: 0 = no block, 1 = a blocking check or runtime error, 2 = bad usage.",
    )
    parser.add_argument(
        "--checks", default=",".join(CHECKS),
        help="comma-separated checks or 'all' (default: os,memory,disk,systemd,listeners)",
    )
    parser.add_argument("--disk-path", action="append", type=Path, default=[], help="disk path to inspect (repeatable)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    names = list(CHECKS) if args.checks.strip().lower() == "all" else [item.strip() for item in args.checks.split(",") if item.strip()]
    if not names:
        print("diagnostic_suite: no checks selected", file=sys.stderr)
        return 2
    try:
        checks = run_checks(names, args.disk_path)
    except (ValueError, OSError) as exc:
        print(f"diagnostic_suite: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"checks": [asdict(item) for item in checks]}, indent=2, sort_keys=True))
    else:
        print(render_human(checks))
    return 1 if any(item.status == "block" for item in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())
