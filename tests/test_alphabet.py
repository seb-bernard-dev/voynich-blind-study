#!/usr/bin/env python3
"""Unit and empirical quality-gate tests for Phase 2 canonical alphabet pipeline."""

from __future__ import annotations

import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT / "src"))

import canonical_alphabet as ca  # noqa: E402

ALPHABET_PATH = ROOT / "data" / "lang" / "alphabet.json"
CORPUS_PATH = ROOT / "data" / "lang" / "corpus.json"
PLATES_DIR = ROOT / "data" / "lang" / "plates"


class TestAlphabetAlgorithms(unittest.TestCase):
    """Pure algorithmic & synthetic calibration tests."""

    def test_segment_line_gaps_preserves_trailing_hook(self) -> None:
        """A narrow trailing -9 hook 4 px right of a glyph MUST stay attached."""
        # Word 1: [10..42] + gap 4px + trailing hook [46..54] (width 8 <= 0.92 * 16)
        # Inter-word gap: 15px
        # Word 2: [69..108]
        core = np.zeros(125, dtype=np.int32)
        core[10:42] = 6
        core[46:54] = 5  # trailing hook
        core[69:108] = 6
        spans = ca.segment_line_gaps(core, core, x_height=16.0, gap_thresh_override=9.0)
        self.assertEqual(len(spans), 2, f"Expected 2 words (hook attached), got {spans}")
        self.assertEqual(spans[0], (10, 54))
        self.assertEqual(spans[1], (69, 108))

    def test_segment_line_gaps_minimal_pair_split(self) -> None:
        """Genuine inter-word gaps split cleanly without merging neighboring words."""
        core = np.zeros(180, dtype=np.int32)
        # Three words with 3-px intra-word kerns and 14-px inter-word spaces
        core[5:20] = 5
        core[23:38] = 5
        core[52:68] = 5
        core[71:88] = 5
        core[102:130] = 5
        spans = ca.segment_line_gaps(core, core, x_height=16.0, gap_thresh_override=9.0)
        self.assertEqual(len(spans), 3, f"Expected 3 words, got {spans}")

    def test_extract_ink_rejects_paint_washes(self) -> None:
        """Colored green/blue/rust-red paint washes must be excluded from dark-ink mask."""
        rgb = np.full((240, 320, 3), [215, 204, 178], dtype=np.uint8)  # warm parchment
        # Green leaf wash
        rgb[50:110, 40:100] = [95, 152, 92]
        # Blue wash
        rgb[50:110, 120:180] = [80, 118, 165]
        # Rust-red wash
        rgb[50:110, 200:260] = [176, 78, 66]
        # Neutral warm-sepia handwriting ink strokes (preserves parchment hue balance)
        rgb[150:170, 60:64] = [74, 65, 48]
        rgb[150:170, 74:78] = [72, 63, 46]
        rgb[155:162, 64:74] = [76, 67, 50]

        masks = ca.extract_ink_and_paint_masks(rgb)
        # Paint patches must NOT leak into dark ink
        self.assertLess(float(np.mean(masks["ink"][55:105, 45:95])), 0.05)
        self.assertLess(float(np.mean(masks["ink"][55:105, 125:175])), 0.05)
        self.assertLess(float(np.mean(masks["ink"][55:105, 205:255])), 0.05)
        # Neutral ink glyph MUST be detected
        self.assertGreater(float(np.mean(masks["ink"][152:168, 60:64])), 0.65)
        self.assertGreater(float(np.mean(masks["ink"][152:168, 74:78])), 0.65)

    def test_sukhotin_recovers_synthetic_vowels(self) -> None:
        """On a strict synthetic CV/VC corpus, Sukhotin recovers the planted vowels."""
        # 0, 1 = vowels; 2, 3, 4, 5, 6 = consonants
        rng = np.random.default_rng(7)
        adj = np.zeros((7, 7), dtype=np.int64)
        vowels = [0, 1]
        cons = [2, 3, 4, 5, 6]
        for _ in range(4000):
            # Alternate C-V-C-V words
            word = [int(rng.choice(cons)), int(rng.choice(vowels)), int(rng.choice(cons)), int(rng.choice(vowels))]
            for a, b in zip(word, word[1:]):
                adj[a, b] += 1
                adj[b, a] += 1
        res = ca.run_sukhotin_algorithm(adj, max_vowels=5)
        pred_vowels = set(int(i) for i in np.where(res["is_vowel"])[0])
        self.assertEqual(pred_vowels, {0, 1}, f"Expected vowels {{0, 1}}, got {pred_vowels}")

    def test_deterministic_symbol_assignment(self) -> None:
        """Symbols are unique lowercase ASCII letters assigned strictly by feature sort."""
        stats = [
            {"gid": "G01", "is_vowel": True, "is_gallows": False, "loops_b1": 0.1, "rel_descender": 0.0, "crossbar_bridge": 0.0, "freq_rank": 1},
            {"gid": "G02", "is_vowel": True, "is_gallows": False, "loops_b1": 1.1, "rel_descender": 0.0, "crossbar_bridge": 0.0, "freq_rank": 2},
            {"gid": "G03", "is_vowel": False, "is_gallows": False, "loops_b1": 0.0, "rel_descender": 0.0, "crossbar_bridge": 0.0, "freq_rank": 3},
            {"gid": "G04", "is_vowel": False, "is_gallows": True, "loops_b1": 1.0, "rel_descender": 0.0, "crossbar_bridge": 0.4, "freq_rank": 4},
        ]
        out1 = ca.assign_deterministic_symbols([dict(s) for s in stats])
        out2 = ca.assign_deterministic_symbols([dict(s) for s in stats])
        self.assertEqual([g["symbol"] for g in out1], [g["symbol"] for g in out2])
        syms = [g["symbol"] for g in out1]
        self.assertEqual(len(syms), len(set(syms)))
        # Vowel with higher loop count gets 'a'; lower gets 'e'
        self.assertEqual(out1[1]["symbol"], "a")
        self.assertEqual(out1[0]["symbol"], "e")
        # Plain consonant sorts before tall gallows consonant
        self.assertEqual(out1[2]["symbol"], "y")
        self.assertEqual(out1[3]["symbol"], "s")

    def test_collapse_allographs_merges_split_twins(self) -> None:
        """Two artificially split prototypes with identical bitmap & context collapse first."""
        rng = np.random.default_rng(11)
        k_init = 6
        bmps = np.zeros((k_init, 24 * 24), dtype=np.float32)
        for i in range(k_init):
            base = rng.random(24 * 24).astype(np.float32)
            bmps[i] = base
        # Make prototype 5 an almost exact twin of prototype 0!
        bmps[5] = bmps[0] + 0.01 * rng.random(24 * 24).astype(np.float32)
        topos = rng.random((k_init, 9)).astype(np.float32) * 0.5
        topos[5] = topos[0] + 0.01
        counts = np.array([500, 400, 350, 300, 280, 120], dtype=np.int64)
        # Identical distributional words for 0 and 5
        seqs = []
        for _ in range(200):
            seqs.append([1, 0, 2])
            seqs.append([1, 5, 2])
            seqs.append([3, 4, 1])
        mapping, trace = ca._collapse_allographs(seqs, bmps, topos, counts, k_target_min=4, k_target_max=5, k_stop=5)
        self.assertEqual(int(mapping[0]), int(mapping[5]), f"Expected twin prototypes 0 and 5 to merge, trace={trace}")

    def test_em_visual_disambiguate_strictly_respects_visual_margin(self) -> None:
        """Visual EM fixes borderline ambiguous flips toward attested multi-page words, NEVER overriding unambiguous glyphs."""
        # Attested word (0, 1, 2) appears across 4 scans; noisy (0, 3, 2) appears once (borderline 1->3);
        # unambiguous (0, 4, 2) appears once with huge visual distance margin (must NOT flip!)
        word_ranges = []
        word_pages = []
        canon_ids = []
        top_ids = []
        top_dists = []

        for p_idx in range(4):
            for _ in range(3):
                s = len(canon_ids)
                canon_ids.extend([0, 1, 2])
                top_ids.extend([[0, 3, 4], [1, 3, 4], [2, 3, 4]])
                top_dists.extend([[0.2, 0.8, 0.9], [0.2, 0.8, 0.9], [0.2, 0.8, 0.9]])
                word_ranges.append((s, s + 3))
                word_pages.append(f"S00{p_idx+4}")

        # Ambiguous noisy word (0, 3, 2): slot 1 prefers 3 (d=0.40) slightly over 1 (d=0.44, ratio=1.10!)
        s_amb = len(canon_ids)
        canon_ids.extend([0, 3, 2])
        top_ids.extend([[0, 4, 5], [3, 1, 4], [2, 4, 5]])
        top_dists.extend([[0.2, 0.9, 1.0], [0.40, 0.44, 0.95], [0.2, 0.9, 1.0]])
        word_ranges.append((s_amb, s_amb + 3))
        word_pages.append("S020")

        # Unambiguous distinct word (0, 4, 2): slot 1 strongly prefers 4 (d=0.20) over 1 (d=0.80, ratio=4.0!)
        s_un = len(canon_ids)
        canon_ids.extend([0, 4, 2])
        top_ids.extend([[0, 5, 6], [4, 1, 5], [2, 5, 6]])
        top_dists.extend([[0.2, 0.9, 1.0], [0.20, 0.80, 0.95], [0.2, 0.9, 1.0]])
        word_ranges.append((s_un, s_un + 3))
        word_pages.append("S021")

        decoded, meta = ca.em_visual_disambiguate(
            np.array(canon_ids, dtype=np.int32),
            np.array(top_ids, dtype=np.int32),
            np.array(top_dists, dtype=np.float32),
            word_ranges,
            word_pages,
            dist_ratio_max=1.34,
            min_doc_freq=3,
            n_iters=2,
        )
        self.assertEqual(decoded[s_amb:s_amb + 3].tolist(), [0, 1, 2])
        self.assertEqual(decoded[s_un:s_un + 3].tolist(), [0, 4, 2])
        self.assertEqual(meta["flipped_slots"], 1)

    def test_zero_external_leakage_in_source(self) -> None:
        """Verify zero EVA, Currier, or outside language dictionary tokens in source."""
        src = (ROOT / "src" / "canonical_alphabet.py").read_text(encoding="utf-8")
        forbidden = [
            r"\bEVA\b",
            r"\bCurrier\b",
            r"\bVoynich\b",
            r"\bBeinecke\b",
            r"\bLatin\b",
            r"\bGerman\b",
            r"\bqokedy\b",
            r"\bdaiin\b",
            r"\bchedy\b",
            r"\bshedy\b",
        ]
        for pat in forbidden:
            self.assertIsNone(re.search(pat, src, flags=re.IGNORECASE), f"Forbidden pattern found: {pat}")


