# Diagnostics

Read-only first-response checks for a Linux host or Kubernetes workload.

| Script | Use it to |
| --- | --- |
| [`diagnostic_suite.py`](diagnostic_suite.py) | Run declared OS, memory, disk, systemd, and listener readiness checks. |
| [`disk_detective.py`](disk_detective.py) | Explain block or inode exhaustion and find cleanup candidates. |
| [`oom_autopsy.py`](oom_autopsy.py) | Trace an OOM kill from kernel logs and cgroup counters. |
| [`systemd_unit_explainer.py`](systemd_unit_explainer.py) | Find the unit/drop-in that sets an effective value. |
| [`what_listens.py`](what_listens.py) | Map a listening socket to a process, unit, or container. |

All tools are local evidence collectors. None restarts or edits a service.
