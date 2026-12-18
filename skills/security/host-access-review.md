---
name: host-access-review
description: Review who can obtain privileged access to a Linux host and produce an attested access register. Use for periodic access reviews, before or after staff changes, and after a security incident; covers UID 0, sudo, groups, SSH keys, setuid, and capabilities.
compatibility: Linux; Python 3.12+ for the repository helpers; RHEL 10 is the reference platform. Root access is needed for a complete review.
---

# Host Access Review

This review explains how a person or process can become root on a host, not
only who is in the `sudo` group. It produces an evidence-backed register and
an explicit keep, remove, or investigate decision for every access path.

## Use when / do not use when

Use for periodic privileged-access review, before or after a team change,
before decommissioning a host, or after a security incident.

Do not use as a substitute for a compromise investigation, and do not remove
access during an active incident without the incident owner's approval. Do
not copy private keys or password hashes into the review record.

## Inputs and preconditions

- Hostname, host owner, review period, reviewer, and approval authority.
- Current roster, role expectations, and approved break-glass accounts.
- Root or equivalent read access. If access is partial, say so before
  drawing conclusions.
- Permission to handle account names and key fingerprints; treat them as
  sensitive but do not include private key material.
- Repository-relative `scripts/security/privileged_access_evidence.py` and optional
  `scripts/operations/sudo_policy_explainer.py`.

Run commands from the repository root. The collector is read-only. Access
revocation is a separate, approved change.

## Procedure

1. **Fix the scope.** Record host, filesystem root, review time, reviewer,
   and which host owner requested it. Confirm what is out of scope: cloud IAM,
   Kubernetes RBAC, and network firewalls are separate reviews. Explain that
   the evidence is a snapshot and can drift during the review.

2. **Collect the host evidence in one pass.**

   ```bash
   sudo python3 scripts/security/privileged_access_evidence.py --json
   ```

   For an image or offline root, pass `--root <path>`. The helper reports
   UID-0 accounts, privileged groups, sudoers files, authorized-key
   fingerprints, setuid/setgid files, file capabilities, and warnings. Check
   its `warnings` list before using the output. If `getcap` is missing, the
   capability section is incomplete; mark that gap.

3. **Review UID-0 and administrative groups.** For every UID-0 account and
   each member of `root`, `wheel`, `sudo`, `adm`, and other privileged groups,
   require an owner, a role, and a business reason. `docker`, `podman`,
   `libvirt`, and `lxd` memberships also matter because they can often yield
   host access; treat them as privileged. Search the roster for leavers and
   shared accounts. Match accounts to people, not just group names.

4. **Explain every sudo rule.** Inspect `/etc/sudoers` and
   `/etc/sudoers.d/*`, including includes. For a specific user, compare the
   effective view with:

   ```bash
   sudo -n -l -U <user>
   sudo python3 scripts/operations/sudo_policy_explainer.py <user>
   ```

   Flag `ALL`, `NOPASSWD`, wildcard commands, broad `runas`, and rules for
   shells or editors that can escape to root. A long list is not a substitute
   for reading the rules. Confirm that every rule has an owner and a reason.

5. **Review SSH authorized keys.** Use the collector's fingerprint and options
   output; never request or copy a private key. Validate the key against the
   person or automation account owner. Check `authorized_keys` ownership and
   permissions (normally user-owned, mode 600, with a 700 `.ssh`) as separate
   hardening evidence. An unknown or expired key is an investigate decision,
   not an automatic deletion.

6. **Review setuid, setgid, and capabilities.** For each unexpected file,
   identify the package with `rpm -qf <path>` and check whether changed files
   are expected with `rpm -V <package>`. A setuid binary can be legitimate;
   unowned copies, world-writable directories in the path, or unusual
   capabilities are findings. Compare file fingerprints with an approved
   baseline if one exists; do not use `chmod -s` before approval.

7. **Make and record a decision for every entry.** Use exactly one of:
   `keep` (owner and reason recorded), `remove` (approved, with ticket),
   `investigate` (unowned, shared, stale, or unexplained). For a leaver, follow
   the agreed joiner/mover/leaver date; a disabled account does not cancel
   review of its remaining keys. State what evidence is missing when the
   decision is `investigate`.

8. **Track approved remediation separately.** After approval, the host owner
   removes access using the least destructive supported path, records the
   ticket, and verifies the result with the same read-only collector. Do not
   lock out the last recovery account. If removing an account, check running
   processes, timer/automation keys, and session state before deciding that
   the change is complete.

## Verification

The review is complete when every account and access path has an owner,
decision, and evidence reference; the report has no unreviewed
`investigate` entry without a next owner; and a repeat of
`privileged_access_evidence.py` after approved removals no longer shows the
removed path. A read-only review is not proof that no unauthorized access
exists.

## Failure handling

- **Collector warnings or missing files:** record the path and the reason.
  Do not report a complete review, and do not assume "no finding" from an
  unreadable section.
- **A shared or unowned account needs immediate action:** escalate to the
  host owner. Do not disable it or delete keys without an approved change.
- **A key or rule appears malicious:** stop the routine review, preserve
  evidence, and contact the security incident owner. Do not announce the
  finding in a broad channel.
- **The review is accidental or out of scope:** stop, record what was seen,
  and escalate. Do not continue collecting account data.
- **A change fails verification:** roll back only with approval and note the
  exact path still exposed.

## Output

Write an access register with:

1. Scope, host, reviewer, timestamp, evidence collector version, and limits.
2. One row per finding: `account/path | capability | owner | decision |
   reason | ticket/evidence`.
3. Counts of UID-0 accounts, privileged group members, sudo rules,
   authorized keys, setuid/setgid files, and capabilities.
4. Approved remediation and the read-only post-check result; unexecuted
   checks and items awaiting owner confirmation.
5. The next review date and the approver who accepted the register.
