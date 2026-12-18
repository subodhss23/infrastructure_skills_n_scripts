from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import vuln_exception_ledger as vel


def record(**overrides: object) -> dict:
    base = {
        "id": "EX-1",
        "finding": "CVE-2026-0001",
        "scope": "registry.example/app:1.2",
        "justification": "not reachable from untrusted input",
        "compensating_control": "WAF rule 42",
        "owner": "payments",
        "approver": "security-lead",
        "ticket": "SEC-42",
        "expires": "2027-01-30",
    }
    base.update(overrides)
    return base


class ExceptionLedgerTests(unittest.TestCase):
    def test_valid_record_has_no_findings(self) -> None:
        findings = vel.validate([record()], today=date(2026, 12, 18))
        self.assertEqual(findings, [])

    def test_expired_missing_and_invalid_records(self) -> None:
        records = [
            record(id="EX-1", expires="2026-12-01"),
            record(id="EX-2", owner=""),
            record(id="EX-3", expires="not-a-date"),
        ]
        codes = {item.code for item in vel.validate(records, today=date(2026, 12, 18))}
        self.assertIn("expired", codes)
        self.assertIn("missing-fields", codes)
        self.assertIn("invalid-expiry", codes)

    def test_expiring_soon_and_self_approval_are_warnings(self) -> None:
        findings = vel.validate(
            [record(owner="alice", approver="alice", expires="2026-12-25")],
            today=date(2026, 12, 18),
        )
        self.assertEqual({item.code for item in findings}, {"expiring-soon", "self-approved"})
        self.assertTrue(all(item.severity == "warning" for item in findings))

    def test_duplicate_ids(self) -> None:
        findings = vel.validate([record(), record()], today=date(2026, 12, 18))
        self.assertIn("duplicate-id", {item.code for item in findings})

    def test_reads_json_and_toml(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            json_path = Path(temp) / "ledger.json"
            toml_path = Path(temp) / "ledger.toml"
            json_path.write_text(json.dumps({"exceptions": [record()]}), encoding="utf-8")
            toml_path.write_text(
                '[[exceptions]]\n' + "\n".join(f'{key} = "{value}"' for key, value in record().items()) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(len(vel.read_ledger(json_path)), 1)
            self.assertEqual(len(vel.read_ledger(toml_path)), 1)


if __name__ == "__main__":
    unittest.main()
