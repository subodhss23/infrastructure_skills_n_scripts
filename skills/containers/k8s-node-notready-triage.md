---
name: k8s-node-notready-triage
description: Triage a Kubernetes node with Ready False or Unknown without rebooting or deleting it. Use for NotReady, node pressure, evicted pods, failed kubelet heartbeats, or a node missing from scheduling.
compatibility: Requires kubectl read access to the cluster and, for host checks, read-only SSH/console access to the node. RHEL 10 kubelet/runtime is the reference.
---

# Kubernetes Node NotReady Triage

`NotReady` is a condition, not a cause. Separate kubelet heartbeat/lease
problems from kernel, runtime, network, disk, clock, and cloud-instance
problems. Do not delete the Node object or reboot the host to see whether it
returns.

## Use when / do not use when

Use when a node reports `Ready False`/`Unknown`, `MemoryPressure`,
`DiskPressure`, `PIDPressure`, `NetworkUnavailable`, or the scheduler stops
placing pods there.

Use `k8s-pending-pod-triage` for a pod with no node; use
`pod-crashloop-triage` for a running-node pod that restarts. Drain/reboot is
outside this triage and requires the owning team's approval.

## Inputs and preconditions

- Cluster/context, node name, provider/zone, incident window, and impact
  (scheduling stopped, evictions, or workloads lost).
- `kubectl` access with permission to read nodes, leases, events, and pods.
- Read-only host access or console for kubelet, runtime, disk, memory, and
  journal evidence.
- Node owner, maintenance/drain policy, and whether local data exists.
- Approved change path for any cordon, drain, reboot, or node replacement.

## Procedure

1. **Pin the context and timeline.** Run `kubectl config current-context`,
   `kubectl get node <node> -o wide`, then record `Ready` status,
   `lastTransitionTime`, conditions, taints, kubelet version, and age.
   Check `kubectl get events -A --sort-by=.lastTimestamp` for node-related
   events since the first failure.

2. **Read all node conditions and pressure.** Inspect `Ready`, `MemoryPressure`,
   `DiskPressure`, `PIDPressure`, and `NetworkUnavailable` with
   `kubectl describe node <node>` or `kubectl get node <node> -o json`.
   Record the reason/message. Check `kubectl get lease -n kube-node-lease
   <node>` and its renew/expiry time; an expired lease points to kubelet or
   host/network loss, not necessarily a bad node object.

3. **Check the kubelet and runtime on the node.** With host access run
   `systemctl status kubelet --no-pager`, `journalctl -u kubelet --since
   '<incident start>' -n 200 --no-pager`, and the runtime's status (`crio` or
   `containerd` — detect which one is installed). Check `systemctl --failed`
   and recent logs for kubelet, container runtime, CNI, and time services.
   Do not run `kubectl delete node` or restart services before diagnosing.

4. **Check host resources and filesystem.** Run `df -h`, `df -i`, `free -m`,
   and inspect inode/block usage on the kubelet, container-runtime, and log
   paths. Check `/var/lib/kubelet`, `/var/lib/containers` (or the detected
   runtime root), mounted volumes, disk I/O errors, and clock synchronization.
   Pressure may be caused by evicted pods or logs. Never clear runtime data
   to make capacity green.

5. **Check network and control-plane reachability.** Verify the node can reach
   the API server, DNS, CNI, and required registries; check the node's source
   IP, firewall, routes, CNI pods in `kube-system`, and network interface state.
   If DNS or a route is failing, use `dns-failure-triage` or
   `network-path-triage` before changing rules.

6. **Correlate with cloud/provider state.** Check instance health,
   preemption/termination notices, host maintenance events, volume attach
   errors, and quota. A drained/terminated instance is a capacity problem, not
   a kubelet bug. Record provider event IDs.

7. **Decide the smallest safe action with the owner.** If the host is healthy
   but kubelet/library state is wedged, the owner may approve a restore step.
   If the node is unrecoverable, cordon/drain and replace it only after
   checking local data, PDBs, workload replicas, and the drain owner. Do not
   bypass PDBs or force-delete pods as routine triage.

8. **Verify recovery and close.** Confirm `Ready True`, no pressure conditions,
   a fresh node lease, healthy CNI/runtime, pods rescheduling without
   eviction loops, and owner functional checks. Record what was changed and
   whether the node remains tainted/cordoned. If not resolved, give the next
   owner the exact failing layer.

## Verification

The node is recovered when `Ready=True`, no pressure condition is set, its
lease renews, kubelet/runtime/CNI are healthy, and the owner's workload checks
pass. A node that flips Ready once is not proven stable; observe at least the
next lease and health-check interval before removing the incident hold.

## Failure handling

- **API context is wrong or RBAC denied:** stop; get the intended context and
  read permission. Never widen RBAC to investigate.
- **Lease expired while host responds:** check kubelet logs, certificate
  renewal, API reachability, and clock before restarting kubelet.
- **Disk or inode pressure:** stop eviction/cleanup beyond the owner's
  approved scope; preserve evidence and follow `disk-full-emergency`.
- **Runtime or CNI wedged:** hand off its logs and version to the owner; do
  not delete runtime state or iptables rules.
- **Node will not return:** cordon/drain/replace only with approval; a
  replacement is not a fix for the root cause. Record data and PDB handling.
- **Workloads are already unavailable:** switch to
  `service-incident-triage` and include the node evidence.

## Output

Provide:

1. Cluster/context, node, provider, incident window, and impact.
2. Conditions/lease, events, kubelet/runtime/CNI evidence, disk/memory/clock,
   and provider state.
3. Failing layer, owner, approved action, and rollback/stop condition.
4. Recovery verification or next owner; any node left cordoned/drained.
