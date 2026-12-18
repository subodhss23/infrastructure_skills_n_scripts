#!/usr/bin/env python3
"""Collect Linux host evidence needed for a privileged-access review.

Read-only. Reads passwd/group/sudoers, authorized_keys, setuid/setgid files,
and file capabilities. It prints fingerprints and metadata, never private
keys, and changes no permissions or account state.

Example:
    sudo python3 scripts/privileged_access_evidence.py
    python3 scripts/privileged_access_evidence.py --root ./host-root --json
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_KEY_TYPES = {
    "ssh-ed25519",
    "ssh-rsa",
    "ecdsa-sha2-nistp256",
    "ecdsa-sha2-nistp384",
    "ecdsa-sha2-nistp521",
    "sk-ssh-ed25519@openssh.com",
    "sk-ecdsa-sha2-nistp256@openssh.com",
}
_PRIVILEGED_GROUPS = {"root", "wheel", "adm", "sudo", "docker", "podman", "libvirt", "lxd"}
_SCAN_ROOTS = ("bin", "sbin", "usr/bin", "usr/sbin", "usr/local/bin", "usr/local/sbin", "opt")


@dataclass(frozen=True)
class Account:
    name: str
    uid: int
    gid: int
    home: str


@dataclass(frozen=True)
class GroupAccess:
    name: str
    gid: int
    members: tuple[str, ...]


@dataclass(frozen=True)
class AuthorizedKey:
    source: str
    line: int
    key_type: str
    fingerprint: str
    options: str


@dataclass(frozen=True)
class SpecialFile:
    path: str
    mode: str
    kind: str


@dataclass(frozen=True)
class FileCapability:
    path: str
    capabilities: str


def _read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def parse_passwd(text: str) -> list[Account]:
    accounts: list[Account] = []
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) < 7:
            continue
        try:
            accounts.append(Account(fields[0], int(fields[2]), int(fields[3]), fields[5]))
        except ValueError:
            continue
    return accounts


def parse_group(text: str) -> list[tuple[str, int, tuple[str, ...]]]:
    groups = []
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) < 4:
            continue
        try:
            gid = int(fields[2])
        except ValueError:
            continue
        members = tuple(item for item in fields[3].split(",") if item)
        groups.append((fields[0], gid, members))
    return groups


def _fingerprint(blob: str) -> str:
    raw = base64.b64decode(blob, validate=True)
    return "SHA256:" + base64.b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")


def parse_authorized_keys(text: str, source: str) -> list[AuthorizedKey]:
    entries: list[AuthorizedKey] = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        fields = stripped.split()
        index = next((i for i, value in enumerate(fields) if value in _KEY_TYPES), None)
        if index is None or index + 1 >= len(fields):
            continue
        try:
            fp = _fingerprint(fields[index + 1])
        except (ValueError, TypeError):
            continue
        options = " ".join(fields[:index]) if index else ""
        entries.append(AuthorizedKey(source, number, fields[index], fp, options))
    return entries


def _mapped_path(root: Path, relative: str) -> str:
    return "/" + str(Path(relative).as_posix()).lstrip("/")


def special_mode_kind(mode: int) -> str | None:
    kinds = []
    if mode & stat.S_ISUID:
        kinds.append("setuid")
    if mode & stat.S_ISGID:
        kinds.append("setgid")
    return "+".join(kinds) or None


def scan_special_files(root: Path) -> list[SpecialFile]:
    results: list[SpecialFile] = []
    for relative in _SCAN_ROOTS:
        base = root / relative
        if not base.is_dir():
            continue
        for directory, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = [name for name in dirs if not (Path(directory) / name).is_symlink()]
            for name in files:
                path = Path(directory) / name
                try:
                    stats = path.lstat()
                except OSError:
                    continue
                if not stat.S_ISREG(stats.st_mode):
                    continue
                kind = special_mode_kind(stats.st_mode)
                if kind:
                    results.append(
                        SpecialFile(_mapped_path(root, str(path.relative_to(root))), stat.filemode(stats.st_mode), kind)
                    )
    return sorted(results, key=lambda item: item.path)


def parse_getcap(text: str, root: Path) -> list[FileCapability]:
    results: list[FileCapability] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        path_text, _, capabilities = line.partition(" ")
        if not capabilities:
            continue
        try:
            relative = Path(path_text).resolve().relative_to(root.resolve())
        except (ValueError, OSError):
            relative = Path(path_text)
        results.append(FileCapability(_mapped_path(root, str(relative)), capabilities.strip()))
    return results


def scan_capabilities(root: Path) -> tuple[list[FileCapability], list[str]]:
    if shutil.which("getcap") is None:
        return [], ["getcap is not installed; file capabilities were not scanned"]
    paths = [str(root / relative) for relative in _SCAN_ROOTS if (root / relative).is_dir()]
    if not paths:
        return [], []
    try:
        result = subprocess.run(
            ["getcap", "-r", *paths], check=False, capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return [], [f"getcap failed: {exc}"]
    return parse_getcap(result.stdout, root), ([result.stderr.strip()] if result.stderr.strip() else [])


def collect_evidence(root: Path) -> dict[str, object]:
    accounts = parse_passwd("\n".join(_read_lines(root / "etc/passwd")))
    groups = parse_group("\n".join(_read_lines(root / "etc/group")))
    warnings: list[str] = []
    findings: dict[str, object] = {
        "root": str(root),
        "uid_zero_accounts": [asdict(item) for item in accounts if item.uid == 0],
        "privileged_group_members": [
            asdict(GroupAccess(name, gid, members))
            for name, gid, members in groups
            if members and (gid == 0 or name.casefold() in _PRIVILEGED_GROUPS)
        ],
        "sudo_files": [],
        "authorized_keys": [],
        "special_files": [asdict(item) for item in scan_special_files(root)],
        "file_capabilities": [],
    }
    sudo_paths = [root / "etc/sudoers", *sorted((root / "etc/sudoers.d").glob("*"))]
    sudo_results = []
    for path in sudo_paths:
        if not path.is_file():
            continue
        rules = [
            line.strip()
            for line in _read_lines(path)
            if line.strip() and not line.lstrip().startswith("#")
        ]
        sudo_results.append({"path": _mapped_path(root, str(path.relative_to(root))), "rules": rules})
    findings["sudo_files"] = sudo_results

    keys: list[AuthorizedKey] = []
    for account in accounts:
        if not account.home.startswith("/"):
            continue
        path = root / account.home.lstrip("/") / ".ssh/authorized_keys"
        if path.is_file():
            keys.extend(parse_authorized_keys("\n".join(_read_lines(path)), _mapped_path(root, str(path.relative_to(root)))))
    findings["authorized_keys"] = [asdict(item) for item in keys]
    capabilities, capability_warnings = scan_capabilities(root)
    findings["file_capabilities"] = [asdict(item) for item in capabilities]
    warnings.extend(capability_warnings)
    if not accounts:
        warnings.append("no /etc/passwd records were readable")
    if warnings:
        findings["warnings"] = warnings
    return findings


def render_human(evidence: dict[str, object]) -> str:
    lines = [f"Privileged-access evidence (root: {evidence['root']})", ""]
    lines.append("UID-0 accounts: " + ", ".join(item["name"] for item in evidence["uid_zero_accounts"]))  # type: ignore[index]
    lines.append("Privileged group members: " + ", ".join(
        f"{item['name']}={','.join(item['members'])}" for item in evidence["privileged_group_members"]  # type: ignore[index]
    ))
    lines.append(f"Sudo files: {len(evidence['sudo_files'])}, authorized keys: {len(evidence['authorized_keys'])}, "
                 f"setuid/setgid files: {len(evidence['special_files'])}, file capabilities: {len(evidence['file_capabilities'])}")
    if evidence.get("warnings"):
        lines.append("Warnings: " + "; ".join(evidence["warnings"]))  # type: ignore[arg-type]
    lines.extend(["", "Read-only evidence. It does not revoke access or prove that access is authorized."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Collect host evidence for privileged-access review: UID-0 accounts, "
            "groups, sudo rules, authorized keys, setuid/setgid files, capabilities."
        ),
        epilog="Exit codes: 0 = evidence collected, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--root", type=Path, default=Path("/"), help="filesystem root to inspect (default: /)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.root.is_dir():
        print(f"privileged_access_evidence: not a directory: {args.root}", file=sys.stderr)
        return 1
    try:
        evidence = collect_evidence(args.root)
    except OSError as exc:
        print(f"privileged_access_evidence: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(evidence, indent=2, sort_keys=True, default=str))
    else:
        print(render_human(evidence))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
