#!/usr/bin/env python3
"""Explain the TLS certificate chain served by a host.

Read-only. Connects with `openssl s_client`, parses the served certificate
chain, and reports SAN coverage, expiry, key and signature details, and the
OpenSSL verification result. It never prints private keys or changes a service.

Examples:
    python3 scripts/cert_chain_explainer.py example.com
    python3 scripts/cert_chain_explainer.py example.com --port 8443 --json
    python3 scripts/cert_chain_explainer.py example.com --cert local.pem --key local.key
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import ipaddress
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
_PEM_BLOCK = re.compile(
    r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", re.DOTALL
)
_VERIFY = re.compile(r"Verify return code:\s*(\d+)\s*\(([^)]*)\)")


@dataclass(frozen=True)
class CertificateInfo:
    order: int
    fingerprint: str
    subject: str
    issuer: str
    not_before: str
    not_after: str
    dns_names: tuple[str, ...]
    key_bits: int | None
    key_algorithm: str | None
    signature_algorithm: str | None
    expires_in_days: int | None


@dataclass(frozen=True)
class LocalMatch:
    certificate_matches_leaf: bool
    key_matches_certificate: bool | None


def _name(value: object) -> str:
    if not isinstance(value, (tuple, list)):
        return str(value)
    parts = []
    short = {"countryName": "C", "stateOrProvinceName": "ST", "localityName": "L",
             "organizationName": "O", "organizationalUnitName": "OU", "commonName": "CN"}
    for rdn in value:
        if isinstance(rdn, (tuple, list)):
            for key, text in rdn:
                parts.append(f"{short.get(str(key), str(key))}={text}")
    return ", ".join(parts) or str(value)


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


def _openssl_cert_details(pem: str) -> tuple[int | None, str | None, str | None]:
    if shutil.which("openssl") is None:
        return None, None, None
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
        return None, None, None
    if result.returncode != 0:
        return None, None, None
    bits = re.search(r"Public-Key:\s*\((\d+)\s+bit\)", result.stdout)
    key_alg = re.search(r"Public Key Algorithm:\s*(\S+)", result.stdout)
    sig_alg = re.search(r"Signature Algorithm:\s*(\S+)", result.stdout)
    return (
        int(bits.group(1)) if bits else None,
        key_alg.group(1) if key_alg else None,
        sig_alg.group(1) if sig_alg else None,
    )


def parse_served_certificates(text: str, hostname: str, *, now: datetime | None = None) -> list[CertificateInfo]:
    current = now or datetime.now(timezone.utc)
    result: list[CertificateInfo] = []
    for order, block in enumerate(_PEM_BLOCK.findall(text)):
        body = re.search(
            r"-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----", block, re.DOTALL
        )
        if not body:
            continue
        der = base64.b64decode("".join(body.group(1).split()), validate=True)
        decoded = _decode_pem(block)
        bits, key_alg, sig_alg = _openssl_cert_details(block)
        sans = tuple(
            str(value)
            for kind, value in decoded.get("subjectAltName", ())
            if kind in {"DNS", "IP Address"}
        )
        try:
            expiry = datetime.fromtimestamp(
                ssl.cert_time_to_seconds(str(decoded.get("notAfter") or "")), tz=timezone.utc
            )
            days: int | None = int((expiry - current).total_seconds() // 86400)
        except (ValueError, OverflowError, OSError):
            days = None
        result.append(
            CertificateInfo(
                order,
                "SHA256:" + base64.b64encode(hashlib.sha256(der).digest()).decode().rstrip("="),
                _name(decoded.get("subject")),
                _name(decoded.get("issuer")),
                str(decoded.get("notBefore") or ""),
                str(decoded.get("notAfter") or ""),
                sans,
                bits,
                key_alg,
                sig_alg,
                days,
            )
        )
    return result


def domain_matches(hostname: str, names: tuple[str, ...]) -> bool:
    """Check a hostname/IP against SAN DNS names or IP addresses."""
    target = hostname.rstrip(".").lower()
    try:
        ip = ipaddress.ip_address(target)
        return str(ip) in names
    except ValueError:
        pass
    for name in (item.rstrip(".").lower() for item in names):
        if name == target:
            return True
        if name.startswith("*.") and "." in target:
            suffix = name[2:]
            if target.endswith("." + suffix) and target.count(".") == name.count("."):
                return True
    return False


def parse_verify_result(text: str) -> tuple[int | None, str | None]:
    matches = _VERIFY.findall(text)
    if not matches:
        return None, None
    code, message = matches[-1]
    return int(code), message


def check_local_match(
    local_cert: Path,
    local_key: Path | None,
    served_leaf: CertificateInfo,
) -> LocalMatch:
    pem = local_cert.read_text(encoding="ascii")
    body = re.search(
        r"-----BEGIN CERTIFICATE-----(.*?)-----END CERTIFICATE-----", pem, re.DOTALL
    )
    if not body:
        raise ValueError("local certificate is not a PEM certificate")
    der = base64.b64decode("".join(body.group(1).split()), validate=True)
    fingerprint = "SHA256:" + base64.b64encode(hashlib.sha256(der).digest()).decode().rstrip("=")
    key_match: bool | None = None
    if local_key is not None:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        try:
            context.load_cert_chain(str(local_cert), str(local_key), password=os.environ.get("CERT_KEY_PASSWORD", ""))
            key_match = True
        except (ssl.SSLError, OSError, ValueError):
            key_match = False
    return LocalMatch(fingerprint == served_leaf.fingerprint, key_match)


def _s_client(host: str, port: int, servername: str | None) -> subprocess.CompletedProcess[str]:
    if shutil.which("openssl") is None:
        raise RuntimeError("openssl is not installed")
    command = ["openssl", "s_client", "-connect", f"{host}:{port}", "-showcerts"]
    if servername:
        command.extend(["-servername", servername])
    try:
        return subprocess.run(
            command, input="", check=False, capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"openssl s_client failed: {exc}") from exc


def render_human(host: str, port: int, certs: list[CertificateInfo], verify: tuple[int | None, str | None]) -> str:
    lines = [f"TLS certificate chain: {host}:{port}", ""]
    for cert in certs:
        marker = "leaf" if cert.order == 0 else f"chain[{cert.order}]"
        lines.append(f"[{marker}] {cert.subject}")
        lines.append(f"  issuer: {cert.issuer}")
        lines.append(f"  expires: {cert.not_after} ({cert.expires_in_days} day(s))")
        lines.append(f"  key: {cert.key_algorithm or '?'} {cert.key_bits or '?'}-bit; signature: {cert.signature_algorithm or '?'}")
        lines.append("  SANs: " + (", ".join(cert.dns_names) or "(none)"))
        lines.append(f"  SHA256: {cert.fingerprint}")
    code, message = verify
    lines.extend(["", f"OpenSSL verify: {code} ({message})" if code is not None else "OpenSSL verify: not reported"])
    if certs:
        covered = domain_matches(host, certs[0].dns_names)
        lines.append(f"Hostname covered by leaf SAN: {'yes' if covered else 'NO'}")
    lines.extend(["", "Read-only inspection; no certificate or trust setting was changed."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain the TLS certificate chain served by a host. Read-only; "
            "requires openssl."
        ),
        epilog="Exit codes: 0 = check completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("host", help="hostname or IP to connect to")
    parser.add_argument("--port", type=int, default=443)
    parser.add_argument("--servername", help="SNI server name (default: host for DNS names)")
    parser.add_argument("--cert", type=Path, help="local PEM certificate to compare with the served leaf")
    parser.add_argument("--key", type=Path, help="local PEM key to check against --cert; never printed")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.port <= 65535:
        print("cert_chain_explainer: invalid port", file=sys.stderr)
        return 2
    if args.key and not args.cert:
        print("cert_chain_explainer: --key requires --cert", file=sys.stderr)
        return 2
    if args.servername:
        servername = args.servername
    else:
        try:
            ipaddress.ip_address(args.host)
            servername = None
        except ValueError:
            servername = args.host
    try:
        result = _s_client(args.host, args.port, servername)
        certs = parse_served_certificates(result.stdout, args.host)
        if not certs:
            raise RuntimeError(result.stderr.strip() or "no certificate chain was returned")
        verify = parse_verify_result(result.stdout + result.stderr)
        local = check_local_match(args.cert, args.key, certs[0]) if args.cert else None
    except (RuntimeError, ValueError, OSError, ssl.SSLError) as exc:
        print(f"cert_chain_explainer: {exc}", file=sys.stderr)
        return 1
    if args.json:
        payload = {
            "host": args.host,
            "port": args.port,
            "certificates": [asdict(item) for item in certs],
            "verify": {"code": verify[0], "message": verify[1]},
            "hostname_covered": domain_matches(args.host, certs[0].dns_names),
            "local_match": asdict(local) if local else None,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(render_human(args.host, args.port, certs, verify))
        if local:
            print(f"Local certificate matches served leaf: {local.certificate_matches_leaf}")
            print(f"Local key matches certificate: {local.key_matches_certificate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
