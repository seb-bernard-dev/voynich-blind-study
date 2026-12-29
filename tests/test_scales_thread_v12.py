#!/usr/bin/env python3
"""Comprehensive verification suite for Phase 12 Frontier #4 (W10 Scales Thread)."""

from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

from PIL import Image
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tests"))
from test_atlas import _forbidden_patterns  # noqa: E402

SCRIPT_PATH = REPO_ROOT / "src" / "scales_thread_v12.py"
JSON_PATH = REPO_ROOT / "data" / "v12" / "scales_thread.json"
PLATE_MAP = REPO_ROOT / "data" / "v12" / "plates" / "p12_scales_to_jar_to_recipe_map.png"
PLATE_CARDS = REPO_ROOT / "data" / "v12" / "plates" / "p12_clean_reading_cards_5recipes.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/SCALES_THREAD_DECODED_CARDS_V12.md"
FLAGGED_CSV = REPO_ROOT / "data" / "v9" / "memory" / "flagged_tokens.csv"
COORD_AUDIT_CSV = REPO_ROOT / "data" / "v9" / "diagrams" / "coordinate_audit.csv"


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda kv: kv[1])
    out = [0.0] * m
    run_min = 1.0
    for r_idx in range(m - 1, -1, -1):
        orig_idx, p = indexed[r_idx]
        q = min(run_min, p * m / (r_idx + 1))
        run_min = q
        out[orig_idx] = min(1.0, max(0.0, q))
    return out


