#!/usr/bin/env python3
"""Unit tests for Phase 18 Track #2 (`vernacular-aligner`):
Optimal-Transport ~1500 Balneo-Spagyric & Apothecary Guild Dictionary Alignment,
Planted Ground-Truth Calibration, 60/40 Held-Out 5-Gate & QAP Audit, Dual Firewall,
6 Flagship Recipes & Museum-Grade PIL Plates.
"""

from __future__ import annotations

import json
import math
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC_PY = ROOT / "src" / "vernacular_dictionary_v18.py"
OUT_JSON = ROOT / "data" / "v18" / "vernacular_dictionary_300.json"
OUT_MD = ROOT / "docs/phase_notes/MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md"
PLATE_OT = ROOT / "data" / "v18" / "plates" / "p18_optimal_transport_lexicon_alignment.png"
PLATE_CARDS = ROOT / "data" / "v18" / "plates" / "p18_master_dictionary_top36_rosetta_cards.png"
TEST_PY = Path(__file__).resolve()

RTH_JSON = ROOT / "data" / "v16" / "reading_truth_harness.json"
RCG_JSON = ROOT / "data" / "v17" / "rosetta_concept_graph.json"

from src.build_monograph import _firewall_patterns
from tests.test_atlas import _forbidden_patterns


def _exact_bh_fdr(p_values: list[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    arr = np.clip(np.asarray(p_values, dtype=np.float64), 0.0, 1.0)
    order = np.argsort(arr, kind="mergesort")
    ranked = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    q_ranked = ranked * (m / ranks)
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = q_ranked
    return [float(x) for x in out]


class TestVernacularDictionaryV18(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.rth = json.loads(RTH_JSON.read_text(encoding="utf-8"))
        cls.rcg = json.loads(RCG_JSON.read_text(encoding="utf-8"))
        cls.md_text = OUT_MD.read_text(encoding="utf-8")

    def test_01_outputs_exist_compact_and_schema_complete(self) -> None:
        self.assertTrue(OUT_JSON.exists(), "Missing vernacular_dictionary_300.json")
        self.assertLess(OUT_JSON.stat().st_size, 2_500_000, "JSON exceeds 2.5 MB limit")
        tmp_files = list((ROOT / "data" / "v18").rglob("*.tmp"))
        self.assertEqual(tmp_files, [], f"Leftover .tmp files detected: {tmp_files}")

        entries = self.data["dictionary_300"]
        self.assertEqual(len(entries), 300)
        self.assertEqual([e["rank"] for e in entries], list(range(1, 301)))
        self.assertEqual(len({e["stem"] for e in entries}), 300)

        required_fields = {
            "rank", "stem", "l1_stem", "sprite_gids", "c_cluster", "structural_role",
            "hero_scan", "hero_folio", "act5_recipe_count", "top1_guild_term",
            "top2_guild_term", "top3_guild_term", "top1_category", "posterior_conf",
            "equivocation_bits", "effective_synonyms", "class_verdict", "lexical_verdict",
        }
        for e in entries:
            missing = required_fields - set(e.keys())
            self.assertEqual(missing, set(), f"Rank {e.get('rank')} missing keys: {missing}")
            self.assertGreater(len(e["sprite_gids"]), 0)
            self.assertIn(e["c_cluster"], {f"C{k}" for k in range(1, 9)})

    def test_02_clean_corpus_and_split_parity(self) -> None:
        ccp = self.data["metadata"]["clean_corpus_parity"]
        self.assertEqual(ccp["clean_body_words"], 35_816)
        self.assertEqual(ccp["surviving_scans"], 205)
        self.assertEqual(ccp["flagged_star_leaks_excluded"], 186)
        self.assertEqual(ccp["clean_isolated_labels"], 770)
        self.assertEqual(ccp["overlapping_labels_excluded"], 309)
        self.assertEqual(ccp["peeled_l1_types"], 6_677)
        self.assertEqual(ccp["train_scans"], self.rth["split_60_40"]["n_train_scans"])
        self.assertEqual(ccp["test_scans"], self.rth["split_60_40"]["n_test_scans"])
        self.assertEqual(ccp["train_tokens"], self.rth["split_60_40"]["n_train_tokens"])
        self.assertEqual(ccp["test_tokens"], self.rth["split_60_40"]["n_test_tokens"])

    def test_03_exact_top50_rosetta_and_top100_concept_parity(self) -> None:
        entries = self.data["dictionary_300"]
        ref_top50 = [r["stem"] for r in self.rth["gate5_rosetta_cascade"]["top50_rosetta_anchors"]]
        cur_top50 = [e["stem"] for e in entries[:50]]
        self.assertEqual(cur_top50, ref_top50, "Top-50 Rosetta Anchor parity diverged!")

        ref_top100 = self.rcg["part_a_concept_ontology"]["top100_stems"]
        cur_top100 = entries[:100]
        self.assertEqual([e["stem"] for e in cur_top100], [r["stem"] for r in ref_top100])
        self.assertEqual([e["c_cluster"] for e in cur_top100], [r["cluster_id"] for r in ref_top100])

    def test_04_planted_ground_truth_calibration_recovery(self) -> None:
        pl = self.data["planted_ground_truth_calibration"]
        self.assertTrue(pl["passed_calibration_gate"])
        self.assertGreaterEqual(pl["top3_exact_accuracy"], 0.80)
        self.assertGreaterEqual(pl["top1_exact_accuracy"], 0.70)
        self.assertGreaterEqual(pl["hungarian_exact_accuracy"], 0.70)
        self.assertGreaterEqual(pl["exact_class_accuracy"], 0.85)
        self.assertLess(pl["scrambled_null_top3_accuracy"], 0.10)

    def test_05_real_60_40_five_gate_and_qap_audit(self) -> None:
        rma = self.data["real_manuscript_alignment"]
        ev = rma["five_gate_self_audit"]
        self.assertEqual(ev["n_perm"]["gate1"], 10_000)
        self.assertEqual(ev["n_perm"]["gate2"], 10_000)
        self.assertEqual(ev["n_perm"]["gate3"], 10_000)
        self.assertTrue(ev["passed_gates_1_to_3"], f"Expected Gates 1-3 PASS, got {ev}")
        self.assertGreaterEqual(ev["gate1"]["z"], 3.5)
        self.assertGreaterEqual(ev["gate2"]["z"], 4.0)
        self.assertGreaterEqual(ev["gate3"]["z"], 3.5)
        self.assertLess(ev["gate1"]["q_within_key"], 0.01)
        self.assertLess(ev["gate2"]["q_within_key"], 0.001)
        self.assertLess(ev["gate3"]["q_within_key"], 0.01)

        qap = rma["heldout_40pct_qap"]
        self.assertEqual(qap["n_permutations"], 10_000)
        self.assertGreater(qap["mantel_r"], 0.0)
        self.assertGreaterEqual(qap["z_score"], 3.0)
        self.assertLess(qap["bh_q"], 0.01)

    def test_06_exact_bh_fdr_recomputation(self) -> None:
        for fam_name, fam in self.data["fdr_families"].items():
            pvals = fam["p_values"]
            qvals = fam["q_values"]
            recomputed = _exact_bh_fdr(pvals)
            self.assertEqual(len(qvals), len(recomputed))
            for q_rep, q_exp in zip(qvals, recomputed):
                self.assertLessEqual(
                    abs(q_rep - q_exp),
                    1e-6,
                    f"BH FDR mismatch in {fam_name}: reported {q_rep} vs exact {q_exp}",
                )

    def test_07_equivocation_and_honest_epistemic_verdicts(self) -> None:
        entries = self.data["dictionary_300"]
        for e in entries:
            h = e["equivocation_bits"]
            self.assertGreater(h, 0.0)
            self.assertLessEqual(h, math.log2(300.0) + 1e-3)
            self.assertAlmostEqual(e["effective_synonyms"], 2.0 ** h, delta=0.05)
            # Zero fake lexical certainty: Gate 5 is open and H > 0.5 bits
            if h > 0.5:
                self.assertEqual(e["lexical_verdict"], "[T3_CANDIDATE_GLOSS]")
            self.assertIn(e["class_verdict"], {"[T1_STRUCTURAL_CLASS_LOCKED]", "[T3]"})

        rma = self.data["real_manuscript_alignment"]
        self.assertEqual(rma["n_stems_lexical_t3_candidate"], 300)
        self.assertGreaterEqual(rma["n_classes_t1_locked"], 4)
        expected_locked_stems = sum(
            r["n_stems"] for r in rma["per_class_heldout_audit"]
            if r["class_verdict"] == "[T1_STRUCTURAL_CLASS_LOCKED]"
        )
        self.assertEqual(rma["n_stems_class_t1_locked"], expected_locked_stems)

        eq = rma["equivocation_summary"]
        self.assertGreater(eq["species_vs_non_species_diff_bits"], 0.5)
        self.assertGreater(eq["contrast_z_score"], 3.5)
        self.assertLess(eq["contrast_bh_q"], 0.01)

    def test_08_coupling_8x8_matrix_validity(self) -> None:
        mat = np.asarray(self.data["real_manuscript_alignment"]["coupling_8x8_c_vs_g_pct"], dtype=np.float64)
        self.assertEqual(mat.shape, (8, 8))
        self.assertTrue(np.all(mat >= 0.0))
        row_sums = mat.sum(axis=1)
        for ri, rs in enumerate(row_sums):
            self.assertAlmostEqual(float(rs), 100.0, delta=0.15, msg=f"Row C{ri+1} sum != 100%: {rs}")

    def test_09_six_flagship_recipes_present_in_json_and_md(self) -> None:
        expected_rids = ["CR238", "CR294", "CR211", "CR262", "CR143", "CR169"]
        recs = self.data["flagship_6_recipes"]
        self.assertEqual([r["recipe_id"] for r in recs], expected_rids)
        for rec in recs:
            self.assertGreater(rec["n_clean_words"], 10)
            self.assertGreater(rec["n_top300_matched"], 0)
            self.assertGreater(rec["mean_equivocation_bits"], 1.0)
            self.assertIn(rec["recipe_id"], self.md_text)
        # Verify all 300 dictionary entries appear in the Markdown glossary
        for e in self.data["dictionary_300"]:
            self.assertIn(f"| {e['rank']} | `{e['stem']}` |", self.md_text)

    def test_10_zero_dual_firewall_hits_across_all_owned_files(self) -> None:
        pats = _forbidden_patterns() + _firewall_patterns()
        targets = [SRC_PY, OUT_JSON, OUT_MD, TEST_PY]
        violations: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name}: {lbl} matched '{m.group(0)}'")
        self.assertEqual(violations, [], f"Dual firewall violations detected: {violations[:10]}")

    def test_11_museum_plates_resolution_and_crispness(self) -> None:
        for path, min_w, min_h in (
            (PLATE_OT, 2600, 1900),
            (PLATE_CARDS, 2600, 2200),
        ):
            self.assertTrue(path.exists(), f"Missing plate: {path}")
            self.assertGreater(path.stat().st_size, 100_000, f"Plate suspiciously small: {path}")
            with Image.open(path) as im:
                w, h = im.size
                self.assertGreaterEqual(w, min_w, f"{path.name} width {w} < {min_w}")
                self.assertGreaterEqual(h, min_h, f"{path.name} height {h} < {min_h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float64)
                self.assertGreater(float(arr.std()), 20.0, f"{path.name} appears blank or washed out")


if __name__ == "__main__":
    unittest.main(verbosity=2)
