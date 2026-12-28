#!/usr/bin/env python3
"""Unit & integration tests for Phase 5 src/story_linker.py."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest

import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

import story_linker as sl  # noqa: E402


class TestStoryLinkerUnit(unittest.TestCase):
    def test_bh_fdr_exact(self) -> None:
        ps = np.array([0.001, 0.01, 0.04, 0.045, 0.2, 0.8])
        qs = sl.bh_fdr(ps)
        # Textbook step-up:
        # rank 1..6: [0.006, 0.03, 0.08, 0.0675, 0.24, 0.8] -> cummin from right: [0.006, 0.03, 0.0675, 0.0675, 0.24, 0.8]
        expected = np.array([0.006, 0.03, 0.0675, 0.0675, 0.24, 0.8])
        np.testing.assert_allclose(qs, expected, atol=1e-12)
        # Permuted order invariance
        perm = np.array([3, 0, 5, 2, 1, 4])
        qs_p = sl.bh_fdr(ps[perm])
        np.testing.assert_allclose(qs_p, expected[perm], atol=1e-12)

    def test_act_partition_boundaries(self) -> None:
        self.assertEqual(sl.assign_act("S004"), "Act I")
        self.assertEqual(sl.assign_act("S114"), "Act I")
        self.assertEqual(sl.assign_act("S115"), "Act II")
        self.assertEqual(sl.assign_act("S135"), "Act II")
        self.assertEqual(sl.assign_act("S136"), "Act III")
        self.assertEqual(sl.assign_act("S159"), "Act III")
        self.assertEqual(sl.assign_act("S160"), "Act IV")
        self.assertEqual(sl.assign_act("S183"), "Act IV")
        self.assertEqual(sl.assign_act("S184"), "Act V")
        self.assertEqual(sl.assign_act("S208"), "Act V")
        all_acts = {sl.assign_act(f"S{i:03d}") for i in range(4, 209)}
        self.assertEqual(all_acts, set(sl.ACT_ORDER))

    def test_synthetic_rare_link_recovery(self) -> None:
        # Build 20 synthetic scans across Act I and Act V sharing a planted rare core block on S004 <-> S184
        scan_ids = [f"S{i:03d}" for i in range(4, 14)] + [f"S{i:03d}" for i in range(184, 194)]
        pages = {
            s: {"act": sl.assign_act(s), "folio": s, "folio_short": s, "genre": "botanical_single" if i < 10 else "dense_text_starred", "quill": "Q0", "p3_section": "botanical" if i < 10 else "starred_recipe"}
            for i, s in enumerate(scan_ids)
        }
        rng = np.random.default_rng(7)
        vocab = [f"w{k:03d}" for k in range(300)]
        sets = {}
        for s in scan_ids:
            chosen = set(rng.choice(vocab, size=15, replace=False))
            sets[s] = chosen
        planted = [f"pl{k}" for k in range(10)]
        sets["S004"].update(planted)
        sets["S184"].update(planted)
        res = sl.compute_rare_pair_table(scan_ids, sets, pages, df_lo=2, df_hi=18, cross_act_only=True)
        top = res["top_edges"][0]
        self.assertEqual(top["id"], "S004<->S184")
        self.assertTrue(top["sig_fdr_05"])
        self.assertLess(top["q"], 0.01)

    def test_perm_diff_mean_and_runs(self) -> None:
        rng = np.random.default_rng(123)
        x = rng.normal(0.0, 1.0, size=40)
        y_sig = rng.normal(1.2, 1.0, size=40)
        diff, z, p = sl.perm_diff_mean(x, y_sig, n_perms=1000, seed=42)
        self.assertGreater(diff, 0.7)
        self.assertGreater(z, 3.0)
        self.assertLess(p, 0.005)

        y_null = rng.normal(0.0, 1.0, size=40)
        _, _, p_null = sl.perm_diff_mean(x, y_null, n_perms=1000, seed=43)
        self.assertGreater(p_null, 0.05)

        self.assertEqual(sl._multiclass_runs(["a", "a", "b", "b", "c", "a"]), 4)
        self.assertEqual(sl._multiclass_runs([]), 0)

    def test_atomic_write_json(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "sub" / "test.json"
            sl.atomic_write_json(p, {"ok": True, "n": 42})
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(data, {"ok": True, "n": 42})


class TestStoryLinkerOutputs(unittest.TestCase):
    def test_output_json_and_plates_integrity(self) -> None:
        out_json = sl.OUT_JSON
        self.assertTrue(out_json.exists(), f"Missing {out_json}")
        data = json.loads(out_json.read_text(encoding="utf-8"))

        # Top-level sections
        for key in (
            "metadata",
            "headline_summary",
            "layer_comparison_cross_act_bl",
            "layer_comparison_phase3_families",
            "act_enrichment_core",
            "masked_cross_act_3grams",
            "hub_analysis_core_p005",
            "hub_analysis_core_cross_p01",
            "two_books_of_nature",
            "act5_star_canon",
            "story_pathways",
            "plates",
        ):
            self.assertIn(key, data)

        self.assertEqual(data["metadata"]["n_scans"], 205)
        self.assertEqual(data["metadata"]["n_perms"], 5000)
        self.assertTrue(data["metadata"]["strict_quarantine"])
        self.assertEqual(len(data["story_pathways"]), 12)

        # Verify all 12 story pathways have valid probabilities & epistemic tags
        for pw in data["story_pathways"]:
            self.assertTrue(0.0 <= pw["p_value"] <= 1.0)
            self.assertTrue(0.0 <= pw["q_value"] <= 1.0)
            self.assertGreaterEqual(len(pw["scans"]), 2)
            self.assertIn(pw["epistemic_tag"], ("T1/T2", "T2-bridge", "T2-exploratory"))

        # Verify Two Books of Nature has Act V [Q0] control
        tb = data["two_books_of_nature"]["act1_all_Q0_vs_Q1"]
        targets = {r["target"] for r in tb["downstream_feeding_tests"]}
        self.assertIn("Act_V_canon_Q0_ctrl", targets)
        self.assertIn("Act_V_canon_Q1_ctrl", targets)

        # Verify S159, S158, S157 all present in target_hubs
        t_ids = {r["scan_id"] for r in data["hub_analysis_core_p005"]["target_hubs"]}
        self.assertTrue({"S157", "S158", "S159", "S163", "S179", "S115", "S123", "S124"}.issubset(t_ids))

        # Verify all 3 plates exist and are non-trivial PNGs
        for _, rel_path in data["plates"].items():
            fp = REPO_ROOT / rel_path
            self.assertTrue(fp.exists(), f"Missing plate {fp}")
            self.assertGreater(fp.stat().st_size, 40_000, f"Plate suspiciously small: {fp}")

        # Quarantine check: zero external theory / EVA terms in story_network.json
        raw_txt = out_json.read_text(encoding="utf-8").lower()
        for banned in ("currier", "eva ", "chedy", "daiin", "qokeedy", "voynich", "beinecke", "marci", "kelley", "barchusen", "nahuatl", "hebrew", "turkish"):
            self.assertNotIn(banned, raw_txt, f"Quarantine leak term found: {banned!r}")


if __name__ == "__main__":
    unittest.main()
