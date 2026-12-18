from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import agent_action_timeline as aat


def events() -> list[dict]:
    return [
        {"id": "e1", "time": "2026-12-18T10:00:00Z", "source": "idp", "actor": "agent-1", "action": "signin", "target": "console", "outcome": "success", "detail": "Bearer abcdef"},
        {"id": "e2", "time": "2026-12-18T10:10:00Z", "source": "gateway", "actor": "agent-1", "action": "deploy", "target": "service", "outcome": "ok", "detail": "AKIA1234567890ABCDEF"},
        {"id": "e3", "time": "2026-12-18T11:00:00Z", "source": "approval", "actor": "agent-1", "action": "approve", "target": "CHG-1", "outcome": "approved", "request_id": "r1"},
        {"id": "e4", "time": "2026-12-18T10:20:00Z", "source": "idp", "actor": "agent-2", "action": "signin"},
    ]


class AgentTimelineTests(unittest.TestCase):
    def test_filters_actor_sorts_and_finds_gap(self) -> None:
        timeline = aat.build_timeline({"events": events()}, actor="agent-1", gap_minutes=30)
        self.assertEqual(timeline.included, 3)
        self.assertEqual(timeline.excluded, 1)
        self.assertEqual([item.action for item in timeline.events], ["signin", "deploy", "approve"])
        self.assertEqual(len(timeline.gaps), 1)
        self.assertAlmostEqual(timeline.gaps[0].minutes, 50.0)

    def test_window_filters_events(self) -> None:
        start = datetime(2026, 12, 18, 10, 5, tzinfo=timezone.utc)
        end = datetime(2026, 12, 18, 10, 30, tzinfo=timezone.utc)
        timeline = aat.build_timeline({"events": events()}, actor="agent-1", start=start, end=end)
        self.assertEqual([item.action for item in timeline.events], ["deploy"])
        self.assertEqual(timeline.excluded, 3)

    def test_redacts_tokens_in_detail(self) -> None:
        timeline = aat.build_timeline({"events": events()}, actor="agent-1")
        self.assertNotIn("abcdef", timeline.events[0].detail)
        self.assertNotIn("AKIA1234567890ABCDEF", timeline.events[1].detail)
        self.assertIn("[REDACTED", timeline.events[0].detail)

    def test_invalid_and_incomplete_events_generate_warnings(self) -> None:
        data = {"events": [
            {"time": "not-a-time", "actor": "agent-1", "source": "idp", "action": "x"},
            {"time": "2026-12-18T10:00:00Z", "actor": "agent-1"},
        ]}
        timeline = aat.build_timeline(data, actor="agent-1")
        self.assertGreaterEqual(len(timeline.warnings), 3)
        self.assertEqual(timeline.included, 1)

    def test_duplicate_event_id_warns(self) -> None:
        base = events()[0]
        data = {"events": [base, dict(base)]}
        timeline = aat.build_timeline(data, actor="agent-1")
        self.assertTrue(any("duplicate" in item for item in timeline.warnings))


if __name__ == "__main__":
    unittest.main()
