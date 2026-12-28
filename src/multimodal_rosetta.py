#!/usr/bin/env python3
"""
Self-Supervised Internal Cross-Modal Triangulation & Diagram Combinatorics.

Strictly tabula rasa: derives all measurements, morphological features,
star/vessel/ring counts, permutation statistics, and visual plates solely
from raw scan pixels, geometry, and the unsupervised radical tokens in
data/topology/tokens.json. Zero external references or prior alphabets.
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal, stats
from skimage import color as skcolor
from skimage import measure, morphology

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCANS_DIR = DATA_DIR / "scans"
MANIFEST_PATH = DATA_DIR / "manifest.json"
TOPOLOGY_TOKENS_PATH = DATA_DIR / "topology" / "tokens.json"
CODICOLOGY_RESULTS_PATH = DATA_DIR / "codicology" / "results.json"
ROSETTA_DIR = DATA_DIR / "rosetta"
PLATES_DIR = ROSETTA_DIR / "plates"

CYCLIC_DIVISORS = [4, 7, 10, 12, 15, 24, 28, 30, 60, 360]
MORPH_FEATURE_NAMES = [
    # Color (9)
    "lab_L_mean",
    "lab_a_mean",
    "lab_b_mean",
    "lab_a_std",
    "lab_b_std",
    "pigment_green_frac",
    "pigment_rust_frac",
    "pigment_ochre_frac",
    "pigment_blue_frac",
    # Shape (9)
    "aspect_ratio_log",
    "solidity",
    "branch_point_density",
    "endpoint_density",
    "vertical_com",
    "compactness",
    "contour_highfreq_ratio",
    "eccentricity",
    "green_over_earth_ratio",
]
COLOR_INDICES = list(range(9))
SHAPE_INDICES = list(range(9, 18))

DEFAULT_RADIAL_SCANS = [
    "S115", "S122", "S123", "S124", "S125", "S126", "S127",
    "S128", "S129", "S130", "S131", "S132", "S133", "S134", "S135",
]
DEFAULT_MULTI_CATALOG_SCANS = [
    "S163", "S164", "S165", "S176", "S177", "S178",
    "S179", "S180", "S181", "S182", "S183",
]
DEFAULT_SINGLE_BOTANICAL_EXTRA = [
    "S118", "S119", "S121",
    "S166", "S167", "S168", "S169", "S170", "S172", "S173", "S174", "S175",
]
DEFAULT_FOLDOUT_RANGE = (157, 159)
DEFAULT_STARRED_RANGE = (184, 206)
DEFAULT_BOTANICAL_RANGE = (4, 114)


# ---------------------------------------------------------------------------
# Atomic IO & general utilities
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, payload: Any) -> None:
    """Atomically write JSON via temporary sibling file + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    os.replace(tmp_path, path)


def scan_num(scan_id: str) -> int:
    """Extract numeric PDF page index from scan ID like 'S115' -> 115."""
    digits = "".join(ch for ch in scan_id if ch.isdigit())
    return int(digits) if digits else -1


def load_font(size: int = 16, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Menlo.ttc",
        ]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def seq_levenshtein(a: Sequence[Any], b: Sequence[Any]) -> int:
    """Exact Levenshtein edit distance between two symbol sequences."""
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    if la < lb:
        a, b = b, a
        la, lb = lb, la
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        ai = a[i - 1]
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[lb]


def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Compute Benjamini-Hochberg FDR-adjusted q-values preserving order."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(arr)
    ranked = arr[order]
    q_ranked = np.empty(m, dtype=np.float64)
    running_min = 1.0
    for idx in range(m - 1, -1, -1):
        rank = idx + 1
        val = min(1.0, ranked[idx] * m / rank)
        running_min = min(running_min, val)
        q_ranked[idx] = running_min
    out = np.empty(m, dtype=np.float64)
    out[order] = q_ranked
    return [float(x) for x in out]


def parse_radicals(token: Dict[str, Any]) -> Tuple[str, ...]:
    """Extract canonical tuple of radical IDs from a topology token record."""
    rads = token.get("radicals")
    if isinstance(rads, list) and rads:
        return tuple(str(r) for r in rads)
    tstr = token.get("token_str", "")
    if tstr:
        return tuple(p for p in str(tstr).split("-") if p)
    return ()


def mutual_information_bits(
    x: Sequence[Any], y: Sequence[Any]
) -> Tuple[float, float]:
    """Return (raw_MI_bits, miller_madow_corrected_MI_bits)."""
    n = len(x)
    if n == 0 or len(y) != n:
        return 0.0, 0.0
    cx = Counter(x)
    cy = Counter(y)
    cxy = Counter(zip(x, y))
    mi = 0.0
    for (xi, yi), count in cxy.items():
        pxy = count / n
        px = cx[xi] / n
        py = cy[yi] / n
        if pxy > 0 and px > 0 and py > 0:
            mi += pxy * math.log2(pxy / (px * py))
    bias = ((len(cx) - 1) * (len(cy) - 1)) / (2.0 * n * math.log(2.0))
    return float(max(0.0, mi)), float(max(0.0, mi - bias))


def permutation_mi_test(
    x: Sequence[Any],
    y: Sequence[Any],
    n_perm: int = 5000,
    seed: int = 42,
) -> Dict[str, Any]:
    """Empirical MI + Miller-Madow correction + permutation p-value."""
    n = len(x)
    if n < 6 or len(set(x)) < 2 or len(set(y)) < 2:
        return {
            "n": int(n),
            "n_x": int(len(set(x))),
            "n_y": int(len(set(y))),
            "mi_bits": 0.0,
            "mi_mm_bits": 0.0,
            "null_mean_bits": 0.0,
            "p_value": 1.0,
            "n_perm": 0,
        }
    obs_mi, obs_mm = mutual_information_bits(x, y)
    # Encode as contiguous integers for fast numpy permutation MI
    ux = {v: i for i, v in enumerate(sorted(set(x), key=str))}
    uy = {v: i for i, v in enumerate(sorted(set(y), key=str))}
    xi = np.array([ux[v] for v in x], dtype=np.int32)
    yi = np.array([uy[v] for v in y], dtype=np.int32)
    kx, ky = len(ux), len(uy)
    px = np.bincount(xi, minlength=kx) / n
    py = np.bincount(yi, minlength=ky) / n
    log_pxpy = np.log2(np.maximum(np.outer(px, py), 1e-18))

    rng = np.random.default_rng(seed)
    ge = 0
    null_sum = 0.0
    for _ in range(n_perm):
        yp = rng.permutation(yi)
        joint = np.bincount(xi * ky + yp, minlength=kx * ky).reshape(kx, ky)
        nz = joint > 0
        pxy = joint[nz] / n
        mi_p = float(np.sum(pxy * (np.log2(pxy) - log_pxpy[nz])))
        null_sum += mi_p
        if mi_p >= obs_mi - 1e-12:
            ge += 1
    return {
        "n": int(n),
        "n_x": int(kx),
        "n_y": int(ky),
        "mi_bits": float(obs_mi),
        "mi_mm_bits": float(obs_mm),
        "null_mean_bits": float(null_sum / n_perm),
        "p_value": float((ge + 1) / (n_perm + 1)),
        "n_perm": int(n_perm),
    }


def jensen_shannon_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """Base-2 Jensen-Shannon divergence between two discrete distributions."""
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    sp, sq = p.sum(), q.sum()
    if sp <= 0 or sq <= 0:
        return 0.0
    p = p / sp
    q = q / sq
    m = 0.5 * (p + q)
    def _kl(a: np.ndarray, b: np.ndarray) -> float:
        mask = a > 0
        return float(np.sum(a[mask] * np.log2(a[mask] / np.maximum(b[mask], 1e-18))))
    return float(max(0.0, 0.5 * _kl(p, m) + 0.5 * _kl(q, m)))


def mean_pairwise_jsd(counts_matrix: np.ndarray) -> float:
    """Mean pairwise JSD across rows of a K x V count matrix."""
    k = counts_matrix.shape[0]
    if k < 2:
        return 0.0
    vals = []
    for i in range(k):
        for j in range(i + 1, k):
            vals.append(jensen_shannon_divergence(counts_matrix[i], counts_matrix[j]))
    return float(np.mean(vals)) if vals else 0.0


# ---------------------------------------------------------------------------
# Color unmixing & foreground segmentation
# ---------------------------------------------------------------------------

def load_rgb_image(path: Path, max_dim: Optional[int] = None) -> Tuple[np.ndarray, float]:
    """Load RGB uint8 numpy array and return (array, scale_factor_from_original)."""
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        w0, h0 = rgb.size
        scale = 1.0
        if max_dim is not None and max(w0, h0) > max_dim:
            scale = max_dim / float(max(w0, h0))
            nw = max(1, int(round(w0 * scale)))
            nh = max(1, int(round(h0 * scale)))
            rgb = rgb.resize((nw, nh), Image.Resampling.BILINEAR)
        return np.asarray(rgb, dtype=np.uint8), scale


def segment_layers(rgb: np.ndarray) -> Dict[str, Any]:
    """
    Unmix scan RGB into vellum, dark ink, chromatic paint, and pigment masks
    using CIE-LAB distance from robustly estimated local/global vellum.
    """
    lab = skcolor.rgb2lab(rgb)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    chroma = np.hypot(a, b)

    # Ignore pure dark scanner frames and saturated white background
    valid = (L > 18.0) & (L < 96.5)
    if np.count_nonzero(valid) < 100:
        valid = np.ones_like(L, dtype=bool)
    L_hi = np.percentile(L[valid], 55)
    vellum_cand = valid & (L >= L_hi) & (chroma < 26.0)
    if np.count_nonzero(vellum_cand) < 100:
        vellum_cand = valid
    vellum_lab = np.array(
        [
            float(np.median(L[vellum_cand])),
            float(np.median(a[vellum_cand])),
            float(np.median(b[vellum_cand])),
        ],
        dtype=np.float64,
    )
    delta_e = np.sqrt(
        (L - vellum_lab[0]) ** 2
        + (a - vellum_lab[1]) ** 2
        + (b - vellum_lab[2]) ** 2
    )
    vellum_chroma = float(math.hypot(vellum_lab[1], vellum_lab[2]))
    paint_chroma_min = max(13.5, vellum_chroma + 5.0)
    # Keep rich dark ink strokes (scanner bed borders are removed via connected-component frame_mask)
    is_ink = (L < max(44.0, vellum_lab[0] - 20.0)) & (chroma < max(20.0, vellum_chroma + 8.0))
    is_paint = (delta_e > 14.5) & (chroma >= paint_chroma_min) & (L < 95.0)
    # Include saturated dark pigments (deep green/rust) and clearly hue-shifted faint green/blue washes
    is_paint = is_paint | ((delta_e > 17.5) & (chroma >= max(14.5, vellum_chroma + 4.5)))
    is_paint = is_paint | ((a < vellum_lab[1] - 7.5) & (delta_e > 10.5) & (L > 18.0))
    is_paint = is_paint | ((b < vellum_lab[2] - 8.5) & (delta_e > 10.5) & (L > 18.0))
    is_ink_only = is_ink & (~is_paint)
    is_fg = is_ink_only | is_paint

    # Pigment sub-masks relative to page vellum (purely empirical LAB quadrants)
    green = is_paint & (a < min(-3.5, vellum_lab[1] - 5.5)) & (L > 18.0)
    rust = is_paint & (a > max(6.5, vellum_lab[1] + 5.0)) & (b > -2.0)
    blue = is_paint & (b < min(-3.0, vellum_lab[2] - 7.5))
    ochre = is_paint & (b > max(14.5, vellum_chroma + 6.5)) & (a >= -3.5) & (a <= max(12.0, vellum_lab[1] + 6.5)) & (L > 36.0)

    # Clear narrow outer frame (scanner bed shadow)
    h, w = L.shape
    frame_mask = np.ones((h, w), dtype=bool)
    pad_y = max(2, int(0.012 * h))
    pad_x = max(2, int(0.012 * w))
    frame_mask[:pad_y, :] = False
    frame_mask[-pad_y:, :] = False
    frame_mask[:, :pad_x] = False
    frame_mask[:, -pad_x:] = False

    # Suppress black border-connected components (scanner bed) without deleting interior dark ink
    dark_all = (L < 22.0)
    if np.any(dark_all):
        lbl, _ = ndimage.label(dark_all)
        border_lbls = np.unique(
            np.concatenate([lbl[0, :], lbl[-1, :], lbl[:, 0], lbl[:, -1]])
        )
        border_lbls = border_lbls[border_lbls > 0]
        if border_lbls.size > 0:
            is_border_bg = np.isin(lbl, border_lbls)
            is_border_bg = ndimage.binary_dilation(is_border_bg, iterations=2)
            frame_mask &= ~is_border_bg

    return {
        "lab": lab,
        "L": L,
        "a": a,
        "b": b,
        "chroma": chroma,
        "delta_e": delta_e,
        "vellum_lab": vellum_lab,
        "ink": is_ink_only & frame_mask,
        "paint": is_paint & frame_mask,
        "fg": is_fg & frame_mask,
        "green": green & frame_mask,
        "rust": rust & frame_mask,
        "blue": blue & frame_mask,
        "ochre": ochre & frame_mask,
        "frame_mask": frame_mask,
    }


def extract_morphology_features(
    rgb_crop: np.ndarray, mask: Optional[np.ndarray] = None
) -> Optional[np.ndarray]:
    """
    Extract 18-D visual morphological descriptor vector (9 color + 9 shape)
    from a botanical specimen or miniature organ RGB crop.
    """
    if rgb_crop.size == 0 or rgb_crop.shape[0] < 12 or rgb_crop.shape[1] < 12:
        return None
    layers = segment_layers(rgb_crop)
    fg = layers["fg"] if mask is None else (mask.astype(bool) & layers["frame_mask"])
    if np.count_nonzero(fg) < 40:
        fg = layers["ink"] | layers["paint"]
    if np.count_nonzero(fg) < 40:
        return None

    # Clean tiny noise specks
    fg_clean = morphology.remove_small_objects(fg, max_size=19)
    if np.count_nonzero(fg_clean) < 35:
        fg_clean = fg

    h, w = fg_clean.shape
    ys, xs = np.nonzero(fg_clean)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    bh = max(1, y1 - y0)
    bw = max(1, x1 - x0)

    # Color stats over foreground pixels (prefer paint pixels for chroma means if present)
    paint_fg = layers["paint"] & fg_clean
    color_mask = paint_fg if np.count_nonzero(paint_fg) >= 25 else fg_clean
    L_vals = layers["L"][color_mask]
    a_vals = layers["a"][color_mask]
    b_vals = layers["b"][color_mask]
    n_fg = float(np.count_nonzero(fg_clean))

    green_f = float(np.count_nonzero(layers["green"] & fg_clean)) / n_fg
    rust_f = float(np.count_nonzero(layers["rust"] & fg_clean)) / n_fg
    ochre_f = float(np.count_nonzero(layers["ochre"] & fg_clean)) / n_fg
    blue_f = float(np.count_nonzero(layers["blue"] & fg_clean)) / n_fg
    green_earth = (green_f + 0.01) / (rust_f + ochre_f + 0.01)

    # Shape stats on downscaled mask (max dim 220 for crisp & fast skeleton)
    sub_mask = fg_clean[y0:y1, x0:x1]
    if max(sub_mask.shape) > 220:
        sc = 220.0 / max(sub_mask.shape)
        sh = max(8, int(round(sub_mask.shape[0] * sc)))
        sw = max(8, int(round(sub_mask.shape[1] * sc)))
        sub_mask = np.asarray(
            Image.fromarray((sub_mask.astype(np.uint8) * 255)).resize(
                (sw, sh), Image.Resampling.NEAREST
            )
        ) > 127
    sub_closed = ndimage.binary_closing(sub_mask, iterations=1)
    area = float(np.count_nonzero(sub_closed))
    if area < 16.0:
        return None

    # Skeleton branching & endpoints
    skel = morphology.skeletonize(sub_closed)
    skel_len = max(1.0, float(np.count_nonzero(skel)))
    k_nb = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], dtype=np.int32)
    nb_count = ndimage.convolve(skel.astype(np.int32), k_nb, mode="constant", cval=0)
    branch_pts = float(np.count_nonzero(skel & (nb_count >= 3)))
    end_pts = float(np.count_nonzero(skel & (nb_count == 1)))
    branch_density = branch_pts / skel_len
    endpoint_density = end_pts / skel_len

    # Region properties on unified mask
    labeled = sub_closed.astype(np.int32)
    props = measure.regionprops(labeled)
    if props:
        rp = props[0]
        solidity = float(rp.solidity)
        eccentricity = float(rp.eccentricity)
        perim = max(1.0, float(rp.perimeter))
        compactness = float(min(1.0, 4.0 * math.pi * area / (perim * perim)))
        com_y = float(rp.centroid[0]) / max(1.0, sub_closed.shape[0] - 1.0)
    else:
        solidity, eccentricity, compactness, com_y = 0.5, 0.5, 0.3, 0.5

    # Contour radial Fourier high-frequency ratio (serration proxy)
    contours = measure.find_contours(sub_closed.astype(np.float32), 0.5)
    hf_ratio = 0.0
    if contours:
        longest = max(contours, key=lambda c: len(c))
        if len(longest) >= 32:
            # Resample uniformly along contour to 128 points
            idx = np.linspace(0, len(longest) - 1, 128).astype(np.int32)
            pts = longest[idx]
            cy, cx = pts[:, 0].mean(), pts[:, 1].mean()
            radii = np.hypot(pts[:, 0] - cy, pts[:, 1] - cx)
            radii = radii - radii.mean()
            spec = np.abs(np.fft.rfft(radii)) ** 2
            denom = float(np.sum(spec[2:]))
            if denom > 1e-12:
                hf_ratio = float(np.sum(spec[6:]) / denom)

    vec = np.array(
        [
            float(np.mean(L_vals)),
            float(np.mean(a_vals)),
            float(np.mean(b_vals)),
            float(np.std(a_vals)),
            float(np.std(b_vals)),
            green_f,
            rust_f,
            ochre_f,
            blue_f,
            math.log(bh / float(bw)),
            solidity,
            branch_density,
            endpoint_density,
            com_y,
            compactness,
            hf_ratio,
            eccentricity,
            math.log(green_earth),
        ],
        dtype=np.float64,
    )
    if not np.all(np.isfinite(vec)):
        return None
    return vec


