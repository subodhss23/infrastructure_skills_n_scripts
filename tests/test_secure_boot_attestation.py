from __future__ import annotations

import sys
import unittest
from pathlib import Path

for _script_category in (Path(__file__).resolve().parents[1] / "scripts").iterdir():
    if _script_category.is_dir():
        sys.path.insert(0, str(_script_category))

import secure_boot_attestation as sb


class EvidenceParsingTests(unittest.TestCase):
    def test_secure_boot_states(self) -> None:
        self.assertEqual(sb.parse_secure_boot("SecureBoot enabled\n"), "enabled")
        self.assertEqual(sb.parse_secure_boot("SecureBoot disabled\n"), "disabled")
        self.assertEqual(sb.parse_secure_boot("EFI variables are not supported on this system"), "unsupported")
        self.assertEqual(sb.parse_secure_boot(""), "unknown")

    def test_lockdown_current_mode(self) -> None:
        self.assertEqual(sb.parse_lockdown("none [integrity] confidentiality\n"), "integrity")
        self.assertEqual(sb.parse_lockdown("none\n"), "none")
        self.assertEqual(sb.parse_lockdown(None), "unknown")

    def test_taint_bit_names(self) -> None:
        self.assertIn("unsigned module", sb.decode_taint(1 << 13))
        self.assertIn("out-of-tree module", sb.decode_taint(1 << 12))
        self.assertIn("unsigned module", sb.decode_taint((1 << 13) | (1 << 9)))
        self.assertEqual(sb.decode_taint(0), ())

    def test_disabled_boot_produces_high_findings(self) -> None:
        evidence = sb.Evidence(
            uefi_boot=True,
            secure_boot="disabled",
            lockdown="none",
            tainted=8192,
            taint_flags=("unsigned module",),
            command_line="",
            module_signature_enforcement=False,
        )
        codes = {item.code for item in sb.analyze(evidence)}
        self.assertIn("secure-boot-disabled", codes)
        self.assertIn("lockdown-none", codes)
        self.assertIn("kernel-taint", codes)

    def test_enabled_lockdown_evidence_is_quiet(self) -> None:
        evidence = sb.Evidence(
            uefi_boot=True,
            secure_boot="enabled",
            lockdown="integrity",
            tainted=0,
            taint_flags=(),
            command_line="module.sig_enforce=1",
            module_signature_enforcement=True,
        )
        severities = {item.severity for item in sb.analyze(evidence)}
        self.assertNotIn("high", severities)
        self.assertNotIn("medium", severities)


if __name__ == "__main__":
    unittest.main()
