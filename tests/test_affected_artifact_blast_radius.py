from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import affected_artifact_blast_radius as aabr


def inventory() -> dict:
    return {
        "assets": [
            {
                "id": "deploy/payments-api",
                "kind": "workload",
                "owner": "payments",
                "service": "payments",
                "image_digest": "sha256:" + "a" * 64,
                "evidence": "https://example.test/sbom/payments",
                "components": [
                    {
                        "name": "openssl",
                        "version": "3.0.1",
                        "cves": ["CVE-2026-0001"],
                        "fixed_version": "3.0.5",
                        "remediation": "rebuild on base image 2.4",
                    }
                ],
            },
            {
                "id": "host/vm-1",
                "kind": "host",
                "owner": "platform",
                "service": "shared",
                "components": [
                    {"name": "openssl", "version": "1.1.1", "cves": ["CVE-2026-9999"], "fixed_version": "3.0.5"}
                ],
            },
            {
                "id": "deploy/clean",
                "kind": "workload",
                "owner": "other",
                "service": "other",
                "components": [{"name": "zlib", "version": "1.2.13"}],
            },
        ]
    }


class BlastRadiusTests(unittest.TestCase):
    def test_cve_query_returns_owner_service_and_fix(self) -> None:
        affected, warnings = aabr.blast_radius(inventory(), kind="cve", query="CVE-2026-0001")
        self.assertEqual([item.id for item in affected], ["deploy/payments-api"])
        self.assertEqual(affected[0].owner, "payments")
        self.assertEqual(aabr.suggested_fixes(affected), ["openssl>=3.0.5", "rebuild on base image 2.4"])
        self.assertEqual(warnings, [])

    def test_package_query_is_case_insensitive_and_includes_all_assets(self) -> None:
        affected, _ = aabr.blast_radius(inventory(), kind="package", query="OpenSSL")
        self.assertEqual({item.id for item in affected}, {"deploy/payments-api", "host/vm-1"})

    def test_digest_query_matches_image_digest(self) -> None:
        affected, _ = aabr.blast_radius(inventory(), kind="digest", query="sha256:" + "a" * 64)
        self.assertEqual(len(affected), 1)
        self.assertEqual(affected[0].id, "deploy/payments-api")

    def test_no_match_and_missing_evidence_warning(self) -> None:
        affected, _ = aabr.blast_radius(inventory(), kind="cve", query="CVE-0000-0000")
        self.assertEqual(affected, [])
        data = inventory()
        data["assets"][1]["components"][0]["cves"] = ["CVE-2026-0001"]
        affected, warnings = aabr.blast_radius(data, kind="cve", query="CVE-2026-0001")
        self.assertTrue(any("host/vm-1" in warning for warning in warnings))

    def test_invalid_inventory(self) -> None:
        with self.assertRaises(ValueError):
            aabr.blast_radius({"assets": "nope"}, kind="cve", query="x")


if __name__ == "__main__":
    unittest.main()