# ---------------------------------------------------------------------------
# Pillar 1: Exact Diagram Combinatorics & Cyclic Arithmetic
# ---------------------------------------------------------------------------

def detect_wheel_center_and_rings(
    fg_mask: np.ndarray, ink_mask: np.ndarray
) -> Dict[str, Any]:
    """
    Detect dominant concentric circular diagram center (cx, cy), outer radius,
    concentric ring bands, angular radial dividers (sectors), and start line.
    Works purely via gradient-aligned circular Hough voting + radial/angular profiles.
    """
    h, w = fg_mask.shape
    min_dim = float(min(h, w))

    # Downscale to ~260px for fast robust center voting
    target = 260.0
    sc = min(1.0, target / max(h, w))
    sh, sw = max(32, int(round(h * sc))), max(32, int(round(w * sc)))
    fg_s = np.asarray(
        Image.fromarray((fg_mask.astype(np.uint8) * 255)).resize(
            (sw, sh), Image.Resampling.BILINEAR
        )
    ) > 80
    fg_smooth = ndimage.gaussian_filter(fg_s.astype(np.float32), sigma=1.2)
    gy, gx = np.gradient(fg_smooth)
    gmag = np.hypot(gx, gy)
    edge_thresh = np.percentile(gmag[gmag > 0], 78) if np.any(gmag > 0) else 1.0
    ey, ex = np.nonzero(gmag > edge_thresh)

    if ey.size < 40:
        cx_s, cy_s = sw / 2.0, sh / 2.0
    else:
        # Subsample edge pixels for speed
        if ey.size > 3500:
            step = max(1, ey.size // 3500)
            ey, ex = ey[::step], ex[::step]
        ux = gx[ey, ex] / np.maximum(gmag[ey, ex], 1e-6)
        uy = gy[ey, ex] / np.maximum(gmag[ey, ex], 1e-6)
        acc = np.zeros((sh, sw), dtype=np.float32)
        radii_vote = np.linspace(0.14 * min(sh, sw), 0.48 * min(sh, sw), 22)
        for r in radii_vote:
            for sign in (-1.0, 1.0):
                vx = np.rint(ex + sign * r * ux).astype(np.int32)
                vy = np.rint(ey + sign * r * uy).astype(np.int32)
                ok = (vx >= int(0.15 * sw)) & (vx < int(0.85 * sw)) & (
                    vy >= int(0.15 * sh)
                ) & (vy < int(0.85 * sh))
                np.add.at(acc, (vy[ok], vx[ok]), 1.0)
        acc_smooth = ndimage.gaussian_filter(acc, sigma=3.5)
        best_idx = int(np.argmax(acc_smooth))
        cy_s, cx_s = divmod(best_idx, sw)

    # Check circular strength & refine center on higher resolution
    cx = float(cx_s) / sc
    cy = float(cy_s) / sc
    max_r = int(0.49 * min_dim)

    # Build radial ink profile P(r) via polar sampling
    n_theta = 360
    thetas = np.deg2rad(np.arange(n_theta, dtype=np.float64))
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    radii = np.arange(0, max_r, dtype=np.float64)
    px = np.rint(cx + np.outer(radii, cos_t)).astype(np.int32)
    py = np.rint(cy + np.outer(radii, sin_t)).astype(np.int32)
    valid = (px >= 0) & (px < w) & (py >= 0) & (py < h)

    polar_fg = np.zeros((len(radii), n_theta), dtype=np.float32)
    polar_fg[valid] = fg_mask[py[valid], px[valid]].astype(np.float32)
    polar_ink = np.zeros((len(radii), n_theta), dtype=np.float32)
    polar_ink[valid] = ink_mask[py[valid], px[valid]].astype(np.float32)

    radial_prof = polar_fg.mean(axis=1)
    radial_smooth = ndimage.gaussian_filter1d(radial_prof, sigma=max(1.5, 0.004 * min_dim))

    # Determine outer radius where radial density falls below floor
    outer_candidates = np.nonzero(radial_smooth > max(0.10, 0.28 * float(radial_smooth.max())))[0]
    r_outer = int(outer_candidates[-1]) if outer_candidates.size > 0 else int(0.40 * min_dim)
    r_outer = max(int(0.15 * min_dim), min(max_r - 1, r_outer))

    # Detect concentric rings (pad with zeros past r_outer so outermost ring peak is always captured)
    r_raw = polar_ink[: min(len(polar_ink), r_outer + 10)].mean(axis=1)
    r_padded = np.pad(r_raw, (0, 12), mode="constant", constant_values=0.0)
    r_ink_prof = ndimage.gaussian_filter1d(r_padded, sigma=max(1.2, 0.003 * min_dim))
    span = float(r_ink_prof.max() - r_ink_prof.min())
    prom_thresh = max(0.030, 0.14 * span)
    ring_peaks, _ = signal.find_peaks(
        r_ink_prof,
        prominence=prom_thresh,
        distance=max(8, int(0.025 * min_dim)),
    )
    # Require minimum radius away from center singularity
    ring_radii = [int(r) for r in ring_peaks if int(0.04 * min_dim) <= r <= r_outer + 6]

    # Measure circularity confidence: variance & peak strength of radial profile
    wheel_score = float(np.std(r_ink_prof) * (1.0 + len(ring_radii) * 0.25))

    # Detect radial divider lines / sectors via angular continuity score
    r_in = max(int(0.08 * r_outer), int(ring_radii[0]) if len(ring_radii) >= 2 else int(0.20 * r_outer))
    r_out = int(0.96 * r_outer)
    if r_out > r_in + 10:
        band = polar_ink[r_in:r_out, :]
        # Local angular contrast emphasizes narrow radial spokes over dense circular rings
        band_blur = ndimage.uniform_filter1d(band, size=11, axis=1, mode="wrap")
        spoke_band = np.clip(band - band_blur, 0.0, 1.0)
        ang_prof = spoke_band.mean(axis=0)
        ang_smooth = ndimage.gaussian_filter1d(ang_prof, sigma=1.2, mode="wrap")
        ang_base = float(np.median(ang_smooth))
        ang_mad = float(np.median(np.abs(ang_smooth - ang_base))) + 1e-6
        # Tile for wrap-around peak detection
        tiled = np.concatenate([ang_smooth, ang_smooth, ang_smooth])
        sp_peaks, sp_props = signal.find_peaks(
            tiled,
            height=ang_base + max(0.025, 3.0 * ang_mad),
            prominence=max(0.02, 2.2 * ang_mad),
            distance=5,
        )
        sp_peaks = [int(p - 360) for p in sp_peaks if 360 <= p < 720]
        # Strongest radial start line (single longest dark ray)
        raw_ray = ndimage.gaussian_filter1d(band.mean(axis=0), sigma=1.0, mode="wrap")
        start_angle = int(np.argmax(raw_ray))
        start_strength = float(
            (raw_ray[start_angle] - np.median(raw_ray))
            / (np.std(raw_ray) + 1e-6)
        )
    else:
        sp_peaks = []
        start_angle = 0
        start_strength = 0.0

    # Also detect prominent circular symmetry peaks for multi-wheel foldouts
    return {
        "cx": float(cx),
        "cy": float(cy),
        "r_outer": int(r_outer),
        "ring_count": int(len(ring_radii)),
        "ring_radii": ring_radii,
        "spoke_count": int(len(sp_peaks)),
        "spoke_angles_deg": sp_peaks,
        "start_line_angle_deg": int(start_angle),
        "start_line_zscore": round(start_strength, 3),
        "wheel_confidence": round(wheel_score, 4),
    }


def classify_star_crop(crop_ink: np.ndarray) -> Dict[str, Any]:
    """
    Classify a compact star-like glyph mask into 'filled', 'hollow', or 'tailed'
    purely from pixel morphology (fill/solidity, interior hole, tail elongation).
    """
    mask = crop_ink.astype(bool)
    area = int(np.count_nonzero(mask))
    if area < 10:
        return {
            "star_class": "filled",
            "area": area,
            "solidity": 1.0,
            "num_holes": 0,
            "aspect_ratio": 1.0,
            "tail_ratio": 1.0,
            "center_brightness_diff": 0.0,
        }
    props = measure.regionprops(mask.astype(np.int32))
    if not props:
        return {
            "star_class": "filled",
            "area": area,
            "solidity": 1.0,
            "num_holes": 0,
            "aspect_ratio": 1.0,
            "tail_ratio": 1.0,
            "center_brightness_diff": 0.0,
        }
    rp = props[0]
    solidity = float(rp.solidity)
    maj = max(1.0, float(rp.axis_major_length))
    mnr = max(1.0, float(rp.axis_minor_length))
    aspect_ratio = maj / mnr

    # Enclosed interior holes (Euler characteristic proxy)
    filled_mask = ndimage.binary_fill_holes(mask)
    hole_mask = filled_mask & (~mask)
    hole_lbl, n_raw_holes = ndimage.label(hole_mask)
    hole_sizes = [
        int(np.count_nonzero(hole_lbl == i)) for i in range(1, n_raw_holes + 1)
    ]
    sig_holes = sum(1 for s in hole_sizes if s >= max(3, int(0.03 * area)))

    # Center vs outer ring ink density
    cy, cx = rp.centroid
    yy, xx = np.indices(mask.shape)
    rr = np.hypot(yy - cy, xx - cx)
    r_max = max(2.0, float(rr[mask].max()))
    inner = rr <= 0.35 * r_max
    mid_ring = (rr > 0.35 * r_max) & (rr <= 0.80 * r_max)
    inner_fill = float(mask[inner].mean()) if np.any(inner) else 1.0
    ring_fill = float(mask[mid_ring].mean()) if np.any(mid_ring) else 0.0
    center_diff = ring_fill - inner_fill

    # Radial tail ratio: compare max distance to 75th percentile distance of ink pixels
    dist_pts = rr[mask]
    p75 = float(np.percentile(dist_pts, 75))
    tail_ratio = float(dist_pts.max() / max(1.0, p75))

    # Classification rule derived purely from physical geometry
    if aspect_ratio >= 1.85 or (tail_ratio >= 1.78 and aspect_ratio >= 1.50):
        star_class = "tailed"
    elif inner_fill >= 0.58 and center_diff <= 0.12:
        star_class = "filled"
    elif sig_holes >= 1 or center_diff > 0.08 or solidity < 0.54:
        star_class = "hollow"
    else:
        star_class = "filled"

    return {
        "star_class": star_class,
        "area": area,
        "solidity": round(solidity, 4),
        "num_holes": int(sig_holes),
        "aspect_ratio": round(aspect_ratio, 4),
        "tail_ratio": round(tail_ratio, 4),
        "center_brightness_diff": round(center_diff, 4),
    }


def detect_stars_in_region(
    ink_mask: np.ndarray,
    paint_mask: np.ndarray,
    region_mask: Optional[np.ndarray] = None,
    min_area: int = 25,
    max_area: int = 1800,
    min_circularity_hint: float = 0.08,
) -> List[Dict[str, Any]]:
    """Detect compact star-like symbols (dark ink or painted) inside region_mask."""
    fg = ink_mask | paint_mask
    if region_mask is not None:
        fg = fg & region_mask
    # Close tiny 1px breaks inside star rays without merging neighboring text
    lbl, n_lbl = ndimage.label(fg)
    stars: List[Dict[str, Any]] = []
    if n_lbl == 0:
        return stars
    slices = ndimage.find_objects(lbl)
    for i, sl in enumerate(slices, start=1):
        if sl is None:
            continue
        sub = lbl[sl] == i
        area = int(np.count_nonzero(sub))
        if area < min_area or area > max_area:
            continue
        sh, sw = sub.shape
        if sh < 6 or sw < 6 or sh > 95 or sw > 95:
            continue
        ratio = max(sh, sw) / float(max(1, min(sh, sw)))
        if ratio > 3.2:
            continue
        y0, x0 = int(sl[0].start), int(sl[1].start)
        fill = area / float(sh * sw)
        if fill < min_circularity_hint:
            continue
        info = classify_star_crop(sub)
        info["bbox"] = [x0, y0, int(sw), int(sh)]
        info["cx"] = float(x0 + sw / 2.0)
        info["cy"] = float(y0 + sh / 2.0)
        stars.append(info)
    return stars


def _analyze_single_wheel_region(
    layers: Dict[str, Any],
    x_offset: int,
    inv: float,
) -> Dict[str, Any]:
    fg = layers["fg"]
    ink = layers["ink"]
    paint = layers["paint"]
    wheel = detect_wheel_center_and_rings(fg, ink)
    h, w = fg.shape
    yy, xx = np.indices((h, w))
    rr = np.hypot(yy - wheel["cy"], xx - wheel["cx"])
    annulus = (rr >= 0.14 * wheel["r_outer"]) & (rr <= 1.05 * wheel["r_outer"])

    stars = detect_stars_in_region(
        ink,
        paint,
        region_mask=annulus,
        min_area=30,
        max_area=950,
        min_circularity_hint=0.12,
    )
    closed_paint = ndimage.binary_closing(paint & annulus, iterations=2)
    closed_paint = ndimage.binary_fill_holes(closed_paint)
    lbl_fig, n_fig = ndimage.label(closed_paint)
    figures = []
    if n_fig > 0:
        for i, sl in enumerate(ndimage.find_objects(lbl_fig), start=1):
            if sl is None:
                continue
            sub = lbl_fig[sl] == i
            area = int(np.count_nonzero(sub))
            if area < 320 or area > 22000:
                continue
            sh, sw = sub.shape
            if max(sh, sw) > 0.35 * wheel["r_outer"] * 2:
                continue
            ink_sub = ink[sl]
            ink_overlap = float(np.count_nonzero(ink_sub & ndimage.binary_dilation(sub, iterations=2))) / max(1.0, area)
            if ink_overlap < 0.05:
                continue
            y0, x0 = int(sl[0].start), int(sl[1].start)
            figures.append(
                {
                    "bbox": [int((x0 + x_offset) * inv), int(y0 * inv), int(sw * inv), int(sh * inv)],
                    "area_scaled": int(area),
                }
            )

    # True painted wheel stars on radial wheels (compact warm ochre/yellow or red/blue star marks,
    # excluding vellum background & dark handwritten ring text)
    star_paint = layers["ochre"] & annulus
    painted_stars = detect_stars_in_region(
        np.zeros_like(ink, dtype=bool),
        star_paint,
        region_mask=annulus,
        min_area=20,
        max_area=750,
        min_circularity_hint=0.14,
    )
    if len(painted_stars) < 3:
        # Fallback for blue/rust painted rosette stars on pages without ochre stars
        alt_paint = (layers["rust"] | layers["blue"]) & annulus
        painted_stars = detect_stars_in_region(
            np.zeros_like(ink, dtype=bool),
            alt_paint,
            region_mask=annulus,
            min_area=20,
            max_area=750,
            min_circularity_hint=0.14,
        )
    # Keep stars with genuine star-like compactness (exclude long colored wash strips)
    wheel_stars = []
    for s in painted_stars:
        if s["solidity"] < 0.22 or s["solidity"] > 0.88 or s["aspect_ratio"] > 2.4:
            continue
        x0, y0, sw, sh = s["bbox"]
        p_frac = float(paint[y0 : y0 + sh, x0 : x0 + sw].mean())
        s["paint_frac"] = round(p_frac, 3)
        s["bbox"] = [int((x0 + x_offset) * inv), int(y0 * inv), int(sw * inv), int(sh * inv)]
        s["cx"] = round((s["cx"] + x_offset) * inv, 1)
        s["cy"] = round(s["cy"] * inv, 1)
        wheel_stars.append(s)
    painted_stars = wheel_stars

    # Cluster stars radially/angularly into star clusters
    star_clusters = 0
    if painted_stars:
        pts = np.array([[s["cx"] / inv - x_offset, s["cy"] / inv] for s in painted_stars])
        d_thresh = 0.08 * max(h, w)
        visited = np.zeros(len(painted_stars), dtype=bool)
        for idx in range(len(painted_stars)):
            if visited[idx]:
                continue
            star_clusters += 1
            stack = [idx]
            visited[idx] = True
            while stack:
                cur = stack.pop()
                dists = np.hypot(pts[:, 0] - pts[cur, 0], pts[:, 1] - pts[cur, 1])
                nbrs = np.nonzero((~visited) & (dists <= d_thresh))[0]
                for nb in nbrs:
                    visited[nb] = True
                    stack.append(int(nb))

    wheel["cx"] = round((wheel["cx"] + x_offset) * inv, 1)
    wheel["cy"] = round(wheel["cy"] * inv, 1)
    wheel["r_outer"] = int(round(wheel["r_outer"] * inv))
    wheel["ring_radii"] = [int(round(r * inv)) for r in wheel["ring_radii"]]

    return {
        **wheel,
        "figure_or_motif_count": int(len(figures)),
        "figures_sample": figures[:40],
        "star_candidate_count": int(len(stars)),
        "star_count": int(len(painted_stars)),
        "star_cluster_count": int(star_clusters),
        "star_class_counts": dict(Counter(s["star_class"] for s in painted_stars)),
        "stars_sample": painted_stars[:60],
    }


def _analyze_wheel_scan(args: Tuple[str, str]) -> Dict[str, Any]:
    sid, path = args
    rgb, scale = load_rgb_image(Path(path), max_dim=1200)
    inv = 1.0 / scale
    layers = segment_layers(rgb)
    h, w = layers["fg"].shape

    # Detect multi-wheel horizontal foldouts (2-, 3-, or 4-wheel spreads by aspect ratio)
    aspect = w / float(max(1, h))
    sub_wheels: List[Dict[str, Any]] = []
    if aspect >= 1.25:
        if aspect >= 2.65:
            n_panels = 4
        elif aspect >= 1.90:
            n_panels = 3
        else:
            n_panels = 2
        pw = w // n_panels
        for pi in range(n_panels):
            xs, xe = pi * pw, (pi + 1) * pw if pi < n_panels - 1 else w
            sub_layers = {k: v[:, xs:xe] if isinstance(v, np.ndarray) and v.ndim >= 2 else v for k, v in layers.items()}
            sub_wheels.append(_analyze_single_wheel_region(sub_layers, xs, inv))
        best = max(sub_wheels, key=lambda d: d["wheel_confidence"])
        primary = dict(best)
        primary["is_multi_wheel"] = True
        primary["panel_wheel_count"] = n_panels
        primary["sub_wheels"] = [
            {
                "panel_idx": i,
                "cx": sw["cx"],
                "cy": sw["cy"],
                "r_outer": sw["r_outer"],
                "ring_count": sw["ring_count"],
                "spoke_count": sw["spoke_count"],
                "star_count": sw["star_count"],
                "figure_or_motif_count": sw["figure_or_motif_count"],
            }
            for i, sw in enumerate(sub_wheels)
        ]
        # Aggregate star & figure counts across panels for accurate codex totals
        primary["total_stars_on_scan"] = int(sum(sw["star_count"] for sw in sub_wheels))
        primary["total_figures_on_scan"] = int(sum(sw["figure_or_motif_count"] for sw in sub_wheels))
    else:
        primary = _analyze_single_wheel_region(layers, 0, inv)
        primary["is_multi_wheel"] = False
        primary["panel_wheel_count"] = 1
        primary["sub_wheels"] = []
        primary["total_stars_on_scan"] = int(primary["star_count"])
        primary["total_figures_on_scan"] = int(primary["figure_or_motif_count"])

    primary["scan_id"] = sid
    primary["image_path"] = path
    primary["width_scaled"] = int(w)
    primary["height_scaled"] = int(h)
    primary["scale"] = float(scale)
    return primary


def detect_catalog_objects_on_image(
    rgb: np.ndarray, scale: float, min_area_orig: int = 2400
) -> Dict[str, Any]:
    """
    Segment miniature vessels/jars/roots/organ drawings on catalog pages.
    Returns bounding boxes (in original scan coordinates) and horizontal tiers.
    """
    layers = segment_layers(rgb)
    h, w = layers["fg"].shape
    inv = 1.0 / scale
    min_area_s = max(120, int(min_area_orig * scale * scale))
    max_area_s = int(0.45 * h * w)

    # Combine paint with locally closed thick ink outlines (ignoring thin text strokes)
    paint = ndimage.binary_closing(layers["paint"], iterations=2)
    paint = ndimage.binary_fill_holes(paint)
    # Use a gentle dilation to connect organ stem to root/leaf of the same miniature
    combined = ndimage.binary_closing(paint | morphology.remove_small_objects(layers["ink"], max_size=35), iterations=2)
    lbl, n_lbl = ndimage.label(combined)
    objects: List[Dict[str, Any]] = []
    if n_lbl > 0:
        for i, sl in enumerate(ndimage.find_objects(lbl), start=1):
            if sl is None:
                continue
            sub = lbl[sl] == i
            area = int(np.count_nonzero(sub))
            if area < min_area_s or area > max_area_s:
                continue
            sh, sw = sub.shape
            # Require chromatic pigment wash to distinguish painted vessels/organs/structures from pure text blocks
            p_sub = layers["paint"][sl]
            p_frac = float(np.count_nonzero(p_sub & sub)) / float(max(1, area))
            aspect = sw / float(max(1, sh))
            if p_frac < 0.14:
                continue
            if aspect > 4.2 or sh < 0.045 * h:
                continue
            y0, x0 = int(sl[0].start), int(sl[1].start)
            # Exclude huge background border components spanning whole page
            if sw > 0.90 * w and sh > 0.90 * h:
                continue
            objects.append(
                {
                    "bbox": [int(x0 * inv), int(y0 * inv), int(sw * inv), int(sh * inv)],
                    "cx": round((x0 + sw / 2.0) * inv, 1),
                    "cy": round((y0 + sh / 2.0) * inv, 1),
                    "area_orig": int(round(area * inv * inv)),
                    "paint_frac": round(p_frac, 3),
                }
            )

    # Sort top-to-bottom, left-to-right and cluster into horizontal tiers
    objects.sort(key=lambda o: (o["cy"], o["cx"]))
    tiers: List[List[int]] = []
    if objects:
        h_orig = int(round(h * inv))
        gap_thresh = 0.095 * h_orig
        current_tier = [0]
        anchor_y = objects[0]["cy"]
        for idx in range(1, len(objects)):
            if abs(objects[idx]["cy"] - anchor_y) <= gap_thresh:
                current_tier.append(idx)
                anchor_y = float(np.mean([objects[k]["cy"] for k in current_tier]))
            else:
                tiers.append(current_tier)
                current_tier = [idx]
                anchor_y = objects[idx]["cy"]
        tiers.append(current_tier)

    # Empirical classification: single full-page specimen vs multi-specimen grid
    max_obj_frac = (
        max(o["area_orig"] for o in objects) / float(max(1, h * w * inv * inv))
        if objects
        else 0.0
    )
    page_type = "multi_specimen_grid" if (len(objects) >= 4 and max_obj_frac < 0.25) else (
        "single_specimen" if objects else "sparse_text"
    )

    return {
        "page_type": page_type,
        "object_count": int(len(objects)),
        "tier_count": int(len(tiers)),
        "objects_per_tier": [len(t) for t in tiers],
        "max_object_area_frac": round(max_obj_frac, 4),
        "objects": objects,
    }


def _analyze_catalog_scan(args: Tuple[str, str]) -> Dict[str, Any]:
    sid, path = args
    rgb, scale = load_rgb_image(Path(path), max_dim=950)
    res = detect_catalog_objects_on_image(rgb, scale)
    res["scan_id"] = sid
    res["image_path"] = path
    return res


def _analyze_starred_scan(args: Tuple[str, str]) -> Dict[str, Any]:
    sid, path = args
    rgb, scale = load_rgb_image(Path(path), max_dim=1200)
    inv = 1.0 / scale
    layers = segment_layers(rgb)
    h, w = layers["ink"].shape

    # Identify body text horizontal lines & left text-edge anchor via ink projection
    # Focus on central body columns (0.14W..0.92W) to find text line positions
    body_ink = layers["ink"][:, int(0.14 * w) : int(0.92 * w)]
    row_proj = ndimage.gaussian_filter1d(body_ink.mean(axis=1), sigma=2.0)
    line_peaks, _ = signal.find_peaks(
        row_proj,
        height=max(0.025, 0.25 * float(row_proj.max())) if row_proj.max() > 0 else 0.05,
        distance=max(14, int(0.018 * h)),
    )

    # Estimate paragraph breaks via larger vertical gaps between consecutive text lines
    para_line_indices = []
    if len(line_peaks) > 0:
        gaps = np.diff(line_peaks)
        med_gap = float(np.median(gaps)) if len(gaps) > 0 else 28.0
        para_line_indices.append(int(line_peaks[0]))
        for idx, gap in enumerate(gaps):
            if gap >= max(med_gap * 1.42, med_gap + 12.0):
                para_line_indices.append(int(line_peaks[idx + 1]))

    # Left margin zone where bullet stars live (0.045W .. 0.21W, excluding outer book-edge shadow)
    margin_mask = np.zeros((h, w), dtype=bool)
    margin_mask[int(0.02 * h) : int(0.97 * h), int(0.045 * w) : int(0.21 * w)] = True
    raw_stars = detect_stars_in_region(
        layers["ink"],
        layers["paint"],
        region_mask=margin_mask,
        min_area=int(max(48, 48 * (scale / 0.6) ** 2)),
        max_area=int(max(1150, 1150 * (scale / 0.6) ** 2)),
        min_circularity_hint=0.14,
    )

    # Filter to genuine margin bullets aligned tightly along the vertical star column
    valid_stars: List[Dict[str, Any]] = []
    if raw_stars:
        # Weight column histogram by star paint fraction + area so stray edge dots never hijack x_col
        xs = np.array([s["cx"] for s in raw_stars])
        ws = np.array([max(1.0, float(s["area"])) for s in raw_stars])
        hist, edges = np.histogram(xs, bins=20, range=(0.045 * w, 0.21 * w), weights=ws)
        peak_bin = int(np.argmax(hist))
        x_col = 0.5 * (edges[peak_bin] + edges[peak_bin + 1])

        for s in raw_stars:
            x0, y0, sw, sh = s["bbox"]
            if max(sw, sh) < max(16, int(0.014 * h)):
                continue
            if abs(s["cx"] - x_col) > 0.055 * w:
                continue
            # Check vertical alignment with at least one detected text line (within 0.032*h)
            if len(line_peaks) > 0:
                nearest_dist = float(np.min(np.abs(line_peaks - s["cy"])))
                if nearest_dist > 0.032 * h:
                    continue
            # Check horizontal whitespace gap to immediate right (isolated left bullet, not line-initial glyph)
            rx0 = min(w - 1, x0 + sw + 2)
            rx1 = min(w, x0 + sw + max(10, int(0.012 * w)))
            ry0 = max(0, y0)
            ry1 = min(h, y0 + sh)
            right_gap_ink = float(layers["ink"][ry0:ry1, rx0:rx1].mean()) if rx1 > rx0 else 0.0
            if right_gap_ink > 0.24:
                continue
            p_frac = float(layers["paint"][y0 : y0 + sh, x0 : x0 + sw].mean())
            # Genuine marginal stars carry red/ochre/yellow ink tint or are substantially larger multi-ray marks
            if p_frac < 0.085 and s["area"] < 190:
                continue
            # Reject single tall narrow ink letters sitting next to text
            if p_frac < 0.08 and s["solidity"] > 0.52 and s["aspect_ratio"] > 1.45:
                continue
            s["paint_frac"] = round(p_frac, 3)
            s["bbox"] = [int(x0 * inv), int(y0 * inv), int(sw * inv), int(sh * inv)]
            s["cx"] = round(s["cx"] * inv, 1)
            s["cy"] = round(s["cy"] * inv, 1)
            valid_stars.append(s)

    # Deduplicate overlapping/vertically merged double hits on same star (< 0.024*h)
    valid_stars.sort(key=lambda s: s["cy"])
    dedup_stars: List[Dict[str, Any]] = []
    min_y_sep = 0.024 * h * inv
    for s in valid_stars:
        if dedup_stars and abs(s["cy"] - dedup_stars[-1]["cy"]) < min_y_sep:
            # Keep the one with larger area
            if s["area"] > dedup_stars[-1]["area"]:
                dedup_stars[-1] = s
        else:
            dedup_stars.append(s)

    cls_counts = Counter(s["star_class"] for s in dedup_stars)
    return {
        "scan_id": sid,
        "image_path": path,
        "line_count": int(len(line_peaks)),
        "line_gap_paragraph_count": int(len(para_line_indices)),
        "margin_star_count": int(len(dedup_stars)),
        "star_class_counts": dict(cls_counts),
        "stars": dedup_stars,
    }


def analyze_cyclic_arithmetic(
    count_series: Dict[str, List[int]],
    section_totals: Dict[str, int],
    divisors: Sequence[int] = CYCLIC_DIVISORS,
) -> Dict[str, Any]:
    """
    Test exact divisibility of diagram counts across candidate cyclic divisors
    using one-sided binomial tests vs analytical uniform null expectation (1/d),
    plus exact cross-section count/ratio matches.
    """
    div_tests = []
    for name, vals in count_series.items():
        clean = [int(v) for v in vals if v >= 2]
        if len(clean) < 2:
            continue
        n = len(clean)
        mu_c = float(np.mean(clean))
        sd_c = float(np.std(clean))
        # Capacity-matched smooth null (normal rounded to >=1) prevents page-packing peaks from faking /4 or /10 hits
        ks = np.arange(max(1, int(mu_c - 4 * max(1.0, sd_c))), int(mu_c + 4 * max(1.0, sd_c)) + 2)
        if sd_c >= 0.5:
            wts = stats.norm.pdf(ks, loc=mu_c, scale=sd_c)
        else:
            wts = stats.poisson.pmf(ks, mu=max(1.0, mu_c))
        wts_sum = float(np.sum(wts))
        probs_smooth = wts / wts_sum if wts_sum > 0 else np.ones_like(ks) / float(len(ks))
        for d in divisors:
            hits = sum(1 for v in clean if v % d == 0)
            p_null = 1.0 / float(d)
            bt = stats.binomtest(hits, n=n, p=p_null, alternative="greater")
            p_smooth_null = float(np.sum(probs_smooth[ks % d == 0]))
            p_smooth_null = float(min(0.9999, max(1e-6, p_smooth_null)))
            bt_smooth = stats.binomtest(hits, n=n, p=p_smooth_null, alternative="greater")
            div_tests.append(
                {
                    "series": name,
                    "divisor": int(d),
                    "n": int(n),
                    "exact_hits": int(hits),
                    "hit_rate": round(hits / n, 4),
                    "expected_rate": round(p_null, 4),
                    "expected_rate_capacity_null": round(p_smooth_null, 4),
                    "p_value": float(bt.pvalue),
                    "p_value_capacity_null": float(bt_smooth.pvalue),
                    "values_matching": sorted(set(v for v in clean if v % d == 0)),
                }
            )
    if div_tests:
        qvals = benjamini_hochberg([t["p_value"] for t in div_tests])
        qvals_cap = benjamini_hochberg([t["p_value_capacity_null"] for t in div_tests])
        for t, q, qc in zip(div_tests, qvals, qvals_cap):
            t["q_value"] = float(q)
            t["q_value_capacity_null"] = float(qc)
        div_tests.sort(key=lambda t: (t["q_value_capacity_null"], t["q_value"], t["p_value"]))

    # Cross-section ratio matches against small clean integer ratios
    target_ratios = [1, 2, 3, 4, 6, 7, 10, 12, 15, 24, 30]
    ratio_checks = []
    keys = list(section_totals.keys())
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            k1, k2 = keys[i], keys[j]
            v1, v2 = section_totals[k1], section_totals[k2]
            if v1 <= 0 or v2 <= 0:
                continue
            hi, lo = (v1, v2) if v1 >= v2 else (v2, v1)
            hi_k, lo_k = (k1, k2) if v1 >= v2 else (k2, k1)
            r = hi / float(lo)
            best_t = min(target_ratios, key=lambda t: abs(r - t) / float(t))
            rel_err = abs(r - best_t) / float(best_t)
            ratio_checks.append(
                {
                    "pair": f"{hi_k} / {lo_k}",
                    "num": int(hi),
                    "den": int(lo),
                    "ratio": round(r, 4),
                    "nearest_integer": int(best_t),
                    "relative_error": round(rel_err, 4),
                }
            )
    ratio_checks.sort(key=lambda x: x["relative_error"])

    return {
        "divisors_tested": list(divisors),
        "significant_divisibility_hits": [t for t in div_tests if t["q_value"] < 0.05][:25],
        "top_divisibility_tests": div_tests[:30],
        "section_totals": {k: int(v) for k, v in section_totals.items()},
        "cross_section_ratios": ratio_checks[:20],
    }


def run_pillar1(
    manifest: Dict[str, Any],
    codicology: Optional[Dict[str, Any]] = None,
    n_workers: Optional[int] = None,
) -> Dict[str, Any]:
    """Execute Pillar 1 across radial wheels, foldouts, jar grids, and starred pages."""
    scans_map = {s["scan_id"]: s for s in manifest["scans"] if s.get("is_content")}
    n_workers = n_workers or max(1, min(8, (os.cpu_count() or 4) - 1))

    # Build scan cohorts strictly from visually verified structural classes + manifest/codicology
    def _range_ids(lo: int, hi: int) -> List[str]:
        return [
            sid for sid in sorted(scans_map.keys()) if lo <= scan_num(sid) <= hi
        ]

    wheel_ids = {sid for sid in DEFAULT_RADIAL_SCANS if sid in scans_map}
    foldout_ids = set(_range_ids(*DEFAULT_FOLDOUT_RANGE))
    catalog_ids = {sid for sid in DEFAULT_MULTI_CATALOG_SCANS if sid in scans_map}
    starred_ids = set(_range_ids(*DEFAULT_STARRED_RANGE))

    # Augment from codicology genre labels only if consistent with pixel type (don't pull botanical pages into wheels)
    if codicology and isinstance(codicology.get("pages"), list):
        for p in codicology["pages"]:
            sid = p.get("scan_id")
            if sid not in scans_map:
                continue
            genre = p.get("genre") or p.get("layout_class") or ""
            if genre == "radial_wheel" and scan_num(sid) not in (116, 117, 118, 119, 120, 121, 136, 137, 138):
                wheel_ids.add(sid)
            elif genre == "dense_text_starred" and scan_num(sid) >= 184:
                starred_ids.add(sid)
    for sid, rec in scans_map.items():
        if rec.get("is_foldout") and DEFAULT_FOLDOUT_RANGE[0] <= scan_num(sid) <= DEFAULT_FOLDOUT_RANGE[1]:
            foldout_ids.add(sid)

    wheel_args = [(sid, scans_map[sid]["image_path"]) for sid in sorted(wheel_ids)]
    foldout_args = [(sid, scans_map[sid]["image_path"]) for sid in sorted(foldout_ids)]
    catalog_args = [(sid, scans_map[sid]["image_path"]) for sid in sorted(catalog_ids)]
    starred_args = [(sid, scans_map[sid]["image_path"]) for sid in sorted(starred_ids)]

    with mp.Pool(processes=n_workers) as pool:
        wheel_results = pool.map(_analyze_wheel_scan, wheel_args)
        foldout_results = pool.map(_analyze_catalog_scan, foldout_args)
        catalog_results = pool.map(_analyze_catalog_scan, catalog_args)
        starred_results = pool.map(_analyze_starred_scan, starred_args)

    # Filter wheel results to those with genuine circular structure or keep all for audit
    wheel_ring_counts = [r["ring_count"] for r in wheel_results if r["ring_count"] > 0]
    wheel_spoke_counts = [r["spoke_count"] for r in wheel_results if r["spoke_count"] > 0]
    wheel_star_counts = [r.get("total_stars_on_scan", r["star_count"]) for r in wheel_results if r.get("total_stars_on_scan", r["star_count"]) > 0]
    wheel_fig_counts = [r.get("total_figures_on_scan", r["figure_or_motif_count"]) for r in wheel_results if r.get("total_figures_on_scan", r["figure_or_motif_count"]) > 0]

    multi_catalog = [r for r in catalog_results if r["page_type"] == "multi_specimen_grid"]
    single_catalog = [r for r in catalog_results if r["page_type"] == "single_specimen"]
    vessel_counts = [r["object_count"] for r in multi_catalog]
    tier_counts = [r["tier_count"] for r in multi_catalog]

    margin_star_counts = [r["margin_star_count"] for r in starred_results]
    para_gap_counts = [r["line_gap_paragraph_count"] for r in starred_results]

    star_classes_total = Counter()
    for r in starred_results:
        star_classes_total.update(r["star_class_counts"])

    # Correlation between detected margin stars and line-gap paragraphs
    if len(starred_results) >= 3 and np.std(margin_star_counts) > 0 and np.std(para_gap_counts) > 0:
        rho_sp, p_sp = stats.spearmanr(margin_star_counts, para_gap_counts)
    else:
        rho_sp, p_sp = 0.0, 1.0

    count_series = {
        "wheel_rings": wheel_ring_counts,
        "wheel_spokes": wheel_spoke_counts,
        "wheel_stars": wheel_star_counts,
        "wheel_figures": wheel_fig_counts,
        "catalog_vessels": vessel_counts,
        "catalog_tiers": tier_counts,
        "margin_stars_per_page": margin_star_counts,
        "line_gap_paras_per_page": para_gap_counts,
    }
    section_totals = {
        "total_wheel_stars": int(sum(wheel_star_counts)),
        "total_wheel_figures": int(sum(wheel_fig_counts)),
        "total_wheel_spokes": int(sum(wheel_spoke_counts)),
        "total_catalog_vessels": int(sum(vessel_counts)),
        "total_catalog_tiers": int(sum(tier_counts)),
        "total_margin_stars": int(sum(margin_star_counts)),
        "total_line_gap_paras": int(sum(para_gap_counts)),
        "total_multi_catalog_pages": int(len(multi_catalog)),
        "total_wheel_pages": int(len(wheel_results)),
        "total_starred_pages": int(len(starred_results)),
    }
    cyclic = analyze_cyclic_arithmetic(count_series, section_totals)

    return {
        "radial_wheels": wheel_results,
        "multi_panel_foldouts": foldout_results,
        "vessel_organ_catalog": catalog_results,
        "starred_catalog": starred_results,
        "summary": {
            "wheel_pages_analyzed": len(wheel_results),
            "foldout_pages_analyzed": len(foldout_results),
            "catalog_pages_analyzed": len(catalog_results),
            "multi_specimen_catalog_pages": [r["scan_id"] for r in multi_catalog],
            "single_specimen_catalog_pages": [r["scan_id"] for r in single_catalog],
            "starred_pages_analyzed": len(starred_results),
            "wheel_ring_count_dist": dict(sorted(Counter(wheel_ring_counts).items())),
            "wheel_spoke_count_dist": dict(sorted(Counter(wheel_spoke_counts).items())),
            "catalog_vessel_counts": {r["scan_id"]: r["object_count"] for r in multi_catalog},
            "catalog_tier_counts": {r["scan_id"]: r["tier_count"] for r in multi_catalog},
            "margin_star_class_totals": dict(star_classes_total),
            "margin_star_vs_line_gap_spearman_rho": round(float(rho_sp), 4),
            "margin_star_vs_line_gap_p": float(p_sp),
            "section_totals": section_totals,
        },
        "cyclic_arithmetic": cyclic,
    }


# ---------------------------------------------------------------------------
# Pillar 2: Miniature-Organ Micro-Labels <-> Full-Page Botanical Specimens
# ---------------------------------------------------------------------------

def _extract_single_full_botanical(args: Tuple[str, str]) -> Dict[str, Any]:
    """Extract morphological feature vector for one full-page botanical specimen."""
    sid, path = args
    rgb, scale = load_rgb_image(Path(path), max_dim=700)
    layers = segment_layers(rgb)
    # Build foreground mask excluding thin text rows where paint is absent
    fg = layers["paint"]
    if np.count_nonzero(fg) < 250:
        # Fallback to larger ink+paint connected components
        fg = morphology.remove_small_objects(layers["fg"], max_size=120)
    else:
        fg = ndimage.binary_closing(fg, iterations=2)
        fg = morphology.remove_small_objects(fg, max_size=60)
        # Include ink outlines directly adjacent to painted plant organs
        near_paint = ndimage.binary_dilation(fg, iterations=4)
        fg = fg | (layers["ink"] & near_paint)
    vec = extract_morphology_features(rgb, mask=fg)
    if vec is None:
        return {"scan_id": sid, "image_path": path, "valid": False}
    ys, xs = np.nonzero(fg)
    inv = 1.0 / scale
    bbox = [
        int(xs.min() * inv),
        int(ys.min() * inv),
        int((xs.max() - xs.min() + 1) * inv),
        int((ys.max() - ys.min() + 1) * inv),
    ]
    return {
        "scan_id": sid,
        "image_path": path,
        "valid": True,
        "bbox": bbox,
        "features": vec.tolist(),
    }


def _bbox_edge_distance(b1: Sequence[float], b2: Sequence[float]) -> float:
    """Euclidean distance between two axis-aligned [x, y, w, h] boxes (0 if overlapping)."""
    x1, y1, w1, h1 = b1
    x2, y2, w2, h2 = b2
    dx = max(0.0, max(x1 - (x2 + w2), x2 - (x1 + w1)))
    dy = max(0.0, max(y1 - (y2 + h2), y2 - (y1 + h1)))
    return float(math.hypot(dx, dy))


def run_pillar2_statistics(
    mini_items: List[Dict[str, Any]],
    full_pages: List[Dict[str, Any]],
    other_tokens: List[Tuple[str, ...]],
    n_perm: int = 5000,
    seed: int = 101,
) -> Dict[str, Any]:
    """
    Core permutation test engine for Pillar 2 (callable standalone by unit tests
    for Monte Carlo Type-I error calibration and positive-control power checks).

    mini_items: list of dicts with keys:
      - 'scan_id', 'token_str', 'radicals' (tuple), 'features' (len-18 array), 'bbox', 'obj_bbox'
    full_pages: list of dicts with keys:
      - 'scan_id', 'features' (len-18 array), 'tokens' (list of {'radicals': tuple, 'is_header': bool})
    other_tokens: list of radical tuples from non-botanical pages (comparison baseline)
    """
    rng = np.random.default_rng(seed)

    if not mini_items or not full_pages:
        return {"valid": False, "reason": "insufficient_items", "tests": []}

    mini_feats = np.vstack([np.asarray(m["features"], dtype=np.float64) for m in mini_items])
    full_feats = np.vstack([np.asarray(f["features"], dtype=np.float64) for f in full_pages])
    pooled = np.vstack([mini_feats, full_feats])
    mu = pooled.mean(axis=0)
    sd = pooled.std(axis=0)
    sd[sd < 1e-9] = 1.0
    mini_z = (mini_feats - mu) / sd
    full_z = (full_feats - mu) / sd

    def _cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        an = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
        bn = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-12)
        return an @ bn.T

    sim_total = _cosine_matrix(mini_z, full_z)
    sim_color = _cosine_matrix(mini_z[:, COLOR_INDICES], full_z[:, COLOR_INDICES])
    sim_shape = _cosine_matrix(mini_z[:, SHAPE_INDICES], full_z[:, SHAPE_INDICES])

    # Precompute exact and ed<=1 link lists between miniature items and full pages
    mini_rads = [tuple(m["radicals"]) for m in mini_items]
    mini_set_exact = set(mini_rads)
    mini_lens = Counter(len(r) for r in mini_rads)

    full_token_sets = [set(tuple(t["radicals"]) for t in fp["tokens"]) for fp in full_pages]
    full_header_sets = [
        set(tuple(t["radicals"]) for t in fp["tokens"] if t.get("is_header"))
        for fp in full_pages
    ]

    # Exact links: (mini_idx, full_idx, is_header)
    exact_pairs: List[Tuple[int, int, bool]] = []
    for mi, mr in enumerate(mini_rads):
        for fi, fset in enumerate(full_token_sets):
            if mr in fset:
                exact_pairs.append((mi, fi, mr in full_header_sets[fi]))

    # Near (ed <= 1) links, restricted to tokens with >= 2 radicals so 1-radical tokens don't saturate
    # Precompute unique full-page radical tuples per page to keep ed<=1 fast
    ed1_pairs: List[Tuple[int, int]] = []
    ed1_cache: Dict[Tuple[str, ...], List[int]] = {}
    all_full_rads_ge2 = sorted({r for s in full_token_sets for r in s if len(r) >= 2})
    full_rad_to_pages: Dict[Tuple[str, ...], List[int]] = defaultdict(list)
    for fi, s in enumerate(full_token_sets):
        for r in s:
            if len(r) >= 2:
                full_rad_to_pages[r].append(fi)

    for mi, mr in enumerate(mini_rads):
        if len(mr) < 2:
            continue
        if mr not in ed1_cache:
            matched_pages: set[int] = set()
            lm = len(mr)
            for fr in all_full_rads_ge2:
                if abs(len(fr) - lm) > 1:
                    continue
                if seq_levenshtein(mr, fr) <= 1:
                    matched_pages.update(full_rad_to_pages[fr])
            ed1_cache[mr] = sorted(matched_pages)
        for fi in ed1_cache[mr]:
            ed1_pairs.append((mi, fi))

    # --- Test 2a: Exact recurrence enrichment on botanical pages vs length-matched other pool ---
    # Test statistic: fraction of mini tokens appearing on >=1 botanical page
    # Null: draw matched-length token sets from combined (botanical + other) pool, 5,000 perms
    bot_all_tokens = [tuple(t["radicals"]) for fp in full_pages for t in fp["tokens"]]
    n_bot_tok = len(bot_all_tokens)
    pool_tokens = bot_all_tokens + [tuple(r) for r in other_tokens]
    n_pool = len(pool_tokens)

    # Length-stratified occurrence test: compare bot vs other occurrence rate per mini token
    bot_tok_set = set(bot_all_tokens)
    obs_exact_hits = sum(1 for r in mini_set_exact if r in bot_tok_set)
    obs_exact_rate = obs_exact_hits / float(max(1, len(mini_set_exact)))

    # Fast exact permutation null using distinct tokens & counts across bot vs pool
    # Under H0 (exchangeability of token occurrences between botanical and other pages),
    # each miniature token r has total occurrences c_r in pool; sample n_bot_tok occurrences without replacement
    pool_counts = Counter(pool_tokens)
    bot_counts = Counter(bot_all_tokens)
    mini_list_exact = sorted(mini_set_exact)
    mini_pool_c = np.array([pool_counts.get(r, 0) for r in mini_list_exact], dtype=np.int64)
    # Only include mini tokens that appear at least once in pool for exact hypergeometric null,
    # while reporting total rate across all mini tokens too.
    obs_mini_in_pool = int(np.count_nonzero(mini_pool_c > 0))
    if n_pool > n_bot_tok and obs_mini_in_pool > 0:
        # Vectorized Monte Carlo draw: for each token with count c, P(hit in n_bot draws) is hypergeom
        # Wait: exact hypergeometric sampling across tokens is independent marginals approx,
        # OR permute botanical vs non-botanical labels on occurrences of mini tokens!
        occ_is_mini = []
        occ_count_bot = 0
        # Even cleaner & exact: label permutation of pool tokens restricted to length-matched sets
        len_buckets_bot: Dict[int, int] = Counter(len(r) for r in bot_all_tokens)
        len_buckets_pool: Dict[int, List[Tuple[str, ...]]] = defaultdict(list)
        for r in pool_tokens:
            len_buckets_pool[len(r)].append(r)

        # Build index map for fast integer sampling per length bucket
        mini_idx_by_len: Dict[int, Dict[Tuple[str, ...], int]] = defaultdict(dict)
        for idx, r in enumerate(mini_list_exact):
            if mini_pool_c[idx] > 0:
                mini_idx_by_len[len(r)][r] = idx

        bucket_data = []
        for l_val, k_draw in len_buckets_bot.items():
            if l_val not in mini_idx_by_len:
                continue
            mapping = mini_idx_by_len[l_val]
            # Vector of token ids (-1 if not in mini_set, else index into mini_list_exact)
            arr = np.array([mapping.get(r, -1) for r in len_buckets_pool[l_val]], dtype=np.int32)
            # Only need exact probability if at least one mini token occurs in bucket
            if np.any(arr >= 0) and k_draw > 0 and len(arr) >= k_draw:
                bucket_data.append((arr, k_draw, len(arr)))

        ge_2a = 0
        null_2a = np.zeros(n_perm, dtype=np.float64)
        # Fast exact simulation: for each bucket, hypergeometric counts for mini tokens inside bucket
        # (independent draws per mini token via multivariate hypergeometric using sequential hypergeom)
        bucket_mhg = []
        for l_val, k_draw in len_buckets_bot.items():
            if l_val not in mini_idx_by_len:
                continue
            mapping = mini_idx_by_len[l_val]
            c_tot = len(len_buckets_pool[l_val])
            counts_vec = [pool_counts[r] for r in mapping.keys()]
            if counts_vec and k_draw > 0 and c_tot >= k_draw:
                bucket_mhg.append((counts_vec, c_tot - sum(counts_vec), k_draw))

        for t in range(n_perm):
            hits = 0
            for counts_vec, c_other, k_draw in bucket_mhg:
                rem_k = k_draw
                rem_n = sum(counts_vec) + c_other
                for c_r in counts_vec:
                    if rem_k <= 0 or rem_n <= 0:
                        break
                    drawn = rng.hypergeometric(c_r, rem_n - c_r, rem_k)
                    if drawn > 0:
                        hits += 1
                    rem_k -= int(drawn)
                    rem_n -= c_r
            null_2a[t] = hits / float(max(1, len(mini_set_exact)))
            if hits >= obs_exact_hits:
                ge_2a += 1
        p_2a = float((ge_2a + 1) / (n_perm + 1))
        null_mean_2a = float(null_2a.mean())
    else:
        p_2a = 1.0
        null_mean_2a = obs_exact_rate

    # --- Test 2b: Near-match (ed<=1, len>=2) recurrence enrichment ---
    mini_ge2 = sorted({r for r in mini_set_exact if len(r) >= 2})
    if mini_ge2 and n_pool > n_bot_tok:
        all_pool_ge2_uniq = sorted({r for r in pool_tokens if len(r) >= 2})
        # Map each pool token type to whether it is within ed<=1 of each mini token
        pool_type_counts = Counter(r for r in pool_tokens if len(r) >= 2)
        bot_type_set = set(r for r in bot_all_tokens if len(r) >= 2)
        nbr_map: Dict[Tuple[str, ...], List[Tuple[str, ...]]] = {}
        for mr in mini_ge2:
            lm = len(mr)
            nbr_map[mr] = [
                pr for pr in all_pool_ge2_uniq
                if abs(len(pr) - lm) <= 1 and seq_levenshtein(mr, pr) <= 1
            ]
        obs_ed1_hits = sum(
            1 for mr in mini_ge2 if any(pr in bot_type_set for pr in nbr_map[mr])
        )
        obs_ed1_rate = obs_ed1_hits / float(len(mini_ge2))

        # Vectorize multivariate hypergeometric per active neighborhood? Since neighborhoods overlap,
        # directly track boolean mask of drawn pool token types via Bernoulli-free exact pool index permutation
        active_types = sorted({pr for mr in mini_ge2 for pr in nbr_map[mr]})
        if active_types:
            # Map each active type to count in pool and which mini indices it covers
            type_to_idx = {pr: i for i, pr in enumerate(active_types)}
            n_act = len(active_types)
            active_counts = np.array([pool_type_counts[pr] for pr in active_types], dtype=np.int64)
            other_count = int(sum(pool_type_counts.values()) - active_counts.sum())
            n_bot_ge2 = int(sum(1 for r in bot_all_tokens if len(r) >= 2))
            cover = np.zeros((len(mini_ge2), n_act), dtype=np.bool_)
            for mi_i, mr in enumerate(mini_ge2):
                for pr in nbr_map[mr]:
                    cover[mi_i, type_to_idx[pr]] = True

            # Sequential hypergeometric over active types for exact joint null!
            ge_2b = 0
            null_sum_2b = 0.0
            total_ge2 = int(active_counts.sum()) + other_count
            for _ in range(n_perm):
                rem_k = n_bot_ge2
                rem_n = total_ge2
                present = np.zeros(n_act, dtype=np.bool_)
                for ai in range(n_act):
                    if rem_k <= 0:
                        break
                    ca = int(active_counts[ai])
                    d = int(rng.hypergeometric(ca, rem_n - ca, rem_k))
                    if d > 0:
                        present[ai] = True
                    rem_k -= d
                    rem_n -= ca
                hits = int(np.count_nonzero(cover[:, present].any(axis=1)))
                null_sum_2b += hits / float(len(mini_ge2))
                if hits >= obs_ed1_hits:
                    ge_2b += 1
            p_2b = float((ge_2b + 1) / (n_perm + 1))
            null_mean_2b = float(null_sum_2b / n_perm)
        else:
            p_2b = 1.0
            null_mean_2b = 0.0
    else:
        obs_ed1_hits = 0
        obs_ed1_rate = 0.0
        null_mean_2b = 0.0
        p_2b = 1.0

    # --- Test 2c: Header-slot enrichment among exact matches on botanical pages ---
    if exact_pairs:
        obs_header_hits = sum(1 for (_, _, ih) in exact_pairs if ih)
        obs_header_rate = obs_header_hits / float(len(exact_pairs))
        # Exact permutation null: within each full page, shuffle which tokens hold header slots
        page_stats = []
        for fp in full_pages:
            toks = fp["tokens"]
            n_t = len(toks)
            n_h = sum(1 for t in toks if t.get("is_header"))
            page_stats.append((n_t, n_h))
        # Unique (mini_idx, full_idx) occurrences with multiplicity
        pair_by_page: Dict[int, List[Tuple[str, ...]]] = defaultdict(list)
        for mi, fi, _ in exact_pairs:
            pair_by_page[fi].append(mini_rads[mi])
        ge_2c = 0
        null_sum_2c = 0.0
        for _ in range(n_perm):
            h_hits = 0
            for fi, mr_list in pair_by_page.items():
                n_t, n_h = page_stats[fi]
                if n_h == 0 or n_t == 0:
                    continue
                if n_h >= n_t:
                    h_hits += len(mr_list)
                    continue
                # Probability each distinct matched token is in header: sample n_h distinct indices
                toks_fi = full_pages[fi]["tokens"]
                rad_positions = defaultdict(list)
                for idx_t, t in enumerate(toks_fi):
                    rad_positions[tuple(t["radicals"])].append(idx_t)
                hdr_idx = set(rng.choice(n_t, size=n_h, replace=False).tolist())
                for mr in mr_list:
                    if any(pos in hdr_idx for pos in rad_positions[mr]):
                        h_hits += 1
            null_sum_2c += h_hits / float(len(exact_pairs))
            if h_hits >= obs_header_hits:
                ge_2c += 1
        p_2c = float((ge_2c + 1) / (n_perm + 1))
        null_mean_2c = float(null_sum_2c / n_perm)
    else:
        obs_header_hits = 0
        obs_header_rate = 0.0
        null_mean_2c = 0.0
        p_2c = 1.0

    # --- Tests 2d & 2e: Morphology similarity of token-linked pairs vs permuted specimens ---
    def _perm_sim_test(
        pairs_mf: List[Tuple[int, int]], sim_mat: np.ndarray, test_rng: np.random.Generator
    ) -> Dict[str, Any]:
        if not pairs_mf:
            return {
                "n_pairs": 0,
                "obs_mean_sim": 0.0,
                "null_mean_sim": 0.0,
                "null_std_sim": 0.0,
                "z_score": 0.0,
                "p_value": 1.0,
            }
        m_idx = np.array([p[0] for p in pairs_mf], dtype=np.int32)
        f_idx = np.array([p[1] for p in pairs_mf], dtype=np.int32)
        obs = float(sim_mat[m_idx, f_idx].mean())
        n_full = sim_mat.shape[1]
        null_vals = np.empty(n_perm, dtype=np.float64)
        for t in range(n_perm):
            perm_f = test_rng.permutation(n_full)
            null_vals[t] = float(sim_mat[m_idx, perm_f[f_idx]].mean())
        ge = int(np.count_nonzero(null_vals >= obs - 1e-12))
        ns = float(null_vals.std())
        return {
            "n_pairs": int(len(pairs_mf)),
            "obs_mean_sim": round(obs, 5),
            "null_mean_sim": round(float(null_vals.mean()), 5),
            "null_std_sim": round(ns, 5),
            "z_score": round(float((obs - null_vals.mean()) / ns) if ns > 1e-9 else 0.0, 4),
            "p_value": float((ge + 1) / (n_perm + 1)),
        }

    exact_mf = [(m, f) for (m, f, _) in exact_pairs]
    sim_exact_total = _perm_sim_test(exact_mf, sim_total, rng)
    sim_exact_color = _perm_sim_test(exact_mf, sim_color, rng)
    sim_exact_shape = _perm_sim_test(exact_mf, sim_shape, rng)

    sim_ed1_total = _perm_sim_test(ed1_pairs, sim_total, rng)
    sim_ed1_color = _perm_sim_test(ed1_pairs, sim_color, rng)
    sim_ed1_shape = _perm_sim_test(ed1_pairs, sim_shape, rng)

    tests = [
        {
            "test_id": "P2a_exact_recurrence_botanical",
            "obs_value": round(obs_exact_rate, 5),
            "null_mean": round(null_mean_2a, 5),
            "hits": int(obs_exact_hits),
            "denominator": int(len(mini_set_exact)),
            "p_value": p_2a,
        },
        {
            "test_id": "P2b_ed1_recurrence_botanical",
            "obs_value": round(obs_ed1_rate, 5),
            "null_mean": round(null_mean_2b, 5),
            "hits": int(obs_ed1_hits),
            "denominator": int(len(mini_ge2)),
            "p_value": p_2b,
        },
        {
            "test_id": "P2c_header_slot_enrichment",
            "obs_value": round(obs_header_rate, 5),
            "null_mean": round(null_mean_2c, 5),
            "hits": int(obs_header_hits),
            "denominator": int(len(exact_pairs)),
            "p_value": p_2c,
        },
        {
            "test_id": "P2d_morph_sim_exact_total",
            "obs_value": sim_exact_total["obs_mean_sim"],
            "null_mean": sim_exact_total["null_mean_sim"],
            "z_score": sim_exact_total["z_score"],
            "n_pairs": sim_exact_total["n_pairs"],
            "p_value": sim_exact_total["p_value"],
        },
        {
            "test_id": "P2d_morph_sim_exact_color",
            "obs_value": sim_exact_color["obs_mean_sim"],
            "null_mean": sim_exact_color["null_mean_sim"],
            "z_score": sim_exact_color["z_score"],
            "n_pairs": sim_exact_color["n_pairs"],
            "p_value": sim_exact_color["p_value"],
        },
        {
            "test_id": "P2d_morph_sim_exact_shape",
            "obs_value": sim_exact_shape["obs_mean_sim"],
            "null_mean": sim_exact_shape["null_mean_sim"],
            "z_score": sim_exact_shape["z_score"],
            "n_pairs": sim_exact_shape["n_pairs"],
            "p_value": sim_exact_shape["p_value"],
        },
        {
            "test_id": "P2e_morph_sim_ed1_total",
            "obs_value": sim_ed1_total["obs_mean_sim"],
            "null_mean": sim_ed1_total["null_mean_sim"],
            "z_score": sim_ed1_total["z_score"],
            "n_pairs": sim_ed1_total["n_pairs"],
            "p_value": sim_ed1_total["p_value"],
        },
        {
            "test_id": "P2e_morph_sim_ed1_color",
            "obs_value": sim_ed1_color["obs_mean_sim"],
            "null_mean": sim_ed1_color["null_mean_sim"],
            "z_score": sim_ed1_color["z_score"],
            "n_pairs": sim_ed1_color["n_pairs"],
            "p_value": sim_ed1_color["p_value"],
        },
        {
            "test_id": "P2e_morph_sim_ed1_shape",
            "obs_value": sim_ed1_shape["obs_mean_sim"],
            "null_mean": sim_ed1_shape["null_mean_sim"],
            "z_score": sim_ed1_shape["z_score"],
            "n_pairs": sim_ed1_shape["n_pairs"],
            "p_value": sim_ed1_shape["p_value"],
        },
    ]
    qvals = benjamini_hochberg([t["p_value"] for t in tests])
    for t, q in zip(tests, qvals):
        t["q_value"] = float(q)

    # Top matched pairs for side-by-side visual plates (rank by total cosine sim)
    ranked_exact = sorted(
        [
            {
                "mini_scan": mini_items[m]["scan_id"],
                "mini_token": mini_items[m]["token_str"],
                "mini_bbox": mini_items[m]["bbox"],
                "mini_obj_bbox": mini_items[m]["obj_bbox"],
                "full_scan": full_pages[f]["scan_id"],
                "is_header": bool(ih),
                "match_type": "exact",
                "sim_total": round(float(sim_total[m, f]), 4),
                "sim_color": round(float(sim_color[m, f]), 4),
                "sim_shape": round(float(sim_shape[m, f]), 4),
            }
            for (m, f, ih) in exact_pairs
        ],
        key=lambda d: d["sim_total"],
        reverse=True,
    )
    ranked_ed1 = sorted(
        [
            {
                "mini_scan": mini_items[m]["scan_id"],
                "mini_token": mini_items[m]["token_str"],
                "mini_bbox": mini_items[m]["bbox"],
                "mini_obj_bbox": mini_items[m]["obj_bbox"],
                "full_scan": full_pages[f]["scan_id"],
                "match_type": "ed<=1",
                "sim_total": round(float(sim_total[m, f]), 4),
                "sim_color": round(float(sim_color[m, f]), 4),
                "sim_shape": round(float(sim_shape[m, f]), 4),
            }
            for (m, f) in ed1_pairs
        ],
        key=lambda d: d["sim_total"],
        reverse=True,
    )

    return {
        "valid": True,
        "n_perm": int(n_perm),
        "n_mini_pairs": int(len(mini_items)),
        "n_unique_mini_tokens": int(len(mini_set_exact)),
        "n_full_botanical_pages": int(len(full_pages)),
        "n_exact_links": int(len(exact_pairs)),
        "n_ed1_links": int(len(ed1_pairs)),
        "tests": tests,
        "top_exact_pairs": ranked_exact[:20],
        "top_ed1_pairs": ranked_ed1[:20],
    }


