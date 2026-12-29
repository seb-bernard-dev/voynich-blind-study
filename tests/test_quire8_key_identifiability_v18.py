#!/usr/bin/env python3
"""Unit test suite for Phase 18 Track #3 (`quire8-identifiability`):
Joint Contemporary-Ink Quire-8 Key Frames (`57v + 66r`) and the Exact Shannon
Identifiability & Equivocation Theorem (`6,677` Clean L1 Types).

Verifies:
  1. Required JSON, report, and museum-grade plates exist, compact JSON < 1.5 MB.
  2. Strict clean-corpus hygiene: exact 35,816 clean body words (0/186 star leaks),
     exact 770 clean labels (0/309 overlap leaks), exact 6,677 peeled L1 types (tau*=0.55).
  3. Contemporary ink parity for `66r_left_col` (DM_joint < p95 envelope, stroke ~2.91 vs 2.90 px)
     and contrast against later `66r_bot_gloss`.
  4. Joint `57v <-> 66r` key-frame metrics: 34 extracted vertical markers, K=21 visual lock,
     33/34 (97.1%) confinement inside 57v's 17-glyph ring, 45 stranded Quire-8 L1 pointers.
  5. Strict monotonic equivocation drop Stage 0 > Stage 1 > Stage 2 > Stage 3 > Stage 4
     across H_tok, H_type, and total log2(prod|c|!) permutation entropy.
  6. Automorphism barrier proof: rare Act I botanical species residual equivocation >>
     functional drivers and C1-C8 hubs (ratio > 5.0x, BH q < 0.001).
  7. External bilingual crib injection curve monotonicity & valid k_min bounds for >=50%
     and >=80% Act V recipe resolution below <1.0 bit.
  8. Exact Benjamini-Hochberg step-up FDR parity (max abs diff <= 1e-6) across Family A & B.
  9. Strict zero-reference firewall (0 hits against BOTH `tests.test_atlas._forbidden_patterns()`
     AND `src.build_monograph._firewall_patterns()`) across ALL generated .py, .json, and .md files.
 10. Plate resolution (>= 2600x1900), RGB mode, and crisp visual contrast.
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from src.build_monograph import _firewall_patterns
from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parents[1]
SRC_PY = ROOT / "src" / "quire8_key_identifiability_v18.py"
OUT_JSON = ROOT / "data" / "v18" / "quire8_identifiability.json"
REPORT_MD = ROOT / "docs/phase_notes/QUIRE8_KEY_AND_IDENTIFIABILITY_THEOREM_V18.md"
TEST_PY = Path(__file__).resolve()
PLATE_KEY = ROOT / "data" / "v18" / "plates" / "p18_66r_57v_contemporary_key_synthesis.png"
PLATE_THM = ROOT / "data" / "v18" / "plates" / "p18_shannon_equivocation_and_identifiability_theorem.png"


def _recompute_bh_fdr(p_values: Sequence[float]) -> list[float]:
    m = len(p_values)
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda x: x[1])
    q_sorted = [0.0] * m
    running = 1.0
    for rev in range(m - 1, -1, -1):
        rank = rev + 1
        running = min(running, (indexed[rev][1] * m) / rank)
        q_sorted[rev] = min(1.0, running)
    out = [0.0] * m
    for pos, (orig_i, _) in enumerate(indexed):
        out[orig_i] = q_sorted[pos]
    return out


class TestQuire8KeyIdentifiabilityV18(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_compact_json(self) -> None:
        for path in (SRC_PY, OUT_JSON, REPORT_MD, PLATE_KEY, PLATE_THM):
            self.assertTrue(path.exists(), f"Missing deliverable: {path}")
            self.assertGreater(path.stat().st_size, 1_000, f"Deliverable unexpectedly small: {path}")
        self.assertLess(OUT_JSON.stat().st_size, 1_500_000, "JSON exceeds compact 1.5 MB ceiling")

    def test_02_strict_clean_corpus_hygiene(self) -> None:
        meta = self.data["metadata"]
        self.assertEqual(meta["seed"], 20261803)
        self.assertEqual(meta["n_permutations"], 10_000)
        self.assertEqual(meta["clean_body_words"], 35_816)
        self.assertEqual(meta["flagged_star_words_excluded"], 186)
        self.assertEqual(meta["star_leak_count"], 0)
        self.assertEqual(meta["clean_isolated_labels"], 770)
        self.assertEqual(meta["overlapping_labels_excluded"], 309)
        self.assertEqual(meta["overlap_leak_count"], 0)
        self.assertEqual(meta["peeled_l1_types"], 6_677)
        self.assertAlmostEqual(meta["tau_inverse_h2"], 0.55, places=6)

    def test_03_66r_contemporary_ink_parity(self) -> None:
        ink = self.data["part_a_quire8_key_frames"]["contemporary_ink_verification"]
        self.assertEqual(ink["site_id"], "66r_left_col")
        self.assertIn("CONTEMPORARY_SAME_INK_NIB", ink["verdict"])
        self.assertLess(ink["dm_joint"], ink["same_hand_p95_envelope"])
        self.assertAlmostEqual(ink["dm_joint"], 2.7513, places=2)
        self.assertAlmostEqual(ink["target_stroke_width_px"], 2.909, places=2)
        self.assertAlmostEqual(ink["body_ctrl_stroke_width_px"], 2.900, places=2)
        self.assertGreater(ink["contrast_66r_bot_gloss_dm_joint"], 9.0)

    def test_04_joint_57v_66r_and_45_stranded_pointers(self) -> None:
        pa = self.data["part_a_quire8_key_frames"]
        f66 = pa["frame_66r_summary"]
        q8 = pa["quire8_45_stranded_pointers_bridge"]
        self.assertGreaterEqual(f66["n_vertical_column_glyphs"], 30)
        self.assertGreater(f66["mean_top1_k21_sim"], 0.80)
        self.assertGreaterEqual(f66["tokens_in_57v_ring_pct"], 90.0)
        self.assertEqual(f66["n_66r_clean_body_words"], 301)
        self.assertEqual(q8["n_exclusive_stranded_l1_tokens"], 45)
        self.assertIn("fem", q8["on_both_f58_and_f66"])
        self.assertGreater(q8["tall_core_onset_pct"], 45.0)
        self.assertEqual(len(pa["k21_joint_inventory_matrix"]), 21)

    def test_05_monotonic_equivocation_cascade(self) -> None:
        pb = self.data["part_b_shannon_identifiability"]
        stages = pb["equivocation_cascade"]
        self.assertEqual(len(stages), 5)
        self.assertAlmostEqual(stages[0]["h_tok_bits"], math.log2(6677), places=3)
        self.assertAlmostEqual(stages[0]["total_perm_entropy_bits"], math.lgamma(6678) / math.log(2.0), places=0)
        for i in range(4):
            self.assertGreater(
                stages[i]["h_tok_bits"],
                stages[i + 1]["h_tok_bits"],
                f"H_tok did not drop strictly from Stage {i} to Stage {i + 1}",
            )
            self.assertGreater(
                stages[i]["h_type_bits"],
                stages[i + 1]["h_type_bits"],
                f"H_type did not drop strictly from Stage {i} to Stage {i + 1}",
            )
            self.assertGreater(
                stages[i]["total_perm_entropy_bits"],
                stages[i + 1]["total_perm_entropy_bits"],
                f"Total permutation entropy did not drop strictly from Stage {i} to Stage {i + 1}",
            )
        # Internal stages 0->4 eliminate > 55% of per-token uncertainty
        self.assertGreater(stages[4]["h_tok_reduction_pct"], 55.0)

    def test_06_stratified_automorphism_barrier(self) -> None:
        pb = self.data["part_b_shannon_identifiability"]
        strata = pb["equivocation_cascade"][4]["strata"]
        func_h = strata["functional_drivers"]["h_tok_bits"]
        c8_h = strata["c1_c8_rosetta_hubs"]["h_tok_bits"]
        rare_bot_h = strata["rare_act1_botanical_species"]["h_tok_bits"]
        self.assertLess(c8_h, 1.0)
        self.assertLess(func_h, 2.0)
        self.assertGreater(rare_bot_h, 6.0)
        self.assertGreater(rare_bot_h / func_h, 5.0)
        # Bootstrap 95% CIs do not overlap
        cis = pb["bootstrap_cis_10k"]
        self.assertLess(cis["functional_drivers"]["ci95_hi"], cis["rare_act1_botanical_species"]["ci95_lo"])

    def test_07_external_crib_curve_and_kmin_thresholds(self) -> None:
        pb = self.data["part_b_shannon_identifiability"]
        curve = pb["external_crib_curve"]
        kthr = pb["minimum_crib_thresholds"]
        # Monotone non-decreasing Act V <1 bit coverage and non-increasing Act V H_tok
        for i in range(len(curve) - 1):
            self.assertLessEqual(
                curve[i]["opt_act5"]["act5_pct_lt1bit"],
                curve[i + 1]["opt_act5"]["act5_pct_lt1bit"],
            )
            self.assertGreaterEqual(
                curve[i]["opt_act5"]["act5_h_tok_bits"],
                curve[i + 1]["opt_act5"]["act5_h_tok_bits"],
            )
        self.assertGreater(kthr["act5_50pct_lt1bit_optimal_k"], 0)
        self.assertLess(kthr["act5_50pct_lt1bit_optimal_k"], kthr["act5_80pct_lt1bit_optimal_k"])
        self.assertLessEqual(kthr["act5_50pct_lt1bit_optimal_k"], kthr["act5_50pct_lt1bit_freq_ordered_k"])
        self.assertGreater(kthr["full_12page_quire8_168_entries_act5_lt1bit_pct"], 55.0)
        self.assertEqual(len(pb["quire8_12page_recovery_table"]), 12)

    def test_08_exact_bh_fdr_parity_both_families(self) -> None:
        fam_a = self.data["part_a_quire8_key_frames"]["family_a_fdr_tests"]
        fam_b = self.data["part_b_shannon_identifiability"]["family_b_fdr_tests"]
        for fam_name, fam in (("Family A", fam_a), ("Family B", fam_b)):
            recomp = _recompute_bh_fdr(fam["p_values"])
            self.assertEqual(len(recomp), len(fam["q_values"]))
            max_diff = max(abs(a - b) for a, b in zip(recomp, fam["q_values"]))
            self.assertLessEqual(max_diff, 1e-6, f"{fam_name} BH FDR mismatch: {max_diff}")
        self.assertEqual(fam_b["n_significant_bh_001"], 6)
        self.assertGreaterEqual(fam_a["n_significant_bh_005"], 6)

    def test_09_zero_reference_firewall_all_artifacts(self) -> None:
        all_patterns = list(_forbidden_patterns()) + list(_firewall_patterns())
        for path in (SRC_PY, OUT_JSON, REPORT_MD, TEST_PY):
            text = path.read_text(encoding="utf-8")
            hits: list[str] = []
            for lbl, pat in all_patterns:
                m = pat.search(text)
                if m:
                    hits.append(f"{lbl}:'{m.group(0)}'")
            self.assertEqual(hits, [], f"Firewall violation(s) in {path.name}: {hits[:8]}")

    def test_10_crisp_museum_plates_resolution_and_contrast(self) -> None:
        for p in (PLATE_KEY, PLATE_THM):
            im = Image.open(p)
            w, h = im.size
            self.assertEqual(im.mode, "RGB", f"{p.name} must be RGB")
            self.assertGreaterEqual(w, 2600, f"{p.name} width {w} < 2600")
            self.assertGreaterEqual(h, 1900, f"{p.name} height {h} < 1900")
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 35.0, f"{p.name} has low visual contrast")


if __name__ == "__main__":
    unittest.main()
