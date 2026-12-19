<p align="center">
  <img alt="Python 3.12+" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-0ea5e9?style=for-the-badge">
  <a href="https://www.npmjs.com/package/infrastructure_skills_n_scripts"><img alt="Install with npx" src="https://img.shields.io/badge/npx-infrastructure__skills__n__scripts-CB3837?style=for-the-badge&logo=npm"></a>
  <img alt="288 tests passing" src="https://img.shields.io/badge/tests-288%20passing-22c55e?style=for-the-badge">
  <img alt="Read-only" src="https://img.shields.io/badge/mode-read--only-8b5cf6?style=for-the-badge">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0f172a?style=for-the-badge">
</p>

<p align="center">
  <a href="#install-for-coding-agents"><b>Install</b></a> &nbsp;·&nbsp;
  <a href="#quick-start"><b>Quick start</b></a> &nbsp;·&nbsp;
  <a href="#five-diagnostics"><b>Diagnostics</b></a> &nbsp;·&nbsp;
  <a href="#ten-security-and-hardening-diagnostics"><b>Hardening</b></a> &nbsp;·&nbsp;
  <a href="#ten-more-change-and-evidence-gates"><b>Gates</b></a> &nbsp;·&nbsp;
  <a href="#nine-more-upgrade-and-risk-checks"><b>Risk</b></a> &nbsp;·&nbsp;
  <a href="#five-more-everyday-diagnostics"><b>More</b></a> &nbsp;·&nbsp;
  <a href="#forty-eight-operator-skills"><b>Operator skills</b></a> &nbsp;·&nbsp;
  <a href="#trust-but-verify"><b>Verification</b></a>
</p>

# Infrastructure Field Kit

**Stop guessing. Start with evidence.**

Production is weird. A port has no owner. A disk reports 100%. A pod sits
`Pending` while the scheduler event disappears into noise. You want one answer
before you touch anything.

This is that first move: 46 read-only Python diagnostics and gates, 5 small
Bash automation helpers, and 48 operator skills that tell a person — or an AI
agent — what to verify before changing a system.

**No daemon. No third-party Python dependencies. No automatic remediation.**

## Install for coding agents

The repo ships a zero-dependency npm installer. It turns the categorized
skill source files into standard Agent Skills packages during installation.

Install all 48 skills globally for Claude Code and Codex:

```bash
npx infrastructure_skills_n_scripts -g
```

Requires Node.js 18+. Without `-g` it installs in the current project.
Global installs write:

- Claude Code skills: `~/.claude/skills/<name>/SKILL.md`
- Codex (and other `.agents/skills` readers): `~/.agents/skills/<name>/SKILL.md`
- helper scripts: `~/.local/share/infrastructure_skills_n_scripts/scripts/`

The installer rewrites the helpers' paths so the installed skills work from
any working directory. Useful options:

```bash
npx infrastructure_skills_n_scripts --list
npx infrastructure_skills_n_scripts --category security -g
npx infrastructure_skills_n_scripts --agent claude-code --skill 'sshd-*' -g
npx infrastructure_skills_n_scripts --dry-run
npx infrastructure_skills_n_scripts --uninstall -g
```

`--agent` accepts `claude-code`, `codex`, or `all`; the default is both.
Restart or reload the agent, then use `/skills` (Claude Code), `/skills`, or
`$<skill-name>` (Codex).

If npm does not have the initial staged release yet, run the same installer
from a repository checkout:

```bash
node bin/infrastructure-skills.js -g
```

### Maintainer publishing

The npm package is published through npm's staged-publishing flow:

```bash
npm stage publish
npm stage list infrastructure_skills_n_scripts
npm stage approve <stage-id>
```

Approval requires two-factor authentication. A dedicated publish token may be
scoped to **Read and write (publish and stage)** when direct `npm publish` is
needed. The initial first version also creates npm's temporary public
`0.0.0-stage` placeholder until the staged package is approved.

## Quick start

