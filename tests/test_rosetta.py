#!/usr/bin/env python3
"""
Unit tests & Monte Carlo Type-I error calibration for src/multimodal_rosetta.py.

Verifies:
1. Core math utilities (Levenshtein, BH FDR, JSD, MI + Miller-Madow).
2. Synthetic visual detectors (wheel rings/spokes, star filled/hollow/tailed,
   morphology descriptors separating green/serrated vs rust/branched shapes).
3. Positive-control power tests for Pillar 2 & Pillar 3 engines.
4. Monte Carlo Type-I error calibration proving empirical false-positive rate
   alpha ~ 0.05 under randomized null label assignments.
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import multimodal_rosetta as mr


class TestCoreUtilities(unittest.TestCase):
    def test_seq_levenshtein(self) -> None:
        self.assertEqual(mr.seq_levenshtein(("R01", "R02", "R03"), ("R01", "R02", "R03")), 0)
        self.assertEqual(mr.seq_levenshtein(("R01", "R02", "R03"), ("R01", "R09", "R03")), 1)
        self.assertEqual(mr.seq_levenshtein(("R01", "R02"), ("R01", "R02", "R03")), 1)
        self.assertEqual(mr.seq_levenshtein(("R01", "R02"), ("R03", "R04")), 2)

    def test_benjamini_hochberg(self) -> None:
        ps = [0.001, 0.02, 0.04, 0.50]
        qs = mr.benjamini_hochberg(ps)
        self.assertEqual(len(qs), 4)
        for p, q in zip(ps, qs):
            self.assertGreaterEqual(q, p - 1e-12)
            self.assertLessEqual(q, 1.0)
        self.assertAlmostEqual(qs[0], 0.004, places=6)
        self.assertAlmostEqual(qs[1], 0.04, places=6)
        self.assertAlmostEqual(qs[3], 0.50, places=6)

    def test_mutual_information(self) -> None:
        x = ["a", "a", "b", "b", "c", "c", "d", "d"] * 10
        y = list(x)
        mi, mi_mm = mr.mutual_information_bits(x, y)
        self.assertAlmostEqual(mi, 2.0, places=5)
        self.assertGreater(mi_mm, 1.8)
        # Permutation test on perfect dependence vs independent
        res_dep = mr.permutation_mi_test(x, y, n_perm=200, seed=7)
        self.assertLess(res_dep["p_value"], 0.02)
        rng = np.random.default_rng(7)
        y_ind = rng.permutation(y).tolist()
        res_ind = mr.permutation_mi_test(x, y_ind, n_perm=200, seed=8)
        self.assertGreater(res_ind["mi_mm_bits"], -1e-9)

    def test_jensen_shannon(self) -> None:
        p = np.array([10.0, 0.0, 0.0])
        q = np.array([0.0, 10.0, 0.0])
        self.assertAlmostEqual(mr.jensen_shannon_divergence(p, p), 0.0, places=7)
        self.assertAlmostEqual(mr.jensen_shannon_divergence(p, q), 1.0, places=7)


class TestSyntheticPixelDetectors(unittest.TestCase):
    def test_wheel_ring_and_spoke_detection(self) -> None:
        sz = 420
        im = Image.new("RGB", (sz, sz), (235, 224, 198))
        draw = ImageDraw.Draw(im)
        cx, cy = 210, 210
        for r in [60, 115, 165]:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(35, 28, 22), width=4)
        for k in range(12):
            ang = math.radians(k * 30.0)
            draw.line(
                [cx + 60 * math.cos(ang), cy + 60 * math.sin(ang), cx + 165 * math.cos(ang), cy + 165 * math.sin(ang)],
                fill=(35, 28, 22),
                width=4,
            )
        rgb = np.asarray(im, dtype=np.uint8)
        layers = mr.segment_layers(rgb)
        res = mr.detect_wheel_center_and_rings(layers["fg"], layers["ink"])
        self.assertLess(abs(res["cx"] - cx), 12.0)
        self.assertLess(abs(res["cy"] - cy), 12.0)
        self.assertGreaterEqual(res["ring_count"], 2)
        self.assertLessEqual(res["ring_count"], 4)
        self.assertGreaterEqual(res["spoke_count"], 10)
        self.assertLessEqual(res["spoke_count"], 14)

    def test_star_morphology_classification(self) -> None:
        # 1. Filled disk/star
        im_f = Image.new("L", (40, 40), 0)
        d = ImageDraw.Draw(im_f)
        d.ellipse([10, 10, 30, 30], fill=255)
        cf = mr.classify_star_crop(np.asarray(im_f) > 127)
        self.assertEqual(cf["star_class"], "filled")

        # 2. Hollow ring star
        im_h = Image.new("L", (40, 40), 0)
        d = ImageDraw.Draw(im_h)
        d.ellipse([8, 8, 32, 32], outline=255, width=4)
        ch = mr.classify_star_crop(np.asarray(im_h) > 127)
        self.assertEqual(ch["star_class"], "hollow")

        # 3. Tailed comet star
        im_t = Image.new("L", (64, 40), 0)
        d = ImageDraw.Draw(im_t)
        d.ellipse([8, 12, 24, 28], fill=255)
        d.polygon([(22, 18), (58, 20), (22, 22)], fill=255)
        ct = mr.classify_star_crop(np.asarray(im_t) > 127)
        self.assertEqual(ct["star_class"], "tailed")

    def test_morphology_descriptor_separation(self) -> None:
        # Green round leaf vs rust elongated branched shape
        im_leaf = Image.new("RGB", (160, 160), (235, 225, 200))
        d = ImageDraw.Draw(im_leaf)
        d.ellipse([30, 30, 130, 130], fill=(45, 130, 55), outline=(30, 28, 22), width=3)
        v_leaf = mr.extract_morphology_features(np.asarray(im_leaf))

        im_root = Image.new("RGB", (160, 160), (235, 225, 200))
        d = ImageDraw.Draw(im_root)
        d.line([(80, 15), (80, 110)], fill=(145, 68, 42), width=8)
        d.line([(80, 75), (30, 145)], fill=(145, 68, 42), width=6)
        d.line([(80, 75), (130, 145)], fill=(145, 68, 42), width=6)
        v_root = mr.extract_morphology_features(np.asarray(im_root))

        self.assertIsNotNone(v_leaf)
        self.assertIsNotNone(v_root)
        assert v_leaf is not None and v_root is not None
        # Green fraction higher on leaf; rust fraction higher on root; branch density higher on root
        self.assertGreater(v_leaf[5], v_root[5])
        self.assertGreater(v_root[6], v_leaf[6])
        self.assertGreater(v_root[11], v_leaf[11])

    def test_cyclic_arithmetic_enrichment(self) -> None:
        series = {
            "wheel_spokes": [12, 12, 24, 12, 36, 12, 24, 12, 12, 12],
            "noise": [5, 7, 11, 13, 17, 19, 23, 29, 31, 37],
        }
        totals = {"a": 120, "b": 10}
        res = mr.analyze_cyclic_arithmetic(series, totals)
        sig = [t for t in res["significant_divisibility_hits"] if t["series"] == "wheel_spokes"]
        self.assertTrue(any(t["divisor"] == 12 for t in sig))
        self.assertEqual(res["cross_section_ratios"][0]["nearest_integer"], 12)


class TestStatisticalCalibration(unittest.TestCase):
    def _make_synthetic_pillar2(self, rng: np.random.Generator, planted_signal: bool):
        n_items = 28
        n_full = 40
        dim = 18
        vocab = [("R01", "R02"), ("R01", "R03"), ("R02", "R04"), ("R03", "R05"), ("R04", "R06"),
                 ("R05", "R07"), ("R06", "R08"), ("R07", "R09"), ("R08", "R10"), ("R09", "R11")]
        full_feats = rng.normal(0.0, 1.0, size=(n_full, dim))
        mini_items = []
        full_pages = []

        for fi in range(n_full):
            tok_r = vocab[fi % len(vocab)]
            toks = [{"radicals": tok_r, "is_header": True}]
            for k in range(8):
                rt = vocab[int(rng.integers(0, len(vocab)))]
                toks.append({"radicals": rt, "is_header": False})
            full_pages.append({"scan_id": f"F{fi:03d}", "features": full_feats[fi], "tokens": toks})

        for mi in range(n_items):
            fi_match = mi % len(vocab)
            tok_r = vocab[fi_match]
            if planted_signal:
                # Plant strong morphology match to pages whose header uses tok_r
                matching_f = [fi for fi in range(n_full) if full_pages[fi]["tokens"][0]["radicals"] == tok_r]
                base = full_feats[matching_f].mean(axis=0)
                feat = base + rng.normal(0.0, 0.25, size=dim)
            else:
                feat = rng.normal(0.0, 1.0, size=dim)
            mini_items.append(
                {
                    "scan_id": f"M{mi:03d}",
                    "token_str": "-".join(tok_r),
                    "radicals": tok_r,
                    "features": feat,
                    "bbox": [0, 0, 10, 10],
                    "obj_bbox": [0, 0, 20, 20],
                }
            )
        other_tokens = [vocab[int(rng.integers(0, len(vocab)))] for _ in range(300)]
        return mini_items, full_pages, other_tokens

    def test_pillar2_positive_control(self) -> None:
        rng = np.random.default_rng(123)
        mini, full, other = self._make_synthetic_pillar2(rng, planted_signal=True)
        res = mr.run_pillar2_statistics(mini, full, other, n_perm=400, seed=123)
        by_id = {t["test_id"]: t for t in res["tests"]}
        self.assertLess(by_id["P2d_morph_sim_exact_total"]["p_value"], 0.01)
        self.assertLess(by_id["P2d_morph_sim_exact_total"]["q_value"], 0.05)

    def test_pillar2_type1_error_calibration(self) -> None:
        """Verify empirical alpha ~ 0.05 under null randomized specimen assignments."""
        n_trials = 120
        fp = 0
        pvals = []
        base_rng = np.random.default_rng(999)
        for trial in range(n_trials):
            mini, full, other = self._make_synthetic_pillar2(base_rng, planted_signal=False)
            res = mr.run_pillar2_statistics(mini, full, other, n_perm=199, seed=1000 + trial)
            pv = {t["test_id"]: t["p_value"] for t in res["tests"]}["P2d_morph_sim_exact_total"]
            pvals.append(pv)
            if pv <= 0.05:
                fp += 1
        alpha_hat = fp / float(n_trials)
        mean_p = float(np.mean(pvals))
        # 95% binomial CI around 0.05 for n=120 is ~[0.018, 0.105]
        self.assertGreaterEqual(alpha_hat, 0.008, f"alpha_hat too low: {alpha_hat}")
        self.assertLessEqual(alpha_hat, 0.12, f"alpha_hat too high (Type-I inflation): {alpha_hat}")
        self.assertGreater(mean_p, 0.35, f"mean null p too low: {mean_p}")
        self.assertLess(mean_p, 0.65, f"mean null p too high: {mean_p}")

    def test_pillar3_positive_control_and_null(self) -> None:
        rng = np.random.default_rng(456)
        wheel_micro = [("R01", "R02"), ("R01", "R03"), ("R01", "R04"), ("R01", "R05")]
        wheel_ring = [("R09", "R10"), ("R09", "R11")]
        other = [("R20", "R21"), ("R22", "R23"), ("R24", "R25")] * 60

        # Positive control: star class strictly governs paragraph length and initial radical
        paras_sig = []
        for i in range(60):
            cls = ["filled", "hollow", "tailed"][i % 3]
            if cls == "filled":
                r0, ln = ("R01", "R02"), 5
            elif cls == "hollow":
                r0, ln = ("R08", "R07"), 14
            else:
                r0, ln = ("R15", "R16"), 24
            toks = [{"radicals": r0, "is_para_initial": True}] + [
                {"radicals": other[int(rng.integers(0, len(other)))], "is_para_initial": False}
                for _ in range(ln - 1)
            ]
            paras_sig.append({"scan_id": f"S{183 + i % 10}", "star_class": cls, "tokens": toks})

        res_sig, mi_sig = mr.run_pillar3_statistics(wheel_micro, wheel_ring, paras_sig, other, n_perm=300, seed=456)
        by_id = {t["test_id"]: t for t in res_sig["tests"]}
        self.assertLess(by_id["P3e_star_class_vs_para_length_anova"]["p_value"], 0.01)
        self.assertLess(by_id["P3f_star_class_vs_initial_radical_jsd"]["p_value"], 0.01)
        self.assertLess(mi_sig["star_class_vs_para_initial_radical"]["p_value"], 0.01)

        # Monte Carlo Type-I error calibration for P3e (ANOVA) under null
        n_trials = 100
        fp = 0
        for trial in range(n_trials):
            classes = rng.permutation(["filled", "hollow", "tailed"] * 12).tolist()
            paras_null = []
            for ci, cls in enumerate(classes):
                ln = int(rng.integers(4, 18))
                r0 = other[int(rng.integers(0, len(other)))]
                toks = [{"radicals": r0, "is_para_initial": True}] + [
                    {"radicals": other[int(rng.integers(0, len(other)))], "is_para_initial": False}
                    for _ in range(ln - 1)
                ]
                paras_null.append({"scan_id": f"S{183 + ci % 5}", "star_class": cls, "tokens": toks})
            rn, _ = mr.run_pillar3_statistics(wheel_micro, wheel_ring, paras_null, other, n_perm=149, seed=2000 + trial)
            pv = {t["test_id"]: t["p_value"] for t in rn["tests"]}["P3e_star_class_vs_para_length_anova"]
            if pv <= 0.05:
                fp += 1
        alpha_hat = fp / float(n_trials)
        self.assertLessEqual(alpha_hat, 0.12, f"P3e Type-I inflation: {alpha_hat}")
        self.assertGreaterEqual(alpha_hat, 0.008, f"P3e alpha too low: {alpha_hat}")


if __name__ == "__main__":
    unittest.main()
