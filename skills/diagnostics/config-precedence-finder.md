---
name: config-precedence-finder
description: Find which configuration layer actually sets a running service's value. Use when a setting differs from the file you edited, when multiple files or environment overrides conflict, or when a service ignores a change; shows the winning source with secret values redacted.
compatibility: Linux services, systemd, containers, and/or orchestrator config. Standard /proc and systemctl tools; RHEL 10 is the reference platform.
---

# Configuration Precedence Finder

Changing the file you found first is not the same as changing the effective
configuration. Locate the running process, its command line and environment,
the unit or deployment that launched it, and the application's include/merge
order. Report the winning source path. Do not edit the first plausible file.

## Use when / do not use when

Use when a setting does not match the edited config, duplicate settings
exist, a service "ignores" an edit, or a secret/environment override hides
the real source.

Do not use for a DNS resolution path (use `dns-failure-triage`) or a general
inventory (`unknown-host-orientation`). Do not print or commit secret
values. Do not make a setting change unless the owner asks and the proper
layer is identified.

## Inputs and preconditions

- Service/unit name, process, setting name, expected vs observed behavior,
  and owning team.
- Read access to process metadata, unit files, config paths, and relevant
  deployment manifests. Root may be required for some `/proc`/unit reads.
- The application's documented precedence rules (CLI over environment over
  file, include order, drop-in order). Do not assume another app's order.
- Container/orchestrator context if the process runs there.
- `scripts/diagnostics/systemd_unit_explainer.py` for systemd unit provenance.

Treat values as sensitive until proven otherwise. Record that a setting is
present, and its source path, rather than its raw value.

## Procedure

1. **Name the exact setting and observation.** Record the service, setting
   key, desired/expected effect, observed effect, time, and how it was
   observed (health check, log, API, config dump). State whether the
   value is a secret; if so, only compare a fingerprint or "set/not set".

2. **Identify the live process and unit.** Use `systemctl status <unit>
   --no-pager` and `systemctl show <unit> -p MainPID,FragmentPath,DropInPaths,
   EnvironmentFiles,ExecStart,User,WorkingDirectory,RootDirectory`. Record
   the main PID, actual executable path (not only a symlink), cwd, and
   whether the unit is active. For a container, start from `podman inspect
   <container>` or the orchestrator's pod spec and record the command,
   mounts, env sources, and config maps.

3. **Use the source-aware systemd view.** Run
   `python3 scripts/diagnostics/systemd_unit_explainer.py <unit>` and
   `systemctl cat <unit> --no-pager`. The `cat` output marks source paths;
   drop-ins in `/etc/systemd/system/<unit>.d/*.conf` and vendor files all
   apply. Record the complete set of files and their order. For settings
   from drop-ins, identify the last-applicable one per the documented rule
   (many systemd settings are last-wins; confirm for this key).

4. **Inspect process arguments and environment without leaking values.**
   Read `/proc/<pid>/cmdline` (replace NULs when displaying),
   `/proc/<pid>/environ`, and `/proc/<pid>/cwd`. Print variable names only
   first (for example by splitting at `=`), and redact values that may be
   secrets. Note CLI flags and any `--config`, env prefix, or application
   profile in the actual command. `ps -ww -p <pid> -o args=` can include a
   token; capture only a redacted excerpt.

5. **Follow the application's config chain.** Read its startup script,
   `EnvironmentFile`, `/etc/default/<name>`, application config includes,
   profile/override files, and deployment templating (Kubernetes ConfigMap/
   Secret references, Helm values, systemd drop-ins). Search for the
   setting **name** only; do not dump entire env files, ConfigMaps, or
   secrets. Record each candidate path and its load order from the vendor
   docs or app code.

6. **Determine the winner.** Apply the documented order to the candidates:
   for example command-line flag, then environment, then local config, then
   application default; for systemd drop-ins use the documented ordering
   and include order. Verify the effective value through the app's read-only
   config/health endpoint or an effective-config viewer (`sshd -T`; `nginx
   -T` tests and dumps the configuration). A file value that is overridden is
   not the winner.
   If the values disagree and you cannot prove precedence, say so.

7. **Report and, if asked, change only the winning layer.** Provide the
   winning path/file and line or key, the load order, and redacted value
   evidence. If a change is requested, make it in the winning source, test
   configuration with the app's native validator, reload/restart only with
   approval, then confirm the effective value again. If the winning source
   is generated by orchestration, change the generator/template, not a
   running pod or ephemeral file.

8. **Guard against drift and hand off.** Note any duplicate definitions that
   should be removed or documented. Record whether the source is in Git,
   CD, or a local hand edit, and who owns it. Update the config owner/repo
   rather than embedding the fix only on one host.

## Verification

The finding is verified when the live process/unit, all candidate sources,
and the app's documented precedence are recorded; one source is named as
the winner with path and line; a native read-only effective-config check
matches the observed behavior; and secret values never appear in the
record. After an approved change, both the effective check and the real
service behavior must pass.

## Failure handling

- **The live process is not the unit you expected:** stop and resolve the
  process/unit mapping; do not edit a file for the wrong service.
- **The precedence rule is undocumented:** report candidates and the gap;
  reproduce with a controlled non-production test. Do not guess which file
  wins.
- **You cannot read `/proc/<pid>/environ`:** record the permission gap and
  use the owner-provided deployment manifest/systemd state; do not dump a
  broader environment.
- **A secret appears in output:** redact it, avoid saving the raw output,
  and follow `credential-exposure-response` if it was exposed beyond the
  controlled session.
- **Changing the winning file does not change behavior:** stop and check
  whether the service was reloaded, whether another generated/overlay path
  exists, and whether the process is caching config. Revert the ineffective
  change before trying another layer.

## Output

Provide:

1. Service/unit/PID, observation, setting name, and whether it is secret.
2. Candidate sources in load order with paths and redacted evidence.
3. Winning source and why (precedence rule), plus effective check result.
4. Any approved change, validation, rollback, and post-change evidence.
5. Remaining drift/duplicate definitions, owners, and next review.
