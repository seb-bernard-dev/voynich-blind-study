#!/usr/bin/env python3
"""Unit test suite for Phase 15 Track #1 (`balneo-decoder`):
Act III Hydraulic Baths (75r-84v, S136-S155) & 85r-86v Switchboard (S156-S159).
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from tests.test_atlas import _forbidden_patterns

ROOT = Path(__file__).resolve().parents[1]
SRC_PY = ROOT / "src" / "balneo_decoder_v15.py"
OUT_JSON = ROOT / "data" / "v15" / "balneo_decoded.json"
PLATE_MATRIX = ROOT / "data" / "v15" / "plates" / "p15_balneo_scene_to_layer1_matrix.png"
PLATE_SAMPLES = ROOT / "data" / "v15" / "plates" / "p15_balneo_sample_decoded_pages.png"
REPORT_MD = ROOT / "docs/phase_notes/ACT_III_BALNEOLOGY_DECODED_V15.md"
IH2_JSON = ROOT / "data" / "v13" / "inverse_h2.json"
TEST_PY = Path(__file__).resolve()


def _recompute_bh_fdr(p_vals: list[float]) -> list[float]:
    m = len(p_vals)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_vals), key=lambda kv: kv[1])
    q_sorted = [0.0] * m
    rmin = 1.0
    for rev_i in range(m - 1, -1, -1):
        rank = rev_i + 1
        val = indexed[rev_i][1] * m / rank
        if val < rmin:
            rmin = val
        q_sorted[rev_i] = min(1.0, max(0.0, rmin))
    out = [0.0] * m
    for pos, (orig_i, _) in enumerate(indexed):
        out[orig_i] = q_sorted[pos]
    return out


class TestBalneoDecoderV15(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing output JSON: {OUT_JSON}"
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_all_24_scans_and_compact_json(self) -> None:
        size_bytes = OUT_JSON.stat().st_size
        self.assertLess(size_bytes, 2_500_000, f"JSON too large: {size_bytes} bytes")
        folios = self.data["folios"]
        self.assertEqual(len(folios), 24, "Expected 20 Act III Baths + 4 Switchboard scans")
        sids = [f["scan_id"] for f in folios]
        expected = [f"S{i:03d}" for i in range(136, 160)]
        self.assertEqual(sids, expected)

        baths = [f for f in folios if f["section"] == "Act_III_Baths"]
        sb = [f for f in folios if f["section"] == "Switchboard_85_86"]
        self.assertEqual(len(baths), 20)
        self.assertEqual(len(sb), 4)
        self.assertTrue(all(f["hand"] == "Q1" for f in baths), "All 20 Act III Bath folios must be Q1")
        self.assertEqual(self.data["global_summary"]["n_act3_baths_words"], 6229)
        self.assertEqual(self.data["global_summary"]["n_switchboard_words"], 1394)
        self.assertEqual(self.data["global_summary"]["n_total_decoded_words"], 7623)

    def test_02_zero_px_visual_text_leakage(self) -> None:
        self.assertEqual(
            self.data["metadata"]["decontamination_and_parity"]["max_visual_text_leakage_px"],
            0,
        )
        req_keys = (
            "green_pool_frac",
            "blue_pool_frac",
            "ochre_vessel_frac",
            "pool_chroma_ratio",
            "upper_vs_lower_wash_balance",
            "conduit_ink_density",
            "n_clean_labels",
            "folio_order_idx",
            "text_leakage_px",
        )
        for f in self.data["folios"]:
            vf = f["visual_features"]
            self.assertEqual(vf["text_leakage_px"], 0, f"Text leakage on {f['scan_id']}")
            for k in req_keys:
                self.assertIn(k, vf, f"Missing visual key {k} on {f['scan_id']}")
                self.assertTrue(np.isfinite(float(vf[k])), f"Non-finite {k} on {f['scan_id']}")
            self.assertGreaterEqual(vf["green_pool_frac"], 0.0)
            self.assertLessEqual(vf["green_pool_frac"], 1.0)
            self.assertGreaterEqual(vf["blue_pool_frac"], 0.0)
            self.assertLessEqual(vf["blue_pool_frac"], 1.0)
            self.assertGreaterEqual(vf["pool_chroma_ratio"], 0.0)
            self.assertLessEqual(vf["pool_chroma_ratio"], 1.0)
            self.assertGreaterEqual(vf["upper_vs_lower_wash_balance"], -1.0)
            self.assertLessEqual(vf["upper_vs_lower_wash_balance"], 1.0)

    def test_03_exact_inverse_h2_and_corpus_parity(self) -> None:
        dec_meta = self.data["metadata"]["decontamination_and_parity"]
        self.assertEqual(dec_meta["clean_corpus_words"], 35816)
        self.assertEqual(dec_meta["excluded_act5_star_words"], 186)
        self.assertEqual(dec_meta["clean_isolated_labels_codex"], 770)
        self.assertAlmostEqual(dec_meta["inverse_h2_tau_star"], 0.55, places=6)
        self.assertEqual(dec_meta["n_periodic_operators"], 42)
        self.assertEqual(dec_meta["n_cross_act_stems"], 983)
        self.assertEqual(dec_meta["n_act5_recipes"], 324)

        ih2_ref = json.loads(IH2_JSON.read_text(encoding="utf-8"))
        self.assertEqual(
            dec_meta["inverse_h2_action_counts_codex"],
            ih2_ref["inverse_h2_model"]["action_counts"],
            "Inverse-H2 action counts diverged from Phase 13 reference!",
        )

    def test_04_exact_bh_fdr_recomputation_all_families(self) -> None:
        sf = self.data["statistical_families"]
        self.assertEqual(sf["seed"], 20261501)
        self.assertEqual(sf["n_permutations"], 10000)

        fam_keys = (
            "family_a_scene_to_layer1",
            "family_a2_scene_regimes",
            "family_b_paragraph_flow",
            "family_c_quire13_switchboard_break",
            "family_d_act3_to_act5_supply",
        )
        for fk in fam_keys:
            rows = sf[fk]["tests"]
            self.assertGreater(len(rows), 0, f"Empty family {fk}")
            p_vals = [float(r["p_value"]) for r in rows]
            q_ref = _recompute_bh_fdr(p_vals)
            for r, qr in zip(rows, q_ref):
                self.assertLessEqual(
                    abs(float(r["q_value"]) - qr),
                    1e-6,
                    f"BH FDR mismatch in {fk}: stored={r['q_value']} vs recomputed={qr}",
                )
                exp_tier = "[T1]" if r["q_value"] < 0.05 else ("[T2]" if r["p_value"] < 0.05 else "[T3]")
                self.assertEqual(r["tier"], exp_tier, f"Tier mismatch in {fk}: {r}")

    def test_05_family_a_within_q1_integrity(self) -> None:
        fa = self.data["statistical_families"]["family_a_scene_to_layer1"]
        self.assertEqual(fa["n_folios"], 20)
        self.assertEqual(fa["n_tests"], 48)
        self.assertEqual(fa["n_t1_q05"] + fa["n_t2_p05"] + fa["n_t3_null"], 48)
        fa2 = self.data["statistical_families"]["family_a2_scene_regimes"]
        self.assertEqual(fa2["n_tests"], 8)
        self.assertEqual(sum(fa2["regime_counts"].values()), 20)

    def test_06_family_b_paragraph_flow_verified(self) -> None:
        fb = self.data["statistical_families"]["family_b_paragraph_flow"]
        self.assertEqual(fb["n_tests"], 16)
        self.assertGreaterEqual(fb["n_t1_q05"], 6, "Expected strong [T1] paragraph/within-line flow structure")
        by_id = {r["test_id"]: r for r in fb["tests"]}
        self.assertEqual(by_id["B01_W1_peel"]["tier"], "[T1]")
        self.assertGreater(by_id["B01_W1_peel"]["diff_a_minus_b"], 0.10)
        self.assertEqual(by_id["B11_Med_op"]["tier"], "[T1]")
        self.assertGreater(by_id["B11_Med_op"]["diff_a_minus_b"], 0.12)

    def test_07_family_c_quire13_break_and_q1_control(self) -> None:
        fc = self.data["statistical_families"]["family_c_quire13_switchboard_break"]
        self.assertEqual(fc["n_tests"], 20)
        self.assertGreaterEqual(fc["n_t1_q05"], 18)
        self.assertGreaterEqual(fc["n_q1_controlled_t1_q05"], 5, "Q1-controlled S156 break must be [T1]")
        self.assertEqual(len(fc["all_42_operator_shifts"]), 42)
        ref_pk = fc["phase13_quire_break_ref"]
        self.assertIsNotNone(ref_pk)
        self.assertAlmostEqual(float(ref_pk["z_score"]), 5.7438, places=2)

    def test_08_family_d_act3_to_act5_supply_map(self) -> None:
        fd = self.data["statistical_families"]["family_d_act3_to_act5_supply"]
        self.assertEqual(fd["n_tests"], 28)
        self.assertGreaterEqual(fd["n_t1_q05"], 24)
        self.assertGreaterEqual(fd["n_bath_folios_peaking_on_bath_thermal"], 15)
        ps = fd["pooled_archetype_summary"]
        self.assertGreater(ps["Bath-Conduit Thermal Decoction"]["baths_to_sb_cos_ratio"], 1.8)
        s159_rec = next(f for f in self.data["folios"] if f["scan_id"] == "S159")
        self.assertEqual(s159_rec["top_act5_archetype"], "Astral-Timed Procedure")

    def test_09_zero_forbidden_patterns(self) -> None:
        patterns = _forbidden_patterns()
        targets = (SRC_PY, OUT_JSON, REPORT_MD, TEST_PY)
        hits: list[str] = []
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                for m in pat.finditer(txt):
                    hits.append(f"{path.name}:{label}:{m.group(0)}")
        self.assertEqual(hits, [], f"Forbidden external-reference patterns found: {hits[:10]}")

    def test_10_plates_exist_dimensions_and_non_blank(self) -> None:
        for p, min_w, min_h in (
            (PLATE_MATRIX, 2400, 1700),
            (PLATE_SAMPLES, 2400, 2200),
        ):
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 150_000, f"Plate file unexpectedly small: {p}")
            with Image.open(p) as im:
                w, h = im.size
                self.assertGreaterEqual(w, min_w, f"{p.name} width {w} < {min_w}")
                self.assertGreaterEqual(h, min_h, f"{p.name} height {h} < {min_h}")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(arr.std()), 25.0, f"{p.name} appears blank/flat")

    def test_11_report_completeness(self) -> None:
        self.assertTrue(REPORT_MD.exists(), f"Missing report: {REPORT_MD}")
        txt = REPORT_MD.read_text(encoding="utf-8")
        self.assertGreater(len(txt), 40_000, "Report seems unexpectedly short for full 24-scan decoding")
        for i in range(136, 160):
            self.assertIn(f"S{i:03d}", txt, f"Missing scan S{i:03d} in report")
        for needle in (
            "Family A",
            "Family B",
            "Family C",
            "Family D",
            "p15_balneo_scene_to_layer1_matrix.png",
            "p15_balneo_sample_decoded_pages.png",
            "Layer-1 Peeled",
            "Structural Gloss",
        ):
            self.assertIn(needle, txt, f"Missing expected section/reference '{needle}' in report")


if __name__ == "__main__":
    unittest.main()
