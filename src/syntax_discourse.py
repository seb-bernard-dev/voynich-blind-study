#!/usr/bin/env python3
"""
Unsupervised Distributional Syntax, Part-of-Speech Induction,
Agreement vs. State-Transformation Resolution & Discourse Grammar.

Purely empirical, corpus-internal analysis operating on:
  - data/lang/corpus.json
  - data/lang/morphology.json
  - (optional) data/lang/alphabet.json

Outputs (atomic writes):
  - data/lang/syntax.json
  - data/lang/plates/syntax_pos_grammar.png
  - data/lang/plates/syntax_discourse_schema.png
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import linalg, optimize, special, stats


# ---------------------------------------------------------------------------
# Atomic IO & deterministic helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)


def atomic_save_image(path: Path, img: Image.Image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    img.save(tmp_path, format="PNG")
    os.replace(tmp_path, path)


def levenshtein_bounded(a: str, b: str, max_dist: int = 3) -> int:
    """Fast Levenshtein distance returning max_dist + 1 if distance exceeds bound."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if abs(la - lb) > max_dist:
        return max_dist + 1
    if la > lb:
        a, b = b, a
        la, lb = lb, la
    prev = list(range(la + 1))
    for j in range(1, lb + 1):
        bj = b[j - 1]
        curr = [j] + [0] * la
        row_min = j
        for i in range(1, la + 1):
            cost = 0 if a[i - 1] == bj else 1
            val = min(prev[i] + 1, curr[i - 1] + 1, prev[i - 1] + cost)
            curr[i] = val
            if val < row_min:
                row_min = val
        if row_min > max_dist:
            return max_dist + 1
        prev = curr
    return prev[la] if prev[la] <= max_dist else max_dist + 1


def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    ranked = np.asarray([p_values[i] for i in order], dtype=np.float64)
    q_ranked = np.empty(m, dtype=np.float64)
    running = 1.0
    for idx in range(m - 1, -1, -1):
        rank = idx + 1
        val = ranked[idx] * m / rank
        running = min(running, val)
        q_ranked[idx] = running
    q_vals = np.empty(m, dtype=np.float64)
    q_vals[order] = np.clip(q_ranked, 0.0, 1.0)
    return [float(x) for x in q_vals]


def shannon_entropy(counts: Sequence[float]) -> float:
    arr = np.asarray(counts, dtype=np.float64)
    total = arr.sum()
    if total <= 0:
        return 0.0
    p = arr[arr > 0] / total
    return float(-np.sum(p * np.log2(p)))


# ---------------------------------------------------------------------------
# Corpus flattening & parse normalization
# ---------------------------------------------------------------------------

def normalize_parse(raw: Optional[Dict[str, Any]], word: str) -> Dict[str, Any]:
    if not raw:
        return {
            "prefix": "",
            "root": word,
            "gallows_infix": None,
            "multiplicity": 1,
            "suffix": "",
            "stem": word,
        }
    prefix = str(raw.get("prefix") or "")
    suffix = str(raw.get("suffix") or "")
    root = str(raw.get("root") or "")
    stem = str(raw.get("stem") or "")
    if not root:
        root = stem if stem else word
    if not stem:
        stem = root
    gal = raw.get("gallows_infix")
    gal = str(gal) if gal else None
    mult = int(raw.get("multiplicity") or 1)
    return {
        "prefix": prefix,
        "root": root,
        "gallows_infix": gal,
        "multiplicity": mult,
        "suffix": suffix,
        "stem": stem,
    }


def extract_corpus_structures(
    corpus: Dict[str, Any],
    morphology: Dict[str, Any],
) -> Dict[str, Any]:
    """Flatten corpus into typed lines, paragraphs, and normalized word stats."""
    raw_parses = morphology.get("word_parses", {})
    pages = corpus.get("pages", {})

    lines: List[Dict[str, Any]] = []
    paragraphs: List[Dict[str, Any]] = []
    word_freq: Counter = Counter()
    word_pos_stats: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "count": 0,
            "para_init": 0,
            "line_init": 0,
            "line_final": 0,
            "diagram_label": 0,
            "polar_ring": 0,
            "body_tokens": 0,
            "multi_tok_lines": 0,
            "rel_pos_sum": 0.0,
            "genres": Counter(),
            "pages": set(),
        }
    )

    page_ids = sorted(pages.keys())
    for pid in page_ids:
        pinfo = pages[pid]
        genre = str(pinfo.get("genre") or "unknown")
        quill = str(pinfo.get("quill") or "unknown")
        p_lines = pinfo.get("lines", [])
        current_para: Optional[List[int]] = None

        for local_i, linfo in enumerate(p_lines):
            raw_words = linfo.get("words", [])
            toks = []
            for w in raw_words:
                txt = str(w.get("text") or "").strip()
                if not txt:
                    continue
                toks.append(w)
            if not toks:
                continue

            context = str(linfo.get("context") or "paragraph")
            line_idx = int(linfo.get("line_idx", local_i))
            n_tok = len(toks)
            texts = [str(w["text"]).strip() for w in toks]
            is_para_start = any(bool(w.get("is_para_init", False)) for w in toks[:1])
            global_line_id = len(lines)

            line_rec = {
                "global_line_id": global_line_id,
                "page_id": pid,
                "genre": genre,
                "quill": quill,
                "line_idx": line_idx,
                "context": context,
                "words": texts,
                "is_para_init": is_para_start,
                "line_len": n_tok,
                "raw_words": toks,
            }
            lines.append(line_rec)

            # Paragraph grouping (paragraph context only)
            if context == "paragraph":
                if current_para is None or is_para_start:
                    if current_para:
                        paragraphs.append({
                            "para_id": len(paragraphs),
                            "page_id": pid,
                            "genre": genre,
                            "quill": quill,
                            "line_ids": current_para,
                        })
                    current_para = [global_line_id]
                else:
                    current_para.append(global_line_id)
            else:
                if current_para:
                    paragraphs.append({
                        "para_id": len(paragraphs),
                        "page_id": pid,
                        "genre": genre,
                        "quill": quill,
                        "line_ids": current_para,
                    })
                    current_para = None

            # Update per-word distributional counts
            for pos_i, w in enumerate(toks):
                txt = texts[pos_i]
                word_freq[txt] += 1
                st = word_pos_stats[txt]
                st["count"] += 1
                st["genres"][genre] += 1
                st["pages"].add(pid)
                if bool(w.get("is_para_init", False)) or (pos_i == 0 and is_para_start):
                    st["para_init"] += 1
                if context == "diagram_label":
                    st["diagram_label"] += 1
                elif context == "polar_ring":
                    st["polar_ring"] += 1
                    st["body_tokens"] += 1
                    if n_tok >= 2:
                        st["multi_tok_lines"] += 1
                        if pos_i == 0:
                            st["line_init"] += 1
                        if pos_i == n_tok - 1:
                            st["line_final"] += 1
                        st["rel_pos_sum"] += pos_i / (n_tok - 1)
                else:
                    st["body_tokens"] += 1
                    if n_tok >= 2:
                        st["multi_tok_lines"] += 1
                        if pos_i == 0:
                            st["line_init"] += 1
                        if pos_i == n_tok - 1:
                            st["line_final"] += 1
                        st["rel_pos_sum"] += pos_i / (n_tok - 1)
                    else:
                        st["rel_pos_sum"] += 0.5

        if current_para:
            paragraphs.append({
                "para_id": len(paragraphs),
                "page_id": pid,
                "genre": genre,
                "quill": quill,
                "line_ids": current_para,
            })

    # Normalize parses for every unique word
    vocab = sorted(word_freq.keys())
    parses: Dict[str, Dict[str, Any]] = {
        w: normalize_parse(raw_parses.get(w), w) for w in vocab
    }

    return {
        "lines": lines,
        "paragraphs": paragraphs,
        "word_freq": word_freq,
        "word_pos_stats": word_pos_stats,
        "vocab": vocab,
        "parses": parses,
        "total_tokens": int(sum(word_freq.values())),
        "n_pages": len(page_ids),
    }


# ---------------------------------------------------------------------------
# K-means++ and Silhouette in pure NumPy/SciPy
# ---------------------------------------------------------------------------

