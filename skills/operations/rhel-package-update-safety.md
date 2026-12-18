---
name: rhel-package-update-safety
description: Plan and verify dnf package updates on RHEL hosts without losing a host or skipping restart checks. Use when applying security errata, kernel updates, or planning a maintenance window, and before rebooting an updated host.
compatibility: RHEL 10 is the reference platform; uses dnf, systemd, and optionally needs-restarting and Python 3.12+ for the repository helper.
---

# RHEL Package Update Safety

Package updates are a controlled change, even when the command is familiar.
This procedure covers the normal security and kernel update path. It does not
cover a RHEL major-version upgrade, an unsupported repository, or an emergency
patch that bypasses the normal change process.

## Use when / do not use when

Use when a host has pending dnf updates, a security advisory needs applying,
or a maintenance window includes a reboot.

Do not use to onboard a third-party repository, to change RHEL major versions,
or to install an unapproved package from a random repository. Those need a
separate change record and security review.

## Inputs and preconditions

- Hostname, inventory group, RHEL release, and current kernel
  (`cat /etc/redhat-release`, `uname -r`).
- The advisory, ticket, and allowed maintenance window.
- The accountable owner, approval channel, and who can recover the host from
  a console.
- A verified snapshot or backup, and a tested rollback path. A repository
  rollback is not a substitute for a bootable snapshot.
- SSH and console access independent of the host being updated.

Run the repository helpers from the repository root. Use `sudo` for reads that
require it; all commands here are read-only unless explicitly marked.

## Procedure

1. **Establish the baseline and the target.** Record the ticket, host, and
   current state:

   ```bash
   cat /etc/redhat-release
   uname -r
   sudo python3 scripts/security/package_repo_trust_audit.py
   sudo python3 scripts/operations/dnf_update_impact.py
   ```

   Inspect the repository audit first. Do not install from a repository with a
   disabled signature check, a plain HTTP base URL, or a missing key. Use the
   script's `--help` for its options.

2. **Review the update set.** Use `dnf check-update` and, if available,
   `dnf updateinfo list --security`. Read the package list and release notes.
   Separate kernel, systemd, glibc, openssl, and other restart-sensitive
   packages from leaf packages. Note removals, obsoletes, dependency changes,
   and any package from outside the approved repositories.

3. **Confirm capacity and rollback.** Check free space for the transaction
   (`df -h / /boot /var`), confirm the snapshot exists, and verify that the
   previous kernel will still be selectable. A rollback plan must say exactly
   what is restored, by whom, and within how long. If there is no tested
   recovery path on a production host, stop and escalate.

4. **Pick a canary and the window.** Update one low-risk canary first. Use the
   same package set there. Do not begin the wider rollout until the canary
   passes step 6. Confirm the change window and owner in writing.

5. **Apply with an auditable transaction.** On the canary, for example:

   ```bash
   sudo dnf upgrade --security --refresh
   sudo dnf history list | head
   ```

   Record the transaction ID. Do not use `--assumeyes` on a production host
   where removals or obsoletes are unexpected. If dnf proposes a package
   removal, a new repository, or a replacement that was not reviewed, stop.

6. **Verify the package layer before rebooting.** Check that the transaction
   completed without errors, the expected versions are installed
   (`rpm -q <package>`), and `dnf check-update` no longer lists them. Run
   `needs-restarting -r` when it is installed and record its exit code:
   0 means no reboot is reported, 1 means a reboot is needed. Also check the
   affected service's real health check, not only its unit state.

7. **Handle reboot separately.** If a kernel or core library changed, get
   explicit approval to reboot, announce it, and run
   `sudo python3 scripts/operations/reboot_preflight.py` from the repository root first.
   A nonzero exit from that helper means the preflight is blocked; review it.
   After the
   reboot, confirm the new kernel with `uname -r`, that the previous kernel
   remains available, that no unit failed, and that the user-facing health
   check passes. If the host does not return, use the console and boot the
   previous kernel; contact the platform owner before restoring a snapshot.

8. **Finish the rollout and record the result.** Only after canary success,
   continue in small batches. For each host record: transaction ID, before
   and after kernel, packages removed, reboot decision, health result, and
   timestamp. Roll back with the snapshot or the documented previous-kernel
   path; do not use `dnf history undo` after newer transactions without
   checking what it will change.

## Verification

The change is complete only when all of these are true for every host:

- `dnf check-update` exits 0 or reports only updates explicitly deferred to
  a later window; `dnf history info <id>` shows the intended transaction.
- `rpm -q` shows the target versions, and `needs-restarting -r` is 0 or has a
  recorded, approved reboot plan.
- After any reboot, `uname -r` is the intended kernel and the previous kernel
  is still selectable.
- The original service health check and log-error signal pass for the period
  after the change. A failed unit or a new error is not accepted as normal.

## Failure handling

- **Repository audit fails or a package source is unknown:** stop before
  installing. Report the repository and finding. Do not disable gpgcheck or
  use `--nogpgcheck`.
- **dnf wants to remove an unexpected package:** stop and ask the owner.
  Record the transaction output; do not accept to get past the prompt.
- **The canary fails a required check:** stop the rollout and restore from the
  planned recovery point if approved. Do not continue to other hosts.
- **The host does not boot:** use console recovery and the documented previous
  kernel. If that fails, escalate to the platform owner before restoring the
  snapshot. Do not guess at grub commands.
- **`needs-restarting` is missing or unreliable:** record that as a gap and use
  the kernel/systemd/service health evidence. Do not claim no reboot is
  needed just because the command was unavailable.

## Output

Attach to the change ticket:

- Hosts, ticket, window, operator, and approver.
- Applied transaction IDs, package/kernel before and after, reboot decision
  and result.
- Repository audit result, snapshot/rollback location, and who tested it.
- Verification commands, their results, and any deferred updates.
- Unexecuted checks, skipped hosts, and the next review date.
