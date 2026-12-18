---
name: rhel-boot-failure-recovery
description: Triage a RHEL host that will not boot using the console, previous kernel, emergency target, and read-only evidence. Use for a boot failure, emergency mode, fstab error, damaged initramfs, or suspected SELinux boot problem.
compatibility: RHEL 10 and similar systemd, GRUB2, dracut, and SELinux hosts. Requires out-of-band console access and storage that can still be read.
---

# RHEL Boot Failure Recovery

A boot failure is a console-led investigation. Capture the exact error, make
the smallest temporary recovery change, and preserve a way back. Stop when
the evidence points to storage or hardware failure instead of guessing with
filesystems.

## Use when / do not use when

Use when a host stops at GRUB, the initramfs, emergency mode, an fstab mount
error, a missing root logical volume, or a boot-time SELinux failure.

Do not use for an application that starts after a successful boot, a simple
service failure, or a kernel panic on an otherwise healthy host (use
`kernel-crash-triage`). If the console shows disk I/O errors, missing
devices, or RAID failure, stop and involve the storage/hardware owner.

## Inputs and preconditions

- Out-of-band console (IPMI/iDRAC/iLO, cloud serial console, or physical).
- Host identity, owner, last known good kernel, recent changes (kernel,
  initramfs, fstab, SELinux, storage), and backup/snapshot location.
- A maintenance window and approval for any mutating step.
- Current boot parameters and GRUB configuration from the console.
- The repository helper `scripts/security/selinux_label_drift.py` if a label issue is
  suspected, and `scripts/diagnostics/systemd_unit_explainer.py` for a failed unit after
  boot.

Do not repeatedly power-cycle. Each boot attempt can destroy evidence and
increase storage risk. Record the exact console text before trying again.

## Procedure

1. **Capture the first failure.** Photograph or save the console output:
   GRUB error, missing device, emergency prompt, failed unit, or SELinux
   message. Record the host time and the last successful boot (if shown). Do
   not clear the screen or change boot parameters yet.

2. **Classify hardware versus configuration.** If the log contains I/O
   timeouts, medium errors, a missing disk, a failed RAID member, or an
   unreadable filesystem, stop and escalate to the storage owner. Do not run
   `fsck`, recreate a filesystem, or replace a device by guess.

3. **Try the previous kernel once.** In GRUB choose the named previous
   kernel for one boot (do not permanently change the default). If it boots,
   record the differences between the two kernels and treat the new kernel as
   suspect; preserve `/boot` and its loader configuration. If it fails the
   same way, the cause is likely configuration or storage rather than that
   kernel.

4. **Reach a maintenance target safely.** A temporary GRUB edit of
   `systemd.unit=emergency.target` or a one-time rescue boot can expose the
   filesystems. Do not commit a GRUB edit to disk. At a root shell, remount
   the root filesystem read-only when possible; inspect before writing.
   Record whether the initramfs reached the root filesystem.

5. **Read the evidence before changing it.** In the maintenance shell, check
   `lsblk -f`, `findmnt --verify --verbose`, `/etc/fstab`, `cat
   /proc/cmdline`, and `journalctl -b -1 -p err --no-pager` when persistent
   logs exist. Check `/etc/selinux/config` and file labels with `ls -Z`; if a
   relabel is the suspect, run
   `python3 scripts/security/selinux_label_drift.py --path <path>` from a readable
   repository path. Check that the expected
   kernel and initramfs files exist in `/boot`.

6. **Snapshot the repair surface.** Before editing, back up `/etc/fstab`,
   `/etc/default/grub`, `/etc/selinux/config`, and the relevant boot files to
   an approved external or separate location; record checksums. If a
   filesystem or storage change is proposed, stop and obtain the storage
   owner's explicit plan first.

7. **Apply one approved, reversible fix per attempt.** Examples: correct an
   `fstab` UUID or mount option after confirming `blkid`; restore a missing
   initramfs with the host's normal `dracut` procedure after approval; or
   restore an incorrect label with the approved `restorecon` path. Never
   disable SELinux to make boot succeed. Never run `fsck` on a mounted
   filesystem. After the change, verify the syntax (`systemd-analyze verify`
   is not a boot predictor; `findmnt --verify` checks fstab) and reboot.

8. **Boot and verify from the outside in.** Confirm the host reaches the
   normal target and the intended kernel (`uname -r`), then check failed
   units, mounts, network, and the critical service. For any persistent
   change, get owner approval and keep the backup until a successful boot
   plus service checks. If the failure recurs, restore the recorded snapshot
   state before trying a different hypothesis.

## Verification

Recovery is complete when the host reaches the normal target without a manual
override, `findmnt --verify` checks pass, `systemctl --failed` is empty or its
remaining failures are unrelated and owned, the intended kernel is running,
and the original critical service and console access work. A shell reached
via a temporary boot parameter is a diagnostic state, not a recovered host.

## Failure handling

- **Storage/I/O errors or missing devices:** stop and escalate to storage and
  hardware owners. Do not format, replace, or fsck by guess.
- **No console access:** do not power-cycle or change configuration remotely.
  Escalate to the infrastructure/hypervisor owner.
- **A repair makes boot worse:** restore the recorded files/snapshot from
  the maintenance environment and retry the prior kernel. Record the failed
  change and stop after two unsuccessful hypotheses.
- **SELinux denial or boot failure:** never set permissive or append
  `selinux=0`. Record the denial and use the SELinux triage procedure.
- **You cannot find the cause:** collect console photos, logs, and a `sos`
  report if available, then escalate with the vendor case. State clearly
  which evidence was unavailable.

## Output

Provide:

1. Host, owner, console path, exact first error, last successful boot, recent
   changes, and storage status.
2. Each boot attempt: kernel or target, parameters, result, time.
3. Evidence gathered before the fix and the single change made.
4. Backup/snapshot location, verification results, and whether the fix is
   persistent.
5. Remaining risk, untested cases, and the next owner/step.
