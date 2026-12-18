#!/usr/bin/env python3
"""Explain a user's effective sudo policy and flag dangerous grants.

Read-only. Uses `sudo -n -l -U <user>` (or saved output with --file), prints
the expanded defaults and command rules that sudo reports, and flags broad
ALL, NOPASSWD, and wildcard command grants. It never invokes a privileged
command and does not test privilege escalation.

Example:
    sudo python3 scripts/sudo_policy_explainer.py alice
    python3 scripts/sudo_policy_explainer.py alice --file sudo-l.txt --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_TAG = re.compile(r"^(NOPASSWD|PASSWD|NOEXEC|EXEC|SETENV|NOSETENV|LOG_INPUT|NOLOG_INPUT|LOG_OUTPUT|NOLOG_OUTPUT):\s*", re.I)
_USER_HEADER = re.compile(r"^User\s+(.+?)\s+may run the following commands on\s+(.+):$")
_DEFAULTS_HEADER = re.compile(r"^Matching Defaults entries for\s+(.+?)\s+on\s+(.+):$")


@dataclass(frozen=True)
class Rule:
    runas: str
    tags: tuple[str, ...]
    command: str
    raw: str


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    detail: str


@dataclass(frozen=True)
class Policy:
    user: str | None
    host: str | None
    defaults: tuple[str, ...]
    rules: tuple[Rule, ...]
    findings: tuple[Finding, ...]


def parse_rule(line: str) -> Rule:
    raw = line.strip()
    match = re.match(r"^\(([^)]*)\)\s*(.*)$", raw)
    runas = "unknown"
    rest = raw
    if match:
        runas = match.group(1).strip()
        rest = match.group(2).strip()
    tags: list[str] = []
    while True:
        tag = _TAG.match(rest)
        if not tag:
            break
        tags.append(tag.group(1).upper())
        rest = rest[tag.end():].strip()
    return Rule(runas, tuple(tags), rest, raw)


def _findings(rules: list[Rule], defaults: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for rule in rules:
        lowered = rule.command.lower()
        if re.search(r"\ball\b", lowered):
            findings.append(Finding("high", "all-commands", f"{rule.raw} grants ALL commands"))
        if "NOPASSWD" in rule.tags:
            findings.append(Finding("high", "nopasswd", f"{rule.raw} does not require a password"))
        if "*" in rule.command or "?" in rule.command:
            findings.append(Finding("medium", "wildcard-command", f"{rule.raw} contains a wildcard"))
        if "ALL" in rule.runas.upper() and "ALL" not in lowered:
            findings.append(Finding("medium", "broad-runas", f"{rule.raw} can run as any user"))
    for default in defaults:
        if "!authenticate" in default.lower():
            findings.append(Finding("high", "defaults-no-authenticate", "Defaults disables authentication"))
    return findings


def parse_sudo_l(text: str) -> Policy:
    """Parse the output of `sudo -l -U <user>` into defaults and rules."""
    user: str | None = None
    host: str | None = None
    defaults: list[str] = []
    rules: list[Rule] = []
    in_defaults = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        user_match = _USER_HEADER.match(line)
        if user_match:
            user, host = user_match.group(1), user_match.group(2)
            in_defaults = False
            continue
        defaults_match = _DEFAULTS_HEADER.match(line)
        if defaults_match:
            user, host = defaults_match.group(1), defaults_match.group(2)
            in_defaults = True
            continue
        if line.endswith(":") and "following commands" not in line.lower():
            in_defaults = line.startswith("Runas and Command-specific defaults")
            continue
        if in_defaults and not line.startswith("("):
            defaults.extend(part.strip() for part in line.rstrip(",").split(",") if part.strip())
            continue
        if line.startswith("("):
            rules.append(parse_rule(line))
    return Policy(user, host, tuple(defaults), tuple(rules), tuple(_findings(rules, defaults)))


def collect(user: str) -> str:
    if shutil.which("sudo") is None:
        raise RuntimeError("sudo is not installed or not on PATH")
    result = subprocess.run(
        ["sudo", "-n", "-l", "-U", user],
        check=False,
        capture_output=True,
        text=True,
        timeout=20,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"sudo -l -U {user} failed")
    return result.stdout


def render_human(policy: Policy) -> str:
    lines = [f"Sudo policy for {policy.user or '?'} on {policy.host or '?'}", ""]
    lines.append("Defaults: " + (", ".join(policy.defaults) or "(none)"))
    lines.append("")
    if not policy.rules:
        lines.append("No command rules reported.")
    else:
        lines.append(f"{len(policy.rules)} command rule(s):")
        for rule in policy.rules:
            tags = (" " + " ".join(rule.tags)) if rule.tags else ""
            lines.append(f"  ({rule.runas}){tags}: {rule.command}")
    if policy.findings:
        lines.append("")
        lines.append("Findings:")
        lines.extend(f"  [{item.severity}] {item.code}: {item.detail}" for item in policy.findings)
    lines.extend(
        [
            "",
            "Read-only explanation. This does not execute a command or prove an escalation path.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain a user's sudo grants and flag broad rules. Read-only; "
            "requires sudo -l access."
        ),
        epilog="Exit codes: 0 = report completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("user", help="user name to inspect")
    parser.add_argument("--file", type=Path, help="read saved `sudo -l -U` output instead of running sudo")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8") if args.file else collect(args.user)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"sudo_policy_explainer: {exc}", file=sys.stderr)
        return 1
    policy = parse_sudo_l(text)
    if args.json:
        print(json.dumps(asdict(policy), indent=2, sort_keys=True))
    else:
        print(render_human(policy))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
