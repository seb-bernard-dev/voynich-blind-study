#!/usr/bin/env python3
"""Whole-Glyph & Ligature-Preserving Viterbi Recognizer v3 (Phase 3).

Purely internal, zero-external-knowledge orthographic analyzer:
  1. Adaptive local-background ink extraction preserving hairline loops,
     crossbar benches, tall gallows ascenders, and descending hooks.
  2. 64-D 4-orientation stroke-gradient HOG + 14-D topological signature
     on 32x32 aspect-preserving normalized glyphs.
  3. Isolated whole-glyph & atomic-ligature prototype discovery (18 <= K <= 26)
     with explicit topological preservation (loop-stem opener, closed oval,
     open curve, teardrop, crossbar bench, plumed bench, 1-leg & 2-leg tall
     gallows, stacked double-loop, upper-loop descender hook, vertical minims,
     and arched curves).
  4. 1D Viterbi Dynamic-Programming word segmentation over stroke-pinch cut
     points (scoring whole-glyph HOG+topology distance, width prior, cut ink
     cost, and empirical bigram transitions) so touching glyphs split cleanly
     without slicing inside loops or crossbar benches.
  5. Deterministic ASCII transcription symbol assignment via Sukhotin's V/C
     algorithm + pure topological invariants (zero external alphabet tables).
  6. Whole-word visual HOG clustering to audit spelling consistency.
  7. Cached importable transcribe_crop(crop, catalog=None) helper.
"""

from __future__ import annotations

import json
import math
import os
import re
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
SCANS_DIR = ROOT / "data" / "scans"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
PHASE2_CORPUS_PATH = ROOT / "data" / "lang" / "corpus.json"

OUT_DIR = ROOT / "data" / "v3"
PLATES_DIR = OUT_DIR / "plates"
CATALOG_PATH = OUT_DIR / "glyph_catalog.json"
CORPUS_V3_PATH = OUT_DIR / "corpus_v3.json"
WORD_CLUSTERS_PATH = OUT_DIR / "word_clusters.json"

PLATE_CATALOG_PATH = PLATES_DIR / "viterbi_glyph_catalog.png"
PLATE_S145_PATH = PLATES_DIR / "viterbi_s145_decode_check.png"

# Feature weights (HOG is L2-normalized 64-D, topo is 14-D scaled)
TOPO_NAMES = [
    "loops_b1",
    "loop_y_centroid",
    "four_shape_score",
    "oval_o_score",
    "bench_crossbar_score",
    "plume_overhead_score",
    "gallows_1leg_score",
    "gallows_2leg_score",
    "double_loop_8_score",
    "hook_9_score",
    "minim_vert_score",
    "right_arch_score",
    "rel_ascender",
    "rel_descender",
]

TOPO_WEIGHT = 0.42
GLYPH_SIZE = 32

