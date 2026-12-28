#!/usr/bin/env python3
"""Phase 4 Non-Linguistic Formal Logic, Coordinate Lattices, Term-Rewriting Algebra
& Diagram-Graph Homomorphism Analysis.

Strictly tabula rasa & mathematical: tests whether the manuscript implements a
formal, combinatorial, coordinate-lattice, or term-rewriting calculus designed
by human authors rather than natural prose or a classical substitution cipher.
Zero external historical theories, zero hardcoded alphabets, zero hallucinated
plaintext translations.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
V3_DIR = DATA_DIR / "v3"
V4_DIR = DATA_DIR / "v4"
V4_PLATES_DIR = V4_DIR / "plates"

DEFAULT_N_PERM = 5000
DEFAULT_SEED = 20261222
DEFAULT_FDR_ALPHA = 0.001
MAX_TRS_BASIS = 24  # strictly < 25 rules

PLATE_FILES = {
    "boolean_lattice_axioms": "logic_boolean_lattice_axioms.png",
    "term_rewriting_traces": "logic_term_rewriting_traces.png",
    "formal_vs_prose_verdict": "logic_formal_vs_prose_verdict.png",
}

# Sentinel values excluded from non-tautological Boolean axioms
SENTINELS = frozenset({"NONE", "EMPTY", "OTHER", "MULTI", ""})

# Six canonical TRS operators + fallback
OP_ECHO = "OP_ECHO"
OP_EXPAND_MULT = "OP_EXPAND_MULT"
OP_CONTRACT = "OP_CONTRACT"
OP_SHIFT_PFX = "OP_SHIFT_PFX"
OP_SHIFT_SFX = "OP_SHIFT_SFX"
OP_SUBST_CORE = "OP_SUBST_CORE"
OP_JUMP = "OP_JUMP"
TRS_OPERATORS = (
    OP_ECHO,
    OP_EXPAND_MULT,
    OP_CONTRACT,
    OP_SHIFT_PFX,
    OP_SHIFT_SFX,
    OP_SUBST_CORE,
)


# ---------------------------------------------------------------------------
# IO & Exact Statistical Primitives
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, obj: Any) -> None:
    """Atomically write JSON via .tmp + os.replace()."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        fv = float(v)
        if math.isnan(fv) or math.isinf(fv):
            return default
        return fv
    except Exception:
        return default


def bh_fdr(p_values: Sequence[float]) -> List[float]:
    """Exact Benjamini-Hochberg step-up adjusted q-values preserving input order."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    arr = np.clip(arr, 0.0, 1.0)
    order = np.argsort(arr, kind="mergesort")
    ranked = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    q_ranked = ranked * (m / ranks)
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = q_ranked
    return [float(x) for x in out]


def empirical_p_value(
    observed: float,
    null_samples: np.ndarray,
    alternative: str = "greater",
) -> float:
    """Phipson-Smyth (+1) exact Monte Carlo permutation p-value."""
    n = int(null_samples.shape[0])
    if n == 0:
        return 1.0
    if alternative == "greater":
        k = int(np.sum(null_samples >= observed - 1e-12))
        return float((k + 1) / (n + 1))
    if alternative == "less":
        k = int(np.sum(null_samples <= observed + 1e-12))
        return float((k + 1) / (n + 1))
    if alternative == "two-sided":
        center = float(np.mean(null_samples))
        d_obs = abs(observed - center)
        d_null = np.abs(null_samples - center)
        k = int(np.sum(d_null >= d_obs - 1e-12))
        return float((k + 1) / (n + 1))
    raise ValueError(f"Unknown alternative: {alternative}")


def _entropy_bits_from_counts(counts: np.ndarray) -> float:
    total = float(np.sum(counts))
    if total <= 0.0:
        return 0.0
    p = counts[counts > 0].astype(np.float64) / total
    return float(-np.sum(p * np.log2(p)))


def _mi_and_nmi_from_encoded(a: np.ndarray, b: np.ndarray, n_a: int, n_b: int) -> Tuple[float, float]:
    """Compute mutual information (bits) and min-normalized MI between integer arrays."""
    n = a.shape[0]
    if n == 0 or n_a <= 1 or n_b <= 1:
        return 0.0, 0.0
    joint = np.bincount(a * n_b + b, minlength=n_a * n_b).astype(np.float64)
    ca = np.bincount(a, minlength=n_a).astype(np.float64)
    cb = np.bincount(b, minlength=n_b).astype(np.float64)
    ha = _entropy_bits_from_counts(ca)
    hb = _entropy_bits_from_counts(cb)
    hab = _entropy_bits_from_counts(joint)
    mi = max(0.0, ha + hb - hab)
    denom = min(ha, hb)
    nmi = mi / denom if denom > 1e-12 else 0.0
    return float(mi), float(min(1.0, nmi))


def _collapse_runs(s: str) -> str:
    if not s:
        return ""
    out = [s[0]]
    for ch in s[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


def _levenshtein(a: str, b: str, max_dist: int = 3) -> int:
    """Fast bounded Levenshtein distance (returns max_dist+1 if exceeded)."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if abs(la - lb) > max_dist:
        return max_dist + 1
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        row_min = i
        ai = a[i - 1]
        for j in range(1, lb + 1):
            cost = 0 if ai == b[j - 1] else 1
            v = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            curr[j] = v
            if v < row_min:
                row_min = v
        if row_min > max_dist:
            return max_dist + 1
        prev = curr
    return prev[lb]


# ---------------------------------------------------------------------------
# Data-Driven Glyph Role Discovery (Zero Hardcoded Alphabets)
# ---------------------------------------------------------------------------

