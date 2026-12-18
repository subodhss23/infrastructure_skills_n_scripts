from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import k8s_upgrade_readiness as kur


def snapshot() -> dict:
    return {
        "cluster": {"current_version": "1.29.4", "target_version": "1.30.2"},
        "nodes": [{"name": "worker-1", "version": "1.29.4", "ready": True}],
        "addons": [{"name": "cni", "owner": "platform", "compatible": True}],
        "deprecated_apis": [],
        "workloads": [
            {
                "namespace": "payments",
                "name": "api",
                "owner": "payments",
                "replicas": 2,
                "local_storage": False,
                "pdbs": [{"name": "api-pdb", "allows_drain": True}],
            }
        ],
        "backup": {"etcd_snapshot": "s3://backup/etcd", "restore_tested": True},
        "rollback_plan": "snapshot restore documented",
        "quotas_sufficient": True,
    }


class K8sUpgradeReadinessTests(unittest.TestCase):
    def test_clean_snapshot_is_ready(self) -> None:
        decision = kur.assess(snapshot())
        self.assertTrue(decision.ready)
        self.assertEqual(decision.blockers, ())

    def test_skipping_minor_version_and_deprecated_api_block(self) -> None:
        data = snapshot()
        data["cluster"]["target_version"] = "1.31.0"
        data["deprecated_apis"] = [{"api": "batch/v1beta1 CronJob", "instances": 2, "owner": "payments"}]
        codes = {item.code for item in kur.assess(data).findings}
        self.assertIn("unsupported-version-step", codes)
        self.assertIn("deprecated-api", codes)

    def test_node_readiness_and_skew(self) -> None:
        data = snapshot()
        data["nodes"][0]["ready"] = False
        data["nodes"][0]["version"] = "1.28.0"
        decision = kur.assess(data)
        codes = {item.code for item in decision.findings}
        self.assertIn("node-not-ready", codes)
        self.assertIn("node-version-skew", codes)
        self.assertFalse(decision.ready)

    def test_workload_pdb_and_replica_safety(self) -> None:
        data = snapshot()
        data["workloads"][0]["replicas"] = 1
        data["workloads"][0]["local_storage"] = True
        data["workloads"][0]["pdbs"] = [{"name": "api-pdb", "allows_drain": False}]
        data["workloads"][0]["owner"] = ""
        codes = {item.code for item in kur.assess(data).findings}
        self.assertIn("single-replica-workload", codes)
        self.assertIn("local-storage-workload", codes)
        self.assertIn("pdb-blocks-drain", codes)
        self.assertIn("workload-owner-missing", codes)

    def test_backup_rollback_and_quota_required(self) -> None:
        data = snapshot()
        data["backup"]["restore_tested"] = False
        data["rollback_plan"] = ""
        data["quotas_sufficient"] = False
        codes = {item.code for item in kur.assess(data).findings}
        self.assertIn("backup-unproven", codes)
        self.assertIn("rollback-plan-missing", codes)
        self.assertIn("quota-insufficient", codes)
        self.assertFalse(kur.assess(data).ready)

    def test_addon_compatibility(self) -> None:
        data = snapshot()
        data["addons"][0]["compatible"] = False
        data["addons"][0]["owner"] = ""
        codes = {item.code for item in kur.assess(data).findings}
        self.assertIn("addon-incompatible", codes)
        self.assertIn("addon-owner-missing", codes)


if __name__ == "__main__":
    unittest.main()
