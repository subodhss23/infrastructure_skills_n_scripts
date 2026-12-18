from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "bin" / "infrastructure-skills.js"


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class NpmInstallerTests(unittest.TestCase):
    def run_cli(
        self,
        *args: str,
        home: Path,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["HOME"] = str(home)
        env.pop("XDG_DATA_HOME", None)
        return subprocess.run(
            ["node", str(CLI), *args],
            cwd=str(cwd or home),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_package_metadata(self) -> None:
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["name"], "infrastructure_skills_n_scripts")
        self.assertIn("infrastructure_skills_n_scripts", package["bin"])
        self.assertTrue((ROOT / package["bin"]["infrastructure_skills_n_scripts"]).is_file())
        self.assertIn("skills", package["files"])
        self.assertIn("scripts", package["files"])

    def test_list_shows_all_skills(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = self.run_cli("--list", home=Path(temp))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("37 skill(s):", result.stdout)
            self.assertIn("[security] sshd-change-safety", result.stdout)
            self.assertNotIn(".claude", os.listdir(temp))

    def test_global_install_writes_claude_codex_and_helpers(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            result = self.run_cli("--global", "--skill", "sshd-change-safety", "--category", "security", home=home)
            claude = home / ".claude/skills/sshd-change-safety/SKILL.md"
            codex = home / ".agents/skills/sshd-change-safety/SKILL.md"
            helper = home / ".local/share/infrastructure_skills_n_scripts/scripts/security/sshd_policy_audit.py"
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in (claude, codex, helper):
                self.assertTrue(path.is_file(), path)
            self.assertIn(str(helper), claude.read_text(encoding="utf-8"))
            self.assertIn("name: sshd-change-safety", claude.read_text(encoding="utf-8"))
            self.assertTrue((claude.parent / ".infrastructure_skills_n_scripts.json").is_file())

    def test_project_install_uses_project_helper_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "home"
            home.mkdir()
            project = Path(temp) / "project"
            project.mkdir()
            result = self.run_cli("--skill", "disk-full-emergency", home=home, cwd=project)
            skill = project / ".claude/skills/disk-full-emergency/SKILL.md"
            helper = project / ".infrastructure_skills_n_scripts/scripts/diagnostics/disk_detective.py"
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(skill.is_file())
            self.assertTrue((project / ".agents/skills/disk-full-emergency/SKILL.md").is_file())
            self.assertTrue(helper.is_file())
            self.assertIn(str(helper), skill.read_text(encoding="utf-8"))

    def test_dry_run_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            result = self.run_cli("--global", "--dry-run", "--skill", "sshd-change-safety", home=home)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("would install", result.stdout)
            self.assertFalse((home / ".claude").exists())
            self.assertFalse((home / ".local").exists())

    def test_unmarked_conflict_requires_force(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            existing = home / ".claude/skills/sshd-change-safety"
            existing.mkdir(parents=True)
            target = existing / "SKILL.md"
            target.write_text("custom\n", encoding="utf-8")
            result = self.run_cli("--global", "--skill", "sshd-change-safety", home=home)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Conflict", result.stderr)
            self.assertEqual(target.read_text(encoding="utf-8"), "custom\n")
            forced = self.run_cli("--global", "--force", "--skill", "sshd-change-safety", home=home)
            self.assertEqual(forced.returncode, 0, forced.stderr)
            self.assertTrue(target.read_text(encoding="utf-8").startswith("---\nname: sshd-change-safety"))

    def test_uninstall_removes_only_installed_copies(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            installed = self.run_cli("--global", "--skill", "sshd-change-safety", home=home)
            self.assertEqual(installed.returncode, 0, installed.stderr)
            removed = self.run_cli("--global", "--uninstall", "--skill", "sshd-change-safety", home=home)
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertFalse((home / ".claude/skills/sshd-change-safety").exists())
        self.assertFalse((home / ".agents/skills/sshd-change-safety").exists())

    def test_category_filter(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            result = self.run_cli("--list", "--category", "security", home=Path(temp))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("10 skill(s):", result.stdout)


if __name__ == "__main__":
    unittest.main()
