#!/usr/bin/env python3
"""Explain a systemd unit's effective settings and where they are declared.

Read-only. Joins `systemctl show` (the effective values) with the fragments
shown by `systemctl cat` (unit file and drop-ins), and reports warnings from
`systemd-analyze verify`.

Examples:
    python3 scripts/systemd_unit_explainer.py sshd.service
    python3 scripts/systemd_unit_explainer.py myapp.service --json
    python3 scripts/systemd_unit_explainer.py myapp.service --key MemoryMax
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

__version__ = "1.0.0"

DEFAULT_KEYS = (
    "LoadState",
    "UnitFileState",
    "ActiveState",
    "SubState",
    "FragmentPath",
    "DropInPaths",
    "NeedDaemonReload",
    "MainPID",
    "Type",
    "Restart",
    "RestartSec",
    "User",
    "Group",
    "WorkingDirectory",
    "ExecStart",
    "ExecStartPre",
    "ExecStartPost",
    "ExecReload",
    "TimeoutStartSec",
    "TimeoutStopSec",
    "WatchdogSec",
    "MemoryMax",
    "CPUQuotaPerSecUSec",
    "TasksMax",
    "Slice",
    "After",
    "Requires",
    "Wants",
)

_KEY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
_FRAGMENT_HEADER = re.compile(r"^#\s+(/.*)$")


@dataclass(frozen=True)
class Assignment:
    section: str
    key: str
    value: str
    line: int


@dataclass(frozen=True)
class Fragment:
    path: str
    assignments: tuple[Assignment, ...]


def parse_show_output(text: str) -> dict[str, str]:
    """Parse systemctl show's Key=Value output."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key and key[0].isalpha():
            values[key] = value
    return values


def parse_assignments(text: str) -> tuple[Assignment, ...]:
    """Parse section/key/value assignments from a unit or drop-in fragment."""
    assignments: list[Assignment] = []
    section = ""
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        start_line = index + 1
        raw = lines[index].strip()
        while raw.endswith("\\") and index + 1 < len(lines):
            index += 1
            raw = raw[:-1] + " " + lines[index].strip()
        index += 1
        stripped = raw.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1].strip()
            continue
        if "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if not key:
            continue
        assignments.append(Assignment(section, key, value.strip(), start_line))
    return tuple(assignments)


def parse_cat_output(text: str) -> list[Fragment]:
    """Split systemctl cat output into fragments at its '# /path' headers."""
    fragments: list[Fragment] = []
    current_path: str | None = None
    current_lines: list[str] = []

    def flush() -> None:
        if current_path is not None:
            fragments.append(Fragment(current_path, parse_assignments("\n".join(current_lines))))

    for line in text.splitlines():
        header = _FRAGMENT_HEADER.match(line)
        if header and Path(header.group(1).strip()).is_absolute():
            flush()
            current_path = header.group(1).strip()
            current_lines = []
        elif current_path is not None:
            current_lines.append(line)
    flush()
    return fragments


def declarations_for(
    fragments: Iterable[Fragment], key: str
) -> list[tuple[str, Assignment]]:
    """Return (source path, assignment) for every declaration of key."""
    wanted = key.casefold()
    return [
        (fragment.path, assignment)
        for fragment in fragments
        for assignment in fragment.assignments
        if assignment.key.casefold() == wanted
    ]


def _run(args: list[str], *, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        check=check,
        capture_output=True,
        text=True,
        timeout=20,
    )


def collect(unit: str, extra_keys: Iterable[str] = ()) -> dict[str, object]:
    """Collect systemctl show/cat/verify data for a unit."""
    if shutil.which("systemctl") is None:
        raise RuntimeError("systemctl is not installed on this host")
    properties = list(dict.fromkeys((*DEFAULT_KEYS, *extra_keys)))
    show = _run(
        ["systemctl", "show", "--no-pager", f"--property={','.join(properties)}", unit]
    )
    if show.returncode != 0:
        raise RuntimeError(show.stderr.strip() or "systemctl show failed")
    shown = parse_show_output(show.stdout)
    if shown.get("LoadState") == "not-found":
        raise RuntimeError(f"unit {unit!r} was not found")

    cat = _run(["systemctl", "--no-pager", "cat", unit])
    fragments = parse_cat_output(cat.stdout) if cat.returncode == 0 else []

    verify_text = ""
    verify_stdout = ""
    verify_stderr = ""
    if shutil.which("systemd-analyze") is not None:
        verify = _run(["systemd-analyze", "verify", unit])
        verify_stdout = verify.stdout
        verify_stderr = verify.stderr
        verify_text = (verify.stdout + verify.stderr).strip()

    return {
        "unit": unit,
        "show": shown,
        "fragments": fragments,
        "verify": verify_text,
        "verify_stdout": verify_stdout,
        "verify_stderr": verify_stderr,
        "cat_error": cat.stderr.strip() if cat.returncode != 0 else None,
        "keys": properties,
    }