Clone or copy the repository, then run from its root:

```bash
python3 scripts/diagnostics/what_listens.py --help
sudo python3 scripts/diagnostics/what_listens.py
sudo python3 scripts/diagnostics/disk_detective.py /
python3 scripts/diagnostics/systemd_unit_explainer.py sshd.service
sudo python3 scripts/diagnostics/oom_autopsy.py --since "24 hours ago"
python3 scripts/containers/kubectl_pending_why.py <pod> -n <namespace>
python3 scripts/governance/iac_plan_risk_report.py plan.json --fail-on high
sudo python3 scripts/security/sshd_policy_audit.py
python3 scripts/operations/cron_explainer.py "*/15 * * * *" --timezone UTC
python3 scripts/network/cert_chain_explainer.py example.com
```

Python 3.12+ for the Python tools; Bash 5.2 is the RHEL 10 reference shell.
Every Python tool supports `--json`; the Bash helpers document their flags
and exit codes in `--help`. Some tools use native utilities such as
`firewall-cmd`, `kubectl`, `curl`, or `dnf`.

## Five diagnostics

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 01 | [`what_listens.py`](scripts/diagnostics/what_listens.py) | Which process, systemd unit, or container owns this port? | Linux `/proc`; `sudo` for full ownership |
| 02 | [`disk_detective.py`](scripts/diagnostics/disk_detective.py) | Where did the blocks or inodes go? | Linux; `journalctl` optional |
| 03 | [`oom_autopsy.py`](scripts/diagnostics/oom_autopsy.py) | What did the kernel record when it killed that process? | systemd journal; cgroup v2 optional |
| 04 | [`systemd_unit_explainer.py`](scripts/diagnostics/systemd_unit_explainer.py) | Which unit or drop-in set the effective value? | systemd |
| 05 | [`kubectl_pending_why.py`](scripts/containers/kubectl_pending_why.py) | Why is this pod Pending, and what should I check next? | `kubectl`; cluster read access |

### What the output looks like

Example from the fixture suite — your host, addresses, and PIDs will differ.

```text
$ sudo python3 scripts/diagnostics/what_listens.py
Listening sockets on prod-api-01

PROTO  ADDRESS      PID   PROCESS   UNIT / CONTAINER
tcp    0.0.0.0:22   1342  sshd      sshd.service
tcp    0.0.0.0:443  2177  nginx     edge-proxy.service
tcp6   [::]:5432    902   postgres  postgres.service

3 socket(s); 3 mapped to a visible process.
```

Every script does one job, emits a compact human summary, and fails with a
clear message when its required OS interface is missing. The tool never repairs
anything.

## Ten security and hardening diagnostics

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 06 | [`firewall_explain.py`](scripts/network/firewall_explain.py) | Which firewalld entry allows this port — or is none present? | firewalld / `firewall-cmd` |
| 07 | [`iac_plan_risk_report.py`](scripts/governance/iac_plan_risk_report.py) | Does this plan replace stateful data or widen access? | plan JSON from `terraform show -json` |
| 08 | [`secure_boot_attestation.py`](scripts/security/secure_boot_attestation.py) | Is Secure Boot, lockdown, and module-signing evidence healthy? | UEFI host; `mokutil` optional |
| 09 | [`k8s_workload_privilege_audit.py`](scripts/containers/k8s_workload_privilege_audit.py) | Which pods use privileged or host-level access? | `kubectl`; cluster read access |
| 10 | [`package_repo_trust_audit.py`](scripts/security/package_repo_trust_audit.py) | Do enabled dnf repositories enforce signatures and HTTPS? | `/etc/yum.repos.d` |
| 11 | [`ssh_host_key_audit.py`](scripts/security/ssh_host_key_audit.py) | Did a host key change, vanish, or use a legacy algorithm? | `ssh-keyscan`; authorized hosts |
| 12 | [`dnf_update_impact.py`](scripts/operations/dnf_update_impact.py) | What updates, core packages, and reboot hints are pending? | `dnf`; `needs-restarting` optional |
| 13 | [`sshd_policy_audit.py`](scripts/security/sshd_policy_audit.py) | Does effective sshd configuration match the policy? | `sshd` or saved `sshd -T` output |
| 14 | [`selinux_label_drift.py`](scripts/security/selinux_label_drift.py) | Which files would `restorecon` relabel? | policycoreutils |
| 15 | [`root_ca_trust_audit.py`](scripts/security/root_ca_trust_audit.py) | Did a trusted root change, expire, or use a weak key? | a PEM CA bundle |

