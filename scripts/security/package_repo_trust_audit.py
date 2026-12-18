#!/usr/bin/env python3
"""Audit dnf repository configuration for package-trust problems.

Read-only. Checks enabled .repo files for missing signature checks, missing
GPG keys, insecure transports, and duplicate repository IDs. It never changes
dnf configuration and never prints credentials embedded in a URL.

Example:
    sudo python3 scripts/package_repo_trust_audit.py
    python3 scripts/package_repo_trust_audit.py --repo-dir ./fixtures --json
"""

from __future__ import annotations

import argparse
import configparser
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

__version__ = "1.0.0"


@dataclass(frozen=True)
class Finding:
    repository: str
    severity: str
    code: str
    source: str
    message: str


def sanitize_url(url: str) -> str:
    """Remove userinfo and query parameters before showing a repo URL."""
    parts = urlsplit(url.strip())
    host = parts.hostname or ""
    if parts.port:
        host += f":{parts.port}"
    return urlunsplit((parts.scheme, host, parts.path, "", ""))


def _truthy(value: str | None, *, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _urls(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def audit_repo_dir(repo_dir: Path) -> tuple[int, list[Finding]]:
    findings: list[Finding] = []
    seen_ids: set[str] = set()
    repo_files = sorted(repo_dir.glob("*.repo"))
    for path in repo_files:
        parser = configparser.ConfigParser(
            interpolation=None,
            strict=False,
            inline_comment_prefixes=("#", ";"),
        )
        try:
            parser.read(path, encoding="utf-8")
        except (OSError, configparser.Error):
            continue
        for repo_id in parser.sections():
            if repo_id == "main":
                continue
            section = parser[repo_id]
            if not _truthy(section.get("enabled"), default=True):
                continue
            if repo_id in seen_ids:
                findings.append(
                    Finding(repo_id, "high", "duplicate-repository-id", str(path),
                            "enabled repository ID is defined more than once")
                )
            seen_ids.add(repo_id)
            name = section.get("name", repo_id).strip() or repo_id

            gpgcheck = section.get("gpgcheck")
            if gpgcheck is None:
                findings.append(
                    Finding(repo_id, "medium", "gpgcheck-unset", str(path),
                            f"{name}: gpgcheck is not set in the repo file")
                )
            elif not _truthy(gpgcheck, default=True):
                findings.append(
                    Finding(repo_id, "high", "gpgcheck-disabled", str(path),
                            f"{name}: package signature checking is disabled")
                )
            if not _truthy(section.get("repo_gpgcheck"), default=False):
                findings.append(
                    Finding(repo_id, "medium", "repo-gpgcheck-not-enabled", str(path),
                            f"{name}: repository metadata signature checking is not enabled")
                )
            if _truthy(gpgcheck, default=True) and not section.get("gpgkey", "").strip():
                findings.append(
                    Finding(repo_id, "high", "gpgkey-missing", str(path),
                            f"{name}: gpgcheck is enabled but gpgkey is not configured")
                )

            for field in ("baseurl", "mirrorlist", "metalink", "gpgkey"):
                for url in _urls(section.get(field)):
                    shown = sanitize_url(url)
                    scheme = urlsplit(url).scheme.lower()
                    if scheme == "http":
                        severity = "high" if field in {"baseurl", "mirrorlist", "metalink"} else "medium"
                        code = "insecure-repo-transport" if severity == "high" else "insecure-gpgkey-url"
                        findings.append(
                            Finding(repo_id, severity, code, str(path),
                                    f"{name}: {field} uses unencrypted HTTP ({shown})")
                        )

    severity_rank = {"high": 0, "medium": 1}
    findings.sort(key=lambda item: (severity_rank.get(item.severity, 9), item.repository, item.code))
    return len(repo_files), findings


def render_human(repo_count: int, findings: list[Finding]) -> str:
    lines = [f"dnf repository trust audit: {repo_count} .repo file(s)", ""]
    if not findings:
        lines.append("No findings. Signature and transport settings look good in enabled repos.")
        return "\n".join(lines)
    lines.append(f"{len(findings)} finding(s):")
    for item in findings:
        lines.append(f"  [{item.severity}] {item.repository} {item.code}: {item.message} ({item.source})")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit enabled dnf repositories for package signature and transport "
            "trust. Read-only."
        ),
        epilog="Exit codes: 0 = audit completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--repo-dir", type=Path, default=Path("/etc/yum.repos.d"))
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.repo_dir.is_dir():
        print(f"package_repo_trust_audit: not a directory: {args.repo_dir}", file=sys.stderr)
        return 1
    try:
        repo_count, findings = audit_repo_dir(args.repo_dir)
    except OSError as exc:
        print(f"package_repo_trust_audit: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "repo_files": repo_count,
                    "findings": [asdict(item) for item in findings],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(repo_count, findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
