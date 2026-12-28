#!/usr/bin/env python3
"""
Unit tests for src/syntax_discourse.py:
  - Synthetic Part-of-Speech recovery (purity & ARI-like agreement)
  - Synthetic Agreement vs. State-Transformation separation & null calibration
  - Synthetic 4-stage paragraph discourse recovery
  - Real artifact contract check (skipped cleanly until data/lang/syntax.json exists)
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import syntax_discourse as sd  # noqa: E402


def _make_synthetic_pos_corpus(seed: int = 123) -> Tuple[dict, dict, Dict[str, str]]:
    """
    Construct a synthetic corpus with 6 distinct syntactic/morphological classes:
      - HDR: paragraph-initial headers (prefix 'h', suffix 'z')
      - VRB: operational prefixed predicates (prefix 'p', suffix 'o')
      - ENT: core entities (bare stems, appear in interior & diagram labels)
      - REL: relational/container nominals (prefix 'c', suffix 'm')
      - PRT: high-freq linking particles (short bare)
      - END: line-final cadence closers (suffix 'y')
    """
    rng = np.random.default_rng(seed)
    classes = {
        "HDR": ([f"h{r}z" for r in ("aka", "ala", "ama", "ana", "ara")], "h", "z"),
        "VRB": ([f"p{r}o" for r in ("eda", "eka", "ela", "ema", "ena", "era")], "p", "o"),
        "ENT": (["baka", "bala", "bama", "bana", "bara", "bata", "bada", "bafa"], "", ""),
        "REL": ([f"c{r}m" for r in ("ika", "ila", "ima", "ina", "ira", "ita")], "c", "m"),
        "PRT": (["da", "de", "di", "do"], "", ""),
        "END": ([f"{r}y" for r in ("toka", "tola", "toma", "tona", "tora", "tota")], "", "y"),
    }
    gold = {}
    word_parses = {}
    for cls, (words, pre, suf) in classes.items():
        for w in words:
            gold[w] = cls
            root = w[len(pre): len(w) - len(suf) if suf else len(w)]
            word_parses[w] = {
                "prefix": pre,
                "root": root,
                "gallows_infix": "h" if cls == "HDR" else None,
                "multiplicity": 1,
                "suffix": suf,
                "stem": root,
            }

    def pick(cls: str) -> str:
        ws = classes[cls][0]
        return ws[int(rng.integers(0, len(ws)))]

    pages = {}
    for p_idx in range(18):
        pid = f"S{p_idx+1:03d}"
        lines = []
        l_idx = 0
        # 3 paragraphs per page, 4 lines each
        for _pa in range(3):
            for ln_pos in range(4):
                if ln_pos == 0:
                    seq = [pick("HDR"), pick("VRB"), pick("ENT"), pick("PRT"), pick("REL"), pick("END")]
                elif ln_pos == 1:
                    seq = [pick("VRB"), pick("ENT"), pick("PRT"), pick("REL"), pick("END")]
                elif ln_pos == 2:
                    seq = [pick("VRB"), pick("ENT"), pick("PRT"), pick("ENT"), pick("END")]
                else:
                    seq = [pick("VRB"), pick("REL"), pick("PRT"), pick("END")]
                lines.append({
                    "line_idx": l_idx,
                    "context": "paragraph",
                    "words": [
                        {
                            "word_id": f"{pid}_{l_idx}_{j}",
                            "text": w,
                            "is_para_init": (ln_pos == 0 and j == 0),
                            "pos_in_line": j,
                            "line_len": len(seq),
                        }
                        for j, w in enumerate(seq)
                    ],
                })
                l_idx += 1
        # Add diagram labels featuring ENT
        for d in range(3):
            w = pick("ENT")
            lines.append({
                "line_idx": l_idx,
                "context": "diagram_label",
                "words": [
                    {
                        "word_id": f"{pid}_{l_idx}_0",
                        "text": w,
                        "is_para_init": False,
                        "pos_in_line": 0,
                        "line_len": 1,
                        "nearest_object_type": "miniature_root",
                    }
                ],
            })
            l_idx += 1
        pages[pid] = {"genre": "synthetic_genre_a", "quill": "Q1", "lines": lines}

    return {"pages": pages}, {"word_parses": word_parses}, gold


def _cluster_purity(gold: Dict[str, str], pred: Dict[str, Dict[str, str]]) -> float:
    by_cluster: Dict[str, Dict[str, int]] = {}
    for w, g_cls in gold.items():
        pid = pred[w]["pos_id"]
        by_cluster.setdefault(pid, {})
        by_cluster[pid][g_cls] = by_cluster[pid].get(g_cls, 0) + 1
    correct = sum(max(cnts.values()) for cnts in by_cluster.values())
    return correct / max(len(gold), 1)


def _make_agreement_vs_transform_corpus(mode: str, seed: int = 7) -> Tuple[dict, dict]:
    """
    Build controlled synthetic corpora:
      mode='agreement': adjacent p-R1-s -> p-R2-s coordinated lists
      mode='transform': adjacent p1-R-s1 -> p2-R-s2 entity state transitions
      mode='random':    shuffled uniform mix (null control)
    """
    rng = np.random.default_rng(seed)
    roots = [f"r{i:02d}" for i in range(12)]
    frames = [("p", "s"), ("q", "t"), ("k", "n")]
    vocab = []
    word_parses = {}
    for p, s in frames:
        for r in roots:
            w = f"{p}{r}{s}"
            vocab.append(w)
            word_parses[w] = {
                "prefix": p,
                "root": r,
                "gallows_infix": None,
                "multiplicity": 1,
                "suffix": s,
                "stem": r,
            }

    pages = {}
    for p_idx in range(10):
        pid = f"S{p_idx+1:03d}"
        lines = []
        for l_idx in range(12):
            toks = []
            if mode == "agreement":
                for _pair in range(3):
                    p, s = frames[int(rng.integers(0, len(frames)))]
                    r1, r2 = rng.choice(roots, size=2, replace=False)
                    toks.extend([f"{p}{r1}{s}", f"{p}{r2}{s}"])
            elif mode == "transform":
                for _pair in range(3):
                    r = roots[int(rng.integers(0, len(roots)))]
                    toks.extend([f"p{r}s", f"q{r}t"])
            else:
                toks = list(rng.choice(vocab, size=6, replace=True))
            lines.append({
                "line_idx": l_idx,
                "context": "paragraph",
                "words": [
                    {
                        "word_id": f"{pid}_{l_idx}_{j}",
                        "text": w,
                        "is_para_init": (l_idx % 4 == 0 and j == 0),
                        "pos_in_line": j,
                        "line_len": len(toks),
                    }
                    for j, w in enumerate(toks)
                ],
            })
        pages[pid] = {"genre": "ctrl", "quill": "Q1", "lines": lines}
    return {"pages": pages}, {"word_parses": word_parses}


class TestSyntaxDiscourse(unittest.TestCase):
    def test_synthetic_pos_recovery(self) -> None:
        corpus, morph, gold = _make_synthetic_pos_corpus(seed=123)
        data = sd.extract_corpus_structures(corpus, morph)
        word_pos, pos_inv, bigram_t, meta = sd.induce_pos_classes(
            data, fixed_k=6, min_core_freq=1, svd_dims=8, seed=42
        )
        purity = _cluster_purity(gold, word_pos)
        self.assertGreaterEqual(purity, 0.90, f"Expected POS purity >= 0.90, got {purity:.3f}")
        self.assertEqual(len(pos_inv), 6)
        self.assertEqual(len(word_pos), len(gold))
        # Ensure all descriptive titles are unique
        titles = [p["pos_title"] for p in pos_inv]
        self.assertEqual(len(set(titles)), 6)
        self.assertLess(bigram_t["chi2_p"], 1e-6)
        self.assertEqual(meta["selected_k"], 6)

    def test_agreement_vs_transform_separation(self) -> None:
        # 1. Pure agreement corpus
        c_ag, m_ag = _make_agreement_vs_transform_corpus("agreement", seed=11)
        d_ag = sd.extract_corpus_structures(c_ag, m_ag)
        avt_ag, _ = sd.analyze_agreement_vs_transform(d_ag, n_perms=200, seed=42)
        pm_ag = avt_ag["permutation_test"]["metrics"]
        self.assertGreater(pm_ag["agreement_full_frame"]["z_score"], 5.0)
        self.assertLess(pm_ag["agreement_full_frame"]["p_upper"], 0.01)
        self.assertGreater(
            avt_ag["counts"]["agreement_full_frame"],
            avt_ag["counts"]["state_transformation"] * 5,
        )

        # 2. Pure state-transformation corpus
        c_tx, m_tx = _make_agreement_vs_transform_corpus("transform", seed=22)
        d_tx = sd.extract_corpus_structures(c_tx, m_tx)
        avt_tx, laws_tx = sd.analyze_agreement_vs_transform(d_tx, n_perms=200, seed=42)
        pm_tx = avt_tx["permutation_test"]["metrics"]
        self.assertGreater(pm_tx["state_transformation"]["z_score"], 5.0)
        self.assertLess(pm_tx["state_transformation"]["p_upper"], 0.01)
        self.assertGreater(
            avt_tx["counts"]["state_transformation"],
            avt_tx["counts"]["agreement_full_frame"] * 5,
        )
        # Top law should recover p-ROOT-s -> q-ROOT-t
        top_law = laws_tx["laws"][0]
        self.assertEqual(top_law["from_state"], "p-ROOT-s")
        self.assertEqual(top_law["to_state"], "q-ROOT-t")

        # 3. Shuffled null control should not show extreme false positives
        c_nu, m_nu = _make_agreement_vs_transform_corpus("random", seed=33)
        d_nu = sd.extract_corpus_structures(c_nu, m_nu)
        avt_nu, _ = sd.analyze_agreement_vs_transform(d_nu, n_perms=200, seed=42)
        pm_nu = avt_nu["permutation_test"]["metrics"]
        self.assertLess(abs(pm_nu["agreement_full_frame"]["z_score"]), 3.5)
        self.assertLess(abs(pm_nu["state_transformation"]["z_score"]), 3.5)

    def test_end_to_end_pipeline_and_discourse(self) -> None:
        corpus, morph, _ = _make_synthetic_pos_corpus(seed=77)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            c_path = td_p / "corpus.json"
            m_path = td_p / "morphology.json"
            out_path = td_p / "syntax.json"
            p_pos = td_p / "pos.png"
            p_dis = td_p / "dis.png"
            c_path.write_text(json.dumps(corpus), encoding="utf-8")
            m_path.write_text(json.dumps(morph), encoding="utf-8")

            res = sd.run_pipeline(
                corpus_path=c_path,
                morphology_path=m_path,
                out_json=out_path,
                plate_pos=p_pos,
                plate_discourse=p_dis,
                n_perms_agree=120,
                n_perms_hmm=60,
                seed=42,
            )
            self.assertTrue(out_path.exists())
            self.assertTrue(p_pos.exists())
            self.assertTrue(p_dis.exists())
            self.assertGreater(p_pos.stat().st_size, 15000)
            self.assertGreater(p_dis.stat().st_size, 15000)
            required_keys = {
                "word_pos",
                "pos_inventory",
                "bigram_pos_transitions",
                "agreement_vs_transform",
                "state_transition_laws",
                "top_collocations",
                "line_templates",
                "paragraph_discourse_schema",
            }
            self.assertTrue(required_keys.issubset(res.keys()))
            self.assertGreaterEqual(len(res["pos_inventory"]), 6)
            self.assertLessEqual(len(res["pos_inventory"]), 8)
            self.assertGreater(res["paragraph_discourse_schema"]["model_fit"]["position_shuffle_z"], 2.0)

    def test_real_syntax_json_contract_if_present(self) -> None:
        syn_path = ROOT / "data" / "lang" / "syntax.json"
        corp_path = ROOT / "data" / "lang" / "corpus.json"
        if not syn_path.exists() or not corp_path.exists():
            self.skipTest("Real data/lang/syntax.json not yet generated")
        syn = json.loads(syn_path.read_text(encoding="utf-8"))
        corp = json.loads(corp_path.read_text(encoding="utf-8"))

        # Collect every unique word in corpus.json
        uniq_words = set()
        for pinfo in corp["pages"].values():
            for line in pinfo["lines"]:
                for w in line["words"]:
                    txt = str(w.get("text") or "").strip()
                    if txt:
                        uniq_words.add(txt)
        missing = uniq_words - set(syn["word_pos"].keys())
        self.assertEqual(len(missing), 0, f"Unmapped words in word_pos: {len(missing)}")
        self.assertGreaterEqual(len(syn["pos_inventory"]), 6)
        self.assertLessEqual(len(syn["pos_inventory"]), 8)
        for p_entry in syn["pos_inventory"]:
            self.assertTrue(p_entry["pos_id"].startswith("POS_"))
            self.assertTrue(bool(p_entry["pos_title"]))
        for k_name in ("syntax_pos_grammar.png", "syntax_discourse_schema.png"):
            pp = ROOT / "data" / "lang" / "plates" / k_name
            self.assertTrue(pp.exists(), f"Missing plate {pp}")
            self.assertGreater(pp.stat().st_size, 25000)


if __name__ == "__main__":
    unittest.main()