## Five more everyday diagnostics

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 16 | [`cron_explainer.py`](scripts/operations/cron_explainer.py) | When does this cron or systemd timer run next — with DST? | cron expression or crontab; systemd-analyze for timers |
| 17 | [`sudo_policy_explainer.py`](scripts/operations/sudo_policy_explainer.py) | What can this user run with sudo, and which grants are risky? | `sudo -l -U` access or saved output |
| 18 | [`dns_path_check.py`](scripts/network/dns_path_check.py) | Do recursive and authoritative DNS answers agree? | `dig`; `/etc/resolv.conf` |
| 19 | [`cert_chain_explainer.py`](scripts/network/cert_chain_explainer.py) | What chain is served, and is it valid for this host? | `openssl`; optional local cert/key |
| 20 | [`reboot_preflight.py`](scripts/operations/reboot_preflight.py) | What could make a reboot unsafe right now? | systemctl, loginctl/who, optional kubectl |

## Seven control-plane and security checks

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 21 | [`service_catalog_lint.py`](scripts/governance/service_catalog_lint.py) | Is every service owned, linked, tiered, and in the catalog? | TOML service catalog |
| 22 | [`config_contract_check.py`](scripts/operations/config_contract_check.py) | Does this env match the service's required keys and types? | contract JSON + env or JSON |
| 23 | [`change_impact_report.py`](scripts/governance/change_impact_report.py) | Which services and owners are affected by this change? | service catalog |
| 24 | [`vuln_exception_ledger.py`](scripts/security/vuln_exception_ledger.py) | Are risk exceptions owned, approved, scoped, and unexpired? | JSON or TOML ledger |
| 25 | [`privileged_access_evidence.py`](scripts/security/privileged_access_evidence.py) | Who has root, sudo, keys, SUID, or file capabilities? | Linux host files; optional getcap |
| 26 | [`capacity_quota_gate.py`](scripts/containers/capacity_quota_gate.py) | Does this request fit Kubernetes quota headroom? | ResourceQuota JSON or kubectl |
| 27 | [`break_glass_grant_ledger.py`](scripts/security/break_glass_grant_ledger.py) | Are emergency grants approved, unexpired, and revoked with evidence? | JSON or TOML grant ledger |

## Ten more change and evidence gates

These consume normalized JSON or TOML exports and return an allow/deny or
evidence-coverage decision. They never deploy, page, restore, or change a
tracker.

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 28 | [`deploy_policy_gate.py`](scripts/governance/deploy_policy_gate.py) | Should this deployment proceed now? | policy and state JSON |
| 29 | [`release_evidence_bundle.py`](scripts/governance/release_evidence_bundle.py) | Is the release evidence complete from commit to post-deploy? | release evidence JSON |
| 30 | [`postmortem_action_check.py`](scripts/governance/postmortem_action_check.py) | Are postmortem actions owned, due, and verified? | action tracker JSON or TOML |
| 31 | [`oncall_coverage_check.py`](scripts/governance/oncall_coverage_check.py) | Is tier-1/2 on-call coverage complete and escalatable? | service catalog + rotation export |
| 32 | [`restore_evidence_coverage.py`](scripts/backup/restore_evidence_coverage.py) | Do in-scope services have current passing restore evidence? | catalog + evidence JSON |
| 33 | [`secret_ownership_inventory.py`](scripts/security/secret_ownership_inventory.py) | Which secrets are unowned, stale, expired, or shared? | secret metadata JSON |
| 34 | [`cost_allocation_lint.py`](scripts/governance/cost_allocation_lint.py) | Is spend allocated to an owner and cost center? | billing/inventory JSON |
| 35 | [`canary_health_gate.py`](scripts/governance/canary_health_gate.py) | Does the canary meet thresholds with enough samples? | canary and baseline summaries |
| 36 | [`eol_exposure_register.py`](scripts/governance/eol_exposure_register.py) | Which components are EOL or approaching it? | lifecycle inventory JSON |
| 37 | [`agent_permission_inventory.py`](scripts/agents/agent_permission_inventory.py) | Which agent credentials are stale, unused, or over-scoped? | agent metadata JSON |

