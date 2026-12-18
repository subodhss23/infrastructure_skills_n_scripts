from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import break_glass_grant_ledger as bgg


def grant(**overrides: object) -> dict:
    base = {
        "id": "BG-1",
        "principal": "alice",
        "scope": "payments-prod admin",
        "incident": "INC-42",
        "approver": "oncall-director",
        "starts": "2026-12-18T10:00:00Z",
        "expires": "2026-12-19T14:00:00Z",
    }
    base.update(overrides)
    return base


NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


class BreakGlassLedgerTests(unittest.TestCase):
    def test_active_grant_is_valid(self) -> None:
        grants, findings = bgg.evaluate([grant()], as_of=NOW)
        self.assertEqual(grants[0].status, "active")
        self.assertEqual(findings, [])

    def test_expired_without_revocation_is_an_error(self) -> None:
        _, findings = bgg.evaluate([grant()], as_of=datetime(2026, 12, 20, 15, 0, tzinfo=timezone.utc))
        self.assertIn("expired-not-revoked", {item.code for item in findings})

    def test_revoked_grant_requires_evidence(self) -> None:
        revoked = grant(revoked_at="2026-12-18T13:00:00Z", revocation_evidence="ticket SEC-99 closed")
        grants, findings = bgg.evaluate([revoked], as_of=NOW)
        self.assertEqual(grants[0].status, "revoked")
        self.assertEqual(findings, [])
        bad = grant(revoked_at="2026-12-18T13:00:00Z")
        _, bad_findings = bgg.evaluate([bad], as_of=NOW)
        self.assertIn("revocation-without-evidence", {item.code for item in bad_findings})

    def test_scheduled_and_expiring_soon(self) -> None:
        scheduled = grant(starts="2026-12-18T13:00:00Z")
        grants, _ = bgg.evaluate([scheduled], as_of=NOW)
        self.assertEqual(grants[0].status, "scheduled")
        grants, findings = bgg.evaluate([grant(expires="2026-12-18T12:30:00Z")], as_of=NOW)
        self.assertEqual(grants[0].status, "active")
        self.assertIn("expiring-soon", {item.code for item in findings})

    def test_invalid_window_and_self_approval(self) -> None:
        _, findings = bgg.evaluate(
            [grant(approver="alice", expires="2026-12-18T09:00:00Z")], as_of=NOW
        )
        codes = {item.code for item in findings}
        self.assertIn("invalid-window", codes)
        self.assertIn("self-approved", codes)

    def test_reads_json_and_returns_json_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "grants.json"
            path.write_text(json.dumps({"grants": [grant()]}), encoding="utf-8")
            records = bgg.read_ledger(path)
            grants, findings = bgg.evaluate(records, as_of=NOW)
        self.assertEqual(len(grants), 1)
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
