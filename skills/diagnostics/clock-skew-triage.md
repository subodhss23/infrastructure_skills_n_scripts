---
name: clock-skew-triage
description: Triage host clock drift and NTP synchronization failures. Use when TLS/auth/Kerberos errors, log timestamps disagree, or chrony/timesyncd reports an unsynchronized or large-offset clock.
compatibility: Linux host with timedatectl/systemd; chrony or systemd-timesyncd may be present. Read-only first; time or NTP changes need explicit approval.
---

# Clock Skew Triage

Time is shared infrastructure. Check UTC from at least two independent points,
then distinguish a wrong timezone from an unsynchronized clock, an unreachable
time source, and a virtualisation problem. Do not "fix" TLS or auth by
weakening verification.

## Use when / do not use when

Use for a large NTP offset, `NTPSynchronized=no`, certificate not-before /
not-after errors that disagree with the real date, token or Kerberos
authentication failures, or logs whose order is impossible across hosts.

Do not use for a TLS chain/hostname problem without checking time; use
`tls-certificate-triage`. Use `network-path-triage` when NTP packets are
blocked or the route is failing.

## Inputs and preconditions

- Affected host(s), expected UTC/time source, incident window, and impact
  (auth, TLS, logs, scheduled jobs, or database).
- Read access to host time/NTP status and logs; a known-good external time
  reference.
- The approved NTP server names/addresses, network firewall policy, and
  service owner.
- Approval and a change window for any clock step, NTP restart, or server
  change. Time can move forward or backward and break token/job assumptions.

## Procedure

1. **Record UTC and timezone separately.** On each affected host run
   `date -u +'%Y-%m-%dT%H:%M:%S.%N%z'` and `timedatectl` (or read
   `/etc/localtime`). Compare a known-good source's UTC and account for the
   round-trip. A correct timezone display is not proof the UTC clock is right.
   Note whether the process uses host time or a time namespace/container.

2. **Read synchronization state.** Run `timedatectl show` and check
   `NTPSynchronized`. If chrony is active, run `chronyc tracking` and
   `chronyc sources -v` and `chronyc sourcestats -v`; record offset, stratum,
   leap status, source reachability, and last sync. If systemd-timesyncd is
   active, run `systemctl status systemd-timesyncd --no-pager` and
   `timedatectl timesync-status`. If no time client is active, record that.

3. **Check source reachability and policy.** Compare the configured servers
   with the approved list. Check DNS, UDP 123 egress, firewall, and whether
   the servers are reachable from this network. Use
   `python3 scripts/network/dns_path_check.py <ntp-name> --json` for name
   problems and `network-path-triage` for the path. A single reachable source
   is not redundancy.

4. **Check host and virtualisation clues.** Review `systemctl --failed`, kernel
   messages for clock/watchdog warnings, and hypervisor time-sync settings.
   A VM suspended/resumed or live-migrated may jump; check events and
   `dmesg` without dumping large logs. Confirm the hardware RTC policy only
   as read-only evidence (`timedatectl show -p RTCInLocalTZ --value`).

5. **Quantify the impact and rule out timezone.** Record skew magnitude and
   direction over a few minutes; compare auth/TLS logs and uptime/monotonic
   time. Before correcting, note tokens, leases, scheduled jobs, and
   replication state that may be affected by a discontinuous step.

6. **Correct only through the approved time source.** With the service owner,
   restore NTP reachability or fix the configured source, then use the
   distribution's supported time-sync recovery. A manual `date -s` is a last
   resort and requires explicit approval. If a step is necessary, record the
   before/after offset and follow the vendor procedure for chrony/timesyncd;
   do not restart time sync repeatedly while its sources are unreachable.

7. **Verify from independent points.** Require `NTPSynchronized=yes`, normal
   chrony leap status, a small offset, healthy reachable sources, and a
   consistent UTC reading from another host. Re-test the original TLS/auth/
   job symptom and confirm logs now make sense. Watch for a second jump.

8. **Record root cause and follow-up.** Capture NTP sources, offsets before
   and after, source reachability, hypervisor events, approval, and affected
   systems. Add alerting for unsynchronized clocks or missing redundant NTP
   sources if that was the gap.

## Verification

The clock is healthy when the host reports synchronized, the offset is within
the approved tolerance, sources are reachable and redundant, independent UTC
comparisons agree, and the original symptom passes without disabling
security. For large corrections, confirm the service remains healthy after
the time step and document any skipped/duplicated jobs.

## Failure handling

- **No NTP sources are reachable:** do not call the host's time authoritative.
  Record each rejected source and use `network-path-triage`; escalate to the
  network/NTP owner.
- **Only the timezone differs:** change timezone policy via configuration
  management; do not step UTC or restart the clock.
- **A large step may affect auth/jobs:** pause sensitive changes, obtain owner
  approval, and record affected token/job windows before correcting.
- **VM time keeps jumping:** escalate to the hypervisor owner with timestamps
  and events; do not mask the cause with a recurring manual correction.
- **TLS errors persist after the clock is correct:** use
  `tls-certificate-triage`; the certificate/chain may also be bad.

## Output

Provide:

1. Hosts, UTC/timezone readings, incident window, skew magnitude/direction,
   and observed impact.
2. NTP service state, sources/reachability, configuration, and hypervisor clues.
3. Approved correction, before/after offset, and affected auth/job/token window.
4. Verification from independent hosts, original symptom retest, and follow-up.