## Nine more upgrade and risk checks

| # | Tool | The question it answers | Needs |
| ---: | --- | --- | --- |
| 38 | [`diagnostic_suite.py`](scripts/diagnostics/diagnostic_suite.py) | What are this host's basic read-only readiness signals? | Linux `/proc`, disk, systemd, ss |
| 39 | [`alert_contract_lint.py`](scripts/governance/alert_contract_lint.py) | Do alerts have an owner, action, runbook, severity, and route? | catalog + alert contract JSON |
| 40 | [`slo_contract_lint.py`](scripts/governance/slo_contract_lint.py) | Do tier-1/2 services declare an SLI, SLO, window, and budget links? | catalog + contract JSON |
| 41 | [`training_drain_gate.py`](scripts/containers/training_drain_gate.py) | Which training jobs are safe to drain? | node job snapshot JSON |
| 42 | [`k8s_upgrade_readiness.py`](scripts/containers/k8s_upgrade_readiness.py) | Is this Kubernetes upgrade ready? | normalized upgrade snapshot JSON |
| 43 | [`cloud_iam_privilege_diff.py`](scripts/security/cloud_iam_privilege_diff.py) | What new cloud privileges did this policy change add? | before/after IAM snapshots |
| 44 | [`k8s_rbac_risk_paths.py`](scripts/containers/k8s_rbac_risk_paths.py) | Which RBAC paths reach secrets, pods, or cluster-admin? | RBAC + workload snapshot JSON |
| 45 | [`agent_action_timeline.py`](scripts/agents/agent_action_timeline.py) | What did this agent do in the time window? | exported event JSON |
| 46 | [`affected_artifact_blast_radius.py`](scripts/security/affected_artifact_blast_radius.py) | Which workloads and hosts are affected by this artifact? | SBOM/inventory JSON |

## Bash automation helpers

These small, explicit helpers are useful in CI, cron, and reboot workflows.
They do not run a scheduler or change a service by themselves. The container
signal test corresponds to assessment candidate #48.

| Script | What it automates |
| --- | --- |
| [`wait-for-http.sh`](scripts/automation/wait-for-http.sh) | Poll an HTTP(S) endpoint until it returns an accepted status, with a bounded timeout. |
| [`wait-for-reboot.sh`](scripts/automation/wait-for-reboot.sh) | Capture a remote boot ID, then wait for SSH to return with a different one after reboot. |
| [`with-lock.sh`](scripts/automation/with-lock.sh) | Run a command under an atomic lock, optional wait, and timeout so cron jobs do not overlap. |
| [`file-state-snapshot.sh`](scripts/automation/file-state-snapshot.sh) | Snapshot file hashes, modes, and ownership, then detect content, metadata, or missing-file drift. |
| [`signal-handling-test.sh`](scripts/containers/signal-handling-test.sh) | Start a container, send SIGTERM, assert its exit code, and clean up. |

## Forty-eight operator skills

Facts still need judgment. Each skill is a categorized Markdown file with:

`trigger` · `inputs` · `numbered procedure` · `verification` · `stop conditions` · `output`

Use them yourself or hand them to an AI agent. They say what to check, what to
leave alone, and when to ask for approval.

