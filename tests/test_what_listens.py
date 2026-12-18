from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import what_listens as wl


TCP_TABLE = """\
  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 0100007F:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 12345 1 0000000000000000 100 0 0 10 0
   1: 00000000:0050 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 22222 1 0000000000000000 100 0 0 10 0
   2: 0100007F:9999 0100007F:1F90 01 00000000:00000000 00:00000000 00000000     0        0 77777 1 0000000000000000 100 0 0 10 0
"""

UDP_TABLE = """\
   sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode ref pointer drops
   0: 00000000:0035 00000000:0000 07 00000000:00000000 00:00000000 00000000     0        0 54321 2 0000000000000000 0
   1: 0100007F:9999 0100007F:0035 01 00000000:00000000 00:00000000 00000000     0        0 54322 2 0000000000000000 0
"""


class ProcNetParsingTests(unittest.TestCase):
    def test_decodes_ipv4_little_endian(self) -> None:
        self.assertEqual(wl._decode_ipv4("0100007F"), "127.0.0.1")
        self.assertEqual(wl._decode_ipv4("00000000"), "0.0.0.0")

    def test_decodes_ipv6_words(self) -> None:
        self.assertEqual(wl._decode_ipv6("0" * 32), "::")
        self.assertEqual(wl._decode_ipv6("0" * 24 + "01000000"), "::1")
        self.assertEqual(
            wl._decode_ipv6("0000000000000000FFFF00000100007F"), "::ffff:127.0.0.1"
        )

    def test_parses_tcp_listeners_and_skips_established_sockets(self) -> None:
        listeners = wl.parse_proc_net(TCP_TABLE, "tcp", 4)
        self.assertEqual(
            [(item.port, item.inode) for item in listeners],
            [(8080, "12345"), (80, "22222")],
        )
        self.assertEqual(listeners[0].address, "127.0.0.1")

    def test_parses_only_unconnected_udp_sockets(self) -> None:
        listeners = wl.parse_proc_net(UDP_TABLE, "udp", 4)
        self.assertEqual(len(listeners), 1)
        self.assertEqual((listeners[0].port, listeners[0].inode), (53, "54321"))

    def test_parses_kernel_socket_rows(self) -> None:
        # A short row is ignored rather than raising or inventing data.
        self.assertEqual(wl.parse_proc_net("sl header\n0: broken\n", "tcp", 4), [])


class CgroupTests(unittest.TestCase):
    def test_service_unit(self) -> None:
        path, unit, container = wl.classify_cgroup("0::/system.slice/sshd.service\n")
        self.assertEqual((path, unit, container), ("/system.slice/sshd.service", "sshd.service", None))

    def test_docker_scope(self) -> None:
        path, unit, container = wl.classify_cgroup(
            "0::/system.slice/docker-abcdef1234567890.scope\n"
        )
        self.assertEqual(container, "docker:abcdef123456")
        self.assertIsNone(unit)

    def test_containerd_scope(self) -> None:
        _, _, container = wl.classify_cgroup(
            "0::/kubepods.slice/kubepods-burstable.slice/"
            "cri-containerd-0123456789abcdef.scope\n"
        )
        self.assertEqual(container, "containerd:0123456789ab")

    def test_cgroup_v1_systemd_hierarchy(self) -> None:
        _, unit, container = wl.classify_cgroup(
            "12:memory:/system.slice/demo.service\n"
            "1:name=systemd:/system.slice/demo.service\n"
        )
        self.assertEqual(unit, "demo.service")
        self.assertIsNone(container)


class CollectTests(unittest.TestCase):
    def test_joins_socket_to_process_service_and_container(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            proc = Path(temp)
            (proc / "net").mkdir()
            (proc / "net" / "tcp").write_text(TCP_TABLE, encoding="ascii")
            pid = proc / "1234"
            (pid / "fd").mkdir(parents=True)
            (pid / "comm").write_text("sleeper\n", encoding="ascii")
            (pid / "cgroup").write_text(
                "0::/system.slice/sleeper.service\n", encoding="ascii"
            )
            os.symlink("socket:[12345]", pid / "fd" / "3")
            listeners = wl.collect_listeners(proc)

        self.assertEqual(len(listeners), 2)
        owned = [item for item in listeners if item.port == 8080][0]
        self.assertEqual(len(owned.owners), 1)
        self.assertEqual(owned.owners[0].pid, 1234)
        self.assertEqual(owned.owners[0].process, "sleeper")
        self.assertEqual(owned.owners[0].unit, "sleeper.service")
        self.assertEqual(
            [item for item in listeners if item.port == 80][0].owners, ()
        )

    def test_format_address_brackets_ipv6(self) -> None:
        listener = wl.Listener("tcp6", "::1", 443, "1")
        self.assertEqual(wl.format_address(listener), "[::1]:443")

    def test_render_human_marks_unmapped_sockets(self) -> None:
        listener = wl.Listener("tcp", "127.0.0.1", 8080, "1")
        rendered = wl.render_human([listener], "test-host")
        self.assertIn("owner not visible", rendered)
        self.assertIn("sudo", rendered)


if __name__ == "__main__":
    unittest.main()
