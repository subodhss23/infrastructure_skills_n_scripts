from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import slo_contract_lint as scl


SERVICES = {
    "payments": SimpleNamespace(owner="payments", tier=1),
    "search": SimpleNamespace(owner="search", tier=2),
    "batch": SimpleNamespace(owner="data", tier=3),
}


def contract() -> dict:
    return {
        "owner": "payments",
        "sli": "HTTP 2xx or 3xx / valid requests",
        "slo_target": 99.9,
        "slo_window": "30d",
        "error_budget_policy": "https://example.test/slo/policy",
        "dashboard": "https://example.test/dashboard/payments",
        "burn_rate_alert": "https://example.test/alerts/payments-burn",
    }


def contracts() -> dict:
    search = contract()
    search["owner"] = "search"
    return {"payments": contract(), "search": search}


class SloContractTests(unittest.TestCase):
    def test_complete_contracts_are_clean(self) -> None:
        self.assertEqual(scl.validate(contracts(), SERVICES), [])

    def test_missing_tier_two_contract(self) -> None:
        data = contracts()
        del data["search"]
        codes = {item.code for item in scl.validate(data, SERVICES)}
        self.assertIn("missing-contract", codes)

    def test_missing_fields_and_invalid_target_window(self) -> None:
        data = contracts()
        del data["payments"]["dashboard"]
        data["payments"]["slo_target"] = 120
        data["payments"]["slo_window"] = "month"
        codes = {item.code for item in scl.validate(data, SERVICES)}
        self.assertIn("missing-fields", codes)
        self.assertIn("invalid-target", codes)
        self.assertIn("invalid-window", codes)

    def test_owner_mismatch_and_unknown_service(self) -> None:
        data = contracts()
        data["payments"]["owner"] = "other"
        data["ghost"] = copy.deepcopy(contract())
        codes = {item.code for item in scl.validate(data, SERVICES)}
        self.assertIn("owner-mismatch", codes)
        self.assertIn("unknown-service", codes)


if __name__ == "__main__":
    unittest.main()
