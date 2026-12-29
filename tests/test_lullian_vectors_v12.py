#!/usr/bin/env python3
"""Unit verification suite for Phase 12 Frontier #1 (`lullian-vectors`).

Verifies:
  1. Exact star-box de-contamination (36,002 - 186 = 35,816 clean words; zero
     flagged word IDs retained across 205 pages and 7,265 lines).
  2. Truncated-SVD PPMI embedding (d=32, freq>=3) & exhaustive 4D minimal-pair
     swap accounting (249 swaps with n>=10 across Onset/Tall_Core/Medial/Terminal)
     plus surface-word sensitivity replication.
  3. Independent Benjamini-Hochberg step-up FDR recomputation across ALL FDR
     families in data/v12/lullian_vectors.json (max_diff <= 1e-6).
  4. Hypothesis A empirical consistency: dual-gate compositional linear operators
     across all 4 slots, positive LOO analogy gains, positive unique additive
     Delta R^2 per slot, and honest quantification of non-additive residual variance.
  5. Local-window-only replication and 2D parallel analogy arrow projections.
  6. Hypothesis B Semitic root-and-pattern falsification: 5,000-perm C/V decoupling
     across 3 partitions, Semitic positive control recovery (DDI > +5 bits) vs
     Codex near-zero symmetric DDI, and unbiased jackknife 95% CI centering.
  7. Complete 5-archetype typological comparison, exact 4-slot orthogonality
     identities, Isolating Analytic falsification, and sorted distance ranking.
  8. High-res non-blank PIL plates (>= 1800px wide, std > 15.0) & zero .tmp files.
  9. Complete scientific report LULLIAN_VECTOR_ALGEBRA_V12.md.
 10. Zero forbidden-term firewall hits across all owned files using
     tests.test_atlas._forbidden_patterns().
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.lullian_vectors_v12 import (
    ARCHETYPE_META,
    OUT_JSON,
    PLATE_ANALOGIES,
    PLATE_TYPOLOGY,
    SLOT_KEYS,
    TYPOLOGY_METRIC_KEYS,
    load_clean_corpus,
    load_flagged_word_ids,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = REPO_ROOT / "docs/phase_notes/LULLIAN_VECTOR_ALGEBRA_V12.md"
SRC_SCRIPT = REPO_ROOT / "src" / "lullian_vectors_v12.py"
THIS_TEST = Path(__file__).resolve()


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    """Independent reference implementation of Benjamini-Hochberg step-up FDR."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    q_ranked = [0.0] * m
    running = 1.0
    for rank_0 in range(m - 1, -1, -1):
        rank_1 = rank_0 + 1
        val = min(1.0, indexed[rank_0][1] * m / rank_1)
        running = min(running, val)
        q_ranked[rank_0] = running
    out = [0.0] * m
    for pos, (orig_idx, _) in enumerate(indexed):
        out[orig_idx] = q_ranked[pos]
    return out


