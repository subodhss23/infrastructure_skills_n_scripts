#!/usr/bin/env python3
"""Collect evidence that should be reviewed before rebooting a Linux host.

Read-only. Reports sessions, systemd failed units/jobs, package-manager
activity, reboot hints, and optional Kubernetes node drain state. It never
reboots the host and does not call a system runnable proof of safety.

Examples:
    sudo python3 scripts/reboot_preflight.py
    sudo python3 scripts/reboot_preflight.py --kube-node gpu-worker-17
    python3 scripts/reboot_preflight.py --json
"""

from __future__ import annotations

import argparse
import json
import shutil
import socket
import subprocess
import sys
from dataclasses import asdict, dataclass
from typing import Iterable

__version__ = "1.0.0"
_PACKAGE_PROCESSES = {"dnf", "dnf5", "yum", "rpm", "packagekitd"}


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


def _run(command: list[str], *, timeout: int = 20) -> subprocess.CompletedProcess[str] | None:
    if shutil.which(command[0]) is None:
        return None
    try:
        return subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.SubprocessError):
        return None


def systemd_checks() -> list[Check]:
    if shutil.which("systemctl") is None:
        return [Check("systemd", "unknown", "systemctl is not installed")]
    checks: list[Check] = []
    state = _run(["systemctl", "is-system-running"])
    value = ((state.stdout or state.stderr) if state else "").strip().splitlines()
    state_value = value[-1] if value else "unknown"
    if state_value == "running":
        checks.append(Check("systemd-state", "pass", "running"))
    else:
        checks.append(Check("systemd-state", "block", state_value or "state unavailable"))

    failed = _run(["systemctl", "list-units", "--failed", "--no-legend", "--plain"])
    failed_lines = [line for line in (failed.stdout.splitlines() if failed else []) if line.strip()]
    if failed is None:
        checks.append(Check("failed-units", "unknown", "systemctl failed unit list unavailable"))
    elif failed_lines:
        checks.append(Check("failed-units", "block", f"{len(failed_lines)} failed unit(s): " + failed_lines[0].strip()))
    else:
        checks.append(Check("failed-units", "pass", "none"))

    jobs = _run(["systemctl", "list-jobs", "--no-legend"])
    job_lines = [
        line for line in (jobs.stdout.splitlines() if jobs else [])
        if line.strip() and "No jobs" not in line
    ]
    if jobs is None:
        checks.append(Check("systemd-jobs", "unknown", "systemctl list-jobs unavailable"))
    elif job_lines:
        checks.append(Check("systemd-jobs", "block", f"{len(job_lines)} job(s) in progress"))
    else:
        checks.append(Check("systemd-jobs", "pass", "none"))
    return checks


def session_check() -> Check:
    loginctl = _run(["loginctl", "list-sessions", "--no-legend"])
    if loginctl is not None:
        lines = [line for line in loginctl.stdout.splitlines() if line.strip()]
        return Check("interactive-sessions", "warn" if lines else "pass", f"{len(lines)} session(s) reported")
    who = _run(["who"])
    if who is None:
        return Check("interactive-sessions", "unknown", "loginctl and who are unavailable")
    lines = [line for line in who.stdout.splitlines() if line.strip()]
    return Check("interactive-sessions", "warn" if lines else "pass", f"{len(lines)} login(s) reported")


def package_activity_check() -> Check:
    processes = _run(["ps", "-eo", "pid=,comm="])
    if processes is None:
        return Check("package-activity", "unknown", "process list is unavailable")
    active: list[str] = []
    for line in processes.stdout.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1].strip().lower() in _PACKAGE_PROCESSES:
            active.append(line.strip())
    if active:
        return Check("package-activity", "block", "package transaction process(es): " + "; ".join(active[:5]))
    return Check("package-activity", "pass", "no dnf/rpm/packagekit process found")


