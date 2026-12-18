---
name: rhel-major-upgrade-readiness
description: Plan and gate a supported RHEL major-version upgrade. Use when moving a host from one RHEL major release to the next, reviewing Leapp pre-upgrade blockers, rehearsing on a clone, or deciding whether an upgrade is ready for production.
compatibility: RHEL major upgrades using supported tooling such as Leapp, dnf, systemd, and the subscription repositories. Reference platform is RHEL 10.
---

# RHEL Major Upgrade Readiness

A major upgrade is a platform change, not a larger `dnf upgrade`. It changes
kernel, drivers, libraries, packages, boot behavior, and support boundaries.
Do not start it until the vendor-supported path, blockers, rehearsal, backup,
and owner acceptance are all recorded.

## Use when / do not use when

Use when planning or reviewing a RHEL major-version move, resolving Leapp
pre-upgrade inhibitors, or confirming a rehearsed upgrade is ready for a
production window.

Do not use for routine minor or security updates (use
`rhel-package-update-safety`), for an unsupported in-place conversion, or for
a rebuild onto a newer OS. Those need their own migration plan.

## Inputs and preconditions

- Source and target RHEL versions and the vendor-supported upgrade path for
  the exact host/platform combination.
- Host owner, application owners, maintenance window, and rollback authority.
- Subscription/repository inventory, current kernel and package list,
  third-party drivers and agents, and hardware/platform compatibility.
- A test clone or snapshot that can boot without production traffic.
- Current backups and an approved recovery plan.
- An OOB console for the upgrade. Never assume SSH will return at each stage.

Run the repository helpers from the repository root. Use `sudo` only for
host reads that require it; the pre-upgrade analysis is not a production
change until the owner approves the change ticket.

## Procedure

1. **Confirm the supported path.** Read the vendor upgrade documentation and
   compatibility matrix for source version, architecture, platform, and
   target. Record the source/target pair and link. If the host uses an
   unsupported platform, custom kernel, out-of-tree driver, or third-party
   agent without a target-version certificate, stop and plan a replacement.
   Do not rely on a blog post for the upgrade procedure.

2. **Inventory the host.** Record `cat /etc/redhat-release`, `uname -r`,
   `dnf repolist`, subscription status, kernel and boot entries, packages
   from outside RHEL repositories, and all third-party kernel modules.
   Run `python3 scripts/security/package_repo_trust_audit.py` to check enabled dnf
   repository signature policy. Record application dependencies and service
   owners; the service catalog can help with blast radius.

3. **Run the vendor pre-upgrade analysis.** On a clone where possible, use
   the documented Leapp pre-upgrade report workflow for the supported path.
   Save the full report and list every inhibitor, including ones marked
   "high". For each, name the removal, replacement, or approved exception
   with an owner and evidence. Do not invent `leapp answer` overrides just to
   reach the upgrade.

4. **Rehearse on an isolated clone.** Clone the host disk or VM, keep it off
   production networks, and run the complete upgrade there. Test boot,
   networking, storage, drivers, kernel modules, authentication, monitoring,
   backup agents, and every critical application health check. Run the
   post-upgrade checks from step 7. Record differences from production.

5. **Prove the rollback.** Confirm a snapshot or backup exists, has been
   verified, and has a named restore owner. A pre-upgrade backup without a
   restore test is not a rollback. Decide the trigger that forces rollback
   and who can authorize it. Record whether restoring the snapshot is
   possible after the storage format or bootloader changes.

6. **Rehearse and schedule.** Book a maintenance window with all application
   owners, a change freeze, a console, and an escalation path. Before the
   window, finish the read-only preflight and record the final pass/fail.
   Any unresolved high-risk inhibitor, untested driver, or no tested restore
   means not ready; schedule a new rehearsal instead of proceeding.

7. **Execute and check in stages.** Follow the vendor's supported command
   sequence (typically the documented Leapp upgrade flow followed by an
   approved reboot). Check every printed phase for errors and stop on the
   first failed validation. After boot, confirm `cat /etc/redhat-release`,
   `uname -r`, `systemctl --failed`, expected mounts and network, then run
   the application health checks from the rehearsal. Do not immediately
   change many follow-up settings.

8. **Verify and close the gate.** Confirm the target release is active, every
   critical service passes, monitoring and backups are reporting, and any
   third-party agent works. Record the new kernel, driver, package, and
   certificate state. Keep the old snapshot until the acceptance window
   ends. If a check fails, stop and invoke the rollback or vendor-support
   path; do not keep tuning a failed upgrade in place.

## Verification

The upgrade is ready for production only when the supported path is linked,
all Leapp inhibitors have an accepted owner/evidence decision, the clone
upgrade completed and passed the critical checks, the rollback restore was
tested, and the final preflight is recorded. After the change, the target
release and kernel are active, `systemctl --failed` has no unexplained unit,
mounts and network are correct, and the original service health checks pass.

## Failure handling

- **Unresolved Leapp inhibitor or unsupported package:** do not upgrade. Plan
  its replacement and re-run the pre-upgrade analysis.
- **Rehearsal fails:** stop and fix the cause in a new clone; do not go to
  production with an untested failure mode.
- **Rollback is untested or impossible:** stop; the risk is not acceptable
  without the platform owner's signed decision.
- **Upgrade fails mid-flight:** follow the vendor recovery guidance, preserve
  logs, and escalate to vendor support. Do not hand-edit bootloader or
  storage state without a verified snapshot.
- **A critical service fails after boot:** keep the old snapshot, stop the
   second change, and roll back or restore per the approved plan. Record the
   exact failed check.

## Output

Provide:

1. Source/target versions, support link, owner, window, and approver.
2. Inventory, repo audit, Leapp report and inhibitor disposition table.
3. Rehearsal scope, outcomes, and health-check results.
4. Backup/snapshot path, restore test, rollback trigger, and console plan.
5. Final gate decision, post-upgrade checks, remaining issues, and the
   acceptance owner.
