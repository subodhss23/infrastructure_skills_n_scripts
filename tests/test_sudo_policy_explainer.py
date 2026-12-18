from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import sudo_policy_explainer as spe


SAMPLE = """\
Matching Defaults entries for alice on host:
    env_reset, mail_badpass,
    secure_path=/usr/local/sbin:/usr/bin

User alice may run the following commands on host:
    (ALL : ALL) ALL
    (root) NOPASSWD: /usr/bin/systemctl restart myapp
    (ALL) /usr/bin/vim /var/log/*
    (root) /usr/bin/id
"""


class SudoPolicyTests(unittest.TestCase):
    def test_parse_rules_and_flags(self) -> None:
        policy = spe.parse_sudo_l(SAMPLE)
        self.assertEqual(policy.user, "alice")
        self.assertEqual(policy.host, "host")
        self.assertEqual(len(policy.rules), 4)
        self.assertEqual(policy.rules[1].tags, ("NOPASSWD",))
        codes = {item.code for item in policy.findings}
        self.assertIn("all-commands", codes)
        self.assertIn("nopasswd", codes)
        self.assertIn("wildcard-command", codes)
        self.assertIn("broad-runas", codes)

    def test_parse_rule_without_runas(self) -> None:
        rule = spe.parse_rule("/usr/bin/id")
        self.assertEqual(rule.runas, "unknown")
        self.assertEqual(rule.command, "/usr/bin/id")

    def test_defaults_can_disable_authentication(self) -> None:
        policy = spe.parse_sudo_l(
            "Matching Defaults entries for bob on host:\n    env_reset, !authenticate\n\n"
            "User bob may run the following commands on host:\n    (root) /usr/bin/id\n"
        )
        self.assertIn("defaults-no-authenticate", {item.code for item in policy.findings})

    def test_human_output_is_explanatory(self) -> None:
        rendered = spe.render_human(spe.parse_sudo_l(SAMPLE))
        self.assertIn("Sudo policy for alice on host", rendered)
        self.assertIn("NOPASSWD", rendered)
        self.assertIn("does not execute", rendered)


if __name__ == "__main__":
    unittest.main()
