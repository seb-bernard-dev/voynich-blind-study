"""Unit and calibration tests for generative_mechanics and mechanism_tests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from generative_mechanics import (
    adjusted_rand_index,
    analyze_edit_mutation_cascades,
    analyze_line_packets,
    analyze_positional_slot_automaton,
    analyze_regime_phase_map,
    benjamini_hochberg,
    levenshtein_distance,
    render_jsd_regime_plate,
    render_mutation_cascade_plate,
    render_slot_automaton_plate,
    write_json_atomic,
)
from mechanism_tests import (
    CLASS_LABELS,
    extract_scorecard_metrics,
    generate_synthetic_mechanism,
    render_mechanism_scorecard_plate,
    score_against_mechanism_classes,
)


class TestCoreMathUtilities(unittest.TestCase):
    def test_levenshtein_exact_and_metric_properties(self) -> None:
        self.assertEqual(levenshtein_distance([], []), 0)
        self.assertEqual(levenshtein_distance(["R01", "R02"], []), 2)
        self.assertEqual(levenshtein_distance(["R01", "R02", "R03"], ["R01", "R04", "R03"]), 1)
        self.assertEqual(levenshtein_distance(["R01", "R02"], ["R02", "R01"]), 2)
        a, b, c = ["R00", "R01", "R02"], ["R00", "R03", "R02", "R04"], ["R05", "R03", "R04"]
        self.assertEqual(levenshtein_distance(a, b), levenshtein_distance(b, a))
        self.assertLessEqual(
            levenshtein_distance(a, c),
            levenshtein_distance(a, b) + levenshtein_distance(b, c),
        )

    def test_benjamini_hochberg_adjustment(self) -> None:
        pvals = [0.001, 0.04, 0.02, 0.50]
        qvals = benjamini_hochberg(pvals)
        self.assertEqual(len(qvals), 4)
        self.assertAlmostEqual(qvals[0], 0.004, places=6)
        # Ranks: 0.001 (1), 0.02 (2), 0.04 (3), 0.50 (4)
        # Raw BH: 0.004, 0.04, 0.05333, 0.50
        self.assertAlmostEqual(qvals[2], 0.04, places=6)
        self.assertAlmostEqual(qvals[1], 0.04 * 4 / 3, places=6)
        self.assertAlmostEqual(qvals[3], 0.50, places=6)
        for q in qvals:
            self.assertGreaterEqual(q, 0.0)
            self.assertLessEqual(q, 1.0)

    def test_write_json_atomic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "out.json"
            payload = {"alpha": 1, "beta": [2, 3]}
            write_json_atomic(p, payload)
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), payload)


class TestPositionalSlotAutomaton(unittest.TestCase):
    def test_rigid_slot_template_vs_free_order(self) -> None:
        rng = np.random.default_rng(123)
        p1 = [f"R{i:02d}" for i in range(6)]
        p2 = [f"R{i:02d}" for i in range(6, 12)]
        p3 = [f"R{i:02d}" for i in range(12, 18)]

        rigid_toks = []
        shuf_toks = []
        for idx in range(600):
            w = [str(rng.choice(p1)), str(rng.choice(p2)), str(rng.choice(p3))]
            rigid_toks.append({"token_id": f"T{idx}", "context": "line_body", "line_idx": idx // 8, "pos_in_line": idx % 8, "radicals": w})
            sw = list(w)
            rng.shuffle(sw)
            shuf_toks.append({"token_id": f"S{idx}", "context": "line_body", "line_idx": idx // 8, "pos_in_line": idx % 8, "radicals": sw})

        res_rigid = analyze_positional_slot_automaton({"S001": rigid_toks}, num_slot_states=3)
        res_free = analyze_positional_slot_automaton({"S001": shuf_toks}, num_slot_states=3)

        self.assertGreater(res_rigid["slot_order_kl_weighted"], 0.8)
        self.assertGreater(res_rigid["slot_order_kl_weighted"], res_free["slot_order_kl_weighted"] + 0.6)
        self.assertGreater(res_rigid["dfa"]["monotonic_slot_coverage"], 0.90)
        self.assertGreater(
            res_rigid["dfa"]["monotonic_slot_coverage"],
            res_free["dfa"]["monotonic_slot_coverage"] + 0.45,
        )


class TestPermutationCalibration(unittest.TestCase):
    def test_mutation_cascade_detection_and_type1_error(self) -> None:
        # Positive control: strong local mutation runs
        pos_corpus, _ = generate_synthetic_mechanism("C_procedural_tuple", num_radicals=24, n_tokens=960, n_pages=6, seed=7)
        res_pos = analyze_edit_mutation_cascades(pos_corpus, n_perm=300, seed=11)
        self.assertLess(res_pos["mean_seq_z"], -2.5)
        self.assertGreaterEqual(res_pos["n_pages_seq_fdr_lt_005"], 4)

        # Negative control Type-I error calibration across 40 randomized single-page trials
        rng = np.random.default_rng(77)
        rad_pool = [f"R{i:02d}" for i in range(18)]
        lexicon = [[str(rng.choice(rad_pool)) for _ in range(3)] for _ in range(30)]
        false_positives = 0
        n_trials = 40
        for t in range(n_trials):
            stream = [lexicon[int(rng.integers(0, len(lexicon)))] for _ in range(48)]
            toks = [
                {
                    "token_id": f"T{i}",
                    "context": "line_body",
                    "line_idx": i // 8,
                    "pos_in_line": i % 8,
                    "bbox": [(i % 8) * 50, (i // 8) * 35, 40, 22],
                    "radicals": r,
                }
                for i, r in enumerate(stream)
            ]
            out = analyze_edit_mutation_cascades({"P1": toks}, n_perm=200, seed=100 + t)
            if out["per_page"][0]["seq_p_lower"] < 0.05:
                false_positives += 1
        fpr = false_positives / n_trials
        # Should be calibrated around alpha = 0.05 (allow generous binomial band for 40 trials)
        self.assertLessEqual(fpr, 0.15)

    def test_line_packet_detection_and_null_calibration(self) -> None:
        # Positive control: line-locked tuple packets
        pos_corpus, _ = generate_synthetic_mechanism("C_procedural_tuple", num_radicals=24, n_tokens=960, n_pages=6, seed=21)
        res_pos = analyze_line_packets(pos_corpus, n_perm=300, seed=22)
        self.assertGreater(res_pos["mi_pos_combined_bits"], 0.025)
        self.assertGreater(res_pos["z_first_radical"], 4.0)
        self.assertLess(res_pos["p_first_radical"], 0.01)
        self.assertEqual(res_pos["verdict"], "line_packet_locked")

        # Negative control: freely wrapping lexical text
        neg_corpus, _ = generate_synthetic_mechanism("D_slot_engine", num_radicals=24, n_tokens=960, n_pages=6, seed=23)
        res_neg = analyze_line_packets(neg_corpus, n_perm=300, seed=24)
        self.assertGreater(res_neg["p_first_radical"], 0.05)
        self.assertGreater(res_neg["p_last_radical"], 0.05)

    def test_scorecard_7_metric_mode_without_rosetta(self) -> None:
        ref_corpus, _ = generate_synthetic_mechanism("D_slot_engine", num_radicals=24, n_tokens=1200, n_pages=6, seed=600)
        sr = analyze_positional_slot_automaton(ref_corpus)
        cr = analyze_edit_mutation_cascades(ref_corpus, n_perm=100, seed=601)
        lr = analyze_line_packets(ref_corpus, n_perm=100, seed=602)
        emp = extract_scorecard_metrics(sr, cr, lr, cross_modal_mi=None)
        sc = score_against_mechanism_classes(
            emp,
            num_radicals=24,
            n_sims_per_class=2,
            sim_tokens=1000,
            sim_pages=6,
            perm_per_sim=100,
            base_seed=2200,
        )
        self.assertEqual(len(sc["active_metrics"]), 7)
        self.assertNotIn("cross_modal_mi", sc["active_metrics"])
        self.assertEqual(sc["best_match_class"], "D_slot_engine")


class TestRegimePhaseMap(unittest.TestCase):
    def test_recovers_planted_two_regimes(self) -> None:
        rng = np.random.default_rng(55)
        pool_a = [f"R{i:02d}" for i in range(10)]
        pool_b = [f"R{i:02d}" for i in range(10, 20)]
        by_scan = {}
        truth = []
        for p in range(20):
            sid = f"S{p + 1:03d}"
            pool = pool_a if p < 10 else pool_b
            truth.append(0 if p < 10 else 1)
            toks = []
            for idx in range(64):
                w = [str(rng.choice(pool)) for _ in range(3)]
                toks.append({"token_id": f"{sid}_T{idx}", "context": "line_body", "line_idx": idx // 8, "pos_in_line": idx % 8, "radicals": w})
            by_scan[sid] = toks
        res = analyze_regime_phase_map(by_scan, knn_k=6, seed=42)
        ari = adjusted_rand_index(truth, res["regime_int"])
        self.assertGreater(ari, 0.85)
        self.assertGreater(res["modularity_q"], 0.35)


class TestFiveWayMechanismScorecard(unittest.TestCase):
    def test_five_way_separation_and_plate_rendering(self) -> None:
        # Build scorecard baseline from 5 locally simulated classes
        ref_corpus, ref_cmi = generate_synthetic_mechanism("E_hybrid_cross_indexed", num_radicals=24, n_tokens=1600, n_pages=8, seed=500)
        sr = analyze_positional_slot_automaton(ref_corpus)
        cr = analyze_edit_mutation_cascades(ref_corpus, n_perm=150, seed=501)
        lr = analyze_line_packets(ref_corpus, n_perm=150, seed=502)
        emp = extract_scorecard_metrics(sr, cr, lr, cross_modal_mi=ref_cmi)

        sc = score_against_mechanism_classes(
            emp,
            num_radicals=24,
            n_sims_per_class=3,
            sim_tokens=1400,
            sim_pages=8,
            perm_per_sim=150,
            base_seed=1200,
        )
        # All 5 classes must separate strongly in self-recovery (>= 85% accuracy across 15 sims)
        self.assertGreaterEqual(sc["synthetic_self_recovery_accuracy"], 0.85)
        self.assertEqual(sc["best_match_class"], "E_hybrid_cross_indexed")
        self.assertEqual(len(sc["active_metrics"]), 8)

        # Verify all 4 proof plates render as valid non-empty PNGs
        reg = analyze_regime_phase_map(ref_corpus, knn_k=4)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            paths = [
                render_slot_automaton_plate(sr, td_p / "slot.png"),
                render_jsd_regime_plate(reg, td_p / "jsd.png"),
                render_mutation_cascade_plate(cr, td_p / "cas.png"),
                render_mechanism_scorecard_plate(sc, td_p / "sc.png"),
            ]
            for p in paths:
                self.assertTrue(p.exists())
                with Image.open(p) as im:
                    self.assertGreater(im.width, 800)
                    self.assertGreater(im.height, 600)


if __name__ == "__main__":
    unittest.main()
