#!/usr/bin/env python3
"""
High-Recall Vision-Audited Diagram, Jar, Root & Wheel Label Miner (Phase 3).

Strict tabula rasa:
  - ZERO external linguistic knowledge, ZERO external transcription alphabets or historical assumptions.
  - Purely local image-processing, spatial geometry, ink-vs-contour separation,
    and optional integration with Phase 3 Viterbi lexicon transcriber.

Key fixes over Phase 2:
  1. Adaptive local-background iron-gall ink extraction with dual-threshold
     hysteresis and tight paint padding (0-1 px instead of 4 px) so faded
     brown-ink labels near ochre roots/green leaves survive cleanly.
  2. Direct catalog jar vessel detection (including labels inscribed INSIDE
     painted or ivory jar bands on S176/S177/S178/S180/S182/S183!).
  3. True visual layout registry catching misclassified catalog/wheel spreads
     (e.g. S182 jar catalog, S128/S130/S133/S134 radial wheels, S132 double wheel).
  4. Multi-wheel Hough/polar ring detector + concentric text-arc masking +
     orientation-aware PCA deskew for radially tilted wheel labels.
  5. Strict morphological/stroke-oscillation + connected-contour bleed-out
     rejection so root hairs, jar rims, hatching, and borders are rejected.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
SCANS_DIR = ROOT / "data" / "scans"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
CODICOLOGY_PATH = ROOT / "data" / "codicology" / "results.json"
OUT_DIR = ROOT / "data" / "v3"
PLATES_DIR = OUT_DIR / "plates"
LABELS_OUT = OUT_DIR / "labels_v3.json"
CANDIDATES_CACHE = OUT_DIR / "_label_candidates_cache.json"

# Visually verified scan layout groups (based solely on inspecting data/scans/S004..S208).
# Note: Phase 1 codicology/results.json misclassified S182 as botanical_single and
# S125/S126/S128/S130/S133/S134/S157 as dense_text_starred, and S041/S061/S108/
# S166/S171/S173 as wheel/catalog. We classify strictly from the raw visual layout.
CATALOG_SCANS = frozenset({
    "S162", "S163", "S164", "S165",
    "S176", "S177", "S178", "S179", "S180", "S181", "S182", "S183",
})

WHEEL_SCANS = frozenset({
    "S115", "S122", "S123", "S124", "S125", "S126", "S127", "S128",
    "S129", "S130", "S131", "S132", "S133", "S134", "S135", "S157", "S159",
})

CONDUIT_SCANS = frozenset({
    "S119", "S136", "S137", "S138", "S139", "S140", "S141", "S142", "S143",
    "S144", "S145", "S146", "S147", "S148", "S149", "S150", "S151", "S152",
    "S153", "S154", "S155", "S156",
})

AUDIT_SCANS = ["S163", "S164", "S182", "S128", "S129", "S132"]

ROLE_COLORS = {
    "jar_vessel": (255, 196, 40),
    "mini_root_bulb": (70, 235, 120),
    "mini_leaf_flower": (60, 215, 255),
    "wheel_star": (255, 235, 80),
    "wheel_tub_figure": (80, 240, 140),
    "wheel_free_figure": (90, 195, 255),
    "wheel_center_emblem": (255, 120, 190),
    "conduit_figure": (110, 235, 200),
    "botanical_tag": (170, 245, 100),
}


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


def load_font(size: int = 14, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def scan_mode(scan_id: str, codi_class: str = "") -> str:
    if scan_id in CATALOG_SCANS:
        return "catalog"
    if scan_id in WHEEL_SCANS:
        return "wheel"
    if scan_id in CONDUIT_SCANS:
        return "conduit"
    if codi_class == "conduit_figures":
        return "conduit"
    return "botanical"


# ---------------------------------------------------------------------------
# 1. Fast Adaptive Iron-Gall Ink & Paint Unmixing
# ---------------------------------------------------------------------------

def _downsampled_bg(channel: np.ndarray, sigma: float = 24.0, factor: int = 4) -> np.ndarray:
    h, w = channel.shape
    small = channel[::factor, ::factor]
    blur = ndimage.gaussian_filter(small, sigma=max(2.0, sigma / factor))
    # Fast bilinear-like zoom back to original shape
    zy = h / blur.shape[0]
    zx = w / blur.shape[1]
    up = ndimage.zoom(blur, (zy, zx), order=1)
    if up.shape[0] != h or up.shape[1] != w:
        out = np.empty((h, w), dtype=np.float32)
        sy = min(h, up.shape[0])
        sx = min(w, up.shape[1])
        out[:sy, :sx] = up[:sy, :sx]
        if sy < h:
            out[sy:, :] = out[sy - 1 : sy, :]
        if sx < w:
            out[:, sx:] = out[:, sx - 1 : sx]
        return out
    return up.astype(np.float32, copy=False)


def extract_ink_layers(rgb: np.ndarray) -> Dict[str, Any]:
    """
    Separate warm/neutral iron-gall ink strokes from saturated paint washes
    (green, blue, rust-red, heavy ochre) and black scanner borders/holes.
    """
    h, w, _ = rgb.shape
    rf = rgb[:, :, 0].astype(np.float32)
    gf = rgb[:, :, 1].astype(np.float32)
    bf = rgb[:, :, 2].astype(np.float32)
    lum = 0.299 * rf + 0.587 * gf + 0.114 * bf

    scale = min(h / 2000.0, 1.0)
    sigma = max(12.0, 26.0 * scale)

    bg_r = _downsampled_bg(rf, sigma=sigma)
    bg_g = _downsampled_bg(gf, sigma=sigma)
    bg_b = _downsampled_bg(bf, sigma=sigma)
    bg_lum = 0.299 * bg_r + 0.587 * bg_g + 0.114 * bg_b

    # Exclude black scanner frame & deep parchment holes
    raw_vellum = lum > 58.0
    mx = max(8, int(round(w * (0.018 if w > h * 1.15 else 0.032))))
    my = max(8, int(round(h * 0.025)))
    border_ok = np.zeros((h, w), dtype=bool)
    border_ok[my : h - my, mx : w - mx] = True

    dark_bg = lum < 50.0
    dark_bg_cl = ndimage.binary_closing(dark_bg, structure=np.ones((5, 5), dtype=bool))
    lab_bg, _ = ndimage.label(dark_bg_cl)
    edge_ids = (
        set(np.unique(lab_bg[0, :]))
        | set(np.unique(lab_bg[-1, :]))
        | set(np.unique(lab_bg[:, 0]))
        | set(np.unique(lab_bg[:, -1]))
    )
    edge_ids.discard(0)
    if edge_ids:
        is_scanner = np.isin(lab_bg, list(edge_ids))
        pad = max(8, int(round(20 * scale)))
        is_scanner = ndimage.binary_dilation(is_scanner, iterations=max(2, pad // 4))
    else:
        is_scanner = np.zeros((h, w), dtype=bool)

    vellum = raw_vellum & border_ok & (~is_scanner) & (bg_lum > 78.0)

    dr = bg_r - rf
    dg = bg_g - gf
    db = bg_b - bf
    darkness = np.clip(bg_lum - lum, 0.0, 255.0)
    sr = rf - bg_r
    sg = gf - bg_g
    sb = bf - bg_b

    max_d = np.maximum(np.maximum(dr, dg), db)
    min_d = np.minimum(np.minimum(dr, dg), db)
    chroma_dev = max_d - min_d
    warmth = db - dr  # positive for brown/yellow-brown iron-gall ink & ochre

    # Saturated paint washes (tight, conservative so adjacent brown ink stays free!)
    paint_green = vellum & (
        (((dr - dg) > 12.0) & (dr > 14.0) & ((sg - sr) > 10.0) & (darkness > 5.0))
        | (((sg - sr) > 15.0) & ((sg - sb) > 5.0))
    )
    paint_blue = vellum & ((sb - sr) > 11.0) & ((dr - db) > 10.0) & (darkness > 6.0)
    paint_red = vellum & ((sr - sg) > 17.0) & ((sr - sb) > 14.0) & (dg > 16.0) & (db > 13.0)
    # Ochre fill wash: moderate darkening with VERY strong yellow/brown chroma shift
    # (keep slightly narrower than Phase 2 so faded brown iron-gall ink is NOT erased!)
    paint_ochre = (
        vellum
        & (warmth > 24.0)
        & ((dg - dr) > 9.0)
        & (darkness > 10.0)
        & (darkness < 62.0)
        & (~paint_red)
    )
    # Also detect softer ochre fill washes for object classification (not erasing ink)
    soft_ochre = vellum & (warmth > 14.0) & ((dg - dr) > 5.0) & (darkness > 7.0) & (darkness < 72.0)

    paint_sat = paint_green | paint_blue | paint_red
    paint_sat = ndimage.binary_opening(paint_sat, structure=np.ones((3, 3), dtype=bool))
    paint_green = paint_green & paint_sat
    paint_blue = paint_blue & paint_sat
    paint_red = paint_red & paint_sat
    paint_ochre = ndimage.binary_opening(paint_ochre, structure=np.ones((3, 3), dtype=bool))
    paint_any = paint_sat | paint_ochre

    # Self-calibrated ink threshold from unpainted vellum pixels
    unpainted = vellum & (~paint_sat)
    vals = darkness[unpainted]
    if vals.size > 1000:
        p50 = float(np.percentile(vals, 50.0))
        p95 = float(np.percentile(vals, 95.0))
        p99 = float(np.percentile(vals, 99.2))
        spread = max(p99 - p50, 22.0)
        # Core high-confidence ink threshold + fainter hysteresis threshold
        thr_hi = max(17.5, min(46.0, p50 + 0.30 * spread))
        if p95 < 16.0:
            thr_hi = max(16.0, min(38.0, p50 + 0.33 * spread))
        thr_lo = max(12.0, thr_hi * 0.68)
    else:
        thr_hi, thr_lo = 28.0, 19.0

    # Neutral + mildly warm iron-gall ink eligibility (excludes vivid green/blue/red paint)
    iron_gall_ok = (
        unpainted
        & ((dr - dg) < 13.0)
        & ((dr - db) < 13.0)
        & ((sr - sg) < 18.0)
        & (chroma_dev < np.maximum(26.0, 0.72 * darkness))
    )
    ink_hi = iron_gall_ok & (darkness >= thr_hi)
    ink_lo = iron_gall_ok & (darkness >= thr_lo)
    # Remove single-pixel speckle on ink_hi, then hysteresis-grow into ink_lo
    cross = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=bool)
    ink_hi_clean = ink_hi & ndimage.binary_dilation(
        ndimage.binary_opening(ink_hi, structure=cross), iterations=1
    )
    # Hysteresis: keep ink_lo pixels connected to ink_hi_clean (captures faint thin strokes!)
    ink_hyst = ndimage.binary_propagation(ink_hi_clean, mask=ink_lo, structure=np.ones((3, 3), dtype=bool))

    # Strict neutral ink (used for paragraph masking & bleed checks)
    ink_strict = ink_hi_clean & (chroma_dev < np.maximum(20.0, 0.58 * darkness))

    # Page edge/gutter shadow detection: long vertical dark seams
    gutter_mask = detect_gutter_and_fold_lines(vellum, ink_strict, h, w)

    # Estimate page x-height from small isolated ink components
    x_height = estimate_x_height(ink_hi_clean & (~paint_any), h, w)

    return {
        "rgb": rgb,
        "h": h,
        "w": w,
        "scale": scale,
        "vellum": vellum,
        "lum": lum,
        "bg_lum": bg_lum,
        "darkness": darkness,
        "chroma_dev": chroma_dev,
        "warmth": warmth,
        "dr": dr,
        "dg": dg,
        "db": db,
        "paint_green": paint_green,
        "paint_blue": paint_blue,
        "paint_red": paint_red,
        "paint_ochre": paint_ochre,
        "soft_ochre": soft_ochre,
        "paint_sat": paint_sat,
        "paint_any": paint_any,
        "ink_strict": ink_strict,
        "ink_hi": ink_hi_clean,
        "ink_hyst": ink_hyst,
        "gutter": gutter_mask,
        "thr_hi": thr_hi,
        "thr_lo": thr_lo,
        "x_height": x_height,
    }


def detect_gutter_and_fold_lines(vellum: np.ndarray, ink: np.ndarray, h: int, w: int) -> np.ndarray:
    """Detect very long vertical fold creases or outer page binding edges."""
    scale = min(h / 2000.0, 1.0)
    mask = np.zeros((h, w), dtype=bool)
    # Exclude thin long vertical ink lines (e.g. binding gutter shadow)
    v_len = max(45, int(round(0.18 * h)))
    v_struct = np.ones((v_len, 1), dtype=bool)
    v_lines = ndimage.binary_opening(ndimage.binary_closing(ink, structure=np.ones((7, 1), dtype=bool)), structure=v_struct)
    if np.any(v_lines):
        mask |= ndimage.binary_dilation(v_lines, iterations=max(2, int(round(4 * scale))))
    # Also exclude very thin long horizontal page borders (>35% width)
    h_len = max(80, int(round(0.35 * w)))
    h_lines = ndimage.binary_opening(ndimage.binary_closing(ink, structure=np.ones((1, 7), dtype=bool)), structure=np.ones((1, h_len), dtype=bool))
    if np.any(h_lines):
        mask |= ndimage.binary_dilation(h_lines, iterations=max(2, int(round(4 * scale))))
    return mask


def estimate_x_height(ink: np.ndarray, h: int, w: int) -> float:
    """Robustly estimate handwritten text x-height from mid-sized ink components."""
    # For wide foldouts, text is genuinely smaller (down to ~8-11 px x-height on S163 h=832!)
    is_wide = w > h * 1.45
    default_xh = max(7.0, 15.0 * (h / 2000.0 if not is_wide else h / 1150.0))
    labeled, n = ndimage.label(ink)
    if n < 30:
        return float(np.clip(default_xh, 6.5, 22.0))
    objs = ndimage.find_objects(labeled)
    heights = []
    min_h = max(4, int(round(default_xh * 0.45)))
    max_h = max(18, int(round(default_xh * 2.4)))
    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        bh = sl[0].stop - sl[0].start
        bw = sl[1].stop - sl[1].start
        if min_h <= bh <= max_h and 3 <= bw <= max_h * 2.5:
            heights.append(bh)
    if len(heights) < 25:
        return float(np.clip(default_xh, 6.5, 22.0))
    med = float(np.percentile(heights, 52))
    return float(np.clip(med, 6.5, 21.0))


# ---------------------------------------------------------------------------
# 2. Paragraph Block & Margin Note Masking
# ---------------------------------------------------------------------------

def detect_paragraph_zones(
    ink: np.ndarray,
    paint_any: np.ndarray,
    x_height: float,
    mode: str = "catalog",
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Detect dense multi-word horizontal paragraph lines AND vertical margin notes.

    Uses a FAST, exact horizontal 0->1 stroke-transition density map (np.cumsum):
    a continuous handwritten text line triggers 14-36 ink transitions per ~16*x_h
    horizontal window, whereas isolated 1-word diagram labels, widely spaced
    catalog rows (e.g. S163 Row 1!), painted leaves, and roots score <= 6-8!
    """
    h, w = ink.shape
    clean_ink = ink & (~paint_any)
    para_mask = np.zeros((h, w), dtype=bool)
    para_ink = np.zeros((h, w), dtype=bool)

    # 1. Exact horizontal 0->1 stroke-transition count per row inside sliding window W_win
    #    Close 1-px micro-breaks horizontally so each pen stroke counts once.
    clean_c = ndimage.binary_closing(clean_ink, structure=np.ones((1, 2), dtype=bool))
    edges = np.zeros((h, w), dtype=np.int32)
    edges[:, 1:] = (clean_c[:, 1:] & (~clean_c[:, :-1])).astype(np.int32)

    # Window width ~28*x_height (~182 px on S163, ~308 px on S182, ~336 px on S176):
    # a 1-word label stays at <= 10-12 transitions; ANY paragraph line shoots to 18-45!
    w_win = max(165, int(round(28.0 * x_height)))
    half_w = w_win // 2
    cs = np.cumsum(edges, axis=1)
    left_pad = np.zeros((h, 1), dtype=np.int32)
    cs_pad = np.concatenate([left_pad, cs], axis=1)
    x_lo = np.clip(np.arange(w) - half_w, 0, w)
    x_hi = np.clip(np.arange(w) + half_w, 0, w)
    win_trans = cs_pad[:, x_hi] - cs_pad[:, x_lo]

    # Smooth slightly vertically across stroke midline so slanted lines stay unbroken
    k_y = max(3, int(round(0.75 * x_height)))
    win_trans_s = ndimage.maximum_filter1d(win_trans.astype(np.float32), size=k_y, axis=0)
    win_trans_s = ndimage.uniform_filter1d(win_trans_s, size=max(3, int(round(0.45 * x_height))), axis=0)

    # Also compute exact local width-scaled threshold so panel edges don't drop off
    eff_w = (x_hi - x_lo).astype(np.float32)[None, :]
    rate = win_trans_s / np.maximum(1.0, eff_w)
    # Paragraph lines average >= 0.058..0.072 strokes/px (i.e. 18-24 strokes per 300px!)
    # AND raw count >= 14.5 (catalog) / >= 16.5 (other)
    trans_thr = 13.8 if mode == "catalog" else 14.5
    rate_thr = 0.056 if mode == "catalog" else 0.058
    raw_para = (win_trans_s >= trans_thr) & (rate >= rate_thr)
    # Keep wide continuous bands only (>= 10*x_h)
    min_run_w = max(62, int(round(10.0 * x_height)))
    raw_para = ndimage.binary_opening(raw_para, structure=np.ones((1, min_run_w), dtype=bool))

    # Expand each confirmed paragraph line slightly vertically & horizontally
    para_lines = ndimage.binary_dilation(
        raw_para,
        structure=np.ones((max(4, int(round(0.65 * x_height))), max(8, int(round(2.0 * x_height)))), dtype=bool),
    )

    # Link stacked paragraph lines vertically into solid blocks (gap up to 1.8*x_h)
    # so multi-line paragraphs merge while single-row diagram labels stay FREE!
    block_link = ndimage.binary_dilation(para_lines, structure=np.ones((max(8, int(round(1.85 * x_height))), 1), dtype=bool))
    labeled, n = ndimage.label(block_link)
    if n > 0:
        objs = ndimage.find_objects(labeled)
        for i in range(1, n + 1):
            sl = objs[i - 1]
            if sl is None:
                continue
            y0, y1 = sl[0].start, sl[0].stop
            x0, x1 = sl[1].start, sl[1].stop
            bw, bh = x1 - x0, y1 - y0
            # On catalog pages, strictly require MULTI-LINE blocks (bh >= 3.0*x_h) OR super-wide lines (>= 28*x_h)!
            # That protects single-row label bands (like S163 Row 1!) while masking 100% of paragraphs!
            if mode == "catalog":
                is_para = (
                    (bh >= max(24, int(round(3.0 * x_height))) and bw >= max(85, int(round(12.0 * x_height))))
                    or bw >= max(180, int(round(28.0 * x_height)))
                )
            else:
                is_para = bw >= max(125, int(round(18.0 * x_height))) or (
                    bw >= max(85, int(round(11.0 * x_height))) and bh >= max(24, int(round(3.2 * x_height)))
                )
            if is_para:
                comp = (labeled[sl] == i)
                # Fill row-wise from leftmost to rightmost active pixel inside this confirmed block
                # (ONLY for rows where paragraph pixels actually exist — never masks empty margins!)
                # Plus check local clean ink isn't heavily painted (leaves/roots stay safe!)
                p_in = float(np.mean(paint_any[y0:y1, x0:x1][comp]))
                if p_in < 0.22:
                    # Seal holes strictly between left/right bounds of each line in the block
                    for ry in range(bh):
                        xs_r = np.where(comp[ry])[0]
                        if xs_r.size >= 10:
                            r_x0, r_x1 = int(xs_r[0]), int(xs_r[-1]) + 1
                            para_mask[y0 + ry, x0 + r_x0 : x0 + r_x1] = True
                    para_ink[y0:y1, x0:x1] |= (comp & clean_ink[y0:y1, x0:x1])

    # Small outer guard pad vertically/horizontally to catch descenders & final word overhangs
    if np.any(para_mask):
        para_mask = ndimage.binary_dilation(
            para_mask,
            structure=np.ones((max(3, int(round(0.45 * x_height))), max(6, int(round(1.1 * x_height)))), dtype=bool),
        )

    # Also detect vertical margin text columns (e.g. left margin note on S163!)
    v_dx = max(1, int(round(0.22 * x_height)))
    v_dy = max(6, int(round(1.9 * x_height)))
    v_bars = ndimage.binary_dilation(clean_ink, structure=np.ones((v_dy, v_dx), dtype=bool))
    vl, vn = ndimage.label(v_bars)
    if vn > 0:
        vobjs = ndimage.find_objects(vl)
        for i in range(1, vn + 1):
            sl = vobjs[i - 1]
            if sl is None:
                continue
            y0, y1 = sl[0].start, sl[0].stop
            x0, x1 = sl[1].start, sl[1].stop
            bw, bh = x1 - x0, y1 - y0
            if not (x1 < w * 0.095 or x0 > w * 0.905):
                continue
            if bh >= max(110, int(round(11.0 * x_height))) and bw <= max(45, int(round(4.0 * x_height))):
                sub = (vl[sl] == i) & clean_ink[sl]
                if 0.05 <= float(np.mean(sub)) <= 0.42:
                    para_mask[max(0, y0 - 4) : min(h, y1 + 4), max(0, x0 - 4) : min(w, x1 + 4)] = True

    return para_mask, para_ink


