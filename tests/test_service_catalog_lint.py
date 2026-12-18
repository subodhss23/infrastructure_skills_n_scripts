from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import service_catalog_lint as scl


def service_text(identity: str, *, owner: str = "team", tier: int = 1, dependencies: list[str] | None = None) -> str:
    deps = json.dumps(dependencies or [])
    return (
        f'id = "{identity}"\nowner = "{owner}"\ntier = {tier}\n'
        f'repo = "https://example.test/{identity}"\nrunbook = "docs/runbooks/{identity}.md"\n'
        f'health_url = "https://{identity}.example.test/healthz"\n'
        f'oncall_rotation = "{identity}-primary"\ndependencies = {deps}\n'
    )


class ServiceCatalogTests(unittest.TestCase):
    def test_valid_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "api.toml").write_text(service_text("api", dependencies=["db"]), encoding="utf-8")
            (root / "db.toml").write_text(service_text("db"), encoding="utf-8")
            services, findings = scl.load_services(root)
            findings = scl.validate_services(services, findings)
        self.assertEqual(len(services), 2)
        self.assertEqual(findings, [])

    def test_reports_missing_unknown_and_tier_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "api.toml").write_text(
                'id = "api"\nowner = ""\ntier = 4\nrepo = "x"\ndependencies = ["missing"]\n',
                encoding="utf-8",
            )
            (root / "self.toml").write_text(service_text("self", dependencies=["self"], tier=3), encoding="utf-8")
            (root / "wrong-name.toml").write_text(service_text("actual", tier=3), encoding="utf-8")
            services, findings = scl.load_services(root)
            findings = scl.validate_services(services, findings)
        codes = {item.code for item in findings}
        self.assertIn("invalid-tier", codes)
        self.assertIn("missing-field", codes)
        self.assertIn("unknown-dependency", codes)
        self.assertIn("self-dependency", codes)
        self.assertIn("filename-mismatch", codes)

    def test_render_human(self) -> None:
        result = scl.render_human({}, [])
        self.assertIn("Service catalog: 0 service(s)", result)

    def test_main_returns_one_for_findings(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "bad.toml").write_text('id = "bad"\nowner = "x"\ntier = 2\nrepo = "x"\n', encoding="utf-8")
            with redirect_stdout(StringIO()):
                code = scl.main(["--catalog", str(root)])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
