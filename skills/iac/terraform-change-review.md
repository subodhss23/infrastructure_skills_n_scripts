---
name: terraform-change-review
description: Review a Terraform or OpenTofu plan before apply. Use after generating a saved plan to check replacements, deletions, IAM and network exposure, provider changes, state context, and rollback evidence.
compatibility: Terraform or OpenTofu with a configured state backend and read access to the target workspace. The plan JSON helper needs Python 3.12+.
---

# Terraform Change Review

A plan is a proposal tied to one state snapshot and one workspace. Review it
before applying, but do not treat a saved plan as proof that the target is
still the same. Never apply without an owner, context check, and rollback plan.

## Use when / do not use when

Use when a Terraform or OpenTofu change is proposed, when a plan includes
replacement or deletion, when an IAM or network rule changes, or before a
production apply.

Do not use for state surgery, imports, or backend recovery —
use `terraform-state-recovery`. Do not use to approve a plan you did not
generate in the correct workspace and commit.

## Inputs and preconditions

- Repository commit, module/stack path, backend, workspace, environment, and
  provider versions/lock file.
- The exact plan file and a JSON export from it; the planned change ticket,
  owner, window, and approver.
- A backup/snapshot or recovery strategy for stateful resources.
- Target health baseline and post-apply verification steps.
- `scripts/governance/iac_plan_risk_report.py` from this repo.

Run from the repository root. Record `terraform version` (or `tofu version`),
the backend/workspace, and who generated the plan. Never paste secrets from
state or environment into the review.

## Procedure

1. **Confirm context before trusting the plan.** From the intended module
   directory run `terraform workspace show`, `terraform version`, and inspect
   the backend/alias configuration. Confirm the commit, AWS/GCP/Azure account
   or project, and environment match the ticket. A plan from another
   workspace/account is invalid even if it looks reasonable.

2. **Generate or verify a fresh plan.** Use the approved CI or local workflow
   to produce a saved plan in the target context (`terraform plan -out=...`).
   Record the commit and plan-file checksum, and note who ran it. A shared
   plan may be stale if state or providers changed; check whether your
   workflow re-plans at apply time. Do not hand-edit plan or state files.

3. **Export and run the risk report.** Convert the saved plan with
   `terraform show -json <plan> > plan.json`, then use the repository helper:
   `python3 scripts/governance/iac_plan_risk_report.py plan.json --fail-on high`.
   Use `--json` for machine-readable evidence. Read its findings, then
   inspect the human plan diff (`terraform show -no-color <plan>` or the CI
   plan output). The helper is a review aid, not a complete policy engine.

4. **Review the important changes.** For every `replace` or `delete`, name
   the resource, why the provider cannot update it in place, and its data
   impact. Check security groups, public CIDRs, IAM wildcards, secret
   values, encryption, provider upgrades, and unexpected `create_before_destroy`
   or `force_destroy` behavior. Flag deprecated provider arguments and
   resources owned by another team. Do not accept "provider says replacement"
   without a stateful-data check.

5. **Stop on unexplained drift.** A plan that includes changes nobody
   requested may indicate manual drift or wrong state. Compare the plan
   against the ticket and recent deployments. Record the resource addresses
   and evidence; do not apply a mixed change just to see what happens.

6. **Get approval for the exact change.** Review with the resource/service
   owner and note any blast radius, maintenance window, state lock owner, and
   required backup/snapshot. For a stateful replacement or delete, the
   recovery plan must be tested and the approver named. Keep the saved plan
   unchanged until apply.

7. **Apply only the approved plan.** Use the reviewed saved plan with the
   approved workflow; do not run an unreviewed auto-approved plan or a new
   implicit plan disguised as the same change. Watch the apply output for
   unexpected resources or errors. If the state changed since planning,
   stop and re-plan/review instead of forcing a lock or state surgery.

8. **Verify and record.** Check outputs, resource IDs, health endpoints,
   access tests, logs, and the owner's acceptance checks. Record the plan
   checksum, commit, apply result, changed resources, state version, and
   rollback status. If rollback is needed, create a new reviewed plan; do
   not edit state or delete resources to "fix" the result.

## Verification

The change is verified when the applied resources match the reviewed plan,
the target owner's functional checks pass, no unexpected destroy/replace
occurred, and state/plan evidence is attached. A successful `terraform apply`
exit is not proof; check the resulting system from outside and confirm the
rollback or recovery path is still available.

## Failure handling

- **Wrong workspace/account/commit:** stop. Replan in the correct context;
  never apply the mismatched plan.
- **State lock conflict:** identify the lock owner and wait or use the
  documented unlock process. Do not remove a lock or run `force-unlock`
  without the state owner's approval.
- **Unexpected delete/replace of stateful data:** stop and confirm the backup,
  dependency impact, and owner. Do not allow the plan to proceed on "it will
  probably work".
- **Apply fails partway:** keep the terminal output and state/plan artifacts;
  do not rerun blindly or edit state. Escalate with the exact failed resource.
  Revert via a reviewed plan/backup, not ad-hoc console changes.
- **Drift is found:** record it separately from this change. Do not mix a
  drift cleanup into an unrelated release.

## Output

Provide:

1. Commit, module/stack, backend/workspace/environment, plan checksum, and owner.
2. Change summary: create/update/replace/delete, resource addresses, and
   sensitive/IAM/network findings.
3. Risk-report result, approvals, backup state, and verification plan.
4. Apply result, post-apply checks, rollback status, and any residual risk.
