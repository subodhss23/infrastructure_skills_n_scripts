from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import iac_plan_risk_report as iac


PLAN = {
    "format_version": "1.2",
    "resource_changes": [
        {
            "address": "aws_db_instance.main",
            "type": "aws_db_instance",
            "change": {"actions": ["delete", "create"], "before": {}, "after": {}},
        },
        {
            "address": "aws_security_group.web",
            "type": "aws_security_group",
            "change": {
                "actions": ["update"],
                "after": {"ingress": [{"cidr_blocks": ["0.0.0.0/0"]}]},
            },
        },
        {
            "address": "aws_iam_policy.admin",
            "type": "aws_iam_policy",
            "change": {
                "actions": ["create"],
                "after": {"policy": {"Statement": [{"Action": "*", "Resource": "*"}]}},
            },
        },
        {
            "address": "null_resource.tmp",
            "type": "null_resource",
            "change": {"actions": ["delete"], "after": {}},
        },
    ],
    "output_changes": {
        "db_password": {
            "address": "output.db_password",
            "actions": ["update"],
            "before_sensitive": True,
            "after_sensitive": True,
        }
    },
}


class PlanRiskTests(unittest.TestCase):
    def test_change_kind_normalization(self) -> None:
        self.assertEqual(iac.change_kind(["delete", "create"]), "replace")
        self.assertEqual(iac.change_kind(["create"]), "create")
        self.assertEqual(iac.change_kind(["no-op"]), "no-op")

    def test_stateful_detection(self) -> None:
        self.assertTrue(iac.is_stateful("aws_db_instance"))
        self.assertTrue(iac.is_stateful("google_sql_database"))
        self.assertFalse(iac.is_stateful("aws_security_group"))

    def test_analyze_reports_expected_risks(self) -> None:
        findings = iac.analyze_plan(PLAN)
        pairs = {(item.severity, item.category) for item in findings}
        self.assertIn(("high", "stateful-replace"), pairs)
        self.assertIn(("high", "public-exposure"), pairs)
        self.assertIn(("high", "wildcard-access"), pairs)
        self.assertIn(("medium", "iam-change"), pairs)
        self.assertIn(("medium", "resource-destroy"), pairs)
        self.assertIn(("medium", "sensitive-output"), pairs)

    def test_clean_plan_has_no_findings(self) -> None:
        self.assertEqual(iac.analyze_plan({"resource_changes": []}), [])

    def test_summary_counts(self) -> None:
        summary = iac.summarize(PLAN, iac.analyze_plan(PLAN))
        self.assertGreaterEqual(summary["findings_by_severity"]["high"], 1)
        self.assertEqual(summary["resource_changes"]["replace"], 1)

    def test_fail_on_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "plan.json"
            path.write_text(json.dumps(PLAN), encoding="utf-8")
            with redirect_stdout(StringIO()):
                code = iac.main([str(path), "--fail-on", "high"])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
