#!/usr/bin/env python3
"""Verification suite for Phase 13 Track #3 (`inverse-h2-decoder`):
Inverse-H2 Two-Layer De-Wrapper, Pure Layer-1 Conceptual Stream Extractor &
Hidden Multi-Word Procedure / Sub-Chapter Discovery.
"""

from __future__ import annotations

import json
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from src.nomenclator_1500_v11 import benjamini_hochberg_fdr
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_PY = REPO_ROOT / "src" / "inverse_h2_v13.py"
OUT_JSON = REPO_ROOT / "data" / "v13" / "inverse_h2.json"
REPORT_MD = REPO_ROOT / "docs/phase_notes/INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md"
TEST_PY = Path(__file__).resolve()
PLATE_1 = REPO_ROOT / "data" / "v13" / "plates" / "p13_inverse_h2_pipeline_and_gains.png"
PLATE_2 = REPO_ROOT / "data" / "v13" / "plates" / "p13_layer1_formula_clusters_and_chapters.png"

REQUIRED_WALKTHROUGH_SCANS = [
    "S004", "S115", "S133", "S145", "S158", "S159", "S163",
    "S184", "S190", "S196", "S198", "S200", "S201",
]


class TestInverseH2V13(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_decontamination_exact_186_and_35816(self) -> None:
        dc = self.payload["decontamination"]
        self.assertEqual(dc["flagged_word_ids_excluded"], 186)
        self.assertEqual(dc["raw_total_before"], 36002)
        self.assertEqual(dc["raw_clean_tokens"], 35816)
        self.assertEqual(dc["core_clean_tokens"], 35816)
        self.assertEqual(dc["n_pages"], 205)
        self.assertEqual(dc["n_lines"], 7265)

    def test_02_empirical_echo_excess_and_honest_nulls(self) -> None:
        emp = self.payload["empirical_layer2"]
        self.assertEqual(emp["n_perms_echo"], 5000)
        by_g = {r["group"]: r for r in emp["echo_by_stratum"]}
        # Whole codex Onset & Terminal echo must be strongly positive & FDR-significant
        self.assertGreater(by_g["ALL"]["onset_all"]["z_score"], 4.0)
        self.assertLess(by_g["ALL"]["onset_all"]["q_value"], 0.01)
        self.assertGreater(by_g["ALL"]["terminal_non_none"]["z_score"], 4.0)
        self.assertLess(by_g["ALL"]["terminal_non_none"]["q_value"], 0.01)
        # Scribe Q1 and Act V must be strongly significant
        self.assertLess(by_g["Q1"]["onset_all"]["q_value"], 0.01)
        self.assertLess(by_g["Act V"]["terminal_non_none"]["q_value"], 0.01)
        # Line-zone boundary envelopes must contain significant OPEN & CLOSE rules
        lz = emp["line_zone_envelopes"]
        self.assertGreaterEqual(sum(1 for r in lz["open_initial_2g"] if r["significant_q05"] and r["log2_or"] > 0), 10)
        self.assertGreaterEqual(sum(1 for r in lz["close_final_2g"] if r["significant_q05"] and r["log2_or"] > 0), 10)

    def test_03_benchmark1_compression_and_jsd_collapse(self) -> None:
        st = self.payload["benchmarks_1_2"]["streams"]
        raw, p4, l1 = st["raw_v4"], st["phase4_core"], st["inverse_h2_l1"]
        # Strict compression vs Raw AND vs Phase 4
        self.assertLess(l1["n_types"], p4["n_types"])
        self.assertLess(l1["n_types"], raw["n_types"] * 0.75)
        self.assertLess(l1["n_hapax"], p4["n_hapax"])
        # All 10/10 G0-G4 JSD pairs strictly lower on L1 than BOTH Raw and Phase 4
        for pk in raw["g0_g4_pair_jsd"]:
            self.assertLess(l1["g0_g4_pair_jsd"][pk], raw["g0_g4_pair_jsd"][pk], f"{pk} vs raw")
            self.assertLess(l1["g0_g4_pair_jsd"][pk], p4["g0_g4_pair_jsd"][pk], f"{pk} vs phase4")
        # Inter-scribe Q0 vs Q1 JSD strictly collapses
        self.assertLess(l1["q0_q1_jsd"], p4["q0_q1_jsd"])
        self.assertLess(l1["q0_q1_jsd"], raw["q0_q1_jsd"] * 0.78)
        self.assertEqual(self.payload["headline_verdict"]["g0_g4_pairs_sig_collapsed_vs_raw"], 10)
        self.assertEqual(self.payload["headline_verdict"]["g0_g4_pairs_sig_collapsed_vs_p4"], 10)

    def test_04_anti_overstripping_semantic_retention_and_cross_act_gain(self) -> None:
        st = self.payload["benchmarks_1_2"]["streams"]
        raw, p4, l1, ov = st["raw_v4"], st["phase4_core"], st["inverse_h2_l1"], st["overstripped_nucleus_ctrl"]
        # Cross-Act Jaccard strictly improves on all 3 pairs vs BOTH Raw and Phase 4
        for ck in ("ActI_ActV", "ActIII_ActV", "ActII_ActIV"):
            self.assertGreater(l1["cross_act_jaccard"][ck], p4["cross_act_jaccard"][ck])
            self.assertGreater(l1["cross_act_jaccard"][ck], raw["cross_act_jaccard"][ck])
        # Anti-overstripping: L1 preserves/improves Act Macro-F1 & Page-ID MRR vs Raw and retains >> RQ-SHUF Cache-LM vs overstripped ctrl
        self.assertTrue(self.payload["headline_verdict"]["anti_overstripping_pass"])
        self.assertGreaterEqual(l1["anti_overstripping"]["act_macro_f1"], raw["anti_overstripping"]["act_macro_f1"])
        self.assertGreaterEqual(l1["anti_overstripping"]["page_id_mrr"], raw["anti_overstripping"]["page_id_mrr"] - 0.01)
        self.assertGreater(l1["anti_overstripping"]["page_id_mrr"], p4["anti_overstripping"]["page_id_mrr"])
        # RQ-SHUF Cache-LM remains strongly positive & significant (z > 10) and retains >= 85% of Raw (beating overstripped ctrl!)
        self.assertGreater(l1["rq_cache_lm"]["cache_z"], 10.0)
        self.assertGreaterEqual(l1["rq_cache_lm"]["cache_excess_bits"], 0.85 * raw["rq_cache_lm"]["cache_excess_bits"])
        self.assertGreater(l1["rq_cache_lm"]["cache_excess_bits"], ov["rq_cache_lm"]["cache_excess_bits"])

    def test_05_benchmark3_formulas_and_benchmark4_chapters(self) -> None:
        b3 = self.payload["benchmark3_formulas"]
        sc = b3["summary_counts"]
        self.assertGreater(sc["l1_3gram_df_ge2_all"], sc["phase4_3gram_df_ge2_all"])
        self.assertGreater(sc["l1_3gram_df_ge2_all"], sc["raw_3gram_df_ge2_all"])
        self.assertGreaterEqual(sc["l1_skel_3gram_brand_new_df_ge4_nontrivial"], 8)
        self.assertGreater(len(b3["l1_stem_skeleton_3grams_df_ge4"]), 10)

        b4 = self.payload["benchmark4_chapters"]
        w8 = b4["l1_W8"]
        self.assertEqual(w8["n_perms"], 10000)
        self.assertGreaterEqual(w8["n_significant_peaks_q05"], 3)
        # Exact Quire 13 (84v|85r) Switchboard boundary must be detected in Act III
        peak_pairs = {(p["scan_left"], p["scan_right"]) for p in w8["significant_peaks"]}
        self.assertIn(("S155", "S156"), peak_pairs)

    def test_06_walkthroughs_25plus_and_all_named_folios(self) -> None:
        wts = self.payload["walkthroughs"]
        self.assertGreaterEqual(len(wts), 25)
        wt_ids = {w["scan_id"] for w in wts}
        for req in REQUIRED_WALKTHROUGH_SCANS:
            self.assertIn(req, wt_ids, f"Missing required walkthrough scan: {req}")
        act_counts = Counter(w["act"] for w in wts)
        for act in ("Act I", "Act II", "Act III", "Act IV", "Act V"):
            self.assertGreaterEqual(act_counts[act], 5, f"Expected >=5 walkthroughs in {act}")
        for w in wts:
            self.assertGreater(len(w["lines"]), 0)
            for ln in w["lines"]:
                self.assertGreater(len(ln["tokens"]), 0)

    def test_07_bh_fdr_independent_recomputation_max_diff_1e6(self) -> None:
        fams = self.payload["fdr_families"]
        self.assertGreaterEqual(len(fams), 7)
        max_diff = 0.0
        for fname, records in fams.items():
            self.assertGreater(len(records), 0, f"Empty FDR family: {fname}")
            pvals = [float(r["p_value"]) for r in records]
            stored_q = [float(r["q_value"]) for r in records]
            recomp_q = benjamini_hochberg_fdr(pvals)
            for sq, rq in zip(stored_q, recomp_q):
                diff = abs(sq - rq)
                if diff > max_diff:
                    max_diff = diff
        self.assertLessEqual(max_diff, 1e-6, f"BH FDR recomputation mismatch: max_diff={max_diff}")

    def test_08_zero_firewall_hits_across_all_owned_files(self) -> None:
        patterns = _forbidden_patterns()
        targets = [SRC_PY, OUT_JSON, REPORT_MD, TEST_PY]
        violations: list[str] = []
        for path in targets:
            self.assertTrue(path.exists(), f"Missing owned file: {path}")
            txt = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(txt)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall violations: {violations}")

    def test_09_plates_exist_high_res_and_non_blank(self) -> None:
        for p in (PLATE_1, PLATE_2):
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Plate unexpectedly small: {p}")
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2000, f"Plate width < 2000px: {w}")
                self.assertGreaterEqual(h, 1200, f"Plate height < 1200px: {h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float64)
                self.assertGreater(float(arr.std()), 15.0, f"Plate appears blank/low-contrast: {p}")


if __name__ == "__main__":
    unittest.main()
