"""Context-aware layout segmentation and polar ring unwrapping for scanned pages.

Masks out non-text illustrations, pigment washes, and page frames; detects
concentric radial wheels and unwraps them in polar (r, theta) coordinates; and
segments dark-ink tokens into 5 explicit contexts:
  - para_initial
  - line_body
  - line_final
  - ring_polar
  - micro_label

Strictly empirical pixel/geometry analysis with zero external references.
"""

from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage.feature import canny
from skimage.transform import hough_circle, hough_circle_peaks

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.glyph_topology import (  # noqa: E402
    assign_radicals,
    cluster_and_score_mdl,
    decompose_token_crop,
    extract_primitive_features,
    features_to_vector,
    render_codebook_sprite_sheet,
    render_radical_exemplar,
)


@dataclass
class RingBand:
    cx: float
    cy: float
    r_in: float
    r_out: float
    ring_idx: int
    coverage: float


@dataclass
class RawToken:
    context: str
    line_idx: int
    pos_in_line: int
    line_len: int
    bbox: Tuple[int, int, int, int]  # (x, y, w, h) in original page coords
    crop: np.ndarray  # binary ink mask (bool)
    line_h: float
    token_y_top: float
    ring_idx: Optional[int] = None
    theta_deg: Optional[float] = None


def atomic_write_json(path: Path, payload: dict) -> None:
    """Atomically write JSON via temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp_path, path)


def compute_local_background(gray: np.ndarray, downsample: int = 4, sigma: float = 16.0) -> np.ndarray:
    """Estimate smooth local parchment background using downsampled Gaussian filtering."""
    h, w = gray.shape
    sh = max(8, h // downsample)
    sw = max(8, w // downsample)
    small = np.asarray(
        Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8), mode="L").resize(
            (sw, sh), resample=Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    )
    # Approximate bright parchment level using morphological grey dilation before smoothing
    dil = ndimage.percentile_filter(small, percentile=82, size=9)
    bg_small = ndimage.gaussian_filter(dil, sigma=max(2.0, sigma / downsample))
    bg = np.asarray(
        Image.fromarray(np.clip(bg_small, 0, 255).astype(np.uint8), mode="L").resize(
            (w, h), resample=Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    )
    return bg


def compute_ink_and_paint_masks(rgb: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Separate dark ink, colored pigment/wash paint, and scanner border masks.

    Returns (gray, ink_mask, paint_mask, border_mask).
    """
    arr = rgb.astype(np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    gray = 0.299 * r + 0.587 * g + 0.114 * b

    h, w = gray.shape
    # Sample inner region to estimate baseline parchment color
    iy0, iy1 = int(0.08 * h), int(0.92 * h)
    ix0, ix1 = int(0.08 * w), int(0.92 * w)
    inner_gray = gray[iy0:iy1:4, ix0:ix1:4]
    bright_mask = inner_gray >= np.percentile(inner_gray, 55)
    sub_rgb = arr[iy0:iy1:4, ix0:ix1:4]
    if np.any(bright_mask):
        vellum_rgb = np.median(sub_rgb[bright_mask], axis=0)
    else:
        vellum_rgb = np.array([210.0, 195.0, 165.0], dtype=np.float32)

    local_bg = compute_local_background(gray, downsample=4, sigma=24.0)
    diff = local_bg - gray
    rel_dark = diff / np.maximum(local_bg, 35.0)

    # Colorfulness deviation relative to vellum baseline (detects green, blue, rust-red, ochre)
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1.0)
    v_mx = float(vellum_rgb.max())
    v_mn = float(vellum_rgb.min())
    v_sat = (v_mx - v_mn) / max(v_mx, 1.0)

    # Color channel shifts relative to vellum normalized by brightness
    scale = np.maximum(gray, 35.0) / max(float(vellum_rgb.mean()), 60.0)
    dr = r - vellum_rgb[0] * scale
    dg = g - vellum_rgb[1] * scale
    db = b - vellum_rgb[2] * scale

    green_wash = (dg - dr > 11.0) & (dg - db > 6.0) & (sat > v_sat + 0.04)
    blue_wash = (db - dr > 12.0) & (sat > v_sat + 0.04)
    red_wash = (dr - dg > 28.0) & (dr - db > 34.0) & (sat > v_sat + 0.08)
    ochre_wash = (sat > v_sat + 0.16) & (dr > 8.0) & (db < -16.0) & (gray > 75.0)

    raw_paint = green_wash | blue_wash | red_wash | ochre_wash
    # Remove tiny color noise specks; keep genuine painted washes/fills
    raw_paint = ndimage.binary_opening(raw_paint, structure=np.ones((3, 3), dtype=bool))
    raw_paint = ndimage.binary_closing(raw_paint, structure=np.ones((5, 5), dtype=bool))

    # Filter paint CCs by minimum area so warm ink fringes don't trigger paint mask
    lbl_p, n_p = ndimage.label(raw_paint, structure=np.ones((3, 3), dtype=np.uint8))
    if n_p > 0:
        counts_p = np.bincount(lbl_p.ravel())
        keep_p = counts_p >= 140
        keep_p[0] = False
        paint_mask = keep_p[lbl_p]
    else:
        paint_mask = np.zeros((h, w), dtype=bool)

    # Border mask: dark outer scanner margin connected to image edges + extreme outer 1% strip
    very_dark = gray < 65.0
    lbl_b, n_b = ndimage.label(very_dark, structure=np.ones((3, 3), dtype=np.uint8))
    border_mask = np.zeros((h, w), dtype=bool)
    if n_b > 0:
        edge_labels = set()
        edge_labels.update(np.unique(lbl_b[0, :]).tolist())
        edge_labels.update(np.unique(lbl_b[-1, :]).tolist())
        edge_labels.update(np.unique(lbl_b[:, 0]).tolist())
        edge_labels.update(np.unique(lbl_b[:, -1]).tolist())
        edge_labels.discard(0)
        if edge_labels:
            keep_b = np.zeros(n_b + 1, dtype=bool)
            for el in edge_labels:
                keep_b[el] = True
            border_mask = keep_b[lbl_b]
    # Also mask thin outer rim (1% of page) to suppress scan edges
    rim_y = max(4, int(0.012 * h))
    rim_x = max(4, int(0.012 * w))
    border_mask[:rim_y, :] = True
    border_mask[-rim_y:, :] = True
    border_mask[:, :rim_x] = True
    border_mask[:, -rim_x:] = True
    border_mask = ndimage.binary_dilation(border_mask, iterations=2)

    # Illumination-invariant dark ink binarization
    # Dark ink is darker than local parchment both relatively and absolutely,
    # and is not a strongly saturated blue/green/red wash fill.
    ink_mask = (rel_dark > 0.21) & (diff > 26.0) & (~border_mask)
    # Exclude clearly saturated interior pigment washes (dilate slightly only on large washes)
    ink_mask = ink_mask & (~(green_wash | blue_wash | red_wash))
    ink_mask = ink_mask & (~paint_mask | (rel_dark > 0.42))

    # Remove tiny dust noise specks
    lbl_i, n_i = ndimage.label(ink_mask, structure=np.ones((3, 3), dtype=np.uint8))
    if n_i > 0:
        counts_i = np.bincount(lbl_i.ravel())
        keep_i = counts_i >= 7
        keep_i[0] = False
        ink_mask = keep_i[lbl_i]

    # Auto-trim dark outer margin strips (stacked page edges, gutter shadow rims, adjacent pages)
    is_landscape = (w / float(max(h, 1))) > 1.25
    dark_col_frac = (gray < 120.0).mean(axis=0)
    dark_row_frac = (gray < 120.0).mean(axis=1)
    x_left = int(0.025 * w)
    while x_left < int(0.14 * w) and dark_col_frac[x_left] > 0.38:
        x_left += 1
    x_right = w - 1 - int(0.025 * w)
    while x_right > int(0.86 * w) and dark_col_frac[x_right] > 0.38:
        x_right -= 1
    y_top = int(0.02 * h)
    while y_top < int(0.10 * h) and dark_row_frac[y_top] > 0.38:
        y_top += 1
    y_bot = h - 1 - int(0.02 * h)
    while y_bot > int(0.90 * h) and dark_row_frac[y_bot] > 0.38:
        y_bot -= 1
    # Detect vertical gutter crease line separating adjacent folio on portrait pages
    if not is_landscape:
        # Look for a strong narrow vertical crease near outer left/right 12%
        right_edge_dark = dark_col_frac[int(0.88 * w):int(0.97 * w)]
        if len(right_edge_dark) and float(right_edge_dark.max()) > 0.30:
            x_right = min(x_right, int(0.88 * w) + int(np.argmax(right_edge_dark)) - 4)
        left_edge_dark = dark_col_frac[int(0.03 * w):int(0.14 * w)]
        if len(left_edge_dark) and float(left_edge_dark.max()) > 0.32:
            x_left = max(x_left, int(0.03 * w) + int(np.argmax(left_edge_dark)) + 4)
    # Enforce safe minimum outer inset suppressing binding/gutter shadows & torn edges
    min_lr = int((0.035 if is_landscape else 0.052) * w)
    min_tb = int((0.038 if is_landscape else 0.038) * h)
    border_mask[:, :max(x_left + 8, min_lr)] = True
    border_mask[:, min(x_right - 8, w - min_lr):] = True
    border_mask[:max(y_top + 6, min_tb), :] = True
    border_mask[min(y_bot - 6, h - min_tb):, :] = True
    ink_mask = ink_mask & (~border_mask)

    return gray, ink_mask, paint_mask, border_mask


