#!/usr/bin/env python3
"""
Unit & statistical calibration tests for Phase 4 Attack 2: src/wheel_volvelle.py.

Verifies:
  1. BH FDR exactness & monotonicity.
  2. Synthetic rotatable 3-ring volvelle positive recovery (exact planted delta_theta*).
  3. Null Type-I false-positive calibration (alpha ~ 0.05 across Monte Carlo nulls).
  4. Synthetic cipher-cylinder angular-step positive recovery & null control.
  5. Synthetic wheel-sector <-> starred-paragraph circular phase recovery.
  6. Atomic JSON writing helper.
  7. End-to-end polar token extraction smoke test on actual wheel scans.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import wheel_volvelle as wv


def _make_tok(text: str, angle_deg: float, ring: int, prefix: str = "", stem: str = "", suffix: str = "") -> dict:
    return {
        "token_id": f"T_{ring}_{text}_{angle_deg:.1f}",
        "scan_id": "SYN",
        "wheel_key": "SYN_W0",
        "source": "polar_ring",
        "object_role": "polar_ring",
        "text": text,
        "prefix": prefix,
        "stem": stem or text,
        "suffix": suffix,
        "core": stem or text,
        "angle_deg": float(angle_deg % 360.0),
        "radial_norm_r": 0.3 + 0.3 * ring,
        "ring_3": ring,
        "ring_native": ring,
        "sector_idx": int((angle_deg % 360.0) // 30.0) % 12,
        "line_idx": ring,
        "cx": 0.0,
        "cy": 0.0,
    }


class TestWheelVolvelle(unittest.TestCase):

    def test_benjamini_hochberg_exact(self) -> None:
        ps = [0.001, 0.02, 0.04, 0.50]
        qs = wv.benjamini_hochberg(ps)
        expected = [0.004, 0.04, 0.05333333333333334, 0.5]
        for got, exp in zip(qs, expected):
            self.assertAlmostEqual(got, exp, places=6)
        # Non-monotonic p order check
        ps2 = [0.04, 0.001, 0.50, 0.02]
        qs2 = wv.benjamini_hochberg(ps2)
        self.assertAlmostEqual(qs2[0], expected[2], places=6)
        self.assertAlmostEqual(qs2[1], expected[0], places=6)
        self.assertAlmostEqual(qs2[2], expected[3], places=6)
        self.assertAlmostEqual(qs2[3], expected[1], places=6)
        self.assertEqual(wv.benjamini_hochberg([]), [])

    def test_atomic_write_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "out.json"
            payload = {"k": 123, "vals": [1.0, 2.5]}
            wv.atomic_write_json(p, payload)
            self.assertTrue(p.exists())
            with open(p, encoding="utf-8") as f:
                self.assertEqual(json.load(f), payload)
            # Ensure no leftover .tmp files
            self.assertEqual(len(list(p.parent.glob("*.tmp"))), 0)

    def test_synthetic_3ring_volvelle_positive_recovery(self) -> None:
        """Planted 3-ring volvelle with known rotation delta_theta* = 65 deg recovers offset."""
        planted_dt = 65.0
        n_pos = 18
        angles = np.linspace(0.0, 360.0, n_pos, endpoint=False)
        inner_toks = []
        mid_toks = []
        outer_toks = []
        attested_words = set()
        attested_bigrams = set()

        for i, ang in enumerate(angles):
            pfx = f"p{i:02d}"
            core = f"c{i:02d}"
            sfx = f"s{i:02d}"
            inner_toks.append(_make_tok(pfx, ang, ring=0, prefix=pfx, stem=f"ri{i:02d}"))
            mid_toks.append(_make_tok(core, (ang + planted_dt) % 360.0, ring=1, stem=core))
            outer_toks.append(_make_tok(sfx, (ang + 2.0 * planted_dt) % 360.0, ring=2, stem=f"ro{i:02d}", suffix=sfx))
            # Attested compound words & collocations generated when rings align!
            attested_words.add(pfx + core)
            attested_words.add(core + sfx)
            attested_bigrams.add((pfx, core))
            attested_bigrams.add((core, sfx))

        rng = np.random.default_rng(101)
        r_im = wv.run_ring_pair_alignment_test(
            name="SYNTH_IN_MID",
            inner_toks=inner_toks,
            outer_toks=mid_toks,
            attested_words=attested_words,
            attested_bigrams=attested_bigrams,
            tol_deg=7.5,
            n_perms=400,
            rng=rng,
        )
        r_mo = wv.run_ring_pair_alignment_test(
            name="SYNTH_MID_OUT",
            inner_toks=mid_toks,
            outer_toks=outer_toks,
            attested_words=attested_words,
            attested_bigrams=attested_bigrams,
            tol_deg=7.5,
            n_perms=400,
            rng=rng,
        )
        self.assertFalse(r_im["skipped"])
        self.assertFalse(r_mo["skipped"])
        # Exact planted offset recovery within +-5 deg
        d_im = wv.circ_dist_deg(np.array([r_im["best_offset_deg"]["composite"]]), np.array([planted_dt]))[0]
        d_mo = wv.circ_dist_deg(np.array([r_mo["best_offset_deg"]["composite"]]), np.array([planted_dt]))[0]
        self.assertLessEqual(float(d_im), 5.0)
        self.assertLessEqual(float(d_mo), 5.0)
        self.assertLess(r_im["metrics"]["composite"]["p_max"], 0.01)
        self.assertLess(r_mo["metrics"]["composite"]["p_max"], 0.01)
        self.assertLess(r_im["metrics"]["compound"]["p_max"], 0.01)
        self.assertLess(r_im["metrics"]["colloc"]["p_max"], 0.01)

    def test_volvelle_null_type1_calibration(self) -> None:
        """Under independent random ring assignments, p_max < 0.05 fires at alpha ~ 0.05."""
        rng = np.random.default_rng(777)
        n_pos = 16
        angles = np.linspace(0.0, 360.0, n_pos, endpoint=False)
        n_trials = 80
        false_pos = 0

        for tr in range(n_trials):
            inner_toks = [_make_tok(f"u{i}", ang, ring=0) for i, ang in enumerate(angles)]
            outer_toks = [_make_tok(f"v{i}", ang, ring=1) for i, ang in enumerate(angles)]
            # Sparse random attested bigram graph (no geometric correlation!)
            attested_words = set()
            attested_bigrams = set()
            for i in range(n_pos):
                for j in range(n_pos):
                    if rng.random() < 0.12:
                        attested_bigrams.add((f"u{i}", f"v{j}"))
            res = wv.run_ring_pair_alignment_test(
                name=f"NULL_{tr}",
                inner_toks=inner_toks,
                outer_toks=outer_toks,
                attested_words=attested_words,
                attested_bigrams=attested_bigrams,
                tol_deg=10.0,
                n_perms=199,
                rng=rng,
            )
            if res["metrics"]["colloc"]["p_max"] < 0.05:
                false_pos += 1

        alpha = false_pos / n_trials
        # Binomial SE at p=0.05, n=80 is ~0.024; accept [0.00, 0.125]
        self.assertGreaterEqual(alpha, 0.0)
        self.assertLessEqual(alpha, 0.125, f"Inflated Type-I error rate: {alpha:.3f}")

    def test_synthetic_angular_step_recovery_and_null(self) -> None:
        """Adjacent words stepping by fixed +90 deg on a 16-slot wheel trigger strong signal."""
        rng = np.random.default_rng(303)
        n_slots = 16
        step_slots = 4  # 4 * 22.5 = 90.0 deg
        vocab = [f"w{i:02d}" for i in range(n_slots)]
        word_angles = {w: [i * (360.0 / n_slots)] for i, w in enumerate(vocab)}

        # Positive: mostly +90 deg transitions with slight noise
        pos_pairs = []
        for _ in range(180):
            i = int(rng.integers(0, n_slots))
            if rng.random() < 0.65:
                j = (i + step_slots) % n_slots
            else:
                j = int(rng.integers(0, n_slots))
            if i != j:
                pos_pairs.append((vocab[i], vocab[j]))

        res_pos = wv.run_angular_step_test(
            name="SYNTH_STEP_POS",
            pairs=pos_pairs,
            word_angles=word_angles,
            n_bins=36,
            n_perms=300,
            rng=rng,
        )
        self.assertFalse(res_pos["skipped"])
        d_err = float(wv.circ_dist_deg(np.array([res_pos["best_step_rayleigh_deg"]]), np.array([90.0]))[0])
        self.assertLessEqual(d_err, 10.0)
        self.assertLess(res_pos["metrics"]["rayleigh_R"]["p"], 0.01)
        self.assertLess(res_pos["metrics"]["nonzero_peak_bin"]["p"], 0.01)

        # Null: uniform random transitions
        null_pairs = []
        for _ in range(180):
            i, j = int(rng.integers(0, n_slots)), int(rng.integers(0, n_slots))
            if i != j:
                null_pairs.append((vocab[i], vocab[j]))
        res_null = wv.run_angular_step_test(
            name="SYNTH_STEP_NULL",
            pairs=null_pairs,
            word_angles=word_angles,
            n_bins=36,
            n_perms=300,
            rng=rng,
        )
        self.assertGreater(res_null["metrics"]["rayleigh_R"]["p"], 0.02)

        # Invariance check: reordering duplicate angles in word_angles must NOT change rayleigh_R
        wa_a = {f"w{i}": [float(i * 30), float((i * 30 + 180) % 360)] if i % 3 == 0 else [float(i * 30)] for i in range(12)}
        wa_b = {k: list(reversed(v)) for k, v in wa_a.items()}
        pair_inv = [(f"w{i}", f"w{(i + 1) % 12}") for i in range(12)] * 3
        ra = wv.run_angular_step_test("INV_A", pair_inv, wa_a, n_perms=50, rng=np.random.default_rng(1))
        rb = wv.run_angular_step_test("INV_B", pair_inv, wa_b, n_perms=50, rng=np.random.default_rng(1))
        self.assertAlmostEqual(ra["metrics"]["rayleigh_R"]["obs"], rb["metrics"]["rayleigh_R"]["obs"], places=6)
        self.assertAlmostEqual(ra["best_step_rayleigh_deg"], rb["best_step_rayleigh_deg"], places=5)

    def test_wheel_extraction_smoke(self) -> None:
        """Smoke test polar wheel extraction on actual corpus/labels data."""
        inp = wv.load_inputs(prefer_v4=False)
        wd = wv.extract_wheel_tokens(
            inp["corpus"],
            inp["labels"],
            inp["wheel_geoms"],
            inp["word_parses"],
            inp["prefixes"],
            inp["suffixes"],
            inp["dedrift_map"],
        )
        self.assertGreaterEqual(wd["summary"]["n_subwheels"], 15)
        self.assertGreaterEqual(wd["summary"]["n_total_tokens"], 500)
        self.assertIn("S115_W0", wd["subwheels"])
        self.assertIn("S128_W0", wd["subwheels"])
        # Verify S115 has >= 3 concentric native rings and S128 has >= 2
        self.assertGreaterEqual(wd["subwheels"]["S115_W0"]["n_rings_native"], 3)
        self.assertGreaterEqual(wd["subwheels"]["S128_W0"]["n_rings_native"], 2)

    def test_synthetic_sector_paragraph_phase_recovery(self) -> None:
        """Planted circular phase shift k=4 between 12 wheel sectors & 12 starred bands is recovered."""
        planted_shift = 4
        # Build synthetic corpus with S184..S195 (12 starred pages, 1 para each -> 12 bands)
        # and S115 with 12 clockwise sectors matching shifted stem sets.
        pages = {}
        wheel_lines = []
        labels = []
        for k in range(12):
            sid = f"S{184 + k:03d}"
            # Distinct stems shared uniquely with sector (k + planted_shift) % 12
            sk = (k + planted_shift) % 12
            stems = [f"st{sk:02d}a", f"st{sk:02d}b", f"st{sk:02d}c"]
            words = [
                {
                    "word_id": f"{sid}_L0_W{j}",
                    "text": st,
                    "bbox": [100 + j * 40, 100, 30, 18],
                    "is_para_init": (j == 0),
                }
                for j, st in enumerate(stems)
            ]
            pages[sid] = {"genre": "dense_text_starred", "lines": [{"line_idx": 0, "context": "paragraph", "words": words}]}
            # Sector k tokens live on wheel S115 at angle k*30+15
            ang = k * 30.0 + 15.0
            for j, st in enumerate([f"st{k:02d}a", f"st{k:02d}b", f"st{k:02d}c"]):
                labels.append({
                    "label_id": f"L_{k}_{j}",
                    "scan_id": "S115",
                    "bbox": [500 + int(200 * np.cos(np.deg2rad(ang))), 500 + int(200 * np.sin(np.deg2rad(ang))), 30, 18],
                    "text": st,
                    "object_role": "wheel_star",
                    "obj_traits": {"wheel_idx": 0},
                    "radial_norm_r": 0.9,
                    "angle_deg": ang,
                    "sector_idx": k,
                })
        pages["S115"] = {"genre": "radial_wheel", "lines": wheel_lines}
        synth_corpus = {"version": "synth", "pages": pages}
        wd = wv.extract_wheel_tokens(synth_corpus, labels, {}, {}, [], [], {})
        t3 = wv.run_test3_sector_paragraph_mapping(wd, synth_corpus, {}, [], [], {}, n_perms=500, seed=42)
        self.assertEqual(t3["clock12_stem_test"]["best_shift"], planted_shift)
        self.assertLess(t3["clock12_stem_test"]["p_max"], 0.01)
        self.assertGreater(t3["clock12_stem_test"]["obs_max"], 0.9)


if __name__ == "__main__":
    unittest.main()
