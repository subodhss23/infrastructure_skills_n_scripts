#!/usr/bin/env python3
"""Preview pending dnf updates and their likely restart/reboot impact.

Read-only. Reads `dnf check-update` and `dnf check-update --security`, then adds
`needs-restarting` hints when that helper is installed. It never installs,
upgrades, restarts, or reboots anything.

Example:
    sudo python3 scripts/dnf_update_impact.py
    sudo python3 scripts/dnf_update_impact.py --json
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
_KERNEL_PACKAGES = {"kernel", "kernel-core", "kernel-modules", "kernel-uki-virt"}
_CORE_PACKAGES = {
    "glibc",
    "systemd",
    "openssl",
    "openssl-libs",
    "openssh",
    "sudo",
    "pam",
    "dbus",
    "dbus-broker",
    "networkmanager",
    "linux-firmware",
}
_CHECK_UPDATE_LINE = re.compile(r"^(\S+)\s+(\S+)\s+(\S+)\s*$")


@dataclass(frozen=True)
class Update:
    name: str
    arch: str
    version: str
    repository: str
    security: bool = False
    impact: str = "review"


def parse_check_update(text: str, *, security: bool = False) -> list[Update]:
    updates: list[Update] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("obsoleting"):
            break
        if not stripped or stripped.lower().startswith(("last metadata", "security:")):
            continue
        match = _CHECK_UPDATE_LINE.match(stripped)
        if not match or "." not in match.group(1):
            continue
        package, arch = match.group(1).rsplit(".", 1)
        if package.lower() in {"package", "name"}:
            continue
        name_lower = package.lower()
        if name_lower in _KERNEL_PACKAGES:
            impact = "reboot-likely"
        elif name_lower in _CORE_PACKAGES:
            impact = "restart-check"
        else:
            impact = "review"
        updates.append(Update(package, arch, match.group(2), match.group(3), security, impact))
    return updates


def combine_updates(all_updates: list[Update], security_updates: list[Update]) -> list[Update]:
    security_keys = {(item.name.lower(), item.version) for item in security_updates}
    combined = []
    seen: set[tuple[str, str]] = set()
    for item in all_updates:
        key = (item.name.lower(), item.version)
        if key in seen:
            continue
        seen.add(key)
        combined.append(
            Update(
                item.name,
                item.arch,
                item.version,
                item.repository,
                key in security_keys,
                item.impact,
            )
        )
    # Include a security update even if the full-list parse missed it.
    for item in security_updates:
        key = (item.name.lower(), item.version)
        if key not in seen:
            combined.append(item)
            seen.add(key)
    return sorted(combined, key=lambda item: (item.name.lower(), item.arch, item.version))


def _run(command: list[str], *, allowed_codes: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"cannot run {' '.join(command)}: {exc}") from exc
    if result.returncode not in allowed_codes:
        raise RuntimeError(result.stderr.strip() or f"{' '.join(command)} failed")
    return result


def check_updates(*, security: bool = False) -> list[Update]:
    if shutil.which("dnf") is None:
        raise RuntimeError("dnf is not installed or not on PATH")
    command = ["dnf", "check-update", "--quiet"]
    if security:
        command.append("--security")
    result = _run(command, allowed_codes=(0, 100))
    return parse_check_update(result.stdout, security=security)


def reboot_hint() -> dict[str, object]:
    path = shutil.which("needs-restarting")
    if path is None:
        return {"available": False}
    result = _run([path, "-r"], allowed_codes=(0, 1))
    required = result.returncode == 1
    services: list[str] = []
    service_result = _run([path, "-s"], allowed_codes=(0, 1))
    if service_result.returncode == 0:
        services = [line.strip() for line in service_result.stdout.splitlines() if line.strip()]
    return {"available": True, "reboot_required": required, "services": services}


def summarize(updates: list[Update], hint: dict[str, object]) -> dict[str, object]:
    return {
        "pending_updates": len(updates),
        "security_updates": sum(1 for item in updates if item.security),
        "reboot_likely": [item.name for item in updates if item.impact == "reboot-likely"],
        "restart_check": [item.name for item in updates if item.impact == "restart-check"],
        "updates": [asdict(item) for item in updates],
        "needs_restarting": hint,
    }


def render_human(updates: list[Update], hint: dict[str, object]) -> str:
    security = sum(1 for item in updates if item.security)
    lines = [
        f"Pending dnf updates: {len(updates)} ({security} security)",
        "",
    ]
    if not updates:
        lines.append("No pending updates reported by dnf.")
    else:
        for item in updates:
            marker = "security" if item.security else "update"
            lines.append(
                f"  {item.name}.{item.arch} {item.version} [{item.repository}] "
                f"{marker}, {item.impact}"
            )
    lines.extend(["", "Restart/reboot hints:"])
    if not hint.get("available"):
        lines.append("  needs-restarting is not installed; kernel/core package names are the only signal.")
    else:
        lines.append(f"  reboot required: {bool(hint.get('reboot_required'))}")
        services = hint.get("services") or []
        if services:
            lines.append("  services flagged: " + ", ".join(str(item) for item in services))
    lines.extend(
        [
            "",
            "Heuristic only: review advisories and your change window. Nothing was installed or restarted.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Preview pending dnf updates and likely restart/reboot impact. "
            "Read-only; requires dnf."
        ),
        epilog="Exit codes: 0 = report completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        all_updates = check_updates()
        security_updates = check_updates(security=True)
        hint = reboot_hint()
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"dnf_update_impact: {exc}", file=sys.stderr)
        return 1
    updates = combine_updates(all_updates, security_updates)
    if args.json:
        print(json.dumps(summarize(updates, hint), indent=2, sort_keys=True))
    else:
        print(render_human(updates, hint))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
