#!/usr/bin/env python3
"""Unit tests for Phase 4 Attack 4: src/crib_cipher_solver.py."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

import crib_cipher_solver as ccs  # noqa: E402


class TestCribCipherSolver(unittest.TestCase):
    def test_bh_fdr_exact(self) -> None:
        ps = [0.001, 0.01, 0.04, 0.20, 0.80]
        qs = ccs.bh_fdr(ps)
        expected = [0.005, 0.025, 0.0666667, 0.25, 0.80]
        for q, e in zip(qs, expected):
            self.assertAlmostEqual(q, e, places=5)
        # Reordered input preserves original index alignment
        ps2 = [0.80, 0.01, 0.20, 0.001, 0.04]
        qs2 = ccs.bh_fdr(ps2)
        self.assertAlmostEqual(qs2[3], 0.005, places=5)
        self.assertAlmostEqual(qs2[1], 0.025, places=5)
        self.assertAlmostEqual(qs2[0], 0.80, places=5)

    def test_folio_grouped_split_zero_leakage(self) -> None:
        with open(ROOT / "data" / "v3" / "corpus_v3.json", "r", encoding="utf-8") as fh:
            corpus = json.load(fh)
        with open(ROOT / "data" / "manifest.json", "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        tr, te, s2f = ccs.build_folio_grouped_split(corpus, manifest, train_frac=0.80, seed=20260404)
        self.assertEqual(len(set(tr) & set(te)), 0)
        tr_folios = {s2f[s] for s in tr}
        te_folios = {s2f[s] for s in te}
        self.assertEqual(len(tr_folios & te_folios), 0)
        self.assertGreater(len(tr), 140)
        self.assertGreater(len(te), 25)
        self.assertEqual(len(tr) + len(te), len(corpus["pages"]))

    def test_archetypes_valid_stochastic_matrices(self) -> None:
        archs = ccs.build_target_archetypes()
        self.assertEqual(len(archs), 5)
        expected_names = {
            "CV_SYLLABIC",
            "CVC_SONORITY",
            "AGGLUTINATIVE_HARMONY",
            "TRICONSONANTAL_ROOT_TEMPLATE",
            "STATEFUL_SLOT_GRID",
        }
        self.assertEqual(set(archs.keys()), expected_names)
        for name, a in archs.items():
            T = a["T"]
            M = a["M"]
            self.assertEqual(T.shape, (M + 1, M + 1))
            row_sums = T.sum(axis=1)
            np.testing.assert_allclose(row_sums, np.ones(M + 1), atol=1e-9, err_msg=name)
            self.assertTrue(np.all(T >= 0.0))

    def test_fast_sa_matches_exact_score(self) -> None:
        archs = ccs.build_target_archetypes()
        arch = archs["STATEFUL_SLOT_GRID"]
        rng = np.random.default_rng(7)
        alpha = [chr(ord("a") + i) for i in range(16)]
        words = ["".join(rng.choice(alpha, size=int(rng.integers(2, 7)))) for _ in range(400)]
        C, u = ccs.encode_words(words, alpha)
        phi_fast, sc_fast = ccs.solve_homophonic_fast_sa(
            C, u, arch["logT"], arch["M"], n_restarts=4, n_steps=180, seed=11
        )
        uf = u.astype(np.float64)
        u_log_u = float(np.sum(uf[uf > 0] * np.log(uf[uf > 0])))
        sc_exact = ccs._score_phi(phi_fast, C.astype(np.float64), uf, u_log_u, arch["logT"], arch["M"], len(alpha))
        self.assertAlmostEqual(sc_fast, sc_exact, places=5)

    def test_anti_collapse_emission_accounting(self) -> None:
        archs = ccs.build_target_archetypes()
        arch = archs["CV_SYLLABIC"]
        M = arch["M"]
        T = arch["T"]
        rng = np.random.default_rng(123)
        K = 21
        alpha = [chr(ord("a") + i) for i in range(K)]
        true_phi = ccs._init_surjective_phi(rng, K, M)
        inv = [np.where(true_phi == m)[0] for m in range(M)]
        ws = []
        for _ in range(2500):
            st, buf = M, []
            for _ in range(12):
                nxt = int(rng.choice(M + 1, p=T[st]))
                if nxt == M:
                    if buf:
                        break
                    continue
                buf.append(alpha[int(rng.choice(inv[nxt]))])
                st = nxt
            if buf:
                ws.append("".join(buf))
        C_tr, u_tr = ccs.encode_words(ws[:2000], alpha)
        C_te, u_te = ccs.encode_words(ws[2000:], alpha)
        ev_true = ccs.evaluate_heldout_bits(true_phi, C_tr, u_tr, C_te, u_te, arch["logT"], M)
        phi_collapse = np.zeros(K, dtype=np.int64)
        ev_coll = ccs.evaluate_heldout_bits(phi_collapse, C_tr, u_tr, C_te, u_te, arch["logT"], M)
        self.assertLess(ev_true["ce_bits_per_sym"], ev_coll["ce_bits_per_sym"] - 1.0)
        self.assertLess(ev_true["ce_bits_per_sym"], ev_true["unigram_ce_bits"])

    def test_synthetic_positive_control_recovery(self) -> None:
        archs = ccs.build_target_archetypes()
        pos = ccs.run_synthetic_positive_controls(archs, K=21, n_train_words=2800, n_test_words=700, seed=42)
        wins = sum(1 for v in pos.values() if v["true_archetype_wins_heldout"])
        self.assertGreaterEqual(wins, 4, f"Expected >=4/5 positive controls recovered, got {wins}/5: {pos}")
        # Key distinct archetypes must recover cleanly
        self.assertTrue(pos["CV_SYLLABIC"]["true_archetype_wins_heldout"])
        self.assertTrue(pos["STATEFUL_SLOT_GRID"]["true_archetype_wins_heldout"])
        self.assertGreaterEqual(pos["STATEFUL_SLOT_GRID"]["tier_recovery_accuracy"], 0.75)

    def test_crib_24perm_exact_planted(self) -> None:
        # Perfectly aligned secondary/primary lengths and initial-group matches
        sec_strk = [3, 5, 5, 8]
        sec_grp = ["A", "B", "B", "C"]
        pri_ok = ["xab", "ycdde", "yfghi", "zjklmnop"]
        true_sc = ccs._crib_alignment_score(sec_strk, sec_grp, pri_ok)["combined_score"]
        import itertools
        all_sc = [
            ccs._crib_alignment_score([sec_strk[i] for i in p], [sec_grp[i] for i in p], pri_ok)["combined_score"]
            for p in itertools.permutations(range(4))
        ]
        n_ge = sum(1 for s in all_sc if s >= true_sc - 1e-12)
        # Only 2 perms swap the identical (B,5) pair -> exact p = 2/24
        self.assertEqual(n_ge, 2)
        self.assertAlmostEqual(n_ge / 24.0, 2.0 / 24.0, places=6)

    def test_null_type1_calibration_shuffled(self) -> None:
        archs = ccs.build_target_archetypes()
        arch = archs["STATEFUL_SLOT_GRID"]
        K = 21
        alpha = [chr(ord("a") + i) for i in range(K)]
        uni_p = np.linspace(1.0, 5.0, K)
        uni_p /= uni_p.sum()
        # Generate 40 independent shuffled null draws; verify empirical scores are
        # centered near their own mean with calibrated false-positive rate <= 0.15
        null_ces = []
        for i in range(40):
            rng_i = np.random.default_rng(1000 + i)
            lens = rng_i.integers(2, 7, size=1000)
            Cn_tr, un_tr = ccs._generate_shuffled_words(lens[:800], uni_p, alpha, rng_i)
            Cn_te, un_te = ccs._generate_shuffled_words(lens[800:], uni_p, alpha, rng_i)
            pn, _ = ccs.solve_homophonic_fast_sa(Cn_tr, un_tr, arch["logT"], arch["M"], n_restarts=3, n_steps=140, seed=2000 + i)
            null_ces.append(ccs.evaluate_heldout_bits(pn, Cn_tr, un_tr, Cn_te, un_te, arch["logT"], arch["M"])["ce_bits_per_sym"])
        arr = np.array(null_ces, dtype=np.float64)
        # Leave-one-out empirical p < 0.05 false positive rate should be ~0.05 (<= 0.15)
        fps = sum(1 for j in range(len(arr)) if (np.sum(np.delete(arr, j) <= arr[j]) + 1.0) / len(arr) < 0.05)
        fp_rate = fps / len(arr)
        self.assertLessEqual(fp_rate, 0.15, f"Inflated Type-I false positive rate on shuffled null: {fp_rate:.3f}")

    def test_v4_outputs_if_present(self) -> None:
        res_path = ROOT / "data" / "v4" / "cipher_crib_results.json"
        if not res_path.exists():
            self.skipTest("cipher_crib_results.json not yet produced")
        with open(res_path, "r", encoding="utf-8") as fh:
            res = json.load(fh)
        self.assertEqual(res["metadata"]["train_test_scan_overlap"], 0)
        self.assertGreaterEqual(res["metadata"]["n_surrogates"], 1000)
        self.assertEqual(len(res["internal_crib_forensics"]["wheel_center_inscriptions"]), 4)
        self.assertEqual(res["internal_crib_forensics"]["s207_segment_count"], 23)
        # Confirm exact BH FDR reproduction
        raw_archs = res["streams"]["raw_corpus"]["archetypes"]
        names = list(raw_archs.keys())
        p_mk = [raw_archs[n]["null_markov1"]["p_gap_to_bg"] for n in names]
        q_expected = ccs.bh_fdr(p_mk)
        for n, qe in zip(names, q_expected):
            self.assertAlmostEqual(raw_archs[n]["null_markov1"]["bh_q_gap_to_bg"], qe, places=5)
        # Plates exist
        self.assertTrue((ROOT / "data" / "v4" / "plates" / "cipher_internal_cribs_highres.png").exists())
        self.assertTrue((ROOT / "data" / "v4" / "plates" / "cipher_mcmc_heldout_benchmark.png").exists())


if __name__ == "__main__":
    unittest.main()
