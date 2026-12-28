#!/usr/bin/env python3
"""
Unsupervised Morphology, Inflectional Paradigms, Gallows-Infixation,
Multiplicity Quantifiers, and Phonotactic Sonority Induction (Phase 2).

STRICT TABULA RASA:
- Zero external linguistic dictionaries, historical hypotheses, or pre-existing
  transcription systems. All morphological, phonotactic, and distributional
  structures are induced 100% empirically from corpus.json and alphabet.json.
- Outputs written atomically (.tmp + os.replace()).
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

# ---------------------------------------------------------------------------
# Atomic I/O helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path | str, payload: Any, indent: int = 2) -> None:
    """Atomically write JSON via temporary file + os.replace()."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=indent, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, dest)


def atomic_save_image(img: Image.Image, path: Path | str) -> None:
    """Atomically save PIL image via temporary file + os.replace()."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.png")
    img.save(tmp, format="PNG")
    os.replace(tmp, dest)


# ---------------------------------------------------------------------------
# Benjamini-Hochberg FDR helper
# ---------------------------------------------------------------------------

def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Compute Benjamini-Hochberg adjusted q-values preserving input order."""
    n = len(p_values)
    if n == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    q_vals = [1.0] * n
    prev = 1.0
    for rank_idx in range(n - 1, -1, -1):
        orig_idx, p = indexed[rank_idx]
        rank = rank_idx + 1
        adj = min(prev, float(p) * n / rank)
        adj = max(0.0, min(1.0, adj))
        q_vals[orig_idx] = adj
        prev = adj
    return q_vals


# ---------------------------------------------------------------------------
# Alphabet & Corpus ingestion (schema-flexible for alphabet.json)
# ---------------------------------------------------------------------------

