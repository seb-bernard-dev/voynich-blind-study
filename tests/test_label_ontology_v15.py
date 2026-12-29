#!/usr/bin/env python3
"""Verification test suite for Phase 15 Track #2 (`label-ontology`).

Verifies:
  1. Strict clean-label de-contamination: exact 770 clean labels, 0/309 overlap leaks.
  2. Strict body de-contamination: exact 35,816 clean body words, 0/186 star leaks, 324 clean Act V recipes.
  3. Exact Inverse-H2 parity on body action counts vs data/v13/inverse_h2.json.
  4. Exact Benjamini-Hochberg step-up FDR q-values (<= 1e-6 error) across all 9 FDR families.
  5. Exact Act IV Jar (55) vs Cut-Organ (130) counts & [T1] within-page Tall_Core replication.
  6. Exact Act II 12-wheel (n=150) [T1] Circular Mantel (all & cross-scan) + Inner/Outer contraction.
  7. Honest [T1]/[T2]/[T3] tier consistency across every test in Families A, B, and C.
  8. Compact JSON (< 2.5 MB) and complete schema integrity.
  9. Zero forbidden patterns from tests/test_atlas.py::_forbidden_patterns() across all owned files.
 10. Both PIL plates exist, >= 2400x1800, valid RGB PNGs with crisp non-blank visual content.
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
OUT_JSON = DATA / "v15" / "label_ontology.json"
PLATE_ACT4 = DATA / "v15" / "plates" / "p15_act4_jar_vs_organ_ontology.png"
PLATE_ACT2 = DATA / "v15" / "plates" / "p15_act2_wheel_cyclic_structure.png"
REPORT_MD = ROOT / "docs/phase_notes/LABEL_ONTOLOGY_V15.md"
SCRIPT_PY = ROOT / "src" / "label_ontology_v15.py"


def _reference_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    q_sorted = [0.0] * m
    running = 1.0
    for i in range(m - 1, -1, -1):
        val = indexed[i][1] * m / (i + 1)
        running = min(running, val)
        q_sorted[i] = min(1.0, max(0.0, running))
    out = [0.0] * m
    for pos, (orig_idx, _) in enumerate(indexed):
        out[orig_idx] = q_sorted[pos]
    return out


class TestLabelOntologyV15(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_compact_json_and_required_schema(self) -> None:
        size_bytes = OUT_JSON.stat().st_size
        self.assertLess(size_bytes, 2_500_000, f"JSON exceeds 2.5 MB: {size_bytes}")
        for key in (
            "metadata",
            "decontamination_audit",
            "inverse_h2_action_summary",
            "headline_verdict",
            "section_summary_770",
            "family_a_act4_jar_vs_organ",
            "family_b_act2_12wheels",
            "family_c_baths_and_switchboard",
            "fdr_families",
            "plates",
            "clean_labels_770",
        ):
            self.assertIn(key, self.payload, f"Missing top-level key: {key}")
        self.assertEqual(self.payload["metadata"]["seed"], 20261502)
        self.assertEqual(self.payload["metadata"]["n_permutations"], 10_000)

    def test_02_strict_clean_770_labels_zero_overlap_leaks(self) -> None:
        audit = self.payload["decontamination_audit"]
        self.assertEqual(audit["raw_labels_total"], 1079)
        self.assertEqual(audit["overlapping_labels_excluded"], 309)
        self.assertEqual(audit["clean_labels_retained"], 770)
        self.assertEqual(audit["overlap_leak_count"], 0)

        with (DATA / "v9/diagrams/coordinate_audit.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        over_ids = {r["label"] for r in rows if float(r["coverage"]) >= 0.80}
        self.assertEqual(len(over_ids), 309)

        clean_rows = self.payload["clean_labels_770"]
        self.assertEqual(len(clean_rows), 770)
        ids = {r["id"] for r in clean_rows}
        self.assertEqual(len(ids), 770)
        self.assertEqual(ids & over_ids, set(), "Found overlapping label leak in clean_labels_770!")
        for r in clean_rows:
            self.assertLess(r["cov"], 0.80)

        sec_sum = sum(s["n_clean_labels"] for s in self.payload["section_summary_770"])
        self.assertEqual(sec_sum, 770)

    def test_03_strict_body_decontamination_and_inverse_h2_parity(self) -> None:
        audit = self.payload["decontamination_audit"]
        self.assertEqual(audit["raw_body_words_total"], 36_002)
        self.assertEqual(audit["flagged_star_words_excluded"], 186)
        self.assertEqual(audit["clean_body_words_retained"], 35_816)
        self.assertEqual(audit["star_leak_count"], 0)
        self.assertEqual(audit["clean_act5_recipes"], 324)

        ih2_ref = json.loads((DATA / "v13/inverse_h2.json").read_text(encoding="utf-8"))
        self.assertEqual(
            self.payload["inverse_h2_action_summary"]["body_35816_actions"],
            ih2_ref["inverse_h2_model"]["action_counts"],
        )
        self.assertEqual(sum(self.payload["inverse_h2_action_summary"]["clean_labels_770_actions"].values()), 770)

    def test_04_exact_bh_fdr_all_families(self) -> None:
        fams = self.payload["fdr_families"]
        self.assertGreaterEqual(len(fams), 9)
        for fam in fams:
            pvals = fam["p_values"]
            qvals = fam["q_values"]
            self.assertEqual(len(pvals), fam["n_tests"])
            self.assertEqual(len(qvals), fam["n_tests"])
            ref_q = _reference_bh_fdr(pvals)
            for got, exp in zip(qvals, ref_q):
                self.assertLessEqual(abs(got - exp), 1e-6, f"BH FDR drift in {fam['family_id']}: {got} vs {exp}")

    def test_05_family_a_act4_jar_vs_organ_clean_replication(self) -> None:
        fa = self.payload["family_a_act4_jar_vs_organ"]
        self.assertEqual(fa["counts"]["n_jars_clean"], 55)
        self.assertEqual(fa["counts"]["n_organs_clean"], 130)
        self.assertEqual(fa["counts"]["n_total_pharmacy_clean"], 185)
        self.assertEqual(fa["counts"]["quills_present"], ["Q0", "Q1", "Q2"])
        self.assertEqual(fa["counts"]["n_mixed_spreads_with_both"], 11)

        a1_by_id = {r["metric_id"]: r for r in fa["subfamily_a1_morphology_operators"]}
        raw_tc = a1_by_id["raw_tall_core"]
        l1_tc = a1_by_id["l1_tall_core"]
        self.assertAlmostEqual(raw_tc["jar_mean"], 45 / 55, places=4)
        self.assertAlmostEqual(raw_tc["organ_mean"], 80 / 130, places=4)
        self.assertLess(raw_tc["q_within_page"], 0.05)
        self.assertEqual(raw_tc["tier_within_page"], "[T1]")
        self.assertLess(l1_tc["q_within_page"], 0.05)
        self.assertEqual(l1_tc["tier_within_page"], "[T1]")

    def test_06_family_b_act2_12wheel_cyclic_and_radial_contraction(self) -> None:
        fb = self.payload["family_b_act2_12wheels"]
        self.assertEqual(fb["counts"]["n_w12_clean_labels"], 150)
        self.assertEqual(fb["counts"]["n_populated_wheels"], 11)
        self.assertEqual(fb["counts"]["empty_wheel_ids"], ["W07"])

        b1_by_id = {t["test_id"]: t for t in fb["b1_sequential_progression"]["tests"]}
        self.assertEqual(b1_by_id["circular_mantel_l1_stems_all"]["tier"], "[T1]")
        self.assertEqual(b1_by_id["circular_mantel_l1_stems_cross_scan"]["tier"], "[T1]")
        self.assertEqual(b1_by_id["circular_lag1_vs_lag6_jaccard"]["tier"], "[T1]")
        self.assertGreater(b1_by_id["circular_mantel_l1_stems_cross_scan"]["stat"], 0.20)

        b2 = fb["b2_angular_periodicity"]
        self.assertEqual(len(b2["harmonics_32"]), 32)
        self.assertEqual(b2["n_fdr05_hits"], 0)

        b3_by_id = {t["metric_id"]: t for t in fb["b3_inner_vs_outer_ring"]["tests"]}
        self.assertEqual(b3_by_id["raw_len"]["tier_within_wheel"], "[T1]")
        self.assertEqual(b3_by_id["l1_len"]["tier_within_wheel"], "[T1]")
        self.assertEqual(b3_by_id["has_onset"]["tier_within_wheel"], "[T1]")
        self.assertLess(b3_by_id["raw_len"]["diff_outer_minus_inner"], -0.5)
        self.assertEqual(b3_by_id["has_terminal"]["tier_within_wheel"], "[T3]")

    def test_07_family_c_baths_and_switchboard_honest_tiers(self) -> None:
        fc = self.payload["family_c_baths_and_switchboard"]
        self.assertEqual(fc["profiles"]["act3_baths"]["n_clean_labels"], 13)
        self.assertEqual(fc["profiles"]["switchboard_85_86"]["n_clean_labels"], 60)
        self.assertEqual(fc["profiles"]["all_other_clean"]["n_clean_labels"], 697)
        for t in fc["tests"]:
            exp_tier = "[T1]" if t["q_value"] < 0.05 else ("[T2]" if t["p_value"] < 0.05 else "[T3]")
            self.assertEqual(t["tier"], exp_tier, f"Tier mismatch on {t['test_id']}")

    def test_08_epistemic_tier_consistency_across_all_tests(self) -> None:
        def check_tier(p: float, q: float, tier: str, label: str) -> None:
            exp = "[T1]" if q < 0.05 else ("[T2]" if p < 0.05 else "[T3]")
            self.assertEqual(tier, exp, f"Tier mismatch on {label}: p={p}, q={q}, got {tier}")

        fa = self.payload["family_a_act4_jar_vs_organ"]
        for r in fa["subfamily_a1_morphology_operators"] + fa["subfamily_a2_reuse_and_routing"]:
            check_tier(r["p_unstrat"], r["q_unstrat"], r["tier_unstrat"], r["metric_id"] + "_u")
            check_tier(r["p_within_page"], r["q_within_page"], r["tier_within_page"], r["metric_id"] + "_w")

        fb = self.payload["family_b_act2_12wheels"]
        for t in fb["b1_sequential_progression"]["tests"]:
            check_tier(t["p_value"], t["q_value"], t["tier"], t["test_id"])
        for h in fb["b2_angular_periodicity"]["harmonics_32"]:
            check_tier(h["p_value"], h["q_value"], h["tier"], f"{h['feature_id']}_k{h['k']}")
        for t in fb["b3_inner_vs_outer_ring"]["tests"]:
            check_tier(t["p_within_wheel"], t["q_within_wheel"], t["tier_within_wheel"], t["metric_id"])

    def test_09_zero_forbidden_patterns_across_owned_files(self) -> None:
        pats = _forbidden_patterns()
        for fpath in (SCRIPT_PY, OUT_JSON, REPORT_MD, Path(__file__)):
            self.assertTrue(fpath.exists(), f"Missing owned file: {fpath}")
            txt = fpath.read_text(encoding="utf-8")
            hits = [lbl for lbl, pat in pats if pat.search(txt)]
            self.assertEqual(hits, [], f"Forbidden pattern hits in {fpath.name}: {hits}")

    def test_10_plates_exist_high_res_and_non_blank(self) -> None:
        for pth in (PLATE_ACT4, PLATE_ACT2):
            self.assertTrue(pth.exists(), f"Missing plate: {pth}")
            self.assertGreater(pth.stat().st_size, 150_000, f"Plate too small: {pth}")
            with Image.open(pth) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertGreaterEqual(im.width, 2400)
                self.assertGreaterEqual(im.height, 1800)
                arr = np.asarray(im, dtype=np.float32)
                self.assertGreater(float(arr.std()), 25.0, f"Plate appears flat/blank: {pth}")


if __name__ == "__main__":
    unittest.main()
