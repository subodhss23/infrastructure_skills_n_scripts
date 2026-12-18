from __future__ import annotations

import base64
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import ssh_host_key_audit as hka


def fp(blob: bytes) -> str:
    digest = base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip("=")
    return "SHA256:" + digest


class HostKeyTests(unittest.TestCase):
    def test_fingerprint_matches_sha256_of_key_blob(self) -> None:
        blob = base64.b64encode(b"test-host-key").decode()
        self.assertEqual(hka.fingerprint(blob), fp(b"test-host-key"))

    def test_parse_keyscan_ignores_comments_and_deduplicates(self) -> None:
        blob = base64.b64encode(b"ed25519-key").decode()
        rsa = base64.b64encode(b"rsa-key").decode()
        text = (
            "# host:22 SSH-2.0-OpenSSH_9\n"
            f"host ssh-ed25519 {blob}\n"
            f"host ssh-ed25519 {blob}\n"
            f"host ssh-rsa {rsa}\n"
        )
        keys = hka.parse_keyscan(text, "host")
        self.assertEqual(len(keys), 2)
        self.assertEqual({item.key_type for item in keys}, {"ssh-ed25519", "ssh-rsa"})

    def test_compare_reports_changed_key_and_missing_key(self) -> None:
        old_blob = base64.b64encode(b"old").decode()
        new_blob = base64.b64encode(b"new").decode()
        observed = [hka.HostKey("host", "ssh-ed25519", hka.fingerprint(new_blob))]
        baseline = {"host": [hka.HostKey("host", "ssh-ed25519", hka.fingerprint(old_blob))]}
        codes = {item.code for item in hka.compare("host", observed, baseline)}
        self.assertIn("unexpected-host-key", codes)
        self.assertIn("missing-host-key", codes)

    def test_matching_baseline_has_no_findings(self) -> None:
        blob = base64.b64encode(b"same").decode()
        item = hka.HostKey("host", "ssh-ed25519", hka.fingerprint(blob))
        self.assertEqual(hka.compare("host", [item], {"host": [item]}), [])

    def test_new_host_is_flagged(self) -> None:
        blob = base64.b64encode(b"new-host").decode()
        item = hka.HostKey("new", "ssh-ed25519", hka.fingerprint(blob))
        codes = {finding.code for finding in hka.compare("new", [item], {})}
        self.assertIn("host-not-in-baseline", codes)
        self.assertIn("unexpected-host-key", codes)

    def test_legacy_algorithm_is_high(self) -> None:
        blob = base64.b64encode(b"dss").decode()
        item = hka.HostKey("host", "ssh-dss", hka.fingerprint(blob))
        findings = hka.compare("host", [item], {"host": [item]})
        self.assertIn("legacy-host-key-algorithm", {item.code for item in findings})

    def test_baseline_roundtrip(self) -> None:
        blob = base64.b64encode(b"baseline").decode()
        observed = {"host": [hka.HostKey("host", "ssh-ed25519", hka.fingerprint(blob))]}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "known.json"
            hka.write_baseline(path, observed)
            loaded = hka.load_baseline(path)
        self.assertEqual(loaded["host"][0].fingerprint, observed["host"][0].fingerprint)
        self.assertEqual(hka.compare("host", observed["host"], loaded), [])


if __name__ == "__main__":
    unittest.main()
