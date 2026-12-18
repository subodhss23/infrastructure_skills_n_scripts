# Governance

Policy, evidence, catalog, cost, and quality gates. These consume
JSON/TOML/CSV-like exports and rarely touch a live host.

| Script | Use it to |
| --- | --- |
| [`alert_contract_lint.py`](alert_contract_lint.py) | Check alert ownership, action, runbook, and routing. |
| [`canary_health_gate.py`](canary_health_gate.py) | Compare canary error and latency summaries against thresholds. |
| [`change_impact_report.py`](change_impact_report.py) | Compute affected services, owners, and rollback boundary. |
| [`cost_allocation_lint.py`](cost_allocation_lint.py) | Validate ownership/cost-center labels and allocate spend. |
| [`deploy_policy_gate.py`](deploy_policy_gate.py) | Evaluate freeze, incidents, SLO burn, approvals, and in-flight changes. |
| [`eol_exposure_register.py`](eol_exposure_register.py) | Report EOL and soon-EOL components with owners. |
| [`iac_plan_risk_report.py`](iac_plan_risk_report.py) | Flag risky Terraform/OpenTofu plan changes. |
| [`oncall_coverage_check.py`](oncall_coverage_check.py) | Find missing on-call rotations, coverage gaps, and escalation targets. |
| [`postmortem_action_check.py`](postmortem_action_check.py) | Validate owners, due dates, and verification of postmortem actions. |
| [`release_evidence_bundle.py`](release_evidence_bundle.py) | Validate and digest release evidence; optionally sign it. |
| [`service_catalog_lint.py`](service_catalog_lint.py) | Validate TOML service catalog ownership, tiers, and dependencies. |
| [`slo_contract_lint.py`](slo_contract_lint.py) | Require SLI, SLO, window, dashboard, and budget links for tier-1/2 services. |

These are decision aids only; they never deploy, page, or close a ticket.
