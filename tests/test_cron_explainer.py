from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import cron_explainer as ce


class CronParsingTests(unittest.TestCase):
    def test_parses_steps_lists_and_names(self) -> None:
        spec = ce.parse_cron("*/15 9-17 * jan,jul mon-fri")
        self.assertEqual(spec.minute, frozenset({0, 15, 30, 45}))
        self.assertEqual(spec.hour, frozenset(range(9, 18)))
        self.assertEqual(spec.month, frozenset({1, 7}))
        self.assertEqual(spec.weekday, frozenset({1, 2, 3, 4, 5}))

    def test_macros(self) -> None:
        self.assertEqual(ce.parse_cron("@daily").minute, frozenset({0}))
        self.assertEqual(ce.parse_cron("@hourly").hour, frozenset(range(24)))

    def test_invalid_field_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ce.parse_cron("61 * * * *")
        with self.assertRaises(ValueError):
            ce.parse_cron("* * *")

    def test_next_runs_every_fifteen_minutes(self) -> None:
        start = datetime(2026, 12, 18, 10, 7, tzinfo=timezone.utc)
        values = ce.next_runs(ce.parse_cron("*/15 * * * *"), start, count=3)
        self.assertEqual(
            values,
            [
                "2026-12-18T10:15:00+00:00",
                "2026-12-18T10:30:00+00:00",
                "2026-12-18T10:45:00+00:00",
            ],
        )

    def test_weekday_matching(self) -> None:
        start = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)  # Friday
        values = ce.next_runs(ce.parse_cron("0 0 * * 1"), start, count=1)
        self.assertEqual(values[0], "2026-12-21T00:00:00+00:00")  # Monday

    def test_dst_spring_forward_skips_missing_local_time(self) -> None:
        zone = ZoneInfo("America/New_York")
        start = datetime(2026, 3, 7, 12, 0, tzinfo=zone)
        values = ce.next_runs(ce.parse_cron("30 2 * * *"), start, count=2)
        self.assertFalse(any(value.startswith("2026-03-08T02:30") for value in values))
        self.assertTrue(values[0].startswith("2026-03-09T02:30"))
        self.assertTrue(values[1].startswith("2026-03-10T02:30"))

    def test_cron_file_parser_ignores_comments_and_env(self) -> None:
        text = "SHELL=/bin/bash\n# comment\n*/5 * * * * /usr/bin/check\n@daily /usr/bin/backup\n"
        self.assertEqual(
            ce.parse_cron_file(text),
            [("*/5 * * * *", "/usr/bin/check"), ("@daily", "/usr/bin/backup")],
        )

    def test_systemd_calendar_parser(self) -> None:
        sample = "  Next elapse: Mon 2026-12-21 02:00:00 UTC\n  Next elapse: Tue 2026-12-22 02:00:00 UTC\n"
        self.assertEqual(
            ce.parse_systemd_calendar(sample),
            ["Mon 2026-12-21 02:00:00 UTC", "Tue 2026-12-22 02:00:00 UTC"],
        )


if __name__ == "__main__":
    unittest.main()
