from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import eol_exposure_register as eer


TODAY = date(2026, 12, 18)


def assets() -> list[dict]:
    return [
        {
            "id": "vm-1",
            "service": "payments",
            "owner": "payments",
            "components": [
                {"name": "rhel", "version": "9.5", "type": "os", "eol": "2027-01-01"},
                {"name": "python", "version": "3.9", "type": "runtime", "eol": "2026-12-01"},
                {"name": "node", "version": "20", "type": "runtime", "eol": "2028-04-30"},
                {"name": "openssl", "version": "3.0", "type": "package"},
            ],
        }
    ]


class EolExposureTests(unittest.TestCase):
    def test_register_classifies_eol_soon_supported_and_unknown(self) -> None:
        result = eer.build_register(assets(), today=TODAY, soon_days=180)
        codes = {item.code for item in result}
        self.assertIn("eol", codes)
        self.assertIn("eol-soon", codes)
        self.assertIn("eol-unknown", codes)
        self.assertNotIn("node", {item.component for item in result})
        summary = eer.summarize(result)
        self.assertEqual(summary["eol"], 1)
        self.assertEqual(summary["eol_soon"], 1)
        self.assertEqual(summary["eol_unknown"], 1)

    def test_missing_owner_and_components(self) -> None:
        result = eer.build_register([{"id": "vm-2", "service": "payments"}], today=TODAY)
        codes = {item.code for item in result}
        self.assertIn("owner-missing", codes)
        self.assertIn("components-missing", codes)

    def test_no_exposures_when_all_supported(self) -> None:
        record = {"id": "vm-3", "service": "x", "owner": "x", "components": [
            {"name": "rhel", "version": "10", "type": "os", "eol": "2035-01-01"}
        ]}
        self.assertEqual(eer.build_register([record], today=TODAY), [])

    def test_inventory_shape_validation(self) -> None:
        with self.assertRaises(ValueError):
            eer.inventory_records({"assets": "not-list"})


if __name__ == "__main__":
    unittest.main()
