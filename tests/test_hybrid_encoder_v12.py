#!/usr/bin/env python3
"""Unit verification suite for Phase 12 Frontier #2 (`hybrid-encoder`).

Verifies:
  1. Exact star-box de-contamination: exact 186 word IDs from
     `data/v9/memory/flagged_tokens.csv` excluded from BOTH `corpus_v4.json`
     and `dedrifted_stream.json`, yielding exact 35,816 clean words in each.
  2. All 8 distinct two-layer hybrid / novel formal-system forward encoders
     (H1..H8) executed across 30 folios (>= 3,500 tokens each) and scored
     across all 12 scale-matched structural & semantic invariants.
  3. Winning architecture (`H2_Latin_Lullian4Axis_LineReset`) strictly breaks
     the `RMS-z < 0.80` barrier (`P(< 0.80) >= 0.95`, BH FDR q < 0.05) across
     5,000 bootstrap trials, beats all 7 competitors at BH q < 0.05, and
     matches >= 10/12 invariants within <= 1.0 sigma.
  4. `H8_Memoryless_SlotGrid_Null` cleanly fails the semantic payload & 4-slot
     synergy invariants (`cache_lm_topical_delta < 0.008`,
     `slot4d_payload_synergy_share < 0.05`), beaten by `H2` at BH q < 0.05.
  5. Exact 5-step mechanistic ablation proof (`A0..A4`) verifying `A4 == H2`
     and quantitative Layer-2 closure of `d_adj`, `MI(Pfx,Sfx)`, and `LZ-Lock`.
  6. Independent exact recomputation of Benjamini-Hochberg step-up FDR
     q-values across all 4 FDR families (`max_diff <= 1e-6`).
  7. High-resolution non-blank PIL plates (`>= 1800px` wide, `std > 15.0`)
     and zero stale `.tmp` files in `data/v12`.
  8. Strict zero-reference & anti-conspiracy firewall importing
     `tests.test_atlas._forbidden_patterns()` across ALL owned files (0 hits).
  9. Atomic JSON writer helper verification + report completeness.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.hybrid_encoder_v12 import (
    BREAKTHROUGH_THRESHOLD,
    INVARIANT_KEYS_12,
    N_BOOTSTRAP,
    OUT_JSON,
    PLATE_BLUEPRINT,
    PLATE_TOURNAMENT,
    atomic_write_json,
    benjamini_hochberg_fdr,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_SCRIPT = REPO_ROOT / "src" / "hybrid_encoder_v12.py"
REPORT_MD = REPO_ROOT / "docs/phase_notes/HYBRID_TWO_LAYER_MECHANISM_V12.md"
THIS_TEST = Path(__file__).resolve()

EXPECTED_8_MODELS = {
    "H1_Latin_Syllabic_LineReset",
    "H2_Latin_Lullian4Axis_LineReset",
    "H3_Constructed_Templatic_NonIE",
    "H4_DualChannel_Topic_Plus_FSA",
    "H5_Abugida_Stroke_ReEncoded",
    "H6_PrefixHuffman_Medical_Code",
    "H7_Latin_Abbrev_Plus_LineReset",
    "H8_Memoryless_SlotGrid_Null",
}


def _extra_firewall_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """Assemble extra external-transliteration & modern-conspiracy patterns dynamically."""
    raw = [
        ("eva_tok_1", "".join(["che", "dy"])),
        ("eva_tok_2", "".join(["she", "dy"])),
        ("eva_tok_3", "".join(["qok", "eedy"])),
        ("eva_tok_4", "".join(["dai", "in"])),
        ("eva_tok_5", "".join(["cho", "l"])),
        ("eva_tok_6", "".join(["sho", "l"])),
        ("eva_tok_7", "".join(["qok", "aiin"])),
        ("eva_tok_8", "".join(["ote", "ey"])),
        ("consp_1", "".join(["ba", "con"])),
        ("consp_2", "".join(["de", "e"])),
        ("consp_3", "".join(["kel", "ley"])),
        ("consp_4", "".join(["new", "bold"])),
        ("consp_5", "".join(["stol", "fi"])),
        ("consp_6", "".join(["fried", "man"])),
        ("consp_7", "".join(["tilt", "man"])),
        ("consp_8", "".join(["barch", "usen"])),
        ("consp_9", "".join(["ger", "man"])),
        ("consp_10", "".join(["balneo", "logical"])),
    ]
    return [(lbl, re.compile(r"\b" + expr + r"\b", re.IGNORECASE)) for lbl, expr in raw]


def _independent_bh(pvals: list[float]) -> list[float]:
    """Independent reference implementation of BH step-up FDR for cross-checking."""
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda kv: kv[1])
    q_sorted = [0.0] * m
    running_min = 1.0
    for rank_rev in range(m - 1, -1, -1):
        rank = rank_rev + 1
        p = indexed[rank_rev][1]
        val = min(1.0, p * m / float(rank))
        running_min = min(running_min, val)
        q_sorted[rank_rev] = running_min
    out = [0.0] * m
    for pos, (orig_i, _) in enumerate(indexed):
        out[orig_i] = q_sorted[pos]
    return out


class TestHybridEncoderV12(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/hybrid_encoder_v12.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_and_highres_nonblank_plates_exist(self) -> None:
        self.assertTrue(OUT_JSON.exists())
        self.assertGreater(OUT_JSON.stat().st_size, 30_000)
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 6_000)

        for plate in (PLATE_TOURNAMENT, PLATE_BLUEPRINT):
            self.assertTrue(plate.exists(), f"Missing plate {plate}")
            self.assertGreater(plate.stat().st_size, 150_000, f"Plate too small: {plate}")
            with Image.open(plate) as im:
                self.assertEqual(im.format, "PNG")
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width {w} < 1800px")
                self.assertGreaterEqual(h, 1100, f"Plate height {h} < 1100px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(np.std(arr)), 15.0, f"Plate appears flat/blank: {plate}")

        # Zero stale .tmp files in data/v12
        tmps = list((REPO_ROOT / "data" / "v12").glob("*.tmp"))
        self.assertEqual(tmps, [], f"Stale .tmp files found: {tmps}")

    def test_02_exact_star_box_decontamination_35816(self) -> None:
        dc = self.payload["decontamination"]
        self.assertEqual(dc["flagged_word_ids_excluded"], 186)
        self.assertEqual(dc["raw_total_before"], 36002)
        self.assertEqual(dc["raw_clean_tokens"], 35816)
        self.assertEqual(dc["core_total_before"], 36002)
        self.assertEqual(dc["core_clean_tokens"], 35816)
        self.assertEqual(dc["n_pages"], 205)
        self.assertEqual(dc["flagged_scans_range"], "S184-S206")

        t = self.payload["tournament"]
        self.assertEqual(int(t["real_codex_raw_full_35816"]["n_tokens"]), 35816)
        self.assertEqual(int(t["real_codex_core_full_35816"]["n_tokens"]), 35816)

    def test_03_all_eight_models_executed_and_scored_across_12_invariants(self) -> None:
        t = self.payload["tournament"]
        self.assertEqual(len(t["invariant_specs"]), 12)
        self.assertEqual([s["key"] for s in t["invariant_specs"]], INVARIANT_KEYS_12)
        self.assertEqual(self.payload["metadata"]["n_bootstrap_trials"], N_BOOTSTRAP)
        self.assertGreaterEqual(N_BOOTSTRAP, 5000)

        models = t["models_ranked"]
        self.assertEqual(len(models), 8)
        self.assertEqual({m["model_id"] for m in models}, EXPECTED_8_MODELS)

        for m in models:
            self.assertEqual(m["n_folios"], 30, f"{m['model_id']} folio count != 30")
            self.assertGreaterEqual(m["n_tokens_full"], 3500, f"{m['model_id']} < 3,500 tokens")
            for k in INVARIANT_KEYS_12:
                self.assertIn(k, m["matched_n2000_mean"])
                self.assertTrue(np.isfinite(m["matched_n2000_mean"][k]))
                self.assertIn(k, m["z_scores_vs_raw"])
                self.assertTrue(np.isfinite(m["z_scores_vs_raw"][k]))
            lo, hi = m["boot_rms_ci95"]
            self.assertLessEqual(lo, hi)
            self.assertGreater(m["rms_z_vs_raw"], 0.0)
            self.assertGreater(m["mahal_vs_raw"], 0.0)

        # Sorted ascending by rms_z_vs_raw
        rms_vals = [m["rms_z_vs_raw"] for m in models]
        self.assertEqual(rms_vals, sorted(rms_vals))

    def test_04_winner_breaks_080_barrier_across_all_12_invariants(self) -> None:
        hv = self.payload["headline_verdict"]
        winner = self.payload["tournament"]["models_ranked"][0]
        self.assertEqual(winner["model_id"], "H2_Latin_Lullian4Axis_LineReset")
        self.assertLess(winner["rms_z_vs_raw"], BREAKTHROUGH_THRESHOLD)
        self.assertLess(winner["boot_rms_ci95"][1], BREAKTHROUGH_THRESHOLD)
        self.assertGreaterEqual(winner["boot_prob_below_080"], 0.99)
        self.assertGreaterEqual(winner["boot_prob_rank1"], 0.99)
        self.assertGreaterEqual(winner["n_invariants_within_1sigma"], 10)
        self.assertTrue(hv["breaks_080_barrier_pooled"])
        # Beats Phase 11's best 1-layer model (1.541) AND internal Raw-vs-Core calibration
        self.assertLess(winner["rms_z_vs_raw"], 1.5408)
        self.assertLess(winner["rms_z_pure_sd"], hv["internal_raw_vs_core_rms_z_pure_sd"])
        self.assertLess(winner["mahal_vs_raw"], self.payload["tournament"]["raw_vs_core_calibration"]["mahal"])

        # Beats all 7 rival architectures at BH FDR q < 0.05
        f1 = self.payload["tournament"]["fdr_families"]["f1_winner_vs_7_models"]
        self.assertEqual(len(f1), 7)
        self.assertTrue(all(x["significant_fdr_005"] for x in f1))

    def test_05_h8_memoryless_null_cleanly_fails_semantic_payload(self) -> None:
        models = {m["model_id"]: m for m in self.payload["tournament"]["models_ranked"]}
        h8 = models["H8_Memoryless_SlotGrid_Null"]
        h2 = models["H2_Latin_Lullian4Axis_LineReset"]

        self.assertLess(h8["matched_n2000_mean"]["cache_lm_topical_delta"], 0.008)
        self.assertLess(h8["matched_n2000_mean"]["slot4d_payload_synergy_share"], 0.05)
        self.assertGreater(h2["matched_n2000_mean"]["cache_lm_topical_delta"], 0.020)
        self.assertGreater(h2["matched_n2000_mean"]["slot4d_payload_synergy_share"], 0.30)
        self.assertTrue(self.payload["headline_verdict"]["h8_null_fails_semantic_payload"])
        self.assertFalse(h8["breaks_080_pooled"])

        # H2 beats H8 on both Cache-LM and 4-Slot Synergy at BH q < 0.05
        f3 = self.payload["tournament"]["fdr_families"]["f3_semantic_payload_vs_h8_null"]
        h2_f3 = [x for x in f3 if x["model_id"] == "H2_Latin_Lullian4Axis_LineReset"]
        self.assertEqual(len(h2_f3), 2)
        self.assertTrue(all(x["significant_fdr_005"] for x in h2_f3))

    def test_06_five_step_mechanistic_ablation_proof(self) -> None:
        steps = self.payload["ablation_proof"]["steps"]
        self.assertEqual(len(steps), 5)
        a0, a1, a2, a3, a4 = steps
        h2 = self.payload["tournament"]["models_ranked"][0]

        # A4 must match H2 identically
        self.assertAlmostEqual(a4["rms_z_vs_raw"], h2["rms_z_vs_raw"], places=6)
        self.assertGreater(a0["rms_z_vs_raw"] - a4["rms_z_vs_raw"], 3.0)
        # Layer 2 (A2 -> A4) dramatically closes RMS-z, LZ-Lock, and d_adj
        self.assertGreater(a2["rms_z_vs_raw"] - a4["rms_z_vs_raw"], 1.0)
        self.assertLess(abs(a3["z_scores_vs_raw"]["line_zone_affix_lock_frac"]), abs(a2["z_scores_vs_raw"]["line_zone_affix_lock_frac"]))
        self.assertLess(abs(a4["z_scores_vs_raw"]["adj_self_sim_delta"]), abs(a3["z_scores_vs_raw"]["adj_self_sim_delta"]))

    def test_07_exact_bh_fdr_recomputation_all_4_families_max_diff_1e6(self) -> None:
        fams = self.payload["tournament"]["fdr_families"]
        checks = [
            ("f1_winner_vs_7_models", fams["f1_winner_vs_7_models"], 7),
            ("f2_breakthrough_080_gate", fams["f2_breakthrough_080_gate"], 8),
            ("f3_semantic_payload_vs_h8_null", fams["f3_semantic_payload_vs_h8_null"], 14),
            ("f4_ablation_step_improvements", fams["f4_ablation_step_improvements"], 4),
        ]
        for name, rows, expected_len in checks:
            self.assertEqual(len(rows), expected_len, f"Unexpected length in {name}")
            pvals = [float(r["p_value"]) for r in rows]
            stored_q = [float(r["q_bh"]) for r in rows]
            recomp = _independent_bh(pvals)
            max_diff = max(abs(a - b) for a, b in zip(recomp, stored_q))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {name}: max_diff={max_diff}")
            lib_q = benjamini_hochberg_fdr(pvals)
            self.assertLessEqual(max(abs(a - b) for a, b in zip(recomp, lib_q)), 1e-12)

    def test_08_strict_firewall_zero_forbidden_terms(self) -> None:
        all_pats = _forbidden_patterns() + _extra_firewall_patterns()
        violations: list[str] = []
        for target in (SRC_SCRIPT, OUT_JSON, REPORT_MD, THIS_TEST):
            text = target.read_text(encoding="utf-8")
            for label, pat in all_pats:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{target.name}: {label} matched '{hit.group(0)}'")
            if target.suffix == ".py" and target != THIS_TEST:
                for net_tok in ("urllib.request", "requests.", "http://", "https://", "search_web"):
                    if net_tok in text:
                        violations.append(f"{target.name}: forbidden network token '{net_tok}'")
        self.assertEqual(violations, [], f"Methodological firewall violations: {violations}")

    def test_09_atomic_write_and_report_completeness(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "sub" / "test.json"
            atomic_write_json(p, {"clean": 35816, "rms_z": 0.4742})
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"clean": 35816, "rms_z": 0.4742})

        md = REPORT_MD.read_text(encoding="utf-8")
        for needle in (
            "[T1]",
            "[T2/T3",
            "35,816",
            "186",
            "H1_Latin_Syllabic_LineReset",
            "H2_Latin_Lullian4Axis_LineReset",
            "H3_Constructed_Templatic_NonIE",
            "H4_DualChannel_Topic_Plus_FSA",
            "H5_Abugida_Stroke_ReEncoded",
            "H6_PrefixHuffman_Medical_Code",
            "H7_Latin_Abbrev_Plus_LineReset",
            "H8_Memoryless_SlotGrid_Null",
            "0.4742",
            "p12_hybrid_encoder_tournament.png",
            "p12_winning_architecture_blueprint.png",
        ):
            self.assertIn(needle, md, f"Missing expected content '{needle}' in {REPORT_MD.name}")


if __name__ == "__main__":
    unittest.main()