def calibrate_page_ink(layers: Dict[str, Any], para_ink: np.ndarray) -> Dict[str, float]:
    """Measure the page's genuine iron-gall ink color & darkness profile."""
    if int(np.sum(para_ink)) >= 120:
        w_vals = layers["warmth"][para_ink]
        c_vals = layers["chroma_dev"][para_ink]
        d_vals = layers["darkness"][para_ink]
        return {
            "warm_med": float(np.median(w_vals)),
            "warm_mad": max(5.0, float(1.4826 * np.median(np.abs(w_vals - np.median(w_vals))))),
            "ch_p90": max(15.0, float(np.percentile(c_vals, 90))),
            "dark_p25": float(np.percentile(d_vals, 25)),
            "dark_med": float(np.median(d_vals)),
            "from_para": 1.0,
        }
    # Fallback on wheel/sparse pages with few horizontal paragraphs
    ref = layers["ink_strict"] & (~layers["paint_any"]) & (~layers["gutter"])
    if int(np.sum(ref)) >= 120:
        w_vals = layers["warmth"][ref]
        c_vals = layers["chroma_dev"][ref]
        d_vals = layers["darkness"][ref]
        return {
            "warm_med": float(np.median(w_vals)),
            "warm_mad": max(6.0, float(1.4826 * np.median(np.abs(w_vals - np.median(w_vals))))),
            "ch_p90": max(16.0, float(np.percentile(c_vals, 90))),
            "dark_p25": float(np.percentile(d_vals, 25)),
            "dark_med": float(np.median(d_vals)),
            "from_para": 0.0,
        }
    return {
        "warm_med": 6.0,
        "warm_mad": 8.0,
        "ch_p90": 22.0,
        "dark_p25": layers["thr_hi"] * 1.1,
        "dark_med": layers["thr_hi"] * 1.5,
        "from_para": 0.0,
    }


# ---------------------------------------------------------------------------
# 3. Core Handwritten-Word vs. Contour/Root-Hair/Border Classifier
# ---------------------------------------------------------------------------

def score_word_crop(
    crop_bin: np.ndarray,
    layers: Dict[str, Any],
    ink_model: Dict[str, float],
    bbox: Tuple[int, int, int, int],
    x_height: float,
    mode: str,
    allow_rotated: bool = False,
    inside_jar: bool = False,
    raw_big_contour_frac: float = 0.0,
) -> Tuple[bool, float, Dict[str, float]]:
    """
    Strictly verify that `crop_bin` is a genuine handwritten 1-3 word ink label
    and NOT a root hair, jar rim, leaf vein, star, border, hatching, or blotch.

    Returns (accepted, ink_confidence, metrics).
    """
    x0, y0, bw, bh = bbox
    h, w = layers["h"], layers["w"]
    if bw < 6 or bh < 5 or crop_bin.size == 0:
        return False, 0.0, {}

    n_ink = int(np.sum(crop_bin))
    if n_ink < max(16, int(round(0.20 * x_height * x_height))):
        return False, 0.0, {}

    aspect = bw / max(1.0, bh)
    min_asp = 1.15 if (inside_jar or allow_rotated) else 1.40
    max_asp = 9.0 if mode == "catalog" else 8.2
    if aspect < min_asp or aspect > max_asp:
        return False, 0.0, {}

    ink_frac = n_ink / float(bw * bh)
    if ink_frac < 0.055 or ink_frac > 0.48:
        return False, 0.0, {}

    # Paint purity gate (relaxed slightly on catalog pages where labels hug roots/leaves!)
    if not inside_jar:
        p_sat = float(np.mean(layers["paint_sat"][y0 : y0 + bh, x0 : x0 + bw]))
        p_och = float(np.mean(layers["paint_ochre"][y0 : y0 + bh, x0 : x0 + bw]))
        max_sat = 0.11 if mode == "catalog" else 0.030
        max_och = 0.28 if mode == "catalog" else 0.14
        if p_sat > max_sat or p_och > max_och:
            return False, 0.0, {}

    # Self-calibrated ink color & darkness gate (allows faded brown iron-gall ink!)
    if not inside_jar:
        c_ch = float(np.mean(layers["chroma_dev"][y0 : y0 + bh, x0 : x0 + bw][crop_bin]))
        c_warm = float(np.mean(layers["warmth"][y0 : y0 + bh, x0 : x0 + bw][crop_bin]))
        c_dark = float(np.mean(layers["darkness"][y0 : y0 + bh, x0 : x0 + bw][crop_bin]))
        max_ch = min(28.0, max(20.0, ink_model["ch_p90"] + 6.0))
        if c_ch > max_ch:
            return False, 0.0, {}
        max_warm_dev = max(14.0, 2.8 * ink_model["warm_mad"])
        if abs(c_warm - ink_model["warm_med"]) > max_warm_dev:
            return False, 0.0, {}
        min_dark = max(14.0, min(ink_model["dark_p25"] * 0.72, ink_model["dark_med"] * 0.56))
        if c_dark < min_dark:
            return False, 0.0, {}
    else:
        c_dark = float(np.mean(layers["darkness"][y0 : y0 + bh, x0 : x0 + bw][crop_bin]))
        c_ch = 10.0

    # Connected-contour bleed-out gate: rejects root hairs & jar rims that attach to giant contours!
    max_bleed = 0.42 if mode in ("catalog", "wheel") else 0.30
    if not inside_jar and raw_big_contour_frac > max_bleed:
        return False, 0.0, {}

    # Distance-transform stroke width (real pen strokes are ~1.0-5.5 px wide!)
    dt = ndimage.distance_transform_edt(crop_bin)
    ridge = dt[crop_bin]
    stroke_w = float(2.0 * np.median(ridge)) if ridge.size else 0.0
    max_sw = max(4.6, 0.48 * x_height)
    if stroke_w < 1.35 or stroke_w > max_sw:
        return False, 0.0, {}

    # Mid-band horizontal oscillation (distinct vertical strokes crossing midline)
    m0 = int(bh * 0.25)
    m1 = max(m0 + 2, int(bh * 0.75))
    mid = crop_bin[m0:m1, :]
    row_runs = []
    for r in range(mid.shape[0]):
        rc = ndimage.binary_closing(mid[r], structure=np.ones(2, dtype=bool))
        row_runs.append(ndimage.label(rc)[1])
    max_runs = int(max(row_runs)) if row_runs else 0
    med_runs = float(np.median(row_runs)) if row_runs else 0.0

    # Real 3+ char words cross the midline >= 3 times (small labels) or >= 4 times (wide labels)
    req_max = 3 if (bw < 3.6 * x_height or mode in ("catalog", "wheel")) else 4
    req_med = 2.0 if inside_jar else (2.15 if mode in ("catalog", "wheel") else 2.5)
    if max_runs < req_max or med_runs < req_med:
        return False, 0.0, {}

    # Multi-segment column check: words with loops/curves (o, e, a, 8, 9, c, d, g) have
    # columns crossing >= 2 vertically separated ink runs; single curved root hairs score ~0!
    multi_seg = 0
    act_cols = 0
    for c in range(bw):
        col = crop_bin[:, c]
        if np.any(col):
            act_cols += 1
            if ndimage.label(col)[1] >= 2:
                multi_seg += 1
    multi_frac = multi_seg / max(1, act_cols)
    min_multi = 0.10 if inside_jar else (0.14 if mode in ("catalog", "wheel") else 0.18)
    if multi_frac < min_multi:
        return False, 0.0, {}

    # Active column spread & thirds balance (prevent lone dot stretching bbox)
    col_active = act_cols / float(bw)
    if col_active < 0.34:
        return False, 0.0, {}
    thirds = np.array_split(crop_bin, 3, axis=1)
    t_dens = [float(np.mean(t)) for t in thirds]
    if min(t_dens) < 0.025:
        return False, 0.0, {}

    # Parallel hatching rejection (tub barrels, skirt stripes, parallel root combs!)
    v_edges = float(np.mean(np.abs(np.diff(crop_bin.astype(np.int8), axis=1))))
    h_edges = float(np.mean(np.abs(np.diff(crop_bin.astype(np.int8), axis=0))))
    vh_ratio = v_edges / max(1e-4, h_edges)
    if vh_ratio > (2.30 if mode == "wheel" else 2.20):
        return False, 0.0, {}
    if vh_ratio < 0.56:
        # Purely horizontal rule/border/flat leaf line
        return False, 0.0, {}

    # Reject steep diagonal lines (non-rotated mode)
    if not allow_rotated:
        col_ys = [float(np.mean(np.where(crop_bin[:, cx])[0])) for cx in range(bw) if np.any(crop_bin[:, cx])]
        if len(col_ys) >= 6:
            slope = float(np.polyfit(np.arange(len(col_ys), dtype=np.float32), np.array(col_ys, dtype=np.float32), 1)[0])
            if abs(slope) > 0.22:
                return False, 0.0, {}

    # Component thickness check: in real handwriting, most active columns contain >= 2 ink px
    col_sum = np.sum(crop_bin, axis=0)
    act_vals = col_sum[col_sum > 0]
    thick_col_frac = float(np.mean(act_vals >= 2)) if act_vals.size else 0.0
    if thick_col_frac < 0.48:
        return False, 0.0, {}

    # Reject single hollow ring/star/oval rim (e.g. jar rims, lone blobs)
    _, n_cc = ndimage.label(crop_bin)
    if n_cc < 2 and (inside_jar or aspect < 2.6 or max_runs < 5):
        return False, 0.0, {}

    # Compute honest ink_confidence in [0, 1]
    score = (
        0.28 * min(1.0, (med_runs - 1.5) / 4.0)
        + 0.24 * min(1.0, multi_frac / 0.40)
        + 0.20 * min(1.0, c_dark / max(24.0, ink_model["dark_med"]))
        + 0.16 * max(0.0, 1.0 - abs(vh_ratio - 1.15) / 1.4)
        + 0.12 * max(0.0, 1.0 - raw_big_contour_frac / 0.6)
    )
    return True, float(np.clip(score, 0.0, 1.0)), {
        "ink_frac": round(ink_frac, 4),
        "med_runs": round(med_runs, 2),
        "max_runs": max_runs,
        "multi_frac": round(multi_frac, 3),
        "stroke_w": round(stroke_w, 2),
        "vh_ratio": round(vh_ratio, 2),
        "dark": round(c_dark, 1),
        "chroma": round(c_ch, 1),
        "bleed": round(raw_big_contour_frac, 3),
        "n_cc": n_cc,
    }


