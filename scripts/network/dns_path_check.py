#!/usr/bin/env python3
"""Compare DNS answers across configured resolvers and authoritative servers.

Read-only. Queries the resolvers in /etc/resolv.conf, discovers the zone's
authoritative servers when possible, and compares A, AAAA, or CNAME answers
with TTL and DNSSEC AD-flag evidence. It never edits DNS or resolver config.

Example:
    python3 scripts/dns_path_check.py api.example.com
    python3 scripts/dns_path_check.py api.example.com --type AAAA --json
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
_RC = re.compile(r"status:\s*([A-Z]+)")
_FLAGS = re.compile(r"^;; flags:\s*([^;]+);", re.MULTILINE)


@dataclass(frozen=True)
class Record:
    name: str
    ttl: int | None
    type: str
    value: str


@dataclass(frozen=True)
class Answer:
    source: str
    server: str
    rcode: str
    flags: tuple[str, ...]
    records: tuple[Record, ...]


def parse_resolv_conf(text: str) -> list[str]:
    resolvers: list[str] = []
    for line in text.splitlines():
        stripped = line.split("#", 1)[0].strip()
        if stripped.startswith("nameserver"):
            parts = stripped.split()
            if len(parts) >= 2 and parts[1] not in resolvers:
                resolvers.append(parts[1])
    return resolvers


def parse_dig(text: str) -> dict[str, object]:
    """Parse the subset of dig output used by this tool."""
    match = _RC.search(text)
    if not match:
        raise ValueError("dig output has no status header")
    flags_match = _FLAGS.search(text)
    flags = tuple(flags_match.group(1).split()) if flags_match else ()
    records: list[Record] = []
    in_answer = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == ";; ANSWER SECTION:":
            in_answer = True
            continue
        if in_answer and (not stripped or stripped.startswith(";;")):
            break
        if not in_answer:
            continue
        fields = stripped.split()
        if len(fields) < 5:
            continue
        ttl = int(fields[1]) if fields[1].isdigit() else None
        records.append(Record(fields[0], ttl, fields[3].upper(), " ".join(fields[4:])))
    return {"rcode": match.group(1), "flags": flags, "records": records}


def run_dig(name: str, rtype: str, server: str | None, *, recurse: bool) -> dict[str, object]:
    if shutil.which("dig") is None:
        raise RuntimeError("dig is not installed (install bind-utils)")
    command = ["dig"]
    if server:
        command.append(f"@{server}")
    command.extend([name, rtype, "+time=3", "+tries=1", "+dnssec", "+noall", "+comments", "+answer"])
    if not recurse:
        command.append("+norecurse")
    result = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=15
    )
    if result.returncode != 0 and "status:" not in result.stdout:
        raise RuntimeError(result.stderr.strip() or f"dig failed for {name}")
    return parse_dig(result.stdout)


def _zone_candidates(name: str) -> list[str]:
    clean = name.rstrip(".")
    labels = clean.split(".")
    return [".".join(labels[index:]) for index in range(len(labels))]


def discover_authoritative(name: str, resolver: str) -> list[str]:
    """Find NS addresses from the recursive resolver; empty on any failure."""
    zone_ns: list[str] = []
    for zone in _zone_candidates(name):
        try:
            result = run_dig(zone, "NS", resolver, recurse=True)
        except (RuntimeError, ValueError, subprocess.SubprocessError):
            return []
        zone_ns = [record.value.rstrip(".") for record in result["records"] if record.type == "NS"]
        if zone_ns:
            break
    addresses: list[str] = []
    for ns_name in zone_ns:
        try:
            for record in run_dig(ns_name, "A", resolver, recurse=True)["records"]:
                if record.type == "A" and record.value not in addresses:
                    addresses.append(record.value)
        except (RuntimeError, ValueError, subprocess.SubprocessError):
            continue
    return addresses


def final_values(answer: Answer, rtype: str) -> tuple[str, ...]:
    return tuple(sorted(record.value for record in answer.records if record.type == rtype))


def render_human(name: str, rtype: str, answers: list[Answer]) -> str:
    lines = [f"DNS path check: {name} ({rtype})", ""]
    for answer in answers:
        flags = ",".join(answer.flags)
        lines.append(f"{answer.source} @ {answer.server}: {answer.rcode}; flags={flags or '-'}")
        for record in answer.records:
            lines.append(f"  {record.name} {record.ttl if record.ttl is not None else '?'} {record.type} {record.value}")
        if not answer.records:
            lines.append("  (no matching answer records)")
    recurse = [a for a in answers if a.source == "recursive"]
    authoritative = [a for a in answers if a.source == "authoritative"]
    if recurse and authoritative:
        left = {value for item in recurse for value in final_values(item, rtype)}
        right = {value for item in authoritative for value in final_values(item, rtype)}
        if left == right:
            lines.extend(["", "Recursive and authoritative final values match."])
        else:
            lines.extend(["", f"Difference: recursive={sorted(left)} authoritative={sorted(right)}"])
        ad = any("ad" in item.flags for item in recurse)
        lines.append(f"DNSSEC AD flag on recursive answer: {'yes' if ad else 'no'}")
    lines.extend(["", "Read-only DNS inspection; this does not change resolver or zone configuration."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compare DNS answers from configured resolvers with authoritative servers. "
            "Read-only; requires dig."
        ),
        epilog="Exit codes: 0 = check completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("name", help="DNS name to query")
    parser.add_argument("--type", choices=("A", "AAAA", "CNAME"), default="A")
    parser.add_argument("--authoritative", action="append", default=[], help="authoritative server IP (repeatable)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        resolv_text = Path("/etc/resolv.conf").read_text(encoding="utf-8")
    except OSError as exc:
        print(f"dns_path_check: cannot read /etc/resolv.conf: {exc}", file=sys.stderr)
        return 1
    resolvers = parse_resolv_conf(resolv_text)
    if not resolvers:
        print("dns_path_check: no nameserver entries in /etc/resolv.conf", file=sys.stderr)
        return 1
    answers: list[Answer] = []
    try:
        for resolver in resolvers:
            parsed = run_dig(args.name, args.type, resolver, recurse=True)
            answers.append(
                Answer("recursive", resolver, str(parsed["rcode"]), tuple(parsed["flags"]), tuple(parsed["records"]))
            )
        auth_servers = list(args.authoritative)
        if not auth_servers:
            auth_servers = discover_authoritative(args.name, resolvers[0])
        for server in auth_servers:
            parsed = run_dig(args.name, args.type, server, recurse=False)
            answers.append(
                Answer("authoritative", server, str(parsed["rcode"]), tuple(parsed["flags"]), tuple(parsed["records"]))
            )
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"dns_path_check: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "name": args.name,
                    "type": args.type,
                    "resolvers": resolvers,
                    "answers": [asdict(item) for item in answers],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(args.name, args.type, answers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
