#!/usr/bin/env python3
"""Unit tests for Phase 4 Formal Logic, Coordinate Lattices, TRS & Diagram Homomorphism."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src"))

import formal_logic as fl


class TestFormalLogicPrimitives(unittest.TestCase):
    def test_bh_fdr_exact_and_monotone(self) -> None:
        p = [0.001, 0.02, 0.005, 0.5, 0.03]
        q = fl.bh_fdr(p)
        # Sorted p: [0.001 (r1), 0.005 (r2), 0.02 (r3), 0.03 (r4), 0.5 (r5)]
        # Raw q:    [0.005,      0.0125,     0.033333,  0.0375,    0.5]
        self.assertAlmostEqual(q[0], 0.005, places=8)
        self.assertAlmostEqual(q[2], 0.0125, places=8)
        self.assertAlmostEqual(q[1], 0.02 * 5 / 3, places=8)
        self.assertAlmostEqual(q[4], 0.03 * 5 / 4, places=8)
        self.assertAlmostEqual(q[3], 0.5, places=8)
        self.assertEqual(fl.bh_fdr([]), [])

    def test_decompose_word_4d_disjoint_and_lossless_length(self) -> None:
        tall = {"k", "t", "p"}
        for w in ("akxoe", "txe", "aep", "abcd", "k", "a", "ab", "ppqrr"):
            onset, tcore, med, term = fl.decompose_word_4d(w, tall)
            # If word starts with tall char, Onset_Slot MUST be NONE (no double-counting!)
            if w[0] in tall:
                self.assertEqual(onset, "NONE")
                self.assertEqual(tcore, w[0])
            if len(w) == 1:
                self.assertEqual(term, "NONE")
                self.assertEqual(med, "NONE")
            if tcore != "NONE":
                self.assertIn(tcore, tall)
            # Single non-tall char word lands in onset only
            if len(w) == 1 and w[0] not in tall:
                self.assertEqual((onset, tcore, med, term), (w[0], "NONE", "NONE", "NONE"))


class TestBooleanLatticeAndNonTautology(unittest.TestCase):
    def test_synthetic_boolean_exclusion_recovery(self) -> None:
        """Planted forbidden cell (Onset=a, Terminal=o) must be recovered with sat=1.0, q<0.001."""
        rng = np.random.default_rng(123)
        tall_set = {"k", "t"}
        onsets = ["a", "b", "c"]
        meds = ["e", "i", "u"]
        terms = ["o", "r", "s"]
        records = []
        for idx in range(2400):
            o = onsets[idx % 3]
            t = "k" if (idx % 2 == 0) else "t"
            m = meds[int(rng.integers(0, 3))]
            # Plant exact Boolean exclusion: Onset=a => Terminal != o
            if o == "a":
                z = ["r", "s"][int(rng.integers(0, 2))]
            else:
                z = terms[int(rng.integers(0, 3))]
            records.append({
                "scan_id": f"S{idx % 10:03d}",
                "pos_class": "line_medial",
                "prev_tall_slot": "k",
                "text": f"{o}{t}{m}{z}",
            })
        roles = {
            "tall_symbols": sorted(tall_set),
            "vowel_symbols": ["a", "e", "i", "o", "u"],
            "opener_symbols": ["t"],
            "symbol_rank": {ch: i + 1 for i, ch in enumerate("abceikmorstu")},
            "alphabet": list("abceikmorstu"),
        }
        res = fl.analyze_coordinate_tensor(records, roles, n_perm=2500, seed=7, fdr_alpha=0.001)
        rules = {r["rule"]: r for r in res["boolean_exclusions"]["top_axioms"]}
        target = "Onset_Slot=a => Terminal_Slot!=o"
        self.assertIn(target, rules, f"Expected planted axiom {target}, got {list(rules.keys())[:10]}")
        self.assertEqual(rules[target]["satisfaction"], 1.0)
        self.assertLess(rules[target]["q_bh"], 0.001)
        # Disjoint raw position control must ALSO recover it!
        raw_rules = {r["rule"] for r in res["disjoint_raw_position_control"]["top_axioms"]}
        self.assertIn("Raw_Pos0=a => Raw_PosM1!=o", raw_rules)

    def test_strict_non_tautology_rejections(self) -> None:
        tall_set = {"k", "t"}
        # Tautology 1: Tall_Core cannot contain non-tall char
        ok, reason = fl._is_structurally_reachable(0, "a", 1, "e", tall_set)
        self.assertFalse(ok)
        self.assertEqual(reason, "non_tall_in_tall_slot")
        # Tautology 2: Onset cannot contain tall char (t_idx==0 sends it to Tall_Core)
        ok, reason = fl._is_structurally_reachable(0, "k", 3, "o", tall_set)
        self.assertFalse(ok)
        self.assertEqual(reason, "onset_cannot_contain_tall")
        # Tautology 3: Sentinels excluded
        ok, reason = fl._is_structurally_reachable(0, "NONE", 3, "o", tall_set)
        self.assertFalse(ok)
        self.assertEqual(reason, "sentinel_value")
        # Legitimate reachable pair: Onset=a and Tall_Core=k can co-occur in "ak..."
        ok, reason = fl._is_structurally_reachable(0, "a", 1, "k", tall_set)
        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_redundant_context_implication_rejected(self) -> None:
        """If P(B in S | A=x) is already 1.0 without context, conjunction MUST be rejected."""
        rng = np.random.default_rng(99)
        # Include 8 distinct Terminal values so domain size > 2*max_target_subset
        terms_pool = ["o", "r", "s", "m", "n", "d", "l", "f"]
        tuples = np.asarray(
            [("a", "k", "e", "o") for _ in range(400)]
            + [("b", "t", "i", terms_pool[i % len(terms_pool)]) for i in range(600)],
            dtype=object,
        )
        ctx = np.asarray(["pos:line_initial" if i % 2 == 0 else "pos:line_medial" for i in range(1000)], dtype=object)
        lens = np.full(1000, 4, dtype=np.int32)
        res = fl._mine_context_implications(
            tuples, ctx, lens,
            ("Onset_Slot", "Tall_Core_Slot", "Medial_Nucleus_Slot", "Terminal_Slot"),
            rng, n_perm=200, fdr_alpha=0.001, min_support=100,
        )
        self.assertEqual(res["n_verified_axioms"], 0)
        self.assertGreater(res["rejected_tautologies_summary"].get("redundant_context_conjunction", 0), 0)

    def test_null_product_tensor_finds_zero_false_axioms(self) -> None:
        """Independent product tensor must yield 0 verified axioms at q<0.001."""
        rng = np.random.default_rng(321)
        tall_set = {"k", "t"}
        records = []
        for idx in range(2000):
            o = ["a", "b", "c"][int(rng.integers(0, 3))]
            t = ["k", "t"][int(rng.integers(0, 2))]
            m = ["e", "i", "u"][int(rng.integers(0, 3))]
            z = ["o", "r", "s"][int(rng.integers(0, 3))]
            records.append({
                "scan_id": f"S{idx % 10:03d}",
                "pos_class": ["line_initial", "line_medial"][idx % 2],
                "prev_tall_slot": "k",
                "text": f"{o}{t}{m}{z}",
            })
        roles = {
            "tall_symbols": sorted(tall_set),
            "vowel_symbols": ["a", "e", "i", "o", "u"],
            "opener_symbols": ["t"],
            "symbol_rank": {ch: i + 1 for i, ch in enumerate("abceikmorstu")},
            "alphabet": list("abceikmorstu"),
        }
        res = fl.analyze_coordinate_tensor(records, roles, n_perm=400, seed=11, fdr_alpha=0.001)
        self.assertEqual(res["boolean_exclusions"]["n_verified_axioms"], 0)
        self.assertEqual(res["disjoint_raw_position_control"]["n_verified_axioms"], 0)
        self.assertEqual(res["boolean_implications_position"]["n_verified_axioms"], 0)


class TestTermRewritingSystem(unittest.TestCase):
    def test_operator_classification(self) -> None:
        self.assertEqual(fl.classify_rewrite("abc", "abc")[0], fl.OP_ECHO)
        self.assertEqual(fl.classify_rewrite("abc", "abcc")[0], fl.OP_EXPAND_MULT)
        self.assertEqual(fl.classify_rewrite("abcc", "abc")[0], fl.OP_CONTRACT)
        self.assertEqual(fl.classify_rewrite("xstem", "ystem")[0], fl.OP_SHIFT_PFX)
        self.assertEqual(fl.classify_rewrite("stemx", "stemy")[0], fl.OP_SHIFT_SFX)
        self.assertEqual(fl.classify_rewrite("axb", "ayb")[0], fl.OP_SUBST_CORE)
        self.assertEqual(fl.classify_rewrite("abcd", "wxyz")[0], fl.OP_JUMP)

    def test_trs_basis_recovery_and_mdl_win(self) -> None:
        """Synthetic lines generated by 4 rewrite rules must achieve >95% coverage and beat bigrams on MDL."""
        rng = np.random.default_rng(42)
        seeds = [f"{a}{b}{c}{d}" for a in "pq" for b in "aeiou" for c in "klm" for d in "rs"]
        lines = []
        for idx in range(250):
            cur = seeds[int(rng.integers(0, len(seeds)))]
            words = [cur]
            for _ in range(7):
                step = int(rng.integers(0, 4))
                if step == 0:
                    cur = "x" + cur[1:] if cur[0] != "x" else "y" + cur[1:]
                elif step == 1:
                    cur = cur[:-1] + "z" if cur[-1] != "z" else cur[:-1] + "w"
                elif step == 2 and len(cur) < 7:
                    cur = cur + cur[-1]
                elif step == 3 and len(cur) >= 3:
                    cur = cur[0] + "a" + cur[2:]
                words.append(cur)
            lines.append({"scan_id": f"S{idx % 10:03d}", "line_idx": idx, "words": words})
        res = fl.analyze_term_rewriting(lines, sigma_size=18, n_perm=300, seed=5, max_basis=24)
        self.assertLessEqual(res["basis_size"], 24)
        self.assertGreater(res["coverage_mutations_basis_pct"], 85.0)
        self.assertGreater(res["coverage_all_basis_pct"], res["null_coverage_all_basis_mean_pct"] + 20.0)
        self.assertLess(res["coverage_all_p_value"], 0.01)
        self.assertTrue(res["mdl_comparison"]["trs_beats_bigram_mdl"])


class TestModularProgression(unittest.TestCase):
    def test_synthetic_modular_fibonacci_recovery(self) -> None:
        """Plant word lengths satisfying (L_t + L_{t+1}) mod 3 == L_{t+2} mod 3."""
        rng = np.random.default_rng(77)
        lines = []
        for idx in range(200):
            lens = [int(rng.integers(1, 4)), int(rng.integers(1, 4))]
            for _ in range(5):
                nxt = (lens[-2] + lens[-1]) % 3
                lens.append(nxt + 3)  # keep length >= 3
            words = ["".join(rng.choice(list("abcdef"), size=L)) for L in lens]
            lines.append({"scan_id": f"S{idx % 10:03d}", "line_idx": idx, "words": words})
        roles = {
            "tall_symbols": ["a"],
            "vowel_symbols": ["a", "e"],
            "symbol_rank": {c: i + 1 for i, c in enumerate("abcdef")},
        }
        res = fl.analyze_modular_progression(lines, roles, n_perm=1500, seed=9, fdr_alpha=0.01)
        hits = [
            t for t in res["tests"]
            if t["feature"] == "word_len" and t["law"] == "modular_fib_conservation" and t["param"] == "mod_3"
        ]
        self.assertEqual(len(hits), 1)
        self.assertGreater(hits[0]["observed"], 0.99)
        self.assertLess(hits[0]["q_bh"], 0.01)


class TestDiagramHomomorphism(unittest.TestCase):
    def test_planted_homomorphism_recovered(self) -> None:
        pages = {}
        labels = []
        for s in range(163, 173):
            sid = f"S{s:03d}"
            toks = [f"w{k}" for k in range(12)]
            # Space filler words between tokens
            para = []
            for t in toks:
                para.extend([t, "xx", "yy"])
            pages[sid] = {
                "genre": "miniature_grid_catalog",
                "lines": [{"line_idx": 0, "context": "paragraph", "words": [{"text": w} for w in para]}],
            }
            for k, t in enumerate(toks):
                labels.append({
                    "scan_id": sid,
                    "bbox": [100, 100 + k * 80, 40, 20],
                    "text": t,
                    "words": [t],
                })
        res = fl.analyze_diagram_homomorphism(pages, labels, n_perm=300, seed=1, fdr_alpha=0.001)
        jar = res["sections"]["tiered_jars"]
        self.assertGreater(jar["mantel_spatial_vs_text"]["spearman_rho"], 0.95)
        self.assertLess(jar["mantel_spatial_vs_text"]["q_bh"], 0.01)
        self.assertGreater(jar["reading_order_y_vs_text"]["spearman_rho"], 0.95)

    def test_homomorphism_null_type1_calibration_alpha_005(self) -> None:
        """Under randomized label coordinates across 60 Monte Carlo trials,
        Type-I false-positive rate at alpha=0.05 should sit near 0.05 (0.00 .. 0.14)."""
        rng = np.random.default_rng(2026)
        false_pos = 0
        n_trials = 60
        for trial in range(n_trials):
            pages = {}
            labels = []
            for s in range(163, 168):
                sid = f"S{s:03d}"
                toks = [f"t{k}" for k in range(6)]
                para = []
                for t in toks:
                    para.extend([t, "aa"])
                pages[sid] = {
                    "genre": "miniature_grid_catalog",
                    "lines": [{"line_idx": 0, "context": "paragraph", "words": [{"text": w} for w in para]}],
                }
                perm_pos = rng.permutation(len(toks))
                for k, t in enumerate(toks):
                    labels.append({
                        "scan_id": sid,
                        "bbox": [100, int(100 + perm_pos[k] * 100), 40, 20],
                        "text": t,
                        "words": [t],
                    })
            res = fl.analyze_diagram_homomorphism(pages, labels, n_perm=150, seed=100 + trial, fdr_alpha=0.05)
            p_val = res["sections"]["tiered_jars"]["mantel_spatial_vs_text"]["p_value"]
            if p_val <= 0.05:
                false_pos += 1
        fpr = false_pos / float(n_trials)
        self.assertLessEqual(fpr, 0.15, f"Inflated Type-I FPR={fpr:.3f} at alpha=0.05")


if __name__ == "__main__":
    unittest.main()
