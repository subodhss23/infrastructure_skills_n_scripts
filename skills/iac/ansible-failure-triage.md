---
name: ansible-failure-triage
description: Diagnose a failed Ansible task or unreachable host without blindly rerunning the playbook. Use when a run ends with failed/unreachable hosts, variable precedence surprises, missing handlers, or an idempotence failure.
compatibility: Ansible on a Linux controller with the playbook, inventory, and run output. Requires read access to the affected host and non-secret variable information.
---

# Ansible Failure Triage

The useful first question is: which host failed, at which task, and is this a
connection problem, a task error, or a variable/template problem? Capture that
evidence before rerunning. A blind rerun can widen a partial change or hide
the failing task.

## Use when / do not use when

Use after `ansible-playbook` reports failed or unreachable hosts, when a task
succeeds once then fails on repeat, or when a handler did not run as expected.

Do not use to design a first rollout (use `ansible-change-safety`) or to hide
failures with `ignore_errors`. If credentials or a vault value may have
leaked, use `credential-exposure-response`.

## Inputs and preconditions

- Exact command, exit code, play recap, failing task name/line, host, and
  timestamps.
- Commit, inventory, variables file, collection versions, and the last known
  successful run.
- Read access to target host logs and an approved connection path.
- The change ticket/owner and any change already applied. Never print vault
  variables or full `-vvv` output containing secrets.

## Procedure

1. **Record the failure boundary.** Capture the play recap (`changed`,
   `failed`, `unreachable`), task, host, module, and error text. Note the
   last successful task and whether this is syntax, connection, privilege, or
   task failure. Check the controller's exit code and `--limit` used.

2. **Separate unreachable from failed.** For `UNREACHABLE!`, test connection
   with `ansible <host> -i <inv> -m ping` and check SSH, DNS, firewall, user,
   privilege escalation, and credentials. A transient network failure is
   not proof the playbook is safe.

3. **Reproduce narrowly and read-only.** Target only the affected host with
   `--limit <host>`, a relevant tag, and `--check --diff` where supported.
   Use `ansible-playbook --list-tasks`/`--list-tags` to confirm selection.
   Do not use `--start-at-task` blindly; earlier tasks/facts may be needed.

4. **Check variable precedence and inventory.** Use
   `ansible-inventory --host <host>` and the playbook's group/host vars,
   `-e` extra vars, and vault sources. Check `--limit`, tags, `when`, loops,
   `become`, Python interpreter, and collection version. Record the winning
   value's source without printing secrets.

5. **Trace partial changes and idempotence.** Determine what the failing task
   did before returning non-zero and whether handlers ran. Run a safe
   second check/re-run on the narrowed host to see whether the task is
   non-idempotent. Inspect service logs with the service owner where needed.

6. **Fix or roll back one cause.** Fix the playbook/template/variable with a
   diff and re-run syntax/check mode. If a partial production change must be
   reverted, use the recorded backup/config and owner approval. Do not make
   multiple unrelated edits to chase the error.

7. **Verify the corrected run.** Canary again, compare recap counters, run
   the real health check, and confirm a second safe run is idempotent.
   Confirm handlers ran where required and no unreachable host is silently
   omitted.

8. **Close the loop.** Record root cause, fix, affected hosts, tasks rerun,
   rollback/verification evidence, and any inventory/skill/template update.
   A broad timeout or a messy `-vvv` log is not a root cause until the failed
   boundary is identified.

## Verification

Triage is complete when the failing host/task is explained, a narrowly
targeted corrected run passes its real health check, repeat execution is
idempotent, handlers behave as intended, and no unreachable host was dropped
from the intended target set. Any ignored error remains an open gap.

## Failure handling

- **Connection/auth failure persists:** stop retries after confirming the
  network and credentials with the host owner. Do not disable host-key
  checking or resend secrets in plain text.
- **Task never becomes idempotent:** stop the rollout, capture that result,
  and fix or replace the module. Do not add `changed_when: false`.
- **A handler failed or never ran:** stop and inspect handler notification and
  service state. Manually restarting it is a separate approved action.
- **A partial change breaks a service:** restore from backup with the owner,
  then verify from outside before continuing.
- **The log contains a secret:** do not paste it; delete the exposed copy and
  follow `credential-exposure-response`.

## Output

Provide:

1. Command, commit, inventory/limit, host, task, module, exit code, and error.
2. Connection versus task classification and narrowed reproduction.
3. Variable/state/handler evidence; partial changes and rollback decision.
4. Fix, canary result, health check, idempotence result, and remaining gap.
