from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import postmortem_action_check as pac


def action(**overrides: object) -> dict:
    base = {
        "id": "A-1",
        "title": "Add disk alert",
        "owner": "sre",
        "due": "2026-12-31",
        "ticket": "INC-42",
        "status": "open",
    }
    base.update(overrides)
    return base


TODAY = date(2026, 12, 18)


class PostmortemActionsTests(unittest.TestCase):
    def test_open_action_with_owner_and_due_is_clean(self) -> None:
        self.assertEqual(pac.validate_actions([action()], today=TODAY), [])

    def test_overdue_and_missing_owner(self) -> None:
        findings = pac.validate_actions([action(due="2026-12-01"), action(id="A-2", owner="")], today=TODAY)
        codes = {item.code for item in findings}
        self.assertIn("overdue", codes)
        self.assertIn("missing-fields", codes)

    def test_done_status_requires_evidence_and_verification(self) -> None:
        findings = pac.validate_actions([action(status="done")], today=TODAY)
        codes = {item.code for item in findings}
        self.assertIn("missing-evidence", codes)
        self.assertIn("missing-verification", codes)
        self.assertIn("unverified-completion", codes)

    def test_verified_completion_passes(self) -> None:
        done = action(
            status="verified", evidence="https://example.test/pr/1",
            verification="unit test reproduced", verified_at="2026-12-15",
        )
        self.assertEqual(pac.validate_actions([done], today=TODAY), [])

    def test_invalid_status_and_duplicate_id(self) -> None:
        findings = pac.validate_actions([action(), action(status="made-up")], today=TODAY)
        codes = {item.code for item in findings}
        self.assertIn("duplicate-id", codes)
        self.assertIn("invalid-status", codes)


if __name__ == "__main__":
    unittest.main()
