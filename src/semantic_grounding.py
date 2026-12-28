#!/usr/bin/env python3
"""Grounded Visual-World Semantics, Minimal-Pair Mining, Inflection-Invariant
Stem Triangulation, Taxonomic Radical Testing, and Internal S207 / Wheel-Center
Forensics (Phase 2).

STRICT TABULA RASA QUARANTINE:
  - Uses ONLY local scans (data/scans/S004.jpg..S208.jpg), data/manifest.json,
    Phase 1 verified outputs (codicology, chronometry, rosetta), and Phase 2
    verified outputs (data/lang/{alphabet,corpus,morphology}.json, optional
    data/lang/syntax.json).
  - ZERO external linguistic knowledge, ZERO pre-existing transcription labels,
    ZERO outside language dictionaries. Secondary-script marks on S207 and
    wheel centers are analyzed strictly optically, structurally, and by
    internal visual/morphological comparison with the manuscript's own hand.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import json
import math
import os
import pathlib
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, stats
from skimage import filters, morphology as skimorph


ROOT = pathlib.Path("/Users/sebastienbernard/manuscrpipt")
SCANS_DIR = ROOT / "data" / "scans"
LANG_DIR = ROOT / "data" / "lang"
DEFAULT_OUT_JSON = LANG_DIR / "semantics.json"
DEFAULT_PLATES_DIR = LANG_DIR / "plates"

WHEEL_CENTER_SCANS = ("S128", "S129", "S132")
PRIMARY_OPTICAL_REFS = ("S015", "S045", "S080", "S128", "S163", "S182", "S206")
OBJECT_CLASSES = (
    "tiered_jar",
    "miniature_root",
    "miniature_leaf",
    "wheel_figure_star",
    "wheel_emblem",
    "conduit_figure",
    "margin_tag",
)

# Color palette (museum dark-slate theme matching observatory aesthetic)
BG_DARK = (18, 22, 28)
CARD_BG = (27, 33, 42)
CARD_BORDER = (58, 69, 86)
TEXT_MAIN = (232, 236, 242)
TEXT_MUTED = (152, 165, 182)
ACCENT_GOLD = (227, 179, 65)
ACCENT_TEAL = (78, 198, 186)
ACCENT_CORAL = (229, 115, 104)
ACCENT_BLUE = (100, 165, 235)
ACCENT_GREEN = (118, 196, 128)
ACCENT_VIOLET = (176, 138, 228)


# ---------------------------------------------------------------------------
# IO & Statistical Core
# ---------------------------------------------------------------------------

def atomic_write_json(path: pathlib.Path, obj: Any) -> None:
    """Atomically write JSON via temporary sibling file + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp_path, path)


