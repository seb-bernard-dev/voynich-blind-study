#!/usr/bin/env python3
"""Unit tests for Phase 18 Track #1 (`sound-cryptanalyst`):
Peeled Layer-1 Syllabic, Phonemic & Featural Sound-Value Attack.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.build_monograph import _firewall_patterns
from src.nomenclator_1500_v11 import CODEX_ALPHABET, benjamini_hochberg_fdr
from src.sound_value_attack_v18 import (
    N_PERM_NULL,
    N_RESTARTS,
    OUT_JSON,
    PLATE_GRID,
    PLATE_MCMC,
    REPORT_MD,
    SEED,
    SLOTS_S2,
    SLOTS_S2C,
    build_reference_models,
    compile_s2,
    eval_s2_full,
    eval_s2_naive_reference,
    make_base_inv_s2,
)
from tests.test_atlas import _forbidden_patterns

SRC_PY = ROOT / "src" / "sound_value_attack_v18.py"
REPORT_MD = ROOT / "docs" / "phase_notes" / "SOUND_VALUE_CRYPTANALYSIS_V18.md"
TEST_PY = ROOT / "tests" / "test_sound_value_attack_v18.py"
V13_IH2_JSON = ROOT / "data" / "v13" / "inverse_h2.json"
V16_HARNESS_JSON = ROOT / "data" / "v16" / "reading_truth_harness.json"


class TestSoundValueAttackV18(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        assert OUT_JSON.exists(), f"Missing artifact: {OUT_JSON}"
        cls.data = json.loads(OUT_JSON.read_text(encoding="utf-8"))

    def test_01_clean_corpus_and_inverse_h2_parity(self) -> None:
        ca = self.data["corpus_audit"]
        self.assertEqual(ca["clean_body_words"], 35816)
        self.assertEqual(ca["n_scans"], 205)
        self.assertEqual(ca["excluded_star_words"], 186)
        self.assertEqual(ca["clean_labels"], 770)
        self.assertEqual(ca["l1_types"], 6677)
        ih2_ref = json.loads(V13_IH2_JSON.read_text(encoding="utf-8"))
        self.assertEqual(
            ca["inverse_h2_action_counts"],
            ih2_ref["inverse_h2_model"]["action_counts"],
        )

    def test_02_stratified_60_40_split_parity(self) -> None:
        ca = self.data["corpus_audit"]
        rth = json.loads(V16_HARNESS_JSON.read_text(encoding="utf-8"))
        sp = rth["split_60_40"]
        self.assertEqual(ca["n_train_scans"], sp["n_train_scans"])
        self.assertEqual(ca["n_test_scans"], sp["n_test_scans"])
        self.assertEqual(ca["n_train_scans"] + ca["n_test_scans"], 205)
        self.assertEqual(ca["n_train_tokens"], sp["n_train_tokens"])
        self.assertEqual(ca["n_test_tokens"], sp["n_test_tokens"])
        self.assertEqual(ca["n_train_tokens"] + ca["n_test_tokens"], 35816)

    def test_03_vectorized_s2_bit_exact_parity(self) -> None:
        models, _ = build_reference_models()
        rom = models["ROM"]
        lm = rom["lm"]
        sample = ["kga", "qo", "etcd", "phcd", "a", "tqo", "ebcd", "fhi", "kqo", "m"]

        # Standard S2 mode
        comp = compile_s2(sample, compound_endings=False)
        bi = make_base_inv_s2(rom["onset"], rom["tall"], rom["medial"], rom["terminal"], lm, compound_endings=False)
        rng = np.random.default_rng(12345)
        p = np.arange(comp["n_tok"], dtype=np.int32)
        for lo, hi in SLOTS_S2:
            sub = p[lo:hi].copy()
            rng.shuffle(sub)
            p[lo:hi] = sub
        h3_fast = eval_s2_full(comp, bi, p, lm)[0]
        h3_naive = eval_s2_naive_reference(sample, bi[4], p, lm, compound_endings=False)
        self.assertLess(abs(h3_fast - h3_naive), 1e-10)

        # Compound S2C mode (-cd, -qo atomic)
        comp_c = compile_s2(sample, compound_endings=True)
        bi_c = make_base_inv_s2(rom["onset"], rom["tall"], rom["medial"], rom["terminal_compound"], lm, compound_endings=True)
        pc = np.arange(comp_c["n_tok"], dtype=np.int32)
        for lo, hi in SLOTS_S2C:
            sub = pc[lo:hi].copy()
            rng.shuffle(sub)
            pc[lo:hi] = sub
        h3c_fast = eval_s2_full(comp_c, bi_c, pc, lm)[0]
        h3c_naive = eval_s2_naive_reference(sample, bi_c[4], pc, lm, compound_endings=True)
        self.assertLess(abs(h3c_fast - h3c_naive), 1e-10)

    def test_04_planted_positive_control_calibration_pass(self) -> None:
        c2 = self.data["planted_controls"]["planted_s2_4slot_rom"]
        self.assertTrue(c2["calibration_pass"])
        self.assertGreaterEqual(c2["exact_slot_recovery"], 0.85)
        self.assertGreaterEqual(c2["token_weighted_recovery"], 0.90)
        self.assertGreaterEqual(c2["heldout"]["z_uniform"], 15.0)
        self.assertGreaterEqual(c2["convergence"]["mean_agreement"], 0.85)
        self.assertLessEqual(c2["convergence"]["mean_entropy_bits"], 0.50)
        self.assertGreater(c2["layer2_events_injected"], 100)
        self.assertGreater(c2["inverse_h2_peels"], 50)

        c1 = self.data["planted_controls"]["planted_s1_phonemic_rom"]
        self.assertTrue(c1["calibration_pass"])
        self.assertGreaterEqual(c1["exact_slot_recovery"], 0.90)

    def test_05_all_regimes_and_registers_complete(self) -> None:
        atk = self.data["manuscript_attacks"]
        for key in ("raw_s1", "l1_s1", "l1_s2", "l1_s3_featural"):
            for reg in ("ROM", "VOL", "DEU"):
                entry = atk[key][reg]
                self.assertEqual(entry["heldout"]["n_perm"], N_PERM_NULL)
                self.assertEqual(entry["convergence"]["n_restarts"], N_RESTARTS)
                self.assertTrue(np.isfinite(entry["heldout"]["h3_test"]))
                self.assertTrue(np.isfinite(entry["heldout"]["z_freq_matched"]))
                self.assertTrue(np.isfinite(entry["heldout"]["z_uniform"]))
        for reg in ("ROM", "VOL"):
            entry = atk["l1_s2_compound"][reg]
            self.assertIn("atomic_cd", entry)
            self.assertIn("atomic_qo", entry)

    def test_06_peeling_lift_and_s3_featural_diagnostics(self) -> None:
        atk = self.data["manuscript_attacks"]
        peeling_h3 = []
        for reg in ("ROM", "VOL", "DEU"):
            pl = atk["l1_s1"][reg]["peeling_lift_vs_raw"]
            peeling_h3.append(pl["delta_h3_bits"])
            # Peeling boosts lexicon hit rate across all 3 registers
            self.assertGreater(pl["delta_lex_hit_pct"], 0.0)
            s3 = atk["l1_s3_featural"][reg]
            # NMF-8 articulatory constraint degrades held-out fit vs unconstrained S1
            self.assertGreater(s3["penalty_vs_unconstrained_s1_bits"], 0.25)
            self.assertEqual(len(s3["best_mapping"]), 21)
            self.assertEqual(set(s3["best_mapping"].keys()), set(CODEX_ALPHABET))
            self.assertEqual(len(set(s3["best_mapping"].values())), 21)
            self.assertEqual(len(s3["cluster_to_articulatory_class"]), 8)
        # Positive mean H3 peeling lift across ROM/VOL/DEU and strictly positive on ROM & DEU
        self.assertGreater(float(np.mean(peeling_h3)), 0.0)
        self.assertGreater(atk["l1_s1"]["ROM"]["peeling_lift_vs_raw"]["delta_h3_bits"], 0.0)
        self.assertGreater(atk["l1_s1"]["DEU"]["peeling_lift_vs_raw"]["delta_h3_bits"], 0.0)

    def test_07_compound_ending_audit_and_t3_grid(self) -> None:
        grid_wrap = self.data["best_t3_slot_grid_rom"]
        ea = grid_wrap["ending_audit"]
        for ek in ("-cd", "-qo", "-n", "-m"):
            self.assertIn(ek, ea)
            self.assertGreater(ea[ek]["l1_token_count"], 500)
            self.assertGreaterEqual(ea[ek]["posterior_entropy_bits"], 0.0)

        grid = grid_wrap["grid_by_slot"]
        expected_sizes = {"Onset": 15, "Tall_Core": 6, "Medial": 15, "Terminal": 21}
        for snm, sz in expected_sizes.items():
            self.assertEqual(len(grid[snm]), sz)
            for rec in grid[snm]:
                self.assertRegex(rec["gid"], r"^G\d{2}$")
                self.assertGreaterEqual(rec["restart_agreement"], 0.0)
                self.assertLessEqual(rec["restart_agreement"], 1.0)

    def test_08_exact_bh_stepup_fdr_accuracy(self) -> None:
        rows = self.data["fdr_scorecard"]
        self.assertEqual(len(rows), 16)
        p_fm = [r["p_freq_matched"] for r in rows]
        p_un = [r["p_uniform"] for r in rows]
        q_fm_exact = benjamini_hochberg_fdr(p_fm)
        q_un_exact = benjamini_hochberg_fdr(p_un)
        for r, qf, qu in zip(rows, q_fm_exact, q_un_exact):
            self.assertLessEqual(abs(r["q_bh_freq_matched"] - qf), 1e-6)
            self.assertLessEqual(abs(r["q_bh_uniform"] - qu), 1e-6)
            self.assertGreaterEqual(r["q_bh_freq_matched"], r["p_freq_matched"] - 1e-9)
            self.assertGreaterEqual(r["q_bh_uniform"], r["p_uniform"] - 1e-9)

    def test_09_honest_dual_gate_verdict_consistency(self) -> None:
        rows = self.data["fdr_scorecard"]
        ctrl_locks = [r for r in rows if r["is_control"] and r["dual_gate_sound_lock"]]
        real_locks = [r for r in rows if (not r["is_control"]) and r["dual_gate_sound_lock"]]
        self.assertEqual(len(ctrl_locks), 2)
        hv = self.data["headline_verdict"]
        self.assertEqual(hv["n_real_dual_gate_locks"], len(real_locks))
        if len(real_locks) == 0:
            self.assertEqual(hv["verdict_code"], "T1_T3_COMPOSITIONAL_OPERATORS_NOT_TRANSPARENT_SYLLABARY")

    def test_10_json_artifact_compact_and_metadata(self) -> None:
        self.assertLess(OUT_JSON.stat().st_size, 2 * 1024 * 1024)
        meta = self.data["metadata"]
        self.assertEqual(meta["seed"], SEED)
        self.assertEqual(meta["n_restarts"], N_RESTARTS)
        self.assertEqual(meta["n_perm_null"], N_PERM_NULL)
        self.assertTrue(meta["strict_zero_reference"])
        self.assertTrue(REPORT_MD.exists())
        self.assertGreater(REPORT_MD.stat().st_size, 3000)

    def test_11_museum_plates_resolution_and_contrast(self) -> None:
        for p in (PLATE_MCMC, PLATE_GRID):
            self.assertTrue(p.exists(), f"Missing plate: {p}")
            self.assertGreater(p.stat().st_size, 150_000)
            with Image.open(p) as im:
                self.assertEqual(im.mode, "RGB")
                w, h = im.size
                self.assertGreaterEqual(w, 2600)
                self.assertGreaterEqual(h, 1900)
                arr = np.asarray(im, dtype=np.float32)
                self.assertGreater(float(arr.std()), 20.0)

    def test_12_strict_zero_reference_firewall_zero_hits(self) -> None:
        patterns = list(_forbidden_patterns()) + list(_firewall_patterns())
        target_files = [SRC_PY, OUT_JSON, REPORT_MD, TEST_PY]
        hits = []
        for fp in target_files:
            self.assertTrue(fp.exists(), f"Missing owned file: {fp}")
            txt = fp.read_text(encoding="utf-8")
            for name, rx in patterns:
                for m in rx.finditer(txt):
                    hits.append((fp.name, name, m.group(0)))
        self.assertEqual(hits, [], f"Zero-reference firewall hits detected: {hits[:10]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
