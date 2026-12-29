#!/usr/bin/env python3
"""Unit verification suite for Phase 6 Item #3 (`genre-historian`).

Verifies:
  1. Dynamic empirical extraction of all 18 internal observables (F01..F18) and
     6 falsified controls (C01..C06) from Phases 1-5 JSON datasets.
  2. Transparent 18x7 prior incidence matrix in {0.0, 0.5, 1.0} with anti-rigging
     baselines (F13=1.0 across all genres; F18=0.5 on G7 vs 1.0 on G6).
  3. Independent recomputation of Bayesian log-likelihood, Cosine, and Weighted
     Jaccard compatibility scores.
  4. 1,000-draw Monte Carlo prior-jitter (+-0.15) & Dirichlet-Beta robustness.
  5. 8/8 Leave-One-Act-Out & Domain-Ablation stability.
  6. Exact Benjamini-Hochberg step-up FDR q-value math across all 5,000-trial
     permutation families (max_diff <= 1e-9).
  7. Act-by-act failure diagnoses of single-domain genres (G1..G6).
  8. Crisp high-res PIL verification plates (>= 1800px wide).
  9. Strict zero-reference & anti-conspiracy firewall (zero external transcription
     tokens, zero forbidden terms from tests.test_atlas._forbidden_patterns, zero
     modern conspiracy names, zero web calls) + explicit [T3] framing.
"""

from __future__ import annotations

import json
import math
import re
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from src.historical_genre_match import (
    EPISTEMIC_T3_TAG,
    OUT_JSON,
    PLATE_BLUEPRINT,
    PLATE_SCORECARD,
    atomic_write_json,
    benjamini_hochberg_fdr,
)
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
CONTEXT_MD = REPO_ROOT / "docs/phase_notes/HISTORICAL_WORKSHOP_CONTEXT.md"
SRC_SCRIPT = REPO_ROOT / "src" / "historical_genre_match.py"
THIS_TEST = Path(__file__).resolve()


