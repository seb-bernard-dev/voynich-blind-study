#!/usr/bin/env python3
"""Unit test suite for Phase 17 Track #2 (`concept-graph`):
Fine-Grained Conceptual Ontology of the Top-100 Rosetta Anchor Stems,
Firewalled [T3] QAP Workflow-Graph Test & Layer-1 Reconstruction of Excised Quire 8.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.test_atlas import _forbidden_patterns

SRC_FILE = REPO_ROOT / "src" / "rosetta_concept_graph_v17.py"
OUT_JSON = REPO_ROOT / "data" / "v17" / "rosetta_concept_graph.json"
PLATE_CONCEPTS = REPO_ROOT / "data" / "v17" / "plates" / "p17_top100_concept_subclusters_and_qap.png"
PLATE_QUIRE8 = REPO_ROOT / "data" / "v17" / "plates" / "p17_quire8_missing_key_reconstruction.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/ROSETTA_CONCEPT_GRAPH_AND_QUIRE8_V17.md"
REF_TRUTH_JSON = REPO_ROOT / "data" / "v16" / "reading_truth_harness.json"
TEST_FILE = Path(__file__).resolve()


def _independent_bh_fdr(p_values: list[float]) -> list[float]:
    """Independent reference implementation of Benjamini-Hochberg step-up FDR."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda kv: kv[1])
    q_sorted = [0.0] * m
    running_min = 1.0
    for rev_idx in range(m - 1, -1, -1):
        rank = rev_idx + 1
        val = indexed[rev_idx][1] * m / rank
        running_min = min(running_min, val)
        q_sorted[rev_idx] = min(1.0, max(0.0, running_min))
    out = [0.0] * m
    for pos, (orig_idx, _) in enumerate(indexed):
        out[orig_idx] = q_sorted[pos]
    return out


