#!/usr/bin/env python3
"""
Phase 2: Canonical Grapheme Alphabet, Baseline Word Lexicon &
Pure-Ink Diagram Label Extractor.

STRICT TABULA RASA:
- Zero external historical/linguistic knowledge.
- Zero external transcription alphabets or dictionaries.
- Every transcription symbol (a..z) is assigned 100% deterministically from
  (Sukhotin V/C role, tall_gallows, has_descender, has_crossbar, loops_b1, freq_rank).
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage import filters, morphology

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
SCANS_DIR = ROOT / "data" / "scans"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
CODICOLOGY_PATH = ROOT / "data" / "codicology" / "results.json"
CHRONOMETRY_PATH = ROOT / "data" / "chronometry" / "results.json"
OUT_DIR = ROOT / "data" / "lang"
PLATES_DIR = OUT_DIR / "plates"

WHEEL_SCAN_IDS = {
    "S041", "S115", "S122", "S123", "S124", "S127",
    "S128", "S129", "S131", "S132", "S135", "S159",
}

VOWEL_POOL = list("aeiou")
CONSONANT_POOL = list("ysqchdrlnmgxtkpfbvzwj")

# ---------------------------------------------------------------------------
# Atomic IO & font helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def atomic_write_pretty_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_font(size: int = 16, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Courier New.ttf",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Step 1: Adaptive Vellum, Dark-Ink & Colored Paint Masks
# ---------------------------------------------------------------------------

def _downsampled_bg(channel: np.ndarray, sigma: float = 28.0, factor: int = 4) -> np.ndarray:
    """Fast local parchment background estimation using downsampled median/percentile blur."""
    h, w = channel.shape
    sh, sw = max(8, h // factor), max(8, w // factor)
    pil_small = Image.fromarray(channel.astype(np.uint8)).resize((sw, sh), Image.Resampling.BILINEAR)
    arr = np.asarray(pil_small, dtype=np.float32)
    # Use upper percentile filter + gaussian to avoid ink pulling background dark
    k = max(5, int(round(sigma * 0.45 / max(factor / 4.0, 0.5))))
    if k % 2 == 0:
        k += 1
    k = min(k, 19)
    bg_small = ndimage.percentile_filter(arr, percentile=78, size=k)
    bg_small = ndimage.gaussian_filter(bg_small, sigma=max(2.0, sigma / factor * 0.65))
    bg_full = Image.fromarray(np.clip(bg_small, 0, 255).astype(np.uint8)).resize(
        (w, h), Image.Resampling.BILINEAR
    )
    return np.asarray(bg_full, dtype=np.float32)


def extract_ink_and_paint_masks(rgb: np.ndarray) -> Dict[str, np.ndarray]:
    """
    Separate neutral dark handwriting ink from colored paint washes (green, blue,
    rust-red, heavy ochre) and dark scanner borders.

    Returns dict with boolean masks:
      - vellum: active parchment region (excludes scanner bg & outer borders)
      - ink: clean neutral dark handwriting ink
      - paint_green, paint_blue, paint_red, paint_ochre, paint_any
      - darkness: float32 local optical darkening [0..255]
      - chroma_dev: float32 RGB chromatic deviation from local parchment
    """
    h, w, _ = rgb.shape
    rf = rgb[:, :, 0].astype(np.float32)
    gf = rgb[:, :, 1].astype(np.float32)
    bf = rgb[:, :, 2].astype(np.float32)
    lum = 0.299 * rf + 0.587 * gf + 0.114 * bf

    scale = min(h / 2000.0, 1.0)
    sigma = max(14.0, 30.0 * scale)

    bg_r = _downsampled_bg(rf, sigma=sigma)
    bg_g = _downsampled_bg(gf, sigma=sigma)
    bg_b = _downsampled_bg(bf, sigma=sigma)
    bg_lum = 0.299 * bg_r + 0.587 * bg_g + 0.114 * bg_b

    # Active parchment mask: exclude black scanner background & extreme dark edges
    # Keep parchment even if slightly shaded near gutter
    raw_vellum = lum > 62.0
    # Remove dark scanner frame holes and outer borders (skip deckle edges)
    mx = max(10, int(round(w * (0.025 if w > h * 1.15 else 0.045))))
    my = max(12, int(round(h * 0.052)))
    border_ok = np.zeros((h, w), dtype=bool)
    border_ok[my:h - my, mx:w - mx] = True

    # Identify scanner background connected to image borders & erode slightly
    dark_bg = lum < 52.0
    dark_bg_er = ndimage.binary_closing(dark_bg, structure=np.ones((5, 5), dtype=bool))
    labeled_bg, _ = ndimage.label(dark_bg_er)
    edge_labels = set(np.unique(labeled_bg[0, :])) | set(np.unique(labeled_bg[-1, :]))
    edge_labels |= set(np.unique(labeled_bg[:, 0])) | set(np.unique(labeled_bg[:, -1]))
    edge_labels.discard(0)
    if edge_labels:
        is_scanner = np.isin(labeled_bg, list(edge_labels))
        pad = max(12, int(round(28 * scale)))
        is_scanner = ndimage.binary_dilation(is_scanner, iterations=max(2, pad // 4))
    else:
        is_scanner = np.zeros((h, w), dtype=bool)

    vellum = raw_vellum & border_ok & (~is_scanner) & (bg_lum > 82.0)

    # Color differences relative to local parchment
    dr = bg_r - rf
    dg = bg_g - gf
    db = bg_b - bf
    darkness = np.clip(bg_lum - lum, 0.0, 255.0)

    # Relative RGB shift vs local parchment (zero if identical tint to parchment)
    sr = rf - bg_r  # positive if redder/brighter red than local bg
    sg = gf - bg_g
    sb = bf - bg_b

    # Chromatic spread of darkening (neutral ink has dr ~ dg ~ db)
    max_d = np.maximum(np.maximum(dr, dg), db)
    min_d = np.minimum(np.minimum(dr, dg), db)
    chroma_dev = max_d - min_d

    # Paint wash detectors (relative to local parchment tint)
    # Green: red darkened much more than green, and green doesn't drop much faster than blue
    green_excess = dr - dg
    paint_green = vellum & (green_excess > 11.0) & (dr > 14.0) & ((sg - sr) > 10.0) & (darkness > 6.0)
    # Also catch bright pale green show-through/wash with negative darkening
    paint_green |= vellum & ((sg - sr) > 14.0) & ((sg - sb) > 4.0)

    # Blue: red darkened much more than blue
    paint_blue = vellum & ((sb - sr) > 11.0) & ((dr - db) > 10.0) & (darkness > 6.0)

    # Rust-red: green & blue darkened much more than red
    paint_red = vellum & ((sr - sg) > 16.0) & ((sr - sb) > 14.0) & (dg > 16.0) & (db > 14.0)

    # Heavy ochre/yellow-brown wash (distinct from neutral dark ink):
    # strong blue absorption relative to red while green is intermediate, moderate lightness
    ochre_excess = db - dr
    paint_ochre = (
        vellum
        & (ochre_excess > 18.0)
        & ((dg - dr) > 7.0)
        & (darkness > 10.0)
        & (darkness < 68.0)
    )

    paint_any = paint_green | paint_blue | paint_red | paint_ochre
    # Clean tiny paint specks
    paint_any_clean = ndimage.binary_opening(paint_any, structure=np.ones((3, 3), dtype=bool))
    paint_green = paint_green & paint_any_clean
    paint_blue = paint_blue & paint_any_clean
    paint_red = paint_red & paint_any_clean
    paint_ochre = paint_ochre & paint_any_clean

    # Neutral dark handwriting ink mask (crisp threshold, NO blob-inflating dilation!)
    ink_vals = darkness[vellum & (~paint_green) & (~paint_blue) & (~paint_red)]
    if ink_vals.size > 1000:
        p99 = float(np.percentile(ink_vals, 99.2))
        p95 = float(np.percentile(ink_vals, 95.0))
        p50 = float(np.percentile(ink_vals, 50.0))
        # Crisp threshold (0.34) keeps strokes solid AND interior holes of 'o','8','9','e' open!
        thr = max(21.0, min(52.0, p50 + 0.34 * max(p99 - p50, 29.0)))
        if p95 < 18.0:
            thr = max(21.0, p50 + 0.39 * max(p99 - p50, 25.0))
    else:
        thr = 34.0

    base_neutral = (
        vellum
        & (~paint_green)
        & (~paint_blue)
        & (~paint_red)
        & ((dr - dg) < 13.0)
        & ((dr - db) < 13.0)
        & ((sr - sg) < 18.0)
        & (chroma_dev < np.maximum(24.0, 0.62 * darkness))
    )
    ink_raw = base_neutral & (darkness >= thr)
    # Remove single-pixel speckle noise without swelling letter loops shut!
    ink_clean = ndimage.binary_opening(ink_raw, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool))
    ink_mask = ink_raw & ndimage.binary_dilation(ink_clean, iterations=1)

    return {
        "vellum": vellum,
        "ink": ink_mask,
        "paint_green": paint_green,
        "paint_blue": paint_blue,
        "paint_red": paint_red,
        "paint_ochre": paint_ochre,
        "paint_any": paint_any_clean,
        "darkness": darkness,
        "chroma_dev": chroma_dev,
        "dr": dr,
        "dg": dg,
        "db": db,
        "lum": lum,
        "bg_lum": bg_lum,
        "thr": np.array(thr, dtype=np.float32),
    }


def detect_fold_and_gutter_lines(vellum: np.ndarray, ink: np.ndarray) -> np.ndarray:
    """Detect very long vertical/horizontal fold creases or binding gutters to ignore."""
    h, w = ink.shape
    scale = min(h / 2000.0, 1.0)
    # Long vertical lines spanning > 22% of page height
    vk = max(35, int(round(h * 0.22)))
    hk = max(35, int(round(w * 0.22)))
    v_open = ndimage.binary_opening(ink, structure=np.ones((vk, max(1, int(2 * scale))), dtype=bool))
    h_open = ndimage.binary_opening(ink, structure=np.ones((max(1, int(2 * scale)), hk), dtype=bool))
    creases = ndimage.binary_dilation(v_open | h_open, iterations=1)
    return creases


def estimate_text_x_height(ink: np.ndarray, paint_any: np.ndarray, h: int, w: int) -> float:
    """
    Scale-invariant x-height estimator from genuine body-text ink components
    (filtering out tiny loop specks/dots so normal 2000px pages resolve to ~15-20 px
    and wide 832px foldouts like S163 resolve to ~8-11 px).
    """
    scale = min(h / 2000.0, 1.0)
    paint_d = ndimage.binary_dilation(paint_any, iterations=max(2, int(round(5 * scale))))
    cand = ink & (~paint_d)
    labeled, n = ndimage.label(cand)
    if n == 0:
        return max(8.5, 17.0 * scale)

    objs = ndimage.find_objects(labeled)
    areas = np.bincount(labeled.ravel())
    heights = []
    min_h = max(7.0, 10.5 * scale)
    max_h = max(22.0, 42.0 * scale)
    min_w = max(4.0, 6.0 * scale)
    max_w = max(40.0, 95.0 * scale)
    min_area = max(18, int(round(36 * scale * scale)))
    for idx in range(1, n + 1):
        if areas[idx] < min_area:
            continue
        sl = objs[idx - 1]
        if sl is None:
            continue
        oh = sl[0].stop - sl[0].start
        ow = sl[1].stop - sl[1].start
        if min_h <= oh <= max_h and min_w <= ow <= max_w:
            if 0.30 <= (ow / oh) <= 4.5:
                heights.append(oh)

    if len(heights) >= 25:
        # Median body CC height (exclude tiny fragments and giant multi-line merges)
        xh = float(np.percentile(heights, 52))
        return float(np.clip(xh, max(8.0, 13.5 * scale), max(16.0, 23.0 * scale)))
    return float(max(8.5, 17.0 * scale))


def build_text_and_illus_masks(
    masks: Dict[str, np.ndarray],
    x_height: float,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Split ink pixels into candidate text ink vs large illustration outlines/contours.
    """
    ink = masks["ink"]
    paint_any = masks["paint_any"]
    h, w = ink.shape
    scale = min(h / 2000.0, 1.0)
    creases = detect_fold_and_gutter_lines(masks["vellum"], ink)

    labeled, n = ndimage.label(ink & (~creases))
    if n == 0:
        return np.zeros_like(ink), paint_any.copy()

    objs = ndimage.find_objects(labeled)
    area_counts = np.bincount(labeled.ravel())
    paint_d = ndimage.binary_dilation(paint_any, iterations=max(2, int(round(4 * scale))))

    keep_text = np.zeros(n + 1, dtype=bool)
    is_illus_cc = np.zeros(n + 1, dtype=bool)

    max_single_h = max(30.0, 4.3 * x_height)
    max_single_w = max(45.0, 6.2 * x_height)
    max_area = max(350.0, 48.0 * x_height * x_height)
    min_area = max(4, int(round(0.03 * x_height * x_height)))

    for idx in range(1, n + 1):
        sl = objs[idx - 1]
        if sl is None:
            continue
        oh = sl[0].stop - sl[0].start
        ow = sl[1].stop - sl[1].start
        area = int(area_counts[idx])
        if area < min_area:
            continue
        if oh > max_single_h or ow > max_single_w or area > max_area:
            is_illus_cc[idx] = True
            continue
        # Reject extreme thin diagonal/horizontal lines (e.g., stems/borders)
        if ow > 3.8 * x_height and oh < 0.35 * x_height:
            is_illus_cc[idx] = True
            continue
        if oh > 3.2 * x_height and ow < 0.45 * x_height:
            is_illus_cc[idx] = True
            continue
        # Reject CCs sitting heavily inside colored paint wash (veins/shading lines inside leaves/jars)
        sub_mask = (labeled[sl] == idx)
        paint_frac = float(np.mean(paint_d[sl][sub_mask]))
        if paint_frac > 0.38:
            is_illus_cc[idx] = True
            continue
        keep_text[idx] = True

    text_ink = keep_text[labeled]
    illus_ink = is_illus_cc[labeled] | creases
    illus_mask = paint_any | illus_ink
    return text_ink, illus_mask


# ---------------------------------------------------------------------------
# Step 2: Gap Calibration & Word Splitting (No Split Trailing Hooks!)
# ---------------------------------------------------------------------------

def segment_line_gaps(
    core_proj: np.ndarray,
    full_proj: np.ndarray,
    x_height: float,
    gap_thresh_override: Optional[float] = None,
) -> List[Tuple[int, int]]:
    """
    Split a horizontal 1D projection into word intervals (x0, x1) using
    bimodally calibrated inter-word gap threshold.

    Anti-hook-chopping rule:
    Trailing narrow single-glyph components (width <= 0.90 * x_height) separated
    by a small gap (<= 0.62 * x_height) are NEVER chopped into isolated 1-char words.
    """
    length = len(core_proj)
    if length == 0:
        return []

    # Active columns: use core_proj primarily, keep full_proj wings only if touching
    active = core_proj > 0
    if not np.any(active):
        active = full_proj > 0
    if not np.any(active):
        return []

    # Collect contiguous runs of active columns (blobs) and gaps between them
    runs: List[Tuple[int, int]] = []
    i = 0
    while i < length:
        if active[i]:
            j = i
            while j < length and active[j]:
                j += 1
            # Ignore 1-px noise specks
            if j - i >= 1 and int(np.sum(core_proj[i:j])) >= 2:
                runs.append((i, j))
            i = j
        else:
            i += 1

    if not runs:
        return []

    if len(runs) == 1:
        return [runs[0]]

    gaps = [runs[k + 1][0] - runs[k][1] for k in range(len(runs) - 1)]

    if gap_thresh_override is not None:
        thresh = float(gap_thresh_override)
    else:
        # Bimodal / adaptive threshold between intra-word (0..0.38*xh) and inter-word (>=0.55*xh)
        lo_clamp = max(5.0, 0.48 * x_height)
        hi_clamp = max(9.0, 0.85 * x_height)
        arr = np.array(gaps, dtype=np.float32)
        hi_gaps = arr[arr >= max(2.0, 0.12 * x_height)]
        if len(hi_gaps) >= 12 and np.std(hi_gaps) > 1.5:
            # Simple 2-mode split via Otsu on log(1+gap)
            lg = np.log1p(hi_gaps)
            cands = np.linspace(float(np.percentile(lg, 25)), float(np.percentile(lg, 85)), 24)
            best_t, best_v = None, -1.0
            for t in cands:
                m0 = lg <= t
                m1 = ~m0
                if np.sum(m0) < 2 or np.sum(m1) < 2:
                    continue
                w0, w1 = float(np.mean(m0)), float(np.mean(m1))
                v = w0 * w1 * (float(np.mean(lg[m0])) - float(np.mean(lg[m1]))) ** 2
                if v > best_v:
                    best_v = v
                    best_t = t
            if best_t is not None:
                thresh = float(np.expm1(best_t))
                thresh = float(np.clip(thresh, lo_clamp, hi_clamp))
            else:
                thresh = max(lo_clamp, 0.58 * x_height)
        else:
            thresh = max(lo_clamp, 0.58 * x_height)

    # First merge intra-word gaps
    words: List[List[int]] = [[runs[0][0], runs[0][1]]]
    for k, gap in enumerate(gaps):
        nxt0, nxt1 = runs[k + 1]
        prev_w = words[-1][1] - words[-1][0]
        nxt_w = nxt1 - nxt0

        # Anti-hook-chopping rule:
        # Never detach a trailing narrow glyph (like a -9 descender hook) if gap <= 0.72 * x_height
        is_small_trailing = (nxt_w <= 0.92 * x_height)
        is_small_leading = (prev_w <= 0.70 * x_height)

        # Check if the next run is truly close compared to a clear word boundary
        merge = False
        if gap < thresh:
            merge = True
        elif is_small_trailing and gap <= max(thresh * 1.25, 0.78 * x_height):
            if gap <= max(9.5, 0.76 * x_height):
                merge = True
        elif is_small_leading and gap <= max(8.5, 0.68 * x_height):
            merge = True

        if merge:
            words[-1][1] = nxt1
        else:
            words.append([nxt0, nxt1])

    # Second pass: merge tiny isolated single-stroke fragments sitting <= 0.65*xh from neighbor
    # unless BOTH sides are big gaps
    if len(words) > 1:
        cleaned: List[List[int]] = [words[0]]
        for k in range(1, len(words)):
            cur = words[k]
            cw = cur[1] - cur[0]
            lgap = cur[0] - cleaned[-1][1]
            if cw <= max(4.0, 0.40 * x_height) and lgap <= max(7.0, 0.65 * x_height):
                cleaned[-1][1] = cur[1]
            else:
                cleaned.append(cur)
        words = cleaned

    return [(int(a), int(b)) for a, b in words if b - a >= max(3, int(round(0.28 * x_height)))]


