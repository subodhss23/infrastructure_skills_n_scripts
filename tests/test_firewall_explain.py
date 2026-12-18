from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import firewall_explain as fe


ZONE = """\
public (active)
  target: default
  icmp-block-inversion: no
  interfaces: eth0 eth1
  sources: 192.0.2.0/24
  services: ssh https
  ports: 8080/tcp 8443/tcp
  protocols: icmp
  forward: yes
  masquerade: no
  rich rules:
\trule family="ipv4" source address="203.0.113.0/24" port port="443" protocol="tcp" accept
"""


class FirewallParsingTests(unittest.TestCase):
    def test_parse_zone_info(self) -> None:
        zone = fe.parse_zone_info(ZONE)
        self.assertEqual(zone.name, "public")
        self.assertEqual(zone.interfaces, ("eth0", "eth1"))
        self.assertEqual(zone.services, ("ssh", "https"))
        self.assertEqual(zone.ports, ("8080/tcp", "8443/tcp"))
        self.assertEqual(zone.protocols, ("icmp",))
        self.assertEqual(len(zone.rich_rules), 1)

    def test_port_entries_include_ranges(self) -> None:
        self.assertTrue(fe.port_entry_matches("443/tcp", 443, "tcp"))
        self.assertTrue(fe.port_entry_matches("8000-8100/tcp", 8080, "tcp"))
        self.assertFalse(fe.port_entry_matches("8000-8100/udp", 8080, "tcp"))
        self.assertFalse(fe.port_entry_matches("bad", 80, "tcp"))

    def test_evaluate_finds_service_and_explicit_port(self) -> None:
        zone = fe.parse_zone_info(ZONE)
        lookup = {"ssh": ("22/tcp",), "https": ("443/tcp",)}
        by_service = fe.evaluate_ports(zone, 443, "tcp", lookup.__getitem__)
        self.assertTrue(by_service["allowed_by_direct_rule"])
        self.assertEqual(by_service["matched_services"], ["https"])
        by_port = fe.evaluate_ports(zone, 8080, "tcp", lookup.__getitem__)
        self.assertTrue(by_port["allowed_by_direct_rule"])
        self.assertIn("8080/tcp", by_port["reasons"][0])

    def test_evaluate_uses_protocol_and_rich_rule_hint(self) -> None:
        zone = fe.parse_zone_info(ZONE)
        result = fe.evaluate_ports(zone, 443, "icmp", lambda _name: ())
        self.assertTrue(result["allowed_by_direct_rule"])
        self.assertIn("whole protocol allowed: icmp", result["reasons"])
        self.assertEqual(len(result["rich_rule_hints"]), 1)

    def test_missing_service_definition_does_not_claim_allow(self) -> None:
        zone = fe.parse_zone_info(ZONE)

        def broken(_name: str) -> tuple[str, ...]:
            raise RuntimeError("service missing")

        result = fe.evaluate_ports(zone, 22, "tcp", broken)
        self.assertFalse(result["allowed_by_direct_rule"])

    def test_invalid_zone_is_rejected_before_command(self) -> None:
        with self.assertRaises(RuntimeError):
            fe.resolve_zone("bad zone; rm", None, None)

    def test_human_view_mentions_scope_limits(self) -> None:
        zone = fe.parse_zone_info(ZONE)
        lookup = {"ssh": ("22/tcp",), "https": ("443/tcp",)}
        decision = fe.evaluate_ports(zone, 443, "tcp", lookup.__getitem__)
        rendered = fe.render_human(443, "tcp", zone, "interface", decision)
        self.assertIn("directly allowed", rendered)
        self.assertIn("not a packet trace", rendered)


if __name__ == "__main__":
    unittest.main()
