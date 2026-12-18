from __future__ import annotations

import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SMOKE = ROOT / "tests" / "integration" / "rhel10-smoke.sh"

FAKE_PODMAN = """#!/usr/bin/env bash
set -eu
state=${FAKE_PODMAN_STATE:?}
printf '%s\\n' "$*" >> "$state/calls"
cmd=$1
shift
case "$cmd" in
  run) touch "$state/started"; printf 'fake-container-id\\n' ;;
  cp) : ;;
  rm) touch "$state/removed" ;;
  logs) printf 'fake container logs\\n' ;;
  exec)
    shift
    case " $* " in
      *" systemctl is-system-running "*) printf 'running\\n' ;;
      *" dnf -y "*) printf 'dnf done\\n' ;;
      *" systemctl enable --now sshd firewalld "*) printf 'services started\\n' ;;
      *" useradd "*) printf 'user added\\n' ;;
      *" visudo -cf "*) printf 'sudoers ok\\n' ;;
      *"diagnostic_suite.py"*)
        printf '{"checks":[{"name":"os","status":"pass","summary":"fake","detail":""}]}\\n' ;;
      *"sshd_policy_audit.py"*)
        printf '{"settings":{"permitrootlogin":"no"},"findings":[]}\\n' ;;
      *"firewall_explain.py"*)
        printf '{"decision":{"allowed_by_direct_rule":false},"zone":{"name":"public"}}\\n' ;;
      *"dnf_update_impact.py"*)
        printf '{"pending_updates":0,"updates":[],"security_updates":0}\\n' ;;
      *"sudo_policy_explainer.py"*)
        printf '{"user":"smokeuser","rules":[],"defaults":[],"findings":[]}\\n' ;;
      *"reboot_preflight.py"*)
        if [[ ${FAKE_REBOOT_BLOCKED:-0} == 1 ]]; then
          printf '{"verdict":"BLOCKED","findings":[]}\\n'
          exit 1
        fi
        printf '{"verdict":"REVIEW","findings":[]}\\n' ;;
      *) : ;;
    esac
    ;;
  *) printf 'unexpected podman command: %s\\n' "$cmd" >&2; exit 1 ;;
esac
"""


class Rhel10SmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.tmp = Path(self.temp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.state = self.tmp / "state"
        self.state.mkdir()
        fake = self.bin / "podman"
        fake.write_text(FAKE_PODMAN, encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_smoke(self, *args: str, **env_extra: str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["PATH"] = f"{self.bin}:{env['PATH']}"
        env["TMPDIR"] = str(self.tmp)
        env["FAKE_PODMAN_STATE"] = str(self.state)
        env.update(env_extra)
        return subprocess.run(
            ["bash", str(SMOKE), *args],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )

    def test_help_and_dry_run(self) -> None:
        help_result = self.run_smoke("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("Usage: tests/integration/rhel10-smoke.sh", help_result.stdout)
        dry = self.run_smoke("--dry-run")
        self.assertEqual(dry.returncode, 0, dry.stderr)
        self.assertIn("diagnostic_suite.py", dry.stdout)
        self.assertNotIn("started", os.listdir(self.state))
        self.assertFalse((self.state / "calls").exists())

    def test_mock_full_smoke_run_passes_and_cleans_up(self) -> None:
        result = self.run_smoke()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        calls = (self.state / "calls").read_text(encoding="utf-8")
        self.assertIn("--systemd=always", calls)
        self.assertIn(":/kit:ro", calls)
        self.assertIn("diagnostic_suite.py", calls)
        self.assertIn("sshd_policy_audit.py", calls)
        self.assertIn("firewall_explain.py", calls)
        self.assertIn("dnf_update_impact.py", calls)
        self.assertIn("sudo_policy_explainer.py", calls)
        self.assertIn("reboot_preflight.py", calls)
        self.assertTrue((self.state / "started").exists())
        self.assertTrue((self.state / "removed").exists())

    def test_blocked_reboot_preflight_still_validates_json(self) -> None:
        result = self.run_smoke("--case-timeout", "30", **{"FAKE_REBOOT_BLOCKED": "1"})
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_bad_arguments_exit_two(self) -> None:
        result = self.run_smoke("--timeout", "0")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
