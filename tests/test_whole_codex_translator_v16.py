#!/usr/bin/env python3
"""Verification test suite for Phase 16 Track #2 (Whole-Codex 205-Page Pictorial Translator)."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_SCRIPT = REPO_ROOT / "src" / "whole_codex_translator_v16.py"
OUT_JSON = REPO_ROOT / "data" / "v16" / "whole_codex_translation.json"
IH2_JSON = REPO_ROOT / "data" / "v13" / "inverse_h2.json"
MINI_CROPS_DIR = REPO_ROOT / "web" / "atlas" / "assets" / "mini_crops"
PLATE_1 = REPO_ROOT / "data" / "v16" / "plates" / "p16_pictorial_clause_walkthrough_5acts.png"
PLATE_2 = REPO_ROOT / "data" / "v16" / "plates" / "p16_whole_codex_coverage_and_story_arc.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/WHOLE_CODEX_PICTORIAL_GUIDE_V16.md"

VALID_STAGES = {
    "OPEN",
    "GATHER / CITE",
    "THERMAL PROCESS",
    "REPEAT / DOSE",
    "COMPOUND / TRANSFER",
    "TIMING / CYCLE",
    "CLOSE",
}
VALID_CONFIDENCES = {"T1_PROVEN", "T2_INFERRED_ROLE", "UNKNOWN_ROOT"}
VALID_ROLES = {
    "OP_VERB",
    "THERMAL_OP",
    "QUANT_CADENCE_MOD",
    "VESSEL_PREP",
    "ASTRAL_TIMING",
    "BOTANICAL_SPECIMEN",
    "UNANCHORED_NOM",
}

# Representative vernacular plant/drug/astrology terms that must NEVER appear as fabricated glosses
FABRICATED_VERNACULAR_PATTERNS = [
    re.compile(r"\b(?:coriander|castor\s+oil|hellebore|poppy|opium|valerian|belladonna|mandrake|chamomile|rosemary|lavender|sage|thyme|basil|mint|garlic|ginger|saffron|aloe|myrrh|frankincense)\b", re.IGNORECASE),
    re.compile(r"\b(?:aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces)\b", re.IGNORECASE),
]


class TestWholeCodexTranslatorV16(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.ih2 = json.loads(IH2_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_json_compact(self) -> None:
        self.assertTrue(SRC_SCRIPT.exists())
        self.assertTrue(OUT_JSON.exists())
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 3_500)
        sz = OUT_JSON.stat().st_size
        self.assertGreater(sz, 100_000)
        self.assertLessEqual(sz, int(4.5 * 1_048_576), f"JSON {sz} bytes exceeds 4.5 MB limit")

    def test_02_top_level_contract_and_inverse_h2_parity(self) -> None:
        for k in (
            "metadata",
            "global_honesty_ledger",
            "act_summaries",
            "special_keys",
            "folios_205",
            "recipes_324_steps",
        ):
            self.assertIn(k, self.payload, f"Missing top-level key: {k}")

        meta = self.payload["metadata"]
        self.assertEqual(meta["n_scans"], 205)
        self.assertEqual(meta["n_clean_words"], 35_816)
        self.assertEqual(meta["n_flagged_star_excluded"], 186)
        self.assertEqual(meta["n_clean_labels"], 770)
        self.assertEqual(meta["n_recipes"], 324)
        self.assertAlmostEqual(meta["tau_inverse_h2"], 0.55, places=4)
        self.assertEqual(
            meta["ih2_action_counts"],
            self.ih2["inverse_h2_model"]["action_counts"],
            "Inverse-H2 action counts must match data/v13/inverse_h2.json identically",
        )

    def test_03_all_205_scans_and_35816_clean_words(self) -> None:
        folios = self.payload["folios_205"]
        self.assertEqual(len(folios), 205)
        expected_sids = [f"S{i:03d}" for i in range(4, 209)]
        actual_sids = [f["scan_id"] for f in folios]
        self.assertEqual(actual_sids, expected_sids)

        total_words = sum(int(f["n_clean_words"]) for f in folios)
        self.assertEqual(total_words, 35_816)

        total_labels = sum(int(f["n_clean_labels"]) for f in folios)
        self.assertEqual(total_labels, 770)

        # Six Acts cover exact 205 scans & 35,816 clean words
        acts = self.payload["act_summaries"]
        self.assertEqual(len(acts), 6)
        self.assertEqual(sum(a["n_scans"] for a in acts), 205)
        self.assertEqual(sum(a["n_clean_words"] for a in acts), 35_816)
        self.assertEqual(sum(a["n_clean_labels"] for a in acts), 770)

    def test_04_all_324_recipes_have_valid_pictorial_steps(self) -> None:
        recs = self.payload["recipes_324_steps"]
        self.assertEqual(len(recs), 324)
        expected_ids = {f"CR{i:03d}" for i in range(1, 325)}
        self.assertEqual(set(recs.keys()), expected_ids)

        for rid, rec in recs.items():
            steps = rec["steps"]
            self.assertGreaterEqual(len(steps), 1, f"{rid} has no steps")
            self.assertLessEqual(len(steps), 8, f"{rid} has too many steps")
            for idx, stp in enumerate(steps, start=1):
                self.assertEqual(stp["step_num"], idx)
                self.assertIn(stp["stage"], VALID_STAGES)
                self.assertIn(stp["confidence"], VALID_CONFIDENCES)
                self.assertTrue(stp["plain_step"].strip())
                self.assertLessEqual(len(stp["inline_refs"]), 3)
                for ref in stp["inline_refs"]:
                    self.assertTrue(ref["mini_crop"].startswith("assets/mini_crops/S"))
                    self.assertTrue((REPO_ROOT / "web" / "atlas" / ref["mini_crop"]).exists())

    def test_05_all_205_folios_have_steps_roles_and_honesty(self) -> None:
        for fl in self.payload["folios_205"]:
            sid = fl["scan_id"]
            self.assertTrue(fl["folio"])
            self.assertTrue(fl["quire"])
            self.assertTrue(fl["hand"] in {"Q0", "Q1", "Q2"})
            self.assertEqual(fl["mini_crop"], f"assets/mini_crops/{sid}.jpg")
            self.assertGreaterEqual(len(fl["steps"]), 1, f"{sid} missing steps")
            self.assertEqual(set(fl["role_counts"].keys()), VALID_ROLES)
            self.assertEqual(sum(fl["role_counts"].values()), fl["n_clean_words"])
            hm = fl["honesty_metrics"]
            for k in ("pct_t1_operator", "pct_t1_cross_act", "pct_t1_any_grounded", "pct_t2_role_only", "pct_unanchored_root"):
                self.assertGreaterEqual(hm[k], 0.0)
                self.assertLessEqual(hm[k], 100.0)
            self.assertAlmostEqual(hm["pct_t1_cross_act"] + hm["pct_unanchored_root"], 100.0, delta=0.25)

    def test_06_special_codicological_keys_present(self) -> None:
        sk = self.payload["special_keys"]
        for key in ("S120", "S207", "S208"):
            self.assertIn(key, sk)
            self.assertTrue(sk[key]["structural_verdict"])
            self.assertGreater(sk[key]["n_clean_words"], 0)
        self.assertEqual(sk["S120"]["folio"], "66r")
        self.assertEqual(sk["S207"]["folio"], "116v")

    def test_07_all_205_mini_crops_valid_120x160_jpegs(self) -> None:
        self.assertTrue(MINI_CROPS_DIR.exists())
        for i in range(4, 209):
            p = MINI_CROPS_DIR / f"S{i:03d}.jpg"
            self.assertTrue(p.exists(), f"Missing mini_crop: {p}")
            self.assertGreater(p.stat().st_size, 500, f"Mini crop too small: {p}")
            with Image.open(p) as im:
                self.assertEqual(im.format, "JPEG")
                self.assertEqual(im.size, (120, 160), f"Wrong size on {p}: {im.size}")
                self.assertEqual(im.mode, "RGB")

    def test_08_zero_forbidden_patterns_and_zero_fabricated_vernacular(self) -> None:
        pats = _forbidden_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD]
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            for lbl, pat in pats:
                m = pat.search(txt)
                self.assertIsNone(m, f"Forbidden pattern {lbl} ({m.group(0) if m else ''}) in {path.name}")
            for vpat in FABRICATED_VERNACULAR_PATTERNS:
                vm = vpat.search(txt)
                self.assertIsNone(vm, f"Fabricated vernacular term ({vm.group(0) if vm else ''}) in {path.name}")

        gl = self.payload["global_honesty_ledger"]
        self.assertEqual(gl["pct_vernacular_proven"], 0.0)
        self.assertGreater(gl["pct_unanchored_root"], 10.0, "Must honestly report non-zero unanchored roots")

    def test_09_act4_jars_and_organs_and_act1_downstream_links(self) -> None:
        by_sid = {f["scan_id"]: f for f in self.payload["folios_205"]}
        # Act IV clean tall-jar (55) and cut-organ (130) counts preserved
        act4_lbls = [
            lb for f in self.payload["folios_205"] if f["act_id"] == "ACT_IV_PHARMACY" for lb in f["clean_labels"]
        ]
        n_jars = sum(1 for lb in act4_lbls if lb["role"] == "jar_vessel")
        n_organs = sum(1 for lb in act4_lbls if lb["role"] in ("mini_root_bulb", "mini_leaf_flower"))
        self.assertEqual(n_jars, 55)
        self.assertEqual(n_organs, 130)

        # Act I flagship S100 links downstream to Act IV jars & Act V recipes
        s100 = by_sid["S100"]
        self.assertGreater(len(s100["downstream_recipes"]), 0)
        self.assertGreater(len(s100["downstream_jars"]), 0)

    def test_10_both_museum_plates_crisp_and_high_res(self) -> None:
        for plate_path, min_w, min_h in ((PLATE_1, 2500, 2100), (PLATE_2, 2500, 1750)):
            self.assertTrue(plate_path.exists(), f"Missing plate: {plate_path}")
            self.assertGreater(plate_path.stat().st_size, 150_000)
            with Image.open(plate_path) as im:
                w, h = im.size
                self.assertGreaterEqual(w, min_w, f"{plate_path.name} width {w} < {min_w}")
                self.assertGreaterEqual(h, min_h, f"{plate_path.name} height {h} < {min_h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"{plate_path.name} appears blank/low-contrast")


if __name__ == "__main__":
    unittest.main()
