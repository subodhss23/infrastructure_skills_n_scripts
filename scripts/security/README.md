# Security

Read-only evidence and policy helpers for access and host hardening.

| Script | Use it to |
| --- | --- |
| [`affected_artifact_blast_radius.py`](affected_artifact_blast_radius.py) | Map a CVE, package, dependency, or digest to affected assets. |
| [`break_glass_grant_ledger.py`](break_glass_grant_ledger.py) | Validate emergency grants, expiry, and revocation evidence. |
| [`cloud_iam_privilege_diff.py`](cloud_iam_privilege_diff.py) | Find new wildcard actions, trust, and escalation capabilities. |
| [`package_repo_trust_audit.py`](package_repo_trust_audit.py) | Audit dnf repository signature and transport settings. |
| [`privileged_access_evidence.py`](privileged_access_evidence.py) | Inventory UID-0, sudo, keys, SUID/SGID, and capabilities. |
| [`root_ca_trust_audit.py`](root_ca_trust_audit.py) | Check root CA expiry, weak keys, and baseline changes. |
| [`secret_ownership_inventory.py`](secret_ownership_inventory.py) | Flag unowned, stale, expired, or shared secret metadata. |
| [`secure_boot_attestation.py`](secure_boot_attestation.py) | Collect Secure Boot, lockdown, and taint evidence. |
| [`selinux_label_drift.py`](selinux_label_drift.py) | Preview files that `restorecon` would relabel. |
| [`ssh_host_key_audit.py`](ssh_host_key_audit.py) | Compare SSH host-key fingerprints with a baseline. |
| [`sshd_policy_audit.py`](sshd_policy_audit.py) | Audit effective `sshd -T` settings against a baseline. |
| [`vuln_exception_ledger.py`](vuln_exception_ledger.py) | Validate scoped, approved, unexpired risk exceptions. |

The tools never retrieve secret values or change access controls.
