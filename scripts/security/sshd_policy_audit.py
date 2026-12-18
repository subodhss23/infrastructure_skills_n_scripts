#!/usr/bin/env python3
"""Evaluate effective sshd settings against a small hardening policy.

Read-only. Runs `sshd -T` (or reads its saved output with --file) and reports
deviations for authentication, root login, forwarding, session timeouts, and
weak cryptographic algorithms. It never reloads sshd or edits configuration.

Example:
    sudo python3 scripts/sshd_policy_audit.py
    python3 scripts/sshd_policy_audit.py --file sshd-T.txt --json
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"

_EXACT = {
    "permitrootlogin": ("no", "high"),
    "passwordauthentication": ("no", "high"),
    "kbdinteractiveauthentication": ("no", "high"),
    "permitemptypasswords": ("no", "high"),
    "pubkeyauthentication": ("yes", "high"),
    "x11forwarding": ("no", "medium"),
    "allowagentforwarding": ("no", "medium"),
    "allowtcpforwarding": ("no", "medium"),
    "permittunnel": ("no", "medium"),
    "permituserenvironment": ("no", "medium"),
    "hostbasedauthentication": ("no", "medium"),
}
_MAXIMUMS = {
    "maxauthtries": (4, "medium"),
    "logingracetime": (60, "medium"),
    "clientalivecountmax": (3, "medium"),
}
_MINIMUMS = {"clientaliveinterval": (300, "medium")}
_WEAK = {
    "ciphers": {
        "3des-cbc",
        "aes128-cbc",
        "aes192-cbc",
        "aes256-cbc",
        "arcfour",
        "blowfish-cbc",
        "cast128-cbc",
    },
    "macs": {
        "hmac-md5",
        "hmac-md5-96",
        "hmac-sha1",
        "hmac-sha1-96",
        "umac-64@openssh.com",
    },
    "kexalgorithms": {
        "diffie-hellman-group1-sha1",
        "diffie-hellman-group14-sha1",
        "diffie-hellman-group-exchange-sha1",
    },
}


@dataclass(frozen=True)
class Finding:
    key: str
    severity: str
    expected: str
    actual: str
    detail: str


def parse_sshd_t(text: str) -> dict[str, str]:
    settings: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or " " not in stripped:
            continue
        key, value = stripped.split(None, 1)
        settings[key.lower()] = value.strip()
    return settings


def evaluate(settings: dict[str, str]) -> list[Finding]:
    findings: list[Finding] = []

    def add(key: str, severity: str, expected: str, actual: str, detail: str) -> None:
        findings.append(Finding(key, severity, expected, actual, detail))

    for key, (expected, severity) in _EXACT.items():
        actual = settings.get(key)
        if actual is None:
            add(key, severity, expected, "(missing)", "sshd -T did not return this setting")
        elif actual.lower() != expected:
            add(key, severity, expected, actual, f"policy expects {expected}")

    for key, (maximum, severity) in _MAXIMUMS.items():
        actual = settings.get(key)
        if actual is None:
            add(key, severity, f"<= {maximum}", "(missing)", "sshd -T did not return this setting")
            continue
        try:
            if int(actual) > maximum:
                add(key, severity, f"<= {maximum}", actual, "value exceeds policy maximum")
        except ValueError:
            add(key, "medium", f"<= {maximum}", actual, "value is not an integer")

    for key, (minimum, severity) in _MINIMUMS.items():
        actual = settings.get(key)
        if actual is None:
            add(key, severity, f">= {minimum}", "(missing)", "sshd -T did not return this setting")
            continue
        try:
            if int(actual) < minimum:
                add(key, severity, f">= {minimum}", actual, "value is below policy minimum")
        except ValueError:
            add(key, "medium", f">= {minimum}", actual, "value is not an integer")

    for key, weak_values in _WEAK.items():
        actual = settings.get(key)
        if actual is None:
            add(key, "medium", "no weak algorithms", "(missing)", "sshd -T did not return this list")
            continue
        configured = {item.strip().lower() for item in actual.split(",")}
        weak = sorted(configured & weak_values)
        if weak:
            add(key, "high", "no weak algorithms", actual, "weak entries: " + ", ".join(weak))
        elif key == "ciphers":
            modern = {item for item in configured if "gcm" in item or "chacha20" in item}
            if not modern:
                add(key, "medium", "at least one modern cipher", actual, "no GCM or ChaCha20 cipher configured")
    return findings


def render_human(findings: list[Finding]) -> str:
    lines = ["sshd effective-policy audit"]
    if not findings:
        lines.append("No deviations from the built-in hardening policy.")
        return "\n".join(lines)
    lines.append(f"{len(findings)} deviation(s):")
    for item in findings:
        lines.append(
            f"  [{item.severity}] {item.key}: {item.actual} "
            f"(expected {item.expected}) — {item.detail}"
        )
    lines.append("\nThis is an audit only; nothing was reloaded or edited.")
    return "\n".join(lines)


def read_config(path: str | None) -> str:
    if path:
        return Path(path).read_text(encoding="utf-8")
    if shutil.which("sshd") is None:
        raise RuntimeError("sshd is not installed or not on PATH")
    result = subprocess.run(
        ["sshd", "-T"], check=False, capture_output=True, text=True, timeout=20
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "sshd -T failed (are you root?)")
    return result.stdout


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit effective sshd settings against a built-in hardening baseline. "
            "Read-only; requires no reload."
        ),
        epilog="Exit codes: 0 = audit completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--file", help="read saved sshd -T output instead of running sshd")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text = read_config(args.file)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"sshd_policy_audit: {exc}", file=sys.stderr)
        return 1
    settings = parse_sshd_t(text)
    findings = evaluate(settings)
    if args.json:
        print(
            json.dumps(
                {"settings": settings, "findings": [asdict(item) for item in findings]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