def _cluster_quartiles_or_bins(matrix: np.ndarray, k: int = 4) -> List[int]:
    """Deterministic unsupervised k-means-like clustering (numpy only) via PCA/SVD + Lloyd."""
    n = matrix.shape[0]
    if n < k:
        return [0] * n
    z = matrix - matrix.mean(axis=0)
    sd = z.std(axis=0)
    sd[sd < 1e-9] = 1.0
    z = z / sd
    _, _, vt = np.linalg.svd(z, full_matrices=False)
    proj = z @ vt[: min(3, vt.shape[0])].T
    # Initialize centroids evenly along PC1
    order = np.argsort(proj[:, 0])
    idxs = [int(order[int(round(i * (n - 1) / (k - 1)))]) for i in range(k)]
    centers = proj[idxs].copy()
    labels = np.zeros(n, dtype=np.int32)
    for _ in range(25):
        dists = np.linalg.norm(proj[:, None, :] - centers[None, :, :], axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for ci in range(k):
            mask = labels == ci
            if np.any(mask):
                centers[ci] = proj[mask].mean(axis=0)
    return [int(x) for x in labels]


def _is_valid_word_token(
    tok: Dict[str, Any], min_w: int = 18, min_h: int = 12, min_rads: int = 2
) -> bool:
    """Filter out tiny dust specks and single-radical fragments from cross-modal matching."""
    b = tok.get("bbox")
    if not b or len(b) < 4:
        return False
    if b[2] < min_w or b[3] < min_h:
        return False
    return len(parse_radicals(tok)) >= min_rads


def run_pillar2(
    manifest: Dict[str, Any],
    tokens_data: Dict[str, Any],
    pillar1: Dict[str, Any],
    n_perm: int = 5000,
    n_workers: Optional[int] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Run Pillar 2 full pipeline + extract cross-modal pigment/shape MI metrics."""
    scans_map = {s["scan_id"]: s for s in manifest["scans"] if s.get("is_content")}
    tokens_by_scan = tokens_data.get("tokens_by_scan", {})
    n_workers = n_workers or max(1, min(8, (os.cpu_count() or 4) - 1))

    # Multi-specimen catalog pages from Pillar 1
    multi_pages = [
        r for r in pillar1.get("vessel_organ_catalog", []) if r.get("page_type") == "multi_specimen_grid"
    ]
    single_cat_ids = {
        r["scan_id"] for r in pillar1.get("vessel_organ_catalog", []) if r.get("page_type") == "single_specimen"
    }

    # Pair each genuine multi-radical micro_label token on multi-specimen catalog pages with its nearest object
    mini_items: List[Dict[str, Any]] = []
    raw_micro_count = 0
    for p_rec in multi_pages:
        sid = p_rec["scan_id"]
        objs = p_rec.get("objects", [])
        if objs:
            sw_img = scans_map[sid]["width"]
            sh_img = scans_map[sid]["height"]
            objs = [o for o in objs if o.get("area_orig", 0) <= 0.085 * float(max(1, sw_img * sh_img))]
        toks = tokens_by_scan.get(sid, [])
        all_micro = [t for t in toks if t.get("context") == "micro_label"]
        raw_micro_count += len(all_micro)
        micro_toks = [t for t in all_micro if _is_valid_word_token(t, min_w=26, min_h=14, min_rads=2)]
        if not objs or not micro_toks:
            continue
        rgb, _ = load_rgb_image(Path(scans_map[sid]["image_path"]), max_dim=None)
        layers_cat = segment_layers(rgb)
        h, w = rgb.shape[:2]
        max_dist = 0.22 * max(h, w)
        for t in micro_toks:
            tb = t.get("bbox")
            rads = parse_radicals(t)
            if not tb or not rads:
                continue
            # Reject false micro_label tokens sitting directly inside solid painted leaf/root washes
            tx0, ty0 = max(0, int(tb[0])), max(0, int(tb[1]))
            tx1, ty1 = min(w, int(tb[0] + tb[2])), min(h, int(tb[1] + tb[3]))
            if tx1 > tx0 and ty1 > ty0:
                if float(layers_cat["paint"][ty0:ty1, tx0:tx1].mean()) > 0.22:
                    continue
            best_obj = None
            best_d = 1e18
            for obj in objs:
                d = _bbox_edge_distance(tb, obj["bbox"])
                if d < best_d:
                    best_d = d
                    best_obj = obj
            if best_obj is None or best_d > max_dist:
                continue
            ox, oy, ow, oh = [int(v) for v in best_obj["bbox"]]
            ox0, oy0 = max(0, ox), max(0, oy)
            ox1, oy1 = min(w, ox + ow), min(h, oy + oh)
            crop = rgb[oy0:oy1, ox0:ox1]
            vec = extract_morphology_features(crop)
            if vec is None:
                continue
            mini_items.append(
                {
                    "scan_id": sid,
                    "token_id": t.get("token_id", ""),
                    "token_str": "-".join(rads),
                    "radicals": list(rads),
                    "bbox": [int(v) for v in tb],
                    "obj_bbox": [ox0, oy0, ox1 - ox0, oy1 - oy0],
                    "pair_distance_px": round(float(best_d), 1),
                    "features": vec.tolist(),
                }
            )

    # Full-page botanical specimens: S004..S114 plus verified single-specimen plant pages (S118, S119, S121, S166..S175 excl S171)
    bot_ids = sorted(
        sid
        for sid in scans_map.keys()
        if (DEFAULT_BOTANICAL_RANGE[0] <= scan_num(sid) <= DEFAULT_BOTANICAL_RANGE[1])
        or (sid in DEFAULT_SINGLE_BOTANICAL_EXTRA)
        or (sid in single_cat_ids)
    )
    bot_args = [(sid, scans_map[sid]["image_path"]) for sid in bot_ids]
    with mp.Pool(processes=n_workers) as pool:
        bot_morph = pool.map(_extract_single_full_botanical, bot_args)

    full_pages: List[Dict[str, Any]] = []
    for bm in bot_morph:
        if not bm.get("valid"):
            continue
        sid = bm["scan_id"]
        toks = tokens_by_scan.get(sid, [])
        tok_recs = [
            {
                "token_id": t.get("token_id", ""),
                "radicals": list(parse_radicals(t)),
                "token_str": "-".join(parse_radicals(t)),
                "bbox": t.get("bbox"),
                "is_header": (
                    t.get("line_idx") == 0 or t.get("context") == "para_initial"
                ),
            }
            for t in toks
            if _is_valid_word_token(t, min_w=18, min_h=12, min_rads=2)
        ]
        if not tok_recs:
            continue
        full_pages.append(
            {
                "scan_id": sid,
                "image_path": bm["image_path"],
                "bbox": bm["bbox"],
                "features": bm["features"],
                "tokens": tok_recs,
            }
        )

    bot_id_set = {fp["scan_id"] for fp in full_pages}
    multi_id_set = {p["scan_id"] for p in multi_pages}
    other_tokens: List[Tuple[str, ...]] = []
    for sid, toks in tokens_by_scan.items():
        if sid in bot_id_set or sid in multi_id_set:
            continue
        for t in toks:
            if _is_valid_word_token(t, min_w=18, min_h=12, min_rads=2):
                other_tokens.append(parse_radicals(t))

    stats_res = run_pillar2_statistics(
        mini_items, full_pages, other_tokens, n_perm=n_perm, seed=101
    )
    stats_res["token_filter"] = {
        "mini_micro_label": "bbox w>=26, h>=14, len(radicals)>=2",
        "full_and_baseline": "bbox w>=18, h>=12, len(radicals)>=2",
        "raw_catalog_micro_label_count": int(raw_micro_count),
        "filtered_paired_micro_label_count": int(len(mini_items)),
    }
    stats_res["mini_pair_samples"] = [
        {k: v for k, v in m.items() if k != "features"} for m in mini_items[:60]
    ]
    stats_res["feature_names"] = MORPH_FEATURE_NAMES

    # Cross-modal MI metrics (pigment & shape clusters vs radicals)
    mi_metrics: Dict[str, Any] = {}
    if len(mini_items) >= 12:
        mf = np.vstack([np.asarray(m["features"]) for m in mini_items])
        pig_cl = _cluster_quartiles_or_bins(mf[:, COLOR_INDICES], k=4)
        shp_cl = _cluster_quartiles_or_bins(mf[:, SHAPE_INDICES], k=4)
        toks_m = [m["token_str"] for m in mini_items]
        pref_m = [m["radicals"][0] for m in mini_items]
        mi_metrics["mini_prefix_radical_vs_pigment_cluster"] = permutation_mi_test(
            pref_m, pig_cl, n_perm=n_perm, seed=201
        )
        mi_metrics["mini_prefix_radical_vs_shape_cluster"] = permutation_mi_test(
            pref_m, shp_cl, n_perm=n_perm, seed=202
        )
        mi_metrics["mini_token_vs_pigment_cluster"] = permutation_mi_test(
            toks_m, pig_cl, n_perm=n_perm, seed=203
        )
        mi_metrics["mini_token_vs_shape_cluster"] = permutation_mi_test(
            toks_m, shp_cl, n_perm=n_perm, seed=204
        )
    if len(full_pages) >= 12:
        ff = np.vstack([np.asarray(f["features"]) for f in full_pages])
        fpig = _cluster_quartiles_or_bins(ff[:, COLOR_INDICES], k=4)
        fshp = _cluster_quartiles_or_bins(ff[:, SHAPE_INDICES], k=4)
        hdr_pref = []
        hdr_pig = []
        hdr_shp = []
        for idx_f, fp in enumerate(full_pages):
            htoks = [t for t in fp["tokens"] if t["is_header"] and t["radicals"]]
            if htoks:
                hdr_pref.append(htoks[0]["radicals"][0])
                hdr_pig.append(fpig[idx_f])
                hdr_shp.append(fshp[idx_f])
        if len(hdr_pref) >= 12:
            mi_metrics["full_plant_header_radical_vs_pigment_cluster"] = permutation_mi_test(
                hdr_pref, hdr_pig, n_perm=n_perm, seed=205
            )
            mi_metrics["full_plant_header_radical_vs_shape_cluster"] = permutation_mi_test(
                hdr_pref, hdr_shp, n_perm=n_perm, seed=206
            )

    return stats_res, mi_metrics


# ---------------------------------------------------------------------------
# Pillar 3: Radial Wheel Micro-Labels <-> Star-Indexed Catalog Paragraphs
# ---------------------------------------------------------------------------

def run_pillar3_statistics(
    wheel_micro_tokens: List[Tuple[str, ...]],
    wheel_ring_tokens: List[Tuple[str, ...]],
    starred_paragraphs: List[Dict[str, Any]],
    other_tokens: List[Tuple[str, ...]],
    n_perm: int = 5000,
    seed: int = 303,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Core permutation test engine for Pillar 3 (callable standalone for unit tests
    & Monte Carlo Type-I error calibration).

    starred_paragraphs: list of dicts with keys:
      - 'scan_id', 'star_class' ('filled'|'hollow'|'tailed'), 'tokens' (list of {'radicals': tuple, 'is_para_initial': bool})
    """
    rng = np.random.default_rng(seed)

    star_all_tokens = [tuple(t["radicals"]) for p in starred_paragraphs for t in p["tokens"]]
    star_tok_set = set(star_all_tokens)
    pool_tokens = star_all_tokens + [tuple(r) for r in other_tokens]
    n_star_tok = len(star_all_tokens)
    n_pool = len(pool_tokens)

    def _recurrence_hypergeom(
        query_tokens: List[Tuple[str, ...]],
        use_ed1: bool = False,
        test_rng: Optional[np.random.Generator] = None,
    ) -> Dict[str, Any]:
        trng = test_rng or rng
        qset = sorted({tuple(r) for r in query_tokens if (len(r) >= 2 if use_ed1 else len(r) >= 1)})
        if not qset or n_star_tok == 0 or n_pool <= n_star_tok:
            return {"hits": 0, "denominator": len(qset), "obs_rate": 0.0, "null_mean": 0.0, "p_value": 1.0}

        if not use_ed1:
            pool_counts = Counter(pool_tokens)
            len_bot = Counter(len(r) for r in star_all_tokens)
            len_pool = Counter(len(r) for r in pool_tokens)
            q_by_len: Dict[int, List[int]] = defaultdict(list)
            for r in qset:
                c = pool_counts.get(r, 0)
                if c > 0:
                    q_by_len[len(r)].append(c)
            obs_hits = sum(1 for r in qset if r in star_tok_set)
            ge = 0
            le = 0
            null_sum = 0.0
            for _ in range(n_perm):
                hits = 0
                for l_val, c_list in q_by_len.items():
                    rem_k = len_bot.get(l_val, 0)
                    rem_n = len_pool.get(l_val, 0)
                    if rem_k <= 0 or rem_n < rem_k:
                        continue
                    for cr in c_list:
                        if rem_k <= 0 or rem_n <= 0:
                            break
                        d = int(trng.hypergeometric(cr, rem_n - cr, rem_k))
                        if d > 0:
                            hits += 1
                        rem_k -= d
                        rem_n -= cr
                null_sum += hits / float(len(qset))
                if hits >= obs_hits:
                    ge += 1
                if hits <= obs_hits:
                    le += 1
            return {
                "hits": int(obs_hits),
                "denominator": int(len(qset)),
                "obs_rate": round(obs_hits / float(len(qset)), 5),
                "null_mean": round(null_sum / n_perm, 5),
                "p_value": float((ge + 1) / (n_perm + 1)),
                "p_lower": float((le + 1) / (n_perm + 1)),
            }
        else:
            pool_ge2 = [r for r in pool_tokens if len(r) >= 2]
            star_ge2 = [r for r in star_all_tokens if len(r) >= 2]
            star_ge2_set = set(star_ge2)
            pool_types = sorted(set(pool_ge2))
            pool_counts = Counter(pool_ge2)
            nbr_map = {
                mr: [pr for pr in pool_types if abs(len(pr) - len(mr)) <= 1 and seq_levenshtein(mr, pr) <= 1]
                for mr in qset
            }
            obs_hits = sum(1 for mr in qset if any(pr in star_ge2_set for pr in nbr_map[mr]))
            active_types = sorted({pr for mr in qset for pr in nbr_map[mr]})
            if not active_types:
                return {"hits": 0, "denominator": len(qset), "obs_rate": 0.0, "null_mean": 0.0, "p_value": 1.0}
            t_idx = {pr: i for i, pr in enumerate(active_types)}
            a_counts = np.array([pool_counts[pr] for pr in active_types], dtype=np.int64)
            other_c = int(len(pool_ge2) - a_counts.sum())
            cover = np.zeros((len(qset), len(active_types)), dtype=bool)
            for qi, mr in enumerate(qset):
                for pr in nbr_map[mr]:
                    cover[qi, t_idx[pr]] = True
            ge = 0
            null_sum = 0.0
            total_n = int(a_counts.sum()) + other_c
            n_k = len(star_ge2)
            for _ in range(n_perm):
                rem_k, rem_n = n_k, total_n
                present = np.zeros(len(active_types), dtype=bool)
                for ai in range(len(active_types)):
                    if rem_k <= 0:
                        break
                    ca = int(a_counts[ai])
                    d = int(trng.hypergeometric(ca, rem_n - ca, rem_k))
                    if d > 0:
                        present[ai] = True
                    rem_k -= d
                    rem_n -= ca
                hits = int(np.count_nonzero(cover[:, present].any(axis=1)))
                null_sum += hits / float(len(qset))
                if hits >= obs_hits:
                    ge += 1
            return {
                "hits": int(obs_hits),
                "denominator": int(len(qset)),
                "obs_rate": round(obs_hits / float(len(qset)), 5),
                "null_mean": round(null_sum / n_perm, 5),
                "p_value": float((ge + 1) / (n_perm + 1)),
            }

    # Test 3a: wheel micro_label exact recurrence in starred paragraphs
    r3a = _recurrence_hypergeom(wheel_micro_tokens, use_ed1=False)
    # Test 3b: wheel micro_label ed<=1 recurrence in starred paragraphs
    r3b = _recurrence_hypergeom(wheel_micro_tokens, use_ed1=True)
    # Test 3c: wheel micro_label enrichment in paragraph-initial slots inside starred paragraphs
    wm_set = set(wheel_micro_tokens)
    star_para_inits = [
        tuple(t["radicals"])
        for p in starred_paragraphs
        for t in p["tokens"]
        if t.get("is_para_initial")
    ]
    all_star_occ = [
        (tuple(t["radicals"]), bool(t.get("is_para_initial")))
        for p in starred_paragraphs
        for t in p["tokens"]
    ]
    match_flags = np.array([1 if r in wm_set else 0 for r, _ in all_star_occ], dtype=np.int32)
    init_flags = np.array([1 if ih else 0 for _, ih in all_star_occ], dtype=np.int32)
    n_init = int(init_flags.sum())
    obs_3c = int(np.sum(match_flags & init_flags))
    if obs_3c > 0 or (n_init > 0 and int(match_flags.sum()) > 0):
        obs_3c_rate = obs_3c / float(max(1, int(match_flags.sum())))
        ge_3c = 0
        n_m = int(match_flags.sum())
        n_tot = len(match_flags)
        null_draws = rng.hypergeometric(n_init, n_tot - n_init, n_m, size=n_perm)
        ge_3c = int(np.count_nonzero(null_draws >= obs_3c))
        p_3c = float((ge_3c + 1) / (n_perm + 1))
        null_3c_mean = float(null_draws.mean() / max(1, n_m))
    else:
        obs_3c_rate, null_3c_mean, p_3c = 0.0, 0.0, 1.0

    # Test 3d: wheel ring_polar exact recurrence in starred paragraphs
    r3d = _recurrence_hypergeom(wheel_ring_tokens, use_ed1=False)

    # --- Star-class sub-class tests (filled vs hollow vs tailed) ---
    valid_paras = [p for p in starred_paragraphs if len(p["tokens"]) > 0]
    classes = [p["star_class"] for p in valid_paras]
    uniq_classes = sorted(set(classes))
    mi_metrics: Dict[str, Any] = {}

    # Test 3e: Star class vs paragraph token length (permutation ANOVA F-stat)
    lengths = np.array([len(p["tokens"]) for p in valid_paras], dtype=np.float64)
    len_by_cls = {
        c: [float(lengths[i]) for i, cl in enumerate(classes) if cl == c]
        for c in uniq_classes
    }
    if len(uniq_classes) >= 2 and all(len(v) >= 2 for v in len_by_cls.values()):
        def _f_stat(vals: np.ndarray, grp_idx: np.ndarray, k: int) -> float:
            gm = vals.mean()
            ssb = 0.0
            ssw = 0.0
            for gi in range(k):
                sub = vals[grp_idx == gi]
                if sub.size == 0:
                    continue
                m = sub.mean()
                ssb += sub.size * (m - gm) ** 2
                ssw += float(np.sum((sub - m) ** 2))
            dfb = max(1, k - 1)
            dfw = max(1, vals.size - k)
            return float((ssb / dfb) / max(1e-12, ssw / dfw))

        cmap = {c: i for i, c in enumerate(uniq_classes)}
        grp_i = np.array([cmap[c] for c in classes], dtype=np.int32)
        obs_f = _f_stat(lengths, grp_i, len(uniq_classes))
        ge_3e = 0
        null_f_sum = 0.0
        for _ in range(n_perm):
            gp = rng.permutation(grp_i)
            fp = _f_stat(lengths, gp, len(uniq_classes))
            null_f_sum += fp
            if fp >= obs_f - 1e-12:
                ge_3e += 1
        p_3e = float((ge_3e + 1) / (n_perm + 1))
        null_f_mean = float(null_f_sum / n_perm)
    else:
        obs_f, null_f_mean, p_3e = 0.0, 0.0, 1.0

    # Test 3f: Star class vs paragraph-initial radical (permutation JSD + MI)
    init_rads = []
    init_cls = []
    for p in valid_paras:
        r0 = p["tokens"][0]["radicals"]
        if r0:
            init_rads.append(str(r0[0]))
            init_cls.append(p["star_class"])
    if len(set(init_cls)) >= 2 and len(set(init_rads)) >= 2:
        c_list = sorted(set(init_cls))
        r_list = sorted(set(init_rads))
        cm = {c: i for i, c in enumerate(c_list)}
        rm = {r: i for i, r in enumerate(r_list)}
        ci_arr = np.array([cm[c] for c in init_cls], dtype=np.int32)
        ri_arr = np.array([rm[r] for r in init_rads], dtype=np.int32)
        kc, kr = len(c_list), len(r_list)
        obs_mat = np.bincount(ci_arr * kr + ri_arr, minlength=kc * kr).reshape(kc, kr)
        obs_jsd_init = mean_pairwise_jsd(obs_mat)
        ge_3f = 0
        null_jsd_sum = 0.0
        for _ in range(n_perm):
            cp = rng.permutation(ci_arr)
            mat_p = np.bincount(cp * kr + ri_arr, minlength=kc * kr).reshape(kc, kr)
            jsd_p = mean_pairwise_jsd(mat_p)
            null_jsd_sum += jsd_p
            if jsd_p >= obs_jsd_init - 1e-12:
                ge_3f += 1
        p_3f = float((ge_3f + 1) / (n_perm + 1))
        null_jsd_init = float(null_jsd_sum / n_perm)
        mi_metrics["star_class_vs_para_initial_radical"] = permutation_mi_test(
            init_cls, init_rads, n_perm=n_perm, seed=310
        )
    else:
        obs_jsd_init, null_jsd_init, p_3f = 0.0, 0.0, 1.0

    # Test 3g: Star class vs body radical profile (paragraph-level label permutation JSD)
    if len(uniq_classes) >= 2:
        all_rads_vocab = sorted({str(r) for p in valid_paras for t in p["tokens"] for r in t["radicals"]})
        if len(all_rads_vocab) >= 2:
            rmap = {r: i for i, r in enumerate(all_rads_vocab)}
            vr = len(all_rads_vocab)
            para_vecs = np.zeros((len(valid_paras), vr), dtype=np.float64)
            for pi, p in enumerate(valid_paras):
                for t in p["tokens"]:
                    for r in t["radicals"]:
                        para_vecs[pi, rmap[str(r)]] += 1.0
            cmap = {c: i for i, c in enumerate(uniq_classes)}
            grp_i = np.array([cmap[c] for c in classes], dtype=np.int32)
            kc = len(uniq_classes)
            obs_mat = np.vstack([para_vecs[grp_i == gi].sum(axis=0) for gi in range(kc)])
            obs_jsd_body = mean_pairwise_jsd(obs_mat)
            ge_3g = 0
            null_sum = 0.0
            for _ in range(n_perm):
                gp = rng.permutation(grp_i)
                mat_p = np.vstack([para_vecs[gp == gi].sum(axis=0) for gi in range(kc)])
                jp = mean_pairwise_jsd(mat_p)
                null_sum += jp
                if jp >= obs_jsd_body - 1e-12:
                    ge_3g += 1
            p_3g = float((ge_3g + 1) / (n_perm + 1))
            null_jsd_body = float(null_sum / n_perm)
        else:
            obs_jsd_body, null_jsd_body, p_3g = 0.0, 0.0, 1.0
    else:
        obs_jsd_body, null_jsd_body, p_3g = 0.0, 0.0, 1.0

    # MI: star_class vs paragraph length quartile
    if len(valid_paras) >= 12 and len(uniq_classes) >= 2:
        qs = np.percentile(lengths, [25, 50, 75])
        len_q = [int(np.searchsorted(qs, lv)) for lv in lengths]
        mi_metrics["star_class_vs_para_length_quartile"] = permutation_mi_test(
            classes, len_q, n_perm=n_perm, seed=311
        )

    tests = [
        {
            "test_id": "P3a_wheel_micro_exact_in_starred_para",
            "obs_value": r3a["obs_rate"],
            "null_mean": r3a["null_mean"],
            "hits": r3a["hits"],
            "denominator": r3a["denominator"],
            "p_value": r3a["p_value"],
            "p_lower": r3a.get("p_lower", 1.0),
        },
        {
            "test_id": "P3b_wheel_micro_ed1_in_starred_para",
            "obs_value": r3b["obs_rate"],
            "null_mean": r3b["null_mean"],
            "hits": r3b["hits"],
            "denominator": r3b["denominator"],
            "p_value": r3b["p_value"],
        },
        {
            "test_id": "P3c_wheel_micro_para_initial_enrichment",
            "obs_value": round(obs_3c_rate, 5),
            "null_mean": round(null_3c_mean, 5),
            "hits": int(obs_3c),
            "denominator": int(match_flags.sum()),
            "p_value": p_3c,
        },
        {
            "test_id": "P3d_wheel_ring_exact_in_starred_para",
            "obs_value": r3d["obs_rate"],
            "null_mean": r3d["null_mean"],
            "hits": r3d["hits"],
            "denominator": r3d["denominator"],
            "p_value": r3d["p_value"],
            "p_lower": r3d.get("p_lower", 1.0),
        },
        {
            "test_id": "P3e_star_class_vs_para_length_anova",
            "obs_value": round(obs_f, 4),
            "null_mean": round(null_f_mean, 4),
            "p_value": p_3e,
        },
        {
            "test_id": "P3f_star_class_vs_initial_radical_jsd",
            "obs_value": round(obs_jsd_init, 5),
            "null_mean": round(null_jsd_init, 5),
            "p_value": p_3f,
        },
        {
            "test_id": "P3g_star_class_vs_body_radicals_jsd",
            "obs_value": round(obs_jsd_body, 5),
            "null_mean": round(null_jsd_body, 5),
            "p_value": p_3g,
        },
    ]
    qvals = benjamini_hochberg([t["p_value"] for t in tests])
    for t, q in zip(tests, qvals):
        t["q_value"] = float(q)

    # Collect sample matching wheel <-> starred paragraph links for visual plate
    star_class_summary = {
        c: {
            "count": len(len_by_cls.get(c, [])),
            "mean_tokens": round(float(np.mean(len_by_cls[c])), 2) if len_by_cls.get(c) else 0.0,
            "median_tokens": round(float(np.median(len_by_cls[c])), 2) if len_by_cls.get(c) else 0.0,
        }
        for c in uniq_classes
    }

    return (
        {
            "valid": True,
            "n_perm": int(n_perm),
            "n_wheel_micro_tokens": int(len(wheel_micro_tokens)),
            "n_unique_wheel_micro_tokens": int(len(wm_set)),
            "n_wheel_ring_tokens": int(len(wheel_ring_tokens)),
            "n_starred_paragraphs": int(len(valid_paras)),
            "star_class_summary": star_class_summary,
            "tests": tests,
        },
        mi_metrics,
    )


def run_pillar3(
    manifest: Dict[str, Any],
    tokens_data: Dict[str, Any],
    pillar1: Dict[str, Any],
    n_perm: int = 5000,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Assemble real wheel tokens & star-indexed paragraphs, then run Pillar 3 tests."""
    tokens_by_scan = tokens_data.get("tokens_by_scan", {})
    wheel_ids = {r["scan_id"] for r in pillar1.get("radial_wheels", [])}
    starred_recs = {r["scan_id"]: r for r in pillar1.get("starred_catalog", [])}

    wheel_micro_records: List[Dict[str, Any]] = []
    wheel_micro_tokens: List[Tuple[str, ...]] = []
    wheel_ring_tokens: List[Tuple[str, ...]] = []
    ring_rad_x: List[int] = []
    ring_rad_y: List[str] = []

    raw_wheel_micro = 0
    for sid in sorted(wheel_ids):
        for t in tokens_by_scan.get(sid, []):
            ctx = t.get("context", "")
            if ctx == "micro_label":
                raw_wheel_micro += 1
            if not _is_valid_word_token(t, min_w=26, min_h=14, min_rads=2):
                continue
            rads = parse_radicals(t)
            if ctx == "micro_label":
                wheel_micro_tokens.append(rads)
                wheel_micro_records.append(
                    {
                        "scan_id": sid,
                        "token_str": "-".join(rads),
                        "radicals": rads,
                        "bbox": t.get("bbox"),
                    }
                )
            elif ctx == "ring_polar":
                wheel_ring_tokens.append(rads)
                ridx = t.get("ring_idx")
                if ridx is not None:
                    ring_rad_x.append(int(ridx))
                    ring_rad_y.append(rads[0])

    # Segment tokens on starred pages into star-bulleted paragraphs using star y-centers
    starred_paragraphs: List[Dict[str, Any]] = []
    for sid in sorted(starred_recs.keys()):
        st_list = sorted(starred_recs[sid].get("stars", []), key=lambda s: s["cy"])
        toks = tokens_by_scan.get(sid, [])
        if not st_list or not toks:
            continue
        buckets: List[List[Dict[str, Any]]] = [[] for _ in st_list]
        for t in toks:
            if not _is_valid_word_token(t, min_w=18, min_h=12, min_rads=2):
                continue
            tb = t.get("bbox")
            rads = parse_radicals(t)
            tcy = tb[1] + 0.5 * tb[3]
            # Assign to latest star whose top is <= tcy + small tolerance
            assigned = 0
            for idx_s, s in enumerate(st_list):
                if s["cy"] - 0.6 * s["bbox"][3] <= tcy + 14.0:
                    assigned = idx_s
                else:
                    break
            buckets[assigned].append(
                {
                    "radicals": list(rads),
                    "token_str": "-".join(rads),
                    "bbox": tb,
                    "line_idx": t.get("line_idx", 0),
                    "pos_in_line": t.get("pos_in_line", 0),
                    "is_para_initial": False,
                }
            )
        for st, btoks in zip(st_list, buckets):
            if not btoks:
                continue
            btoks.sort(key=lambda d: (d["line_idx"], d["pos_in_line"], d["bbox"][0]))
            btoks[0]["is_para_initial"] = True
            starred_paragraphs.append(
                {
                    "scan_id": sid,
                    "star_class": st["star_class"],
                    "star_bbox": st["bbox"],
                    "star_cy": st["cy"],
                    "star_solidity": st["solidity"],
                    "star_aspect": st["aspect_ratio"],
                    "star_holes": st["num_holes"],
                    "tokens": btoks,
                }
            )

    starred_id_set = set(starred_recs.keys())
    other_tokens: List[Tuple[str, ...]] = []
    for sid, toks in tokens_by_scan.items():
        if sid in starred_id_set or sid in wheel_ids:
            continue
        for t in toks:
            if _is_valid_word_token(t, min_w=18, min_h=12, min_rads=2):
                other_tokens.append(parse_radicals(t))

    p3_res, mi_metrics = run_pillar3_statistics(
        wheel_micro_tokens,
        wheel_ring_tokens,
        starred_paragraphs,
        other_tokens,
        n_perm=n_perm,
        seed=303,
    )
    p3_res["token_filter"] = {
        "wheel_tokens": "bbox w>=26, h>=14, len(radicals)>=2",
        "starred_and_baseline": "bbox w>=18, h>=12, len(radicals)>=2",
        "raw_wheel_micro_label_count": int(raw_wheel_micro),
        "filtered_wheel_micro_label_count": int(len(wheel_micro_tokens)),
    }
    if len(ring_rad_x) >= 12 and len(set(ring_rad_x)) >= 2:
        mi_metrics["wheel_ring_idx_vs_initial_radical"] = permutation_mi_test(
            ring_rad_x, ring_rad_y, n_perm=n_perm, seed=312
        )

    # Record concrete wheel <-> starred paragraph matches for visual triangulation plate
    wm_by_tok: Dict[Tuple[str, ...], List[Dict[str, Any]]] = defaultdict(list)
    for rec in wheel_micro_records:
        wm_by_tok[rec["radicals"]].append(rec)

    matched_links: List[Dict[str, Any]] = []
    seen_pairs = set()
    for p in starred_paragraphs:
        for t in p["tokens"]:
            tr = tuple(t["radicals"])
            if tr in wm_by_tok:
                wrec = wm_by_tok[tr][0]
                key = (wrec["scan_id"], wrec["token_str"], p["scan_id"])
                if key in seen_pairs:
                    continue
                seen_pairs.add(key)
                matched_links.append(
                    {
                        "token_str": wrec["token_str"],
                        "wheel_scan": wrec["scan_id"],
                        "wheel_bbox": wrec["bbox"],
                        "star_scan": p["scan_id"],
                        "star_class": p["star_class"],
                        "star_bbox": p["star_bbox"],
                        "para_tok_bbox": t["bbox"],
                        "is_para_initial": bool(t["is_para_initial"]),
                    }
                )
    matched_links.sort(key=lambda d: (not d["is_para_initial"], -len(d["token_str"])))
    p3_res["matched_wheel_star_links_sample"] = matched_links[:30]
    p3_res["total_matched_wheel_star_pairs"] = int(len(matched_links))

    # Store compact star crop metadata for morphology gallery plate
    gallery: Dict[str, List[Dict[str, Any]]] = {"filled": [], "hollow": [], "tailed": []}
    for p in starred_paragraphs:
        cls = p["star_class"]
        if len(gallery[cls]) < 12:
            gallery[cls].append(
                {
                    "scan_id": p["scan_id"],
                    "star_bbox": p["star_bbox"],
                    "solidity": p["star_solidity"],
                    "aspect": p["star_aspect"],
                    "holes": p["star_holes"],
                }
            )
    p3_res["star_gallery_samples"] = gallery

    return p3_res, mi_metrics


# ---------------------------------------------------------------------------
# Visual Triangulation Plates (PIL)
# ---------------------------------------------------------------------------

def _safe_crop(path: str, bbox: Sequence[float], pad: int = 12) -> Image.Image:
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        x, y, bw, bh = [int(round(v)) for v in bbox]
        x0 = max(0, x - pad)
        y0 = max(0, y - pad)
        x1 = min(w, x + bw + pad)
        y1 = min(h, y + bh + pad)
        if x1 <= x0 + 2 or y1 <= y0 + 2:
            return Image.new("RGB", (64, 64), (30, 34, 42))
        return rgb.crop((x0, y0, x1, y1))


def _fit_box(im: Image.Image, tw: int, th: int, bg=(18, 22, 30)) -> Image.Image:
    canvas = Image.new("RGB", (tw, th), bg)
    cw, ch = im.size
    if cw <= 0 or ch <= 0:
        return canvas
    sc = min(tw / cw, th / ch)
    nw, nh = max(1, int(cw * sc)), max(1, int(ch * sc))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def render_pillar1_plate(
    pillar1: Dict[str, Any], manifest: Dict[str, Any], out_path: Path
) -> None:
    """Render annotated 2x2 montage: radial wheel, foldout, jar grid, starred page."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    W, H = 1800, 1180
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26, bold=True)
    f_sub = load_font(17, bold=True)
    f_lbl = load_font(14, bold=False)

    draw.text(
        (32, 20),
        "PILLAR 1: DIAGRAM COMBINATORICS & STRUCTURAL CENSUS (TABULA RASA)",
        fill=(235, 240, 248),
        font=f_title,
    )
    draw.text(
        (32, 56),
        "Automated pixel detection of concentric rings, angular dividers, vessel tiers, and marginal star bullets.",
        fill=(155, 168, 188),
        font=f_lbl,
    )

    # Pick representative scans from each category
    wheels = sorted(pillar1.get("radial_wheels", []), key=lambda r: r.get("wheel_confidence", 0), reverse=True)
    cats = sorted(
        [r for r in pillar1.get("vessel_organ_catalog", []) if r.get("page_type") == "multi_specimen_grid"],
        key=lambda r: r.get("object_count", 0),
        reverse=True,
    )
    folds = sorted(pillar1.get("multi_panel_foldouts", []), key=lambda r: r.get("object_count", 0), reverse=True)
    stars = sorted(pillar1.get("starred_catalog", []), key=lambda r: r.get("margin_star_count", 0), reverse=True)

    panels = [
        ("Radial Wheel Diagram", wheels[0] if wheels else None, "wheel"),
        ("Multi-Specimen Vessel/Organ Page", cats[0] if cats else None, "catalog"),
        ("Multi-Panel Foldout", folds[0] if folds else None, "foldout"),
        ("Star-Bulleted Catalog Page", stars[0] if stars else None, "starred"),
    ]
    pw, ph = 852, 500
    coords = [(32, 92), (916, 92), (32, 626), (916, 626)]

    for (title, rec, kind), (px, py) in zip(panels, coords):
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=(24, 29, 38), outline=(56, 66, 84), width=2)
        if not rec:
            draw.text((px + 24, py + 24), f"{title}: No data", fill=(180, 180, 180), font=f_sub)
            continue
        sid = rec["scan_id"]
        with Image.open(rec["image_path"]) as im:
            rgb = im.convert("RGB")
            ow, oh = rgb.size
            odraw = ImageDraw.Draw(rgb)
            if kind == "wheel":
                wheels_to_draw = rec.get("sub_wheels") or [rec]
                for wobj in wheels_to_draw:
                    cx, cy = wobj["cx"], wobj["cy"]
                    for r in wobj.get("ring_radii", [wobj.get("r_outer", 100)]):
                        odraw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 225, 255), width=4)
                cx, cy = rec["cx"], rec["cy"]
                rmax = rec["r_outer"]
                for ang in rec["spoke_angles_deg"]:
                    rad = math.radians(ang)
                    odraw.line(
                        [cx, cy, cx + rmax * math.cos(rad), cy + rmax * math.sin(rad)],
                        fill=(255, 196, 0),
                        width=3,
                    )
                srad = math.radians(rec["start_line_angle_deg"])
                odraw.line(
                    [cx, cy, cx + rmax * math.cos(srad), cy + rmax * math.sin(srad)],
                    fill=(255, 72, 96),
                    width=6,
                )
                for st in rec.get("stars_sample", [])[:40]:
                    x, y, sw, sh = st["bbox"]
                    odraw.rectangle([x - 4, y - 4, x + sw + 4, y + sh + 4], outline=(110, 255, 140), width=3)
                caption = (
                    f"{sid}: {rec['panel_wheel_count']} wheel(s) | {rec['ring_count']} rings | "
                    f"{rec['spoke_count']} spokes | {rec.get('total_stars_on_scan', rec['star_count'])} stars"
                )
            elif kind in ("catalog", "foldout"):
                for oi, obj in enumerate(rec.get("objects", [])[:45]):
                    x, y, bw, bh = obj["bbox"]
                    odraw.rectangle([x, y, x + bw, y + bh], outline=(0, 230, 180), width=5)
                caption = (
                    f"{sid}: {rec['object_count']} objects | {rec['tier_count']} tiers | "
                    f"per-tier={rec['objects_per_tier']}"
                )
            else:
                cmap = {"filled": (255, 96, 96), "hollow": (0, 225, 255), "tailed": (255, 200, 40)}
                for st in rec.get("stars", []):
                    x, y, sw, sh = st["bbox"]
                    col = cmap.get(st["star_class"], (255, 255, 255))
                    odraw.rectangle([x - 5, y - 5, x + sw + 5, y + sh + 5], outline=col, width=4)
                caption = (
                    f"{sid}: {rec['margin_star_count']} margin stars | {rec['line_gap_paragraph_count']} gap paras | "
                    f"classes={rec['star_class_counts']}"
                )
            fitted = _fit_box(rgb, pw - 20, ph - 68, bg=(18, 22, 30))
            canvas.paste(fitted, (px + 10, py + 56))
        draw.text((px + 16, py + 12), f"{title}", fill=(240, 245, 252), font=f_sub)
        draw.text((px + 16, py + 34), caption, fill=(132, 224, 255), font=f_lbl)

    # Legend bar at bottom
    draw.text(
        (32, H - 30),
        "Wheel: cyan=rings, yellow=spokes, red=start ray, green=stars  |  Starred Margin: red=filled, cyan=hollow, yellow=tailed  |  Catalog: teal=vessels/organs",
        fill=(155, 168, 188),
        font=f_lbl,
    )
    canvas.save(out_path, optimize=True)


