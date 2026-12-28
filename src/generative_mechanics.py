"""Empirical generative mechanics analyses for unknown symbolic artifacts.

Implements four unsupervised, domain-neutral structural diagnostics:
1. Positional Slot Automaton (intra-token entropy & compact PFSA reconstruction)
2. Local Edit-Mutation Cascades (sequential & vertical Levenshtein vs page permutations)
3. Line-As-Functional-Packet Test (line-boundary mutual information vs wrap-around null)
4. Cross-Page Regime & Dialect Phase Map (JSD matrix, SVD spectral embedding, graph communities)

Also provides visual proof-plate rendering using Pillow/NumPy only.
"""

from __future__ import annotations

import json
import math
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import networkx as nx
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import linalg, stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist, squareform

EPS = 1e-12


def write_json_atomic(path: Path | str, payload: Any) -> None:
    """Write JSON atomically via a temporary sibling file and os.replace()."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_suffix(target.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, target)


def shannon_entropy(counts: Sequence[float] | np.ndarray, base: float = 2.0) -> float:
    """Shannon entropy of a non-negative count vector."""
    arr = np.asarray(counts, dtype=np.float64)
    total = arr.sum()
    if total <= 0.0:
        return 0.0
    p = arr[arr > 0.0] / total
    if base == 2.0:
        return float(-np.sum(p * np.log2(p)))
    return float(-np.sum(p * np.log(p)) / math.log(base))


def kl_divergence(p: np.ndarray, q: np.ndarray, smooth: float = 1e-9) -> float:
    """KL divergence D_KL(P || Q) in bits with tiny additive smoothing."""
    p_arr = np.asarray(p, dtype=np.float64)
    q_arr = np.asarray(q, dtype=np.float64)
    p_sum = p_arr.sum()
    q_sum = q_arr.sum()
    if p_sum <= 0.0 or q_sum <= 0.0:
        return 0.0
    p_prob = p_arr / p_sum
    q_prob = (q_arr + smooth) / (q_sum + smooth * q_arr.size)
    mask = p_prob > 0.0
    return float(np.sum(p_prob[mask] * np.log2(p_prob[mask] / q_prob[mask])))


def js_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """Symmetric Jensen-Shannon divergence in bits (bounded in [0, 1])."""
    p_arr = np.asarray(p, dtype=np.float64)
    q_arr = np.asarray(q, dtype=np.float64)
    p_sum = p_arr.sum()
    q_sum = q_arr.sum()
    if p_sum <= 0.0 and q_sum <= 0.0:
        return 0.0
    p_n = p_arr / p_sum if p_sum > 0.0 else np.zeros_like(p_arr)
    q_n = q_arr / q_sum if q_sum > 0.0 else np.zeros_like(q_arr)
    m = 0.5 * (p_n + q_n)
    mp = p_n > 0.0
    mq = q_n > 0.0
    d_pm = float(np.sum(p_n[mp] * np.log2(p_n[mp] / m[mp])))
    d_qm = float(np.sum(q_n[mq] * np.log2(q_n[mq] / m[mq])))
    val = 0.5 * (d_pm + d_qm)
    return float(min(1.0, max(0.0, val)))


def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Benjamini-Hochberg FDR adjustment returning q-values aligned to input order."""
    m = len(p_values)
    if m == 0:
        return []
    p_arr = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(p_arr)
    ranked = p_arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    q_ranked = ranked * (m / ranks)
    # Enforce monotonicity from largest to smallest rank
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    q_out = np.empty(m, dtype=np.float64)
    q_out[order] = q_ranked
    return [float(x) for x in q_out]


def levenshtein_distance(a: Sequence[Any], b: Sequence[Any]) -> int:
    """Exact Levenshtein edit distance between two symbol sequences."""
    n = len(a)
    m = len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    if a == b:
        return 0
    if n < m:
        a, b = b, a
        n, m = m, n
    prev = list(range(m + 1))
    curr = [0] * (m + 1)
    for i in range(1, n + 1):
        ai = a[i - 1]
        curr[0] = i
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            ins = curr[j - 1] + 1
            dele = prev[j] + 1
            sub = prev[j - 1] + cost
            if ins <= dele and ins <= sub:
                curr[j] = ins
            elif dele <= sub:
                curr[j] = dele
            else:
                curr[j] = sub
        prev, curr = curr, prev
    return prev[m]


def pairwise_levenshtein_matrix(sequences: Sequence[Tuple[int, ...]]) -> np.ndarray:
    """Precompute symmetric Levenshtein distance matrix for unique sequences."""
    k = len(sequences)
    mat = np.zeros((k, k), dtype=np.int16)
    for i in range(k):
        si = sequences[i]
        for j in range(i + 1, k):
            d = levenshtein_distance(si, sequences[j])
            mat[i, j] = d
            mat[j, i] = d
    return mat


def mutual_information_from_pairs(xs: Sequence[Any], ys: Sequence[Any]) -> Tuple[float, float, float]:
    """Compute MI(X; Y), H(X), H(Y) in bits from paired categorical observations."""
    n = len(xs)
    if n == 0 or len(ys) != n:
        return 0.0, 0.0, 0.0
    cx = Counter(xs)
    cy = Counter(ys)
    cxy = Counter(zip(xs, ys))
    hx = shannon_entropy(list(cx.values()))
    hy = shannon_entropy(list(cy.values()))
    hxy = shannon_entropy(list(cxy.values()))
    mi = max(0.0, hx + hy - hxy)
    return float(mi), float(hx), float(hy)


def normalized_mutual_information(labels_a: Sequence[Any], labels_b: Sequence[Any]) -> float:
    """Normalized mutual information (symmetric uncertainty) in [0, 1]."""
    mi, ha, hb = mutual_information_from_pairs(labels_a, labels_b)
    denom = 0.5 * (ha + hb)
    if denom <= EPS:
        return 0.0
    return float(min(1.0, max(0.0, mi / denom)))


def adjusted_rand_index(labels_a: Sequence[Any], labels_b: Sequence[Any]) -> float:
    """Hubert-Arabie Adjusted Rand Index without sklearn."""
    n = len(labels_a)
    if n < 2 or len(labels_b) != n:
        return 0.0
    a_vals = {v: i for i, v in enumerate(sorted(set(labels_a), key=str))}
    b_vals = {v: i for i, v in enumerate(sorted(set(labels_b), key=str))}
    cont = np.zeros((len(a_vals), len(b_vals)), dtype=np.int64)
    for la, lb in zip(labels_a, labels_b):
        cont[a_vals[la], b_vals[lb]] += 1

    def comb2(x: np.ndarray | int) -> np.ndarray | float:
        return x * (x - 1) / 2.0

    sum_comb_c = float(np.sum(comb2(cont)))
    sum_comb_a = float(np.sum(comb2(cont.sum(axis=1))))
    sum_comb_b = float(np.sum(comb2(cont.sum(axis=0))))
    total_comb = float(comb2(n))
    if total_comb <= 0.0:
        return 0.0
    expected = (sum_comb_a * sum_comb_b) / total_comb
    max_idx = 0.5 * (sum_comb_a + sum_comb_b)
    denom = max_idx - expected
    if abs(denom) <= EPS:
        return 1.0 if abs(sum_comb_c - expected) <= EPS else 0.0
    return float((sum_comb_c - expected) / denom)


def extract_token_radicals(tok: Dict[str, Any]) -> List[str]:
    """Return radical ID list for a token dict."""
    rads = tok.get("radicals")
    if rads:
        return [str(r) for r in rads]
    tstr = tok.get("token_str", "")
    if tstr:
        return [p for p in str(tstr).split("-") if p]
    return []


def collect_ordered_lines(tokens: Sequence[Dict[str, Any]]) -> Dict[int, List[Dict[str, Any]]]:
    """Group non-label linear tokens by line_idx, sorted by pos_in_line (then bbox x)."""
    lines: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for tok in tokens:
        ctx = tok.get("context", "line_body")
        if ctx in ("micro_label", "ring_polar"):
            continue
        li = tok.get("line_idx")
        if li is None:
            continue
        lines[int(li)].append(tok)
    ordered: Dict[int, List[Dict[str, Any]]] = {}
    for li in sorted(lines.keys()):
        items = lines[li]
        items.sort(
            key=lambda t: (
                int(t.get("pos_in_line", 0)) if t.get("pos_in_line") is not None else 0,
                float(t["bbox"][0]) if t.get("bbox") and len(t["bbox"]) >= 1 else 0.0,
            )
        )
        ordered[li] = items
    return ordered


def compute_basic_entropy_stats(all_tokens: Sequence[Sequence[str]]) -> Dict[str, float]:
    """Compute unigram H1, conditional bigram H2, TTR, and Zipf tail slope."""
    unigrams: Counter[str] = Counter()
    bigrams: Counter[Tuple[str, str]] = Counter()
    types: Counter[Tuple[str, ...]] = Counter()
    lengths: List[int] = []

    for rads in all_tokens:
        if not rads:
            continue
        lengths.append(len(rads))
        types[tuple(rads)] += 1
        for r in rads:
            unigrams[r] += 1
        padded = ["<BOS>"] + list(rads) + ["<EOS>"]
        for a, b in zip(padded[:-1], padded[1:]):
            bigrams[(a, b)] += 1

    h1 = shannon_entropy(list(unigrams.values()))
    # Conditional entropy H(r_i+1 | r_i) over internal+boundary transitions
    first_counts: Counter[str] = Counter()
    for (a, _), c in bigrams.items():
        first_counts[a] += c
    total_bg = sum(bigrams.values())
    if total_bg > 0:
        h_joint = shannon_entropy(list(bigrams.values()))
        h_first = shannon_entropy(list(first_counts.values()))
        h2 = max(0.0, h_joint - h_first)
    else:
        h2 = 0.0

    # Also internal-only bigram conditional entropy (excluding BOS/EOS)
    int_bg: Counter[Tuple[str, str]] = Counter()
    int_first: Counter[str] = Counter()
    for rads in all_tokens:
        for a, b in zip(rads[:-1], rads[1:]):
            int_bg[(a, b)] += 1
            int_first[a] += 1
    if sum(int_bg.values()) > 0:
        h2_internal = max(
            0.0,
            shannon_entropy(list(int_bg.values())) - shannon_entropy(list(int_first.values())),
        )
    else:
        h2_internal = 0.0

    n_tokens = len(lengths)
    n_types = len(types)
    ttr = (n_types / n_tokens) if n_tokens > 0 else 0.0
    # Normalized type-token richness invariant to sample size: log(types) / log(tokens)
    herdan_c = (math.log(n_types) / math.log(n_tokens)) if n_tokens > 1 and n_types > 0 else 0.0

    # Zipf slope over token type frequencies (top 500 ranks max for stability)
    freqs = sorted(types.values(), reverse=True)
    if len(freqs) >= 5:
        k_top = min(len(freqs), 500)
        x = np.log10(np.arange(1, k_top + 1, dtype=np.float64))
        y = np.log10(np.asarray(freqs[:k_top], dtype=np.float64))
        slope, _, r_val, _, _ = stats.linregress(x, y)
        zipf_slope = float(-slope)
        zipf_r2 = float(r_val * r_val)
    else:
        zipf_slope = 0.0
        zipf_r2 = 0.0

    return {
        "n_tokens": n_tokens,
        "n_types": n_types,
        "n_radicals": len(unigrams),
        "mean_token_len": float(np.mean(lengths)) if lengths else 0.0,
        "std_token_len": float(np.std(lengths)) if lengths else 0.0,
        "h1_unigram_entropy": float(h1),
        "h2_cond_entropy": float(h2),
        "h2_internal_cond_entropy": float(h2_internal),
        "h2_over_h1": float(h2_internal / h1) if h1 > EPS else 0.0,
        "ttr": float(ttr),
        "herdan_c": float(herdan_c),
        "zipf_slope": zipf_slope,
        "zipf_r2": zipf_r2,
    }


