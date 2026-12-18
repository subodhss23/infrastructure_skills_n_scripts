---
name: kernel-crash-triage
description: Triage a kernel panic, oops, hang, or unexpected reboot and preserve its crash evidence. Use after a host reboots unexpectedly, when a vmcore or pstore dump exists, or before contacting the vendor about a kernel crash.
compatibility: RHEL 10 with kdump, pstore, journald, and crash tooling where present. Requires console access and vendor/support escalation path.
---

# Kernel Crash Triage

A crash dump is evidence. Preserve it before rebooting, replacing kernels, or
changing drivers. "The server rebooted" is not a diagnosis; boot and kernel
history, the vmcore, and recent change context are what make a report
actionable.

## Use when / do not use when

Use after a kernel panic, oops, hung task, unexpected reboot, or a visible
`/var/crash`/pstore dump. It is also the first pass before opening a vendor
case.

Do not use for an ordinary service crash, an OOM kill (use `oom-autopsy`), or
a boot failure without a crash (use `rhel-boot-failure-recovery`). A hardware
or storage error may need the platform owner immediately; do not force the
case into a kernel bug.

## Inputs and preconditions

- Hostname, owner, crash time, uptime, boot history, and recent changes
  (kernel, driver, firmware, microcode, hypervisor, storage, configuration).
- Console/serial log or BMC event log if available.
- `kdump` state, `/var/crash` contents, pstore data, and the kernel package
  history.
- A debug kernel/vmlinux matching the crashed kernel if installed; do not
  assume a symbol file matches a different version.
- Vendor case or support contract, and a place to upload the vmcore without
  exposing credentials.

Do not delete or overwrite the vmcore. Do not run destructive crash-analysis
commands directly on the only copy. Use a copied vmcore when tools may write.

## Procedure

1. **Secure the evidence before another boot.** Record `uname -a`, uptime, and
   `/proc/cmdline`. List `/var/crash`, `/sys/fs/pstore`, and any serial
   console logs. Copy the vmcore to approved storage with a checksum and
   preserve the original. Do not clear `/var/crash` or reboot a host that
   has not yet preserved its dump.

2. **Establish the boot timeline.** Use `journalctl --list-boots`,
   `journalctl -b -1 -k --no-pager`, and `journalctl -b -1 -p err --no-pager`
   to read the previous boot. Record the boot that crashed, the boot after
   it, kernel versions, and any crash signature. If persistent journal is
   absent, state that evidence gap rather than inferring.

3. **Check the dump path.** Run `kdumpctl status` or the host's configured
   kdump service, inspect `cat /proc/cmdline` for the crashkernel reservation
   and kernel settings, and verify whether the crashed kernel's
   debug symbols are installed. Record whether a dump was captured and
   whether `pstore` contains remnants. Missing kdump is itself a finding.

4. **Examine the vmcore with matching symbols.** When `crash` and a matching
   `vmlinux` are available, open the copy and collect at least the panic
   message, backtrace, loaded modules, CPU state, and mount/process context.
   The vendor may require `bt`, `log`, `mod`, `ps`, and `sys`. Do not paste
   memory contents containing secrets into a broad ticket. If the tool or
   symbols are unavailable, upload the preserved dump and say what is
   unverified.

5. **Correlate with change and hardware evidence.** Check
   `rpm -q kernel`, `dnf history`, bootloader entries, module versions, and
   the host's recent firmware, driver, storage, and hypervisor changes. Look
   for hardware events in the BMC/serial log. Do not assume "hardware
   failure" or "kernel bug" without a signal specific to that conclusion.

6. **Stabilize only after evidence is safe.** If a known-bad kernel or driver
   is implicated, boot the previous known-good kernel with owner approval
   and record which kernel is now running. Avoid changing several variables
   at once. If hardware errors are present, isolate the host and contact the
   platform owner before more boot attempts.

7. **Open a vendor case with a complete packet.** Include host/platform,
   source kernel, firmware, driver versions, exact panic text or backtrace,
   vmcore path/checksum, recent-change timeline, reproduction attempts, and
   troubleshooting already done. Ask for the next diagnostic or required
   debug package, with an owner and deadline.

8. **Verify stabilization and track recurrence.** Confirm the host runs the
   approved kernel and passes real service checks; record uptime and
   monitoring for the agreed observation period. If a crash recurs, preserve
   the new dump separately and link it to the case. Do not close the incident
   solely because the host booted.

## Verification

The crash is triaged when the dump and original console evidence are
preserved with checksums, the crash kernel and timeline are recorded, the
analysis state (symbols/tool missing or available) is explicit, the host is
running a known-supported kernel under monitoring, and a vendor case or
internal owner owns the unresolved root cause. Absence of a recurrence
without an explanation is not a root-cause proof.

## Failure handling

- **No dump exists:** do not fabricate a cause. Record `kdump` status,
  configure it only as an approved follow-up, and escalate with available
  console evidence.
- **The dump is corrupt or symbols do not match:** preserve both and state
  the mismatch. Do not switch to an unrelated kernel's symbols.
- **Repeated crashes on the same host:** stop rebooting it in a loop;
  isolate it, preserve each dump, and escalate to platform/vendor support.
- **Evidence suggests storage or hardware:** stop kernel tuning and contact
  the platform owner; retain logs and part/device identifiers.
- **Tool access would expose secrets:** use the vendor's secure upload path
  and redact only proven non-evidence fields; record what was redacted.

## Output

Provide:

1. Host, crash time, previous and current kernel, uptime, and owner.
2. Dump location, checksum, pstore status, console log status.
3. Timeline and likely subsystem/signature; facts versus hypotheses.
4. Commands used and results, including missing symbols/tools.
5. Stabilization action, vendor case/reference, observation period, and
   remaining questions.
