from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import config_contract_check as ccc


CONTRACT = {
    "required": ["DATABASE_URL", "PORT"],
    "optional": ["LOG_LEVEL", "ENABLE_CACHE"],
    "types": {
        "PORT": "integer",
        "LOG_LEVEL": "enum:DEBUG,INFO,WARN,ERROR",
        "DATABASE_URL": "url",
        "ENABLE_CACHE": "boolean",
    },
}


class ContractTests(unittest.TestCase):
    def test_parse_env_supports_comments_quotes_and_export(self) -> None:
        values = ccc.parse_env('export A="hello world"\n# comment\nB=2\nC=\n')
        self.assertEqual(values, {"A": "hello world", "B": "2", "C": ""})

    def test_valid_values_pass(self) -> None:
        values = {
            "DATABASE_URL": "https://db.example.test",
            "PORT": "8080",
            "LOG_LEVEL": "INFO",
            "ENABLE_CACHE": "true",
        }
        self.assertEqual(ccc.validate(CONTRACT, values), [])

    def test_missing_unknown_and_type_findings(self) -> None:
        findings = ccc.validate(
            CONTRACT,
            {
                "DATABASE_URL": "",
                "PORT": "eighty",
                "LOG_LEVEL": "LOUD",
                "EXTRA_KEY": "x",
            },
        )
        pairs = {(item.code, item.key) for item in findings}
        self.assertIn(("missing-required", "DATABASE_URL"), pairs)
        self.assertIn(("invalid-type", "PORT"), pairs)
        self.assertIn(("invalid-type", "LOG_LEVEL"), pairs)
        self.assertIn(("unknown-key", "EXTRA_KEY"), pairs)

    def test_url_and_boolean_validation(self) -> None:
        bad = ccc.validate(
            CONTRACT,
            {"DATABASE_URL": "database-not-a-url", "PORT": "3", "ENABLE_CACHE": "maybe"},
        )
        keys = {item.key for item in bad if item.code == "invalid-type"}
        self.assertEqual(keys, {"DATABASE_URL", "ENABLE_CACHE"})

    def test_contract_validation_rejects_overlap(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            path.write_text(json.dumps({"required": ["A"], "optional": ["A"]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                ccc.load_contract(path)

    def test_contract_file_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "contract.json"
            path.write_text(json.dumps(CONTRACT), encoding="utf-8")
            loaded = ccc.load_contract(path)
        self.assertEqual(loaded["required"], ["DATABASE_URL", "PORT"])


if __name__ == "__main__":
    unittest.main()
