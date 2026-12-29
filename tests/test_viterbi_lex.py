"""Strict Quality-Gate Unit Tests for Phase 3 Viterbi Recognizer v3."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

CATALOG_PATH = ROOT / "data" / "v3" / "glyph_catalog.json"
CORPUS_PATH = ROOT / "data" / "v3" / "corpus_v3.json"
CLUSTERS_PATH = ROOT / "data" / "v3" / "word_clusters.json"
PLATE_CAT_PATH = ROOT / "data" / "v3" / "plates" / "viterbi_glyph_catalog.png"
PLATE_S145_PATH = ROOT / "data" / "v3" / "plates" / "viterbi_s145_decode_check.png"


class TestViterbiLexiconV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        cls.corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
        cls.clusters = json.loads(CLUSTERS_PATH.read_text(encoding="utf-8"))

    def test_outputs_and_plates_exist(self) -> None:
        for p in (CATALOG_PATH, CORPUS_PATH, CLUSTERS_PATH, PLATE_CAT_PATH, PLATE_S145_PATH):
            self.assertTrue(p.exists(), f"Missing output: {p}")
            self.assertGreater(p.stat().st_size, 1024, f"Suspiciously small file: {p}")

    def test_alphabet_size_and_live_symbols(self) -> None:
        k = self.catalog["num_graphemes"]
        self.assertGreaterEqual(k, 18)
        self.assertLessEqual(k, 26)
        graphemes = self.catalog["graphemes"]
        self.assertEqual(len(graphemes), k)
        syms = [g["symbol"] for g in graphemes]
        self.assertEqual(len(syms), len(set(syms)), "Duplicate ASCII symbols assigned")
        for s in syms:
            self.assertEqual(len(s), 1)
            self.assertTrue(s.isascii() and s.islower())
        # Every glyph should actually be used in the corpus
        for g in graphemes:
            self.assertGreater(g["count"], 0, f"Dead grapheme: {g['gid']}")
            self.assertEqual(len(g["proto_hog"]), 64)
            self.assertEqual(len(g["proto_topo"]), 14)

    def test_deterministic_symbol_assignment_and_zero_leakage(self) -> None:
        import viterbi_lexicon as vl

        # Zero external nomenclature leakage in source or catalog
        forbidden = [r"\beva\b", r"\bcurrier\b", r"\bvoynich\b", r"\bzandbergen\b", r"\btakahashi\b", r"\bfreedman\b"]
        src_text = (SRC_DIR / "viterbi_lexicon.py").read_text(encoding="utf-8").lower()
        cat_text = json.dumps({k: v for k, v in self.catalog.items() if k not in ("graphemes", "bigram_logp")}).lower()
        for pat in forbidden:
            self.assertIsNone(re.search(pat, src_text), f"Forbidden term {pat} found in src/viterbi_lexicon.py")
            self.assertIsNone(re.search(pat, cat_text), f"Forbidden term {pat} found in glyph_catalog.json")

        # Re-running deterministic symbol rule reproduces exact symbol assignment
        copy_g = [dict(g) for g in self.catalog["graphemes"]]
        for g in copy_g:
            g["symbol"] = "?"
        reassigned, _ = vl.assign_deterministic_symbols(copy_g)
        re_map = {g["gid"]: g["symbol"] for g in reassigned}
        self.assertEqual(re_map, self.catalog["gid_to_symbol"])

    def test_protected_topological_archetypes_distinct(self) -> None:
        archs = {g["archetype"] for g in self.catalog["graphemes"]}
        self.assertIn("loop_stem_opener", archs, "Loop-stem opener archetype missing")
        self.assertIn("crossbar_bench", archs, "Crossbar bench archetype missing")
        self.assertTrue(
            "gallows_2leg" in archs or "gallows_1leg" in archs,
            "Tall gallows archetype missing",
        )
        self.assertTrue(
            "closed_oval" in archs,
            "Closed oval ring archetype missing",
        )
        # Opener and bench must have distinct GIDs
        openers = {g["gid"] for g in self.catalog["graphemes"] if g["archetype"] == "loop_stem_opener"}
        benches = {g["gid"] for g in self.catalog["graphemes"] if g["archetype"] == "crossbar_bench"}
        self.assertTrue(openers.isdisjoint(benches))

    def test_corpus_quality_gates(self) -> None:
        self.assertEqual(len(self.corpus["pages"]), 205)
        self.assertLess(self.corpus["repeat_ge4_rate"], 0.015, "Pathological >=4 repeat run rate too high")
        self.assertGreaterEqual(self.corpus["s145_opener_rate"], 0.15, "S145 loop-stem opener rate too low")
        self.assertLess(self.corpus["hapax_token_rate"], 0.28, "Hapax token rate too high")
        self.assertGreaterEqual(self.corpus["recurring_types_ge5"], 1400, "Too few recurring types (freq>=5)")
        self.assertLess(self.corpus["one_char_token_rate"], 0.10, "1-char token rate too high")

        # Verify actual page texts match gate independently
        rx = re.compile(r"(.)\1{3,}")
        rep4 = 0
        tot = 0
        for p in self.corpus["pages"].values():
            for l in p["lines"]:
                for w in l["words"]:
                    tot += 1
                    if rx.search(w["text"]):
                        rep4 += 1
        self.assertEqual(tot, self.corpus["total_words"])
        self.assertLess(rep4 / max(1, tot), 0.015)

    def test_word_clusters_schema(self) -> None:
        self.assertGreater(self.clusters["num_clusters_audited"], 20)
        self.assertEqual(len(self.clusters["clusters"]) > 0, True)
        sample = self.clusters["clusters"][0]
        for key in ("cluster_id", "size", "modal_text", "modal_purity", "mean_char_similarity", "mean_visual_cosine"):
            self.assertIn(key, sample)

    def test_transcribe_crop_real_and_synthetic(self) -> None:
        import viterbi_lexicon as vl

        # Empty/blank image returns empty clean dict
        blank = np.full((30, 80, 3), 245, dtype=np.uint8)
        res_blank = vl.transcribe_crop(blank)
        self.assertEqual(res_blank["text"], "")
        self.assertEqual(res_blank["gids"], [])
        self.assertEqual(res_blank["words"], [])

        # Real S145 word crop (RGB and grayscale)
        scan_fp = ROOT / "data" / "scans" / "S145.jpg"
        if not scan_fp.exists():
            return
        rgb = np.asarray(Image.open(scan_fp).convert("RGB"))
        w0 = next(
            w for l in self.corpus["pages"]["S145"]["lines"][1:6]
            for w in l["words"]
            if w["bbox"][2] >= 50 and w["bbox"][3] >= 18
        )
        x, y, bw, bh = w0["bbox"]
        crop_rgb = rgb[max(0, y - 3):y + bh + 3, max(0, x - 3):x + bw + 3]
        out_rgb = vl.transcribe_crop(crop_rgb)
        self.assertTrue(len(out_rgb["text"]) >= 2, f"Expected non-empty transcription, got {out_rgb}")
        self.assertEqual(len(out_rgb["gids"]), len(out_rgb["text"].replace(" ", "")))
        self.assertGreater(len(out_rgb["words"]), 0)

        # Grayscale variant
        crop_gray = np.mean(crop_rgb, axis=2).astype(np.uint8)
        out_gray = vl.transcribe_crop(crop_gray)
        self.assertTrue(len(out_gray["text"]) >= 2)

        # Synthetic dark oval + vertical stroke on light parchment
        synth = np.full((44, 96), 232, dtype=np.uint8)
        yy, xx = np.ogrid[:44, :96]
        ring = ((xx - 24) ** 2 / 81.0 + (yy - 22) ** 2 / 100.0 <= 1.2) & ((xx - 24) ** 2 / 81.0 + (yy - 22) ** 2 / 100.0 >= 0.48)
        synth[ring] = 32
        synth[10:34, 52:57] = 32
        synth[12:34, 68:73] = 32
        synth[12:17, 52:73] = 32
        out_synth = vl.transcribe_crop(synth)
        self.assertGreaterEqual(len(out_synth["gids"]), 2)


if __name__ == "__main__":
    unittest.main()
