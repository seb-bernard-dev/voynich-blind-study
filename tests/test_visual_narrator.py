#!/usr/bin/env python3
"""Unit tests for Phase 5 `src/visual_narrator.py` deliverables."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA_V5 = ROOT / "data" / "v5"
JSON_PATH = DATA_V5 / "five_act_narrative.json"
SRC_PATH = ROOT / "src" / "visual_narrator.py"

EXPECTED_PLATES = [
    "narrative_five_act_storyboard.png",
    "narrative_s159_nine_spheres_synthesis.png",
    "narrative_cosmic_to_body_conduits.png",
    "narrative_plant_to_jar_to_star_thread.png",
]

EXPECTED_PIVOTAL_SCANS = {
    "S015", "S045", "S064", "S112",
    "S115", "S123", "S128", "S129", "S132",
    "S143", "S145", "S159",
    "S163", "S179",
    "S190", "S205", "S206", "S207",
}

EXPECTED_MISSING = [12, 59, 60, 61, 62, 63, 64, 74, 91, 92, 97, 98, 109, 110]


class TestVisualNarrator(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            cls.data = json.load(f)
        cls.src_text = SRC_PATH.read_text(encoding="utf-8")
        cls.json_text = JSON_PATH.read_text(encoding="utf-8")

    def test_metadata_and_quarantine(self) -> None:
        meta = self.data["metadata"]
        self.assertEqual(meta["phase"], 5)
        self.assertTrue(meta["strict_quarantine"])
        self.assertTrue(meta["zero_fabricated_translations"])
        self.assertEqual(meta["n_acts"], 5)
        self.assertEqual(meta["n_storyboard_cards"], 12)
        self.assertEqual(meta["n_content_scans"], 205)
        self.assertEqual(meta["missing_folios"], EXPECTED_MISSING)

    def test_five_act_complete_disjoint_partition(self) -> None:
        acts = self.data["acts"]
        self.assertEqual(len(acts), 5)
        seen = []
        missing_acct = []
        total_tok = 0
        total_lbl = 0
        for a in acts:
            self.assertGreater(a["metrics"]["page_count"], 0)
            self.assertEqual(len(a["scan_ids"]), a["metrics"]["page_count"])
            seen.extend(a["scan_ids"])
            missing_acct.extend(a["missing_inside"])
            missing_acct.extend(a["missing_boundary_after"])
            total_tok += a["metrics"]["total_tokens"]
            total_lbl += a["metrics"]["diagram_label_count"]
            # Pigment shares sum ~1.0
            pig_sum = sum(a["metrics"]["pigment_palette_mean_shares"].values())
            self.assertAlmostEqual(pig_sum, 1.0, places=2)
            # Scribe hand counts sum to page_count
            hand_sum = sum(a["metrics"]["scribe_hands"].values())
            self.assertEqual(hand_sum, a["metrics"]["page_count"])

        self.assertEqual(len(seen), 205)
        self.assertEqual(len(set(seen)), 205)
        self.assertEqual(sorted(missing_acct), EXPECTED_MISSING)
        self.assertEqual(total_tok, 36002)
        self.assertEqual(total_lbl, 1079)

    def test_grammatical_heartbeat_ordering(self) -> None:
        by_id = {a["act_id"]: a["metrics"] for a in self.data["acts"]}
        # Act II is most nominal; Act V is most operational; Act III > Act IV & Act I
        self.assertLess(by_id["ACT_II"]["op_to_nom_ratio"], 0.8)
        self.assertGreater(by_id["ACT_III"]["op_to_nom_ratio"], 2.0)
        self.assertGreater(by_id["ACT_V"]["op_to_nom_ratio"], by_id["ACT_III"]["op_to_nom_ratio"])
        self.assertGreater(by_id["ACT_II"]["diagram_label_density_per_page"], 12.0)
        self.assertGreater(by_id["ACT_IV"]["diagram_label_density_per_page"], 8.0)
        self.assertLess(by_id["ACT_V"]["diagram_label_density_per_page"], 3.0)
        # Wrapper stripping surges in operational Acts III & V
        self.assertGreater(by_id["ACT_III"]["dedrifted_wrapper_strip_rate"], 0.30)
        self.assertGreater(by_id["ACT_V"]["dedrifted_wrapper_strip_rate"], 0.30)
        self.assertLess(by_id["ACT_II"]["dedrifted_wrapper_strip_rate"], 0.25)

    def test_act_i_two_books_present(self) -> None:
        tb = self.data["act_i_two_books"]
        self.assertEqual(tb["Q0"]["scan_count"] + tb["Q1"]["scan_count"] + tb["Q2"]["scan_count"], 111)
        self.assertLess(tb["Q0"]["metrics"]["op_to_nom_ratio"], tb["Q1"]["metrics"]["op_to_nom_ratio"])

    def test_twelve_storyboard_cards_cover_all_acts(self) -> None:
        cards = self.data["storyboard_cards"]
        self.assertEqual(len(cards), 12)
        covered_acts = {c["act_id"] for c in cards}
        self.assertEqual(covered_acts, {"ACT_I", "ACT_II", "ACT_III", "ACT_IV", "ACT_V"})
        for c in cards:
            self.assertTrue(((ROOT / "data" / "scans" / f"{c['scan_id']}.jpg").exists() or (ROOT / "web" / "atlas" / "assets" / "thumbs" / f"{c['scan_id']}.jpg").exists()))
            self.assertIn("T1/T2 Proven Structure", c["epistemic_badges"])
            self.assertIn("T3 Holistic Visual-Story Synthesis", c["epistemic_badges"])
            self.assertTrue(c["visual_story_t3"])
            self.assertTrue(c["empirical_anchor_t12"])

    def test_pivotal_visual_observations_and_s159_spheres(self) -> None:
        obs = self.data["pivotal_visual_observations"]
        obs_ids = {o["scan_id"] for o in obs}
        self.assertEqual(obs_ids, EXPECTED_PIVOTAL_SCANS)
        for o in obs:
            self.assertGreaterEqual(len(o["visual_elements"]), 3)
            self.assertEqual(o["epistemic_tier"], "T3")

        s159 = self.data["s159_hub"]
        self.assertEqual(s159["scan_id"], "S159")
        self.assertEqual(s159["labels_v4_count"], 46)
        self.assertEqual([s["id"] for s in s159["spheres"]], [f"R{i}" for i in range(1, 10)])
        self.assertGreater(self.data["s207_coda_forensics"]["optical_vs_primary"]["warmth"]["cohens_d"], 1.0)

    def test_plates_rendered_and_valid(self) -> None:
        for fname in EXPECTED_PLATES:
            p = DATA_V5 / "plates" / fname
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 200_000, f"Plate unexpectedly small: {p}")
            with Image.open(p) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertGreaterEqual(im.width, 2400)
                self.assertGreaterEqual(im.height, 1500)

    def test_strict_anti_leakage_quarantine(self) -> None:
        forbidden = [
            r"https?://",
            r"\bvoynich\b",
            r"\bcurrier\b",
            r"\binterlinear\s+eva\b",
            r"\bross\b",
            r"\bkelley\b",
            r"\bde\s+be\s+ne\b",
            r"\btranslated\s+sentence\b",
            r"\b(aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces|zodiac)\b",
        ]
        for pat in forbidden:
            self.assertIsNone(re.search(pat, self.src_text, re.IGNORECASE), f"Forbidden term {pat} in src/visual_narrator.py")
            self.assertIsNone(re.search(pat, self.json_text, re.IGNORECASE), f"Forbidden term {pat} in five_act_narrative.json")

        # Verify no stray temp files in data/v5/
        leftover_tmps = list(DATA_V5.glob("*.tmp"))
        self.assertEqual(leftover_tmps, [])


if __name__ == "__main__":
    unittest.main()
