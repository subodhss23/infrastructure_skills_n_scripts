#!/usr/bin/env python3
"""Explain why Kubernetes pods are stuck in Pending.

Read-only. Uses kubectl JSON output, reads PodScheduled conditions, container
waiting reasons, and recent events, then returns ranked categories and next
checks rather than guessing from a single status line.

Examples:
    python3 scripts/kubectl_pending_why.py my-pod -n default
    python3 scripts/kubectl_pending_why.py --all
    python3 scripts/kubectl_pending_why.py --all --json
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Iterable

__version__ = "1.0.0"

_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "Insufficient resources",
        re.compile(r"insufficient\s+(cpu|memory|ephemeral-storage|pods|nvidia\.com/gpu|[\w./-]+)", re.I),
    ),
    ("Taints and tolerations", re.compile(r"untolerated taint|taint", re.I)),
    ("Node affinity or selector", re.compile(r"node affinity|node selector|didn't match", re.I)),
    (
        "Unbound PersistentVolumeClaim",
        re.compile(r"persistentvolumeclaim|unbound immediate|volume binding", re.I),
    ),
    ("ResourceQuota", re.compile(r"exceeded quota|resource quota|quota exceeded", re.I)),
    ("Topology constraints", re.compile(r"topology spread|topology constraint", re.I)),
    ("Unschedulable nodes", re.compile(r"nodes? (are|were) unschedulable|cordon", re.I)),
    ("Image pull", re.compile(r"image pull|errimagepull|imagepullbackoff|failed to pull image", re.I)),
    (
        "Missing or invalid ConfigMap/Secret",
        re.compile(r"configmap|createcontainerconfigerror|secret.*not found", re.I),
    ),
    ("Volume attach or mount", re.compile(r"failedmount|failedattachvolume|attachdetach", re.I)),
    ("Permission or security policy", re.compile(r"forbidden|security context|pod security", re.I)),
)

_WAITING_REASONS: dict[str, str] = {
    "ImagePullBackOff": "Image pull",
    "ErrImagePull": "Image pull",
    "ErrImageNeverPull": "Image pull",
    "InvalidImageName": "Image pull",
    "CreateContainerConfigError": "Missing or invalid ConfigMap/Secret",
    "CreateContainerError": "Container creation failed",
    "ContainerCreating": "Container still creating",
    "PodInitializing": "Init containers still running",
    "RunContainerError": "Container runtime error",
}

_NEXT_CHECKS: dict[str, tuple[str, ...]] = {
    "Insufficient resources": (
        "Run `kubectl describe nodes` and compare allocatable CPU, memory, and GPU with the pod requests.",
        "Check for other workloads holding capacity before asking to evict anything.",
    ),
    "Taints and tolerations": (
        "Inspect node taints and compare them with the pod's tolerations.",
    ),
    "Node affinity or selector": (
        "Compare spec.nodeSelector and affinity with the node labels.",
    ),
    "Unbound PersistentVolumeClaim": (
        "Check `kubectl get pvc -n <namespace>` and the PVC events for provisioning or binding errors.",
        "Confirm the StorageClass exists and can provision in this zone or topology.",
    ),
    "ResourceQuota": (
        "Check `kubectl describe resourcequota -n <namespace>` for the exceeded quota and its scope.",
    ),
    "Topology constraints": (
        "Review topologySpreadConstraints, node labels, and available failure domains.",
    ),
    "Unschedulable nodes": (
        "Check `kubectl get nodes` for cordoned nodes and confirm capacity on schedulable nodes.",
    ),
    "Image pull": (
        "Check image name, tag or digest, registry reachability, and imagePullSecrets.",
        "Read the warning event's exact authentication or manifest error.",
    ),
    "Missing or invalid ConfigMap/Secret": (
        "Check that referenced ConfigMap and Secret keys exist in the pod namespace.",
    ),
    "Volume attach or mount": (
        "Check the volume attachment and mount events for zone, attachment, or filesystem errors.",
    ),
    "Permission or security policy": (
        "Check admission or Pod Security messages and the pod securityContext.",
    ),
    "Container still creating": (
        "Wait briefly; if the pod remains Pending, inspect pull size and descriptor events.",
    ),
    "Init containers still running": (
        "Check init container status and logs; Pending during init can be expected.",
    ),
    "Container creation failed": (
        "Inspect the container waiting message and runtime events for the exact failure.",
    ),
    "Container runtime error": (
        "Inspect the waiting message and node runtime events for the exact failure.",
    ),
}


@dataclass(frozen=True)
class Diagnosis:
    namespace: str
    name: str
    phase: str
    age: str
    categories: tuple[str, ...]
    summary: str
    scheduler_message: str | None
    evidence: tuple[str, ...]
    next_checks: tuple[str, ...]


def classify_text(text: str) -> list[str]:
    """Return known cause categories mentioned by scheduler or event text."""
    categories: list[str] = []
    for category, pattern in _RULES:
        if pattern.search(text) and category not in categories:
            categories.append(category)
    return categories


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def format_age(seconds: int) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes, _ = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m"
    hours, minutes = divmod(minutes, 60)
    if hours < 24:
        return f"{hours}h{minutes:02d}m"
    days, hours = divmod(hours, 24)
    return f"{days}d{hours}h"


def _age(created: object, now: datetime | None) -> str:
    created_dt = _parse_time(created)
    if created_dt is None:
        return "unknown age"
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return format_age(int((current - created_dt).total_seconds()))


def _event_time(event: dict) -> object:
    for key in ("lastTimestamp", "eventTime", "firstTimestamp"):
        if event.get(key):
            return event[key]
    return (event.get("metadata") or {}).get("creationTimestamp")


def pod_events_for(pod_name: str, namespace: str, events: Iterable[dict]) -> list[dict]:
    """Select and sort events involving the named Pod."""
    matches: list[dict] = []
    for event in events:
        involved = event.get("involvedObject") or {}
        if involved.get("kind", "Pod") != "Pod":
            continue
        if involved.get("name") != pod_name:
            continue
        if involved.get("namespace") and involved.get("namespace") != namespace:
            continue
        matches.append(event)
    return sorted(matches, key=lambda event: str(_event_time(event) or ""))


def diagnose_pod(
    pod: dict,
    events: Iterable[dict],
    *,
    now: datetime | None = None,
) -> Diagnosis:
    """Build a diagnosis from a pod object and its events (no cluster access)."""
    metadata = pod.get("metadata") or {}
    status = pod.get("status") or {}
    namespace = str(metadata.get("namespace") or "default")
    name = str(metadata.get("name") or "<unknown>")
    phase = str(status.get("phase") or "Unknown")
    categories: list[str] = []
    evidence: list[str] = []
    scheduler_message: str | None = None

    def add_category(category: str) -> None:
        if category and category not in categories:
            categories.append(category)

    def add_evidence(item: str) -> None:
        if item and item not in evidence:
            evidence.append(item)

    for condition in status.get("conditions") or []:
        if condition.get("type") != "PodScheduled" or condition.get("status") != "False":
            continue
        message = str(condition.get("message") or "").strip()
        reason = str(condition.get("reason") or "Unschedulable")
        if message and scheduler_message is None:
            scheduler_message = message
        add_evidence(f"PodScheduled=False ({reason}): {message}".rstrip(": "))
        for category in classify_text(f"{reason} {message}"):
            add_category(category)

    wait_statuses = (status.get("initContainerStatuses") or []) + (
        status.get("containerStatuses") or []
    )
    for container in wait_statuses:
        waiting = (container.get("state") or {}).get("waiting") or {}
        reason = str(waiting.get("reason") or "")
        message = str(waiting.get("message") or "").strip()
        if not reason:
            continue
        add_evidence(
            f"{container.get('name', 'container')}: {reason}"
            + (f" - {message}" if message else "")
        )
        if reason in _WAITING_REASONS:
            add_category(_WAITING_REASONS[reason])
        for category in classify_text(f"{reason} {message}"):
            add_category(category)

    for event in pod_events_for(name, namespace, events):
        reason = str(event.get("reason") or "")
        message = str(event.get("message") or "").strip()
        event_type = str(event.get("type") or "")
        if event_type != "Warning" and reason not in {"FailedScheduling", "FailedMount"}:
            continue
        if reason == "FailedScheduling" and message and scheduler_message is None:
            scheduler_message = message
        add_evidence(f"{reason}: {message}".rstrip(": "))
        for category in classify_text(f"{reason} {message}"):
            add_category(category)
        if reason == "FailedMount":
            add_category("Volume attach or mount")
        if reason in {"FailedAttachVolume", "FailedCreatePodSandBox"}:
            add_category("Container runtime error" if reason == "FailedCreatePodSandBox" else "Volume attach or mount")

    if not categories:
        categories.append("Unknown cause - inspect events")
    checks: list[str] = []
    for category in categories:
        checks.extend(_NEXT_CHECKS.get(category, ()))
    if not checks:
        checks.append("Run `kubectl describe pod <pod> -n <namespace>` and inspect all warning events.")
    checks = list(dict.fromkeys(checks))[:5]
    return Diagnosis(
        namespace=namespace,
        name=name,
        phase=phase,
        age=_age(metadata.get("creationTimestamp"), now),
        categories=tuple(categories),
        summary=categories[0],
        scheduler_message=scheduler_message,
        evidence=tuple(evidence[:8]),
        next_checks=tuple(checks),
    )


def render_human(diagnoses: list[Diagnosis]) -> str:
    if not diagnoses:
        return "No Pending pods found."
    lines: list[str] = []
    for index, item in enumerate(diagnoses):
        if index:
            lines.append("")
        lines.append(f"{item.namespace}/{item.name}  {item.phase} for {item.age}")
        lines.append(f"  likely: {item.summary}")
        if item.scheduler_message:
            lines.append(f"  scheduler: {item.scheduler_message}")
        if item.evidence:
            lines.append("  evidence:")
            lines.extend(f"    - {entry}" for entry in item.evidence)
        if item.next_checks:
            lines.append("  next:")
            lines.extend(f"    - {check}" for check in item.next_checks)
    return "\n".join(lines)


def _kubectl(args: list[str], context: str | None = None) -> dict:
    if shutil.which("kubectl") is None:
        raise RuntimeError("kubectl is not installed or not on PATH")
    command = ["kubectl"]
    if context:
        command.extend(["--context", context])
    command.extend(args)
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"kubectl {' '.join(args)} failed")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"kubectl returned invalid JSON: {exc}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Explain why Kubernetes pods are Pending using conditions, container "
            "waiting reasons, and warning events. Read-only."
        ),
        epilog="Exit codes: 0 = analysis completed, 1 = runtime error, 2 = bad usage.",
    )
    parser.add_argument("pod", nargs="?", help="pod name; omit with --all")
    parser.add_argument("-n", "--namespace", help="namespace for a named pod")
    parser.add_argument("--all", action="store_true", help="inspect all Pending pods in all namespaces")
    parser.add_argument("--context", help="kubectl context")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.all and not args.pod:
        print("kubectl_pending_why: provide a pod name or --all", file=sys.stderr)
        return 2
    if args.all and args.pod:
        print("kubectl_pending_why: --all and a pod name are mutually exclusive", file=sys.stderr)
        return 2
    try:
        if args.all:
            pods = _kubectl(
                ["get", "pods", "--all-namespaces", "--field-selector=status.phase=Pending", "-o", "json"],
                args.context,
            ).get("items", [])
            diagnostics: list[Diagnosis] = []
            events_by_namespace: dict[str, list[dict]] = {}
            for pod in pods:
                metadata = pod.get("metadata") or {}
                namespace = str(metadata.get("namespace") or "default")
                if namespace not in events_by_namespace:
                    try:
                        events_by_namespace[namespace] = _kubectl(
                            ["get", "events", "-n", namespace, "-o", "json"], args.context
                        ).get("items", [])
                    except RuntimeError:
                        events_by_namespace[namespace] = []
                diagnostics.append(
                    diagnose_pod(pod, events_by_namespace[namespace])
                )
            diagnostics.sort(key=lambda item: (item.namespace, item.name))
        else:
            pod = _kubectl(
                ["get", "pod", args.pod, *(["-n", args.namespace] if args.namespace else []), "-o", "json"],
                args.context,
            )
            namespace = str((pod.get("metadata") or {}).get("namespace") or args.namespace or "default")
            try:
                events = _kubectl(
                    [
                        "get",
                        "events",
                        "-n",
                        namespace,
                        "--field-selector",
                        f"involvedObject.name={args.pod}",
                        "-o",
                        "json",
                    ],
                    args.context,
                ).get("items", [])
            except RuntimeError:
                events = []
            diagnostics = [diagnose_pod(pod, events)]
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"kubectl_pending_why: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"diagnoses": [asdict(item) for item in diagnostics]}, indent=2, sort_keys=True))
    else:
        print(render_human(diagnostics))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
