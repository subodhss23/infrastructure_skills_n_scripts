# Container and Kubernetes skills

Admission, scheduling, and upgrade procedures for Kubernetes and GPU nodes.

| Skill | Use when |
| --- | --- |
| [`gpu-node-admission.md`](gpu-node-admission.md) | A new or repaired GPU node must prove its health before scheduling. |
| [`k8s-node-notready-triage.md`](k8s-node-notready-triage.md) | A Kubernetes node reports `Ready False` or `Unknown`. |
| [`k8s-pending-pod-triage.md`](k8s-pending-pod-triage.md) | A pod is Pending and you need the scheduler constraint. |
| [`kubernetes-upgrade-readiness.md`](kubernetes-upgrade-readiness.md) | A cluster or node-pool upgrade needs compatibility and rollback gates. |
| [`pod-crashloop-triage.md`](pod-crashloop-triage.md) | A pod is in `CrashLoopBackOff` or repeatedly restarts. |
