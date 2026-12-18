#!/usr/bin/env python3
"""Compare a service's declared config contract with one rendered environment.

The contract is JSON, for example:
  {
    "required": ["DATABASE_URL", "PORT"],
    "optional": ["LOG_LEVEL"],
    "types": {"PORT": "integer", "LOG_LEVEL": "enum:DEBUG,INFO,WARN,ERROR"},
    "secret": ["DATABASE_URL"]
  }

Input is a dotenv-style env file or a JSON object. The output reports only key
names and error classes, never values. Read-only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

__version__ = "1.0.0"
_ENAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TYPE_NAMES = {"string", "integer", "number", "boolean", "url"}


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    key: str
    detail: str


def parse_env(text: str) -> dict[str, str]:
    """Parse a simple dotenv file without executing shell syntax."""
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def load_contract(path: Path) -> dict[str, object]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("contract JSON must be an object")
    for list_name in ("required", "optional", "secret"):
        value = data.get(list_name, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ValueError(f"{list_name} must be a list of strings")
    types = data.get("types", {})
    if not isinstance(types, dict):
        raise ValueError("types must be an object")
    overlap = set(data.get("required", [])) & set(data.get("optional", []))
    if overlap:
        raise ValueError("keys cannot be both required and optional: " + ", ".join(sorted(overlap)))
    for key, spec in types.items():
        if isinstance(spec, str):
            if spec.startswith("enum:"):
                if not spec[5:]:
                    raise ValueError(f"empty enum for {key}")
            elif spec not in _TYPE_NAMES:
                raise ValueError(f"unknown type {spec!r} for {key}")
        elif isinstance(spec, dict) and spec.get("type") == "enum":
            if not isinstance(spec.get("values"), list):
                raise ValueError(f"enum values missing for {key}")
        else:
            raise ValueError(f"invalid type spec for {key}")
    return data


def _type_spec(spec: object) -> tuple[str, list[str]]:
    if isinstance(spec, str):
        if spec.startswith("enum:"):
            return "enum", spec[5:].split(",")
        return spec, []
    if isinstance(spec, dict):
        return "enum", [str(item) for item in spec.get("values", [])]
    return "string", []


def _is_valid(value: str, spec: object) -> tuple[bool, str]:
    kind, allowed = _type_spec(spec)
    if kind == "string":
        return True, ""
    if kind == "integer":
        return bool(re.fullmatch(r"[+-]?\d+", value)), "expected an integer"
    if kind == "number":
        try:
            float(value)
            return True, ""
        except ValueError:
            return False, "expected a number"
    if kind == "boolean":
        return value.lower() in {"true", "false", "yes", "no", "1", "0"}, "expected a boolean"
    if kind == "url":
        parts = urlsplit(value)
        return bool(parts.scheme and parts.netloc), "expected an absolute URL"
    if kind == "enum":
        return value in allowed, "expected one of: " + ", ".join(allowed)
    return True, ""


def validate(contract: dict[str, object], values: dict[str, str]) -> list[Finding]:
    findings: list[Finding] = []
    required = set(contract.get("required", []))
    optional = set(contract.get("optional", []))
    declared = required | optional | set(contract.get("types", {}))
    types = contract.get("types", {})
    for key in sorted(required):
        if key not in values or values[key] == "":
            findings.append(Finding("error", "missing-required", key, "required key is not set"))
    for key in sorted(set(values) - declared):
        findings.append(Finding("warning", "unknown-key", key, "key is not declared by the contract"))
    for key in sorted(declared & set(values)):
        if key not in types:
            continue
        valid, detail = _is_valid(values[key], types[key])
        if not valid:
            findings.append(Finding("error", "invalid-type", key, detail))
    return findings


def render_human(findings: list[Finding], key_count: int) -> str:
    lines = [f"Config contract check: {key_count} value(s), {len(findings)} finding(s)"]
    for item in findings:
        lines.append(f"  [{item.severity}] {item.key} ({item.code}): {item.detail}")
    if not findings:
        lines.append("All required keys are present and typed as declared.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate an env file or JSON object against a service config contract. "
            "Reports key names and error classes only; never prints values."
        ),
        epilog="Exit codes: 0 = clean, 1 = findings or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--contract", type=Path, required=True, help="contract JSON file")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--env-file", type=Path, help="dotenv-style rendered configuration")
    source.add_argument("--json-file", type=Path, help="JSON object of rendered configuration")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        contract = load_contract(args.contract)
        if args.env_file:
            values = parse_env(args.env_file.read_text(encoding="utf-8"))
        else:
            raw = json.loads(args.json_file.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("JSON values file must be an object")
            values = {
                str(key): ("true" if value is True else "false" if value is False else str(value))
                for key, value in raw.items()
            }
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"config_contract_check: {exc}", file=sys.stderr)
        return 1
    findings = validate(contract, values)
    if args.json:
        print(json.dumps({"key_count": len(values), "findings": [asdict(item) for item in findings]}, indent=2, sort_keys=True))
    else:
        print(render_human(findings, len(values)))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
