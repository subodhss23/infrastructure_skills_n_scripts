---
name: backup-restore-drill
description: Plan and execute an application-level restore drill and prove the backup is usable. Use for scheduled restore tests, before relying on a backup for a migration, or after a restore failure; covers isolation, integrity, app smoke test, and measured RTO/RPO.
compatibility: Any backup system and application stack. Requires an isolated restore target and approved test credentials; never run against production data in place.
---

# Backup Restore Drill

A backup that has never been restored is a hypothesis. The drill must restore
the application-level data to an isolated target, prove integrity and that
the application can use it, and measure the actual recovery time and data
loss. Record the result and fix the runbook while it is fresh.

## Use when / do not use when

Use for a scheduled restore drill, before a migration, after changing backup
software or retention, or after a failed restore.

Do not use to perform an emergency production restore — that is an incident
action with its own owner and change approval. Never use the production
database or filesystem as the drill target.

## Inputs and preconditions

- Application and data set, data classification, owner, and restore objective
  (RPO and RTO) agreed with the business.
- Backup repository, snapshot IDs, encryption keys, retention, and last
  successful backup timestamps.
- An isolated target: separate VM, namespace, network, storage snapshot, or
  approved sandbox. It must not share production credentials or write paths.
- Restore runbook, application startup steps, test data set, and smoke-test
  command.
- Named operator, window, approval, and a cleanup plan for the restored data.
- `scripts/containers/capacity_quota_gate.py` if provisioning a Kubernetes target; use
  only after namespace/quota approval.

Do not copy sensitive data to a laptop or public location. Restrict access to
the drill target and record who can see the restored data.

## Procedure

1. **Set the test's pass/fail criteria.** Record the data set/namespace, the
   point in time to restore, the allowed RPO (time since last backup) and
   RTO (time to usable service), and the application smoke test that proves
   it works. State explicitly what will be tested and what is out of scope.

2. **Verify the backup exists and is usable as an input.** Check the backup
   catalog, size, checksum, timestamp, encryption key availability, and
   retention. Confirm the backup covers the application and its dependencies,
   not only one disk. Do not begin by restoring the newest or oldest backup
   without knowing why that point was chosen.

3. **Prepare the isolated target.** Create the fresh target, network, and
   credentials with owner approval. Confirm it cannot reach production
   writes and that production cannot accidentally write to it. Record its
   resource quota and storage capacity. If provisioning the target, use an
   approved request rather than shrinking production headroom.

4. **Start the clock and restore.** Begin the RTO timer at the first restore
   action. Follow the documented restore procedure; do not invent a faster
   one mid-drill. Record every command, duration, error, and manual step.
   If the restore requires a key or credential not documented, that is a
   finding, not an excuse to ask for production access casually.

5. **Prove integrity before starting the application.** Compare file
   checksums or database consistency/row counts where appropriate. Check
   ownership, permissions, and application schema/version compatibility.
   Restore logs showing zero errors can coexist with silently truncated data;
   validate a known record or total.

6. **Run the application-level smoke test.** Configure a disposable
   application instance to read the restored data, with test credentials.
   Exercise the real read path and at least one write/transaction path in
   the sandbox. Confirm the health check, a representative user query, and
   any background processing or migration state. Record the time when the
   service became usable.

7. **Measure and compare.** Record actual RPO (age of newest recoverable
   data at the chosen point) and actual RTO (start to usable). Compare them
   with the agreed targets. Any backup failure, missing key, manual
   dependency, or unmeasured value is a finding with an owner and date.

8. **Clean up and improve the runbook.** Destroy the isolated target and its
   restored data according to the retention policy; record who did it.
   Update the runbook with exact commands, expected outputs, timings, and
   prerequisites. Schedule the next drill. Do not leave an unowned restored
   production copy running.

## Verification

The drill passes when the restore to an isolated target completes, integrity
and application smoke tests pass, the restored data is usable at the
documented point in time, actual RTO/RPO are recorded against targets, and
the isolated copy is cleaned up. A successful backup job status is not a
restore result.

## Failure handling

- **The backup is missing, corrupt, or cannot be decrypted:** stop, preserve
  the error evidence, and open a backup remediation action. Do not delete the
  only copy.
- **Restore exceeds the window:** continue only if the owner allows; record
  the overrun and the bottleneck. Do not silently truncate data to fit.
- **The app cannot start against the restored data:** record the error and
  schema/version mismatch; do not change production to make the test pass.
- **The target is not really isolated:** stop immediately and destroy the
  test access. Treat the exposure as a security incident.
- **Cleanup fails:** record the leftover data and owner; do not leave a
  forgotten copy. Do not call the drill complete until its disposition is
  documented.

## Output

Provide:

1. Application, data set, owner, window, backup/snapshot ID, and backup age.
2. Isolated target identity and proof it cannot touch production.
3. Restore commands/steps, timings, errors, integrity checks, and smoke test.
4. Measured RTO/RPO versus targets and the drill pass/fail.
5. Runbook changes, unresolved findings with owner/date, cleanup evidence,
   and next drill date.