def compute_big_contour_mask(ink_mask: np.ndarray, x_height: float) -> np.ndarray:
    """
    Identify continuous line-art contours (root outlines, jar rims, plant stems,
    circular wheel rings) WITHOUT touching isolated handwritten words.
    """
    labeled, n = ndimage.label(ink_mask, structure=np.ones((3, 3), dtype=bool))
    if n == 0:
        return np.zeros_like(ink_mask, dtype=bool)
    objs = ndimage.find_objects(labeled)
    big_ids = []
    # Any single 8-connected ink component spanning > 4.2*x_h vertically OR > 7.5*x_h
    # in length OR area > 14*x_h^2 is almost certainly a drawn plant/vessel/ring outline.
    max_dim_v = max(28, int(round(3.4 * x_height)))
    max_dim_h = max(70, int(round(8.2 * x_height)))
    max_area = max(320, int(round(13.0 * x_height * x_height)))
    sizes = np.bincount(labeled.ravel())
    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        bh = sl[0].stop - sl[0].start
        bw = sl[1].stop - sl[1].start
        area = int(sizes[i])
        if bh > max_dim_v or bw > max_dim_h or area > max_area:
            # Exclude horizontal text-sized clusters only if genuinely word-shaped (rarely 8-connected)
            if not (bh <= 2.3 * x_height and bw <= 8.0 * x_height and area < max_area * 1.4):
                big_ids.append(i)
    if not big_ids:
        return np.zeros_like(ink_mask, dtype=bool)
    return np.isin(labeled, big_ids)


def split_label_words(crop_bin: np.ndarray, x_height: float) -> List[Tuple[int, int]]:
    """Split a 1-3 word label crop into horizontal word spans."""
    bh, bw = crop_bin.shape
    proj = np.sum(crop_bin, axis=0)
    # Minimal inter-word gap threshold proportional to label height
    lab_xh = max(6.0, min(x_height * 1.15, bh * 0.65))
    min_gap = max(4, int(round(0.58 * lab_xh)))
    # Find contiguous zero/near-zero gap runs
    in_ink = proj > 0
    # Close tiny internal character gaps
    filled = ndimage.binary_closing(in_ink, structure=np.ones(max(2, min_gap - 1), dtype=bool))
    labeled, n = ndimage.label(filled)
    spans = []
    for i in range(1, n + 1):
        xs = np.where(labeled == i)[0]
        if xs.size == 0:
            continue
        s0, s1 = int(xs[0]), int(xs[-1]) + 1
        if s1 - s0 >= max(4, int(round(0.35 * lab_xh))):
            spans.append((s0, s1))
    if not spans:
        return [(0, bw)]
    return spans


def crop_context_pca_deskew(
    mask_full: np.ndarray,
    gray_dark_full: np.ndarray,
    bbox: Tuple[int, int, int, int],
) -> Tuple[np.ndarray, float]:
    """
    Compute the dominant ink orientation angle of a (possibly tilted) wheel label
    and return (deskewed_binary_crop, angle_deg).
    """
    x0, y0, bw, bh = bbox
    sub = mask_full[y0 : y0 + bh, x0 : x0 + bw]
    ys, xs = np.where(sub)
    if ys.size < 12:
        return sub.copy(), 0.0
    xc = xs.astype(np.float64) - np.mean(xs)
    yc = ys.astype(np.float64) - np.mean(ys)
    cov = np.cov(np.vstack([xc, yc]))
    vals, vecs = np.linalg.eigh(cov)
    # Major eigenvector points along text baseline
    maj = vecs[:, np.argmax(vals)]
    angle_rad = math.atan2(float(maj[1]), float(maj[0]))
    angle_deg = math.degrees(angle_rad)
    # Normalize angle into [-90, 90]
    while angle_deg > 90.0:
        angle_deg -= 180.0
    while angle_deg < -90.0:
        angle_deg += 180.0
    if abs(angle_deg) < 6.0:
        return sub.copy(), float(round(angle_deg, 1))
    # Rotate binary crop around center to horizontal
    pad = max(6, int(round(0.25 * max(bw, bh))))
    padded = np.pad(sub.astype(np.uint8) * 255, pad, mode="constant", constant_values=0)
    rot_img = Image.fromarray(padded, mode="L").rotate(angle_deg, resample=Image.NEAREST, expand=True)
    rot_arr = np.array(rot_img) > 127
    rys, rxs = np.where(rot_arr)
    if rys.size < 10:
        return sub.copy(), 0.0
    ry0, ry1 = int(rys.min()), int(rys.max()) + 1
    rx0, rx1 = int(rxs.min()), int(rxs.max()) + 1
    return rot_arr[ry0:ry1, rx0:rx1], float(round(angle_deg, 1))


# ---------------------------------------------------------------------------
# 4. Pharmaceutical Jar & Miniature-Organ Catalog Miner
# ---------------------------------------------------------------------------