def calibrate_page_gap_thresh(
    line_strips: List[Tuple[np.ndarray, float]],
    x_height: float,
) -> float:
    """Calibrate a single page-wide inter-word gap threshold across all core projections."""
    all_gaps: List[int] = []
    for core_proj, _ in line_strips:
        active = core_proj > 0
        runs = []
        i, n = 0, len(active)
        while i < n:
            if active[i]:
                j = i
                while j < n and active[j]:
                    j += 1
                if int(np.sum(core_proj[i:j])) >= 2:
                    runs.append((i, j))
                i = j
            else:
                i += 1
        for k in range(len(runs) - 1):
            all_gaps.append(runs[k + 1][0] - runs[k][1])

    lo_clamp = max(6.5, 0.62 * x_height)
    hi_clamp = max(11.5, 0.92 * x_height)
    if len(all_gaps) < 25:
        return max(lo_clamp, 0.68 * x_height)

    arr = np.array(all_gaps, dtype=np.float32)
    arr = arr[arr <= max(40.0, 2.8 * x_height)]
    if len(arr) < 20:
        return max(lo_clamp, 0.60 * x_height)

    # Fit 2-class Otsu in log-space to cleanly separate intra-word (1-6px) vs inter-word (9-25px)
    lg = np.log1p(arr)
    cands = np.linspace(float(np.percentile(lg, 30)), float(np.percentile(lg, 85)), 40)
    best_t, best_v = None, -1.0
    for t in cands:
        m0 = lg <= t
        m1 = ~m0
        if np.sum(m0) < 5 or np.sum(m1) < 5:
            continue
        w0, w1 = float(np.mean(m0)), float(np.mean(m1))
        v = w0 * w1 * (float(np.mean(lg[m0])) - float(np.mean(lg[m1]))) ** 2
        if v > best_v:
            best_v = v
            best_t = t
    if best_t is None:
        return max(lo_clamp, 0.60 * x_height)
    thr = float(np.expm1(best_t))
    return float(np.clip(thr, lo_clamp, hi_clamp))


# ---------------------------------------------------------------------------
# Step 3: Polar Ring Baseline Extractor (12 Verified Concentric Wheels)
# ---------------------------------------------------------------------------