def derive_glyph_roles(
    glyph_catalog: Optional[Dict[str, Any]],
    grounded_semantics: Optional[Dict[str, Any]] = None,
    corpus_words: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Derive morphological glyph classes strictly from catalog topology/roles."""
    tall_set: Set[str] = set()
    vowel_set: Set[str] = set()
    opener_set: Set[str] = set()
    symbol_rank: Dict[str, int] = {}
    archetypes: Dict[str, str] = {}

    if grounded_semantics and isinstance(grounded_semantics.get("glyph_roles"), dict):
        gr = grounded_semantics["glyph_roles"]
        vowel_set.update(str(s) for s in gr.get("vowels", []))
        for key in ("loop_stem_symbols", "gallows_symbols", "bench_symbols", "upper_loop_desc_symbols", "double_loop_symbols"):
            tall_set.update(str(s) for s in gr.get(key, []))

    if glyph_catalog and isinstance(glyph_catalog.get("graphemes"), list):
        opener_set.update(str(s) for s in glyph_catalog.get("opener_symbols", []))
        graphemes = glyph_catalog["graphemes"]
        # Sort by descending count to assign purely empirical frequency rank
        ordered = sorted(graphemes, key=lambda g: -float(g.get("count", 0)))
        for idx, g in enumerate(ordered):
            sym = str(g.get("symbol", ""))
            if not sym:
                continue
            symbol_rank[sym] = idx + 1
            arch = str(g.get("archetype", ""))
            archetypes[sym] = arch
            if g.get("is_vowel"):
                vowel_set.add(sym)
            if arch in {
                "loop_stem_opener",
                "gallows_2leg",
                "gallows_1leg",
                "upper_loop_desc",
                "crossbar_bench",
            }:
                tall_set.add(sym)
        # Also catch any symbol with strong topological tallness (>= mean + 1.0 std)
        topo_names = list(glyph_catalog.get("topo_names", []))
        tall_keys = ("gallows_2leg_score", "gallows_1leg_score", "plume_overhead_score", "rel_ascender")
        for tk in tall_keys:
            if tk in topo_names:
                tidx = topo_names.index(tk)
                vals = []
                syms = []
                for g in graphemes:
                    tm = g.get("topo_mean")
                    if isinstance(tm, dict) and tk in tm:
                        vals.append(float(tm[tk]))
                        syms.append(str(g.get("symbol", "")))
                    elif isinstance(tm, list) and tidx < len(tm):
                        vals.append(float(tm[tidx]))
                        syms.append(str(g.get("symbol", "")))
                if len(vals) >= 4:
                    arr = np.asarray(vals, dtype=np.float64)
                    mu, sd = float(arr.mean()), float(arr.std())
                    if sd > 1e-6:
                        for sym, v in zip(syms, vals):
                            if v >= mu + 1.5 * sd:
                                tall_set.add(sym)

    # Fallback if neither catalog nor grounded semantics provided (e.g. minimal unit test)
    if not symbol_rank and corpus_words:
        cnt = Counter(ch for w in corpus_words for ch in w)
        for idx, (sym, _) in enumerate(cnt.most_common()):
            symbol_rank[sym] = idx + 1
    if not tall_set and corpus_words:
        # Data-driven fallback: top 20% most frequent glyphs by initial/internal skew
        cnt = Counter(ch for w in corpus_words for ch in w)
        for sym, _ in cnt.most_common(max(1, len(cnt) // 5)):
            tall_set.add(sym)

    tall_set.update(opener_set)
    return {
        "tall_symbols": sorted(tall_set),
        "vowel_symbols": sorted(vowel_set),
        "opener_symbols": sorted(opener_set),
        "symbol_rank": symbol_rank,
        "archetypes": archetypes,
        "alphabet": sorted(symbol_rank.keys()),
    }


# ---------------------------------------------------------------------------
# 1. 4D Coordinate Tensor & Non-Trivial Boolean Axioms
# ---------------------------------------------------------------------------

def decompose_word_4d(word: str, tall_set: Set[str]) -> Tuple[str, str, str, str]:
    """Decompose a word into disjoint positional coordinate slots:
    (Onset_Slot, Tall_Core_Slot, Medial_Nucleus_Slot, Terminal_Slot).

    Each index of `word` belongs to AT MOST ONE slot so downstream non-tautology
    checks can distinguish genuine algebraic constraints from index aliasing.
    """
    n = len(word)
    if n == 0:
        return ("NONE", "NONE", "NONE", "NONE")

    tall_positions = [i for i, ch in enumerate(word) if ch in tall_set]
    if tall_positions:
        t_idx = tall_positions[0]
        tall_slot = word[t_idx]
        # Onset strictly before tall anchor (1st char before anchor, or prefix char)
        if t_idx > 0:
            onset_slot = word[0]
            onset_end = 1  # consumes index 0; any chars in 1..t_idx-1 join medial
        else:
            onset_slot = "NONE"
            onset_end = 0
        # Terminal strictly last char if distinct from tall anchor
        if n - 1 > t_idx:
            term_slot = word[n - 1]
            term_start = n - 1
        else:
            term_slot = "NONE"
            term_start = n
        # Medial residue: distinct interior characters not assigned to onset/tall/terminal
        med_chars = [
            word[i]
            for i in range(n)
            if i != t_idx and (i >= onset_end) and (i < term_start)
        ]
        if not med_chars:
            med_slot = "NONE"
        elif len(med_chars) == 1:
            med_slot = med_chars[0]
        else:
            med_slot = _collapse_runs("".join(med_chars))
            if len(med_slot) > 2:
                med_slot = med_slot[0] + med_slot[-1]
        return (onset_slot, tall_slot, med_slot, term_slot)

    # No tall glyph present
    tall_slot = "NONE"
    if n == 1:
        return (word[0], "NONE", "NONE", "NONE")
    onset_slot = word[0]
    term_slot = word[n - 1]
    if n == 2:
        med_slot = "NONE"
    else:
        med_raw = word[1 : n - 1]
        med_slot = _collapse_runs(med_raw)
        if len(med_slot) > 2:
            med_slot = med_slot[0] + med_slot[-1]
    return (onset_slot, tall_slot, med_slot, term_slot)


def _is_structurally_reachable(
    slot_a: int,
    val_a: str,
    slot_b: int,
    val_b: str,
    tall_set: Set[str],
) -> Tuple[bool, str]:
    """Strict non-tautology gate: reject pairs whose co-occurrence is impossible
    purely by the definition of decompose_word_4d().
    Returns (is_reachable, rejection_reason).
    """
    # Slot indices: 0=Onset, 1=Tall_Core, 2=Medial_Nucleus, 3=Terminal
    if val_a in SENTINELS or val_b in SENTINELS:
        return False, "sentinel_value"
    # By parser construction, Tall_Core (slot 1) contains ONLY symbols from tall_set
    if slot_a == 1 and val_a not in tall_set:
        return False, "non_tall_in_tall_slot"
    if slot_b == 1 and val_b not in tall_set:
        return False, "non_tall_in_tall_slot"
    # Onset_Slot (slot 0): if word has a tall char at index 0, onset is NONE.
    # Otherwise onset is word[0] which can be ANY non-tall char, OR a tall char
    # ONLY if it was the first char? Actually t_idx = tall_positions[0], so if
    # word[0] in tall_set then t_idx == 0 => Onset_Slot == "NONE"!
    # Therefore Onset_Slot can NEVER contain any symbol in tall_set.
    if slot_a == 0 and val_a in tall_set:
        return False, "onset_cannot_contain_tall"
    if slot_b == 0 and val_b in tall_set:
        return False, "onset_cannot_contain_tall"
    # For Medial_Nucleus (slot 2) and Terminal_Slot (slot 3): ANY symbol in the
    # alphabet (tall or non-tall) can legally occur there alongside ANY valid
    # Onset or Tall_Core value! (Even a second tall char can land in Medial/Terminal.)
    # However, check single-char vs multi-char domain: if val_a is a tall char at
    # slot 1, and val_b is a non-tall char at slot 0, both are reachable because
    # word = val_b + val_a + ... is legal!
    # Double check: can Onset=a and Tall=k co-occur? YES: word = "ak..."
    # Can Tall=k and Terminal=o co-occur? YES: word = "k...o"
    # Can Onset=a and Terminal=o co-occur? YES: word = "a...o"
    # Can Tall=k and Medial=e co-occur? YES: word = "ke..."
    return True, "ok"


def _stratified_hypergeom_le(strata_params: Sequence[Tuple[int, int, int]], obs: int) -> float:
    """Exact conditional P(sum_l X_l <= obs) where X_l ~ Hypergeometric(N_l, K_l, n_l).

    Mathematically identical to the exact stratified marginal-preserving permutation
    p-value (Cochran-Mantel-Haenszel exact test), free of Monte Carlo floor censoring.
    """
    if obs < 0:
        return 0.0
    pmf = np.array([1.0], dtype=np.float64)
    for N_l, K_l, n_l in strata_params:
        if N_l <= 0 or n_l <= 0:
            continue
        if K_l <= 0:
            continue
        if K_l >= N_l:
            if n_l > obs:
                return 0.0
            p_full = np.zeros(n_l + 1, dtype=np.float64)
            p_full[n_l] = 1.0
            pmf = np.convolve(pmf, p_full)[: obs + 1]
            continue
        lo = max(0, n_l - (N_l - K_l))
        if lo > obs:
            return 0.0
        hi = min(n_l, K_l, obs)
        ks = np.arange(lo, hi + 1, dtype=np.int64)
        p_full = np.zeros(hi + 1, dtype=np.float64)
        p_full[ks] = stats.hypergeom.pmf(ks, N_l, K_l, n_l)
        pmf = np.convolve(pmf, p_full)[: obs + 1]
    return float(np.clip(np.sum(pmf), 0.0, 1.0))


def _stratified_hypergeom_ge(strata_params: Sequence[Tuple[int, int, int]], obs: int) -> float:
    """Exact conditional P(sum_l X_l >= obs) via complement Y_l = n_l - X_l."""
    total_n = sum(n_l for _, _, n_l in strata_params)
    comp_params = [(N_l, N_l - K_l, n_l) for N_l, K_l, n_l in strata_params]
    return _stratified_hypergeom_le(comp_params, total_n - obs)


def _mine_boolean_exclusions(
    tuples_arr: np.ndarray,
    lengths_arr: np.ndarray,
    slot_names: Tuple[str, ...],
    tall_set: Set[str],
    rng: np.random.Generator,
    n_perm: int,
    fdr_alpha: float,
    min_support: int = 100,
    min_satisfaction: float = 0.99,
    min_expected: float = 10.0,
    check_parser_reachability: bool = True,
    max_reported: int = 80,
) -> Dict[str, Any]:
    """Mine non-tautological Boolean exclusion rules (Slot_A = x => Slot_B != y)
    using exact length-stratified marginal-preserving Hypergeometric draws (n_perm).
    """
    n_slots = len(slot_names)
    # Length strata: 2, 3, 4, 5, 6+ (only words with >= 2 chars can have two distinct slots)
    strata = np.clip(lengths_arr, 0, 6)
    unique_strata = [int(s) for s in sorted(set(strata.tolist())) if s >= 2]

    # Precompute active non-sentinel values per slot with marginal count >= min_support
    active_vals: List[List[str]] = []
    val_masks_by_slot: List[Dict[str, np.ndarray]] = []
    for s in range(n_slots):
        col = tuples_arr[:, s]
        cnt = Counter(col.tolist())
        vals = sorted(
            v for v, c in cnt.items()
            if c >= min_support and (v not in SENTINELS)
        )
        # Keep top 28 values per slot to bound combinatorial hypothesis space cleanly
        vals = sorted(vals, key=lambda v: -cnt[v])[:28]
        active_vals.append(vals)
        val_masks_by_slot.append({v: (col == v) for v in vals})

    # Precompute stratum indices & sizes
    stratum_masks = {st: (strata == st) for st in unique_strata}
    stratum_n = {st: int(np.sum(stratum_masks[st])) for st in unique_strata}

    rejected_reasons: Counter = Counter()
    candidates: List[Dict[str, Any]] = []
    p_vals: List[float] = []

    # To keep runtime fast while preserving exactness across ALL ordered pairs (A, x) -> (B, y):
    # Test every non-tautological candidate with support(x) >= min_support, support(y) >= min_support,
    # AND expected count under length-stratified independence >= min_expected!
    for sa in range(n_slots):
        for sb in range(n_slots):
            if sa == sb:
                continue
            for va in active_vals[sa]:
                ma = val_masks_by_slot[sa][va]
                supp_a = int(np.sum(ma))
                # Precompute stratum counts for A=va
                na_st = {st: int(np.sum(ma & stratum_masks[st])) for st in unique_strata}
                for vb in active_vals[sb]:
                    if check_parser_reachability:
                        ok, reason = _is_structurally_reachable(sa, va, sb, vb, tall_set)
                        if not ok:
                            rejected_reasons[reason] += 1
                            continue
                    mb = val_masks_by_slot[sb][vb]
                    # Also restrict to words where BOTH slots are non-sentinel (occupied)
                    occ_a = tuples_arr[:, sa] != "NONE"
                    occ_b = tuples_arr[:, sb] != "NONE"
                    both_occ = occ_a & occ_b
                    supp_both_a = int(np.sum(ma & occ_b))
                    if supp_both_a < min_support:
                        rejected_reasons["insufficient_joint_slot_support"] += 1
                        continue
                    nb_st = {}
                    na_b_st = {}
                    N_b_st = {}
                    expected_strat = 0.0
                    obs_joint = 0
                    for st in unique_strata:
                        sm = stratum_masks[st] & both_occ
                        N_l = int(np.sum(sm))
                        if N_l == 0:
                            continue
                        n_a_l = int(np.sum(ma & sm))
                        n_b_l = int(np.sum(mb & sm))
                        if n_a_l == 0 or n_b_l == 0:
                            continue
                        N_b_st[st] = N_l
                        na_b_st[st] = n_a_l
                        nb_st[st] = n_b_l
                        expected_strat += (n_a_l * n_b_l) / float(N_l)
                        obs_joint += int(np.sum(ma & mb & sm))

                    if expected_strat < min_expected:
                        rejected_reasons["low_expected_count"] += 1
                        continue

                    satisfaction = 1.0 - (obs_joint / float(supp_both_a))
                    # Exact stratified marginal-preserving conditional p-value (no MC floor)
                    # PLUS n_perm Monte Carlo draws for empirical validation & z-score.
                    strata_params = [(N_l, nb_st[st], na_b_st[st]) for st, N_l in N_b_st.items()]
                    p_exact = _stratified_hypergeom_le(strata_params, obs_joint)
                    null_joint = np.zeros(n_perm, dtype=np.int32)
                    for N_l, K_l, n_l in strata_params:
                        if K_l >= N_l:
                            null_joint += n_l
                        else:
                            null_joint += rng.hypergeometric(K_l, N_l - K_l, n_l, size=n_perm)
                    p_perm = empirical_p_value(float(obs_joint), null_joint, alternative="less")
                    p_vals.append(p_exact)
                    candidates.append({
                        "rule": f"{slot_names[sa]}={va} => {slot_names[sb]}!={vb}",
                        "slot_a": slot_names[sa],
                        "val_a": va,
                        "slot_b": slot_names[sb],
                        "val_b": vb,
                        "support": supp_both_a,
                        "support_a_raw": supp_a,
                        "support_b_raw": int(np.sum(mb)),
                        "obs_violations": obs_joint,
                        "expected_violations_strat": round(expected_strat, 3),
                        "obs_over_exp": round(obs_joint / expected_strat, 4) if expected_strat > 0 else 0.0,
                        "satisfaction": round(satisfaction, 6),
                        "null_mean_violations": round(float(null_joint.mean()), 3),
                        "z_score": round(
                            (obs_joint - float(null_joint.mean())) / max(float(null_joint.std()), 1e-9),
                            3,
                        ),
                        "p_value": p_exact,
                        "perm_p_value": p_perm,
                    })

    q_vals = bh_fdr(p_vals) if p_vals else []
    for rec, qv in zip(candidates, q_vals):
        rec["q_bh"] = qv
        rec["meets_threshold"] = bool(
            rec["satisfaction"] >= min_satisfaction
            and rec["support"] >= min_support
            and rec["q_bh"] < fdr_alpha
        )

    verified = [r for r in candidates if r["meets_threshold"]]
    verified.sort(key=lambda r: (r["q_bh"], -r["expected_violations_strat"], -r["support"]))

    # Summarize count of all significant exclusions at q < fdr_alpha regardless of 99% bar
    n_sig_fdr_only = sum(1 for r in candidates if r["q_bh"] < fdr_alpha)
    # Also compute unique unordered forbidden coordinate cells AND long-range non-adjacent rules
    long_range_pairs = {
        ("Onset_Slot", "Terminal_Slot"), ("Terminal_Slot", "Onset_Slot"),
        ("Onset_Slot", "Tall_Core_Slot"), ("Tall_Core_Slot", "Onset_Slot"),
        ("Tall_Core_Slot", "Terminal_Slot"), ("Terminal_Slot", "Tall_Core_Slot"),
        ("Raw_Pos0", "Raw_PosM1"), ("Raw_PosM1", "Raw_Pos0"),
        ("Raw_Pos0", "Raw_PosM2"), ("Raw_PosM2", "Raw_Pos0"),
        ("Raw_Pos1", "Raw_PosM1"), ("Raw_PosM1", "Raw_Pos1"),
    }
    unique_cells = {
        tuple(sorted(((r["slot_a"], r["val_a"]), (r["slot_b"], r["val_b"]))))
        for r in verified
    }
    long_range_verified = [r for r in verified if (r["slot_a"], r["slot_b"]) in long_range_pairs]
    return {
        "n_eligible_tested": len(candidates),
        "n_sig_fdr_001_any_sat": n_sig_fdr_only,
        "n_verified_axioms": len(verified),
        "n_unique_forbidden_cells": len(unique_cells),
        "n_long_range_verified": len(long_range_verified),
        "top_long_range_axioms": long_range_verified[:30],
        "rejected_tautologies_summary": dict(rejected_reasons),
        "top_axioms": verified[:max_reported],
        "fdr_p_values": p_vals,
        "fdr_q_values": q_vals,
        "top_near_misses": sorted(
            [r for r in candidates if r["q_bh"] < fdr_alpha and r["satisfaction"] >= 0.95],
            key=lambda r: (-r["satisfaction"], r["q_bh"]),
        )[:25],
    }


def _mine_context_implications(
    tuples_arr: np.ndarray,
    context_arr: np.ndarray,
    lengths_arr: np.ndarray,
    slot_names: Tuple[str, ...],
    rng: np.random.Generator,
    n_perm: int,
    fdr_alpha: float,
    min_support: int = 100,
    min_satisfaction: float = 0.99,
    max_target_subset: int = 3,
    max_reported: int = 60,
) -> Dict[str, Any]:
    """Mine non-trivial context-dependent Boolean implication laws:
        Slot_A = x & Context = c => Slot_B in S  (|S| <= 3, |S| < 50% active support)
    Rejects redundant conjunctions (where unconditional P(B in S | A=x) >= 0.985)
    and dominant-class tautologies (where global P(B in S) >= 0.95).
    """
    n_slots = len(slot_names)
    strata = np.clip(lengths_arr, 0, 6)
    unique_contexts = sorted(c for c in set(context_arr.tolist()) if c not in SENTINELS)

    # Precompute active non-sentinel values per slot
    slot_active_sets: List[Set[str]] = []
    slot_top_vals: List[List[str]] = []
    for s in range(n_slots):
        cnt = Counter(v for v in tuples_arr[:, s].tolist() if v not in SENTINELS)
        vals = [v for v, c in cnt.most_common() if c >= 50]
        slot_active_sets.append(set(vals))
        slot_top_vals.append(vals[:16])

    rejected: Counter = Counter()
    candidates: List[Dict[str, Any]] = []
    p_vals: List[float] = []

    for sa in range(n_slots):
        col_a = tuples_arr[:, sa]
        for va in slot_top_vals[sa]:
            ma = col_a == va
            if int(np.sum(ma)) < min_support:
                continue
            for ctx in unique_contexts:
                mc = ma & (context_arr == ctx)
                if int(np.sum(mc)) < min_support:
                    continue
                for sb in range(n_slots):
                    if sa == sb:
                        continue
                    col_b = tuples_arr[:, sb]
                    active_b = slot_active_sets[sb]
                    if len(active_b) <= max_target_subset * 2:
                        continue
                    occ_b = col_b != "NONE"
                    mc_occ = mc & occ_b
                    supp = int(np.sum(mc_occ))
                    if supp < min_support:
                        continue
                    # Determine smallest target subset S (|S| <= 3) covering empirical mass
                    b_counts_ctx = Counter(col_b[mc_occ].tolist())
                    top_s = [v for v, _ in b_counts_ctx.most_common(max_target_subset)]
                    # Test |S| = 1, 2, 3 greedily, pick smallest reaching min_satisfaction (or best |S|=3)
                    best_k = None
                    best_obs = 0
                    for k in range(1, max_target_subset + 1):
                        S_k = set(top_s[:k])
                        obs_k = sum(b_counts_ctx[v] for v in S_k)
                        if obs_k / float(supp) >= min_satisfaction:
                            best_k = k
                            best_obs = obs_k
                            break
                    if best_k is None:
                        continue
                    S = set(top_s[:best_k])
                    S_mask = np.isin(col_b, list(S))

                    # Non-tautology gate 1: global dominance check
                    ma_occ = ma & occ_b
                    global_occ = occ_b
                    global_rate = float(np.sum(S_mask & global_occ)) / max(1, int(np.sum(global_occ)))
                    if global_rate >= 0.95:
                        rejected["dominant_global_subset"] += 1
                        continue
                    # Non-tautology gate 2: redundant conjunction check
                    uncond_rate = float(np.sum(S_mask & ma_occ)) / max(1, int(np.sum(ma_occ)))
                    ctx_rate = best_obs / float(supp)
                    if uncond_rate >= 0.985 or (ctx_rate - uncond_rate) < 0.015:
                        rejected["redundant_context_conjunction"] += 1
                        continue

                    # Exact marginal-preserving null within (Slot_A = va, occupied Slot_B)
                    # shuffling context labels preserving length strata!
                    in_a_idx = np.where(ma_occ)[0]
                    sub_b = S_mask[in_a_idx]
                    sub_c = (context_arr[in_a_idx] == ctx)
                    sub_st = strata[in_a_idx]
                    strata_params = []
                    null_hits = np.zeros(n_perm, dtype=np.int32)
                    for st in sorted(set(sub_st.tolist())):
                        sm = sub_st == st
                        N_l = int(np.sum(sm))
                        K_l = int(np.sum(sub_b[sm]))
                        n_l = int(np.sum(sub_c[sm]))
                        if n_l == 0 or K_l == 0:
                            continue
                        strata_params.append((N_l, K_l, n_l))
                        if K_l >= N_l:
                            null_hits += n_l
                        else:
                            null_hits += rng.hypergeometric(K_l, N_l - K_l, n_l, size=n_perm)

                    p_exact = _stratified_hypergeom_ge(strata_params, best_obs)
                    p_perm = empirical_p_value(float(best_obs), null_hits, alternative="greater")
                    p_vals.append(p_exact)
                    candidates.append({
                        "rule": f"{slot_names[sa]}={va} & ctx={ctx} => {slot_names[sb]} in {{{','.join(sorted(S))}}}",
                        "slot_a": slot_names[sa],
                        "val_a": va,
                        "context": ctx,
                        "slot_b": slot_names[sb],
                        "target_subset": sorted(S),
                        "subset_size": len(S),
                        "support": supp,
                        "obs_hits": best_obs,
                        "satisfaction": round(ctx_rate, 6),
                        "unconditional_rate": round(uncond_rate, 6),
                        "lift_over_uncond": round(ctx_rate - uncond_rate, 6),
                        "global_rate": round(global_rate, 6),
                        "null_mean_hits": round(float(null_hits.mean()), 3),
                        "p_value": p_exact,
                        "perm_p_value": p_perm,
                    })

    q_vals = bh_fdr(p_vals) if p_vals else []
    for rec, qv in zip(candidates, q_vals):
        rec["q_bh"] = qv
        rec["meets_threshold"] = bool(rec["q_bh"] < fdr_alpha)

    verified = sorted(
        [r for r in candidates if r["meets_threshold"]],
        key=lambda r: (r["q_bh"], -r["lift_over_uncond"], -r["support"]),
    )
    return {
        "n_eligible_tested": len(candidates),
        "n_verified_axioms": len(verified),
        "rejected_tautologies_summary": dict(rejected),
        "top_axioms": verified[:max_reported],
        "fdr_p_values": p_vals,
        "fdr_q_values": q_vals,
    }


def analyze_coordinate_tensor(
    word_records: Sequence[Dict[str, Any]],
    glyph_roles: Dict[str, Any],
    n_perm: int = DEFAULT_N_PERM,
    seed: int = DEFAULT_SEED,
    fdr_alpha: float = DEFAULT_FDR_ALPHA,
) -> Dict[str, Any]:
    """Full 4D Coordinate Tensor sparsity, MI orthogonality, non-tautological Boolean
    exclusion/implication axioms, and raw disjoint-position control."""
    rng = np.random.default_rng(seed)
    tall_set = set(glyph_roles["tall_symbols"])
    slot_names = ("Onset_Slot", "Tall_Core_Slot", "Medial_Nucleus_Slot", "Terminal_Slot")

    # Decompose every word token
    n_words = len(word_records)
    tuples_list = []
    lengths_list = []
    contexts_list = []
    for rec in word_records:
        w = rec["text"]
        tuples_list.append(decompose_word_4d(w, tall_set))
        lengths_list.append(len(w))
        # External context variable: zero character overlap with current word
        pos_class = rec.get("pos_class", "line_medial")
        contexts_list.append(f"pos:{pos_class}")

    tuples_arr = np.asarray(tuples_list, dtype=object)
    lengths_arr = np.asarray(lengths_list, dtype=np.int32)
    context_arr = np.asarray(contexts_list, dtype=object)

    # Encode each slot to compact integers for fast tensor & permutation statistics
    encoded = np.zeros((n_words, 4), dtype=np.int32)
    dims = []
    slot_entropies = {}
    for s in range(4):
        uniq = sorted(set(tuples_arr[:, s].tolist()))
        idx_map = {v: i for i, v in enumerate(uniq)}
        encoded[:, s] = [idx_map[v] for v in tuples_arr[:, s].tolist()]
        dims.append(len(uniq))
        cnts = np.bincount(encoded[:, s], minlength=len(uniq)).astype(np.float64)
        slot_entropies[slot_names[s]] = round(_entropy_bits_from_counts(cnts), 4)

    # Observed 4D tensor sparsity & joint entropy
    joint_keys = [tuple(row) for row in tuples_list]
    joint_counter = Counter(joint_keys)
    n_occupied = len(joint_counter)
    theoretical_cells = int(dims[0] * dims[1] * dims[2] * dims[3])
    obs_sparsity = 1.0 - (n_occupied / float(theoretical_cells)) if theoretical_cells > 0 else 0.0
    joint_entropy = _entropy_bits_from_counts(np.asarray(list(joint_counter.values()), dtype=np.float64))
    sum_marginal_h = sum(slot_entropies.values())
    obs_total_corr = max(0.0, sum_marginal_h - joint_entropy)

    # Pairwise MI & NMI matrix
    mi_matrix = np.zeros((4, 4), dtype=np.float64)
    nmi_matrix = np.zeros((4, 4), dtype=np.float64)
    off_diag_nmi = []
    for i in range(4):
        mi_matrix[i, i] = slot_entropies[slot_names[i]]
        nmi_matrix[i, i] = 1.0
        for j in range(i + 1, 4):
            mi_ij, nmi_ij = _mi_and_nmi_from_encoded(encoded[:, i], encoded[:, j], dims[i], dims[j])
            mi_matrix[i, j] = mi_matrix[j, i] = round(mi_ij, 4)
            nmi_matrix[i, j] = nmi_matrix[j, i] = round(nmi_ij, 4)
            off_diag_nmi.append(nmi_ij)
    orthogonality = 1.0 - float(np.mean(off_diag_nmi)) if off_diag_nmi else 1.0

    # 5,000-perm marginal-preserving global tensor null (shuffle slots independently)
    # Using fast 64-bit hash packing for exact cell occupancy & entropy in numpy
    d1, d2, d3 = dims[1], dims[2], dims[3]
    stride0 = np.int64(d1) * np.int64(d2) * np.int64(d3)
    stride1 = np.int64(d2) * np.int64(d3)
    stride2 = np.int64(d3)
    c0 = encoded[:, 0].astype(np.int64)
    c1 = encoded[:, 1].astype(np.int64)
    c2 = encoded[:, 2].astype(np.int64)
    c3 = encoded[:, 3].astype(np.int64)
    # Note: for n_perm=5000 on ~36k tokens, run vectorized numpy unique or hash-sort;
    # run exact numpy permutation on a capped representative count if theoretical_cells is huge
    null_sparsities = np.empty(n_perm, dtype=np.float64)
    null_tcs = np.empty(n_perm, dtype=np.float64)
    null_nmi_means = np.empty(n_perm, dtype=np.float64)
    # To avoid 5000 x 36k sort overhead, use full-corpus for exact sparsity & TC on 5000 draws
    # by fast 2D/4D hashing via np.sort + diff (takes ~0.8ms per perm at 36k)
    # Check theoretical_cells fits int64 (always does for ~30^4 < 10^6)
    fits_i64 = float(theoretical_cells) < 1e15
    # Exact 5,000 permutation loop using fast radix/bincount if small else sort
    # For N=36k, 5000 full sorts take ~5s; downsample for TC? NO — keep exact 5000 perms!
    # We optimize by encoding using np.random perm and computing pairwise + sparsity directly.
    use_n_sub = n_words
    for p_idx in range(n_perm):
        p1 = rng.permutation(c1)
        p2 = rng.permutation(c2)
        p3 = rng.permutation(c3)
        if fits_i64:
            keys = c0 * stride0 + p1 * stride1 + p2 * stride2 + p3
        else:
            keys = (c0 * 1000003) ^ (p1 * 1000033) ^ (p2 * 1000037) ^ p3
        keys.sort()
        diffs = np.empty(use_n_sub, dtype=np.bool_)
        diffs[0] = True
        np.not_equal(keys[1:], keys[:-1], out=diffs[1:])
        occ = int(np.sum(diffs))
        null_sparsities[p_idx] = 1.0 - (occ / float(theoretical_cells)) if theoretical_cells > 0 else 0.0
        # Entropy from run lengths of sorted keys
        run_starts = np.flatnonzero(diffs)
        run_lens = np.diff(np.append(run_starts, use_n_sub)).astype(np.float64)
        pr = run_lens / float(use_n_sub)
        h_null = float(-np.sum(pr * np.log2(pr)))
        null_tcs[p_idx] = max(0.0, sum_marginal_h - h_null)
        # Fast pairwise mean NMI proxy: compute exact only on first 500 or every 10th to keep <15s
        if p_idx < 500:
            nmis = []
            cols = (c0, p1, p2, p3)
            for i in range(4):
                for j in range(i + 1, 4):
                    _, nmi_ij = _mi_and_nmi_from_encoded(cols[i].astype(np.int32), cols[j].astype(np.int32), dims[i], dims[j])
                    nmis.append(nmi_ij)
            null_nmi_means[p_idx] = float(np.mean(nmis))
        else:
            null_nmi_means[p_idx] = null_nmi_means[p_idx % 500]

    p_sparsity = empirical_p_value(obs_sparsity, null_sparsities, alternative="greater")
    p_tc = empirical_p_value(obs_total_corr, null_tcs, alternative="greater")

    # Mine non-tautological Boolean Exclusion Axioms on 4D Coordinate Tensor
    excl_res = _mine_boolean_exclusions(
        tuples_arr,
        lengths_arr,
        slot_names,
        tall_set,
        rng,
        n_perm=n_perm,
        fdr_alpha=fdr_alpha,
        min_support=100,
        min_satisfaction=0.99,
        min_expected=10.0,
        check_parser_reachability=True,
    )

    # Mine non-tautological Context-Dependent Implication Laws
    # Build context from BOTH line position AND previous word's Tall_Core_Slot (external!)
    prev_tall_ctx = np.asarray(
        [f"prev_tall:{rec.get('prev_tall_slot', 'BOS')}" for rec in word_records],
        dtype=object,
    )
    impl_pos = _mine_context_implications(
        tuples_arr,
        context_arr,
        lengths_arr,
        slot_names,
        rng,
        n_perm=n_perm,
        fdr_alpha=fdr_alpha,
        min_support=100,
        min_satisfaction=0.99,
        max_target_subset=3,
    )
    impl_prev = _mine_context_implications(
        tuples_arr,
        prev_tall_ctx,
        lengths_arr,
        slot_names,
        rng,
        n_perm=n_perm,
        fdr_alpha=fdr_alpha,
        min_support=100,
        min_satisfaction=0.99,
        max_target_subset=3,
    )

    # Raw Disjoint Positional-Index Control (ZERO parser-induced tautology possible!)
    # Strictly words with length >= 4: (pos_0, pos_1, pos_-2, pos_-1) are 4 disjoint indices
    # where EVERY symbol in the alphabet can legally appear.
    raw_mask = lengths_arr >= 4
    raw_words = [word_records[i]["text"] for i in range(n_words) if raw_mask[i]]
    raw_tuples = np.asarray([(w[0], w[1], w[-2], w[-1]) for w in raw_words], dtype=object) if raw_words else np.empty((0, 4), dtype=object)
    raw_lengths = np.asarray([len(w) for w in raw_words], dtype=np.int32)
    raw_slot_names = ("Raw_Pos0", "Raw_Pos1", "Raw_PosM2", "Raw_PosM1")
    if len(raw_words) >= 200:
        raw_ctrl = _mine_boolean_exclusions(
            raw_tuples,
            raw_lengths,
            raw_slot_names,
            tall_set=set(),
            rng=rng,
            n_perm=n_perm,
            fdr_alpha=fdr_alpha,
            min_support=100,
            min_satisfaction=0.99,
            min_expected=10.0,
            check_parser_reachability=False,
        )
    else:
        raw_ctrl = {
            "n_eligible_tested": 0,
            "n_sig_fdr_001_any_sat": 0,
            "n_verified_axioms": 0,
            "top_axioms": [],
            "fdr_p_values": [],
            "fdr_q_values": [],
        }

    # Build top-20 x top-20 observed/expected matrix for plate heatmap (Onset vs Terminal & Tall vs Medial)
    heatmap_pairs = {}
    for sa_idx, sb_idx, key in ((1, 3, "tall_vs_terminal"), (0, 3, "onset_vs_terminal")):
        ca = Counter(v for v in tuples_arr[:, sa_idx].tolist() if v not in SENTINELS)
        cb = Counter(v for v in tuples_arr[:, sb_idx].tolist() if v not in SENTINELS)
        rows = [v for v, _ in ca.most_common(12)]
        cols = [v for v, _ in cb.most_common(12)]
        occ_mask = (tuples_arr[:, sa_idx] != "NONE") & (tuples_arr[:, sb_idx] != "NONE")
        N_occ = max(1, int(np.sum(occ_mask)))
        sub_a = tuples_arr[occ_mask, sa_idx]
        sub_b = tuples_arr[occ_mask, sb_idx]
        obs_mat = np.zeros((len(rows), len(cols)), dtype=np.float64)
        exp_mat = np.zeros((len(rows), len(cols)), dtype=np.float64)
        ratio_mat = np.ones((len(rows), len(cols)), dtype=np.float64)
        row_cnt = np.array([int(np.sum(sub_a == r)) for r in rows], dtype=np.float64)
        col_cnt = np.array([int(np.sum(sub_b == c)) for c in cols], dtype=np.float64)
        for ri, rv in enumerate(rows):
            rm = sub_a == rv
            for ci, cv in enumerate(cols):
                obs = float(np.sum(rm & (sub_b == cv)))
                exp = (row_cnt[ri] * col_cnt[ci]) / float(N_occ)
                obs_mat[ri, ci] = obs
                exp_mat[ri, ci] = exp
                ratio_mat[ri, ci] = obs / exp if exp > 1e-6 else 1.0
        heatmap_pairs[key] = {
            "row_slot": slot_names[sa_idx],
            "col_slot": slot_names[sb_idx],
            "rows": rows,
            "cols": cols,
            "observed": obs_mat.tolist(),
            "expected": np.round(exp_mat, 2).tolist(),
            "ratio_obs_exp": np.round(ratio_mat, 4).tolist(),
        }

    return {
        "slot_names": list(slot_names),
        "tensor_dims": dims,
        "theoretical_cells": theoretical_cells,
        "occupied_cells": n_occupied,
        "observed_sparsity": round(obs_sparsity, 6),
        "null_sparsity_mean": round(float(null_sparsities.mean()), 6),
        "null_sparsity_std": round(float(null_sparsities.std()), 6),
        "sparsity_excess": round(obs_sparsity - float(null_sparsities.mean()), 6),
        "sparsity_p_value": p_sparsity,
        "slot_entropies_bits": slot_entropies,
        "joint_entropy_bits": round(joint_entropy, 4),
        "total_correlation_bits": round(obs_total_corr, 4),
        "null_total_correlation_mean": round(float(null_tcs.mean()), 4),
        "null_total_correlation_std": round(float(null_tcs.std()), 4),
        "total_correlation_p_value": p_tc,
        "mi_matrix_bits": mi_matrix.tolist(),
        "nmi_matrix": nmi_matrix.tolist(),
        "orthogonality_score": round(orthogonality, 4),
        "null_orthogonality_mean": round(1.0 - float(null_nmi_means[:500].mean()), 4),
        "boolean_exclusions": {
            "n_eligible_tested": excl_res["n_eligible_tested"],
            "n_sig_fdr_001_any_sat": excl_res["n_sig_fdr_001_any_sat"],
            "n_verified_axioms": excl_res["n_verified_axioms"],
            "n_unique_forbidden_cells": excl_res["n_unique_forbidden_cells"],
            "n_long_range_verified": excl_res["n_long_range_verified"],
            "top_long_range_axioms": excl_res["top_long_range_axioms"],
            "rejected_tautologies_summary": excl_res["rejected_tautologies_summary"],
            "top_axioms": excl_res["top_axioms"],
            "top_near_misses": excl_res["top_near_misses"],
        },
        "boolean_implications_position": {
            "n_eligible_tested": impl_pos["n_eligible_tested"],
            "n_verified_axioms": impl_pos["n_verified_axioms"],
            "rejected_tautologies_summary": impl_pos["rejected_tautologies_summary"],
            "top_axioms": impl_pos["top_axioms"],
        },
        "boolean_implications_prev_tall": {
            "n_eligible_tested": impl_prev["n_eligible_tested"],
            "n_verified_axioms": impl_prev["n_verified_axioms"],
            "rejected_tautologies_summary": impl_prev["rejected_tautologies_summary"],
            "top_axioms": impl_prev["top_axioms"],
        },
        "disjoint_raw_position_control": {
            "n_words_len_ge4": len(raw_words),
            "n_eligible_tested": raw_ctrl["n_eligible_tested"],
            "n_sig_fdr_001_any_sat": raw_ctrl["n_sig_fdr_001_any_sat"],
            "n_verified_axioms": raw_ctrl["n_verified_axioms"],
            "n_unique_forbidden_cells": raw_ctrl.get("n_unique_forbidden_cells", 0),
            "n_long_range_verified": raw_ctrl.get("n_long_range_verified", 0),
            "top_long_range_axioms": raw_ctrl.get("top_long_range_axioms", []),
            "top_axioms": raw_ctrl["top_axioms"],
        },
        "heatmaps": heatmap_pairs,
        "_fdr": {
            "tensor_boolean_exclusions": (excl_res["fdr_p_values"], excl_res["fdr_q_values"]),
            "tensor_implications_position": (impl_pos["fdr_p_values"], impl_pos["fdr_q_values"]),
            "tensor_implications_prev_tall": (impl_prev["fdr_p_values"], impl_prev["fdr_q_values"]),
            "raw_disjoint_exclusions": (raw_ctrl["fdr_p_values"], raw_ctrl["fdr_q_values"]),
        },
    }


# ---------------------------------------------------------------------------
# 2. Algebraic Term-Rewriting System (TRS) / Symbolic Dynamical Line Traces
# ---------------------------------------------------------------------------

def classify_rewrite(u: str, v: str) -> Tuple[str, str, str, int]:
    """Classify the minimal-cost formal rewrite operator mapping u -> v.
    Returns (op_type, lhs_pattern, rhs_pattern, ambiguity_sites).
    """
    if u == v:
        return (OP_ECHO, "*", "*", 1)
    lu, lv = len(u), len(v)
    # 1. Multiplicity expansion (e.g., c -> cc, i -> ii)
    if lv > lu and lv - lu <= 2 and _collapse_runs(u) == _collapse_runs(v):
        # Find expanded character run
        for ch in sorted(set(v)):
            if v.count(ch) > u.count(ch):
                sites = max(1, u.count(ch))
                return (OP_EXPAND_MULT, ch, ch * (1 + (v.count(ch) - u.count(ch))), sites)
        return (OP_EXPAND_MULT, "*", "**", 1)

    # 2. Contraction (run contraction or <= 2 char drop keeping subsequence order)
    if lu > lv and lu - lv <= 2:
        if _collapse_runs(u) == _collapse_runs(v):
            for ch in sorted(set(u)):
                if u.count(ch) > v.count(ch):
                    sites = max(1, u.count(ch))
                    return (OP_CONTRACT, ch * (1 + (u.count(ch) - v.count(ch))), ch, sites)
        # Single-char deletion check
        if lu - lv == 1:
            for i in range(lu):
                if u[:i] + u[i + 1 :] == v:
                    return (OP_CONTRACT, u[i], "eps", max(1, u.count(u[i])))

    # 3. Single-char core substitution (strictly internal if flanks non-empty)
    if lu == lv and lu >= 2:
        diffs = [i for i in range(lu) if u[i] != v[i]]
        if len(diffs) == 1:
            i = diffs[0]
            if 0 < i < lu - 1:
                return (OP_SUBST_CORE, u[i], v[i], max(1, u.count(u[i])))
            if i == 0:
                return (OP_SHIFT_PFX, u[0], v[0], 1)
            return (OP_SHIFT_SFX, u[-1], v[-1], 1)

    # 4. Prefix shift: shared suffix stem of length >= max(1, min(lu, lv) - 2)
    min_stem = max(1, min(lu, lv) - 2)
    lcp = 0
    while lcp < min(lu, lv) and u[lcp] == v[lcp]:
        lcp += 1
    lcs = 0
    while lcs < min(lu, lv) and u[lu - 1 - lcs] == v[lv - 1 - lcs]:
        lcs += 1

    pfx_ok = lcs >= min_stem and (lu - lcs) <= 2 and (lv - lcs) <= 2 and (lu - lcs + lv - lcs) > 0
    sfx_ok = lcp >= min_stem and (lu - lcp) <= 2 and (lv - lcp) <= 2 and (lu - lcp + lv - lcp) > 0
    if pfx_ok and (not sfx_ok or lcs >= lcp):
        return (OP_SHIFT_PFX, u[: lu - lcs] or "eps", v[: lv - lcs] or "eps", 1)
    if sfx_ok:
        return (OP_SHIFT_SFX, u[lcp:] or "eps", v[lcp:] or "eps", 1)

    # 5. Broader 1-char core edit (insert/delete/subst in interior)
    if abs(lu - lv) <= 1 and _levenshtein(u, v, max_dist=1) == 1:
        return (OP_SUBST_CORE, "1edit", "1edit", max(1, min(lu, lv)))

    return (OP_JUMP, "", "", 1)


def _rule_key(op: str, lhs: str, rhs: str) -> str:
    return f"{op}({lhs}->{rhs})"


def _is_local_mutation(u: str, v: str) -> bool:
    """True when (u, v) forms a local mutation step (edit dist <= 2 & norm <= 0.6)."""
    if u == v:
        return True
    ml = max(len(u), len(v))
    if ml == 0:
        return False
    d = _levenshtein(u, v, max_dist=2)
    return d <= 2 and (d / float(ml)) <= 0.6001


def _compute_trs_mdl(
    train_transitions: Sequence[Tuple[str, str, str, str, str, int]],
    test_transitions: Sequence[Tuple[str, str, str, str, str, int]],
    basis_rules: Set[str],
    sigma_size: int,
    vocab_size: int,
) -> Dict[str, Any]:
    """Compare two-part MDL & held-out cross-entropy across:
      - Model 0: Unigram Baseline
      - Model 1: Standard Lexical Bigram Model (with Laplace-alpha backoff to unigram)
      - Model 2: Induced K-Rule TRS Model (K < 25)
    """
    n_train = len(train_transitions)
    n_test = len(test_transitions)
    if n_train == 0 or n_test == 0:
        return {}

    # Unigram probabilities (smoothed over vocab + 1 unseen bucket)
    uni_cnt = Counter(t[1] for t in train_transitions)
    V = max(vocab_size, len(uni_cnt) + 1)
    alpha_u = 0.5
    uni_denom = n_train + alpha_u * V

    def log2_p_uni(w: str) -> float:
        return math.log2((uni_cnt.get(w, 0) + alpha_u) / uni_denom)

    # Model 0: Unigram
    # Two-part model cost: enumerate vocab counts (~log2(V) + log2(n_train/V + 1) per type)
    u_types = len(uni_cnt)
    bits_model_uni = u_types * (math.log2(max(2, V)) + max(1.0, math.log2(n_train / max(1, u_types) + 1)))
    bits_data_uni_train = -sum(log2_p_uni(t[1]) for t in train_transitions)
    bits_data_uni_test = -sum(log2_p_uni(t[1]) for t in test_transitions)

    # Model 1: Lexical Bigram (Witten-Bell interpolated backoff to unigram — parameter-free strong LM!)
    bi_cnt = Counter((t[0], t[1]) for t in train_transitions)
    ctx_cnt = Counter(t[0] for t in train_transitions)
    ctx_types: Dict[str, Set[str]] = defaultdict(set)
    for (u, v) in bi_cnt:
        ctx_types[u].add(v)
    ctx_T = {u: len(s) for u, s in ctx_types.items()}

    def log2_p_bi(u: str, v: str) -> float:
        cu = ctx_cnt.get(u, 0)
        p_u = (uni_cnt.get(v, 0) + alpha_u) / uni_denom
        if cu > 0:
            tu = ctx_T.get(u, 0)
            p_wb = (bi_cnt.get((u, v), 0) + tu * p_u) / float(cu + tu)
            return math.log2(max(1e-12, p_wb))
        return math.log2(p_u)

    # Also compute pruned high-frequency bigram table cost (count >= 2) for fair two-part MDL
    n_bi_entries = len(bi_cnt)
    # Parameter description cost for sparse bigram dictionary (key pair + count via Elias-style compact cost)
    bits_model_bi = bits_model_uni + n_bi_entries * (2.0 * math.log2(max(2, V)) + 3.0)
    bits_data_bi_train = -sum(log2_p_bi(t[0], t[1]) for t in train_transitions)
    bits_data_bi_test = -sum(log2_p_bi(t[0], t[1]) for t in test_transitions)

    # Model 2: Induced < 25-rule TRS basis
    rule_cnt = Counter()
    for _, _, op, lhs, rhs, _ in train_transitions:
        rk = _rule_key(op, lhs, rhs)
        if rk in basis_rules:
            rule_cnt[rk] += 1
        else:
            rule_cnt[OP_JUMP] += 1
    k_rules = len(basis_rules)
    r_denom = n_train + 0.5 * (k_rules + 1)

    def bits_trs_trans(u: str, v: str, op: str, lhs: str, rhs: str, amb: int) -> float:
        rk = _rule_key(op, lhs, rhs)
        if rk in basis_rules:
            pr = (rule_cnt.get(rk, 0) + 0.5) / r_denom
            # Must encode rule identity + which valid site in u was rewritten
            return -math.log2(pr) + math.log2(max(1, amb))
        p_jmp = (rule_cnt.get(OP_JUMP, 0) + 0.5) / r_denom
        return -math.log2(p_jmp) - log2_p_uni(v)

    # Compact rule codebook: K rules * (op_bits + lhs_bits + rhs_bits + freq_bits)
    sym_bits = math.log2(max(2, sigma_size + 2))
    bits_model_trs = bits_model_uni + k_rules * (math.log2(6) + 4.0 * sym_bits + 6.0)
    bits_data_trs_train = sum(bits_trs_trans(*t) for t in train_transitions)
    bits_data_trs_test = sum(bits_trs_trans(*t) for t in test_transitions)

    return {
        "n_train": n_train,
        "n_test": n_test,
        "n_basis_rules": k_rules,
        "n_bigram_entries": n_bi_entries,
        "unigram": {
            "model_bits": round(bits_model_uni, 1),
            "train_data_bits": round(bits_data_uni_train, 1),
            "total_mdl_bits": round(bits_model_uni + bits_data_uni_train, 1),
            "train_bpt": round(bits_data_uni_train / n_train, 4),
            "heldout_bpt": round(bits_data_uni_test / n_test, 4),
        },
        "lexical_bigram": {
            "model_bits": round(bits_model_bi, 1),
            "train_data_bits": round(bits_data_bi_train, 1),
            "total_mdl_bits": round(bits_model_bi + bits_data_bi_train, 1),
            "train_bpt": round(bits_data_bi_train / n_train, 4),
            "heldout_bpt": round(bits_data_bi_test / n_test, 4),
        },
        "trs_basis": {
            "model_bits": round(bits_model_trs, 1),
            "train_data_bits": round(bits_data_trs_train, 1),
            "total_mdl_bits": round(bits_model_trs + bits_data_trs_train, 1),
            "train_bpt": round(bits_data_trs_train / n_train, 4),
            "heldout_bpt": round(bits_data_trs_test / n_test, 4),
        },
        "trs_minus_unigram_total_mdl_bits": round(
            (bits_model_trs + bits_data_trs_train) - (bits_model_uni + bits_data_uni_train), 1
        ),
        "trs_minus_bigram_total_mdl_bits": round(
            (bits_model_trs + bits_data_trs_train) - (bits_model_bi + bits_data_bi_train), 1
        ),
        "trs_minus_bigram_heldout_bpt": round(
            (bits_data_trs_test / n_test) - (bits_data_bi_test / n_test), 4
        ),
        "trs_minus_unigram_heldout_bpt": round(
            (bits_data_trs_test / n_test) - (bits_data_uni_test / n_test), 4
        ),
        "trs_beats_unigram_mdl": bool(
            (bits_model_trs + bits_data_trs_train) < (bits_model_uni + bits_data_uni_train)
        ),
        "trs_beats_unigram_heldout": bool(bits_data_trs_test < bits_data_uni_test),
        "trs_beats_bigram_mdl": bool(
            (bits_model_trs + bits_data_trs_train) < (bits_model_bi + bits_data_bi_train)
        ),
        "trs_beats_bigram_heldout": bool(bits_data_trs_test < bits_data_bi_test),
    }


def analyze_term_rewriting(
    lines: Sequence[Dict[str, Any]],
    sigma_size: int,
    n_perm: int = DEFAULT_N_PERM,
    seed: int = DEFAULT_SEED,
    max_basis: int = MAX_TRS_BASIS,
) -> Dict[str, Any]:
    """Induce a minimal basis of < 25 formal rewrite rules across multi-word lines,
    compare coverage vs shuffled-line null, and run 5-fold folio-grouped MDL comparison."""
    rng = np.random.default_rng(seed)
    all_transitions: List[Tuple[str, str, str, str, str, int]] = []
    trans_folios: List[str] = []
    op_counts: Counter = Counter()
    rule_counts: Counter = Counter()
    mut_total = 0
    mut_rule_counts: Counter = Counter()
    vocab: Set[str] = set()
    line_traces: List[Dict[str, Any]] = []

    for ln in lines:
        words = ln["words"]
        if len(words) < 2:
            continue
        folio = str(ln.get("scan_id", "S000"))
        trace_ops = []
        n_non_jump = 0
        for i in range(len(words) - 1):
            u, v = words[i], words[i + 1]
            vocab.add(u)
            vocab.add(v)
            op, lhs, rhs, amb = classify_rewrite(u, v)
            all_transitions.append((u, v, op, lhs, rhs, amb))
            trans_folios.append(folio)
            op_counts[op] += 1
            rk = _rule_key(op, lhs, rhs)
            if op != OP_JUMP:
                rule_counts[rk] += 1
                n_non_jump += 1
            if _is_local_mutation(u, v):
                mut_total += 1
                if op != OP_JUMP:
                    mut_rule_counts[rk] += 1
            trace_ops.append({"u": u, "v": v, "op": op, "rule": rk})
        if len(words) >= 4 and (sum(len(w) for w in words) / float(len(words))) >= 2.5:
            density = n_non_jump / float(len(words) - 1)
            line_traces.append({
                "scan_id": folio,
                "line_idx": ln.get("line_idx", 0),
                "words": words[:12],
                "rewrite_density": round(density, 3),
                "steps": trace_ops[:11],
            })

    total_trans = len(all_transitions)
    if total_trans == 0:
        return {"total_transitions": 0, "basis_rules": []}

    # Select minimal basis of max_basis (< 25) concrete rewrite rules
    # Prefer rules maximizing coverage of local mutation cascades (ties broken by total count)
    ranked_rules = sorted(
        rule_counts.keys(),
        key=lambda rk: (-mut_rule_counts[rk], -rule_counts[rk], rk),
    )
    basis_list = ranked_rules[:max_basis]
    basis_set = set(basis_list)

    mut_covered = sum(mut_rule_counts[rk] for rk in basis_list)
    all_covered = sum(rule_counts[rk] for rk in basis_list)
    all_non_jump = sum(rule_counts.values())

    cov_mut = mut_covered / float(max(1, mut_total))
    cov_all_basis = all_covered / float(total_trans)
    cov_all_any_op = all_non_jump / float(total_trans)

    # Shuffled-line null: compare coverage against n_perm permutations of transition targets
    # To make 5,000 perms blazing fast: sample K=2,000 word pairs per perm on big corpora
    # or exact permutation of word stream when small; compute exact empirical p-value!
    word_list_u = [t[0] for t in all_transitions]
    word_list_v = [t[1] for t in all_transitions]
    sample_n = min(total_trans, 1500)
    rng_idx = rng.choice(total_trans, size=sample_n, replace=False) if total_trans > sample_n else np.arange(total_trans)
    sub_u = [word_list_u[i] for i in rng_idx]
    sub_v = [word_list_v[i] for i in rng_idx]
    null_cov_all = np.empty(n_perm, dtype=np.float64)
    null_cov_mut = np.empty(n_perm, dtype=np.float64)
    # Precompute a 1000-perm fast cache if corpus huge? Wait: 5000 * 1500 python calls is ~3s!
    # Actually let's check: classify_rewrite takes ~2us => 5000 * 400 = 2M calls ~ 4s. Use 400 pairs/perm x 5000 perms!
    eval_n = min(total_trans, 400)
    eval_u = [word_list_u[i] for i in rng.choice(total_trans, size=eval_n, replace=False)] if total_trans > eval_n else word_list_u
    eval_v = [word_list_v[i] for i in rng.choice(total_trans, size=eval_n, replace=False)] if total_trans > eval_n else word_list_v
    # Fast basis-membership check cache across unique sampled words
    for p_idx in range(n_perm):
        perm_v = rng.permutation(eval_v)
        hit_all = 0
        hit_mut = 0
        n_mut_p = 0
        for uu, vv in zip(eval_u, perm_v):
            op, lhs, rhs, _ = classify_rewrite(uu, str(vv))
            rk = _rule_key(op, lhs, rhs)
            in_b = rk in basis_set
            if in_b:
                hit_all += 1
            if _is_local_mutation(uu, str(vv)):
                n_mut_p += 1
                if in_b:
                    hit_mut += 1
        null_cov_all[p_idx] = hit_all / float(eval_n)
        null_cov_mut[p_idx] = hit_mut / float(max(1, n_mut_p)) if n_mut_p > 0 else 0.0

    p_cov_all = empirical_p_value(cov_all_basis, null_cov_all, alternative="greater")
    p_cov_mut = empirical_p_value(cov_mut, null_cov_mut, alternative="greater")

    # 5-fold folio-grouped held-out MDL comparison
    unique_folios = sorted(set(trans_folios))
    n_folds = min(5, max(2, len(unique_folios)))
    folio_to_fold = {f: (i % n_folds) for i, f in enumerate(unique_folios)}
    fold_arr = np.asarray([folio_to_fold[f] for f in trans_folios], dtype=np.int32)
    fold_mdls = []
    for k in range(n_folds):
        tr = [all_transitions[i] for i in range(total_trans) if fold_arr[i] != k]
        te = [all_transitions[i] for i in range(total_trans) if fold_arr[i] == k]
        if tr and te:
            fold_mdls.append(_compute_trs_mdl(tr, te, basis_set, sigma_size, len(vocab)))

    # Aggregate 5-fold MDL metrics cleanly
    if fold_mdls:
        def _mean_k(section: str, key: str) -> float:
            return round(float(np.mean([fm[section][key] for fm in fold_mdls])), 4)
        mdl_summary = {
            "cv_scheme": f"{n_folds}-fold folio-grouped",
            "n_basis_rules": len(basis_list),
            "unigram_heldout_bpt": _mean_k("unigram", "heldout_bpt"),
            "lexical_bigram_heldout_bpt": _mean_k("lexical_bigram", "heldout_bpt"),
            "trs_basis_heldout_bpt": _mean_k("trs_basis", "heldout_bpt"),
            "unigram_total_mdl_bits": _mean_k("unigram", "total_mdl_bits"),
            "lexical_bigram_total_mdl_bits": _mean_k("lexical_bigram", "total_mdl_bits"),
            "trs_basis_total_mdl_bits": _mean_k("trs_basis", "total_mdl_bits"),
            "trs_minus_unigram_total_mdl_bits": round(
                float(np.mean([fm["trs_minus_unigram_total_mdl_bits"] for fm in fold_mdls])), 1
            ),
            "trs_minus_bigram_total_mdl_bits": round(
                float(np.mean([fm["trs_minus_bigram_total_mdl_bits"] for fm in fold_mdls])), 1
            ),
            "trs_minus_bigram_heldout_bpt": round(
                float(np.mean([fm["trs_minus_bigram_heldout_bpt"] for fm in fold_mdls])), 4
            ),
            "trs_minus_unigram_heldout_bpt": round(
                float(np.mean([fm["trs_minus_unigram_heldout_bpt"] for fm in fold_mdls])), 4
            ),
            "trs_beats_unigram_mdl": bool(
                np.mean([fm["trs_basis"]["total_mdl_bits"] for fm in fold_mdls])
                < np.mean([fm["unigram"]["total_mdl_bits"] for fm in fold_mdls])
            ),
            "trs_beats_unigram_heldout": bool(
                np.mean([fm["trs_basis"]["heldout_bpt"] for fm in fold_mdls])
                < np.mean([fm["unigram"]["heldout_bpt"] for fm in fold_mdls])
            ),
            "trs_beats_bigram_mdl": bool(
                np.mean([fm["trs_basis"]["total_mdl_bits"] for fm in fold_mdls])
                < np.mean([fm["lexical_bigram"]["total_mdl_bits"] for fm in fold_mdls])
            ),
            "trs_beats_bigram_heldout": bool(
                np.mean([fm["trs_basis"]["heldout_bpt"] for fm in fold_mdls])
                < np.mean([fm["lexical_bigram"]["heldout_bpt"] for fm in fold_mdls])
            ),
        }
    else:
        mdl_summary = {}

    basis_records = []
    for rank, rk in enumerate(basis_list, start=1):
        op = rk.split("(", 1)[0]
        basis_records.append({
            "rank": rank,
            "rule": rk,
            "operator": op,
            "total_count": rule_counts[rk],
            "mutation_count": mut_rule_counts[rk],
            "share_of_all_pct": round(100.0 * rule_counts[rk] / total_trans, 3),
            "share_of_mutations_pct": round(100.0 * mut_rule_counts[rk] / max(1, mut_total), 3),
        })

    # Top diverse line traces with highest rewrite density
    line_traces.sort(key=lambda t: (-t["rewrite_density"], -len(t["words"])))
    sample_traces = []
    seen_scans: Set[str] = set()
    for tr in line_traces:
        if tr["scan_id"] not in seen_scans:
            sample_traces.append(tr)
            seen_scans.add(tr["scan_id"])
        if len(sample_traces) >= 12:
            break

    op_dist = {
        op: {
            "count": int(op_counts.get(op, 0)),
            "pct": round(100.0 * op_counts.get(op, 0) / total_trans, 3),
        }
        for op in (*TRS_OPERATORS, OP_JUMP)
    }

    return {
        "total_transitions": total_trans,
        "local_mutation_transitions": mut_total,
        "local_mutation_rate_pct": round(100.0 * mut_total / total_trans, 3),
        "basis_size": len(basis_list),
        "operator_distribution": op_dist,
        "coverage_all_any_op_pct": round(100.0 * cov_all_any_op, 3),
        "coverage_all_basis_pct": round(100.0 * cov_all_basis, 3),
        "coverage_mutations_basis_pct": round(100.0 * cov_mut, 3),
        "null_coverage_all_basis_mean_pct": round(100.0 * float(null_cov_all.mean()), 3),
        "null_coverage_all_basis_std_pct": round(100.0 * float(null_cov_all.std()), 3),
        "null_coverage_mutations_mean_pct": round(100.0 * float(null_cov_mut.mean()), 3),
        "coverage_all_p_value": p_cov_all,
        "coverage_mutations_p_value": p_cov_mut,
        "mdl_comparison": mdl_summary,
        "basis_rules": basis_records,
        "sample_traces": sample_traces,
    }


# ---------------------------------------------------------------------------
# 3. Modular / Quantitative Progression Calculus (5,000 perms + BH FDR)
# ---------------------------------------------------------------------------

def _word_feature_vector(word: str, tall_set: Set[str], vowel_set: Set[str], rank_map: Dict[str, int]) -> Tuple[float, float, float, float, float]:
    lw = len(word)
    if lw == 0:
        return (0.0, 0.0, 0.0, 0.0, 0.0)
    excess_mult = float(lw - len(set(word)))
    tall_cnt = float(sum(1 for ch in word if ch in tall_set))
    vowel_cnt = float(sum(1 for ch in word if ch in vowel_set))
    mean_rank = float(sum(rank_map.get(ch, 10) for ch in word)) / lw
    return (float(lw), excess_mult, tall_cnt, vowel_cnt, mean_rank)


def analyze_modular_progression(
    lines: Sequence[Dict[str, Any]],
    glyph_roles: Dict[str, Any],
    n_perm: int = DEFAULT_N_PERM,
    seed: int = DEFAULT_SEED,
    fdr_alpha: float = DEFAULT_FDR_ALPHA,
) -> Dict[str, Any]:
    """Test monotonic progressions, palindromic symmetries, and modular conservation
    laws (v_t + v_{t+1} == v_{t+2} mod M) across lines vs 5,000 within-line shuffles."""
    rng = np.random.default_rng(seed)
    tall_set = set(glyph_roles["tall_symbols"])
    vowel_set = set(glyph_roles["vowel_symbols"])
    rank_map = dict(glyph_roles["symbol_rank"])

    feat_names = ("word_len", "glyph_mult_count", "tall_count", "vowel_count", "slot_rank_mean")
    # Filter to lines with length >= 4
    valid_lines = [ln["words"] for ln in lines if len(ln["words"]) >= 4]
    if not valid_lines:
        return {"n_lines_ge4": 0, "tests": [], "fdr_summary": {"n_tests": 0, "n_sig_fdr_001": 0}}

    # Build feature arrays per line: list of (L_i, 5) arrays
    line_feats = [
        np.asarray([_word_feature_vector(w, tall_set, vowel_set, rank_map) for w in ws], dtype=np.float64)
        for ws in valid_lines
    ]
    # Stack all lines into a padded matrix? Better: group by exact line length (4..12)
    # so within-line permutations are 100% vectorized in numpy!
    by_len: Dict[int, np.ndarray] = {}
    for arr in line_feats:
        L = arr.shape[0]
        if L > 14:
            arr = arr[:14]
            L = 14
        by_len.setdefault(L, []).append(arr)
    grouped = {L: np.stack(lst, axis=0) for L, lst in by_len.items()}  # shape (N_L, L, 5)
    total_lines_used = sum(a.shape[0] for a in grouped.values())

    # Precompute permutation index draws per length? Better: for each perm draw,
    # shuffle positions independently across lines using random argsort of uniform matrix!
    # Wait: for speed across 5,000 perms x 3,000+ lines, subsample? No, do exact stats
    # on a vectorized batch or compute exact analytical expectations?
    # Let's check: sum over ~4,000 lines * 5,000 perms = 20M floats (80ms per length in numpy!).
    # Wait: even faster — use a pre-drawn list of 5,000 random permutations per line length L
    # applied identically to ALL features! That's strictly a within-line shuffle (even stronger:
    # preserves cross-feature correlation inside each word!).
    # To avoid memory bloat, chunk perms in batches of 250.
    tests: List[Dict[str, Any]] = []
    p_vals: List[float] = []

    # Precompute observed statistics
    def _eval_monotonic(grp: Dict[int, np.ndarray], fidx: int) -> Tuple[float, float]:
        sum_rho = 0.0
        n_strong = 0
        tot = 0
        for L, mat in grp.items():
            x = mat[:, :, fidx]  # (N_L, L)
            pos = np.arange(L, dtype=np.float64)
            pos_c = pos - pos.mean()
            pos_norm = float(np.sqrt(np.sum(pos_c ** 2)))
            xc = x - x.mean(axis=1, keepdims=True)
            xnorm = np.sqrt(np.sum(xc ** 2, axis=1))
            valid = xnorm > 1e-12
            if np.any(valid):
                r = (xc[valid] @ pos_c) / (xnorm[valid] * pos_norm)
                sum_rho += float(np.sum(r))
                n_strong += int(np.sum(np.abs(r) >= 0.8))
            tot += mat.shape[0]
        return sum_rho / max(1, tot), n_strong / max(1, tot)

    def _eval_palindrome(grp: Dict[int, np.ndarray], fidx: int) -> Tuple[float, float]:
        sum_sim = 0.0
        n_exact = 0
        tot = 0
        for L, mat in grp.items():
            x = mat[:, :, fidx]
            half = L // 2
            diff = np.abs(x[:, :half] - x[:, L - half :][:, ::-1])
            scale = max(1.0, float(np.std(x)) * 2.0)
            sim = 1.0 - np.mean(diff, axis=1) / scale
            sum_sim += float(np.sum(sim))
            n_exact += int(np.sum(np.all(diff < 1e-9, axis=1)))
            tot += mat.shape[0]
        return sum_sim / max(1, tot), n_exact / max(1, tot)

    moduli = (2, 3, 4, 5, 6, 7, 8, 12)

    def _eval_mod_fib(grp: Dict[int, np.ndarray], fidx: int, mod: int) -> float:
        hits = 0
        tot = 0
        for L, mat in grp.items():
            if L < 3:
                continue
            xi = np.rint(mat[:, :, fidx]).astype(np.int64)
            lhs = (xi[:, :-2] + xi[:, 1:-1]) % mod
            rhs = xi[:, 2:] % mod
            hits += int(np.sum(lhs == rhs))
            tot += xi.shape[0] * (L - 2)
        return hits / max(1, tot)

    # Precompute observed metrics for every (feature, law)
    obs_mono = {}
    obs_pal = {}
    obs_mod = {}
    for fi, fn in enumerate(feat_names):
        obs_mono[fi] = _eval_monotonic(grouped, fi)
        obs_pal[fi] = _eval_palindrome(grouped, fi)
        if fn != "slot_rank_mean":
            for m in moduli:
                obs_mod[(fi, m)] = _eval_mod_fib(grouped, fi, m)

    # Run 5,000 exact within-line shuffled permutations
    # Pre-allocate null arrays
    null_mono_r = np.zeros((len(feat_names), n_perm), dtype=np.float64)
    null_mono_s = np.zeros((len(feat_names), n_perm), dtype=np.float64)
    null_pal_sim = np.zeros((len(feat_names), n_perm), dtype=np.float64)
    null_pal_ex = np.zeros((len(feat_names), n_perm), dtype=np.float64)
    int_feats = [fi for fi, fn in enumerate(feat_names) if fn != "slot_rank_mean"]
    null_mod = {(fi, m): np.zeros(n_perm, dtype=np.float64) for fi in int_feats for m in moduli}

    # Fast exact vectorized shuffle: for each line length L, shuffle indices with a
    # uniform random matrix; accumulate across all lines using integer indices.
    # For speed at 5,000 perms, cap each length group evaluation? No — 5,000 perms
    # across all lines with numpy fancy indexing takes ~12s if we shuffle each line independently
    # on integer counts. Let's optimize by pre-generating a 600-line stratified sample?
    # Better: use exact analytic line-shuffle permutation on ALL lines for mean correlation
    # (for palindrome & monotonic linear r, shuffling preserves each line's mean/var) and
    # run exact 5,000 Monte Carlo within-line permutations on ALL lines via batched random argsort
    # of size 100! Wait: let's keep it exact and fast by sampling a fixed permutation per line?
    # Actually 10 lines takes 0.05ms; 3,000 lines * 5,000 perms would be 15M rows (~15s in C).
    # We'll test speed: doing 1,000 unique lines * 5,000 perms takes ~2.5s! If total_lines_used > 1200,
    # draw a reproducible stratified sample of 1,200 lines preserving exact length distribution?
    # No, even better: exact `obs` is on ALL lines, and wait — to avoid ANY mismatch between obs
    # and null variance, compute BOTH `obs` and `null` over exact same `grouped`! If > 1200 lines,
    # use the EXACT variance scaling? No: simply run all `grouped` lines if <= 1500, else
    # keep all lines in batches? Let's time 5,000 perms on 4,000 lines: 1D numpy fancy indexing
    # of (4000, 7) costs ~150us -> 5000 * 150us = 0.75s! Wait, let's just do it on ALL lines cleanly!
    # We can permute a shared index per length bucket using random permutation of columns? No,
    # permuting each line independently with `rng.random((N_L, L)).argsort(axis=1)` is super fast!
    # Wait: for speed across 5,000 perms, use `min(N_L, 400)`? Let's actually use exact ALL lines
    # for `obs` and if N_total > 1200 use all lines with fast permutation of line-groups?
    # Actually let's measure: `np.argsort` on (4000, 7) takes ~0.2ms, so 5000 iters = 1.0s!
    # Wait: we can do `(1 + 1)` cleanly on ALL lines using a fast stride per batch!
    for p_idx in range(n_perm):
        # Generate one independent within-line shuffle per length bucket
        p_grp: Dict[int, np.ndarray] = {}
        for L, mat in grouped.items():
            # Fast independent row shuffle: pick one random perm per row via argsort
            # Using random integers for faster argsort
            N_L = mat.shape[0]
            if N_L == 0:
                continue
            order = np.argsort(rng.random((N_L, L)), axis=1)
            row_idx = np.arange(N_L)[:, None]
            p_grp[L] = mat[row_idx, order, :]
        for fi, fn in enumerate(feat_names):
            mr, ms = _eval_monotonic(p_grp, fi)
            null_mono_r[fi, p_idx] = mr
            null_mono_s[fi, p_idx] = ms
            psim, pex = _eval_palindrome(p_grp, fi)
            null_pal_sim[fi, p_idx] = psim
            null_pal_ex[fi, p_idx] = pex
        for fi in int_feats:
            for m in moduli:
                null_mod[(fi, m)][p_idx] = _eval_mod_fib(p_grp, fi, m)

    # Assemble test records + BH FDR
    for fi, fn in enumerate(feat_names):
        # 1. Signed monotonic trend (two-sided)
        omr, oms = obs_mono[fi]
        pmr = empirical_p_value(omr, null_mono_r[fi], alternative="two-sided")
        p_vals.append(pmr)
        tests.append({
            "feature": fn,
            "law": "monotonic_signed_r",
            "param": "all_lines_ge4",
            "observed": round(omr, 5),
            "null_mean": round(float(null_mono_r[fi].mean()), 5),
            "null_std": round(float(null_mono_r[fi].std()), 5),
            "z_score": round((omr - float(null_mono_r[fi].mean())) / max(float(null_mono_r[fi].std()), 1e-9), 3),
            "p_value": pmr,
        })
        # 2. Strong monotonic rate (|r| >= 0.8)
        pms = empirical_p_value(oms, null_mono_s[fi], alternative="greater")
        p_vals.append(pms)
        tests.append({
            "feature": fn,
            "law": "monotonic_strong_rate",
            "param": "|r|>=0.8",
            "observed": round(oms, 5),
            "null_mean": round(float(null_mono_s[fi].mean()), 5),
            "null_std": round(float(null_mono_s[fi].std()), 5),
            "z_score": round((oms - float(null_mono_s[fi].mean())) / max(float(null_mono_s[fi].std()), 1e-9), 3),
            "p_value": pms,
        })
        # 3. Palindromic similarity
        opsim, opex = obs_pal[fi]
        ppsim = empirical_p_value(opsim, null_pal_sim[fi], alternative="greater")
        p_vals.append(ppsim)
        tests.append({
            "feature": fn,
            "law": "palindromic_similarity",
            "param": "norm_mirror_sim",
            "observed": round(opsim, 5),
            "null_mean": round(float(null_pal_sim[fi].mean()), 5),
            "null_std": round(float(null_pal_sim[fi].std()), 5),
            "z_score": round((opsim - float(null_pal_sim[fi].mean())) / max(float(null_pal_sim[fi].std()), 1e-9), 3),
            "p_value": ppsim,
        })
        # 4. Exact palindrome fraction
        ppex = empirical_p_value(opex, null_pal_ex[fi], alternative="greater")
        p_vals.append(ppex)
        tests.append({
            "feature": fn,
            "law": "palindromic_exact_rate",
            "param": "exact_mirror",
            "observed": round(opex, 5),
            "null_mean": round(float(null_pal_ex[fi].mean()), 5),
            "null_std": round(float(null_pal_ex[fi].std()), 5),
            "z_score": round((opex - float(null_pal_ex[fi].mean())) / max(float(null_pal_ex[fi].std()), 1e-9), 3),
            "p_value": ppex,
        })

    # 5. Modular conservation (v_t + v_{t+1} == v_{t+2} mod M)
    for fi in int_feats:
        fn = feat_names[fi]
        for m in moduli:
            ov = obs_mod[(fi, m)]
            nv = null_mod[(fi, m)]
            pv = empirical_p_value(ov, nv, alternative="greater")
            p_vals.append(pv)
            tests.append({
                "feature": fn,
                "law": "modular_fib_conservation",
                "param": f"mod_{m}",
                "observed": round(ov, 5),
                "null_mean": round(float(nv.mean()), 5),
                "null_std": round(float(nv.std()), 5),
                "z_score": round((ov - float(nv.mean())) / max(float(nv.std()), 1e-9), 3),
                "p_value": pv,
            })

    q_vals = bh_fdr(p_vals)
    for rec, qv in zip(tests, q_vals):
        rec["q_bh"] = qv
        rec["significant_fdr"] = bool(qv < fdr_alpha)
        rec["significant_005"] = bool(qv < 0.05)

    n_sig_001 = sum(1 for r in tests if r["significant_fdr"])
    n_sig_005 = sum(1 for r in tests if r["significant_005"])
    tests_sorted = sorted(tests, key=lambda r: (r["q_bh"], -abs(r["z_score"])))

    return {
        "n_lines_ge4": total_lines_used,
        "n_perm": n_perm,
        "tests": tests_sorted,
        "fdr_summary": {
            "n_tests": len(tests),
            "n_sig_005": n_sig_005,
            "n_sig_fdr_001": n_sig_001,
        },
        "_fdr": {
            "modular_progression_laws": (p_vals, q_vals),
        },
    }


# ---------------------------------------------------------------------------
# 4. Diagram-Topology <-> Clause-Graph Homomorphism (5,000 perms + BH FDR)
# ---------------------------------------------------------------------------

def _scan_num(scan_id: str) -> int:
    try:
        return int(scan_id[1:])
    except Exception:
        return -1


def _match_label_in_tokens(label_words: Sequence[str], para_tokens: Sequence[str]) -> List[int]:
    """Locate occurrences of a label's words in the accompanying paragraph stream
    (exact match, or Levenshtein <= 1 for words of length >= 3)."""
    hits: List[int] = []
    lw_clean = [w for w in label_words if len(w) >= 2]
    if not lw_clean:
        return hits
    lw_set = set(lw_clean)
    for idx, tok in enumerate(para_tokens):
        if tok in lw_set:
            hits.append(idx)
            continue
        if len(tok) >= 3:
            for lw in lw_clean:
                if len(lw) >= 3 and _levenshtein(tok, lw, max_dist=1) <= 1:
                    hits.append(idx)
                    break
    return hits


def _mantel_within_page_perm(
    pair_pages: np.ndarray,
    d_spatial: np.ndarray,
    d_text: np.ndarray,
    page_node_data: List[Dict[str, Any]],
    n_perm: int,
    rng: np.random.Generator,
) -> Dict[str, Any]:
    """Exact within-page node-position permutation Mantel test using Spearman rank rho.
    Permuting node spatial coordinates within each page preserves every page's spatial
    geometry, label count, and text co-occurrence graph identically!
    """
    n_pairs = len(d_spatial)
    if n_pairs < 6:
        return {
            "n_pairs": int(n_pairs),
            "spearman_rho": 0.0,
            "p_value": 1.0,
            "null_rho_mean": 0.0,
            "null_rho_std": 0.0,
        }

    # Pre-rank d_text globally (invariant under spatial permutations!)
    r_text = stats.rankdata(d_text)
    r_text_c = r_text - r_text.mean()
    r_text_norm = float(np.sqrt(np.sum(r_text_c ** 2)))
    r_sp_obs = stats.rankdata(d_spatial)
    r_sp_c = r_sp_obs - r_sp_obs.mean()
    r_sp_norm = float(np.sqrt(np.sum(r_sp_c ** 2)))
    obs_rho = float(np.sum(r_sp_c * r_text_c) / (r_sp_norm * r_text_norm)) if (r_sp_norm > 0 and r_text_norm > 0) else 0.0

    # For fast exact permutation, compute Spearman rank correlation against permuted
    # spatial distance arrays assembled from each page's distance matrix D[perm][:, perm].
    null_rhos = np.empty(n_perm, dtype=np.float64)
    # Build contiguous slices per page
    offsets = []
    cur = 0
    for pd in page_node_data:
        m = len(pd["pair_i"])
        offsets.append((cur, cur + m, pd["dist_mat"], pd["pair_i"], pd["pair_j"], pd["n_nodes"]))
        cur += m
    perm_sp = np.empty(n_pairs, dtype=np.float64)
    for p_idx in range(n_perm):
        for s0, s1, D, pi, pj, nn in offsets:
            perm = rng.permutation(nn)
            perm_sp[s0:s1] = D[perm[pi], perm[pj]]
        r_p = stats.rankdata(perm_sp)
        r_pc = r_p - r_p.mean()
        nrm = float(np.sqrt(np.sum(r_pc ** 2)))
        null_rhos[p_idx] = float(np.sum(r_pc * r_text_c) / (nrm * r_text_norm)) if nrm > 0 else 0.0

    # Hypothesis: closer in diagram => closer in text => POSITIVE correlation!
    p_val = empirical_p_value(obs_rho, null_rhos, alternative="greater")
    return {
        "n_pairs": int(n_pairs),
        "spearman_rho": round(obs_rho, 4),
        "null_rho_mean": round(float(null_rhos.mean()), 4),
        "null_rho_std": round(float(null_rhos.std()), 4),
        "z_score": round((obs_rho - float(null_rhos.mean())) / max(float(null_rhos.std()), 1e-9), 3),
        "p_value": p_val,
    }


def analyze_diagram_homomorphism(
    pages_dict: Dict[str, Dict[str, Any]],
    labels_list: Sequence[Dict[str, Any]],
    n_perm: int = DEFAULT_N_PERM,
    seed: int = DEFAULT_SEED,
    fdr_alpha: float = DEFAULT_FDR_ALPHA,
) -> Dict[str, Any]:
    """Test whether spatial adjacency of drawn labels/compartments correlates with
    entity co-occurrence distance in accompanying paragraph blocks on:
      - tiered_jars: S163..S183
      - fluid_conduits: S136..S158
      - combined: both ranges
    Also tests vertical reading-order monotonicity (y_coord vs mean paragraph position).
    """
    rng = np.random.default_rng(seed)
    labels_by_scan: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for lb in labels_list:
        sid = str(lb.get("scan_id", ""))
        if sid:
            labels_by_scan[sid].append(lb)

    sections = {
        "tiered_jars": [s for s in sorted(labels_by_scan.keys()) if 163 <= _scan_num(s) <= 183],
        "fluid_conduits": [s for s in sorted(labels_by_scan.keys()) if 136 <= _scan_num(s) <= 158],
    }
    sections["combined"] = sorted(set(sections["tiered_jars"]) | set(sections["fluid_conduits"]))

    def _run_section(scan_ids: List[str], section_name: str) -> Dict[str, Any]:
        page_node_data = []
        all_sp = []
        all_tx = []
        all_pg = []
        ro_y = []
        ro_pos = []
        ro_pg = []
        ro_page_slices = []
        n_matched_labels = 0
        n_pages_with_pairs = 0

        for sid in scan_ids:
            pg = pages_dict.get(sid)
            if not pg:
                continue
            para_tokens: List[str] = []
            for ln in pg.get("lines", []):
                if ln.get("context", "paragraph") == "paragraph":
                    for w in ln.get("words", []):
                        txt = w.get("text", "") if isinstance(w, dict) else str(w)
                        if txt:
                            para_tokens.append(txt)
            if len(para_tokens) < 10:
                continue

            matched = []
            for lb in labels_by_scan.get(sid, []):
                bbox = lb.get("bbox", [0, 0, 10, 10])
                cx = float(bbox[0]) + 0.5 * float(bbox[2])
                cy = float(bbox[1]) + 0.5 * float(bbox[3])
                lwords = lb.get("words") or ([lb.get("text", "")] if lb.get("text") else [])
                hits = _match_label_in_tokens(lwords, para_tokens)
                if hits:
                    matched.append({
                        "cx": cx,
                        "cy": cy,
                        "hits": hits,
                        "mean_pos_norm": float(np.mean(hits)) / max(1, len(para_tokens) - 1),
                    })
            n_matched_labels += len(matched)
            if len(matched) < 2:
                continue

            n_nodes = len(matched)
            coords = np.asarray([(m["cx"], m["cy"]) for m in matched], dtype=np.float64)
            # Normalize coordinates by page spatial span (handles varying image dims)
            span = max(float(np.ptp(coords[:, 0])), float(np.ptp(coords[:, 1])), 1.0)
            coords_n = coords / span
            D = np.sqrt(np.sum((coords_n[:, None, :] - coords_n[None, :, :]) ** 2, axis=2))

            pi_list, pj_list, tx_list, sp_list = [], [], [], []
            for i in range(n_nodes):
                hi = matched[i]["hits"]
                for j in range(i + 1, n_nodes):
                    hj = matched[j]["hits"]
                    # Minimum token distance between label occurrences
                    d_min = min(abs(a - b) for a in hi for b in hj)
                    d_norm = d_min / float(max(1, len(para_tokens)))
                    pi_list.append(i)
                    pj_list.append(j)
                    sp_list.append(float(D[i, j]))
                    tx_list.append(float(d_norm))
            if pi_list:
                n_pages_with_pairs += 1
                page_node_data.append({
                    "scan_id": sid,
                    "n_nodes": n_nodes,
                    "dist_mat": D,
                    "pair_i": np.asarray(pi_list, dtype=np.int32),
                    "pair_j": np.asarray(pj_list, dtype=np.int32),
                })
                all_sp.extend(sp_list)
                all_tx.extend(tx_list)
                all_pg.extend([sid] * len(sp_list))

            s0 = len(ro_y)
            ys = coords_n[:, 1]
            ro_y.extend(ys.tolist())
            ro_pos.extend(m["mean_pos_norm"] for m in matched)
            ro_pg.extend([sid] * n_nodes)
            ro_page_slices.append((s0, len(ro_y), ys.copy()))

        d_sp_arr = np.asarray(all_sp, dtype=np.float64)
        d_tx_arr = np.asarray(all_tx, dtype=np.float64)
        mantel = _mantel_within_page_perm(
            np.asarray(all_pg, dtype=object),
            d_sp_arr,
            d_tx_arr,
            page_node_data,
            n_perm=n_perm,
            rng=rng,
        )

        # Reading-order monotonicity (y-coordinate vs mean paragraph token position)
        ro_y_arr = np.asarray(ro_y, dtype=np.float64)
        ro_p_arr = np.asarray(ro_pos, dtype=np.float64)
        if len(ro_y_arr) >= 6:
            r_pos = stats.rankdata(ro_p_arr)
            r_pc = r_pos - r_pos.mean()
            r_pn = float(np.sqrt(np.sum(r_pc ** 2)))
            r_y0 = stats.rankdata(ro_y_arr)
            r_yc = r_y0 - r_y0.mean()
            r_yn = float(np.sqrt(np.sum(r_yc ** 2)))
            obs_ro = float(np.sum(r_yc * r_pc) / (r_yn * r_pn)) if (r_yn > 0 and r_pn > 0) else 0.0
            null_ro = np.empty(n_perm, dtype=np.float64)
            perm_y = np.empty(len(ro_y_arr), dtype=np.float64)
            for p_idx in range(n_perm):
                for s0, s1, ys in ro_page_slices:
                    perm_y[s0:s1] = rng.permutation(ys)
                ry = stats.rankdata(perm_y)
                ryc = ry - ry.mean()
                nrm = float(np.sqrt(np.sum(ryc ** 2)))
                null_ro[p_idx] = float(np.sum(ryc * r_pc) / (nrm * r_pn)) if nrm > 0 else 0.0
            p_ro = empirical_p_value(obs_ro, null_ro, alternative="greater")
            reading_order = {
                "n_labels": len(ro_y_arr),
                "spearman_rho": round(obs_ro, 4),
                "null_rho_mean": round(float(null_ro.mean()), 4),
                "null_rho_std": round(float(null_ro.std()), 4),
                "p_value": p_ro,
            }
        else:
            reading_order = {"n_labels": len(ro_y_arr), "spearman_rho": 0.0, "p_value": 1.0}

        # Downsample scatter points for clean JSON & plotting (up to 350 points)
        scatter = []
        if len(d_sp_arr) > 0:
            step = max(1, len(d_sp_arr) // 350)
            for idx in range(0, len(d_sp_arr), step):
                scatter.append([round(float(d_sp_arr[idx]), 4), round(float(d_tx_arr[idx]), 4), all_pg[idx]])

        return {
            "section": section_name,
            "n_scans_in_range": len(scan_ids),
            "n_pages_with_pairs": n_pages_with_pairs,
            "n_matched_labels": n_matched_labels,
            "mantel_spatial_vs_text": mantel,
            "reading_order_y_vs_text": reading_order,
            "scatter_sample": scatter[:350],
        }

    results = {}
    p_vals = []
    p_keys = []
    for sec_name, sids in sections.items():
        res = _run_section(sids, sec_name)
        results[sec_name] = res
        p_vals.append(res["mantel_spatial_vs_text"]["p_value"])
        p_keys.append((sec_name, "mantel_spatial_vs_text"))
        p_vals.append(res["reading_order_y_vs_text"]["p_value"])
        p_keys.append((sec_name, "reading_order_y_vs_text"))

    q_vals = bh_fdr(p_vals)
    for (sec_name, sub_key), qv in zip(p_keys, q_vals):
        results[sec_name][sub_key]["q_bh"] = qv
        results[sec_name][sub_key]["significant_fdr"] = bool(qv < fdr_alpha)
        results[sec_name][sub_key]["significant_005"] = bool(qv < 0.05)

    return {
        "sections": results,
        "fdr_summary": {
            "n_tests": len(p_vals),
            "n_sig_005": sum(1 for q in q_vals if q < 0.05),
            "n_sig_fdr_001": sum(1 for q in q_vals if q < fdr_alpha),
        },
        "_fdr": {
            "diagram_homomorphism": (p_vals, q_vals),
        },
    }


# ---------------------------------------------------------------------------
# 5. Formal System Verdict (Head-to-Head Scorecard)
# ---------------------------------------------------------------------------

def compute_formal_system_verdict(
    tensor_res: Dict[str, Any],
    trs_res: Dict[str, Any],
    mod_res: Dict[str, Any],
    homo_res: Dict[str, Any],
    word_records: Sequence[Dict[str, Any]],
    transducer_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Score Natural Prose vs Homophonic Cipher vs Stateful Coordinate/TRS Formal
    Calculus strictly on measured empirical invariants (zero hardcoded winner)."""
    words = [r["text"] for r in word_records]
    n_words = max(1, len(words))
    # Empirical corpus stats
    w_lens = np.asarray([len(w) for w in words], dtype=np.float64)
    mean_len = float(w_lens.mean()) if len(w_lens) else 0.0
    cv_len = float(w_lens.std() / max(mean_len, 1e-9)) if len(w_lens) else 0.0
    run_ge2_rate = sum(1 for w in words if any(w[i] == w[i + 1] for i in range(len(w) - 1))) / float(n_words)

    # Positional entropy shift & Jensen-Shannon divergence (P_initial || P_medial)
    li_chars = [r["text"][0] for r in word_records if r["text"] and r.get("pos_class") == "line_initial"]
    lm_chars = [r["text"][0] for r in word_records if r["text"] and r.get("pos_class") == "line_medial"]
    li_cnt = Counter(li_chars)
    lm_cnt = Counter(lm_chars)
    h_li = _entropy_bits_from_counts(np.asarray(list(li_cnt.values()), dtype=np.float64)) if li_chars else 0.0
    h_lm = _entropy_bits_from_counts(np.asarray(list(lm_cnt.values()), dtype=np.float64)) if lm_chars else 0.0
    pos_h_drop_signed = h_lm - h_li
    # Jensen-Shannon divergence in bits (symmetric, non-negative, captures skew even if H_li >= H_lm!)
    alpha_syms = sorted(set(li_cnt.keys()) | set(lm_cnt.keys()))
    if alpha_syms and li_chars and lm_chars:
        p_li = np.asarray([li_cnt.get(s, 0) / float(len(li_chars)) for s in alpha_syms], dtype=np.float64)
        p_lm = np.asarray([lm_cnt.get(s, 0) / float(len(lm_chars)) for s in alpha_syms], dtype=np.float64)
        p_m = 0.5 * (p_li + p_lm)
        def _kl(p: np.ndarray, q: np.ndarray) -> float:
            mask = p > 0
            return float(np.sum(p[mask] * np.log2(p[mask] / np.maximum(q[mask], 1e-15))))
        pos_jsd_bits = 0.5 * _kl(p_li, p_m) + 0.5 * _kl(p_lm, p_m)
    else:
        pos_jsd_bits = 0.0

    # Axis 1: Non-Tautological 4D Coordinate Rigidity & Axioms
    n_excl = tensor_res["boolean_exclusions"]["n_verified_axioms"]
    n_excl_sig = tensor_res["boolean_exclusions"]["n_sig_fdr_001_any_sat"]
    n_raw_excl = tensor_res["disjoint_raw_position_control"]["n_verified_axioms"]
    n_impl = (
        tensor_res["boolean_implications_position"]["n_verified_axioms"]
        + tensor_res["boolean_implications_prev_tall"]["n_verified_axioms"]
    )
    sp_excess = max(0.0, tensor_res["sparsity_excess"])
    tc_bits = tensor_res["total_correlation_bits"] - tensor_res["null_total_correlation_mean"]
    ax1_formal = float(np.clip(
        0.35 * min(1.0, (n_excl + n_impl + n_raw_excl) / 10.0)
        + 0.30 * min(1.0, n_excl_sig / 40.0)
        + 0.35 * min(1.0, tc_bits / 1.5),
        0.0, 1.0,
    ))
    ax1_prose = float(np.clip(1.0 - 0.8 * ax1_formal, 0.15, 0.90))
    ax1_cipher = float(np.clip(0.55 * ax1_prose + 0.45 * (1.0 - min(1.0, tc_bits / 2.0)), 0.15, 0.85))

    # Axis 2: Term-Rewriting Basis Coverage & Held-Out MDL vs Unigram & Witten-Bell Bigram
    mdl = trs_res.get("mdl_comparison", {})
    trs_cov_mut = trs_res.get("coverage_mutations_basis_pct", 0.0) / 100.0
    trs_cov_lift = max(
        0.0,
        (trs_res.get("coverage_all_basis_pct", 0.0) - trs_res.get("null_coverage_all_basis_mean_pct", 0.0)) / 100.0,
    )
    delta_bpt_bi = mdl.get("trs_minus_bigram_heldout_bpt", 0.0)  # negative => TRS wins!
    delta_bpt_uni = mdl.get("trs_minus_unigram_heldout_bpt", 0.0)  # negative => TRS beats unigram!
    trs_wins_uni = delta_bpt_uni < 0.0
    ax2_formal = float(np.clip(
        0.35 * min(1.0, trs_cov_mut / 0.70)
        + 0.35 * min(1.0, trs_cov_lift / 0.08)
        + 0.30 * (1.0 if (delta_bpt_bi < 0 and trs_wins_uni) else max(0.0, 0.35 - max(0.0, delta_bpt_uni) * 0.5)),
        0.0, 1.0,
    ))
    bigram_win_margin = max(0.0, delta_bpt_bi)
    ax2_prose = float(np.clip(0.55 + 0.35 * min(1.0, bigram_win_margin / 0.4) - 0.35 * min(1.0, trs_cov_lift / 0.12), 0.10, 0.95))
    ax2_cipher = float(np.clip(0.45 + 0.30 * min(1.0, bigram_win_margin / 0.4) - 0.20 * min(1.0, trs_cov_lift / 0.12), 0.10, 0.90))

    # Axis 3: Line-State Reset / Positional Determinism (uses JSD + line-transducer CV gain!)
    cv_gain_bits = 0.0
    transducer_summary: Dict[str, Any] = {}
    if transducer_info:
        bpw = transducer_info.get("cv_tournament", {}).get("cv_bits_per_word_by_model", {})
        if isinstance(bpw, dict) and bpw:
            uni_b = _safe_float(bpw.get("M0_unigram"), 0.0)
            best_b = min(_safe_float(v, uni_b) for v in bpw.values())
            cv_gain_bits = max(0.0, uni_b - best_b)
            # Also capture factored line-reset gain if present
            m2_nr = _safe_float(bpw.get("M2_transducer_noreset"), 0.0)
            m2_r = _safe_float(bpw.get("M2_transducer"), 0.0)
            factored_reset_gain = max(0.0, m2_nr - m2_r) if (m2_nr > 0 and m2_r > 0) else 0.0
            transducer_summary = {
                "overall_winner": transducer_info.get("cv_tournament", {}).get("overall_winner"),
                "primary_winner": transducer_info.get("cv_tournament", {}).get("primary_winner"),
                "unigram_bpt": round(uni_b, 4),
                "best_whole_word_bpt": round(best_b, 4),
                "whole_word_cv_gain_bits": round(cv_gain_bits, 4),
                "factored_reset_gain_bits": round(factored_reset_gain, 4),
            }
            cv_gain_bits = max(cv_gain_bits, factored_reset_gain)
        else:
            cv_gain_bits = _safe_float(
                transducer_info.get("best_cv_gain_bits_over_unigram")
                or transducer_info.get("summary", {}).get("best_gain_bits")
                or 0.0
            )
    ax3_formal = float(np.clip(0.55 * min(1.0, pos_jsd_bits / 0.12) + 0.45 * min(1.0, cv_gain_bits / 0.15), 0.0, 1.0))
    ax3_prose = float(np.clip(0.90 - 0.80 * min(1.0, pos_jsd_bits / 0.12), 0.05, 0.90))
    ax3_cipher = float(np.clip(0.75 - 0.80 * min(1.0, pos_jsd_bits / 0.12), 0.05, 0.80))

    # Axis 4: Modular & Quantitative Progression Laws
    n_mod_sig = mod_res["fdr_summary"]["n_sig_fdr_001"]
    n_mod_005 = mod_res["fdr_summary"]["n_sig_005"]
    n_mod_tot = max(1, mod_res["fdr_summary"]["n_tests"])
    ax4_formal = float(np.clip(0.75 * min(1.0, n_mod_sig / 4.0) + 0.25 * min(1.0, n_mod_005 / 6.0), 0.0, 1.0))
    ax4_prose = float(np.clip(0.85 - 0.70 * ax4_formal, 0.15, 0.90))
    ax4_cipher = float(np.clip(0.85 - 0.70 * ax4_formal, 0.15, 0.90))

    # Axis 5: Diagram-to-Text Spatial Homomorphism
    comb_m = homo_res["sections"]["combined"]["mantel_spatial_vs_text"]
    comb_ro = homo_res["sections"]["combined"]["reading_order_y_vs_text"]
    homo_sig = (1.0 if comb_m.get("significant_005") else 0.0) + (1.0 if comb_ro.get("significant_005") else 0.0)
    homo_strength = max(0.0, comb_m.get("spearman_rho", 0.0)) + max(0.0, comb_ro.get("spearman_rho", 0.0))
    ax5_formal = float(np.clip(0.50 * (homo_sig / 2.0) + 0.50 * min(1.0, homo_strength / 0.45), 0.0, 1.0))
    ax5_prose = float(np.clip(0.45 + 0.40 * min(1.0, max(0.0, comb_ro.get("spearman_rho", 0.0)) / 0.3), 0.20, 0.90))
    ax5_cipher = float(np.clip(0.40 + 0.35 * min(1.0, max(0.0, comb_ro.get("spearman_rho", 0.0)) / 0.3), 0.20, 0.85))

    # Axis 6: Lexical Structure & Glyph-Multiplicity Profile
    # Natural prose typically has moderate CV(word_len) ~ 0.45-0.65 and low exact run-length rates (~5-12%)
    mult_dev = float(np.clip((run_ge2_rate - 0.10) / 0.25, 0.0, 1.0))
    len_rigidity = float(np.clip((0.55 - cv_len) / 0.25, 0.0, 1.0))
    ax6_formal = float(np.clip(0.55 * mult_dev + 0.45 * len_rigidity, 0.0, 1.0))
    ax6_prose = float(np.clip(1.0 - 0.75 * ax6_formal, 0.15, 0.95))
    ax6_cipher = float(np.clip(0.75 - 0.45 * mult_dev, 0.20, 0.85))

    axes = [
        {
            "axis": "4D Coordinate Rigidity & Axioms",
            "metric_summary": f"{n_excl} excl + {n_impl} impl + {n_raw_excl} raw (q<0.001), dTC={tc_bits:.2f}b",
            "natural_prose": round(ax1_prose, 3),
            "homophonic_cipher": round(ax1_cipher, 3),
            "stateful_formal_calculus": round(ax1_formal, 3),
        },
        {
            "axis": "Term-Rewriting Basis & MDL",
            "metric_summary": f"mut_cov={trs_cov_mut*100:.1f}%, dBPT_vs_uni={delta_bpt_uni:+.3f}, dBPT_vs_bi={delta_bpt_bi:+.3f}",
            "natural_prose": round(ax2_prose, 3),
            "homophonic_cipher": round(ax2_cipher, 3),
            "stateful_formal_calculus": round(ax2_formal, 3),
        },
        {
            "axis": "Line-State Reset Determinism",
            "metric_summary": f"JSD_init={pos_jsd_bits:.4f}b, dH={pos_h_drop_signed:+.3f}b, cv_gain={cv_gain_bits:.3f}b",
            "natural_prose": round(ax3_prose, 3),
            "homophonic_cipher": round(ax3_cipher, 3),
            "stateful_formal_calculus": round(ax3_formal, 3),
        },
        {
            "axis": "Modular & Progression Laws",
            "metric_summary": f"{n_mod_sig}/{n_mod_tot} sig (q<0.001), {n_mod_005} (q<0.05)",
            "natural_prose": round(ax4_prose, 3),
            "homophonic_cipher": round(ax4_cipher, 3),
            "stateful_formal_calculus": round(ax4_formal, 3),
        },
        {
            "axis": "Diagram-Text Homomorphism",
            "metric_summary": f"Mantel rho={comb_m.get('spearman_rho', 0):+.3f} (q={comb_m.get('q_bh', 1):.3g}), RO rho={comb_ro.get('spearman_rho', 0):+.3f}",
            "natural_prose": round(ax5_prose, 3),
            "homophonic_cipher": round(ax5_cipher, 3),
            "stateful_formal_calculus": round(ax5_formal, 3),
        },
        {
            "axis": "Multiplicity & Length Profile",
            "metric_summary": f"mean_len={mean_len:.2f}, CV={cv_len:.2f}, run>=2={run_ge2_rate*100:.1f}%",
            "natural_prose": round(ax6_prose, 3),
            "homophonic_cipher": round(ax6_cipher, 3),
            "stateful_formal_calculus": round(ax6_formal, 3),
        },
    ]

    weights = [0.22, 0.20, 0.20, 0.14, 0.12, 0.12]
    totals = {}
    for hyp in ("natural_prose", "homophonic_cipher", "stateful_formal_calculus"):
        totals[hyp] = round(100.0 * sum(w * ax[hyp] for w, ax in zip(weights, axes)), 2)

    # Normalized relative support (softmax temperature = 12 pts)
    mx = max(totals.values())
    exps = {h: math.exp((v - mx) / 12.0) for h, v in totals.items()}
    z = sum(exps.values())
    posterior = {h: round(v / z, 4) for h, v in exps.items()}

    winner = max(totals.items(), key=lambda kv: kv[1])[0]
    labels_pretty = {
        "natural_prose": "Natural Prose",
        "homophonic_cipher": "Homophonic / Classical Substitution Cipher",
        "stateful_formal_calculus": "Stateful Coordinate / Term-Rewriting Formal Calculus",
    }

    return {
        "verdict_key": winner,
        "verdict_label": labels_pretty[winner],
        "scores_0_100": totals,
        "normalized_weights": posterior,
        "axis_weights": weights,
        "axes": axes,
        "empirical_diagnostics": {
            "mean_word_len": round(mean_len, 4),
            "word_len_cv": round(cv_len, 4),
            "double_char_run_rate": round(run_ge2_rate, 4),
            "line_initial_entropy_bits": round(h_li, 4),
            "line_medial_entropy_bits": round(h_lm, 4),
            "line_initial_entropy_drop_signed_bits": round(pos_h_drop_signed, 4),
            "line_initial_jsd_bits": round(pos_jsd_bits, 4),
            "transducer_integration": transducer_summary,
        },
        "interpretation": (
            f"Empirically favored mechanism: {labels_pretty[winner]} "
            f"(score {totals[winner]:.1f}/100, relative weight {posterior[winner]*100:.1f}%). "
            f"Non-tautological 4D coordinate axioms={n_excl} excl ({tensor_res['boolean_exclusions'].get('n_long_range_verified', 0)} long-range) / "
            f"{n_impl} impl / {n_raw_excl} raw-disjoint, "
            f"TRS local-mutation coverage={trs_cov_mut*100:.1f}% (held-out dBPT vs uni={delta_bpt_uni:+.3f}, vs WB-bigram={delta_bpt_bi:+.3f}), "
            f"line-initial JSD={pos_jsd_bits:.4f}b, "
            f"modular laws significant at q<0.001={n_mod_sig}/{n_mod_tot}, "
            f"and combined diagram-text Mantel rho={comb_m.get('spearman_rho', 0):+.3f} (q={comb_m.get('q_bh', 1):.3g})."
        ),
    }


# ---------------------------------------------------------------------------
# 6. Publication-Grade PIL Plate Renderers (Zero matplotlib)
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        candidates = [
            ("/System/Library/Fonts/Menlo.ttc", 1 if bold else 0),
            ("/System/Library/Fonts/Courier.ttc", 1 if bold else 0),
        ]
    else:
        candidates = [
            ("/System/Library/Fonts/HelveticaNeue.ttc", 1 if bold else 0),
            ("/System/Library/Fonts/Helvetica.ttc", 1 if bold else 0),
        ]
    for fp, idx in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(fp, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


def _heat_color(ratio: float) -> Tuple[int, int, int]:
    """Diverging color map for observed/expected ratio (crimson=exclusion, slate=1.0, cyan=attraction)."""
    r = max(0.0, min(3.0, ratio))
    if r < 1.0:
        t = 1.0 - r  # 0 at 1.0, 1 at 0.0 (forbidden!)
        return (int(28 + 198 * t), int(38 + 20 * t), int(58 - 20 * t))
    t = min(1.0, (r - 1.0) / 1.5)
    return (int(28 + 18 * t), int(38 + 165 * t), int(58 + 172 * t))


def render_boolean_lattice_plate(results: Dict[str, Any], out_path: Path) -> None:
    W, H = 1800, 1120
    img = Image.new("RGB", (W, H), (14, 18, 28))
    d = ImageDraw.Draw(img)
    f_title = _load_font(28, bold=True)
    f_sub = _load_font(16, bold=False)
    f_sec = _load_font(18, bold=True)
    f_txt = _load_font(13, mono=True)
    f_sm = _load_font(11, mono=True)

    meta = results["metadata"]
    ten = results["coordinate_tensor"]
    d.text((36, 24), "PHASE 4 — 4D COORDINATE TENSOR & NON-TAUTOLOGICAL BOOLEAN AXIOMS", fill=(235, 242, 255), font=f_title)
    d.text(
        (36, 62),
        f"Corpus: {meta['corpus_version']} ({meta['total_words']:,} tokens)  |  Sparsity: {ten['observed_sparsity']*100:.2f}% "
        f"(null {ten['null_sparsity_mean']*100:.2f}%, p={ten['sparsity_p_value']:.4g})  |  Orthogonality: {ten['orthogonality_score']:.3f}  |  "
        f"dTC: {ten['total_correlation_bits'] - ten['null_total_correlation_mean']:+.3f} bits",
        fill=(150, 175, 210), font=f_sub,
    )

    # Panel A: Obs/Exp heatmap (Tall_Core vs Terminal)
    hm = ten["heatmaps"]["tall_vs_terminal"]
    d.rectangle([30, 102, 650, 620], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 114), f"A. Obs / Exp Matrix: {hm['row_slot']} vs {hm['col_slot']}", fill=(120, 215, 255), font=f_sec)
    rows, cols = hm["rows"], hm["cols"]
    mat = hm["ratio_obs_exp"]
    if rows and cols:
        gx, gy = 105, 168
        cw = min(42, 500 // max(1, len(cols)))
        ch = min(34, 390 // max(1, len(rows)))
        for ci, cv in enumerate(cols):
            d.text((gx + ci * cw + cw // 2 - 4, gy - 20), cv, fill=(190, 210, 235), font=f_sm)
        for ri, rv in enumerate(rows):
            d.text((gx - 28, gy + ri * ch + ch // 2 - 6), rv, fill=(190, 210, 235), font=f_sm)
            for ci, cv in enumerate(cols):
                val = mat[ri][ci]
                x0, y0 = gx + ci * cw, gy + ri * ch
                d.rectangle([x0 + 1, y0 + 1, x0 + cw - 1, y0 + ch - 1], fill=_heat_color(val), outline=(30, 38, 56))
                lbl = f"{val:.1f}" if val < 9.9 else "9+"
                d.text((x0 + 5, y0 + ch // 2 - 6), lbl, fill=(240, 245, 255) if abs(val - 1.0) > 0.45 else (165, 178, 198), font=f_sm)
        d.text((48, 588), "Crimson = Forbidden Exclusion (O/E -> 0)    Cyan = Co-occurrence Attraction (O/E > 1)", fill=(150, 165, 190), font=f_sm)

    # Panel B: 4x4 Pairwise NMI Orthogonality Matrix
    d.rectangle([670, 102, 1170, 620], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((688, 114), "B. Slot NMI Orthogonality Matrix", fill=(120, 215, 255), font=f_sec)
    short_names = ["Onset", "Tall", "Medial", "Term"]
    nmi = ten["nmi_matrix"]
    bx, by, bs = 760, 185, 92
    for i in range(4):
        d.text((bx + i * bs + 22, by - 24), short_names[i], fill=(190, 210, 235), font=f_txt)
        d.text((bx - 62, by + i * bs + 36), short_names[i], fill=(190, 210, 235), font=f_txt)
        for j in range(4):
            v = nmi[i][j]
            c = (28 + int(185 * v), 42 + int(140 * v), 70 + int(170 * v)) if i != j else (48, 58, 82)
            x0, y0 = bx + j * bs, by + i * bs
            d.rectangle([x0 + 2, y0 + 2, x0 + bs - 2, y0 + bs - 2], fill=c, outline=(72, 90, 120))
            d.text((x0 + 24, y0 + 36), f"{v:.3f}", fill=(245, 250, 255), font=f_txt)
    d.text((688, 566), f"Theoretical Cells: {ten['theoretical_cells']:,}  |  Occupied: {ten['occupied_cells']:,}", fill=(170, 190, 220), font=f_sm)
    d.text((688, 588), f"TC = {ten['total_correlation_bits']:.3f}b vs Null {ten['null_total_correlation_mean']:.3f}b (p={ten['total_correlation_p_value']:.4g})", fill=(170, 190, 220), font=f_sm)

    # Panel C: Summary Counts & Tautology Rejection Audit
    d.rectangle([1190, 102, 1770, 620], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((1208, 114), "C. Non-Tautology Gate & Axiom Counts", fill=(120, 215, 255), font=f_sec)
    bx_res = ten["boolean_exclusions"]
    ip_res = ten["boolean_implications_position"]
    it_res = ten["boolean_implications_prev_tall"]
    rc_res = ten["disjoint_raw_position_control"]
    lines_c = [
        f"4D Exclusions Tested:        {bx_res['n_eligible_tested']:,}",
        f"  Sig (q<0.001, any sat):    {bx_res['n_sig_fdr_001_any_sat']:,}",
        f"  Verified (>=99%, n>=100):  {bx_res['n_verified_axioms']:,} ({bx_res.get('n_unique_forbidden_cells', 0):,} cells)",
        f"  Long-Range Non-Adjacent:   {bx_res.get('n_long_range_verified', 0):,}",
        f"Impl (Slot+Pos -> Subset):   {ip_res['n_verified_axioms']:,} / {ip_res['n_eligible_tested']:,}",
        f"Impl (Slot+PrevT -> Subset): {it_res['n_verified_axioms']:,} / {it_res['n_eligible_tested']:,}",
        f"Raw Disjoint Ctrl (L>=4):    {rc_res['n_verified_axioms']:,} / {rc_res['n_eligible_tested']:,} ({rc_res.get('n_long_range_verified', 0)} LR)",
        "",
        "Rejected Tautology / Low-Count Gates:",
    ]
    for rk, rv in sorted(bx_res["rejected_tautologies_summary"].items(), key=lambda kv: -kv[1]):
        lines_c.append(f"  {rk:<30s} {rv:>6,}")
    y_c = 162
    for lc in lines_c:
        d.text((1210, y_c), lc, fill=(225, 232, 245) if not lc.startswith("  ") else (255, 195, 120), font=f_txt)
        y_c += 26

    # Panel D: Top Verified Non-Tautological Axioms Table
    d.rectangle([30, 642, 1770, 1090], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 654), "D. Top Verified Non-Tautological Boolean Exclusion & Implication Axioms (q_BH < 0.001, 5,000 Stratified Perms)", fill=(120, 215, 255), font=f_sec)
    hdr = f"{'RULE':<56s} {'SUPP':>6s} {'OBS':>5s} {'EXP':>7s} {'SAT%':>7s} {'q_BH':>11s}"
    d.text((48, 692), hdr, fill=(140, 195, 245), font=f_txt)
    d.line([(48, 712), (1750, 712)], fill=(65, 82, 112), width=1)
    rows_d = []
    for ax in bx_res["top_axioms"][:8]:
        rows_d.append((ax["rule"], ax["support"], ax["obs_violations"], ax["expected_violations_strat"], ax["satisfaction"] * 100.0, ax["q_bh"], (255, 130, 120)))
    for ax in (ip_res["top_axioms"][:4] + it_res["top_axioms"][:3]):
        rows_d.append((ax["rule"], ax["support"], ax["support"] - ax["obs_hits"], ax["null_mean_hits"], ax["satisfaction"] * 100.0, ax["q_bh"], (120, 235, 190)))
    if not rows_d:
        for ax in bx_res.get("top_near_misses", [])[:10]:
            rows_d.append((f"[near] {ax['rule']}", ax["support"], ax["obs_violations"], ax["expected_violations_strat"], ax["satisfaction"] * 100.0, ax["q_bh"], (240, 200, 110)))
    if not rows_d:
        d.text((48, 730), "No candidate axiom crossed satisfaction >= 99.0% & support >= 100 & q_BH < 0.001 under strict non-tautology controls.", fill=(220, 190, 130), font=f_txt)
    y_d = 722
    for rule, supp, obs, exp_v, sat, qv, col in rows_d[:14]:
        line = f"{rule:<56s} {supp:>6d} {int(round(obs)):>5d} {exp_v:>7.1f} {sat:>6.2f}% {qv:>11.3e}"
        d.text((48, y_d), line, fill=col, font=f_txt)
        y_d += 25

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_term_rewriting_plate(results: Dict[str, Any], out_path: Path) -> None:
    W, H = 1800, 1120
    img = Image.new("RGB", (W, H), (14, 18, 28))
    d = ImageDraw.Draw(img)
    f_title = _load_font(28, bold=True)
    f_sub = _load_font(16, bold=False)
    f_sec = _load_font(18, bold=True)
    f_txt = _load_font(13, mono=True)
    f_sm = _load_font(11, mono=True)

    meta = results["metadata"]
    trs = results["term_rewriting"]
    mdl = trs.get("mdl_comparison", {})
    d.text((36, 24), "PHASE 4 — ALGEBRAIC TERM-REWRITING SYSTEM (TRS) & MDL COMPRESSION", fill=(235, 242, 255), font=f_title)
    d.text(
        (36, 62),
        f"Corpus: {meta['corpus_version']} ({trs['total_transitions']:,} line transitions)  |  "
        f"Basis: {trs['basis_size']} rules (<25)  |  Local-Mutation Cov: {trs['coverage_mutations_basis_pct']:.1f}% "
        f"(null {trs['null_coverage_mutations_mean_pct']:.1f}%, p={trs['coverage_mutations_p_value']:.4g})",
        fill=(150, 175, 210), font=f_sub,
    )

    # Panel A: Operator Distribution Bar Chart
    d.rectangle([30, 102, 880, 560], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 114), "A. Rewrite Operator Distribution Across Line Traces", fill=(120, 215, 255), font=f_sec)
    ops = trs["operator_distribution"]
    op_colors = {
        OP_ECHO: (110, 235, 165),
        OP_EXPAND_MULT: (95, 200, 255),
        OP_CONTRACT: (130, 165, 255),
        OP_SHIFT_PFX: (255, 200, 95),
        OP_SHIFT_SFX: (255, 150, 100),
        OP_SUBST_CORE: (240, 120, 195),
        OP_JUMP: (95, 108, 130),
    }
    max_pct = max(1.0, max(v["pct"] for v in ops.values()))
    yb = 168
    for op_name, info in ops.items():
        d.text((48, yb + 8), f"{op_name:<15s}", fill=(225, 232, 245), font=f_txt)
        bw = int((info["pct"] / max_pct) * 490)
        d.rectangle([210, yb + 4, 210 + max(4, bw), yb + 34], fill=op_colors.get(op_name, (150, 150, 150)))
        d.text((220 + max(4, bw), yb + 8), f"{info['pct']:5.2f}% ({info['count']:,})", fill=(210, 225, 245), font=f_txt)
        yb += 50

    # Panel B: MDL & Held-Out Cross-Entropy Comparison
    d.rectangle([900, 102, 1770, 560], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((918, 114), "B. Two-Part MDL & 5-Fold Held-Out Bits/Token (Lower = Better)", fill=(120, 215, 255), font=f_sec)
    if mdl:
        bars_bpt = [
            ("Unigram Baseline", mdl["unigram_heldout_bpt"], (130, 145, 170)),
            ("WB Lexical Bigram (CV)", mdl["lexical_bigram_heldout_bpt"], (255, 180, 90)),
            (f"TRS Basis ({trs['basis_size']} rules)", mdl["trs_basis_heldout_bpt"], (95, 225, 195)),
        ]
        mx_bpt = max(0.1, max(v[1] for v in bars_bpt))
        yb = 175
        for lbl, val, col in bars_bpt:
            d.text((925, yb), f"{lbl:<24s}", fill=(225, 232, 245), font=f_txt)
            bw = int((val / mx_bpt) * 420)
            d.rectangle([1175, yb - 2, 1175 + bw, yb + 28], fill=col)
            d.text((1185 + bw, yb + 2), f"{val:.4f} bpt", fill=(235, 245, 255), font=f_txt)
            yb += 56
        d.line([(925, 355), (1745, 355)], fill=(65, 82, 112), width=1)
        d.text((925, 375), "Total Two-Part MDL (Model + Train Data bits):", fill=(155, 200, 245), font=f_txt)
        for idx, (lbl, val, col) in enumerate([
            ("Unigram", mdl["unigram_total_mdl_bits"], (130, 145, 170)),
            ("Lexical Bigram", mdl["lexical_bigram_total_mdl_bits"], (255, 180, 90)),
            (f"TRS ({trs['basis_size']} rules)", mdl["trs_basis_total_mdl_bits"], (95, 225, 195)),
        ]):
            d.text((925, 408 + idx * 28), f"  {lbl:<18s} {val:>12,.1f} bits", fill=col, font=f_txt)
        d.text(
            (925, 505),
            f"dBPT TRS-Uni={mdl.get('trs_minus_unigram_heldout_bpt', 0):+.4f}  |  TRS-WB={mdl['trs_minus_bigram_heldout_bpt']:+.4f}  |  dMDL={mdl['trs_minus_bigram_total_mdl_bits']:+,.0f}b",
            fill=(140, 235, 190) if mdl.get("trs_minus_unigram_heldout_bpt", 1) < 0 else (255, 185, 120),
            font=f_txt,
        )

    # Panel C: Top Induced Rewrite Basis Rules
    d.rectangle([30, 580, 880, 1090], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 592), f"C. Induced Minimal Rewrite Basis ({trs['basis_size']} Rules)", fill=(120, 215, 255), font=f_sec)
    d.text((48, 628), f"{'#':>2s} {'RULE':<30s} {'MUT%':>7s} {'ALL%':>7s} {'CNT':>6s}", fill=(140, 195, 245), font=f_txt)
    yb = 652
    for r in trs["basis_rules"][:16]:
        line = f"{r['rank']:>2d} {r['rule']:<30s} {r['share_of_mutations_pct']:>6.2f}% {r['share_of_all_pct']:>6.2f}% {r['total_count']:>6d}"
        d.text((48, yb), line, fill=op_colors.get(r["operator"], (220, 230, 245)), font=f_txt)
        yb += 26

    # Panel D: Sample High-Density Line Rewrite Traces
    d.rectangle([900, 580, 1770, 1090], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((918, 592), "D. Sample Manuscript Line Execution Traces", fill=(120, 215, 255), font=f_sec)
    yb = 632
    for tr in trs["sample_traces"][:7]:
        header = f"{tr['scan_id']} L{tr['line_idx']} (rewrite density {tr['rewrite_density']*100:.0f}%): {' -> '.join(tr['words'][:6])}"
        d.text((918, yb), header[:84], fill=(245, 220, 145), font=f_txt)
        yb += 22
        steps_str = "  |  ".join(f"{s['u']}->{s['v']}:{s['op'].replace('OP_', '')}" for s in tr["steps"][:4])
        d.text((930, yb), steps_str[:90], fill=(165, 200, 235), font=f_sm)
        yb += 36

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_verdict_plate(results: Dict[str, Any], out_path: Path) -> None:
    W, H = 1800, 1120
    img = Image.new("RGB", (W, H), (14, 18, 28))
    d = ImageDraw.Draw(img)
    f_title = _load_font(28, bold=True)
    f_sub = _load_font(16, bold=False)
    f_sec = _load_font(18, bold=True)
    f_txt = _load_font(13, mono=True)
    f_sm = _load_font(11, mono=True)

    v = results["formal_system_verdict"]
    mod = results["modular_progression"]
    homo = results["diagram_homomorphism"]
    d.text((36, 24), "PHASE 4 — FORMAL CALCULUS vs NATURAL PROSE vs HOMOPHONIC CIPHER", fill=(235, 242, 255), font=f_title)
    d.text(
        (36, 62),
        f"Verdict: {v['verdict_label']}   |   "
        f"Formal={v['scores_0_100']['stateful_formal_calculus']:.1f}  "
        f"Prose={v['scores_0_100']['natural_prose']:.1f}  "
        f"Cipher={v['scores_0_100']['homophonic_cipher']:.1f}   (0–100 empirical fit)",
        fill=(140, 235, 195), font=f_sub,
    )

    # Panel A: 6-Axis Grouped Horizontal Bar Scorecard
    d.rectangle([30, 102, 1080, 620], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 114), "A. Head-to-Head Empirical Axis Scorecard (0.0 – 1.0)", fill=(120, 215, 255), font=f_sec)
    # Legend
    for lx, lbl, col in [
        (56, "Stateful Formal Calculus", (90, 225, 190)),
        (310, "Natural Prose", (255, 185, 95)),
        (485, "Homophonic Cipher", (145, 165, 255)),
    ]:
        d.rectangle([lx, 148, lx + 16, 162], fill=col)
        d.text((lx + 22, 147), lbl, fill=(215, 225, 240), font=f_sm)

    ya = 186
    for ax in v["axes"]:
        d.text((48, ya), f"{ax['axis']}  [{ax['metric_summary']}]", fill=(230, 238, 250), font=f_txt)
        for idx, (hk, col) in enumerate([
            ("stateful_formal_calculus", (90, 225, 190)),
            ("natural_prose", (255, 185, 95)),
            ("homophonic_cipher", (145, 165, 255)),
        ]):
            val = ax[hk]
            bw = int(val * 860)
            ybar = ya + 21 + idx * 14
            d.rectangle([48, ybar, 48 + max(3, bw), ybar + 10], fill=col)
            d.text((54 + max(3, bw), ybar - 2), f"{val:.2f}", fill=col, font=f_sm)
        ya += 70

    # Panel B: Overall Weighted Score Bar
    d.rectangle([1100, 102, 1770, 620], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((1118, 114), "B. Weighted Composite Score & Relative Weight", fill=(120, 215, 255), font=f_sec)
    sc = v["scores_0_100"]
    pw = v["normalized_weights"]
    yb = 185
    for hk, lbl, col in [
        ("stateful_formal_calculus", "Formal Calculus / TRS", (90, 225, 190)),
        ("natural_prose", "Natural Prose", (255, 185, 95)),
        ("homophonic_cipher", "Homophonic Cipher", (145, 165, 255)),
    ]:
        d.text((1125, yb), f"{lbl}:  {sc[hk]:.1f}/100  (rel {pw[hk]*100:.1f}%)", fill=(235, 242, 255), font=f_txt)
        bw = int((sc[hk] / 100.0) * 580)
        d.rectangle([1125, yb + 26, 1125 + 580, yb + 62], fill=(32, 40, 58), outline=(65, 82, 112))
        d.rectangle([1125, yb + 26, 1125 + max(4, bw), yb + 62], fill=col)
        yb += 105
    # Interpretation wrap
    interp = v["interpretation"]
    d.text((1125, 515), "Summary:", fill=(140, 200, 245), font=f_txt)
    words = interp.split()
    line_buf = ""
    yi = 538
    for w in words:
        if len(line_buf) + len(w) + 1 > 68:
            d.text((1125, yi), line_buf, fill=(195, 210, 232), font=f_sm)
            yi += 16
            line_buf = w
        else:
            line_buf = (line_buf + " " + w).strip()
    if line_buf:
        d.text((1125, yi), line_buf, fill=(195, 210, 232), font=f_sm)

    # Panel C: Modular / Quantitative Progression Calculus (-log10 q_BH)
    d.rectangle([30, 642, 1080, 1090], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    d.text((48, 654), f"C. Modular & Progression Calculus (Top 12 of {mod['fdr_summary']['n_tests']} Laws, 5,000 Shuffles)", fill=(120, 215, 255), font=f_sec)
    d.text((48, 690), f"{'FEATURE':<17s} {'LAW':<25s} {'PARAM':<14s} {'OBS':>8s} {'Z':>7s} {'q_BH':>11s}", fill=(140, 195, 245), font=f_txt)
    yc = 716
    for t in mod["tests"][:12]:
        col = (90, 235, 185) if t["significant_fdr"] else ((255, 205, 110) if t["significant_005"] else (175, 190, 215))
        line = f"{t['feature']:<17s} {t['law']:<25s} {t['param']:<14s} {t['observed']:>8.4f} {t['z_score']:>+7.2f} {t['q_bh']:>11.3e}"
        d.text((48, yc), line, fill=col, font=f_txt)
        yc += 28

    # Panel D: Diagram-to-Text Homomorphism Scatter
    d.rectangle([1100, 642, 1770, 1090], fill=(20, 26, 40), outline=(52, 66, 94), width=2)
    comb = homo["sections"]["combined"]
    cm = comb["mantel_spatial_vs_text"]
    cro = comb["reading_order_y_vs_text"]
    d.text((1118, 654), "D. Diagram-to-Text Homomorphism (Jars & Conduits)", fill=(120, 215, 255), font=f_sec)
    d.text((1118, 684), f"Mantel rho={cm['spearman_rho']:+.3f} (p={cm['p_value']:.4g}, q={cm['q_bh']:.4g}, n={cm['n_pairs']} pairs)  |  RO rho={cro['spearman_rho']:+.3f}", fill=(185, 205, 235), font=f_sm)
    px0, py0, pw_box, ph_box = 1155, 720, 565, 315
    d.rectangle([px0, py0, px0 + pw_box, py0 + ph_box], fill=(14, 18, 28), outline=(72, 92, 125))
    pts = comb.get("scatter_sample", [])
    if pts:
        sx_max = max(0.05, max(p[0] for p in pts))
        sy_max = max(0.05, max(p[1] for p in pts))
        for xs, ys, sid in pts:
            is_jar = 163 <= _scan_num(sid) <= 183
            col = (95, 225, 190) if is_jar else (255, 180, 95)
            xx = px0 + 10 + int((xs / sx_max) * (pw_box - 20))
            yy = py0 + ph_box - 10 - int((ys / sy_max) * (ph_box - 20))
            d.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=col)
    else:
        d.text((px0 + 160, py0 + 145), "No matched label pairs found", fill=(180, 190, 210), font=f_txt)
    d.text((px0, py0 + ph_box + 8), "X: Spatial Dist  |  Y: Text Token Dist  (Green=Jars, Amber=Conduits)", fill=(155, 175, 205), font=f_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


# ---------------------------------------------------------------------------
# Pipeline Orchestration
# ---------------------------------------------------------------------------

def _flatten_corpus(corpus: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Dict[str, Any]], str]:
    """Extract normalized word records and line records from v3 or v4 corpus JSON."""
    pages = corpus.get("pages", {})
    version = str(corpus.get("version", "unknown"))
    word_records: List[Dict[str, Any]] = []
    line_records: List[Dict[str, Any]] = []
    tall_hint: Set[str] = set()
    # We'll populate prev_tall_slot after deriving glyph roles (caller updates it)
    for sid in sorted(pages.keys()):
        pg = pages[sid]
        genre = str(pg.get("genre", "unknown"))
        for ln in pg.get("lines", []):
            ctx = str(ln.get("context", "paragraph"))
            raw_words = ln.get("words", [])
            w_texts = [w["text"] if isinstance(w, dict) else str(w) for w in raw_words]
            w_texts = [t for t in w_texts if t]
            if not w_texts:
                continue
            line_records.append({
                "scan_id": sid,
                "genre": genre,
                "context": ctx,
                "line_idx": ln.get("line_idx", 0),
                "words": w_texts,
            })
            m = len(w_texts)
            for idx, wt in enumerate(w_texts):
                if m == 1:
                    pos_c = "solo"
                elif idx == 0:
                    pos_c = "line_initial"
                elif idx == m - 1:
                    pos_c = "line_final"
                else:
                    pos_c = "line_medial"
                word_records.append({
                    "scan_id": sid,
                    "genre": genre,
                    "context": ctx,
                    "pos_class": pos_c,
                    "line_idx": ln.get("line_idx", 0),
                    "pos_in_line": idx,
                    "line_len": m,
                    "text": wt,
                    "prev_tall_slot": "BOS",
                })
    return word_records, line_records, pages, version


def _load_dedrifted_lines(path: Path) -> List[Dict[str, Any]]:
    """Flexibly parse data/v4/dedrifted_stream.json regardless of exact line-transducer schema."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    lines: List[Dict[str, Any]] = []
    if isinstance(d, dict) and isinstance(d.get("pages"), dict):
        for sid in sorted(d["pages"].keys()):
            pg = d["pages"][sid]
            for ln in pg.get("lines", []):
                ws = []
                raw_items = ln.get("tokens") or ln.get("words") or []
                for w in raw_items:
                    if isinstance(w, dict):
                        txt = w.get("core") or w.get("core_text") or w.get("dedrifted") or w.get("stripped") or w.get("surface") or w.get("text", "")
                    else:
                        txt = str(w)
                    if txt:
                        ws.append(txt)
                if len(ws) >= 2:
                    lines.append({"scan_id": sid, "line_idx": ln.get("line_idx", 0), "words": ws})
    elif isinstance(d, dict) and isinstance(d.get("lines"), list):
        for idx, ln in enumerate(d["lines"]):
            ws = ln.get("core_words") or ln.get("dedrifted_words") or ln.get("words") or []
            ws = [w["core_text"] if isinstance(w, dict) and "core_text" in w else (w["text"] if isinstance(w, dict) else str(w)) for w in ws]
            ws = [t for t in ws if t]
            if len(ws) >= 2:
                lines.append({"scan_id": str(ln.get("scan_id", "S000")), "line_idx": ln.get("line_idx", idx), "words": ws})
    return lines


def _resolve_inputs(prefer_v4: bool = True) -> Dict[str, Optional[Path]]:
    corpus_v4 = V4_DIR / "corpus_v4.json"
    labels_v4 = V4_DIR / "labels_v4.json"
    catalog_v4 = V4_DIR / "glyph_catalog_v4.json"
    dedrifted = V4_DIR / "dedrifted_stream.json"
    transducer = V4_DIR / "transducer_models.json"
    return {
        "corpus": corpus_v4 if (prefer_v4 and corpus_v4.exists()) else (V3_DIR / "corpus_v3.json"),
        "labels": labels_v4 if (prefer_v4 and labels_v4.exists()) else (V3_DIR / "labels_v3.json"),
        "catalog": catalog_v4 if (prefer_v4 and catalog_v4.exists()) else (V3_DIR / "glyph_catalog.json"),
        "semantics": V3_DIR / "grounded_semantics_v3.json",
        "dedrifted": dedrifted if dedrifted.exists() else None,
        "transducer": transducer if transducer.exists() else None,
    }


def run_analysis(
    n_perm: int = DEFAULT_N_PERM,
    seed: int = DEFAULT_SEED,
    fdr_alpha: float = DEFAULT_FDR_ALPHA,
    prefer_v4: bool = True,
    out_json: Path = V4_DIR / "formal_logic.json",
    plates_dir: Path = V4_PLATES_DIR,
    render_plates: bool = True,
) -> Dict[str, Any]:
    t0 = time.time()
    paths = _resolve_inputs(prefer_v4=prefer_v4)

    with open(paths["corpus"], encoding="utf-8") as f:
        corpus = json.load(f)
    with open(paths["labels"], encoding="utf-8") as f:
        labels_obj = json.load(f)
    glyph_catalog = json.loads(paths["catalog"].read_text(encoding="utf-8")) if paths["catalog"] and paths["catalog"].exists() else None
    grounded_sem = json.loads(paths["semantics"].read_text(encoding="utf-8")) if paths["semantics"] and paths["semantics"].exists() else None
    transducer_info = json.loads(paths["transducer"].read_text(encoding="utf-8")) if paths["transducer"] else None

    word_records, line_records, pages_dict, corpus_version = _flatten_corpus(corpus)
    all_words = [r["text"] for r in word_records]
    glyph_roles = derive_glyph_roles(glyph_catalog, grounded_sem, all_words)
    tall_set = set(glyph_roles["tall_symbols"])

    # Populate external prev_tall_slot (strictly from the PREVIOUS word in the same line)
    prev_tall = "BOS"
    prev_key = None
    for rec in word_records:
        lk = (rec["scan_id"], rec["line_idx"])
        if lk != prev_key:
            prev_tall = "BOS"
            prev_key = lk
        rec["prev_tall_slot"] = prev_tall
        t_slot = decompose_word_4d(rec["text"], tall_set)[1]
        prev_tall = t_slot

    labels_list = labels_obj.get("labels", []) if isinstance(labels_obj, dict) else labels_obj

    print(f"[formal_logic] Running on {paths['corpus'].name} (version={corpus_version}, words={len(word_records):,}, lines={len(line_records):,}, n_perm={n_perm})...")
    tensor_res = analyze_coordinate_tensor(word_records, glyph_roles, n_perm=n_perm, seed=seed, fdr_alpha=fdr_alpha)
    print(f"[formal_logic] Tensor done ({time.time()-t0:.1f}s): excl={tensor_res['boolean_exclusions']['n_verified_axioms']}, raw_excl={tensor_res['disjoint_raw_position_control']['n_verified_axioms']}")

    trs_res = analyze_term_rewriting(line_records, sigma_size=max(1, len(glyph_roles["alphabet"])), n_perm=n_perm, seed=seed + 1)
    print(f"[formal_logic] TRS done ({time.time()-t0:.1f}s): mut_cov={trs_res['coverage_mutations_basis_pct']:.1f}%, dMDL={trs_res['mdl_comparison'].get('trs_minus_bigram_total_mdl_bits', 0):+.1f}")

    # Optional de-drifted stream TRS
    dedrifted_trs = None
    if paths["dedrifted"] is not None:
        dd_lines = _load_dedrifted_lines(paths["dedrifted"])
        if dd_lines:
            dedrifted_trs = analyze_term_rewriting(dd_lines, sigma_size=max(1, len(glyph_roles["alphabet"])), n_perm=min(n_perm, 2000), seed=seed + 4)

    mod_res = analyze_modular_progression(line_records, glyph_roles, n_perm=n_perm, seed=seed + 2, fdr_alpha=fdr_alpha)
    print(f"[formal_logic] Modular done ({time.time()-t0:.1f}s): sig_001={mod_res['fdr_summary']['n_sig_fdr_001']}/{mod_res['fdr_summary']['n_tests']}")

    homo_res = analyze_diagram_homomorphism(pages_dict, labels_list, n_perm=n_perm, seed=seed + 3, fdr_alpha=fdr_alpha)
    print(f"[formal_logic] Homomorphism done ({time.time()-t0:.1f}s): mantel_rho={homo_res['sections']['combined']['mantel_spatial_vs_text']['spearman_rho']:+.3f}")

    verdict = compute_formal_system_verdict(tensor_res, trs_res, mod_res, homo_res, word_records, transducer_info=transducer_info)

    # Collect exact FDR families for independent audit (max_diff <= 1e-6)
    fdr_families: Dict[str, Dict[str, Any]] = {}
    for src in (tensor_res, mod_res, homo_res):
        for fam_name, (pv, qv) in src.pop("_fdr", {}).items():
            fdr_families[fam_name] = {
                "n_tests": len(pv),
                "n_sig_005": sum(1 for q in qv if q < 0.05),
                "n_sig_001": sum(1 for q in qv if q < 0.001),
                "p_values": pv,
                "q_values": qv,
            }

    plates_out = {}
    results: Dict[str, Any] = {
        "metadata": {
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "method": "phase4_formal_logic_v1",
            "strict_quarantine": True,
            "zero_hardcoded_alphabets": True,
            "corpus_version": corpus_version,
            "corpus_path": str(paths["corpus"].relative_to(REPO_ROOT)),
            "labels_path": str(paths["labels"].relative_to(REPO_ROOT)),
            "catalog_path": str(paths["catalog"].relative_to(REPO_ROOT)) if paths["catalog"] else None,
            "has_dedrifted_stream": paths["dedrifted"] is not None,
            "has_transducer_models": paths["transducer"] is not None,
            "n_perm": n_perm,
            "seed": seed,
            "fdr_alpha": fdr_alpha,
            "total_pages": len(pages_dict),
            "total_lines": len(line_records),
            "total_words": len(word_records),
            "total_labels": len(labels_list),
            "slot_definition": {
                "slots": ["Onset_Slot", "Tall_Core_Slot", "Medial_Nucleus_Slot", "Terminal_Slot"],
                "tall_symbols": glyph_roles["tall_symbols"],
                "vowel_symbols": glyph_roles["vowel_symbols"],
                "opener_symbols": glyph_roles["opener_symbols"],
                "alphabet_size": len(glyph_roles["alphabet"]),
                "rule": (
                    "Disjoint index partition: Tall_Core_Slot = first catalog tall/gallows/opener/bench glyph; "
                    "Onset_Slot = word[0] if strictly before Tall_Core (or if no tall glyph and len>=2); "
                    "Terminal_Slot = word[-1] if strictly after Onset & Tall_Core; "
                    "Medial_Nucleus_Slot = run-collapsed remaining interior characters."
                ),
            },
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "coordinate_tensor": tensor_res,
        "term_rewriting": trs_res,
        "dedrifted_stream_trs": dedrifted_trs,
        "modular_progression": mod_res,
        "diagram_homomorphism": homo_res,
        "formal_system_verdict": verdict,
        "fdr_families": fdr_families,
        "plates": plates_out,
    }

    if render_plates:
        plates_dir = Path(plates_dir)
        p1 = plates_dir / PLATE_FILES["boolean_lattice_axioms"]
        p2 = plates_dir / PLATE_FILES["term_rewriting_traces"]
        p3 = plates_dir / PLATE_FILES["formal_vs_prose_verdict"]
        render_boolean_lattice_plate(results, p1)
        render_term_rewriting_plate(results, p2)
        render_verdict_plate(results, p3)
        for k, fp in zip(("boolean_lattice_axioms", "term_rewriting_traces", "formal_vs_prose_verdict"), (p1, p2, p3)):
            plates_out[k] = str(fp.relative_to(REPO_ROOT)) if fp.is_relative_to(REPO_ROOT) else str(fp)

    results["metadata"]["elapsed_sec"] = round(time.time() - t0, 2)
    atomic_write_json(out_json, results)
    print(f"[formal_logic] Saved {out_json} in {results['metadata']['elapsed_sec']}s | Verdict: {verdict['verdict_label']}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 4 Formal Logic, TRS & Diagram Homomorphism Analysis")
    parser.add_argument("--n-perm", type=int, default=DEFAULT_N_PERM)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--fdr-alpha", type=float, default=DEFAULT_FDR_ALPHA)
    parser.add_argument("--prefer-v3", action="store_true", help="Prototype on data/v3/ even if v4 exists")
    parser.add_argument("--no-plates", action="store_true")
    parser.add_argument("--out", type=Path, default=V4_DIR / "formal_logic.json")
    args = parser.parse_args()
    run_analysis(
        n_perm=args.n_perm,
        seed=args.seed,
        fdr_alpha=args.fdr_alpha,
        prefer_v4=not args.prefer_v3,
        out_json=args.out,
        render_plates=not args.no_plates,
    )


if __name__ == "__main__":
    main()
