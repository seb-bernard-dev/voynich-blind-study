#!/usr/bin/env python3
"""Verification suite for Phase 13 Track #1 (`operator-periodic`):
Periodic Table of 4-Slot Operators, Featural-to-Functional Law (10,000 perms + BH FDR),
5-State Conjugation Paradigms, High-Res PIL Plates, and Strict Firewall.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.lullian_vectors_v12 import bh_fdr
from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parent.parent
OUT_JSON = ROOT / "data" / "v13" / "operator_periodic.json"
PLATE_1 = ROOT / "data" / "v13" / "plates" / "p13_periodic_table_4slots.png"
PLATE_2 = ROOT / "data" / "v13" / "plates" / "p13_featural_operator_geometry.png"
DOC_MD = ROOT / "docs/phase_notes/PERIODIC_TABLE_OF_OPERATORS_V13.md"
SRC_PY = ROOT / "src" / "operator_periodic_v13.py"
TEST_PY = Path(__file__).resolve()


class TestOperatorPeriodicV13(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing output JSON: {OUT_JSON}"
        with open(OUT_JSON, "r", encoding="utf-8") as fh:
            cls.payload = json.load(fh)

    def test_01_decontaminated_corpus_186_star_exclusion(self) -> None:
        audit = self.payload["corpus_audit"]
        self.assertEqual(audit["raw_total_words"], 36_002)
        self.assertEqual(audit["flagged_star_ids_loaded"], 186)
        self.assertEqual(audit["excluded_star_words"], 186)
        self.assertEqual(audit["clean_total_words"], 35_816)
        self.assertEqual(audit["n_pages"], 205)
        self.assertEqual(audit["total_clean_lines"], 7_265)
        self.assertEqual(audit["excluded_scan_range"], ["S184", "S206"])
        # Domain token counts must sum strictly to 35,816
        self.assertEqual(sum(audit["domain_token_counts"].values()), 35_816)

    def test_02_all_42_modifier_operators_and_24_medials_mapped(self) -> None:
        pt = self.payload["periodic_table"]
        self.assertEqual(pt["n_modifier_operators"], 42)
        self.assertEqual(pt["slot_operator_counts"]["onset"], 15)
        self.assertEqual(pt["slot_operator_counts"]["tall"], 6)
        self.assertEqual(pt["slot_operator_counts"]["terminal"], 21)
        self.assertEqual(len(pt["all_42_operators"]), 42)
        self.assertEqual(pt["n_top_medial_families"], 24)
        self.assertEqual(len(pt["top_24_medial_families"]), 24)

        # Verify no NONE entries and all 4 axes populated on every operator
        seen_ids = set()
        for op in pt["all_42_operators"]:
            self.assertNotEqual(op["symbol"], "NONE")
            self.assertNotIn(op["operator_id"], seen_ids)
            seen_ids.add(op["operator_id"])
            for axis_k in (
                "axis1_op_nom",
                "axis2_line_position",
                "axis3_domain_acts",
                "axis4_visual_strokes",
                "lullian_swaps",
            ):
                self.assertIn(axis_k, op)
            self.assertRegex(op["gid"], r"^G\d{2}$")
            self.assertEqual(len(op["axis4_visual_strokes"]["nmf8_weights"]), 8)
            self.assertEqual(len(op["axis3_domain_acts"]["lifts"]), 6)
            self.assertIn(op["evidence_tier"], ("[T1]", "[T2]"))
            self.assertGreater(op["token_count"], 0)

    def test_03_exact_bh_fdr_all_families_max_diff_1e6(self) -> None:
        law = self.payload["featural_functional_law"]
        self.assertEqual(law["n_permutations"], 10_000)

        for fam_key in (
            "primary_spearman_64",
            "primary_pearson_64",
            "non_tall_control_n15",
            "macro_stroke_composites_48",
        ):
            fam = law[fam_key]
            pvals = fam["p_values"]
            q_stored = fam["q_values_bh"]
            self.assertEqual(len(pvals), len(q_stored))
            self.assertGreater(len(pvals), 0)
            q_recomp = bh_fdr(pvals)
            max_diff = max(abs(a - b) for a, b in zip(q_stored, q_recomp))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {fam_key}: {max_diff}")

        # Verify Mantel & Ridge BH FDR too
        for grp_key, p_field in (
            ("multivariate_mantel_tests", "p_perm_greater"),
            ("omnibus_ridge8_tests", "p_perm"),
        ):
            rows = law[grp_key]
            q_recomp = bh_fdr([r[p_field] for r in rows])
            max_diff = max(abs(r["q_bh"] - q) for r, q in zip(rows, q_recomp))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {grp_key}: {max_diff}")

    def test_04_surviving_t1_stroke_lock_and_honest_nulls(self) -> None:
        law = self.payload["featural_functional_law"]
        prim = law["primary_spearman_64"]
        self.assertEqual(prim["n_tests"], 64)
        self.assertGreaterEqual(prim["n_sig_fdr05"], 1)
        top_lock = prim["surviving_t1_locks"][0]
        self.assertEqual(top_lock["stroke_primitive"], "SP7_open_left_curve")
        self.assertEqual(top_lock["functional_axis"], "slot_terminal_share")
        self.assertGreater(top_lock["corr"], 0.70)
        self.assertLess(top_lock["q_bh"], 0.05)

        # Multivariate Mantel Slot-4D must survive BH FDR
        m_slot = next(
            m for m in law["multivariate_mantel_tests"] if m["target_space"] == "slot_affinity_4d"
        )
        self.assertTrue(m_slot["sig_fdr05"])
        self.assertLess(m_slot["q_bh"], 0.05)

        # Honest null verification: single-stroke -> op_nom_log2_lift must not falsely claim q < 0.05
        op_tests = [r for r in prim["all_tests"] if r["functional_axis"] == "op_nom_log2_lift"]
        self.assertEqual(len(op_tests), 8)
        self.assertTrue(all(not r["sig_fdr05"] for r in op_tests))

    def test_05_five_state_conjugation_paradigm_and_ten_stems(self) -> None:
        conj = self.payload["conjugation_paradigms"]
        self.assertEqual(conj["n_functional_states"], 5)
        self.assertEqual(len(conj["state_paradigm_table"]), 5)
        self.assertEqual(len(conj["ten_concrete_stem_paradigms"]), 10)
        self.assertGreaterEqual(conj["n_eligible_multistate_stems"], 20)

        for sl in ("onset", "tall", "terminal"):
            hom = conj["slot_homogeneity_tests"][sl]
            self.assertGreater(hom["chi2"], 1000.0)
            self.assertLess(hom["p_value"], 1e-50)

        for stem in conj["ten_concrete_stem_paradigms"]:
            self.assertGreaterEqual(stem["n_slot_configs"], 4)
            self.assertEqual(len(stem["states"]), 5)
            for sk, sd in stem["states"].items():
                self.assertGreaterEqual(sd["state_tokens"], 5, f"{stem['medial_stem']} weak in {sk}")
                self.assertGreaterEqual(sd["enriched_form_count"], 2, f"{stem['medial_stem']} singleton in {sk}")

    def test_06_svd_axes_and_phase12_swap_alignment(self) -> None:
        svd = self.payload["svd_functional_axes"]
        self.assertEqual(svd["dim"], 32)
        self.assertEqual(svd["phase12_dual_gate_swaps_total"], 84)
        self.assertEqual(svd["phase12_tested_swaps_total"], 249)
        self.assertGreater(svd["centroid_sep_op_nom"], 0.15)
        # Op/Nom polarity check on iconic operators: Tall_Core:t > Tall_Core:b and Terminal:o > Terminal:i
        op_by_id = {op["operator_id"]: op for op in self.payload["periodic_table"]["all_42_operators"]}
        self.assertGreater(
            op_by_id["Tall_Core:t"]["axis1_op_nom"]["op_nom_lift"],
            op_by_id["Tall_Core:b"]["axis1_op_nom"]["op_nom_lift"],
        )
        self.assertGreater(
            op_by_id["Terminal:o"]["axis1_op_nom"]["op_nom_lift"],
            op_by_id["Terminal:i"]["axis1_op_nom"]["op_nom_lift"],
        )

    def test_07_plates_exist_high_res_and_non_blank(self) -> None:
        for plate in (PLATE_1, PLATE_2):
            self.assertTrue(plate.exists(), f"Missing plate: {plate}")
            self.assertGreater(plate.stat().st_size, 100_000, f"Plate too small: {plate}")
            with Image.open(plate) as im:
                w, h = im.size
                self.assertGreaterEqual(w, 2000, f"Plate width < 2000px: {plate} ({w}x{h})")
                self.assertGreaterEqual(h, 1200, f"Plate height < 1200px: {plate} ({w}x{h})")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0, f"Plate appears blank/flat: {plate}")
                # Check all 4 quadrants have meaningful visual content
                mh, mw = h // 2, w // 2
                for q_arr in (arr[:mh, :mw], arr[:mh, mw:], arr[mh:, :mw], arr[mh:, mw:]):
                    self.assertGreater(float(q_arr.std()), 10.0, f"Blank quadrant in {plate}")

    def test_08_strict_firewall_zero_forbidden_terms(self) -> None:
        patterns = _forbidden_patterns()
        targets = [SRC_PY, OUT_JSON, DOC_MD, TEST_PY]
        for path in targets:
            self.assertTrue(path.exists(), f"Missing owned file: {path}")
            txt = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                m = pat.search(txt)
                self.assertIsNone(
                    m,
                    f"Forbidden term ({label}: '{m.group(0) if m else ''}') found in {path.name}",
                )

    def test_09_markdown_report_completeness(self) -> None:
        self.assertTrue(DOC_MD.exists())
        txt = DOC_MD.read_text(encoding="utf-8")
        self.assertGreater(len(txt), 8_000)
        for token in (
            "35,816",
            "186",
            "SP7_open_left_curve",
            "0.0256",
            "p13_periodic_table_4slots.png",
            "p13_featural_operator_geometry.png",
            "Honest Null",
        ):
            self.assertIn(token, txt, f"Missing expected section/figure '{token}' in {DOC_MD.name}")


if __name__ == "__main__":
    unittest.main()