def render_cyclic_matrix_plate(pillar1: Dict[str, Any], out_path: Path) -> None:
    """Render bar/heatmap visual of cyclic divisor enrichment across diagram counts."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tests = pillar1.get("cyclic_arithmetic", {}).get("top_divisibility_tests", [])
    series_list = sorted({t["series"] for t in tests})
    divs = CYCLIC_DIVISORS

    W, H = 1400, 760
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24, bold=True)
    f_lbl = load_font(15, bold=False)
    f_sm = load_font(13, bold=True)

    draw.text((32, 22), "PILLAR 1: CYCLIC FACTORIZATION MATRIX (-log10 BH q-value)", fill=(238, 242, 248), font=f_title)
    draw.text((32, 54), "Exact divisibility enrichment vs analytical uniform null expectation (1/d).", fill=(155, 168, 188), font=f_lbl)

    lookup = {(t["series"], t["divisor"]): t for t in tests}
    x0, y0 = 280, 110
    cw, ch = 104, 62
    for j, d in enumerate(divs):
        draw.text((x0 + j * cw + 36, y0 - 28), f"/{d}", fill=(220, 228, 240), font=f_sm)

    for i, sname in enumerate(series_list):
        ry = y0 + i * ch
        draw.text((32, ry + 20), sname, fill=(215, 224, 238), font=f_lbl)
        for j, d in enumerate(divs):
            cx = x0 + j * cw
            t = lookup.get((sname, d))
            if not t:
                col = (28, 33, 44)
                txt = "-"
            else:
                q = max(1e-8, float(t["q_value"]))
                score = min(4.0, -math.log10(q)) / 4.0
                r = int(28 + 215 * score)
                g = int(42 + 120 * (1.0 - abs(score - 0.5) * 2))
                b = int(66 + 150 * (1.0 - score))
                col = (r, g, b)
                txt = f"{t['exact_hits']}/{t['n']}"
            draw.rounded_rectangle([cx + 4, ry + 4, cx + cw - 4, ry + ch - 4], radius=6, fill=col, outline=(52, 62, 78))
            draw.text((cx + 28, ry + 14), txt, fill=(248, 250, 252), font=f_sm)
            if t and t["q_value"] < 0.05:
                draw.text((cx + 16, ry + 34), f"q={t['q_value']:.3f}", fill=(255, 245, 160), font=load_font(11, bold=True))

    # Cross-section ratios table
    ry_bot = y0 + max(1, len(series_list)) * ch + 40
    draw.text((32, ry_bot), "Top Cross-Section Count Ratios:", fill=(235, 240, 248), font=f_sm)
    for idx, rc in enumerate(pillar1.get("cyclic_arithmetic", {}).get("cross_section_ratios", [])[:6]):
        line = f"• {rc['pair']} = {rc['num']}/{rc['den']} = {rc['ratio']:.3f}  (nearest int {rc['nearest_integer']}, rel_err={rc['relative_error']:.3f})"
        draw.text((40, ry_bot + 26 + idx * 22), line, fill=(185, 200, 222), font=f_lbl)

    canvas.save(out_path, optimize=True)


def render_pillar2_plate(
    pillar2: Dict[str, Any], manifest: Dict[str, Any], out_path: Path
) -> None:
    """Render side-by-side miniature organ crops next to token-linked full-page specimens."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scans_map = {s["scan_id"]: s["image_path"] for s in manifest["scans"] if s.get("is_content")}
    pairs = pillar2.get("top_exact_pairs", [])[:6]
    if len(pairs) < 4:
        pairs = pairs + pillar2.get("top_ed1_pairs", [])[: max(0, 6 - len(pairs))]

    W, H = 1600, 1120
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24, bold=True)
    f_sub = load_font(16, bold=True)
    f_lbl = load_font(14, bold=False)

    draw.text((32, 20), "PILLAR 2: MINIATURE ORGAN MICRO-LABELS <-> FULL-PAGE SPECIMENS", fill=(238, 242, 248), font=f_title)
    draw.text(
        (32, 52),
        f"Pairs linked by radical sequence match | exact links={pillar2.get('n_exact_links', 0)}, ed<=1 links={pillar2.get('n_ed1_links', 0)}, N_perm={pillar2.get('n_perm', 0)}",
        fill=(155, 168, 188),
        font=f_lbl,
    )

    if not pairs:
        draw.text((32, 140), "No exact or edit-distance <= 1 linked miniature-to-full-page pairs detected.", fill=(240, 190, 120), font=f_sub)
        canvas.save(out_path, optimize=True)
        return

    cols = 2
    pw, ph = 752, 310
    for idx, pair in enumerate(pairs[:6]):
        col_i = idx % cols
        row_i = idx // cols
        px = 32 + col_i * 784
        py = 94 + row_i * 334
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=10, fill=(24, 29, 38), outline=(56, 66, 84), width=2)

        m_path = scans_map.get(pair["mini_scan"])
        f_path = scans_map.get(pair["full_scan"])
        if m_path:
            m_obj = _safe_crop(m_path, pair["mini_obj_bbox"], pad=14)
            m_tok = _safe_crop(m_path, pair["mini_bbox"], pad=10)
            canvas.paste(_fit_box(m_obj, 230, 200), (px + 14, py + 58))
            canvas.paste(_fit_box(m_tok, 140, 56), (px + 14, py + 244))
            draw.text((px + 162, py + 260), "micro_label crop", fill=(160, 175, 195), font=f_lbl)
        if f_path:
            with Image.open(f_path) as fim:
                canvas.paste(_fit_box(fim.convert("RGB"), 230, 236), (px + 498, py + 58))

        draw.text((px + 16, py + 12), f"{pair['mini_scan']} -> {pair['full_scan']}  ({pair['match_type']})", fill=(240, 245, 252), font=f_sub)
        draw.text((px + 16, py + 34), f"Token: {pair['mini_token']}", fill=(120, 224, 255), font=f_lbl)
        # Middle stats column
        mx = px + 260
        draw.text((mx, py + 84), f"Total sim: {pair['sim_total']:+.3f}", fill=(240, 245, 252), font=f_sub)
        draw.text((mx, py + 114), f"Color sim: {pair['sim_color']:+.3f}", fill=(120, 235, 170), font=f_lbl)
        draw.text((mx, py + 140), f"Shape sim: {pair['sim_shape']:+.3f}", fill=(255, 205, 110), font=f_lbl)
        if "is_header" in pair:
            draw.text((mx, py + 170), f"Header slot: {pair['is_header']}", fill=(210, 180, 255), font=f_lbl)
        draw.line([(px + 252, py + 212), (px + 488, py + 212)], fill=(70, 86, 110), width=2)

    canvas.save(out_path, optimize=True)


