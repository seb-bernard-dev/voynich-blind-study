#!/usr/bin/env python3
"""
Unit & Calibration Tests for Quill Ink-Depletion Chronometry.

Verifies:
1. Synthetic sawtooth pen-dip depletion calibration: >95% recovery accuracy on
   LTR and RTL sequences across 40 randomized trials, even in the presence of
   synthetic linear shadow bias, and boustrophedon parity detection.
2. Uniform shuffled control yields p > 0.05 (null calibration).
3. Local annular parchment ring (3-10 px) optical density normalization removes
   strong synthetic lighting/gutter gradients and accurately excludes colored paint.
4. Wheel geometry detector recovers center, rings, and ~10:30 radial marker on a
   synthetic wheel image.
5. Exact time-reversal antisymmetry of the sawtooth statistic.
6. End-to-end validation of saved data/chronometry/results.json if present.
"""

from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT_DIR = Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT_DIR / "src"))

import ink_chronometry as ic


class TestSawtoothCalibration(unittest.TestCase):
    def test_exact_reversal_antisymmetry(self) -> None:
        seqs = ic.simulate_sawtooth_sequences(n_lines=12, line_len=60, direction="LTR", seed=7)
        s_fwd = ic.sawtooth_asymmetry_score(seqs[0])
        s_rev = ic.sawtooth_asymmetry_score(seqs[0][::-1])
        self.assertAlmostEqual(s_fwd, -s_rev, places=10)
        t_fwd = ic.sawtooth_tail_asymmetry(seqs[0])
        t_rev = ic.sawtooth_tail_asymmetry(seqs[0][::-1])
        self.assertAlmostEqual(t_fwd, -t_rev, places=10)

    def test_ltr_rtl_recovery_over_95_percent(self) -> None:
        n_trials = 40
        correct = 0
        for trial in range(n_trials):
            true_dir = "LTR" if trial % 2 == 0 else "RTL"
            # Add opposing gutter shadow to verify sawtooth resists smooth gradients
            gutter = -0.10 if true_dir == "LTR" else 0.10
            seqs = ic.simulate_sawtooth_sequences(
                n_lines=18,
                line_len=64,
                direction=true_dir,
                dip_period=13.0,
                decay_per_step=0.013,
                reload_jump=0.17,
                noise_std=0.018,
                gutter_slope=gutter,
                seed=1000 + trial,
            )
            res = ic.evaluate_sawtooth_direction(seqs, n_perm=250, seed=2000 + trial)
            if res["direction"] == true_dir:
                correct += 1
        acc = correct / n_trials
        self.assertGreater(acc, 0.95, f"Expected >95% direction recovery, got {acc*100:.1f}%")

    def test_boustrophedon_detection(self) -> None:
        seqs = ic.simulate_sawtooth_sequences(
            n_lines=24, line_len=70, direction="BOUSTROPHEDON",
            dip_period=13.0, decay_per_step=0.014, reload_jump=0.18, noise_std=0.015, seed=303,
        )
        res = ic.evaluate_sawtooth_direction(seqs, n_perm=300, seed=304)
        self.assertEqual(res["direction"], "BOUSTROPHEDON")
        self.assertLess(res["boustrophedon_p"], 0.01)
        self.assertLess(res["boustrophedon_even_skew"] * res["boustrophedon_odd_skew"], 0.0)

    def test_uniform_shuffled_control_not_significant(self) -> None:
        seqs = ic.simulate_sawtooth_sequences(
            n_lines=20, line_len=60, direction="UNIFORM", noise_std=0.025, seed=555,
        )
        res = ic.evaluate_sawtooth_direction(seqs, n_perm=400, seed=556)
        self.assertGreater(res["p_shuffle"], 0.05)
        self.assertEqual(res["direction"], "INDETERMINATE")

        # Also shuffle real sawtooth sequences and verify null p > 0.05
        rng = np.random.default_rng(777)
        saw = ic.simulate_sawtooth_sequences(n_lines=20, line_len=60, direction="LTR", seed=778)
        shuffled = [rng.permutation(s) for s in saw]
        res_sh = ic.evaluate_sawtooth_direction(shuffled, n_perm=400, seed=779)
        self.assertGreater(res_sh["p_shuffle"], 0.05)
        self.assertEqual(res_sh["direction"], "INDETERMINATE")


