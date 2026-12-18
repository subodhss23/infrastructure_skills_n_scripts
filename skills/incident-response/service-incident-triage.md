---
name: service-incident-triage
description: Run structured first-response triage for a down or degraded service and produce an evidence-based incident report. Use when an alert fires, users report an outage, a deployment fails, or someone asks why a service is unavailable.
compatibility: Linux and/or Kubernetes; Python 3.12+ for the repository helper scripts. RHEL 10 is the reference platform.
---

# Service Incident Triage

Use this for the first 15 minutes of a suspected service incident. The goal is
to establish impact, collect read-only evidence, and hand off one clear next
step. A service can be `active` and still be unhealthy, and a green dashboard
does not cancel a user report.

## Use when / do not use when

Use when an alert fires, health checks fail, a deployment breaks, or a user
reports a service that is unavailable, slow, or returning errors.

Do not use for a confirmed credential leak (use
`credential-exposure-response`), a suspected host compromise, a
post-incident blameless review, or a change that only affects a batch job.
Those are separate procedures with different evidence and escalation.

## Inputs and preconditions

Collect these from the alert or incident channel; do not block on missing
items. Write `unknown` and continue.

- Service or workload, environment, and the affected user journey.
- Time the symptom began, timezone, and what success looks like.
- Current severity, incident channel, and the accountable service owner.
- Recent changes: deploy, config, certificate, DNS, network, quota, or
  dependency.
- Access: read-only host or cluster access. Commands that need elevated
  access are marked `sudo`; do not elevate until the owner approves it.

Run commands from the repository root when using the `scripts/` helpers.
Before any action, tell the incident channel what you are about to inspect.

## Procedure

1. **Record the baseline.** Write the symptom, start time, service, and
   severity in the incident channel. State that the following is read-only
   until the owner approves a change. Ask if anyone has already restarted,
   rolled back, or changed something; record it even if unconfirmed.

2. **Check current state and health.** For systemd, run
   `systemctl status <service> --no-pager` and
   `systemctl show <service> -p ActiveState,SubState,MainPID,NRestarts,ExecMainStatus`.
   For Kubernetes, run `kubectl get pod -n <namespace> -o wide` and
   `kubectl describe pod <pod> -n <namespace>`.
   Check the real health endpoint or user-facing test, not only process
   state. Save the timestamps of every observation.

3. **Choose the smallest matching diagnostic.** Use the table below and run
   only the checks that match the symptom. Each helper is read-only and has
   `--help` and `--json`; read its output before drawing a conclusion.

   | Symptom | Read-only helper |
   | --- | --- |
   | Port is open, who owns it, or bind failed | `python3 scripts/diagnostics/what_listens.py` |
   | Filesystem full or inode exhaustion | `python3 scripts/diagnostics/disk_detective.py <path>` |
   | Process killed or OOM suspected | `python3 scripts/diagnostics/oom_autopsy.py --since "24 hours ago"` |
   | Unit active but wrong config or restarts | `python3 scripts/diagnostics/systemd_unit_explainer.py <unit>` |
   | Pod stuck Pending | `python3 scripts/containers/kubectl_pending_why.py <pod> -n <namespace>` |
   | HTTPS endpoint expired or chain wrong | `python3 scripts/network/cert_chain_explainer.py <host>` |
   | DNS name resolves inconsistently | `python3 scripts/network/dns_path_check.py <name>` |
   | Firewalld port question | `python3 scripts/network/firewall_explain.py --port <port> --zone <zone>` |

4. **Look at recent change and resource pressure.** Compare the start time
   with deployment, configuration, DNS, certificate, and quota history.
   Check `journalctl -u <service> --since "<time>" --no-pager`,
   `journalctl -k --since "<time>" --no-pager`, and a short window of
   application logs. Note errors as exact lines, not paraphrases. Do not dump
   entire logs or secrets into the incident channel.

5. **Write hypotheses as a short table.** Each row needs one hypothesis, the
   evidence for it, the evidence against it, and one next read-only check.
   Prefer the cheapest discriminating check. If a check would change the
   system (restart, rollback, traffic shift, deleting pods), stop and ask
   the accountable owner for approval first.

6. **Decide the immediate path.** If a clear, reversible containment exists
   and the owner approves it, name the exact action and expected effect.
   Otherwise, escalate to the next on-call or service owner with the
   evidence table. Do not repeat an uncertain restart; escalate when a
   required check cannot run or the evidence conflicts.

7. **After any approved mitigation, verify from outside in.** Check the
   user-facing request or health endpoint, error rate, and latency for the
   original failure window, then check the service's dependencies. A
   `systemctl is-active` or a single successful request is not enough.
   Record the exact result and time. If the symptom remains, revert to
   step 3; do not stack more changes.

8. **Close the loop.** Update the incident channel every 15 minutes while
   active, or sooner if severity changes. At handoff, include the current
   state, confirmed and rejected hypotheses, actions taken with time and
   approver, remaining unknowns, and the next check.

## Verification

A successful triage ends with all three conditions true:

1. The original symptom has a documented observation before and after any
   approved mitigation, with timestamps and source.
2. The relevant health check passes from the user's path and there are no
   new errors in the affected service and its immediate dependencies.
3. The report names any check that was not run, every assumption, and the
   owner of the next action. A symptom that has disappeared without a
   recorded explanation is still unverified.

## Failure handling

- **Missing evidence:** name the missing signal and the alternative check.
  Do not fill the gap with a guess. If the only option is a mutating action,
  escalate for approval.
- **Access denied or command unavailable:** record the command and error,
  use the equivalent read-only source if one exists, and state the limit.
- **No root cause after the first diagnostic pass:** escalate to the service
  owner with the hypothesis table. Do not restart repeatedly or change more
  than one variable.
- **Security, data loss, or suspected compromise:** stop this checklist and
  contact the security responder. Preserve evidence and do not rotate,
  delete, or restart the affected host without direction.
- **A mitigation made things worse:** stop. Record the change, check whether
  it can be reverted safely, and ask the owner. Do not attempt a second
  unverified fix.

## Output

Write a concise report in the incident channel (or the incident document) in
this order:

1. **Status and impact** — affected users, severity, start time, current
   state, last update time.
2. **Evidence timeline** — `time | observation | source | confidence`.
3. **Hypotheses** — confirmed, rejected, still open, and the next check for
   each open one.
4. **Actions** — what was done, who approved it, and what happened.
5. **Next step and owner** — one accountable person, a deadline, and the
   escalation path.
6. **Gaps** — checks not run, unavailable data, and unverified claims.
