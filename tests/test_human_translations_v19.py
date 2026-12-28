#!/usr/bin/env python3
"""Unit tests for Phase 19 Track #1 (`human-translator-v19`):
Public Human-Readable Illustrated Translations of The Voynich Manuscript (Beinecke MS 408).

Verifies:
  - Exact 18 showcase passages covering all 5 sections + 5 Quire-20 starred recipes
  - 100% exact numeric parity against Phases 14-18 JSONs (word/verb/thermal/repeat/H counts)
  - Zero cryptic internal code leaks in Layer B & Layer C human prose
  - Zero invented botanical species names (zero hallucination)
  - Explicit [T1] vs [T3] boundary tags & Honest Scientific Boundary Boxes on all 18 passages
  - Official Yale Beinecke MS 408 attribution and URL
  - 100% existence of all facsimile thumb, scan, and inline mini-crop image paths
  - Museum-grade RGB dimensions & non-degenerate rendering of both Phase 19 PIL plates
  - Completeness of VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.build_human_translations_v19 import (
    BEINECKE_CREDIT,
    BEINECKE_URL,
    FORBIDDEN_PROSE_PATTERNS,
    FORBIDDEN_SPECIES_NAMES,
    T1_TAG,
    T3_TAG,
)

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "public_edition" / "data" / "human_translations_18.json"
PLATE_5SEC = ROOT / "public_edition" / "plates" / "v19_voynich_5section_human_reading_spread.png"
PLATE_RECIPES = ROOT / "public_edition" / "plates" / "v19_starred_recipes_human_vs_guild_reading.png"
GUIDE_MD = ROOT / "VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md"


def _load(rel: str) -> dict:
    with open(ROOT / rel, "r", encoding="utf-8") as f:
        return json.load(f)


class TestHumanTranslationsV19(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert JSON_PATH.is_file(), f"Missing {JSON_PATH}"
        cls.data = _load("public_edition/data/human_translations_18.json")
        cls.passages = cls.data["passages_18"]
        cls.by_pid = {p["passage_id"]: p for p in cls.passages}
        cls.by_scan_folio = {
            p["scan_id"]: p for p in cls.passages if p["passage_type"] == "folio"
        }
        cls.by_rid = {
            p["recipe_id"]: p for p in cls.passages if p["passage_type"] == "starred_recipe"
        }
        cls.guide_text = GUIDE_MD.read_text(encoding="utf-8")

        # Load frozen Phase 12-18 reference JSONs (read-only)
        cls.wct = _load("data/v16/whole_codex_translation.json")
        cls.form = _load("data/v14/formulary_324.json")
        cls.vdict = _load("data/v18/vernacular_dictionary_300.json")
        cls.q8 = _load("data/v18/quire8_identifiability.json")
        cls.marg = _load("data/v17/marginalia_ink_forensics.json")
        cls.lab = _load("data/v15/label_ontology.json")
        cls.scales = _load("data/v12/scales_thread.json")
        cls.arch = _load("data/v7/archival_dossier.json")

    def test_01_all_18_passages_and_exact_section_coverage(self) -> None:
        self.assertEqual(len(self.passages), 18)
        expected_ids = [f"P{i:02d}" for i in range(1, 19)]
        self.assertEqual([p["passage_id"] for p in self.passages], expected_ids)

        expected_folio_scans = [
            "S004", "S032", "S100",          # Herbal: 1r, 16r, 50r
            "S115", "S127", "S133",          # Wheels: 57v, 69v-70r, 72v
            "S136", "S145", "S155",          # Baths: 75r, 79v, 84v
            "S159", "S120",                  # Rosettes & Key Frame: 85v-86r, 66r
            "S163", "S176",                  # Pharmacy: 88v-89r, 99r
        ]
        self.assertEqual(
            [p["scan_id"] for p in self.passages[:13]],
            expected_folio_scans,
        )
        expected_rids = ["CR238", "CR294", "CR211", "CR143", "CR014"]
        self.assertEqual(
            [p["recipe_id"] for p in self.passages[13:]],
            expected_rids,
        )

    def test_02_exact_parity_folios_vs_phase16_wct(self) -> None:
        wct_by_scan = {f["scan_id"]: f for f in self.wct["folios_205"]}
        for sc, p in self.by_scan_folio.items():
            wf = wct_by_scan[sc]
            m = p["layer_b_proven_operational_english"]["exact_verified_metrics"]
            self.assertEqual(p["folio"], wf["folio"], sc)
            self.assertEqual(p["hand"], wf["hand"], sc)
            self.assertEqual(m["n_clean_words"], wf["n_clean_words"], sc)
            self.assertEqual(m["n_lines"], wf["n_lines"], sc)
            self.assertEqual(m["n_clean_labels"], wf["n_clean_labels"], sc)
            self.assertEqual(m["n_qo_verbs"], wf["role_counts"]["OP_VERB"], sc)
            self.assertEqual(m["n_thermal_ops"], wf["role_counts"]["THERMAL_OP"], sc)
            self.assertAlmostEqual(
                m["pct_t1_operator"], wf["honesty_metrics"]["pct_t1_operator"], places=1
            )
            self.assertAlmostEqual(
                m["pct_t1_cross_act"], wf["honesty_metrics"]["pct_t1_cross_act"], places=1
            )

    def test_03_exact_parity_recipes_vs_phase14_formulary(self) -> None:
        form_by_rid = {r["recipe_id"]: r for r in self.form["recipes"]}
        for rid, p in self.by_rid.items():
            rf = form_by_rid[rid]
            m = p["layer_b_proven_operational_english"]["exact_verified_metrics"]
            self.assertEqual(p["folio"], rf["folio"], rid)
            self.assertEqual(p["scan_id"], rf["scan_id"], rid)
            self.assertEqual(p["star_pigment_code"], rf["star_pigment"], rid)
            self.assertEqual(p["protocol_family"], rf["protocol_family"], rid)
            self.assertEqual(m["n_clean_words"], rf["n_clean_words"], rid)
            self.assertEqual(m["n_lines"], rf["n_lines"], rid)
            self.assertEqual(m["n_qo_verbs"], rf["metrics"]["n_qo_verbs"], rid)
            self.assertEqual(m["n_thermal_ops"], rf["metrics"]["n_thermal_ops"], rid)
            self.assertEqual(m["n_cadence_closers"], rf["metrics"]["n_cadence_closers"], rid)
            self.assertEqual(m["n_repetition_runs"], rf["metrics"]["n_repetition_runs"], rid)

        # Verify specific doubled repeats
        cr014_pairs = [
            d["pair"]
            for d in self.by_rid["CR014"]["layer_b_proven_operational_english"][
                "exact_verified_metrics"
            ]["doubled_repeats"]
        ]
        cr238_pairs = [
            d["pair"]
            for d in self.by_rid["CR238"]["layer_b_proven_operational_english"][
                "exact_verified_metrics"
            ]["doubled_repeats"]
        ]
        cr294_pairs = [
            d["pair"]
            for d in self.by_rid["CR294"]["layer_b_proven_operational_english"][
                "exact_verified_metrics"
            ]["doubled_repeats"]
        ]
        self.assertIn("thaqo thaqo", cr014_pairs)
        self.assertIn("thaqo thaqo", cr238_pairs)
        self.assertIn("ef ef", cr294_pairs)

    def test_04_exact_parity_phase18_vernacular_dictionary(self) -> None:
        v18_flag = {r["recipe_id"]: r for r in self.vdict["flagship_6_recipes"]}
        for rid in ("CR238", "CR294", "CR211", "CR143"):
            um = self.by_rid[rid]["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
            ref = v18_flag[rid]
            self.assertEqual(um["n_clean_words"], ref["n_clean_words"], rid)
            self.assertEqual(um["n_top300_matched"], ref["n_top300_matched"], rid)
            self.assertAlmostEqual(
                um["top300_coverage_pct"], ref["top300_coverage_pct"], places=1
            )
            self.assertAlmostEqual(
                um["mean_equivocation_bits"], ref["mean_equivocation_bits"], places=4
            )
            self.assertAlmostEqual(
                um["geom_mean_effective_synonyms"],
                ref["geom_mean_effective_synonyms"],
                places=2,
            )

        # Verify CR014 computed cleanly and barrier matches Quire-8 identifiability JSON
        u014 = self.by_rid["CR014"]["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
        self.assertEqual(u014["n_clean_words"], 23)
        self.assertEqual(u014["n_top300_matched"], 14)
        self.assertAlmostEqual(u014["mean_equivocation_bits"], 4.9068, places=4)
        ref_barrier = self.q8["part_b_shannon_identifiability"]["bootstrap_cis_10k"][
            "rare_act1_botanical_species"
        ]["mean"]
        self.assertAlmostEqual(
            self.data["metadata"]["epistemic_bounds"]["botanical_automorphism_barrier_bits"],
            ref_barrier,
            places=4,
        )

    def test_05_exact_forensic_constants_parity(self) -> None:
        m1r = self.by_scan_folio["S004"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(
            m1r["right_margin_dm_joint"],
            round(self.marg["primary_sites"]["1r_rmargin"]["dm_joint"], 2),
            places=2,
        )

        m57v = self.by_scan_folio["S115"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(
            m57v["ring_alignment_z"],
            round(self.q8["part_a_quire8_key_frames"]["frame_57v_summary"]["perm_z_score"], 2),
            places=2,
        )

        m72v = self.by_scan_folio["S133"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(
            m72v["w10_operational_shift_ratio"],
            self.scales["grammatical_role_lock"]["family_a_cross_station_grammatical_shift"][0]["ratio"],
            places=2,
        )
        self.assertAlmostEqual(
            m72v["center_month_dm_joint"],
            round(self.marg["wheel_sites"]["W10_S133"]["dm_joint"], 2),
            places=2,
        )

        m66r = self.by_scan_folio["S120"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(
            m66r["margin_col_dm_joint"],
            round(self.marg["primary_sites"]["66r_left_col"]["dm_joint"], 2),
            places=2,
        )
        self.assertAlmostEqual(
            m66r["bottom_gloss_dm_joint"],
            round(self.marg["primary_sites"]["66r_bot_gloss"]["dm_joint"], 2),
            places=2,
        )
        self.assertEqual(m66r["column_in_57v_ring_count"], 33)
        self.assertEqual(m66r["column_total_glyphs"], 34)

        m159 = self.by_scan_folio["S159"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(m159["swallowtail_p"], 0.0138, places=4)
        self.assertAlmostEqual(m159["astral_timed_enrichment_ratio"], 2.12, places=2)

        m163 = self.by_scan_folio["S163"]["layer_b_proven_operational_english"]["exact_verified_metrics"]
        self.assertAlmostEqual(m163["section_jar_tall_core_pct"], 81.8, places=1)

    def test_06_zero_cryptic_code_leaks_in_human_prose(self) -> None:
        for p in self.passages:
            la = p["layer_a_facsimile_and_visuals"]
            lb = p["layer_b_proven_operational_english"]
            lc = p["layer_c_guild_candidate_reading"]
            blob = "\n".join(
                [
                    p["title"],
                    la["visual_description"],
                    lb["headline"],
                    lb["narrative_translation"],
                    lc["guild_reading_english"],
                    lc["honest_scientific_boundary_box"],
                    *lb["forensic_highlights"],
                    *[s["human_sentence"] for s in lb["step_by_step"]],
                ]
            )
            for pat in FORBIDDEN_PROSE_PATTERNS:
                self.assertNotIn(pat, blob, f"Code leak '{pat}' in {p['passage_id']}")

        for pat in FORBIDDEN_PROSE_PATTERNS:
            self.assertNotIn(pat, self.guide_text, f"Code leak '{pat}' in Reader Guide")

    def test_07_zero_invented_botanical_species_names(self) -> None:
        all_blobs = [self.guide_text]
        for p in self.passages:
            lb = p["layer_b_proven_operational_english"]
            lc = p["layer_c_guild_candidate_reading"]
            all_blobs.extend(
                [
                    p["title"],
                    p["layer_a_facsimile_and_visuals"]["visual_description"],
                    lb["headline"],
                    lb["narrative_translation"],
                    lc["guild_reading_english"],
                    lc["honest_scientific_boundary_box"],
                ]
            )
        combined = "\n".join(all_blobs).lower()
        for sp in FORBIDDEN_SPECIES_NAMES:
            self.assertIsNone(
                re.search(rf"\b{re.escape(sp)}\b", combined),
                f"Hallucinated botanical species name '{sp}' found!",
            )

    def test_08_explicit_t1_vs_t3_epistemic_boundaries(self) -> None:
        for p in self.passages:
            lb = p["layer_b_proven_operational_english"]
            lc = p["layer_c_guild_candidate_reading"]
            self.assertEqual(lb["epistemic_tag"], T1_TAG)
            self.assertEqual(lc["epistemic_tag"], T3_TAG)
            box = lc["honest_scientific_boundary_box"]
            self.assertIn("7.14-bit Automorphism Barrier", box)
            self.assertIn("Quire-8", box)
            self.assertIn("H =", box)
            self.assertIn("[T1]", box)
            self.assertIn("[T3]", box)

    def test_09_official_yale_beinecke_attribution(self) -> None:
        meta = self.data["metadata"]
        self.assertIn("Voynich Manuscript", meta["manuscript_name"])
        self.assertIn("Beinecke MS 408", meta["manuscript_name"])
        self.assertEqual(meta["archival_credit"], BEINECKE_CREDIT)
        self.assertEqual(meta["beinecke_url"], BEINECKE_URL)
        for p in self.passages:
            la = p["layer_a_facsimile_and_visuals"]
            self.assertEqual(la["archival_credit"], BEINECKE_CREDIT)
            self.assertEqual(la["beinecke_url"], BEINECKE_URL)
        self.assertIn(BEINECKE_CREDIT, self.guide_text)
        self.assertIn(BEINECKE_URL, self.guide_text)

    def test_10_all_image_and_minicrop_paths_exist(self) -> None:
        checked = set()
        for p in self.passages:
            la = p["layer_a_facsimile_and_visuals"]
            for key in ("thumb_path", "mini_crop_path", "full_scan_path"):
                rel = la[key]
                self.assertTrue((ROOT / rel).is_file(), f"Missing {rel}")
                checked.add(rel)
            self.assertGreater(len(la["inline_visual_ingredients"]), 0, p["passage_id"])
            for ing in la["inline_visual_ingredients"]:
                rel = ing["mini_crop_path"]
                self.assertTrue((ROOT / rel).is_file(), f"Missing inline mini-crop {rel}")
                checked.add(rel)
        # Spot-open a sample of referenced images to confirm valid JPEGs
        for rel in sorted(checked)[:10]:
            with Image.open(ROOT / rel) as im:
                self.assertGreater(im.width, 40)
                self.assertGreater(im.height, 40)

    def test_11_two_museum_plates_dimensions_and_crispness(self) -> None:
        for path, min_w, min_h in (
            (PLATE_5SEC, 2600, 2100),
            (PLATE_RECIPES, 2600, 2200),
        ):
            self.assertTrue(path.is_file(), f"Missing plate {path}")
            self.assertGreater(path.stat().st_size, 500_000, f"Suspiciously small plate {path}")
            with Image.open(path) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertGreaterEqual(im.width, min_w)
                self.assertGreaterEqual(im.height, min_h)
                arr = np.asarray(im, dtype=np.float32)
                self.assertGreater(float(arr.std()), 35.0, f"Plate {path} lacks visual contrast")

    def test_12_reader_guide_markdown_completeness(self) -> None:
        self.assertTrue(GUIDE_MD.is_file())
        self.assertGreater(len(self.guide_text), 40_000)
        for i in range(1, 19):
            self.assertIn(f"### P{i:02d}.", self.guide_text)
        for rid in ("CR238", "CR294", "CR211", "CR143", "CR014"):
            self.assertIn(rid, self.guide_text)
        self.assertIn("v19_voynich_5section_human_reading_spread.png", self.guide_text)
        self.assertIn("v19_starred_recipes_human_vs_guild_reading.png", self.guide_text)


if __name__ == "__main__":
    unittest.main()
