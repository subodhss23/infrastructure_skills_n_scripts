# Diagnostics skills

First-response and orientation procedures for a Linux host or service.

| Skill | Use when |
| --- | --- |
| [`config-precedence-finder.md`](config-precedence-finder.md) | A setting does not match the file you edited, or multiple layers conflict. |
| [`clock-skew-triage.md`](clock-skew-triage.md) | Host clocks disagree or NTP reports an unsynchronized or large-offset clock. |
| [`disk-full-emergency.md`](disk-full-emergency.md) | Blocks or inodes are exhausted and a service cannot write. |
| [`oom-autopsy.md`](oom-autopsy.md) | A process or container was killed and memory pressure is suspected. |
| [`systemd-unit-debug.md`](systemd-unit-debug.md) | A unit failed, restarted, or ignores an override. |
| [`unknown-host-orientation.md`](unknown-host-orientation.md) | You have just logged in to an unfamiliar host and need a read-only handoff. |
| [`use-performance-triage.md`](use-performance-triage.md) | A host or service is slow; apply utilization, saturation, and errors. |
