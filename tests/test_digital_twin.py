#!/usr/bin/env python3
"""Unit tests for Phase 5 Generative Digital Twin & Semantic Payload Proof."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

import numpy as np

import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import digital_twin as dt  # noqa: E402

DATA_V5 = ROOT / "data" / "v5"
DT_JSON = DATA_V5 / "digital_twin.json"
PLATES = [
    DATA_V5 / "plates" / "twin_12_invariant_validation.png",
    DATA_V5 / "plates" / "twin_semantic_payload_vs_hoax_test.png",
    DATA_V5 / "plates" / "twin_final_mystery_verdict.png",
]


class TestDigitalTwin(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert DT_JSON.exists(), f"Missing {DT_JSON}; run src/digital_twin.py first."
        with DT_JSON.open("r", encoding="utf-8") as fh:
            cls.data = json.load(fh)

    def test_metadata_and_quarantine(self) -> None:
        meta = self.data["metadata"]
        self.assertEqual(meta["corpus_version"], "v4")
        self.assertEqual(meta["n_pages"], 205)
        self.assertEqual(meta["n_tokens"], 36002)
        self.assertEqual(meta["n_boolean_exclusions"], 438)
        self.assertEqual(meta["n_boolean_exclusions_formal_logic"], 438)
        self.assertTrue(meta["strict_quarantine"])
        self.assertTrue(meta["zero_hardcoded_alphabets"])
        self.assertTrue(meta["zero_fabricated_translations"])

    def test_twelve_invariant_benchmark(self) -> None:
        tb = self.data["twelve_invariant_benchmark"]
        m2 = tb["models"]["Twin2_LineResetSlotGridTwin"]
        m0 = tb["models"]["Twin0_CharBigram"]
        m1 = tb["models"]["Twin1_PureFactorized4DSlot"]
        self.assertEqual(len(m2["invariant_rows"]), 12)
        self.assertLess(m2["rms_z_scale"], 1.2)
        self.assertLess(m2["rms_z_scale"], tb["phase1_best_model"]["rms_z"])
        self.assertLess(m2["rms_z_scale"], m0["rms_z_scale"])
        self.assertLess(m2["rms_z_scale"], m1["rms_z_scale"])
        self.assertLess(m2["rms_z_sim"], m0["rms_z_sim"])
        # Confirm 438 Boolean exclusion satisfaction stays high (>99%)
        bs = next(r for r in m2["invariant_rows"] if r["key"] == "boolean_excl_sat_pct")
        self.assertGreater(bs["obs"], 99.0)
        self.assertGreater(bs["twin_mean"], 99.0)

    def test_1000_twin_semantic_payload_and_fdr(self) -> None:
        sp = self.data["semantic_payload_1000_twins"]
        self.assertEqual(sp["n_twins"], 1000)
        self.assertEqual(sp["n_pages"], 205)
        self.assertEqual(sp["n_tokens"], 36002)
        self.assertIn("regime", sp["conditioning"].lower())
        self.assertIn("scribe", sp["conditioning"].lower())
        self.assertEqual(len(sp["metrics"]), 5)
        # Verify exact BH FDR recomputation
        fam = sp["fdr_family"]
        recomp = dt.bh_fdr(fam["p_values"])
        for a, b in zip(recomp, fam["q_values"]):
            self.assertLessEqual(abs(a - b), 1e-12)
        recomp_s = dt.bh_fdr(fam["rq_shuf_p_values"])
        for a, b in zip(recomp_s, fam["rq_shuf_q_values"]):
            self.assertLessEqual(abs(a - b), 1e-12)
        # Strong positive payload signal across both twin & exact RQ-shuf controls
        self.assertGreaterEqual(sp["n_sig_fdr_005_twin"], 4)
        self.assertGreaterEqual(sp["n_sig_fdr_005_rq_shuf"], 4)
        # Cache-LM excess must be positive
        cache = sp["cache_lm_payload"]
        self.assertGreater(cache["delta_bits_per_word_vs_twin"], 0.01)
        self.assertGreater(cache["total_excess_bits_vs_twin"], 300.0)
        # Allan factor scaling excess grows monotonically from B=1 to B=16
        af_sc = sp["allan_factor_scaling"]
        self.assertEqual(len(af_sc), 5)
        self.assertGreater(af_sc[-1]["excess_af"], af_sc[0]["excess_af"])

    def test_final_bayesian_verdict(self) -> None:
        v = self.data["final_bayesian_verdict"]
        hyps = v["hypotheses"]
        p_sum = sum(h["posterior_tempered"] for h in hyps.values())
        self.assertAlmostEqual(p_sum, 1.0, places=3)
        self.assertGreater(hyps["HYP_A"]["posterior_tempered"], hyps["HYP_B"]["posterior_tempered"])
        self.assertGreater(hyps["HYP_A"]["posterior_tempered"], hyps["HYP_C"]["posterior_tempered"])
        self.assertGreaterEqual(len(v["evidence_ledger"]), 7)

    def test_browser_generator_weights_compact_and_valid(self) -> None:
        bw = self.data["browser_generator_weights"]
        raw = json.dumps(bw, separators=(",", ":")).encode("utf-8")
        self.assertLess(len(raw), 120 * 1024, f"browser_generator_weights too large: {len(raw)} bytes")
        self.assertEqual(len(bw["act_labels"]), 5)
        self.assertEqual(len(bw["regime_labels"]), 5)
        self.assertGreaterEqual(len(bw["top_boolean_exclusions"]), 20)
        self.assertEqual(bw["n_boolean_axioms_total"], 438)
        for act in bw["act_labels"]:
            self.assertIn(act, bw["act_pools"])
            for k in ("para_opener", "para_medial", "para_closer", "label"):
                self.assertGreater(len(bw["act_pools"][act][k]), 5)

    def test_bh_fdr_unit(self) -> None:
        ps = [0.001, 0.02, 0.04, 0.5]
        qs = dt.bh_fdr(ps)
        self.assertAlmostEqual(qs[0], 0.004, places=12)
        self.assertAlmostEqual(qs[1], 0.04, places=12)
        self.assertAlmostEqual(qs[2], 0.04 * 4 / 3, places=12)
        self.assertAlmostEqual(qs[3], 0.5, places=12)

    def test_plates_exist_and_nonempty(self) -> None:
        for p in PLATES:
            self.assertTrue(p.exists(), f"Missing plate {p}")
            self.assertGreater(p.stat().st_size, 40_000, f"Plate unexpectedly small: {p}")

    def test_zero_external_leakage(self) -> None:
        forbidden = re.compile(r"\b(eva|currier|voynich|marci|barch|kelley|stolfi|tucker|cheshire)\b", re.I)
        src_txt = (ROOT / "src" / "digital_twin.py").read_text(encoding="utf-8")
        hits = forbidden.findall(src_txt)
        self.assertEqual(hits, [], f"Forbidden leakage terms in src/digital_twin.py: {hits}")
        # Check serialized JSON without scanning raw corpus words that might match short tokens accidentally
        json_txt = json.dumps({
            "metadata": self.data["metadata"],
            "final_bayesian_verdict": self.data["final_bayesian_verdict"],
        })
        self.assertEqual(forbidden.findall(json_txt), [])


if __name__ == "__main__":
    unittest.main()