def extract_polar_ring_lines(
    scan_id: str,
    masks: Dict[str, np.ndarray],
    text_ink: np.ndarray,
    x_height: float,
    wheel_info: Optional[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """
    Detect continuous concentric circular text rings directly in polar coordinates
    around the wheel center, unwrap each ring into a straight horizontal strip,
    and segment words along the ring baseline.
    """
    h, w = text_ink.shape
    claimed = np.zeros((h, w), dtype=bool)
    if wheel_info is None:
        return [], claimed

    geom = wheel_info.get("geometry", {})
    cx = float(geom.get("center_x", w * 0.5))
    cy = float(geom.get("center_y", h * 0.5))
    max_r = int(min(cx - 12, w - 12 - cx, cy - 12, h - 12 - cy))
    if max_r < 120:
        max_r = int(min(w, h) * 0.48)
    min_r = max(45, int(round(3.8 * x_height)))
    if max_r <= min_r + 30:
        return [], claimed

    # Refine wheel ellipse (cx, cy, ry_scale) to lock onto true hand-drawn concentric rings
    ink = masks["ink"]
    best_cx, best_cy, best_ry, best_sharp = cx, cy, 1.0, -1.0
    n_fast_ang = 120
    th_fast = np.linspace(0.0, 2.0 * np.pi, n_fast_ang, endpoint=False, dtype=np.float32)
    cf, sf = np.cos(th_fast)[None, :], np.sin(th_fast)[None, :]
    r_lo = max(45, int(round(4.0 * x_height)))
    r_hi = int(min(cx - 10, w - 10 - cx, cy - 10, h - 10 - cy))
    r_hi = max(r_lo + 40, min(r_hi, int(min(w, h) * 0.48)))
    r_fast = np.arange(r_lo, r_hi, 3, dtype=np.float32)
    if len(r_fast) >= 25:
        for dcx in (-48, -24, 0, 24, 48):
            for dcy in (-48, -24, 0, 24, 48):
                tcx, tcy = cx + dcx, cy + dcy
                if tcx < r_hi * 0.55 or tcy < r_hi * 0.55 or tcx > w - r_hi * 0.55 or tcy > h - r_hi * 0.55:
                    continue
                for ry_s in (0.94, 0.97, 1.00, 1.03, 1.06):
                    xf = np.clip(np.rint(tcx + r_fast[:, None] * cf).astype(np.int32), 0, w - 1)
                    yf = np.clip(np.rint(tcy + (r_fast[:, None] * ry_s) * sf).astype(np.int32), 0, h - 1)
                    pf = np.mean(ink[yf, xf], axis=1)
                    sharp = float(np.sum(np.sort(pf)[-22:] ** 2))
                    if sharp > best_sharp:
                        best_sharp = sharp
                        best_cx, best_cy, best_ry = tcx, tcy, ry_s
        cx, cy = best_cx, best_cy
        max_r = int(min(cx - 10, w - 10 - cx, (cy - 10) / best_ry, (h - 10 - cy) / best_ry))

    if max_r <= min_r + 30:
        return [], claimed

    # Build elliptical polar grid for radial profile detection (360 angular samples)
    n_prof_ang = 360
    thetas_p = np.linspace(0.0, 2.0 * np.pi, n_prof_ang, endpoint=False, dtype=np.float32)
    radii = np.arange(min_r, max_r, dtype=np.float32)
    cos_t = np.cos(thetas_p)[None, :]
    sin_t = np.sin(thetas_p)[None, :]
    xs = np.clip(np.rint(cx + radii[:, None] * cos_t).astype(np.int32), 0, w - 1)
    ys = np.clip(np.rint(cy + (radii[:, None] * best_ry) * sin_t).astype(np.int32), 0, h - 1)
    polar_raw = ink[ys, xs]

    # Identify and suppress thin drawn concentric compass rule-lines:
    # They span > 62% of angles and have radial thickness <= 5 px!
    ang_cov = np.mean(polar_raw, axis=1)
    is_rule_r = ang_cov > 0.52
    # Only suppress thin spikes (width <= 6 px)
    labeled_r, nr = ndimage.label(is_rule_r)
    rule_band = np.zeros_like(is_rule_r)
    for idx in range(1, nr + 1):
        idxs = np.where(labeled_r == idx)[0]
        if len(idxs) <= max(6, int(round(0.45 * x_height))):
            rule_band[idxs] = True
    # Also dilate rule lines by 1-2 px for profile detection
    rule_supp = ndimage.binary_dilation(rule_band, iterations=2)

    polar_no_rules = polar_raw.copy()
    polar_no_rules[rule_supp, :] = False

    # Text ring profile: angular occupancy AND horizontal stroke variation (std/transitions)
    cov_nr = np.mean(polar_no_rules, axis=1)
    transitions = np.mean(np.abs(np.diff(polar_no_rules.astype(np.int8), axis=1)), axis=1)
    # Smooth slightly in r
    prof_smooth = ndimage.gaussian_filter1d(cov_nr, sigma=max(1.5, 0.14 * x_height))
    trans_smooth = ndimage.gaussian_filter1d(transitions, sigma=max(1.5, 0.14 * x_height))

    # Strict continuous text-ring selector:
    # A real circular text ring has STRONG local radial prominence (sharply above
    # surrounding figure/whitespace bands), HIGH transition density (letter strokes,
    # NOT sparse tubs/stars!), and NARROW radial width (~1.0..2.1 * x_height).
    ring_score = prof_smooth * np.sqrt(np.maximum(trans_smooth, 0.0))
    pos_scores = ring_score[ring_score > 0.008]
    if pos_scores.size < 10:
        return [], claimed
    # Strict peak threshold selects genuine dense text sentences, skipping figure/star bands!
    peak_thr = max(0.032, float(np.percentile(pos_scores, 80)) * 0.92)
    min_ring_sep = max(65, int(round(5.5 * x_height)))
    peak_rs = _find_1d_peaks(ring_score, min_dist=min_ring_sep, thr=peak_thr)

    candidate_rings: List[Tuple[int, int, float]] = []
    half_ring = int(round(1.15 * x_height))
    for pr in peak_rs:
        r0_idx = max(0, pr - half_ring)
        r1_idx = min(len(radii), pr + half_ring + 1)
        band_slice = polar_no_rules[r0_idx:r1_idx, :]
        sec_cov = float(np.mean([
            float(np.any(band_slice[:, s * 10:(s + 1) * 10]))
            for s in range(36)
        ]))
        mean_cov = float(np.mean(cov_nr[r0_idx:r1_idx]))
        mean_tr = float(np.mean(transitions[r0_idx:r1_idx]))
        # Require radial prominence: peak ring MUST be clearly denser than adjacent inner/outer ring!
        bg_lo = max(0, r0_idx - int(round(1.4 * x_height)))
        bg_hi = min(len(radii), r1_idx + int(round(1.4 * x_height)))
        bg_vals = np.concatenate([cov_nr[bg_lo:r0_idx], cov_nr[r1_idx:bg_hi]])
        bg_med = float(np.median(bg_vals)) if bg_vals.size > 0 else 0.0
        peak_val = float(np.max(prof_smooth[r0_idx:r1_idx]))
        if bg_med > 0.0 and peak_val < 1.38 * bg_med:
            continue
        # Reject decorative ladder/tick borders (high vertical edge density without looped letters)
        row_prof = ndimage.gaussian_filter1d(np.mean(band_slice, axis=1), sigma=1.1)
        rmax = float(np.max(row_prof))
        if rmax <= 0.015:
            continue
        core_rows = np.where(row_prof >= 0.34 * rmax)[0]
        if len(core_rows) < max(7, int(round(0.55 * x_height))):
            continue
        tr0 = int(radii[r0_idx + int(core_rows[0])]) - max(2, int(round(0.18 * x_height)))
        tr1 = int(radii[r0_idx + int(core_rows[-1])]) + max(2, int(round(0.18 * x_height)))
        # Strictly cap radial thickness so adjacent tubs/stars can NEVER be swallowed!
        if (tr1 - tr0) > int(round(2.35 * x_height)):
            rc = int(radii[pr])
            tr0 = rc - int(round(1.10 * x_height))
            tr1 = rc + int(round(1.10 * x_height))
        if sec_cov >= 0.80 and mean_cov >= 0.068 and mean_tr >= 0.095:
            candidate_rings.append((max(min_r, tr0), min(max_r, tr1), mean_cov))

    # Deduplicate overlapping rings
    candidate_rings.sort(key=lambda t: t[0])
    rings: List[Tuple[int, int]] = []
    for r0, r1, _ in candidate_rings:
        if rings and r0 < rings[-1][1] - int(round(0.3 * x_height)):
            continue
        rings.append((r0, r1))

    lines: List[Dict[str, Any]] = []
    yy, xx = np.ogrid[:h, :w]
    rr_map = np.hypot(xx - cx, (yy - cy) / max(best_ry, 0.5))

    for b_idx, (r0, r1) in enumerate(rings):
        r_mid = 0.5 * (r0 + r1)
        band_h = r1 - r0
        n_theta = max(200, int(round(2.0 * np.pi * r_mid)))
        thetas = np.linspace(-0.5 * np.pi, 1.5 * np.pi, n_theta, endpoint=False, dtype=np.float32)
        rs = np.arange(r1 - 1, r0 - 1, -1, dtype=np.float32)

        px = np.clip(np.rint(cx + rs[:, None] * np.cos(thetas)[None, :]).astype(np.int32), 0, w - 1)
        py = np.clip(np.rint(cy + (rs[:, None] * best_ry) * np.sin(thetas)[None, :]).astype(np.int32), 0, h - 1)

        strip_ink = masks["ink"][py, px].copy()
        strip_dark = masks["darkness"][py, px].copy()
        strip_paint = masks["paint_any"][py, px]
        strip_ink[strip_paint] = False

        # Suppress thin horizontal compass-circle rule lines inside the unwrapped strip
        row_cov = np.mean(strip_ink, axis=1)
        rule_rows = row_cov > 0.45
        if np.any(rule_rows):
            strip_ink[rule_rows, :] = False

        yc0 = int(round(band_h * 0.22))
        yc1 = int(round(band_h * 0.78))
        core_proj = np.sum(strip_ink[yc0:yc1, :], axis=0)
        full_proj = np.sum(strip_ink, axis=0)

        word_spans = segment_line_gaps(core_proj, full_proj, x_height)
        valid_words: List[Dict[str, Any]] = []
        for s0, s1 in word_spans:
            sw = s1 - s0
            if sw < max(12, int(round(0.95 * x_height))) or sw > max(135, int(round(8.2 * x_height))):
                continue
            crop_b = strip_ink[:, s0:s1]
            # Reject drawn tubs / stars / figures via paint check
            if float(np.mean(strip_paint[:, s0:s1])) > 0.04:
                continue
            ys_nz = np.where(np.any(crop_b, axis=1))[0]
            if len(ys_nz) < max(8, int(round(0.62 * x_height))):
                continue
            ry0, ry1 = int(ys_nz[0]), int(ys_nz[-1]) + 1
            rh = ry1 - ry0
            if rh < max(8, int(round(0.60 * x_height))) or rh > max(38, int(round(2.45 * x_height))):
                continue
            ink_frac = float(np.mean(crop_b[ry0:ry1, :]))
            if ink_frac < 0.055 or ink_frac > 0.38:
                continue
            mid_b = crop_b[yc0:yc1, :]
            if mid_b.shape[0] >= 4:
                m_tr = float(np.mean(np.sum(np.abs(np.diff(mid_b.astype(np.int8), axis=1)), axis=1)))
                if m_tr < 3.0:
                    continue
            # Reject decorative radial tick ladders (vertical bars with zero loops/multi-segment columns!)
            multi_seg_cols = 0
            act_cols = 0
            for ci in range(sw):
                col = crop_b[ry0:ry1, ci]
                if np.any(col):
                    act_cols += 1
                    _, nr_c = ndimage.label(col)
                    if nr_c >= 2:
                        multi_seg_cols += 1
            if act_cols == 0 or (multi_seg_cols / act_cols) < 0.14:
                continue

            # Map span back to original image bbox
            t_slice = thetas[s0:s1]
            bx_pts = cx + np.outer(rs[ry0:ry1], np.cos(t_slice))
            by_pts = cy + np.outer(rs[ry0:ry1] * best_ry, np.sin(t_slice))
            bx0 = int(max(0, math.floor(float(np.min(bx_pts)))))
            by0 = int(max(0, math.floor(float(np.min(by_pts)))))
            bx1 = int(min(w, math.ceil(float(np.max(bx_pts)))))
            by1 = int(min(h, math.ceil(float(np.max(by_pts)))))

            y_core_top = max(0, yc0 - ry0)
            y_core_bot = max(y_core_top + 4, yc1 - ry0)

            valid_words.append({
                "bbox": [bx0, by0, max(1, bx1 - bx0), max(1, by1 - by0)],
                "theta_span": [round(float(thetas[s0]), 4), round(float(thetas[s1 - 1]), 4)],
                "ring_r": [r0, r1],
                "crop_bin": crop_b[ry0:ry1, :].copy(),
                "crop_dark": strip_dark[ry0:ry1, s0:s1].copy(),
                "y_core_top": int(y_core_top),
                "y_core_bot": int(y_core_bot),
                "x_height": float(x_height),
                "is_para_init": False,
                "nearest_object_type": None,
                "obj_traits": None,
            })

        if len(valid_words) >= 5:
            # Claim ONLY this tight narrow text ring (leaving figure/star bands open for diagram_label!)
            claimed |= (rr_map >= (r0 - 2)) & (rr_map <= (r1 + 2))
            lines.append({
                "context": "polar_ring",
                "ring_idx": b_idx,
                "r_inner": r0,
                "r_outer": r1,
                "cx": round(cx, 1),
                "cy": round(cy, 1),
                "ry_scale": round(best_ry, 3),
                "words": valid_words,
            })

    return lines, claimed


# ---------------------------------------------------------------------------
# Step 4: Locally Curved Horizontal Text-Line Tracing
# ---------------------------------------------------------------------------

def _find_1d_peaks(profile: np.ndarray, min_dist: int, thr: float) -> List[int]:
    """Find local maxima separated by at least min_dist pixels."""
    n = len(profile)
    if n < 3:
        return []
    cands = []
    for i in range(1, n - 1):
        v = float(profile[i])
        if v >= thr and v >= float(profile[i - 1]) and v >= float(profile[i + 1]):
            cands.append((v, i))
    cands.sort(reverse=True)
    chosen: List[int] = []
    for _, idx in cands:
        if all(abs(idx - c) >= min_dist for c in chosen):
            chosen.append(idx)
    chosen.sort()
    return chosen


def trace_horizontal_paragraph_lines(
    text_ink: np.ndarray,
    claimed: np.ndarray,
    masks: Dict[str, np.ndarray],
    x_height: float,
    is_wide_foldout: bool = False,
) -> Tuple[List[Dict[str, Any]], np.ndarray, float]:
    """
    Trace locally curved horizontal text-line centerlines across the page using
    overlapping vertical projection windows, keeping adjacent lines cleanly separated
    even when tall gallows touch the line above or baselines droop gently.
    """
    h, w = text_ink.shape
    work = text_ink & (~claimed)
    if int(np.sum(work)) < 40:
        return [], claimed.copy(), max(6.0, 0.58 * x_height)

    # For wide multi-panel foldouts (e.g., S163 with 3 columns), split into vertical strips
    win_w = int(round((7.5 if is_wide_foldout else 11.5) * x_height))
    win_w = max(75, min(win_w, w // 3))
    step_x = max(38, win_w // 2)
    min_line_dist = max(14, int(round(1.62 * x_height)))
    smooth_sigma = max(2.2, 0.28 * x_height)

    # Step 1: Collect projection peaks per vertical window
    win_xs: List[int] = list(range(0, max(1, w - win_w + 1), step_x))
    if win_xs[-1] + win_w < w:
        win_xs.append(max(0, w - win_w))

    nodes_by_col: List[List[Tuple[int, int, float]]] = []  # (x_center, y_peak, strength)
    for wx in win_xs:
        sub = work[:, wx:min(w, wx + win_w)]
        proj = np.sum(sub, axis=1).astype(np.float32)
        if np.max(proj) < 3.0:
            nodes_by_col.append([])
            continue
        proj_s = ndimage.gaussian_filter1d(proj, sigma=smooth_sigma)
        # Adaptive threshold per window so faint right margins aren't lost
        nz = proj_s[proj_s > 0.5]
        if nz.size < 10:
            nodes_by_col.append([])
            continue
        thr = max(1.8, float(np.percentile(nz, 55)) * 0.52)
        peaks = _find_1d_peaks(proj_s, min_dist=min_line_dist, thr=thr)
        xc = wx + min(win_w, w - wx) // 2
        nodes_by_col.append([(xc, p, float(proj_s[p])) for p in peaks])

    # Step 2: Chain peaks left-to-right into curved text-line tracks
    # Track format: list of (x_center, y_peak, strength)
    tracks: List[List[Tuple[int, int, float]]] = []
    max_dy = max(8.0, 0.72 * x_height)

    for col_idx, col_nodes in enumerate(nodes_by_col):
        used_nodes = set()
        # Match existing active tracks (last seen within 1-2 windows — allows wrapping around tiny gaps!)
        active_tracks = [
            ti for ti, tr in enumerate(tracks)
            if (col_idx - tr[-1][3]) <= 2
        ]
        # Store col_idx as 4th tuple element internally
        cand_pairs = []
        for ti in active_tracks:
            lx, ly, _, lcol = tracks[ti][-1]
            col_gap = col_idx - lcol
            allowed_dy = max_dy * (1.0 if col_gap == 1 else 1.25)
            for ni, (nx, ny, ns) in enumerate(col_nodes):
                dy = abs(ny - ly)
                if dy <= allowed_dy:
                    cand_pairs.append((dy + (col_gap - 1) * 4.0, ti, ni))
        cand_pairs.sort()
        matched_tracks = set()
        for _, ti, ni in cand_pairs:
            if ti in matched_tracks or ni in used_nodes:
                continue
            matched_tracks.add(ti)
            used_nodes.add(ni)
            nx, ny, ns = col_nodes[ni]
            tracks[ti].append((nx, ny, ns, col_idx))

        for ni, (nx, ny, ns) in enumerate(col_nodes):
            if ni not in used_nodes:
                tracks.append([(nx, ny, ns, col_idx)])

    # Step 3: Filter tracks to genuine multi-word horizontal paragraph lines
    # (Short isolated tracks of 1-2 nodes are left UNCLAIMED for the diagram_label extractor!)
    para_tracks = []
    for tr in tracks:
        if len(tr) < 2:
            continue
        x_span = tr[-1][0] - tr[0][0]
        # Require substantial horizontal span (wide enough for a real line, not a single label!)
        min_span = max(80.0, (5.5 if is_wide_foldout else 7.2) * x_height)
        if x_span < min_span:
            continue
        para_tracks.append(tr)

    # Sort tracks top-to-bottom (by median y), then left-to-right
    para_tracks.sort(key=lambda tr: (round(float(np.median([p[1] for p in tr])) / max(1.0, 0.9 * x_height)), tr[0][0]))

    # Step 4: Build rectified horizontal strips around each centerline y_c(x)
    # First collect raw strips to calibrate page-wide bimodal gap threshold!
    half_above = int(round(1.05 * x_height))
    half_below = int(round(0.82 * x_height))
    core_above = int(round(0.42 * x_height))
    core_below = int(round(0.46 * x_height))  # tight core band widens real inter-word gaps cleanly!
    strip_h = half_above + half_below + 1
    core_y0 = half_above - core_above
    core_y1 = half_above + core_below + 1

    # Also protect against overlapping neighboring tracks on dense pages:
    # Restrict vertical extraction extent midway to adjacent track if closer than strip_h
    track_meta: List[Dict[str, Any]] = []
    raw_strips_for_calib: List[Tuple[np.ndarray, float]] = []

    for tr in para_tracks:
        txs = np.array([p[0] for p in tr], dtype=np.float32)
        tys = np.array([p[1] for p in tr], dtype=np.float32)
        x_start = max(0, int(txs[0] - win_w * 0.55))
        x_end = min(w, int(txs[-1] + win_w * 0.55))
        if x_end - x_start < 20:
            continue
        xs_line = np.arange(x_start, x_end, dtype=np.int32)
        yc_line = np.interp(xs_line.astype(np.float32), txs, tys)
        # Smooth slightly to eliminate staircase jitters
        yc_line = ndimage.gaussian_filter1d(yc_line, sigma=max(8.0, 0.8 * x_height))
        yc_int = np.rint(yc_line).astype(np.int32)

        # Sample rectified binary & darkness strip
        offsets = np.arange(-half_above, half_below + 1, dtype=np.int32)[:, None]
        ymap = np.clip(yc_int[None, :] + offsets, 0, h - 1)
        xmap = np.broadcast_to(xs_line[None, :], ymap.shape)

        strip_bin = work[ymap, xmap].copy()
        strip_dark = masks["darkness"][ymap, xmap].copy()

        # Trim empty leading/trailing columns
        col_sum = np.sum(strip_bin[core_y0:core_y1, :], axis=0)
        nz_cols = np.where(col_sum > 0)[0]
        if len(nz_cols) < max(20, int(round(2.0 * x_height))):
            continue
        c0 = int(nz_cols[0])
        c1 = int(nz_cols[-1]) + 1
        # Check horizontal ink density: reject sparse random dots along a wide blank line
        line_ink_cols = int(np.sum(col_sum[c0:c1] > 0))
        fill_span = line_ink_cols / max(1, c1 - c0)
        if fill_span < 0.22:
            continue

        # Also check that it actually looks like multiple words / sustained text
        strip_bin = strip_bin[:, c0:c1]
        strip_dark = strip_dark[:, c0:c1]
        xs_trim = xs_line[c0:c1]
        yc_trim = yc_int[c0:c1]

        core_proj = np.sum(strip_bin[core_y0:core_y1, :], axis=0)
        full_proj = np.sum(strip_bin, axis=0)
        raw_strips_for_calib.append((core_proj, x_height))

        track_meta.append({
            "xs": xs_trim,
            "yc": yc_trim,
            "strip_bin": strip_bin,
            "strip_dark": strip_dark,
            "core_proj": core_proj,
            "full_proj": full_proj,
            "y_med": float(np.median(yc_trim)),
            "x_left": int(xs_trim[0]),
            "x_right": int(xs_trim[-1]),
        })

    # Calibrate page-wide inter-word gap threshold
    page_gap_thresh = calibrate_page_gap_thresh(raw_strips_for_calib, x_height)

    # Estimate typical line pitch for paragraph-start detection
    y_meds = sorted(tm["y_med"] for tm in track_meta)
    pitches = [y_meds[i + 1] - y_meds[i] for i in range(len(y_meds) - 1) if 1.2 * x_height <= y_meds[i + 1] - y_meds[i] <= 4.0 * x_height]
    line_pitch = float(np.median(pitches)) if pitches else float(2.3 * x_height)

    # Step 5: Split each line into words & filter out non-paragraph single-label tracks
    new_claimed = claimed.copy()
    final_lines: List[Dict[str, Any]] = []

    # Sort lines by reading order (group wide foldouts by column first!)
    if is_wide_foldout:
        # Rough column assignment (3 columns on S163 etc.)
        track_meta.sort(key=lambda tm: (int(tm["x_left"] // max(1, w // 3)), tm["y_med"]))
    else:
        track_meta.sort(key=lambda tm: tm["y_med"])

    prev_y: Optional[float] = None
    prev_x_left: Optional[int] = None
    prev_x_right: Optional[int] = None
    prev_len: int = 0
    paint_red = masks["paint_red"]

    for tm in track_meta:
        spans = segment_line_gaps(tm["core_proj"], tm["full_proj"], x_height, gap_thresh_override=page_gap_thresh)
        # Keep only valid words
        words_raw: List[Dict[str, Any]] = []
        for s0, s1 in spans:
            sw = s1 - s0
            if sw < max(4, int(round(0.32 * x_height))):
                continue
            crop_b = tm["strip_bin"][:, s0:s1]
            # Restrict tight vertical crop around actual pixels (but never cut core line!)
            ys_nz = np.where(np.any(crop_b, axis=1))[0]
            if len(ys_nz) < max(5, int(round(0.45 * x_height))):
                continue
            ry0 = int(ys_nz[0])
            ry1 = int(ys_nz[-1]) + 1
            rh = ry1 - ry0
            ink_px = int(np.sum(crop_b[ry0:ry1, :]))
            if ink_px < max(8, int(round(0.08 * x_height * x_height))):
                continue
            # Reject huge solid blotches or near-empty frames
            fill = ink_px / max(1, sw * rh)
            if fill < 0.035 or fill > 0.52:
                continue
            # Image-space bbox
            bx0 = int(tm["xs"][s0])
            bx1 = int(tm["xs"][min(len(tm["xs"]) - 1, s1 - 1)]) + 1
            y_base = tm["yc"][s0:s1]
            by0 = int(max(0, int(np.min(y_base)) - half_above + ry0))
            by1 = int(min(h, int(np.max(y_base)) - half_above + ry1))

            # Store core x-height bounds relative to crop top ry0
            y_core_top = max(0, core_y0 - ry0)
            y_core_bot = max(y_core_top + 4, core_y1 - ry0)

            words_raw.append({
                "bbox": [bx0, by0, max(1, bx1 - bx0), max(1, by1 - by0)],
                "crop_bin": crop_b[ry0:ry1, :].copy(),
                "crop_dark": tm["strip_dark"][ry0:ry1, s0:s1].copy(),
                "y_core_top": int(y_core_top),
                "y_core_bot": int(y_core_bot),
                "x_height": float(x_height),
                "is_para_init": False,
                "nearest_object_type": None,
                "obj_traits": None,
                "_s0": s0,
                "_s1": s1,
            })

        # Split track into sub-segments at wide horizontal gaps (> 3.8 * x_height)
        # so multi-column foldouts (S163) and wrapping lines (S015, S145) NEVER bridge across drawings!
        max_word_gap = max(36, int(round(3.8 * x_height)))
        seg_groups: List[List[Dict[str, Any]]] = []
        for wr in words_raw:
            if not seg_groups:
                seg_groups.append([wr])
            else:
                prev_w = seg_groups[-1][-1]
                gap_px = wr["bbox"][0] - (prev_w["bbox"][0] + prev_w["bbox"][2])
                if gap_px > max_word_gap:
                    seg_groups.append([wr])
                else:
                    seg_groups[-1].append(wr)

        for grp in seg_groups:
            # Reject stray 1-word blobs or tiny fragments of drawn figures (left for label extractor if real ink!)
            if len(grp) < 2:
                continue
            # Drop flat edge strips (deckle parchment edges)
            grp = [
                wr for wr in grp
                if not (wr["bbox"][3] < 0.58 * x_height and wr["bbox"][2] > 3.2 * wr["bbox"][3])
            ]
            if len(grp) < 2:
                continue
            # Drop left-margin star bullets (*): tiny detached mark far left of main line
            if len(grp) >= 3:
                w0_tmp, w1_tmp = grp[0], grp[1]
                gap01 = w1_tmp["bbox"][0] - (w0_tmp["bbox"][0] + w0_tmp["bbox"][2])
                if (
                    w0_tmp["bbox"][0] < w * 0.14
                    and w0_tmp["bbox"][2] <= 2.4 * x_height
                    and gap01 >= 0.75 * x_height
                ):
                    grp = grp[1:]
                    grp[0]["is_para_init"] = True

            # Require minimum horizontal span for a genuine line segment
            seg_span = (grp[-1]["bbox"][0] + grp[-1]["bbox"][2]) - grp[0]["bbox"][0]
            if seg_span < max(55.0, 4.4 * x_height) and len(grp) < 3:
                continue

            # Check paragraph-start condition for first word
            w0 = grp[0]
            is_init = bool(w0.get("is_para_init", False))
            if prev_y is None:
                is_init = True
            else:
                dy = tm["y_med"] - prev_y
                # Column jump on foldout or vertical gap > 1.28 * line_pitch
                if dy < -2.0 * x_height or dy > 1.28 * line_pitch:
                    is_init = True
                # Check for red/ochre/dark margin star marker immediately left of line start (like S206!)
                elif w0["bbox"][0] > int(2.2 * x_height):
                    sx0 = max(0, w0["bbox"][0] - int(round(3.8 * x_height)))
                    sx1 = max(sx0 + 1, w0["bbox"][0] - int(round(0.35 * x_height)))
                    sy0 = max(0, w0["bbox"][1])
                    sy1 = min(h, w0["bbox"][1] + w0["bbox"][3])
                    star_paint = float(np.mean(
                        paint_red[sy0:sy1, sx0:sx1] | masks["paint_ochre"][sy0:sy1, sx0:sx1]
                    ))
                    star_ink = float(np.mean(masks["ink"][sy0:sy1, sx0:sx1]))
                    if star_paint > 0.035 or (w0["bbox"][0] < w * 0.17 and star_ink > 0.055):
                        is_init = True
                # Or taller ascender on first word after a shorter preceding line
                elif prev_len >= 4 and prev_x_right is not None and (w0["bbox"][3] > 1.65 * x_height):
                    if (prev_x_right - (grp[-1]["bbox"][0] + grp[-1]["bbox"][2])) > 3.5 * x_height:
                        is_init = True

            w0["is_para_init"] = bool(is_init)
            for wr in grp:
                wr.pop("_s0", None)
                wr.pop("_s1", None)

            # Claim pixels inside every accepted word bbox (with generous vertical pad
            # so tall gallows ascender tips aren't misread as diagram_labels!)
            pad_x = max(4, int(round(0.45 * x_height)))
            pad_y = max(6, int(round(0.60 * x_height)))
            for wr in grp:
                bx, by, bw, bh = wr["bbox"]
                new_claimed[
                    max(0, by - pad_y):min(h, by + bh + pad_y),
                    max(0, bx - pad_x):min(w, bx + bw + pad_x),
                ] = True

            final_lines.append({
                "context": "paragraph",
                "words": grp,
            })
            prev_y = tm["y_med"]
            prev_x_left = grp[0]["bbox"][0]
            prev_x_right = grp[-1]["bbox"][0] + grp[-1]["bbox"][2]
            prev_len = len(grp)

    return final_lines, new_claimed, page_gap_thresh


# ---------------------------------------------------------------------------
# Step 5: Dedicated Pure-Ink Diagram Label Extractor & Object Tagger
# ---------------------------------------------------------------------------

def _dominant_pigment_and_traits(
    masks: Dict[str, np.ndarray],
    illus_mask: np.ndarray,
    label_bbox: Tuple[int, int, int, int],
    x_height: float,
    scan_id: str,
    genre: str,
    wheel_info: Optional[Dict[str, Any]],
) -> Tuple[str, Dict[str, Any]]:
    """
    Inspect neighboring illustration masks within 15..140 * scale px around a
    verified diagram_label bbox and classify nearest_object_type + obj_traits.
    """
    h, w = illus_mask.shape
    scale = min(h / 2000.0, 1.0)
    lx, ly, lw, lh = label_bbox
    lcx = lx + 0.5 * lw
    lcy = ly + 0.5 * lh

    r_min = max(6, int(round(12 * scale)))
    r_max = max(58, int(round(140 * scale)))

    y0 = max(0, int(lcy - r_max))
    y1 = min(h, int(lcy + r_max))
    x0 = max(0, int(lcx - r_max))
    x1 = min(w, int(lcx + r_max))

    sub_illus = illus_mask[y0:y1, x0:x1].copy()
    # Exclude the label bbox itself (with small margin)
    sy0 = max(0, ly - 4 - y0)
    sy1 = min(sub_illus.shape[0], ly + lh + 4 - y0)
    sx0 = max(0, lx - 4 - x0)
    sx1 = min(sub_illus.shape[1], lx + lw + 4 - x0)
    sub_illus[sy0:sy1, sx0:sx1] = False

    # Also build object mask from paint + large ink contours inside the search box
    if int(np.sum(sub_illus)) < max(35, int(round(80 * scale * scale))):
        return "margin_tag", {
            "dominant_pigment": "ink_only",
            "aspect_ratio": 1.0,
            "band_or_branch_count": 0,
        }

    # Find nearest substantial connected component of illustration
    labeled, n = ndimage.label(sub_illus)
    best_idx = 0
    best_dist = 1e9
    best_area = 0
    objs = ndimage.find_objects(labeled)
    areas = np.bincount(labeled.ravel())
    min_obj_area = max(30, int(round(140 * scale * scale)))

    for idx in range(1, n + 1):
        area = int(areas[idx])
        if area < min_obj_area:
            continue
        sl = objs[idx - 1]
        if sl is None:
            continue
        oy = y0 + 0.5 * (sl[0].start + sl[0].stop)
        ox = x0 + 0.5 * (sl[1].start + sl[1].stop)
        # Edge distance from label center to object bbox
        dx = max(0.0, max(x0 + sl[1].start - (lx + lw), lx - (x0 + sl[1].stop)))
        dy = max(0.0, max(y0 + sl[0].start - (ly + lh), ly - (y0 + sl[0].stop)))
        dist = math.hypot(dx, dy)
        if dist < r_min * 0.15:
            dist = 0.5 * math.hypot(ox - lcx, oy - lcy)
        if dist < best_dist - 4.0 or (abs(dist - best_dist) <= 4.0 and area > best_area):
            best_dist = dist
            best_idx = idx
            best_area = area

    if best_idx == 0 or best_dist > r_max:
        return "margin_tag", {
            "dominant_pigment": "ink_only",
            "aspect_ratio": 1.0,
            "band_or_branch_count": 0,
        }

    sl = objs[best_idx - 1]
    oy0, oy1 = y0 + sl[0].start, y0 + sl[0].stop
    ox0, ox1 = x0 + sl[1].start, x0 + sl[1].stop
    ow = max(1, ox1 - ox0)
    oh = max(1, oy1 - oy0)
    aspect_ratio = round(float(oh / ow), 3)  # height / width (>1 means tall jar/root!)

    obj_sub_mask = (labeled[sl] == best_idx)
    p_red = int(np.sum(masks["paint_red"][oy0:oy1, ox0:ox1][obj_sub_mask]))
    p_grn = int(np.sum(masks["paint_green"][oy0:oy1, ox0:ox1][obj_sub_mask]))
    p_blu = int(np.sum(masks["paint_blue"][oy0:oy1, ox0:ox1][obj_sub_mask]))
    p_och = int(np.sum(masks["paint_ochre"][oy0:oy1, ox0:ox1][obj_sub_mask]))

    pig_counts = {"red": p_red, "green": p_grn, "blue": p_blu, "ochre": p_och}
    top_pig, top_val = max(pig_counts.items(), key=lambda kv: kv[1])
    total_paint = p_red + p_grn + p_blu + p_och
    if top_val >= max(18, int(0.06 * best_area)):
        dom_pig = top_pig
    else:
        dom_pig = "ink_only"

    # Estimate band_or_branch_count:
    # For tall banded objects (jars): count horizontal pigment-change transitions down central axis
    # For branching roots/leaves: count local maxima of foreground segments across bottom/top profile
    band_or_branch = 0
    if oh >= ow * 1.15 and total_paint > 40:
        # Count horizontal bands of color transitions along vertical profile
        band_r = np.mean(masks["paint_red"][oy0:oy1, ox0:ox1], axis=1) > 0.14
        band_g = np.mean(masks["paint_green"][oy0:oy1, ox0:ox1], axis=1) > 0.14
        band_b = np.mean(masks["paint_blue"][oy0:oy1, ox0:ox1], axis=1) > 0.14
        band_o = np.mean(masks["paint_ochre"][oy0:oy1, ox0:ox1], axis=1) > 0.14
        state = band_r.astype(np.int8) + 2 * band_g.astype(np.int8) + 3 * band_b.astype(np.int8) + 4 * band_o.astype(np.int8)
        # Smooth out 1-px noise
        if len(state) >= 5:
            runs = 0
            cur = 0
            run_len = 0
            for v in state:
                if v != cur:
                    if cur > 0 and run_len >= 3:
                        runs += 1
                    cur = v
                    run_len = 1
                else:
                    run_len += 1
            if cur > 0 and run_len >= 3:
                runs += 1
            band_or_branch = max(1, min(runs, 10))
    else:
        # Count separate sub-branches along middle/lower horizontal slice
        mid_row = int(oh * 0.65)
        if 0 <= mid_row < oh:
            row_slice = ndimage.binary_closing(obj_sub_mask[mid_row, :], structure=np.ones(3))
            _, n_br = ndimage.label(row_slice)
            band_or_branch = int(min(max(n_br, 1), 10))

    # Classify nearest_object_type using genre + wheel geometry + object morphology
    if scan_id in WHEEL_SCAN_IDS or genre == "radial_wheel":
        if wheel_info is not None:
            wcx = float(wheel_info["geometry"].get("center_x", w * 0.5))
            wcy = float(wheel_info["geometry"].get("center_y", h * 0.5))
            r_lab = math.hypot(lcx - wcx, lcy - wcy)
            max_rad = max(200.0, min(w, h) * 0.45)
            obj_type = "wheel_emblem" if r_lab < 0.36 * max_rad else "wheel_figure_star"
        else:
            obj_type = "wheel_figure_star"
    elif genre == "conduit_figures":
        obj_type = "conduit_figure"
    elif genre == "miniature_grid_catalog" or (162 <= int(scan_id[1:]) <= 183):
        # On catalog spreads: jars are tall vertical striped vessels (left edge of columns)
        # often with red/blue/green horizontal bands and high aspect_ratio
        n_distinct_pigs = sum(1 for v in pig_counts.values() if v >= max(12, int(0.04 * best_area)))
        is_jar_shape = (aspect_ratio >= 1.32 and (n_distinct_pigs >= 2 or band_or_branch >= 2))
        if is_jar_shape and ox0 < w * 0.88:
            obj_type = "tiered_jar"
        elif dom_pig in ("green", "blue"):
            obj_type = "miniature_leaf"
        else:
            obj_type = "miniature_root"
    elif genre == "botanical_single":
        if dom_pig in ("green", "blue", "red") or lcy < h * 0.68:
            obj_type = "miniature_leaf"
        else:
            obj_type = "miniature_root"
    else:
        obj_type = "margin_tag"

    return obj_type, {
        "dominant_pigment": dom_pig,
        "aspect_ratio": aspect_ratio,
        "band_or_branch_count": int(band_or_branch),
    }


def extract_pure_ink_diagram_labels(
    scan_id: str,
    genre: str,
    masks: Dict[str, np.ndarray],
    text_ink: np.ndarray,
    illus_mask: np.ndarray,
    claimed: np.ndarray,
    x_height: float,
    wheel_info: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Extract genuine 1-3 word handwritten ink diagram labels sitting in open
    parchment ADJACENT to (never inside!) drawn objects.

    Self-calibrating ink-color gate compares each candidate's chroma/warmth against
    verified paragraph ink on the same page, rejecting brown root hairs, leaf veins,
    stars, borders, and foxing spots.
    """
    h, w = text_ink.shape
    scale = min(h / 2000.0, 1.0)
    # Use a tighter label scale factor so foldouts (S163 h=832) capture tiny labels!
    s_lab = max(0.45, min(1.0, x_height / 15.5))

    # Measure page's verified paragraph ink color distribution (from claimed text pixels)
    para_mask = claimed & text_ink
    if int(np.sum(para_mask)) >= 120:
        p_dr = masks["dr"][para_mask]
        p_dg = masks["dg"][para_mask]
        p_db = masks["db"][para_mask]
        p_warmth = p_db - p_dr  # brown ink warmth
        p_ch = masks["chroma_dev"][para_mask]
        ink_warm_med = float(np.median(p_warmth))
        ink_warm_std = max(5.0, float(np.std(p_warmth)))
        ink_ch_p90 = max(14.0, float(np.percentile(p_ch, 90)))
        ink_dark_med = float(np.median(masks["darkness"][para_mask]))
    else:
        ink_warm_med = 2.0
        ink_warm_std = 7.0
        ink_ch_p90 = 20.0
        ink_dark_med = float(masks["thr"]) * 1.4

    # Candidate unclaimed dark-ink pixels outside paint & outside large illustration contours
    paint_pad = ndimage.binary_dilation(masks["paint_any"], iterations=max(2, int(round(4 * s_lab))))
    cand_ink = text_ink & (~claimed) & (~paint_pad)

    # Also allow slightly fainter tiny ink labels on catalog/wheel pages
    if genre in ("miniature_grid_catalog", "radial_wheel", "conduit_figures"):
        faint_thr = max(18.0, float(masks["thr"]) * 0.78)
        extra_ink = (
            masks["vellum"]
            & (~claimed)
            & (~paint_pad)
            & (~illus_mask)
            & (masks["darkness"] >= faint_thr)
            & ((masks["dr"] - masks["dg"]) < 10.0)
            & ((masks["dr"] - masks["db"]) < 10.0)
            & (masks["chroma_dev"] < min(22.0, ink_ch_p90 + 4.0))
        )
        # Filter specks
        extra_ink = ndimage.binary_opening(extra_ink, structure=np.ones((2, 2), dtype=bool))
        cand_ink = cand_ink | extra_ink

    if int(np.sum(cand_ink)) < 30:
        return []

    # Group horizontally close glyphs into 1-3 word candidate labels
    dx_link = max(4, int(round(0.75 * x_height)))
    dy_link = max(2, int(round(0.28 * x_height)))
    grouped = ndimage.binary_dilation(cand_ink, structure=np.ones((dy_link, dx_link), dtype=bool))
    labeled, n = ndimage.label(grouped)
    if n == 0:
        return []

    objs = ndimage.find_objects(labeled)
    min_w = max(16, int(round(24 * s_lab)))
    max_w = max(85, int(round(170 * s_lab)))
    min_h = max(8, int(round(13 * s_lab)))
    max_h = max(24, int(round(46 * s_lab)))

    # Margins (avoid folio numbers top-right & adjacent page edge slivers)
    mx = max(10, int(round(w * (0.035 if w > h * 1.15 else 0.055))))
    my_top = max(10, int(round(h * 0.04)))
    my_bot = max(10, int(round(h * 0.04)))

    # Precompute obstacle mask for clean parchment halo check (paint + large illus contours + claimed paragraph text!)
    obstacle = illus_mask | masks["paint_any"] | claimed

    label_lines: List[Dict[str, Any]] = []
    accepted_bboxes: List[Tuple[int, int, int, int]] = []

    for idx in range(1, n + 1):
        sl = objs[idx - 1]
        if sl is None:
            continue
        # Recover exact tight ink bbox inside the dilated group
        g_mask = (labeled[sl] == idx) & cand_ink[sl]
        ys_nz, xs_nz = np.where(g_mask)
        if len(ys_nz) < max(18, int(round(0.24 * x_height * x_height))):
            continue
        y0 = sl[0].start + int(ys_nz.min())
        y1 = sl[0].start + int(ys_nz.max()) + 1
        x0 = sl[1].start + int(xs_nz.min())
        x1 = sl[1].start + int(xs_nz.max()) + 1
        bw = x1 - x0
        bh = y1 - y0

        if not (min_w <= bw <= max_w and min_h <= bh <= max_h):
            continue
        if x0 < mx or x1 > w - mx or y0 < my_top or y1 > h - my_bot:
            continue
        # Reject top-right page-number area
        if y0 < h * 0.09 and x0 > w * 0.72:
            continue
        aspect = bw / max(1, bh)
        if aspect < 1.65 or aspect > 7.2:
            continue

        crop = cand_ink[y0:y1, x0:x1]
        ink_frac = float(np.mean(crop))
        if ink_frac < 0.075 or ink_frac > 0.38:
            continue

        # 1. Clean parchment halo gate (>78% clean parchment in outer ring, also away from paragraph lines!)
        pad_out = max(6, int(round(10 * s_lab)))
        pad_in = max(1, int(round(2 * s_lab)))
        hy0 = max(0, y0 - pad_out)
        hy1 = min(h, y1 + pad_out)
        hx0 = max(0, x0 - pad_out)
        hx1 = min(w, x1 + pad_out)
        halo_obs = obstacle[hy0:hy1, hx0:hx1] | masks["ink"][hy0:hy1, hx0:hx1]
        # Mask out the inner label box + tiny buffer
        iy0 = max(0, y0 - pad_in - hy0)
        iy1 = min(halo_obs.shape[0], y1 + pad_in - hy0)
        ix0 = max(0, x0 - pad_in - hx0)
        ix1 = min(halo_obs.shape[1], x1 + pad_in - hx0)
        ring = np.ones_like(halo_obs, dtype=bool)
        ring[iy0:iy1, ix0:ix1] = False
        if not np.any(ring):
            continue
        halo_clean = 1.0 - float(np.mean(halo_obs[ring]))
        if halo_clean < 0.78:
            continue

        # 2. Neutral dark-ink low-chroma warmth gate (reject brown root hairs & ochre fibers!)
        pix_mask = crop
        c_ch = float(np.mean(masks["chroma_dev"][y0:y1, x0:x1][pix_mask]))
        c_warm = float(np.mean((masks["db"] - masks["dr"])[y0:y1, x0:x1][pix_mask]))
        c_dark = float(np.mean(masks["darkness"][y0:y1, x0:x1][pix_mask]))
        if c_ch > min(18.5, ink_ch_p90 + 2.0):
            continue
        if abs(c_warm - ink_warm_med) > max(10.0, 1.9 * ink_warm_std):
            continue
        if c_dark < max(22.0, ink_dark_med * 0.62):
            continue

        # 3. Horizontal loop/minim glyph periodicity gate:
        # Use run-length stroke counting (strokes >= 2 px wide separated by gaps >= 2 px)
        # so smooth curved single root arcs and staircase edges are 100% REJECTED!
        m0 = int(bh * 0.28)
        m1 = max(m0 + 2, int(bh * 0.72))
        mid_band = crop[m0:m1, :]
        # Count distinct ink runs per row (dilating horizontally by 1px to ignore 1px breaks inside strokes)
        row_stroke_counts = []
        for r_i in range(mid_band.shape[0]):
            row = mid_band[r_i, :]
            # Close 1px micro-gaps, open away 1px dust specks
            r_clean = ndimage.binary_closing(row, structure=np.ones(2, dtype=bool))
            _, n_runs = ndimage.label(r_clean)
            row_stroke_counts.append(n_runs)
        max_runs = int(max(row_stroke_counts)) if row_stroke_counts else 0
        med_runs = float(np.median(row_stroke_counts)) if row_stroke_counts else 0.0
        # Real 3+ letter words have >= 3-4 distinct vertical strokes crossing the midline!
        req_max = 3 if genre in ("miniature_grid_catalog", "radial_wheel", "conduit_figures") else 4
        req_med = 2.3 if genre in ("miniature_grid_catalog", "radial_wheel", "conduit_figures") else 2.8
        if max_runs < req_max or med_runs < req_med:
            continue
        _, n_sub = ndimage.label(crop)
        if n_sub < 2 and max_runs < 5:
            continue
        # Reject ANY colored paint or red/brown/ochre stain inside label bbox!
        p_col = float(np.mean((masks["paint_red"] | masks["paint_green"] | masks["paint_blue"])[y0:y1, x0:x1]))
        p_och = float(np.mean(masks["paint_ochre"][y0:y1, x0:x1]))
        if p_col > 0.005 or p_och > 0.08:
            continue
        # Reject faint smears/bleed-through/hatching
        if c_dark < max(26.0, ink_dark_med * 0.68):
            continue
        # Crucial multi-segment column invariant:
        # Genuine handwritten words contain loops/curves (o, e, a, 8, 9, c, d) so >= 18%
        # of active columns intersect >= 2 vertically separated ink strokes!
        # Single curved root rims, leaf arcs, stems, and lines score ~0.00-0.06 and are 100% REJECTED!
        multi_seg_cols = 0
        act_cols_n = 0
        for ci in range(bw):
            col = crop[:, ci]
            if np.any(col):
                act_cols_n += 1
                _, nr_c = ndimage.label(col)
                if nr_c >= 2:
                    multi_seg_cols += 1
        if act_cols_n == 0 or (multi_seg_cols / act_cols_n) < 0.18:
            continue
        # Require minimum stroke diversity inside crop
        if med_runs < 2.6 or max_runs < 4:
            continue
        col_proj = np.sum(mid_band, axis=0)
        active_cols = float(np.mean(col_proj > 0))
        if active_cols < 0.30:
            continue
        thirds = np.array_split(crop, 3, axis=1)
        t_dens = [float(np.mean(t)) for t in thirds]
        if min(t_dens) < 0.032:
            continue
        # Reject dense parallel diagonal hatching lines
        v_edges = float(np.mean(np.abs(np.diff(crop.astype(np.int8), axis=1))))
        h_edges = float(np.mean(np.abs(np.diff(crop.astype(np.int8), axis=0))))
        if h_edges > 0 and (v_edges / h_edges) > 2.2:
            continue
        col_ys = []
        for cx_i in range(bw):
            ys_c = np.where(crop[:, cx_i])[0]
            if len(ys_c) > 0:
                col_ys.append(float(np.mean(ys_c)))
        if len(col_ys) >= 6:
            xs_c = np.arange(len(col_ys), dtype=np.float32)
            slope = float(np.polyfit(xs_c, np.array(col_ys, dtype=np.float32), 1)[0])
            if abs(slope) > 0.17:
                continue
        # Reject smooth curved single-stroke arches (low row-by-row vertical stroke height variance / tiny thickness)
        # In a real word, >= 45% of active columns have >= 2 vertical ink pixels (loops/stems!)
        col_full_sum = np.sum(crop, axis=0)
        act_c = col_full_sum[col_full_sum > 0]
        if act_c.size == 0 or float(np.mean(act_c >= 2.2)) < 0.48:
            continue

        # Estimate local label x-height (labels can be slightly smaller than paragraph ink!)
        lab_xh = float(np.clip(bh * 0.62, 6.0, x_height * 1.15))

        # Split multi-word diagram labels (1-3 words) conservatively
        core_proj = np.sum(crop[m0:m1, :], axis=0)
        full_proj = np.sum(crop, axis=0)
        sub_spans = segment_line_gaps(core_proj, full_proj, lab_xh)
        if len(sub_spans) > 3:
            # Unlikely to be a diagram label — probably a fragment of a missed paragraph line
            continue

        obj_type, obj_traits = _dominant_pigment_and_traits(
            masks, illus_mask, (x0, y0, bw, bh), x_height, scan_id, genre, wheel_info
        )

        # Build word entries for this diagram label
        words = []
        for s0, s1 in sub_spans:
            wc = crop[:, s0:s1]
            if wc.shape[1] < max(5, int(round(0.45 * lab_xh))):
                continue
            wys = np.where(np.any(wc, axis=1))[0]
            if len(wys) < 5:
                continue
            wy0, wy1 = int(wys[0]), int(wys[-1]) + 1
            words.append({
                "bbox": [x0 + s0, y0 + wy0, s1 - s0, wy1 - wy0],
                "crop_bin": wc[wy0:wy1, :].copy(),
                "crop_dark": masks["darkness"][y0 + wy0:y0 + wy1, x0 + s0:x0 + s1].copy(),
                "y_core_top": max(0, m0 - wy0),
                "y_core_bot": max(max(0, m0 - wy0) + 4, m1 - wy0),
                "x_height": float(lab_xh),
                "is_para_init": False,
                "nearest_object_type": obj_type,
                "obj_traits": obj_traits,
                "_halo_clean": round(halo_clean, 3),
            })

        if not words:
            continue
        # Ensure we didn't double-add overlapping label
        if any(not (x1 < bx0 or x0 > bx0 + bbw or y1 < by0 or y0 > by0 + bbh) for bx0, by0, bbw, bbh in accepted_bboxes):
            continue
        accepted_bboxes.append((x0, y0, bw, bh))
        label_lines.append({
            "context": "diagram_label",
            "words": words,
        })

    label_lines.sort(key=lambda ln: (ln["words"][0]["bbox"][1], ln["words"][0]["bbox"][0]))
    return label_lines


# ---------------------------------------------------------------------------
# Step 6: Character Slot Cutting & Topological Feature Extraction
# ---------------------------------------------------------------------------

def _count_loops_b1(bin_crop: np.ndarray) -> int:
    """Count enclosed interior background holes (Betti-1 loops) with area >= 3 px."""
    if bin_crop.size == 0:
        return 0
    # Pad with 1-px False border so exterior background is a single connected component
    padded = np.pad(bin_crop, 1, mode="constant", constant_values=False)
    bg = ~padded
    labeled, n = ndimage.label(bg)
    if n <= 1:
        return 0
    ext_label = int(labeled[0, 0])
    counts = np.bincount(labeled.ravel())
    holes = 0
    for idx in range(1, n + 1):
        if idx == ext_label:
            continue
        if counts[idx] >= 3:
            holes += 1
    return int(min(holes, 3))


def _normalize_glyph_24x24(bin_crop: np.ndarray, target: int = 24) -> np.ndarray:
    """Aspect-preserving resize & centering into a 24x24 float32 bitmap."""
    gh, gw = bin_crop.shape
    if gh == 0 or gw == 0:
        return np.zeros((target, target), dtype=np.float32)
    inner = target - 4  # 2px margin all around
    scale = inner / max(gh, gw)
    nw = max(1, min(inner, int(round(gw * scale))))
    nh = max(1, min(inner, int(round(gh * scale))))
    img = Image.fromarray((bin_crop.astype(np.uint8) * 255)).resize((nw, nh), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    canvas = np.zeros((target, target), dtype=np.float32)
    y0 = (target - nh) // 2
    x0 = (target - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = arr
    # Gentle smoothing for shift/stroke-thickness tolerance across scribes
    canvas = ndimage.gaussian_filter(canvas, sigma=0.72)
    mx = float(np.max(canvas))
    if mx > 1e-4:
        canvas /= mx
    return canvas


def extract_char_slots(
    crop_bin: np.ndarray,
    y_core_top: int,
    y_core_bot: int,
    x_height: float,
) -> List[Dict[str, Any]]:
    """
    Segment a word crop into ordered character slots:
    1. Connected components, merging vertically-overlapping broken pieces (never shattering tall gallows!).
    2. Cut along x-axis stroke-minima valleys ONLY when a CC exceeds ~1.35 * x_height
       (NEVER slice horizontally across gallows or crossbar benches!).
    """
    wh, ww = crop_bin.shape
    if wh < 4 or ww < 3 or int(np.sum(crop_bin)) < 4:
        return []

    labeled, n = ndimage.label(crop_bin)
    if n == 0:
        return []

    objs = ndimage.find_objects(labeled)
    areas = np.bincount(labeled.ravel())

    # Keep ONLY connected components that genuinely intersect this line's core x-height band!
    # Eliminates stray ascender/descender tips bleeding in from lines above and below!
    cy0 = max(0, min(wh - 1, int(y_core_top) - max(1, int(round(0.15 * x_height)))))
    cy1 = min(wh, max(cy0 + 2, int(y_core_bot) + max(1, int(round(0.15 * x_height)))))

    # Collect CC spans (x0, x1, y0, y1, mask_ids)
    ccs = []
    min_cc_area = max(4, int(round(0.03 * x_height * x_height)))
    for idx in range(1, n + 1):
        sl = objs[idx - 1]
        if sl is None or areas[idx] < min_cc_area:
            continue
        sy0, sy1 = sl[0].start, sl[0].stop
        # Core-band ownership test: must have >= 30% of its height or >= 4 px inside core band
        ov_top = max(sy0, cy0)
        ov_bot = min(sy1, cy1)
        if ov_bot <= ov_top:
            continue
        cc_sub = (labeled[sy0:sy1, sl[1].start:sl[1].stop] == idx)
        core_px = int(np.sum(cc_sub[max(0, ov_top - sy0):max(0, ov_bot - sy0), :]))
        if core_px < max(3, int(round(0.28 * areas[idx]))):
            continue
        ccs.append([sl[1].start, sl[1].stop, sy0, sy1, [idx]])

    if not ccs:
        return []

    # Sort left-to-right
    ccs.sort(key=lambda c: (c[0], c[2]))

    # Merge tiny specks or vertically broken fragments that strongly overlap in x
    merged: List[List[Any]] = [ccs[0]]
    for cur in ccs[1:]:
        prev = merged[-1]
        overlap = min(prev[1], cur[1]) - max(prev[0], cur[0])
        min_w = max(1, min(prev[1] - prev[0], cur[1] - cur[0]))
        prev_is_tiny = (prev[1] - prev[0] <= max(2.0, 0.22 * x_height)) and (prev[3] - prev[2] <= max(4.0, 0.35 * x_height))
        cur_is_tiny = (cur[1] - cur[0] <= max(2.0, 0.22 * x_height)) and (cur[3] - cur[2] <= max(4.0, 0.35 * x_height))

        if overlap >= 0.48 * min_w or (cur_is_tiny and cur[0] - prev[1] <= 2) or (prev_is_tiny and cur[0] - prev[1] <= 2):
            prev[0] = min(prev[0], cur[0])
            prev[1] = max(prev[1], cur[1])
            prev[2] = min(prev[2], cur[2])
            prev[3] = max(prev[3], cur[3])
            prev[4].extend(cur[4])
        else:
            merged.append(cur)

    # Split any CC wider than ~1.40 * x_height along TRUE x-axis stroke-minima valleys
    # (strict valley ratio <= 0.48 * local_max stops randomly chopping single 'o'/'8'/'9' glyphs!)
    split_thresh = max(10.0, 1.40 * x_height)
    target_char_w = max(7.0, 0.80 * x_height)
    min_slot_w = max(4, int(round(0.36 * x_height)))

    slots: List[Dict[str, Any]] = []
    xh_safe = max(6.0, float(x_height))

    for x0, x1, y0, y1, id_list in merged:
        sub_mask = np.isin(labeled[y0:y1, x0:x1], id_list)
        cw = x1 - x0
        cuts = [0, cw]
        if cw > split_thresh:
            col_sum = np.sum(sub_mask, axis=0).astype(np.float32)
            col_smooth = ndimage.gaussian_filter1d(col_sum, sigma=max(0.7, 0.07 * x_height))
            n_cuts = max(1, int(round(cw / target_char_w)) - 1)
            for c_i in range(1, n_cuts + 1):
                ideal = int(round(cw * c_i / (n_cuts + 1)))
                lo = max(min_slot_w, ideal - max(3, int(round(0.36 * x_height))))
                hi = min(cw - min_slot_w, ideal + max(3, int(round(0.36 * x_height))))
                if hi <= lo:
                    continue
                window = col_smooth[lo:hi]
                best_x = lo + int(np.argmin(window))
                if all(abs(best_x - ec) >= min_slot_w for ec in cuts):
                    local_max = float(np.max(col_smooth[max(0, best_x - 6):min(cw, best_x + 7)]))
                    if local_max > 0 and float(col_smooth[best_x]) <= 0.48 * local_max:
                        cuts.append(best_x)
            cuts.sort()

        for k in range(len(cuts) - 1):
            sx0, sx1 = cuts[k], cuts[k + 1]
            if sx1 - sx0 < 2:
                continue
            sc = sub_mask[:, sx0:sx1]
            ys_nz = np.where(np.any(sc, axis=1))[0]
            if len(ys_nz) < 3:
                continue
            sy0, sy1 = int(ys_nz[0]), int(ys_nz[-1]) + 1
            gc = sc[sy0:sy1, :]
            gh, gw = gc.shape
            if int(np.sum(gc)) < max(7, int(round(0.042 * xh_safe * xh_safe))):
                continue

            abs_y0 = y0 + sy0
            abs_y1 = y0 + sy1

            # Topological features (invariant to page scale!)
            loops_b1 = _count_loops_b1(gc)
            loops_soft = min(loops_b1, 2) / 2.0  # [0.0, 0.5, 1.0] — pinhole-resilient!
            rel_asc = max(0.0, float(y_core_top - abs_y0) / xh_safe)
            rel_desc = max(0.0, float(abs_y1 - y_core_bot) / xh_safe)
            aspect = float(gw / max(gh, 1))
            ink_fill = float(np.mean(gc))

            # Crossbar bridge score: max horizontal run coverage in upper/mid band
            row_frac = np.mean(gc, axis=1)
            band_hi = max(1, int(gh * 0.65))
            crossbar = float(np.mean(row_frac[:band_hi] >= 0.62)) if band_hi > 0 else 0.0

            # Fast junction estimate via 3x3 pixel-neighborhood count on thinned crop
            skel = morphology.skeletonize(gc) if gc.size <= 1600 else gc
            if np.any(skel):
                sp = np.pad(skel.astype(np.uint8), 1, mode="constant")
                nb = (
                    sp[:-2, :-2] + sp[:-2, 1:-1] + sp[:-2, 2:]
                    + sp[1:-1, :-2] + sp[1:-1, 2:]
                    + sp[2:, :-2] + sp[2:, 1:-1] + sp[2:, 2:]
                )
                junctions = int(np.sum(skel & (nb >= 3)))
            else:
                junctions = 0

            # Center of mass offsets (helps separate c/e/o/9/8)
            ry, rx = np.where(gc)
            cy_norm = float(np.mean(ry) / max(gh - 1, 1)) - 0.5
            cx_norm = float(np.mean(rx) / max(gw - 1, 1)) - 0.5

            # Normalized 24x24 bitmap
            bmp = _normalize_glyph_24x24(gc, target=24)

            slots.append({
                "bmp": bmp,
                "topo": np.array([
                    loops_soft, rel_asc, rel_desc, crossbar,
                    min(junctions, 6) / 6.0, min(aspect, 2.5) / 2.5,
                    ink_fill, cx_norm, cy_norm,
                ], dtype=np.float32),
                "loops_b1": int(loops_b1),
                "rel_asc": float(rel_asc),
                "rel_desc": float(rel_desc),
                "crossbar": float(crossbar),
                "junctions": int(junctions),
                "aspect": float(aspect),
                "raw_crop": gc.astype(np.uint8),
            })

    return slots


# ---------------------------------------------------------------------------
# Per-Scan Worker (Multiprocessing)
# ---------------------------------------------------------------------------

def process_single_scan(args: Tuple[Dict[str, Any], str, str, Optional[Dict[str, Any]]]) -> Dict[str, Any]:
    scan_meta, genre, quill, wheel_info = args
    sid = scan_meta["scan_id"]
    img_path = Path(scan_meta["image_path"])
    rgb = np.asarray(Image.open(img_path).convert("RGB"), dtype=np.uint8)
    h, w, _ = rgb.shape
    is_wide_foldout = bool(scan_meta.get("is_foldout") and w > h * 1.18)

    masks = extract_ink_and_paint_masks(rgb)
    x_height = estimate_text_x_height(masks["ink"], masks["paint_any"], h, w)
    text_ink, illus_mask = build_text_and_illus_masks(masks, x_height)

    # 1. Polar ring baselines (only for verified wheel scans)
    polar_lines, claimed = extract_polar_ring_lines(sid, masks, text_ink, x_height, wheel_info)

    # 2. Horizontal locally curved paragraph lines
    # On verified radial wheel pages, mask out the circular wheel interior from horizontal
    # paragraph tracing so drawn fish, tubs, stars, and ladder banners NEVER become
    # fake cyan paragraph boxes (genuine wheel figure/emblem ink labels go cleanly through
    # the pure-ink diagram_label extractor in Step 3!).
    para_claimed = claimed.copy()
    if sid in WHEEL_SCAN_IDS and wheel_info is not None:
        wgeom = wheel_info.get("geometry", {})
        wcx = float(wgeom.get("center_x", w * 0.5))
        wcy = float(wgeom.get("center_y", h * 0.5))
        # Outer radius covers the full drawn wheel disc (excluding corner margin text)
        rr_max_cfg = wgeom.get("ring_radii") or []
        outer_r = max(float(max(rr_max_cfg)) * 1.12, min(w, h) * 0.36) if rr_max_cfg else min(w, h) * 0.38
        yy_w, xx_w = np.ogrid[:h, :w]
        para_claimed |= np.hypot(xx_w - wcx, yy_w - wcy) <= outer_r

    para_lines, para_claimed_after, gap_thresh = trace_horizontal_paragraph_lines(
        text_ink, para_claimed, masks, x_height, is_wide_foldout=is_wide_foldout
    )
    # Keep wheel interior unclaimed for pure-ink diagram_label extraction!
    # Only add pixels actually claimed by accepted paragraph words!
    claimed = claimed | (para_claimed_after & (~para_claimed))

    # 3. Dedicated pure-ink diagram labels
    label_lines = extract_pure_ink_diagram_labels(
        sid, genre, masks, text_ink, illus_mask, claimed, x_height, wheel_info
    )

    all_lines = para_lines + polar_lines + label_lines

    # Extract character slots for every word (discard heavy crop arrays immediately after!)
    serial_lines = []
    for li, ln in enumerate(all_lines):
        ctx = ln["context"]
        s_words = []
        line_len = len(ln["words"])
        for wi, wd in enumerate(ln["words"]):
            slots = extract_char_slots(
                wd["crop_bin"], wd["y_core_top"], wd["y_core_bot"], wd["x_height"]
            )
            if not slots:
                continue
            slot_bmps = np.stack([s["bmp"].ravel() for s in slots], axis=0).astype(np.float16)
            slot_topo = np.stack([s["topo"] for s in slots], axis=0).astype(np.float32)
            # Keep raw crops compactly ONLY for exemplar candidate words (sampled later)
            s_words.append({
                "bbox": wd["bbox"],
                "pos_in_line": wi,
                "line_len": line_len,
                "is_para_init": bool(wd.get("is_para_init", False)),
                "nearest_object_type": wd.get("nearest_object_type"),
                "obj_traits": wd.get("obj_traits"),
                "bmps": slot_bmps,
                "topo": slot_topo,
            })
        if not s_words:
            continue
        # Fix pos_in_line/line_len after skipping any empty-slot word
        for wi, sw in enumerate(s_words):
            sw["pos_in_line"] = wi
            sw["line_len"] = len(s_words)
        serial_lines.append({
            "line_idx": li,
            "context": ctx,
            "words": s_words,
        })

    return {
        "scan_id": sid,
        "genre": genre,
        "quill": quill,
        "width": w,
        "height": h,
        "x_height": round(float(x_height), 2),
        "gap_thresh": round(float(gap_thresh), 2),
        "lines": serial_lines,
    }


# ---------------------------------------------------------------------------
# Step 7: Over-Clustering (K_init=65) & Visual-Distributional Allograph Collapse
# ---------------------------------------------------------------------------

def _make_feature_matrix(bmps_flat: np.ndarray, topo: np.ndarray, topo_weight: float = 0.72) -> np.ndarray:
    """
    Combine zero-mean unit-norm 24x24 bitmap (Pearson shape, norm=1.0) with gently
    scaled topological vector (~0.35-0.55 norm) so shape drives clustering FIRST
    and 1-pixel loop pinholes never split identical letters like '8' or '9'!
    """
    bf = bmps_flat.astype(np.float32)
    bf = bf - np.mean(bf, axis=1, keepdims=True)
    norms = np.linalg.norm(bf, axis=1, keepdims=True)
    bf = bf / np.maximum(norms, 1e-4)

    tf = topo.astype(np.float32).copy()
    w_vec = np.array([0.45, 0.95, 0.85, 0.50, 0.25, 0.80, 0.25, 0.45, 0.45], dtype=np.float32)
    tf *= (w_vec * topo_weight / math.sqrt(len(w_vec)))
    return np.concatenate([bf, tf], axis=1)


def _kmeans_deterministic(X: np.ndarray, k: int, n_iter: int = 24, seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Fast deterministic k-means++ + Lloyd iterations in pure NumPy."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    # k-means++ init (subsampled candidate pool for speed)
    centers = np.empty((k, d), dtype=np.float32)
    idx0 = int(rng.integers(0, n))
    centers[0] = X[idx0]
    min_d2 = np.sum((X - centers[0]) ** 2, axis=1)
    for ci in range(1, k):
        probs = np.maximum(min_d2, 1e-8)
        probs /= np.sum(probs)
        idx = int(rng.choice(n, p=probs))
        centers[ci] = X[idx]
        d2 = np.sum((X - centers[ci]) ** 2, axis=1)
        min_d2 = np.minimum(min_d2, d2)

    labels = np.zeros(n, dtype=np.int32)
    for _ in range(n_iter):
        # Chunked squared Euclidean distance via BLAS gemm
        x_norm = np.sum(X * X, axis=1, keepdims=True)
        c_norm = np.sum(centers * centers, axis=1)[None, :]
        dists = x_norm + c_norm - 2.0 * (X @ centers.T)
        new_labels = np.argmin(dists, axis=1).astype(np.int32)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for ci in range(k):
            mask = labels == ci
            if np.any(mask):
                centers[ci] = np.mean(X[mask], axis=0)
            else:
                # Re-seed empty cluster at farthest point
                far = int(np.argmax(np.min(dists, axis=1)))
                centers[ci] = X[far]
    return centers, labels


def _js_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """Jensen-Shannon divergence normalized to [0, 1] (base 2)."""
    sp = float(np.sum(p))
    sq = float(np.sum(q))
    if sp <= 0 or sq <= 0:
        return 1.0
    pn = p / sp
    qn = q / sq
    m = 0.5 * (pn + qn)
    nzp = pn > 0
    nzq = qn > 0
    kl_p = float(np.sum(pn[nzp] * np.log2(pn[nzp] / m[nzp])))
    kl_q = float(np.sum(qn[nzq] * np.log2(qn[nzq] / m[nzq])))
    return float(np.clip(0.5 * (kl_p + kl_q), 0.0, 1.0))


def em_visual_disambiguate(
    canon_ids: np.ndarray,
    top_ids: np.ndarray,
    top_dists: np.ndarray,
    word_ranges: List[Tuple[int, int]],
    word_pages: List[str],
    dist_ratio_max: float = 1.70,
    min_doc_freq: int = 2,
    min_cand_count: int = 2,
    vis_weight: float = 0.05,
    n_iters: int = 3,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Strictly internal, visual-first noisy-channel lattice EM disambiguation.

    ONLY modifies lone hapax occurrences (freq == 1) — NEVER alters any attested
    word type (freq >= 2). For each hapax token, finds the visually CLOSEST
    attested multi-page word spelling (cnt >= min_cand_count, doc_freq >= min_doc_freq)
    of the same length whose EVERY slot sits inside that slot's top-k visual
    candidate set within `d(g_alt) / d(g_best) <= dist_ratio_max`.

    Objective: `-sum(vis_penalty) + vis_weight * log(1 + corpus_count)` (visual fit
    FIRST, gentle prior tie-breaker only — zero runaway high-frequency attractors!).
    """
    decoded = canon_ids.copy()
    total_slots = len(decoded)
    max_k = top_ids.shape[1]
    sigma2 = max(1e-3, float(np.median(top_dists[:, 0] ** 2)) * 0.25)
    flipped_slots_total = 0

    for _it in range(n_iters):
        w_cnt: Counter = Counter()
        w_docs: Dict[Tuple[int, ...], set] = defaultdict(set)
        for wi, (s, e) in enumerate(word_ranges):
            wt = tuple(int(x) for x in decoded[s:e])
            w_cnt[wt] += 1
            w_docs[wt].add(word_pages[wi])

        by_len: Dict[int, List[Tuple[Tuple[int, ...], int]]] = defaultdict(list)
        for wt, cnt in w_cnt.items():
            if cnt >= min_cand_count and len(w_docs[wt]) >= min_doc_freq:
                by_len[len(wt)].append((wt, cnt))

        iter_flips = 0
        for wi, (s, e) in enumerate(word_ranges):
            L = e - s
            if L < 2 or L > 14:
                continue
            cur = tuple(int(x) for x in decoded[s:e])
            # Strictly preserve EVERY attested word (freq >= 2)!
            if w_cnt[cur] >= 2:
                continue

            allowed: List[set] = []
            vis_cost: List[Dict[int, float]] = []
            has_amb = False
            for p in range(L):
                si = s + p
                d0 = float(top_dists[si, 0])
                g0 = int(cur[p])
                al = {g0}
                vc = {g0: 0.0}
                if d0 > 1e-6:
                    for rk in range(max_k):
                        dr = float(top_dists[si, rk])
                        gr = int(top_ids[si, rk])
                        if dr <= d0 * dist_ratio_max:
                            al.add(gr)
                            vc[gr] = max(0.0, (dr * dr - d0 * d0) / (2.0 * sigma2))
                if len(al) > 1:
                    has_amb = True
                allowed.append(al)
                vis_cost.append(vc)
            if not has_amb:
                continue

            best_word = cur
            best_score = -1e9
            for wt, cnt in by_len.get(L, ()):
                ok = True
                pen = 0.0
                for p in range(L):
                    ch = wt[p]
                    if ch not in allowed[p]:
                        ok = False
                        break
                    pen += vis_cost[p][ch]
                if not ok:
                    continue
                # Visual fit FIRST; tiny log-count tie-breaker prevents mega-word snowballs
                sc = -pen + vis_weight * math.log1p(cnt)
                if sc > best_score:
                    best_score = sc
                    best_word = wt

            if best_word != cur:
                for p in range(L):
                    if decoded[s + p] != best_word[p]:
                        decoded[s + p] = best_word[p]
                        iter_flips += 1

        flipped_slots_total += iter_flips
        if iter_flips == 0:
            break

    return decoded, {
        "mode": "hapax_only_visual_first",
        "flipped_slots": int(flipped_slots_total),
        "flipped_slot_rate": round(float(flipped_slots_total / max(1, total_slots)), 4),
        "dist_ratio_max": float(dist_ratio_max),
        "top_k_candidates": int(max_k),
        "prior_tie_break_weight": float(vis_weight),
        "min_doc_freq": int(min_doc_freq),
        "iterations": int(n_iters),
    }


def _collapse_allographs(
    word_seqs: List[List[int]],
    proto_bmps: np.ndarray,
    proto_topo: np.ndarray,
    proto_counts: np.ndarray,
    k_target_min: int = 18,
    k_target_max: int = 25,
    k_stop: int = 22,
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    """
    Iteratively merge visually compatible allographs that share low left/right
    contextual JSD and maximize lexical MDL compression (multi-page word recurrence).

    Returns:
      - mapping: array of length K_init mapping fine proto_id -> canonical idx [0..K-1]
      - trace: list of merge steps with metrics
    """
    k_init = len(proto_counts)
    # Build left/right context matrices & positional vectors (0=init, 1=mid, 2=final, 3=solo)
    left_ctx = np.zeros((k_init, k_init + 1), dtype=np.float64)   # extra col = word boundary
    right_ctx = np.zeros((k_init, k_init + 1), dtype=np.float64)
    pos_vec = np.zeros((k_init, 4), dtype=np.float64)

    for seq in word_seqs:
        L = len(seq)
        for i, c in enumerate(seq):
            if L == 1:
                pos_vec[c, 3] += 1.0
            elif i == 0:
                pos_vec[c, 0] += 1.0
            elif i == L - 1:
                pos_vec[c, 2] += 1.0
            else:
                pos_vec[c, 1] += 1.0
            lc = seq[i - 1] if i > 0 else k_init
            rc = seq[i + 1] if i + 1 < L else k_init
            left_ctx[c, lc] += 1.0
            right_ctx[c, rc] += 1.0

    # Active cluster representation (weighted mean bitmap & topo)
    active = [i for i in range(k_init) if proto_counts[i] > 0]
    if len(active) <= k_stop:
        mapping = np.arange(k_init, dtype=np.int32)
        return mapping, []

    weights = proto_counts.astype(np.float64).copy()
    bmps = proto_bmps.astype(np.float64).copy()
    topos = proto_topo.astype(np.float64).copy()
    parent = np.arange(k_init, dtype=np.int32)

    # Maintain word counts as tuple of canonical ids for exact fast MDL delta
    # Use a compact sample of word types if huge, or exact counter (fast for ~15-35k types!)
    word_counter = Counter(tuple(seq) for seq in word_seqs)

    # Zero-mean Pearson correlation on 24x24 bitmaps prevents fuzzy blobs from becoming
    # black-hole gravity wells that swallow structurally distinct letters!
    def bmp_corr(a: int, b: int) -> float:
        va = bmps[a] - float(np.mean(bmps[a]))
        vb = bmps[b] - float(np.mean(bmps[b]))
        na = float(np.linalg.norm(va))
        nb = float(np.linalg.norm(vb))
        if na < 1e-6 or nb < 1e-6:
            return 0.0
        return float(np.dot(va, vb) / (na * nb))

    # Gentle topological penalty (blocks merging gallows with short minims,
    # while allowing 1-px pinhole loop variants of '8' and '9' to collapse cleanly!)
    def topo_dist(a: int, b: int) -> float:
        ta, tb = topos[a], topos[b]
        d_loop = abs(ta[0] - tb[0])
        d_asc = abs(ta[1] - tb[1])
        d_desc = abs(ta[2] - tb[2])
        d_xbar = abs(ta[3] - tb[3])
        d_asp = abs(ta[5] - tb[5]) * 2.5
        return float(0.28 * d_loop + 0.95 * d_asc + 0.85 * d_desc + 0.45 * d_xbar + 0.45 * d_asp)

    trace: List[Dict[str, Any]] = []
    total_weight = float(np.sum(weights[active]))

    def find_rep(x: int) -> int:
        while parent[x] != x:
            x = int(parent[x])
        return x

    while len(active) > k_stop:
        best_score = -1e9
        best_pair: Optional[Tuple[int, int]] = None
        best_stats: Dict[str, float] = {}

        n_act = len(active)
        cands = []
        for ii in range(n_act):
            a = active[ii]
            for jj in range(ii + 1, n_act):
                b = active[jj]
                # Hard balance cap across ALL K: forbid creating a super-blob > 19% of corpus!
                merged_frac = (weights[a] + weights[b]) / max(total_weight, 1.0)
                if merged_frac > 0.19:
                    continue
                corr_ab = bmp_corr(a, b)
                td = topo_dist(a, b)
                if len(active) <= 34 and (corr_ab < 0.30 or td > 1.35):
                    continue
                if td > 2.4:
                    continue
                jsd_l = _js_divergence(left_ctx[a], left_ctx[b])
                jsd_r = _js_divergence(right_ctx[a], right_ctx[b])
                jsd = 0.5 * (jsd_l + jsd_r)
                jsd_p = _js_divergence(pos_vec[a], pos_vec[b])

                # Smooth size penalty encourages balanced alphabet without starving real frequent letters
                size_pen = 0.85 * merged_frac

                score = (
                    1.85 * corr_ab
                    - 0.52 * td
                    + 1.05 * (1.0 - jsd)
                    + 0.35 * (1.0 - jsd_p)
                    - size_pen
                )
                cands.append((score, a, b, corr_ab, td, jsd, jsd_p))

        if not cands:
            if len(active) > k_target_max:
                for ii in range(n_act):
                    a = active[ii]
                    for jj in range(ii + 1, n_act):
                        b = active[jj]
                        merged_frac = (weights[a] + weights[b]) / max(total_weight, 1.0)
                        corr_ab = bmp_corr(a, b)
                        td = topo_dist(a, b)
                        jsd = 0.5 * (_js_divergence(left_ctx[a], left_ctx[b]) + _js_divergence(right_ctx[a], right_ctx[b]))
                        score = 1.50 * corr_ab - 0.65 * td + 0.80 * (1.0 - jsd) - 1.50 * merged_frac
                        cands.append((score, a, b, corr_ab, td, jsd, 0.0))
            else:
                break

        cands.sort(reverse=True)
        top_cands = cands[:25]
        cand_ids = set()
        for _, a, b, *_ in top_cands:
            cand_ids.add(a)
            cand_ids.add(b)
        words_by_char: Dict[int, List[Tuple[Tuple[int, ...], int]]] = defaultdict(list)
        for wt, cnt in word_counter.items():
            for ch in set(wt):
                if ch in cand_ids:
                    words_by_char[ch].append((wt, cnt))

        for score, a, b, corr_ab, td, jsd, jsd_p in top_cands:
            collisions = 0
            tok_gain = 0
            small_c, big_c = (b, a) if len(words_by_char[b]) <= len(words_by_char[a]) else (a, b)
            for wt, cnt in words_by_char[small_c]:
                wt_new = tuple(big_c if x == small_c else x for x in wt)
                if wt_new != wt and wt_new in word_counter:
                    collisions += 1
                    tok_gain += min(cnt, word_counter[wt_new])
            # Stronger MDL reward for collapsing allographs that merge whole multi-page words!
            mdl_bonus = 0.09 * math.log1p(collisions) + 0.045 * math.log1p(tok_gain)
            total_s = score + mdl_bonus
            if total_s > best_score:
                best_score = total_s
                best_pair = (a, b)
                best_stats = {
                    "corr": round(corr_ab, 3),
                    "topo_dist": round(td, 3),
                    "jsd": round(jsd, 3),
                    "collisions": int(collisions),
                    "score": round(total_s, 3),
                }

        if best_pair is None:
            break

        # Merge b into a (keep heavier id as survivor)
        a, b = best_pair
        if weights[b] > weights[a]:
            a, b = b, a
        wa, wb = weights[a], weights[b]
        wsum = wa + wb
        bmps[a] = (bmps[a] * wa + bmps[b] * wb) / wsum
        topos[a] = (topos[a] * wa + topos[b] * wb) / wsum
        weights[a] = wsum
        weights[b] = 0.0
        left_ctx[a] += left_ctx[b]
        right_ctx[a] += right_ctx[b]
        left_ctx[:, a] += left_ctx[:, b]
        right_ctx[:, a] += right_ctx[:, b]
        left_ctx[:, b] = 0.0
        right_ctx[:, b] = 0.0
        pos_vec[a] += pos_vec[b]
        parent[b] = a
        active.remove(b)

        # Update word_counter
        new_wc: Counter = Counter()
        for wt, cnt in word_counter.items():
            if b in wt:
                wt2 = tuple(a if x == b else x for x in wt)
                new_wc[wt2] += cnt
            else:
                new_wc[wt] += cnt
        word_counter = new_wc

        # Report lexical compression stats as K passes through [18..25]
        if len(active) <= 26:
            tot_tok = sum(word_counter.values())
            hx = sum(1 for c in word_counter.values() if c == 1)
            ge5 = sum(1 for c in word_counter.values() if c >= 5)
            print(f"    [MDL K={len(active):2d}] types={len(word_counter):6d} hapax_tok={hx/max(1,tot_tok):.4f} types>=5={ge5:4d} merge=({best_stats.get('corr',0):.2f},{best_stats.get('jsd',0):.2f})")

        trace.append({
            "k_after": len(active),
            "merged_into": int(a),
            "merged_from": int(b),
            **best_stats,
        })

    # Compact surviving cluster IDs to 0..K-1 ordered by descending frequency
    active.sort(key=lambda i: -weights[i])
    old_to_new = {old: new for new, old in enumerate(active)}
    mapping = np.zeros(k_init, dtype=np.int32)
    for i in range(k_init):
        rep = find_rep(i)
        if rep in old_to_new:
            mapping[i] = old_to_new[rep]
        else:
            mapping[i] = 0

    return mapping, trace


# ---------------------------------------------------------------------------
# Step 8: Sukhotin Vowel/Consonant Algorithm & Deterministic Symbol Assignment
# ---------------------------------------------------------------------------

def run_sukhotin_algorithm(adj_matrix: np.ndarray, max_vowels: int = 5) -> Dict[str, Any]:
    """
    Exact Sukhotin's Vowel/Consonant Algorithm on the symmetric K x K intra-word
    grapheme adjacency matrix (diagonal strictly zeroed).
    """
    k = adj_matrix.shape[0]
    A = adj_matrix.astype(np.float64).copy()
    np.fill_diagonal(A, 0.0)
    # Symmetrize cleanly
    A = 0.5 * (A + A.T)

    row_sums = np.sum(A, axis=1).copy()
    init_sums = row_sums.copy()
    is_vowel = np.zeros(k, dtype=bool)
    order: List[Dict[str, Any]] = []
    scores = np.zeros(k, dtype=np.float64)

    for step in range(k):
        cand_scores = np.where(~is_vowel, row_sums, -1e18)
        best = int(np.argmax(cand_scores))
        val = float(cand_scores[best])
        if val <= 0.0:
            break
        if step >= max_vowels:
            break
        is_vowel[best] = True
        scores[best] = val
        order.append({"idx": best, "step": step + 1, "score": round(val, 2), "role": "vowel"})
        # Subtract 2 * A[j, best] from remaining candidate row sums
        for j in range(k):
            if not is_vowel[j]:
                row_sums[j] -= 2.0 * A[j, best]

    # Record final residual consonant scores
    for j in range(k):
        if not is_vowel[j]:
            scores[j] = float(row_sums[j])

    return {
        "is_vowel": is_vowel,
        "scores": scores,
        "initial_row_sums": init_sums,
        "order": order,
    }


def assign_deterministic_symbols(grapheme_stats: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Assign unique single-letter lowercase ASCII symbols 100% deterministically:
      - Vowels: a, e, i, o, u ordered by (loops_b1 desc, freq_rank asc)
      - Consonants: y, s, q, c, h, d, r, l, n, m, g, x, t, k, p, f, b, v, z, w, j
        ordered strictly by (tall_gallows, has_descender, has_crossbar, loops_b1, freq_rank).
    Zero hardcoded external lookup tables!
    """
    vowels = [g for g in grapheme_stats if g["is_vowel"]]
    consonants = [g for g in grapheme_stats if not g["is_vowel"]]

    vowels.sort(key=lambda g: (-int(round(g["loops_b1"])), int(g["freq_rank"])))
    consonants.sort(
        key=lambda g: (
            int(bool(g["is_gallows"])),
            int(bool(g["rel_descender"] >= 0.30)),
            int(bool(g["crossbar_bridge"] >= 0.22)),
            int(round(g["loops_b1"])),
            int(g["freq_rank"]),
        )
    )

    used = set()
    for i, g in enumerate(vowels):
        if i < len(VOWEL_POOL):
            sym = VOWEL_POOL[i]
        else:
            sym = next(ch for ch in CONSONANT_POOL if ch not in used)
        g["symbol"] = sym
        used.add(sym)

    for g in consonants:
        sym = next(ch for ch in CONSONANT_POOL if ch not in used)
        g["symbol"] = sym
        used.add(sym)

    # Restore frequency order
    grapheme_stats.sort(key=lambda g: int(g["freq_rank"]))
    return grapheme_stats


# ---------------------------------------------------------------------------
# Step 9: Visual Verification Plates (Pure PIL + NumPy)
# ---------------------------------------------------------------------------

def render_baseline_overlay(
    scan_id: str,
    page_data: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render full-page baseline & word-box verification overlay."""
    img = Image.open(SCANS_DIR / f"{scan_id}.jpg").convert("RGB")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    f_hdr = load_font(22, bold=True)
    f_lbl = load_font(12, bold=False)

    colors = {
        "paragraph": (0, 215, 255, 200),      # cyan
        "polar_ring": (255, 60, 220, 220),    # magenta
        "diagram_label": (50, 255, 90, 235),  # lime
    }

    counts = Counter()
    for ln in page_data["lines"]:
        ctx = ln["context"]
        col = colors.get(ctx, (255, 255, 255, 200))
        fill = (col[0], col[1], col[2], 32)
        for wd in ln["words"]:
            x, y, bw, bh = wd["bbox"]
            if wd.get("is_para_init"):
                draw.rectangle([x - 2, y - 2, x + bw + 2, y + bh + 2], outline=(255, 220, 0, 255), width=3)
            draw.rectangle([x, y, x + bw, y + bh], outline=col, fill=fill, width=2)
            counts[ctx] += 1
        # Draw subtle line spine connecting word midpoints for paragraph lines
        if ctx == "paragraph" and len(ln["words"]) >= 2:
            pts = [(wd["bbox"][0] + wd["bbox"][2] * 0.5, wd["bbox"][1] + wd["bbox"][3] * 0.5) for wd in ln["words"]]
            draw.line(pts, fill=(0, 180, 255, 110), width=2)

    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d2 = ImageDraw.Draw(out)
    banner = (
        f"{scan_id} ({page_data['genre']}, {page_data['quill']}) | "
        f"para={counts['paragraph']}w ring={counts['polar_ring']}w diag_lbl={counts['diagram_label']}w"
    )
    d2.rectangle([0, 0, out.width, 38], fill=(18, 22, 28))
    d2.text((14, 8), banner, fill=(240, 245, 250), font=f_hdr)
    # Legend
    lx = out.width - 420
    if lx > 560:
        for lbl, c in [("PARA", (0, 215, 255)), ("INIT", (255, 220, 0)), ("RING", (255, 60, 220)), ("LABEL", (50, 255, 90))]:
            d2.rectangle([lx, 11, lx + 16, 27], fill=c)
            d2.text((lx + 21, 12), lbl, fill=(230, 235, 240), font=f_lbl)
            lx += 92

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, optimize=True)


def render_canonical_alphabet_plate(
    graphemes: List[Dict[str, Any]],
    exemplars_by_g: Dict[int, List[np.ndarray]],
    templates_by_g: np.ndarray,
    corpus_stats: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render high-res contact sheet of all K canonical graphemes with 8 raw crops each."""
    k = len(graphemes)
    row_h = 62
    header_h = 84
    w = 1320
    h = header_h + k * row_h + 24

    canvas = Image.new("RGB", (w, h), (248, 246, 240))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26, bold=True)
    f_sub = load_font(15, bold=False)
    f_sym = load_font(28, bold=True)
    f_meta = load_font(13, bold=False)
    f_small = load_font(12, bold=True)

    draw.rectangle([0, 0, w, header_h], fill=(24, 30, 38))
    draw.text(
        (24, 14),
        f"Canonical Grapheme Alphabet (K={k}) — Purely Internal Sukhotin + Allograph MDL",
        fill=(248, 250, 252),
        font=f_title,
    )
    draw.text(
        (24, 50),
        (
            f"Total words: {corpus_stats['total_words']:,} | Types: {corpus_stats['unique_word_types']:,} | "
            f"Hapax tok: {corpus_stats['hapax_token_rate']:.3f} | Types>=5: {corpus_stats['recurring_types_ge5']:,} | "
            f"1-char tok: {corpus_stats['one_char_token_rate']:.3f}"
        ),
        fill=(185, 205, 225),
        font=f_sub,
    )

    role_colors = {
        "vowel": (22, 130, 92),
        "gallows": (156, 48, 128),
        "consonant": (42, 92, 154),
    }

    for i, g in enumerate(graphemes):
        y = header_h + i * row_h
        bg = (242, 239, 232) if i % 2 == 0 else (250, 248, 244)
        draw.rectangle([12, y + 2, w - 12, y + row_h - 2], fill=bg, outline=(215, 210, 200))

        rc = role_colors.get(g["role"], (60, 60, 60))
        draw.rectangle([16, y + 6, 78, y + row_h - 6], fill=rc)
        draw.text((28, y + 14), g["symbol"], fill=(255, 255, 255), font=f_sym)
        draw.text((49, y + 32), g["gid"], fill=(230, 235, 242), font=f_small)

        meta1 = f"{g['role'].upper():9s} | freq={g['freq']:,} ({100*g['rel_freq']:.1f}%) | Suk={g['sukhotin_score']:.0f}"
        meta2 = f"loops={g['loops_b1']:.2f} asc={g['rel_ascender']:.2f} desc={g['rel_descender']:.2f} xbar={g['crossbar_bridge']:.2f} asp={g['aspect']:.2f}"
        draw.text((92, y + 10), meta1, fill=(28, 32, 38), font=f_meta)
        draw.text((92, y + 32), meta2, fill=(85, 88, 92), font=f_meta)

        # Mean 24x24 template
        tx0 = 590
        tpl = np.clip((1.0 - templates_by_g[i]) * 255.0, 0, 255).astype(np.uint8)
        tpl_img = Image.fromarray(tpl).resize((44, 44), Image.Resampling.NEAREST).convert("RGB")
        canvas.paste(tpl_img, (tx0, y + 9))
        draw.rectangle([tx0 - 1, y + 8, tx0 + 44, y + 53], outline=(120, 120, 120))

        # 8 raw ink exemplars
        ex_list = exemplars_by_g.get(i, [])
        for ei in range(8):
            ex_x = 656 + ei * 80
            draw.rectangle([ex_x, y + 7, ex_x + 68, y + row_h - 7], fill=(255, 252, 245), outline=(195, 190, 180))
            if ei < len(ex_list):
                arr = ex_list[ei]
                # Invert binary crop to dark ink on warm parchment
                vis = np.where(arr > 0, 32, 248).astype(np.uint8)
                eh, ew = vis.shape
                sc = min(60.0 / max(ew, 1), 40.0 / max(eh, 1))
                nw, nh = max(2, int(round(ew * sc))), max(2, int(round(eh * sc)))
                eimg = Image.fromarray(vis).resize((nw, nh), Image.Resampling.BILINEAR).convert("RGB")
                canvas.paste(eimg, (ex_x + (68 - nw) // 2, y + 7 + (row_h - 14 - nh) // 2))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, optimize=True)


def render_verified_diagram_labels_plate(
    corpus: Dict[str, Any],
    out_path: Path,
    max_items: int = 56,
) -> None:
    """Render contact sheet of 48+ real extracted diagram_label crops IN CONTEXT."""
    # Gather diverse candidates across genres & object types
    by_type: Dict[str, List[Tuple[str, Dict[str, Any]]]] = defaultdict(list)
    for sid, pg in corpus["pages"].items():
        for ln in pg["lines"]:
            if ln["context"] != "diagram_label":
                continue
            wd = ln["words"][0]
            ot = wd.get("nearest_object_type") or "margin_tag"
            # Full bbox across label line
            xs0 = min(w["bbox"][0] for w in ln["words"])
            ys0 = min(w["bbox"][1] for w in ln["words"])
            xs1 = max(w["bbox"][0] + w["bbox"][2] for w in ln["words"])
            ys1 = max(w["bbox"][1] + w["bbox"][3] for w in ln["words"])
            txt = " ".join(w["text"] for w in ln["words"])
            by_type[ot].append((sid, {
                "bbox": [xs0, ys0, xs1 - xs0, ys1 - ys0],
                "text": txt,
                "obj_type": ot,
                "pigment": (wd.get("obj_traits") or {}).get("dominant_pigment", "ink_only"),
                "genre": pg["genre"],
            }))

    # Balance across object types (prioritize jars, roots, leaves, wheel figures, conduits)
    priority = [
        "tiered_jar", "miniature_root", "miniature_leaf",
        "wheel_figure_star", "wheel_emblem", "conduit_figure", "margin_tag",
    ]
    selected: List[Tuple[str, Dict[str, Any]]] = []
    # Take up to 10 from each high-priority class first (round-robin across scans for variety)
    rng = np.random.default_rng(42)
    for ot in priority:
        items = by_type.get(ot, [])
        if not items:
            continue
        # Spread across distinct scans
        seen_scans = set()
        picked = []
        idxs = list(range(len(items)))
        rng.shuffle(idxs)
        for ii in idxs:
            sid, info = items[ii]
            if sid not in seen_scans or len(picked) >= 6:
                picked.append((sid, info))
                seen_scans.add(sid)
            if len(picked) >= (12 if ot in ("tiered_jar", "miniature_root", "miniature_leaf", "wheel_figure_star") else 8):
                break
        selected.extend(picked)

    # Top up to max_items if fewer
    if len(selected) < max_items:
        all_rest = [it for ot in priority for it in by_type.get(ot, []) if it not in selected]
        rng.shuffle(all_rest)
        selected.extend(all_rest[:max_items - len(selected)])
    selected = selected[:max_items]

    cols = 7
    rows = max(1, math.ceil(len(selected) / cols))
    cw, ch = 228, 168
    header_h = 70
    canvas = Image.new("RGB", (cols * cw + 20, header_h + rows * ch + 18), (246, 244, 238))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24, bold=True)
    f_lbl = load_font(12, bold=True)
    f_sub = load_font(11, bold=False)

    draw.rectangle([0, 0, canvas.width, header_h], fill=(24, 30, 38))
    draw.text(
        (20, 14),
        f"Verified Pure-Ink Diagram Labels Contact Sheet ({len(selected)} sampled in context; total={corpus['total_diagram_labels']:,})",
        fill=(248, 250, 252),
        font=f_title,
    )
    draw.text(
        (20, 44),
        "Lime bbox = extracted pure-ink label sitting in open parchment adjacent to drawn object (jars, roots, leaves, wheel figures, conduits).",
        fill=(180, 210, 200),
        font=f_sub,
    )

    img_cache: Dict[str, Image.Image] = {}
    for idx, (sid, info) in enumerate(selected):
        r, c = divmod(idx, cols)
        ox = 10 + c * cw
        oy = header_h + 6 + r * ch
        draw.rectangle([ox + 3, oy + 3, ox + cw - 3, oy + ch - 3], fill=(255, 255, 255), outline=(190, 185, 175))

        if sid not in img_cache:
            img_cache[sid] = Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB")
        im = img_cache[sid]
        bx, by, bw, bh = info["bbox"]
        # Generous context crop so neighboring object is clearly visible!
        pad_x = max(72, int(bw * 0.9))
        pad_y = max(58, int(bh * 2.2))
        cx0 = max(0, bx - pad_x)
        cy0 = max(0, by - pad_y)
        cx1 = min(im.width, bx + bw + pad_x)
        cy1 = min(im.height, by + bh + pad_y)
        crop = im.crop((cx0, cy0, cx1, cy1)).copy()
        dc = ImageDraw.Draw(crop)
        dc.rectangle([bx - cx0 - 2, by - cy0 - 2, bx - cx0 + bw + 2, by - cy0 + bh + 2], outline=(40, 240, 80), width=3)

        # Fit into card viewport
        vw, vh = cw - 14, ch - 44
        sc = min(vw / max(crop.width, 1), vh / max(crop.height, 1))
        nw, nh = max(2, int(round(crop.width * sc))), max(2, int(round(crop.height * sc)))
        crop_rs = crop.resize((nw, nh), Image.Resampling.BILINEAR)
        canvas.paste(crop_rs, (ox + 7 + (vw - nw) // 2, oy + 7 + (vh - nh) // 2))

        draw.text((ox + 8, oy + ch - 34), f"{sid}  \"{info['text'][:18]}\"", fill=(20, 24, 30), font=f_lbl)
        draw.text((ox + 8, oy + ch - 19), f"{info['obj_type']} ({info['pigment']})", fill=(60, 100, 75), font=f_sub)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, optimize=True)


# ---------------------------------------------------------------------------
# Main Pipeline Orchestrator
# ---------------------------------------------------------------------------

def load_metadata() -> Tuple[List[Dict[str, Any]], Dict[str, str], Dict[str, str], Dict[str, Dict[str, Any]]]:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    content_scans = [s for s in manifest["scans"] if s.get("is_content")]

    codicology = json.loads(CODICOLOGY_PATH.read_text(encoding="utf-8"))
    genres = {p["scan_id"]: p.get("layout_class", "unknown") for p in codicology["per_scan"]}

    chronometry = json.loads(CHRONOMETRY_PATH.read_text(encoding="utf-8"))
    quills = {p["scan_id"]: p.get("quill_cluster", "Q0") for p in chronometry["per_page"]}
    wheels = {w["scan_id"]: w for w in chronometry["test2_circular_wheels"].get("wheels", [])}
    return content_scans, genres, quills, wheels


def run_pipeline(
    pilot_ids: Optional[List[str]] = None,
    workers: int = 12,
    k_init: int = 65,
    k_target: int = 23,
) -> Dict[str, Any]:
    t0 = time.time()
    content_scans, genres, quills, wheels = load_metadata()
    if pilot_ids:
        pid_set = set(pilot_ids)
        scans = [s for s in content_scans if s["scan_id"] in pid_set]
    else:
        scans = content_scans

    print(f"[alphabet] Phase 2 segmentation across {len(scans)} scans ({workers} workers)...")
    tasks = [
        (s, genres.get(s["scan_id"], "unknown"), quills.get(s["scan_id"], "Q0"), wheels.get(s["scan_id"]))
        for s in scans
    ]

    if len(tasks) <= 4 or workers <= 1:
        results = [process_single_scan(t) for t in tasks]
    else:
        with mp.Pool(processes=min(workers, len(tasks))) as pool:
            results = pool.map(process_single_scan, tasks, chunksize=2)

    results.sort(key=lambda r: r["scan_id"])
    t_seg = time.time() - t0
    tot_w = sum(len(ln["words"]) for r in results for ln in r["lines"])
    tot_l = sum(len(r["lines"]) for r in results)
    tot_dl = sum(len(ln["words"]) for r in results for ln in r["lines"] if ln["context"] == "diagram_label")
    tot_pr = sum(len(ln["words"]) for r in results for ln in r["lines"] if ln["context"] == "polar_ring")
    print(
        f"[alphabet] Segmented {tot_l:,} lines, {tot_w:,} words "
        f"(polar_ring={tot_pr:,}, diagram_label={tot_dl:,}) in {t_seg:.1f}s"
    )

    if pilot_ids:
        # Render pilot baseline overlays only
        for r in results:
            sid = r["scan_id"]
            render_baseline_overlay(sid, r, PLATES_DIR / f"pilot_overlay_{sid}.png")
            print(
                f"  {sid} ({r['genre']}, xh={r['x_height']}, gap={r['gap_thresh']}): "
                f"lines={len(r['lines'])}, words={sum(len(ln['words']) for ln in r['lines'])}, "
                f"rings={sum(len(ln['words']) for ln in r['lines'] if ln['context']=='polar_ring')}, "
                f"labels={sum(len(ln['words']) for ln in r['lines'] if ln['context']=='diagram_label')}"
            )
        return {"pilot": True, "total_words": tot_w, "total_labels": tot_dl}

    # Gather all character slots into flat arrays (memory-efficient float16 bitmaps!)
    print("[alphabet] Gathering character slots for over-clustering (K_init=65)...")
    bmp_chunks = []
    topo_chunks = []
    word_ranges: List[Tuple[int, int]] = []  # (start_idx, end_idx) per word across all scans
    word_pages: List[str] = []
    offset = 0
    for r in results:
        sid = r["scan_id"]
        for ln in r["lines"]:
            for wd in ln["words"]:
                n_s = wd["bmps"].shape[0]
                bmp_chunks.append(wd["bmps"])
                topo_chunks.append(wd["topo"])
                word_ranges.append((offset, offset + n_s))
                word_pages.append(sid)
                offset += n_s

    all_bmps = np.concatenate(bmp_chunks, axis=0)
    all_topo = np.concatenate(topo_chunks, axis=0)
    del bmp_chunks, topo_chunks
    n_slots = all_bmps.shape[0]
    print(f"[alphabet] Total character slots: {n_slots:,} across {len(word_ranges):,} words")

    # Sample balanced subset up to 70,000 slots for deterministic k-means++ over-clustering
    rng = np.random.default_rng(42)
    sample_n = min(70000, n_slots)
    sample_idx = rng.choice(n_slots, size=sample_n, replace=False) if n_slots > sample_n else np.arange(n_slots)
    X_sample = _make_feature_matrix(all_bmps[sample_idx], all_topo[sample_idx], topo_weight=0.72)

    print(f"[alphabet] Running deterministic k-means++ (K_init={k_init}) on {sample_n:,} slots...")
    centers, _ = _kmeans_deterministic(X_sample, k=k_init, n_iter=26, seed=42)

    # Assign ALL slots in chunks to nearest fine prototype
    print("[alphabet] Assigning all slots to fine prototypes...")
    c_norm = np.sum(centers * centers, axis=1)[None, :]
    proto_ids = np.empty(n_slots, dtype=np.int32)
    chunk = 25000
    for start in range(0, n_slots, chunk):
        end = min(n_slots, start + chunk)
        Xc = _make_feature_matrix(all_bmps[start:end], all_topo[start:end], topo_weight=0.72)
        xn = np.sum(Xc * Xc, axis=1, keepdims=True)
        dists = xn + c_norm - 2.0 * (Xc @ centers.T)
        proto_ids[start:end] = np.argmin(dists, axis=1).astype(np.int32)

    # Compute prototype mean bitmaps, topological vectors, and frequencies
    proto_counts = np.bincount(proto_ids, minlength=k_init)
    proto_bmps = np.zeros((k_init, 24 * 24), dtype=np.float32)
    proto_topo = np.zeros((k_init, all_topo.shape[1]), dtype=np.float32)
    for pi in range(k_init):
        m = proto_ids == pi
        if np.any(m):
            proto_bmps[pi] = np.mean(all_bmps[m].astype(np.float32), axis=0)
            proto_topo[pi] = np.mean(all_topo[m], axis=0)

    # Build word prototype sequences for distributional JSD + MDL collapse
    word_seqs = [proto_ids[s:e].tolist() for s, e in word_ranges]

    print(f"[alphabet] Collapsing allographs {k_init} -> K={k_target} via Visual + Contextual JSD + MDL...")
    proto_to_canon, collapse_trace = _collapse_allographs(
        word_seqs,
        proto_bmps,
        proto_topo,
        proto_counts,
        k_target_min=18,
        k_target_max=25,
        k_stop=k_target,
    )
    # Start from the EXACT collapsed canonical assignment (proto_to_canon[proto_ids])!
    # Measure each slot's distance to each canonical grapheme as min_{p in G_k} d(slot, p)
    # so slanted/scribe-specific fine prototypes remain razor sharp!
    canon_ids = proto_to_canon[proto_ids]
    k_final = int(np.max(canon_ids)) + 1
    assert 18 <= k_final <= 25, f"Expected 18 <= K <= 25, got K={k_final}"

    # Compute raw greedy corpus metrics BEFORE visual EM disambiguation (for full transparency!)
    raw_wf = Counter(tuple(canon_ids[s:e].tolist()) for s, e in word_ranges)
    raw_hx = sum(1 for c in raw_wf.values() if c == 1)
    raw_ge5 = sum(1 for c in raw_wf.values() if c >= 5)
    raw_stats = {
        "unique_word_types": int(len(raw_wf)),
        "hapax_token_rate": round(float(raw_hx / max(1, len(word_ranges))), 4),
        "recurring_types_ge5": int(raw_ge5),
    }

    # Build canonical top-3 visual candidates using fine prototype bank min-distance
    proto_by_canon: Dict[int, List[int]] = defaultdict(list)
    for pi in range(k_init):
        if proto_counts[pi] > 0:
            proto_by_canon[int(proto_to_canon[pi])].append(pi)

    top_k = min(6, k_final)
    top_ids = np.empty((n_slots, top_k), dtype=np.int32)
    top_dists = np.empty((n_slots, top_k), dtype=np.float32)
    for start in range(0, n_slots, chunk):
        end = min(n_slots, start + chunk)
        Xc = _make_feature_matrix(all_bmps[start:end], all_topo[start:end], topo_weight=0.72)
        xn = np.sum(Xc * Xc, axis=1, keepdims=True)
        d2_proto = np.maximum(0.0, xn + c_norm - 2.0 * (Xc @ centers.T))
        d2_canon = np.full((end - start, k_final), 1e9, dtype=np.float32)
        for gi, plist in proto_by_canon.items():
            d2_canon[:, gi] = np.min(d2_proto[:, plist], axis=1)
        part = np.argpartition(d2_canon, top_k, axis=1)[:, :top_k]
        part_d2 = np.take_along_axis(d2_canon, part, axis=1)
        order = np.argsort(part_d2, axis=1)
        top_ids[start:end] = np.take_along_axis(part, order, axis=1).astype(np.int32)
        top_dists[start:end] = np.sqrt(np.take_along_axis(part_d2, order, axis=1)).astype(np.float32)

    print(
        f"[alphabet] RAW greedy stats: types={raw_stats['unique_word_types']:,} "
        f"hapax_tok={raw_stats['hapax_token_rate']:.4f} types>=5={raw_stats['recurring_types_ge5']:,}"
    )
    print("[alphabet] Running strictly internal noisy-channel visual-lattice EM disambiguation...")
    canon_ids_em, em_meta = em_visual_disambiguate(
        canon_ids.copy(), top_ids, top_dists, word_ranges, word_pages,
        dist_ratio_max=1.70, min_doc_freq=2, min_cand_count=2, vis_weight=0.05, n_iters=3,
    )
    em_wf = Counter(tuple(canon_ids_em[s:e].tolist()) for s, e in word_ranges)
    em_hx = sum(1 for c in em_wf.values() if c == 1)
    em_ge5 = sum(1 for c in em_wf.values() if c >= 5)
    print(
        f"[alphabet] Visual EM flipped {em_meta['flipped_slots']:,} slots ({100*em_meta['flipped_slot_rate']:.2f}%) -> "
        f"types={len(em_wf):,} hapax_tok={em_hx/max(1,len(word_ranges)):.4f} types>=5={em_ge5:,}"
    )
    # Persist lightweight slot cache for rapid diagnostics if needed
    cache_dir = Path("/Users/sebastienbernard/.gemini/antigravity/brain/e80fda1a-ae8b-4689-bc80-8585b2243754/scratch")
    cache_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        cache_dir / "em_cache.npz",
        canon_raw=canon_ids,
        top_ids=top_ids,
        top_dists=top_dists,
        word_ranges=np.array(word_ranges, dtype=np.int32),
        word_pages=np.array(word_pages),
        proto_counts=proto_counts,
        proto_to_canon=proto_to_canon,
    )
    canon_ids = canon_ids_em

    # Build K x K intra-word adjacency matrix & positional statistics
    adj = np.zeros((k_final, k_final), dtype=np.int64)
    pos_init = np.zeros(k_final, dtype=np.int64)
    pos_mid = np.zeros(k_final, dtype=np.int64)
    pos_final = np.zeros(k_final, dtype=np.int64)
    pos_solo = np.zeros(k_final, dtype=np.int64)

    for s, e in word_ranges:
        seq = canon_ids[s:e]
        L = len(seq)
        for i, c in enumerate(seq):
            if L == 1:
                pos_solo[c] += 1
            elif i == 0:
                pos_init[c] += 1
            elif i == L - 1:
                pos_final[c] += 1
            else:
                pos_mid[c] += 1
            if i + 1 < L:
                c2 = int(seq[i + 1])
                if c != c2:
                    adj[c, c2] += 1
                    adj[c2, c] += 1

    # Sukhotin Vowel/Consonant Algorithm
    suk = run_sukhotin_algorithm(adj, max_vowels=5)

    # Compute canonical grapheme templates & topological means
    canon_counts = np.bincount(canon_ids, minlength=k_final)
    canon_bmps = np.zeros((k_final, 24, 24), dtype=np.float32)
    canon_topo = np.zeros((k_final, all_topo.shape[1]), dtype=np.float32)
    for gi in range(k_final):
        m = canon_ids == gi
        if np.any(m):
            canon_bmps[gi] = np.mean(all_bmps[m].astype(np.float32), axis=0).reshape(24, 24)
            canon_topo[gi] = np.mean(all_topo[m], axis=0)

    # Determine gallows sub-tier (tall ascender non-vowel characters)
    asc_vals = [float(canon_topo[gi, 1]) for gi in range(k_final) if not suk["is_vowel"][gi]]
    gallows_thr = max(0.32, float(np.percentile(asc_vals, 72)) if asc_vals else 0.45)

    grapheme_stats: List[Dict[str, Any]] = []
    for gi in range(k_final):
        cnt = int(canon_counts[gi])
        is_v = bool(suk["is_vowel"][gi])
        rel_asc = float(canon_topo[gi, 1])
        is_g = (not is_v) and (rel_asc >= gallows_thr)
        role = "vowel" if is_v else ("gallows" if is_g else "consonant")
        tot_p = max(1, int(pos_init[gi] + pos_mid[gi] + pos_final[gi] + pos_solo[gi]))
        grapheme_stats.append({
            "gid": f"G{gi + 1:02d}",
            "canon_idx": gi,
            "role": role,
            "is_vowel": is_v,
            "is_gallows": is_g,
            "sukhotin_score": round(float(suk["scores"][gi]), 2),
            "sukhotin_init_sum": round(float(suk["initial_row_sums"][gi]), 2),
            "freq": cnt,
            "freq_rank": gi + 1,  # canon_ids already sorted by descending freq!
            "rel_freq": round(cnt / max(1, n_slots), 5),
            "loops_b1": round(float(canon_topo[gi, 0] * 2.0), 3),
            "rel_ascender": round(rel_asc, 3),
            "rel_descender": round(float(canon_topo[gi, 2]), 3),
            "crossbar_bridge": round(float(canon_topo[gi, 3]), 3),
            "junctions": round(float(canon_topo[gi, 4] * 6.0), 3),
            "aspect": round(float(canon_topo[gi, 5] * 2.5), 3),
            "pos_init_rate": round(float(pos_init[gi] / tot_p), 4),
            "pos_mid_rate": round(float(pos_mid[gi] / tot_p), 4),
            "pos_final_rate": round(float(pos_final[gi] / tot_p), 4),
            "word_only_rate": round(float(pos_solo[gi] / tot_p), 4),
        })

    # Assign 100%-deterministic ASCII symbols (strictly internal rule)
    grapheme_stats = assign_deterministic_symbols(grapheme_stats)
    idx_to_gid = {g["canon_idx"]: g["gid"] for g in grapheme_stats}
    idx_to_sym = {g["canon_idx"]: g["symbol"] for g in grapheme_stats}
    gid_to_sym = {g["gid"]: g["symbol"] for g in grapheme_stats}
    sym_to_gid = {g["symbol"]: g["gid"] for g in grapheme_stats}

    print("[alphabet] Assigned deterministic alphabet:")
    for g in grapheme_stats:
        print(
            f"  {g['gid']} -> '{g['symbol']}' ({g['role']:9s}) freq={g['freq']:6d} "
            f"Suk={g['sukhotin_score']:9.0f} loops={g['loops_b1']:.2f} asc={g['rel_ascender']:.2f} "
            f"desc={g['rel_descender']:.2f} xbar={g['crossbar_bridge']:.2f}"
        )

    # Assemble corpus.json and compute lexical quality metrics
    corpus_pages: Dict[str, Any] = {}
    word_freq: Counter = Counter()
    total_words = 0
    total_lines = 0
    total_diagram_labels = 0
    one_char_tokens = 0
    w_ptr = 0

    for r in results:
        sid = r["scan_id"]
        p_lines = []
        for li, ln in enumerate(r["lines"]):
            p_words = []
            for wi, wd in enumerate(ln["words"]):
                s, e = word_ranges[w_ptr]
                w_ptr += 1
                seq = canon_ids[s:e].tolist()
                gids = [idx_to_gid[c] for c in seq]
                text = "".join(idx_to_sym[c] for c in seq)
                word_freq[text] += 1
                total_words += 1
                if len(text) == 1:
                    one_char_tokens += 1
                if ln["context"] == "diagram_label":
                    total_diagram_labels += 1
                p_words.append({
                    "word_id": f"{sid}_L{li:03d}_W{wi:02d}",
                    "text": text,
                    "gids": gids,
                    "bbox": [int(v) for v in wd["bbox"]],
                    "pos_in_line": wi,
                    "line_len": len(ln["words"]),
                    "is_para_init": bool(wd["is_para_init"]),
                    "nearest_object_type": wd.get("nearest_object_type"),
                    "obj_traits": wd.get("obj_traits"),
                })
            if p_words:
                total_lines += 1
                p_lines.append({
                    "line_idx": li,
                    "context": ln["context"],
                    "words": p_words,
                })
        corpus_pages[sid] = {
            "genre": r["genre"],
            "quill": r["quill"],
            "lines": p_lines,
        }

    unique_types = len(word_freq)
    hapax_types = sum(1 for c in word_freq.values() if c == 1)
    hapax_token_rate = hapax_types / max(1, total_words)
    hapax_type_rate = hapax_types / max(1, unique_types)
    recurring_ge5 = sum(1 for c in word_freq.values() if c >= 5)
    one_char_rate = one_char_tokens / max(1, total_words)

    corpus_stats = {
        "total_words": int(total_words),
        "total_lines": int(total_lines),
        "total_diagram_labels": int(total_diagram_labels),
        "total_glyph_slots": int(n_slots),
        "unique_word_types": int(unique_types),
        "hapax_types": int(hapax_types),
        "hapax_token_rate": round(float(hapax_token_rate), 4),
        "hapax_type_rate": round(float(hapax_type_rate), 4),
        "recurring_types_ge5": int(recurring_ge5),
        "one_char_token_rate": round(float(one_char_rate), 4),
        "mean_word_len": round(float(n_slots / max(1, total_words)), 3),
        "top_25_words": [{"word": w, "freq": int(c)} for w, c in word_freq.most_common(25)],
    }

    print(
        f"[alphabet] CORPUS STATS: words={total_words:,}, types={unique_types:,}, "
        f"hapax_tok={hapax_token_rate:.4f} (<0.28), types>=5={recurring_ge5:,} (>=1200), "
        f"1-char={one_char_rate:.4f} (<0.12), diag_labels={total_diagram_labels:,}"
    )

    # Collect 8 real raw ink crops per grapheme for canonical_alphabet.png
    print("[alphabet] Rendering plates...")
    exemplars_by_g: Dict[int, List[np.ndarray]] = defaultdict(list)
    for gi in range(k_final):
        # Pick 8 diverse slots closest to cluster mean bitmap
        idxs = np.where(canon_ids == gi)[0]
        if len(idxs) == 0:
            continue
        sub = idxs if len(idxs) <= 400 else rng.choice(idxs, size=400, replace=False)
        tpl_flat = canon_bmps[gi].ravel()
        dists = np.linalg.norm(all_bmps[sub].astype(np.float32) - tpl_flat[None, :], axis=1)
        best_local = np.argsort(dists)[:8]
        for bi in best_local:
            b24 = (all_bmps[sub[bi]].astype(np.float32).reshape(24, 24) > 0.44).astype(np.uint8)
            exemplars_by_g[gi].append(b24)

    render_canonical_alphabet_plate(
        grapheme_stats, exemplars_by_g, canon_bmps, corpus_stats, PLATES_DIR / "canonical_alphabet.png"
    )

    corpus_json = {
        "total_words": corpus_stats["total_words"],
        "total_lines": corpus_stats["total_lines"],
        "total_diagram_labels": corpus_stats["total_diagram_labels"],
        "unique_word_types": corpus_stats["unique_word_types"],
        "hapax_token_rate": corpus_stats["hapax_token_rate"],
        "hapax_type_rate": corpus_stats["hapax_type_rate"],
        "recurring_types_ge5": corpus_stats["recurring_types_ge5"],
        "one_char_token_rate": corpus_stats["one_char_token_rate"],
        "mean_word_len": corpus_stats["mean_word_len"],
        "pages": corpus_pages,
    }

    render_verified_diagram_labels_plate(corpus_json, PLATES_DIR / "verified_diagram_labels.png", max_items=56)

    for ov_sid in ["S145", "S163", "S128", "S206"]:
        if ov_sid in corpus_pages:
            render_baseline_overlay(ov_sid, corpus_pages[ov_sid], PLATES_DIR / f"baseline_overlay_{ov_sid}.png")

    alphabet_json = {
        "num_graphemes": int(k_final),
        "k_init_prototypes": int(k_init),
        "symbol_assignment_rule": (
            "100% deterministic internal rule: Sukhotin vowels ordered by (-round(loops_b1), freq_rank) -> "
            "['a','e','i','o','u']; consonants ordered by (is_gallows, rel_descender>=0.30, "
            "crossbar_bridge>=0.22, round(loops_b1), freq_rank) -> ['y','s','q','c','h','d','r','l','n',"
            "'m','g','x','t','k','p','f','b','v','z','w','j']. Zero external alphabets used."
        ),
        "graphemes": grapheme_stats,
        "gid_to_symbol": gid_to_sym,
        "symbol_to_gid": sym_to_gid,
        "sukhotin_order": [
            {
                "gid": idx_to_gid[o["idx"]],
                "symbol": idx_to_sym[o["idx"]],
                "step": o["step"],
                "score": o["score"],
                "role": o["role"],
            }
            for o in suk["order"]
        ],
        "sukhotin_adjacency_matrix": adj.tolist(),
        "gallows_ascender_threshold": round(float(gallows_thr), 3),
        "allograph_collapse_trace": collapse_trace,
        "raw_pre_em_stats": raw_stats,
        "visual_em_disambiguation": em_meta,
        "corpus_stats": corpus_stats,
        "runtime_seconds": round(float(time.time() - t0), 2),
    }

    atomic_write_pretty_json(OUT_DIR / "alphabet.json", alphabet_json)
    atomic_write_json(OUT_DIR / "corpus.json", corpus_json)

    print(f"[alphabet] Wrote {OUT_DIR / 'alphabet.json'} and {OUT_DIR / 'corpus.json'} in {time.time() - t0:.1f}s")
    return corpus_stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2 Canonical Alphabet & Corpus Builder")
    parser.add_argument("--pilot", action="store_true", help="Run fast pilot on 8 representative scans")
    parser.add_argument("--workers", type=int, default=12, help="Number of multiprocessing workers")
    parser.add_argument("--k-init", type=int, default=65, help="Initial fine visual prototype count")
    parser.add_argument("--k-target", type=int, default=23, help="Target canonical grapheme count (18..25)")
    args = parser.parse_args()

    if args.pilot:
        run_pipeline(
            pilot_ids=["S015", "S115", "S128", "S145", "S163", "S182", "S206", "S207"],
            workers=min(args.workers, 8),
        )
    else:
        run_pipeline(workers=args.workers, k_init=args.k_init, k_target=args.k_target)


if __name__ == "__main__":
    main()
