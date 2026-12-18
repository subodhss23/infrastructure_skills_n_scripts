from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import disk_detective as dd


class FormattingTests(unittest.TestCase):
    def test_human_bytes(self) -> None:
        self.assertEqual(dd.human_bytes(0), "0 B")
        self.assertEqual(dd.human_bytes(512), "512 B")
        self.assertEqual(dd.human_bytes(1024), "1.0 KiB")
        self.assertEqual(dd.human_bytes(1536), "1.5 KiB")
        self.assertEqual(dd.human_bytes(1024**3), "1.0 GiB")

    def test_parse_journal_usage(self) -> None:
        self.assertEqual(
            dd.parse_journal_usage(
                "Archived and active journals take up 1.5G in the file system."
            ),
            int(1.5 * 1024**3),
        )
        self.assertEqual(
            dd.parse_journal_usage("take up 336.0M in the file system"), 336 * 1024**2
        )
        self.assertIsNone(dd.parse_journal_usage("not journal output"))

    def test_percent_handles_unknown_totals(self) -> None:
        self.assertIsNone(dd._percent(1, 0))
        self.assertEqual(dd._percent(1, 4), 25.0)


class FilesystemTests(unittest.TestCase):
    def test_filesystem_is_readable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            usage = dd.get_filesystem(Path(temp))
        self.assertGreater(usage.total_bytes, 0)
        self.assertGreaterEqual(usage.available_bytes, 0)

    def test_scan_tree_counts_files_below_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "one.txt").write_bytes(b"x" * 5000)
            nested = root / "a" / "b"
            nested.mkdir(parents=True)
            (nested / "two.txt").write_bytes(b"y" * 3000)
            usage = dd.scan_tree(root)
        self.assertEqual(usage.files, 2)
        self.assertGreater(usage.bytes, 0)
        self.assertEqual(usage.errors, 0)

    def test_scan_tree_deduplicates_hardlinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / "original.bin"
            original.write_bytes(b"z" * 4096)
            os.link(original, root / "hardlink.bin")
            usage = dd.scan_tree(root)
        self.assertEqual(usage.files, 1)

    def test_top_level_entries_are_sorted_and_limited(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            big = root / "big"
            small = root / "small"
            big.mkdir()
            small.mkdir()
            (big / "data.bin").write_bytes(b"x" * 100_000)
            (small / "data.bin").write_bytes(b"x" * 1000)
            entries, errors = dd.top_level_entries(root, limit=1)
        self.assertEqual(errors, 0)
        self.assertEqual(len(entries), 1)
        self.assertEqual(Path(entries[0].path).name, "big")

    def test_deleted_open_file_finder_is_injectable(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proc = Path(temp)
            pid = proc / "42"
            (pid / "fd").mkdir(parents=True)
            (pid / "comm").write_text("worker\n", encoding="ascii")
            os.symlink("/tmp/vanished.log (deleted)", pid / "fd" / "7")
            deleted = dd.scan_deleted_open(proc)
        self.assertEqual(len(deleted), 1)
        self.assertEqual(deleted[0].pid, 42)
        self.assertEqual(deleted[0].fd, 7)
        self.assertEqual(deleted[0].path, "/tmp/vanished.log")
        self.assertIsNone(deleted[0].bytes)


if __name__ == "__main__":
    unittest.main()
