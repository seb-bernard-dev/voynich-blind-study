#!/usr/bin/env python3
"""
Unit & Calibration Tests for Unsupervised Morphology Inducer (Phase 2).

Verifies:
1. >85% exact prefix-root-suffix recovery on synthetic agglutinative corpus
   vs shuffled null control.
2. Paradigm matrix fill density & prefix-suffix harmony MI (positive vs null).
3. Gallows-infixation ("superposition") test (planted positive vs random null).
4. Multiplicity quantifier Zipf monotonicity, repeat enrichment vs shuffled null,
   and countable diagram quantity correlation.
5. Phonotactic sonority wave & Sukhotin V/C class loading.
6. End-to-end pipeline JSON schema + visual proof plate generation.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import morphology_inducer as mi


def _make_synthetic_agglutinative(seed: int = 123):
    rng = np.random.default_rng(seed)
    prefixes = ["", "ba", "te", "pi", "mo", "nu"]
    suffixes = ["", "zu", "ke", "la", "ri", "so"]
    # 50 distinct 3-4 char roots constructed from disjoint inner consonants/vowels
    onsets = ["k", "t", "p", "f", "l", "r", "n", "m", "b", "g"]
    mids = ["e", "i", "u", "a", "o"]
    codas = ["x", "z", "v", "w", "s"]
    roots = []
    for i in range(50):
        o = onsets[i % len(onsets)]
        m = mids[(i // 2) % len(mids)]
        c = codas[(i // 10) % len(codas)]
        r = f"{o}{m}{c}"
        if r not in roots:
            roots.append(r)

    # Plant strong prefix-suffix harmony groups (optional flag handled separately)
    word_counts = {}
    gold = {}
    for r in roots:
        # Each root gets bare form plus ~80% of prefix-suffix combinations
        for p in prefixes:
            for s in suffixes:
                if (p == "" and s == "") or rng.random() < 0.72:
                    w = p + r + s
                    # Zipf-like frequency
                    freq = int(rng.integers(2, 25))
                    if p == "" and s == "":
                        freq += 15
                    word_counts[w] = freq
                    gold[w] = (p, r, s)
    return word_counts, gold


def _make_alphabet(chars, vowels, gallows):
    graphemes = []
    for i, c in enumerate(sorted(chars)):
        graphemes.append({
            "gid": f"G{i+1:02d}",
            "symbol": c,
            "sukhotin_class": "vowel" if c in vowels else "consonant",
            "is_gallows": c in gallows,
            "sub_tier": "gallows" if c in gallows else ("vowel" if c in vowels else "consonant"),
            "frequency": 100,
        })
    return {"graphemes": graphemes, "gallows": sorted(gallows)}


class TestMorphologyInducer(unittest.TestCase):
    def test_synthetic_agglutinative_recovery_gt_85_pct(self):
        word_counts, gold = _make_synthetic_agglutinative(seed=42)
        chars = sorted({c for w in word_counts for c in w})
        alpha = mi.load_alphabet_info(_make_alphabet(chars, {"a", "e", "i", "o", "u"}, set()), word_counts)

        res = mi.induce_morphology(word_counts, alpha)
        parses = res["word_parses"]

        self.assertEqual(set(parses.keys()), set(word_counts.keys()))
        exact_full = 0
        exact_root = 0
        for w, (gp, gr, gs) in gold.items():
            wp = parses[w]
            # Concatenation invariant
            self.assertEqual(wp["prefix"] + wp["stem"] + wp["suffix"], w)
            if (wp["prefix"], wp["stem"], wp["suffix"]) == (gp, gr, gs):
                exact_full += 1
            if wp["stem"] == gr:
                exact_root += 1

        full_acc = exact_full / len(gold)
        root_acc = exact_root / len(gold)
        self.assertGreater(full_acc, 0.85, f"Expected >85% exact P-R-S recovery, got {full_acc*100:.1f}%")
        self.assertGreater(root_acc, 0.85, f"Expected >85% exact root recovery, got {root_acc*100:.1f}%")
        self.assertLess(res["mdl_summary"]["compression_ratio"], 0.85)

        # Shuffled null control: shuffle characters within every word
        rng = np.random.default_rng(999)
        shuf_counts = {}
        for w, cnt in word_counts.items():
            arr = list(w)
            rng.shuffle(arr)
            sw = "".join(arr)
            shuf_counts[sw] = shuf_counts.get(sw, 0) + cnt
        shuf_alpha = mi.load_alphabet_info(_make_alphabet(chars, {"a", "e", "i", "o", "u"}, set()), shuf_counts)
        shuf_res = mi.induce_morphology(shuf_counts, shuf_alpha)

        # Real agglutinative corpus must compress FAR better than shuffled null
        self.assertLess(
            res["mdl_summary"]["compression_ratio"],
            shuf_res["mdl_summary"]["compression_ratio"] - 0.10,
            f"Real compression ({res['mdl_summary']['compression_ratio']:.3f}) should beat "
            f"shuffled null ({shuf_res['mdl_summary']['compression_ratio']:.3f})",
        )

    def test_paradigm_harmony_positive_vs_null(self):
        rng = np.random.default_rng(7)
        # Plant strict circumfix harmony groups
        groups = [
            (["ba", "pi"], ["zu", "ke"]),
            (["te", "nu"], ["la", "ri"]),
        ]
        roots = [f"{a}{b}{c}" for a in "ktpflrnm" for b in "eiu" for c in "xzw"][:45]
        wc_pos = {}
        wp_pos = {}
        wc_nul = {}
        wp_nul = {}
        all_p = ["ba", "pi", "te", "nu"]
        all_s = ["zu", "ke", "la", "ri"]
        for r in roots:
            for ps, ss in groups:
                for p in ps:
                    for s in ss:
                        w = p + r + s
                        wc_pos[w] = int(rng.integers(3, 15))
                        wp_pos[w] = {"prefix": p, "root": r, "stem": r, "suffix": s, "gallows_infix": None, "multiplicity": 1}
            # Independent random pairing for null control
            for p in all_p:
                for s in all_s:
                    if rng.random() < 0.5:
                        w = p + r + s
                        wc_nul[w] = int(rng.integers(3, 15))
                        wp_nul[w] = {"prefix": p, "root": r, "stem": r, "suffix": s, "gallows_infix": None, "multiplicity": 1}

        pos = mi.analyze_paradigms(wc_pos, wp_pos, n_roots=30, n_frames=16, n_perms=1000, seed=1)
        nul = mi.analyze_paradigms(wc_nul, wp_nul, n_roots=30, n_frames=16, n_perms=1000, seed=2)

        self.assertGreater(pos["prefix_suffix_harmony_type"]["mi_bits"], 0.8)
        self.assertLess(pos["prefix_suffix_harmony_type"]["p_value"], 0.01)
        self.assertGreater(nul["prefix_suffix_harmony_type"]["p_value"], 0.05)

    def test_gallows_infix_positive_and_null(self):
        rng = np.random.default_rng(11)
        # Positive: base words X+Y exist, and X+k+Y / X+t+Y are formed directly from them
        xs = ["ba", "te", "pi", "ma", "la", "na", "ra", "ga", "va", "za", "wa", "fa"]
        ys = ["re", "lu", "ne", "zu", "mo", "se", "vi", "en", "um", "ip", "el", "on"]
        # Pick 35 specific (x, y) pairs as attested base stems
        all_pairs = [(x, y) for x in xs for y in ys]
        rng.shuffle(all_pairs)
        base_pairs = all_pairs[:35]
        unrelated_left = ["pe", "fi", "ho", "ju", "ce", "xi", "bo", "du", "fo", "go", "lu", "mu"]
        unrelated_right = ["ka", "ta", "pa", "fa", "ca", "va", "za", "wa", "ya", "xa", "qa", "sa"]

        wc_pos = {}
        wp_pos = {}
        for x, y in base_pairs:
            base = x + y
            wc_pos[base] = 20
            wp_pos[base] = {"prefix": "", "root": base, "stem": base, "suffix": "", "gallows_infix": None, "multiplicity": 1}
        for x, y in base_pairs[:25]:
            for g in ("k", "t"):
                inf = x + g + y
                wc_pos[inf] = 10
                wp_pos[inf] = {"prefix": "", "root": x + y, "stem": inf, "suffix": "", "gallows_infix": g, "multiplicity": 1}
        # Add some non-matching distractor X+G+Y so flank recombination null isn't 100%
        for i in range(40):
            x = unrelated_left[i % len(unrelated_left)]
            y = unrelated_right[(i * 3) % len(unrelated_right)]
            base_other = x + unrelated_right[(i * 5 + 1) % len(unrelated_right)]
            wc_pos[base_other] = 5
            wp_pos[base_other] = {"prefix": "", "root": base_other, "stem": base_other, "suffix": "", "gallows_infix": None, "multiplicity": 1}
            inf = x + "k" + y
            wc_pos[inf] = 5
            wp_pos[inf] = {"prefix": "", "root": inf, "stem": inf, "suffix": "", "gallows_infix": "k", "multiplicity": 1}

        alpha = mi.load_alphabet_info(_make_alphabet(set("".join(wc_pos.keys())), set("aeiou"), {"k", "t"}), wc_pos)
        pos_res = mi.test_gallows_infixation(wc_pos, wp_pos, alpha, n_perms=1000, seed=5)
        self.assertLess(pos_res["word_level"]["p_value_flank_perm"], 0.01)
        self.assertGreater(pos_res["word_level"]["n_attested_gfree"], 40)

        # Null: random unmatched X+G+Y flanks
        wc_nul = {}
        wp_nul = {}
        for x, y in base_pairs:
            base = x + y
            wc_nul[base] = 20
            wp_nul[base] = {"prefix": "", "root": base, "stem": base, "suffix": "", "gallows_infix": None, "multiplicity": 1}
        for i in range(40):
            x = xs[rng.integers(0, len(xs))]
            y = ys[rng.integers(0, len(ys))]
            g = "k" if i % 2 == 0 else "t"
            inf = x + g + y
            wc_nul[inf] = 8
            wp_nul[inf] = {"prefix": "", "root": inf, "stem": inf, "suffix": "", "gallows_infix": g, "multiplicity": 1}
        nul_alpha = mi.load_alphabet_info(_make_alphabet(set("".join(wc_nul.keys())), set("aeiou"), {"k", "t"}), wc_nul)
        nul_res = mi.test_gallows_infixation(wc_nul, wp_nul, nul_alpha, n_perms=1000, seed=6)
        self.assertGreater(nul_res["word_level"]["p_value_flank_perm"], 0.05)

    def test_quantifier_monotonicity_and_diagram_correlation(self):
        # Plant strict Zipf monotonicity: 1x > 2x > 3x > 4x and perfect band_or_branch_count correlation
        tokens = []
        wc = {}
        wp = {}
        specs = [("kio", 200, 1), ("kiio", 80, 2), ("kiiio", 25, 3), ("kiiiio", 6, 4)]
        for w, cnt, band in specs:
            wc[w] = cnt
            wp[w] = {"prefix": "", "root": w, "stem": w, "suffix": "", "gallows_infix": None, "multiplicity": band}
            for i in range(cnt):
                tokens.append({
                    "page_id": "S163", "genre": "catalog", "quill": "Q1",
                    "context": "diagram_label", "line_idx": i % 6, "rel_line_idx": (i % 6) / 5.0,
                    "text": w, "pos_in_line": 0, "line_len": 1, "is_para_init": False,
                    "nearest_object_type": "tiered_jar", "band_or_branch_count": band,
                    "dominant_pigment": "green", "aspect_ratio": 1.0, "ring_idx": None,
                })
        q = mi.test_quantifiers(tokens, wc, wp, n_perms=500, seed=3)
        self.assertTrue(q["strict_zipf_monotonic_runs"])
        self.assertTrue(q["strict_zipf_monotonic_words"])
        self.assertAlmostEqual(q["spearman_runs_1_to_4"]["rho"], -1.0, places=3)
        self.assertGreater(q["diagram_correlations"]["band_or_branch_count"]["rho"], 0.99)
        self.assertLess(q["diagram_correlations"]["band_or_branch_count"]["p_value"], 0.01)
        self.assertGreater(q["adjacent_repeat_null_test"]["enrichment_ratio"], 1.5)
        self.assertGreaterEqual(len(q["minimal_pair_families"]), 1)

    def test_phonotactic_sonority_wave(self):
        # Strictly C-V-C-V words -> strong wave variance
        wc = {f"{c1}{v1}{c2}{v2}": 10 for c1 in "ktpf" for v1 in "ae" for c2 in "lrnm" for v2 in "io"}
        alpha = mi.load_alphabet_info(_make_alphabet(set("".join(wc.keys())), set("aeio"), set()), wc)
        ph = mi.analyze_phonotactics(wc, alpha, n_bins=8, n_perms=500, seed=9)
        self.assertLess(ph["wave_p_value"], 0.01)
        self.assertGreater(ph["sonority_wave"][-1]["mean_sonority"], ph["sonority_wave"][0]["mean_sonority"])

    def test_end_to_end_pipeline_and_plates(self):
        word_counts, _ = _make_synthetic_agglutinative(seed=17)
        chars = sorted({c for w in word_counts for c in w})
        alpha_json = _make_alphabet(chars, {"a", "e", "i", "o", "u"}, {"k", "t"})
        words_list = []
        wid = 0
        for w, cnt in sorted(word_counts.items())[:120]:
            for _ in range(min(cnt, 5)):
                words_list.append({
                    "word_id": f"W{wid}", "text": w, "gids": [], "bbox": [10, 10, 40, 20],
                    "pos_in_line": wid % 6, "line_len": 6, "is_para_init": (wid % 18 == 0),
                    "nearest_object_type": "tiered_jar" if wid % 10 == 0 else None,
                    "obj_traits": {"band_or_branch_count": (wid % 4) + 1} if wid % 10 == 0 else {},
                })
                wid += 1
        lines = [
            {"line_idx": i, "context": "paragraph", "words": words_list[i * 6:(i + 1) * 6]}
            for i in range(len(words_list) // 6)
        ]
        corpus_json = {
            "total_words": len(words_list),
            "total_lines": len(lines),
            "total_diagram_labels": 0,
            "pages": {"S004": {"genre": "botanical", "quill": "Q1", "lines": lines}},
        }
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            ap = tdp / "alphabet.json"
            cp = tdp / "corpus.json"
            op = tdp / "morphology.json"
            pdir = tdp / "plates"
            ap.write_text(json.dumps(alpha_json), encoding="utf-8")
            cp.write_text(json.dumps(corpus_json), encoding="utf-8")
            res = mi.run_pipeline(ap, cp, op, pdir, n_perms=200, seed=42)

            self.assertTrue(op.exists())
            loaded = json.loads(op.read_text(encoding="utf-8"))
            for key in ("word_parses", "prefixes", "suffixes", "roots", "paradigm_tables", "gallows_infix_test", "quantifier_test", "phonotactics"):
                self.assertIn(key, loaded)
            for p_name in ("morphology_paradigms.png", "morphology_quantifiers_sonority.png"):
                pp = pdir / p_name
                self.assertTrue(pp.exists())
                with Image.open(pp) as im:
                    self.assertGreater(im.width, 1500)
                    self.assertGreater(im.height, 1000)
            self.assertEqual(len(loaded["word_parses"]), res["metadata"]["total_unique_types"])


if __name__ == "__main__":
    unittest.main()
