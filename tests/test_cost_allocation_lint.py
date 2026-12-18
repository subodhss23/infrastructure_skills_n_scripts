from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import cost_allocation_lint as cal


def payload() -> dict:
    return {
        "required_labels": ["owner", "cost_center"],
        "known_owners": ["payments", "platform"],
        "valid_cost_centers": ["CC-100", "CC-200"],
        "records": [
            {"id": "i-1", "monthly_cost_usd": 100, "labels": {"owner": "payments", "cost_center": "CC-100"}},
            {"id": "i-2", "monthly_cost_usd": 50, "labels": {"owner": "platform", "cost_center": "CC-200"}},
        ],
    }


class CostAllocationTests(unittest.TestCase):
    def test_valid_records_are_fully_allocated(self) -> None:
        summary, findings = cal.validate(payload())
        self.assertEqual(findings, [])
        self.assertEqual(summary["total_monthly_cost"], 150)
        self.assertEqual(summary["allocated_monthly_cost"], 150)
        self.assertEqual(summary["unallocated_monthly_cost"], 0)
        self.assertEqual(summary["by_owner"]["payments"], 100)

    def test_missing_labels_make_spend_unallocated(self) -> None:
        data = payload()
        data["records"][0]["labels"].pop("owner")
        summary, findings = cal.validate(data)
        self.assertIn("missing-label", {item.code for item in findings})
        self.assertEqual(summary["unallocated_monthly_cost"], 100)
        self.assertEqual(summary["unallocated_count"], 1)

    def test_unknown_owner_and_cost_center_are_warnings(self) -> None:
        data = payload()
        data["records"][0]["labels"] = {"owner": "ghost", "cost_center": "CC-999"}
        codes = {item.code for item in cal.validate(data)[1]}
        self.assertIn("unknown-owner", codes)
        self.assertIn("unknown-cost-center", codes)

    def test_invalid_cost_and_duplicate_resource(self) -> None:
        data = payload()
        data["records"][0]["monthly_cost_usd"] = -1
        data["records"].append({"id": "i-1", "monthly_cost_usd": 10, "labels": {"owner": "platform", "cost_center": "CC-200"}})
        codes = {item.code for item in cal.validate(data)[1]}
        self.assertIn("invalid-cost", codes)
        self.assertIn("duplicate-resource-id", codes)

    def test_bad_contract(self) -> None:
        with self.assertRaises(ValueError):
            cal.validate({"required_labels": ["owner"], "records": "no"})


if __name__ == "__main__":
    unittest.main()
