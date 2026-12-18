#!/usr/bin/env python3
"""Go/no-go gate comparing canary and baseline error and latency summaries.

Uses predeclared thresholds and minimum sample sizes. Reports an approximate
confidence interval for the error-rate difference and the p95 latency ratio.
Read-only; it never shifts traffic or rolls back.

Example:
    python3 scripts/canary_health_gate.py --input canary.json --json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import NormalDist

__version__ = "1.0.0"


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


@dataclass(frozen=True)
class Verdict:
    decision: str
    checks: tuple[Check, ...]


def _count(block: dict, key: str) -> int:
    value = block.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{key} must be a non-negative integer")
    return value


def _number(block: dict, key: str) -> float:
    value = block.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise ValueError(f"{key} must be a positive number")
    return float(value)


def assess(payload: dict) -> Verdict:
    thresholds = payload.get("thresholds")
    if not isinstance(thresholds, dict):
        raise ValueError("thresholds must be an object")
    for key in ("max_error_rate_delta", "max_p95_latency_ratio"):
        if key not in thresholds:
            raise ValueError(f"thresholds.{key} is required")
    baseline = payload.get("baseline")
    canary = payload.get("canary")
    if not isinstance(baseline, dict) or not isinstance(canary, dict):
        raise ValueError("baseline and canary must be objects")
    base_requests, canary_requests = _count(baseline, "requests"), _count(canary, "requests")
    if base_requests == 0 or canary_requests == 0:
        raise ValueError("requests must be greater than zero")
    base_errors, canary_errors = _count(baseline, "errors"), _count(canary, "errors")
    if base_errors > base_requests or canary_errors > canary_requests:
        raise ValueError("errors cannot exceed requests")
    if base_requests < int(thresholds.get("min_baseline_requests", 0)) or canary_requests < int(thresholds.get("min_canary_requests", 0)):
        return Verdict(
            "hold",
            (Check("sample-size", "hold", f"baseline={base_requests}, canary={canary_requests}; minimum not met"),),
        )
    base_rate = base_errors / base_requests
    canary_rate = canary_errors / canary_requests
    delta = canary_rate - base_rate
    se = math.sqrt(base_rate * (1 - base_rate) / base_requests + canary_rate * (1 - canary_rate) / canary_requests)
    confidence = float(thresholds.get("confidence", 0.95))
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    z = NormalDist().inv_cdf((1 + confidence) / 2)
    low, high = delta - z * se, delta + z * se
    threshold = float(thresholds["max_error_rate_delta"])
    if low > threshold:
        error_status = "fail"
    elif high <= threshold:
        error_status = "pass"
    else:
        error_status = "hold"
    error_check = Check(
        "error-rate",
        error_status,
        f"delta={delta:.6g}; approx {confidence:.0%} CI=[{low:.6g}, {high:.6g}]; threshold={threshold}",
    )
    base_p95, canary_p95 = _number(baseline, "p95_ms"), _number(canary, "p95_ms")
    ratio = canary_p95 / base_p95
    max_ratio = float(thresholds["max_p95_latency_ratio"])
    latency_check = Check(
        "p95-latency",
        "pass" if ratio <= max_ratio else "fail",
        f"canary/baseline ratio={ratio:.4g}; threshold={max_ratio}",
    )
    checks = (error_check, latency_check)
    if any(item.status == "fail" for item in checks):
        decision = "no-go"
    elif any(item.status == "hold" for item in checks):
        decision = "hold"
    else:
        decision = "go"
    return Verdict(decision, checks)


def render_human(verdict: Verdict) -> str:
    lines = [f"Canary health gate: {verdict.decision.upper()}", ""]
    for check in verdict.checks:
        lines.append(f"  [{check.status}] {check.name}: {check.detail}")
    lines.extend(["", "Read-only comparison. No traffic was shifted and no rollback was performed."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Compare canary versus baseline error rate and p95 latency against "
            "predeclared thresholds. Read-only."
        ),
        epilog="Exit codes: 0 = go, 1 = no-go/hold or runtime error, 2 = bad usage.",
    )
    parser.add_argument("--input", type=Path, required=True, help="canary and baseline summary JSON")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        verdict = assess(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"canary_health_gate: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(asdict(verdict), indent=2, sort_keys=True))
    else:
        print(render_human(verdict))
    return 0 if verdict.decision == "go" else 1


if __name__ == "__main__":
    raise SystemExit(main())
