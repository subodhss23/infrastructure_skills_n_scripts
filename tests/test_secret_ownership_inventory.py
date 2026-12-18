from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import secret_ownership_inventory as soi


TODAY = date(2026, 12, 18)


def payload() -> dict:
    return {
        "secrets": [
            {
                "name": "payments/db",
                "owner": "payments",
                "consumers": ["payments-api"],
                "rotation_days": 90,
                "last_rotated": "2026-12-01",
                "expires": "2027-06-01",
            }
        ],
        "workloads": [
            {"name": "payments-api", "environment": "prod", "secrets": ["payments/db"]}
        ],
    }


class SecretInventoryTests(unittest.TestCase):
    def test_valid_secret_has_no_findings(self) -> None:
        self.assertEqual(soi.evaluate(payload(), today=TODAY), [])

    def test_owner_or_rotation_missing(self) -> None:
        data = payload()
        data["secrets"][0]["owner"] = ""
        data["secrets"][0]["rotation_days"] = None
        codes = {item.code for item in soi.evaluate(data, today=TODAY)}
        self.assertIn("owner-missing", codes)
        self.assertIn("invalid-rotation-policy", codes)

    def test_overdue_and_expired(self) -> None:
        data = payload()
        data["secrets"][0]["last_rotated"] = "2026-01-01"
        data["secrets"][0]["expires"] = "2026-11-01"
        codes = {item.code for item in soi.evaluate(data, today=TODAY)}
        self.assertIn("rotation-overdue", codes)
        self.assertIn("expired", codes)

    def test_orphan_and_shared_environment(self) -> None:
        data = payload()
        data["secrets"][0]["consumers"] = []
        data["workloads"].append({"name": "payments-api-staging", "environment": "staging", "secrets": ["payments/db"]})
        codes = {item.code for item in soi.evaluate(data, today=TODAY)}
        self.assertIn("shared-across-environments", codes)
        data["workloads"] = []
        self.assertIn("orphan-secret", {item.code for item in soi.evaluate(data, today=TODAY)})

    def test_unknown_workload_reference(self) -> None:
        data = payload()
        data["workloads"].append({"name": "other", "environment": "prod", "secrets": ["missing/key"]})
        self.assertIn("unknown-secret-reference", {item.code for item in soi.evaluate(data, today=TODAY)})


if __name__ == "__main__":
    unittest.main()
