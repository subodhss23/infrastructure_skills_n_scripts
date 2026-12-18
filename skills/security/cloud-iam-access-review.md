---
name: cloud-iam-access-review
description: Review cloud identities, roles, trust policies, and long-lived credentials and produce an owner-attested access register. Use for periodic IAM access reviews, before offboarding, after an incident, or when wildcard and cross-account grants need review.
compatibility: AWS, GCP, or Azure with read-only audit access. Cloud CLI syntax varies by provider; use the provider's native policy analyzer where available.
---

# Cloud IAM Access Review

Cloud IAM access is often the shortest path to data. Review identities and
permissions from captured evidence, not from memory. The result is a register
with an owner, a decision, and an approved least-privilege replacement for
every risky grant.

## Use when / do not use when

Use for a periodic review, before a person leaves, after a security incident,
or when a policy shows wildcard/admin permissions, cross-account trust, or
stale access keys.

Do not use to grant a role, to bypass an incident's containment step, or as a
replacement for an application authorization review. If a live key is exposed,
use `credential-exposure-response` immediately.

## Inputs and preconditions

- Cloud provider, account/project/subscription IDs, and review period.
- The accountable account owner, a current people roster, and expected
  workload identities.
- Read-only audit access (security audit, IAM read, organizations read).
- The last review register, if any, and a restricted evidence location.
- Approval authority for removing access.

Record the exact export time and account scope. IAM changes continuously; a
review is a snapshot. Never put secret access keys, client secrets, or session
tokens in the ticket or report.

## Procedure

1. **Define the review boundary.** Record provider, accounts/projects, date
   and time, reviewer, requested owner, and exclusions. Confirm the evidence
   store is restricted. List all identities from the provider inventory:
   users, roles, service accounts, workload identities, and third-party
   integrations.

2. **Export read-only inventory with native tools.** Use a documented audit
   role and avoid making changes. For AWS, examples include `aws iam
   generate-credential-report`, `aws iam get-credential-report`, `aws iam
   list-users`, `aws iam list-roles`, `aws iam list-policies --scope Local`,
   and `aws iam get-policy-version`. For GCP, use `gcloud projects
   get-iam-policy <project> --format=json`, `gcloud iam service-accounts
   list`, and service-account key lists. For Azure, use `az role assignment
   list --all -o json` and the corresponding identity/role-definition reads.
   Treat exported policy data as sensitive.

3. **Classify identities.** Distinguish human users, workloads, and
   third-party integrations. For each, require an owner and a purpose. Check
   for leavers, shared identities, unused service accounts, dormant roles,
   and keys older than the approved rotation interval. Record the last-used
   source and date; if the provider has no reliable last-used data, say so
   rather than assuming the identity is unused.

4. **Review dangerous grants.** Flag wildcard actions or resources, full
   administrator policies, cross-account trust without conditions, role
   chaining, and permission to change IAM, audit, key management, or billing.
   Review trust policy conditions such as principal, external ID, source
   account, audience, and MFA. For AWS examples use `aws iam
   generate-service-last-accessed-details` after submitting the job; for GCP
   or Azure use the comparable policy and role reviews. Treat access
   analyzers as evidence, not as the complete answer.

5. **Look for workload-identity alternatives.** Long-lived keys attached to
   workloads should have a migration path to OIDC/workload identity or a
   short-lived role session. Note what blocks the change, such as a missing
   trust audience or old SDK. Do not delete the only working credential
   without a tested replacement.

6. **Assign a decision to every finding.** Use `keep` with owner and reason;
   `reduce` with the proposed role and test; `revoke` with an approval and
   date; or `investigate` with a named owner and deadline. Check the prior
   review register for accepted exceptions; reject an exception with no
   expiry and approver. Treat an unowned principal or missing trust condition
   as open until the owner confirms it.

7. **Apply only approved changes.** Change one principal or policy at a
   time, use the provider's least-privilege role or policy simulator, and
   test the affected workload before removing the old path. Record the
   before/after policy identifiers. An emergency revocation may precede
   approval, but the incident owner must authorize it.

8. **Verify and close.** Use a fresh read to confirm that the old grant,
   key, or trust is gone and the new one works. Re-run the review script or
   query for the changed principals. Record any change that could not be
   verified, the remaining exception with an expiry, and the next review
   date.

## Verification

The review is complete when every human, workload, and third-party identity
has an owner and decision; each wildcard/admin/cross-account finding has a
minimal replacement or a time-boxed approved exception; every `revoke`
decision has post-change evidence; and a fresh provider export confirms the
removed grant is absent. A policy analyzer "pass" alone is not verification.

## Failure handling

- **Missing owner or roster:** mark `investigate`; do not revoke a possibly
  live workload credential without confirmation. Escalate the owner gap.
- **Audit permission denied:** record the principal and missing permission.
  Do not use a broader credential just to finish the review.
- **A removal breaks a workload:** restore the previous grant only with the
  account owner's approval, record the failed attempt, and propose a scoped
  replacement. Do not leave the broader grant permanently as a shortcut.
- **A key or token is exposed:** stop the routine review and use
  `credential-exposure-response`; preserve the incident evidence.
- **Evidence is incomplete:** report coverage limits and do not mark the
  account as reviewed.

## Output

Write an access register with:

1. Provider, account scope, export time, reviewer, and evidence location.
2. Rows for identity, grant, owner, last used, decision, least-privilege
   replacement, approval, and due date.
3. Findings such as wildcard admin, stale key, unused role, cross-account
   trust, or missing workload identity.
4. Approved changes with before/after evidence and verification result.
5. Open items, approved exceptions with expiry, unverified coverage, and
   next review date.
