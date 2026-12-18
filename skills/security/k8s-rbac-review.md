---
name: k8s-rbac-review
description: Review Kubernetes RBAC and workload identities for cluster-admin paths and over-broad access. Use when auditing who can read secrets, create pods, bind roles, impersonate identities, or reach cluster-admin through a service account.
compatibility: Kubernetes with kubectl read access. Impersonation checks require permission to impersonate; the repository workload privilege helper is optional.
---

# Kubernetes RBAC Review

RBAC is additive: there are no deny rules. A safe review follows every path
that lets a subject read secrets, create workloads, or gain a higher role —
including paths through a workload identity. A role name alone is not
evidence of least privilege.

## Use when / do not use when

Use for a periodic authorization review, before a cluster or namespace is
shared, after a suspected secret read, or when a subject has a powerful
RoleBinding or ClusterRoleBinding.

Do not use to grant production permissions or to test authorization by
running destructive verbs. Do not use for pod security context questions;
use `k8s_workload_privilege_audit.py` for that separate concern.

## Inputs and preconditions

- Cluster context, namespaces in scope, review time, and cluster owner.
- Current owners for namespaces, service accounts, and applications.
- `kubectl` access that can read roles, bindings, pods, service accounts,
  and authorization checks. Record the context with
  `kubectl config current-context`.
- Permission to use `--as` impersonation only if the cluster owner approves
  it. Without it, a 403 is a coverage gap, not a "no".
- A non-production namespace if a candidate RoleBinding must be tested.

Take a timestamped snapshot before analysis:

```bash
kubectl get roles,rolebindings -A -o json
kubectl get clusterroles,clusterrolebindings -o json
```

The repository helper `python3 scripts/containers/k8s_workload_privilege_audit.py`
reviews pod-level privilege settings and is not a substitute for RBAC
analysis.

## Procedure

1. **Scope and snapshot.** Record cluster context, review time, and included
   namespaces. Export the roles, bindings, workloads, and service accounts
   listed above. Confirm whether controller-managed or aggregated roles are
   in scope; do not edit them in a review.

2. **Find powerful permissions.** For every Role and ClusterRole, flag verb
   `*` or resource `*`, `escalate`, `bind`, `impersonate`, `create` on
   `serviceaccounts/token`, `get/list/watch` on `secrets`, `create` on
   `pods`, `create` on `pods/exec`, `pods/attach`, `pods/portforward`, and
   access to `nodes/proxy`. These can lead to secrets, node access, or a
   higher role. Roles bound to `system:authenticated` or
   `system:serviceaccounts` deserve extra scrutiny.

3. **Resolve each binding.** Combine `subjects` with the referenced Role or
   ClusterRole. A RoleBinding grants only its namespace; a ClusterRoleBinding
   grants cluster-wide. Account for `automountServiceAccountToken` and any
   ServiceAccount token mounts on pods. Do not assume a service account has
   no permissions because no binding name mentions its application.

4. **Check effective access for the risky subjects.** Where permitted:

   ```bash
   kubectl auth can-i --list --as=<user> -n <namespace>
   kubectl auth can-i --list --as=system:serviceaccount:<namespace>:<serviceaccount> -n <namespace>
   kubectl auth can-i create pods --as=<subject> -n <namespace>
   ```

   Use the returned list as evidence, not as a complete security boundary.
   Record every 403 or missing impersonation permission as an evidence gap.

5. **Trace paths to higher privilege.** For example: subject can create a pod
   using a cluster-admin service account, can create a RoleBinding with
   `bind`, can read a service-account token, or can `escalate` a role. Write
   each path as `subject -> permission -> workload/resource -> target
   privilege`. Stop a path by naming the first permission that must be
   removed. Account for controller-managed bindings without modifying them.

6. **Review workload identities.** For pods that hold a service account with
   risky permissions, confirm the workload and namespace owner, the intended
   API calls, and whether `automountServiceAccountToken` can be disabled for
   this workload. Do not change shared service accounts before checking all
   their consumers. Show the evidence with `kubectl get pod <pod> -n
   <namespace> -o json` or an equivalent query.

7. **Choose the smallest approved fix.** Remove the least permission needed
   to break the path; prefer a namespace Role/RoleBinding over a
   ClusterRoleBinding, a dedicated service account over a shared one, and an
   explicit resource list over `*`. For a proposed fix, test in a
   non-production namespace or with a server-side dry run where possible. The
   owner approves before any production change.

8. **Verify with the same query.** Re-run `kubectl auth can-i` for the exact
   previous action (expect `no`), confirm the old binding is gone, and verify
   the intended application calls still succeed. If the workload becomes
   unhealthy, stop and restore only the minimum prior permission with owner
   approval. Record the result and unresolved paths.

## Verification

The review is complete when every high-power binding has a subject, owner,
decision, and evidence path; every removed permission is confirmed by a fresh
`kubectl auth can-i` query (or a documented equivalent when impersonation is
unavailable); and no unexplained path to cluster-admin, secret reading, or
namespace administration remains. A clean listing of RoleBinding names is
not proof.

## Failure handling

- **Impersonation is forbidden:** do not request broader credentials just to
  test. Review the exported objects and record that effective-access checks
  were not run.
- **A service account has unknown consumers:** mark it `investigate`; do not
  remove its binding until the owner confirms.
- **A fix breaks a workload:** stop, restore the smallest prior permission
  with approval, and record why the proposed fix was wrong.
- **A suspicious binding appears during review:** preserve the object and
  notify the cluster security owner; do not delete it in a routine review.
- **Controller-managed roles are in scope:** record who owns the controller
  and whether the binding is regenerated; do not edit generated objects.

## Output

Provide:

1. Cluster, context, scope, snapshot time, reviewer, and limits.
2. A table of subject, binding, role, permission, owner, and risk path.
3. Every path to secrets, pod creation, impersonation, or cluster-admin with
   evidence (`can-i` output or JSON object reference).
4. Approved change, test, rollback, and post-change verification.
5. Unverified subjects, unresolved paths, coverage gaps, and next review date.
