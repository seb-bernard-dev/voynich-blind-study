#!/usr/bin/env python3
"""Unit & statistical audit tests for Phase 14 Track #2 (`botanical-bridge`)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_SCRIPT = REPO_ROOT / "src" / "botanical_bridge_v14.py"
OUT_JSON = REPO_ROOT / "data" / "v14" / "botanical_bridge.json"
PLATE_ATLAS = REPO_ROOT / "data" / "v14" / "plates" / "p14_botanical_48_morphology_atlas.png"
PLATE_SCORECARD = REPO_ROOT / "data" / "v14" / "plates" / "p14_botanical_to_recipe_bridge_test.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md"
TEST_SELF = Path(__file__).resolve()


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda kv: kv[1])
    q_out = [0.0] * m
    running_min = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_idx, pval = indexed[rank_idx]
        q_val = min(running_min, pval * m / (rank_idx + 1))
        running_min = q_val
        q_out[orig_idx] = min(1.0, max(0.0, q_val))
    return q_out


class TestBotanicalBridgeV14(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_and_t3_epistemic_framing(self) -> None:
        for path in (SRC_SCRIPT, OUT_JSON, PLATE_ATLAS, PLATE_SCORECARD, REPORT_MD):
            self.assertTrue(path.exists(), f"Missing required deliverable: {path}")
            self.assertGreater(path.stat().st_size, 1000, f"Deliverable unexpectedly small: {path}")
        meta = self.data["metadata"]
        self.assertIn("[T3", meta["epistemic_framing"])
        self.assertEqual(meta["n_permutations"], 10_000)
        self.assertTrue(meta["strict_firewall"]["zero_web_search"])
        self.assertTrue(meta["strict_firewall"]["zero_fabricated_plant_glosses"])

    def test_02_exact_48_balanced_plants_and_zero_text_leakage(self) -> None:
        plants = self.data["plants_48"]
        self.assertEqual(len(plants), 48)
        scan_ids = [p["scan_id"] for p in plants]
        self.assertEqual(len(set(scan_ids)), 48, "Duplicate scan IDs found")
        q0 = [p for p in plants if p["quill"] == "Q0"]
        q1 = [p for p in plants if p["quill"] == "Q1"]
        self.assertEqual(len(q0), 24, f"Expected 24 Q0 plants, got {len(q0)}")
        self.assertEqual(len(q1), 24, f"Expected 24 Q1 plants, got {len(q1)}")
        for p in plants:
            self.assertEqual(p["text_leakage_px"], 0, f"Non-zero text leakage on {p['scan_id']}")
            self.assertGreaterEqual(p["n_word_bboxes_masked"], 40)
            self.assertEqual(p["layout_class"], "botanical_single")
        self.assertEqual(self.data["metadata"]["total_text_leakage_px"], 0)

    def test_03_six_archetypes_min_5_each_and_partition_complete(self) -> None:
        archs = self.data["archetypes"]
        self.assertEqual(len(archs), 6)
        total = 0
        all_members: list[str] = []
        for a in archs:
            self.assertGreaterEqual(a["n_plants"], 5, f"{a['archetype_id']} has < 5 plants")
            self.assertEqual(a["n_plants"], a["n_q0"] + a["n_q1"])
            self.assertEqual(len(a["exemplar_scans"]), 4)
            total += a["n_plants"]
            all_members.extend(a["member_scans"])
        self.assertEqual(total, 48)
        self.assertEqual(len(set(all_members)), 48)

    def test_04_decontamination_contract_exact(self) -> None:
        dc = self.data["metadata"]["decontamination_contract"]
        self.assertEqual(dc["raw_corpus_words"], 36_002)
        self.assertEqual(dc["excluded_star_box_words"], 186)
        self.assertEqual(dc["clean_corpus_words"], 35_816)
        self.assertEqual(dc["raw_diagram_labels"], 1_079)
        self.assertEqual(dc["excluded_overlapping_labels"], 309)
        self.assertEqual(dc["clean_isolated_labels"], 770)
        self.assertEqual(dc["clean_act5_recipes"], 324)

    def test_05_test1_test2_test3_structure_and_within_scribe_controls(self) -> None:
        t1 = self.data["test1_layer1_lexical_clustering"]
        self.assertEqual(t1["n_pairs"], 48 * 47 // 2)
        self.assertEqual(t1["n_permutations"], 10_000)
        self.assertEqual(len(t1["per_archetype_cohesion"]), 6)
        self.assertIn("within_scribe_p", t1["global_all_pairs"])
        self.assertIn("within_scribe_p", t1["strict_within_scribe_pairs"])

        t2 = self.data["test2_downstream_recipe_routing"]
        self.assertEqual(t2["n_clean_act5_recipes"], 324)
        self.assertEqual(t2["n_permutations"], 10_000)
        self.assertGreaterEqual(len(t2["targets"]), 5)
        for row in t2["targets"]:
            self.assertIn("unstratified_q_bh", row)
            self.assertIn("within_scribe_q_bh", row)

        t3 = self.data["test3_book_split_and_operators"]
        self.assertEqual(t3["n_operators_tested"], 42)
        self.assertEqual(len(t3["operators_42_x_archetype"]), 42)
        self.assertEqual(len(t3["book_vs_continuous_morphology"]), 14)
        # Verify 6x2 contingency sums to 48 (24 Q0 + 24 Q1)
        mat = np.array(t3["book_vs_archetype_contingency"]["matrix_6x2"])
        self.assertEqual(mat.shape, (6, 2))
        self.assertEqual(int(mat[:, 0].sum()), 24)
        self.assertEqual(int(mat[:, 1].sum()), 24)

    def test_06_exact_bh_fdr_recomputation_max_diff_1e6(self) -> None:
        families = self.data["fdr_families"]
        self.assertGreaterEqual(len(families), 9)
        max_diff = 0.0
        for fam in families:
            pvals = fam["p_values"]
            qvals = fam["q_values"]
            self.assertEqual(len(pvals), fam["n_tests"])
            self.assertEqual(len(qvals), fam["n_tests"])
            recomp = _independent_bh_fdr(pvals)
            for q_rep, q_exp in zip(qvals, recomp):
                diff = abs(float(q_rep) - float(q_exp))
                max_diff = max(max_diff, diff)
                self.assertLessEqual(
                    diff,
                    1e-6,
                    f"BH FDR mismatch in {fam['family_id']}: {q_rep} vs {q_exp}",
                )
        self.assertLessEqual(max_diff, 1e-6)

    def test_07_zero_forbidden_patterns_across_all_owned_files(self) -> None:
        patterns = _forbidden_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD, TEST_SELF]
        hits: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                m = pat.search(text)
                if m:
                    hits.append(f"{path.name}:{label}:{m.group(0)}")
        self.assertEqual(hits, [], f"Forbidden pattern hits detected: {hits}")

    def test_08_high_res_non_blank_plates(self) -> None:
        for plate in (PLATE_ATLAS, PLATE_SCORECARD):
            with Image.open(plate) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2200, f"{plate.name} width {w} < 2200 px")
                self.assertGreaterEqual(h, 1400, f"{plate.name} height {h} < 1400 px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                std = float(arr.std())
                self.assertGreater(std, 20.0, f"{plate.name} appears blank/low-contrast (std={std:.2f})")

    def test_09_honest_verdict_matches_statistical_counts(self) -> None:
        hv = self.data["headline_verdict"]
        kc = hv["key_counts"]
        t1 = self.data["test1_layer1_lexical_clustering"]
        t2 = self.data["test2_downstream_recipe_routing"]
        t3 = self.data["test3_book_split_and_operators"]
        self.assertEqual(kc["test1_per_archetype_within_scribe_sig_q05"], t1["n_per_archetype_sig_within_scribe_q05"])
        self.assertEqual(kc["test2_downstream_within_scribe_sig_q05"], t2["n_sig_within_scribe_q05"])
        self.assertEqual(kc["test3a_book_morph_sig_q05"], t3["n_morph_features_sig_q05"])
        self.assertEqual(kc["test3b_operators_within_scribe_sig_q05"], t3["n_operators_sig_within_scribe_q05"])
        # Verify positive [T1] blue-floral split is accurately recorded
        top_blue = next(r for r in t3["book_vs_continuous_morphology"] if r["feature_id"] == "flower_blue_top")
        self.assertTrue(top_blue["significant_q05"])
        self.assertGreater(top_blue["fold_q1_over_q0"], 5.0)


if __name__ == "__main__":
    unittest.main()
