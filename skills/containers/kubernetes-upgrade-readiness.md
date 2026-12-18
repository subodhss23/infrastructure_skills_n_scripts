---
name: kubernetes-upgrade-readiness
description: Gate a Kubernetes cluster or node-pool upgrade before changing it. Use for control-plane or worker upgrades, deprecated API checks, addon/CSI/CNI compatibility, workload disruption, backups, canary rehearsal, and rollback planning.
compatibility: Kubernetes clusters with kubectl, cluster-admin read access, and provider/addon documentation. Tools such as a deprecated-API scanner or etcd client are optional when available.
---

# Kubernetes Upgrade Readiness

A Kubernetes minor upgrade crosses control plane, node image, API schemas,
CNI, CSI, admission webhooks, and workload assumptions. Confirm the support
matrix and every blocking check before touching production. Rehearse on a
canary cluster or node pool, not by hoping the production control plane
returns.

## Use when / do not use when

Use when planning a managed or self-managed Kubernetes upgrade, upgrading a
node pool, or evaluating a release that changes addons, CNI, or CSI.

Do not use for a normal application deploy or a single-node reboot (use a
dedicated reboot procedure when appropriate). Do not treat a vendor's "upgrade available"
label as readiness evidence.

## Inputs and preconditions

- Cluster name, provider, current control-plane/node versions, target
  version, and the supported version-skew matrix.
- Addon versions: CNI, CSI, ingress, DNS, metrics, policy engine, service
  mesh, device plugins, admission webhooks, and their compatibility notes.
- Workload inventory, PDBs, stateful/local-storage workloads, and owner
  contacts.
- Backup/snapshot state for etcd and persistent data, plus a restore test.
- Canary cluster or non-production node pool, maintenance window, console
  for nodes, and rollback authority.
- kubectl context and a read-only change ticket. Do not use a context that
  can accidentally target another cluster.

## Procedure

1. **Confirm the supported path.** Record current versions with
   `kubectl version` (or the supported equivalent), provider docs,
   and the target version. Check control-plane/node skew, node OS image,
   runtime/CNI/CSI compatibility, and managed-service constraints. Record
   links to the vendor's version-support and deprecation guides.

2. **Inventory APIs and workloads.** Use an approved deprecated-API scanner
   for the target version, or compare manifests against the official
   deprecation guide. List every affected resource with its namespace and
   owner. Review workloads with a single replica, PodDisruptionBudgets that
   block drain, local volumes, hostPath, GPU/device-plugin dependencies,
   and leader election. Do not infer that a PDB will allow drain.

3. **Review addons, webhooks, and certificates.** Check CNI/CSI/ingress/DNS
   and monitoring compatibility, plus every admission webhook's failure
   policy, timeout, cert expiry, and target-version support. Identify any
   webhook that could block all API calls. Confirm the node image and driver
   matrix supports the target kubelet.

4. **Prove backups and rollback.** For a self-managed cluster, verify an
   etcd snapshot exists, its checksum, and an off-cluster copy; test restore
   in a safe environment. For a managed cluster, know the provider's
   rollback/version rules and snapshot state. Record the exact rollback
   procedure, what cannot be rolled back, and who can authorize it.

5. **Rehearse on a canary.** Upgrade a non-production cluster or a small
   node pool with the same addon and workload types. Exercise deploy,
   rolling update, stateful restart, admission, ingress, DNS, storage, and
   monitoring. Confirm node drains respect PDBs and capacity has room for
   surge. Record the tested versions and differences from production.

6. **Set the gate and window.** Schedule with the platform owner, on-call,
   and application owners. Pause automatic upgrades for the window. Freeze
   unrelated changes and record approvals. Any unresolved API, addon,
   backup, capacity, webhook, or rollback blocker means not ready; schedule
   a new rehearsal.

7. **Execute in stages.** Snapshot/verify backup first. Upgrade the control
   plane via the supported path, then addons, then node pools (or the
   provider's documented order). Upgrade one node/pool at a time and watch
   API availability, node Ready state, pod Pending counts,
   `kubectl get events -A`, and application health. Stop on the first
   unexplained failure; use the documented rollback/stop path rather than
   continuing to the next node.

8. **Verify and close.** Confirm target versions for control plane, kubelets,
   and addons; nodes Ready; no unexplained failed pods, Pending pods, or
   blocked drains; webhooks healthy; CSI volumes attached; DNS and ingress
   working; and application smoke tests pass. Monitor for the agreed window
   and only then lift the change freeze. Record outdated nodes/addons or
   exceptions with owners.

## Verification

The upgrade is ready only when the support matrix, deprecated-API inventory,
addon/webhook/certificate checks, backup restore, capacity, canary rehearsal,
and rollback plan all pass. After execution, the reported control-plane,
kubelet, and addon versions match the target, nodes are Ready, workloads
recover, and real application health checks pass. A `kubectl version`
output alone does not prove readiness.

## Failure handling

- **A deprecated API or incompatible addon remains:** stop; migrate or
  replace it first and re-run the check.
- **Backup restore is unproven:** stop; do not start an irreversible
  upgrade on a backup only hoped to work.
- **A node fails after the upgrade:** stop the pool rollout, cordon/drain
  only as the plan allows, and use the approved rollback. Preserve the
  logs/crash evidence before retrying.
- **Control-plane API is unstable:** stop all automation, use provider
  support or the documented recovery path, and do not continue node
  upgrades.
- **A webhook blocks API calls:** disable/fix only through the approved
  emergency procedure; record the impact and root cause.

## Output

Provide:

1. Cluster, current/target versions, support link, owner, window, approver.
2. API deprecation, addon, webhook, certificate, workload, PDB, and capacity
   inventory.
3. Backup/restore evidence, canary results, and rollback plan.
4. Upgrade step log, final versions, node and application checks.
5. Exceptions, remaining blockers, rollback used, and follow-up owners.
