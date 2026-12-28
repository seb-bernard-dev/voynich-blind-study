#!/usr/bin/env python3
"""Unit tests for Phase 19 Track #2 (voynich-scholar-v19).

Verifies:
  - Dynamic zero-hardcoding parity against all 28 upstream Phase 1-18 JSONs
  - Official Yale Beinecke MS 408 attribution, Facsimile ID 2002046, URL & Sébastien Bernard credit
  - Complete 10-point Blind-vs-Classical Voynich Scholarship concordance
  - Complete 18-phase detective journey ledger & exact 638-test AST progression
  - Museum-grade PIL plates (dimensions, RGB mode, contrast, visual density)
  - Markdown report completeness & zero Chamber-1 contamination
"""

from __future__ import annotations

import ast
import json
import math
import unittest
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "public_edition" / "data" / "scholarship_concordance_v19.json"
PLATE_MATRIX = ROOT / "public_edition" / "plates" / "v19_blind_vs_century_of_scholarship_matrix.png"
PLATE_TIMELINE = ROOT / "public_edition" / "plates" / "v19_the_18_phase_detective_journey_timeline.png"
MD_PATH = ROOT / "BLIND_VS_CLASSICAL_VOYNICH_SCHOLARSHIP_V19.md"

YALE_URL = (
    "https://beinecke.library.yale.edu/beinecke/collections/"
    "beinecke-cipher-voynich-manuscript"
)


