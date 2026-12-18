# Security skills

Procedures for access review, privilege changes, secrets, and security review.

| Skill | Use when |
| --- | --- |
| [`break-glass-access.md`](break-glass-access.md) | An incident needs temporary elevated access with approval and a recorded expiry. |
| [`cloud-iam-access-review.md`](cloud-iam-access-review.md) | Cloud roles, trust policies, keys, or wildcard grants need an owner review. |
| [`credential-exposure-response.md`](credential-exposure-response.md) | A password, key, token, or secret may have leaked. |
| [`host-access-review.md`](host-access-review.md) | You need a UID-0, sudo, SSH key, SUID, and capability review on a Linux host. |
| [`k8s-rbac-review.md`](k8s-rbac-review.md) | You need to find who can read secrets, create pods, or reach cluster-admin. |
| [`selinux-denial-triage.md`](selinux-denial-triage.md) | An AVC denial or unexpected file context blocks a service. |
| [`sshd-change-safety.md`](sshd-change-safety.md) | An sshd change must be validated without locking out administrators. |
| [`supply-chain-incident-response.md`](supply-chain-incident-response.md) | A dependency, package, image, or build artifact is compromised. |
| [`threat-model-new-service.md`](threat-model-new-service.md) | A new service or trust boundary needs a STRIDE model before launch. |
| [`vulnerability-exception-review.md`](vulnerability-exception-review.md) | A CVE finding needs a time-boxed risk-acceptance review. |
