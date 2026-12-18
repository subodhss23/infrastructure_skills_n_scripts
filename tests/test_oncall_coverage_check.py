from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import oncall_coverage_check as occ
from service_catalog_lint import Service


NOW = datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc)


def services() -> dict:
    return {
        "pay": Service("pay", "payments", 1, oncall_rotation="pay-primary"),
        "search": Service("search", "search", 2, oncall_rotation="search-primary"),
        "batch": Service("batch", "data", 3),
    }


def rotations() -> dict:
    return {
        "pay-primary": {
            "shifts": [{"start": "2026-12-18T00:00:00Z", "end": "2026-12-26T00:00:00Z", "user": "alice"}],
            "escalation": [{"level": 1, "target": "alice"}],
        },
        "search-primary": {
            "shifts": [{"start": "2026-12-18T00:00:00Z", "end": "2026-12-26T00:00:00Z", "user": "bob"}],
            "escalation": [{"level": 1, "target": "bob"}],
        },
    }


class OnCallCoverageTests(unittest.TestCase):
    def test_full_window_is_covered(self) -> None:
        self.assertEqual(occ.evaluate(services(), rotations(), now=NOW, days=7), [])

    def test_missing_rotation_reference_and_rotation(self) -> None:
        svc = services()
        svc["pay"] = replace(svc["pay"], oncall_rotation="")
        svc["search"] = replace(svc["search"], oncall_rotation="missing")
        codes = {item.code for item in occ.evaluate(svc, rotations(), now=NOW, days=7)}
        self.assertIn("missing-rotation-reference", codes)
        self.assertIn("rotation-not-found", codes)

    def test_coverage_gap_and_missing_escalation(self) -> None:
        data = rotations()
        data["pay-primary"]["shifts"][0]["end"] = "2026-12-20T00:00:00Z"
        del data["search-primary"]["escalation"]
        findings = occ.evaluate(services(), data, now=NOW, days=7)
        by_code = {item.code for item in findings}
        self.assertIn("coverage-gap", by_code)
        self.assertIn("missing-escalation", by_code)

    def test_shift_without_user(self) -> None:
        data = rotations()
        data["pay-primary"]["shifts"][0]["user"] = ""
        self.assertIn("shift-without-user", {item.code for item in occ.evaluate(services(), data, now=NOW, days=7)})

    def test_gap_calculator_merges_overlap(self) -> None:
        shifts = [
            {"start": "2026-12-18T00:00:00Z", "end": "2026-12-19T00:00:00Z"},
            {"start": "2026-12-18T12:00:00Z", "end": "2026-12-20T00:00:00Z"},
        ]
        self.assertEqual(occ.coverage_gaps(shifts, NOW, datetime(2026, 12, 20, tzinfo=timezone.utc)), [])


if __name__ == "__main__":
    unittest.main()
