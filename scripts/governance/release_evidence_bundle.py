#!/usr/bin/env python3
"""Validate release evidence and produce a deterministic, optionally signed bundle.

Reads a JSON evidence manifest, rejects missing fields or failed post-deploy
checks, and writes a canonical bundle plus its SHA-256 digest. It never deploys.

Example:
    python3 scripts/release_evidence_bundle.py --evidence release.json
    python3 scripts/release_evidence_bundle.py --evidence release.json --output bundle.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_FIELDS = (
    "release",
    "service",
    "commit",
    "pull_request",
    "ci_run",
    "artifact_digest",
    "sbom",
    "signature",
    "plan",
    "checks",
    "approval",
    "deploy",
    "post_deploy",
)
_NESTED = {
    "approval": ("approver", "ticket", "approved_at"),
    "deploy": ("event", "at"),
    "post_deploy": ("result", "evidence"),
}


@dataclass(frozen=True)
class EvidenceError:
    field: str
    detail: str


def validate_evidence(evidence: dict) -> list[EvidenceError]:
    errors: list[EvidenceError] = []
    if not isinstance(evidence, dict):
        return [EvidenceError("$", "evidence must be a JSON object")]
    for field in _FIELDS:
        value = evidence.get(field)
        if value in (None, "", [], {}):
            errors.append(EvidenceError(field, "required evidence is missing"))
    digest = evidence.get("artifact_digest")
    if isinstance(digest, str) and digest and not _DIGEST.fullmatch(digest):
        errors.append(EvidenceError("artifact_digest", "must look like sha256:<64 lowercase hex>"))
    for field, required in _NESTED.items():
        value = evidence.get(field)
        if value in (None, "", [], {}):
            continue
        if not isinstance(value, dict):
            errors.append(EvidenceError(field, "must be an object"))
            continue
        for child in required:
            if not str(value.get(child) or "").strip():
                errors.append(EvidenceError(f"{field}.{child}", "required evidence is missing"))
    post = evidence.get("post_deploy")
    if isinstance(post, dict) and post.get("result") and str(post["result"]).lower() != "pass":
        errors.append(EvidenceError("post_deploy.result", "must be pass before this bundle is accepted"))
    return errors


def make_bundle(evidence: dict) -> dict:
    """Return canonical evidence with its digest; caller must validate first."""
    payload = {"schema": 1, "evidence": evidence}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {"bundle": payload, "bundle_digest": "sha256:" + hashlib.sha256(canonical).hexdigest()}


def render_human(errors: list[EvidenceError], bundle: dict | None) -> str:
    if errors:
        lines = [f"Release evidence: INCOMPLETE ({len(errors)} error(s))"]
        lines.extend(f"  {item.field}: {item.detail}" for item in errors)
        lines.append("Missing evidence is a block; no bundle was produced.")
        return "\n".join(lines)
    if bundle is None:
        return "Release evidence: no bundle available"
    lines = ["Release evidence: COMPLETE", f"Bundle digest: {bundle['bundle_digest']}"]
    return "\n".join(lines)


def sign_file(path: Path, key: Path, signature: Path) -> None:
    if shutil.which("openssl") is None:
        raise RuntimeError("openssl is required for --sign-key")
    result = subprocess.run(
        ["openssl", "dgst", "-sha256", "-sign", str(key), "-out", str(signature), str(path)],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "openssl signing failed")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate release evidence from commit to post-deploy result and build "
            "a deterministic bundle. Read-only except for --output and an optional signature."
        ),
        epilog="Exit codes: 0 = complete, 1 = missing evidence or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--evidence", type=Path, required=True, help="release evidence JSON")
    parser.add_argument("--output", type=Path, help="write canonical bundle JSON here")
    parser.add_argument("--sign-key", type=Path, help="PEM private key for an openssl detached signature (needs --output)")
    parser.add_argument("--signature-out", type=Path, help="where to write the detached signature (default: <output>.sig)")
    parser.add_argument("--json", action="store_true", help="emit machine-readable result")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.sign_key and not args.output:
        print("release_evidence_bundle: --sign-key requires --output", file=sys.stderr)
        return 2
    if args.signature_out and not args.sign_key:
        print("release_evidence_bundle: --signature-out requires --sign-key", file=sys.stderr)
        return 2
    try:
        raw = json.loads(args.evidence.read_text(encoding="utf-8"))
        errors = validate_evidence(raw)
        bundle = None if errors else make_bundle(raw)
        signature_file: Path | None = None
        if bundle and args.output:
            args.output.write_text(json.dumps(bundle, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            if args.sign_key:
                signature_file = args.signature_out or args.output.with_suffix(args.output.suffix + ".sig")
                sign_file(args.output, args.sign_key, signature_file)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"release_evidence_bundle: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(
            json.dumps(
                {
                    "errors": [asdict(item) for item in errors],
                    "bundle": bundle,
                    "signature_file": str(signature_file) if bundle and args.sign_key and signature_file else None,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(errors, bundle))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
