---
name: compromised-agent-containment
description: Contain a suspected compromised AI or automation agent with tool credentials. Use when an agent makes unauthorized calls, leaks tokens, is suspected of prompt injection, or shows anomalous runtime activity. Covers credential revocation, isolation, evidence, and safe recovery.
compatibility: Any agent runtime or host; Kubernetes and cloud tooling help but are not required. Python 3.12+ is needed for the repository host-evidence helper.
---

# Compromised Agent Containment

A compromised agent is both an identity and often a running process. Its own
logs and statements may be attacker-controlled, so do not ask it to
investigate itself. Freeze its ability to act, preserve trustworthy evidence,
revoke every credential it could use, and only then rebuild.

## Use when / do not use when

Use when an autonomous agent or automation account made an unauthorized tool
call, called an external URL unexpectedly, leaked a token, received a prompt
injection that caused a side effect, or shows unexplained credential or data
access.

Do not use when a single credential is exposed but no agent execution is
suspected; use `credential-exposure-response`. Do not erase, terminate, or
rebuild the runtime before the incident owner has decided what evidence must
be preserved.

## Inputs and preconditions

- Incident identifier, discovery time, reporter, and security incident owner.
- Agent name and runtime (workflow runner, container, VM, or serverless),
  its owner, and its deployment path.
- Its identities and credentials: API tokens, OAuth grants, service-account
  keys, cloud roles, SSH keys, webhooks, and CI tokens.
- Trusted sources: cloud/provider audit logs, Kubernetes audit logs, API
  gateway logs, IdP sign-in logs, CI logs, host logs, and internal history.
- Approval to isolate the runtime and revoke its credentials.

Do not use the suspect agent's own narrative as proof. Do not include active
secrets in the incident record. If a host is suspected compromised, involve
the host incident owner; `scripts/security/privileged_access_evidence.py` can record
supporting host evidence but does not prove containment.

## Procedure

1. **Open a restricted security incident and preserve first.** Record
   discovery, time, reporter, agent, and whose authority it used. Name one
   incident owner. If practical and approved, preserve logs and a snapshot
   of the runtime before isolation; do not delete home directories,
   containers, or audit records. Announce that evidence handling is now
   controlled.

2. **Freeze execution and egress without destructive cleanup.** Disable the
   scheduler or workflow, cancel future runs, and remove the agent from
   queues. Block its outbound network access at the narrowest effective
   boundary. If a container or worker can be paused or isolated without
   deleting its filesystem, prefer that over immediate termination. Record
   the time and mechanism of every isolation step.

3. **Revoke every agent credential at its issuer.** Revoke current sessions
   and refresh tokens, disable API tokens and OAuth grants, deactivate cloud
   access keys and role sessions, disable webhook secrets, and remove its
   SSH/public keys. Rotate credentials it could read, not only credentials
   named as its own. Do not issue a replacement token to the same runtime
   until step 7.

4. **Reconstruct actions from trusted audit sources.** Build a timeline from
   provider, API gateway, Kubernetes audit, IdP, CI, and network logs. Record
   every action the agent took, the resource and data touched, outbound
   destinations, and at what time. Check for persistence that could survive
   revocation: new API keys, IAM users or roles, OAuth apps, webhooks, cron
   jobs or timers, Kubernetes objects, SSH keys, email forwarding, and
   changes to infrastructure as code. Name the scope of data exposure.

5. **Contain second-order access.** If the agent could read secrets at
   deployment time, assume they were exposed and rotate them through the
   credential response path. If it could assume another role, review that
   role's recent use. If it could write to shared storage or code, preserve
   evidence and check for changes. Keep a list of credentials still
   unrevoked and who owns the action.

6. **Test that the old identity can no longer act.** From a controlled
   environment, ask each issuer whether the old token, key, or session is
   revoked. Run a read-only authorization check where available. Confirm the
   agent is not in the scheduler or queue and cannot make outbound calls.
   Record failures as open containment gaps; do not report contained until
   their owner confirms.

7. **Rebuild from a known-good baseline, with less authority.** Create a new
   runtime from approved configuration and a clean image or template, not
   from the suspect instance. New credentials go through the secret store
   and have the smallest scopes, short expiry, and an allowlist of tools and
   network destinations. Add approval gates for privileged operations and
   retain trustworthy audit logs. Require a second reviewer before enabling
   autonomous execution.

8. **Verify and decide about evidence.** Confirm the rebuilt agent's normal
   task works with the new identity, that old credentials fail, and that
   there is no new unauthorized activity. Preserve the incident timeline and
   evidence according to the security owner's instructions; legal or privacy
   must be consulted before destructive cleanup or disclosure. A clean
   agent start is not proof that persistence is gone.

## Verification

The incident is contained only when the agent cannot execute or reach the
network; every credential and session it could use is revoked or rotated,
including downstream secrets; the action timeline has a known trust source;
there is no unexplained persistence; and a fresh instance works with a
new, scoped identity. Any unrevoked credential or missing log source is an
open gap.

## Failure handling

- **The agent is still acting after freeze:** do not message it or ask it to
  stop. Escalate and block its network/credentials at the provider layer.
  Preserve what you can before hard isolation.
- **Revocation requires a credential you do not have:** escalate to the
  issuer's owner immediately and keep the agent isolated. Do not create a
  broader credential to solve it.
- **Deleting a container would lose evidence:** pause or snapshot it instead
  if authorized. Never destroy the only trace to save time.
- **A replacement agent must run urgently:** use a new identity, a limited
  scope, and a human observer; do not restore the old token to meet the
  deadline.
- **You cannot tell whether the agent was compromised:** treat it as
  compromised, preserve evidence, and ask the security owner. Uncertainty
  is not permission to restart.

## Output

Provide:

1. Incident, agent, owner, discovery time, scope, and current containment
   state.
2. Timeline of trusted evidence: time, action, target, data, source log.
3. Credentials/sessions revoked and rotation state, with unresolved gaps.
4. Runtime isolation, evidence preserved or missing, persistence checks.
5. Clean rebuild details, new scope/expiry, verification results, and
   remaining risk or disclosure items.
