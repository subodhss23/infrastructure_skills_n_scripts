from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import kubectl_pending_why as kp


def make_pod(*, message: str = "", waiting: str = "") -> dict:
    status: dict = {"phase": "Pending"}
    if message:
        status["conditions"] = [
            {
                "type": "PodScheduled",
                "status": "False",
                "reason": "Unschedulable",
                "message": message,
            }
        ]
    if waiting:
        status["containerStatuses"] = [
            {
                "name": "app",
                "state": {"waiting": {"reason": waiting, "message": "pull failure"}},
            }
        ]
    return {
        "metadata": {
            "name": "api",
            "namespace": "prod",
            "creationTimestamp": "2026-12-18T10:00:00Z",
        },
        "status": status,
    }


class DiagnosisTests(unittest.TestCase):
    def test_classifies_scheduler_message(self) -> None:
        categories = kp.classify_text(
            "0/3 nodes are available: 2 Insufficient cpu, "
            "1 node(s) had untolerated taint {dedicated: gpu}."
        )
        self.assertIn("Insufficient resources", categories)
        self.assertIn("Taints and tolerations", categories)

    def test_scheduler_message_creates_ranked_diagnosis(self) -> None:
        now = datetime(2026, 12, 18, 10, 5, tzinfo=timezone.utc)
        diag = kp.diagnose_pod(
            make_pod(
                message=(
                    "0/3 nodes are available: 2 Insufficient cpu, "
                    "1 node(s) had untolerated taint {dedicated: gpu}."
                )
            ),
            [],
            now=now,
        )
        self.assertEqual(diag.namespace, "prod")
        self.assertEqual(diag.age, "5m")
        self.assertEqual(diag.summary, "Insufficient resources")
        self.assertIn("Taints and tolerations", diag.categories)
        self.assertIsNotNone(diag.scheduler_message)
        self.assertTrue(diag.next_checks)

    def test_image_pull_waiting_reason(self) -> None:
        diag = kp.diagnose_pod(make_pod(waiting="ImagePullBackOff"), [])
        self.assertEqual(diag.categories, ("Image pull",))
        self.assertIn("app: ImagePullBackOff - pull failure", diag.evidence[0])

    def test_warning_event_adds_volume_cause(self) -> None:
        diag = kp.diagnose_pod(
            make_pod(),
            [
                {
                    "type": "Warning",
                    "reason": "FailedMount",
                    "message": "Unable to attach or mount volumes: timed out waiting for the condition",
                    "involvedObject": {"kind": "Pod", "name": "api", "namespace": "prod"},
                    "lastTimestamp": "2026-12-18T10:01:00Z",
                }
            ],
        )
        self.assertIn("Volume attach or mount", diag.categories)

    def test_events_for_other_pod_are_ignored(self) -> None:
        diag = kp.diagnose_pod(
            make_pod(),
            [
                {
                    "type": "Warning",
                    "reason": "FailedMount",
                    "message": "another pod's problem",
                    "involvedObject": {"kind": "Pod", "name": "other", "namespace": "prod"},
                }
            ],
        )
        self.assertEqual(diag.categories, ("Unknown cause - inspect events",))
        self.assertEqual(diag.evidence, ())

    def test_unknown_conditions_stay_explicit(self) -> None:
        pod = make_pod()
        pod["status"] = {"phase": "Pending"}
        diag = kp.diagnose_pod(pod, [])
        self.assertEqual(diag.summary, "Unknown cause - inspect events")
        self.assertTrue(diag.next_checks)

    def test_age_formatter(self) -> None:
        self.assertEqual(kp.format_age(-5), "0s")
        self.assertEqual(kp.format_age(42), "42s")
        self.assertEqual(kp.format_age(61), "1m")
        self.assertEqual(kp.format_age(3660), "1h01m")
        self.assertEqual(kp.format_age(90_000), "1d1h")


if __name__ == "__main__":
    unittest.main()