def _slot_label_for_pos(pos: int, length: int) -> str:
    if length == 1:
        return "singleton"
    if pos == 0:
        return "initial"
    if pos == length - 1:
        return "final"
    if pos == 1:
        return "medial_1"
    if pos == 2:
        return "medial_2"
    return "medial_3plus"


def analyze_positional_slot_automaton(
    tokens_by_scan: Dict[str, List[Dict[str, Any]]],
    num_slot_states: int = 5,
    top_edge_mass: float = 0.90,
) -> Dict[str, Any]:
    """Reconstruct positional slot entropy profiles and a compact PFSA / DFA."""
    all_rad_seqs: List[List[str]] = []
    rad_set: set[str] = set()
    slot_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    ctx_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    ctx_slot_counts: Dict[str, Dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))

    # For free-order baseline: exact same radical multiset, uniform over order
    rad_bigram_counts: Counter[Tuple[str, str]] = Counter()
    rad_first_counts: Counter[str] = Counter()
    rad_last_counts: Counter[str] = Counter()
    rad_mid_counts: Counter[str] = Counter()

    for scan_id in sorted(tokens_by_scan.keys()):
        for tok in tokens_by_scan[scan_id]:
            rads = extract_token_radicals(tok)
            if not rads:
                continue
            all_rad_seqs.append(rads)
            rad_set.update(rads)
            ctx = str(tok.get("context", "line_body"))
            L = len(rads)
            for i, r in enumerate(rads):
                sl = _slot_label_for_pos(i, L)
                slot_counts[sl][r] += 1
                ctx_counts[ctx][r] += 1
                ctx_slot_counts[ctx][sl][r] += 1
                if L >= 2:
                    if i == 0:
                        rad_first_counts[r] += 1
                    elif i == L - 1:
                        rad_last_counts[r] += 1
                    else:
                        rad_mid_counts[r] += 1
            padded = ["<BOS>"] + rads + ["<EOS>"]
            for a, b in zip(padded[:-1], padded[1:]):
                rad_bigram_counts[(a, b)] += 1

    rad_vocab = sorted(rad_set)
    rad_to_idx = {r: i for i, r in enumerate(rad_vocab)}
    V = len(rad_vocab)

    basic_stats = compute_basic_entropy_stats(all_rad_seqs)

    # Marginal slot distribution over ordered canonical slots
    canonical_slots = ["initial", "medial_1", "medial_2", "medial_3plus", "final", "singleton"]
    slot_entropies: Dict[str, Dict[str, Any]] = {}
    h1_global = basic_stats["h1_unigram_entropy"]
    max_h = math.log2(V) if V > 1 else 1.0

    # Compute slot-vs-free-order KL divergence across [initial, medial, final]
    slot_3_mat = np.zeros((3, V), dtype=np.float64)
    for r, idx in rad_to_idx.items():
        slot_3_mat[0, idx] = rad_first_counts[r]
        slot_3_mat[1, idx] = rad_mid_counts[r]
        slot_3_mat[2, idx] = rad_last_counts[r]

    unigram_3 = slot_3_mat.sum(axis=0)
    total_3 = slot_3_mat.sum()
    slot_kls: Dict[str, float] = {}
    weighted_slot_kl = 0.0
    slot_3_names = ["initial", "medial", "final"]
    for s_idx, s_name in enumerate(slot_3_names):
        row = slot_3_mat[s_idx]
        rs = row.sum()
        if rs > 0 and total_3 > 0:
            kl_s = kl_divergence(row, unigram_3)
            slot_kls[s_name] = kl_s
            weighted_slot_kl += (rs / total_3) * kl_s
        else:
            slot_kls[s_name] = 0.0

    # Detailed slot entropy summary
    for sl in canonical_slots:
        cnt = slot_counts.get(sl, Counter())
        n_obs = sum(cnt.values())
        h = shannon_entropy(list(cnt.values()))
        top5 = [{"radical": r, "count": int(c), "prob": float(c / n_obs)} for r, c in cnt.most_common(5)] if n_obs > 0 else []
        slot_entropies[sl] = {
            "count": int(n_obs),
            "unique_radicals": len(cnt),
            "entropy_bits": float(h),
            "normalized_entropy": float(h / max_h) if max_h > EPS else 0.0,
            "entropy_drop_vs_global": float(h1_global - h) if n_obs > 0 else 0.0,
            "kl_vs_free_order": float(kl_divergence(np.array([cnt.get(r, 0) for r in rad_vocab]), unigram_3)) if n_obs > 0 and total_3 > 0 else 0.0,
            "top_radicals": top5,
        }

    # Context-level entropies
    context_entropies: Dict[str, Dict[str, Any]] = {}
    for ctx in sorted(ctx_counts.keys()):
        cnt = ctx_counts[ctx]
        n_obs = sum(cnt.values())
        h = shannon_entropy(list(cnt.values()))
        context_entropies[ctx] = {
            "count": int(n_obs),
            "unique_radicals": len(cnt),
            "entropy_bits": float(h),
            "normalized_entropy": float(h / max_h) if max_h > EPS else 0.0,
            "top_radicals": [{"radical": r, "count": int(c)} for r, c in cnt.most_common(5)],
        }

    # Positional slot rigidity: KL between empirical bigrams (a->b) and reversed bigrams (b->a)
    dir_kl_num = 0.0
    dir_pairs = 0
    all_bg_pairs = list(rad_bigram_counts.items())
    fwd_vec = []
    rev_vec = []
    for (a, b), c in all_bg_pairs:
        if a in ("<BOS>", "<EOS>") or b in ("<BOS>", "<EOS>"):
            continue
        fwd_vec.append(float(c))
        rev_vec.append(float(rad_bigram_counts.get((b, a), 0)))
        dir_pairs += c
    if dir_pairs > 0:
        directional_asymmetry_kl = js_divergence(np.array(fwd_vec), np.array(rev_vec))
    else:
        directional_asymmetry_kl = 0.0

    # Cluster radicals into K compact positional slot states using (P(init|r), P(mid|r), P(final|r), left/right transition profile)
    eff_k = max(2, min(num_slot_states, V))
    if V >= 2:
        # Build positional profile vector per radical: [p_init, p_mid, p_final] + compressed transition ratios
        feat = np.zeros((V, 3), dtype=np.float64)
        for idx in range(V):
            col = slot_3_mat[:, idx]
            s = col.sum()
            if s > 0:
                feat[idx] = col / s
            else:
                feat[idx] = np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0])

        # Incorporate mean relative position within token
        rel_pos_sum = np.zeros(V, dtype=np.float64)
        rel_pos_cnt = np.zeros(V, dtype=np.float64)
        for rads in all_rad_seqs:
            L = len(rads)
            for i, r in enumerate(rads):
                idx = rad_to_idx[r]
                rel = 0.5 if L == 1 else i / (L - 1)
                rel_pos_sum[idx] += rel
                rel_pos_cnt[idx] += 1.0
        mean_rel = np.divide(rel_pos_sum, np.maximum(rel_pos_cnt, 1.0))[:, None]
        feat_full = np.hstack([feat, mean_rel])

        if V > eff_k:
            dists = pdist(feat_full, metric="euclidean")
            if np.allclose(dists, 0.0):
                labels = np.array([(i % eff_k) + 1 for i in range(V)], dtype=int)
            else:
                Z = linkage(dists, method="ward")
                labels = fcluster(Z, t=eff_k, criterion="maxclust")
        else:
            labels = np.arange(1, V + 1, dtype=int)

        # Sort cluster IDs by mean relative token position so S0 is earliest, S_{K-1} is latest
        unique_lbls = sorted(set(int(x) for x in labels))
        lbl_order = sorted(
            unique_lbls,
            key=lambda lb: float(np.mean(mean_rel[labels == lb, 0])),
        )
        remap = {old: new_i for new_i, old in enumerate(lbl_order)}
        rad_to_state = {rad_vocab[i]: f"S{remap[int(labels[i])]}" for i in range(V)}
        state_ids = [f"S{i}" for i in range(len(lbl_order))]
    else:
        rad_to_state = {r: "S0" for r in rad_vocab}
        state_ids = ["S0"]

    # Build compact PFSA transitions across states
    trans_counts: Counter[Tuple[str, str]] = Counter()
    state_out_counts: Counter[str] = Counter()
    state_members: Dict[str, List[str]] = defaultdict(list)
    state_rel_pos: Dict[str, List[float]] = defaultdict(list)
    state_emissions: Dict[str, Counter[str]] = defaultdict(Counter)

    for r, s in rad_to_state.items():
        state_members[s].append(r)

    for rads in all_rad_seqs:
        L = len(rads)
        states = ["START"] + [rad_to_state[r] for r in rads] + ["END"]
        for i, r in enumerate(rads):
            st = rad_to_state[r]
            state_emissions[st][r] += 1
            state_rel_pos[st].append(0.5 if L == 1 else i / (L - 1))
        for a, b in zip(states[:-1], states[1:]):
            trans_counts[(a, b)] += 1
            state_out_counts[a] += 1

    # Prune edges to minimal compact DFA covering `top_edge_mass` outgoing probability per state
    kept_edges: set[Tuple[str, str]] = set()
    all_edges_info: List[Dict[str, Any]] = []
    for src in ["START"] + state_ids:
        total_out = state_out_counts[src]
        if total_out == 0:
            continue
        outgoing = [(dst, c) for (a, dst), c in trans_counts.items() if a == src]
        outgoing.sort(key=lambda x: -x[1])
        cum = 0.0
        for dst, c in outgoing:
            prob = c / total_out
            is_kept = cum < top_edge_mass or prob >= 0.05
            if is_kept:
                kept_edges.add((src, dst))
            cum += prob
            all_edges_info.append({
                "src": src,
                "dst": dst,
                "count": int(c),
                "prob": float(prob),
                "kept_in_compact_dfa": bool(is_kept),
            })

    # Corpus coverage of compact DFA (fraction of tokens whose full state path uses kept edges)
    n_accepted = 0
    n_forward_monotonic = 0
    state_rank = {"START": -1, "END": len(state_ids)}
    for i, s in enumerate(state_ids):
        state_rank[s] = i

    top_templates: Counter[str] = Counter()
    for rads in all_rad_seqs:
        states = ["START"] + [rad_to_state[r] for r in rads] + ["END"]
        ok = all((a, b) in kept_edges for a, b in zip(states[:-1], states[1:]))
        if ok:
            n_accepted += 1
        # Monotonic non-decreasing state index test (rigid left-to-right slot template)
        ranks = [state_rank[s] for s in states]
        if all(r1 <= r2 for r1, r2 in zip(ranks[:-1], ranks[1:])):
            n_forward_monotonic += 1
        top_templates["->".join(states[1:-1])] += 1

    n_tok = len(all_rad_seqs)
    dfa_coverage = (n_accepted / n_tok) if n_tok > 0 else 0.0
    monotonic_slot_coverage = (n_forward_monotonic / n_tok) if n_tok > 0 else 0.0

    # Baseline: random-order coverage under the exact same kept edge set (200 shuffled draws of tokens)
    rng = np.random.default_rng(42)
    sample_idx = rng.choice(n_tok, size=min(n_tok, 2000), replace=False) if n_tok > 0 else np.array([], dtype=int)
    shuf_ok = 0
    shuf_mono = 0
    for idx in sample_idx:
        rads = list(all_rad_seqs[int(idx)])
        if len(rads) > 1:
            rng.shuffle(rads)
        states = ["START"] + [rad_to_state[r] for r in rads] + ["END"]
        if all((a, b) in kept_edges for a, b in zip(states[:-1], states[1:])):
            shuf_ok += 1
        ranks = [state_rank[s] for s in states]
        if all(r1 <= r2 for r1, r2 in zip(ranks[:-1], ranks[1:])):
            shuf_mono += 1
    free_order_dfa_coverage = (shuf_ok / len(sample_idx)) if len(sample_idx) > 0 else 0.0
    free_order_mono_coverage = (shuf_mono / len(sample_idx)) if len(sample_idx) > 0 else 0.0

    # Summarize state definitions
    states_info = []
    for s in state_ids:
        ems = state_emissions[s]
        tot_em = sum(ems.values())
        states_info.append({
            "state_id": s,
            "num_radicals": len(state_members[s]),
            "radicals": sorted(state_members[s]),
            "token_emissions": int(tot_em),
            "mean_rel_pos": float(np.mean(state_rel_pos[s])) if state_rel_pos[s] else 0.5,
            "std_rel_pos": float(np.std(state_rel_pos[s])) if state_rel_pos[s] else 0.0,
            "top_emissions": [{"radical": r, "count": int(c), "prob": float(c / tot_em)} for r, c in ems.most_common(6)] if tot_em > 0 else [],
        })

    # Transition matrix for kept/full graph
    full_node_order = ["START"] + state_ids + ["END"]
    n_nodes = len(full_node_order)
    node_idx = {n: i for i, n in enumerate(full_node_order)}
    trans_matrix = np.zeros((n_nodes, n_nodes), dtype=np.float64)
    for (a, b), c in trans_counts.items():
        if a in node_idx and b in node_idx and state_out_counts[a] > 0:
            trans_matrix[node_idx[a], node_idx[b]] = c / state_out_counts[a]

    # KL divergence of empirical token state-sequence transition dist vs shuffled-order transition dist
    emp_state_bg = Counter()
    shuf_state_bg = Counter()
    for rads in all_rad_seqs:
        st_seq = ["START"] + [rad_to_state[r] for r in rads] + ["END"]
        for a, b in zip(st_seq[:-1], st_seq[1:]):
            emp_state_bg[(a, b)] += 1
    for idx in sample_idx:
        rads = list(all_rad_seqs[int(idx)])
        if len(rads) > 1:
            rng.shuffle(rads)
        st_seq = ["START"] + [rad_to_state[r] for r in rads] + ["END"]
        for a, b in zip(st_seq[:-1], st_seq[1:]):
            shuf_state_bg[(a, b)] += 1
    all_st_keys = sorted(set(emp_state_bg.keys()) | set(shuf_state_bg.keys()))
    p_st = np.array([emp_state_bg[k] for k in all_st_keys], dtype=np.float64)
    q_st = np.array([shuf_state_bg[k] for k in all_st_keys], dtype=np.float64)
    dfa_transition_kl_vs_free = kl_divergence(p_st, q_st)

    # Positional mutual information I(slot_3; radical)
    pos_xs = []
    pos_ys = []
    for s_idx, s_name in enumerate(slot_3_names):
        for r_idx, r in enumerate(rad_vocab):
            cnt_val = int(slot_3_mat[s_idx, r_idx])
            if cnt_val > 0:
                pos_xs.extend([s_name] * cnt_val)
                pos_ys.extend([r] * cnt_val)
    if len(pos_xs) > 50000:
        # Exact calculation directly from contingency matrix
        mat = slot_3_mat
        tot = mat.sum()
        p_xy = mat / tot
        p_x = p_xy.sum(axis=1, keepdims=True)
        p_y = p_xy.sum(axis=0, keepdims=True)
        nz = p_xy > 0
        slot_mi = float(np.sum(p_xy[nz] * np.log2(p_xy[nz] / (p_x @ p_y)[nz])))
    else:
        slot_mi, _, _ = mutual_information_from_pairs(pos_xs, pos_ys)

    return {
        "basic_stats": basic_stats,
        "slot_entropies": slot_entropies,
        "context_entropies": context_entropies,
        "slot_kl_by_position": slot_kls,
        "slot_order_kl_weighted": float(weighted_slot_kl),
        "slot_mutual_info_bits": float(slot_mi),
        "directional_asymmetry_jsd": float(directional_asymmetry_kl),
        "dfa": {
            "num_states": len(state_ids),
            "states": states_info,
            "node_order": full_node_order,
            "transition_matrix": [[float(x) for x in row] for row in trans_matrix],
            "edges": all_edges_info,
            "num_kept_edges": len(kept_edges),
            "num_total_edges": len(all_edges_info),
            "top_edge_mass_threshold": float(top_edge_mass),
            "corpus_coverage": float(dfa_coverage),
            "free_order_coverage": float(free_order_dfa_coverage),
            "coverage_lift": float(dfa_coverage - free_order_dfa_coverage),
            "monotonic_slot_coverage": float(monotonic_slot_coverage),
            "free_order_monotonic_coverage": float(free_order_mono_coverage),
            "transition_kl_vs_free_order": float(dfa_transition_kl_vs_free),
            "radical_to_state": rad_to_state,
            "top_templates": [
                {"template": tpl, "count": int(c), "fraction": float(c / n_tok)}
                for tpl, c in top_templates.most_common(12)
            ] if n_tok > 0 else [],
        },
    }


