from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import sshd_policy_audit as spa


GOOD = {
    "permitrootlogin": "no",
    "passwordauthentication": "no",
    "kbdinteractiveauthentication": "no",
    "permitemptypasswords": "no",
    "pubkeyauthentication": "yes",
    "x11forwarding": "no",
    "allowagentforwarding": "no",
    "allowtcpforwarding": "no",
    "permittunnel": "no",
    "permituserenvironment": "no",
    "hostbasedauthentication": "no",
    "maxauthtries": "3",
    "logingracetime": "30",
    "clientalivecountmax": "2",
    "clientaliveinterval": "600",
    "ciphers": "chacha20-poly1305@openssh.com,aes256-gcm@openssh.com",
    "macs": "hmac-sha2-512-etm@openssh.com",
    "kexalgorithms": "curve25519-sha256",
}


class SshdPolicyTests(unittest.TestCase):
    def test_parse_sshd_t(self) -> None:
        parsed = spa.parse_sshd_t("permitrootlogin no\nciphers aes256-gcm@openssh.com\n")
        self.assertEqual(parsed["permitrootlogin"], "no")
        self.assertEqual(parsed["ciphers"], "aes256-gcm@openssh.com")

    def test_hardened_configuration_has_no_findings(self) -> None:
        self.assertEqual(spa.evaluate(GOOD), [])

    def test_bad_configuration_reports_expected_violations(self) -> None:
        bad = dict(GOOD)
        bad.update(
            {
                "permitrootlogin": "yes",
                "passwordauthentication": "yes",
                "maxauthtries": "10",
                "clientaliveinterval": "0",
                "ciphers": "aes128-cbc,chacha20-poly1305@openssh.com",
                "macs": "hmac-sha1",
            }
        )
        findings = spa.evaluate(bad)
        by_key = {item.key: item for item in findings}
        self.assertEqual(by_key["permitrootlogin"].severity, "high")
        self.assertIn("maxauthtries", by_key)
        self.assertIn("clientaliveinterval", by_key)
        self.assertIn("ciphers", by_key)
        self.assertIn("macs", by_key)
        self.assertIn("aes128-cbc", by_key["ciphers"].detail)

    def test_missing_setting_is_not_treated_as_pass(self) -> None:
        partial = dict(GOOD)
        del partial["permitrootlogin"]
        findings = spa.evaluate(partial)
        self.assertTrue(any(item.key == "permitrootlogin" and item.actual == "(missing)" for item in findings))

    def test_human_output_has_no_edits(self) -> None:
        rendered = spa.render_human(spa.evaluate(GOOD))
        self.assertIn("No deviations", rendered)


if __name__ == "__main__":
    unittest.main()
