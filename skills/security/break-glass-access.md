---
name: break-glass-access
description: Grant, track, and revoke emergency access under a recorded incident and approval. Use when a normal admin path is unavailable during an incident, when approving temporary elevated access, or when reconciling expired break-glass grants.
compatibility: Any cloud, IdP, or Linux host that supports time-bound privilege. The repository ledger validator needs Python 3.12+.
---

# Break-Glass Access

Break-glass access is an incident response tool, not a faster admin account.
Each use must have an incident, an approver, the smallest usable scope, a
short expiry, a named owner, and verified revocation.

## Use when / do not use when

Use when normal administrative access is unavailable, an approved incident
needs temporary elevated access, or an expired break-glass grant needs
reconciliation.

Do not create standing admin access, share a personal account, or use this
for routine work. If the root cause is only a forgotten password, use the
normal account-recovery path.

## Inputs and preconditions

- Incident identifier, requester, reason, and the accountable approver.
- Affected system and the minimum permission, role, or group required.
- Proposed start and end time; the default lifetime is the incident window,
  never more than the approved limit.
- The IdP/cloud/host mechanism for the temporary grant and its audit log.
- A JSON or TOML ledger containing the grant record.
- Explicit approval recorded in the incident before access is enabled.

Run the ledger helper from the repository root. The helper is validation and
evidence only; it does not grant or revoke anything.

## Procedure

1. **Confirm the emergency.** Record the incident link, what normal access
   failed, the requested capability, and the accountable approver. If the
   incident is not confirmed or approval cannot be obtained, stop and
   escalate instead of self-approving. Record the requester and their
   current role.

2. **Define the smallest scope and a short expiry.** Name the exact account,
   role, namespace, or system. Exclude unrelated production accounts,
   wildcard policies, and shared credentials where possible. Choose an end
   time and an automatic expiry mechanism. The approver must see the scope,
   reason, and duration.

3. **Record before granting.** Append a record to the ledger:

   ```json
   {
     "id": "BG-2026-001",
     "principal": "alice",
     "scope": "payments-prod namespace admin",
     "incident": "INC-42",
     "approver": "oncall-director",
     "starts": "2026-12-18T10:00:00Z",
     "expires": "2026-12-18T14:00:00Z"
   }
   ```

   Validate it with
   `python3 scripts/security/break_glass_grant_ledger.py --ledger <file>`.
   An error is a blocker; fix it before granting. A warning (for example,
   self-approval or an expiry under 24 hours) must be explicitly acknowledged
   by the incident owner. The approver and principal must differ.

4. **Grant through the approved time-bound mechanism.** Use the provider's
   temporary elevation, short-lived role session, or expiring group
   membership. Prefer a session that requires re-authentication. Do not
   issue a long-lived access key whenever a session or temporary token is
   available. Record the grant time and mechanism in the incident; do not
   put passwords or tokens in the ledger.

5. **Announce and monitor.** Post in the incident channel who has what, why,
   the exact end time, and the approver. The grantee works only inside the
   stated scope and records the actions taken. Any scope change needs a new
   approval and, normally, a new record.

6. **Revoke at completion or expiry, whichever comes first.** Remove the
   role or membership, terminate sessions and refresh tokens when supported,
   and revoke any temporary credential. If a long-lived credential was
   created, rotate it. Do not leave a grant active because the incident is
   still being written up.

7. **Record revocation evidence and validate again.** Set `revoked_at` and
   `revocation_evidence` on the record. The evidence can be a ticket reference
   and the provider's read-only confirmation, for example a role-binding
   query or IdP session revocation report. If access expired automatically,
   record that as the revocation evidence only after confirming the provider
   state. Run
   `python3 scripts/security/break_glass_grant_ledger.py --ledger <file> --json`
   and require no errors; reconcile every expired grant without revocation
   evidence.

8. **Verify no active session.** Re-query the IdP, cloud role assignments,
   cluster bindings, or `authorized_keys` source. Confirm the principal can
   no longer use the elevation, with a read-only check or `kubectl auth
   can-i` where applicable. Record the time and result. Do not accept a
   passing ledger as proof if the provider still shows the grant.

## Verification

The break-glass event is closed when the approved scope and end time are
recorded; the provider audit log shows the grant and removal; the old
temporary credential fails or the session is revoked; the ledger has no
error for that record; and a separate read confirms that no active
assignment remains. A grant that expired by clock is not verified until
revocation evidence exists.

## Failure handling

- **No approver available:** do not self-approve. Escalate to the incident
  commander or a designated alternate; record the delay.
- **The grant cannot be revoked:** treat it as an open security issue and
  escalate. Where supported, disable the session/token immediately and
  record what remains.
- **The ledger validation fails:** fix the record or revoke the grant if it
  is already active. An invalid record does not authorize access.
- **The scope needs to grow mid-incident:** get new explicit approval, set a
  new end time, and update the record before expanding access. Never leave
  the original expiry as a loophole.
- **You suspect misuse:** preserve evidence, do not hide the grant, and
  notify the security incident owner.

## Output

Provide:

1. Incident, requester, approver, scope, start, expiry, and mechanism.
2. Ledger record ID and validator result.
3. Actions taken under the grant (or a link to the incident log).
4. Revocation time, revocation evidence, and post-revocation check.
5. Open gaps, extensions, and the person responsible for follow-up.
