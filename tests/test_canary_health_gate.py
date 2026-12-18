from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import canary_health_gate as chg


def payload() -> dict:
    return {
        "thresholds": {
            "max_error_rate_delta": 0.005,
            "max_p95_latency_ratio": 1.2,
            "min_baseline_requests": 1000,
            "min_canary_requests": 1000,
            "confidence": 0.95,
        },
        "baseline": {"requests": 10000, "errors": 100, "p95_ms": 100},
        "canary": {"requests": 3000, "errors": 30, "p95_ms": 105},
    }


class CanaryHealthTests(unittest.TestCase):
    def test_similar_canary_is_go(self) -> None:
        verdict = chg.assess(payload())
        self.assertEqual(verdict.decision, "go")

    def test_more_errors_is_no_go(self) -> None:
        data = payload()
        data["canary"]["errors"] = 90
        verdict = chg.assess(data)
        self.assertEqual(verdict.decision, "no-go")
        self.assertIn("error-rate", {item.name for item in verdict.checks if item.status == "fail"})

    def test_small_sample_is_hold(self) -> None:
        data = payload()
        data["thresholds"]["min_canary_requests"] = 5000
        self.assertEqual(chg.assess(data).decision, "hold")

    def test_latency_ratio_no_go(self) -> None:
        data = payload()
        data["canary"]["p95_ms"] = 150
        self.assertEqual(chg.assess(data).decision, "no-go")

    def test_invalid_samples_raise(self) -> None:
        data = copy.deepcopy(payload())
        data["canary"]["errors"] = 4000
        with self.assertRaises(ValueError):
            chg.assess(data)


if __name__ == "__main__":
    unittest.main()
