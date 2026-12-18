from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import systemd_unit_explainer as se


CAT_OUTPUT = """\
# /usr/lib/systemd/system/demo.service
[Unit]
Description=Demo
After=network.target

[Service]
ExecStart=/usr/bin/demo
Restart=no
User=demo

# /etc/systemd/system/demo.service.d/10-restart.conf
[Service]
Restart=on-failure
RestartSec=5
"""

SHOW_OUTPUT = """\
LoadState=loaded
UnitFileState=enabled
ActiveState=active
SubState=running
FragmentPath=/usr/lib/systemd/system/demo.service
DropInPaths=/etc/systemd/system/demo.service.d/10-restart.conf
NeedDaemonReload=no
Restart=on-failure
"""


class ParsingTests(unittest.TestCase):
    def test_parses_fragments_and_dropins(self) -> None:
        fragments = se.parse_cat_output(CAT_OUTPUT)
        self.assertEqual(len(fragments), 2)
        self.assertEqual(fragments[0].path, "/usr/lib/systemd/system/demo.service")
        self.assertEqual(
            fragments[1].path, "/etc/systemd/system/demo.service.d/10-restart.conf"
        )
        restarts = se.declarations_for(fragments, "restart")
        self.assertEqual(
            [source for source, _ in restarts],
            [
                "/usr/lib/systemd/system/demo.service",
                "/etc/systemd/system/demo.service.d/10-restart.conf",
            ],
        )
        self.assertEqual(restarts[1][1].value, "on-failure")

    def test_continued_assignment_is_joined(self) -> None:
        assignments = se.parse_assignments(
            "[Service]\nExecStart=/bin/echo one \\\n two words\nUser=demo\n"
        )
        exec_start = assignments[0]
        self.assertEqual(exec_start.section, "Service")
        self.assertEqual(exec_start.key, "ExecStart")
        self.assertIn("one", exec_start.value)
        self.assertIn("two words", exec_start.value)

    def test_comments_and_semicolons_are_ignored(self) -> None:
        assignments = se.parse_assignments(
            "[Service]\n# comment\n; also comment\nRestart=on-failure\n"
        )
        self.assertEqual(len(assignments), 1)
        self.assertEqual(assignments[0].value, "on-failure")

    def test_show_output_preserves_equals_in_values(self) -> None:
        shown = se.parse_show_output(SHOW_OUTPUT + "ExecStart={ path=/usr/bin/demo }\n")
        self.assertEqual(shown["ExecStart"], "{ path=/usr/bin/demo }")
        self.assertEqual(shown["LoadState"], "loaded")

    def test_dropin_paths(self) -> None:
        shown = se.parse_show_output(SHOW_OUTPUT)
        self.assertEqual(
            se._dropin_paths(shown),
            ["/etc/systemd/system/demo.service.d/10-restart.conf"],
        )


class ViewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fragments = se.parse_cat_output(CAT_OUTPUT)
        self.shown = se.parse_show_output(SHOW_OUTPUT)
        self.data = {
            "unit": "demo.service",
            "show": self.shown,
            "fragments": self.fragments,
            "verify": "",
            "verify_stdout": "",
            "verify_stderr": "",
            "cat_error": None,
            "keys": ["LoadState", "Restart"],
        }

    def test_json_has_effective_value_and_declared_sources(self) -> None:
        view = se.build_json(self.data)
        settings = view["settings"]
        assert isinstance(settings, list)
        restart = [item for item in settings if item["key"] == "Restart"][0]
        self.assertEqual(restart["effective"], "on-failure")
        self.assertEqual(len(restart["declared_in"]), 2)
        self.assertEqual(restart["declarations"][1]["value"], "on-failure")

    def test_human_view_explains_multiple_declarations(self) -> None:
        rendered = se.render_human(self.data)
        self.assertIn("Restart = on-failure", rendered)
        self.assertIn("declared:", rendered)
        self.assertIn("10-restart.conf", rendered)
        self.assertIn("systemd-analyze verify", rendered)


if __name__ == "__main__":
    unittest.main()