def polar_unwrap(
    image: np.ndarray,
    cx: float,
    cy: float,
    r_in: float,
    r_out: float,
    theta_start_rad: float = 0.0,
    num_theta: Optional[int] = None,
) -> np.ndarray:
    """Linearize an annular ring [r_in, r_out] around (cx, cy) into a rectangular strip.

    Output row 0 corresponds to r_out (outer edge) and bottom row to r_in (inner edge).
    Output column x corresponds to theta = theta_start_rad + (x / W) * 2*pi,
    with arc-length aspect ratio ~1:1 at the midline radius r_mid.
    """
    r_in = float(max(r_in, 1.0))
    r_out = float(max(r_out, r_in + 2.0))
    r_mid = 0.5 * (r_in + r_out)
    strip_h = max(2, int(round(r_out - r_in)))
    if num_theta is None:
        num_theta = max(32, int(round(2.0 * math.pi * r_mid)))

    rs = np.linspace(r_out, r_in, strip_h, dtype=np.float32)
    thetas = theta_start_rad + np.linspace(0.0, 2.0 * math.pi, num_theta, endpoint=False, dtype=np.float32)
    rr, tt = np.meshgrid(rs, thetas, indexing="ij")
    xs = cx + rr * np.cos(tt)
    ys = cy + rr * np.sin(tt)

    if image.ndim == 2:
        order = 0 if image.dtype == bool else 1
        out = ndimage.map_coordinates(
            image.astype(np.float32), [ys, xs], order=order, mode="constant", cval=0.0
        )
        return out > 0.5 if image.dtype == bool else out
    else:
        channels = []
        for c in range(image.shape[2]):
            ch = ndimage.map_coordinates(
                image[:, :, c].astype(np.float32), [ys, xs], order=1, mode="constant", cval=0.0
            )
            channels.append(ch)
        return np.stack(channels, axis=2)


def _refine_circle_center(
    ink_small: np.ndarray,
    cx0: float,
    cy0: float,
    search_r: int = 8,
) -> Tuple[float, float, float]:
    """Refine circle center by maximizing sharpness (variance) of radial ink profile."""
    h, w = ink_small.shape
    max_r = int(min(cx0, w - 1 - cx0, cy0, h - 1 - cy0))
    if max_r < 25:
        return cx0, cy0, 0.0

    # Precompute offsets at 60 angles across radii 0.25*max_r .. 0.96*max_r
    r_vals = np.arange(max(12, int(0.18 * max_r)), max_r, 2, dtype=np.float32)
    ang = np.linspace(0.0, 2.0 * math.pi, 60, endpoint=False, dtype=np.float32)
    cos_a = np.cos(ang)[None, :]
    sin_a = np.sin(ang)[None, :]
    dx_base = r_vals[:, None] * cos_a
    dy_base = r_vals[:, None] * sin_a

    best_score = -1.0
    best_cx, best_cy = cx0, cy0
    for dy in range(-search_r, search_r + 1, 2):
        for dx in range(-search_r, search_r + 1, 2):
            cx = cx0 + dx
            cy = cy0 + dy
            xs = np.clip(np.round(cx + dx_base).astype(np.int32), 0, w - 1)
            ys = np.clip(np.round(cy + dy_base).astype(np.int32), 0, h - 1)
            prof = ink_small[ys, xs].mean(axis=1)
            # Peak sharpness weighted by high-coverage radial rings
            cov = (ink_small[ys, xs].sum(axis=1) > 0).mean()
            score = float(np.var(prof) * (0.5 + cov))
            if score > best_score:
                best_score = score
                best_cx, best_cy = cx, cy
    return best_cx, best_cy, best_score


