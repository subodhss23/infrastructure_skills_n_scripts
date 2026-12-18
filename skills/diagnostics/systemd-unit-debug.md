---
name: systemd-unit-debug
description: Debug a failed, restarting, or unexpectedly configured systemd unit. Use when systemctl status fails, a unit ignores an override, or you need to explain effective settings and drop-in precedence. Reads service state, unit fragments, and verify warnings before changing anything.
compatibility: Requires Linux with systemd and Python 3.12+; RHEL 10 is the reference platform. Read access to systemctl and journalctl is required.
---

# systemd Unit Debug

## Use when

A unit is failed, restarting, masked, or behaving differently from the unit
file you expected. Use when a drop-in may be overriding a setting, or before
changing a production service.

## Do not use when

- The failure is a host boot problem. Use `rhel-boot-failure-recovery`.
- The kernel reports a SELinux denial. Read the AVC first; this skill can
  inspect service state, but use `selinux-denial-triage` for the policy fix.
- The task is a broad incident with multiple failing services. Use
  `service-incident-triage` first.

## Inputs

- Exact unit name, for example `sshd.service`.
- Note whether it is a system unit or `--user` unit.
- Run from the repository root so `scripts/diagnostics/systemd_unit_explainer.py` is
  available.

## Procedure

1. **Confirm the unit and its current state.**

   ```bash
   systemctl status --no-pager <unit>
   systemctl show --no-pager <unit> \
     -p LoadState,ActiveState,SubState,UnitFileState,MainPID,ExecMainStatus,Result
   ```

   For a user unit, use `systemctl --user` consistently. If `LoadState` is
   `not-found`, confirm the name and search path before editing anything.

2. **Explain the effective configuration.**

   ```bash
   python3 scripts/diagnostics/systemd_unit_explainer.py <unit>
   ```

   Use `--json` for structured evidence. The tool joins `systemctl show`
   (effective values) with the fragments from `systemctl cat` (unit file and
   drop-ins) and shows `systemd-analyze verify` warnings. If it reports
   `NeedDaemonReload=yes`, the manager has not loaded the files on disk.

3. **Read the failure evidence.**

   ```bash
   journalctl -u <unit> -b --no-pager -n 100
   systemctl show --no-pager <unit> \
     -p ExecMainCode,ExecMainStatus,NRestarts,Result,ExecStart,WorkingDirectory,User,Group
   ```

   Match the exit status, environment, working directory, permissions,
   dependencies, and socket or port conflicts. Do not assume a restart loop is
   a configuration problem until the last exit is explained.

4. **Check lifecycle state before changing anything.** A masked unit will not
   start until unmasked; an enabled unit will come back after reboot. Do not
   disable a service just to silence a failure.

5. **Make one approved change through a drop-in or `systemctl edit`.** Never
   overwrite a vendor unit in `/usr`. Validate and reload:

   ```bash
   systemd-analyze verify <unit>
   sudo systemctl daemon-reload
   sudo systemctl restart <unit>
   ```

   Restart only after approval. A failed validation must stop the change.

6. **Verify from outside systemd.** Check `systemctl is-active <unit>`, recent
   journal errors, and the service's real health endpoint or transaction.
   `is-active` alone does not prove the application works.

7. **Roll back if verification fails.** Remove the added drop-in, reload the
   manager, restore the previous state, and verify again.

## Failure handling

- If `systemd-analyze verify` fails, fix the unit before reload/restart.
- If the unit starts then immediately stops, capture the last exit code and
  recent journal before retrying.
- If a restart does not recover the service, stop retrying and escalate to the
  service owner with the evidence.

## Output

Report the unit, effective state, where the relevant settings came from,
verification warnings, the failure evidence, the approved change, and the
post-change health check.

The companion read-only tool is `scripts/diagnostics/systemd_unit_explainer.py`.
