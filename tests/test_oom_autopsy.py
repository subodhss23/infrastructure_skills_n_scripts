from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import oom_autopsy as oa


class OomParsingTests(unittest.TestCase):
    def test_merges_compact_record_with_killed_process_line(self) -> None:
        lines = [
            "2026-12-18T10:00:00-0800 host kernel: oom-kill:"
            "constraint=CONSTRAINT_MEMCG,nodemask=(null),cpuset=app,"
            "oom_memcg=/system.slice/demo.service,task=python3,pid=4321,uid=1000",
            "2026-12-18T10:00:00-0800 host kernel: Memory cgroup out of memory: "
            "Killed process 4321 (python3) total-vm:8192000kB, "
            "anon-rss:2097152kB, file-rss:1024kB, shmem-rss:0kB, "
            "UID:1000 pgtables:5000kB oom_score_adj:0",
        ]
        events = oa.parse_oom_events(lines)
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event.pid, 4321)
        self.assertEqual(event.process, "python3")
        self.assertEqual(event.uid, 1000)
        self.assertEqual(event.constraint, "CONSTRAINT_MEMCG")
        self.assertEqual(event.cgroup, "/system.slice/demo.service")
        self.assertEqual(event.total_vm_kb, 8192000)
        self.assertEqual(event.anon_rss_kb, 2097152)
        self.assertEqual(event.file_rss_kb, 1024)
        self.assertEqual(event.shmem_rss_kb, 0)
        self.assertEqual(event.timestamp, "2026-12-18T10:00:00-0800")

    def test_parses_classic_kernel_oom_line_without_compact_record(self) -> None:
        lines = [
            "Jan 15 10:00:00 host kernel: Out of memory: Killed process 77 "
            "(java) total-vm:1000kB, anon-rss:800kB, file-rss:100kB, "
            "shmem-rss:10kB, UID:0 pgtables:5kB oom_score_adj:0"
        ]
        events = oa.parse_oom_events(lines)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].process, "java")
        self.assertEqual(events[0].uid, 0)
        self.assertIsNone(events[0].constraint)
        self.assertEqual(events[0].anon_rss_kb, 800)

    def test_keeps_standalone_oom_kill_record(self) -> None:
        lines = [
            "2026-12-18T10:00:00-0800 host kernel: oom-kill:"
            "constraint=CONSTRAINT_MEMORY_POLICY,nodemask=(null),"
            "oom_memcg=/kubepods/test,task=worker,pid=88,uid=0"
        ]
        events = oa.parse_oom_events(lines)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].evidence_kind, "oom-kill-record")
        self.assertEqual(events[0].process, "worker")
        self.assertEqual(events[0].constraint, "CONSTRAINT_MEMORY_POLICY")

    def test_ignores_unrelated_kernel_lines(self) -> None:
        self.assertEqual(
            oa.parse_oom_events(["kernel: eth0 link is up", "kernel: EXT4-fs mounted"]),
            [],
        )

    def test_duplicate_killed_line_is_not_reported_twice(self) -> None:
        line = (
            "2026-12-18T10:00:00-0800 host kernel: Out of memory: "
            "Killed process 9 (worker) total-vm:100kB, anon-rss:90kB"
        )
        self.assertEqual(len(oa.parse_oom_events([line, line])), 1)


class EvidenceTests(unittest.TestCase):
    def test_reads_cgroup_v2_counters(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "memory.events").write_text(
                "low 0\nhigh 0\nmax 14\noom 3\noom_kill 2\n", encoding="ascii"
            )
            (path / "memory.current").write_text("123\n", encoding="ascii")
            (path / "memory.peak").write_text("456\n", encoding="ascii")
            (path / "memory.max").write_text("789\n", encoding="ascii")
            evidence = oa.read_cgroup_evidence(path)
        self.assertIsNotNone(evidence)
        assert evidence is not None
        self.assertEqual(evidence.events["oom_kill"], 2)
        self.assertEqual(evidence.events["max"], 14)
        self.assertEqual(evidence.current_bytes, 123)
        self.assertEqual(evidence.peak_bytes, 456)
        self.assertEqual(evidence.max_value, "789")

    def test_missing_cgroup_is_none(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(oa.read_cgroup_evidence(Path(temp)))

    def test_human_units(self) -> None:
        self.assertEqual(oa._human_kb(1024), "1.0 MiB")
        self.assertEqual(oa._human_bytes(1536), "1.5 KiB")


if __name__ == "__main__":
    unittest.main()
