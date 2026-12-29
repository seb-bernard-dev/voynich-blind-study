#!/usr/bin/env python3
"""Verification suite for Phase 7 Frontier #4 Archival Hunting Dossier."""

import json
from pathlib import Path
import unittest

from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parent.parent
DOSSIER_JSON = ROOT / "data" / "v7" / "archival_dossier.json"
PLATES_DIR = ROOT / "data" / "v7" / "plates"
SRC_SCRIPT = ROOT / "src" / "archival_hunting_dossier_v7.py"
MD_FILE = ROOT / "docs/phase_notes/ARCHIVAL_HUNTING_DOSSIER_1450_1520.md"


class TestArchivalHunter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert DOSSIER_JSON.exists(), "JSON output missing"
        cls.dossier = json.loads(DOSSIER_JSON.read_text(encoding="utf-8"))

    def test_json_structure_and_epistemic_firewall(self):
        """Verify strict [T1/T2] and [T3] separation in JSON output."""
        self.assertEqual(self.dossier["metadata"]["epistemic_tiers"]["t3"], "[T3 \u2014 Controlled ~1450-1520 Codicological & Iconographic Provenance Dossier]")
        
        # Check architecture locks
        arch = self.dossier["evidence_classes"]["class_a_architecture"]
        self.assertIn("merlon_contour_forensics", arch)
        self.assertGreaterEqual(arch["merlon_contour_forensics"]["n_measured_merlons"], 4)
        
        # Check vessel split
        vessels = self.dossier["evidence_classes"]["class_b_apothecary_vessels"]["two_family_morphological_split"]
        self.assertGreater(vessels["early_mean_foot_to_stem_flare"], vessels["late_mean_foot_to_stem_flare"])
        
        # Check BH FDR specific metrics exist
        tourn = self.dossier["regional_milieu_tournament"]
        winner = tourn["rankings"][0]
        self.assertEqual(winner["milieu_id"], "M1")
        self.assertLess(winner["row_perm_bh_q"], 0.05)

    def test_forbidden_conspiracy_and_eva_terms(self):
        """Zero tolerance for web searches, EVA transliteration, or conspiracy terms."""
        forbidden = _forbidden_patterns()
        
        files_to_check = [DOSSIER_JSON, SRC_SCRIPT]
        if MD_FILE.exists():
            files_to_check.append(MD_FILE)
            
        violations = []
        for path in files_to_check:
            text = path.read_text(encoding="utf-8")
            for label, pattern in forbidden:
                hits = pattern.findall(text)
                if hits:
                    violations.append(f"{path.name}: {label} ({hits})")
                    
        self.assertEqual(violations, [], "Found forbidden terms violating the firewall!")

    def test_plate_dimensions(self):
        """Verify 3 museum-grade plates are high-resolution."""
        plates = [
            "archive_architectural_merlon_and_turret_forensics.png",
            "archive_apothecary_vessel_and_crossbow_typology.png",
            "archive_sister_manuscript_hunting_protocol.png"
        ]
        for plate in plates:
            p = PLATES_DIR / plate
            self.assertTrue(p.exists(), f"Missing plate {plate}")
            # Ensure file size is reasonable for a 2400px image
            self.assertGreater(p.stat().st_size, 100_000, f"Plate {plate} is unexpectedly small")

if __name__ == "__main__":
    unittest.main()