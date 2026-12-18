# Script Opportunity Assessment

This is the canonical assessment for script ideas. Skill and Markdown prompt
ideas belong in [skill-opportunity-assessment.md](skill-opportunity-assessment.md).

- **Assessed:** 2026-12-18
- **Scope:** 184 scored script entries (#1–#184); 165 unique candidates after the duplicate audit
- **Lens:** shared tooling for a small infrastructure team; RHEL 10 as the reference platform
- **Status:** decision record plus first public implementation; see Implementation log

**Numbering:** earlier lists keep their existing numbers. The Security Deep
Dive (#26–#40) is followed by container ideas (#41–#55), the
Kubernetes/Helm/kubectl ideas (#56–#69), the ML/DataOps ideas (#70–#83), the
AI-lab ideas (#84–#97), the advanced ideas (#98–#111), the resource
measurement ideas (#112–#125), the security-validation ideas (#126–#139), the
high-value control-plane ideas (#140–#149), the hiring-portfolio scripts
(#150–#159), the simple, shareable portfolio scripts (#160–#169), the focused
security additions (#170–#174), and the hardening and change-risk additions
(#175–#184). Markdown entries embedded in those lists are scored in the
[skill assessment](skill-opportunity-assessment.md) instead. Some pasted
sections label themselves "25" but contain 15 candidate names; every supplied
name is scored.

## Implementation log

Status: **DONE** — 51 scripts built and verified through 2026-12-18. Run
`python3 -m unittest discover -s tests -v` from the repository root.

All 46 High-priority script candidates are implemented, plus five user-requested
Bash automation helpers (one implements Medium candidate #48).

| # | Idea | Actual file | Test file | Status |
| ---: | --- | --- | --- | --- |
| 160 | `systemd_unit_explainer.py` | [scripts/diagnostics/systemd_unit_explainer.py](scripts/diagnostics/systemd_unit_explainer.py) | [tests/test_systemd_unit_explainer.py](tests/test_systemd_unit_explainer.py) | **Done** |
| 161 | `what_listens.py` | [scripts/diagnostics/what_listens.py](scripts/diagnostics/what_listens.py) | [tests/test_what_listens.py](tests/test_what_listens.py) | **Done** |
| 162 | `disk_detective.py` | [scripts/diagnostics/disk_detective.py](scripts/diagnostics/disk_detective.py) | [tests/test_disk_detective.py](tests/test_disk_detective.py) | **Done** |
| 163 | `oom_autopsy.py` | [scripts/diagnostics/oom_autopsy.py](scripts/diagnostics/oom_autopsy.py) | [tests/test_oom_autopsy.py](tests/test_oom_autopsy.py) | **Done** |
| 164 | `cron_explainer.py` | [scripts/operations/cron_explainer.py](scripts/operations/cron_explainer.py) | [tests/test_cron_explainer.py](tests/test_cron_explainer.py) | **Done** |
| 165 | `sudo_policy_explainer.py` | [scripts/operations/sudo_policy_explainer.py](scripts/operations/sudo_policy_explainer.py) | [tests/test_sudo_policy_explainer.py](tests/test_sudo_policy_explainer.py) | **Done** |
| 166 | `kubectl_pending_why.py` | [scripts/containers/kubectl_pending_why.py](scripts/containers/kubectl_pending_why.py) | [tests/test_kubectl_pending_why.py](tests/test_kubectl_pending_why.py) | **Done** |
| 167 | `dns_path_check.py` | [scripts/network/dns_path_check.py](scripts/network/dns_path_check.py) | [tests/test_dns_path_check.py](tests/test_dns_path_check.py) | **Done** |
| 168 | `cert_chain_explainer.py` | [scripts/network/cert_chain_explainer.py](scripts/network/cert_chain_explainer.py) | [tests/test_cert_chain_explainer.py](tests/test_cert_chain_explainer.py) | **Done** |
| 169 | `reboot_preflight.py` | [scripts/operations/reboot_preflight.py](scripts/operations/reboot_preflight.py) | [tests/test_reboot_preflight.py](tests/test_reboot_preflight.py) | **Done** |
| 175 | `firewall_explain.py` | [scripts/network/firewall_explain.py](scripts/network/firewall_explain.py) | [tests/test_firewall_explain.py](tests/test_firewall_explain.py) | **Done** |
| 176 | `iac_plan_risk_report.py` | [scripts/governance/iac_plan_risk_report.py](scripts/governance/iac_plan_risk_report.py) | [tests/test_iac_plan_risk_report.py](tests/test_iac_plan_risk_report.py) | **Done** |
| 177 | `secure_boot_attestation.py` | [scripts/security/secure_boot_attestation.py](scripts/security/secure_boot_attestation.py) | [tests/test_secure_boot_attestation.py](tests/test_secure_boot_attestation.py) | **Done** |
| 178 | `k8s_workload_privilege_audit.py` | [scripts/containers/k8s_workload_privilege_audit.py](scripts/containers/k8s_workload_privilege_audit.py) | [tests/test_k8s_workload_privilege_audit.py](tests/test_k8s_workload_privilege_audit.py) | **Done** |
| 179 | `package_repo_trust_audit.py` | [scripts/security/package_repo_trust_audit.py](scripts/security/package_repo_trust_audit.py) | [tests/test_package_repo_trust_audit.py](tests/test_package_repo_trust_audit.py) | **Done** |
| 180 | `ssh_host_key_audit.py` | [scripts/security/ssh_host_key_audit.py](scripts/security/ssh_host_key_audit.py) | [tests/test_ssh_host_key_audit.py](tests/test_ssh_host_key_audit.py) | **Done** |
| 181 | `dnf_update_impact.py` | [scripts/operations/dnf_update_impact.py](scripts/operations/dnf_update_impact.py) | [tests/test_dnf_update_impact.py](tests/test_dnf_update_impact.py) | **Done** |
| 182 | `sshd_policy_audit.py` | [scripts/security/sshd_policy_audit.py](scripts/security/sshd_policy_audit.py) | [tests/test_sshd_policy_audit.py](tests/test_sshd_policy_audit.py) | **Done** |
| 183 | `selinux_label_drift.py` | [scripts/security/selinux_label_drift.py](scripts/security/selinux_label_drift.py) | [tests/test_selinux_label_drift.py](tests/test_selinux_label_drift.py) | **Done** |
| 184 | `root_ca_trust_audit.py` | [scripts/security/root_ca_trust_audit.py](scripts/security/root_ca_trust_audit.py) | [tests/test_root_ca_trust_audit.py](tests/test_root_ca_trust_audit.py) | **Done** |
| 140 | `service_catalog_lint.py` | [scripts/governance/service_catalog_lint.py](scripts/governance/service_catalog_lint.py) | [tests/test_service_catalog_lint.py](tests/test_service_catalog_lint.py) | **Done** |
| 141 | `config_contract_check.py` | [scripts/operations/config_contract_check.py](scripts/operations/config_contract_check.py) | [tests/test_config_contract_check.py](tests/test_config_contract_check.py) | **Done** |
| 142 | `change_impact_report.py` | [scripts/governance/change_impact_report.py](scripts/governance/change_impact_report.py) | [tests/test_change_impact_report.py](tests/test_change_impact_report.py) | **Done** |
| 144 | `vuln_exception_ledger.py` | [scripts/security/vuln_exception_ledger.py](scripts/security/vuln_exception_ledger.py) | [tests/test_vuln_exception_ledger.py](tests/test_vuln_exception_ledger.py) | **Done** |
| 147 | `privileged_access_evidence.py` | [scripts/security/privileged_access_evidence.py](scripts/security/privileged_access_evidence.py) | [tests/test_privileged_access_evidence.py](tests/test_privileged_access_evidence.py) | **Done** |
| 149 | `capacity_quota_gate.py` | [scripts/containers/capacity_quota_gate.py](scripts/containers/capacity_quota_gate.py) | [tests/test_capacity_quota_gate.py](tests/test_capacity_quota_gate.py) | **Done** |
| 171 | `break_glass_grant_ledger.py` | [scripts/security/break_glass_grant_ledger.py](scripts/security/break_glass_grant_ledger.py) | [tests/test_break_glass_grant_ledger.py](tests/test_break_glass_grant_ledger.py) | **Done** |
| 143 | `deploy_policy_gate.py` | [scripts/governance/deploy_policy_gate.py](scripts/governance/deploy_policy_gate.py) | [tests/test_deploy_policy_gate.py](tests/test_deploy_policy_gate.py) | **Done** |
| 145 | `release_evidence_bundle.py` | [scripts/governance/release_evidence_bundle.py](scripts/governance/release_evidence_bundle.py) | [tests/test_release_evidence_bundle.py](tests/test_release_evidence_bundle.py) | **Done** |
| 146 | `postmortem_action_check.py` | [scripts/governance/postmortem_action_check.py](scripts/governance/postmortem_action_check.py) | [tests/test_postmortem_action_check.py](tests/test_postmortem_action_check.py) | **Done** |
| 148 | `oncall_coverage_check.py` | [scripts/governance/oncall_coverage_check.py](scripts/governance/oncall_coverage_check.py) | [tests/test_oncall_coverage_check.py](tests/test_oncall_coverage_check.py) | **Done** |
| 152 | `restore_evidence_coverage.py` | [scripts/backup/restore_evidence_coverage.py](scripts/backup/restore_evidence_coverage.py) | [tests/test_restore_evidence_coverage.py](tests/test_restore_evidence_coverage.py) | **Done** |
| 154 | `secret_ownership_inventory.py` | [scripts/security/secret_ownership_inventory.py](scripts/security/secret_ownership_inventory.py) | [tests/test_secret_ownership_inventory.py](tests/test_secret_ownership_inventory.py) | **Done** |
| 155 | `cost_allocation_lint.py` | [scripts/governance/cost_allocation_lint.py](scripts/governance/cost_allocation_lint.py) | [tests/test_cost_allocation_lint.py](tests/test_cost_allocation_lint.py) | **Done** |
| 156 | `canary_health_gate.py` | [scripts/governance/canary_health_gate.py](scripts/governance/canary_health_gate.py) | [tests/test_canary_health_gate.py](tests/test_canary_health_gate.py) | **Done** |
| 158 | `eol_exposure_register.py` | [scripts/governance/eol_exposure_register.py](scripts/governance/eol_exposure_register.py) | [tests/test_eol_exposure_register.py](tests/test_eol_exposure_register.py) | **Done** |
| 159 | `agent_permission_inventory.py` | [scripts/agents/agent_permission_inventory.py](scripts/agents/agent_permission_inventory.py) | [tests/test_agent_permission_inventory.py](tests/test_agent_permission_inventory.py) | **Done** |
| 15 | `diagnostic_suite.py` | [scripts/diagnostics/diagnostic_suite.py](scripts/diagnostics/diagnostic_suite.py) | [tests/test_diagnostic_suite.py](tests/test_diagnostic_suite.py) | **Done** |
| 150 | `alert_contract_lint.py` | [scripts/governance/alert_contract_lint.py](scripts/governance/alert_contract_lint.py) | [tests/test_alert_contract_lint.py](tests/test_alert_contract_lint.py) | **Done** |
| 151 | `slo_contract_lint.py` | [scripts/governance/slo_contract_lint.py](scripts/governance/slo_contract_lint.py) | [tests/test_slo_contract_lint.py](tests/test_slo_contract_lint.py) | **Done** |
| 153 | `training_drain_gate.py` | [scripts/containers/training_drain_gate.py](scripts/containers/training_drain_gate.py) | [tests/test_training_drain_gate.py](tests/test_training_drain_gate.py) | **Done** |
| 157 | `k8s_upgrade_readiness.py` | [scripts/containers/k8s_upgrade_readiness.py](scripts/containers/k8s_upgrade_readiness.py) | [tests/test_k8s_upgrade_readiness.py](tests/test_k8s_upgrade_readiness.py) | **Done** |
| 170 | `cloud_iam_privilege_diff.py` | [scripts/security/cloud_iam_privilege_diff.py](scripts/security/cloud_iam_privilege_diff.py) | [tests/test_cloud_iam_privilege_diff.py](tests/test_cloud_iam_privilege_diff.py) | **Done** |
| 172 | `k8s_rbac_risk_paths.py` | [scripts/containers/k8s_rbac_risk_paths.py](scripts/containers/k8s_rbac_risk_paths.py) | [tests/test_k8s_rbac_risk_paths.py](tests/test_k8s_rbac_risk_paths.py) | **Done** |
| 173 | `agent_action_timeline.py` | [scripts/agents/agent_action_timeline.py](scripts/agents/agent_action_timeline.py) | [tests/test_agent_action_timeline.py](tests/test_agent_action_timeline.py) | **Done** |
| 174 | `affected_artifact_blast_radius.py` | [scripts/security/affected_artifact_blast_radius.py](scripts/security/affected_artifact_blast_radius.py) | [tests/test_affected_artifact_blast_radius.py](tests/test_affected_artifact_blast_radius.py) | **Done** |
| 48 | `signal-handling-test.sh` | [scripts/containers/signal-handling-test.sh](scripts/containers/signal-handling-test.sh) | [tests/test_bash_automation.py](tests/test_bash_automation.py) | **Done** |
| — | `wait-for-http.sh` | [scripts/automation/wait-for-http.sh](scripts/automation/wait-for-http.sh) | [tests/test_bash_automation.py](tests/test_bash_automation.py) | **Done** |
| — | `wait-for-reboot.sh` | [scripts/automation/wait-for-reboot.sh](scripts/automation/wait-for-reboot.sh) | [tests/test_bash_automation.py](tests/test_bash_automation.py) | **Done** |
| — | `with-lock.sh` | [scripts/automation/with-lock.sh](scripts/automation/with-lock.sh) | [tests/test_bash_automation.py](tests/test_bash_automation.py) | **Done** |
| — | `file-state-snapshot.sh` | [scripts/automation/file-state-snapshot.sh](scripts/automation/file-state-snapshot.sh) | [tests/test_bash_automation.py](tests/test_bash_automation.py) | **Done** |

The `—` rows are user-requested supplemental automation helpers outside the
184 scored entries.

Thirty-seven related operator skills are also done; see the
[skill assessment implementation log](skill-opportunity-assessment.md#implementation-log).

The full suite has 288 passing tests at this log entry. The development host is
macOS, so real RHEL 10 `/proc`, systemd, and Kubernetes integrations still need
target-host smoke tests; parsers and fixtures exercise those paths.

## Decision summary

| Outcome | Scored entries | Unique candidates after duplicate audit |
| --- | ---: | ---: |
| Highly valuable as a shared custom script | 46 | 46 |
| Not highly valuable as a shared custom script | 138 | 119 |
| **High priority — approved for the first build cycle** | **46** | **46** |
| Medium priority — revisit only after a stated prerequisite | 2 | 2 |
| Low priority — use an existing mechanism | 136 | 117 |

**First-cycle decision:** the High-priority build slate is **#15, reshaped into
a read-only triage/readiness runner**, plus **#140–#184**. It remains a
candidate menu for a portfolio and a small team: choose a small tranche per
cycle, not all 46 builds in parallel. #15 absorbs the useful probe layer of #4
and the useful verification and context ideas from #25, #38, and #39. Do not
build those four as separate tools; do not duplicate the other entries.

**Value and priority are different questions.** #7 is not a good custom-script
build today, but the *problem* — backups that have never been restored — is
critical. It gets a Medium priority for a narrowly scoped follow-up once the
backup platform and restore target are known.

## Rating rule

**Highly valuable** means I would approve a shared, maintained custom script.
The candidate must meet all of these tests:

- A recurring, measurable cost across more than one service, host, or team.
- A real gap after checking native and supported upstream tools.
- Generic and configuration-driven, not a parser or one-off for a single case.
- Deterministic, bounded, safe, and testable.
- Cheaper to own than the manual work or one-off scripts it replaces.

**Not highly valuable** means no shared custom-script budget. The problem may
still be important. It usually means a native command, a supported project, a
configuration change, or team-local glue already solves it.

| Priority | Meaning |
| --- | --- |
| **High** | Build in the first cycle. Only a Highly valuable candidate can be High. |
| **Medium** | Worth revisiting after a named prerequisite is known or a narrower scope is proven. Do not build now. |
| **Low** | Do not write a custom script. Adopt an existing tool, configure the platform, or leave it team-local. |

Priority applies to a *separate* custom build. A Low row can still contribute
to a High initiative; its decision text says so.

A hiring portfolio should show evidence of real problem-solving. It does not
replace the value tests above: a demo that does not solve an operational
problem still fails. When two candidates are otherwise comparable, prefer the
one whose trade-offs, verification, and measured result can be explained
clearly to an interviewer.

## First-cycle build

### #15 — reshape `diagnostic_suite.sh` into a triage/readiness runner

**Value:** Highly valuable · **Priority:** High · **Absorbs:** #4, #25, #38, #39

**What to build.** One small, read-only Python 3.12 command for RHEL 10,
portable to other Linux distributions where the same probes exist. It reads a
reviewed, repository-owned check manifest, runs only allowlisted local probes,
and returns a short human summary plus stable JSON.

- Example probes: an HTTP(S) health endpoint with an expected status or body
  assertion and certificate-expiry warning; a TCP dependency check; a systemd
  unit check; disk and inode thresholds; a named dependency check.
- Every check has an owner, a timeout, a severity, and an observable expected
  result. The manifest cannot supply arbitrary shell command strings.
- Default execution is read-only. No remediation, no daemon, no listening
  socket, no speculative network scanning. Run unprivileged by default;
  privileged probes are explicit and separately reviewed.
- Redact secret-bearing values. Never print an environment dump or a full
  configuration file.
- Provide unambiguous pass/warn/fail status and JSON for deployment gates.
  The human output should say what to inspect next.
- Invoke the same checks after a deployment with the expected artifact version
  or digest (#25), and after a rollback with the recorded known-good version
  or digest (#39). These are invocation modes of one checker, not new tools.
- On failure, an optional bounded context mode may include recent journal lines
  for declared units, timestamps, and listener/process summaries (#38). Use a
  fixed window and redaction; do not dump unrelated logs or environments.
- Reuse system commands and existing health endpoints for evidence. Do not
  rebuild monitoring, log search, backup, or `sos report`.

**Why this passes.** Deployments and incident response repeatedly need the same
answer: *are the service's dependencies healthy, and what evidence supports
that?* A shared check manifest removes the drift between deployment checks,
on-call checks, and each team's private scripts. It is a small, read-only
boundary with a clear result. The original "run every check and bundle
everything" scope is rejected because it duplicates existing tools and grows
without limit.

**Build gate.** Before coding, name at least two real services whose current
manual checks this will replace. The first release must ship their checks and
remove that manual work. If the two services cannot be named, stop: use
systemd, `goss`, and the existing monitoring/black-box exporter instead. Do not
build a generic diagnostic for a hypothetical need.

**Out of scope.** Auto-remediation, alert routing, a metrics store, long-term
log retention, vulnerability scanning, and a replacement for `sos report`.

## Revisit later

| # | Candidate | Narrower scope worth considering | Prerequisite | Decision |
| ---: | --- | --- | --- | --- |
| 7 | `backup_utility.sh` | A restore-drill verifier: restore a chosen backup into an isolated location, run a service-owned validation, emit auditable evidence, then clean up. It must never overwrite production. | Pick the backup platform; confirm it lacks application-level restore verification; define isolation, retention, RPO, and RTO. | Not highly valuable as proposed · Medium priority |
| 48 | `SIGNAL_HANDLING_TEST.sh` | A container-shutdown conformance test for CI: start the built image, send SIGTERM, assert the exit code and shutdown deadline, and check cleanup. Use Podman on RHEL first. | Confirm at least two services will use it in CI and that existing test tooling does not cover shutdown. | Not highly valuable as written · Medium priority |

Do not write a backup engine or invent backup policy in code. Start with the
supported tool's own integrity check and a tested restore; only add a wrapper
when a real application-level gap remains.

#48 is a later-cycle candidate only as a test harness against a concrete image
and application contract. A generic "send a signal" wrapper is not enough; the
service must define what graceful shutdown and cleanup mean.

## Full assessment

Value below means **value as a shared custom script**, not the importance of
the underlying problem.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 1 | `check_disk_space.py` | Not highly valuable | Low | Use existing monitoring for capacity, inode, and growth alerts; `df -hP` is the local check. A threshold wrapper adds no durable advantage. |
| 2 | `log_parser.py` | Not highly valuable | Low | Format-specific and brittle without a concrete recurring question. Use `journalctl -o json`, GoAccess, Vector, Fluent Bit, or the chosen log platform. |
| 3 | `api_fetcher.py` | Not highly valuable | Low | Generic HTTP, retry, auth, and pagination logic belongs in the consuming service or its SDK. Mature libraries already cover it. |
| 4 | `health_check_suite.py` | Not highly valuable | Low | Do not build a separate checker. Its useful probe layer is absorbed into #15; otherwise use systemd, `goss`, or existing black-box monitoring. |
| 5 | `json_validator.py` | Not highly valuable | Low | Use `jsonschema` or `check-jsonschema` in CI. The schema is the reusable asset; a bespoke validator CLI is not. |
| 6 | `system_inventory.sh` | Not highly valuable | Low | Use `ss -tulpen`, `systemctl --failed`, `ps`, `sos report`, osquery, or Ansible facts. The collected data is sensitive and needs an owned redaction policy. |
| 7 | `backup_utility.sh` | Not highly valuable | Medium | Do not build a backup engine. Use restic, borg, native snapshots, and tested restores. Revisit only as the restore-drill verifier above. |
| 8 | `log_rotate_manager.sh` | Not highly valuable | Low | Use logrotate and journald retention or size limits. Custom rotation risks deleting live data and duplicating a maintained daemon. |
| 9 | `service_supervisor.sh` | Not highly valuable | Low | Use systemd restart policies, start limits, watchdogs, and a real health check. A shell loop competes with the service manager and hides failures. |
| 10 | `port_scanner.sh` | Not highly valuable | Low | Use `ss`, `nc -vz`, nmap, or black-box monitoring, subject to authorization policy. A custom wrapper adds little and can cross scanning boundaries. |
| 11 | `file_checksum_tool.sh` | Not highly valuable | Low | Use `sha256sum -c`, package signatures, registry digest verification, or Sigstore. The verification policy matters; hashing is a one-liner. |
| 12 | `memory_monitor.sh` | Not highly valuable | Low | Use the monitoring platform with PSI and OOM alerts. If the need is diagnosis, add useful cgroup and PSI evidence to #15's probe catalog; do not build another monitor. |
| 13 | `provisioning_wrapper.sh` | Not highly valuable | Low | Terraform or OpenTofu already resolves resource dependencies. Use reviewed plans and CI gates; an imperative ordering wrapper hides ownership and drift. |
| 14 | `configuration_sync.sh` | Not highly valuable | Low | Ansible already does this. Use a reviewed role with check mode and diff; a YAML-driven shell wrapper duplicates inventory, secrets, and reporting. |
| 15 | `diagnostic_suite.sh` | **Highly valuable** | **High** | **Build:** the read-only triage/readiness runner above, absorbing #4. One Python CLI, declared checks, no remediation, human and JSON output. |
| 16 | `permission_auditor.sh` | Not highly valuable | Low | Use OpenSCAP/SCAP Security Guide, `rpm -Va`, and Ansible assertions. Application-specific policy belongs in declarative configuration, not a generic scanner. |
| 17 | `dependency_scanner.sh` | Not highly valuable | Low | Do not write a vulnerability scanner. Use Trivy or Grype plus Renovate or Dependabot in CI, with Red Hat Insights for RHEL hosts. |
| 18 | `network_listener.sh` | Not highly valuable | Low | Use `ss -ltnp`, `curl -I`, `openssl s_client`, or black-box monitoring. Protocol-aware checks belong in #15's catalog; do not open a diagnostic listener by default. |
| 19 | `auditd_wrapper.sh` | Not highly valuable | Low | Audit rules are configuration. Use native auditd rules, central log shipping, and OpenSCAP evidence. A wrapper adds a failure point without detection logic. |
| 20 | `secret_leak_detector.sh` | Not highly valuable | Low | Use gitleaks, TruffleHog, GitHub secret scanning, and pre-commit/CI. Add a response runbook for real findings; never print the matched secret. |
| 21 | `performance_benchmark.sh` | Not highly valuable | Low | Use `hyperfine`, `pytest-benchmark`, or the service's benchmark harness. Version comparison needs a pinned workload and stable environment, not a custom timer wrapper. |
| 22 | `resource_profiler.sh` | Not highly valuable | Low | Use `perf`, eBPF tools, cgroup metrics, or a language profiler under controlled load. A generic monitoring loop still needs a sampling and profiling strategy. |
| 23 | `cache_eviction_tester.sh` | Not highly valuable | Low | Use the cache's metrics plus `redis-benchmark` or `memtier_benchmark` against an isolated instance. Eviction behavior depends on key mix, TTLs, and cache configuration. |
| 24 | `throughput_tester.sh` | Not highly valuable | Low | Use k6, wrk2, Gatling, or Locust in an approved staging environment. Throughput limits are service-specific test plans, not a shared shell wrapper. |
| 25 | `deployment_validation.sh` | Not highly valuable | Low | Do not build separately: invoke #15's declared checks after deployment with the expected version or digest. This is an invocation of #15, not a second runner. |
| 26 | `hash_integrity_check.sh` | Not highly valuable | Low | Duplicate of #11. Use `sha256sum -c`, signed digests, `cosign verify`, or package-manager verification. |
| 27 | `symlink_dependency_tracer.sh` | Not highly valuable | Low | Use `find -L`, `namei -l`, `readlink -f`, and `realpath` for a concrete path. A generic graph report is rarely the right abstraction. |
| 28 | `binary_signature_verifier.sh` | Not highly valuable | Low | Never implement signature verification. Use `rpm -K`, `gpg --verify`, or `cosign verify` with an explicit trust policy. |
| 29 | `environment_variable_leak_report.sh` | Not highly valuable | Low | Do not scrape process environments; that can collect the very secrets being audited. Enforce systemd credentials and unit allowlists, and review configuration in CI. |
| 30 | `ownership_matrix.sh` | Not highly valuable | Low | Ownership expectations are service-specific. Express them as Ansible assertions or OpenSCAP policy; use `find` for an ad hoc inventory only. |
| 31 | `access_control_gap_finder.sh` | Not highly valuable | Low | Duplicate of #16. Use OpenSCAP and declarative permission policy. Fixed rules such as "nothing 777" miss context and generate noise. |
| 32 | `group_membership_validator.sh` | Not highly valuable | Low | Authorization usually lives in the IdP, database, cache ACLs, or cloud IAM. Use those systems' access reviews, not OS group parsing. |
| 33 | `anonymous_access_monitor.sh` | Not highly valuable | Low | "Anonymous" is ambiguous from logs or source addresses. Use the auth proxy, WAF, or SIEM with an explicit authentication event model. |
| 34 | `ingress_egress_check.sh` | Not highly valuable | Low | Use `ss`, `firewall-cmd`, flow logs, cloud security-group inventory, or osquery. Expected listeners belong in config management; #15 may show them as evidence. |
| 35 | `tls_version_validator.sh` | Not highly valuable | Low | Use `openssl s_client`, testssl.sh, or sslyze against an approved endpoint. Cert expiry and a health endpoint belong in #15; do not write a TLS scanner. |
| 36 | `port_exposure_report.sh` | Not highly valuable | Low | Duplicate of #34. Use firewall rules, cloud security-group inventory, or `ss`; exposure is defined by routing and firewall policy, not only by local listeners. |
| 37 | `ddos_stress_tester.sh` | Not highly valuable | Low | Do not build or broadly run a flood tool. Use an approved load-testing platform with scope, rate limits, stop conditions, and an isolated target. |
| 38 | `incident_context_gatherer.sh` | Not highly valuable | Low | Fold the safe part into #15: bounded recent logs for declared units, timestamps, process/listener summaries, and redaction. No unbounded evidence dump. |
| 39 | `rollback_verifier.sh` | Not highly valuable | Low | Invoke #15's checks with the known-good previous version or digest from the deployment record. Without that record, a generic rollback check cannot know what "previous" means. |
| 40 | `compliance_reporting_tool.sh` | Not highly valuable | Low | Use OpenSCAP/Red Hat Insights compliance evidence and the GRC system's reporting. Mapping findings to controls is a compliance workflow, not a generic script. |

### Container build and runtime (#41–#55)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 41 | `DOCKERFILE_OPTIMIZER.sh` | Not highly valuable | Low | Prompt-only Dockerfile review, not an executable. Use hadolint, BuildKit cache mounts, and image-size analysis; a build change needs tests, not a generated rewrite. |
| 42 | `MULTISTAGE_BUILD_CHECK.sh` | Not highly valuable | Low | Use `docker history`, Dive, an SBOM/package diff, or Trivy config checks. A generic script cannot decide which files are runtime-necessary. |
| 43 | `DEPENDENCY_FREEZE.sh` | Not highly valuable | Low | Use uv, pip-tools, npm/pnpm/yarn lockfiles, or Go modules. Lockfile ownership belongs in the application repo and CI. |
| 44 | `BUILD_CACHE_INVALIDATION.sh` | Not highly valuable | Low | This is a Dockerfile and CI-cache design decision, not a standalone script. Use BuildKit cache mounts and the CI cache backend. |
| 45 | `CONTAINER_STATUS_CHECK.sh` | Not highly valuable | Low | Use `podman ps`, `podman inspect`, Kubernetes pod status, cAdvisor/kube-state-metrics, or existing monitoring. No new state checker. |
| 46 | `RESOURCE_USAGE_MONITOR.sh` | Not highly valuable | Low | Duplicate of #22. Use cgroups, `podman stats`, Kubernetes metrics, Prometheus/cAdvisor, and existing profilers and dashboards. |
| 47 | `STDOUT_STDERR_STREAMING.sh` | Not highly valuable | Low | Use `podman logs -f`, `kubectl logs -f`, journald, or the logging pipeline. Capturing streams is a platform feature, not a custom script. |
| 48 | `SIGNAL_HANDLING_TEST.sh` | Not highly valuable | Medium | Revisit as the container-shutdown conformance test above. Existing tools can send signals, but the application's graceful-shutdown contract must be defined and tested in CI. |
| 49 | `CONTAINER_USER_PRIVILEGE_CHECK.sh` | Not highly valuable | Low | Use `podman inspect`, Kubernetes `securityContext`, Pod Security Admission, OpenShift SCCs, or Trivy/Kyverno policy. Policy should fail the build before deployment. |
| 50 | `VOLUME_PERMISSION_CHECK.sh` | Not highly valuable | Low | Use `stat`/`namei`, a container read-write probe, and the volume's declared ownership. It is application-specific; no generic permission script. |
| 51 | `NETWORK_POLICY_VALIDATOR.sh` | Not highly valuable | Low | Use NetworkPolicy engines, CNI policy verdicts, `kubectl exec` probes, and the CNI vendor's connectivity tests. Do not build a policy interpreter. |
| 52 | `INTRUSION_VECTOR_SIMULATOR.sh` | Not highly valuable | Low | Security testing requires authorization and scope. Use an approved pentest/red-team or attack-simulation platform; do not automate surprise attacks from this repo. |
| 53 | `K8S_HEALTHY_CHECK.sh` | Not highly valuable | Low | Use kube-linter, Polaris, Kyverno, and real readiness tests. Static probe review can catch syntax but not whether the probe matches startup behavior. |
| 54 | `HEALTHY_PROVISIONING.sh` | Not highly valuable | Low | Use Kubernetes requests/limits, LimitRange, ResourceQuota, and policy-as-code (Kyverno/Gatekeeper). Capacity planning needs metrics, not a script. |
| 55 | `ROLLBACK_TO_PREVIOUS_IMAGE.sh` | Not highly valuable | Low | Use `kubectl rollout undo`, Helm rollback, Argo Rollouts, or the deployment controller. Rollback is a platform operation with history, not a custom image script. |

### Kubernetes, Helm, and kubectl (#56–#69)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 56 | `K8S_RESOURCE_ALLOCATION_AUDIT.sh` | Not highly valuable | Low | Duplicate of #109 (Kubernetes scope). Use `kubectl top`, kube-state-metrics with Prometheus, Vertical Pod Autoscaler recommendations, or Goldilocks; rightsizing needs usage data. |
| 57 | `POD_STARTUP_TIMING_ANALYZER.sh` | Not highly valuable | Low | Duplicate of #53. Use startupProbe/readinessProbe settings, pod events, real startup histograms, and kube-linter/Polaris for static review; tuning stays workload-specific. |
| 58 | `DEPLOYMENT_ROLLING_UPDATE_TRACE.sh` | Not highly valuable | Low | Use `kubectl rollout status`, ReplicaSet/event history, and Argo Rollouts or the deployment platform's UI/API. A custom tracer duplicates controller state. |
| 59 | `SCALE_TO_ZERO_VALIDATOR.sh` | Not highly valuable | Low | Scale-to-zero behavior is application- and KEDA-specific: warm-up, connection draining, and state need service tests. Use KEDA and the app's readiness checks. |
| 60 | `SERVICE_MESH_CONNECTIVITY_TEST.sh` | Not highly valuable | Low | Use the mesh's own analyzer and connectivity tools (`istioctl analyze`, Cilium connectivity test, Linkerd check), plus scoped `kubectl exec` probes. |
| 61 | `INGRESS_GATEWAY_FLOW_ANALYZER.sh` | Not highly valuable | Low | Use ingress-controller logs, `kubectl describe ingress`, synthetic HTTP checks, and OpenTelemetry traces. Flow analysis is an observability-platform job. |
| 62 | `DNS_RESOLUTION_CHECK.sh` | Not highly valuable | Low | Use `dig`/`nslookup` from a pod, CoreDNS metrics/logs, and Kubernetes Service/EndpointSlice status. A wrapper is not the missing piece. |
| 63 | `HELM_TEMPLATE_VALIDATOR.sh` | Not highly valuable | Low | Use `helm lint`, `helm template` piped to kubeconform, schema validation, and policy tests. Chart-specific unit tests belong with the chart. |
| 64 | `HELM_DEPENDENCY_CHECK.sh` | Not highly valuable | Low | Use `helm dependency list`, lock files, SBOM tools, and the app's package manager. The prompt confuses Helm dependencies with library versions. |
| 65 | `K8S_ENVIRONMENT_VARIANT_TEST.sh` | Not highly valuable | Low | Use Helm values per environment, Kustomize overlays, schema validation, and a rendered-manifest diff. Configuration should be tested in CI, not by a runtime script. |
| 66 | `LOGS_CORRELATION_ENGINE.sh` | Not highly valuable | Low | Use OpenTelemetry traces, Loki/Tempo/Jaeger, or the SIEM/log platform. Correlation depends on shared trace/request IDs, not a custom log script. |
| 67 | `METRIC_DRIFT_ANALYZER.sh` | Not highly valuable | Low | Use monitoring-platform trend/anomaly features, SLO burn-rate alarms, and capacity forecasting. A local analyzer lacks the history and context. |
| 68 | `HEALTHY_PROVISIONING_VISUALIZER.sh` | Not highly valuable | Low | Use Grafana dashboards, the monitoring UI, or a status page fed by existing health data. Do not generate a parallel visual report from a script. |
| 69 | `DEBUG_DEBUG_SCOPE.sh` | Not highly valuable | Low | Use canaries, feature flags, distributed traces, and git bisect to isolate faults. It is an investigation method for a skill or runbook, not a deterministic script. |

### ML, data, and AI-platform ideas (#70–#97)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 70 | `MODEL_VERSIONING_MANAGER.sh` | Not highly valuable | Low | Use MLflow Model Registry, DVC, a model registry, or artifact-store metadata. Model lineage and immutability are platform features. |
| 71 | `MODEL_PERFORMANCE_COMPARATOR.sh` | Not highly valuable | Low | Use the experiment tracker and evaluation harness (MLflow, Weights & Biases, or equivalent). Metrics need dataset context and definitions a generic script lacks. |
| 72 | `MODEL_DRIFT_MONITOR.sh` | Not highly valuable | Low | Use an established drift tool (Evidently, WhyLabs, Arize, NannyML) or the monitoring platform. Definitions and thresholds require data-science ownership. |
| 73 | `FEATURE_FEATURE_CONSISTENCY.sh` | Not highly valuable | Low | Use a feature store or shared transformation code and data tests. The gap is architecture, not a wrapper; prevent training-serving skew at the source. |
| 74 | `DATA_QUEUE_DEPTH_MONITOR.sh` | Not highly valuable | Low | Use broker metrics such as Kafka consumer lag or RabbitMQ queue depth, scraped by the monitoring platform with alerts. No custom poller. |
| 75 | `DATA_TRANSFORM_ERROR_HANDLER.sh` | Not highly valuable | Low | Use the orchestrator's retry/dead-letter flow plus data validation (Great Expectations, Soda, dbt tests). A generic handler hides root causes. |
| 76 | `DATA_VOLUME_I/O_CHECK.sh` | Not highly valuable | Low | Duplicate of #88. The supplied name contains `/` and is not a valid filename. Use `fio`, `iostat`, cloud storage metrics, or the pipeline's benchmark and tune the workload. |
| 77 | `ETL_COMPLETION_VERIFIER.sh` | Not highly valuable | Low | Use Airflow/Dagster/Prefect sensors and asset checks, plus data-quality assertions. Completion is defined by the pipeline's outputs. |
| 78 | `GPU_UTILIZATION_OPTIMIZER.sh` | Not highly valuable | Low | Use DCGM, `nvidia-smi`, scheduler telemetry, and a profiler. Optimization needs workload profiling; a script cannot generically optimize kernels. |
| 79 | `CPU_OVERPROVISIONING_IDENTIFIER.sh` | Not highly valuable | Low | Duplicate of #109. Use Vertical Pod Autoscaler recommendations, Kubecost/cloud cost tooling, and historical utilization metrics. No custom rightsizing script. |
| 80 | `RESOURCE_RESOURCE_SPLITTER.sh` | Not highly valuable | Low | Dynamic allocation belongs to the scheduler: Kubernetes, Kueue, Slurm, KEDA, or GPU partitioning/MIG. Do not build a competing scheduler. |
| 81 | `QUEUE_QUEUE_TO_TEAM_NOTIFIER.sh` | Not highly valuable | Low | Use Alertmanager/PagerDuty/Slack workflows triggered by existing queue metrics. Notifications need ownership and routing policy, not another script. |
| 82 | `ALERT_PRIORITY_SCORER.sh` | Not highly valuable | Low | Use alert routing and incident-priority policy in the incident/monitoring platform, based on service tier and impact. Severity scoring is organization-specific. |
| 83 | `TICKET_AUTOMATION_WRITER.sh` | Not highly valuable | Low | Use the ticketing system's automation and monitoring integrations with a structured template. A standalone script would duplicate identities, routing, and audit trails. |
| 84 | `GPU_UTILIZATION_MAXIMIZER.sh` | Not highly valuable | Low | Duplicate of #78. Use Nsight/DCGM profiling and the job's kernel-level benchmark to tune it. A generic script cannot safely maximize GPU utilization. |
| 85 | `MEMORY_SHARING_MANAGER.sh` | Not highly valuable | Low | Use supported GPU sharing/partitioning (MIG, MPS, time-slicing) and the scheduler's device plugin. Naive sharing risks OOM and isolation failures. |
| 86 | `GPU_GRID_SCHEDULER.sh` | Not highly valuable | Low | Use Kubernetes GPU scheduling, Slurm, Kueue, Volcano, or Ray. A scheduler is a platform, not a shell script. |
| 87 | `GPU_CLUSTER_HEALTH_CHECK.sh` | Not highly valuable | Low | Use DCGM/DCGM Exporter, `nvidia-smi`, the GPU Operator, and cloud/node health checks. Escalate hardware faults to the vendor, not a custom repair script. |
| 88 | `DATA_STREAM_THROUGHPUT_TEST.sh` | Not highly valuable | Low | Use `fio`, `iperf3`, or the object-store/file-system benchmark matching the real access pattern. Test in an isolated target; results depend on workload. |
| 89 | `DATA_FORMAT_CONVERSION_TOOL.sh` | Not highly valuable | Low | Use Apache Arrow, Polars, Spark, or the framework's dataset conversion with schema checks. Do not custom-build format converters. |
| 90 | `DATA_SAMPLING_TESTER.sh` | Not highly valuable | Low | Use the data-quality framework's statistical tests and the experiment design owned by the data team. Sample representativeness is domain-specific. |
| 91 | `DATA_INGESTION_WATERMARKER.sh` | Not highly valuable | Low | Use the stream processor's watermark support (Flink/Beam) or the orchestrator's progress and freshness checks. Queue offsets already expose progress. |
| 92 | `CONFIDENCE_THRESHOLD_SETTER.sh` | Not highly valuable | Low | Threshold selection is a model-risk decision based on calibration, precision/recall trade-offs, and cost. Never automate it with a generic script. |
| 93 | `ML_TRANSFORM_CHAIN_ORCHESTRATOR.sh` | Not highly valuable | Low | Use Airflow, Dagster, Prefect, Kubeflow Pipelines, or Argo Workflows. Durable outputs and retries are its core features. |
| 94 | `ITERATION_MANAGEMENT_MANAGER.sh` | Not highly valuable | Low | Use the experiment tracker and hyperparameter optimizer (MLflow, W&B, Ray Tune, Optuna). Run history is already a solved domain. |
| 95 | `RESOURCE_HANDOFF_MANAGER.sh` | Not highly valuable | Low | Use the orchestrator and data/contract catalog for handoffs, with explicit ownership and checks. A notification script would be only a small part. |
| 96 | `HYPERPARAMETER_GRID_GENERATOR.sh` | Not highly valuable | Low | Use Optuna, Ray Tune, Ax, or the framework's sweeper. Grid generation without search strategy and resource accounting is wasteful. |
| 97 | `PRODUCTION_GATE_SWITCHER.sh` | Not highly valuable | Low | Use the CD pipeline's promotion gates, Argo Rollouts, or feature flags. Environment promotion requires recorded approvals and rollback state. |

### Advanced and resilience ideas (#98–#111)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 98 | `STATEFUL_DEGRADATION_TEST.sh` | Not highly valuable | Low | Use Chaos Mesh, LitmusChaos, AWS FIS, or an approved experiment platform. Start with a hypothesis, steady-state metric, blast-radius limit, and stop. |
| 99 | `NETWORK_LATENCY_SENSITIVITY_TEST.sh` | Not highly valuable | Low | Use `tc netem`, Toxiproxy, Chaos Mesh, or a staging harness. Network experiments need isolated targets and a measured SLO baseline. |
| 100 | `RESOURCE_STARVATION_SIMULATOR.sh` | Not highly valuable | Low | Use `stress-ng`, cgroup limits, or an approved chaos platform in an isolated environment. Running this in production is a denial-of-service risk. |
| 101 | `NON_BLOCKING_IO_STALL_TEST.sh` | Not highly valuable | Low | Use fault injection (`dm-flakey`, `tc`, Chaos Mesh, `stress-ng`) against a disposable target. App concurrency behavior must be measured, not guessed. |
| 102 | `COMPOSITE_VULNERABILITY_SCAN.sh` | Not highly valuable | Low | Use Trivy/Grype with OpenSCAP and the CI/SBOM platform; composition is a report/aggregation task for the existing security toolchain. |
| 103 | `COMPLIANCE_TRACE_AUDITOR.sh` | Not highly valuable | Low | Use OpenSCAP evidence, audit logs, CI provenance, and the GRC platform. Compliance traceability is an evidence pipeline, not a standalone script. |
| 104 | `SECRET_RECOVERY_SIMULATOR.sh` | Not highly valuable | Low | Test secret-manager failover and agent reload with the provider's tooling and a disposable workload. Never copy secrets into a test harness log. |
| 105 | `ANOMALY_DETECTOR_ENGINE.sh` | Not highly valuable | Low | Duplicate of #67. Use the monitoring platform's anomaly detection/forecasting, or a dedicated ML observability tool. Local statistics without seasonality and labels create noise. |
| 106 | `MEAN_AND_DEVIATION_ANALYZER.sh` | Not highly valuable | Low | Use the observability platform's aggregation and analysis libraries. A generic variance report still needs correct grouping and baseline windows. |
| 107 | `OBSERVABILITY_INTEGRITY_CHECK.sh` | Not highly valuable | Low | Use synthetic monitoring, alert tests, and a dead-man's-switch from the observability vendor. A monitor of monitors needs an external vantage point. |
| 108 | `COST_PERFORMANCE_BREAKDOWN.sh` | Not highly valuable | Low | Use FinOps billing exports plus the service's outcome metric. A cost-per-outcome model needs allocation labels agreed across teams; not a generic script. |
| 109 | `RESOURCE_RIGHTSizing_SUGGESTOR.sh` | Not highly valuable | Low | Use Vertical Pod Autoscaler, Kubecost, or cloud rightsizing recommendations. Exact instance changes need performance and cost validation. |
| 110 | `MODEL_DEPLOYMENT_GATEWAY_WRAPPER.sh` | Not highly valuable | Low | Use KServe, vLLM, Ray Serve, Seldon, or the existing model-serving gateway. Packaging and rollout are platform features. |
| 111 | `FEATURE_TO_FEATURE_TIE_WRAPPER.sh` | Not highly valuable | Low | Use a feature store, shared transformation package, and data-contract tests. The name and premise are unclear; remove the coupling rather than wrap it. |

### Resource measurement and bottleneck tests (#112–#125)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 112 | `RESOURCE_BASELINE_SNAPSHOT.sh` | Not highly valuable | Low | Use the monitoring platform's baseline or a short `pidstat`/`vmstat`/`sar` capture in a controlled window. A one-time idle snapshot is not a portable performance baseline. |
| 113 | `PROCESS_RESOURCE_CONSUMPTION.sh` | Not highly valuable | Low | Use `pidstat`, `top`, `ps`, `/proc`, and cgroup accounting; use `perf` or a profiler for attribution. Existing tools already pinpoint a process. |
| 114 | `CPU_OVERCOMMIT_ANALYZER.sh` | Not highly valuable | Low | Duplicate of #109 (rightsizing cluster). Use VPA, Kubecost, or cloud rightsizing recommendations and CPU throttling metrics. |
| 115 | `MEMORY_LEAK_IDENTIFIER.sh` | Not highly valuable | Low | Duplicate of #22. Use a runtime or language profiler, cgroup metrics, and long-running time-series evidence; a local threshold script cannot reliably identify a leak. |
| 116 | `IOPS_BOTTLENECK_IDENTIFIER.sh` | Not highly valuable | Low | Duplicate of #88. Use `fio`, `iostat`, and workload-specific benchmarks in an isolated target; CPU versus I/O attribution also needs profiling. |
| 117 | `CONCURRENCY_TEST_ANALYZER.sh` | Not highly valuable | Low | Use k6 or Locust and queueing metrics under controlled load. Separating application from hardware limits needs profiling and a defined SLO, not another wrapper. |
| 118 | `SCALABILITY_BOUNDARY_TEST.sh` | Not highly valuable | Low | Duplicate of #24. Use a staged load test to find the knee; interpret with latency, error rate, and saturation metrics. |
| 119 | `HEAT_SENSITIVITY_TEST.sh` | Not highly valuable | Low | Use DCGM, `nvidia-smi` thermal and clock telemetry, `lm-sensors`, and sustained approved stress workloads. It needs a hardware-specific protocol; vendor telemetry is the source. |
| 120 | `DYNAMIC_WORKLOAD_TEST.sh` | Not highly valuable | Low | Use k6 or Locust staged scenarios plus monitoring. It is a test plan tied to a service and SLO, not a reusable byte-for-byte script. |
| 121 | `RESOURCE_REQUIST_COMPARATOR.sh` | Not highly valuable | Low | Duplicate of #109. Compare configured requests with observed usage using VPA or Kubecost; the supplied name has a typo (`REQUIST`). |
| 122 | `INTER_SERVICE_RESOURCE_SHARING.sh` | Not highly valuable | Low | Use cgroup v2 isolation, PSI, `perf`, and controlled experiments in an isolated environment. Attribution on shared hardware needs a designed experiment. |
| 123 | `HIGH_FREQUENCY_BURST_TEST.sh` | Not highly valuable | Low | Use k6 burst or ramping-arrival-rate scenarios, Gatling, or an approved load-testing platform. It is a service-specific load test with rate limits and stop conditions. |
| 124 | `PERFORMANCE_TREND_GENERATOR.sh` | Not highly valuable | Low | Use Grafana or the observability platform's time-series views and retention. Do not export static scripts or duplicate dashboards. |
| 125 | `RESOURCE_OPTIMIZATION_COMPARISON.sh` | Not highly valuable | Low | Duplicate of #21. Use `hyperfine`, `pytest-benchmark`, or the service benchmark harness with a pinned workload and environment. |

### Vulnerability hunting and security validation (#126–#139)

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 126 | `KERNEL_SUBSCRIBER_SCAN.sh` | Not highly valuable | Low | Use `lsmod`, `modinfo`, `rpm -qf`, a supported-module allowlist, Secure Boot/kernel lockdown, and AIDE or OpenSCAP. Do not build a custom module scanner. |
| 127 | `UNPATCHED_VULNERABILITY_SCAN.sh` | Not highly valuable | Low | Use Red Hat security advisories and OVAL, `dnf updateinfo`, Insights, and OpenSCAP. NVD severity alone ignores RHEL backports and applicability. |
| 128 | `INPUT_VALIDATION_VULNERABILITY.sh` | Not highly valuable | Low | Use SAST and DAST (Semgrep, OWASP ZAP, Burp) in an authorized test environment with the application owner. Scanners produce findings, not proof of absence. |
| 129 | `CREDENTIAL_EXPOSURE_TEST.sh` | Not highly valuable | Low | Use gitleaks or TruffleHog, secret scanning, DAST in test, and log-redaction review. Never probe third-party systems without written authorization. |
| 130 | `PERMISSION_ESCALATION_TRACE.sh` | Not highly valuable | Low | Use `sudo -l`, SUID/SGID checks, `getcap -r`, policy review, and authorized privilege-escalation testing. This is a scoped penetration test, not a generic script. |
| 131 | `TRUST_BOUNDARY_BREACH_TEST.sh` | Not highly valuable | Low | Use threat modeling, policy-as-code, network-policy tests, and authorized adversarial testing. A generic script cannot validate a trust boundary. |
| 132 | `DENIAL_OF_SERVICE_TRIGGER.sh` | Not highly valuable | Low | Requires written authorization and an isolated target. Use approved application-level security testing with rate limits and stop conditions; never test denial of service in production. |
| 133 | `SESSION_FIXATION_TEST.sh` | Not highly valuable | Low | Use ZAP or Burp session tests plus a review of token rotation, cookie flags, and server-side invalidation. Session behavior is application-specific. |
| 134 | `NETWORK_HANDSHAKE_VERIFIER.sh` | Not highly valuable | Low | Use `openssl s_client`, mTLS or SPIFFE identity checks, certificate policy, and service inventory. Handshake identity is protocol- and peer-specific. |
| 135 | `DNS_CONFUSION_TEST.sh` | Not highly valuable | Low | Use resolver and DNSSEC validation tools (`dig +dnssec`, `delv`), cloud DNS audit logs, and change control. Do not attempt spoofing without authorization. |
| 136 | `PROTOCOL_VIOLATION_AUDITOR.sh` | Not highly valuable | Low | Use protocol-specific tests or fuzzing in an isolated environment. A generic wrong-protocol generator creates noise; many services already reject invalid protocol framing. |
| 137 | `OUTLIER_IDENTIFIER.sh` | Not highly valuable | Low | Duplicate of #67. Use monitoring-platform anomaly detection or a statistical tool with sufficient baseline; not a generic local outlier script. |
| 138 | `SIGMA_LEVEL_COMPARATOR.sh` | Not highly valuable | Low | Duplicate of #67. Compare against SLO/statistical baselines in the monitoring platform; a sigma threshold needs service history and seasonality. |
| 139 | `BASELINE_SHIFT_DETECTOR.sh` | Not highly valuable | Low | Duplicate of #67. Use time-series trend or change-point detection in monitoring and review it against SLOs; not a custom script. |

### New high-value control-plane scripts (#140–#149)

These ten are new ideas, not recategorizations of rejected rows. Each is
deterministic and read-only by default, and encodes a team-owned fact, contract,
or policy that a generic utility cannot know. None duplicates an earlier entry.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 140 | `service_catalog_lint.py` | **Highly valuable** | **High** | **Build:** validate the Git-owned service catalog against its schema, required ownership, tier, on-call, runbook and health fields, and cross-service dependency references. Unlike #5, it owns the team's catalog contract and relationship rules; run it in CI and before on-call reviews. |
| 141 | `config_contract_check.py` | **Highly valuable** | **High** | **Build:** have each service declare required, optional, typed, and secret config keys; compare that contract with rendered Deployment, Compose, or systemd config per environment. Report missing, unknown, or wrong-type keys without values. It complements #16's drift prompt without diffing secret values. |
| 142 | `change_impact_report.py` | **Highly valuable** | **High** | **Build:** map a planned change to upstream and downstream services, tier-1 paths, owners, and the rollback boundary using the catalog and dependency data. Read-only; fail on unknown ownership or missing dependency records before a change is scheduled. |
| 143 | `deploy_policy_gate.py` | **Highly valuable** | **High** | **Build:** one read-only CD decision point that evaluates the change-freeze calendar, active incident, SLO burn, and in-flight changes from signed policy and current inputs, returning allow or deny with evidence. It must never deploy or auto-approve; reuse OPA or Argo policy where already present. |
| 144 | `vuln_exception_ledger.py` | **Highly valuable** | **High** | **Build:** validate risk-acceptance records for finding, package or image digest, scope, justification, compensating control, approver, ticket, and expiry. Fail expired or unapproved exceptions in CI and warn before expiry. Risk acceptance stays human; this is not another scanner. |
| 145 | `release_evidence_bundle.py` | **Highly valuable** | **High** | **Build:** produce one signed evidence bundle per release from commit/PR, CI run, artifact digest, SBOM or signature, plan/check output, approval, deployment event, and post-deploy result. Missing evidence is an error; never pass by default. |
| 146 | `postmortem_action_check.py` | **Highly valuable** | **High** | **Build:** verify postmortem actions have an owner, due date, ticket or PR, measurable completion evidence, and verification result. Report overdue or unverified actions instead of accepting a bare tracker "done"; never auto-close. |
| 147 | `privileged_access_evidence.py` | **Highly valuable** | **High** | **Build:** read-only Linux evidence pack for access review: UID-0 accounts, sudo grants, privileged groups, authorized_keys fingerprints, SUID/SGID files, and file capabilities. Never read private keys or print secrets; flag unreadable sources. This feeds skill #54. |
| 148 | `oncall_coverage_check.py` | **Highly valuable** | **High** | **Build:** join catalog tiers and rotation references with exported schedules and escalation policy; fail on unowned tier-1 or tier-2 services, coverage gaps, or missing escalation targets for the next N days. No paging or schedule mutation. |
| 149 | `capacity_quota_gate.py` | **Highly valuable** | **High** | **Build:** preflight requested vCPU, GPU, memory, storage, IP, and Kubernetes quota against current headroom before provisioning or scaling. Return the exact limiting constraint and owner; read-only. Use cloud and cluster inventory as inputs. |

### Hiring-portfolio high-value scripts (#150–#159)

These ten respond to the request for ideas that also make a strong hiring
portfolio. Each produces a measurable before/after story, a defensible design
decision, and a safe failure mode. They are net-new and do not duplicate a prior
row. Choose two or three to build deeply; do not present the whole list as one
interview project.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 150 | `alert_contract_lint.py` | **Highly valuable** | **High** | **Build:** validate alert rules against the service catalog: owner, tier, runbook link, severity, human action, and routing target. Detect orphaned or duplicate alerts without touching the monitoring system. Makes alert quality measurable. |
| 151 | `slo_contract_lint.py` | **Highly valuable** | **High** | **Build:** require every tier-1 or tier-2 service to declare SLI, SLO, measurement window, error-budget policy, and dashboard and burn-rate alert links. Validate references and owners without recomputing SLOs; expose services that are effectively unmeasured. |
| 152 | `restore_evidence_coverage.py` | **Highly valuable** | **High** | **Build:** consume #7's restore-test output and verify every in-scope service has a recent tested restore, declared RPO/RTO, owner, and evidence link. Fail on stale or missing drills; read-only and not a replacement for the restore runner. |
| 153 | `training_drain_gate.py` | **Highly valuable** | **High** | **Build:** before draining a GPU or CPU node running training jobs, check job ownership, checkpoint age and completeness, replica redundancy, and disruption budget; list blocked jobs and a safe drain set. Read-only; never evict. |
| 154 | `secret_ownership_inventory.py` | **Highly valuable** | **High** | **Build:** inventory secret metadata from the manager and workload references: owner, consumers, rotation policy, age, expiry, and orphan status. Never retrieve values. Show secrets lacking rotation or ownership or shared across environments. |
| 155 | `cost_allocation_lint.py` | **Highly valuable** | **High** | **Build:** validate mandatory ownership and cost-center labels in cloud inventory or billing exports, attribute recurring spend to teams, and list unallocated or orphaned resources. This is a cost-governance check, not a new billing system. |
| 156 | `canary_health_gate.py` | **Highly valuable** | **High** | **Build:** compare canary and baseline error-rate and latency distributions against predeclared thresholds and minimum sample sizes; return go or no-go with uncertainty. Read-only; never shift traffic or roll back, and require valid baseline metrics. |
| 157 | `k8s_upgrade_readiness.py` | **Highly valuable** | **High** | **Build:** preflight a cluster upgrade: deprecated or removed APIs, version skew, node readiness, addon and CSI compatibility, PDB and workload safety, backups, quotas, and rollback plan. Read-only; report blockers with owners. |
| 158 | `eol_exposure_register.py` | **Highly valuable** | **High** | **Build:** join SBOM and asset data to lifecycle dates for OS, runtime, base images, and packages; list EOL or soon-EOL components with owner and service. This is lifecycle risk, separate from CVE scanning. |
| 159 | `agent_permission_inventory.py` | **Highly valuable** | **High** | **Build:** inventory AI-agent and automation identities from the IdP, service accounts, and tool permissions: owner, credential type and age, scopes, and approval path. Flag unused, overprivileged, or ownerless access. Metadata only; never export secrets. |

### Small, shareable portfolio scripts (#160–#169)

These are deliberately smaller than the control-plane scripts: one crisp
diagnostic, one command, explainable in a short demo. Each is still scored on
operational value; the portfolio advantage is a recognizable problem and a
visual or measurable result. Posting them cannot guarantee attention or a
top-percentile outcome, and star counts are not a value criterion.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 160 | `systemd_unit_explainer.py` | **Highly valuable** | **High** | **Build:** for one unit, show the effective settings after vendor, default, and drop-in precedence, which fragment supplies each override, and ignored or conflicting settings. Read-only around `systemctl cat/show` and `systemd-analyze verify`; publish a before/after example and tests. |
| 161 | `what_listens.py` | **Highly valuable** | **High** | **Build:** join local listening sockets to PID, cgroup, systemd unit, and container; show bind address and owning command. Read-only and local. It maps ownership rather than scanning or fingerprinting a remote service like #10 or #18. |
| 162 | `disk_detective.py` | **Highly valuable** | **High** | **Build:** explain block or inode exhaustion: largest directories, deleted-but-open files, journald usage, dnf cache, old kernels, and container images. Propose cleanup candidates but do not delete; require explicit paths and verify after cleanup. |
| 163 | `oom_autopsy.py` | **Highly valuable** | **High** | **Build:** explain an OOM kill from the kernel journal, cgroup `memory.events` and `memory.peak`, limits, process RSS, and recent growth. Distinguish a cgroup limit hit from host pressure and name the cgroup. Never change limits. |
| 164 | `cron_explainer.py` | **Highly valuable** | **High** | **Build:** show a cron or systemd timer's next runs in the requested timezone, including DST skips or overlaps, with command and user. Use `systemd-analyze calendar` for timers; flag ambiguous cron expressions. Read-only; no schedule editing. |
| 165 | `sudo_policy_explainer.py` | **Highly valuable** | **High** | **Build:** explain a user's effective sudo privileges by expanding aliases and Defaults, then flag `ALL`, NOPASSWD, and wildcard command rules with their source line. Read-only and authorized-only. It explains #147 evidence; it does not grant or test privilege escalation. |
| 166 | `kubectl_pending_why.py` | **Highly valuable** | **High** | **Build:** classify why a Pending pod cannot schedule: events, resources, taints, affinity, PVC, quota, priority, or image pull. Show the scheduler message and next diagnostic command. Read-only; no YAML mutation or automatic eviction. |
| 167 | `dns_path_check.py` | **Highly valuable** | **High** | **Build:** compare the system resolver, configured recursive resolver, and authoritative name servers for the CNAME/A/AAAA chain, TTL, DNSSEC result, and differences. Read-only with explicit timeouts; no zone changes. |
| 168 | `cert_chain_explainer.py` | **Highly valuable** | **High** | **Build:** show the served leaf and intermediate chain, SAN coverage, expiry, signature algorithm, and trust result, with a concise next step. Optionally check a supplied local certificate/key match. Never dump private keys. |
| 169 | `reboot_preflight.py` | **Highly valuable** | **High** | **Build:** before a reboot, report active interactive sessions, running jobs and cluster drain state, package locks, failed units, pending updates, and required boot health checks. Read-only recommendation; never reboot, and treat unknown state as a blocker. |

### Security-focused additions (#170–#174)

These five extend the security set into access, cloud, agent, and supply-chain
risks. They are new candidates, not builds yet; none repeats a previous entry.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 170 | `cloud_iam_privilege_diff.py` | **Highly valuable** | **High** | **Build:** compare two cloud IAM policy snapshots and report newly granted admin or wildcard actions, cross-account trust changes, and reachable privilege-escalation paths with the exact policy statement. Read-only; normalize provider exports and fail on unknown actions. This is a change-review gate, not a full CSPM. |
| 171 | `break_glass_grant_ledger.py` | **Highly valuable** | **High** | **Build:** validate emergency-access records: owner, incident, approver, scope, start, expiry, and revocation evidence. Flag active grants past expiry and missing approvals against an IdP or cloud export. It never grants access. |
| 172 | `k8s_rbac_risk_paths.py` | **Highly valuable** | **High** | **Build:** analyze RBAC bindings, Roles, ClusterRoles, service accounts, and workload identities to find paths to cluster-admin or sensitive resources (`bind`, `escalate`, `impersonate`, pod create, secret read). Rank by reachability and owner; no mutation. |
| 173 | `agent_action_timeline.py` | **Highly valuable** | **High** | **Build:** for one agent identity and time window, join IdP sign-in events, gateway or tool calls, cloud audit events, and approval records into one chronological, redacted timeline. Show gaps and unknown actions; read-only, no log mutation. |
| 174 | `affected_artifact_blast_radius.py` | **Highly valuable** | **High** | **Build:** given an incident CVE, package, image digest, or dependency, query SBOM and running-image inventory to list affected workloads, hosts, owners, and the first safe fix. Read-only and evidence-linked; never auto-remediate. |

### Hardening and change-risk additions (#175–#184)

These ten extend the deeper security and change-safety work. They are new
candidates, not builds yet, and none repeats an existing script.

| # | Candidate | Value as a shared script | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 175 | `firewall_explain.py` | **Highly valuable** | **High** | **Build:** given interface, source, destination, port, and protocol, explain the effective host firewall decision and the zone or rule that matched; read-only. Use firewalld/nftables evidence and show ambiguous or missing rules; no rule editing. |
| 176 | `iac_plan_risk_report.py` | **Highly valuable** | **High** | **Build:** parse a Terraform or OpenTofu plan in JSON and flag destroy/replace on stateful resources, widened IAM or public ingress, secret outputs, and provider changes against a signed risk policy. Read-only and evidence-linked; never apply. |
| 177 | `secure_boot_attestation.py` | **Highly valuable** | **High** | **Build:** report Secure Boot state, kernel lockdown, module signatures, bootloader and cmdline, MOK enrollments, and unsigned or tainted modules. Read-only; fail clearly when the host cannot supply evidence, and never auto-remediate. |
| 178 | `k8s_workload_privilege_audit.py` | **Highly valuable** | **High** | **Build:** scan workload specs for privileged containers, host PID/IPC/network, hostPath, added capabilities, root user, writable root filesystem, and missing seccomp/profile controls. Group by namespace and owner; read-only and policy-configurable. |
| 179 | `package_repo_trust_audit.py` | **Highly valuable** | **High** | **Build:** inspect enabled dnf repositories for HTTPS, GPG signature checks, trusted key provenance, unexpected priorities, and duplicate or disabled security settings. Flag exceptions with source files; never rewrite repo config. |
| 180 | `ssh_host_key_audit.py` | **Highly valuable** | **High** | **Build:** inventory SSH host-key algorithms and fingerprints from an approved host list and compare with the recorded trust baseline. Report changed, missing, weak, or unknown keys with last-seen evidence; do not auto-accept keys. |
| 181 | `dnf_update_impact.py` | **Highly valuable** | **High** | **Build:** preview pending dnf updates: security advisories, kernel or core packages, services whose binaries will change, restart or reboot likelihood, and required verification. Use vendor repos and never install, restart, or reboot. |
| 182 | `sshd_policy_audit.py` | **Highly valuable** | **High** | **Build:** evaluate effective `sshd -T` output against a signed policy for auth methods, root login, ciphers, KEX, MACs, forwarding, idle timeout, and subsystem; cite every deviation. Read-only; no reload and no config edit. |
| 183 | `selinux_label_drift.py` | **Highly valuable** | **High** | **Build:** find files whose SELinux context differs from policy (for example `restorecon -n -R` and `matchpathcon`), summarize by owning package or path pattern, and report only. Never run restorecon or change booleans; pair with #53 for remediation. |
| 184 | `root_ca_trust_audit.py` | **Highly valuable** | **High** | **Build:** compare trusted CA certificates against an approved baseline; report added, removed, or changed roots, weak keys, expiry, and unmanaged source files. Read-only; never modify the trust store or fetch missing certificates. |

## Duplicate audit

**Check method:** normalized candidate names first, then the intended artifact
and outcome. There are no exact name collisions within either assessment or
between them. Nineteen rows describe the same artifact as a canonical row and
are counted once in the unique-candidate column. Duplicate rows remain in place
for traceability and point to their canonical row. Every duplicate is
Not highly valuable and Low, so collapsing them changes no build decision.

| Duplicate row(s) | Canonical | Duplicated idea |
| --- | ---: | --- |
| 26 | 11 | Checksum verification against a known-good baseline |
| 31 | 16 | File-permission audit for excessive access |
| 36 | 34 | Port and network-exposure report against a baseline |
| 46, 115 | 22 | CPU and memory profiling to identify inefficiency or leaks |
| 57 | 53 | Kubernetes liveness/readiness probe review |
| 56, 79, 114, 121 | 109 | Resource rightsizing and overcommit analysis |
| 76, 116 | 88 | Disk I/O bottleneck and throughput measurement |
| 84 | 78 | GPU utilization optimization |
| 105, 137, 138, 139 | 67 | Metric anomaly or drift detection |
| 118 | 24 | Load test to find the throughput limit or degradation knee |
| 125 | 21 | Version-to-version benchmark comparison |

The following adjacent ideas were intentionally **not** merged. They share
tools or a domain, but have a different output or scope:

- #54 (declared requirement versus provisioned allocation) and #56 (live usage
  audit); #56 itself collapses into the rightsizing entry #109.
- #39 (verify a rollback) and #55 (perform a rollback).
- #71 (compare model versions) and #106 (explain performance variance).
- #94 (experiment/run tracking) and #96 (hyperparameter grid generation).
- #17, #35, and #102 (dependency scan, TLS validation, and scan aggregation).
- #40 and #103 (compliance report and compliance trace evidence).
- #98–#101 (separate injected faults: stateful, latency, CPU/memory, and I/O).
- #117, #120, and #123 (concurrency, dynamic-workload, and burst tests) versus
  #24's throughput-knee test: different workload shapes using the same load
  testing tools.
- #112 and #113 (baseline snapshot and per-process attribution) versus #22's
  time-series profiling: different outputs in the same observability family.
- #17, #102, and #127 (dependency, composite, and OS-package vulnerability
  scanning) share a vulnerability-management workflow but cover different
  inputs and remediation paths.
- #35 and #134 (TLS policy validation and peer-identity handshake checks) are
  adjacent TLS checks with different outputs.
- #62 and #135 (normal service DNS resolution and DNS spoofing or redirection
  testing) are different security questions.
- #20, #29, and #129 (repository secret scanning, process-environment review,
  and service credential-exposure testing) target different leak surfaces.
- #37, #98–#101, and #132 are distinct stress, fault-injection, and
  application-level denial-of-service tests; all require scope and approval.
- The new high-value rows #140–#149 were checked against all earlier rows and
  each other: they add distinct outputs (catalog contract, config contract,
  impact graph, policy gate, exception ledger, evidence bundle, action closure,
  access evidence, on-call coverage, quota gate). #147 supplies evidence for
  skill #54; the script and skill are complementary, not duplicates.
- The hiring-portfolio rows #150–#159 were checked against all earlier rows:
  alert quality, SLO coverage, restore evidence, training drain safety, secret
  metadata, cost allocation, canary comparison, Kubernetes upgrade preflight,
  lifecycle exposure, and agent identity are distinct outputs. Some pair with
  skills (#150 with #63, #151 with #63, #152 with #64, #157 with #67, #159
  with #68, #146 with #70); the script produces evidence and the skill guides
  the decision.
- The small portfolio scripts #160–#169 were checked against all earlier rows:
  unit precedence, listener ownership, disk attribution, OOM attribution,
  timer explanation, sudo-rule expansion, pending-pod scheduling, DNS path,
  certificate-chain explanation, and reboot preflight are distinct from the
  broad triage runner and from one another. #165 explains the evidence collected
  by #147; #161 is a local ownership map, not remote scanning (#10/#18).
- The security additions #170–#174 were checked against all earlier rows:
  cloud IAM policy diff, break-glass grants, Kubernetes RBAC paths, agent
  action timelines, and affected-artifact blast radius are distinct. #170 is
  a snapshot diff, not a full CSPM; #174 is incident-specific blast radius,
  not a generic dependency scan.
- The hardening additions #175–#184 were checked against all earlier rows:
  firewall decision explanation, IaC plan risk, boot attestation, workload
  privilege, package-repo trust, SSH host keys, dnf update impact, effective
  sshd policy, SELinux label drift, and root-CA trust are distinct. Scripts
  and skills that touch the same control are complementary: #175 explains a
  firewall decision while #51 validates Kubernetes NetworkPolicy; #177 checks
  boot trust while #126 inventories kernel modules; #180 checks host keys
  while #147 reviews authorized keys; #183 reports label drift while #53
  diagnoses a denial.

## Numbering note

#1–#40 are the first two assessments; #41–#111 are the container, Kubernetes,
ML/DataOps, AI-lab, and advanced lists; #112–#125 are the resource-measurement
list; #126–#139 are the security-validation list; #140–#149 are the
high-value control-plane list; #150–#159 are the hiring-portfolio scripts;
#160–#169 are the simple, shareable portfolio scripts; #170–#174 are the
security additions; #175–#184 are the hardening and change-risk additions.
All 184 entries are scored. Six Markdown candidates embedded in the script
lists —
`OPERATIONAL_RISK_MATRIX.md`, `BI_METRIC_GENERATOR.md`,
`METRIC_TO_BUSINESS_TRANSLATOR.md`, `ARCHITECT_REVIEW_SYNTHESIZER.md`,
`FINAL_GO_LIVE_READINESS_CHECK.md`, and `SENTIMENT_ANALYSIS_PREPARER.md` — are
scored in the skill assessment as #31–#34, #50, and #51.

## Other supplied material

An earlier large dump also included 14 broad curriculum topics, a dashboard
architecture, a 15-item internal-tool list, and a 15-item security-tool survey.
They are not single script candidates and are not scored in this file. Broad
topics are not actionable artifacts; the dashboard and tool lists need a
product/architecture evaluation with owners, data sources, and a security
model before they could become build candidates.
