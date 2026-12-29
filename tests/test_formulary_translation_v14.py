#!/usr/bin/env python3
"""Verification suite for Phase 14 Track #1 (`formulary-translator`):
Complete Zero-Fabrication Layer-1 Structural Translation Book of All 324 Clean Act V Recipes.
"""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT_JSON = DATA / "v14" / "formulary_324.json"
BOOK_MD = ROOT / "docs/phase_notes/ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md"
SCRIPT_PY = ROOT / "src" / "formulary_translation_v14.py"
PLATE_OVERVIEW = DATA / "v14" / "plates" / "p14_formulary_324_overview.png"
PLATE_SAMPLES = DATA / "v14" / "plates" / "p14_sample_translated_recipes.png"


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    q = [0.0] * m
    running = 1.0
    for rev_rank in range(m - 1, -1, -1):
        idx = order[rev_rank]
        val = p_values[idx] * m / (rev_rank + 1)
        running = min(running, val)
        q[idx] = min(1.0, max(0.0, running))
    return q


class TestFormularyTranslationV14(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.closed_crib = json.loads((DATA / "v11" / "closed_crib.json").read_text(encoding="utf-8"))
        with (DATA / "v9" / "memory" / "flagged_tokens.csv").open(encoding="utf-8") as fh:
            cls.flagged_ids = {r["word_id"] for r in csv.DictReader(fh)}

    def test_01_outputs_exist_and_json_size_budget(self) -> None:
        for p in (SCRIPT_PY, OUT_JSON, BOOK_MD, PLATE_OVERVIEW, PLATE_SAMPLES):
            self.assertTrue(p.exists(), f"Missing required deliverable: {p}")
        sz_mb = OUT_JSON.stat().st_size / (1024 * 1024)
        self.assertLess(sz_mb, 2.5, f"formulary_324.json too large: {sz_mb:.2f} MB >= 2.5 MB")
        self.assertGreater(BOOK_MD.stat().st_size, 150_000, "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md unexpectedly small")

    def test_02_exact_324_recipes_and_closed_crib_parity(self) -> None:
        recipes = self.payload["recipes"]
        cc_recs = self.closed_crib["closed_set_b_clean_act5_recipes"]["recipes_summary"]
        self.assertEqual(len(recipes), 324)
        self.assertEqual(len(cc_recs), 324)
        self.assertEqual(self.payload["global_summary"]["n_recipes"], 324)
        self.assertEqual(self.payload["global_summary"]["total_clean_recipe_words"], 9835)

        for r_v14, r_cc in zip(recipes, cc_recs):
            self.assertEqual(r_v14["recipe_id"], r_cc["recipe_id"])
            self.assertEqual(r_v14["scan_id"], r_cc["scan_id"])
            self.assertEqual(r_v14["n_clean_words"], r_cc["n_clean_words"])
            self.assertEqual(r_v14["visual_red"], bool(r_cc["visual_red"]))
            self.assertGreater(len(r_v14["clean_surface_text"].split()), 0)
            self.assertEqual(len(r_v14["clean_surface_text"].split()), r_cc["n_clean_words"])

    def test_03_zero_flagged_star_box_leaks(self) -> None:
        self.assertEqual(len(self.flagged_ids), 186)
        dc = self.payload["metadata"]["decontamination_contract"]
        self.assertEqual(dc["flagged_word_ids_excluded"], 186)
        self.assertEqual(dc["flagged_leak_count"], 0)
        self.assertTrue(dc["closed_crib_parity_verified"])
        self.assertTrue(dc["inverse_h2_action_parity_verified"])

        # Verify every flagship token array has 0 flagged word_ids
        flagships = [r for r in self.payload["recipes"] if r.get("is_flagship")]
        self.assertEqual(len(flagships), 30)
        for r in flagships:
            self.assertEqual(len(r["tokens"]), r["n_clean_words"])
            for tok in r["tokens"]:
                self.assertNotIn(
                    tok["word_id"],
                    self.flagged_ids,
                    f"Flagged star-box {tok['word_id']} leaked into clean recipe {r['recipe_id']}",
                )

    def test_04_zero_empty_plain_readings_and_complete_fields(self) -> None:
        required_keys = (
            "recipe_id", "scan_id", "folio", "hand", "star_pigment",
            "excised_star_word", "n_clean_words", "n_lines", "protocol_family",
            "token_grounding_pct", "n_l1_peels", "linked_sources",
            "structural_gloss_line", "plain_structural_reading",
        )
        for r in self.payload["recipes"]:
            for k in required_keys:
                self.assertIn(k, r, f"Missing key {k} in {r['recipe_id']}")
            self.assertIn(r["hand"], ("Q0", "Q1"))
            self.assertIn(r["star_pigment"], ("red_painted", "ochre_wash", "unpainted_ink"))
            self.assertGreaterEqual(r["token_grounding_pct"], 85.0)
            self.assertLessEqual(r["token_grounding_pct"], 100.0)
            self.assertGreater(len(r["plain_structural_reading"].strip()), 60, f"Empty/short reading for {r['recipe_id']}")
            self.assertEqual(len(r["structural_gloss_line"].split()), r["n_clean_words"])

    def test_05_markdown_book_contains_all_324_recipes(self) -> None:
        md_text = BOOK_MD.read_text(encoding="utf-8")
        for i in range(1, 325):
            rid = f"CR{i:03d}"
            self.assertIn(f"#### `{rid}`", md_text, f"Recipe {rid} missing from ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md")
        self.assertIn("How to Read This Structural Translation Book", md_text)
        self.assertIn("Missing Bifolium `109–110`", md_text)

    def test_06_bh_fdr_exact_step_up_recomputation(self) -> None:
        stats_res = self.payload["statistical_analysis"]
        self.assertEqual(stats_res["n_permutations"], 5000)
        fams = stats_res["fdr_families"]
        self.assertGreaterEqual(len(fams), 5)

        t1_count = 0
        for fk, rows in fams.items():
            self.assertGreater(len(rows), 0, f"Empty FDR family {fk}")
            pvals = [float(r["p_value"]) for r in rows]
            qvals_stored = [float(r["q_value"]) for r in rows]
            qvals_recomp = _independent_bh_fdr(pvals)
            max_diff = max(abs(a - b) for a, b in zip(qvals_stored, qvals_recomp))
            self.assertLessEqual(
                max_diff, 1e-6, f"BH FDR mismatch in {fk}: max_diff={max_diff:.2e}"
            )
            for r in rows:
                if r["q_value"] < 0.05:
                    self.assertEqual(r["tier"], "[T1]")
                    t1_count += 1
                elif r["p_value"] < 0.05:
                    self.assertEqual(r["tier"], "[T2]")
                else:
                    self.assertEqual(r["tier"], "[T3]")
        self.assertGreaterEqual(t1_count, 5, f"Expected >= 5 [T1] internal template laws, got {t1_count}")

    def test_07_strict_zero_reference_firewall(self) -> None:
        patterns = _forbidden_patterns()
        for path in (SCRIPT_PY, OUT_JSON, BOOK_MD):
            txt = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                m = pat.search(txt)
                self.assertIsNone(
                    m,
                    f"Firewall hit ({label}: {m.group(0) if m else ''}) in {path.name}",
                )

    def test_08_high_res_non_blank_museum_plates(self) -> None:
        for p in (PLATE_OVERVIEW, PLATE_SAMPLES):
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2200, f"{p.name} width {w} < 2200px")
                self.assertGreaterEqual(h, 1400, f"{p.name} height {h} < 1400px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 22.0, f"{p.name} appears blank or low-contrast")
                # Check all 4 quadrants have non-trivial visual content
                q_stds = [
                    float(arr[:h // 2, :w // 2].std()),
                    float(arr[:h // 2, w // 2:].std()),
                    float(arr[h // 2:, :w // 2].std()),
                    float(arr[h // 2:, w // 2:].std()),
                ]
                self.assertGreater(min(q_stds), 12.0, f"{p.name} has an empty quadrant: {q_stds}")

    def test_09_showcase_6_spans_hands_pigments_and_archetypes(self) -> None:
        rec_by_id = {r["recipe_id"]: r for r in self.payload["recipes"]}
        sh_ids = self.payload["showcase_6_ids"]
        self.assertEqual(len(sh_ids), 6)
        hands = {rec_by_id[rid]["hand"] for rid in sh_ids}
        pigs = {rec_by_id[rid]["star_pigment"] for rid in sh_ids}
        archs = {rec_by_id[rid]["protocol_family"] for rid in sh_ids}
        self.assertEqual(hands, {"Q0", "Q1"})
        self.assertEqual(pigs, {"red_painted", "ochre_wash", "unpainted_ink"})
        self.assertEqual(len(archs), 4)


if __name__ == "__main__":
    unittest.main()
