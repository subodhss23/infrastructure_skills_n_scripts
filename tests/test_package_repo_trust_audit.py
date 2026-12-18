from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import package_repo_trust_audit as prt


REPOS = """\
[good]
name=Good repo
enabled=1
baseurl=https://good.example/baseos
gpgcheck=1
repo_gpgcheck=1
gpgkey=https://good.example/key

[bad]
name=Bad repo
enabled=1
baseurl=http://user:supersecret@bad.example/repo
gpgcheck=0
repo_gpgcheck=0
gpgkey=http://bad.example/key

[partial]
name=Partial repo
enabled=1
baseurl=https://ok.example/updates

[disabled]
name=Disabled repo
enabled=0
baseurl=http://ignored.example/repo
"""


class RepoTrustTests(unittest.TestCase):
    def test_url_sanitization_hides_credentials(self) -> None:
        self.assertEqual(
            prt.sanitize_url("https://user:pass@example.com/a?token=secret#frag"),
            "https://example.com/a",
        )

    def test_audit_reports_expected_findings(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.repo"
            path.write_text(REPOS, encoding="utf-8")
            count, findings = prt.audit_repo_dir(Path(temp))
        self.assertEqual(count, 1)
        codes = {(item.repository, item.code) for item in findings}
        self.assertIn(("bad", "gpgcheck-disabled"), codes)
        self.assertIn(("bad", "insecure-repo-transport"), codes)
        self.assertIn(("bad", "insecure-gpgkey-url"), codes)
        self.assertIn(("partial", "gpgcheck-unset"), codes)
        self.assertIn(("partial", "gpgkey-missing"), codes)
        self.assertNotIn("disabled", {item.repository for item in findings})

    def test_findings_do_not_leak_url_credentials(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, "test.repo").write_text(REPOS, encoding="utf-8")
            _, findings = prt.audit_repo_dir(Path(temp))
        self.assertFalse(any("supersecret" in item.message for item in findings))

    def test_duplicate_repo_ids_across_files_are_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            Path(temp, "a.repo").write_text(REPOS, encoding="utf-8")
            Path(temp, "b.repo").write_text(
                "[good]\nname=Duplicate\nbaseurl=https://good.example/x\n"
                "enabled=1\ngpgcheck=1\nrepo_gpgcheck=1\ngpgkey=https://good.example/key\n",
                encoding="utf-8",
            )
            _, findings = prt.audit_repo_dir(Path(temp))
        self.assertTrue(any(item.code == "duplicate-repository-id" for item in findings))


if __name__ == "__main__":
    unittest.main()
