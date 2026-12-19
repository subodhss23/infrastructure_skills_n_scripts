---
name: terraform-state-recovery
description: Diagnose Terraform or OpenTofu state lock, missing-object, and address-mismatch problems safely. Use before any state import, move, remove, or lock-unlock action; requires owner approval, a state backup, and a reviewable plan.
compatibility: Terraform or OpenTofu with a remote state backend and access to its locking mechanism. Requires backend read/write permissions and state ownership.
---

# Terraform State Recovery

State is production data. A lock blocks concurrent mutation for a reason, and
a state change can orphan or destroy real resources. Diagnose first, take a
protected backup, and prefer a reviewed code change or import over manual
state editing.

## Use when / do not use when

Use for a state lock conflict, a resource missing from plan due to address
mismatch, a state drift investigation, or a proposed `import`, `state mv`, or
`state rm`.

Do not use for a normal plan review (`terraform-change-review`) or as a
generic backend migration. Never hand-edit state JSON, force-unlock by guess,
or use `state rm` to make a failed plan disappear.

## Inputs and preconditions

- Module/stack path, environment, backend type, state key, workspace, and
  Terraform/OpenTofu version.
- State owner, change ticket, approval authority, and maintenance window.
- Recent runs/CI jobs and their lock IDs; backend access for backup/inspection.
- A current state backup in an access-controlled location and a tested
  recovery method. State contains secrets: do not print or paste it.
- The intended resource address and the actual resource ID/provider from a
  read-only console or API lookup.

## Procedure

1. **Freeze and identify the context.** Stop other applies for the stack.
   Record module, workspace, backend and account. Check CI/automation for an
   active run before treating a lock as stale. Compare Terraform/OpenTofu
   versions; state format compatibility matters.

2. **Diagnose the lock.** Inspect the backend's lock record (lock ID, owner,
   hostname, timestamp) using the provider's read-only mechanism. Contact the
   owner if the lock is recent. Only after confirming no apply is running,
   use `terraform force-unlock <lock-id>` with explicit owner approval; record
   the lock ID and reason. Never delete a lock row directly.

3. **Take a protected state backup and minimal inspection.** Read state with
   the normal backend process (`terraform state pull` or provider backup), save
   it to an access-controlled file with restrictive permissions, and record
   its checksum. Do not display it. Use `terraform state list` to inspect
   addresses; use `terraform state show <address>` only where secret exposure
   is controlled.

4. **Classify the mismatch.** Confirm whether the resource really exists
   (provider read-only lookup), whether it has drifted, whether the code
   address changed, or whether the state reference was lost. Record the
   evidence before deciding which operation is appropriate.

5. **Prefer a code-level correction.** If the resource was renamed in
   configuration, a reviewed `moved {}` block is usually safer than manual
   `terraform state mv`. If it was created outside Terraform, inspect its
   configuration and import it only after a plan shows the intended adoption.
   Do not import a resource with the wrong provider/account into an unrelated
   stack.

6. **Use state commands only with explicit approval and a backup.** Each
   `terraform state mv`, `rm`, or `import` changes the state of record. Plan
   the exact source/destination address and expected plan diff. Run it from
   the correct workspace, with the same version and backend, then immediately
   run a fresh plan. Keep the backup until the change is accepted.

7. **Verify with a reviewed plan and real resources.** Confirm the plan no
   longer wants to destroy or recreate the resource unintentionally and the
   state list contains the intended address. Check the live resource and its
   owner's health test. If importing, confirm only the intended resource was
   adopted and no unrelated attribute change is pending.

8. **Close with evidence.** Record lock/diagnosis, backup location and
   checksum, commands, approver, before/after state addresses, and the fresh
   plan result. Treat any unexplained destroy/create as unresolved and stop.

## Verification

Recovery is complete when the intended state addresses are present, a fresh
plan shows no unexplained destroy/recreate, the real resource remains
healthy, the lock is held/released appropriately, and the protected backup is
available. A command exit status alone does not prove state ownership.

## Failure handling

- **Lock owner is active or unknown:** do not force-unlock. Wait, contact the
  owner, and record the lock details. An unknown state is not stale state.
- **Backend read fails:** stop and escalate to the backend owner. Do not try
  a second workspace or unauthenticated copy.
- **Import or move produces a replacement plan:** stop and restore from the
  backup with approval. Do not apply through the surprise.
- **A resource is already missing from state:** do not create a duplicate or
  blindly remove it from the cloud. Confirm its real ID and owner, then use
  import or the provider's documented recovery path.
- **Secrets leaked from a state dump:** delete the exposed copy, notify the
  security owner, and follow `credential-exposure-response`; state contains
  sensitive values.

## Output

Provide:

1. Stack, workspace/backend, version, owner, lock diagnosis, and approval.
2. Backup location/checksum and evidence (never the state contents).
3. Exact address issue and selected correction; commands with before/after.
4. Fresh plan result, real-resource verification, remaining risk, and next review.
