from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import capacity_quota_gate as cqg


QUOTA = {
    "metadata": {"name": "team-quota"},
    "status": {
        "hard": {"cpu": "4", "memory": "8Gi", "pods": "10"},
        "used": {"cpu": "1", "memory": "2Gi", "pods": "3"},
    },
}


class QuantityTests(unittest.TestCase):
    def test_kubernetes_quantity_suffixes(self) -> None:
        self.assertEqual(cqg.parse_quantity("500m"), cqg.Decimal("0.5"))
        self.assertEqual(cqg.parse_quantity("2Gi"), cqg.Decimal(2) * 1024**3)
        self.assertEqual(cqg.parse_quantity("1k"), cqg.Decimal(1000))
        self.assertEqual(cqg.parse_quantity("1e3"), cqg.Decimal(1000))
        self.assertEqual(cqg.parse_quantity(3), cqg.Decimal(3))

    def test_bad_quantity_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cqg.parse_quantity("eight")


class GateTests(unittest.TestCase):
    def test_request_that_fits_is_allowed(self) -> None:
        decisions = cqg.evaluate(QUOTA_LIST(), {"cpu": "3", "memory": "1Gi", "pods": "2"})
        self.assertTrue(all(item.allowed for item in decisions))

    def test_request_over_cpu_headroom_is_denied(self) -> None:
        decisions = cqg.evaluate(QUOTA_LIST(), {"cpu": "4"})
        self.assertFalse(decisions[0].allowed)
        self.assertIn("exceeds", decisions[0].detail)

    def test_uncovered_resource_is_denied(self) -> None:
        decisions = cqg.evaluate(QUOTA_LIST(), {"nvidia.com/gpu": "1"})
        self.assertFalse(decisions[0].allowed)
        self.assertIn("not covered", decisions[0].detail)

    def test_most_restrictive_quota_wins(self) -> None:
        quotas = [
            QUOTA,
            {
                "metadata": {"name": "small-quota"},
                "status": {"hard": {"cpu": "2"}, "used": {"cpu": "1"}},
            },
        ]
        decisions = cqg.evaluate(quotas, {"cpu": "2"})
        self.assertFalse(decisions[0].allowed)
        self.assertEqual(decisions[0].quotas, ("small-quota",))

    def test_quota_items_accepts_list_and_list_object(self) -> None:
        self.assertEqual(cqg.quota_items([QUOTA]), [QUOTA])
        self.assertEqual(cqg.quota_items({"items": [QUOTA]}), [QUOTA])

    def test_request_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            json_path = Path(temp) / "request.json"
            toml_path = Path(temp) / "request.toml"
            json_path.write_text(json.dumps({"cpu": "2", "pods": "1"}), encoding="utf-8")
            toml_path.write_text('cpu = "2"\npods = "1"\n', encoding="utf-8")
            self.assertEqual(cqg.load_request(json_path), {"cpu": "2", "pods": "1"})
            self.assertEqual(cqg.load_request(toml_path), {"cpu": "2", "pods": "1"})


def QUOTA_LIST() -> list[dict]:
    return [QUOTA]


if __name__ == "__main__":
    unittest.main()