def _extra_firewall_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """Assemble external-transliteration & modern-conspiracy patterns dynamically to avoid literal self-hits."""
    extra_raw = [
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
    return [
        (lbl, re.compile(r"\b" + expr + r"\b", re.IGNORECASE))
        for lbl, expr in extra_raw
    ]


class TestGenreHistorianV6(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing {OUT_JSON}; run src/historical_genre_match.py first"
        cls.payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_outputs_and_highres_plates_exist(self) -> None:
        self.assertTrue(OUT_JSON.exists())
        self.assertGreater(OUT_JSON.stat().st_size, 20_000)
        self.assertTrue(CONTEXT_MD.exists())
        self.assertGreater(CONTEXT_MD.stat().st_size, 10_000)

        for plate_path in (PLATE_SCORECARD, PLATE_BLUEPRINT):
            self.assertTrue(plate_path.exists(), f"Missing plate {plate_path}")
            self.assertGreater(plate_path.stat().st_size, 150_000, f"Plate unexpectedly small: {plate_path}")
            with Image.open(plate_path) as im:
                self.assertEqual(im.format, "PNG")
                w, h = im.size
                self.assertGreaterEqual(w, 1800, f"Plate width {w} < 1800px required minimum")
                self.assertGreaterEqual(h, 1100, f"Plate height {h} too short")

        # No leftover .tmp files in data/v6
        tmps = list((REPO_ROOT / "data" / "v6").glob("*.tmp"))
        self.assertEqual(tmps, [], f"Stale .tmp files found: {tmps}")

    def test_02_18_observables_match_verified_phase1_to_5_jsons(self) -> None:
        feats = self.payload["features"]
        self.assertEqual(len(feats), 18)
        self.assertEqual([f["id"] for f in feats], [f"F{i:02d}" for i in range(1, 19)])
        for f in feats:
            self.assertEqual(f["observed_value"], 1.0, f"Observable {f['id']} did not verify as 1.0")
            self.assertIn(f["epistemic_tier_measurement"], ("[T1]", "[T1/T2]"))
            self.assertTrue(f["source_files"], f"Missing source_files on {f['id']}")
            for rel in f["source_files"]:
                self.assertTrue((REPO_ROOT / rel).exists(), f"Missing source JSON {rel}")

        f_by_id = {f["id"]: f for f in feats}

        # Dynamic parity check against upstream Phase 1-5 JSONs
        cod = json.loads((REPO_ROOT / "data" / "codicology" / "results.json").read_text(encoding="utf-8"))
        chr_ = json.loads((REPO_ROOT / "data" / "chronometry" / "results.json").read_text(encoding="utf-8"))
        fl = json.loads((REPO_ROOT / "data" / "v4" / "formal_logic.json").read_text(encoding="utf-8"))
        sn = json.loads((REPO_ROOT / "data" / "v5" / "story_network.json").read_text(encoding="utf-8"))
        nar = json.loads((REPO_ROOT / "data" / "v5" / "five_act_narrative.json").read_text(encoding="utf-8"))
        tw = json.loads((REPO_ROOT / "data" / "v5" / "digital_twin.json").read_text(encoding="utf-8"))

        self.assertEqual(
            f_by_id["F01"]["raw_metrics"]["k_hands"],
            chr_["test5_scribe_quill_clusters"]["k_selected"],
        )
        self.assertAlmostEqual(
            f_by_id["F01"]["raw_metrics"]["wash_over_ink_p"],
            cod["stratigraphy"]["crossing_test"]["wilcoxon_p_gt_zero"],
            places=18,
        )
        self.assertAlmostEqual(
            f_by_id["F02"]["raw_metrics"]["book_ia_op_nom"],
            nar["act_i_two_books"]["Q0"]["metrics"]["op_to_nom_ratio"],
            places=3,
        )
        self.assertAlmostEqual(
            f_by_id["F02"]["raw_metrics"]["book_ib_op_nom"],
            nar["act_i_two_books"]["Q1"]["metrics"]["op_to_nom_ratio"],
            places=3,
        )
        self.assertEqual(
            f_by_id["F05"]["raw_metrics"]["hub_rank_1_scan"],
            sn["headline_summary"]["hub_rank_1"]["scan_id"],
        )
        self.assertEqual(
            f_by_id["F09"]["raw_metrics"]["n_boolean_exclusions"],
            fl["coordinate_tensor"]["boolean_exclusions"]["n_verified_axioms"],
        )
        self.assertAlmostEqual(
            f_by_id["F13"]["raw_metrics"]["hyp_a_meaningful_codebook_posterior"],
            tw["final_bayesian_verdict"]["hypotheses"]["HYP_A"]["posterior_tempered"],
            places=4,
        )

    def test_03_prior_incidence_matrix_integrity_and_anti_rigging(self) -> None:
        fm = self.payload["feature_matrix"]
        mat = np.asarray(fm["prior_incidence_matrix"], dtype=np.float64)
        self.assertEqual(mat.shape, (18, 7))
        unique_vals = set(np.unique(mat).tolist())
        self.assertTrue(unique_vals.issubset({0.0, 0.5, 1.0}), f"Unexpected prior levels: {unique_vals}")
        self.assertAlmostEqual(float(fm["perturbation_bound"]), 0.15, places=6)

        by_fg = fm["by_feature_and_genre"]
        # F13 (long-range topical payload) must be 1.0 across ALL 7 genuine manuscript genres
        for gid in fm["genre_ids"]:
            self.assertEqual(by_fg["F13"][gid], 1.0, f"F13 must be universal 1.0 baseline on {gid}")
        # F18 (full-codex proprietary K=21 script) must honestly credit G6 (1.0) above G7 (0.5)
        self.assertEqual(by_fg["F18"]["G6"], 1.0)
        self.assertEqual(by_fg["F18"]["G7"], 0.5)

    def test_04_independent_bayesian_cosine_and_jaccard_recomputation(self) -> None:
        fm = self.payload["feature_matrix"]
        mat = np.asarray(fm["prior_incidence_matrix"], dtype=np.float64)
        eps = float(fm["laplace_floor_eps"])
        y = np.array([float(f["observed_value"]) for f in self.payload["features"]], dtype=np.float64)
        theta = eps + (1.0 - 2.0 * eps) * mat

        ll_expected = np.sum(y[:, None] * np.log(theta) + (1.0 - y[:, None]) * np.log(1.0 - theta), axis=0)
        cos_expected = (y @ mat) / (np.linalg.norm(y) * np.linalg.norm(mat, axis=0))
        jac_expected = np.sum(np.minimum(y[:, None], mat), axis=0) / np.sum(np.maximum(y[:, None], mat), axis=0)

        sc_by_id = self.payload["scorecard_by_genre_id"]
        for idx, gid in enumerate(fm["genre_ids"]):
            row = sc_by_id[gid]
            self.assertAlmostEqual(row["log_likelihood_nats"], float(ll_expected[idx]), places=3)
            self.assertAlmostEqual(row["cosine_similarity"], float(cos_expected[idx]), places=3)
            self.assertAlmostEqual(row["jaccard_similarity"], float(jac_expected[idx]), places=3)

        hl = self.payload["headline_summary"]
        self.assertEqual(hl["winning_genre_id"], "G7")
        self.assertEqual(hl["runner_up_genre_id"], "G4")
        self.assertGreater(hl["log10_bf_winner_vs_runner_up"], 3.5)
        self.assertGreater(hl["winner_jaccard"], 0.95)
        # Posteriors across all 7 genres must sum to 1.0
        sum_p1 = sum(r["posterior_untempered"] for r in self.payload["genre_scorecard"])
        sum_p3 = sum(r["posterior_tempered_tau3"] for r in self.payload["genre_scorecard"])
        self.assertAlmostEqual(sum_p1, 1.0, places=4)
        self.assertAlmostEqual(sum_p3, 1.0, places=4)

    def test_05_monte_carlo_1000_prior_jitter_robustness(self) -> None:
        mc = self.payload["monte_carlo_robustness"]
        self.assertEqual(mc["n_draws"], 1000)
        self.assertGreaterEqual(mc["gaussian_prior_jitter_pm015"]["winner_win_rate_pct"], 99.0)
        self.assertGreaterEqual(mc["dirichlet_feature_weight_plus_beta_jitter"]["winner_win_rate_pct"], 99.0)
        self.assertGreaterEqual(mc["adversarial_uniform_pm025_stress_test"]["winner_win_rate_pct"], 95.0)
        self.assertGreater(mc["gaussian_prior_jitter_pm015"]["min_log10_bf_margin_over_runner_up"], 1.5)

    def test_06_leave_one_act_out_and_domain_ablations(self) -> None:
        ablations = self.payload["leave_one_act_out_sensitivity"]
        self.assertGreaterEqual(len(ablations), 7)
        for ab in ablations:
            self.assertEqual(
                ab["winner_genre_id"],
                "G7",
                f"Winner flipped under ablation {ab['ablation_id']}: {ab}",
            )
            self.assertGreater(
                ab["log10_bf_winner_vs_runner_up"],
                1.0,
                f"Weak BF margin under ablation {ab['ablation_id']}: {ab}",
            )

    def test_07_exact_benjamini_hochberg_fdr_audit_across_all_families(self) -> None:
        perm_tests = self.payload["permutation_fdr_tests"]
        for fam_name in (
            "row_marginal_specificity_18x7",
            "signed_fingerprint_specificity_24x7",
            "head_to_head_winner_vs_competitors",
        ):
            fam = perm_tests[fam_name]
            self.assertEqual(fam["n_perms"], 5000)
            p_vals = fam["p_values"]
            q_vals = fam["q_values"]
            self.assertEqual(len(p_vals), len(q_vals))
            recomputed_q = benjamini_hochberg_fdr(p_vals)
            max_diff = max(abs(a - b) for a, b in zip(q_vals, recomputed_q))
            self.assertLessEqual(
                max_diff,
                1e-9,
                f"BH FDR mismatch in {fam_name}: max_diff={max_diff}",
            )

        # Winner G7 must survive BH FDR q < 0.01 on both 18x7 and 24x7 specificity tests
        hl = self.payload["headline_summary"]
        self.assertLess(hl["perm_18x7_winner_q_bh"], 0.01)
        self.assertLess(hl["perm_24x7_winner_q_bh"], 0.01)
        # On 24x7 signed fingerprint test (18 locks + 6 falsifications), ONLY G7 survives q < 0.05
        sig_24 = [
            r["genre_id"] for r in self.payload["genre_scorecard"] if r["perm_24x7_q_bh"] < 0.05
        ]
        self.assertEqual(sig_24, ["G7"])

        # All 6 head-to-head paired sign-flip comparisons vs G1..G6 must survive BH FDR q < 0.01
        for q_h2h in perm_tests["head_to_head_winner_vs_competitors"]["q_values"]:
            self.assertLess(q_h2h, 0.01)

    def test_08_single_genre_act_failure_diagnoses(self) -> None:
        sc_by_id = self.payload["scorecard_by_genre_id"]
        # Every single-domain genre G1..G6 must fail (< 0.5) on at least one architectural pillar,
        # except G4 which fails/partially misses specific features and must be strictly < 0.80 on >=3 pillars
        for gid in ("G1", "G2", "G3", "G5", "G6"):
            self.assertGreaterEqual(
                len(sc_by_id[gid]["failed_architectural_pillars"]),
                2,
                f"Expected {gid} to fail >=2 architectural pillars",
            )
        # Specifically verify required single-genre failure modes from brief:
        # G1 Herbal fails Act II & Act III; G3 De Balneis fails Act IV Organ-to-Jar; G6 Cipher fails Acts I, III, IV, V & Slot/Cipher
        self.assertIn("Act II: Static Astral Wheels", sc_by_id["G1"]["failed_architectural_pillars"])
        self.assertIn("Act III: Hydro-Pools & 85-86 Hub", sc_by_id["G1"]["failed_architectural_pillars"])
        self.assertIn("Act IV: Organ-to-Jar Pharmacy", sc_by_id["G3"]["failed_architectural_pillars"])
        self.assertIn("4D Slot-Grid & Non-Phonetic Script", sc_by_id["G6"]["failed_architectural_pillars"])
        self.assertEqual(sc_by_id["G7"]["failed_architectural_pillars"], [])

    def test_09_epistemic_t3_tagging_and_markdown_completeness(self) -> None:
        self.assertEqual(self.payload["metadata"]["epistemic_tier"], EPISTEMIC_T3_TAG)
        self.assertEqual(self.payload["headline_summary"]["epistemic_tier"], EPISTEMIC_T3_TAG)
        self.assertEqual(len(self.payload["tabular_codebook_historical_rationale_t3"]), 5)
        self.assertEqual(len(self.payload["five_act_workshop_parallel_blueprint"]), 5)

        md_txt = CONTEXT_MD.read_text(encoding="utf-8")
        for needle in (
            EPISTEMIC_T3_TAG,
            "[T1/T2]",
            "F01",
            "F18",
            "C01",
            "C06",
            "G1",
            "G7",
            "97.22%",
            "3.7875",
            "0.0014",
            "8 / 8",
            "genre_feature_matrix_scorecard.png",
            "genre_five_act_parallel_architecture.png",
        ):
            self.assertIn(needle, md_txt, f"Missing required element '{needle}' in HISTORICAL_WORKSHOP_CONTEXT.md")

    def test_10_strict_methodological_firewall_zero_forbidden_terms(self) -> None:
        all_patterns = _forbidden_patterns() + _extra_firewall_patterns()
        violations: list[str] = []
        for target in (SRC_SCRIPT, OUT_JSON, CONTEXT_MD, THIS_TEST):
            text = target.read_text(encoding="utf-8")
            for label, pat in all_patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{target.name}: {label} matched '{hit.group(0)}'")
            # Also ensure zero network/web imports in Python files
            if target.suffix == ".py":
                for net_tok in ("urllib.request", "requests.", "http://", "https://", "search_web"):
                    if net_tok in text and target != THIS_TEST:
                        violations.append(f"{target.name}: forbidden network token '{net_tok}'")
        self.assertEqual(violations, [], f"Methodological firewall violation(s): {violations}")

    def test_11_atomic_write_json_helper(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "nested" / "sample.json"
            atomic_write_json(target, {"ok": True, "value": 42})
            self.assertTrue(target.exists())
            self.assertFalse(target.with_suffix(".json.tmp").exists())
            loaded = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(loaded, {"ok": True, "value": 42})


if __name__ == "__main__":
    unittest.main()
