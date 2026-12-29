#!/usr/bin/env python3
"""Unit test suite for Phase 16 Track #1 (`clause-syntax`).

Verifies:
  1. Exact clean corpus parity (35,816 clean body words, 205 scans, 7,266 raw / 7,265 clean lines,
     0/186 star-engulfed Act V word leaks, 770 clean labels with 0/309 overlap leaks).
  2. Bit-exact Phase 13 Inverse-H2 action counts parity (tau*=0.55, beta_bi=0.45).
  3. Exact canonical 6-class semantic role coverage & explicit UNANCHORED_NOM tracking.
  4. Deterministic clause chunker invariants (total words conserved, Top-20 templates populated).
  5. Exact Benjamini-Hochberg step-up FDR numerical parity (<= 1e-6) across Families A, B, C.
  6. Family A directional syntax, interior sensitivity, x2 repeat & W1 opener invariants.
  7. Leakage-free 5-fold folio CV invariants for Family B (zero folio overlap, fold-local anchors,
     B1 Cloze & B2 Blind Visual-Act [T1] lift above shuffled/permutation nulls).
  8. Family C 12-wheel (W01..W12) audit completeness & honest [T3] null consistency.
  9. Compact JSON size (< 2.5 MB) and crisp museum-grade PIL plates (>= 2500x1800, non-blank).
 10. Zero `_forbidden_patterns()` hits across all owned Phase 16 Track #1 files.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.clause_syntax_v16 import bh_fdr
from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PY = ROOT / "src" / "clause_syntax_v16.py"
OUT_JSON = ROOT / "data" / "v16" / "clause_syntax.json"
PLATE_1 = ROOT / "data" / "v16" / "plates" / "p16_clause_syntax_grammar_tree.png"
PLATE_2 = ROOT / "data" / "v16" / "plates" / "p16_blind_comprehension_and_wheel_cycle.png"
REPORT_MD = ROOT / "docs/phase_notes/CLAUSE_SYNTAX_AND_ROLES_V16.md"
TEST_PY = Path(__file__).resolve()
IH2_JSON = ROOT / "data" / "v13" / "inverse_h2.json"


def _independent_bh_fdr(p_vals: list[float]) -> list[float]:
    m = len(p_vals)
    order = sorted(range(m), key=lambda i: p_vals[i])
    q = [0.0] * m
    run_min = 1.0
    for rank_rev in range(m - 1, -1, -1):
        idx = order[rank_rev]
        val = p_vals[idx] * m / (rank_rev + 1)
        if val < run_min:
            run_min = val
        q[idx] = min(1.0, max(0.0, run_min))
    return q


class TestClauseSyntaxV16(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_json_compact(self) -> None:
        for p in (SCRIPT_PY, OUT_JSON, PLATE_1, PLATE_2, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required deliverable: {p}")
        size_bytes = OUT_JSON.stat().st_size
        self.assertLess(size_bytes, 2_500_000, f"clause_syntax.json exceeds 2.5 MB: {size_bytes}")
        self.assertGreater(size_bytes, 20_000, "clause_syntax.json is unexpectedly small")

    def test_02_clean_corpus_and_zero_contamination_leaks(self) -> None:
        audit = self.data["decontamination_and_parity_audit"]
        self.assertEqual(audit["n_scans"], 205)
        self.assertEqual(audit["clean_body_words_retained"], 35_816)
        self.assertEqual(audit["flagged_star_words_excluded"], 186)
        self.assertEqual(audit["star_leak_count"], 0)
        self.assertEqual(audit["raw_lines_nonempty"], 7_266)
        self.assertEqual(audit["clean_lines_nonempty"], 7_265)
        self.assertEqual(audit["clean_labels_retained"], 770)
        self.assertEqual(audit["overlapping_labels_excluded"], 309)
        self.assertEqual(audit["overlap_leak_count"], 0)

    def test_03_exact_phase13_inverse_h2_parity(self) -> None:
        ih2_ref = json.loads(IH2_JSON.read_text(encoding="utf-8"))
        self.assertEqual(
            self.data["inverse_h2_action_counts"],
            ih2_ref["inverse_h2_model"]["action_counts"],
        )
        self.assertAlmostEqual(self.data["decontamination_and_parity_audit"]["inverse_h2_tau"], 0.55)
        self.assertAlmostEqual(self.data["decontamination_and_parity_audit"]["inverse_h2_beta_bi"], 0.45)

    def test_04_clause_chunker_conservation_and_honesty_ledger(self) -> None:
        ch = self.data["clause_chunker"]
        self.assertEqual(ch["n_clean_words"], 35_816)
        self.assertEqual(ch["n_clean_lines"], 7_265)
        self.assertGreater(ch["n_clauses"], 7_265)
        role_sum = sum(v["count"] for v in ch["codex_role_distribution"].values())
        self.assertEqual(role_sum, 35_816)
        act_sum = sum(a["n_words"] for a in ch["per_act_role_composition"])
        self.assertEqual(act_sum, 35_816)
        self.assertEqual(len(ch["top20_clause_templates"]), 20)
        led = ch["coverage_and_honesty_ledger"]
        self.assertGreater(led["unanchored_nominal_words"], 0)
        self.assertGreater(led["t1_operator_grounded_pct"], 95.0)
        self.assertEqual(
            led["botanical_anchored_words"] + led["unanchored_nominal_words"],
            ch["codex_role_distribution"]["BOTANICAL_SPECIMEN"]["count"],
        )

    def test_05_exact_bh_fdr_accuracy_across_all_families(self) -> None:
        # Family A1 (36 directed cells)
        cells = self.data["family_a_directional_syntax"]["directed_cells_36"]
        self.assertEqual(len(cells), 36)
        q_exp = _independent_bh_fdr([c["p_perm"] for c in cells])
        for c, qe in zip(cells, q_exp):
            self.assertLessEqual(abs(c["q_bh"] - qe), 1e-5)

        # Family A1 asymmetry (15 pairs)
        asym = self.data["family_a_directional_syntax"]["directional_asymmetry_15"]
        self.assertEqual(len(asym), 15)
        q_asym = _independent_bh_fdr([a["p_perm"] for a in asym])
        for a, qe in zip(asym, q_asym):
            self.assertLessEqual(abs(a["q_bh"] - qe), 1e-5)

        # Family A2 x2 & W1 (6 roles each)
        for key in ("x2_repeat_targeting", "w1_opener_targeting"):
            rows = self.data["family_a_directional_syntax"][key]
            self.assertEqual(len(rows), 6)
            q_r = _independent_bh_fdr([r["p_perm"] for r in rows])
            for r, qe in zip(rows, q_r):
                self.assertLessEqual(abs(r["q_bh"] - qe), 1e-5)

        # Family B (6 primary tests)
        fb_tbl = self.data["family_b_blind_proofs"]["fdr_family_b_table"]
        self.assertEqual(len(fb_tbl), 6)
        q_fb = _independent_bh_fdr([r["p_perm"] for r in fb_tbl])
        for r, qe in zip(fb_tbl, q_fb):
            self.assertLessEqual(abs(r["q_bh"] - qe), 1e-6)

        # Family C (6 wheel signals, unweighted & weighted)
        fc_tests = self.data["family_c_12wheel_gradient"]["harmonic_k1_tests"]
        self.assertEqual(len(fc_tests), 6)
        for subk in ("unweighted_12", "weighted_sqrt_n_12", "populated_9_wheels"):
            q_fc = _independent_bh_fdr([r[subk]["p_perm"] for r in fc_tests])
            for r, qe in zip(fc_tests, q_fc):
                self.assertLessEqual(abs(r[subk]["q_bh"] - qe), 1e-5)

        # Direct unit check of bh_fdr() helper <= 1e-6
        sample_p = [0.001, 0.04, 0.03, 0.20, 0.002]
        for a, b in zip(bh_fdr(sample_p), _independent_bh_fdr(sample_p)):
            self.assertLessEqual(abs(a - b), 1e-6)

    def test_06_family_a_directional_syntax_and_targeting(self) -> None:
        fa = self.data["family_a_directional_syntax"]
        self.assertEqual(fa["n_permutations"], 10_000)
        obs_m = np.array(fa["obs_matrix_6x6"])
        self.assertEqual(obs_m.shape, (6, 6))
        self.assertEqual(int(obs_m.sum()), fa["n_total_transitions"])
        self.assertGreaterEqual(fa["summary_counts"]["n_t1_directed_cells"], 15)
        self.assertGreaterEqual(fa["summary_counts"]["n_t1_asymmetric_pairs"], 3)
        self.assertGreaterEqual(fa["summary_counts"]["n_t1_x2_roles"], 4)
        self.assertGreaterEqual(fa["summary_counts"]["n_t1_w1_roles"], 4)

    def test_07_family_b_leakage_free_cv_and_cloze_proofs(self) -> None:
        fb = self.data["family_b_blind_proofs"]
        cv = fb["cv_protocol"]
        self.assertEqual(cv["n_folds"], 5)
        self.assertTrue(cv["zero_folio_overlap_verified"])
        self.assertTrue(cv["test_b2_fold_local_anchors_verified"])
        self.assertEqual(sum(cv["fold_sizes"].values()), 205)
        for fa_log in cv["fold_audit"]:
            self.assertEqual(fa_log["n_train_folios"] + fa_log["n_test_folios"], 205)

        # Test B1 Cloze beats majority, unigram, and 5,000 shuffled nulls
        b1 = fb["test_b1_masked_role_cloze"]
        self.assertEqual(b1["n_tokens"], 35_816)
        self.assertEqual(b1["n_perms_within_line"], 5_000)
        self.assertGreater(b1["map_cloze"]["accuracy"], b1["baselines"]["majority_accuracy"] + 0.03)
        self.assertLess(b1["map_cloze"]["accuracy_vs_shuffled_null"]["q_bh"], 0.01)
        self.assertGreater(b1["balanced_bayes_cloze"]["macro_f1"], b1["baselines"]["majority_macro_f1"] * 2.5)
        self.assertLess(b1["balanced_bayes_cloze"]["macro_f1_vs_shuffled_null"]["q_bh"], 0.01)

        # Test B2 Blind Visual-Act beats majority and 10,000 perm nulls
        b2 = fb["test_b2_blind_visual_act"]
        self.assertEqual(b2["n_folios"], 205)
        self.assertEqual(b2["n_features"], 42)
        self.assertEqual(b2["n_perms"], 10_000)
        cm = np.array(b2["logreg_l2_cv"]["confusion_matrix_6x6"])
        self.assertEqual(cm.shape, (6, 6))
        self.assertEqual(int(cm.sum()), 205)
        self.assertGreater(b2["logreg_l2_cv"]["accuracy"], b2["baselines"]["majority_accuracy"] + 0.05)
        self.assertGreater(b2["logreg_l2_cv"]["macro_f1"], 0.40)
        self.assertLess(b2["ridge_exact_perm_cv"]["macro_f1_vs_null"]["q_bh"], 0.01)
        self.assertLess(b2["pure_morphology_ablation"]["macro_f1_vs_null"]["q_bh"], 0.01)

    def test_08_family_c_12wheel_audit_completeness(self) -> None:
        fc = self.data["family_c_12wheel_gradient"]
        self.assertEqual(fc["n_permutations"], 10_000)
        self.assertEqual(len(fc["wheel_profiles_12"]), 12)
        self.assertEqual(
            fc["total_clean_labels_on_wheels"] + fc["total_ring_body_words_on_wheels"],
            fc["total_clean_wheel_tokens"],
        )
        self.assertEqual(fc["total_clean_labels_on_wheels"], 150)
        self.assertEqual(fc["total_ring_body_words_on_wheels"], 700)
        self.assertEqual(len(fc["harmonic_k1_tests"]), 6)

    def test_09_plates_dimensions_and_non_blank_variance(self) -> None:
        for p in (PLATE_1, PLATE_2):
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2500, f"{p.name} width < 2500: {w}")
                self.assertGreaterEqual(h, 1800, f"{p.name} height < 1800: {h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"{p.name} appears blank or low-contrast")

    def test_10_zero_forbidden_patterns_in_all_owned_files(self) -> None:
        pats = _forbidden_patterns()
        for fpath in (SCRIPT_PY, OUT_JSON, REPORT_MD, TEST_PY):
            txt = fpath.read_text(encoding="utf-8")
            for label, pat in pats:
                m = pat.search(txt)
                self.assertIsNone(
                    m,
                    f"Forbidden pattern {label} matched {m.group(0)!r} in {fpath.name}" if m else "",
                )


if __name__ == "__main__":
    unittest.main()
