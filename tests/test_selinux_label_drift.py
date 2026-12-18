from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import selinux_label_drift as sld


class SelinuxDriftTests(unittest.TestCase):
    def test_parses_dry_run_relabels(self) -> None:
        text = (
            "restorecon: Would relabel /var/www/html/index.html "
            "from unconfined_u:object_r:user_home_t:s0 "
            "to system_u:object_r:httpd_sys_content_t:s0\n"
            "Relabeled /srv/app/config.yml from a:b:c to x:y:z\n"
        )
        drift = sld.parse_drift(text)
        self.assertEqual(len(drift), 2)
        self.assertEqual(drift[0].path, "/srv/app/config.yml")
        self.assertEqual(drift[1].expected, "system_u:object_r:httpd_sys_content_t:s0")

    def test_unrelated_output_is_not_drift(self) -> None:
        self.assertEqual(sld.parse_drift("restorecon: no changes needed\n"), [])

    def test_duplicate_paths_are_collapsed(self) -> None:
        line = "Would relabel /a from x to y\n"
        self.assertEqual(len(sld.parse_drift(line + line)), 1)

    def test_human_render_is_explicitly_read_only(self) -> None:
        rendered = sld.render_human("/srv", [sld.Drift("/srv/a", "x", "y")])
        self.assertIn("1 path(s)", rendered)
        self.assertIn("no labels were changed", rendered)

    def test_empty_drift_is_clean(self) -> None:
        self.assertIn("No label drift", sld.render_human("/srv", []))


if __name__ == "__main__":
    unittest.main()
