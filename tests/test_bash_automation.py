from __future__ import annotations

import http.server
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUTOMATION = ROOT / "scripts" / "automation"
CONTAINERS = ROOT / "scripts" / "containers"


def bash(script: Path, *args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(script), *args],
        capture_output=True,
        text=True,
        timeout=30,
        **kwargs,
    )


class BashFileTests(unittest.TestCase):
    def test_all_bash_scripts_parse_and_help(self) -> None:
        scripts = sorted(ROOT.glob("scripts/*/*.sh"))
        self.assertEqual(len(scripts), 5)
        for script in scripts:
            with self.subTest(script=script.name):
                syntax = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
                self.assertEqual(syntax.returncode, 0, syntax.stderr)
                result = bash(script, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Usage:", result.stdout)


class WaitForHttpTests(unittest.TestCase):
    def test_retries_until_expected_status_without_printing_body(self) -> None:
        class Handler(http.server.BaseHTTPRequestHandler):
            calls = 0

            def do_GET(self) -> None:  # noqa: N802
                type(self).calls += 1
                self.send_response(503 if self.calls < 3 else 200)
                self.end_headers()
                self.wfile.write(b"SECRET-BODY")

            def log_message(self, *args: object) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/health"
            result = bash(AUTOMATION / "wait-for-http.sh", "--url", url, "--timeout", "5", "--interval", "0.05")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ready after 3 attempt", result.stdout)
        self.assertNotIn("SECRET-BODY", result.stdout + result.stderr)

    def test_timeout_exits_nonzero(self) -> None:
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                self.send_response(503)
                self.end_headers()

            def log_message(self, *args: object) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/"
            result = bash(AUTOMATION / "wait-for-http.sh", "--url", url, "--timeout", "1", "--interval", "0.1")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(result.returncode, 1)
        self.assertIn("timed out", result.stderr)

    def test_bad_arguments_exit_two(self) -> None:
        result = bash(AUTOMATION / "wait-for-http.sh", "--url")
        self.assertEqual(result.returncode, 2)
        result = bash(AUTOMATION / "wait-for-http.sh", "--expect", "2xx", "--url", "http://127.0.0.1/")
        self.assertEqual(result.returncode, 2)


class WaitForRebootTests(unittest.TestCase):
    def make_fake_ssh(self, directory: Path, boot_id: str) -> None:
        script = directory / "ssh"
        script.write_text(
            "#!/usr/bin/env bash\n"
            f"printf '%s\\n' '{boot_id}'\n",
            encoding="utf-8",
        )
        script.chmod(0o755)

    def test_capture_and_new_boot_id(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            self.make_fake_ssh(directory, "new-boot-id")
            env = dict(os.environ)
            env["PATH"] = f"{directory}:{env['PATH']}"
            captured = bash(AUTOMATION / "wait-for-reboot.sh", "host.example", "--capture", env=env)
            self.assertEqual(captured.returncode, 0, captured.stderr)
            self.assertEqual(captured.stdout.strip(), "new-boot-id")
            result = bash(
                AUTOMATION / "wait-for-reboot.sh",
                "host.example",
                "--old-boot-id", "old-boot-id",
                "--timeout", "2",
                "--interval", "0.1",
                env=env,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("new-boot-id", result.stdout)

    def test_timeout_when_boot_id_does_not_change(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            self.make_fake_ssh(directory, "same-boot-id")
            env = dict(os.environ)
            env["PATH"] = f"{directory}:{env['PATH']}"
            result = bash(
                AUTOMATION / "wait-for-reboot.sh",
                "host.example", "--old-boot-id", "same-boot-id",
                "--timeout", "1", "--interval", "0.1",
                env=env,
            )
        self.assertEqual(result.returncode, 1)
        self.assertIn("timed out", result.stderr)

    def test_old_boot_id_is_required(self) -> None:
        result = bash(AUTOMATION / "wait-for-reboot.sh", "host.example")
        self.assertEqual(result.returncode, 2)


class WithLockTests(unittest.TestCase):
    def test_runs_command_and_releases_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "job.lock"
            result = bash(AUTOMATION / "with-lock.sh", "--lock", str(lock), "--", "bash", "-c", "echo ran; exit 7")
            self.assertEqual(result.returncode, 7)
            self.assertIn("ran", result.stdout)
            self.assertFalse(lock.exists())

    def test_busy_lock_returns_75(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "job.lock"
            lock.mkdir()
            (lock / "pid").write_text(f"{os.getpid()}\n", encoding="ascii")
            result = bash(AUTOMATION / "with-lock.sh", "--lock", str(lock), "--wait", "0", "--", "true")
            self.assertEqual(result.returncode, 75)
            self.assertTrue(lock.exists())

    def test_stale_lock_is_reclaimed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "job.lock"
            lock.mkdir()
            (lock / "pid").write_text("99999999\n", encoding="ascii")
            result = bash(AUTOMATION / "with-lock.sh", "--lock", str(lock), "--wait", "1", "--", "true")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(lock.exists())

    def test_timeout_returns_124(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            lock = Path(temp) / "job.lock"
            result = bash(
                AUTOMATION / "with-lock.sh", "--lock", str(lock), "--timeout", "1", "--", "sleep", "5"
            )
        self.assertEqual(result.returncode, 124)


class FileStateSnapshotTests(unittest.TestCase):
    def test_snapshot_and_verify(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            target = directory / "file with space.txt"
            target.write_text("alpha\n", encoding="utf-8")
            manifest = directory / "state.tsv"
            snap = bash(AUTOMATION / "file-state-snapshot.sh", "snapshot", "--manifest", str(manifest), "--", str(target))
            verify = bash(AUTOMATION / "file-state-snapshot.sh", "verify", "--manifest", str(manifest))
        self.assertEqual(snap.returncode, 0, snap.stderr)
        self.assertEqual(verify.returncode, 0, verify.stderr)
        self.assertIn("checked 1 file", verify.stdout)

    def test_verify_reports_content_meta_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            target = directory / "file.txt"
            target.write_text("alpha\n", encoding="utf-8")
            manifest = directory / "state.tsv"
            bash(AUTOMATION / "file-state-snapshot.sh", "snapshot", "--manifest", str(manifest), "--", str(target))
            target.write_text("changed\n", encoding="utf-8")
            content = bash(AUTOMATION / "file-state-snapshot.sh", "verify", "--manifest", str(manifest))
            self.assertEqual(content.returncode, 1)
            self.assertIn("CONTENT", content.stdout)
            target.chmod(0o600)
            meta = bash(AUTOMATION / "file-state-snapshot.sh", "verify", "--manifest", str(manifest))
            self.assertIn("META", meta.stdout)
            target.unlink()
            missing = bash(AUTOMATION / "file-state-snapshot.sh", "verify", "--manifest", str(manifest))
            self.assertIn("MISSING", missing.stdout)

    def test_directory_snapshot_includes_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "tree"
            directory.mkdir()
            (directory / "one.txt").write_text("1", encoding="utf-8")
            (directory / "sub").mkdir()
            (directory / "sub" / "two.txt").write_text("2", encoding="utf-8")
            manifest = Path(temp) / "state.tsv"
            bash(AUTOMATION / "file-state-snapshot.sh", "snapshot", "--manifest", str(manifest), "--", str(directory))
            result = bash(AUTOMATION / "file-state-snapshot.sh", "verify", "--manifest", str(manifest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("checked 2 file", result.stdout)


class SignalHandlingTests(unittest.TestCase):
    def fake_runtime(self, directory: Path) -> None:
        runtime = directory / "podman"
        runtime.write_text(
            "#!/usr/bin/env bash\n"
            "set -eu\n"
            "state=${FAKE_RUNTIME_STATE:?}\n"
            "cmd=$1; shift\n"
            "case \"$cmd\" in\n"
            "  run) printf true > \"$state/running\"; printf '%s' \"${FAKE_EXIT_CODE:-0}\" > \"$state/exit\" ;;\n"
            "  kill) printf false > \"$state/running\" ;;\n"
            "  inspect)\n"
            "    case \"$2\" in\n"
            "      *Running*) cat \"$state/running\" ;;\n"
            "      *ExitCode*) cat \"$state/exit\" ;;\n"
            "      *OOMKilled*) printf false ;;\n"
            "      *) exit 1 ;;\n"
            "    esac ;;\n"
            "  rm) exit 0 ;;\n"
            "  *) exit 1 ;;\n"
            "esac\n",
            encoding="utf-8",
        )
        runtime.chmod(0o755)

    def run_signal_test(self, extra_env: dict[str, str], extra_args: list[str] | None = None) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            self.fake_runtime(directory)
            state = directory / "state"
            state.mkdir()
            env = dict(os.environ)
            env["PATH"] = f"{directory}:{env['PATH']}"
            env["FAKE_RUNTIME_STATE"] = str(state)
            env.update(extra_env)
            args = [
                "--image", "example.test/app:test",
                "--runtime", "podman",
                "--ready-delay", "0.01",
                "--timeout", "2",
            ]
            if extra_args:
                args.extend(extra_args)
            return bash(CONTAINERS / "signal-handling-test.sh", *args, env=env)

    def test_clean_sigterm_exit_passes(self) -> None:
        result = self.run_signal_test({})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_wrong_exit_code_fails(self) -> None:
        result = self.run_signal_test({"FAKE_EXIT_CODE": "7"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("exit code 7", result.stderr)

    def test_missing_image_is_usage_error(self) -> None:
        result = bash(CONTAINERS / "signal-handling-test.sh", "--runtime", "podman")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