class TestEmpiricalOutputs(unittest.TestCase):
    """Empirical quality gates across all 205 scans."""

    @classmethod
    def setUpClass(cls) -> None:
        if not ALPHABET_PATH.exists() or not CORPUS_PATH.exists():
            raise unittest.SkipTest("alphabet.json / corpus.json not generated yet")
        cls.alphabet = json.loads(ALPHABET_PATH.read_text(encoding="utf-8"))
        cls.corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))

    def test_alphabet_cardinality_and_schema(self) -> None:
        k = self.alphabet["num_graphemes"]
        self.assertGreaterEqual(k, 18)
        self.assertLessEqual(k, 25)
        self.assertEqual(len(self.alphabet["graphemes"]), k)
        syms = [g["symbol"] for g in self.alphabet["graphemes"]]
        self.assertEqual(len(syms), len(set(syms)))
        for s in syms:
            self.assertRegex(s, r"^[a-z]$")
        # Confirm Sukhotin found both vowels and consonants
        roles = Counter(g["role"] for g in self.alphabet["graphemes"])
        self.assertGreaterEqual(roles["vowel"], 2)
        self.assertGreaterEqual(roles["consonant"] + roles["gallows"], 10)

    def test_corpus_quality_gates(self) -> None:
        # Must cover all 205 content scans S004..S208
        self.assertEqual(len(self.corpus["pages"]), 205)
        self.assertIn("S004", self.corpus["pages"])
        self.assertIn("S208", self.corpus["pages"])

        # Recompute metrics from scratch to cross-check!
        wf = Counter()
        total_words = 0
        one_char = 0
        diag_labels = 0
        valid_obj_types = {
            "tiered_jar", "miniature_root", "miniature_leaf",
            "wheel_figure_star", "wheel_emblem", "conduit_figure", "margin_tag",
        }
        valid_contexts = {"paragraph", "polar_ring", "diagram_label"}

        for sid, pg in self.corpus["pages"].items():
            self.assertIn("genre", pg)
            self.assertIn("quill", pg)
            self.assertIn("lines", pg)
            for ln in pg["lines"]:
                ctx = ln["context"]
                self.assertIn(ctx, valid_contexts)
                for wd in ln["words"]:
                    wf[wd["text"]] += 1
                    total_words += 1
                    if len(wd["text"]) == 1:
                        one_char += 1
                    self.assertEqual(len(wd["gids"]), len(wd["text"]))
                    self.assertEqual(len(wd["bbox"]), 4)
                    if ctx == "diagram_label":
                        diag_labels += 1
                        self.assertIn(wd["nearest_object_type"], valid_obj_types)
                        tr = wd["obj_traits"]
                        self.assertIsInstance(tr, dict)
                        self.assertIn(tr["dominant_pigment"], {"red", "green", "blue", "ochre", "ink_only"})
                        self.assertIn("aspect_ratio", tr)
                        self.assertIn("band_or_branch_count", tr)

        hapax_types = sum(1 for c in wf.values() if c == 1)
        hapax_tok_rate = hapax_types / total_words
        types_ge5 = sum(1 for c in wf.values() if c >= 5)
        one_char_rate = one_char / total_words

        self.assertEqual(total_words, self.corpus["total_words"])
        self.assertEqual(diag_labels, self.corpus["total_diagram_labels"])
        self.assertGreater(diag_labels, 150)
        self.assertLess(hapax_tok_rate, 0.28, f"hapax_token_rate={hapax_tok_rate:.4f} >= 0.28")
        self.assertGreaterEqual(types_ge5, 1200, f"recurring_types_ge5={types_ge5} < 1200")
        self.assertLess(one_char_rate, 0.12, f"one_char_token_rate={one_char_rate:.4f} >= 0.12")

    def test_required_plates_exist_and_valid(self) -> None:
        expected = [
            "canonical_alphabet.png",
            "verified_diagram_labels.png",
            "baseline_overlay_S145.png",
            "baseline_overlay_S163.png",
            "baseline_overlay_S128.png",
            "baseline_overlay_S206.png",
        ]
        for fname in expected:
            p = PLATES_DIR / fname
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 15000, f"Plate too small: {p}")
            with Image.open(p) as im:
                self.assertGreater(im.width, 400)
                self.assertGreater(im.height, 400)


if __name__ == "__main__":
    unittest.main()
