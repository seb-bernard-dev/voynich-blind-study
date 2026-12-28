#!/usr/bin/env python3
"""Unit tests for Phase 3 src/codex_linker.py.

Covers:
1. Exact Benjamini-Hochberg FDR unit tests (monotonicity, order preservation, edge cases).
2. 5,000-trial Monte Carlo Type-I error calibration (alpha ~ 0.05, BH FWER control).
3. Planted Noun-vs-Verb Rosetta recovery (both codex-wide and within-page paired).
4. Planted Cross-Folio Hyperlink recovery (exact hypergeometric + BH FDR).
5. Planted Compound Recipe Multiplexing recovery (leave-self-out Botanical control).
6. Zero-fake Tier-1 promotion guarantee (under pure null, 0 false Tier-1 promotions).
7. Strict tabula rasa quarantine (no EVA/Currier/external jargon in src/codex_linker.py).
"""

from __future__ import annotations

import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT / "src"))

import codex_linker as cl  # noqa: E402


class TestCodexLinker(unittest.TestCase):
    def test_bh_fdr_exact(self) -> None:
        ps = [0.001, 0.02, 0.03, 0.25, 0.80]
        qs = cl.bh_fdr(ps)
        expected = [0.005, 0.05, 0.05, 0.3125, 0.80]
        for q, e in zip(qs, expected):
            self.assertAlmostEqual(q, e, places=6)

        # Unsorted input preserves mapping & handles monotonicity
        ps2 = [0.25, 0.001, 0.80, 0.03, 0.02]
        qs2 = cl.bh_fdr(ps2)
        exp2 = [0.3125, 0.005, 0.80, 0.05, 0.05]
        for q, e in zip(qs2, exp2):
            self.assertAlmostEqual(q, e, places=6)

        # Empty input
        self.assertEqual(cl.bh_fdr([]), [])

    def test_mc_type1_calibration_5000(self) -> None:
        cal = cl.monte_carlo_type1_calibration(n_trials=5000, alpha=0.05, seed=123)
        self.assertEqual(cal["n_trials"], 5000)
        self.assertTrue(cal["calibrated_ok"], f"Calibration failed: {cal}")
        self.assertAlmostEqual(cal["randomized_exact_type1_rate"], 0.05, delta=0.015)
        self.assertLessEqual(cal["strict_discrete_type1_rate"], 0.06)
        self.assertLessEqual(cal["bh_fdr_global_null_fwer_50tests"], 0.08)

    def test_planted_noun_vs_verb_rosetta_recovery(self) -> None:
        rng = np.random.default_rng(77)
        # Synthesize 20 pages with BOTH paragraph clauses and static labels
        # Plant prefix 'q' strongly in paragraphs (45%) vs labels (3%)
        # Plant prefix 'o' strongly in labels (40%) vs paragraphs (5%)
        pages_lines = {}
        labels = []
        stems = ["ka", "le", "mo", "ra", "ti", "nu", "sa", "po", "di", "ve"]
        for pi in range(20):
            sid = f"S{pi + 1:03d}"
            lines = []
            for li in range(8):
                ws = []
                for wi in range(10):
                    r = rng.random()
                    st = stems[int(rng.integers(0, len(stems)))]
                    if r < 0.45:
                        ws.append("q" + st + "r")
                    elif r < 0.50:
                        ws.append("o" + st + "l")
                    else:
                        ws.append("a" + st + "n")
                lines.append({"line_idx": li, "context": "paragraph", "para_idx": 0, "words": ws})
            pages_lines[sid] = lines
            for j in range(15):
                r = rng.random()
                st = stems[int(rng.integers(0, len(stems)))]
                if r < 0.03:
                    w = "q" + st + "r"
                elif r < 0.43:
                    w = "o" + st + "l"
                else:
                    w = "a" + st + "n"
                labels.append({"label_id": f"{sid}_L{j}", "scan_id": sid, "folio": f"{pi}r", "words": [w], "object_role": "jar_vessel"})

        wc = {}
        for lns in pages_lines.values():
            for ln in lns:
                for w in ln["words"]:
                    wc[w] = wc.get(w, 0) + 1
        for lb in labels:
            for w in lb["words"]:
                wc[w] = wc.get(w, 0) + 1
        morph = {
            "prefixes": [{"affix": "q"}, {"affix": "o"}, {"affix": "a"}],
            "suffixes": [{"affix": "r"}, {"affix": "l"}, {"affix": "n"}],
            "particles": [],
            "stems": [{"stem": st} for st in stems],
            "word_parses": {w: {"prefix": w[0], "stem": w[1:-1], "suffix": w[-1], "freq": c} for w, c in wc.items()},
        }
        res = cl.run_noun_vs_verb_rosetta(pages_lines, labels, morph, {"loop_stem_symbols": ["q"]}, rng, n_perm=1000)
        paired = {r["feature"]: r for r in res["families"]["rosetta_prefix_paired"]}
        self.assertTrue(paired["q"]["sig_fdr"])
        self.assertEqual(paired["q"]["direction"], "paragraph_operational")
        self.assertTrue(paired["o"]["sig_fdr"])
        self.assertEqual(paired["o"]["direction"], "label_nominal")
        self.assertGreater(paired["q"]["log2_or"], 2.0)
        self.assertLess(paired["o"]["log2_or"], -2.0)

    def test_planted_cross_folio_hyperlink_and_multiplexing_recovery(self) -> None:
        rng = np.random.default_rng(99)
        # 20 botanical monographs each owning 6 rare stems, plus 60 shared common stems
        common = [f"c{i:02d}" for i in range(60)]
        rare_pool = [f"b{bi:02d}s{si}" for bi in range(20) for si in range(6)]
        # Also distractor rare stems so universe is rich (~400 stems)
        noise = [f"z{i:03d}" for i in range(250)]

        per_scan = []
        pages_lines = {}
        # Botanical pages S005..S024
        for bi in range(20):
            sid = f"S{bi + 5:03d}"
            per_scan.append({"scan_id": sid, "folio": f"{bi + 1}r", "layout_class": "botanical_single"})
            own = [f"b{bi:02d}s{si}" for si in range(6)]
            words = list(own) * 4 + [common[i % len(common)] for i in range(60)] + [noise[(bi * 3 + k) % len(noise)] for k in range(3)]
            lines = [{"line_idx": i, "context": "paragraph", "para_idx": 0, "words": words[i * 10:(i + 1) * 10]} for i in range(len(words) // 10)]
            pages_lines[sid] = lines

        # Jar catalog S163..S167 — link S163 strongly to botanicals b00..b04
        for ji in range(5):
            sid = f"S{ji + 163:03d}"
            per_scan.append({"scan_id": sid, "folio": f"{ji + 88}r", "layout_class": "miniature_grid_catalog"})
            if ji == 0:
                words = [f"b{bi:02d}s{si}" for bi in range(5) for si in range(3)] + [common[i % len(common)] for i in range(65)]
            else:
                words = [noise[(ji * 17 + k) % len(noise)] for k in range(8)] + [common[i % len(common)] for i in range(72)]
            lines = [{"line_idx": i, "context": "paragraph", "para_idx": 0, "words": words[i * 10:(i + 1) * 10]} for i in range(len(words) // 10)]
            pages_lines[sid] = lines

        # Starred recipes S184..S188 — multiplex 10 distinct botanicals' stems in S184..S186!
        for ri in range(5):
            sid = f"S{ri + 184:03d}"
            per_scan.append({"scan_id": sid, "folio": f"{ri + 103}r", "layout_class": "dense_text_starred"})
            if ri < 3:
                words = [f"b{bi:02d}s0" for bi in range(12)] + [f"b{bi:02d}s1" for bi in range(12)] + [common[i % len(common)] for i in range(56)]
            else:
                words = [f"b{bi:02d}s2" for bi in range(8)] + [common[i % len(common)] for i in range(72)]
            lines = [{"line_idx": i, "context": "paragraph", "para_idx": 0, "words": words[i * 10:(i + 1) * 10]} for i in range(len(words) // 10)]
            pages_lines[sid] = lines

        # Extra noise filler pages so df of noise stays 2..4
        for ni in range(30):
            sid = f"S{ni + 50:03d}"
            per_scan.append({"scan_id": sid, "folio": f"{ni + 30}r", "layout_class": "botanical_single"})
            words = [noise[(ni * 8 + k) % len(noise)] for k in range(12)] + [common[i % len(common)] for i in range(68)]
            lines = [{"line_idx": i, "context": "paragraph", "para_idx": 0, "words": words[i * 10:(i + 1) * 10]} for i in range(len(words) // 10)]
            pages_lines[sid] = lines

        all_w = {w: 1 for lns in pages_lines.values() for ln in lns for w in ln["words"]}
        morph = {"word_parses": {w: {"prefix": "", "stem": w, "suffix": "", "freq": 1} for w in all_w}}
        codicology = {"per_scan": per_scan}

        graph = cl.build_cross_index_graph(codicology, pages_lines, [], morph, rng, n_perm=500)
        internal = graph.pop("_internal")
        # S163 MUST link significantly to botanical S005..S009
        sig_jar_links = [e for e in graph["edges"] if e["edge_type"] == "botanical_to_jar" and e["target"] == "S163"]
        self.assertGreaterEqual(len(sig_jar_links), 3, f"Expected planted jar links, got: {sig_jar_links}")

        # Starred recipes MUST multiplex massively more botanical signature stems than LSO botanical control
        mux = cl.run_recipe_multiplexing_test(codicology, pages_lines, morph, internal, rng, n_perm=1000, window_len=40)
        tmap = {t["id"]: t for t in mux["tests"]}
        self.assertGreater(tmap["starred_vs_bot_home_bots"]["diff"], 2.0)
        self.assertTrue(tmap["starred_vs_bot_home_bots"]["sig_fdr"])

    def test_no_fake_tier1_under_null(self) -> None:
        rng = np.random.default_rng(2026)
        rosetta = {
            "families": {
                "rosetta_prefix_paired": [{"feature": "x", "metric": "m", "obs": 0.1, "null_mean": 0.1, "p": 0.4, "q": 0.8, "n": 100, "direction": "paragraph_operational", "log2_or": 0.05, "sig_fdr": False}],
                "rosetta_prefix_codex": [],
            }
        }
        morph = {
            "prefixes": [{"affix": "x", "token_count": 50, "type_count": 10, "distinct_roots": 10, "h_succ": 2.0, "sample_roots": ["a"]}],
            "suffixes": [],
            "quantifiers": [],
            "particles": [],
            "stems": [],
        }
        d = cl.build_dictionary(morph, rosetta, {"families": {}}, {"families": {}}, {"profiles": {}, "stem_positional_lock": []}, {"loop_stem_symbols": []})
        self.assertEqual(d["tier_counts"]["tier_1"], 0)

    def test_zero_external_leakage_in_source(self) -> None:
        src = (ROOT / "src" / "codex_linker.py").read_text(encoding="utf-8").lower()
        forbidden = ["voynich", "eva ", "currier", "herbal a", "herbal b", "beinecke", "zodiac", "balneological", "latin"]
        for tok in forbidden:
            self.assertNotIn(tok, src, f"Forbidden external token found in src/codex_linker.py: {tok!r}")

    def test_label_alphabet_alignment_guard(self) -> None:
        gc = {"gid_to_symbol": {"G01": "e", "G02": "a", "G08": "p"}}
        good = [{"words": ["pe"], "gids": ["G08", "G01"]}]
        bad = [{"words": ["ke"], "gids": ["G08", "G01"]}]
        self.assertTrue(cl._verify_label_alphabet_alignment(good, gc)["aligned"])
        self.assertFalse(cl._verify_label_alphabet_alignment(bad, gc)["aligned"])

    def test_oov_label_words_parsed_consistently(self) -> None:
        morph = {
            "prefixes": [{"affix": "th"}, {"affix": "e"}],
            "suffixes": [{"affix": "qo"}, {"affix": "o"}],
            "word_parses": {"theko": {"prefix": "th", "stem": "ek", "suffix": "o", "freq": 5}},
        }
        parse = cl._make_parser(morph)
        # In-vocab word
        self.assertEqual(parse("theko"), ("th", "ek", "o"))
        # OOV label words MUST be stripped identically (never silently returned as bare stem!)
        self.assertEqual(parse("thzxyqo"), ("th", "zxy", "qo"))
        self.assertEqual(parse("ezxyqo"), ("e", "zxy", "qo"))
        # Short word respects min_rem guard (1-char prefix needs rem>=3)
        self.assertEqual(parse("eab"), ("", "eab", ""))
        self.assertEqual(parse("eabc"), ("e", "abc", ""))

    def test_length_matched_rosetta_blocks_pure_length_artifact(self) -> None:
        # Prefix 'x' only appears on len-4 words; labels are all len-2 -> codex may skew, lenmatched must NOT!
        rng = np.random.default_rng(11)
        pages_lines = {
            f"S{i:03d}": [{"line_idx": 0, "context": "paragraph", "para_idx": 0, "words": (["xaaa"] * 6 + ["bbbb"] * 6 + ["cc"] * 12)}]
            for i in range(1, 11)
        }
        labels = [
            {"label_id": f"L{i}_{j}", "scan_id": f"S{i:03d}", "folio": f"{i}r", "words": ["cc"], "object_role": "jar_vessel"}
            for i in range(1, 11) for j in range(12)
        ] + [
            {"label_id": f"LX{i}_{j}", "scan_id": f"S{i:03d}", "folio": f"{i}r", "words": ["xaaa" if j % 2 == 0 else "bbbb"], "object_role": "jar_vessel"}
            for i in range(1, 11) for j in range(6)
        ]
        all_w = {w: 1 for lns in pages_lines.values() for ln in lns for w in ln["words"]}
        for lb in labels:
            for w in lb["words"]:
                all_w[w] = 1
        morph = {
            "prefixes": [{"affix": "x"}, {"affix": "b"}],
            "suffixes": [],
            "particles": [],
            "stems": [{"stem": "aaa"}, {"stem": "bbb"}],
            "word_parses": {w: {"prefix": w[0] if len(w) == 4 else "", "stem": w[1:] if len(w) == 4 else w, "suffix": "", "freq": 1} for w in all_w},
        }
        res = cl.run_noun_vs_verb_rosetta(pages_lines, labels, morph, {"loop_stem_symbols": []}, rng, n_perm=500)
        lm = {r["feature"]: r for r in res["families"]["rosetta_prefix_lenmatched"]}
        self.assertFalse(lm["x"]["sig_fdr"], f"Pure length artifact should not fire lenmatched: {lm['x']}")


if __name__ == "__main__":
    unittest.main()
