#!/usr/bin/env python3
"""Phase 3: Tier-1 Grounded Semantics, Cross-Section Hyperlink Graph & Compound Recipe Proof.

Strictly tabula rasa: zero external knowledge, zero outside dictionaries, zero
historical hypotheses, zero external transcription tables. Every Tier 1 promotion MUST
survive 5,000-permutation Benjamini-Hochberg FDR (q < 0.05) against exact
empirical corpus or page-stratified permutation nulls.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import math
import multiprocessing as mp
import os
import pathlib
import sys
import time
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, stats
from skimage import measure, morphology

ROOT = pathlib.Path("/Users/sebastienbernard/manuscrpipt")
DATA_DIR = ROOT / "data"
V3_DIR = DATA_DIR / "v3"
PLATES_DIR = V3_DIR / "plates"

N_PERM_DEFAULT = 5000
FDR_ALPHA = 0.05
RNG_SEED = 20261222

# Color palette for crisp publication-style PIL plates
BG = (249, 247, 242)
PANEL_BG = (255, 254, 250)
INK = (34, 33, 30)
MUTED = (108, 106, 99)
GRID = (224, 219, 208)
BORDER = (195, 188, 174)
COL_VERB = (182, 64, 48)      # terracotta red: paragraph/operational
COL_NOUN = (38, 102, 152)     # cobalt blue: label/nominal
COL_BOT = (52, 128, 76)       # botanical green
COL_JAR = (196, 124, 36)      # ochre amber: jar catalog
COL_RECIPE = (154, 52, 92)    # plum: starred recipe
COL_WHEEL = (76, 86, 158)     # indigo: radial wheel
COL_CONDUIT = (42, 134, 146)  # teal: conduit figures
COL_GRAY = (158, 155, 148)
COL_SIG = (24, 132, 74)


# ---------------------------------------------------------------------------
# Atomic IO & Font helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: pathlib.Path, obj: Any) -> None:
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=None, separators=(",", ":"))
    os.replace(tmp, path)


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


def _safe_float(v: Any, default: float = 0.0) -> float:
    try:
        fv = float(v)
        if math.isnan(fv) or math.isinf(fv):
            return default
        return fv
    except Exception:
        return default


# ---------------------------------------------------------------------------
# Exact Statistical Primitives (BH FDR + 5,000-Perm Nulls)
# ---------------------------------------------------------------------------

def bh_fdr(p_values: Sequence[float]) -> List[float]:
    """Benjamini-Hochberg step-up adjusted q-values preserving input order."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    arr = np.clip(arr, 0.0, 1.0)
    order = np.argsort(arr, kind="mergesort")
    ranked = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    q_ranked = ranked * (m / ranks)
    # Reverse cumulative min ensures monotonicity
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = q_ranked
    return [float(x) for x in out]


def apply_fdr_to_records(records: List[Dict[str, Any]], p_key: str = "p", q_key: str = "q") -> List[Dict[str, Any]]:
    """Attach BH FDR q-values and sig_fdr flags to a list of test records in-place."""
    if not records:
        return records
    qs = bh_fdr([float(r[p_key]) for r in records])
    for r, q in zip(records, qs):
        r[q_key] = round(float(q), 8)
        r["sig_fdr"] = bool(q < FDR_ALPHA)
    return records


def log2_odds_ratio(k_a: int, n_a: int, k_b: int, n_b: int, pseudocount: float = 0.5) -> float:
    """Haldane-Anscombe corrected log2 odds ratio (A vs B)."""
    a = k_a + pseudocount
    b = max(0, n_a - k_a) + pseudocount
    c = k_b + pseudocount
    d = max(0, n_b - k_b) + pseudocount
    return float(math.log2((a * d) / (b * c)))


