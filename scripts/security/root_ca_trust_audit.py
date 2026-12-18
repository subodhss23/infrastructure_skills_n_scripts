#!/usr/bin/env python3
"""Audit trusted root CA certificates against expiry and a baseline.

Read-only. Parses PEM bundles such as
/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem, fingerprints each
certificate, checks expiry and weak public keys, and optionally compares with a
saved baseline. It never edits the trust store or fetches certificates.

Examples:
    sudo python3 scripts/root_ca_trust_audit.py
    sudo python3 scripts/root_ca_trust_audit.py --write-baseline ca-baseline.json
    sudo python3 scripts/root_ca_trust_audit.py --baseline ca-baseline.json --json
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

__version__ = "1.0.0"
_DEFAULT_BUNDLES = (
    Path("/etc/pki/ca-trust/extracted/pem/tls-ca-bundle.pem"),
    Path("/etc/ssl/certs/ca-certificates.crt"),
    Path("/etc/ssl/cert.pem"),
)
_PEM_BLOCK = re.compile(
    r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", re.DOTALL
)
_NAME_LABELS = {
    "countryName": "C",
    "stateOrProvinceName": "ST",
    "localityName": "L",
    "organizationName": "O",
    "organizationalUnitName": "OU",
    "commonName": "CN",
    "emailAddress": "emailAddress",
}


@dataclass(frozen=True)
class Certificate:
    fingerprint: str
    subject: str
    issuer: str
    not_before: str
    not_after: str
    serial: str
    key_bits: int | None
    key_algorithm: str | None


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    fingerprint: str
    subject: str
    detail: str


def _name(value: object) -> str:
    if not isinstance(value, (tuple, list)):
        return str(value)
    parts: list[str] = []
    for rdn in value:
        if isinstance(rdn, (tuple, list)):
            for key, text in rdn:
                parts.append(f"{_NAME_LABELS.get(str(key), str(key))}={text}")
    return ", ".join(parts) or str(value)


def _openssl_key_details(pem: str) -> tuple[int | None, str | None]:
    if shutil.which("openssl") is None:
        return None, None
    try:
        result = subprocess.run(
            ["openssl", "x509", "-noout", "-text"],
            input=pem,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
    if result.returncode != 0:
        return None, None
    bits_match = re.search(r"Public-Key:\s*\((\d+)\s+bit\)", result.stdout)
    algorithm_match = re.search(r"Public Key Algorithm:\s*(\S+)", result.stdout)
    return (
        int(bits_match.group(1)) if bits_match else None,
        algorithm_match.group(1) if algorithm_match else None,
    )


def _decode_pem(pem: str) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False, encoding="ascii") as handle:
        handle.write(pem)
        name = handle.name
    try:
        return ssl._ssl._test_decode_cert(name)
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


def parse_bundle(text: str) -> tuple[list[Certificate], int]:
    """Parse PEM blocks; return (certificates, skipped_invalid_blocks)."""
    certificates: list[Certificate] = []
    skipped = 0
    for block in _PEM_BLOCK.findall(text):
        body = re.search(
            r"-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----", block, re.DOTALL
        )
        if body is None:
            skipped += 1
            continue
        try:
            der = base64.b64decode("".join(body.group(1).split()), validate=True)
            decoded = _decode_pem(block)
        except (ValueError, OSError, ssl.SSLError):
            skipped += 1
            continue
        bits, algorithm = _openssl_key_details(block)
        certificates.append(
            Certificate(
                fingerprint="SHA256:" + base64.b64encode(hashlib.sha256(der).digest()).decode().rstrip("="),
                subject=_name(decoded.get("subject")),
                issuer=_name(decoded.get("issuer")),
                not_before=str(decoded.get("notBefore") or ""),
                not_after=str(decoded.get("notAfter") or ""),
                serial=str(decoded.get("serialNumber") or ""),
                key_bits=bits,
                key_algorithm=algorithm,
            )
        )
    return certificates, skipped


def audit_certificates(
    certificates: list[Certificate],
    *,
    baseline: set[str] | None = None,
    now: datetime | None = None,
) -> list[Finding]:
    current_time = now or datetime.now(timezone.utc)
    findings: list[Finding] = []
    current = {cert.fingerprint for cert in certificates}
    for cert in certificates:
        try:
            expiry = datetime.fromtimestamp(
                ssl.cert_time_to_seconds(cert.not_after), tz=timezone.utc
            )
            days = (expiry - current_time).days
        except (ValueError, OverflowError, OSError):
            days = None
        if days is not None and days < 0:
            findings.append(
                Finding("high", "expired", cert.fingerprint, cert.subject, f"expired {abs(days)} day(s) ago")
            )
        elif days is not None and days <= 30:
            findings.append(
                Finding("medium", "expires-soon", cert.fingerprint, cert.subject, f"expires in {days} day(s)")
            )
        if (
            cert.key_bits is not None
            and cert.key_algorithm is not None
            and (
                ("rsa" in cert.key_algorithm.lower() and cert.key_bits < 2048)
                or ("ec" in cert.key_algorithm.lower() and cert.key_bits < 256)
                or "dsa" in cert.key_algorithm.lower()
            )
        ):
            findings.append(
                Finding(
                    "high",
                    "weak-key",
                    cert.fingerprint,
                    cert.subject,
                    f"{cert.key_algorithm} {cert.key_bits}-bit key",
                )
            )
    if baseline is not None:
        by_fingerprint = {cert.fingerprint: cert for cert in certificates}
        for fingerprint in sorted(current - baseline):
            cert = by_fingerprint[fingerprint]
            findings.append(
                Finding("high", "added-root", fingerprint, cert.subject, "not present in the saved baseline")
            )
        for fingerprint in sorted(baseline - current):
            findings.append(
                Finding("medium", "removed-root", fingerprint, "(not in current bundle)", "present in the saved baseline")
            )
    return findings


def _load_baseline(path: Path) -> set[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    entries = payload.get("certificates", [])
    return {str(entry["fingerprint"]) for entry in entries}


def write_baseline(path: Path, certificates: list[Certificate]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".ca-baseline-", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(
                {"certificates": [asdict(item) for item in sorted(certificates, key=lambda c: c.fingerprint)]},
                stream,
                indent=2,
                sort_keys=True,
            )
            stream.write("\n")
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        finally:
            raise


def render_human(certificates: list[Certificate], findings: list[Finding], skipped: int) -> str:
    lines = [f"Root CA trust audit: {len(certificates)} certificate(s)"]
    if skipped:
        lines.append(f"{skipped} PEM block(s) could not be decoded")
    if not findings:
        lines.append("No expiry, weak-key, or baseline findings.")
        return "\n".join(lines)
    lines.append(f"{len(findings)} finding(s):")
    for item in findings:
        lines.append(f"  [{item.severity}] {item.code}: {item.subject} {item.fingerprint} — {item.detail}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit trusted root CA certificates for expiry, weak keys, and "
            "unapproved changes. Read-only; never edits the trust store."
        ),
        epilog="Exit codes: 0 = audit completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("--bundle", type=Path, action="append", help="PEM bundle to audit (repeatable)")
    parser.add_argument("--baseline", type=Path, help="saved JSON baseline to compare")
    parser.add_argument("--write-baseline", type=Path, metavar="FILE", help="save current fingerprints as baseline")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    bundles = args.bundle or [path for path in _DEFAULT_BUNDLES if path.is_file()]
    if not bundles:
        print("root_ca_trust_audit: no PEM bundle found; pass --bundle", file=sys.stderr)
        return 1
    try:
        baseline = _load_baseline(args.baseline) if args.baseline else None
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"root_ca_trust_audit: cannot read baseline: {exc}", file=sys.stderr)
        return 1
    certificates: list[Certificate] = []
    skipped = 0
    try:
        for bundle in bundles:
            found, bad = parse_bundle(bundle.read_text(encoding="utf-8"))
            certificates.extend(found)
            skipped += bad
        if args.write_baseline:
            write_baseline(args.write_baseline, certificates)
    except (OSError, ValueError) as exc:
        print(f"root_ca_trust_audit: {exc}", file=sys.stderr)
        return 1
    findings = audit_certificates(certificates, baseline=baseline)
    if args.json:
        print(
            json.dumps(
                {
                    "certificate_count": len(certificates),
                    "skipped_blocks": skipped,
                    "findings": [asdict(item) for item in findings],
                    "certificates": [asdict(item) for item in sorted(certificates, key=lambda c: c.fingerprint)],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(certificates, findings, skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
