---
name: oncall-shift-handoff
description: Prepare a concise, evidence-backed on-call shift handoff. Use at shift start/end or before going offline to hand off active incidents, in-flight changes, expiring exceptions, restore gaps, coverage, and next checks.
compatibility: Requires access to incident, change, catalog, on-call, vulnerability, and evidence exports. Read-only; never changes paging, incidents, trackers, or schedules.
---

# On-Call Shift Handoff

A handoff is a transfer of ownership, not a chat summary. Name the active
risks, who owns each action, the next check time, and what the incoming person
must not touch. Unknown is not green.

## Use when / do not use when

Use at shift start/end, before planned out-of-office, or when paging
responsibility changes.

Do not use as an incident postmortem (`post-incident-review`) or to close
incidents. Do not copy secrets, customer data, or raw incident dumps into the
handoff.

## Inputs and preconditions

- Team/service scope, UTC shift window, outgoing/incoming names, and escalation
  path.
- Incident/alert queue, change calendar, service catalog, on-call rotation
  export, vulnerability exceptions, restore evidence, postmortem action
  tracker, and upcoming maintenance/certificate dates.
- Access to the export paths and the repository helper scripts.
- The previous handoff and open workarounds, with owners and expiry times.

## Procedure

1. **Set a clear boundary.** Record UTC start/end, team/services in scope,
   outgoing/incoming owners, and channels. Include the incident commander and
   escalation contacts for active incidents.

2. **List active incidents and noisy alerts.** For each: ID, severity, start
   time, customer impact, current state, next update time, commander, and next
   action. Include acknowledged/silenced alerts with expiry and owner; a
   silence without expiry is a finding. Do not claim resolved without evidence.

3. **Summarize changes in flight.** For each change: ticket, owner, target,
   window, verification state, rollback, and next checkpoint. Include changes
   completed since the last shift and maintenance scheduled before the next
   handoff. Mark halted or unknown states explicitly.

4. **Check expiring risks.** Use the repository helpers with the current
   date/window:

   ```bash
   python3 scripts/security/vuln_exception_ledger.py --ledger <ledger> --today <YYYY-MM-DD> --json
   python3 scripts/backup/restore_evidence_coverage.py --catalog <catalog-dir> --evidence <evidence.json> --today <YYYY-MM-DD> --json
   python3 scripts/governance/postmortem_action_check.py --actions <actions.json> --today <YYYY-MM-DD> --json
   python3 scripts/governance/oncall_coverage_check.py --catalog <catalog-dir> --rotations <rotations.json> --days 7 --json
   ```

   Treat exit 1 as findings to hand off, not as a tool failure. Also include
   upcoming certificate/credential expiry, pending access requests, and
   unresolved backup/restore gaps from their owner systems.

5. **List known degraded services and workarounds.** State the service,
   symptom, mitigation, who applied it, expiry/review time, and what would
   make it unsafe. Separate verified facts from hypotheses. Include planned
   reboots/upgrades and any open vendor cases.

6. **Set the next-check schedule.** For every open item record an owner and a
   concrete next check time (UTC) or trigger. Highlight the top 3 risks if the
   shift goes quiet. Include pending decisions and the approver.

7. **Verify the handoff.** Incoming owner acknowledges the scope, active
   incidents, top risks, next checks, and escalation path. Confirm links and
   exports are accessible to the incoming owner. Remove credentials and
   private data from the note.

8. **Hand off and record.** Post the note in the team's standard place, link
   it in the incident/change records, and record the handoff time. If an item
   cannot be populated, mark it "unknown — <owner> by <time>" and assign a
   follow-up rather than leaving it blank.

## Verification

The handoff is complete when the incoming owner acknowledges every active
incident and top risk, each has an owner and next check time, changes in
flight have rollback/verification state, helper findings are included, and no
secret or unowned unknown is hidden. A shared note with no acknowledgment is
not a completed handoff.

## Failure handling

- **Required export is unavailable:** hand off the gap with the owner and next
  check time. Do not write "no issues found".
- **Conflicting incident state:** use the incident commander as the authority
  and record both sources until reconciled.
- **An in-flight change has no rollback owner:** flag it as a blocker and
  escalate before the outgoing owner leaves.
- **Paging coverage is missing:** escalate immediately to the coverage owner;
  do not accept the shift as covered.
- **The note contains a secret:** remove it, notify the security owner, and
  rotate if exposure is confirmed via `credential-exposure-response`.

## Output

Use this order in the handoff:

1. Shift window, scope, incoming/outgoing owners, escalation path.
2. Active incidents/alerts: ID, impact, state, owner, next update.
3. Changes in flight: ticket, owner, window, verification, rollback, checkpoint.
4. Expiring risks and open gaps: finding, owner, due/expiry, next action.
5. Top risks, next-check schedule (UTC), pending decisions, and acknowledgments.
