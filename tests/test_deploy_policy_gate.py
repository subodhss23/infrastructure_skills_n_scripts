from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import deploy_policy_gate as dpg


POLICY = {
    "required_approvals": ["change-approver"],
    "freeze_windows": [
        {"start": "2026-12-24T00:00:00Z", "end": "2026-12-26T00:00:00Z", "reason": "holiday freeze"}
    ],
    "allowed_windows": [
        {"days": ["mon", "tue", "wed", "thu", "fri"], "start": "08:00", "end": "18:00", "timezone": "UTC"}
    ],
    "max_slo_burn": 2.0,
    "deny_on_active_incident": True,
    "max_inflight_changes": 2,
}

STATE = {
    "now": "2026-12-18T12:00:00Z",
    "change": {"id": "CHG-1", "service": "payments"},
    "approvals": ["change-approver"],
    "incidents": [],
    "slo": {"payments": {"burn_rate": 0.4}},
    "inflight_changes": [],
}


class DeployPolicyTests(unittest.TestCase):
    def test_clean_change_is_allowed(self) -> None:
        decision = dpg.evaluate(POLICY, STATE)
        self.assertEqual(decision.decision, "allow")
        self.assertEqual(decision.blockers, ())

    def test_missing_approval_is_denied(self) -> None:
        state = copy.deepcopy(STATE)
        state["approvals"] = []
        decision = dpg.evaluate(POLICY, state)
        self.assertEqual(decision.decision, "deny")
        self.assertIn("required-approvals", decision.blockers)

    def test_freeze_and_active_incident_are_denied(self) -> None:
        state = copy.deepcopy(STATE)
        state["now"] = "2026-12-24T12:00:00Z"
        frozen = dpg.evaluate(POLICY, state)
        self.assertIn("change-freeze", frozen.blockers)
        state = copy.deepcopy(STATE)
        state["incidents"] = [{"id": "INC-7", "active": True}]
        incident = dpg.evaluate(POLICY, state)
        self.assertIn("active-incident", incident.blockers)

    def test_allowed_window_and_slo_burn(self) -> None:
        state = copy.deepcopy(STATE)
        state["now"] = "2026-12-18T20:00:00Z"
        self.assertIn("allowed-window", dpg.evaluate(POLICY, state).blockers)
        state = copy.deepcopy(STATE)
        state["slo"]["payments"]["burn_rate"] = 3.0
        self.assertIn("slo-burn", dpg.evaluate(POLICY, state).blockers)

    def test_inflight_limit(self) -> None:
        state = copy.deepcopy(STATE)
        state["inflight_changes"] = [
            {"id": "CHG-2"}, {"id": "CHG-3"}
        ]
        self.assertEqual(dpg.evaluate(POLICY, state).decision, "allow")
        state["inflight_changes"].append({"id": "CHG-4"})
        self.assertIn("inflight-changes", dpg.evaluate(POLICY, state).blockers)

    def test_invalid_time_is_rejected(self) -> None:
        state = copy.deepcopy(STATE)
        state["now"] = "not-a-time"
        with self.assertRaises(ValueError):
            dpg.evaluate(POLICY, state)


if __name__ == "__main__":
    unittest.main()
