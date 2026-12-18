# Containers

Kubernetes and container evidence, admission gates, and shutdown testing.

| Script | Use it to |
| --- | --- |
| [`capacity_quota_gate.py`](capacity_quota_gate.py) | Check a resource request against Kubernetes quota headroom. |
| [`k8s_rbac_risk_paths.py`](k8s_rbac_risk_paths.py) | Find wildcard, secret, pod-create, and escalation RBAC paths. |
| [`k8s_upgrade_readiness.py`](k8s_upgrade_readiness.py) | Gate a Kubernetes upgrade snapshot for blockers. |
| [`k8s_workload_privilege_audit.py`](k8s_workload_privilege_audit.py) | Find privileged pods, host access, capabilities, and root users. |
| [`kubectl_pending_why.py`](kubectl_pending_why.py) | Explain why a pod is Pending. |
| [`signal-handling-test.sh`](signal-handling-test.sh) | Run a container SIGTERM shutdown conformance test. |
| [`training_drain_gate.py`](training_drain_gate.py) | Identify which training jobs are safe to drain. |

The snapshot-based checks are read-only and never evict workloads.
