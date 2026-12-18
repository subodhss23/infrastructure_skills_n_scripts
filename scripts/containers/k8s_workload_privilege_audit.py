#!/usr/bin/env python3
"""Audit Kubernetes pod specs for privilege and host-access risks.

Read-only. Looks for privileged containers, host namespaces, hostPath mounts,
added capabilities, root users, privilege escalation, missing seccomp, and
writable root filesystems. It does not change a workload or admission policy.

Examples:
    python3 scripts/k8s_workload_privilege_audit.py
    python3 scripts/k8s_workload_privilege_audit.py -n payments --json
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass

__version__ = "1.0.0"
_DANGEROUS_CAPABILITIES = {
    "ALL",
    "SYS_ADMIN",
    "NET_ADMIN",
    "SYS_PTRACE",
    "SYS_MODULE",
    "DAC_READ_SEARCH",
    "DAC_OVERRIDE",
    "SYS_CHROOT",
    "SYS_BOOT",
    "MKNOD",
}


@dataclass(frozen=True)
class Finding:
    namespace: str
    pod: str
    severity: str
    code: str
    detail: str


def _effective(container_sc: dict, pod_sc: dict, key: str) -> object:
    if key in container_sc:
        return container_sc[key]
    return pod_sc.get(key)


def audit_pod(pod: dict) -> list[Finding]:
    """Return findings for one Pod object from kubectl -o json."""
    namespace = str((pod.get("metadata") or {}).get("namespace") or "default")
    name = str((pod.get("metadata") or {}).get("name") or "<unknown>")
    spec = pod.get("spec") or {}
    pod_sc = spec.get("securityContext") or {}
    findings: list[Finding] = []

    def add(severity: str, code: str, detail: str) -> None:
        findings.append(Finding(namespace, name, severity, code, detail))

    for key, label in (
        ("hostNetwork", "host network"),
        ("hostPID", "host PID namespace"),
        ("hostIPC", "host IPC namespace"),
    ):
        if spec.get(key):
            add("critical", "host-namespace", f"{label} is enabled")

    for volume in spec.get("volumes") or []:
        host_path = volume.get("hostPath")
        if host_path:
            add(
                "critical",
                "host-path",
                f"volume {volume.get('name', '?')} mounts hostPath {host_path.get('path', '?')}",
            )

    containers = (
        list(spec.get("initContainers") or [])
        + list(spec.get("containers") or [])
        + list(spec.get("ephemeralContainers") or [])
    )
    for container in containers:
        cname = str(container.get("name") or "?")
        sc = container.get("securityContext") or {}
        if sc.get("privileged"):
            add("critical", "privileged-container", f"{cname} runs privileged")
        capabilities = sc.get("capabilities") or {}
        added = {str(cap).upper() for cap in (capabilities.get("add") or [])}
        unsafe = sorted(added & _DANGEROUS_CAPABILITIES)
        if unsafe:
            add("critical", "dangerous-capability", f"{cname} adds {', '.join(unsafe)}")
        if sc.get("allowPrivilegeEscalation") is not False:
            add("high", "privilege-escalation", f"{cname} does not set allowPrivilegeEscalation=false")
        run_as_user = _effective(sc, pod_sc, "runAsUser")
        if run_as_user == 0:
            add("high", "root-user", f"{cname} explicitly runs as UID 0")
        if _effective(sc, pod_sc, "runAsNonRoot") is not True:
            add("medium", "run-as-nonroot-unset", f"{cname} does not require runAsNonRoot=true")
        seccomp = _effective(sc, pod_sc, "seccompProfile") or {}
        if seccomp.get("type") not in {"RuntimeDefault", "Localhost"}:
            add("medium", "seccomp-unset", f"{cname} does not use a RuntimeDefault or Localhost seccomp profile")
        if sc.get("readOnlyRootFilesystem") is not True:
            add("medium", "writable-rootfs", f"{cname} does not set readOnlyRootFilesystem=true")
        for port in container.get("ports") or []:
            if port.get("hostPort"):
                add("high", "host-port", f"{cname} binds hostPort {port.get('hostPort')}")

    return findings


def _kubectl_pods(args: argparse.Namespace) -> list[dict]:
    if shutil.which("kubectl") is None:
        raise RuntimeError("kubectl is not installed or not on PATH")
    command = ["kubectl"]
    if args.context:
        command.extend(["--context", args.context])
    command.extend(["get", "pods", "-o", "json"])
    if args.namespace:
        command.extend(["-n", args.namespace])
    else:
        command.append("--all-namespaces")
    result = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "kubectl get pods failed")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"kubectl returned invalid JSON: {exc}") from exc
    return list(payload.get("items") or [])


def render_human(findings: list[Finding]) -> str:
    if not findings:
        return "No workload privilege findings in the selected pods."
    lines = [f"{len(findings)} workload privilege finding(s):", ""]
    for item in findings:
        lines.append(
            f"[{item.severity}] {item.namespace}/{item.pod} "
            f"[{item.code}] {item.detail}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Audit Kubernetes pod security contexts for privilege and host-access "
            "risks. Read-only."
        ),
        epilog="Exit codes: 0 = audit completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("-n", "--namespace", help="namespace to audit (default: all namespaces)")
    parser.add_argument("--context", help="kubectl context")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        pods = _kubectl_pods(args)
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"k8s_workload_privilege_audit: {exc}", file=sys.stderr)
        return 1
    findings = [finding for pod in pods for finding in audit_pod(pod)]
    if args.json:
        print(
            json.dumps(
                {
                    "scope": args.namespace or "all namespaces",
                    "pods_scanned": len(pods),
                    "findings": [asdict(item) for item in findings],
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        print(render_human(findings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
