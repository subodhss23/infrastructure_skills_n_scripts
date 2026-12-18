---
name: runbook-from-incident
description: Turn a resolved incident into a tested, maintainable runbook. Use after an incident or near miss when the response should be repeatable; covers trigger, owner, prerequisites, exact commands and expected output, decision points, stop conditions, rollback, and last-tested date.
compatibility: Any operational process. Requires the incident timeline, responder review, test environment or approved dry-run, and a second engineer to test the document.
---

# Runbook from an Incident

A runbook is a verified procedure, not a transcript. Use the incident to
identify the trigger and the steps that actually helped, remove the dead
ends, and write commands a tired engineer can follow at 03:00. Have someone
else execute it against a test host or read-only data before relying on it.

## Use when / do not use when

Use after a resolved incident or near miss when the fix should be repeatable,
or when an existing runbook was wrong or unusable during an incident.

Do not use to assign blame or as the incident report. Do not publish a
runbook whose mutating steps were never tested or whose owner is absent.
Do not copy secrets or customer data from the incident into the document.

## Inputs and preconditions

- Incident ID, timeline, logs, actions taken, outcomes, and the incident
  owner; the final post-incident review if available.
- Service/component, detection signal, known failure signatures, and
  expected healthy state.
- Access prerequisites, roles, and approval path; console or emergency
  access if needed.
- A safe test host/environment or a read-only incident replay for validating
  commands.
- A second engineer who did not write the runbook and can dry-run it.
- The document location and an owner/review date.

## Procedure

1. **Choose one narrow failure pattern.** Write the trigger as an observable
   signal: alert name, error text, `systemctl` state, or user symptom with
   context. State what the runbook is not for. Split unrelated incident
   branches into separate runbooks rather than one giant procedure.

2. **State ownership, prerequisites, and safe limits.** Name the service
   owner, on-call escalation, required access/roles, tools and versions,
   maintenance window, and approvals. State the blast radius and when to
   stop for a different skill. Include an explicit "do not use if..." line
   for ambiguous or destructive cases.

3. **Write verification before commands.** State the observable healthy
   condition and the baseline commands that confirm it. The reader must
   know how to tell a false positive from a real recovery. Never use "the
   command exited 0" as the only success test.

4. **Write exact, copyable steps with expected output.** Use numbered steps,
   absolute paths, placeholders in angle brackets, and commands that do not
   depend on unstated shell state. For each command include the expected
   result/field to inspect and what a mismatch means. Avoid hidden tabs,
   prompts, `cd` assumptions, and unexpanded wildcards. Put risky changes in
   separate sections with explicit approval gates.

5. **Add decision points and stop conditions.** Use a small table for
   branches (for example "pod Pending" vs "Running but unhealthy"). Define
   when to escalate, when to gather more evidence, and when to replay a
   rollback. Do not tell the reader to retry an uncertain mutation. If a
   required check fails, the runbook must stop.

6. **Document rollback and next verification.** For every mutation, include
   the exact rollback command or link, the state it assumes, and its
   owner/approval. After rollback, verify the original baseline. Record
   known irreversible steps and require extra approval for them.

7. **Dry-run with a second engineer.** They should execute the document on a
   test target or read-only path without verbal help from the author. Note
   every unclear instruction, missing permission, wrong output, and
   undocumented assumption. For mutating steps, use an approved sandbox;
   never test destructive commands in production. Fix the document and
   re-test if a step changes.

8. **Publish, link, and maintain.** Put the runbook in the known location,
   link it from the alert/monitoring source and the service catalog, and
   record the owner, reviewer, version, and last-tested date. Add it to the
   review calendar and update it after any architecture, tool, or incident
   change. Mark an untested runbook clearly until the dry-run is complete.

## Verification

The runbook is ready when the trigger and healthy state are observable, all
commands have expected output and required access, branch decisions and stop
conditions are explicit, every mutation has rollback and approval, and a
second engineer successfully followed it on an approved test/read-only path.
The document records its owner, version, and last-tested date.

## Failure handling

- **The runbook cannot reproduce the fix in a dry-run:** do not publish it as
  tested. Identify the missing precondition, fix the steps, and re-test.
- **The incident has more than one branch:** split the runbook or add an
  explicit decision table; do not hide ambiguity in "troubleshoot as needed".
- **A command would be destructive in production:** mark it as an approval
  gate with rollback and a test target. Do not embed an unguarded `rm` or
  restart by reflex.
- **Secrets/customer data are in the incident logs:** redact before publishing;
  reference the source, not the value.
- **The runbook was wrong during an incident:** record the gap in the
  post-incident review and revise the runbook; do not leave a known-bad
  instruction published.

## Output

Provide:

1. Runbook path/title, owner, version, linked incident, and last-tested date.
2. Trigger and healthy verification; prerequisites and approvals.
3. Numbered steps, expected outputs, branching table, stop/escalation rules.
4. Rollback and verification steps for each mutation.
5. Dry-run record, remaining gaps, next review date, and approver.
