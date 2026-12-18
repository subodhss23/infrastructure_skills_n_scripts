from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import diagnostic_suite as ds


class DiagnosticSuiteTests(unittest.TestCase):
    def test_parse_os_release_and_meminfo(self) -> None:
        release = ds.parse_os_release('NAME="Red Hat Enterprise Linux"\nVERSION="10.0"\n# comment\n')
        self.assertEqual(release["NAME"], "Red Hat Enterprise Linux")
        total, available = ds.parse_meminfo("MemTotal: 1000 kB\nMemAvailable: 600 kB\nMemFree: 100 kB\n")
        self.assertEqual((total, available), (1000, 600))

    def test_usage_thresholds(self) -> None:
        self.assertEqual(ds.usage_status(10), "pass")
        self.assertEqual(ds.usage_status(90), "warn")
        self.assertEqual(ds.usage_status(95), "block")

    def test_os_check_always_runs(self) -> None:
        checks = ds.run_checks(["os"])
        self.assertEqual(checks[0].name, "os")
        self.assertEqual(checks[0].status, "pass")

    def test_disk_check_on_tempdir(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            check = ds.check_disk([Path(temp)])
        self.assertEqual(check.name, "disk")
        self.assertIn(check.status, {"pass", "warn", "block"})

    def test_unknown_check_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            ds.run_checks(["not-a-check"])


if __name__ == "__main__":
    unittest.main()