def _vertical_pairs_for_lines(ordered_lines: Dict[int, List[Dict[str, Any]]]) -> List[Tuple[int, int, int]]:
    """Return index pairs (idx_upper, idx_lower, line_upper) aligned across adjacent lines."""
    line_keys = sorted(ordered_lines.keys())
    flat_offset: Dict[int, int] = {}
    cursor = 0
    for lk in line_keys:
        flat_offset[lk] = cursor
        cursor += len(ordered_lines[lk])

    pairs: List[Tuple[int, int, int]] = []
    for k_i in range(len(line_keys) - 1):
        l1 = line_keys[k_i]
        l2 = line_keys[k_i + 1]
        if l2 != l1 + 1:
            continue
        row1 = ordered_lines[l1]
        row2 = ordered_lines[l2]
        if not row1 or not row2:
            continue
        has_bbox = all(t.get("bbox") and len(t["bbox"]) >= 4 for t in row1) and all(
            t.get("bbox") and len(t["bbox"]) >= 4 for t in row2
        )
        off1 = flat_offset[l1]
        off2 = flat_offset[l2]
        if has_bbox:
            c1 = np.array([t["bbox"][0] + 0.5 * t["bbox"][2] for t in row1], dtype=np.float64)
            c2 = np.array([t["bbox"][0] + 0.5 * t["bbox"][2] for t in row2], dtype=np.float64)
            widths = [max(1.0, float(t["bbox"][2])) for t in row1 + row2]
            tol = 1.25 * float(np.median(widths))
            for i1, x1 in enumerate(c1):
                diffs = np.abs(c2 - x1)
                j_best = int(np.argmin(diffs))
                if diffs[j_best] <= tol:
                    pairs.append((off1 + i1, off2 + j_best, l1))
        else:
            m = min(len(row1), len(row2))
            for i in range(m):
                pairs.append((off1 + i, off2 + i, l1))
    return pairs


def _extract_cascades(
    flat_tokens: Sequence[Dict[str, Any]],
    flat_rads: Sequence[List[str]],
    max_examples: int = 8,
    max_edit_dist: int = 2,
) -> List[Dict[str, Any]]:
    """Find contiguous runs of >=3 adjacent multi-radical tokens sharing structure with low edit distance."""
    n = len(flat_tokens)
    runs: List[Tuple[int, int, float]] = []
    i = 0
    while i < n - 1:
        dists = []
        j = i
        while j < n - 1:
            r1 = flat_rads[j]
            r2 = flat_rads[j + 1]
            same_line = flat_tokens[j].get("line_idx") == flat_tokens[j + 1].get("line_idx")
            max_len = max(len(r1), len(r2))
            d = levenshtein_distance(r1, r2)
            # Require genuine shared-radical edit mutation (not two unrelated length-1 tokens)
            is_mutation = (
                same_line
                and len(r1) >= 2
                and len(r2) >= 2
                and r1 != r2
                and d <= max_edit_dist
                and d < max_len
            )
            if is_mutation:
                dists.append(d)
                j += 1
            else:
                break
        if j - i + 1 >= 3:
            runs.append((i, j + 1, float(np.mean(dists))))
            i = j + 1
        else:
            i += 1
    # Sort longest runs first, then tightest average edit distance
    runs.sort(key=lambda r: (-(r[1] - r[0]), r[2]))
    examples = []
    for start, end, mean_d in runs[:max_examples]:
        step_dists = [
            int(levenshtein_distance(flat_rads[k], flat_rads[k + 1]))
            for k in range(start, end - 1)
        ]
        step_norms = [
            float(levenshtein_distance(flat_rads[k], flat_rads[k + 1]) / max(1, len(flat_rads[k]), len(flat_rads[k + 1])))
            for k in range(start, end - 1)
        ]
        examples.append({
            "line_idx": int(flat_tokens[start].get("line_idx", -1)),
            "length": int(end - start),
            "mean_step_distance": float(mean_d),
            "mean_step_norm_distance": float(np.mean(step_norms)),
            "step_distances": step_dists,
            "tokens": [
                {
                    "token_id": flat_tokens[k].get("token_id", f"T{k}"),
                    "pos_in_line": int(flat_tokens[k].get("pos_in_line", k)),
                    "radicals": list(flat_rads[k]),
                    "token_str": "-".join(flat_rads[k]),
                    "bbox": flat_tokens[k].get("bbox"),
                }
                for k in range(start, end)
            ],
        })
    return examples


