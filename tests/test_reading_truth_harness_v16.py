#!/usr/bin/env python3
"""Unit test suite for Phase 16 Track #3 (`truth-harness`):
Pre-Registered 5-Gate Anti-Pareidolia Reading Verification Harness.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.test_atlas import _forbidden_patterns

SRC_FILE = REPO_ROOT / "src" / "reading_truth_harness_v16.py"
OUT_JSON = REPO_ROOT / "data" / "v16" / "reading_truth_harness.json"
PLATE_ROC = REPO_ROOT / "data" / "v16" / "plates" / "p16_truth_harness_roc_and_fake_key_rejection.png"
PLATE_ROSETTA = REPO_ROOT / "data" / "v16" / "plates" / "p16_top50_rosetta_anchor_stems.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/READING_VERIFICATION_PROTOCOL_V16.md"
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


class TestReadingTruthHarnessV16(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_compact_json(self) -> None:
        for p in (SRC_FILE, OUT_JSON, PLATE_ROC, PLATE_ROSETTA, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required deliverable: {p}")
            self.assertGreater(p.stat().st_size, 500, f"Deliverable unexpectedly small: {p}")
        self.assertLess(
            OUT_JSON.stat().st_size,
            2_000_000,
            f"reading_truth_harness.json exceeds 2.0 MB limit: {OUT_JSON.stat().st_size} bytes",
        )

    def test_02_clean_corpus_parity_and_disjoint_60_40_split(self) -> None:
        meta = self.payload["metadata"]
        self.assertEqual(meta["seed"], 20261603)
        self.assertEqual(meta["clean_body_words"], 35_816)
        self.assertEqual(meta["flagged_star_words_excluded"], 186)
        self.assertEqual(meta["star_leak_count"], 0)
        self.assertEqual(meta["clean_isolated_labels"], 770)
        self.assertEqual(meta["overlapping_labels_excluded"], 309)
        self.assertEqual(meta["overlap_leak_count"], 0)
        self.assertEqual(meta["n_scans"], 205)
        self.assertEqual(meta["clean_act5_recipes"], 324)
        self.assertEqual(meta["cross_act_stems_universe"], 983)
        self.assertAlmostEqual(meta["tau_inverse_h2"], 0.55, places=6)
        self.assertAlmostEqual(meta["beta_bigram_inverse_h2"], 0.45, places=6)

        sp = self.payload["split_60_40"]
        tr_set = set(sp["train_scan_ids"])
        te_set = set(sp["test_scan_ids"])
        self.assertEqual(len(tr_set & te_set), 0, "60/40 train/test folio split leaked scans!")
        self.assertEqual(len(tr_set) + len(te_set), 205)
        self.assertEqual(sp["n_train_tokens"] + sp["n_test_tokens"], 35_816)

    def test_03_zero_false_positives_on_100_fake_keys(self) -> None:
        calib = self.payload["gate4_calibration"]
        hc = calib["headline_calibration"]
        fakes = calib["fake_100_records"]
        self.assertEqual(len(fakes), 100)
        self.assertEqual(hc["n_fake_keys_tested"], 100)
        self.assertEqual(hc["n_fake_random"], 80)
        self.assertEqual(hc["n_fake_adversarial_act1_overfit"], 20)
        self.assertEqual(hc["fake_false_positives"], 0, "Fake-key false positive rate MUST be 0/100!")
        self.assertEqual(hc["fake_false_positive_rate_pct"], 0.0)
        self.assertEqual(hc["fake_specificity_pct"], 100.0)
        self.assertEqual(sum(1 for r in fakes if r["passed_all_3_gates"]), 0)

    def test_04_planted_ground_truth_100pct_recovery_and_decay(self) -> None:
        calib = self.payload["gate4_calibration"]
        hc = calib["headline_calibration"]
        planted = calib["planted_20_records"]
        self.assertEqual(len(planted), 20)
        self.assertEqual(hc["planted_0pct_recall_pct"], 100.0)
        self.assertEqual(hc["planted_10pct_recall_pct"], 100.0)
        self.assertEqual(hc["planted_0_to_10pct_recall_pct"], 100.0)
        self.assertGreaterEqual(hc["roc_auc_planted_0_10_vs_100fake"], 0.99)

        curve = {row["noise_pct"]: row for row in calib["noise_calibration_curve"]}
        self.assertEqual(curve[0]["recall_pct"], 100.0)
        self.assertEqual(curve[10]["recall_pct"], 100.0)
        self.assertLess(curve[50]["recall_pct"], curve[0]["recall_pct"])
        self.assertEqual(curve[50]["recall_pct"], 0.0)

    def test_05_self_audit_our_structural_key_and_honesty(self) -> None:
        ours = self.payload["gate4_calibration"]["our_structural_self_audit"]
        morph = self.payload["gate4_calibration"]["our_morph_only_ablation"]
        self.assertTrue(ours["passed_all_3_gates"], "OUR_L1_STRUCTURAL_KEY must pass Gates 1-3")
        self.assertGreaterEqual(ours["gate1"]["z"], 3.5)
        self.assertLess(ours["gate1"]["q_suite_bh"], 0.01)
        self.assertGreaterEqual(ours["gate2"]["z"], 4.0)
        self.assertLess(ours["gate2"]["q_suite_bh"], 0.001)
        self.assertGreaterEqual(ours["gate3"]["z"], 3.5)
        self.assertLess(ours["gate3"]["q_suite_bh"], 0.01)
        self.assertEqual(ours["external_lexical_lock"], "OPEN_EXTERNAL_KEY_REQUIRED")
        self.assertTrue(morph["gate1"]["passed"])
        self.assertTrue(morph["gate2"]["passed"])

    def test_06_exact_bh_fdr_recomputation(self) -> None:
        fams = self.payload["fdr_families"]
        self.assertGreaterEqual(len(fams), 6)
        fam_by_id = {f["family_id"]: f for f in fams}
        for fam in fams:
            recomputed = _independent_bh_fdr(fam["p_values"])
            self.assertEqual(len(recomputed), len(fam["q_values"]))
            max_diff = max(abs(a - b) for a, b in zip(recomputed, fam["q_values"]))
            self.assertLessEqual(
                max_diff,
                1e-6,
                f"BH FDR mismatch in {fam['family_id']}: max_diff={max_diff}",
            )

        # Cross-check individual key records against the 122-key family q-values
        q1_map = dict(zip(fam_by_id["gate1_cross_act_coherence_122keys"]["test_ids"], fam_by_id["gate1_cross_act_coherence_122keys"]["q_values"]))
        q2_map = dict(zip(fam_by_id["gate2_heldout_60_40_generalization_122keys"]["test_ids"], fam_by_id["gate2_heldout_60_40_generalization_122keys"]["q_values"]))
        q3_map = dict(zip(fam_by_id["gate3_blind_visual_grounding_122keys"]["test_ids"], fam_by_id["gate3_blind_visual_grounding_122keys"]["q_values"]))
        for rec in self.payload["gate4_calibration"]["fake_100_records"] + self.payload["gate4_calibration"]["planted_20_records"]:
            kid = rec["key_id"]
            self.assertAlmostEqual(rec["g1_q"], q1_map[kid], delta=1e-6)
            self.assertAlmostEqual(rec["g2_q"], q2_map[kid], delta=1e-6)
            self.assertAlmostEqual(rec["g3_q"], q3_map[kid], delta=1e-6)

    def test_07_gate5_top50_rosetta_anchors_and_cascade(self) -> None:
        g5 = self.payload["gate5_rosetta_cascade"]
        self.assertEqual(g5["total_cross_act_stems_ranked"], 983)
        top50 = g5["top50_rosetta_anchors"]
        self.assertEqual(len(top50), 50)
        ranks = [r["rank"] for r in top50]
        self.assertEqual(ranks, list(range(1, 51)))
        for r in top50:
            self.assertGreater(len(r["sprite_gids"]), 0)
            self.assertTrue(all(g.startswith("G") for g in r["sprite_gids"]))
            self.assertIn(r["n_acts"], (4, 5))
            self.assertGreater(r["total_clean_tokens"], 0)
            self.assertGreaterEqual(r["act5_recipe_count"], 1)

        casc = {row["k"]: row for row in g5["cascade_curve_leverage"]}
        for k in (5, 10, 15, 25, 50, 100, 983):
            self.assertIn(k, casc)
        # Monotonicity check
        ks_sorted = sorted(casc.keys())
        for i in range(1, len(ks_sorted)):
            self.assertGreaterEqual(
                casc[ks_sorted[i]]["codex_words_exact_stem"],
                casc[ks_sorted[i - 1]]["codex_words_exact_stem"],
            )
            self.assertGreaterEqual(
                casc[ks_sorted[i]]["act5_recipes_ge1"],
                casc[ks_sorted[i - 1]]["act5_recipes_ge1"],
            )
        self.assertGreaterEqual(casc[50]["codex_words_exact_pct"], 20.0)
        self.assertGreaterEqual(casc[50]["act5_recipes_ge1_pct"], 95.0)

    def test_08_cli_test_key_end_to_end(self) -> None:
        # Build a small random fake key from Top-50 Rosetta stems and verify CLI rejects it cleanly
        top50_stems = [r["l1_form"] for r in self.payload["gate5_rosetta_cascade"]["top50_rosetta_anchors"]]
        cats = ["CAT_PLANT", "CAT_VESSEL", "CAT_THERMAL", "CAT_ACTION", "CAT_WHEEL", "CAT_MOD"]
        rng = np.random.default_rng(777)
        fake_map = {st: cats[int(rng.integers(0, len(cats)))] for st in top50_stems}

        with tempfile.TemporaryDirectory() as td:
            key_path = Path(td) / "temp_fake_candidate.json"
            key_path.write_text(json.dumps(fake_map), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SRC_FILE), "--test-key", str(key_path), "--n-perm", "500"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, f"CLI --test-key failed: {proc.stderr}")
            res = json.loads(proc.stdout)
            self.assertFalse(res["passed_gates_1_to_3"], "Random fake CLI key should NOT pass Gates 1-3!")
            self.assertEqual(res["verdict"], "REJECTED_FAILED_PRE_REGISTERED_GATES")
            self.assertIn("gate1", res)
            self.assertIn("gate2", res)
            self.assertIn("gate3", res)
            self.assertGreaterEqual(res["coverage"]["mapped_l1_types"], 30)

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
            (PLATE_ROC, 2500, 1800),
            (PLATE_ROSETTA, 2500, 2100),
        ]:
            im = Image.open(p)
            self.assertEqual(im.mode, "RGB", f"Plate {p.name} must be RGB")
            self.assertGreaterEqual(im.size[0], min_w, f"Plate {p.name} width {im.size[0]} < {min_w}")
            self.assertGreaterEqual(im.size[1], min_h, f"Plate {p.name} height {im.size[1]} < {min_h}")
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 15.0, f"Plate {p.name} appears blank or washed out")


if __name__ == "__main__":
    unittest.main()
