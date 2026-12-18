#!/usr/bin/env python3
"""Find files whose SELinux label differs from current policy.

Read-only. Uses `restorecon -n -v -r` (dry-run) to list files that would be
relabelled. It never runs restorecon for real, changes booleans, or edits
policy. Requires the RHEL policycoreutils tools.

Example:
    sudo python3 scripts/selinux_label_drift.py --path /srv
    sudo python3 scripts/selinux_label_drift.py --path /etc --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass

__version__ = "1.0.0"
_RELABLE = re.compile(
    r"(?:Would relabel|Relabeled)\s+(?P<path>.+?)\s+from\s+(?P<old>\S+)\s+to\s+(?P<new>\S+)"
)


@dataclass(frozen=True)
class Drift:
    path: str
    current: str
    expected: str


def parse_drift(text: str) -> list[Drift]:
    """Parse restorecon -n -v output into drift records."""
    records: dict[str, Drift] = {}
    for line in text.splitlines():
        match = _RELABLE.search(line)
        if not match:
            continue
        path = match.group("path").strip()
        records[path] = Drift(path, match.group("old"), match.group("new"))
    return [records[path] for path in sorted(records)]


def collect_drift(path: str) -> tuple[list[Drift], str]:
    if shutil.which("restorecon") is None:
        raise RuntimeError("restorecon is not installed; install policycoreutils")
    try:
        result = subprocess.run(
            ["restorecon", "-n", "-v", "-r", "--", path],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"cannot run restorecon: {exc}") from exc
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "restorecon -n failed")
    return parse_drift(result.stdout + "\n" + result.stderr), result.stderr.strip()


def render_human(path: str, drift: list[Drift]) -> str:
    lines = [f"SELinux label drift under {path}"]
    if not drift:
        lines.append("No label drift reported by restorecon -n.")
        return "\n".join(lines)
    lines.append(f"{len(drift)} path(s) would be relabelled:")
    for item in drift:
        lines.append(f"  {item.path}")
        lines.append(f"    {item.current} -> {item.expected}")
    lines.append("\nThis was a dry run. Review the policy cause before relabelling; no labels were changed.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Find SELinux label drift with restorecon's dry-run mode. "
            "Read-only; requires policycoreutils."
        ),
        epilog="Exit codes: 0 = scan completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--path", default="/", help="path to scan recursively (default: /)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        drift, warning = collect_drift(args.path)
    except (RuntimeError, OSError) as exc:
        print(f"selinux_label_drift: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {"path": args.path, "drift": [asdict(item) for item in drift], "warning": warning or None},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(args.path, drift))
        if warning:
            print(f"\nrestorecon stderr: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
