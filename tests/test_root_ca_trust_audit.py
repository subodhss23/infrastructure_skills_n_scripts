from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import root_ca_trust_audit as rca


class CertificateAuditTests(unittest.TestCase):
    def test_expired_weak_and_baseline_findings(self) -> None:
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        cert = rca.Certificate(
            fingerprint="SHA256:test",
            subject="CN=test",
            issuer="CN=test",
            not_before="Dec 1 00:00:00 2020 GMT",
            not_after="Dec 1 00:00:00 2020 GMT",
            serial="1",
            key_bits=1024,
            key_algorithm="rsaEncryption",
        )
        findings = rca.audit_certificates(
            [cert], baseline={"SHA256:old"}, now=now
        )
        codes = {item.code for item in findings}
        self.assertIn("expired", codes)
        self.assertIn("weak-key", codes)
        self.assertIn("added-root", codes)
        self.assertIn("removed-root", codes)

    def test_soon_expiry_is_medium(self) -> None:
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        soon = (now + timedelta(days=10)).strftime("%b %d %H:%M:%S %Y GMT")
        cert = rca.Certificate(
            "SHA256:soon",
            "CN=soon",
            "CN=soon",
            soon,
            soon,
            "1",
            2048,
            "rsaEncryption",
        )
        findings = rca.audit_certificates([cert], now=now)
        self.assertTrue(any(item.code == "expires-soon" and item.severity == "medium" for item in findings))

    def test_clean_current_certificate(self) -> None:
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        later = (now + timedelta(days=100)).strftime("%b %d %H:%M:%S %Y GMT")
        cert = rca.Certificate(
            "SHA256:clean", "CN=clean", "CN=clean", later, later, "1", 2048, "rsaEncryption"
        )
        self.assertEqual(rca.audit_certificates([cert], now=now), [])

    @unittest.skipUnless(shutil.which("openssl"), "openssl not available to create a test certificate")
    def test_parse_real_pem_block(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            cert_path = Path(temp) / "cert.pem"
            key_path = Path(temp) / "key.pem"
            result = subprocess.run(
                [
                    "openssl", "req", "-x509", "-newkey", "rsa:2048",
                    "-keyout", str(key_path), "-out", str(cert_path),
                    "-days", "30", "-nodes", "-subj", "/CN=field-kit-test",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0:
                self.skipTest(f"openssl could not create a test certificate: {result.stderr}")
            certificates, skipped = rca.parse_bundle(cert_path.read_text(encoding="utf-8"))
        self.assertEqual(len(certificates), 1)
        self.assertEqual(skipped, 0)
        self.assertIn("CN=field-kit-test", certificates[0].subject)
        self.assertTrue(certificates[0].fingerprint.startswith("SHA256:"))
        self.assertEqual(certificates[0].key_bits, 2048)


if __name__ == "__main__":
    unittest.main()
