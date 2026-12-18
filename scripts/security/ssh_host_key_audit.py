#!/usr/bin/env python3
"""Compare SSH host-key fingerprints with a recorded trust baseline.

Queries only the hosts you name with ssh-keyscan, computes SHA256 fingerprints,
and reports new, missing, changed, or weak host keys. It does not modify SSH
configuration or automatically trust a key.

Examples:
    python3 scripts/ssh_host_key_audit.py bastion.example internal.example
    python3 scripts/ssh_host_key_audit.py bastion.example --baseline known.json
    python3 scripts/ssh_host_key_audit.py bastion.example --write-baseline known.json
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_LEGACY_TYPES = {"ssh-dss", "ssh-rsa1"}


@dataclass(frozen=True)
class HostKey:
    host: str
    key_type: str
    fingerprint: str


@dataclass(frozen=True)
class Finding:
    host: str
    severity: str
    code: str
    detail: str


def fingerprint(key_blob: str) -> str:
    """OpenSSH-style SHA256 fingerprint for the base64 public-key blob."""
    try:
        raw = base64.b64decode(key_blob, validate=True)
    except (ValueError, TypeError) as exc:
        raise ValueError("invalid base64 host-key blob") from exc
    digest = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii").rstrip("=")
    return f"SHA256:{digest}"


def parse_keyscan(text: str, host: str) -> list[HostKey]:
    keys: list[HostKey] = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split()
        if len(fields) < 3:
            continue
        try:
            fp = fingerprint(fields[2])
        except ValueError:
            continue
        keys.append(HostKey(host, fields[1], fp))
    deduped = {(item.key_type, item.fingerprint): item for item in keys}
    return [deduped[key] for key in sorted(deduped)]


def load_baseline(path: Path) -> dict[str, list[HostKey]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    hosts = data.get("hosts", {})
    return {
        host: [HostKey(host, item["key_type"], item["fingerprint"]) for item in entries]
        for host, entries in hosts.items()
    }


def compare(
    host: str,
    observed: list[HostKey],
    baseline: dict[str, list[HostKey]],
) -> list[Finding]:
    findings: list[Finding] = []
    if host not in baseline:
        findings.append(Finding(host, "medium", "host-not-in-baseline", "no recorded host-key baseline for this host"))
    expected = {(item.key_type, item.fingerprint) for item in baseline.get(host, [])}
    actual = {(item.key_type, item.fingerprint) for item in observed}
    for key_type, fp in sorted(actual - expected):
        findings.append(
            Finding(host, "high", "unexpected-host-key", f"{key_type} {fp} is not in the baseline")
        )
    for key_type, fp in sorted(expected - actual):
        findings.append(
            Finding(host, "high", "missing-host-key", f"recorded {key_type} {fp} was not offered")
        )
    for item in observed:
        if item.key_type in _LEGACY_TYPES:
            findings.append(
                Finding(host, "high", "legacy-host-key-algorithm", f"{item.key_type} is not acceptable")
            )
    if not observed:
        findings.append(Finding(host, "high", "no-host-keys", "no SSH host keys were returned"))
    return findings


def scan_host(host: str, port: int, timeout: int) -> list[HostKey]:
    if shutil.which("ssh-keyscan") is None:
        raise RuntimeError("ssh-keyscan is not installed")
    if not host or host.startswith("-") or any(char.isspace() for char in host):
        raise ValueError(f"invalid host name {host!r}")
    try:
        result = subprocess.run(
            ["ssh-keyscan", "-T", str(timeout), "-p", str(port), host],
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout + 3,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"ssh-keyscan failed for {host}: {exc}") from exc
    return parse_keyscan(result.stdout, host)


def write_baseline(path: Path, hosts: dict[str, list[HostKey]]) -> None:
    payload = {
        "hosts": {
            host: [asdict(item) for item in sorted(keys, key=lambda item: (item.key_type, item.fingerprint))]
            for host, keys in sorted(hosts.items())
        }
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".ssh-host-keys-", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        finally:
            raise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compare SSH host-key fingerprints with a trust baseline. Only query "
            "hosts you are authorized to access. No remote state is changed."
        ),
        epilog="Exit codes: 0 = report completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("hosts", nargs="+", help="host names to query")
    parser.add_argument("--port", type=int, default=22, help="SSH port (default: 22)")
    parser.add_argument("--timeout", type=int, default=5, help="ssh-keyscan timeout in seconds")
    parser.add_argument("--baseline", type=Path, help="JSON baseline to compare with")
    parser.add_argument("--write-baseline", type=Path, metavar="FILE", help="save observed keys as a new baseline")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.port <= 65535 or args.timeout < 1:
        print("ssh_host_key_audit: invalid port or timeout", file=sys.stderr)
        return 2
    try:
        baseline = load_baseline(args.baseline) if args.baseline else {}
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"ssh_host_key_audit: cannot read baseline: {exc}", file=sys.stderr)
        return 1
    observed: dict[str, list[HostKey]] = {}
    try:
        for host in args.hosts:
            observed[host] = scan_host(host, args.port, args.timeout)
        findings = (
            [finding for host in args.hosts for finding in compare(host, observed[host], baseline)]
            if args.baseline
            else []
        )
        if args.write_baseline:
            write_baseline(args.write_baseline, observed)
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"ssh_host_key_audit: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(
            json.dumps(
                {
                    "hosts": {
                        host: [asdict(item) for item in keys] for host, keys in sorted(observed.items())
                    },
                    "findings": [asdict(item) for item in findings],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        for host, keys in sorted(observed.items()):
            print(host)
            if keys:
                for item in keys:
                    print(f"  {item.key_type} {item.fingerprint}")
            else:
                print("  (no host keys returned)")
        if args.baseline:
            print()
            if not findings:
                print("Matches the recorded baseline.")
            else:
                for item in findings:
                    print(f"[{item.severity}] {item.host} {item.code}: {item.detail}")
        if args.write_baseline:
            print(f"Baseline written to {args.write_baseline}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
