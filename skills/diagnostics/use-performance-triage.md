---
name: use-performance-triage
description: Triage a slow Linux host or service with the USE method (utilization, saturation, errors) across CPU, memory, disk, and network. Use when latency rises or a service feels slow but is not down. Measure first, propose one testable change, and verify it.
compatibility: Requires Linux procfs and Python 3.12+. RHEL 10 is the reference platform. sysstat, perf, or other optional tools are checked before use.
---

# USE Performance Triage

## Use when

A service is slow or inconsistent, latency has increased, throughput dropped,
or a host shows high load without an obvious outage. The method is
Utilization, Saturation, and Errors for each resource.

## Do not use when

- The service is unavailable to users. Stabilize first with
  `service-incident-triage`.
- The symptom is a suspected compromised host. Use incident and security
  response first.
- You have no observable symptom or baseline. Define one before tuning.

## Inputs

- Affected host, service, and workload. If possible, the cgroup or systemd unit
  and the time window when it is slow.
- One symptom with a number, such as p95 latency, error rate, or throughput.
- Run from the repository root. This skill is read-only until a change is
  approved.

## Procedure

1. **Write down the symptom and baseline.** Capture the time window, affected
   users or requests, and the metric that is worse. Do not start with a
   favourite tuning parameter.

2. **Check scope and recent events.**

   ```bash
   date -Is
   uptime
   systemctl status --no-pager <unit>
   journalctl -u <unit> --since "30 minutes ago" --no-pager -n 80
   ```

   Note deployments, restarts, cron jobs, batch work, or traffic changes in the
   same window. A correlation is a lead, not proof.

3. **Sample pressure and saturation.**

   ```bash
   cat /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io
   vmstat 1 5
   pidstat 1 5                 # if sysstat is installed
   ```

   If `/proc/pressure` or a tool is missing, report that limitation instead of
   inventing a measurement.

4. **Use the same method for each resource.**

   - **CPU:** `mpstat -P ALL 1 5`; check run queue, steal time, per-process CPU,
     cgroup throttling, and CPU pressure.
   - **Memory:** `free -b`; `ps -eo pid,comm,rss,%mem --sort=-rss | head -n 15`;
     cgroup `memory.current` and `memory.events`; memory pressure.
   - **Disk:** `iostat -xz 1 5`; `df -h`; `df -i`; check per-device util,
     await, queue size, and I/O pressure. Do not confuse capacity with speed.
   - **Network:** `ss -s`; `ip -s link`; `sar -n DEV 1 5` if available; inspect
     retransmits, drops, and socket queue growth on the relevant interface.

5. **Identify the binding constraint.** Report utilization, saturation, and
   errors for each resource, then name the smallest set of facts that explains
   the symptom. Example: "CPU is 35% but iowait and I/O pressure are high;
   disk latency is the likely bottleneck." Separate likely from proven.

6. **Correlate with the workload.** Check the largest consumer's cgroup and
   recent change history. Ask whether it is legitimate demand, a leak, a noisy
   neighbour, or a lost cache. Do not blame a process without attribution.

7. **Propose one reversible change and obtain approval.** Change one variable,
   under the same workload, then repeat the same measurements. Never use
   benchmark load or production sysctl changes without an approved window.
   Revert if the symptom does not improve or a guardrail regresses.

## Verification

Re-run the same command set for the same window. The service owner must confirm
the original symptom improved. Report before/after values and any trade-off
(for example, lower latency but higher memory).

## Failure handling

- If an optional tool is missing, record the gap and use a documented `/proc`
  fallback. Do not pretend the measurement exists.
- If a change does not improve the symptom, revert it and return to the
  evidence instead of stacking another change.
- If it harms a guardrail such as error rate, memory, or saturation, revert
  immediately and escalate to the service owner.

## Stop conditions

- No baseline or telemetry: collect it before acting.
- Another team's workload or a scheduled batch dominates: escalate rather than
  changing their job.
- Pressure points to hardware errors: stop tuning and engage the platform or
  hardware owner.

## Output

Report the symptom, window, workload, a small USE table, the leading
hypothesis, the approved experiment, before/after results, and the remaining
risk.
