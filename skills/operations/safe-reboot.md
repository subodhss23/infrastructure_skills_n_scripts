---
name: safe-reboot
description: Reboot a Linux host only after preflight confirms sessions, jobs, failed units, package activity, cluster drain state, console access, and health checks. Use for a planned reboot, kernel update, or host reconfiguration; stop when state is unknown.
compatibility: RHEL 10/systemd is the reference platform. The repository preflight helper supports optional Kubernetes node checks; Python 3.12+.
---

# Safe Reboot

A reboot is an availability change. Use the preflight to find blockers,
preserve access, and prove the host returns healthy. If a required fact is
unknown, do not reboot; stop and escalate. Do not use a reboot as a debugging
step after an unexplained failure.

## Use when / do not use when

Use for a planned reboot after kernel, systemd, library, or firmware updates;
to return a host to a known boot state; or when a host owner requests one.

Do not use for a kernel panic or suspected compromise. Use
`rhel-boot-failure-recovery`, `compromised-host-triage`, or the relevant
incident procedure. Do not use for a service restart; those need their own
scoped change.

## Inputs and preconditions

- Host, owner, reason for reboot, maintenance window, and explicit approval.
- Current kernel and expected boot target; recent changes that require the
  reboot; planned downtime and impacted users/services.
- Out-of-band console and an alternate access path. Confirm they work
  before the window, not during it.
- Backup/snapshot and rollback plan; previous known-good kernel.
- Cluster context and node name if it is a Kubernetes node.
- The repository preflight helper
  `python3 scripts/operations/reboot_preflight.py` and its `--kube-node` option.

Run from the repository root. The preflight is read-only. A nonzero exit
means `BLOCKED`, not that the helper failed; read each check.

## Procedure

1. **Define the change and the window.** Record host, owner, reason, start
   and end time, and what must be true when it returns. Notify the incident
   channel and affected users. Confirm the reboot is the intended action and
   not a substitute for diagnosis.

2. **Run the preflight and read every result.**

   ```bash
   sudo python3 scripts/operations/reboot_preflight.py
   sudo python3 scripts/operations/reboot_preflight.py --kube-node <node> --context <context>
   ```

   The helper reports sessions, systemd state, failed units, in-progress
   jobs, package-manager activity, reboot hints, and optional cluster drain.
   `BLOCKED` means a blocker or unknown check must be resolved. `REVIEW`
   means unresolved warnings need owner acceptance; do not skip them.
   A missing `kubectl`, `systemctl`, or `needs-restarting` is an evidence
   gap, not a pass.

3. **Resolve blockers.** Stop package transactions, wait for systemd jobs,
   drain active sessions with user consent, and fix failed units whose
   failure would affect boot. For Kubernetes, cordon and drain the node with
   the cluster owner's approval; verify no active assigned pods remain.
   Do not kill user jobs or pods to make the check green without approval.

4. **Confirm the boot target and recovery path.** Record `uname -r`, the
   default boot entry (`grubby --default-kernel` where available), and the
   available previous kernel. Check `/boot` has room for any kernel/initramfs
   change. Confirm the console, snapshot/rollback, and who can restore it.
   If the planned change includes a kernel or bootloader edit, validate that
   in the update procedure before rebooting.

5. **Check service health before the outage.** The system should be healthy
   before the reboot, or the post-reboot comparison has no baseline. Capture
   the critical service health checks, dependency status, and a short
   monitoring window. Confirm backups/snapshots required by policy.

6. **Freeze and announce.** Pause automated deployments or upgrades that
   could change the host during the window. Confirm no pending package
   transaction or unattended update. Post the exact host, window, expected
   impact, console contact, and rollback plan. Get the final human approval.

7. **Reboot gracefully with the approved command.** Use `sudo systemctl
   reboot` or the platform's documented equivalent. Do not use `reboot -f`,
   reinstall, or any destructive emergency command. Start the clock; record
   the operator and time. Use the console to observe boot, not repeated
   SSH retries.

8. **Verify the host and services returned.** Confirm boot completion,
   `uname -r` (and the boot ID if useful), failed units empty or explained,
   expected mounts/network, and the original service health check — not just
   its process. Verify the cluster node is Ready and workloads recover.
   Watch for an agreed period; then uncordon/resume with owner approval and
   close the window. If the host does not return, use the console and follow
   the boot-failure recovery path; do not power-cycle repeatedly.

## Verification

The reboot is complete when the preflight blockers and warnings are resolved
or explicitly accepted, the host reaches the expected boot target, all
critical units/services and mounts are healthy, the original user-facing
health check passes, and a console/remote login path works. An uptime reset
alone is not completion.

## Failure handling

- **Preflight says BLOCKED or a check is unknown:** stop. Do not override it
  unless the owner makes a new explicit risk decision and the missing fact is
  resolved. Record the unresolved check.
- **No working console or alternate access:** do not reboot; escalate for
  out-of-band access first.
- **Sessions or jobs remain active:** pause and get user/owner agreement.
  Do not force-disconnect without approval.
- **The host does not return:** use the console, capture the boot failure,
  try the previous kernel under the recovery procedure, and notify the owner.
  Do not cycle power indefinitely.
- **A service fails after boot:** stop the rollout, check the health evidence,
  and roll back/restore only with approval; escalating is better than a
  second blind reboot.

## Output

Provide:

1. Host, owner, reason, window, approver, and expected boot target.
2. Preflight verdict and each blocker/warning with resolution or accepted
   risk.
3. Console/rollback path, backup/snapshot, and service health baseline.
4. Reboot time/operator and post-boot evidence: kernel, units, services,
   login path, cluster node state.
5. Remaining issues, unverified checks, follow-up owner, and window close.
