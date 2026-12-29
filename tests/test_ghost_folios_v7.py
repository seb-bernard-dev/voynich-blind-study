#!/usr/bin/env python3
"""Unit tests for Phase 7 Frontier #2: Ghost Folio Tomography."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import unittest

import numpy as np
from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ghost_folio_tomography_v7 import bh_fdr

DATA_DIR = REPO_ROOT / "data"
V7_DIR = DATA_DIR / "v7"
GHOST_JSON = V7_DIR / "ghost_folios.json"
REPORT_MD = REPO_ROOT / "docs/phase_notes/EXCISED_GHOST_FOLIOS_TOMOGRAPHY.md"
SCRIPT_PY = SRC_DIR / "ghost_folio_tomography_v7.py"

PLATES = [
    V7_DIR / "plates" / "ghost_excision_boundary_forensics.png",
    V7_DIR / "plates" / "ghost_flanking_gutter_and_offset_audit.png",
    V7_DIR / "plates" / "ghost_orphan_stem_tomography_map.png",
]

FORBIDDEN_PATTERNS = [
    r"\bchedy\b",
    r"\bshedy\b",
    r"\bqokeedy\b",
    r"\bdaiin\b",
    r"\bchol\b",
    r"\bqokain\b",
    r"\bvoynich\b",
    r"\bwilfrid\b",
    r"\bbacon\b",
    r"\bkelley\b",
    r"\bnewbold\b",
    r"\bbeinecke\b",
]

class TestGhostFolios(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert GHOST_JSON.exists(), f"Missing {GHOST_JSON}"
        cls.data = json.loads(GHOST_JSON.read_text(encoding="utf-8"))
        cls.manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))

    def test_01_manifest_accounting(self) -> None:
        """Verify exact 14-folio / 6-site accounting against manifest.json."""
        missing_folios = self.data["accounting_ledger"]["missing_folios"]
        manifest_missing = [int(f) for f in self.manifest["missing_folios"]]
        self.assertEqual(sorted(missing_folios), sorted(manifest_missing))
        self.assertEqual(len(missing_folios), 14)
        self.assertEqual(self.data["accounting_ledger"]["n_excision_sites"], 6)

    def test_02_simulated_deletion_calibration(self) -> None:
        """Verify simulated-deletion calibration."""
        cal = self.data["orphan_stem_tomography"]["deletion_calibration_1000"]
        self.assertEqual(cal["n_trials"], 1000)
        u14 = cal["uniform_14_folio_deletion"]
        self.assertGreater(u14["newly_orphaned_stems_down_ge2_mean"], 10.0)
        self.assertGreater(u14["newly_orphaned_stems_down_ge1_mean"], 30.0)

    def test_03_bh_fdr_math(self) -> None:
        """Verify BH FDR math max_diff <= 1e-6."""
        fam = self.data["fdr_families"]["boundary_targeting_7"]
        pvals = np.asarray(fam["p_values"], dtype=np.float64)
        qvals = np.asarray(fam["q_values"], dtype=np.float64)
        self.assertEqual(len(pvals), len(qvals))
        recomputed = bh_fdr(pvals)
        max_diff = float(np.max(np.abs(recomputed - qvals)))
        self.assertLessEqual(max_diff, 1e-6)

        fam2 = self.data["fdr_families"]["key_quire_and_gap_pointer_4"]
        pvals2 = np.asarray(fam2["p_values"], dtype=np.float64)
        qvals2 = np.asarray(fam2["q_values"], dtype=np.float64)
        self.assertEqual(len(pvals2), len(qvals2))
        recomputed2 = bh_fdr(pvals2)
        max_diff2 = float(np.max(np.abs(recomputed2 - qvals2)))
        self.assertLessEqual(max_diff2, 1e-6)

    def test_04_zero_forbidden_patterns(self) -> None:
        """Verify zero forbidden EVA/conspiracy terms."""
        for path in (SCRIPT_PY, REPORT_MD, GHOST_JSON):
            if not path.exists():
                continue
            txt = path.read_text(encoding="utf-8")
            for pat in FORBIDDEN_PATTERNS:
                match = re.search(pat, txt, flags=re.IGNORECASE)
                self.assertIsNone(match, f"Forbidden pattern {pat!r} found in {path.name}: {match}")

    def test_05_plate_dimensions(self) -> None:
        """Verify plate dimensions >= 1800px."""
        for p in PLATES:
            self.assertTrue(p.exists(), f"Missing plate {p}")
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate {p} width {w} < 1800")

    def test_06_tomography_predictions(self) -> None:
        """Verify some basic structure of tomographic predictions."""
        sites = self.data["excision_sites"]
        self.assertEqual(len(sites), 6)
        for s in sites:
            tomo = s["tomographic_reconstruction"]
            self.assertIn("predicted_genre", tomo)
            self.assertIn("estimated_lost_words_per_page_mean", tomo)

    def test_07_block_size_preserving_permutations(self) -> None:
        """Verify block sizes and permutation metadata."""
        proof = self.data["boundary_permutation_proof"]
        self.assertEqual(proof["n_permutations"], 10000)
        self.assertEqual(proof["block_sizes_preserved"], [1, 6, 1, 2, 2, 2])

    def test_08_gutter_stub_comparison(self) -> None:
        """Verify gutter stub comparison data exists."""
        gs = self.data["flanking_forensics"]["gutter_stub_comparison"]
        self.assertIn("excised_openings_count", gs)
        self.assertIn("intact_nonfoldout_openings_count", gs)
        self.assertGreater(gs["excised_mean_stub_ridges"], 0)
        self.assertGreater(gs["intact_mean_stub_ridges"], 0)

if __name__ == "__main__":
    unittest.main()