| # | Skill | Start here when… |
| ---: | --- | --- |
| 01 | [`disk-full-emergency.md`](skills/diagnostics/disk-full-emergency.md) | Blocks or inodes are exhausted and a service cannot write. |
| 02 | [`oom-autopsy.md`](skills/diagnostics/oom-autopsy.md) | A process or container was killed and OOM is suspected. |
| 03 | [`systemd-unit-debug.md`](skills/diagnostics/systemd-unit-debug.md) | A unit is failed, restarting, or ignoring your override. |
| 04 | [`k8s-pending-pod-triage.md`](skills/containers/k8s-pending-pod-triage.md) | A pod cannot be scheduled. |
| 05 | [`use-performance-triage.md`](skills/diagnostics/use-performance-triage.md) | A host or service is slow; apply Utilization, Saturation, Errors. |
| 06 | [`service-incident-triage.md`](skills/incident-response/service-incident-triage.md) | An alert fires or a service is down and you need first-response evidence. |
| 07 | [`rhel-package-update-safety.md`](skills/operations/rhel-package-update-safety.md) | Pending dnf updates or a kernel update need a safe maintenance plan. |
| 08 | [`selinux-denial-triage.md`](skills/security/selinux-denial-triage.md) | An AVC denial or unexpected SELinux context blocks a service. |
| 09 | [`host-access-review.md`](skills/security/host-access-review.md) | You need a privileged-access review of a Linux host. |
| 10 | [`credential-exposure-response.md`](skills/security/credential-exposure-response.md) | A credential may have leaked and needs containment and rotation. |
| 11 | [`cloud-iam-access-review.md`](skills/security/cloud-iam-access-review.md) | Cloud roles, trust policies, keys, or wildcard grants need an owner review. |
| 12 | [`break-glass-access.md`](skills/security/break-glass-access.md) | An incident needs temporary elevated access with approval and an expiry. |
| 13 | [`k8s-rbac-review.md`](skills/security/k8s-rbac-review.md) | Someone asks who can read secrets, create pods, or reach cluster-admin. |
| 14 | [`compromised-agent-containment.md`](skills/agents/compromised-agent-containment.md) | An agent with tool credentials may be acting for an attacker. |
| 15 | [`supply-chain-incident-response.md`](skills/security/supply-chain-incident-response.md) | A dependency, package, image, or build artifact is compromised. |
| 16 | [`agent-file-change-control.md`](skills/agents/agent-file-change-control.md) | Before an agent edits, deletes, or changes permissions of files. |
| 17 | [`sshd-change-safety.md`](skills/security/sshd-change-safety.md) | An sshd change needs validation without locking out the administrator. |
| 18 | [`host-decommission.md`](skills/operations/host-decommission.md) | A host is being retired and dependencies, data, and wipe evidence must be settled. |
| 19 | [`rhel-boot-failure-recovery.md`](skills/operations/rhel-boot-failure-recovery.md) | A RHEL host will not boot and console-led recovery is needed. |
| 20 | [`rhel-major-upgrade-readiness.md`](skills/operations/rhel-major-upgrade-readiness.md) | A RHEL major-version upgrade needs a supported, rehearsed gate. |
| 21 | [`kernel-crash-triage.md`](skills/incident-response/kernel-crash-triage.md) | A host had a kernel panic, oops, or unexpected reboot with a dump. |
| 22 | [`gpu-node-admission.md`](skills/containers/gpu-node-admission.md) | A new or repaired GPU node must prove itself before scheduling. |
| 23 | [`vulnerability-exception-review.md`](skills/security/vulnerability-exception-review.md) | A CVE finding needs a time-boxed risk acceptance review. |
| 24 | [`slo-and-alert-review.md`](skills/governance/slo-and-alert-review.md) | An SLI, SLO, error budget, or paging alert needs an actionability review. |
| 25 | [`backup-restore-drill.md`](skills/backup/backup-restore-drill.md) | A backup must be restored at application level and its RTO/RPO proven. |
| 26 | [`compromised-host-triage.md`](skills/incident-response/compromised-host-triage.md) | A host is suspected compromised and volatile evidence must be preserved. |
| 27 | [`network-change-safety.md`](skills/network/network-change-safety.md) | A firewall, routing, DNS, LB, or ACL change could cut off access. |
| 28 | [`kubernetes-upgrade-readiness.md`](skills/containers/kubernetes-upgrade-readiness.md) | A cluster or node-pool upgrade needs compatibility and rollback gates. |
| 29 | [`agent-access-review.md`](skills/agents/agent-access-review.md) | An agent's identity, tools, secrets, or approval boundaries need review. |
| 30 | [`threat-model-new-service.md`](skills/security/threat-model-new-service.md) | A new service or trust boundary needs a STRIDE threat model. |
| 31 | [`post-incident-review.md`](skills/incident-response/post-incident-review.md) | An incident needs a blameless timeline and owned follow-up actions. |
| 32 | [`capacity-planning-review.md`](skills/governance/capacity-planning-review.md) | Demand growth and the earliest binding capacity limit need a forecast. |
| 33 | [`unknown-host-orientation.md`](skills/diagnostics/unknown-host-orientation.md) | You are on an unfamiliar Linux host and need a read-only 15-minute handoff. |
| 34 | [`dns-failure-triage.md`](skills/network/dns-failure-triage.md) | A name fails to resolve or returns inconsistent answers. |
| 35 | [`safe-reboot.md`](skills/operations/safe-reboot.md) | A planned host reboot needs blockers cleared and boot health proven. |
| 36 | [`runbook-from-incident.md`](skills/incident-response/runbook-from-incident.md) | A resolved incident should become a tested, owned runbook. |
| 37 | [`config-precedence-finder.md`](skills/diagnostics/config-precedence-finder.md) | The effective setting does not match the file you edited. |
| 38 | [`terraform-change-review.md`](skills/iac/terraform-change-review.md) | A Terraform/OpenTofu plan needs replacement, IAM, network, and rollback review. |
| 39 | [`terraform-state-recovery.md`](skills/iac/terraform-state-recovery.md) | A state lock, missing object, or address mismatch needs controlled diagnosis. |
| 40 | [`ansible-change-safety.md`](skills/iac/ansible-change-safety.md) | An Ansible role or playbook is about to change production hosts. |
| 41 | [`ansible-failure-triage.md`](skills/iac/ansible-failure-triage.md) | An Ansible task failed, a host is unreachable, or a rerun is not idempotent. |
| 42 | [`backup-repository-health.md`](skills/backup/backup-repository-health.md) | A backup repository needs integrity, key, retention, and offsite review. |
| 43 | [`network-path-triage.md`](skills/network/network-path-triage.md) | A connection, loss, latency, or asymmetric-path issue needs hop-by-hop evidence. |
| 44 | [`tls-certificate-triage.md`](skills/network/tls-certificate-triage.md) | A TLS handshake fails or a certificate is expired, mismatched, untrusted, or incomplete. |
| 45 | [`k8s-node-notready-triage.md`](skills/containers/k8s-node-notready-triage.md) | A Kubernetes node reports `Ready False` or `Unknown`. |
| 46 | [`pod-crashloop-triage.md`](skills/containers/pod-crashloop-triage.md) | A pod is in `CrashLoopBackOff` or a container repeatedly restarts. |
| 47 | [`clock-skew-triage.md`](skills/diagnostics/clock-skew-triage.md) | Host clocks disagree or NTP reports an unsynchronized or large-offset clock. |
| 48 | [`oncall-shift-handoff.md`](skills/governance/oncall-shift-handoff.md) | An on-call shift is starting, ending, or moving to another person. |

