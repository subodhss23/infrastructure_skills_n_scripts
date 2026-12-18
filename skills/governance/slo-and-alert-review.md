---
name: slo-and-alert-review
description: Review a service's SLI, SLO, error budget, burn-rate alerts, routing, and runbook. Use before launch or during alert-quality reviews, or when pages are noisy, missing, or not tied to a user-facing symptom.
compatibility: Any metrics/alerting stack, typically Prometheus with Alertmanager. Promtool and amtool checks are optional when installed.
---

# SLO and Alert Review

An SLO measures the user's experience; an alert must demand an action. If a
paging alert has no owner, no runbook, or no user impact, fix the alert
rather than adding another dashboard. Every tier-1 service needs a measured
SLI and a policy for spending its error budget.

## Use when / do not use when

Use before a service launches, when reviewing alert volume or an incident
that was detected late, or when an SLO target or error-budget policy is
proposed.

Do not use to explain one slow request (use performance triage) or to page
someone about a direct cause while the user-facing symptom is unmeasured.
Do not add alerts merely because a metric exists.

## Inputs and preconditions

- Service, user journey, and the accountable service owner.
- SLI query or event definition, success/total counts, data source, labels,
  exclusions, and measurement window.
- SLO target and compliance window; error-budget policy and its
  decision-maker.
- Alert rules, routing receivers, silence history, recent pages, and linked
  runbooks.
- Dashboard/metric retention and known data gaps.

Read-only until a rule or policy change is approved. Record the query and
time range behind every number so another reviewer can reproduce it.

## Procedure

1. **Name the user journey and SLI.** Define a good event and the total
   event set (for example, successful requests versus valid requests), the
   latency threshold, and the measurement window. Confirm the metric comes
   from the user's path, not only internal CPU. Check labels, missing data,
   retries, exclusions, and denominator errors. A query without a clear
   denominator is not an SLI.

2. **Validate the SLO and its data.** State the target (for example, 99.9%
   over 30 days), the window, and the current measured value or "no data".
   Confirm the target matches an accountable business decision, not a copied
   default. Check retention covers the window and a missing-data gap cannot
   be counted as success.

3. **Review the error-budget policy.** Record the budget value, how burn
   rate is calculated, who decides to pause releases or take remediation
   action, and where that decision is logged. An SLO with no consequence
   when the budget is exhausted is only a chart. Confirm the policy covers
   both fast consumption and slow erosion.

4. **Check that alerts are symptom-based and actionable.** For every paging
   alert inspect the expression, threshold, `for` duration, evaluation
   interval, labels, and description. Prefer multi-window burn-rate alerts
   over a single static threshold. Reject alerts that fire on normal noise,
   have no user impact, duplicate another page, or route to an unowned
   receiver. A page must tell the responder what to check and what action
   can follow.

5. **Review ownership, routing, and runbooks.** Confirm owner, receiver,
   escalation path, severity, and a current runbook link. Verify silence
   expiry and maintenance windows do not hide unknown faults. Check that
   tier-1 services and critical dependencies are covered by an SLI, not only
   by cause-based CPU alerts.

6. **Test rules without changing production.** If `promtool` or the
   alerting stack's rule test tool is installed, run the appropriate rule
   check or unit-test suite against recorded samples. Validate Alertmanager
   configuration with its native check when available. Otherwise replay a
   short known-good and known-bad query window and document the missing
   tool; do not route a synthetic page to a public channel.

7. **Decide and record.** Classify each alert as keep, tune, merge, retire,
   or add; include the user symptom, owner, runbook, query, and test
   evidence. For an SLO change, record the old and new target/policy, the
   approver, and how the budget will be monitored. Only apply approved rule
   or policy changes.

8. **Verify after rule changes.** Confirm the rule loads, a sample good
   period does not fire, and a sample bad period would fire per the designed
   threshold. Check the routed alert reaches the intended receiver with
   owner and runbook. Review paging volume after 24–72 hours and reopen any
   alert that is still not actionable.

## Verification

The review is complete when every paging alert has a user-facing symptom,
owner, runbook, routing, and passing rule test; every tier-1 service has a
measured SLI and SLO; the error-budget policy has a decision-maker and
action; and post-change tests show real good periods stay quiet while bad
periods page. Missing data must be visible, not treated as success.

## Failure handling

- **No user-facing SLI exists:** do not certify the alerts. Define the SLI
  with the service owner and record the coverage gap.
- **A paging alert fires without an action:** remove the page or route it to
  a ticket with an owner. Do not leave an unowned pager as a warning.
- **The SLO target cannot be justified:** record assumptions and escalate;
  do not choose a target to match current performance.
- **A rule test fails or a tool is unavailable:** do not deploy the rule;
  record the failed check or gap and test with recorded data.
- **After rollout, pages rise or the SLO worsens:** stop tuning on the fly,
  revert the rule to the last good version with approval, and investigate.

## Output

Provide:

1. Service, user journey, SLI query, SLO target/window, and measurement
   window evidence.
2. Error-budget policy, owner, and decision path.
3. Alert table: rule, symptom, threshold, `for`, routing, runbook, test
   result, decision.
4. Changes approved/applied, verification result, and paging volume.
5. Coverage gaps, missing data, follow-up owner, and next review date.
