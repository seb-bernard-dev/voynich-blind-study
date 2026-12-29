#!/usr/bin/env python3
"""Unit verification suite for Phase 11 Attack #2 (`slot-stego-breaker`).

Verifies:
  1. Exact star-box de-contamination (36,002 - 186 = 35,816 clean words; zero
     flagged word IDs retained).
  2. Complete extraction and accounting of all 8 primary sub-streams (S1..S8)
     plus companion channels (S2b, S5b, S6b, S6c) and planted positive control.
  3. Exact Benjamini-Hochberg step-up FDR recomputation across ALL FDR families
     in data/v11/slot_stego.json (max_diff <= 1e-6).
  4. Valid stochastic c. 1500 reference language models & natural-language
     cryptographic fingerprints.
  5. Planted synthetic single-slot steganography positive control recovery
     (high held-out gain, >= 90% key recovery, BH q < 0.05).
  6. Strict zero-leakage folio-grouped 80/20 split and honest [T1] falsification
     (0/27 manuscript tests pass stego gate; 0/27 beat Twin2 at FDR 0.05).
  7. Exact 4-Slot Semantic Payload Decomposition identities (marginal sum,
     unique leave-one-slot-out ablations, multi-slot synergy, all 4 slots pass
     BH q < 0.05, within-page > across-page).
  8. Per-Act and Per-Scribe stratification uniformity (no hidden single-Act
     or single-Scribe stego pocket).
  9. Crisp high-res non-blank PIL plates (>= 1800px wide, pixel std > 15.0)
     and zero stale .tmp files.
 10. Zero forbidden-term firewall hits across all owned files using
     tests.test_atlas._forbidden_patterns().
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.slot_stego_v11 import (
    OUT_JSON,
    PLATE_LANG_FIT,
    PLATE_SUBSTREAMS,
    _build_reference_texts_1500,
    bh_fdr,
    load_clean_corpus,
    load_flagged_word_ids,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORT_MD = REPO_ROOT / "docs/phase_notes/SLOT_STEGANOGRAPHY_CRYPTANALYSIS.md"
SRC_SCRIPT = REPO_ROOT / "src" / "slot_stego_v11.py"
THIS_TEST = Path(__file__).resolve()


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    """Independent reference implementation of Benjamini-Hochberg step-up FDR."""
    m = len(p_values)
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


class TestSlotStegoV11(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/slot_stego_v11.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_decontamination_exact_186_excluded(self) -> None:
        audit = self.payload["corpus_audit"]
        self.assertEqual(audit["raw_total_words"], 36_002)
        self.assertEqual(audit["flagged_star_ids_loaded"], 186)
        self.assertEqual(audit["excluded_star_words"], 186)
        self.assertEqual(audit["clean_total_words"], 35_816)
        self.assertEqual(audit["n_pages"], 205)

        # Independently verify clean loader retains zero flagged word_ids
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
        self.assertEqual(len(retained & flagged), 0, "Flagged star-box word IDs leaked into clean corpus!")

    def test_02_eight_primary_streams_and_companions_accounted(self) -> None:
        ss = self.payload["substreams"]
        primary_expected = [
            "S1_Onset",
            "S2_TallCore",
            "S3_MedialHead",
            "S4_Terminal",
            "S5_DeDriftedCoreChars",
            "S6_LineInitial_Only",
            "S7_WordInitialChar",
            "S8_WordFinalChar",
        ]
        prim_found = [k for k, v in ss.items() if v.get("is_primary_8")]
        self.assertEqual(sorted(prim_found), sorted(primary_expected))

        # Exact token and alphabet sanity
        self.assertEqual(ss["S1_Onset"]["alphabet_size"], 15)
        self.assertEqual(ss["S2_TallCore"]["alphabet_size"], 6)
        self.assertEqual(ss["S2b_TallCore_Pairs"]["alphabet_size"], 36)
        self.assertLessEqual(ss["S3_MedialHead"]["alphabet_size"], 21)
        self.assertEqual(ss["S4_Terminal"]["alphabet_size"], 21)
        self.assertEqual(ss["S7_WordInitialChar"]["n_tokens"], 35_816)
        self.assertEqual(ss["S8_WordFinalChar"]["n_tokens"], 35_816)
        self.assertEqual(ss["S7_WordInitialChar"]["alphabet_size"], 21)
        self.assertEqual(ss["S8_WordFinalChar"]["alphabet_size"], 21)
        self.assertIn("S5b_CoreCrossWord", ss)
        self.assertIn("S6b_LineInitial_OnsetTall", ss)
        self.assertIn("S6c_LineInitial_Core", ss)
        self.assertIn("CTRL_Planted_Stego", ss)

    def test_03_exact_bh_fdr_all_families(self) -> None:
        # Test helper itself on synthetic vector
        ps_test = [0.80, 0.001, 0.20, 0.01, 0.04]
        qs_got = bh_fdr(ps_test)
        qs_ref = _independent_bh_fdr(ps_test)
        for a, b in zip(qs_got, qs_ref):
            self.assertLessEqual(abs(a - b), 1e-9)

        # Recompute EVERY FDR family in data/v11/slot_stego.json (max_diff <= 1e-6)
        fams = [
            ("substream_H1_H2", self.payload["substream_fdr_families"]["H1_minus_H2"]["p_values"], self.payload["substream_fdr_families"]["H1_minus_H2"]["q_values"]),
            ("substream_JSD", self.payload["substream_fdr_families"]["bigram_asym_jsd"]["p_values"], self.payload["substream_fdr_families"]["bigram_asym_jsd"]["q_values"]),
            ("cross_word_lag_mi", self.payload["substream_fdr_families"]["cross_word_lag_mi"]["p_values"], self.payload["substream_fdr_families"]["cross_word_lag_mi"]["q_values"]),
            ("payload_rq_shuf", self.payload["payload_decomposition"]["fdr_family"]["p_values_rq_shuf"], self.payload["payload_decomposition"]["fdr_family"]["q_values_rq_shuf"]),
            ("payload_twin2", self.payload["payload_decomposition"]["fdr_family"]["p_values_twin2"], self.payload["payload_decomposition"]["fdr_family"]["q_values_twin2"]),
            ("mcmc_shuf", self.payload["mcmc_language_tournament"]["fdr_family_manuscript"]["p_values_vs_shuf"], self.payload["mcmc_language_tournament"]["fdr_family_manuscript"]["q_values_vs_shuf"]),
            ("mcmc_twin2", self.payload["mcmc_language_tournament"]["fdr_family_manuscript"]["p_values_vs_twin2"], self.payload["mcmc_language_tournament"]["fdr_family_manuscript"]["q_values_vs_twin2"]),
        ]
        for name, ps, qs in fams:
            self.assertGreater(len(ps), 0, f"Empty FDR family: {name}")
            self.assertEqual(len(ps), len(qs), f"Length mismatch in FDR family: {name}")
            ref_q = _independent_bh_fdr(ps)
            max_diff = max(abs(a - b) for a, b in zip(qs, ref_q))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {name}: max_diff={max_diff}")

    def test_04_reference_1500_language_models_valid(self) -> None:
        models = _build_reference_texts_1500()
        self.assertEqual(set(models.keys()), {"L1_SCHOLASTIC_1500", "L2_CISALPINE_1500", "L3_UPPER_ALPINE_1500"})
        for code, lm in models.items():
            self.assertEqual(lm["M"], 21)
            np.testing.assert_allclose(lm["p1"].sum(), 1.0, atol=1e-9)
            np.testing.assert_allclose(lm["T"].sum(axis=1), np.ones(21), atol=1e-9)
            d = self.payload["reference_languages_1500"][code]
            self.assertGreater(d["H1_minus_H2_excess"], 0.40)
            self.assertGreater(d["bigram_asym_jsd_excess"], 0.10)
            self.assertGreater(d["ic"], 0.065)
            self.assertLess(d["ic"], 0.095)

    def test_05_planted_positive_control_recovered(self) -> None:
        mcmc = self.payload["mcmc_language_tournament"]
        self.assertTrue(mcmc["planted_control_detected"])
        self.assertGreater(mcmc["planted_control_best_gain"], 0.40)
        ctrl_l1 = [
            r for r in mcmc["all_results"]
            if r["stream_id"] == "CTRL_Planted_Stego" and r["language_code"] == "L1_SCHOLASTIC_1500"
        ]
        self.assertEqual(len(ctrl_l1), 1)
        r = ctrl_l1[0]
        self.assertTrue(r["passes_natural_language_stego_gate"])
        self.assertLess(r["q_bh_vs_shuf"], 0.01)
        self.assertIsNotNone(r["planted_key_recovery_acc"])
        self.assertGreaterEqual(r["planted_key_recovery_acc"], 0.90)

    def test_06_folio_split_zero_leakage_and_honest_falsification(self) -> None:
        mcmc = self.payload["mcmc_language_tournament"]
        sp = mcmc["split"]
        self.assertEqual(sp["folio_overlap"], 0)
        self.assertEqual(sp["n_train_pages"] + sp["n_test_pages"], 205)
        self.assertEqual(mcmc["n_manuscript_tests"], 27)
        self.assertEqual(mcmc["n_pass_stego_gate_manuscript"], 0)
        self.assertEqual(mcmc["n_sig_vs_twin2_fdr005_manuscript"], 0)
        self.assertTrue(self.payload["headline_verdict"]["single_slot_stego_falsified"])
        # Every manuscript stream must honestly report negative held-out gain
        ms_rows = [r for r in mcmc["all_results"] if not r["is_control"]]
        self.assertEqual(len(ms_rows), 27)
        for r in ms_rows:
            self.assertLess(r["heldout_gain_bits_per_sym"], 0.0)

    def test_07_four_slot_payload_decomposition_identities(self) -> None:
        pd = self.payload["payload_decomposition"]
        self.assertGreater(pd["clean_stem_excess_bits_vs_rq_shuf"], 1400.0)
        self.assertGreater(pd["clean_tuple4d_excess_bits_vs_rq_shuf"], 1500.0)
        sd = pd["slot_decomposition"]
        self.assertEqual(len(sd), 4)
        # All 4 slots carry significant page-bound payload
        for s in sd:
            self.assertLess(s["q_bh_vs_rq_shuf"], 0.05)
            self.assertGreater(s["marginal_excess_bits"], 200.0)
            self.assertGreater(s["within_minus_across_bw"], 0.004)
        # Exact additive identity: sum(unique_ablation) + synergy == tuple4d
        uniq_sum = sum(s["unique_ablation_bits"] for s in sd)
        self.assertAlmostEqual(uniq_sum, pd["unique_4slot_ablation_sum_bits"], places=1)
        self.assertAlmostEqual(
            uniq_sum + pd["multislot_combinatorial_synergy_bits"],
            pd["clean_tuple4d_excess_bits_vs_rq_shuf"],
            places=1,
        )
        # Medial_Nucleus_Slot is the dominant marginal & unique contributor
        top_slot = max(sd, key=lambda x: x["marginal_excess_bits"])["slot_name"]
        self.assertEqual(top_slot, "Medial_Nucleus_Slot")
        self.assertEqual(self.payload["headline_verdict"]["top_payload_slot"], "Medial_Nucleus_Slot")

    def test_08_stratified_act_and_scribe_uniformity(self) -> None:
        strat = self.payload["stratified_diagnostics"]
        self.assertEqual(len(strat["by_act"]), 5)
        self.assertEqual(set(strat["by_scribe"].keys()), {"Q0", "Q1", "Q2"})
        single_slot_sids = ["S1_Onset", "S2_TallCore", "S3_MedialHead", "S4_Terminal", "S6_LineInitial_Only", "S7_WordInitialChar", "S8_WordFinalChar"]
        for act_lbl, smap in strat["by_act"].items():
            for sid in single_slot_sids:
                self.assertLess(smap[sid]["H1_minus_H2_mm_adj"], 0.10, f"Unexpected spike in {act_lbl}/{sid}")
        for q_lbl, smap in strat["by_scribe"].items():
            for sid in single_slot_sids:
                self.assertLess(smap[sid]["H1_minus_H2_mm_adj"], 0.10, f"Unexpected spike in {q_lbl}/{sid}")

    def test_09_plates_highres_nonblank_and_no_tmp(self) -> None:
        for p in (PLATE_SUBSTREAMS, PLATE_LANG_FIT):
            self.assertTrue(p.exists(), f"Missing plate {p}")
            self.assertGreater(p.stat().st_size, 150_000, f"Plate too small: {p}")
            with Image.open(p) as im:
                self.assertEqual(im.format, "PNG")
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width {w} < 1800px")
                self.assertGreaterEqual(h, 1100, f"Plate height {h} < 1100px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 15.0, f"Plate appears blank/flat: {p}")
        tmps = list((REPO_ROOT / "data" / "v11").glob("*.tmp"))
        self.assertEqual(tmps, [], f"Stale .tmp files left behind: {tmps}")

    def test_10_strict_firewall_zero_forbidden_terms(self) -> None:
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 4_000)
        patterns = _forbidden_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD, THIS_TEST]
        violations: list[str] = []
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            for lbl, pat in patterns:
                hit = pat.search(txt)
                if hit:
                    violations.append(f"{path.name}: {lbl} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall violations detected: {violations}")


if __name__ == "__main__":
    unittest.main()
