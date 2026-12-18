from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import reboot_preflight as rp


def completed(stdout: str, returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(["test"], returncode, stdout, "")


class RebootPreflightTests(unittest.TestCase):
    def test_verdict_treats_unknown_as_blocked(self) -> None:
        checks = [rp.Check("a", "pass", ""), rp.Check("b", "unknown", "")]
        self.assertEqual(rp.verdict(checks), "BLOCKED")
        self.assertEqual(rp.verdict([rp.Check("a", "warn", "")]), "REVIEW")
        self.assertEqual(rp.verdict([rp.Check("a", "pass", "")]), "READY")

    def test_package_activity_blocks_on_dnf_process(self) -> None:
        with patch.object(rp, "_run", return_value=completed("123 dnf\n456 python3\n")):
            check = rp.package_activity_check()
        self.assertEqual(check.status, "block")
        self.assertIn("123 dnf", check.detail)

    def test_systemd_checks_report_failed_units(self) -> None:
        outputs = iter(
            [
                completed("running\n"),
                completed("foo.service loaded failed failed demo\n"),
                completed(""),
            ]
        )
        with patch.object(rp.shutil, "which", return_value="/usr/bin/systemctl"), patch.object(
            rp, "_run", side_effect=lambda *a, **k: next(outputs)
        ):
            checks = rp.systemd_checks()
        by_name = {item.name: item for item in checks}
        self.assertEqual(by_name["systemd-state"].status, "pass")
        self.assertEqual(by_name["failed-units"].status, "block")
        self.assertEqual(by_name["systemd-jobs"].status, "pass")

    def test_kube_node_requires_cordon_and_drain(self) -> None:
        node = completed(json.dumps({"spec": {"unschedulable": True}}))
        pods = completed(json.dumps({"items": [{"status": {"phase": "Running"}}]}))
        with patch.object(rp.shutil, "which", return_value="/usr/bin/kubectl"), patch.object(
            rp, "_run", side_effect=[node, pods]
        ):
            checks = rp.kube_node_check("gpu-1", None)
        self.assertEqual(checks[0].status, "block")
        self.assertIn("remain assigned", checks[0].detail)

    def test_kube_node_clean_cordon_passes(self) -> None:
        node = completed(json.dumps({"spec": {"unschedulable": True}}))
        pods = completed(json.dumps({"items": [{"status": {"phase": "Succeeded"}}]}))
        with patch.object(rp.shutil, "which", return_value="/usr/bin/kubectl"), patch.object(
            rp, "_run", side_effect=[node, pods]
        ):
            checks = rp.kube_node_check("gpu-1", None)
        self.assertEqual(checks[0].status, "pass")

    def test_human_render_includes_verdict_and_caution(self) -> None:
        rendered = rp.render_human("host", [rp.Check("demo", "pass", "ok")])
        self.assertIn("Verdict: READY", rendered)
        self.assertIn("not proof of safety", rendered)


if __name__ == "__main__":
    unittest.main()
