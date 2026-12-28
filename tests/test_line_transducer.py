#!/usr/bin/env python3
"""
Unit & synthetic cryptanalytic validation tests for src/line_transducer.py.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import line_transducer as lt


def _make_synthetic_dataset(lines_raw, n_folios: int = 10, seed: int = 0):
    """Wrap raw (words, ground_truth_stems) lines into our standard loader dict."""
    lines = []
    truth = {}
    for li, (words, stems) in enumerate(lines_raw):
        fg = f"F{li % n_folios:03d}"
        sid = f"SYN{li % (n_folios * 2):03d}"
        genre = "synthetic_a" if (li % 2 == 0) else "synthetic_b"
        regime = f"G{li % 5}"
        toks = []
        for pos, w in enumerate(words):
            wid = f"{sid}_L{li:04d}_W{pos:02d}"
            toks.append({
                "word_id": wid,
                "surface": w,
                "v3_text": w,
                "pos_in_line": pos,
                "line_len": len(words),
                "is_para_init": pos == 0,
            })
            truth[wid] = stems[pos]
        lines.append({
            "scan_id": sid,
            "folio_group": fg,
            "genre": genre,
            "regime": regime,
            "line_idx": li,
            "context": "paragraph",
            "tokens": toks,
        })
    folio_map = {ln["scan_id"]: ln["folio_group"] for ln in lines}
    return {
        "version": "synthetic",
        "text_field_used": "surface",
        "corpus_path": "<synthetic>",
        "n_pages": len(folio_map),
        "n_lines": len(lines),
        "n_tokens": sum(len(ln["tokens"]) for ln in lines),
        "lines": lines,
        "folio_map": folio_map,
        "regime_map": {},
    }, truth


class TestLineTransducerSynthetic(unittest.TestCase):
    def _stem_recovery_rate(self, cv_res, truth_map) -> float:
        hits = sum(1 for t in cv_res["oof_tokens"] if t["stem"] == truth_map[t["word_id"]])
        return hits / max(1, len(cv_res["oof_tokens"]))

    def test_positional_grille_cipher_recovery(self):
        """M1: Slot-specific prefix/suffix mask wrapping latent core stems (>90% recovery)."""
        rng = np.random.default_rng(101)
        stems_vocab = [
            "flmn", "ghpr", "rstw", "bcfg", "dhjk", "mnpv",
            "wxyz", "klms", "ntrv", "cqdf", "jlpw", "rgsn",
            "bcdf", "dfgh", "ghkl", "klmn", "mnrs", "vbcn",
        ]
        slot_pfx = {"SOLO": "q", "OPEN": "p", "SECOND": "t", "MEDIAL": "k", "PRECLOSE": "x", "CLOSE": "z"}
        slot_sfx = {"SOLO": "o", "OPEN": "a", "SECOND": "e", "MEDIAL": "i", "PRECLOSE": "u", "CLOSE": "y"}

        raw = []
        for _ in range(360):
            llen = int(rng.integers(5, 9))
            words, stems = [], []
            for pos in range(llen):
                st = str(stems_vocab[rng.integers(0, len(stems_vocab))])
                sl = lt.line_slot(pos, llen, "6slot")
                words.append(slot_pfx[sl] + st + slot_sfx[sl])
                stems.append(st)
            raw.append((words, stems))

        ds, truth = _make_synthetic_dataset(raw, n_folios=10)
        res = lt.run_cv_tournament(ds, n_folds=5, slot_mode="6slot")
        bpw = res["cv_bits_per_word_by_model"]
        rec = self._stem_recovery_rate(res, truth)

        self.assertGreater(rec, 0.90, f"Grille stem recovery too low: {rec:.3f}")
        self.assertLess(bpw["M1_grille_6slot"], bpw["M0_unigram"] - 0.5, f"M1 failed to beat M0_uni: {bpw}")
        self.assertLess(bpw["M1_grille_6slot"], bpw["M0_bigram"] - 0.2, f"M1 failed to beat M0_bi: {bpw}")

    def test_autokey_affix_carryover_line_reset_recovery(self):
        """M2: Line-reset autokey affix-carryover transducer beats M0/M1/no-reset (>90% recovery)."""
        rng = np.random.default_rng(202)
        stems_vocab = [
            "flmn", "ghpr", "rstw", "bcfg", "dhjk", "mnpv",
            "wxyz", "klms", "ntrv", "cqdf", "jlpw", "rgsn",
            "bcdf", "dfgh", "ghkl", "klmn", "mnrs", "vbcn",
        ]
        pfx_ring = ["q", "p", "t", "k"]
        sfx_ring = ["e", "i", "o", "u"]

        raw = []
        for _ in range(400):
            llen = int(rng.integers(6, 10))
            p_i = 0  # Strict reset at line start!
            s_i = 0
            words, stems = [], []
            for pos in range(llen):
                if pos > 0:
                    p_i = (p_i + 1) % len(pfx_ring)
                    s_i = (s_i + 1) % len(sfx_ring)
                st = str(stems_vocab[rng.integers(0, len(stems_vocab))])
                words.append(pfx_ring[p_i] + st + sfx_ring[s_i])
                stems.append(st)
            raw.append((words, stems))

        ds, truth = _make_synthetic_dataset(raw, n_folios=10)
        res = lt.run_cv_tournament(ds, n_folds=5, slot_mode="6slot")
        bpw = res["cv_bits_per_word_by_model"]
        rec = self._stem_recovery_rate(res, truth)

        self.assertGreater(rec, 0.90, f"Autokey stem recovery too low: {rec:.3f}")
        self.assertEqual(res["primary_winner"], "M2_transducer", f"Expected M2 winner, got {res['primary_winner']}: {bpw}")
        self.assertLess(bpw["M2_transducer"], bpw["M0_unigram"] - 1.0)
        self.assertLess(bpw["M2_transducer"], bpw["M1_grille_6slot"] - 0.3)
        self.assertLess(bpw["M2_transducer"], bpw["M2_transducer_noreset"] - 0.05)

    def test_2d_table_walk_progressive_shift_recovery(self):
        """M3: 2D progressive-shift table-walk automaton (>90% stem recovery & strong locality z)."""
        rng = np.random.default_rng(303)
        prefixes = ["qa", "pe", "ti", "ko", "bu", "dy"]
        suffixes = ["en", "ir", "um", "as", "cl", "mo"]
        # Latin-square assignment of diverse shared stems across the 2D grid (identifiable boundaries!)
        base_stems = [
            "flmn", "ghpr", "rstw", "bcfg", "dhjk", "mnpv",
            "wxyz", "klms", "ntrv", "cqdf", "jlpw", "rgsn",
        ]
        grid_stems = {}
        for r in range(len(prefixes)):
            for c in range(len(suffixes)):
                i1 = (r + c) % len(base_stems)
                i2 = (r + 2 * c + 1) % len(base_stems)
                grid_stems[(r, c)] = [base_stems[i1], base_stems[i2]]

        raw = []
        for _ in range(420):
            llen = int(rng.integers(5, 9))
            r = int(rng.integers(0, len(prefixes)))
            c = int(rng.integers(0, len(suffixes)))
            dr, dc = (0, 1) if rng.random() < 0.5 else (1, 0)
            words, stems = [], []
            for pos in range(llen):
                if pos > 0:
                    r = (r + dr) % len(prefixes)
                    c = (c + dc) % len(suffixes)
                st = grid_stems[(r, c)][int(rng.integers(0, 2))]
                words.append(prefixes[r] + st + suffixes[c])
                stems.append(st)
            raw.append((words, stems))

        ds, truth = _make_synthetic_dataset(raw, n_folios=10)
        res = lt.run_cv_tournament(ds, n_folds=5, slot_mode="6slot")
        bpw = res["cv_bits_per_word_by_model"]
        rec = self._stem_recovery_rate(res, truth)
        m3d = res["m3_tablewalk_diagnostics"]

        self.assertGreater(rec, 0.90, f"Table-walk stem recovery too low: {rec:.3f}")
        self.assertLess(bpw["M3_tablewalk"], bpw["M0_unigram"] - 1.5, f"M3 failed vs M0_uni: {bpw}")
        self.assertLess(bpw["M3_tablewalk"], bpw["M1_grille_6slot"] - 1.0, f"M3 failed vs M1: {bpw}")
        self.assertGreater(m3d["local_step_z"], 3.0, f"Expected strong 2D locality z, got {m3d}")

    def test_zero_train_on_test_leakage(self):
        """Mutating held-out test fold tokens MUST leave trained fold suite bit-for-bit identical."""
        rng = np.random.default_rng(404)
        raw = []
        for _ in range(120):
            llen = 6
            ws = [f"{rng.choice(['q','p','t'])}stem{rng.integers(0,12)}{rng.choice(['e','o'])}" for _ in range(llen)]
            raw.append((ws, ws))
        ds, _ = _make_synthetic_dataset(raw, n_folios=10)
        fold_map = lt.assign_folio_folds(ds["lines"], n_folds=5)
        self.assertTrue(lt.verify_zero_folio_overlap(ds["lines"], fold_map))

        train_lines = [ln for ln in ds["lines"] if fold_map[ln["folio_group"]] != 0]
        test_lines = [ln for ln in ds["lines"] if fold_map[ln["folio_group"]] == 0]
        # Verify disjoint folio sets
        self.assertTrue({ln["folio_group"] for ln in train_lines}.isdisjoint({ln["folio_group"] for ln in test_lines}))

        s1 = lt.FoldModelSuite().fit(train_lines)
        # Completely scramble test lines (should have ZERO effect on training!)
        for ln in test_lines:
            for tok in ln["tokens"]:
                tok["surface"] = "zzzyyyxxx999"
        train_lines_after = [ln for ln in ds["lines"] if fold_map[ln["folio_group"]] != 0]
        s2 = lt.FoldModelSuite().fit(train_lines_after)

        self.assertEqual(s1.morph.prefixes, s2.morph.prefixes)
        self.assertEqual(s1.morph.suffixes, s2.morph.suffixes)
        self.assertEqual(dict(s1.word_counts), dict(s2.word_counts))
        self.assertEqual(s1.r_order, s2.r_order)
        self.assertEqual(s1.c_order, s2.c_order)
        self.assertEqual(s1.effective_params(), s2.effective_params())

    def test_probability_normalization_and_bh_fdr(self):
        """Verify proper probability sums and exact BH FDR monotonicity."""
        oov = lt.CharBigramOOV(alpha=0.5).fit(["ab", "ba", "aa", "bb"])
        # Sum over all strings of length 1..4 must be <= 1.0 (strictly proper!)
        alpha = ["a", "b"]
        total_p = 0.0
        for L in range(1, 5):
            for idx in range(2 ** L):
                w = "".join(alpha[(idx >> b) & 1] for b in range(L))
                total_p += 2.0 ** oov.log2_prob(w)
        self.assertLessEqual(total_p, 1.0 + 1e-9)
        self.assertGreater(total_p, 0.2)

        wb = lt.WBConditional()
        for e in ["x", "x", "y"]:
            wb.add("c", e)
        backs = [0.5, 0.3, 0.2]
        probs = wb.full_probs("c", ["x", "y", "z"], backs)
        self.assertAlmostEqual(sum(probs), 1.0, places=12)

        # Exact BH FDR check
        ps = [0.001, 0.02, 0.03, 0.50]
        qs = lt.benjamini_hochberg(ps)
        expected = [0.004, 0.04, 0.04, 0.50]
        for q, ex in zip(qs, expected):
            self.assertAlmostEqual(q, ex, places=12)

    def test_atomic_write_and_null_type1(self):
        """Atomic JSON write + no false regime collapse on i.i.d. random tokens."""
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "out.json"
            lt.atomic_write_json(p, {"ok": True, "n": 42})
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            with open(p) as f:
                self.assertEqual(json.load(f), {"ok": True, "n": 42})

        rng = np.random.default_rng(505)
        vocab = [f"{a}{b}{c}{d}" for a in "pqtk" for b in "aeiou" for c in "lmn" for d in "xy"]
        toks = []
        for i in range(600):
            w = str(vocab[rng.integers(0, len(vocab))])
            p_s = w[0] if rng.random() < 0.3 else ""
            s_s = w[-1] if rng.random() < 0.3 else ""
            st = w[len(p_s):len(w) - len(s_s)] or w
            toks.append({
                "surface": w,
                "core": st,
                "stem": st,
                "pfx": p_s,
                "sfx": s_s,
                "stripped_pfx": p_s,
                "stripped_sfx": s_s,
                "regime": f"G{i % 5}",
            })
        rc = lt.run_regime_collapse_test(toks, n_perms=200, n_workers=1, seed=7)
        # On pure i.i.d. random uniform words, stripping first/last char is no better than random positions
        self.assertGreater(rc["global_summary"]["core_global_p"], 0.01)


class TestLineTransducerArtifacts(unittest.TestCase):
    def test_v4_outputs_if_present(self):
        mp = ROOT / "data/v4/transducer_models.json"
        sp = ROOT / "data/v4/dedrifted_stream.json"
        if not mp.exists() or not sp.exists():
            self.skipTest("data/v4/transducer_*.json not generated yet")

        with open(mp) as f:
            models = json.load(f)
        with open(sp) as f:
            stream = json.load(f)

        self.assertEqual(models["metadata"]["n_pages"], 205)
        self.assertEqual(stream["n_pages"], 205)
        self.assertEqual(models["metadata"]["n_tokens"], stream["n_tokens"])
        self.assertEqual(models["metadata"]["n_perms"], 5000)

        # Recompute BH FDR exactness on global family, pairwise, and kasiski
        gf = models["regime_collapse_test"]["global_fdr_family"]
        recomp = lt.benjamini_hochberg(gf["p_values"])
        for a, b in zip(recomp, gf["q_values"]):
            self.assertAlmostEqual(a, b, places=5)

        pr = models["regime_collapse_test"]["pairwise_results"]
        recomp_c = lt.benjamini_hochberg([r["p_core_vs_rand"] for r in pr])
        for r, q in zip(pr, recomp_c):
            self.assertAlmostEqual(r["q_core_vs_rand"], q, places=5)

        kt = models["kasiski_discovery"]["fdr_tests"]
        recomp_k = lt.benjamini_hochberg([r["p_value"] for r in kt])
        for r, q in zip(kt, recomp_k):
            self.assertAlmostEqual(r["q_value"], q, places=5)

        # Verify apples-to-apples de-drift summary & finite surprise_bits on every token
        ds = models["cv_tournament"]["dedrift_summary"]
        self.assertGreaterEqual(ds["mean_wrapper_saved_bits"], 0.0)
        self.assertIn("mean_factored_saved_bits", ds)
        n_seen = 0
        for sid, pdata in stream["pages"].items():
            for ln in pdata["lines"]:
                for t in ln["tokens"]:
                    self.assertTrue(t["core"])
                    self.assertTrue(t["stem"])
                    self.assertTrue(math.isfinite(t["surprise_bits"]))
                    self.assertGreater(t["surprise_bits"], 0.0)
                    self.assertIn("factored_baseline_bits", t)
                    self.assertIn("m2_surp_bits", t)
                    n_seen += 1
        self.assertEqual(n_seen, stream["n_tokens"])

        # Plates exist and are valid PNGs
        for p in models["plates"]:
            pp = ROOT / p if not Path(p).is_absolute() else Path(p)
            self.assertTrue(pp.exists(), f"Missing plate: {pp}")
            self.assertGreater(pp.stat().st_size, 50_000)


if __name__ == "__main__":
    unittest.main()
