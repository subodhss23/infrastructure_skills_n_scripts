---
name: ansible-change-safety
description: Apply Ansible changes to infrastructure with a syntax check, check mode, diff, canary limit, and controlled serial rollout. Use when changing a playbook or role, before a production run, or when a task is not idempotent.
compatibility: Ansible on a Linux controller with inventory access, vault/credential handling, and target hosts. RHEL 10 is the reference target platform.
---

# Ansible Change Safety

Ansible can change many hosts before you see the first error. Prove the target
list and the planned diff on a small canary, use serial and failure thresholds,
and keep a rollback path. Check mode is evidence only where the module supports
it; an unsupported check result is not proof that production is safe.

## Use when / do not use when

Use before a playbook or role change reaches production, when reviewing a
new task/template, or when a rerun changes hosts unexpectedly.

Do not use for an ad-hoc credential rotation (use the relevant security
skill) or for a host that is already failing because of a task
(use `ansible-failure-triage`). No rule here replaces owner approval.

## Inputs and preconditions

- Repository commit, playbook, role, inventory/environment, and target host
  group or limit.
- Controller Ansible version, installed collections (`ansible-galaxy
  collection list`), and the role's supported OS matrix.
- The change ticket, owner, maintenance window, and approval authority.
- Credential/vault access through the normal protected mechanism; never
  print a password or vault value.
- A backup or snapshot and a tested way back for changes to configuration,
  data, or services.

## Procedure

1. **Pin context.** Record `ansible --version`, commit, inventory source,
   playbook path, and a dry discovery of target hosts
   (`ansible-inventory --graph`). Confirm the inventory belongs to the
   intended environment and not production for a test. Verify collections
   are pinned in `requirements.yml` where the repo uses it.

2. **Validate syntax and static checks.** Run
   `ansible-playbook --syntax-check -i <inventory> <playbook>`.
   Run the repo's lint/test checks and review the diff. Check that `become`
   is scoped to tasks that need it and that credentials come from a supported
   vault/secret source, not task arguments.

3. **Run check mode and diff on a canary.** Use `--check --diff` against one
   low-risk host: `ansible-playbook -i <inv> <playbook> --check --diff
   --limit <canary>`. Read every changed file/service. Some modules do not
   support check mode or ignore it; record that as an evidence gap. Do not
   assume a clean check means the real run is safe.

4. **Review the execution boundary.** Check `serial`, `max_fail_percentage`,
   `any_errors_fatal`, `ignore_errors`, tags, handlers, and delegate_to.
   Confirm the play cannot silently skip failures or restart a fleet at once.
   For multi-host changes, start with one canary then a small serial batch.
   Verify rollback data exists before the first mutation.

5. **Run the canary for real, then pause.** Use an explicit `--limit` and the
   approved check/run flags. Observe changed/failed/unreachable counts, service
   health, and logs on the canary. Re-run once to test idempotence: a correct
   change should show no unintended changes. Stop if a handler was missed or
   facts are stale.

6. **Continue in controlled batches.** Raise the limit only after canary
   success and owner acceptance. Use `serial`/rollout controls rather than an
   all-host rerun. Keep the change window, an operator watching, and a
   documented halt button. Do not add `--force-handlers` or ignore a failure
   just to finish.

7. **Verify from outside and inside.** Check the service's real health
   endpoint, expected config/diff, logs, mounts, and owner acceptance checks.
   Run the role a second time where safe and confirm no unexpected changed
   tasks. Compare controller output and recorded host state before/after.

8. **Record the result and update the runbook.** Record commit, playbook,
   inventory/limit, check-mode limits, canary result, batches, changed/failed
   hosts, and rollback location. If a task required ignore_errors or a manual
   cleanup, document why and fix the role before the next run.

## Verification

The rollout is complete when canary and remaining targets pass real health
checks, the second run is idempotent for the changed tasks, no unexpected
handlers/failures were skipped, and rollback evidence is still available.
An Ansible run with zero failed hosts is not sufficient by itself.

## Failure handling

- **Syntax check or lint fails:** do not run the playbook. Fix the error and
  repeat the check.
- **Canary changes more than the plan:** stop the rollout. Inspect the diff,
  inventory, and variable precedence; restore the canary from the recorded
  backup with approval.
- **A host is unreachable:** record the host and error, do not silently
  remove it from the inventory, and check facts/credentials/network. Retry
  only the safe, bounded operation.
- **A handler or service check fails:** stop, inspect the task result and
  logs, and roll back that batch. Do not mark the run successful because
  other hosts passed.
- **Check mode is unsupported:** record the gap and use a controlled canary
  real run; do not treat `--check` as proof.

## Output

Provide:

1. Commit, playbook, inventory, target limit, Ansible version, owner/window.
2. Syntax/lint and check-mode results with unsupported-check gaps.
3. Canary and rollout batches, changed/failed/unreachable counts.
4. Health and idempotence verification, rollback location, and next action.