The script owns the mechanics. The skill owns the decision.

## Design rules

- **Safe by default.** Diagnostics are read-only; automation helpers act only
  on the command or target you pass and never remediate on their own.
  Baseline and manifest files are written only with an explicit flag.
- **Evidence before action.** Observations are separated from hypotheses. If
  the evidence is missing, the skill says so.
- **Human- and machine-readable.** Python tools emit compact text plus `--json`;
  Bash helpers print concise text and use explicit exit codes.
- **Small enough to audit.** One file per tool, standard library only, no
  daemon, no telemetry, no hidden state.
- **RHEL 10 first, portable where it is cheap.** Linux interfaces and clear
  errors when a required facility is unavailable.
- **Honest about limits.** Parser tests are not a substitute for a target-host
  smoke test.

> **The rule: explain first, change second, verify always.**

## Trust, but verify

```bash
python3 -m unittest discover -s tests -v
```

**288 tests pass** with no third-party dependencies. The suite covers parser
fixtures, socket and cgroup joins, cgroup memory evidence, filesystem
accounting, condition classification, security checks, and CLI metadata.

The development host used for this release is macOS. For a real Linux check,
there is a RHEL 10 Podman smoke harness:

```bash
bash tests/integration/rhel10-smoke.sh --help
bash tests/integration/rhel10-smoke.sh
```