def analyze_edit_mutation_cascades(
    tokens_by_scan: Dict[str, List[Dict[str, Any]]],
    n_perm: int = 1000,
    seed: int = 1337,
    priority_scans: Sequence[str] = ("S145",),
) -> Dict[str, Any]:
    """Compute per-page sequential & vertical Levenshtein edit distances vs shuffled-page null."""
    rng = np.random.default_rng(seed)
    page_results: List[Dict[str, Any]] = []
    priority_cascades: Dict[str, List[Dict[str, Any]]] = {}

    for scan_id in sorted(tokens_by_scan.keys()):
        raw_tokens = tokens_by_scan[scan_id]
        ordered_lines = collect_ordered_lines(raw_tokens)
        flat_tokens: List[Dict[str, Any]] = []
        flat_rads: List[List[str]] = []
        line_breaks: set[int] = set()
        line_ids_per_tok: List[int] = []

        for li in sorted(ordered_lines.keys()):
            row = ordered_lines[li]
            for pos, tok in enumerate(row):
                rads = extract_token_radicals(tok)
                if not rads:
                    continue
                if pos == 0 and flat_tokens:
                    line_breaks.add(len(flat_tokens) - 1)
                flat_tokens.append(tok)
                flat_rads.append(rads)
                line_ids_per_tok.append(li)

        n = len(flat_rads)
        if n < 6:
            continue

        # Map unique token sequences on this page to compact IDs + precomputed distance matrix
        rad_vocab: Dict[str, int] = {}
        seq_tuples: List[Tuple[int, ...]] = []
        for rads in flat_rads:
            enc = []
            for r in rads:
                if r not in rad_vocab:
                    rad_vocab[r] = len(rad_vocab)
                enc.append(rad_vocab[r])
            seq_tuples.append(tuple(enc))

        uniq_seqs: List[Tuple[int, ...]] = []
        seq_to_uid: Dict[Tuple[int, ...], int] = {}
        uids = np.empty(n, dtype=np.int32)
        for i, st in enumerate(seq_tuples):
            if st not in seq_to_uid:
                seq_to_uid[st] = len(uniq_seqs)
                uniq_seqs.append(st)
            uids[i] = seq_to_uid[st]

        dmat = pairwise_levenshtein_matrix(uniq_seqs).astype(np.float64)

        # Sequential adjacent pairs (all, within-line, across-line)
        seq_d_all = dmat[uids[:-1], uids[1:]]
        obs_seq_mean = float(np.mean(seq_d_all))
        within_mask = np.array([i not in line_breaks for i in range(n - 1)], dtype=bool)
        across_mask = ~within_mask
        obs_within_mean = float(np.mean(seq_d_all[within_mask])) if np.any(within_mask) else obs_seq_mean
        obs_across_mean = float(np.mean(seq_d_all[across_mask])) if np.any(across_mask) else obs_seq_mean
        frac_near_identical = float(np.mean(seq_d_all <= 1.0))

        # Vectorized permutation null for sequential distance: shuffle page token order n_perm times
        perm_seq_means = np.empty(n_perm, dtype=np.float64)
        for p_i in range(n_perm):
            perm = rng.permutation(uids)
            perm_seq_means[p_i] = float(np.mean(dmat[perm[:-1], perm[1:]]))

        null_seq_mean = float(np.mean(perm_seq_means))
        null_seq_std = float(np.std(perm_seq_means, ddof=1))
        if null_seq_std > EPS:
            seq_z = (obs_seq_mean - null_seq_mean) / null_seq_std
        else:
            seq_z = 0.0
        # One-sided test for mutation clustering (observed < null)
        seq_p_lower = float((np.sum(perm_seq_means <= obs_seq_mean) + 1) / (n_perm + 1))
        seq_p_two = float(min(1.0, 2.0 * min(seq_p_lower, (np.sum(perm_seq_means >= obs_seq_mean) + 1) / (n_perm + 1))))

        # Vertical column alignment distance
        # Rebuild ordered_lines matching filtered flat_tokens
        filtered_lines: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for t, li in zip(flat_tokens, line_ids_per_tok):
            filtered_lines[li].append(t)
        v_pairs = _vertical_pairs_for_lines(filtered_lines)
        if len(v_pairs) >= 4:
            u_idx = np.array([p[0] for p in v_pairs], dtype=np.int32)
            l_idx = np.array([p[1] for p in v_pairs], dtype=np.int32)
            obs_vert_mean = float(np.mean(dmat[uids[u_idx], uids[l_idx]]))
            # Null: randomly shuffle token positions inside each page while keeping line pairing slots
            perm_vert_means = np.empty(n_perm, dtype=np.float64)
            for p_i in range(n_perm):
                perm = rng.permutation(uids)
                perm_vert_means[p_i] = float(np.mean(dmat[perm[u_idx], perm[l_idx]]))
            null_vert_mean = float(np.mean(perm_vert_means))
            null_vert_std = float(np.std(perm_vert_means, ddof=1))
            vert_z = (obs_vert_mean - null_vert_mean) / null_vert_std if null_vert_std > EPS else 0.0
            vert_p_lower = float((np.sum(perm_vert_means <= obs_vert_mean) + 1) / (n_perm + 1))
        else:
            obs_vert_mean = None
            null_vert_mean = None
            null_vert_std = None
            vert_z = None
            vert_p_lower = None

        cascades = _extract_cascades(flat_tokens, flat_rads, max_examples=5, max_edit_dist=2)
        if scan_id in priority_scans:
            priority_cascades[scan_id] = cascades

        page_results.append({
            "scan_id": scan_id,
            "n_tokens": n,
            "n_unique_types": len(uniq_seqs),
            "obs_seq_dist_mean": obs_seq_mean,
            "obs_within_line_dist_mean": obs_within_mean,
            "obs_across_line_dist_mean": obs_across_mean,
            "frac_adj_dist_le_1": frac_near_identical,
            "null_seq_dist_mean": null_seq_mean,
            "null_seq_dist_std": null_seq_std,
            "seq_z": float(seq_z),
            "seq_p_lower": seq_p_lower,
            "seq_p_two_sided": seq_p_two,
            "n_vertical_pairs": len(v_pairs),
            "obs_vert_dist_mean": obs_vert_mean,
            "null_vert_dist_mean": null_vert_mean,
            "vert_z": float(vert_z) if vert_z is not None else None,
            "vert_p_lower": vert_p_lower,
            "top_cascade": cascades[0] if cascades else None,
        })

    # Apply Benjamini-Hochberg FDR across pages
    if page_results:
        seq_q_vals = benjamini_hochberg([p["seq_p_lower"] for p in page_results])
        for p, q in zip(page_results, seq_q_vals):
            p["seq_q_fdr"] = q

        vert_indices = [i for i, p in enumerate(page_results) if p["vert_p_lower"] is not None]
        vert_q_vals = benjamini_hochberg([page_results[i]["vert_p_lower"] for i in vert_indices])
        for i, q in zip(vert_indices, vert_q_vals):
            page_results[i]["vert_q_fdr"] = q
        for p in page_results:
            p.setdefault("vert_q_fdr", None)

    seq_zs = [p["seq_z"] for p in page_results]
    vert_zs = [p["vert_z"] for p in page_results if p["vert_z"] is not None]
    n_seq_sig = sum(1 for p in page_results if p["seq_q_fdr"] < 0.05)
    n_vert_sig = sum(1 for p in page_results if p["vert_q_fdr"] is not None and p["vert_q_fdr"] < 0.05)

    # Global within-line vs across-line paired difference
    within_vals = [p["obs_within_line_dist_mean"] for p in page_results]
    across_vals = [p["obs_across_line_dist_mean"] for p in page_results]
    if len(within_vals) >= 3:
        t_stat, w_p = stats.ttest_rel(within_vals, across_vals)
        within_vs_across_p = float(w_p)
        within_vs_across_t = float(t_stat)
    else:
        within_vs_across_p = 1.0
        within_vs_across_t = 0.0

    # Top cascade examples across corpus + priority scans
    ranked_pages = sorted(page_results, key=lambda p: p["seq_z"])
    top_examples = []
    for p in ranked_pages:
        if p["top_cascade"] is not None:
            top_examples.append({
                "scan_id": p["scan_id"],
                "seq_z": p["seq_z"],
                "seq_q_fdr": p["seq_q_fdr"],
                "cascade": p["top_cascade"],
            })
        if len(top_examples) >= 8:
            break

    return {
        "n_permutations": int(n_perm),
        "n_pages_tested": len(page_results),
        "mean_obs_seq_dist": float(np.mean([p["obs_seq_dist_mean"] for p in page_results])) if page_results else 0.0,
        "mean_null_seq_dist": float(np.mean([p["null_seq_dist_mean"] for p in page_results])) if page_results else 0.0,
        "mean_seq_z": float(np.mean(seq_zs)) if seq_zs else 0.0,
        "median_seq_z": float(np.median(seq_zs)) if seq_zs else 0.0,
        "n_pages_seq_fdr_lt_005": int(n_seq_sig),
        "frac_pages_seq_fdr_lt_005": float(n_seq_sig / len(page_results)) if page_results else 0.0,
        "mean_obs_within_line_dist": float(np.mean(within_vals)) if within_vals else 0.0,
        "mean_obs_across_line_dist": float(np.mean(across_vals)) if across_vals else 0.0,
        "within_vs_across_t": within_vs_across_t,
        "within_vs_across_p": within_vs_across_p,
        "mean_vert_z": float(np.mean(vert_zs)) if vert_zs else 0.0,
        "median_vert_z": float(np.median(vert_zs)) if vert_zs else 0.0,
        "n_pages_vert_tested": len(vert_zs),
        "n_pages_vert_fdr_lt_005": int(n_vert_sig),
        "frac_pages_vert_fdr_lt_005": float(n_vert_sig / len(vert_zs)) if vert_zs else 0.0,
        "priority_scan_cascades": priority_cascades,
        "top_cascade_examples": top_examples,
        "per_page": page_results,
    }


def _fast_mi_int(x: np.ndarray, y: np.ndarray, nx_classes: int, ny_classes: int) -> float:
    """Fast MI(X; Y) in bits for non-negative integer arrays using bincount."""
    n = x.size
    if n == 0:
        return 0.0
    joint = np.bincount(x * ny_classes + y, minlength=nx_classes * ny_classes).reshape(nx_classes, ny_classes)
    p_xy = joint / float(n)
    p_x = p_xy.sum(axis=1, keepdims=True)
    p_y = p_xy.sum(axis=0, keepdims=True)
    denom = p_x * p_y
    mask = p_xy > 0.0
    return float(np.sum(p_xy[mask] * np.log2(p_xy[mask] / denom[mask])))


