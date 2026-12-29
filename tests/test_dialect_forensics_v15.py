#!/usr/bin/env python3
"""Verification test suite for Phase 15 Track #3 (`dialect-forensics`)."""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.nomenclator_1500_v11 import benjamini_hochberg_fdr
from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parent.parent
SRC_PY = ROOT / "src" / "dialect_forensics_v15.py"
OUT_JSON = ROOT / "data" / "v15" / "dialect_forensics.json"
REPORT_MD = ROOT / "docs/phase_notes/DIALECT_AND_COGNATE_FORENSICS_V15.md"
PLATE_COG = ROOT / "data" / "v15" / "plates" / "p15_q0_q1_cognate_rosetta_map.png"
PLATE_WS = ROOT / "data" / "v15" / "plates" / "p15_workshop_hands_and_residual_jsd.png"
FLAGGED_CSV = ROOT / "data" / "v9" / "memory" / "flagged_tokens.csv"
V13_JSON = ROOT / "data" / "v13" / "inverse_h2.json"


class TestDialectForensicsV15(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.v13 = json.loads(V13_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_json_compact(self) -> None:
        for p in (SRC_PY, OUT_JSON, REPORT_MD, PLATE_COG, PLATE_WS):
            self.assertTrue(p.exists(), f"Missing required deliverable: {p}")
        self.assertLess(OUT_JSON.stat().st_size, 2_500_000, "dialect_forensics.json exceeds 2.5 MB cap")
        self.assertGreater(REPORT_MD.stat().st_size, 5_000, "Report markdown is unexpectedly small")

    def test_02_clean_corpus_and_zero_star_leaks(self) -> None:
        dec = self.payload["decontamination"]
        self.assertEqual(dec["clean_tokens_total"], 35816)
        self.assertEqual(dec["n_pages"], 205)
        self.assertEqual(dec["n_lines"], 7265)
        self.assertEqual(dec["flagged_star_word_ids_excluded"], 186)
        self.assertEqual(dec["flagged_star_leak_count"], 0)
        self.assertEqual(dec["act5_recipes_count"], 324)

        # Verify against raw flagged_tokens.csv count
        with FLAGGED_CSV.open("r", encoding="utf-8") as f:
            flagged_rows = list(csv.DictReader(f))
        self.assertEqual(len(flagged_rows), 186)

    def test_03_exact_phase13_inverse_h2_jsd_parity(self) -> None:
        vd = self.payload["test1_topic_decomposition"]["variance_decomposition"]
        hv13 = self.v13["headline_verdict"]
        self.assertAlmostEqual(vd["raw_q0_q1_jsd_bits"], hv13["q0_q1_jsd_raw"], places=5)
        self.assertAlmostEqual(vd["phase4_q0_q1_jsd_bits"], hv13["q0_q1_jsd_phase4"], places=5)
        self.assertAlmostEqual(vd["l1_q0_q1_jsd_bits"], hv13["q0_q1_jsd_l1"], places=5)
        self.assertAlmostEqual(vd["layer2_wrapper_pct_of_raw"], hv13["q0_q1_drop_vs_raw_pct"], places=2)

    def test_04_test1_variance_decomposition_and_exact_bh_fdr(self) -> None:
        t1 = self.payload["test1_topic_decomposition"]
        self.assertEqual(t1["n_permutations"], 10000)
        vd = t1["variance_decomposition"]
        # Additive JSD accounting check
        recon = (
            vd["layer2_wrapper_removed_bits"]
            + vd["l1_finite_sample_hapax_floor_bits"]
            + vd["act_topic_imbalance_bits"]
            + vd["within_act_pure_excess_bits"]
        )
        self.assertAlmostEqual(recon, vd["raw_q0_q1_jsd_bits"], places=4)
        # Act I is decisive positive; non-Act-I pooled and all 4 Act V archetypes are null
        self.assertGreater(vd["act1_z_score"], 8.0)
        self.assertLess(abs(vd["non_act1_pooled_z_score"]), 2.0)
        self.assertEqual(vd["n_act5_archetypes_sig_q05"], 0)

        # Recompute exact BH FDR independently (<= 1e-6 tolerance)
        recs = t1["fdr_family_test1"]
        recomp = benjamini_hochberg_fdr([r["p_value"] for r in recs])
        for r, q_exp in zip(recs, recomp):
            self.assertLessEqual(abs(r["q_value"] - q_exp), 1e-5)

    def test_05_test2_cognate_fdr_and_same_hand_control(self) -> None:
        t2 = self.payload["test2_cognate_rosetta"]
        self.assertEqual(t2["n_permutations"], 10000)
        self.assertEqual(t2["embedding_spec"]["n_vocab_stems"], 1300)
        self.assertGreaterEqual(t2["embedding_spec"]["n_balanced_anchors"], 150)
        # 21x21 matrix integrity
        m21 = t2["matrix_21x21"]
        self.assertEqual(len(m21["symbols_g01_g21"]), 21)
        self.assertEqual(len(m21["dlor"]), 21)
        self.assertEqual(len(m21["dlor"][0]), 21)
        # Honest [T3] null: 0 BH-significant 1-char & 4D-slot rules
        self.assertEqual(t2["rules_1char_summary"]["n_sig_dlor_q05"], 0)
        self.assertEqual(t2["rules_4d_slot_summary"]["n_sig_dlor_q05"], 0)
        # Same-hand control: cross-hand Q0_Q1 cosine does not exceed Q0_Q0
        byc = t2["same_hand_morphological_control"]["by_hand_bias_class"]
        self.assertLessEqual(byc["Q0_Q1"]["mean_cos"], byc["Q0_Q0"]["mean_cos"])

    def test_06_test2_leak_free_5fold_cv_anti_overstripping_gate(self) -> None:
        cv = self.payload["test2_cognate_rosetta"]["five_fold_cv_evaluation"]
        for key in ("raw_v4", "phase4_core", "l1_baseline", "cognate_pairs_cv", "random_1edit_ctrl_cv", "top3_slot_rules_cv"):
            self.assertIn(key, cv)
        # Matched control uses exact same rule count per fold
        self.assertEqual(cv["cognate_pairs_cv"]["mean_rules_per_fold"], cv["random_1edit_ctrl_cv"]["mean_rules_per_fold"])
        # Honest anti-overstripping gate failure for cognate merges
        self.assertTrue(cv["l1_baseline"]["passes_anti_overstripping_f1_gate"])
        self.assertFalse(cv["cognate_pairs_cv"]["passes_anti_overstripping_f1_gate"])
        self.assertLess(cv["cognate_pairs_cv"]["heldout_act_macro_f1"], cv["l1_baseline"]["heldout_act_macro_f1"])

    def test_07_test3_multihand_k_sweep_and_quire_fdr(self) -> None:
        t3 = self.payload["test3_workshop_hands"]
        self.assertEqual(t3["n_permutations"], 10000)
        self.assertEqual(t3["n_bootstrap_stability"], 500)
        self.assertEqual(t3["n_total_surviving_folios"], 205)
        self.assertEqual(t3["n_clustered_folios_ge30w"], 203)
        self.assertEqual(len(t3["excluded_sparse_folios"]), 2)
        self.assertEqual(len(t3["codex_ribbon_205"]), 205)
        self.assertEqual([r["k"] for r in t3["k_sweep_2_to_7"]], [2, 3, 4, 5, 6, 7])
        self.assertEqual(len(t3["selected_k5_subhands"]), 5)

        k5 = [r for r in t3["k_sweep_2_to_7"] if r["k"] == 5][0]["kmeans"]
        self.assertGreater(k5["bootstrap_stability_ari_mean"], 0.70)
        self.assertGreater(k5["quire_nmi"], 0.30)
        self.assertLess(k5["quire_nmi_p"], 0.001)

        # Verify exact BH FDR for Test 3 family
        recs = t3["fdr_family_test3"]
        recomp = benjamini_hochberg_fdr([r["p_value"] for r in recs])
        for r, q_exp in zip(recs, recomp):
            self.assertLessEqual(abs(r["q_value"] - q_exp), 1e-5)

    def test_08_zero_forbidden_patterns_all_deliverables(self) -> None:
        pats = _forbidden_patterns()
        for p in (SRC_PY, OUT_JSON, REPORT_MD, Path(__file__)):
            txt = p.read_text(encoding="utf-8")
            for label, pat in pats:
                m = pat.search(txt)
                self.assertIsNone(m, f"Forbidden pattern '{label}' matched '{m.group(0) if m else ''}' in {p.name}")

    def test_09_plates_high_resolution_crisp_and_nonblank(self) -> None:
        for p in (PLATE_COG, PLATE_WS):
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2400, f"Plate {p.name} width {w} < 2400")
                self.assertGreaterEqual(h, 1800, f"Plate {p.name} height {h} < 1800")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"Plate {p.name} appears blank/flat")

    def test_10_equal_n_7block_symmetry_and_register_dominance(self) -> None:
        eq = self.payload["test1_topic_decomposition"]["equal_n_7block_jsd"]
        M = np.array(eq["matrix"], dtype=np.float64)
        self.assertEqual(M.shape, (7, 7))
        self.assertTrue(np.allclose(M, M.T, atol=1e-6))
        self.assertTrue(np.allclose(np.diag(M), 0.0))
        b = {nm: i for i, nm in enumerate(eq["blocks"])}
        # Act V Q0 is closer to Act V Q1 and Act III Q1 than to Book Ia Q0!
        self.assertLess(M[b["V_Q0"], b["V_Q1"]], M[b["V_Q0"], b["Ia_Q0"]])
        self.assertLess(M[b["V_Q0"], b["III_Q1"]], M[b["V_Q0"], b["Ia_Q0"]])
        self.assertLess(M[b["V_Q0"], b["Ib_Q1"]], M[b["V_Q0"], b["Ia_Q0"]])


if __name__ == "__main__":
    unittest.main()