def detect_circular_rings(
    ink_mask: np.ndarray,
    gray: np.ndarray,
    min_rings_for_wheel: int = 2,
) -> Tuple[Optional[Tuple[float, float]], List[RingBand]]:
    """Detect concentric circular wheel center and concentric text ring bands.

    Uses Hough circle voting on faint-sensitive dark-ink edges, fine peak-snapped
    center refinement, 4-quadrant boundary coverage, radial peak prominence, and
    dual-axis radial gradient alignment (rejecting horizontal text lines).
    """
    h, w = ink_mask.shape
    ds = 4
    sh, sw = max(32, h // ds), max(32, w // ds)

    if gray is not None and gray.shape == ink_mask.shape:
        bg = compute_local_background(gray, downsample=4, sigma=24.0)
        diff = bg - gray
        faint_ink = (diff > 16.0) & ((diff / np.maximum(bg, 35.0)) > 0.10)
        ring_ink = ink_mask | faint_ink
    else:
        ring_ink = ink_mask

    ink_small = ndimage.uniform_filter(ring_ink.astype(np.float32), size=ds)[::ds, ::ds][:sh, :sw]
    if float((ink_small > 0.12).mean()) < 0.03:
        return None, []

    edges = canny((ink_small > 0.12).astype(np.float32), sigma=1.1)
    min_dim = min(sh, sw)
    radii = np.arange(max(18, int(0.14 * min_dim)), int(0.49 * min_dim), 4)
    if len(radii) < 3:
        return None, []

    hough_res = hough_circle(edges, radii)
    accums, cxs, cys, rs = hough_circle_peaks(
        hough_res, radii, total_num_peaks=5, min_xdistance=25, min_ydistance=25
    )
    if len(accums) == 0:
        return None, []

    # 2-px tolerance accommodates hand-drawn wobble while prominence rejects dense text
    ink_tol = ndimage.binary_dilation(ring_ink, iterations=2)
    g_sm = ndimage.gaussian_filter(gray.astype(np.float32), sigma=1.0)
    gy = ndimage.sobel(g_sm, axis=0)
    gx = ndimage.sobel(g_sm, axis=1)
    gmag = np.hypot(gx, gy) + 1e-6

    ang = np.linspace(0.0, 2.0 * math.pi, 120, endpoint=False, dtype=np.float32)
    cos_a = np.cos(ang)[None, :]
    sin_a = np.sin(ang)[None, :]
    q_slices = [slice(0, 30), slice(30, 60), slice(60, 90), slice(90, 120)]
    lr_mask = np.abs(cos_a[0]) >= 0.78
    tb_mask = np.abs(sin_a[0]) >= 0.78

    ang_p = np.linspace(0.0, 2.0 * math.pi, 48, endpoint=False, dtype=np.float32)
    cp = np.cos(ang_p)[None, :]
    sp = np.sin(ang_p)[None, :]

    best_center = None
    best_wheel_score = 0.0
    best_bands: List[RingBand] = []

    for accum, cx_s, cy_s, r_s in zip(accums, cxs, cys, rs):
        if accum < 0.44:
            continue
        if not (0.14 * sw <= cx_s <= 0.86 * sw and 0.18 * sh <= cy_s <= 0.82 * sh):
            continue

        cx0, cy0, r0 = float(cx_s * ds), float(cy_s * ds), float(r_s * ds)
        max_r_probe = int(min(cx0, w - 1 - cx0, cy0, h - 1 - cy0) - 10)
        if max_r_probe < 100:
            continue

        # Multi-radius coarse-to-fine center refinement (locks ALL concentric rings simultaneously)
        r_probe = np.arange(max(60, int(0.32 * max_r_probe)), max_r_probe, 4, dtype=np.float32)
        if len(r_probe) < 12:
            continue
        best_c = (cx0, cy0)
        best_cs = -1.0
        for dy in range(-24, 25, 4):
            for dx in range(-24, 25, 4):
                cx_t, cy_t = cx0 + dx, cy0 + dy
                xs_t = np.clip(np.round(cx_t + r_probe[:, None] * cp).astype(np.int32), 0, w - 1)
                ys_t = np.clip(np.round(cy_t + r_probe[:, None] * sp).astype(np.int32), 0, h - 1)
                cov_t = ink_tol[ys_t, xs_t].mean(axis=1)
                # Sum of top-5 peak radial coverages locks concentric circles simultaneously
                top5 = float(np.sort(cov_t)[-5:].sum())
                if top5 > best_cs:
                    best_cs = top5
                    best_c = (cx_t, cy_t)
        # Fine 1-px polish around best coarse center
        cx_c, cy_c = best_c
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                cx_t, cy_t = cx_c + dx, cy_c + dy
                xs_t = np.clip(np.round(cx_t + r_probe[:, None] * cp).astype(np.int32), 0, w - 1)
                ys_t = np.clip(np.round(cy_t + r_probe[:, None] * sp).astype(np.int32), 0, h - 1)
                cov_t = ink_tol[ys_t, xs_t].mean(axis=1)
                top5 = float(np.sort(cov_t)[-5:].sum())
                if top5 > best_cs:
                    best_cs = top5
                    best_c = (cx_t, cy_t)

        cx, cy = best_c
        max_r = int(min(cx, w - 1 - cx, cy, h - 1 - cy) - 6)
        if max_r < 95:
            continue

        r_vals = np.arange(45, max_r, 2, dtype=np.float32)
        if len(r_vals) < 20:
            continue
        xs = np.clip(np.round(cx + r_vals[:, None] * cos_a).astype(np.int32), 0, w - 1)
        ys = np.clip(np.round(cy + r_vals[:, None] * sin_a).astype(np.int32), 0, h - 1)

        tol_s = ink_tol[ys, xs].astype(np.float32)
        raw_s = ring_ink[ys, xs].astype(np.float32)
        cov = tol_s.mean(axis=1)
        den = raw_s.mean(axis=1)
        q_min = np.min([tol_s[:, qs].mean(axis=1) for qs in q_slices], axis=0)
        cov_med = ndimage.median_filter(cov, size=25)
        prom = cov - cov_med

        sgx, sgy, smag = gx[ys, xs], gy[ys, xs], gmag[ys, xs]
        ralign = np.abs((sgx * cos_a + sgy * sin_a) / smag)
        aw = smag * tol_s
        lr_al = (ralign[:, lr_mask] * aw[:, lr_mask]).sum(axis=1) / np.maximum(
            aw[:, lr_mask].sum(axis=1), 1e-6
        )
        tb_al = (ralign[:, tb_mask] * aw[:, tb_mask]).sum(axis=1) / np.maximum(
            aw[:, tb_mask].sum(axis=1), 1e-6
        )

        # Require sharp 4-quadrant circular boundary lines aligned radially on BOTH axes
        good = (cov >= 0.45) & (q_min >= 0.28) & (prom >= 0.14) & (lr_al >= 0.58) & (tb_al >= 0.58)
        line_idx = np.nonzero(good)[0]
        raw_bounds: List[Tuple[float, float, float]] = []
        if len(line_idx) > 0:
            cur = [line_idx[0]]
            for idx in line_idx[1:]:
                if idx - cur[-1] <= 5:
                    cur.append(idx)
                else:
                    pk = cur[int(np.argmax(cov[cur] + prom[cur]))]
                    raw_bounds.append((float(r_vals[pk]), float(cov[pk]), float(prom[pk])))
                    cur = [idx]
            pk = cur[int(np.argmax(cov[cur] + prom[cur]))]
            raw_bounds.append((float(r_vals[pk]), float(cov[pk]), float(prom[pk])))

        # Merge near-duplicate boundary radii (< 26 px)
        merged: List[Tuple[float, float, float]] = []
        for b in raw_bounds:
            if not merged or b[0] - merged[-1][0] >= 26.0:
                merged.append(b)
            elif b[1] > merged[-1][1]:
                merged[-1] = b
        boundaries = [b[0] for b in merged]
        if len(boundaries) < 2:
            continue

        # Exclude innermost central illustration region (< 0.30 * outermost detected ring)
        outer_r = boundaries[-1]
        min_text_r = max(55.0, 0.30 * outer_r) if outer_r >= 280.0 else 45.0

        bands: List[RingBand] = []
        ring_idx = 0
        for b_in, b_out in zip(boundaries[:-1], boundaries[1:]):
            if b_in < min_text_r:
                continue
            thick = b_out - b_in
            if 26.0 <= thick <= 145.0:
                in_band = (r_vals >= b_in + 4) & (r_vals <= b_out - 4)
                if not np.any(in_band):
                    continue
                b_density = float(den[in_band].mean())
                b_cov = float((raw_s[in_band].sum(axis=0) > 0).mean())
                if 0.020 <= b_density <= 0.48 and b_cov >= 0.32:
                    bands.append(
                        RingBand(
                            cx=cx,
                            cy=cy,
                            r_in=b_in + 2.0,
                            r_out=b_out - 2.0,
                            ring_idx=ring_idx,
                            coverage=b_cov,
                        )
                    )
                    ring_idx += 1

        if len(bands) >= min_rings_for_wheel:
            wheel_score = float(len(merged) * 2.0 + float(accum) * 3.0 + sum(b[2] for b in merged))
            if wheel_score > best_wheel_score:
                best_wheel_score = wheel_score
                best_center = (cx, cy)
                best_bands = bands

    if best_center is None:
        return None, []
    return best_center, best_bands


def _segment_polar_band(
    ink_mask: np.ndarray,
    band: RingBand,
) -> List[RawToken]:
    """Unwrap one concentric ring band and segment tokens along the angular axis."""
    strip = polar_unwrap(ink_mask, band.cx, band.cy, band.r_in, band.r_out, theta_start_rad=0.0)
    sh, sw = strip.shape
    if sh < 12 or sw < 40 or not np.any(strip):
        return []

    # Remove thin horizontal residual boundary lines near very top/bottom rows
    row_cov = strip.mean(axis=1)
    clean = strip.copy()
    clean[row_cov > 0.65, :] = False

    # Suppress huge radial dividers (full-height straight vertical strokes)
    col_cov = clean.mean(axis=0)
    divider_cols = col_cov > 0.78
    if np.any(divider_cols):
        divider_cols = ndimage.binary_dilation(divider_cols, iterations=2)
        clean[:, divider_cols] = False

    # Remove tiny specks
    lbl, n_cc = ndimage.label(clean, structure=np.ones((3, 3), dtype=np.uint8))
    if n_cc == 0:
        return []
    counts = np.bincount(lbl.ravel())
    objs = ndimage.find_objects(lbl)

    comps = []
    for idx, sl in enumerate(objs, start=1):
        if sl is None or counts[idx] < 8:
            continue
        sy, sx = sl
        ch, cw = sy.stop - sy.start, sx.stop - sx.start
        if ch < 8 or cw < 3:
            continue
        comps.append((sx.start, sy.start, sx.stop, sy.stop, idx))

    if len(comps) < 2:
        return []

    comps.sort(key=lambda t: t[0])
    med_h = float(np.median([t[3] - t[1] for t in comps]))
    med_h = max(14.0, min(med_h, 68.0))
    gap_thr = max(4.0, min(14.0, 0.28 * med_h))

    # Merge nearby glyph CCs into tokens along the angular axis
    groups: List[List[Tuple[int, int, int, int, int]]] = [[comps[0]]]
    for c in comps[1:]:
        prev_end = max(t[2] for t in groups[-1])
        if c[0] - prev_end <= gap_thr:
            groups[-1].append(c)
        else:
            groups.append([c])

    r_mid = 0.5 * (band.r_in + band.r_out)
    tokens: List[RawToken] = []
    line_len = len(groups)
    for pos, grp in enumerate(groups):
        gx0 = min(t[0] for t in grp)
        gy0 = min(t[1] for t in grp)
        gx1 = max(t[2] for t in grp)
        gy1 = max(t[3] for t in grp)
        crop = clean[gy0:gy1, gx0:gx1].copy()
        cw_s, ch_s = gx1 - gx0, gy1 - gy0
        # Reject huge central figures, holes, and tiny specks inside ring bands
        if int(crop.sum()) < 16 or cw_s > int(0.12 * sw) or ch_s > int(0.92 * sh) or ch_s < 9:
            continue
        # Reject solid dark holes inside rings (e.g. punch/worm holes on S131)
        if float(crop.mean()) > 0.65 and ch_s >= 12:
            continue

        theta_mid = ((0.5 * (gx0 + gx1)) / float(sw)) * 360.0
        # Back-project bounding box onto original page coordinates
        t0 = (gx0 / float(sw)) * 2.0 * math.pi
        t1 = (gx1 / float(sw)) * 2.0 * math.pi
        ts = np.linspace(t0, t1, 7)
        rs_box = np.array([band.r_out - gy0, band.r_out - gy1], dtype=np.float32)
        pxs = band.cx + rs_box[:, None] * np.cos(ts)[None, :]
        pys = band.cy + rs_box[:, None] * np.sin(ts)[None, :]
        bx0 = int(max(0, math.floor(float(pxs.min()))))
        by0 = int(max(0, math.floor(float(pys.min()))))
        bx1 = int(min(ink_mask.shape[1], math.ceil(float(pxs.max()))))
        by1 = int(min(ink_mask.shape[0], math.ceil(float(pys.max()))))
        tokens.append(
            RawToken(
                context="ring_polar",
                line_idx=band.ring_idx,
                pos_in_line=pos,
                line_len=line_len,
                bbox=(bx0, by0, max(1, bx1 - bx0), max(1, by1 - by0)),
                crop=crop,
                line_h=med_h,
                token_y_top=0.0,
                ring_idx=band.ring_idx,
                theta_deg=round(theta_mid % 360.0, 2),
            )
        )
    return tokens


def _group_ccs_into_lines(
    ccs: List[Tuple[int, int, int, int, int]],
    med_h: float,
) -> List[List[Tuple[int, int, int, int, int]]]:
    """Group glyph connected components into horizontal text lines using baseline + vertical center."""
    if not ccs:
        return []
    # Sort by baseline (bottom y1) so tall ascenders attach cleanly to their own line
    ccs_sorted = sorted(ccs, key=lambda t: t[3])
    lines: List[Dict] = []
    max_dy = max(12.0, 0.58 * med_h)

    for c in ccs_sorted:
        x0, y0, x1, y1, _ = c
        ch = y1 - y0
        cy = 0.5 * (y0 + y1)
        is_tall = ch >= 1.35 * med_h
        best_idx = -1
        best_dist = 1e9
        for li, ln in enumerate(lines):
            near = [t for t in ln["ccs"] if min(abs(t[2] - x0), abs(x1 - t[0])) <= max(180.0, 6.5 * med_h)]
            pool = near if near else ln["ccs"]
            ref_y1 = float(np.median([t[3] for t in pool]))
            ref_cy = float(np.median([0.5 * (t[1] + t[3]) for t in pool]))
            # Tall masts/ascenders align strongly on baseline (y1) rather than center (cy)
            dist = abs(y1 - ref_y1) if is_tall else min(abs(y1 - ref_y1), abs(cy - ref_cy))
            if dist <= max_dy and dist < best_dist:
                best_dist = dist
                best_idx = li
        if best_idx >= 0:
            lines[best_idx]["ccs"].append(c)
            lines[best_idx]["cy"] = float(np.median([0.5 * (t[1] + t[3]) for t in lines[best_idx]["ccs"]]))
        else:
            lines.append({"cy": cy, "ccs": [c]})

    lines.sort(key=lambda ln: ln["cy"])
    return [sorted(ln["ccs"], key=lambda t: t[0]) for ln in lines]


def _estimate_word_gap_threshold(lines: List[List[Tuple[int, int, int, int, int]]], med_h: float) -> float:
    """Empirically estimate the intra-token vs inter-token horizontal gap threshold."""
    gaps = []
    for ln in lines:
        for a, b in zip(ln[:-1], ln[1:]):
            g = b[0] - a[2]
            if 1 <= g <= 1.8 * med_h:
                gaps.append(g)
    if len(gaps) >= 35:
        arr = np.asarray(gaps, dtype=np.float32)
        # Try 1D 2-class variance maximization (Otsu split on horizontal gaps)
        hist, edges = np.histogram(arr, bins=24)
        centers = 0.5 * (edges[:-1] + edges[1:])
        total = float(hist.sum())
        w_b = 0.0
        sum_b = 0.0
        sum_all = float(np.sum(hist * centers))
        best_var = -1.0
        best_thr = 0.28 * med_h
        for i in range(len(hist) - 1):
            w_b += hist[i]
            if w_b <= 0:
                continue
            w_f = total - w_b
            if w_f <= 0:
                break
            sum_b += hist[i] * centers[i]
            m_b = sum_b / w_b
            m_f = (sum_all - sum_b) / w_f
            var_b = w_b * w_f * (m_b - m_f) ** 2
            if var_b > best_var:
                best_var = var_b
                best_thr = float(edges[i + 1])
        return float(np.clip(best_thr, 0.18 * med_h, 0.48 * med_h))
    return float(np.clip(0.32 * med_h, 6.0, 13.0))


def segment_page_tokens(
    rgb: np.ndarray,
    detect_rings: bool = True,
) -> Tuple[List[RawToken], Dict]:
    """Segment a scanned manuscript page into context-tagged tokens.

    Returns (tokens, page_meta_dict).
    """
    h, w = rgb.shape[:2]
    gray, ink_mask, paint_mask, border_mask = compute_ink_and_paint_masks(rgb)

    # Step 1: Detect concentric radial wheel rings (reject low-count false-positive wheels!)
    wheel_center, ring_bands = (detect_circular_rings(ink_mask, gray, min_rings_for_wheel=2) if detect_rings else (None, []))
    tokens: List[RawToken] = []
    ring_exclude = np.zeros((h, w), dtype=bool)
    if wheel_center is not None and ring_bands:
        cx, cy = wheel_center
        cand_ring_tokens: List[RawToken] = []
        cand_exclude = np.zeros((h, w), dtype=bool)
        yy, xx = np.ogrid[:h, :w]
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        for band in ring_bands:
            band_tokens = _segment_polar_band(ink_mask, band)
            cand_ring_tokens.extend(band_tokens)
            cand_exclude |= (dist2 >= (band.r_in - 3) ** 2) & (dist2 <= (band.r_out + 3) ** 2)
        # Validate genuine wheel: must yield >= 24 segmented polar tokens across rings
        if len(cand_ring_tokens) >= 24:
            tokens.extend(cand_ring_tokens)
            ring_exclude = cand_exclude
        else:
            wheel_center = None
            ring_bands = []

    # Step 2: Planar text mask (exclude polar rings and dilated painted fills/edges)
    paint_dil = ndimage.binary_dilation(paint_mask, iterations=5)
    planar_ink = ink_mask & (~ring_exclude) & (~(paint_dil & (gray > 62.0)))

    lbl, n_cc = ndimage.label(planar_ink, structure=np.ones((3, 3), dtype=np.uint8))
    if n_cc == 0:
        return tokens, {
            "width": w,
            "height": h,
            "has_wheel": bool(ring_bands),
            "wheel_center": [round(wheel_center[0], 1), round(wheel_center[1], 1)] if wheel_center else None,
            "num_rings": len(ring_bands),
            "num_tokens": len(tokens),
        }

    counts = np.bincount(lbl.ravel())
    objs = ndimage.find_objects(lbl)
    # Filter to glyph-scale connected components (reject plant outlines, leaves, stems, wormholes, specks)
    is_wide_foldout = (w / float(max(h, 1))) > 1.25
    max_cc_h = min(68, int(0.042 * h)) if not is_wide_foldout else min(58, int(0.065 * h))
    max_cc_w = min(115, int(0.078 * w)) if not is_wide_foldout else min(95, int(0.055 * w))
    max_cc_area = max(3200, int(0.0018 * h * w))
    min_cc_area = 12 if is_wide_foldout else 22
    min_cc_h = 7 if is_wide_foldout else 10
    min_cc_w = 4 if is_wide_foldout else 5
    paint_dil_check = ndimage.binary_dilation(paint_mask, iterations=7)

    glyph_ccs: List[Tuple[int, int, int, int, int]] = []
    for idx, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        area = int(counts[idx])
        if area < min_cc_area or area > max_cc_area:
            continue
        sy, sx = sl
        ch = sy.stop - sy.start
        cw = sx.stop - sx.start
        if ch < min_cc_h or cw < min_cc_w or ch > max_cc_h or cw > max_cc_w:
            continue
        # Reject long thin straight lines/stems and vertical page-edge slivers
        if (cw / float(ch) > 7.0 and cw > 40) or (ch / float(cw) > 7.0 and ch > 40):
            continue
        if cw < 12 and ch > 3.5 * cw and (sx.start < 0.09 * w or sx.stop > 0.91 * w):
            continue
        # Reject very sparse bounding boxes (hollow frames) and thick solid smudges/wormholes
        fill = area / float(ch * cw)
        if fill < 0.065 or fill > 0.78:
            continue
        if fill > 0.58 and float(gray[sy, sx][lbl[sy, sx] == idx].mean()) < 90.0:
            continue
        # Reject leaf/root/figure outlines hugging painted illustration washes
        if float(paint_dil_check[sy, sx].mean()) > 0.16:
            continue
        glyph_ccs.append((sx.start, sy.start, sx.stop, sy.stop, idx))

    if not glyph_ccs:
        return tokens, {
            "width": w,
            "height": h,
            "has_wheel": bool(ring_bands),
            "wheel_center": [round(wheel_center[0], 1), round(wheel_center[1], 1)] if wheel_center else None,
            "num_rings": len(ring_bands),
            "num_tokens": len(tokens),
        }

    # Estimate typical glyph height from substantive glyph CCs (avoiding tiny speck skew)
    subst_hs = np.array(
        [c[3] - c[1] for c in glyph_ccs if (c[3] - c[1]) >= (8 if is_wide_foldout else 12) and (c[2] - c[0]) >= 5],
        dtype=np.float32,
    )
    if len(subst_hs) < 10:
        subst_hs = np.array([c[3] - c[1] for c in glyph_ccs], dtype=np.float32)
    min_mh = 10.0 if is_wide_foldout else 18.0
    med_h = float(np.clip(np.median(subst_hs), min_mh, 48.0))

    # Group glyph CCs into lines, then split into tokens using empirical gap threshold
    lines = _group_ccs_into_lines(glyph_ccs, med_h)
    gap_thr = _estimate_word_gap_threshold(lines, med_h)

    # First pass: build raw lines of token groups (wider line_break_gap keeps lines intact!)
    line_break_gap = max(125.0, 5.8 * med_h) if not is_wide_foldout else max(65.0, 4.2 * med_h)
    line_records = []
    for raw_ln in lines:
        if not raw_ln:
            continue
        tok_groups: List[List[Tuple[int, int, int, int, int]]] = [[raw_ln[0]]]
        for c in raw_ln[1:]:
            prev_end = max(t[2] for t in tok_groups[-1])
            gap = c[0] - prev_end
            # Don't merge words into giant multi-word boxes (> 4.5*med_h wide)
            cur_w = max(c[2], max(t[2] for t in tok_groups[-1])) - min(t[0] for t in tok_groups[-1])
            if gap <= gap_thr and cur_w <= max(145.0, 5.2 * med_h):
                tok_groups[-1].append(c)
            elif gap <= line_break_gap:
                tok_groups.append([c])
            else:
                # Large horizontal gap (e.g. across an illustration or column break)
                line_records.append(tok_groups)
                tok_groups = [[c]]
        line_records.append(tok_groups)

    # Compute bounding boxes and line-level metrics for each segment
    seg_info = []
    for grp_list in line_records:
        if not grp_list:
            continue
        xs0 = min(t[0] for g in grp_list for t in g)
        ys0 = min(t[1] for g in grp_list for t in g)
        xs1 = max(t[2] for g in grp_list for t in g)
        ys1 = max(t[3] for g in grp_list for t in g)
        seg_cy = 0.5 * (ys0 + ys1)
        seg_h = max(med_h, float(np.median([max(t[3] for t in g) - min(t[1] for t in g) for g in grp_list])))
        seg_info.append({
            "groups": grp_list,
            "x0": xs0,
            "y0": ys0,
            "x1": xs1,
            "y1": ys1,
            "cy": seg_cy,
            "h": seg_h,
            "n_tok": len(grp_list),
        })

    # Classify each segment as paragraph line vs genuine micro_label
    is_para_line = [False] * len(seg_info)
    for i, si in enumerate(seg_info):
        if si["n_tok"] >= 3:
            is_para_line[i] = True
            continue
        if si["n_tok"] == 2:
            for j, sj in enumerate(seg_info):
                if i == j or sj["n_tok"] < 3:
                    continue
                x_overlap = min(si["x1"], sj["x1"]) - max(si["x0"], sj["x0"])
                dy = abs(si["cy"] - sj["cy"])
                if x_overlap > -2.0 * med_h and dy <= 2.8 * med_h:
                    is_para_line[i] = True
                    break
        elif si["n_tok"] == 1:
            # A 1-token segment sitting right beside/inside a paragraph line column belongs to paragraph
            for j, sj in enumerate(seg_info):
                if i == j or sj["n_tok"] < 3:
                    continue
                dy = abs(si["cy"] - sj["cy"])
                dx = max(0.0, max(si["x0"] - sj["x1"], sj["x0"] - si["x1"]))
                if dy <= 1.2 * med_h and dx <= 3.5 * med_h:
                    is_para_line[i] = True
                    break

    # Sort paragraph lines top-to-bottom and estimate median line pitch
    para_indices = [i for i, flag in enumerate(is_para_line) if flag]
    para_indices.sort(key=lambda i: (seg_info[i]["cy"], seg_info[i]["x0"]))
    pitches = []
    for a, b in zip(para_indices[:-1], para_indices[1:]):
        sa, sb = seg_info[a], seg_info[b]
        if min(sa["x1"], sb["x1"]) - max(sa["x0"], sb["x0"]) > 0:
            dy = sb["cy"] - sa["cy"]
            if 0.8 * med_h <= dy <= 3.2 * med_h:
                pitches.append(dy)
    med_pitch = float(np.median(pitches)) if pitches else 1.65 * med_h

    # Determine paragraph-initial lines (only at block top or after genuine vertical gap)
    para_starts = set()
    if para_indices:
        left_margin = float(np.percentile([seg_info[i]["x0"] for i in para_indices], 20))
        prev_idx = None
        for idx in para_indices:
            cur = seg_info[idx]
            if prev_idx is None:
                para_starts.add(idx)
            else:
                prv = seg_info[prev_idx]
                dy = cur["cy"] - prv["cy"]
                x_overlap = min(cur["x1"], prv["x1"]) - max(cur["x0"], prv["x0"])
                same_row = abs(dy) <= 0.65 * med_h
                if not same_row and (dy > 1.48 * med_pitch or (x_overlap <= 0 and cur["x0"] <= left_margin + 3.0 * med_h)):
                    para_starts.add(idx)
            prev_idx = idx

    # Emit planar tokens with exact bboxes and binary ink crops
    planar_line_idx = 0
    # Order all segments top-to-bottom, left-to-right for stable line indexing
    ordered_indices = sorted(range(len(seg_info)), key=lambda i: (round(seg_info[i]["cy"] / 8.0), seg_info[i]["x0"]))
    for idx in ordered_indices:
        si = seg_info[idx]
        grp_list = si["groups"]
        line_len = len(grp_list)
        line_y_top = float(si["y0"])
        line_h = float(si["h"])
        cur_line_idx = (max([b.ring_idx for b in ring_bands]) + 1 if ring_bands else 0) + planar_line_idx
        planar_line_idx += 1

        for pos, grp in enumerate(grp_list):
            tx0 = min(t[0] for t in grp)
            ty0 = min(t[1] for t in grp)
            tx1 = max(t[2] for t in grp)
            ty1 = max(t[3] for t in grp)
            tw, th = tx1 - tx0, ty1 - ty0
            max_tok_h = 80 if not is_wide_foldout else 62
            max_tok_w = 175 if not is_wide_foldout else 135
            if tw < 5 or th < 8 or tw > max_tok_w or th > max_tok_h:
                continue

            # Extract strictly the CCs assigned to this token
            sub_lbl = lbl[ty0:ty1, tx0:tx1]
            cc_ids = [t[4] for t in grp]
            crop = np.isin(sub_lbl, cc_ids)
            if int(crop.sum()) < (14 if is_wide_foldout else 20):
                continue

            # Filter out isolated left-margin star bullets (high fill/radial symmetry near left margin)
            if not is_wide_foldout and tx0 < int(0.26 * w) and len(grp) == 1 and 22 <= tw <= 64 and 22 <= th <= 64:
                aspect_s = tw / float(max(th, 1))
                if 0.68 <= aspect_s <= 1.48:
                    # Margin stars sit just left of paragraph text and have high rotational symmetry
                    rot90 = np.rot90(crop)
                    if rot90.shape == crop.shape:
                        pass
                    else:
                        sz_s = max(tw, th)
                        sq = np.zeros((sz_s, sz_s), dtype=bool)
                        oy, ox = (sz_s - th) // 2, (sz_s - tw) // 2
                        sq[oy:oy + th, ox:ox + tw] = crop
                        rot90 = np.rot90(sq)
                        crop_sq = sq
                    # Compute 4-fold radial symmetry correlation (stars score higher than script glyphs)
                    if rot90.shape == crop.shape:
                        c_sm = ndimage.gaussian_filter(crop.astype(np.float32), 1.4)
                        r_sm = ndimage.gaussian_filter(rot90.astype(np.float32), 1.4)
                    else:
                        c_sm = ndimage.gaussian_filter(crop_sq.astype(np.float32), 1.4)
                        r_sm = ndimage.gaussian_filter(rot90.astype(np.float32), 1.4)
                    denom_sym = float(np.linalg.norm(c_sm) * np.linalg.norm(r_sm)) + 1e-6
                    sym_score = float(np.sum(c_sm * r_sm) / denom_sym)
                    if sym_score >= 0.78 and not is_para_line[idx]:
                        continue

            if not is_para_line[idx]:
                ctx = "micro_label"
            elif pos == 0 and idx in para_starts:
                ctx = "para_initial"
            elif pos == line_len - 1 and line_len >= 2:
                ctx = "line_final"
            else:
                ctx = "line_body"

            tokens.append(
                RawToken(
                    context=ctx,
                    line_idx=cur_line_idx,
                    pos_in_line=pos,
                    line_len=line_len,
                    bbox=(int(tx0), int(ty0), int(tw), int(th)),
                    crop=crop,
                    line_h=line_h,
                    token_y_top=float(ty0 - line_y_top),
                    ring_idx=None,
                    theta_deg=None,
                )
            )

    return tokens, {
        "width": w,
        "height": h,
        "has_wheel": bool(ring_bands),
        "wheel_center": [round(wheel_center[0], 1), round(wheel_center[1], 1)] if wheel_center else None,
        "num_rings": len(ring_bands),
        "num_tokens": len(tokens),
        "median_glyph_height": round(med_h, 2),
        "gap_threshold_px": round(gap_thr, 2),
    }


def _extract_scan_worker(args: Tuple[str, str]) -> Tuple[str, List[RawToken], Dict]:
    """Multiprocessing worker: load one scan and return segmented raw tokens."""
    scan_id, img_path = args
    img = Image.open(img_path).convert("RGB")
    rgb = np.asarray(img, dtype=np.uint8)
    raw_tokens, meta = segment_page_tokens(rgb, detect_rings=True)
    # Compact crops to bool packed? bool numpy arrays are tiny (~1-2 KB per token)
    return scan_id, raw_tokens, meta


def render_polar_preview_plate(
    scan_id: str,
    img_path: str,
    out_path: str,
) -> bool:
    """Render side-by-side original wheel page with detected rings and polar unwrapped strips."""
    rgb = np.asarray(Image.open(img_path).convert("RGB"), dtype=np.uint8)
    gray, ink_mask, _, _ = compute_ink_and_paint_masks(rgb)
    center, bands = detect_circular_rings(ink_mask, gray)
    if center is None or not bands:
        return False

    cx, cy = center
    h, w = gray.shape
    scale = 760.0 / max(h, w)
    nw, nh = int(round(w * scale)), int(round(h * scale))
    left_img = Image.fromarray(rgb).resize((nw, nh), resample=Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(left_img)
    palette = [(255, 92, 92), (80, 220, 140), (96, 178, 255), (255, 210, 72), (218, 128, 255)]
    for b in bands:
        col = palette[b.ring_idx % len(palette)]
        for r in (b.r_in, b.r_out):
            rs = r * scale
            draw.ellipse([cx * scale - rs, cy * scale - rs, cx * scale + rs, cy * scale + rs], outline=col, width=2)
    draw.ellipse([cx * scale - 5, cy * scale - 5, cx * scale + 5, cy * scale + 5], fill=(255, 255, 0))

    # Build unwrapped strips stacked vertically on the right
    strip_w = 1040
    strips = []
    for b in bands[:6]:
        st = polar_unwrap(rgb, b.cx, b.cy, b.r_in, b.r_out, theta_start_rad=0.0)
        sh_orig, sw_orig = st.shape[:2]
        sh_disp = max(56, min(110, int(round(sh_orig * 1.15))))
        st_img = Image.fromarray(np.clip(st, 0, 255).astype(np.uint8), mode="RGB").resize(
            (strip_w, sh_disp), resample=Image.Resampling.BILINEAR
        )
        strips.append((b, st_img))

    total_h = max(nh + 70, 80 + sum(im.height + 28 for _, im in strips))
    canvas = Image.new("RGB", (nw + strip_w + 56, total_h), (18, 20, 26))
    cdraw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 16)
        font_sm = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 12)
    except OSError:
        font = ImageFont.load_default()
        font_sm = font

    cdraw.text(
        (20, 14),
        f"Polar Ring Unwrapping Preview: {scan_id} | center=({cx:.1f}, {cy:.1f}) | {len(bands)} rings",
        fill=(240, 243, 248),
        font=font,
    )
    canvas.paste(left_img, (18, 52))

    y_cur = 52
    for b, st_img in strips:
        col = palette[b.ring_idx % len(palette)]
        cdraw.text(
            (nw + 38, y_cur),
            f"ring_idx={b.ring_idx}  r=[{b.r_in:.0f}, {b.r_out:.0f}] px  cov={b.coverage:.2f}  theta: 0 -> 360 deg",
            fill=col,
            font=font_sm,
        )
        y_cur += 18
        canvas.paste(st_img, (nw + 38, y_cur))
        cdraw.rectangle([nw + 38, y_cur, nw + 38 + strip_w, y_cur + st_img.height], outline=col, width=1)
        y_cur += st_img.height + 12

    canvas.save(out_path)
    return True