def _dropin_paths(shown: dict[str, str]) -> list[str]:
    raw = shown.get("DropInPaths", "").strip()
    return [path for path in raw.split() if path]


def build_json(data: dict[str, object]) -> dict[str, object]:
    shown = data["show"]
    fragments = data["fragments"]
    assert isinstance(shown, dict)
    assert isinstance(fragments, list)
    keys = data["keys"]
    assert isinstance(keys, list)
    settings = []
    for key in keys:
        if key not in shown:
            continue
        declarations = declarations_for(fragments, key)
        settings.append(
            {
                "key": key,
                "effective": shown.get(key, ""),
                "declared_in": sorted({source for source, _ in declarations}),
                "declarations": [
                    {
                        "source": source,
                        "section": assignment.section,
                        "value": assignment.value,
                        "line": assignment.line,
                    }
                    for source, assignment in declarations
                ],
            }
        )
    return {
        "unit": data["unit"],
        "load_state": shown.get("LoadState"),
        "active_state": shown.get("ActiveState"),
        "unit_file_state": shown.get("UnitFileState"),
        "fragment_path": shown.get("FragmentPath"),
        "dropin_paths": _dropin_paths(shown),
        "need_daemon_reload": shown.get("NeedDaemonReload") == "yes",
        "settings": settings,
        "verify": data["verify"],
        "cat_error": data.get("cat_error"),
    }


def render_human(data: dict[str, object]) -> str:
    shown = data["show"]
    fragments = data["fragments"]
    keys = data["keys"]
    assert isinstance(shown, dict)
    assert isinstance(fragments, list)
    assert isinstance(keys, list)
    unit = str(data["unit"])
    lines = [f"Unit: {unit}", f"Load: {shown.get('LoadState', '?')}", f"Active: {shown.get('ActiveState', '?')} ({shown.get('SubState', '?')})"]
    file_state = shown.get("UnitFileState")
    if file_state:
        lines.append(f"Unit file state: {file_state}")
    fragment_path = shown.get("FragmentPath") or "none"
    lines.append(f"Fragment: {fragment_path}")
    dropins = _dropin_paths(shown)
    if dropins:
        lines.append("Drop-ins:")
        lines.extend(f"  {path}" for path in dropins)
    else:
        lines.append("Drop-ins: none")
    if shown.get("NeedDaemonReload") == "yes":
        lines.append("WARNING: unit files changed after the manager loaded them; run systemctl daemon-reload.")

    lines.extend(["", "Effective settings (systemctl show):"])
    for key in keys:
        if key not in shown:
            continue
        declarations = declarations_for(fragments, key)
        effective = shown.get(key, "")
        display = effective if effective else "(empty)"
        lines.append(f"  {key} = {display}")
        if declarations:
            sources = []
            for source, assignment in declarations:
                sources.append(f"{source}:{assignment.line} (value: {assignment.value or '(empty)'})")
            lines.append("    declared: " + "; ".join(sources))
        else:
            lines.append("    declared: no explicit assignment in the unit fragments (implicit default)")

    verify = str(data.get("verify") or "").strip()
    lines.extend(["", "systemd-analyze verify:"])
    if verify:
        lines.extend(f"  {line}" for line in verify.splitlines())
    else:
        lines.append("  no warnings reported")
    if data.get("cat_error"):
        lines.append(f"systemctl cat: {data['cat_error']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain a systemd unit: effective values, unit/drop-in declarations, "
            "and verify warnings. Read-only."
        ),
        epilog="Exit codes: 0 = explanation completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("unit", help="systemd unit name, for example sshd.service")
    parser.add_argument(
        "--key",
        action="append",
        default=[],
        metavar="PROPERTY",
        help="additional systemctl show property to include (repeatable; may expose sensitive values)",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    for key in args.key:
        if not _KEY_RE.fullmatch(key):
            print(f"systemd_unit_explainer: invalid property name {key!r}", file=sys.stderr)
            return 2
    try:
        data = collect(args.unit, args.key)
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"systemd_unit_explainer: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(build_json(data), indent=2, sort_keys=True))
    else:
        print(render_human(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
