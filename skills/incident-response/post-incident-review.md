---
name: post-incident-review
description: Run a blameless post-incident review with an evidence-based timeline, contributing factors, and owned follow-up actions. Use after a resolved incident, a near miss, or when an incident report needs an action plan and verification.
compatibility: Any incident process. Requires incident records, logs, participants, and an action tracker; no special tooling is required.
---

# Post-Incident Review

The review explains how the system and the team behaved, not who to blame.
Start from evidence, separate what happened from why it happened, and leave
with a small set of owned, dated actions that will be verified. "Human
error" is where the analysis starts, not where it ends.

## Use when / do not use when

Use after a resolved incident, a serious near miss, or when an incident
report needs a review and follow-up.

Do not use while the incident is still active; use `service-incident-triage`
for response. Do not use it to determine discipline or legal fault. Those
are separate processes and must not shape the blameless timeline.

## Inputs and preconditions

- Incident ID, severity, impact, start/detection/mitigation/resolution times,
  and incident owner.
- Alert history, logs/metrics, deploy/change records, chat/ticket timeline,
  and responder notes.
- Participants and a facilitator; an action tracker with owner fields.
- The previous review/action status for recurring incidents.
- A publication and data-redaction policy; do not include secrets or
  personal data unnecessarily.

## Procedure

1. **Set the ground rules and the question.** Schedule promptly but after
   the immediate response is over. State the review is blameless: it seeks
   system conditions, not personal fault. Set the scope (one service, region,
   or incident) and the evidence cutoff. Include the people closest to the
   work; do not force individual defensive accounts.

2. **Build the evidence timeline.** For each event record time, source,
   observation, and confidence: detection, escalation, diagnosis, mitigation,
   recovery. Quote facts from logs, alerts, and chat; mark uncertain entries.
   Include what the responder saw at the time, not what is known now.
   Identify detection delay, wrong hypotheses, and missing signals explicitly.

3. **Describe impact and response.** Quantify user impact, duration, data
   or financial exposure, and affected regions/services. Record what went
   well: a control that worked, a useful alert, a clear rollback. Identify
   response gaps: late detection, unclear ownership, missing runbook,
   blocked access, poor communication, or slow escalation.

4. **Find contributing factors.** Move past "human error" by asking what
   made the action possible or seem reasonable: interface design, time
   pressure, incomplete data, missing guardrail, change process, ownership
   ambiguity, capacity, or monitoring gap. Use a simple factor analysis or
   causal chain. Name system causes with evidence; avoid unsupported
   speculation.

5. **Turn causes into prioritized actions.** Each action needs an owner, due
   date, ticket, priority, and verification/definition of done. Prefer
   hazard removal and preventive controls; include detection,
   response, communication, and documentation needs where they are
   contributing gaps. Separate essential actions from nice-to-have ideas.
   Do not accept "be more careful" or "add monitoring" without a measurable
   criterion.

6. **Review the review.** Check that the timeline is consistent, key
   participants agree with the facts, affected customers/owners have seen
   the impact description, and sensitive data is redacted. Publish within the
   team's incident policy. Link the timeline and actions rather than
   duplicating long logs.

7. **Verify action completion.** For each action, confirm the change is
   merged/deployed and the test, metric, or drill demonstrates the intended
   result. Check the next incident or alert to see whether the signal works.
   Close the action only with evidence; record deviations and new gaps.

8. **Track recurrence and learning.** If the same failure recurs, reopen the
   review or link the prior action and explain why it did not work. Share the
   short learning summary, not raw sensitive data. Set a follow-up review
   date for open actions and update the runbook/monitoring as appropriate.

## Verification

The review is complete when the timeline is evidence-linked, impact and
detection/response gaps are stated, contributing factors go beyond personal
error, every action has an owner/date/verification, and the actions are
tracked to completion. A report with no owner or due date is not an action
plan.

## Failure handling

- **Missing timeline or logs:** record the evidence gap, state which
  conclusions cannot be supported, and open an action to fix logging or the
  record. Do not invent missing times.
- **The discussion turns to blame or discipline:** redirect to the system
  conditions and stop that line of questioning; escalate if it continues.
- **Actions are vague or duplicated:** rewrite them with a measurable result
  and deduplicate against existing work; assign one accountable owner.
- **The same incident recurs:** flag the prior action as ineffective and
  investigate why; do not write another identical action without changes.
- **Legal or privacy restrictions apply:** follow the legal/privacy owner's
  direction before storing or sharing the report.

## Output

Provide:

1. Incident summary, severity, impact, duration, and key timestamps.
2. Evidence-linked timeline with detection, response, mitigation, and
   recovery.
3. What went well; contributing factors; detection/response gaps.
4. Action table: action, owner, due date, ticket, verification, status.
5. Residual issues, recurrence links, publication/redaction decision, and
   follow-up date.
