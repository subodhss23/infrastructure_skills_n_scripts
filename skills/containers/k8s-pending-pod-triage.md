---
name: k8s-pending-pod-triage
description: Explain why Kubernetes pods are stuck in Pending and recommend the smallest safe fix. Use when a pod is not scheduled, a deployment stays at zero ready replicas, or events mention FailedScheduling, taints, quota, affinity, or unbound PVCs.
compatibility: Requires kubectl, cluster read access, and Python 3.12+. RHEL 10 is the reference platform.
---

# Kubernetes Pending Pod Triage

## Use when

One or more pods remain `Pending`, a Deployment has no scheduled replicas, or
you need to classify a scheduler message. Use after confirming the pod's phase
is `Pending`.

## Do not use when

- The pod is `Running` but crashing (`CrashLoopBackOff`). Use a workload log
  workflow instead.
- The cluster or node is unreachable. Fix connectivity or the control plane
  before scheduling analysis.
- The change would alter cluster-wide policy. Escalate; do not patch it from
  this workflow.

## Inputs

- kubectl context and namespace or `--all`.
- Pod name, or permission to list Pending pods.
- Run from the repository root so `scripts/containers/kubectl_pending_why.py` is
  available.

## Procedure

1. **Confirm the context before reading.**

   ```bash
   kubectl config current-context
   kubectl get pod <pod> -n <namespace>
   ```

   Use an explicit `--context` when more than one cluster is in use.

2. **Run the read-only explainer.**

   ```bash
   python3 scripts/containers/kubectl_pending_why.py <pod> -n <namespace>
   ```

   For a cluster-wide check use `--all`; add `--json` for an automated report.
   The tool reads conditions, container waiting reasons, and warning events.

3. **Verify the classification against the pod and its events.**

   ```bash
   kubectl describe pod <pod> -n <namespace>
   kubectl get events -n <namespace> \
     --field-selector involvedObject.name=<pod> --sort-by=.lastTimestamp
   ```

   Do not stop at the first event. Multiple independent blockers can exist.
   Treat "Unknown cause" as a signal to gather more evidence, not as a reason
   to delete and recreate the pod.

4. **Follow the category's checks.**

   - Resources or quota: compare requests, limits, node allocatable, and
     namespace ResourceQuota. Do not evict other workloads without approval.
   - Taints, affinity, or topology: compare the pod spec with node labels and
     taints; confirm the workload is allowed to run there.
   - PVC or volume: check PVC status, StorageClass, events, and zone.
   - Image pull: verify the image reference, registry access, and pull secrets.
   - Security or admission: check the webhook or Pod Security message.

5. **Propose the smallest fix.** An approval is required before changing a
   workload, quota, node pool, taint, or scheduler setting. Prefer a
   namespaced, reversible change. Do not delete other pods, raise a cluster
   limit, or bypass admission policy to clear the symptom.

6. **Apply one approved change and verify the transition.**

   ```bash
   kubectl wait --for=condition=PodScheduled pod/<pod> -n <namespace> --timeout=120s
   kubectl wait --for=condition=Ready pod/<pod> -n <namespace> --timeout=300s
   ```

   If the pod remains Pending, capture the new events before another change.
   Roll back the change if it makes scheduling worse.

## Failure handling

- Scheduler message missing: inspect scheduler events and confirm the pod has
  reached the scheduling phase.
- No permission to read events: stop and request read access; do not infer the
  cause from the pod phase.
- Change rejected by an admission controller: report the exact rejection and
  engage the policy owner.

## Output

Report namespace/pod, phase and age, ranked cause, scheduler message, key
evidence, the approved fix, and the transition verification. If nothing was
changed, say that explicitly and name the owner for the next step.

The companion read-only tool is `scripts/containers/kubectl_pending_why.py`.
