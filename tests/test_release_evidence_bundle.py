from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import release_evidence_bundle as reb


def evidence() -> dict:
    return {
        "release": "payments-2026.12.18",
        "service": "payments",
        "commit": "0123456789abcdef",
        "pull_request": "https://example.test/pr/42",
        "ci_run": "https://example.test/ci/9001",
        "artifact_digest": "sha256:" + "a" * 64,
        "sbom": "https://example.test/sbom/9001",
        "signature": "https://example.test/sig/9001",
        "plan": "https://example.test/plan/9001",
        "checks": "https://example.test/checks/9001",
        "approval": {
            "approver": "release-lead",
            "ticket": "CHG-42",
            "approved_at": "2026-12-18T10:00:00Z",
        },
        "deploy": {"event": "deploy-9001", "at": "2026-12-18T11:00:00Z"},
        "post_deploy": {"result": "pass", "evidence": "https://example.test/post/9001"},
    }


class ReleaseEvidenceTests(unittest.TestCase):
    def test_complete_evidence_has_no_errors(self) -> None:
        self.assertEqual(reb.validate_evidence(evidence()), [])

    def test_missing_evidence_is_an_error(self) -> None:
        item = evidence()
        del item["sbom"]
        errors = reb.validate_evidence(item)
        self.assertIn("sbom", {error.field for error in errors})

    def test_bad_digest_and_failed_post_deploy_are_rejected(self) -> None:
        item = evidence()
        item["artifact_digest"] = "not-a-digest"
        item["post_deploy"]["result"] = "fail"
        fields = {error.field for error in reb.validate_evidence(item)}
        self.assertIn("artifact_digest", fields)
        self.assertIn("post_deploy.result", fields)

    def test_bundle_digest_is_deterministic(self) -> None:
        first = reb.make_bundle(evidence())
        second = reb.make_bundle(evidence())
        self.assertEqual(first["bundle_digest"], second["bundle_digest"])
        self.assertTrue(first["bundle_digest"].startswith("sha256:"))

    def test_main_writes_canonical_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            evidence_path = Path(temp) / "evidence.json"
            out = Path(temp) / "bundle.json"
            evidence_path.write_text(json.dumps(evidence()), encoding="utf-8")
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                code = reb.main(["--evidence", str(evidence_path), "--output", str(out)])
            written = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertIn("bundle_digest", written)


if __name__ == "__main__":
    unittest.main()
