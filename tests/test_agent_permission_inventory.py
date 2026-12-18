from __future__ import annotations

import copy
import sys
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import agent_permission_inventory as api


TODAY = date(2026, 12, 18)


def payload() -> dict:
    return {
        "agents": [
            {
                "id": "agent-1",
                "owner": "platform",
                "purpose": "release automation",
                "approval_path": "change-owner review",
                "last_used": "2026-12-15",
                "credentials": [
                    {"type": "oauth", "age_days": 20, "scopes": ["repo:read", "deploy:write"]}
                ],
            }
        ]
    }


class AgentPermissionTests(unittest.TestCase):
    def test_bounded_current_agent_is_clean(self) -> None:
        self.assertEqual(api.assess(payload(), today=TODAY), [])

    def test_ownerless_and_missing_approval(self) -> None:
        data = payload()
        data["agents"][0]["owner"] = ""
        data["agents"][0]["approval_path"] = ""
        codes = {item.code for item in api.assess(data, today=TODAY)}
        self.assertIn("owner-missing", codes)
        self.assertIn("approval-path-missing", codes)

    def test_stale_credential_and_broad_scope(self) -> None:
        data = payload()
        data["agents"][0]["credentials"] = [
            {"type": "api-key", "age_days": 200, "scopes": ["*", "repo:read"]}
        ]
        codes = {item.code for item in api.assess(data, today=TODAY)}
        self.assertIn("stale-credential", codes)
        self.assertIn("broad-scope", codes)

    def test_unused_and_no_credentials(self) -> None:
        data = payload()
        data["agents"][0]["last_used"] = "2026-01-01"
        data["agents"][0]["credentials"] = []
        codes = {item.code for item in api.assess(data, today=TODAY)}
        self.assertIn("unused-agent", codes)
        self.assertIn("no-credentials", codes)

    def test_missing_scopes_and_invalid_age(self) -> None:
        data = payload()
        data["agents"][0]["credentials"][0]["scopes"] = []
        data["agents"][0]["credentials"][0]["age_days"] = -1
        codes = {item.code for item in api.assess(data, today=TODAY)}
        self.assertIn("missing-scopes", codes)
        self.assertIn("invalid-credential-age", codes)

    def test_duplicate_agent_id(self) -> None:
        data = payload()
        data["agents"].append(copy.deepcopy(data["agents"][0]))
        self.assertIn("duplicate-id", {item.code for item in api.assess(data, today=TODAY)})


if __name__ == "__main__":
    unittest.main()
