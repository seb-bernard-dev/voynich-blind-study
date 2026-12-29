#!/usr/bin/env python3
"""Comprehensive verification suite for Phase 13 Track #2:
Whole-Codex Clean Cross-Act Inflection Law & Master Illustrated Dictionary.
"""

from __future__ import annotations

import csv
import json
import re
import unittest
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_SCRIPT = REPO_ROOT / "src" / "inflection_lexicon_v13.py"
OUT_JSON = REPO_ROOT / "data" / "v13" / "inflection_lexicon.json"
PLATE_MATRIX = REPO_ROOT / "data" / "v13" / "plates" / "p13_cross_act_inflection_matrix.png"
PLATE_DICT = REPO_ROOT / "data" / "v13" / "plates" / "p13_master_illustrated_dictionary_sample.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md"
THIS_TEST = Path(__file__).resolve()


def _recompute_bh_fdr(p_values: Sequence[float]) -> list[float]:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda kv: kv[1])
    out = [0.0] * m
    running_min = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_idx, p_val = indexed[rank_idx]
        q_val = min(running_min, p_val * m / (rank_idx + 1))
        running_min = q_val
        out[orig_idx] = min(1.0, max(0.0, q_val))
    return out


class TestInflectionLexiconV13(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.closed_crib = json.loads(
            (REPO_ROOT / "data" / "v11" / "closed_crib.json").read_text(encoding="utf-8")
        )
        cls.valid_cr_ids = {
            r["recipe_id"]
            for r in cls.closed_crib["closed_set_b_clean_act5_recipes"]["recipes_summary"]
        }

    def test_01_outputs_exist_and_json_compact(self) -> None:
        for p in (SRC_SCRIPT, OUT_JSON, PLATE_MATRIX, PLATE_DICT, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required Phase 13 Track #2 output: {p}")
        self.assertLess(
            OUT_JSON.stat().st_size,
            2_500_000,
            f"inflection_lexicon.json exceeds 2.5 MB limit: {OUT_JSON.stat().st_size} bytes",
        )
        self.assertGreater(REPORT_MD.stat().st_size, 8_000)

    def test_02_strict_decontamination_contract(self) -> None:
        # Independently verify ground-truth exclusion counts from v9 audit CSVs
        with (REPO_ROOT / "data/v9/memory/flagged_tokens.csv").open(encoding="utf-8") as fh:
            flagged_ids = {r["word_id"] for r in csv.DictReader(fh)}
        with (REPO_ROOT / "data/v9/diagrams/coordinate_audit.csv").open(encoding="utf-8") as fh:
            overlap_ids = {r["label"] for r in csv.DictReader(fh) if float(r["coverage"]) >= 0.80}

        self.assertEqual(len(flagged_ids), 186)
        self.assertEqual(len(overlap_ids), 309)

        audit = self.payload["metadata"]["decontamination_contract"]
        self.assertEqual(audit["raw_body_words"], 36_002)
        self.assertEqual(audit["excluded_star_box_word_ids"], 186)
        self.assertEqual(audit["clean_body_words"], 35_816)
        self.assertEqual(audit["raw_diagram_labels"], 1_079)
        self.assertEqual(audit["excluded_overlapping_label_ids"], 309)
        self.assertEqual(audit["clean_isolated_labels"], 770)
        self.assertEqual(audit["clean_act5_recipes_verified"], 324)

    def test_03_exact_bh_fdr_recomputation_all_families(self) -> None:
        law = self.payload["universal_inflection_law"]
        self.assertEqual(self.payload["metadata"]["n_permutations"], 10_000)
        for fam_key, expected_len in (
            ("family_cmh_stratified_within_stem", 55),
            ("family_unweighted_stem_signflip", 55),
            ("family_monotone_act2_act4_act5", 5),
        ):
            rows = law[fam_key]
            self.assertEqual(len(rows), expected_len, f"{fam_key} length mismatch")
            pvals = [r["p_value"] for r in rows]
            recomp_q = _recompute_bh_fdr(pvals)
            max_diff = max(abs(r["q_value"] - q) for r, q in zip(rows, recomp_q))
            self.assertLessEqual(
                max_diff,
                1e-6,
                f"BH FDR q-value drift in {fam_key}: max_diff={max_diff}",
            )

    def test_04_same_scribe_controls_prove_discourse_inflection(self) -> None:
        cmh = {
            (r["bridge_id"], r["feature"]): r
            for r in self.payload["universal_inflection_law"]["family_cmh_stratified_within_stem"]
        }
        # B10: Q0 Act Ia -> Q0 Act V (same scribe Q0)
        for feat in ("op_rate", "qo_rate", "th_eh_rate", "affix_rate", "nom_rate"):
            rec_q0 = cmh[("B10", feat)]
            self.assertEqual(rec_q0["bridge_group"], "same_scribe_control")
            self.assertGreaterEqual(rec_q0["n_shared_stems"], 400)
            self.assertLess(rec_q0["q_value"], 0.05, f"Q0->Q0 control failed [T1] on {feat}")
            self.assertEqual(rec_q0["tier"], "[T1]")

        # B11: Q1 Act Ib -> Q1 Act V (same scribe Q1)
        for feat in ("op_rate", "qo_rate", "th_eh_rate", "affix_rate", "nom_rate"):
            rec_q1 = cmh[("B11", feat)]
            self.assertEqual(rec_q1["bridge_group"], "same_scribe_control")
            self.assertGreaterEqual(rec_q1["n_shared_stems"], 400)
            self.assertLess(rec_q1["q_value"], 0.05, f"Q1->Q1 control failed [T1] on {feat}")
            self.assertEqual(rec_q1["tier"], "[T1]")

    def test_05_all_six_core_bridges_and_honest_nulls_present(self) -> None:
        cmh = {
            (r["bridge_id"], r["feature"]): r
            for r in self.payload["universal_inflection_law"]["family_cmh_stratified_within_stem"]
        }
        for bid in ("B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11"):
            self.assertIn((bid, "op_rate"), cmh)
        # Major cross-act operational jumps must be [T1]
        for bid in ("B01", "B02", "B03", "B05", "B07", "B09"):
            self.assertEqual(cmh[(bid, "op_rate")]["tier"], "[T1]", f"{bid} op_rate should be [T1]")
            self.assertGreater(cmh[(bid, "op_rate")]["delta"], 0.0)
        # Honest nulls recorded transparently
        self.assertGreaterEqual(len(self.payload["headline_summary"]["honest_nulls"]), 1)

    def test_06_affix_transition_flow_conservation(self) -> None:
        flow = self.payload["universal_inflection_law"]["affix_transition_flow"]
        n_stems = flow["n_stems"]
        self.assertGreater(n_stems, 800)
        cat_sum = sum(flow["catalog_stem_mass"].values())
        proc_sum = sum(flow["procedural_stem_mass"].values())
        self.assertAlmostEqual(cat_sum, n_stems, delta=1.5)
        self.assertAlmostEqual(proc_sum, n_stems, delta=1.5)
        self.assertGreater(
            flow["procedural_share"]["Thermal_QO_Op"],
            flow["catalog_share"]["Thermal_QO_Op"],
        )

    def test_07_master_dictionary_schema_and_coverage(self) -> None:
        entries = self.payload["dictionary_entries"]
        self.assertGreaterEqual(len(entries), 250)
        self.assertEqual(len(entries), 300)

        required_fields = (
            "rank",
            "stem",
            "sprite_gids",
            "total_clean_tokens",
            "n_acts",
            "primary_catalog_origin",
            "hero_source_scan",
            "hero_folio",
            "has_clean_isolated_label",
            "catalog_forms",
            "procedural_forms",
            "op_rate_catalog",
            "op_rate_procedural",
            "op_shift_delta",
            "affix_rate_catalog",
            "affix_rate_procedural",
            "linked_act5_recipes",
            "linked_act4_scans",
            "linked_act1_scans",
            "structural_role_tag",
        )
        origins_seen = set()
        stems_seen = set()
        for idx, e in enumerate(entries, 1):
            self.assertEqual(e["rank"], idx)
            for k in required_fields:
                self.assertIn(k, e, f"Missing key {k} in dictionary entry {e.get('stem')}")
            self.assertGreaterEqual(len(e["stem"]), 2)
            self.assertGreaterEqual(e["total_clean_tokens"], 3)
            self.assertTrue(e["sprite_gids"], f"Empty sprite_gids for {e['stem']}")
            self.assertTrue(e["catalog_forms"], f"Empty catalog_forms for {e['stem']}")
            self.assertTrue(e["procedural_forms"], f"Empty procedural_forms for {e['stem']}")
            self.assertTrue(e["hero_source_scan"].startswith("S"))
            self.assertTrue(e["structural_role_tag"].startswith(("[T1]", "[T2]")))
            origins_seen.add(e["primary_catalog_origin"])
            stems_seen.add(e["stem"])
            for cr in e["linked_act5_recipes"]:
                self.assertIn(cr, self.valid_cr_ids, f"Invalid Act V recipe ID: {cr}")

        self.assertEqual(len(stems_seen), 300, "Duplicate stems found in dictionary")
        self.assertEqual(origins_seen, {"Act Ia", "Act Ib", "Act II", "S159", "Act IV"})
        self.assertEqual(len(self.payload["flagship_12_stems"]), 12)

    def test_08_zero_firewall_leakage_across_all_owned_files(self) -> None:
        patterns = _forbidden_patterns()
        targets = [SRC_SCRIPT, OUT_JSON, REPORT_MD, THIS_TEST]
        violations: list[str] = []
        for path in targets:
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Firewall leakage detected: {violations}")

    def test_09_plates_high_resolution_and_non_blank(self) -> None:
        for p in (PLATE_MATRIX, PLATE_DICT):
            im = Image.open(p).convert("L")
            w, h = im.size
            std_val = float(np.asarray(im, dtype=np.float32).std())
            self.assertGreaterEqual(w, 2000, f"Plate {p.name} width < 2000px: {w}")
            self.assertGreaterEqual(h, 1200, f"Plate {p.name} height < 1200px: {h}")
            self.assertGreater(std_val, 15.0, f"Plate {p.name} looks blank/low-contrast: std={std_val:.2f}")

    def test_10_markdown_report_contains_top50_table(self) -> None:
        md = REPORT_MD.read_text(encoding="utf-8")
        self.assertIn("## 5. Master Cross-Act Illustrated Dictionary — Top 50 Grounded Entries", md)
        table_rows = re.findall(r"^\| \d+ \| \*\*`[^`]+`\*\* \|", md, re.MULTILINE)
        self.assertEqual(len(table_rows), 50, f"Expected 50 tabulated dictionary rows in report, found {len(table_rows)}")


if __name__ == "__main__":
    unittest.main()
