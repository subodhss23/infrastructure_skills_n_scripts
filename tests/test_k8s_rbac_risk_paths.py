from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import k8s_rbac_risk_paths as krp


def snapshot() -> dict:
    return {
        "roles": [
            {
                "kind": "ClusterRole",
                "metadata": {"name": "admin-like"},
                "rules": [{"apiGroups": ["*"], "resources": ["*"], "verbs": ["*"]}],
            },
            {
                "kind": "Role",
                "metadata": {"name": "secret-reader", "namespace": "payments"},
                "rules": [{"apiGroups": [""], "resources": ["secrets"], "verbs": ["get", "list"]}],
            },
            {
                "kind": "ClusterRole",
                "metadata": {"name": "binder"},
                "rules": [{"apiGroups": ["rbac.authorization.k8s.io"], "resources": ["clusterroles"], "verbs": ["bind"]}],
            },
            {
                "kind": "ClusterRole",
                "metadata": {"name": "configmap-reader"},
                "rules": [{"apiGroups": [""], "resources": ["configmaps"], "verbs": ["get"]}],
            },
        ],
        "bindings": [
            {
                "kind": "ClusterRoleBinding",
                "metadata": {"name": "admins"},
                "roleRef": {"kind": "ClusterRole", "name": "admin-like"},
                "subjects": [{"kind": "User", "name": "alice"}],
            },
            {
                "kind": "RoleBinding",
                "metadata": {"name": "sa-secret", "namespace": "payments"},
                "roleRef": {"kind": "Role", "name": "secret-reader"},
                "subjects": [{"kind": "ServiceAccount", "name": "api", "namespace": "payments"}],
            },
            {
                "kind": "ClusterRoleBinding",
                "metadata": {"name": "devs-bind"},
                "roleRef": {"kind": "ClusterRole", "name": "binder"},
                "subjects": [{"kind": "Group", "name": "devs"}],
            },
            {
                "kind": "RoleBinding",
                "metadata": {"name": "bob-cm", "namespace": "default"},
                "roleRef": {"kind": "ClusterRole", "name": "configmap-reader"},
                "subjects": [{"kind": "User", "name": "bob"}],
            },
        ],
        "workloads": [
            {"namespace": "payments", "name": "api", "owner": "payments", "serviceAccountName": "api"}
        ],
    }


class RbacRiskPathTests(unittest.TestCase):
    def test_admin_wildcard_subject(self) -> None:
        findings = krp.analyze(snapshot())
        alice = [item for item in findings if item.subject == "User:alice"]
        codes = {item.code for item in alice}
        self.assertIn("wildcard-permissions", codes)
        self.assertIn("secret-read", codes)
        self.assertIn("pod-create", codes)

    def test_service_account_secret_read_has_owner(self) -> None:
        findings = krp.analyze(snapshot())
        sa = [item for item in findings if item.subject == "ServiceAccount:payments/api"]
        self.assertIn("secret-read", {item.code for item in sa})
        self.assertEqual(sa[0].owner, "payments")
        self.assertIn("RoleBinding:payments/sa-secret", sa[0].path)

    def test_bind_path_and_clean_configmap_reader(self) -> None:
        findings = krp.analyze(snapshot())
        codes_by_subject = {}
        for item in findings:
            codes_by_subject.setdefault(item.subject, set()).add(item.code)
        self.assertIn("rbac-bind", codes_by_subject.get("Group:devs", set()))
        self.assertNotIn("User:bob", codes_by_subject)

    def test_cluster_admin_reference_without_role_object(self) -> None:
        data = snapshot()
        data["bindings"].append(
            {
                "kind": "ClusterRoleBinding",
                "metadata": {"name": "super"},
                "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
                "subjects": [{"kind": "User", "name": "root-operator"}],
            }
        )
        findings = krp.analyze(data)
        self.assertIn("cluster-admin-binding", {item.code for item in findings if item.subject == "User:root-operator"})

    def test_snapshot_shape_validation(self) -> None:
        with self.assertRaises(ValueError):
            krp.analyze({"roles": [], "bindings": "not-a-list"})


if __name__ == "__main__":
    unittest.main()
