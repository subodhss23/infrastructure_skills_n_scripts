#!/usr/bin/env python3
"""Collect local Secure Boot and kernel-integrity evidence on Linux.

Read-only report. It checks Secure Boot, kernel lockdown, kernel taint flags,
module-signature enforcement, and EFI boot presence. It is local evidence, not
a cryptographic remote attestation and not proof that the host is trusted.

Example:
    sudo python3 scripts/secure_boot_attestation.py
    python3 scripts/secure_boot_attestation.py --json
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

_TAINT_FLAGS = (
    "proprietary module",
    "forced module load",
    "kernel out-of-spec",
    "forced module unload",
    "machine check",
    "bad page",
    "user-requested taint",
    "kernel oops or die",
    "overridden ACPI table",
    "warning",
    "staging driver",
    "firmware workaround",
    "out-of-tree module",
    "unsigned module",
    "softlockup",
    "livepatch",
    "auxiliary taint",
    "randstruct",
    "test taint",
)


@dataclass(frozen=True)
class Evidence:
    uefi_boot: bool | None
    secure_boot: str
    lockdown: str
    tainted: int | None
    taint_flags: tuple[str, ...]
    command_line: str
    module_signature_enforcement: bool | None


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    detail: str


def parse_secure_boot(mokutil_output: str | None) -> str:
    """Return enabled, disabled, unsupported, or unknown."""
    if not mokutil_output:
        return "unknown"
    lowered = mokutil_output.lower()
    if "secureboot enabled" in lowered:
        return "enabled"
    if "secureboot disabled" in lowered:
        return "disabled"
    if "not supported" in lowered:
        return "unsupported"
    return "unknown"


def parse_lockdown(text: str | None) -> str:
    """Return the bracketed active lockdown mode, or none/unknown."""
    if not text:
        return "unknown"
    match = re.search(r"\[([^\]]+)\]", text)
    if match:
        return match.group(1).strip()
    value = text.strip().lower()
    return value if value in {"none", "integrity", "confidentiality"} else "unknown"


def decode_taint(value: int | None) -> tuple[str, ...]:
    """Decode /proc/sys/kernel/tainted bits into readable flags."""
    if value is None:
        return ()
    flags = []
    for bit, label in enumerate(_TAINT_FLAGS):
        if value & (1 << bit):
            flags.append(label)
    return tuple(flags)


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def _mokutil_state() -> str | None:
    if shutil.which("mokutil") is None:
        return None
    try:
        result = subprocess.run(
            ["mokutil", "--sb-state"], check=False, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else result.stdout + result.stderr


def collect_evidence() -> Evidence:
    raw_taint = _read(Path("/proc/sys/kernel/tainted"))
    try:
        tainted = int(raw_taint) if raw_taint is not None else None
    except ValueError:
        tainted = None
    cmdline = _read(Path("/proc/cmdline")) or ""
    uefi = Path("/sys/firmware/efi").is_dir() if Path("/sys/firmware/efi").exists() else None
    signed = "module.sig_enforce=1" in cmdline.split()
    return Evidence(
        uefi_boot=uefi,
        secure_boot=parse_secure_boot(_mokutil_state()),
        lockdown=parse_lockdown(_read(Path("/sys/kernel/security/lockdown"))),
        tainted=tainted,
        taint_flags=decode_taint(tainted),
        command_line=cmdline,
        module_signature_enforcement=signed,
    )


def analyze(evidence: Evidence) -> list[Finding]:
    findings: list[Finding] = []
    if evidence.secure_boot == "disabled":
        findings.append(Finding("high", "secure-boot-disabled", "Secure Boot is disabled"))
    elif evidence.secure_boot in {"unknown", "unsupported"}:
        findings.append(
            Finding("info", "secure-boot-unknown", f"Secure Boot state: {evidence.secure_boot}")
        )
    if evidence.lockdown == "none":
        findings.append(Finding("medium", "lockdown-none", "kernel lockdown is not active"))
    elif evidence.lockdown == "unknown":
        findings.append(Finding("info", "lockdown-unknown", "lockdown evidence is unavailable"))
    for flag in evidence.taint_flags:
        if flag in {"unsigned module", "forced module load", "forced module unload"}:
            findings.append(Finding("high", "kernel-taint", f"kernel taint flag: {flag}"))
        else:
            findings.append(Finding("medium", "kernel-taint", f"kernel taint flag: {flag}"))
    if evidence.uefi_boot is False:
        findings.append(
            Finding("medium", "non-uefi-boot", "not booted via UEFI; Secure Boot evidence is limited")
        )
    if evidence.module_signature_enforcement:
        findings.append(
            Finding("info", "module-signature-enforced", "module.sig_enforce=1 is present")
        )
    return findings


def render_human(evidence: Evidence, findings: list[Finding]) -> str:
    lines = [
        "Secure Boot and kernel-integrity evidence",
        f"UEFI boot: {evidence.uefi_boot}",
        f"Secure Boot: {evidence.secure_boot}",
        f"Kernel lockdown: {evidence.lockdown}",
        f"Kernel taint value: {evidence.tainted}",
        f"Kernel taint flags: {', '.join(evidence.taint_flags) or 'none'}",
        f"module.sig_enforce: {evidence.module_signature_enforcement}",
        "",
    ]
    if findings:
        lines.append("Findings:")
        lines.extend(f"  [{item.severity}] {item.detail}" for item in findings)
    else:
        lines.append("No findings from the available evidence.")
    lines.extend(
        [
            "",
            "Local evidence only: this is not a remote attestation or a patch-level guarantee.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Report Secure Boot, lockdown, and kernel-taint evidence from the local "
            "Linux host. Read-only."
        ),
        epilog="Exit codes: 0 = report completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        evidence = collect_evidence()
    except (OSError, ValueError) as exc:
        print(f"secure_boot_attestation: {exc}", file=sys.stderr)
        return 1
    findings = analyze(evidence)
    if args.json:
        print(
            json.dumps(
                {"evidence": asdict(evidence), "findings": [asdict(item) for item in findings]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(evidence, findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
