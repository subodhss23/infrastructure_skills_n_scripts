---
name: pod-crashloop-triage
description: Diagnose a Kubernetes CrashLoopBackOff, Error, or repeatedly restarting container without blindly deleting pods. Use for previous logs, exit codes, OOMKilled, probes, config mounts, and resource limits.
compatibility: Requires kubectl read access to pods, events, and workload controllers; optionally host access for OOM or node evidence. Does not change workloads until the owner approves.
---

# Pod CrashLoop Triage

Find why the container exits and why Kubernetes starts it again. Deleting the
pod hides the current container but not the controller's bad template.
Capture previous logs, termination state, and probe events before touching
the workload.

## Use when / do not use when

Use for `CrashLoopBackOff`, repeated container restarts, `Error`,
`CreateContainerConfigError`, or a Deployment/StatefulSet/DaemonSet whose new
pods never become Ready.

Use `k8s-pending-pod-triage` when the pod has no node; use
`k8s-node-notready-triage` for node-level pressure. Use
`service-incident-triage` when customers are impacted and include this evidence.

## Inputs and preconditions

- Namespace, pod name/prefix, container name, workload owner, and incident time.
- kubectl read access to pods, events, controller/template, and node details.
- Previous log access and, for OOM/runtime evidence, read access to the node.
- Recent image tag/digest, rollout revision, config/secret version, and owner.
- Approval for any rollout undo, template change, restart, or node action.

## Procedure

1. **Pin the affected object and timeline.** Run `kubectl get pod -n <ns> -o wide`
   and `kubectl describe pod -n <ns> <pod>`. Record restart count, start time,
   node, controller owner, image digest, and event timestamps. Confirm whether
   this is one pod, one node, or every replica of a new rollout.

2. **Read container statuses precisely.** Inspect the pod JSON, not only the
   STATUS column. For each container in `.status.containerStatuses` and
   `.status.initContainerStatuses` record `restartCount`, `state.waiting.reason`,
   `lastState.terminated.reason/exitCode`, and `startedAt/finishedAt`. Use:
   `kubectl get pod -n <ns> <pod> -o jsonpath='{range .status.containerStatuses[*]}{.name}{" "}{.restartCount}{" "}{.lastState.terminated.reason}{" "}{.lastState.terminated.exitCode}{"\n"}{end}'`.

3. **Read current and previous logs before the buffer rotates.** Run
   `kubectl logs -n <ns> <pod> -c <container> --tail=200 --timestamps`, then
   `kubectl logs -n <ns> <pod> -c <container> --previous --tail=200 --timestamps`.
   Check init containers with `-c <init-name>` and use `--all-containers=true`
   only when appropriate. If previous logs are absent, record that and use
   events/termination state; do not assume the app is healthy.

4. **Classify the exit.** Exit 0 usually means a short-lived command or a
   process that should not be a Service; exit 127 is command/path or dynamic
   loader; 126 is permission; 137 is forced kill and only means OOM when
   `lastState.terminated.reason` is `OOMKilled`; 143 is SIGTERM. Signal and
   app error need log context. Do not blame OOM from 137 alone.

5. **Check probe and startup timing.** Inspect `livenessProbe`,
   `readinessProbe`, and `startupProbe` delays/timeouts/failure thresholds
   against log startup time. A probe killing a slow starter is not an app crash.
   Check `describe` events for "Liveness probe failed"/"Readiness probe failed"
   and ensure probes hit a real listener path/port.

6. **Check configuration, secrets, identity, and image.** Use
   `kubectl describe` events to identify missing ConfigMap/Secret keys,
   `CreateContainerConfigError`, image pull errors, or failed mounts before
   changing anything. Confirm the image digest/tag exists, the ServiceAccount
   can pull, env/config versions match the release, and read-only filesystem
   or volume permissions are correct. Do not print secret values.

7. **Check resources and node constraints.** Compare requests/limits,
   ResourceQuota/LimitRange, and node allocatable/conditions. Check volume
   attach/mount events, PVC state, and node disk/memory pressure. For
   OOMKilled, inspect the app's memory profile and the node's memory evidence;
   a bigger limit is a hypothesis, not a diagnosis.

8. **Fix at the correct layer and verify.** Change the controller/code via the
   reviewed GitOps path or roll back to the last good revision with the owner.
   Do not `kubectl delete pod` repeatedly, `exec` into a crashlooping container,
   or edit a pod object directly. Watch new replicas, logs, readiness, and
   restartCount for a full health interval; run owner acceptance checks.

## Verification

The workload is healthy when new containers stay running without restarts,
readiness and startup probes pass, logs show the expected startup, the
controller reports the desired ready replicas, and the owner's real traffic
check passes. One Ready observation shorter than the restart/probe interval
is not proof.

## Failure handling

- **Previous logs unavailable:** record the gap and gather events, termination
  state, node logs, and app-side logs; do not declare a cause from STATUS alone.
- **OOMKilled:** stop repeated restarts, preserve node/cgroup evidence, and
  review limits and memory profile with the owner; use `oom-autopsy` on the
  node if host access is approved.
- **Probe kills:** fix path/port/timing in the reviewed template; do not
  disable security/health checks to stop restarts.
- **Missing config/secret:** restore the intended object or version through
  the owner's normal path; never paste secret contents into a ticket.
- **All replicas on one node fail:** check `k8s-node-notready-triage` and node
  pressure before changing the app.
- **A rollback is needed:** use the controller's documented revision and
  confirm the old replicas are healthy; record the new version and date.

## Output

Provide:

1. Namespace/pod/container/controller, node, image digest, rollout revision,
   incident window, and owner.
2. Restart/termination reason, exit code, probe/config/image evidence, and
   previous logs summary.
3. Root-cause hypothesis and evidence; approved fix/rollback.
4. Ready replicas, restart count over the observation window, health check,
   and remaining risk.