def bh_fdr(pvals: Sequence[float]) -> List[float]:
    """Benjamini-Hochberg step-up false discovery rate adjusted q-values."""
    m = len(pvals)
    if m == 0:
        return []
    arr = np.asarray(pvals, dtype=np.float64)
    arr = np.clip(arr, 0.0, 1.0)
    order = np.argsort(arr, kind="mergesort")
    ranked = arr[order]
    q_ranked = ranked * m / np.arange(1, m + 1, dtype=np.float64)
    q_ranked = np.minimum.accumulate(q_ranked[::-1])[::-1]
    q_ranked = np.clip(q_ranked, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = q_ranked
    return [float(x) for x in out]


def perm_pvalue(obs: float, null: Sequence[float], side: str = "upper") -> float:
    """Exact Phipson-Smyth unbiased permutation p-value."""
    arr = np.asarray(null, dtype=np.float64)
    n = arr.size
    if n == 0:
        return 1.0
    if side == "upper":
        cnt = int(np.sum(arr >= obs - 1e-12))
    elif side == "lower":
        cnt = int(np.sum(arr <= obs + 1e-12))
    else:
        mu = float(np.mean(arr))
        cnt = int(np.sum(np.abs(arr - mu) >= abs(obs - mu) - 1e-12))
    return float((cnt + 1) / (n + 1))


def log2_odds_ratio(a: int, b: int, c: int, d: int) -> float:
    """Haldane-corrected log2 odds ratio for 2x2 table [[a, b], [c, d]]."""
    num = (a + 0.5) * (d + 0.5)
    den = (b + 0.5) * (c + 0.5)
    return float(math.log2(num / den))


def edit_distance(a: str, b: str) -> int:
    """Classic Levenshtein distance between two short strings."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * lb
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def cramers_v(table: np.ndarray) -> float:
    """Bias-safe Cramer's V for a contingency matrix."""
    total = float(np.sum(table))
    if total <= 0:
        return 0.0
    row_sums = table.sum(axis=1, keepdims=True)
    col_sums = table.sum(axis=0, keepdims=True)
    expected = row_sums @ col_sums / total
    mask = expected > 0
    chi2 = float(np.sum((table[mask] - expected[mask]) ** 2 / expected[mask]))
    k = min(table.shape[0] - 1, table.shape[1] - 1)
    if k <= 0:
        return 0.0
    return float(math.sqrt(max(0.0, chi2 / (total * k))))


def fast_chi2_stat(table: np.ndarray) -> float:
    """Pearson chi-square statistic for a 2D count table."""
    total = float(table.sum())
    if total <= 0:
        return 0.0
    expected = table.sum(axis=1, keepdims=True) @ table.sum(axis=0, keepdims=True) / total
    mask = expected > 0
    return float(np.sum((table[mask] - expected[mask]) ** 2 / expected[mask]))


def fast_hypergeom_perm_pvals(
    n_total: int,
    n_class: int,
    n_feat: int,
    obs_count: int,
    n_perm: int,
    rng: np.random.Generator,
) -> Tuple[float, float, float, float]:
    """Vectorized hypergeometric permutation test matching exact label shuffles.

    Returns (expected, null_std, p_upper, p_two_sided).
    """
    samples = rng.hypergeometric(n_feat, max(0, n_total - n_feat), n_class, size=n_perm)
    expected = float(n_class * n_feat / n_total) if n_total > 0 else 0.0
    null_std = float(np.std(samples))
    p_up = float((int(np.sum(samples >= obs_count)) + 1) / (n_perm + 1))
    p_two = float((int(np.sum(np.abs(samples - expected) >= abs(obs_count - expected) - 1e-12)) + 1) / (n_perm + 1))
    return expected, null_std, p_up, p_two


def monte_carlo_type1_calibration(
    n_trials: int = 5000,
    alpha: float = 0.05,
    seed: int = 12345,
) -> Dict[str, Any]:
    """Verify Type-I error calibration of our permutation/Fisher test under H0.

    Simulates n_trials independent null assignments (class label independent of
    affix indicator) and checks empirical false-positive rate against alpha.
    """
    rng = np.random.default_rng(seed)
    n_total = 120
    n_class = 35
    n_feat = 40
    # Under H0, draw observed counts from the exact hypergeometric distribution
    obs_counts = rng.hypergeometric(n_feat, n_total - n_feat, n_class, size=n_trials)
    # Exact upper-tail p-value for each simulated count via scipy.stats.hypergeom.sf
    # P(X >= k) = sf(k - 1)
    pvals = stats.hypergeom.sf(obs_counts - 1, n_total, n_feat, n_class)
    # For randomized exact uniformity check (resolving discreteness at alpha),
    # report both strict conservative rejection rate and randomized exact rate.
    strict_rate = float(np.mean(pvals <= alpha))
    pmf = stats.hypergeom.pmf(obs_counts, n_total, n_feat, n_class)
    p_strict_less = pvals - pmf
    u = rng.random(n_trials)
    rand_pvals = p_strict_less + u * pmf
    rand_rate = float(np.mean(rand_pvals <= alpha))

    # Also calibrate BH FDR under a 50-test global null
    n_fdr_trials = 500
    fdr_fp_any = 0
    for _ in range(n_fdr_trials):
        g_p = rng.random(50)
        g_q = bh_fdr(g_p)
        if any(q < alpha for q in g_q):
            fdr_fp_any += 1
    fwer_null = float(fdr_fp_any / n_fdr_trials)

    # Standard error around nominal alpha for binomial(n_trials, alpha)
    se = math.sqrt(alpha * (1.0 - alpha) / n_trials)
    return {
        "n_trials": int(n_trials),
        "alpha": float(alpha),
        "strict_discrete_type1_rate": round(strict_rate, 5),
        "randomized_exact_type1_rate": round(rand_rate, 5),
        "binomial_se": round(se, 5),
        "bh_fdr_global_null_fwer_50tests": round(fwer_null, 5),
        "calibrated_ok": bool(abs(rand_rate - alpha) <= 4.0 * se and strict_rate <= alpha + 3.0 * se),
    }


def _safe_mean(vals: Sequence[float]) -> float:
    return float(np.mean(vals)) if len(vals) > 0 else 0.0


def _safe_median(vals: Sequence[float]) -> float:
    return float(np.median(vals)) if len(vals) > 0 else 0.0


def _cohens_d(a: Sequence[float], b: Sequence[float]) -> float:
    xa = np.asarray(a, dtype=np.float64)
    xb = np.asarray(b, dtype=np.float64)
    if xa.size < 2 or xb.size < 2:
        return 0.0
    va = float(np.var(xa, ddof=1))
    vb = float(np.var(xb, ddof=1))
    sp = math.sqrt(((xa.size - 1) * va + (xb.size - 1) * vb) / max(1, xa.size + xb.size - 2))
    if sp <= 1e-12:
        return 0.0
    return float((np.mean(xa) - np.mean(xb)) / sp)


# ---------------------------------------------------------------------------
# Data Loading & Normalization
# ---------------------------------------------------------------------------

def _normalize_parse(word_text: str, raw_parse: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not raw_parse:
        return {
            "prefix": "",
            "root": word_text,
            "gallows_infix": None,
            "multiplicity": 1,
            "suffix": "",
            "stem": word_text,
        }
    pfx = str(raw_parse.get("prefix") or "")
    sfx = str(raw_parse.get("suffix") or "")
    root = str(raw_parse.get("root") or "")
    stem = str(raw_parse.get("stem") or "")
    if not stem:
        stem = root if root else word_text
    if not root:
        root = stem
    gi = raw_parse.get("gallows_infix")
    if gi in ("", "none", "null", "None"):
        gi = None
    try:
        mult = int(raw_parse.get("multiplicity") or 1)
    except Exception:
        mult = 1
    return {
        "prefix": pfx,
        "root": root,
        "gallows_infix": gi,
        "multiplicity": max(1, mult),
        "suffix": sfx,
        "stem": stem,
    }


def _extract_alphabet_info(alphabet: Dict[str, Any]) -> Dict[str, Any]:
    """Extract symbol -> role/is_vowel/is_gallows map resilient to schema variants."""
    sym_to_info: Dict[str, Dict[str, Any]] = {}
    vowels = set()
    gallows = set()
    entries = alphabet.get("graphemes") or alphabet.get("symbols") or alphabet.get("alphabet") or []
    if isinstance(entries, dict):
        items = entries.items()
    else:
        items = [(e.get("gid") or e.get("symbol") or str(i), e) for i, e in enumerate(entries)]

    for key, e in items:
        if not isinstance(e, dict):
            continue
        sym = str(e.get("symbol") or e.get("char") or e.get("letter") or key)
        role = str(e.get("role") or e.get("sukhotin_class") or e.get("class") or "consonant").lower()
        is_vowel = ("vowel" in role) or bool(e.get("is_vowel", False))
        is_gallows = ("gallows" in role) or bool(e.get("is_gallows", False)) or bool(e.get("tall_gallows", False))
        sym_to_info[sym] = {
            "gid": str(e.get("gid") or key),
            "symbol": sym,
            "role": role,
            "is_vowel": is_vowel,
            "is_gallows": is_gallows,
            "rel_ascender": float(e.get("rel_ascender", 0.0) or 0.0),
            "rel_descender": float(e.get("rel_descender", 0.0) or 0.0),
            "loops_b1": float(e.get("loops_b1", 0.0) or 0.0),
            "aspect": float(e.get("aspect", 1.0) or 1.0),
            "freq": int(e.get("freq", e.get("count", 0)) or 0),
        }
        if is_vowel:
            vowels.add(sym)
        if is_gallows:
            gallows.add(sym)

    return {
        "sym_to_info": sym_to_info,
        "vowels": sorted(vowels),
        "gallows": sorted(gallows),
        "k_graphemes": len(sym_to_info),
    }


def load_inputs(
    lang_dir: pathlib.Path = LANG_DIR,
    include_phase1: bool = True,
) -> Dict[str, Any]:
    """Load alphabet, corpus, morphology, optional syntax, and Phase 1 metadata."""
    alphabet = json.loads((lang_dir / "alphabet.json").read_text(encoding="utf-8"))
    corpus = json.loads((lang_dir / "corpus.json").read_text(encoding="utf-8"))
    morph = json.loads((lang_dir / "morphology.json").read_text(encoding="utf-8"))
    syntax = None
    syntax_path = lang_dir / "syntax.json"
    if syntax_path.exists():
        try:
            syntax = json.loads(syntax_path.read_text(encoding="utf-8"))
        except Exception:
            syntax = None

    codicology = None
    chronometry = None
    rosetta = None
    manifest = None
    if include_phase1:
        p = ROOT / "data" / "codicology" / "results.json"
        if p.exists():
            codicology = json.loads(p.read_text(encoding="utf-8"))
        p = ROOT / "data" / "chronometry" / "results.json"
        if p.exists():
            chronometry = json.loads(p.read_text(encoding="utf-8"))
        p = ROOT / "data" / "rosetta" / "results.json"
        if p.exists():
            rosetta = json.loads(p.read_text(encoding="utf-8"))
        p = ROOT / "data" / "manifest.json"
        if p.exists():
            manifest = json.loads(p.read_text(encoding="utf-8"))

    return {
        "alphabet": alphabet,
        "alphabet_info": _extract_alphabet_info(alphabet),
        "corpus": corpus,
        "morphology": morph,
        "syntax": syntax,
        "codicology": codicology,
        "chronometry": chronometry,
        "rosetta": rosetta,
        "manifest": manifest,
    }


def build_word_records(
    corpus: Dict[str, Any],
    morph: Dict[str, Any],
    syntax: Optional[Dict[str, Any]] = None,
    codicology: Optional[Dict[str, Any]] = None,
    manifest: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    """Flatten corpus.json joined with morphology parses and page metadata."""
    word_parses = morph.get("word_parses", {}) or {}
    word_pos = (syntax or {}).get("word_pos", {}) or {}

    cod_by_scan: Dict[str, Dict[str, Any]] = {}
    if codicology and isinstance(codicology.get("per_scan"), list):
        for row in codicology["per_scan"]:
            cod_by_scan[str(row["scan_id"])] = row

    man_by_scan: Dict[str, Dict[str, Any]] = {}
    if manifest and isinstance(manifest.get("scans"), list):
        for row in manifest["scans"]:
            man_by_scan[str(row["scan_id"])] = row

    records: List[Dict[str, Any]] = []
    page_meta: Dict[str, Dict[str, Any]] = {}

    pages = corpus.get("pages", {}) or {}
    for scan_id in sorted(pages.keys()):
        pdata = pages[scan_id]
        cod_row = cod_by_scan.get(scan_id, {})
        man_row = man_by_scan.get(scan_id, {})
        genre = str(pdata.get("genre") or cod_row.get("layout_class") or "unknown")
        quill = str(pdata.get("quill") or "unknown")
        width = int(man_row.get("width") or cod_row.get("width") or 1500)
        height = int(man_row.get("height") or cod_row.get("height") or 2000)
        folio = str(man_row.get("folio") or scan_id)

        layer_fracs = cod_row.get("layer_fractions", {}) or {}
        paint_fracs = {
            "green": float(layer_fracs.get("green", 0.0) or 0.0),
            "red": float(layer_fracs.get("rust_red", 0.0) or 0.0),
            "blue": float(layer_fracs.get("blue", 0.0) or 0.0),
            "ochre": float(layer_fracs.get("ochre_wash", 0.0) or 0.0),
        }
        dom_pigment = max(paint_fracs, key=paint_fracs.get) if sum(paint_fracs.values()) > 0.005 else "ink_only"
        page_meta[scan_id] = {
            "scan_id": scan_id,
            "folio": folio,
            "genre": genre,
            "quill": quill,
            "width": width,
            "height": height,
            "aspect_ratio": round(width / max(1, height), 4),
            "dominant_pigment": dom_pigment,
            "paint_fracs": paint_fracs,
            "total_paint_frac": round(sum(paint_fracs.values()), 5),
        }

        for line in pdata.get("lines", []) or []:
            line_idx = int(line.get("line_idx", 0))
            context = str(line.get("context", "paragraph"))
            words = line.get("words", []) or []
            for w in words:
                text = str(w.get("text") or "").strip()
                if not text:
                    continue
                mp = _normalize_parse(text, word_parses.get(text))
                pos_entry = word_pos.get(text)
                bbox = w.get("bbox")
                if not (isinstance(bbox, list) and len(bbox) == 4):
                    bbox = [0, 0, 0, 0]
                obj_type = w.get("nearest_object_type")
                if obj_type in ("", "none", "null", "None"):
                    obj_type = None
                obj_traits = w.get("obj_traits") if isinstance(w.get("obj_traits"), dict) else {}
                records.append({
                    "scan_id": scan_id,
                    "folio": folio,
                    "genre": genre,
                    "quill": quill,
                    "line_idx": line_idx,
                    "context": context,
                    "word_id": str(w.get("word_id") or f"{scan_id}_L{line_idx}_{w.get('pos_in_line', 0)}"),
                    "text": text,
                    "gids": w.get("gids", []),
                    "bbox": [int(v) for v in bbox],
                    "pos_in_line": int(w.get("pos_in_line", 0)),
                    "line_len": int(w.get("line_len", len(words))),
                    "is_para_init": bool(w.get("is_para_init", False)),
                    "nearest_object_type": str(obj_type) if obj_type else None,
                    "obj_traits": obj_traits,
                    "prefix": mp["prefix"],
                    "root": mp["root"],
                    "gallows_infix": mp["gallows_infix"],
                    "multiplicity": mp["multiplicity"],
                    "suffix": mp["suffix"],
                    "stem": mp["stem"],
                    "pos_id": pos_entry.get("pos_id") if isinstance(pos_entry, dict) else None,
                    "pos_title": pos_entry.get("pos_title") if isinstance(pos_entry, dict) else None,
                })

    return records, page_meta


# ---------------------------------------------------------------------------
# Task 1: Minimal-Pair Mining & Object-Class Affix Grounding
# ---------------------------------------------------------------------------

def _pair_priority(pair: Dict[str, Any]) -> Tuple[int, int, int, float]:
    pair_type = pair["pair_type"]
    classes = tuple(sorted([pair["obj_a"], pair["obj_b"]]))
    is_jar_root = 1 if classes in (("miniature_root", "tiered_jar"), ("miniature_leaf", "tiered_jar")) else 0
    is_same_page = 1 if pair["same_page"] else 0
    is_exact_stem = 1 if pair_type in ("prefix_vs_bare", "prefix_contrast", "suffix_contrast", "gallows_toggle") else 0
    # Smaller spatial distance is better
    dist = float(pair.get("pixel_distance", 1e6))
    return (is_jar_root, is_same_page, is_exact_stem, -dist)


def _classify_pair_relation(a: Dict[str, Any], b: Dict[str, Any]) -> Optional[str]:
    if a["text"] == b["text"]:
        return None
    if a["stem"] == b["stem"] and len(a["stem"]) >= 2:
        if (bool(a["prefix"]) != bool(b["prefix"])) and a["suffix"] == b["suffix"]:
            return "prefix_vs_bare"
        if a["prefix"] != b["prefix"] and a["suffix"] == b["suffix"]:
            return "prefix_contrast"
        if a["suffix"] != b["suffix"] and a["prefix"] == b["prefix"]:
            return "suffix_contrast"
        if (a["gallows_infix"] != b["gallows_infix"]) and a["prefix"] == b["prefix"] and a["suffix"] == b["suffix"]:
            return "gallows_toggle"
        return "frame_contrast"
    # Bare-stem embedded directly in prefixed word (catches morphological edge cases)
    wa, wb = a["text"], b["text"]
    shorter, longer = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    if len(shorter) >= 2 and longer != shorter:
        if longer.endswith(shorter) and 1 <= len(longer) - len(shorter) <= 3:
            return "bare_vs_prefixed_surface"
        if longer.startswith(shorter) and 1 <= len(longer) - len(shorter) <= 3:
            return "bare_vs_suffixed_surface"
    # Same root (len >= 2) with differing affixes
    if a["root"] == b["root"] and len(a["root"]) >= 2:
        return "shared_root_inflection"
    return None


def _bbox_center(bbox: Sequence[int]) -> Tuple[float, float]:
    return (bbox[0] + bbox[2] * 0.5, bbox[1] + bbox[3] * 0.5)


def run_minimal_pairs_and_affix_grounding(
    records: List[Dict[str, Any]],
    n_perm: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """Mine same-page/cross-page minimal pairs and test object-class + trait enrichments."""
    rng = np.random.default_rng(seed)
    labels = [r for r in records if r["context"] == "diagram_label" and r["nearest_object_type"]]
    # Fallback if a corpus has object tags outside context=='diagram_label'
    if len(labels) < 20:
        labels = [r for r in records if r["nearest_object_type"]]

    class_counts = collections.Counter(r["nearest_object_type"] for r in labels)

    # ---- 1a. Mine same-page minimal pairs ----
    by_scan: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in labels:
        by_scan[r["scan_id"]].append(r)

    same_page_pairs: List[Dict[str, Any]] = []
    seen_same_keys = set()
    for scan_id, items in sorted(by_scan.items()):
        # Group by stem/root and short surface containment for speed
        m = len(items)
        for i in range(m):
            a = items[i]
            for j in range(i + 1, m):
                b = items[j]
                if a["nearest_object_type"] == b["nearest_object_type"]:
                    continue
                rel = _classify_pair_relation(a, b)
                if not rel:
                    continue
                ca = _bbox_center(a["bbox"])
                cb = _bbox_center(b["bbox"])
                dist = math.hypot(ca[0] - cb[0], ca[1] - cb[1])
                key = (scan_id, tuple(sorted([a["text"], b["text"]])), tuple(sorted([a["nearest_object_type"], b["nearest_object_type"]])))
                if key in seen_same_keys:
                    continue
                seen_same_keys.add(key)
                # Put container/jar or prefixed word on side A for clean reading
                left, right = a, b
                if b["nearest_object_type"] == "tiered_jar" and a["nearest_object_type"] != "tiered_jar":
                    left, right = b, a
                elif a["nearest_object_type"] != "tiered_jar" and len(b["prefix"]) > len(a["prefix"]):
                    left, right = b, a
                same_page_pairs.append({
                    "scan_id": scan_id,
                    "folio": left["folio"],
                    "same_page": True,
                    "pair_type": rel,
                    "shared_stem": left["stem"] if left["stem"] == right["stem"] else (left["root"] if left["root"] == right["root"] else (right["text"] if len(right["text"]) < len(left["text"]) else left["text"])),
                    "word_a": left["text"],
                    "parse_a": f"{left['prefix'] or '∅'}-{left['root']}-{left['suffix'] or '∅'}",
                    "obj_a": left["nearest_object_type"],
                    "bbox_a": left["bbox"],
                    "traits_a": left["obj_traits"],
                    "word_b": right["text"],
                    "parse_b": f"{right['prefix'] or '∅'}-{right['root']}-{right['suffix'] or '∅'}",
                    "obj_b": right["nearest_object_type"],
                    "bbox_b": right["bbox"],
                    "traits_b": right["obj_traits"],
                    "pixel_distance": round(dist, 1),
                })

    same_page_pairs.sort(key=_pair_priority, reverse=True)

    # ---- 1b. Mine cross-page minimal pairs (exact stem len >= 2, different object class) ----
    by_stem: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in labels:
        if len(r["stem"]) >= 2:
            by_stem[r["stem"]].append(r)

    cross_page_pairs: List[Dict[str, Any]] = []
    seen_cross_keys = set()
    for stem, items in by_stem.items():
        if len(items) < 2:
            continue
        # Representative per (object_class, text)
        reps: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for it in items:
            k = (it["nearest_object_type"], it["text"])
            if k not in reps:
                reps[k] = it
        rep_list = list(reps.values())
        if len(rep_list) < 2:
            continue
        for i in range(len(rep_list)):
            a = rep_list[i]
            for j in range(i + 1, len(rep_list)):
                b = rep_list[j]
                if a["nearest_object_type"] == b["nearest_object_type"] or a["text"] == b["text"]:
                    continue
                if a["scan_id"] == b["scan_id"]:
                    continue
                rel = _classify_pair_relation(a, b)
                if not rel:
                    continue
                key = (stem, tuple(sorted([a["text"], b["text"]])), tuple(sorted([a["nearest_object_type"], b["nearest_object_type"]])))
                if key in seen_cross_keys:
                    continue
                seen_cross_keys.add(key)
                left, right = (b, a) if (b["nearest_object_type"] == "tiered_jar" and a["nearest_object_type"] != "tiered_jar") else (a, b)
                cross_page_pairs.append({
                    "scan_id": f"{left['scan_id']}↔{right['scan_id']}",
                    "scan_id_a": left["scan_id"],
                    "scan_id_b": right["scan_id"],
                    "folio": f"{left['folio']}↔{right['folio']}",
                    "same_page": False,
                    "pair_type": rel,
                    "shared_stem": stem,
                    "word_a": left["text"],
                    "parse_a": f"{left['prefix'] or '∅'}-{left['root']}-{left['suffix'] or '∅'}",
                    "obj_a": left["nearest_object_type"],
                    "bbox_a": left["bbox"],
                    "traits_a": left["obj_traits"],
                    "word_b": right["text"],
                    "parse_b": f"{right['prefix'] or '∅'}-{right['root']}-{right['suffix'] or '∅'}",
                    "obj_b": right["nearest_object_type"],
                    "bbox_b": right["bbox"],
                    "traits_b": right["obj_traits"],
                    "pixel_distance": 9999.0,
                })

    cross_page_pairs.sort(key=_pair_priority, reverse=True)

    # Summary of minimal-pair object-class pairs
    pair_type_counts = collections.Counter(p["pair_type"] for p in (same_page_pairs + cross_page_pairs))
    pair_class_counts = collections.Counter(
        f"{min(p['obj_a'], p['obj_b'])}__vs__{max(p['obj_a'], p['obj_b'])}"
        for p in (same_page_pairs + cross_page_pairs)
    )

    # Jar vs Root/Leaf direct prefix-presence contrast
    jar_labels = [r for r in labels if r["nearest_object_type"] == "tiered_jar"]
    root_leaf_labels = [r for r in labels if r["nearest_object_type"] in ("miniature_root", "miniature_leaf")]
    jar_vs_root_test = None
    if len(jar_labels) >= 5 and len(root_leaf_labels) >= 5:
        pooled = jar_labels + root_leaf_labels
        n_tot = len(pooled)
        n_jar = len(jar_labels)
        jar_pfx = sum(1 for r in jar_labels if r["prefix"])
        rl_pfx = sum(1 for r in root_leaf_labels if r["prefix"])
        exp, std, p_up, p_two = fast_hypergeom_perm_pvals(n_tot, n_jar, jar_pfx + rl_pfx, jar_pfx, n_perm, rng)
        jar_vs_root_test = {
            "n_jar": n_jar,
            "n_root_leaf": len(root_leaf_labels),
            "jar_prefixed_rate": round(jar_pfx / n_jar, 4),
            "root_leaf_prefixed_rate": round(rl_pfx / len(root_leaf_labels), 4),
            "log2_or": round(log2_odds_ratio(jar_pfx, n_jar - jar_pfx, rl_pfx, len(root_leaf_labels) - rl_pfx), 4),
            "expected_jar_prefixed": round(exp, 2),
            "p_upper": round(p_up, 6),
            "p_two_sided": round(p_two, 6),
        }

    # ---- 1c. Object-Class Affix Enrichment Matrix (5,000 perms + BH FDR) ----
    valid_classes = [c for c, cnt in sorted(class_counts.items()) if cnt >= 10]
    n_labels = len(labels)

    slot_features: List[Tuple[str, str, np.ndarray]] = []
    # Prefixes
    pfx_counts = collections.Counter(r["prefix"] for r in labels if r["prefix"])
    for pfx, cnt in pfx_counts.most_common():
        if cnt >= 5:
            arr = np.array([r["prefix"] == pfx for r in labels], dtype=np.bool_)
            slot_features.append(("prefix", pfx, arr))
    # Bare prefix marker
    bare_pfx_arr = np.array([not r["prefix"] for r in labels], dtype=np.bool_)
    if int(bare_pfx_arr.sum()) >= 5:
        slot_features.append(("prefix", "∅", bare_pfx_arr))
    # Suffixes
    sfx_counts = collections.Counter(r["suffix"] for r in labels if r["suffix"])
    for sfx, cnt in sfx_counts.most_common():
        if cnt >= 5:
            arr = np.array([r["suffix"] == sfx for r in labels], dtype=np.bool_)
            slot_features.append(("suffix", sfx, arr))
    bare_sfx_arr = np.array([not r["suffix"] for r in labels], dtype=np.bool_)
    if int(bare_sfx_arr.sum()) >= 5:
        slot_features.append(("suffix", "∅", bare_sfx_arr))
    # Gallows infixes
    gi_counts = collections.Counter(r["gallows_infix"] for r in labels if r["gallows_infix"])
    for gi, cnt in gi_counts.most_common():
        if cnt >= 3:
            arr = np.array([r["gallows_infix"] == gi for r in labels], dtype=np.bool_)
            slot_features.append(("gallows_infix", gi, arr))
    # Multiplicity > 1
    mult_arr = np.array([r["multiplicity"] >= 2 for r in labels], dtype=np.bool_)
    if int(mult_arr.sum()) >= 5:
        slot_features.append(("quantifier", "mult>=2", mult_arr))

    enrichment_rows: List[Dict[str, Any]] = []
    for cls in valid_classes:
        cls_mask = np.array([r["nearest_object_type"] == cls for r in labels], dtype=np.bool_)
        n_cls = int(cls_mask.sum())
        for slot, val, f_mask in slot_features:
            n_f = int(f_mask.sum())
            obs = int(np.sum(cls_mask & f_mask))
            if obs == 0 and n_f * n_cls / max(1, n_labels) < 1.0:
                continue
            exp, std, p_up, p_two = fast_hypergeom_perm_pvals(n_labels, n_cls, n_f, obs, n_perm, rng)
            lor = log2_odds_ratio(obs, n_cls - obs, n_f - obs, n_labels - n_cls - n_f + obs)
            fold = (obs / exp) if exp > 0 else 0.0
            # Collect up to 4 example attested words + scans
            ex = []
            seen_ex = set()
            for r, m in zip(labels, cls_mask & f_mask):
                if m and r["text"] not in seen_ex:
                    seen_ex.add(r["text"])
                    ex.append({"word": r["text"], "scan_id": r["scan_id"], "bbox": r["bbox"]})
                    if len(ex) >= 4:
                        break
            enrichment_rows.append({
                "object_class": cls,
                "slot": slot,
                "value": val,
                "obs_count": obs,
                "n_class": n_cls,
                "n_feature": n_f,
                "expected": round(exp, 3),
                "fold_enrichment": round(fold, 3),
                "log2_or": round(lor, 3),
                "p_upper": round(p_up, 6),
                "p_two_sided": round(p_two, 6),
                "examples": ex,
            })

    q_vals = bh_fdr([row["p_upper"] for row in enrichment_rows])
    q_two = bh_fdr([row["p_two_sided"] for row in enrichment_rows])
    for row, q, qt in zip(enrichment_rows, q_vals, q_two):
        row["q_upper"] = round(q, 6)
        row["q_two_sided"] = round(qt, 6)
        row["significant_fdr"] = bool(q < 0.05 and row["obs_count"] >= 3)

    enrichment_rows.sort(key=lambda r: (r["q_upper"], -r["log2_or"]))
    sig_enrichments = [r for r in enrichment_rows if r["significant_fdr"]]

    # ---- 1d. Visual-Trait (obj_traits) Affix Grounding ----
    pigment_labels = [r for r in labels if r["obj_traits"].get("dominant_pigment")]
    trait_rows: List[Dict[str, Any]] = []
    if len(pigment_labels) >= 20:
        pig_counts = collections.Counter(str(r["obj_traits"]["dominant_pigment"]) for r in pigment_labels)
        valid_pigs = [p for p, c in pig_counts.items() if c >= 10]
        n_pl = len(pigment_labels)
        top_pfxs = [p for p, c in collections.Counter(r["prefix"] for r in pigment_labels if r["prefix"]).most_common(12) if c >= 5]
        top_sfxs = [s for s, c in collections.Counter(r["suffix"] for r in pigment_labels if r["suffix"]).most_common(12) if c >= 5]
        for pig in valid_pigs:
            pm = np.array([str(r["obj_traits"]["dominant_pigment"]) == pig for r in pigment_labels], dtype=np.bool_)
            npig = int(pm.sum())
            for slot, vals in (("prefix", top_pfxs), ("suffix", top_sfxs)):
                for val in vals:
                    fm = np.array([r[slot] == val for r in pigment_labels], dtype=np.bool_)
                    nf = int(fm.sum())
                    obs = int(np.sum(pm & fm))
                    exp, _, p_up, _ = fast_hypergeom_perm_pvals(n_pl, npig, nf, obs, n_perm, rng)
                    lor = log2_odds_ratio(obs, npig - obs, nf - obs, n_pl - npig - nf + obs)
                    trait_rows.append({
                        "trait": "dominant_pigment",
                        "trait_value": pig,
                        "slot": slot,
                        "value": val,
                        "obs_count": obs,
                        "expected": round(exp, 3),
                        "fold_enrichment": round(obs / exp, 3) if exp > 0 else 0.0,
                        "log2_or": round(lor, 3),
                        "p_upper": round(p_up, 6),
                    })
    # Aspect ratio & band/branch count correlations for top prefixes/suffixes/mult
    numeric_traits: List[Dict[str, Any]] = []
    for trait_key in ("aspect_ratio", "band_or_branch_count"):
        sub = []
        for r in labels:
            v = r["obj_traits"].get(trait_key)
            if isinstance(v, (int, float)) and math.isfinite(float(v)):
                sub.append((r, float(v)))
        if len(sub) < 20:
            continue
        vals = np.array([v for _, v in sub], dtype=np.float64)
        # Test multiplicity >= 2 vs trait
        mult_flags = np.array([1.0 if r["multiplicity"] >= 2 else 0.0 for r, _ in sub], dtype=np.float64)
        if 3 <= int(mult_flags.sum()) <= len(sub) - 3:
            rho, p = stats.spearmanr(mult_flags, vals)
            if math.isfinite(rho) and math.isfinite(p):
                numeric_traits.append({
                    "trait": trait_key,
                    "slot": "quantifier",
                    "value": "mult>=2",
                    "n": len(sub),
                    "spearman_rho": round(float(rho), 4),
                    "p_two_sided": round(float(p), 6),
                })
        # Test top prefixes
        for slot in ("prefix", "suffix"):
            top_v = [k for k, c in collections.Counter(r[slot] for r, _ in sub if r[slot]).most_common(6) if c >= 6]
            for vname in top_v:
                flags = np.array([1.0 if r[slot] == vname else 0.0 for r, _ in sub], dtype=np.float64)
                if 3 <= int(flags.sum()) <= len(sub) - 3:
                    rho, p = stats.spearmanr(flags, vals)
                    if math.isfinite(rho) and math.isfinite(p):
                        numeric_traits.append({
                            "trait": trait_key,
                            "slot": slot,
                            "value": vname,
                            "n": len(sub),
                            "spearman_rho": round(float(rho), 4),
                            "p_two_sided": round(float(p), 6),
                        })

    if trait_rows:
        tq = bh_fdr([r["p_upper"] for r in trait_rows])
        for r, q in zip(trait_rows, tq):
            r["q_upper"] = round(q, 6)
            r["significant_fdr"] = bool(q < 0.05 and r["obs_count"] >= 3)
        trait_rows.sort(key=lambda r: (r["q_upper"], -r["log2_or"]))

    if numeric_traits:
        ntq = bh_fdr([r["p_two_sided"] for r in numeric_traits])
        for r, q in zip(numeric_traits, ntq):
            r["q_two_sided"] = round(q, 6)
            r["significant_fdr"] = bool(q < 0.05)
        numeric_traits.sort(key=lambda r: r["q_two_sided"])

    return {
        "n_diagram_labels": n_labels,
        "object_class_counts": dict(class_counts.most_common()),
        "n_same_page_minimal_pairs": len(same_page_pairs),
        "n_cross_page_minimal_pairs": len(cross_page_pairs),
        "pair_type_counts": dict(pair_type_counts.most_common()),
        "pair_class_counts": dict(pair_class_counts.most_common()),
        "jar_vs_root_prefix_test": jar_vs_root_test,
        "same_page_pairs_top": same_page_pairs[:60],
        "cross_page_pairs_top": cross_page_pairs[:60],
        "object_class_enrichments": enrichment_rows,
        "significant_object_class_enrichments": sig_enrichments,
        "pigment_trait_n_tests": len(trait_rows),
        "pigment_trait_enrichments": trait_rows,
        "significant_pigment_enrichments": [r for r in trait_rows if r.get("significant_fdr")],
        "numeric_trait_n_tests": len(numeric_traits),
        "numeric_trait_correlations": numeric_traits,
        "significant_numeric_traits": [r for r in numeric_traits if r.get("significant_fdr")],
    }


# ---------------------------------------------------------------------------
# Task 2: Inflection-Invariant Stem Triangulation
# ---------------------------------------------------------------------------

def _compute_topic_stems(
    records: List[Dict[str, Any]],
    target_pages: Sequence[str],
    top_k: int = 10,
) -> Tuple[Dict[str, List[Dict[str, Any]]], Dict[str, set], Dict[str, float]]:
    """Compute TF-IDF + para-init-boosted signature topic stems per target page."""
    target_set = set(target_pages)
    # Document frequency across ALL pages for accurate specificity
    all_pages_stems: Dict[str, set] = collections.defaultdict(set)
    page_stem_tf: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    page_stem_pinit: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)

    for r in records:
        st = r["stem"]
        if len(st) < 2:
            continue
        all_pages_stems[r["scan_id"]].add(st)
        if r["scan_id"] in target_set:
            page_stem_tf[r["scan_id"]][st] += 1
            if r["is_para_init"]:
                page_stem_pinit[r["scan_id"]][st] += 1

    n_docs = max(1, len(all_pages_stems))
    df: collections.Counter = collections.Counter()
    for sts in all_pages_stems.values():
        for st in sts:
            df[st] += 1

    # Exclude stop-stems occurring on > 60% of pages
    idf: Dict[str, float] = {}
    for st, d in df.items():
        if d / n_docs > 0.60:
            continue
        idf[st] = math.log((n_docs + 1.0) / (d + 1.0)) + 1.0

    topic_details: Dict[str, List[Dict[str, Any]]] = {}
    topic_sets: Dict[str, set] = {}
    for sid in sorted(target_set):
        tf = page_stem_tf.get(sid)
        if not tf:
            topic_details[sid] = []
            topic_sets[sid] = set()
            continue
        total_tok = max(1, sum(tf.values()))
        scored = []
        for st, cnt in tf.items():
            if st not in idf:
                continue
            pinit_boost = 1.0 + 0.5 * page_stem_pinit[sid].get(st, 0)
            score = (cnt / total_tok) * idf[st] * pinit_boost
            scored.append((score, st, cnt, df[st], page_stem_pinit[sid].get(st, 0)))
        scored.sort(reverse=True)
        top = scored[:top_k]
        topic_details[sid] = [
            {
                "stem": st,
                "tfidf_score": round(sc, 4),
                "page_freq": cnt,
                "global_df": gdf,
                "para_init_count": pi,
            }
            for sc, st, cnt, gdf, pi in top
        ]
        topic_sets[sid] = {st for _, st, _, _, _ in top}

    return topic_details, topic_sets, idf


def _segment_paragraphs(records: List[Dict[str, Any]], scan_ids: Sequence[str]) -> List[Dict[str, Any]]:
    """Segment lines into paragraphs using is_para_init flags."""
    target = set(scan_ids)
    by_scan_line: Dict[str, Dict[int, List[Dict[str, Any]]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in records:
        if r["scan_id"] in target and r["context"] != "diagram_label":
            by_scan_line[r["scan_id"]][r["line_idx"]].append(r)

    paras: List[Dict[str, Any]] = []
    for sid in sorted(target):
        line_map = by_scan_line.get(sid)
        if not line_map:
            continue
        cur: List[Dict[str, Any]] = []
        pidx = 0
        for lidx in sorted(line_map.keys()):
            lwords = sorted(line_map[lidx], key=lambda w: w["pos_in_line"])
            if not lwords:
                continue
            if lwords[0]["is_para_init"] and cur:
                paras.append({"scan_id": sid, "para_idx": pidx, "words": cur})
                pidx += 1
                cur = []
            cur.extend(lwords)
        if cur:
            paras.append({"scan_id": sid, "para_idx": pidx, "words": cur})
    return paras


def _get_wheel_centers(
    scan_ids: Sequence[str],
    page_meta: Dict[str, Dict[str, Any]],
    chronometry: Optional[Dict[str, Any]],
) -> Dict[str, Tuple[float, float]]:
    centers: Dict[str, Tuple[float, float]] = {}
    if chronometry:
        for w in chronometry.get("test2_circular_wheels", {}).get("wheels", []) or []:
            geom = w.get("geometry") or {}
            cx, cy = geom.get("center_x"), geom.get("center_y")
            if isinstance(cx, (int, float)) and isinstance(cy, (int, float)):
                centers[str(w["scan_id"])] = (float(cx), float(cy))
    for sid in scan_ids:
        if sid not in centers:
            pm = page_meta.get(sid, {"width": 1600, "height": 1800})
            centers[sid] = (pm["width"] * 0.5, pm["height"] * 0.5)
    return centers


def run_stem_triangulation(
    records: List[Dict[str, Any]],
    page_meta: Dict[str, Dict[str, Any]],
    chronometry: Optional[Dict[str, Any]] = None,
    rosetta: Optional[Dict[str, Any]] = None,
    n_perm: int = 5000,
    seed: int = 77,
) -> Dict[str, Any]:
    """Run inflection-invariant stem triangulation across Triangles A, B, and C."""
    rng = np.random.default_rng(seed)

    bot_pages = sorted([sid for sid, pm in page_meta.items() if pm["genre"] == "botanical_single"])
    cat_pages = sorted([sid for sid, pm in page_meta.items() if pm["genre"] == "miniature_grid_catalog"])
    wheel_pages = sorted([sid for sid, pm in page_meta.items() if pm["genre"] == "radial_wheel"])
    star_pages = sorted([sid for sid, pm in page_meta.items() if pm["genre"] == "dense_text_starred"])

    topic_details, topic_sets, idf = _compute_topic_stems(records, bot_pages, top_k=10)
    _, topic_sets_15, _ = _compute_topic_stems(records, bot_pages, top_k=15)

    # Stem -> list of botanical pages where it is a signature topic stem
    stem_to_bot: Dict[str, List[str]] = collections.defaultdict(list)
    for sid, sts in topic_sets.items():
        for st in sts:
            stem_to_bot[st].append(sid)

    # Raw word sets for botanical pages (to measure inflection-invariance gain!)
    bot_raw_words: Dict[str, set] = collections.defaultdict(set)
    for r in records:
        if r["scan_id"] in topic_sets:
            bot_raw_words[r["scan_id"]].add(r["text"])
    all_bot_raw = set().union(*bot_raw_words.values()) if bot_raw_words else set()
    all_bot_topic_stems = set(stem_to_bot.keys())

    # Global stem frequency pool for frequency-matched nulls
    global_stem_freq = collections.Counter(r["stem"] for r in records if len(r["stem"]) >= 2 and r["stem"] in idf)
    freq_buckets: Dict[int, List[str]] = collections.defaultdict(list)
    for st, cnt in global_stem_freq.items():
        b = int(math.floor(math.log2(max(1, cnt))))
        freq_buckets[b].append(st)

    def sample_freq_matched_stems(source_stems: Sequence[str]) -> List[str]:
        out = []
        for st in source_stems:
            cnt = global_stem_freq.get(st, 1)
            b = int(math.floor(math.log2(max(1, cnt))))
            pool = freq_buckets.get(b)
            if pool:
                out.append(pool[int(rng.integers(0, len(pool)))])
            else:
                out.append(st)
        return out

    # ---------------- Triangle A: Catalog Labels <-> Botanical Topic Stems ----------------
    cat_labels = [
        r for r in records
        if r["scan_id"] in set(cat_pages) and r["context"] == "diagram_label" and len(r["stem"]) >= 2
    ]
    cat_label_stems = [r["stem"] for r in cat_labels]
    cat_label_unique_stems = sorted(set(cat_label_stems))
    cat_label_raw_words = [r["text"] for r in cat_labels]

    # (a1) Fraction of catalog label stems hitting ANY botanical signature topic stem
    obs_cat_hit_stems = sum(1 for st in cat_label_unique_stems if st in all_bot_topic_stems)
    obs_cat_hit_rate = obs_cat_hit_stems / max(1, len(cat_label_unique_stems))
    obs_cat_raw_hit_rate = sum(1 for w in set(cat_label_raw_words) if w in all_bot_raw) / max(1, len(set(cat_label_raw_words)))

    # Frequency-matched permutation null (vectorized via precomputed indicator per bucket)
    bucket_counts = collections.Counter(
        int(math.floor(math.log2(max(1, global_stem_freq.get(st, 1)))))
        for st in cat_label_unique_stems
    )
    bucket_hit_prob = {}
    for b, pool in freq_buckets.items():
        bucket_hit_prob[b] = sum(1 for st in pool if st in all_bot_topic_stems) / max(1, len(pool))
    null_hits = np.zeros(n_perm, dtype=np.float64)
    n_u_cat = max(1, len(cat_label_unique_stems))
    for b, k in bucket_counts.items():
        p = bucket_hit_prob.get(b, 0.0)
        if k > 0 and p > 0:
            null_hits += rng.binomial(k, p, size=n_perm)
    null_cat_rates = null_hits / n_u_cat
    p_tri_a_stem = perm_pvalue(obs_cat_hit_rate, null_cat_rates, side="upper")

    # (a2) Pair catalog label tokens to best matching botanical page + test pigment match
    cat_to_bot_matches: List[Dict[str, Any]] = []
    pigment_match_obs = 0
    pigment_pairs_valid = 0
    matched_cat_pigs: List[str] = []
    matched_bot_pigs: List[str] = []
    for r in cat_labels:
        cand_bots = stem_to_bot.get(r["stem"], [])
        if not cand_bots:
            continue
        # Rank candidate botanical pages by tfidf score of that stem
        best_bot = None
        best_score = -1.0
        for bs in cand_bots:
            for td in topic_details[bs]:
                if td["stem"] == r["stem"] and td["tfidf_score"] > best_score:
                    best_score = td["tfidf_score"]
                    best_bot = bs
        if best_bot is None:
            continue
        c_pig = str(r["obj_traits"].get("dominant_pigment") or "unknown")
        b_pig = page_meta[best_bot]["dominant_pigment"]
        if c_pig in ("green", "red", "blue", "ochre") and b_pig in ("green", "red", "blue", "ochre"):
            pigment_pairs_valid += 1
            matched_cat_pigs.append(c_pig)
            matched_bot_pigs.append(b_pig)
            if c_pig == b_pig:
                pigment_match_obs += 1
        cat_to_bot_matches.append({
            "cat_scan": r["scan_id"],
            "cat_word": r["text"],
            "stem": r["stem"],
            "obj_type": r["nearest_object_type"],
            "cat_bbox": r["bbox"],
            "cat_pigment": c_pig,
            "bot_scan": best_bot,
            "bot_folio": page_meta[best_bot]["folio"],
            "bot_pigment": b_pig,
            "tfidf_score": round(best_score, 4),
            "pigment_match": bool(c_pig == b_pig and c_pig in ("green", "red", "blue", "ochre")),
        })
    cat_to_bot_matches.sort(key=lambda x: (-int(x["pigment_match"]), -x["tfidf_score"]))

    p_pigment_match = 1.0
    exp_pig_match = 0.0
    if pigment_pairs_valid >= 10:
        obs_pig_rate = pigment_match_obs / pigment_pairs_valid
        bc = np.array(matched_bot_pigs)
        cc = np.array(matched_cat_pigs)
        null_pigs = np.empty(n_perm, dtype=np.float64)
        for i in range(n_perm):
            null_pigs[i] = float(np.mean(cc == rng.permutation(bc)))
        exp_pig_match = float(np.mean(null_pigs))
        p_pigment_match = perm_pvalue(obs_pig_rate, null_pigs, side="upper")

    # (a3) Catalog page <-> Botanical page cosine similarity on TF-IDF stems
    cat_doc_stems: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in cat_labels:
        if r["stem"] in idf:
            cat_doc_stems[r["scan_id"]][r["stem"]] += 1
    bot_doc_stems: Dict[str, Dict[str, float]] = {}
    for bs in bot_pages:
        vec = {td["stem"]: td["tfidf_score"] for td in topic_details[bs]}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        bot_doc_stems[bs] = {k: v / norm for k, v in vec.items()}

    page_pair_sims: List[Dict[str, Any]] = []
    for cs, cnts in sorted(cat_doc_stems.items()):
        cvec = {st: c * idf[st] for st, c in cnts.items()}
        cnorm = math.sqrt(sum(v * v for v in cvec.values())) or 1.0
        cvec = {k: v / cnorm for k, v in cvec.items()}
        best = (0.0, None, [])
        for bs, bvec in bot_doc_stems.items():
            shared = set(cvec.keys()) & set(bvec.keys())
            if not shared:
                continue
            sim = sum(cvec[k] * bvec[k] for k in shared)
            if sim > best[0]:
                best = (sim, bs, sorted(shared))
        if best[1]:
            page_pair_sims.append({
                "cat_scan": cs,
                "bot_scan": best[1],
                "bot_folio": page_meta[best[1]]["folio"],
                "cosine_sim": round(best[0], 4),
                "shared_stems": best[2][:8],
                "cat_pigment": page_meta[cs]["dominant_pigment"],
                "bot_pigment": page_meta[best[1]]["dominant_pigment"],
            })
    page_pair_sims.sort(key=lambda x: -x["cosine_sim"])

    # ---------------- Triangle B: Botanical + Wheel Stems <-> Starred Recipes ----------------
    star_paras = _segment_paragraphs(records, star_pages)
    # High-specificity plant stems: topic stems shared by at most 4 botanical pages
    specific_stem_to_bots = {st: bots for st, bots in stem_to_bot.items() if 1 <= len(bots) <= 4}
    specific_plant_stems = set(specific_stem_to_bots.keys())

    # Wheel stems (labels + polar rings)
    wheel_label_recs = [r for r in records if r["scan_id"] in set(wheel_pages) and r["context"] in ("diagram_label", "polar_ring") and len(r["stem"]) >= 2]
    wheel_unique_stems = sorted(set(r["stem"] for r in wheel_label_recs))
    wheel_unique_raw = sorted(set(r["text"] for r in wheel_label_recs))

    # Measure multi-plant stem combination in starred paragraphs
    para_stem_sets = []
    para_raw_sets = []
    para_meta = []
    multi_plant_examples = []
    for p in star_paras:
        words = p["words"]
        if len(words) < 6:
            continue
        p_stems = {w["stem"] for w in words if len(w["stem"]) >= 2}
        p_raw = {w["text"] for w in words}
        hit_plants = sorted({bs for st in p_stems if st in specific_plant_stems for bs in specific_stem_to_bots[st]})
        hit_stems = sorted(p_stems & specific_plant_stems)
        wheel_hits = sorted(p_stems & set(wheel_unique_stems))
        para_stem_sets.append(p_stems)
        para_raw_sets.append(p_raw)
        para_meta.append({
            "scan_id": p["scan_id"],
            "para_idx": p["para_idx"],
            "n_words": len(words),
            "n_unique_stems": len(p_stems),
            "n_plant_stems": len(hit_stems),
            "n_distinct_plants": len(hit_plants),
            "hit_stems": hit_stems[:8],
            "hit_plants": hit_plants[:8],
            "n_wheel_stem_hits": len(wheel_hits),
            "wheel_hits": wheel_hits[:6],
        })
        if len(hit_stems) >= 2 and len(hit_plants) >= 2:
            multi_plant_examples.append(para_meta[-1])

    multi_plant_examples.sort(key=lambda x: (-x["n_plant_stems"], -x["n_distinct_plants"]))

    obs_multi_plant_frac = (
        sum(1 for pm in para_meta if pm["n_plant_stems"] >= 2) / max(1, len(para_meta))
    )
    obs_mean_plant_stems = _safe_mean([pm["n_plant_stems"] for pm in para_meta])

    # Frequency-matched null for specific_plant_stems in starred paragraphs
    # (shuffle which stems of equal global freq bucket are labeled "plant topic")
    bucket_all = {b: list(v) for b, v in freq_buckets.items()}
    bucket_plant_k = collections.Counter(
        int(math.floor(math.log2(max(1, global_stem_freq.get(st, 1)))))
        for st in specific_plant_stems
    )
    # Precompute paragraph stem frequency-bucket vectors for super fast null!
    stem_to_para_idx: Dict[str, List[int]] = collections.defaultdict(list)
    for pi, p_stems in enumerate(para_stem_sets):
        for st in p_stems:
            stem_to_para_idx[st].append(pi)
    n_paras = max(1, len(para_stem_sets))

    null_multi_frac = np.empty(n_perm, dtype=np.float64)
    null_mean_hits = np.empty(n_perm, dtype=np.float64)
    # Exact fast Monte Carlo using sampled stem counts per paragraph
    para_bucket_counts = []
    for p_stems in para_stem_sets:
        bc = collections.Counter(int(math.floor(math.log2(max(1, global_stem_freq.get(st, 1))))) for st in p_stems if st in idf)
        para_bucket_counts.append(bc)
    # Vectorized over permutations per bucket probability (exact marginal expectation + independence null)
    b_probs_plant = {
        b: min(1.0, bucket_plant_k.get(b, 0) / max(1, len(pool)))
        for b, pool in bucket_all.items()
    }
    # Cap inner simulation to keep RAM light when n_paras is large
    sim_n = min(n_perm, 1000)
    para_hit_sim = np.zeros((n_paras, sim_n), dtype=np.int16)
    for pi, bc in enumerate(para_bucket_counts):
        for b, k in bc.items():
            p = b_probs_plant.get(b, 0.0)
            if k > 0 and p > 0:
                para_hit_sim[pi] += rng.binomial(k, p, size=sim_n).astype(np.int16)
    null_multi_frac = np.mean(para_hit_sim >= 2, axis=0)
    null_mean_hits = np.mean(para_hit_sim, axis=0)
    p_multi_plant = perm_pvalue(obs_multi_plant_frac, null_multi_frac, side="upper")
    p_mean_plant = perm_pvalue(obs_mean_plant_stems, null_mean_hits, side="upper")

    # Wheel Stem <-> Starred Paragraph overlap (compare to Phase 1 raw-token depletion!)
    all_star_stems = set().union(*para_stem_sets) if para_stem_sets else set()
    all_star_raw = set().union(*para_raw_sets) if para_raw_sets else set()
    obs_wheel_stem_in_star = sum(1 for st in wheel_unique_stems if st in all_star_stems) / max(1, len(wheel_unique_stems))
    obs_wheel_raw_in_star = sum(1 for w in wheel_unique_raw if w in all_star_raw) / max(1, len(wheel_unique_raw))

    wb_counts = collections.Counter(int(math.floor(math.log2(max(1, global_stem_freq.get(st, 1))))) for st in wheel_unique_stems)
    wb_hit_prob = {b: sum(1 for st in pool if st in all_star_stems) / max(1, len(pool)) for b, pool in freq_buckets.items()}
    null_w_hits = np.zeros(n_perm, dtype=np.float64)
    for b, k in wb_counts.items():
        p = wb_hit_prob.get(b, 0.0)
        if k > 0 and p > 0:
            null_w_hits += rng.binomial(k, p, size=n_perm)
    null_wheel_rates = null_w_hits / max(1, len(wheel_unique_stems))
    p_wheel_star_upper = perm_pvalue(obs_wheel_stem_in_star, null_wheel_rates, side="upper")
    p_wheel_star_lower = perm_pvalue(obs_wheel_stem_in_star, null_wheel_rates, side="lower")

    # Operational predicates: high-frequency non-label stems appearing inside multi-plant paragraphs
    pred_counts = collections.Counter()
    label_stem_counts = collections.Counter(r["stem"] for r in records if r["context"] == "diagram_label")
    body_stem_counts = collections.Counter(r["stem"] for r in records if r["context"] == "paragraph")
    for p, pm in zip(star_paras, para_meta):
        if pm["n_plant_stems"] >= 1:
            for w in p["words"]:
                st = w["stem"]
                if len(st) >= 2 and st not in specific_plant_stems:
                    pred_counts[st] += 1
    op_predicates = []
    for st, cnt in pred_counts.most_common(40):
        lbl_c = label_stem_counts.get(st, 0)
        body_c = body_stem_counts.get(st, 0)
        ratio = body_c / max(1, lbl_c + body_c)
        if ratio >= 0.85:
            op_predicates.append({
                "stem": st,
                "multi_plant_para_count": cnt,
                "body_total": body_c,
                "label_total": lbl_c,
                "body_exclusivity": round(ratio, 4),
            })
        if len(op_predicates) >= 15:
            break

    # Cross-check Phase 1 star classes (if available)
    star_class_note = None
    if rosetta and isinstance(rosetta.get("pillar3"), dict):
        p3 = rosetta["pillar3"]
        star_class_note = {
            "phase1_star_class_summary": p3.get("star_class_summary"),
            "phase1_raw_wheel_in_star_p_lower": (
                p3.get("tests", {}).get("P3a_wheel_micro_in_star", {}).get("p_lower")
                if isinstance(p3.get("tests"), dict) else None
            ),
        }

    # ---------------- Triangle C: Radial Wheel Positional Paradigms ----------------
    wheel_centers = _get_wheel_centers(wheel_pages, page_meta, chronometry)
    by_wheel: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in records:
        if r["scan_id"] in set(wheel_pages) and r["context"] in ("diagram_label", "polar_ring"):
            by_wheel[r["scan_id"]].append(r)

    cyclic_series: List[Dict[str, Any]] = []
    same_wheel_frame_pairs_obs = 0
    same_wheel_total_pairs = 0
    all_wheel_labels_flat: List[Tuple[str, str, str, str]] = []  # (scan_id, pfx, sfx, text)

    for sid, items in sorted(by_wheel.items()):
        cx, cy = wheel_centers.get(sid, (800.0, 900.0))
        annotated = []
        for r in items:
            bx, by = _bbox_center(r["bbox"])
            rad = math.hypot(bx - cx, by - cy)
            theta = (math.atan2(by - cy, bx - cx) + 2.0 * math.pi) % (2.0 * math.pi)
            annotated.append({
                "word": r["text"],
                "prefix": r["prefix"],
                "root": r["root"],
                "suffix": r["suffix"],
                "stem": r["stem"],
                "bbox": r["bbox"],
                "radius": round(rad, 1),
                "theta_rad": round(theta, 4),
                "theta_deg": round(math.degrees(theta), 1),
                "obj_type": r["nearest_object_type"],
            })
            if len(r["text"]) >= 3:
                all_wheel_labels_flat.append((sid, r["prefix"], r["suffix"], r["text"]))
        if len(annotated) < 3:
            continue

        # Pairwise same-frame rate within this wheel
        for i in range(len(annotated)):
            for j in range(i + 1, len(annotated)):
                a, b = annotated[i], annotated[j]
                if len(a["word"]) < 3 or len(b["word"]) < 3:
                    continue
                same_wheel_total_pairs += 1
                if a["prefix"] == b["prefix"] and a["suffix"] == b["suffix"] and (a["prefix"] or a["suffix"]):
                    same_wheel_frame_pairs_obs += 1

        # Group by shared (prefix, suffix) frame where frame isn't empty-empty
        by_frame: Dict[Tuple[str, str], List[Dict[str, Any]]] = collections.defaultdict(list)
        for a in annotated:
            if a["prefix"] or a["suffix"]:
                by_frame[(a["prefix"], a["suffix"])].append(a)
        for (pfx, sfx), members in by_frame.items():
            if len(members) < 3:
                continue
            members.sort(key=lambda m: m["theta_deg"])
            # Circular adjacent edit distance vs random order on same ring
            roots = [m["root"] for m in members]
            n_m = len(roots)
            adj_obs = _safe_mean([edit_distance(roots[i], roots[(i + 1) % n_m]) for i in range(n_m)])
            null_adj = np.empty(min(n_perm, 1000), dtype=np.float64)
            idx_arr = np.arange(n_m)
            for k in range(null_adj.size):
                perm = rng.permutation(idx_arr)
                null_adj[k] = _safe_mean([edit_distance(roots[perm[i]], roots[perm[(i + 1) % n_m]]) for i in range(n_m)])
            p_adj = perm_pvalue(adj_obs, null_adj, side="lower")
            cyclic_series.append({
                "scan_id": sid,
                "folio": page_meta[sid]["folio"],
                "frame_type": "prefix_suffix",
                "prefix": pfx,
                "suffix": sfx,
                "n_members": n_m,
                "unique_words": len({m["word"] for m in members}),
                "mean_adj_root_edit_dist": round(adj_obs, 3),
                "null_adj_root_edit_dist": round(float(np.mean(null_adj)), 3),
                "p_circular_smoothness": round(p_adj, 5),
                "members": members,
            })

        # Also mine 1-medial-grapheme permutation families (same length, differ at exactly 1 interior char!)
        by_len: Dict[int, List[Dict[str, Any]]] = collections.defaultdict(list)
        for a in annotated:
            if len(a["word"]) >= 4:
                by_len[len(a["word"])].append(a)
        for L, items_L in by_len.items():
            by_mask: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
            for a in items_L:
                w = a["word"]
                for pos in range(1, L - 1):
                    mask = w[:pos] + "*" + w[pos + 1:]
                    by_mask[mask].append({**a, "varying_char": w[pos], "varying_pos": pos})
            for mask, members in by_mask.items():
                uniq = {}
                for m in members:
                    if m["word"] not in uniq:
                        uniq[m["word"]] = m
                if len(uniq) >= 3:
                    mlist = sorted(uniq.values(), key=lambda m: m["theta_deg"])
                    cyclic_series.append({
                        "scan_id": sid,
                        "folio": page_meta[sid]["folio"],
                        "frame_type": "medial_slot_permutation",
                        "pattern": mask,
                        "varying_pos": mlist[0]["varying_pos"],
                        "varying_chars": [m["varying_char"] for m in mlist],
                        "n_members": len(mlist),
                        "unique_words": len(mlist),
                        "mean_adj_root_edit_dist": 1.0,
                        "null_adj_root_edit_dist": 1.0,
                        "p_circular_smoothness": 1.0,
                        "members": mlist,
                    })

    # Global permutation test: do same-wheel labels share (prefix, suffix) more than cross-wheel labels?
    obs_same_wheel_frame_rate = same_wheel_frame_pairs_obs / max(1, same_wheel_total_pairs)
    p_wheel_frame_cohesion = 1.0
    exp_wheel_frame_rate = 0.0
    if len(all_wheel_labels_flat) >= 15 and same_wheel_total_pairs >= 20:
        w_scans = np.array([x[0] for x in all_wheel_labels_flat])
        w_frames = np.array([f"{x[1]}|{x[2]}" if (x[1] or x[2]) else "" for x in all_wheel_labels_flat])
        non_empty = w_frames != ""
        # Group indices by scan
        scan_groups = [np.where(w_scans == s)[0] for s in np.unique(w_scans) if np.sum(w_scans == s) >= 2]
        n_w_perm = min(n_perm, 2000)
        null_rates = np.empty(n_w_perm, dtype=np.float64)
        for k in range(n_w_perm):
            shuf_f = rng.permutation(w_frames)
            shuf_ne = shuf_f != ""
            hits = 0
            tot = 0
            for idx in scan_groups:
                cnt_g = len(idx)
                tot += cnt_g * (cnt_g - 1) // 2
                vals = shuf_f[idx]
                ne_vals = vals[shuf_ne[idx]]
                if ne_vals.size >= 2:
                    _, c = np.unique(ne_vals, return_counts=True)
                    hits += int(np.sum(c * (c - 1) // 2))
            null_rates[k] = hits / max(1, tot)
        exp_wheel_frame_rate = float(np.mean(null_rates))
        p_wheel_frame_cohesion = perm_pvalue(obs_same_wheel_frame_rate, null_rates, side="upper")

    # BH FDR over cyclic series smoothness tests
    if cyclic_series:
        cs_qs = bh_fdr([s["p_circular_smoothness"] for s in cyclic_series])
        for s, q in zip(cyclic_series, cs_qs):
            s["q_circular_smoothness"] = round(float(q), 5)

    cyclic_series.sort(key=lambda s: (-int(s["frame_type"] == "medial_slot_permutation"), -s["unique_words"], s["p_circular_smoothness"]))

    # Also store top 4 richest wheels' polar-ordered sample items for diagnostic plate rendering
    wheel_polar_samples: List[Dict[str, Any]] = []
    for sid, items in sorted(by_wheel.items(), key=lambda kv: -len(kv[1]))[:4]:
        cx, cy = wheel_centers.get(sid, (800.0, 900.0))
        pts = []
        for r in items:
            bx, by = _bbox_center(r["bbox"])
            rad = math.hypot(bx - cx, by - cy)
            theta = (math.atan2(by - cy, bx - cx) + 2.0 * math.pi) % (2.0 * math.pi)
            pts.append({
                "word": r["text"],
                "prefix": r["prefix"],
                "root": r["root"],
                "suffix": r["suffix"],
                "bbox": r["bbox"],
                "radius": round(rad, 1),
                "theta_rad": round(theta, 4),
                "theta_deg": round(math.degrees(theta), 1),
                "obj_type": r["nearest_object_type"] or r["context"],
            })
        pts.sort(key=lambda m: (round(m["theta_deg"], 1)))
        # Evenly space up to 16 around circle for clear plate rendering
        step = max(1, len(pts) // 16)
        wheel_polar_samples.append({
            "scan_id": sid,
            "folio": page_meta[sid]["folio"],
            "n_total_tokens": len(pts),
            "n_diag_labels": sum(1 for r in items if r["context"] == "diagram_label"),
            "n_polar_ring": sum(1 for r in items if r["context"] == "polar_ring"),
            "members": pts[::step][:16],
        })

    # Pooled BH FDR across the 5 headline triangulation tests
    headline_tests = [
        {"id": "tri_a_cat_stem_vs_bot_topic", "obs": round(obs_cat_hit_rate, 4), "null": round(float(np.mean(null_cat_rates)), 4), "p": p_tri_a_stem},
        {"id": "tri_a_pigment_match", "obs": round(pigment_match_obs / max(1, pigment_pairs_valid), 4), "null": round(exp_pig_match, 4), "p": p_pigment_match},
        {"id": "tri_b_multi_plant_recipes", "obs": round(obs_multi_plant_frac, 4), "null": round(float(np.mean(null_multi_frac)), 4), "p": p_multi_plant},
        {"id": "tri_b_wheel_stem_in_star", "obs": round(obs_wheel_stem_in_star, 4), "null": round(float(np.mean(null_wheel_rates)), 4), "p": p_wheel_star_upper},
        {"id": "tri_c_wheel_frame_cohesion", "obs": round(obs_same_wheel_frame_rate, 4), "null": round(exp_wheel_frame_rate, 4), "p": p_wheel_frame_cohesion},
    ]
    hq = bh_fdr([t["p"] for t in headline_tests])
    for t, q in zip(headline_tests, hq):
        t["p"] = round(float(t["p"]), 6)
        t["q"] = round(float(q), 6)

    return {
        "n_botanical_pages": len(bot_pages),
        "n_catalog_pages": len(cat_pages),
        "n_wheel_pages": len(wheel_pages),
        "n_starred_pages": len(star_pages),
        "headline_tests_fdr": headline_tests,
        "triangle_a": {
            "n_catalog_label_tokens": len(cat_labels),
            "n_catalog_unique_stems": len(cat_label_unique_stems),
            "stem_hit_rate_vs_bot_topic": round(obs_cat_hit_rate, 4),
            "raw_word_hit_rate_vs_bot": round(obs_cat_raw_hit_rate, 4),
            "inflection_invariance_gain_ratio": round(obs_cat_hit_rate / max(1e-6, obs_cat_raw_hit_rate), 3),
            "null_stem_hit_rate": round(float(np.mean(null_cat_rates)), 4),
            "p_upper": round(p_tri_a_stem, 6),
            "pigment_match_obs": pigment_match_obs,
            "pigment_pairs_valid": pigment_pairs_valid,
            "pigment_match_rate": round(pigment_match_obs / max(1, pigment_pairs_valid), 4),
            "pigment_match_null": round(exp_pig_match, 4),
            "p_pigment_match": round(p_pigment_match, 6),
            "top_token_matches": cat_to_bot_matches[:40],
            "top_page_matches": page_pair_sims[:25],
            "null_hist_sample": [round(float(x), 4) for x in null_cat_rates[:200]],
        },
        "triangle_b": {
            "n_starred_paragraphs": len(para_meta),
            "n_specific_plant_stems": len(specific_plant_stems),
            "multi_plant_para_frac": round(obs_multi_plant_frac, 4),
            "null_multi_plant_frac": round(float(np.mean(null_multi_frac)), 4),
            "p_multi_plant": round(p_multi_plant, 6),
            "mean_plant_stems_per_para": round(obs_mean_plant_stems, 4),
            "null_mean_plant_stems": round(float(np.mean(null_mean_hits)), 4),
            "p_mean_plant_stems": round(p_mean_plant, 6),
            "wheel_stem_in_star_rate": round(obs_wheel_stem_in_star, 4),
            "wheel_raw_in_star_rate": round(obs_wheel_raw_in_star, 4),
            "null_wheel_stem_in_star_rate": round(float(np.mean(null_wheel_rates)), 4),
            "p_wheel_star_upper": round(p_wheel_star_upper, 6),
            "p_wheel_star_lower": round(p_wheel_star_lower, 6),
            "top_multi_plant_recipes": multi_plant_examples[:20],
            "operational_predicates": op_predicates,
            "phase1_cross_check": star_class_note,
            "null_multi_hist_sample": [round(float(x), 4) for x in null_multi_frac[:200]],
        },
        "triangle_c": {
            "n_wheel_label_pairs": same_wheel_total_pairs,
            "same_wheel_frame_match_rate": round(obs_same_wheel_frame_rate, 4),
            "null_frame_match_rate": round(exp_wheel_frame_rate, 4),
            "p_frame_cohesion": round(p_wheel_frame_cohesion, 6),
            "n_cyclic_series": len(cyclic_series),
            "cyclic_series_top": cyclic_series[:24],
            "wheel_polar_samples": wheel_polar_samples,
        },
        "topic_stems_sample": {sid: topic_details[sid][:6] for sid in bot_pages[:20]},
    }


# ---------------------------------------------------------------------------
# Task 3: Featurally Compositional ("Taxonomic Radical") Test
# ---------------------------------------------------------------------------

def _perm_contingency_test(
    groups: np.ndarray,
    features: np.ndarray,
    n_perm: int,
    rng: np.random.Generator,
    page_ids: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Contingency chi2 + Cramer's V with permutation p-value (page-stratified if page_ids given)."""
    u_g, g_idx = np.unique(groups, return_inverse=True)
    u_f, f_idx = np.unique(features, return_inverse=True)
    ng, nf = len(u_g), len(u_f)
    if ng < 2 or nf < 2:
        return {"chi2": 0.0, "cramers_v": 0.0, "p": 1.0, "n": int(len(groups)), "dof": 0}

    obs_tbl = np.zeros((ng, nf), dtype=np.float64)
    np.add.at(obs_tbl, (g_idx, f_idx), 1.0)
    obs_chi2 = fast_chi2_stat(obs_tbl)
    obs_v = cramers_v(obs_tbl)

    # Page-level permutation preserves page auto-correlation!
    if page_ids is not None:
        u_p, p_inv = np.unique(page_ids, return_inverse=True)
        # Map each page to its group label (take mode/first)
        p_group = np.zeros(len(u_p), dtype=np.int64)
        for pi in range(len(u_p)):
            p_group[pi] = g_idx[p_inv == pi][0]
        # Precompute page x feature count matrix for ultra-fast matrix perm!
        pf_mat = np.zeros((len(u_p), nf), dtype=np.float64)
        np.add.at(pf_mat, (p_inv, f_idx), 1.0)
        sim_n = min(n_perm, 5000)
        ge = 0
        null_v = np.empty(sim_n, dtype=np.float64)
        for k in range(sim_n):
            perm_pg = rng.permutation(p_group)
            tbl = np.zeros((ng, nf), dtype=np.float64)
            np.add.at(tbl, perm_pg, pf_mat)
            c2 = fast_chi2_stat(tbl)
            if c2 >= obs_chi2 - 1e-12:
                ge += 1
            null_v[k] = cramers_v(tbl)
        p_val = float((ge + 1) / (sim_n + 1))
        null_mean_v = float(np.mean(null_v))
    else:
        sim_n = min(n_perm, 2000)
        ge = 0
        null_v = np.empty(sim_n, dtype=np.float64)
        for k in range(sim_n):
            perm_g = rng.permutation(g_idx)
            tbl = np.zeros((ng, nf), dtype=np.float64)
            np.add.at(tbl, (perm_g, f_idx), 1.0)
            c2 = fast_chi2_stat(tbl)
            if c2 >= obs_chi2 - 1e-12:
                ge += 1
            null_v[k] = cramers_v(tbl)
        p_val = float((ge + 1) / (sim_n + 1))
        null_mean_v = float(np.mean(null_v))

    return {
        "chi2": round(obs_chi2, 3),
        "dof": int((ng - 1) * (nf - 1)),
        "cramers_v": round(obs_v, 4),
        "null_mean_v": round(null_mean_v, 4),
        "p": round(p_val, 6),
        "n": int(len(groups)),
    }


def run_taxonomic_radical_test(
    records: List[Dict[str, Any]],
    page_meta: Dict[str, Dict[str, Any]],
    alphabet_info: Dict[str, Any],
    n_perm: int = 5000,
    seed: int = 101,
) -> Dict[str, Any]:
    """Test whether root-core graphemes/gallows/CV shapes partition genres, pigments, quills, and object classes."""
    rng = np.random.default_rng(seed)
    vowels = set(alphabet_info["vowels"])
    gallows = set(alphabet_info["gallows"])

    usable = [r for r in records if len(r["root"]) >= 1]
    if len(usable) < 50:
        return {"valid": False, "tests": []}

    root_init = np.array([r["root"][0] for r in usable])
    root_final = np.array([r["root"][-1] for r in usable])
    root_gallows = np.array([
        r["gallows_infix"] if r["gallows_infix"]
        else next((ch for ch in r["root"] if ch in gallows), "no_gallows")
        for r in usable
    ])
    root_cv = np.array([
        "".join("V" if ch in vowels else "C" for ch in r["root"][:4])
        for r in usable
    ])
    root_vowel = np.array([
        next((ch for ch in r["root"] if ch in vowels), "no_vowel")
        for r in usable
    ])

    genres = np.array([r["genre"] for r in usable])
    quills = np.array([r["quill"] for r in usable])
    pigments = np.array([page_meta.get(r["scan_id"], {}).get("dominant_pigment", "ink_only") for r in usable])
    pages = np.array([r["scan_id"] for r in usable])

    # Keep top categories for clean contingency tables
    def keep_top(arr: np.ndarray, k: int) -> np.ndarray:
        top = {v for v, _ in collections.Counter(arr.tolist()).most_common(k)}
        return np.array([v if v in top else "other" for v in arr.tolist()])

    feat_map = {
        "root_initial_char": keep_top(root_init, 14),
        "root_final_char": keep_top(root_final, 14),
        "root_gallows_class": keep_top(root_gallows, 8),
        "root_cv_shape": keep_top(root_cv, 10),
        "root_vowel_nucleus": keep_top(root_vowel, 8),
    }

    tests: List[Dict[str, Any]] = []
    for fname, farr in feat_map.items():
        for dname, darr, use_page in (
            ("visual_genre", genres, True),
            ("dominant_pigment", pigments, True),
            ("quill_cluster", quills, True),
        ):
            res = _perm_contingency_test(darr, farr, n_perm, rng, page_ids=pages if use_page else None)
            tests.append({"feature": fname, "domain": dname, **res})

    # Object-class slice (token-level permutation within diagram labels)
    lbl_idx = [i for i, r in enumerate(usable) if r["context"] == "diagram_label" and r["nearest_object_type"]]
    if len(lbl_idx) >= 30:
        lbl_objs = np.array([usable[i]["nearest_object_type"] for i in lbl_idx])
        for fname, farr in feat_map.items():
            res = _perm_contingency_test(lbl_objs, farr[lbl_idx], n_perm, rng, page_ids=None)
            tests.append({"feature": fname, "domain": "diagram_object_class", **res})

    qs = bh_fdr([t["p"] for t in tests])
    for t, q in zip(tests, qs):
        t["q"] = round(q, 6)
        t["significant_fdr"] = bool(q < 0.05)

    # Top enriched (root_initial_char -> visual_genre) pairs
    enriched_radicals: List[Dict[str, Any]] = []
    g_counts = collections.Counter(genres.tolist())
    r_counts = collections.Counter(root_init.tolist())
    n_tot = len(usable)
    top_chars = [c for c, cnt in r_counts.most_common(18) if cnt >= 50]
    for ch in top_chars:
        ch_mask = root_init == ch
        best_genre = None
        best_fold = 0.0
        best_cnt = 0
        for g, gcnt in g_counts.items():
            obs = int(np.sum(ch_mask & (genres == g)))
            exp = (r_counts[ch] * gcnt) / n_tot
            fold = obs / exp if exp > 0 else 0.0
            if obs >= 15 and fold > best_fold:
                best_fold = fold
                best_genre = g
                best_cnt = obs
        if best_genre:
            enriched_radicals.append({
                "radical_char": ch,
                "total_count": int(r_counts[ch]),
                "top_enriched_genre": best_genre,
                "genre_count": best_cnt,
                "fold_enrichment": round(best_fold, 3),
                "is_gallows": ch in gallows,
                "is_vowel": ch in vowels,
            })
    enriched_radicals.sort(key=lambda x: -x["fold_enrichment"])

    tests.sort(key=lambda t: (t["q"], -t["cramers_v"]))
    return {
        "valid": True,
        "n_tokens_analyzed": n_tot,
        "tests": tests,
        "n_significant_fdr": sum(1 for t in tests if t["significant_fdr"]),
        "enriched_root_initials": enriched_radicals,
    }


# ---------------------------------------------------------------------------
# Task 4: Strict-Internal S207 & Wheel-Center Forensics
# ---------------------------------------------------------------------------

def _measure_patch_ink_optics(rgb: np.ndarray, ink_mask: np.ndarray) -> Dict[str, Any]:
    """Measure hollow-ring local DeltaOD, ink warmth, stroke width, chroma, and topology."""
    if ink_mask.size == 0 or int(ink_mask.sum()) < 8:
        return {
            "ink_pixels": int(ink_mask.sum()),
            "mean_delta_od": 0.0,
            "median_delta_od": 0.0,
            "warmth": 0.0,
            "chroma": 0.0,
            "stroke_width_px": 0.0,
            "comp_count": 0,
            "loop_count": 0,
        }
    f = rgb.astype(np.float64) / 255.0
    lum = 0.2126 * f[:, :, 0] + 0.7152 * f[:, :, 1] + 0.0722 * f[:, :, 2]

    # Hollow 3-10 px local parchment ring (excludes paint/ink halos)
    dil2 = ndimage.binary_dilation(ink_mask, iterations=2)
    dil10 = ndimage.binary_dilation(ink_mask, iterations=10)
    ring = dil10 & (~dil2) & (lum > 0.35)
    if int(ring.sum()) < 20:
        ring = (~ink_mask) & (lum > 0.35)
    local_vellum = float(np.median(lum[ring])) if int(ring.sum()) > 0 else float(np.percentile(lum, 85))
    local_vellum = max(0.08, local_vellum)

    od_vals = -np.log10(np.clip(lum[ink_mask], 1e-3, 1.0) / local_vellum)
    od_vals = np.clip(od_vals, 0.0, 2.0)

    r_m = float(np.mean(f[:, :, 0][ink_mask]))
    g_m = float(np.mean(f[:, :, 1][ink_mask]))
    b_m = float(np.mean(f[:, :, 2][ink_mask]))
    warmth = (r_m - b_m) / (r_m + b_m + 1e-6)
    chroma = float(np.mean(np.max(f[ink_mask], axis=1) - np.min(f[ink_mask], axis=1)))

    # Stroke width from Euclidean distance transform on skeleton
    dist = ndimage.distance_transform_edt(ink_mask)
    skel = skimorph.skeletonize(ink_mask)
    sw_vals = dist[skel] * 2.0 if int(skel.sum()) > 0 else dist[ink_mask] * 1.5
    stroke_width = float(np.median(sw_vals)) if sw_vals.size > 0 else 0.0

    # Connected components & enclosed loops (b1)
    labeled, n_comp = ndimage.label(ink_mask)
    bg_lbl, n_bg = ndimage.label(~ink_mask)
    border_bg = set(bg_lbl[0, :].tolist()) | set(bg_lbl[-1, :].tolist()) | set(bg_lbl[:, 0].tolist()) | set(bg_lbl[:, -1].tolist())
    loops = 0
    for bid in range(1, n_bg + 1):
        if bid not in border_bg:
            area = int(np.sum(bg_lbl == bid))
            if 3 <= area <= 1500:
                loops += 1

    return {
        "ink_pixels": int(ink_mask.sum()),
        "mean_delta_od": round(float(np.mean(od_vals)), 4),
        "median_delta_od": round(float(np.median(od_vals)), 4),
        "warmth": round(warmth, 4),
        "chroma": round(chroma, 4),
        "stroke_width_px": round(stroke_width, 3),
        "comp_count": int(n_comp),
        "loop_count": int(loops),
    }


def _extract_dark_ink_mask(rgb: np.ndarray, k_std: float = 1.4, min_drop: float = 0.06, max_chroma: float = 0.28) -> np.ndarray:
    """Extract neutral dark handwriting ink relative to local smoothed background."""
    f = rgb.astype(np.float64) / 255.0
    lum = 0.2126 * f[:, :, 0] + 0.7152 * f[:, :, 1] + 0.0722 * f[:, :, 2]
    chroma = np.max(f, axis=2) - np.min(f, axis=2)
    bg = ndimage.gaussian_filter(lum, sigma=18)
    drop = bg - lum
    # Reject dark border smudges via reasonable threshold
    mad = float(np.median(np.abs(drop - np.median(drop)))) + 1e-4
    thr = max(min_drop, k_std * 1.4826 * mad)
    mask = (drop > thr) & (chroma < max_chroma)
    mask = skimorph.remove_small_objects(mask, max_size=4)
    return mask


def _crop_to_24(mask: np.ndarray) -> np.ndarray:
    """Tight-crop binary glyph mask and center-pad into 24x24 float32 bitmap."""
    ys, xs = np.where(mask)
    if ys.size == 0:
        return np.zeros((24, 24), dtype=np.float32)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    sub = mask[y0:y1, x0:x1].astype(np.uint8) * 255
    im = Image.fromarray(sub)
    h, w = sub.shape
    scale = 20.0 / max(1, h, w)
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    im = im.resize((nw, nh), Image.Resampling.BILINEAR)
    canvas = np.zeros((24, 24), dtype=np.float32)
    ox = (24 - nw) // 2
    oy = (24 - nh) // 2
    canvas[oy:oy + nh, ox:ox + nw] = np.asarray(im, dtype=np.float32) / 255.0
    return canvas


def _detect_plus_positions(mask: np.ndarray) -> List[int]:
    """Detect '+' cross delimiters inside an S207 horizontal line mask via template response."""
    h, w = mask.shape
    if h < 10 or w < 20:
        return []
    # Build crisp cross kernel
    k = max(9, min(21, (h // 3) * 2 + 1))
    mid = k // 2
    vert = np.zeros((k, k), dtype=np.float32)
    vert[:, max(0, mid - 1):min(k, mid + 2)] = 1.0
    horiz = np.zeros((k, k), dtype=np.float32)
    horiz[max(0, mid - 1):min(k, mid + 2), :] = 1.0

    mf = mask.astype(np.float32)
    v_resp = ndimage.convolve(mf, vert / vert.sum(), mode="constant")
    h_resp = ndimage.convolve(mf, horiz / horiz.sum(), mode="constant")
    # Also penalize excess ink in the 4 diagonal corners (distinguishes '+' from solid blobs!)
    diag = np.zeros((k, k), dtype=np.float32)
    diag[:max(1, mid - 2), :max(1, mid - 2)] = 1.0
    diag[:max(1, mid - 2), min(k, mid + 3):] = 1.0
    diag[min(k, mid + 3):, :max(1, mid - 2)] = 1.0
    diag[min(k, mid + 3):, min(k, mid + 3):] = 1.0
    d_resp = ndimage.convolve(mf, diag / max(1.0, diag.sum()), mode="constant")

    score = np.minimum(v_resp, h_resp) - 0.65 * d_resp
    col_score = score.max(axis=0)
    # Peak picking with minimum spacing 38 px & strict isolation around cross arms
    peaks: List[int] = []
    thr = max(0.30, float(np.percentile(col_score, 95)) * 0.78)
    cand_x = np.argsort(col_score)[::-1]
    for x in cand_x:
        if col_score[x] < thr:
            break
        if all(abs(int(x) - p) >= 38 for p in peaks):
            # Ensure vertical span is modest (cross, not tall marginal line)
            col_ink = np.where(mask[:, max(0, x - 3):min(w, x + 4)].any(axis=1))[0]
            if col_ink.size >= 6 and (col_ink[-1] - col_ink[0]) <= h * 0.85:
                # Reject connected wide cursive strokes: check blank flank density
                l_flank = mask[:, max(0, x - 14):max(0, x - 7)]
                r_flank = mask[:, min(w, x + 8):min(w, x + 15)]
                flank_dens = 0.5 * (
                    float(l_flank.mean()) if l_flank.size else 0.0
                ) + 0.5 * (
                    float(r_flank.mean()) if r_flank.size else 0.0
                )
                if flank_dens <= 0.14:
                    peaks.append(int(x))
    peaks.sort()
    return peaks


def _detect_wheel_center_word(
    rgb: np.ndarray,
    center_xy: Tuple[float, float],
    search_r: int,
    label: str,
) -> Optional[Dict[str, Any]]:
    """Detect the small dark-ink inscription inside a wheel's central medallion."""
    H, W = rgb.shape[:2]
    cx, cy = int(round(center_xy[0])), int(round(center_xy[1]))
    x0 = max(0, cx - search_r)
    x1 = min(W, cx + search_r)
    y0 = max(0, cy - search_r)
    y1 = min(H, cy + search_r)
    sub = rgb[y0:y1, x0:x1]
    mask = _extract_dark_ink_mask(sub, k_std=1.8, min_drop=0.075, max_chroma=0.22)

    # Reject large emblem contours (fish, quadruped, seated figure)
    lbl, n = ndimage.label(ndimage.binary_dilation(mask, iterations=1))
    keep = np.zeros_like(mask)
    for i in range(1, n + 1):
        ys, xs = np.where(lbl == i)
        if ys.size == 0:
            continue
        bh = int(ys.max() - ys.min() + 1)
        bw = int(xs.max() - xs.min() + 1)
        if 8 <= bh <= 48 and 18 <= bw <= 165 and bw / max(1, bh) >= 1.25:
            # Prefer compact horizontal word shapes near the center
            area_fill = float(np.sum(mask[lbl == i])) / max(1, bh * bw)
            if 0.08 <= area_fill <= 0.45:
                keep |= (lbl == i) & mask

    # Merge tight characters horizontally into word candidates
    horiz = ndimage.binary_dilation(keep, structure=np.ones((3, 13), dtype=bool))
    wlbl, nw = ndimage.label(horiz)
    cands = []
    for i in range(1, nw + 1):
        ys, xs = np.where((wlbl == i) & keep)
        if ys.size < 25:
            continue
        bh = int(ys.max() - ys.min() + 1)
        bw = int(xs.max() - xs.min() + 1)
        if 10 <= bh <= 44 and 32 <= bw <= 160 and bw / max(1, bh) >= 1.6:
            cx_w = float(xs.mean())
            cy_w = float(ys.mean())
            dist_c = math.hypot(cx_w - (cx - x0), cy_w - (cy - y0))
            # Score balances proximity to medallion center with crisp high-contrast ink density
            patch_lum = 0.2126 * sub[ys, xs, 0] + 0.7152 * sub[ys, xs, 1] + 0.0722 * sub[ys, xs, 2]
            darkness = max(0.0, 175.0 - float(np.mean(patch_lum)))
            n_ink = float(ys.size)
            score = dist_c - 0.18 * bw - 0.45 * darkness - 0.05 * n_ink
            cands.append((score, int(xs.min()), int(ys.min()), bw, bh))
    if not cands:
        # Fallback: locate tightest ink cluster in medallion lower/middle strip
        sub_mask = keep
        if int(sub_mask.sum()) >= 20:
            ys, xs = np.where(sub_mask)
            bx, by = int(xs.min()), int(ys.min())
            bw, bh = int(xs.max() - bx + 1), int(ys.max() - by + 1)
            cands.append((0.0, bx, by, bw, bh))
    if not cands:
        return None
    cands.sort(key=lambda t: t[0])
    _, bx, by, bw, bh = cands[0]
    pad = 8
    ax0 = max(0, x0 + bx - pad)
    ay0 = max(0, y0 + by - pad)
    ax1 = min(W, x0 + bx + bw + pad)
    ay1 = min(H, y0 + by + bh + pad)
    crop_rgb = rgb[ay0:ay1, ax0:ax1]
    crop_mask = _extract_dark_ink_mask(crop_rgb, k_std=1.5, min_drop=0.065, max_chroma=0.25)
    optics = _measure_patch_ink_optics(crop_rgb, crop_mask)
    return {
        "label": label,
        "bbox": [int(ax0), int(ay0), int(ax1 - ax0), int(ay1 - ay0)],
        "medallion_bbox": [int(x0), int(y0), int(x1 - x0), int(y1 - y0)],
        "aspect_ratio": round(bw / max(1, bh), 3),
        "height_px": int(bh),
        "width_px": int(bw),
        **optics,
    }


def _find_dual_wheel_centers_s132(rgb: np.ndarray) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """Estimate left and right wheel centers on landscape foldout S132 via radial edge accumulation."""
    H, W = rgb.shape[:2]
    gray = np.mean(rgb.astype(np.float32), axis=2)
    ds = 4
    g_small = gray[::ds, ::ds]
    edges = np.hypot(ndimage.sobel(g_small, axis=0), ndimage.sobel(g_small, axis=1))
    # Left wheel medallion sits around ~[0.34..0.44]*W, [0.45..0.56]*H; right wheel around ~[0.71..0.81]*W, [0.40..0.52]*H
    centers = []
    for (x_lo, x_hi), (y_lo, y_hi) in (
        ((int(W * 0.34), int(W * 0.44)), (int(H * 0.45), int(H * 0.56))),
        ((int(W * 0.71), int(W * 0.82)), (int(H * 0.40), int(H * 0.52))),
    ):
        best_score = -1.0
        best_pt = ((x_lo + x_hi) * 0.5, (y_lo + y_hi) * 0.5)
        for cx in range(x_lo, x_hi, 12):
            for cy in range(y_lo, y_hi, 12):
                scx, scy = cx / ds, cy / ds
                acc = 0.0
                # Stronger weight on inner medallion border + inner ring circles
                for rr in (22, 32, 46, 62):
                    thetas = np.linspace(0, 2 * math.pi, 48, endpoint=False)
                    xs = np.clip((scx + rr * np.cos(thetas)).astype(int), 0, edges.shape[1] - 1)
                    ys = np.clip((scy + rr * np.sin(thetas)).astype(int), 0, edges.shape[0] - 1)
                    acc += float(np.mean(edges[ys, xs]))
                if acc > best_score:
                    best_score = acc
                    best_pt = (float(cx), float(cy))
        centers.append(best_pt)
    return centers[0], centers[1]


def _collect_primary_reference_optics(records: List[Dict[str, Any]], max_words: int = 120) -> Dict[str, Any]:
    """Measure primary-script optical baseline from clean word bboxes across main codex pages."""
    dod_vals: List[float] = []
    warm_vals: List[float] = []
    sw_vals: List[float] = []
    h_vals: List[float] = []
    chr_vals: List[float] = []
    proto_crops: List[Tuple[str, np.ndarray]] = []
    by_scan: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in records:
        if r["scan_id"] in PRIMARY_OPTICAL_REFS and r["context"] == "paragraph" and r["bbox"][2] >= 25 and r["bbox"][3] >= 12:
            by_scan[r["scan_id"]].append(r)

    count = 0
    for sid in PRIMARY_OPTICAL_REFS:
        sp = SCANS_DIR / f"{sid}.jpg"
        if not sp.exists():
            continue
        rgb = np.asarray(Image.open(sp).convert("RGB"))
        H, W = rgb.shape[:2]
        cand = by_scan.get(sid, [])[:20]
        for r in cand:
            x, y, w, h = r["bbox"]
            x0, y0 = max(0, x - 4), max(0, y - 4)
            x1, y1 = min(W, x + w + 4), min(H, y + h + 4)
            if x1 - x0 < 15 or y1 - y0 < 10:
                continue
            crop = rgb[y0:y1, x0:x1]
            mask = _extract_dark_ink_mask(crop, k_std=1.4, min_drop=0.06, max_chroma=0.25)
            if int(mask.sum()) < 15:
                continue
            op = _measure_patch_ink_optics(crop, mask)
            if op["mean_delta_od"] > 0.02:
                dod_vals.append(op["mean_delta_od"])
                warm_vals.append(op["warmth"])
                sw_vals.append(op["stroke_width_px"])
                h_vals.append(float(h))
                chr_vals.append(op["chroma"])
                count += 1
                # Collect isolated tall/single-letter-ish components for bitmap similarity baseline
                if len(proto_crops) < 80:
                    lbl, nc = ndimage.label(mask)
                    for ci in range(1, min(nc + 1, 5)):
                        ys, xs = np.where(lbl == ci)
                        if ys.size >= 15 and (xs.max() - xs.min() + 1) <= 32:
                            proto_crops.append((r["text"][0], _crop_to_24(lbl == ci)))
            if count >= max_words:
                break
        if count >= max_words:
            break

    return {
        "n_words_sampled": len(dod_vals),
        "delta_od_vals": dod_vals,
        "warmth_vals": warm_vals,
        "stroke_width_vals": sw_vals,
        "height_vals": h_vals,
        "chroma_vals": chr_vals,
        "proto_crops": proto_crops,
        "summary": {
            "mean_delta_od": round(_safe_mean(dod_vals), 4),
            "std_delta_od": round(float(np.std(dod_vals)) if dod_vals else 0.0, 4),
            "mean_warmth": round(_safe_mean(warm_vals), 4),
            "std_warmth": round(float(np.std(warm_vals)) if warm_vals else 0.0, 4),
            "mean_stroke_width_px": round(_safe_mean(sw_vals), 3),
            "std_stroke_width_px": round(float(np.std(sw_vals)) if sw_vals else 0.0, 3),
            "mean_height_px": round(_safe_mean(h_vals), 2),
            "mean_chroma": round(_safe_mean(chr_vals), 4),
        },
    }


def _bitmap_similarity_vs_primary(
    target_mask: np.ndarray,
    primary_crops: List[Tuple[str, np.ndarray]],
) -> Dict[str, Any]:
    """Compare segmented character components against primary-hand 24x24 normalized glyph crops."""
    if not primary_crops or int(target_mask.sum()) < 10:
        return {"n_target_chars": 0, "mean_max_cosine": 0.0, "primary_self_max_cosine": 0.0, "similarity_ratio_vs_primary": 0.0, "top_matches": []}

    # Build primary matrix (M x 576)
    pmat = np.stack([b.ravel() for _, b in primary_crops], axis=0)
    pnorm = np.linalg.norm(pmat, axis=1, keepdims=True) + 1e-8
    pmat_n = pmat / pnorm

    # Extract connected components from target mask
    lbl, n = ndimage.label(target_mask)
    target_vecs = []
    for i in range(1, n + 1):
        ys, xs = np.where(lbl == i)
        if ys.size < 14:
            continue
        bh = int(ys.max() - ys.min() + 1)
        bw = int(xs.max() - xs.min() + 1)
        if bh < 7 or bw < 4 or bw > 45:
            continue
        bm = _crop_to_24(lbl == i).ravel()
        bn = float(np.linalg.norm(bm))
        if bn > 1e-6:
            target_vecs.append(bm / bn)
    if not target_vecs:
        return {"n_target_chars": 0, "mean_max_cosine": 0.0, "null_mean_max_cosine": 0.0, "top_matches": []}

    tmat = np.stack(target_vecs, axis=0)
    sims = tmat @ pmat_n.T  # (N_target, M_primary)
    max_sims = sims.max(axis=1)
    best_idx = sims.argmax(axis=1)

    # Primary-vs-primary leave-one-out self-similarity benchmark
    self_sims = pmat_n @ pmat_n.T
    np.fill_diagonal(self_sims, -1.0)
    self_max = float(np.mean(self_sims.max(axis=1)))

    return {
        "n_target_chars": len(target_vecs),
        "mean_max_cosine": round(float(np.mean(max_sims)), 4),
        "primary_self_max_cosine": round(self_max, 4),
        "similarity_ratio_vs_primary": round(float(np.mean(max_sims)) / max(1e-6, self_max), 4),
        "top_matched_primary_initials": [primary_crops[int(bi)][0] for bi in best_idx[:10]],
        "char_max_cosines": [round(float(v), 3) for v in max_sims[:20]],
    }


def run_s207_and_wheel_center_forensics(
    records: List[Dict[str, Any]],
    page_meta: Dict[str, Dict[str, Any]],
    chronometry: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Strictly internal optical, structural, and visual-shape forensics on S207 & wheel centers."""
    prim = _collect_primary_reference_optics(records)
    out: Dict[str, Any] = {
        "method_note": "Strictly internal pixel-level optical & visual-shape comparison; zero external language dictionaries or translations.",
        "primary_reference": prim["summary"],
        "primary_n_words": prim["n_words_sampled"],
        "s207": None,
        "wheel_centers": [],
    }

    # -------- S207 (116v) Top Inscription Block --------
    s207_path = SCANS_DIR / "S207.jpg"
    if s207_path.exists():
        rgb = np.asarray(Image.open(s207_path).convert("RGB"))
        H, W = rgb.shape[:2]
        # Top inscription band observed directly on S207.jpg (below top fold shadow, x: 315..1125, y: 98..340)
        rx0, ry0, rx1, ry1 = int(W * 0.22), int(H * 0.050), int(W * 0.77), int(H * 0.172)
        roi = rgb[ry0:ry1, rx0:rx1]
        roi_mask = _extract_dark_ink_mask(roi, k_std=1.65, min_drop=0.068, max_chroma=0.26)
        # Suppress solid wormholes/tears (very dark dense blobs) and horizontal parchment fold lines
        lum_roi = 0.2126 * roi[:, :, 0] + 0.7152 * roi[:, :, 1] + 0.0722 * roi[:, :, 2]
        blob_lbl, n_bl = ndimage.label(roi_mask)
        clean_mask = roi_mask.copy()
        for bi in range(1, n_bl + 1):
            bm = blob_lbl == bi
            ys, xs = np.where(bm)
            if ys.size >= 35:
                bh, bw = int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1)
                fill = ys.size / max(1, bh * bw)
                if (fill > 0.58 and float(lum_roi[bm].mean()) < 90.0) or float(lum_roi[bm].mean()) < 52.0:
                    clean_mask[bm] = False
        raw_row = clean_mask.sum(axis=1)
        for yy in range(clean_mask.shape[0]):
            if raw_row[yy] > clean_mask.shape[1] * 0.42:
                clean_mask[yy, :] = False
        # Clean stray vertical binding crease noise & speckles
        clean_mask = skimorph.remove_small_objects(clean_mask, max_size=5)
        roi_mask = clean_mask
        row_proj = roi_mask.sum(axis=1)
        row_sm = ndimage.gaussian_filter1d(row_proj.astype(np.float64), sigma=2.0)

        # Find the 4 horizontal text line bands using local peaks & valleys
        # Restrict threshold to separate the two closely spaced '+' lines (y~185..228 and y~232..268)
        line_bands: List[Tuple[int, int]] = []
        thr = max(14.0, float(np.percentile(row_sm, 58)) * 0.92)
        in_band = False
        b_start = 0
        for y in range(len(row_sm)):
            if row_sm[y] >= thr and not in_band:
                in_band = True
                b_start = y
            elif row_sm[y] < thr and in_band:
                in_band = False
                if y - b_start >= 10:
                    line_bands.append((b_start, y))
        if in_band and len(row_sm) - b_start >= 10:
            line_bands.append((b_start, len(row_sm)))

        # Split any tall merged double-line band (> 58 px) at its deepest internal horizontal valley
        split_bands: List[Tuple[int, int]] = []
        for by0, by1 in line_bands:
            if by1 - by0 > 58:
                mid_lo = by0 + (by1 - by0) // 4
                mid_hi = by1 - (by1 - by0) // 4
                vy = mid_lo + int(np.argmin(row_sm[mid_lo:mid_hi]))
                split_bands.append((by0, vy - 1))
                split_bands.append((vy + 1, by1))
            else:
                split_bands.append((by0, by1))
        line_bands = split_bands

        if len(line_bands) > 4:
            line_bands = sorted(
                sorted(line_bands, key=lambda b: float(row_proj[b[0]:b[1]].sum()), reverse=True)[:4],
                key=lambda b: b[0],
            )

        s207_lines: List[Dict[str, Any]] = []
        plus_segments_all: List[Dict[str, Any]] = []
        all_s207_dod: List[float] = []
        all_s207_warm: List[float] = []
        all_s207_sw: List[float] = []

        for lidx, (ly0, ly1) in enumerate(line_bands[:5], 1):
            pad_y = 6
            py0 = max(0, ly0 - pad_y)
            py1 = min(roi.shape[0], ly1 + pad_y)
            lm = roi_mask[py0:py1, :]
            col_ink = np.where(lm.any(axis=0))[0]
            if col_ink.size < 20:
                continue
            lx0, lx1 = int(col_ink[0]), int(col_ink[-1]) + 1
            lrgb = roi[py0:py1, lx0:lx1]
            lmask = roi_mask[py0:py1, lx0:lx1]
            op = _measure_patch_ink_optics(lrgb, lmask)
            bm_sim = _bitmap_similarity_vs_primary(lmask, prim["proto_crops"])

            # Detect '+' cross delimiters on lines 2 & 3 (plus any line with >=2 clear crosses)
            plus_xs = _detect_plus_positions(lmask) if lidx in (2, 3) else []
            segs = []
            if len(plus_xs) >= 2:
                bounds = [0] + plus_xs + [lmask.shape[1]]
                for si in range(len(bounds) - 1):
                    sx0 = bounds[si] + (8 if si > 0 else 0)
                    sx1 = bounds[si + 1] - (8 if si + 1 < len(bounds) - 1 else 0)
                    if sx1 - sx0 < 12:
                        continue
                    sm = lmask[:, sx0:sx1]
                    s_rgb = lrgb[:, sx0:sx1]
                    if int(sm.sum()) < 12:
                        continue
                    sop = _measure_patch_ink_optics(s_rgb, sm)
                    all_s207_dod.append(sop["mean_delta_od"])
                    all_s207_warm.append(sop["warmth"])
                    all_s207_sw.append(sop["stroke_width_px"])
                    seg_obj = {
                        "line_idx": lidx,
                        "seg_idx": len(segs) + 1,
                        "bbox": [int(rx0 + lx0 + sx0), int(ry0 + py0), int(sx1 - sx0), int(py1 - py0)],
                        "width_px": int(sx1 - sx0),
                        "height_px": int(py1 - py0),
                        "n_components": sop["comp_count"],
                        "loop_count": sop["loop_count"],
                        "mean_delta_od": sop["mean_delta_od"],
                        "warmth": sop["warmth"],
                        "stroke_width_px": sop["stroke_width_px"],
                    }
                    segs.append(seg_obj)
                    plus_segments_all.append(seg_obj)
            else:
                # Word-level optical sampling using horizontal projection valleys
                col_s = lmask.sum(axis=0)
                in_w = False
                ws = 0
                for xx in range(len(col_s)):
                    if col_s[xx] > 0 and not in_w:
                        in_w = True
                        ws = xx
                    elif col_s[xx] == 0 and in_w:
                        if xx - ws >= 14:
                            wop = _measure_patch_ink_optics(lrgb[:, ws:xx], lmask[:, ws:xx])
                            all_s207_dod.append(wop["mean_delta_od"])
                            all_s207_warm.append(wop["warmth"])
                            all_s207_sw.append(wop["stroke_width_px"])
                        in_w = False

            s207_lines.append({
                "line_idx": lidx,
                "bbox": [int(rx0 + lx0), int(ry0 + py0), int(lx1 - lx0), int(py1 - py0)],
                "n_plus_delimiters": len(plus_xs),
                "plus_x_coords": [int(rx0 + lx0 + px) for px in plus_xs],
                "n_plus_segments": len(segs),
                "segments": segs,
                "optics": op,
                "visual_similarity_to_primary": bm_sim,
            })

        # Statistical comparison: S207 vs primary hand
        def mw_cmp(a: List[float], b: List[float]) -> Dict[str, Any]:
            if len(a) < 3 or len(b) < 3:
                return {"mean_s207": round(_safe_mean(a), 4), "mean_primary": round(_safe_mean(b), 4), "cohens_d": 0.0, "p": 1.0}
            u_stat, p_val = stats.mannwhitneyu(a, b, alternative="two-sided")
            return {
                "mean_s207": round(_safe_mean(a), 4),
                "mean_primary": round(_safe_mean(b), 4),
                "cohens_d": round(_cohens_d(a, b), 3),
                "p": round(float(p_val), 6),
            }

        out["s207"] = {
            "scan_id": "S207",
            "folio": page_meta.get("S207", {}).get("folio", "116v"),
            "roi_bbox": [rx0, ry0, rx1 - rx0, ry1 - ry0],
            "n_lines_detected": len(s207_lines),
            "n_plus_segments_total": len(plus_segments_all),
            "lines": s207_lines,
            "optical_vs_primary": {
                "delta_od": mw_cmp(all_s207_dod, prim["delta_od_vals"]),
                "warmth": mw_cmp(all_s207_warm, prim["warmth_vals"]),
                "stroke_width_px": mw_cmp(all_s207_sw, prim["stroke_width_vals"]),
            },
            "summary_note": (
                f"Detected {len(s207_lines)} inscription lines and {len(plus_segments_all)} '+'-delimited segments "
                f"in S207 upper block; mean glyph similarity to primary alphabet is compared against primary self-similarity baseline."
            ),
        }

    # -------- Wheel-Center Short Inscriptions (S128, S129, S132 L & R) --------
    wc_centers = _get_wheel_centers(WHEEL_CENTER_SCANS, page_meta, chronometry)
    for sid in ("S128", "S129"):
        sp = SCANS_DIR / f"{sid}.jpg"
        if not sp.exists():
            continue
        rgb = np.asarray(Image.open(sp).convert("RGB"))
        cx, cy = wc_centers[sid]
        res = _detect_wheel_center_word(rgb, (cx, cy), search_r=220, label=f"{sid}_center")
        if res:
            x, y, w, h = res["bbox"]
            cmask = _extract_dark_ink_mask(rgb[y:y + h, x:x + w], k_std=1.5, min_drop=0.065, max_chroma=0.25)
            res["scan_id"] = sid
            res["visual_similarity_to_primary"] = _bitmap_similarity_vs_primary(cmask, prim["proto_crops"])
            res["delta_od_diff_vs_primary"] = round(res["mean_delta_od"] - prim["summary"]["mean_delta_od"], 4)
            res["warmth_diff_vs_primary"] = round(res["warmth"] - prim["summary"]["mean_warmth"], 4)
            res["stroke_width_diff_vs_primary"] = round(res["stroke_width_px"] - prim["summary"]["mean_stroke_width_px"], 3)
            out["wheel_centers"].append(res)

    s132_path = SCANS_DIR / "S132.jpg"
    if s132_path.exists():
        rgb132 = np.asarray(Image.open(s132_path).convert("RGB"))
        lc, rc = _find_dual_wheel_centers_s132(rgb132)
        for tag, pt in (("S132_left_center", lc), ("S132_right_center", rc)):
            res = _detect_wheel_center_word(rgb132, pt, search_r=175, label=tag)
            if res:
                x, y, w, h = res["bbox"]
                cmask = _extract_dark_ink_mask(rgb132[y:y + h, x:x + w], k_std=1.5, min_drop=0.065, max_chroma=0.25)
                res["scan_id"] = "S132"
                res["visual_similarity_to_primary"] = _bitmap_similarity_vs_primary(cmask, prim["proto_crops"])
                res["delta_od_diff_vs_primary"] = round(res["mean_delta_od"] - prim["summary"]["mean_delta_od"], 4)
                res["warmth_diff_vs_primary"] = round(res["warmth"] - prim["summary"]["mean_warmth"], 4)
                res["stroke_width_diff_vs_primary"] = round(res["stroke_width_px"] - prim["summary"]["mean_stroke_width_px"], 3)
                out["wheel_centers"].append(res)

    return out


# ---------------------------------------------------------------------------
# Task 5: Strict Confidence-Graded Semantic Dictionary (Tier 1 / 2 / 3)
# ---------------------------------------------------------------------------

def _dominant_genre_label(genre_counts: collections.Counter) -> Tuple[str, float]:
    total = sum(genre_counts.values())
    if total == 0:
        return ("unknown", 0.0)
    g, c = genre_counts.most_common(1)[0]
    return (g, round(c / total, 4))


def _grade_entry(
    form: str,
    slot: str,
    recs: List[Dict[str, Any]],
    total_tokens: int,
    sig_obj_by_key: Dict[Tuple[str, str], Dict[str, Any]],
    sig_pig_by_key: Dict[Tuple[str, str], Dict[str, Any]],
    cyclic_hits_by_pfx_sfx: Dict[Tuple[str, str], List[Dict[str, Any]]],
    taxon_info: Dict[str, Any],
    stem_bot_map: Dict[str, List[str]],
    multi_plant_stems: set,
    op_pred_stems: set,
    n_perm: int,
    rng: np.random.Generator,
    baselines: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    freq = len(recs)
    pages = sorted({r["scan_id"] for r in recs})
    g_cnt = collections.Counter(r["genre"] for r in recs)
    dom_genre, dom_share = _dominant_genre_label(g_cnt)
    ctx_cnt = collections.Counter(r["context"] for r in recs)
    pos_cnt = collections.Counter(r["pos_id"] for r in recs if r["pos_id"])
    dom_pos = pos_cnt.most_common(1)[0][0] if pos_cnt else None
    dom_pos_title = next((r["pos_title"] for r in recs if r["pos_id"] == dom_pos and r["pos_title"]), None) if dom_pos else None

    line_init_rate = sum(1 for r in recs if r["pos_in_line"] == 0) / max(1, freq)
    line_final_rate = sum(1 for r in recs if r["pos_in_line"] >= r["line_len"] - 1) / max(1, freq)
    para_init_rate = sum(1 for r in recs if r["is_para_init"]) / max(1, freq)
    label_rate = sum(1 for r in recs if r["context"] == "diagram_label") / max(1, freq)

    obj_hit = sig_obj_by_key.get((slot, form))
    pig_hit = sig_pig_by_key.get((slot, form))
    wheel_hit = None
    if slot == "prefix":
        for (p, s), sers in cyclic_hits_by_pfx_sfx.items():
            if p == form:
                wheel_hit = sers[0]
                break
    elif slot == "suffix":
        for (p, s), sers in cyclic_hits_by_pfx_sfx.items():
            if s == form:
                wheel_hit = sers[0]
                break

    # Compute structural locking test (para_init / line_init / line_final / label_rate)
    tier = "Tier 3"
    gloss = ""
    evidence: Dict[str, Any] = {}

    if obj_hit and obj_hit["q_upper"] < 0.05:
        tier = "Tier 1"
        gloss = f"{obj_hit['object_class'].replace('_', ' ').title()}-anchored {slot} ({obj_hit['fold_enrichment']:.2f}× enrichment)"
        evidence = {
            "anchor_type": "object_class_enrichment",
            "object_class": obj_hit["object_class"],
            "obs_count": obj_hit["obs_count"],
            "expected": obj_hit["expected"],
            "fold_enrichment": obj_hit["fold_enrichment"],
            "log2_or": obj_hit["log2_or"],
            "p": obj_hit["p_upper"],
            "q": obj_hit["q_upper"],
            "examples": obj_hit["examples"][:3],
        }
    elif pig_hit and pig_hit["q_upper"] < 0.05:
        tier = "Tier 1"
        gloss = f"{pig_hit['trait_value'].title()}-pigment anchored {slot} ({pig_hit['fold_enrichment']:.2f}× enrichment)"
        evidence = {
            "anchor_type": "visual_pigment_enrichment",
            "trait_value": pig_hit["trait_value"],
            "obs_count": pig_hit["obs_count"],
            "expected": pig_hit["expected"],
            "fold_enrichment": pig_hit["fold_enrichment"],
            "log2_or": pig_hit["log2_or"],
            "p": pig_hit["p_upper"],
            "q": pig_hit["q_upper"],
        }
    elif wheel_hit and wheel_hit.get("q_circular_smoothness", 1.0) < 0.05 and wheel_hit.get("unique_words", 0) >= 4:
        tier = "Tier 1"
        gloss = f"Radial-wheel positional frame {slot} (cycle on {wheel_hit['scan_id']}, n={wheel_hit['unique_words']})"
        evidence = {
            "anchor_type": "radial_wheel_cyclic_frame",
            "scan_id": wheel_hit["scan_id"],
            "n_members": wheel_hit["unique_words"],
            "p": wheel_hit["p_circular_smoothness"],
            "q": wheel_hit["q_circular_smoothness"],
        }
    else:
        # Check Tier 2: proven grammatical / distributional structural lock (p < 0.01)
        # ALL null baselines computed empirically from the full corpus!
        bl = baselines or {}
        b_pi = min(0.95, max(1e-4, float(bl.get("para_init", 0.025))))
        b_li = min(0.95, max(1e-4, float(bl.get("line_init", 0.183))))
        b_lf = min(0.95, max(1e-4, float(bl.get("line_final", 0.183))))
        b_dl = min(0.95, max(1e-4, float(bl.get("diagram_label", 0.0062))))
        b_body = min(0.9999, max(0.01, 1.0 - b_dl))
        genre_bl = bl.get("genre_rates") or {}

        p_lock = 1.0
        lock_name = ""
        lock_rate = 0.0
        lock_base = 0.0
        if slot != "root" and freq >= 20:
            if para_init_rate > b_pi * 1.5:
                p_t = float(stats.binomtest(sum(1 for r in recs if r["is_para_init"]), freq, b_pi, alternative="greater").pvalue)
                if p_t < p_lock:
                    p_lock = p_t
                    lock_name = "para_initial_header"
                    lock_rate = para_init_rate
                    lock_base = b_pi
            if line_init_rate > b_li * 1.25:
                p_t = float(stats.binomtest(sum(1 for r in recs if r["pos_in_line"] == 0), freq, b_li, alternative="greater").pvalue)
                if p_t < p_lock:
                    p_lock = p_t
                    lock_name = "line_initial_slot"
                    lock_rate = line_init_rate
                    lock_base = b_li
            if line_final_rate > b_lf * 1.25:
                p_t = float(stats.binomtest(sum(1 for r in recs if r["pos_in_line"] >= r["line_len"] - 1), freq, b_lf, alternative="greater").pvalue)
                if p_t < p_lock:
                    p_lock = p_t
                    lock_name = "line_final_cadence"
                    lock_rate = line_final_rate
                    lock_base = b_lf
            if label_rate > max(0.05, b_dl * 2.5):
                p_t = float(stats.binomtest(sum(1 for r in recs if r["context"] == "diagram_label"), freq, b_dl, alternative="greater").pvalue)
                if p_t < p_lock:
                    p_lock = p_t
                    lock_name = "diagram_label_citation"
                    lock_rate = label_rate
                    lock_base = b_dl
        elif slot == "root" and freq >= 15:
            # Genre concentration lock tested against ACTUAL empirical corpus genre share
            dom_cnt = g_cnt.most_common(1)[0][1]
            expected_g = min(0.95, max(1e-4, float(genre_bl.get(dom_genre, 0.20))))
            p_g = float(stats.binomtest(dom_cnt, freq, expected_g, alternative="greater").pvalue)
            if p_g < 0.005 and dom_share >= expected_g + 0.12:
                p_lock = p_g
                lock_name = f"genre_lock_{dom_genre}"
                lock_rate = dom_share
                lock_base = expected_g
            # Check structural slot lock for roots as well (para-init / line-init / line-final / diagram-label)
            if p_lock >= 0.01 and line_init_rate > b_li * 1.35:
                p_t = float(stats.binomtest(sum(1 for r in recs if r["pos_in_line"] == 0), freq, b_li, alternative="greater").pvalue)
                if p_t < 0.005:
                    p_lock = p_t
                    lock_name = "line_initial_slot"
                    lock_rate = line_init_rate
                    lock_base = b_li
            if p_lock >= 0.01 and line_final_rate > b_lf * 1.35:
                p_t = float(stats.binomtest(sum(1 for r in recs if r["pos_in_line"] >= r["line_len"] - 1), freq, b_lf, alternative="greater").pvalue)
                if p_t < 0.005:
                    p_lock = p_t
                    lock_name = "line_final_cadence"
                    lock_rate = line_final_rate
                    lock_base = b_lf
            if p_lock >= 0.01 and label_rate > max(0.06, b_dl * 3.0):
                p_t = float(stats.binomtest(sum(1 for r in recs if r["context"] == "diagram_label"), freq, b_dl, alternative="greater").pvalue)
                if p_t < 0.005:
                    p_lock = p_t
                    lock_name = "diagram_label_citation"
                    lock_rate = label_rate
                    lock_base = b_dl
            # Honest empirical binomial test for operational clause body exclusivity (NO hardcoded p=0.005!)
            if p_lock >= 0.01 and form in op_pred_stems:
                body_cnt = freq - sum(1 for r in recs if r["context"] == "diagram_label")
                p_b = float(stats.binomtest(body_cnt, freq, b_body, alternative="greater").pvalue)
                if p_b < 0.005:
                    p_lock = p_b
                    lock_name = "operational_clause_predicate"
                    lock_rate = body_cnt / max(1, freq)
                    lock_base = b_body

        if p_lock < 0.01:
            tier = "Tier 2"
            nice_lock = lock_name.replace("_", " ")
            gloss = f"Structurally locked {slot} — {nice_lock} ({lock_rate:.0%} vs {lock_base:.0%} base)"
            evidence = {
                "anchor_type": "distributional_structural_lock",
                "lock_type": lock_name,
                "rate": round(lock_rate, 4),
                "baseline_rate": round(lock_base, 4),
                "p": round(p_lock, 6),
                "n": freq,
            }
        else:
            tier = "Tier 3"
            if slot == "root" and form in stem_bot_map:
                bots = stem_bot_map[form][:3]
                gloss = f"Exploratory: botanical topic root linked to {','.join(bots)} ({dom_genre})"
            elif slot == "root" and form in multi_plant_stems:
                gloss = f"Exploratory: multi-plant recipe-recurring root ({dom_genre})"
            else:
                gloss = f"Exploratory: {dom_genre.replace('_', ' ')}-leaning {slot} ({dom_share:.0%} of {freq} tok)"
            evidence = {
                "anchor_type": "contextual_domain_hypothesis",
                "exploratory": True,
                "dominant_genre": dom_genre,
                "dominant_genre_share": dom_share,
                "n": freq,
            }

    frames = sorted({f"{r['prefix'] or '∅'}-{r['suffix'] or '∅'}" for r in recs})
    return {
        "form": form,
        "slot": slot,
        "tier": tier,
        "gloss": gloss,
        "freq_tokens": freq,
        "freq_pages": len(pages),
        "n_affix_frames": len(frames),
        "sample_frames": frames[:6],
        "dominant_genre": dom_genre,
        "genre_distribution": dict(g_cnt.most_common()),
        "context_distribution": dict(ctx_cnt.most_common()),
        "pos_dominant": dom_pos,
        "pos_dominant_title": dom_pos_title,
        "rates": {
            "line_init": round(line_init_rate, 4),
            "line_final": round(line_final_rate, 4),
            "para_init": round(para_init_rate, 4),
            "diagram_label": round(label_rate, 4),
        },
        "example_pages": pages[:6],
        "evidence": evidence,
    }


def build_semantic_dictionary(
    records: List[Dict[str, Any]],
    minimal_pairs_res: Dict[str, Any],
    triangulation_res: Dict[str, Any],
    taxon_res: Dict[str, Any],
    morph: Dict[str, Any],
    n_perm: int = 5000,
    seed: int = 314,
) -> Dict[str, Any]:
    """Compile strictly Tier-1/2/3 confidence-graded affix & Top-300 root dictionary."""
    rng = np.random.default_rng(seed)
    total_tokens = max(1, len(records))
    g_totals = collections.Counter(r["genre"] for r in records)
    baselines = {
        "para_init": sum(1 for r in records if r["is_para_init"]) / total_tokens,
        "line_init": sum(1 for r in records if r["pos_in_line"] == 0) / total_tokens,
        "line_final": sum(1 for r in records if r["pos_in_line"] >= r["line_len"] - 1) / total_tokens,
        "diagram_label": sum(1 for r in records if r["context"] == "diagram_label") / total_tokens,
        "genre_rates": {g: c / total_tokens for g, c in g_totals.items()},
    }

    # Index significant Tier-1 object-class & pigment enrichments
    sig_obj_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in minimal_pairs_res.get("significant_object_class_enrichments", []):
        key = (row["slot"], row["value"])
        if key not in sig_obj_by_key or row["q_upper"] < sig_obj_by_key[key]["q_upper"]:
            sig_obj_by_key[key] = row

    sig_pig_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in minimal_pairs_res.get("significant_pigment_enrichments", []):
        key = (row["slot"], row["value"])
        if key not in sig_pig_by_key or row["q_upper"] < sig_pig_by_key[key]["q_upper"]:
            sig_pig_by_key[key] = row

    cyclic_hits_by_pfx_sfx: Dict[Tuple[str, str], List[Dict[str, Any]]] = collections.defaultdict(list)
    for ser in triangulation_res.get("triangle_c", {}).get("cyclic_series_top", []):
        if ser.get("frame_type") == "prefix_suffix":
            cyclic_hits_by_pfx_sfx[(ser.get("prefix", ""), ser.get("suffix", ""))].append(ser)

    # Map botanical topic stems + recipe stems
    stem_bot_map: Dict[str, List[str]] = collections.defaultdict(list)
    for sid, items in triangulation_res.get("topic_stems_sample", {}).items():
        for it in items:
            stem_bot_map[it["stem"]].append(sid)
    multi_plant_stems = set()
    for ex in triangulation_res.get("triangle_b", {}).get("top_multi_plant_recipes", []):
        for st in ex.get("hit_stems", []):
            multi_plant_stems.add(st)
    op_pred_stems = {it["stem"] for it in triangulation_res.get("triangle_b", {}).get("operational_predicates", [])}

    # Group records by prefix, suffix, gallows_infix, multiplicity, root
    by_pfx: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_sfx: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_gi: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_mult: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_root: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    root_frames: Dict[str, set] = collections.defaultdict(set)

    for r in records:
        if r["prefix"]:
            by_pfx[r["prefix"]].append(r)
        if r["suffix"]:
            by_sfx[r["suffix"]].append(r)
        if r["gallows_infix"]:
            by_gi[r["gallows_infix"]].append(r)
        mk = f"{min(4, r['multiplicity'])}x" if r["multiplicity"] < 4 else "4x+"
        by_mult[mk].append(r)
        if r["root"] and len(r["root"]) >= 1:
            by_root[r["root"]].append(r)
            root_frames[r["root"]].add((r["prefix"], r["suffix"]))

    prefixes = [
        _grade_entry(p, "prefix", recs, total_tokens, sig_obj_by_key, sig_pig_by_key, cyclic_hits_by_pfx_sfx, taxon_res, stem_bot_map, multi_plant_stems, op_pred_stems, n_perm, rng, baselines=baselines)
        for p, recs in sorted(by_pfx.items(), key=lambda kv: -len(kv[1]))
        if len(recs) >= 10
    ][:40]

    suffixes = [
        _grade_entry(s, "suffix", recs, total_tokens, sig_obj_by_key, sig_pig_by_key, cyclic_hits_by_pfx_sfx, taxon_res, stem_bot_map, multi_plant_stems, op_pred_stems, n_perm, rng, baselines=baselines)
        for s, recs in sorted(by_sfx.items(), key=lambda kv: -len(kv[1]))
        if len(recs) >= 10
    ][:40]

    gallows_infixes = [
        _grade_entry(g, "gallows_infix", recs, total_tokens, sig_obj_by_key, sig_pig_by_key, cyclic_hits_by_pfx_sfx, taxon_res, stem_bot_map, multi_plant_stems, op_pred_stems, n_perm, rng, baselines=baselines)
        for g, recs in sorted(by_gi.items(), key=lambda kv: -len(kv[1]))
        if len(recs) >= 3
    ]

    # Quantifiers: tie to morphology quantifier monotonicity test if present
    qtest = morph.get("quantifier_test", {}) or {}
    q_mono_p = qtest.get("p_value", qtest.get("monotonic_p", 1.0))
    quantifiers = []
    for mk in ("1x", "2x", "3x", "4x+"):
        recs = by_mult.get(mk, [])
        if not recs:
            continue
        ent = _grade_entry(mk, "quantifier", recs, total_tokens, sig_obj_by_key, sig_pig_by_key, cyclic_hits_by_pfx_sfx, taxon_res, stem_bot_map, multi_plant_stems, op_pred_stems, n_perm, rng, baselines=baselines)
        if ent["tier"] == "Tier 3" and isinstance(q_mono_p, (int, float)) and q_mono_p < 0.01:
            ent["tier"] = "Tier 2"
            ent["gloss"] = f"Multiplicity run-length marker ({mk}; Zipf-monotonic p={q_mono_p:.4g})"
            ent["evidence"] = {
                "anchor_type": "quantifier_zipf_monotonicity",
                "multiplicity_bucket": mk,
                "p": round(float(q_mono_p), 6),
                "n": len(recs),
            }
        quantifiers.append(ent)

    # Top 300 Productive Roots: rank by productive score = (1 + n_frames) * log1p(freq)
    ranked_roots = sorted(
        by_root.keys(),
        key=lambda rt: (len(root_frames[rt]) * math.log1p(len(by_root[rt])), len(by_root[rt])),
        reverse=True,
    )[:300]

    # Also allow root-level Tier 1 promotion if root exact-stem matches a minimal pair or pigment match
    mp_by_root: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for p in minimal_pairs_res.get("same_page_pairs_top", []) + minimal_pairs_res.get("cross_page_pairs_top", []):
        mp_by_root[p.get("shared_stem", "")].append(p)

    top_300_roots = []
    for rt in ranked_roots:
        recs = by_root[rt]
        ent = _grade_entry(rt, "root", recs, total_tokens, sig_obj_by_key, sig_pig_by_key, cyclic_hits_by_pfx_sfx, taxon_res, stem_bot_map, multi_plant_stems, op_pred_stems, n_perm, rng, baselines=baselines)
        # Attach minimal-pair witness if present (does NOT auto-upgrade to Tier 1 without FDR q<0.05!)
        mps = mp_by_root.get(rt, [])
        if mps:
            ent["minimal_pair_witnesses"] = [
                {"scan_id": m["scan_id"], "word_a": m["word_a"], "obj_a": m["obj_a"], "word_b": m["word_b"], "obj_b": m["obj_b"]}
                for m in mps[:3]
            ]
        top_300_roots.append(ent)

    all_entries = prefixes + suffixes + gallows_infixes + quantifiers + top_300_roots
    tier_counts = collections.Counter(e["tier"] for e in all_entries)
    return {
        "prefixes": prefixes,
        "suffixes": suffixes,
        "gallows_infixes": gallows_infixes,
        "quantifiers": quantifiers,
        "top_300_roots": top_300_roots,
        "empirical_baselines": {
            "para_init": round(baselines["para_init"], 5),
            "line_init": round(baselines["line_init"], 5),
            "line_final": round(baselines["line_final"], 5),
            "diagram_label": round(baselines["diagram_label"], 5),
            "genre_rates": {g: round(v, 5) for g, v in sorted(baselines["genre_rates"].items())},
        },
        "tier_counts": {
            "Tier 1": int(tier_counts.get("Tier 1", 0)),
            "Tier 2": int(tier_counts.get("Tier 2", 0)),
            "Tier 3": int(tier_counts.get("Tier 3", 0)),
            "total_entries": len(all_entries),
        },
        "tier_definitions": {
            "Tier 1": "Proven Visual / Minimal-Pair / Positional Anchor (BH FDR q < 0.05 on direct object-class, pigment, or radial-wheel test).",
            "Tier 2": "Proven Grammatical / Distributional Operational Role (p < 0.01 structural lock: slot, paragraph-init, genre-lock, quantifier monotonicity, or clause predicate).",
            "Tier 3": "Working Contextual / Domain-Enriched Hypothesis (explicitly exploratory; q >= 0.05 or descriptive).",
        },
    }


# ---------------------------------------------------------------------------
# Proof Plate Rendering (PIL / numpy — Museum Quality, Pure Offline)
# ---------------------------------------------------------------------------

def _get_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (
        ["/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Courier.ttc"]
        if mono
        else ["/System/Library/Fonts/SFNS.ttf", "/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Helvetica.ttc"]
    )
    for fp in cands:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _safe_crop_scan(scan_cache: Dict[str, Image.Image], scan_id: str, bbox: Sequence[int], pad: int = 20) -> Optional[Image.Image]:
    if scan_id not in scan_cache:
        p = SCANS_DIR / f"{scan_id}.jpg"
        if not p.exists():
            return None
        scan_cache[scan_id] = Image.open(p).convert("RGB")
    im = scan_cache[scan_id]
    W, H = im.size
    x, y, w, h = [int(v) for v in bbox]
    x0 = max(0, x - pad)
    y0 = max(0, y - pad)
    x1 = min(W, x + max(10, w) + pad)
    y1 = min(H, y + max(10, h) + pad)
    if x1 <= x0 + 2 or y1 <= y0 + 2:
        return None
    return im.crop((x0, y0, x1, y1))


def _fit_paste(canvas: Image.Image, crop: Optional[Image.Image], box: Tuple[int, int, int, int], border_col: Tuple[int, int, int] = CARD_BORDER) -> None:
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([x0, y0, x1, y1], fill=(14, 17, 22), outline=border_col, width=1)
    if crop is None:
        return
    cw, ch = crop.size
    bw, bh = x1 - x0 - 4, y1 - y0 - 4
    if cw <= 0 or ch <= 0 or bw <= 0 or bh <= 0:
        return
    scale = min(bw / cw, bh / ch)
    nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    px = x0 + 2 + (bw - nw) // 2
    py = y0 + 2 + (bh - nh) // 2
    canvas.paste(resized, (px, py))


def _draw_header(draw: ImageDraw.ImageDraw, W: int, title: str, subtitle: str) -> None:
    f_title = _get_font(26)
    f_sub = _get_font(15, mono=True)
    draw.rectangle([0, 0, W, 82], fill=(12, 15, 20))
    draw.line([0, 82, W, 82], fill=ACCENT_GOLD, width=2)
    draw.text((28, 16), title, font=f_title, fill=TEXT_MAIN)
    draw.text((28, 50), subtitle, font=f_sub, fill=ACCENT_TEAL)


def _crop_looks_like_ink_word(
    scan_cache: Dict[str, Image.Image],
    scan_id: str,
    bbox: Sequence[int],
) -> bool:
    """Visual showcase filter: reject painted rims, leaf tips, wedges, and sparse line fibers."""
    x, y, w, h = [int(v) for v in bbox]
    if w < 18 or h < 10 or h > 64 or w > 180:
        return False
    if h / max(1, w) > 1.35:
        return False
    crop = _safe_crop_scan(scan_cache, scan_id, bbox, pad=4)
    if crop is None:
        return False
    arr = np.asarray(crop, dtype=np.float32) / 255.0
    # Reject high color-paint fraction (green jar necks, blue leaf tips, rust-red washes)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    is_green = (g - r > 0.04) & (g - b > 0.02)
    is_blue = (b - r > 0.04) & (b > 0.30)
    is_red = (r - g > 0.14) & (r - b > 0.14)
    paint_frac = float(np.mean(is_green | is_blue | is_red))
    if paint_frac > 0.18:
        return False
    # Require meaningful neutral dark ink inside tight crop
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    chroma = np.max(arr, axis=2) - np.min(arr, axis=2)
    bg = float(np.percentile(lum, 82))
    ink = (bg - lum > 0.075) & (chroma < 0.28)
    ink_frac = float(np.mean(ink))
    return 0.045 <= ink_frac <= 0.46


def render_minimal_pairs_plate(
    mp_res: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    """Render real side-by-side raw ink label + adjacent object crops for top minimal pairs."""
    W, H = 1800, 1180
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_lbl = _get_font(15)
    f_mono = _get_font(13, mono=True)
    f_sm = _get_font(12, mono=True)

    jr = mp_res.get("jar_vs_root_prefix_test") or {}
    sub = (
        f"Labels={mp_res['n_diagram_labels']} | Same-page pairs={mp_res['n_same_page_minimal_pairs']} | "
        f"Cross-page pairs={mp_res['n_cross_page_minimal_pairs']} | FDR-sig enrichments={len(mp_res['significant_object_class_enrichments'])} | "
        f"Jar-vs-Root prefix p={jr.get('p_upper', 'n/a')}"
    )
    _draw_header(draw, W, "SEMANTIC GROUNDING I — Minimal Pairs & Object-Class Affix Anchors", sub)

    scan_cache: Dict[str, Image.Image] = {}
    cand_pairs = mp_res.get("same_page_pairs_top", []) + mp_res.get("cross_page_pairs_top", [])
    pairs = []
    skipped_noisy = 0
    for p in cand_pairs:
        sa = p.get("scan_id_a", p["scan_id"])
        sb = p.get("scan_id_b", p["scan_id"])
        if _crop_looks_like_ink_word(scan_cache, sa, p["bbox_a"]) and _crop_looks_like_ink_word(scan_cache, sb, p["bbox_b"]):
            pairs.append(p)
            if len(pairs) >= 10:
                break
        else:
            skipped_noisy += 1
    cols = 2
    rows = 5
    card_w = (W - 72) // cols
    card_h = 186
    for idx, pair in enumerate(pairs):
        col = idx % cols
        row = idx // cols
        cx0 = 24 + col * (card_w + 24)
        cy0 = 102 + row * (card_h + 16)
        cx1 = cx0 + card_w
        cy1 = cy0 + card_h
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=8, fill=CARD_BG, outline=CARD_BORDER, width=1)

        badge_col = ACCENT_GOLD if pair["same_page"] else ACCENT_BLUE
        tag = f"{pair['scan_id']}  •  {pair['pair_type']}  •  stem={pair['shared_stem']}"
        draw.text((cx0 + 12, cy0 + 8), tag, font=f_mono, fill=badge_col)

        sa = pair.get("scan_id_a", pair["scan_id"])
        sb = pair.get("scan_id_b", pair["scan_id"])
        # Side A: tight ink label crop + wider context crop with exact bbox outline
        crop_a_lbl = _safe_crop_scan(scan_cache, sa, pair["bbox_a"], pad=16)
        crop_a_ctx = _safe_crop_scan(scan_cache, sa, pair["bbox_a"], pad=95)
        crop_b_lbl = _safe_crop_scan(scan_cache, sb, pair["bbox_b"], pad=16)
        crop_b_ctx = _safe_crop_scan(scan_cache, sb, pair["bbox_b"], pad=95)

        half_w = (card_w - 44) // 2
        # Left pair A
        _fit_paste(canvas, crop_a_ctx, (cx0 + 12, cy0 + 34, cx0 + 12 + half_w // 2, cy0 + 134), ACCENT_TEAL)
        _fit_paste(canvas, crop_a_lbl, (cx0 + 16 + half_w // 2, cy0 + 34, cx0 + 12 + half_w, cy0 + 134), ACCENT_TEAL)
        draw.text((cx0 + 12, cy0 + 140), f"A [{pair['obj_a']}]: {pair['word_a']}", font=f_lbl, fill=TEXT_MAIN)
        draw.text((cx0 + 12, cy0 + 161), f"   parse: {pair['parse_a']}", font=f_sm, fill=ACCENT_TEAL)

        # Right pair B
        bx0 = cx0 + 32 + half_w
        _fit_paste(canvas, crop_b_ctx, (bx0, cy0 + 34, bx0 + half_w // 2, cy0 + 134), ACCENT_CORAL)
        _fit_paste(canvas, crop_b_lbl, (bx0 + 4 + half_w // 2, cy0 + 34, bx0 + half_w, cy0 + 134), ACCENT_CORAL)
        draw.text((bx0, cy0 + 140), f"B [{pair['obj_b']}]: {pair['word_b']}", font=f_lbl, fill=TEXT_MAIN)
        draw.text((bx0, cy0 + 161), f"   parse: {pair['parse_b']}", font=f_sm, fill=ACCENT_CORAL)

    # Footer: Top FDR-significant enrichments
    fy = 1110
    draw.rectangle([24, fy, W - 24, H - 16], fill=(14, 18, 24), outline=CARD_BORDER)
    sigs = mp_res.get("significant_object_class_enrichments", [])[:5]
    if sigs:
        txt = "Top BH-FDR Object-Class Anchors (q<0.05):  " + "  |  ".join(
            f"{s['object_class']}:{s['slot']}={s['value']} ({s['fold_enrichment']:.2f}×, q={s['q_upper']:.4g})"
            for s in sigs
        )
    else:
        txt = f"No object-class affix enrichments passed BH FDR q < 0.05 at this corpus sample. (Showcase filtered {skipped_noisy} paint/border-touching pairs.)"
    draw.text((38, fy + 18), txt[:170], font=f_mono, fill=ACCENT_GOLD)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def render_stem_triangulation_plate(
    tri_res: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    """Render Triangles A & B null histograms, top visual matches, and multi-plant recipe stats."""
    W, H = 1800, 1120
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_h = _get_font(18)
    f_m = _get_font(13, mono=True)
    f_sm = _get_font(12, mono=True)

    ta = tri_res["triangle_a"]
    tb = tri_res["triangle_b"]
    sub = (
        f"Tri-A Stem Hit={ta['stem_hit_rate_vs_bot_topic']:.3f} vs null {ta['null_stem_hit_rate']:.3f} (p={ta['p_upper']:.4g})  |  "
        f"Tri-B Multi-Plant={tb['multi_plant_para_frac']:.3f} vs null {tb['null_multi_plant_frac']:.3f} (p={tb['p_multi_plant']:.4g})  |  "
        f"Wheel-Stem↔Star={tb['wheel_stem_in_star_rate']:.3f} vs null {tb['null_wheel_stem_in_star_rate']:.3f}"
    )
    _draw_header(draw, W, "SEMANTIC GROUNDING II — Inflection-Invariant Stem Triangulation", sub)

    def draw_hist(box: Tuple[int, int, int, int], null_vals: Sequence[float], obs: float, title: str, color: Tuple[int, int, int], pval: float) -> None:
        x0, y0, x1, y1 = box
        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=CARD_BG, outline=CARD_BORDER)
        draw.text((x0 + 16, y0 + 12), title, font=f_h, fill=TEXT_MAIN)
        draw.text((x0 + 16, y0 + 38), f"obs={obs:.4f}  |  null_mean={_safe_mean(null_vals):.4f}  |  p={pval:.5f}", font=f_m, fill=color)
        if not null_vals:
            return
        arr = np.asarray(null_vals, dtype=np.float64)
        lo = float(min(arr.min(), obs)) * 0.92
        hi = float(max(arr.max(), obs)) * 1.06 + 1e-5
        bins = np.linspace(lo, hi, 22)
        hist, _ = np.histogram(arr, bins=bins)
        mx = max(1, int(hist.max()))
        px0, py0, px1, py1 = x0 + 36, y0 + 76, x1 - 24, y1 - 42
        bw = (px1 - px0) / len(hist)
        for i, h in enumerate(hist):
            bx0 = px0 + i * bw + 1
            bx1 = px0 + (i + 1) * bw - 1
            bh = (h / mx) * (py1 - py0)
            draw.rectangle([bx0, py1 - bh, bx1, py1], fill=(70, 92, 118))
        ox = px0 + (obs - lo) / (hi - lo) * (px1 - px0)
        draw.line([ox, py0, ox, py1], fill=ACCENT_GOLD, width=3)
        draw.text((min(px1 - 70, max(px0, ox - 28)), py0 - 16), "OBS", font=f_sm, fill=ACCENT_GOLD)
        draw.text((px0, py1 + 8), f"{lo:.3f}", font=f_sm, fill=TEXT_MUTED)
        draw.text((px1 - 45, py1 + 8), f"{hi:.3f}", font=f_sm, fill=TEXT_MUTED)

    draw_hist((28, 106, 886, 404), ta.get("null_hist_sample", []), ta["stem_hit_rate_vs_bot_topic"], "Triangle A: Catalog Label Stem ↔ Botanical Topic Stem", ACCENT_TEAL, ta["p_upper"])
    draw_hist((914, 106, 1772, 404), tb.get("null_multi_hist_sample", []), tb["multi_plant_para_frac"], "Triangle B: Multi-Plant Stems in Starred Recipes", ACCENT_VIOLET, tb["p_multi_plant"])

    # Bottom Left: Top Catalog <-> Botanical Real Thumbnail Matches
    scan_cache: Dict[str, Image.Image] = {}
    draw.rounded_rectangle([28, 428, 940, 1090], radius=8, fill=CARD_BG, outline=CARD_BORDER)
    draw.text((44, 442), "Top Catalog Miniature ↔ Full Botanical Page Matches (Inflection-Invariant Stem)", font=f_h, fill=TEXT_MAIN)
    matches = [
        m for m in ta.get("top_token_matches", [])
        if _crop_looks_like_ink_word(scan_cache, m["cat_scan"], m["cat_bbox"])
    ][:5]
    for i, m in enumerate(matches):
        ry = 480 + i * 116
        c_crop = _safe_crop_scan(scan_cache, m["cat_scan"], m["cat_bbox"], pad=55)
        bp = SCANS_DIR / f"{m['bot_scan']}.jpg"
        b_crop = Image.open(bp).convert("RGB").resize((84, 104)) if bp.exists() else None
        _fit_paste(canvas, c_crop, (44, ry, 180, ry + 104), ACCENT_TEAL)
        _fit_paste(canvas, b_crop, (192, ry, 280, ry + 104), ACCENT_GREEN)
        pm_col = ACCENT_GREEN if m["pigment_match"] else TEXT_MUTED
        draw.text((296, ry + 10), f"{m['cat_scan']} [{m['obj_type']}]  {m['cat_word']}  ↔  {m['bot_scan']} ({m['bot_folio']})", font=f_m, fill=TEXT_MAIN)
        draw.text((296, ry + 36), f"shared stem: {m['stem']}   |   TF-IDF={m['tfidf_score']:.4f}", font=f_m, fill=ACCENT_GOLD)
        draw.text((296, ry + 62), f"pigment: cat={m['cat_pigment']}  vs  bot={m['bot_pigment']}  ({'MATCH' if m['pigment_match'] else 'diff'})", font=f_sm, fill=pm_col)

    # Bottom Right: Headline FDR Summary + Top Multi-Plant Recipes + Operational Predicates
    draw.rounded_rectangle([964, 428, 1772, 1090], radius=8, fill=CARD_BG, outline=CARD_BORDER)
    draw.text((982, 442), "Headline BH-FDR Triangulation Tests & Operational Predicates", font=f_h, fill=TEXT_MAIN)
    hy = 480
    for t in tri_res.get("headline_tests_fdr", []):
        if t["id"] == "tri_b_wheel_stem_in_star":
            p_lo = tb.get("p_wheel_star_lower", 1.0)
            col = ACCENT_TEAL if p_lo < 0.01 else TEXT_MUTED
            draw.text((982, hy), f"{t['id']:30s} obs={t['obs']:.3f} null={t['null']:.3f} p_lo={p_lo:.4g} (dep) p_up={t['p']:.3g}", font=f_sm, fill=col)
        else:
            col = ACCENT_GREEN if t["q"] < 0.05 else (ACCENT_GOLD if t["p"] < 0.05 else TEXT_MUTED)
            draw.text((982, hy), f"{t['id']:30s} obs={t['obs']:.3f} null={t['null']:.3f} p_up={t['p']:.4g} q={t['q']:.4g}", font=f_sm, fill=col)
        hy += 24

    draw.line([982, hy + 10, 1752, hy + 10], fill=CARD_BORDER, width=1)
    hy += 24
    draw.text((982, hy), "Top Compound Multi-Plant Starred Paragraphs:", font=f_m, fill=ACCENT_VIOLET)
    hy += 26
    for rec in tb.get("top_multi_plant_recipes", [])[:8]:
        st_str = ",".join(rec["hit_stems"][:5])
        pl_str = ",".join(rec["hit_plants"][:4])
        draw.text((982, hy), f"{rec['scan_id']} P{rec['para_idx']:02d} ({rec['n_words']}w): [{st_str}] → {pl_str}", font=f_sm, fill=TEXT_MAIN)
        hy += 22

    draw.line([982, hy + 12, 1752, hy + 12], fill=CARD_BORDER, width=1)
    hy += 24
    draw.text((982, hy), "High-Exclusivity Operational Predicates (body-only vs labels):", font=f_m, fill=ACCENT_TEAL)
    hy += 26
    for op in tb.get("operational_predicates", [])[:10]:
        draw.text((982, hy), f"stem={op['stem']:10s}  multi_plant={op['multi_plant_para_count']:3d}  body={op['body_total']:4d}  lbl={op['label_total']:2d}  ({op['body_exclusivity']:.0%})", font=f_sm, fill=TEXT_MUTED)
        hy += 21

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def render_wheel_paradigms_plate(
    tri_res: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    """Render polar scatter diagrams and real radial label crops for top cyclic frame series."""
    tc = tri_res.get("triangle_c", {})
    series_list = tc.get("cyclic_series_top", [])[:4]
    is_fallback = False
    if not series_list:
        series_list = tc.get("wheel_polar_samples", [])[:4]
        is_fallback = True
    W, H = 1800, 1080
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_h = _get_font(17)
    f_m = _get_font(13, mono=True)
    f_sm = _get_font(11, mono=True)

    sub = (
        f"Wheel label+ring pairs={tc.get('n_wheel_label_pairs', 0)}  |  "
        f"Same-wheel frame match={tc.get('same_wheel_frame_match_rate', 0):.4f} vs null {tc.get('null_frame_match_rate', 0):.4f} "
        f"(p={tc.get('p_frame_cohesion', 1):.5f})  |  Cyclic series mined={tc.get('n_cyclic_series', 0)}"
    )
    _draw_header(draw, W, "SEMANTIC GROUNDING III — Radial Wheel Positional Paradigms", sub)

    scan_cache: Dict[str, Image.Image] = {}
    if not series_list:
        draw.text((40, 140), "No wheel tokens available in current corpus.", font=f_h, fill=ACCENT_CORAL)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_path)
        return

    for idx, ser in enumerate(series_list):
        col = idx % 2
        row = idx // 2
        x0 = 28 + col * 886
        y0 = 104 + row * 480
        x1 = x0 + 858
        y1 = y0 + 458
        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=CARD_BG, outline=CARD_BORDER)

        if is_fallback:
            hdr = f"{ser['scan_id']} ({ser['folio']}) — Polar Layout (n={ser['n_total_tokens']}: {ser['n_diag_labels']} lbl, {ser['n_polar_ring']} ring)"
        elif ser["frame_type"] == "medial_slot_permutation":
            hdr = f"{ser['scan_id']} ({ser['folio']}) — Medial Pattern {ser['pattern']}  (n={ser['unique_words']})"
        else:
            pfx_disp = ser["prefix"] or "none"
            sfx_disp = ser["suffix"] or "none"
            hdr = f"{ser['scan_id']} ({ser['folio']}) — Frame [{pfx_disp}-__-{sfx_disp}]  (n={ser['unique_words']}, p_adj={ser['p_circular_smoothness']:.4f})"
        draw.text((x0 + 16, y0 + 12), hdr, font=f_h, fill=ACCENT_GOLD)

        # Polar compass on left
        pcx, pcy, pr = x0 + 190, y0 + 250, 140
        for rr in (0.4, 0.7, 1.0):
            rr_px = int(pr * rr)
            draw.ellipse([pcx - rr_px, pcy - rr_px, pcx + rr_px, pcy + rr_px], outline=(55, 68, 86), width=1)
        draw.line([pcx - pr, pcy, pcx + pr, pcy], fill=(45, 55, 70))
        draw.line([pcx, pcy - pr, pcx, pcy + pr], fill=(45, 55, 70))
        members = ser["members"][:12]
        max_r = max([m["radius"] for m in members] + [1.0])
        pts = []
        for m in members:
            rr = pr * (0.25 + 0.72 * (m["radius"] / max_r))
            th = m["theta_rad"]
            px = pcx + rr * math.cos(th)
            py = pcy + rr * math.sin(th)
            pts.append((px, py, m))
        if len(pts) >= 2:
            for i in range(len(pts)):
                p1, p2 = pts[i], pts[(i + 1) % len(pts)]
                draw.line([p1[0], p1[1], p2[0], p2[1]], fill=(90, 150, 210), width=2)
        for px, py, m in pts:
            draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=ACCENT_TEAL, outline=TEXT_MAIN)
            draw.text((px + 7, py - 7), m["word"], font=f_sm, fill=TEXT_MAIN)

        # Right column: real raw radial label crops in angular order (filter out wedges/non-word boxes)
        rx = x0 + 382
        ry = y0 + 48
        clean_crops = [
            m for m in members
            if _crop_looks_like_ink_word(scan_cache, ser["scan_id"], m["bbox"])
        ][:6]
        if not clean_crops:
            clean_crops = [m for m in members if m["bbox"][3] <= 75][:6]
        for mi, m in enumerate(clean_crops):
            crop = _safe_crop_scan(scan_cache, ser["scan_id"], m["bbox"], pad=16)
            _fit_paste(canvas, crop, (rx, ry + mi * 66, rx + 165, ry + mi * 66 + 56), ACCENT_TEAL)
            extra = f"var='{m['varying_char']}'" if "varying_char" in m else f"root={m['root']}"
            draw.text((rx + 178, ry + mi * 66 + 8), f"{m['theta_deg']:5.1f}°  {m['word']}", font=f_m, fill=TEXT_MAIN)
            draw.text((rx + 178, ry + mi * 66 + 28), f"{extra}  |  {m.get('obj_type') or 'wheel'}", font=f_sm, fill=TEXT_MUTED)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


def render_s207_hybrid_plate(
    forensics: Dict[str, Any],
    out_path: pathlib.Path,
) -> None:
    """Render strictly internal S207 '+'-segmented lines, wheel-center medallions, and optical comparison."""
    W, H = 1800, 1140
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(canvas)
    f_h = _get_font(17)
    f_m = _get_font(13, mono=True)
    f_sm = _get_font(11, mono=True)

    s207 = forensics.get("s207") or {}
    prim = forensics.get("primary_reference") or {}
    sub = (
        f"S207 lines={s207.get('n_lines_detected', 0)}  |  '+' segments={s207.get('n_plus_segments_total', 0)}  |  "
        f"Wheel centers={len(forensics.get('wheel_centers', []))}  |  Strictly internal optical & structural analysis (zero external dictionaries)"
    )
    _draw_header(draw, W, "SEMANTIC GROUNDING IV — S207 (116v) & Wheel-Center Secondary-Script Forensics", sub)

    scan_cache: Dict[str, Image.Image] = {}
    # Top: Annotated raw crop of S207 upper inscription block
    draw.rounded_rectangle([28, 102, W - 28, 466], radius=8, fill=CARD_BG, outline=CARD_BORDER)
    draw.text((44, 114), "S207 (116v) Upper Inscription Block — Automated Line Bands & '+' Delimiter Segmentation", font=f_h, fill=ACCENT_GOLD)
    if s207 and s207.get("roi_bbox"):
        roi_crop = _safe_crop_scan(scan_cache, "S207", s207["roi_bbox"], pad=0)
        if roi_crop is not None:
            rx0, ry0, rw, rh = s207["roi_bbox"]
            ann = roi_crop.copy()
            ad = ImageDraw.Draw(ann)
            colors = [ACCENT_TEAL, ACCENT_GOLD, ACCENT_CORAL, ACCENT_VIOLET, ACCENT_BLUE]
            for li, ln in enumerate(s207.get("lines", [])):
                col = colors[li % len(colors)]
                lx, ly, lw, lh = ln["bbox"]
                ad.rectangle([lx - rx0, ly - ry0, lx - rx0 + lw, ly - ry0 + lh], outline=col, width=2)
                ad.text((max(2, lx - rx0 - 24), ly - ry0 + 2), f"L{ln['line_idx']}", font=f_m, fill=col)
                for px in ln.get("plus_x_coords", []):
                    xx = px - rx0
                    ad.line([xx, ly - ry0, xx, ly - ry0 + lh], fill=ACCENT_GOLD, width=2)
            _fit_paste(canvas, ann, (44, 146, W - 44, 412), ACCENT_GOLD)

        # Compact line stats row
        ly_txt = 424
        for ln in s207.get("lines", [])[:4]:
            op = ln["optics"]
            vs = ln["visual_similarity_to_primary"]
            txt = (
                f"L{ln['line_idx']}: ΔOD={op['mean_delta_od']:.3f}  warm={op['warmth']:.3f}  sw={op['stroke_width_px']:.2f}px  "
                f"loops={op['loop_count']}  '+'={ln['n_plus_delimiters']}  segs={ln['n_plus_segments']}  "
                f"shape_sim={vs['mean_max_cosine']:.3f} (vs prim {vs['primary_self_max_cosine']:.3f})"
            )
            draw.text((48 + (ln['line_idx'] - 1) % 2 * 850, ly_txt + ((ln['line_idx'] - 1) // 2) * 18), txt, font=f_sm, fill=TEXT_MAIN)

    # Middle: Wheel-center medallion crops (S128, S129, S132 L, S132 R)
    draw.rounded_rectangle([28, 486, W - 28, 822], radius=8, fill=CARD_BG, outline=CARD_BORDER)
    draw.text((44, 498), "Wheel-Center Short Inscriptions (S128, S129, S132 L & R) — Medallion + Zoomed Word Crops", font=f_h, fill=ACCENT_TEAL)
    wcs = forensics.get("wheel_centers", [])[:4]
    slot_w = (W - 104) // 4
    for i, wc in enumerate(wcs):
        wx0 = 44 + i * (slot_w + 16)
        wx1 = wx0 + slot_w
        med_crop = _safe_crop_scan(scan_cache, wc["scan_id"], wc["medallion_bbox"], pad=0)
        word_crop = _safe_crop_scan(scan_cache, wc["scan_id"], wc["bbox"], pad=10)
        _fit_paste(canvas, med_crop, (wx0, 530, wx0 + slot_w // 2 - 4, 710), ACCENT_BLUE)
        _fit_paste(canvas, word_crop, (wx0 + slot_w // 2 + 4, 530, wx1, 710), ACCENT_GOLD)
        draw.text((wx0 + 4, 720), f"{wc['label']}  ({wc['width_px']}×{wc['height_px']} px)", font=f_m, fill=TEXT_MAIN)
        draw.text((wx0 + 4, 744), f"ΔOD={wc['mean_delta_od']:.3f}  warm={wc['warmth']:.3f}  sw={wc['stroke_width_px']:.2f}px", font=f_sm, fill=TEXT_MUTED)
        vs = wc.get("visual_similarity_to_primary", {})
        draw.text((wx0 + 4, 766), f"shape_sim={vs.get('mean_max_cosine', 0):.3f} (ratio {vs.get('similarity_ratio_vs_primary', 0):.2f}×)", font=f_sm, fill=ACCENT_TEAL)
        draw.text((wx0 + 4, 788), f"diff ΔOD={wc['delta_od_diff_vs_primary']:+.3f}  warm={wc['warmth_diff_vs_primary']:+.3f}", font=f_sm, fill=ACCENT_CORAL)

    # Bottom: Optical Metric Bar Comparisons (Primary vs S207 vs Wheel Centers)
    draw.rounded_rectangle([28, 842, W - 28, H - 22], radius=8, fill=CARD_BG, outline=CARD_BORDER)
    draw.text((44, 854), "Optical Ink Signature Comparison — Primary Hand vs S207 vs Wheel Centers", font=f_h, fill=TEXT_MAIN)
    ovp = (s207.get("optical_vs_primary") or {})
    metrics = [
        ("Mean ΔOD (Optical Density)", prim.get("mean_delta_od", 0.0), ovp.get("delta_od", {}).get("mean_s207", 0.0), _safe_mean([w["mean_delta_od"] for w in wcs]), 0.55, ovp.get("delta_od", {}).get("p", 1.0)),
        ("Ink Warmth (R-B)/(R+B)", prim.get("mean_warmth", 0.0), ovp.get("warmth", {}).get("mean_s207", 0.0), _safe_mean([w["warmth"] for w in wcs]), 0.25, ovp.get("warmth", {}).get("p", 1.0)),
        ("Stroke Width (px)", prim.get("mean_stroke_width_px", 0.0), ovp.get("stroke_width_px", {}).get("mean_s207", 0.0), _safe_mean([w["stroke_width_px"] for w in wcs]), 5.0, ovp.get("stroke_width_px", {}).get("p", 1.0)),
    ]
    panel_w = (W - 120) // 3
    for mi, (label, v_prim, v_s207, v_wc, vmax, pval) in enumerate(metrics):
        px0 = 44 + mi * (panel_w + 16)
        draw.text((px0, 892), f"{label}  (S207 vs Prim p={pval:.4g})", font=f_m, fill=TEXT_MAIN)
        bars = [("Primary", v_prim, ACCENT_GREEN), ("S207 (116v)", v_s207, ACCENT_GOLD), ("Wheel Ctrs", v_wc, ACCENT_BLUE)]
        for bi, (bname, val, col) in enumerate(bars):
            by = 928 + bi * 52
            draw.text((px0, by + 6), f"{bname:11s}", font=f_sm, fill=TEXT_MUTED)
            bx0 = px0 + 104
            bmax_w = panel_w - 190
            bw = int(max(2, min(1.0, abs(val) / max(1e-6, vmax)) * bmax_w))
            draw.rectangle([bx0, by, bx0 + bmax_w, by + 26], fill=(16, 20, 26), outline=CARD_BORDER)
            draw.rectangle([bx0, by, bx0 + bw, by + 26], fill=col)
            draw.text((bx0 + bmax_w + 8, by + 6), f"{val:.3f}", font=f_sm, fill=col)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)


# ---------------------------------------------------------------------------
# End-to-End Orchestrator
# ---------------------------------------------------------------------------

def run_pipeline(
    lang_dir: pathlib.Path = LANG_DIR,
    out_json: pathlib.Path = DEFAULT_OUT_JSON,
    plates_dir: pathlib.Path = DEFAULT_PLATES_DIR,
    n_perm: int = 5000,
    render_plates: bool = True,
) -> Dict[str, Any]:
    inputs = load_inputs(lang_dir=lang_dir, include_phase1=True)
    records, page_meta = build_word_records(
        inputs["corpus"],
        inputs["morphology"],
        syntax=inputs["syntax"],
        codicology=inputs["codicology"],
        manifest=inputs["manifest"],
    )

    mc_cal = monte_carlo_type1_calibration(n_trials=5000, alpha=0.05)
    mp_res = run_minimal_pairs_and_affix_grounding(records, n_perm=n_perm, seed=42)
    tri_res = run_stem_triangulation(
        records,
        page_meta,
        chronometry=inputs["chronometry"],
        rosetta=inputs["rosetta"],
        n_perm=n_perm,
        seed=77,
    )
    taxon_res = run_taxonomic_radical_test(
        records,
        page_meta,
        inputs["alphabet_info"],
        n_perm=n_perm,
        seed=101,
    )
    forensics_res = run_s207_and_wheel_center_forensics(
        records,
        page_meta,
        chronometry=inputs["chronometry"],
    )
    lexicon_res = build_semantic_dictionary(
        records,
        mp_res,
        tri_res,
        taxon_res,
        inputs["morphology"],
        n_perm=n_perm,
        seed=314,
    )

    plate_paths = {
        "minimal_pairs": str(plates_dir / "semantics_minimal_pairs.png"),
        "stem_triangulation": str(plates_dir / "semantics_stem_triangulation.png"),
        "wheel_paradigms": str(plates_dir / "semantics_wheel_paradigms.png"),
        "s207_hybrid": str(plates_dir / "semantics_s207_hybrid.png"),
    }
    if render_plates:
        plates_dir.mkdir(parents=True, exist_ok=True)
        render_minimal_pairs_plate(mp_res, pathlib.Path(plate_paths["minimal_pairs"]))
        render_stem_triangulation_plate(tri_res, pathlib.Path(plate_paths["stem_triangulation"]))
        render_wheel_paradigms_plate(tri_res, pathlib.Path(plate_paths["wheel_paradigms"]))
        render_s207_hybrid_plate(forensics_res, pathlib.Path(plate_paths["s207_hybrid"]))

    wp_keys = set((inputs["morphology"].get("word_parses") or {}).keys())
    corp_types = {r["text"] for r in records}
    parse_cov = len(corp_types & wp_keys) / max(1, len(corp_types))

    output = {
        "metadata": {
            "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "method": "tabula_rasa_grounded_visual_semantics_phase2",
            "strict_quarantine": "Zero external knowledge, zero historical labels, zero outside language dictionaries.",
            "n_perm": int(n_perm),
            "total_words": len(records),
            "total_pages": len(page_meta),
            "k_graphemes": inputs["alphabet_info"]["k_graphemes"],
            "morphology_type_coverage": round(parse_cov, 4),
            "syntax_loaded": inputs["syntax"] is not None,
        },
        "monte_carlo_type1_calibration": mc_cal,
        "minimal_pairs_and_affix_grounding": mp_res,
        "stem_triangulation": tri_res,
        "taxonomic_radical_test": taxon_res,
        "s207_and_wheel_center_forensics": forensics_res,
        "semantic_dictionary": lexicon_res,
        "plates": plate_paths,
    }
    atomic_write_json(out_json, output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2 Grounded Visual-World Semantics Engine")
    parser.add_argument("--lang-dir", type=pathlib.Path, default=LANG_DIR)
    parser.add_argument("--out-json", type=pathlib.Path, default=DEFAULT_OUT_JSON)
    parser.add_argument("--plates-dir", type=pathlib.Path, default=DEFAULT_PLATES_DIR)
    parser.add_argument("--n-perm", type=int, default=5000)
    parser.add_argument("--no-plates", action="store_true")
    args = parser.parse_args()

    res = run_pipeline(
        lang_dir=args.lang_dir,
        out_json=args.out_json,
        plates_dir=args.plates_dir,
        n_perm=args.n_perm,
        render_plates=not args.no_plates,
    )
    tc = res["semantic_dictionary"]["tier_counts"]
    mp = res["minimal_pairs_and_affix_grounding"]
    print(json.dumps({
        "status": "ok",
        "out_json": str(args.out_json),
        "total_words": res["metadata"]["total_words"],
        "same_page_minimal_pairs": mp["n_same_page_minimal_pairs"],
        "cross_page_minimal_pairs": mp["n_cross_page_minimal_pairs"],
        "sig_obj_enrichments": len(mp["significant_object_class_enrichments"]),
        "tier_counts": tc,
        "headline_triangulation": res["stem_triangulation"]["headline_tests_fdr"],
    }, indent=2))


if __name__ == "__main__":
    main()
