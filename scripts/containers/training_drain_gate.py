#!/usr/bin/env python3
"""Decide which training jobs are safe to drain from a node.

Reads a JSON job snapshot and checks owner, checkpoint completeness and age,
replica redundancy, disruption budget, and a protected flag. Read-only; never
evicts workloads or changes a node.

Example:
    python3 scripts/training_drain_gate.py --input node-jobs.json --max-checkpoint-age-minutes 30
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

__version__ = "1.0.0"


@dataclass(frozen=True)
class JobAssessment:
    id: str
    safe_to_drain: bool
    blockers: tuple[str, ...]
    detail: str


def assess(jobs: list[dict], *, max_checkpoint_age_minutes: int = 30) -> list[JobAssessment]:
    assessments: list[JobAssessment] = []
    for index, job in enumerate(jobs):
        if not isinstance(job, dict):
            continue
        job_id = str(job.get("id") or f"job-{index + 1}")
        if str(job.get("status") or "running").lower() not in {"running", "active", "training"}:
            continue
        blockers: list[str] = []
        if not str(job.get("owner") or "").strip():
            blockers.append("owner-missing")
        if job.get("checkpoint_complete") is not True:
            blockers.append("checkpoint-incomplete")
        try:
            age = float(job.get("checkpoint_age_minutes"))
            if age < 0:
                raise ValueError
            if age > max_checkpoint_age_minutes:
                blockers.append("checkpoint-stale")
        except (TypeError, ValueError):
            blockers.append("checkpoint-age-invalid")
        try:
            replicas = int(job.get("replicas"))
            ready = int(job.get("ready_replicas"))
            if replicas < 2 or ready < 2:
                blockers.append("no-replica-redundancy")
        except (TypeError, ValueError):
            blockers.append("replica-count-invalid")
        try:
            budget = int(job.get("disruption_budget"))
            if budget < 1:
                blockers.append("disruption-budget-zero")
        except (TypeError, ValueError):
            blockers.append("disruption-budget-missing")
        if job.get("protected") is True:
            blockers.append("protected-job")
        detail = "eligible for drain" if not blockers else "blocked: " + ", ".join(blockers)
        assessments.append(JobAssessment(job_id, not blockers, tuple(blockers), detail))
    return assessments


def summarize(assessments: list[JobAssessment]) -> dict:
    return {
        "job_count": len(assessments),
        "safe_drain_set": [item.id for item in assessments if item.safe_to_drain],
        "blocked_jobs": [item.id for item in assessments if not item.safe_to_drain],
    }


def render_human(assessments: list[JobAssessment]) -> str:
    summary = summarize(assessments)
    lines = ["Training drain gate: " + ("BLOCKED" if summary["blocked_jobs"] else "ELIGIBLE")]
    lines.append("Safe drain set: " + (", ".join(summary["safe_drain_set"]) or "none"))
    for item in assessments:
        lines.append(f"  [{ 'safe' if item.safe_to_drain else 'blocked' }] {item.id}: {item.detail}")
    lines.extend(["", "Read-only decision. No training job was evicted and no node was changed."])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check training-job ownership, checkpoints, redundancy, and disruption "
            "budget before draining a node. Read-only; never evicts."
        ),
        epilog="Exit codes: 0 = every running job is eligible, 1 = blocked/error, 2 = bad usage.",
    )
    parser.add_argument("--input", type=Path, required=True, help="node job snapshot JSON")
    parser.add_argument("--max-checkpoint-age-minutes", type=int, default=30)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        jobs = payload.get("jobs") if isinstance(payload, dict) else None
        if not isinstance(jobs, list):
            raise ValueError("snapshot must be an object with a jobs list")
        assessments = assess(jobs, max_checkpoint_age_minutes=args.max_checkpoint_age_minutes)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"training_drain_gate: {exc}", file=sys.stderr)
        return 1
    summary = summarize(assessments)
    if args.json:
        print(
            json.dumps(
                {"summary": summary, "jobs": [asdict(item) for item in assessments]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(assessments))
    return 1 if summary["blocked_jobs"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