def _load_json(rel_path: str) -> dict[str, Any]:
    with open(ROOT / rel_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _find_by(items: list[dict[str, Any]], key: str, value: Any) -> dict[str, Any]:
    for row in items:
        if row.get(key) == value:
            return row
    raise AssertionError(f"Item with {key}={value!r} not found")


class TestScholarshipBridgeV19(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(JSON_PATH, "r", encoding="utf-8") as fh:
            cls.data = json.load(fh)
        cls.md = MD_PATH.read_text(encoding="utf-8")

    def test_01_outputs_exist_and_no_tmp_files(self) -> None:
        for p in (JSON_PATH, PLATE_MATRIX, PLATE_TIMELINE, MD_PATH):
            self.assertTrue(p.exists(), f"Missing owned artifact: {p}")
            self.assertGreater(p.stat().st_size, 1024, f"Artifact unexpectedly small: {p}")
        tmp_files = list((ROOT / "public_edition").rglob("*.tmp*"))
        self.assertEqual(tmp_files, [], f"Leftover temp files found: {tmp_files}")

    def test_02_official_yale_beinecke_attribution_and_credit(self) -> None:
        attr = self.data["attribution"]
        self.assertIn("Voynich Manuscript", attr["manuscript_title"])
        self.assertEqual(attr["shelfmark"], "Beinecke MS 408")
        self.assertEqual(
            attr["repository"],
            "Beinecke Rare Book and Manuscript Library, Yale University",
        )
        self.assertEqual(attr["digital_facsimile_id"], "2002046")
        self.assertEqual(attr["collection_url"], YALE_URL)
        self.assertEqual(
            attr["project_direction_credit"],
            "Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation",
        )
        for token in (
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "2002046",
            YALE_URL,
            "Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation",
        ):
            self.assertIn(token, self.md, f"Missing attribution token in MD: {token}")

    def test_03_dynamic_json_parity_pillars_1_to_5(self) -> None:
        vm = self.data["verified_metrics"]

        # Pillar 1: genre_comparison & archival_dossier
        gc = _load_json("data/v6/genre_comparison.json")
        ad = _load_json("data/v7/archival_dossier.json")
        g7 = gc["scorecard_by_genre_id"]["G7"]
        m1 = _find_by(ad["regional_milieu_tournament"]["rankings"], "milieu_id", "M1")
        merlon_p = ad["evidence_classes"]["class_a_architecture"]["merlon_contour_forensics"]["perm_diff_vs_flat_rectangular_p"]
        self.assertAlmostEqual(vm["pillar_1_origin"]["genre_jaccard_pct"], round(g7["jaccard_similarity"] * 100.0, 2), places=2)
        self.assertAlmostEqual(vm["pillar_1_origin"]["milieu_jaccard_pct"], round(m1["weighted_jaccard_16"] * 100.0, 2), places=2)
        self.assertAlmostEqual(vm["pillar_1_origin"]["merlon_p"], round(merlon_p, 5), places=4)

        # Pillar 2: codicology & chronometry
        cod = _load_json("data/codicology/results.json")
        chrn = _load_json("data/chronometry/results.json")
        self.assertAlmostEqual(vm["pillar_2_production"]["drawing_first_p"], cod["stratigraphy"]["wrap_margin_test"]["wilcoxon_p_obs_lt_null"], places=12)
        self.assertAlmostEqual(vm["pillar_2_production"]["paint_wash_last_p"], cod["stratigraphy"]["crossing_test"]["wilcoxon_p_gt_zero"], places=18)
        self.assertAlmostEqual(vm["pillar_2_production"]["ltr_recto_z"], round(chrn["test1_linear_writing_vector"]["recto"]["z_shuffle"], 2), places=2)

        # Pillar 3: dialect_forensics & botanical_bridge
        df = _load_json("data/v15/dialect_forensics.json")
        bb = _load_json("data/v14/botanical_bridge.json")
        acts_245 = _find_by(df["test1_topic_decomposition"]["fdr_family_test1"], "test_id", "within_acts_6")
        k5 = _find_by(df["test3_workshop_hands"]["k_sweep_2_to_7"], "k", 5)["kmeans"]
        blue_f = _find_by(bb["test3_book_split_and_operators"]["book_vs_continuous_morphology"], "feature_id", "flower_blue_top")
        self.assertAlmostEqual(vm["pillar_3_currier_scribes"]["acts_245_excess_jsd"], acts_245["excess_jsd"], places=5)
        self.assertAlmostEqual(vm["pillar_3_currier_scribes"]["acts_245_q"], acts_245["q_value"], places=4)
        self.assertAlmostEqual(vm["pillar_3_currier_scribes"]["quire_nmi_z"], round(k5["quire_nmi_z"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_3_currier_scribes"]["blue_floral_fold"], round(blue_f["fold_q1_over_q0"], 2), places=2)

        # Pillar 4: ring57, stroke_abugida, operator_periodic, desk_chart
        r57 = _load_json("data/v11/ring57_rosetta.json")
        sa = _load_json("data/v12/stroke_abugida.json")
        op = _load_json("data/v13/operator_periodic.json")
        dc = _load_json("data/v6/desk_chart.json")
        feat_t1 = _find_by(sa["test1_featural_script_law"]["tests"], "test_id", "T1_vis_comb_vs_ctx_ppmi")
        self.assertAlmostEqual(vm["pillar_4_script_featural"]["col14_ink_mass_ratio"], round(r57["visual_alignment_k21"]["column14_compound_spotlight"]["summary"]["ink_mass_ratio_vs_median"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_4_script_featural"]["featural_mantel_r"], round(feat_t1["pearson_r"], 4), places=4)
        self.assertAlmostEqual(vm["pillar_4_script_featural"]["featural_mantel_z"], round(feat_t1["z_score"], 2), places=2)
        self.assertEqual(vm["pillar_4_script_featural"]["n_operators_periodic"], op["periodic_table"]["n_modifier_operators"])
        self.assertEqual(vm["pillar_4_script_featural"]["desk_chart_blocks"], dc["seriation_and_mdl_tournament"]["summary"]["coupled_total_rectangles"])

        # Pillar 5: digital_twin, slot_stego, hybrid_encoder
        dt = _load_json("data/v5/digital_twin.json")
        ss = _load_json("data/v11/slot_stego.json")
        he = _load_json("data/v12/hybrid_encoder.json")
        h2 = _find_by(he["tournament"]["models_ranked"], "model_id", "H2_Latin_Lullian4Axis_LineReset")
        allan = _find_by(dt["semantic_payload_1000_twins"]["metrics"], "key", "allan_factor_coherence")
        self.assertAlmostEqual(vm["pillar_5_hoax_vs_h2"]["cache_lm_excess_bits"], dt["final_bayesian_verdict"]["accounting"]["cache_lm_excess_bits_vs_rq_shuf"], places=1)
        self.assertAlmostEqual(vm["pillar_5_hoax_vs_h2"]["allan_factor_z"], round(allan["z_score"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_5_hoax_vs_h2"]["slot4d_synergy_bits"], round(ss["payload_decomposition"]["multislot_combinatorial_synergy_bits"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_5_hoax_vs_h2"]["h2_rms_z_pooled"], round(h2["rms_z_vs_raw"], 4), places=4)
        self.assertEqual(vm["pillar_5_hoax_vs_h2"]["h2_invariants_within_1sigma"], 12)

    def test_04_dynamic_json_parity_pillars_6_to_10(self) -> None:
        vm = self.data["verified_metrics"]

        # Pillar 6: ghost_folios & rosetta_concept_graph
        gf = _load_json("data/v7/ghost_folios.json")
        rcg = _load_json("data/v17/rosetta_concept_graph.json")
        b1 = _find_by(gf["boundary_permutation_proof"]["tests"], "test_id", "B1_subbook_hinge_concentration_weighted")
        l1_peel = rcg["part_b_quire8_reconstruction"]["peeling_strengthening_comparison"]["l1_token_6677"]
        self.assertEqual(vm["pillar_6_excised_quire8"]["tests_sig_fdr"], 7)
        self.assertAlmostEqual(vm["pillar_6_excised_quire8"]["hinge_weighted_z"], round(b1["z_score"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_6_excised_quire8"]["l1_dangling_z"], round(l1_peel["z_p7"], 3), places=3)

        # Pillar 7: marginalia_ink_forensics & quire8_identifiability (Part A)
        mi = _load_json("data/v17/marginalia_ink_forensics.json")
        qi = _load_json("data/v18/quire8_identifiability.json")
        a2 = _find_by(qi["part_a_quire8_key_frames"]["family_a_fdr_tests"]["tests"], "test_id", "A2_66r_in_57v_ring_inventory")
        self.assertAlmostEqual(vm["pillar_7_marginalia_ink"]["wheels_pooled_dm_joint"], round(mi["primary_sites"]["70v_73v_wheels_pooled"]["dm_joint"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_7_marginalia_ink"]["f66r_left_col_dm_joint"], round(mi["primary_sites"]["66r_left_col"]["dm_joint"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_7_marginalia_ink"]["f66r_bot_dm_joint"], round(mi["primary_sites"]["66r_bot_gloss"]["dm_joint"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_7_marginalia_ink"]["f66r_in_57v_ring_pct"], round(a2["observed"], 2), places=2)

        # Pillar 8: five_act_narrative, balneo_decoded, label_ontology, clause_syntax
        fa = _load_json("data/v5/five_act_narrative.json")
        bal = _load_json("data/v15/balneo_decoded.json")
        lo = _load_json("data/v15/label_ontology.json")
        cs = _load_json("data/v16/clause_syntax.json")
        acts = {a["act_id"]: a["metrics"] for a in fa["acts"]}
        self.assertAlmostEqual(vm["pillar_8_whole_book_unity"]["op_nom_act2"], round(acts["ACT_II"]["op_to_nom_ratio"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_8_whole_book_unity"]["op_nom_act5"], round(acts["ACT_V"]["op_to_nom_ratio"], 2), places=2)
        self.assertEqual(vm["pillar_8_whole_book_unity"]["bath_to_recipe_t1_count"], bal["statistical_families"]["family_d_act3_to_act5_supply"]["n_t1_q05"])
        self.assertAlmostEqual(vm["pillar_8_whole_book_unity"]["jar_tall_core_pct"], round(lo["family_a_act4_jar_vs_organ"]["phase7_clean_replication"]["clean_raw_jar_tc_pct"], 1), places=1)
        self.assertAlmostEqual(vm["pillar_8_whole_book_unity"]["cloze_z"], round(cs["family_b_blind_proofs"]["test_b1_masked_role_cloze"]["balanced_bayes_cloze"]["macro_f1_vs_shuffled_null"]["z_score"], 2), places=2)
        self.assertAlmostEqual(vm["pillar_8_whole_book_unity"]["blind_act_accuracy_pct"], round(cs["family_b_blind_proofs"]["test_b2_blind_visual_act"]["logreg_l2_cv"]["accuracy"] * 100.0, 2), places=2)

        # Pillar 9: sound_value_attack
        sv = _load_json("data/v18/sound_value_attack.json")
        l1_s2 = _find_by(sv["fdr_scorecard"], "attack_id", "L1_S2_ROM")
        self.assertEqual(vm["pillar_9_phonetic_collapse"]["real_dual_gate_locks"], 0)
        self.assertEqual(vm["pillar_9_phonetic_collapse"]["real_attacks_tested"], 14)
        self.assertAlmostEqual(vm["pillar_9_phonetic_collapse"]["planted_s2_exact_pct"], round(sv["planted_controls"]["planted_s2_4slot_rom"]["exact_slot_recovery"] * 100.0, 1), places=1)
        self.assertAlmostEqual(vm["pillar_9_phonetic_collapse"]["l1_s2_rom_h_slot_bits"], round(l1_s2["posterior_entropy_bits"], 4), places=4)

        # Pillar 10: reading_truth_harness & quire8_identifiability (Part B)
        rth = _load_json("data/v16/reading_truth_harness.json")
        stage4 = _find_by(qi["part_b_shannon_identifiability"]["equivocation_cascade"], "stage_id", "Stage 4")
        thresh = qi["part_b_shannon_identifiability"]["minimum_crib_thresholds"]
        self.assertEqual(vm["pillar_10_gold_standard"]["fake_false_positives"], rth["gate4_calibration"]["headline_calibration"]["fake_false_positives"])
        self.assertAlmostEqual(vm["pillar_10_gold_standard"]["harness_roc_auc"], rth["gate4_calibration"]["headline_calibration"]["roc_auc_planted_0_10_vs_100fake"], places=4)
        self.assertAlmostEqual(vm["pillar_10_gold_standard"]["internal_equivocation_drop_pct"], round(stage4["h_tok_reduction_pct"], 1), places=1)
        self.assertEqual(vm["pillar_10_gold_standard"]["k_min_optimal_50pct"], thresh["act5_50pct_lt1bit_optimal_k"])
        self.assertAlmostEqual(vm["pillar_10_gold_standard"]["quire8_168_act5_pct"], round(thresh["full_12page_quire8_168_entries_act5_lt1bit_pct"], 2), places=2)

    def test_05_ten_concordance_pillars_structure_and_completeness(self) -> None:
        pillars = self.data["ten_point_concordance"]
        self.assertEqual(len(pillars), 10)
        for idx, pil in enumerate(pillars, start=1):
            self.assertEqual(pil["pillar_num"], idx)
            self.assertEqual(pil["pillar_id"], f"P{idx:02d}")
            for field in (
                "title",
                "short_title",
                "verdict_badge",
                "epistemic_tier",
                "classical_scholarship",
                "blind_discovery",
                "headline_metric",
                "convergence_vs_advance",
            ):
                self.assertIsInstance(pil[field], str)
                self.assertGreater(len(pil[field].strip()), 2, f"Empty {field} in P{idx:02d}")
            self.assertGreater(len(pil["source_jsons"]), 0)
            for rel in pil["source_jsons"]:
                self.assertTrue((ROOT / rel).exists(), f"Source JSON missing: {rel}")

    def test_06_eighteen_phase_journey_and_638_blind_tests(self) -> None:
        journey = self.data["eighteen_phase_journey"]
        self.assertEqual(len(journey), 18)

        # Live AST count of all Phase 1-18 blind tests (excluding Chamber-2 *_v19.py..*_v22.py)
        live_blind_tests = 0
        live_blind_files = 0
        for fp in sorted((ROOT / "tests").glob("test_*.py")):
            if fp.name.endswith(("_v19.py", "_v20.py", "_v21.py", "_v22.py")):
                continue
            live_blind_files += 1
            tree = ast.parse(fp.read_text(encoding="utf-8"))
            live_blind_tests += sum(
                1
                for node in ast.walk(tree)
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
            )
        self.assertEqual(live_blind_tests, 638)
        self.assertEqual(live_blind_files, 80)

        prev_cum = 0
        for idx, ph in enumerate(journey, start=1):
            self.assertEqual(ph["phase"], idx)
            self.assertGreater(ph["tests_added"], 0)
            self.assertEqual(ph["tests_cumulative"], prev_cum + ph["tests_added"])
            prev_cum = ph["tests_cumulative"]
            self.assertGreater(len(ph["breakthrough"]), 20)
            self.assertGreater(len(ph["honest_falsification"]), 20)
        self.assertEqual(prev_cum, 638)
        self.assertEqual(self.data["verified_metrics"]["corpus"]["blind_tests_total"], 638)

    def test_07_two_chamber_integrity_and_upstream_json_registry(self) -> None:
        meta = self.data["metadata"]
        self.assertTrue(meta["zero_hardcoding_verified"])
        self.assertEqual(meta["upstream_json_count"], 28)
        self.assertEqual(len(meta["upstream_json_paths"]), 28)
        for rel in meta["upstream_json_paths"]:
            self.assertTrue((ROOT / rel).exists(), f"Missing registered upstream JSON: {rel}")
        self.assertIn("Chamber 1 (Frozen Blind Proof Vault)", self.md)
        self.assertIn("Chamber 2 (Phase 19 Public Attribution & Concordance)", self.md)

    def test_08_plate_matrix_dimensions_and_visual_quality(self) -> None:
        with Image.open(PLATE_MATRIX) as im:
            self.assertEqual(im.mode, "RGB")
            w, h = im.size
            self.assertGreaterEqual(w, 2600)
            self.assertGreaterEqual(h, 1950)
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 35.0)
            self.assertLess(float((arr.mean(axis=2) > 250).mean()), 0.50)
        rec = self.data["plates"]["scholarship_matrix"]
        self.assertEqual((rec["width"], rec["height"]), (w, h))

    def test_09_plate_timeline_dimensions_and_visual_quality(self) -> None:
        with Image.open(PLATE_TIMELINE) as im:
            self.assertEqual(im.mode, "RGB")
            w, h = im.size
            self.assertGreaterEqual(w, 2600)
            self.assertGreaterEqual(h, 1900)
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 35.0)
            self.assertLess(float((arr.mean(axis=2) > 250).mean()), 0.50)
        rec = self.data["plates"]["detective_journey_timeline"]
        self.assertEqual((rec["width"], rec["height"]), (w, h))

    def test_10_markdown_report_completeness_and_exact_metrics(self) -> None:
        for i in range(1, 11):
            self.assertIn(f"### Pillar {i:02d} —", self.md)
        for i in range(1, 19):
            self.assertIn(f"| **P{i:02d}** |", self.md)
        self.assertIn("| **P19** |", self.md)
        self.assertIn("public_edition/plates/v19_blind_vs_century_of_scholarship_matrix.png", self.md)
        self.assertIn("public_edition/plates/v19_the_18_phase_detective_journey_timeline.png", self.md)
        for key_token in (
            "638 / 638",
            "EXCESS=-0.00439",
            "RMS-z=0.4742",
            "DM=8.81",
            "DM=2.75",
            "97.1%",
            "-81.6%",
            "6.92×",
            "k_min=18",
            "0/100",
            "AUC=0.999",
        ):
            self.assertIn(key_token, self.md, f"Expected key verified token missing from MD: {key_token}")

    def test_11_json_cleanliness_no_nan_or_placeholders(self) -> None:
        def walk(obj: Any, path: str = "root") -> None:
            if isinstance(obj, float):
                self.assertFalse(math.isnan(obj), f"NaN at {path}")
                self.assertFalse(math.isinf(obj), f"Inf at {path}")
            elif isinstance(obj, str):
                self.assertNotIn("[object Object]", obj, f"JS artifact at {path}")
                self.assertNotIn("TODO", obj, f"TODO placeholder at {path}")
            elif isinstance(obj, dict):
                for k, v in obj.items():
                    walk(v, f"{path}.{k}")
            elif isinstance(obj, list):
                for i, v in enumerate(obj):
                    walk(v, f"{path}[{i}]")

        walk(self.data)

    def test_12_honest_epistemic_boundaries_preserved(self) -> None:
        p9 = _find_by(self.data["ten_point_concordance"], "pillar_id", "P09")
        p10 = _find_by(self.data["ten_point_concordance"], "pillar_id", "P10")
        self.assertIn("0/14", p9["blind_discovery"])
        self.assertIn("89.5%", p9["blind_discovery"])
        self.assertIn("Gate 5 open", p10["blind_discovery"])
        self.assertIn("Automorphism Barrier", p10["blind_discovery"])
        self.assertIn("Gate 5 external archival key honestly declared OPEN", self.md)


if __name__ == "__main__":
    unittest.main()
