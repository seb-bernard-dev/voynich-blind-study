#!/usr/bin/env python3
"""Quality-gate & integrity tests for Phase 4 word-denoiser (2D Whole-Word Prototypes v4)."""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from src import word_denoiser as wd

ROOT = Path(__file__).resolve().parent.parent


class TestWordDenoiserSynthetic(unittest.TestCase):
    """Verify minimal-pair separation and noisy-jitter consensus collapse."""

    @staticmethod
    def _feat(arr: np.ndarray) -> dict:
        ink_f, _, hw = wd.extract_normalized_ink(arr)
        return wd.extract_word_descriptor(ink_f, hw)

    def test_minimal_pair_false_merge_rate_below_5pct(self) -> None:
        minimal_pairs = [
            ("oaao", "toaao"), ("oaao", "koaao"), ("oaao", "poaao"),
            ("oaao", "oaaof"), ("oaao", "oaaog"), ("toao", "koao"),
            ("toao", "poao"), ("oaoe", "oaoi"), ("oaoo", "oaog"),
            ("aaoe", "taaoe"), ("eaoo", "eaof"), ("koae", "toae"),
            ("oaeo", "oaeof"), ("oioa", "toioa"), ("oioa", "koioa"),
            ("aoae", "aoag"), ("eaoa", "kaoa"), ("ooae", "poae"),
            ("aoeo", "aoef"), ("oaia", "oaig"), ("toaoe", "koaoe"),
            ("oaoea", "oaoef"), ("aoeao", "aoeag"), ("eoaao", "teoaao"),
        ]
        false_merges = 0
        for a, b in minimal_pairs:
            fa = self._feat(wd._draw_synth_word(a))
            fb = self._feat(wd._draw_synth_word(b))
            dcos = float(np.dot(fa["desc"], fb["desc"]))
            ok, ncc, _, _, _ = wd.verify_pairwise_thumbs(
                fa["thumb"], fa["env"], fa["log_asp"],
                fb["thumb"], fb["env"], fb["log_asp"],
                thr=wd.DEFAULT_THRESHOLDS,
            )
            if dcos >= wd.DEFAULT_THRESHOLDS["tau_desc_cos"] and ok:
                false_merges += 1
        rate = false_merges / float(len(minimal_pairs))
        self.assertLess(
            rate,
            0.05,
            f"Minimal-pair false_merge_rate={rate:.3f} ({false_merges}/{len(minimal_pairs)}) >= 0.05",
        )

    def test_noisy_jittered_copies_collapse_and_denoise(self) -> None:
        """Noisy jittered copies of identical words collapse with >= 0.85 consensus agreement."""
        rng = np.random.default_rng(1234)
        base_words = ["toaao", "koaao", "oaaog", "oaaof", "poaoe", "aoai"]
        records = []
        gt_labels = []
        for wi, w in enumerate(base_words):
            for k in range(6):
                # Mild realistic cursive stroke jitter & contrast fade (no rogue edge blotch)
                arr = wd._draw_synth_word(w, jitter_rng=None).astype(np.float32)
                dx = int(rng.integers(-2, 3))
                dy = int(rng.integers(-1, 2))
                arr = np.roll(arr, shift=(dy, dx), axis=(0, 1))
                arr += rng.normal(0.0, 6.0, size=arr.shape).astype(np.float32)
                fade = float(rng.uniform(0.70, 1.0))
                arr = np.clip(245.0 - (245.0 - arr) * fade, 0, 255).astype(np.uint8)
                feat = self._feat(arr)
                records.append({
                    "kind": "word",
                    "id": f"SYN_{wi}_{k}",
                    "sid": f"S{k:03d}",
                    "v3_text": w if k < 4 else (w[:-1] + "e"),
                    "v3_gids": [],
                    "mean_score": -0.35 if k < 4 else -0.75,
                    "context": "paragraph",
                    "bbox": [0, 0, arr.shape[1], arr.shape[0]],
                    "valid": True,
                    **feat,
                })
                gt_labels.append(w)

        res = wd.cluster_word_prototypes(records, thr=wd.DEFAULT_THRESHOLDS)
        # Measure purity/agreement of assigned clusters against planted word identity
        cl_gt = defaultdict(list)
        for i, cid in enumerate(res["assign"]):
            cl_gt[cid].append(gt_labels[i])
        agree_hits = 0
        for i, cid in enumerate(res["assign"]):
            # Modal ground-truth identity in the item's cluster
            vals = cl_gt[cid]
            modal = max(set(vals), key=vals.count)
            if modal == gt_labels[i]:
                agree_hits += 1
        agreement = agree_hits / float(len(gt_labels))
        # Also verify actual collapse: 36 noisy tokens collapse dramatically into ~6 clusters
        n_clusters = len(res["clusters"])
        self.assertGreaterEqual(agreement, 0.85, f"Consensus purity {agreement:.3f} < 0.85")
        self.assertLessEqual(n_clusters, len(base_words) + 4, f"Expected ~{len(base_words)} clusters, got {n_clusters}")

        # Verify consensus image SNR strictly beats single noisy copy with stroke-dropout & ink-speck noise
        clean_f = self._feat(wd._draw_synth_word(base_words[0]))["thumb"].astype(np.float32) / 255.0
        noisy_thumbs = []
        noisy_shifts = []
        for k in range(8):
            base_arr = wd._draw_synth_word(base_words[0], jitter_rng=None).astype(np.float32)
            # Add strong localized ink-dropout & stroke noise (genuine cursive parchment noise)
            drop_mask = rng.random(base_arr.shape) < 0.16
            base_arr[drop_mask] = 245.0
            blotch_x = int(rng.integers(10, 110))
            blotch_y = int(rng.integers(6, 36))
            base_arr[blotch_y:blotch_y + 4, blotch_x:blotch_x + 3] = 35.0
            base_arr = np.clip(base_arr + rng.normal(0.0, 14.0, size=base_arr.shape), 0, 255).astype(np.uint8)
            fn = self._feat(base_arr)
            noisy_thumbs.append(fn["thumb"])
            noisy_shifts.append((0, 0))
        cons_img, _, _ = wd.build_consensus_image(noisy_thumbs, noisy_shifts)

        def _corr(a: np.ndarray, b: np.ndarray) -> float:
            az = a - float(np.mean(a))
            bz = b - float(np.mean(b))
            return float(np.sum(az * bz) / (np.linalg.norm(az) * np.linalg.norm(bz) + 1e-6))

        mean_noisy_corr = float(np.mean([_corr(t.astype(np.float32) / 255.0, clean_f) for t in noisy_thumbs]))
        cons_corr = _corr(cons_img, clean_f)
        self.assertGreater(cons_corr, mean_noisy_corr, f"Consensus corr {cons_corr:.3f} <= noisy {mean_noisy_corr:.3f}")