def render_layout_overlay_plate(
    scan_id: str,
    img_path: str,
    tokens: List[dict],
    out_path: str,
) -> None:
    """Render bounding-box context overlay plate for visual QA."""
    rgb = Image.open(img_path).convert("RGB")
    w, h = rgb.size
    scale = 1100.0 / max(w, h)
    nw, nh = int(round(w * scale)), int(round(h * scale))
    vis = rgb.resize((nw, nh), resample=Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(vis)

    ctx_colors = {
        "para_initial": (255, 80, 80),
        "line_body": (60, 195, 255),
        "line_final": (255, 210, 60),
        "ring_polar": (210, 100, 255),
        "micro_label": (70, 235, 130),
    }
    for tok in tokens:
        x, y, bw, bh = tok["bbox"]
        col = ctx_colors.get(tok["context"], (255, 255, 255))
        draw.rectangle(
            [x * scale, y * scale, (x + bw) * scale, (y + bh) * scale],
            outline=col,
            width=1,
        )

    banner_h = 44
    canvas = Image.new("RGB", (nw, nh + banner_h), (18, 20, 26))
    canvas.paste(vis, (0, banner_h))
    cdraw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13)
    except OSError:
        font = ImageFont.load_default()
    cdraw.text(
        (12, 12),
        f"{scan_id} | tokens={len(tokens)} | RED=para_init BLUE=body GOLD=final VIOLET=ring GREEN=micro",
        fill=(238, 240, 246),
        font=font,
    )
    canvas.save(out_path)


