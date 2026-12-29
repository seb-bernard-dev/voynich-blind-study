#!/usr/bin/env python3
"""Verification suite for Phase 12 Frontier #3 (`stroke-abugida`):
Sub-Glyph Stroke-Primitive & Featural Abugida Decomposition of K = 21
+ 438 Boolean Rules Collapse Test.

Verifies:
  1. Exact star-box de-contamination (36,002 - 186 = 35,816 clean words; zero
     flagged word IDs retained across 205 pages).
  2. Complete analysis of all 21 frozen glyphs (G01..G21), skeleton topology,
     NMF M=6..9 reconstruction fidelity, M=8 active primitives, and minimal pairs.
  3. Test 1 Featural-Script Law (10,000 permutations) + all 4 confounder
     controls (tall-stratified, non-tall 15, high-freq non-tall core, and
     high-vs-low OCR confidence split).
  4. Independent Benjamini-Hochberg step-up FDR recomputation across ALL 5 FDR
     families in data/v12/stroke_abugida.json (max_diff <= 1e-6).
  5. Test 2 exact 438 Phase 4 Boolean rules reproduction + 35,816 clean-corpus
     invariance + 5,000-partition random equal-sized controls + binary NMF-8
     stroke-primitive laws audit.
  6. Test 3 Base-Stroke Skeleton Stream (K_base = 8..13) cryptanalytic profile
     & held-out 80/20 folio-split c. 1500 language MCMC (1,000 shuffled nulls).
  7. High-res non-blank PIL plates (>= 1800px wide, pixel std > 15.0) and zero
     stale .tmp files.
  8. Zero forbidden-term firewall hits across all owned files via
     tests.test_atlas._forbidden_patterns().
  9. Complete scientific report consistency with JSON outputs.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.slot_stego_v11 import load_clean_corpus, load_flagged_word_ids
from src.stroke_abugida_v12 import OUT_JSON, PLATE_COLLAPSE, PLATE_PRIMITIVES
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_FILE = REPO_ROOT / "src" / "stroke_abugida_v12.py"
REPORT_MD = REPO_ROOT / "docs/phase_notes/STROKE_ABUGIDA_DECOMPOSITION_V12.md"
THIS_TEST = Path(__file__).resolve()


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    """Independent reference Benjamini-Hochberg step-up adjusted q-values."""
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


class TestStrokeAbugidaV12(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run python3 -m src.stroke_abugida_v12 first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_decontamination_exact_186_excluded(self) -> None:
        audit = self.payload["corpus_audit"]
        self.assertEqual(audit["raw_total_words"], 36_002)
        self.assertEqual(audit["flagged_star_ids_loaded"], 186)
        self.assertEqual(audit["excluded_star_words"], 186)
        self.assertEqual(audit["clean_total_words"], 35_816)
        self.assertEqual(audit["n_pages"], 205)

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
        self.assertEqual(len(retained & flagged), 0, "Flagged star-box word IDs leaked into clean corpus")

    def test_02_all_21_glyphs_and_nmf_primitives_analyzed(self) -> None:
        sd = self.payload["stroke_primitive_decomposition"]
        recs = sd["glyph_records"]
        self.assertEqual(len(recs), 21)
        self.assertEqual([r["gid"] for r in recs], [f"G{i:02d}" for i in range(1, 22)])

        for r in recs:
            sk = r["skeleton_metrics"]
            self.assertGreater(sk["skeleton_length_px"], 10)
            self.assertGreater(sk["ink_area_ratio"], 0.05)
            self.assertEqual(len(r["nmf8_weights"]), 8)
            self.assertEqual(len(r["nmf8_binary"]), 8)
            self.assertGreaterEqual(sum(r["nmf8_binary"]), 1)

        grid = sd["nmf_grid"]
        for m in ("6", "7", "8", "9"):
            self.assertIn(m, grid)
        self.assertLess(grid["6"]["r2"], grid["8"]["r2"])
        self.assertGreaterEqual(grid["8"]["r2"], 0.85)
        self.assertGreaterEqual(grid["8"]["cosine"], 0.95)
        self.assertEqual(grid["8"]["zero_primitive_glyphs"], 0)
        self.assertEqual(len(sd["primitives"]), 8)
        self.assertGreaterEqual(len(sd["minimal_pairs"]), 10)

    def test_03_featural_script_mantel_and_confounder_controls(self) -> None:
        t1 = self.payload["test1_featural_script_law"]
        self.assertEqual(t1["n_perm"], 10_000)
        self.assertTrue(t1["featural_script_law_confirmed"])
        by_id = {t["test_id"]: t for t in t1["tests"]}

        main = by_id["T1_vis_comb_vs_ctx_ppmi"]
        self.assertGreater(main["pearson_r"], 0.35)
        self.assertGreater(main["spearman_rho"], 0.35)
        self.assertLess(main["q_bh"], 0.01)

        # Confounder controls must all pass
        self.assertLess(by_id["C1_tall_stratified_ctx_ppmi"]["q_bh"], 0.01)
        self.assertLess(by_id["C2_nontall_15_ctx_ppmi"]["q_bh"], 0.01)
        self.assertLess(by_id["C3_nontall_core_11_ctx_ppmi"]["q_bh"], 0.05)

        ocr = t1["ocr_confidence_split"]
        self.assertTrue(ocr["hi_beats_lo_falsifies_ocr_artifact"])
        self.assertGreater(ocr["hi_r"], ocr["lo_r"])

    def test_04_exact_bh_fdr_recomputation_all_families(self) -> None:
        families = [
            ("test1_mantel", self.payload["test1_featural_script_law"]["fdr_family"]),
            ("test2_collapse", self.payload["test2_boolean_rule_collapse"]["fdr_family"]),
            ("test3_mcmc", self.payload["test3_base_stroke_skeleton"]["fdr_families"]["mcmc_language_fit"]),
            ("test3_drop", self.payload["test3_base_stroke_skeleton"]["fdr_families"]["stream_h1_minus_h2"]),
            ("test3_xwmi", self.payload["test3_base_stroke_skeleton"]["fdr_families"]["stream_cross_word_mi"]),
        ]
        for name, fam in families:
            p_vals = fam["p_values"]
            q_stored = fam["q_values"]
            self.assertGreater(len(p_vals), 0, f"Empty FDR family: {name}")
            self.assertEqual(len(p_vals), len(q_stored), f"Length mismatch in {name}")
            q_ref = _independent_bh_fdr(p_vals)
            max_diff = max(abs(a - b) for a, b in zip(q_stored, q_ref))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {name}: max_diff={max_diff}")

    def test_05_boolean_rule_collapse_438_and_5000_perms(self) -> None:
        t2 = self.payload["test2_boolean_rule_collapse"]
        self.assertEqual(t2["n_perm"], 5_000)
        self.assertEqual(t2["phase4_rules_reproduced"], 438)
        self.assertEqual(t2["phase4_unique_forbidden_cells"], 273)
        self.assertEqual(t2["clean_corpus_rules_invariance"]["clean_unique_forbidden_cells"], 273)
        self.assertEqual(len(t2["stroke_family_partitions"]), 5)
        self.assertEqual([p["K_base"] for p in t2["stroke_family_partitions"]], [8, 9, 10, 11, 12])
        self.assertFalse(t2["collapse_into_lt25_stroke_laws_confirmed"])
        for pr in t2["stroke_family_partitions"]:
            self.assertLess(pr["top24_coverage_pct"], 25.0)
            self.assertGreaterEqual(pr["metrics"]["mdl_bits_saved"]["q_bh"], 0.05)
            self.assertGreaterEqual(pr["metrics"]["top24_laws_cov"]["q_bh"], 0.05)

    def test_06_base_stroke_skeleton_stream_and_mcmc(self) -> None:
        t3 = self.payload["test3_base_stroke_skeleton"]
        self.assertEqual(t3["n_shuf_diag"], 1_000)
        self.assertEqual(t3["n_shuf_mcmc"], 1_000)
        self.assertEqual(t3["folio_split"]["train_pages"] + t3["folio_split"]["test_pages"], 205)
        self.assertTrue(t3["folio_split"]["zero_folio_overlap"])
        self.assertFalse(t3["hidden_phonetic_base_layer_confirmed"])

        by_id = {s["stream_id"]: s for s in t3["streams"]}
        k21_drop = by_id["K21_Full_Surface"]["H1_minus_H2_excess"]
        for kb in (8, 9, 10, 11, 12, 13):
            sid = f"K{kb:02d}_Skeleton_Surface"
            self.assertIn(sid, by_id)
            self.assertEqual(by_id[sid]["alphabet_size"], kb)
            self.assertLess(by_id[sid]["H1_minus_H2_excess"], k21_drop)

        fdr_m = t3["fdr_families"]["mcmc_language_fit"]
        self.assertEqual(fdr_m["n_skeleton_pass_gate"], 0)
        self.assertEqual(fdr_m["n_skeleton_positive_gain"], 0)

    def test_07_plates_high_res_non_blank_and_no_stale_tmp(self) -> None:
        for p in (PLATE_PRIMITIVES, PLATE_COLLAPSE):
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            im = Image.open(p).convert("RGB")
            w, h = im.size
            self.assertGreaterEqual(w, 1800, f"Plate too narrow ({w}px): {p}")
            self.assertGreaterEqual(h, 1000, f"Plate too short ({h}px): {p}")
            arr = np.asarray(im, dtype=np.float64)
            self.assertGreater(float(arr.std()), 15.0, f"Plate appears blank/low-contrast: {p}")

        stale_tmps = list((REPO_ROOT / "data" / "v12").glob("*.tmp"))
        self.assertEqual(stale_tmps, [], f"Stale .tmp files found: {stale_tmps}")

    def test_08_zero_firewall_forbidden_terms(self) -> None:
        patterns = _forbidden_patterns()
        owned_text_files = [SRC_FILE, OUT_JSON, REPORT_MD, THIS_TEST]
        for fpath in owned_text_files:
            self.assertTrue(fpath.exists(), f"Missing owned file: {fpath}")
            txt = fpath.read_text(encoding="utf-8")
            hits: list[tuple[str, str]] = []
            for label, pat in patterns:
                m = pat.search(txt)
                if m:
                    hits.append((label, m.group(0)))
            self.assertEqual(hits, [], f"Firewall forbidden-term hit(s) in {fpath.name}: {hits}")

    def test_09_report_markdown_completeness_and_verdicts(self) -> None:
        self.assertTrue(REPORT_MD.exists(), f"Missing report: {REPORT_MD}")
        txt = REPORT_MD.read_text(encoding="utf-8")
        self.assertGreater(len(txt), 3_000)
        self.assertIn("35,816", txt)
        self.assertIn("438", txt)
        self.assertIn("10,000", txt)
        self.assertIn("5,000", txt)
        sv = self.payload["synthesis_verdict"]
        self.assertEqual(sv["t1_featural_script_law"], "CONFIRMED")
        self.assertEqual(sv["t1_boolean_rules_collapse_lt25"], "FALSIFIED")
        self.assertEqual(sv["t1_hidden_phonetic_abugida_base"], "FALSIFIED")


if __name__ == "__main__":
    unittest.main()
