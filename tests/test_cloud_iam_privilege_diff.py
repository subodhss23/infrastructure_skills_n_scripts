from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import cloud_iam_privilege_diff as cid


def snapshot() -> dict:
    return {
        "account": "111111111111",
        "roles": {
            "app": {
                "statements": [
                    {"effect": "Allow", "actions": ["s3:GetObject", "s3:ListBucket"], "resources": ["arn:aws:s3:::bucket/*"]}
                ],
                "trusted_principals": [],
            }
        },
    }


class IamDiffTests(unittest.TestCase):
    def test_identical_snapshot_has_no_findings(self) -> None:
        self.assertEqual(cid.compare(snapshot(), snapshot()), [])

    def test_new_wildcard_action_is_flagged(self) -> None:
        after = snapshot()
        after["roles"]["app"]["statements"].append(
            {"effect": "Allow", "actions": ["s3:*"], "resources": ["arn:aws:s3:::bucket/*"]}
        )
        findings = cid.compare(snapshot(), after)
        self.assertIn("wildcard-action-granted", {item.code for item in findings})
        self.assertIn("s3:*", findings[0].statement)

    def test_cross_account_trust_and_escalation_action(self) -> None:
        after = snapshot()
        after["roles"]["app"]["trusted_principals"] = ["arn:aws:iam::222222222222:root"]
        after["roles"]["app"]["statements"].append(
            {"effect": "Allow", "actions": ["iam:PassRole"], "resources": ["*"]}
        )
        codes = {item.code for item in cid.compare(snapshot(), after)}
        self.assertIn("cross-account-trust-added", codes)
        self.assertIn("privilege-escalation-capability", codes)

    def test_reordered_statement_is_not_a_new_grant(self) -> None:
        after = snapshot()
        after["roles"]["app"]["statements"][0]["actions"].reverse()
        self.assertEqual(cid.compare(snapshot(), after), [])

    def test_removed_grant_is_not_a_new_privilege(self) -> None:
        after = snapshot()
        after["roles"]["app"]["statements"] = []
        self.assertEqual(cid.compare(snapshot(), after), [])

    def test_invalid_snapshot(self) -> None:
        with self.assertRaises(ValueError):
            cid.compare({}, snapshot())


if __name__ == "__main__":
    unittest.main()
