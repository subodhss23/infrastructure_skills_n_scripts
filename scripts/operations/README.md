# Operations

Small helpers for cron, sudo, dnf, reboot, and configuration readiness.

| Script | Use it to |
| --- | --- |
| [`config_contract_check.py`](config_contract_check.py) | Check env/JSON keys and types against a contract without printing values. |
| [`cron_explainer.py`](cron_explainer.py) | Show the next cron or systemd-calendar runs with timezone/DST awareness. |
| [`dnf_update_impact.py`](dnf_update_impact.py) | Preview pending dnf updates and restart/reboot hints. |
| [`reboot_preflight.py`](reboot_preflight.py) | Collect sessions, systemd, package, and cluster-drain blockers. |
| [`sudo_policy_explainer.py`](sudo_policy_explainer.py) | Explain effective sudo rules and flag broad grants. |

Run with `--help` before use; `reboot_preflight.py` is a preflight, not a reboot.