def perm_test_binary_2group(
    k_a: int,
    n_a: int,
    k_b: int,
    n_b: int,
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Exact two-group binary permutation test via hypergeometric resampling.

    Mathematically identical to permuting the pooled binary outcome labels
    `n_perm` times, using Phipson-Smyth (c+1)/(n_perm+1) p-value estimator.
    """
    n_tot = n_a + n_b
    k_tot = k_a + k_b
    if n_a <= 0 or n_b <= 0 or k_tot <= 0 or k_tot >= n_tot:
        rate_a = k_a / n_a if n_a > 0 else 0.0
        rate_b = k_b / n_b if n_b > 0 else 0.0
        return {
            "obs": round(rate_a, 6),
            "ctrl_rate": round(rate_b, 6),
            "null_mean": round(k_tot / n_tot, 6) if n_tot > 0 else 0.0,
            "k_null_mean": round(n_a * (k_tot / n_tot), 4) if n_tot > 0 else 0.0,
            "log2_or": 0.0,
            "rate_ratio": 1.0,
            "p": 1.0,
            "p_upper": 1.0,
            "p_lower": 1.0,
            "n_a": int(n_a),
            "k_a": int(k_a),
            "n_b": int(n_b),
            "k_b": int(k_b),
            "n": int(n_tot),
        }
    mu = n_a * (k_tot / n_tot)
    obs_diff = abs(k_a - mu)
    sims = rng.hypergeometric(k_tot, n_tot - k_tot, n_a, size=n_perm)
    c_two = int(np.sum(np.abs(sims - mu) >= obs_diff - 1e-12))
    c_up = int(np.sum(sims >= k_a))
    c_lo = int(np.sum(sims <= k_a))
    p_two = float((c_two + 1) / (n_perm + 1))
    p_up = float((c_up + 1) / (n_perm + 1))
    p_lo = float((c_lo + 1) / (n_perm + 1))
    rate_a = k_a / n_a
    rate_b = k_b / n_b
    null_rate = k_tot / n_tot
    rr = ((k_a + 0.5) / (n_a + 1.0)) / ((k_b + 0.5) / (n_b + 1.0))
    return {
        "obs": round(rate_a, 6),
        "ctrl_rate": round(rate_b, 6),
        "null_mean": round(null_rate, 6),
        "k_null_mean": round(mu, 4),
        "log2_or": round(log2_odds_ratio(k_a, n_a, k_b, n_b), 4),
        "rate_ratio": round(rr, 4),
        "p": round(p_two, 8),
        "p_upper": round(p_up, 8),
        "p_lower": round(p_lo, 8),
        "n_a": int(n_a),
        "k_a": int(k_a),
        "n_b": int(n_b),
        "k_b": int(k_b),
        "n": int(n_tot),
    }


def perm_test_stratified_binary(
    strata: Sequence[Tuple[int, int, int, int]],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Exact page-stratified (Mantel-Haenszel conditional) permutation test.

    Each stratum is `(k_a, n_a, k_b, n_b)` for one page containing BOTH groups.
    Simulates `sum_p Hypergeom(k_tot_p, n_tot_p - k_tot_p, n_a_p)` across pages,
    eliminating section/genre confounding completely.
    """
    valid = [(ka, na, kb, nb) for ka, na, kb, nb in strata if na > 0 and nb > 0]
    if not valid:
        return {
            "obs": 0.0, "ctrl_rate": 0.0, "null_mean": 0.0, "k_null_mean": 0.0,
            "log2_or": 0.0, "rate_ratio": 1.0, "p": 1.0, "p_upper": 1.0, "p_lower": 1.0,
            "n_a": 0, "k_a": 0, "n_b": 0, "k_b": 0, "n": 0, "n_strata": 0,
        }
    k_a_tot = sum(s[0] for s in valid)
    n_a_tot = sum(s[1] for s in valid)
    k_b_tot = sum(s[2] for s in valid)
    n_b_tot = sum(s[3] for s in valid)
    k_all = k_a_tot + k_b_tot
    n_all = n_a_tot + n_b_tot
    mu_tot = sum(na * ((ka + kb) / (na + nb)) for ka, na, kb, nb in valid)

    informative = [(ka, na, kb, nb) for ka, na, kb, nb in valid if 0 < (ka + kb) < (na + nb)]
    if not informative:
        return {
            "obs": round(k_a_tot / n_a_tot, 6), "ctrl_rate": round(k_b_tot / n_b_tot, 6),
            "null_mean": round(mu_tot / n_a_tot, 6), "k_null_mean": round(mu_tot, 4),
            "log2_or": 0.0, "rate_ratio": 1.0, "p": 1.0, "p_upper": 1.0, "p_lower": 1.0,
            "n_a": int(n_a_tot), "k_a": int(k_a_tot), "n_b": int(n_b_tot), "k_b": int(k_b_tot),
            "n": int(n_all), "n_strata": len(valid),
        }

    # Sum simulated k_a across informative strata (add constant strata where k_tot == na+nb)
    const_k = sum(na for ka, na, kb, nb in valid if (ka + kb) == (na + nb))
    sims = np.full(n_perm, const_k, dtype=np.int64)
    for ka, na, kb, nb in informative:
        kt = ka + kb
        nt = na + nb
        sims += rng.hypergeometric(kt, nt - kt, na, size=n_perm)

    obs_diff = abs(k_a_tot - mu_tot)
    c_two = int(np.sum(np.abs(sims - mu_tot) >= obs_diff - 1e-12))
    c_up = int(np.sum(sims >= k_a_tot))
    c_lo = int(np.sum(sims <= k_a_tot))
    p_two = float((c_two + 1) / (n_perm + 1))
    p_up = float((c_up + 1) / (n_perm + 1))
    p_lo = float((c_lo + 1) / (n_perm + 1))
    rate_a = k_a_tot / n_a_tot
    rate_b = k_b_tot / n_b_tot
    null_rate = mu_tot / n_a_tot
    # Stratified log2 ratio of observed vs expected k_a
    rr = ((k_a_tot + 0.5) / (n_a_tot + 1.0)) / ((mu_tot + 0.5) / (n_a_tot + 1.0))
    return {
        "obs": round(rate_a, 6),
        "ctrl_rate": round(rate_b, 6),
        "null_mean": round(null_rate, 6),
        "k_null_mean": round(mu_tot, 4),
        "log2_or": round(log2_odds_ratio(k_a_tot, n_a_tot, k_b_tot, n_b_tot), 4),
        "stratified_log2_oe": round(math.log2((k_a_tot + 0.5) / (mu_tot + 0.5)), 4),
        "rate_ratio": round(rr, 4),
        "p": round(p_two, 8),
        "p_upper": round(p_up, 8),
        "p_lower": round(p_lo, 8),
        "n_a": int(n_a_tot),
        "k_a": int(k_a_tot),
        "n_b": int(n_b_tot),
        "k_b": int(k_b_tot),
        "n": int(n_all),
        "n_strata": len(valid),
    }


def perm_test_spearman(
    x: np.ndarray,
    y: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Fast vectorized permutation test for Spearman rank correlation."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    n = len(x)
    if n < 8 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return {"rho": 0.0, "obs": 0.0, "null_mean": 0.0, "p": 1.0, "n": int(n)}
    rx = stats.rankdata(x)
    ry = stats.rankdata(y)
    rx = (rx - rx.mean()) / (np.linalg.norm(rx - rx.mean()) + 1e-15)
    ry = (ry - ry.mean()) / (np.linalg.norm(ry - ry.mean()) + 1e-15)
    rho_obs = float(np.dot(rx, ry))
    # Batch permutation matrix to keep memory tiny
    batch = 1000
    exceed = 0
    null_sum = 0.0
    done = 0
    while done < n_perm:
        b = min(batch, n_perm - done)
        idx = np.argsort(rng.random((b, n)), axis=1)
        rhos = ry[idx] @ rx
        exceed += int(np.sum(np.abs(rhos) >= abs(rho_obs) - 1e-12))
        null_sum += float(np.sum(rhos))
        done += b
    p = float((exceed + 1) / (n_perm + 1))
    return {
        "rho": round(rho_obs, 4),
        "obs": round(rho_obs, 4),
        "null_mean": round(null_sum / n_perm, 6),
        "p": round(p, 8),
        "n": int(n),
    }


def perm_test_diff_means(
    a: Sequence[float],
    b: Sequence[float],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Two-sample permutation test on difference of means (A - B)."""
    aa = np.asarray(a, dtype=np.float64)
    bb = np.asarray(b, dtype=np.float64)
    na, nb = len(aa), len(bb)
    if na == 0 or nb == 0:
        return {"mean_a": 0.0, "mean_b": 0.0, "diff": 0.0, "cohens_d": 0.0, "p": 1.0, "p_upper": 1.0, "n_a": na, "n_b": nb, "n": na + nb}
    mean_a = float(aa.mean())
    mean_b = float(bb.mean())
    diff_obs = mean_a - mean_b
    pooled = np.concatenate([aa, bb])
    tot = float(pooled.sum())
    n_tot = na + nb
    # Pooled SD for Cohen's d
    va = float(aa.var(ddof=1)) if na > 1 else 0.0
    vb = float(bb.var(ddof=1)) if nb > 1 else 0.0
    sp = math.sqrt(((na - 1) * va + (nb - 1) * vb) / max(1, n_tot - 2)) if n_tot > 2 else 1.0
    cohens_d = diff_obs / sp if sp > 1e-12 else 0.0

    batch = 1000
    c_two = 0
    c_up = 0
    done = 0
    null_sum = 0.0
    while done < n_perm:
        bs = min(batch, n_perm - done)
        idx = np.argsort(rng.random((bs, n_tot)), axis=1)[:, :na]
        sum_a = pooled[idx].sum(axis=1)
        diffs = (sum_a / na) - ((tot - sum_a) / nb)
        c_two += int(np.sum(np.abs(diffs) >= abs(diff_obs) - 1e-12))
        c_up += int(np.sum(diffs >= diff_obs - 1e-12))
        null_sum += float(np.sum(diffs))
        done += bs
    return {
        "mean_a": round(mean_a, 4),
        "mean_b": round(mean_b, 4),
        "diff": round(diff_obs, 4),
        "null_mean": round(null_sum / n_perm, 6),
        "cohens_d": round(cohens_d, 4),
        "p": round(float((c_two + 1) / (n_perm + 1)), 8),
        "p_upper": round(float((c_up + 1) / (n_perm + 1)), 8),
        "n_a": int(na),
        "n_b": int(nb),
        "n": int(n_tot),
    }


def monte_carlo_type1_calibration(
    n_trials: int = 5000,
    alpha: float = FDR_ALPHA,
    seed: int = 42,
) -> Dict[str, Any]:
    """Verify exact Type-I error rate under the global null (5,000 trials)."""
    rng = np.random.default_rng(seed)
    n_a, n_b, p0 = 200, 800, 0.15
    n_tot = n_a + n_b
    k_a = rng.binomial(n_a, p0, size=n_trials)
    k_b = rng.binomial(n_b, p0, size=n_trials)
    k_tot = k_a + k_b

    # Exact hypergeometric p-values (mid-p randomized exact check + strict discrete)
    strict_reject = 0
    rand_reject = 0
    for i in range(n_trials):
        ka, kt = int(k_a[i]), int(k_tot[i])
        if kt == 0 or kt == n_tot:
            continue
        mu = n_a * (kt / n_tot)
        lo = stats.hypergeom.cdf(ka, n_tot, kt, n_a)
        hi = stats.hypergeom.sf(ka - 1, n_tot, kt, n_a)
        pmf = stats.hypergeom.pmf(ka, n_tot, kt, n_a)
        # Strict discrete two-sided exact p
        p_strict = min(1.0, 2.0 * min(lo, hi))
        if p_strict < alpha:
            strict_reject += 1
        # Randomized exact two-sided p (calibrates exact Uniform(0,1) under discrete null)
        u = rng.random()
        p_lo_r = max(0.0, lo - u * pmf)
        p_hi_r = max(0.0, hi - (1.0 - u) * pmf)
        p_rand = min(1.0, 2.0 * min(p_lo_r, p_hi_r))
        if p_rand < alpha:
            rand_reject += 1

    # BH-FDR global-null FWER across 50 simultaneous null tests (1,000 reps)
    fwer_reps = 1000
    fwer_hits = 0
    for _ in range(fwer_reps):
        ps = rng.random(50)
        qs = bh_fdr(ps)
        if any(q < alpha for q in qs):
            fwer_hits += 1

    strict_rate = strict_reject / n_trials
    rand_rate = rand_reject / n_trials
    fwer_rate = fwer_hits / fwer_reps
    se = math.sqrt(alpha * (1.0 - alpha) / n_trials)
    return {
        "n_trials": int(n_trials),
        "alpha": float(alpha),
        "strict_discrete_type1_rate": round(strict_rate, 5),
        "randomized_exact_type1_rate": round(rand_rate, 5),
        "binomial_se": round(se, 5),
        "bh_fdr_global_null_fwer_50tests": round(fwer_rate, 5),
        "calibrated_ok": bool(abs(rand_rate - alpha) <= 4.0 * se and strict_rate <= alpha + 0.01 and fwer_rate <= alpha + 0.03),
    }


# ---------------------------------------------------------------------------
# Data Loading & Schema Normalization (works seamlessly with Phase 3 files)
# ---------------------------------------------------------------------------

def _extract_lines_from_page(page_obj: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Normalize a page dict from corpus_v3.json into list of line dicts."""
    lines = page_obj.get("lines") or []
    out: List[Dict[str, Any]] = []
    for i, ln in enumerate(lines):
        if isinstance(ln, dict):
            raw_words = ln.get("words") or []
            words = []
            y1_vals: List[float] = []
            y2_vals: List[float] = []
            x1_vals: List[float] = []
            x2_vals: List[float] = []
            is_pi = bool(ln.get("is_para_init", False))
            for w in raw_words:
                if isinstance(w, str):
                    if w.strip():
                        words.append(w.strip())
                elif isinstance(w, dict):
                    s = str(w.get("text") or w.get("word") or w.get("v3") or "").strip()
                    if s:
                        words.append(s)
                    if w.get("is_para_init"):
                        is_pi = True
                    wb = w.get("bbox")
                    if isinstance(wb, (list, tuple)) and len(wb) == 4:
                        x, y, bw, bh = float(wb[0]), float(wb[1]), float(wb[2]), float(wb[3])
                        x1_vals.append(x)
                        y1_vals.append(y)
                        x2_vals.append(x + max(0.0, bw))
                        y2_vals.append(y + max(0.0, bh))
            ctx = str(ln.get("context") or ln.get("region_type") or ln.get("type") or "paragraph")
            p_idx = ln.get("para_idx")
            if p_idx is None:
                p_idx = ln.get("paragraph_idx")
            lbbox = ln.get("bbox")
            if lbbox is None and x1_vals:
                lbbox = [min(x1_vals), min(y1_vals), max(x2_vals), max(y2_vals)]
            out.append({
                "line_idx": int(ln.get("line_idx", i)),
                "context": ctx,
                "para_idx": p_idx,
                "is_para_init": is_pi,
                "words": words,
                "bbox": lbbox,
            })
        elif isinstance(ln, list):
            words = [str(w).strip() for w in ln if str(w).strip()]
            out.append({"line_idx": i, "context": "paragraph", "para_idx": None, "is_para_init": False, "words": words, "bbox": None})
    return out


def _is_paragraph_line(line: Dict[str, Any]) -> bool:
    ctx = str(line.get("context", "")).lower()
    if any(tok in ctx for tok in ("label", "tag", "polar", "ring", "wheel_arc", "margin", "caption")):
        return False
    return len(line.get("words") or []) >= 2


def _group_lines_into_paragraphs(lines: List[Dict[str, Any]]) -> List[List[str]]:
    """Group paragraph lines into contiguous paragraph token lists."""
    para_lines = [ln for ln in lines if _is_paragraph_line(ln)]
    if not para_lines:
        return []
    # Respect explicit para_idx if provided
    if any(ln.get("para_idx") is not None for ln in para_lines):
        groups: Dict[Any, List[str]] = collections.OrderedDict()
        for ln in para_lines:
            key = ln.get("para_idx")
            groups.setdefault(key, []).extend(ln["words"])
        return [ws for ws in groups.values() if ws]

    # Split on explicit is_para_init OR large vertical gaps OR line_idx gaps
    paragraphs: List[List[str]] = []
    cur: List[str] = []
    prev_y2: Optional[float] = None
    prev_h: float = 35.0
    prev_idx: Optional[int] = None
    for ln in para_lines:
        bbox = ln.get("bbox")
        split = bool(cur and ln.get("is_para_init"))
        if not split and cur and isinstance(bbox, (list, tuple)) and len(bbox) == 4 and prev_y2 is not None:
            y1, y2 = float(bbox[1]), float(bbox[3])
            h = max(12.0, y2 - y1)
            gap = y1 - prev_y2
            if gap > max(28.0, 1.45 * prev_h) or gap < -prev_h:
                split = True
            prev_y2 = y2
            prev_h = 0.7 * prev_h + 0.3 * h
        elif not split and cur and prev_idx is not None and ln["line_idx"] - prev_idx > 1:
            split = True
            if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                prev_y2 = float(bbox[3])
                prev_h = max(12.0, float(bbox[3]) - float(bbox[1]))
        else:
            if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                prev_y2 = float(bbox[3])
                prev_h = max(12.0, float(bbox[3]) - float(bbox[1]))
        if split:
            paragraphs.append(cur)
            cur = []
        cur.extend(ln["words"])
        prev_idx = ln["line_idx"]
    if cur:
        paragraphs.append(cur)
    return paragraphs


def identify_topological_glyph_roles(glyph_catalog: Dict[str, Any]) -> Dict[str, Any]:
    """Identify key glyph families strictly from topological features."""
    glyphs = (
        glyph_catalog.get("graphemes")
        or glyph_catalog.get("glyphs")
        or glyph_catalog.get("catalog")
        or []
    )
    if isinstance(glyphs, dict):
        glyph_list = list(glyphs.values())
    else:
        glyph_list = list(glyphs)

    loop_stem_symbols: List[str] = list(glyph_catalog.get("opener_symbols") or [])
    gallows_symbols: List[str] = []
    bench_symbols: List[str] = []
    ring_symbols: List[str] = []
    double_loop_symbols: List[str] = []
    upper_loop_desc_symbols: List[str] = []
    vowels: List[str] = []
    consonants: List[str] = []
    topo_names = list(glyph_catalog.get("topo_names") or [])

    best_loop_stem: Optional[Tuple[float, str]] = None
    for g in glyph_list:
        if not isinstance(g, dict):
            continue
        sym = str(g.get("symbol") or g.get("char") or "")
        if not sym:
            continue
        role = str(g.get("sukhotin_role") or g.get("role") or "").lower()
        name = str(g.get("archetype") or g.get("topo_class") or g.get("label") or g.get("family") or g.get("kind") or "").lower()
        desc = str(g.get("description") or "").lower()
        feats = g.get("topo_features") or g.get("features") or g.get("topology") or {}
        if not isinstance(feats, dict):
            feats = {}
        if topo_names and isinstance(g.get("topo_mean"), list) and len(g["topo_mean"]) == len(topo_names):
            feats = {**feats, **dict(zip(topo_names, g["topo_mean"]))}
        combined = f"{name} {desc} {role}"
        if g.get("is_vowel") is True or "vowel" in role:
            vowels.append(sym)
        elif g.get("is_vowel") is False or "consonant" in role or "gallows" in role:
            consonants.append(sym)
        if any(k in combined for k in ("loop_stem", "4-shape", "4_shape", "left_loop", "opener_4", "loop-stem")):
            loop_stem_symbols.append(sym)
        if any(k in combined for k in ("gallows", "tall_asc", "ascender_2leg", "ascender")):
            gallows_symbols.append(sym)
        if any(k in combined for k in ("bench", "crossbar")):
            bench_symbols.append(sym)
        if any(k in combined for k in ("ring", "closed_oval", "oval", "o-shape", "o_shape")):
            ring_symbols.append(sym)
        if any(k in combined for k in ("double_loop", "figure_8", "figure-8", "8-shape", "8_shape")):
            double_loop_symbols.append(sym)
        if any(k in combined for k in ("upper_loop_desc", "comma_hook", "9-shape", "9_shape")):
            upper_loop_desc_symbols.append(sym)

        # Numeric score fallback if topo_class text doesn't carry explicit tag
        ls_score = _safe_float(
            feats.get("four_shape_score", feats.get("left_loop_right_stem", feats.get("four_shape", feats.get("loop_stem_score", 0.0))))
        )
        if ls_score > 0 and (best_loop_stem is None or ls_score > best_loop_stem[0]):
            best_loop_stem = (ls_score, sym)

    if not loop_stem_symbols and best_loop_stem is not None:
        loop_stem_symbols = [best_loop_stem[1]]

    return {
        "n_glyphs": len(glyph_list),
        "vowels": sorted(set(vowels)),
        "consonants": sorted(set(consonants)),
        "loop_stem_symbols": sorted(set(loop_stem_symbols)),
        "gallows_symbols": sorted(set(gallows_symbols)),
        "bench_symbols": sorted(set(bench_symbols)),
        "ring_symbols": sorted(set(ring_symbols)),
        "double_loop_symbols": sorted(set(double_loop_symbols)),
        "upper_loop_desc_symbols": sorted(set(upper_loop_desc_symbols)),
        "symbol_meta": {
            str(g.get("symbol") or g.get("char")): {
                "gid": g.get("gid") or g.get("id"),
                "topo_class": g.get("archetype") or g.get("topo_class") or g.get("label") or g.get("family") or "",
                "sukhotin_role": ("vowel" if g.get("is_vowel") is True else "consonant" if g.get("is_vowel") is False else (g.get("sukhotin_role") or g.get("role") or "")),
                "freq": g.get("count") or g.get("freq") or 0,
            }
            for g in glyph_list if isinstance(g, dict) and (g.get("symbol") or g.get("char"))
        },
    }


def _verify_label_alphabet_alignment(labels: List[Dict[str, Any]], glyph_catalog: Dict[str, Any]) -> Dict[str, Any]:
    """Check that labels_v3 texts match glyph_catalog gid_to_symbol mapping."""
    g2s = glyph_catalog.get("gid_to_symbol") or {}
    if not g2s:
        return {"checked": False, "aligned": True, "mismatch_count": 0}
    checked = 0
    mismatches = 0
    for lb in labels[:300]:
        gids = lb.get("gids")
        txt = "".join(lb.get("words") or [])
        if isinstance(gids, list) and gids and txt:
            rebuilt = "".join(g2s.get(g, "") for g in gids)
            if rebuilt:
                checked += 1
                if rebuilt != txt:
                    mismatches += 1
    aligned = (mismatches == 0) or (checked > 0 and mismatches / checked < 0.02)
    return {"checked": checked, "mismatches": mismatches, "aligned": aligned}
def _normalize_labels(labels_raw: Any) -> List[Dict[str, Any]]:
    if isinstance(labels_raw, dict):
        items = labels_raw.get("labels") or labels_raw.get("items") or []
    elif isinstance(labels_raw, list):
        items = labels_raw
    else:
        items = []
    out: List[Dict[str, Any]] = []
    for i, lb in enumerate(items):
        if not isinstance(lb, dict):
            continue
        words = lb.get("words")
        text = str(lb.get("text") or "").strip()
        if not words:
            words = [w for w in text.split() if w]
        else:
            words = [str(w).strip() for w in words if str(w).strip()]
        if not words:
            continue
        role = str(lb.get("object_role") or lb.get("role") or lb.get("object_class") or "unknown")
        out.append({
            "label_id": str(lb.get("label_id") or f"L{i:04d}"),
            "scan_id": str(lb.get("scan_id") or ""),
            "folio": str(lb.get("folio") or ""),
            "bbox": lb.get("bbox"),
            "text": text or " ".join(words),
            "words": words,
            "gids": lb.get("gids") or [],
            "object_role": role,
            "obj_traits": lb.get("obj_traits") or {},
            "radial_norm_r": lb.get("radial_norm_r"),
            "angle_deg": lb.get("angle_deg"),
            "sector_idx": lb.get("sector_idx"),
            "ink_confidence": _safe_float(lb.get("ink_confidence", 1.0), 1.0),
        })
    return out


# ---------------------------------------------------------------------------
# Morphology Induction (Harris Branching Entropy + MDL)
# ---------------------------------------------------------------------------

def _shannon_entropy(counter: Dict[str, float]) -> float:
    tot = sum(counter.values())
    if tot <= 0:
        return 0.0
    h = 0.0
    for c in counter.values():
        if c > 0:
            p = c / tot
            h -= p * math.log2(p)
    return h


def induce_v3_morphology(
    word_counts: Dict[str, int],
    max_affix_len: int = 3,
    max_prefixes: int = 18,
    max_suffixes: int = 18,
    glyph_roles: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Induce morphological prefixes, suffixes, and parses via Harris entropy + MDL."""
    vocab = {w: int(c) for w, c in word_counts.items() if w and c > 0}
    total_types = len(vocab)
    total_tokens = sum(vocab.values())
    alphabet = sorted({ch for w in vocab for ch in w})
    alpha_bits = math.log2(max(2, len(alphabet)))

    # 1. Build forward & backward Harris branching tries (weighted by log(1+freq) & type)
    fwd_children: Dict[str, Dict[str, int]] = collections.defaultdict(lambda: collections.Counter())
    fwd_tok: Dict[str, int] = collections.Counter()
    bwd_children: Dict[str, Dict[str, int]] = collections.defaultdict(lambda: collections.Counter())
    bwd_tok: Dict[str, int] = collections.Counter()

    for w, c in vocab.items():
        L = len(w)
        for k in range(min(L, max_affix_len + 2)):
            pre = w[:k]
            fwd_children[pre][w[k]] += 1
            fwd_tok[pre] += c
            suf = w[L - k:] if k > 0 else ""
            bwd_children[suf][w[L - 1 - k]] += 1
            bwd_tok[suf] += c

    # Candidate prefixes
    pre_cands = []
    for pre, ch_map in fwd_children.items():
        if not (1 <= len(pre) <= max_affix_len):
            continue
        type_cnt = sum(ch_map.values())
        tok_cnt = fwd_tok[pre]
        if type_cnt < 18 or tok_cnt < 60:
            continue
        h_succ = _shannon_entropy(ch_map)
        parent = pre[:-1]
        h_parent = _shannon_entropy(fwd_children[parent]) if parent in fwd_children else 0.0
        jump = h_succ - h_parent
        # Score combines distinct branching entropy, jump, and type coverage
        distinct_roots = sum(1 for w in vocab if w.startswith(pre) and len(w) > len(pre))
        if distinct_roots < 15:
            continue
        # MDL proxy gain: saving (len(pre) * alpha_bits) per additional type minus pointer cost
        est_saving = distinct_roots * (len(pre) * alpha_bits) - (len(pre) * alpha_bits + 12.0)
        score = h_succ * math.log1p(distinct_roots) + 0.35 * max(0.0, jump)
        pre_cands.append({
            "affix": pre,
            "len": len(pre),
            "type_count": int(type_cnt),
            "token_count": int(tok_cnt),
            "distinct_roots": int(distinct_roots),
            "h_succ": round(h_succ, 4),
            "h_succ_jump": round(jump, 4),
            "est_saving_bits": round(est_saving, 1),
            "score": round(score, 4),
        })
    pre_cands.sort(key=lambda r: (-r["score"], -r["distinct_roots"], r["affix"]))

    # Candidate suffixes
    suf_cands = []
    for suf, ch_map in bwd_children.items():
        if not (1 <= len(suf) <= max_affix_len):
            continue
        type_cnt = sum(ch_map.values())
        tok_cnt = bwd_tok[suf]
        if type_cnt < 18 or tok_cnt < 60:
            continue
        h_pred = _shannon_entropy(ch_map)
        parent = suf[1:]
        h_parent = _shannon_entropy(bwd_children[parent]) if parent in bwd_children else 0.0
        jump = h_pred - h_parent
        distinct_roots = sum(1 for w in vocab if w.endswith(suf) and len(w) > len(suf))
        if distinct_roots < 15:
            continue
        est_saving = distinct_roots * (len(suf) * alpha_bits) - (len(suf) * alpha_bits + 12.0)
        score = h_pred * math.log1p(distinct_roots) + 0.35 * max(0.0, jump)
        suf_cands.append({
            "affix": suf,
            "len": len(suf),
            "type_count": int(type_cnt),
            "token_count": int(tok_cnt),
            "distinct_roots": int(distinct_roots),
            "h_pred": round(h_pred, 4),
            "h_pred_jump": round(jump, 4),
            "est_saving_bits": round(est_saving, 1),
            "score": round(score, 4),
        })
    suf_cands.sort(key=lambda r: (-r["score"], -r["distinct_roots"], r["affix"]))

    # Two-part MDL helper
    def _compute_mdl(sel_pre: List[str], sel_suf: List[str]) -> Tuple[float, float, float, Dict[str, Tuple[str, str, str]]]:
        pre_set = sorted(sel_pre, key=lambda s: (-len(s), s))
        suf_set = sorted(sel_suf, key=lambda s: (-len(s), s))
        pre_bits_id = math.log2(max(2, len(pre_set) + 1))
        suf_bits_id = math.log2(max(2, len(suf_set) + 1))
        stems: Dict[str, int] = collections.Counter()
        parses: Dict[str, Tuple[str, str, str]] = {}
        for w, c in vocab.items():
            best_p = ""
            best_s = ""
            rem = w
            for p in pre_set:
                # Preserve meaningful stems: require remaining len >= 3 for 1-char prefix, >= 2 for multi-char
                min_rem = 3 if len(p) == 1 else 2
                if len(w) >= len(p) + min_rem and w.startswith(p):
                    best_p = p
                    rem = w[len(p):]
                    break
            for s in suf_set:
                min_rem = 3 if len(s) == 1 else 2
                if len(rem) >= len(s) + min_rem and rem.endswith(s):
                    best_s = s
                    rem = rem[:len(rem) - len(s)]
                    break
            parses[w] = (best_p, rem, best_s)
            stems[rem] += c
        # Lexicon bits: sum of characters in unique stems + prefixes + suffixes
        lex_chars = sum(len(st) + 1 for st in stems) + sum(len(p) + 1 for p in pre_set) + sum(len(s) + 1 for s in suf_set)
        lex_bits = lex_chars * alpha_bits
        # Pointer/encoding bits per unique word type in the morphological lexicon
        stem_bits_id = math.log2(max(2, len(stems)))
        enc_bits = total_types * (stem_bits_id + pre_bits_id + suf_bits_id)
        tot_tok = max(1, total_tokens)
        tok_code_bits = 0.0
        for st, sc in stems.items():
            tok_code_bits -= sc * math.log2(sc / tot_tok)
        # Penalize tiny over-segmented stubs gently via affix-slot overhead
        total_bits = lex_bits + enc_bits * 0.25 + tok_code_bits * 0.12
        return total_bits, lex_bits, enc_bits, parses

    # Pure character-level baseline MDL (no affixes)
    base_lex_bits = sum(len(w) + 1 for w in vocab) * alpha_bits
    base_total, _, _, _ = _compute_mdl([], [])

    # Greedy MDL selection of prefixes & suffixes
    selected_pre: List[str] = []
    selected_suf: List[str] = []
    cur_mdl = base_total

    # Prioritize multi-char affixes when they save MDL bits & have high branching entropy
    for cand in pre_cands:
        if len(selected_pre) >= max_prefixes:
            break
        if cand["h_succ"] < 1.35:
            continue
        trial = selected_pre + [cand["affix"]]
        t_mdl, _, _, _ = _compute_mdl(trial, selected_suf)
        if t_mdl < cur_mdl - 5.0:
            selected_pre.append(cand["affix"])
            cur_mdl = t_mdl

    for cand in suf_cands:
        if len(selected_suf) >= max_suffixes:
            break
        if cand["h_pred"] < 1.35:
            continue
        trial = selected_suf + [cand["affix"]]
        t_mdl, _, _, _ = _compute_mdl(selected_pre, trial)
        if t_mdl < cur_mdl - 5.0:
            selected_suf.append(cand["affix"])
            cur_mdl = t_mdl

    # Ensure top topological loop-stem opener symbols (if frequent) are represented cleanly
    if glyph_roles:
        for sym in glyph_roles.get("loop_stem_symbols", []):
            if sym not in selected_pre and fwd_tok.get(sym, 0) >= 80:
                if len(selected_pre) < max_prefixes + 2:
                    selected_pre.append(sym)

    final_total, final_lex_bits, final_enc_bits, parses = _compute_mdl(selected_pre, selected_suf)

    # Recompute exact stem/prefix/suffix statistics from final parses
    pre_stats: Dict[str, Dict[str, Any]] = {}
    suf_stats: Dict[str, Dict[str, Any]] = {}
    stem_counts_tok: Dict[str, int] = collections.Counter()
    stem_counts_typ: Dict[str, int] = collections.Counter()
    stem_prefixes: Dict[str, set] = collections.defaultdict(set)
    stem_suffixes: Dict[str, set] = collections.defaultdict(set)
    stem_frames: Dict[str, set] = collections.defaultdict(set)
    stem_words: Dict[str, List[Tuple[int, str]]] = collections.defaultdict(list)
    pre_roots: Dict[str, set] = collections.defaultdict(set)
    suf_roots: Dict[str, set] = collections.defaultdict(set)
    pre_tok: Dict[str, int] = collections.Counter()
    pre_typ: Dict[str, int] = collections.Counter()
    suf_tok: Dict[str, int] = collections.Counter()
    suf_typ: Dict[str, int] = collections.Counter()

    for w, (p, st, s) in parses.items():
        c = vocab[w]
        stem_counts_tok[st] += c
        stem_counts_typ[st] += 1
        stem_frames[st].add(f"{p}-_-{s}")
        stem_words[st].append((c, w))
        if p:
            pre_tok[p] += c
            pre_typ[p] += 1
            pre_roots[p].add(st)
            stem_prefixes[st].add(p)
        if s:
            suf_tok[s] += c
            suf_typ[s] += 1
            suf_roots[s].add(st)
            stem_suffixes[st].add(s)

    pre_cand_map = {r["affix"]: r for r in pre_cands}
    suf_cand_map = {r["affix"]: r for r in suf_cands}

    prefixes_out = []
    for p in selected_pre:
        cm = pre_cand_map.get(p, {})
        sample_roots = sorted(pre_roots[p], key=lambda st: -stem_counts_tok[st])[:8]
        prefixes_out.append({
            "affix": p,
            "type_count": int(pre_typ[p]),
            "token_count": int(pre_tok[p]),
            "distinct_roots": int(len(pre_roots[p])),
            "h_succ": cm.get("h_succ", round(_shannon_entropy(fwd_children.get(p, {})), 4)),
            "h_succ_jump": cm.get("h_succ_jump", 0.0),
            "sample_roots": sample_roots,
        })
    prefixes_out.sort(key=lambda r: -r["token_count"])

    suffixes_out = []
    for s in selected_suf:
        cm = suf_cand_map.get(s, {})
        sample_roots = sorted(suf_roots[s], key=lambda st: -stem_counts_tok[st])[:8]
        suffixes_out.append({
            "affix": s,
            "type_count": int(suf_typ[s]),
            "token_count": int(suf_tok[s]),
            "distinct_roots": int(len(suf_roots[s])),
            "h_pred": cm.get("h_pred", round(_shannon_entropy(bwd_children.get(s, {})), 4)),
            "h_pred_jump": cm.get("h_pred_jump", 0.0),
            "sample_roots": sample_roots,
        })
    suffixes_out.sort(key=lambda r: -r["token_count"])

    # Quantifier multiplicity runs (max identical consecutive character run in each token)
    run_tok: Dict[int, int] = collections.Counter()
    run_typ: Dict[int, int] = collections.Counter()
    run_chars: Dict[int, Dict[str, int]] = collections.defaultdict(collections.Counter)
    for w, c in vocab.items():
        max_r = 1
        cur_r = 1
        best_ch = w[0]
        for i in range(1, len(w)):
            if w[i] == w[i - 1]:
                cur_r += 1
                if cur_r > max_r:
                    max_r = cur_r
                    best_ch = w[i]
            else:
                cur_r = 1
        bucket = min(max_r, 4)
        run_tok[bucket] += c
        run_typ[bucket] += 1
        run_chars[bucket][best_ch] += c
    quantifiers_out = [
        {
            "run_len": r,
            "label": f"{r}x" if r < 4 else "4x+",
            "token_count": int(run_tok[r]),
            "type_count": int(run_typ[r]),
            "token_share": round(run_tok[r] / max(1, total_tokens), 5),
            "top_chars": [ch for ch, _ in run_chars[r].most_common(4)],
        }
        for r in (1, 2, 3, 4)
    ]

    # Top function-particle candidates (short len<=3, high token frequency)
    particles_out = []
    for w, c in sorted(vocab.items(), key=lambda kv: -kv[1]):
        if len(w) <= 3 and c >= 25:
            p, st, s = parses[w]
            particles_out.append({
                "word": w,
                "len": len(w),
                "token_count": int(c),
                "token_share": round(c / max(1, total_tokens), 5),
                "parse": {"prefix": p, "stem": st, "suffix": s},
            })
        if len(particles_out) >= 40:
            break

    stems_out = []
    for st, tok_c in stem_counts_tok.most_common(500):
        top_forms = [w for _, w in sorted(stem_words[st], reverse=True)[:5]]
        stems_out.append({
            "stem": st,
            "token_count": int(tok_c),
            "type_count": int(stem_counts_typ[st]),
            "distinct_prefixes": int(len(stem_prefixes[st])),
            "distinct_suffixes": int(len(stem_suffixes[st])),
            "distinct_frames": int(len(stem_frames[st])),
            "top_forms": top_forms,
        })

    word_parses_dict = {
        w: {"prefix": p, "stem": st, "suffix": s, "freq": int(vocab[w])}
        for w, (p, st, s) in parses.items()
    }

    segmented_types = sum(1 for _, (p, _, s) in parses.items() if p or s)
    return {
        "prefixes": prefixes_out,
        "suffixes": suffixes_out,
        "quantifiers": quantifiers_out,
        "particles": particles_out,
        "stems": stems_out,
        "word_parses": word_parses_dict,
        "mdl_summary": {
            "baseline_lex_bits": round(base_lex_bits, 1),
            "baseline_total_bits": round(base_total, 1),
            "final_lex_bits": round(final_lex_bits, 1),
            "final_total_bits": round(final_total, 1),
            "bits_saved": round(base_total - final_total, 1),
            "compression_ratio": round(final_total / max(1.0, base_total), 4),
            "total_types": int(total_types),
            "total_tokens": int(total_tokens),
            "segmented_types": int(segmented_types),
            "segmented_type_rate": round(segmented_types / max(1, total_types), 4),
            "n_prefixes": len(prefixes_out),
            "n_suffixes": len(suffixes_out),
            "n_unique_stems": int(len(stem_counts_tok)),
        },
    }


# ---------------------------------------------------------------------------
# Experiment 1: Static Labels (Nouns) vs Operational Clauses (Verbs/Particles)
# ---------------------------------------------------------------------------

def parse_any_word(
    w: str,
    word_parses: Dict[str, Dict[str, Any]],
    pre_sorted: Sequence[str],
    suf_sorted: Sequence[str],
) -> Tuple[str, str, str]:
    """Deterministically parse ANY word (including OOV label words) using the exact induced affix rule."""
    info = word_parses.get(w)
    if info:
        return info["prefix"], info["stem"], info["suffix"]
    best_p = ""
    best_s = ""
    rem = w
    for p in pre_sorted:
        min_rem = 3 if len(p) == 1 else 2
        if len(w) >= len(p) + min_rem and w.startswith(p):
            best_p = p
            rem = w[len(p):]
            break
    for s in suf_sorted:
        min_rem = 3 if len(s) == 1 else 2
        if len(rem) >= len(s) + min_rem and rem.endswith(s):
            best_s = s
            rem = rem[:len(rem) - len(s)]
            break
    return best_p, rem, best_s


def _make_parser(morph: Dict[str, Any]):
    """Create a fast deterministic parser + stemmer closure covering OOV words identically."""
    wp = morph.get("word_parses") or {}
    pre_sorted = sorted((r["affix"] for r in (morph.get("prefixes") or [])), key=lambda s: (-len(s), s))
    suf_sorted = sorted((r["affix"] for r in (morph.get("suffixes") or [])), key=lambda s: (-len(s), s))
    cache: Dict[str, Tuple[str, str, str]] = {}

    def _parse(w: str) -> Tuple[str, str, str]:
        hit = cache.get(w)
        if hit is not None:
            return hit
        res = parse_any_word(w, wp, pre_sorted, suf_sorted)
        cache[w] = res
        return res

    return _parse


def _short_folio(folio: str) -> str:
    s = str(folio or "").replace(" (part)", "").replace(" (foldout)", "")
    if " and " in s:
        s = s.split(" and ")[0] + "+"
    return s.strip()[:10]


_SHORT_ROLE_MAP = {
    "botanical_tag": "bot_tag",
    "mini_root_bulb": "root_bulb",
    "mini_leaf_flower": "leaf_flwr",
    "jar_vessel": "jar",
    "wheel_star": "w_star",
    "wheel_tub_figure": "w_tub",
    "wheel_free_figure": "w_free",
    "wheel_center_emblem": "w_center",
    "conduit_figure": "conduit",
}


def run_noun_vs_verb_rosetta(
    pages_lines: Dict[str, List[Dict[str, Any]]],
    labels: List[Dict[str, Any]],
    morph: Dict[str, Any],
    glyph_roles: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Compare verified static labels vs clause-interior paragraph words.

    Runs BOTH codex-wide AND Mantel-Haenszel within-page paired tests on every
    prefix, suffix, initial glyph, particle, stem, and circumfix frame.
    """
    _parse = _make_parser(morph)

    # Gather label words per page
    label_words_by_page: Dict[str, List[str]] = collections.defaultdict(list)
    for lb in labels:
        sid = lb["scan_id"]
        for w in lb["words"]:
            if w:
                label_words_by_page[sid].append(w)

    # Gather clause-interior paragraph words per page (and all-para words for comparison)
    para_int_by_page: Dict[str, List[str]] = collections.defaultdict(list)
    para_all_by_page: Dict[str, List[str]] = collections.defaultdict(list)
    for sid, lines in pages_lines.items():
        for ln in lines:
            if not _is_paragraph_line(ln):
                continue
            ws = ln["words"]
            para_all_by_page[sid].extend(ws)
            if len(ws) >= 3:
                para_int_by_page[sid].extend(ws[1:-1])
            elif len(ws) == 2:
                para_int_by_page[sid].extend(ws)

    all_label_words = [w for ws in label_words_by_page.values() for w in ws]
    all_para_int = [w for ws in para_int_by_page.values() for w in ws]
    all_para_all = [w for ws in para_all_by_page.values() for w in ws]
    paired_pages = sorted(set(label_words_by_page) & set(para_int_by_page))

    # Pre-count feature occurrences per page for fast stratified tests
    def _count_features_per_page(words_by_page: Dict[str, List[str]], fn) -> Tuple[Dict[str, int], Dict[str, Dict[str, int]]]:
        tot: Dict[str, int] = collections.Counter()
        per_p: Dict[str, Dict[str, int]] = collections.defaultdict(collections.Counter)
        for sid, ws in words_by_page.items():
            for w in ws:
                feat = fn(w)
                if feat:
                    tot[feat] += 1
                    per_p[sid][feat] += 1
        return tot, per_p

    fn_map = {
        "prefix": lambda w: _parse(w)[0],
        "suffix": lambda w: _parse(w)[2],
        "stem": lambda w: _parse(w)[1],
        "initial": lambda w: w[0] if w else "",
        "terminal": lambda w: w[-1] if w else "",
        "particle": lambda w: w if len(w) <= 3 else "",
        "frame": lambda w: f"{_parse(w)[0]}-_-{_parse(w)[2]}" if (_parse(w)[0] or _parse(w)[2]) else "",
    }

    cand_map = {
        "prefix": [r["affix"] for r in morph["prefixes"]],
        "suffix": [r["affix"] for r in morph["suffixes"]],
        "stem": [r["stem"] for r in morph["stems"][:120]],
        "initial": sorted({w[0] for w in all_para_int + all_label_words if w}),
        "terminal": sorted({w[-1] for w in all_para_int + all_label_words if w}),
        "particle": [r["word"] for r in morph["particles"][:40]],
        "frame": [],  # populated dynamically by top >=40 count
    }

    n_lab = len(all_label_words)
    n_par = len(all_para_int)

    # Precompute frame top candidates
    frame_tot_p, _ = _count_features_per_page(para_int_by_page, fn_map["frame"])
    frame_tot_l, _ = _count_features_per_page(label_words_by_page, fn_map["frame"])
    frame_comb = collections.Counter()
    for k, v in frame_tot_p.items():
        frame_comb[k] += v
    for k, v in frame_tot_l.items():
        frame_comb[k] += v
    cand_map["frame"] = [k for k, v in frame_comb.most_common(60) if v >= 40]

    # Pre-build word-length bucket helper for length-stratified Mantel-Haenszel control
    def _len_bucket(w: str) -> int:
        L = len(w)
        return L if L <= 6 else 7

    para_by_len: Dict[int, List[str]] = collections.defaultdict(list)
    label_by_len: Dict[int, List[str]] = collections.defaultdict(list)
    for w in all_para_int:
        para_by_len[_len_bucket(w)].append(w)
    for w in all_label_words:
        label_by_len[_len_bucket(w)].append(w)
    shared_lens = sorted(set(para_by_len) & set(label_by_len))

    families: Dict[str, List[Dict[str, Any]]] = {}
    for kind in ("prefix", "suffix", "initial", "terminal", "particle", "stem", "frame"):
        fn = fn_map[kind]
        lt, lp = _count_features_per_page(label_words_by_page, fn)
        pt, pp = _count_features_per_page(para_int_by_page, fn)
        p_len_cnt = {lb: collections.Counter(fn(w) for w in para_by_len[lb]) for lb in shared_lens}
        l_len_cnt = {lb: collections.Counter(fn(w) for w in label_by_len[lb]) for lb in shared_lens}

        codex_recs: List[Dict[str, Any]] = []
        paired_recs: List[Dict[str, Any]] = []
        len_recs: List[Dict[str, Any]] = []
        for feat in cand_map[kind]:
            k_l = int(lt.get(feat, 0))
            k_p = int(pt.get(feat, 0))
            if (k_l + k_p) < 12:
                continue
            # Codex-wide: A = para_int (operational), B = labels (static)
            res_c = perm_test_binary_2group(k_p, n_par, k_l, n_lab, rng, n_perm=n_perm)
            direction = "paragraph_operational" if res_c["obs"] > res_c["ctrl_rate"] else "label_nominal"
            codex_recs.append({
                "id": f"{kind}:{feat}",
                "feature": feat,
                "kind": kind,
                "family": f"rosetta_{kind}_codex",
                "metric": "para_int_vs_label_rate",
                "direction": direction,
                "para_rate": res_c["obs"],
                "label_rate": res_c["ctrl_rate"],
                "obs": res_c["obs"],
                "null_mean": res_c["null_mean"],
                "log2_or": res_c["log2_or"],
                "rate_ratio": res_c["rate_ratio"],
                "p": res_c["p"],
                "k_a": res_c["k_a"],
                "n_a": res_c["n_a"],
                "k_b": res_c["k_b"],
                "n_b": res_c["n_b"],
                "n": res_c["n"],
            })

            # Stratified within-page paired test
            strata = [
                (int(pp[sid].get(feat, 0)), len(para_int_by_page[sid]),
                 int(lp[sid].get(feat, 0)), len(label_words_by_page[sid]))
                for sid in paired_pages
            ]
            res_s = perm_test_stratified_binary(strata, rng, n_perm=n_perm)
            dir_s = "paragraph_operational" if res_s["obs"] > res_s["null_mean"] else "label_nominal"
            paired_recs.append({
                "id": f"{kind}:{feat}",
                "feature": feat,
                "kind": kind,
                "family": f"rosetta_{kind}_paired",
                "metric": "within_page_paired_para_vs_label",
                "direction": dir_s,
                "para_rate": res_s["obs"],
                "label_rate": res_s["ctrl_rate"],
                "obs": res_s["obs"],
                "null_mean": res_s["null_mean"],
                "log2_or": res_s["log2_or"],
                "stratified_log2_oe": res_s.get("stratified_log2_oe", 0.0),
                "rate_ratio": res_s["rate_ratio"],
                "p": res_s["p"],
                "k_a": res_s["k_a"],
                "n_a": res_s["n_a"],
                "k_b": res_s["k_b"],
                "n_b": res_s["n_b"],
                "n": res_s["n"],
                "n_strata": res_s.get("n_strata", 0),
            })

            # Word-length-stratified Mantel-Haenszel control (eliminates word-length confounding!)
            if kind in ("prefix", "suffix", "initial", "terminal"):
                l_strata = [
                    (int(p_len_cnt[lb].get(feat, 0)), len(para_by_len[lb]),
                     int(l_len_cnt[lb].get(feat, 0)), len(label_by_len[lb]))
                    for lb in shared_lens
                ]
                res_l = perm_test_stratified_binary(l_strata, rng, n_perm=n_perm)
                dir_l = "paragraph_operational" if res_l["obs"] > res_l["null_mean"] else "label_nominal"
                len_recs.append({
                    "id": f"{kind}:{feat}",
                    "feature": feat,
                    "kind": kind,
                    "family": f"rosetta_{kind}_lenmatched",
                    "metric": "length_matched_para_vs_label",
                    "direction": dir_l,
                    "para_rate": res_l["obs"],
                    "label_rate": res_l["ctrl_rate"],
                    "obs": res_l["obs"],
                    "null_mean": res_l["null_mean"],
                    "log2_or": res_l["log2_or"],
                    "stratified_log2_oe": res_l.get("stratified_log2_oe", 0.0),
                    "rate_ratio": res_l["rate_ratio"],
                    "p": res_l["p"],
                    "k_a": res_l["k_a"],
                    "n_a": res_l["n_a"],
                    "k_b": res_l["k_b"],
                    "n_b": res_l["n_b"],
                    "n": res_l["n"],
                    "n_strata": res_l.get("n_strata", 0),
                })

        apply_fdr_to_records(codex_recs)
        apply_fdr_to_records(paired_recs)
        codex_recs.sort(key=lambda r: (r["q"], -abs(r["log2_or"])))
        paired_recs.sort(key=lambda r: (r["q"], -abs(r["log2_or"])))
        families[f"rosetta_{kind}_codex"] = codex_recs
        families[f"rosetta_{kind}_paired"] = paired_recs
        if len_recs:
            apply_fdr_to_records(len_recs)
            len_recs.sort(key=lambda r: (r["q"], -abs(r["log2_or"])))
            families[f"rosetta_{kind}_lenmatched"] = len_recs

    # Structural summary stats: length, vocabulary overlap, loop-stem family rate
    lab_set = set(all_label_words)
    par_set = set(all_para_int)
    inter = lab_set & par_set
    union = lab_set | par_set
    len_test = perm_test_diff_means(
        [len(w) for w in all_para_int[:8000]],
        [len(w) for w in all_label_words],
        rng,
        n_perm=min(n_perm, 2000),
    )

    loop_syms = set(glyph_roles.get("loop_stem_symbols", []))
    loop_summary = {}
    if loop_syms:
        k_p_loop = sum(1 for w in all_para_int if w and w[0] in loop_syms)
        k_l_loop = sum(1 for w in all_label_words if w and w[0] in loop_syms)
        loop_codex = perm_test_binary_2group(k_p_loop, n_par, k_l_loop, n_lab, rng, n_perm=n_perm)
        strata_loop = [
            (sum(1 for w in para_int_by_page[sid] if w and w[0] in loop_syms), len(para_int_by_page[sid]),
             sum(1 for w in label_words_by_page[sid] if w and w[0] in loop_syms), len(label_words_by_page[sid]))
            for sid in paired_pages
        ]
        loop_paired = perm_test_stratified_binary(strata_loop, rng, n_perm=n_perm)
        loop_summary = {
            "loop_stem_symbols": sorted(loop_syms),
            "codex": loop_codex,
            "paired": loop_paired,
        }

    # Collect corpus_v3 own diagram_label words for same-pipeline direction-replication check
    diag_corpus_words = [
        w for lines in pages_lines.values() for ln in lines
        if "label" in str(ln.get("context", "")).lower()
        for w in ln["words"] if w
    ]
    dc_ini = collections.Counter(w[0] for w in diag_corpus_words)
    pi_ini = collections.Counter(w[0] for w in all_para_int)
    li_ini = collections.Counter(w[0] for w in all_label_words)
    n_dc = max(1, len(diag_corpus_words))
    ini_replication = []
    for ch in sorted(set(pi_ini) | set(li_ini)):
        rp = pi_ini[ch] / max(1, n_par)
        rl = li_ini[ch] / max(1, n_lab)
        rd = dc_ini[ch] / n_dc
        dir_lab = "label_nominal" if rl > rp else "paragraph_operational"
        dir_dc = "label_nominal" if rd > rp else "paragraph_operational"
        ini_replication.append({
            "char": ch,
            "para_rate": round(rp, 5),
            "labels_v3_rate": round(rl, 5),
            "corpus_diag_label_rate": round(rd, 5),
            "direction_labels_v3": dir_lab,
            "direction_corpus_diag": dir_dc,
            "replicates_direction": bool(dir_lab == dir_dc),
            "k_diag_corpus": int(dc_ini[ch]),
        })

    # Gather top operational vs nominal Tier-1 highlights
    sig_operational = []
    sig_nominal = []
    for fam_name, recs in families.items():
        if not fam_name.endswith("_codex") and not fam_name.endswith("_paired"):
            continue
        for r in recs:
            if r["sig_fdr"]:
                if r["direction"] == "paragraph_operational":
                    sig_operational.append(r)
                else:
                    sig_nominal.append(r)
    sig_operational.sort(key=lambda r: (r["q"], -r["log2_or"]))
    sig_nominal.sort(key=lambda r: (r["q"], r["log2_or"]))

    return {
        "n_label_words": int(n_lab),
        "n_para_interior_words": int(n_par),
        "n_para_all_words": int(len(all_para_all)),
        "n_paired_pages": int(len(paired_pages)),
        "paired_pages": paired_pages,
        "label_type_count": int(len(lab_set)),
        "para_type_count": int(len(par_set)),
        "vocab_jaccard": round(len(inter) / max(1, len(union)), 4),
        "label_types_in_para_rate": round(len(inter) / max(1, len(lab_set)), 4),
        "word_length_para_vs_label": len_test,
        "loop_stem_family_contrast": loop_summary,
        "corpus_diag_label_replication": {
            "n_corpus_diag_label_words": int(len(diag_corpus_words)),
            "n_chars_replicated": sum(1 for x in ini_replication if x["replicates_direction"]),
            "n_chars_total": len(ini_replication),
            "by_initial": ini_replication,
        },
        "families": families,
        "n_sig_fdr_by_family": {k: sum(1 for r in v if r["sig_fdr"]) for k, v in families.items()},
        "top_operational_tier1": sig_operational[:25],
        "top_nominal_tier1": sig_nominal[:25],
    }


# ---------------------------------------------------------------------------
# Experiment 2: Object-Class Anchors, Minimal Pairs & Botanical Visual Traits
# ---------------------------------------------------------------------------

def run_object_class_and_minimal_pairs(
    labels: List[Dict[str, Any]],
    morph: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Test prefix/suffix/stem enrichment across diagram object roles + minimal pairs."""
    _parse = _make_parser(morph)

    role_words: Dict[str, List[str]] = collections.defaultdict(list)
    role_label_counts: Dict[str, int] = collections.Counter()
    for lb in labels:
        role = lb["object_role"]
        role_label_counts[role] += 1
        role_words[role].extend(lb["words"])

    target_roles = [
        r for r in (
            "jar_vessel", "mini_root_bulb", "mini_leaf_flower",
            "wheel_star", "wheel_tub_figure", "wheel_free_figure",
            "conduit_figure", "botanical_tag", "wheel_center_emblem",
        )
        if len(role_words.get(r, [])) >= 10
    ]

    all_label_words = [w for lb in labels for w in lb["words"]]
    n_all = len(all_label_words)

    def _test_role_family(fam_name: str, extract_fn, min_total: int = 8) -> List[Dict[str, Any]]:
        tot_counts = collections.Counter(extract_fn(w) for w in all_label_words)
        feats = [f for f, c in tot_counts.most_common(80) if f and c >= min_total]
        recs: List[Dict[str, Any]] = []
        for role in target_roles:
            rw = role_words[role]
            n_r = len(rw)
            n_o = n_all - n_r
            if n_o <= 0:
                continue
            r_counts = collections.Counter(extract_fn(w) for w in rw)
            for f in feats:
                k_r = int(r_counts.get(f, 0))
                k_o = int(tot_counts[f] - k_r)
                res = perm_test_binary_2group(k_r, n_r, k_o, n_o, rng, n_perm=n_perm)
                recs.append({
                    "id": f"{role}|{fam_name}:{f}",
                    "object_role": role,
                    "feature": f,
                    "family": fam_name,
                    "metric": "role_vs_other_labels_rate",
                    "direction": "enriched" if res["obs"] > res["ctrl_rate"] else "depleted",
                    "obs": res["obs"],
                    "ctrl_rate": res["ctrl_rate"],
                    "null_mean": res["null_mean"],
                    "log2_or": res["log2_or"],
                    "rate_ratio": res["rate_ratio"],
                    "p": res["p"],
                    "k_a": res["k_a"],
                    "n_a": res["n_a"],
                    "k_b": res["k_b"],
                    "n_b": res["n_b"],
                    "n": res["n"],
                })
        apply_fdr_to_records(recs)
        recs.sort(key=lambda r: (r["q"], -abs(r["log2_or"])))
        return recs

    fam_pre = _test_role_family("obj_class_prefixes", lambda w: _parse(w)[0], min_total=10)
    fam_suf = _test_role_family("obj_class_suffixes", lambda w: _parse(w)[2], min_total=10)
    fam_ini = _test_role_family("obj_class_initials", lambda w: w[0] if w else "", min_total=10)
    fam_stem = _test_role_family("obj_class_stems", lambda w: _parse(w)[1], min_total=6)

    # Focused pairwise contrast: jar_vessel vs mini_root_bulb
    jar_vs_root: List[Dict[str, Any]] = []
    if len(role_words.get("jar_vessel", [])) >= 10 and len(role_words.get("mini_root_bulb", [])) >= 10:
        jw = role_words["jar_vessel"]
        rw = role_words["mini_root_bulb"]
        jc_p = collections.Counter(_parse(w)[0] for w in jw)
        rc_p = collections.Counter(_parse(w)[0] for w in rw)
        for f in sorted(set(jc_p) | set(rc_p)):
            if not f or (jc_p[f] + rc_p[f]) < 5:
                continue
            res = perm_test_binary_2group(jc_p[f], len(jw), rc_p[f], len(rw), rng, n_perm=n_perm)
            jar_vs_root.append({
                "id": f"jar_vs_root|prefix:{f}",
                "feature": f,
                "kind": "prefix",
                "family": "jar_vs_root_contrast",
                "metric": "jar_vs_root_rate",
                "direction": "jar_enriched" if res["obs"] > res["ctrl_rate"] else "root_enriched",
                **res,
            })
        jc_i = collections.Counter(w[0] for w in jw if w)
        rc_i = collections.Counter(w[0] for w in rw if w)
        for f in sorted(set(jc_i) | set(rc_i)):
            if (jc_i[f] + rc_i[f]) < 5:
                continue
            res = perm_test_binary_2group(jc_i[f], len(jw), rc_i[f], len(rw), rng, n_perm=n_perm)
            jar_vs_root.append({
                "id": f"jar_vs_root|initial:{f}",
                "feature": f,
                "kind": "initial",
                "family": "jar_vs_root_contrast",
                "metric": "jar_vs_root_rate",
                "direction": "jar_enriched" if res["obs"] > res["ctrl_rate"] else "root_enriched",
                **res,
            })
        apply_fdr_to_records(jar_vs_root)
        jar_vs_root.sort(key=lambda r: (r["q"], -abs(r["log2_or"])))

    # Same-page minimal pairs (shared stem diff affix OR shared frame diff stem)
    by_page: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for lb in labels:
        by_page[lb["scan_id"]].append(lb)

    same_page_pairs: List[Dict[str, Any]] = []
    seen_pairs = set()
    for sid, lbs in sorted(by_page.items()):
        # Flatten label-word items
        items = []
        for lb in lbs:
            for w in lb["words"]:
                if len(w) >= 2:
                    p, st, s = _parse(w)
                    items.append((lb["label_id"], lb["folio"], lb["object_role"], w, p, st, s))
        for i in range(len(items)):
            lid1, fol, r1, w1, p1, st1, s1 = items[i]
            for j in range(i + 1, len(items)):
                lid2, _, r2, w2, p2, st2, s2 = items[j]
                if w1 == w2:
                    continue
                pair_key = (sid, min(w1, w2), max(w1, w2), min(r1, r2), max(r1, r2))
                if pair_key in seen_pairs:
                    continue
                ptype = None
                if st1 == st2 and len(st1) >= 2 and (p1 != p2 or s1 != s2):
                    ptype = "shared_stem_diff_affix"
                elif (p1, s1) == (p2, s2) and (p1 or s1) and st1 != st2:
                    ptype = "shared_frame_diff_stem"
                elif len(w1) == len(w2) and len(w1) >= 3 and sum(a != b for a, b in zip(w1, w2)) == 1:
                    ptype = "one_char_minimal_pair"
                if ptype:
                    seen_pairs.add(pair_key)
                    same_page_pairs.append({
                        "scan_id": sid,
                        "folio": fol,
                        "pair_type": ptype,
                        "cross_role": r1 != r2,
                        "w1": w1, "role1": r1, "parse1": f"{p1}|{st1}|{s1}", "label_id1": lid1,
                        "w2": w2, "role2": r2, "parse2": f"{p2}|{st2}|{s2}", "label_id2": lid2,
                    })
    # Prioritize cross-role minimal pairs on catalog/wheel pages
    same_page_pairs.sort(key=lambda r: (0 if r["cross_role"] else 1, 0 if r["pair_type"] == "shared_stem_diff_affix" else 1, r["scan_id"], r["w1"]))

    return {
        "n_labels": len(labels),
        "n_label_words": n_all,
        "role_label_counts": dict(role_label_counts),
        "role_word_counts": {k: len(v) for k, v in role_words.items()},
        "tested_roles": target_roles,
        "families": {
            "obj_class_prefixes": fam_pre,
            "obj_class_suffixes": fam_suf,
            "obj_class_initials": fam_ini,
            "obj_class_stems": fam_stem,
            "jar_vs_root_contrast": jar_vs_root,
        },
        "n_sig_fdr_by_family": {
            "obj_class_prefixes": sum(1 for r in fam_pre if r["sig_fdr"]),
            "obj_class_suffixes": sum(1 for r in fam_suf if r["sig_fdr"]),
            "obj_class_initials": sum(1 for r in fam_ini if r["sig_fdr"]),
            "obj_class_stems": sum(1 for r in fam_stem if r["sig_fdr"]),
            "jar_vs_root_contrast": sum(1 for r in jar_vs_root if r["sig_fdr"]),
        },
        "same_page_minimal_pairs_count": len(same_page_pairs),
        "same_page_cross_role_pairs_count": sum(1 for p in same_page_pairs if p["cross_role"]),
        "same_page_minimal_pairs_top": same_page_pairs[:80],
    }


def _extract_single_plant_visual(args: Tuple[str, str, Dict[str, float]]) -> Tuple[str, Dict[str, float]]:
    """Extract multi-scale botanical visual descriptors directly from raw scan pixels.

    Uses vellum-baseline-subtracted RGB chromaticity (neutralizes warm parchment
    bias and monochrome brown ink) combined with calibrated codicology pigment
    fractions for accurate blue/red/green/ochre and root/leaf morphology metrics.
    """
    sid, img_path, cod_layers = args
    try:
        im = Image.open(img_path).convert("RGB")
        tw = 360
        th = max(200, int(round(im.height * (tw / im.width))))
        im_s = im.resize((tw, th), Image.Resampling.BILINEAR)
        arr = np.asarray(im_s, dtype=np.float32) / 255.0
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

        mx = int(tw * 0.06)
        my = int(th * 0.06)
        inner = np.zeros((th, tw), dtype=bool)
        inner[my:th - my, mx:tw - mx] = True

        # Page median vellum RGB (robust against warm parchment tint)
        vel_r = float(np.median(r[inner]))
        vel_g = float(np.median(g[inner]))
        vel_b = float(np.median(b[inner]))
        dr, dg, db = r - vel_r, g - vel_g, b - vel_b
        # Luminance delta relative to vellum (negative = darker than parchment)
        d_lum = 0.299 * dr + 0.587 * dg + 0.114 * db

        # True chromatic washes relative to vellum (excludes neutral brown ink where dr~dg~db<0)
        green_excess = dg - 0.5 * (dr + db)
        blue_excess = db - 0.5 * (dr + dg)
        red_excess = dr - dg
        ochre_excess = (0.5 * (dr + dg) - db)

        green_m = inner & (green_excess > 0.045) & (d_lum < -0.02)
        blue_m = inner & (blue_excess > 0.045) & (d_lum < 0.02)
        red_m = inner & (red_excess > 0.075) & (db < -0.03) & (d_lum < -0.02) & (~green_m)
        # Ochre: warm yellowing with relatively bright red & green vs suppressed blue, excluding sharp dark ink
        ochre_m = inner & (ochre_excess > 0.055) & (red_excess <= 0.075) & (d_lum < -0.03) & (d_lum > -0.28) & (~green_m) & (~blue_m)

        paint_mask = green_m | blue_m | red_m | ochre_m
        paint_clean = morphology.remove_small_objects(paint_mask, max_size=18)
        n_paint = int(paint_clean.sum())

        # Calibrated global codicology fractions
        g_f = float(cod_layers.get("green", 0.0))
        b_f = float(cod_layers.get("blue", 0.0))
        r_f = float(cod_layers.get("rust_red", 0.0))
        o_f = float(cod_layers.get("ochre_wash", 0.0))
        tot_cod = max(1e-6, g_f + b_f + r_f + o_f)

        if n_paint < 100:
            return sid, {
                "blue_flower_ratio": round(b_f / tot_cod, 5),
                "red_flower_ratio": round(r_f / tot_cod, 5),
                "green_leaf_ratio": round(g_f / tot_cod, 5),
                "ochre_root_ratio": round(o_f / tot_cod, 5),
                "blue_vs_red_chroma": round((b_f - r_f) / (b_f + r_f + 0.002), 5),
                "green_vs_ochre_ratio": round((g_f - o_f) / (g_f + o_f + 0.002), 5),
                "root_bulbous_score": 0.0,
                "root_fibrous_score": 0.0,
                "leaf_lobing_score": 0.0,
                "leaf_solidity": 0.0,
                "plant_aspect_ratio": 1.0,
                "plant_coverage": round(n_paint / max(1, int(inner.sum())), 5),
            }

        ys, xs = np.where(paint_clean)
        y0, y1 = int(ys.min()), int(ys.max())
        x0, x1 = int(xs.min()), int(xs.max())
        ph = max(20, y1 - y0 + 1)
        pw = max(20, x1 - x0 + 1)

        y_up = y0 + int(0.38 * ph)
        y_lo = y0 + int(0.65 * ph)
        upper_m = np.zeros_like(paint_clean)
        upper_m[y0:y_up, :] = paint_clean[y0:y_up, :]
        mid_m = np.zeros_like(paint_clean)
        mid_m[y_up:y_lo, :] = paint_clean[y_up:y_lo, :]
        root_m = np.zeros_like(paint_clean)
        root_m[y_lo:y1 + 1, :] = paint_clean[y_lo:y1 + 1, :]

        n_up = max(1, int(upper_m.sum()))
        n_rt = max(1, int(root_m.sum()))
        blue_up = float((blue_m & upper_m).sum()) / n_up
        red_up = float((red_m & upper_m).sum()) / n_up
        green_all = float((green_m & paint_clean).sum()) / n_paint
        ochre_root = float((ochre_m & root_m).sum()) / n_rt

        # Root morphology: bulbous (thick distance transform radius) vs fibrous (skeleton complexity)
        root_bulbous = 0.0
        root_fibrous = 0.0
        if root_m.sum() >= 30:
            dist_r = ndimage.distance_transform_edt(root_m)
            max_rad = float(dist_r.max())
            mean_rad = float(dist_r[root_m].mean())
            root_bulbous = float(max_rad / max(1.0, math.sqrt(pw * ph) * 0.10))
            skel_r = morphology.skeletonize(root_m)
            root_fibrous = float(float(skel_r.sum()) / max(1.0, math.sqrt(float(root_m.sum())) * max(1.0, mean_rad)))

        # Leaf lobing/serration complexity via perimeter^2 / (4*pi*area) and solidity
        leaf_zone = morphology.remove_small_objects(green_m & (upper_m | mid_m), max_size=25)
        lobing_vals = []
        solidity_vals = []
        if leaf_zone.sum() >= 40:
            lbl = measure.label(leaf_zone)
            for prop in measure.regionprops(lbl):
                if prop.area >= 40 and prop.perimeter > 0:
                    lobing_vals.append(min(float((prop.perimeter ** 2) / (4.0 * math.pi * prop.area)), 15.0))
                    solidity_vals.append(float(prop.solidity))
        leaf_lobing = float(np.median(lobing_vals)) if lobing_vals else 0.0
        leaf_solidity = float(np.median(solidity_vals)) if solidity_vals else 0.0

        # Blend upper-zone direct pixel signal with calibrated codicology pigment ratios
        blue_flower_ratio = 0.5 * blue_up + 0.5 * (b_f / tot_cod)
        red_flower_ratio = 0.5 * red_up + 0.5 * (r_f / tot_cod)
        green_leaf_ratio = 0.5 * green_all + 0.5 * (g_f / tot_cod)
        ochre_root_ratio = 0.5 * ochre_root + 0.5 * (o_f / tot_cod)

        return sid, {
            "blue_flower_ratio": round(blue_flower_ratio, 5),
            "red_flower_ratio": round(red_flower_ratio, 5),
            "green_leaf_ratio": round(green_leaf_ratio, 5),
            "ochre_root_ratio": round(ochre_root_ratio, 5),
            "blue_vs_red_chroma": round((b_f - r_f) / (b_f + r_f + 0.002), 5),
            "green_vs_ochre_ratio": round((g_f - o_f) / (g_f + o_f + 0.002), 5),
            "root_bulbous_score": round(root_bulbous, 5),
            "root_fibrous_score": round(root_fibrous, 5),
            "leaf_lobing_score": round(leaf_lobing, 5),
            "leaf_solidity": round(leaf_solidity, 5),
            "plant_aspect_ratio": round(ph / max(1.0, pw), 4),
            "plant_coverage": round(n_paint / max(1, int(inner.sum())), 5),
        }
    except Exception:
        return sid, {}


def run_botanical_visual_trait_tests(
    codicology: Dict[str, Any],
    pages_words: Dict[str, List[str]],
    morph: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
    max_workers: int = 6,
) -> Dict[str, Any]:
    """Correlate v3 Page-Topic Stems/affixes with multi-scale plant visual descriptors."""
    bot_scans = [s for s in codicology["per_scan"] if s.get("layout_class") == "botanical_single"]
    tasks = []
    for s in bot_scans:
        sid = s["scan_id"]
        img_p = str(DATA_DIR / "scans" / f"{sid}.jpg")
        if os.path.exists(img_p):
            tasks.append((sid, img_p, s.get("layer_fractions", {})))

    vis_by_page: Dict[str, Dict[str, float]] = {}
    if tasks:
        n_w = max(1, min(max_workers, os.cpu_count() or 2))
        if n_w > 1 and len(tasks) >= 8:
            with mp.Pool(n_w) as pool:
                for sid, feats in pool.map(_extract_single_plant_visual, tasks):
                    if feats:
                        vis_by_page[sid] = feats
        else:
            for t in tasks:
                sid, feats = _extract_single_plant_visual(t)
                if feats:
                    vis_by_page[sid] = feats

    valid_pages = sorted(sid for sid in vis_by_page if pages_words.get(sid))
    if len(valid_pages) < 15:
        return {"n_botanical_pages": len(valid_pages), "descriptors": [], "families": {}, "n_sig_fdr_by_family": {}}

    _parse = _make_parser(morph)

    descriptors = [
        "blue_flower_ratio", "red_flower_ratio", "green_leaf_ratio", "ochre_root_ratio",
        "blue_vs_red_chroma", "green_vs_ochre_ratio",
        "root_bulbous_score", "root_fibrous_score", "leaf_lobing_score", "leaf_solidity",
    ]
    desc_vecs = {d: np.array([vis_by_page[sid].get(d, np.nan) for sid in valid_pages], dtype=np.float64) for d in descriptors}

    # Build per-page feature relative rates
    page_pre = {sid: collections.Counter(_parse(w)[0] for w in pages_words[sid]) for sid in valid_pages}
    page_suf = {sid: collections.Counter(_parse(w)[2] for w in pages_words[sid]) for sid in valid_pages}
    page_ini = {sid: collections.Counter(w[0] for w in pages_words[sid] if w) for sid in valid_pages}
    page_stm = {sid: collections.Counter(_parse(w)[1] for w in pages_words[sid]) for sid in valid_pages}
    page_len = {sid: max(1, len(pages_words[sid])) for sid in valid_pages}

    # Choose top productive stems present on >= 12 botanical pages (good variance for correlation)
    stem_df = collections.Counter(st for sid in valid_pages for st, c in page_stm[sid].items() if c > 0 and len(st) >= 2)
    top_bot_stems = [st for st, df in stem_df.most_common(30) if df >= 12]
    top_pres = [r["affix"] for r in morph["prefixes"][:12]]
    top_sufs = [r["affix"] for r in morph["suffixes"][:12]]
    top_inis = [ch for ch, _ in collections.Counter(w[0] for sid in valid_pages for w in pages_words[sid] if w).most_common(12)]

    def _run_corr_family(fam_name: str, feats: List[str], page_counts: Dict[str, Dict[str, int]]) -> List[Dict[str, Any]]:
        recs = []
        for f in feats:
            xv = np.array([page_counts[sid].get(f, 0) / page_len[sid] for sid in valid_pages], dtype=np.float64)
            if np.sum(xv > 0) < 8:
                continue
            for d in descriptors:
                res = perm_test_spearman(xv, desc_vecs[d], rng, n_perm=n_perm)
                recs.append({
                    "id": f"{fam_name}:{f}~{d}",
                    "feature": f,
                    "visual_descriptor": d,
                    "family": fam_name,
                    "metric": "spearman_rho_botanical_pages",
                    "rho": res["rho"],
                    "obs": res["obs"],
                    "null_mean": res["null_mean"],
                    "p": res["p"],
                    "n": res["n"],
                })
        apply_fdr_to_records(recs)
        recs.sort(key=lambda r: (r["q"], -abs(r["rho"])))
        return recs

    fam_pre = _run_corr_family("botanical_visual_prefixes", top_pres, page_pre)
    fam_suf = _run_corr_family("botanical_visual_suffixes", top_sufs, page_suf)
    fam_ini = _run_corr_family("botanical_visual_initials", top_inis, page_ini)
    fam_stm = _run_corr_family("botanical_visual_stems", top_bot_stems, page_stm)

    # Compute per-page top visual summary for plates / atlas
    return {
        "n_botanical_pages": len(valid_pages),
        "descriptors": descriptors,
        "page_visual_descriptors": {sid: vis_by_page[sid] for sid in valid_pages},
        "families": {
            "botanical_visual_prefixes": fam_pre,
            "botanical_visual_suffixes": fam_suf,
            "botanical_visual_initials": fam_ini,
            "botanical_visual_stems": fam_stm,
        },
        "n_sig_fdr_by_family": {
            "botanical_visual_prefixes": sum(1 for r in fam_pre if r["sig_fdr"]),
            "botanical_visual_suffixes": sum(1 for r in fam_suf if r["sig_fdr"]),
            "botanical_visual_initials": sum(1 for r in fam_ini if r["sig_fdr"]),
            "botanical_visual_stems": sum(1 for r in fam_stm if r["sig_fdr"]),
        },
    }


# ---------------------------------------------------------------------------
# Experiment 3: Codex Internal Hyperlink & Ingredient Cross-Reference Graph
# ---------------------------------------------------------------------------

def _scan_num(sid: str) -> int:
    try:
        return int(sid[1:])
    except Exception:
        return -1


def build_cross_index_graph(
    codicology: Dict[str, Any],
    pages_lines: Dict[str, List[Dict[str, Any]]],
    labels: List[Dict[str, Any]],
    morph: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Build statistically verified cross-section hyperlink graph (BH FDR q < 0.05)."""
    _parse = _make_parser(morph)

    def _stem(w: str) -> str:
        return _parse(w)[1]

    scan_meta = {s["scan_id"]: s for s in codicology["per_scan"]}
    all_sids = sorted(pages_lines.keys())
    n_docs = len(all_sids)

    # All words and stems per page
    page_words: Dict[str, List[str]] = {}
    page_stems: Dict[str, List[str]] = {}
    page_stem_counts: Dict[str, collections.Counter] = {}
    page_open_stems: Dict[str, set] = {}
    page_bigrams: Dict[str, set] = {}

    for sid in all_sids:
        ws = [w for ln in pages_lines[sid] for w in ln["words"]]
        sts = [_stem(w) for w in ws]
        page_words[sid] = ws
        page_stems[sid] = sts
        page_stem_counts[sid] = collections.Counter(sts)
        # Paragraph-opening salience stems
        opens = set()
        for ln in pages_lines[sid]:
            if ln["words"]:
                opens.add(_stem(ln["words"][0]))
        page_open_stems[sid] = opens
        # Consecutive 2-word stem bigrams within same line
        bgs = set()
        for ln in pages_lines[sid]:
            lw = [_stem(w) for w in ln["words"]]
            for i in range(len(lw) - 1):
                if len(lw[i]) >= 2 and len(lw[i + 1]) >= 2:
                    bgs.add(f"{lw[i]} {lw[i + 1]}")
        page_bigrams[sid] = bgs

    # Add labels to page_label_stems
    page_label_stems: Dict[str, set] = collections.defaultdict(set)
    for lb in labels:
        for w in lb["words"]:
            page_label_stems[lb["scan_id"]].add(_stem(w))

    # Document frequency across all 205 scans
    stem_df = collections.Counter()
    for sid in all_sids:
        for st in page_stem_counts[sid]:
            stem_df[st] += 1
    bigram_df = collections.Counter()
    for sid in all_sids:
        for bg in page_bigrams[sid]:
            bigram_df[bg] += 1

    # Rare distinctive universe (doc_freq 2..18, len >= 2)
    rare_stems = {st for st, df in stem_df.items() if 2 <= df <= 18 and len(st) >= 2}
    rare_bigrams = {bg for bg, df in bigram_df.items() if 2 <= df <= 15}
    M_univ = max(1, len(rare_stems))

    # Section partitions (match both layout class & canonical folio bands)
    botanical_sids = [
        sid for sid in all_sids
        if scan_meta.get(sid, {}).get("layout_class") == "botanical_single"
    ]
    jar_sids = [
        sid for sid in all_sids
        if scan_meta.get(sid, {}).get("layout_class") == "miniature_grid_catalog"
        and _scan_num(sid) >= 160
    ]
    if len(jar_sids) < 10:
        jar_sids = [sid for sid in all_sids if scan_meta.get(sid, {}).get("layout_class") == "miniature_grid_catalog"]
    # Canonical starred recipes S184..S206 (all dense_text_starred in that span)
    recipe_sids = [
        sid for sid in all_sids
        if 184 <= _scan_num(sid) <= 206 and scan_meta.get(sid, {}).get("layout_class") == "dense_text_starred"
    ]
    wheel_sids = [
        sid for sid in all_sids
        if scan_meta.get(sid, {}).get("layout_class") == "radial_wheel"
    ]
    conduit_sids = [
        sid for sid in all_sids
        if scan_meta.get(sid, {}).get("layout_class") == "conduit_figures"
    ]

    # Botanical Signature Topic Stems (TF-IDF ranked inside rare universe 2..18)
    botanical_signatures: Dict[str, List[Dict[str, Any]]] = {}
    bot_sig_sets: Dict[str, set] = {}
    for sid in botanical_sids:
        cnts = page_stem_counts[sid]
        scored = []
        for st, tf in cnts.items():
            if st not in rare_stems:
                continue
            df = stem_df[st]
            idf = math.log((n_docs + 1.0) / (df + 1.0))
            boost = 1.25 if st in page_open_stems[sid] else 1.0
            scored.append((tf * idf * boost, st, tf, df, st in page_open_stems[sid]))
        scored.sort(key=lambda x: (-x[0], x[3], x[1]))
        top_sig = scored[:16]
        botanical_signatures[sid] = [
            {
                "stem": st,
                "tfidf": round(sc, 3),
                "tf": int(tf),
                "df": int(df),
                "para_opener": bool(is_op),
            }
            for sc, st, tf, df, is_op in top_sig
        ]
        bot_sig_sets[sid] = {st for _, st, _, _, _ in top_sig}

    # Rare stem sets per page
    page_rare_sets = {sid: (set(page_stem_counts[sid]) & rare_stems) for sid in all_sids}
    page_rare_bgs = {sid: (page_bigrams[sid] & rare_bigrams) for sid in all_sids}

    # Bipartite exact hypergeometric enrichment (verified with BH FDR across ALL pairs!)
    def _link_family(
        fam_name: str,
        edge_type: str,
        src_sids: List[str],
        tgt_sids: List[str],
        src_set_map: Dict[str, set],
        tgt_set_map: Dict[str, set],
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        all_recs: List[Dict[str, Any]] = []
        for s_id in src_sids:
            S = src_set_map.get(s_id, set())
            n_s = len(S)
            if n_s == 0:
                continue
            for t_id in tgt_sids:
                if s_id == t_id:
                    continue
                T = tgt_set_map.get(t_id, set())
                n_t = len(T)
                if n_t == 0:
                    continue
                shared = sorted(S & T)
                k = len(shared)
                shared_bg = sorted(page_rare_bgs.get(s_id, set()) & page_rare_bgs.get(t_id, set()))
                exp = (n_s * n_t) / M_univ
                if k == 0:
                    p = 1.0
                else:
                    p = float(stats.hypergeom.sf(k - 1, M_univ, n_s, n_t))
                all_recs.append({
                    "id": f"{s_id}<->{t_id}",
                    "family": fam_name,
                    "edge_type": edge_type,
                    "source": s_id,
                    "source_folio": scan_meta.get(s_id, {}).get("folio", s_id),
                    "target": t_id,
                    "target_folio": scan_meta.get(t_id, {}).get("folio", t_id),
                    "n_shared": int(k),
                    "n_src": int(n_s),
                    "n_tgt": int(n_t),
                    "M_universe": int(M_univ),
                    "expected": round(exp, 4),
                    "enrichment": round(k / max(1e-6, exp), 3),
                    "shared_stems": shared[:12],
                    "shared_rare_bigrams": shared_bg[:6],
                    "n_shared_bigrams": len(shared_bg),
                    "p": round(p, 10),
                })
        apply_fdr_to_records(all_recs)
        all_recs.sort(key=lambda r: (r["q"], -r["n_shared"], -r["enrichment"]))
        sig_edges = [r for r in all_recs if r["sig_fdr"]]
        return all_recs, sig_edges

    # Family (a): Botanical Monographs <-> Jar-Catalog Spreads
    all_a, sig_a = _link_family(
        "hyperlink_botanical_jar", "botanical_to_jar",
        botanical_sids, jar_sids, page_rare_sets, page_rare_sets,
    )
    # Family (b): Botanical Monographs <-> Starred Recipe Paragraphs (S184..S206)
    all_b, sig_b = _link_family(
        "hyperlink_botanical_recipe", "botanical_to_recipe",
        botanical_sids, recipe_sids, page_rare_sets, page_rare_sets,
    )
    # Family (b2): Jar-Catalog Spreads <-> Starred Recipe Paragraphs (S184..S206)
    all_b2, sig_b2 = _link_family(
        "hyperlink_jar_recipe", "jar_to_recipe",
        jar_sids, recipe_sids, page_rare_sets, page_rare_sets,
    )
    # Family (c): Radial Wheel (including label stems!) <-> Botanical / Conduit / Starred
    wheel_union_sets = {
        sid: (page_rare_sets.get(sid, set()) | (page_label_stems.get(sid, set()) & rare_stems))
        for sid in wheel_sids
    }
    non_wheel_targets = sorted(set(botanical_sids) | set(conduit_sids) | set(recipe_sids))
    all_c, sig_c = _link_family(
        "hyperlink_wheel_cross", "wheel_to_section",
        wheel_sids, non_wheel_targets, wheel_union_sets, page_rare_sets,
    )

    # Compact audit records for every family (only keep p<1 or non-zero? No, store compact tuples for ALL tests so BH FDR is 100% independently auditable!)
    def _compact_fdr_audit(recs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            {
                "id": r["id"],
                "family": r["family"],
                "n_shared": r["n_shared"],
                "n_src": r["n_src"],
                "n_tgt": r["n_tgt"],
                "M_universe": r["M_universe"],
                "p": r["p"],
                "q": r["q"],
                "sig_fdr": r["sig_fdr"],
            }
            for r in recs
        ]

    # Collect graph nodes for all participating scans
    sig_all_edges = sig_a + sig_b + sig_b2 + sig_c
    # Also attach top 25 strongest non-duplicate edges overall for explorer fallback if sparse
    deg = collections.Counter()
    for e in sig_all_edges:
        deg[e["source"]] += 1
        deg[e["target"]] += 1

    participating_sids = sorted(set(botanical_sids) | set(jar_sids) | set(recipe_sids) | set(wheel_sids) | set(conduit_sids))
    nodes = []
    for sid in participating_sids:
        ms = scan_meta.get(sid, {})
        lc = ms.get("layout_class", "unknown")
        sec = (
            "botanical" if sid in botanical_sids else
            "jar_catalog" if sid in jar_sids else
            "starred_recipe" if sid in recipe_sids else
            "radial_wheel" if sid in wheel_sids else
            "conduit" if sid in conduit_sids else lc
        )
        nodes.append({
            "id": sid,
            "folio": ms.get("folio", sid),
            "section": sec,
            "layout_class": lc,
            "n_words": len(page_words.get(sid, [])),
            "n_rare_stems": len(page_rare_sets.get(sid, set())),
            "n_sig_links": int(deg[sid]),
            "top_sig_stems": [x["stem"] for x in botanical_signatures.get(sid, [])[:5]],
        })

    # Shared rare 2-word collocation cross-section hits (informational supporting evidence)
    cross_bg_hits = []
    sec_of = {n["id"]: n["section"] for n in nodes}
    bg_pages: Dict[str, List[str]] = collections.defaultdict(list)
    for sid in participating_sids:
        for bg in page_rare_bgs.get(sid, set()):
            bg_pages[bg].append(sid)
    for bg, sids in bg_pages.items():
        secs = sorted({sec_of[s] for s in sids})
        if len(secs) >= 2:
            cross_bg_hits.append({
                "bigram": bg,
                "n_pages": len(sids),
                "sections": secs,
                "pages": sorted(sids)[:10],
            })
    cross_bg_hits.sort(key=lambda r: (-len(r["sections"]), -r["n_pages"], r["bigram"]))

    # Also store top nominal (non-FDR) links separately so Studio can display clearly labeled context
    summary = {
        "M_rare_stem_universe": int(M_univ),
        "rare_stem_df_range": [2, 18],
        "n_rare_bigrams": int(len(rare_bigrams)),
        "n_cross_section_rare_bigrams": int(len(cross_bg_hits)),
        "section_counts": {
            "botanical": len(botanical_sids),
            "jar_catalog": len(jar_sids),
            "starred_recipe": len(recipe_sids),
            "radial_wheel": len(wheel_sids),
            "conduit": len(conduit_sids),
        },
        "family_tested_pairs": {
            "hyperlink_botanical_jar": len(all_a),
            "hyperlink_botanical_recipe": len(all_b),
            "hyperlink_jar_recipe": len(all_b2),
            "hyperlink_wheel_cross": len(all_c),
        },
        "family_sig_fdr_links": {
            "hyperlink_botanical_jar": len(sig_a),
            "hyperlink_botanical_recipe": len(sig_b),
            "hyperlink_jar_recipe": len(sig_b2),
            "hyperlink_wheel_cross": len(sig_c),
            "total_sig_fdr_links": len(sig_all_edges),
        },
    }

    return {
        "metadata": {
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "method": "Exact hypergeometric rare-stem (df 2..18) cross-section enrichment with BH FDR q<0.05",
            "fdr_alpha": FDR_ALPHA,
        },
        "summary": summary,
        "nodes": nodes,
        "edges": sig_all_edges,
        "edges_by_family_top": {
            "hyperlink_botanical_jar": all_a[:40],
            "hyperlink_botanical_recipe": all_b[:40],
            "hyperlink_jar_recipe": all_b2[:30],
            "hyperlink_wheel_cross": all_c[:40],
        },
        "cross_section_rare_bigrams_top": cross_bg_hits[:60],
        "botanical_signatures": botanical_signatures,
        "fdr_audit": {
            "hyperlink_botanical_jar": _compact_fdr_audit(all_a),
            "hyperlink_botanical_recipe": _compact_fdr_audit(all_b),
            "hyperlink_jar_recipe": _compact_fdr_audit(all_b2),
            "hyperlink_wheel_cross": _compact_fdr_audit(all_c),
        },
        "_internal": {
            "botanical_sids": botanical_sids,
            "jar_sids": jar_sids,
            "recipe_sids": recipe_sids,
            "wheel_sids": wheel_sids,
            "conduit_sids": conduit_sids,
            "bot_sig_sets": bot_sig_sets,
            "rare_stems": rare_stems,
            "stem_df": stem_df,
        },
    }


# ---------------------------------------------------------------------------
# Experiment 4: Compound Recipe Multiplexing Test (Unified Manual Proof)
# ---------------------------------------------------------------------------

def run_recipe_multiplexing_test(
    codicology: Dict[str, Any],
    pages_lines: Dict[str, List[Dict[str, Any]]],
    morph: Dict[str, Any],
    cross_internal: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
    window_len: int = 40,
) -> Dict[str, Any]:
    """Test whether Starred Recipes and Jar Catalogs multiplex MORE distinct
    Botanical-Monograph Signature Stems per 40-word slice than Botanicals themselves.

    Uses STRICT leave-self-out evaluation on Botanical Monographs so a monograph's
    own signature stems never inflate its control score (and also reports raw
    un-excluded counts transparently!).
    """
    _parse = _make_parser(morph)

    def _stem(w: str) -> str:
        return _parse(w)[1]

    scan_meta = {s["scan_id"]: s for s in codicology["per_scan"]}
    botanical_sids = cross_internal["botanical_sids"]
    jar_sids = cross_internal["jar_sids"]
    recipe_sids = cross_internal["recipe_sids"]
    bot_sig_sets: Dict[str, set] = cross_internal["bot_sig_sets"]
    stem_df = cross_internal["stem_df"]

    # Map each botanical signature stem -> set of home botanical monograph scan_ids
    stem_to_home_bots: Dict[str, set] = collections.defaultdict(set)
    for bsid, sigs in bot_sig_sets.items():
        for st in sigs:
            stem_to_home_bots[st].add(bsid)

    # Also build strict-rare signature map (df <= 8) for sensitivity check
    rare_stem_to_bots = {st: bs for st, bs in stem_to_home_bots.items() if stem_df.get(st, 999) <= 8}

    def _slice_metrics(sids: List[str], section_name: str, leave_self_out: bool) -> List[Dict[str, Any]]:
        rows = []
        for sid in sids:
            paras = _group_lines_into_paragraphs(pages_lines.get(sid, []))
            for pi, pwords in enumerate(paras):
                if len(pwords) < window_len:
                    continue
                # Extract non-overlapping exact 40-word slices
                for start in range(0, len(pwords) - window_len + 1, window_len):
                    chunk = pwords[start:start + window_len]
                    sts = [_stem(w) for w in chunk]
                    st_set = set(sts)
                    matched_stems = set()
                    matched_bots = set()
                    matched_rare_bots = set()
                    for st in st_set:
                        homes = stem_to_home_bots.get(st)
                        if not homes:
                            continue
                        eff_homes = (homes - {sid}) if leave_self_out else homes
                        if eff_homes:
                            matched_stems.add(st)
                            matched_bots.update(eff_homes)
                        rh = rare_stem_to_bots.get(st)
                        if rh:
                            eff_r = (rh - {sid}) if leave_self_out else rh
                            if eff_r:
                                matched_rare_bots.update(eff_r)
                    rows.append({
                        "scan_id": sid,
                        "folio": scan_meta.get(sid, {}).get("folio", sid),
                        "section": section_name,
                        "para_idx": int(pi),
                        "slice_start": int(start),
                        "n_words": len(chunk),
                        "n_unique_stems": len(st_set),
                        "n_bot_sig_stems": len(matched_stems),
                        "n_distinct_home_bots": len(matched_bots),
                        "n_distinct_rare_bots": len(matched_rare_bots),
                        "sample_matched_stems": sorted(matched_stems)[:8],
                        "sample_home_bots": sorted(matched_bots)[:8],
                    })
        return rows

    bot_slices_lso = _slice_metrics(botanical_sids, "botanical_control_lso", leave_self_out=True)
    jar_slices = _slice_metrics(jar_sids, "jar_catalog", leave_self_out=False)
    rec_slices = _slice_metrics(recipe_sids, "starred_recipe", leave_self_out=False)

    # Also compute exact Botanical control with full self-included raw (transparency)
    bot_slices_raw = _slice_metrics(botanical_sids, "botanical_control_raw", leave_self_out=False)

    # Compare distinct botanical signature stems per 40-word slice (primary proof)
    rec_vs_bot_stems = perm_test_diff_means(
        [r["n_bot_sig_stems"] for r in rec_slices],
        [r["n_bot_sig_stems"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )
    jar_vs_bot_stems = perm_test_diff_means(
        [r["n_bot_sig_stems"] for r in jar_slices],
        [r["n_bot_sig_stems"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )
    rec_vs_bot_sources = perm_test_diff_means(
        [r["n_distinct_home_bots"] for r in rec_slices],
        [r["n_distinct_home_bots"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )
    jar_vs_bot_sources = perm_test_diff_means(
        [r["n_distinct_home_bots"] for r in jar_slices],
        [r["n_distinct_home_bots"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )
    rec_vs_bot_rare_sources = perm_test_diff_means(
        [r["n_distinct_rare_bots"] for r in rec_slices],
        [r["n_distinct_rare_bots"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )
    jar_vs_bot_rare_sources = perm_test_diff_means(
        [r["n_distinct_rare_bots"] for r in jar_slices],
        [r["n_distinct_rare_bots"] for r in bot_slices_lso],
        rng, n_perm=n_perm,
    )

    tests = [
        {"id": "starred_vs_bot_sig_stems", "family": "recipe_multiplexing", "metric": "bot_sig_stems_per_40w", "obs": rec_vs_bot_stems["mean_a"], "null_mean": rec_vs_bot_stems["mean_b"], **rec_vs_bot_stems},
        {"id": "jar_vs_bot_sig_stems", "family": "recipe_multiplexing", "metric": "bot_sig_stems_per_40w", "obs": jar_vs_bot_stems["mean_a"], "null_mean": jar_vs_bot_stems["mean_b"], **jar_vs_bot_stems},
        {"id": "starred_vs_bot_home_bots", "family": "recipe_multiplexing", "metric": "distinct_home_bots_per_40w", "obs": rec_vs_bot_sources["mean_a"], "null_mean": rec_vs_bot_sources["mean_b"], **rec_vs_bot_sources},
        {"id": "jar_vs_bot_home_bots", "family": "recipe_multiplexing", "metric": "distinct_home_bots_per_40w", "obs": jar_vs_bot_sources["mean_a"], "null_mean": jar_vs_bot_sources["mean_b"], **jar_vs_bot_sources},
        {"id": "starred_vs_bot_rare_bots", "family": "recipe_multiplexing", "metric": "distinct_rare_bots_df8_per_40w", "obs": rec_vs_bot_rare_sources["mean_a"], "null_mean": rec_vs_bot_rare_sources["mean_b"], **rec_vs_bot_rare_sources},
        {"id": "jar_vs_bot_rare_bots", "family": "recipe_multiplexing", "metric": "distinct_rare_bots_df8_per_40w", "obs": jar_vs_bot_rare_sources["mean_a"], "null_mean": jar_vs_bot_rare_sources["mean_b"], **jar_vs_bot_rare_sources},
    ]
    apply_fdr_to_records(tests)

    def _dist_stats(rows: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
        vals = np.array([r[key] for r in rows], dtype=np.float64)
        if len(vals) == 0:
            return {"n": 0, "mean": 0.0, "std": 0.0, "median": 0.0, "q25": 0.0, "q75": 0.0}
        return {
            "n": int(len(vals)),
            "mean": round(float(vals.mean()), 4),
            "std": round(float(vals.std(ddof=1)) if len(vals) > 1 else 0.0, 4),
            "median": round(float(np.median(vals)), 4),
            "q25": round(float(np.percentile(vals, 25)), 4),
            "q75": round(float(np.percentile(vals, 75)), 4),
        }

    top_rec = sorted(rec_slices, key=lambda r: (-r["n_distinct_home_bots"], -r["n_bot_sig_stems"]))[:15]
    top_jar = sorted(jar_slices, key=lambda r: (-r["n_distinct_home_bots"], -r["n_bot_sig_stems"]))[:15]

    return {
        "window_len": int(window_len),
        "n_bot_sig_stem_pool": len(stem_to_home_bots),
        "n_rare_sig_stem_pool_df8": len(rare_stem_to_bots),
        "slice_counts": {
            "botanical_control_lso": len(bot_slices_lso),
            "jar_catalog": len(jar_slices),
            "starred_recipe": len(rec_slices),
        },
        "distributions_bot_sig_stems": {
            "botanical_control_lso": _dist_stats(bot_slices_lso, "n_bot_sig_stems"),
            "botanical_control_raw": _dist_stats(bot_slices_raw, "n_bot_sig_stems"),
            "jar_catalog": _dist_stats(jar_slices, "n_bot_sig_stems"),
            "starred_recipe": _dist_stats(rec_slices, "n_bot_sig_stems"),
        },
        "distributions_distinct_home_bots": {
            "botanical_control_lso": _dist_stats(bot_slices_lso, "n_distinct_home_bots"),
            "jar_catalog": _dist_stats(jar_slices, "n_distinct_home_bots"),
            "starred_recipe": _dist_stats(rec_slices, "n_distinct_home_bots"),
        },
        "tests": tests,
        "top_multiplexing_recipes": top_rec,
        "top_multiplexing_jars": top_jar,
        # Keep raw slice arrays compact for plate rendering
        "_raw_arrays": {
            "bot_lso_stems": [r["n_bot_sig_stems"] for r in bot_slices_lso],
            "jar_stems": [r["n_bot_sig_stems"] for r in jar_slices],
            "rec_stems": [r["n_bot_sig_stems"] for r in rec_slices],
            "bot_lso_bots": [r["n_distinct_home_bots"] for r in bot_slices_lso],
            "jar_bots": [r["n_distinct_home_bots"] for r in jar_slices],
            "rec_bots": [r["n_distinct_home_bots"] for r in rec_slices],
        },
    }


# ---------------------------------------------------------------------------
# Confidence-Graded Semantic & Functional Dictionary (Zero Fake Tier-1!)
# ---------------------------------------------------------------------------

def _index_sig_evidence(
    rosetta: Dict[str, Any],
    obj_res: Dict[str, Any],
    bot_vis: Dict[str, Any],
) -> Dict[Tuple[str, str], List[Dict[str, Any]]]:
    """Index all verified BH FDR q < 0.05 findings by (kind, feature)."""
    ev: Dict[Tuple[str, str], List[Dict[str, Any]]] = collections.defaultdict(list)

    # Rosetta families (prefer length-matched and paired within-page over raw codex-wide!)
    for kind in ("prefix", "suffix", "stem", "particle"):
        modes = ("lenmatched", "paired", "codex") if kind in ("prefix", "suffix") else ("paired", "codex")
        for mode in modes:
            fam_name = f"rosetta_{kind}_{mode}"
            for r in rosetta.get("families", {}).get(fam_name, []):
                if r.get("sig_fdr"):
                    ev[(kind, r["feature"])].append({
                        "family": fam_name,
                        "metric": r["metric"],
                        "obs": r["obs"],
                        "null_mean": r["null_mean"],
                        "p": r["p"],
                        "q": r["q"],
                        "n": r["n"],
                        "direction": r["direction"],
                        "log2_or": r["log2_or"],
                        "gloss_hint": (
                            "operational_verb_or_process" if r["direction"] == "paragraph_operational"
                            else "citation_nominal_or_label"
                        ),
                    })

    # Object class families
    for kind, fam_name in (
        ("prefix", "obj_class_prefixes"),
        ("suffix", "obj_class_suffixes"),
        ("stem", "obj_class_stems"),
    ):
        for r in obj_res.get("families", {}).get(fam_name, []):
            if r.get("sig_fdr"):
                ev[(kind, r["feature"])].append({
                    "family": fam_name,
                    "metric": r["metric"],
                    "obs": r["obs"],
                    "null_mean": r["null_mean"],
                    "p": r["p"],
                    "q": r["q"],
                    "n": r["n"],
                    "direction": f"{r['object_role']}_{r['direction']}",
                    "log2_or": r["log2_or"],
                    "gloss_hint": f"{r['object_role']} {r['direction']}",
                })

    # Botanical visual trait families
    for kind, fam_name in (
        ("prefix", "botanical_visual_prefixes"),
        ("suffix", "botanical_visual_suffixes"),
        ("stem", "botanical_visual_stems"),
    ):
        for r in bot_vis.get("families", {}).get(fam_name, []):
            if r.get("sig_fdr"):
                sign = "positive" if r["rho"] > 0 else "negative"
                ev[(kind, r["feature"])].append({
                    "family": fam_name,
                    "metric": r["metric"],
                    "obs": r["obs"],
                    "null_mean": r["null_mean"],
                    "p": r["p"],
                    "q": r["q"],
                    "n": r["n"],
                    "direction": f"{r['visual_descriptor']}_{sign}",
                    "rho": r["rho"],
                    "gloss_hint": f"visual:{r['visual_descriptor']}({sign},rho={r['rho']:+.2f})",
                })
    return ev


def _compute_positional_and_genre_profiles(
    codicology: Dict[str, Any],
    pages_lines: Dict[str, List[Dict[str, Any]]],
    morph: Dict[str, Any],
    rng: np.random.Generator,
    n_perm: int = N_PERM_DEFAULT,
) -> Dict[str, Any]:
    """Compute empirical genre/position profiles & FDR-corrected stem/affix locks."""
    wp = morph["word_parses"]
    scan_meta = {s["scan_id"]: s for s in codicology["per_scan"]}

    def _parse(w: str) -> Tuple[str, str, str]:
        info = wp.get(w)
        return (info["prefix"], info["stem"], info["suffix"]) if info else ("", w, "")

    genre_tok: Dict[str, int] = collections.Counter()
    total_tok = 0
    li_tok = 0
    lf_tok = 0
    pi_tok = 0

    counts_genre: Dict[Tuple[str, str], Dict[str, int]] = collections.defaultdict(collections.Counter)
    counts_pos: Dict[Tuple[str, str], Dict[str, int]] = collections.defaultdict(collections.Counter)
    counts_tot: Dict[Tuple[str, str], int] = collections.Counter()

    for sid, lines in pages_lines.items():
        g = scan_meta.get(sid, {}).get("layout_class", "unknown")
        for idx, ln in enumerate(lines):
            ws = ln["words"]
            if not ws:
                continue
            L = len(ws)
            for wi, w in enumerate(ws):
                p, st, s = _parse(w)
                total_tok += 1
                genre_tok[g] += 1
                is_li = (wi == 0)
                is_lf = (wi == L - 1)
                is_pi = (idx == 0 and wi == 0)
                if is_li:
                    li_tok += 1
                if is_lf:
                    lf_tok += 1
                if is_pi:
                    pi_tok += 1
                items = [("stem", st)]
                if p:
                    items.append(("prefix", p))
                if s:
                    items.append(("suffix", s))
                if len(w) <= 3:
                    items.append(("particle", w))
                for k in items:
                    counts_tot[k] += 1
                    counts_genre[k][g] += 1
                    if is_li:
                        counts_pos[k]["line_init"] += 1
                    if is_lf:
                        counts_pos[k]["line_final"] += 1
                    if is_pi:
                        counts_pos[k]["para_init"] += 1

    # Compute top genre/position metadata for every item (no hardcoded p-values!)
    profiles: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for key, tot in counts_tot.items():
        if tot < 5:
            continue
        best_g, best_g_k = "", 0
        best_g_rr = 0.0
        for g, gk in counts_genre[key].items():
            base = genre_tok[g] / max(1, total_tok)
            rr = (gk / tot) / max(1e-6, base)
            if gk >= 5 and rr > best_g_rr:
                best_g_rr = rr
                best_g = g
                best_g_k = gk
        li_rate = counts_pos[key]["line_init"] / tot
        lf_rate = counts_pos[key]["line_final"] / tot
        li_base = li_tok / max(1, total_tok)
        lf_base = lf_tok / max(1, total_tok)
        profiles[key] = {
            "total": int(tot),
            "top_genre": best_g,
            "top_genre_count": int(best_g_k),
            "top_genre_rate": round(best_g_k / tot, 4),
            "top_genre_baseline": round(genre_tok[best_g] / max(1, total_tok), 4) if best_g else 0.0,
            "top_genre_rr": round(best_g_rr, 3),
            "line_init_rate": round(li_rate, 4),
            "line_init_baseline": round(li_base, 4),
            "line_final_rate": round(lf_rate, 4),
            "line_final_baseline": round(lf_base, 4),
        }

    # Formal FDR-corrected Tier-2/1 genre/position check for top 350 stems + affixes
    top_stems = [r["stem"] for r in morph["stems"][:350]]
    pos_recs: List[Dict[str, Any]] = []
    for key in [("stem", s) for s in top_stems]:
        pr = profiles.get(key)
        if not pr or pr["total"] < 15:
            continue
        tot = pr["total"]
        k_li = counts_pos[key]["line_init"]
        res_li = perm_test_binary_2group(k_li, tot, li_tok - k_li, total_tok - tot, rng, n_perm=n_perm)
        pos_recs.append({
            "id": f"stem:{key[1]}|line_init",
            "kind": "stem",
            "feature": key[1],
            "anchor": "line_init",
            "family": "stem_positional_lock",
            "metric": "line_init_rate_vs_corpus",
            "obs": res_li["obs"],
            "null_mean": res_li["null_mean"],
            "p": res_li["p"],
            "k_a": res_li["k_a"],
            "n_a": res_li["n_a"],
            "k_b": res_li["k_b"],
            "n_b": res_li["n_b"],
            "n": res_li["n"],
            "log2_or": res_li["log2_or"],
        })
        k_lf = counts_pos[key]["line_final"]
        res_lf = perm_test_binary_2group(k_lf, tot, lf_tok - k_lf, total_tok - tot, rng, n_perm=n_perm)
        pos_recs.append({
            "id": f"stem:{key[1]}|line_final",
            "kind": "stem",
            "feature": key[1],
            "anchor": "line_final",
            "family": "stem_positional_lock",
            "metric": "line_final_rate_vs_corpus",
            "obs": res_lf["obs"],
            "null_mean": res_lf["null_mean"],
            "p": res_lf["p"],
            "k_a": res_lf["k_a"],
            "n_a": res_lf["n_a"],
            "k_b": res_lf["k_b"],
            "n_b": res_lf["n_b"],
            "n": res_lf["n"],
            "log2_or": res_lf["log2_or"],
        })
    apply_fdr_to_records(pos_recs)
    return {
        "genre_baselines": {g: round(c / max(1, total_tok), 5) for g, c in genre_tok.items()},
        "positional_baselines": {
            "line_init": round(li_tok / max(1, total_tok), 5),
            "line_final": round(lf_tok / max(1, total_tok), 5),
            "para_init": round(pi_tok / max(1, total_tok), 5),
        },
        "profiles": profiles,
        "stem_positional_lock": pos_recs,
    }


def build_dictionary(
    morph: Dict[str, Any],
    rosetta: Dict[str, Any],
    obj_res: Dict[str, Any],
    bot_vis: Dict[str, Any],
    pos_info: Dict[str, Any],
    glyph_roles: Dict[str, Any],
) -> Dict[str, Any]:
    """Assemble confidence-graded v3 semantic & functional dictionary.

    STRICT RULE: Tier 1 ONLY if verified BH FDR q < 0.05 in a 5,000-perm
    grounding family (Rosetta, Object-Class, Botanical-Visual). Exact
    (family, metric, obs, null_mean, p, q, n) attached to every Tier 1 entry.
    """
    sig_ev = _index_sig_evidence(rosetta, obj_res, bot_vis)
    profiles = pos_info["profiles"]
    loop_syms = set(glyph_roles.get("loop_stem_symbols", []))

    # Secondary positional FDR lookup (for Tier 2 structural locks)
    pos_fdr_map: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in pos_info.get("stem_positional_lock", []):
        if r.get("sig_fdr") and r["obs"] > r["null_mean"]:
            pos_fdr_map[r["feature"]].append(r)

    def _grade_entry(kind: str, key: str, base_info: Dict[str, Any]) -> Dict[str, Any]:
        evs = sig_ev.get((kind, key), [])
        # Guard against word-length confounding for prefix/suffix Rosetta claims:
        # require length-matched FDR confirmation OR independent object-class/visual grounding
        if kind in ("prefix", "suffix") and evs:
            has_lenmatched_or_visual = any(
                e["family"].endswith("_lenmatched")
                or e["family"].startswith("obj_class_")
                or e["family"].startswith("botanical_visual_")
                for e in evs
            )
            if not has_lenmatched_or_visual:
                evs_sorted_t2 = sorted(evs, key=lambda e: e["q"])
                p2 = evs_sorted_t2[0]
                return {
                    **base_info,
                    "kind": kind,
                    "tier": 2,
                    "badge": "T2",
                    "functional_gloss": f"Length-sensitive {p2['direction'].replace('_', ' ')} skew (unconfirmed when length-matched)",
                    "family": p2["family"],
                    "metric": p2["metric"],
                    "obs": p2["obs"],
                    "null_mean": p2["null_mean"],
                    "p": p2["p"],
                    "q": p2["q"],
                    "n": p2["n"],
                    "direction": p2["direction"],
                    "tier1_evidence": [],
                    "profile": profiles.get((kind, key), {}),
                }
        # Prefer lenmatched/paired/visual/object-class evidence cleanly; sort by q ascending
        evs_sorted = sorted(
            evs,
            key=lambda e: (
                e["q"],
                0 if "lenmatched" in e["family"] else 1 if "paired" in e["family"] else 2,
            ),
        )
        pr = profiles.get((kind, key), {})
        if evs_sorted:
            primary = evs_sorted[0]
            tier = 1
            if kind == "prefix" and primary["family"].startswith("rosetta_"):
                if "operational" in primary["direction"]:
                    func_label = "Operational Verb / Process Prefix"
                else:
                    func_label = "Citation Nominal Prefix"
            elif kind == "suffix" and primary["family"].startswith("rosetta_"):
                if "operational" in primary["direction"]:
                    func_label = "Operational Aspect / State Suffix"
                else:
                    func_label = "Nominal Citation / Case Suffix"
            elif kind == "particle" and primary["family"].startswith("rosetta_"):
                if "operational" in primary["direction"]:
                    func_label = "Clause-Interior Function Particle"
                else:
                    func_label = "Standalone Label / Tag Token"
            elif primary["family"].startswith("obj_class_"):
                func_label = f"Object-Class Anchor ({primary['gloss_hint']})"
            elif primary["family"].startswith("botanical_visual_"):
                func_label = f"Botanical Trait Correlate ({primary['gloss_hint']})"
            else:
                func_label = (
                    "Operational Clause Stem" if "operational" in primary["direction"]
                    else "Nominal / Citation Stem"
                )
            return {
                **base_info,
                "kind": kind,
                "tier": 1,
                "badge": "T1",
                "functional_gloss": func_label,
                # Required audit fields right at top level of every Tier 1 entry!
                "family": primary["family"],
                "metric": primary["metric"],
                "obs": primary["obs"],
                "null_mean": primary["null_mean"],
                "p": primary["p"],
                "q": primary["q"],
                "n": primary["n"],
                "direction": primary["direction"],
                "tier1_evidence": evs_sorted[:5],
                "profile": pr,
            }

        # Tier 2: verified positional lock (FDR q<0.05) OR strong empirical genre skew (rr >= 1.5, k >= 10)
        p_locks = pos_fdr_map.get(key, []) if kind == "stem" else []
        if p_locks:
            pl = sorted(p_locks, key=lambda r: r["q"])[0]
            return {
                **base_info,
                "kind": kind,
                "tier": 2,
                "badge": "T2",
                "functional_gloss": f"Structural {pl['anchor'].replace('_', ' ')} lock ({pl['obs']:.1%} vs {pl['null_mean']:.1%})",
                "family": pl["family"],
                "metric": pl["metric"],
                "obs": pl["obs"],
                "null_mean": pl["null_mean"],
                "p": pl["p"],
                "q": pl["q"],
                "n": pl["n"],
                "direction": pl["anchor"],
                "tier1_evidence": [],
                "profile": pr,
            }
        if pr and pr.get("top_genre_rr", 0.0) >= 1.55 and pr.get("top_genre_count", 0) >= 12:
            g_lbl = pr["top_genre"].replace("_", " ")
            return {
                **base_info,
                "kind": kind,
                "tier": 2,
                "badge": "T2",
                "functional_gloss": f"Genre-skewed ({g_lbl}, {pr['top_genre_rr']:.2f}x baseline)",
                "family": "genre_profile_descriptive",
                "metric": "top_genre_rate_ratio",
                "obs": pr["top_genre_rate"],
                "null_mean": pr["top_genre_baseline"],
                "p": None,
                "q": None,
                "n": pr["total"],
                "direction": pr["top_genre"],
                "tier1_evidence": [],
                "profile": pr,
            }

        # Tier 3: exploratory
        return {
            **base_info,
            "kind": kind,
            "tier": 3,
            "badge": "T3",
            "functional_gloss": "Exploratory ungrounded morpheme (insufficient FDR evidence)",
            "family": None,
            "metric": None,
            "obs": None,
            "null_mean": None,
            "p": None,
            "q": None,
            "n": pr.get("total", base_info.get("token_count", 0)),
            "direction": "neutral",
            "tier1_evidence": [],
            "profile": pr,
        }

    pref_entries = [
        _grade_entry("prefix", r["affix"], {
            "symbol": r["affix"],
            "token_count": r["token_count"],
            "type_count": r["type_count"],
            "distinct_roots": r["distinct_roots"],
            "h_succ": r["h_succ"],
            "is_loop_stem_opener": any(ch in loop_syms for ch in r["affix"][:1]),
            "sample_roots": r["sample_roots"],
        })
        for r in morph["prefixes"]
    ]
    suf_entries = [
        _grade_entry("suffix", r["affix"], {
            "symbol": r["affix"],
            "token_count": r["token_count"],
            "type_count": r["type_count"],
            "distinct_roots": r["distinct_roots"],
            "h_pred": r["h_pred"],
            "sample_roots": r["sample_roots"],
        })
        for r in morph["suffixes"]
    ]
    quant_entries = [
        {
            "symbol": q["label"],
            "kind": "quantifier",
            "run_len": q["run_len"],
            "token_count": q["token_count"],
            "type_count": q["type_count"],
            "token_share": q["token_share"],
            "top_chars": q["top_chars"],
            "tier": 3,
            "badge": "T3",
            "functional_gloss": f"Run multiplicity {q['label']} ({q['token_share']:.1%} of tokens; Zipf-declining descriptive class)",
            "family": None, "metric": None, "obs": None, "null_mean": None, "p": None, "q": None, "n": q["token_count"],
            "tier1_evidence": [],
        }
        for q in morph["quantifiers"]
    ]
    part_entries = [
        _grade_entry("particle", r["word"], {
            "symbol": r["word"],
            "token_count": r["token_count"],
            "token_share": r["token_share"],
            "parse": r["parse"],
        })
        for r in morph["particles"]
    ]
    stem_entries = [
        _grade_entry("stem", r["stem"], {
            "symbol": r["stem"],
            "token_count": r["token_count"],
            "type_count": r["type_count"],
            "distinct_prefixes": r["distinct_prefixes"],
            "distinct_suffixes": r["distinct_suffixes"],
            "distinct_frames": r["distinct_frames"],
            "top_forms": r["top_forms"],
        })
        for r in morph["stems"][:350]
    ]

    all_entries = pref_entries + suf_entries + quant_entries + part_entries + stem_entries
    tier_counts = {
        "tier_1": sum(1 for e in all_entries if e["tier"] == 1),
        "tier_2": sum(1 for e in all_entries if e["tier"] == 2),
        "tier_3": sum(1 for e in all_entries if e["tier"] == 3),
        "total": len(all_entries),
        "by_kind": {
            kind: {
                "tier_1": sum(1 for e in grp if e["tier"] == 1),
                "tier_2": sum(1 for e in grp if e["tier"] == 2),
                "tier_3": sum(1 for e in grp if e["tier"] == 3),
                "total": len(grp),
            }
            for kind, grp in (
                ("prefixes", pref_entries),
                ("suffixes", suf_entries),
                ("quantifiers", quant_entries),
                ("particles", part_entries),
                ("top_350_stems", stem_entries),
            )
        },
    }

    return {
        "prefixes": pref_entries,
        "suffixes": suf_entries,
        "quantifiers": quant_entries,
        "particles": part_entries,
        "top_350_stems": stem_entries,
        "tier_counts": tier_counts,
        "tier_definitions": {
            "Tier 1": "Verified semantic/functional grounding surviving 5,000-permutation BH FDR q < 0.05 (Rosetta Label-vs-Paragraph, Object-Class, or Botanical Visual-Trait).",
            "Tier 2": "Verified structural positional lock (FDR q < 0.05) OR strong empirical genre skew (>= 1.55x baseline, n >= 12) without direct external visual grounding.",
            "Tier 3": "Exploratory / descriptive entry; insufficient FDR evidence for promotion.",
        },
    }


def _assign_word_pos(morph: Dict[str, Any], dictionary: Dict[str, Any]) -> Dict[str, str]:
    """Assign clean functional POS class to each word type using v3 dictionary."""
    t1_pre_op = {e["symbol"] for e in dictionary["prefixes"] if e["tier"] == 1 and "operational" in str(e.get("direction", ""))}
    t1_pre_nom = {e["symbol"] for e in dictionary["prefixes"] if e["tier"] == 1 and "nominal" in str(e.get("direction", ""))}
    t1_suf_op = {e["symbol"] for e in dictionary["suffixes"] if e["tier"] == 1 and "operational" in str(e.get("direction", ""))}
    t1_part = {e["symbol"] for e in dictionary["particles"] if e["tier"] == 1}
    t2_init = {e["symbol"] for e in dictionary["top_350_stems"] if e["tier"] == 2 and e.get("direction") == "line_init"}
    t2_fin = {e["symbol"] for e in dictionary["top_350_stems"] if e["tier"] == 2 and e.get("direction") == "line_final"}

    word_pos: Dict[str, str] = {}
    for w, info in morph["word_parses"].items():
        p, st, s = info["prefix"], info["stem"], info["suffix"]
        freq = info["freq"]
        if w in t1_part or (len(w) <= 2 and freq >= 50):
            pos = "FUNCTION_PARTICLE"
        elif p in t1_pre_op:
            pos = "OP_VERB_CLAUSE"
        elif p in t1_pre_nom:
            pos = "NOM_CITATION"
        elif s in t1_suf_op:
            pos = "OP_ASPECT_FORM"
        elif st in t2_init:
            pos = "HEADER_OPEN"
        elif st in t2_fin:
            pos = "CADENCE_CLOSER"
        elif freq <= 2:
            pos = "RARE_LEXEME"
        else:
            pos = "CONTENT_STEM"
        word_pos[w] = pos
    return word_pos


# ---------------------------------------------------------------------------
# Crisp PIL Plate Renderers (Zero Overlap, High Legibility)
# ---------------------------------------------------------------------------

def _draw_rounded(draw: ImageDraw.ImageDraw, xy: Tuple[int, int, int, int], r: int, fill, outline=None, width: int = 1) -> None:
    draw.rounded_rectangle(xy, radius=r, fill=fill, outline=outline, width=width)


def render_plate_rosetta(rosetta: Dict[str, Any], out_path: pathlib.Path) -> None:
    W, H = 1800, 1080
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(30, bold=True)
    f_sub = _load_font(17)
    f_h = _load_font(19, bold=True)
    f_lbl = _load_font(15, bold=True, mono=True)
    f_sm = _load_font(13)
    f_xs = _load_font(12, mono=True)

    draw.text((44, 28), "Rosetta Contrast: Static Object Labels (Nouns) vs. Operational Clauses (Verbs / Particles)", fill=INK, font=f_title)
    sub = (
        f"n_label={rosetta['n_label_words']:,} words  |  n_para_interior={rosetta['n_para_interior_words']:,} words  |  "
        f"Paired pages={rosetta['n_paired_pages']}  |  5,000-perm exact + Mantel-Haenszel stratified BH FDR (q < 0.05)"
    )
    draw.text((44, 68), sub, fill=MUTED, font=f_sub)

    # Pick top prefixes + suffixes + particles by |log2_or| among paired tests (fallback codex)
    def _gather(kind: str, k_op: int = 7, k_nom: int = 7) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
        paired = rosetta["families"].get(f"rosetta_{kind}_paired", [])
        codex = rosetta["families"].get(f"rosetta_{kind}_codex", [])
        cmap = {r["feature"]: r for r in codex}
        ops = sorted([r for r in paired if r["log2_or"] > 0], key=lambda r: (r["q"], -r["log2_or"]))[:k_op]
        noms = sorted([r for r in paired if r["log2_or"] < 0], key=lambda r: (r["q"], r["log2_or"]))[:k_nom]
        combined = ops + list(reversed(noms))
        return combined, cmap

    panels = [
        (40, 114, 880, 960, "Initial Graphemes (Length-Matched Nominal vs Operational)", "initial"),
        (920, 114, 1760, 620, "Suffixes (Length-Matched; Operational vs Nominal)", "suffix"),
        (920, 650, 1760, 960, "Short Function Particles (<= 3 chars, Paired)", "particle"),
    ]

    for x0, y0, x1, y1, title, kind in panels:
        _draw_rounded(draw, (x0, y0, x1, y1), 10, PANEL_BG, BORDER, 2)
        draw.text((x0 + 20, y0 + 14), title, fill=INK, font=f_h)
        # Prefer length-matched family when available, else paired
        primary_fam = f"rosetta_{kind}_lenmatched" if f"rosetta_{kind}_lenmatched" in rosetta["families"] else f"rosetta_{kind}_paired"
        primary_rows = rosetta["families"].get(primary_fam, [])
        codex_map = {r["feature"]: r for r in rosetta["families"].get(f"rosetta_{kind}_codex", [])}
        k_lim = 9 if kind == "initial" else 5
        ops = sorted([r for r in primary_rows if r["log2_or"] > 0], key=lambda r: (r["q"], -r["log2_or"]))[:k_lim]
        noms = sorted([r for r in primary_rows if r["log2_or"] < 0], key=lambda r: (r["q"], r["log2_or"]))[:k_lim]
        rows, cmap = ops + list(reversed(noms)), codex_map
        if not rows:
            draw.text((x0 + 20, y0 + 70), "No tested features.", fill=MUTED, font=f_sm)
            continue

        max_abs = max(2.2, max(abs(r["log2_or"]) for r in rows) + 0.4)
        cx_l = x0 + 155
        cx_r = x1 - 140
        cx_0 = (cx_l + cx_r) // 2
        half_w = (cx_r - cx_l) // 2

        # Axes
        top_y = y0 + 62
        bot_y = y1 - 36
        draw.line([(cx_0, top_y), (cx_0, bot_y)], fill=INK, width=2)
        for tick in (-2, -1, 0, 1, 2):
            if abs(tick) <= max_abs:
                tx = int(cx_0 + (tick / max_abs) * half_w)
                draw.line([(tx, top_y), (tx, bot_y)], fill=GRID, width=1)
                draw.text((tx - 10, bot_y + 4), f"{tick:+d}" if tick else "0", fill=MUTED, font=f_xs)
        draw.text((cx_l, top_y - 20), "<- Label-Enriched (Nominal)", fill=COL_NOUN, font=f_sm)
        draw.text((cx_r - 205, top_y - 20), "Paragraph-Enriched (Op/Verb) ->", fill=COL_VERB, font=f_sm)

        row_h = max(24, (bot_y - top_y - 12) // max(1, len(rows)))
        for idx, r in enumerate(rows):
            ry = top_y + 10 + idx * row_h + row_h // 2
            feat = r["feature"]
            lor = float(r["log2_or"])
            c_rec = cmap.get(feat)
            bar_x = int(cx_0 + (lor / max_abs) * half_w)
            col = COL_VERB if lor >= 0 else COL_NOUN
            alpha_col = col if r["sig_fdr"] else (182, 179, 172)
            bx0, bx1 = (cx_0, bar_x) if bar_x >= cx_0 else (bar_x, cx_0)
            bh = min(14, max(8, row_h - 10))
            draw.rectangle([bx0, ry - bh // 2, bx1, ry + bh // 2], fill=alpha_col)
            # Codex-wide diamond marker
            if c_rec:
                clor = float(c_rec["log2_or"])
                dx = int(cx_0 + (max(-max_abs, min(max_abs, clor)) / max_abs) * half_w)
                draw.polygon([(dx, ry - 5), (dx + 5, ry), (dx, ry + 5), (dx - 5, ry)], fill=INK)
            draw.text((x0 + 22, ry - 8), f"{feat:<10}", fill=INK, font=f_lbl)
            star = "***" if r["q"] < 0.001 else "**" if r["q"] < 0.01 else "*" if r["q"] < 0.05 else ""
            q_txt = f"q={r['q']:.3g}{star}"
            draw.text((cx_r + 12, ry - 7), q_txt, fill=COL_SIG if r["sig_fdr"] else MUTED, font=f_xs)

    # Bottom footer legend + loop-stem highlight
    lc = rosetta.get("loop_stem_family_contrast", {})
    if lc and lc.get("loop_stem_symbols"):
        sy = ",".join(lc["loop_stem_symbols"])
        pr = lc["paired"]
        msg = (
            f"Loop-stem opener ({sy}): codex {lc['codex']['obs']:.1%} vs {lc['codex']['ctrl_rate']:.1%} "
            f"(log2OR={lc['codex']['log2_or']:+.2f}, p={lc['codex']['p']:.4g})  |  "
            f"paired {pr['obs']:.1%} vs {pr['ctrl_rate']:.1%} (log2OR={pr['log2_or']:+.2f}, p={pr['p']:.4g})  |  bar = FDR q<0.05; diamond = codex"
        )
    else:
        msg = "Legend: colored bar = FDR q<0.05 (within-page paired); grey bar = NS; black diamond = codex-wide log2OR; * q<0.05  ** q<0.01  *** q<0.001"
    draw.text((44, 988), msg, fill=INK, font=f_sm)
    draw.text((44, 1020), f"Vocabulary overlap: label types appearing in paragraphs = {rosetta['label_types_in_para_rate']:.1%}  |  Jaccard = {rosetta['vocab_jaccard']:.3f}  |  Zero external dictionaries", fill=MUTED, font=f_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_plate_object_anchors(
    obj_res: Dict[str, Any],
    bot_vis: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    W, H = 1800, 1080
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(29, bold=True)
    f_sub = _load_font(16)
    f_h = _load_font(19, bold=True)
    f_sm = _load_font(13)
    f_xs = _load_font(12, mono=True)

    draw.text((44, 28), "Object-Class Affix Anchors, Minimal Pairs & Botanical Visual-Trait Correlations", fill=INK, font=f_title)
    draw.text((44, 66), (
        f"Labels={obj_res['n_labels']:,} ({obj_res['n_label_words']:,} words)  |  "
        f"Obj-Class FDR sig: pre={obj_res['n_sig_fdr_by_family']['obj_class_prefixes']}, suf={obj_res['n_sig_fdr_by_family']['obj_class_suffixes']}, "
        f"init={obj_res['n_sig_fdr_by_family']['obj_class_initials']}, stem={obj_res['n_sig_fdr_by_family']['obj_class_stems']}  |  Botanical={bot_vis.get('n_botanical_pages', 0)}"
    ), fill=MUTED, font=f_sub)

    # Panel 1: Heatmap of top initial-grapheme log2 OR across object roles (richest signal!)
    x0, y0, x1, y1 = 40, 108, 1040, 620
    _draw_rounded(draw, (x0, y0, x1, y1), 10, PANEL_BG, BORDER, 2)
    draw.text((x0 + 20, y0 + 14), "Object-Role Initial-Glyph Enrichment Heatmap (log2 OR, * = BH FDR q < 0.05)", fill=INK, font=f_h)

    roles = obj_res.get("tested_roles", [])[:7]
    pre_recs = obj_res.get("families", {}).get("obj_class_initials", []) or obj_res.get("families", {}).get("obj_class_prefixes", [])
    by_feat: Dict[str, Dict[str, Dict[str, Any]]] = collections.defaultdict(dict)
    feat_best_q: Dict[str, float] = {}
    for r in pre_recs:
        f = r["feature"]
        by_feat[f][r["object_role"]] = r
        feat_best_q[f] = min(feat_best_q.get(f, 1.0), r["q"])
    feats = [f for f, _ in sorted(feat_best_q.items(), key=lambda kv: kv[1])[:12]]

    if roles and feats:
        gx0, gy0 = x0 + 190, y0 + 96
        cw = min(130, (x1 - gx0 - 24) // max(1, len(feats)))
        ch = min(56, (y1 - gy0 - 30) // max(1, len(roles)))
        for ci, f in enumerate(feats):
            draw.text((gx0 + ci * cw + 8, gy0 - 24), f[:6], fill=INK, font=f_xs)
        for ri, role in enumerate(roles):
            short_r = role.replace("_", " ")[:18]
            cnt = obj_res["role_word_counts"].get(role, 0)
            draw.text((x0 + 18, gy0 + ri * ch + ch // 2 - 12), f"{short_r}", fill=INK, font=f_sm)
            draw.text((x0 + 18, gy0 + ri * ch + ch // 2 + 4), f"(n={cnt})", fill=MUTED, font=f_xs)
            for ci, f in enumerate(feats):
                rec = by_feat[f].get(role)
                cx = gx0 + ci * cw
                cy = gy0 + ri * ch
                if not rec:
                    draw.rectangle([cx + 2, cy + 2, cx + cw - 2, cy + ch - 2], fill=(238, 235, 228))
                    continue
                lor = max(-2.5, min(2.5, float(rec["log2_or"])))
                t = abs(lor) / 2.5
                if lor >= 0:
                    fill = (int(248 - t * 66), int(246 - t * 182), int(242 - t * 194))
                else:
                    fill = (int(248 - t * 210), int(246 - t * 144), int(242 - t * 90))
                draw.rectangle([cx + 2, cy + 2, cx + cw - 2, cy + ch - 2], fill=fill, outline=COL_SIG if rec["sig_fdr"] else BORDER, width=2 if rec["sig_fdr"] else 1)
                txt_col = (255, 255, 255) if t > 0.55 else INK
                st = "*" if rec["sig_fdr"] else ""
                draw.text((cx + 8, cy + ch // 2 - 7), f"{rec['log2_or']:+.1f}{st}", fill=txt_col, font=f_xs)
    else:
        draw.text((x0 + 24, y0 + 80), "Insufficient object-role label counts.", fill=MUTED, font=f_sm)

    # Panel 2: Top Botanical Visual-Trait Spearman Correlations
    x0, y0, x1, y1 = 1070, 108, 1760, 620
    _draw_rounded(draw, (x0, y0, x1, y1), 10, PANEL_BG, BORDER, 2)
    draw.text((x0 + 20, y0 + 14), "Botanical Visual-Trait Correlations (Top |rho|)", fill=INK, font=f_h)
    bot_all = []
    for fn, recs in bot_vis.get("families", {}).items():
        for r in recs:
            bot_all.append({**r, "short_kind": fn.replace("botanical_visual_", "")[:3]})
    bot_all.sort(key=lambda r: (r["q"], -abs(r["rho"])))
    bot_top = bot_all[:14]
    by_s = y0 + 60
    for idx, r in enumerate(bot_top):
        yy = by_s + idx * 31
        lbl = f"[{r['short_kind']}] {r['feature'][:6]} ~ {r['visual_descriptor'][:18]}"
        draw.text((x0 + 18, yy), lbl, fill=INK, font=f_xs)
        bar_x0 = x0 + 430
        bar_w = 130
        mid_x = bar_x0 + bar_w // 2
        draw.line([(mid_x, yy), (mid_x, yy + 16)], fill=BORDER, width=1)
        dx = int(max(-1.0, min(1.0, r["rho"])) * (bar_w // 2))
        col = COL_BOT if r["rho"] >= 0 else COL_JAR
        if not r["sig_fdr"]:
            col = COL_GRAY
        bx0, bx1 = (mid_x, mid_x + dx) if dx >= 0 else (mid_x + dx, mid_x)
        draw.rectangle([bx0, yy + 3, bx1, yy + 14], fill=col)
        st = "*" if r["sig_fdr"] else ""
        draw.text((bar_x0 + bar_w + 10, yy), f"r={r['rho']:+.2f} q={r['q']:.2g}{st}", fill=COL_SIG if r["sig_fdr"] else MUTED, font=f_xs)

    # Panel 3: Top Same-Spread Minimal Pairs
    x0, y0, x1, y1 = 40, 650, 1760, 1020
    _draw_rounded(draw, (x0, y0, x1, y1), 10, PANEL_BG, BORDER, 2)
    draw.text((x0 + 20, y0 + 14), f"Top Same-Spread Minimal Pairs (total={obj_res['same_page_minimal_pairs_count']}, cross-role={obj_res['same_page_cross_role_pairs_count']})", fill=INK, font=f_h)
    mp_rows = obj_res.get("same_page_minimal_pairs_top", [])[:18]
    col_w = 560
    for idx, mp_r in enumerate(mp_rows):
        col_i = idx // 6
        row_i = idx % 6
        cx = x0 + 24 + col_i * col_w
        cy = y0 + 62 + row_i * 46
        _draw_rounded(draw, (cx, cy, cx + col_w - 22, cy + 38), 6, (244, 240, 232), COL_JAR if mp_r["cross_role"] else BORDER, 1)
        tag = "CROSS" if mp_r["cross_role"] else "SAME"
        r1_s = _SHORT_ROLE_MAP.get(mp_r["role1"], mp_r["role1"])
        r2_s = _SHORT_ROLE_MAP.get(mp_r["role2"], mp_r["role2"])
        line = f"{mp_r['scan_id']}({_short_folio(mp_r['folio'])}) [{tag}] {mp_r['w1']} ({r1_s}) <-> {mp_r['w2']} ({r2_s})"
        draw.text((cx + 10, cy + 11), line, fill=INK, font=f_xs)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_plate_hyperlink_network(graph: Dict[str, Any], out_path: pathlib.Path) -> None:
    W, H = 1800, 1080
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(29, bold=True)
    f_sub = _load_font(16)
    f_h = _load_font(18, bold=True)
    f_sm = _load_font(13)
    f_xs = _load_font(12, mono=True)

    sm = graph["summary"]
    draw.text((44, 28), "Codex Internal Hyperlink & Ingredient Cross-Reference Network (BH FDR q < 0.05)", fill=INK, font=f_title)
    draw.text((44, 66), (
        f"Rare stem universe (df 2..18): M={sm['M_rare_stem_universe']:,}  |  "
        f"FDR-verified links: Bot<->Jar={sm['family_sig_fdr_links']['hyperlink_botanical_jar']}, "
        f"Bot<->Recipe={sm['family_sig_fdr_links']['hyperlink_botanical_recipe']}, "
        f"Jar<->Recipe={sm['family_sig_fdr_links']['hyperlink_jar_recipe']}, "
        f"Wheel<->Cross={sm['family_sig_fdr_links']['hyperlink_wheel_cross']}"
    ), fill=MUTED, font=f_sub)

    _draw_rounded(draw, (40, 108, 1280, 990), 10, PANEL_BG, BORDER, 2)

    # 4-column layered layout: Botanical | Jar Catalog | Starred Recipe | Wheel+Conduit
    cols = [
        ("botanical", 150, COL_BOT, "Botanical Monographs\n(S004..S114)"),
        ("jar_catalog", 490, COL_JAR, "Jar-Catalog Spreads\n(S163..S183)"),
        ("starred_recipe", 820, COL_RECIPE, "Starred Recipes\n(S184..S206)"),
        ("wheel_conduit", 1140, COL_WHEEL, "Wheels & Conduit\n(S115..S156)"),
    ]
    nodes_by_col: Dict[str, List[Dict[str, Any]]] = {c[0]: [] for c in cols}
    for n in graph["nodes"]:
        sec = n["section"]
        if sec in ("radial_wheel", "conduit"):
            nodes_by_col["wheel_conduit"].append(n)
        elif sec in nodes_by_col:
            nodes_by_col[sec].append(n)

    # Select top connected nodes per column for crisp readability (cap 24 per col)
    pos: Dict[str, Tuple[int, int]] = {}
    node_col: Dict[str, Tuple[int, int, int]] = {}
    for key, cx, color, hdr in cols:
        draw.text((cx - 88, 122), hdr, fill=color, font=f_sm)
        grp = sorted(nodes_by_col[key], key=lambda x: (-x["n_sig_links"], x["id"]))
        shown = grp[:24] if key == "botanical" else grp[:22]
        top_y, bot_y = 185, 955
        step = (bot_y - top_y) / max(1, len(shown) - 1) if len(shown) > 1 else 0
        for i, n in enumerate(shown):
            ny = int(top_y + i * step) if len(shown) > 1 else (top_y + bot_y) // 2
            pos[n["id"]] = (cx, ny)
            node_col[n["id"]] = color if n["section"] != "conduit" else COL_CONDUIT

    # Draw suggestive near-threshold edges (0.05 <= q < 0.15) first in thin soft gray, clearly non-T1
    near_edges = []
    for fn, lst in graph.get("edges_by_family_top", {}).items():
        for e in lst:
            if not e.get("sig_fdr") and e.get("q", 1.0) < 0.15:
                near_edges.append(e)
    near_edges.sort(key=lambda r: r["q"])
    drawn_near = 0
    for e in near_edges[:25]:
        s, t = e["source"], e["target"]
        if s not in pos or t not in pos:
            continue
        x1, y1 = pos[s]
        x2, y2 = pos[t]
        draw.line([(x1, y1), (x2, y2)], fill=(208, 204, 194), width=1)
        drawn_near += 1

    # Draw verified BH-FDR q<0.05 edges bold on top
    edges = graph.get("edges", [])
    drawn_edges = 0
    for e in sorted(edges, key=lambda r: r["q"])[:180]:
        s, t = e["source"], e["target"]
        if s not in pos or t not in pos:
            continue
        x1, y1 = pos[s]
        x2, y2 = pos[t]
        w = max(3, min(6, int(round(-math.log10(max(1e-8, e["q"])) * 1.6))))
        ec = (
            COL_SIG if e["edge_type"] == "botanical_to_jar" else
            COL_RECIPE if e["edge_type"] == "botanical_to_recipe" else
            COL_BOT if e["edge_type"] == "jar_to_recipe" else
            COL_WHEEL
        )
        draw.line([(x1, y1), (x2, y2)], fill=ec, width=w)
        drawn_edges += 1

    # Draw nodes on top
    for n in graph["nodes"]:
        nid = n["id"]
        if nid not in pos:
            continue
        nx, ny = pos[nid]
        rad = min(13, max(5, 5 + int(math.sqrt(n["n_sig_links"]) * 2)))
        col = node_col[nid]
        draw.ellipse([nx - rad, ny - rad, nx + rad, ny + rad], fill=col, outline=(255, 255, 255), width=2)
        lbl = f"{nid}({n['folio']})"
        tx = nx - 92 if nx < 220 else nx + rad + 5
        draw.text((tx, ny - 6), lbl, fill=INK, font=f_xs)

    # Right sidebar: Top strongest verified cross-folio hyperlinks
    _draw_rounded(draw, (1305, 108, 1760, 990), 10, PANEL_BG, BORDER, 2)
    draw.text((1325, 124), "Verified (FDR q<0.05) & Near-Threshold", fill=INK, font=f_h)
    top_e = sorted(edges, key=lambda r: (r["q"], -r["n_shared"]))[:8]
    yy = 162
    for e in top_e:
        draw.text((1325, yy), f"[T1] {e['source']}({e['source_folio']}) <-> {e['target']}({e['target_folio']})", fill=COL_SIG, font=f_xs)
        draw.text((1325, yy + 15), f"k={e['n_shared']} ({e['enrichment']:.1f}x) q={e['q']:.3g} | {','.join(e['shared_stems'][:4])}", fill=INK, font=f_xs)
        yy += 42
    if near_edges:
        draw.text((1325, yy + 8), "Suggestive (non-T1, 0.05 <= q < 0.15):", fill=MUTED, font=f_sm)
        yy += 32
        for e in near_edges[:14]:
            if yy > 945:
                break
            draw.text((1325, yy), f"{e['source']}({_short_folio(e['source_folio'])}) <-> {e['target']}({_short_folio(e['target_folio'])})", fill=INK, font=f_xs)
            draw.text((1325, yy + 15), f"k={e['n_shared']} ({e['enrichment']:.1f}x) q={e['q']:.3g} | {','.join(e['shared_stems'][:3])}", fill=MUTED, font=f_xs)
            yy += 40

    draw.text((44, 1012), f"Solid colored = BH-FDR q<0.05 (n={drawn_edges})  |  Thin gray = suggestive q<0.15 (non-T1, n={drawn_near})  |  Cross-section rare bigrams={sm['n_cross_section_rare_bigrams']}.", fill=MUTED, font=f_sm)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_plate_multiplexing(mux: Dict[str, Any], out_path: pathlib.Path) -> None:
    W, H = 1800, 1020
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(29, bold=True)
    f_sub = _load_font(16)
    f_h = _load_font(19, bold=True)
    f_sm = _load_font(13)
    f_xs = _load_font(12, mono=True)

    draw.text((44, 28), "Compound Recipe Multiplexing Test (Honest Empirical Null / Reversal)", fill=INK, font=f_title)
    draw.text((44, 66), (
        f"Distinct Botanical Signature Stems & Source Monographs per {mux['window_len']}-word paragraph slice  |  "
        f"Strict Leave-Self-Out Botanical control  |  5,000-perm tests"
    ), fill=MUTED, font=f_sub)

    raw = mux.get("_raw_arrays", {})
    groups = [
        ("Botanical Control\n(Leave-Self-Out)", raw.get("bot_lso_stems", []), raw.get("bot_lso_bots", []), COL_BOT),
        ("Jar-Catalog\nParagraphs", raw.get("jar_stems", []), raw.get("jar_bots", []), COL_JAR),
        ("Starred Recipes\n(S184..S206)", raw.get("rec_stems", []), raw.get("rec_bots", []), COL_RECIPE),
    ]

    def _boxplot_panel(box_xy, title, idx_arr, y_label, test_rec_jar, test_rec_star):
        x0, y0, x1, y1 = box_xy
        _draw_rounded(draw, (x0, y0, x1, y1), 10, PANEL_BG, BORDER, 2)
        draw.text((x0 + 20, y0 + 14), title, fill=INK, font=f_h)
        all_v = [v for g in groups for v in g[idx_arr]]
        ymax = max(5.0, float(max(all_v) if all_v else 5.0) * 1.15)
        px0, py0, px1, py1 = x0 + 82, y0 + 78, x1 - 36, y1 - 92
        draw.line([(px0, py0), (px0, py1)], fill=INK, width=2)
        draw.line([(px0, py1), (px1, py1)], fill=INK, width=2)
        for tick in range(0, int(math.ceil(ymax)) + 1, max(1, int(math.ceil(ymax / 6)))):
            ty = int(py1 - (tick / ymax) * (py1 - py0))
            draw.line([(px0, ty), (px1, ty)], fill=GRID, width=1)
            draw.text((px0 - 38, ty - 7), f"{tick}", fill=MUTED, font=f_xs)
        draw.text((x0 + 16, y0 + 48), y_label, fill=MUTED, font=f_sm)

        rng_j = np.random.default_rng(7)
        for gi, (lbl, a1, a2, col) in enumerate(groups):
            vals = np.array(a1 if idx_arr == 1 else a2, dtype=np.float64)
            cx = int(px0 + (gi + 0.5) * (px1 - px0) / 3.0)
            draw.text((cx - 56, py1 + 12), lbl, fill=INK, font=f_sm)
            draw.text((cx - 32, py1 + 52), f"n={len(vals)}", fill=MUTED, font=f_xs)
            if len(vals) == 0:
                continue
            # Jittered dots
            jit = rng_j.uniform(-34, 34, size=min(180, len(vals)))
            sub_v = vals if len(vals) <= 180 else rng_j.choice(vals, size=180, replace=False)
            for v, dx in zip(sub_v, jit):
                yy = int(py1 - (v / ymax) * (py1 - py0))
                draw.ellipse([cx + dx - 3, yy - 3, cx + dx + 3, yy + 3], fill=(min(255, col[0] + 65), min(255, col[1] + 65), min(255, col[2] + 65)))
            q25, med, q75 = np.percentile(vals, [25, 50, 75])
            mean_v = float(vals.mean())
            y25 = int(py1 - (q25 / ymax) * (py1 - py0))
            ymed = int(py1 - (med / ymax) * (py1 - py0))
            y75 = int(py1 - (q75 / ymax) * (py1 - py0))
            ymn = int(py1 - (mean_v / ymax) * (py1 - py0))
            draw.rectangle([cx - 26, y75, cx + 26, y25], outline=col, width=3)
            draw.line([(cx - 26, ymed), (cx + 26, ymed)], fill=INK, width=3)
            draw.polygon([(cx, ymn - 6), (cx + 6, ymn), (cx, ymn + 6), (cx - 6, ymn)], fill=col)
            draw.text((cx + 32, ymn - 7), f"mu={mean_v:.2f}", fill=col, font=f_xs)

        # Annotate p-values
        if test_rec_jar and test_rec_star:
            msg = (
                f"Jar vs Bot: diff={test_rec_jar['diff']:+.2f}, d={test_rec_jar['cohens_d']:+.2f}, p={test_rec_jar['p']:.4g}, q={test_rec_jar['q']:.4g}  |  "
                f"Starred vs Bot: diff={test_rec_star['diff']:+.2f}, d={test_rec_star['cohens_d']:+.2f}, p={test_rec_star['p']:.4g}, q={test_rec_star['q']:.4g}"
            )
            draw.text((x0 + 20, y1 - 24), msg, fill=COL_SIG if (test_rec_star["sig_fdr"] or test_rec_jar["sig_fdr"]) else MUTED, font=f_xs)

    tmap = {t["id"]: t for t in mux.get("tests", [])}
    _boxplot_panel(
        (40, 108, 885, 670),
        "A. Botanical Signature Stems per 40-Word Slice",
        1, "count / 40 words",
        tmap.get("jar_vs_bot_sig_stems"), tmap.get("starred_vs_bot_sig_stems"),
    )
    _boxplot_panel(
        (915, 108, 1760, 670),
        "B. Distinct Source Botanical Monographs per 40w",
        2, "distinct monographs / 40w",
        tmap.get("jar_vs_bot_home_bots"), tmap.get("starred_vs_bot_home_bots"),
    )

    # Bottom table: Top multiplexing starred recipe & jar-catalog slices
    _draw_rounded(draw, (40, 700, 1760, 980), 10, PANEL_BG, BORDER, 2)
    draw.text((62, 716), "Top Compound Multiplexing Slices (Starred Recipes S184..S206 & Jar-Catalog Paragraphs)", fill=INK, font=f_h)
    draw.text((62, 754), "Starred Recipes (S184..S206):", fill=COL_RECIPE, font=f_sm)
    for i, r in enumerate(mux.get("top_multiplexing_recipes", [])[:7]):
        txt = f"{r['scan_id']}({r['folio']}) P{r['para_idx']}@{r['slice_start']}: {r['n_bot_sig_stems']} stems -> {r['n_distinct_home_bots']} bots | {','.join(r['sample_matched_stems'][:5])}"
        draw.text((62, 782 + i * 26), txt, fill=INK, font=f_xs)
    draw.text((920, 754), "Jar-Catalog Paragraphs (S163..S183):", fill=COL_JAR, font=f_sm)
    for i, r in enumerate(mux.get("top_multiplexing_jars", [])[:7]):
        txt = f"{r['scan_id']}({r['folio']}) P{r['para_idx']}@{r['slice_start']}: {r['n_bot_sig_stems']} stems -> {r['n_distinct_home_bots']} bots | {','.join(r['sample_matched_stems'][:5])}"
        draw.text((920, 782 + i * 26), txt, fill=INK, font=f_xs)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


# ---------------------------------------------------------------------------
# End-to-End Orchestrator
# ---------------------------------------------------------------------------

def run_pipeline(
    n_perm: int = N_PERM_DEFAULT,
    seed: int = RNG_SEED,
    skip_plates: bool = False,
    skip_visual: bool = False,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    t0 = time.time()
    rng = np.random.default_rng(seed)

    codicology = json.loads((DATA_DIR / "codicology" / "results.json").read_text(encoding="utf-8"))
    glyph_catalog = json.loads((V3_DIR / "glyph_catalog.json").read_text(encoding="utf-8"))
    corpus_v3 = json.loads((V3_DIR / "corpus_v3.json").read_text(encoding="utf-8"))
    labels_v3 = json.loads((V3_DIR / "labels_v3.json").read_text(encoding="utf-8"))

    # Normalize corpus pages
    pages_raw = corpus_v3.get("pages") or {}
    pages_lines: Dict[str, List[Dict[str, Any]]] = {sid: _extract_lines_from_page(pobj) for sid, pobj in pages_raw.items()}
    pages_words: Dict[str, List[str]] = {sid: [w for ln in lns for w in ln["words"]] for sid, lns in pages_lines.items()}
    word_counts: Dict[str, int] = collections.Counter(w for ws in pages_words.values() for w in ws)
    labels = _normalize_labels(labels_v3)
    glyph_roles = identify_topological_glyph_roles(glyph_catalog)
    align_check = _verify_label_alphabet_alignment(labels, glyph_catalog)
    if not align_check.get("aligned", True):
        print(f"[codex-linker] WARNING: label/catalog alphabet mismatch detected: {align_check}")

    print(f"[codex-linker] Loaded corpus_v3: {len(pages_lines)} pages, {sum(word_counts.values()):,} words, {len(word_counts):,} types; labels_v3: {len(labels):,} labels")
    print(f"[codex-linker] Topological loop-stem symbols: {glyph_roles['loop_stem_symbols']}  |  gallows: {glyph_roles['gallows_symbols']}")

    # 0. MC Type-I Calibration
    mc_cal = monte_carlo_type1_calibration(n_trials=5000, alpha=FDR_ALPHA, seed=42)
    print(f"[codex-linker] MC Type-I calibration: rand={mc_cal['randomized_exact_type1_rate']:.4f}, strict={mc_cal['strict_discrete_type1_rate']:.4f}, FWER50={mc_cal['bh_fdr_global_null_fwer_50tests']:.4f}, ok={mc_cal['calibrated_ok']}")

    # 1. Induce v3 Morphology (Harris + MDL)
    morph = induce_v3_morphology(word_counts, glyph_roles=glyph_roles)
    print(f"[codex-linker] Morphology v3: {morph['mdl_summary']['n_prefixes']} prefixes, {morph['mdl_summary']['n_suffixes']} suffixes, {morph['mdl_summary']['n_unique_stems']} stems, seg_rate={morph['mdl_summary']['segmented_type_rate']:.1%}")

    # 2. Experiment 1: Static Labels (Nouns) vs Operational Clauses (Verbs/Particles)
    rosetta = run_noun_vs_verb_rosetta(pages_lines, labels, morph, glyph_roles, rng, n_perm=n_perm)
    print(f"[codex-linker] Exp 1 Rosetta FDR sig counts: {rosetta['n_sig_fdr_by_family']}")

    # 3. Experiment 2: Object-Class Anchors + Minimal Pairs + Botanical Visual Traits
    obj_res = run_object_class_and_minimal_pairs(labels, morph, rng, n_perm=n_perm)
    print(f"[codex-linker] Exp 2a Object-Class FDR sig counts: {obj_res['n_sig_fdr_by_family']} | min_pairs={obj_res['same_page_minimal_pairs_count']}")
    if skip_visual:
        bot_vis = {"n_botanical_pages": 0, "descriptors": [], "families": {}, "n_sig_fdr_by_family": {}}
    else:
        bot_vis = run_botanical_visual_trait_tests(codicology, pages_words, morph, rng, n_perm=n_perm)
        print(f"[codex-linker] Exp 2b Botanical Visual ({bot_vis['n_botanical_pages']} pages) FDR sig counts: {bot_vis['n_sig_fdr_by_family']}")

    # 4. Experiment 3: Codex Cross-Section Hyperlink Graph
    cross_graph = build_cross_index_graph(codicology, pages_lines, labels, morph, rng, n_perm=n_perm)
    cross_internal = cross_graph.pop("_internal")
    print(f"[codex-linker] Exp 3 Cross-Index sig FDR links: {cross_graph['summary']['family_sig_fdr_links']}")

    # 5. Experiment 4: Compound Recipe Multiplexing Test
    mux = run_recipe_multiplexing_test(codicology, pages_lines, morph, cross_internal, rng, n_perm=n_perm)
    mux_raw_for_plate = mux.pop("_raw_arrays")
    print(f"[codex-linker] Exp 4 Multiplexing tests: {[(t['id'], t['diff'], t['p'], t['q']) for t in mux['tests']]}")

    # 6. Positional/Genre Profiles + Confidence-Graded Dictionary
    pos_info = _compute_positional_and_genre_profiles(codicology, pages_lines, morph, rng, n_perm=n_perm)
    dictionary = build_dictionary(morph, rosetta, obj_res, bot_vis, pos_info, glyph_roles)
    word_pos = _assign_word_pos(morph, dictionary)
    print(f"[codex-linker] Dictionary v3 Tier counts: {dictionary['tier_counts']}")

    # Render 4 crisp plates
    plate_paths = {
        "noun_vs_verb_rosetta": str(PLATES_DIR / "linker_noun_vs_verb_rosetta.png"),
        "object_class_anchors": str(PLATES_DIR / "linker_object_class_anchors.png"),
        "codex_hyperlink_network": str(PLATES_DIR / "linker_codex_hyperlink_network.png"),
        "recipe_multiplexing": str(PLATES_DIR / "linker_recipe_multiplexing.png"),
    }
    if not skip_plates:
        PLATES_DIR.mkdir(parents=True, exist_ok=True)
        render_plate_rosetta(rosetta, pathlib.Path(plate_paths["noun_vs_verb_rosetta"]))
        render_plate_object_anchors(obj_res, bot_vis, pathlib.Path(plate_paths["object_class_anchors"]))
        render_plate_hyperlink_network(cross_graph, pathlib.Path(plate_paths["codex_hyperlink_network"]))
        render_plate_multiplexing({**mux, "_raw_arrays": mux_raw_for_plate}, pathlib.Path(plate_paths["recipe_multiplexing"]))

    # Consolidate FDR families summary for independent verifier-v3b audit
    fdr_families = {}
    for k, recs in rosetta["families"].items():
        fdr_families[k] = recs
    for k, recs in obj_res["families"].items():
        fdr_families[k] = recs
    for k, recs in bot_vis.get("families", {}).items():
        fdr_families[k] = recs
    fdr_families["recipe_multiplexing"] = mux["tests"]
    fdr_families["stem_positional_lock"] = pos_info["stem_positional_lock"]

    grounded_out = {
        "metadata": {
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "method": "Phase 3 Tabula-Rasa Grounded Semantics (Harris+MDL v3, Rosetta Label-vs-Paragraph, Object-Class, Botanical Visual, Recipe Multiplexing)",
            "strict_quarantine": True,
            "n_perm": int(n_perm),
            "fdr_alpha": FDR_ALPHA,
            "seed": int(seed),
            "total_words": int(sum(word_counts.values())),
            "total_types": int(len(word_counts)),
            "total_pages": int(len(pages_lines)),
            "total_labels": int(len(labels)),
            "label_catalog_alignment": align_check,
            "elapsed_sec": round(time.time() - t0, 2),
        },
        "glyph_roles": glyph_roles,
        "monte_carlo_type1_calibration": mc_cal,
        "v3_morphology": {
            "prefixes": morph["prefixes"],
            "suffixes": morph["suffixes"],
            "quantifiers": morph["quantifiers"],
            "particles": morph["particles"],
            "stems_top_350": morph["stems"][:350],
            "word_parses": morph["word_parses"],
            "word_pos": word_pos,
            "mdl_summary": morph["mdl_summary"],
        },
        "minimal_pairs": {
            "same_page_minimal_pairs_count": obj_res["same_page_minimal_pairs_count"],
            "same_page_cross_role_pairs_count": obj_res["same_page_cross_role_pairs_count"],
            "same_page_minimal_pairs_top": obj_res["same_page_minimal_pairs_top"],
        },
        "noun_vs_verb_rosetta": rosetta,
        "object_class_anchors": {
            k: v for k, v in obj_res.items() if k != "same_page_minimal_pairs_top"
        },
        "botanical_visual_tests": bot_vis,
        "recipe_multiplexing_test": mux,
        "genre_and_positional_baselines": {
            "genre_baselines": pos_info["genre_baselines"],
            "positional_baselines": pos_info["positional_baselines"],
        },
        "dictionary": dictionary,
        "fdr_families": fdr_families,
        "plates": plate_paths,
    }

    atomic_write_json(V3_DIR / "grounded_semantics_v3.json", grounded_out)
    atomic_write_json(V3_DIR / "cross_index_graph.json", cross_graph)
    print(f"[codex-linker] DONE in {time.time() - t0:.2f}s -> {V3_DIR / 'grounded_semantics_v3.json'}, {V3_DIR / 'cross_index_graph.json'}")
    return grounded_out, cross_graph


def main() -> int:
    ap = argparse.ArgumentParser(description="Phase 3 Grounded Semantics & Cross-Index Linker")
    ap.add_argument("--n-perm", type=int, default=N_PERM_DEFAULT)
    ap.add_argument("--seed", type=int, default=RNG_SEED)
    ap.add_argument("--skip-plates", action="store_true")
    ap.add_argument("--skip-visual", action="store_true")
    args = ap.parse_args()
    run_pipeline(n_perm=args.n_perm, seed=args.seed, skip_plates=args.skip_plates, skip_visual=args.skip_visual)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