class TestScalesThreadV12(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        with FLAGGED_CSV.open(encoding="utf-8") as fh:
            cls.flagged_ids = {r["word_id"] for r in csv.DictReader(fh)}
        with COORD_AUDIT_CSV.open(encoding="utf-8") as fh:
            cls.overlapping_ids = {r["label"] for r in csv.DictReader(fh) if float(r["coverage"]) >= 0.80}

    def test_01_required_outputs_exist(self) -> None:
        for p in (SCRIPT_PATH, JSON_PATH, PLATE_MAP, PLATE_CARDS, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required output: {p}")
            self.assertGreater(p.stat().st_size, 2_000, f"Output unexpectedly small: {p}")

    def test_02_zero_flagged_star_boxes_leaked(self) -> None:
        self.assertEqual(len(self.flagged_ids), 186)
        contract = self.data["metadata"]["decontamination_contract"]
        self.assertEqual(contract["flagged_star_boxes_excluded"], 186)
        self.assertTrue(contract["zero_flagged_leak_verified"])

        # Check all Act V occurrences in provenance
        prov_wids = {
            o["word_id"]
            for r in self.data["provenance_4station"]["rare_stems_29"]
            for o in r["station_4_act5_occurrences"]
        }
        self.assertEqual(prov_wids & self.flagged_ids, set(), "Flagged star-box leaked into Act V provenance!")

        # Check all clean words across the 5 target reading cards
        card_clean_wids = {
            w["word_id"]
            for c in self.data["clean_reading_cards_5recipes"]
            for w in c["words"]
        }
        self.assertEqual(card_clean_wids & self.flagged_ids, set(), "Flagged star-box leaked into reading cards!")

        # Verify the 3 known star-engulfed boxes on CR086, CR213, CR240 are explicitly excised
        excised_wids = {
            e["word_id"]
            for c in self.data["clean_reading_cards_5recipes"]
            for e in c["excised_star_boxes"]
        }
        self.assertEqual(excised_wids, {"S190_L014_W00", "S198_L027_W00", "S200_L026_W00"})
        self.assertTrue(excised_wids.issubset(self.flagged_ids))

    def test_03_zero_overlapping_diagram_labels_leaked(self) -> None:
        self.assertEqual(len(self.overlapping_ids), 309)
        contract = self.data["metadata"]["decontamination_contract"]
        self.assertEqual(contract["overlapping_codex_labels_excluded"], 309)
        self.assertTrue(contract["zero_overlap_leak_verified"])

        # Check all S133 clean isolated labels and Act IV nearest clean labels
        used_lbl_ids: set[str] = set()
        for r in self.data["provenance_4station"]["rare_stems_29"]:
            for o in r["station_2_s133_occurrences"]:
                if o["source_kind"] == "clean_isolated_label":
                    used_lbl_ids.add(o["item_id"])
                    self.assertLess(o["coverage"], 0.80)
            for o in r["station_3_act4_occurrences"]:
                lid = o["nearest_clean_label"]["label_id"]
                if lid:
                    used_lbl_ids.add(lid)
        self.assertEqual(used_lbl_ids & self.overlapping_ids, set(), "Overlapping label (coverage >= 0.80) leaked!")

    def test_04_exact_21_of_29_scales_to_act4_accounting(self) -> None:
        prov = self.data["provenance_4station"]
        enr = prov["enrichment_verification"]
        stems_29 = prov["rare_stems_29"]

        self.assertEqual(len(stems_29), 29)
        self.assertEqual(enr["n_rare_w10_stems"], 29)
        self.assertEqual(enr["n_crossing_act4"], 21)
        self.assertEqual(len(prov["act4_crossing_stems_21"]), 21)
        self.assertAlmostEqual(enr["act4_crossing_rate"], 21 / 29, places=4)
        self.assertEqual(sum(1 for r in stems_29 if r["crosses_into_act4"]), 21)
        self.assertEqual(sum(1 for r in stems_29 if len(r["station_3_act4_occurrences"]) > 0), 21)
        self.assertLess(enr["p_value_10k_perm"], 0.002)
        self.assertEqual(enr["tier"], "[T1]")

        # Every stem must have >= 1 S133 occurrence with valid ring & polar coordinates
        for r in stems_29:
            self.assertGreaterEqual(len(r["station_2_s133_occurrences"]), 1)
            for o in r["station_2_s133_occurrences"]:
                self.assertIn(o["ring_zone"], ("Center_Scales_Medallion", "Inner_10Fig_Ring", "Outer_20Fig_Ring"))
                self.assertGreater(o["norm_r"], 0.0)
                self.assertEqual(len(o["desk_4d"]), 4)

    def test_05_act4_spatial_zone_accounting_and_tall_jar_avoidance(self) -> None:
        s3 = self.data["provenance_4station"]["station_summaries"]["station_3_act4"]
        z = s3["by_spatial_zone"]
        self.assertEqual(s3["total_tokens"], 30)
        self.assertEqual(sum(z.values()), 30)
        self.assertEqual(z["Tall_Apothecary_Vessel"], 0)
        self.assertGreater(z["Cut_Organ_Row_Label"], 0)
        self.assertGreater(z["Pharmacy_Compounding_Body"], 0)

    def test_06_bh_fdr_exact_stepup_max_diff_le_1e6(self) -> None:
        gram = self.data["grammatical_role_lock"]
        self.assertEqual(gram["n_permutations"], 10_000)

        for fam_key in ("family_a_cross_station_grammatical_shift", "family_b_baseline_identity_and_localization"):
            fam = gram[fam_key]
            self.assertGreaterEqual(len(fam), 8)
            p_vals = [float(t["p_value"]) for t in fam]
            q_ref = _independent_bh_fdr(p_vals)
            max_diff = max(abs(float(t["q_value"]) - qr) for t, qr in zip(fam, q_ref))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {fam_key}: max_diff={max_diff}")

        # Verify key [T1] grammatical role transformation breakthroughs
        fa_by_id = {t["test_id"]: t for t in gram["family_a_cross_station_grammatical_shift"]}
        self.assertEqual(fa_by_id["A01_op_reg_S2_to_S4"]["tier"], "[T1]")
        self.assertEqual(fa_by_id["A01_op_reg_S2_to_S4_paired"]["tier"], "[T1]")
        self.assertEqual(fa_by_id["A02_affixed_S2_to_S4"]["tier"], "[T1]")
        self.assertEqual(fa_by_id["A02_affixed_S2_to_S4_paired"]["tier"], "[T1]")
        self.assertEqual(fa_by_id["A15_monotone_op_reg_S2_S3_S4"]["tier"], "[T1]")

        fb_by_id = {t["test_id"]: t for t in gram["family_b_baseline_identity_and_localization"]}
        self.assertEqual(fb_by_id["B02_nom_vs_ActIV_base"]["tier"], "[T1]")
        self.assertEqual(fb_by_id["B03_nom_vs_ActV_base"]["tier"], "[T1]")
        self.assertEqual(fb_by_id["B05_act4_tall_jar_avoidance"]["tier"], "[T1]")
        self.assertEqual(fb_by_id["B06_act5_slot_W1"]["tier"], "[T3]")

    def test_07_five_target_recipes_zero_drop_and_dual_w10_locked(self) -> None:
        cards = self.data["clean_reading_cards_5recipes"]
        self.assertEqual([c["recipe_id"] for c in cards], ["CR086", "CR186", "CR213", "CR240", "CR253"])
        expected_pairs = {
            "CR086": {"ecd", "lea"},
            "CR186": {"efai", "iiia"},
            "CR213": {"aca", "iiia"},
            "CR240": {"hrg", "kka"},
            "CR253": {"efai", "ikt"},
        }
        for c in cards:
            self.assertTrue(c["zero_drop_verified"])
            self.assertTrue(c["zero_flagged_leak_verified"])
            self.assertEqual(c["raw_word_count"], c["clean_word_count"] + c["excised_star_box_count"])
            self.assertEqual(len(c["words"]), c["clean_word_count"])
            found_stems = {h["stem"] for h in c["w10_dual_links"]}
            self.assertEqual(found_stems, expected_pairs[c["recipe_id"]])
            for w in c["words"]:
                self.assertEqual(len(w["desk_4d"]), 4)
                self.assertGreaterEqual(len(w["gids"]), 1)
                for gid in w["gids"]:
                    self.assertRegex(gid, r"^G(0[1-9]|1[0-9]|2[01])$")

    def test_08_plates_high_resolution_and_non_blank(self) -> None:
        for p in (PLATE_MAP, PLATE_CARDS):
            with Image.open(p) as im:
                self.assertGreaterEqual(im.width, 1800, f"Plate too narrow: {p.name} ({im.width}px)")
                self.assertGreaterEqual(im.height, 1200, f"Plate too short: {p.name} ({im.height}px)")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"Plate appears blank/low-contrast: {p.name}")

    def test_09_strict_zero_reference_firewall(self) -> None:
        patterns = _forbidden_patterns()
        violations: list[str] = []
        for path in (SCRIPT_PATH, JSON_PATH, REPORT_MD, Path(__file__)):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall violation detected: {violations}")


if __name__ == "__main__":
    unittest.main()
