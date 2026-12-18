from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import training_drain_gate as tdg


def job(**overrides: object) -> dict:
    base = {
        "id": "train-1",
        "status": "running",
        "owner": "ml-platform",
        "checkpoint_complete": True,
        "checkpoint_age_minutes": 10,
        "replicas": 2,
        "ready_replicas": 2,
        "disruption_budget": 1,
        "protected": False,
    }
    base.update(overrides)
    return base


class TrainingDrainGateTests(unittest.TestCase):
    def test_safe_job(self) -> None:
        result = tdg.assess([job()])[0]
        self.assertTrue(result.safe_to_drain)
        self.assertEqual(result.blockers, ())

    def test_stale_checkpoint_and_single_replica(self) -> None:
        result = tdg.assess([job(checkpoint_age_minutes=90, replicas=1, ready_replicas=1)])[0]
        self.assertIn("checkpoint-stale", result.blockers)
        self.assertIn("no-replica-redundancy", result.blockers)
        self.assertFalse(result.safe_to_drain)

    def test_owner_missing_and_protected(self) -> None:
        result = tdg.assess([job(owner="", protected=True)])[0]
        self.assertIn("owner-missing", result.blockers)
        self.assertIn("protected-job", result.blockers)

    def test_incomplete_checkpoint_and_zero_budget(self) -> None:
        result = tdg.assess([job(checkpoint_complete=False, disruption_budget=0)])[0]
        self.assertIn("checkpoint-incomplete", result.blockers)
        self.assertIn("disruption-budget-zero", result.blockers)

    def test_completed_job_is_skipped(self) -> None:
        self.assertEqual(tdg.assess([job(status="completed")]), [])
        self.assertEqual(tdg.summarize([])["blocked_jobs"], [])


if __name__ == "__main__":
    unittest.main()
