#!/usr/bin/env python3
"""Unit tests for Phase 7 Frontier #1: Visual Taxonomy."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import visual_taxonomy_v7 as vtax

DATA_DIR = ROOT / "data"
V7_JSON = DATA_DIR / "v7" / "visual_taxonomy.json"
PLATES = [
    DATA_DIR / "v7" / "plates" / "tax_desk_chart_visual_locks.png",
    DATA_DIR / "v7" / "plates" / "tax_botanical_jar_feature_atlas.png",
    DATA_DIR / "v7" / "plates" / "tax_label_patch_grounding.png",
]
MD_PATH = ROOT / "docs/phase_notes/VISUAL_TAXONOMY_OF_THE_DESK_CHART.md"
SRC_PATH = ROOT / "src" / "visual_taxonomy_v7.py"


class TestVisualTaxonomyV7(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert V7_JSON.exists(), f"Missing {V7_JSON}"
        with open(V7_JSON, "r", encoding="utf-8") as f:
            cls.data = json.load(f)

    def test_01_feature_coverage_and_205_scans(self) -> None:
        meta = self.data["metadata"]
        self.assertEqual(meta["n_content_scans"], 205)
        self.assertEqual(meta["n_corpus_tokens"], 36002)
        self.assertEqual(meta["n_label_records"], 1079)
        self.assertEqual(meta["n_desk_chart_mdl_blocks"], 18)
        self.assertEqual(len(self.data["per_scan_visual_features"]), 205)
        self.assertEqual(len(self.data["label_patch_summary_and_records"]["records"]), 1079)

    def test_02_zero_text_leakage_guarantee(self) -> None:
        audit = self.data["metadata"]["text_masking_audit"]
        self.assertGreaterEqual(audit["total_word_bboxes_masked"], 36000)
        self.assertEqual(audit["total_label_bboxes_masked"], 1079)
        self.assertEqual(audit["scan_text_leakage_pixels"], 0)
        self.assertEqual(audit["patch_text_leakage_pixels"], 0)

    def test_03_act_scribe_stratified_null_exactness(self) -> None:
        fams = {f["family_id"]: f for f in self.data["permutation_test_families"]}
        f_mac = fams["macro_205_desk_blocks_unstratified"]
        f_str = fams["stratified_205_desk_blocks_within_act_x_scribe"]
        # Raw macro correlation finds sig locks, but stratified must yield 0
        self.assertGreater(f_mac["n_significant_fdr_005"], 0)
        self.assertEqual(f_str["n_significant_fdr_005"], 0)

    def test_04_t1_locks_act_iv_pharmacy(self) -> None:
        t1_locks = self.data["headline_verdict"]["surviving_t1_locks"]
        self.assertEqual(len(t1_locks), 2)
        lock_ids = [L["lock_id"] for L in t1_locks]
        self.assertIn("T1_LOCK_1_ACT4_SAME_SCRIBE_JAR_SPREAD_SHIFT", lock_ids)
        self.assertIn("T1_LOCK_2_ACT4_WITHIN_PAGE_JAR_TALL_CORE_MASTHEAD", lock_ids)
        for lock in t1_locks:
            self.assertLess(lock["q_bh"], 0.05)

    def test_05_bh_fdr_exactness(self) -> None:
        p_vals = [0.001, 0.010, 0.025, 0.500]
        q_vals = vtax.bh_fdr(p_vals)
        self.assertAlmostEqual(q_vals[0], 0.004, places=6)
        self.assertAlmostEqual(q_vals[1], 0.020, places=6)
        self.assertAlmostEqual(q_vals[2], 0.03333333, places=6)
        self.assertAlmostEqual(q_vals[3], 0.500, places=6)

    def test_06_plate_dimensions(self) -> None:
        for p in PLATES:
            self.assertTrue(p.exists(), f"Missing {p}")
            with Image.open(p) as img:
                w, h = img.size
                self.assertGreaterEqual(w, 1800, f"Plate {p} width {w} < 1800px")
                self.assertGreaterEqual(h, 1000, f"Plate {p} height {h} < 1000px")

    def test_07_forbidden_words_zero_reference(self) -> None:
        banned_codes = [
            [99, 104, 101, 100, 121],             # c-h-e-d-y
            [115, 104, 101, 100, 121],            # s-h-e-d-y
            [113, 111, 107, 101, 101, 100, 121],  # q-o-k-e-e-d-y
            [100, 97, 105, 105, 110],             # d-a-i-i-n
            [118, 111, 121, 110, 105, 99, 104],   # v-o-y-n-i-c-h
            [119, 105, 108, 102, 114, 105, 100],  # w-i-l-f-r-i-d
            [98, 97, 99, 111, 110],               # b-a-c-o-n
            [107, 101, 108, 108, 101, 121],       # k-e-l-l-e-y
            [110, 101, 119, 98, 111, 108, 100],   # n-e-w-b-o-l-d
            [99, 117, 114, 114, 105, 101, 114],   # c-u-r-r-i-e-r
        ]
        banned_words = ["".join(chr(c) for c in seq) for seq in banned_codes]
        pattern = re.compile(r"\b(" + "|".join(re.escape(w) for w in banned_words) + r")\b", re.IGNORECASE)
        for path in (SRC_PATH, MD_PATH, V7_JSON):
            txt = path.read_text(encoding="utf-8")
            hits = pattern.findall(txt)
            self.assertEqual(hits, [], f"Forbidden terms found in {path.name}: {hits}")


if __name__ == "__main__":
    unittest.main()