def infer_sukhotin_classes(word_counts: Dict[str, int]) -> Tuple[Dict[str, str], Dict[str, float]]:
    """Pure empirical Sukhotin vowel/consonant induction fallback."""
    chars = sorted({c for w in word_counts for c in w})
    if not chars:
        return {}, {}
    idx = {c: i for i, c in enumerate(chars)}
    k = len(chars)
    adj = np.zeros((k, k), dtype=np.float64)
    for w, cnt in word_counts.items():
        if len(w) < 2:
            continue
        for i in range(len(w) - 1):
            a, b = idx[w[i]], idx[w[i + 1]]
            adj[a, b] += cnt
            adj[b, a] += cnt
    # Zero diagonal per Sukhotin
    np.fill_diagonal(adj, 0.0)
    row_sums = adj.sum(axis=1).copy()
    initial_scores = row_sums.copy()
    vowels = set()
    # Iteratively pick highest remaining positive row sum
    while len(vowels) < max(1, k // 2):
        best_i = -1
        best_val = 0.0
        for i in range(k):
            if i not in vowels and row_sums[i] > best_val:
                best_val = row_sums[i]
                best_i = i
        if best_i < 0:
            break
        vowels.add(best_i)
        for j in range(k):
            if j not in vowels:
                row_sums[j] -= 2.0 * adj[best_i, j]
    classes = {c: ("vowel" if idx[c] in vowels else "consonant") for c in chars}
    max_s = float(np.max(initial_scores)) if np.max(initial_scores) > 0 else 1.0
    scores = {c: float(initial_scores[idx[c]] / max_s) for c in chars}
    return classes, scores


def _extract_grapheme_entries(alphabet_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract list of grapheme dicts from flexible alphabet.json schema."""
    if not isinstance(alphabet_data, dict):
        return []
    for key in ("graphemes", "alphabet", "symbols", "canonical_graphemes", "clusters"):
        val = alphabet_data.get(key)
        if isinstance(val, list) and val and isinstance(val[0], dict):
            return val
        if isinstance(val, dict) and val:
            out = []
            for k, v in val.items():
                if isinstance(v, dict):
                    entry = dict(v)
                    entry.setdefault("symbol", k if len(k) == 1 else v.get("char", v.get("symbol", "")))
                    entry.setdefault("gid", k)
                    out.append(entry)
            if out:
                return out
    return []


def load_alphabet_info(
    alphabet_data: Optional[Dict[str, Any]],
    word_counts: Dict[str, int],
) -> Dict[str, Any]:
    """
    Parse Sukhotin V/C class, gallows set, and empirical topological features
    from alphabet.json, with pure empirical fallback if fields are missing.
    """
    char_class: Dict[str, str] = {}
    char_is_gallows: Dict[str, bool] = {}
    char_sukhotin_score: Dict[str, float] = {}
    char_meta: Dict[str, Dict[str, Any]] = {}

    entries = _extract_grapheme_entries(alphabet_data or {})
    for ent in entries:
        sym = ent.get("symbol") or ent.get("char") or ent.get("letter") or ent.get("glyph")
        if not sym or not isinstance(sym, str) or len(sym) != 1:
            continue
        role_raw = str(
            ent.get("sukhotin_class")
            or ent.get("phon_class")
            or ent.get("class")
            or ent.get("role")
            or ent.get("vc_class")
            or ""
        ).lower()
        sub_tier = str(ent.get("sub_tier") or ent.get("tier") or "").lower()
        is_vowel = ("vowel" in role_raw) or (role_raw == "v") or bool(ent.get("is_vowel", False))
        is_gallows = (
            ("gallows" in role_raw)
            or ("gallows" in sub_tier)
            or bool(ent.get("is_gallows", False))
            or bool(ent.get("gallows", False))
            or bool(ent.get("tall_gallows", False))
        )
        char_class[sym] = "vowel" if is_vowel else "consonant"
        char_is_gallows[sym] = is_gallows
        score = ent.get("sukhotin_score", ent.get("vowel_score"))
        if isinstance(score, (int, float)):
            char_sukhotin_score[sym] = float(score)
        char_meta[sym] = ent

    # Fallback: identify tall gallows via rel_ascender if none explicitly flagged
    if entries and not any(char_is_gallows.values()):
        asc_vals = []
        for sym, ent in char_meta.items():
            asc = ent.get("rel_ascender", ent.get("ascender_height", ent.get("ascender")))
            if isinstance(asc, (int, float)):
                asc_vals.append((sym, float(asc)))
        if len(asc_vals) >= 6:
            vals = np.array([v for _, v in asc_vals], dtype=np.float64)
            med = float(np.median(vals))
            mad = float(np.median(np.abs(vals - med))) + 1e-6
            # Flag upper outliers (> med + 2.2 * MAD and > med + 0.15)
            thresh = max(med + 2.2 * mad, med + 0.15)
            for sym, v in asc_vals:
                if v >= thresh:
                    char_is_gallows[sym] = True

    # Ensure every corpus character has a Sukhotin class
    corpus_chars = sorted({c for w in word_counts for c in w})
    if not char_class or any(c not in char_class for c in corpus_chars):
        fb_classes, fb_scores = infer_sukhotin_classes(word_counts)
        for c in corpus_chars:
            char_class.setdefault(c, fb_classes.get(c, "consonant"))
            char_is_gallows.setdefault(c, False)
            char_sukhotin_score.setdefault(c, fb_scores.get(c, 0.5))
    else:
        _, fb_scores = infer_sukhotin_classes(word_counts)
        for c in corpus_chars:
            char_sukhotin_score.setdefault(c, fb_scores.get(c, 0.5))

    vowels = sorted([c for c in corpus_chars if char_class.get(c) == "vowel"])
    gallows = sorted([c for c in corpus_chars if char_is_gallows.get(c, False)])
    consonants = sorted([c for c in corpus_chars if char_class.get(c) != "vowel" and not char_is_gallows.get(c, False)])

    # Check if top-level lists exist in alphabet_data
    if not gallows and isinstance(alphabet_data, dict):
        for gkey in ("gallows", "gallows_symbols", "tall_gallows"):
            gv = alphabet_data.get(gkey)
            if isinstance(gv, list):
                for item in gv:
                    if isinstance(item, str) and len(item) == 1 and item in corpus_chars:
                        char_is_gallows[item] = True
                gallows = sorted([c for c in corpus_chars if char_is_gallows.get(c, False)])
                consonants = sorted([c for c in corpus_chars if char_class.get(c) != "vowel" and not char_is_gallows.get(c, False)])
                if gallows:
                    break

    return {
        "chars": corpus_chars,
        "char_class": char_class,
        "char_is_gallows": char_is_gallows,
        "char_sukhotin_score": char_sukhotin_score,
        "vowels": vowels,
        "consonants": consonants,
        "gallows": gallows,
        "char_meta": char_meta,
    }


def flatten_corpus(corpus_data: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    """Flatten corpus.json pages/lines/words into token list and word count map."""
    tokens: List[Dict[str, Any]] = []
    word_counts: Dict[str, int] = collections.Counter()
    pages = corpus_data.get("pages", {})
    for page_id, pdata in pages.items():
        genre = pdata.get("genre", "unknown")
        quill = pdata.get("quill", "unknown")
        lines = pdata.get("lines", [])
        n_lines = max(1, len(lines))
        for line in lines:
            lidx = int(line.get("line_idx", 0))
            context = line.get("context", "paragraph")
            words = line.get("words", [])
            n_words = len(words)
            for wpos, w in enumerate(words):
                text = str(w.get("text", "")).strip()
                if not text:
                    continue
                word_counts[text] += 1
                obj_traits = w.get("obj_traits") or {}
                tokens.append({
                    "page_id": page_id,
                    "genre": genre,
                    "quill": quill,
                    "context": context,
                    "line_idx": lidx,
                    "rel_line_idx": float(lidx) / max(1, n_lines - 1) if n_lines > 1 else 0.0,
                    "text": text,
                    "pos_in_line": int(w.get("pos_in_line", wpos)),
                    "line_len": int(w.get("line_len", n_words)),
                    "is_para_init": bool(w.get("is_para_init", False)),
                    "nearest_object_type": w.get("nearest_object_type"),
                    "band_or_branch_count": obj_traits.get("band_or_branch_count"),
                    "dominant_pigment": obj_traits.get("dominant_pigment"),
                    "aspect_ratio": obj_traits.get("aspect_ratio"),
                    "ring_idx": w.get("ring_idx", obj_traits.get("ring_idx", lidx if context == "polar_ring" else None)),
                })
    return tokens, dict(word_counts)


# ---------------------------------------------------------------------------
# 1. Harris Branching Entropy + Iterative MDL Morpheme Segmentation
# ---------------------------------------------------------------------------

def compute_harris_entropy(word_counts: Dict[str, int]) -> Dict[str, Any]:
    """
    Compute type-weighted Harris successor entropy H_succ(prefix) and
    predecessor entropy H_pred(suffix), including end/start boundary markers.
    """
    words = sorted(word_counts.keys())
    succ_dist: Dict[str, Dict[str, int]] = collections.defaultdict(lambda: collections.Counter())
    pred_dist: Dict[str, Dict[str, int]] = collections.defaultdict(lambda: collections.Counter())

    EOW = "$"
    BOW = "^"

    for w in words:
        n = len(w)
        # Forward prefixes: "", w[:1], ..., w
        for i in range(n + 1):
            pref = w[:i]
            nxt = w[i] if i < n else EOW
            succ_dist[pref][nxt] += 1
        # Backward suffixes: "", w[-1:], ..., w
        for i in range(n + 1):
            suff = w[n - i:] if i > 0 else ""
            prv = w[n - i - 1] if i < n else BOW
            pred_dist[suff][prv] += 1

    def _entropy(counter: Dict[str, int]) -> Tuple[float, int]:
        total = sum(counter.values())
        if total <= 0:
            return 0.0, 0
        h = 0.0
        for v in counter.values():
            p = v / total
            h -= p * math.log2(p)
        return h, len(counter)

    h_succ: Dict[str, float] = {}
    v_succ: Dict[str, int] = {}
    for pref, ctr in succ_dist.items():
        h, v = _entropy(ctr)
        h_succ[pref] = h
        v_succ[pref] = v

    h_pred: Dict[str, float] = {}
    v_pred: Dict[str, int] = {}
    for suff, ctr in pred_dist.items():
        h, v = _entropy(ctr)
        h_pred[suff] = h
        v_pred[suff] = v

    # Aggregate mean entropy by position (1..8) for visualization
    max_pos = 8
    fwd_by_pos: List[List[float]] = [[] for _ in range(max_pos)]
    bwd_by_pos: List[List[float]] = [[] for _ in range(max_pos)]
    fwd_v_by_pos: List[List[int]] = [[] for _ in range(max_pos)]
    bwd_v_by_pos: List[List[int]] = [[] for _ in range(max_pos)]

    for w in words:
        n = len(w)
        for i in range(1, min(n, max_pos + 1)):
            fwd_by_pos[i - 1].append(h_succ.get(w[:i], 0.0))
            fwd_v_by_pos[i - 1].append(v_succ.get(w[:i], 0))
            bwd_by_pos[i - 1].append(h_pred.get(w[n - i:], 0.0))
            bwd_v_by_pos[i - 1].append(v_pred.get(w[n - i:], 0))

    position_profile = []
    for k in range(max_pos):
        if fwd_by_pos[k]:
            position_profile.append({
                "pos": k + 1,
                "mean_h_succ": float(np.mean(fwd_by_pos[k])),
                "sem_h_succ": float(np.std(fwd_by_pos[k]) / math.sqrt(len(fwd_by_pos[k]))),
                "mean_v_succ": float(np.mean(fwd_v_by_pos[k])),
                "mean_h_pred": float(np.mean(bwd_by_pos[k])) if bwd_by_pos[k] else 0.0,
                "sem_h_pred": float(np.std(bwd_by_pos[k]) / math.sqrt(len(bwd_by_pos[k]))) if bwd_by_pos[k] else 0.0,
                "mean_v_pred": float(np.mean(bwd_v_by_pos[k])) if bwd_v_by_pos[k] else 0.0,
                "n_types": len(fwd_by_pos[k]),
            })

    return {
        "h_succ": h_succ,
        "v_succ": v_succ,
        "h_pred": h_pred,
        "v_pred": v_pred,
        "position_profile": position_profile,
    }


def _string_char_bits(s: str, char_logp: Dict[str, float], fallback_bits: float) -> float:
    if not s:
        return 0.0
    return sum(char_logp.get(c, fallback_bits) for c in s) + 1.5


def _score_candidate_affixes(
    word_counts: Dict[str, int],
    harris: Dict[str, Any],
    max_len: int = 4,
    min_types: int = 5,
    max_candidates: int = 60,
) -> Tuple[List[str], List[str], Dict[str, float], Dict[str, float]]:
    """
    Mine high-potential prefix and suffix candidates combining:
    1. Harris branching-entropy peak & magnitude
    2. Paradigmatic stem/remainder sharing (remainders shared across >=2 affixes or bare)
    3. Type & token productivity
    """
    h_succ = harris["h_succ"]
    h_pred = harris["h_pred"]
    vocab = set(word_counts.keys())
    n_types = max(1, len(vocab))

    # Index prefix -> set of remainders, and suffix -> set of stems
    pref_rems: Dict[str, set] = collections.defaultdict(set)
    suff_stems: Dict[str, set] = collections.defaultdict(set)
    rem_prefs: Dict[str, set] = collections.defaultdict(set)
    stem_suffs: Dict[str, set] = collections.defaultdict(set)

    for w in vocab:
        nw = len(w)
        if nw < 2:
            continue
        lim = min(max_len, nw - 1)
        for i in range(1, lim + 1):
            p = w[:i]
            rem = w[i:]
            pref_rems[p].add(rem)
            rem_prefs[rem].add(p)
        for j in range(1, lim + 1):
            s = w[nw - j:]
            st = w[:nw - j]
            suff_stems[s].add(st)
            stem_suffs[st].add(s)

    # Global base entropies
    base_h_succ = max(0.5, h_succ.get("", 2.0))
    base_h_pred = max(0.5, h_pred.get("", 2.0))

    # Adapt min_types smoothly for very small synthetic corpora
    eff_min_types = min(min_types, max(3, int(0.015 * n_types)))

    pref_scores: Dict[str, float] = {}
    for p, rems in pref_rems.items():
        if len(rems) < eff_min_types:
            continue
        hs = h_succ.get(p, 0.0)
        hs_prev = h_succ.get(p[:-1], 0.0)
        hs_jump = hs - hs_prev
        # Count remainders that appear bare or with another prefix
        shared = sum(1 for r in rems if (r in vocab) or (len(rem_prefs[r]) >= 2))
        share_ratio = shared / max(1, len(rems))
        tok_cnt = sum(word_counts[p + r] for r in rems)
        # Productivity score (favors high entropy, positive jump, shared stems)
        ent_factor = max(0.1, hs / base_h_succ)
        jump_bonus = 1.0 + max(-0.3, min(1.0, hs_jump / 1.5))
        score = math.log1p(len(rems)) * math.log1p(shared + 1) * (0.4 + share_ratio) * ent_factor * jump_bonus
        if hs >= 0.45 * base_h_succ or shared >= max(3, eff_min_types):
            pref_scores[p] = float(score)

    suff_scores: Dict[str, float] = {}
    for s, sts in suff_stems.items():
        if len(sts) < eff_min_types:
            continue
        hp = h_pred.get(s, 0.0)
        hp_prev = h_pred.get(s[1:], 0.0)
        hp_jump = hp - hp_prev
        shared = sum(1 for st in sts if (st in vocab) or (len(stem_suffs[st]) >= 2))
        share_ratio = shared / max(1, len(sts))
        ent_factor = max(0.1, hp / base_h_pred)
        jump_bonus = 1.0 + max(-0.3, min(1.0, hp_jump / 1.5))
        score = math.log1p(len(sts)) * math.log1p(shared + 1) * (0.4 + share_ratio) * ent_factor * jump_bonus
        if hp >= 0.45 * base_h_pred or shared >= max(3, eff_min_types):
            suff_scores[s] = float(score)

    # Also evaluate Harris entropy peak score for every split directly
    top_prefs = [k for k, _ in sorted(pref_scores.items(), key=lambda kv: kv[1], reverse=True)[:max_candidates]]
    top_suffs = [k for k, _ in sorted(suff_scores.items(), key=lambda kv: kv[1], reverse=True)[:max_candidates]]

    return top_prefs, top_suffs, pref_scores, suff_scores


def _compute_mdl_cost(
    word_counts: Dict[str, int],
    seg: Dict[str, Tuple[str, str, str]],
    char_logp: Dict[str, float],
    fallback_bits: float,
    alpha_type_weight: float = 1.0,
) -> Tuple[float, float, float]:
    """
    Compute two-part MDL description length (in bits):
      Total = LexiconBits + CorpusEncodingBits
    Uses type + log-token effective weight to balance lexical generalization
    and token-frequency fidelity.
    """
    pref_cnt: Dict[str, float] = collections.Counter()
    root_cnt: Dict[str, float] = collections.Counter()
    suff_cnt: Dict[str, float] = collections.Counter()
    total_w = 0.0

    for w, (p, r, s) in seg.items():
        fw = alpha_type_weight + math.log1p(word_counts.get(w, 1))
        pref_cnt[p] += fw
        root_cnt[r] += fw
        suff_cnt[s] += fw
        total_w += fw

    if total_w <= 0.0:
        return 0.0, 0.0, 0.0

    # Lexicon cost: unique prefixes (excluding ""), unique roots, unique suffixes (excluding "")
    lex_bits = 0.0
    for p in pref_cnt:
        if p:
            lex_bits += _string_char_bits(p, char_logp, fallback_bits)
    for r in root_cnt:
        lex_bits += _string_char_bits(r, char_logp, fallback_bits)
    for s in suff_cnt:
        if s:
            lex_bits += _string_char_bits(s, char_logp, fallback_bits)

    # Corpus encoding cost (3-slot code)
    enc_bits = 0.0
    log_tw = math.log2(total_w)
    for cnt in pref_cnt.values():
        enc_bits += cnt * (log_tw - math.log2(cnt))
    for cnt in root_cnt.values():
        enc_bits += cnt * (log_tw - math.log2(cnt))
    for cnt in suff_cnt.values():
        enc_bits += cnt * (log_tw - math.log2(cnt))

    return lex_bits + enc_bits, lex_bits, enc_bits


def _resolve_affix_overlap(
    word_counts: Dict[str, int],
    seg: Dict[str, Tuple[str, str, str]],
    active_prefs: set,
    active_suffs: set,
    char_logp: Dict[str, float],
    fallback_bits: float,
) -> Tuple[set, set]:
    """
    Prune composite/redundant affixes (e.g., if affix 'ab' is strictly worse
    or equivalent to atomic 'a', or affix only matches a tiny handful of roots
    compared to its MDL overhead).
    """
    # Compute root-support counts under current segmentation
    p_roots = collections.defaultdict(set)
    s_roots = collections.defaultdict(set)
    for w, (p, r, s) in seg.items():
        if p:
            p_roots[p].add(r)
        if s:
            s_roots[s].add(r)

    min_support = 3 if len(word_counts) < 300 else 6
    new_prefs = {p for p in active_prefs if len(p_roots[p]) >= min_support}
    new_suffs = {s for s in active_suffs if len(s_roots[s]) >= min_support}
    return new_prefs, new_suffs


def induce_morphology(
    word_counts: Dict[str, int],
    alphabet_info: Dict[str, Any],
    max_affix_len: int = 4,
    max_iters: int = 8,
    min_root_len: int = 2,
) -> Dict[str, Any]:
    """
    Harris Branching-Entropy + Iterative MDL Morpheme Segmentation.

    Segments every unique word type into:
      {"prefix": str, "root": str, "gallows_infix": str|None,
       "multiplicity": int, "suffix": str, "stem": str}
    Guarantees prefix + stem + suffix == word for every word type.
    """
    harris = compute_harris_entropy(word_counts)
    h_succ = harris["h_succ"]
    h_pred = harris["h_pred"]
    vocab = sorted(word_counts.keys())

    # Character unigram distribution for MDL lexicon coding
    char_counts: Dict[str, int] = collections.Counter()
    total_chars = 0
    for w, cnt in word_counts.items():
        for c in w:
            char_counts[c] += cnt
            total_chars += cnt
    total_chars = max(1, total_chars)
    char_logp = {c: -math.log2(cnt / total_chars) for c, cnt in char_counts.items()}
    fallback_bits = math.log2(max(2, len(char_counts)))

    # Initial candidate affixes from Harris + paradigmatic sharing
    cand_prefs, cand_suffs, pref_scores, suff_scores = _score_candidate_affixes(
        word_counts, harris, max_len=max_affix_len, min_types=5, max_candidates=60
    )

    # Initial unsegmented baseline
    seg: Dict[str, Tuple[str, str, str]] = {w: ("", w, "") for w in vocab}
    base_mdl, base_lex, base_enc = _compute_mdl_cost(word_counts, seg, char_logp, fallback_bits)

    # Adapt min_root_len smoothly if corpus has very short words
    median_len = float(np.median([len(w) for w in vocab])) if vocab else 4.0
    eff_min_root = 1 if median_len < 3.5 else min_root_len

    # Helper: compute exact optimal (p, r, s) for a single word under current model
    def _best_split_for_word(
        w: str,
        p_set: set,
        s_set: set,
        p_cost: Dict[str, float],
        r_cost: Dict[str, float],
        s_cost: Dict[str, float],
        new_root_penalty: float,
    ) -> Tuple[str, str, str]:
        nw = len(w)
        # Option 0: unsegmented
        best_tri = ("", w, "")
        rc0 = r_cost.get(w)
        if rc0 is None:
            rc0 = new_root_penalty + _string_char_bits(w, char_logp, fallback_bits)
        best_score = p_cost.get("", 4.0) + rc0 + s_cost.get("", 4.0)

        if nw <= eff_min_root:
            return best_tri

        max_p = min(max_affix_len, nw - eff_min_root)
        max_s = min(max_affix_len, nw - eff_min_root)

        valid_p = [""]
        for i in range(1, max_p + 1):
            p = w[:i]
            if p in p_set:
                valid_p.append(p)

        valid_s = [""]
        for j in range(1, max_s + 1):
            s = w[nw - j:]
            if s in s_set:
                valid_s.append(s)

        for p in valid_p:
            lp = len(p)
            pc = p_cost.get(p, 10.0)
            for s in valid_s:
                if p == "" and s == "":
                    continue
                ls = len(s)
                if nw - lp - ls < eff_min_root:
                    continue
                r = w[lp:nw - ls]
                sc = s_cost.get(s, 10.0)
                rc = r_cost.get(r)
                if rc is None:
                    # Unseen root pays lexicon cost amortized slightly
                    rc = new_root_penalty + _string_char_bits(r, char_logp, fallback_bits)
                # Tiny Harris tie-breaker ONLY when scores are very close
                h_bonus = 0.0
                if lp > 0:
                    h_bonus += 0.18 * (h_succ.get(p, 0.0) - h_succ.get(p[:-1], 0.0))
                if ls > 0:
                    h_bonus += 0.18 * (h_pred.get(s, 0.0) - h_pred.get(s[1:], 0.0))
                score = pc + rc + sc - h_bonus
                if score < best_score:
                    best_score = score
                    best_tri = (p, r, s)
        return best_tri

    # Step 1: Greedy MDL promotion of candidate prefixes & suffixes
    # Evaluate each candidate affix independently against current lexicon
    active_prefs: set = set()
    active_suffs: set = set()

    # Build fast word-lists indexed by candidate prefix/suffix
    pref_words: Dict[str, List[str]] = {p: [w for w in vocab if w.startswith(p) and len(w) > len(p) + eff_min_root - 1] for p in cand_prefs}
    suff_words: Dict[str, List[str]] = {s: [w for w in vocab if w.endswith(s) and len(w) > len(s) + eff_min_root - 1] for s in cand_suffs}

    def _model_costs(cur_seg: Dict[str, Tuple[str, str, str]]) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, float], float]:
        pc: Dict[str, float] = collections.Counter()
        rc: Dict[str, float] = collections.Counter()
        sc: Dict[str, float] = collections.Counter()
        tot = 0.0
        for w, (p, r, s) in cur_seg.items():
            fw = 1.0 + math.log1p(word_counts.get(w, 1))
            pc[p] += fw
            rc[r] += fw
            sc[s] += fw
            tot += fw
        log_t = math.log2(max(1.0, tot))
        p_cost = {k: log_t - math.log2(v) for k, v in pc.items()}
        r_cost = {k: log_t - math.log2(v) for k, v in rc.items()}
        s_cost = {k: log_t - math.log2(v) for k, v in sc.items()}
        # New root penalty in bits (relative to average existing root freq)
        return p_cost, r_cost, s_cost, log_t * 0.45

    # Seed with top-scoring non-redundant prefixes/suffixes that yield paradigm sharing
    def _build_seed_set(
        cands: List[str],
        word_map: Dict[str, List[str]],
        is_prefix: bool,
        max_seed: int = 24,
    ) -> set:
        selected: set = set()
        vocab_set = set(vocab)
        # First pass: collect bare-stem & multi-affix hit ratios
        rem_to_affs: Dict[str, set] = collections.defaultdict(set)
        for a in cands:
            la = len(a)
            for w in word_map[a]:
                rem = w[la:] if is_prefix else w[:-la]
                if len(rem) >= eff_min_root:
                    rem_to_affs[rem].add(a)

        # Evaluate net MDL saving if affix `a` strips off its shared remainders
        gains = []
        for a in cands:
            la = len(a)
            matched_rems = []
            for w in word_map[a]:
                rem = w[la:] if is_prefix else w[:-la]
                if len(rem) >= eff_min_root and (rem in vocab_set or len(rem_to_affs[rem]) >= 2):
                    matched_rems.append((w, rem))
            if len(matched_rems) < (3 if len(vocab) < 300 else 5):
                continue
            # Approximate exact MDL saving:
            # Each matched word whose remainder is already known saves the word's lexicon bits
            # minus slot encoding cost (~4-6 bits)
            saved_lex = sum(_string_char_bits(w, char_logp, fallback_bits) for w, _ in matched_rems)
            # Only pay remainder lexicon once if remainder not in vocab
            new_rems = {r for _, r in matched_rems if r not in vocab_set}
            new_rem_cost = sum(_string_char_bits(r, char_logp, fallback_bits) for r in new_rems)
            aff_cost = _string_char_bits(a, char_logp, fallback_bits)
            est_enc_overhead = sum((1.0 + math.log1p(word_counts[w])) * 2.2 for w, _ in matched_rems)
            # Penalty for overly fragmented 1-char splits whose remainder starts/ends with high-freq pair
            net_gain = saved_lex - new_rem_cost - aff_cost - est_enc_overhead
            if net_gain > 0:
                gains.append((net_gain, a))
        gains.sort(reverse=True)

        # Greedy conflict-aware selection favoring shorter, higher-paradigm affixes
        # when a longer candidate is merely a root-edge char + shorter productive affix.
        cand_map = {a: g for g, a in gains}
        # Re-sort prioritizing high gain weighted softly against unnecessary length
        gains_ranked = sorted(
            gains,
            key=lambda it: -(it[0] / (1.0 + 0.12 * max(0, len(it[1]) - 2))),
        )
        for _, a in gains_ranked:
            if len(selected) >= max_seed:
                break
            ws_a = set(word_map[a])
            blocked = False
            for b in list(selected):
                if (is_prefix and b.startswith(a)) or (not is_prefix and b.endswith(a)):
                    ws_b = set(word_map[b])
                    indep = ws_a - ws_b
                    # Allow shorter `a` if it covers >=35% additional words OR is >=1.6x wider
                    if len(indep) < max(3, int(0.35 * len(ws_a))) and len(ws_a) < 1.6 * len(ws_b):
                        blocked = True
                        break
                elif (is_prefix and a.startswith(b)) or (not is_prefix and a.endswith(b)):
                    # Don't absorb a shorter already-selected affix `b` unless `a` covers >=65% of `b`'s words
                    # (meaning `b` was merely a fragment of true longer affix `a`).
                    ws_b = set(word_map[b])
                    overlap = len(ws_a & ws_b)
                    if overlap < 0.65 * len(ws_b):
                        # Keep both only if `a` has strong independent support
                        indep = ws_a - ws_b
                        if len(indep) < max(5, int(0.5 * len(ws_a))):
                            blocked = True
                            break
            if not blocked:
                selected.add(a)
        # De-absorption: if >=3 selected affixes share the same inner tail/head `t`
        # (e.g. xpu, zpu, vpu, wpu -> pu), prefer the shared core `t` instead of duplicating it!
        core_counts: Dict[str, List[str]] = collections.defaultdict(list)
        for a in list(selected):
            if len(a) >= 2:
                for k in range(1, len(a)):
                    core = a[:k] if is_prefix else a[k:]
                    if len(core) >= 1:
                        core_counts[core].append(a)
        for core, members in sorted(core_counts.items(), key=lambda kv: (-len(kv[1]), -len(kv[0]))):
            if len(members) >= 3 and core in word_map:
                # Check if `core` covers substantially more total words than any single member
                if all(m in selected for m in members):
                    for m in members:
                        selected.discard(m)
                    selected.add(core)
        return selected

    active_prefs = _build_seed_set(cand_prefs, pref_words, is_prefix=True, max_seed=24)
    active_suffs = _build_seed_set(cand_suffs, suff_words, is_prefix=False, max_seed=24)

    # Initial forced-paradigm segmentation (using bare/shared stems)
    vocab_set = set(vocab)
    cand_root_support: Dict[str, int] = collections.Counter()
    for w in vocab:
        nw = len(w)
        p_opts = [""] + [p for p in active_prefs if w.startswith(p) and nw - len(p) >= eff_min_root]
        s_opts = [""] + [s for s in active_suffs if w.endswith(s) and nw - len(s) >= eff_min_root]
        for p in p_opts:
            for s in s_opts:
                if nw - len(p) - len(s) >= eff_min_root:
                    cand_root_support[w[len(p):nw - len(s)]] += 1

    # Seed seg with max root support (tie-break: prefer non-empty affixes with high Harris score)
    init_seg: Dict[str, Tuple[str, str, str]] = {}
    for w in vocab:
        nw = len(w)
        best = ("", w, "")
        best_val = (cand_root_support.get(w, 1), 0, 0.0)
        p_opts = [""] + [p for p in active_prefs if w.startswith(p) and nw - len(p) >= eff_min_root]
        s_opts = [""] + [s for s in active_suffs if w.endswith(s) and nw - len(s) >= eff_min_root]
        for p in p_opts:
            for s in s_opts:
                if nw - len(p) - len(s) < eff_min_root:
                    continue
                r = w[len(p):nw - len(s)]
                sup = cand_root_support.get(r, 1)
                # Require paradigm support >= 2 to strip an affix during seed
                if (p or s) and sup < 2:
                    continue
                n_aff = int(bool(p)) + int(bool(s))
                val = (sup, n_aff, pref_scores.get(p, 0.0) + suff_scores.get(s, 0.0))
                if val > best_val:
                    best_val = val
                    best = (p, r, s)
        init_seg[w] = best

    seg = init_seg
    # Step 2: Iterative MDL EM-like refinement (re-estimate costs -> re-segment -> prune)
    mdl_history = [base_mdl]
    cur_mdl, cur_lex, cur_enc = _compute_mdl_cost(word_counts, seg, char_logp, fallback_bits)
    mdl_history.append(cur_mdl)

    # Also evaluate pool for de-absorbed prefixes/suffixes (don't re-add composite duplicates if core is active)
    all_pref_pool = set(active_prefs)
    all_suff_pool = set(active_suffs)
    for p in cand_prefs[:36]:
        if not any(p.startswith(ap) or ap.startswith(p) for ap in active_prefs if ap != p):
            all_pref_pool.add(p)
    for s in cand_suffs[:36]:
        if not any(s.endswith(asuf) or asuf.endswith(s) for asuf in active_suffs if asuf != s):
            all_suff_pool.add(s)

    for it in range(max_iters):
        p_cost, r_cost, s_cost, new_pen = _model_costs(seg)
        # Allow pool growth on early iterations, locked active set later
        p_eval = all_pref_pool if it < 2 else active_prefs
        s_eval = all_suff_pool if it < 2 else active_suffs
        new_seg: Dict[str, Tuple[str, str, str]] = {}
        changed = 0
        for w in vocab:
            tri = _best_split_for_word(w, p_eval, s_eval, p_cost, r_cost, s_cost, new_pen)
            new_seg[w] = tri
            if tri != seg[w]:
                changed += 1

        new_mdl, new_lex, new_enc = _compute_mdl_cost(word_counts, new_seg, char_logp, fallback_bits)
        # Update active affixes from accepted splits
        next_prefs, next_suffs = _resolve_affix_overlap(
            word_counts, new_seg, {p for p, _, _ in new_seg.values() if p},
            {s for _, _, s in new_seg.values() if s}, char_logp, fallback_bits
        )
        if it == 0 or new_mdl <= cur_mdl + 1e-6 or changed > 0:
            if new_mdl < cur_mdl or it < 2:
                seg = new_seg
                active_prefs = next_prefs
                active_suffs = next_suffs
                cur_mdl, cur_lex, cur_enc = new_mdl, new_lex, new_enc
                mdl_history.append(cur_mdl)
            else:
                break
        if changed == 0 and it >= 2:
            break

    # Final exact single-affix pruning pass: drop any prefix/suffix whose removal lowers MDL
    improved = True
    while improved:
        improved = False
        cur_p_list = sorted({p for p, _, _ in seg.values() if p})
        for p_drop in cur_p_list:
            cand_seg = {
                w: (("", p + r, s) if p == p_drop else (p, r, s))
                for w, (p, r, s) in seg.items()
            }
            m_drop, l_drop, e_drop = _compute_mdl_cost(word_counts, cand_seg, char_logp, fallback_bits)
            if m_drop < cur_mdl - 1e-6:
                seg = cand_seg
                cur_mdl, cur_lex, cur_enc = m_drop, l_drop, e_drop
                improved = True
                break
        if improved:
            continue
        cur_s_list = sorted({s for _, _, s in seg.values() if s})
        for s_drop in cur_s_list:
            cand_seg = {
                w: ((p, r + s, "") if s == s_drop else (p, r, s))
                for w, (p, r, s) in seg.items()
            }
            m_drop, l_drop, e_drop = _compute_mdl_cost(word_counts, cand_seg, char_logp, fallback_bits)
            if m_drop < cur_mdl - 1e-6:
                seg = cand_seg
                cur_mdl, cur_lex, cur_enc = m_drop, l_drop, e_drop
                improved = True
                break

    # Build final word_parses dict including gallows_infix and multiplicity
    gallows_set = set(alphabet_info.get("gallows", []))
    word_parses: Dict[str, Dict[str, Any]] = {}

    # Precompute attested gallows-free stems so root can link cleanly when attested
    all_stems = {r for _, r, _ in seg.values()}
    pref_stats = collections.defaultdict(lambda: {"types": 0, "tokens": 0, "roots": set()})
    suff_stats = collections.defaultdict(lambda: {"types": 0, "tokens": 0, "roots": set()})
    root_stats = collections.defaultdict(lambda: {"types": 0, "tokens": 0, "frames": set(), "prefixes": set(), "suffixes": set()})

    for w in vocab:
        p, stem, s = seg[w]
        assert p + stem + s == w, f"Segmentation invariant failed: {p!r}+{stem!r}+{s!r}!={w!r}"
        # Find internal gallows infix within stem (0 < i < len(stem) - 1)
        g_infix: Optional[str] = None
        root = stem
        if len(stem) >= 3 and gallows_set:
            for i in range(1, len(stem) - 1):
                if stem[i] in gallows_set:
                    g_infix = stem[i]
                    stripped = stem[:i] + stem[i + 1:]
                    if stripped in all_stems:
                        root = stripped
                    break
        # Max consecutive repeat run-length in word
        mult = max_run_length(w)
        word_parses[w] = {
            "prefix": p,
            "root": root,
            "gallows_infix": g_infix,
            "multiplicity": int(mult),
            "suffix": s,
            "stem": stem,
        }
        cnt = word_counts[w]
        if p:
            pref_stats[p]["types"] += 1
            pref_stats[p]["tokens"] += cnt
            pref_stats[p]["roots"].add(stem)
        if s:
            suff_stats[s]["types"] += 1
            suff_stats[s]["tokens"] += cnt
            suff_stats[s]["roots"].add(stem)
        root_stats[stem]["types"] += 1
        root_stats[stem]["tokens"] += cnt
        root_stats[stem]["frames"].add((p, s))
        root_stats[stem]["prefixes"].add(p)
        root_stats[stem]["suffixes"].add(s)

    prefixes_out = [
        {
            "affix": p,
            "type_count": d["types"],
            "token_count": d["tokens"],
            "distinct_roots": len(d["roots"]),
            "h_succ": round(h_succ.get(p, 0.0), 4),
            "h_succ_jump": round(h_succ.get(p, 0.0) - h_succ.get(p[:-1], 0.0), 4),
            "sample_roots": sorted(d["roots"])[:8],
        }
        for p, d in sorted(pref_stats.items(), key=lambda kv: (-len(kv[1]["roots"]), -kv[1]["tokens"]))
    ]
    suffixes_out = [
        {
            "affix": s,
            "type_count": d["types"],
            "token_count": d["tokens"],
            "distinct_roots": len(d["roots"]),
            "h_pred": round(h_pred.get(s, 0.0), 4),
            "h_pred_jump": round(h_pred.get(s, 0.0) - h_pred.get(s[1:], 0.0), 4),
            "sample_roots": sorted(d["roots"])[:8],
        }
        for s, d in sorted(suff_stats.items(), key=lambda kv: (-len(kv[1]["roots"]), -kv[1]["tokens"]))
    ]
    roots_out = [
        {
            "stem": r,
            "type_count": d["types"],
            "token_count": d["tokens"],
            "distinct_frames": len(d["frames"]),
            "distinct_prefixes": len(d["prefixes"]),
            "distinct_suffixes": len(d["suffixes"]),
            "frames": [f"{p}-{s}" for p, s in sorted(d["frames"])[:16]],
        }
        for r, d in sorted(root_stats.items(), key=lambda kv: (-len(kv[1]["frames"]), -kv[1]["tokens"]))[:200]
    ]

    segmented_types = sum(1 for w in vocab if word_parses[w]["prefix"] or word_parses[w]["suffix"])
    segmented_tokens = sum(word_counts[w] for w in vocab if word_parses[w]["prefix"] or word_parses[w]["suffix"])
    total_tokens = max(1, sum(word_counts.values()))

    return {
        "word_parses": word_parses,
        "prefixes": prefixes_out,
        "suffixes": suffixes_out,
        "roots": roots_out,
        "harris_profile": harris["position_profile"],
        "mdl_summary": {
            "baseline_mdl_bits": round(base_mdl, 2),
            "final_mdl_bits": round(cur_mdl, 2),
            "lexicon_bits": round(cur_lex, 2),
            "encoding_bits": round(cur_enc, 2),
            "compression_ratio": round(cur_mdl / max(1.0, base_mdl), 4),
            "bits_saved": round(base_mdl - cur_mdl, 2),
            "mdl_history": [round(x, 2) for x in mdl_history],
            "total_types": len(vocab),
            "total_tokens": sum(word_counts.values()),
            "segmented_types": segmented_types,
            "segmented_type_rate": round(segmented_types / max(1, len(vocab)), 4),
            "segmented_tokens": segmented_tokens,
            "segmented_token_rate": round(segmented_tokens / total_tokens, 4),
            "num_prefixes": len(prefixes_out),
            "num_suffixes": len(suffixes_out),
            "num_unique_stems": len(root_stats),
        },
    }


def max_run_length(word: str) -> int:
    """Return max consecutive identical grapheme run length in word."""
    if not word:
        return 0
    best = 1
    cur = 1
    for i in range(1, len(word)):
        if word[i] == word[i - 1]:
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 1
    return best


def extract_runs(word: str) -> List[Tuple[str, int, int]]:
    """Return list of (char, start_idx, run_len) for all maximal runs."""
    if not word:
        return []
    out = []
    start = 0
    cur_c = word[0]
    for i in range(1, len(word)):
        if word[i] != cur_c:
            out.append((cur_c, start, i - start))
            cur_c = word[i]
            start = i
    out.append((cur_c, start, len(word) - start))
    return out


# ---------------------------------------------------------------------------
# 2. Complete Inflectional Paradigm Tables & Prefix-Suffix Harmony MI
# ---------------------------------------------------------------------------

def _mutual_information_from_codes(a: np.ndarray, b: np.ndarray, n_a: int, n_b: int) -> float:
    """Fast MI (in bits) between integer-coded arrays a and b."""
    n = len(a)
    if n == 0 or n_a <= 1 or n_b <= 1:
        return 0.0
    joint = np.bincount(a * n_b + b, minlength=n_a * n_b).reshape(n_a, n_b).astype(np.float64)
    p_xy = joint / n
    p_x = p_xy.sum(axis=1, keepdims=True)
    p_y = p_xy.sum(axis=0, keepdims=True)
    mask = p_xy > 0
    denom = p_x @ p_y
    return float(np.sum(p_xy[mask] * np.log2(p_xy[mask] / denom[mask])))


def analyze_paradigms(
    word_counts: Dict[str, int],
    word_parses: Dict[str, Dict[str, Any]],
    n_roots: int = 40,
    n_frames: int = 16,
    n_perms: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Mine dense bipartite inflectional paradigm matrices (top 40 roots x top 16
    prefix-suffix frames), run 5,000-permutation tests for paradigm fill density
    (vs marginal-preserving shuffled null) and prefix-suffix harmony MI.
    """
    rng = np.random.default_rng(seed)

    # Gather stem -> frame -> token_count
    stem_frames: Dict[str, Dict[Tuple[str, str], int]] = collections.defaultdict(lambda: collections.Counter())
    stem_tok_total: Dict[str, int] = collections.Counter()
    frame_stems: Dict[Tuple[str, str], set] = collections.defaultdict(set)
    frame_tok_total: Dict[Tuple[str, str], int] = collections.Counter()

    # Track ALL word types for prefix-suffix MI
    all_p_types: List[str] = []
    all_s_types: List[str] = []
    all_p_toks: List[str] = []
    all_s_toks: List[str] = []
    # Track strictly BOTH non-empty (controls for (∅, ∅) trivial coupling!)
    ne_p_types: List[str] = []
    ne_s_types: List[str] = []
    ne_p_toks: List[str] = []
    ne_s_toks: List[str] = []

    for w, cnt in word_counts.items():
        wp = word_parses[w]
        p, st, s = wp["prefix"], wp["stem"], wp["suffix"]
        fr = (p, s)
        stem_frames[st][fr] += cnt
        stem_tok_total[st] += cnt
        frame_stems[fr].add(st)
        frame_tok_total[fr] += cnt
        all_p_types.append(p)
        all_s_types.append(s)
        all_p_toks.extend([p] * cnt)
        all_s_toks.extend([s] * cnt)
        if p and s:
            ne_p_types.append(p)
            ne_s_types.append(s)
            ne_p_toks.extend([p] * cnt)
            ne_s_toks.extend([s] * cnt)

    # Select top frames by number of distinct stems, tie-break token count
    ranked_frames = sorted(
        frame_stems.keys(),
        key=lambda f: (-len(frame_stems[f]), -frame_tok_total[f], f[0], f[1]),
    )[:n_frames]
    frame_labels = [f"{p if p else '∅'}-{s if s else '∅'}" for p, s in ranked_frames]
    frame_idx = {f: i for i, f in enumerate(ranked_frames)}

    # Select top productive roots by distinct frames (within top frames first, then total)
    ranked_roots = sorted(
        stem_frames.keys(),
        key=lambda r: (
            -sum(1 for f in stem_frames[r] if f in frame_idx),
            -len(stem_frames[r]),
            -stem_tok_total[r],
            r,
        ),
    )[:n_roots]
    root_idx = {r: i for i, r in enumerate(ranked_roots)}

    nr = len(ranked_roots)
    nf = len(ranked_frames)
    mat_tokens = np.zeros((nr, nf), dtype=np.int64)
    for i, r in enumerate(ranked_roots):
        for f, cnt in stem_frames[r].items():
            j = frame_idx.get(f)
            if j is not None:
                mat_tokens[i, j] = cnt
    mat_binary = (mat_tokens > 0).astype(np.int64)
    obs_filled = int(mat_binary.sum())
    obs_fill_density = float(obs_filled / max(1, nr * nf))

    # Submatrix permutation test (5,000 perms)
    # Shuffle ALL corpus (stem, frame) type-pair edges while keeping exact stem degrees & frame degrees!
    # Also compute a within-submatrix binary density comparison against uniform token-shuffled assignment.
    all_edge_stems = []
    all_edge_frames = []
    for st, fmap in stem_frames.items():
        for fr, cnt in fmap.items():
            all_edge_stems.append(st)
            all_edge_frames.append(fr)

    # Map to ints for ultra-fast vectorized/loop permutation
    uniq_st = list(stem_frames.keys())
    uniq_fr = list(frame_stems.keys())
    st_map = {s: i for i, s in enumerate(uniq_st)}
    fr_map = {f: i for i, f in enumerate(uniq_fr)}
    e_s = np.array([st_map[s] for s in all_edge_stems], dtype=np.int32)
    e_f = np.array([fr_map[f] for f in all_edge_frames], dtype=np.int32)

    top_s_set = {st_map[r] for r in ranked_roots}
    top_f_set = {fr_map[f] for f in ranked_frames}
    is_top_s = np.array([x in top_s_set for x in e_s], dtype=bool)
    # Remap top roots/frames to 0..nr-1, 0..nf-1
    s_to_top = np.full(len(uniq_st), -1, dtype=np.int32)
    for i, r in enumerate(ranked_roots):
        s_to_top[st_map[r]] = i
    f_to_top = np.full(len(uniq_fr), -1, dtype=np.int32)
    for j, f in enumerate(ranked_frames):
        f_to_top[fr_map[f]] = j
    e_s_top = s_to_top[e_s]
    e_f_top = f_to_top[e_f]
    keep_s_idx = np.where(e_s_top >= 0)[0]
    es_sub = e_s_top[keep_s_idx]

    # Exact fill density of (top 40 roots x top 16 frames) under random permutation of frame labels
    # across ALL unique (root, frame) pairings in the lexicon (preserves marginal degrees!)
    null_fills = np.empty(n_perms, dtype=np.float64)
    n_edges = len(e_f_top)
    nf_stride = nf
    for p_i in range(n_perms):
        perm_idx = rng.integers(0, n_edges, size=0)  # placeholder unused
        perm_f = e_f_top[rng.permutation(n_edges)]
        pf_sub = perm_f[keep_s_idx]
        valid = pf_sub >= 0
        if np.any(valid):
            codes = es_sub[valid] * nf_stride + pf_sub[valid]
            null_fills[p_i] = len(np.unique(codes)) / max(1, nr * nf)
        else:
            null_fills[p_i] = 0.0

    null_fill_mean = float(np.mean(null_fills))
    null_fill_std = float(np.std(null_fills)) + 1e-12
    fill_z = (obs_fill_density - null_fill_mean) / null_fill_std
    # One-sided enriched p-value
    fill_p = float((np.sum(null_fills >= obs_fill_density) + 1) / (n_perms + 1))

    # Also compute fill density for top 20 x top 10 core sub-paradigm
    nr_core = min(20, nr)
    nf_core = min(10, nf)
    core_fill = float((mat_binary[:nr_core, :nf_core]).sum() / max(1, nr_core * nf_core))

    # Prefix-Suffix Harmony Mutual Information (both TYPE-level and TOKEN-level, 5,000 perms)
    def _mi_perm_test(ps: List[str], ss: List[str], perms: int) -> Dict[str, Any]:
        u_p = sorted(set(ps))
        u_s = sorted(set(ss))
        if len(u_p) <= 1 or len(u_s) <= 1 or len(ps) < 5:
            return {
                "mi_bits": 0.0, "nmi": 0.0, "null_mean": 0.0, "null_std": 0.0,
                "z_score": 0.0, "p_value": 1.0, "n_prefixes": len(u_p), "n_suffixes": len(u_s),
                "n_obs": len(ps),
            }
        pm = {x: i for i, x in enumerate(u_p)}
        sm = {x: i for i, x in enumerate(u_s)}
        a = np.array([pm[x] for x in ps], dtype=np.int32)
        b = np.array([sm[x] for x in ss], dtype=np.int32)
        na, nb = len(u_p), len(u_s)
        obs_mi = _mutual_information_from_codes(a, b, na, nb)
        # Entropy for NMI
        pa = np.bincount(a, minlength=na) / len(a)
        pb = np.bincount(b, minlength=nb) / len(b)
        ha = float(-np.sum(pa[pa > 0] * np.log2(pa[pa > 0])))
        hb = float(-np.sum(pb[pb > 0] * np.log2(pb[pb > 0])))
        nmi = obs_mi / max(1e-12, math.sqrt(ha * hb))

        null_mis = np.empty(perms, dtype=np.float64)
        for k in range(perms):
            bp = rng.permutation(b)
            null_mis[k] = _mutual_information_from_codes(a, bp, na, nb)
        nm = float(np.mean(null_mis))
        ns = float(np.std(null_mis)) + 1e-12
        z = (obs_mi - nm) / ns
        pval = float((np.sum(null_mis >= obs_mi) + 1) / (perms + 1))
        return {
            "mi_bits": round(obs_mi, 5),
            "nmi": round(nmi, 5),
            "null_mean": round(nm, 5),
            "null_std": round(ns, 5),
            "z_score": round(z, 2),
            "p_value": pval,
            "n_prefixes": na,
            "n_suffixes": nb,
            "n_obs": len(ps),
        }

    harmony_type = _mi_perm_test(all_p_types, all_s_types, n_perms)
    harmony_tok_n = min(n_perms, 5000)
    harmony_token = _mi_perm_test(all_p_toks, all_s_toks, harmony_tok_n)
    harmony_ne_type = _mi_perm_test(ne_p_types, ne_s_types, n_perms)
    harmony_ne_token = _mi_perm_test(ne_p_toks, ne_s_toks, harmony_tok_n)

    # Compute conditional non-empty Prefix x Suffix PMI matrix (top 11 non-empty prefixes x suffixes)
    # so Panel B displays TRUE circumfix attractions rather than the (∅, ∅) edge contrast!
    p_src = ne_p_types if len(ne_p_types) >= 20 else all_p_types
    s_src = ne_s_types if len(ne_s_types) >= 20 else all_s_types
    p_ctr = collections.Counter(p_src)
    s_ctr = collections.Counter(s_src)
    top_ps = [k for k, _ in p_ctr.most_common(12)]
    top_ss = [k for k, _ in s_ctr.most_common(12)]
    total_types = max(1, len(p_src))
    ps_joint = collections.Counter(zip(p_src, s_src))
    pmi_matrix = np.zeros((len(top_ps), len(top_ss)), dtype=np.float64)
    pmi_pairs = []
    for i, p in enumerate(top_ps):
        pp = p_ctr[p] / total_types
        for j, s in enumerate(top_ss):
            ps_c = ps_joint[(p, s)]
            ps_prob = ps_c / total_types
            sp = s_ctr[s] / total_types
            if ps_c > 0:
                pmi = math.log2(ps_prob / max(1e-12, pp * sp))
                pmi_matrix[i, j] = pmi
                if p and s and ps_c >= 5:
                    pmi_pairs.append({
                        "prefix": p,
                        "suffix": s,
                        "type_count": int(ps_c),
                        "pmi_bits": round(pmi, 3),
                    })
            else:
                pmi_matrix[i, j] = -2.2
    pmi_pairs.sort(key=lambda d: -d["pmi_bits"])

    # Cluster top 40 roots into up to 4 empirical declension classes via cosine similarity greedy/hierarchical
    declension_classes = _cluster_root_paradigms(ranked_roots, mat_binary, k=min(4, max(2, nr // 8)))

    return {
        "top_roots": ranked_roots,
        "top_frames": frame_labels,
        "top_frame_tuples": [[p, s] for p, s in ranked_frames],
        "matrix_tokens": mat_tokens.tolist(),
        "matrix_binary": mat_binary.tolist(),
        "n_roots": nr,
        "n_frames": nf,
        "filled_cells": obs_filled,
        "total_cells": nr * nf,
        "fill_density": round(obs_fill_density, 4),
        "fill_density_pct": round(obs_fill_density * 100.0, 2),
        "core_20x10_fill_density_pct": round(core_fill * 100.0, 2),
        "null_5000_fill_mean": round(null_fill_mean, 4),
        "null_5000_fill_std": round(null_fill_std, 4),
        "null_5000_fill_mean_pct": round(null_fill_mean * 100.0, 2),
        "fill_z_score": round(fill_z, 2),
        "fill_p_value": fill_p,
        "n_perms": n_perms,
        "prefix_suffix_harmony_type": harmony_type,
        "prefix_suffix_harmony_token": harmony_token,
        "prefix_suffix_harmony_nonempty_type": harmony_ne_type,
        "prefix_suffix_harmony_nonempty_token": harmony_ne_token,
        "pmi_prefixes": [p if p else "∅" for p in top_ps],
        "pmi_suffixes": [s if s else "∅" for s in top_ss],
        "pmi_matrix": [[round(float(v), 3) for v in row] for row in pmi_matrix],
        "strongest_circumfixes": pmi_pairs[:15],
        "declension_classes": declension_classes,
    }


def _cluster_root_paradigms(roots: List[str], mat_binary: np.ndarray, k: int = 4) -> List[Dict[str, Any]]:
    """Deterministic Ward-like / scipy hierarchical clustering of roots by affix frame profile."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import pdist

    if len(roots) < max(4, k + 1):
        return [{"class_id": "Class_1", "roots": roots, "mean_fill": float(mat_binary.mean()) if mat_binary.size else 0.0}]
    x = mat_binary.astype(np.float64)
    # Add tiny variance guard for identical rows
    dists = pdist(x, metric="cityblock")
    if np.all(dists == 0):
        return [{"class_id": "Class_1", "roots": roots, "mean_fill": float(x.mean())}]
    Z = linkage(dists, method="average")
    labels = fcluster(Z, t=k, criterion="maxclust")
    out = []
    for cid in sorted(set(labels)):
        idxs = [i for i, l in enumerate(labels) if l == cid]
        sub = x[idxs]
        frame_rates = sub.mean(axis=0)
        top_f = np.argsort(-frame_rates)[:4].tolist()
        out.append({
            "class_id": f"Class_{int(cid)}",
            "n_roots": len(idxs),
            "roots": [roots[i] for i in idxs],
            "mean_fill_pct": round(float(sub.mean() * 100.0), 2),
            "signature_frame_indices": top_f,
        })
    return out


# ---------------------------------------------------------------------------
# 3. Gallows-Infixation ("Superposition") Test
# ---------------------------------------------------------------------------

def test_gallows_infixation(
    word_counts: Dict[str, int],
    word_parses: Dict[str, Dict[str, Any]],
    alphabet_info: Dict[str, Any],
    n_perms: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Test whether words containing an internal tall gallows (X + GALLOWS + Y)
    map onto attested gallows-free words/stems (X + Y) at enriched rates.

    Includes TWO rigorous 5,000-permutation controls:
      1. Flank-Recombination Null: shuffle Y flanks among internal-gallows pairs
         (X_a + G + Y_b), testing whether X_a + Y_a is attested beyond chance.
      2. Length-Matched Non-Gallows Deletion Null: delete a random internal
         non-gallows character from words matched to the exact length distribution.
    """
    rng = np.random.default_rng(seed + 101)
    gallows = sorted(alphabet_info.get("gallows", []))
    gset = set(gallows)
    vocab = set(word_counts.keys())
    all_stems = {wp["stem"] for wp in word_parses.values()}

    if not gallows:
        return {
            "gallows_symbols": [],
            "n_perms": n_perms,
            "word_level": {"observed_pairs": 0, "observed_attested": 0, "hit_rate": 0.0, "p_value_flank_perm": 1.0, "p_value_len_matched": 1.0},
            "stem_level": {"observed_pairs": 0, "observed_attested": 0, "hit_rate": 0.0, "p_value_flank_perm": 1.0},
            "per_gallows": [],
            "concrete_pairs": [],
            "initial_gallows_comparison": {},
        }

    def _run_level(units: Dict[str, int], level_name: str) -> Dict[str, Any]:
        unit_set = set(units.keys())
        # Collect (full, X, G, Y, base, attested)
        events = []
        len_to_nongallows: Dict[int, List[Tuple[str, int]]] = collections.defaultdict(list)
        for u in units:
            nu = len(u)
            if nu < 3:
                continue
            for i in range(1, nu - 1):
                c = u[i]
                if c in gset:
                    x, y = u[:i], u[i + 1:]
                    base = x + y
                    attested = (base in unit_set) and (not any(ch in gset for ch in base))
                    attested_any = base in unit_set
                    events.append((u, x, c, y, base, attested, attested_any, nu))
                else:
                    len_to_nongallows[nu].append((u, i))

        n_ev = len(events)
        if n_ev == 0:
            return {
                "level": level_name, "n_events": 0, "n_attested_gfree": 0,
                "n_attested_any": 0, "hit_rate_gfree": 0.0, "hit_rate_any": 0.0,
                "flank_null_mean": 0.0, "flank_null_std": 0.0, "flank_z": 0.0, "p_value_flank_perm": 1.0,
                "len_null_mean": 0.0, "len_null_std": 0.0, "len_z": 0.0, "p_value_len_matched": 1.0,
                "per_gallows": [], "concrete_pairs": [],
            }

        obs_gfree = sum(1 for e in events if e[5])
        obs_any = sum(1 for e in events if e[6])
        hit_gfree = obs_gfree / n_ev
        hit_any = obs_any / n_ev

        # Null 1: Flank-Recombination (5,000 perms)
        xs = [e[1] for e in events]
        ys = [e[3] for e in events]
        # Precompute unique x and y lookup bitset/dict for fast checks
        ux = sorted(set(xs))
        uy = sorted(set(ys))
        xm = {s: i for i, s in enumerate(ux)}
        ym = {s: i for i, s in enumerate(uy)}
        x_arr = np.array([xm[s] for s in xs], dtype=np.int32)
        y_arr = np.array([ym[s] for s in ys], dtype=np.int32)

        # Build sparse binary matrix or set of valid (xi, yi) pairs in unit_set (gallows-free)
        gfree_units = {u for u in unit_set if not any(ch in gset for ch in u)}
        valid_pairs_any = np.zeros((len(ux), len(uy)), dtype=np.uint8) if len(ux) * len(uy) <= 2_000_000 else None
        if valid_pairs_any is not None:
            valid_pairs_gf = np.zeros((len(ux), len(uy)), dtype=np.uint8)
            for xi, sx in enumerate(ux):
                for yi, sy in enumerate(uy):
                    cat = sx + sy
                    if cat in unit_set:
                        valid_pairs_any[xi, yi] = 1
                        if cat in gfree_units:
                            valid_pairs_gf[xi, yi] = 1
            flank_hits_gf = np.empty(n_perms, dtype=np.float64)
            flank_hits_any = np.empty(n_perms, dtype=np.float64)
            for p_i in range(n_perms):
                yp = rng.permutation(y_arr)
                flank_hits_gf[p_i] = valid_pairs_gf[x_arr, yp].mean()
                flank_hits_any[p_i] = valid_pairs_any[x_arr, yp].mean()
        else:
            flank_hits_gf = np.empty(n_perms, dtype=np.float64)
            flank_hits_any = np.empty(n_perms, dtype=np.float64)
            for p_i in range(n_perms):
                perm = rng.permutation(n_ev)
                cgf = 0
                cany = 0
                for k_i in range(n_ev):
                    cat = xs[k_i] + ys[perm[k_i]]
                    if cat in unit_set:
                        cany += 1
                        if cat in gfree_units:
                            cgf += 1
                flank_hits_gf[p_i] = cgf / n_ev
                flank_hits_any[p_i] = cany / n_ev

        flank_mean = float(np.mean(flank_hits_gf))
        flank_std = float(np.std(flank_hits_gf)) + 1e-12
        flank_z = (hit_gfree - flank_mean) / flank_std
        flank_p = float((np.sum(flank_hits_gf >= hit_gfree) + 1) / (n_perms + 1))
        flank_p_depleted = float((np.sum(flank_hits_gf <= hit_gfree) + 1) / (n_perms + 1))

        flank_any_mean = float(np.mean(flank_hits_any))
        flank_any_std = float(np.std(flank_hits_any)) + 1e-12
        flank_any_z = (hit_any - flank_any_mean) / flank_any_std
        flank_any_p = float((np.sum(flank_hits_any >= hit_any) + 1) / (n_perms + 1))

        # Null 2: Length-Matched Random Internal Non-Gallows Deletion (5,000 perms)
        ev_len_counts = collections.Counter(e[7] for e in events)
        len_hit_arrays: Dict[int, np.ndarray] = {}
        for ln, pool in len_to_nongallows.items():
            if ln in ev_len_counts and pool:
                arr = np.array([1 if (u[:i] + u[i + 1:]) in unit_set else 0 for u, i in pool], dtype=np.uint8)
                len_hit_arrays[ln] = arr

        len_null = np.empty(n_perms, dtype=np.float64)
        total_sampled_denom = sum(cnt for ln, cnt in ev_len_counts.items() if ln in len_hit_arrays)
        if total_sampled_denom > 0:
            for p_i in range(n_perms):
                hits = 0
                for ln, cnt in ev_len_counts.items():
                    arr = len_hit_arrays.get(ln)
                    if arr is None:
                        continue
                    picks = rng.integers(0, len(arr), size=cnt)
                    hits += int(arr[picks].sum())
                len_null[p_i] = hits / total_sampled_denom
            len_mean = float(np.mean(len_null))
            len_std = float(np.std(len_null)) + 1e-12
            len_z = (hit_any - len_mean) / len_std
            len_p = float((np.sum(len_null >= hit_any) + 1) / (n_perms + 1))
        else:
            len_mean, len_std, len_z, len_p = 0.0, 1.0, 0.0, 1.0

        # Per-gallows breakdown with BH FDR
        per_g = []
        raw_ps = []
        for g in gallows:
            gevs = [e for e in events if e[2] == g]
            if not gevs:
                per_g.append({
                    "gallows": g, "n_events": 0, "n_attested_gfree": 0, "n_attested_any": 0,
                    "hit_rate_gfree": 0.0, "hit_rate_any": 0.0, "flank_null_mean": 0.0,
                    "enrichment": 0.0, "p_value": 1.0, "q_value": 1.0,
                })
                raw_ps.append(1.0)
                continue
            ng = len(gevs)
            g_obs = sum(1 for e in gevs if e[5])
            g_any = sum(1 for e in gevs if e[6])
            g_rate = g_obs / ng
            g_xs = np.array([xm[e[1]] for e in gevs], dtype=np.int32)
            g_ys = np.array([ym[e[3]] for e in gevs], dtype=np.int32)
            if valid_pairs_any is not None:
                gn = np.array([valid_pairs_gf[g_xs, rng.permutation(g_ys)].mean() for _ in range(n_perms)])
            else:
                gn = np.array([
                    sum(1 for xi, yi in zip([e[1] for e in gevs], rng.permutation([e[3] for e in gevs])) if (xi + yi) in gfree_units) / ng
                    for _ in range(min(n_perms, 1000))
                ])
            gm = float(np.mean(gn))
            gp = float((np.sum(gn >= g_rate) + 1) / (len(gn) + 1))
            raw_ps.append(gp)
            per_g.append({
                "gallows": g,
                "n_events": ng,
                "n_attested_gfree": g_obs,
                "n_attested_any": g_any,
                "hit_rate_gfree": round(g_rate, 4),
                "hit_rate_any": round(g_any / ng, 4),
                "flank_null_mean": round(gm, 4),
                "enrichment": round(g_rate / max(1e-6, gm), 2) if gm > 0 else (99.0 if g_rate > 0 else 1.0),
                "p_value": gp,
            })
        qs = benjamini_hochberg(raw_ps)
        for d, q in zip(per_g, qs):
            d["q_value"] = q

        # Top concrete attested pairs ordered by geometric mean frequency
        pairs = [
            {
                "infixed": e[0],
                "base": e[4],
                "gallows": e[2],
                "left": e[1],
                "right": e[3],
                "infixed_freq": int(units[e[0]]),
                "base_freq": int(units[e[4]]),
                "base_gallows_free": bool(e[5]),
            }
            for e in events if e[6]
        ]
        pairs.sort(key=lambda d: (-int(d["base_gallows_free"]), -(d["infixed_freq"] * d["base_freq"]), d["infixed"]))

        return {
            "level": level_name,
            "n_events": n_ev,
            "n_attested_gfree": obs_gfree,
            "n_attested_any": obs_any,
            "hit_rate_gfree": round(hit_gfree, 4),
            "hit_rate_any": round(hit_any, 4),
            "flank_null_mean_gfree": round(flank_mean, 4),
            "flank_null_std_gfree": round(flank_std, 4),
            "flank_z_gfree": round(flank_z, 2),
            "p_value_flank_perm": flank_p,
            "p_value_flank_depleted": flank_p_depleted,
            "enrichment_vs_flank_gfree": round(hit_gfree / max(1e-6, flank_mean), 2) if flank_mean > 0 else 0.0,
            "flank_null_mean_any": round(flank_any_mean, 4),
            "flank_z_any": round(flank_any_z, 2),
            "p_value_flank_any": flank_any_p,
            "len_null_mean_any": round(len_mean, 4),
            "len_null_std_any": round(len_std, 4),
            "len_z_any": round(len_z, 2),
            "p_value_len_matched": len_p,
            "enrichment_vs_len_matched": round(hit_any / max(1e-6, len_mean), 2) if len_mean > 0 else 0.0,
            "per_gallows": per_g,
            "concrete_pairs": pairs[:40],
        }

    # Stem frequency counts
    stem_counts: Dict[str, int] = collections.Counter()
    for w, cnt in word_counts.items():
        stem_counts[word_parses[w]["stem"]] += cnt

    word_res = _run_level(word_counts, "word")
    stem_res = _run_level(stem_counts, "stem")

    # Initial gallows comparison (g + Y -> Y)
    init_events = 0
    init_hits = 0
    init_pairs = []
    for w, cnt in word_counts.items():
        if len(w) >= 2 and w[0] in gset:
            init_events += 1
            base = w[1:]
            if base in vocab:
                init_hits += 1
                init_pairs.append({"prefixed": w, "base": base, "gallows": w[0], "score": cnt * word_counts[base]})
    init_pairs.sort(key=lambda d: -d["score"])

    # Maximal gallows cluster deletion test: X + G+ + Y -> X + Y (controls for GG geminates)
    gpat = re.compile("[" + "".join(re.escape(g) for g in gallows) + "]+")
    gfree_vocab = {u for u in vocab if not gpat.search(u)}
    cl_events = []
    for u in vocab:
        for m in gpat.finditer(u):
            if m.start() > 0 and m.end() < len(u):
                lx, ry = u[:m.start()], u[m.end():]
                base = lx + ry
                cl_events.append((u, lx, m.group(0), ry, base, base in gfree_vocab))
    cl_res: Dict[str, Any] = {"n_events": len(cl_events), "n_attested_gfree": 0, "hit_rate_gfree": 0.0, "flank_null_mean": 0.0, "z_score": 0.0, "p_value_enriched": 1.0, "p_value_depleted": 1.0, "top_pairs": []}
    if cl_events:
        cl_obs = sum(1 for e in cl_events if e[5])
        cl_rate = cl_obs / len(cl_events)
        cxs = sorted({e[1] for e in cl_events})
        cys = sorted({e[3] for e in cl_events})
        cxm = {s: i for i, s in enumerate(cxs)}
        cym = {s: i for i, s in enumerate(cys)}
        cx_a = np.array([cxm[e[1]] for e in cl_events], dtype=np.int32)
        cy_a = np.array([cym[e[3]] for e in cl_events], dtype=np.int32)
        cvalid = np.zeros((len(cxs), len(cys)), dtype=np.uint8)
        for xi, sx in enumerate(cxs):
            for yi, sy in enumerate(cys):
                if (sx + sy) in gfree_vocab:
                    cvalid[xi, yi] = 1
        cnull = np.array([cvalid[cx_a, rng.permutation(cy_a)].mean() for _ in range(n_perms)], dtype=np.float64)
        cm, cs = float(np.mean(cnull)), float(np.std(cnull)) + 1e-12
        cl_pairs = sorted(
            [
                {"infixed": e[0], "cluster": e[2], "base": e[4], "infixed_freq": int(word_counts[e[0]]), "base_freq": int(word_counts[e[4]])}
                for e in cl_events if e[5]
            ],
            key=lambda d: -(d["infixed_freq"] * d["base_freq"]),
        )[:20]
        cl_res = {
            "n_events": len(cl_events),
            "n_attested_gfree": cl_obs,
            "hit_rate_gfree": round(cl_rate, 4),
            "flank_null_mean": round(cm, 4),
            "flank_null_std": round(cs, 4),
            "z_score": round((cl_rate - cm) / cs, 2),
            "p_value_enriched": float((np.sum(cnull >= cl_rate) + 1) / (n_perms + 1)),
            "p_value_depleted": float((np.sum(cnull <= cl_rate) + 1) / (n_perms + 1)),
            "top_pairs": cl_pairs,
        }

    return {
        "gallows_symbols": gallows,
        "n_perms": n_perms,
        "word_level": word_res,
        "stem_level": stem_res,
        "cluster_level": cl_res,
        "per_gallows": word_res.get("per_gallows", []),
        "concrete_pairs": word_res.get("concrete_pairs", []),
        "initial_gallows_comparison": {
            "n_events": init_events,
            "n_attested": init_hits,
            "hit_rate": round(init_hits / max(1, init_events), 4),
            "top_pairs": [{k: v for k, v in d.items() if k != "score"} for d in init_pairs[:15]],
        },
    }


# ---------------------------------------------------------------------------
# 4. Embedded Multiplicity Quantifier Test (1x / 2x / 3x / 4x Repeated Strokes)
# ---------------------------------------------------------------------------

def test_quantifiers(
    tokens: List[Dict[str, Any]],
    word_counts: Dict[str, int],
    word_parses: Dict[str, Dict[str, Any]],
    n_perms: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Extract consecutive identical grapheme run-lengths (1x, 2x, 3x, 4x, 5+) and test:
      1. Zipf numerical monotonicity: count(1x) > count(2x) > count(3x) > count(4x)
      2. Repeat enrichment vs within-word shuffled null (5,000 perms)
      3. Slot locking (initial / medial / final / prefix / root / suffix)
      4. Correlations with countable diagram quantities (band_or_branch_count,
         wheel ring index, paragraph step index) and object-type rates
      5. Minimal-pair multiplicity families (X / XX / XXX)
    """
    rng = np.random.default_rng(seed + 202)

    run_counts = collections.Counter()          # run_len (capped 5) -> token count
    run_type_counts = collections.Counter()     # run_len (capped 5) -> type count
    word_max_counts = collections.Counter()     # max_run_len (capped 5) -> token count
    word_max_type_counts = collections.Counter()
    char_runs: Dict[str, Dict[int, int]] = collections.defaultdict(lambda: collections.Counter())

    # Slot locking for runs >= 2 (normalized position bins 0..4 and categorical slot)
    slot_counts = collections.defaultdict(lambda: collections.Counter())  # run_len_bin -> slot -> count
    pos_hist = np.zeros((4, 5), dtype=np.int64)  # rows: 2x, 3x, 4x, 5+; cols: 5 relative word bins
    morph_slot = collections.defaultdict(lambda: collections.Counter())  # run_len -> prefix/stem/suffix

    for w, cnt in word_counts.items():
        nw = len(w)
        wp = word_parses[w]
        lp = len(wp["prefix"])
        ls = len(wp["suffix"])
        mrun = max_run_length(w)
        mk = min(5, mrun)
        word_max_counts[mk] += cnt
        word_max_type_counts[mk] += 1
        seen_in_type = set()
        for ch, start, rlen in extract_runs(w):
            rk = min(5, rlen)
            run_counts[rk] += cnt
            if rk not in seen_in_type:
                run_type_counts[rk] += 1
                seen_in_type.add(rk)
            char_runs[ch][rk] += cnt
            if rlen >= 2:
                # Categorical word slot
                if start == 0 and start + rlen == nw:
                    sl = "whole"
                elif start == 0:
                    sl = "initial"
                elif start + rlen == nw:
                    sl = "final"
                else:
                    sl = "medial"
                slot_counts[rk][sl] += cnt
                # Relative position bin
                mid = (start + 0.5 * rlen) / max(1, nw)
                b = min(4, int(mid * 5))
                pos_hist[min(3, rlen - 2), b] += cnt
                # Morphological slot
                mid_idx = start + rlen // 2
                if lp > 0 and mid_idx < lp:
                    ms = "prefix"
                elif ls > 0 and mid_idx >= nw - ls:
                    ms = "suffix"
                else:
                    ms = "stem"
                morph_slot[rk][ms] += cnt

    seq_14 = [int(run_counts.get(k, 0)) for k in (1, 2, 3, 4)]
    wmax_14 = [int(word_max_counts.get(k, 0)) for k in (1, 2, 3, 4)]
    strict_monotone_runs = all(seq_14[i] > seq_14[i + 1] for i in range(3)) and seq_14[0] > 0
    strict_monotone_words = all(wmax_14[i] > wmax_14[i + 1] for i in range(3)) and wmax_14[0] > 0
    rho_runs, p_runs = stats.spearmanr([1, 2, 3, 4], seq_14) if len(set(seq_14)) > 1 else (0.0, 1.0)
    rho_words, p_words = stats.spearmanr([1, 2, 3, 4], wmax_14) if len(set(wmax_14)) > 1 else (0.0, 1.0)

    # Decay ratios count(k+1)/count(k)
    decay_ratios = {}
    for k in (1, 2, 3):
        denom = max(1, seq_14[k - 1])
        decay_ratios[f"{k+1}x_over_{k}x"] = round(seq_14[k] / denom, 4)

    # Within-word character-shuffle null (5,000 perms) on UNIQUE WORD TYPES
    # (fast: shuffle a representative stratified sample of up to 4000 words or full token-weighted words)
    vocab_items = sorted(word_counts.items(), key=lambda kv: -kv[1])
    # Use all types if <= 6000 else top 6000 types for exact speed
    eval_words = [w for w, _ in vocab_items[:4000] if len(w) >= 2]
    eval_weights = np.array([word_counts[w] for w in eval_words], dtype=np.float64)
    total_ew = float(eval_weights.sum()) if len(eval_weights) else 1.0
    obs_rep_counts = np.zeros(4, dtype=np.float64)  # 1x, 2x, 3x, 4+
    for w, wt in zip(eval_words, eval_weights):
        for _, _, rlen in extract_runs(w):
            obs_rep_counts[min(3, rlen - 1)] += wt
    obs_2plus_rate = float(obs_rep_counts[1:].sum() / max(1.0, obs_rep_counts.sum()))

    # Vectorized null: for fast 5,000 perms across types, count adjacent identical chars
    # Exact expectation via permutation formula for adjacent repeats per word!
    # Also run Monte Carlo simulation of n_perms=5000 draws of length-preserving within-word shuffles.
    # For speed, simulate directly using pre-encoded integer arrays per length bucket.
    # For a single word of length L with character multiset counts c_i, exact E[adjacent matches] = (L-1) * sum(c_i*(c_i-1)) / (L*(L-1)) = sum(c_i*(c_i-1))/L.
    # To get exact full run-length distribution (1x, 2x, 3x, 4+), run 200 full-vocab shuffles + exact per-word 5000-perm bootstrap!
    mc_perms = min(n_perms, 5000)
    # Build integer array representation for words that have at least one duplicate char (only words that can possibly form a repeat!)
    cand_dup = []
    fixed_1x_runs = 0.0
    for w, wt in zip(eval_words, eval_weights):
        if len(set(w)) < len(w):
            cand_dup.append((np.fromiter((ord(c) for c in w), dtype=np.int32), wt))
        else:
            fixed_1x_runs += len(w) * wt

    # Run fast Monte Carlo on all duplicate-capable words (200 full passes gives SE < 0.0005, or exact 5000 perms on sub-sample for p-value)
    # Better: compute exact analytical expected adjacent matches + 5000 permutations of adjacent-match indicator!
    null_2plus_rates = np.empty(mc_perms, dtype=np.float64)
    null_run_sum = np.zeros(4, dtype=np.float64)
    # Group candidate words by length for vectorized shuffling
    by_len: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}
    tmp_groups: Dict[int, List[Tuple[np.ndarray, float]]] = collections.defaultdict(list)
    for arr, wt in cand_dup:
        tmp_groups[len(arr)].append((arr, wt))
    for ln, items in tmp_groups.items():
        mat = np.stack([it[0] for it in items], axis=0)  # (M, L)
        wts = np.array([it[1] for it in items], dtype=np.float64)
        by_len[ln] = (mat, wts)

    total_chars_ew = sum(len(w) * wt for w, wt in zip(eval_words, eval_weights))
    # Exact observed adjacent match fraction (fast check)
    obs_adj_matches = sum(sum(1 for i in range(len(w) - 1) if w[i] == w[i + 1]) * wt for w, wt in zip(eval_words, eval_weights))
    obs_adj_rate = obs_adj_matches / max(1.0, sum((len(w) - 1) * wt for w, wt in zip(eval_words, eval_weights)))
    total_adj_slots = max(1.0, sum((len(w) - 1) * wt for w, wt in zip(eval_words, eval_weights)))

    # 5,000 exact within-word permutations across length buckets for adjacent-repeat rate
    # Plus exact run-length tallies on first 200 perms for 1x/2x/3x/4+ bar chart
    if by_len:
        all_mats = [(ln, mat, wts) for ln, (mat, wts) in by_len.items()]
        null_adj_rates = np.empty(mc_perms, dtype=np.float64)
        n_full_tally = 120
        for p_i in range(mc_perms):
            adj_sum = 0.0
            for ln, mat, wts in all_mats:
                # Independent random permutation per row via argsort of random noise
                M = mat.shape[0]
                order = np.argsort(rng.random((M, ln)), axis=1)
                shuf = np.take_along_axis(mat, order, axis=1)
                eq = (shuf[:, 1:] == shuf[:, :-1])
                adj_sum += float(np.dot(eq.sum(axis=1), wts))
                if p_i < n_full_tally:
                    # Extract run lengths vectorized: transitions
                    for r_i in range(M):
                        row = shuf[r_i]
                        wt_r = wts[r_i]
                        cur = 1
                        for c_i in range(1, ln):
                            if row[c_i] == row[c_i - 1]:
                                cur += 1
                            else:
                                null_run_sum[min(3, cur - 1)] += wt_r
                                cur = 1
                        null_run_sum[min(3, cur - 1)] += wt_r
            null_adj_rates[p_i] = adj_sum / total_adj_slots
        null_run_sum /= n_full_tally
        null_run_sum[0] += fixed_1x_runs
    else:
        null_adj_rates = np.zeros(mc_perms, dtype=np.float64)
        null_run_sum = np.array([fixed_1x_runs, 0.0, 0.0, 0.0], dtype=np.float64)

    null_adj_mean = float(np.mean(null_adj_rates))
    null_adj_std = float(np.std(null_adj_rates)) + 1e-12
    adj_z = (obs_adj_rate - null_adj_mean) / null_adj_std
    # Two-sided and directional p-value (enriched repeat rate vs depleted)
    p_adj_enriched = float((np.sum(null_adj_rates >= obs_adj_rate) + 1) / (mc_perms + 1))
    p_adj_depleted = float((np.sum(null_adj_rates <= obs_adj_rate) + 1) / (mc_perms + 1))

    # Top repeating graphemes (sorted by 2x+ count)
    top_rep_chars = []
    for ch, rmap in char_runs.items():
        c1, c2, c3, c4 = rmap.get(1, 0), rmap.get(2, 0), rmap.get(3, 0), rmap.get(4, 0) + rmap.get(5, 0)
        tot_r = c1 + c2 + c3 + c4
        rep_r = c2 + c3 + c4
        top_rep_chars.append({
            "char": ch,
            "count_1x": int(c1),
            "count_2x": int(c2),
            "count_3x": int(c3),
            "count_4plus": int(c4),
            "repeat_rate": round(rep_r / max(1, tot_r), 4),
            "monotone_1_to_3": bool(c1 > c2 >= c3),
        })
    top_rep_chars.sort(key=lambda d: -(d["count_2x"] + d["count_3x"] + d["count_4plus"]))

    # Slot locking test (chi-square on 2x vs uniform position bins)
    slot_2plus = np.array(pos_hist.sum(axis=0), dtype=np.float64)
    if slot_2plus.sum() >= 10:
        chi2_slot, p_slot = stats.chisquare(slot_2plus)
        chi2_slot, p_slot = float(chi2_slot), float(p_slot)
    else:
        chi2_slot, p_slot = 0.0, 1.0

    # Diagram quantity correlations (5,000 permutation Spearman tests)
    def _perm_spearman(xs: List[float], ys: List[float], perms: int = 5000) -> Dict[str, Any]:
        if len(xs) < 8 or len(set(xs)) < 2 or len(set(ys)) < 2:
            return {"n": len(xs), "rho": 0.0, "p_value": 1.0, "note": "insufficient variance/samples"}
        xa = np.asarray(xs, dtype=np.float64)
        ya = np.asarray(ys, dtype=np.float64)
        rx = stats.rankdata(xa)
        ry = stats.rankdata(ya)
        rx = rx - rx.mean()
        ry = ry - ry.mean()
        denom = float(np.linalg.norm(rx) * np.linalg.norm(ry))
        if denom == 0:
            return {"n": len(xs), "rho": 0.0, "p_value": 1.0}
        obs = float(np.dot(rx, ry) / denom)
        hits = 0
        for _ in range(perms):
            yp = rng.permutation(ry)
            r_p = float(np.dot(rx, yp) / denom)
            if abs(r_p) >= abs(obs) - 1e-12:
                hits += 1
        return {"n": len(xs), "rho": round(obs, 4), "p_value": float((hits + 1) / (perms + 1))}

    bb_mult, bb_val = [], []
    ring_mult, ring_val = [], []
    step_mult, step_val = [], []
    line_mult, line_val = [], []
    obj_mult: Dict[str, List[int]] = collections.defaultdict(list)

    for tok in tokens:
        m = word_parses[tok["text"]]["multiplicity"]
        ctx = tok["context"]
        if tok["band_or_branch_count"] is not None:
            try:
                v = float(tok["band_or_branch_count"])
                if not math.isnan(v):
                    bb_mult.append(float(m))
                    bb_val.append(v)
            except (TypeError, ValueError):
                pass
        if ctx == "polar_ring" and tok["ring_idx"] is not None:
            try:
                v = float(tok["ring_idx"])
                ring_mult.append(float(m))
                ring_val.append(v)
            except (TypeError, ValueError):
                pass
        if ctx == "paragraph":
            if tok["line_len"] > 1:
                step_mult.append(float(m))
                step_val.append(float(tok["pos_in_line"]) / max(1, tok["line_len"] - 1))
            line_mult.append(float(m))
            line_val.append(float(tok["rel_line_idx"]))
        ot = tok["nearest_object_type"]
        if ot:
            obj_mult[str(ot)].append(int(m))

    corr_bb = _perm_spearman(bb_mult, bb_val, n_perms)
    corr_ring = _perm_spearman(ring_mult, ring_val, n_perms)
    corr_step = _perm_spearman(step_mult, step_val, n_perms)
    corr_line = _perm_spearman(line_mult, line_val, n_perms)

    # Object-type multiplicity summary
    obj_summary = []
    for ot, ms in sorted(obj_mult.items(), key=lambda kv: -len(kv[1])):
        arr = np.array(ms, dtype=np.float64)
        obj_summary.append({
            "object_type": ot,
            "n_tokens": int(len(arr)),
            "mean_multiplicity": round(float(arr.mean()), 4),
            "frac_ge2": round(float((arr >= 2).mean()), 4),
            "frac_ge3": round(float((arr >= 3).mean()), 4),
        })

    # Minimal-pair multiplicity families: collapse runs to skeleton (char, )
    # Group words sharing the exact same run-collapsed skeleton and varying only in ONE slot's run length
    skel_groups: Dict[Tuple[str, ...], List[Tuple[str, Tuple[int, ...]]]] = collections.defaultdict(list)
    for w in word_counts:
        runs = extract_runs(w)
        skel = tuple(c for c, _, _ in runs)
        lens = tuple(r for _, _, r in runs)
        skel_groups[skel].append((w, lens))

    families = []
    for skel, members in skel_groups.items():
        if len(members) < 2:
            continue
        # Only keep families with at least one multiplicity >= 2
        if not any(max(lens) >= 2 for _, lens in members):
            continue
        # Score by number of distinct lengths & total token count
        members_sorted = sorted(members, key=lambda it: (max(it[1]), sum(it[1])))
        tot_tok = sum(word_counts[w] for w, _ in members_sorted)
        distinct_max = len({max(lens) for _, lens in members_sorted})
        if distinct_max >= 2:
            families.append({
                "skeleton": "".join(skel),
                "distinct_lengths": distinct_max,
                "total_tokens": int(tot_tok),
                "members": [
                    {"word": w, "run_lengths": list(lens), "max_run": int(max(lens)), "count": int(word_counts[w])}
                    for w, lens in members_sorted
                ],
            })
    families.sort(key=lambda d: (-d["distinct_lengths"], -d["total_tokens"]))

    return {
        "run_counts_tokens": {f"{k}x" if k < 5 else "5x+": int(run_counts.get(k, 0)) for k in range(1, 6)},
        "run_counts_types": {f"{k}x" if k < 5 else "5x+": int(run_type_counts.get(k, 0)) for k in range(1, 6)},
        "word_max_counts_tokens": {f"{k}x" if k < 5 else "5x+": int(word_max_counts.get(k, 0)) for k in range(1, 6)},
        "word_max_counts_types": {f"{k}x" if k < 5 else "5x+": int(word_max_type_counts.get(k, 0)) for k in range(1, 6)},
        "null_expected_runs_eval": {f"{k+1}x" if k < 3 else "4x+": round(float(null_run_sum[k]), 2) for k in range(4)},
        "obs_runs_eval": {f"{k+1}x" if k < 3 else "4x+": round(float(obs_rep_counts[k]), 2) for k in range(4)},
        "strict_zipf_monotonic_runs": bool(strict_monotone_runs),
        "strict_zipf_monotonic_words": bool(strict_monotone_words),
        "spearman_runs_1_to_4": {"rho": round(float(rho_runs), 4), "p_value": round(float(p_runs), 4)},
        "spearman_words_1_to_4": {"rho": round(float(rho_words), 4), "p_value": round(float(p_words), 4)},
        "decay_ratios": decay_ratios,
        "adjacent_repeat_null_test": {
            "n_perms": mc_perms,
            "observed_adj_repeat_rate": round(obs_adj_rate, 5),
            "null_mean_adj_repeat_rate": round(null_adj_mean, 5),
            "null_std": round(null_adj_std, 5),
            "z_score": round(adj_z, 2),
            "enrichment_ratio": round(obs_adj_rate / max(1e-8, null_adj_mean), 3) if null_adj_mean > 0 else 0.0,
            "p_value_enriched": p_adj_enriched,
            "p_value_depleted": p_adj_depleted,
        },
        "slot_locking": {
            "positional_bins_labels": ["0.0-0.2", "0.2-0.4", "0.4-0.6", "0.6-0.8", "0.8-1.0"],
            "pos_hist_by_run_len": {
                "2x": pos_hist[0].tolist(),
                "3x": pos_hist[1].tolist(),
                "4x": pos_hist[2].tolist(),
                "5x+": pos_hist[3].tolist(),
            },
            "categorical_slots": {
                f"{k}x" if k < 5 else "5x+": dict(slot_counts[k]) for k in range(2, 6)
            },
            "morph_slots": {
                f"{k}x" if k < 5 else "5x+": dict(morph_slot[k]) for k in range(2, 6)
            },
            "chi2_uniform_position": round(chi2_slot, 2),
            "p_value_uniform_position": p_slot,
        },
        "diagram_correlations": {
            "band_or_branch_count": corr_bb,
            "polar_wheel_ring_idx": corr_ring,
            "paragraph_line_step": corr_step,
            "paragraph_rel_line_idx": corr_line,
            "by_object_type": obj_summary,
        },
        "top_repeating_graphemes": top_rep_chars[:16],
        "minimal_pair_families": families[:30],
    }


# ---------------------------------------------------------------------------
# Phonotactic Sonority Wave & V/C/G Transition Analysis
# ---------------------------------------------------------------------------

def analyze_phonotactics(
    word_counts: Dict[str, int],
    alphabet_info: Dict[str, Any],
    n_bins: int = 10,
    n_perms: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Compute empirical phonotactic sonority wave across normalized word position
    using Sukhotin V/C classes (plus tall gallows sub-tier), C/V/G bigram
    transition ratios (Obs/Exp), and positional class distributions.
    """
    rng = np.random.default_rng(seed + 303)
    char_class = alphabet_info["char_class"]
    char_is_gallows = alphabet_info["char_is_gallows"]

    def _role(c: str) -> str:
        if char_is_gallows.get(c, False):
            return "G"
        return "V" if char_class.get(c) == "vowel" else "C"

    # Discrete 3-tier sonority: G (tall stop/classifier) = 0, C = 1, V = 2
    son_val = {"G": 0.0, "C": 1.0, "V": 2.0}
    role_idx = {"G": 0, "C": 1, "V": 2}
    roles = ["G", "C", "V"]

    bin_sum = np.zeros(n_bins, dtype=np.float64)
    bin_sq = np.zeros(n_bins, dtype=np.float64)
    bin_wt = np.zeros(n_bins, dtype=np.float64)

    # Positional role counts: initial / medial / final / solo
    pos_role = {k: np.zeros(3, dtype=np.float64) for k in ("initial", "medial", "final", "solo")}
    # Bigram counts over G, C, V
    bg = np.zeros((3, 3), dtype=np.float64)
    length_hist = collections.Counter()

    # For null wave: token-weighted average across character roles
    role_tot = np.zeros(3, dtype=np.float64)
    # Also prepare arrays for permutation test of positional variance (wave strength)
    all_pos_bins = []
    all_son_vals = []

    for w, cnt in word_counts.items():
        nw = len(w)
        length_hist[min(12, nw)] += cnt
        rs = [_role(c) for c in w]
        for r in rs:
            role_tot[role_idx[r]] += cnt
        if nw == 1:
            pos_role["solo"][role_idx[rs[0]]] += cnt
        else:
            pos_role["initial"][role_idx[rs[0]]] += cnt
            pos_role["final"][role_idx[rs[-1]]] += cnt
            for i in range(1, nw - 1):
                pos_role["medial"][role_idx[rs[i]]] += cnt
        for i in range(nw - 1):
            bg[role_idx[rs[i]], role_idx[rs[i + 1]]] += cnt
        for i, r in enumerate(rs):
            b = int((i + 0.5) / nw * n_bins)
            b = min(n_bins - 1, max(0, b))
            sv = son_val[r]
            bin_sum[b] += sv * cnt
            bin_sq[b] += (sv * sv) * cnt
            bin_wt[b] += cnt

    # Mean & SEM sonority wave
    wave_mean = np.where(bin_wt > 0, bin_sum / np.maximum(1.0, bin_wt), 0.0)
    wave_var = np.maximum(0.0, np.where(bin_wt > 0, bin_sq / np.maximum(1.0, bin_wt) - wave_mean ** 2, 0.0))
    wave_sem = np.sqrt(wave_var / np.maximum(1.0, bin_wt))

    global_mean = float(np.dot(role_tot, np.array([0.0, 1.0, 2.0])) / max(1.0, role_tot.sum()))
    global_var = float(np.dot(role_tot, (np.array([0.0, 1.0, 2.0]) - global_mean) ** 2) / max(1.0, role_tot.sum()))

    # Wave strength permutation test (type-level within-word shuffle, 5,000 perms)
    vocab_words = [w for w in word_counts if len(w) >= 2]
    type_son = []
    type_bin = []
    for w in vocab_words:
        nw = len(w)
        for i, c in enumerate(w):
            type_son.append(son_val[_role(c)])
            type_bin.append(min(n_bins - 1, int((i + 0.5) / nw * n_bins)))
    ts_arr = np.array(type_son, dtype=np.float64)
    tb_arr = np.array(type_bin, dtype=np.int32)
    b_counts = np.bincount(tb_arr, minlength=n_bins).astype(np.float64)
    obs_bm = np.bincount(tb_arr, weights=ts_arr, minlength=n_bins) / np.maximum(1.0, b_counts)
    obs_wave_var = float(np.var(obs_bm))
    null_wvars = np.empty(n_perms, dtype=np.float64)
    for p_i in range(n_perms):
        sp = rng.permutation(ts_arr)
        bm = np.bincount(tb_arr, weights=sp, minlength=n_bins) / np.maximum(1.0, b_counts)
        null_wvars[p_i] = float(np.var(bm))
    wave_p = float((np.sum(null_wvars >= obs_wave_var) + 1) / (n_perms + 1))

    # Bigram Obs/Exp matrix
    tot_bg = max(1.0, float(bg.sum()))
    row_p = bg.sum(axis=1, keepdims=True) / tot_bg
    col_p = bg.sum(axis=0, keepdims=True) / tot_bg
    exp_bg = (row_p @ col_p) * tot_bg
    oe_bg = np.where(exp_bg > 0, bg / np.maximum(1e-9, exp_bg), 0.0)

    # Initial vs final enrichment ratios
    pos_dist = {}
    for k, arr in pos_role.items():
        s = float(arr.sum())
        pos_dist[k] = {
            roles[i]: round(float(arr[i] / max(1.0, s)), 4) for i in range(3)
        }
        pos_dist[k]["total"] = int(s)

    return {
        "sukhotin_vowels": alphabet_info["vowels"],
        "sukhotin_consonants": alphabet_info["consonants"],
        "gallows_symbols": alphabet_info["gallows"],
        "sonority_scale": {"G": 0.0, "C": 1.0, "V": 2.0},
        "global_mean_sonority": round(global_mean, 4),
        "global_std_sonority": round(math.sqrt(global_var), 4),
        "sonority_wave": [
            {
                "bin": i,
                "rel_pos": round((i + 0.5) / n_bins, 2),
                "mean_sonority": round(float(wave_mean[i]), 4),
                "sem": round(float(wave_sem[i]), 5),
                "n_chars": int(bin_wt[i]),
            }
            for i in range(n_bins)
        ],
        "wave_variance_type": round(obs_wave_var, 6),
        "wave_null_mean_var": round(float(np.mean(null_wvars)), 6),
        "wave_p_value": wave_p,
        "role_bigram_labels": roles,
        "role_bigram_counts": [[int(v) for v in row] for row in bg],
        "role_bigram_obs_exp": [[round(float(v), 3) for v in row] for row in oe_bg],
        "positional_role_dist": pos_dist,
        "word_length_hist": {str(k) if k < 12 else "12+": int(v) for k, v in sorted(length_hist.items())},
        "mean_word_length_tokens": round(
            float(sum(len(w) * c for w, c in word_counts.items()) / max(1, sum(word_counts.values()))), 3
        ),
        "mean_word_length_types": round(
            float(sum(len(w) for w in word_counts) / max(1, len(word_counts))), 3
        ),
    }


# ---------------------------------------------------------------------------
# Visual Proof Plates (Pure PIL + numpy)
# ---------------------------------------------------------------------------

def _load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Monaco.ttf", "/System/Library/Fonts/Courier.ttc"]
        if mono
        else ["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Avenir.ttc", "/System/Library/Fonts/Geneva.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _cmap_teal(t: float) -> Tuple[int, int, int]:
    """Perceptually clean white -> pale cyan -> deep teal -> navy colormap."""
    t = max(0.0, min(1.0, t))
    if t <= 0.0:
        return (245, 246, 248)
    stops = [
        (0.0, (226, 241, 248)),
        (0.35, (118, 193, 211)),
        (0.7, (22, 118, 152)),
        (1.0, (12, 44, 88)),
    ]
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            u = (t - t0) / max(1e-9, t1 - t0)
            return tuple(int(c0[k] + u * (c1[k] - c0[k])) for k in range(3))  # type: ignore
    return stops[-1][1]


def _cmap_diverging(v: float, vmax: float = 2.5) -> Tuple[int, int, int]:
    """Blue (negative) - light gray (0) - crimson (positive) diverging colormap."""
    t = max(-1.0, min(1.0, v / max(1e-6, vmax)))
    if t >= 0:
        return (
            int(242 + t * (192 - 242)),
            int(242 + t * (54 - 242)),
            int(242 + t * (48 - 242)),
        )
    u = -t
    return (
        int(242 + u * (38 - 242)),
        int(242 + u * (96 - 242)),
        int(242 + u * (172 - 242)),
    )


def render_paradigms_plate(results: Dict[str, Any], out_path: Path | str) -> None:
    """Render data/lang/plates/morphology_paradigms.png."""
    W, H = 2200, 1500
    img = Image.new("RGB", (W, H), (252, 252, 250))
    draw = ImageDraw.Draw(img)

    f_title = _load_font(28)
    f_sub = _load_font(16)
    f_h2 = _load_font(20)
    f_body = _load_font(14)
    f_mono = _load_font(12, mono=True)
    f_tiny = _load_font(11, mono=True)

    pt = results["paradigm_tables"]
    mdl = results["mdl_summary"]
    gi = results["gallows_infix_test"]
    hp = results["harris_profile"]

    # Title banner
    draw.rectangle([0, 0, W, 86], fill=(20, 32, 48))
    draw.text((32, 16), "PHASE 2 — UNSUPERVISED MORPHOLOGY: PARADIGMS, AFFIX HARMONY & GALLOWS INFIXATION", fill=(255, 255, 255), font=f_title)
    sub = (
        f"Types: {mdl['total_types']:,}  |  Tokens: {mdl['total_tokens']:,}  |  "
        f"Segmented types: {mdl['segmented_type_rate']*100:.1f}%  |  "
        f"MDL ratio: {mdl['compression_ratio']:.3f} ({mdl['bits_saved']:,.0f} bits saved)  |  "
        f"Prefixes: {mdl['num_prefixes']}  |  Suffixes: {mdl['num_suffixes']}"
    )
    draw.text((32, 52), sub, fill=(195, 215, 232), font=f_sub)

    # ---- Panel A: Top 40 Roots x Top 16 Affix Frames Heatmap (Left side) ----
    px0, py0, pw, ph = 32, 112, 1020, 1340
    draw.rectangle([px0, py0, px0 + pw, py0 + ph], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((px0 + 18, py0 + 14), "A. Inflectional Paradigm Matrix (Top 40 Productive Stems × Top 16 Frames)", fill=(20, 32, 48), font=f_h2)
    p_meta = (
        f"Fill density: {pt['fill_density_pct']:.1f}% ({pt['filled_cells']}/{pt['total_cells']})  |  "
        f"Core 20×10: {pt['core_20x10_fill_density_pct']:.1f}%  |  "
        f"Null (5,000 perms): {pt['null_5000_fill_mean_pct']:.1f}%  |  "
        f"z = {pt['fill_z_score']:+.2f}, p = {pt['fill_p_value']:.4g}"
    )
    draw.text((px0 + 18, py0 + 44), p_meta, fill=(65, 80, 95), font=f_body)

    mat = np.array(pt["matrix_tokens"], dtype=np.float64)
    nr, nf = mat.shape
    roots = pt["top_roots"]
    frames = pt["top_frames"]

    gx0, gy0 = px0 + 140, py0 + 152
    gw, gh = pw - 170, ph - 205
    if nr > 0 and nf > 0:
        cw = gw / nf
        ch = gh / nr
        max_log = float(np.log1p(mat.max())) if mat.max() > 0 else 1.0
        # Column frame labels (rotated text drawn vertically via temp image)
        for j, flab in enumerate(frames):
            lbl_img = Image.new("RGBA", (95, 24), (255, 255, 255, 0))
            ld = ImageDraw.Draw(lbl_img)
            ld.text((2, 4), flab, fill=(25, 38, 52, 255), font=f_mono)
            rot = lbl_img.rotate(65, expand=True)
            img.paste(rot, (int(gx0 + (j + 0.5) * cw - rot.width * 0.3), int(gy0 - rot.height - 2)), rot)

        for i in range(nr):
            r_y = gy0 + i * ch
            draw.text((px0 + 18, r_y + max(0, (ch - 14) / 2)), roots[i][:12], fill=(25, 38, 52), font=f_mono)
            for j in range(nf):
                val = mat[i, j]
                col = _cmap_teal(math.log1p(val) / max_log) if val > 0 else (246, 247, 249)
                x1, y1 = gx0 + j * cw, r_y
                x2, y2 = gx0 + (j + 1) * cw - 1, r_y + ch - 1
                draw.rectangle([x1, y1, x2, y2], fill=col, outline=(228, 232, 236))
                if val > 0 and cw >= 32 and ch >= 16:
                    txt = str(int(val))
                    tc = (255, 255, 255) if (math.log1p(val) / max_log) > 0.52 else (20, 35, 50)
                    draw.text((x1 + 4, y1 + max(1, (ch - 12) / 2)), txt, fill=tc, font=f_tiny)

        # Colorbar legend at bottom
        cb_x, cb_y, cb_w, cb_h = gx0, py0 + ph - 36, 280, 14
        for k in range(cb_w):
            draw.line([(cb_x + k, cb_y), (cb_x + k, cb_y + cb_h)], fill=_cmap_teal(k / max(1, cb_w - 1)))
        draw.rectangle([cb_x, cb_y, cb_x + cb_w, cb_y + cb_h], outline=(120, 130, 140))
        draw.text((cb_x + cb_w + 10, cb_y), f"log(1+freq)  0 .. {int(mat.max())} tokens", fill=(55, 65, 75), font=f_tiny)

    # ---- Panel B: Prefix-Suffix Harmony PMI Matrix (Top Right) ----
    bx0, by0, bw, bh = 1082, 112, 1086, 445
    draw.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((bx0 + 18, by0 + 14), "B. Non-Empty Prefix–Suffix Harmony (Conditional PMI & Mutual Information)", fill=(20, 32, 48), font=f_h2)
    ht = pt.get("prefix_suffix_harmony_nonempty_type", pt["prefix_suffix_harmony_type"])
    hk = pt.get("prefix_suffix_harmony_nonempty_token", pt["prefix_suffix_harmony_token"])
    draw.text(
        (bx0 + 18, by0 + 44),
        f"Non-empty P+S MI — Type: {ht['mi_bits']:.4f}b (z={ht['z_score']:+.1f}, p={ht['p_value']:.3g})  |  "
        f"Token: {hk['mi_bits']:.4f}b (z={hk['z_score']:+.1f}, p={hk['p_value']:.3g})  |  "
        f"All-types MI: {pt['prefix_suffix_harmony_type']['mi_bits']:.4f}b",
        fill=(65, 80, 95), font=f_body,
    )
    pmi = np.array(pt["pmi_matrix"], dtype=np.float64)
    pps = pt["pmi_prefixes"]
    pss = pt["pmi_suffixes"]
    if pmi.size > 0:
        mp_r, mp_c = pmi.shape
        hx0, hy0 = bx0 + 86, by0 + 105
        hw, hh = 560, 310
        cw, ch = hw / mp_c, hh / mp_r
        for j, sl in enumerate(pss):
            draw.text((hx0 + j * cw + 6, hy0 - 20), sl[:5], fill=(30, 42, 56), font=f_tiny)
        for i, pl in enumerate(pps):
            draw.text((bx0 + 18, hy0 + i * ch + max(0, (ch - 12) / 2)), pl[:6], fill=(30, 42, 56), font=f_mono)
            for j in range(mp_c):
                val = pmi[i, j]
                col = _cmap_diverging(val, vmax=2.2)
                draw.rectangle([hx0 + j * cw, hy0 + i * ch, hx0 + (j + 1) * cw - 1, hy0 + (i + 1) * ch - 1], fill=col, outline=(230, 232, 235))
        # Top circumfixes list on the right of Panel B
        cx0 = hx0 + hw + 28
        draw.text((cx0, by0 + 82), "Strongest Circumfixes (PMI bits):", fill=(20, 32, 48), font=f_body)
        for idx, cf in enumerate(pt.get("strongest_circumfixes", [])[:12]):
            line = f"{cf['prefix']:<4} - ___ - {cf['suffix']:<4}  PMI={cf['pmi_bits']:+.2f}  n={cf['type_count']}"
            draw.text((cx0, by0 + 108 + idx * 24), line, fill=(40, 52, 66), font=f_mono)

    # ---- Panel C: Harris Branching-Entropy & Top Affixes (Middle Right) ----
    cx0, cy0, cw_p, ch_p = 1082, 578, 1086, 420
    draw.rectangle([cx0, cy0, cx0 + cw_p, cy0 + ch_p], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((cx0 + 18, cy0 + 14), "C. Harris Branching-Entropy Profile & Top Induced Affixes", fill=(20, 32, 48), font=f_h2)

    # Line chart of H_succ vs H_pred
    ax0, ay0, aw, ah = cx0 + 62, cy0 + 70, 440, 290
    draw.rectangle([ax0, ay0, ax0 + aw, ay0 + ah], fill=(249, 250, 252), outline=(190, 198, 208))
    if hp:
        max_h = max(2.5, max(max(d["mean_h_succ"], d["mean_h_pred"]) for d in hp) * 1.15)
        for tick in range(5):
            yv = tick * max_h / 4.0
            yy = ay0 + ah - (yv / max_h) * ah
            draw.line([(ax0, yy), (ax0 + aw, yy)], fill=(230, 234, 238))
            draw.text((ax0 - 38, yy - 7), f"{yv:.1f}", fill=(80, 90, 100), font=f_tiny)
        xs_c = [ax0 + (i / max(1, len(hp) - 1)) * (aw - 24) + 12 for i in range(len(hp))]
        pts_fwd = [(xs_c[i], ay0 + ah - (hp[i]["mean_h_succ"] / max_h) * ah) for i in range(len(hp))]
        pts_bwd = [(xs_c[i], ay0 + ah - (hp[i]["mean_h_pred"] / max_h) * ah) for i in range(len(hp))]
        if len(pts_fwd) >= 2:
            draw.line(pts_fwd, fill=(22, 118, 152), width=3)
            draw.line(pts_bwd, fill=(196, 68, 48), width=3)
        for i in range(len(hp)):
            draw.ellipse([pts_fwd[i][0] - 4, pts_fwd[i][1] - 4, pts_fwd[i][0] + 4, pts_fwd[i][1] + 4], fill=(22, 118, 152))
            draw.ellipse([pts_bwd[i][0] - 4, pts_bwd[i][1] - 4, pts_bwd[i][0] + 4, pts_bwd[i][1] + 4], fill=(196, 68, 48))
            draw.text((xs_c[i] - 4, ay0 + ah + 8), str(hp[i]["pos"]), fill=(50, 60, 70), font=f_tiny)
        draw.text((ax0 + 135, ay0 + ah + 26), "Characters from word boundary", fill=(55, 65, 75), font=f_tiny)
        draw.rectangle([ax0 + aw - 220, ay0 + 10, ax0 + aw - 208, ay0 + 22], fill=(22, 118, 152))
        draw.text((ax0 + aw - 202, ay0 + 9), "H_succ (forward from start)", fill=(30, 42, 56), font=f_tiny)
        draw.rectangle([ax0 + aw - 220, ay0 + 29, ax0 + aw - 208, ay0 + 41], fill=(196, 68, 48))
        draw.text((ax0 + aw - 202, ay0 + 28), "H_pred (backward from end)", fill=(30, 42, 56), font=f_tiny)

    # Top Prefixes & Suffixes horizontal bar lists
    def _draw_affix_bars(title: str, items: List[Dict[str, Any]], x_start: int, color: Tuple[int, int, int]) -> None:
        draw.text((x_start, cy0 + 58), title, fill=(20, 32, 48), font=f_body)
        top = items[:12]
        max_r = max([d["distinct_roots"] for d in top], default=1)
        for idx, d in enumerate(top):
            yy = cy0 + 88 + idx * 25
            draw.text((x_start, yy), f"{d['affix']:<5}", fill=(20, 32, 48), font=f_mono)
            bar_w = int((d["distinct_roots"] / max(1, max_r)) * 135)
            draw.rectangle([x_start + 52, yy + 2, x_start + 52 + bar_w, yy + 16], fill=color)
            draw.text((x_start + 52 + bar_w + 6, yy), f"{d['distinct_roots']}r / {d['token_count']}t", fill=(55, 65, 75), font=f_tiny)

    _draw_affix_bars("Top Prefixes (roots / tokens)", results.get("prefixes", []), cx0 + 530, (22, 118, 152))
    _draw_affix_bars("Top Suffixes (roots / tokens)", results.get("suffixes", []), cx0 + 805, (196, 68, 48))

    # ---- Panel D: Gallows-Infixation ("Superposition") Test (Bottom Right) ----
    dx0, dy0, dw, dh = 1082, 1020, 1086, 432
    draw.rectangle([dx0, dy0, dx0 + dw, dy0 + dh], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((dx0 + 18, dy0 + 14), "D. Gallows-Infixation Test: X + GALLOWS + Y -> Attested X + Y", fill=(20, 32, 48), font=f_h2)
    wl = gi.get("word_level", {})
    sl = gi.get("stem_level", {})
    cl = gi.get("cluster_level", {})
    gmeta = (
        f"Single G: {wl.get('n_attested_gfree', 0)}/{wl.get('n_events', 0)} "
        f"({wl.get('hit_rate_gfree', 0)*100:.1f}%) vs flank-null {wl.get('flank_null_mean_gfree', 0)*100:.1f}% "
        f"(z={wl.get('flank_z_gfree', 0):+.1f}, depleted p={wl.get('p_value_flank_depleted', 1):.3g}) | len-null: {wl.get('len_null_mean_any', 0)*100:.1f}%"
    )
    draw.text((dx0 + 18, dy0 + 44), gmeta, fill=(65, 80, 95), font=f_body)
    smeta = (
        f"Stem level: {sl.get('n_attested_gfree', 0)}/{sl.get('n_events', 0)} "
        f"({sl.get('hit_rate_gfree', 0)*100:.1f}%) vs null {sl.get('flank_null_mean_gfree', 0)*100:.1f}%  |  "
        f"Cluster G+: {cl.get('n_attested_gfree', 0)}/{cl.get('n_events', 0)} "
        f"({cl.get('hit_rate_gfree', 0)*100:.1f}%) vs null {cl.get('flank_null_mean', 0)*100:.1f}% (z={cl.get('z_score', 0):+.1f})"
    )
    draw.text((dx0 + 18, dy0 + 66), smeta, fill=(65, 80, 95), font=f_body)

    # Bar chart per gallows symbol
    pg = gi.get("per_gallows", [])
    bx_s, by_s, bw_s, bh_s = dx0 + 48, dy0 + 106, 460, 260
    draw.rectangle([bx_s, by_s, bx_s + bw_s, by_s + bh_s], fill=(249, 250, 252), outline=(190, 198, 208))
    if pg:
        max_rate = max(0.25, max(max(d["hit_rate_gfree"], d["flank_null_mean"]) for d in pg) * 1.25)
        ng = len(pg)
        slot_w = bw_s / max(1, ng)
        for i, d in enumerate(pg):
            xc = bx_s + (i + 0.5) * slot_w
            h_obs = (d["hit_rate_gfree"] / max_rate) * (bh_s - 25)
            h_nul = (d["flank_null_mean"] / max_rate) * (bh_s - 25)
            bar_w = min(28, max(10, slot_w * 0.30))
            draw.rectangle([xc - bar_w - 2, by_s + bh_s - h_obs, xc - 2, by_s + bh_s], fill=(22, 118, 152))
            draw.rectangle([xc + 2, by_s + bh_s - h_nul, xc + bar_w + 2, by_s + bh_s], fill=(165, 175, 185))
            draw.text((xc - 10, by_s + bh_s + 8), f"{d['gallows']}", fill=(20, 32, 48), font=f_mono)
            draw.text((xc - 24, by_s + bh_s - max(h_obs, h_nul) - 18), f"n={d['n_events']}", fill=(60, 70, 80), font=f_tiny)
        draw.rectangle([bx_s + 14, by_s + 10, bx_s + 26, by_s + 22], fill=(22, 118, 152))
        draw.text((bx_s + 32, by_s + 9), "Observed attested X+Y", fill=(30, 42, 56), font=f_tiny)
        draw.rectangle([bx_s + 195, by_s + 10, bx_s + 207, by_s + 22], fill=(165, 175, 185))
        draw.text((bx_s + 213, by_s + 9), "Flank-recomb. null", fill=(30, 42, 56), font=f_tiny)
    else:
        draw.text((bx_s + 130, by_s + 120), "No tall gallows identified", fill=(100, 110, 120), font=f_body)

    # Concrete attested pairs table
    tx0 = dx0 + 540
    draw.text((tx0, dy0 + 96), "Top Concrete Attested Pairs (X+G+Y -> X+Y):", fill=(20, 32, 48), font=f_body)
    draw.text((tx0, dy0 + 120), f"{'Infixed':<13} {'Base':<11} {'G':<3} {'Freq(I/B)':<11}", fill=(75, 85, 95), font=f_mono)
    for idx, pr in enumerate(gi.get("concrete_pairs", [])[:12]):
        line = f"{pr['infixed']:<13} {pr['base']:<11} {pr['gallows']:<3} {pr['infixed_freq']:>3}/{pr['base_freq']:<4}"
        draw.text((tx0, dy0 + 142 + idx * 21), line, fill=(30, 42, 56), font=f_mono)

    atomic_save_image(img, out_path)


def render_quantifiers_sonority_plate(results: Dict[str, Any], out_path: Path | str) -> None:
    """Render data/lang/plates/morphology_quantifiers_sonority.png."""
    W, H = 2200, 1450
    img = Image.new("RGB", (W, H), (252, 252, 250))
    draw = ImageDraw.Draw(img)

    f_title = _load_font(28)
    f_sub = _load_font(16)
    f_h2 = _load_font(20)
    f_body = _load_font(14)
    f_mono = _load_font(12, mono=True)
    f_tiny = _load_font(11, mono=True)

    qt = results["quantifier_test"]
    ph = results["phonotactics"]

    # Header
    draw.rectangle([0, 0, W, 86], fill=(20, 32, 48))
    draw.text((32, 16), "PHASE 2 — MULTIPLICITY QUANTIFIERS (1x..4x) & PHONOTACTIC SONORITY WAVE", fill=(255, 255, 255), font=f_title)
    adj_t = qt["adjacent_repeat_null_test"]
    sub = (
        f"Zipf Monotonic (runs): {qt['strict_zipf_monotonic_runs']}  |  "
        f"Adjacent Repeat Rate: {adj_t['observed_adj_repeat_rate']*100:.2f}% vs Null {adj_t['null_mean_adj_repeat_rate']*100:.2f}% "
        f"(z={adj_t['z_score']:+.2f}, ×{adj_t['enrichment_ratio']:.2f})  |  "
        f"Sonority Wave p={ph['wave_p_value']:.4g}"
    )
    draw.text((32, 52), sub, fill=(195, 215, 232), font=f_sub)

    # ---- Panel A: Multiplicity Run-Length Distribution (Top Left) ----
    ax0, ay0, aw, ah = 32, 112, 1050, 620
    draw.rectangle([ax0, ay0, ax0 + aw, ay0 + ah], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((ax0 + 18, ay0 + 14), "A. Multiplicity Run-Length Distribution (Log10 Scale: Observed vs Shuffled Null)", fill=(20, 32, 48), font=f_h2)
    sr = qt["spearman_runs_1_to_4"]
    draw.text(
        (ax0 + 18, ay0 + 44),
        f"Spearman(1..4): rho={sr['rho']:+.3f}  |  Decay: {qt['decay_ratios']}  |  Strict Zipf: {qt['strict_zipf_monotonic_runs']}",
        fill=(65, 80, 95), font=f_body,
    )
    px, py, pw, p_h = ax0 + 70, ay0 + 96, 480, 420
    draw.rectangle([px, py, px + pw, py + p_h], fill=(249, 250, 252), outline=(190, 198, 208))
    keys = ["1x", "2x", "3x", "4x+"]
    obs_vals = [qt["obs_runs_eval"].get(k, 0.0) for k in keys]
    nul_vals = [qt["null_expected_runs_eval"].get(k, 0.0) for k in keys]
    max_lg = max(2.0, math.ceil(max(math.log10(max(1.0, v)) for v in obs_vals + nul_vals) * 1.12))
    for lv in range(int(max_lg) + 1):
        yy = py + p_h - (lv / max_lg) * p_h
        draw.line([(px, yy), (px + pw, yy)], fill=(230, 234, 238))
        lbl = f"{int(10**lv):,}" if lv <= 3 else f"10^{lv}"
        draw.text((px - 52, yy - 7), lbl, fill=(80, 90, 100), font=f_tiny)
    sw = pw / 4.0
    for i, k in enumerate(keys):
        xc = px + (i + 0.5) * sw
        ho = (math.log10(max(1.0, obs_vals[i])) / max_lg) * p_h
        hn = (math.log10(max(1.0, nul_vals[i])) / max_lg) * p_h
        draw.rectangle([xc - 28, py + p_h - ho, xc - 2, py + p_h], fill=(22, 118, 152))
        draw.rectangle([xc + 2, py + p_h - hn, xc + 28, py + p_h], fill=(170, 180, 190))
        draw.text((xc - 12, py + p_h + 10), k, fill=(20, 32, 48), font=f_body)
        draw.text((xc - 30, py + p_h - ho - 18), f"{int(obs_vals[i]):,}", fill=(22, 118, 152), font=f_tiny)
    draw.rectangle([px + 250, py + 12, px + 264, py + 26], fill=(22, 118, 152))
    draw.text((px + 270, py + 12), "Observed (eval words)", fill=(30, 42, 56), font=f_tiny)
    draw.rectangle([px + 250, py + 34, px + 264, py + 48], fill=(170, 180, 190))
    draw.text((px + 270, py + 34), "Within-word shuffle null", fill=(30, 42, 56), font=f_tiny)

    # Top repeating graphemes table
    tx0 = ax0 + 585
    draw.text((tx0, ay0 + 96), "Top Repeating Graphemes:", fill=(20, 32, 48), font=f_body)
    draw.text((tx0, ay0 + 122), f"{'G':<3} {'1x':>7} {'2x':>6} {'3x':>5} {'4+':>4} {'Rep%':>6}", fill=(75, 85, 95), font=f_mono)
    for idx, d in enumerate(qt.get("top_repeating_graphemes", [])[:14]):
        ln = f"{d['char']:<3} {d['count_1x']:>7} {d['count_2x']:>6} {d['count_3x']:>5} {d['count_4plus']:>4} {d['repeat_rate']*100:>5.1f}%"
        draw.text((tx0, ay0 + 146 + idx * 24), ln, fill=(30, 42, 56), font=f_mono)

    # ---- Panel B: Slot Locking & Diagram Correlations (Top Right) ----
    bx0, by0, bw, bh = 1112, 112, 1056, 620
    draw.rectangle([bx0, by0, bx0 + bw, by0 + bh], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((bx0 + 18, by0 + 14), "B. Slot Locking, Diagram Quantity Correlations & Minimal Pairs", fill=(20, 32, 48), font=f_h2)

    sl = qt["slot_locking"]
    draw.text((bx0 + 18, by0 + 44), f"Positional slot-locking χ² = {sl['chi2_uniform_position']:.1f}, p = {sl['p_value_uniform_position']:.4g}", fill=(65, 80, 95), font=f_body)
    # Heatmap of 2x/3x/4x/5x+ across 5 relative bins
    hx0, hy0, hw, hh = bx0 + 78, by0 + 96, 460, 180
    rkeys = ["2x", "3x", "4x", "5x+"]
    cols = sl["positional_bins_labels"]
    hmat = np.array([sl["pos_hist_by_run_len"].get(k, [0]*5) for k in rkeys], dtype=np.float64)
    row_sums = np.maximum(1.0, hmat.sum(axis=1, keepdims=True))
    hnorm = hmat / row_sums
    cw, ch = hw / 5.0, hh / 4.0
    for j, cl in enumerate(cols):
        draw.text((hx0 + j * cw + 14, hy0 - 20), cl, fill=(30, 42, 56), font=f_tiny)
    for i, rk in enumerate(rkeys):
        draw.text((bx0 + 26, hy0 + i * ch + 14), rk, fill=(30, 42, 56), font=f_mono)
        for j in range(5):
            val = hnorm[i, j]
            col = _cmap_teal(val / max(0.35, float(hnorm.max()) if hnorm.max() > 0 else 1.0))
            draw.rectangle([hx0 + j * cw, hy0 + i * ch, hx0 + (j + 1) * cw - 1, hy0 + (i + 1) * ch - 1], fill=col, outline=(225, 230, 235))
            tc = (255, 255, 255) if val > 0.35 else (20, 32, 48)
            draw.text((hx0 + j * cw + 18, hy0 + i * ch + 14), f"{val*100:.0f}%", fill=tc, font=f_tiny)

    # Diagram correlations box
    dc = qt["diagram_correlations"]
    draw.text((bx0 + 18, by0 + 305), "Countable Quantity Correlations (5,000-perm Spearman):", fill=(20, 32, 48), font=f_body)
    corr_lines = [
        ("Jar bands/branches", dc["band_or_branch_count"]),
        ("Polar wheel ring idx", dc["polar_wheel_ring_idx"]),
        ("Paragraph line step", dc["paragraph_line_step"]),
        ("Paragraph rel line idx", dc["paragraph_rel_line_idx"]),
    ]
    for idx, (label, d) in enumerate(corr_lines):
        txt = f"{label:<24} n={d.get('n',0):>6}  rho={d.get('rho',0):+.4f}  p={d.get('p_value',1):.4g}"
        draw.text((bx0 + 24, by0 + 334 + idx * 24), txt, fill=(40, 52, 66), font=f_mono)

    # Object types
    draw.text((bx0 + 18, by0 + 448), "Multiplicity by Diagram Object Type:", fill=(20, 32, 48), font=f_body)
    for idx, ot in enumerate(dc.get("by_object_type", [])[:6]):
        txt = f"{ot['object_type']:<20} n={ot['n_tokens']:>5}  mean={ot['mean_multiplicity']:.2f}  >=2x:{ot['frac_ge2']*100:.1f}%"
        draw.text((bx0 + 24, by0 + 474 + idx * 22), txt, fill=(40, 52, 66), font=f_mono)

    # Minimal-pair families on right of Panel B
    fx0 = bx0 + 570
    draw.text((fx0, by0 + 76), "Minimal-Pair Multiplicity Families:", fill=(20, 32, 48), font=f_body)
    for idx, fam in enumerate(qt.get("minimal_pair_families", [])[:16]):
        mems = "  ".join(f"{m['word']}({m['count']})" for m in fam["members"][:3])
        draw.text((fx0, by0 + 104 + idx * 30), mems[:46], fill=(22, 62, 102), font=f_mono)

    # ---- Panel C: Phonotactic Sonority Wave (Bottom Left) ----
    cx0, cy0, cwp, chp = 32, 756, 1050, 650
    draw.rectangle([cx0, cy0, cx0 + cwp, cy0 + chp], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((cx0 + 18, cy0 + 14), "C. Phonotactic Sonority Wave (Sukhotin G=0, C=1, V=2)", fill=(20, 32, 48), font=f_h2)
    draw.text(
        (cx0 + 18, cy0 + 44),
        f"Global mean: {ph['global_mean_sonority']:.3f}  |  Wave variance p = {ph['wave_p_value']:.4g} (5,000 perms)  |  "
        f"V={','.join(ph['sukhotin_vowels'])}  |  G={','.join(ph['gallows_symbols']) or 'none'}",
        fill=(65, 80, 95), font=f_body,
    )

    wx, wy, ww, wh = cx0 + 68, cy0 + 96, 560, 440
    draw.rectangle([wx, wy, wx + ww, wy + wh], fill=(249, 250, 252), outline=(190, 198, 208))
    wave = ph["sonority_wave"]
    if wave:
        ymin, ymax = 0.2, 1.85
        for yv in [0.4, 0.8, 1.0, 1.2, 1.6]:
            yy = wy + wh - ((yv - ymin) / (ymax - ymin)) * wh
            draw.line([(wx, yy), (wx + ww, yy)], fill=(228, 232, 238))
            draw.text((wx - 36, yy - 7), f"{yv:.1f}", fill=(80, 90, 100), font=f_tiny)
        # Global mean dashed line
        gy = wy + wh - ((ph["global_mean_sonority"] - ymin) / (ymax - ymin)) * wh
        for xx in range(wx, wx + ww, 14):
            draw.line([(xx, gy), (min(wx + ww, xx + 7), gy)], fill=(150, 160, 170), width=2)
        pts = []
        for i, d in enumerate(wave):
            xx = wx + d["rel_pos"] * ww
            yy = wy + wh - ((max(ymin, min(ymax, d["mean_sonority"])) - ymin) / (ymax - ymin)) * wh
            pts.append((xx, yy))
            # Error bar
            eh = max(2.0, (d["sem"] / (ymax - ymin)) * wh * 2.0)
            draw.line([(xx, yy - eh), (xx, yy + eh)], fill=(22, 118, 152), width=2)
            draw.text((xx - 13, wy + wh + 8), f"{d['rel_pos']:.2f}", fill=(50, 60, 70), font=f_tiny)
        if len(pts) >= 2:
            draw.line(pts, fill=(22, 118, 152), width=4)
        for xx, yy in pts:
            draw.ellipse([xx - 5, yy - 5, xx + 5, yy + 5], fill=(196, 68, 48))
        draw.text((wx + 190, wy + wh + 30), "Normalized word position (0=start, 1=end)", fill=(55, 65, 75), font=f_tiny)

    # Bigram Obs/Exp 3x3 matrix
    mx0, my0 = cx0 + 675, cy0 + 130
    draw.text((mx0, my0 - 34), "Role Bigram Obs/Exp (G/C/V):", fill=(20, 32, 48), font=f_body)
    rlabs = ph["role_bigram_labels"]
    oe = ph["role_bigram_obs_exp"]
    sz = 88
    for j, rl in enumerate(rlabs):
        draw.text((mx0 + 44 + j * sz + 34, my0), rl, fill=(20, 32, 48), font=f_h2)
    for i, rl in enumerate(rlabs):
        draw.text((mx0 + 14, my0 + 36 + i * sz + 28), rl, fill=(20, 32, 48), font=f_h2)
        for j in range(3):
            v = oe[i][j]
            col = _cmap_diverging(math.log2(max(0.25, v)), vmax=1.2)
            draw.rectangle([mx0 + 44 + j * sz, my0 + 36 + i * sz, mx0 + 44 + (j + 1) * sz - 2, my0 + 36 + (i + 1) * sz - 2], fill=col, outline=(200, 206, 214))
            draw.text((mx0 + 44 + j * sz + 22, my0 + 36 + i * sz + 32), f"{v:.2f}×", fill=(20, 32, 48), font=f_body)

    # ---- Panel D: Positional Class Distribution & Word Length (Bottom Right) ----
    dx0, dy0, dw, dh = 1112, 756, 1056, 650
    draw.rectangle([dx0, dy0, dx0 + dw, dy0 + dh], fill=(255, 255, 255), outline=(210, 215, 222), width=2)
    draw.text((dx0 + 18, dy0 + 14), "D. Positional Sukhotin Class Profile & Word-Length Distribution", fill=(20, 32, 48), font=f_h2)

    # Stacked bar chart for initial / medial / final / solo
    pd = ph["positional_role_dist"]
    skeys = ["initial", "medial", "final", "solo"]
    sx0, sy0, swp, shp = dx0 + 70, dy0 + 86, 400, 420
    draw.rectangle([sx0, sy0, sx0 + swp, sy0 + shp], fill=(249, 250, 252), outline=(190, 198, 208))
    role_cols = {"G": (196, 68, 48), "C": (22, 118, 152), "V": (232, 174, 58)}
    for i, sk in enumerate(skeys):
        d = pd.get(sk, {})
        xc = sx0 + (i + 0.5) * (swp / 4.0)
        y_bot = sy0 + shp
        for rk in ["G", "C", "V"]:
            frac = float(d.get(rk, 0.0))
            bh_k = frac * shp
            draw.rectangle([xc - 30, y_bot - bh_k, xc + 30, y_bot], fill=role_cols[rk])
            if frac >= 0.08:
                draw.text((xc - 18, y_bot - bh_k * 0.5 - 7), f"{frac*100:.0f}%", fill=(255, 255, 255) if rk != "V" else (30, 30, 30), font=f_tiny)
            y_bot -= bh_k
        draw.text((xc - 24, sy0 + shp + 10), sk, fill=(20, 32, 48), font=f_body)
    # Legend
    lx = sx0
    for rk, lab in [("G", "Gallows"), ("C", "Consonant"), ("V", "Vowel")]:
        draw.rectangle([lx, sy0 + shp + 42, lx + 16, sy0 + shp + 58], fill=role_cols[rk])
        draw.text((lx + 22, sy0 + shp + 42), lab, fill=(30, 42, 56), font=f_body)
        lx += 130

    # Word length histogram
    wlh = ph["word_length_hist"]
    draw.text((dx0 + 520, dy0 + 56), f"Word Length (mean tok={ph['mean_word_length_tokens']:.2f}, type={ph['mean_word_length_types']:.2f})", fill=(20, 32, 48), font=f_body)
    lx0, ly0, lw, lh = dx0 + 520, dy0 + 86, 500, 420
    draw.rectangle([lx0, ly0, lx0 + lw, ly0 + lh], fill=(249, 250, 252), outline=(190, 198, 208))
    lk_list = sorted(wlh.keys(), key=lambda x: 99 if x.endswith("+") else int(x))
    max_lc = max([wlh[k] for k in lk_list], default=1)
    if lk_list:
        bw_l = lw / len(lk_list)
        for i, k in enumerate(lk_list):
            v = wlh[k]
            bh_l = (v / max(1, max_lc)) * (lh - 24)
            x1 = lx0 + i * bw_l + 4
            x2 = lx0 + (i + 1) * bw_l - 4
            draw.rectangle([x1, ly0 + lh - bh_l, x2, ly0 + lh], fill=(22, 118, 152))
            draw.text((x1 + 2, ly0 + lh + 8), k, fill=(30, 42, 56), font=f_tiny)

    atomic_save_image(img, out_path)


# ---------------------------------------------------------------------------
# Full Pipeline Entry Point
# ---------------------------------------------------------------------------

def run_pipeline(
    alphabet_path: Path | str,
    corpus_path: Path | str,
    out_json_path: Path | str,
    plate_dir: Path | str,
    n_perms: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    t0 = time.time()
    with open(corpus_path, "r", encoding="utf-8") as fh:
        corpus_data = json.load(fh)
    alphabet_data = None
    if alphabet_path and Path(alphabet_path).exists():
        with open(alphabet_path, "r", encoding="utf-8") as fh:
            alphabet_data = json.load(fh)

    tokens, word_counts = flatten_corpus(corpus_data)
    alphabet_info = load_alphabet_info(alphabet_data, word_counts)

    morph = induce_morphology(word_counts, alphabet_info)
    word_parses = morph["word_parses"]

    paradigms = analyze_paradigms(
        word_counts, word_parses, n_roots=40, n_frames=16, n_perms=n_perms, seed=seed
    )
    gallows_res = test_gallows_infixation(
        word_counts, word_parses, alphabet_info, n_perms=n_perms, seed=seed
    )
    quant_res = test_quantifiers(
        tokens, word_counts, word_parses, n_perms=n_perms, seed=seed
    )
    phon_res = analyze_phonotactics(
        word_counts, alphabet_info, n_bins=10, n_perms=n_perms, seed=seed
    )

    elapsed = round(time.time() - t0, 2)
    payload: Dict[str, Any] = {
        "metadata": {
            "alphabet_path": str(alphabet_path),
            "corpus_path": str(corpus_path),
            "n_perms": n_perms,
            "seed": seed,
            "total_tokens": len(tokens),
            "total_unique_types": len(word_counts),
            "elapsed_sec": elapsed,
        },
        "word_parses": word_parses,
        "prefixes": morph["prefixes"],
        "suffixes": morph["suffixes"],
        "roots": morph["roots"],
        "mdl_summary": morph["mdl_summary"],
        "harris_profile": morph["harris_profile"],
        "paradigm_tables": paradigms,
        "gallows_infix_test": gallows_res,
        "quantifier_test": quant_res,
        "phonotactics": phon_res,
    }

    atomic_write_json(out_json_path, payload, indent=2)

    pdir = Path(plate_dir)
    pdir.mkdir(parents=True, exist_ok=True)
    render_paradigms_plate(payload, pdir / "morphology_paradigms.png")
    render_quantifiers_sonority_plate(payload, pdir / "morphology_quantifiers_sonority.png")

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Unsupervised Morphology & Paradigm Inducer (Phase 2)")
    parser.add_argument("--alphabet", default="data/lang/alphabet.json")
    parser.add_argument("--corpus", default="data/lang/corpus.json")
    parser.add_argument("--out", default="data/lang/morphology.json")
    parser.add_argument("--plate-dir", default="data/lang/plates")
    parser.add_argument("--perms", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    res = run_pipeline(
        alphabet_path=args.alphabet,
        corpus_path=args.corpus,
        out_json_path=args.out,
        plate_dir=args.plate_dir,
        n_perms=args.perms,
        seed=args.seed,
    )
    mdl = res["mdl_summary"]
    pt = res["paradigm_tables"]
    gi = res["gallows_infix_test"]["word_level"]
    qt = res["quantifier_test"]
    print(
        f"[morphology] Done in {res['metadata']['elapsed_sec']}s | "
        f"types={mdl['total_types']} tokens={mdl['total_tokens']} | "
        f"seg_types={mdl['segmented_type_rate']*100:.1f}% | "
        f"prefixes={mdl['num_prefixes']} suffixes={mdl['num_suffixes']} | "
        f"paradigm_fill={pt['fill_density_pct']:.1f}% (null {pt['null_5000_fill_mean_pct']:.1f}%, p={pt['fill_p_value']:.4g}) | "
        f"gallows_hit={gi['hit_rate_gfree']*100:.1f}% (p={gi['p_value_flank_perm']:.4g}) | "
        f"zipf_runs={qt['strict_zipf_monotonic_runs']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