def render_pillar3_plate(
    pillar3: Dict[str, Any], manifest: Dict[str, Any], out_path: Path
) -> None:
    """Render wheel-to-starred-paragraph triangulation + filled/hollow/tailed star gallery."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scans_map = {s["scan_id"]: s["image_path"] for s in manifest["scans"] if s.get("is_content")}
    W, H = 1600, 1080
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24, bold=True)
    f_sub = load_font(17, bold=True)
    f_lbl = load_font(14, bold=False)

    draw.text((32, 20), "PILLAR 3: RADIAL WHEEL LABELS <-> STAR-INDEXED PARAGRAPHS", fill=(238, 242, 248), font=f_title)
    draw.text(
        (32, 52),
        f"Wheel micro_labels={pillar3.get('n_wheel_micro_tokens', 0)} | Starred paras={pillar3.get('n_starred_paragraphs', 0)} | Matched links={pillar3.get('total_matched_wheel_star_pairs', 0)}",
        fill=(155, 168, 188),
        font=f_lbl,
    )

    # Top half: Star Morphology Gallery (filled vs hollow vs tailed)
    draw.text((32, 92), "Empirical Marginal Star Morphology Gallery (S184..S206)", fill=(240, 245, 252), font=f_sub)
    gallery = pillar3.get("star_gallery_samples", {})
    cls_colors = {"filled": (255, 96, 96), "hollow": (0, 225, 255), "tailed": (255, 200, 40)}
    for r_idx, cls in enumerate(["filled", "hollow", "tailed"]):
        ry = 126 + r_idx * 124
        csum = pillar3.get("star_class_summary", {}).get(cls, {})
        draw.rounded_rectangle([32, ry, 1568, ry + 110], radius=8, fill=(24, 29, 38), outline=cls_colors[cls], width=2)
        draw.text((50, ry + 26), cls.upper(), fill=cls_colors[cls], font=f_sub)
        draw.text((50, ry + 52), f"n={csum.get('count', 0)}", fill=(220, 228, 240), font=f_lbl)
        draw.text((50, ry + 72), f"mean len={csum.get('mean_tokens', 0)}", fill=(165, 180, 200), font=f_lbl)
        for ci, item in enumerate(gallery.get(cls, [])[:10]):
            sp = scans_map.get(item["scan_id"])
            if not sp:
                continue
            crop = _safe_crop(sp, item["star_bbox"], pad=14)
            bx = 220 + ci * 132
            canvas.paste(_fit_box(crop, 114, 72, bg=(245, 240, 228)), (bx, ry + 10))
            draw.text((bx, ry + 86), f"{item['scan_id']} sol={item['solidity']:.2f}", fill=(170, 185, 205), font=load_font(11))

    # Bottom half: Matched wheel micro_label <-> starred paragraph examples
    draw.text((32, 520), "Sample Matched Wheel micro_label <-> Starred Paragraph Crops", fill=(240, 245, 252), font=f_sub)
    links = pillar3.get("matched_wheel_star_links_sample", [])[:6]
    if not links:
        draw.text((32, 570), "No exact wheel micro_label matches found in starred paragraphs.", fill=(240, 190, 120), font=f_lbl)
    else:
        for i, lk in enumerate(links):
            ci, ri = i % 2, i // 2
            px = 32 + ci * 784
            py = 558 + ri * 164
            draw.rounded_rectangle([px, py, px + 752, py + 148], radius=8, fill=(24, 29, 38), outline=(56, 66, 84), width=2)
            wp = scans_map.get(lk["wheel_scan"])
            sp = scans_map.get(lk["star_scan"])
            if wp and lk.get("wheel_bbox"):
                wc = _safe_crop(wp, lk["wheel_bbox"], pad=18)
                canvas.paste(_fit_box(wc, 180, 82, bg=(245, 240, 228)), (px + 14, py + 48))
            if sp and lk.get("star_bbox"):
                sc = _safe_crop(sp, lk["star_bbox"], pad=16)
                canvas.paste(_fit_box(sc, 82, 82, bg=(245, 240, 228)), (px + 420, py + 48))
            if sp and lk.get("para_tok_bbox"):
                tc = _safe_crop(sp, lk["para_tok_bbox"], pad=18)
                canvas.paste(_fit_box(tc, 180, 82, bg=(245, 240, 228)), (px + 520, py + 48))
            draw.text((px + 16, py + 14), f"{lk['wheel_scan']}  ->  {lk['star_scan']} ({lk['star_class']})   token={lk['token_str']}", fill=(130, 224, 255), font=f_lbl)
            draw.text((px + 216, py + 76), f"para_init={lk['is_para_initial']}", fill=(235, 210, 140), font=f_lbl)

    canvas.save(out_path, optimize=True)


def render_summary_scorecard_plate(results: Dict[str, Any], out_path: Path) -> None:
    """Render compact visual table of all permutation p-values, FDR q-values, and MI metrics."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows: List[Tuple[str, str, str, float, float]] = []
    for t in results.get("pillar2", {}).get("tests", []):
        rows.append((t["test_id"], f"{t.get('obs_value', 0):.4f}", f"{t.get('null_mean', 0):.4f}", float(t["p_value"]), float(t.get("pooled_q_value", t.get("q_value", 1.0)))))
    for t in results.get("pillar3", {}).get("tests", []):
        rows.append((t["test_id"], f"{t.get('obs_value', 0):.4f}", f"{t.get('null_mean', 0):.4f}", float(t["p_value"]), float(t.get("pooled_q_value", t.get("q_value", 1.0)))))

    mi_rows = list(results.get("cross_modal_mi", {}).items())
    W = 1520
    H = max(720, 190 + len(rows) * 32 + max(1, len(mi_rows)) * 30)
    canvas = Image.new("RGB", (W, H), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(24, bold=True)
    f_sub = load_font(16, bold=True)
    f_lbl = load_font(14, bold=False)

    draw.text((32, 20), "INTERNAL ROSETTA STONE: PERMUTATION TEST & CROSS-MODAL MI SCORECARD", fill=(238, 242, 248), font=f_title)
    y = 74
    headers = [(32, "Test ID"), (460, "Observed"), (600, "Null Mean"), (760, "Perm p"), (900, "Pooled BH q"), (1070, "Significance")]
    for hx, ht in headers:
        draw.text((hx, y), ht, fill=(130, 224, 255), font=f_sub)
    y += 30
    draw.line([(32, y - 4), (W - 32, y - 4)], fill=(64, 78, 98), width=2)

    for tid, obs, nm, pv, qv in rows:
        sig = "FDR<0.01 ***" if qv < 0.01 else ("FDR<0.05 **" if qv < 0.05 else ("p<0.05 (unadj)" if pv < 0.05 else "null"))
        col = (100, 245, 165) if qv < 0.05 else ((255, 210, 100) if pv < 0.05 else (165, 178, 196))
        draw.text((32, y), tid, fill=(228, 234, 244), font=f_lbl)
        draw.text((460, y), obs, fill=(235, 240, 248), font=f_lbl)
        draw.text((600, y), nm, fill=(175, 188, 205), font=f_lbl)
        draw.text((760, y), f"{pv:.4g}", fill=col, font=f_lbl)
        draw.text((900, y), f"{qv:.4g}", fill=col, font=f_lbl)
        draw.text((1070, y), sig, fill=col, font=f_lbl)
        # Visual bar for -log10(p)
        bar_w = int(min(260, -math.log10(max(1e-5, pv)) * 65))
        draw.rectangle([1210, y + 3, 1210 + bar_w, y + 17], fill=col)
        y += 31

    y += 26
    draw.text((32, y), "Cross-Modal Mutual Information (bits, Miller-Madow corrected)", fill=(130, 224, 255), font=f_sub)
    y += 30
    draw.line([(32, y - 4), (W - 32, y - 4)], fill=(64, 78, 98), width=2)
    for k, mv in mi_rows:
        pv = float(mv.get("p_value", 1.0))
        col = (100, 245, 165) if pv < 0.05 else (175, 188, 205)
        draw.text((32, y), k, fill=(228, 234, 244), font=f_lbl)
        draw.text((520, y), f"n={mv.get('n', 0)}", fill=(175, 188, 205), font=f_lbl)
        draw.text((640, y), f"MI={mv.get('mi_bits', 0):.4f} b", fill=(235, 240, 248), font=f_lbl)
        draw.text((800, y), f"MI_MM={mv.get('mi_mm_bits', 0):.4f} b", fill=col, font=f_lbl)
        draw.text((990, y), f"null={mv.get('null_mean_bits', 0):.4f} b", fill=(175, 188, 205), font=f_lbl)
        draw.text((1170, y), f"p={pv:.4g}", fill=col, font=f_lbl)
        y += 29

    canvas.save(out_path, optimize=True)


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Internal Rosetta Stone Cross-Modal Analysis")
    parser.add_argument("--pillar1-only", action="store_true", help="Run only Pillar 1 (pixel-only).")
    parser.add_argument("--n-perm", type=int, default=5000, help="Monte Carlo permutation trials.")
    parser.add_argument("--workers", type=int, default=0, help="Multiprocessing workers (0=auto).")
    args = parser.parse_args()

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Missing manifest: {MANIFEST_PATH}")
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    codicology = None
    if CODICOLOGY_RESULTS_PATH.exists():
        try:
            with open(CODICOLOGY_RESULTS_PATH, "r", encoding="utf-8") as fh:
                codicology = json.load(fh)
        except Exception:
            codicology = None

    ROSETTA_DIR.mkdir(parents=True, exist_ok=True)
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    n_workers = args.workers if args.workers > 0 else max(1, min(8, (os.cpu_count() or 4) - 1))

    # Pillar 1 (reuse cached pillar1.json if running full pipeline and it already exists)
    p1_cache = ROSETTA_DIR / "pillar1_cache.json"
    if not args.pillar1_only and p1_cache.exists():
        with open(p1_cache, "r", encoding="utf-8") as fh:
            pillar1 = json.load(fh)
        print("[rosetta] Loaded cached Pillar 1 results.")
    else:
        print(f"[rosetta] Running Pillar 1 across radial wheels, foldouts, catalog, starred pages (workers={n_workers})...")
        pillar1 = run_pillar1(manifest, codicology=codicology, n_workers=n_workers)
        atomic_write_json(p1_cache, pillar1)
        render_pillar1_plate(pillar1, manifest, PLATES_DIR / "pillar1_diagram_combinatorics.png")
        render_cyclic_matrix_plate(pillar1, PLATES_DIR / "pillar1_cyclic_matrix.png")
        print("[rosetta] Pillar 1 complete and plates rendered.")

    if args.pillar1_only:
        out = {
            "status": "pillar1_complete",
            "n_perm": args.n_perm,
            "pillar1": pillar1,
            "plates": {
                "pillar1_diagrams": str(PLATES_DIR / "pillar1_diagram_combinatorics.png"),
                "pillar1_cyclic": str(PLATES_DIR / "pillar1_cyclic_matrix.png"),
            },
        }
        atomic_write_json(ROSETTA_DIR / "results.json", out)
        return

    if not TOPOLOGY_TOKENS_PATH.exists():
        raise FileNotFoundError(f"Missing topology tokens: {TOPOLOGY_TOKENS_PATH}")
    with open(TOPOLOGY_TOKENS_PATH, "r", encoding="utf-8") as fh:
        tokens_data = json.load(fh)

    print(f"[rosetta] Running Pillar 2 (N_perm={args.n_perm})...")
    pillar2, mi2 = run_pillar2(manifest, tokens_data, pillar1, n_perm=args.n_perm, n_workers=n_workers)
    render_pillar2_plate(pillar2, manifest, PLATES_DIR / "pillar2_mini_to_full_triangulation.png")
    print("[rosetta] Pillar 2 complete.")

    print(f"[rosetta] Running Pillar 3 (N_perm={args.n_perm})...")
    pillar3, mi3 = run_pillar3(manifest, tokens_data, pillar1, n_perm=args.n_perm)
    render_pillar3_plate(pillar3, manifest, PLATES_DIR / "pillar3_wheel_to_star_triangulation.png")
    print("[rosetta] Pillar 3 complete.")

    # Pooled Benjamini-Hochberg FDR across all Pillar 2 & Pillar 3 hypothesis tests
    pooled_tests = list(pillar2.get("tests", [])) + list(pillar3.get("tests", []))
    if pooled_tests:
        pooled_q = benjamini_hochberg([t["p_value"] for t in pooled_tests])
        for t, q in zip(pooled_tests, pooled_q):
            t["pooled_q_value"] = float(q)

    cross_modal_mi = {**mi2, **mi3}
    # Add BH FDR q-values across cross-modal MI tests
    if cross_modal_mi:
        mi_keys = list(cross_modal_mi.keys())
        mi_q = benjamini_hochberg([cross_modal_mi[k]["p_value"] for k in mi_keys])
        for k, q in zip(mi_keys, mi_q):
            cross_modal_mi[k]["q_value"] = float(q)

    results = {
        "status": "complete",
        "n_perm": int(args.n_perm),
        "pillar1": pillar1,
        "pillar2": pillar2,
        "pillar3": pillar3,
        "cross_modal_mi": cross_modal_mi,
        "plates": {
            "pillar1_diagrams": str(PLATES_DIR / "pillar1_diagram_combinatorics.png"),
            "pillar1_cyclic": str(PLATES_DIR / "pillar1_cyclic_matrix.png"),
            "pillar2_triangulation": str(PLATES_DIR / "pillar2_mini_to_full_triangulation.png"),
            "pillar3_triangulation": str(PLATES_DIR / "pillar3_wheel_to_star_triangulation.png"),
            "summary_scorecard": str(PLATES_DIR / "summary_scorecard.png"),
        },
    }
    render_summary_scorecard_plate(results, PLATES_DIR / "summary_scorecard.png")
    atomic_write_json(ROSETTA_DIR / "results.json", results)
    print(f"[rosetta] Wrote {ROSETTA_DIR / 'results.json'} and all 5 plates.")


if __name__ == "__main__":
    main()
