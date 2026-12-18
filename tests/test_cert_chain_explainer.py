from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import cert_chain_explainer as cce


class CertificateChainHelpers(unittest.TestCase):
    def test_verify_result_uses_last_status_line(self) -> None:
        text = (
            "Verify return code: 20 (unable to get local issuer certificate)\n"
            "...\n"
            "Verify return code: 0 (ok)\n"
        )
        self.assertEqual(cce.parse_verify_result(text), (0, "ok"))

    def test_hostname_matching(self) -> None:
        names = ("example.test", "*.wild.test", "127.0.0.1")
        self.assertTrue(cce.domain_matches("example.test", names))
        self.assertTrue(cce.domain_matches("api.wild.test", names))
        self.assertFalse(cce.domain_matches("a.b.wild.test", names))
        self.assertTrue(cce.domain_matches("127.0.0.1", names))
        self.assertFalse(cce.domain_matches("evil.test", names))

    @unittest.skipUnless(shutil.which("openssl"), "openssl is required for certificate fixtures")
    def test_parses_real_self_signed_certificate_and_key_match(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            cert_path = Path(temp) / "cert.pem"
            key_path = Path(temp) / "key.pem"
            result = subprocess.run(
                [
                    "openssl", "req", "-x509", "-newkey", "rsa:2048",
                    "-keyout", str(key_path), "-out", str(cert_path),
                    "-days", "30", "-nodes", "-subj", "/CN=example.test",
                    "-addext", "subjectAltName=DNS:example.test,IP:127.0.0.1",
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if result.returncode != 0:
                self.skipTest(f"openssl can't create SAN certificate: {result.stderr}")
            certs = cce.parse_served_certificates(cert_path.read_text(encoding="ascii"), "example.test")
            self.assertEqual(len(certs), 1)
            leaf = certs[0]
            self.assertEqual(leaf.order, 0)
            self.assertIn("CN=example.test", leaf.subject)
            self.assertEqual(leaf.key_bits, 2048)
            self.assertIn("example.test", leaf.dns_names)
            self.assertTrue(cce.domain_matches("example.test", leaf.dns_names))
            match = cce.check_local_match(cert_path, key_path, leaf)
            self.assertTrue(match.certificate_matches_leaf)
            self.assertTrue(match.key_matches_certificate)

if __name__ == "__main__":
    unittest.main()