def analyze_line_packets(
    tokens_by_scan: Dict[str, List[Dict[str, Any]]],
    n_perm: int = 1000,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Test whether physical lines act as self-contained functional packets vs wrap-around sentences."""
    rng = np.random.default_rng(seed)
    positions: List[int] = []  # 0=line_initial, 1=line_interior, 2=line_final
    first_rads: List[str] = []
    last_rads: List[str] = []
    tok_strs: List[str] = []
    tok_lens: List[int] = []
    is_para_init: List[int] = []
    line_lengths: List[int] = []
    rad_counts_by_pos: Dict[str, Counter[str]] = {
        "line_initial": Counter(),
        "line_interior": Counter(),
        "line_final": Counter(),
    }
    pos_names = ["line_initial", "line_interior", "line_final"]

    for scan_id in sorted(tokens_by_scan.keys()):
        ordered_lines = collect_ordered_lines(tokens_by_scan[scan_id])
        for li in sorted(ordered_lines.keys()):
            row = ordered_lines[li]
            valid = [(t, extract_token_radicals(t)) for t in row]
            valid = [(t, r) for t, r in valid if r]
            L = len(valid)
            if L < 3:
                continue
            line_lengths.append(L)
            for idx, (tok, rads) in enumerate(valid):
                if idx == 0:
                    p_id = 0
                elif idx == L - 1:
                    p_id = 2
                else:
                    p_id = 1
                positions.append(p_id)
                first_rads.append(rads[0])
                last_rads.append(rads[-1])
                tok_strs.append("-".join(rads))
                tok_lens.append(len(rads))
                is_para_init.append(1 if tok.get("context") == "para_initial" else 0)
                rad_counts_by_pos[pos_names[p_id]][rads[0]] += 1

    n = len(positions)
    if n < 20:
        return {
            "n_tokens": n,
            "n_lines": len(line_lengths),
            "mi_pos_first_radical_bits": 0.0,
            "mi_pos_last_radical_bits": 0.0,
            "mi_pos_combined_bits": 0.0,
            "null_mi_first_mean": 0.0,
            "null_mi_last_mean": 0.0,
            "z_first_radical": 0.0,
            "z_last_radical": 0.0,
            "p_first_radical": 1.0,
            "p_last_radical": 1.0,
            "init_entropy_bits": 0.0,
            "interior_entropy_bits": 0.0,
            "final_entropy_bits": 0.0,
            "init_final_token_len_diff": 0.0,
            "verdict": "insufficient_data",
        }

    pos_arr = np.asarray(positions, dtype=np.int32)
    f_vocab = {r: i for i, r in enumerate(sorted(set(first_rads)))}
    l_vocab = {r: i for i, r in enumerate(sorted(set(last_rads)))}
    f_arr = np.asarray([f_vocab[r] for r in first_rads], dtype=np.int32)
    l_arr = np.asarray([l_vocab[r] for r in last_rads], dtype=np.int32)
    n_f = len(f_vocab)
    n_l = len(l_vocab)

    obs_mi_first = _fast_mi_int(pos_arr, f_arr, 3, n_f)
    obs_mi_last = _fast_mi_int(pos_arr, l_arr, 3, n_l)

    # Also test excluding para_initial tokens to verify line-level (not just paragraph-start) locking!
    non_para_mask = np.asarray(is_para_init, dtype=np.int32) == 0
    if np.sum(non_para_mask) >= 20:
        obs_mi_first_no_para = _fast_mi_int(pos_arr[non_para_mask], f_arr[non_para_mask], 3, n_f)
        obs_mi_last_no_para = _fast_mi_int(pos_arr[non_para_mask], l_arr[non_para_mask], 3, n_l)
    else:
        obs_mi_first_no_para = obs_mi_first
        obs_mi_last_no_para = obs_mi_last

    # Wrap-around null: circularly shift the entire linear stream by random offset / shuffle positions
    null_first = np.empty(n_perm, dtype=np.float64)
    null_last = np.empty(n_perm, dtype=np.float64)
    for i in range(n_perm):
        # Random permutation breaks line-boundary alignment while preserving exact marginals
        perm_pos = rng.permutation(pos_arr)
        null_first[i] = _fast_mi_int(perm_pos, f_arr, 3, n_f)
        null_last[i] = _fast_mi_int(perm_pos, l_arr, 3, n_l)

    def _z_and_p(obs: float, null: np.ndarray) -> Tuple[float, float, float, float]:
        mu = float(np.mean(null))
        sd = float(np.std(null, ddof=1))
        z = (obs - mu) / sd if sd > EPS else 0.0
        p = float((np.sum(null >= obs) + 1) / (n_perm + 1))
        return mu, sd, float(z), p

    mu_f, sd_f, z_f, p_f = _z_and_p(obs_mi_first, null_first)
    mu_l, sd_l, z_l, p_l = _z_and_p(obs_mi_last, null_last)

    # Specifically measure initial-only vs interior and final-only vs interior
    m_init = pos_arr != 2
    m_final = pos_arr != 0
    pos_init_bin = (pos_arr[m_init] == 0).astype(np.int32)
    pos_final_bin = (pos_arr[m_final] == 2).astype(np.int32)
    mi_init_only_first = _fast_mi_int(pos_init_bin, f_arr[m_init], 2, n_f)
    mi_final_only_last = _fast_mi_int(pos_final_bin, l_arr[m_final], 2, n_l)

    # Entropies of first/last radical by boundary position
    h_init_first = shannon_entropy(np.bincount(f_arr[pos_arr == 0], minlength=n_f))
    h_int_first = shannon_entropy(np.bincount(f_arr[pos_arr == 1], minlength=n_f))
    h_fin_first = shannon_entropy(np.bincount(f_arr[pos_arr == 2], minlength=n_f))
    h_init_last = shannon_entropy(np.bincount(l_arr[pos_arr == 0], minlength=n_l))
    h_int_last = shannon_entropy(np.bincount(l_arr[pos_arr == 1], minlength=n_l))
    h_fin_last = shannon_entropy(np.bincount(l_arr[pos_arr == 2], minlength=n_l))

    len_arr = np.asarray(tok_lens, dtype=np.float64)
    mean_len_init = float(np.mean(len_arr[pos_arr == 0]))
    mean_len_int = float(np.mean(len_arr[pos_arr == 1]))
    mean_len_fin = float(np.mean(len_arr[pos_arr == 2]))

    # Top enriched boundary radicals (log2 lift vs interior)
    def _top_enriched(arr: np.ndarray, inv_vocab: List[str], target_pos: int) -> List[Dict[str, Any]]:
        cnt_t = np.bincount(arr[pos_arr == target_pos], minlength=len(inv_vocab)).astype(np.float64)
        cnt_i = np.bincount(arr[pos_arr == 1], minlength=len(inv_vocab)).astype(np.float64)
        pt = (cnt_t + 0.5) / (cnt_t.sum() + 0.5 * len(inv_vocab))
        pi = (cnt_i + 0.5) / (cnt_i.sum() + 0.5 * len(inv_vocab))
        items = []
        for idx, rad in enumerate(inv_vocab):
            if cnt_t[idx] >= 5:
                items.append({
                    "radical": rad,
                    "count_boundary": int(cnt_t[idx]),
                    "prob_boundary": float(cnt_t[idx] / max(1.0, cnt_t.sum())),
                    "prob_interior": float(cnt_i[idx] / max(1.0, cnt_i.sum())),
                    "log2_lift": float(math.log2(pt[idx] / pi[idx])),
                })
        items.sort(key=lambda x: -x["log2_lift"])
        return items[:8]

    inv_f = [r for r, _ in sorted(f_vocab.items(), key=lambda x: x[1])]
    inv_l = [r for r, _ in sorted(l_vocab.items(), key=lambda x: x[1])]

    combined_mi = 0.5 * (obs_mi_first + obs_mi_last)
    if (p_f < 0.01 or p_l < 0.01) and combined_mi >= 0.02:
        verdict = "line_packet_locked"
    elif (p_f < 0.05 or p_l < 0.05) and combined_mi >= 0.005:
        verdict = "weak_line_boundary_bias"
    else:
        verdict = "consistent_with_wrap_around"

    return {
        "n_tokens": n,
        "n_lines": len(line_lengths),
        "n_permutations": int(n_perm),
        "mean_line_length": float(np.mean(line_lengths)),
        "mi_pos_first_radical_bits": float(obs_mi_first),
        "mi_pos_last_radical_bits": float(obs_mi_last),
        "mi_pos_combined_bits": float(combined_mi),
        "mi_pos_first_excl_para_init_bits": float(obs_mi_first_no_para),
        "mi_pos_last_excl_para_init_bits": float(obs_mi_last_no_para),
        "mi_line_initial_first_bits": float(mi_init_only_first),
        "mi_line_final_last_bits": float(mi_final_only_last),
        "null_mi_first_mean": mu_f,
        "null_mi_first_std": sd_f,
        "z_first_radical": z_f,
        "p_first_radical": p_f,
        "null_mi_last_mean": mu_l,
        "null_mi_last_std": sd_l,
        "z_last_radical": z_l,
        "p_last_radical": p_l,
        "init_entropy_first_bits": float(h_init_first),
        "interior_entropy_first_bits": float(h_int_first),
        "final_entropy_first_bits": float(h_fin_first),
        "init_entropy_last_bits": float(h_init_last),
        "interior_entropy_last_bits": float(h_int_last),
        "final_entropy_last_bits": float(h_fin_last),
        "mean_token_len_line_initial": mean_len_init,
        "mean_token_len_line_interior": mean_len_int,
        "mean_token_len_line_final": mean_len_fin,
        "init_final_token_len_diff": float(mean_len_init - mean_len_fin),
        "top_line_initial_first_radicals": _top_enriched(f_arr, inv_f, 0),
        "top_line_final_last_radicals": _top_enriched(l_arr, inv_l, 2),
        "verdict": verdict,
    }


def _cross_tab_analysis(
    scan_ids: Sequence[str],
    regimes: Sequence[int],
    external_labels: Dict[str, Any],
) -> Dict[str, Any]:
    """Cross-tabulate discovered structural regimes against external categorical labels."""
    paired_r: List[int] = []
    paired_e: List[str] = []
    for sid, reg in zip(scan_ids, regimes):
        if sid in external_labels and external_labels[sid] is not None:
            paired_r.append(int(reg))
            paired_e.append(str(external_labels[sid]))
    if len(paired_r) < 5:
        return {"n_matched_pages": len(paired_r), "status": "insufficient_overlap"}
    reg_vals = sorted(set(paired_r))
    ext_vals = sorted(set(paired_e))
    table = np.zeros((len(reg_vals), len(ext_vals)), dtype=int)
    r_map = {v: i for i, v in enumerate(reg_vals)}
    e_map = {v: i for i, v in enumerate(ext_vals)}
    for r, e in zip(paired_r, paired_e):
        table[r_map[r], e_map[e]] += 1
    if len(reg_vals) >= 2 and len(ext_vals) >= 2:
        chi2, p_val, dof, _ = stats.chi2_contingency(table)
    else:
        chi2, p_val, dof = 0.0, 1.0, 0
    return {
        "n_matched_pages": len(paired_r),
        "regime_labels": [f"G{r}" for r in reg_vals],
        "external_labels": ext_vals,
        "contingency_table": table.tolist(),
        "chi2": float(chi2),
        "dof": int(dof),
        "p_value": float(p_val),
        "nmi": normalized_mutual_information(paired_r, paired_e),
        "ari": adjusted_rand_index(paired_r, paired_e),
    }


def _extract_codicology_maps(codicology: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {"layout_genre": {}, "quire": {}, "folio_side": {}}
    if not codicology:
        return out
    pages = codicology.get("per_scan") or codicology.get("pages") or codicology.get("per_page") or codicology.get("scans")
    if isinstance(pages, dict):
        items = [{"scan_id": k, **v} for k, v in pages.items() if isinstance(v, dict)]
    elif isinstance(pages, list):
        items = [v for v in pages if isinstance(v, dict) and v.get("scan_id")]
    else:
        items = []
    for info in items:
        sid = str(info["scan_id"])
        g = info.get("layout_class") or info.get("genre") or info.get("classification")
        if g is not None:
            out["layout_genre"][sid] = str(g)
        q = info.get("quire") or info.get("quire_id")
        if q is not None:
            out["quire"][sid] = str(q)
        side = info.get("side")
        if side is not None:
            out["folio_side"][sid] = str(side)
    # Also check quire gatherings list
    quires = codicology.get("quires") or codicology.get("quire_estimates")
    if isinstance(quires, list):
        for q_info in quires:
            if isinstance(q_info, dict):
                qid = q_info.get("quire_id") or q_info.get("id")
                members = q_info.get("scans") or q_info.get("scan_ids") or []
                for sid in members:
                    out["quire"].setdefault(str(sid), str(qid))
    return out


def _extract_chronometry_maps(chronometry: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {"scribe_cluster": {}}
    if not chronometry:
        return out
    clusters = (
        chronometry.get("test5_scribe_quill_clusters")
        or chronometry.get("scribe_clusters")
        or chronometry.get("quill_clusters")
        or {}
    )
    def _unwrap_cid(val: Any) -> Optional[str]:
        if val is None:
            return None
        if isinstance(val, dict):
            inner = val.get("cluster_id") or val.get("id") or val.get("label")
            return str(inner) if inner is not None else None
        return str(val)
    if isinstance(clusters, dict):
        if isinstance(clusters.get("page_assignments"), dict):
            for sid, cid in clusters["page_assignments"].items():
                u = _unwrap_cid(cid)
                if u is not None:
                    out["scribe_cluster"][str(sid)] = u
        elif isinstance(clusters.get("assignments"), dict):
            for sid, cid in clusters["assignments"].items():
                u = _unwrap_cid(cid)
                if u is not None:
                    out["scribe_cluster"][str(sid)] = u
        elif isinstance(clusters.get("clusters"), list):
            for c_info in clusters["clusters"]:
                if isinstance(c_info, dict):
                    cid = c_info.get("cluster_id") or c_info.get("id")
                    for sid in c_info.get("scans") or c_info.get("pages") or []:
                        if cid is not None:
                            out["scribe_cluster"][str(sid)] = str(cid)
    pages = chronometry.get("per_page") or chronometry.get("pages")
    if isinstance(pages, dict):
        for sid, info in pages.items():
            if isinstance(info, dict):
                cid = _unwrap_cid(
                    info.get("quill_cluster")
                    or info.get("cluster")
                    or info.get("scribe_cluster")
                    or info.get("hand_cluster")
                )
                if cid is not None:
                    out["scribe_cluster"].setdefault(str(sid), cid)
    elif isinstance(pages, list):
        for info in pages:
            if isinstance(info, dict) and info.get("scan_id"):
                cid = _unwrap_cid(
                    info.get("quill_cluster")
                    or info.get("cluster")
                    or info.get("scribe_cluster")
                    or info.get("hand_cluster")
                )
                if cid is not None:
                    out["scribe_cluster"].setdefault(str(info["scan_id"]), cid)
    return out


def analyze_regime_phase_map(
    tokens_by_scan: Dict[str, List[Dict[str, Any]]],
    codicology: Optional[Dict[str, Any]] = None,
    chronometry: Optional[Dict[str, Any]] = None,
    knn_k: int = 10,
    seed: int = 42,
) -> Dict[str, Any]:
    """Compute NxN JSD matrix over radical bigrams + slot templates, spectral SVD, and graph communities."""
    # Filter to pages with at least 1 valid radical token
    scan_ids = []
    page_rads: List[List[List[str]]] = []
    all_rad_set: set[str] = set()
    global_bg_counts: Counter[Tuple[str, str]] = Counter()

    for sid in sorted(tokens_by_scan.keys()):
        toks = [extract_token_radicals(t) for t in tokens_by_scan[sid]]
        toks = [r for r in toks if r]
        if not toks:
            continue
        scan_ids.append(sid)
        page_rads.append(toks)
        for rseq in toks:
            all_rad_set.update(rseq)
            padded = ["<BOS>"] + rseq + ["<EOS>"]
            for a, b in zip(padded[:-1], padded[1:]):
                global_bg_counts[(a, b)] += 1

    n_pages = len(scan_ids)
    if n_pages == 0:
        return {"n_pages": 0, "scan_ids": [], "regimes": [], "jsd_matrix": []}

    rad_vocab = sorted(all_rad_set)
    r_idx = {r: i for i, r in enumerate(rad_vocab)}
    V = len(rad_vocab)

    # Keep top bigrams covering most mass (up to 600) so JSD matrix computation is crisp and denoised
    bg_vocab = [bg for bg, _ in global_bg_counts.most_common(600)]
    bg_idx = {bg: i for i, bg in enumerate(bg_vocab)}
    B = len(bg_vocab)

    # Per-page bigram distribution & 3-slot template distribution (initial, medial, final)
    bg_mat = np.zeros((n_pages, max(1, B)), dtype=np.float64)
    slot_mat = np.zeros((n_pages, max(1, 3 * V)), dtype=np.float64)
    tok_counts = np.zeros(n_pages, dtype=np.int64)

    for p_i, toks in enumerate(page_rads):
        tok_counts[p_i] = len(toks)
        for rseq in toks:
            padded = ["<BOS>"] + rseq + ["<EOS>"]
            for a, b in zip(padded[:-1], padded[1:]):
                if (a, b) in bg_idx:
                    bg_mat[p_i, bg_idx[(a, b)]] += 1.0
            L = len(rseq)
            if L == 1:
                slot_mat[p_i, r_idx[rseq[0]]] += 0.5
                slot_mat[p_i, 2 * V + r_idx[rseq[0]]] += 0.5
            else:
                slot_mat[p_i, r_idx[rseq[0]]] += 1.0
                slot_mat[p_i, 2 * V + r_idx[rseq[-1]]] += 1.0
                for r in rseq[1:-1]:
                    slot_mat[p_i, V + r_idx[r]] += 1.0

    def _pairwise_jsd_matrix(mat: np.ndarray) -> np.ndarray:
        row_sums = mat.sum(axis=1, keepdims=True)
        # Laplace smoothing tiny alpha=0.05 prevents empty-row blowups
        prob = np.where(row_sums > 0, mat / np.maximum(row_sums, 1.0), 1.0 / mat.shape[1])
        m = mat.shape[0]
        out = np.zeros((m, m), dtype=np.float64)
        # Compute entropy of each row once: JSD(p,q) = H((p+q)/2) - 0.5*(H(p)+H(q))
        nz_p = prob > 0
        h_rows = np.zeros(m, dtype=np.float64)
        for i in range(m):
            pi = prob[i, nz_p[i]]
            h_rows[i] = -np.sum(pi * np.log2(pi))
        for i in range(m):
            pi = prob[i]
            hi = h_rows[i]
            # Vectorized across j > i
            if i + 1 >= m:
                continue
            avg = 0.5 * (pi[None, :] + prob[i + 1 :])
            # safe log2
            with np.errstate(divide="ignore", invalid="ignore"):
                log_avg = np.where(avg > 0, np.log2(avg), 0.0)
            h_avg = -np.sum(avg * log_avg, axis=1)
            jsd_row = np.clip(h_avg - 0.5 * (hi + h_rows[i + 1 :]), 0.0, 1.0)
            out[i, i + 1 :] = jsd_row
            out[i + 1 :, i] = jsd_row
        return out

    jsd_bigram = _pairwise_jsd_matrix(bg_mat)
    jsd_slot = _pairwise_jsd_matrix(slot_mat)
    jsd_combined = 0.55 * jsd_bigram + 0.45 * jsd_slot

    # Spectral embedding via scipy.linalg.svd on double-centered squared JSD matrix (classical MDS)
    d2 = jsd_combined * jsd_combined
    row_mean = d2.mean(axis=1, keepdims=True)
    col_mean = d2.mean(axis=0, keepdims=True)
    grand_mean = d2.mean()
    B_mat = -0.5 * (d2 - row_mean - col_mean + grand_mean)
    U, s_vals, _ = linalg.svd(B_mat, full_matrices=False)
    n_dims = min(3, n_pages)
    pos_s = np.maximum(s_vals[:n_dims], 0.0)
    coords = U[:, :n_dims] * np.sqrt(pos_s)[None, :]
    if coords.shape[1] < 3:
        pad = np.zeros((n_pages, 3 - coords.shape[1]), dtype=np.float64)
        coords = np.hstack([coords, pad])
    var_explained = (pos_s / max(EPS, float(np.sum(np.maximum(s_vals, 0.0))))).tolist()

    # Build k-NN weighted affinity graph for networkx community detection
    eff_k = max(2, min(knn_k, n_pages - 1)) if n_pages > 2 else 1
    off_diag = jsd_combined[np.triu_indices(n_pages, k=1)]
    sigma = float(np.median(off_diag)) if off_diag.size > 0 and np.median(off_diag) > EPS else 0.25
    affinity = np.exp(-(jsd_combined ** 2) / (2.0 * sigma * sigma))
    np.fill_diagonal(affinity, 0.0)

    G = nx.Graph()
    for i, sid in enumerate(scan_ids):
        G.add_node(i, scan_id=sid)
    for i in range(n_pages):
        nbrs = np.argsort(affinity[i])[::-1][:eff_k]
        for j in nbrs:
            w = float(affinity[i, j])
            if w > 0.0:
                if G.has_edge(i, int(j)):
                    G[i][int(j)]["weight"] = max(G[i][int(j)]["weight"], w)
                else:
                    G.add_edge(i, int(j), weight=w)

    if n_pages >= 4 and G.number_of_edges() > 0:
        try:
            comms = list(nx.community.louvain_communities(G, weight="weight", resolution=1.0, seed=seed))
        except Exception:
            comms = list(nx.community.greedy_modularity_communities(G, weight="weight"))
        modularity = float(nx.community.modularity(G, comms, weight="weight"))
    else:
        comms = [set(range(n_pages))]
        modularity = 0.0

    # Sort communities by mean scan index so G0..G_{k-1} read cleanly along the codex
    comms.sort(key=lambda c: float(np.mean(list(c))))
    node_to_regime = {}
    for g_idx, comm in enumerate(comms):
        for u in comm:
            node_to_regime[u] = g_idx
    regimes = [node_to_regime[i] for i in range(n_pages)]

    # Summarize each discovered regime
    regime_summaries = []
    for g_idx in range(len(comms)):
        idxs = [i for i, r in enumerate(regimes) if r == g_idx]
        sids = [scan_ids[i] for i in idxs]
        # Top distinguishing radicals via log2 ratio vs global
        sub_slot = slot_mat[idxs].sum(axis=0)
        glob_slot = slot_mat.sum(axis=0)
        # Collapse slots back to radical counts
        sub_rad = sub_slot.reshape(3, V).sum(axis=0)
        glob_rad = glob_slot.reshape(3, V).sum(axis=0)
        p_sub = (sub_rad + 0.5) / (sub_rad.sum() + 0.5 * V)
        p_glob = (glob_rad + 0.5) / (glob_rad.sum() + 0.5 * V)
        lifts = [
            {
                "radical": rad_vocab[r_i],
                "log2_lift": float(math.log2(p_sub[r_i] / p_glob[r_i])),
                "count": int(sub_rad[r_i]),
            }
            for r_i in range(V)
            if sub_rad[r_i] >= 3
        ]
        lifts.sort(key=lambda x: -x["log2_lift"])
        # Within-regime vs between-regime mean JSD
        if len(idxs) >= 2:
            sub_d = jsd_combined[np.ix_(idxs, idxs)]
            within_jsd = float(np.mean(sub_d[np.triu_indices(len(idxs), k=1)]))
        else:
            within_jsd = 0.0
        other = [i for i, r in enumerate(regimes) if r != g_idx]
        between_jsd = float(np.mean(jsd_combined[np.ix_(idxs, other)])) if other else 0.0

        regime_summaries.append({
            "regime_id": f"G{g_idx}",
            "n_pages": len(idxs),
            "total_tokens": int(np.sum(tok_counts[idxs])),
            "mean_spectral_coord": [float(x) for x in coords[idxs].mean(axis=0)],
            "within_regime_jsd": within_jsd,
            "between_regime_jsd": between_jsd,
            "scan_ids": sids,
            "top_enriched_radicals": lifts[:6],
        })

    # Order indices by (regime, scan_id) for heatmap plate visualization
    reordered_idx = sorted(range(n_pages), key=lambda i: (regimes[i], scan_ids[i]))

    # Cross-tabulate against codicology & chronometry if supplied
    cross_tabs: Dict[str, Any] = {}
    cod_maps = _extract_codicology_maps(codicology)
    if cod_maps["layout_genre"]:
        cross_tabs["codicology_layout_genre"] = _cross_tab_analysis(scan_ids, regimes, cod_maps["layout_genre"])
    if cod_maps["quire"]:
        cross_tabs["codicology_quire"] = _cross_tab_analysis(scan_ids, regimes, cod_maps["quire"])
    if cod_maps.get("folio_side"):
        cross_tabs["codicology_folio_side"] = _cross_tab_analysis(scan_ids, regimes, cod_maps["folio_side"])
    chr_maps = _extract_chronometry_maps(chronometry)
    if chr_maps["scribe_cluster"]:
        cross_tabs["chronometry_scribe_cluster"] = _cross_tab_analysis(scan_ids, regimes, chr_maps["scribe_cluster"])

    # Compute sequential continuity: fraction of adjacent page pairs in the same regime
    if n_pages >= 2:
        adj_same = sum(1 for i in range(n_pages - 1) if regimes[i] == regimes[i + 1]) / (n_pages - 1)
    else:
        adj_same = 1.0

    # Mean JSD across adjacent scans vs distant scans
    adj_jsds = [float(jsd_combined[i, i + 1]) for i in range(n_pages - 1)] if n_pages >= 2 else [0.0]

    return {
        "n_pages": n_pages,
        "num_regimes": len(comms),
        "modularity_q": modularity,
        "sigma_affinity": sigma,
        "knn_k": eff_k,
        "adjacent_page_same_regime_frac": float(adj_same),
        "mean_adjacent_page_jsd": float(np.mean(adj_jsds)),
        "mean_global_jsd": float(np.mean(off_diag)) if off_diag.size > 0 else 0.0,
        "spectral_variance_explained": var_explained,
        "scan_ids": scan_ids,
        "regimes": [f"G{r}" for r in regimes],
        "regime_int": regimes,
        "token_counts": [int(x) for x in tok_counts],
        "spectral_coords": [[round(float(v), 5) for v in row] for row in coords],
        "reordered_indices": reordered_idx,
        "regime_summaries": regime_summaries,
        "cross_tabs": cross_tabs,
        "jsd_matrix_combined": [[round(float(v), 4) for v in row] for row in jsd_combined],
        "jsd_matrix_bigram_mean": float(np.mean(jsd_bigram[np.triu_indices(n_pages, k=1)])) if n_pages >= 2 else 0.0,
        "jsd_matrix_slot_mean": float(np.mean(jsd_slot[np.triu_indices(n_pages, k=1)])) if n_pages >= 2 else 0.0,
    }


# ---------------------------------------------------------------------------
# Visual Plate Renderers (pure Pillow + NumPy, zero external plotting libs)
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/Library/Fonts/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


_PALETTE = [
    (56, 189, 248),   # sky
    (251, 146, 60),   # amber
    (52, 211, 153),   # emerald
    (192, 132, 252),  # violet
    (248, 113, 113),  # coral
    (250, 204, 21),   # gold
    (45, 212, 191),   # teal
    (244, 114, 182),  # rose
]


def _colormap_viridis_like(val: float) -> Tuple[int, int, int]:
    """Smooth perceptual colormap in [0, 1] without matplotlib."""
    v = float(min(1.0, max(0.0, val)))
    stops = [
        (0.0, (15, 23, 42)),
        (0.25, (30, 64, 115)),
        (0.5, (20, 132, 136)),
        (0.75, (112, 196, 86)),
        (1.0, (253, 224, 71)),
    ]
    for (p0, c0), (p1, c1) in zip(stops[:-1], stops[1:]):
        if v <= p1:
            t = (v - p0) / max(EPS, p1 - p0)
            return tuple(int(c0[i] + t * (c1[i] - c0[i])) for i in range(3))  # type: ignore[return-value]
    return stops[-1][1]


def render_slot_automaton_plate(slot_result: Dict[str, Any], out_path: Path | str) -> Path:
    """Render slot entropy profile + compact PFSA graph + context entropy comparison."""
    W, H = 1600, 960
    img = Image.new("RGB", (W, H), (14, 18, 27))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(28)
    f_sub = _load_font(18)
    f_body = _load_font(15)
    f_small = _load_font(13)

    draw.text((40, 24), "Positional Slot Automaton & Intra-Token Entropy", fill=(241, 245, 249), font=f_title)
    dfa = slot_result["dfa"]
    bs = slot_result["basic_stats"]
    subtitle = (
        f"Tokens: {bs['n_tokens']:,}  |  Radicals: {bs['n_radicals']}  |  "
        f"H1: {bs['h1_unigram_entropy']:.2f} b  |  H2(int): {bs['h2_internal_cond_entropy']:.2f} b  |  "
        f"Slot KL: {slot_result['slot_order_kl_weighted']:.3f} b  |  "
        f"DFA Coverage: {dfa['corpus_coverage']*100:.1f}% (vs {dfa['free_order_coverage']*100:.1f}% free)"
    )
    draw.text((40, 62), subtitle, fill=(148, 163, 184), font=f_sub)

    # Panel 1 (Top Left): Slot Entropy bars
    p1 = (40, 110, 770, 490)
    draw.rounded_rectangle(p1, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((60, 126), "A. Radical Entropy by Ordinal Slot (bits)", fill=(226, 232, 240), font=f_sub)

    slots = ["initial", "medial_1", "medial_2", "medial_3plus", "final", "singleton"]
    se = slot_result["slot_entropies"]
    max_e = max(bs["h1_unigram_entropy"] * 1.15, max((se[s]["entropy_bits"] for s in slots), default=1.0) * 1.15, 1.0)
    x0, y0, x1, y1 = 100, 175, 740, 420
    draw.line((x0, y1, x1, y1), fill=(100, 116, 139), width=2)
    draw.line((x0, y0, x0, y1), fill=(100, 116, 139), width=2)
    # Global H1 reference line
    gh_y = int(y1 - (bs["h1_unigram_entropy"] / max_e) * (y1 - y0))
    for dx in range(x0, x1, 12):
        draw.line((dx, gh_y, min(dx + 6, x1), gh_y), fill=(248, 113, 113), width=2)
    draw.text((x1 - 170, y0 - 10), f"— Global H1 = {bs['h1_unigram_entropy']:.2f} b", fill=(248, 113, 113), font=f_small)

    bar_w = (x1 - x0 - 40) // len(slots)
    for i, sl in enumerate(slots):
        info = se[sl]
        val = info["entropy_bits"]
        bh = int((val / max_e) * (y1 - y0))
        bx = x0 + 20 + i * bar_w
        col = _PALETTE[i % len(_PALETTE)]
        draw.rectangle((bx + 6, y1 - bh, bx + bar_w - 14, y1), fill=col)
        draw.text((bx + 10, y1 - bh - 20), f"{val:.2f}", fill=(241, 245, 249), font=f_small)
        draw.text((bx + 4, y1 + 8), sl.replace("_3plus", "_3+"), fill=(203, 213, 225), font=f_small)
        draw.text((bx + 6, y1 + 26), f"n={info['count']:,}", fill=(100, 116, 139), font=f_small)

    # Panel 2 (Top Right): Context Entropy bars
    p2 = (800, 110, 1560, 490)
    draw.rounded_rectangle(p2, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((820, 126), "B. Radical Entropy by Structural Context", fill=(226, 232, 240), font=f_sub)
    ctxs = sorted(slot_result["context_entropies"].keys())
    cx0, cy0, cx1, cy1 = 955, 180, 1520, 430
    row_h = max(28, (cy1 - cy0) // max(1, len(ctxs)))
    for i, ctx in enumerate(ctxs):
        info = slot_result["context_entropies"][ctx]
        val = info["entropy_bits"]
        bw = int((val / max_e) * (cx1 - cx0))
        ry = cy0 + i * row_h + 6
        col = _PALETTE[(i + 2) % len(_PALETTE)]
        draw.text((820, ry + 3), ctx, fill=(203, 213, 225), font=f_body)
        draw.rectangle((cx0, ry, cx0 + bw, ry + row_h - 14), fill=col)
        draw.text((cx0 + bw + 8, ry + 2), f"{val:.2f} b  (n={info['count']:,})", fill=(226, 232, 240), font=f_small)

    # Panel 3 (Bottom): Compact PFSA Slot Automaton Graph
    p3 = (40, 520, 1560, 920)
    draw.rounded_rectangle(p3, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text(
        (60, 536),
        (
            f"C. Reconstructed Compact Slot Automaton (PFSA)  |  "
            f"Kept edges: {dfa['num_kept_edges']}/{dfa['num_total_edges']}  |  "
            f"Monotonic left->right coverage: {dfa['monotonic_slot_coverage']*100:.1f}% "
            f"(vs {dfa['free_order_monotonic_coverage']*100:.1f}% free order)"
        ),
        fill=(226, 232, 240),
        font=f_sub,
    )

    nodes = dfa["node_order"]
    n_nodes = len(nodes)
    node_pos: Dict[str, Tuple[int, int]] = {}
    left_x, right_x = 125, 1475
    mid_y = 695
    for i, nd in enumerate(nodes):
        nx_i = int(left_x + (right_x - left_x) * (i / max(1, n_nodes - 1)))
        node_pos[nd] = (nx_i, mid_y)

    # Draw kept edges as curved quadratic Bezier arcs
    for edge in dfa["edges"]:
        if not edge["kept_in_compact_dfa"]:
            continue
        src, dst, prob = edge["src"], edge["dst"], edge["prob"]
        if src not in node_pos or dst not in node_pos:
            continue
        sx, sy = node_pos[src]
        dx, dy = node_pos[dst]
        width = max(1, int(round(1 + 7 * prob)))
        if src == dst:
            # Self-loop above node
            r_loop = 36
            draw.arc((sx - r_loop, sy - 92, sx + r_loop, sy - 20), start=120, end=60, fill=(251, 146, 60), width=width)
            draw.text((sx - 16, sy - 112), f"{prob:.2f}", fill=(251, 146, 60), font=f_small)
            continue
        si = nodes.index(src)
        di = nodes.index(dst)
        span = abs(di - si)
        if di > si:
            ctrl_y = mid_y - (42 + 28 * span) if span > 1 else mid_y - 22
            col = (52, 211, 153) if prob >= 0.2 else (94, 135, 145)
        else:
            ctrl_y = mid_y + (52 + 22 * span)
            col = (248, 113, 113)
        pts = []
        ctrl_x = 0.5 * (sx + dx)
        for t_i in range(25):
            t = t_i / 24.0
            px = (1 - t) ** 2 * sx + 2 * (1 - t) * t * ctrl_x + t ** 2 * dx
            py = (1 - t) ** 2 * sy + 2 * (1 - t) * t * ctrl_y + t ** 2 * dy
            pts.append((px, py))
        draw.line(pts, fill=col, width=width)
        # Only label strong non-overlapping adjacent forward edges
        if di == si + 1 and prob >= 0.12:
            mx, my = pts[12]
            draw.text((int(mx) - 14, int(my) - 18), f"{prob:.2f}", fill=(226, 232, 240), font=f_small)

    # Draw state nodes
    state_lookup = {s["state_id"]: s for s in dfa["states"]}
    for i, nd in enumerate(nodes):
        nx_i, ny_i = node_pos[nd]
        r = 34 if nd not in ("START", "END") else 28
        fill = (30, 41, 59)
        outline = (148, 163, 184) if nd in ("START", "END") else _PALETTE[i % len(_PALETTE)]
        draw.ellipse((nx_i - r, ny_i - r, nx_i + r, ny_i + r), fill=fill, outline=outline, width=3)
        tw = draw.textlength(nd, font=f_body)
        draw.text((nx_i - tw / 2, ny_i - 9), nd, fill=(241, 245, 249), font=f_body)
        if nd in state_lookup:
            st = state_lookup[nd]
            lbl1 = f"pos={st['mean_rel_pos']:.2f}  ({st['num_radicals']}r)"
            top_r = ",".join(e["radical"] for e in st["top_emissions"][:3])
            by_box = 842
            draw.rounded_rectangle((nx_i - 72, by_box, nx_i + 72, by_box + 48), radius=6, fill=(15, 23, 42), outline=outline, width=1)
            tw1 = draw.textlength(lbl1, font=f_small)
            tw2 = draw.textlength(top_r, font=f_small)
            draw.text((nx_i - tw1 / 2, by_box + 7), lbl1, fill=(203, 213, 225), font=f_small)
            draw.text((nx_i - tw2 / 2, by_box + 26), top_r, fill=outline, font=f_small)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def render_jsd_regime_plate(regime_result: Dict[str, Any], out_path: Path | str) -> Path:
    """Render reordered NxN JSD heatmap + 2D SVD spectral embedding scatter."""
    W, H = 1600, 860
    img = Image.new("RGB", (W, H), (14, 18, 27))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(28)
    f_sub = _load_font(18)
    f_small = _load_font(13)

    n = regime_result["n_pages"]
    draw.text((40, 24), f"{n}-Page Structural Regime & Dialect Phase Map (JSD)", fill=(241, 245, 249), font=f_title)
    subtitle = (
        f"Regimes discovered: {regime_result['num_regimes']}  |  "
        f"Modularity Q: {regime_result['modularity_q']:.3f}  |  "
        f"Mean JSD: {regime_result['mean_global_jsd']:.3f} b  |  "
        f"Adj-page same regime: {regime_result['adjacent_page_same_regime_frac']*100:.1f}%"
    )
    draw.text((40, 62), subtitle, fill=(148, 163, 184), font=f_sub)

    if n == 0:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out)
        return out

    # Panel A: Reordered JSD Heatmap
    hm_box = (40, 110, 790, 820)
    draw.rounded_rectangle(hm_box, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((60, 126), "A. Reordered JSD Matrix (Radical Bigrams + Slot Templates)", fill=(226, 232, 240), font=f_sub)

    jsd = np.asarray(regime_result["jsd_matrix_combined"], dtype=np.float64)
    order = regime_result["reordered_indices"]
    jsd_ord = jsd[np.ix_(order, order)]
    vmax = float(np.percentile(jsd_ord, 98)) if jsd_ord.size > 0 else 1.0
    vmax = max(vmax, 0.1)

    hm_size = 620
    hm_arr = np.zeros((n, n, 3), dtype=np.uint8)
    for i in range(n):
        for j in range(n):
            hm_arr[i, j] = _colormap_viridis_like(jsd_ord[i, j] / vmax)
    hm_img = Image.fromarray(hm_arr, mode="RGB").resize((hm_size, hm_size), Image.Resampling.NEAREST)
    hx, hy = 86, 168
    img.paste(hm_img, (hx, hy))

    # Regime color strips along left & top edges
    reg_ints = regime_result["regime_int"]
    reg_ord = [reg_ints[i] for i in order]
    px_per = hm_size / float(n)
    for k, rg in enumerate(reg_ord):
        col = _PALETTE[rg % len(_PALETTE)]
        y_a = int(hy + k * px_per)
        y_b = max(y_a + 1, int(hy + (k + 1) * px_per))
        x_a = int(hx + k * px_per)
        x_b = max(x_a + 1, int(hx + (k + 1) * px_per))
        draw.rectangle((hx - 14, y_a, hx - 3, y_b), fill=col)
        draw.rectangle((x_a, hy - 14, x_b, hy - 3), fill=col)
    draw.rectangle((hx, hy, hx + hm_size, hy + hm_size), outline=(100, 116, 139), width=1)

    # Colorbar legend
    for c_i in range(220):
        col = _colormap_viridis_like(c_i / 219.0)
        draw.line((hx + 200 + c_i, hy + hm_size + 14, hx + 200 + c_i, hy + hm_size + 26), fill=col)
    draw.text((hx + 140, hy + hm_size + 12), "0.00 b", fill=(148, 163, 184), font=f_small)
    draw.text((hx + 428, hy + hm_size + 12), f"{vmax:.2f} b", fill=(148, 163, 184), font=f_small)

    # Panel B: 2D SVD Spectral Embedding
    sp_box = (820, 110, 1560, 820)
    draw.rounded_rectangle(sp_box, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((840, 126), "B. SVD Spectral Embedding (PC1 vs PC2)", fill=(226, 232, 240), font=f_sub)

    coords = np.asarray(regime_result["spectral_coords"], dtype=np.float64)
    ve = regime_result["spectral_variance_explained"]
    sx0, sy0, sx1, sy1 = 875, 175, 1525, 655
    draw.rectangle((sx0, sy0, sx1, sy1), fill=(15, 20, 31), outline=(71, 85, 105), width=1)

    c1_min, c1_max = float(coords[:, 0].min()), float(coords[:, 0].max())
    c2_min, c2_max = float(coords[:, 1].min()), float(coords[:, 1].max())
    span1 = max(c1_max - c1_min, 1e-6)
    span2 = max(c2_max - c2_min, 1e-6)
    pad = 0.08
    for i in range(n):
        px = sx0 + int(((coords[i, 0] - c1_min) / span1 * (1 - 2 * pad) + pad) * (sx1 - sx0))
        py = sy1 - int(((coords[i, 1] - c2_min) / span2 * (1 - 2 * pad) + pad) * (sy1 - sy0))
        col = _PALETTE[reg_ints[i] % len(_PALETTE)]
        r = 6
        draw.ellipse((px - r, py - r, px + r, py + r), fill=col, outline=(15, 23, 42), width=1)
    pc1_v = ve[0] * 100 if len(ve) > 0 else 0.0
    pc2_v = ve[1] * 100 if len(ve) > 1 else 0.0
    draw.text((sx0 + 220, sy1 + 10), f"Spectral Dim 1 ({pc1_v:.1f}% var)", fill=(148, 163, 184), font=f_small)
    draw.text((sx0 + 10, sy0 + 8), f"Dim 2 ({pc2_v:.1f}%)", fill=(148, 163, 184), font=f_small)

    # Regime summary legend below scatter
    ly = sy1 + 42
    for rs in regime_result["regime_summaries"][:8]:
        gid = int(rs["regime_id"][1:])
        col = _PALETTE[gid % len(_PALETTE)]
        draw.rectangle((855, ly + 2, 871, ly + 16), fill=col)
        top_r = ",".join(x["radical"] for x in rs["top_enriched_radicals"][:4])
        txt = f"{rs['regime_id']}: {rs['n_pages']} pages, {rs['total_tokens']:,} tok | enriched: {top_r}"
        draw.text((882, ly), txt, fill=(226, 232, 240), font=f_small)
        ly += 22

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def render_mutation_cascade_plate(cascade_result: Dict[str, Any], out_path: Path | str) -> Path:
    """Render page-level Levenshtein z-score distribution and concrete mutation cascade strips."""
    W, H = 1600, 920
    img = Image.new("RGB", (W, H), (14, 18, 27))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(28)
    f_sub = _load_font(18)
    f_body = _load_font(15)
    f_small = _load_font(13)

    draw.text((40, 24), "Local Edit-Mutation Cascades (Levenshtein vs 1,000 Permutations)", fill=(241, 245, 249), font=f_title)
    subtitle = (
        f"Pages: {cascade_result['n_pages_tested']}  |  "
        f"Mean Seq z: {cascade_result['mean_seq_z']:.2f}  |  "
        f"Seq FDR<0.05: {cascade_result['n_pages_seq_fdr_lt_005']}/{cascade_result['n_pages_tested']}  |  "
        f"Mean Vert z: {cascade_result['mean_vert_z']:.2f}  |  "
        f"Vert FDR<0.05: {cascade_result['n_pages_vert_fdr_lt_005']}/{cascade_result['n_pages_vert_tested']}"
    )
    draw.text((40, 62), subtitle, fill=(148, 163, 184), font=f_sub)

    pages = cascade_result["per_page"]

    # Panel A: Histogram of Sequential & Vertical z-scores
    p1 = (40, 110, 810, 490)
    draw.rounded_rectangle(p1, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((60, 126), "A. Page-Level Edit-Distance z-Score Distribution", fill=(226, 232, 240), font=f_sub)

    seq_zs = np.array([p["seq_z"] for p in pages], dtype=np.float64) if pages else np.array([0.0])
    vert_zs = np.array([p["vert_z"] for p in pages if p["vert_z"] is not None], dtype=np.float64)
    z_min = min(-5.0, float(np.min(seq_zs)) - 0.5)
    z_max = max(4.0, float(np.max(seq_zs)) + 0.5)
    bins = np.linspace(z_min, z_max, 24)
    hist_seq, _ = np.histogram(seq_zs, bins=bins)
    hist_vert, _ = np.histogram(vert_zs, bins=bins) if vert_zs.size > 0 else (np.zeros_like(hist_seq), bins)
    h_max = max(int(hist_seq.max()), int(hist_vert.max()), 1)

    x0, y0, x1, y1 = 90, 175, 770, 425
    draw.line((x0, y1, x1, y1), fill=(100, 116, 139), width=2)
    bw = (x1 - x0) / float(len(hist_seq))
    for i in range(len(hist_seq)):
        bx0 = int(x0 + i * bw)
        bx1 = int(x0 + (i + 1) * bw) - 2
        h_s = int((hist_seq[i] / h_max) * (y1 - y0))
        h_v = int((hist_vert[i] / h_max) * (y1 - y0))
        if h_s > 0:
            draw.rectangle((bx0, y1 - h_s, bx1, y1), fill=(56, 189, 248))
        if h_v > 0:
            mid = (bx0 + bx1) // 2
            draw.rectangle((mid, y1 - h_v, bx1, y1), fill=(251, 146, 60))

    # Zero line
    zx = int(x0 + (0.0 - z_min) / (z_max - z_min) * (x1 - x0))
    draw.line((zx, y0, zx, y1), fill=(241, 245, 249), width=2)
    draw.text((zx + 6, y0), "z=0 (null)", fill=(241, 245, 249), font=f_small)
    draw.rectangle((100, 180, 114, 194), fill=(56, 189, 248))
    draw.text((122, 178), "Sequential adj.", fill=(226, 232, 240), font=f_small)
    draw.rectangle((100, 202, 114, 216), fill=(251, 146, 60))
    draw.text((122, 200), "Vertical column", fill=(226, 232, 240), font=f_small)
    draw.text((x0, y1 + 10), f"{z_min:.1f}", fill=(148, 163, 184), font=f_small)
    draw.text((x1 - 30, y1 + 10), f"{z_max:.1f}", fill=(148, 163, 184), font=f_small)
    draw.text((x0 + 220, y1 + 26), "z-score (negative = mutation clustering)", fill=(148, 163, 184), font=f_small)

    # Panel B: Per-page z-score profile across scan index
    p2 = (840, 110, 1560, 490)
    draw.rounded_rectangle(p2, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((860, 126), "B. Sequential Edit z-Score Along Codex Sequence", fill=(226, 232, 240), font=f_sub)
    px0, py0, px1, py1 = 900, 175, 1525, 425
    for zt in (0.0, -5.0, -10.0):
        if z_min <= zt <= z_max:
            zyt = int(py1 - (zt - z_min) / (z_max - z_min) * (py1 - py0))
            draw.line((px0, zyt, px1, zyt), fill=(100, 116, 139) if zt == 0.0 else (45, 58, 78), width=1)
            draw.text((855, zyt - 7), f"{zt:.0f}", fill=(148, 163, 184), font=f_small)
    for idx, p in enumerate(pages):
        px = int(px0 + (idx / max(1, len(pages) - 1)) * (px1 - px0))
        py = int(py1 - (min(z_max, max(z_min, p["seq_z"])) - z_min) / (z_max - z_min) * (py1 - py0))
        col = (248, 113, 113) if p["seq_q_fdr"] < 0.05 else (56, 189, 248)
        draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=col)
    draw.text((px0, py1 + 12), pages[0]["scan_id"] if pages else "", fill=(148, 163, 184), font=f_small)
    draw.text((px1 - 40, py1 + 12), pages[-1]["scan_id"] if pages else "", fill=(148, 163, 184), font=f_small)
    draw.ellipse((1340, 182, 1348, 190), fill=(248, 113, 113))
    draw.text((1356, 178), "FDR q < 0.05", fill=(248, 113, 113), font=f_small)

    # Panel C: Concrete Mutation Cascade Strips
    p3 = (40, 520, 1560, 885)
    draw.rounded_rectangle(p3, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((60, 536), "C. Concrete Adjacent Edit-Mutation Cascade Examples", fill=(226, 232, 240), font=f_sub)

    display_examples = []
    for psid, clist in cascade_result.get("priority_scan_cascades", {}).items():
        if clist:
            display_examples.append({"scan_id": psid, "label": "priority", "cascade": clist[0]})
    for ex in cascade_result.get("top_cascade_examples", []):
        if len(display_examples) >= 5:
            break
        if any(d["scan_id"] == ex["scan_id"] for d in display_examples):
            continue
        display_examples.append({"scan_id": ex["scan_id"], "label": f"z={ex['seq_z']:.2f}", "cascade": ex["cascade"]})

    ry = 582
    if not display_examples:
        draw.text((65, ry), "No contiguous runs of >=3 adjacent tokens with edit distance <= 2 found.", fill=(148, 163, 184), font=f_body)
    for item in display_examples[:5]:
        cas = item["cascade"]
        draw.text((62, ry + 8), f"{item['scan_id']} L{cas['line_idx']} ({item['label']}):", fill=(251, 146, 60), font=f_body)
        cx = 265
        toks = cas["tokens"][:6]
        for ti, tok in enumerate(toks):
            txt = tok["token_str"]
            tw = int(draw.textlength(txt, font=f_small)) + 20
            draw.rounded_rectangle((cx, ry, cx + tw, ry + 34), radius=6, fill=(30, 41, 59), outline=(52, 211, 153), width=2)
            draw.text((cx + 10, ry + 9), txt, fill=(241, 245, 249), font=f_small)
            cx += tw + 8
            if ti < len(toks) - 1:
                d_val = cas["step_distances"][ti]
                draw.text((cx, ry + 9), f"-d={d_val}->", fill=(148, 163, 184), font=f_small)
                cx += 48
            if cx > 1490:
                break
        ry += 56

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
