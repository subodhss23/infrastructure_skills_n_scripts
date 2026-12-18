from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import privileged_access_evidence as pae


class PrivilegedAccessTests(unittest.TestCase):
    def test_parse_passwd_groups_and_keys(self) -> None:
        accounts = pae.parse_passwd(
            "root:x:0:0:root:/root:/bin/bash\n"
            "backdoor:x:0:0::/home/backdoor:/bin/sh\n"
            "alice:x:1000:1000:Alice:/home/alice:/bin/bash\n"
        )
        self.assertEqual([item.name for item in accounts if item.uid == 0], ["root", "backdoor"])
        groups = pae.parse_group("wheel:x:10:alice,bob\nusers:x:100:alice\n")
        self.assertEqual(groups[0], ("wheel", 10, ("alice", "bob")))

    def test_authorized_key_options_are_parsed_without_private_material(self) -> None:
        text = (
            'from="10.0.0.0/8" ssh-ed25519 aGVsbG8= alice@laptop\n'
            "# comment\n"
            "not-a-key line\n"
        )
        keys = pae.parse_authorized_keys(text, "/home/alice/.ssh/authorized_keys")
        self.assertEqual(len(keys), 1)
        self.assertEqual(keys[0].key_type, "ssh-ed25519")
        self.assertEqual(keys[0].options, 'from="10.0.0.0/8"')
        self.assertTrue(keys[0].fingerprint.startswith("SHA256:"))

    def test_parse_getcap(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "usr/bin/tool"
            target.parent.mkdir(parents=True)
            target.touch()
            caps = pae.parse_getcap(f"{target} cap_net_admin=ep\n", root)
        self.assertEqual(len(caps), 1)
        self.assertEqual(caps[0].path, "/usr/bin/tool")
        self.assertEqual(caps[0].capabilities, "cap_net_admin=ep")

    def test_special_file_mode_classifier(self) -> None:
        self.assertEqual(pae.special_mode_kind(0o104755), "setuid")
        self.assertEqual(pae.special_mode_kind(0o102755), "setgid")
        self.assertEqual(pae.special_mode_kind(0o106755), "setuid+setgid")
        self.assertIsNone(pae.special_mode_kind(0o100755))

    def test_collect_evidence_from_fake_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "etc/sudoers.d").mkdir(parents=True)
            (root / "etc/passwd").write_text(
                "root:x:0:0:root:/root:/bin/bash\n"
                "alice:x:1000:1000:Alice:/home/alice:/bin/bash\n",
                encoding="utf-8",
            )
            (root / "etc/group").write_text("wheel:x:10:alice\n", encoding="utf-8")
            (root / "etc/sudoers").write_text("alice ALL=(ALL) NOPASSWD: ALL\n", encoding="utf-8")
            ssh_dir = root / "home/alice/.ssh"
            ssh_dir.mkdir(parents=True)
            (ssh_dir / "authorized_keys").write_text(
                'ssh-ed25519 aGVsbG8= alice@laptop\n', encoding="utf-8"
            )
            evidence = pae.collect_evidence(root)
            json.dumps(evidence)

        self.assertEqual([item["name"] for item in evidence["uid_zero_accounts"]], ["root"])
        self.assertEqual(evidence["privileged_group_members"][0]["name"], "wheel")
        self.assertEqual(evidence["authorized_keys"][0]["key_type"], "ssh-ed25519")
        self.assertEqual(evidence["sudo_files"][0]["path"], "/etc/sudoers")

    def test_human_render_is_explicitly_read_only(self) -> None:
        evidence = {
            "root": "/",
            "uid_zero_accounts": [{"name": "root"}],
            "privileged_group_members": [],
            "sudo_files": [],
            "authorized_keys": [],
            "special_files": [],
            "file_capabilities": [],
            "warnings": [],
        }
        rendered = pae.render_human(evidence)
        self.assertIn("Read-only evidence", rendered)


if __name__ == "__main__":
    unittest.main()