def run_corpus_pipeline(
    manifest_path: Path,
    out_dir: Path,
    max_workers: Optional[int] = None,
    mdl_sample_tokens: int = 4200,
) -> dict:
    """Run full multi-core segmentation, MDL decomposition, codebook clustering, and export."""
    t0 = time.time()
    plates_dir = out_dir / "plates"
    rad_dir = plates_dir / "radicals"
    rad_dir.mkdir(parents=True, exist_ok=True)

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    content_scans = [s for s in manifest["scans"] if s.get("is_content")]
    work_items = [(s["scan_id"], s["image_path"]) for s in content_scans]
    n_workers = max_workers or max(1, min(14, (os.cpu_count() or 4) - 2))
    print(f"[topology] Segmenting {len(work_items)} content scans using {n_workers} workers...", flush=True)

    raw_by_scan: Dict[str, List[RawToken]] = {}
    meta_by_scan: Dict[str, Dict] = {}
    with mp.Pool(processes=n_workers) as pool:
        for done_i, (scan_id, raw_tokens, meta) in enumerate(pool.imap_unordered(_extract_scan_worker, work_items, chunksize=2), start=1):
            raw_by_scan[scan_id] = raw_tokens
            meta_by_scan[scan_id] = meta
            if done_i % 25 == 0 or done_i == len(work_items):
                print(f"[topology]   segmented {done_i}/{len(work_items)} scans ({time.time() - t0:.1f}s)", flush=True)

    scan_ids_sorted = [s["scan_id"] for s in content_scans]
    total_tokens = sum(len(raw_by_scan[sid]) for sid in scan_ids_sorted)
    print(f"[topology] Total segmented tokens: {total_tokens:,}", flush=True)

    # Build stratified sample of tokens across all 205 scans for MDL granularity selection
    rng = np.random.default_rng(2026)
    all_refs: List[Tuple[str, int]] = []
    for sid in scan_ids_sorted:
        for ti in range(len(raw_by_scan[sid])):
            all_refs.append((sid, ti))
    sample_n = min(mdl_sample_tokens, len(all_refs))
    sample_indices = rng.choice(len(all_refs), size=sample_n, replace=False)
    sample_tokens = [raw_by_scan[all_refs[i][0]][all_refs[i][1]] for i in sample_indices]

    granularities = [
        ("whole_components", 0.0),
        ("vertical_valley_cuts", 120.0),
        ("loop_bridge_2d_cuts", 280.0),
    ]
    mdl_scores: Dict[str, Dict] = {}
    gran_models: Dict[str, Tuple[int, np.ndarray, np.ndarray, np.ndarray]] = {}

    for gran_name, overhead in granularities:
        t_g = time.time()
        fvecs = []
        patches = []
        for tok in sample_tokens:
            prims = decompose_token_crop(tok.crop, gran_name, line_h=tok.line_h, token_y_top=tok.token_y_top)
            for p_crop, yt, yb, bflag in prims:
                pf = extract_primitive_features(p_crop, line_h=tok.line_h, y_top_rel=yt, y_bot_rel=yb, had_crossbar_cut=bflag)
                fvecs.append(features_to_vector(pf))
                patches.append(pf.patch16)
        fmat = np.vstack(fvecs).astype(np.float32)
        pmat = np.stack(patches, axis=0).astype(np.float32)
        k_best, centroids, mean_s, std_s, mdl_dict = cluster_and_score_mdl(
            fmat,
            pmat,
            num_tokens=len(sample_tokens),
            k_range=(25, 29, 33, 37, 41, 45),
            rule_overhead_bits=overhead,
            max_fit_samples=3000,
            seed=42,
        )
        mdl_scores[gran_name] = mdl_dict
        gran_models[gran_name] = (k_best, centroids, mean_s, std_s)
        print(
            f"[topology] MDL {gran_name}: bits/tok={mdl_dict['bits_per_token']:.2f}, "
            f"K={k_best}, prim/tok={mdl_dict['mean_primitives_per_token']:.2f}, "
            f"H(R)={mdl_dict['entropy_bits']:.2f} ({time.time() - t_g:.1f}s)",
            flush=True,
        )

    best_gran = min(mdl_scores.keys(), key=lambda g: mdl_scores[g]["bits_per_primitive"])
    best_k, centroids, mean_s, std_s = gran_models[best_gran]
    print(f"[topology] Selected granularity: {best_gran} (K={best_k}, by min bits_per_primitive)", flush=True)

    # Decompose and assign radicals across ALL tokens in ALL 205 scans
    tokens_by_scan: Dict[str, List[dict]] = {}
    rad_counts = np.zeros(best_k, dtype=np.int64)
    rad_loops_sum = np.zeros(best_k, dtype=np.float64)
    rad_junc_sum = np.zeros(best_k, dtype=np.float64)
    rad_mast_sum = np.zeros(best_k, dtype=np.float64)
    rad_cross_sum = np.zeros(best_k, dtype=np.float64)
    rad_desc_sum = np.zeros(best_k, dtype=np.float64)
    # Keep closest exemplars per radical for sprite sheet & individual PNGs
    exemplar_candidates: Dict[int, List[Tuple[float, np.ndarray]]] = {i: [] for i in range(best_k)}

    t_assign = time.time()
    context_counts: Dict[str, int] = {
        "para_initial": 0,
        "line_body": 0,
        "line_final": 0,
        "ring_polar": 0,
        "micro_label": 0,
    }
    for sid in scan_ids_sorted:
        rtoks = raw_by_scan[sid]
        if not rtoks:
            tokens_by_scan[sid] = []
            continue

        all_fv = []
        all_pf = []
        all_crops = []
        tok_slices = []
        for tok in rtoks:
            prims = decompose_token_crop(tok.crop, best_gran, line_h=tok.line_h, token_y_top=tok.token_y_top)
            start_i = len(all_fv)
            for p_crop, yt, yb, bflag in prims:
                pf = extract_primitive_features(p_crop, line_h=tok.line_h, y_top_rel=yt, y_bot_rel=yb, had_crossbar_cut=bflag)
                all_fv.append(features_to_vector(pf))
                all_pf.append((pf.beta1, pf.junctions_3 + pf.junctions_4, pf.has_tall_mast, pf.has_crossbar, pf.has_descender))
                all_crops.append(p_crop)
            tok_slices.append((start_i, len(all_fv)))

        if all_fv:
            fv_mat = np.vstack(all_fv).astype(np.float32)
            x_norm = (fv_mat - mean_s) / std_s
            # Distances to centroids
            diff_sq = ((x_norm[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
            assigned = diff_sq.argmin(axis=1)
            min_dist = np.sqrt(diff_sq[np.arange(len(assigned)), assigned])
        else:
            assigned = np.empty(0, dtype=np.int32)
            min_dist = np.empty(0, dtype=np.float32)

        for p_idx, r_id in enumerate(assigned):
            b1, jc, tm, cb, ds = all_pf[p_idx]
            rad_counts[r_id] += 1
            rad_loops_sum[r_id] += b1
            rad_junc_sum[r_id] += jc
            rad_mast_sum[r_id] += 1.0 if tm else 0.0
            rad_cross_sum[r_id] += 1.0 if cb else 0.0
            rad_desc_sum[r_id] += 1.0 if ds else 0.0
            d_val = float(min_dist[p_idx])
            cand_list = exemplar_candidates[int(r_id)]
            if len(cand_list) < 10 or d_val < cand_list[-1][0]:
                # Keep compact float32 crop
                crop_f = all_crops[p_idx].astype(np.float32)
                cand_list.append((d_val, crop_f))
                cand_list.sort(key=lambda t: t[0])
                if len(cand_list) > 10:
                    cand_list.pop()

        scan_out: List[dict] = []
        for ti, (tok, (s0, s1)) in enumerate(zip(rtoks, tok_slices), start=1):
            r_ids = [f"R{int(rid):02d}" for rid in assigned[s0:s1]]
            if not r_ids:
                continue
            context_counts[tok.context] = context_counts.get(tok.context, 0) + 1
            scan_out.append({
                "token_id": f"{sid}_T{ti:04d}",
                "context": tok.context,
                "line_idx": int(tok.line_idx),
                "pos_in_line": int(tok.pos_in_line),
                "line_len": int(tok.line_len),
                "bbox": [int(v) for v in tok.bbox],
                "radicals": r_ids,
                "token_str": "-".join(r_ids),
                "ring_idx": int(tok.ring_idx) if tok.ring_idx is not None else None,
                "theta_deg": float(tok.theta_deg) if tok.theta_deg is not None else None,
            })
        tokens_by_scan[sid] = scan_out

    print(f"[topology] Full corpus radical assignment complete ({time.time() - t_assign:.1f}s)", flush=True)

    # Render individual radical exemplar PNGs & sprite sheet
    radicals_meta = []
    exemplars_by_id: Dict[str, List[np.ndarray]] = {}
    for r_id in range(best_k):
        rid_str = f"R{r_id:02d}"
        cnt = int(rad_counts[r_id])
        denom = max(cnt, 1)
        ex_list = [c for _, c in exemplar_candidates[r_id]]
        exemplars_by_id[rid_str] = ex_list[:6]
        ex_path = rad_dir / f"{rid_str}.png"
        if ex_list:
            render_radical_exemplar(ex_list[0], str(ex_path), size=72)
        else:
            render_radical_exemplar(np.zeros((16, 16), dtype=np.float32), str(ex_path), size=72)
        radicals_meta.append({
            "radical_id": rid_str,
            "count": cnt,
            "loops_mean": round(float(rad_loops_sum[r_id] / denom), 3),
            "junctions_mean": round(float(rad_junc_sum[r_id] / denom), 3),
            "has_tall_mast": bool((rad_mast_sum[r_id] / denom) >= 0.40),
            "has_crossbar": bool((rad_cross_sum[r_id] / denom) >= 0.40),
            "has_descender": bool((rad_desc_sum[r_id] / denom) >= 0.40),
            "exemplar_crop_path": str(ex_path),
        })

    sprite_path = plates_dir / "radical_codebook.png"
    render_codebook_sprite_sheet(radicals_meta, exemplars_by_id, str(sprite_path), n_exemplars=6)

    # Render polar preview plates on detected radial wheel scans (up to 4)
    img_path_by_id = {s["scan_id"]: s["image_path"] for s in content_scans}
    wheel_scans = [
        sid for sid in scan_ids_sorted
        if meta_by_scan[sid].get("has_wheel") and meta_by_scan[sid].get("num_rings", 0) >= 1
    ]
    polar_plates = []
    # Prefer S115, S128, S131 if detected, plus top ring-count wheels
    preferred = [s for s in ("S115", "S128", "S131") if s in wheel_scans]
    others = sorted([s for s in wheel_scans if s not in preferred], key=lambda s: -meta_by_scan[s].get("num_rings", 0))
    for sid in (preferred + others)[:4]:
        out_p = plates_dir / f"polar_unwrap_{sid}.png"
        if render_polar_preview_plate(sid, img_path_by_id[sid], str(out_p)):
            polar_plates.append(str(out_p))

    # Render representative layout overlay QA plates
    overlay_plates = []
    qa_candidates = ["S004", "S020", "S115", "S145", "S185"]
    for sid in qa_candidates:
        if sid in img_path_by_id and tokens_by_scan.get(sid):
            out_ov = plates_dir / f"layout_overlay_{sid}.png"
            render_layout_overlay_plate(sid, img_path_by_id[sid], tokens_by_scan[sid], str(out_ov))
            overlay_plates.append(str(out_ov))

    # Atomically write exact schemas
    codebook_payload = {
        "granularity_selected": best_gran,
        "mdl_scores": mdl_scores,
        "num_radicals": int(best_k),
        "sprite_sheet_path": str(sprite_path),
        "radicals": radicals_meta,
    }
    tokens_total_final = sum(len(v) for v in tokens_by_scan.values())
    tokens_payload = {
        "total_tokens": int(tokens_total_final),
        "tokens_by_scan": tokens_by_scan,
    }

    # Summary statistics across all 205 scans
    per_scan_summary = {}
    unique_token_types = set()
    total_rad_instances = int(rad_counts.sum())
    for sid in scan_ids_sorted:
        stoks = tokens_by_scan[sid]
        ctx_local: Dict[str, int] = {}
        for t in stoks:
            ctx_local[t["context"]] = ctx_local.get(t["context"], 0) + 1
            unique_token_types.add(t["token_str"])
        per_scan_summary[sid] = {
            "num_tokens": len(stoks),
            "contexts": ctx_local,
            "has_wheel": bool(meta_by_scan[sid].get("has_wheel")),
            "num_rings": int(meta_by_scan[sid].get("num_rings", 0)),
        }

    results_payload = {
        "num_scans_processed": len(scan_ids_sorted),
        "total_tokens": int(tokens_total_final),
        "total_radical_instances": total_rad_instances,
        "mean_radicals_per_token": round(total_rad_instances / float(max(tokens_total_final, 1)), 4),
        "unique_token_types": len(unique_token_types),
        "granularity_selected": best_gran,
        "mdl_scores": mdl_scores,
        "num_radicals": int(best_k),
        "context_counts": context_counts,
        "wheel_scans_detected": wheel_scans,
        "plates": {
            "radical_codebook": str(sprite_path),
            "polar_previews": polar_plates,
            "layout_overlays": overlay_plates,
        },
        "runtime_seconds": round(time.time() - t0, 2),
        "per_scan": per_scan_summary,
    }

    atomic_write_json(out_dir / "codebook.json", codebook_payload)
    atomic_write_json(out_dir / "tokens.json", tokens_payload)
    atomic_write_json(out_dir / "results.json", results_payload)
    print(
        f"[topology] Done in {results_payload['runtime_seconds']:.1f}s | "
        f"tokens={tokens_total_final:,} | radicals={best_k} ({best_gran}) | "
        f"wheels={len(wheel_scans)}",
        flush=True,
    )
    return results_payload


if __name__ == "__main__":
    manifest_p = PROJECT_ROOT / "data" / "manifest.json"
    out_p = PROJECT_ROOT / "data" / "topology"
    run_corpus_pipeline(manifest_p, out_p)
