from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import change_impact_report as cir


def svc(identity: str, owner: str, tier: int, dependencies: list[str] | None = None) -> str:
    deps = json.dumps(dependencies or [])
    return (
        f'id = "{identity}"\nowner = "{owner}"\ntier = {tier}\n'
        f'repo = "https://example.test/{identity}"\nrunbook = "docs/runbooks/{identity}.md"\n'
        f'health_url = "https://{identity}.example.test/healthz"\n'
        f'oncall_rotation = "{identity}-primary"\ndependencies = {deps}\n'
    )


CATALOG = {
    "frontend": svc("frontend", "web", 1, ["api"]),
    "api": svc("api", "payments", 2, ["db"]),
    "worker": svc("worker", "payments", 3, ["api"]),
    "db": svc("db", "platform", 1),
    "unrelated": svc("unrelated", "web", 1),
}


class ImpactTests(unittest.TestCase):
    def test_computes_upstream_downstream_and_rollback_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for identity, content in CATALOG.items():
                (root / f"{identity}.toml").write_text(content, encoding="utf-8")
            services, findings = cir.load_services(root)
            impact = cir.compute_impact(services, "api", findings)
        self.assertEqual(impact.upstream_dependents, ("frontend", "worker"))
        self.assertEqual(impact.downstream_dependencies, ("db",))
        self.assertEqual(impact.direct_dependents, ("frontend", "worker"))
        self.assertEqual(impact.tier1_affected, ("db", "frontend"))
        self.assertEqual(impact.owners, ("payments", "platform", "web"))
        self.assertEqual(impact.catalog_findings, ())

    def test_unknown_target_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            cir.compute_impact({}, "missing")

    def test_render_human_has_owner_and_boundary(self) -> None:
        impact = cir.Impact("api", ("frontend",), (), ("frontend",), ("web",), ("frontend",), ())
        rendered = cir.render_human(impact)
        self.assertIn("Owners to notify: web", rendered)
        self.assertIn("Direct rollback boundary: frontend", rendered)


if __name__ == "__main__":
    unittest.main()
