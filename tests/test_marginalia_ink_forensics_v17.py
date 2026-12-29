#!/usr/bin/env python3
"""Unit verification suite for Phase 17 Track #1 — Spectral Ink & Nib Chronometry."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "src" / "marginalia_ink_forensics_v17.py"
JSON_PATH = REPO_ROOT / "data" / "v17" / "marginalia_ink_forensics.json"
PLATE_CROPS = REPO_ROOT / "data" / "v17" / "plates" / "p17_marginalia_spectral_ink_crops.png"
PLATE_SCORECARD = REPO_ROOT / "data" / "v17" / "plates" / "p17_ink_nib_chronometry_scorecard.png"
REPORT_MD = REPO_ROOT / "docs/phase_notes/MARGINALIA_INK_FORENSICS_V17.md"
TEST_SELF = Path(__file__).resolve()


def _recompute_exact_bh(p_vals: list[float]) -> list[float]:
    m = len(p_vals)
    order = np.argsort(p_vals)
    q = np.empty(m, dtype=np.float64)
    running = 1.0
    for r in range(m - 1, -1, -1):
        idx = int(order[r])
        running = min(running, min(1.0, (m / (r + 1)) * float(p_vals[idx])))
        q[idx] = running
    return [float(x) for x in q]


class TestMarginaliaInkForensicsV17(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    def test_01_outputs_exist_and_json_compact(self) -> None:
        for p in (SCRIPT_PATH, JSON_PATH, PLATE_CROPS, PLATE_SCORECARD, REPORT_MD):
            self.assertTrue(p.exists(), f"Missing required output: {p}")
        self.assertLess(JSON_PATH.stat().st_size, 1_500_000, "JSON exceeds 1.5 MB limit")
        self.assertGreater(JSON_PATH.stat().st_size, 15_000, "JSON unexpectedly small")
        self.assertGreater(REPORT_MD.stat().st_size, 3_000, "Report markdown unexpectedly small")

    def test_02_metadata_and_reproducibility_parameters(self) -> None:
        meta = self.data["metadata"]
        self.assertEqual(meta["seed"], 20261701)
        self.assertEqual(meta["n_permutations"], 10_000)
        self.assertEqual(meta["fdr_method"], "exact_benjamini_hochberg_step_up")

    def test_03_all_target_leaves_and_12_wheels_audited(self) -> None:
        ps = self.data["primary_sites"]
        expected_primary = {
            "1r_rmargin",
            "17r_top_cursive",
            "66r_left_col",
            "66r_bot_gloss",
            "70v_73v_wheels_pooled",
            "116v_coda_all",
            "116v_line1_top",
            "116v_lines2_4_mixed",
        }
        self.assertEqual(set(ps.keys()), expected_primary)
        # Verify visually corrected scan mapping (17r = S034, 1r = S004, 66r = S120, 116v = S207)
        self.assertEqual(ps["1r_rmargin"]["scan_id"], "S004")
        self.assertEqual(ps["17r_top_cursive"]["scan_id"], "S034")
        self.assertEqual(ps["66r_left_col"]["scan_id"], "S120")
        self.assertEqual(ps["66r_bot_gloss"]["scan_id"], "S120")
        self.assertEqual(ps["116v_coda_all"]["scan_id"], "S207")
        self.assertEqual(ps["116v_coda_all"]["ctrl_scan_id"], "S206")

        ws = self.data["wheel_sites"]
        self.assertEqual(len(ws), 12, "Must audit all 12 Calendar Wheel center medallions")
        expected_scans = {"S128", "S129", "S130", "S131", "S132", "S133", "S134", "S135"}
        self.assertEqual({r["scan_id"] for r in ws.values()}, expected_scans)

        # S208 audited as blank back flyleaf
        s208 = self.data["s208_flyleaf_audit"]
        self.assertEqual(s208["scan_id"], "S208")
        self.assertEqual(s208["verdict"], "[T1] BLANK_FLYLEAF_NO_INK")
        self.assertLess(s208["flat_ink_fraction"], 0.002)

    def test_04_same_hand_positive_controls_calibrated(self) -> None:
        ctrls = self.data["same_hand_controls"]
        self.assertEqual(len(ctrls), 12)
        quills = [c["quill"] for c in ctrls]
        self.assertEqual(quills.count("Q0"), 4)
        self.assertEqual(quills.count("Q1"), 4)
        self.assertEqual(quills.count("Q2"), 4)
        for c in ctrls:
            self.assertGreaterEqual(c["n_a"], 12)
            self.assertGreaterEqual(c["n_b"], 12)
            self.assertGreater(c["dm_joint"], 0.0)

        env = self.data["same_hand_envelope"]
        for axis in ("joint", "ink", "nib"):
            e = env[axis]
            self.assertEqual(e["n_controls"], 12)
            self.assertLess(e["median"], e["p95"])
            self.assertLessEqual(e["p95"], e["max"])
            self.assertGreaterEqual(e["p99"], e["max"])

    def test_05_negative_and_cross_quill_controls_separate(self) -> None:
        env = self.data["same_hand_envelope"]
        negs = self.data["negative_controls"]
        self.assertGreaterEqual(len(negs), 5)
        for nid, rec in negs.items():
            self.assertGreater(rec["dm_joint"], env["joint"]["p99"], f"{nid} failed joint negative control gate")
            self.assertGreater(rec["dm_ink"], env["ink"]["p99"], f"{nid} failed ink negative control gate")
            self.assertLess(rec["p_ink"], 0.001)
        # Modern 1967 graphite must be nearly achromatic (spec_slope < 0.12)
        g_slope = negs["NEG_GRAPHITE_1967_S209"]["target_summary"]["spec_slope_mean"]
        self.assertLess(g_slope, 0.12)

        cq = self.data["cross_quill_controls"]
        self.assertEqual(set(cq.keys()), {"Q0_vs_Q1", "Q0_vs_Q2", "Q1_vs_Q2"})
        for pair, rec in cq.items():
            self.assertGreater(rec["dm_joint"], env["joint"]["p95"], f"Cross-quill {pair} below same-hand p95")

    def test_06_exact_bh_fdr_all_three_families(self) -> None:
        # Family A (Ink, m=20)
        fa = self.data["fdr_families"]["family_a_same_leaf_ink"]["records"]
        self.assertEqual(len(fa), 20)
        q_a_ref = _recompute_exact_bh([r["p_ink"] for r in fa])
        for rec, qref in zip(fa, q_a_ref):
            self.assertLessEqual(abs(rec["bh_q_ink"] - qref), 1e-6, f"Family A BH mismatch on {rec['site_id']}")

        # Family B (Nib, m=20)
        fb = self.data["fdr_families"]["family_b_same_leaf_nib"]["records"]
        self.assertEqual(len(fb), 20)
        q_b_ref = _recompute_exact_bh([r["p_nib"] for r in fb])
        for rec, qref in zip(fb, q_b_ref):
            self.assertLessEqual(abs(rec["bh_q_nib"] - qref), 1e-6, f"Family B BH mismatch on {rec['site_id']}")

        # Family C (Cross-site consistency, m=12)
        fc_ids = self.data["fdr_families"]["family_c_cross_site_consistency"]["test_ids"]
        fc = self.data["family_c_cross_site"]
        self.assertEqual(len(fc_ids), 12)
        q_c_ink_ref = _recompute_exact_bh([fc[k]["p_ink"] for k in fc_ids])
        for k, qref in zip(fc_ids, q_c_ink_ref):
            self.assertLessEqual(abs(fc[k]["bh_q_ink"] - qref), 1e-6, f"Family C ink BH mismatch on {k}")

        nib_keys = [k for k in fc_ids if fc[k]["p_nib"] is not None]
        q_c_nib_ref = _recompute_exact_bh([fc[k]["p_nib"] for k in nib_keys])
        for k, qref in zip(nib_keys, q_c_nib_ref):
            self.assertLessEqual(abs(fc[k]["bh_q_nib"] - qref), 1e-6, f"Family C nib BH mismatch on {k}")

    def test_07_key_forensic_findings_and_verdict_integrity(self) -> None:
        ps = self.data["primary_sites"]
        # Same-leaf 66r separation: left column contemporary vs bottom gloss later
        self.assertEqual(ps["66r_left_col"]["verdict"], "[T1] CONTEMPORARY_SAME_INK_NIB")
        self.assertEqual(ps["66r_bot_gloss"]["verdict"], "[T1] LATER_NON_ORIGINAL_INK_NIB")
        self.assertLess(ps["66r_left_col"]["dm_joint"], self.data["same_hand_envelope"]["joint"]["p95"])
        self.assertGreater(ps["66r_bot_gloss"]["dm_joint"], 8.0)

        # 12 Calendar Wheels pooled + per-wheel tally
        self.assertEqual(ps["70v_73v_wheels_pooled"]["verdict"], "[T1] LATER_NON_ORIGINAL_INK_NIB")
        self.assertLess(ps["70v_73v_wheels_pooled"]["bh_q_ink"], 0.001)
        wc = self.data["wheel_verdict_counts"]
        self.assertEqual(wc["later"], 8)
        self.assertEqual(wc["contemporary"], 0)
        self.assertEqual(wc["later"] + wc["mixed"] + wc["contemporary"], 12)

        # 17r top cursive dissociated: matching warm ink (DM_ink < 1.0) vs finer nib (DM_nib > 3.0)
        self.assertEqual(ps["17r_top_cursive"]["verdict"], "[T3] INDETERMINATE_OR_MIXED")
        self.assertLess(ps["17r_top_cursive"]["dm_ink"], 1.0)
        self.assertGreater(ps["17r_top_cursive"]["dm_nib"], 3.0)

        # 116v coda lines + internal same-side split
        self.assertEqual(ps["116v_line1_top"]["verdict"], "[T1] LATER_NON_ORIGINAL_INK_NIB")
        self.assertEqual(ps["116v_lines2_4_mixed"]["verdict"], "[T1] LATER_NON_ORIGINAL_INK_NIB")
        fc = self.data["family_c_cross_site"]
        self.assertLess(fc["116v_line1_vs_lines2_4"]["bh_q_ink"], 0.001)
        self.assertLess(fc["66r_left_col_vs_bot_gloss"]["bh_q_ink"], 0.001)

    def test_08_zero_forbidden_patterns(self) -> None:
        patterns = _forbidden_patterns()
        for path in (SCRIPT_PATH, JSON_PATH, REPORT_MD, TEST_SELF):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                m = pat.search(text)
                if m is not None:
                    self.fail(f"Forbidden term {label} matched {m.group(0)!r} in {path.name}")

    def test_09_plates_museum_resolution_and_crispness(self) -> None:
        for plate_path, min_w, min_h in [
            (PLATE_CROPS, 2600, 2000),
            (PLATE_SCORECARD, 2600, 1850),
        ]:
            with Image.open(plate_path) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertGreaterEqual(im.width, min_w, f"{plate_path.name} width {im.width} < {min_w}")
                self.assertGreaterEqual(im.height, min_h, f"{plate_path.name} height {im.height} < {min_h}")
                arr = np.asarray(im, dtype=np.float32)
                self.assertGreater(float(arr.std()), 25.0, f"{plate_path.name} appears blank or washed out")
                # Verify crisp edges exist (mean abs horizontal diff > 2.5)
                grad_x = float(np.mean(np.abs(np.diff(arr.mean(axis=2), axis=1))))
                self.assertGreater(grad_x, 2.5, f"{plate_path.name} lacks sharp typography/crops")

    def test_10_verdict_rule_reproducible_across_all_20_sites(self) -> None:
        from src.marginalia_ink_forensics_v17 import assign_verdict

        env = self.data["same_hand_envelope"]
        for grp in ("primary_sites", "wheel_sites"):
            for sid, rec in self.data[grp].items():
                v_code, _ = assign_verdict(
                    rec["dm_joint"],
                    rec["dm_ink"],
                    rec["dm_nib"],
                    rec["bh_q_ink"],
                    rec["bh_q_nib"],
                    env,
                    rec["n_target_patches"],
                    rec["full_res"],
                )
                self.assertEqual(v_code, rec["verdict"], f"Verdict mismatch on {sid}")


if __name__ == "__main__":
    unittest.main()
