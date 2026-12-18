from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import dnf_update_impact as dui


ALL_UPDATES = """\
Last metadata expiration check: 1:02:03 ago on Thu 18 Dec 2026 10:00:00 AM UTC.

kernel-core.x86_64       6.12.0-1.el10      baseos
openssl.x86_64           1:3.2.2-1.el10     baseos
curl.x86_64              8.1.0-1.el10       appstream
Obsoleting Packages
old-package.x86_64       1.0-1.el10          appstream
"""

SECURITY_UPDATES = """\
Last metadata expiration check: 1:02:03 ago on Thu 18 Dec 2026 10:00:00 AM UTC.

kernel-core.x86_64       6.12.0-1.el10      baseos
openssl.x86_64           1:3.2.2-1.el10     baseos
"""


class DnfUpdateTests(unittest.TestCase):
    def test_parse_check_update(self) -> None:
        updates = dui.parse_check_update(ALL_UPDATES)
        self.assertEqual([item.name for item in updates], ["kernel-core", "openssl", "curl"])
        self.assertEqual(updates[0].arch, "x86_64")
        self.assertEqual(updates[0].version, "6.12.0-1.el10")
        self.assertEqual(updates[0].impact, "reboot-likely")
        self.assertEqual(updates[1].impact, "restart-check")
        self.assertEqual(updates[2].impact, "review")

    def test_security_flag_is_marked(self) -> None:
        security = dui.parse_check_update(SECURITY_UPDATES, security=True)
        self.assertTrue(all(item.security for item in security))

    def test_combine_updates_marks_security_subset(self) -> None:
        combined = dui.combine_updates(
            dui.parse_check_update(ALL_UPDATES),
            dui.parse_check_update(SECURITY_UPDATES, security=True),
        )
        by_name = {item.name: item for item in combined}
        self.assertTrue(by_name["kernel-core"].security)
        self.assertTrue(by_name["openssl"].security)
        self.assertFalse(by_name["curl"].security)
        self.assertEqual(len(combined), 3)

    def test_summary_and_human_output(self) -> None:
        updates = dui.combine_updates(
            dui.parse_check_update(ALL_UPDATES),
            dui.parse_check_update(SECURITY_UPDATES, security=True),
        )
        hint = {"available": True, "reboot_required": True, "services": ["sshd"]}
        summary = dui.summarize(updates, hint)
        self.assertEqual(summary["pending_updates"], 3)
        self.assertEqual(summary["security_updates"], 2)
        self.assertEqual(summary["reboot_likely"], ["kernel-core"])
        rendered = dui.render_human(updates, hint)
        self.assertIn("Pending dnf updates: 3 (2 security)", rendered)
        self.assertIn("kernel-core", rendered)

    def test_missing_needs_restarting_is_explained(self) -> None:
        rendered = dui.render_human([], {"available": False})
        self.assertIn("needs-restarting is not installed", rendered)


if __name__ == "__main__":
    unittest.main()