class TestLocalParchmentNormalization(unittest.TestCase):
    def test_gutter_gradient_invariance_and_paint_exclusion(self) -> None:
        h, w = 240, 420
        # Strong left-to-right gutter shadow from 0.45 (dark gutter) to 0.90 (bright fore-edge)
        x = np.linspace(0.45, 0.90, w, dtype=np.float32)
        vellum = np.zeros((h, w, 3), dtype=np.float32)
        vellum[..., 0] = x[None, :] * 1.00
        vellum[..., 1] = x[None, :] * 0.94
        vellum[..., 2] = x[None, :] * 0.80
        vellum = np.clip(vellum, 0.0, 1.0)

        # Draw two identical-absorption strokes (I_ink = 0.50 * I_local_vellum => exact DeltaOD = -log10(0.5) = 0.3010)
        vellum[80:140, 60:66, :] *= 0.50   # Left stroke (in dark gutter)
        vellum[80:140, 340:346, :] *= 0.50  # Right stroke (in bright margin)

        # Draw a bright green paint patch right next to another area to verify paint exclusion
        vellum[170:215, 160:240, 0] = 0.22
        vellum[170:215, 160:240, 1] = 0.58
        vellum[170:215, 160:240, 2] = 0.25

        rgb_u8 = np.clip(np.round(vellum * 255.0), 0, 255).astype(np.uint8)
        seg = ic.segment_ink_and_vellum(rgb_u8, inner_ring=3, outer_ring=10)

        left_roi = np.zeros((h, w), dtype=bool)
        left_roi[82:138, 58:68] = True
        right_roi = np.zeros((h, w), dtype=bool)
        right_roi[82:138, 338:348] = True
        paint_roi = np.zeros((h, w), dtype=bool)
        paint_roi[175:210, 165:235] = True

        s_left = ic.compute_local_delta_od_stats(seg, left_roi)
        s_right = ic.compute_local_delta_od_stats(seg, right_roi)

        expected_od = -math.log10(0.50)
        self.assertAlmostEqual(s_left["od_median"], expected_od, delta=0.05)
        self.assertAlmostEqual(s_right["od_median"], expected_od, delta=0.05)
        self.assertLess(abs(s_left["od_median"] - s_right["od_median"]), 0.03)
        # Green paint must be excluded from ink_mask
        self.assertLess(float(np.mean(seg["ink_mask"][paint_roi])), 0.05)
        self.assertGreater(float(np.mean(seg["paint_mask"][paint_roi])), 0.85)


class TestWheelGeometry(unittest.TestCase):
    def test_synthetic_wheel_and_radial_marker(self) -> None:
        h, w = 600, 600
        cx, cy = 305, 295
        img = Image.new("RGB", (w, h), (222, 208, 178))
        dr = ImageDraw.Draw(img)
        for r in (95, 160, 225):
            dr.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(45, 35, 25), width=4)
        # Add radial start marker at 315 deg (~10:30 clock position)
        rad = math.radians(315.0)
        dr.line((cx + 50 * math.sin(rad), cy - 50 * math.cos(rad), cx + 225 * math.sin(rad), cy - 225 * math.cos(rad)), fill=(40, 30, 20), width=5)

        rgb_u8 = np.asarray(img, dtype=np.uint8)
        seg = ic.segment_ink_and_vellum(rgb_u8)
        geom = ic.detect_wheel_geometry(seg, downscale=2)
        self.assertTrue(geom["is_wheel"])
        self.assertLess(abs(geom["center_x"] - cx), 12.0)
        self.assertLess(abs(geom["center_y"] - cy), 12.0)
        self.assertGreaterEqual(len(geom["ring_radii"]), 2)
        self.assertGreaterEqual(len(geom["radial_markers"]), 1)
        marker_deg = geom["radial_markers"][0]["clock_deg"]
        ang_err = min(abs(marker_deg - 315.0), 360.0 - abs(marker_deg - 315.0))
        self.assertLess(ang_err, 6.0)


class TestSavedResults(unittest.TestCase):
    def test_exact_spearman_small_n_no_false_zero_p(self) -> None:
        rho3, p3 = ic.exact_spearman_pvalue([1, 2, 3], [10, 20, 30])
        self.assertAlmostEqual(rho3, 1.0, places=6)
        self.assertAlmostEqual(p3, 2.0 / 6.0, places=6)
        self.assertGreater(p3, 0.05)

        rho4, p4 = ic.exact_spearman_pvalue([1, 2, 3, 4], [40, 30, 20, 10])
        self.assertAlmostEqual(rho4, -1.0, places=6)
        self.assertAlmostEqual(p4, 2.0 / 24.0, places=6)
        self.assertGreater(p4, 0.05)

        rho5, p5 = ic.exact_spearman_pvalue([1, 2, 3, 4, 5], [1, 2, 3, 4, 5])
        self.assertAlmostEqual(rho5, 1.0, places=6)
        self.assertAlmostEqual(p5, 2.0 / 120.0, places=6)
        self.assertLess(p5, 0.05)

    def test_results_json_schema_if_present(self) -> None:
        res_path = ROOT_DIR / "data" / "chronometry" / "results.json"
        if not res_path.exists():
            self.skipTest("data/chronometry/results.json not generated yet")
        with open(res_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["metadata"]["n_content_scans"], 205)
        self.assertTrue(data["metadata"]["physical_controls"]["paint_excluded"])
        self.assertTrue(data["metadata"]["physical_controls"]["recto_verso_stratified"])
        for key in (
            "test1_linear_writing_vector",
            "test2_circular_wheels",
            "test3_foldout_orientations",
            "test4_micro_vs_paragraphs",
            "test5_scribe_quill_clusters",
        ):
            self.assertIn(key, data)
        # Ensure plates exist
        self.assertTrue(Path(data["test1_linear_writing_vector"]["plate_path"]).exists())
        self.assertTrue(Path(data["test4_micro_vs_paragraphs"]["plate_path"]).exists())
        self.assertTrue(Path(data["test5_scribe_quill_clusters"]["plate_path"]).exists())


if __name__ == "__main__":
    unittest.main()
