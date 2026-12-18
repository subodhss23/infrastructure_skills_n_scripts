from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import restore_evidence_coverage as rec
from service_catalog_lint import Service


TODAY = date(2026, 12, 18)


def services() -> dict:
    return {
        "payments": Service("payments", "payments", 1),
        "search": Service("search", "search", 2),
        "batch": Service("batch", "data", 3),
    }


def record(**overrides: object) -> dict:
    base = {
        "service": "payments",
        "owner": "payments",
        "rpo_minutes": 15,
        "rto_minutes": 60,
        "last_tested": "2026-12-01",
        "result": "pass",
        "evidence": "https://example.test/restore/payments",
    }
    base.update(overrides)
    return base


def records() -> list[dict]:
    return [record(), record(service="search", owner="search", evidence="https://example.test/restore/search")]


class RestoreCoverageTests(unittest.TestCase):
    def test_covered_services_are_clean(self) -> None:
        self.assertEqual(rec.evaluate(services(), records(), today=TODAY), [])

    def test_missing_service_and_stale_drill(self) -> None:
        only_payments = [record(last_tested="2026-01-01")]
        findings = rec.evaluate(services(), only_payments, today=TODAY)
        codes = {item.code for item in findings}
        self.assertIn("missing-evidence", codes)
        self.assertIn("stale-drill", codes)

    def test_failed_drill_owner_mismatch_and_missing_fields(self) -> None:
        data = records()
        data[0]["result"] = "fail"
        data[0]["owner"] = "other-team"
        data[1].pop("rpo_minutes")
        codes = {item.code for item in rec.evaluate(services(), data, today=TODAY)}
        self.assertIn("drill-not-passing", codes)
        self.assertIn("owner-mismatch", codes)
        self.assertIn("missing-fields", codes)

    def test_duplicate_record_and_out_of_scope_warning(self) -> None:
        data = records() + [record(), record(service="batch", owner="data")]
        codes = {item.code for item in rec.evaluate(services(), data, today=TODAY)}
        self.assertIn("duplicate-service", codes)
        self.assertIn("out-of-scope-record", codes)

    def test_future_drill_and_past_due(self) -> None:
        data = records()
        data[0]["last_tested"] = "2027-01-01"
        data[0]["next_due"] = "2026-12-01"
        codes = {item.code for item in rec.evaluate(services(), data, today=TODAY)}
        self.assertIn("future-drill", codes)
        self.assertIn("review-overdue", codes)


if __name__ == "__main__":
    unittest.main()
