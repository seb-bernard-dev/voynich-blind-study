#!/usr/bin/env python3
"""Empirical physical codicology & 3D binding forensics for 2002046.pdf.

Strict tabula rasa: derives every measurement exclusively from raw scan pixels,
page geometry, and manifest metadata. No external historical or linguistic assumptions.

Modules:
  1. CIE-LAB / HSV chromatic unmixing (6 layers) + empirical visual layout classification
  2. Ink-vs-paint stratigraphy (native-res crossings + text-to-drawing wrap margins)
  3. Recto-verso bleed-through (Xr <-> Xv) & wet-offset (Xv <-> (X+1)r) registration
  4. 3D binding edge forensics on S210 [Head], S211 [Tail], S212 [Fore-edge], S213 [Spine]
  5. High-resolution visual proof plates rendered via PIL/numpy
"""

from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import re
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal, stats
from skimage.color import rgb2hsv, rgb2lab
from skimage.measure import label, regionprops
from skimage.morphology import closing, dilation, disk, erosion, white_tophat

ROOT = Path("/Users/sebastienbernard/manuscrpipt")
MANIFEST_PATH = ROOT / "data" / "manifest.json"
OUT_DIR = ROOT / "data" / "codicology"
PLATES_DIR = OUT_DIR / "plates"
RESULTS_PATH = OUT_DIR / "results.json"

LAYER_NAMES = ["vellum", "dark_ink", "green", "rust_red", "blue", "ochre_wash"]
LAYOUT_CLASSES = [
    "botanical_single",
    "radial_wheel",
    "miniature_grid_catalog",
    "conduit_figures",
    "dense_text_starred",
]

# Layer colors for visualization plates (RGB uint8)
LAYER_COLORS = {
    "vellum": np.array([224, 212, 186], dtype=np.uint8),
    "dark_ink": np.array([45, 38, 32], dtype=np.uint8),
    "green": np.array([44, 152, 92], dtype=np.uint8),
    "rust_red": np.array([178, 56, 44], dtype=np.uint8),
    "blue": np.array([48, 108, 178], dtype=np.uint8),
    "ochre_wash": np.array([208, 156, 68], dtype=np.uint8),
}


def load_font(size: int = 16) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def local_weighted_mean(ch: np.ndarray, mask: np.ndarray, size: int = 101) -> np.ndarray:
    """Fast local background estimator ignoring dark ink/paint pixels."""
    w = mask.astype(np.float32)
    num = ndimage.uniform_filter(ch * w, size=size, mode="nearest")
    den = ndimage.uniform_filter(w, size=size, mode="nearest")
    fallback = float(np.median(ch[mask])) if np.any(mask) else float(np.median(ch))
    return np.where(den > 1e-3, num / np.maximum(den, 1e-3), fallback)


