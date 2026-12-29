#!/usr/bin/env python3
"""Verification suite for Phase 11 Attack #4: Closed-Set Calendar Wheels & De-Contaminated Act V Star-Recipes."""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_FILE = REPO_ROOT / "src" / "closed_crib_v11.py"
OUT_JSON = REPO_ROOT / "data" / "v11" / "closed_crib.json"
MD_REPORT = REPO_ROOT / "docs/phase_notes/CLOSED_CRIB_CALENDAR_AND_RECIPES.md"
TEST_FILE = REPO_ROOT / "tests" / "test_closed_crib_v11.py"
PLATE_WHEELS = REPO_ROOT / "data" / "v11" / "plates" / "p11_calendar_12wheel_crib_matrix.png"
PLATE_RECIPES = REPO_ROOT / "data" / "v11" / "plates" / "p11_clean_recipes_formula_openers.png"
FLAGGED_CSV = REPO_ROOT / "data" / "v9" / "memory" / "flagged_tokens.csv"
AUDIT_CSV = REPO_ROOT / "data" / "v9" / "diagrams" / "coordinate_audit.csv"


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    q_ord = [0.0] * m
    run_min = 1.0
    for rev in range(m - 1, -1, -1):
        rank = rev + 1
        val = p_values[order[rev]] * m / rank
        if val < run_min:
            run_min = val
        q_ord[rev] = min(1.0, max(0.0, run_min))
    out = [0.0] * m
    for pos, idx in enumerate(order):
        out[idx] = q_ord[pos]
    return out