def detect_jar_vessels(layers: Dict[str, Any], para_mask: np.ndarray) -> List[Dict[str, Any]]:
    """
    Detect individual tall vertical pharmaceutical jars on catalog spreads (S162..S183).
    Scans the FULL width (handles unequal-width foldout panels like S163!) and keeps
    vertical closing tight so stacked jars remain separate vessels. Distinguishes jars
    from leaves/roots via vertical aspect ratio, left-right silhouette symmetry, and
    multi-tier stacked bands.
    """
    h, w = layers["h"], layers["w"]
    n_panels = 3 if w > h * 1.8 else (2 if w > h * 1.05 else 1)
    pw = w / n_panels

    paint_jar = (layers["paint_red"] | layers["paint_blue"] | layers["paint_green"] | layers["paint_ochre"]) & (~para_mask)
    # Local parchment-relative blue vs green: (B - bg_B) - (G - bg_G) == dg - db!
    # Vivid blue jars have dg - db >= -2.0; teal-green leaves have dg - db << -6!
    true_blue = layers["paint_blue"] & ((layers["dg"] - layers["db"]) >= -3.0)
    paint_rb = (layers["paint_red"] | true_blue) & (~para_mask)
    # Also detect multi-tier jars inside the known panel-left margins via paint_red | true_blue | paint_green
    # with strong vertical multi-band alternation (keeps unequal foldouts like S163 clean!).
    k_v = max(11, int(round(h * 0.032)))
    k_h = max(6, int(round(min(pw, w) * 0.014)))
    merged = ndimage.binary_closing(paint_jar, structure=np.ones((k_v, k_h), dtype=bool))
    merged = ndimage.binary_opening(merged, structure=np.ones((max(5, k_v // 3), max(4, k_h)), dtype=bool))
    labeled, n = ndimage.label(merged)
    objs = ndimage.find_objects(labeled) if n else []

    jars: List[Dict[str, Any]] = []
    # 1. Multi-tier painted cylindrical jars (handles unequal foldout panels like S163!)
    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        y0, y1 = sl[0].start, sl[0].stop
        x0, x1 = sl[1].start, sl[1].stop
        bw, bh = x1 - x0, y1 - y0
        if bh < h * 0.075 or bh > h * 0.72:
            continue
        if bw < pw * 0.025 or bw > pw * 0.25:
            continue
        # Reject objects sitting far in the right half of a single page (leaves/roots, never jars!)
        if n_panels == 1 and (x0 + 0.5 * bw) > 0.32 * w:
            continue
        # Strictly require genuine red or true-blue pigment (NO pure-green leaves misclassified as jars!)
        rb_cnt = int(np.sum(paint_rb[y0:y1, x0:x1]))
        pure_g = int(np.sum((layers["paint_green"] & (~true_blue))[y0:y1, x0:x1]))
        if rb_cnt < max(45, int(0.06 * bw * bh)) or rb_cnt < 0.35 * pure_g:
            continue
        # Check horizontal symmetry on smoothed silhouette (turned jars are symmetrical!)
        sc = ndimage.gaussian_filter(paint_jar[y0:y1, x0:x1].astype(np.float32), sigma=2.0)
        sym = float(np.mean(sc * sc[:, ::-1])) / (float(np.mean(sc * sc)) + 1e-6)
        if sym < 0.35:
            continue
        sub_col = paint_jar[y0:y1, x0:x1]
        row_cov = np.mean(sub_col, axis=1)
        if float(np.mean(row_cov > 0.16)) < 0.26:
            continue

        # Split vertically fused stacked jars at strong horizontal gap minima!
        sub_ranges = [(y0, y1)]
        if bh > h * 0.28:
            gap_rows = row_cov < 0.15
            if np.any(gap_rows):
                rlab, rn = ndimage.label(~gap_rows)
                splits = []
                for ri in range(1, rn + 1):
                    ys_r = np.where(rlab == ri)[0]
                    if ys_r.size >= int(h * 0.065):
                        splits.append((y0 + int(ys_r[0]), y0 + int(ys_r[-1]) + 1))
                if len(splits) >= 2:
                    sub_ranges = splits
            # If still a very tall fused stack, split evenly into jars of ~0.20*h
            if len(sub_ranges) == 1 and bh > h * 0.42:
                k_est = max(2, min(4, int(round(bh / (0.21 * h)))))
                step = bh / k_est
                sub_ranges = [(int(round(y0 + k * step)), int(round(y0 + (k + 1) * step))) for k in range(k_est)]

        for sy0, sy1 in sub_ranges:
            sbh = sy1 - sy0
            sasp = sbh / max(1.0, bw)
            if sbh < h * 0.07 or sasp < 1.05 or sasp > 6.5:
                continue
            s_col = paint_jar[sy0:sy1, x0:x1]
            _, n_tiers = ndimage.label(np.mean(s_col, axis=1) > 0.18)
            r_cnt = int(np.sum(layers["paint_red"][sy0:sy1, x0:x1]))
            b_cnt = int(np.sum(layers["paint_blue"][sy0:sy1, x0:x1]))
            g_cnt = int(np.sum(layers["paint_green"][sy0:sy1, x0:x1]))
            o_cnt = int(np.sum(layers["paint_ochre"][sy0:sy1, x0:x1]))
            pig_map = {"red": r_cnt, "blue": b_cnt, "green": g_cnt, "ochre": o_cnt}
            dom_pig = max(pig_map, key=pig_map.get)
            pad_y = max(5, int(round(sbh * 0.08)))
            pad_x = max(4, int(round(bw * 0.08)))
            jx0, jy0 = max(0, x0 - pad_x), max(0, sy0 - pad_y)
            jx1, jy1 = min(w, x1 + pad_x), min(h, sy1 + pad_y)
            p_idx = min(n_panels - 1, int((x0 + 0.5 * bw) / pw))
            jars.append({
                "bbox": [jx0, jy0, jx1 - jx0, jy1 - jy0],
                "panel_idx": p_idx,
                "aspect_ratio": round(sasp, 2),
                "tier_count": max(1, int(n_tiers)),
                "dominant_pigment": dom_pig,
            })

        # Always detect strong multi-band red/blue jars on S163/S164/S165/S176..S183 even if
        # their ivory body is slightly wider than their painted rings!
        # Check horizontal proximity inside panel left column for Step 2 (ink-drawn jars).
        # Find vertical seams on wide foldouts via dark fold troughs (falls back to equal pw).
    sub_ink = layers["ink_hi"] & (~para_mask)
    k_vi = max(10, int(round(h * 0.018)))
    m_ink = ndimage.binary_closing(sub_ink, structure=np.ones((k_vi, 4), dtype=bool))
    m_ink = ndimage.binary_dilation(m_ink, structure=np.ones((3, 5), dtype=bool))
    il, in_n = ndimage.label(m_ink)
    iobjs = ndimage.find_objects(il) if in_n else []
    for i in range(1, in_n + 1):
        sl = iobjs[i - 1]
        if sl is None:
            continue
        y0, y1 = sl[0].start, sl[0].stop
        x0, x1 = sl[1].start, sl[1].stop
        bw, bh = x1 - x0, y1 - y0
        if not (h * 0.10 <= bh <= h * 0.36 and pw * 0.045 <= bw <= pw * 0.22):
            continue
        if bh / max(1.0, bw) < 1.55 or bh / max(1.0, bw) > 5.0:
            continue
        cx, cy = x0 + bw * 0.5, y0 + bh * 0.5
        if n_panels == 1 and cx > 0.32 * w:
            continue
        if any(
            (jb["bbox"][0] - 18 <= cx <= jb["bbox"][0] + jb["bbox"][2] + 18)
            and (jb["bbox"][1] - 18 <= cy <= jb["bbox"][1] + jb["bbox"][3] + 18)
            for jb in jars
        ):
            continue
        # Never mistake a green leaf or ochre root for an unpainted ink jar!
        g_in = int(np.sum(layers["paint_green"][y0:y1, x0:x1]))
        o_in = int(np.sum(layers["paint_ochre"][y0:y1, x0:x1]))
        r_in = int(np.sum(layers["paint_red"][y0:y1, x0:x1]))
        b_in = int(np.sum(layers["paint_blue"][y0:y1, x0:x1]))
        if g_in > max(40, int(0.06 * bw * bh)) and (r_in + b_in) < 0.35 * g_in:
            continue
        if o_in > max(40, int(0.10 * bw * bh)) and (r_in + b_in) < 0.30 * o_in:
            continue
        # Ink-drawn jars must sit near a panel's left margin (or have genuine blue/red bands!)
        sc = sub_ink[y0:y1, x0:x1].astype(np.float32)
        if sc.shape[1] < 14:
            continue
        sf = ndimage.gaussian_filter(sc, 1.5)
        sym = float(np.mean(sf * sf[:, ::-1])) / (float(np.mean(sf * sf)) + 1e-6)
        if sym < 0.50:
            continue
        p_idx = min(n_panels - 1, int(cx / pw))
        jars.append({
            "bbox": [x0, y0, bw, bh],
            "panel_idx": p_idx,
            "aspect_ratio": round(bh / max(1.0, bw), 2),
            "tier_count": 2,
            "dominant_pigment": "blue" if b_in > 100 else ("red" if r_in > 100 else "neutral_ink"),
        })

    jars.sort(key=lambda j: (j["panel_idx"], j["bbox"][1]))
    return jars


def extract_inscribed_jar_labels(
    scan_id: str,
    layers: Dict[str, Any],
    ink_model: Dict[str, float],
    jars: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Detect handwritten labels inscribed DIRECTLY INSIDE pharmaceutical jar bodies
    (e.g. the 4 red jars on S176, the ivory bands of blue jars on S182, S162, S177,
    S178, S180, S183). Uses row-wise stroke-transition peak finding so words never
    fuse with decorative horizontal rim bands above/below!
    """
    xh = layers["x_height"]
    found: List[Dict[str, Any]] = []
    for jb in jars:
        jx0, jy0, jw, jh = jb["bbox"]
        ix0 = jx0 + max(4, int(round(jw * 0.11)))
        ix1 = jx0 + jw - max(4, int(round(jw * 0.11)))
        iy0 = jy0 + max(4, int(round(jh * 0.05)))
        iy1 = jy0 + jh - max(4, int(round(jh * 0.06)))
        iw, ih = ix1 - ix0, iy1 - iy0
        if iw < 18 or ih < 20:
            continue
        lum_patch = layers["lum"][iy0:iy1, ix0:ix1]
        bg_med = ndimage.gaussian_filter(lum_patch, sigma=max(5.5, xh * 0.78))
        contrast_local = np.abs(bg_med - lum_patch)
        thr_in = max(10.0, float(np.percentile(contrast_local, 78)) * 0.76)
        in_ink = (contrast_local >= thr_in) | layers["ink_hyst"][iy0:iy1, ix0:ix1]
        in_ink = ndimage.binary_opening(in_ink, structure=np.ones((2, 1), dtype=bool))

        # Row-wise horizontal 0->1 stroke transition profile (peaks right on inscribed word lines!)
        row_c = ndimage.binary_closing(in_ink, structure=np.ones((1, 2), dtype=bool))
        row_trans = np.sum(row_c[:, 1:] & (~row_c[:, :-1]), axis=1).astype(np.float32)
        win_h = max(8, min(36, int(round(1.9 * xh))))
        row_smooth = ndimage.uniform_filter1d(row_trans, size=max(5, int(round(0.65 * xh))))
        min_sep = max(18, int(round(2.3 * xh)))
        peaks: List[int] = []
        cand_rows = np.argsort(-row_smooth)
        for ry in cand_rows:
            if row_smooth[ry] < 2.4:
                break
            if any(abs(int(ry) - py) < min_sep for py in peaks):
                continue
            peaks.append(int(ry))
            # Tall fused jar stacks hold 2-4 jars; single jars hold up to 2 inscribed bands
            max_peaks = max(2, min(4, int(round(ih / max(90.0, layers["h"] * 0.12)))))
            if len(peaks) >= max_peaks:
                break

        for py in sorted(peaks):
            ry0 = max(0, py - win_h // 2)
            ry1 = min(ih, ry0 + win_h + 4)
            band = in_ink[ry0:ry1, :]
            # Trim horizontally to active ink columns
            col_any = np.where(np.any(band, axis=0))[0]
            if col_any.size < max(14, int(round(jw * 0.24))):
                continue
            cx0, cx1 = int(col_any[0]), int(col_any[-1]) + 1
            crop = band[:, cx0:cx1]
            # Trim top/bottom empty rows
            row_any = np.where(np.any(crop, axis=1))[0]
            if row_any.size < max(7, int(round(0.55 * xh))):
                continue
            ty0, ty1 = int(row_any[0]), int(row_any[-1]) + 1
            crop = crop[ty0:ty1, :]
            bw, bh = crop.shape[1], crop.shape[0]
            if not (jw * 0.22 <= bw <= jw * 0.96 and 7 <= bh <= max(38, int(round(3.1 * xh)))):
                continue
            x0, y0 = ix0 + cx0, iy0 + ry0 + ty0
            ok, conf, mets = score_word_crop(
                crop, layers, ink_model, (x0, y0, bw, bh), xh,
                mode="catalog", allow_rotated=False, inside_jar=True,
                raw_big_contour_frac=0.0,
            )
            if not ok:
                continue
            if (
                mets.get("multi_frac", 0.0) < 0.14
                or mets.get("vh_ratio", 0.0) < 0.68
                or mets.get("n_cc", 0) < 2
                or mets.get("med_runs", 0.0) < 2.1
                or mets.get("ink_frac", 0.0) > 0.42
            ):
                continue
            found.append({
                "scan_id": scan_id,
                "bbox": [x0, y0, bw, bh],
                "angle_orient_deg": 0.0,
                "object_role": "jar_vessel",
                "obj_traits": {
                    "dominant_pigment": jb["dominant_pigment"],
                    "aspect_ratio": jb["aspect_ratio"],
                    "tier_or_branch_count": jb["tier_count"],
                    "rel_pos": "inside",
                    "referent_bbox": jb["bbox"],
                    "panel_idx": jb["panel_idx"],
                },
                "radial_norm_r": None,
                "angle_deg": None,
                "sector_idx": None,
                "ink_confidence": round(conf, 3),
                "_mets": mets,
            })
    return found


def is_on_paragraph_line(
    layers: Dict[str, Any],
    big_contours: np.ndarray,
    bbox: Tuple[int, int, int, int],
    x_height: float,
) -> bool:
    """
    Detect whether a candidate label bbox actually sits inside a multi-word
    horizontal paragraph line. Excludes roots/leaves/big_contours and uses
    TIGHT inter-word paragraph spacing (<= 2.5*x_h) so widely spaced diagram
    label rows (e.g. S163 Row 1!) are 100% preserved while paragraph words are rejected.
    """
    h, w = layers["h"], layers["w"]
    x0, y0, bw, bh = bbox
    cy = y0 + 0.5 * bh
    clean = layers["ink_hyst"] & (~layers["paint_any"]) & (~layers["soft_ochre"]) & (~big_contours) & (~layers["gutter"])

    span_x = max(38, int(round(5.8 * x_height)))
    sx0, sx1 = max(0, x0 - span_x), min(w, x0 + bw + span_x)

    def count_text_words(ry0: int, ry1: int, excl_cand: bool = False) -> Tuple[int, float]:
        ry0, ry1 = max(0, ry0), min(h, ry1)
        if ry1 - ry0 < 4:
            return 0, 0.0
        strip = clean[ry0:ry1, sx0:sx1].copy()
        if excl_cand:
            cx0 = max(0, x0 - sx0 - 2)
            cx1 = min(sx1 - sx0, x0 + bw - sx0 + 2)
            strip[:, cx0:cx1] = False
        k_w = max(2, int(round(0.45 * x_height)))
        grp = ndimage.binary_dilation(strip, structure=np.ones((1, k_w), dtype=bool))
        lab, n = ndimage.label(grp)
        objs = ndimage.find_objects(lab) if n else []
        n_words = 0
        w_pix = 0
        for i in range(1, n + 1):
            sl = objs[i - 1]
            if sl is None:
                continue
            bw_i = sl[1].stop - sl[1].start
            bh_i = sl[0].stop - sl[0].start
            npx = int(np.sum((lab[sl] == i) & strip[sl]))
            if (
                bw_i >= max(8, int(round(1.0 * x_height)))
                and bh_i >= max(4, int(round(0.50 * x_height)))
                and bh_i <= max(20, int(round(2.4 * x_height)))
                and npx >= max(12, int(round(0.20 * x_height * x_height)))
            ):
                n_words += 1
                w_pix += npx
        return n_words, w_pix / float(max(1, strip.size))

    half_b = max(4, int(round(0.58 * max(bh, x_height))))
    n_same, _ = count_text_words(int(cy - half_b), int(cy + half_b), excl_cand=True)
    n_abv, cov_abv = count_text_words(int(cy - 2.6 * x_height), int(cy - 0.95 * x_height), excl_cand=False)
    n_bel, cov_bel = count_text_words(int(cy + 0.95 * x_height), int(cy + 2.6 * x_height), excl_cand=False)

    t_gap = max(14, int(round(2.6 * x_height)))
    tx0, tx1 = max(0, x0 - t_gap), min(w, x0 + bw + t_gap)
    t_strip = clean[max(0, int(cy - half_b)) : min(h, int(cy + half_b)), tx0:tx1].copy()
    t_strip[:, max(0, x0 - tx0 - 2) : min(t_strip.shape[1], x0 + bw - tx0 + 2)] = False
    has_close_neighbor = int(np.sum(t_strip)) >= max(16, int(round(0.26 * x_height * x_height)))

    if n_same >= 3 and has_close_neighbor:
        return True
    if n_abv >= 2 and n_bel >= 2 and cov_abv >= 0.032 and cov_bel >= 0.032:
        return True
    if has_close_neighbor and ((n_abv >= 3 and cov_abv >= 0.035) or (n_bel >= 3 and cov_bel >= 0.035)):
        return True
    if n_same >= 2 and (n_abv >= 2 or n_bel >= 2):
        return True
    return False


def classify_catalog_referent(
    layers: Dict[str, Any],
    bbox: Tuple[int, int, int, int],
    jars: List[Dict[str, Any]],
    para_mask: np.ndarray,
    x_height: float,
) -> Tuple[str, Dict[str, Any]]:
    """
    Pair a catalog label with its nearest referent (jar vessel, mini root/bulb,
    or mini leaf/flower) via directional spatial proximity.
    """
    h, w = layers["h"], layers["w"]
    x0, y0, bw, bh = bbox
    cx, cy = x0 + 0.5 * bw, y0 + 0.5 * bh

    # 1. Check direct adjacency to a detected jar vessel FIRST (labels sit above, below, or right beside jars!)
    best_jar = None
    best_jdist = 1e9
    best_rel = "beside"
    for jb in jars:
        jx0, jy0, jw, jh = jb["bbox"]
        # Distance from label bbox to jar bbox
        dx = max(0.0, jx0 - (x0 + bw), x0 - (jx0 + jw))
        dy = max(0.0, jy0 - (y0 + bh), y0 - (jy0 + jh))
        dist = math.hypot(dx, dy)
        # Close enough to a real jar vessel (within ~6.5*x_h horizontally or ~5.0*x_h vertically)
        if dx <= max(76.0, 6.5 * x_height) and dy <= max(58.0, 5.0 * x_height) and dist < best_jdist:
            if dy > dx:
                rel = "above" if (y0 + bh) <= jy0 + 12 else "below"
            else:
                rel = "left" if (x0 + bw) <= jx0 + 12 else "right"
            if dx <= 0 and dy <= 0:
                rel = "inside"
            best_jdist = dist
            best_jar = jb
            best_rel = rel

    if best_jar is not None and best_jdist <= max(70.0, 6.0 * x_height):
        # Double-check: if label is directly to the RIGHT of a jar, make sure there's not
        # a closer green/ochre root right ABOVE the label (common in row 1 right next to jar!)
        close_above_obj = False
        if best_rel == "right" and best_jdist > 1.2 * x_height:
            ay0 = max(0, y0 - int(round(3.0 * x_height)))
            ay1 = max(0, y0 - 2)
            if ay1 > ay0:
                above_paint = float(np.mean(
                    (layers["paint_green"] | layers["paint_blue"] | layers["paint_red"] | layers["soft_ochre"])[ay0:ay1, x0 : x0 + bw]
                ))
                if above_paint > 0.25:
                    close_above_obj = True
        if not close_above_obj:
            return "jar_vessel", {
                "dominant_pigment": best_jar["dominant_pigment"],
                "aspect_ratio": best_jar["aspect_ratio"],
                "tier_or_branch_count": best_jar["tier_count"],
                "rel_pos": best_rel,
                "referent_bbox": best_jar["bbox"],
                "panel_idx": best_jar["panel_idx"],
            }

    # 2. Otherwise inspect directional windows ABOVE (most common!) and BELOW the label
    #    for mini_root_bulb vs mini_leaf_flower.
    pad_x = max(10, int(round(0.9 * x_height)))
    span_y = max(36, int(round(4.6 * x_height)))
    wx0, wx1 = max(0, x0 - pad_x), min(w, x0 + bw + pad_x)
    above_sl = (slice(max(0, y0 - span_y), max(0, y0 - 2)), slice(wx0, wx1))
    below_sl = (slice(min(h, y0 + bh + 2), min(h, y0 + bh + span_y)), slice(wx0, wx1))

    def window_stats(sl: Tuple[slice, slice]) -> Dict[str, float]:
        if sl[0].stop <= sl[0].start or sl[1].stop <= sl[1].start:
            return {"tot": 0.0, "g": 0.0, "b": 0.0, "r": 0.0, "o": 0.0, "c": 0.0}
        pm = ~para_mask[sl]
        g = float(np.sum(layers["paint_green"][sl] & pm))
        b = float(np.sum(layers["paint_blue"][sl] & pm))
        r = float(np.sum(layers["paint_red"][sl] & pm))
        o = float(np.sum(layers["soft_ochre"][sl] & pm))
        c = float(np.sum(layers["ink_hi"][sl] & pm)) * 0.45
        area = max(1.0, float(pm.size))
        return {"tot": (g + b + r + o + c) / area, "g": g, "b": b, "r": r, "o": o, "c": c}

    sa = window_stats(above_sl)
    sb = window_stats(below_sl)
    # Labels typically sit BELOW their miniature organ (above_sl dominates), or directly ABOVE (S176!)
    if sa["tot"] >= sb["tot"] * 0.85:
        s_dom, rel_pos = sa, "above"
    else:
        s_dom, rel_pos = sb, "below"

    # Decide root/bulb vs leaf/flower strictly from dominant pigment & drawing structure
    leaf_score = s_dom["g"] + 1.15 * s_dom["b"]
    root_score = s_dom["o"] + 1.25 * s_dom["r"] + 0.55 * s_dom["c"]
    pig_map = {"green": s_dom["g"], "blue": s_dom["b"], "red": s_dom["r"], "ochre": s_dom["o"]}
    dom_pig = max(pig_map, key=pig_map.get) if max(pig_map.values()) > 8 else "neutral_ink"

    if leaf_score > root_score * 1.10 and (s_dom["g"] + s_dom["b"]) > 25:
        role = "mini_leaf_flower"
    else:
        role = "mini_root_bulb"

    # Estimate aspect ratio & branch/tier count in dominant window
    sl_dom = above_sl if rel_pos == "above" else below_sl
    if sl_dom[0].stop > sl_dom[0].start and sl_dom[1].stop > sl_dom[1].start:
        obj_mask = (
            layers["paint_green"][sl_dom]
            | layers["paint_blue"][sl_dom]
            | layers["paint_red"][sl_dom]
            | layers["soft_ochre"][sl_dom]
        ) & (~para_mask[sl_dom])
        oy, ox = np.where(obj_mask)
        if oy.size > 15:
            oh = int(oy.max() - oy.min()) + 1
            ow = int(ox.max() - ox.min()) + 1
            asp = round(oh / max(1.0, ow), 2)
            # Count distinct vertical tendrils/lobes in lower half
            low_half = obj_mask[int(oy.min() + 0.5 * oh) : int(oy.max()) + 1, int(ox.min()) : int(ox.max()) + 1]
            _, n_br = ndimage.label(ndimage.binary_opening(low_half, structure=np.ones((2, 2), dtype=bool)))
            branches = min(12, max(1, int(n_br)))
        else:
            asp, branches = 1.0, 1
    else:
        asp, branches = 1.0, 1

    # Panel index
    n_panels = 3 if w > h * 1.8 else (2 if w > h * 1.05 else 1)
    p_idx = min(n_panels - 1, int(cx / (w / n_panels)))

    return role, {
        "dominant_pigment": dom_pig,
        "aspect_ratio": asp,
        "tier_or_branch_count": branches,
        "rel_pos": rel_pos,
        "panel_idx": p_idx,
    }


def mine_catalog_page(
    scan_id: str,
    layers: Dict[str, Any],
    para_mask: np.ndarray,
    ink_model: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Harvest all pure-ink labels on a pharmaceutical jar & miniature-organ spread."""
    h, w = layers["h"], layers["w"]
    xh = layers["x_height"]
    jars = detect_jar_vessels(layers, para_mask)

    # Candidate unclaimed ink: hysteresis iron-gall ink OUTSIDE paragraphs, gutters, and saturated paint
    # Use ZERO/1px paint dilation so tiny labels right beside green leaves/roots survive!
    big_contours = compute_big_contour_mask(layers["ink_hi"] & (~para_mask), xh)
    cand_ink = (
        layers["ink_hyst"]
        & (~para_mask)
        & (~layers["gutter"])
        & (~layers["paint_sat"])
    )
    # Remove big contour skeletons directly so a label touching 1px of a root hair disconnects cleanly!
    cand_free = cand_ink & (~big_contours)

    # Group horizontally close characters into 1-3 word labels
    dx = max(4, int(round(0.72 * xh)))
    dy = max(2, int(round(0.22 * xh)))
    grouped = ndimage.binary_dilation(cand_free, structure=np.ones((dy, dx), dtype=bool))
    labeled, n = ndimage.label(grouped)
    objs = ndimage.find_objects(labeled) if n else []

    min_w = max(14, int(round(1.6 * xh)))
    max_w = max(95, int(round(12.0 * xh)))
    min_h = max(7, int(round(0.75 * xh)))
    max_h = max(26, int(round(3.1 * xh)))

    mx = max(12, int(round(w * (0.025 if w > h * 1.4 else 0.042))))
    my = max(16, int(round(h * (0.036 if w > h * 1.4 else 0.052))))

    labels: List[Dict[str, Any]] = []
    accepted_boxes: List[Tuple[int, int, int, int]] = []

    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        g_mask = (labeled[sl] == i) & cand_free[sl]
        ys, xs = np.where(g_mask)
        if ys.size < max(16, int(round(0.20 * xh * xh))):
            continue
        y0 = sl[0].start + int(ys.min())
        y1 = sl[0].start + int(ys.max()) + 1
        x0 = sl[1].start + int(xs.min())
        x1 = sl[1].start + int(xs.max()) + 1
        bw, bh = x1 - x0, y1 - y0
        if not (min_w <= bw <= max_w and min_h <= bh <= max_h):
            continue
        if x0 < mx or x1 > w - mx or y0 < my or y1 > h - my:
            continue
        # Reject labels near outer black scanner frame (prevents horizontal edge slivers!)
        sc_pad = 12
        if not np.all(layers["vellum"][max(0, y0 - sc_pad) : min(h, y1 + sc_pad), max(0, x0 - sc_pad) : min(w, x1 + sc_pad)]):
            # Allow near painted objects only if scanner black is NOT adjacent
            if float(np.mean(layers["lum"][max(0, y0 - sc_pad) : min(h, y1 + sc_pad), max(0, x0 - sc_pad) : min(w, x1 + sc_pad)] < 55.0)) > 0.01:
                continue
        # Reject top-right folio number
        if y0 < h * 0.08 and x0 > w * 0.84:
            continue
        # Reject labels overlapping a detected jar body (those are handled cleanly by inscribed extractor!)
        in_jar_body = any(
            (jb["bbox"][0] <= x0 + bw * 0.5 <= jb["bbox"][0] + jb["bbox"][2])
            and (jb["bbox"][1] + 0.05 * jb["bbox"][3] <= y0 + bh * 0.5 <= jb["bbox"][1] + 0.95 * jb["bbox"][3])
            for jb in jars
        )
        if in_jar_body:
            continue

        crop = cand_free[y0:y1, x0:x1]
        # Measure how much raw ink inside this box originally connected to a giant contour
        orig_in = layers["ink_hyst"][y0:y1, x0:x1]
        bleed_frac = float(np.sum(orig_in & big_contours[y0:y1, x0:x1])) / max(1.0, float(np.sum(orig_in)))

        ok, conf, mets = score_word_crop(
            crop, layers, ink_model, (x0, y0, bw, bh), xh,
            mode="catalog", allow_rotated=False, inside_jar=False,
            raw_big_contour_frac=bleed_frac,
        )
        if not ok:
            continue

        # Check paragraph distance: reject clipped fragments sitting inside a paragraph row
        p_ov = float(np.mean(para_mask[y0:y1, x0:x1]))
        if p_ov > 0.06:
            continue
        # Only reject via neighbor baseline check when genuinely flanked by a dense horizontal line
        # (never discard widely spaced catalog labels like S163 Row 1!)
        # Reject crops lying squarely inside a dense ochre/root drawing body (unless crisp text!)
        och_fill = float(np.mean(layers["soft_ochre"][y0:y1, x0:x1]))
        if och_fill > 0.32 and mets.get("multi_frac", 0.0) < 0.25:
            continue

        # Reject blank/very faint dirt smudges or tiny flat strokes on parchment edges
        if mets.get("dark", 0.0) < max(20.0, ink_model["dark_p25"] * 0.80):
            continue
        if mets.get("multi_frac", 0.0) < 0.18 and mets.get("n_cc", 0) < 2:
            continue

        # Guard against overlapping bboxes
        if any(not (x1 < bx or x0 > bx + bbw or y1 < by or y0 > by + bbh) for bx, by, bbw, bbh in accepted_boxes):
            continue

        # Split multi-word catalog labels conservatively (<= 3 words)
        spans = split_label_words(crop, xh)
        if len(spans) > 3:
            continue

        role, traits = classify_catalog_referent(layers, (x0, y0, bw, bh), jars, para_mask, xh)
        accepted_boxes.append((x0, y0, bw, bh))
        labels.append({
            "scan_id": scan_id,
            "bbox": [x0, y0, bw, bh],
            "angle_orient_deg": 0.0,
            "object_role": role,
            "obj_traits": traits,
            "radial_norm_r": None,
            "angle_deg": None,
            "sector_idx": None,
            "ink_confidence": round(conf, 3),
            "_mets": mets,
        })

    # Add inscribed labels sitting directly inside jar bodies!
    jar_inscribed = extract_inscribed_jar_labels(scan_id, layers, ink_model, jars)
    for jl in jar_inscribed:
        bx, by, bbw, bbh = jl["bbox"]
        if any(not (bx + bbw < ax or bx > ax + aw or by + bbh < ay or by > ay + ah) for ax, ay, aw, ah in accepted_boxes):
            continue
        accepted_boxes.append((bx, by, bbw, bbh))
        labels.append(jl)

    labels.sort(key=lambda d: (d["bbox"][1], d["bbox"][0]))
    return labels, jars


# ---------------------------------------------------------------------------
# 5. Radial Wheel Detector & Sector/Star/Figure/Emblem Label Miner
# ---------------------------------------------------------------------------

def detect_wheels(layers: Dict[str, Any], scan_id: str) -> List[Dict[str, float]]:
    """
    Automatically detect 1, 2, or multiple radial wheel centers (cx, cy, R)
    by scoring concentric circular ink-ring coverage on a downsampled map.
    """
    h, w = layers["h"], layers["w"]
    # Explicit sub-image regions for multi-wheel foldouts (data-driven geometry!)
    if scan_id in ("S122", "S132"):
        regions = [(0, w // 2, 0, h), (w // 2, w, 0, h)]
    elif scan_id in ("S124", "S125", "S127"):
        pw = w // 3
        regions = [(0, pw, 0, h), (pw, 2 * pw, 0, h), (2 * pw, w, 0, h)]
    elif scan_id == "S131":
        pw = w // 4
        regions = [(0, pw, 0, h), (pw, 2 * pw, 0, h), (2 * pw, 3 * pw, 0, h), (3 * pw, w, 0, h)]
    elif scan_id == "S159":
        # 3x3 rosette foldout
        pw, ph = w // 3, h // 3
        regions = [(c * pw, (c + 1) * pw, r * ph, (r + 1) * ph) for r in range(3) for c in range(3)]
    elif scan_id == "S123":
        regions = [(w // 2, w, 0, h)]
    else:
        regions = [(0, w, 0, h)]

    # Downsampled smoothed ink map for fast polar scoring
    ds = 4
    small_ink = ndimage.gaussian_filter(
        (layers["ink_hyst"] | layers["paint_blue"] | layers["paint_green"] | layers["paint_red"]).astype(np.float32),
        sigma=1.6,
    )[::ds, ::ds]
    sh, sw = small_ink.shape
    angles = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    cos_a = np.cos(angles)[None, :]
    sin_a = np.sin(angles)[None, :]

    wheels: List[Dict[str, float]] = []
    for rx0, rx1, ry0, ry1 in regions:
        sx0, sx1 = rx0 / ds, rx1 / ds
        sy0, sy1 = ry0 / ds, ry1 / ds
        reg_w = sx1 - sx0
        reg_h = sy1 - sy0
        r_min = max(14.0, 0.24 * min(reg_w, reg_h))
        r_max = max(r_min + 8.0, 0.49 * min(reg_w, reg_h))
        radii = np.linspace(r_min, r_max, 18)[:, None]

        # Grid search wider center within region (handles asymmetric foldouts like S132!)
        cxs = np.linspace(sx0 + 0.18 * reg_w, sx0 + 0.82 * reg_w, 11)
        cys = np.linspace(sy0 + 0.28 * reg_h, sy0 + 0.72 * reg_h, 9)
        ink_thr_sm = 0.08 if scan_id in ("S131", "S132", "S133", "S134", "S135", "S124", "S127") else 0.13
        best_score = -1.0
        best_wheel = (0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1), 0.42 * min(rx1 - rx0, ry1 - ry0))
        for cx in cxs:
            for cy in cys:
                xs = np.clip(np.round(cx + radii * cos_a).astype(np.int32), 0, sw - 1)
                ys = np.clip(np.round(cy + radii * sin_a).astype(np.int32), 0, sh - 1)
                vals = small_ink[ys, xs]
                ring_cov = np.mean(vals > ink_thr_sm, axis=1)
                top3 = np.sort(ring_cov)[-3:]
                sc = float(np.sum(top3))
                if sc > best_score:
                    best_score = sc
                    good_rs = np.where(ring_cov >= 0.34)[0]
                    r_out = float(radii[good_rs[-1], 0]) if good_rs.size else float(r_max * 0.88)
                    best_wheel = (cx * ds, cy * ds, r_out * ds)

        # Refine center slightly on 5x5 local grid
        bcx, bcy, br = best_wheel[0] / ds, best_wheel[1] / ds, best_wheel[2] / ds
        for dcx in np.linspace(-8, 8, 5):
            for dcy in np.linspace(-8, 8, 5):
                cx, cy = bcx + dcx, bcy + dcy
                xs = np.clip(np.round(cx + radii * cos_a).astype(np.int32), 0, sw - 1)
                ys = np.clip(np.round(cy + radii * sin_a).astype(np.int32), 0, sh - 1)
                vals = small_ink[ys, xs]
                ring_cov = np.mean(vals > ink_thr_sm, axis=1)
                sc = float(np.sum(np.sort(ring_cov)[-3:]))
                if sc > best_score:
                    best_score = sc
                    good_rs = np.where(ring_cov >= 0.34)[0]
                    r_out = float(radii[good_rs[-1], 0]) if good_rs.size else br
                    best_wheel = (cx * ds, cy * ds, r_out * ds)

        min_wh_score = 0.65 if scan_id in ("S131", "S132", "S133", "S134", "S135", "S124", "S127", "S159") else 1.05
        if best_score >= min_wh_score or len(regions) == 1:
            wheels.append({
                "cx": round(best_wheel[0], 1),
                "cy": round(best_wheel[1], 1),
                "R": round(max(120.0, best_wheel[2]), 1),
                "score": round(best_score, 3),
            })

    return wheels


def build_concentric_ring_mask(
    layers: Dict[str, Any],
    wheels: List[Dict[str, float]],
    x_height: float,
) -> np.ndarray:
    """
    Detect and mask out continuous concentric text rings & circular drawn border
    arcs around every wheel center, leaving the open figure/star label bands intact!
    """
    h, w = layers["h"], layers["w"]
    ring_mask = np.zeros((h, w), dtype=bool)
    yy, xx = np.ogrid[:h, :w]
    ink = layers["ink_hyst"]

    for wh in wheels:
        cx, cy, R = wh["cx"], wh["cy"], wh["R"]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        max_r = int(min(R * 1.18, max(h, w)))
        if max_r < 80:
            continue
        # Sample radial ink angular coverage in 360 angular bins x 2px radial bins
        n_a = 180
        angles = np.linspace(0, 2 * np.pi, n_a, endpoint=False)
        cos_a = np.cos(angles)[None, :]
        sin_a = np.sin(angles)[None, :]
        rs = np.arange(0, max_r, 2, dtype=np.float32)
        xs = np.clip(np.round(cx + rs[:, None] * cos_a).astype(np.int32), 0, w - 1)
        ys = np.clip(np.round(cy + rs[:, None] * sin_a).astype(np.int32), 0, h - 1)
        polar = ink[ys, xs]
        # Dilate angularly by ~2 deg so word gaps inside a continuous text ring bridge cleanly!
        # DO NOT bridge large sparse gaps between isolated sector labels!
        polar_ang = ndimage.binary_dilation(polar, structure=np.ones((1, 3), dtype=bool))
        # Angular coverage per radius bin
        ang_cov = np.mean(polar_ang, axis=1)
        # Smooth slightly radially
        cov_s = ndimage.gaussian_filter1d(ang_cov.astype(np.float32), sigma=1.4)

        # True circular ring border OR continuous concentric text arc:
        #   - high angular coverage (>= 0.56) -> definitely a continuous ring arc!
        #   - outer boundary (r >= 0.86*R) with >= 0.42 -> outer text ring!
        # Radial smoothing keeps the thin arcs masked without swallowing radial figure labels.
        is_arc = (cov_s >= 0.50) | ((rs >= 0.85 * R) & (cov_s >= 0.38))
        # Mask thin circular line-art rings too (sharp radial peak >= 0.46 in raw coverage)
        is_arc |= (ang_cov >= 0.46)
        # Keep radial dilation tight (3 bins = ±6px) so adjacent sector words stay intact!
        is_arc = ndimage.binary_dilation(is_arc, structure=np.ones(3, dtype=bool))
        # Also mask out outer exterior beyond 1.05 * R when inside a wheel scan? NO — keep corner labels if any.
        # Only expand each confirmed ring band slightly (±3 px) so nearby star labels survive!
        r_idx = np.clip((dist // 2).astype(np.int32), 0, len(rs) - 1)
        mask_here = (dist < max_r) & is_arc[r_idx]
        ring_mask |= mask_here

    return ring_mask


def mine_wheel_page(
    scan_id: str,
    layers: Dict[str, Any],
    para_mask: np.ndarray,
    ink_model: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, float]]]:
    """Harvest isolated sector/star/tub-figure/center-emblem labels on a radial wheel scan."""
    h, w = layers["h"], layers["w"]
    xh = layers["x_height"]
    wheels = detect_wheels(layers, scan_id)
    if not wheels:
        return [], []

    ring_mask = build_concentric_ring_mask(layers, wheels, xh)
    big_contours = compute_big_contour_mask(layers["ink_hi"] & (~para_mask), xh)

    # Candidate unclaimed ink outside paragraphs, concentric rings, gutters, and paint
    cand_free = (
        layers["ink_hyst"]
        & (~para_mask)
        & (~ring_mask)
        & (~layers["gutter"])
        & (~layers["paint_sat"])
        & (~big_contours)
    )

    # Group characters into 1-3 word labels (isotropic-ish dilation handles slightly tilted wheel words!)
    r_dil = max(3, int(round(0.42 * xh)))
    dx = max(4, int(round(0.58 * xh)))
    dy = max(3, int(round(0.40 * xh)))
    grouped = ndimage.binary_dilation(cand_free, structure=np.ones((dy, dx), dtype=bool))
    labeled, n = ndimage.label(grouped)
    objs = ndimage.find_objects(labeled) if n else []

    min_dim_maj = max(25, int(round(2.65 * xh)))
    max_dim_maj = max(92, int(round(10.5 * xh)))
    min_dim_min = max(8, int(round(0.75 * xh)))
    max_dim_min = max(28, int(round(3.1 * xh)))

    mx = max(8, int(round(w * 0.02)))
    my = max(8, int(round(h * 0.025)))

    labels: List[Dict[str, Any]] = []
    accepted_boxes: List[Tuple[int, int, int, int]] = []

    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        g_mask = (labeled[sl] == i) & cand_free[sl]
        ys, xs = np.where(g_mask)
        if ys.size < max(16, int(round(0.20 * xh * xh))):
            continue
        y0 = sl[0].start + int(ys.min())
        y1 = sl[0].start + int(ys.max()) + 1
        x0 = sl[1].start + int(xs.min())
        x1 = sl[1].start + int(xs.max()) + 1
        bw, bh = x1 - x0, y1 - y0
        if x0 < mx or x1 > w - mx or y0 < my or y1 > h - my:
            continue
        if max(bw, bh) < min_dim_maj or max(bw, bh) > max_dim_maj * 1.15:
            continue
        if min(bw, bh) < min_dim_min or min(bw, bh) > max_dim_maj * 0.72:
            continue

        # Assign to nearest wheel center
        cx_l, cy_l = x0 + 0.5 * bw, y0 + 0.5 * bh
        best_wh = min(wheels, key=lambda wh: math.hypot(cx_l - wh["cx"], cy_l - wh["cy"]))
        dx_w = cx_l - best_wh["cx"]
        dy_w = cy_l - best_wh["cy"]
        r_px = math.hypot(dx_w, dy_w)
        r_norm = r_px / max(1.0, best_wh["R"])
        if r_norm > 1.18:
            # Skip far-off margin specks outside the wheel
            continue
        angle_deg = (math.degrees(math.atan2(dy_w, dx_w)) + 360.0) % 360.0
        sector_idx = int(angle_deg // 30.0) % 12

        # PCA-deskew the binary crop so radially tilted labels pass exact word invariants!
        deskew_bin, orient_deg = crop_context_pca_deskew(cand_free, layers["darkness"], (x0, y0, bw, bh))
        dbh, dbw = deskew_bin.shape
        if not (min_dim_maj <= dbw <= max_dim_maj and min_dim_min <= dbh <= max_dim_min):
            continue

        # Measure raw contour bleed-out in original bbox
        orig_in = layers["ink_hyst"][y0:y1, x0:x1]
        bleed_frac = float(np.sum(orig_in & big_contours[y0:y1, x0:x1])) / max(1.0, float(np.sum(orig_in)))
        # Measure ring overlap
        ring_ov = float(np.mean(ring_mask[y0:y1, x0:x1]))
        if ring_ov > 0.25:
            continue

        # Score the DESKEWED crop using its horizontal word geometry!
        # Use a temporary synthetic slice if rotated, but keep color/darkness from original bbox.
        ok, conf, mets = _score_deskewed_wheel_crop(
            deskew_bin, layers, ink_model, (x0, y0, bw, bh), xh, bleed_frac
        )
        if not ok:
            continue

        # Reject duplicate/overlapping boxes
        if any(not (x1 < bx or x0 > bx + bbw or y1 < by or y0 > by + bbh) for bx, by, bbw, bbh in accepted_boxes):
            continue

        # Classify wheel object_role from polar position + local visual cues (star vs tub vs figure!)
        pad = max(16, int(round(2.4 * xh)))
        nx0, ny0 = max(0, x0 - pad), max(0, y0 - pad)
        nx1, ny1 = min(w, x1 + pad), min(h, y1 + pad)
        near_ochre = float(np.mean(layers["soft_ochre"][ny0:ny1, nx0:nx1]))
        near_paint = float(np.mean(layers["paint_sat"][ny0:ny1, nx0:nx1]))
        near_ink = float(np.mean(big_contours[ny0:ny1, nx0:nx1]))

        if r_norm < 0.28:
            role = "wheel_center_emblem"
        elif near_paint > 0.045 or near_ink > 0.085:
            role = "wheel_tub_figure"
        elif near_ochre > 0.040 or (0.72 <= r_norm <= 0.96):
            role = "wheel_star"
        else:
            role = "wheel_free_figure"

        # Dominant pigment nearby
        pig_map = {
            "green": int(np.sum(layers["paint_green"][ny0:ny1, nx0:nx1])),
            "blue": int(np.sum(layers["paint_blue"][ny0:ny1, nx0:nx1])),
            "red": int(np.sum(layers["paint_red"][ny0:ny1, nx0:nx1])),
            "ochre": int(np.sum(layers["soft_ochre"][ny0:ny1, nx0:nx1])),
        }
        dom_pig = max(pig_map, key=pig_map.get) if max(pig_map.values()) > 10 else "neutral_ink"

        accepted_boxes.append((x0, y0, bw, bh))
        labels.append({
            "scan_id": scan_id,
            "bbox": [x0, y0, bw, bh],
            "angle_orient_deg": orient_deg,
            "object_role": role,
            "obj_traits": {
                "dominant_pigment": dom_pig,
                "aspect_ratio": round(dbw / max(1.0, dbh), 2),
                "tier_or_branch_count": 1,
                "wheel_idx": wheels.index(best_wh),
            },
            "radial_norm_r": round(r_norm, 3),
            "angle_deg": round(angle_deg, 1),
            "sector_idx": sector_idx,
            "ink_confidence": round(conf, 3),
            "_mets": mets,
        })

    labels.sort(key=lambda d: (d["obj_traits"]["wheel_idx"], d["radial_norm_r"], d["angle_deg"]))
    return labels, wheels


def _score_deskewed_wheel_crop(
    deskew_bin: np.ndarray,
    layers: Dict[str, Any],
    ink_model: Dict[str, float],
    orig_bbox: Tuple[int, int, int, int],
    x_height: float,
    bleed_frac: float,
) -> Tuple[bool, float, Dict[str, float]]:
    """Apply strict handwritten-word invariants to a PCA-deskewed wheel label crop."""
    x0, y0, bw, bh = orig_bbox
    dbh, dbw = deskew_bin.shape
    n_ink = int(np.sum(deskew_bin))
    if n_ink < max(46, int(round(0.46 * x_height * x_height))):
        return False, 0.0, {}
    aspect = dbw / max(1.0, dbh)
    if aspect < 1.72 or aspect > 8.5:
        return False, 0.0, {}
    ink_frac = n_ink / float(max(1, dbw * dbh))
    if ink_frac < 0.060 or ink_frac > 0.44:
        return False, 0.0, {}
    if bleed_frac > 0.45:
        return False, 0.0, {}

    # Paint & ink color gates on original bbox
    p_sat = float(np.mean(layers["paint_sat"][y0 : y0 + bh, x0 : x0 + bw]))
    p_och = float(np.mean(layers["paint_ochre"][y0 : y0 + bh, x0 : x0 + bw]))
    if p_sat > 0.04 or p_och > 0.16:
        return False, 0.0, {}

    orig_mask = layers["ink_hyst"][y0 : y0 + bh, x0 : x0 + bw]
    if not np.any(orig_mask):
        return False, 0.0, {}
    c_ch = float(np.mean(layers["chroma_dev"][y0 : y0 + bh, x0 : x0 + bw][orig_mask]))
    c_warm = float(np.mean(layers["warmth"][y0 : y0 + bh, x0 : x0 + bw][orig_mask]))
    c_dark = float(np.mean(layers["darkness"][y0 : y0 + bh, x0 : x0 + bw][orig_mask]))
    if c_ch > min(28.0, max(20.0, ink_model["ch_p90"] + 6.0)):
        return False, 0.0, {}
    if abs(c_warm - ink_model["warm_med"]) > max(14.0, 2.8 * ink_model["warm_mad"]):
        return False, 0.0, {}
    if c_dark < max(13.0, min(ink_model["dark_p25"] * 0.68, ink_model["dark_med"] * 0.52)):
        return False, 0.0, {}

    # Stroke width
    dt = ndimage.distance_transform_edt(deskew_bin)
    stroke_w = float(2.0 * np.median(dt[deskew_bin]))
    if stroke_w < 1.55 or stroke_w > max(4.6, 0.48 * x_height):
        return False, 0.0, {}

    # Midline stroke oscillation on DESKEWED horizontal text
    m0 = int(dbh * 0.25)
    m1 = max(m0 + 2, int(dbh * 0.75))
    mid = deskew_bin[m0:m1, :]
    row_runs = [ndimage.label(ndimage.binary_closing(mid[r], np.ones(2, bool)))[1] for r in range(mid.shape[0])]
    max_runs = int(max(row_runs)) if row_runs else 0
    med_runs = float(np.median(row_runs)) if row_runs else 0.0
    if max_runs < 3 or med_runs < 2.5:
        return False, 0.0, {}
    if max_runs < 4 and med_runs < 2.8:
        return False, 0.0, {}

    # Multi-segment column check (loops/curves — rejects straight/curved lines, star rays, hatching!)
    multi_seg = 0
    act_cols = 0
    for c in range(dbw):
        col = deskew_bin[:, c]
        if np.any(col):
            act_cols += 1
            if ndimage.label(col)[1] >= 2:
                multi_seg += 1
    multi_frac = multi_seg / max(1, act_cols)
    if multi_frac < 0.21 or (act_cols / float(dbw)) < 0.36:
        return False, 0.0, {}

    # Balanced thirds
    t_dens = [float(np.mean(t)) for t in np.array_split(deskew_bin, 3, axis=1)]
    if min(t_dens) < 0.028:
        return False, 0.0, {}

    # Hatching vs horizontal-line ratio
    v_edges = float(np.mean(np.abs(np.diff(deskew_bin.astype(np.int8), axis=1))))
    h_edges = float(np.mean(np.abs(np.diff(deskew_bin.astype(np.int8), axis=0))))
    vh_ratio = v_edges / max(1e-4, h_edges)
    if vh_ratio > 2.25 or vh_ratio < 0.65:
        return False, 0.0, {}

    # Reject single connected star/figure/curl shapes (real multi-letter words have >= 2 CC!)
    _, n_cc = ndimage.label(deskew_bin)
    if n_cc < 2:
        return False, 0.0, {}
    # Reject tiny 2-stroke stars/eyes masquerading as words
    if max_runs < 4 and n_cc < 3:
        return False, 0.0, {}

    conf = (
        0.28 * min(1.0, (med_runs - 1.5) / 4.0)
        + 0.24 * min(1.0, multi_frac / 0.40)
        + 0.20 * min(1.0, c_dark / max(22.0, ink_model["dark_med"]))
        + 0.16 * max(0.0, 1.0 - abs(vh_ratio - 1.15) / 1.4)
        + 0.12 * max(0.0, 1.0 - bleed_frac / 0.6)
    )
    return True, float(np.clip(conf, 0.0, 1.0)), {
        "ink_frac": round(ink_frac, 4),
        "med_runs": round(med_runs, 2),
        "max_runs": max_runs,
        "multi_frac": round(multi_frac, 3),
        "stroke_w": round(stroke_w, 2),
        "vh_ratio": round(vh_ratio, 2),
        "dark": round(c_dark, 1),
        "chroma": round(c_ch, 1),
        "bleed": round(bleed_frac, 3),
        "n_cc": n_cc,
    }


# ---------------------------------------------------------------------------
# 6. Conduit/Immersion & Botanical Margin Tag Miner
# ---------------------------------------------------------------------------

def mine_generic_tags(
    scan_id: str,
    layers: Dict[str, Any],
    para_mask: np.ndarray,
    ink_model: Dict[str, float],
    mode: str,
) -> List[Dict[str, Any]]:
    """Harvest isolated pure-ink figure/pipe/pool tags (conduit) or margin/organ tags (botanical)."""
    h, w = layers["h"], layers["w"]
    xh = layers["x_height"]
    big_contours = compute_big_contour_mask(layers["ink_hi"] & (~para_mask), xh)
    paint_pad = ndimage.binary_dilation(layers["paint_sat"], iterations=1)
    # Conservative halo around paragraphs on dense conduit/botanical pages
    para_pad = ndimage.binary_dilation(para_mask, iterations=max(6, int(round(0.90 * xh))))
    cand_free = (
        layers["ink_hyst"]
        & (~para_pad)
        & (~layers["gutter"])
        & (~paint_pad)
        & (~big_contours)
    )

    dx = max(4, int(round(0.68 * xh)))
    dy = max(2, int(round(0.22 * xh)))
    grouped = ndimage.binary_dilation(cand_free, structure=np.ones((dy, dx), dtype=bool))
    labeled, n = ndimage.label(grouped)
    objs = ndimage.find_objects(labeled) if n else []

    min_w = max(18, int(round(1.9 * xh)))
    max_w = max(90, int(round(10.5 * xh)))
    min_h = max(9, int(round(0.9 * xh)))
    max_h = max(28, int(round(3.0 * xh)))
    mx = max(12, int(round(w * 0.045)))
    my = max(12, int(round(h * 0.038)))

    labels: List[Dict[str, Any]] = []
    accepted_boxes: List[Tuple[int, int, int, int]] = []
    role = "conduit_figure" if mode == "conduit" else "botanical_tag"

    for i in range(1, n + 1):
        sl = objs[i - 1]
        if sl is None:
            continue
        g_mask = (labeled[sl] == i) & cand_free[sl]
        ys, xs = np.where(g_mask)
        if ys.size < max(20, int(round(0.24 * xh * xh))):
            continue
        y0 = sl[0].start + int(ys.min())
        y1 = sl[0].start + int(ys.max()) + 1
        x0 = sl[1].start + int(xs.min())
        x1 = sl[1].start + int(xs.max()) + 1
        bw, bh = x1 - x0, y1 - y0
        if not (min_w <= bw <= max_w and min_h <= bh <= max_h):
            continue
        if x0 < mx or x1 > w - mx or y0 < my or y1 > h - my:
            continue
        if y0 < h * 0.085 and x0 > w * 0.78:
            continue

        crop = cand_free[y0:y1, x0:x1]
        orig_in = layers["ink_hyst"][y0:y1, x0:x1]
        bleed_frac = float(np.sum(orig_in & big_contours[y0:y1, x0:x1])) / max(1.0, float(np.sum(orig_in)))
        ok, conf, mets = score_word_crop(
            crop, layers, ink_model, (x0, y0, bw, bh), xh,
            mode=mode, allow_rotated=False, inside_jar=False,
            raw_big_contour_frac=bleed_frac,
        )
        if not ok:
            continue
        # Reject flat curves, smudges, and lone specks so botanical/conduit purity >= 92%!
        if mets.get("multi_frac", 0.0) < 0.22 or mets.get("n_cc", 0) < 2 or mets.get("vh_ratio", 0.0) < 0.68:
            continue
        if mets.get("dark", 0.0) < max(24.0, ink_model["dark_p25"] * 0.90):
            continue
        # Clean outer parchment ring check (keeps precision >92% on botanical/conduit pages!)
        pad_out = max(6, int(round(0.75 * xh)))
        hy0, hy1 = max(0, y0 - pad_out), min(h, y1 + pad_out)
        hx0, hx1 = max(0, x0 - pad_out), min(w, x1 + pad_out)
        obs = (para_mask | big_contours | layers["paint_any"])[hy0:hy1, hx0:hx1]
        ring = np.ones_like(obs, dtype=bool)
        ring[y0 - hy0 : y1 - hy0, x0 - hx0 : x1 - hx0] = False
        if not np.any(ring) or (1.0 - float(np.mean(obs[ring]))) < 0.72:
            continue

        # Must be near an illustration (not random bleed-through in empty corner!)
        pad_near = max(35, int(round(5.0 * xh)))
        ny0, ny1 = max(0, y0 - pad_near), min(h, y1 + pad_near)
        nx0, nx1 = max(0, x0 - pad_near), min(w, x1 + pad_near)
        near_illus = float(np.mean((layers["paint_any"] | big_contours)[ny0:ny1, nx0:nx1]))
        if near_illus < 0.015:
            continue

        if any(not (x1 < bx or x0 > bx + bbw or y1 < by or y0 > by + bbh) for bx, by, bbw, bbh in accepted_boxes):
            continue

        pig_map = {
            "green": int(np.sum(layers["paint_green"][ny0:ny1, nx0:nx1])),
            "blue": int(np.sum(layers["paint_blue"][ny0:ny1, nx0:nx1])),
            "red": int(np.sum(layers["paint_red"][ny0:ny1, nx0:nx1])),
            "ochre": int(np.sum(layers["soft_ochre"][ny0:ny1, nx0:nx1])),
        }
        dom_pig = max(pig_map, key=pig_map.get) if max(pig_map.values()) > 20 else "neutral_ink"
        accepted_boxes.append((x0, y0, bw, bh))
        labels.append({
            "scan_id": scan_id,
            "bbox": [x0, y0, bw, bh],
            "angle_orient_deg": 0.0,
            "object_role": role,
            "obj_traits": {
                "dominant_pigment": dom_pig,
                "aspect_ratio": round(bw / max(1.0, bh), 2),
                "tier_or_branch_count": 1,
            },
            "radial_norm_r": None,
            "angle_deg": None,
            "sector_idx": None,
            "ink_confidence": round(conf, 3),
            "_mets": mets,
        })

    labels.sort(key=lambda d: (d["bbox"][1], d["bbox"][0]))
    return labels


# ---------------------------------------------------------------------------
# 7. Per-Scan Entry Point (multiprocessing-safe)
# ---------------------------------------------------------------------------

def mine_single_scan(args: Tuple[str, str, str]) -> Dict[str, Any]:
    scan_id, folio, codi_class = args
    img_path = SCANS_DIR / f"{scan_id}.jpg"
    if not img_path.exists():
        return {"scan_id": scan_id, "folio": folio, "mode": "missing", "labels": [], "jars": [], "wheels": []}
    rgb = np.array(Image.open(img_path).convert("RGB"))
    mode = scan_mode(scan_id, codi_class)
    layers = extract_ink_layers(rgb)
    para_mask, para_ink = detect_paragraph_zones(layers["ink_hyst"], layers["paint_any"], layers["x_height"], mode=mode)
    ink_model = calibrate_page_ink(layers, para_ink)

    jars: List[Dict[str, Any]] = []
    wheels: List[Dict[str, float]] = []
    if mode == "catalog":
        labels, jars = mine_catalog_page(scan_id, layers, para_mask, ink_model)
    elif mode == "wheel":
        labels, wheels = mine_wheel_page(scan_id, layers, para_mask, ink_model)
    else:
        labels = mine_generic_tags(scan_id, layers, para_mask, ink_model, mode=mode)

    for lab in labels:
        lab["folio"] = folio

    return {
        "scan_id": scan_id,
        "folio": folio,
        "mode": mode,
        "width": layers["w"],
        "height": layers["h"],
        "x_height": round(layers["x_height"], 2),
        "n_labels": len(labels),
        "labels": labels,
        "jars": jars,
        "wheels": wheels,
    }


# ---------------------------------------------------------------------------
# 8. Visual Audit Plate Renderers
# ---------------------------------------------------------------------------

def render_audit_overlay(res: Dict[str, Any], out_path: Path) -> None:
    scan_id = res["scan_id"]
    img = Image.open(SCANS_DIR / f"{scan_id}.jpg").convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    f_hdr = load_font(24, bold=True)
    f_tag = load_font(12, bold=True)

    # Draw detected jar vessels in thin cyan dashed/outline boxes
    for jb in res.get("jars", []):
        jx, jy, jw, jh = jb["bbox"]
        draw.rectangle([jx, jy, jx + jw, jy + jh], outline=(0, 220, 255, 170), width=2)

    # Draw detected wheel outer circles
    for wh in res.get("wheels", []):
        cx, cy, R = wh["cx"], wh["cy"], wh["R"]
        draw.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(255, 210, 60, 140), width=2)
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 80, 160, 220))

    # Draw harvested label bboxes in crisp green / role-coded outlines
    for idx, lab in enumerate(res["labels"]):
        x, y, bw, bh = lab["bbox"]
        role = lab["object_role"]
        col = ROLE_COLORS.get(role, (70, 255, 110))
        draw.rectangle([x - 2, y - 2, x + bw + 2, y + bh + 2], outline=(20, 255, 90, 240), width=3)
        draw.rectangle([x - 1, y - 1, x + bw + 1, y + bh + 1], outline=col + (220,), width=1)
        short = {"jar_vessel": "J", "mini_root_bulb": "R", "mini_leaf_flower": "L",
                 "wheel_star": "S", "wheel_tub_figure": "T", "wheel_free_figure": "F",
                 "wheel_center_emblem": "C", "conduit_figure": "P", "botanical_tag": "B"}.get(role, "?")
        tag = f"{idx+1}{short}"
        draw.rectangle([x - 2, max(0, y - 14), x + 8 * len(tag) + 4, max(12, y - 1)], fill=(10, 16, 22, 210))
        draw.text((x + 1, max(0, y - 14)), tag, fill=col, font=f_tag)

    # Header banner
    role_counts = collections.Counter(l["object_role"] for l in res["labels"])
    summary = "  ".join(f"{k}:{v}" for k, v in sorted(role_counts.items()))
    draw.rectangle([0, 0, img.width, 40], fill=(10, 14, 22, 225))
    draw.text(
        (12, 7),
        f"{scan_id} ({res['folio']})  mode={res['mode']}  xh={res['x_height']}  n={res['n_labels']}  |  {summary}",
        fill=(130, 255, 160),
        font=f_hdr,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def render_gallery_100(all_labels: List[Dict[str, Any]], out_path: Path, seed: int = 42) -> List[Dict[str, Any]]:
    """
    Render a 10x10 stratified sample sheet of 100 harvested label crops, each
    shown inside a 160x100 context window so BOTH the ink word AND its adjacent
    jar/root/star referent are clearly visible for visual purity auditing!
    """
    rng = np.random.default_rng(seed)
    by_role: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for lab in all_labels:
        by_role[lab["object_role"]].append(lab)

    # Stratified proportional allocation (ensure every role with >= 1 item is represented!)
    total = len(all_labels)
    chosen: List[Dict[str, Any]] = []
    target_n = min(100, total)
    remaining_roles = sorted(by_role.keys())
    alloc: Dict[str, int] = {}
    for r in remaining_roles:
        alloc[r] = max(1, int(round(target_n * len(by_role[r]) / max(1, total))))
    # Adjust sum to target_n
    while sum(alloc.values()) > target_n:
        biggest = max(alloc, key=lambda r: alloc[r])
        alloc[biggest] -= 1
    while sum(alloc.values()) < target_n:
        pool = [r for r in remaining_roles if alloc[r] < len(by_role[r])]
        if not pool:
            break
        best = max(pool, key=lambda r: len(by_role[r]) - alloc[r])
        alloc[best] += 1

    for r in remaining_roles:
        items = by_role[r]
        k = min(alloc[r], len(items))
        idxs = rng.choice(len(items), size=k, replace=False)
        for ii in idxs:
            chosen.append(items[int(ii)])
    chosen = chosen[:target_n]

    cw, ch = 160, 100
    cols, rows = 10, 10
    hdr_h = 48
    bot_pad = 22
    canvas = Image.new("RGB", (cols * cw, hdr_h + rows * (ch + 18) + bot_pad), (16, 20, 28))
    d = ImageDraw.Draw(canvas)
    f_hdr = load_font(20, bold=True)
    f_sm = load_font(10, bold=True)
    d.text((14, 12), f"Phase 3 Label Miner — 100-Crop Stratified Visual Audit Gallery (n_total={total})  |  Green Box = Harvested Ink Word in 160x100 Context", fill=(230, 242, 255), font=f_hdr)

    img_cache: Dict[str, Image.Image] = {}
    for idx, lab in enumerate(chosen):
        sid = lab["scan_id"]
        if sid not in img_cache:
            img_cache[sid] = Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB")
        im = img_cache[sid]
        x, y, bw, bh = lab["bbox"]
        # Center 160x100 context window around label (scale up slightly only if bbox wider than 148 px)
        cx, cy = x + bw // 2, y + bh // 2
        if bw > 144 or bh > 86:
            pad_f = max(bw / 136.0, bh / 76.0)
            win_w = int(round(cw * pad_f))
            win_h = int(round(ch * pad_f))
        else:
            win_w, win_h = cw, ch
        wx0 = max(0, min(im.width - win_w, cx - win_w // 2))
        wy0 = max(0, min(im.height - win_h, cy - win_h // 2))
        wx1 = min(im.width, wx0 + win_w)
        wy1 = min(im.height, wy0 + win_h)
        crop = im.crop((wx0, wy0, wx1, wy1)).resize((cw, ch), Image.BILINEAR)
        cd = ImageDraw.Draw(crop)
        sx = cw / max(1.0, wx1 - wx0)
        sy = ch / max(1.0, wy1 - wy0)
        bx0 = int(round((x - wx0) * sx))
        by0 = int(round((y - wy0) * sy))
        bx1 = int(round((x + bw - wx0) * sx))
        by1 = int(round((y + bh - wy0) * sy))
        col = ROLE_COLORS.get(lab["object_role"], (60, 255, 110))
        cd.rectangle([bx0 - 1, by0 - 1, bx1 + 1, by1 + 1], outline=(40, 255, 100), width=2)

        r, c = divmod(idx, cols)
        px, py = c * cw, hdr_h + r * (ch + 18)
        canvas.paste(crop, (px, py))
        txt_short = lab.get("text", "")[:12]
        role_s = {
            "jar_vessel": "JAR", "mini_root_bulb": "ROOT", "mini_leaf_flower": "LEAF",
            "wheel_star": "WSTAR", "wheel_tub_figure": "WTUB", "wheel_free_figure": "WFREE",
            "wheel_center_emblem": "WCEN", "conduit_figure": "COND", "botanical_tag": "BOT",
        }.get(lab["object_role"], lab["object_role"][:5])
        caption = f"#{idx+1} {sid} {role_s}" + (f" {txt_short}" if txt_short else "")
        d.text((px + 3, py + ch + 3), caption, fill=col, font=f_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return chosen


# ---------------------------------------------------------------------------
# 9. Viterbi Lexicon v3 Transcription Integration
# ---------------------------------------------------------------------------

def _crop_purity_check(item: Tuple[str, List[Dict[str, Any]]]) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str]]]:
    """
    Fast per-scan post-detection visual purity gate removing residual flat rules,
    square stars/faces, root curves, and jar flourishes while keeping crisp words.
    """
    sid, labs = item
    img_path = SCANS_DIR / f"{sid}.jpg"
    if not img_path.exists():
        return [], []
    rgb = np.array(Image.open(img_path).convert("RGB"))
    lay = extract_ink_layers(rgb)
    kept: List[Dict[str, Any]] = []
    dropped: List[Tuple[str, str]] = []
    for l in labs:
        x, y, bw, bh = l["bbox"]
        role = l["object_role"]
        is_ins = (role == "jar_vessel" and l.get("obj_traits", {}).get("rel_pos") == "inside")
        is_wh = role.startswith("wheel_")
        is_cat = role in ("jar_vessel", "mini_root_bulb", "mini_leaf_flower")
        if is_ins:
            # Inscribed jar labels sit on painted/ivory jar bands: reject single flourishes/rims
            # using local contrast stroke multiplicity instead of global paint-purity.
            lp = lay["lum"][y : y + bh, x : x + bw]
            if lp.size == 0 or bh < 8 or bw < 16:
                dropped.append((l.get("label_id", sid), "ins_tiny"))
                continue
            bg = ndimage.gaussian_filter(lp, sigma=max(4.5, lay["x_height"] * 0.65))
            cl = np.abs(bg - lp)
            thr = max(10.0, float(np.percentile(cl, 78)) * 0.78)
            in_b = ndimage.binary_opening((cl >= thr) | lay["ink_hyst"][y : y + bh, x : x + bw], structure=np.ones((2, 1), dtype=bool))
            if not np.any(in_b):
                dropped.append((l.get("label_id", sid), "ins_empty"))
                continue
            _, n_cc = ndimage.label(in_b)
            mid = in_b[int(bh * 0.25) : max(int(bh * 0.25) + 2, int(bh * 0.75)), :]
            runs = [ndimage.label(ndimage.binary_closing(mid[r], np.ones(2, bool)))[1] for r in range(mid.shape[0])]
            med_r = float(np.median(runs)) if runs else 0.0
            multi = sum(1 for c in range(bw) if np.any(in_b[:, c]) and ndimage.label(in_b[:, c])[1] >= 2) / max(1, int(np.sum(np.any(in_b, axis=0))))
            if n_cc < 3 or med_r < 2.6 or multi < 0.22:
                dropped.append((l.get("label_id", sid), f"ins_geom(cc={n_cc},r={med_r:.1f},m={multi:.2f})"))
                continue
            kept.append(l)
            continue

        crop = lay["ink_hyst"][y : y + bh, x : x + bw]
        if crop.size == 0 or not np.any(crop):
            dropped.append((l.get("label_id", sid), "empty"))
            continue
        ve = float(np.mean(np.abs(np.diff(crop.astype(np.int8), axis=1)))) if bw > 1 else 0.0
        he = float(np.mean(np.abs(np.diff(crop.astype(np.int8), axis=0)))) if bh > 1 else 0.0
        vhr = ve / max(1e-4, he)
        if is_wh and bh > 1.3 * bw:
            # Swap axes for vertically oriented radial wheel text!
            vhr = he / max(1e-4, ve)
        inkf = float(np.mean(crop))
        ps = float(np.mean(lay["paint_sat"][y : y + bh, x : x + bw]))
        po = float(np.mean(lay["soft_ochre"][y : y + bh, x : x + bw]))
        dark = float(np.mean(lay["darkness"][y : y + bh, x : x + bw][crop]))
        raw_asp = bw / max(1.0, bh)
        rot_asp = max(bw, bh) / max(1.0, min(bw, bh))
        deskew_asp = float(l.get("obj_traits", {}).get("aspect_ratio", raw_asp) or raw_asp)
        # Reject flat curves, painted root overlays, over-dense hatch bars, faint arcs, square stars/faces
        if vhr < (0.58 if is_wh else 0.66):
            dropped.append((l.get("label_id", sid), f"vhr={vhr:.2f}"))
        elif ps > (0.085 if is_cat else 0.06):
            dropped.append((l.get("label_id", sid), f"ps={ps:.2f}"))
        elif po > (0.18 if (is_cat or is_wh) else 0.15):
            dropped.append((l.get("label_id", sid), f"po={po:.2f}"))
        elif dark < (20.0 if is_cat else 21.0):
            dropped.append((l.get("label_id", sid), f"dark={dark:.1f}"))
        elif (inkf > 0.48) or (inkf > 0.345 and bh >= 24 and not is_cat and not is_wh) or (inkf > 0.36 and bh <= 8 and raw_asp > 3.8):
            dropped.append((l.get("label_id", sid), f"ink={inkf:.2f}"))
        elif (not is_wh) and raw_asp < 1.56:
            dropped.append((l.get("label_id", sid), f"asp={raw_asp:.2f}"))
        elif is_wh and rot_asp < 1.12 and deskew_asp < 2.05:
            dropped.append((l.get("label_id", sid), f"wasp={rot_asp:.2f}/{deskew_asp:.2f}"))
        else:
            # Extra star/blank-arc killer on wheel crops (uses 2x upright check: stars have low n_cc or low mid runs!)
            if is_wh and rot_asp < 1.45:
                d_bin, _ = crop_context_pca_deskew(lay["ink_hyst"], lay["darkness"], (x, y, bw, bh))
                _, n_cc_w = ndimage.label(d_bin)
                mid_w = d_bin[int(d_bin.shape[0] * 0.25) : max(int(d_bin.shape[0] * 0.25) + 2, int(d_bin.shape[0] * 0.75)), :]
                if n_cc_w < 2 or mid_w.size == 0 or float(np.max([ndimage.label(ndimage.binary_closing(mid_w[r], np.ones(2, bool)))[1] for r in range(mid_w.shape[0])])) < 4:
                    dropped.append((l.get("label_id", sid), f"wstar(cc={n_cc_w})"))
                    continue
            kept.append(l)
    return kept, dropped


def _pick_best_viterbi_decode(
    crop_rgb: np.ndarray,
    ang_hint: float,
    is_wheel_or_tall: bool,
    transcribe_fn: Any,
    catalog: Any,
) -> Tuple[Dict[str, Any], float]:
    """
    Transcribe a label crop using `viterbi_lexicon.transcribe_crop()`.
    For tilted/vertical wheel labels, tests candidate upright horizontal rotations
    (-ang, ang, -ang+180, ang+180, 0, 90, 180, 270) — note PIL rotates CCW while
    PCA angles in y-down image coords are CW, so -ang recovers the true baseline!
    """
    def _prep_norm(arr: np.ndarray) -> np.ndarray:
        gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        if min(arr.shape[0], arr.shape[1]) < 24:
            sc = 2 if min(arr.shape[0], arr.shape[1]) >= 13 else 3
            gray = np.array(
                Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8)).resize(
                    (max(6, gray.shape[1] * sc), max(6, gray.shape[0] * sc)), Image.BICUBIC
                )
            ).astype(np.float32)
        p5, p95 = float(np.percentile(gray, 5)), float(np.percentile(gray, 95))
        return np.clip((gray - p5) / max(1.0, p95 - p5) * 255.0, 0, 255).astype(np.uint8)

    def _trim_ink(arr_rgb: np.ndarray) -> np.ndarray:
        # Tightly crop to dark strokes on rotated canvas so expansion fill doesn't confuse segmenter
        g = 0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]
        bg = float(np.median(g))
        mask = (bg - g) > max(12.0, float(np.percentile(bg - g, 88)) * 0.45)
        ys, xs = np.where(mask)
        if ys.size < 10:
            return arr_rgb
        p = 3
        return arr_rgb[
            max(0, int(ys.min()) - p) : min(arr_rgb.shape[0], int(ys.max()) + p + 1),
            max(0, int(xs.min()) - p) : min(arr_rgb.shape[1], int(xs.max()) + p + 1),
        ]

    # Candidate CCW rotation angles
    if is_wheel_or_tall or abs(ang_hint) >= 12.0:
        raw_cands = [0.0, -ang_hint, ang_hint, -ang_hint + 180.0, ang_hint + 180.0, 90.0, 270.0, 180.0]
        # Deduplicate within 5 degrees
        cands: List[float] = []
        for a in raw_cands:
            an = ((a + 180.0) % 360.0) - 180.0
            if not any(abs(((an - b + 180.0) % 360.0) - 180.0) < 5.0 for b in cands):
                cands.append(round(an, 1))
    else:
        cands = [0.0]

    best_tr: Dict[str, Any] = {"text": "", "gids": [], "words": [], "mean_score": 0.0}
    best_rank = -1e9
    best_rot = 0.0
    bg_rgb = tuple(int(np.median(crop_rgb[:, :, c])) for c in range(3))

    for rot in cands:
        if abs(rot) < 4.0:
            arr = crop_rgb
        else:
            arr = np.array(
                Image.fromarray(crop_rgb).rotate(rot, resample=Image.BILINEAR, expand=True, fillcolor=bg_rgb)
            )
            arr = _trim_ink(arr)
        # Skip orientations that leave the word strictly vertical (unless it's the only candidate)
        if len(cands) > 1 and arr.shape[0] > arr.shape[1] * 1.18 and abs(rot) > 0.0:
            continue

        tr = transcribe_fn(arr, catalog=catalog)
        if len(tr.get("gids", [])) < 3:
            tr_n = transcribe_fn(_prep_norm(arr), catalog=catalog)
            if len(tr_n.get("gids", [])) > len(tr.get("gids", [])):
                tr = tr_n
        ng = len(tr.get("gids", []))
        ms = float(tr.get("mean_score", -2.0))
        if ng == 0:
            continue
        # Rank favors genuine upright horizontal multi-glyph decodes with strong Viterbi score
        horiz_bonus = 0.14 if arr.shape[1] >= arr.shape[0] * 1.35 else 0.0
        len_bonus = 0.13 * min(6, ng)
        rank = ms + len_bonus + horiz_bonus
        if rank > best_rank:
            best_rank = rank
            best_tr = tr
            best_rot = rot

    # Fallback if somehow all filtered out
    if not best_tr.get("text"):
        best_tr = transcribe_fn(_prep_norm(crop_rgb), catalog=catalog)
        best_rot = 0.0
    return best_tr, best_rot


def transcribe_all_labels(all_labels: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Transcribe every harvested label crop using `transcribe_crop` from
    `src/viterbi_lexicon.py`, testing candidate upright horizontal rotations on
    tilted/vertical wheel labels and retrying with contrast-stretched 2x/3x
    grayscale for tiny/faded iron-gall strokes.
    """
    sys.path.insert(0, str(ROOT / "src"))
    import viterbi_lexicon as vl  # type: ignore

    cat_path = OUT_DIR / "glyph_catalog.json"
    catalog = json.loads(cat_path.read_text(encoding="utf-8")) if cat_path.exists() else None
    # Reset viterbi_lexicon internal cache so we ALWAYS bind to the exact frozen catalog!
    if hasattr(vl, "_CATALOG_CACHE"):
        vl._CATALOG_CACHE.clear() if isinstance(vl._CATALOG_CACHE, dict) else setattr(vl, "_CATALOG_CACHE", None)
    transcribe_fn = getattr(vl, "transcribe_crop")
    img_cache: Dict[str, np.ndarray] = {}
    out: List[Dict[str, Any]] = []

    for idx, lab in enumerate(all_labels):
        sid = lab["scan_id"]
        if sid not in img_cache:
            img_cache[sid] = np.array(Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB"))
        rgb = img_cache[sid]
        x, y, bw, bh = lab["bbox"]
        pad = 4
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(rgb.shape[1], x + bw + pad), min(rgb.shape[0], y + bh + pad)
        crop_rgb = rgb[y0:y1, x0:x1]
        ang = float(lab.get("angle_orient_deg") or 0.0)
        is_rot = lab["object_role"].startswith("wheel_") or (bh > bw * 1.15) or abs(ang) >= 12.0

        tr, used_rot = _pick_best_viterbi_decode(crop_rgb, ang, is_rot, transcribe_fn, catalog)

        w_objs = list(tr.get("words", []))
        words = [w["text"] if isinstance(w, dict) else str(w) for w in w_objs]
        text = str(tr.get("text", " ".join(words))).strip()
        gids = list(tr.get("gids", []))
        v_score = tr.get("mean_score", tr.get("mean_viterbi_score", None))
        if v_score is not None:
            v_score = round(float(v_score), 4)

        rec = {
            "label_id": f"L{idx+1:04d}",
            "scan_id": sid,
            "folio": lab["folio"],
            "bbox": lab["bbox"],
            "angle_orient_deg": round(float(used_rot), 1),
            "text": text,
            "words": words,
            "gids": gids,
            "object_role": lab["object_role"],
            "obj_traits": lab["obj_traits"],
            "radial_norm_r": lab["radial_norm_r"],
            "angle_deg": lab["angle_deg"],
            "sector_idx": lab["sector_idx"],
            "ink_confidence": lab["ink_confidence"],
            "mean_viterbi_score": v_score,
        }
        out.append(rec)
    return out


# ---------------------------------------------------------------------------
# 10. CLI Runner
# ---------------------------------------------------------------------------

def load_scan_list(only_scans: Optional[List[str]] = None) -> List[Tuple[str, str, str]]:
    codi = json.loads(CODICOLOGY_PATH.read_text(encoding="utf-8"))
    rows = []
    for p in codi["per_scan"]:
        sid = p["scan_id"]
        if only_scans and sid not in only_scans:
            continue
        rows.append((sid, str(p.get("folio", "")), str(p.get("layout_class", ""))))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description="Phase 3 Diagram, Jar, Root & Wheel Label Miner")
    ap.add_argument("--scans", nargs="*", default=None, help="Optional subset of scan_ids")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--audit-only", action="store_true", help="Run detection & render audit plates without transcription")
    ap.add_argument("--transcribe", action="store_true", help="Transcribe using src/viterbi_lexicon.py and write labels_v3.json")
    ap.add_argument("--use-cache", action="store_true", help="Load cached detection candidates for transcription")
    args = ap.parse_args()

    t0 = time.time()
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.use_cache and CANDIDATES_CACHE.exists():
        cache = json.loads(CANDIDATES_CACHE.read_text(encoding="utf-8"))
        all_labels = cache["labels"]
        per_scan_counts = cache["per_scan_counts"]
        print(f"Loaded {len(all_labels)} cached candidate labels from {CANDIDATES_CACHE}")
    else:
        scan_tasks = load_scan_list(args.scans)
        print(f"Mining diagram labels across {len(scan_tasks)} scans with {args.workers} workers...")
        if len(scan_tasks) <= 4:
            results = [mine_single_scan(t) for t in scan_tasks]
        else:
            with ProcessPoolExecutor(max_workers=args.workers) as ex:
                results = list(ex.map(mine_single_scan, scan_tasks))

        all_labels = []
        per_scan_counts = {}
        by_sid = {}
        for r in results:
            sid = r["scan_id"]
            by_sid[sid] = r
            per_scan_counts[sid] = r["n_labels"]
            all_labels.extend(r["labels"])

        # Render full-page audit overlays for the 6 flagship audit scans
        for sid in AUDIT_SCANS:
            if sid in by_sid:
                render_audit_overlay(by_sid[sid], PLATES_DIR / f"labels_audit_{sid}.png")

        # Save candidate cache atomically (only on full run)
        if not args.scans:
            atomic_write_json(CANDIDATES_CACHE, {
                "n_scans": len(results),
                "n_labels": len(all_labels),
                "per_scan_counts": per_scan_counts,
                "labels": all_labels,
            })

    role_counts = collections.Counter(l["object_role"] for l in all_labels)
    mode_counts = collections.Counter(scan_mode(l["scan_id"]) for l in all_labels)
    print(f"Harvested {len(all_labels)} labels in {time.time() - t0:.1f}s")
    print(f"  S163={per_scan_counts.get('S163', 0)}  S164={per_scan_counts.get('S164', 0)}  S182={per_scan_counts.get('S182', 0)}  S128={per_scan_counts.get('S128', 0)}  S129={per_scan_counts.get('S129', 0)}  S132={per_scan_counts.get('S132', 0)}")
    print(f"  by_role: {dict(sorted(role_counts.items()))}")
    print(f"  by_mode: {dict(sorted(mode_counts.items()))}")
    top_scans = sorted(per_scan_counts.items(), key=lambda kv: -kv[1])[:15]
    print(f"  top15_scans: {top_scans}")

    if args.transcribe:
        print("Transcribing all harvested labels with viterbi_lexicon.transcribe_crop()...")
        final_labels = transcribe_all_labels(all_labels)
        render_gallery_100(final_labels, PLATES_DIR / "labels_gallery_100.png")
        payload = {
            "metadata": {
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "method": "phase3_section_specific_iron_gall_label_miner_v3",
                "strict_quarantine": True,
                "n_scans_processed": 205 if not args.scans else len(args.scans),
                "total_labels": len(final_labels),
                "s163_count": per_scan_counts.get("S163", 0),
                "by_object_role": dict(sorted(collections.Counter(l["object_role"] for l in final_labels).items())),
                "by_mode": dict(sorted(mode_counts.items())),
                "non_empty_text_count": sum(1 for l in final_labels if l["text"]),
                "mean_ink_confidence": round(float(np.mean([l["ink_confidence"] for l in final_labels])), 4) if final_labels else 0.0,
            },
            "per_scan_counts": per_scan_counts,
            "labels": final_labels,
        }
        atomic_write_json(LABELS_OUT, payload)
        print(f"Wrote {LABELS_OUT} ({len(final_labels)} transcribed labels, non_empty={payload['metadata']['non_empty_text_count']})")
    else:
        render_gallery_100(all_labels, PLATES_DIR / "labels_gallery_100.png")
        print(f"Rendered audit plates & {PLATES_DIR / 'labels_gallery_100.png'}")


if __name__ == "__main__":
    main()
