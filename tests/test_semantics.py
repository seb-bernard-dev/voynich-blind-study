#!/usr/bin/env python3
"""Unit & Statistical Calibration Tests for Phase 2 Semantic Grounding."""

from __future__ import annotations

import json
import math
import pathlib
import re
import sys
import unittest

import numpy as np

ROOT = pathlib.Path("/Users/sebastienbernard/manuscrpipt")
sys.path.insert(0, str(ROOT / "src"))

import semantic_grounding as sg


def _make_rec(
    scan_id: str,
    genre: str,
    text: str,
    prefix: str,
    root: str,
    suffix: str,
    context: str = "paragraph",
    line_idx: int = 0,
    pos_in_line: int = 0,
    line_len: int = 6,
    is_para_init: bool = False,
    obj_type: str | None = None,
    obj_traits: dict | None = None,
    bbox: list[int] | None = None,
    gallows_infix: str | None = None,
    multiplicity: int = 1,
    quill: str = "Q0",
) -> dict:
    return {
        "scan_id": scan_id,
        "folio": scan_id,
        "genre": genre,
        "quill": quill,
        "line_idx": line_idx,
        "context": context,
        "word_id": f"{scan_id}_L{line_idx}_{pos_in_line}",
        "text": text,
        "gids": [],
        "bbox": bbox if bbox is not None else [100 + pos_in_line * 60, 100 + line_idx * 40, 48, 22],
        "pos_in_line": pos_in_line,
        "line_len": line_len,
        "is_para_init": is_para_init,
        "nearest_object_type": obj_type,
        "obj_traits": obj_traits or {},
        "prefix": prefix,
        "root": root,
        "gallows_infix": gallows_infix,
        "multiplicity": multiplicity,
        "suffix": suffix,
        "stem": root,
        "pos_id": None,
        "pos_title": None,
    }


def _make_page_meta(scan_id: str, genre: str, pigment: str = "green") -> dict:
    return {
        "scan_id": scan_id,
        "folio": scan_id,
        "genre": genre,
        "quill": "Q0",
        "width": 1600,
        "height": 2000,
        "aspect_ratio": 0.8,
        "dominant_pigment": pigment,
        "paint_fracs": {pigment: 0.08} if pigment != "ink_only" else {},
        "total_paint_frac": 0.08 if pigment != "ink_only" else 0.0,
    }


