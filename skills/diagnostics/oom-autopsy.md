---
name: oom-autopsy
description: Explain a Linux out-of-memory kill from kernel logs and cgroup counters. Use when a process is killed, a container exits, or logs mention OOM, oom-kill, or Killed process. Separates evidence from hypotheses before any memory tuning.
compatibility: Requires Linux and Python 3.12+; RHEL 10 is the reference platform. Kernel journal access is required; use sudo if needed.
---

# OOM Autopsy

## Use when

A process was killed, a container exits unexpectedly, or the kernel journal
mentions `Out of memory`, `oom-kill`, `Killed process`, or `oom_reaper`. Use to
determine what the kernel recorded and what to check next.

## Do not use when

- There is no OOM evidence yet. Exit code 137 can also mean an explicit
  `SIGKILL`; do not label it OOM without evidence.
- The service is still down. Use `service-incident-triage` first to stabilize,
  then return here for the memory analysis.
- You need permission to change limits. This skill explains evidence; it does
  not authorize memory tuning.

## Inputs

- Host and approximate time window. The default window is 24 hours.
- Optional cgroup v2 path, such as `/system.slice/myapp.service`.
- Run from the repository root so `scripts/diagnostics/oom_autopsy.py` is available.

## Procedure

1. **Capture the kernel evidence without changing the system.**

   ```bash
   sudo python3 scripts/diagnostics/oom_autopsy.py --since "24 hours ago"
   ```

   If the failing unit or pids are known, add
   `--cgroup /system.slice/<unit>.service`. Use `--json` for a ticket. For a
   saved journal extract, use `--file <path>`.

2. **If no event appears, verify before concluding there was no OOM.**

   ```bash
   sudo journalctl -k --since "24 hours ago" --no-pager |
     grep -Ei 'out of memory|oom-kill|killed process|oom_reaper'
   ```

   Consider log rotation and the real incident time. If there is still no
   evidence, say so and escalate; do not invent a cause.

3. **Read the matched event fields.** Note process name and pid, UID,
   constraint (for example `CONSTRAINT_MEMCG`), cgroup, anon-rss, file-rss, and
   timestamp. `MEMCG` or a cgroup path points to a cgroup limit; a host-wide
   event may involve system memory or a memory policy.

4. **Inspect the relevant cgroup counters and configured limits.**

   ```bash
   systemctl show <unit> -p MemoryCurrent,MemoryPeak,MemoryHigh,MemoryMax
   ```

   The script reads cgroup v2 `memory.events`, `memory.current`, `memory.peak`,
   and `memory.max` when it can find them. If the cgroup path is uncertain,
   stop and confirm it from the unit or container runtime. A single sample
   cannot prove a leak.

5. **Distinguish the evidence from the hypothesis.** State what the kernel
   recorded, then compare with recent workload changes, a traffic or batch
   spike, deployment changes, and memory growth over time. Do not call it a
   leak without a growth trend. Do not assume the biggest process is the cause.

6. **Propose one scoped next step and obtain approval.** Options may include
   reducing a workload, fixing unbounded caching, setting memory requests, or
   raising a limit after checking node headroom. A limit increase without an
   explanation merely postpones the failure. Never change limits, restart
   services, or drop caches as an automatic part of this skill.

7. **Verify after an approved change.** Re-run the same command for a new time
   window and confirm that `memory.events` `oom_kill` does not keep increasing.
   Check service-level latency, error rate, and memory peak, not only one
   process's RSS.

## Failure handling

- Journal unavailable or permission denied: report that gap and ask for
  authorized access. Do not guess from exit codes alone.
- Event present but cgroup missing: report the event and leave limit
  recommendations provisional until the cgroup is confirmed.
- Repeated kills during remediation: escalate immediately to the service and
  platform owners; preserve the latest journal lines.

## Output

Summarize the window, evidence, affected process and cgroup, relevant memory
figures, confirmed facts, hypotheses that remain unproven, the approved next
step, and verification results.

The companion read-only tool is `scripts/diagnostics/oom_autopsy.py`.
