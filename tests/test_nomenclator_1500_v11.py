#!/usr/bin/env python3
"""Unit verification suite for Phase 11 Decoding Attack #3 (`nomenclator-1500`).

Verifies:
  1. Strict star-box de-contamination: exact 186 word IDs from
     `data/v9/memory/flagged_tokens.csv` excluded from BOTH `corpus_v4.json`
     and `dedrifted_stream.json`, yielding exact 35,816 clean words in each.
  2. All 5 ~1450-1520 forward encoders (E1..E5) x 3 medical linguistic
     traditions (ROM, VOL, DEU) = 15 simulated corpora (>= 2,500 tokens each)
     + exact monoalphabetic 1-to-1 cipher invariance on E1.
  3. Complete 10-invariant scale-matched (N=2,000) phase space + full-codex
     [T1] baselines + 5,000-trial bootstrap & permutation tests.
  4. Independent exact recomputation of Benjamini-Hochberg step-up FDR q-values
     across all 4 FDR families (max_diff <= 1e-6).
  5. Direct structural alignment of all 29 [T1] codex anchors onto ~1500
     medical abbreviation slots (Classes A-E) with explicit FIT/PARTIAL/BREAK
     verdicts and honest reporting of both discoveries and nulls.
  6. High-resolution non-blank PIL plates (>= 1800px wide, std > 15) and zero
     stale `.tmp` files.
  7. Strict zero-reference & anti-conspiracy firewall importing
     `tests.test_atlas._forbidden_patterns()` across all owned files (0 hits).
  8. Atomic JSON writer helper verification.
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.nomenclator_1500_v11 import (
    INVARIANT_KEYS,
    N_BOOTSTRAP,
    OUT_JSON,
    PLATE_ENTROPY,
    PLATE_SLOTS,
    atomic_write_json,
    benjamini_hochberg_fdr,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_SCRIPT = REPO_ROOT / "src" / "nomenclator_1500_v11.py"
REPORT_MD = REPO_ROOT / "docs/phase_notes/NOMENCLATOR_AND_ABBREVIATION_1500.md"
THIS_TEST = Path(__file__).resolve()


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


class TestNomenclator1500V11(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/nomenclator_1500_v11.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_and_highres_nonblank_plates_exist(self) -> None:
        self.assertTrue(OUT_JSON.exists())
        self.assertGreater(OUT_JSON.stat().st_size, 25_000)
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 8_000)

        for plate in (PLATE_ENTROPY, PLATE_SLOTS):
            self.assertTrue(plate.exists(), f"Missing plate {plate}")
            self.assertGreater(plate.stat().st_size, 150_000, f"Plate too small: {plate}")
            with Image.open(plate) as im:
                self.assertEqual(im.format, "PNG")
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width {w} < 1800px")
                self.assertGreaterEqual(h, 1100, f"Plate height {h} < 1100px")
                arr = np.asarray(im.convert("RGB"), dtype=np.float32)
                self.assertGreater(float(np.std(arr)), 15.0, f"Plate appears blank/flat: {plate}")

        # Zero leftover .tmp files in data/v11
        tmps = list((REPO_ROOT / "data" / "v11").glob("*.tmp"))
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

        # Full-codex invariant token counts must reflect exact 35,816 clean words
        t = self.payload["tournament"]
        self.assertEqual(int(t["real_codex_raw_full_35816"]["n_tokens"]), 35816)
        self.assertEqual(int(t["real_codex_core_full_35816"]["n_tokens"]), 35816)
        self.assertGreater(t["real_codex_raw_full_35816"]["slot4d_sparsity"], 0.99)

    def test_03_all_five_encoders_times_three_languages_simulated(self) -> None:
        hist = self.payload["historical_corpora_summary"]
        self.assertEqual(len(hist), 3)
        self.assertEqual({c["lang_code"] for c in hist}, {"ROM", "VOL", "DEU"})
        for c in hist:
            self.assertGreaterEqual(c["n_tokens"], 2500, f"Corpus {c['lang_code']} < 2,500 tokens")
            self.assertGreaterEqual(c["n_folios"], 25)
            self.assertGreater(c["n_types"], 800)

        models = self.payload["tournament"]["models_ranked"]
        self.assertEqual(len(models), 15)
        expected_pairs = {
            (e, l) for e in ("E1", "E2", "E3", "E4", "E5") for l in ("ROM", "VOL", "DEU")
        }
        observed_pairs = {(m["encoder_id"], m["lang_code"]) for m in models}
        self.assertEqual(observed_pairs, expected_pairs)

        # Verify monoalphabetic 1-to-1 cipher invariance on E1
        self.assertLessEqual(self.payload["tournament"]["monoalphabetic_invariance_max_diff"], 1e-9)

    def test_04_ten_scale_invariant_metrics_and_bootstrap_validity(self) -> None:
        t = self.payload["tournament"]
        self.assertEqual(len(t["invariant_specs"]), 10)
        self.assertEqual([s["key"] for s in t["invariant_specs"]], INVARIANT_KEYS)
        self.assertEqual(self.payload["metadata"]["n_bootstrap_trials"], N_BOOTSTRAP)
        self.assertGreaterEqual(N_BOOTSTRAP, 5000)

        # Every model must have finite values for all 10 metrics & valid 95% CIs
        for m in t["models_ranked"]:
            for k in INVARIANT_KEYS:
                self.assertIn(k, m["matched_n2000_mean"])
                self.assertTrue(np.isfinite(m["matched_n2000_mean"][k]))
                self.assertIn(k, m["z_scores_vs_raw"])
            ci_lo, ci_hi = m["boot_rms_ci95"]
            self.assertLessEqual(ci_lo, ci_hi)
            self.assertGreater(m["rms_z_vs_raw"], 0.0)
            self.assertGreater(m["mahal_vs_raw"], 0.0)

        # Verify models are sorted ascending by rms_z_vs_raw
        rms_list = [m["rms_z_vs_raw"] for m in t["models_ranked"]]
        self.assertEqual(rms_list, sorted(rms_list))

        # Verify 2-way variance decomposition sums to 1.0
        vdec = t["variance_decomposition"]
        s_r2 = vdec["r2_encoder_mechanism"] + vdec["r2_source_language"] + vdec["r2_interaction_residual"]
        self.assertAlmostEqual(s_r2, 1.0, places=6)

    def test_05_independent_bh_fdr_recomputation_max_diff_1e6(self) -> None:
        fams = self.payload["tournament"]["fdr_families"]
        checks = [
            ("f1_winner_vs_14_models", [x["p_value"] for x in fams["f1_winner_vs_14_models"]], [x["q_bh"] for x in fams["f1_winner_vs_14_models"]]),
            ("f2_best_encoder_vs_4_encoders", [x["p_value"] for x in fams["f2_best_encoder_vs_4_encoders"]], [x["q_bh"] for x in fams["f2_best_encoder_vs_4_encoders"]]),
            ("f3_anova_and_language_within_winner", [x["p_value"] for x in fams["f3_anova_and_language_within_winner"]], [x["q_bh"] for x in fams["f3_anova_and_language_within_winner"]]),
            (
                "f4_affix_line_locks",
                [r["line_lock_p"] for r in self.payload["affix_slot_mapping"]["affix_mapping_table"]],
                [r["line_lock_q_bh"] for r in self.payload["affix_slot_mapping"]["affix_mapping_table"]],
            ),
        ]
        self.assertEqual(len(checks[0][1]), 14)
        self.assertEqual(len(checks[1][1]), 4)
        self.assertEqual(len(checks[2][1]), 5)
        self.assertEqual(len(checks[3][1]), 29)

        for name, pvals, stored_q in checks:
            recomp = _independent_bh(pvals)
            max_diff = max(abs(a - b) for a, b in zip(recomp, stored_q))
            self.assertLessEqual(max_diff, 1e-6, f"BH FDR mismatch in {name}: max_diff={max_diff}")
            # Also verify library helper matches independent implementation
            lib_q = benjamini_hochberg_fdr(pvals)
            lib_diff = max(abs(a - b) for a, b in zip(recomp, lib_q))
            self.assertLessEqual(lib_diff, 1e-12)

    def test_06_direct_29_t1_affix_mapping_fit_and_break_diagnostics(self) -> None:
        amap = self.payload["affix_slot_mapping"]
        self.assertEqual(amap["n_t1_anchors"], 29)
        rows = amap["affix_mapping_table"]
        self.assertEqual(len(rows), 29)
        self.assertEqual(len(amap["historical_slot_archetypes"]), 5)

        sc = amap["summary_counts"]
        self.assertEqual(sc["n_fit"] + sc["n_partial"] + sc["n_break"], 29)
        self.assertGreater(sc["n_fit"], 0)
        self.assertGreater(sc["n_break"], 0)
        self.assertEqual(sc["operational_prefix_count"], 9)
        self.assertEqual(sc["operational_suffix_count"], 1)
        self.assertGreaterEqual(sc["n_sig_line_lock_fdr_005"], 20)

        # Verify -qo matches Class B with FIT verdict
        qo_rows = [r for r in rows if r["display_form"] == "-qo"]
        self.assertEqual(len(qo_rows), 1)
        self.assertEqual(qo_rows[0]["matched_slot_class"], "B")
        self.assertEqual(qo_rows[0]["fit_verdict"], "FIT")
        self.assertGreaterEqual(len(amap["what_fits"]), 3)
        self.assertGreaterEqual(len(amap["what_breaks"]), 3)

    def test_07_markdown_report_completeness_and_honest_epistemic_framing(self) -> None:
        md = REPORT_MD.read_text(encoding="utf-8")
        for needle in (
            "[T1]",
            "[T2/T3",
            "35,816",
            "186",
            "E1",
            "E2",
            "E3",
            "E4",
            "E5",
            "ROM",
            "VOL",
            "DEU",
            "-qo",
            "p11_nomenclator_entropy_space.png",
            "p11_abbreviation_slot_mapping.png",
            "Honest Null",
            "What Fits",
            "What Breaks",
        ):
            self.assertIn(needle, md, f"Missing expected section/token '{needle}' in report")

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

    def test_09_atomic_write_json_helper(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "sub" / "test.json"
            atomic_write_json(p, {"clean": 35816, "ok": True})
            self.assertTrue(p.exists())
            self.assertFalse(p.with_suffix(".json.tmp").exists())
            self.assertEqual(json.loads(p.read_text(encoding="utf-8")), {"clean": 35816, "ok": True})


if __name__ == "__main__":
    unittest.main()
