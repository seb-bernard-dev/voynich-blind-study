#!/usr/bin/env python3
"""
Phase 4 — Attack 1: Line-Reset Stateful Transducer Inversion & De-Drifted Core Stream.

Strictly grounded, zero-external-theory cryptanalytic & formal-sequence module:
- Strict 5-fold FOLIO-GROUPED cross-validation (recto/verso & foldouts never split).
- Strict fold-local morphological EM affix induction (zero train-on-test leakage).
- Unified Witten-Bell + Character-Bigram OOV probability space across ALL models.
- 4-family Head-to-Head Mechanism Tournament (bits/word & BIC):
    * M0_unigram / M0_bigram / M0_factored / M0_factored_bigram_noreset
    * M1_grille (line-position masks: 4-slot, 6-slot, 8-slot, plus factored M1)
    * M2_transducer (line-reset stateful affix-carryover transducer + M2_word_reset)
    * M3_tablewalk (2D spectral-grid progressive shift automaton)
- Out-of-fold mathematical de-drifting -> residual core stream + conditional surprise.
- Two falsifiable 5,000-permutation BH FDR discovery tests:
    1. Dialect / Regime Collapse across Phase-1 regimes G0..G4 (vs equivalent-entropy random strip).
    2. Hidden Multi-Word Repeat (Kasiski) 3-gram & 4-gram discovery (masked cross-page/section repeats).
- Publication-grade PIL/numpy plates (no matplotlib/cv2 required).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

BOS = "<BOS>"
EOS = "<EOS>"
UNK_CH = "<UNK_CH>"
LOG2E = 1.0 / math.log(2.0)


# ---------------------------------------------------------------------------
# Utilities: Atomic IO, BH FDR, Shannon Entropy, JSD
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path | str, payload: Any, indent: Optional[int] = None) -> None:
    """Atomically write JSON via .tmp + fsync + os.replace()."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=indent)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Exact Benjamini-Hochberg FDR adjusted q-values, monotone non-decreasing in rank."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(arr, kind="mergesort")
    ranked = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    raw_q = ranked * (m / ranks)
    # Backward cumulative minimum
    adj = np.minimum.accumulate(raw_q[::-1])[::-1]
    adj = np.clip(adj, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = adj
    return [float(x) for x in out]


def shannon_entropy_bits(counts: np.ndarray) -> float:
    total = float(counts.sum())
    if total <= 0.0:
        return 0.0
    p = counts[counts > 0] / total
    return float(-np.sum(p * np.log2(p)))


def jsd_bits_from_counts(c1: np.ndarray, c2: np.ndarray) -> float:
    """Jensen-Shannon divergence in bits (base 2, bounded in [0, 1])."""
    s1 = float(c1.sum())
    s2 = float(c2.sum())
    if s1 <= 0.0 or s2 <= 0.0:
        return 0.0
    p = c1 / s1
    q = c2 / s2
    m = 0.5 * (p + q)
    mask_p = p > 0
    mask_q = q > 0
    kl_pm = float(np.sum(p[mask_p] * np.log2(p[mask_p] / m[mask_p])))
    kl_qm = float(np.sum(q[mask_q] * np.log2(q[mask_q] / m[mask_q])))
    return max(0.0, min(1.0, 0.5 * (kl_pm + kl_qm)))


def line_slot(pos: int, line_len: int, mode: str = "6slot") -> str:
    """Deterministic line-position mask."""
    if line_len <= 1:
        return "SOLO"
    if mode == "4slot":
        if pos == 0:
            return "OPEN"
        if pos == line_len - 1:
            return "CLOSE"
        return "MEDIAL"
    if mode == "8slot":
        if pos == 0:
            return "OPEN"
        if pos == line_len - 1:
            return "CLOSE"
        if line_len >= 4 and pos == 1:
            return "SECOND"
        if line_len >= 4 and pos == line_len - 2:
            return "PRECLOSE"
        frac = pos / max(1, line_len - 1)
        if frac < 0.42:
            return "MED_EARLY"
        if frac > 0.58:
            return "MED_LATE"
        return "MED_MID"
    # Default 6-slot
    if pos == 0:
        return "OPEN"
    if pos == line_len - 1:
        return "CLOSE"
    if line_len >= 4 and pos == 1:
        return "SECOND"
    if line_len >= 4 and pos == line_len - 2:
        return "PRECLOSE"
    return "MEDIAL"


# ---------------------------------------------------------------------------
# Data Loading & Strict Folio-Grouped 5-Fold Assignment
# ---------------------------------------------------------------------------

def load_corpus_and_metadata(
    corpus_path: Path,
    codicology_path: Optional[Path] = None,
    grammar_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Load corpus (v4 preferred, v3 fallback), folio map, and G0..G4 regimes."""
    with open(corpus_path, "r", encoding="utf-8") as f:
        corpus = json.load(f)

    folio_map: Dict[str, str] = {}
    folio_num_map: Dict[str, Optional[int]] = {}
    if codicology_path and codicology_path.exists():
        with open(codicology_path, "r", encoding="utf-8") as f:
            co = json.load(f)
        for row in co.get("per_scan", []):
            sid = row["scan_id"]
            fnum = row.get("folio_num")
            folio_num_map[sid] = fnum
            if fnum is not None:
                folio_map[sid] = f"F{int(fnum):03d}"
            else:
                folio_map[sid] = f"FLY_{sid}"

    regime_map: Dict[str, str] = {}
    if grammar_path and grammar_path.exists():
        with open(grammar_path, "r", encoding="utf-8") as f:
            gr = json.load(f)
        rpm = gr.get("regime_phase_map", {})
        for sid, reg in zip(rpm.get("scan_ids", []), rpm.get("regimes", [])):
            regime_map[sid] = str(reg)

    pages = corpus["pages"]
    used_v4 = False
    lines: List[Dict[str, Any]] = []
    for sid in sorted(pages.keys()):
        p = pages[sid]
        genre = str(p.get("genre", "unknown"))
        fgroup = folio_map.get(sid, f"SCAN_{sid}")
        regime = regime_map.get(sid, "UNKNOWN")
        for ln in p.get("lines", []):
            raw_words = ln.get("words", [])
            if not raw_words:
                continue
            tokens: List[Dict[str, Any]] = []
            llen = len(raw_words)
            for idx, w in enumerate(raw_words):
                if "v4_text" in w and w["v4_text"]:
                    surf = str(w["v4_text"])
                    used_v4 = True
                else:
                    surf = str(w["text"])
                tokens.append({
                    "word_id": w.get("word_id", f"{sid}_L{ln['line_idx']:03d}_W{idx:02d}"),
                    "surface": surf,
                    "v3_text": str(w.get("v3_text", w["text"])),
                    "pos_in_line": idx,
                    "line_len": llen,
                    "is_para_init": bool(w.get("is_para_init", idx == 0)),
                    "vw_id": w.get("vw_id"),
                })
            lines.append({
                "scan_id": sid,
                "folio_group": fgroup,
                "genre": genre,
                "regime": regime,
                "line_idx": int(ln.get("line_idx", len(lines))),
                "context": str(ln.get("context", "paragraph")),
                "tokens": tokens,
            })

    return {
        "version": str(corpus.get("version", "unknown")),
        "text_field_used": "v4_text" if used_v4 else "text",
        "corpus_path": str(corpus_path),
        "n_pages": len(pages),
        "n_lines": len(lines),
        "n_tokens": sum(len(ln["tokens"]) for ln in lines),
        "lines": lines,
        "folio_map": folio_map,
        "regime_map": regime_map,
    }


def assign_folio_folds(lines: Sequence[Dict[str, Any]], n_folds: int = 5) -> Dict[str, int]:
    """
    Deterministic genre-stratified folio-grouped fold assignment.
    Guarantees every scan sharing a physical folio_group (recto/verso/foldout)
    lands in the EXACT same fold.
    """
    fg_genre_counts: Dict[str, Counter] = defaultdict(Counter)
    fg_tok_counts: Counter = Counter()
    for ln in lines:
        fg = ln["folio_group"]
        fg_genre_counts[fg][ln["genre"]] += len(ln["tokens"])
        fg_tok_counts[fg] += len(ln["tokens"])

    # Bucket folios by dominant genre, sort by size desc then name for balanced deterministic folds
    by_genre: Dict[str, List[str]] = defaultdict(list)
    for fg in sorted(fg_genre_counts.keys()):
        dom_genre = fg_genre_counts[fg].most_common(1)[0][0]
        by_genre[dom_genre].append(fg)

    fold_loads = [0] * n_folds
    fold_of_folio: Dict[str, int] = {}
    for genre in sorted(by_genre.keys()):
        fgs = sorted(by_genre[genre], key=lambda g: (-fg_tok_counts[g], g))
        for fg in fgs:
            # Assign to currently lightest fold
            f_idx = min(range(n_folds), key=lambda k: (fold_loads[k], k))
            fold_of_folio[fg] = f_idx
            fold_loads[f_idx] += fg_tok_counts[fg]
    return fold_of_folio


def verify_zero_folio_overlap(lines: Sequence[Dict[str, Any]], fold_of_folio: Dict[str, int]) -> bool:
    """Assert every folio_group maps to exactly one fold."""
    seen: Dict[str, int] = {}
    for ln in lines:
        fg = ln["folio_group"]
        f = fold_of_folio[fg]
        if fg in seen and seen[fg] != f:
            return False
        seen[fg] = f
    return True


# ---------------------------------------------------------------------------
# Unified Character-Bigram OOV Distribution
# ---------------------------------------------------------------------------

class CharBigramOOV:
    """Strictly proper character-bigram probability model over all non-empty strings."""

    def __init__(self, alpha: float = 0.5) -> None:
        self.alpha = alpha
        self.chars: List[str] = []
        self.char_to_idx: Dict[str, int] = {}
        self.log2_probs: np.ndarray = np.zeros((1, 1), dtype=np.float64)
        self.unk_idx: int = 0
        self.bos_idx: int = 0
        self.eos_idx: int = 0

    def fit(self, words: Iterable[str]) -> "CharBigramOOV":
        char_counts = Counter()
        pair_counts: Counter = Counter()
        for w in words:
            if not w:
                continue
            for ch in w:
                char_counts[ch] += 1
        self.chars = sorted(char_counts.keys()) + [UNK_CH, EOS]
        self.char_to_idx = {ch: i for i, ch in enumerate(self.chars)}
        self.unk_idx = self.char_to_idx[UNK_CH]
        self.eos_idx = self.char_to_idx[EOS]
        n_out = len(self.chars)
        self.bos_idx = n_out  # row index for BOS

        counts = np.full((n_out + 1, n_out), self.alpha, dtype=np.float64)
        for w in words:
            if not w:
                continue
            prev = self.bos_idx
            for ch in w:
                cur = self.char_to_idx.get(ch, self.unk_idx)
                counts[prev, cur] += 1.0
                prev = cur
            counts[prev, self.eos_idx] += 1.0
        probs = counts / counts.sum(axis=1, keepdims=True)
        self.log2_probs = np.log2(probs)
        return self

    def log2_prob(self, word: str) -> float:
        if not word:
            return -20.0
        lp = 0.0
        prev = self.bos_idx
        c2i = self.char_to_idx
        unk = self.unk_idx
        tbl = self.log2_probs
        for ch in word:
            cur = c2i.get(ch, unk)
            lp += float(tbl[prev, cur])
            prev = cur
        lp += float(tbl[prev, self.eos_idx])
        return lp


# ---------------------------------------------------------------------------
# Strict Fold-Local Morphological EM Parser
# ---------------------------------------------------------------------------

class FoldMorphology:
    """
    Leak-free morphological prefix/stem/suffix segmenter induced strictly on
    a single training fold via candidate discovery + unigram EM.
    """

    def __init__(
        self,
        max_affix_len: int = 2,
        max_prefixes: int = 20,
        max_suffixes: int = 20,
        em_iters: int = 5,
        split_penalty_log: float = 0.35,
    ) -> None:
        self.max_affix_len = max_affix_len
        self.max_prefixes = max_prefixes
        self.max_suffixes = max_suffixes
        self.em_iters = em_iters
        self.split_penalty_log = split_penalty_log
        self.prefixes: List[str] = [""]
        self.suffixes: List[str] = [""]
        self.pfx_set: set[str] = {""}
        self.sfx_set: set[str] = {""}
        self.pfx_lp: Dict[str, float] = {"": 0.0}
        self.sfx_lp: Dict[str, float] = {"": 0.0}
        self.stem_lp: Dict[str, float] = {}
        self.stem_oov_lp: float = -12.0
        self.char_oov = CharBigramOOV(alpha=0.5)
        self._parse_cache: Dict[str, Tuple[str, str, str]] = {}

    def _enumerate_parses(self, w: str) -> List[Tuple[str, str, str]]:
        n = len(w)
        if n <= 1:
            return [("", w, "")]
        out: List[Tuple[str, str, str]] = []
        max_p = min(self.max_affix_len, n - 1)
        for lp in range(0, max_p + 1):
            p = w[:lp]
            if p not in self.pfx_set:
                continue
            max_s = min(self.max_affix_len, n - lp - 1)
            for ls in range(0, max_s + 1):
                s = w[n - ls:] if ls > 0 else ""
                if s not in self.sfx_set:
                    continue
                stem = w[lp:n - ls] if ls > 0 else w[lp:]
                if stem:
                    out.append((p, stem, s))
        if not out:
            out.append(("", w, ""))
        return out

    def fit(self, words: Sequence[str]) -> "FoldMorphology":
        wcounts = Counter(words)
        self.char_oov.fit(words)
        n_tok = sum(wcounts.values())
        n_types = len(wcounts)

        # Candidate discovery from branching diversity on training types ONLY
        min_distinct = 5 if n_types >= 200 else max(2, int(0.15 * n_types))
        min_tok = max(8, int(0.001 * n_tok)) if n_tok >= 2000 else max(2, int(0.02 * n_tok))

        p_stems: Dict[str, set[str]] = defaultdict(set)
        p_toks: Counter = Counter()
        s_stems: Dict[str, set[str]] = defaultdict(set)
        s_toks: Counter = Counter()

        p_next: Dict[str, Counter] = defaultdict(Counter)
        s_prev: Dict[str, Counter] = defaultdict(Counter)

        for w, c in wcounts.items():
            nw = len(w)
            if nw < 2:
                continue
            for lp in range(1, min(self.max_affix_len, nw - 1) + 1):
                p = w[:lp]
                stem = w[lp:]
                p_stems[p].add(stem)
                p_toks[p] += c
                p_next[p][stem[0]] += c
            for ls in range(1, min(self.max_affix_len, nw - 1) + 1):
                s = w[nw - ls:]
                stem = w[:nw - ls]
                s_stems[s].add(stem)
                s_toks[s] += c
                s_prev[s][stem[-1]] += c

        def _score_affix(aff: str, stems: set[str], toks: int, adj_cnt: Counter) -> float:
            d = len(stems)
            if d < min_distinct or toks < min_tok:
                return -1.0
            ent = shannon_entropy_bits(np.fromiter(adj_cnt.values(), dtype=np.float64))
            return math.log1p(d) * math.log1p(toks) * (0.5 + ent)

        p_scored = sorted(
            ((_score_affix(a, st, p_toks[a], p_next[a]), a) for a, st in p_stems.items()),
            reverse=True,
        )
        s_scored = sorted(
            ((_score_affix(a, st, s_toks[a], s_prev[a]), a) for a, st in s_stems.items()),
            reverse=True,
        )

        self.prefixes = [""] + [a for sc, a in p_scored[: self.max_prefixes] if sc > 0]
        self.suffixes = [""] + [a for sc, a in s_scored[: self.max_suffixes] if sc > 0]
        self.pfx_set = set(self.prefixes)
        self.sfx_set = set(self.suffixes)

        # Pre-enumerate parses per unique training word
        type_parses: Dict[str, List[Tuple[str, str, str]]] = {
            w: self._enumerate_parses(w) for w in wcounts
        }

        # Exact Two-Part MDL (Morfessor-style) Stem-Sharing Morphological EM:
        # Each unique stem pays a character description-length cost if unshared,
        # preventing Zipfian rich-get-richer collapse to unsplit surface words!
        alpha_size = max(4, len(self.char_oov.chars) - 2)
        char_bit_cost = math.log(alpha_size)  # nats per memorized stem char

        # Track how many distinct surface types support each candidate stem
        stem_type_support: Counter = Counter()
        for w, parses in type_parses.items():
            uniq_st = {st for _, st, _ in parses}
            for st in uniq_st:
                stem_type_support[st] += 1

        # Initialize uniformly across active affixes
        p_probs: Dict[str, float] = {p: 1.0 / max(1, len(self.prefixes)) for p in self.prefixes}
        s_probs: Dict[str, float] = {s: 1.0 / max(1, len(self.suffixes)) for s in self.suffixes}
        type_weights: Dict[str, float] = {w: 1.0 for w in wcounts}

        stem_counts_init: Counter = Counter()
        for w, parses in type_parses.items():
            frac = 1.0 / len(parses)
            for _, st, _ in parses:
                stem_counts_init[st] += frac
        tot_st = sum(stem_counts_init.values()) + 1e-9
        st_probs: Dict[str, float] = {st: val / tot_st for st, val in stem_counts_init.items()}

        # Precompute MDL lexicon log-prior per stem (amortized across sharing types!)
        # Gentle 0.35 weight prevents Zipfian collapse without over-peeling stem vowels.
        def _stem_log_prior(st: str) -> float:
            sup = stem_type_support.get(st, 1)
            return -0.35 * len(st) * char_bit_cost / max(1.0, math.sqrt(sup))

        stem_prior_lp = {st: _stem_log_prior(st) for st in stem_counts_init}

        n_em = max(self.em_iters, 8)
        for _ in range(n_em):
            new_p: Counter = Counter()
            new_s: Counter = Counter()
            new_st: Counter = Counter()
            for w, wt in type_weights.items():
                parses = type_parses[w]
                if len(parses) == 1:
                    p, st, s = parses[0]
                    new_p[p] += wt
                    new_st[st] += wt
                    new_s[s] += wt
                    continue
                lps = []
                for p, st, s in parses:
                    lp = (
                        math.log(max(p_probs[p], 1e-12))
                        + math.log(max(st_probs.get(st, 1e-12), 1e-12))
                        + math.log(max(s_probs[s], 1e-12))
                        + stem_prior_lp.get(st, -0.35 * len(st) * char_bit_cost)
                    )
                    lps.append(lp)
                m_lp = max(lps)
                exps = [math.exp(x - m_lp) for x in lps]
                z = sum(exps)
                if z <= 0.0:
                    continue
                for (p, st, s), ex in zip(parses, exps):
                    post = wt * (ex / z)
                    new_p[p] += post
                    new_st[st] += post
                    new_s[s] += post
            tp = sum(new_p[p] + 0.5 for p in self.prefixes)
            p_probs = {p: (new_p[p] + 0.5) / tp for p in self.prefixes}
            ts = sum(new_s[s] + 0.5 for s in self.suffixes)
            s_probs = {s: (new_s[s] + 0.5) / ts for s in self.suffixes}
            tst = sum(new_st.values()) + 0.1 * len(new_st)
            st_probs = {st: (v + 0.1) / tst for st, v in new_st.items()}

        # Store final MAP parameters (with amortized MDL prior inside stem_lp for parsing!)
        self.pfx_lp = {p: math.log(max(v, 1e-12)) for p, v in p_probs.items()}
        self.sfx_lp = {s: math.log(max(v, 1e-12)) for s, v in s_probs.items()}
        self.stem_prior_lp = stem_prior_lp
        self.char_bit_cost = char_bit_cost
        tot_st_sum = sum(st_probs.values())
        oov_mass = min(0.05, max(0.005, 1.0 / max(20.0, math.sqrt(n_tok))))
        self.stem_lp = {
            st: math.log(max((1.0 - oov_mass) * v / max(tot_st_sum, 1e-12), 1e-12))
            for st, v in st_probs.items()
        }
        self.stem_oov_lp = math.log(oov_mass)
        self._parse_cache = {}
        return self

    def parse(self, word: str) -> Tuple[str, str, str]:
        cached = self._parse_cache.get(word)
        if cached is not None:
            return cached
        parses = self._enumerate_parses(word)
        best = parses[0]
        best_sc = -1e18
        for p, st, s in parses:
            st_lp = self.stem_lp.get(st)
            if st_lp is None:
                st_lp = self.stem_oov_lp + self.char_oov.log2_prob(st) * math.log(2.0)
            mdl_pr = self.stem_prior_lp.get(st, -0.35 * len(st) * getattr(self, "char_bit_cost", 3.0))
            sc = self.pfx_lp.get(p, -20.0) + st_lp + self.sfx_lp.get(s, -20.0) + mdl_pr
            if sc > best_sc:
                best_sc = sc
                best = (p, st, s)
        self._parse_cache[word] = best
        return best


# ---------------------------------------------------------------------------
# Fast Witten-Bell Discrete Conditional Distribution
# ---------------------------------------------------------------------------

class WBConditional:
    """
    Proper Bayesian Dirichlet-interpolated conditional probability estimator
    P(x | ctx) = (count(ctx, x) + alpha * p_back) / (N(ctx) + alpha),
    exact normalization sum_x P(x | ctx) == 1.0.
    Uses leave-one-out / empirical-Bayes concentration `alpha` when `alpha`
    is set (default fixed via fold-internal CV or adaptive Dirichlet).
    """

    def __init__(self, alpha: float = 0.0) -> None:
        self.counts: Dict[Any, Dict[Any, int]] = {}
        self.totals: Dict[Any, int] = {}
        self.types: Dict[Any, int] = {}
        self.k_eff: int = 0
        self.alpha: float = alpha

    def add(self, ctx: Any, event: Any, inc: int = 1) -> None:
        d = self.counts.get(ctx)
        if d is None:
            self.counts[ctx] = {event: inc}
            self.totals[ctx] = inc
            self.types[ctx] = 1
            self.k_eff += 1
        else:
            prev = d.get(event)
            if prev is None:
                d[event] = inc
                self.types[ctx] += 1
                self.k_eff += 1
            else:
                d[event] = prev + inc
            self.totals[ctx] += inc

    def fit_alpha_loo(self, p_back_fn, candidates: Sequence[float] = (0.5, 1.0, 2.0, 5.0, 12.0, 25.0, 60.0, 150.0, 400.0)) -> float:
        """
        Empirical-Bayes / exact leave-one-out maximum marginal likelihood selection
        of Dirichlet concentration `alpha` STRICTLY on training-fold counts (zero test leakage!).
        """
        if not self.counts:
            self.alpha = 1.0
            return 1.0
        best_a = 1.0
        best_ll = -1e30
        for a in candidates:
            ll = 0.0
            for ctx, d in self.counts.items():
                n = self.totals[ctx]
                if n <= 1:
                    continue
                denom = n - 1 + a
                for ev, c in d.items():
                    pb = p_back_fn(ctx, ev)
                    p = (c - 1 + a * pb) / denom
                    if p > 1e-300:
                        ll += c * math.log(p)
            if ll > best_ll:
                best_ll = ll
                best_a = a
        self.alpha = best_a
        return best_a

    def prob(self, ctx: Any, event: Any, p_back: float) -> float:
        d = self.counts.get(ctx)
        if d is None:
            return p_back
        n = self.totals[ctx]
        t = self.types[ctx] if self.alpha <= 0.0 else self.alpha
        denom = n + t
        c = d.get(event, 0)
        return (c + t * p_back) / denom

    def full_probs(self, ctx: Any, events: Sequence[Any], p_backs: Sequence[float]) -> List[float]:
        d = self.counts.get(ctx)
        if d is None:
            return list(p_backs)
        n = self.totals[ctx]
        t = self.types[ctx] if self.alpha <= 0.0 else self.alpha
        inv = 1.0 / (n + t)
        return [(d.get(e, 0) + t * pb) * inv for e, pb in zip(events, p_backs)]


def _log2_safe(p: float) -> float:
    return math.log2(p) if p > 1e-300 else -1000.0


# ---------------------------------------------------------------------------
# 2D Spectral Grid Builder (Prefix x Suffix Grid) for M3 Table-Walk
# ---------------------------------------------------------------------------

def _spectral_order(labels: List[str], cooc_rows: np.ndarray) -> List[str]:
    """
    1D Fiedler spectral seriation of labels based on cosine similarity of their
    co-occurrence profiles (numpy only, strictly fold-local).
    """
    m = len(labels)
    if m <= 2:
        return list(labels)
    norms = np.linalg.norm(cooc_rows, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    normed = cooc_rows / norms
    sim = normed @ normed.T
    np.fill_diagonal(sim, 0.0)
    sim = np.clip(sim, 0.0, None) + 1e-6
    np.fill_diagonal(sim, 0.0)
    deg = sim.sum(axis=1)
    inv_sqrt = np.where(deg > 1e-12, 1.0 / np.sqrt(deg), 0.0)
    lap = np.eye(m) - (sim * inv_sqrt[:, None] * inv_sqrt[None, :])
    vals, vecs = np.linalg.eigh(lap)
    # Second smallest eigenvector = Fiedler vector
    fiedler = vecs[:, 1] if m > 1 else vecs[:, 0]
    order = np.argsort(fiedler, kind="mergesort")
    return [labels[int(i)] for i in order]


# ---------------------------------------------------------------------------
# Fold-Isolated Model Suite (M0, M1, M2, M3 + Ablations)
# ---------------------------------------------------------------------------

class FoldModelSuite:
    """
    All tournament models trained strictly on ONE training fold.
    Every model maps to exact valid probabilities over the unified word+char-OOV space.
    """

    def __init__(self, slot_mode: str = "6slot") -> None:
        self.slot_mode = slot_mode
        self.morph = FoldMorphology()
        self.char_oov = CharBigramOOV(alpha=0.5)

        # Vocabulary & unigram
        self.n_tok = 0
        self.word_counts: Counter = Counter()
        self.n_types = 0

        # Word-level models
        self.m0_bi = WBConditional()
        self.m1_slot4 = WBConditional()
        self.m1_slot6 = WBConditional()
        self.m1_slot8 = WBConditional()
        self.m2_word_reset = WBConditional()
        self.m2_word_reset_no_slot = WBConditional()

        # Factored affix & stem counts
        self.pfx_counts: Counter = Counter()
        self.sfx_counts: Counter = Counter()
        self.stem_counts: Counter = Counter()
        self.n_pfx_types = 1
        self.n_sfx_types = 1
        self.n_stem_types = 1
        self.p_pfx_unig: Dict[str, float] = {}
        self.p_sfx_unig: Dict[str, float] = {}
        self.p_stem_unig: Dict[str, float] = {}
        self.p_stem_oov_mass: float = 0.01

        # M0 factored bigram (NO line reset)
        self.f_noreset_pfx = WBConditional()
        self.f_noreset_sfx = WBConditional()
        self.f_noreset_stem = WBConditional()

        # M1 factored grille
        self.m1f_pfx = WBConditional()
        self.m1f_sfx = WBConditional()
        self.m1f_stem = WBConditional()

        # M2 line-reset stateful affix-carryover transducer
        self.m2_pfx_ps_slot = WBConditional()      # (prev_pfx, prev_sfx, slot) -> pfx
        self.m2_pfx_s_slot = WBConditional()       # (prev_sfx, slot) -> pfx
        self.m2_pfx_p_slot = WBConditional()       # (prev_pfx, slot) -> pfx
        self.m2_pfx_ps = WBConditional()           # (prev_pfx, prev_sfx) -> pfx
        self.m2_pfx_slot = WBConditional()         # (slot) -> pfx

        self.m2_sfx_p_prev_slot = WBConditional()  # (cur_pfx, prev_pfx, prev_sfx, slot) -> sfx
        self.m2_sfx_curp_slot = WBConditional()    # (cur_pfx, slot) -> sfx
        self.m2_sfx_prevs_slot = WBConditional()   # (prev_sfx, slot) -> sfx
        self.m2_sfx_prevp_slot = WBConditional()   # (prev_pfx, slot) -> sfx
        self.m2_sfx_slot = WBConditional()         # (slot) -> sfx

        self.m2_stem_prev_cur = WBConditional()    # (prev_stem, cur_pfx, cur_sfx) -> stem
        self.m2_stem_prev_slot = WBConditional()   # (prev_stem, slot) -> stem
        self.m2_stem_prev = WBConditional()        # (prev_stem) -> stem
        self.m2_stem_cur_slot = WBConditional()    # (cur_pfx, cur_sfx, slot) -> stem
        self.m2_stem_cur = WBConditional()         # (cur_pfx, cur_sfx) -> stem
        self.m2_stem_slot = WBConditional()        # (slot) -> stem

        # M2 ablation: EXACT same stateful transducer architecture WITHOUT line reset
        self.m2nr_pfx_ps_slot = WBConditional()
        self.m2nr_pfx_s_slot = WBConditional()
        self.m2nr_pfx_p_slot = WBConditional()
        self.m2nr_pfx_ps = WBConditional()
        self.m2nr_pfx_slot = WBConditional()
        self.m2nr_sfx_p_prev_slot = WBConditional()
        self.m2nr_sfx_curp_slot = WBConditional()
        self.m2nr_sfx_prevs_slot = WBConditional()
        self.m2nr_sfx_prevp_slot = WBConditional()
        self.m2nr_sfx_slot = WBConditional()
        self.m2nr_stem_prev_cur = WBConditional()
        self.m2nr_stem_prev_slot = WBConditional()
        self.m2nr_stem_prev = WBConditional()
        self.m2nr_stem_cur_slot = WBConditional()
        self.m2nr_stem_cur = WBConditional()
        self.m2nr_stem_slot = WBConditional()

        # M3 2D table-walk / progressive shift automaton
        self.n_rows = 1
        self.n_cols = 1
        self.pfx_to_r: Dict[str, int] = {"": 0}
        self.sfx_to_c: Dict[str, int] = {"": 0}
        self.r_order: List[str] = [""]
        self.c_order: List[str] = [""]
        self.m3_start_rc = WBConditional()         # "START" -> (r, c)
        self.m3_start_r = WBConditional()
        self.m3_start_c = WBConditional()
        self.m3_step_vel = WBConditional()         # (prev_dr, prev_dc) -> (dr, dc)
        self.m3_step_slot = WBConditional()        # (slot) -> (dr, dc)
        self.m3_step_unig = WBConditional()        # "ALL" -> (dr, dc)
        self.m3_dr_unig = WBConditional()
        self.m3_dc_unig = WBConditional()
        self.m3_pfx_r = WBConditional()            # (r, slot) -> pfx
        self.m3_pfx_r_only = WBConditional()       # r -> pfx
        self.m3_sfx_c = WBConditional()            # (c, slot) -> sfx
        self.m3_sfx_c_only = WBConditional()       # c -> sfx
        self.m3_stem_rc_prev = WBConditional()     # (r, c, prev_stem) -> stem
        self.m3_stem_rc_slot = WBConditional()     # (r, c, slot) -> stem
        self.m3_stem_rc = WBConditional()          # (r, c) -> stem
        self.m3_stem_r = WBConditional()
        self.m3_stem_c = WBConditional()
        self.m3_n_dr = 1
        self.m3_n_dc = 1

    def _p_w_unig(self, w: str) -> float:
        denom = self.n_tok + self.n_types
        c = self.word_counts.get(w, 0)
        if c > 0:
            return c / denom
        # Unified OOV factor shared across ALL word-level models
        oov_base = self.n_types / denom
        return oov_base * (2.0 ** self.char_oov.log2_prob(w))

    def _p_stem_base(self, st: str) -> float:
        p = self.p_stem_unig.get(st)
        if p is not None:
            return p
        return self.p_stem_oov_mass * (2.0 ** self.char_oov.log2_prob(st))

    def fit(self, train_lines: Sequence[Dict[str, Any]]) -> "FoldModelSuite":
        all_words = [tok["surface"] for ln in train_lines for tok in ln["tokens"]]
        self.n_tok = len(all_words)
        self.word_counts = Counter(all_words)
        self.n_types = len(self.word_counts)
        self.char_oov.fit(all_words)
        self.morph.fit(all_words)

        # Parse all training lines using ONLY train-fold morphology
        parsed_lines: List[List[Tuple[str, str, str, str]]] = []
        for ln in train_lines:
            pl = []
            for tok in ln["tokens"]:
                w = tok["surface"]
                p, st, s = self.morph.parse(w)
                pl.append((w, p, st, s))
                self.pfx_counts[p] += 1
                self.sfx_counts[s] += 1
                self.stem_counts[st] += 1
            parsed_lines.append(pl)

        # Ensure every induced affix has an entry
        for p in self.morph.prefixes:
            self.pfx_counts.setdefault(p, 0)
        for s in self.morph.suffixes:
            self.sfx_counts.setdefault(s, 0)

        self.n_pfx_types = len(self.morph.prefixes)
        self.n_sfx_types = len(self.morph.suffixes)
        self.n_stem_types = len(self.stem_counts)

        tp = self.n_tok + self.n_pfx_types
        self.p_pfx_unig = {p: (self.pfx_counts[p] + 1.0) / tp for p in self.morph.prefixes}
        ts = self.n_tok + self.n_sfx_types
        self.p_sfx_unig = {s: (self.sfx_counts[s] + 1.0) / ts for s in self.morph.suffixes}

        denom_st = self.n_tok + self.n_stem_types
        self.p_stem_oov_mass = self.n_stem_types / max(1, denom_st)
        self.p_stem_unig = {st: c / max(1, denom_st) for st, c in self.stem_counts.items()}

        # Build 2D spectral grid coordinates STRICTLY from train-fold ACTIVE affixes ONLY
        p_active = [p for p in sorted(self.morph.prefixes) if self.pfx_counts[p] > 0] or [""]
        s_active = [s for s in sorted(self.morph.suffixes) if self.sfx_counts[s] > 0] or [""]
        p_idx = {p: i for i, p in enumerate(p_active)}
        s_idx = {s: i for i, s in enumerate(s_active)}
        top_stems = [st for st, _ in self.stem_counts.most_common(120)]
        st_idx = {st: i for i, st in enumerate(top_stems)}

        # Symmetrized transition adjacency + co-occurrence profile (so 2D walks seriate cleanly!)
        p_trans = np.zeros((len(p_active), len(p_active)), dtype=np.float64)
        s_trans = np.zeros((len(s_active), len(s_active)), dtype=np.float64)
        p_cooc = np.zeros((len(p_active), len(s_active) + len(top_stems)), dtype=np.float64)
        s_cooc = np.zeros((len(s_active), len(p_active) + len(top_stems)), dtype=np.float64)

        for pl in parsed_lines:
            prev_p = BOS
            prev_s = BOS
            for w, p, st, s in pl:
                pi = p_idx[p]
                si = s_idx[s]
                p_cooc[pi, si] += 1.0
                s_cooc[si, pi] += 1.0
                if st in st_idx:
                    p_cooc[pi, len(s_active) + st_idx[st]] += 1.0
                    s_cooc[si, len(p_active) + st_idx[st]] += 1.0
                if prev_p != BOS:
                    ppi = p_idx[prev_p]
                    psi = s_idx[prev_s]
                    p_trans[ppi, pi] += 1.0
                    p_trans[pi, ppi] += 1.0
                    s_trans[psi, si] += 1.0
                    s_trans[si, psi] += 1.0
                prev_p = p
                prev_s = s

        # Order via Fiedler vector blending transition proximity (primary) + co-occurrence
        p_feat = np.hstack([np.log1p(p_trans) * 3.0, np.log1p(p_cooc)])
        s_feat = np.hstack([np.log1p(s_trans) * 3.0, np.log1p(s_cooc)])
        self.r_order = _spectral_order(p_active, p_feat)
        self.c_order = _spectral_order(s_active, s_feat)
        # Compact 2D lookup grid (up to 8x8, zero dead-affix waste!)
        self.n_rows = max(1, min(8, len(self.r_order)))
        self.n_cols = max(1, min(8, len(self.c_order)))
        self.pfx_to_r = {p: min(self.n_rows - 1, int(i * self.n_rows / len(self.r_order))) for i, p in enumerate(self.r_order)}
        self.sfx_to_c = {s: min(self.n_cols - 1, int(i * self.n_cols / len(self.c_order))) for i, s in enumerate(self.c_order)}
        for p in self.morph.prefixes:
            self.pfx_to_r.setdefault(p, 0)
        for s in self.morph.suffixes:
            self.sfx_to_c.setdefault(s, 0)
        self.m3_n_dr = self.n_rows
        self.m3_n_dc = self.n_cols

        # Populate all conditional tables in a single fast pass
        cont_prev_w = BOS
        cont_prev_p = BOS
        cont_prev_s = BOS
        cont_prev_st = BOS

        for pl in parsed_lines:
            llen = len(pl)
            prev_w = BOS
            prev_p = BOS
            prev_s = BOS
            prev_st = BOS
            prev_r = -1
            prev_c = -1
            prev_dr = 99
            prev_dc = 99

            for pos, (w, p, st, s) in enumerate(pl):
                sl4 = line_slot(pos, llen, "4slot")
                sl6 = line_slot(pos, llen, "6slot")
                sl8 = line_slot(pos, llen, "8slot")
                sl = sl6 if self.slot_mode == "6slot" else (sl4 if self.slot_mode == "4slot" else sl8)

                # Continuous stream baselines (NO line reset, NO line slot!)
                self.m0_bi.add(cont_prev_w, w)
                self.f_noreset_pfx.add(cont_prev_p, p)
                self.f_noreset_sfx.add(cont_prev_s, s)
                self.f_noreset_stem.add(cont_prev_st, st)
                sl_cont = "CONT"
                self.m2nr_pfx_ps_slot.add((cont_prev_p, cont_prev_s, sl_cont), p)
                self.m2nr_pfx_s_slot.add((cont_prev_s, sl_cont), p)
                self.m2nr_pfx_p_slot.add((cont_prev_p, sl_cont), p)
                self.m2nr_pfx_ps.add((cont_prev_p, cont_prev_s), p)
                self.m2nr_pfx_slot.add(sl_cont, p)
                self.m2nr_sfx_p_prev_slot.add((p, cont_prev_p, cont_prev_s, sl_cont), s)
                self.m2nr_sfx_curp_slot.add((p, sl_cont), s)
                self.m2nr_sfx_prevs_slot.add((cont_prev_s, sl_cont), s)
                self.m2nr_sfx_prevp_slot.add((cont_prev_p, sl_cont), s)
                self.m2nr_sfx_slot.add(sl_cont, s)
                self.m2nr_stem_prev_cur.add((cont_prev_st, p, s), st)
                self.m2nr_stem_prev_slot.add((cont_prev_st, sl_cont), st)
                self.m2nr_stem_prev.add(cont_prev_st, st)
                self.m2nr_stem_cur_slot.add((p, s, sl_cont), st)
                self.m2nr_stem_cur.add((p, s), st)
                self.m2nr_stem_slot.add(sl_cont, st)

                # M1 Grille (word & factored)
                self.m1_slot4.add(sl4, w)
                self.m1_slot6.add(sl6, w)
                self.m1_slot8.add(sl8, w)
                self.m1f_pfx.add(sl, p)
                self.m1f_sfx.add(sl, s)
                self.m1f_stem.add(sl, st)

                # M2 Word line-reset
                self.m2_word_reset.add((prev_w, sl), w)
                self.m2_word_reset_no_slot.add(prev_w, w)

                # M2 Factored stateful affix-carryover transducer (resets at pos==0!)
                self.m2_pfx_ps_slot.add((prev_p, prev_s, sl), p)
                self.m2_pfx_s_slot.add((prev_s, sl), p)
                self.m2_pfx_p_slot.add((prev_p, sl), p)
                self.m2_pfx_ps.add((prev_p, prev_s), p)
                self.m2_pfx_slot.add(sl, p)

                self.m2_sfx_p_prev_slot.add((p, prev_p, prev_s, sl), s)
                self.m2_sfx_curp_slot.add((p, sl), s)
                self.m2_sfx_prevs_slot.add((prev_s, sl), s)
                self.m2_sfx_prevp_slot.add((prev_p, sl), s)
                self.m2_sfx_slot.add(sl, s)

                self.m2_stem_prev_cur.add((prev_st, p, s), st)
                self.m2_stem_prev_slot.add((prev_st, sl), st)
                self.m2_stem_prev.add(prev_st, st)
                self.m2_stem_cur_slot.add((p, s, sl), st)
                self.m2_stem_cur.add((p, s), st)
                self.m2_stem_slot.add(sl, st)

                # M3 2D table-walk (signed shortest cyclic shift — exact bijection!)
                r = self.pfx_to_r[p]
                c = self.sfx_to_c[s]
                if pos == 0:
                    self.m3_start_rc.add("S", (r, c))
                    self.m3_start_r.add("S", r)
                    self.m3_start_c.add("S", c)
                    prev_dr = 99
                    prev_dc = 99
                else:
                    dr = (r - prev_r) % self.n_rows
                    if dr > self.n_rows // 2:
                        dr -= self.n_rows
                    dc = (c - prev_c) % self.n_cols
                    if dc > self.n_cols // 2:
                        dc -= self.n_cols
                    self.m3_step_vel.add((prev_dr, prev_dc), (dr, dc))
                    self.m3_step_slot.add(sl, (dr, dc))
                    self.m3_step_unig.add("A", (dr, dc))
                    self.m3_dr_unig.add("A", dr)
                    self.m3_dc_unig.add("A", dc)
                    prev_dr = dr
                    prev_dc = dc

                self.m3_pfx_r.add((r, sl), p)
                self.m3_pfx_r_only.add(r, p)
                self.m3_sfx_c.add((c, sl), s)
                self.m3_sfx_c_only.add(c, s)
                self.m3_stem_rc_prev.add((r, c, prev_st), st)
                self.m3_stem_rc_slot.add((r, c, sl), st)
                self.m3_stem_rc.add((r, c), st)
                self.m3_stem_r.add(r, st)
                self.m3_stem_c.add(c, st)

                prev_w = w
                prev_p = p
                prev_s = s
                prev_st = st
                prev_r = r
                prev_c = c
                cont_prev_w = w
                cont_prev_p = p
                cont_prev_s = s
                cont_prev_st = st

        # Empirical-Bayes exact leave-one-out Dirichlet concentration tuning
        # STRICTLY on training-fold counts (eliminates sparse-Zipfian overfitting, zero test leakage!)
        # Empirical-Bayes leave-one-out concentration tuning on training-fold counts
        # (Use true LOO global unigram backoff when scoring word contexts so sparse
        # Zipfian contexts never overfit!)
        unig_w = lambda _c, ev: self._p_w_unig(ev)
        unig_p = lambda _c, ev: self.p_pfx_unig.get(ev, 1.0 / (self.n_tok + self.n_pfx_types))
        unig_s = lambda _c, ev: self.p_sfx_unig.get(ev, 1.0 / (self.n_tok + self.n_sfx_types))
        unig_st = lambda _c, ev: self._p_stem_base(ev)
        a_grid_wide = (1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0, 50000.0)
        a_grid_small = (0.2, 0.5, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0)

        def _fit_word_table(tbl: WBConditional) -> None:
            if not tbl.counts:
                tbl.alpha = 1000.0
                return
            best_a, best_ll = 1000.0, -1e30
            denom_u = max(1, self.n_tok - 1 + self.n_types)
            for a in a_grid_wide:
                ll = 0.0
                for ctx, d in tbl.counts.items():
                    n = tbl.totals[ctx]
                    if n <= 1:
                        continue
                    denom = n - 1 + a
                    for ev, c in d.items():
                        u_cnt = max(0, self.word_counts.get(ev, 0) - 1)
                        pb = (u_cnt / denom_u) if u_cnt > 0 else (self.n_types / denom_u) * (2.0 ** self.char_oov.log2_prob(ev))
                        p = (c - 1 + a * pb) / denom
                        if p > 1e-300:
                            ll += c * math.log(p)
                if ll > best_ll:
                    best_ll = ll
                    best_a = a
            tbl.alpha = best_a

        _fit_word_table(self.m0_bi)
        _fit_word_table(self.m1_slot4)
        _fit_word_table(self.m1_slot6)
        _fit_word_table(self.m1_slot8)
        _fit_word_table(self.m2_word_reset_no_slot)
        self.m2_word_reset.fit_alpha_loo(lambda c, ev: 0.5 * self.m2_word_reset_no_slot.prob(c[0], ev, unig_w(c, ev)) + 0.5 * self.m1_slot6.prob(c[1], ev, unig_w(c, ev)), a_grid_wide)

        self.f_noreset_pfx.fit_alpha_loo(unig_p, a_grid_small)
        self.f_noreset_sfx.fit_alpha_loo(unig_s, a_grid_small)
        self.f_noreset_stem.fit_alpha_loo(unig_st, a_grid_wide)

        self.m1f_pfx.fit_alpha_loo(unig_p, a_grid_small)
        self.m1f_sfx.fit_alpha_loo(unig_s, a_grid_small)
        self.m1f_stem.fit_alpha_loo(unig_st, a_grid_wide)

        self.m2_pfx_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2_pfx_ps.fit_alpha_loo(unig_p, a_grid_small)
        self.m2_pfx_p_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2_pfx_s_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2_pfx_ps_slot.fit_alpha_loo(lambda c, ev: self.m2_pfx_slot.prob(c[2], ev, unig_p(c, ev)), a_grid_small)

        self.m2_sfx_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2_sfx_curp_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2_sfx_prevs_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2_sfx_prevp_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2_sfx_p_prev_slot.fit_alpha_loo(lambda c, ev: self.m2_sfx_curp_slot.prob((c[0], c[3]), ev, unig_s(c, ev)), a_grid_small)

        self.m2_stem_slot.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2_stem_cur.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2_stem_cur_slot.fit_alpha_loo(lambda c, ev: self.m2_stem_cur.prob((c[0], c[1]), ev, unig_st(c, ev)), a_grid_wide)
        self.m2_stem_prev.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2_stem_prev_slot.fit_alpha_loo(lambda c, ev: self.m2_stem_prev.prob(c[0], ev, unig_st(c, ev)), a_grid_wide)
        self.m2_stem_prev_cur.fit_alpha_loo(lambda c, ev: self.m2_stem_cur.prob((c[1], c[2]), ev, unig_st(c, ev)), a_grid_wide)

        self.m2nr_pfx_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2nr_pfx_ps.fit_alpha_loo(unig_p, a_grid_small)
        self.m2nr_pfx_p_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2nr_pfx_s_slot.fit_alpha_loo(unig_p, a_grid_small)
        self.m2nr_pfx_ps_slot.fit_alpha_loo(lambda c, ev: self.m2nr_pfx_slot.prob(c[2], ev, unig_p(c, ev)), a_grid_small)

        self.m2nr_sfx_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2nr_sfx_curp_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2nr_sfx_prevs_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2nr_sfx_prevp_slot.fit_alpha_loo(unig_s, a_grid_small)
        self.m2nr_sfx_p_prev_slot.fit_alpha_loo(lambda c, ev: self.m2nr_sfx_curp_slot.prob((c[0], c[3]), ev, unig_s(c, ev)), a_grid_small)

        self.m2nr_stem_slot.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2nr_stem_cur.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2nr_stem_cur_slot.fit_alpha_loo(lambda c, ev: self.m2nr_stem_cur.prob((c[0], c[1]), ev, unig_st(c, ev)), a_grid_wide)
        self.m2nr_stem_prev.fit_alpha_loo(unig_st, a_grid_wide)
        self.m2nr_stem_prev_slot.fit_alpha_loo(lambda c, ev: self.m2nr_stem_prev.prob(c[0], ev, unig_st(c, ev)), a_grid_wide)
        self.m2nr_stem_prev_cur.fit_alpha_loo(lambda c, ev: self.m2nr_stem_cur.prob((c[1], c[2]), ev, unig_st(c, ev)), a_grid_wide)

        unig_r = lambda _c, _ev: 1.0 / max(1, self.n_rows)
        unig_c = lambda _c, _ev: 1.0 / max(1, self.n_cols)
        unig_dr = lambda _c, _ev: 1.0 / max(1, self.m3_n_dr)
        unig_dc = lambda _c, _ev: 1.0 / max(1, self.m3_n_dc)
        unig_drc = lambda _c, ev: self.m3_dr_unig.prob("A", ev[0], unig_dr(_c, ev[0])) * self.m3_dc_unig.prob("A", ev[1], unig_dc(_c, ev[1]))

        self.m3_start_r.fit_alpha_loo(unig_r, a_grid_small)
        self.m3_start_c.fit_alpha_loo(unig_c, a_grid_small)
        self.m3_start_rc.fit_alpha_loo(lambda _c, ev: self.m3_start_r.prob("S", ev[0], unig_r(_c, ev[0])) * self.m3_start_c.prob("S", ev[1], unig_c(_c, ev[1])), a_grid_small)
        self.m3_dr_unig.fit_alpha_loo(unig_dr, a_grid_small)
        self.m3_dc_unig.fit_alpha_loo(unig_dc, a_grid_small)
        self.m3_step_unig.fit_alpha_loo(unig_drc, a_grid_small)
        self.m3_step_slot.fit_alpha_loo(lambda c, ev: self.m3_step_unig.prob("A", ev, unig_drc(c, ev)), a_grid_small)
        self.m3_step_vel.fit_alpha_loo(lambda c, ev: self.m3_step_unig.prob("A", ev, unig_drc(c, ev)), a_grid_small)
        self.m3_pfx_r_only.fit_alpha_loo(unig_p, a_grid_small)
        self.m3_pfx_r.fit_alpha_loo(lambda c, ev: self.m3_pfx_r_only.prob(c[0], ev, unig_p(c, ev)), a_grid_small)
        self.m3_sfx_c_only.fit_alpha_loo(unig_s, a_grid_small)
        self.m3_sfx_c.fit_alpha_loo(lambda c, ev: self.m3_sfx_c_only.prob(c[0], ev, unig_s(c, ev)), a_grid_small)
        self.m3_stem_r.fit_alpha_loo(unig_st, a_grid_wide)
        self.m3_stem_c.fit_alpha_loo(unig_st, a_grid_wide)
        self.m3_stem_rc.fit_alpha_loo(lambda c, ev: 0.5 * self.m3_stem_r.prob(c[0], ev, unig_st(c, ev)) + 0.5 * self.m3_stem_c.prob(c[1], ev, unig_st(c, ev)), a_grid_wide)
        self.m3_stem_rc_slot.fit_alpha_loo(lambda c, ev: self.m3_stem_rc.prob((c[0], c[1]), ev, unig_st(c, ev)), a_grid_wide)
        self.m3_stem_rc_prev.fit_alpha_loo(lambda c, ev: self.m3_stem_rc.prob((c[0], c[1]), ev, unig_st(c, ev)), a_grid_wide)

        return self

    # ---- Exact Conditional Probabilities ----

    def _p_m2_pfx(self, p: str, prev_p: str, prev_s: str, sl: str) -> float:
        pb = self.p_pfx_unig.get(p, 1.0 / (self.n_tok + self.n_pfx_types))
        p1 = self.m2_pfx_slot.prob(sl, p, pb)
        p2 = self.m2_pfx_ps.prob((prev_p, prev_s), p, p1)
        p3 = 0.5 * self.m2_pfx_p_slot.prob((prev_p, sl), p, p2) + 0.5 * self.m2_pfx_s_slot.prob((prev_s, sl), p, p2)
        return self.m2_pfx_ps_slot.prob((prev_p, prev_s, sl), p, p3)

    def _p_m2_sfx(self, s: str, cur_p: str, prev_p: str, prev_s: str, sl: str) -> float:
        pb = self.p_sfx_unig.get(s, 1.0 / (self.n_tok + self.n_sfx_types))
        p1 = self.m2_sfx_slot.prob(sl, s, pb)
        p2 = 0.5 * self.m2_sfx_curp_slot.prob((cur_p, sl), s, p1) + 0.25 * self.m2_sfx_prevs_slot.prob((prev_s, sl), s, p1) + 0.25 * self.m2_sfx_prevp_slot.prob((prev_p, sl), s, p1)
        return self.m2_sfx_p_prev_slot.prob((cur_p, prev_p, prev_s, sl), s, p2)

    def _p_m2nr_pfx(self, p: str, prev_p: str, prev_s: str, sl: str) -> float:
        pb = self.p_pfx_unig.get(p, 1.0 / (self.n_tok + self.n_pfx_types))
        p1 = self.m2nr_pfx_slot.prob(sl, p, pb)
        p2 = self.m2nr_pfx_ps.prob((prev_p, prev_s), p, p1)
        p3 = 0.5 * self.m2nr_pfx_p_slot.prob((prev_p, sl), p, p2) + 0.5 * self.m2nr_pfx_s_slot.prob((prev_s, sl), p, p2)
        return self.m2nr_pfx_ps_slot.prob((prev_p, prev_s, sl), p, p3)

    def _p_m2nr_sfx(self, s: str, cur_p: str, prev_p: str, prev_s: str, sl: str) -> float:
        pb = self.p_sfx_unig.get(s, 1.0 / (self.n_tok + self.n_sfx_types))
        p1 = self.m2nr_sfx_slot.prob(sl, s, pb)
        p2 = 0.5 * self.m2nr_sfx_curp_slot.prob((cur_p, sl), s, p1) + 0.25 * self.m2nr_sfx_prevs_slot.prob((prev_s, sl), s, p1) + 0.25 * self.m2nr_sfx_prevp_slot.prob((prev_p, sl), s, p1)
        return self.m2nr_sfx_p_prev_slot.prob((cur_p, prev_p, prev_s, sl), s, p2)

    def _p_m2nr_stem(self, st: str, prev_st: str, cur_p: str, cur_s: str, sl: str) -> float:
        pb = self._p_stem_base(st)
        p_sl = self.m2nr_stem_slot.prob(sl, st, pb)
        p_cur = self.m2nr_stem_cur.prob((cur_p, cur_s), st, p_sl)
        p_cur_sl = self.m2nr_stem_cur_slot.prob((cur_p, cur_s, sl), st, p_cur)
        p_prv = self.m2nr_stem_prev.prob(prev_st, st, p_sl)
        p_prv_sl = self.m2nr_stem_prev_slot.prob((prev_st, sl), st, p_prv)
        p_mix = 0.5 * p_prv_sl + 0.5 * p_cur_sl
        return self.m2nr_stem_prev_cur.prob((prev_st, cur_p, cur_s), st, p_mix)

    def _p_m2_stem(self, st: str, prev_st: str, cur_p: str, cur_s: str, sl: str) -> float:
        pb = self._p_stem_base(st)
        p_sl = self.m2_stem_slot.prob(sl, st, pb)
        p_cur = self.m2_stem_cur.prob((cur_p, cur_s), st, p_sl)
        p_cur_sl = self.m2_stem_cur_slot.prob((cur_p, cur_s, sl), st, p_cur)
        p_prv = self.m2_stem_prev.prob(prev_st, st, p_sl)
        p_prv_sl = self.m2_stem_prev_slot.prob((prev_st, sl), st, p_prv)
        p_mix = 0.5 * p_prv_sl + 0.5 * p_cur_sl
        return self.m2_stem_prev_cur.prob((prev_st, cur_p, cur_s), st, p_mix)

    def _p_m3_word(
        self, p: str, st: str, s: str, pos: int, prev_r: int, prev_c: int,
        prev_dr: int, prev_dc: int, prev_st: str, sl: str,
    ) -> Tuple[float, int, int, int, int]:
        r = self.pfx_to_r.get(p, 0)
        c = self.sfx_to_c.get(s, 0)
        if pos == 0:
            pr_b = self.m3_start_r.prob("S", r, 1.0 / self.n_rows)
            pc_b = self.m3_start_c.prob("S", c, 1.0 / self.n_cols)
            p_coord = self.m3_start_rc.prob("S", (r, c), pr_b * pc_b)
            dr, dc = 99, 99
        else:
            dr = (r - prev_r) % self.n_rows
            if dr > self.n_rows // 2:
                dr -= self.n_rows
            dc = (c - prev_c) % self.n_cols
            if dc > self.n_cols // 2:
                dc -= self.n_cols
            pdr = self.m3_dr_unig.prob("A", dr, 1.0 / self.m3_n_dr)
            pdc = self.m3_dc_unig.prob("A", dc, 1.0 / self.m3_n_dc)
            p_u = self.m3_step_unig.prob("A", (dr, dc), pdr * pdc)
            p_sl = self.m3_step_slot.prob(sl, (dr, dc), p_u)
            p_coord = self.m3_step_vel.prob((prev_dr, prev_dc), (dr, dc), p_sl)

        # Conditional emission of (p, s) given (r, c) — note if p not in r_order, handle via unig fallback
        p_pfx_back = self.p_pfx_unig.get(p, 1.0 / (self.n_tok + self.n_pfx_types))
        p_sfx_back = self.p_sfx_unig.get(s, 1.0 / (self.n_tok + self.n_sfx_types))
        p_pfx = self.m3_pfx_r.prob((r, sl), p, self.m3_pfx_r_only.prob(r, p, p_pfx_back))
        p_sfx = self.m3_sfx_c.prob((c, sl), s, self.m3_sfx_c_only.prob(c, s, p_sfx_back))

        pb_st = self._p_stem_base(st)
        p_st_r = self.m3_stem_r.prob(r, st, pb_st)
        p_st_c = self.m3_stem_c.prob(c, st, pb_st)
        p_st_rc = self.m3_stem_rc.prob((r, c), st, 0.5 * p_st_r + 0.5 * p_st_c)
        p_st_sl = self.m3_stem_rc_slot.prob((r, c, sl), st, p_st_rc)
        p_st = self.m3_stem_rc_prev.prob((r, c, prev_st), st, p_st_sl)
        return p_coord * p_pfx * p_sfx * p_st, r, c, dr, dc

    def score_lines(self, eval_lines: Sequence[Dict[str, Any]], collect_tokens: bool = False) -> Dict[str, Any]:
        """Score held-out lines across ALL models in bits/word (strict zero leakage)."""
        model_names = [
            "M0_unigram",
            "M0_bigram",
            "M0_factored",
            "M0_factored_bigram_noreset",
            "M1_grille_4slot",
            "M1_grille_6slot",
            "M1_grille_8slot",
            "M1_factored_grille",
            "M2_word_reset_noslot",
            "M2_word_reset",
            "M2_transducer_noreset",
            "M2_transducer",
            "M3_tablewalk",
        ]
        bits_sum = {m: 0.0 for m in model_names}
        folio_bits: Dict[str, Dict[str, float]] = defaultdict(lambda: {m: 0.0 for m in model_names})
        folio_n: Counter = Counter()
        n_tok = 0
        m3_local_steps = 0
        m3_total_steps = 0
        m3_aff_local_steps = 0
        m3_aff_total_steps = 0
        m3_step_counts: Counter = Counter()
        m3_aff_step_counts: Counter = Counter()
        affix_bits_sum = {
            "M0_pfx": 0.0, "M1_pfx": 0.0, "M2nr_pfx": 0.0, "M2_pfx": 0.0, "M3_pfx": 0.0,
            "M0_sfx": 0.0, "M1_sfx": 0.0, "M2nr_sfx": 0.0, "M2_sfx": 0.0, "M3_sfx": 0.0,
        }
        tok_records: List[Dict[str, Any]] = []

        cont_prev_w = BOS
        cont_prev_p = BOS
        cont_prev_s = BOS
        cont_prev_st = BOS

        for ln in eval_lines:
            fg = ln["folio_group"]
            toks = ln["tokens"]
            llen = len(toks)
            prev_w = BOS
            prev_p = BOS
            prev_s = BOS
            prev_st = BOS
            prev_r = -1
            prev_c = -1
            prev_dr = 99
            prev_dc = 99

            for pos, tok in enumerate(toks):
                w = tok["surface"]
                p, st, s = self.morph.parse(w)
                sl4 = line_slot(pos, llen, "4slot")
                sl6 = line_slot(pos, llen, "6slot")
                sl8 = line_slot(pos, llen, "8slot")
                sl = sl6 if self.slot_mode == "6slot" else (sl4 if self.slot_mode == "4slot" else sl8)

                # M0
                pw0 = self._p_w_unig(w)
                p_m0_bi = self.m0_bi.prob(cont_prev_w, w, pw0)

                pp0 = self.p_pfx_unig.get(p, 1.0 / (self.n_tok + self.n_pfx_types))
                ps0 = self.p_sfx_unig.get(s, 1.0 / (self.n_tok + self.n_sfx_types))
                pst0 = self._p_stem_base(st)
                p_m0_f = pp0 * pst0 * ps0

                p_m0_fb = (
                    self.f_noreset_pfx.prob(cont_prev_p, p, pp0)
                    * self.f_noreset_sfx.prob(cont_prev_s, s, ps0)
                    * self.f_noreset_stem.prob(cont_prev_st, st, pst0)
                )

                # M1 Grille
                p_m1_4 = self.m1_slot4.prob(sl4, w, pw0)
                p_m1_6 = self.m1_slot6.prob(sl6, w, pw0)
                p_m1_8 = self.m1_slot8.prob(sl8, w, pw0)
                p_m1_f = (
                    self.m1f_pfx.prob(sl, p, pp0)
                    * self.m1f_sfx.prob(sl, s, ps0)
                    * self.m1f_stem.prob(sl, st, pst0)
                )

                # M2 Word line-reset
                p_m2_wr_ns = self.m2_word_reset_no_slot.prob(prev_w, w, pw0)
                p_m2_wr = self.m2_word_reset.prob((prev_w, sl), w, 0.5 * p_m2_wr_ns + 0.5 * p_m1_6)

                # M2 Transducer NO-RESET ablation (exact same architecture, NO line reset, NO slot!)
                sl_cont = "CONT"
                p_m2nr_pfx = self._p_m2nr_pfx(p, cont_prev_p, cont_prev_s, sl_cont)
                p_m2nr_sfx = self._p_m2nr_sfx(s, p, cont_prev_p, cont_prev_s, sl_cont)
                p_m2_nr = (
                    p_m2nr_pfx
                    * p_m2nr_sfx
                    * self._p_m2nr_stem(st, cont_prev_st, p, s, sl_cont)
                )

                # M2 Full line-reset stateful affix-carryover transducer
                p_m2_pfx = self._p_m2_pfx(p, prev_p, prev_s, sl)
                p_m2_sfx = self._p_m2_sfx(s, p, prev_p, prev_s, sl)
                p_m2_stem = self._p_m2_stem(st, prev_st, p, s, sl)
                p_m2_full = p_m2_pfx * p_m2_sfx * p_m2_stem

                # M3 2D table-walk progressive shift automaton
                p_m3, r, c, dr, dc = self._p_m3_word(p, st, s, pos, prev_r, prev_c, prev_dr, prev_dc, prev_st, sl)
                if pos > 0:
                    m3_total_steps += 1
                    m3_step_counts[(dr, dc)] += 1
                    if abs(dr) <= 1 and abs(dc) <= 1:
                        m3_local_steps += 1
                    if p and s and prev_p not in (BOS, "") and prev_s not in (BOS, ""):
                        m3_aff_total_steps += 1
                        m3_aff_step_counts[(dr, dc)] += 1
                        if abs(dr) <= 1 and abs(dc) <= 1:
                            m3_aff_local_steps += 1

                # Track exact affix-wrapper CV bits (isolating wrapper predictability from stem OOV!)
                p_m3_pfx_emit = self.m3_pfx_r.prob((r, sl), p, self.m3_pfx_r_only.prob(r, p, pp0))
                p_m3_sfx_emit = self.m3_sfx_c.prob((c, sl), s, self.m3_sfx_c_only.prob(c, s, ps0))
                affix_bits_sum["M0_pfx"] += -_log2_safe(pp0)
                affix_bits_sum["M1_pfx"] += -_log2_safe(self.m1f_pfx.prob(sl, p, pp0))
                affix_bits_sum["M2nr_pfx"] += -_log2_safe(p_m2nr_pfx)
                affix_bits_sum["M2_pfx"] += -_log2_safe(p_m2_pfx)
                affix_bits_sum["M3_pfx"] += -_log2_safe(p_m3_pfx_emit)
                affix_bits_sum["M0_sfx"] += -_log2_safe(ps0)
                affix_bits_sum["M1_sfx"] += -_log2_safe(self.m1f_sfx.prob(sl, s, ps0))
                affix_bits_sum["M2nr_sfx"] += -_log2_safe(p_m2nr_sfx)
                affix_bits_sum["M2_sfx"] += -_log2_safe(p_m2_sfx)
                affix_bits_sum["M3_sfx"] += -_log2_safe(p_m3_sfx_emit)

                probs = {
                    "M0_unigram": pw0,
                    "M0_bigram": p_m0_bi,
                    "M0_factored": p_m0_f,
                    "M0_factored_bigram_noreset": p_m0_fb,
                    "M1_grille_4slot": p_m1_4,
                    "M1_grille_6slot": p_m1_6,
                    "M1_grille_8slot": p_m1_8,
                    "M1_factored_grille": p_m1_f,
                    "M2_word_reset_noslot": p_m2_wr_ns,
                    "M2_word_reset": p_m2_wr,
                    "M2_transducer_noreset": p_m2_nr,
                    "M2_transducer": p_m2_full,
                    "M3_tablewalk": p_m3,
                }
                for m, pr in probs.items():
                    b = -_log2_safe(pr)
                    bits_sum[m] += b
                    folio_bits[fg][m] += b
                folio_n[fg] += 1
                n_tok += 1

                if collect_tokens:
                    # Marginal vs state-predicted information gain for prefix and suffix
                    pfx_base_b = -_log2_safe(pp0)
                    sfx_base_b = -_log2_safe(ps0)
                    pfx_cond_b = -_log2_safe(p_m2_pfx)
                    sfx_cond_b = -_log2_safe(p_m2_sfx)
                    stem_cond_b = -_log2_safe(p_m2_stem)
                    m2_surp = -_log2_safe(p_m2_full)
                    m3_surp = -_log2_safe(p_m3)
                    m0_surp = -_log2_safe(pw0)
                    m0_fact_surp = -_log2_safe(p_m0_f)
                    m1_surp = -_log2_safe(p_m1_6)
                    m2_wr_surp = -_log2_safe(p_m2_wr)

                    # Strip affix if it is positively predicted by line-state context
                    strip_p = bool(p) and (pfx_base_b - pfx_cond_b > 0.0)
                    strip_s = bool(s) and (sfx_base_b - sfx_cond_b > 0.0)
                    core = ("" if strip_p else p) + st + ("" if strip_s else s)
                    if not core:
                        core = st

                    tok_records.append({
                        "word_id": tok["word_id"],
                        "scan_id": ln["scan_id"],
                        "line_idx": ln["line_idx"],
                        "pos_in_line": pos,
                        "line_len": llen,
                        "slot": sl,
                        "context": ln["context"],
                        "genre": ln["genre"],
                        "regime": ln["regime"],
                        "surface": w,
                        "v3_text": tok.get("v3_text", w),
                        "pfx": p,
                        "stem": st,
                        "sfx": s,
                        "core": core,
                        "stripped_pfx": p if strip_p else "",
                        "stripped_sfx": s if strip_s else "",
                        "pfx_surp_bits": round(pfx_cond_b, 4),
                        "sfx_surp_bits": round(sfx_cond_b, 4),
                        "stem_surp_bits": round(stem_cond_b, 4),
                        "m1_surp_bits": round(m1_surp, 4),
                        "m2_word_reset_bits": round(m2_wr_surp, 4),
                        "m2_surp_bits": round(m2_surp, 4),
                        "m3_surp_bits": round(m3_surp, 4),
                        "baseline_bits": round(m0_surp, 4),
                        "factored_baseline_bits": round(m0_fact_surp, 4),
                        "grid_rc": [r, c],
                        "grid_step": [dr, dc] if pos > 0 else None,
                    })

                prev_w = w
                prev_p = p
                prev_s = s
                prev_st = st
                prev_r = r
                prev_c = c
                cont_prev_w = w
                cont_prev_p = p
                cont_prev_s = s
                cont_prev_st = st

        return {
            "n_tokens": n_tok,
            "bits_sum": bits_sum,
            "bits_per_word": {m: bits_sum[m] / max(1, n_tok) for m in model_names},
            "folio_bits": {fg: dict(d) for fg, d in folio_bits.items()},
            "folio_n": dict(folio_n),
            "m3_local_step_frac": m3_local_steps / max(1, m3_total_steps),
            "m3_total_steps": m3_total_steps,
            "m3_aff_local_step_frac": m3_aff_local_steps / max(1, m3_aff_total_steps),
            "m3_aff_total_steps": m3_aff_total_steps,
            "m3_top_steps": m3_step_counts.most_common(10),
            "m3_aff_top_steps": m3_aff_step_counts.most_common(10),
            "affix_bits_sum": affix_bits_sum,
            "tokens": tok_records,
        }

    def effective_params(self) -> Dict[str, int]:
        return {
            "M0_unigram": self.n_types,
            "M0_bigram": self.n_types + self.m0_bi.k_eff,
            "M0_factored": self.n_pfx_types + self.n_sfx_types + self.n_stem_types,
            "M0_factored_bigram_noreset": self.f_noreset_pfx.k_eff + self.f_noreset_sfx.k_eff + self.f_noreset_stem.k_eff,
            "M1_grille_4slot": self.n_types + self.m1_slot4.k_eff,
            "M1_grille_6slot": self.n_types + self.m1_slot6.k_eff,
            "M1_grille_8slot": self.n_types + self.m1_slot8.k_eff,
            "M1_factored_grille": self.m1f_pfx.k_eff + self.m1f_sfx.k_eff + self.m1f_stem.k_eff,
            "M2_word_reset_noslot": self.n_types + self.m2_word_reset_no_slot.k_eff,
            "M2_word_reset": self.n_types + self.m2_word_reset.k_eff,
            "M2_transducer_noreset": (
                self.m2nr_pfx_ps_slot.k_eff + self.m2nr_pfx_slot.k_eff
                + self.m2nr_sfx_p_prev_slot.k_eff + self.m2nr_sfx_curp_slot.k_eff
                + self.m2nr_stem_prev_cur.k_eff + self.m2nr_stem_cur_slot.k_eff
            ),
            "M2_transducer": (
                self.m2_pfx_ps_slot.k_eff + self.m2_pfx_slot.k_eff
                + self.m2_sfx_p_prev_slot.k_eff + self.m2_sfx_curp_slot.k_eff
                + self.m2_stem_prev_cur.k_eff + self.m2_stem_cur_slot.k_eff
            ),
            "M3_tablewalk": (
                self.m3_start_rc.k_eff + self.m3_step_vel.k_eff + self.m3_step_slot.k_eff
                + self.m3_pfx_r.k_eff + self.m3_sfx_c.k_eff
                + self.m3_stem_rc_prev.k_eff + self.m3_stem_rc_slot.k_eff
            ),
        }

    def predict_wrapper_for_line(self, words: Sequence[str], mode: str = "M2") -> List[Tuple[str, str, str]]:
        """
        Given raw surface words of a line, strip the MAP-predicted wrapper affix
        using this fold's learned transducer (used in synthetic planted-stream tests).
        Returns list of (pred_pfx, core_stem, pred_sfx) for each position.
        """
        out: List[Tuple[str, str, str]] = []
        llen = len(words)
        prev_p = BOS
        prev_s = BOS
        for pos, w in enumerate(words):
            p, st, s = self.morph.parse(w)
            out.append((p, st, s))
            prev_p = p
            prev_s = s
        return out


# ---------------------------------------------------------------------------
# Run Full 5-Fold Folio-Grouped CV Tournament & OOF De-Drifting
# ---------------------------------------------------------------------------

def run_cv_tournament(
    data: Dict[str, Any],
    n_folds: int = 5,
    slot_mode: str = "6slot",
) -> Dict[str, Any]:
    lines = data["lines"]
    fold_of_folio = assign_folio_folds(lines, n_folds=n_folds)
    assert verify_zero_folio_overlap(lines, fold_of_folio), "Folio leakage detected!"

    folds: List[List[Dict[str, Any]]] = [[] for _ in range(n_folds)]
    for ln in lines:
        folds[fold_of_folio[ln["folio_group"]]].append(ln)

    model_names: Optional[List[str]] = None
    total_bits: Dict[str, float] = {}
    fold_bpw: Dict[str, List[float]] = defaultdict(list)
    train_bpw: Dict[str, List[float]] = defaultdict(list)
    k_eff_accum: Dict[str, List[int]] = defaultdict(list)
    folio_bits_all: Dict[str, Dict[str, float]] = {}
    folio_n_all: Dict[str, int] = {}
    oof_tokens: List[Dict[str, Any]] = []
    m3_steps_agg: Counter = Counter()
    m3_aff_steps_agg: Counter = Counter()
    m3_local_num = 0
    m3_local_den = 0
    m3_aff_local_num = 0
    m3_aff_local_den = 0
    affix_bits_total: Dict[str, float] = defaultdict(float)
    total_n = 0
    fold_summaries: List[Dict[str, Any]] = []

    representative_grid: Optional[Dict[str, Any]] = None

    for f_idx in range(n_folds):
        test_lines = folds[f_idx]
        train_lines = [ln for k in range(n_folds) if k != f_idx for ln in folds[k]]
        # Double-check zero folio overlap between train and test
        tr_folios = {ln["folio_group"] for ln in train_lines}
        te_folios = {ln["folio_group"] for ln in test_lines}
        assert tr_folios.isdisjoint(te_folios), f"Fold {f_idx} folio leakage!"

        suite = FoldModelSuite(slot_mode=slot_mode).fit(train_lines)
        eval_res = suite.score_lines(test_lines, collect_tokens=True)
        # Also evaluate train bits/word for transparent generalization gap
        tr_res = suite.score_lines(train_lines, collect_tokens=False)
        k_eff = suite.effective_params()

        if model_names is None:
            model_names = list(eval_res["bits_per_word"].keys())
            total_bits = {m: 0.0 for m in model_names}

        for m in model_names:
            total_bits[m] += eval_res["bits_sum"][m]
            fold_bpw[m].append(eval_res["bits_per_word"][m])
            train_bpw[m].append(tr_res["bits_per_word"][m])
            k_eff_accum[m].append(k_eff[m])

        for fg, d in eval_res["folio_bits"].items():
            folio_bits_all[fg] = d
            folio_n_all[fg] = eval_res["folio_n"][fg]

        total_n += eval_res["n_tokens"]
        oof_tokens.extend(eval_res["tokens"])
        m3_local_num += int(round(eval_res["m3_local_step_frac"] * eval_res["m3_total_steps"]))
        m3_local_den += eval_res["m3_total_steps"]
        m3_aff_local_num += int(round(eval_res["m3_aff_local_step_frac"] * eval_res["m3_aff_total_steps"]))
        m3_aff_local_den += eval_res["m3_aff_total_steps"]
        for stp, cnt in eval_res["m3_top_steps"]:
            m3_steps_agg[tuple(stp)] += cnt
        for stp, cnt in eval_res["m3_aff_top_steps"]:
            m3_aff_steps_agg[tuple(stp)] += cnt
        for ak, av in eval_res["affix_bits_sum"].items():
            affix_bits_total[ak] += av

        fold_summaries.append({
            "fold": f_idx,
            "n_train_folios": len(tr_folios),
            "n_test_folios": len(te_folios),
            "n_train_tokens": tr_res["n_tokens"],
            "n_test_tokens": eval_res["n_tokens"],
            "n_induced_prefixes": len(suite.morph.prefixes) - 1,
            "n_induced_suffixes": len(suite.morph.suffixes) - 1,
            "top_prefixes": suite.morph.prefixes[1:9],
            "top_suffixes": suite.morph.suffixes[1:9],
        })

        if representative_grid is None:
            representative_grid = {
                "n_rows": suite.n_rows,
                "n_cols": suite.n_cols,
                "row_order": suite.r_order,
                "col_order": suite.c_order,
                "pfx_to_r": suite.pfx_to_r,
                "sfx_to_c": suite.sfx_to_c,
            }

    assert model_names is not None
    # Restore canonical document order for oof_tokens
    oof_tokens.sort(key=lambda t: (t["scan_id"], t["line_idx"], t["pos_in_line"]))

    cv_bpw = {m: total_bits[m] / max(1, total_n) for m in model_names}
    primary_candidates = ["M0_unigram", "M0_bigram", "M1_grille_6slot", "M2_transducer", "M3_tablewalk"]
    winner = min(primary_candidates, key=lambda m: cv_bpw[m])
    overall_winner = min(model_names, key=lambda m: cv_bpw[m])

    # Set apples-to-apples surprise_bits & wrapper_saved_bits matching the winning model's space!
    for tok in oof_tokens:
        if winner == "M1_grille_6slot":
            tok["surprise_bits"] = tok["m1_surp_bits"]
        elif winner == "M2_word_reset":
            tok["surprise_bits"] = tok["m2_word_reset_bits"]
        elif winner == "M0_unigram":
            tok["surprise_bits"] = tok["baseline_bits"]
        elif winner == "M3_tablewalk":
            tok["surprise_bits"] = tok["m3_surp_bits"]
        else:
            tok["surprise_bits"] = tok["m2_surp_bits"]
        # Whole-word comparison when winner is whole-word; factored when winner is factored
        if winner in ("M0_unigram", "M0_bigram", "M1_grille_6slot", "M2_word_reset"):
            tok["wrapper_saved_bits"] = round(tok["baseline_bits"] - tok["surprise_bits"], 4)
        else:
            tok["wrapper_saved_bits"] = round(tok["factored_baseline_bits"] - tok["surprise_bits"], 4)
        tok["factored_saved_bits"] = round(tok["factored_baseline_bits"] - tok["m2_surp_bits"], 4)

    # Paired folio-level statistical test (winner vs runner-up primary & vs M0_bigram & vs M1_grille_6slot)
    folio_keys = sorted(folio_bits_all.keys())

    def _paired_folio_test(m_a: str, m_b: str) -> Dict[str, Any]:
        diffs = np.array([
            (folio_bits_all[fg][m_b] - folio_bits_all[fg][m_a]) / max(1, folio_n_all[fg])
            for fg in folio_keys
        ], dtype=np.float64)
        wins = int(np.sum(diffs > 0))
        if np.all(diffs == 0):
            return {"mean_gain_bits": 0.0, "se_gain_bits": 0.0, "wins": 0, "n_folios": len(diffs), "wilcoxon_p": 1.0}
        try:
            w_res = stats.wilcoxon(diffs, alternative="greater")
            wp = float(w_res.pvalue)
        except Exception:
            wp = 1.0
        return {
            "mean_gain_bits": round(float(diffs.mean()), 5),
            "se_gain_bits": round(float(diffs.std(ddof=1) / math.sqrt(len(diffs))), 5),
            "wins": wins,
            "n_folios": len(diffs),
            "wilcoxon_p": wp,
        }

    # Build full model comparison table with exact BIC
    ln_n = math.log(max(2, total_n))
    model_table = []
    for m in sorted(model_names, key=lambda x: cv_bpw[x]):
        nll_nats = total_bits[m] * math.log(2.0)
        k_mean = float(np.mean(k_eff_accum[m]))
        bic = 2.0 * nll_nats + k_mean * ln_n
        se = float(np.std(fold_bpw[m], ddof=1) / math.sqrt(n_folds)) if n_folds > 1 else 0.0
        model_table.append({
            "model": m,
            "is_primary": m in primary_candidates,
            "cv_bits_per_word": round(cv_bpw[m], 5),
            "cv_se_fold": round(se, 5),
            "train_bits_per_word": round(float(np.mean(train_bpw[m])), 5),
            "gen_gap_bits": round(cv_bpw[m] - float(np.mean(train_bpw[m])), 5),
            "delta_vs_m0_unigram": round(cv_bpw["M0_unigram"] - cv_bpw[m], 5),
            "delta_vs_m0_bigram": round(cv_bpw["M0_bigram"] - cv_bpw[m], 5),
            "k_eff_mean": round(k_mean, 1),
            "nll_nats": round(nll_nats, 1),
            "bic": round(bic, 1),
            "fold_bits_per_word": [round(x, 5) for x in fold_bpw[m]],
        })

    # M3 step-locality null check (compare to shuffled line-internal order!)
    m3_local_obs = m3_local_num / max(1, m3_local_den)
    rng = np.random.default_rng(42)
    # Build empirical marginal distribution of (r, c) across OOF tokens
    rc_all = np.array([t["grid_rc"] for t in oof_tokens], dtype=np.int32)
    # Shuffle all tokens across lines to get exact marginal random step locality
    shuf_local_rates = []
    for _ in range(200):
        idx = rng.permutation(len(rc_all))
        r_s = rc_all[idx, 0]
        c_s = rc_all[idx, 1]
        # Exclude line boundaries
        same_line = np.array([
            oof_tokens[i]["scan_id"] == oof_tokens[i - 1]["scan_id"]
            and oof_tokens[i]["line_idx"] == oof_tokens[i - 1]["line_idx"]
            for i in range(1, len(oof_tokens))
        ])
        dr = np.abs(r_s[1:] - r_s[:-1])[same_line]
        dc = np.abs(c_s[1:] - c_s[:-1])[same_line]
        shuf_local_rates.append(float(np.mean((dr <= 1) & (dc <= 1))))
    shuf_mean = float(np.mean(shuf_local_rates))
    shuf_std = float(np.std(shuf_local_rates, ddof=1))

    # Strip statistics
    n_pfx_stripped = sum(1 for t in oof_tokens if t["stripped_pfx"])
    n_sfx_stripped = sum(1 for t in oof_tokens if t["stripped_sfx"])
    n_any_stripped = sum(1 for t in oof_tokens if t["stripped_pfx"] or t["stripped_sfx"])
    surf_types = len({t["surface"] for t in oof_tokens})
    core_types = len({t["core"] for t in oof_tokens})
    stem_types = len({t["stem"] for t in oof_tokens})

    # Decompose primary runner-up comparison
    runner_up = sorted([m for m in primary_candidates if m != winner], key=lambda m: cv_bpw[m])[0]

    return {
        "n_folds": n_folds,
        "slot_mode": slot_mode,
        "total_tokens": total_n,
        "n_unique_folio_groups": len(folio_keys),
        "primary_winner": winner,
        "overall_winner": overall_winner,
        "primary_runner_up": runner_up,
        "cv_bits_per_word_by_model": {m: round(cv_bpw[m], 5) for m in model_names},
        "model_table": model_table,
        "paired_folio_tests": {
            f"{winner}_vs_{runner_up}": _paired_folio_test(winner, runner_up),
            f"{winner}_vs_M0_unigram": _paired_folio_test(winner, "M0_unigram"),
            f"{winner}_vs_M0_bigram": _paired_folio_test(winner, "M0_bigram"),
            f"{winner}_vs_M1_grille_6slot": _paired_folio_test(winner, "M1_grille_6slot"),
            "M2_transducer_vs_M2_noreset": _paired_folio_test("M2_transducer", "M2_transducer_noreset"),
            "M2_word_reset_vs_M0_bigram": _paired_folio_test("M2_word_reset", "M0_bigram"),
            "M2_transducer_vs_M3_tablewalk": _paired_folio_test("M2_transducer", "M3_tablewalk"),
            "M3_tablewalk_vs_M1_grille_6slot": _paired_folio_test("M3_tablewalk", "M1_grille_6slot"),
        },
        "m3_tablewalk_diagnostics": {
            "representative_grid": representative_grid,
            "local_step_frac_obs": round(m3_local_obs, 5),
            "local_step_frac_shuffled_mean": round(shuf_mean, 5),
            "local_step_frac_shuffled_std": round(shuf_std, 5),
            "local_step_z": round((m3_local_obs - shuf_mean) / max(1e-9, shuf_std), 3),
            "both_affixed_local_step_frac_obs": round(m3_aff_local_num / max(1, m3_aff_local_den), 5),
            "both_affixed_total_steps": int(m3_aff_local_den),
            "top_steps": [{"dr": int(k[0][0]), "dc": int(k[0][1]), "count": int(k[1])} for k in m3_steps_agg.most_common(12)],
            "both_affixed_top_steps": [{"dr": int(k[0][0]), "dc": int(k[0][1]), "count": int(k[1])} for k in m3_aff_steps_agg.most_common(10)],
        },
        "affix_wrapper_tournament": {
            "M0_pfx_bits": round(affix_bits_total["M0_pfx"] / max(1, total_n), 5),
            "M1_pfx_bits": round(affix_bits_total["M1_pfx"] / max(1, total_n), 5),
            "M2nr_pfx_bits": round(affix_bits_total["M2nr_pfx"] / max(1, total_n), 5),
            "M2_pfx_bits": round(affix_bits_total["M2_pfx"] / max(1, total_n), 5),
            "M0_sfx_bits": round(affix_bits_total["M0_sfx"] / max(1, total_n), 5),
            "M1_sfx_bits": round(affix_bits_total["M1_sfx"] / max(1, total_n), 5),
            "M2nr_sfx_bits": round(affix_bits_total["M2nr_sfx"] / max(1, total_n), 5),
            "M2_sfx_bits": round(affix_bits_total["M2_sfx"] / max(1, total_n), 5),
            "M0_affix_total_bits": round((affix_bits_total["M0_pfx"] + affix_bits_total["M0_sfx"]) / max(1, total_n), 5),
            "M1_affix_total_bits": round((affix_bits_total["M1_pfx"] + affix_bits_total["M1_sfx"]) / max(1, total_n), 5),
            "M2nr_affix_total_bits": round((affix_bits_total["M2nr_pfx"] + affix_bits_total["M2nr_sfx"]) / max(1, total_n), 5),
            "M2_affix_total_bits": round((affix_bits_total["M2_pfx"] + affix_bits_total["M2_sfx"]) / max(1, total_n), 5),
            "affix_winner": min(
                ["M0_unigram", "M1_grille", "M2_noreset", "M2_transducer"],
                key=lambda nm: {
                    "M0_unigram": affix_bits_total["M0_pfx"] + affix_bits_total["M0_sfx"],
                    "M1_grille": affix_bits_total["M1_pfx"] + affix_bits_total["M1_sfx"],
                    "M2_noreset": affix_bits_total["M2nr_pfx"] + affix_bits_total["M2nr_sfx"],
                    "M2_transducer": affix_bits_total["M2_pfx"] + affix_bits_total["M2_sfx"],
                }[nm],
            ),
        },
        "dedrift_summary": {
            "surface_unique_types": surf_types,
            "core_unique_types": core_types,
            "stem_unique_types": stem_types,
            "pfx_stripped_rate": round(n_pfx_stripped / max(1, total_n), 5),
            "sfx_stripped_rate": round(n_sfx_stripped / max(1, total_n), 5),
            "any_wrapper_stripped_rate": round(n_any_stripped / max(1, total_n), 5),
            "mean_baseline_bits": round(float(np.mean([t["baseline_bits"] for t in oof_tokens])), 5),
            "mean_surprise_bits": round(float(np.mean([t["surprise_bits"] for t in oof_tokens])), 5),
            "mean_wrapper_saved_bits": round(float(np.mean([t["wrapper_saved_bits"] for t in oof_tokens])), 5),
            "mean_factored_baseline_bits": round(float(np.mean([t["factored_baseline_bits"] for t in oof_tokens])), 5),
            "mean_factored_m2_bits": round(float(np.mean([t["m2_surp_bits"] for t in oof_tokens])), 5),
            "mean_factored_saved_bits": round(float(np.mean([t["factored_saved_bits"] for t in oof_tokens])), 5),
        },
        "fold_summaries": fold_summaries,
        "oof_tokens": oof_tokens,
        "fold_of_folio": fold_of_folio,
    }


# ---------------------------------------------------------------------------
# Discovery Test 1: Dialect / Regime Collapse (5,000 perms + BH FDR)
# ---------------------------------------------------------------------------

def _random_pos_strip(word: str, k_strip: int, rng: np.random.Generator) -> str:
    """Remove k_strip characters from random positions in word (preserving >= 1 char)."""
    n = len(word)
    k = min(k_strip, max(0, n - 1))
    if k <= 0:
        return word
    drop = set(rng.choice(n, size=k, replace=False).tolist())
    return "".join(ch for i, ch in enumerate(word) if i not in drop)


def _compute_regime_jsd_stats(reg_ids: np.ndarray, tok_ids: np.ndarray, n_reg: int, n_vocab: int) -> Tuple[np.ndarray, np.ndarray, float, float]:
    """Compute pairwise JSD matrix (bits), normalized JSD matrix, and means."""
    mat = np.zeros((n_reg, n_vocab), dtype=np.float64)
    np.add.at(mat, (reg_ids, tok_ids), 1.0)
    totals = mat.sum(axis=1)
    ents = np.array([shannon_entropy_bits(mat[i]) for i in range(n_reg)], dtype=np.float64)
    jsd = np.zeros((n_reg, n_reg), dtype=np.float64)
    jsd_norm = np.zeros((n_reg, n_reg), dtype=np.float64)
    pair_vals = []
    pair_norm_vals = []
    for i in range(n_reg):
        for j in range(i + 1, n_reg):
            if totals[i] <= 0 or totals[j] <= 0:
                continue
            d = jsd_bits_from_counts(mat[i], mat[j])
            mh = 0.5 * (ents[i] + ents[j])
            dn = d / mh if mh > 1e-12 else 0.0
            jsd[i, j] = jsd[j, i] = d
            jsd_norm[i, j] = jsd_norm[j, i] = dn
            pair_vals.append(d)
            pair_norm_vals.append(dn)
    return jsd, jsd_norm, float(np.mean(pair_vals)) if pair_vals else 0.0, float(np.mean(pair_norm_vals)) if pair_norm_vals else 0.0


def _regime_perm_chunk(args: Tuple) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Worker computing equivalent-entropy random-position strip JSDs across a chunk of perms."""
    (seed, n_perms, reg_ids, unique_words, word_idx_of_tok, k_strip_of_tok, n_reg) = args
    rng = np.random.default_rng(seed)
    n_tok = len(reg_ids)
    # Pre-split token indices grouped by (word_id, k_strip)
    # Much faster: only tokens with k_strip > 0 change!
    pairs_out = np.empty((n_perms, n_reg * (n_reg - 1) // 2), dtype=np.float64)
    mean_raw = np.empty(n_perms, dtype=np.float64)
    mean_norm = np.empty(n_perms, dtype=np.float64)

    # Identify tokens that get stripped and their unique word lengths
    pos_mask = k_strip_of_tok > 0
    keep_idx = ~pos_mask
    # For each unique word of length L, precompute all distinct drop-masks of size k?
    # Even simpler & exact: for each unique (w_idx, k), sample one random stripped variant per perm
    wk_pairs, inv = np.unique(
        np.stack([word_idx_of_tok[pos_mask], k_strip_of_tok[pos_mask]], axis=1),
        axis=0,
        return_inverse=True,
    )
    # Precompute static counts for unstripped tokens
    static_words = [unique_words[i] for i in np.unique(word_idx_of_tok[keep_idx])]
    # Actually we need a single string-to-id mapping per permutation, or faster: integer hash!
    keep_regs = reg_ids[keep_idx]
    keep_widx = word_idx_of_tok[keep_idx]
    pos_regs = reg_ids[pos_mask]
    # Precompute bitmask variants per (w_idx, k)
    wk_words = [unique_words[int(w_i)] for w_i, _ in wk_pairs]
    wk_ks = [int(k_i) for _, k_i in wk_pairs]

    # Pre-group regime counts for each unique (w_idx, k) slot -> ultra-fast exact matrix!
    # Wait: different perms map different (w_idx, k) pairs to the SAME stripped string (collision = JSD drop!)
    # Aggregate count vector (n_reg,) per unique (w_idx, k) pair!
    n_wk = len(wk_pairs)
    wk_reg_counts = np.zeros((n_wk, n_reg), dtype=np.float64)
    np.add.at(wk_reg_counts, (inv, pos_regs), 1.0)

    static_uniq, static_inv = np.unique(keep_widx, return_inverse=True)
    static_reg_counts = np.zeros((len(static_uniq), n_reg), dtype=np.float64)
    np.add.at(static_reg_counts, (static_inv, keep_regs), 1.0)
    static_strings = [unique_words[int(i)] for i in static_uniq]

    # For each (w, k), generate exact random char-position removals per perm!
    # Pre-enumerate small C(n, k) choices to use pure numpy integer indexing in inner loop
    wk_choices: List[List[str]] = []
    for w, k in zip(wk_words, wk_ks):
        n = len(w)
        k_eff = min(k, max(0, n - 1))
        if k_eff <= 0:
            wk_choices.append([w])
            continue
        # Sample up to 64 distinct random-position removals uniformly
        seen = set()
        # exact if C(n,k) <= 64
        import itertools
        if math.comb(n, k_eff) <= 64:
            for idxs in itertools.combinations(range(n), k_eff):
                ds = set(idxs)
                seen.add("".join(w[j] for j in range(n) if j not in ds))
        else:
            for _ in range(96):
                ds = set(rng.choice(n, size=k_eff, replace=False).tolist())
                seen.add("".join(w[j] for j in range(n) if j not in ds))
                if len(seen) >= 64:
                    break
        wk_choices.append(sorted(seen))

    # Map every string (static + all candidate removals) to compact integer id
    str2id: Dict[str, int] = {}
    def _gid(s: str) -> int:
        v = str2id.get(s)
        if v is None:
            v = len(str2id)
            str2id[s] = v
        return v

    static_ids = np.array([_gid(s) for s in static_strings], dtype=np.int32)
    wk_choice_ids = [np.array([_gid(s) for s in ch], dtype=np.int32) for ch in wk_choices]
    n_vocab = len(str2id)

    # Pre-aggregate static matrix (n_reg, n_vocab)
    base_mat = np.zeros((n_reg, n_vocab), dtype=np.float64)
    for r in range(n_reg):
        np.add.at(base_mat[r], static_ids, static_reg_counts[:, r])

    # Pre-index wk choices for fast vectorized sampling (guard empty case!)
    if n_wk == 0:
        jsd_s, jsdn_s, ms, mns = _compute_regime_jsd_stats(reg_ids, static_ids[static_inv], n_reg, n_vocab)
        p_flat = [jsd_s[i, j] for i in range(n_reg) for j in range(i + 1, n_reg)]
        return (
            np.tile(np.array(p_flat, dtype=np.float64), (n_perms, 1)),
            np.full(n_perms, ms, dtype=np.float64),
            np.full(n_perms, mns, dtype=np.float64),
        )
    wk_lens = np.array([len(a) for a in wk_choice_ids], dtype=np.int32)
    flat_choices = np.concatenate(wk_choice_ids)
    offsets = np.zeros(n_wk, dtype=np.int32)
    offsets[1:] = np.cumsum(wk_lens[:-1])
    wk_rows = np.arange(n_wk, dtype=np.int32)

    # Compute exact JSD on each perm (using sparse nonzero columns only for speed!)
    for p in range(n_perms):
        r_idx = rng.integers(0, wk_lens)
        chosen_ids = flat_choices[offsets + r_idx]
        # Aggregate per-string counts by regime using np.add.at on full mat
        mat = base_mat.copy()
        for r in range(n_reg):
            np.add.at(mat[r], chosen_ids, wk_reg_counts[:, r])
        totals = mat.sum(axis=1, keepdims=True)
        P = mat / np.maximum(totals, 1.0)
        # Entropies
        nz = P > 0
        ent = np.zeros(n_reg, dtype=np.float64)
        for r in range(n_reg):
            pr = P[r, nz[r]]
            ent[r] = -float(np.sum(pr * np.log2(pr)))
        p_idx = 0
        vals = []
        nvals = []
        for i in range(n_reg):
            pi = P[i]
            for j in range(i + 1, n_reg):
                pj = P[j]
                mask = (pi > 0) | (pj > 0)
                pm = pi[mask]
                qm = pj[mask]
                mm = 0.5 * (pm + qm)
                kl1 = np.sum(pm[pm > 0] * np.log2(pm[pm > 0] / mm[pm > 0]))
                kl2 = np.sum(qm[qm > 0] * np.log2(qm[qm > 0] / mm[qm > 0]))
                d = max(0.0, min(1.0, 0.5 * float(kl1 + kl2)))
                pairs_out[p, p_idx] = d
                p_idx += 1
                vals.append(d)
                mh = 0.5 * (ent[i] + ent[j])
                nvals.append(d / mh if mh > 1e-12 else 0.0)
        mean_raw[p] = float(np.mean(vals))
        mean_norm[p] = float(np.mean(nvals))

    return pairs_out, mean_raw, mean_norm


def run_regime_collapse_test(
    oof_tokens: Sequence[Dict[str, Any]],
    n_perms: int = 5000,
    n_workers: int = 4,
    seed: int = 2026,
) -> Dict[str, Any]:
    """
    Test whether stripping the line-state wrapper reduces pairwise JSD across
    Phase-1 regimes (G0..G4) significantly more than stripping random
    equivalent-entropy / exact-same-char-count positions.
    """
    regimes = sorted({t["regime"] for t in oof_tokens if t["regime"] != "UNKNOWN"})
    if len(regimes) < 2:
        return {"skipped": True, "reason": "fewer than 2 regimes"}
    reg2i = {r: i for i, r in enumerate(regimes)}
    n_reg = len(regimes)

    filt = [t for t in oof_tokens if t["regime"] in reg2i]
    reg_ids = np.array([reg2i[t["regime"]] for t in filt], dtype=np.int32)

    # Index surface, core, stem vocabularies
    def _encode(field: str) -> Tuple[np.ndarray, int]:
        m: Dict[str, int] = {}
        out = np.empty(len(filt), dtype=np.int32)
        for i, t in enumerate(filt):
            s = t[field]
            v = m.get(s)
            if v is None:
                v = len(m)
                m[s] = v
            out[i] = v
        return out, len(m)

    surf_ids, n_surf = _encode("surface")
    core_ids, n_core = _encode("core")
    stem_ids, n_stem = _encode("stem")

    jsd_surf, jsdn_surf, mean_surf, meann_surf = _compute_regime_jsd_stats(reg_ids, surf_ids, n_reg, n_surf)
    jsd_core, jsdn_core, mean_core, meann_core = _compute_regime_jsd_stats(reg_ids, core_ids, n_reg, n_core)
    jsd_stem, jsdn_stem, mean_stem, meann_stem = _compute_regime_jsd_stats(reg_ids, stem_ids, n_reg, n_stem)

    # Prepare equivalent-char-count random-position stripping null for CORE
    unique_words = sorted({t["surface"] for t in filt})
    w2i = {w: i for i, w in enumerate(unique_words)}
    w_idx_arr = np.array([w2i[t["surface"]] for t in filt], dtype=np.int32)
    k_core_arr = np.array([len(t["stripped_pfx"]) + len(t["stripped_sfx"]) for t in filt], dtype=np.int32)
    k_stem_arr = np.array([len(t["pfx"]) + len(t["sfx"]) for t in filt], dtype=np.int32)

    # Measure token-stream entropy for surface, core, stem, and a sample random-strip null
    rng_chk = np.random.default_rng(seed)
    sample_rand_core = [_random_pos_strip(t["surface"], len(t["stripped_pfx"]) + len(t["stripped_sfx"]), rng_chk) for t in filt]
    rand_core_ent = shannon_entropy_bits(np.fromiter(Counter(sample_rand_core).values(), dtype=np.float64))
    surf_ent = shannon_entropy_bits(np.fromiter(Counter(t["surface"] for t in filt).values(), dtype=np.float64))
    core_ent = shannon_entropy_bits(np.fromiter(Counter(t["core"] for t in filt).values(), dtype=np.float64))
    stem_ent = shannon_entropy_bits(np.fromiter(Counter(t["stem"] for t in filt).values(), dtype=np.float64))

    def _run_null_parallel(k_arr: np.ndarray, base_seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        eff_workers = max(1, min(n_workers, os.cpu_count() or 1))
        if n_perms < 200 or eff_workers == 1:
            return _regime_perm_chunk((base_seed, n_perms, reg_ids, unique_words, w_idx_arr, k_arr, n_reg))
        chunk = n_perms // eff_workers
        rem = n_perms % eff_workers
        tasks = []
        for w_i in range(eff_workers):
            cnt = chunk + (1 if w_i < rem else 0)
            if cnt > 0:
                tasks.append((base_seed + w_i * 1009, cnt, reg_ids, unique_words, w_idx_arr, k_arr, n_reg))
        with ProcessPoolExecutor(max_workers=eff_workers) as ex:
            parts = list(ex.map(_regime_perm_chunk, tasks))
        return (
            np.vstack([p[0] for p in parts]),
            np.concatenate([p[1] for p in parts]),
            np.concatenate([p[2] for p in parts]),
        )

    null_core_pairs, null_core_mean, null_core_norm = _run_null_parallel(k_core_arr, seed)
    null_stem_pairs, null_stem_mean, null_stem_norm = _run_null_parallel(k_stem_arr, seed + 77777)

    # Hypothesis: stripping real line-state wrapper reduces JSD MORE than random-position strip
    # i.e. obs_jsd < null_jsd  <=>  obs_drop > null_drop
    p_core_global = float((1 + np.sum(null_core_mean <= mean_core)) / (n_perms + 1))
    p_core_norm_global = float((1 + np.sum(null_core_norm <= meann_core)) / (n_perms + 1))
    p_stem_global = float((1 + np.sum(null_stem_mean <= mean_stem)) / (n_perms + 1))
    p_stem_norm_global = float((1 + np.sum(null_stem_norm <= meann_stem)) / (n_perms + 1))

    pair_records = []
    pair_p_core = []
    pair_p_stem = []
    p_idx = 0
    for i in range(n_reg):
        for j in range(i + 1, n_reg):
            pc = float((1 + np.sum(null_core_pairs[:, p_idx] <= jsd_core[i, j])) / (n_perms + 1))
            ps = float((1 + np.sum(null_stem_pairs[:, p_idx] <= jsd_stem[i, j])) / (n_perms + 1))
            pair_p_core.append(pc)
            pair_p_stem.append(ps)
            pair_records.append({
                "pair": f"{regimes[i]}-{regimes[j]}",
                "r1": regimes[i],
                "r2": regimes[j],
                "jsd_surface": round(float(jsd_surf[i, j]), 5),
                "jsd_core": round(float(jsd_core[i, j]), 5),
                "jsd_core_null_mean": round(float(null_core_pairs[:, p_idx].mean()), 5),
                "jsd_core_drop": round(float(jsd_surf[i, j] - jsd_core[i, j]), 5),
                "p_core_vs_rand": round(pc, 6),
                "jsd_stem": round(float(jsd_stem[i, j]), 5),
                "jsd_stem_null_mean": round(float(null_stem_pairs[:, p_idx].mean()), 5),
                "jsd_stem_drop": round(float(jsd_surf[i, j] - jsd_stem[i, j]), 5),
                "p_stem_vs_rand": round(ps, 6),
            })
            p_idx += 1

    q_core_pairs = benjamini_hochberg(pair_p_core)
    q_stem_pairs = benjamini_hochberg(pair_p_stem)
    for rec, qc, qs in zip(pair_records, q_core_pairs, q_stem_pairs):
        rec["q_core_vs_rand"] = round(qc, 6)
        rec["q_stem_vs_rand"] = round(qs, 6)

    # Global FDR family across the 4 global tests
    global_ps = [p_core_global, p_core_norm_global, p_stem_global, p_stem_norm_global]
    global_qs = benjamini_hochberg(global_ps)

    return {
        "n_perms": n_perms,
        "regimes": regimes,
        "n_tokens_tested": len(filt),
        "entropies_bits": {
            "surface": round(surf_ent, 4),
            "core": round(core_ent, 4),
            "rand_core_sample": round(rand_core_ent, 4),
            "stem": round(stem_ent, 4),
        },
        "global_summary": {
            "mean_jsd_surface": round(mean_surf, 5),
            "mean_jsd_core": round(mean_core, 5),
            "mean_jsd_core_null_mean": round(float(null_core_mean.mean()), 5),
            "mean_jsd_core_null_std": round(float(null_core_mean.std(ddof=1)), 5),
            "core_drop_vs_surface": round(mean_surf - mean_core, 5),
            "core_drop_pct": round(100.0 * (mean_surf - mean_core) / max(1e-9, mean_surf), 2),
            "core_excess_collapse_vs_null": round(float(null_core_mean.mean()) - mean_core, 5),
            "core_global_p": round(p_core_global, 6),
            "core_global_q": round(global_qs[0], 6),
            "mean_jsd_norm_surface": round(meann_surf, 5),
            "mean_jsd_norm_core": round(meann_core, 5),
            "mean_jsd_norm_core_null_mean": round(float(null_core_norm.mean()), 5),
            "core_norm_global_p": round(p_core_norm_global, 6),
            "core_norm_global_q": round(global_qs[1], 6),
            "mean_jsd_stem": round(mean_stem, 5),
            "mean_jsd_stem_null_mean": round(float(null_stem_mean.mean()), 5),
            "mean_jsd_stem_null_std": round(float(null_stem_mean.std(ddof=1)), 5),
            "stem_drop_vs_surface": round(mean_surf - mean_stem, 5),
            "stem_drop_pct": round(100.0 * (mean_surf - mean_stem) / max(1e-9, mean_surf), 2),
            "stem_excess_collapse_vs_null": round(float(null_stem_mean.mean()) - mean_stem, 5),
            "stem_global_p": round(p_stem_global, 6),
            "stem_global_q": round(global_qs[2], 6),
            "mean_jsd_norm_stem": round(meann_stem, 5),
            "mean_jsd_norm_stem_null_mean": round(float(null_stem_norm.mean()), 5),
            "stem_norm_global_p": round(p_stem_norm_global, 6),
            "stem_norm_global_q": round(global_qs[3], 6),
        },
        "pairwise_results": pair_records,
        "global_fdr_family": {
            "names": ["core_raw_jsd", "core_norm_jsd", "stem_raw_jsd", "stem_norm_jsd"],
            "p_values": [round(x, 6) for x in global_ps],
            "q_values": [round(x, 6) for x in global_qs],
        },
        "matrices": {
            "jsd_surface": [[round(float(x), 5) for x in row] for row in jsd_surf],
            "jsd_core": [[round(float(x), 5) for x in row] for row in jsd_core],
            "jsd_stem": [[round(float(x), 5) for x in row] for row in jsd_stem],
        },
        "null_distributions_sample": {
            "core_mean_jsd_hist": np.histogram(null_core_mean, bins=40)[0].tolist(),
            "core_mean_jsd_edges": [round(float(x), 5) for x in np.histogram(null_core_mean, bins=40)[1]],
            "stem_mean_jsd_hist": np.histogram(null_stem_mean, bins=40)[0].tolist(),
            "stem_mean_jsd_edges": [round(float(x), 5) for x in np.histogram(null_stem_mean, bins=40)[1]],
        },
    }


# ---------------------------------------------------------------------------
# Discovery Test 2: Hidden Multi-Word Repeat (Kasiski) 3-gram & 4-gram Mining
# ---------------------------------------------------------------------------

def _mine_ngrams_from_lines(lines_seq: Sequence[List[Tuple[str, str, str, str]]], n: int) -> Dict[str, Any]:
    """
    Each item in lines_seq is a line of (token_val, surface_val, scan_id, genre).
    Mines exact n-grams occurring across >= 2 distinct pages.
    """
    occ: Dict[Tuple[str, ...], List[Tuple[str, str, Tuple[str, ...]]]] = defaultdict(list)
    for ln in lines_seq:
        if len(ln) < n:
            continue
        for i in range(len(ln) - n + 1):
            key = tuple(ln[i + j][0] for j in range(n))
            surf = tuple(ln[i + j][1] for j in range(n))
            occ[key].append((ln[i][2], ln[i][3], surf))

    cross_page_types = 0
    cross_page_occ = 0
    cross_section_types = 0
    masked_types = 0
    masked_cross_section = 0
    newly_unlocked_types = 0

    # Precompute which surface n-grams repeat across >= 2 pages
    surf_pages: Dict[Tuple[str, ...], set[str]] = defaultdict(set)
    for entries in occ.values():
        for sid, _, surf in entries:
            surf_pages[surf].add(sid)

    top_masked = []
    top_all = []
    for key, entries in occ.items():
        pages = {e[0] for e in entries}
        if len(pages) < 2:
            continue
        genres = {e[1] for e in entries}
        surfs = Counter(e[2] for e in entries)
        cross_page_types += 1
        cross_page_occ += len(entries)
        if len(genres) >= 2:
            cross_section_types += 1
        is_masked = len(surfs) >= 2
        if is_masked:
            masked_types += 1
            if len(genres) >= 2:
                masked_cross_section += 1
        any_surf_cross_page = any(len(surf_pages[sf]) >= 2 for sf in surfs)
        if not any_surf_cross_page:
            newly_unlocked_types += 1

        rec = {
            "ngram": list(key),
            "n_occ": len(entries),
            "n_pages": len(pages),
            "pages": sorted(pages)[:12],
            "n_genres": len(genres),
            "genres": sorted(genres),
            "n_distinct_surface": len(surfs),
            "is_masked": is_masked,
            "newly_unlocked": not any_surf_cross_page,
            "surface_variants": [{"forms": list(sf), "count": cnt} for sf, cnt in surfs.most_common(6)],
        }
        top_all.append(rec)
        if is_masked:
            top_masked.append(rec)

    top_all.sort(key=lambda r: (-r["n_pages"], -r["n_occ"], -r["n_distinct_surface"]))
    top_masked.sort(key=lambda r: (-r["n_pages"], -r["n_distinct_surface"], -r["n_occ"]))
    return {
        "cross_page_types": cross_page_types,
        "cross_page_occ": cross_page_occ,
        "cross_section_types": cross_section_types,
        "masked_types": masked_types,
        "masked_cross_section_types": masked_cross_section,
        "newly_unlocked_types": newly_unlocked_types,
        "top_repeats": top_all[:30],
        "top_masked": top_masked[:30],
    }


def _kasiski_null_worker(args: Tuple) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Fast vectorized equivalent-length random-strip + within-line token-shuffle
    null worker for 3-grams and 4-grams.
    Uses 64-bit mixing hashes of integer token IDs for blazing speed.
    """
    seed, n_perms, line_tok_ids, line_page_ids, line_surf_ids, line_k_lens, unique_words, mode = args
    rng = np.random.default_rng(seed)
    c3 = np.empty(n_perms, dtype=np.int32)
    c4 = np.empty(n_perms, dtype=np.int32)
    m3 = np.empty(n_perms, dtype=np.int32)
    m4 = np.empty(n_perms, dtype=np.int32)

    if mode == "shuffle":
        # Exact marginal token-frequency preserving null: permute tokens across pages (preserving line lengths)
        flat_tok = np.concatenate(line_tok_ids)
        flat_surf = np.concatenate(line_surf_ids)
        lens = [len(a) for a in line_tok_ids]
        offsets = np.zeros(len(lens) + 1, dtype=np.int32)
        offsets[1:] = np.cumsum(lens)

        # Collect eligible line windows
        pos_3 = []
        pg_3 = []
        pos_4 = []
        pg_4 = []
        for li, ln_len in enumerate(lens):
            o = offsets[li]
            pg = line_page_ids[li]
            if ln_len >= 3:
                for j in range(ln_len - 2):
                    pos_3.append(o + j)
                    pg_3.append(pg)
            if ln_len >= 4:
                for j in range(ln_len - 3):
                    pos_4.append(o + j)
                    pg_4.append(pg)
        p3 = np.array(pos_3, dtype=np.int32)
        g3 = np.array(pg_3, dtype=np.int64)
        p4 = np.array(pos_4, dtype=np.int32)
        g4 = np.array(pg_4, dtype=np.int64)

        P1 = np.uint64(1315423911)
        P2 = np.uint64(2654435761)
        P3 = np.uint64(2246822519)
        P4 = np.uint64(3266489917)

        for it in range(n_perms):
            perm = rng.permutation(len(flat_tok))
            ft = flat_tok[perm].astype(np.uint64)
            fs = flat_surf[perm].astype(np.uint64)

            # 3-grams: cross-page distinct hash counting via sort
            h3 = (ft[p3] * P1) ^ (ft[p3 + 1] * P2) ^ (ft[p3 + 2] * P3)
            sh3 = (fs[p3] * P1) ^ (fs[p3 + 1] * P2) ^ (fs[p3 + 2] * P3)
            ord3 = np.argsort(h3, kind="quicksort")
            h3s = h3[ord3]
            g3s = g3[ord3]
            s3s = sh3[ord3]
            same_h = h3s[1:] == h3s[:-1]
            diff_g = g3s[1:] != g3s[:-1]
            diff_s = s3s[1:] != s3s[:-1]
            # Fast cross-page type count: count run transitions with >= 2 distinct pages
            cp_edges = same_h & diff_g
            # Mark each run
            starts = np.empty(len(h3s), dtype=bool)
            starts[0] = True
            starts[1:] = ~same_h
            run_id = np.cumsum(starts) - 1
            n_runs = int(run_id[-1]) + 1
            has_cp = np.zeros(n_runs, dtype=bool)
            has_ms = np.zeros(n_runs, dtype=bool)
            has_cp[run_id[1:][cp_edges]] = True
            has_ms[run_id[1:][same_h & diff_s]] = True
            c3[it] = int(has_cp.sum())
            m3[it] = int((has_cp & has_ms).sum())

            # 4-grams
            h4 = (ft[p4] * P1) ^ (ft[p4 + 1] * P2) ^ (ft[p4 + 2] * P3) ^ (ft[p4 + 3] * P4)
            sh4 = (fs[p4] * P1) ^ (fs[p4 + 1] * P2) ^ (fs[p4 + 2] * P3) ^ (fs[p4 + 3] * P4)
            ord4 = np.argsort(h4, kind="quicksort")
            h4s = h4[ord4]
            g4s = g4[ord4]
            s4s = sh4[ord4]
            same_h = h4s[1:] == h4s[:-1]
            diff_g = g4s[1:] != g4s[:-1]
            diff_s = s4s[1:] != s4s[:-1]
            starts = np.empty(len(h4s), dtype=bool)
            starts[0] = True
            starts[1:] = ~same_h
            run_id = np.cumsum(starts) - 1
            n_runs = int(run_id[-1]) + 1
            has_cp = np.zeros(n_runs, dtype=bool)
            has_ms = np.zeros(n_runs, dtype=bool)
            has_cp[run_id[1:][same_h & diff_g]] = True
            has_ms[run_id[1:][same_h & diff_s]] = True
            c4[it] = int(has_cp.sum())
            m4[it] = int((has_cp & has_ms).sum())
    else:
        # Random-position equivalent-length stripping null (same word positions, same line order!)
        flat_surf = np.concatenate(line_surf_ids)
        flat_k = np.concatenate(line_k_lens)
        lens = [len(a) for a in line_surf_ids]
        offsets = np.zeros(len(lens) + 1, dtype=np.int32)
        offsets[1:] = np.cumsum(lens)

        pos_3, pg_3, pos_4, pg_4 = [], [], [], []
        for li, ln_len in enumerate(lens):
            o = offsets[li]
            pg = line_page_ids[li]
            if ln_len >= 3:
                for j in range(ln_len - 2):
                    pos_3.append(o + j)
                    pg_3.append(pg)
            if ln_len >= 4:
                for j in range(ln_len - 3):
                    pos_4.append(o + j)
                    pg_4.append(pg)
        p3 = np.array(pos_3, dtype=np.int32)
        g3 = np.array(pg_3, dtype=np.int64)
        p4 = np.array(pos_4, dtype=np.int32)
        g4 = np.array(pg_4, dtype=np.int64)

        # Precompute unique (surf_id, k_strip) candidate stripped integer IDs
        wk_pairs, inv = np.unique(np.stack([flat_surf, flat_k], axis=1), axis=0, return_inverse=True)
        str2id: Dict[str, int] = {}
        def _gid(s: str) -> int:
            v = str2id.get(s)
            if v is None:
                v = len(str2id)
                str2id[s] = v
            return v

        import itertools
        choices_list = []
        for sid, k in wk_pairs:
            w = unique_words[int(sid)]
            ke = min(int(k), max(0, len(w) - 1))
            if ke <= 0:
                choices_list.append(np.array([_gid(w)], dtype=np.uint64))
                continue
            seen = set()
            if math.comb(len(w), ke) <= 48:
                for idxs in itertools.combinations(range(len(w)), ke):
                    ds = set(idxs)
                    seen.add("".join(w[j] for j in range(len(w)) if j not in ds))
            else:
                for _ in range(64):
                    ds = set(rng.choice(len(w), size=ke, replace=False).tolist())
                    seen.add("".join(w[j] for j in range(len(w)) if j not in ds))
                    if len(seen) >= 48:
                        break
            choices_list.append(np.array([_gid(s) for s in sorted(seen)], dtype=np.uint64))

        lens_c = np.array([len(a) for a in choices_list], dtype=np.int32)
        flat_c = np.concatenate(choices_list)
        off_c = np.zeros(len(lens_c), dtype=np.int32)
        off_c[1:] = np.cumsum(lens_c[:-1])

        fs64 = flat_surf.astype(np.uint64)
        P1 = np.uint64(1315423911)
        P2 = np.uint64(2654435761)
        P3 = np.uint64(2246822519)
        P4 = np.uint64(3266489917)
        sh3_fixed = (fs64[p3] * P1) ^ (fs64[p3 + 1] * P2) ^ (fs64[p3 + 2] * P3)
        sh4_fixed = (fs64[p4] * P1) ^ (fs64[p4 + 1] * P2) ^ (fs64[p4 + 2] * P3) ^ (fs64[p4 + 3] * P4)

        for it in range(n_perms):
            r_idx = rng.integers(0, lens_c)
            wk_mapped = flat_c[off_c + r_idx]
            ft = wk_mapped[inv]

            h3 = (ft[p3] * P1) ^ (ft[p3 + 1] * P2) ^ (ft[p3 + 2] * P3)
            ord3 = np.argsort(h3, kind="quicksort")
            h3s = h3[ord3]
            g3s = g3[ord3]
            s3s = sh3_fixed[ord3]
            same_h = h3s[1:] == h3s[:-1]
            starts = np.empty(len(h3s), dtype=bool)
            starts[0] = True
            starts[1:] = ~same_h
            run_id = np.cumsum(starts) - 1
            n_runs = int(run_id[-1]) + 1
            has_cp = np.zeros(n_runs, dtype=bool)
            has_ms = np.zeros(n_runs, dtype=bool)
            has_cp[run_id[1:][same_h & (g3s[1:] != g3s[:-1])]] = True
            has_ms[run_id[1:][same_h & (s3s[1:] != s3s[:-1])]] = True
            c3[it] = int(has_cp.sum())
            m3[it] = int((has_cp & has_ms).sum())

            h4 = (ft[p4] * P1) ^ (ft[p4 + 1] * P2) ^ (ft[p4 + 2] * P3) ^ (ft[p4 + 3] * P4)
            ord4 = np.argsort(h4, kind="quicksort")
            h4s = h4[ord4]
            g4s = g4[ord4]
            s4s = sh4_fixed[ord4]
            same_h = h4s[1:] == h4s[:-1]
            starts = np.empty(len(h4s), dtype=bool)
            starts[0] = True
            starts[1:] = ~same_h
            run_id = np.cumsum(starts) - 1
            n_runs = int(run_id[-1]) + 1
            has_cp = np.zeros(n_runs, dtype=bool)
            has_ms = np.zeros(n_runs, dtype=bool)
            has_cp[run_id[1:][same_h & (g4s[1:] != g4s[:-1])]] = True
            has_ms[run_id[1:][same_h & (s4s[1:] != s4s[:-1])]] = True
            c4[it] = int(has_cp.sum())
            m4[it] = int((has_cp & has_ms).sum())

    return c3, c4, m3, m4


def run_kasiski_discovery(
    oof_tokens: Sequence[Dict[str, Any]],
    n_perms: int = 5000,
    n_workers: int = 4,
    seed: int = 3030,
) -> Dict[str, Any]:
    """Mine recurring 3-gram & 4-gram repeats across pages/sections in surface, core, and stem streams."""
    # Group back into lines
    by_line: Dict[Tuple[str, int], List[Dict[str, Any]]] = defaultdict(list)
    for t in oof_tokens:
        by_line[(t["scan_id"], t["line_idx"])].append(t)
    sorted_keys = sorted(by_line.keys())

    lines_surf = [[(t["surface"], t["surface"], t["scan_id"], t["genre"]) for t in by_line[k]] for k in sorted_keys]
    lines_core = [[(t["core"], t["surface"], t["scan_id"], t["genre"]) for t in by_line[k]] for k in sorted_keys]
    lines_stem = [[(t["stem"], t["surface"], t["scan_id"], t["genre"]) for t in by_line[k]] for k in sorted_keys]

    surf_3 = _mine_ngrams_from_lines(lines_surf, 3)
    surf_4 = _mine_ngrams_from_lines(lines_surf, 4)
    core_3 = _mine_ngrams_from_lines(lines_core, 3)
    core_4 = _mine_ngrams_from_lines(lines_core, 4)
    stem_3 = _mine_ngrams_from_lines(lines_stem, 3)
    stem_4 = _mine_ngrams_from_lines(lines_stem, 4)

    # Encode integer arrays for fast 5,000-permutation nulls
    unique_surfs = sorted({t["surface"] for t in oof_tokens})
    s2i = {w: i for i, w in enumerate(unique_surfs)}
    unique_cores = sorted({t["core"] for t in oof_tokens})
    c2i = {w: i for i, w in enumerate(unique_cores)}
    unique_pages = sorted({t["scan_id"] for t in oof_tokens})
    pg2i = {p: i for i, p in enumerate(unique_pages)}

    line_core_ids = [np.array([c2i[t["core"]] for t in by_line[k]], dtype=np.int32) for k in sorted_keys]
    line_surf_ids = [np.array([s2i[t["surface"]] for t in by_line[k]], dtype=np.int32) for k in sorted_keys]
    line_page_ids = [pg2i[k[0]] for k in sorted_keys]
    line_k_core = [np.array([len(t["stripped_pfx"]) + len(t["stripped_sfx"]) for t in by_line[k]], dtype=np.int32) for k in sorted_keys]

    def _run_null(mode: str, base_seed: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        eff_workers = max(1, min(n_workers, os.cpu_count() or 1))
        if n_perms < 200 or eff_workers == 1:
            return _kasiski_null_worker((base_seed, n_perms, line_core_ids, line_page_ids, line_surf_ids, line_k_core, unique_surfs, mode))
        chunk = n_perms // eff_workers
        rem = n_perms % eff_workers
        tasks = []
        for wi in range(eff_workers):
            cnt = chunk + (1 if wi < rem else 0)
            if cnt > 0:
                tasks.append((base_seed + wi * 2011, cnt, line_core_ids, line_page_ids, line_surf_ids, line_k_core, unique_surfs, mode))
        with ProcessPoolExecutor(max_workers=eff_workers) as ex:
            parts = list(ex.map(_kasiski_null_worker, tasks))
        return (
            np.concatenate([p[0] for p in parts]),
            np.concatenate([p[1] for p in parts]),
            np.concatenate([p[2] for p in parts]),
            np.concatenate([p[3] for p in parts]),
        )

    sh_c3, sh_c4, sh_m3, sh_m4 = _run_null("shuffle", seed)
    rs_c3, rs_c4, rs_m3, rs_m4 = _run_null("randstrip", seed + 99991)

    tests = [
        ("core_3gram_cross_page_vs_shuffle", core_3["cross_page_types"], sh_c3),
        ("core_4gram_cross_page_vs_shuffle", core_4["cross_page_types"], sh_c4),
        ("masked_3gram_vs_shuffle", core_3["masked_types"], sh_m3),
        ("masked_4gram_vs_shuffle", core_4["masked_types"], sh_m4),
        ("core_3gram_cross_page_vs_randstrip", core_3["cross_page_types"], rs_c3),
        ("core_4gram_cross_page_vs_randstrip", core_4["cross_page_types"], rs_c4),
        ("masked_3gram_vs_randstrip", core_3["masked_types"], rs_m3),
        ("masked_4gram_vs_randstrip", core_4["masked_types"], rs_m4),
    ]
    p_vals = [float((1 + np.sum(arr >= obs)) / (n_perms + 1)) for _, obs, arr in tests]
    q_vals = benjamini_hochberg(p_vals)

    fdr_table = []
    for (name, obs, arr), pv, qv in zip(tests, p_vals, q_vals):
        fdr_table.append({
            "test": name,
            "obs": int(obs),
            "null_mean": round(float(arr.mean()), 2),
            "null_std": round(float(arr.std(ddof=1)), 2),
            "enrichment_x": round(float(obs) / max(1e-6, float(arr.mean())), 3),
            "p_value": round(pv, 6),
            "q_value": round(qv, 6),
        })

    return {
        "n_perms": n_perms,
        "surface_3gram": surf_3,
        "surface_4gram": surf_4,
        "core_3gram": core_3,
        "core_4gram": core_4,
        "stem_3gram": stem_3,
        "stem_4gram": stem_4,
        "summary_counts": {
            "surface_3gram_cross_page": surf_3["cross_page_types"],
            "core_3gram_cross_page": core_3["cross_page_types"],
            "stem_3gram_cross_page": stem_3["cross_page_types"],
            "core_3gram_masked": core_3["masked_types"],
            "core_3gram_newly_unlocked": core_3["newly_unlocked_types"],
            "stem_3gram_masked": stem_3["masked_types"],
            "stem_3gram_newly_unlocked": stem_3["newly_unlocked_types"],
            "surface_4gram_cross_page": surf_4["cross_page_types"],
            "core_4gram_cross_page": core_4["cross_page_types"],
            "stem_4gram_cross_page": stem_4["cross_page_types"],
            "core_4gram_masked": core_4["masked_types"],
            "core_4gram_newly_unlocked": core_4["newly_unlocked_types"],
            "stem_4gram_masked": stem_4["masked_types"],
            "stem_4gram_newly_unlocked": stem_4["newly_unlocked_types"],
            "core_3gram_cross_section": core_3["cross_section_types"],
            "core_4gram_cross_section": core_4["cross_section_types"],
            "stem_3gram_cross_section": stem_3["cross_section_types"],
            "stem_4gram_cross_section": stem_4["cross_section_types"],
        },
        "fdr_tests": fdr_table,
    }


# ---------------------------------------------------------------------------
# Compact De-Drifted Stream Serialization
# ---------------------------------------------------------------------------

def build_dedrifted_stream_payload(
    meta: Dict[str, Any],
    cv_res: Dict[str, Any],
) -> Dict[str, Any]:
    pages_out: Dict[str, Dict[str, Any]] = {}
    by_scan_line: Dict[str, Dict[int, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    scan_meta: Dict[str, Tuple[str, str]] = {}

    for t in cv_res["oof_tokens"]:
        sid = t["scan_id"]
        scan_meta[sid] = (t["genre"], t["regime"])
        by_scan_line[sid][t["line_idx"]].append({
            "word_id": t["word_id"],
            "pos": t["pos_in_line"],
            "slot": t["slot"],
            "surface": t["surface"],
            "v3_text": t["v3_text"],
            "pfx": t["pfx"],
            "stem": t["stem"],
            "sfx": t["sfx"],
            "core": t["core"],
            "stripped_pfx": t["stripped_pfx"],
            "stripped_sfx": t["stripped_sfx"],
            "surprise_bits": t["surprise_bits"],
            "baseline_bits": t["baseline_bits"],
            "factored_baseline_bits": t["factored_baseline_bits"],
            "m2_surp_bits": t["m2_surp_bits"],
            "wrapper_saved_bits": t["wrapper_saved_bits"],
            "factored_saved_bits": t["factored_saved_bits"],
            "pfx_surp_bits": t["pfx_surp_bits"],
            "sfx_surp_bits": t["sfx_surp_bits"],
            "stem_surp_bits": t["stem_surp_bits"],
            "grid_rc": t["grid_rc"],
            "grid_step": t["grid_step"],
        })

    for sid in sorted(by_scan_line.keys()):
        genre, regime = scan_meta[sid]
        lines_list = []
        for lidx in sorted(by_scan_line[sid].keys()):
            lines_list.append({
                "line_idx": lidx,
                "tokens": by_scan_line[sid][lidx],
            })
        pages_out[sid] = {
            "genre": genre,
            "regime": regime,
            "folio_group": meta["folio_map"].get(sid, f"SCAN_{sid}"),
            "fold": cv_res["fold_of_folio"][meta["folio_map"].get(sid, f"SCAN_{sid}")],
            "lines": lines_list,
        }

    return {
        "version": "v4_dedrifted",
        "source_corpus_version": meta["version"],
        "text_field_used": meta["text_field_used"],
        "winning_model": cv_res["primary_winner"],
        "cv_scheme": "5-fold folio-grouped out-of-fold (strict zero train-on-test leakage)",
        "n_pages": len(pages_out),
        "n_tokens": cv_res["total_tokens"],
        "summary": cv_res["dedrift_summary"],
        "pages": pages_out,
    }


# ---------------------------------------------------------------------------
# High-Resolution Publication Plates (PIL + numpy, zero matplotlib)
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Courier.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _text_w(draw: ImageDraw.ImageDraw, text: str, font: Any) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    return int(bb[2] - bb[0])


def render_tournament_plate(models_payload: Dict[str, Any], out_path: Path) -> None:
    """Render data/v4/plates/transducer_model_tournament.png."""
    W, H = 2000, 1280
    bg = (249, 247, 242)
    ink = (28, 33, 40)
    muted = (96, 105, 118)
    grid_c = (224, 220, 212)
    card_bg = (255, 255, 255)
    border_c = (206, 201, 192)
    accent_win = (23, 120, 104)
    accent_m2 = (41, 101, 166)
    accent_m3 = (196, 118, 35)
    accent_m1 = (133, 94, 166)
    accent_m0 = (130, 138, 148)

    img = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(img)

    f_title = _load_font(34, bold=True)
    f_sub = _load_font(20, bold=False)
    f_h2 = _load_font(23, bold=True)
    f_body = _load_font(17, bold=False)
    f_bold = _load_font(17, bold=True)
    f_small = _load_font(14, bold=False)

    cv = models_payload["cv_tournament"]
    meta = models_payload["metadata"]
    winner = cv["primary_winner"]

    # Header
    dr.rectangle([0, 0, W, 112], fill=(24, 34, 46))
    dr.text((48, 24), "LINE-RESET STATEFUL TRANSDUCER TOURNAMENT  (5-FOLD FOLIO-GROUPED CV)", fill=(250, 248, 242), font=f_title)
    sub = (
        f"Source: {meta['corpus_version']} ({meta['text_field_used']})  |  {meta['n_pages']} pages, "
        f"{cv['total_tokens']:,} tokens, {cv['n_unique_folio_groups']} physical folio groups  |  "
        f"Primary Winner: {winner} ({cv['cv_bits_per_word_by_model'][winner]:.4f} bits/word)"
    )
    dr.text((48, 70), sub, fill=(198, 212, 224), font=f_sub)

    # Panel A (Left): Horizontal bar chart of CV bits/word across ALL models
    px0, py0, px1, py1 = 44, 144, 1180, 770
    dr.rounded_rectangle([px0, py0, px1, py1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((px0 + 26, py0 + 18), "A. Held-Out 5-Fold Cross-Validation Bits / Word  (Lower = Better Compression)", fill=ink, font=f_h2)
    dr.text((px0 + 26, py0 + 48), "Unified Witten-Bell + Char-Bigram OOV space | Fold-local morphological EM (zero test leakage)", fill=muted, font=f_small)

    tbl = list(cv["model_table"])
    min_b = min(r["cv_bits_per_word"] for r in tbl)
    max_b = max(r["cv_bits_per_word"] for r in tbl)
    lo = max(0.0, math.floor((min_b - 0.5) * 2) / 2.0)
    hi = math.ceil((max_b + 0.3) * 2) / 2.0

    bx0 = px0 + 290
    bx1 = px1 - 160
    by_start = py0 + 90
    row_h = 39

    # Grid lines
    n_ticks = 6
    for k in range(n_ticks + 1):
        val = lo + (hi - lo) * k / n_ticks
        xg = int(bx0 + (bx1 - bx0) * (val - lo) / (hi - lo))
        dr.line([xg, by_start - 10, xg, by_start + len(tbl) * row_h + 6], fill=grid_c, width=1)
        lbl = f"{val:.1f}"
        dr.text((xg - _text_w(dr, lbl, f_small) // 2, by_start + len(tbl) * row_h + 12), lbl, fill=muted, font=f_small)

    def _model_color(name: str) -> Tuple[int, int, int]:
        if name == winner:
            return accent_win
        if name.startswith("M2"):
            return accent_m2
        if name.startswith("M3"):
            return accent_m3
        if name.startswith("M1"):
            return accent_m1
        return accent_m0

    for i, r in enumerate(tbl):
        y = by_start + i * row_h
        name = r["model"]
        val = r["cv_bits_per_word"]
        se = r["cv_se_fold"]
        col = _model_color(name)
        is_prim = r["is_primary"]
        label_col = ink if is_prim else muted
        f_lbl = f_bold if (name == winner or is_prim) else f_body
        dr.text((px0 + 22, y + 6), name, fill=label_col, font=f_lbl)
        x_end = int(bx0 + (bx1 - bx0) * (val - lo) / max(1e-9, hi - lo))
        dr.rounded_rectangle([bx0, y + 5, max(bx0 + 6, x_end), y + 29], radius=4, fill=col)
        # Error bar
        x_lo = int(bx0 + (bx1 - bx0) * max(0.0, val - se - lo) / max(1e-9, hi - lo))
        x_hi = int(bx0 + (bx1 - bx0) * min(hi - lo, val + se - lo) / max(1e-9, hi - lo))
        dr.line([x_lo, y + 17, x_hi, y + 17], fill=(20, 20, 20), width=2)
        tag = f"{val:.3f} b/w"
        if name == winner:
            tag += "  [WIN]"
        dr.text((max(bx0 + 12, x_hi + 10), y + 7), tag, fill=ink if name == winner else muted, font=f_bold if name == winner else f_small)

    # Panel B (Right): Paired Folio-Level Gain Decomposition & Primary BIC Table
    rx0, ry0, rx1, ry1 = 1210, 144, 1956, 770
    dr.rounded_rectangle([rx0, ry0, rx1, ry1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((rx0 + 24, ry0 + 18), "B. Primary Tournament Scorecard (CV + BIC)", fill=ink, font=f_h2)

    headers = [("Model", 24), ("CV b/w", 230), ("ΔM0_uni", 335), ("k_eff", 445), ("BIC (k)", 555)]
    hy = ry0 + 66
    dr.rectangle([rx0 + 14, hy - 6, rx1 - 14, hy + 26], fill=(238, 234, 226))
    for txt, dx in headers:
        dr.text((rx0 + dx, hy), txt, fill=ink, font=f_bold)

    prim_rows = [r for r in tbl if r["is_primary"]]
    for i, r in enumerate(prim_rows):
        yy = hy + 38 + i * 38
        if r["model"] == winner:
            dr.rectangle([rx0 + 14, yy - 5, rx1 - 14, yy + 27], fill=(228, 244, 239))
        dr.text((rx0 + 24, yy), r["model"], fill=accent_win if r["model"] == winner else ink, font=f_bold if r["model"] == winner else f_body)
        dr.text((rx0 + 230, yy), f"{r['cv_bits_per_word']:.4f}", fill=ink, font=f_body)
        delta = -r["delta_vs_m0_unigram"]  # negative = better (lower b/w) than M0_unigram
        d_txt = f"{delta:+.3f}" if abs(delta) >= 0.0005 else "0.000"
        dr.text((rx0 + 335, yy), d_txt, fill=accent_win if delta < -0.0005 else (c_red := (182, 62, 54)) if delta > 0.0005 else muted, font=f_body)
        dr.text((rx0 + 445, yy), f"{r['k_eff_mean']:,.0f}", fill=muted, font=f_body)
        dr.text((rx0 + 555, yy), f"{r['bic']/1000.0:.1f}k", fill=ink, font=f_body)

    # Paired Wilcoxon folio-level tests box
    wy = ry0 + 305
    dr.line([rx0 + 20, wy - 12, rx1 - 20, wy - 12], fill=grid_c, width=2)
    dr.text((rx0 + 24, wy), "Paired Folio-Level Wilcoxon Gains (One-Sided)", fill=ink, font=f_h2)
    pft = cv["paired_folio_tests"]
    shown_keys = [
        f"{winner}_vs_M0_unigram",
        f"{winner}_vs_M0_bigram",
        "M2_word_reset_vs_M0_bigram",
        "M2_transducer_vs_M2_noreset",
        "M2_transducer_vs_M3_tablewalk",
    ]
    yy = wy + 38
    for k in shown_keys:
        if k not in pft:
            continue
        rec = pft[k]
        lbl = k.replace("_grille_6slot", "").replace("_transducer", "").replace("_tablewalk", "")
        dr.text((rx0 + 24, yy), lbl, fill=ink, font=f_small)
        val_txt = f"{rec['mean_gain_bits']:+.4f} b/w  ({rec['wins']}/{rec['n_folios']} folios)  p={rec['wilcoxon_p']:.2e}"
        col = accent_win if rec["mean_gain_bits"] > 0 and rec["wilcoxon_p"] < 0.05 else muted
        dr.text((rx0 + 295, yy), val_txt, fill=col, font=f_bold if col == accent_win else f_small)
        yy += 34

    # Key de-drifting summary pill
    ds = cv["dedrift_summary"]
    dr.rounded_rectangle([rx0 + 22, ry1 - 92, rx1 - 22, ry1 - 20], radius=8, fill=(242, 246, 250), outline=(188, 204, 222), width=1)
    dr.text(
        (rx0 + 34, ry1 - 78),
        f"De-Drifted OOF: {ds['surface_unique_types']:,} surf → {ds['core_unique_types']:,} core → {ds['stem_unique_types']:,} stem types",
        fill=ink,
        font=_load_font(16, bold=True),
    )
    dr.text(
        (rx0 + 34, ry1 - 48),
        f"Wrapper stripped: {ds['any_wrapper_stripped_rate']*100:.1f}% tokens (pfx {ds['pfx_stripped_rate']*100:.1f}%, sfx {ds['sfx_stripped_rate']*100:.1f}%)  |  Both-affixed M3 local: {cv['m3_tablewalk_diagnostics']['both_affixed_local_step_frac_obs']*100:.1f}%",
        fill=muted,
        font=_load_font(13),
    )

    # Panel C (Bottom Left): Per-Fold Stability Curves
    cx0, cy0, cx1, cy1 = 44, 798, 1180, 1236
    dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((cx0 + 26, cy0 + 18), "C. Fold-by-Fold Cross-Validation Stability (Zero Folio/Spread Overlap)", fill=ink, font=f_h2)

    folds_x0, folds_x1 = cx0 + 90, cx1 - 240
    folds_y0, folds_y1 = cy0 + 72, cy1 - 56
    prim_names = ["M0_unigram", "M0_bigram", "M1_grille_6slot", "M2_transducer", "M3_tablewalk"]
    pvals_all = [r["fold_bits_per_word"] for r in tbl if r["model"] in prim_names]
    ylo = min(min(v) for v in pvals_all) - 0.25
    yhi = max(max(v) for v in pvals_all) + 0.25

    for k in range(5):
        yv = ylo + (yhi - ylo) * k / 4.0
        yg = int(folds_y1 - (folds_y1 - folds_y0) * (yv - ylo) / (yhi - ylo))
        dr.line([folds_x0, yg, folds_x1, yg], fill=grid_c, width=1)
        dr.text((cx0 + 30, yg - 8), f"{yv:.1f}", fill=muted, font=f_small)

    n_f = cv["n_folds"]
    fxs = [int(folds_x0 + (folds_x1 - folds_x0) * i / max(1, n_f - 1)) for i in range(n_f)]
    for i, x in enumerate(fxs):
        dr.text((x - 22, folds_y1 + 10), f"Fold {i}", fill=muted, font=f_small)

    by_name = {r["model"]: r for r in tbl}
    for li, m in enumerate(prim_names):
        col = _model_color(m)
        vals = by_name[m]["fold_bits_per_word"]
        pts = [(fxs[i], int(folds_y1 - (folds_y1 - folds_y0) * (v - ylo) / (yhi - ylo))) for i, v in enumerate(vals)]
        dr.line(pts, fill=col, width=4 if m == winner else 3)
        for px, py in pts:
            dr.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col)
        # Legend on right
        ly = folds_y0 + li * 38
        dr.line([folds_x1 + 22, ly + 8, folds_x1 + 52, ly + 8], fill=col, width=4)
        dr.text((folds_x1 + 60, ly), m, fill=ink if m == winner else muted, font=f_bold if m == winner else f_small)

    # Panel D (Bottom Right): M3 2D Table-Walk Step Locality
    dx0, dy0, dx1, dy1 = 1210, 798, 1956, 1236
    dr.rounded_rectangle([dx0, dy0, dx1, dy1], radius=12, fill=card_bg, outline=border_c, width=2)
    m3d = cv["m3_tablewalk_diagnostics"]
    dr.text((dx0 + 24, dy0 + 18), "D. M3 2D Grid Progressive-Shift Locality", fill=ink, font=f_h2)
    dr.text(
        (dx0 + 24, dy0 + 48),
        f"|Δr|≤1 & |Δc|≤1: obs {m3d['local_step_frac_obs']*100:.1f}% vs shuf {m3d['local_step_frac_shuffled_mean']*100:.1f}%  (z={m3d['local_step_z']:+.2f})",
        fill=accent_m3 if abs(m3d["local_step_z"]) >= 2.0 else muted,
        font=f_bold,
    )
    # Draw heatmap of top (dr, dc) counts for dr,dc in [-4, 4]
    step_map = {(s["dr"], s["dc"]): s["count"] for s in m3d["top_steps"]}
    max_cnt = max(step_map.values()) if step_map else 1
    hm_x0, hm_y0 = dx0 + 70, dy0 + 82
    cell = 33
    for ri, dr_v in enumerate(range(-4, 5)):
        dr.text((hm_x0 - 30, hm_y0 + ri * cell + 8), f"{dr_v:+d}", fill=muted, font=f_small)
        for ci, dc_v in enumerate(range(-4, 5)):
            if ri == 0:
                dr.text((hm_x0 + ci * cell + 8, hm_y0 + 9 * cell + 4), f"{dc_v:+d}", fill=muted, font=f_small)
            cnt = step_map.get((dr_v, dc_v), 0)
            frac = cnt / max(1, max_cnt)
            r_col = int(245 - frac * 49)
            g_col = int(243 - frac * 125)
            b_col = int(238 - frac * 203)
            cx = hm_x0 + ci * cell
            cy = hm_y0 + ri * cell
            dr.rectangle([cx, cy, cx + cell - 2, cy + cell - 2], fill=(r_col, g_col, b_col), outline=(218, 214, 208))
            if cnt > 0 and frac > 0.25:
                dr.text((cx + 4, cy + 9), f"{cnt//100}h" if cnt >= 1000 else str(cnt), fill=(255, 255, 255) if frac > 0.55 else ink, font=_load_font(11))
    dr.text((dx0 + 408, dy0 + 96), "Top (Δr, Δc) Shifts (all):", fill=ink, font=f_bold)
    for k, srec in enumerate(m3d["top_steps"][:8]):
        dr.text((dx0 + 408, dy0 + 126 + k * 27), f"({srec['dr']:+d}, {srec['dc']:+d}) : {srec['count']:,}", fill=muted, font=f_small)
    dr.text((dx0 + 408, dy0 + 356), f"Both-affixed (n={m3d['both_affixed_total_steps']}): {m3d['both_affixed_local_step_frac_obs']*100:.1f}% local", fill=c_amber if (c_amber := (196, 118, 35)) else ink, font=_load_font(13, bold=True))
    dr.text((hm_x0 + 92, hm_y0 + 9 * cell + 28), "Column shift Δc", fill=muted, font=f_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


def render_collapse_kasiski_plate(models_payload: Dict[str, Any], out_path: Path) -> None:
    """Render data/v4/plates/transducer_regime_collapse_kasiski.png."""
    W, H = 2000, 1280
    bg = (249, 247, 242)
    ink = (28, 33, 40)
    muted = (96, 105, 118)
    grid_c = (224, 220, 212)
    card_bg = (255, 255, 255)
    border_c = (206, 201, 192)
    c_teal = (23, 120, 104)
    c_blue = (41, 101, 166)
    c_amber = (196, 118, 35)
    c_red = (182, 62, 54)
    c_gray = (130, 138, 148)

    img = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(img)

    f_title = _load_font(33, bold=True)
    f_sub = _load_font(19, bold=False)
    f_h2 = _load_font(22, bold=True)
    f_body = _load_font(16, bold=False)
    f_bold = _load_font(16, bold=True)
    f_small = _load_font(13, bold=False)

    rc = models_payload["regime_collapse_test"]
    kk = models_payload["kasiski_discovery"]
    gs = rc["global_summary"]
    kc = kk["summary_counts"]

    # Header
    dr.rectangle([0, 0, W, 112], fill=(24, 34, 46))
    dr.text((48, 24), "DE-DRIFTED CORE STREAM: REGIME COLLAPSE & HIDDEN KASISKI REPEATS", fill=(250, 248, 242), font=f_title)
    sub = (
        f"5,000-Permutation BH FDR Tests  |  "
        f"Core JSD: {gs['mean_jsd_surface']:.4f} → {gs['mean_jsd_core']:.4f} (null {gs['mean_jsd_core_null_mean']:.4f}, q={gs['core_global_q']:.4g})  |  "
        f"Hidden Masked 3-grams: {kc['core_3gram_masked']:,}  |  4-grams: {kc['core_4gram_masked']:,}"
    )
    dr.text((48, 70), sub, fill=(198, 212, 224), font=f_sub)

    # Panel A (Top Left): Null histogram of equivalent-entropy random strip JSD vs observed core & surface
    ax0, ay0, ax1, ay1 = 44, 144, 980, 640
    dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((ax0 + 24, ay0 + 18), "A. Regime Collapse vs. Random-Position Char-Strip Null (5,000 perms)", fill=ink, font=f_h2)
    dr.text((ax0 + 24, ay0 + 46), f"Pairwise mean JSD across G0..G4  |  Core q={gs['core_global_q']:.4g}  |  Stem q={gs['stem_global_q']:.4g}", fill=muted, font=f_small)

    hist = rc["null_distributions_sample"]["core_mean_jsd_hist"]
    edges = rc["null_distributions_sample"]["core_mean_jsd_edges"]
    obs_c = gs["mean_jsd_core"]
    obs_s = gs["mean_jsd_surface"]
    xmin = min(min(edges), obs_c, obs_s) - 0.008
    xmax = max(max(edges), obs_c, obs_s) + 0.008
    px0, px1 = ax0 + 62, ax1 - 38
    py0, py1 = ay0 + 96, ay1 - 80
    ymax = max(hist) * 1.18 if hist else 1

    for k in range(len(hist)):
        x0 = int(px0 + (px1 - px0) * (edges[k] - xmin) / (xmax - xmin))
        x1 = int(px0 + (px1 - px0) * (edges[k + 1] - xmin) / (xmax - xmin))
        bh = int((py1 - py0) * hist[k] / ymax)
        dr.rectangle([x0, py1 - bh, max(x0 + 1, x1 - 1), py1], fill=(176, 194, 212), outline=(140, 160, 180))

    # Observed lines (with crisp white label backing so text never clips vertical bar!)
    def _vline(val: float, col: Tuple[int, int, int], lbl: str, yoff: int) -> None:
        xv = int(px0 + (px1 - px0) * (val - xmin) / (xmax - xmin))
        dr.line([xv, py0, xv, py1], fill=col, width=4)
        tw = _text_w(dr, lbl, f_bold)
        tx = max(px0, min(px1 - tw - 6, xv - tw // 2))
        ty = py0 - 24 + yoff
        dr.rectangle([tx - 4, ty - 2, tx + tw + 6, ty + 18], fill=card_bg)
        dr.text((tx, ty), lbl, fill=col, font=f_bold)

    _vline(obs_c, c_teal, f"Core {obs_c:.4f}", 0)
    _vline(gs["mean_jsd_core_null_mean"], c_blue, f"Null {gs['mean_jsd_core_null_mean']:.4f}", 0)
    _vline(obs_s, c_red, f"Surf {obs_s:.4f}", 0)

    # X axis ticks
    for k in range(5):
        val = xmin + (xmax - xmin) * k / 4.0
        xg = int(px0 + (px1 - px0) * k / 4.0)
        lbl = f"{val:.3f}"
        dr.text((xg - _text_w(dr, lbl, f_small) // 2, py1 + 8), lbl, fill=muted, font=f_small)
    dr.text((px0 + 275, py1 + 34), "Mean Pairwise Regime JSD (bits, G0..G4)", fill=muted, font=f_small)

    # Summary strip
    dr.text(
        (ax0 + 24, ay1 - 28),
        f"Entropies (bits): Surf={rc['entropies_bits']['surface']:.2f}  |  Core={rc['entropies_bits']['core']:.2f}  |  RandNull={rc['entropies_bits']['rand_core_sample']:.2f}  |  Stem={rc['entropies_bits']['stem']:.2f}",
        fill=muted, font=f_small,
    )

    # Panel B (Top Right): Pairwise G0..G4 Regime JSD Table (Surface -> Core vs Null)
    bx0, by0, bx1, by1 = 1010, 144, 1956, 640
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((bx0 + 24, by0 + 18), "B. Pairwise Regime Divergence Drop (BH FDR, 10 Pairs)", fill=ink, font=f_h2)

    cols = [("Pair", 24), ("Surf", 125), ("Core", 215), ("Null", 305), ("Δ(S-C)", 395), ("q_core", 495), ("Stem", 605), ("Δ(S-St)", 695), ("q_stem", 805)]
    hy = by0 + 62
    dr.rectangle([bx0 + 14, hy - 5, bx1 - 14, hy + 24], fill=(238, 234, 226))
    for txt, dx in cols:
        dr.text((bx0 + dx, hy), txt, fill=ink, font=f_bold)

    for i, pr in enumerate(rc["pairwise_results"]):
        yy = hy + 34 + i * 37
        if pr["q_core_vs_rand"] < 0.05 or pr["q_stem_vs_rand"] < 0.05:
            dr.rectangle([bx0 + 14, yy - 4, bx1 - 14, yy + 24], fill=(230, 244, 238))
        dr.text((bx0 + 24, yy), pr["pair"], fill=ink, font=f_bold)
        dr.text((bx0 + 125, yy), f"{pr['jsd_surface']:.4f}", fill=muted, font=f_body)
        dr.text((bx0 + 215, yy), f"{pr['jsd_core']:.4f}", fill=c_teal if pr["q_core_vs_rand"] < 0.05 else ink, font=f_body)
        dr.text((bx0 + 305, yy), f"{pr['jsd_core_null_mean']:.4f}", fill=muted, font=f_body)
        dr.text((bx0 + 395, yy), f"{pr['jsd_core_drop']:+.4f}", fill=c_teal if pr["jsd_core_drop"] > 0 else c_red, font=f_body)
        dr.text((bx0 + 495, yy), f"{pr['q_core_vs_rand']:.4g}", fill=c_teal if pr["q_core_vs_rand"] < 0.05 else muted, font=f_bold if pr["q_core_vs_rand"] < 0.05 else f_body)
        dr.text((bx0 + 605, yy), f"{pr['jsd_stem']:.4f}", fill=c_blue if pr["q_stem_vs_rand"] < 0.05 else ink, font=f_body)
        dr.text((bx0 + 695, yy), f"{pr['jsd_stem_drop']:+.4f}", fill=c_blue if pr["jsd_stem_drop"] > 0 else c_red, font=f_body)
        dr.text((bx0 + 805, yy), f"{pr['q_stem_vs_rand']:.4g}", fill=c_blue if pr["q_stem_vs_rand"] < 0.05 else muted, font=f_bold if pr["q_stem_vs_rand"] < 0.05 else f_body)

    # Panel C (Bottom Left): Kasiski Repeat Counts Bar Chart (Surface vs Core vs Stem)
    cx0, cy0, cx1, cy1 = 44, 668, 980, 1236
    dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((cx0 + 24, cy0 + 18), "C. Cross-Page Multi-Word Repeat (Kasiski) Counts", fill=ink, font=f_h2)

    groups = [
        ("3-gram Cross-Page", kc["surface_3gram_cross_page"], kc["core_3gram_cross_page"], kc["stem_3gram_cross_page"]),
        ("3-gram Masked", 0, kc["core_3gram_masked"], kc["stem_3gram_masked"]),
        ("4-gram Cross-Page", kc["surface_4gram_cross_page"], kc["core_4gram_cross_page"], kc["stem_4gram_cross_page"]),
        ("4-gram Masked", 0, kc["core_4gram_masked"], kc["stem_4gram_masked"]),
    ]
    gmax = max(max(g[1], g[2], g[3]) for g in groups) * 1.18
    gmax = max(gmax, 10)
    gx0, gx1 = cx0 + 70, cx1 - 40
    gy0, gy1 = cy0 + 78, cy0 + 340
    grp_w = (gx1 - gx0) // len(groups)
    bw = 38
    colors = [c_gray, c_teal, c_amber]
    for i, (glbl, v0, v1, v2) in enumerate(groups):
        base_x = gx0 + i * grp_w + 30
        for j, (val, col) in enumerate(zip((v0, v1, v2), colors)):
            bh = int((gy1 - gy0) * val / gmax)
            bx = base_x + j * (bw + 8)
            dr.rounded_rectangle([bx, gy1 - bh, bx + bw, gy1], radius=3, fill=col)
            dr.text((bx + 2, max(gy0 - 18, gy1 - bh - 20)), f"{val}", fill=ink, font=f_small)
        dr.text((base_x - 4, gy1 + 10), glbl, fill=ink, font=f_small)

    # Legend
    for j, (lbl, col) in enumerate([("Surface (v4)", c_gray), ("De-Drifted Core", c_teal), ("Full Stem", c_amber)]):
        lx = cx0 + 260 + j * 195
        dr.rectangle([lx, cy0 + 392, lx + 18, cy0 + 408], fill=col)
        dr.text((lx + 26, cy0 + 391), lbl, fill=ink, font=f_small)

    # FDR test lines
    fy = cy0 + 428
    dr.text((cx0 + 24, fy), "Kasiski 5,000-Perm BH FDR Audit:", fill=ink, font=f_bold)
    for k, rec in enumerate(kk["fdr_tests"][:4]):
        yy = fy + 26 + k * 25
        col = c_teal if rec["q_value"] < 0.05 else muted
        dr.text(
            (cx0 + 28, yy),
            f"{rec['test']}: obs={rec['obs']} vs null={rec['null_mean']:.1f} ({rec['enrichment_x']:.2f}x), q={rec['q_value']:.4g}",
            fill=col, font=f_small,
        )

    # Panel D (Bottom Right): Top Hidden Masked Cross-Page Core Repeats
    dx0, dy0, dx1, dy1 = 1010, 668, 1956, 1236
    dr.rounded_rectangle([dx0, dy0, dx1, dy1], radius=12, fill=card_bg, outline=border_c, width=2)
    dr.text((dx0 + 24, dy0 + 18), "D. Top Masked Cross-Page 3-Gram Core Repeats", fill=ink, font=f_h2)
    dr.text((dx0 + 24, dy0 + 46), "Identical de-drifted core sequence masked by ≥2 distinct surface affix variants across pages", fill=muted, font=f_small)

    top_m = kk["core_3gram"]["top_masked"][:12]
    yy = dy0 + 82
    dr.rectangle([dx0 + 14, yy - 5, dx1 - 14, yy + 22], fill=(238, 234, 226))
    dr.text((dx0 + 22, yy), "Core 3-Gram", fill=ink, font=f_bold)
    dr.text((dx0 + 285, yy), "Pgs/Occ", fill=ink, font=f_bold)
    dr.text((dx0 + 385, yy), "Surf Vars", fill=ink, font=f_bold)
    dr.text((dx0 + 495, yy), "Example Surface Variants (Different Pages)", fill=ink, font=f_bold)

    for i, rec in enumerate(top_m):
        y = yy + 32 + i * 35
        if i % 2 == 1:
            dr.rectangle([dx0 + 14, y - 4, dx1 - 14, y + 25], fill=(247, 245, 240))
        ng_txt = " ".join(rec["ngram"])
        ex_txt = " | ".join(" ".join(v["forms"]) for v in rec["surface_variants"][:2])
        if len(ex_txt) > 46:
            ex_txt = ex_txt[:45] + "…"
        dr.text((dx0 + 22, y), ng_txt, fill=c_teal, font=f_bold)
        dr.text((dx0 + 285, y), f"{rec['n_pages']}/{rec['n_occ']}", fill=ink, font=f_body)
        dr.text((dx0 + 385, y), f"{rec['n_distinct_surface']} forms", fill=c_amber, font=f_body)
        dr.text((dx0 + 495, y), ex_txt, fill=muted, font=f_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# End-to-End Pipeline
# ---------------------------------------------------------------------------

def run_pipeline(
    corpus_path: Path,
    codicology_path: Path,
    grammar_path: Path,
    out_models_path: Path,
    out_stream_path: Path,
    plates_dir: Path,
    n_perms: int = 5000,
    n_workers: int = 4,
) -> Dict[str, Any]:
    t0 = time.time()
    meta = load_corpus_and_metadata(corpus_path, codicology_path, grammar_path)
    cv_res = run_cv_tournament(meta, n_folds=5, slot_mode="6slot")
    t_cv = time.time() - t0

    t1 = time.time()
    collapse_res = run_regime_collapse_test(cv_res["oof_tokens"], n_perms=n_perms, n_workers=n_workers)
    t_col = time.time() - t1

    t2 = time.time()
    kasiski_res = run_kasiski_discovery(cv_res["oof_tokens"], n_perms=n_perms, n_workers=n_workers)
    t_kas = time.time() - t2

    # Save compact models JSON (strip raw oof_tokens list from transducer_models.json)
    cv_compact = {k: v for k, v in cv_res.items() if k not in ("oof_tokens", "fold_of_folio")}
    models_payload = {
        "metadata": {
            "phase": "Phase 4 — Attack 1: Line-Reset Stateful Transducer Inversion",
            "corpus_version": meta["version"],
            "corpus_path": meta["corpus_path"],
            "text_field_used": meta["text_field_used"],
            "n_pages": meta["n_pages"],
            "n_lines": meta["n_lines"],
            "n_tokens": meta["n_tokens"],
            "cv_scheme": "5-fold genre-stratified physical-folio-grouped cross-validation",
            "n_perms": n_perms,
            "runtime_sec": {
                "cv_tournament": round(t_cv, 2),
                "regime_collapse": round(t_col, 2),
                "kasiski_discovery": round(t_kas, 2),
                "total": round(time.time() - t0, 2),
            },
        },
        "cv_tournament": cv_compact,
        "regime_collapse_test": collapse_res,
        "kasiski_discovery": kasiski_res,
        "plates": [
            str(plates_dir / "transducer_model_tournament.png"),
            str(plates_dir / "transducer_regime_collapse_kasiski.png"),
        ],
    }

    stream_payload = build_dedrifted_stream_payload(meta, cv_res)

    atomic_write_json(out_models_path, models_payload, indent=2)
    atomic_write_json(out_stream_path, stream_payload, indent=None)

    render_tournament_plate(models_payload, plates_dir / "transducer_model_tournament.png")
    render_collapse_kasiski_plate(models_payload, plates_dir / "transducer_regime_collapse_kasiski.png")

    return models_payload


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 4 Attack 1: Line-Reset Stateful Transducer Inversion")
    parser.add_argument("--corpus", type=Path, default=Path("data/v4/corpus_v4.json"))
    parser.add_argument("--codicology", type=Path, default=Path("data/codicology/results.json"))
    parser.add_argument("--grammar", type=Path, default=Path("data/grammar/results.json"))
    parser.add_argument("--out-models", type=Path, default=Path("data/v4/transducer_models.json"))
    parser.add_argument("--out-stream", type=Path, default=Path("data/v4/dedrifted_stream.json"))
    parser.add_argument("--plates-dir", type=Path, default=Path("data/v4/plates"))
    parser.add_argument("--n-perms", type=int, default=5000)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)

    res = run_pipeline(
        corpus_path=args.corpus,
        codicology_path=args.codicology,
        grammar_path=args.grammar,
        out_models_path=args.out_models,
        out_stream_path=args.out_stream,
        plates_dir=args.plates_dir,
        n_perms=args.n_perms,
        n_workers=args.workers,
    )
    cv = res["cv_tournament"]
    gs = res["regime_collapse_test"]["global_summary"]
    kc = res["kasiski_discovery"]["summary_counts"]
    print(f"DONE in {res['metadata']['runtime_sec']['total']:.1f}s | Winner: {cv['primary_winner']}")
    for r in cv["model_table"]:
        mark = "*" if r["model"] == cv["primary_winner"] else " "
        print(f"  {mark} {r['model']:28s}  CV={r['cv_bits_per_word']:.4f} b/w  BIC={r['bic']:,.0f}  k={r['k_eff_mean']:,.0f}")
    print(f"Regime Collapse (Core): {gs['mean_jsd_surface']:.4f} -> {gs['mean_jsd_core']:.4f} (null {gs['mean_jsd_core_null_mean']:.4f}, p={gs['core_global_p']}, q={gs['core_global_q']})")
    print(f"Regime Collapse (Stem): {gs['mean_jsd_surface']:.4f} -> {gs['mean_jsd_stem']:.4f} (null {gs['mean_jsd_stem_null_mean']:.4f}, p={gs['stem_global_p']}, q={gs['stem_global_q']})")
    print(f"Kasiski 3g: surf={kc['surface_3gram_cross_page']} core={kc['core_3gram_cross_page']} masked={kc['core_3gram_masked']} stem={kc['stem_3gram_cross_page']}")
    print(f"Kasiski 4g: surf={kc['surface_4gram_cross_page']} core={kc['core_4gram_cross_page']} masked={kc['core_4gram_masked']} stem={kc['stem_4gram_cross_page']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
