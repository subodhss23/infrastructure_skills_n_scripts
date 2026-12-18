from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import k8s_workload_privilege_audit as kwa


def hardened_pod() -> dict:
    return {
        "metadata": {"name": "good", "namespace": "prod"},
        "spec": {
            "securityContext": {
                "runAsNonRoot": True,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": "app",
                    "securityContext": {
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "capabilities": {"drop": ["ALL"]},
                    },
                }
            ],
        },
    }


def hostile_pod() -> dict:
    return {
        "metadata": {"name": "bad", "namespace": "prod"},
        "spec": {
            "hostNetwork": True,
            "hostPID": True,
            "hostIPC": True,
            "volumes": [{"name": "root", "hostPath": {"path": "/"}}],
            "containers": [
                {
                    "name": "app",
                    "securityContext": {
                        "privileged": True,
                        "capabilities": {"add": ["SYS_ADMIN"]},
                        "allowPrivilegeEscalation": True,
                        "runAsUser": 0,
                        "readOnlyRootFilesystem": False,
                    },
                    "ports": [{"hostPort": 8080}],
                }
            ],
        },
    }


class WorkloadPrivilegeTests(unittest.TestCase):
    def test_hardened_pod_has_no_findings(self) -> None:
        self.assertEqual(kwa.audit_pod(hardened_pod()), [])

    def test_hostile_pod_reports_critical_and_high_risks(self) -> None:
        findings = kwa.audit_pod(hostile_pod())
        codes = {item.code for item in findings}
        self.assertIn("privileged-container", codes)
        self.assertIn("dangerous-capability", codes)
        self.assertIn("host-path", codes)
        self.assertIn("host-namespace", codes)
        self.assertIn("privilege-escalation", codes)
        self.assertIn("root-user", codes)
        self.assertIn("host-port", codes)
        self.assertEqual(sum(1 for item in findings if item.code == "host-namespace"), 3)

    def test_missing_privilege_escalation_setting_is_not_a_pass(self) -> None:
        pod = hardened_pod()
        del pod["spec"]["containers"][0]["securityContext"]["allowPrivilegeEscalation"]
        codes = {item.code for item in kwa.audit_pod(pod)}
        self.assertIn("privilege-escalation", codes)

    def test_missing_seccomp_is_reported(self) -> None:
        pod = hardened_pod()
        del pod["spec"]["securityContext"]["seccompProfile"]
        codes = {item.code for item in kwa.audit_pod(pod)}
        self.assertIn("seccomp-unset", codes)

    def test_render_human_includes_workload_identity(self) -> None:
        result = kwa.render_human(kwa.audit_pod(hostile_pod()))
        self.assertIn("prod/bad", result)
        self.assertIn("privileged-container", result)


if __name__ == "__main__":
    unittest.main()
