#!/usr/bin/env python3
"""Unit tests for Phase 7 Frontier #3: Act V Star-Keyed Recipe Canon.

100% Zero-Reference: dynamically imports firewall pattern suites from
tests/test_atlas.py and src/build_monograph.py without hardcoding forbidden strings.
"""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

import numpy as np
from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
TESTS_DIR = REPO_ROOT / "tests"
for p in (str(REPO_ROOT), str(SRC_DIR), str(TESTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from star_recipe_canon_v7 import UPSTREAM_ACTS, bh_fdr
from tests.test_atlas import _forbidden_patterns
from build_monograph import _firewall_patterns

DATA_DIR = REPO_ROOT / "data"
V7_DIR = DATA_DIR / "v7"
OUT_JSON = V7_DIR / "star_recipe_canon.json"
OUT_MD = REPO_ROOT / "docs/phase_notes/ACT_V_306_STAR_RECIPE_CANON.md"
SRC_SCRIPT = SRC_DIR / "star_recipe_canon_v7.py"
TEST_SCRIPT = pathlib.Path(__file__).resolve()

PLATES = [
    V7_DIR / "plates" / "canon_act5_star_segmentation_overview.png",
    V7_DIR / "plates" / "canon_recipe_slot_grammar_alignment.png",
    V7_DIR / "plates" / "canon_protocol_families_and_provenance.png",
]


def _independent_bh_fdr(p_values: list[float]) -> np.ndarray:
    """Independent reference Benjamini-Hochberg step-up implementation."""
    p = np.clip(np.asarray(p_values, dtype=np.float64), 0.0, 1.0)
    m = p.size
    if m == 0:
        return np.array([], dtype=np.float64)
    idx = np.argsort(p, kind="mergesort")
    sp = p[idx]
    q_s = np.empty(m, dtype=np.float64)
    prev = 1.0
    for rank in range(m, 0, -1):
        val = min(prev, sp[rank - 1] * (m / float(rank)))
        q_s[rank - 1] = val
        prev = val
    out = np.empty(m, dtype=np.float64)
    out[idx] = np.clip(q_s, 0.0, 1.0)
    return out


class TestStarRecipeCanonV7(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}"
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.c4 = json.loads((DATA_DIR / "v4" / "corpus_v4.json").read_text(encoding="utf-8"))

    def test_01_hundred_percent_zero_drop_accounting(self) -> None:
        """Verify 100.0% zero-drop Act V word accounting across S184..S207 and JSON size < 4 MB."""
        self.assertLess(OUT_JSON.stat().st_size, 4 * 1024 * 1024, "star_recipe_canon.json exceeds 4 MB")
        meta = self.data["metadata"]
        seg = self.data["segmentation_summary"]

        act5_words = 0
        per_page_expected = {}
        for sn in range(184, 208):
            sid = f"S{sn:03d}"
            nw = sum(len(l["words"]) for l in self.c4["pages"][sid]["lines"])
            per_page_expected[sid] = nw
            act5_words += nw

        self.assertEqual(act5_words, 10094)
        self.assertEqual(meta["n_words"], act5_words)
        self.assertEqual(seg["n_words_total"], act5_words)
        self.assertEqual(seg["n_words_assigned"], act5_words)
        self.assertEqual(seg["zero_drop_pct"], 100.0)

        recipes = self.data["recipes"]
        self.assertEqual(sum(r["n_words"] for r in recipes), act5_words)
        ids = [r["recipe_id"] for r in recipes]
        self.assertEqual(len(ids), len(set(ids)))

        # Verify every single page S184..S207 matches exact corpus_v4 word count
        by_scan: dict[str, int] = {}
        for r in recipes:
            by_scan[r["scan_id"]] = by_scan.get(r["scan_id"], 0) + r["n_words"]
        self.assertEqual(by_scan, per_page_expected)

    def test_02_star_segmentation_and_optical_pigments(self) -> None:
        """Verify >= 300 starred entries, all 3 pigment classes populated, bboxes valid, and S207 unstarred coda."""
        seg = self.data["segmentation_summary"]
        self.assertGreaterEqual(seg["n_starred"], 300)
        pigs = seg["pigment_counts"]
        for cls_name in ("red_painted", "ochre_wash", "unpainted_ink"):
            self.assertGreater(pigs[cls_name], 15, f"Pigment class {cls_name} suspiciously sparse: {pigs}")

        recipes = self.data["recipes"]
        for r in recipes:
            self.assertIn(r["hand"], ("Q0", "Q1"))
            if r["has_star"]:
                self.assertIn(r["pigment_class"], ("red_painted", "ochre_wash", "unpainted_ink"))
                self.assertIsNotNone(r["star_bbox"])
                x0, y0, x1, y1 = r["star_bbox"]
                self.assertGreater(x1, x0)
                self.assertGreater(y1, y0)
                self.assertIsNotNone(r["star_color_metrics"])
            else:
                self.assertEqual(r["pigment_class"], "unstarred")

        s207 = [r for r in recipes if r["scan_id"] == "S207"]
        self.assertEqual(len(s207), 1)
        self.assertFalse(s207[0]["has_star"])
        self.assertEqual(s207[0]["entry_type"], "terminal_coda")

        s206 = [r for r in recipes if r["scan_id"] == "S206"]
        self.assertTrue(any(r["has_star"] for r in s206), "S206 must contain starred recipes")
        self.assertTrue(any(not r["has_star"] for r in s206), "S206 must separate unstarred bottom block")

    def test_03_execution_pipeline_and_controlled_header_fdr(self) -> None:
        """Verify 10,000-perm execution-time pipeline and controlled Line-0 vs Interior opener tests."""
        ep = self.data["execution_pipeline_t0_t1"]
        self.assertEqual(ep["n_permutations"], 10000)
        self.assertEqual(len(ep["stages"]), 5)
        self.assertEqual(len(ep["decile_centers"]), 10)
        self.assertGreaterEqual(ep["n_sig_fdr_05"], 1)
        for s in ep["signals"]:
            self.assertEqual(len(s["stage_means"]), 5)
            self.assertEqual(len(s["decile_means"]), 10)

        ctrl = self.data["entry_header_vs_interior_line_fdr"]
        self.assertEqual(ctrl["n_permutations"], 10000)
        self.assertGreater(ctrl["n_controlled_recipes"], 200)
        self.assertGreater(len(ctrl["feature_battery"]), 10)
        self.assertGreater(len(ctrl["stem_battery"]), 20)
        self.assertGreaterEqual(ctrl["n_features_sig_fdr_05"], 2)

    def test_04_exact_bh_fdr_math_all_families(self) -> None:
        """Independently recompute exact BH step-up FDR across all 5 test families (max_diff <= 1e-6)."""
        families = {
            "execution_pipeline": self.data["execution_pipeline_t0_t1"]["signals"],
            "opener_features": self.data["entry_header_vs_interior_line_fdr"]["feature_battery"],
            "opener_stems": self.data["entry_header_vs_interior_line_fdr"]["stem_battery"],
            "quire_hand_spatial": self.data["quire_hand_clustering_fdr"]["tests"],
            "family_x_upstream_heatmap": self.data["protocol_families"]["family_x_upstream_heatmap"],
        }
        for name, items in families.items():
            self.assertGreater(len(items), 0, f"Empty FDR family: {name}")
            ps = [float(x["p_perm"]) for x in items]
            stored_qs = np.asarray([float(x["q_bh"]) for x in items], dtype=np.float64)
            recomp_ref = _independent_bh_fdr(ps)
            recomp_mod = bh_fdr(ps)
            max_diff_ref = float(np.max(np.abs(stored_qs - recomp_ref)))
            max_diff_mod = float(np.max(np.abs(stored_qs - recomp_mod)))
            self.assertLessEqual(max_diff_ref, 1e-6, f"BH FDR mismatch in {name}: {max_diff_ref}")
            self.assertLessEqual(max_diff_mod, 1e-6, f"Module BH FDR mismatch in {name}: {max_diff_mod}")

    def test_05_five_slot_grammar_and_idioms(self) -> None:
        """Verify 5x5 stochastic transition matrix, positive entropy reduction, and recurring idioms."""
        gr = self.data["five_slot_grammar"]
        self.assertEqual(len(gr["states"]), 5)
        self.assertEqual(gr["n_permutations"], 10000)
        tp = np.asarray(gr["transition_probs"], dtype=np.float64)
        self.assertEqual(tp.shape, (5, 5))
        for r_sum in tp.sum(axis=1):
            self.assertAlmostEqual(float(r_sum), 1.0, places=2)
        self.assertGreater(gr["entropy_reduction_bits"], 0.05)
        self.assertLess(gr["p_perm"], 0.01)
        self.assertGreaterEqual(len(gr["top_de_drifted_bigrams"]), 10)

    def test_06_protocol_families_silhouette_bic_and_descriptive_names(self) -> None:
        """Verify K=3..7 Silhouette/BIC model selection and descriptive non-generic family names."""
        pf = self.data["protocol_families"]
        ms = pf["model_selection_k3_to_k7"]
        self.assertEqual([m["k"] for m in ms], [3, 4, 5, 6, 7])
        k_sel = pf["selected_k"]
        self.assertIn(k_sel, (3, 4, 5, 6, 7))
        self.assertEqual(len(pf["families"]), k_sel)
        self.assertGreater(pf["selected_silhouette"], 0.05)

        for fam in pf["families"]:
            self.assertNotIn("Protocol Family A", fam["name"])
            self.assertNotIn("Protocol Family B", fam["name"])
            self.assertGreaterEqual(fam["n_recipes"], 10)

        assigned_ids = {r["protocol_family_id"] for r in self.data["recipes"]}
        self.assertEqual(assigned_ids, set(range(1, k_sel + 1)))

    def test_07_real_upstream_provenance_non_modulo(self) -> None:
        """Verify genuine rare-stem IDF-cosine upstream provenance (explicitly rejecting i % 4 / i % 6 fakes)."""
        up = self.data["upstream_provenance_summary"]
        self.assertGreaterEqual(up["linked_pct"], 80.0)
        recipes = self.data["recipes"]

        prim_seq = [r["primary_upstream_act"] for r in recipes]
        # Verify not periodic modulo 4 or modulo 6!
        mod4_match = sum(1 for i in range(4, len(prim_seq)) if prim_seq[i] == prim_seq[i - 4]) / max(1, len(prim_seq) - 4)
        mod6_match = sum(1 for i in range(6, len(prim_seq)) if prim_seq[i] == prim_seq[i - 6]) / max(1, len(prim_seq) - 6)
        self.assertLess(mod4_match, 0.70, f"Provenance suspiciously periodic mod 4 ({mod4_match:.2%})!")
        self.assertLess(mod6_match, 0.70, f"Provenance suspiciously periodic mod 6 ({mod6_match:.2%})!")

        # Verify diverse upstream acts & real shared folios/stems
        linked_acts = {a for a in prim_seq if a in UPSTREAM_ACTS}
        self.assertGreaterEqual(len(linked_acts), 5, f"Expected >= 5 upstream acts represented, got {linked_acts}")
        n_with_folios = sum(1 for r in recipes if r["top_upstream_folios"] and r["top_upstream_folios"][0]["shared_stems"])
        self.assertGreaterEqual(n_with_folios / len(recipes), 0.80)

    def test_08_plates_exist_high_res_and_non_blank(self) -> None:
        """Verify all 3 PIL plates exist, >= 1800px wide, > 100 KB, and visually rich (std > 15)."""
        for p in PLATES:
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 100_000, f"Plate {p.name} too small ({p.stat().st_size} B)")
            with Image.open(p) as img:
                w, h = img.size
                self.assertGreaterEqual(w, 1800, f"Plate {p.name} width {w} < 1800")
                self.assertGreaterEqual(h, 1100, f"Plate {p.name} height {h} < 1100")
                arr = np.asarray(img.convert("RGB"), dtype=np.float32)
                std_all = float(arr.std())
                self.assertGreater(std_all, 15.0, f"Plate {p.name} looks blank (std={std_all:.2f})")
                # Verify all 4 quadrants have non-blank visual content
                mh, mw = h // 2, w // 2
                for qname, qarr in [
                    ("TL", arr[:mh, :mw]), ("TR", arr[:mh, mw:]),
                    ("BL", arr[mh:, :mw]), ("BR", arr[mh:, mw:]),
                ]:
                    self.assertGreater(float(qarr.std()), 10.0, f"Plate {p.name} quadrant {qname} looks blank")

    def test_09_comprehensive_markdown_report(self) -> None:
        """Verify ACT_V_306_STAR_RECIPE_CANON.md exists and has >= 150 lines."""
        self.assertTrue(OUT_MD.exists(), f"Missing {OUT_MD}")
        md_lines = OUT_MD.read_text(encoding="utf-8").splitlines()
        self.assertGreaterEqual(len(md_lines), 150, f"Report too short ({len(md_lines)} lines)")

    def test_10_strict_zero_reference_firewall(self) -> None:
        """Dynamically run both atlas & monograph zero-reference firewalls across all owned outputs & code."""
        patterns = _forbidden_patterns() + _firewall_patterns()
        targets = [
            ("src/star_recipe_canon_v7.py", SRC_SCRIPT.read_text(encoding="utf-8")),
            ("data/v7/star_recipe_canon.json", OUT_JSON.read_text(encoding="utf-8")),
            ("ACT_V_306_STAR_RECIPE_CANON.md", OUT_MD.read_text(encoding="utf-8")),
            ("tests/test_recipe_canon_v7.py", TEST_SCRIPT.read_text(encoding="utf-8")),
        ]
        hits: list[str] = []
        for fname, text in targets:
            for label, pat in patterns:
                m = pat.search(text)
                if m:
                    hits.append(f"{fname}:{label}={m.group(0)!r}")
        self.assertEqual(hits, [], f"Zero-Reference Firewall violations detected: {hits[:10]}")


if __name__ == "__main__":
    unittest.main()