class TestLullianVectorsV12(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/lullian_vectors_v12.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_decontamination_exact_186_excluded(self) -> None:
        audit = self.payload["corpus_audit"]
        self.assertEqual(audit["raw_total_words"], 36_002)
        self.assertEqual(audit["flagged_star_ids_loaded"], 186)
        self.assertEqual(audit["excluded_star_words"], 186)
        self.assertEqual(audit["clean_total_words"], 35_816)
        self.assertEqual(audit["n_pages"], 205)
        self.assertEqual(audit["total_clean_lines"], 7_265)
        self.assertEqual(audit["excluded_scan_range"], ["S184", "S206"])

        flagged = load_flagged_word_ids()
        self.assertEqual(len(flagged), 186)
        clean = load_clean_corpus()
        self.assertEqual(clean["clean_total_words"], 35_816)
        retained = {
            w["word_id"]
            for pg in clean["pages"]
            for ln in pg["lines"]
            for w in ln["words"]
        }
        self.assertEqual(len(retained & flagged), 0, "Star-box flagged word IDs leaked into clean corpus!")

    def test_02_ppmi_svd_and_minimal_pair_accounting(self) -> None:
        ha = self.payload["hypothesis_a"]
        es = ha["embedding_summary"]
        self.assertEqual(es["dim"], 32)
        self.assertEqual(es["min_freq"], 3)
        self.assertEqual(es["vocab_size"], 1657)
        self.assertGreater(es["token_coverage_rate"], 0.80)
        self.assertEqual(es["n_perm_shift"], 5000)

        gt = ha["global_totals"]
        self.assertEqual(gt["n_tested_swaps"], 249)
        self.assertEqual(len(ha["all_swaps"]), 249)
        self.assertEqual(
            gt["n_compositional_dual_fdr05"] + gt["n_macro_centroid_only"] + gt["n_null_no_shift"],
            gt["n_tested_swaps"],
        )
        self.assertEqual(
            gt["n_compositional_dual_fdr05"] + gt["n_macro_centroid_only"],
            gt["n_sig_freq_fdr05"],
        )

        # Exact per-slot swap counts sum to 249
        ss = ha["slot_summaries"]
        self.assertEqual(sum(ss[k]["n_tested_swaps"] for k in SLOT_KEYS), 249)
        self.assertEqual(ss["onset"]["n_tested_swaps"], 47)
        self.assertEqual(ss["tall"]["n_tested_swaps"], 16)
        self.assertEqual(ss["medial"]["n_tested_swaps"], 92)
        self.assertEqual(ss["terminal"]["n_tested_swaps"], 94)

        # Surface sensitivity check replicates dual-gate operators
        sc = ha["surface_sensitivity_check"]
        self.assertEqual(sc["vocab_size"], 1691)
        self.assertGreaterEqual(sc["n_compositional_dual_fdr05"], 50)

    def test_03_exact_bh_fdr_recomputation(self) -> None:
        # Family 1-3: Hypothesis A (freq_perm, base_cancel, retrieval_gain)
        fa = self.payload["hypothesis_a"]["fdr_families"]
        self.assertEqual(fa["n_tests"], 249)
        for pk, qk in [
            ("p_freq_perm", "q_bh_freq_perm"),
            ("p_base_cancel", "q_bh_base_cancel"),
            ("p_retrieval_gain", "q_bh_retrieval_gain"),
        ]:
            recomp = _independent_bh_fdr(fa[pk])
            max_diff = max(abs(a - b) for a, b in zip(recomp, fa[qk]))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in Hypothesis A {qk}: {max_diff}")

        # Family 4: Hypothesis B (60 Consonant/Vowel/Slot x Target MI permutation tests)
        fb = self.payload["hypothesis_b"]["consonant_vowel_decoupling"]["fdr_family"]
        self.assertEqual(fb["n_tests"], 60)
        recomp_b = _independent_bh_fdr(fb["p_values"])
        max_diff_b = max(abs(a - b) for a, b in zip(recomp_b, fb["q_values"]))
        self.assertLessEqual(max_diff_b, 1e-6, f"BH FDR mismatch in Hypothesis B: {max_diff_b}")

    def test_04_hypothesis_a_linear_subspace_and_partial_additivity(self) -> None:
        ha = self.payload["hypothesis_a"]
        gt = ha["global_totals"]
        self.assertGreaterEqual(gt["n_sig_freq_fdr05"], 90)
        self.assertGreaterEqual(gt["n_compositional_dual_fdr05"], 60)

        ss = ha["slot_summaries"]
        add_m = ha["additive_4slot_model"]
        for sk in SLOT_KEYS:
            self.assertGreater(ss[sk]["n_compositional_dual_fdr05"], 0, f"Slot {sk} has zero dual-gate operators")
            self.assertGreater(ss[sk]["mean_loo_pct_gain"], 0.01, f"Slot {sk} failed LOO pct gain")
            self.assertGreater(ss[sk]["mean_loo_cos_gain"], 0.01, f"Slot {sk} failed LOO cos gain")
            self.assertGreater(add_m["slot_ablations"][sk]["unique_delta_r2"], 0.005, f"Slot {sk} zero unique R^2")

        # Additive 4-slot R^2 is massively above permutation null yet far below pure matrix (<0.30)
        self.assertGreater(add_m["heldout_r2_4slot"], 0.08)
        self.assertLess(add_m["heldout_r2_4slot"], 0.30)
        self.assertGreater(add_m["z_vs_perm"], 20.0)
        self.assertLess(add_m["p_vs_perm"], 0.01)
        self.assertAlmostEqual(
            add_m["heldout_r2_4slot"] + add_m["non_additive_residual_variance_frac"],
            1.0,
            places=5,
        )

    def test_05_local_window_only_and_arrow_projections(self) -> None:
        ha = self.payload["hypothesis_a"]
        for sk in SLOT_KEYS:
            self.assertGreater(ha["slot_summaries"][sk]["mean_local_window_cos"], 0.01)
        arrows = ha["arrow_projections_2d"]
        self.assertEqual(len(arrows), 4)
        for ap in arrows:
            self.assertGreaterEqual(len(ap["arrows"]), 10)
            self.assertGreaterEqual(ap["frac_positive_dx"], 0.70)

    def test_06_hypothesis_b_semitic_templatic_falsification(self) -> None:
        hb = self.payload["hypothesis_b"]
        dec = hb["consonant_vowel_decoupling"]
        self.assertEqual(dec["n_perm_mi"], 5000)

        ddi_5v = dec["ddi_canonical_5v"]["ddi_per_bit_normalized"]
        ddi_sukh = dec["ddi_sukhotin"]["ddi_per_bit_normalized"]
        ddi_sem_ctrl = hb["archetypes"]["ARCH3_TEMPLATIC_SEMITIC"]["vector"]["templatic_ddi_norm"]

        # Positive control proves pipeline detects genuine Semitic root-and-pattern split
        self.assertGreater(ddi_sem_ctrl, 5.0)
        # Codex exhibits near-zero symmetric DDI across both partitions
        self.assertLess(abs(ddi_5v), 0.5)
        self.assertLess(abs(ddi_sukh), 0.5)

        # Jackknife 95% CI must cleanly bracket observed DDI & exclude Semitic control
        ci_lo, ci_hi = hb["codex_bootstrap_ci"]["ddi_norm_ci95"]
        self.assertLessEqual(ci_lo, ddi_5v)
        self.assertGreaterEqual(ci_hi, ddi_5v)
        self.assertLess(ci_hi, 1.5)

    def test_07_five_formal_archetypes_and_orthogonality(self) -> None:
        hb = self.payload["hypothesis_b"]
        orth = hb["slot_orthogonality"]
        self.assertAlmostEqual(
            orth["sum_H_bits"] - orth["H_joint_4d_bits"],
            orth["total_correlation_bits"],
            places=4,
        )
        self.assertAlmostEqual(
            orth["H_joint_4d_bits"] / orth["sum_H_bits"],
            orth["orthogonality_frac"],
            places=4,
        )
        self.assertGreater(orth["orthogonality_frac"], 0.70)

        archs = hb["archetypes"]
        self.assertEqual(len(archs), 5)
        for aid, _, _ in ARCHETYPE_META:
            self.assertIn(aid, archs)
            for mk in TYPOLOGY_METRIC_KEYS:
                self.assertIn(mk, archs[aid]["vector"])

        # Isolating analytic positive falsification
        self.assertLess(archs["ARCH5_ISOLATING_ANALYTIC"]["vector"]["minimal_pair_density"], 10.0)
        self.assertGreater(hb["codex_profile"]["vector"]["minimal_pair_density"], 100.0)

        # Distance ranking sorted strictly ascending
        dists = [r["std_euclidean_dist"] for r in hb["distance_ranking"]]
        self.assertEqual(len(dists), 5)
        self.assertEqual(dists, sorted(dists))

    def test_08_plates_high_res_non_blank_and_no_tmp(self) -> None:
        for plate_path in (PLATE_ANALOGIES, PLATE_TYPOLOGY):
            self.assertTrue(plate_path.exists(), f"Missing plate: {plate_path}")
            self.assertGreater(plate_path.stat().st_size, 50_000, f"Plate too small: {plate_path}")
            with Image.open(plate_path) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width < 1800px: {w}")
                self.assertGreaterEqual(h, 1200, f"Plate height < 1200px: {h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float64)
                self.assertGreater(float(arr.std()), 15.0, f"Plate appears blank/flat: {plate_path}")

        # Verify zero stale .tmp files in data/v12
        tmp_files = list((REPO_ROOT / "data" / "v12").glob("*.tmp"))
        self.assertEqual(tmp_files, [], f"Stale .tmp files found: {tmp_files}")

    def test_09_markdown_report_exists_and_complete(self) -> None:
        self.assertTrue(REPORT_MD.exists(), f"Missing report: {REPORT_MD}")
        text = REPORT_MD.read_text(encoding="utf-8")
        self.assertGreater(len(text), 6000, "LULLIAN_VECTOR_ALGEBRA_V12.md unexpectedly short")
        for token in (
            "35,816",
            "186",
            "249",
            "5,000",
            "p12_slot_vector_analogies.png",
            "p12_templatic_typology_map.png",
            "[T1]",
        ):
            self.assertIn(token, text, f"Missing key fact/reference in report: {token}")

    def test_10_zero_firewall_hits_all_owned_files(self) -> None:
        patterns = _forbidden_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD, THIS_TEST]
        violations: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