class TestRosettaConceptGraphV17(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        cls.rth_ref = json.loads(REF_TRUTH_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_compact_json(self) -> None:
        for p in (SRC_FILE, OUT_JSON, PLATE_CONCEPTS, PLATE_QUIRE8, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required deliverable: {p}")
            self.assertGreater(p.stat().st_size, 1_000, f"Deliverable unexpectedly small: {p}")
        self.assertLess(
            OUT_JSON.stat().st_size,
            2_000_000,
            f"rosetta_concept_graph.json exceeds 2.0 MB limit: {OUT_JSON.stat().st_size} bytes",
        )

    def test_02_clean_corpus_and_phase13_peeling_parity(self) -> None:
        meta = self.payload["metadata"]
        self.assertEqual(meta["seed"], 20261702)
        self.assertEqual(meta["n_permutations"], 10_000)
        self.assertEqual(meta["n_bootstrap_resamples"], 500)
        self.assertEqual(meta["clean_body_words"], 35_816)
        self.assertEqual(meta["flagged_star_words_excluded"], 186)
        self.assertEqual(meta["star_leak_count"], 0)
        self.assertEqual(meta["clean_isolated_labels"], 770)
        self.assertEqual(meta["overlapping_labels_excluded"], 309)
        self.assertEqual(meta["overlap_leak_count"], 0)
        self.assertEqual(meta["peeled_l1_types"], 6_677)
        self.assertEqual(meta["cross_act_stems_universe"], 983)
        self.assertEqual(meta["top_stems_analyzed"], 100)
        self.assertAlmostEqual(meta["tau_inverse_h2"], 0.55, places=6)
        self.assertAlmostEqual(meta["beta_bigram_inverse_h2"], 0.45, places=6)
        self.assertTrue(meta["exact_top50_anchor_parity"])
        self.assertTrue(meta["strict_zero_reference_firewall"])

    def test_03_exact_top100_stems_and_top50_rosetta_inclusion(self) -> None:
        pa = self.payload["part_a_concept_ontology"]
        stems100 = pa["top100_stems"]
        self.assertEqual(len(stems100), 100)
        self.assertEqual([r["rank"] for r in stems100], list(range(1, 101)))
        self.assertEqual(len({r["stem"] for r in stems100}), 100)

        # Bit-exact inclusion & rank order of all Top-50 Rosetta Anchors from Phase 16
        ref_top50 = [r["stem"] for r in self.rth_ref["gate5_rosetta_cascade"]["top50_rosetta_anchors"]]
        got_top50 = [r["stem"] for r in stems100[:50]]
        self.assertEqual(got_top50, ref_top50, "Top-50 Rosetta Anchors must match Phase 16 exactly!")
        self.assertEqual(got_top50[:5], ["eha", "ef", "uccd", "pa", "pi"])
        self.assertEqual(got_top50[8], "tha")

        # Every stem must have an exact 18D raw & z-scored fingerprint
        self.assertEqual(len(pa["feature_names_18d"]), 18)
        for r in stems100:
            self.assertEqual(len(r["fingerprint_18d_raw"]), 18)
            self.assertEqual(len(r["fingerprint_18d_z"]), 18)
            self.assertTrue(all(np.isfinite(r["fingerprint_18d_raw"])))
            self.assertTrue(all(np.isfinite(r["fingerprint_18d_z"])))

    def test_04_model_selection_k6_to_12_and_subconcept_partition(self) -> None:
        pa = self.payload["part_a_concept_ontology"]
        ms = pa["model_selection_k6_to_12"]
        self.assertEqual([r["k"] for r in ms], [6, 7, 8, 9, 10, 11, 12])
        for r in ms:
            self.assertGreater(r["ward_bootstrap_ari_mean"], 0.35)
            self.assertGreater(r["gap_statistic"], 0.50)
            self.assertEqual(sum(r["ward_cluster_sizes"]), 100)

        k_star = pa["selected_k_star"]
        self.assertIn(k_star, range(6, 13))
        clusters = pa["clusters"]
        self.assertEqual(len(clusters), k_star)
        self.assertEqual(sum(c["n_stems"] for c in clusters), 100)
        all_assigned = [s for c in clusters for s in c["stems"]]
        self.assertEqual(len(set(all_assigned)), 100)
        for c in clusters:
            self.assertEqual(len(c["z_centroid"]), 18)
            self.assertGreaterEqual(c["n_stems"], 3)

    def test_05_family_a_heldout_generalization_proof(self) -> None:
        fa = self.payload["part_a_concept_ontology"]["family_a_heldout_generalization"]
        self.assertEqual(fa["n_permutations"], 10_000)
        self.assertGreaterEqual(fa["n_significant_bh_001"], 5)
        by_id = {t["test_id"]: t for t in fa["tests"]}
        self.assertGreaterEqual(by_id["A1_heldout_folio_act6_ll_log1p"]["z_score"], 5.0)
        self.assertLess(by_id["A1_heldout_folio_act6_ll_log1p"]["bh_q"], 0.001)
        self.assertGreaterEqual(by_id["A3_heldout_right_syntax_role_ll"]["z_score"], 4.0)
        self.assertLess(by_id["A3_heldout_right_syntax_role_ll"]["bh_q"], 0.001)
        self.assertGreaterEqual(by_id["A4_heldout_clause_pos_bos_eos_ll"]["z_score"], 3.5)
        self.assertLess(by_id["A4_heldout_clause_pos_bos_eos_ll"]["bh_q"], 0.001)

    def test_06_within_clause_ppmi_and_firewalled_qap_t3(self) -> None:
        pa = self.payload["part_a_concept_ontology"]
        k_star = pa["selected_k_star"]
        ppmi = np.asarray(pa["within_clause_ppmi_matrix"], dtype=np.float64)
        self.assertEqual(ppmi.shape, (k_star, k_star))
        self.assertTrue(np.allclose(ppmi, ppmi.T, atol=1e-6), "PPMI matrix must be symmetric")
        self.assertTrue(np.allclose(np.diag(ppmi), 0.0), "PPMI diagonal must be zero")
        self.assertGreater(float(ppmi.max()), 0.50)

        fb = pa["family_b_firewalled_qap_t3"]
        self.assertEqual(fb["epistemic_firewall_tier"], "[T3]")
        self.assertEqual(fb["n_permutations"], 10_000)
        self.assertEqual(len(fb["cluster_to_domain_hungarian"]), k_star)
        self.assertGreaterEqual(len(fb["tests"]), 5)
        for t in fb["tests"]:
            self.assertTrue(-1.0 <= t["mantel_r"] <= 1.0)
            self.assertTrue(0.0 < t["p_value"] <= 1.0)
            self.assertTrue(0.0 < t["bh_q"] <= 1.0)

    def test_07_quire8_l1_orphan_peeling_proof_and_bridge_capture(self) -> None:
        pb = self.payload["part_b_quire8_reconstruction"]
        pc = pb["peeling_strengthening_comparison"]
        self.assertTrue(pc["survives_and_strengthens_after_peeling"])
        self.assertGreater(pc["l1_token_6677"]["z_p7"], pc["raw_clean"]["z_p7"])
        self.assertGreater(pc["l1_token_6677"]["z_p7"], 4.5)
        self.assertEqual(pc["l1_token_6677"]["f66_rank_p7_of_78"], 1)
        self.assertEqual(pc["l1_skeleton"]["f66_rank_sym_of_78"], 1)
        self.assertEqual(pc["l1_skeleton"]["f58_rank_sym_of_78"], 2)
        self.assertGreater(pc["l1_token_6677"]["ols_resid_z"], 3.0)

        fc = pb["family_c_quire8_tests"]
        self.assertEqual(fc["n_permutations"], 10_000)
        self.assertGreaterEqual(fc["n_significant_bh_005"], 8)
        by_c = {t["test_id"]: t for t in fc["tests"]}
        self.assertLess(by_c["C1_l1_token_orphan_hub_f58_f66"]["bh_q"], 0.005)
        self.assertLess(by_c["C3_l1_skel_orphan_hub_f58_f66"]["bh_q"], 0.001)
        self.assertLess(by_c["C4_l1_token_wordcount_controlled_resid"]["bh_q"], 0.01)
        self.assertLess(by_c["C6_bridge_coverage_act1_act5"]["bh_q"], 0.001)
        self.assertLess(by_c["C7_bridge_coverage_act1_act3"]["bh_q"], 0.001)
        self.assertLess(by_c["C9_hub_astral_timing_enrichment"]["bh_q"], 0.05)

        # Verify Top-18 Dangling L1 Anchors & G01-G21 glyph sprites + 116-folio codex spine
        top18 = pb["top18_dangling_l1_anchors"]
        self.assertEqual(len(top18), 18)
        self.assertEqual(top18[0]["l1_token"], "fem")
        self.assertTrue(top18[0]["on_both_hubs"])
        for row in top18:
            self.assertGreater(len(row["sprite_gids"]), 0)
            self.assertTrue(all(g.startswith("G") for g in row["sprite_gids"]))
        self.assertEqual(len(pb["codex_spine_116_l1_profile"]), 116)

    def test_08_exact_bh_fdr_recomputation_all_families(self) -> None:
        fams = self.payload["fdr_families"]
        self.assertGreaterEqual(len(fams), 4)
        for fam in fams:
            recomp = _independent_bh_fdr(fam["p_values"])
            self.assertEqual(len(recomp), len(fam["q_values"]))
            max_diff = max(abs(a - b) for a, b in zip(recomp, fam["q_values"]))
            self.assertLessEqual(
                max_diff,
                1e-6,
                f"BH FDR mismatch in {fam['family_id']}: max_diff={max_diff}",
            )

    def test_09_zero_forbidden_patterns(self) -> None:
        pats = _forbidden_patterns()
        for fpath in (SRC_FILE, OUT_JSON, REPORT_MD, TEST_FILE):
            txt = fpath.read_text(encoding="utf-8")
            hits = []
            for label, pat in pats:
                m = pat.search(txt)
                if m:
                    hits.append((label, m.group(0)))
            self.assertEqual(hits, [], f"Forbidden external patterns found in {fpath.name}: {hits}")

    def test_10_museum_plates_crisp_and_nonblank(self) -> None:
        for p, min_w, min_h in [
            (PLATE_CONCEPTS, 2600, 1950),
            (PLATE_QUIRE8, 2600, 1850),
        ]:
            im = Image.open(p)
            self.assertEqual(im.mode, "RGB", f"Plate {p.name} must be RGB")
            self.assertGreaterEqual(im.size[0], min_w, f"Plate {p.name} width {im.size[0]} < {min_w}")
            self.assertGreaterEqual(im.size[1], min_h, f"Plate {p.name} height {im.size[1]} < {min_h}")
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 15.0, f"Plate {p.name} appears blank or washed out")


if __name__ == "__main__":
    unittest.main()