class TestClosedCribV11(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        with FLAGGED_CSV.open(encoding="utf-8") as fh:
            cls.flagged_ids = {r["word_id"] for r in csv.DictReader(fh)}
        with AUDIT_CSV.open(encoding="utf-8") as fh:
            cls.audit_rows = list(csv.DictReader(fh))
        cls.overlapping_ids = {r["label"] for r in cls.audit_rows if float(r["coverage"]) >= 0.80}

    def test_01_required_deliverables_exist(self) -> None:
        for path in (SRC_FILE, OUT_JSON, MD_REPORT, PLATE_WHEELS, PLATE_RECIPES):
            self.assertTrue(path.exists(), f"Missing required deliverable: {path}")
            self.assertGreater(path.stat().st_size, 1_000, f"Deliverable unexpectedly small: {path}")

    def test_02_zero_flagged_star_boxes_in_clean_act5_openers(self) -> None:
        self.assertEqual(len(self.flagged_ids), 186)
        b = self.payload["closed_set_b_clean_act5_recipes"]
        aud = b["decontamination_audit"]
        self.assertEqual(aud["total_flagged_word_ids_excluded"], 186)
        self.assertTrue(aud["zero_flagged_leak_verified"])
        self.assertEqual(aud["total_starred_recipes"], 324)
        self.assertGreaterEqual(aud["recipes_with_raw_w1_contaminated"], 150)

        clean_w1_ids = {r["clean_w1_id"] for r in b["recipes_summary"] if r["clean_w1_id"]}
        self.assertEqual(clean_w1_ids & self.flagged_ids, set(), "Flagged star-box leaked into clean W1!")

        # Verify gt, kg, ak dropped to 0 in clean W1
        tok_map = {r["token"]: r for r in b["before_vs_after_tokens"]}
        for art in ("gt", "kg", "ak", "kk", "et", "ank", "lk"):
            self.assertEqual(tok_map[art]["clean_w1_count"], 0, f"Artifact {art} did not vanish from clean W1")

    def test_03_zero_overlapping_labels_in_clean_calendar_wheels(self) -> None:
        self.assertEqual(len(self.overlapping_ids), 309)
        a = self.payload["closed_set_a_calendar_wheels"]
        aud = a["audit_summary"]
        self.assertEqual(aud["total_codex_overlapping_excluded"], 309)
        self.assertEqual(aud["calendar_clean_isolated_labels"], 150)
        self.assertEqual(aud["calendar_overlapping_excluded_labels"], 18)
        self.assertTrue(aud["zero_overlap_leak_verified"])

        clean_ids = set(aud["clean_label_ids"])
        self.assertEqual(len(clean_ids), 150)
        self.assertEqual(clean_ids & self.overlapping_ids, set(), "Overlapping label leaked into clean wheel labels!")
        self.assertEqual(len(a["wheels"]), 12)

    def test_04_independent_bh_fdr_recomputation_exact(self) -> None:
        a = self.payload["closed_set_a_calendar_wheels"]
        b = self.payload["closed_set_b_clean_act5_recipes"]

        families: list[tuple[str, list[float], list[float]]] = [
            ("A1_pos", [r["p_value"] for r in a["test_a1_length_syllable_crib"]["results"]],
             [r["q_value"] for r in a["test_a1_length_syllable_crib"]["results"]]),
            ("A1_two", [r["p_two_sided"] for r in a["test_a1_length_syllable_crib"]["results"]],
             [r["q_two_sided"] for r in a["test_a1_length_syllable_crib"]["results"]]),
            ("A2", [r["p_value"] for r in a["test_a2_suffix_run_and_seasonal_quarters"]["results"]],
             [r["q_value"] for r in a["test_a2_suffix_run_and_seasonal_quarters"]["results"]]),
            ("A3", [r["p_value"] for r in a["test_a3_half_vs_full_month_split"]["results"]],
             [r["q_value"] for r in a["test_a3_half_vs_full_month_split"]["results"]]),
            ("A4", [p for r in a["test_a4_cross_codex_seasonal_links"]["wheel_links"] for p in (r["p_act4"], r["p_act5"])],
             [q for r in a["test_a4_cross_codex_seasonal_links"]["wheel_links"] for q in (r["q_act4"], r["q_act5"])]),
            ("B1", [r["p_value"] for r in b["test_b1_clean_initials_fdr"]["results"]],
             [r["q_value"] for r in b["test_b1_clean_initials_fdr"]["results"]]),
            ("B2", [r["p_value"] for r in b["test_b2_clean_pfx2_fdr"]["results"]],
             [r["q_value"] for r in b["test_b2_clean_pfx2_fdr"]["results"]]),
            ("B3", [r["p_value"] for r in b["test_b3_slot_progression_fdr"]["results"]],
             [r["q_value"] for r in b["test_b3_slot_progression_fdr"]["results"]]),
            ("Lex_cross_act",
             [r["p_value"] for r in b["top15_clean_functional_lexicon"] if r["fdr_family"] == "cross_act_fisher_bh"],
             [r["q_value"] for r in b["top15_clean_functional_lexicon"] if r["fdr_family"] == "cross_act_fisher_bh"]),
        ]

        max_diff = 0.0
        for name, pvals, qvals in families:
            recomp = _independent_bh_fdr(pvals)
            self.assertEqual(len(recomp), len(qvals), f"Length mismatch in {name}")
            for q_rep, q_calc in zip(qvals, recomp):
                diff = abs(q_rep - q_calc)
                max_diff = max(max_diff, diff)
                self.assertLessEqual(diff, 1e-6, f"BH FDR mismatch in {name}: {q_rep} vs {q_calc}")
        self.assertLessEqual(max_diff, 1e-6)

    def test_05_tier_badges_strictly_match_p_and_q(self) -> None:
        a = self.payload["closed_set_a_calendar_wheels"]
        b = self.payload["closed_set_b_clean_act5_recipes"]
        all_rows = (
            a["test_a1_length_syllable_crib"]["results"]
            + a["test_a2_suffix_run_and_seasonal_quarters"]["results"]
            + a["test_a3_half_vs_full_month_split"]["results"]
            + b["test_b1_clean_initials_fdr"]["results"]
            + b["test_b2_clean_pfx2_fdr"]["results"]
            + b["test_b3_slot_progression_fdr"]["results"]
            + b["top15_clean_functional_lexicon"]
        )
        for row in all_rows:
            p, q, t = row["p_value"], row["q_value"], row["tier"]
            expected = "[T1]" if q < 0.05 else ("[T2]" if p < 0.05 else "[T3]")
            self.assertEqual(t, expected, f"Tier badge mismatch on {row}")

    def test_06_t1_breakthroughs_and_honest_nulls_verified(self) -> None:
        a = self.payload["closed_set_a_calendar_wheels"]
        b = self.payload["closed_set_b_clean_act5_recipes"]

        # Honest nulls on A1 & A2
        self.assertTrue(all(r["tier"] == "[T3]" for r in a["test_a1_length_syllable_crib"]["results"]))
        self.assertTrue(all(r["tier"] == "[T3]" for r in a["test_a2_suffix_run_and_seasonal_quarters"]["results"]))

        # [T1] A3 15-star vs 30-star vowel-initial shift
        a3_v = a["test_a3_half_vs_full_month_split"]["results"][0]
        self.assertEqual(a3_v["tier"], "[T1]")
        self.assertGreater(a3_v["mean_15star"], 0.55)
        self.assertLess(a3_v["mean_30star"], 0.25)

        # [T1] A4 W10 Scales -> Act IV Jars
        w10 = next(r for r in a["test_a4_cross_codex_seasonal_links"]["wheel_links"] if r["wheel_id"] == "W10")
        self.assertEqual(w10["tier_act4"], "[T1]")

        # [T1] Clean Act V openers b-, s-, bp-, bs-, hp- and Top 15 lexicon completeness
        b1_map = {r["initial"]: r for r in b["test_b1_clean_initials_fdr"]["results"]}
        self.assertEqual(b1_map["b"]["tier"], "[T1]")
        self.assertEqual(b1_map["s"]["tier"], "[T1]")
        self.assertEqual(b1_map["e"]["tier"], "[T1]")
        b2_map = {r["prefix"]: r for r in b["test_b2_clean_pfx2_fdr"]["results"]}
        for pfx in ("bp", "bs", "hp"):
            self.assertEqual(b2_map[pfx]["tier"], "[T1]")
        self.assertEqual(len(b["top15_clean_functional_lexicon"]), 15)

    def test_07_zero_forbidden_firewall_terms(self) -> None:
        patterns = _forbidden_patterns()
        for path in (SRC_FILE, OUT_JSON, MD_REPORT, TEST_FILE):
            text = path.read_text(encoding="utf-8")
            hits = []
            for label, pat in patterns:
                m = pat.search(text)
                if m:
                    hits.append((label, m.group(0)))
            self.assertEqual(hits, [], f"Forbidden firewall term(s) found in {path.name}: {hits}")

    def test_08_plates_high_res_and_non_blank(self) -> None:
        for plate in (PLATE_WHEELS, PLATE_RECIPES):
            with Image.open(plate) as im:
                w, h = im.size
                arr = np.asarray(im.convert("RGB"), dtype=float)
            self.assertGreaterEqual(w, 1800, f"{plate.name} width {w} < 1800")
            self.assertGreaterEqual(h, 1200, f"{plate.name} height {h} < 1200")
            self.assertGreater(float(arr.std()), 15.0, f"{plate.name} appears blank (std={arr.std():.2f})")


if __name__ == "__main__":
    unittest.main()