class TestWordDenoiserOutputs(unittest.TestCase):
    """Verify full 205-scan v4 artifacts, schema integrity, and plates."""

    def test_v4_outputs_exist_and_preserve_v3_structure(self) -> None:
        for p in (
            wd.VISUAL_LEXICON_PATH,
            wd.CORPUS_V4_PATH,
            wd.LABELS_V4_PATH,
            wd.PLATE_CENTROIDS_PATH,
            wd.PLATE_COMPRESSION_PATH,
        ):
            self.assertTrue(p.exists(), f"Missing output artifact: {p}")

        cat_hash = hashlib.sha256(wd.CATALOG_PATH.read_bytes()).hexdigest()[:16]
        self.assertEqual(cat_hash, "aa2e0195d532f419")
        cat = json.loads(wd.CATALOG_PATH.read_text(encoding="utf-8"))
        gid_to_sym = cat["gid_to_symbol"]

        vlx = json.loads(wd.VISUAL_LEXICON_PATH.read_text(encoding="utf-8"))
        self.assertEqual(vlx["version"], "v4")
        self.assertEqual(vlx["catalog_sha256_prefix"], cat_hash)
        self.assertEqual(vlx["total_words"], 36002)
        self.assertEqual(vlx["total_labels"], 1079)
        self.assertGreater(vlx["multi_occurrence_prototypes"], 1000)

        c4 = json.loads(wd.CORPUS_V4_PATH.read_text(encoding="utf-8"))
        self.assertEqual(c4["version"], "v4")
        self.assertEqual(len(c4["pages"]), 205)
        n_words = 0
        vw_texts = {}
        for sid, pg in c4["pages"].items():
            for ln in pg["lines"]:
                for w in ln["words"]:
                    n_words += 1
                    for key in ("v4_text", "v3_text", "vw_id", "cluster_size", "visual_conf"):
                        self.assertIn(key, w, f"Missing {key} in {w.get('word_id')}")
                    self.assertTrue(w["vw_id"].startswith("VW_"))
                    self.assertEqual(w["text"], w["v4_text"])
                    self.assertGreaterEqual(w["visual_conf"], 0.0)
                    self.assertLessEqual(w["visual_conf"], 1.0)
                    # Check gids match v4_text exactly
                    decoded_gids = "".join(gid_to_sym[g] for g in w["gids"])
                    self.assertEqual(decoded_gids, w["v4_text"], f"gids/text mismatch on {w['word_id']}")
                    # Check 100% intra-prototype spelling consistency
                    vid = w["vw_id"]
                    if vid in vw_texts:
                        self.assertEqual(vw_texts[vid], w["v4_text"], f"Inconsistent v4_text inside {vid}")
                    else:
                        vw_texts[vid] = w["v4_text"]
        self.assertEqual(n_words, 36002)

        l4 = json.loads(wd.LABELS_V4_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(l4["labels"]), 1079)
        for lb in l4["labels"]:
            for key in ("v4_text", "v3_text", "vw_id", "visual_conf"):
                self.assertIn(key, lb, f"Missing {key} in {lb.get('label_id')}")
            self.assertTrue(lb["vw_id"].startswith("VW_"))

        # Check transparent compression & cross-page overlap metrics improved
        red = vlx["metrics"]["reductions"]
        self.assertGreater(red["unique_types_reduction_pct"], 0.0)
        self.assertGreater(red["hapax_reduction_pct"], 0.0)
        self.assertGreater(red["cross_page_stem_jaccard_delta"], 0.0)

    def test_consensus_ocr_rejects_disjoint_overrides(self) -> None:
        """Regression test (#92): disjoint/low-sim consensus OCR must never override coherent member votes."""
        dummy_img = np.zeros((wd.CANVAS_H, wd.CANVAS_W), dtype=np.float32)
        members = (
            [{"v3_text": "em", "mean_score": -0.40, "orig_w": 26}] * 6
            + [{"v3_text": "eg", "mean_score": -0.45, "orig_w": 26}] * 4
            + [{"v3_text": "el", "mean_score": -0.50, "orig_w": 26}] * 2
        )
        # Disjoint hallucination 'ar' with bad score must be rejected
        res_bad = wd.fuse_v4_spelling(members, dummy_img, 18, {}, _override_cons=("ar", -0.88))
        self.assertEqual(res_bad["v4_text"], "em")
        self.assertEqual(res_bad["v4_source"], "member_vote")

        # Even high-scoring disjoint override 'pp' on 'ko'/'kio'/'aio' must be rejected
        members_ko = (
            [{"v3_text": "ko", "mean_score": -0.40, "orig_w": 36}] * 6
            + [{"v3_text": "kio", "mean_score": -0.45, "orig_w": 36}] * 4
            + [{"v3_text": "aio", "mean_score": -0.50, "orig_w": 36}] * 2
        )
        res_ko = wd.fuse_v4_spelling(members_ko, dummy_img, 24, {}, _override_cons=("pp", -0.06))
        self.assertEqual(res_ko["v4_text"], "ko")
        self.assertEqual(res_ko["v4_source"], "member_vote")

        # Compatible consensus spelling on fragmented votes ('thaqo' uniting thaq/tkiqo/thiao/thao) IS accepted
        members_frag = [
            {"v3_text": "thaqo", "mean_score": -0.40, "orig_w": 96},
            {"v3_text": "thao", "mean_score": -0.42, "orig_w": 96},
            {"v3_text": "thiqo", "mean_score": -0.45, "orig_w": 96},
            {"v3_text": "thiao", "mean_score": -0.48, "orig_w": 96},
            {"v3_text": "tkqo", "mean_score": -0.50, "orig_w": 96},
            {"v3_text": "thaq", "mean_score": -0.52, "orig_w": 96},
        ]
        res_ok = wd.fuse_v4_spelling(members_frag, dummy_img, 32, {}, _override_cons=("thaqo", -0.30))
        self.assertEqual(res_ok["v4_text"], "thaqo")
        self.assertEqual(res_ok["v4_source"], "both_agree")

    def test_plates_valid_and_quarantine_clean(self) -> None:
        vlx = json.loads(wd.VISUAL_LEXICON_PATH.read_text(encoding="utf-8"))
        # Regression guard (#92): zero disjoint or ultra-low-sim consensus_decode overrides
        bad_cons = [
            p for p in vlx["prototypes"]
            if p["v4_source"] == "consensus_decode"
            and (
                p["member_char_sim_v4"] < 0.35
                or not (set(p["v4_text"].replace(" ", "")) & set(p["modal_v3_text"].replace(" ", "")))
            )
        ]
        self.assertEqual(bad_cons, [], f"Found incompatible consensus_decode overrides: {bad_cons[:5]}")

        for pp in (wd.PLATE_CENTROIDS_PATH, wd.PLATE_COMPRESSION_PATH):
            with Image.open(pp) as im:
                self.assertGreaterEqual(im.size[0], 1200)
                self.assertGreaterEqual(im.size[1], 600)

        src_text = (ROOT / "src" / "word_denoiser.py").read_text(encoding="utf-8").lower()
        for banned in ("voynich", "eva ", "currier", "friedman", "tiltman", "http://", "https://", "urllib", "requests."):
            self.assertNotIn(banned, src_text, f"Quarantine violation token found: {banned!r}")
        self.assertIsNone(re.search(r"\b(chedy|shedy|qokeedy|daiin|chol|chor)\b", src_text))


if __name__ == "__main__":
    unittest.main()