def kmeans_plus_plus(
    X: np.ndarray,
    k: int,
    n_init: int = 25,
    max_iter: int = 120,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """Deterministic multi-restart k-means++ returning (labels, centers, inertia)."""
    n, d = X.shape
    k = min(k, n)
    rng = np.random.default_rng(seed)
    best_inertia = float("inf")
    best_labels = np.zeros(n, dtype=np.int32)
    best_centers = np.zeros((k, d), dtype=np.float64)

    for _ in range(n_init):
        # k-means++ initialization
        centers = np.empty((k, d), dtype=np.float64)
        first_idx = int(rng.integers(0, n))
        centers[0] = X[first_idx]
        closest_sq = np.sum((X - centers[0]) ** 2, axis=1)
        for c_i in range(1, k):
            total_sq = float(closest_sq.sum())
            if total_sq <= 1e-12:
                idx = int(rng.integers(0, n))
            else:
                probs = closest_sq / total_sq
                idx = int(rng.choice(n, p=probs))
            centers[c_i] = X[idx]
            new_sq = np.sum((X - centers[c_i]) ** 2, axis=1)
            closest_sq = np.minimum(closest_sq, new_sq)

        labels = np.zeros(n, dtype=np.int32)
        for _it in range(max_iter):
            # Squared Euclidean distances via (x-c)^2 = x^2 + c^2 - 2xc
            x_norm = np.sum(X * X, axis=1, keepdims=True)
            c_norm = np.sum(centers * centers, axis=1, keepdims=True).T
            dists = np.maximum(0.0, x_norm + c_norm - 2.0 * (X @ centers.T))
            new_labels = np.argmin(dists, axis=1).astype(np.int32)
            if np.array_equal(new_labels, labels) and _it > 0:
                break
            labels = new_labels
            for c_i in range(k):
                mask = labels == c_i
                if np.any(mask):
                    centers[c_i] = X[mask].mean(axis=0)
                else:
                    # Re-seed empty cluster to farthest point
                    min_d = np.min(dists, axis=1)
                    centers[c_i] = X[int(np.argmax(min_d))]

        x_norm = np.sum(X * X, axis=1, keepdims=True)
        c_norm = np.sum(centers * centers, axis=1, keepdims=True).T
        dists = np.maximum(0.0, x_norm + c_norm - 2.0 * (X @ centers.T))
        inertia = float(np.sum(dists[np.arange(n), labels]))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels.copy()
            best_centers = centers.copy()

    return best_labels, best_centers, best_inertia


def silhouette_score_fast(
    X: np.ndarray,
    labels: np.ndarray,
    max_samples: int = 1200,
    seed: int = 42,
) -> float:
    """Mean cosine silhouette score (subsampled cleanly if n > max_samples)."""
    n = X.shape[0]
    uniq = np.unique(labels)
    if len(uniq) < 2 or n <= len(uniq):
        return 0.0
    if n > max_samples:
        rng = np.random.default_rng(seed)
        idx = rng.choice(n, size=max_samples, replace=False)
        Xs = X[idx]
        ls = labels[idx]
    else:
        Xs = X
        ls = labels

    # L2-normalize for cosine distance
    norms = np.linalg.norm(Xs, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    Xn = Xs / norms
    dist = np.clip(1.0 - (Xn @ Xn.T), 0.0, 2.0)

    ns = Xs.shape[0]
    scores = np.zeros(ns, dtype=np.float64)
    cluster_masks = {int(c): (ls == c) for c in np.unique(ls)}
    for i in range(ns):
        ci = int(ls[i])
        own = cluster_masks[ci]
        own_cnt = int(own.sum())
        if own_cnt <= 1:
            scores[i] = 0.0
            continue
        a_i = float(dist[i, own].sum() / (own_cnt - 1))
        b_i = float("inf")
        for c, mask in cluster_masks.items():
            if c == ci:
                continue
            d_mean = float(dist[i, mask].mean())
            if d_mean < b_i:
                b_i = d_mean
        denom = max(a_i, b_i)
        scores[i] = (b_i - a_i) / denom if denom > 1e-12 else 0.0
    return float(np.mean(scores))


def build_ppmi_svd(
    rows: int,
    cols: int,
    cooc: Dict[Tuple[int, int], int],
    n_dims: int = 16,
) -> np.ndarray:
    """Compute PPMI-weighted matrix and return left SVD embedding (rows x k)."""
    if rows == 0 or cols == 0 or not cooc:
        return np.zeros((rows, 1), dtype=np.float64)
    mat = np.zeros((rows, cols), dtype=np.float64)
    for (r, c), v in cooc.items():
        mat[r, c] += v
    total = mat.sum()
    if total <= 0:
        return np.zeros((rows, 1), dtype=np.float64)
    row_sums = mat.sum(axis=1, keepdims=True)
    col_sums = mat.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log2((mat * total) / (row_sums * col_sums))
    pmi = np.where(np.isfinite(pmi) & (pmi > 0.0), pmi, 0.0)
    k = min(n_dims, max(1, min(rows, cols) - 1))
    U, S, _ = linalg.svd(pmi, full_matrices=False)
    emb = U[:, :k] * np.sqrt(np.maximum(S[:k], 0.0))[None, :]
    # Row-wise L2 normalization prevents frequency domination
    norms = np.linalg.norm(emb, axis=1, keepdims=True)
    emb = np.where(norms > 1e-10, emb / np.where(norms > 1e-10, norms, 1.0), 0.0)
    return emb


# ---------------------------------------------------------------------------
# Task 1: Unsupervised Part-of-Speech (Word-Class) Induction
# ---------------------------------------------------------------------------

ROLE_TEMPLATES = [
    "Topic/Header Initiator",
    "Operational Prefixed Predicate",
    "Core Entity/Ingredient Nominal",
    "Relational/Container Nominal",
    "Linking Particle/Operator",
    "Line-Final Cadence Closer",
    "Citation Label Nominal",
    "Clause-Initial Frame Marker",
]


def _score_cluster_roles(profiles: List[Dict[str, float]]) -> List[str]:
    """Uniquely match K clusters to descriptive structural role titles via Hungarian assignment."""
    k = len(profiles)
    def zcol(key: str) -> np.ndarray:
        vals = np.array([p[key] for p in profiles], dtype=np.float64)
        sd = vals.std()
        return (vals - vals.mean()) / sd if sd > 1e-9 else np.zeros_like(vals)

    z_para = zcol("para_init_rate")
    z_linit = zcol("line_init_rate")
    z_lfin = zcol("line_final_rate")
    z_dlab = zcol("diagram_label_rate")
    z_pref = zcol("prefixed_rate")
    z_suff = zcol("suffixed_rate")
    z_bare = zcol("bare_rate")
    z_len = zcol("mean_word_len")
    z_freq = zcol("log_mean_freq")
    z_ent = zcol("mean_context_entropy")
    z_gal = zcol("gallows_infix_rate")
    z_polar = zcol("polar_ring_rate")
    z_mid = -np.abs(np.array([p["mean_rel_pos"] for p in profiles]) - 0.5)
    sd_mid = z_mid.std()
    z_mid = (z_mid - z_mid.mean()) / sd_mid if sd_mid > 1e-9 else np.zeros_like(z_mid)

    # Affinity matrix: k clusters x len(ROLE_TEMPLATES) roles
    # Order matches ROLE_TEMPLATES
    aff = np.zeros((k, len(ROLE_TEMPLATES)), dtype=np.float64)
    # 0: Topic/Header Initiator
    aff[:, 0] = 2.4 * z_para + 1.1 * z_linit + 0.6 * z_gal + 0.4 * z_len - 0.7 * z_lfin
    # 1: Operational Prefixed Predicate
    aff[:, 1] = 2.0 * z_pref + 0.8 * z_mid + 0.5 * z_freq - 0.8 * z_dlab - 0.6 * z_lfin
    # 2: Core Entity/Ingredient Nominal
    aff[:, 2] = 1.4 * z_bare + 0.7 * z_len + 0.6 * z_mid + 0.4 * z_polar - 0.8 * z_lfin - 0.5 * z_dlab
    # 3: Relational/Container Nominal
    aff[:, 3] = 1.2 * z_suff + 0.7 * z_pref + 0.5 * z_len - 0.6 * z_ent - 0.5 * z_para - 0.5 * z_dlab
    # 4: Linking Particle/Operator
    aff[:, 4] = 1.8 * z_freq + 1.4 * z_ent - 1.3 * z_len + 0.8 * z_bare - 0.7 * z_dlab - 0.5 * z_para
    # 5: Line-Final Cadence Closer
    aff[:, 5] = 2.6 * z_lfin + 0.9 * z_suff - 0.9 * z_linit - 0.7 * z_para
    # 6: Citation Label Nominal
    aff[:, 6] = 2.8 * z_dlab + 0.6 * z_polar - 0.7 * z_para - 0.5 * z_freq
    # 7: Clause-Initial Frame Marker
    aff[:, 7] = 2.3 * z_linit - 0.5 * z_para + 0.5 * z_pref - 0.9 * z_lfin - 0.6 * z_dlab

    # If k <= 7, restrict to first 7 primary roles unless diagram labels absent
    n_roles = min(len(ROLE_TEMPLATES), max(k, 7))
    if k == 6:
        # Check if diagram labels actually exist; otherwise drop Citation Label
        has_dlab = max(p["diagram_label_rate"] for p in profiles) > 0.02
        if has_dlab:
            cand_indices = [0, 1, 2, 4, 5, 6]
        else:
            cand_indices = [0, 1, 2, 3, 4, 5]
    elif k == 7:
        has_dlab = max(p["diagram_label_rate"] for p in profiles) > 0.02
        if has_dlab:
            cand_indices = [0, 1, 2, 3, 4, 5, 6]
        else:
            cand_indices = [0, 1, 2, 3, 4, 5, 7]
    else:
        cand_indices = list(range(len(ROLE_TEMPLATES)))

    sub_aff = aff[:, cand_indices]
    row_ind, col_ind = optimize.linear_sum_assignment(-sub_aff)
    titles = [""] * k
    for r, c in zip(row_ind, col_ind):
        titles[r] = ROLE_TEMPLATES[cand_indices[c]]
    return titles


def induce_pos_classes(
    data: Dict[str, Any],
    k_candidates: Sequence[int] = (6, 7, 8),
    fixed_k: Optional[int] = None,
    min_core_freq: int = 3,
    svd_dims: int = 16,
    top_affixes: int = 14,
    seed: int = 42,
) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any], Dict[str, Any]]:
    """Induce 6-8 functional POS classes from distributional + morphological + positional cues."""
    lines = data["lines"]
    vocab = data["vocab"]
    word_freq = data["word_freq"]
    word_pos_stats = data["word_pos_stats"]
    parses = data["parses"]

    # Determine core clustering vocabulary (adaptive for tiny synthetic corpora)
    core_vocab = [w for w in vocab if word_freq[w] >= min_core_freq]
    if len(core_vocab) < 24:
        core_vocab = [w for w in vocab if word_freq[w] >= 1]
    core_idx = {w: i for i, w in enumerate(core_vocab)}
    n_core = len(core_vocab)

    # Context vocabulary (top context tokens plus BOS/EOS markers)
    ctx_words = [w for w, _ in word_freq.most_common(400)]
    ctx_map = {w: i for i, w in enumerate(ctx_words)}
    bos_id = len(ctx_words)
    eos_id = len(ctx_words) + 1
    n_ctx = len(ctx_words) + 2

    left_cooc: Dict[Tuple[int, int], int] = defaultdict(int)
    right_cooc: Dict[Tuple[int, int], int] = defaultdict(int)
    word_left_counts: Dict[str, Counter] = defaultdict(Counter)
    word_right_counts: Dict[str, Counter] = defaultdict(Counter)

    for line in lines:
        words = line["words"]
        if line["context"] == "diagram_label" and len(words) == 1:
            continue
        n = len(words)
        for i, w in enumerate(words):
            lw = words[i - 1] if i > 0 else "<BOS>"
            rw = words[i + 1] if i + 1 < n else "<EOS>"
            word_left_counts[w][lw] += 1
            word_right_counts[w][rw] += 1
            if w in core_idx:
                ri = core_idx[w]
                lc = bos_id if i == 0 else ctx_map.get(lw)
                rc = eos_id if i + 1 == n else ctx_map.get(rw)
                if lc is not None:
                    left_cooc[(ri, lc)] += 1
                if rc is not None:
                    right_cooc[(ri, rc)] += 1

    left_emb = build_ppmi_svd(n_core, n_ctx, left_cooc, n_dims=svd_dims)
    right_emb = build_ppmi_svd(n_core, n_ctx, right_cooc, n_dims=svd_dims)

    # Top prefixes & suffixes across corpus tokens
    pref_counts: Counter = Counter()
    suff_counts: Counter = Counter()
    for w, cnt in word_freq.items():
        p = parses[w]["prefix"]
        s = parses[w]["suffix"]
        if p:
            pref_counts[p] += cnt
        if s:
            suff_counts[s] += cnt
    top_prefs = [p for p, _ in pref_counts.most_common(top_affixes)]
    top_suffs = [s for s, _ in suff_counts.most_common(top_affixes)]
    pref_map = {p: i for i, p in enumerate(top_prefs)}
    suff_map = {s: i for i, s in enumerate(top_suffs)}

    def affix_pos_vec(w: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        pvec = np.zeros(len(top_prefs) + 1, dtype=np.float64)
        svec = np.zeros(len(top_suffs) + 1, dtype=np.float64)
        pr = parses[w]["prefix"]
        su = parses[w]["suffix"]
        pvec[pref_map[pr] if pr in pref_map else len(top_prefs)] = 1.0 if pr else 0.0
        svec[suff_map[su] if su in suff_map else len(top_suffs)] = 1.0 if su else 0.0
        if not pr:
            pvec[len(top_prefs)] = 0.0
        st = word_pos_stats[w]
        cnt = max(st["count"], 1)
        mt = max(st["multi_tok_lines"], 1)
        # Mild Laplace smoothing for stability across low-count words
        para_r = (st["para_init"] + 0.1) / (cnt + 1.0)
        linit_r = (st["line_init"] + 0.15) / (mt + 1.0)
        lfin_r = (st["line_final"] + 0.15) / (mt + 1.0)
        dlab_r = (st["diagram_label"] + 0.05) / (cnt + 1.0)
        pos_vec = np.array([para_r, linit_r, lfin_r, dlab_r], dtype=np.float64)
        return pvec, svec, pos_vec

    pref_mat = np.vstack([affix_pos_vec(w)[0] for w in core_vocab])
    suff_mat = np.vstack([affix_pos_vec(w)[1] for w in core_vocab])
    pos_mat = np.vstack([affix_pos_vec(w)[2] for w in core_vocab])

    # Standardize positional columns so rare events (e.g. para_init, diagram_label) carry balanced weight
    pos_mean = pos_mat.mean(axis=0, keepdims=True)
    pos_std = np.where(pos_mat.std(axis=0, keepdims=True) > 1e-6, pos_mat.std(axis=0, keepdims=True), 1.0)
    pos_z = np.clip((pos_mat - pos_mean) / pos_std, -3.5, 4.5)

    def block_scale(mat: np.ndarray, target_rms: float) -> np.ndarray:
        rms = float(np.sqrt(np.mean(mat * mat)))
        return mat * (target_rms / rms) if rms > 1e-9 else mat

    # Balanced multimodal distributional representation
    feat_core = np.hstack([
        block_scale(left_emb, 1.05),
        block_scale(right_emb, 1.05),
        block_scale(pref_mat, 0.90),
        block_scale(suff_mat, 0.90),
        block_scale(pos_z, 1.25),
    ])

    # Final joint SVD smoothing
    joint_d = min(20, max(2, min(feat_core.shape) - 1))
    U_j, S_j, _ = linalg.svd(feat_core, full_matrices=False)
    Z_core = U_j[:, :joint_d] * np.sqrt(np.maximum(S_j[:joint_d], 0.0))[None, :]
    z_norms = np.linalg.norm(Z_core, axis=1, keepdims=True)
    Z_core = np.where(z_norms > 1e-10, Z_core / np.where(z_norms > 1e-10, z_norms, 1.0), 0.0)

    # Select optimal K in k_candidates via cosine silhouette
    if fixed_k is not None:
        best_k = fixed_k
        best_labels, best_centers, _ = kmeans_plus_plus(Z_core, best_k, n_init=25, seed=seed)
        best_sil = silhouette_score_fast(Z_core, best_labels, seed=seed)
        k_scores = {best_k: round(best_sil, 4)}
    else:
        best_k = int(k_candidates[0])
        best_sil = -2.0
        best_labels = np.zeros(n_core, dtype=np.int32)
        best_centers = np.zeros((best_k, joint_d), dtype=np.float64)
        k_scores = {}
        for kc in k_candidates:
            if kc >= n_core:
                continue
            labs, ctrs, _ = kmeans_plus_plus(Z_core, kc, n_init=25, seed=seed + kc)
            sil = silhouette_score_fast(Z_core, labs, seed=seed)
            k_scores[int(kc)] = round(sil, 4)
            # Small tie-break preference toward 7 classes when silhouettes are nearly tied
            adj_sil = sil + (0.008 if kc == 7 else 0.0)
            if adj_sil > best_sil:
                best_sil = adj_sil
                best_k = int(kc)
                best_labels = labs
                best_centers = ctrs
        best_sil = k_scores.get(best_k, best_sil)

    # Compute cluster confidence for core words
    c_x2 = np.sum(Z_core * Z_core, axis=1, keepdims=True)
    c_c2 = np.sum(best_centers * best_centers, axis=1, keepdims=True).T
    d2_core = np.maximum(0.0, c_x2 + c_c2 - 2.0 * (Z_core @ best_centers.T))
    # Temperature-scaled softmax probability of assigned cluster
    temp = max(float(np.median(np.min(d2_core, axis=1))) * 0.65, 0.08)
    probs_core = special.softmax(-d2_core / temp, axis=1)

    # Build auxiliary affix+position prototypes to classify rare/hapax words
    aux_core = np.hstack([
        block_scale(pref_mat, 1.0),
        block_scale(suff_mat, 1.0),
        block_scale(pos_z, 1.2),
    ])
    aux_centers = np.zeros((best_k, aux_core.shape[1]), dtype=np.float64)
    for c_i in range(best_k):
        mask = best_labels == c_i
        if np.any(mask):
            aux_centers[c_i] = aux_core[mask].mean(axis=0)

    pref_scale = float(np.sqrt(np.mean(pref_mat * pref_mat)))
    suff_scale = float(np.sqrt(np.mean(suff_mat * suff_mat)))
    pos_scale = float(np.sqrt(np.mean(pos_z * pos_z)))

    # Map every word to raw cluster index + confidence
    word_cluster: Dict[str, Tuple[int, float, bool]] = {}
    for w in vocab:
        if w in core_idx:
            ri = core_idx[w]
            cid = int(best_labels[ri])
            conf = float(probs_core[ri, cid])
            word_cluster[w] = (cid, round(min(max(conf, 0.15), 0.999), 4), True)
        else:
            pv, sv, posv = affix_pos_vec(w)
            pv_s = pv * (1.0 / pref_scale) if pref_scale > 1e-9 else pv
            sv_s = sv * (1.0 / suff_scale) if suff_scale > 1e-9 else sv
            posv_z = np.clip((posv - pos_mean[0]) / pos_std[0], -3.5, 4.5)
            posv_s = posv_z * (1.2 / pos_scale) if pos_scale > 1e-9 else posv_z
            vec = np.hstack([pv_s, sv_s, posv_s])
            d2 = np.sum((aux_centers - vec[None, :]) ** 2, axis=1)
            cid = int(np.argmin(d2))
            temp_a = max(float(np.median(d2)) * 0.55, 0.25)
            pr_a = special.softmax(-d2 / temp_a)
            # Slightly attenuate confidence for low-frequency inferred words
            conf = float(pr_a[cid]) * (0.78 if word_freq[w] == 2 else 0.65)
            word_cluster[w] = (cid, round(min(max(conf, 0.10), 0.92), 4), False)

    # Profile each cluster across the FULL corpus
    raw_profiles = []
    cluster_members: List[List[str]] = [[] for _ in range(best_k)]
    for w in vocab:
        cluster_members[word_cluster[w][0]].append(w)

    for c_i in range(best_k):
        members = cluster_members[c_i]
        tot_tok = sum(word_freq[w] for w in members)
        denom = max(tot_tok, 1)
        mt_sum = sum(word_pos_stats[w]["multi_tok_lines"] for w in members)
        mt_den = max(mt_sum, 1)
        para_r = sum(word_pos_stats[w]["para_init"] for w in members) / denom
        linit_r = sum(word_pos_stats[w]["line_init"] for w in members) / mt_den
        lfin_r = sum(word_pos_stats[w]["line_final"] for w in members) / mt_den
        dlab_r = sum(word_pos_stats[w]["diagram_label"] for w in members) / denom
        polar_r = sum(word_pos_stats[w]["polar_ring"] for w in members) / denom
        pref_r = sum(word_freq[w] for w in members if parses[w]["prefix"]) / denom
        suff_r = sum(word_freq[w] for w in members if parses[w]["suffix"]) / denom
        bare_r = sum(
            word_freq[w] for w in members if not parses[w]["prefix"] and not parses[w]["suffix"]
        ) / denom
        gal_r = sum(word_freq[w] for w in members if parses[w]["gallows_infix"]) / denom
        mean_len = sum(len(w) * word_freq[w] for w in members) / denom
        mean_rel = sum(word_pos_stats[w]["rel_pos_sum"] for w in members) / denom
        mean_freq = tot_tok / max(len(members), 1)

        ent_vals = []
        ent_wts = []
        for w in members:
            lw_ent = shannon_entropy(list(word_left_counts[w].values()))
            rw_ent = shannon_entropy(list(word_right_counts[w].values()))
            ent_vals.append(0.5 * (lw_ent + rw_ent))
            ent_wts.append(word_freq[w])
        mean_ent = float(np.average(ent_vals, weights=ent_wts)) if ent_vals and sum(ent_wts) > 0 else 0.0

        pref_top = Counter()
        suff_top = Counter()
        genre_top = Counter()
        for w in members:
            if parses[w]["prefix"]:
                pref_top[parses[w]["prefix"]] += word_freq[w]
            if parses[w]["suffix"]:
                suff_top[parses[w]["suffix"]] += word_freq[w]
            genre_top.update(word_pos_stats[w]["genres"])

        raw_profiles.append({
            "raw_id": c_i,
            "n_types": len(members),
            "n_tokens": int(tot_tok),
            "token_share": float(tot_tok / max(data["total_tokens"], 1)),
            "para_init_rate": float(para_r),
            "line_init_rate": float(linit_r),
            "line_final_rate": float(lfin_r),
            "diagram_label_rate": float(dlab_r),
            "polar_ring_rate": float(polar_r),
            "prefixed_rate": float(pref_r),
            "suffixed_rate": float(suff_r),
            "bare_rate": float(bare_r),
            "gallows_infix_rate": float(gal_r),
            "mean_word_len": float(mean_len),
            "mean_rel_pos": float(mean_rel),
            "mean_freq": float(mean_freq),
            "log_mean_freq": float(math.log1p(mean_freq)),
            "mean_context_entropy": float(mean_ent),
            "top_words": [
                {"text": w, "freq": int(word_freq[w])}
                for w in sorted(members, key=lambda x: (-word_freq[x], x))[:12]
            ],
            "top_prefixes": [{"prefix": p, "count": int(c)} for p, c in pref_top.most_common(5)],
            "top_suffixes": [{"suffix": s, "count": int(c)} for s, c in suff_top.most_common(5)],
            "genre_share": {
                g: round(c / denom, 4) for g, c in genre_top.most_common(6)
            },
        })

    # Assign descriptive titles cleanly via Hungarian matching
    titles = _score_cluster_roles(raw_profiles)
    for prof, title in zip(raw_profiles, titles):
        prof["pos_title"] = title

    # Sort POS_1..POS_k consistently by structural role order (then token share)
    role_rank = {t: i for i, t in enumerate(ROLE_TEMPLATES)}
    ordered_profiles = sorted(raw_profiles, key=lambda p: (role_rank.get(p["pos_title"], 99), -p["n_tokens"]))

    raw_to_pos_id: Dict[int, str] = {}
    pos_id_to_title: Dict[str, str] = {}
    pos_inventory: List[Dict[str, Any]] = []
    pos_ids: List[str] = []

    for new_i, prof in enumerate(ordered_profiles, start=1):
        pid_str = f"POS_{new_i}"
        raw_to_pos_id[prof["raw_id"]] = pid_str
        pos_id_to_title[pid_str] = prof["pos_title"]
        pos_ids.append(pid_str)
        pos_inventory.append({
            "pos_id": pid_str,
            "pos_title": prof["pos_title"],
            "n_types": prof["n_types"],
            "n_tokens": prof["n_tokens"],
            "token_share": round(prof["token_share"], 5),
            "para_init_rate": round(prof["para_init_rate"], 5),
            "line_init_rate": round(prof["line_init_rate"], 5),
            "line_final_rate": round(prof["line_final_rate"], 5),
            "diagram_label_rate": round(prof["diagram_label_rate"], 5),
            "polar_ring_rate": round(prof["polar_ring_rate"], 5),
            "prefixed_rate": round(prof["prefixed_rate"], 5),
            "suffixed_rate": round(prof["suffixed_rate"], 5),
            "bare_rate": round(prof["bare_rate"], 5),
            "gallows_infix_rate": round(prof["gallows_infix_rate"], 5),
            "mean_word_len": round(prof["mean_word_len"], 3),
            "mean_rel_pos": round(prof["mean_rel_pos"], 4),
            "mean_freq": round(prof["mean_freq"], 2),
            "mean_context_entropy": round(prof["mean_context_entropy"], 4),
            "top_words": prof["top_words"],
            "top_prefixes": prof["top_prefixes"],
            "top_suffixes": prof["top_suffixes"],
            "genre_share": prof["genre_share"],
        })

    word_pos: Dict[str, Dict[str, Any]] = {}
    for w in vocab:
        raw_c, conf, _is_core = word_cluster[w]
        pid_str = raw_to_pos_id[raw_c]
        word_pos[w] = {
            "pos_id": pid_str,
            "pos_title": pos_id_to_title[pid_str],
            "confidence": conf,
        }

    # Bigram POS transitions within lines (excluding standalone diagram labels)
    p2i = {p: i for i, p in enumerate(pos_ids)}
    counts_mat = np.zeros((best_k, best_k), dtype=np.int64)
    for line in lines:
        if line["context"] == "diagram_label":
            continue
        words = line["words"]
        for i in range(len(words) - 1):
            a = p2i[word_pos[words[i]]["pos_id"]]
            b = p2i[word_pos[words[i + 1]]["pos_id"]]
            counts_mat[a, b] += 1

    total_bg = int(counts_mat.sum())
    row_sums = counts_mat.sum(axis=1, keepdims=True)
    col_sums = counts_mat.sum(axis=0, keepdims=True)
    prob_mat = np.where(row_sums > 0, counts_mat / np.where(row_sums > 0, row_sums, 1), 0.0)
    expected_mat = (row_sums * col_sums) / max(total_bg, 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi_mat = np.log2((counts_mat + 0.0) / np.where(expected_mat > 0, expected_mat, 1.0))
        z_mat = (counts_mat - expected_mat) / np.sqrt(
            np.where(expected_mat > 0, expected_mat * (1.0 - col_sums / max(total_bg, 1)), 1.0)
        )
    pmi_mat = np.where(counts_mat > 0, pmi_mat, -5.0)
    z_mat = np.where(expected_mat > 0, z_mat, 0.0)

    chi2_stat = float(np.sum(((counts_mat - expected_mat) ** 2) / np.where(expected_mat > 0, expected_mat, 1.0)))
    dof = (best_k - 1) * (best_k - 1)
    chi2_p = float(stats.chi2.sf(chi2_stat, dof)) if dof > 0 else 1.0

    bigram_pos_transitions = {
        "pos_ids": pos_ids,
        "total_bigrams": total_bg,
        "counts": counts_mat.tolist(),
        "probs": [[round(float(x), 5) for x in row] for row in prob_mat],
        "pmi": [[round(float(x), 4) for x in row] for row in pmi_mat],
        "z_scores": [[round(float(x), 3) for x in row] for row in z_mat],
        "chi2_stat": round(chi2_stat, 2),
        "chi2_dof": dof,
        "chi2_p": chi2_p,
        "top_enriched_transitions": sorted(
            [
                {
                    "from": pos_ids[i],
                    "to": pos_ids[j],
                    "count": int(counts_mat[i, j]),
                    "prob": round(float(prob_mat[i, j]), 4),
                    "pmi": round(float(pmi_mat[i, j]), 4),
                    "z_score": round(float(z_mat[i, j]), 2),
                }
                for i in range(best_k)
                for j in range(best_k)
                if counts_mat[i, j] >= 5
            ],
            key=lambda x: (-x["z_score"], -x["count"]),
        )[:15],
    }

    clustering_meta = {
        "selected_k": best_k,
        "silhouette_scores_by_k": k_scores,
        "selected_silhouette": round(float(best_sil), 4),
        "core_vocab_size": n_core,
        "total_vocab_size": len(vocab),
        "min_core_freq": min_core_freq if n_core < len(vocab) else 1,
        "svd_dims_per_side": svd_dims,
        "top_affixes_per_side": top_affixes,
        "seed": seed,
    }

    return word_pos, pos_inventory, bigram_pos_transitions, clustering_meta


# ---------------------------------------------------------------------------
# Task 2: Agreement vs. Entity State-Transformation Resolver
# ---------------------------------------------------------------------------

def _classify_pair_vectorized(
    w_a: np.ndarray,
    w_b: np.ndarray,
    p_arr: np.ndarray,
    r_arr: np.ndarray,
    s_arr: np.ndarray,
    r_valid: np.ndarray,
) -> Dict[str, np.ndarray]:
    """Classify integer-encoded adjacent word pairs into morphosyntactic relations."""
    pa, pb = p_arr[w_a], p_arr[w_b]
    ra, rb = r_arr[w_a], r_arr[w_b]
    sa, sb = s_arr[w_a], s_arr[w_b]
    exact = w_a == w_b
    not_exact = ~exact

    has_p = (pa != 0) | (pb != 0)
    has_s = (sa != 0) | (sb != 0)
    same_p = pa == pb
    same_s = sa == sb
    same_r = (ra == rb) & r_valid[w_a] & r_valid[w_b]
    diff_r = ra != rb

    # Full-frame agreement: identical affix frame (at least one non-empty), different root
    agree_full = not_exact & diff_r & same_p & same_s & ((pa != 0) | (sa != 0))
    # Prefix-only / suffix-only agreement
    agree_pref_only = not_exact & diff_r & same_p & (pa != 0) & (~same_s)
    agree_suff_only = not_exact & diff_r & same_s & (sa != 0) & (~same_p)

    # State transformations: shared valid root, changing prefix and/or suffix
    tx_pref = not_exact & same_r & (~same_p) & same_s & has_p
    tx_suff = not_exact & same_r & same_p & (~same_s) & has_s
    tx_circ = not_exact & same_r & (~same_p) & (~same_s)
    tx_all = tx_pref | tx_suff | tx_circ

    return {
        "exact": exact,
        "agree_full": agree_full,
        "agree_pref_only": agree_pref_only,
        "agree_suff_only": agree_suff_only,
        "tx_pref": tx_pref,
        "tx_suff": tx_suff,
        "tx_circ": tx_circ,
        "tx_all": tx_all,
    }


def analyze_agreement_vs_transform(
    data: Dict[str, Any],
    n_perms: int = 1000,
    max_low_ed: int = 2,
    seed: int = 42,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Strictly separate Grammatical Agreement (shared affix frame, diff root)
    from Sequential Entity State-Transformation (shared root, shifting affix state)
    among adjacent low-edit-distance word pairs, with stratified permutation nulls.
    """
    lines = data["lines"]
    vocab = data["vocab"]
    parses = data["parses"]
    w2i = {w: i for i, w in enumerate(vocab)}

    # Encode prefix, root, suffix (0 == empty "")
    pref_id_map: Dict[str, int] = {"": 0}
    suff_id_map: Dict[str, int] = {"": 0}
    root_id_map: Dict[str, int] = {"": 0}

    p_arr = np.zeros(len(vocab), dtype=np.int32)
    r_arr = np.zeros(len(vocab), dtype=np.int32)
    s_arr = np.zeros(len(vocab), dtype=np.int32)
    r_valid = np.zeros(len(vocab), dtype=bool)
    stem_id_map: Dict[str, int] = {"": 0}
    stem_arr = np.zeros(len(vocab), dtype=np.int32)

    for i, w in enumerate(vocab):
        pr = parses[w]
        pv, rv, sv, stv = pr["prefix"], pr["root"], pr["suffix"], pr["stem"]
        if pv not in pref_id_map:
            pref_id_map[pv] = len(pref_id_map)
        if rv not in root_id_map:
            root_id_map[rv] = len(root_id_map)
        if sv not in suff_id_map:
            suff_id_map[sv] = len(suff_id_map)
        if stv not in stem_id_map:
            stem_id_map[stv] = len(stem_id_map)
        p_arr[i] = pref_id_map[pv]
        r_arr[i] = root_id_map[rv]
        s_arr[i] = suff_id_map[sv]
        stem_arr[i] = stem_id_map[stv]
        r_valid[i] = len(rv) >= 2

    # Collect body lines (paragraph + polar_ring) and flat token arrays
    flat_tokens: List[int] = []
    flat_genre: List[str] = []
    pair_left_idx: List[int] = []
    pair_right_idx: List[int] = []
    pair_meta: List[Tuple[str, str, int]] = []  # (page_id, genre, line_idx)
    cross_line_pairs: List[Tuple[int, int]] = []

    prev_page: Optional[str] = None
    prev_end_tok: Optional[int] = None
    prev_ctx: Optional[str] = None

    for line in lines:
        if line["context"] == "diagram_label":
            continue
        words = line["words"]
        if not words:
            continue
        start = len(flat_tokens)
        for w in words:
            flat_tokens.append(w2i[w])
            flat_genre.append(line["genre"])
        for j in range(len(words) - 1):
            pair_left_idx.append(start + j)
            pair_right_idx.append(start + j + 1)
            pair_meta.append((line["page_id"], line["genre"], line["line_idx"]))
        if prev_page == line["page_id"] and prev_ctx == "paragraph" and line["context"] == "paragraph" and prev_end_tok is not None:
            cross_line_pairs.append((prev_end_tok, w2i[words[0]]))
        prev_page = line["page_id"]
        prev_ctx = line["context"]
        prev_end_tok = w2i[words[-1]]

    tok_arr = np.asarray(flat_tokens, dtype=np.int32)
    left_i = np.asarray(pair_left_idx, dtype=np.int32)
    right_i = np.asarray(pair_right_idx, dtype=np.int32)
    n_pairs = len(left_i)

    if n_pairs == 0:
        return {"total_adjacent_pairs": 0}, {"laws": []}

    w_a = tok_arr[left_i]
    w_b = tok_arr[right_i]

    # Cache edit distance for observed unique adjacent word pairs
    ed_cache: Dict[Tuple[int, int], int] = {}
    ed_obs = np.empty(n_pairs, dtype=np.int32)
    for idx in range(n_pairs):
        a = int(w_a[idx])
        b = int(w_b[idx])
        if a == b:
            ed_obs[idx] = 0
            continue
        key = (a, b) if a < b else (b, a)
        d = ed_cache.get(key)
        if d is None:
            d = levenshtein_bounded(vocab[a], vocab[b], max_dist=max_low_ed)
            ed_cache[key] = d
        ed_obs[idx] = d

    low_ed_mask = (ed_obs > 0) & (ed_obs <= max_low_ed)
    # Also compute morphological classification on ALL adjacent pairs AND restricted to low-ED pairs
    cls_all = _classify_pair_vectorized(w_a, w_b, p_arr, r_arr, s_arr, r_valid)
    cls_stem = _classify_pair_vectorized(w_a, w_b, p_arr, stem_arr, s_arr, np.array([len(parses[w]["stem"]) >= 2 for w in vocab]))

    agree_full_all = cls_all["agree_full"]
    agree_full_low = agree_full_all & low_ed_mask
    tx_all = cls_all["tx_all"]
    tx_low = tx_all & low_ed_mask
    both_low_unmatched = low_ed_mask & (~agree_full_all) & (~tx_all)
    bare_low_ed = both_low_unmatched & (p_arr[w_a] == 0) & (p_arr[w_b] == 0) & (s_arr[w_a] == 0) & (s_arr[w_b] == 0)
    mixed_low_ed = both_low_unmatched & (~bare_low_ed)

    # Observed counts dict
    obs_counts = {
        "exact_repetition": int(cls_all["exact"].sum()),
        "all_nonexact_low_ed": int(low_ed_mask.sum()),
        "agreement_full_frame": int(agree_full_all.sum()),
        "agreement_full_frame_low_ed": int(agree_full_low.sum()),
        "agreement_prefix_only": int(cls_all["agree_pref_only"].sum()),
        "agreement_suffix_only": int(cls_all["agree_suff_only"].sum()),
        "state_transformation": int(tx_all.sum()),
        "state_transformation_low_ed": int(tx_low.sum()),
        "state_tx_prefix_shift": int(cls_all["tx_pref"].sum()),
        "state_tx_suffix_shift": int(cls_all["tx_suff"].sum()),
        "state_tx_circumfix_shift": int(cls_all["tx_circ"].sum()),
        "state_tx_stem_robust": int(cls_stem["tx_all"].sum()),
        "mixed_low_ed_shift": int(mixed_low_ed.sum()),
        "bare_root_low_ed": int(bare_low_ed.sum()),
    }

    # Stratified within-genre permutation test (preserves genre lexical distributions & line structure!)
    rng = np.random.default_rng(seed)
    genre_groups: Dict[str, np.ndarray] = {}
    genre_arr = np.asarray(flat_genre)
    for g in sorted(set(flat_genre)):
        genre_groups[g] = np.where(genre_arr == g)[0]

    metric_keys = [
        "exact_repetition",
        "agreement_full_frame",
        "agreement_prefix_only",
        "agreement_suffix_only",
        "state_transformation",
        "state_tx_prefix_shift",
        "state_tx_suffix_shift",
        "state_tx_circumfix_shift",
    ]
    null_samples = {k: np.zeros(n_perms, dtype=np.float64) for k in metric_keys}

    for p_i in range(n_perms):
        perm = tok_arr.copy()
        for idxs in genre_groups.values():
            perm[idxs] = perm[rng.permutation(idxs)]
        pa = perm[left_i]
        pb = perm[right_i]
        c = _classify_pair_vectorized(pa, pb, p_arr, r_arr, s_arr, r_valid)
        null_samples["exact_repetition"][p_i] = c["exact"].sum()
        null_samples["agreement_full_frame"][p_i] = c["agree_full"].sum()
        null_samples["agreement_prefix_only"][p_i] = c["agree_pref_only"].sum()
        null_samples["agreement_suffix_only"][p_i] = c["agree_suff_only"].sum()
        null_samples["state_transformation"][p_i] = c["tx_all"].sum()
        null_samples["state_tx_prefix_shift"][p_i] = c["tx_pref"].sum()
        null_samples["state_tx_suffix_shift"][p_i] = c["tx_suff"].sum()
        null_samples["state_tx_circumfix_shift"][p_i] = c["tx_circ"].sum()

    perm_stats = {}
    raw_pvals = []
    for k in metric_keys:
        obs = float(obs_counts[k])
        arr = null_samples[k]
        mu = float(arr.mean())
        sd = float(arr.std(ddof=1)) if n_perms > 1 else 0.0
        z = (obs - mu) / sd if sd > 1e-9 else 0.0
        p_upper = float((np.sum(arr >= obs) + 1.0) / (n_perms + 1.0))
        raw_pvals.append(p_upper)
        perm_stats[k] = {
            "observed": int(obs),
            "null_mean": round(mu, 2),
            "null_std": round(sd, 2),
            "z_score": round(z, 2),
            "enrichment_ratio": round(obs / mu, 4) if mu > 1e-9 else None,
            "p_upper": round(p_upper, 6),
        }
    q_vals = benjamini_hochberg(raw_pvals)
    for k, qv in zip(metric_keys, q_vals):
        perm_stats[k]["q_bh"] = round(qv, 6)

    # Distance-lag decay curve (lags 1..5 within same line)
    lag_decay = []
    for lag in range(1, 6):
        la_idx = []
        lb_idx = []
        offset = 0
        for line in lines:
            if line["context"] == "diagram_label":
                continue
            nw = len(line["words"])
            for j in range(nw - lag):
                la_idx.append(offset + j)
                lb_idx.append(offset + j + lag)
            offset += nw
        if not la_idx:
            continue
        wa_l = tok_arr[np.asarray(la_idx, dtype=np.int32)]
        wb_l = tok_arr[np.asarray(lb_idx, dtype=np.int32)]
        cl = _classify_pair_vectorized(wa_l, wb_l, p_arr, r_arr, s_arr, r_valid)
        denom = len(la_idx)
        lag_decay.append({
            "lag": lag,
            "n_pairs": denom,
            "agreement_full_rate": round(float(cl["agree_full"].sum() / denom), 5),
            "state_tx_rate": round(float(cl["tx_all"].sum() / denom), 5),
            "exact_rep_rate": round(float(cl["exact"].sum() / denom), 5),
        })

    # Cross-line boundary check
    if cross_line_pairs:
        cwa = np.asarray([a for a, _ in cross_line_pairs], dtype=np.int32)
        cwb = np.asarray([b for _, b in cross_line_pairs], dtype=np.int32)
        ccl = _classify_pair_vectorized(cwa, cwb, p_arr, r_arr, s_arr, r_valid)
        denom_c = len(cross_line_pairs)
        cross_line_rates = {
            "n_pairs": denom_c,
            "agreement_full_rate": round(float(ccl["agree_full"].sum() / denom_c), 5),
            "state_tx_rate": round(float(ccl["tx_all"].sum() / denom_c), 5),
            "exact_rep_rate": round(float(ccl["exact"].sum() / denom_c), 5),
        }
    else:
        cross_line_rates = {"n_pairs": 0}

    # Genre breakdown
    genre_breakdown = {}
    pair_genres = np.asarray([m[1] for m in pair_meta])
    for g in sorted(set(pair_meta[i][1] for i in range(n_pairs))):
        gm = pair_genres == g
        ng = int(gm.sum())
        ag = int((agree_full_all & gm).sum())
        tx = int((tx_all & gm).sum())
        genre_breakdown[g] = {
            "n_pairs": ng,
            "agreement_full": ag,
            "state_transformation": tx,
            "agree_to_tx_ratio": round(ag / tx, 3) if tx > 0 else None,
            "agreement_rate": round(ag / ng, 5),
            "state_tx_rate": round(tx / ng, 5),
        }

    # Top State-Transition Laws: (p1, s1) -> (p2, s2) over shared-root pairs
    def fmt_state(p: str, s: str) -> str:
        pp = p if p else "∅"
        ss = s if s else "∅"
        return f"{pp}-ROOT-{ss}"

    tx_indices = np.where(tx_all)[0]
    law_counts: Counter = Counter()
    law_from_counts: Counter = Counter()
    law_to_counts: Counter = Counter()
    law_roots: Dict[Tuple[str, str], set] = defaultdict(set)
    law_examples: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)

    # Baseline corpus state distribution for lift calculation
    state_tok_counts: Counter = Counter()
    total_toks_body = len(flat_tokens)
    for tid in flat_tokens:
        pr = parses[vocab[tid]]
        state_tok_counts[fmt_state(pr["prefix"], pr["suffix"])] += 1

    for idx in tx_indices:
        wa = vocab[int(w_a[idx])]
        wb = vocab[int(w_b[idx])]
        pa_s = parses[wa]
        pb_s = parses[wb]
        st1 = fmt_state(pa_s["prefix"], pa_s["suffix"])
        st2 = fmt_state(pb_s["prefix"], pb_s["suffix"])
        key = (st1, st2)
        law_counts[key] += 1
        law_from_counts[st1] += 1
        law_to_counts[st2] += 1
        law_roots[key].add(pa_s["root"])
        if len(law_examples[key]) < 5:
            pg, _gn, lix = pair_meta[int(idx)]
            law_examples[key].append({"w1": wa, "w2": wb, "root": pa_s["root"], "page": pg, "line_idx": lix})

    total_tx = max(len(tx_indices), 1)
    top_laws = []
    for (st1, st2), cnt in law_counts.most_common(25):
        p_cond = cnt / max(law_from_counts[st1], 1)
        p_base_to = state_tok_counts[st2] / max(total_toks_body, 1)
        lift = p_cond / p_base_to if p_base_to > 1e-9 else 0.0
        # Shift kind
        p1, s1 = st1.split("-ROOT-")
        p2, s2 = st2.split("-ROOT-")
        if p1 != p2 and s1 == s2:
            shift_type = "prefix_shift"
        elif p1 == p2 and s1 != s2:
            shift_type = "suffix_shift"
        else:
            shift_type = "circumfix_shift"
        top_laws.append({
            "from_state": st1,
            "to_state": st2,
            "shift_type": shift_type,
            "count": int(cnt),
            "share_of_all_tx": round(cnt / total_tx, 4),
            "n_distinct_roots": len(law_roots[(st1, st2)]),
            "cond_prob_given_from": round(p_cond, 4),
            "lift_over_base_to": round(lift, 3),
            "examples": law_examples[(st1, st2)],
        })

    # Top Agreement / Coordinated List Frames: (p, *, s)
    ag_indices = np.where(agree_full_all)[0]
    frame_counts: Counter = Counter()
    frame_roots: Dict[str, set] = defaultdict(set)
    frame_examples: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for idx in ag_indices:
        wa = vocab[int(w_a[idx])]
        wb = vocab[int(w_b[idx])]
        pa_s = parses[wa]
        pb_s = parses[wb]
        fr = fmt_state(pa_s["prefix"], pa_s["suffix"])
        frame_counts[fr] += 1
        frame_roots[fr].add(pa_s["root"])
        frame_roots[fr].add(pb_s["root"])
        if len(frame_examples[fr]) < 5:
            pg, _gn, lix = pair_meta[int(idx)]
            frame_examples[fr].append({"w1": wa, "w2": wb, "r1": pa_s["root"], "r2": pb_s["root"], "page": pg, "line_idx": lix})

    top_agreement_frames = [
        {
            "frame": fr,
            "count": int(cnt),
            "n_distinct_roots": len(frame_roots[fr]),
            "examples": frame_examples[fr],
        }
        for fr, cnt in frame_counts.most_common(15)
    ]

    # Sample low-ED agreement vs transformation verdict
    ag_cnt = obs_counts["agreement_full_frame"]
    tx_cnt = obs_counts["state_transformation"]
    ag_z = perm_stats["agreement_full_frame"]["z_score"]
    tx_z = perm_stats["state_transformation"]["z_score"]
    if ag_z > 3.0 and tx_z > 3.0:
        verdict = "DUAL_GRAMMAR: Both coordinated affix agreement AND sequential entity state-transformation are strongly enriched above chance."
    elif tx_z > 3.0 and tx_z >= ag_z:
        verdict = "STATE_TRANSFORMATION_DOMINANT: Adjacent low-ED pairs primarily track shared entities shifting affix state."
    elif ag_z > 3.0 and ag_z > tx_z:
        verdict = "AGREEMENT_DOMINANT: Adjacent low-ED pairs primarily exhibit coordinated affix-frame agreement across distinct roots."
    else:
        verdict = "WEAK_OR_NULL_LOCAL_SIGNAL: Neither pattern strongly exceeds stratified null expectation."

    agreement_vs_transform = {
        "total_adjacent_pairs": n_pairs,
        "counts": obs_counts,
        "agreement_to_transform_ratio": round(ag_cnt / max(tx_cnt, 1), 4),
        "agreement_to_transform_ratio_low_ed": round(
            obs_counts["agreement_full_frame_low_ed"] / max(obs_counts["state_transformation_low_ed"], 1), 4
        ),
        "permutation_test": {
            "n_perms": n_perms,
            "strategy": "within_genre_token_shuffle",
            "metrics": perm_stats,
        },
        "lag_decay_profile": lag_decay,
        "cross_line_boundary_rates": cross_line_rates,
        "genre_breakdown": genre_breakdown,
        "top_agreement_frames": top_agreement_frames,
        "verdict": verdict,
    }

    state_transition_laws = {
        "total_state_transformations": int(len(tx_indices)),
        "unique_state_transitions": len(law_counts),
        "prefix_vs_suffix_vs_circumfix": {
            "prefix_shift": obs_counts["state_tx_prefix_shift"],
            "suffix_shift": obs_counts["state_tx_suffix_shift"],
            "circumfix_shift": obs_counts["state_tx_circumfix_shift"],
        },
        "laws": top_laws,
    }

    return agreement_vs_transform, state_transition_laws


# ---------------------------------------------------------------------------
# Task 3: Line-Packet Grammar, PMI Collocations & 4-Stage Discourse HMM
# ---------------------------------------------------------------------------

def _g2_bigram(c12: int, c1: int, c2: int, N: int) -> float:
    """Log-likelihood ratio G^2 for a bigram (w1, w2)."""
    a = float(c12)
    b = float(max(c1 - c12, 0))
    c = float(max(c2 - c12, 0))
    d = float(max(N - a - b - c, 0))
    total = a + b + c + d
    if total <= 0:
        return 0.0
    r1, r2 = a + b, c + d
    k1, k2 = a + c, b + d
    g2 = 0.0
    for obs, rx, kx in ((a, r1, k1), (b, r1, k2), (c, r2, k1), (d, r2, k2)):
        if obs > 0 and rx > 0 and kx > 0:
            exp = rx * kx / total
            g2 += 2.0 * obs * math.log(obs / exp)
    return g2


def mine_collocations(
    data: Dict[str, Any],
    word_pos: Dict[str, Dict[str, Any]],
    min_bigram_count: int = 8,
    min_trigram_count: int = 4,
    top_n: int = 35,
) -> Dict[str, Any]:
    lines = data["lines"]
    uni = Counter()
    bi = Counter()
    tri = Counter()
    bi_pages: Dict[Tuple[str, str], set] = defaultdict(set)
    tri_pages: Dict[Tuple[str, str, str], set] = defaultdict(set)
    n_bi_tot = 0
    n_tri_tot = 0

    for line in lines:
        if line["context"] == "diagram_label":
            continue
        words = line["words"]
        pid = line["page_id"]
        for w in words:
            uni[w] += 1
        for i in range(len(words) - 1):
            pair = (words[i], words[i + 1])
            bi[pair] += 1
            bi_pages[pair].add(pid)
            n_bi_tot += 1
        for i in range(len(words) - 2):
            tr = (words[i], words[i + 1], words[i + 2])
            tri[tr] += 1
            tri_pages[tr].add(pid)
            n_tri_tot += 1

    N = max(sum(uni.values()), 1)
    # Adaptive thresholds for tiny synthetic corpora
    if N < 2000:
        min_bigram_count = min(min_bigram_count, 3)
        min_trigram_count = min(min_trigram_count, 2)

    bigrams = []
    for (w1, w2), cnt in bi.items():
        if cnt < min_bigram_count or len(bi_pages[(w1, w2)]) < 2:
            continue
        p12 = cnt / max(n_bi_tot, 1)
        p1 = uni[w1] / N
        p2 = uni[w2] / N
        pmi = math.log2(p12 / max(p1 * p2, 1e-12))
        npmi = pmi / max(-math.log2(p12), 1e-9)
        g2 = _g2_bigram(cnt, uni[w1], uni[w2], N)
        bigrams.append({
            "ngram": f"{w1} {w2}",
            "tokens": [w1, w2],
            "pos_pattern": f"{word_pos[w1]['pos_id']} {word_pos[w2]['pos_id']}",
            "count": int(cnt),
            "n_pages": len(bi_pages[(w1, w2)]),
            "pmi": round(pmi, 4),
            "npmi": round(npmi, 4),
            "g2_llr": round(g2, 2),
        })
    bigrams.sort(key=lambda x: (-x["npmi"], -x["count"]))

    trigrams = []
    for (w1, w2, w3), cnt in tri.items():
        if cnt < min_trigram_count or len(tri_pages[(w1, w2, w3)]) < 2:
            continue
        p123 = cnt / max(n_tri_tot, 1)
        p1, p2, p3 = uni[w1] / N, uni[w2] / N, uni[w3] / N
        pmi = math.log2(p123 / max(p1 * p2 * p3, 1e-15))
        trigrams.append({
            "ngram": f"{w1} {w2} {w3}",
            "tokens": [w1, w2, w3],
            "pos_pattern": f"{word_pos[w1]['pos_id']} {word_pos[w2]['pos_id']} {word_pos[w3]['pos_id']}",
            "count": int(cnt),
            "n_pages": len(tri_pages[(w1, w2, w3)]),
            "pmi": round(pmi, 4),
        })
    trigrams.sort(key=lambda x: (-x["pmi"], -x["count"]))

    return {
        "total_body_bigrams": n_bi_tot,
        "total_body_trigrams": n_tri_tot,
        "top_bigrams_by_npmi": bigrams[:top_n],
        "top_multi_char_bigrams_by_npmi": [
            b for b in bigrams if len(b["tokens"][0]) >= 2 and len(b["tokens"][1]) >= 2
        ][:25],
        "top_bigrams_by_freq": sorted(bigrams, key=lambda x: (-x["count"], -x["npmi"]))[:20],
        "top_trigrams_by_pmi": trigrams[:25],
    }


def analyze_line_templates(
    data: Dict[str, Any],
    word_pos: Dict[str, Dict[str, Any]],
    pos_inventory: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Induce canonical line-level POS sequence templates and verify line-packet locking."""
    lines = data["lines"]
    pos_ids = [p["pos_id"] for p in pos_inventory]
    k = len(pos_ids)
    p2i = {p: i for i, p in enumerate(pos_ids)}

    # Relative line position bins
    bins = ["line_start", "pos_2", "interior_early", "interior_mid", "interior_late", "penultimate", "line_end"]
    bin_pos_counts = np.zeros((len(bins), k), dtype=np.int64)

    # Line-boundary locking comparison: within-line vs cross-line word & POS behavior
    within_pos_bg = np.zeros((k, k), dtype=np.int64)
    cross_pos_bg = np.zeros((k, k), dtype=np.int64)
    within_word_rep = 0
    within_word_tot = 0
    cross_word_rep = 0
    cross_word_tot = 0
    within_line_pos_first = Counter()
    within_line_pos_last = Counter()
    body_unigram_pos = Counter()

    # Template counters
    exact_tpl_counts = Counter()
    exact_tpl_examples: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    rle_tpl_counts = Counter()
    rle_tpl_examples: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    para_pos_tpl: Dict[str, Counter] = {"para_initial_line": Counter(), "para_interior_line": Counter(), "para_final_line": Counter()}

    # Build quick lookup for paragraph final line
    para_first = set()
    para_last = set()
    for p in data["paragraphs"]:
        lids = p["line_ids"]
        if len(lids) >= 2:
            para_first.add(lids[0])
            para_last.add(lids[-1])

    prev_page: Optional[str] = None
    prev_ctx: Optional[str] = None
    prev_last_w: Optional[str] = None
    prev_last_p: Optional[int] = None

    total_body_lines = 0
    total_multi_lines = 0
    len_dist = Counter()

    for line in lines:
        if line["context"] == "diagram_label":
            continue
        words = line["words"]
        nw = len(words)
        if nw == 0:
            continue
        total_body_lines += 1
        len_dist[nw] += 1
        seq = [word_pos[w]["pos_id"] for w in words]
        seq_i = [p2i[p] for p in seq]
        for p in seq:
            body_unigram_pos[p] += 1

        if nw >= 2:
            total_multi_lines += 1
            within_line_pos_first[seq[0]] += 1
            within_line_pos_last[seq[-1]] += 1
            for j in range(nw - 1):
                within_pos_bg[seq_i[j], seq_i[j + 1]] += 1
                within_word_tot += 1
                if words[j] == words[j + 1]:
                    within_word_rep += 1

            # Position bins
            for j, pi in enumerate(seq_i):
                if j == 0:
                    b = 0
                elif j == nw - 1:
                    b = 6
                elif j == 1 and nw >= 4:
                    b = 1
                elif j == nw - 2 and nw >= 4:
                    b = 5
                else:
                    rel = j / (nw - 1)
                    if rel < 0.42:
                        b = 2
                    elif rel <= 0.58:
                        b = 3
                    else:
                        b = 4
                bin_pos_counts[b, pi] += 1

        # Cross-line boundary stats (consecutive paragraph lines on same page)
        if prev_page == line["page_id"] and prev_ctx == "paragraph" and line["context"] == "paragraph" and prev_last_w is not None:
            cross_pos_bg[prev_last_p, seq_i[0]] += 1
            cross_word_tot += 1
            if prev_last_w == words[0]:
                cross_word_rep += 1

        prev_page = line["page_id"]
        prev_ctx = line["context"]
        prev_last_w = words[-1]
        prev_last_p = seq_i[-1]

        # Templates (require >= 3 words)
        if nw >= 3:
            key_exact = " ".join(seq)
            exact_tpl_counts[key_exact] += 1
            if len(exact_tpl_examples[key_exact]) < 3:
                exact_tpl_examples[key_exact].append({
                    "page": line["page_id"],
                    "line_idx": line["line_idx"],
                    "text": " ".join(words),
                })

            # Compressed RLE template (collapse consecutive repeated POS into e.g. POS_2+)
            rle = []
            j = 0
            while j < nw:
                cur = seq[j]
                run = 1
                while j + run < nw and seq[j + run] == cur:
                    run += 1
                rle.append(f"{cur}+" if run >= 2 else cur)
                j += run
            key_rle = " ".join(rle)
            rle_tpl_counts[key_rle] += 1
            if len(rle_tpl_examples[key_rle]) < 3:
                rle_tpl_examples[key_rle].append({
                    "page": line["page_id"],
                    "line_idx": line["line_idx"],
                    "text": " ".join(words),
                })

            gid = line["global_line_id"]
            if gid in para_first:
                para_pos_tpl["para_initial_line"][key_rle] += 1
            elif gid in para_last:
                para_pos_tpl["para_final_line"][key_rle] += 1
            else:
                para_pos_tpl["para_interior_line"][key_rle] += 1

    # Conditional entropy H(POS_t | POS_{t-1}) within-line vs cross-line
    def cond_entropy(mat: np.ndarray) -> float:
        tot = mat.sum()
        if tot <= 0:
            return 0.0
        ce = 0.0
        for row in mat:
            rs = row.sum()
            if rs > 0:
                ce += (rs / tot) * shannon_entropy(row)
        return float(ce)

    h_within = cond_entropy(within_pos_bg)
    h_cross = cond_entropy(cross_pos_bg)
    h_unigram = shannon_entropy([body_unigram_pos[p] for p in pos_ids])

    # Chi-square test comparing line-start vs line-end POS distributions
    start_vec = np.array([within_line_pos_first[p] for p in pos_ids], dtype=np.float64)
    end_vec = np.array([within_line_pos_last[p] for p in pos_ids], dtype=np.float64)
    if start_vec.sum() > 0 and end_vec.sum() > 0:
        contingency = np.vstack([start_vec, end_vec])
        # Keep non-zero columns
        nz = contingency.sum(axis=0) > 0
        if nz.sum() >= 2:
            chi2_se, p_se, _, _ = stats.chi2_contingency(contingency[:, nz])
        else:
            chi2_se, p_se = 0.0, 1.0
    else:
        chi2_se, p_se = 0.0, 1.0

    # Expected counts for exact templates under unigram POS independence given observed line length
    tot_pos_tok = max(sum(body_unigram_pos.values()), 1)
    p_uni = {p: body_unigram_pos[p] / tot_pos_tok for p in pos_ids}
    top_exact = []
    for key, cnt in exact_tpl_counts.most_common(25):
        toks = key.split()
        ln = len(toks)
        prob = 1.0
        for t in toks:
            prob *= p_uni.get(t, 0.0)
        exp_cnt = len_dist[ln] * prob
        enr = cnt / exp_cnt if exp_cnt > 1e-6 else None
        z_tpl = (cnt - exp_cnt) / math.sqrt(max(exp_cnt, 1e-6)) if exp_cnt > 1e-6 else 0.0
        top_exact.append({
            "template": key,
            "length": ln,
            "count": int(cnt),
            "expected_unigram": round(exp_cnt, 2),
            "enrichment_ratio": round(enr, 2) if enr is not None else None,
            "z_score": round(z_tpl, 2),
            "examples": exact_tpl_examples[key],
        })

    top_rle = [
        {
            "template": key,
            "count": int(cnt),
            "share": round(cnt / max(total_multi_lines, 1), 4),
            "examples": rle_tpl_examples[key],
        }
        for key, cnt in rle_tpl_counts.most_common(20)
    ]

    # Bin position matrix normalized P(POS | bin)
    bin_probs = []
    for b_i, bname in enumerate(bins):
        rs = bin_pos_counts[b_i].sum()
        probs = [round(float(x / rs), 4) if rs > 0 else 0.0 for x in bin_pos_counts[b_i]]
        bin_probs.append({"bin": bname, "n_tokens": int(rs), "pos_probs": probs})

    # z-test for exact word repetition within-line vs cross-line (packet locking metric)
    p_w = within_word_rep / max(within_word_tot, 1)
    p_c = cross_word_rep / max(cross_word_tot, 1)
    p_pool = (within_word_rep + cross_word_rep) / max(within_word_tot + cross_word_tot, 1)
    se_pool = math.sqrt(max(p_pool * (1 - p_pool) * (1 / max(within_word_tot, 1) + 1 / max(cross_word_tot, 1)), 1e-12))
    rep_diff_z = (p_w - p_c) / se_pool if cross_word_tot > 0 else 0.0

    # Mean line-start vs interior POS divergence summary
    line_packet_locking = {
        "pos_unigram_entropy_bits": round(h_unigram, 4),
        "pos_cond_entropy_within_line_bits": round(h_within, 4),
        "pos_cond_entropy_cross_line_bits": round(h_cross, 4),
        "within_vs_cross_mi_gain_bits": round(h_cross - h_within, 4),
        "line_start_vs_end_chi2": round(float(chi2_se), 2),
        "line_start_vs_end_p": float(p_se),
        "within_line_word_rep_rate": round(p_w, 5),
        "cross_line_word_rep_rate": round(p_c, 5),
        "within_vs_cross_word_rep_z": round(rep_diff_z, 2),
        "line_start_pos_dist": {
            p: round(within_line_pos_first[p] / max(total_multi_lines, 1), 4) for p in pos_ids
        },
        "line_end_pos_dist": {
            p: round(within_line_pos_last[p] / max(total_multi_lines, 1), 4) for p in pos_ids
        },
    }

    return {
        "total_body_lines": total_body_lines,
        "total_multi_word_lines": total_multi_lines,
        "mean_line_length": round(
            sum(ln * cnt for ln, cnt in len_dist.items()) / max(total_body_lines, 1), 2
        ),
        "pos_ids": pos_ids,
        "position_bin_distributions": bin_probs,
        "line_packet_locking": line_packet_locking,
        "top_exact_templates": top_exact,
        "top_rle_templates": top_rle,
        "templates_by_para_position": {
            grp: [{"template": k_, "count": int(v_)} for k_, v_ in cnt.most_common(6)]
            for grp, cnt in para_pos_tpl.items()
        },
    }


def _hmm_forward_backward(
    log_emit: np.ndarray,
    log_init: np.ndarray,
    log_trans: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """Forward-backward in log space for a single sequence (T x S)."""
    T, S = log_emit.shape
    log_alpha = np.full((T, S), -1e18, dtype=np.float64)
    log_alpha[0] = log_init + log_emit[0]
    for t in range(1, T):
        # log_alpha[t, j] = logsumexp_i (log_alpha[t-1, i] + log_trans[i, j]) + log_emit[t, j]
        prev = log_alpha[t - 1][:, None] + log_trans
        log_alpha[t] = special.logsumexp(prev, axis=0) + log_emit[t]

    ll = float(special.logsumexp(log_alpha[-1]))

    log_beta = np.zeros((T, S), dtype=np.float64)
    for t in range(T - 2, -1, -1):
        nxt = log_trans + log_emit[t + 1][None, :] + log_beta[t + 1][None, :]
        log_beta[t] = special.logsumexp(nxt, axis=1)

    log_gamma = log_alpha + log_beta - ll
    gamma = np.exp(np.clip(log_gamma, -50.0, 0.0))
    gamma /= np.maximum(gamma.sum(axis=1, keepdims=True), 1e-12)

    xi_sum = np.zeros((S, S), dtype=np.float64)
    for t in range(T - 1):
        log_xi = (
            log_alpha[t][:, None]
            + log_trans
            + log_emit[t + 1][None, :]
            + log_beta[t + 1][None, :]
            - ll
        )
        xi_sum += np.exp(np.clip(log_xi, -50.0, 0.0))
    return gamma, xi_sum, ll


def _hmm_forward_ll(
    log_emit: np.ndarray,
    log_init: np.ndarray,
    log_trans: np.ndarray,
) -> float:
    """Fast forward-only log-likelihood in log space (for permutation nulls)."""
    T = log_emit.shape[0]
    alpha = log_init + log_emit[0]
    for t in range(1, T):
        m = alpha[:, None] + log_trans
        mx = np.max(m, axis=0)
        alpha = mx + np.log(np.sum(np.exp(m - mx[None, :]), axis=0)) + log_emit[t]
    amx = float(np.max(alpha))
    return amx + float(np.log(np.sum(np.exp(alpha - amx))))


def _hmm_viterbi(
    log_emit: np.ndarray,
    log_init: np.ndarray,
    log_trans: np.ndarray,
) -> List[int]:
    T, S = log_emit.shape
    dp = np.full((T, S), -1e18, dtype=np.float64)
    bp = np.zeros((T, S), dtype=np.int32)
    dp[0] = log_init + log_emit[0]
    for t in range(1, T):
        scores = dp[t - 1][:, None] + log_trans
        bp[t] = np.argmax(scores, axis=0)
        dp[t] = np.max(scores, axis=0) + log_emit[t]
    path = [int(np.argmax(dp[-1]))]
    for t in range(T - 1, 0, -1):
        path.append(int(bp[t, path[-1]]))
    path.reverse()
    return path


def fit_paragraph_discourse_schema(
    data: Dict[str, Any],
    word_pos: Dict[str, Dict[str, Any]],
    pos_inventory: List[Dict[str, Any]],
    n_em_iters: int = 25,
    n_perms: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Fit a 4-stage left-to-right Discourse State Machine (Multinomial HMM) over paragraph lines:
      Stage 1: Header/Topic
      Stage 2: Entity/Setup
      Stage 3: Iterated Operational Clauses
      Stage 4: Terminal Closer
    """
    lines = data["lines"]
    paragraphs = data["paragraphs"]
    pos_ids = [p["pos_id"] for p in pos_inventory]
    k = len(pos_ids)
    p2i = {p: i for i, p in enumerate(pos_ids)}

    stage_names = [
        "Stage 1: Header/Topic",
        "Stage 2: Entity/Setup",
        "Stage 3: Iterated Operational Clauses",
        "Stage 4: Terminal Closer",
    ]
    S = 4

    # Feature vector per line: POS token counts (k dims) + boundary cue features (3 dims: has_para_init, short_line, long_line)
    # Using purely multinomial POS counts + positional indicators gives exact closed-form likelihoods.
    multi_paras = [p for p in paragraphs if len(p["line_ids"]) >= 2]
    single_paras = [p for p in paragraphs if len(p["line_ids"]) == 1]

    if not multi_paras:
        return {
            "n_total_paragraphs": len(paragraphs),
            "n_multi_line_paragraphs": 0,
            "n_single_line_paragraphs": len(single_paras),
            "stages": [],
        }

    # Build length-normalized emission features per line so short and long lines
    # carry equal weight (prevents HMM from clustering line length / genre instead
    # of progressive within-paragraph discourse stages).
    line_pos_counts = np.zeros((len(lines), k), dtype=np.float64)
    line_feat_counts = np.zeros((len(lines), k + 1), dtype=np.float64)  # + [para_init_marker]
    eff_w = 6.0
    for lid, line in enumerate(lines):
        for w in line["words"]:
            pi = p2i[word_pos[w]["pos_id"]]
            line_pos_counts[lid, pi] += 1.0
        tot_l = max(float(line_pos_counts[lid].sum()), 1.0)
        line_feat_counts[lid, :k] = (line_pos_counts[lid] / tot_l) * eff_w
        if line["is_para_init"]:
            line_feat_counts[lid, k] = 1.5

    seqs = [line_feat_counts[p["line_ids"]] for p in multi_paras]
    # Pure POS-only length-normalized sequences for transparent baseline reporting
    pos_seqs = [
        (line_pos_counts[p["line_ids"]] / np.maximum(line_pos_counts[p["line_ids"]].sum(axis=1, keepdims=True), 1.0)) * eff_w
        for p in multi_paras
    ]
    M = k + 1

    # Initialize emissions by normalized paragraph position quartiles
    emit_counts = np.ones((S, M), dtype=np.float64) * 1.5
    for p_rec, obs in zip(multi_paras, seqs):
        T = obs.shape[0]
        for t in range(T):
            rel = t / max(T - 1, 1)
            if t == 0:
                st = 0
            elif t == T - 1:
                st = 3
            elif rel < 0.42:
                st = 1
            else:
                st = 2
            emit_counts[st] += obs[t]
    emit_probs = emit_counts / emit_counts.sum(axis=1, keepdims=True)

    # Progressive left-to-right mask with gentle Dirichlet progression prior so
    # multi-line paragraphs traverse S1 -> S2 -> S3 -> S4 without collapsing into
    # absorbing single-state genre buckets.
    trans_mask = np.array([
        [1.0, 1.0, 1.0, 0.0],
        [0.0, 1.0, 1.0, 1.0],
        [0.0, 0.0, 1.0, 1.0],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=np.float64)
    init_probs = np.array([0.92, 0.06, 0.02, 0.00], dtype=np.float64)
    trans_probs = np.array([
        [0.12, 0.72, 0.16, 0.00],
        [0.00, 0.35, 0.55, 0.10],
        [0.00, 0.00, 0.58, 0.42],
        [0.00, 0.00, 0.00, 1.00],
    ], dtype=np.float64)

    # Progressive Dirichlet pseudocounts (mildly favors moving forward across S1..S4)
    trans_prior = np.array([
        [0.5, 4.0, 0.5, 0.0],
        [0.0, 1.5, 3.0, 0.5],
        [0.0, 0.0, 2.5, 2.5],
        [0.0, 0.0, 0.0, 5.0],
    ], dtype=np.float64)

    # Baum-Welch EM (with gentle Laplace smoothing)
    ll_history = []
    for _it in range(n_em_iters):
        log_emit_vocab = np.log(np.maximum(emit_probs, 1e-12))
        log_init = np.log(np.maximum(init_probs, 1e-12))
        log_trans = np.where(trans_mask > 0, np.log(np.maximum(trans_probs, 1e-12)), -1e18)

        new_init = np.full(S, 0.05, dtype=np.float64)
        new_trans = trans_prior.copy()
        new_emit = np.full((S, M), 1.5, dtype=np.float64)
        total_ll = 0.0

        for obs in seqs:
            log_em = obs @ log_emit_vocab.T
            gamma, xi_sum, ll = _hmm_forward_backward(log_em, log_init, log_trans)
            total_ll += ll
            new_init += gamma[0]
            new_trans += xi_sum * trans_mask
            new_emit += gamma.T @ obs

        ll_history.append(total_ll)
        init_probs = new_init / new_init.sum()
        row_t = new_trans.sum(axis=1, keepdims=True)
        trans_probs = np.where(row_t > 0, new_trans / np.where(row_t > 0, row_t, 1.0), 0.0)
        emit_probs = new_emit / new_emit.sum(axis=1, keepdims=True)
        if len(ll_history) >= 2 and abs(ll_history[-1] - ll_history[-2]) < 1e-2:
            break

    # Final Viterbi decode & compare against 1-state stationary null and position-shuffled null
    log_emit_vocab = np.log(np.maximum(emit_probs, 1e-12))
    log_init = np.log(np.maximum(init_probs, 1e-12))
    log_trans = np.where(trans_mask > 0, np.log(np.maximum(trans_probs, 1e-12)), -1e18)

    # 1-state stationary baseline
    all_obs_sum = sum(obs.sum(axis=0) for obs in seqs) + 1.0
    log_p_stat = np.log(all_obs_sum / all_obs_sum.sum())
    ll_stationary = float(sum(np.sum(obs * log_p_stat[None, :]) for obs in seqs))
    ll_hmm = ll_history[-1]

    # BIC comparison (HMM has 3 init + 5 free trans + 4*(M-1) emit params vs M-1 stationary)
    total_obs_weight = float(sum(obs.sum() for obs in seqs))
    df_hmm = (S - 1) + 5 + S * (M - 1)
    df_stat = M - 1
    bic_hmm = -2.0 * ll_hmm + df_hmm * math.log(max(total_obs_weight, 2.0))
    bic_stat = -2.0 * ll_stationary + df_stat * math.log(max(total_obs_weight, 2.0))

    # Position-shuffled null test (shuffle line order within each paragraph)
    rng = np.random.default_rng(seed)
    pre_log_ems = [obs @ log_emit_vocab.T for obs in seqs]
    null_lls = np.empty(n_perms, dtype=np.float64)
    for p_i in range(n_perms):
        ll_p = 0.0
        for lem in pre_log_ems:
            shuf = lem[rng.permutation(lem.shape[0])]
            ll_p += _hmm_forward_ll(shuf, log_init, log_trans)
        null_lls[p_i] = ll_p
    null_mu = float(null_lls.mean())
    null_sd = float(null_lls.std(ddof=1)) if n_perms > 1 else 0.0
    ll_z = (ll_hmm - null_mu) / null_sd if null_sd > 1e-9 else 0.0
    ll_p_val = float((np.sum(null_lls >= ll_hmm) + 1.0) / (n_perms + 1.0))

    # Also compute pure POS-only order-sensitivity test (no para_init_marker)
    pos_emit_only = emit_probs[:, :k]
    pos_emit_only = pos_emit_only / np.maximum(pos_emit_only.sum(axis=1, keepdims=True), 1e-12)
    log_pos_emit = np.log(np.maximum(pos_emit_only, 1e-12))
    pos_obs_lems = [po @ log_pos_emit.T for po in pos_seqs]
    ll_pos_obs = float(sum(_hmm_forward_ll(lem, log_init, log_trans) for lem in pos_obs_lems))
    n_pos_perms = min(n_perms, 100)
    pos_null_lls = np.empty(n_pos_perms, dtype=np.float64)
    for p_i in range(n_pos_perms):
        lp = 0.0
        for lem in pos_obs_lems:
            lp += _hmm_forward_ll(lem[rng.permutation(lem.shape[0])], log_init, log_trans)
        pos_null_lls[p_i] = lp
    pos_null_mu = float(pos_null_lls.mean())
    pos_null_sd = float(pos_null_lls.std(ddof=1)) if n_pos_perms > 1 else 0.0
    pos_only_z = (ll_pos_obs - pos_null_mu) / pos_null_sd if pos_null_sd > 1e-9 else 0.0
    pos_only_p = float((np.sum(pos_null_lls >= ll_pos_obs) + 1.0) / (n_pos_perms + 1.0))

    # Decode paragraphs via Viterbi and collect stage stats
    stage_lines: List[List[int]] = [[] for _ in range(S)]
    stage_words: List[Counter] = [Counter() for _ in range(S)]
    stage_pos_counts = np.zeros((S, k), dtype=np.int64)
    stage_dwell_runs: List[List[int]] = [[] for _ in range(S)]
    stage_genre_counts: List[Counter] = [Counter() for _ in range(S)]
    emp_trans_counts = np.zeros((S, S), dtype=np.int64)

    n_rel_bins = 10
    rel_pos_stage_counts = np.zeros((n_rel_bins, S), dtype=np.float64)
    decoded_examples = []

    for p_rec, obs in zip(multi_paras, seqs):
        log_em = obs @ log_emit_vocab.T
        path = _hmm_viterbi(log_em, log_init, log_trans)
        T = len(path)
        lids = p_rec["line_ids"]
        for t, (lid, st) in enumerate(zip(lids, path)):
            stage_lines[st].append(lid)
            stage_pos_counts[st] += line_pos_counts[lid].astype(np.int64)
            stage_genre_counts[st][p_rec["genre"]] += 1
            for w in lines[lid]["words"]:
                stage_words[st][w] += 1
            rel_b = min(n_rel_bins - 1, int(round((t / max(T - 1, 1)) * (n_rel_bins - 1))))
            rel_pos_stage_counts[rel_b, st] += 1.0
            if t + 1 < T:
                emp_trans_counts[st, path[t + 1]] += 1

        # Dwell runs
        j = 0
        while j < T:
            cur = path[j]
            run = 1
            while j + run < T and path[j + run] == cur:
                run += 1
            stage_dwell_runs[cur].append(run)
            j += run

        # Save representative 4-stage decoded paragraph examples
        if len(decoded_examples) < 5 and len(set(path)) == 4 and 4 <= T <= 10:
            decoded_examples.append({
                "page_id": p_rec["page_id"],
                "genre": p_rec["genre"],
                "n_lines": T,
                "lines": [
                    {
                        "line_idx": lines[lid]["line_idx"],
                        "stage": f"S{st + 1}",
                        "stage_title": stage_names[st],
                        "text": " ".join(lines[lid]["words"]),
                    }
                    for lid, st in zip(lids, path)
                ],
            })

    # Fallback examples if no paragraph hits all 4 stages in 4..10 lines
    if not decoded_examples:
        for p_rec, obs in zip(multi_paras[:5], seqs[:5]):
            path = _hmm_viterbi(obs @ log_emit_vocab.T, log_init, log_trans)
            decoded_examples.append({
                "page_id": p_rec["page_id"],
                "genre": p_rec["genre"],
                "n_lines": len(path),
                "lines": [
                    {
                        "line_idx": lines[lid]["line_idx"],
                        "stage": f"S{st + 1}",
                        "stage_title": stage_names[st],
                        "text": " ".join(lines[lid]["words"]),
                    }
                    for lid, st in zip(p_rec["line_ids"], path)
                ],
            })

    # Pure corpus background word frequency for stage-distinctive words
    bg_words = Counter()
    for st_c in stage_words:
        bg_words.update(st_c)
    bg_tot = max(sum(bg_words.values()), 1)

    # Pure POS share across all multi-line paragraph tokens for lift
    bg_pos = stage_pos_counts.sum(axis=0)
    bg_pos_p = bg_pos / max(bg_pos.sum(), 1)

    stages_out = []
    for st in range(S):
        n_l = len(stage_lines[st])
        ps_row = stage_pos_counts[st]
        ps_sum = max(int(ps_row.sum()), 1)
        pos_dist = {pos_ids[j]: round(float(ps_row[j] / ps_sum), 4) for j in range(k)}
        top_enriched_pos = sorted(
            [
                {
                    "pos_id": pos_ids[j],
                    "prob": round(float(ps_row[j] / ps_sum), 4),
                    "lift": round(float((ps_row[j] / ps_sum) / max(bg_pos_p[j], 1e-9)), 3),
                }
                for j in range(k)
            ],
            key=lambda x: -x["lift"],
        )[:3]

        # Stage-distinctive words via smoothed log-odds ratio
        st_tot = max(sum(stage_words[st].values()), 1)
        scored_words = []
        for w, c_st in stage_words[st].most_common(120):
            if c_st < 3:
                continue
            p_st = c_st / st_tot
            p_bg = bg_words[w] / bg_tot
            lift = p_st / max(p_bg, 1e-9)
            scored_words.append({"text": w, "count": int(c_st), "lift": round(lift, 2)})
        scored_words.sort(key=lambda x: (-x["lift"] * math.log1p(x["count"]), -x["count"]))

        dwells = stage_dwell_runs[st]
        mean_dwell = float(np.mean(dwells)) if dwells else 0.0
        mean_line_len = float(np.mean([lines[lid]["line_len"] for lid in stage_lines[st]])) if stage_lines[st] else 0.0
        para_init_share = float(np.mean([1.0 if lines[lid]["is_para_init"] else 0.0 for lid in stage_lines[st]])) if stage_lines[st] else 0.0

        stages_out.append({
            "stage_id": f"S{st + 1}",
            "stage_title": stage_names[st],
            "n_lines": n_l,
            "line_share": round(n_l / max(sum(len(x) for x in stage_lines), 1), 4),
            "mean_dwell_lines": round(mean_dwell, 2),
            "mean_line_len": round(mean_line_len, 2),
            "para_init_line_rate": round(para_init_share, 4),
            "pos_distribution": pos_dist,
            "top_enriched_pos": top_enriched_pos,
            "distinctive_words": scored_words[:8],
            "top_words": [{"text": w, "count": int(c)} for w, c in stage_words[st].most_common(8)],
        })

    # Empirical transition probability matrix from Viterbi paths
    emp_row_s = emp_trans_counts.sum(axis=1, keepdims=True)
    emp_trans_probs = np.where(emp_row_s > 0, emp_trans_counts / np.where(emp_row_s > 0, emp_row_s, 1), 0.0)

    # Normalized paragraph position curve
    rel_pos_curve = []
    for b_i in range(n_rel_bins):
        rs = rel_pos_stage_counts[b_i].sum()
        rel_pos_curve.append({
            "norm_pos": round(b_i / (n_rel_bins - 1), 2),
            "probs": [round(float(x / rs), 4) if rs > 0 else 0.0 for x in rel_pos_stage_counts[b_i]],
        })

    # Genre stage composition
    genres_seen = sorted({p["genre"] for p in multi_paras})
    genre_stage_comp = {}
    for g in genres_seen:
        vals = [stage_genre_counts[st][g] for st in range(S)]
        tot_g = max(sum(vals), 1)
        genre_stage_comp[g] = {f"S{st + 1}": round(vals[st] / tot_g, 4) for st in range(S)}

    # Note pure POS-only stationary vs HMM log-likelihood check for transparency
    return {
        "n_total_paragraphs": len(paragraphs),
        "n_multi_line_paragraphs": len(multi_paras),
        "n_single_line_paragraphs": len(single_paras),
        "mean_paragraph_lines": round(
            float(np.mean([len(p["line_ids"]) for p in multi_paras])), 2
        ),
        "stages": stages_out,
        "hmm_init_probs": [round(float(x), 4) for x in init_probs],
        "hmm_transition_matrix": [[round(float(x), 4) for x in row] for row in trans_probs],
        "empirical_transition_counts": emp_trans_counts.tolist(),
        "empirical_transition_probs": [[round(float(x), 4) for x in row] for row in emp_trans_probs],
        "model_fit": {
            "hmm_log_likelihood": round(ll_hmm, 2),
            "stationary_1stage_log_likelihood": round(ll_stationary, 2),
            "delta_log_likelihood": round(ll_hmm - ll_stationary, 2),
            "bic_hmm": round(bic_hmm, 2),
            "bic_stationary": round(bic_stat, 2),
            "delta_bic_improvement": round(bic_stat - bic_hmm, 2),
            "position_shuffle_null_ll_mean": round(null_mu, 2),
            "position_shuffle_null_ll_std": round(null_sd, 2),
            "position_shuffle_z": round(ll_z, 2),
            "position_shuffle_p": round(ll_p_val, 6),
            "pos_only_order_shuffle_z": round(pos_only_z, 2),
            "pos_only_order_shuffle_p": round(pos_only_p, 6),
            "n_perms": n_perms,
            "em_iters_run": len(ll_history),
        },
        "stage_prob_by_norm_para_pos": rel_pos_curve,
        "genre_stage_composition": genre_stage_comp,
        "decoded_examples": decoded_examples,
    }


# ---------------------------------------------------------------------------
# High-resolution PIL Visualization Plates
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    candidates = []
    if mono:
        candidates = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/SFNSMono.ttf"]
    elif bold:
        candidates = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/HelveticaNeue.ttc"]
    else:
        candidates = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/HelveticaNeue.ttc"]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


PALETTE_POS = [
    (44, 102, 168),   # slate blue
    (194, 77, 54),    # terracotta
    (46, 139, 102),   # sage teal
    (176, 128, 32),   # ochre gold
    (112, 82, 158),   # muted plum
    (66, 148, 178),   # cerulean
    (168, 86, 118),   # dusty rose
    (96, 112, 122),   # cool gray
]

BG = (249, 247, 242)
CARD = (255, 255, 255)
INK = (32, 35, 42)
MUTED = (102, 108, 118)
GRID = (224, 220, 212)


def _blend_color(c0: Tuple[int, int, int], c1: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(round(c0[i] + (c1[i] - c0[i]) * t)) for i in range(3))


def _draw_panel_box(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int], title: str, subtitle: str = "") -> None:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=CARD, outline=GRID, width=2)
    f_t = _load_font(22, bold=True)
    f_s = _load_font(14)
    draw.text((x0 + 20, y0 + 14), title, fill=INK, font=f_t)
    if subtitle:
        draw.text((x0 + 20, y0 + 42), subtitle, fill=MUTED, font=f_s)


def render_pos_grammar_plate(
    out_path: Path,
    pos_inventory: List[Dict[str, Any]],
    bigram_trans: Dict[str, Any],
    agreement_vs_tx: Dict[str, Any],
    clustering_meta: Dict[str, Any],
) -> None:
    W, H = 2240, 1440
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_h1 = _load_font(34, bold=True)
    f_sub = _load_font(18)
    f_b14 = _load_font(14, bold=True)
    f_13 = _load_font(13)
    f_12 = _load_font(12)
    f_m12 = _load_font(12, mono=True)
    f_b12 = _load_font(12, bold=True)

    # Header
    draw.text((40, 26), "Distributional Syntax: Induced Parts of Speech & Local Morphosyntax", fill=INK, font=f_h1)
    k = clustering_meta["selected_k"]
    sil = clustering_meta["selected_silhouette"]
    draw.text(
        (40, 70),
        f"Empirical SVD + k-means++ (K={k}, cosine silhouette={sil:.3f}) | "
        f"{clustering_meta['total_vocab_size']:,} unique word types | "
        f"{agreement_vs_tx['total_adjacent_pairs']:,} within-line adjacent pairs",
        fill=MUTED,
        font=f_sub,
    )

    # Panel A: POS Inventory Bar Chart (top-left)
    pA = (36, 112, 1086, 750)
    _draw_panel_box(draw, pA, "A. Induced Functional Part-of-Speech Inventory", "Token share, type count, and highest-frequency exemplars")
    bx0, by0 = pA[0] + 24, pA[1] + 82
    max_share = max((p["token_share"] for p in pos_inventory), default=0.1)
    row_h = min(68, (pA[3] - by0 - 30) // max(len(pos_inventory), 1))
    bar_left = bx0 + 318
    bar_max_w = pA[2] - bar_left - 210

    for idx, p in enumerate(pos_inventory):
        y = by0 + idx * row_h
        col = PALETTE_POS[idx % len(PALETTE_POS)]
        draw.text((bx0, y + 6), f"{p['pos_id']}", fill=col, font=f_b14)
        short_t = p["pos_title"][:36]
        draw.text((bx0 + 62, y + 7), short_t, fill=INK, font=f_13)
        draw.text((bx0 + 62, y + 26), f"{p['n_types']:,} types | {p['n_tokens']:,} tok", fill=MUTED, font=f_12)

        bw = max(6, int(bar_max_w * (p["token_share"] / max_share)))
        draw.rounded_rectangle([bar_left, y + 10, bar_left + bar_max_w, y + 36], radius=5, fill=(242, 239, 232))
        draw.rounded_rectangle([bar_left, y + 10, bar_left + bw, y + 36], radius=5, fill=col)
        draw.text((bar_left + bw + 8, y + 13), f"{p['token_share']*100:.1f}%", fill=INK, font=f_b12)

        ex = ", ".join(x["text"] for x in p["top_words"][:3])
        draw.text((bar_left, y + 40), f"ex: {ex}", fill=MUTED, font=f_m12)

    # Panel B: Bigram POS Transition Probability Heatmap (top-right)
    pB = (1110, 112, 2204, 750)
    _draw_panel_box(
        draw, pB,
        "B. Bigram POS Transition Matrix P(POS_t+1 | POS_t)",
        f"Within-line N={bigram_trans['total_bigrams']:,} | chi2={bigram_trans['chi2_stat']:.1f} (df={bigram_trans['chi2_dof']}, p={bigram_trans['chi2_p']:.2e})",
    )
    pos_ids = bigram_trans["pos_ids"]
    probs = np.asarray(bigram_trans["probs"], dtype=np.float64)
    zmat = np.asarray(bigram_trans["z_scores"], dtype=np.float64)
    cell = min(68, (pB[2] - pB[0] - 200) // max(k, 1), (pB[3] - pB[1] - 165) // max(k, 1))
    hx0 = pB[0] + 135
    hy0 = pB[1] + 112
    pmax = max(float(probs.max()), 0.05)

    for j, pid in enumerate(pos_ids):
        draw.text((hx0 + j * cell + 12, hy0 - 24), pid, fill=INK, font=f_b12)
    for i, pid in enumerate(pos_ids):
        draw.text((hx0 - 66, hy0 + i * cell + cell // 2 - 8), pid, fill=INK, font=f_b12)
        for j in range(k):
            v = float(probs[i, j])
            zv = float(zmat[i, j])
            cx0, cy0 = hx0 + j * cell, hy0 + i * cell
            fill_c = _blend_color((245, 243, 238), (30, 88, 152), (v / pmax) ** 0.78)
            outline_c = (194, 77, 54) if zv > 4.0 else GRID
            lw = 2 if zv > 4.0 else 1
            draw.rectangle([cx0 + 2, cy0 + 2, cx0 + cell - 2, cy0 + cell - 2], fill=fill_c, outline=outline_c, width=lw)
            tcol = (255, 255, 255) if v / pmax > 0.50 else INK
            draw.text((cx0 + 10, cy0 + cell // 2 - 12), f"{v*100:.0f}%", fill=tcol, font=f_b12)
            draw.text((cx0 + 10, cy0 + cell // 2 + 5), f"z{zv:+.0f}", fill=tcol, font=f_12)

    # Legend for Panel B
    ly = hy0 + k * cell + 16
    draw.text((hx0, ly), "Red border: strongly enriched transition (z > +4.0 vs independent baseline)", fill=(168, 60, 40), font=f_12)

    # Panel C: Positional & Morphological Feature Profile Heatmap (bottom-left)
    pC = (36, 774, 1086, 1404)
    _draw_panel_box(draw, pC, "C. Structural Feature Profiles Across POS Classes", "Row-normalized rates (para_init, line_init, line_final, diag_label, affix, gallows)")
    feats = [
        ("Para Init", "para_init_rate"),
        ("Line Init", "line_init_rate"),
        ("Line Final", "line_final_rate"),
        ("Diag Label", "diagram_label_rate"),
        ("Prefixed", "prefixed_rate"),
        ("Suffixed", "suffixed_rate"),
        ("Bare Stem", "bare_rate"),
        ("Gal. Infix", "gallows_infix_rate"),
    ]
    raw_m = np.array([[p[fk] for _, fk in feats] for p in pos_inventory], dtype=np.float64)
    cw = min(102, (pC[2] - pC[0] - 165) // len(feats))
    ch = min(56, (pC[3] - pC[1] - 160) // max(k, 1))
    px0 = pC[0] + 135
    py0 = pC[1] + 114
    for j, (lbl, _) in enumerate(feats):
        draw.text((px0 + j * cw + 6, py0 - 24), lbl, fill=INK, font=f_b12)
    for i, p in enumerate(pos_inventory):
        draw.text((px0 - 96, py0 + i * ch + ch // 2 - 8), f"{p['pos_id']}", fill=PALETTE_POS[i % len(PALETTE_POS)], font=f_b12)
        for j in range(len(feats)):
            col_max = max(float(raw_m[:, j].max()), 1e-4)
            rel = float(raw_m[i, j] / col_max)
            val = float(raw_m[i, j])
            fill_c = _blend_color((245, 243, 238), (46, 139, 102), rel ** 0.75)
            cx0, cy0 = px0 + j * cw, py0 + i * ch
            draw.rectangle([cx0 + 2, cy0 + 2, cx0 + cw - 2, cy0 + ch - 2], fill=fill_c, outline=GRID, width=1)
            tcol = (255, 255, 255) if rel > 0.55 else INK
            txt = f"{val*100:.1f}%" if val < 0.1 else f"{val*100:.0f}%"
            draw.text((cx0 + 18, cy0 + ch // 2 - 7), txt, fill=tcol, font=f_b12)

    # Panel D: Agreement vs State-Transformation & Lag Decay (bottom-right)
    pD = (1110, 774, 2204, 1404)
    _draw_panel_box(
        draw, pD,
        "D. Agreement vs. Entity State-Transformation (Adjacent Pairs)",
        f"Observed vs {agreement_vs_tx['permutation_test']['n_perms']} within-genre permutations | lag 1..5 locality decay",
    )
    pm = agreement_vs_tx["permutation_test"]["metrics"]
    cats = [
        ("Full-Frame Agree\n(p-R1-s -> p-R2-s)", "agreement_full_frame", (44, 102, 168)),
        ("State Transform\n(p1-R-s1 -> p2-R-s2)", "state_transformation", (194, 77, 54)),
        ("Prefix Shift Only\n(p1-R-s -> p2-R-s)", "state_tx_prefix_shift", (212, 128, 48)),
        ("Suffix Shift Only\n(p-R-s1 -> p-R-s2)", "state_tx_suffix_shift", (168, 86, 118)),
        ("Exact Repetition\n(w -> w)", "exact_repetition", (96, 112, 122)),
    ]
    dx0, dy0 = pD[0] + 40, pD[1] + 95
    max_val = max(
        max(pm[ck]["observed"], pm[ck]["null_mean"] + pm[ck]["null_std"])
        for _, ck, _ in cats
    )
    max_val = max(max_val, 1.0)
    chart_h = 260
    grp_w = 195
    for idx, (label, ck, col) in enumerate(cats):
        m = pm[ck]
        gx = dx0 + idx * grp_w
        oh = int(chart_h * m["observed"] / max_val)
        nh = int(chart_h * m["null_mean"] / max_val)
        # Null bar
        draw.rectangle([gx + 68, dy0 + chart_h - nh, gx + 124, dy0 + chart_h], fill=(205, 200, 192), outline=MUTED, width=1)
        # Observed bar
        draw.rectangle([gx + 10, dy0 + chart_h - oh, gx + 66, dy0 + chart_h], fill=col)
        draw.text((gx + 10, dy0 + chart_h - oh - 20), f"{m['observed']}", fill=col, font=f_b12)
        draw.text((gx + 68, dy0 + chart_h - nh - 20), f"{m['null_mean']:.0f}", fill=MUTED, font=f_12)
        draw.text((gx + 10, dy0 + chart_h + 6), f"z={m['z_score']:+.1f}", fill=INK, font=f_b12)
        draw.text((gx + 10, dy0 + chart_h + 24), label.split("\n")[0], fill=INK, font=f_12)
        draw.text((gx + 10, dy0 + chart_h + 40), label.split("\n")[1], fill=MUTED, font=f_12)

    draw.line([dx0, dy0 + chart_h, dx0 + grp_w * len(cats) - 20, dy0 + chart_h], fill=INK, width=2)

    # Lag 1..5 decay sub-chart
    lx0, ly0 = pD[0] + 70, pD[1] + 440
    lw_box, lh_box = 940, 145
    draw.rectangle([lx0, ly0, lx0 + lw_box, ly0 + lh_box], fill=(246, 244, 239), outline=GRID, width=1)
    draw.text((lx0 + 12, ly0 - 20), "Locality Decay Across Within-Line Token Lag (1..5): Solid=State-TX, Dashed=Full-Frame Agree", fill=INK, font=f_b12)
    lag_prof = agreement_vs_tx.get("lag_decay_profile", [])
    if lag_prof:
        max_r = max(max(x["state_tx_rate"], x["agreement_full_rate"]) for x in lag_prof)
        max_r = max(max_r, 0.005)
        pts_tx = []
        pts_ag = []
        for idx, rec in enumerate(lag_prof):
            px = lx0 + 80 + idx * (lw_box - 160) // max(len(lag_prof) - 1, 1)
            ytx = ly0 + lh_box - 26 - int((lh_box - 50) * rec["state_tx_rate"] / max_r)
            yag = ly0 + lh_box - 26 - int((lh_box - 50) * rec["agreement_full_rate"] / max_r)
            pts_tx.append((px, ytx))
            pts_ag.append((px, yag))
            draw.text((px - 18, ly0 + lh_box - 20), f"lag {rec['lag']}", fill=MUTED, font=f_12)
        if len(pts_tx) >= 2:
            draw.line(pts_tx, fill=(194, 77, 54), width=3)
            draw.line(pts_ag, fill=(44, 102, 168), width=3)
        for (px, ytx), rec in zip(pts_tx, lag_prof):
            draw.ellipse([px - 5, ytx - 5, px + 5, ytx + 5], fill=(194, 77, 54))
            draw.text((px - 16, ytx - 18), f"{rec['state_tx_rate']*100:.2f}%", fill=(194, 77, 54), font=f_12)
        for (px, yag), rec in zip(pts_ag, lag_prof):
            draw.rectangle([px - 4, yag - 4, px + 4, yag + 4], fill=(44, 102, 168))

    atomic_save_image(out_path, img)


def render_discourse_schema_plate(
    out_path: Path,
    discourse: Dict[str, Any],
    line_templates: Dict[str, Any],
    state_laws: Dict[str, Any],
) -> None:
    W, H = 2240, 1440
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    f_h1 = _load_font(34, bold=True)
    f_sub = _load_font(18)
    f_b14 = _load_font(14, bold=True)
    f_b12 = _load_font(12, bold=True)
    f_13 = _load_font(13)
    f_12 = _load_font(12)
    f_m12 = _load_font(12, mono=True)

    mf = discourse.get("model_fit", {})
    lpl = line_templates.get("line_packet_locking", {})
    draw.text((40, 26), "Line-Packet Grammar & 4-Stage Paragraph Discourse Schema", fill=INK, font=f_h1)
    draw.text(
        (40, 70),
        f"Multi-line paragraphs: {discourse.get('n_multi_line_paragraphs', 0):,} | "
        f"HMM vs 1-stage dBIC={mf.get('delta_bic_improvement', 0):+.0f} | "
        f"Order shuffle z={mf.get('position_shuffle_z', 0):+.2f} (POS-only z={mf.get('pos_only_order_shuffle_z', 0):+.2f}) | "
        f"Line-start/end chi2={lpl.get('line_start_vs_end_chi2', 0):.0f}",
        fill=MUTED,
        font=f_sub,
    )

    # Panel A: 4-Stage Paragraph Discourse State Machine (top)
    pA = (36, 112, 2204, 620)
    _draw_panel_box(
        draw, pA,
        "A. Induced 4-Stage Left-to-Right Paragraph Discourse State Machine (Multinomial HMM)",
        "Node height shows line share; arrows show empirical Viterbi transition probabilities P(next stage | current stage)",
    )
    stages = discourse.get("stages", [])
    emp_tp = discourse.get("empirical_transition_probs", [[0]*4]*4)
    st_colors = [(44, 102, 168), (46, 139, 102), (194, 77, 54), (112, 82, 158)]
    if len(stages) == 4:
        node_w, node_h = 395, 290
        gap = 135
        nx0 = pA[0] + 62
        ny0 = pA[1] + 135
        centers = []
        for s_i, st in enumerate(stages):
            x0 = nx0 + s_i * (node_w + gap)
            y0 = ny0
            x1, y1 = x0 + node_w, y0 + node_h
            centers.append((x0, y0, x1, y1))
            col = st_colors[s_i]
            draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(252, 251, 248), outline=col, width=4)
            draw.rounded_rectangle([x0, y0, x1, y0 + 48], radius=12, fill=col)
            draw.rectangle([x0, y0 + 34, x1, y0 + 48], fill=col)
            draw.text((x0 + 16, y0 + 14), st["stage_title"], fill=(255, 255, 255), font=f_b14)

            draw.text((x0 + 16, y0 + 62), f"Lines: {st['n_lines']:,} ({st['line_share']*100:.1f}%)", fill=INK, font=f_b12)
            draw.text((x0 + 16, y0 + 84), f"Mean dwell: {st['mean_dwell_lines']:.2f} lines | len: {st['mean_line_len']:.1f}w", fill=MUTED, font=f_12)
            draw.text((x0 + 16, y0 + 106), f"Para-init lines: {st['para_init_line_rate']*100:.1f}%", fill=MUTED, font=f_12)

            draw.text((x0 + 16, y0 + 138), "Enriched POS:", fill=col, font=f_b12)
            ep_str = "  ".join(f"{e['pos_id']} ({e['lift']:.2f}x)" for e in st["top_enriched_pos"][:3])
            draw.text((x0 + 16, y0 + 158), ep_str, fill=INK, font=f_m12)

            draw.text((x0 + 16, y0 + 190), "Distinctive words:", fill=col, font=f_b12)
            dw1 = ", ".join(x["text"] for x in st["distinctive_words"][:4])
            dw2 = ", ".join(x["text"] for x in st["distinctive_words"][4:8])
            draw.text((x0 + 16, y0 + 210), dw1, fill=INK, font=f_m12)
            draw.text((x0 + 16, y0 + 230), dw2, fill=INK, font=f_m12)

            # Self-loop label above node
            p_self = emp_tp[s_i][s_i]
            draw.text((x0 + node_w // 2 - 42, y0 - 26), f"stay: {p_self*100:.0f}%", fill=col, font=f_b12)

        # Forward arrows between adjacent stages
        for s_i in range(3):
            x1 = centers[s_i][2]
            x2 = centers[s_i + 1][0]
            ym = ny0 + node_h // 2
            p_fwd = emp_tp[s_i][s_i + 1]
            draw.line([x1 + 4, ym, x2 - 14, ym], fill=INK, width=4)
            draw.polygon([(x2 - 2, ym), (x2 - 18, ym - 10), (x2 - 18, ym + 10)], fill=INK)
            draw.rounded_rectangle([x1 + 28, ym - 30, x2 - 28, ym - 6], radius=6, fill=CARD, outline=GRID)
            draw.text((x1 + 42, ym - 25), f"{p_fwd*100:.1f}%", fill=INK, font=f_b12)

        # Skip-arrow summary underneath
        skips = []
        for i in range(4):
            for j in range(i + 2, 4):
                if emp_tp[i][j] >= 0.01:
                    skips.append(f"S{i+1}->S{j+1}: {emp_tp[i][j]*100:.1f}%")
        if skips:
            draw.text((nx0, ny0 + node_h + 24), "Skip transitions:  " + "   |   ".join(skips), fill=MUTED, font=f_13)

    # Panel B: Stage probability vs normalized paragraph position (bottom-left)
    pB = (36, 646, 790, 1404)
    _draw_panel_box(draw, pB, "B. Stage Profile Across Paragraph", "Mean stage probability from line 1 (0.0) to final (1.0)")
    cx0, cy0, cw, ch = pB[0] + 62, pB[1] + 92, 650, 310
    draw.rectangle([cx0, cy0, cx0 + cw, cy0 + ch], fill=(246, 244, 239), outline=GRID, width=1)
    curve = discourse.get("stage_prob_by_norm_para_pos", [])
    if curve:
        for s_i in range(4):
            pts = []
            for rec in curve:
                px = cx0 + int(rec["norm_pos"] * cw)
                py = cy0 + ch - int(rec["probs"][s_i] * (ch - 20)) - 10
                pts.append((px, py))
            if len(pts) >= 2:
                draw.line(pts, fill=st_colors[s_i], width=4)
            for px, py in pts:
                draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=st_colors[s_i])
        for xtick in (0.0, 0.25, 0.5, 0.75, 1.0):
            px = cx0 + int(xtick * cw)
            draw.text((px - 12, cy0 + ch + 8), f"{xtick:.2f}", fill=MUTED, font=f_12)
        for ytick in (0.0, 0.5, 1.0):
            py = cy0 + ch - int(ytick * (ch - 20)) - 10
            draw.text((cx0 - 40, py - 6), f"{ytick:.1f}", fill=MUTED, font=f_12)

    # Genre stacked bars under Panel B curve
    gy0 = cy0 + ch + 58
    draw.text((cx0, gy0 - 24), "Stage Share by Page Genre:", fill=INK, font=f_b12)
    gcomp = discourse.get("genre_stage_composition", {})
    for g_i, (gname, shares) in enumerate(list(gcomp.items())[:7]):
        y = gy0 + g_i * 34
        draw.text((pB[0] + 22, y + 4), gname[:24], fill=INK, font=f_12)
        bx = pB[0] + 216
        tot_w = 504
        cur_x = bx
        for s_i in range(4):
            frac = shares.get(f"S{s_i+1}", 0.0)
            seg_w = int(round(frac * tot_w))
            if seg_w > 0:
                draw.rectangle([cur_x, y, cur_x + seg_w, y + 22], fill=st_colors[s_i])
                if seg_w >= 38:
                    draw.text((cur_x + 6, y + 4), f"{frac*100:.0f}%", fill=(255, 255, 255), font=f_12)
                cur_x += seg_w

    # Panel C: Within-line POS position bin heatmap (bottom-middle)
    pC = (814, 646, 1480, 1404)
    _draw_panel_box(draw, pC, "C. Within-Line POS Locking Profile", "P(POS | relative line slot); explains line-packet locking")
    pos_ids = line_templates.get("pos_ids", [])
    bins = line_templates.get("position_bin_distributions", [])
    if pos_ids and bins:
        n_b = len(bins)
        n_p = len(pos_ids)
        cw_c = min(72, (pC[2] - pC[0] - 150) // n_b)
        ch_c = min(56, (pC[3] - pC[1] - 280) // n_p)
        px0, py0 = pC[0] + 95, pC[1] + 118
        short_bins = ["Start", "Pos 2", "Early", "Mid", "Late", "Penult", "End"]
        for j, b in enumerate(bins):
            lbl = short_bins[j] if j < len(short_bins) else b["bin"][:6]
            draw.text((px0 + j * cw_c + 12, py0 - 24), lbl, fill=INK, font=f_b12)
        mat_b = np.array([b["pos_probs"] for b in bins], dtype=np.float64).T  # n_p x n_b
        for i, pid in enumerate(pos_ids):
            draw.text((px0 - 62, py0 + i * ch_c + ch_c // 2 - 8), pid, fill=PALETTE_POS[i % len(PALETTE_POS)], font=f_b12)
            rmax = max(float(mat_b[i].max()), 1e-4)
            for j in range(n_b):
                val = float(mat_b[i, j])
                rel = val / rmax
                fill_c = _blend_color((245, 243, 238), (44, 102, 168), rel ** 0.85)
                cx0, cy0 = px0 + j * cw_c, py0 + i * ch_c
                draw.rectangle([cx0 + 2, cy0 + 2, cx0 + cw_c - 2, cy0 + ch_c - 2], fill=fill_c, outline=GRID)
                tcol = (255, 255, 255) if rel > 0.55 else INK
                draw.text((cx0 + 12, cy0 + ch_c // 2 - 7), f"{val*100:.0f}%", fill=tcol, font=f_b12)

        # Locking metrics summary box below heatmap
        my0 = py0 + n_p * ch_c + 34
        draw.rounded_rectangle([pC[0] + 24, my0, pC[2] - 24, pC[3] - 24], radius=10, fill=(246, 244, 239), outline=GRID)
        draw.text((pC[0] + 40, my0 + 16), "Line-Packet Boundary Statistics", fill=INK, font=f_b14)
        p_se_val = lpl.get('line_start_vs_end_p', 1)
        p_se_str = "<1e-300" if p_se_val == 0.0 else f"{p_se_val:.2e}"
        stats_lines = [
            f"Unigram POS entropy H(POS):            {lpl.get('pos_unigram_entropy_bits', 0):.3f} bits",
            f"Within-line H(POS_t | POS_t-1):        {lpl.get('pos_cond_entropy_within_line_bits', 0):.3f} bits",
            f"Cross-line  H(POS_t | POS_t-1):        {lpl.get('pos_cond_entropy_cross_line_bits', 0):.3f} bits",
            f"Line-start vs line-end chi2:           {lpl.get('line_start_vs_end_chi2', 0):.1f} (p={p_se_str})",
            f"Within-line exact word repetition:     {lpl.get('within_line_word_rep_rate', 0)*100:.2f}%",
            f"Cross-line exact word repetition:      {lpl.get('cross_line_word_rep_rate', 0)*100:.2f}% (z={lpl.get('within_vs_cross_word_rep_z', 0):+.2f})",
        ]
        for idx, line_s in enumerate(stats_lines):
            draw.text((pC[0] + 40, my0 + 48 + idx * 24), line_s, fill=INK, font=f_m12)

    # Panel D: Top State-Transition Laws & Line Templates (bottom-right)
    pD = (1504, 646, 2204, 1404)
    _draw_panel_box(draw, pD, "D. Top State-Transition Laws & Templates", "Empirical root-preserving affix transitions & canonical RLE lines")
    tx0, ty0 = pD[0] + 22, pD[1] + 82
    draw.text((tx0, ty0), "TOP STATE-TRANSITION LAWS (p1-R-s1 -> p2-R-s2)", fill=(194, 77, 54), font=f_b12)
    laws = state_laws.get("laws", [])[:9]
    for idx, lw in enumerate(laws):
        y = ty0 + 24 + idx * 34
        ex = lw["examples"][0] if lw["examples"] else {}
        ex_s = f"{ex.get('w1','')}->{ex.get('w2','')}"
        draw.text((tx0, y), f"{lw['from_state']} -> {lw['to_state']}", fill=INK, font=f_m12)
        draw.text((tx0 + 290, y), f"n={lw['count']:>3} | lift={lw['lift_over_base_to']:.2f}x | {ex_s}", fill=MUTED, font=f_m12)

    ty1 = ty0 + 365
    draw.line([tx0, ty1 - 12, pD[2] - 24, ty1 - 12], fill=GRID, width=2)
    draw.text((tx0, ty1), "TOP CANONICAL RLE LINE TEMPLATES (collapsed runs)", fill=(44, 102, 168), font=f_b12)
    rles = line_templates.get("top_rle_templates", [])[:8]
    for idx, tpl in enumerate(rles):
        y = ty1 + 24 + idx * 36
        draw.text((tx0, y), f"n={tpl['count']:>3} ({tpl['share']*100:4.1f}%)  {tpl['template'][:42]}", fill=INK, font=f_m12)
        if tpl.get("examples"):
            draw.text((tx0 + 18, y + 16), f"ex: {tpl['examples'][0]['text'][:62]}", fill=MUTED, font=f_12)

    atomic_save_image(out_path, img)


# ---------------------------------------------------------------------------
# End-to-end Pipeline
# ---------------------------------------------------------------------------

def run_pipeline(
    corpus_path: Path,
    morphology_path: Path,
    out_json: Path,
    plate_pos: Path,
    plate_discourse: Path,
    alphabet_path: Optional[Path] = None,
    n_perms_agree: int = 1000,
    n_perms_hmm: int = 200,
    seed: int = 42,
) -> Dict[str, Any]:
    t0 = time.time()
    with open(corpus_path, "r", encoding="utf-8") as f:
        corpus = json.load(f)
    with open(morphology_path, "r", encoding="utf-8") as f:
        morphology = json.load(f)

    data = extract_corpus_structures(corpus, morphology)
    word_pos, pos_inventory, bigram_pos_transitions, clustering_meta = induce_pos_classes(
        data, seed=seed
    )
    agreement_vs_transform, state_transition_laws = analyze_agreement_vs_transform(
        data, n_perms=n_perms_agree, seed=seed
    )
    top_collocations = mine_collocations(data, word_pos)
    line_templates = analyze_line_templates(data, word_pos, pos_inventory)
    paragraph_discourse_schema = fit_paragraph_discourse_schema(
        data, word_pos, pos_inventory, n_perms=n_perms_hmm, seed=seed
    )

    result = {
        "meta": {
            "source_corpus": str(corpus_path),
            "source_morphology": str(morphology_path),
            "source_alphabet": str(alphabet_path) if alphabet_path else None,
            "n_pages": data["n_pages"],
            "total_lines": len(data["lines"]),
            "total_tokens": data["total_tokens"],
            "unique_word_types": len(data["vocab"]),
            "clustering": clustering_meta,
            "elapsed_seconds": round(time.time() - t0, 2),
        },
        "word_pos": word_pos,
        "pos_inventory": pos_inventory,
        "bigram_pos_transitions": bigram_pos_transitions,
        "agreement_vs_transform": agreement_vs_transform,
        "state_transition_laws": state_transition_laws,
        "top_collocations": top_collocations,
        "line_templates": line_templates,
        "paragraph_discourse_schema": paragraph_discourse_schema,
    }

    atomic_write_json(out_json, result)
    render_pos_grammar_plate(
        plate_pos, pos_inventory, bigram_pos_transitions, agreement_vs_transform, clustering_meta
    )
    render_discourse_schema_plate(
        plate_discourse, paragraph_discourse_schema, line_templates, state_transition_laws
    )
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description="Unsupervised distributional syntax & discourse induction")
    ap.add_argument("--corpus", type=Path, default=Path("data/lang/corpus.json"))
    ap.add_argument("--morphology", type=Path, default=Path("data/lang/morphology.json"))
    ap.add_argument("--alphabet", type=Path, default=Path("data/lang/alphabet.json"))
    ap.add_argument("--out", type=Path, default=Path("data/lang/syntax.json"))
    ap.add_argument("--plate-pos", type=Path, default=Path("data/lang/plates/syntax_pos_grammar.png"))
    ap.add_argument("--plate-discourse", type=Path, default=Path("data/lang/plates/syntax_discourse_schema.png"))
    ap.add_argument("--perms-agree", type=int, default=1000)
    ap.add_argument("--perms-hmm", type=int, default=200)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    res = run_pipeline(
        corpus_path=args.corpus,
        morphology_path=args.morphology,
        out_json=args.out,
        plate_pos=args.plate_pos,
        plate_discourse=args.plate_discourse,
        alphabet_path=args.alphabet if args.alphabet.exists() else None,
        n_perms_agree=args.perms_agree,
        n_perms_hmm=args.perms_hmm,
        seed=args.seed,
    )
    avt = res["agreement_vs_transform"]
    pm = avt["permutation_test"]["metrics"]
    pds = res["paragraph_discourse_schema"]
    print(f"[syntax] Done in {res['meta']['elapsed_seconds']:.2f}s")
    print(f"[syntax] K={res['meta']['clustering']['selected_k']} POS classes (sil={res['meta']['clustering']['selected_silhouette']:.4f})")
    print(f"[syntax] Agreement full-frame: {pm['agreement_full_frame']['observed']} (z={pm['agreement_full_frame']['z_score']:+.2f}, p={pm['agreement_full_frame']['p_upper']:.5f})")
    print(f"[syntax] State-transformation: {pm['state_transformation']['observed']} (z={pm['state_transformation']['z_score']:+.2f}, p={pm['state_transformation']['p_upper']:.5f})")
    print(f"[syntax] Discourse HMM dBIC={pds['model_fit']['delta_bic_improvement']:+.1f}, shuffle z={pds['model_fit']['position_shuffle_z']:+.2f}")


if __name__ == "__main__":
    main()
