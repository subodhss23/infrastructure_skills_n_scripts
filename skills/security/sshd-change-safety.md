---
name: sshd-change-safety
description: Change sshd configuration without locking yourself out. Use when editing SSH authentication, root login, ciphers, ports, or authorized keys, or when an OpenSSH change needs validation, a fresh-login test, and rollback.
compatibility: RHEL 10 OpenSSH and systemd is the reference; commands work on most Linux hosts with sshd and sudo.
---

# sshd Change Safety

An sshd mistake can remove the only way back into a host. Preserve an existing
session and an out-of-band console until a fresh login proves the new
configuration works. Prefer a drop-in, validate before reload, and leave the
old path open until the new path succeeds.

## Use when / do not use when

Use when changing SSH authentication, `PermitRootLogin`, allowed users or
groups, ciphers/MACs/KEX, ports, `sshd_config` includes, or authorized keys.

Do not use for firewall or network routing changes alone, and do not change
sshd during an active lockout unless the recovery owner directs it. Use
`firewall_explain.py` or a dedicated network-change procedure for a network
layer question.

## Inputs and preconditions

- Host, service owner, approved change window, and exact intended policy.
- Current effective config (`sshd -T`), file config (`sshd -t`), and
  distribution service name; on RHEL it is `sshd.service`.
- At least one already-authenticated SSH session and a second recovery path
  (console, cloud serial console, or an independent admin connection). Do not
  rely on the session you are about to change.
- The current config/drop-in file and a copy that can be restored.
- A test client and test account allowed by the proposed policy.
- The repository helper `python3 scripts/security/sshd_policy_audit.py` (optional
  baseline audit).

Run commands from the repository root. Stop before any reload if the evidence
is incomplete.

## Procedure

1. **Record the current state.** Save a timestamped copy of the effective and
   file config. For example:

   ```bash
   sudo sshd -t
   sudo sshd -T > /tmp/sshd-effective-before.txt
   sudo python3 scripts/security/sshd_policy_audit.py --file /tmp/sshd-effective-before.txt
   ```

   Record the loaded service, active listener ports, and current login
   sessions. An effective `sshd -T` snapshot is the baseline for comparison.

2. **Edit a drop-in, not a vendor file.** Identify the include order first
   (`grep -n Include /etc/ssh/sshd_config`). Add the smallest setting-specific
   drop-in in `/etc/ssh/sshd_config.d/` (or the active include directory) using
   the repository convention. Keep a backup and inspect the diff. If a setting
   appears in more than one place, the first effective value wins for most
   OpenSSH settings; do not assume the last line is effective.

3. **Validate before reloading.** Always run `sudo sshd -t`; a non-zero exit
   means do not reload. Then generate the effective view with `sudo sshd -T`
   and compare the changed keys (for example, `diff` or
   `python3 scripts/security/sshd_policy_audit.py --file <new-effective.txt>`). Audit
   findings are prompts for review, not automatically failures; record any
   intentional deviation and its owner.

4. **Keep a way back.** Keep the current SSH session open. Confirm the console
   or independent admin path is reachable. Do not run a command that restarts
   the network stack and SSH in one step. Do not close the old session after
   the reload until step 6 passes.

5. **Reload, do not restart sessions.** Use `sudo systemctl reload sshd` and
   check `sudo systemctl show sshd --property=ActiveState,SubState,MainPID`.
   A reload applies new settings to new connections; current sessions remain.
   If the reload command fails, use the open session or console to restore the
   previous drop-in.

6. **Prove a fresh login.** From a separate client, open a new SSH session as
   the intended allowed user. Verify the authentication method, a command, and
   file transfer where relevant. Test the restriction being added: an
   unapproved method/user should be rejected. Do not close the original
   session until both allowed and disallowed cases match the change request.
   Record the client, time, result, and whether the command was a test.

7. **Revoke the old path only after success.** If the change removes a user,
   key, port, or method, confirm no required session depends on it, close
   those sessions with owner approval, and update any documented access path.
   If host keys change, use `scripts/security/ssh_host_key_audit.py` to record the new
   fingerprints for the clients that trust them before telling users.

8. **Record and monitor.** Keep the before/after effective snippets and the
   login result in the change ticket. Watch auth logs for a short window after
   the change. If a new failure appears, revert to the saved config, run
   `sshd -t`, reload, and verify with a fresh login.

## Verification

The change is complete when `sshd -t` passes, `sshd -T` matches the approved
policy for the changed keys, a new SSH login succeeds for the allowed account
and method, the removed access is rejected, and the original session and
recovery path are still available until sign-off. If any check is missing or
unexpected, the change is not verified.

## Failure handling

- **`sshd -t` fails:** do not reload. Restore the prior drop-in from backup,
  re-run `sshd -t`, and record the syntax error.
- **Reload succeeds but a new login fails:** stop. From the still-open session
  restore the prior config, validate, reload, and test again. If no session
  remains, use the console and contact the host owner; do not keep trial
  reloads.
- **No console or second path exists:** do not make the change. Escalate to
  the host owner for an out-of-band route first.
- **The change removes a required admin account:** stop and check for a
  break-glass account and the owner's recovery plan. Do not remove the last
  working path.
- **Unknown effective setting:** find the drop-in/include that wins before
  proceeding; record the file and line. Do not guess.

## Output

Provide:

1. Host, change ticket, owner, window, and intended policy.
2. Config path, before/after diff, `sshd -t` result, and effective `sshd -T`
   comparison.
3. Open session and console/second path confirmation.
4. Fresh-login result for allowed and rejected cases.
5. Rollback file, what remains open, monitoring window, and any gap or
   deviation.
