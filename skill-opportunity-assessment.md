# Skill and Markdown Opportunity Assessment

This is the canonical assessment for skill and Markdown prompt ideas. Script
ideas belong in [script-opportunity-assessment.md](script-opportunity-assessment.md).

- **Assessed:** 2026-12-18
- **Scope:** 86 scored skill/prompt markdown entries (#1–#86); 83 unique candidates after the duplicate audit
- **Lens:** shared agent guidance for a small infrastructure team; RHEL 10 as the reference platform
- **Companion:** [Script Opportunity Assessment](script-opportunity-assessment.md)
- **Status:** decision record plus first public implementation; see Implementation log

Most rows are prompt fragments, not complete Agent Skills. Forty-eight are finished
categorized skill files with the required `name` and `description` frontmatter,
explicit triggers, inputs, verification, and stop conditions: 36 scored
candidates plus twelve supplemental user-requested skills. They are listed in the
Implementation log. The remaining rows are scored as potential skill or
markdown artifacts.

**Numbering:** #1–#15 are the original prompt list. The next prompt list is
#16–#30, the four Markdown candidates embedded in the earlier script-like
lists are #31–#34, the advanced Markdown list is #35–#49,
`FINAL_GO_LIVE_READINESS_CHECK.md` from the resource-testing list is #50, and
`SENTIMENT_ANALYSIS_PREPARER.md` from the security-validation list is #51.
The high-value RHEL operating skills are #52–#61. The hiring-portfolio skills
are #62–#71. The simple, shareable portfolio skills are #72–#81. Repeated
lists were ignored. The focused security skills are #82–#86.

## Implementation log

Public implementation: **DONE** through 2026-12-18. Forty-eight skills were built and
validated. Run `python3 -m unittest discover -s tests -v` from the repository
root.

All 36 High-priority skills are implemented, plus twelve supplemental
user-requested skills.

| # | Idea | Actual skill file | Companion script | Status |
| ---: | --- | --- | --- | --- |
| 73 | `DISK_FULL_EMERGENCY.md` | [skills/diagnostics/disk-full-emergency.md](skills/diagnostics/disk-full-emergency.md) | [scripts/diagnostics/disk_detective.py](scripts/diagnostics/disk_detective.py) | **Done** |
| 74 | `OOM_AUTOPSY.md` | [skills/diagnostics/oom-autopsy.md](skills/diagnostics/oom-autopsy.md) | [scripts/diagnostics/oom_autopsy.py](scripts/diagnostics/oom_autopsy.py) | **Done** |
| 75 | `SYSTEMD_UNIT_DEBUG.md` | [skills/diagnostics/systemd-unit-debug.md](skills/diagnostics/systemd-unit-debug.md) | [scripts/diagnostics/systemd_unit_explainer.py](scripts/diagnostics/systemd_unit_explainer.py) | **Done** |
| 76 | `K8S_PENDING_POD_TRIAGE.md` | [skills/containers/k8s-pending-pod-triage.md](skills/containers/k8s-pending-pod-triage.md) | [scripts/containers/kubectl_pending_why.py](scripts/containers/kubectl_pending_why.py) | **Done** |
| 78 | `USE_PERFORMANCE_TRIAGE.md` | [skills/diagnostics/use-performance-triage.md](skills/diagnostics/use-performance-triage.md) | — | **Done** |
| 9 | `GOAL_TROUBLESHOOT_DOWNTIME.md` | [skills/incident-response/service-incident-triage.md](skills/incident-response/service-incident-triage.md) | — | **Done** |
| 52 | `RHEL_PACKAGE_UPDATE_SAFETY.md` | [skills/operations/rhel-package-update-safety.md](skills/operations/rhel-package-update-safety.md) | [scripts/operations/dnf_update_impact.py](scripts/operations/dnf_update_impact.py) | **Done** |
| 53 | `SELINUX_DENIAL_TRIAGE.md` | [skills/security/selinux-denial-triage.md](skills/security/selinux-denial-triage.md) | [scripts/security/selinux_label_drift.py](scripts/security/selinux_label_drift.py) | **Done** |
| 54 | `HOST_ACCESS_REVIEW.md` | [skills/security/host-access-review.md](skills/security/host-access-review.md) | [scripts/security/privileged_access_evidence.py](scripts/security/privileged_access_evidence.py) | **Done** |
| 55 | `CREDENTIAL_EXPOSURE_RESPONSE.md` | [skills/security/credential-exposure-response.md](skills/security/credential-exposure-response.md) | — | **Done** |
| 56 | `SSHD_CHANGE_SAFETY.md` | [skills/security/sshd-change-safety.md](skills/security/sshd-change-safety.md) | [scripts/security/sshd_policy_audit.py](scripts/security/sshd_policy_audit.py) | **Done** |
| 57 | `HOST_DECOMMISSION.md` | [skills/operations/host-decommission.md](skills/operations/host-decommission.md) | [scripts/governance/change_impact_report.py](scripts/governance/change_impact_report.py) | **Done** |
| 58 | `RHEL_BOOT_FAILURE_RECOVERY.md` | [skills/operations/rhel-boot-failure-recovery.md](skills/operations/rhel-boot-failure-recovery.md) | [scripts/security/selinux_label_drift.py](scripts/security/selinux_label_drift.py) | **Done** |
| 59 | `RHEL_MAJOR_UPGRADE_READINESS.md` | [skills/operations/rhel-major-upgrade-readiness.md](skills/operations/rhel-major-upgrade-readiness.md) | [scripts/security/package_repo_trust_audit.py](scripts/security/package_repo_trust_audit.py) | **Done** |
| 60 | `KERNEL_CRASH_TRIAGE.md` | [skills/incident-response/kernel-crash-triage.md](skills/incident-response/kernel-crash-triage.md) | — | **Done** |
| 61 | `GPU_NODE_ADMISSION.md` | [skills/containers/gpu-node-admission.md](skills/containers/gpu-node-admission.md) | — | **Done** |
| 62 | `VULNERABILITY_EXCEPTION_REVIEW.md` | [skills/security/vulnerability-exception-review.md](skills/security/vulnerability-exception-review.md) | [scripts/security/vuln_exception_ledger.py](scripts/security/vuln_exception_ledger.py) | **Done** |
| 63 | `SLO_AND_ALERT_REVIEW.md` | [skills/governance/slo-and-alert-review.md](skills/governance/slo-and-alert-review.md) | — | **Done** |
| 64 | `BACKUP_RESTORE_DRILL.md` | [skills/backup/backup-restore-drill.md](skills/backup/backup-restore-drill.md) | [scripts/containers/capacity_quota_gate.py](scripts/containers/capacity_quota_gate.py) | **Done** |
| 65 | `COMPROMISED_HOST_TRIAGE.md` | [skills/incident-response/compromised-host-triage.md](skills/incident-response/compromised-host-triage.md) | — | **Done** |
| 66 | `NETWORK_CHANGE_SAFETY.md` | [skills/network/network-change-safety.md](skills/network/network-change-safety.md) | [scripts/network/firewall_explain.py](scripts/network/firewall_explain.py) | **Done** |
| 67 | `KUBERNETES_UPGRADE_READINESS.md` | [skills/containers/kubernetes-upgrade-readiness.md](skills/containers/kubernetes-upgrade-readiness.md) | — | **Done** |
| 68 | `AGENT_ACCESS_REVIEW.md` | [skills/agents/agent-access-review.md](skills/agents/agent-access-review.md) | — | **Done** |
| 69 | `THREAT_MODEL_NEW_SERVICE.md` | [skills/security/threat-model-new-service.md](skills/security/threat-model-new-service.md) | — | **Done** |
| 70 | `POST_INCIDENT_REVIEW.md` | [skills/incident-response/post-incident-review.md](skills/incident-response/post-incident-review.md) | — | **Done** |
| 71 | `CAPACITY_PLANNING_REVIEW.md` | [skills/governance/capacity-planning-review.md](skills/governance/capacity-planning-review.md) | [scripts/containers/capacity_quota_gate.py](scripts/containers/capacity_quota_gate.py) | **Done** |
| 72 | `UNKNOWN_HOST_ORIENTATION.md` | [skills/diagnostics/unknown-host-orientation.md](skills/diagnostics/unknown-host-orientation.md) | [scripts/diagnostics/what_listens.py](scripts/diagnostics/what_listens.py) | **Done** |
| 77 | `DNS_FAILURE_TRIAGE.md` | [skills/network/dns-failure-triage.md](skills/network/dns-failure-triage.md) | [scripts/network/dns_path_check.py](scripts/network/dns_path_check.py) | **Done** |
| 79 | `SAFE_REBOOT.md` | [skills/operations/safe-reboot.md](skills/operations/safe-reboot.md) | [scripts/operations/reboot_preflight.py](scripts/operations/reboot_preflight.py) | **Done** |
| 80 | `RUNBOOK_FROM_INCIDENT.md` | [skills/incident-response/runbook-from-incident.md](skills/incident-response/runbook-from-incident.md) | — | **Done** |
| 81 | `CONFIG_PRECEDENCE_FINDER.md` | [skills/diagnostics/config-precedence-finder.md](skills/diagnostics/config-precedence-finder.md) | [scripts/diagnostics/systemd_unit_explainer.py](scripts/diagnostics/systemd_unit_explainer.py) | **Done** |
| 82 | `CLOUD_IAM_ACCESS_REVIEW.md` | [skills/security/cloud-iam-access-review.md](skills/security/cloud-iam-access-review.md) | — | **Done** |
| 83 | `BREAK_GLASS_ACCESS.md` | [skills/security/break-glass-access.md](skills/security/break-glass-access.md) | [scripts/security/break_glass_grant_ledger.py](scripts/security/break_glass_grant_ledger.py) | **Done** |
| 84 | `K8S_RBAC_REVIEW.md` | [skills/security/k8s-rbac-review.md](skills/security/k8s-rbac-review.md) | — | **Done** |
| 85 | `COMPROMISED_AGENT_CONTAINMENT.md` | [skills/agents/compromised-agent-containment.md](skills/agents/compromised-agent-containment.md) | [scripts/security/privileged_access_evidence.py](scripts/security/privileged_access_evidence.py) | **Done** |
| 86 | `SUPPLY_CHAIN_INCIDENT_RESPONSE.md` | [skills/security/supply-chain-incident-response.md](skills/security/supply-chain-incident-response.md) | [scripts/security/package_repo_trust_audit.py](scripts/security/package_repo_trust_audit.py) | **Done** |
| — | `AGENT_FILE_CHANGE_CONTROL.md` (user-requested) | [skills/agents/agent-file-change-control.md](skills/agents/agent-file-change-control.md) | — | **Done** |
| — | `TERRAFORM_CHANGE_REVIEW.md` (user-requested) | [skills/iac/terraform-change-review.md](skills/iac/terraform-change-review.md) | [scripts/governance/iac_plan_risk_report.py](scripts/governance/iac_plan_risk_report.py) | **Done** |
| — | `TERRAFORM_STATE_RECOVERY.md` (user-requested) | [skills/iac/terraform-state-recovery.md](skills/iac/terraform-state-recovery.md) | — | **Done** |
| — | `ANSIBLE_CHANGE_SAFETY.md` (user-requested) | [skills/iac/ansible-change-safety.md](skills/iac/ansible-change-safety.md) | — | **Done** |
| — | `ANSIBLE_FAILURE_TRIAGE.md` (user-requested) | [skills/iac/ansible-failure-triage.md](skills/iac/ansible-failure-triage.md) | — | **Done** |
| — | `BACKUP_REPOSITORY_HEALTH.md` (user-requested) | [skills/backup/backup-repository-health.md](skills/backup/backup-repository-health.md) | [scripts/backup/restore_evidence_coverage.py](scripts/backup/restore_evidence_coverage.py) | **Done** |
| — | `NETWORK_PATH_TRIAGE.md` (user-requested) | [skills/network/network-path-triage.md](skills/network/network-path-triage.md) | [scripts/network/dns_path_check.py](scripts/network/dns_path_check.py) | **Done** |
| — | `TLS_CERTIFICATE_TRIAGE.md` (user-requested) | [skills/network/tls-certificate-triage.md](skills/network/tls-certificate-triage.md) | [scripts/network/cert_chain_explainer.py](scripts/network/cert_chain_explainer.py) | **Done** |
| — | `K8S_NODE_NOTREADY_TRIAGE.md` (user-requested) | [skills/containers/k8s-node-notready-triage.md](skills/containers/k8s-node-notready-triage.md) | — | **Done** |
| — | `POD_CRASHLOOP_TRIAGE.md` (user-requested) | [skills/containers/pod-crashloop-triage.md](skills/containers/pod-crashloop-triage.md) | — | **Done** |
| — | `CLOCK_SKEW_TRIAGE.md` (user-requested) | [skills/diagnostics/clock-skew-triage.md](skills/diagnostics/clock-skew-triage.md) | — | **Done** |
| — | `ONCALL_SHIFT_HANDOFF.md` (user-requested) | [skills/governance/oncall-shift-handoff.md](skills/governance/oncall-shift-handoff.md) | [scripts/governance/oncall_coverage_check.py](scripts/governance/oncall_coverage_check.py) | **Done** |

The `—` rows are supplemental skills requested after the original scoring; they
do not change the 86-candidate totals.

Structural skill checks live in
[tests/test_skill_files.py](tests/test_skill_files.py). The full suite has 288
passing tests at this log entry. The development host is macOS, so real RHEL
10 kernel, systemd, and Kubernetes integrations still need target-host smoke
tests; the parsers and fixtures exercise those paths.

## Decision summary

| Outcome | Scored entries | Unique candidates after duplicate audit |
| --- | ---: | ---: |
| Highly valuable as a shared skill or markdown artifact | 36 | 36 |
| Not highly valuable as a shared skill or markdown artifact | 50 | 47 |
| **High priority — approved for the first build cycle** | **36** | **36** |
| Medium priority — revisit only after a stated prerequisite | 4 | 4 |
| Low priority — do not make a separate artifact | 46 | 43 |

**First-cycle decision:** the High-priority build slate is **#9**, reshaped
into a single `service-incident-triage` skill, plus **#52–#86**. It remains a
candidate menu for a portfolio and a small team: choose a small tranche per
cycle, not all 36 skills in parallel. #9 absorbs #14, #15, #23, and #24 as
output views and handoff structure, and calls the repository's read-only
diagnostics instead of reimplementing probes or commands.

**Value and priority are different questions.** Four candidates have a useful
future shape but lack a prerequisite: an actual logging consumer, a golden-path
deployment mechanism, telemetry/benchmark evidence, or a known certificate
issuer and inventory. They are Medium, not first-cycle work.

## Rating rule

**Highly valuable** means I would approve a shared, maintained skill or
markdown artifact. The candidate must meet all of these tests:

- A recurring, high-cost workflow with non-obvious decisions across more than
  one service, host, or team.
- It changes agent behavior: explicit procedure, inputs, stop conditions, and
  verification, not merely a persona, principle, or command list.
- Reusable with supplied inputs and not duplicating `AGENTS.md`, vendor
  documentation, or an existing runbook.
- A measurable reliability, safety, or consistency gain.
- The gain is worth the context, review, and maintenance cost.

**Not highly valuable** means no separate shared artifact. The underlying
concern may be important; a persona prompt, a restated policy, a command
cheat sheet, or an unparameterized task prompt does not meet the bar.

| Priority | Meaning |
| --- | --- |
| **High** | Build in the first cycle. Only a Highly valuable candidate can be High. |
| **Medium** | Worth revisiting after the named prerequisite is known or a narrower scope is proven. Do not build now. |
| **Low** | Do not create a separate artifact. Use `AGENTS.md`, vendor documentation, an existing tool, or team-local guidance. |

Priority applies to a *separate* artifact. A Low row can still contribute to
a High initiative; its decision text says so.

This is not a persona-writing exercise. "You are a senior engineer" does not
supply the procedure, evidence requirements, or stop conditions that make an
agent reliable.

## First-cycle build

### #9 — reshape `GOAL_TROUBLESHOOT_DOWNTIME.md` into `skills/incident-response/service-incident-triage.md`

**Value:** Highly valuable · **Priority:** High · **Absorbs:** #14, #15, #23, #24

**What to build.** One skill for the first response when a critical service is
down or degraded. The skill owns judgment and communication around the
diagnostic; it does not own the probe implementation.

The skill must:

- Trigger on an outage, degradation, or alert — not on a planned change,
  feature request, or routine health check.
- Establish impact and scope first: affected service, users, start time, recent
  changes, and whether this is a possible security or data-loss incident. Stop
  and escalate if so.
- Collect evidence read-only. Call the approved triage/readiness CLI from the
  script assessment. If it is unavailable, use only the minimal declared native
  checks; do not restart a service just to "see what happens."
- Separate observed fact from hypothesis and name the next test for each
  hypothesis. The original instruction to propose "the single most likely root
  cause" is rejected: do not present a guess as a cause before evidence
  confirms it.
- State stop conditions: uncertain blast radius, likely data loss or security
  impact, a required privileged change, or a failed verification. Ask for
  explicit approval before any restart, rollback, or configuration mutation.
- After an approved repair, verify with the same check manifest and confirm
  that the symptom actually cleared. Record what changed and how to revert it.
- Produce two views from the same facts:
  - **Engineer view:** commands run, observed output, interpretation, open
    hypotheses, next tests, and owner.
  - **Management view:** impact, risk, downtime estimate or an explicit
    "unknown," confidence, next update time, and decision needed (#14).
- Use #23's escalation and Tier-1/Tier-2 handoff: the first responder records
  evidence and open hypotheses, then transfers ownership explicitly. Use #24's
  report fields for the incident record: what, when, impact, cause status
  (confirmed, suspected, or unknown), actions, and owners.
- Include no secret values and no unbounded log or environment dumps.

**Why this passes.** Outage response is high-stakes and repeated. It benefits
from one consistent evidence path, a ban on speculative root-cause claims, and
outputs that work for both responders and management. It is skill-shaped
because it guides judgment; the deterministic probing stays in the approved
CLI. It removes the original prompt's dangerous shortcut of naming a root
cause after four checks.

**Build gate.** Run the skill against a historical incident tabletop and one
test scenario. It must produce an evidence-backed timeline, an explicit
unknown where appropriate, and a safe next action. It must call a defined
probe interface rather than accumulating command snippets that will rot. If
that interface does not exist, keep this as a runbook draft, not a skill.

**Out of scope.** Auto-remediation, postmortem ownership, alert-rule design,
application code debugging beyond first response, and inventing downtime
estimates.

## Revisit later

| # | Candidate | Narrower scope worth considering | Prerequisite | Decision |
| ---: | --- | --- | --- | --- |
| 7 | `CONSTRAINT_LOGGING_STANDARD.md` | A schema-backed team logging standard: event fields, UTC timestamps, severity, correlation ID, redaction, retention, and a consumer-owned schema. It is a document, not a skill. | An actual log pipeline or schema consumer and team agreement. | Not highly valuable as written · Medium priority |
| 8 | `GOAL_DEPLOY_NEW_SERVICE.md` | A deployment-readiness skill: verify artifact and environment prerequisites, invoke the team's existing golden-path deployment, check health, and record rollback. It also absorbs the healthy-state checklist (#19) and dry-run evidence (#26). It must not invent Ansible or Terraform templates. | An existing golden-path deployment mechanism and service-owner inputs. | Not highly valuable as written · Medium priority |
| 10 | `GOAL_PERFORMANCE_TUNE.md` | Measurement-first performance investigation: define the symptom and baseline, choose one evidence-backed hypothesis, change one variable, re-measure, and roll back if needed. Do not demand three speculative strategies and ROI numbers. | Telemetry and a benchmark harness for at least one service. | Not highly valuable as written · Medium priority |
| 22 | `CERTIFICATE_ROTATION_PLAN.md` | A certificate lifecycle runbook or skill: inventory and expiry alerting, renewal, validation of chain and key in staging, atomic deployment, service reload, external verification, and rollback. Use cert-manager, ACME, or Red Hat IdM where they fit. | A known certificate issuer, inventory, and reload path; confirm supported automation does not already cover it. | Not highly valuable as written · Medium priority |

Do not promote any of these to High until the prerequisite is satisfied and the
result has a concrete trigger, inputs, verification, and stop conditions.

## Full assessment

Value below means **value as a shared skill or markdown artifact**, not the
importance of the subject.

| # | Candidate | Value as a shared artifact | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 1 | `ROLE_DEFINITION_SYSADMIN.md` | Not highly valuable | Low | Persona-only prompt with no procedure or verification. `AGENTS.md` already carries the stability and safety rules. Do not create a "senior sysadmin" skill. |
| 2 | `ROLE_DEFINITION_SRE.md` | Not highly valuable | Low | Persona plus general SLO and high-availability language. SLO work needs service-specific definitions and data, not a role prompt. |
| 3 | `ROLE_DEFINITION_CI_CD_ENGINEER.md` | Not highly valuable | Low | A role statement does not provide the team's pipeline, environments, or approval rules. Put durable rules in `AGENTS.md`; put a specific procedure in a targeted skill only when one exists. |
| 4 | `ROLE_DEFINITION_SECURITY_AUDITOR.md` | Not highly valuable | Low | "Review all configuration, permissions, and network settings" is unbounded and implies authority the agent may not have. Use OpenSCAP/SCAP, compliance platform evidence, and scoped review tasks. |
| 5 | `CONSTRAINT_BASELINE_RHEL.md` | Not highly valuable | Low | Already covered in `AGENTS.md`, including RHEL 10, systemd, dnf, SELinux, and Quadlet. A second copy would drift; the "version X" placeholder adds ambiguity. |
| 6 | `CONSTRAINT_PERMISSIONS_POLICY.md` | Not highly valuable | Low | Generic least-privilege guidance is already in `AGENTS.md`. Task-specific expected owners, modes, and capability limits belong in a concrete procedure. |
| 7 | `CONSTRAINT_LOGGING_STANDARD.md` | Not highly valuable | Medium | The prompt confuses logs, reports, and tickets. Rewrite only as a schema-backed logging standard with an actual consumer; see Revisit later. |
| 8 | `GOAL_DEPLOY_NEW_SERVICE.md` | Not highly valuable | Medium | Needs a real service and deployment platform. Revisit as a readiness procedure around an existing golden path, not as a generator for templates. |
| 9 | `GOAL_TROUBLESHOOT_DOWNTIME.md` | **Highly valuable** | **High** | **Build:** `skills/incident-response/service-incident-triage.md`. One evidence-backed first-response skill absorbing the reporting, triage-flow, and report-template candidates; it calls the approved triage CLI. |
| 10 | `GOAL_PERFORMANCE_TUNE.md` | Not highly valuable | Medium | No metrics or baseline make speculative optimization and ROI claims likely. Revisit as a measurement-first investigation after telemetry and a benchmark exist. |
| 11 | `TOOL_COMMAND_BASE_LINUX.md` | Not highly valuable | Low | Command preference is not a skill. `netstat` is deprecated on RHEL (use `ss`), and defaults such as `grep` may not fit the task. Use current man pages and exact commands inside a task procedure. |
| 12 | `TOOL_COMMAND_PACKAGE_MGMT.md` | Not highly valuable | Low | A dnf command list is reference material, not a repeatable decision workflow. Updating the whole system needs explicit scope and approval. Prefer dnf documentation and the task's rollback plan. |
| 13 | `TOOL_COMMAND_SYSTEMD.md` | Not highly valuable | Low | "Use systemctl exclusively" is wrong: daemon-reload, journalctl, systemd-analyze, drop-ins, and unit files all matter. Use current systemd documentation and a task-specific service procedure. |
| 14 | `REPORT_LEVEL_FOR_MANAGEMENT.md` | Not highly valuable | Low | Fold into #9's management view: impact, risk, downtime estimate or unknown, confidence, next update. A standalone "no jargon" prompt invites invented precision. |
| 15 | `REPORT_LEVEL_FOR_DEEP_DEBUG.md` | Not highly valuable | Low | Fold into #9's engineer view: commands, observed output, interpretation, hypotheses, next tests. A separate reporting persona duplicates what the skill already requires. |
| 16 | `CONFIG_DRIFT_DETECT.md` | Not highly valuable | Low | Use IaC plan, Ansible check mode, GitOps drift detection, or cloud config-diff tools. A prompt comparing configs cannot prove semantic equivalence; define expected state in code. |
| 17 | `IDEMPOTENCY_REQUIREMENTS.md` | Not highly valuable | Low | A principle, not a skill. `AGENTS.md` already requires idempotency and plan-first behavior for mutating automation. Concrete mechanisms belong in each script's design. |
| 18 | `VERSION_CONTROL_SYNC.md` | Not highly valuable | Low | Use the GitOps/CD platform and deployment metadata (commit SHA and artifact digest) to prove traceability. A markdown procedure cannot make running state traceable. |
| 19 | `HEALTHY_STATE_VERIFIER.md` | Not highly valuable | Low | Fold into #8's deployment-readiness skill and the #15 probe manifest in the script assessment. Do not create a second checklist or restate generic checks. |
| 20 | `TEMPLATING_VARIABLES_GUIDE.md` | Not highly valuable | Low | Precedence rules are tool-specific (Helm values, env substitution, app config) and already documented. Link to the tool's documentation instead of writing a generic guide. |
| 21 | `INFRA_TEMPLATE_STANDARDIZATION.md` | Not highly valuable | Low | Organization-specific naming, tagging, and metadata belong in a template/policy repo and policy-as-code. Build it only after the team approves the rules; use #8's golden path. |
| 22 | `CERTIFICATE_ROTATION_PLAN.md` | Not highly valuable | Medium | Revisit as a certificate lifecycle runbook or skill once the issuer and inventory are known; cert-manager, ACME, or IdM may remove the need. See Revisit later. |
| 23 | `INCIDENT_TRIAGE_FLOWCHART.md` | Not highly valuable | Low | Fold into #9: scope, evidence, escalation, and Tier-1-to-Tier-2 handoff. A separate flowchart would duplicate the skill and drift. |
| 24 | `INCIDENT_REPORTING_TEMPLATE.md` | Not highly valuable | Low | Fold into #9's report output: what and when, impact, cause status, actions, owners, and follow-up. A standalone template would duplicate it. |
| 25 | `OPERATIONAL_HANDOFF_CHECKLIST.md` | Not highly valuable | Low | Use the on-call and incident platform with an agreed checklist. A generic handover prompt has no authoritative data source and would get stale. |
| 26 | `DRY_RUN_VALIDATION_PROCEDURE.md` | Not highly valuable | Low | Fold into #8: `terraform plan` or `helm template` diff, schema checks, and policy checks. Native plan output and CI are the authority, not a generic procedure. |
| 27 | `METRIC_TO_ALERT_BRIDGE.md` | Not highly valuable | Low | Alerts belong in the monitoring platform's rule code (PromQL or SLO burn rate) with an owner. A generic threshold template ignores query semantics. |
| 28 | `AUTOMATION_GAP_ANALYZER.md` | Not highly valuable | Low | One-off management analysis, not a repeatable agent skill. Automation ROI needs real time and ownership data; keep it a periodic review exercise. |
| 29 | `CROSS_TEAM_COMMUNICATION_PROTOCOL.md` | Not highly valuable | Low | An organizational policy for bug versus expected behavior, not an agent skill. Use the incident/postmortem process and service ownership records. |
| 30 | `OPERATIONAL_RISK_REPORT_FINAL.md` | Not highly valuable | Low | Executive reporting requires sourced metrics and a risk model. Use the BI and incident platform; do not synthesize unspecified findings into a quarterly report. |
| 31 | `OPERATIONAL_RISK_MATRIX.md` | Not highly valuable | Low | A useful template only inside a defined risk framework. It needs business impact and likelihood data; use the GRC risk register rather than standalone markdown. |
| 32 | `BI_METRIC_GENERATOR.md` | Not highly valuable | Low | BI metrics and semantic definitions belong in the data warehouse or BI tool with an owner. A generic prompt would fabricate definitions and joins. |
| 33 | `METRIC_TO_BUSINESS_TRANSLATOR.md` | Not highly valuable | Low | Translation needs business objectives, costs, and model thresholds. A generic prompt risks false precision; use a scoped communication with real numbers. |
| 34 | `ARCHITECT_REVIEW_SYNTHESIZER.md` | Not highly valuable | Low | Strategic investment cases need verified cost, risk, and benefit data. Use an architecture review process, not an AI narrative built from unstated findings. |
| 35 | `SERVICE_ARCHITECTURE_MATRIX.md` | Not highly valuable | Low | Use the service catalog, dependency discovery, tracing, and diagrams generated from sources of truth. A static prompt matrix will drift and miss runtime edges. |
| 36 | `TECHNOLOGY_STACK_DEBT_ANALYSIS.md` | Not highly valuable | Low | Use SBOMs, end-of-life data, and the asset inventory for EOL risk. Quantifying debt needs financial and incident data owned by engineering management. |
| 37 | `COST_MODEL_MODELING.md` | Not highly valuable | Low | Use billing exports, tagging and allocation, and a finance-approved cost model. An agent prompt cannot supply prices or predict workload demand. |
| 38 | `SERVICE_BOUNDS_DEFINITION.md` | Not highly valuable | Low | Boundary and API ownership decisions are organizational and architectural. Use design review and contract tests, not a generic skill. |
| 39 | `TRANS_DATA_HANDOFF_CONTRACT.md` | Not highly valuable | Low | Use data contracts in the data catalog or orchestrator (schema, freshness, ownership, quality checks). A markdown template alone cannot enforce delivery. |
| 40 | `DEPLOYMENT_PHASE_GATEWAY_MAPPING.md` | Not highly valuable | Low | Link deployment events to telemetry in the CD and observability platform; this is platform configuration. Add a task-specific runbook only for the actual service. |
| 41 | `COMPOSITE_GOAL_SYNTHESIS.md` | Not highly valuable | Low | Generic goal-framing prompt, not an operational skill. Use normal requirements and a one-page design brief; no shared artifact. |
| 42 | `AUTOMATED_REMEDIATION_WORKFLOW.md` | Not highly valuable | Low | Avoid zero-human remediation from a generic prompt. Use event-driven runbooks or controllers with approval gates, bounded blast radius, audit logs, and tested rollback. |
| 43 | `OPERATIONAL_RISK_MODELING.md` | Not highly valuable | Low | Risk quantification needs a business-approved model, data, and accountable owner. Use the GRC risk register, not a generic prompt. |
| 44 | `BUDGET_BASED_DEPLOYMENT_TIERING.md` | Not highly valuable | Low | Budget-to-environment policy is financial governance, not an agent skill. Encode it in the platform's allowed tiers with owner approval. |
| 45 | `INFRA_AS_CODE_READABILITY.md` | Not highly valuable | Low | A style guide belongs in the repo's contributing documentation after examples exist. Linters, review, and module tests enforce it better than a prompt. |
| 46 | `ENVIRONMENT_ENVIRONMENT_COMPARATOR.md` | Not highly valuable | Low | Duplicate of #16 (config drift). Use config and secret management, schema validation, and CI diff; comparing environment variables across files is not enough and must not expose secret values. |
| 47 | `BLUEPRINT_VERSION_CONTROL.md` | Not highly valuable | Low | Duplicate of #18 (version-control sync). Already standard practice and covered by `AGENTS.md` and the script rubric. Use Git and code review; a prompt cannot enforce version control. |
| 48 | `SYNCHRONIZATION_DRIFT_ANALYSIS.md` | Not highly valuable | Low | Vague. Use monotonic timestamps, stream watermarks, trace correlation, and explicit SLOs in the data pipeline. It needs a concrete producer, consumer, and measurements. |
| 49 | `OPTIMAL_RESOURCE_MAPPING.md` | Not highly valuable | Low | Needs benchmark and pricing data per workload. Use a performance and cost evaluation and the scheduler's node profiles, not a generic prompt. |
| 50 | `FINAL_GO_LIVE_READINESS_CHECK.md` | Not highly valuable | Low | Duplicate of #8's readiness gate. Use #8's deployment-readiness skill, #15's probe manifest, and a human go/no-go decision. Do not make another checklist. |
| 51 | `SENTIMENT_ANALYSIS_PREPARER.md` | Not highly valuable | Low | Out of scope for infrastructure operations. Use the data or ML pipeline's standard text preprocessing and tokenizer library; sentiment model ownership belongs to the data team. |

### New high-value RHEL operating skills (#52–#61)

These ten are new ideas, not recategorizations of rejected prompts. They cover
recurring, high-consequence workflows with explicit evidence, verification, and
stop conditions. None duplicates an earlier entry or one another.

| # | Candidate | Value as a shared artifact | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 52 | `RHEL_PACKAGE_UPDATE_SAFETY.md` | **Highly valuable** | **High** | **Build:** guarded dnf and kernel updates: scope and canary, snapshot or backup, maintenance window, `dnf updateinfo`/`needs-restarting`, service checks, reboot decision, and rollback. Never auto-reboot; stop on failed health verification. |
| 53 | `SELINUX_DENIAL_TRIAGE.md` | **Highly valuable** | **High** | **Build:** investigate AVC denials with `ausearch`/`audit2why`, verify labels with `ls -Z` and `restorecon -n`, check booleans, apply a minimal context or policy fix, and test. Never set permissive or disable SELinux; review generated policy narrowly. |
| 54 | `HOST_ACCESS_REVIEW.md` | **Highly valuable** | **High** | **Build:** review host access using #147 evidence: UID-0 accounts, sudo grants, groups, SSH keys, SUID/capabilities, service users, and ownership or expiry. Require owner confirmation before revoking and preserve a break-glass path. |
| 55 | `CREDENTIAL_EXPOSURE_RESPONSE.md` | **Highly valuable** | **High** | **Build:** respond to a confirmed secret exposure: contain, revoke or rotate, check usage and audit logs, remove exposed copies, verify the old credential fails, and document. Never print the secret; urgency never permits skipping validation. |
| 56 | `SSHD_CHANGE_SAFETY.md` | **Highly valuable** | **High** | **Build:** change sshd safely: edit drop-ins, run `sshd -t` and `sshd -T`, keep a live session and console, validate a fresh login, then close old access. Reload first; explicit rollback and lockout escalation. |
| 57 | `HOST_DECOMMISSION.md` | **Highly valuable** | **High** | **Build:** decommission a host only after owner and CMDB confirmation, monitoring/DNS/LB removal, backup and data disposition, dependency impact, and stop/wipe evidence. Use #142 to find dependents; never wipe a host that is still in use. |
| 58 | `RHEL_BOOT_FAILURE_RECOVERY.md` | **Highly valuable** | **High** | **Build:** no-boot triage via console: capture the error, try the previous kernel or emergency target, inspect fstab, initramfs, and SELinux context, snapshot before changes, then verify boot. Stop on storage or hardware failure. |
| 59 | `RHEL_MAJOR_UPGRADE_READINESS.md` | **Highly valuable** | **High** | **Build:** plan a supported major upgrade using Leapp pre-upgrade, repo and package compatibility, a cloned rehearsal, backup or snapshot, a maintenance window, rollback, and post-upgrade verification. Do not proceed with unresolved blockers. |
| 60 | `KERNEL_CRASH_TRIAGE.md` | **Highly valuable** | **High** | **Build:** after a kernel panic, collect pstore/kdump/vmcore, boot and kernel history, `sos report`, and recent changes; use `crash` or vendor analysis and a reproduction plan. Preserve the vmcore and do not assume hardware failure. |
| 61 | `GPU_NODE_ADMISSION.md` | **Highly valuable** | **High** | **Build:** gate a new or repaired GPU node: driver, CUDA, NCCL, firmware version matrix, ECC/XID, DCGM diagnostics, topology/MIG, network test, and burn-in. Keep it drained until every required test passes and record the evidence. |

### Hiring-portfolio high-value skills (#62–#71)

These ten respond to the request for ideas that also make a strong hiring
portfolio. Each has a clear before/after outcome and a safe operating
procedure. Choose two or three to produce deeply; do not present the whole list
as one interview project.

| # | Candidate | Value as a shared artifact | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 62 | `VULNERABILITY_EXCEPTION_REVIEW.md` | **Highly valuable** | **High** | **Build:** review a risk-acceptance request with #144 evidence: confirm the affected component and exposure, exploitability, compensating controls, owner, approval, expiry, and review trigger. Reject blanket or expired exceptions; never downgrade severity without evidence. |
| 63 | `SLO_AND_ALERT_REVIEW.md` | **Highly valuable** | **High** | **Build:** review the SLI from the user journey, SLO target and window, error-budget policy, burn-rate alerts, owner, runbook, and routing. Use #150 and #151 checks; require every paging alert to be actionable and every tier-1 service to be measured. |
| 64 | `BACKUP_RESTORE_DRILL.md` | **Highly valuable** | **High** | **Build:** plan and verify an application-level restore drill: choose the data set and isolated target, execute the restore, prove integrity and an app smoke test, measure RTO/RPO, clean up, and retain evidence. Never restore over production; use #152 evidence. |
| 65 | `COMPROMISED_HOST_TRIAGE.md` | **Highly valuable** | **High** | **Build:** when compromise is suspected, preserve volatile evidence, isolate per policy, engage security and legal, scope the incident, rotate exposed credentials, and rebuild from trusted media. Do not power off or clean until evidence decisions are made. |
| 66 | `NETWORK_CHANGE_SAFETY.md` | **Highly valuable** | **High** | **Build:** preflight firewall, routing, load-balancer, or DNS changes: capture current state, narrow scope, keep console or alternate access, stage, verify from both sides, and roll back. No remote cutover without out-of-band access and owner approval. |
| 67 | `KUBERNETES_UPGRADE_READINESS.md` | **Highly valuable** | **High** | **Build:** use #157 before a cluster upgrade: support matrix, deprecated APIs, addon/CSI/CNI compatibility, PDBs, workloads, backups, node pools, and rollback. Block on unresolved blockers and rehearse on a canary cluster first. |
| 68 | `AGENT_ACCESS_REVIEW.md` | **Highly valuable** | **High** | **Build:** review agent and automation identities with #159: owner, purpose, scopes, secrets, tool and network access, human approval path, expiry, revocation, and audit logging. Remove access only with owner approval. |
| 69 | `THREAT_MODEL_NEW_SERVICE.md` | **Highly valuable** | **High** | **Build:** produce a STRIDE-style threat model before launch: data flows, assets, trust boundaries, actors, abuse cases, mitigations, tests, residual risk, and owner. Tie every mitigation to an owner and verification. |
| 70 | `POST_INCIDENT_REVIEW.md` | **Highly valuable** | **High** | **Build:** run a blameless review from evidence: timeline, impact, detection and response gaps, contributing factors, what went well, and prioritized actions. Use #146 to require owners, due dates, and completion evidence; do not stop at "human error." |
| 71 | `CAPACITY_PLANNING_REVIEW.md` | **Highly valuable** | **High** | **Build:** using metrics and #149 outputs, forecast demand and saturation, identify the binding constraint, failure-domain headroom, cost, and the date the limit is reached; propose and validate a mitigation. No growth number without assumptions and confidence. |

### Small, shareable portfolio skills (#72–#81)

These are deliberately shorter, single-problem skills that are easy to publish
with a worked example. Each one still has a clear trigger, safe procedure, and
verification. Posting cannot guarantee attention or a top-percentile outcome;
the useful signal is a sharp problem, a reproducible example, and a measurable
result.

| # | Candidate | Value as a shared artifact | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 72 | `UNKNOWN_HOST_ORIENTATION.md` | **Highly valuable** | **High** | **Build:** first 15 minutes on an unfamiliar Linux host: read-only inventory of OS/kernel, boot, users, network, listeners, services, timers, mounts, capacity, package provenance, and recent changes. Stop before mutation and produce a handoff note. |
| 73 | `DISK_FULL_EMERGENCY.md` | **Highly valuable** | **High** | **Build:** stabilize a full host or volume: distinguish inode from block exhaustion, find large and deleted-open files, check journald, package and container usage, reclaim only approved items, then verify. No blind deletion; preserve evidence. |
| 74 | `OOM_AUTOPSY.md` | **Highly valuable** | **High** | **Build:** use #163 output plus kernel and cgroup evidence to explain an OOM kill, distinguish limit from host pressure, name the process or cgroup and recent growth, then recommend a scoped change. Never tune limits before confirming the cause. |
| 75 | `SYSTEMD_UNIT_DEBUG.md` | **Highly valuable** | **High** | **Build:** debug a failed or misbehaving unit with `systemctl cat/show/status`, `systemd-analyze verify`, drop-in precedence, dependencies, exit status, and recent journal. Use #160; change only after finding the effective source, then reload and verify. |
| 76 | `K8S_PENDING_POD_TRIAGE.md` | **Highly valuable** | **High** | **Build:** classify Pending pods from scheduler events and constraints: quota, resources, taints, affinity, PVC, priority, and image pull. Use #166; propose the smallest fix, test in a controlled namespace, and verify scheduling. Never delete workloads to clear the symptom. |
| 77 | `DNS_FAILURE_TRIAGE.md` | **Highly valuable** | **High** | **Build:** trace a name through `/etc/resolv.conf`, systemd-resolved or the configured stub, recursive resolver, and authoritative servers using #167; check search domains, UDP/TCP 53, DNSSEC, and TTL. Read-only; stop before resolver or zone changes. |
| 78 | `USE_PERFORMANCE_TRIAGE.md` | **Highly valuable** | **High** | **Build:** USE-method first response for a slow host or service: utilization, saturation, and errors for CPU, memory, disk, and network; use PSI, `pidstat`, `iostat`, and `ss`; tie findings to workload. Measure before tuning, one change at a time. |
| 79 | `SAFE_REBOOT.md` | **Highly valuable** | **High** | **Build:** before reboot, use #169 to confirm sessions, jobs, cluster drain, package state, and health checks; arrange out-of-band console, window, and boot verification. Reboot only with approval; if state is unknown, stop. |
| 80 | `RUNBOOK_FROM_INCIDENT.md` | **Highly valuable** | **High** | **Build:** turn a resolved incident into a tested runbook: trigger, owner, prerequisites, exact commands with expected output, decision points, stop conditions, rollback, verification, and last-tested date. Have a second engineer dry-run it. |
| 81 | `CONFIG_PRECEDENCE_FINDER.md` | **Highly valuable** | **High** | **Build:** find which configuration layer actually sets a value for a running service: app defaults, env files, systemd drop-ins, CLI flags, includes, and deployment overrides. Show the winner and source path with the value redacted; do not search for secrets. |

### Security-focused additions (#82–#86)

These five fill security gaps around cloud access, emergency access, Kubernetes
authorization, agent incidents, and supply-chain response. They are new skill
candidates and pair with scripts #170–#174.

| # | Candidate | Value as a shared artifact | Priority | Decision and reason |
| ---: | --- | --- | --- | --- |
| 82 | `CLOUD_IAM_ACCESS_REVIEW.md` | **Highly valuable** | **High** | **Build:** review cloud identities, roles, trust, and long-lived credentials with #170: unused or human assignments, wildcard or admin grants, cross-account trust, stale keys, and break-glass. Tie each finding to an owner, least-privilege replacement, and approval. |
| 83 | `BREAK_GLASS_ACCESS.md` | **Highly valuable** | **High** | **Build:** controlled emergency access: confirm the incident and approval, grant minimum scope and time, record owner and reason, verify use, and require revocation and credential rotation. Use #171 ledger; never create standing admin. |
| 84 | `K8S_RBAC_REVIEW.md` | **Highly valuable** | **High** | **Build:** review Kubernetes RBAC and workload identities with #172: who can read secrets, create pods, bind/escalate/impersonate, or reach cluster-admin through workload identity. Require path evidence, owner, smallest fix, test, and rollback. |
| 85 | `COMPROMISED_AGENT_CONTAINMENT.md` | **Highly valuable** | **High** | **Build:** for a suspected compromised agent, freeze or revoke tokens, disable tool credentials, isolate runtime, preserve logs, reconstruct actions and data with #173, rotate secondary secrets, and verify no active session. Escalate security and legal before destructive cleanup. |
| 86 | `SUPPLY_CHAIN_INCIDENT_RESPONSE.md` | **Highly valuable** | **High** | **Build:** for a compromised dependency, package, or image: confirm affected digests and exposure window with #174, stop promotion, identify deployed workloads, rebuild from a safe base, rotate build credentials, preserve evidence, verify clean SBOM and signature, then resume. |

All 86 scored entries are shown; 83 unique candidates remain after duplicate
handling.

## Duplicate audit

No candidate name is repeated within this assessment or across the script
assessment. Three entries describe the same artifact as an earlier canonical
entry. They remain as rows for traceability and count once in the unique
columns. All are Not highly valuable and Low, so the High and Medium decisions
do not change.

| Duplicate row | Canonical | Duplicated idea |
| ---: | ---: | --- |
| 46 | 16 | Compare configuration or environment values for drift |
| 47 | 18 | Keep infrastructure definitions in version control with traceability |
| 50 | 8 | Final pre-deployment readiness validation |

Adjacent entries deliberately **not** merged:

- #19 (healthy-state verification) and #26 (dry-run validation) are components
  absorbed by #8, not duplicate full artifacts.
- #14, #15, #23, and #24 are reporting or handoff components absorbed by #9.
- #48 is timing/synchronization drift in data flows; #16 is configuration drift.
- #30, #31, #34, and #43 are different outputs in the risk-reporting family
  (quarterly report, matrix, investment synthesis, feature-risk model).
- #32 and #33 are BI metric generation and ML-metric translation, with
  different consumers.
- #37 and #44 are cost modeling and budget-tier policy, not the same artifact.
- The new high-value skills #52–#61 were checked against all earlier rows:
  each covers a different operating workflow. Some intentionally use the new
  scripts (#54 uses #147; #57 uses #142); the script supplies evidence and the
  skill owns judgment, so they are complementary rather than duplicates.
- The hiring-portfolio skills #62–#71 were checked against all earlier rows:
  exception judgment, observability contract review, restore drills,
  compromised-host response, network change safety, Kubernetes upgrade
  readiness, agent access review, threat modeling, post-incident review, and
  capacity planning are distinct. Some intentionally pair with scripts
  (#62/#144, #63/#150–151, #64/#152, #67/#157, #68/#159, #70/#146,
  #71/#149): evidence automation on one side, judgment on the other.
- The small portfolio skills #72–#81 were checked against all earlier rows:
  host orientation, disk-full response, OOM analysis, unit debugging, pending
  pods, DNS failure, USE-method triage, safe reboot, runbook authoring, and
  config precedence are distinct. Paired scripts (#72 with #161, #73 with
  #162, #74 with #163, #75 with #160, #76 with #166, #77 with #167, #79 with
  #169) supply evidence; the skill owns the decision.
- The security skills #82–#86 were checked against all earlier rows: cloud
  IAM review, break-glass access, Kubernetes RBAC, compromised-agent
  containment, and supply-chain response are distinct. They pair with #170,
  #171, #172, #173, and #174 respectively; the scripts produce evidence and
  the skills drive decisions and approvals.

## Other supplied material

An earlier large dump also contained 14 broad curriculum topics (operating systems,
networking, cloud, IaC, observability, and similar), plus a dashboard
architecture, an internal-tool list, and a security-tool survey. These are not
individual skill or Markdown candidates and are not scored here. A curriculum
topic needs a concrete procedure before it can become a skill; the dashboard
and tool lists need a product and architecture assessment first.