It starts a systemd-capable UBI 10 init container, mounts this repository
read-only, installs the test dependencies, and runs `diagnostic_suite.py`,
`sshd_policy_audit.py`, `firewall_explain.py`, `dnf_update_impact.py`,
`sudo_policy_explainer.py`, and `reboot_preflight.py` with JSON validation.
It needs Podman with a running Linux machine/connection. The container is
removed on exit unless `--keep` is passed.

## Repository map

| Path | What it is |
| --- | --- |
| [`scripts/`](scripts/) | Fifty-one scripts: 46 Python diagnostics/gates and 5 Bash helpers |
| [`skills/`](skills/) | Forty-eight categorized operator skills |
| [`bin/infrastructure-skills.js`](bin/infrastructure-skills.js) | Zero-dependency npm installer for Claude Code, Codex, and `.agents/skills` |
| [`package.json`](package.json) | npm package metadata for `infrastructure_skills_n_scripts` |
| [`tests/`](tests/) | 288 standard-library unit tests |
| [`tests/integration/rhel10-smoke.sh`](tests/integration/rhel10-smoke.sh) | RHEL 10 UBI/Podman smoke harness for real `/proc`, systemd, firewalld, and dnf checks |
| [Script assessment](script-opportunity-assessment.md) | 184 scored script candidates, duplicate audit, implementation log |
| [Skill assessment](skill-opportunity-assessment.md) | 86 scored skill candidates, duplicate audit, implementation log |
| [`AGENTS.md`](AGENTS.md) | The engineering contract used to build this release |

## Category folders

`scripts/` and `skills/` are grouped by primary concern. A category may exist
in only one tree; for example, incident-response runbooks are skills while
the matching diagnostics are scripts.

| Category | Scripts | Skills |
| --- | ---: | ---: |
| [diagnostics](scripts/diagnostics/) | 5 | 7 |
| [security](scripts/security/) | 12 | 10 |
| [containers](scripts/containers/) | 7 | 5 |
| [network](scripts/network/) | 3 | 4 |
| [operations](scripts/operations/) | 5 | 5 |
| [governance](scripts/governance/) | 12 | 3 |
| [iac](skills/iac/) | — | 4 |
| [backup](scripts/backup/) | 1 | 2 |
| [agents](scripts/agents/) | 2 | 3 |
| [automation](scripts/automation/) | 4 | — |
| [incident-response](skills/incident-response/) | — | 5 |

Each category has a small README catalogue with its files and one-line
descriptions. Start from [scripts/README.md](scripts/README.md) or
[skills/README.md](skills/README.md).

## License

MIT. Use it, fork it, ship it. See [LICENSE](LICENSE).

<p align="center"><sub>If this saves you a bad afternoon, share it with the next engineer on call.</sub></p>