# Module-level cache for fast repeated transcribe_crop() calls
_CATALOG_CACHE: Dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Atomic IO & Font Helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, data: Any, indent: Optional[int] = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def load_font(size: int = 16, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Supplemental/Courier New Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Courier New.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Local Adaptive Ink Extraction
# ---------------------------------------------------------------------------

def to_rgb_array(arr: np.ndarray) -> np.ndarray:
    a = np.asarray(arr)
    if a.ndim == 2:
        return np.stack([a, a, a], axis=-1)
    if a.ndim == 3 and a.shape[2] == 4:
        return a[:, :, :3]
    if a.ndim == 3 and a.shape[2] == 1:
        return np.repeat(a, 3, axis=2)
    return a


def binarize_crop_local(
    img: np.ndarray,
    bbox: Optional[Tuple[int, int, int, int]] = None,
    context_pad: int = 20,
    is_rgb_color: Optional[bool] = None,
) -> np.ndarray:
    """Extract clean neutral dark ink mask preserving hairlines & suppressing paint.

    If bbox=(x, y, bw, bh) is given, img is the full page array and we estimate
    parchment background from a padded context window around bbox, returning the
    cropped boolean mask of shape (bh, bw).
    """
    arr = to_rgb_array(img)
    H, W, _ = arr.shape
    if H == 0 or W == 0:
        return np.zeros((0, 0), dtype=bool)

    if is_rgb_color is None:
        is_rgb_color = (img.ndim == 3 and img.shape[2] >= 3)

    if bbox is not None:
        x, y, bw, bh = [int(v) for v in bbox]
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(W, x + bw)
        y1 = min(H, y + bh)
        if x1 <= x0 or y1 <= y0:
            return np.zeros((0, 0), dtype=bool)
        sub = arr[y0:y1, x0:x1].astype(np.float32)
        px0 = max(0, x0 - context_pad)
        py0 = max(0, y0 - context_pad)
        px1 = min(W, x1 + context_pad)
        py1 = min(H, y1 + context_pad)
        pctx = arr[py0:py1, px0:px1].astype(np.float32)
    else:
        sub = arr.astype(np.float32)
        pctx = sub

    lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    plum = 0.299 * pctx[:, :, 0] + 0.587 * pctx[:, :, 1] + 0.114 * pctx[:, :, 2]

    bg = float(np.percentile(plum, 82))
    if bg < 40.0:
        bg = float(np.max(plum)) if plum.size else 255.0
    if bg < 30.0:
        return np.zeros(lum.shape, dtype=bool)

    dark = bg - lum
    thr = max(18.0, 0.21 * bg)

    # Check if synthetic pure grayscale / high-contrast image
    if is_rgb_color:
        bg_rgb = np.array(
            [float(np.percentile(pctx[:, :, k], 82)) for k in range(3)],
            dtype=np.float32,
        )
        diff = bg_rgb - sub
        chroma = np.max(diff, axis=2) - np.min(diff, axis=2)
        # Allow slightly warm iron-gall ink while rejecting green/blue/red washes
        ink = (dark > thr) & (chroma < np.maximum(28.0, 0.62 * dark + 12.0))
    else:
        ink = dark > thr

    # Gently remove isolated 1-3px specks (keep genuine thin strokes)
    if np.any(ink):
        lab, n = ndimage.label(ink)
        if n > 0:
            areas = np.bincount(lab.ravel())
            keep = areas >= 4
            keep[0] = False
            ink = keep[lab]
    return ink


def estimate_word_core_band(ink: np.ndarray, x_height_hint: float) -> Tuple[int, int, float]:
    """Estimate vertical core band [y_core_top, y_core_bot] and effective x_height."""
    h, w = ink.shape
    if h == 0 or not np.any(ink):
        return 0, h, max(8.0, float(x_height_hint))

    row_sum = np.sum(ink, axis=1).astype(np.float32)
    row_nz = np.where(row_sum > 0)[0]
    if row_nz.size == 0:
        return 0, h, max(8.0, float(x_height_hint))

    y_min, y_max = int(row_nz[0]), int(row_nz[-1]) + 1
    span = max(1, y_max - y_min)

    if x_height_hint > 0:
        xh = float(x_height_hint)
    else:
        xh = float(max(8.0, min(span, 0.72 * span + 3.0)))

    # Weighted center of mass finds the core x-height band reliably even with ascenders/descenders
    ys = np.arange(h, dtype=np.float32)
    smooth = ndimage.gaussian_filter1d(row_sum, sigma=max(1.0, 0.12 * xh))
    peak = float(np.max(smooth))
    if peak <= 0:
        return y_min, y_max, xh

    # High-density core rows (>= 32% of row peak)
    core_rows = np.where(smooth >= 0.32 * peak)[0]
    if core_rows.size >= 3:
        ct = int(core_rows[0])
        cb = int(core_rows[-1]) + 1
        # Clamp core height to plausible band around xh
        if cb - ct > 1.38 * xh:
            # Take window of height ~xh centered at peak mass
            yc = int(round(float(np.sum(ys * smooth) / np.sum(smooth))))
            ct = max(0, yc - int(round(0.5 * xh)))
            cb = min(h, ct + int(round(xh)))
        elif cb - ct < 0.62 * xh and span >= 0.75 * xh:
            mid = 0.5 * (ct + cb)
            ct = max(0, int(round(mid - 0.5 * xh)))
            cb = min(h, ct + int(round(xh)))
    else:
        yc = int(round(float(np.sum(ys * smooth) / np.sum(smooth))))
        ct = max(0, yc - int(round(0.5 * xh)))
        cb = min(h, ct + int(round(xh)))

    return ct, max(ct + 2, cb), xh


# ---------------------------------------------------------------------------
# 64-D Stroke-Gradient HOG + 14-D Topological Signature
# ---------------------------------------------------------------------------

def normalize_glyph_32(bin_crop: np.ndarray, size: int = GLYPH_SIZE) -> Tuple[np.ndarray, np.ndarray]:
    """Aspect-preserving resize into size x size canvas (2px margin).

    Returns (float_gray [0..1], crisp_bool).
    """
    h, w = bin_crop.shape
    canvas = np.zeros((size, size), dtype=np.float32)
    if h == 0 or w == 0 or not np.any(bin_crop):
        return canvas, canvas > 0.5

    inner = size - 4
    scale = float(inner) / float(max(h, w))
    nh = max(1, min(inner, int(round(h * scale))))
    nw = max(1, min(inner, int(round(w * scale))))

    pil_im = Image.fromarray((bin_crop.astype(np.uint8) * 255))
    resized = np.asarray(pil_im.resize((nw, nh), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    y0 = (size - nh) // 2
    x0 = (size - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = resized
    crisp = canvas >= 0.40
    return canvas, crisp


def compute_hog64(gray32: np.ndarray) -> np.ndarray:
    """Compute 64-D L2-normalized 4-orientation unsigned stroke-gradient HOG (4x4 cells)."""
    gx = ndimage.sobel(gray32, axis=1, mode="constant")
    gy = ndimage.sobel(gray32, axis=0, mode="constant")
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx) % np.pi  # [0, pi)

    # Soft-bin into 4 orientation bins centered at 0, pi/4, pi/2, 3*pi/4
    bin_pos = (ang / np.pi) * 4.0
    b0 = np.floor(bin_pos).astype(np.int32) % 4
    frac = bin_pos - np.floor(bin_pos)
    b1 = (b0 + 1) % 4

    hog = np.zeros((4, 4, 4), dtype=np.float32)
    cell = GLYPH_SIZE // 4  # 8x8
    for r in range(4):
        r0, r1 = r * cell, (r + 1) * cell
        for c in range(4):
            c0, c1 = c * cell, (c + 1) * cell
            m = mag[r0:r1, c0:c1]
            i0 = b0[r0:r1, c0:c1]
            i1 = b1[r0:r1, c0:c1]
            f = frac[r0:r1, c0:c1]
            w0 = m * (1.0 - f)
            w1 = m * f
            for k in range(4):
                hog[r, c, k] = float(np.sum(w0[i0 == k]) + np.sum(w1[i1 == k]))

    vec = hog.ravel()
    norm = float(np.linalg.norm(vec))
    if norm > 1e-6:
        vec = vec / norm
    return vec


def _analyze_holes(bin_crop: np.ndarray) -> Tuple[int, float, List[Tuple[int, float, float, float]]]:
    """Find true enclosed interior holes.

    Returns (count, mean_y_norm, list of (area, cx_norm, cy_norm, area_frac)).
    """
    h, w = bin_crop.shape
    fg_area = int(np.sum(bin_crop))
    if h < 4 or w < 4 or fg_area < 6:
        return 0, 0.5, []

    padded = np.pad(bin_crop, 1, mode="constant", constant_values=False)
    lab, n = ndimage.label(~padded)
    if n <= 1:
        return 0, 0.5, []

    # Label 1 is exterior background (connected to padded border (0, 0))
    bg_label = int(lab[0, 0])
    min_hole = max(3, int(round(0.014 * fg_area)))
    holes: List[Tuple[int, float, float, float]] = []
    areas = np.bincount(lab.ravel())
    tot_bbox = float(max(1, h * w))
    for i in range(1, n + 1):
        if i == bg_label:
            continue
        a = int(areas[i])
        if a < min_hole:
            continue
        ys, xs = np.where(lab[1:-1, 1:-1] == i)
        if ys.size == 0:
            continue
        cy = float(np.mean(ys)) / float(max(1, h - 1))
        cx = float(np.mean(xs)) / float(max(1, w - 1))
        holes.append((a, cx, cy, float(a) / tot_bbox))

    # Sort holes top-to-bottom
    holes.sort(key=lambda t: t[2])
    mean_y = float(np.mean([t[2] for t in holes])) if holes else 0.5
    return len(holes), mean_y, holes


def _count_vertical_legs(bin_crop: np.ndarray, y_lo: float = 0.52, y_hi: float = 0.88) -> int:
    """Count distinct vertical stroke legs crossing the lower-mid band."""
    h, w = bin_crop.shape
    if h < 6 or w < 4:
        return 0
    r0 = max(0, min(h - 2, int(round(y_lo * h))))
    r1 = max(r0 + 1, min(h, int(round(y_hi * h))))
    band = bin_crop[r0:r1, :]
    col_fill = np.mean(band, axis=0)
    active = col_fill >= 0.34
    # Bridge 1px gaps inside thick strokes
    if w >= 4:
        active = ndimage.binary_closing(active, structure=np.ones(2, dtype=bool))
    _, n = ndimage.label(active)
    return int(n)


def extract_glyph_features(
    bin_crop: np.ndarray,
    y0: int,
    y1: int,
    y_core_top: int,
    y_core_bot: int,
    x_height: float,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Compute 64-D HOG, 14-D topological vector, and readable raw stats dict."""
    ch, cw = bin_crop.shape
    xh = max(6.0, float(x_height))
    aspect = float(cw) / float(max(1, ch))
    rel_w = float(cw) / xh
    rel_asc = float(np.clip((y_core_top - y0) / xh, 0.0, 1.5))
    rel_dsc = float(np.clip((y1 - y_core_bot) / xh, 0.0, 1.5))

    gray32, crisp32 = normalize_glyph_32(bin_crop, GLYPH_SIZE)
    hog64 = compute_hog64(gray32)

    # Compute ink mask region fractions on crisp original crop (better than blurred)
    m = bin_crop.astype(np.float32)
    ink_density = float(np.mean(m)) if m.size else 0.0

    def qmean(y_a: float, y_b: float, x_a: float, x_b: float) -> float:
        r0 = max(0, min(ch - 1, int(round(y_a * ch))))
        r1 = max(r0 + 1, min(ch, int(round(y_b * ch))))
        c0 = max(0, min(cw - 1, int(round(x_a * cw))))
        c1 = max(c0 + 1, min(cw, int(round(x_b * cw))))
        return float(np.mean(m[r0:r1, c0:c1]))

    def cmax(y_a: float, y_b: float, x_a: float, x_b: float) -> float:
        r0 = max(0, min(ch - 1, int(round(y_a * ch))))
        r1 = max(r0 + 1, min(ch, int(round(y_b * ch))))
        c0 = max(0, min(cw - 1, int(round(x_a * cw))))
        c1 = max(c0 + 1, min(cw, int(round(x_b * cw))))
        return float(np.max(np.mean(m[r0:r1, c0:c1], axis=0)))

    def rmax(y_a: float, y_b: float, x_a: float, x_b: float) -> float:
        r0 = max(0, min(ch - 1, int(round(y_a * ch))))
        r1 = max(r0 + 1, min(ch, int(round(y_b * ch))))
        c0 = max(0, min(cw - 1, int(round(x_a * cw))))
        c1 = max(c0 + 1, min(cw, int(round(x_b * cw))))
        return float(np.max(np.mean(m[r0:r1, c0:c1], axis=1)))

    # 1. Enclosed holes
    n_holes, loop_y, holes = _analyze_holes(bin_crop)
    loops_b1_raw = float(min(3, n_holes))
    loops_b1 = loops_b1_raw / 2.0

    # Vertical/horizontal gradient balance from Sobel on gray32
    gx = np.abs(ndimage.sobel(gray32, axis=1, mode="constant"))
    gy = np.abs(ndimage.sobel(gray32, axis=0, mode="constant"))
    sum_g = float(np.sum(gx) + np.sum(gy)) + 1e-6
    vert_ratio = float(np.sum(gx) / sum_g)  # vertical strokes have horizontal gradient!
    horiz_ratio = float(np.sum(gy) / sum_g)

    # Quadrant densities
    ul = qmean(0.0, 0.52, 0.0, 0.52)
    ur = qmean(0.0, 0.52, 0.48, 1.0)
    ll = qmean(0.65, 1.0, 0.0, 0.44)
    lb = qmean(0.55, 1.0, 0.0, 0.46)
    rb = qmean(0.58, 1.0, 0.50, 1.0)
    mid_core = qmean(0.30, 0.70, 0.30, 0.70)
    right_stem_full = cmax(0.12, 0.94, 0.50, 1.0)
    left_stem_full = cmax(0.08, 0.92, 0.0, 0.50)
    top_bar = rmax(0.02, 0.42, 0.06, 0.94)
    upper_left_mid = qmean(0.18, 0.62, 0.0, 0.55)
    mid_row_bar = rmax(0.38, 0.66, 0.05, 0.95)
    n_legs = _count_vertical_legs(bin_crop, 0.54, 0.88)

    # 2. Loop-stem opener ('4'-shape / '4o' atomic ligature) detector:
    # Distinguish TRUE '4' opener (sharp left triangle/loop + vertical stem + optional top bridge into 'o')
    # from diagonal '\' minims (narrow/straight slope) and rounded word-final '9' hooks!
    ll_empty = float(np.clip(1.0 - ll / 0.22, 0.0, 1.0))
    stem_right = float(np.clip((right_stem_full - 0.34) / 0.40, 0.0, 1.0))
    rb_strong = float(np.clip((rb - 0.14) / 0.28, 0.0, 1.0))
    ul_bowl = float(np.clip((upper_left_mid - 0.16) / 0.26, 0.0, 1.0))
    mid_cross = float(np.clip((mid_row_bar - 0.42) / 0.38, 0.0, 1.0))

    # Explicit '4o' atomic ligature detector:
    # Left half has vertical stem descending down (often below baseline, x in [0.16, 0.50]) + upper-left loop/bar;
    # Right half has a closed oval ring (hole cx >= 0.52) OR rounded closed/near-closed bowl!
    left_stem_x = cmax(0.10, 0.96, 0.14, 0.52)
    left_bot_stem = qmean(0.62, 1.0, 0.16, 0.50)
    ll_corner = qmean(0.65, 1.0, 0.0, 0.22)
    right_bowl_fill = qmean(0.18, 0.78, 0.56, 0.98)
    right_has_hole = any(h[1] >= 0.52 and 0.18 <= h[2] <= 0.72 for h in holes)
    left_has_hole = any(h[1] < 0.52 and h[2] <= 0.62 for h in holes)
    top_bridge = rmax(0.14, 0.56, 0.12, 0.92)
    asp_4o = float(np.clip(1.0 - abs(aspect - 1.55) / 0.62, 0.0, 1.0))
    four_o_score = float(np.clip(
        0.26 * float(np.clip((left_stem_x - 0.36) / 0.38, 0.0, 1.0))
        + 0.20 * float(np.clip((left_bot_stem - 0.18) / 0.30, 0.0, 1.0))
        + 0.18 * (1.0 if right_has_hole else 0.32 * float(np.clip((right_bowl_fill - 0.22) / 0.30, 0.0, 1.0)))
        + 0.14 * float(np.clip((top_bridge - 0.42) / 0.36, 0.0, 1.0))
        + 0.12 * float(np.clip(1.0 - ll_corner / 0.18, 0.0, 1.0))
        + 0.10 * asp_4o,
        0.0, 1.0
    ))
    if aspect < 1.12 or aspect > 2.25 or rel_w < 1.15 or rel_asc > 0.36:
        four_o_score *= 0.12
    if rel_w >= 1.18 and left_has_hole and right_has_hole and left_stem_x > 0.54 and rel_dsc >= 0.05 and 1.18 <= aspect <= 2.15:
        four_o_score = max(four_o_score, 0.92)
    elif rel_w >= 1.15 and right_has_hole and left_stem_x > 0.58 and left_bot_stem > 0.24 and ll_corner < 0.14 and 1.15 <= aspect <= 2.10:
        four_o_score = max(four_o_score, 0.84)
    elif rel_w >= 1.18 and (not right_has_hole) and n_holes == 1 and left_has_hole and right_bowl_fill > 0.34 and left_stem_x > 0.58 and rel_dsc >= 0.06 and 1.22 <= aspect <= 2.05:
        four_o_score = max(four_o_score, 0.72)

    # Check if this is a plain diagonal slash (reject as '4'!)
    diag_slash = (n_holes == 0 and mid_row_bar < 0.58 and aspect < 0.65 and ul > 0.15 and rb > 0.15 and qmean(0.0, 0.35, 0.58, 1.0) < 0.12 and ll < 0.12)

    # Standalone '4'-shape (narrow single-glyph loop-stem opener)
    aspect_4_ok = float(np.clip(1.0 - abs(aspect - 0.72) / 0.45, 0.0, 1.0))
    loop_4_bonus = 1.0 if (n_holes == 1 and holes and holes[0][2] < 0.54 and holes[0][1] < 0.60) else (0.35 if n_holes == 0 else 0.10)
    four_standalone = float(np.clip(
        0.24 * ll_empty
        + 0.22 * stem_right
        + 0.16 * rb_strong
        + 0.16 * ul_bowl
        + 0.12 * mid_cross
        + 0.10 * aspect_4_ok,
        0.0, 1.0
    ) * (0.55 + 0.45 * loop_4_bonus))
    if diag_slash or n_holes >= 2 or rel_asc > 0.42 or aspect < 0.46 or aspect > 1.15:
        four_standalone *= 0.22
    # Pure vertical bar / 2-leg arch should NOT look like '4'
    if n_legs >= 2 and aspect < 0.90:
        four_standalone *= 0.35

    # Combined four_shape_score captures BOTH intact '4o' atomic opener AND standalone '4'!
    four_shape_score = float(max(four_o_score, four_standalone))

    # 3. Closed oval ring ('o'-shape) detector
    if n_holes == 1:
        h_area, h_cx, h_cy, h_frac = holes[0]
        centered = float(np.clip(1.0 - 2.2 * math.hypot(h_cx - 0.50, h_cy - 0.50), 0.0, 1.0))
        fill_ok = float(np.clip(h_frac / 0.20, 0.0, 1.0))
        asp_o = float(np.clip(1.0 - abs(aspect - 0.96) / 0.62, 0.0, 1.0))
        no_tail = float(np.clip(1.0 - max(0.0, rel_dsc - 0.10) / 0.32, 0.0, 1.0))
        no_asc = float(np.clip(1.0 - max(0.0, rel_asc - 0.15) / 0.30, 0.0, 1.0))
        oval_o_score = float(np.clip(0.32 * centered + 0.26 * fill_ok + 0.22 * asp_o + 0.10 * no_tail + 0.10 * no_asc, 0.0, 1.0))
        if ll < 0.08 and rb > 0.28 and rel_dsc > 0.12:
            oval_o_score *= 0.40
    else:
        oval_o_score = 0.0

    # 4. Atomic crossbar bench detector (top crossbar joining two arches/legs; EXCLUDE '4o' ligatures!)
    bot_mid = qmean(0.55, 0.95, 0.30, 0.70)
    top_band = qmean(0.04, 0.42, 0.06, 0.94)
    left_bot = qmean(0.45, 0.98, 0.0, 0.36)
    right_bot = qmean(0.45, 0.98, 0.64, 1.0)
    asp_b = float(np.clip((aspect - 0.95) / 0.65, 0.0, 1.0))
    bar_ok = float(np.clip((top_bar - 0.42) / 0.34, 0.0, 1.0))
    legs_ok = float(np.clip(min(left_bot, right_bot) / 0.22, 0.0, 1.0))
    arch_open = float(np.clip((top_band - bot_mid + 0.18) / 0.36, 0.0, 1.0))
    not_tall = float(np.clip(1.0 - max(0.0, rel_asc - 0.32) / 0.35, 0.0, 1.0))
    bench_crossbar_score = float(np.clip(
        0.28 * asp_b + 0.28 * bar_ok + 0.22 * legs_ok + 0.12 * arch_open + 0.10 * not_tall,
        0.0, 1.0
    ))
    if n_legs >= 2 and aspect >= 1.15 and top_bar >= 0.48 and rel_asc < 0.36:
        bench_crossbar_score = max(bench_crossbar_score, 0.78)
    # Suppress '4o' opener ligature (has right closed oval + left descender stem) and giant fused runs
    if four_o_score >= 0.56 or rel_w < 1.02 or rel_w > 2.05 or n_holes >= 2:
        bench_crossbar_score *= 0.25

    # 5. Overhead plume detector (ribbon/arch/crossbar extending above core top)
    if rel_asc >= 0.14 and ch >= 12:
        asc_rows = max(2, min(ch - 2, int(round((y_core_top - y0))))) if y_core_top > y0 else max(2, int(round(0.24 * ch)))
        asc_span = np.any(bin_crop[:asc_rows, :], axis=0)
        xs_asc = np.where(asc_span)[0]
        span_frac = float((xs_asc[-1] - xs_asc[0] + 1) / float(max(1, cw))) if xs_asc.size >= 2 else 0.0
        asc_fill = float(np.mean(m[:asc_rows, :]))
        plume_overhead_score = float(np.clip(
            0.42 * min(1.0, rel_asc / 0.36)
            + 0.38 * span_frac
            + 0.20 * min(1.0, asc_fill / 0.25),
            0.0, 1.0
        ))
        if aspect < 0.75:
            plume_overhead_score *= 0.45
    else:
        plume_overhead_score = 0.0

    # 6. Tall 1-leg gallows ascender detector
    is_tall = float(np.clip((rel_asc - 0.20) / 0.28, 0.0, 1.0))
    if is_tall > 0.15:
        narrow = float(np.clip((0.92 - aspect) / 0.48, 0.0, 1.0))
        single_leg = 1.0 if n_legs <= 1 else 0.25
        gallows_1leg_score = float(np.clip(is_tall * (0.45 * narrow + 0.35 * vert_ratio + 0.20 * single_leg), 0.0, 1.0))
        if n_holes >= 2:
            gallows_1leg_score *= 0.40
    else:
        gallows_1leg_score = 0.0

    # 7. Tall 2-leg gallows detector
    if is_tall > 0.15:
        wide_g = float(np.clip((aspect - 0.52) / 0.48, 0.0, 1.0))
        two_legs = 1.0 if n_legs >= 2 else (0.45 if (left_stem_full > 0.48 and right_stem_full > 0.48) else 0.0)
        gallows_2leg_score = float(np.clip(is_tall * (0.50 * two_legs + 0.30 * wide_g + 0.20 * vert_ratio), 0.0, 1.0))
    else:
        gallows_2leg_score = 0.0

    # 8. Stacked double-loop figure-8 detector
    if n_holes >= 2:
        dy = holes[-1][2] - holes[0][2]
        dx = abs(holes[-1][1] - holes[0][1])
        stacked = float(np.clip(dy / 0.34, 0.0, 1.0)) * float(np.clip(1.0 - dx / 0.48, 0.0, 1.0))
        compact = float(np.clip(1.0 - abs(aspect - 0.72) / 0.58, 0.0, 1.0))
        double_loop_8_score = float(np.clip(0.58 * stacked + 0.24 * compact + 0.18 * min(1.0, (rel_asc + 0.15) / 0.45), 0.0, 1.0))
        if dy > 0.22 and aspect < 1.15:
            double_loop_8_score = max(double_loop_8_score, 0.80)
    else:
        double_loop_8_score = 0.0

    # 9. Upper-loop + right descender ('9'-shape) detector
    if n_holes >= 1 and n_holes <= 2:
        top_h = holes[0]
        upper_loop = float(np.clip((0.52 - top_h[2]) / 0.28, 0.0, 1.0))
        right_vs_left = float(np.clip((rb - lb + 0.12) / 0.34, 0.0, 1.0))
        dsc_ok = float(np.clip((rel_dsc + 0.04) / 0.28, 0.0, 1.0))
        hook_9_score = float(np.clip(0.36 * upper_loop + 0.30 * right_vs_left + 0.20 * dsc_ok + 0.14 * ll_empty, 0.0, 1.0))
        # Differentiate '9' (curved rounded top loop) vs '4' (sharper left angle & tall mid crossbar)
        if n_holes == 1 and top_h[2] < 0.45 and top_h[1] > 0.34 and rel_dsc >= 0.08 and rb > lb + 0.10:
            hook_9_score = max(hook_9_score, 0.76)
        if n_holes >= 2 and holes[-1][2] - holes[0][2] > 0.25:
            hook_9_score *= 0.35
    else:
        hook_9_score = 0.0

    # 10. Narrow vertical minim detector
    narrow_m = float(np.clip((0.62 - aspect) / 0.36, 0.0, 1.0))
    no_hole_m = 1.0 if n_holes == 0 else 0.0
    not_gallows_m = float(np.clip(1.0 - max(0.0, rel_asc - 0.18) / 0.25, 0.0, 1.0))
    minim_vert_score = float(np.clip(no_hole_m * not_gallows_m * (0.48 * narrow_m + 0.36 * vert_ratio + 0.16 * (1.0 - horiz_ratio)), 0.0, 1.0))

    # 11. Arched / open-curve detector (distinguishes 'c'-open-right, 'r'/'s' arches)
    left_mid = qmean(0.20, 0.80, 0.0, 0.42)
    right_mid = qmean(0.25, 0.75, 0.58, 1.0)
    open_right = float(np.clip((left_mid - right_mid + 0.10) / 0.35, 0.0, 1.0))
    open_left = float(np.clip((right_mid - left_mid + 0.10) / 0.35, 0.0, 1.0))
    right_arch_score = float(np.clip(
        (1.0 if n_holes == 0 else 0.25)
        * (0.45 * max(open_right, open_left) + 0.30 * (1.0 - mid_core) + 0.25 * float(np.clip(1.0 - abs(aspect - 0.82) / 0.55, 0.0, 1.0))),
        0.0, 1.0
    ))

    topo = np.array([
        loops_b1,
        loop_y,
        four_shape_score,
        oval_o_score,
        bench_crossbar_score,
        plume_overhead_score,
        gallows_1leg_score,
        gallows_2leg_score,
        double_loop_8_score,
        hook_9_score,
        minim_vert_score,
        right_arch_score,
        rel_asc,
        rel_dsc,
    ], dtype=np.float32)

    stats = {
        "loops_b1": float(loops_b1_raw),
        "loop_y_centroid": float(loop_y),
        "four_shape_score": float(four_shape_score),
        "oval_o_score": float(oval_o_score),
        "bench_crossbar_score": float(bench_crossbar_score),
        "plume_overhead_score": float(plume_overhead_score),
        "gallows_1leg_score": float(gallows_1leg_score),
        "gallows_2leg_score": float(gallows_2leg_score),
        "double_loop_8_score": float(double_loop_8_score),
        "hook_9_score": float(hook_9_score),
        "minim_vert_score": float(minim_vert_score),
        "right_arch_score": float(right_arch_score),
        "rel_ascender": float(rel_asc),
        "rel_descender": float(rel_dsc),
        "aspect_ratio": float(aspect),
        "rel_width": float(rel_w),
        "ink_density": float(ink_density),
        "four_o_score": float(four_o_score),
        "four_standalone": float(four_standalone),
        "open_right": float(open_right),
        "open_left": float(open_left),
        "n_legs": float(n_legs),
    }
    # Break-robust clustering vector: 64-D HOG + 8x8 soft density (64-D) + stable geometric stats!
    # Excludes fragile discrete loops_b1 from Voronoi splitting so a 1px parchment break
    # never splits identical '9', '8', 'o', or '4o' glyphs into duplicate symbols!
    gray32, _ = normalize_glyph_32(bin_crop, GLYPH_SIZE)
    dens8 = gray32.reshape(8, 4, 8, 4).mean(axis=(1, 3)).ravel().astype(np.float32)
    dn = float(np.linalg.norm(dens8))
    if dn > 1e-6:
        dens8 = dens8 / dn
    stats["dens8"] = dens8
    return hog64, topo, stats


def make_combined_vector(hog64: np.ndarray, topo14: np.ndarray, stats: Optional[Dict[str, Any]] = None, topo_weight: float = TOPO_WEIGHT) -> np.ndarray:
    # Zero out fragile binary loops_b1/loop_y during clustering so 1px ink breaks
    # never bifurcate identical '9', '8', 'o', or '4o' glyphs!
    t = topo14.copy()
    t[0] *= 0.15  # loops_b1
    t[1] *= 0.25  # loop_y_centroid
    parts = [hog64]
    if stats is not None and "dens8" in stats:
        parts.append(stats["dens8"] * 0.65)
    parts.append(t * topo_weight)
    return np.concatenate(parts).astype(np.float32)


# ---------------------------------------------------------------------------
# Connected-Component Grouping & Multi-Word Gap Splitting
# ---------------------------------------------------------------------------

def extract_word_ccs(
    ink: np.ndarray,
    y_core_top: int,
    y_core_bot: int,
    x_height: float,
    strict_core_filter: bool = True,
) -> List[Tuple[int, int, int, int, np.ndarray]]:
    """Return ordered list of (x0, x1, y0, y1, bool_mask) glyphs/runs inside a word crop.

    Merges vertically broken fragments (dots/crossbars/plumes above stems) and drops
    stray ascender/descender tips bleeding from neighboring lines.
    """
    h, w = ink.shape
    if h < 4 or w < 3 or int(np.sum(ink)) < 6:
        return []

    lab, n = ndimage.label(ink, structure=np.ones((3, 3), dtype=bool))
    if n == 0:
        return []
    objs = ndimage.find_objects(lab)
    areas = np.bincount(lab.ravel())

    xh = max(6.0, float(x_height))
    min_area = max(5, int(round(0.022 * xh * xh)))
    pad_y = max(2, int(round(0.22 * xh)))
    cy0 = max(0, y_core_top - pad_y)
    cy1 = min(h, y_core_bot + pad_y)

    ccs: List[List[Any]] = []
    for idx in range(1, n + 1):
        a = int(areas[idx])
        if a < min_area:
            continue
        sl = objs[idx - 1]
        if sl is None:
            continue
        sy0, sy1 = sl[0].start, sl[0].stop
        sx0, sx1 = sl[1].start, sl[1].stop
        if sy1 - sy0 < 3 or sx1 - sx0 < 2:
            continue
        if strict_core_filter:
            # Drop stray vertical ascender/descender bleed tips touching crop top/bottom edges
            cc_h = sy1 - sy0
            cc_w = sx1 - sx0
            touches_edge = (sy0 <= 1) or (sy1 >= h - 1)
            if touches_edge and cc_h <= 0.44 * xh and cc_w <= 0.36 * xh:
                continue
            ov_t = max(sy0, cy0)
            ov_b = min(sy1, cy1)
            if ov_b <= ov_t:
                continue
            sub = (lab[sy0:sy1, sx0:sx1] == idx)
            core_px = int(np.sum(sub[max(0, ov_t - sy0):max(0, ov_b - sy0), :]))
            if core_px < max(3, int(round(0.28 * a))):
                continue
        ccs.append([sx0, sx1, sy0, sy1, [idx]])

    if not ccs:
        return []

    ccs.sort(key=lambda c: (c[0], c[2]))

    # Merge vertically aligned / broken pieces (crossbar/plume over arches, split stems)
    merged: List[List[Any]] = [ccs[0]]
    for cur in ccs[1:]:
        did_merge = False
        for prev in reversed(merged[-2:]):
            ov_x = min(prev[1], cur[1]) - max(prev[0], cur[0])
            min_w = max(1, min(prev[1] - prev[0], cur[1] - cur[0]))
            # Vertical gap between bboxes
            gap_y = max(0, max(prev[2] - cur[3], cur[2] - prev[3]))
            small_piece = (cur[3] - cur[2] <= 0.42 * xh) or (prev[3] - prev[2] <= 0.42 * xh)
            if (ov_x >= 0.45 * min_w and gap_y <= max(3, int(round(0.32 * xh)))) or (
                small_piece and ov_x >= 0.28 * min_w and gap_y <= max(2, int(round(0.22 * xh)))
            ):
                prev[0] = min(prev[0], cur[0])
                prev[1] = max(prev[1], cur[1])
                prev[2] = min(prev[2], cur[2])
                prev[3] = max(prev[3], cur[3])
                prev[4].extend(cur[4])
                did_merge = True
                break
        if not did_merge:
            merged.append(cur)

    # Re-sort after merge
    merged.sort(key=lambda c: (c[0], c[2]))

    # Merge tightly touching ribbon/bench halves? NO — keep CCs clean;
    # only absorb tiny stray specks directly overlapping a glyph.
    out: List[Tuple[int, int, int, int, np.ndarray]] = []
    for x0, x1, y0, y1, ids in merged:
        sub = np.isin(lab[y0:y1, x0:x1], ids)
        if int(np.sum(sub)) < min_area or (y1 - y0) < max(5, int(round(0.26 * xh))):
            continue
        out.append((x0, x1, y0, y1, sub))
    return out


def split_fused_word_crops(
    ink: np.ndarray,
    x_height: float,
    min_box_width_mult: float = 3.0,
) -> List[Tuple[int, int]]:
    """Detect wide blank inter-word gaps inside fused multi-word boxes.

    Returns list of (x0, x1) column slices inside `ink`.
    """
    h, w = ink.shape
    xh = max(6.0, float(x_height))
    if w < min_box_width_mult * xh:
        return [(0, w)]

    col_sum = np.sum(ink, axis=0)
    is_gap = col_sum <= 1
    gap_thresh = max(7, int(round(0.46 * xh)))
    min_side_w = max(8, int(round(0.65 * xh)))

    cuts = [0]
    run_start: Optional[int] = None
    for x in range(w):
        if is_gap[x]:
            if run_start is None:
                run_start = x
        else:
            if run_start is not None:
                run_len = x - run_start
                if run_len >= gap_thresh:
                    mid = (run_start + x) // 2
                    if mid - cuts[-1] >= min_side_w and w - mid >= min_side_w:
                        cuts.append(mid)
                run_start = None
    cuts.append(w)

    spans = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        if np.any(ink[:, a:b]):
            xs = np.where(np.any(ink[:, a:b], axis=0))[0]
            spans.append((a + int(xs[0]), a + int(xs[-1]) + 1))
    return spans if spans else [(0, w)]


# ---------------------------------------------------------------------------
# Prototype Discovery (Deterministic k-means++ + Topological Preservation)
# ---------------------------------------------------------------------------

def _kmeans_pp_deterministic(X: np.ndarray, k: int, n_iter: int = 28, seed: int = 1337) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    N, D = X.shape
    k = min(k, N)
    centers = np.empty((k, D), dtype=np.float32)

    # First center: highest-norm / central-ish deterministic pick
    idx0 = int(np.argmin(np.sum((X - np.mean(X, axis=0, keepdims=True)) ** 2, axis=1)))
    centers[0] = X[idx0]
    dist_sq = np.sum((X - centers[0]) ** 2, axis=1)

    for c in range(1, k):
        probs = np.maximum(dist_sq, 0.0)
        s = float(np.sum(probs))
        if s <= 1e-12:
            nxt = int(rng.integers(0, N))
        else:
            # Deterministic weighted greedy farthest-percentile draw
            nxt = int(rng.choice(N, p=probs / s))
        centers[c] = X[nxt]
        d2_new = np.sum((X - centers[c]) ** 2, axis=1)
        dist_sq = np.minimum(dist_sq, d2_new)

    labels = np.zeros(N, dtype=np.int32)
    for _ in range(n_iter):
        # Fast squared Euclidean distance via dot product
        x_norm = np.sum(X * X, axis=1, keepdims=True)
        c_norm = np.sum(centers * centers, axis=1, keepdims=True).T
        d2 = x_norm + c_norm - 2.0 * (X @ centers.T)
        new_labels = np.argmin(d2, axis=1).astype(np.int32)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            mask = (labels == j)
            if np.any(mask):
                centers[j] = np.mean(X[mask], axis=0)
    return labels, centers


def _build_seed_centers(
    X: np.ndarray,
    stats_list: List[Dict[str, float]],
    target_k: int = 23,
) -> np.ndarray:
    """Seed prototypes covering every major topological archetype discovered in the scans.

    Purely internal mathematical scores — zero external labels!
    """
    N, D = X.shape
    seed_idxs: List[int] = []
    used = np.zeros(N, dtype=bool)

    def pick_archetype(score_fn, min_score: float = 0.50, max_n: int = 1, diversity_thr: float = 0.22):
        scored = []
        for i, st in enumerate(stats_list):
            if used[i]:
                continue
            sc = float(score_fn(st))
            if sc >= min_score:
                scored.append((sc, i))
        scored.sort(reverse=True)
        picked = 0
        for _, i in scored:
            if picked >= max_n:
                break
            if any(float(np.linalg.norm(X[i] - X[u])) < diversity_thr for u in seed_idxs):
                continue
            # Take centroid of top 12 nearest neighbors of this pure exemplar for stability
            seed_idxs.append(i)
            used[i] = True
            picked += 1

    # Explicit topological archetypes (keeps 4o-opener, standalone 4, o, c, a,
    # bench, plumed bench, 1-leg & 2-leg gallows, figure-8, hook-9, minims separated!)
    pick_archetype(lambda s: s["four_o_score"], 0.65, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["four_standalone"] * (1.0 - 0.7 * s["hook_9_score"]), 0.50, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["oval_o_score"], 0.65, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["bench_crossbar_score"] * (1.0 - 0.7 * s["plume_overhead_score"]) * (1.0 - 0.8 * s["four_o_score"]), 0.58, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["plume_overhead_score"] * s["bench_crossbar_score"], 0.28, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["gallows_2leg_score"], 0.55, max_n=2, diversity_thr=0.40)
    pick_archetype(lambda s: s["gallows_1leg_score"], 0.55, max_n=1, diversity_thr=0.40)
    pick_archetype(lambda s: s["double_loop_8_score"], 0.62, max_n=1, diversity_thr=0.40)
    pick_archetype(lambda s: s["hook_9_score"] * (1.0 - 0.35 * s["oval_o_score"]), 0.58, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["minim_vert_score"], 0.65, max_n=2, diversity_thr=0.36)
    pick_archetype(lambda s: s["right_arch_score"] * s["open_right"], 0.45, max_n=1, diversity_thr=0.36)
    pick_archetype(lambda s: s["right_arch_score"] * s["open_left"], 0.45, max_n=1, diversity_thr=0.36)

    # Convert exemplar indices to robust local centroids
    centers_list: List[np.ndarray] = []
    for idx in seed_idxs:
        dists = np.linalg.norm(X - X[idx], axis=1)
        nn = np.argsort(dists)[:min(24, N)]
        centers_list.append(np.mean(X[nn], axis=0))

    # Fill remaining slots up to target_k via farthest-point k-means++
    centers = np.stack(centers_list, axis=0) if centers_list else X[:1].copy()
    while centers.shape[0] < target_k:
        x_norm = np.sum(X * X, axis=1, keepdims=True)
        c_norm = np.sum(centers * centers, axis=1, keepdims=True).T
        d2 = np.min(x_norm + c_norm - 2.0 * (X @ centers.T), axis=1)
        # Pick 99th-percentile-like farthest dense point (avoid lone outlier ink blot!)
        cand_order = np.argsort(d2)[::-1]
        chosen = int(cand_order[min(5, len(cand_order) - 1)])
        dists = np.linalg.norm(X - X[chosen], axis=1)
        nn = np.argsort(dists)[:min(18, N)]
        centers = np.vstack([centers, np.mean(X[nn], axis=0, keepdims=True)])

    return centers[:target_k].astype(np.float32)


def _archetype_tag(topo_mean: Dict[str, float]) -> str:
    """Short purely geometric/topological descriptor tag (zero external alphabet names)."""
    if topo_mean["double_loop_8_score"] >= 0.45:
        return "double_loop"
    if topo_mean["gallows_2leg_score"] >= 0.40:
        return "gallows_2leg"
    if topo_mean["gallows_1leg_score"] >= 0.40:
        return "gallows_1leg"
    if topo_mean.get("four_o_score", 0.0) >= 0.50 and topo_mean.get("rel_width", 0.0) >= 1.15:
        return "loop_stem_opener"
    if topo_mean["hook_9_score"] >= 0.42 and topo_mean["hook_9_score"] >= topo_mean.get("four_standalone", 0.0) - 0.08:
        return "upper_loop_desc"
    if topo_mean.get("four_standalone", 0.0) >= 0.52 and topo_mean["oval_o_score"] < 0.40 and topo_mean["hook_9_score"] < 0.35:
        return "loop_stem_opener"
    if topo_mean["oval_o_score"] >= 0.46:
        return "closed_oval"
    if topo_mean["plume_overhead_score"] >= 0.32 and topo_mean["bench_crossbar_score"] >= 0.32:
        return "plumed_bench"
    if topo_mean["bench_crossbar_score"] >= 0.44 and topo_mean.get("rel_width", 0.0) >= 1.05:
        return "crossbar_bench"
    if topo_mean["minim_vert_score"] >= 0.48:
        return "vertical_minim"
    if topo_mean["loops_b1"] >= 0.70:
        return "looped_core"
    if topo_mean["rel_ascender"] >= 0.25:
        return "tall_stroke"
    if topo_mean["rel_descender"] >= 0.25:
        return "desc_stroke"
    if topo_mean["open_right"] >= 0.42 and topo_mean["right_arch_score"] >= 0.30:
        return "open_right_curve"
    if topo_mean["open_left"] >= 0.42 and topo_mean["right_arch_score"] >= 0.30:
        return "open_left_curve"
    return "arched_core"


def discover_prototypes(
    samples: List[Dict[str, Any]],
    target_k: int = 23,
    min_k: int = 18,
    max_k: int = 26,
) -> Dict[str, Any]:
    """Discover K whole-glyph & atomic-ligature prototypes deterministically."""
    X = np.stack([s["vec"] for s in samples], axis=0).astype(np.float32)
    hogs = np.stack([s["hog"] for s in samples], axis=0).astype(np.float32)
    topos = np.stack([s["topo"] for s in samples], axis=0).astype(np.float32)
    rel_ws = np.array([s["stats"]["rel_width"] for s in samples], dtype=np.float32)
    stats_list = [s["stats"] for s in samples]

    centers = _build_seed_centers(X, stats_list, target_k=target_k)
    K = centers.shape[0]
    labels = np.zeros(X.shape[0], dtype=np.int32)

    # Lloyd's iterations initialized with topology-preserving seeds
    for _ in range(28):
        x_norm = np.sum(X * X, axis=1, keepdims=True)
        c_norm = np.sum(centers * centers, axis=1, keepdims=True).T
        d2 = x_norm + c_norm - 2.0 * (X @ centers.T)
        new_labels = np.argmin(d2, axis=1).astype(np.int32)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(K):
            mask = (labels == j)
            if np.any(mask):
                centers[j] = np.mean(X[mask], axis=0)

    # Merge any empty / near-tiny / truly redundant duplicate clusters while NEVER
    # merging distinct protected topological archetypes!
    def cluster_topo_mean(mask: np.ndarray) -> Dict[str, float]:
        t = np.mean(topos[mask], axis=0)
        d = {name: float(t[i]) for i, name in enumerate(TOPO_NAMES)}
        d["loops_b1"] = float(np.mean([stats_list[idx]["loops_b1"] for idx in np.where(mask)[0]]))
        d["four_o_score"] = float(np.mean([stats_list[idx]["four_o_score"] for idx in np.where(mask)[0]]))
        d["four_standalone"] = float(np.mean([stats_list[idx]["four_standalone"] for idx in np.where(mask)[0]]))
        d["open_right"] = float(np.mean([stats_list[idx]["open_right"] for idx in np.where(mask)[0]]))
        d["open_left"] = float(np.mean([stats_list[idx]["open_left"] for idx in np.where(mask)[0]]))
        d["n_legs"] = float(np.mean([stats_list[idx]["n_legs"] for idx in np.where(mask)[0]]))
        d["rel_width"] = float(np.mean(rel_ws[mask]))
        return d

    active = [j for j in range(K) if int(np.sum(labels == j)) >= 30]
    # Reassign dropped tiny clusters
    if len(active) < K:
        act_c = centers[active]
        d2 = np.sum((X[:, None, :] - act_c[None, :, :]) ** 2, axis=2)
        labels = np.array([active[int(i)] for i in np.argmin(d2, axis=1)], dtype=np.int32)

    # Merge true visual HOG+density duplicates (e.g. hairline-open vs closed '9', '8', 'o',
    # thin vs thick '\') while keeping distinct structural families (4o vs ch-bench vs gallows vs 8 vs 9 vs o) apart!
    while len(active) > min_k:
        merged_pair = None
        best_sim = -1.0
        tmeans = {j: cluster_topo_mean(labels == j) for j in active}
        tags = {j: _archetype_tag(tmeans[j]) for j in active}
        for a_i in range(len(active)):
            ja = active[a_i]
            va = np.mean(X[labels == ja], axis=0)
            na = float(np.linalg.norm(va)) + 1e-6
            for b_i in range(a_i + 1, len(active)):
                jb = active[b_i]
                ta, tb = tags[ja], tags[jb]
                # Never merge genuinely different structural giants (4o vs bench vs gallows vs 8)
                hard_distinct = {"loop_stem_opener", "crossbar_bench", "plumed_bench", "gallows_2leg", "double_loop"}
                if ta in hard_distinct and tb in hard_distinct and ta != tb:
                    continue
                if abs(tmeans[ja]["rel_width"] - tmeans[jb]["rel_width"]) >= 0.42:
                    continue
                if abs(tmeans[ja]["rel_ascender"] - tmeans[jb]["rel_ascender"]) >= 0.28:
                    continue
                # Never merge '4o' ligature into single glyph
                if (tmeans[ja]["four_o_score"] >= 0.50) != (tmeans[jb]["four_o_score"] >= 0.50):
                    continue
                vb = np.mean(X[labels == jb], axis=0)
                nb = float(np.linalg.norm(vb)) + 1e-6
                sim = float(np.dot(va, vb) / (na * nb))
                thr = 0.905 if (ta == tb) else 0.935
                if sim >= thr and sim > best_sim:
                    best_sim = sim
                    merged_pair = (ja, jb)
        if merged_pair is None:
            break
        ja, jb = merged_pair
        labels[labels == jb] = ja
        centers[ja] = np.mean(X[labels == ja], axis=0)
        active.remove(jb)

    # Order clusters by frequency descending for clean G01..G{K}
    counts = [(int(np.sum(labels == j)), j) for j in active]
    counts.sort(reverse=True)
    active = [j for _, j in counts]

    # Build final prototype arrays
    dens_arr = np.stack([s["stats"]["dens8"] for s in samples], axis=0).astype(np.float32)
    mu_hog = []
    mu_dens = []
    mu_topo = []
    mu_w = []
    std_w = []
    topo_means = []
    init_counts = []
    for j in active:
        mask = (labels == j)
        mu_hog.append(np.mean(hogs[mask], axis=0))
        mu_dens.append(np.mean(dens_arr[mask], axis=0))
        mu_topo.append(np.mean(topos[mask], axis=0))
        ws = rel_ws[mask]
        mu_w.append(float(np.median(ws)))
        std_w.append(float(max(0.18, np.std(ws))))
        topo_means.append(cluster_topo_mean(mask))
        init_counts.append(int(np.sum(mask)))

    return {
        "K": len(active),
        "mu_hog": np.stack(mu_hog, axis=0).astype(np.float32),
        "mu_dens": np.stack(mu_dens, axis=0).astype(np.float32),
        "mu_topo": np.stack(mu_topo, axis=0).astype(np.float32),
        "mu_w": np.array(mu_w, dtype=np.float32),
        "std_w": np.array(std_w, dtype=np.float32),
        "topo_means": topo_means,
        "init_counts": init_counts,
        "archetypes": [_archetype_tag(tm) for tm in topo_means],
    }


def _js_divergence(p: np.ndarray, q: np.ndarray) -> float:
    ps = float(np.sum(p))
    qs = float(np.sum(q))
    if ps <= 0 or qs <= 0:
        return 1.0
    pp = (p / ps) + 1e-12
    qq = (q / qs) + 1e-12
    pp /= float(np.sum(pp))
    qq /= float(np.sum(qq))
    m = 0.5 * (pp + qq)
    kl_pm = float(np.sum(pp * np.log2(pp / m)))
    kl_qm = float(np.sum(qq * np.log2(qq / m)))
    return 0.5 * (kl_pm + kl_qm)


def collapse_visual_contextual_allographs(
    model: Dict[str, Any],
    bg_counts: np.ndarray,
    g_counts: np.ndarray,
    min_k: int = 18,
    target_k: int = 19,
) -> Dict[str, Any]:
    """Merge visually + distributionally redundant allographs from Pass-1 corpus stats.

    Purely internal criterion: cosine similarity of break-robust (HOG + dens8)
    centroids + Jensen-Shannon divergence of left/right bigram contexts.
    Never merges distinct structural families (4o-opener vs crossbar-bench vs
    2-leg gallows vs 1-leg gallows vs double-loop 8 vs oval o vs hook 9).
    """
    K = model["K"]
    active = list(range(K))
    mu_hog = model["mu_hog"].copy()
    mu_dens = model["mu_dens"].copy()
    mu_topo = model["mu_topo"].copy()
    mu_w = model["mu_w"].copy()
    std_w = model["std_w"].copy()
    tmeans = [dict(tm) for tm in model["topo_means"]]
    icounts = np.array([max(1.0, float(c)) for c in g_counts], dtype=np.float64)
    bg = bg_counts.astype(np.float64).copy()

    # Keep track of original member weights for weighted centroid merging
    protected_hard = {"loop_stem_opener", "crossbar_bench", "plumed_bench", "gallows_2leg", "double_loop"}

    def combined_vec(j: int) -> np.ndarray:
        return np.concatenate([mu_hog[j], mu_dens[j] * 0.72])

    merge_trace: List[Dict[str, Any]] = []
    while len(active) > min_k:
        best_pair = None
        best_score = -1.0
        best_info = {}
        tags = {j: _archetype_tag(tmeans[j]) for j in active}

        for a_i in range(len(active)):
            ja = active[a_i]
            va = combined_vec(ja)
            na = float(np.linalg.norm(va)) + 1e-6
            for b_i in range(a_i + 1, len(active)):
                jb = active[b_i]
                ta, tb = tags[ja], tags[jb]
                if ta in protected_hard and tb in protected_hard and ta != tb:
                    continue
                if (tmeans[ja].get("four_o_score", 0.0) >= 0.48) != (tmeans[jb].get("four_o_score", 0.0) >= 0.48):
                    continue
                if (tmeans[ja].get("bench_crossbar_score", 0.0) >= 0.52) != (tmeans[jb].get("bench_crossbar_score", 0.0) >= 0.52):
                    continue
                if (tmeans[ja].get("gallows_2leg_score", 0.0) >= 0.40) != (tmeans[jb].get("gallows_2leg_score", 0.0) >= 0.40):
                    continue
                if (tmeans[ja].get("gallows_1leg_score", 0.0) >= 0.42) != (tmeans[jb].get("gallows_1leg_score", 0.0) >= 0.42):
                    continue
                if abs(float(mu_w[ja]) - float(mu_w[jb])) >= 0.42:
                    continue

                vb = combined_vec(jb)
                nb = float(np.linalg.norm(vb)) + 1e-6
                vis_sim = float(np.dot(va, vb) / (na * nb))

                # Contextual bigram JS divergence (left + right neighbor distributions)
                js_r = _js_divergence(bg[ja, active], bg[jb, active])
                js_l = _js_divergence(bg[active, ja], bg[active, jb])
                ctx_js = 0.5 * (js_r + js_l)

                # Merge gate: either strong visual duplicate OR good visual + interchangeable context
                can_merge = (vis_sim >= 0.915) or (vis_sim >= 0.80 and ctx_js <= 0.16)
                if len(active) > target_k and vis_sim >= 0.74 and ctx_js <= 0.22:
                    can_merge = True
                if not can_merge:
                    continue

                score = vis_sim - 0.85 * ctx_js
                if score > best_score:
                    best_score = score
                    best_pair = (ja, jb)
                    best_info = {"vis_sim": round(vis_sim, 4), "ctx_js": round(ctx_js, 4), "ta": ta, "tb": tb}

        if best_pair is None:
            break
        ja, jb = best_pair
        wa, wb = icounts[ja], icounts[jb]
        wt = wa + wb
        # Keep higher-count index as survivor
        if wb > wa:
            ja, jb = jb, ja
            wa, wb = wb, wa
        mu_hog[ja] = (wa * mu_hog[ja] + wb * mu_hog[jb]) / wt
        mu_dens[ja] = (wa * mu_dens[ja] + wb * mu_dens[jb]) / wt
        mu_topo[ja] = (wa * mu_topo[ja] + wb * mu_topo[jb]) / wt
        mu_w[ja] = (wa * mu_w[ja] + wb * mu_w[jb]) / wt
        std_w[ja] = float(max(0.18, np.sqrt((wa * std_w[ja] ** 2 + wb * std_w[jb] ** 2) / wt)))
        for k in tmeans[ja]:
            tmeans[ja][k] = float((wa * tmeans[ja][k] + wb * tmeans[jb].get(k, 0.0)) / wt)
        icounts[ja] = wt
        bg[ja, :] += bg[jb, :]
        bg[:, ja] += bg[:, jb]
        bg[jb, :] = 0.0
        bg[:, jb] = 0.0
        active.remove(jb)
        merge_trace.append({"keep": int(ja), "drop": int(jb), **best_info})

    # Re-sort active clusters by total corpus count descending
    active.sort(key=lambda j: -icounts[j])
    new_model = {
        "K": len(active),
        "mu_hog": mu_hog[active].astype(np.float32),
        "mu_dens": mu_dens[active].astype(np.float32),
        "mu_topo": mu_topo[active].astype(np.float32),
        "mu_w": mu_w[active].astype(np.float32),
        "std_w": std_w[active].astype(np.float32),
        "topo_means": [tmeans[j] for j in active],
        "init_counts": [int(icounts[j]) for j in active],
        "archetypes": [_archetype_tag(tmeans[j]) for j in active],
        "merge_trace": merge_trace,
    }
    return new_model

# ---------------------------------------------------------------------------
# 1D Viterbi Dynamic-Programming Word Decoder
# ---------------------------------------------------------------------------

def _candidate_cut_points(
    sub_mask: np.ndarray,
    x_height: float,
    max_cuts: int = 18,
) -> List[int]:
    """Find candidate stroke-pinch cut points inside a connected component."""
    ch, cw = sub_mask.shape
    xh = max(6.0, float(x_height))
    if cw <= max(7, int(round(0.95 * xh))):
        return [0, cw]

    col_sum = np.sum(sub_mask, axis=0).astype(np.float32)
    smooth = ndimage.gaussian_filter1d(col_sum, sigma=max(0.6, 0.05 * xh))
    min_step = max(4, int(round(0.28 * xh)))

    # Local minima in smoothed column projection (including flat pinch troughs)
    raw_mins: List[Tuple[float, int]] = []
    edge_pad = max(4, int(round(0.24 * xh)))
    for x in range(edge_pad, cw - edge_pad):
        left_win = smooth[max(0, x - 3):x]
        right_win = smooth[x + 1:min(cw, x + 4)]
        if left_win.size == 0 or right_win.size == 0:
            continue
        v = float(smooth[x])
        if v <= float(np.min(left_win)) + 0.05 and v <= float(np.min(right_win)) + 0.05:
            # Measure local peak contrast so true pinches rank highest
            lp = float(np.max(smooth[max(0, x - int(round(0.55 * xh))):x]))
            rp = float(np.max(smooth[x + 1:min(cw, x + 1 + int(round(0.55 * xh)))]))
            local_peak = max(1.0, min(lp, rp))
            ratio = v / local_peak
            if ratio <= 0.80:
                raw_mins.append((ratio, x))

    # Also add fallback evenly-spaced weak valleys only for very wide touching runs (> 2.2 * xh)
    if cw > 2.2 * xh:
        step = max(min_step, int(round(0.65 * xh)))
        for x in range(edge_pad, cw - edge_pad, step):
            # snap to minimum within +-3px
            lo = max(edge_pad, x - 3)
            hi = min(cw - edge_pad, x + 4)
            bx = lo + int(np.argmin(col_sum[lo:hi]))
            raw_mins.append((0.88, bx))

    # Deduplicate keeping deepest pinches spaced >= min_step
    raw_mins.sort(key=lambda t: t[0])
    chosen: List[int] = []
    for _, x in raw_mins:
        if len(chosen) >= max_cuts:
            break
        if all(abs(x - cx) >= min_step for cx in chosen):
            chosen.append(x)

    chosen.sort()
    return [0] + chosen + [cw]


def _segment_topk_scores(
    sub_mask: np.ndarray,
    y0: int,
    y_core_top: int,
    y_core_bot: int,
    x_height: float,
    model: Dict[str, Any],
    top_m: int = 4,
) -> Tuple[List[Tuple[int, float]], float, Dict[str, float]]:
    """Score a candidate segment crop against all K prototypes, returning top-m (idx, emission_score)."""
    # Trim empty top/bottom rows inside this horizontal slice
    row_any = np.any(sub_mask, axis=1)
    if not np.any(row_any):
        return [], 0.0, {}
    ys = np.where(row_any)[0]
    ry0, ry1 = int(ys[0]), int(ys[-1]) + 1
    trimmed = sub_mask[ry0:ry1, :]
    col_any = np.any(trimmed, axis=0)
    if not np.any(col_any):
        return [], 0.0, {}
    xs = np.where(col_any)[0]
    trimmed = trimmed[:, int(xs[0]):int(xs[-1]) + 1]

    th, tw = trimmed.shape
    if th < 4 or tw < 2 or int(np.sum(trimmed)) < 4:
        return [], 0.0, {}

    hog, topo, stats = extract_glyph_features(
        trimmed, y0 + ry0, y0 + ry1, y_core_top, y_core_bot, x_height
    )
    mu_hog = model["mu_hog"]
    mu_topo = model["mu_topo"]
    mu_w = model["mu_w"]
    std_w = model["std_w"]

    d_hog = np.sum((mu_hog - hog[None, :]) ** 2, axis=1)
    d_topo = np.sum((mu_topo - topo[None, :]) ** 2, axis=1)
    rel_w = float(stats["rel_width"])
    z_w = (rel_w - mu_w) / std_w
    d_w = z_w * z_w

    # Combine 64-D HOG + 64-D 8x8 density + break-robust topology!
    # Also tighten width prior slightly so narrow '9' never steals wide '4o' or vice versa!
    mu_dens = model.get("mu_dens")
    if mu_dens is not None and "dens8" in stats:
        d_dens = np.sum((mu_dens - stats["dens8"][None, :]) ** 2, axis=1)
    else:
        d_dens = 0.0

    topo_w_vec = np.ones(len(TOPO_NAMES), dtype=np.float32)
    topo_w_vec[0] = 0.12  # loops_b1 (fragile under 1px scan breaks)
    topo_w_vec[1] = 0.25  # loop_y_centroid
    topo_w_vec[2] = 1.15  # four_shape_score
    topo_w_vec[3] = 0.95  # oval_o_score
    topo_w_vec[4] = 1.25  # bench_crossbar_score
    topo_w_vec[8] = 0.95  # double_loop_8_score
    topo_w_vec[9] = 0.95  # hook_9_score
    d_topo = np.sum(((mu_topo - topo[None, :]) ** 2) * topo_w_vec[None, :], axis=1)

    energy = 0.95 * d_hog + 0.55 * d_dens + (TOPO_WEIGHT ** 2) * 1.10 * d_topo + 0.20 * d_w

    # Bonus for keeping intact high-confidence atomic shapes (4o-opener, 4-stem,
    # crossbar bench, stacked 8, oval o, hook 9, tall gallows) as whole segments!
    atom_bonus = (
        0.46 * (stats["four_o_score"] if stats["four_o_score"] >= 0.48 else 0.0)
        + 0.16 * (stats["four_standalone"] if stats["four_standalone"] >= 0.54 else 0.0)
        + 0.24 * (stats["bench_crossbar_score"] if stats["bench_crossbar_score"] >= 0.54 else 0.0)
        + 0.16 * (stats["double_loop_8_score"] if stats["double_loop_8_score"] >= 0.54 else 0.0)
        + 0.12 * (stats["oval_o_score"] if stats["oval_o_score"] >= 0.58 else 0.0)
        + 0.12 * (stats["hook_9_score"] if stats["hook_9_score"] >= 0.54 else 0.0)
        + 0.14 * (stats["gallows_2leg_score"] if stats["gallows_2leg_score"] >= 0.54 else 0.0)
        + 0.10 * (stats["gallows_1leg_score"] if stats["gallows_1leg_score"] >= 0.54 else 0.0)
    )
    scores = -energy + atom_bonus

    # Anchor genuine 4o ligatures to the loop-stem opener prototype (prevents slicing into 9+o)
    if stats.get("four_o_score", 0.0) >= 0.48:
        opener_idxs = [idx for idx, arch in enumerate(model.get("archetypes", [])) if arch == "loop_stem_opener"]
        if opener_idxs:
            best_oi = max(opener_idxs, key=lambda idx: float(scores[idx]))
            scores[best_oi] += 0.44 * float(stats["four_o_score"])

    order = np.argsort(scores)[::-1][:top_m]
    return [(int(idx), float(scores[idx])) for idx in order], float(energy[order[0]]), stats


def viterbi_decode_cc(
    cc_mask: np.ndarray,
    x0: int,
    y0: int,
    y_core_top: int,
    y_core_bot: int,
    x_height: float,
    model: Dict[str, Any],
    bigram_logp: Optional[np.ndarray] = None,
    prev_state: Optional[int] = None,
    record_cuts: bool = False,
    return_topk: bool = False,
) -> Tuple[List[int], List[float], List[int], List[List[Tuple[int, float]]]]:
    """Decode one connected component via 1D Viterbi DP over candidate stroke-pinch cuts.

    Returns (list_of_cluster_indices, list_of_scores, list_of_internal_cut_xs_in_word_coords, per_glyph_topk).
    """
    ch, cw = cc_mask.shape
    xh = max(6.0, float(x_height))

    # Fast path for single narrow/compact glyph that shouldn't be split
    if cw <= max(10, int(round(1.08 * xh))):
        topk, _, _ = _segment_topk_scores(cc_mask, y0, y_core_top, y_core_bot, xh, model, top_m=(6 if return_topk else 4))
        if not topk:
            return [], [], [], []
        if bigram_logp is not None and prev_state is not None:
            best_g, best_s = max(topk, key=lambda t: t[1] + 0.035 * float(bigram_logp[prev_state, t[0]]))
            best_s = best_s + 0.035 * float(bigram_logp[prev_state, best_g])
        else:
            best_g, best_s = topk[0]
        tk_out = [[(int(g), round(float(s), 4)) for g, s in topk]] if return_topk else []
        return [best_g], [best_s], [], tk_out

    cuts = _candidate_cut_points(cc_mask, xh)
    m = len(cuts) - 1
    if m == 1:
        topk, _, _ = _segment_topk_scores(cc_mask, y0, y_core_top, y_core_bot, xh, model, top_m=4)
        if not topk:
            return [], [], [], []
        best_g, best_s = topk[0]
        tk_out = [[(int(g), round(float(s), 4)) for g, s in topk]] if return_topk else []
        return [best_g], [best_s], [], tk_out

    col_sum = np.sum(cc_mask, axis=0).astype(np.float32)
    nz_cols = col_sum[col_sum > 0]
    med_col = float(np.median(nz_cols)) if nz_cols.size else 4.0
    stroke_ref = max(2.0, min(med_col, 0.24 * xh))

    max_seg_w = max(16, int(round(2.05 * xh)))
    min_seg_w = max(4, int(round(0.26 * xh)))

    score_ref = 0.34
    cut_overhead = 0.058
    w_bg = 0.095 if bigram_logp is not None else 0.0

    # dp[j] maps cluster_idx -> (best_total_score, backptr_i, backptr_prev_g, edge_score)
    dp: List[Dict[int, Tuple[float, int, int, float]]] = [{} for _ in range(m + 1)]
    seg_topk_cache: Dict[Tuple[int, int], List[Tuple[int, float]]] = {}
    init_g = -1 if prev_state is None else int(prev_state)
    dp[0][init_g] = (0.0, -1, -1, 0.0)

    for j in range(1, m + 1):
        xj = cuts[j]
        if j < m:
            local_ink = float(np.min(col_sum[max(0, xj - 1):min(cw, xj + 2)]))
            cut_ink_pen = cut_overhead + 0.095 * (local_ink / stroke_ref) ** 1.35
        else:
            cut_ink_pen = 0.0

        for i in range(j - 1, -1, -1):
            if not dp[i]:
                continue
            xi = cuts[i]
            seg_w = xj - xi
            if seg_w > max_seg_w and j - i > 1:
                break
            if seg_w < min_seg_w and not (i == 0 and j == m):
                continue

            sub = cc_mask[:, xi:xj]
            topk, _, stats = _segment_topk_scores(sub, y0, y_core_top, y_core_bot, xh, model, top_m=(6 if return_topk else 4))
            if not topk:
                continue
            if return_topk:
                seg_topk_cache[(i, j)] = [(int(g), round(float(s), 4)) for g, s in topk]

            over_w_pen = 0.0
            rel_w = float(seg_w) / xh
            if rel_w > 1.48:
                over_w_pen = 0.45 * (rel_w - 1.48) ** 2
                if (stats.get("four_o_score", 0.0) >= 0.54 or stats.get("bench_crossbar_score", 0.0) >= 0.54) and rel_w <= 2.05:
                    over_w_pen *= 0.12

            for g, emit in topk:
                base_edge = (score_ref + emit) * rel_w - cut_ink_pen - over_w_pen
                for pg, (pscore, _, _, _) in dp[i].items():
                    bg_term = 0.0
                    if bigram_logp is not None and pg >= 0:
                        bg_term = w_bg * float(bigram_logp[pg, g])
                    cand = pscore + base_edge + bg_term
                    cur = dp[j].get(g)
                    if cur is None or cand > cur[0]:
                        dp[j][g] = (cand, i, pg, emit)

    if not dp[m]:
        topk, _, _ = _segment_topk_scores(cc_mask, y0, y_core_top, y_core_bot, xh, model, top_m=4)
        if not topk:
            return [], [], [], []
        tk_out = [[(int(g), round(float(s), 4)) for g, s in topk]] if return_topk else []
        return [topk[0][0]], [topk[0][1]], [], tk_out

    best_end_g = max(dp[m].keys(), key=lambda g: dp[m][g][0])
    gids: List[int] = []
    scores: List[float] = []
    internal_cuts: List[int] = []
    tk_list: List[List[Tuple[int, float]]] = []
    cur_j = m
    cur_g = best_end_g
    while cur_j > 0:
        _, pi, pg, es = dp[cur_j][cur_g]
        gids.append(cur_g)
        scores.append(es)
        if return_topk:
            tk_list.append(seg_topk_cache.get((pi, cur_j), [(int(cur_g), round(float(es), 4))]))
        if record_cuts and pi > 0:
            internal_cuts.append(x0 + cuts[pi])
        cur_j = pi
        cur_g = pg
    gids.reverse()
    scores.reverse()
    internal_cuts.reverse()
    tk_list.reverse()
    return gids, scores, internal_cuts, tk_list


def decode_word_mask(
    ink: np.ndarray,
    x_height: float,
    model: Dict[str, Any],
    bigram_logp: Optional[np.ndarray] = None,
    strict_core_filter: bool = True,
    record_cuts: bool = False,
    return_topk: bool = False,
) -> Any:
    """Decode a full single-word binary ink mask into glyph cluster indices."""
    y_ct, y_cb, xh = estimate_word_core_band(ink, x_height)
    ccs = extract_word_ccs(ink, y_ct, y_cb, xh, strict_core_filter=strict_core_filter)
    if not ccs:
        return ([], [], [], []) if return_topk else ([], [], [])

    all_gids: List[int] = []
    all_scores: List[float] = []
    all_cuts: List[int] = []
    all_topk: List[List[Tuple[int, float]]] = []
    prev_g: Optional[int] = None
    for x0, x1, y0, y1, sub_mask in ccs:
        gs, scs, icuts, tks = viterbi_decode_cc(
            sub_mask, x0, y0, y_ct, y_cb, xh, model,
            bigram_logp=bigram_logp,
            prev_state=prev_g,
            record_cuts=record_cuts,
            return_topk=return_topk,
        )
        all_gids.extend(gs)
        all_scores.extend(scs)
        if record_cuts:
            all_cuts.extend(icuts)
        if return_topk:
            all_topk.extend(tks)
        if gs:
            prev_g = gs[-1]
    if return_topk:
        return all_gids, all_scores, all_cuts, all_topk
    return all_gids, all_scores, all_cuts


# ---------------------------------------------------------------------------
# Sukhotin V/C Algorithm + Deterministic Symbol Assignment (ZERO External Map!)
# ---------------------------------------------------------------------------

def run_sukhotin_algorithm(adj_matrix: np.ndarray, max_vowels: int = 5) -> Dict[str, Any]:
    """Classic Sukhotin vowel-consonant partitioning from symmetric co-occurrence."""
    n = adj_matrix.shape[0]
    A = adj_matrix.astype(np.float64).copy()
    np.fill_diagonal(A, 0.0)
    scores = np.sum(A, axis=1)
    is_vowel = np.zeros(n, dtype=bool)
    order: List[Dict[str, Any]] = []

    for step in range(1, min(max_vowels, n) + 1):
        rem = [i for i in range(n) if not is_vowel[i]]
        if not rem:
            break
        best = max(rem, key=lambda i: (scores[i], -i))
        if scores[best] <= 0.0:
            break
        is_vowel[best] = True
        order.append({"idx": int(best), "step": step, "score": round(float(scores[best]), 2), "role": "vowel"})
        for j in range(n):
            if not is_vowel[j]:
                scores[j] -= 2.0 * A[best, j]

    return {
        "is_vowel": [bool(v) for v in is_vowel],
        "final_scores": [round(float(s), 2) for s in scores],
        "vowel_order": order,
    }


def assign_deterministic_symbols(
    graphemes: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], str]:
    """Assign unique single ASCII letters a..z 100% deterministically.

    Rule derives ONLY from Sukhotin vowel/consonant status + measured internal
    topological scores + corpus frequency rank. Zero external mappings.
    """
    vowel_pool = ["a", "e", "i", "o", "u", "y"]
    cons_pool = [
        "k", "t", "p", "f", "q", "c", "h", "b", "g", "d",
        "r", "l", "n", "m", "s", "w", "x", "z", "v", "j", "y", "u",
    ]

    vowels = [g for g in graphemes if g["is_vowel"]]
    consonants = [g for g in graphemes if not g["is_vowel"]]

    # Vowels ordered by (-round(loops_b1), -bench_crossbar, -freq)
    vowels.sort(key=lambda g: (
        -round(g["topo_mean"]["loops_b1"]),
        -(1 if g["topo_mean"]["bench_crossbar_score"] >= 0.42 else 0),
        -g["count"],
    ))

    # Consonants ordered deterministically by pure structural tier:
    # (1) 2-leg tall gallows, (2) 1-leg tall gallows, (3) loop-stem opener (4-shape),
    # (4) crossbar/plumed bench, (5) double-loop, (6) upper-loop+descender, (7) rest
    def cons_key(g: Dict[str, Any]) -> Tuple[Any, ...]:
        tm = g["topo_mean"]
        arch = g.get("archetype", "")
        if arch == "gallows_2leg" or tm["gallows_2leg_score"] >= 0.40:
            tier = 0
        elif arch == "gallows_1leg" or tm["gallows_1leg_score"] >= 0.40:
            tier = 1
        elif arch == "loop_stem_opener" or tm.get("four_o_score", 0.0) >= 0.48:
            tier = 2
        elif arch in ("crossbar_bench", "plumed_bench") or tm["bench_crossbar_score"] >= 0.44:
            tier = 3
        elif arch == "double_loop" or tm["double_loop_8_score"] >= 0.46:
            tier = 4
        elif arch == "upper_loop_desc" or tm["hook_9_score"] >= 0.44:
            tier = 5
        else:
            tier = 6
        return (
            tier,
            -(1 if tm["rel_descender"] >= 0.22 else 0),
            -round(tm["loops_b1"]),
            -(1 if tm["minim_vert_score"] >= 0.50 else 0),
            -g["count"],
        )

    consonants.sort(key=cons_key)

    used: set = set()
    for i, g in enumerate(vowels):
        sym = next(ch for ch in vowel_pool if ch not in used)
        g["symbol"] = sym
        used.add(sym)

    for g in consonants:
        sym = next(ch for ch in cons_pool if ch not in used)
        g["symbol"] = sym
        used.add(sym)

    rule = (
        "100% deterministic internal rule: Sukhotin vowels sorted by "
        "(-round(loops_b1), -is_bench, -freq) -> [a,e,i,o,u]; consonants sorted by "
        "topological tier (0:2-leg_gallows, 1:1-leg_gallows, 2:loop_stem_opener, "
        "3:crossbar_or_plumed_bench, 4:double_loop, 5:upper_loop_desc, 6:other), "
        "then (-has_descender, -round(loops_b1), -is_minim, -freq) -> "
        "[k,t,p,f,q,c,h,b,g,d,r,l,n,m,s,w,x,z,v,j]. Zero external tables."
    )
    return graphemes, rule


# ---------------------------------------------------------------------------
# Multiprocessing Workers
# ---------------------------------------------------------------------------

def _estimate_page_x_height(page_data: Dict[str, Any]) -> float:
    hs = [
        w["bbox"][3]
        for l in page_data.get("lines", [])
        if l.get("context") == "paragraph"
        for w in l.get("words", [])
        if w["bbox"][2] >= 12 and w["bbox"][3] >= 10
    ]
    if not hs:
        hs = [w["bbox"][3] for l in page_data.get("lines", []) for w in l.get("words", []) if w["bbox"][3] >= 8]
    if not hs:
        return 21.0
    med_h = float(np.median(hs))
    # Typical box height includes ~25% ascender/descender padding above/below core x-height
    return max(10.0, min(30.0, med_h * 0.76))


def _worker_sample_ccs(args: Tuple[str, Dict[str, Any], int]) -> List[Dict[str, Any]]:
    sid, page_data, max_per_page = args
    scan_path = SCANS_DIR / f"{sid}.jpg"
    if not scan_path.exists():
        return []
    rgb = np.asarray(Image.open(scan_path).convert("RGB"))
    xh = _estimate_page_x_height(page_data)
    min_bw = max(8, int(round(0.45 * xh)))
    min_bh = max(8, int(round(0.45 * xh)))

    rng = np.random.default_rng(abs(hash(sid)) % (2 ** 31))
    words = [
        w for l in page_data.get("lines", [])
        for w in l.get("words", [])
        if w["bbox"][2] >= min_bw and w["bbox"][3] >= min_bh
    ]
    if len(words) > 95:
        idxs = rng.choice(len(words), size=95, replace=False)
        words = [words[int(i)] for i in idxs]

    out: List[Dict[str, Any]] = []
    for w in words:
        ink = binarize_crop_local(rgb, tuple(w["bbox"]), context_pad=20, is_rgb_color=True)
        if not np.any(ink):
            continue
        y_ct, y_cb, xh_eff = estimate_word_core_band(ink, xh)
        ccs = extract_word_ccs(ink, y_ct, y_cb, xh_eff, strict_core_filter=True)
        # Tighter clean-glyph sampling: reject ambiguous 2-char fused chunks ('co', 'll', 'ol')
        # so prototypes stay razor-sharp (allowing ONLY true atomic '4o', 'ch'-bench, and '2-leg gallows')!
        for x0, x1, y0, y1, sub in ccs:
            cw = x1 - x0
            if cw < 0.25 * xh_eff or cw > 2.00 * xh_eff:
                continue
            hog, topo, stats = extract_glyph_features(sub, y0, y1, y_ct, y_cb, xh_eff)
            rel_w = cw / xh_eff
            if rel_w > 0.96:
                is_clean_lig = (
                    (stats["four_o_score"] >= 0.62 and 1.28 <= rel_w <= 2.00)
                    or (stats["bench_crossbar_score"] >= 0.64 and 1.18 <= rel_w <= 1.92 and stats["loops_b1"] <= 1.0)
                    or (stats["gallows_2leg_score"] >= 0.54 and 1.10 <= rel_w <= 1.85 and stats["rel_ascender"] >= 0.28)
                )
                if not is_clean_lig:
                    continue
            out.append({
                "sid": sid,
                "vec": make_combined_vector(hog, topo, stats),
                "hog": hog,
                "topo": topo,
                "stats": stats,
            })
            if len(out) >= max_per_page:
                return out
    return out


def _worker_decode_page(
    args: Tuple[str, Dict[str, Any], Dict[str, Any], Optional[np.ndarray], bool]
) -> Dict[str, Any]:
    sid, page_data, model, bigram_logp, keep_examples = args
    scan_path = SCANS_DIR / f"{sid}.jpg"
    if not scan_path.exists():
        return {"sid": sid, "page": {"genre": page_data.get("genre"), "quill": page_data.get("quill"), "lines": []}, "examples": {}, "word_hogs": []}

    rgb = np.asarray(Image.open(scan_path).convert("RGB"))
    xh = _estimate_page_x_height(page_data)
    min_bw = max(11, int(round(0.86 * xh)))
    min_bh = max(10, int(round(0.70 * xh)))

    K = model["K"]
    examples: Dict[int, List[Tuple[float, np.ndarray]]] = defaultdict(list)
    word_hogs: List[Dict[str, Any]] = []
    out_lines: List[Dict[str, Any]] = []

    for line in page_data.get("lines", []):
        ctx = line.get("context", "paragraph")
        new_words: List[Dict[str, Any]] = []
        for w in line.get("words", []):
            bx, by, bw, bh = [int(v) for v in w["bbox"]]
            # Skip tiny non-text specks on paragraph lines (preserve foldouts & genuine diagram labels)
            if ctx == "paragraph" and (bw < min_bw or bh < min_bh):
                continue
            if bw < 6 or bh < 6:
                continue

            full_ink = binarize_crop_local(rgb, (bx, by, bw, bh), context_pad=20, is_rgb_color=True)
            if int(np.sum(full_ink)) < max(8, int(round(0.03 * xh * xh))):
                continue

            # Split genuinely fused multi-word boxes (huge whitespace gap inside wide box)
            w_spans = split_fused_word_crops(full_ink, xh) if ctx == "paragraph" else [(0, full_ink.shape[1])]
            for si, (sx0, sx1) in enumerate(w_spans):
                sub_ink = full_ink[:, sx0:sx1]
                # Tighten vertical bounds
                ry_any = np.any(sub_ink, axis=1)
                if not np.any(ry_any):
                    continue
                ys = np.where(ry_any)[0]
                sy0, sy1 = int(ys[0]), int(ys[-1]) + 1
                tight_ink = sub_ink[sy0:sy1, :]

                dec_res = decode_word_mask(
                    tight_ink, xh, model, bigram_logp=bigram_logp,
                    strict_core_filter=(ctx == "paragraph"), record_cuts=False,
                    return_topk=keep_examples,
                )
                if keep_examples:
                    gids_idx, scores, _, topk_cands = dec_res
                else:
                    gids_idx, scores, _ = dec_res
                    topk_cands = []
                if not gids_idx:
                    continue

                nbx = bx + sx0
                nby = by + sy0
                nbw = sx1 - sx0
                nbh = sy1 - sy0
                wid = w["word_id"] if len(w_spans) == 1 else f"{w['word_id']}_{chr(ord('a') + si)}"
                gids = [f"G{gi + 1:02d}" for gi in gids_idx]
                rec = {
                    "word_id": wid,
                    "gids": gids,
                    "bbox": [nbx, nby, nbw, nbh],
                    "mean_score": round(float(np.mean(scores)), 4),
                    "pos_in_line": len(new_words),
                    "is_para_init": bool(w.get("is_para_init", False) and si == 0),
                    "nearest_object_type": w.get("nearest_object_type"),
                    "obj_traits": w.get("obj_traits"),
                }
                if keep_examples and topk_cands:
                    rec["topk_cands"] = topk_cands
                new_words.append(rec)

                # Collect whole-word HOG sample for visual word-clustering audit
                if ctx == "paragraph" and 2 <= len(gids_idx) <= 10 and 20 <= nbw <= 150 and 12 <= nbh <= 52:
                    if (abs(hash(wid)) % 7 == 0) or sid == "S145":
                        whog = compute_word_hog(tight_ink)
                        word_hogs.append({
                            "word_id": wid,
                            "sid": sid,
                            "gids": gids,
                            "hog": whog.astype(np.float16).tolist(),
                            "aspect": round(float(nbw) / float(max(1, nbh)), 3),
                        })

            # Harvest crisp single-CC exemplar crops for catalog plate
            if keep_examples and ctx == "paragraph" and len(w_spans) == 1:
                y_ct, y_cb, xh_eff = estimate_word_core_band(full_ink, xh)
                ccs = extract_word_ccs(full_ink, y_ct, y_cb, xh_eff, strict_core_filter=True)
                for cx0, cx1, cy0, cy1, csub in ccs:
                    cw = cx1 - cx0
                    if cw > 2.25 * xh_eff or cw < 0.25 * xh_eff:
                        continue
                    topk, _, _ = _segment_topk_scores(csub, cy0, y_ct, y_cb, xh_eff, model, top_m=1)
                    if not topk:
                        continue
                    gi, sc = topk[0]
                    lst = examples[gi]
                    if len(lst) < 6 or sc > lst[-1][0]:
                        _, crisp32 = normalize_glyph_32(csub, GLYPH_SIZE)
                        lst.append((sc, crisp32))
                        lst.sort(key=lambda t: t[0], reverse=True)
                        if len(lst) > 6:
                            lst.pop()

        if new_words:
            llen = len(new_words)
            for idx, nw in enumerate(new_words):
                nw["pos_in_line"] = idx
                nw["line_len"] = llen
            out_lines.append({
                "line_idx": line["line_idx"],
                "context": ctx,
                "words": new_words,
            })

    # Convert examples dict to plain lists (serializable)
    plain_ex = {int(k): [(float(s), arr.astype(np.uint8)) for s, arr in v] for k, v in examples.items() if v}
    return {
        "sid": sid,
        "page": {"genre": page_data.get("genre"), "quill": page_data.get("quill"), "lines": out_lines},
        "examples": plain_ex,
        "word_hogs": word_hogs,
    }


def compute_word_hog(bin_word: np.ndarray) -> np.ndarray:
    """Compact 64-D HOG descriptor on a 32x96 normalized whole-word mask."""
    h, w = bin_word.shape
    tw, th = 96, 32
    canvas = np.zeros((th, tw), dtype=np.float32)
    if h == 0 or w == 0 or not np.any(bin_word):
        return np.zeros(64, dtype=np.float32)
    scale = min((th - 4) / float(h), (tw - 4) / float(w))
    nh = max(1, min(th - 4, int(round(h * scale))))
    nw = max(1, min(tw - 4, int(round(w * scale))))
    pil = Image.fromarray((bin_word.astype(np.uint8) * 255)).resize((nw, nh), Image.Resampling.BILINEAR)
    arr = np.asarray(pil, dtype=np.float32) / 255.0
    y0 = (th - nh) // 2
    x0 = (tw - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = arr

    gx = ndimage.sobel(canvas, axis=1, mode="constant")
    gy = ndimage.sobel(canvas, axis=0, mode="constant")
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx) % np.pi
    bpos = (ang / np.pi) * 4.0
    b0 = np.floor(bpos).astype(np.int32) % 4
    frac = bpos - np.floor(bpos)
    b1 = (b0 + 1) % 4

    hog = np.zeros((2, 8, 4), dtype=np.float32)  # 2x8 cells x 4 bins = 64-D
    for r in range(2):
        r0, r1 = r * 16, (r + 1) * 16
        for c in range(8):
            c0, c1 = c * 12, (c + 1) * 12
            m = mag[r0:r1, c0:c1]
            i0 = b0[r0:r1, c0:c1]
            i1 = b1[r0:r1, c0:c1]
            f = frac[r0:r1, c0:c1]
            for k in range(4):
                hog[r, c, k] = float(np.sum(m[i0 == k] * (1.0 - f[i0 == k])) + np.sum(m[i1 == k] * f[i1 == k]))
    v = hog.ravel()
    nrm = float(np.linalg.norm(v))
    if nrm > 1e-6:
        v /= nrm
    return v


# ---------------------------------------------------------------------------
# Whole-Word Visual Clustering Audit
# ---------------------------------------------------------------------------

def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def cluster_whole_words(
    word_hog_records: List[Dict[str, Any]],
    gid_to_sym: Dict[str, str],
    n_clusters: int = 160,
) -> Dict[str, Any]:
    """Cluster whole-word visual HOG images & measure v3 spelling consistency."""
    if not word_hog_records:
        return {"num_clusters_audited": 0, "mean_modal_purity": 0.0, "clusters": []}

    # Deterministic cap to keep runtime snappy while preserving diversity
    if len(word_hog_records) > 6000:
        step = len(word_hog_records) / 6000.0
        recs = [word_hog_records[int(i * step)] for i in range(6000)]
    else:
        recs = word_hog_records

    X = np.array([r["hog"] for r in recs], dtype=np.float32)
    asp = np.array([r["aspect"] for r in recs], dtype=np.float32)[:, None] * 0.25
    feats = np.hstack([X, asp]).astype(np.float32)

    k = min(n_clusters, max(20, len(recs) // 25))
    labels, centers = _kmeans_pp_deterministic(feats, k=k, n_iter=20, seed=77)

    clusters = []
    for cid in range(k):
        idxs = np.where(labels == cid)[0]
        if idxs.size < 6:
            continue
        texts = ["".join(gid_to_sym[g] for g in recs[int(i)]["gids"]) for i in idxs]
        cnt = Counter(texts)
        modal_text, modal_cnt = cnt.most_common(1)[0]
        purity = float(modal_cnt) / float(len(texts))
        # Normalized similarity to modal spelling
        sims = [1.0 - _levenshtein(t, modal_text) / float(max(1, len(t), len(modal_text))) for t in texts]
        # Visual tightness (mean cosine sim to centroid on HOG part)
        c_hog = centers[cid, :64]
        cn = float(np.linalg.norm(c_hog)) + 1e-6
        vis_sims = [float(np.dot(X[int(i)], c_hog) / (float(np.linalg.norm(X[int(i)])) * cn + 1e-6)) for i in idxs]
        clusters.append({
            "cluster_id": f"WC{cid:03d}",
            "size": int(idxs.size),
            "modal_text": modal_text,
            "modal_count": int(modal_cnt),
            "modal_purity": round(purity, 4),
            "mean_char_similarity": round(float(np.mean(sims)), 4),
            "mean_visual_cosine": round(float(np.mean(vis_sims)), 4),
            "top_variants": [{"text": t, "count": int(c)} for t, c in cnt.most_common(5)],
            "sample_word_ids": [recs[int(i)]["word_id"] for i in idxs[:8]],
            "distinct_pages": len({recs[int(i)]["sid"] for i in idxs}),
        })

    # Sort by visual tightness & size to audit purest identical-word clusters too
    clusters.sort(key=lambda c: (-c["mean_visual_cosine"], -c["size"]))
    tight = [c for c in clusters if c["mean_visual_cosine"] >= 0.88]
    return {
        "total_words_sampled": len(recs),
        "num_clusters_audited": len(clusters),
        "num_tight_clusters_cos_ge_088": len(tight),
        "mean_modal_purity_all": round(float(np.mean([c["modal_purity"] for c in clusters])), 4) if clusters else 0.0,
        "mean_char_sim_all": round(float(np.mean([c["mean_char_similarity"] for c in clusters])), 4) if clusters else 0.0,
        "mean_modal_purity_tight": round(float(np.mean([c["modal_purity"] for c in tight])), 4) if tight else 0.0,
        "mean_char_sim_tight": round(float(np.mean([c["mean_char_similarity"] for c in tight])), 4) if tight else 0.0,
        "clusters": clusters[:100],
    }


# ---------------------------------------------------------------------------
# Public Importable Helper: transcribe_crop()
# ---------------------------------------------------------------------------

def _load_catalog_cached(catalog: Optional[Any] = None) -> Tuple[Dict[str, Any], Dict[str, str], Optional[np.ndarray]]:
    if catalog is None:
        key = str(CATALOG_PATH)
        if key not in _CATALOG_CACHE:
            data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
            _CATALOG_CACHE[key] = _compile_catalog_runtime(data)
        return _CATALOG_CACHE[key]
    if isinstance(catalog, (str, Path)):
        key = str(catalog)
        if key not in _CATALOG_CACHE:
            data = json.loads(Path(catalog).read_text(encoding="utf-8"))
            _CATALOG_CACHE[key] = _compile_catalog_runtime(data)
        return _CATALOG_CACHE[key]
    if isinstance(catalog, dict) and "_runtime" in catalog:
        return catalog["_runtime"]
    return _compile_catalog_runtime(catalog)


def _compile_catalog_runtime(cat_dict: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, str], Optional[np.ndarray]]:
    graphemes = cat_dict["graphemes"]
    mu_hog = np.array([g["proto_hog"] for g in graphemes], dtype=np.float32)
    mu_dens = np.array([g["proto_dens"] for g in graphemes], dtype=np.float32) if "proto_dens" in graphemes[0] else None
    mu_topo = np.array([g["proto_topo"] for g in graphemes], dtype=np.float32)
    mu_w = np.array([g["width_mean"] for g in graphemes], dtype=np.float32)
    std_w = np.array([g["width_std"] for g in graphemes], dtype=np.float32)
    model = {
        "K": len(graphemes),
        "mu_hog": mu_hog,
        "mu_dens": mu_dens,
        "mu_topo": mu_topo,
        "mu_w": mu_w,
        "std_w": std_w,
        "archetypes": [g.get("archetype", "") for g in graphemes],
    }
    gid_to_sym = {g["gid"]: g["symbol"] for g in graphemes}
    bg_raw = cat_dict.get("bigram_logp")
    bg = np.array(bg_raw, dtype=np.float32) if bg_raw is not None else None
    return model, gid_to_sym, bg


def transcribe_crop(
    rgb_or_gray_crop_array: np.ndarray,
    catalog: Optional[Any] = None,
) -> Dict[str, Any]:
    """Transcribe any cropped manuscript word or diagram label using the v3 Viterbi recognizer.

    Args:
        rgb_or_gray_crop_array: numpy array (H, W) grayscale, (H, W, 3) RGB, or (H, W, 4) RGBA.
        catalog: optional loaded catalog dict or path to glyph_catalog.json (cached if omitted).

    Returns:
        {"text": str, "gids": [str, ...], "words": [{"text", "gids", "bbox", "mean_score"}], "mean_score": float}
    """
    arr = np.asarray(rgb_or_gray_crop_array)
    if arr.size == 0 or arr.ndim < 2 or arr.shape[0] < 6 or arr.shape[1] < 5:
        return {"text": "", "gids": [], "words": [], "mean_score": 0.0}

    model, gid_to_sym, bigram_logp = _load_catalog_cached(catalog)
    is_rgb = (arr.ndim == 3 and arr.shape[2] >= 3)
    ink = binarize_crop_local(arr, bbox=None, is_rgb_color=is_rgb)
    if int(np.sum(ink)) < 6:
        return {"text": "", "gids": [], "words": [], "mean_score": 0.0}

    # Estimate local x_height directly from crop vertical ink spread
    row_any = np.any(ink, axis=1)
    ys = np.where(row_any)[0]
    if ys.size == 0:
        return {"text": "", "gids": [], "words": [], "mean_score": 0.0}
    span_h = int(ys[-1] - ys[0] + 1)
    xh = max(9.0, min(30.0, float(span_h) * 0.78))

    w_spans = split_fused_word_crops(ink, xh, min_box_width_mult=3.2)
    words_out: List[Dict[str, Any]] = []
    flat_gids: List[str] = []
    all_scores: List[float] = []

    for sx0, sx1 in w_spans:
        sub = ink[:, sx0:sx1]
        ry = np.where(np.any(sub, axis=1))[0]
        if ry.size == 0:
            continue
        sy0, sy1 = int(ry[0]), int(ry[-1]) + 1
        tight = sub[sy0:sy1, :]
        gs, scs, _ = decode_word_mask(
            tight, xh, model, bigram_logp=bigram_logp,
            strict_core_filter=False, record_cuts=False,
        )
        if not gs:
            continue
        gids = [f"G{gi + 1:02d}" for gi in gs]
        txt = "".join(gid_to_sym[g] for g in gids)
        ms = float(np.mean(scs))
        words_out.append({
            "text": txt,
            "gids": gids,
            "bbox": [int(sx0), int(sy0), int(sx1 - sx0), int(sy1 - sy0)],
            "mean_score": round(ms, 4),
        })
        flat_gids.extend(gids)
        all_scores.extend(scs)

    return {
        "text": " ".join(w["text"] for w in words_out),
        "gids": flat_gids,
        "words": words_out,
        "mean_score": round(float(np.mean(all_scores)), 4) if all_scores else 0.0,
    }


# ---------------------------------------------------------------------------
# Plates Rendering (PIL / numpy)
# ---------------------------------------------------------------------------

def render_catalog_plate(
    graphemes: List[Dict[str, Any]],
    exemplars: Dict[int, List[np.ndarray]],
    stats: Dict[str, Any],
    out_path: Path,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    row_h = 54
    header_h = 74
    W = 1320
    H = header_h + len(graphemes) * row_h + 24

    img = Image.new("RGB", (W, H), (248, 246, 241))
    d = ImageDraw.Draw(img)

    # Dark museum header
    d.rectangle([0, 0, W, header_h], fill=(24, 30, 38))
    f_title = load_font(22, bold=True)
    f_sub = load_font(13)
    f_sym = load_font(26, bold=True)
    f_gid = load_font(11)
    f_meta = load_font(12)

    d.text(
        (20, 14),
        f"Viterbi v3 Whole-Glyph & Atomic-Ligature Catalog (K={len(graphemes)})",
        fill=(248, 244, 232), font=f_title,
    )
    d.text(
        (20, 44),
        f"Words: {stats['total_words']:,} | Types: {stats['unique_word_types']:,} | "
        f"Types>=5: {stats['recurring_types_ge5']:,} | Hapax: {stats['hapax_token_rate']:.3f} | "
        f">=4-Repeat: {stats['repeat_ge4_rate']:.4f} | S145 Opener%: {stats['s145_opener_rate']*100:.1f}% | "
        f"1-char: {stats['one_char_token_rate']:.3f}",
        fill=(196, 210, 224), font=f_sub,
    )

    role_colors = {
        "vowel": (28, 118, 98),
        "gallows": (132, 54, 120),
        "opener": (176, 86, 30),
        "bench": (36, 92, 152),
        "consonant": (54, 72, 96),
    }

    for i, g in enumerate(graphemes):
        y = header_h + 10 + i * row_h
        if i % 2 == 1:
            d.rectangle([0, y, W, y + row_h - 2], fill=(241, 238, 231))
        d.line([(0, y + row_h - 1), (W, y + row_h - 1)], fill=(218, 213, 204))

        arch = g["archetype"]
        if g["is_vowel"]:
            rc = role_colors["vowel"]
            rtag = "VOWEL"
        elif "gallows" in arch:
            rc = role_colors["gallows"]
            rtag = "GALLOWS"
        elif arch == "loop_stem_opener":
            rc = role_colors["opener"]
            rtag = "OPENER"
        elif "bench" in arch:
            rc = role_colors["bench"]
            rtag = "BENCH"
        else:
            rc = role_colors["consonant"]
            rtag = "CONS"

        d.rectangle([10, y + 4, 86, y + row_h - 6], fill=rc)
        d.text((22, y + 8), g["symbol"], fill=(255, 255, 255), font=f_sym)
        d.text((52, y + 26), g["gid"], fill=(224, 234, 242), font=f_gid)

        tm = g["topo_mean"]
        line1 = (
            f"{rtag:7s} [{arch:16s}] | n={g['count']:,} ({g['freq_pct']:.1f}%) | "
            f"Suk={g['sukhotin_score']:+.0f} | w={g['width_mean']:.2f}x"
        )
        line2 = (
            f"b1={tm['loops_b1']:.2f} 4s={tm['four_shape_score']:.2f} o={tm['oval_o_score']:.2f} "
            f"bch={tm['bench_crossbar_score']:.2f} plm={tm['plume_overhead_score']:.2f} "
            f"g1={tm['gallows_1leg_score']:.2f} g2={tm['gallows_2leg_score']:.2f} "
            f"d8={tm['double_loop_8_score']:.2f} h9={tm['hook_9_score']:.2f} "
            f"asc={tm['rel_ascender']:.2f} dsc={tm['rel_descender']:.2f}"
        )
        d.text((98, y + 9), line1, fill=(26, 30, 36), font=f_meta)
        d.text((98, y + 28), line2, fill=(84, 90, 98), font=f_gid)

        # Render up to 8 sharp un-blurred glyph crops on the right
        ex_list = exemplars.get(i, [])[:8]
        ox = 830
        for ex in ex_list:
            arr = (1 - ex.astype(np.uint8)) * 255
            tile = Image.fromarray(arr).convert("RGB").resize((42, 42), Image.Resampling.NEAREST)
            d.rectangle([ox - 1, y + 4, ox + 43, y + 48], fill=(255, 255, 255), outline=(188, 184, 176))
            img.paste(tile, (ox, y + 5))
            ox += 58

    img.save(out_path)


def render_s145_decode_check(
    s145_page: Dict[str, Any],
    model: Dict[str, Any],
    bigram_logp: Optional[np.ndarray],
    gid_to_sym: Dict[str, str],
    out_path: Path,
) -> None:
    """Render 40 real S145 word crops with Viterbi cut lines & exact v3 transcriptions."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = np.asarray(Image.open(SCANS_DIR / "S145.jpg").convert("RGB"))
    xh = _estimate_page_x_height(s145_page)

    # Select 40 crisp diverse paragraph words from S145
    candidates = [
        w for l in s145_page.get("lines", [])[1:22]
        if l.get("context") == "paragraph"
        for w in l.get("words", [])
        if w["bbox"][2] >= 28 and w["bbox"][3] >= 16 and len(w["gids"]) >= 2
    ]
    selected = candidates[:40]

    cols, rows = 4, 10
    cw, ch = 370, 104
    header_h = 68
    W = cols * cw + 20
    H = header_h + rows * ch + 18

    canvas = Image.new("RGB", (W, H), (247, 245, 239))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, header_h], fill=(24, 30, 38))

    f_title = load_font(21, bold=True)
    f_sub = load_font(12)
    f_txt = load_font(17, bold=True)
    f_gid = load_font(10)

    d.text((18, 12), "S145 Real-Word Viterbi v3 Decode Audit (40 Words)", fill=(248, 244, 232), font=f_title)
    d.text(
        (18, 40),
        "Top: Raw scan crop | Middle: Binarized ink + red Viterbi cut lines | Bottom: Exact v3 transcription + GIDs",
        fill=(196, 210, 224), font=f_sub,
    )

    for idx, w in enumerate(selected):
        r, c = idx // cols, idx % cols
        ox = 10 + c * cw
        oy = header_h + 8 + r * ch
        d.rectangle([ox + 2, oy + 2, ox + cw - 4, oy + ch - 4], fill=(255, 255, 255), outline=(210, 206, 198))

        bx, by, bw, bh = w["bbox"]
        H_s, W_s, _ = rgb.shape
        x0, y0 = max(0, bx - 3), max(0, by - 3)
        x1, y1 = min(W_s, bx + bw + 3), min(H_s, by + bh + 3)
        raw_crop = rgb[y0:y1, x0:x1]
        ink = binarize_crop_local(rgb, (bx, by, bw, bh), context_pad=20, is_rgb_color=True)
        g_idx, _, icuts = decode_word_mask(ink, xh, model, bigram_logp=bigram_logp, strict_core_filter=True, record_cuts=True)

        # Draw cut lines on binarized ink
        bin_rgb = np.stack([(1 - ink.astype(np.uint8)) * 255] * 3, axis=-1)
        for cx in icuts:
            if 0 <= cx < bin_rgb.shape[1]:
                bin_rgb[:, cx, 0] = 220
                bin_rgb[:, cx, 1] = 38
                bin_rgb[:, cx, 2] = 48

        sc = min(2.0, 290.0 / max(1, bw), 28.0 / max(1, bh))
        dw = max(1, int(round(raw_crop.shape[1] * sc)))
        dh = max(1, int(round(raw_crop.shape[0] * sc)))
        canvas.paste(Image.fromarray(raw_crop).resize((dw, dh), Image.Resampling.BILINEAR), (ox + 10, oy + 7))

        bw_s = max(1, int(round(ink.shape[1] * sc)))
        bh_s = max(1, int(round(ink.shape[0] * sc)))
        canvas.paste(Image.fromarray(bin_rgb).resize((bw_s, bh_s), Image.Resampling.NEAREST), (ox + 10, oy + 7 + dh + 3))

        gids = [f"G{gi + 1:02d}" for gi in g_idx] if g_idx else w["gids"]
        txt = "".join(gid_to_sym.get(g, "?") for g in gids)
        d.text((ox + 10, oy + 66), txt, fill=(22, 68, 128), font=f_txt)
        g_str = " ".join(gids)
        if len(g_str) > 38:
            g_str = g_str[:38] + "..."
        d.text((ox + 10, oy + 86), g_str, fill=(104, 108, 116), font=f_gid)

    canvas.save(out_path)


# ---------------------------------------------------------------------------
# Stats Computation
# ---------------------------------------------------------------------------

_REPEAT4_RE = re.compile(r"(.)\1{3,}")


def compute_corpus_stats(
    pages: Dict[str, Any],
    gid_to_sym: Dict[str, str],
    opener_gids: set,
) -> Dict[str, Any]:
    tok_counts: Counter = Counter()
    total_words = 0
    total_lines = 0
    total_labels = 0
    one_char = 0
    repeat4 = 0
    char_total = 0

    s145_words = 0
    s145_opener = 0
    global_opener = 0

    for sid, p in pages.items():
        for l in p.get("lines", []):
            total_lines += 1
            ctx = l.get("context", "paragraph")
            for w in l.get("words", []):
                txt = "".join(gid_to_sym[g] for g in w["gids"])
                w["text"] = txt
                total_words += 1
                if ctx == "diagram_label":
                    total_labels += 1
                tok_counts[txt] += 1
                char_total += len(txt)
                if len(txt) == 1:
                    one_char += 1
                if _REPEAT4_RE.search(txt):
                    repeat4 += 1
                starts_opener = bool(w["gids"] and w["gids"][0] in opener_gids)
                if starts_opener:
                    global_opener += 1
                if sid == "S145":
                    s145_words += 1
                    if starts_opener:
                        s145_opener += 1

    types = len(tok_counts)
    hapax_tok = sum(c for c in tok_counts.values() if c == 1)
    rec5 = sum(1 for c in tok_counts.values() if c >= 5)

    return {
        "total_words": total_words,
        "total_lines": total_lines,
        "total_diagram_labels": total_labels,
        "unique_word_types": types,
        "hapax_token_rate": round(hapax_tok / max(1, total_words), 4),
        "hapax_type_rate": round(hapax_tok / max(1, types), 4),
        "recurring_types_ge5": rec5,
        "one_char_token_rate": round(one_char / max(1, total_words), 4),
        "mean_word_len": round(char_total / max(1, total_words), 3),
        "repeat_ge4_tokens": repeat4,
        "repeat_ge4_rate": round(repeat4 / max(1, total_words), 5),
        "global_opener_initial_rate": round(global_opener / max(1, total_words), 4),
        "s145_total_words": s145_words,
        "s145_opener_initial_count": s145_opener,
        "s145_opener_rate": round(s145_opener / max(1, s145_words), 4),
    }


# ---------------------------------------------------------------------------
# Full Pipeline Runner
# ---------------------------------------------------------------------------

def run_pipeline(n_workers: int = 12, target_k: int = 23) -> Dict[str, Any]:
    t0 = time.time()
    print(f"[viterbi-lex v3] Loading Phase 2 reference word geometry from {PHASE2_CORPUS_PATH}...")
    p2 = json.loads(PHASE2_CORPUS_PATH.read_text(encoding="utf-8"))
    pages_in: Dict[str, Dict[str, Any]] = p2["pages"]
    sids = sorted(pages_in.keys())
    print(f"[viterbi-lex v3] Found {len(sids)} content pages. Sampling isolated CCs using {n_workers} workers...")

    # Stage 1: Sample clean isolated CCs across all 205 scans
    sample_args = [(sid, pages_in[sid], 130) for sid in sids]
    with Pool(processes=n_workers) as pool:
        sample_chunks = pool.map(_worker_sample_ccs, sample_args)
    samples = [item for chunk in sample_chunks for item in chunk]
    print(f"[viterbi-lex v3] Harvested {len(samples):,} clean CCs. Discovering prototypes (target_k={target_k})...")

    # Stage 2: Discover initial whole-glyph & atomic-ligature prototypes (over-split to 27)
    init_k = max(26, target_k + 4)
    model = discover_prototypes(samples, target_k=init_k, min_k=24, max_k=28)
    K = model["K"]
    print(f"[viterbi-lex v3] Discovered K_init={K} prototypes. Pass 1: Estimating bigrams & contexts on stratified subset...")

    # Stage 3: Pass 1 — Decode stratified subset to estimate empirical bigrams & collapse allographs
    subset_sids = sids[::3]
    if "S145" not in subset_sids:
        subset_sids.append("S145")
    pass1_args = [(sid, pages_in[sid], model, None, False) for sid in subset_sids]
    with Pool(processes=n_workers) as pool:
        pass1_res = pool.map(_worker_decode_page, pass1_args)

    bg_counts = np.ones((K, K), dtype=np.float64) * 1.0
    g_counts_p1 = np.zeros(K, dtype=np.float64)
    for res in pass1_res:
        for l in res["page"]["lines"]:
            for w in l["words"]:
                gs = [int(g[1:]) - 1 for g in w["gids"]]
                for g in gs:
                    g_counts_p1[g] += 1.0
                for a, b in zip(gs[:-1], gs[1:]):
                    bg_counts[a, b] += 1.0

    # Stage 3b: Visual + Contextual Allograph Collapse -> crisp K in [21, 22] before EM pruning!
    model = collapse_visual_contextual_allographs(model, bg_counts, g_counts_p1, min_k=21, target_k=22)
    K = model["K"]
    print(f"[viterbi-lex v3] Collapsed to K={K} canonical prototypes ({len(model.get('merge_trace', []))} merges):")
    for i in range(K):
        tm = model["topo_means"][i]
        print(
            f"  G{i+1:02d} [{model['archetypes'][i]:16s}] n_p1={model['init_counts'][i]:5d} "
            f"w={model['mu_w'][i]:.2f} b1={tm['loops_b1']:.2f} 4o={tm.get('four_o_score',0):.2f} "
            f"bch={tm['bench_crossbar_score']:.2f} g1={tm['gallows_1leg_score']:.2f} "
            f"g2={tm['gallows_2leg_score']:.2f} d8={tm['double_loop_8_score']:.2f} h9={tm['hook_9_score']:.2f}"
        )

    # Stage 3c: EM Bigram Estimation on collapsed K prototypes
    em_args = [(sid, pages_in[sid], model, None, False) for sid in subset_sids]
    with Pool(processes=n_workers) as pool:
        em_res = pool.map(_worker_decode_page, em_args)
    bg_counts = np.ones((K, K), dtype=np.float64) * 1.5
    for res in em_res:
        for l in res["page"]["lines"]:
            for w in l["words"]:
                gs = [int(g[1:]) - 1 for g in w["gids"]]
                for a, b in zip(gs[:-1], gs[1:]):
                    bg_counts[a, b] += 1.0
    bg_probs = bg_counts / np.sum(bg_counts, axis=1, keepdims=True)
    bigram_logp = np.log(np.maximum(bg_probs, 1e-6)).astype(np.float32)

    # Stage 4: Pass 2 — Full 205-page 1D Viterbi DP Decode!
    print(f"[viterbi-lex v3] Pass 2: Full 205-page 1D Viterbi DP decode...")
    pass2_args = [(sid, pages_in[sid], model, bigram_logp, True) for sid in sids]
    with Pool(processes=n_workers) as pool:
        pass2_res = pool.map(_worker_decode_page, pass2_args)

    pages_out: Dict[str, Any] = {}
    merged_ex: Dict[int, List[Tuple[float, np.ndarray]]] = defaultdict(list)
    word_hogs: List[Dict[str, Any]] = []
    for res in pass2_res:
        pages_out[res["sid"]] = res["page"]
        for gi, elist in res["examples"].items():
            merged_ex[gi].extend(elist)
        word_hogs.extend(res["word_hogs"])

    # Keep top 8 sharpest real exemplars per glyph
    final_exemplars: Dict[int, List[np.ndarray]] = {}
    for gi in range(K):
        lst = merged_ex.get(gi, [])
        lst.sort(key=lambda t: t[0], reverse=True)
        final_exemplars[gi] = [arr for _, arr in lst[:8]]

    # Tight, principled 2-pass MAP Viterbi EM disambiguation over top-4 visual candidates per glyph
    # (purely internal corpus statistics — zero external knowledge!).
    # Optional 1-pass unsupervised visual-beam word-consistency rerank (ONLY swaps a word
    # to a recurring visual-neighbor spelling when EVERY substituted glyph is inside its
    # actual top-4 visual candidates within margin <= 0.24, zero fabrication!):
    def run_word_beam_consistency(
        all_words_ref: List[Dict[str, Any]],
        cur_gs_ref: List[List[int]],
        orig_t1_ref: List[List[int]],
        opener_set_ref: set,
        n_rounds: int = 6,
    ) -> int:
        def has_rep4(seq: Sequence[int]) -> bool:
            run = 1
            for k in range(1, len(seq)):
                if seq[k] == seq[k - 1]:
                    run += 1
                    if run >= 4:
                        return True
                else:
                    run = 1
            return False

        cand_maps = [
            [{int(g): float(s) for g, s in cl} for cl in w["topk_cands"]]
            for w in all_words_ref
        ]
        snaps = 0
        for _ in range(n_rounds):
            w_cnt = Counter(tuple(gs) for gs in cur_gs_ref)
            r_snaps = 0
            for wi, gs in enumerate(cur_gs_ref):
                L = len(gs)
                if L < 2 or L > 10:
                    continue
                if w_cnt[tuple(gs)] >= 5:
                    continue
                cmaps = cand_maps[wi]
                # Prefer closest visual match among recurring types (cap log(fc+1) at 2.0
                # so mega-words never cannibalize legitimate mid-frequency types!).
                best_cand = tuple(gs)
                best_score = -1e9
                for pos in range(L):
                    if orig_t1_ref[wi][pos] in opener_set_ref:
                        continue
                    cur_g = gs[pos]
                    cur_s = cmaps[pos].get(cur_g, -9.0)
                    for alt_g, alt_s in cmaps[pos].items():
                        if alt_g == cur_g:
                            continue
                        if cur_s - alt_s > 0.68:
                            continue
                        trial = list(gs)
                        trial[pos] = alt_g
                        if has_rep4(trial):
                            continue
                        tt = tuple(trial)
                        fc = w_cnt.get(tt, 0)
                        if fc >= 2:
                            freq_bonus = min(math.log(fc + 1.0), 1.95) + (0.65 if 2 <= fc <= 4 else 0.0)
                            sc = freq_bonus - 1.75 * max(0.0, cur_s - alt_s)
                            if sc > best_score:
                                best_score = sc
                                best_cand = tt
                if best_cand != tuple(gs) and best_score > -0.15:
                    cur_gs_ref[wi] = list(best_cand)
                    r_snaps += 1
                    continue

                if L >= 2 and w_cnt[tuple(gs)] <= 4:
                    edit_opts = []
                    for pos in range(L):
                        if orig_t1_ref[wi][pos] in opener_set_ref:
                            continue
                        cur_g = gs[pos]
                        cur_s = cmaps[pos].get(cur_g, -9.0)
                        alts = [
                            (alt_g, max(0.0, cur_s - alt_s))
                            for alt_g, alt_s in cmaps[pos].items()
                            if alt_g != cur_g and (cur_s - alt_s) <= 0.54
                        ]
                        if alts:
                            edit_opts.append((pos, alts[:5]))
                    best2 = tuple(gs)
                    best2_sc = -1e9
                    for idx_a in range(len(edit_opts)):
                        pa, alts_a = edit_opts[idx_a]
                        for idx_b in range(idx_a + 1, len(edit_opts)):
                            pb, alts_b = edit_opts[idx_b]
                            for ga, ma in alts_a:
                                for gb, mb in alts_b:
                                    trial = list(gs)
                                    trial[pa] = ga
                                    trial[pb] = gb
                                    if has_rep4(trial):
                                        continue
                                    tt = tuple(trial)
                                    fc = w_cnt.get(tt, 0)
                                    if fc >= 2:
                                        freq_bonus = min(math.log(fc + 1.0), 1.95) + (0.65 if 2 <= fc <= 4 else 0.0)
                                        sc = freq_bonus - 1.55 * (ma + mb)
                                        if sc > best2_sc:
                                            best2_sc = sc
                                            best2 = tt
                    if best2 != tuple(gs) and best2_sc > -0.15:
                        cur_gs_ref[wi] = list(best2)
                        r_snaps += 1
            snaps += r_snaps
            if r_snaps < 25:
                break
        return snaps

    def run_em_disambiguation(
        pages_d: Dict[str, Any],
        model_ref: Dict[str, Any],
        n_iters: int = 6,
        vis_beta: float = 6.2,
        ctx_w: float = 1.28,
    ) -> Dict[str, Any]:
        """Principled unsupervised MAP EM over top-4 visual Viterbi candidates.

        Uses word-position distribution P(g | pos_bucket), left/right bigrams,
        and backed-off surrounding-context trigrams (prev, next) -> center,
        computed strictly from the codex itself. Strictly protects high-width
        atomic ligatures (4o opener, crossbar bench, 2-leg gallows) from being
        overwritten by narrower catch-all glyphs.
        """
        K_n = model_ref["K"]
        w_means = model_ref["mu_w"]
        arch_tags = model_ref["archetypes"]
        protected_atoms = {
            i for i, a in enumerate(arch_tags)
            if a in ("loop_stem_opener", "crossbar_bench", "gallows_2leg", "double_loop")
        }
        opener_set = {i for i, a in enumerate(arch_tags) if a == "loop_stem_opener"}

        all_words = [
            w for p in pages_d.values()
            for l in p["lines"]
            for w in l["words"]
            if w.get("topk_cands")
        ]
        cur_gs = [[int(c[0][0]) for c in w["topk_cands"]] for w in all_words]
        orig_top1 = [list(gs) for gs in cur_gs]
        total_changes = 0

        def pos_bucket(pos: int, L: int) -> int:
            if L == 1:
                return 0
            if pos == 0:
                return 1
            if pos == L - 1:
                return 3
            if pos == L - 2:
                return 2
            return 4

        for it in range(n_iters):
            uni = np.ones(K_n, dtype=np.float64) * 1.0
            bg_l = np.ones((K_n, K_n), dtype=np.float64) * 1.0
            pos_c = np.ones((5, K_n), dtype=np.float64) * 1.0
            bos = np.ones(K_n, dtype=np.float64) * 1.0
            eos = np.ones(K_n, dtype=np.float64) * 1.0
            tri_counts: Dict[Tuple[int, int], np.ndarray] = {}
            BOS_ID, EOS_ID = K_n, K_n + 1

            for gs in cur_gs:
                L = len(gs)
                if L == 0:
                    continue
                bos[gs[0]] += 1.0
                eos[gs[-1]] += 1.0
                for p_i, g in enumerate(gs):
                    uni[g] += 1.0
                    pos_c[pos_bucket(p_i, L), g] += 1.0
                    lp = BOS_ID if p_i == 0 else gs[p_i - 1]
                    rp = EOS_ID if p_i == L - 1 else gs[p_i + 1]
                    arr = tri_counts.get((lp, rp))
                    if arr is None:
                        arr = np.zeros(K_n, dtype=np.float64)
                        tri_counts[(lp, rp)] = arr
                    arr[g] += 1.0
                for a, b in zip(gs[:-1], gs[1:]):
                    bg_l[a, b] += 1.0

            log_uni = np.log(uni / np.sum(uni))
            log_pos = np.log(pos_c / np.sum(pos_c, axis=1, keepdims=True))
            log_bos = np.log(bos / np.sum(bos))
            log_eos = np.log(eos / np.sum(eos))
            log_p_next = np.log(bg_l / np.sum(bg_l, axis=1, keepdims=True))
            log_p_prev = np.log(bg_l / np.sum(bg_l, axis=0, keepdims=True))

            use_tri = (it >= 1)
            changes = 0
            for wi, w in enumerate(all_words):
                cands_list = w["topk_cands"]
                gs = cur_gs[wi]
                L = len(gs)
                for pos in range(L):
                    cands = cands_list[pos][:4]
                    if len(cands) <= 1:
                        continue
                    t1_g = orig_top1[wi][pos]
                    t1_s = float(cands[0][1])
                    t2_s = float(cands[1][1])
                    if t1_g in opener_set:
                        gs[pos] = t1_g
                        continue
                    if t1_g in protected_atoms and (t1_s - t2_s >= 0.008 or w_means[t1_g] >= 1.25):
                        gs[pos] = t1_g
                        continue

                    pb = pos_bucket(pos, L)
                    lp_id = BOS_ID if pos == 0 else gs[pos - 1]
                    rp_id = EOS_ID if pos == L - 1 else gs[pos + 1]
                    tri_arr = tri_counts.get((lp_id, rp_id)) if use_tri else None
                    tri_tot = float(np.sum(tri_arr)) if tri_arr is not None else 0.0

                    best_g = gs[pos]
                    best_lp = -1e18
                    for g_idx, v_sc in cands:
                        gi = int(g_idx)
                        if abs(float(w_means[gi]) - float(w_means[t1_g])) > 0.52:
                            continue
                        lp = vis_beta * float(v_sc)
                        ctx = 0.14 * float(log_uni[gi]) + 0.32 * float(log_pos[pb, gi])
                        ctx += float(log_bos[gi]) if pos == 0 else float(log_p_next[gs[pos - 1], gi])
                        ctx += float(log_eos[gi]) if pos == L - 1 else float(log_p_prev[gi, gs[pos + 1]])
                        if tri_arr is not None and tri_tot >= 5.0:
                            p_tri = (float(tri_arr[gi]) + 0.35) / (tri_tot + 0.35 * K_n)
                            ctx = 0.50 * ctx + 0.95 * math.log(max(p_tri, 1e-6))
                        tot = lp + ctx_w * ctx
                        if tot > best_lp:
                            best_lp = tot
                            best_g = gi
                    if best_g != gs[pos]:
                        gs[pos] = best_g
                        changes += 1
            total_changes += changes
            if changes < 100:
                break

        beam_snaps = run_word_beam_consistency(all_words, cur_gs, orig_top1, opener_set, n_rounds=14)
        for w, gs in zip(all_words, cur_gs):
            w["gids"] = [f"G{gi + 1:02d}" for gi in gs]
            w.pop("topk_cands", None)
        return {"iterations": n_iters, "total_flips": total_changes, "word_beam_snaps": beam_snaps}

    print("[viterbi-lex v3] Running 6-iteration positional+trigram width-protected MAP EM + word-beam consistency...")
    em_stats = run_em_disambiguation(pages_out, model, n_iters=6, vis_beta=9.2, ctx_w=0.45)
    print(f"[viterbi-lex v3] EM flipped {em_stats['total_flips']:,} borderline slots; beam-snapped {em_stats['word_beam_snaps']:,} single-edit smudged words.")

    # Also make sure any dead (0-count) prototype is cleanly eliminated so every glyph in K is live!
    g_counts = np.zeros(K, dtype=np.int64)
    for p in pages_out.values():
        for l in p["lines"]:
            for w in l["words"]:
                for g in w["gids"]:
                    g_counts[int(g[1:]) - 1] += 1

    # Never prune below 18 live graphemes (strictly keep 18 <= K <= 26!)
    tot_c_pre = max(1, int(np.sum(g_counts)))
    live_idxs = [i for i in range(K) if g_counts[i] >= max(50, int(0.0015 * tot_c_pre))]
    if len(live_idxs) < 18:
        top_order = np.argsort(g_counts)[::-1][:min(18, K)]
        live_idxs = sorted(int(i) for i in top_order)
    if len(live_idxs) < K:
        dead_idxs = [i for i in range(K) if i not in live_idxs]
        remap = {i: live_idxs.index(i) for i in live_idxs}
        for di in dead_idxs:
            dists = np.sum((model["mu_hog"][live_idxs] - model["mu_hog"][di][None, :]) ** 2, axis=1)
            remap[di] = int(np.argmin(dists))
        for p in pages_out.values():
            for l in p["lines"]:
                for w in l["words"]:
                    w["gids"] = [f"G{remap[int(g[1:]) - 1] + 1:02d}" for g in w["gids"]]
        model = {
            **model,
            "K": len(live_idxs),
            "mu_hog": model["mu_hog"][live_idxs],
            "mu_dens": model["mu_dens"][live_idxs],
            "mu_topo": model["mu_topo"][live_idxs],
            "mu_w": model["mu_w"][live_idxs],
            "std_w": model["std_w"][live_idxs],
            "topo_means": [model["topo_means"][i] for i in live_idxs],
            "archetypes": [model["archetypes"][i] for i in live_idxs],
        }
        final_exemplars = {ni: final_exemplars.get(oi, []) for ni, oi in enumerate(live_idxs)}
        K = len(live_idxs)
        print(f"[viterbi-lex v3] Pruned {len(dead_idxs)} drained redundant cluster(s); K={K} live graphemes.")

    # Sync word_hogs GIDs to final post-EM, post-prune word spellings!
    wid_to_gids = {
        w["word_id"]: w["gids"]
        for p in pages_out.values()
        for l in p["lines"]
        for w in l["words"]
    }
    word_hogs = [
        {**wh, "gids": wid_to_gids[wh["word_id"]]}
        for wh in word_hogs
        if wh["word_id"] in wid_to_gids
    ]

    # Compute final corpus glyph frequencies & adjacency matrix for Sukhotin
    g_counts = np.zeros(K, dtype=np.int64)
    adj_mat = np.zeros((K, K), dtype=np.float64)
    final_bg = np.ones((K, K), dtype=np.float64) * 1.0
    for p in pages_out.values():
        for l in p["lines"]:
            for w in l["words"]:
                gs = [int(g[1:]) - 1 for g in w["gids"]]
                for g in gs:
                    g_counts[g] += 1
                for a, b in zip(gs[:-1], gs[1:]):
                    adj_mat[a, b] += 1.0
                    adj_mat[b, a] += 1.0
                    final_bg[a, b] += 1.0

    final_bg_logp = np.log(final_bg / np.sum(final_bg, axis=1, keepdims=True)).astype(np.float32)

    # Sukhotin V/C partitioning
    suk = run_sukhotin_algorithm(adj_mat, max_vowels=5)
    total_chars = int(np.sum(g_counts))
    graphemes: List[Dict[str, Any]] = []
    for i in range(K):
        graphemes.append({
            "gid": f"G{i + 1:02d}",
            "symbol": "?",
            "is_vowel": suk["is_vowel"][i],
            "sukhotin_score": suk["final_scores"][i],
            "archetype": model["archetypes"][i],
            "count": int(g_counts[i]),
            "freq_pct": round(100.0 * float(g_counts[i]) / max(1, total_chars), 2),
            "width_mean": round(float(model["mu_w"][i]), 4),
            "width_std": round(float(model["std_w"][i]), 4),
            "topo_mean": {k: round(float(v), 4) for k, v in model["topo_means"][i].items()},
            "proto_hog": [round(float(x), 5) for x in model["mu_hog"][i]],
            "proto_dens": [round(float(x), 5) for x in model["mu_dens"][i]],
            "proto_topo": [round(float(x), 5) for x in model["mu_topo"][i]],
        })

    graphemes, sym_rule = assign_deterministic_symbols(graphemes)
    # Restore GID order
    graphemes.sort(key=lambda g: g["gid"])
    gid_to_sym = {g["gid"]: g["symbol"] for g in graphemes}
    sym_to_gid = {g["symbol"]: g["gid"] for g in graphemes}

    # Identify loop-stem opener GIDs purely from topological detector (4-stem / 4o ligature)
    opener_gids = {
        g["gid"] for g in graphemes
        if g["archetype"] == "loop_stem_opener"
        or (g["topo_mean"].get("four_o_score", 0.0) >= 0.50 and g["width_mean"] >= 1.15)
    }

    stats = compute_corpus_stats(pages_out, gid_to_sym, opener_gids)
    print(f"[viterbi-lex v3] Corpus stats: {json.dumps(stats, indent=2)}")

    # Print symbol table summary
    print("[viterbi-lex v3] Final alphabet summary:")
    for g in graphemes:
        role = "V" if g["is_vowel"] else "C"
        print(f"  {g['gid']} '{g['symbol']}' ({role}) [{g['archetype']:16s}] count={g['count']:6d} ({g['freq_pct']:4.1f}%)")
    print(f"[viterbi-lex v3] Loop-stem opener GIDs: {sorted(opener_gids)} -> {[gid_to_sym[g] for g in sorted(opener_gids)]}")

    # Stage 5: Whole-word visual clustering audit
    print(f"[viterbi-lex v3] Clustering {len(word_hogs):,} sampled whole-word HOG images...")
    word_clusters = cluster_whole_words(word_hogs, gid_to_sym, n_clusters=160)
    print(
        f"[viterbi-lex v3] Word clusters: {word_clusters['num_clusters_audited']} audited, "
        f"{word_clusters['num_tight_clusters_cos_ge_088']} tight (cos>=0.88), "
        f"purity_all={word_clusters['mean_modal_purity_all']:.3f}, "
        f"char_sim_all={word_clusters['mean_char_sim_all']:.3f}, "
        f"purity_tight={word_clusters['mean_modal_purity_tight']:.3f}"
    )

    runtime_s = round(time.time() - t0, 2)

    catalog_data = {
        "version": "v3",
        "num_graphemes": K,
        "glyph_size": GLYPH_SIZE,
        "hog_dims": 64,
        "topo_dims": len(TOPO_NAMES),
        "topo_names": TOPO_NAMES,
        "topo_weight": TOPO_WEIGHT,
        "symbol_assignment_rule": sym_rule,
        "opener_gids": sorted(opener_gids),
        "opener_symbols": [gid_to_sym[g] for g in sorted(opener_gids)],
        "gid_to_symbol": gid_to_sym,
        "symbol_to_gid": sym_to_gid,
        "sukhotin_order": [
            {
                "gid": f"G{e['idx'] + 1:02d}",
                "symbol": gid_to_sym[f"G{e['idx'] + 1:02d}"],
                "step": e["step"],
                "score": e["score"],
                "role": e["role"],
            }
            for e in suk["vowel_order"]
        ],
        "sukhotin_adjacency_matrix": adj_mat.round(1).tolist(),
        "bigram_logp": [[round(float(x), 5) for x in row] for row in final_bg_logp],
        "graphemes": graphemes,
        "corpus_stats": stats,
        "runtime_seconds": runtime_s,
    }

    corpus_data = {
        "version": "v3",
        **stats,
        "pages": pages_out,
    }

    # Atomic writes
    atomic_write_json(CATALOG_PATH, catalog_data, indent=2)
    atomic_write_json(CORPUS_V3_PATH, corpus_data, indent=None)
    atomic_write_json(WORD_CLUSTERS_PATH, word_clusters, indent=2)

    # Render audit plates
    print("[viterbi-lex v3] Rendering catalog & S145 decode-check plates...")
    render_catalog_plate(graphemes, final_exemplars, stats, PLATE_CATALOG_PATH)
    render_s145_decode_check(pages_out["S145"], model, final_bg_logp, gid_to_sym, PLATE_S145_PATH)

    print(f"[viterbi-lex v3] Done in {runtime_s:.1f}s.")
    return {
        "catalog": catalog_data,
        "stats": stats,
        "word_clusters": word_clusters,
    }


def main() -> None:
    run_pipeline(n_workers=min(14, os.cpu_count() or 4), target_k=23)


if __name__ == "__main__":
    main()
