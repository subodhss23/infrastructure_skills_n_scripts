# Automation

Small Bash helpers for CI, cron, and reboot workflows.

| Script | Use it to |
| --- | --- |
| [`file-state-snapshot.sh`](file-state-snapshot.sh) | Snapshot hashes/modes/ownership, then verify for content, metadata, or missing-file drift. |
| [`wait-for-http.sh`](wait-for-http.sh) | Poll an HTTP(S) endpoint until an accepted status arrives. |
| [`wait-for-reboot.sh`](wait-for-reboot.sh) | Wait for SSH to return with a different kernel boot ID after reboot. |
| [`with-lock.sh`](with-lock.sh) | Run a command under an atomic lock with optional wait and timeout. |

All take explicit arguments; none schedules itself or remediates on its own.
