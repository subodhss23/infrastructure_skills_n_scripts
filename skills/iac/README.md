# Infrastructure-as-code skills

Review and recovery procedures for Terraform/OpenTofu and Ansible.

| Skill | Use when |
| --- | --- |
| [`terraform-change-review.md`](terraform-change-review.md) | A Terraform/OpenTofu plan needs replacement, IAM, network, and rollback review. |
| [`terraform-state-recovery.md`](terraform-state-recovery.md) | A state lock, missing object, or address mismatch needs controlled diagnosis. |
| [`ansible-change-safety.md`](ansible-change-safety.md) | An Ansible role or playbook is about to change production hosts. |
| [`ansible-failure-triage.md`](ansible-failure-triage.md) | An Ansible task failed, a host is unreachable, or a rerun is not idempotent. |
