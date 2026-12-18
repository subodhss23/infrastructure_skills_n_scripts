---
name: agent-access-review
description: Review agent and automation identities, scopes, secrets, tools, network access, approval paths, and logging. Use before enabling an autonomous agent, on a periodic cadence, after an incident, or when an agent has standing access broader than its task.
compatibility: Any agent or automation platform. Read access to identity, secret, network, tool, and audit systems; removal needs the owner's approval.
---

# Agent and Automation Access Review

An agent's identity is a service account with tools. Review what it can do,
what it can reach, what secrets it can read, and when a human must approve a
change. A helpful prompt is not an authorization boundary; the platform and
its credentials are.

## Use when / do not use when

Use before enabling a new autonomous agent, for periodic access review,
after an agent incident, or when its tools or network path changed.

Do not use as the sole investigation of a suspected compromise — use
`compromised-agent-containment`. Do not use to grant access during a review.
Do not remove an agent's access without its owner's approval.

## Inputs and preconditions

- Agent inventory: name, owner, purpose, lifecycle stage, runtime, and
  platform.
- Effective identity or service accounts, group/role bindings, credential
  issuers, secret references, and expiry.
- Tool permissions (filesystem roots, command execution, API actions,
  write/delete rights), network destinations, and human approval gates.
- Audit/log sources for tool calls, authentication, egress, and admin
  changes; current break-glass and revocation path.
- Current user/role roster and the approved access policy, if one exists.
- Read access to identity, secrets, network, and tool configuration. Never
  ask for or print a live secret value to perform the review.

## Procedure

1. **Inventory each agent separately.** Record agent name, owner, business
   purpose, runtime, trigger (human, schedule, webhook), and start/end
   dates. Treat subagents, scheduled jobs, and bot accounts as separate if
   they have different identities. Shared identity between agents is a
   finding because revocation and attribution become ambiguous.

2. **Map its real permissions.** Enumerate roles/scopes, allowed filesystem
   roots, shell or code-execution rights, cloud/API actions, write/delete or
   permission-change abilities, network egress, and secrets it can read.
   Check effective permissions, not just the requested policy. Where
   supported, use read-only simulations or `kubectl auth can-i --list
   --as=<identity>` (with the necessary impersonation permission). Do not
   test by performing a destructive action.

3. **Review secrets and their reach.** Identify how credentials are obtained
   (short-lived workload identity, secret manager, token file), their scope,
   lifetime, issuer, and storage. Flag long-lived keys, broad read of secrets,
   ability to mint tokens, and credentials shared with humans or other
   services. Never print secret values; use secret metadata.

4. **Inspect the human approval path.** For high-risk actions (delete,
   permission change, payment, sending external messages, deploying or
   rotating credentials), confirm there is a separate approval gate and
   that it cannot be self-approved. Check whether a prompt injection or
   tool response can change the agent's instructions or allowed scope.
   Record what is technically enforced versus merely asked of the model.

5. **Check logging, expiry, and revocation.** Confirm tool calls, identity
   use, and external network destinations are logged and retained with an
   owner. Check whether access has an expiry/review date and whether
   revocation has been tested. If the agent can edit its own role,
   allowlist, policy, or audit settings, flag that as a privilege-escalation
   path.

6. **Rate every finding with a decision.** Use `keep` with owner and
   justification, `reduce` with the narrow scope/credential approach,
   `revoke` with approval, or `investigate` with a named owner and deadline.
   Check that each identity has a purpose, an accountable human, and no
   dormant access. Record exceptions with an expiry.

7. **Apply approved changes in small steps.** Rotate to short-lived,
   task-scoped credentials; separate identities where work differs; remove
   secrets and network destinations not required by the task; add an
   independent approval gate for risky tools. Test the workflow before
   removing the old path. Do not grant broader access while "migrating".

8. **Verify and schedule the next review.** Repeat the read-only checks after
   changes: old secret/token fails, new scope works, audit logs show the new
   identity, and no superuser/self-escalation path remains. Record owners and
   a next review date; add the agent to the revocation runbook and offboard
   checklist.

## Verification

The review is complete when every agent has a human owner/purpose, a known
effective identity and scope, explicit secret and network access, an enforced
approval path for high-risk actions, retained audit logs, an expiry or
review date, and a tested revocation path. A new risk or missing owner is
not resolved by a prompt instruction.

## Failure handling

- **The agent has no named owner:** flag `investigate`; do not treat it as
  approved. Escalate to the platform owner before removing access.
- **You cannot inspect effective access:** record the missing permission and
  use object-level evidence. Do not assume its scope is harmless.
- **A reduction breaks the workflow:** stop, restore only the minimum
  previous permission with owner approval, and record the failure.
- **A shared or exposed credential is suspected:** preserve evidence and use
  `credential-exposure-response`; do not paste it in the review ticket.
- **The agent can change its own permissions, policy, or logs:** treat as a
  high-severity finding and escalate; do not rely on a prompt instruction to
  prevent it.

## Output

Provide:

1. Agent, runtime, owner, purpose, identity, and lifecycle dates.
2. Effective scopes, tools/filesystem roots, network egress, secret access,
   approval path, and logging.
3. Findings with owner, decision, least-privilege replacement, approval,
   and expiry.
4. Evidence of applied changes, old/new effective-access checks, and
   revocation test.
5. Dormant/shared identities, uncovered gaps, exceptions, and next review.
