---
name: backup-repository-health
description: Review the health and resilience of a backup repository before relying on it. Use for repository integrity checks, encryption keys, immutability, retention, outages, capacity, and offsite copies; does not run a restore drill.
compatibility: Any backup platform (restic, borg, native snapshots, cloud or vendor backup). Read-only review access plus the platform's documented check commands.
---

# Backup Repository Health

A recent successful backup job is not enough. Confirm the repository is
readable, its encryption keys are recoverable, its retention and immutability
policies are real, and there is a copy that survives the failure domain. This
is the repository check before the application-level
[`backup-restore-drill.md`](backup-restore-drill.md).

## Use when / do not use when

Use for periodic repository health review, before relying on a backup for a
migration, after a failed or missed backup, or when keys, retention, or
capacity may have changed.

Do not use as a restore test — run `backup-restore-drill` for an isolated
application restore. Do not prune, delete, change retention, or rotate keys
from this procedure without the backup owner's approval.

## Inputs and preconditions

- Backup platform/repository URL, owner, stores, schedules, and the
  applications/data sets covered.
- The last successful/failed job reports, checks or scrub history, and
  repository capacity.
- Encryption key storage and recovery/escrow procedure; who can access it.
- Retention, immutability/object-lock, replication, and restore-drill policy.
- Read-only credentials and the platform's native check/verify command.
- The restore-drill evidence ledger and
  `scripts/backup/restore_evidence_coverage.py` for coverage evidence.

Never print repository encryption keys, cloud credentials, or decrypted
data. Use the platform's metadata lists, not a recovery shell.

## Procedure

1. **Define coverage and owners.** List every in-scope service/data set,
   its backup owner, RPO/RTO, backup schedule, and restore runbook. Compare
   with the service catalog; mark services with no backup record as gaps.
   For tier-1/2 coverage run `python3
   scripts/backup/restore_evidence_coverage.py --catalog <services> --evidence
   <restore-ledger>`; it validates recent passing restore evidence.

2. **Verify recent jobs and repository accessibility.** Check the last
   successful backup, start/end time, exit status, uploaded bytes, and
   duration against the schedule. A "success" with zero bytes or a skipped
   path is a failure. Confirm the repository can be listed/read without
   exposing secrets, and record the repository snapshot count and last
   verification time.

3. **Run the platform's integrity check when safe.** Use read-only or
   documented non-destructive verification (`restic check --read-data` is
   expensive; schedule it with the backup owner; for other platforms use the
   equivalent check). Record what data blocks were verified versus only
   metadata. A check that has never run or never completed is a gap, not a
   pass.

4. **Verify key recoverability, not just presence.** Confirm the encryption
   key/credential for each repository is in the approved secret store, has a
   tested recovery owner and access path, and is available if the primary
   host is lost. Do not copy the key into the ticket. Record the key
   reference/version, not its value.

5. **Confirm retention and immutability are enforced.** Compare policy with
   configuration: how many daily/weekly/monthly copies, deletion grace, lock
   mode, legal hold, and who can prune. Verify the repository/account policy
   (where the platform exposes it) prevents the credentials in use from
   deleting recent backups during a compromise. A README promise is not
   immutability.

6. **Check failure-domain copies and capacity.** Record whether the backup
   is off-host/offsite/air-gapped, the replication lag, and the
   provider account separation. Compare repository growth to free capacity
   and projected days remaining; a full repository can silently stop backups.
   Record the capacity threshold and alert owner.

7. **Join with restore evidence.** Confirm every tier-1/2 service has a
   recent passing application-level restore drill and the evidence link.
   Corroborate the latest drill against the current backup generation; an
   old restore test does not prove a newly changed backup format is usable.
   Add a follow-up drill if policy requires one.

8. **Classify and assign findings.** For each failed check record severity,
   affected data set, owner, due date, and the next action. Missing keys,
   failed integrity checks, unprotected recent backups, and a full
   repository are urgent. Schedule remediation only with the backup owner;
   recheck after the fix.

## Verification

The repository is healthy when every in-scope data set has a recent
successful backup, repository integrity verification has passed for the
period, keys can be recovered by an authorized owner, retention/immutability
is enforced, offsite/capacity headroom exists, and recent restore evidence
passes for each tier-1/2 service. Any unverified or stale item is a risk gap.

## Failure handling

- **Repository check fails:** stop pruning/deletion, preserve evidence, and
  escalate to the backup owner. Do not overwrite the repository with a
  "clean" one.
- **Encryption key is missing or stored only on the primary host:** treat it
  as a restore failure blocker; escalate to the owner and key custodian.
- **Backups have stopped or capacity is nearly full:** notify the owner,
  record the last recoverable point, and add emergency capacity only with
  approval.
- **No immutability or offsite copy exists:** report the risk; do not claim
  ransomware protection. Propose the smallest platform-supported control.
- **Restore evidence is stale:** do not accept "the backup job is green" as
  proof; schedule and complete the restore drill.

## Output

Provide:

1. Repositorys/data sets, owners, schedule, RPO/RTO, and last successful backup.
2. Integrity/check result, key recovery reference, immutability/retention
   evidence, offsite copy and capacity.
3. Restore-evidence coverage and gaps.
4. Findings with severity/owner/due date, actions taken, and next checks.