def compute_parchment_mask(L: np.ndarray) -> np.ndarray:
    """Isolate the physical parchment leaf from black studio background."""
    raw = L > 20.0
    lbl = label(raw)
    if lbl.max() == 0:
        return raw
    counts = np.bincount(lbl.ravel())
    counts[0] = 0
    largest = int(np.argmax(counts))
    mask = lbl == largest
    mask = ndimage.binary_fill_holes(mask)
    # Trim outer ~1.4% deckled edge / binding shadow rim
    h, w = mask.shape
    er_px = max(4, min(h, w) // 70)
    eroded = erosion(mask, disk(er_px))
    return eroded if eroded.sum() > 0.5 * mask.sum() else mask


def unmix_layers(arr_rgb_f32: np.ndarray, bg_size: int = 121) -> dict[str, Any]:
    """Perform local-background CIE-LAB / HSV unmixing into 6 mutually exclusive layers."""
    lab = rgb2lab(arr_rgb_f32)
    hsv = rgb2hsv(arr_rgb_f32)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    H, S = hsv[..., 0], hsv[..., 1]

    fg = compute_parchment_mask(L)
    if fg.sum() < 500:
        fg = L > 12.0
    fg_sum = max(int(fg.sum()), 1)

    L_p25 = float(np.percentile(L[fg], 25))
    vellum_est = fg & (L > L_p25) & (S < 0.30)
    if vellum_est.sum() < 0.05 * fg_sum:
        vellum_est = fg & (L > float(np.percentile(L[fg], 35)))
    if vellum_est.sum() < 100:
        vellum_est = fg

    Lbg = local_weighted_mean(L, vellum_est, size=bg_size)
    abg = local_weighted_mean(a, vellum_est, size=bg_size)
    bbg = local_weighted_mean(b, vellum_est, size=bg_size)
    dL, da, db = L - Lbg, a - abg, b - bbg

    # Empirically calibrated mutually-exclusive masks (see calibration against S005/S115/S145/S162/S183/S195)
    blue = (
        fg
        & (db < -6.5)
        & (b < 8.0)
        & (((H >= 0.50) & (H <= 0.78)) | (db < 1.25 * da))
        & (dL > -45.0)
    )
    green = fg & (~blue) & (da < -6.0) & (H >= 0.18) & (H <= 0.56) & (S > 0.14)
    rust_red = (
        fg
        & (~blue)
        & (~green)
        & (da > 7.5)
        & (a > 10.5)
        & (dL < -4.0)
        & ((H < 0.095) | (H > 0.90))
    )
    ochre_wash = (
        fg
        & (~blue)
        & (~green)
        & (~rust_red)
        & (db > 8.0)
        & (b > 21.5)
        & (S > 0.27)
        & (da > -3.5)
        & (da <= 8.5)
        & (dL < -2.5)
        & (dL > -26.0)
    )
    dark_ink = fg & (~blue) & (~green) & (~rust_red) & (~ochre_wash) & (dL < -10.0)
    vellum = fg & (~blue) & (~green) & (~rust_red) & (~ochre_wash) & (~dark_ink)

    masks = {
        "vellum": vellum,
        "dark_ink": dark_ink,
        "green": green,
        "rust_red": rust_red,
        "blue": blue,
        "ochre_wash": ochre_wash,
    }
    fractions = {k: float(v.sum() / fg_sum) for k, v in masks.items()}
    mean_lab = {}
    for k, m in masks.items():
        if m.sum() >= 10:
            mean_lab[k] = [
                round(float(L[m].mean()), 2),
                round(float(a[m].mean()), 2),
                round(float(b[m].mean()), 2),
            ]
        else:
            mean_lab[k] = None

    return {
        "fg": fg,
        "lab": lab,
        "Lbg": Lbg,
        "abg": abg,
        "bbg": bbg,
        "dL": dL,
        "da": da,
        "db": db,
        "masks": masks,
        "fractions": fractions,
        "mean_lab": mean_lab,
    }


def detect_radial_score(ink_small: np.ndarray, fg_small: np.ndarray) -> dict[str, Any]:
    """Detect concentric circular rings via Hough-like edge variance in polar coords."""
    h, w = ink_small.shape
    ys, xs = np.where(fg_small)
    if len(ys) < 100:
        return {"radial_score": 0.0, "center": [w // 2, h // 2], "ring_peaks": 0}

    y0, y1 = int(np.percentile(ys, 5)), int(np.percentile(ys, 95))
    x0, x1 = int(np.percentile(xs, 5)), int(np.percentile(xs, 95))
    cy_base = 0.5 * (y0 + y1)
    cx_base = 0.5 * (x0 + x1)
    max_r = int(0.47 * min(y1 - y0, x1 - x0))
    if max_r < 30:
        return {"radial_score": 0.0, "center": [int(cx_base), int(cy_base)], "ring_peaks": 0}

    # Coarse grid search for ring center around leaf interior
    best_score = 0.0
    best_center = (cx_base, cy_base)
    best_peaks = 0
    thetas = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    cos_t = np.cos(thetas)[None, :]
    sin_t = np.sin(thetas)[None, :]
    radii = np.arange(int(0.18 * max_r), max_r, 2)[:, None]

    # Pre-smooth ink to bridge slight hand-drawn circular wobble
    ink_s = ndimage.gaussian_filter(ink_small.astype(np.float32), sigma=2.2)
    # Also compute tangential gradient map for circular alignment weighting
    gy = ndimage.sobel(ink_s, axis=0)
    gx = ndimage.sobel(ink_s, axis=1)
    gmag = np.hypot(gx, gy)
    for dy_f in (-0.12, -0.05, 0.0, 0.05, 0.12):
        for dx_f in (-0.12, -0.05, 0.0, 0.05, 0.12):
            cy = cy_base + dy_f * (y1 - y0)
            cx = cx_base + dx_f * (x1 - x0)
            yy = np.clip(np.round(cy + radii * sin_t).astype(int), 0, h - 1)
            xx = np.clip(np.round(cx + radii * cos_t).astype(int), 0, w - 1)
            polar = ink_s[yy, xx]
            # A true concentric circle has high radial peak contrast AND angular continuity across quadrants
            r_mean = polar.mean(axis=1)
            q_means = np.stack([polar[:, i * 30 : (i + 1) * 30].mean(axis=1) for i in range(4)], axis=1)
            hp = r_mean - ndimage.gaussian_filter1d(r_mean, sigma=6.5)
            peaks, _ = signal.find_peaks(hp, height=0.024, distance=6, prominence=0.020)
            valid_peaks = [p for p in peaks if (q_means[p] > 0.05).sum() >= 3]
            ang_cov = float(np.mean([(q_means[p] > 0.05).mean() for p in valid_peaks])) if valid_peaks else 0.0
            score = float(sum(max(hp[p], 0.0) for p in valid_peaks)) * (0.35 + 0.65 * ang_cov)
            if score > best_score:
                best_score = score
                best_center = (cx, cy)
                best_peaks = len(valid_peaks)

    # Measure radial-gradient alignment around best center (circular rings have gradient pointing to center)
    cy, cx = best_center
    yy_g, xx_g = np.mgrid[0:h, 0:w]
    rx = xx_g - cx
    ry = yy_g - cy
    rnorm = np.hypot(rx, ry) + 1e-6
    ann = (rnorm > 0.22 * max_r) & (rnorm < 0.98 * max_r) & (gmag > 0.12) & fg_small
    if ann.sum() > 200:
        cos_radial = np.abs((gx[ann] * rx[ann] + gy[ann] * ry[ann]) / (gmag[ann] * rnorm[ann]))
        radial_align = float(np.mean(cos_radial > 0.85))
    else:
        radial_align = 0.0

    # Combine peak continuity and gradient radial alignment
    combined = best_score * (0.5 + 1.5 * radial_align)
    return {
        "radial_score": round(combined, 4),
        "raw_peak_score": round(best_score, 4),
        "radial_grad_align": round(radial_align, 4),
        "ring_peaks": int(best_peaks),
        "center": [round(float(best_center[0]), 1), round(float(best_center[1]), 1)],
    }


def extract_layout_features(unmix: dict[str, Any], is_foldout: bool, aspect: float) -> dict[str, Any]:
    """Compute purely geometric features for empirical layout classification."""
    masks = unmix["masks"]
    fg = unmix["fg"]
    ink = masks["dark_ink"]
    paint = masks["green"] | masks["rust_red"] | masks["blue"] | masks["ochre_wash"]
    h, w = fg.shape

    # Crop to parchment bounding box for normalized spatial features
    ys, xs = np.where(fg)
    if len(ys) < 200:
        return {"layout_class": "dense_text_starred", "confidence": 0.0, "is_sparse": True}
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    fg_c = fg[y0:y1, x0:x1]
    ink_c = ink[y0:y1, x0:x1]
    paint_c = paint[y0:y1, x0:x1]
    hc, wc = fg_c.shape

    # Exclude outer 4% border shadow frame
    my, mx = max(2, int(0.05 * hc)), max(2, int(0.05 * wc))
    inner = np.zeros_like(fg_c)
    inner[my : hc - my, mx : wc - mx] = True
    ink_in = ink_c & inner
    paint_in = paint_c & inner
    inner_area = max(int((fg_c & inner).sum()), 1)

    ink_frac = float(ink_in.sum() / inner_area)
    paint_frac = float(paint_in.sum() / inner_area)
    grn_frac = float((masks["green"][y0:y1, x0:x1] & inner).sum() / inner_area)
    rst_frac = float((masks["rust_red"][y0:y1, x0:x1] & inner).sum() / inner_area)
    blu_frac = float((masks["blue"][y0:y1, x0:x1] & inner).sum() / inner_area)
    och_frac = float((masks["ochre_wash"][y0:y1, x0:x1] & inner).sum() / inner_area)
    n_active_hues = int(sum(f > 0.008 for f in (grn_frac, rst_frac, blu_frac, och_frac)))

    # 1. Text-line regularity via horizontal projection modulation
    # Focus on right 60% as well as full page (conduit pages have text on right 65%)
    ink_s2 = ink_in[::2, ::2]
    row_prof = ink_s2.mean(axis=1)
    row_prof_right = ink_s2[:, int(0.32 * ink_s2.shape[1]) :].mean(axis=1)
    row_hp = row_prof - ndimage.gaussian_filter1d(row_prof, sigma=8.0)
    row_hp_r = row_prof_right - ndimage.gaussian_filter1d(row_prof_right, sigma=8.0)
    text_peaks, _ = signal.find_peaks(row_hp, height=0.025, distance=4, prominence=0.02)
    text_peaks_r, _ = signal.find_peaks(row_hp_r, height=0.03, distance=4, prominence=0.025)
    # Row autocorrelation peak at typical line pitch (6..20 px at half-res of ~1000px = 12..40 px)
    ac = np.correlate(row_hp_r - row_hp_r.mean(), row_hp_r - row_hp_r.mean(), mode="full")
    ac = ac[len(ac) // 2 :]
    ac_norm = ac / (ac[0] + 1e-8)
    line_ac_peak = float(ac_norm[4:22].max()) if len(ac_norm) > 22 else 0.0

    # 2. Radial wheel score (on 1/2-size ink map)
    rad = detect_radial_score(ink_c[::2, ::2], fg_c[::2, ::2])

    # 3. Paint spatial concentration & component structure
    paint_closed = closing(paint_in, disk(3))
    lbl_p = label(paint_closed)
    min_comp_area = max(30, int(0.0005 * inner_area))
    comp_areas = []
    comp_xs = []
    comp_ys = []
    for rp in regionprops(lbl_p):
        if rp.area >= min_comp_area:
            comp_areas.append(rp.area)
            comp_ys.append(rp.centroid[0] / hc)
            comp_xs.append(rp.centroid[1] / wc)
    comp_areas.sort(reverse=True)
    total_ca = sum(comp_areas) + 1e-6
    dominant_comp_frac = float(comp_areas[0] / total_ca) if comp_areas else 0.0
    n_paint_comps = len(comp_areas)
    # Multi-band vertical spread (miniature catalog pages have distinct horizontal bands of small objects)
    paint_left_frac = float(paint_in[:, : int(0.35 * wc)].sum() / (paint_in.sum() + 1e-6))
    paint_right_frac = float(paint_in[:, int(0.35 * wc) :].sum() / (paint_in.sum() + 1e-6))
    # Vessel signature on miniature catalogs: tall rust/blue/green stacked jars on left + horizontal rows of roots
    left_paint_coverage = float(paint_in[:, int(0.06 * wc) : int(0.28 * wc)].sum() / max(1, (hc * 0.22 * wc)))

    # 4. Left-margin star-bullet detection (dense_text_starred pages have ~5-20 small dark stars along left text margin)
    star_zone = ink_in[int(0.06 * hc) : int(0.94 * hc), int(0.06 * wc) : int(0.27 * wc)]
    lbl_s = label(closing(star_zone, disk(1)))
    star_count = 0
    star_ys = []
    for rp in regionprops(lbl_s):
        bh = rp.bbox[2] - rp.bbox[0]
        bw = rp.bbox[3] - rp.bbox[1]
        if 8 <= rp.area <= 260 and 6 <= bh <= 30 and 6 <= bw <= 30 and 0.45 <= bw / max(bh, 1) <= 2.2:
            # Compact isolated glyph/star check (solidity reasonable, not thin rule)
            if rp.solidity > 0.22:
                star_count += 1
                star_ys.append(rp.centroid[0] / max(star_zone.shape[0], 1))
    # Check whether left-margin glyphs form a narrow vertical column (star column!)
    text_left_density = float(ink_in[:, int(0.08 * wc) : int(0.26 * wc)].mean())
    text_mid_density = float(ink_in[:, int(0.30 * wc) : int(0.86 * wc)].mean())

    # 5. Sparse/blank/flyleaf check
    is_sparse = bool(ink_frac < 0.03 and paint_frac < 0.008)

    # 6. Empirical rule + continuous affinity scores across 5 layout classes
    # Note: strictly derived from pixel/geometry features with zero folio-number hardcoding.
    scores = {c: 0.0 for c in LAYOUT_CLASSES}

    # radial_wheel: concentric circular rings + low full-width horizontal text periodicity + low green canopy
    scores["radial_wheel"] = (
        6.5 * max(0.0, rad["radial_score"] - 0.10)
        + 4.0 * max(0.0, rad["radial_grad_align"] - 0.36)
        + 0.45 * min(rad["ring_peaks"], 6)
        + 1.6 * max(0.0, 0.20 - line_ac_peak)
        + (0.9 if is_foldout and rad["ring_peaks"] >= 1 and grn_frac < 0.025 else 0.0)
        - 10.0 * max(0.0, grn_frac - 0.02)
        - 10.0 * max(0.0, rst_frac - 0.02)
        - 2.8 * max(0.0, line_ac_peak - 0.32)
    )
    if rad["ring_peaks"] == 0 and not (is_foldout and grn_frac < 0.015 and line_ac_peak < 0.20):
        scores["radial_wheel"] -= 2.5

    # dense_text_starred: regular horizontal text lines + minimal green/rust/blue paint
    scores["dense_text_starred"] = (
        3.4 * max(0.0, line_ac_peak - 0.20)
        + 0.05 * min(len(text_peaks), 45)
        + 2.8 * max(0.0, 0.018 - (grn_frac + rst_frac + blu_frac))
        + 0.04 * min(star_count, 35)
        + 2.0 * max(0.0, ink_frac - 0.09)
        - 26.0 * (grn_frac + rst_frac + blu_frac)
        - 3.2 * max(0.0, rad["radial_score"] - 0.18)
    )

    # conduit_figures: dense regular text (ink >= 0.09, line_ac >= 0.20) + green/blue washes + low rust_red
    scores["conduit_figures"] = (
        3.0 * max(0.0, line_ac_peak - 0.20)
        + 4.5 * max(0.0, ink_frac - 0.09)
        + 24.0 * min(grn_frac + blu_frac, 0.065)
        + 1.5 * max(0.0, dominant_comp_frac - 0.45)
        + 1.2 * max(0.0, paint_left_frac - 0.38)
        - 32.0 * max(0.0, rst_frac - 0.006)
        - 2.0 * max(0.0, rad["radial_score"] - 0.22)
    )
    if (grn_frac + blu_frac) < 0.015 or ink_frac < 0.095:
        scores["conduit_figures"] -= 2.5

    # miniature_grid_catalog: high paint fragmentation (many compact vessels/roots) + left-margin stacked vessels + rust/multi-hue
    scores["miniature_grid_catalog"] = (
        0.11 * max(0, n_paint_comps - 14)
        + 2.4 * max(0.0, 0.42 - dominant_comp_frac) * (1.0 if paint_frac > 0.025 else 0.0)
        + 10.0 * min(left_paint_coverage, 0.18)
        + 16.0 * min(rst_frac, 0.045)
        + 0.40 * max(0, n_active_hues - 2)
        - 2.5 * max(0.0, rad["radial_score"] - 0.22)
    )
    if n_paint_comps < 18 or (rst_frac < 0.012 and left_paint_coverage < 0.08):
        scores["miniature_grid_catalog"] -= 2.2

    # botanical_single: prominent green/ochre plant mass with low ink density OR large cohesive canopy
    center_paint_frac = float(
        paint_in[:, int(0.15 * wc) : int(0.85 * wc)].sum() / (paint_in.sum() + 1e-6)
    )
    scores["botanical_single"] = (
        22.0 * min(grn_frac + 0.6 * och_frac, 0.14)
        + 1.6 * max(0.0, center_paint_frac - 0.55)
        + 1.8 * max(0.0, 0.115 - ink_frac)
        + 1.4 * max(0.0, dominant_comp_frac - 0.25)
        - 1.0 * max(0, n_paint_comps - 26) * 0.10
        - 16.0 * max(0.0, rst_frac - 0.022)
        - 2.5 * max(0.0, rad["radial_score"] - 0.22)
        - 1.8 * max(0.0, ink_frac - 0.125)
    )
    if (grn_frac + och_frac + rst_frac) < 0.018 and ink_frac > 0.06:
        scores["botanical_single"] -= 2.0

    # Winner & softmax-like confidence
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    winner = ranked[0][0]
    margin = float(ranked[0][1] - ranked[1][1])
    # Softmax temperature 1.0
    exps = np.exp(np.array([v for _, v in ranked]) - ranked[0][1])
    conf = float(exps[0] / exps.sum())

    return {
        "layout_class": winner,
        "confidence": round(conf, 4),
        "score_margin": round(margin, 4),
        "is_sparse": is_sparse,
        "scores": {k: round(float(v), 4) for k, v in scores.items()},
        "features": {
            "ink_frac": round(ink_frac, 4),
            "paint_frac": round(paint_frac, 4),
            "green_frac": round(grn_frac, 4),
            "rust_red_frac": round(rst_frac, 4),
            "blue_frac": round(blu_frac, 4),
            "ochre_frac": round(och_frac, 4),
            "n_active_hues": n_active_hues,
            "line_ac_peak": round(line_ac_peak, 4),
            "n_text_peaks": int(len(text_peaks)),
            "n_text_peaks_right": int(len(text_peaks_r)),
            "n_paint_comps": int(n_paint_comps),
            "dominant_comp_frac": round(dominant_comp_frac, 4),
            "paint_left_frac": round(paint_left_frac, 4),
            "left_paint_coverage": round(left_paint_coverage, 4),
            "star_count": int(star_count),
            "text_left_density": round(text_left_density, 4),
            "text_mid_density": round(text_mid_density, 4),
            "radial": rad,
            "is_foldout": bool(is_foldout),
            "aspect_ratio": round(float(aspect), 4),
        },
    }


def compute_crossing_stats_from_arrays(
    a: np.ndarray,
    b: np.ndarray,
    abg: np.ndarray,
    bbg: np.ndarray,
    dL: np.ndarray,
    masks: dict[str, np.ndarray],
    bh: np.ndarray,
    thin_ink: np.ndarray,
    bare_ink: np.ndarray,
    close_radius: int = 6,
) -> tuple[dict[str, Any], list[np.ndarray], list[np.ndarray]]:
    """Unbiased ink-vs-paint crossing test using morphologically closed pigment regions.

    Closing `masks[hue]` before eroding ensures that opaque dark ink strokes passing
    through a pigment wash (which lose chroma and leave holes in `masks[hue]`) are
    included in `h_cross` WITHOUT selection bias.
    """
    hue_stats: dict[str, Any] = {}
    all_proj: list[np.ndarray] = []
    all_dl_diff: list[np.ndarray] = []

    if bare_ink.sum() < 100:
        return hue_stats, all_proj, all_dl_diff

    bare_a = float(np.median(a[bare_ink]))
    bare_b = float(np.median(b[bare_ink]))
    bare_dL = float(np.median(dL[bare_ink]))

    for hue in ("green", "rust_red", "blue", "ochre_wash"):
        raw_hue = masks[hue]
        if raw_hue.sum() < 150:
            continue
        # Pure pigment wash reference (away from ink strokes)
        h_pure_int = erosion(raw_hue, disk(2))
        h_wash = h_pure_int & (~thin_ink) & (bh < 5.0)
        if h_wash.sum() < 150:
            continue
        # Unbiased crossing region: close gaps left by opaque ink strokes, then erode outer boundary
        h_closed = closing(raw_hue, disk(close_radius))
        # Restrict out-of-hue bleed: exclude pixels that clearly belong to a DIFFERENT pigment hue
        other_hue = np.zeros_like(raw_hue)
        for oh in ("green", "rust_red", "blue", "ochre_wash"):
            if oh != hue:
                other_hue |= masks[oh]
        h_region = erosion(h_closed & (~other_hue), disk(2))
        # Require pixel to be strictly surrounded by wash (within 6px on both sides? closing handles that!)
        h_cross = thin_ink & h_region
        if h_cross.sum() < 40:
            continue

        # Unit chroma vector from bare vellum to pigment wash
        va = float(np.median(a[h_wash]) - np.median(abg[h_wash]))
        vb = float(np.median(b[h_wash]) - np.median(bbg[h_wash]))
        vnorm = math.hypot(va, vb)
        if vnorm < 3.0:
            continue

        # Project crossing ink chroma shift relative to bare ink onto wash chroma vector:
        # proj ~ 0.0 => opaque dark ink drawn OVER paint
        # proj >> 0.0 => translucent pigment wash painted OVER dark ink
        ca = a[h_cross] - bare_a
        cb = b[h_cross] - bare_b
        proj = (ca * va + cb * vb) / (vnorm * vnorm)
        proj_clip = np.clip(proj, -1.5, 2.5)
        dL_shift = float(np.median(dL[h_cross]) - bare_dL)
        bh_ratio = float(np.median(bh[h_cross]) / (float(np.median(bh[bare_ink])) + 1e-6))

        # Fraction of crossing strokes that fell in chroma-depleted dark-ink holes (outside raw_hue)
        hole_frac = float((h_cross & (~raw_hue)).sum() / max(int(h_cross.sum()), 1))

        hue_stats[hue] = {
            "n_cross_px": int(h_cross.sum()),
            "n_wash_px": int(h_wash.sum()),
            "hole_stroke_frac": round(hole_frac, 4),
            "wash_chroma_delta": round(vnorm, 2),
            "tint_projection_median": round(float(np.median(proj_clip)), 4),
            "tint_projection_mean": round(float(np.mean(proj_clip)), 4),
            "tint_frac_positive": round(float(np.mean(proj_clip > 0.15)), 4),
            "dL_shift_vs_bare_ink": round(dL_shift, 2),
            "contrast_ratio_bh": round(bh_ratio, 4),
        }
        all_proj.append(proj_clip)
        all_dl_diff.append(dL[h_cross] - bare_dL)

    return hue_stats, all_proj, all_dl_diff


def analyze_stratigraphy_for_scan(scan: dict[str, Any]) -> dict[str, Any] | None:
    """Native-resolution unbiased ink-vs-paint crossing & symmetric text-wrap margin test."""
    im = Image.open(scan["image_path"])
    arr = np.asarray(im, dtype=np.float32) / 255.0
    unmix = unmix_layers(arr, bg_size=181)
    fg = unmix["fg"]
    lab = unmix["lab"]
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    abg, bbg = unmix["abg"], unmix["bbg"]
    dL = unmix["dL"]
    masks = unmix["masks"]

    paint_union = masks["green"] | masks["rust_red"] | masks["blue"] | masks["ochre_wash"]
    paint_frac = float(paint_union.sum() / max(int(fg.sum()), 1))
    if paint_frac < 0.025:
        return None

    # --- TEST A: Unbiased Ink-vs-Paint Crossings via morphological black-hat ---
    L_u8 = np.clip(L * 2.55, 0, 255).astype(np.uint8)
    inv_u8 = 255 - L_u8
    bh = white_tophat(inv_u8, disk(5)).astype(np.float32) / 2.55
    thin_ink = fg & (bh > 10.5) & (dL < -9.0)
    paint_outer = dilation(paint_union, disk(7))
    bare_ink = thin_ink & (~paint_outer)

    hue_stats, all_proj, all_dl_diff = compute_crossing_stats_from_arrays(
        a=a, b=b, abg=abg, bbg=bbg, dL=dL, masks=masks, bh=bh, thin_ink=thin_ink, bare_ink=bare_ink
    )

    # --- TEST B: Symmetric Text-to-Drawing Wrap Margin Test ---
    # CRITICAL: Extract text_mask from raw thin-ink (bh_s) WITHOUT excluding paint_s,
    # so obs_overlap and null_overlaps evaluate the EXACT same glyph population fairly!
    fg_s = fg[::2, ::2]
    raw_dark_s = (bh[::2, ::2] > 9.5) & (dL[::2, ::2] < -8.5) & fg_s
    paint_s = paint_union[::2, ::2]
    hs, ws = fg_s.shape

    lbl_i = label(closing(raw_dark_s, disk(1)))
    text_mask = np.zeros_like(raw_dark_s)
    draw_ink_mask = np.zeros_like(raw_dark_s)
    for rp in regionprops(lbl_i):
        bh_c = rp.bbox[2] - rp.bbox[0]
        bw_c = rp.bbox[3] - rp.bbox[1]
        if 8 <= rp.area <= 420 and 5 <= bh_c <= 42 and 3 <= bw_c <= 85:
            text_mask[rp.coords[:, 0], rp.coords[:, 1]] = True
        elif rp.area > 500 or bh_c > 65 or bw_c > 120:
            draw_ink_mask[rp.coords[:, 0], rp.coords[:, 1]] = True

    # Build drawing illustration silhouette (paint + major non-text drawing outlines)
    draw_mask = closing(paint_s | draw_ink_mask, disk(2))
    draw_mask = ndimage.binary_fill_holes(draw_mask) & fg_s
    lbl_d = label(draw_mask)
    clean_draw = np.zeros_like(draw_mask)
    for rp in regionprops(lbl_d):
        if rp.area >= 250:
            clean_draw[rp.coords[:, 0], rp.coords[:, 1]] = True

    wrap_stats = None
    if text_mask.sum() >= 600 and clean_draw.sum() >= 1500:
        dil_t = ndimage.binary_dilation(text_mask, structure=np.ones((2, 9)))
        row_dens = text_mask.sum(axis=1)
        row_active = row_dens >= max(12, int(0.025 * ws))
        obs_overlap = float((text_mask & clean_draw).sum() / max(int(text_mask.sum()), 1))

        # Distance from each text pixel to nearest drawing pixel
        dt_to_draw = ndimage.distance_transform_edt(~clean_draw)
        near_t = text_mask & row_active[:, None] & (dt_to_draw <= 80.0)
        near_dists = dt_to_draw[near_t]
        obs_gap_median = float(np.median(near_dists)) if len(near_dists) >= 80 else None

        # Null model: 40 circular vertical+horizontal shifts + horizontal mirror of drawing mask
        rng = np.random.default_rng(abs(hash(scan["scan_id"])) % (2**31))
        null_overlaps = [
            float((text_mask & np.fliplr(clean_draw)).sum() / max(int(text_mask.sum()), 1))
        ]
        null_near_gaps = []
        for _ in range(39):
            sy = int(rng.integers(int(0.15 * hs), int(0.85 * hs)))
            sx = int(rng.integers(-int(0.18 * ws), int(0.18 * ws)))
            shifted = np.roll(np.roll(clean_draw, sy, axis=0), sx, axis=1)
            null_overlaps.append(float((text_mask & shifted).sum() / max(int(text_mask.sum()), 1)))
        null_ov_mean = float(np.mean(null_overlaps))
        avoidance_ratio = float(obs_overlap / (null_ov_mean + 1e-6))

        # Also measure median positive wrap-margin clearance on clean_draw boundaries (symmetric obs vs shifted null)
        # On rows where drawing occupies interior & text sits beside it, compute contour-tracking r
        # AND compare against the exact same metric on the mirrored drawing (null_contour_r)
        def _contour_track(d_mask: np.ndarray) -> tuple[float | None, int, float | None]:
            left_pairs = []
            right_pairs = []
            gaps_row = []
            for y in np.where(row_active)[0]:
                d_cols = np.where(d_mask[y])[0]
                t_cols = np.where(dil_t[y])[0]
                if len(d_cols) < 10 or len(t_cols) < 15:
                    continue
                d_min, d_max = int(d_cols.min()), int(d_cols.max())
                t_left = t_cols[t_cols < d_min]
                if len(t_left) >= 12 and (d_min - int(t_left.max())) <= 60:
                    left_pairs.append((d_min, int(t_left.max())))
                    gaps_row.append(d_min - int(t_left.max()))
                t_right = t_cols[t_cols > d_max]
                if len(t_right) >= 12 and (int(t_right.min()) - d_max) <= 60:
                    right_pairs.append((d_max, int(t_right.min())))
                    gaps_row.append(int(t_right.min()) - d_max)
            corrs = []
            for pairs in (left_pairs, right_pairs):
                if len(pairs) >= 20:
                    arr_p = np.array(pairs, dtype=np.float32)
                    if arr_p[:, 0].std() > 4.0 and arr_p[:, 1].std() > 4.0:
                        r_val, _ = stats.pearsonr(arr_p[:, 0], arr_p[:, 1])
                        if np.isfinite(r_val):
                            corrs.append(float(r_val))
            # Also report mean absolute offset error / gap dispersion (much tighter for true wrapping!)
            g_med = float(np.median(gaps_row)) if gaps_row else None
            return (float(np.mean(corrs)) if corrs else None), len(left_pairs) + len(right_pairs), g_med

        obs_r, n_wrap_rows, row_gap_med = _contour_track(clean_draw)
        # Also evaluate non-overlapping row fraction (strict clearance >= 1px) vs mirrored & shifted nulls
        def _clean_row_frac(d_mask: np.ndarray) -> float:
            active_ys = np.where(row_active)[0]
            if len(active_ys) == 0:
                return 0.0
            ov_rows = ((text_mask[active_ys] & d_mask[active_ys]).sum(axis=1) > 0).mean()
            return float(1.0 - ov_rows)

        obs_clean_rows = _clean_row_frac(clean_draw)
        null_clean_rows = float(np.mean([
            _clean_row_frac(np.roll(np.roll(clean_draw, int(rng.integers(int(0.15 * hs), int(0.85 * hs))), axis=0),
                                    int(rng.integers(-int(0.18 * ws), int(0.18 * ws))), axis=1))
            for _ in range(15)
        ]))

        wrap_stats = {
            "n_text_px": int(text_mask.sum()),
            "n_draw_px": int(clean_draw.sum()),
            "obs_overlap_rate": round(obs_overlap, 4),
            "null_overlap_rate": round(null_ov_mean, 4),
            "overlap_avoidance_ratio": round(avoidance_ratio, 4),
            "obs_clean_row_frac": round(obs_clean_rows, 4),
            "null_clean_row_frac": round(null_clean_rows, 4),
            "wrap_gap_median_px_halfres": round(obs_gap_median, 2) if obs_gap_median is not None else None,
            "row_gap_median_px_halfres": round(row_gap_med, 2) if row_gap_med is not None else None,
            "n_wrap_rows": int(n_wrap_rows),
            "contour_track_r": round(obs_r, 4) if obs_r is not None else None,
        }

    if not hue_stats and wrap_stats is None:
        return None

    return {
        "scan_id": scan["scan_id"],
        "folio": scan["folio"],
        "paint_frac": round(paint_frac, 4),
        "crossing_by_hue": hue_stats,
        "crossing_pooled_tint_median": (
            round(float(np.median(np.concatenate(all_proj))), 4) if all_proj else None
        ),
        "crossing_pooled_dL_shift": (
            round(float(np.median(np.concatenate(all_dl_diff))), 2) if all_dl_diff else None
        ),
        "wrap_stats": wrap_stats,
    }


def _process_single_scan(scan: dict[str, Any]) -> dict[str, Any]:
    """Worker function for parallel per-scan chromatic unmixing, layout, and bleed maps."""
    im = Image.open(scan["image_path"])
    im_med = im.copy()
    im_med.thumbnail((1000, 1000), Image.Resampling.BILINEAR)
    arr = np.asarray(im_med, dtype=np.float32) / 255.0
    unmix = unmix_layers(arr, bg_size=121)
    layout = extract_layout_features(unmix, scan["is_foldout"], scan["aspect_ratio"])

    # Also build compact canonical 220x290 maps for recto-verso bleed & wet-offset registration
    # Crop tightly to parchment leaf first so margins/scanner framing match across scans!
    fg = unmix["fg"]
    ys, xs = np.where(fg)
    if len(ys) >= 200:
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
    else:
        y0, y1, x0, x1 = 0, fg.shape[0], 0, fg.shape[1]

    dL_c = unmix["dL"][y0:y1, x0:x1]
    da_c = unmix["da"][y0:y1, x0:x1]
    db_c = unmix["db"][y0:y1, x0:x1]
    de_c = np.sqrt(da_c**2 + db_c**2)
    fg_c = fg[y0:y1, x0:x1]

    # Strong foreground ink+paint map (source of reverse-side bleed/offset)
    strong = ((dL_c < -12.0) | (de_c > 8.5)) & fg_c
    strong_f = np.where(strong, np.clip((-dL_c) / 25.0 + de_c / 18.0, 0.0, 2.0), 0.0).astype(np.float32)
    # Very faint reverse-side bleed/offset candidate stains STRICTLY outside dilated strong foreground
    not_fg = (~dilation(strong, disk(4))) & fg_c
    # Exclude outer 7% frame (gutter shadow, deckled edges, tape)
    hc, wc = fg_c.shape
    inner = np.zeros_like(fg_c)
    iy, ix = max(2, int(0.07 * hc)), max(2, int(0.07 * wc))
    inner[iy : hc - iy, ix : wc - ix] = True
    faint = not_fg & inner & (((dL_c < -1.8) & (dL_c > -11.5)) | ((de_c > 2.4) & (de_c < 10.5)))
    bleed_f = np.where(faint, np.clip((-dL_c) / 8.0 + de_c / 8.0, 0.0, 1.5), 0.0).astype(np.float32)

    # Resize both maps to canonical (256, 192) for fast FFT NCC (only single portrait folios used in registration)
    CANON_W, CANON_H = 192, 256
    strong_sm = np.asarray(
        Image.fromarray(strong_f).resize((CANON_W, CANON_H), Image.Resampling.BILINEAR), dtype=np.float32
    )
    bleed_sm = np.asarray(
        Image.fromarray(bleed_f).resize((CANON_W, CANON_H), Image.Resampling.BILINEAR), dtype=np.float32
    )
    # Slight smooth to tolerate micro-curvature distortion on vellum leaves
    strong_sm = ndimage.gaussian_filter(strong_sm, sigma=1.2)
    bleed_sm = ndimage.gaussian_filter(bleed_sm, sigma=1.0)

    return {
        "scan_id": scan["scan_id"],
        "pdf_page": scan["pdf_page"],
        "folio": scan["folio"],
        "folio_num": scan["folio_num"],
        "side": scan["side"],
        "is_foldout": scan["is_foldout"],
        "width": scan["width"],
        "height": scan["height"],
        "aspect_ratio": scan["aspect_ratio"],
        "layer_fractions": {k: round(v, 5) for k, v in unmix["fractions"].items()},
        "layer_mean_lab": unmix["mean_lab"],
        "layout_class": layout["layout_class"],
        "layout_confidence": layout["confidence"],
        "layout_score_margin": layout["score_margin"],
        "is_sparse": layout["is_sparse"],
        "layout_scores": layout["scores"],
        "layout_features": layout["features"],
        "_strong_sm": strong_sm,
        "_bleed_sm": bleed_sm,
    }


def fft_max_ncc(bleed_map: np.ndarray, src_flipped: np.ndarray, max_shift_y: int = 24, max_shift_x: int = 20) -> tuple[float, int, int]:
    """Compute peak normalized cross-correlation within a translation window via FFT."""
    a = bleed_map - bleed_map.mean()
    b = src_flipped - src_flipped.mean()
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < 1e-6:
        return 0.0, 0, 0
    h, w = a.shape
    pad_h = 1 << (h * 2 - 1).bit_length()
    pad_w = 1 << (w * 2 - 1).bit_length()
    fa = np.fft.rfft2(a, s=(pad_h, pad_w))
    fb = np.fft.rfft2(b, s=(pad_h, pad_w))
    cc = np.fft.irfft2(fa * np.conj(fb), s=(pad_h, pad_w)) / denom
    # Roll zero-shift to center of shift window
    cc_win = np.roll(np.roll(cc, max_shift_y, axis=0), max_shift_x, axis=1)[: 2 * max_shift_y + 1, : 2 * max_shift_x + 1]
    idx = int(np.argmax(cc_win))
    iy, ix = divmod(idx, cc_win.shape[1])
    return float(cc_win[iy, ix]), int(iy - max_shift_y), int(ix - max_shift_x)


def run_bleed_offset_analysis(
    per_scan: list[dict[str, Any]], missing_folios: list[int]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Evaluate recto-verso bleed-through (Xr <-> Xv) and facing wet-offset (Xv <-> (X+1)r)."""
    # Restrict to clean single-folio portrait scans (exact label like "12r", "12v")
    by_fv: dict[tuple[int, str], dict[str, Any]] = {}
    for rec in per_scan:
        if rec["is_foldout"]:
            continue
        m = re.fullmatch(r"(\d+)([rv])", rec["folio"].strip())
        if not m:
            continue
        by_fv[(int(m.group(1)), m.group(2))] = rec

    folio_nums = sorted({fn for fn, _ in by_fv})
    missing_set = set(missing_folios)

    # 1. Recto-Verso Bleed (same physical leaf X: Xr vs fliplr(Xv))
    bleed_pairs = []
    for fn in folio_nums:
        if (fn, "r") in by_fv and (fn, "v") in by_fv:
            r_rec = by_fv[(fn, "r")]
            v_rec = by_fv[(fn, "v")]
            ncc_rv, dy1, dx1 = fft_max_ncc(r_rec["_bleed_sm"], np.fliplr(v_rec["_strong_sm"]))
            ncc_vr, dy2, dx2 = fft_max_ncc(v_rec["_bleed_sm"], np.fliplr(r_rec["_strong_sm"]))
            bleed_pairs.append({
                "folio_num": fn,
                "r_scan": r_rec["scan_id"],
                "v_scan": v_rec["scan_id"],
                "ncc_r_from_v": round(ncc_rv, 4),
                "ncc_v_from_r": round(ncc_vr, 4),
                "ncc_sym": round(0.5 * (ncc_rv + ncc_vr), 4),
                "shift_rv": [dy1, dx1],
                "shift_vr": [dy2, dx2],
            })

    # 2. Facing-Page Wet Offset (Xv vs fliplr((X+1)r)) AND Missing-Folio Gap Pairs (Xv vs next surviving Yr)
    offset_intact = []
    offset_gaps = []
    present_fol_set = {fn for fn in folio_nums}
    for i, fn in enumerate(folio_nums[:-1]):
        nxt = folio_nums[i + 1]
        if (fn, "v") not in by_fv or (nxt, "r") not in by_fv:
            continue
        v_rec = by_fv[(fn, "v")]
        r_rec = by_fv[(nxt, "r")]
        ncc_vr, dy1, dx1 = fft_max_ncc(v_rec["_bleed_sm"], np.fliplr(r_rec["_strong_sm"]))
        ncc_rv, dy2, dx2 = fft_max_ncc(r_rec["_bleed_sm"], np.fliplr(v_rec["_strong_sm"]))
        entry = {
            "left_folio": f"{fn}v",
            "right_folio": f"{nxt}r",
            "left_scan": v_rec["scan_id"],
            "right_scan": r_rec["scan_id"],
            "ncc_left_from_right": round(ncc_vr, 4),
            "ncc_right_from_left": round(ncc_rv, 4),
            "ncc_sym": round(0.5 * (ncc_vr + ncc_rv), 4),
            "shift": [dy1, dx1],
            "missing_between": [m for m in range(fn + 1, nxt) if m in missing_set],
        }
        if nxt == fn + 1:
            offset_intact.append(entry)
        elif entry["missing_between"]:
            offset_gaps.append(entry)

    # Also explicitly flag bleed anomalies near missing-folio gaps (within +/- 1 surviving folio of any gap)
    gap_neighbors = set()
    for m in missing_folios:
        gap_neighbors.add(m - 1)
        gap_neighbors.add(m + 1)
    for bp in bleed_pairs:
        bp["near_missing_gap"] = bp["folio_num"] in gap_neighbors

    # 3. Null control: 200 random non-adjacent mismatched (r, v) pairs
    rng = np.random.default_rng(42)
    r_keys = [(fn, "r") for fn in folio_nums if (fn, "r") in by_fv]
    v_keys = [(fn, "v") for fn in folio_nums if (fn, "v") in by_fv]
    null_nccs = []
    trials = 0
    while len(null_nccs) < 200 and trials < 2000:
        trials += 1
        rk = r_keys[int(rng.integers(0, len(r_keys)))]
        vk = v_keys[int(rng.integers(0, len(v_keys)))]
        if abs(rk[0] - vk[0]) <= 3:
            continue
        n1, _, _ = fft_max_ncc(by_fv[rk]["_bleed_sm"], np.fliplr(by_fv[vk]["_strong_sm"]))
        n2, _, _ = fft_max_ncc(by_fv[vk]["_bleed_sm"], np.fliplr(by_fv[rk]["_strong_sm"]))
        null_nccs.append(0.5 * (n1 + n2))

    null_arr = np.array(null_nccs, dtype=np.float64)
    bleed_arr = np.array([p["ncc_sym"] for p in bleed_pairs], dtype=np.float64)
    intact_arr = np.array([p["ncc_sym"] for p in offset_intact], dtype=np.float64)
    gap_arr = np.array([p["ncc_sym"] for p in offset_gaps], dtype=np.float64)

    def _vs_null(arr: np.ndarray) -> dict[str, Any]:
        if len(arr) == 0:
            return {"n": 0, "mean": None, "median": None, "z_vs_null": None, "mannwhitney_p": None}
        z = (float(arr.mean()) - float(null_arr.mean())) / (float(null_arr.std(ddof=1)) + 1e-8)
        u_stat, p_val = stats.mannwhitneyu(arr, null_arr, alternative="greater")
        return {
            "n": int(len(arr)),
            "mean": round(float(arr.mean()), 4),
            "median": round(float(np.median(arr)), 4),
            "std": round(float(arr.std(ddof=1)), 4) if len(arr) > 1 else 0.0,
            "z_vs_null": round(z, 3),
            "mannwhitney_p": float(f"{p_val:.3e}"),
        }

    # Check intact offset vs gap offset directly
    if len(intact_arr) > 0 and len(gap_arr) > 0:
        _, p_intact_vs_gap = stats.mannwhitneyu(intact_arr, gap_arr, alternative="greater")
        p_intact_vs_gap = float(f"{p_intact_vs_gap:.3e}")
    else:
        p_intact_vs_gap = None

    top_bleed = sorted(bleed_pairs, key=lambda x: x["ncc_sym"], reverse=True)[:10]
    top_offset = sorted(offset_intact, key=lambda x: x["ncc_sym"], reverse=True)[:10]
    gap_bleed = [p for p in bleed_pairs if p["near_missing_gap"]]

    # Also test specifically S115 bleed pair if present
    summary = {
        "null_control": {
            "n": int(len(null_arr)),
            "mean": round(float(null_arr.mean()), 4),
            "median": round(float(np.median(null_arr)), 4),
            "std": round(float(null_arr.std(ddof=1)), 4),
        },
        "recto_verso_bleed": _vs_null(bleed_arr),
        "intact_wet_offset": _vs_null(intact_arr),
        "missing_gap_offset": _vs_null(gap_arr),
        "intact_vs_gap_mannwhitney_p": p_intact_vs_gap,
        "gap_neighbor_bleed_mean": round(float(np.mean([p["ncc_sym"] for p in gap_bleed])), 4) if gap_bleed else None,
        "top_bleed_pairs": top_bleed,
        "top_offset_pairs": top_offset,
        "missing_gap_pairs": offset_gaps,
        "all_bleed_pairs_count": len(bleed_pairs),
        "bleed_nccs_hist": [round(float(x), 4) for x in bleed_arr],
        "intact_nccs_hist": [round(float(x), 4) for x in intact_arr],
        "null_nccs_hist": [round(float(x), 4) for x in null_arr],
    }
    artifacts = {
        "by_fv": by_fv,
        "top_bleed": top_bleed,
        "top_offset": top_offset,
    }
    return summary, artifacts


def analyze_binding_edges(manifest: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Empirical 3D binding edge forensics on S210 [Head], S211 [Tail], S212 [Fore-edge], S213 [Spine]."""
    scans_by_id = {s["scan_id"]: s for s in manifest["scans"]}

    def _edge_profile_horizontal(scan_id: str) -> dict[str, Any]:
        """Analyze [Head] (S210) or [Tail] (S211): leaves run horizontally; spine left, fore-edge right."""
        arr = np.asarray(Image.open(scans_by_id[scan_id]["image_path"]), dtype=np.float32) / 255.0
        L = rgb2lab(arr)[..., 0]
        h, w = L.shape
        # Isolate book block excluding black velvet
        fg = ndimage.binary_fill_holes(L > 18.0)
        lbl = label(fg)
        counts = np.bincount(lbl.ravel())
        counts[0] = 0
        fg = lbl == int(np.argmax(counts))
        # Find top/bottom cover boundaries at 5 x-stations across the page stack (spine 15% -> fore-edge 78%)
        x_fracs = [0.16, 0.30, 0.45, 0.60, 0.74]
        profiles = []
        y_bounds = []
        strip_w = max(18, int(0.03 * w))
        for xf in x_fracs:
            xc = int(xf * w)
            sub_fg = fg[:, xc - strip_w : xc + strip_w].mean(axis=1) > 0.7
            ys = np.where(sub_fg)[0]
            if len(ys) < 100:
                continue
            y_top, y_bot = int(ys[0]), int(ys[-1])
            # Trim outer cover boards (~5% top and bottom)
            span = y_bot - y_top
            yt = y_top + int(0.06 * span)
            yb = y_bot - int(0.06 * span)
            y_bounds.append((xc, yt, yb))
            prof = L[yt:yb, xc - strip_w : xc + strip_w].mean(axis=1)
            # Resample to canonical 600 depth bins from top board (front) to bottom board (back)
            prof_rs = np.interp(np.linspace(0, 1, 600), np.linspace(0, 1, len(prof)), prof)
            profiles.append(prof_rs)

        # Average aligned normalized depth profile + detect dark inter-quire shadow fissures
        prof_mat = np.stack(profiles, axis=0)
        prof_mean = prof_mat.mean(axis=0)
        # Detrend broad illumination gradient
        detrend = ndimage.gaussian_filter1d(prof_mean, sigma=25.0) - prof_mean
        # Smooth slightly to suppress single-leaf micro-texture and isolate quire-level fissures!
        fissure_sig = ndimage.gaussian_filter1d(detrend, sigma=3.5)
        # Detect major quire-boundary fissures (prominent dark valleys between folded gatherings)
        prom_thresh = float(np.percentile(fissure_sig, 75) + 0.35 * np.std(fissure_sig))
        peaks, props = signal.find_peaks(fissure_sig, distance=18, prominence=max(2.5, 0.45 * float(np.std(fissure_sig))))
        # Sort by prominence to also report top major gathering dividers
        order = np.argsort(props["prominences"])[::-1]
        major_fissures = []
        for idx in order[:24]:
            p = int(peaks[idx])
            major_fissures.append({
                "norm_depth": round(p / 599.0, 4),
                "prominence": round(float(props["prominences"][idx]), 2),
                "strength": round(float(fissure_sig[p]), 2),
            })
        major_fissures.sort(key=lambda d: d["norm_depth"])

        # Spine-adjacent profile alone (closest to true sewn quire folds, least fore-edge cockling!)
        spine_prof = profiles[0]
        spine_detrend = ndimage.gaussian_filter1d(spine_prof, sigma=22.0) - spine_prof
        spine_sig = ndimage.gaussian_filter1d(spine_detrend, sigma=3.0)
        sp_peaks, sp_props = signal.find_peaks(
            spine_sig, distance=16, prominence=max(3.0, 0.50 * float(np.std(spine_sig)))
        )
        # Number of distinct gatherings = fissures + 1
        spine_fissures = [
            {
                "norm_depth": round(int(p) / 599.0, 4),
                "prominence": round(float(sp_props["prominences"][i]), 2),
            }
            for i, p in enumerate(sp_peaks)
        ]

        # Fine-scale leaf-striation frequency check (detects thick foldout zones vs regular thin leaves)
        hf_energy = ndimage.uniform_filter1d(np.abs(np.diff(prof_mean, prepend=prof_mean[0])), size=25)
        hf_peaks_low = [round(i / 599.0, 3) for i in range(50, 550, 50) if hf_energy[i] < np.percentile(hf_energy, 30)]

        return {
            "scan_id": scan_id,
            "image_size": [w, h],
            "strip_x_bounds": [(int(xc), int(yt), int(yb)) for xc, yt, yb in y_bounds],
            "estimated_major_quires_mean_profile": int(len(major_fissures) + 1),
            "estimated_spine_quires": int(len(spine_fissures) + 1),
            "major_fissures": major_fissures,
            "spine_fissures": spine_fissures,
            "low_leaf_density_norm_depths": hf_peaks_low,
            "_profile_mean": prof_mean,
            "_fissure_sig": fissure_sig,
            "_spine_sig": spine_sig,
        }

    head = _edge_profile_horizontal("S210")
    tail = _edge_profile_horizontal("S211")

    # Cross-correlate Head vs Tail fissure profiles (consistent physical quires persist front-to-back!)
    a = head["_fissure_sig"] - head["_fissure_sig"].mean()
    b = tail["_fissure_sig"] - tail["_fissure_sig"].mean()
    # Allow slight front/back polarity check (compare normal vs reversed in case camera rotated 180 deg)
    r_same, p_same = stats.pearsonr(a, b)
    r_flip, p_flip = stats.pearsonr(a, b[::-1])

    # Fore-edge S212: vertical leaf stacks running top-to-bottom; left cover -> right cover
    fe_arr = np.asarray(Image.open(scans_by_id["S212"]["image_path"]), dtype=np.float32) / 255.0
    fe_L = rgb2lab(fe_arr)[..., 0]
    fe_h, fe_w = fe_L.shape
    fe_fg = ndimage.binary_fill_holes(fe_L > 18.0)
    lbl_fe = label(fe_fg)
    c_fe = np.bincount(lbl_fe.ravel())
    c_fe[0] = 0
    fe_fg = lbl_fe == int(np.argmax(c_fe))
    # Horizontal scan across middle 60% vertically (avoiding end-caps)
    mid_band = fe_L[int(0.20 * fe_h) : int(0.80 * fe_h), :]
    col_fg = fe_fg[int(0.20 * fe_h) : int(0.80 * fe_h), :].mean(axis=0) > 0.75
    xs_fe = np.where(col_fg)[0]
    xl, xr = int(xs_fe[0]), int(xs_fe[-1])
    span_fe = xr - xl
    xl_in = xl + int(0.06 * span_fe)
    xr_in = xr - int(0.06 * span_fe)
    fe_prof = mid_band[:, xl_in:xr_in].mean(axis=0)
    fe_rs = np.interp(np.linspace(0, 1, 600), np.linspace(0, 1, len(fe_prof)), fe_prof)
    # Local high-frequency vertical edge density distinguishes thin single leaves from thick smooth foldout folded edges!
    fe_grad = np.abs(np.diff(mid_band[:, xl_in:xr_in], axis=1)).mean(axis=0)
    fe_grad_rs = np.interp(np.linspace(0, 1, 600), np.linspace(0, 1, len(fe_grad)), fe_grad)
    fe_edge_density = ndimage.gaussian_filter1d(fe_grad_rs, sigma=14.0)
    # Detect foldout-thickness bands (low edge frequency + bright flat folded strip)
    fe_fissure = ndimage.gaussian_filter1d(ndimage.gaussian_filter1d(fe_rs, sigma=20.0) - fe_rs, sigma=3.5)
    fe_peaks, fe_props = signal.find_peaks(fe_fissure, distance=18, prominence=max(2.5, 0.45 * float(np.std(fe_fissure))))

    # Spine S213: detect horizontal raised sewing-cord stations & endbands along vertical axis
    sp_arr = np.asarray(Image.open(scans_by_id["S213"]["image_path"]), dtype=np.float32) / 255.0
    sp_L = rgb2lab(sp_arr)[..., 0]
    sp_h, sp_w = sp_L.shape
    sp_fg = ndimage.binary_fill_holes(sp_L > 18.0)
    lbl_sp = label(sp_fg)
    c_sp = np.bincount(lbl_sp.ravel())
    c_sp[0] = 0
    sp_fg = lbl_sp == int(np.argmax(c_sp))
    ys_sp = np.where(sp_fg.mean(axis=1) > 0.35)[0]
    yt_sp, yb_sp = int(ys_sp[0]), int(ys_sp[-1])
    # Central spine column (avoiding side joint creases)
    sp_mid = sp_L[yt_sp:yb_sp, int(0.28 * sp_w) : int(0.72 * sp_w)]
    sp_prof = sp_mid.mean(axis=1)
    sp_rs = np.interp(np.linspace(0, 1, 600), np.linspace(0, 1, len(sp_prof)), sp_prof)
    sp_gy = np.abs(np.diff(sp_rs, prepend=sp_rs[0]))
    # Sewing stations produce sharp local brightness/shadow ridges (horizontal bands/creases)
    sp_ridge = ndimage.gaussian_filter1d(sp_gy, sigma=6.0)
    cord_peaks, cord_props = signal.find_peaks(
        sp_ridge, distance=45, prominence=max(0.25, 0.55 * float(np.std(sp_ridge)))
    )
    sewing_stations = [
        {
            "norm_height": round(int(p) / 599.0, 4),
            "prominence": round(float(cord_props["prominences"][i]), 3),
        }
        for i, p in enumerate(cord_peaks)
    ]

    # Map empirical folio gaps & foldout density onto normalized codex depth [0..1]
    content = [s for s in manifest["scans"] if s["is_content"]]
    n_c = len(content)
    foldout_norm_pos = [round(i / max(n_c - 1, 1), 3) for i, s in enumerate(content) if s["is_foldout"]]
    # Group contiguous missing folios into physical gap locations
    missing_gaps_norm = []
    mf = sorted(manifest["missing_folios"])
    if mf:
        run = [mf[0]]
        for n in mf[1:]:
            if n == run[-1] + 1:
                run.append(n)
            else:
                missing_gaps_norm.append({"missing_folios": run, "norm_pos": round(np.mean(run) / 116.0, 3)})
                run = [n]
        missing_gaps_norm.append({"missing_folios": run, "norm_pos": round(np.mean(run) / 116.0, 3)})

    # Find nearest Head/Tail fissure to each missing-folio gap position (checking both orientations)
    head_depths = [f["norm_depth"] for f in head["major_fissures"]]
    for g in missing_gaps_norm:
        pos = g["norm_pos"]
        g["nearest_head_fissure_dist"] = round(min(abs(d - pos) for d in head_depths), 4) if head_depths else None
        g["nearest_head_fissure_dist_rev"] = (
            round(min(abs((1.0 - d) - pos) for d in head_depths), 4) if head_depths else None
        )

    # Smoothness/thick-fold zone correlation with foldout distribution on Fore-edge S212
    fold_hist, _ = np.histogram(foldout_norm_pos, bins=20, range=(0.0, 1.0))
    fe_edge_20 = fe_edge_density.reshape(20, 30).mean(axis=1)
    # Thick foldout edges = LOWER high-frequency leaf striation density (or distinct folded-sheet jumps)
    fe_r, fe_p = stats.pearsonr(fold_hist, fe_edge_20)
    fe_r_rev, fe_p_rev = stats.pearsonr(fold_hist, fe_edge_20[::-1])

    summary = {
        "head_S210": {k: v for k, v in head.items() if not k.startswith("_")},
        "tail_S211": {k: v for k, v in tail.items() if not k.startswith("_")},
        "head_tail_correlation": {
            "pearson_r_same": round(float(r_same), 4),
            "p_same": float(f"{p_same:.3e}"),
            "pearson_r_reversed": round(float(r_flip), 4),
            "p_reversed": float(f"{p_flip:.3e}"),
        },
        "fore_edge_S212": {
            "image_size": [fe_w, fe_h],
            "x_bounds_inner": [xl_in, xr_in],
            "estimated_major_divisions": int(len(fe_peaks) + 1),
            "major_division_norm_depths": [round(int(p) / 599.0, 4) for p in fe_peaks],
            "foldout_density_vs_edge_freq_r_same": round(float(fe_r), 4),
            "foldout_density_vs_edge_freq_p_same": float(f"{fe_p:.3e}"),
            "foldout_density_vs_edge_freq_r_rev": round(float(fe_r_rev), 4),
            "foldout_density_vs_edge_freq_p_rev": float(f"{fe_p_rev:.3e}"),
        },
        "spine_S213": {
            "image_size": [sp_w, sp_h],
            "y_bounds": [yt_sp, yb_sp],
            "detected_horizontal_stations": len(sewing_stations),
            "stations": sewing_stations,
        },
        "missing_gap_norm_positions": missing_gaps_norm,
        "foldout_norm_positions_range": [min(foldout_norm_pos), max(foldout_norm_pos)] if foldout_norm_pos else [],
        "foldout_count": len(foldout_norm_pos),
    }
    artifacts = {
        "head": head,
        "tail": tail,
        "fe_bounds": (xl_in, xr_in),
        "fe_edge_density": fe_edge_density,
        "fe_fissure": fe_fissure,
        "fe_peaks": fe_peaks,
        "sp_bounds": (yt_sp, yb_sp),
        "sp_ridge": sp_ridge,
        "cord_peaks": cord_peaks,
        "foldout_norm_pos": foldout_norm_pos,
        "missing_gaps_norm": missing_gaps_norm,
    }
    return summary, artifacts


# ----------------------- VISUAL PROOF PLATES -----------------------

def render_chromatic_unmixing_plate(scan_ids: list[str], out_path: Path) -> None:
    """Render 4 representative scans x 7 columns (Original + 6 unmixed CIE-LAB layers)."""
    font_title = load_font(22)
    font_lbl = load_font(15)
    cw, ch = 210, 270
    pad = 10
    header_h = 68
    cols = ["Original"] + LAYER_NAMES
    W = pad + len(cols) * (cw + pad)
    H = header_h + len(scan_ids) * (ch + pad + 20) + pad

    canvas = Image.new("RGB", (W, H), (22, 22, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text((16, 12), "CIE-LAB / HSV Chromatic Unmixing — 6 Empirical Material Layers", fill=(242, 240, 232), font=font_title)
    for ci, name in enumerate(cols):
        x = pad + ci * (cw + pad)
        draw.text((x + 6, 44), name, fill=(210, 205, 195), font=font_lbl)

    for ri, sid in enumerate(scan_ids):
        p = ROOT / "data" / "scans" / f"{sid}.jpg"
        im = Image.open(p)
        im.thumbnail((800, 800), Image.Resampling.BILINEAR)
        arr = np.asarray(im, dtype=np.float32) / 255.0
        unmix = unmix_layers(arr, bg_size=101)
        y = header_h + ri * (ch + pad + 20)

        # Original
        orig_th = Image.fromarray((arr * 255).astype(np.uint8)).resize((cw, ch), Image.Resampling.BILINEAR)
        canvas.paste(orig_th, (pad, y))
        draw.text((pad + 4, y + ch + 2), f"{sid}", fill=(240, 235, 220), font=font_lbl)

        for ci, lname in enumerate(LAYER_NAMES, start=1):
            m = unmix["masks"][lname]
            frac = unmix["fractions"][lname] * 100.0
            bg = np.full((*m.shape, 3), 24, dtype=np.uint8)
            bg[unmix["fg"]] = np.array([50, 48, 44], dtype=np.uint8)
            if lname == "dark_ink":
                bg[m] = np.array([232, 224, 206], dtype=np.uint8)
            else:
                bg[m] = LAYER_COLORS[lname]
            layer_th = Image.fromarray(bg).resize((cw, ch), Image.Resampling.NEAREST)
            x = pad + ci * (cw + pad)
            canvas.paste(layer_th, (x, y))
            draw.text((x + 4, y + ch + 2), f"{frac:5.2f}%", fill=(220, 220, 215), font=font_lbl)

    canvas.save(out_path)


def render_layout_timeline_plate(per_scan: list[dict[str, Any]], missing_folios: list[int], out_path: Path) -> None:
    """Render full 205-scan empirical codex layout genre strip, pigment bars, foldouts & gaps."""
    font_title = load_font(22)
    font_lbl = load_font(14)
    n = len(per_scan)
    bar_w = 6
    left = 150
    right = 40
    W = left + n * bar_w + right
    H = 540
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 14), f"Empirical Codex Map ({n} Content Scans S004..S208): Layout Genres, Pigment Chemistry, Foldouts & Gaps", fill=(245, 242, 234), font=font_title)

    genre_colors = {
        "botanical_single": (58, 168, 102),
        "radial_wheel": (228, 178, 56),
        "miniature_grid_catalog": (196, 72, 58),
        "conduit_figures": (64, 134, 210),
        "dense_text_starred": (156, 138, 198),
    }

    # Strip 1: Empirical layout class
    y_g0, y_g1 = 80, 140
    draw.text((20, y_g0 + 18), "Layout Genre", fill=(220, 220, 215), font=font_lbl)
    for i, rec in enumerate(per_scan):
        x = left + i * bar_w
        c = genre_colors[rec["layout_class"]]
        draw.rectangle([x, y_g0, x + bar_w - 1, y_g1], fill=c)

    # Strip 2: Stacked pigment fractions (green, rust_red, blue, ochre_wash)
    y_p0, y_p1 = 165, 315
    draw.text((20, y_p0 + 60), "Pigment Wash %", fill=(220, 220, 215), font=font_lbl)
    draw.text((20, y_p0 + 80), "(max 25% scale)", fill=(160, 160, 155), font=font_lbl)
    draw.rectangle([left, y_p0, left + n * bar_w, y_p1], outline=(70, 72, 80))
    for i, rec in enumerate(per_scan):
        x = left + i * bar_w
        lf = rec["layer_fractions"]
        y_cur = y_p1
        for lname in ("green", "rust_red", "blue", "ochre_wash"):
            h_px = int(round(min(lf[lname], 0.25) / 0.25 * (y_p1 - y_p0)))
            if h_px > 0:
                c = tuple(int(v) for v in LAYER_COLORS[lname])
                draw.rectangle([x, max(y_p0, y_cur - h_px), x + bar_w - 1, y_cur], fill=c)
                y_cur = max(y_p0, y_cur - h_px)

    # Strip 3: Dark ink density
    y_i0, y_i1 = 335, 425
    draw.text((20, y_i0 + 35), "Dark Ink %", fill=(220, 220, 215), font=font_lbl)
    draw.rectangle([left, y_i0, left + n * bar_w, y_i1], outline=(70, 72, 80))
    for i, rec in enumerate(per_scan):
        x = left + i * bar_w
        frac = min(rec["layer_fractions"]["dark_ink"], 0.35) / 0.35
        h_px = int(round(frac * (y_i1 - y_i0)))
        draw.rectangle([x, y_i1 - h_px, x + bar_w - 1, y_i1], fill=(195, 190, 178))

    # Strip 4: Foldouts & Missing-Folio Gap markers
    y_f0, y_f1 = 445, 470
    draw.text((20, y_f0 + 4), "Foldouts / Gaps", fill=(220, 220, 215), font=font_lbl)
    for i, rec in enumerate(per_scan):
        x = left + i * bar_w
        if rec["is_foldout"]:
            draw.rectangle([x, y_f0, x + bar_w - 1, y_f0 + 11], fill=(242, 198, 65))
        if i > 0:
            prev_n = per_scan[i - 1]["folio_num"]
            cur_n = rec["folio_num"]
            if prev_n is not None and cur_n is not None and cur_n > prev_n + 1:
                draw.line([x, y_g0 - 8, x, y_f1 + 4], fill=(255, 70, 70), width=2)
                draw.text((x - 10, y_f0 + 14), f"-{cur_n - prev_n - 1}", fill=(255, 110, 110), font=font_lbl)
        if i % 20 == 0:
            draw.text((x - 6, 480), rec["scan_id"], fill=(165, 165, 160), font=font_lbl)

    # Legend
    lx = left
    for cls, c in genre_colors.items():
        cnt = sum(1 for r in per_scan if r["layout_class"] == cls)
        draw.rectangle([lx, 508, lx + 16, 524], fill=c)
        txt = f"{cls} ({cnt})"
        draw.text((lx + 22, 507), txt, fill=(230, 230, 224), font=font_lbl)
        lx += 22 + len(txt) * 8 + 20

    canvas.save(out_path)


def render_stratigraphy_plate(strat_summary: dict[str, Any], out_path: Path) -> None:
    """Render zoomed native-res ink-vs-paint crossing crops + wrap-margin overlays."""
    font_title = load_font(22)
    font_sub = load_font(16)
    font_sm = load_font(14)
    W, H = 1480, 780
    canvas = Image.new("RGB", (W, H), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 14), "Ink-vs-Paint Stratigraphy & Text-to-Drawing Wrap Margin Proof", fill=(244, 240, 232), font=font_title)

    # Left half: zoomed native-res crossing crops on S005 (green/ochre), S162 (rust/green), S183 (blue/rust)
    draw.text((20, 52), "A. Native-Resolution Crossing Crops (Ink Stroke vs Pigment Wash)", fill=(220, 215, 200), font=font_sub)
    crop_specs = [
        ("S005", "green", "S005 green leaf wash"),
        ("S162", "rust_red", "S162 rust-red vessel"),
        ("S183", "blue", "S183 blue vessel"),
        ("S145", "green", "S145 green basin"),
    ]
    cw = 320
    ch = 250
    for idx, (sid, hue, label_txt) in enumerate(crop_specs):
        row, col = divmod(idx, 2)
        arr = np.asarray(Image.open(ROOT / "data" / "scans" / f"{sid}.jpg"), dtype=np.float32) / 255.0
        unmix = unmix_layers(arr, bg_size=181)
        hue_m = unmix["masks"][hue]
        L_u8 = np.clip(unmix["lab"][..., 0] * 2.55, 0, 255).astype(np.uint8)
        bh = white_tophat(255 - L_u8, disk(5)).astype(np.float32) / 2.55
        cross = (bh > 11.0) & erosion(hue_m, disk(2))
        # Pick 160x125 window with highest crossing density
        win = ndimage.uniform_filter(cross.astype(np.float32), size=(125, 160))
        cy, cx = np.unravel_index(int(np.argmax(win)), win.shape)
        y0 = max(0, min(arr.shape[0] - 125, cy - 62))
        x0 = max(0, min(arr.shape[1] - 160, cx - 80))
        patch = (arr[y0 : y0 + 125, x0 : x0 + 160] * 255).astype(np.uint8)
        zoom = Image.fromarray(patch).resize((cw, ch), Image.Resampling.NEAREST)
        px = 20 + col * (cw + 16)
        py = 86 + row * (ch + 38)
        canvas.paste(zoom, (px, py))
        draw.rectangle([px, py, px + cw, py + ch], outline=(110, 115, 125), width=2)
        draw.text((px + 4, py + ch + 4), label_txt, fill=(225, 222, 212), font=font_sm)

    # Right half: Wrap margin overlay on S005 & S145 + quantitative summary bars
    draw.text((730, 52), "B. Text-to-Drawing Wrap Contours (Drawing First vs Null Shift)", fill=(220, 215, 200), font=font_sub)
    for idx, sid in enumerate(["S005", "S145"]):
        im = Image.open(ROOT / "data" / "scans" / f"{sid}.jpg")
        im.thumbnail((900, 900), Image.Resampling.BILINEAR)
        arr = np.asarray(im, dtype=np.float32) / 255.0
        unmix = unmix_layers(arr, bg_size=121)
        paint_m = unmix["masks"]["green"] | unmix["masks"]["rust_red"] | unmix["masks"]["blue"] | unmix["masks"]["ochre_wash"]
        ink_m = unmix["masks"]["dark_ink"]
        vis = (arr * 255).astype(np.uint8).copy()
        # Highlight paint contour in cyan, text-like ink in amber
        edge = dilation(paint_m, disk(2)) & (~paint_m)
        vis[edge] = [40, 225, 245]
        lbl_i = label(closing(ink_m & (~paint_m), disk(1)))
        for rp in regionprops(lbl_i):
            bh_c = rp.bbox[2] - rp.bbox[0]
            bw_c = rp.bbox[3] - rp.bbox[1]
            if 10 <= rp.area <= 700 and 6 <= bh_c <= 65 and 4 <= bw_c <= 110:
                vis[rp.coords[:, 0], rp.coords[:, 1]] = [255, 185, 50]
        panel = Image.fromarray(vis).resize((345, 445), Image.Resampling.BILINEAR)
        px = 730 + idx * 365
        py = 86
        canvas.paste(panel, (px, py))
        draw.rectangle([px, py, px + 345, py + 445], outline=(110, 115, 125), width=2)
        draw.text((px + 4, py + 450), f"{sid}: cyan=paint contour, amber=text", fill=(215, 215, 210), font=font_sm)

    # Bottom quantitative summary box
    box_y = 665
    draw.rectangle([20, box_y, W - 20, H - 18], fill=(30, 33, 40), outline=(90, 95, 108))
    wrap = strat_summary["wrap_margin_test"]
    cross = strat_summary["crossing_test"]
    lines = [
        f"Crossing Tint Projection (pooled across {cross['n_pages']} painted pages): median = {cross['pooled_tint_projection_median']}  (0=ink over paint, >0=paint over ink)  |  p={cross['wilcoxon_p_gt_zero']}  |  verdict: {cross['inferred_order']}",
        f"Per-Hue Medians: " + "  ".join(f"{h}={v['tint_projection_median']:+.3f} (n={v['n_pages']})" for h, v in cross["by_hue"].items()),
        f"Text-Wrap Avoidance ({wrap['n_pages']} pages): obs overlap = {wrap['mean_obs_overlap']:.4f} vs null shift = {wrap['mean_null_overlap']:.4f} (ratio={wrap['mean_avoidance_ratio']:.3f}, p={wrap['wilcoxon_p_obs_lt_null']})  |  mean contour r = {wrap['mean_contour_track_r']}  |  verdict: {wrap['inferred_order']}",
    ]
    for i, ln in enumerate(lines):
        draw.text((34, box_y + 14 + i * 26), ln, fill=(238, 236, 226), font=font_sm)

    canvas.save(out_path)


def render_bleed_offset_plate(
    bleed_summary: dict[str, Any], bleed_artifacts: dict[str, Any], out_path: Path
) -> None:
    """Render top bleed registration visual + NCC distribution histogram (bleed vs offset vs gap vs null)."""
    font_title = load_font(22)
    font_sub = load_font(16)
    font_sm = load_font(14)
    W, H = 1440, 620
    canvas = Image.new("RGB", (W, H), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 14), "Recto-Verso Bleed-Through & Wet-Offset Registration Forensics", fill=(244, 240, 232), font=font_title)

    # Left: top bleed pair visual (or S115 if present in top pairs)
    by_fv = bleed_artifacts["by_fv"]
    pair = bleed_artifacts["top_bleed"][0] if bleed_artifacts["top_bleed"] else None
    if pair:
        fn = pair["folio_num"]
        r_rec = by_fv[(fn, "r")]
        v_rec = by_fv[(fn, "v")]
        b_map = r_rec["_bleed_sm"]
        s_map = np.fliplr(v_rec["_strong_sm"])
        dy, dx = pair["shift_rv"]
        s_aligned = np.roll(np.roll(s_map, dy, axis=0), dx, axis=1)

        def _norm_u8(m: np.ndarray) -> np.ndarray:
            p99 = float(np.percentile(m, 99.5)) + 1e-6
            return np.clip(m / p99 * 255, 0, 255).astype(np.uint8)

        b_u = _norm_u8(b_map)
        s_u = _norm_u8(s_aligned)
        ov = np.stack([s_u, b_u, np.zeros_like(b_u)], axis=-1)

        panels = [
            (Image.fromarray(np.stack([b_u]*3, axis=-1)), f"Faint bleed on {fn}r ({r_rec['scan_id']})"),
            (Image.fromarray(np.stack([s_u]*3, axis=-1)), f"Flipped ink/paint {fn}v ({v_rec['scan_id']})"),
            (Image.fromarray(ov), f"Overlay NCC={pair['ncc_sym']:.3f} shift={pair['shift_rv']}"),
        ]
        for i, (pim, txt) in enumerate(panels):
            pim_r = pim.resize((240, 320), Image.Resampling.BILINEAR)
            px = 20 + i * 258
            canvas.paste(pim_r, (px, 86))
            draw.rectangle([px, 86, px + 240, 406], outline=(105, 110, 120), width=2)
            draw.text((px + 2, 412), txt, fill=(225, 222, 212), font=font_sm)
        draw.text((20, 52), f"A. Strongest Recto-Verso Bleed Registration (Folio {fn})", fill=(220, 215, 200), font=font_sub)

    # Right: Histogram comparing Bleed, Intact Offset, Missing-Gap Offset, and Null Control
    hx0, hy0, hx1, hy1 = 820, 86, 1410, 406
    draw.text((hx0, 52), "B. Peak FFT-NCC Distribution vs Mismatched Null", fill=(220, 215, 200), font=font_sub)
    draw.rectangle([hx0, hy0, hx1, hy1], fill=(28, 30, 36), outline=(100, 105, 118), width=2)

    all_vals = (
        bleed_summary["bleed_nccs_hist"]
        + bleed_summary["intact_nccs_hist"]
        + bleed_summary["null_nccs_hist"]
    )
    vmin = max(-0.05, min(all_vals) - 0.02)
    vmax = min(0.85, max(all_vals) + 0.03)
    bins = np.linspace(vmin, vmax, 24)
    series = [
        ("Null mismatched", bleed_summary["null_nccs_hist"], (140, 145, 155)),
        ("Intact offset Xv<->(X+1)r", bleed_summary["intact_nccs_hist"], (68, 168, 225)),
        ("Vellum bleed Xr<->Xv", bleed_summary["bleed_nccs_hist"], (68, 205, 120)),
    ]
    max_d = 0.0
    hists = []
    for name, vals, col in series:
        cnt, _ = np.histogram(vals, bins=bins, density=True)
        max_d = max(max_d, float(cnt.max()) if len(cnt) else 1.0)
        hists.append((name, cnt, col))

    for name, cnt, col in hists:
        pts = []
        for bi in range(len(cnt)):
            cx = hx0 + int((bi + 0.5) / len(cnt) * (hx1 - hx0))
            cy = hy1 - int((cnt[bi] / (max_d + 1e-6)) * (hy1 - hy0 - 20))
            pts.append((cx, cy))
        if len(pts) >= 2:
            draw.line(pts, fill=col, width=3)

    # Mark missing-gap pairs as red vertical ticks along bottom
    for gp in bleed_summary["missing_gap_pairs"]:
        gx = hx0 + int(np.clip((gp["ncc_sym"] - vmin) / (vmax - vmin + 1e-6), 0, 1) * (hx1 - hx0))
        draw.line([gx, hy1 - 18, gx, hy1], fill=(255, 76, 76), width=3)

    # Axis ticks & legend
    for f in (0.0, 0.25, 0.5, 0.75, 1.0):
        tx = hx0 + int(f * (hx1 - hx0))
        val = vmin + f * (vmax - vmin)
        draw.text((tx - 16, hy1 + 6), f"{val:.2f}", fill=(180, 180, 175), font=font_sm)
    for idx, (name, _, col) in enumerate(hists):
        draw.line([hx0 + 16, hy0 + 18 + idx * 22, hx0 + 42, hy0 + 18 + idx * 22], fill=col, width=3)
        draw.text((hx0 + 50, hy0 + 10 + idx * 22), name, fill=(230, 228, 220), font=font_sm)
    draw.line([hx0 + 16, hy0 + 84, hx0 + 42, hy0 + 84], fill=(255, 76, 76), width=3)
    draw.text((hx0 + 50, hy0 + 76), "Missing-folio gap pairs (ticks)", fill=(255, 150, 150), font=font_sm)

    # Bottom metrics summary box
    rv = bleed_summary["recto_verso_bleed"]
    io = bleed_summary["intact_wet_offset"]
    mg = bleed_summary["missing_gap_offset"]
    nc = bleed_summary["null_control"]
    by = 456
    draw.rectangle([20, by, W - 20, H - 18], fill=(30, 33, 40), outline=(90, 95, 108))
    rows = [
        f"Null Mismatched Control (n={nc['n']}): mean NCC = {nc['mean']:.4f} ± {nc['std']:.4f}",
        f"Recto-Verso Vellum Bleed Xr<->Xv (n={rv['n']}): mean NCC = {rv['mean']:.4f}  |  z = {rv['z_vs_null']:+.2f}  |  Mann-Whitney p = {rv['mannwhitney_p']}",
        f"Intact Wet-Offset Xv<->(X+1)r (n={io['n']}): mean NCC = {io['mean']:.4f}  |  z = {io['z_vs_null']:+.2f}  |  Mann-Whitney p = {io['mannwhitney_p']}",
        f"Missing-Folio Gap Pairs (n={mg['n']}): mean NCC = {mg['mean']:.4f}  |  z = {mg['z_vs_null']:+.2f}  |  Intact > Gap p = {bleed_summary['intact_vs_gap_mannwhitney_p']}",
        "Gap Pairs: " + ", ".join(f"{g['left_folio']}-{g['right_folio']} ({g['ncc_sym']:.3f})" for g in bleed_summary["missing_gap_pairs"]),
    ]
    for i, ln in enumerate(rows):
        draw.text((34, by + 12 + i * 26), ln, fill=(238, 236, 226), font=font_sm)

    canvas.save(out_path)


def render_binding_3d_plate(
    binding_summary: dict[str, Any], binding_artifacts: dict[str, Any], out_path: Path
) -> None:
    """Render composite 3D binding edge forensics plate (S210 Head, S211 Tail, S212 Fore-edge, S213 Spine)."""
    font_title = load_font(22)
    font_sub = load_font(16)
    font_sm = load_font(14)
    W, H = 1520, 960
    canvas = Image.new("RGB", (W, H), (18, 20, 24))
    draw = ImageDraw.Draw(canvas)
    draw.text((20, 14), "3D Binding Edge Forensics: Head (S210), Tail (S211), Fore-Edge (S212) & Spine (S213)", fill=(244, 240, 232), font=font_title)

    # Top-left: S210 Head with detected major quire fissure lines
    for row_i, (sid, key, title) in enumerate([
        ("S210", "head", f"S210 [Head] — est. {binding_summary['head_S210']['estimated_major_quires_mean_profile']} major gatherings ({binding_summary['head_S210']['estimated_spine_quires']} spine-side)"),
        ("S211", "tail", f"S211 [Tail] — est. {binding_summary['tail_S211']['estimated_major_quires_mean_profile']} major gatherings ({binding_summary['tail_S211']['estimated_spine_quires']} spine-side)"),
    ]):
        im = Image.open(ROOT / "data" / "scans" / f"{sid}.jpg")
        pw, ph = 820, 354
        sy = 78 + row_i * 412
        sx = 20
        sc_x = pw / im.width
        sc_y = ph / im.height
        canvas.paste(im.resize((pw, ph), Image.Resampling.BILINEAR), (sx, sy))
        ov = ImageDraw.Draw(canvas)
        art = binding_artifacts[key]
        bounds = art["strip_x_bounds"]
        if bounds:
            yt_mean = int(np.mean([b[1] for b in bounds]) * sc_y)
            yb_mean = int(np.mean([b[2] for b in bounds]) * sc_y)
            x_left = int(bounds[0][0] * sc_x)
            x_right = int(bounds[-1][0] * sc_x)
            for fis in binding_summary[f"{key}_{sid}"]["major_fissures"]:
                yy = sy + yt_mean + int(fis["norm_depth"] * (yb_mean - yt_mean))
                ov.line([sx + x_left, yy, sx + x_right, yy], fill=(64, 235, 195), width=2)
            # Mark missing-folio normalized depths on left spine strip
            for g in binding_artifacts["missing_gaps_norm"]:
                yy = sy + yt_mean + int(g["norm_pos"] * (yb_mean - yt_mean))
                ov.polygon([(sx + x_left - 12, yy - 5), (sx + x_left - 2, yy), (sx + x_left - 12, yy + 5)], fill=(255, 78, 78))
        ov.rectangle([sx, sy, sx + pw, sy + ph], outline=(105, 110, 122), width=2)
        ov.text((sx, sy - 24), title, fill=(230, 226, 214), font=font_sub)

        # Plot fissure signal curve beside each scan
        gx0, gy0, gx1, gy1 = sx + pw + 12, sy, sx + pw + 150, sy + ph
        ov.rectangle([gx0, gy0, gx1, gy1], fill=(26, 28, 34), outline=(85, 90, 102))
        sig = art["spine_sig"] if "spine_sig" in art else art["_spine_sig"]
        smin, smax = float(sig.min()), float(sig.max()) + 1e-6
        pts = [
            (gx0 + int((v - smin) / (smax - smin) * (gx1 - gx0 - 10)) + 5, gy0 + int(i / 599.0 * ph))
            for i, v in enumerate(sig)
        ]
        ov.line(pts, fill=(85, 220, 200), width=2)
        ov.text((gx0 + 6, gy0 + 4), "Spine fissure", fill=(180, 210, 205), font=font_sm)

    # Bottom info line under Head/Tail
    htc = binding_summary["head_tail_correlation"]
    draw.text(
        (20, 886),
        f"Head-Tail profile correlation: r_same = {htc['pearson_r_same']} (p={htc['p_same']})  |  r_rev = {htc['pearson_r_reversed']} (p={htc['p_reversed']})  |  cyan=quire fissures, red triangles=missing-folio gap positions",
        fill=(228, 225, 215),
        font=font_sm,
    )

    # Right column: S212 Fore-edge and S213 Spine side-by-side
    for idx, (sid, title, mark_type) in enumerate([
        ("S212", "S212 [Fore-edge]", "fore"),
        ("S213", "S213 [Spine]", "spine"),
    ]):
        im = Image.open(ROOT / "data" / "scans" / f"{sid}.jpg")
        ph = 760
        pw = int(round(im.width * (ph / im.height)))
        sx = 1025 + idx * 245
        sy = 78
        sc_x = pw / im.width
        sc_y = ph / im.height
        canvas.paste(im.resize((pw, ph), Image.Resampling.BILINEAR), (sx, sy))
        ov = ImageDraw.Draw(canvas)
        if mark_type == "fore":
            xl_in, xr_in = binding_artifacts["fe_bounds"]
            for p in binding_artifacts["fe_peaks"]:
                xx = sx + int((xl_in + (p / 599.0) * (xr_in - xl_in)) * sc_x)
                ov.line([xx, sy + 40, xx, sy + ph - 40], fill=(242, 198, 65), width=2)
            # Overlay foldout density strip across top
            f_pos = binding_artifacts["foldout_norm_pos"]
            for fp in f_pos:
                xx = sx + int((xl_in + fp * (xr_in - xl_in)) * sc_x)
                ov.line([xx, sy + 6, xx, sy + 24], fill=(64, 210, 255), width=2)
        else:
            yt_sp, yb_sp = binding_artifacts["sp_bounds"]
            for p in binding_artifacts["cord_peaks"]:
                yy = sy + int((yt_sp + (p / 599.0) * (yb_sp - yt_sp)) * sc_y)
                ov.line([sx + 10, yy, sx + pw - 10, yy], fill=(255, 118, 72), width=3)
        ov.rectangle([sx, sy, sx + pw, sy + ph], outline=(105, 110, 122), width=2)
        ov.text((sx, sy - 24), title, fill=(230, 226, 214), font=font_sub)

    fe_s = binding_summary["fore_edge_S212"]
    sp_s = binding_summary["spine_S213"]
    draw.text(
        (1025, 850),
        f"Fore-edge: {fe_s['estimated_major_divisions']} divisions | foldout vs edge-freq r={fe_s['foldout_density_vs_edge_freq_r_same']} (rev={fe_s['foldout_density_vs_edge_freq_r_rev']})",
        fill=(228, 225, 215),
        font=font_sm,
    )
    draw.text(
        (1025, 874),
        f"Spine: {sp_s['detected_horizontal_stations']} horizontal cord/endband stations detected",
        fill=(228, 225, 215),
        font=font_sm,
    )

    canvas.save(out_path)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PLATES_DIR.mkdir(parents=True, exist_ok=True)

    with MANIFEST_PATH.open("r", encoding="utf-8") as f:
        manifest = json.load(f)
    content_scans = [s for s in manifest["scans"] if s["is_content"]]
    missing_folios = manifest["missing_folios"]
    n_workers = min(max(1, (os.cpu_count() or 4) - 2), 16)
    print(f"[codicology] Processing {len(content_scans)} content scans using {n_workers} workers...")

    with mp.Pool(processes=n_workers) as pool:
        per_scan = pool.map(_process_single_scan, content_scans)
    per_scan.sort(key=lambda r: r["pdf_page"])

    # --- 1. Aggregate Chromatic & Layout Statistics ---
    layout_counts = {c: 0 for c in LAYOUT_CLASSES}
    for r in per_scan:
        layout_counts[r["layout_class"]] += 1

    mean_layer_fracs = {
        lname: round(float(np.mean([r["layer_fractions"][lname] for r in per_scan])), 5)
        for lname in LAYER_NAMES
    }
    by_layout_pigments = {}
    for cls in LAYOUT_CLASSES:
        sub = [r for r in per_scan if r["layout_class"] == cls]
        if sub:
            by_layout_pigments[cls] = {
                "count": len(sub),
                "mean_fractions": {
                    lname: round(float(np.mean([r["layer_fractions"][lname] for r in sub])), 5)
                    for lname in LAYER_NAMES
                },
                "sample_scans": [r["scan_id"] for r in sub[:8]],
            }

    # --- 2. Ink-vs-Paint Stratigraphy (native resolution across painted pages) ---
    painted_scans = [
        s
        for s, r in zip(content_scans, per_scan)
        if sum(r["layer_fractions"][h] for h in ("green", "rust_red", "blue", "ochre_wash")) >= 0.03
        and not r["is_sparse"]
    ]
    # Run across up to 80 diverse painted pages spanning the whole codex (evenly sampled if > 80)
    if len(painted_scans) > 80:
        idxs = np.linspace(0, len(painted_scans) - 1, 80, dtype=int)
        strat_targets = [painted_scans[i] for i in idxs]
    else:
        strat_targets = painted_scans
    print(f"[codicology] Running native-res ink-vs-paint stratigraphy on {len(strat_targets)} painted scans...")
    with mp.Pool(processes=n_workers) as pool:
        strat_raw = [x for x in pool.map(analyze_stratigraphy_for_scan, strat_targets) if x is not None]

    pooled_page_tints = [
        s["crossing_pooled_tint_median"] for s in strat_raw if s["crossing_pooled_tint_median"] is not None
    ]
    if len(pooled_page_tints) >= 5:
        _, p_tint_gt0 = stats.wilcoxon(pooled_page_tints, alternative="greater")
        p_tint_gt0 = float(f"{p_tint_gt0:.3e}")
        tint_med = float(np.median(pooled_page_tints))
        tint_mean = float(np.mean(pooled_page_tints))
    else:
        p_tint_gt0, tint_med, tint_mean = None, None, None

    by_hue_summary = {}
    for hue in ("green", "rust_red", "blue", "ochre_wash"):
        vals = [
            s["crossing_by_hue"][hue]["tint_projection_median"]
            for s in strat_raw
            if hue in s["crossing_by_hue"]
        ]
        dl_vals = [
            s["crossing_by_hue"][hue]["dL_shift_vs_bare_ink"]
            for s in strat_raw
            if hue in s["crossing_by_hue"]
        ]
        if vals:
            _, p_h = stats.wilcoxon(vals, alternative="greater") if len(vals) >= 5 else (0.0, 1.0)
            by_hue_summary[hue] = {
                "n_pages": len(vals),
                "tint_projection_median": round(float(np.median(vals)), 4),
                "tint_projection_mean": round(float(np.mean(vals)), 4),
                "dL_shift_median": round(float(np.median(dl_vals)), 2),
                "wilcoxon_p_gt_zero": float(f"{p_h:.3e}"),
            }

    wrap_pages = [s["wrap_stats"] for s in strat_raw if s["wrap_stats"] is not None]
    obs_ovs = [w["obs_overlap_rate"] for w in wrap_pages]
    null_ovs = [w["null_overlap_rate"] for w in wrap_pages]
    track_rs = [w["contour_track_r"] for w in wrap_pages if w["contour_track_r"] is not None]
    gaps = [w["wrap_gap_median_px_halfres"] for w in wrap_pages if w["wrap_gap_median_px_halfres"] is not None]
    if len(wrap_pages) >= 5:
        _, p_wrap = stats.wilcoxon(obs_ovs, null_ovs, alternative="less")
        p_wrap = float(f"{p_wrap:.3e}")
    else:
        p_wrap = None

    hole_fracs = [
        s["crossing_by_hue"][h]["hole_stroke_frac"]
        for s in strat_raw
        for h in s["crossing_by_hue"]
    ]
    if tint_med is not None and tint_med > 0.20 and (p_tint_gt0 is not None and p_tint_gt0 < 0.01):
        inferred_paint_order = "paint_over_ink (pigment wash overlaps dark outline strokes)"
    elif tint_med is not None and tint_med < 0.08:
        inferred_paint_order = "ink_over_paint (opaque dark strokes sit atop pigment)"
    else:
        inferred_paint_order = "mixed_or_translucent_wash_over_ink"

    inferred_wrap_order = (
        "drawing_before_text (text wraps tightly around contours)"
        if (p_wrap is not None and p_wrap < 0.01 and float(np.mean(obs_ovs)) < 0.75 * float(np.mean(null_ovs)))
        else "inconclusive_or_simultaneous"
    )

    stratigraphy_summary = {
        "crossing_test": {
            "n_pages": len(pooled_page_tints),
            "pooled_tint_projection_median": round(tint_med, 4) if tint_med is not None else None,
            "pooled_tint_projection_mean": round(tint_mean, 4) if tint_mean is not None else None,
            "mean_hole_stroke_frac": round(float(np.mean(hole_fracs)), 4) if hole_fracs else None,
            "wilcoxon_p_gt_zero": p_tint_gt0,
            "by_hue": by_hue_summary,
            "inferred_order": inferred_paint_order,
        },
        "wrap_margin_test": {
            "n_pages": len(wrap_pages),
            "mean_obs_overlap": round(float(np.mean(obs_ovs)), 4) if obs_ovs else None,
            "mean_null_overlap": round(float(np.mean(null_ovs)), 4) if null_ovs else None,
            "mean_avoidance_ratio": (
                round(float(np.mean(obs_ovs) / (np.mean(null_ovs) + 1e-6)), 4) if obs_ovs else None
            ),
            "mean_obs_clean_row_frac": (
                round(float(np.mean([w["obs_clean_row_frac"] for w in wrap_pages])), 4) if wrap_pages else None
            ),
            "mean_null_clean_row_frac": (
                round(float(np.mean([w["null_clean_row_frac"] for w in wrap_pages])), 4) if wrap_pages else None
            ),
            "median_wrap_gap_px_halfres": round(float(np.median(gaps)), 2) if gaps else None,
            "mean_contour_track_r": round(float(np.mean(track_rs)), 4) if track_rs else None,
            "wilcoxon_p_obs_lt_null": p_wrap,
            "inferred_order": inferred_wrap_order,
        },
        "per_page_samples": strat_raw,
    }

    # --- 3. Recto-Verso Bleed-Through & Wet-Offset Registration ---
    print("[codicology] Running recto-verso bleed-through & wet-offset FFT registration...")
    bleed_summary, bleed_artifacts = run_bleed_offset_analysis(per_scan, missing_folios)

    # --- 4. 3D Binding Edge Forensics ---
    print("[codicology] Running 3D binding edge forensics on S210..S213...")
    binding_summary, binding_artifacts = analyze_binding_edges(manifest)

    # --- 5. Visual Proof Plates ---
    print("[codicology] Rendering visual proof plates...")
    plate_paths = {
        "chromatic_unmixing": str(PLATES_DIR / "chromatic_unmixing_plate.png"),
        "codex_layout_timeline": str(PLATES_DIR / "codex_layout_timeline.png"),
        "stratigraphy_proof": str(PLATES_DIR / "stratigraphy_proof_plate.png"),
        "bleed_offset": str(PLATES_DIR / "bleed_offset_plate.png"),
        "binding_3d_forensics": str(PLATES_DIR / "binding_3d_forensics_plate.png"),
    }
    render_chromatic_unmixing_plate(["S005", "S115", "S145", "S162"], Path(plate_paths["chromatic_unmixing"]))
    render_layout_timeline_plate(per_scan, missing_folios, Path(plate_paths["codex_layout_timeline"]))
    render_stratigraphy_plate(stratigraphy_summary, Path(plate_paths["stratigraphy_proof"]))
    render_bleed_offset_plate(bleed_summary, bleed_artifacts, Path(plate_paths["bleed_offset"]))
    render_binding_3d_plate(binding_summary, binding_artifacts, Path(plate_paths["binding_3d_forensics"]))

    # Strip internal image arrays before writing JSON
    per_scan_clean = [
        {k: v for k, v in rec.items() if not k.startswith("_")} for rec in per_scan
    ]
    results = {
        "metadata": {
            "total_content_scans": len(per_scan_clean),
            "foldout_count": sum(1 for r in per_scan_clean if r["is_foldout"]),
            "missing_folios": missing_folios,
            "layers": LAYER_NAMES,
            "layout_classes": LAYOUT_CLASSES,
            "method_note": "Strictly empirical pixel/geometry analysis; zero external knowledge.",
        },
        "chromatic_summary": {
            "global_mean_fractions": mean_layer_fracs,
            "by_layout_class": by_layout_pigments,
        },
        "layout_summary": {
            "counts": layout_counts,
            "foldout_scan_ids": [r["scan_id"] for r in per_scan_clean if r["is_foldout"]],
            "radial_wheel_scan_ids": [r["scan_id"] for r in per_scan_clean if r["layout_class"] == "radial_wheel"],
        },
        "stratigraphy": stratigraphy_summary,
        "bleed_and_offset": bleed_summary,
        "binding_3d_forensics": binding_summary,
        "plates": plate_paths,
        "per_scan": per_scan_clean,
    }

    tmp_path = RESULTS_PATH.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    os.replace(tmp_path, RESULTS_PATH)

    print(f"[codicology] Done! Results saved to {RESULTS_PATH}")
    print("  Layout counts:", layout_counts)
    print("  Crossing tint proj median:", stratigraphy_summary["crossing_test"]["pooled_tint_projection_median"],
          "p=", stratigraphy_summary["crossing_test"]["wilcoxon_p_gt_zero"])
    print("  Wrap obs vs null overlap:", stratigraphy_summary["wrap_margin_test"]["mean_obs_overlap"],
          "vs", stratigraphy_summary["wrap_margin_test"]["mean_null_overlap"],
          "p=", stratigraphy_summary["wrap_margin_test"]["wilcoxon_p_obs_lt_null"])
    print("  Bleed NCC:", bleed_summary["recto_verso_bleed"]["mean"],
          "z=", bleed_summary["recto_verso_bleed"]["z_vs_null"],
          "Offset NCC:", bleed_summary["intact_wet_offset"]["mean"],
          "Gap NCC:", bleed_summary["missing_gap_offset"]["mean"],
          "Null NCC:", bleed_summary["null_control"]["mean"])
    print("  Head/Tail quires:", binding_summary["head_S210"]["estimated_major_quires_mean_profile"],
          "/", binding_summary["tail_S211"]["estimated_major_quires_mean_profile"],
          "Spine stations:", binding_summary["spine_S213"]["detected_horizontal_stations"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
