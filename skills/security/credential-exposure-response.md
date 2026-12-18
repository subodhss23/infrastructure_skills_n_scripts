---
name: credential-exposure-response
description: Respond to a confirmed exposed password, API key, token, private key, or other secret. Use when a secret is found in logs, Git history, an image, a ticket, process output, or a public paste; covers containment, rotation, misuse review, and verification.
compatibility: Any platform; works alongside the repository diagnostics. RHEL 10 is the reference host platform.
---

# Credential Exposure Response

Assume an exposed credential is usable until its owner has revoked it and
verified that the old value fails. Speed matters, but evidence and a safe
rotation sequence matter too. Never paste the secret itself into a ticket,
chat, shell history, command line, or a script.

## Use when / do not use when

Use when a password, API key, bearer token, signing key, private key, session
cookie, or connection string is found outside its approved secret store.
Examples: a token in a public repository, a key in a container image, a
credential in a log or a pasted error message.

Do not use for a false-positive scanner match — confirm it is live secret
material first. Do not investigate a suspected host compromise with this
skill alone; escalate to the security incident owner.

## Inputs and preconditions

- Reporter, time, discovery location, and how many people may have seen it.
- Credential type and issuing system (cloud IAM, IdP, API, CI, TLS, SSH).
- The credential owner and the person who can revoke it.
- Secret manager and deployment path that will receive the replacement.
- Incident channel with restricted membership; do not use public channels.
- Audit/log access for the issuing system, within policy.

Never propose a check that prints the secret. If the secret was already
pasted into a channel or ticket, treat that channel as exposed too.

## Procedure

1. **Open a security incident without repeating the secret.** Record the
   discovery location, time, reporter, and credential type. Use a non-secret
   identifier from the secret manager or a scoped ticket. Do not paste the
   credential in chat, a commit, an email, or a shell argument. If it is in a
   shared channel, begin the rotation immediately and tell the incident owner
   where it was exposed.

2. **Identify the credential and its blast radius.** Ask the issuing system
   and owner, not a guess: which account or role, what scopes, which
   environments, which services consume it, when it was created, and when it
   was last used. Read audit metadata without authenticating with the
   suspect credential. For a cloud key, identify the principal and policies;
   for a token, the subject, audience, and expiry; for a private key, its
   certificate and systems that trust it.

3. **Contain first.** With the account and credential owner, revoke or
   deactivate the credential at the issuer. Rotate, do not merely re-deploy
   the same value. Invalidate related refresh tokens or sessions where the
   issuer supports it. For a TLS key, follow the certificate revocation and
   reissue process. For an SSH key, remove the public key from every approved
   `authorized_keys` source and verify with a read-only check. If revocation
   is not immediately possible, restrict use at the policy/network layer and
   escalate to the incident owner.

4. **Create and deploy a scoped replacement through the secret store.** Use
   the smallest permission set and a short lifetime the service can support.
   Deliver it through the platform's secret mechanism, not a file in Git or a
   command-line flag. Record the new credential identifier, not its value.
   Before switching traffic, confirm the consumer can read it.

5. **Check for misuse during the exposure window.** Query sign-in, API,
   network, and secret-access logs from the earliest possible exposure through
   revocation. Look for new source addresses, new principals, unusual API
   calls, token use after the leak, or new persistence. A single expected
   use by the legitimate service is not proof of safety. If misuse is
   possible, preserve evidence, do not delete logs, and escalate to the
   security incident owner.

6. **Verify that the old value fails.** The credential owner must attempt the
   issuer's verification path from a controlled environment, without logging
   the secret. The old credential should receive an authentication or
   revocation error. Confirm that the replacement works through the real
   deployment path, that its scopes are no broader than required, and that
   the affected service is healthy. Record the result, not the credential.

7. **Reduce recurrence, then close.** Add the leak source to the appropriate
   scanner (pre-commit, CI secret scanning, image scan, log redaction) and
   verify the scanner catches a safe dummy, not this secret. Consider shorter
   expiry, workload identity/OIDC, or removing the long-lived credential.
   Check whether other values at the same source are exposed. Update the
   incident record with containment, rotation, verification, and remaining
   risks.

## Verification

The incident is contained only when the issuer confirms the old credential
is revoked or disabled; the old credential is observed to fail at the
issuer; the replacement is stored through the approved secret path, has the
smallest viable scope, and works for its consumer; misuse review covers the
exposure window; and the source of the leak has a documented prevention
action. A successful `grep` or a deleted branch does not invalidate a
credential.

## Failure handling

- **Issuer cannot revoke immediately:** escalate and apply the narrowest
  available policy or network restriction. Do not wait for a convenient
  maintenance window.
- **The secret is in public Git history:** revoke first. After the owner
  approves, remove it from the current tree and history with a reviewed
  history-rewrite procedure; assume existing clones still have it.
- **A rotation breaks the service:** stop the rollout, restore service from
  the approved prior state without re-enabling the old credential, and ask
  the owner for a safer cutover. Do not undo revocation to make the test pass.
- **A scan finds the value in many places:** stop deleting one by one. Open
  one containment action covering all known copies and continue misuse
  review.
- **No audit logs exist:** state that limitation, keep the credential
  revoked, and escalate. Missing evidence is not evidence of no misuse.

## Output

Write in the restricted incident record:

1. Exposure source, time, reporter, credential type, owner, and systems.
2. Revocation time and method; replacement identifier and scope.
3. Misuse-review window, log sources, and exact findings or gaps.
4. Verification that the old value fails and the new path works.
5. Prevention action, owner, deadline, and items still open.
6. Any secret that was not rotated and why the incident remains open.
