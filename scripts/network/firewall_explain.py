#!/usr/bin/env python3
"""Explain the firewalld zone decision for one port on a RHEL host.

Read-only. Resolves the relevant zone, inspects its firewalld configuration,
and reports which port, service, or protocol entry allows the query. Rich rules
are shown for review but are not fully interpreted; this is not a packet trace.

Example:
    sudo python3 scripts/firewall_explain.py --port 443 --interface eth0
    python3 scripts/firewall_explain.py --port 22 --zone public --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from typing import Callable

__version__ = "1.0.0"
_ZONE_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


@dataclass(frozen=True)
class ZoneFacts:
    name: str
    target: str
    interfaces: tuple[str, ...]
    sources: tuple[str, ...]
    services: tuple[str, ...]
    ports: tuple[str, ...]
    protocols: tuple[str, ...]
    rich_rules: tuple[str, ...]


def _split(value: str) -> tuple[str, ...]:
    # firewall-cmd prints services, ports, and protocols as space-separated lists.
    return tuple(value.split())


def parse_zone_info(text: str) -> ZoneFacts:
    """Parse the text from `firewall-cmd --info-zone=<zone>`."""
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("empty firewall-cmd zone output")
    name = lines[0].split()[0]
    fields: dict[str, str] = {}
    rich_rules: list[str] = []
    in_rich = False
    for line in lines[1:]:
        stripped = line.strip()
        if in_rich:
            rich_rules.append(stripped)
            continue
        if ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key == "rich rules":
            if value:
                rich_rules.append(value)
            in_rich = True
        else:
            fields[key] = value
    return ZoneFacts(
        name=name,
        target=fields.get("target", "default"),
        interfaces=_split(fields.get("interfaces", "")),
        sources=_split(fields.get("sources", "")),
        services=_split(fields.get("services", "")),
        ports=_split(fields.get("ports", "")),
        protocols=_split(fields.get("protocols", "")),
        rich_rules=tuple(rich_rules),
    )


def port_entry_matches(entry: str, port: int, protocol: str) -> bool:
    """Match a firewalld port entry such as 443/tcp or 8000-8100/tcp."""
    if "/" not in entry:
        return False
    port_part, entry_protocol = entry.rsplit("/", 1)
    if entry_protocol.lower() not in (protocol.lower(), "any"):
        return False
    try:
        if "-" in port_part:
            low, high = (int(part) for part in port_part.split("-", 1))
            return low <= port <= high
        return int(port_part) == port
    except ValueError:
        return False


def evaluate_ports(
    zone: ZoneFacts,
    port: int,
    protocol: str,
    service_ports: Callable[[str], tuple[str, ...]],
) -> dict[str, object]:
    """Find direct allow evidence for a port without mutating the firewall."""
    reasons: list[str] = []
    matching_ports = [entry for entry in zone.ports if port_entry_matches(entry, port, protocol)]
    if matching_ports:
        reasons.append("explicit port: " + ", ".join(matching_ports))
    matched_services: list[str] = []
    for service in zone.services:
        try:
            ports = service_ports(service)
        except RuntimeError:
            ports = ()
        if any(port_entry_matches(entry, port, protocol) for entry in ports):
            matched_services.append(service)
    if matched_services:
        reasons.append("allowed service: " + ", ".join(matched_services))
    if protocol in {entry.lower() for entry in zone.protocols}:
        reasons.append(f"whole protocol allowed: {protocol}")
    rich_hints = [rule for rule in zone.rich_rules if str(port) in rule]
    return {
        "allowed_by_direct_rule": bool(reasons),
        "reasons": reasons,
        "matched_services": matched_services,
        "rich_rule_hints": rich_hints,
    }


def _firewall_cmd(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            ["firewall-cmd", *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except OSError as exc:
        raise RuntimeError(f"cannot run firewall-cmd: {exc}") from exc
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"firewall-cmd {' '.join(args)} failed")
    return result


def service_ports(service: str) -> tuple[str, ...]:
    result = _firewall_cmd([f"--info-service={service}"], check=False)
    if result.returncode != 0:
        raise RuntimeError(f"cannot read firewalld service {service!r}")
    for line in result.stdout.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "ports":
            return _split(value.strip())
    return ()


def resolve_zone(zone: str | None, interface: str | None, source: str | None) -> tuple[str, str]:
    if zone:
        if not _ZONE_RE.fullmatch(zone):
            raise RuntimeError(f"invalid zone name {zone!r}")
        return zone, "explicit --zone"
    if source:
        result = _firewall_cmd([f"--get-zone-of-source={source}"], check=False)
        candidate = result.stdout.strip()
        if result.returncode == 0 and candidate and candidate.lower() != "no zone":
            return candidate, "source address"
    if interface:
        result = _firewall_cmd([f"--get-zone-of-interface={interface}"], check=False)
        candidate = result.stdout.strip()
        if result.returncode == 0 and candidate and candidate.lower() != "no zone":
            return candidate, "interface"
    candidate = _firewall_cmd(["--get-default-zone"]).stdout.strip()
    if not candidate or not _ZONE_RE.fullmatch(candidate):
        raise RuntimeError("firewalld did not return a valid zone")
    return candidate, "default zone" if not (interface or source) else "default zone (no active binding found)"


def render_human(
    query_port: int,
    query_protocol: str,
    zone: ZoneFacts,
    selected_by: str,
    decision: dict[str, object],
) -> str:
    lines = [
        "Firewall explanation (firewalld)",
        f"Query: {query_protocol}/{query_port}",
        f"Zone: {zone.name} (selected by {selected_by})",
        f"Target: {zone.target}",
        "Interfaces: " + (", ".join(zone.interfaces) or "(none)"),
        "Sources: " + (", ".join(zone.sources) or "(none)"),
        "",
    ]
    if decision["allowed_by_direct_rule"]:
        lines.append("Result: directly allowed by the zone configuration.")
        lines.extend(f"  - {reason}" for reason in decision["reasons"])
    else:
        lines.append("Result: no direct allow found in this zone's services, ports, or protocols.")
    rich = decision["rich_rule_hints"]
    if rich:
        lines.extend(["", "Rich rules mentioning this port (review these manually):"])
        lines.extend(f"  - {rule}" for rule in rich)
    if zone.target in {"DROP", "REJECT"}:
        lines.append(f"Zone target is {zone.target}; unmatched traffic is not accepted.")
    lines.extend(
        [
            "",
            "Scope: firewalld runtime zone data only. Direct nftables rules, source NAT,",
            "and rich-rule ordering are not fully evaluated. This is not a packet trace.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain the firewalld zone decision for one port. Read-only; "
            "requires firewalld and firewall-cmd."
        ),
        epilog="Exit codes: 0 = analysis completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--port", type=int, required=True, help="port number to query")
    parser.add_argument("--protocol", choices=("tcp", "udp", "sctp", "dccp"), default="tcp")
    parser.add_argument("--interface", help="interface name used to select a zone")
    parser.add_argument("--source", help="source address or CIDR used to select a zone")
    parser.add_argument("--zone", help="use this zone instead of resolving one")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 0 < args.port <= 65535:
        print("firewall_explain: --port must be between 1 and 65535", file=sys.stderr)
        return 2
    try:
        zone_name, selected_by = resolve_zone(args.zone, args.interface, args.source)
        zone = parse_zone_info(_firewall_cmd([f"--info-zone={zone_name}"]).stdout)
        decision = evaluate_ports(zone, args.port, args.protocol, service_ports)
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"firewall_explain: {exc}", file=sys.stderr)
        return 1
    if args.json:
        payload = {
            "query": {"port": args.port, "protocol": args.protocol},
            "zone": asdict(zone),
            "selected_by": selected_by,
            "decision": decision,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_human(args.port, args.protocol, zone, selected_by, decision))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
