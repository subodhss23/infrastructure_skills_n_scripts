# Scripts catalogue

This directory contains 51 small, mostly read-only tools, grouped by primary
concern. Start with `--help` on any script. Every Python tool emits JSON with
`--json`; the Bash helpers document their exit codes in their own help.

- [diagnostics](diagnostics/) — first-response host and service checks
- [security](security/) — access, privilege, package and host security evidence
- [containers](containers/) — Kubernetes, GPU, and container checks
- [network](network/) — firewall, DNS, and TLS decisions
- [operations](operations/) — cron, sudo, dnf, reboot, and config contracts
- [governance](governance/) — service catalog, policies, evidence, and cost
- [backup](backup/) — restore evidence coverage
- [agents](agents/) — automation-identity action and permission records
- [automation](automation/) — repeatable lock, wait, and file-state helpers

Each category README contains its file-level catalogue. For installation and
the repository-level maps, see the [main README](../README.md).
