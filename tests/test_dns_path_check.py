from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import dns_path_check as dpc


DIG = """\
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 12345
;; flags: qr rd ra ad; QUERY: 1, ANSWER: 2, AUTHORITY: 0, ADDITIONAL: 0

;; ANSWER SECTION:
api.example.com. 60 IN CNAME edge.example.com.
edge.example.com. 60 IN A 192.0.2.10
edge.example.com. 60 IN RRSIG A 13 2 60 20270101000000 20261201000000 12345 example.com. abc=

;; Query time: 12 msec
"""


class DnsPathTests(unittest.TestCase):
    def test_parse_resolv_conf_skips_comments_and_duplicates(self) -> None:
        text = "nameserver 127.0.0.53\n# nameserver 1.1.1.1\nnameserver 127.0.0.53\noptions edns0\n"
        self.assertEqual(dpc.parse_resolv_conf(text), ["127.0.0.53"])

    def test_parse_dig_keeps_cname_and_answer_records(self) -> None:
        parsed = dpc.parse_dig(DIG)
        self.assertEqual(parsed["rcode"], "NOERROR")
        self.assertIn("ad", parsed["flags"])
        records = parsed["records"]
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0].type, "CNAME")
        self.assertEqual(records[1].value, "192.0.2.10")
        self.assertEqual(records[1].ttl, 60)

    def test_final_values_selects_requested_type(self) -> None:
        records = tuple(dpc.parse_dig(DIG)["records"])
        answer = dpc.Answer("recursive", "1.1.1.1", "NOERROR", ("qr", "rd", "ra", "ad"), records)
        self.assertEqual(dpc.final_values(answer, "A"), ("192.0.2.10",))
        self.assertEqual(dpc.final_values(answer, "AAAA"), ())

    def test_render_reports_match_and_dnssec(self) -> None:
        records = tuple(dpc.parse_dig(DIG)["records"])
        recursive = dpc.Answer("recursive", "1.1.1.1", "NOERROR", ("qr", "rd", "ra", "ad"), records)
        authoritative = dpc.Answer("authoritative", "198.51.100.1", "NOERROR", ("qr", "aa"), records)
        rendered = dpc.render_human("api.example.com", "A", [recursive, authoritative])
        self.assertIn("final values match", rendered)
        self.assertIn("DNSSEC AD flag", rendered)
        self.assertIn("192.0.2.10", rendered)

    def test_render_reports_difference(self) -> None:
        same_type_records = tuple(
            item for item in dpc.parse_dig(DIG)["records"] if item.type == "A"
        )
        recurse = dpc.Answer("recursive", "1.1.1.1", "NOERROR", ("ra",), same_type_records)
        auth = dpc.Answer("authoritative", "198.51.100.1", "NOERROR", ("aa",), ())
        rendered = dpc.render_human("api.example.com", "A", [recurse, auth])
        self.assertIn("Difference:", rendered)

    def test_invalid_dig_output_raises(self) -> None:
        with self.assertRaises(ValueError):
            dpc.parse_dig("not dig output")


if __name__ == "__main__":
    unittest.main()
