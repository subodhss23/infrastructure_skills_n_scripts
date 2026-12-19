from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
SCRIPTS = ROOT / "scripts"


def read_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    assert lines[0] == "---"
    values: dict[str, str] = {}
    for line in lines[1:]:
        if line == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


class SkillFilesTests(unittest.TestCase):
    def test_skill_frontmatter_and_names(self) -> None:
        skill_files = sorted(path for path in SKILLS.glob("*/*.md") if path.name != "README.md")
        self.assertEqual(len(skill_files), 48)
        self.assertTrue(all(path.parent.parent == SKILLS for path in skill_files))
        self.assertTrue((SKILLS / "README.md").is_file())
        for directory in (path for path in SKILLS.iterdir() if path.is_dir()):
            self.assertTrue((directory / "README.md").is_file(), directory)
        for directory in (path for path in SCRIPTS.iterdir() if path.is_dir()):
            self.assertTrue((directory / "README.md").is_file(), directory)
        self.assertTrue((SCRIPTS / "README.md").is_file())
        for path in skill_files:
            with self.subTest(skill=path.stem):
                text = path.read_text(encoding="utf-8")
                frontmatter = read_frontmatter(text)
                self.assertEqual(frontmatter["name"], path.stem)
                self.assertRegex(path.stem, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertLessEqual(len(frontmatter["description"]), 1024)
                self.assertTrue(frontmatter["description"])
                self.assertLess(len(text.splitlines()), 500)
                self.assertIn("## Procedure", text)
                self.assertIn("## Failure handling", text)

    def test_skill_script_references_exist(self) -> None:
        for skill in SKILLS.glob("*/*.md"):
            if skill.name == "README.md":
                continue
            text = skill.read_text(encoding="utf-8")
            for path in re.findall(r"scripts/[A-Za-z0-9_./-]+\.py", text):
                with self.subTest(skill=skill.stem, path=path):
                    self.assertTrue((ROOT / path).is_file(), path)


class CliMetadataTests(unittest.TestCase):
    def test_every_script_has_help(self) -> None:
        scripts = sorted(SCRIPTS.rglob("*.py"))
        self.assertEqual(len(scripts), 46)
        for script in scripts:
            with self.subTest(script=script.name):
                result = subprocess.run(
                    [sys.executable, str(script), "--help"],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)


if __name__ == "__main__":
    unittest.main()