class TestSemanticGrounding(unittest.TestCase):

    def test_bh_fdr_exactness_and_monotonicity(self) -> None:
        pvals = [0.001, 0.04, 0.01, 0.50, 0.03]
        qvals = sg.bh_fdr(pvals)
        # Sorted p: [0.001, 0.01, 0.03, 0.04, 0.50]
        # Raw m*p/rank: [0.005, 0.025, 0.05, 0.05, 0.50]
        self.assertAlmostEqual(qvals[0], 0.005, places=6)
        self.assertAlmostEqual(qvals[2], 0.025, places=6)
        self.assertAlmostEqual(qvals[4], 0.05, places=6)
        self.assertAlmostEqual(qvals[1], 0.05, places=6)
        self.assertAlmostEqual(qvals[3], 0.50, places=6)
        # Monotonicity along sorted p
        order = np.argsort(pvals)
        sq = [qvals[i] for i in order]
        for i in range(len(sq) - 1):
            self.assertLessEqual(sq[i], sq[i + 1] + 1e-12)

    def test_monte_carlo_type1_calibration_5000(self) -> None:
        cal = sg.monte_carlo_type1_calibration(n_trials=5000, alpha=0.05, seed=2025)
        self.assertEqual(cal["n_trials"], 5000)
        self.assertTrue(cal["calibrated_ok"], msg=f"Calibration out of range: {cal}")
        # Randomized exact rate should be tightly centered on alpha = 0.05
        self.assertGreater(cal["randomized_exact_type1_rate"], 0.038)
        self.assertLess(cal["randomized_exact_type1_rate"], 0.062)
        # Strict discrete rate must be conservative (<= 0.062)
        self.assertLessEqual(cal["strict_discrete_type1_rate"], 0.062)
        # Global null FWER across 50 tests under BH FDR should stay near alpha=0.05
        self.assertLess(cal["bh_fdr_global_null_fwer_50tests"], 0.10)

    def test_planted_minimal_pair_recovery(self) -> None:
        records = []
        # Plant 30 jar labels with prefix "ok" + shared root, and 30 root labels bare + same root
        # Plus 20 wheel labels with unrelated prefix "ch"
        for i in range(30):
            rt = f"r{i:02d}"
            scan = "S163" if i < 15 else "S164"
            records.append(_make_rec(
                scan, "miniature_grid_catalog", f"ok{rt}a", "ok", rt, "a",
                context="diagram_label", line_idx=i, pos_in_line=0,
                obj_type="tiered_jar", obj_traits={"dominant_pigment": "red"},
                bbox=[100, 100 + i * 25, 50, 20],
            ))
            records.append(_make_rec(
                scan, "miniature_grid_catalog", f"{rt}a", "", rt, "a",
                context="diagram_label", line_idx=i, pos_in_line=1,
                obj_type="miniature_root", obj_traits={"dominant_pigment": "ochre"},
                bbox=[180, 100 + i * 25, 42, 20],
            ))
        for i in range(20):
            rt = f"w{i:02d}"
            records.append(_make_rec(
                "S128", "radial_wheel", f"ch{rt}e", "ch", rt, "e",
                context="diagram_label", line_idx=i,
                obj_type="wheel_figure_star", obj_traits={"dominant_pigment": "blue"},
            ))

        res = sg.run_minimal_pairs_and_affix_grounding(records, n_perm=1000, seed=7)
        self.assertGreaterEqual(res["n_same_page_minimal_pairs"], 30)
        jr = res["jar_vs_root_prefix_test"]
        self.assertIsNotNone(jr)
        self.assertGreater(jr["jar_prefixed_rate"], 0.95)
        self.assertLess(jr["root_leaf_prefixed_rate"], 0.05)
        self.assertLess(jr["p_upper"], 0.005)

        sigs = {(r["object_class"], r["slot"], r["value"]) for r in res["significant_object_class_enrichments"]}
        self.assertIn(("tiered_jar", "prefix", "ok"), sigs)
        self.assertIn(("miniature_root", "prefix", "∅"), sigs)
        self.assertIn(("wheel_figure_star", "prefix", "ch"), sigs)

        # Ensure Tier 1 promotion in dictionary strictly reflects FDR q < 0.05
        empty_tri = {"triangle_c": {"cyclic_series_top": []}, "triangle_b": {"top_multi_plant_recipes": [], "operational_predicates": []}, "topic_stems_sample": {}}
        dic = sg.build_semantic_dictionary(records, res, empty_tri, {}, {}, n_perm=500, seed=9)
        ok_entry = next(e for e in dic["prefixes"] if e["form"] == "ok")
        self.assertEqual(ok_entry["tier"], "Tier 1")
        self.assertLess(ok_entry["evidence"]["q"], 0.05)

    def test_planted_stem_triangulation_and_wheel_cycle(self) -> None:
        rng = np.random.default_rng(99)
        records = []
        page_meta = {}
        # 20 botanical pages, each with a signature stem "plXX" + common filler stems
        for b in range(20):
            sid = f"S{b + 10:03d}"
            pig = "green" if b % 2 == 0 else "red"
            page_meta[sid] = _make_page_meta(sid, "botanical_single", pigment=pig)
            sig_stem = f"pl{b:02d}"
            for rep in range(6):
                records.append(_make_rec(sid, "botanical_single", f"ok{sig_stem}a", "ok", sig_stem, "a", line_idx=rep, is_para_init=(rep == 0)))
            for f in range(10):
                fil = f"fi{f:02d}"
                records.append(_make_rec(sid, "botanical_single", f"da{fil}e", "da", fil, "e", line_idx=f % 4))

        # 60 background noise stems at comparable frequency (on other manuscript pages)
        # so the frequency-matched null pool contains both topic and non-topic stems.
        for n_i in range(60):
            ns = f"zz{n_i:02d}"
            sid = f"S{(n_i % 5) + 140:03d}"
            page_meta[sid] = _make_page_meta(sid, "conduit_figures", pigment="blue")
            for rep in range(6 + (n_i % 6)):
                records.append(_make_rec(
                    sid, "conduit_figures", f"da{ns}e", "da", ns, "e",
                    line_idx=rep, pos_in_line=n_i % 12,
                ))

        # Catalog page with inflection-shifted labels sharing EXACT stems & matching pigments!
        page_meta["S163"] = _make_page_meta("S163", "miniature_grid_catalog", pigment="green")
        for b in range(12):
            sig_stem = f"pl{b:02d}"
            pig = "green" if b % 2 == 0 else "red"
            records.append(_make_rec(
                "S163", "miniature_grid_catalog", f"ch{sig_stem}o", "ch", sig_stem, "o",
                context="diagram_label", line_idx=b, obj_type="miniature_root",
                obj_traits={"dominant_pigment": pig},
            ))

        # Starred recipe pages combining multiple distinct plant stems in same paragraph
        for s in range(10):
            sid = f"S{s + 185:03d}"
            page_meta[sid] = _make_page_meta(sid, "dense_text_starred", pigment="ink_only")
            st1, st2, st3 = f"pl{s:02d}", f"pl{(s + 1) % 20:02d}", f"pl{(s + 2) % 20:02d}"
            words = [st1, st2, st3, "op01", "op02", "op03", "fi01", "fi02"]
            for wi, rt in enumerate(words):
                records.append(_make_rec(
                    sid, "dense_text_starred", f"da{rt}y", "da", rt, "y",
                    line_idx=0, pos_in_line=wi, line_len=len(words), is_para_init=(wi == 0),
                ))

        # Wheel page with cyclic medial-slot permutation paradigm ("ok" + single char + "ar")
        page_meta["S128"] = _make_page_meta("S128", "radial_wheel", pigment="blue")
        cx, cy, rad = 1000.0, 876.0, 400.0
        for idx, ch in enumerate(["a", "e", "i", "o", "u", "d"]):
            th = idx * (2.0 * math.pi / 6.0)
            bx = int(cx + rad * math.cos(th))
            by = int(cy + rad * math.sin(th))
            records.append(_make_rec(
                "S128", "radial_wheel", f"ok{ch}ar", "ok", ch, "ar",
                context="diagram_label", line_idx=idx, obj_type="wheel_figure_star",
                bbox=[bx - 20, by - 10, 40, 20],
            ))

        res = sg.run_stem_triangulation(records, page_meta, n_perm=800, seed=42)
        self.assertGreater(res["triangle_a"]["stem_hit_rate_vs_bot_topic"], 0.90)
        self.assertEqual(res["triangle_a"]["raw_word_hit_rate_vs_bot"], 0.0)  # inflection-shifted!
        self.assertLess(res["triangle_a"]["p_upper"], 0.01)
        self.assertEqual(res["triangle_a"]["pigment_match_rate"], 1.0)
        self.assertLess(res["triangle_a"]["p_pigment_match"], 0.01)
        self.assertGreater(res["triangle_b"]["multi_plant_para_frac"], 0.90)
        self.assertLess(res["triangle_b"]["p_multi_plant"], 0.01)
        self.assertGreaterEqual(res["triangle_c"]["n_cyclic_series"], 1)
        med_fams = [s for s in res["triangle_c"]["cyclic_series_top"] if s["frame_type"] == "medial_slot_permutation"]
        self.assertGreaterEqual(len(med_fams), 1)
        self.assertEqual(med_fams[0]["unique_words"], 6)

    def test_taxonomic_radical_planted_signal_and_null(self) -> None:
        alpha_info = {"vowels": ["a", "e", "o"], "gallows": ["k", "t"], "k_graphemes": 10}
        # Planted: root initial 'k' dominates botanical_single, 's' dominates dense_text_starred
        records = []
        page_meta = {}
        for p in range(16):
            genre = "botanical_single" if p < 8 else "dense_text_starred"
            sid = f"S{p + 10:03d}"
            page_meta[sid] = _make_page_meta(sid, genre)
            init_ch = "k" if genre == "botanical_single" else "s"
            for i in range(15):
                rt = f"{init_ch}ar" if i < 12 else ("sar" if init_ch == "k" else "kar")
                records.append(_make_rec(sid, genre, rt, "", rt, "", line_idx=i // 5))
        res_sig = sg.run_taxonomic_radical_test(records, page_meta, alpha_info, n_perm=500, seed=11)
        init_test = next(t for t in res_sig["tests"] if t["feature"] == "root_initial_char" and t["domain"] == "visual_genre")
        self.assertLess(init_test["p"], 0.01)
        self.assertGreater(init_test["cramers_v"], 0.4)

        # Null: identical distribution across all pages
        rng = np.random.default_rng(12)
        for r in records:
            r["root"] = ("k" if rng.random() < 0.5 else "s") + "ar"
        res_null = sg.run_taxonomic_radical_test(records, page_meta, alpha_info, n_perm=500, seed=13)
        null_test = next(t for t in res_null["tests"] if t["feature"] == "root_initial_char" and t["domain"] == "visual_genre")
        self.assertGreater(null_test["p"], 0.05)

    def test_zero_external_leakage_in_code(self) -> None:
        src_text = (ROOT / "src" / "semantic_grounding.py").read_text(encoding="utf-8")
        # Reject prohibited historical/transcription/external language keywords
        forbidden = [
            r"\bEVA\b", r"\bCurrier\b", r"\bVoynich\b", r"\bBeinecke\b",
            r"\bLatin\b", r"\bGerman\b", r"\bOccitan\b", r"\bArabic\b",
            r"\bHebrew\b", r"\bzodiac\b", r"\balchemical\b",
            r"\banchiton\b", r"\boladabas\b", r"\bmichiton\b",
        ]
        for pat in forbidden:
            m = re.search(pat, src_text, flags=re.IGNORECASE)
            self.assertIsNone(m, msg=f"Forbidden external reference matched {pat!r}: {m.group(0) if m else ''}")

    def test_real_output_schema_and_tier_integrity(self) -> None:
        out_path = ROOT / "data" / "lang" / "semantics.json"
        if not out_path.exists():
            self.skipTest("data/lang/semantics.json not yet generated")
        data = json.loads(out_path.read_text(encoding="utf-8"))
        for key in (
            "metadata",
            "monte_carlo_type1_calibration",
            "minimal_pairs_and_affix_grounding",
            "stem_triangulation",
            "taxonomic_radical_test",
            "s207_and_wheel_center_forensics",
            "semantic_dictionary",
            "plates",
        ):
            self.assertIn(key, data)

        # Tier 1 honesty audit: EVERY Tier 1 entry MUST carry q < 0.05
        dic = data["semantic_dictionary"]
        self.assertGreaterEqual(len(dic["top_300_roots"]), 250)
        all_entries = (
            dic["prefixes"]
            + dic["suffixes"]
            + dic["gallows_infixes"]
            + dic["quantifiers"]
            + dic["top_300_roots"]
        )
        for ent in all_entries:
            self.assertIn(ent["tier"], ("Tier 1", "Tier 2", "Tier 3"))
            if ent["tier"] == "Tier 1":
                self.assertIn("q", ent["evidence"], msg=f"Tier 1 entry missing q: {ent}")
                self.assertLess(ent["evidence"]["q"], 0.05, msg=f"Overclaimed Tier 1 entry: {ent}")
            elif ent["tier"] == "Tier 2":
                self.assertIn("p", ent["evidence"], msg=f"Tier 2 entry missing p: {ent}")
                self.assertLess(ent["evidence"]["p"], 0.01, msg=f"Overclaimed Tier 2 entry: {ent}")
                if ent["evidence"].get("anchor_type") == "distributional_structural_lock":
                    self.assertIn("baseline_rate", ent["evidence"], msg=f"Tier 2 missing empirical baseline_rate: {ent}")
                    self.assertGreater(ent["evidence"]["rate"], ent["evidence"]["baseline_rate"], msg=f"Tier 2 rate not above baseline: {ent}")
            else:
                self.assertTrue(ent["evidence"].get("exploratory", False))

        # Verify BH FDR reproducibility on pigment_trait_enrichments (no silent truncation)
        mp = data["minimal_pairs_and_affix_grounding"]
        pig_rows = mp.get("pigment_trait_enrichments", [])
        if pig_rows:
            self.assertEqual(len(pig_rows), mp.get("pigment_trait_n_tests", len(pig_rows)))
            re_q = sg.bh_fdr([r["p_upper"] for r in pig_rows])
            for r, rq in zip(pig_rows, re_q):
                self.assertAlmostEqual(r["q_upper"], rq, places=5)

        # Verify zero external leakage in generated JSON
        raw = out_path.read_text(encoding="utf-8")
        for pat in (r"\bEVA\b", r"\bCurrier\b", r"\bVoynich\b", r"\bLatin\b", r"\bGerman\b", r"\bzodiac\b"):
            self.assertIsNone(re.search(pat, raw, flags=re.IGNORECASE), msg=f"External leak in JSON: {pat}")

        # Verify all 4 plates exist and are real images
        from PIL import Image
        for name, pstr in data["plates"].items():
            p = pathlib.Path(pstr)
            self.assertTrue(p.exists(), msg=f"Missing plate {name}: {p}")
            with Image.open(p) as im:
                self.assertGreaterEqual(im.size[0], 1200)
                self.assertGreaterEqual(im.size[1], 800)


if __name__ == "__main__":
    unittest.main()
