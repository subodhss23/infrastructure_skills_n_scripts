from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import alert_contract_lint as acl


SERVICES = {
    "payments": SimpleNamespace(owner="payments", tier=1),
    "search": SimpleNamespace(owner="search", tier=2),
}


def alert() -> dict:
    return {
        "name": "PaymentsHighErrorRate",
        "service": "payments",
        "owner": "payments",
        "severity": "critical",
        "runbook": "https://example.test/runbooks/payments",
        "human_action": "Check rollout, roll back if new errors continue",
        "routing_target": "payments-pager",
    }


class AlertContractTests(unittest.TestCase):
    def test_complete_alert_is_clean(self) -> None:
        self.assertEqual(acl.validate([alert()], SERVICES, {"payments-pager"}), [])

    def test_missing_fields_and_duplicate_name(self) -> None:
        broken = alert()
        del broken["runbook"]
        codes = {item.code for item in acl.validate([broken, alert()], SERVICES, {"payments-pager"})}
        self.assertIn("missing-fields", codes)
        self.assertIn("duplicate-alert", codes)

    def test_orphan_owner_mismatch_and_routing(self) -> None:
        orphan = alert()
        orphan["service"] = "ghost"
        mismatch = alert()
        mismatch["name"] = "Other"
        mismatch["owner"] = "not-payments"
        mismatch["routing_target"] = "unknown-pager"
        codes = {item.code for item in acl.validate([orphan, mismatch], SERVICES, {"payments-pager"})}
        self.assertIn("orphaned-alert", codes)
        self.assertIn("owner-mismatch", codes)
        self.assertIn("routing-target-not-found", codes)

    def test_non_actionable_warning(self) -> None:
        item = alert()
        item["severity"] = "none"
        item["human_action"] = "TBD"
        codes = {finding.code for finding in acl.validate([item], SERVICES, {"payments-pager"})}
        self.assertIn("non-actionable-severity", codes)
        self.assertIn("no-human-action", codes)


if __name__ == "__main__":
    unittest.main()
