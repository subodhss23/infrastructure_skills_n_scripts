---
name: selinux-denial-triage
description: Diagnose an SELinux AVC denial or unexpected file context on RHEL and apply the smallest safe fix. Use when a service fails with permission denied, audit records show avc denied, a nonstandard path is introduced, or someone proposes disabling SELinux.
compatibility: RHEL 10 with SELinux enforcing; auditd/ausearch, policycoreutils, and semanage. Python 3.12+ is needed for the repository label-drift helper.
---

# SELinux Denial Triage

SELinux denies are evidence about a domain, a target context, and an access
request. The fix is to correct the label, boolean, or narrowly scoped policy —
not to turn enforcement off. Keep the system enforcing throughout.

## Use when / do not use when

Use when a service or command is denied and audit includes an AVC or
`USER_AVC`; when a file moved to a new path has the wrong context; or when
someone suggests `setenforce 0` to make a problem pass.

Do not use for ordinary Unix permission errors with no SELinux record, for a
firewall block, or for a suspected host compromise. Those need their own
checks; an AVC can be a symptom of a wider incident.

## Inputs and preconditions

- Affected process or unit, command, target path or port, and time window.
- Host and SELinux mode (`getenforce`, `sestatus`).
- The service owner and the person who can approve a policy or label change.
- A record of the current label or boolean value so a change can be undone.
- Root access for audit reads; mutating commands are marked `sudo` and need
  explicit approval.

Run helper scripts from the repository root. Start with read-only checks.

## Procedure

1. **Confirm enforcement and scope.** Run `getenforce` and `sestatus`. Record
   the mode and the exact failed request. Do not run `setenforce 0` or add
   `selinux=0` to a kernel command line.

2. **Capture and interpret the denial.** Use the time window from step 1:

   ```bash
   sudo ausearch -m AVC -ts recent -i
   sudo ausearch -m USER_AVC -ts recent -i
   sudo ausearch -m AVC -ts recent | audit2why
   ```

   If ausearch has no record, check `sudo journalctl -t audit --since "<time>"`
   and the application log. Record the source domain, target context, class,
   and requested permission. Read the full record before summarizing it.

3. **Find the process domain and target context.** Use `ps -eZ | grep
   <process>` (or the unit's `SELinuxContext=` via
   `sudo systemctl show <unit> -p SELinuxContext`). Inspect the target with
   `sudo ls -Z <path>` or `sudo semanage port -l | grep <port>`. Compare the
   observed context with the policy's intended context: `sudo semanage fcontext
   -l | grep -F '<path>'`; `matchpathcon <path>` is useful when installed.

4. **Preview label drift without changing it.**

   ```bash
   sudo restorecon -n -v <path>
   sudo python3 scripts/security/selinux_label_drift.py --path <path>
   ```

   Record the current and expected contexts. The helper only reports what
   `restorecon` would do; it does not relabel anything. If no drift appears,
   continue to the boolean, port, and policy checks rather than relabeling.

5. **Check the narrow policy knobs.** For a boolean-related denial, review
   `getsebool <boolean>` and `sudo semanage boolean -l | grep <boolean>`. For
   a port-service denial, use `sudo semanage port -l | grep <port>`. For a
   nonstandard path, check the existing `semanage fcontext` rule and whether
   the type is intended for that data. State which knob would address the
   denial and why it is narrower than the alternatives.

6. **Choose the smallest approved fix.**

   | Finding | Smallest fix (requires approval) |
   | --- | --- |
   | File at an expected path has wrong label | `sudo restorecon -v <path>` |
   | Application data lives at a nonstandard path | `sudo semanage fcontext -a -t <type> '<regex>'; sudo restorecon -v <path>` |
   | Policy has a supported boolean for this service behavior | `sudo setsebool -P <boolean> on` after recording its old value |
   | Port is missing its service type | `sudo semanage port -a -t <type> -p <proto> <port>` only if the port assignment is approved |
   | No existing knob explains the request | draft rules with `audit2allow`, review them, and get security approval for a minimal local module |

   Do not paste the output of `audit2allow -M` into a module and install it
   blindly. Do not use `chcon` as the durable fix; the next relabel will erase
   it. Capture the command and old state before running any approved change.

7. **Verify from the same path.** Repeat the original failed operation and
   check its real result. Then query new denials for the post-change window:
   `sudo ausearch -m AVC -ts <time> -i`. Confirm the expected context with
   `ls -Z <path>` and the expected boolean or port entry. Old audit records
   are not evidence that the fix failed.

8. **Record and stop.** Write the denial, diagnosis, chosen smallest fix,
   approver, old/new state, and verification result. If the denial is gone
   without a verified cause, do not report the issue fixed.

## Verification

The denial is resolved when the original operation succeeds, its service
health check passes, and no new AVC is recorded after the change for that
source/target pair. The expected file context, boolean, or port mapping must
be visible with the command from step 7. SELinux must still be enforcing.

## Failure handling

- **No AVC record:** do not relax SELinux to test a theory. Check the target
  and time window, consider `dontaudit` via policy inspection, and state the
  evidence gap.
- **`audit2allow` output contains broad or many allow rules:** stop. Send the
  denial and proposed rule to the security owner; do not install it.
- **A label change does not fix it:** revert to the recorded context only if
  approved, then re-check the boolean/port/policy branch. Do not apply several
  changes at once.
- **A new denial appears after the fix:** preserve both records, stop, and
  escalate. A chain of allow rules is a sign to review the design.
- **Someone asks to disable SELinux or set permissive mode:** refuse that
  workaround. Escalate to the security owner with the evidence.

## Output

Provide:

1. Host, time, enforcing mode, source domain, target, class/permission.
2. Exact audit excerpt or command output that supports the diagnosis.
3. Smallest selected fix, why alternatives are broader, approver and time.
4. Before/after context, boolean, or port state.
5. Verification command and result, including whether new AVCs are absent.
6. Evidence gaps, changes not applied, and any follow-up policy review.