def reboot_hint_check() -> Check:
    path = shutil.which("needs-restarting")
    if path is None:
        return Check("pending-restart", "unknown", "needs-restarting is not installed")
    result = _run([path, "-r"])
    if result is None:
        return Check("pending-restart", "unknown", "needs-restarting could not run")
    if result.returncode == 0:
        return Check("pending-restart", "pass", "needs-restarting reports no reboot requirement")
    if result.returncode == 1:
        return Check("pending-restart", "warn", "needs-restarting reports a reboot requirement")
    return Check("pending-restart", "unknown", "needs-restarting returned an unexpected status")


def kube_node_check(node: str, context: str | None) -> list[Check]:
    if shutil.which("kubectl") is None:
        return [Check("cluster-drain", "unknown", "kubectl is not installed")]
    prefix = ["kubectl"]
    if context:
        prefix.extend(["--context", context])
    node_result = _run([*prefix, "get", "node", node, "-o", "json"])
    if node_result is None or node_result.returncode != 0:
        return [Check("cluster-drain", "unknown", f"cannot read Kubernetes node {node}")]
    try:
        node_data = json.loads(node_result.stdout)
        cordoned = bool((node_data.get("spec") or {}).get("unschedulable"))
    except (ValueError, AttributeError):
        return [Check("cluster-drain", "unknown", "node JSON could not be parsed")]
    pods_result = _run(
        [
            *prefix,
            "get", "pods", "--all-namespaces",
            "--field-selector", f"spec.nodeName={node}",
            "-o", "json",
        ]
    )
    if pods_result is None or pods_result.returncode != 0:
        return [Check("cluster-drain", "unknown", "cannot list pods assigned to the node")]
    try:
        pods = json.loads(pods_result.stdout).get("items", [])
    except (ValueError, AttributeError):
        return [Check("cluster-drain", "unknown", "pod JSON could not be parsed")]
    active = [
        pod for pod in pods
        if (pod.get("status") or {}).get("phase") not in {"Succeeded", "Failed"}
    ]
    if not cordoned:
        return [Check("cluster-drain", "block", f"node {node} is not cordoned")]
    if active:
        return [Check("cluster-drain", "block", f"node {node} is cordoned but {len(active)} pod(s) remain assigned")]
    return [Check("cluster-drain", "pass", f"node {node} is cordoned with no active assigned pods")]


def build_checks(*, kube_node: str | None = None, context: str | None = None) -> list[Check]:
    checks = systemd_checks()
    checks.append(session_check())
    checks.append(package_activity_check())
    checks.append(reboot_hint_check())
    if kube_node:
        checks.extend(kube_node_check(kube_node, context))
    return checks


def verdict(checks: Iterable[Check]) -> str:
    statuses = {item.status for item in checks}
    if "block" in statuses or "unknown" in statuses:
        return "BLOCKED"
    if "warn" in statuses:
        return "REVIEW"
    return "READY"


def render_human(host: str, checks: list[Check]) -> str:
    lines = [f"Reboot preflight: {host}", f"Verdict: {verdict(checks)}", ""]
    for item in checks:
        lines.append(f"[{item.status.upper()}] {item.name}: {item.detail}")
    lines.extend(
        [
            "",
            "This is evidence, not proof of safety. Confirm the boot path, console access,",
            "maintenance window, dependencies, and rollback before rebooting.",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Collect pre-reboot evidence and blockers. Read-only; never reboots. "
            "Any block or unknown check makes the verdict BLOCKED."
        ),
        epilog="Exit codes: 0 = READY or REVIEW, 1 = BLOCKED, 2 = bad usage.",
    )
    parser.add_argument("--kube-node", help="Kubernetes node name to check for cordon/drain state")
    parser.add_argument("--context", help="kubectl context for --kube-node")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    checks = build_checks(kube_node=args.kube_node, context=args.context)
    status = verdict(checks)
    if args.json:
        print(
            json.dumps(
                {"host": socket.gethostname(), "verdict": status, "checks": [asdict(item) for item in checks]},
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(socket.gethostname(), checks))
    return 1 if status == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
