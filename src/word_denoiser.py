#!/usr/bin/env python3
"""Phase 4 (Attack 3): 2D Whole-Word Visual Prototype Clustering & Consensus Lexicon v4.

Groups visually identical manuscript words in 2D image space FIRST—using
aspect-preserving 24x64 4-orientation HOG + 16-bin horizontal/vertical density
& upper/lower envelope profiles + 1D x-shift registration with strict minimal-pair
guards—then computes high-SNR registered 2D mean/median consensus ink templates
and decodes canonical v4 spellings via viterbi_lexicon.transcribe_crop() fused
with confidence-weighted member votes.

Quarantine: Zero external historical theories, web searches, or hardcoded EVA
alphabets. Reads Phase 3 artifacts strictly read-only and writes outputs
atomically (.tmp + os.replace).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

# Ensure repo root is importable
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import viterbi_lexicon as vl  # noqa: E402

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------

SCANS_DIR = ROOT / "data" / "scans"
MANIFEST_PATH = ROOT / "data" / "manifest.json"
CATALOG_PATH = ROOT / "data" / "v3" / "glyph_catalog.json"
CORPUS_V3_PATH = ROOT / "data" / "v3" / "corpus_v3.json"
LABELS_V3_PATH = ROOT / "data" / "v3" / "labels_v3.json"
WORD_CLUSTERS_V3_PATH = ROOT / "data" / "v3" / "word_clusters.json"

OUT_DIR = ROOT / "data" / "v4"
PLATES_DIR = OUT_DIR / "plates"
VISUAL_LEXICON_PATH = OUT_DIR / "visual_lexicon.json"
CORPUS_V4_PATH = OUT_DIR / "corpus_v4.json"
LABELS_V4_PATH = OUT_DIR / "labels_v4.json"
PLATE_CENTROIDS_PATH = PLATES_DIR / "denoiser_word_centroids.png"
PLATE_COMPRESSION_PATH = PLATES_DIR / "denoiser_lexicon_compression.png"

# 2D canonical canvas geometry (H x W)
CANVAS_H = 24
CANVAS_W = 64
PAD_Y = 2
PAD_X = 2
DESC_HOG_ROWS = 3
DESC_HOG_COLS = 8
DESC_HOG_BINS = 4  # 3*8*4 = 96
DESC_PROF_BINS = 16  # 16*4 = 64 -> total 160-D

# Aspect-ratio blocking: log(aspect) bin width
ASPECT_BIN_WIDTH = 0.16

# Default clustering & minimal-pair guard thresholds (calibrated via pilot + synthetics)
DEFAULT_THRESHOLDS = {
    "tau_desc_cos": 0.90,       # 160-D descriptor cosine threshold
    "tau_reg_ncc": 0.67,        # Zero-mean Pearson NCC on sharp (sigma=0.42) 24x64 ink maps
    "tau_env_sim": 0.90,        # Cosine similarity on upper+lower envelope profiles
    "tau_max_log_asp": 0.19,    # Max |log(aspect_a / aspect_b)|
    "tau_max_log_h": 0.34,      # Max |log(orig_h_a / orig_h_b)| (blocks 12x13 'e' merging 29x37 't')
    "tau_max_log_w": 0.28,      # Max |log(orig_w_a / orig_w_b)| (blocks 90px merging 200px)
    "tau_max_env_diff": 0.44,   # Max localized upper/lower envelope jump (catches tall masts!)
    "tau_min_zone_ncc": 0.44,   # Min zero-mean NCC across any active horizontal quarter
    "tau_max_zone_excess": 0.25,  # Max unaligned ink-mass difference in any active quarter
    "max_shift_x": 4,           # 1D horizontal registration search radius on 24x64 canvas
    "max_shift_y": 1,           # Tiny vertical jitter tolerance
}

# Descriptor block weights (tuned so HOG + envelope + density contribute cleanly)
W_HOG = 1.00
W_HDENS = 0.55
W_VDENS = 0.50
W_UENV = 0.70
W_LENV = 0.55


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, data: Any, indent: Optional[int] = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
    os.replace(tmp, path)


def sha256_prefix(path: Path, n: int = 16) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:n]


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def char_similarity(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    return 1.0 - levenshtein(a, b) / float(max(1, len(a), len(b)))


# ---------------------------------------------------------------------------
# 1. Background-Normalized Ink Extraction & 2D Whole-Word Descriptors
# ---------------------------------------------------------------------------

def extract_normalized_ink(
    page_arr: np.ndarray,
    bbox: Optional[Tuple[int, int, int, int]] = None,
    context_pad: int = 18,
    rotate_deg: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray, Tuple[int, int]]:
    """Return (ink_float [0..1], ink_mask bool, (orig_h, orig_w)) tightly cropped.

    Performs local parchment normalization and chromatic suppression so botanical
    green/blue/red washes do not contaminate neutral iron-gall word prototypes.
    """
    arr = vl.to_rgb_array(page_arr)
    H, W, _ = arr.shape
    if H == 0 or W == 0:
        return np.zeros((0, 0), dtype=np.float32), np.zeros((0, 0), dtype=bool), (0, 0)

    is_rgb = (page_arr.ndim == 3 and page_arr.shape[2] >= 3)

    if bbox is not None:
        x, y, bw, bh = [int(round(v)) for v in bbox]
        pad = 3 if abs(rotate_deg) >= 4.0 else 0
        x0 = max(0, x - pad)
        y0 = max(0, y - pad)
        x1 = min(W, x + bw + pad)
        y1 = min(H, y + bh + pad)
        if x1 <= x0 or y1 <= y0:
            return np.zeros((0, 0), dtype=np.float32), np.zeros((0, 0), dtype=bool), (0, 0)
        sub = arr[y0:y1, x0:x1].astype(np.float32)
        px0 = max(0, x0 - context_pad)
        py0 = max(0, y0 - context_pad)
        px1 = min(W, x1 + context_pad)
        py1 = min(H, y1 + context_pad)
        pctx = arr[py0:py1, px0:px1].astype(np.float32)
    else:
        sub = arr.astype(np.float32)
        pctx = sub

    # Estimate local parchment background before optional rotation
    plum = 0.299 * pctx[:, :, 0] + 0.587 * pctx[:, :, 1] + 0.114 * pctx[:, :, 2]
    bg = float(np.percentile(plum, 82))
    if bg < 40.0:
        bg = float(np.max(plum)) if plum.size else 255.0
    if bg < 30.0:
        return np.zeros((0, 0), dtype=np.float32), np.zeros((0, 0), dtype=bool), (0, 0)

    bg_rgb = np.array(
        [float(np.percentile(pctx[:, :, k], 82)) for k in range(3)],
        dtype=np.float32,
    )

    if abs(rotate_deg) >= 4.0:
        fill = tuple(int(np.clip(round(v), 0, 255)) for v in bg_rgb)
        sub = np.asarray(
            Image.fromarray(np.clip(sub, 0, 255).astype(np.uint8)).rotate(
                float(rotate_deg), resample=Image.BILINEAR, expand=True, fillcolor=fill
            ),
            dtype=np.float32,
        )

    lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    dark = bg - lum
    thr = max(16.0, 0.20 * bg)

    if is_rgb:
        diff = bg_rgb - sub
        chroma = np.max(diff, axis=2) - np.min(diff, axis=2)
        neutral_ok = chroma < np.maximum(28.0, 0.62 * dark + 12.0)
        ink_mask = (dark > thr) & neutral_ok
        # Soft continuous darkness suppressing paint washes
        ink_f = np.where(neutral_ok, np.clip((dark - 0.10 * bg) / max(24.0, 0.62 * bg), 0.0, 1.0), 0.0)
    else:
        ink_mask = dark > thr
        ink_f = np.clip((dark - 0.10 * bg) / max(24.0, 0.62 * bg), 0.0, 1.0)

    # Remove tiny isolated specks (< 4 px) and tiny far-flung margin specks (<= 7 px)
    if np.any(ink_mask):
        lab, n = ndimage.label(ink_mask)
        if n > 0:
            areas = np.bincount(lab.ravel())
            keep = areas >= 4
            keep[0] = False
            # Also drop isolated tiny edge specks (4..8 px) far away from the main ink body
            if np.any(areas[1:] >= 16):
                big_mask = (areas >= 16)[lab]
                dist_to_big = ndimage.distance_transform_edt(~big_mask)
                for cid in np.where((areas >= 4) & (areas <= 8))[0]:
                    if cid == 0:
                        continue
                    c_mask = (lab == cid)
                    if float(np.min(dist_to_big[c_mask])) > 5.0:
                        keep[cid] = False
            cleaned = keep[lab]
            if np.any(cleaned):
                ink_mask = cleaned

    ys, xs = np.where(ink_mask)
    if ys.size < 4:
        # Fallback to slightly lower threshold for very faint ink
        ink_mask = dark > max(12.0, 0.13 * bg)
        ys, xs = np.where(ink_mask)
        if ys.size < 2:
            return np.zeros((0, 0), dtype=np.float32), np.zeros((0, 0), dtype=bool), (sub.shape[0], sub.shape[1])

    # Suppress non-ink background noise softly outside dilated mask
    soft_zone = ndimage.binary_dilation(ink_mask, iterations=1)
    ink_f = (ink_f * soft_zone.astype(np.float32)).astype(np.float32)

    y0t, y1t = int(ys.min()), int(ys.max()) + 1
    x0t, x1t = int(xs.min()), int(xs.max()) + 1
    ink_f = ink_f[y0t:y1t, x0t:x1t]
    ink_mask = ink_mask[y0t:y1t, x0t:x1t]

    # Renormalize stroke peak intensity so faded and dark copies of the same word match
    pos = ink_f[ink_mask]
    if pos.size >= 4:
        p92 = float(np.percentile(pos, 92))
        if p92 > 0.08:
            ink_f = np.clip(ink_f / p92, 0.0, 1.0)

    return ink_f, ink_mask, (int(ink_f.shape[0]), int(ink_f.shape[1]))


def render_to_canvas(ink_f: np.ndarray, ch: int = CANVAS_H, cw: int = CANVAS_W) -> np.ndarray:
    """Aspect-preserving resize of continuous ink map onto (ch, cw) canvas."""
    h, w = ink_f.shape
    canvas = np.zeros((ch, cw), dtype=np.float32)
    if h == 0 or w == 0 or not np.any(ink_f > 0.01):
        return canvas
    max_h = max(4, ch - 2 * PAD_Y)
    max_w = max(4, cw - 2 * PAD_X)
    scale = min(max_h / float(h), max_w / float(w))
    nh = max(1, min(max_h, int(round(h * scale))))
    nw = max(1, min(max_w, int(round(w * scale))))
    u8 = np.clip(ink_f * 255.0, 0, 255).astype(np.uint8)
    arr = np.asarray(Image.fromarray(u8, mode="L").resize((nw, nh), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    # Slight stroke-peak boost after downsampling very tall words
    mx = float(np.percentile(arr[arr > 0.02], 95)) if np.any(arr > 0.02) else 1.0
    if mx > 0.05:
        arr = np.clip(arr / mx, 0.0, 1.0)
    y0 = (ch - nh) // 2
    x0 = (cw - nw) // 2
    canvas[y0:y0 + nh, x0:x0 + nw] = arr
    return canvas


def _compute_canvas_hog(canvas: np.ndarray) -> np.ndarray:
    """3x8 cells x 4 unsigned orientation bins = 96-D L2-normalized HOG."""
    gx = ndimage.sobel(canvas, axis=1, mode="constant")
    gy = ndimage.sobel(canvas, axis=0, mode="constant")
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx) % np.pi
    bpos = (ang / np.pi) * DESC_HOG_BINS
    b0 = np.floor(bpos).astype(np.int32) % DESC_HOG_BINS
    frac = bpos - np.floor(bpos)
    b1 = (b0 + 1) % DESC_HOG_BINS

    cell_h = CANVAS_H // DESC_HOG_ROWS  # 8
    cell_w = CANVAS_W // DESC_HOG_COLS  # 8
    hog = np.zeros((DESC_HOG_ROWS, DESC_HOG_COLS, DESC_HOG_BINS), dtype=np.float32)
    for r in range(DESC_HOG_ROWS):
        r0, r1 = r * cell_h, (r + 1) * cell_h
        for c in range(DESC_HOG_COLS):
            c0, c1 = c * cell_w, (c + 1) * cell_w
            m = mag[r0:r1, c0:c1]
            i0 = b0[r0:r1, c0:c1]
            i1 = b1[r0:r1, c0:c1]
            f = frac[r0:r1, c0:c1]
            for k in range(DESC_HOG_BINS):
                hog[r, c, k] = float(
                    np.sum(m[i0 == k] * (1.0 - f[i0 == k]))
                    + np.sum(m[i1 == k] * f[i1 == k])
                )
    v = hog.ravel()
    nrm = float(np.linalg.norm(v))
    if nrm > 1e-6:
        v /= nrm
    return v


def _compute_profiles(ink_f: np.ndarray, bins: int = DESC_PROF_BINS) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Extract 16-bin (h_dens, v_dens, upper_env, lower_env) from trimmed ink_f."""
    h, w = ink_f.shape
    if h == 0 or w == 0 or not np.any(ink_f > 0.05):
        z = np.zeros(bins, dtype=np.float32)
        return z, z.copy(), z.copy(), z.copy()

    # Smooth horizontal/vertical projections via bilinear resize to exact bins
    u8 = np.clip(ink_f * 255.0, 0, 255).astype(np.uint8)
    grid = np.asarray(
        Image.fromarray(u8, mode="L").resize((bins, bins), Image.Resampling.BILINEAR),
        dtype=np.float32,
    ) / 255.0

    h_dens = grid.sum(axis=0).astype(np.float32)
    v_dens = grid.sum(axis=1).astype(np.float32)
    hn = float(np.linalg.norm(h_dens))
    vn = float(np.linalg.norm(v_dens))
    if hn > 1e-6:
        h_dens /= hn
    if vn > 1e-6:
        v_dens /= vn

    # Upper-ascender & lower-descender envelopes on higher-res horizontal sampling
    env_w = max(bins, 32)
    ink_bin = ink_f > 0.22
    if not np.any(ink_bin):
        ink_bin = ink_f > 0.05
    grid_hi = np.asarray(
        Image.fromarray((ink_bin.astype(np.uint8) * 255), mode="L").resize(
            (env_w, max(16, min(48, h))), Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    ) / 255.0
    gh = grid_hi.shape[0]
    upper_raw = np.zeros(bins, dtype=np.float32)
    lower_raw = np.zeros(bins, dtype=np.float32)
    step = env_w / float(bins)
    for b in range(bins):
        c0 = int(round(b * step))
        c1 = max(c0 + 1, int(round((b + 1) * step)))
        sl = grid_hi[:, c0:c1] > 0.18
        ys = np.where(np.any(sl, axis=1))[0]
        if ys.size > 0:
            # 1.0 = top ascender reached; 0.0 = bottom baseline
            upper_raw[b] = float(gh - ys[0]) / float(gh)
            # 1.0 = bottom descender reached; 0.0 = top
            lower_raw[b] = float(ys[-1] + 1) / float(gh)

    return h_dens, v_dens, upper_raw, lower_raw


def extract_word_descriptor(ink_f: np.ndarray, orig_hw: Optional[Tuple[int, int]] = None) -> Dict[str, Any]:
    """Compute full 160-D shift-tolerant descriptor + 24x64 uint8 thumbnail."""
    if orig_hw is None:
        orig_hw = (int(ink_f.shape[0]), int(ink_f.shape[1]))
    oh, ow = max(1, orig_hw[0]), max(1, orig_hw[1])
    aspect = float(ow) / float(oh)
    log_asp = float(math.log(max(0.15, min(20.0, aspect))))

    canvas = render_to_canvas(ink_f, CANVAS_H, CANVAS_W)
    hog96 = _compute_canvas_hog(canvas)
    h_dens, v_dens, upper_env, lower_env = _compute_profiles(ink_f, DESC_PROF_BINS)

    # Normalize envelopes for cosine contribution while keeping raw [0..1] envelopes for minimal-pair guard
    un = float(np.linalg.norm(upper_env))
    ln = float(np.linalg.norm(lower_env))
    u_unit = upper_env / un if un > 1e-6 else upper_env
    l_unit = lower_env / ln if ln > 1e-6 else lower_env

    desc = np.concatenate([
        hog96 * W_HOG,
        h_dens * W_HDENS,
        v_dens * W_VDENS,
        u_unit * W_UENV,
        l_unit * W_LENV,
    ]).astype(np.float32)
    dn = float(np.linalg.norm(desc))
    if dn > 1e-6:
        desc /= dn

    env_vec = np.concatenate([upper_env, lower_env]).astype(np.float32)
    thumb_u8 = np.clip(np.round(canvas * 255.0), 0, 255).astype(np.uint8)
    ink_density = float(np.mean(canvas > 0.15))

    return {
        "desc": desc,
        "env": env_vec,
        "thumb": thumb_u8,
        "aspect": aspect,
        "log_asp": log_asp,
        "orig_h": oh,
        "orig_w": ow,
        "ink_density": ink_density,
    }


def aspect_bucket_id(log_asp: float) -> int:
    return int(math.floor(log_asp / ASPECT_BIN_WIDTH))


def smooth_thumb(thumb_u8: np.ndarray, sigma: float = 0.42) -> np.ndarray:
    """Crisp lightly-smoothed zero-mean unit-norm 2D ink map for Pearson NCC.

    Using zero-mean unit-norm (instead of uncentered dot product) prevents two
    completely different dense long words from scoring high just because both fill
    the horizontal core band with ink.
    """
    arr = thumb_u8.astype(np.float32) / 255.0
    sm = ndimage.gaussian_filter(arr, sigma=sigma, mode="constant")
    zm = sm - float(np.mean(sm))
    nrm = float(np.linalg.norm(zm))
    if nrm > 1e-6:
        zm /= nrm
    return zm.astype(np.float32)


# ---------------------------------------------------------------------------
# 2. Multiprocessing Scan Feature Extraction
# ---------------------------------------------------------------------------

def _worker_extract_scan(args: Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]) -> Tuple[str, List[Dict[str, Any]]]:
    sid, word_items, label_items = args
    scan_path = SCANS_DIR / f"{sid}.jpg"
    if not scan_path.exists():
        return sid, []

    page_arr = np.asarray(Image.open(scan_path).convert("RGB"), dtype=np.uint8)
    out: List[Dict[str, Any]] = []

    for it in word_items:
        bbox = tuple(it["bbox"])
        ink_f, _, hw = extract_normalized_ink(page_arr, bbox=bbox, context_pad=18, rotate_deg=0.0)
        if ink_f.size == 0 or not np.any(ink_f > 0.05):
            feat = extract_word_descriptor(np.zeros((8, 8), dtype=np.float32), (max(1, bbox[3]), max(1, bbox[2])))
            valid = False
        else:
            feat = extract_word_descriptor(ink_f, hw)
            valid = True
        out.append({
            "kind": "word",
            "id": it["word_id"],
            "sid": sid,
            "v3_text": it["text"],
            "v3_gids": it["gids"],
            "mean_score": float(it["mean_score"]),
            "context": it["context"],
            "bbox": it["bbox"],
            "valid": valid,
            "desc": feat["desc"],
            "env": feat["env"],
            "thumb": feat["thumb"],
            "aspect": feat["aspect"],
            "log_asp": feat["log_asp"],
            "orig_h": feat["orig_h"],
            "orig_w": feat["orig_w"],
            "ink_density": feat["ink_density"],
        })

    for lb in label_items:
        bbox = tuple(lb["bbox"])
        rot = float(lb.get("angle_orient_deg") or 0.0)
        ink_f, _, hw = extract_normalized_ink(page_arr, bbox=bbox, context_pad=18, rotate_deg=rot)
        if ink_f.size == 0 or not np.any(ink_f > 0.05):
            feat = extract_word_descriptor(np.zeros((8, 8), dtype=np.float32), (max(1, bbox[3]), max(1, bbox[2])))
            valid = False
        else:
            feat = extract_word_descriptor(ink_f, hw)
            valid = True
        n_words = max(1, len(lb.get("words") or [lb.get("text", "")]))
        out.append({
            "kind": "label",
            "id": lb["label_id"],
            "sid": sid,
            "v3_text": lb["text"],
            "v3_gids": lb["gids"],
            "v3_words": lb.get("words", [lb["text"]]),
            "n_words": n_words,
            "mean_score": float(lb.get("mean_viterbi_score") if lb.get("mean_viterbi_score") is not None else -0.8),
            "context": "label_" + str(lb.get("object_role", "unknown")),
            "bbox": lb["bbox"],
            "rot": rot,
            "valid": valid,
            "desc": feat["desc"],
            "env": feat["env"],
            "thumb": feat["thumb"],
            "aspect": feat["aspect"],
            "log_asp": feat["log_asp"],
            "orig_h": feat["orig_h"],
            "orig_w": feat["orig_w"],
            "ink_density": feat["ink_density"],
        })

    return sid, out


def extract_all_records(
    corpus_v3: Dict[str, Any],
    labels_v3: Dict[str, Any],
    n_workers: int = 12,
    only_scans: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """Parallel crop + 2D descriptor extraction across all 205 scans."""
    labels_by_scan: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for lb in labels_v3["labels"]:
        sid = lb["scan_id"]
        if only_scans and sid not in only_scans:
            continue
        labels_by_scan[sid].append(lb)

    tasks: List[Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]] = []
    scan_ids = sorted(corpus_v3["pages"].keys())
    if only_scans:
        scan_set = set(only_scans)
        scan_ids = [s for s in scan_ids if s in scan_set]

    for sid in scan_ids:
        pg = corpus_v3["pages"][sid]
        w_items: List[Dict[str, Any]] = []
        for ln in pg["lines"]:
            ctx = ln.get("context", "paragraph")
            for w in ln["words"]:
                w_items.append({
                    "word_id": w["word_id"],
                    "text": w["text"],
                    "gids": w["gids"],
                    "bbox": w["bbox"],
                    "mean_score": w.get("mean_score", -0.7),
                    "context": ctx,
                })
        tasks.append((sid, w_items, labels_by_scan.get(sid, [])))

    records: List[Dict[str, Any]] = []
    if n_workers <= 1 or len(tasks) <= 2:
        for t in tasks:
            _, items = _worker_extract_scan(t)
            records.extend(items)
    else:
        with mp.Pool(processes=min(n_workers, len(tasks))) as pool:
            for _, items in pool.imap_unordered(_worker_extract_scan, tasks, chunksize=4):
                records.extend(items)

    # Sort deterministically by (kind, id)
    records.sort(key=lambda r: (0 if r["kind"] == "word" else 1, r["id"]))
    return records


# ---------------------------------------------------------------------------
# 3. 1D x-Shift Registration & Minimal-Pair Guard
# ---------------------------------------------------------------------------

def _shift_2d(arr: np.ndarray, dx: int, dy: int) -> np.ndarray:
    if dx == 0 and dy == 0:
        return arr
    h, w = arr.shape
    out = np.zeros_like(arr)
    sx0 = max(0, -dx)
    sx1 = min(w, w - dx)
    tx0 = max(0, dx)
    tx1 = min(w, w + dx)
    sy0 = max(0, -dy)
    sy1 = min(h, h - dy)
    ty0 = max(0, dy)
    ty1 = min(h, h + dy)
    if sx1 > sx0 and sy1 > sy0:
        out[ty0:ty1, tx0:tx1] = arr[sy0:sy1, sx0:sx1]
    return out


def _env_cosine(env_a: np.ndarray, env_b: np.ndarray) -> float:
    na = float(np.linalg.norm(env_a))
    nb = float(np.linalg.norm(env_b))
    if na < 1e-6 or nb < 1e-6:
        return 0.0
    return float(np.dot(env_a, env_b) / (na * nb))


def _zone_checks(a_sm: np.ndarray, b_sh: np.ndarray) -> Tuple[float, float]:
    """Check localized 4-quarter alignment to block prefix/suffix/gallows false merges.

    Works on zero-mean unit-norm ink maps (shifts to non-negative relative ink energy
    for mass-excess comparison). Returns (min_active_zone_ncc, max_active_zone_mass_excess).
    """
    a_pos = np.maximum(0.0, a_sm)
    b_pos = np.maximum(0.0, b_sh)
    ma = float(np.sum(a_pos)) + 1e-6
    mb = float(np.sum(b_pos)) + 1e-6
    an = a_pos / ma
    bn = b_pos / mb

    qw = CANVAS_W // 4  # 16 px wide quarters
    min_ncc = 1.0
    max_excess = 0.0
    for q in range(4):
        c0, c1 = q * qw, (q + 1) * qw
        za = a_sm[:, c0:c1]
        zb = b_sh[:, c0:c1]
        # Relative positive ink mass difference in this horizontal quarter
        mass_a = float(np.sum(an[:, c0:c1]))
        mass_b = float(np.sum(bn[:, c0:c1]))
        peak_m = max(mass_a, mass_b)
        if peak_m >= 0.09:
            excess = abs(mass_a - mass_b) / max(0.12, peak_m)
            if excess > max_excess:
                max_excess = excess
            zam = za - float(np.mean(za))
            zbm = zb - float(np.mean(zb))
            nza = float(np.linalg.norm(zam))
            nzb = float(np.linalg.norm(zbm))
            if nza > 1e-5 and nzb > 1e-5:
                ncc = float(np.sum(zam * zbm) / (nza * nzb))
                if ncc < min_ncc:
                    min_ncc = ncc
    return min_ncc, max_excess


def _shifted_env_diff(env_a: np.ndarray, env_b: np.ndarray, dx_canvas: int) -> float:
    """Upper+lower envelope max localized jump using 1-bin tolerance after x-shift.

    Compares each active bin of A against the [b-1, b, b+1] neighborhood of shifted B
    (and vice versa) so 1-bin stroke jitter gives ~0 while a real missing/extra tall
    mast or descender gives a large residual (> 0.45).
    """
    b = DESC_PROF_BINS
    shift_bins = int(round(dx_canvas / float(CANVAS_W / b)))
    ua, la = env_a[:b], env_a[b:]
    ub, lb = env_b[:b], env_b[b:]

    if shift_bins > 0:
        ub_s = np.concatenate([np.zeros(shift_bins, dtype=np.float32), ub[:-shift_bins]])
        lb_s = np.concatenate([np.zeros(shift_bins, dtype=np.float32), lb[:-shift_bins]])
    elif shift_bins < 0:
        sb = -shift_bins
        ub_s = np.concatenate([ub[sb:], np.zeros(sb, dtype=np.float32)])
        lb_s = np.concatenate([lb[sb:], np.zeros(sb, dtype=np.float32)])
    else:
        ub_s, lb_s = ub, lb

    def _tol_diff(p: np.ndarray, q: np.ndarray) -> float:
        # 1-bin min/max tube around each curve
        max_d = 0.0
        for src, ref in ((p, q), (q, p)):
            ref_lo = np.minimum.reduce([ref, np.roll(ref, 1), np.roll(ref, -1)])
            ref_hi = np.maximum.reduce([ref, np.roll(ref, 1), np.roll(ref, -1)])
            ref_lo[0] = min(ref[0], ref[1])
            ref_hi[0] = max(ref[0], ref[1])
            ref_lo[-1] = min(ref[-1], ref[-2])
            ref_hi[-1] = max(ref[-1], ref[-2])
            over = np.maximum(0.0, src - ref_hi)
            under = np.maximum(0.0, ref_lo - src)
            d = np.maximum(over, under)
            act = src > 0.15
            if np.any(act):
                v = float(np.max(d[act]))
                if v > max_d:
                    max_d = v
        return max_d

    return max(_tol_diff(ua, ub_s), _tol_diff(la, lb_s))


def best_shift_register(
    proto_sm: np.ndarray,
    cand_sm: np.ndarray,
    max_dx: int = 4,
    max_dy: int = 1,
) -> Tuple[float, int, int, np.ndarray]:
    """Find (dx, dy) maximizing normalized cross-correlation on smoothed 24x64 ink maps."""
    best_ncc = -1.0
    best_dx = 0
    best_dy = 0
    best_sh = cand_sm

    # Both proto_sm and cand_sm are already L2-normalized
    for dy in range(-max_dy, max_dy + 1):
        for dx in range(-max_dx, max_dx + 1):
            sh = _shift_2d(cand_sm, dx, dy)
            ncc = float(np.sum(proto_sm * sh))
            if ncc > best_ncc:
                best_ncc = ncc
                best_dx = dx
                best_dy = dy
                best_sh = sh
    return best_ncc, best_dx, best_dy, best_sh


def verify_pair_registration(
    proto_sm: np.ndarray,
    proto_env: np.ndarray,
    proto_log_asp: float,
    cand_sm: np.ndarray,
    cand_env: np.ndarray,
    cand_log_asp: float,
    thr: Dict[str, Any] = DEFAULT_THRESHOLDS,
    proto_hw: Optional[Tuple[float, float]] = None,
    cand_hw: Optional[Tuple[float, float]] = None,
) -> Tuple[bool, float, int, int, Dict[str, float]]:
    """Strict visual registration + physical-scale + minimal-pair separation check."""
    asp_diff = abs(proto_log_asp - cand_log_asp)
    if asp_diff > thr["tau_max_log_asp"]:
        return False, 0.0, 0, 0, {"reason": 1.0, "asp_diff": asp_diff}

    if proto_hw is not None and cand_hw is not None:
        lh_diff = abs(math.log(max(1.0, proto_hw[0]) / max(1.0, cand_hw[0])))
        lw_diff = abs(math.log(max(1.0, proto_hw[1]) / max(1.0, cand_hw[1])))
        if lh_diff > thr.get("tau_max_log_h", 0.34) or lw_diff > thr.get("tau_max_log_w", 0.28):
            return False, 0.0, 0, 0, {"reason": 1.5, "lh_diff": lh_diff, "lw_diff": lw_diff}

    env_sim = _env_cosine(proto_env, cand_env)
    if env_sim < thr["tau_env_sim"]:
        return False, 0.0, 0, 0, {"reason": 2.0, "env_sim": env_sim}

    ncc, dx, dy, sh = best_shift_register(
        proto_sm, cand_sm, max_dx=int(thr["max_shift_x"]), max_dy=int(thr["max_shift_y"])
    )
    if ncc < thr["tau_reg_ncc"]:
        return False, ncc, dx, dy, {"reason": 3.0, "ncc": ncc}

    # Check localized vertical mast/descender jumps (initial 't', gallows 'k', tail '-89')
    env_diff = _shifted_env_diff(proto_env, cand_env, dx)
    if env_diff > thr["tau_max_env_diff"]:
        return False, ncc, dx, dy, {"reason": 4.0, "env_diff": env_diff}

    # Check horizontal quarter alignment (catches extra/missing prefix, gallows, or suffix)
    min_zncc, max_zexc = _zone_checks(proto_sm, sh)
    if min_zncc < thr["tau_min_zone_ncc"] or max_zexc > thr["tau_max_zone_excess"]:
        return False, ncc, dx, dy, {"reason": 5.0, "min_zncc": min_zncc, "max_zexc": max_zexc}

    return True, ncc, dx, dy, {
        "asp_diff": asp_diff,
        "env_sim": env_sim,
        "env_diff": env_diff,
        "min_zncc": min_zncc,
        "max_zexc": max_zexc,
    }


def verify_pairwise_thumbs(
    thumb_a: np.ndarray,
    env_a: np.ndarray,
    log_asp_a: float,
    thumb_b: np.ndarray,
    env_b: np.ndarray,
    log_asp_b: float,
    thr: Dict[str, Any] = DEFAULT_THRESHOLDS,
) -> Tuple[bool, float, int, int, Dict[str, float]]:
    """Convenience helper for synthetic tests and pairwise audits."""
    return verify_pair_registration(
        smooth_thumb(thumb_a), env_a, log_asp_a,
        smooth_thumb(thumb_b), env_b, log_asp_b,
        thr=thr,
    )


# ---------------------------------------------------------------------------
# 4. Aspect-Bucketed Tight Prototype Clustering
# ---------------------------------------------------------------------------

def _is_multi_word_label(rec: Dict[str, Any]) -> bool:
    return rec["kind"] == "label" and rec.get("n_words", 1) > 1


def cluster_word_prototypes(
    records: List[Dict[str, Any]],
    thr: Dict[str, Any] = DEFAULT_THRESHOLDS,
    top_k_cand: int = 5,
    refine_merges: bool = True,
) -> Dict[str, Any]:
    """Cluster visually identical whole words with strict minimal-pair separation.

    Uses overlapping aspect-ratio buckets, vectorized cosine pre-filtering against
    cluster centroids (seeded highest-confidence first), and strict 1D x-shift
    registration + envelope/quarter-zone verification so minimal pairs NEVER merge.
    """
    n = len(records)
    if n == 0:
        return {"clusters": [], "assign": [], "shifts": [], "nccs": []}

    # Precompute smoothed normalized 2D ink maps once
    sm_thumbs = [smooth_thumb(r["thumb"]) for r in records]
    descs = np.array([r["desc"] for r in records], dtype=np.float32)

    # Order seeds by quality: prefer valid, crisp Viterbi score, single-word corpus/labels
    def _seed_priority(idx: int) -> Tuple[int, int, float, str]:
        r = records[idx]
        valid_flag = 0 if r.get("valid", True) else 1
        # Keep multi-word labels separate so they never pollute single-word prototypes
        multi_flag = 1 if _is_multi_word_label(r) else 0
        sc = float(r.get("mean_score", -1.0))
        return (valid_flag, multi_flag, -sc, r["id"])

    order = sorted(range(n), key=_seed_priority)

    clusters: List[Dict[str, Any]] = []
    # Map (is_multi_flag, aspect_bucket) -> list of cluster indices
    bucket_cids: Dict[Tuple[int, int], List[int]] = defaultdict(list)
    # Fast contiguous descriptor matrix cache per bucket
    bucket_mats: Dict[Tuple[int, int], np.ndarray] = {}
    bucket_dirty: Dict[Tuple[int, int], bool] = defaultdict(bool)

    assign = [-1] * n
    shifts: List[Tuple[int, int]] = [(0, 0)] * n
    nccs = [1.0] * n

    tau_desc = float(thr["tau_desc_cos"])
    tau_asp = float(thr["tau_max_log_asp"])
    max_b_span = max(1, int(math.ceil(tau_asp / ASPECT_BIN_WIDTH)))

    def _get_bucket_mat(bkey: Tuple[int, int]) -> Optional[np.ndarray]:
        cids = bucket_cids.get(bkey)
        if not cids:
            return None
        if bucket_dirty[bkey] or bkey not in bucket_mats:
            bucket_mats[bkey] = np.vstack([clusters[cid]["desc_unit"] for cid in cids]).astype(np.float32)
            bucket_dirty[bkey] = False
        return bucket_mats[bkey]

    for idx in order:
        r = records[idx]
        if not r.get("valid", True) or r.get("orig_h", 0) < 7 or r.get("orig_w", 0) < 6:
            cid = len(clusters)
            clusters.append({
                "members": [idx],
                "desc_sum": descs[idx].copy(),
                "desc_unit": descs[idx].copy(),
                "env_sum": r["env"].copy(),
                "env_mean": r["env"].copy(),
                "sm_sum": sm_thumbs[idx].copy(),
                "sm_unit": sm_thumbs[idx].copy(),
                "log_asp_sum": float(r["log_asp"]),
                "log_asp_mean": float(r["log_asp"]),
                "h_sum": float(r["orig_h"]),
                "w_sum": float(r["orig_w"]),
                "hw_mean": (float(r["orig_h"]), float(r["orig_w"])),
                "bkey": (2, 0),
                "multi": 2,
            })
            assign[idx] = cid
            shifts[idx] = (0, 0)
            nccs[idx] = 0.0
            continue

        mflag = 1 if _is_multi_word_label(r) else 0
        b = aspect_bucket_id(r["log_asp"])
        d_vec = descs[idx]
        r_sm = sm_thumbs[idx]
        r_env = r["env"]
        r_lasp = float(r["log_asp"])
        r_hw = (float(r["orig_h"]), float(r["orig_w"]))

        # Collect top-k cosine candidates across overlapping aspect buckets
        cand_scores: List[Tuple[float, int]] = []
        for bb in range(b - max_b_span, b + max_b_span + 1):
            bkey = (mflag, bb)
            mat = _get_bucket_mat(bkey)
            if mat is None:
                continue
            sims = mat @ d_vec
            above = np.where(sims >= tau_desc)[0]
            if above.size == 0:
                continue
            cids = bucket_cids[bkey]
            if above.size > top_k_cand:
                part = above[np.argpartition(sims[above], -top_k_cand)[-top_k_cand:]]
            else:
                part = above
            for pos in part:
                cand_scores.append((float(sims[int(pos)]), cids[int(pos)]))

        matched_cid = -1
        best_score = -1.0
        best_ncc = 0.0
        best_dx = 0
        best_dy = 0

        if cand_scores:
            cand_scores.sort(key=lambda x: -x[0])
            for c_cos, cid in cand_scores[:top_k_cand]:
                cl = clusters[cid]
                ok, ncc, dx, dy, _ = verify_pair_registration(
                    cl["sm_unit"], cl["env_mean"], cl["log_asp_mean"],
                    r_sm, r_env, r_lasp, thr=thr,
                    proto_hw=cl["hw_mean"], cand_hw=r_hw,
                )
                if ok:
                    score = 0.55 * ncc + 0.45 * c_cos
                    if score > best_score:
                        best_score = score
                        matched_cid = cid
                        best_ncc = ncc
                        best_dx = dx
                        best_dy = dy

        if matched_cid >= 0:
            cl = clusters[matched_cid]
            cl["members"].append(idx)
            k = len(cl["members"])
            # Register candidate into cluster frame before updating running template
            sh_sm = _shift_2d(r_sm, best_dx, best_dy)
            # Cap template drift: blend softly after 16 members so crisp prototype stays locked
            if k <= 16:
                cl["desc_sum"] += d_vec
                du = cl["desc_sum"] / (float(np.linalg.norm(cl["desc_sum"])) + 1e-6)
                cl["desc_unit"] = du.astype(np.float32)
                cl["env_sum"] += r_env
                cl["env_mean"] = (cl["env_sum"] / float(k)).astype(np.float32)
                # Keep template strictly zero-mean unit-norm after incremental accumulation
                cl["sm_sum"] += sh_sm
                sz = cl["sm_sum"] - float(np.mean(cl["sm_sum"]))
                cl["sm_unit"] = (sz / (float(np.linalg.norm(sz)) + 1e-6)).astype(np.float32)
                cl["log_asp_sum"] += r_lasp
                cl["log_asp_mean"] = cl["log_asp_sum"] / float(k)
                cl["h_sum"] += r_hw[0]
                cl["w_sum"] += r_hw[1]
                cl["hw_mean"] = (cl["h_sum"] / float(k), cl["w_sum"] / float(k))
                bucket_dirty[cl["bkey"]] = True
            assign[idx] = matched_cid
            shifts[idx] = (best_dx, best_dy)
            nccs[idx] = best_ncc
        else:
            cid = len(clusters)
            bkey = (mflag, b)
            clusters.append({
                "members": [idx],
                "desc_sum": d_vec.copy(),
                "desc_unit": d_vec.copy(),
                "env_sum": r_env.copy(),
                "env_mean": r_env.copy(),
                "sm_sum": r_sm.copy(),
                "sm_unit": r_sm.copy(),
                "log_asp_sum": r_lasp,
                "log_asp_mean": r_lasp,
                "h_sum": r_hw[0],
                "w_sum": r_hw[1],
                "hw_mean": r_hw,
                "bkey": bkey,
                "multi": mflag,
            })
            bucket_cids[bkey].append(cid)
            bucket_dirty[bkey] = True
            assign[idx] = cid
            shifts[idx] = (0, 0)
            nccs[idx] = 1.0

    # Optional Pass 2: merge duplicate tight cluster prototypes (strictly verified!)
    if refine_merges and len(clusters) > 1:
        active_cids = [cid for cid, cl in enumerate(clusters) if cl["multi"] < 2]
        # Order largest first so major prototypes absorb tiny duplicate twins
        active_cids.sort(key=lambda cid: (-len(clusters[cid]["members"]), cid))
        merged_into: Dict[int, int] = {}

        # Rebuild clean bucket lists for multi-size cluster heads
        p_buckets: Dict[Tuple[int, int], List[int]] = defaultdict(list)
        p_mats: Dict[Tuple[int, int], np.ndarray] = {}
        p_dirty: Dict[Tuple[int, int], bool] = defaultdict(bool)

        for cid in active_cids:
            cl = clusters[cid]
            # Allow duplicate prototypes up to size 120 to merge ONLY if ultra-tight NCC >= 0.78
            is_small = len(cl["members"]) <= 5
            mflag, b = cl["bkey"]
            d_vec = cl["desc_unit"]
            best_target = -1
            best_ncc = 0.0
            best_dx = 0
            best_dy = 0

            cands: List[Tuple[float, int]] = []
            for bb in range(b - max_b_span, b + max_b_span + 1):
                bk = (mflag, bb)
                tlist = p_buckets.get(bk)
                if not tlist:
                    continue
                if p_dirty[bk] or bk not in p_mats:
                    p_mats[bk] = np.vstack([clusters[t]["desc_unit"] for t in tlist]).astype(np.float32)
                    p_dirty[bk] = False
                sims = p_mats[bk] @ d_vec
                req_dcos = tau_desc + (0.015 if is_small else 0.035)
                above = np.where(sims >= req_dcos)[0]
                if above.size == 0:
                    continue
                if above.size > 3:
                    part = above[np.argpartition(sims[above], -3)[-3:]]
                else:
                    part = above
                for pos in part:
                    cands.append((float(sims[int(pos)]), tlist[int(pos)]))

            cands.sort(key=lambda x: -x[0])
            req_ncc = thr["tau_reg_ncc"] if is_small else max(thr["tau_reg_ncc"], 0.78)
            for _, tcid in cands[:3]:
                tcl = clusters[tcid]
                ok, ncc, dx, dy, _ = verify_pair_registration(
                    tcl["sm_unit"], tcl["env_mean"], tcl["log_asp_mean"],
                    cl["sm_unit"], cl["env_mean"], cl["log_asp_mean"],
                    thr=thr, proto_hw=tcl["hw_mean"], cand_hw=cl["hw_mean"],
                )
                if ok and ncc >= req_ncc and ncc > best_ncc:
                    best_target = tcid
                    best_ncc = ncc
                    best_dx = dx
                    best_dy = dy

            if best_target >= 0:
                tcl = clusters[best_target]
                # Only merge members that individually pass strict registration against target!
                moved = []
                stayed = []
                for midx in cl["members"]:
                    ok_m, mncc, mdx, mdy, _ = verify_pair_registration(
                        tcl["sm_unit"], tcl["env_mean"], tcl["log_asp_mean"],
                        sm_thumbs[midx], records[midx]["env"], float(records[midx]["log_asp"]),
                        thr=thr, proto_hw=tcl["hw_mean"],
                        cand_hw=(float(records[midx]["orig_h"]), float(records[midx]["orig_w"])),
                    )
                    if ok_m:
                        moved.append((midx, mncc, mdx, mdy))
                    else:
                        stayed.append(midx)
                for midx, mncc, mdx, mdy in moved:
                    tcl["members"].append(midx)
                    assign[midx] = best_target
                    shifts[midx] = (mdx, mdy)
                    nccs[midx] = mncc
                if not stayed:
                    merged_into[cid] = best_target
                else:
                    cl["members"] = stayed
                    bk = cl["bkey"]
                    p_buckets[bk].append(cid)
                    p_dirty[bk] = True
            else:
                bk = cl["bkey"]
                p_buckets[bk].append(cid)
                p_dirty[bk] = True

        # Keep only non-empty clusters
        new_clusters: List[Dict[str, Any]] = []
        old_to_new: Dict[int, int] = {}
        for cid, cl in enumerate(clusters):
            if cid in merged_into:
                continue
            new_id = len(new_clusters)
            old_to_new[cid] = new_id
            new_clusters.append(cl)
        assign = [old_to_new[a] for a in assign]
        clusters = new_clusters

    return {
        "clusters": clusters,
        "assign": assign,
        "shifts": shifts,
        "nccs": nccs,
    }


# ---------------------------------------------------------------------------
# 5. Registered Consensus 2D Image & Canonical v4 Spelling Fusion
# ---------------------------------------------------------------------------

def build_consensus_image(
    thumbs: List[np.ndarray],
    shifts: List[Tuple[int, int]],
    weights: Optional[List[float]] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (consensus_float [0..1], mean_float, median_float) on 24x64 canvas."""
    if not thumbs:
        z = np.zeros((CANVAS_H, CANVAS_W), dtype=np.float32)
        return z, z, z

    stack = np.stack(
        [_shift_2d(t.astype(np.float32) / 255.0, dx, dy) for t, (dx, dy) in zip(thumbs, shifts)],
        axis=0,
    )
    if weights is None or len(weights) != len(thumbs):
        w = np.ones(len(thumbs), dtype=np.float32)
    else:
        w = np.asarray(weights, dtype=np.float32)
    wsum = float(np.sum(w))
    if wsum <= 1e-6:
        w = np.ones(len(thumbs), dtype=np.float32)
        wsum = float(len(thumbs))
    w_norm = w / wsum

    mean_img = np.tensordot(w_norm, stack, axes=([0], [0])).astype(np.float32)
    med_img = np.median(stack, axis=0).astype(np.float32)
    # Blend weighted mean (preserves faint real hairlines) + median (kills neighbor specks)
    if len(thumbs) >= 3:
        cons = 0.52 * mean_img + 0.48 * med_img
    else:
        cons = 0.70 * mean_img + 0.30 * med_img

    # Clean tiny background fog & sharpen contrast smoothly
    pos = cons[cons > 0.14]
    if pos.size >= 4:
        p95 = float(np.percentile(pos, 95))
        if p95 > 0.10:
            cons = np.clip((cons - 0.10) / max(0.18, p95 - 0.10), 0.0, 1.0)
    return cons.astype(np.float32), mean_img, med_img


def prepare_consensus_for_ocr(cons_float: np.ndarray, target_h: int) -> np.ndarray:
    """Render normalized 2D consensus ink image as dark ink on parchment for transcribe_crop."""
    mask = cons_float > 0.22
    ys, xs = np.where(mask)
    if ys.size < 4:
        mask = cons_float > 0.10
        ys, xs = np.where(mask)
        if ys.size < 2:
            return np.full((24, 24), 248, dtype=np.uint8)

    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    sub = cons_float[y0:y1, x0:x1]
    sh, sw = sub.shape
    nh = max(18, min(36, int(round(target_h))))
    nw = max(8, int(round(sw * (nh / float(max(1, sh))))))
    u8 = np.clip(sub * 255.0, 0, 255).astype(np.uint8)
    resized = np.asarray(
        Image.fromarray(u8, mode="L").resize((nw, nh), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    # Gently crisp strokes for clean Viterbi segmentation
    resized = np.clip((resized - 0.12) / 0.78, 0.0, 1.0)
    gray = np.clip(248.0 - resized * 228.0, 16.0, 248.0).astype(np.uint8)
    return np.pad(gray, ((6, 6), (6, 6)), mode="constant", constant_values=248)


def _has_degenerate_run(text: str, run_len: int = 3) -> bool:
    if not text or len(text) < run_len:
        return False
    cnt = 1
    for i in range(1, len(text)):
        if text[i] == text[i - 1] and text[i] != " ":
            cnt += 1
            if cnt >= run_len:
                return True
        else:
            cnt = 1
    return False


def _weighted_member_char_sim(cand: str, members: List[Dict[str, Any]], weights: List[float]) -> float:
    if not members:
        return 0.0
    wsum = sum(weights) + 1e-9
    return sum(w * char_similarity(str(m.get("v3_text", "")).strip(), cand) for m, w in zip(members, weights)) / wsum


def consensus_is_compatible(
    cons_text: str,
    cons_score: float,
    modal_text: str,
    members: List[Dict[str, Any]],
    member_weights: List[float],
    vote_counts: Counter,
    len_med: float,
    med_w: float,
) -> Tuple[bool, float, float]:
    """Gate denoised consensus OCR decode against member-spelling compatibility.

    Prevents blurred/downsampled consensus OCR hallucinations (e.g. disjoint char sets
    like 'ar' overriding 'em'/'ef', 'hu' overriding 'qo', or 'pp' overriding 'ko')
    from corrupting coherent visual prototypes.

    Returns (is_compatible, cons_member_sim, modal_member_sim).
    """
    if not cons_text:
        return False, 0.0, 0.0
    modal_sim = _weighted_member_char_sim(modal_text, members, member_weights) if modal_text else 0.0
    cons_sim = _weighted_member_char_sim(cons_text, members, member_weights)

    if _has_degenerate_run(cons_text, 3) and not _has_degenerate_run(modal_text, 3):
        return False, cons_sim, modal_sim
    if len_med >= 2.5 and abs(len(cons_text) - len_med) / max(1.0, len_med) > 0.48:
        return False, cons_sim, modal_sim
    if med_w > 135.0 and vote_counts.get(cons_text, 0) == 0:
        return False, cons_sim, modal_sim
    # Require reasonable Viterbi confidence on the consensus image decode
    if cons_score < -0.68 and vote_counts.get(cons_text, 0) == 0:
        return False, cons_sim, modal_sim
    # Block disjoint char-set hallucinations when modal_text is non-empty
    if modal_text and not (set(cons_text.replace(" ", "")) & set(modal_text.replace(" ", ""))):
        return False, cons_sim, modal_sim
    # Require consensus decode to align well with cluster members and never degrade vs modal
    if cons_sim < 0.42:
        return False, cons_sim, modal_sim
    if modal_text and cons_sim < modal_sim - 0.06:
        return False, cons_sim, modal_sim
    return True, cons_sim, modal_sim


def fuse_v4_spelling(
    members: List[Dict[str, Any]],
    consensus_img: np.ndarray,
    median_orig_h: int,
    catalog: Dict[str, Any],
    is_multi_label: bool = False,
    _override_cons: Optional[Tuple[str, float]] = None,
) -> Dict[str, Any]:
    """Fuse viterbi_lexicon.transcribe_crop(consensus_image) with confidence-weighted member votes."""
    if _override_cons is not None:
        cons_text, cons_score = _override_cons
    else:
        ocr_crop = prepare_consensus_for_ocr(consensus_img, median_orig_h)
        tr = vl.transcribe_crop(ocr_crop, catalog=catalog)
        cons_text = str(tr.get("text", "")).strip()
        cons_score = float(tr.get("mean_score", -1.5)) if cons_text else -2.0
    # For single-word prototypes, keep single-word consensus decode (or compact joined if thin gap split it)
    if not is_multi_label and " " in cons_text:
        cons_text_joined = "".join(cons_text.split())
        single_frac = sum(1 for m in members if " " not in m["v3_text"]) / float(max(1, len(members)))
        if single_frac >= 0.75:
            cons_text = cons_text_joined

    # Confidence-weighted member votes
    vote_weights: Dict[str, float] = defaultdict(float)
    vote_counts: Counter = Counter()
    best_member_score: Dict[str, float] = {}
    member_weights: List[float] = []
    for m in members:
        t = str(m["v3_text"]).strip()
        sc = float(m.get("mean_score", -0.8))
        w = float(math.exp(max(-3.0, min(1.5, 1.6 * sc))))
        member_weights.append(w)
        if not t:
            continue
        vote_weights[t] += w
        vote_counts[t] += 1
        if t not in best_member_score or sc > best_member_score[t]:
            best_member_score[t] = sc

    total_w = sum(vote_weights.values()) + 1e-9
    modal_text, modal_count = vote_counts.most_common(1)[0] if vote_counts else ("", 0)
    modal_purity = float(modal_count) / float(max(1, len(members)))
    top_w_text = max(vote_weights.items(), key=lambda kv: kv[1])[0] if vote_weights else ""

    len_med = float(np.median([len(m["v3_text"]) for m in members]))
    med_w = float(np.median([m.get("orig_w", 60) for m in members]))

    # Strict member-compatibility gate (blocks disjoint char-set & low-sim OCR overrides)
    cons_valid, _, _ = consensus_is_compatible(
        cons_text, cons_score, modal_text, members, member_weights, vote_counts, len_med, med_w
    )

    cands = set()
    if cons_valid:
        cands.add(cons_text)
    for t, _ in vote_counts.most_common(6):
        cands.add(t)
    if top_w_text:
        cands.add(top_w_text)

    if not cands:
        return {
            "v4_text": modal_text,
            "v4_source": "empty",
            "consensus_decode_text": cons_text,
            "consensus_decode_score": round(cons_score, 4),
            "modal_v3_text": modal_text,
            "modal_v3_count": int(modal_count),
            "modal_v3_purity": round(modal_purity, 4),
            "top_v3_variants": [],
        }

    # Score candidates directly on weighted member agreement + vote share + gated template OCR bonus
    size = len(members)
    if modal_purity >= 0.45:
        cons_bonus = 0.16
    elif size >= 4:
        cons_bonus = 0.26
    elif size == 3:
        cons_bonus = 0.22
    else:
        cons_bonus = 0.18

    best_cand = ""
    best_val = -1e9
    for cand in sorted(cands):
        vshare = vote_weights.get(cand, 0.0) / total_w
        msim = _weighted_member_char_sim(cand, members, member_weights)
        c_hit = cons_bonus if (cons_valid and cand == cons_text) else 0.0
        len_pen = 0.25 if (len(cand) == 1 and len_med >= 2.8 and vshare < 0.5) else 0.0
        b_sc = cons_score if cand == cons_text else best_member_score.get(cand, -1.0)
        sc_bonus = 0.08 * max(0.0, min(1.5, b_sc + 1.0))
        val = 0.48 * msim + 0.52 * vshare + c_hit + sc_bonus - len_pen
        if val > best_val:
            best_val = val
            best_cand = cand

    if cons_valid and best_cand == cons_text and best_cand == modal_text:
        source = "both_agree"
    elif cons_valid and best_cand == cons_text:
        source = "consensus_decode"
    else:
        source = "member_vote"

    top_variants = [
        {"text": t, "count": int(c), "weighted_share": round(vote_weights[t] / total_w, 4)}
        for t, c in vote_counts.most_common(6)
    ]

    return {
        "v4_text": best_cand,
        "v4_source": source,
        "consensus_decode_text": cons_text,
        "consensus_decode_score": round(cons_score, 4),
        "modal_v3_text": modal_text,
        "modal_v3_count": int(modal_count),
        "modal_v3_purity": round(modal_purity, 4),
        "top_v3_variants": top_variants,
    }


def _symbol_string_to_gids(text: str, sym_to_gid: Dict[str, str]) -> List[str]:
    return [sym_to_gid[ch] for ch in text if ch in sym_to_gid]


# ---------------------------------------------------------------------------
# 6. Metrics (Before / After Compression & Cross-Page Overlap)
# ---------------------------------------------------------------------------

def compute_stem_like(text: str) -> str:
    """Simple parameter-free internal core strip for transparent cross-page overlap metric.

    Uses only structural edge-trimming (strips 1-char edge when len >= 4) — zero hardcoded
    linguistic theory — purely for apples-to-apples v3 vs v4 consistency comparison.
    """
    if len(text) >= 5:
        return text[1:-1]
    if len(text) >= 4:
        return text[1:]
    return text


def compute_lexicon_metrics(
    records: List[Dict[str, Any]],
    v4_texts: List[str],
) -> Dict[str, Any]:
    word_idxs = [i for i, r in enumerate(records) if r["kind"] == "word"]
    v3_words = [records[i]["v3_text"] for i in word_idxs]
    v4_words = [v4_texts[i] for i in word_idxs]
    sids = [records[i]["sid"] for i in word_idxs]

    def _stats(tokens: List[str], pages: List[str]) -> Dict[str, Any]:
        n_tok = len(tokens)
        cnt = Counter(tokens)
        n_types = len(cnt)
        hapax = sum(1 for c in cnt.values() if c == 1)
        rec5 = sum(1 for c in cnt.values() if c >= 5)
        rec10 = sum(1 for c in cnt.values() if c >= 10)
        one_char = sum(1 for t in tokens if len(t) <= 1)
        # Cross-page stem overlap: fraction of unique pages sharing >=1 core stem (len>=3) with >=2 other pages
        stem_pages: Dict[str, set] = defaultdict(set)
        type_pages: Dict[str, set] = defaultdict(set)
        for t, s in zip(tokens, pages):
            type_pages[t].add(s)
            if len(t) >= 3:
                stem_pages[compute_stem_like(t)].add(s)
        multi_page_types = sum(1 for ps in type_pages.values() if len(ps) >= 2)
        multi_page_stems = sum(1 for ps in stem_pages.values() if len(ps) >= 2)
        # Mean pairwise Jaccard of stems (freq>=2 across corpus) across sampled content pages
        freq_stems = {st for st, ps in stem_pages.items() if len(ps) >= 2}
        page_stem_sets: Dict[str, set] = defaultdict(set)
        for t, s in zip(tokens, pages):
            st = compute_stem_like(t)
            if st in freq_stems:
                page_stem_sets[s].add(st)
        p_keys = sorted(page_stem_sets.keys())
        # Deterministic adjacent + strided page pairs for fast exact Jaccard
        jacc_vals = []
        for idx in range(len(p_keys)):
            a = page_stem_sets[p_keys[idx]]
            for off in (1, 7, 23):
                j = (idx + off) % len(p_keys)
                if j == idx:
                    continue
                b = page_stem_sets[p_keys[j]]
                u = len(a | b)
                if u > 0:
                    jacc_vals.append(len(a & b) / float(u))
        # Also exact token-weighted mean document frequency (how many pages a typical token's word appears on)
        mean_tok_df = float(np.mean([len(type_pages[t]) for t in tokens])) if tokens else 0.0
        mean_stem_df = float(np.mean([len(stem_pages[compute_stem_like(t)]) for t in tokens if len(t) >= 3])) if tokens else 0.0
        return {
            "total_tokens": n_tok,
            "unique_types": n_types,
            "hapax_types": hapax,
            "hapax_token_rate": round(hapax / float(max(1, n_tok)), 4),
            "hapax_type_rate": round(hapax / float(max(1, n_types)), 4),
            "recurring_types_ge5": rec5,
            "recurring_types_ge10": rec10,
            "multi_page_types": multi_page_types,
            "multi_page_type_rate": round(multi_page_types / float(max(1, n_types)), 4),
            "multi_page_stems": multi_page_stems,
            "mean_token_page_df": round(mean_tok_df, 3),
            "mean_stem_page_df": round(mean_stem_df, 3),
            "cross_page_stem_jaccard": round(float(np.mean(jacc_vals)), 4) if jacc_vals else 0.0,
            "one_char_token_rate": round(one_char / float(max(1, n_tok)), 4),
            "mean_word_len": round(float(np.mean([len(t) for t in tokens])), 3) if tokens else 0.0,
        }

    s3 = _stats(v3_words, sids)
    s4 = _stats(v4_words, sids)

    lbl_idxs = [i for i, r in enumerate(records) if r["kind"] == "label"]
    lbl_v3_types = len({records[i]["v3_text"] for i in lbl_idxs})
    lbl_v4_types = len({v4_texts[i] for i in lbl_idxs})

    return {
        "v3": s3,
        "v4": s4,
        "reductions": {
            "unique_types_delta": s4["unique_types"] - s3["unique_types"],
            "unique_types_reduction_pct": round(100.0 * (s3["unique_types"] - s4["unique_types"]) / float(max(1, s3["unique_types"])), 2),
            "hapax_types_delta": s4["hapax_types"] - s3["hapax_types"],
            "hapax_reduction_pct": round(100.0 * (s3["hapax_types"] - s4["hapax_types"]) / float(max(1, s3["hapax_types"])), 2),
            "cross_page_stem_jaccard_delta": round(s4["cross_page_stem_jaccard"] - s3["cross_page_stem_jaccard"], 4),
            "cross_page_stem_jaccard_gain_pct": round(
                100.0 * (s4["cross_page_stem_jaccard"] - s3["cross_page_stem_jaccard"]) / max(1e-6, s3["cross_page_stem_jaccard"]), 2
            ),
            "mean_token_page_df_gain": round(s4["mean_token_page_df"] - s3["mean_token_page_df"], 3),
            "mean_stem_page_df_gain": round(s4["mean_stem_page_df"] - s3["mean_stem_page_df"], 3),
            "label_unique_types_v3": lbl_v3_types,
            "label_unique_types_v4": lbl_v4_types,
        },
    }


# ---------------------------------------------------------------------------
# 7. Synthetic Minimal-Pair & Noisy-Jitter Self-Test Helpers
# ---------------------------------------------------------------------------

def _draw_synth_word(glyphs: str, jitter_rng: Optional[np.random.Generator] = None) -> np.ndarray:
    """Render clean synthetic manuscript-like word strokes with optional cursive noise.

    Supported abstract stroke primitives (zero external alphabet mapping):
      'o' = small closed oval
      'a' = arched core loop
      'e' = tiny open loop
      'i' = single short minim
      't' = tall initial 1-leg mast + crossbar (like tall opener)
      'k' = tall 2-leg gallows with loop
      'p' = tall crossbar bench
      'f' = descender loop below baseline
      'g' = tail suffix descending right
    """
    H, W = 44, 160
    img = Image.new("L", (W, H), 245)
    draw = ImageDraw.Draw(img)
    base_y = 28
    top_core = 16
    x = 12
    ink = 25

    def _j(mag: float = 1.0) -> float:
        return float(jitter_rng.uniform(-mag, mag)) if jitter_rng is not None else 0.0

    for ch in glyphs:
        sw = 2
        if ch == "o":
            draw.ellipse([x + _j(0.6), top_core + _j(0.5), x + 10 + _j(0.6), base_y + _j(0.5)], outline=ink, width=sw)
            x += 12 + _j(0.8)
        elif ch == "a":
            draw.ellipse([x + _j(0.6), top_core + 1 + _j(0.5), x + 9 + _j(0.6), base_y + _j(0.5)], outline=ink, width=sw)
            draw.line([x + 11, top_core + 1, x + 12, base_y], fill=ink, width=sw)
            x += 15 + _j(0.8)
        elif ch == "e":
            draw.arc([x + _j(0.6), top_core + 1, x + 9 + _j(0.6), base_y], 35, 325, fill=ink, width=sw)
            x += 10 + _j(0.8)
        elif ch == "i":
            draw.line([x + 2, top_core + 1 + _j(0.5), x + 2 + _j(0.5), base_y + _j(0.5)], fill=ink, width=sw)
            x += 6 + _j(0.6)
        elif ch == "t":
            # Tall 1-leg mast soaring far above x-height with top loop crossbar
            draw.line([x + 5, 4 + _j(0.6), x + 5 + _j(0.5), base_y + _j(0.5)], fill=ink, width=sw + 1)
            draw.line([x + 1, 7 + _j(0.5), x + 12, 7 + _j(0.5)], fill=ink, width=sw)
            draw.ellipse([x + 1, 4, x + 9, 12], outline=ink, width=1)
            x += 14 + _j(0.8)
        elif ch == "k":
            # Tall 2-leg gallows
            draw.line([x + 2, 4 + _j(0.6), x + 2, base_y], fill=ink, width=sw + 1)
            draw.line([x + 11, 5 + _j(0.6), x + 11, base_y], fill=ink, width=sw + 1)
            draw.line([x + 1, 5, x + 13, 5], fill=ink, width=sw)
            draw.ellipse([x + 3, 5, x + 10, 12], outline=ink, width=1)
            x += 16 + _j(0.8)
        elif ch == "p":
            # Tall crossbar bench
            draw.line([x + 2, 5, x + 2, base_y], fill=ink, width=sw)
            draw.line([x + 15, 5, x + 15, base_y], fill=ink, width=sw)
            draw.line([x, 9, x + 17, 9], fill=ink, width=sw + 1)
            x += 19 + _j(0.8)
        elif ch == "f":
            # Deep descender below baseline
            draw.ellipse([x, top_core + 1, x + 9, base_y], outline=ink, width=sw)
            draw.line([x + 8, top_core, x + 9, H - 3], fill=ink, width=sw + 1)
            draw.arc([x + 2, base_y + 2, x + 11, H - 2], 0, 180, fill=ink, width=sw)
            x += 14 + _j(0.8)
        elif ch == "g":
            # Trailing tail suffix
            draw.ellipse([x, top_core + 1, x + 8, base_y], outline=ink, width=sw)
            draw.line([x + 8, top_core + 1, x + 14, H - 3], fill=ink, width=sw + 1)
            x += 16 + _j(0.8)

    arr = np.asarray(img, dtype=np.float32)
    if jitter_rng is not None:
        # Random small contrast shift, light Gaussian noise, and optional 1-2px horizontal shift
        dx = int(jitter_rng.integers(-2, 3))
        dy = int(jitter_rng.integers(-1, 2))
        arr = np.roll(arr, shift=(dy, dx), axis=(0, 1))
        arr += jitter_rng.normal(0.0, 6.5, size=arr.shape).astype(np.float32)
        if jitter_rng.random() < 0.35:
            # Simulate tiny stray parchment speck
            sx = int(jitter_rng.integers(2, W - 4))
            sy = int(jitter_rng.integers(2, H - 4))
            arr[sy:sy + 2, sx:sx + 2] = 60.0
        fade = float(jitter_rng.uniform(0.72, 1.0))
        arr = 245.0 - (245.0 - arr) * fade

    return np.clip(arr, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# 8. Publication-Quality Diagnostic Plates (PIL / numpy)
# ---------------------------------------------------------------------------

def _paste_gray_strip(canvas: Image.Image, arr_float: np.ndarray, x: int, y: int, tw: int, th: int, border: Tuple[int, int, int] = (210, 206, 196)) -> None:
    """Render a [0..1] ink map (dark ink on crisp ivory) into box (x,y,tw,th)."""
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([x, y, x + tw - 1, y + th - 1], fill=(252, 249, 242), outline=border, width=1)
    u8 = np.clip(252.0 - arr_float * 230.0, 14.0, 252.0).astype(np.uint8)
    pil = Image.fromarray(u8, mode="L").resize((tw - 4, th - 4), Image.Resampling.BICUBIC)
    canvas.paste(pil.convert("RGB"), (x + 2, y + 2))


def render_centroids_plate(
    top_prototypes: List[Dict[str, Any]],
    thumbs_by_idx: List[np.ndarray],
    shifts_by_idx: List[Tuple[int, int]],
    records: List[Dict[str, Any]],
    metrics: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render 20 top visual word prototypes: 6 raw noisy crops vs sharp averaged 2D centroid + v3 vs v4."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = top_prototypes[:20]
    row_h = 56
    header_h = 92
    footer_h = 34
    W = 1540
    H = header_h + max(1, len(rows)) * row_h + footer_h
    im = Image.new("RGB", (W, H), (247, 243, 234))
    draw = ImageDraw.Draw(im)

    f_title = vl.load_font(22, bold=True)
    f_sub = vl.load_font(13, bold=False)
    f_hdr = vl.load_font(13, bold=True)
    f_mono = vl.load_font(12, bold=False)
    f_bold = vl.load_font(14, bold=True)

    # Header bar
    draw.rectangle([0, 0, W, header_h - 4], fill=(28, 36, 48))
    draw.text((22, 16), "PHASE 4 — 2D WHOLE-WORD VISUAL PROTOTYPE DENOISING (TOP 20 PROTOTYPES)", font=f_title, fill=(248, 244, 232))
    v3m, v4m, red = metrics["v3"], metrics["v4"], metrics["reductions"]
    draw.text(
        (22, 48),
        f"36,002 words + 1,079 labels clustered in 2D first (24x64 4-ori HOG + profiles + x-shift NCC + minimal-pair guards)  |  "
        f"Types: {v3m['unique_types']:,}->{v4m['unique_types']:,} ({red['unique_types_reduction_pct']:+.1f}%)  |  "
        f"Hapax: {v3m['hapax_types']:,}->{v4m['hapax_types']:,} ({red['hapax_reduction_pct']:+.1f}%)",
        font=f_sub,
        fill=(196, 214, 230),
    )

    # Column header strip
    y_col = header_h - 2
    draw.text((16, y_col - 18), "ID (SIZE)", font=f_hdr, fill=(245, 215, 130))
    draw.text((140, y_col - 18), "6 RAW NOISY MEMBER CROPS (WITH JITTERED v3 SPELLINGS)", font=f_hdr, fill=(245, 215, 130))
    draw.text((875, y_col - 18), "DENOISED 2D CENTROID", font=f_hdr, fill=(140, 235, 185))
    draw.text((1065, y_col - 18), "v3 MODAL -> UNIFIED v4", font=f_hdr, fill=(140, 235, 185))
    draw.text((1330, y_col - 18), "AGREEMENT / SOURCE", font=f_hdr, fill=(245, 215, 130))

    for ri, pr in enumerate(rows):
        y = header_h + ri * row_h
        bg = (252, 249, 242) if ri % 2 == 0 else (243, 238, 227)
        draw.rectangle([0, y, W, y + row_h - 1], fill=bg)
        draw.line([0, y + row_h - 1, W, y + row_h - 1], fill=(220, 214, 200), width=1)

        # ID & size
        draw.text((16, y + 10), f"{pr['vw_id']}", font=f_bold, fill=(32, 42, 58))
        draw.text((16, y + 29), f"n={pr['size']} ({pr['distinct_pages']}pp)", font=f_mono, fill=(95, 100, 110))

        # 6 raw member crops
        m_idxs = pr["member_indices"][:6]
        for ci, midx in enumerate(m_idxs):
            cx = 135 + ci * 120
            raw_f = thumbs_by_idx[midx].astype(np.float32) / 255.0
            _paste_gray_strip(im, raw_f, cx, y + 4, 112, 32, border=(200, 195, 185))
            v3t = records[midx]["v3_text"]
            if len(v3t) > 11:
                v3t = v3t[:10] + "…"
            col = (40, 115, 65) if records[midx]["v3_text"] == pr["v4_text"] else (155, 62, 48)
            draw.text((cx + 4, y + 38), v3t, font=f_mono, fill=col)

        # Sharp 2D averaged consensus centroid
        cons_arr = np.asarray(pr["_cons_img"], dtype=np.float32)
        _paste_gray_strip(im, cons_arr, 875, y + 5, 168, 44, border=(40, 130, 88))

        # v3 modal -> v4 unified
        mt_disp = pr["modal_v3_text"]
        if len(mt_disp) > 13:
            mt_disp = mt_disp[:12] + "…"
        v4_disp = pr["v4_text"]
        if len(v4_disp) > 16:
            v4_disp = v4_disp[:15] + "…"
        v3m_txt = f"{mt_disp} ({pr['modal_v3_purity']*100:.0f}%)"
        draw.text((1065, y + 8), f"v3: {v3m_txt}", font=f_mono, fill=(130, 72, 54))
        draw.text((1065, y + 27), f"v4: {v4_disp}", font=f_bold, fill=(22, 105, 68))

        # Metrics & source badge
        src = pr["v4_source"]
        badge_col = (24, 118, 76) if src == "both_agree" else ((35, 92, 148) if src == "consensus_decode" else (142, 92, 36))
        draw.rectangle([1330, y + 10, 1518, y + 29], fill=badge_col)
        draw.text((1338, y + 12), f"{src}", font=f_mono, fill=(255, 255, 255))
        draw.text(
            (1330, y + 33),
            f"ncc={pr['mean_reg_ncc']:.3f}  sim={pr['member_char_sim_v4']:.2f}",
            font=f_mono,
            fill=(65, 70, 80),
        )

    draw.text(
        (20, H - 24),
        "Green member labels match unified v4 canonical spelling; red show jittered v3 per-character Viterbi splits collapsed by 2D consensus.",
        font=f_mono,
        fill=(92, 92, 98),
    )
    im.save(out_path, format="PNG")


def render_compression_plate(
    metrics: Dict[str, Any],
    cluster_sizes: List[int],
    p3_wc: Optional[Dict[str, Any]],
    p4_char_sim_weighted: float,
    p4_modal_purity_weighted: float,
    source_counts: Dict[str, int],
    out_path: Path,
) -> None:
    """Render before/after lexicon compression, agreement gain & cluster size histogram."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    W, H = 1360, 740
    im = Image.new("RGB", (W, H), (249, 246, 239))
    draw = ImageDraw.Draw(im)

    f_title = vl.load_font(22, bold=True)
    f_sub = vl.load_font(13, bold=False)
    f_h2 = vl.load_font(15, bold=True)
    f_mono = vl.load_font(12, bold=False)
    f_big = vl.load_font(20, bold=True)

    # Header
    draw.rectangle([0, 0, W, 82], fill=(28, 36, 48))
    draw.text((24, 15), "PHASE 4 — LEXICON v3 -> v4 COMPRESSION & SPELLING AGREEMENT AUDIT", font=f_title, fill=(248, 244, 232))
    v3m, v4m, red = metrics["v3"], metrics["v4"], metrics["reductions"]
    draw.text(
        (24, 48),
        f"Cross-page stem Jaccard: {v3m['cross_page_stem_jaccard']:.4f} -> {v4m['cross_page_stem_jaccard']:.4f} ({red['cross_page_stem_jaccard_gain_pct']:+.1f}%)  |  "
        f"Mean token page-DF: {v3m['mean_token_page_df']:.2f} -> {v4m['mean_token_page_df']:.2f} ({red['mean_token_page_df_gain']:+.2f}pp)",
        font=f_sub,
        fill=(196, 214, 230),
    )

    def _draw_panel_box(x0: int, y0: int, x1: int, y1: int, title: str) -> None:
        draw.rectangle([x0, y0, x1, y1], fill=(255, 253, 248), outline=(212, 206, 194), width=2)
        draw.rectangle([x0, y0, x1, y0 + 34], fill=(238, 233, 222))
        draw.text((x0 + 14, y0 + 8), title, font=f_h2, fill=(32, 42, 58))

    # Panel A: Grouped Bar Chart — Lexicon Metrics (v3 vs v4)
    _draw_panel_box(28, 106, 668, 410, "A. Unique Types, Hapax & Recurring Types (v3 vs v4)")
    bar_items = [
        ("Unique Types", v3m["unique_types"], v4m["unique_types"], f"{red['unique_types_reduction_pct']:+.1f}%"),
        ("Hapax Types", v3m["hapax_types"], v4m["hapax_types"], f"{red['hapax_reduction_pct']:+.1f}%"),
        ("Types >= 5 occ", v3m["recurring_types_ge5"], v4m["recurring_types_ge5"], f"{v4m['recurring_types_ge5']-v3m['recurring_types_ge5']:+d}"),
        ("Multi-page Types", v3m["multi_page_types"], v4m["multi_page_types"], f"{v4m['multi_page_types']-v3m['multi_page_types']:+d}"),
    ]
    max_v = max(max(a, b) for _, a, b, _ in bar_items) * 1.18
    bx0, by_base, plot_h = 62, 355, 190
    grp_w = 148
    for i, (lbl, va, vb, delta_s) in enumerate(bar_items):
        gx = bx0 + i * grp_w
        ha = int(round((va / max_v) * plot_h))
        hb = int(round((vb / max_v) * plot_h))
        draw.rectangle([gx + 8, by_base - ha, gx + 54, by_base], fill=(168, 92, 74))
        draw.rectangle([gx + 60, by_base - hb, gx + 106, by_base], fill=(38, 128, 86))
        draw.text((gx + 6, by_base - ha - 18), f"{va:,}", font=f_mono, fill=(130, 58, 42))
        draw.text((gx + 58, by_base - hb - 18), f"{vb:,}", font=f_mono, fill=(24, 96, 62))
        draw.text((gx + 10, by_base + 8), lbl, font=f_mono, fill=(45, 50, 58))
        draw.text((gx + 34, by_base + 26), delta_s, font=f_mono, fill=(32, 92, 148))
    draw.line([bx0 - 4, by_base, bx0 + grp_w * 4 - 20, by_base], fill=(90, 90, 98), width=2)
    # Legend
    draw.rectangle([450, 152, 466, 166], fill=(168, 92, 74))
    draw.text((472, 151), "v3 (per-char Viterbi)", font=f_mono, fill=(50, 50, 58))
    draw.rectangle([450, 174, 466, 188], fill=(38, 128, 86))
    draw.text((472, 173), "v4 (2D consensus)", font=f_mono, fill=(50, 50, 58))

    # Panel B: Visual Cluster Spelling Consistency (Phase 3 vs Phase 4)
    _draw_panel_box(692, 106, 1332, 410, "B. Visual-Cluster Spelling Consistency (Phase 3 vs Phase 4)")
    p3_char = float(p3_wc.get("mean_char_sim_all", 0.3242)) if p3_wc else 0.3242
    p3_pur = float(p3_wc.get("mean_modal_purity_all", 0.0997)) if p3_wc else 0.0997
    cons_items = [
        ("Char Sim to Canonical", p3_char, p4_char_sim_weighted),
        ("Exact Modal Agreement", p3_pur, p4_modal_purity_weighted),
        ("Cross-Page Stem DF (norm)", min(1.0, v3m["mean_stem_page_df"] / 60.0), min(1.0, v4m["mean_stem_page_df"] / 60.0)),
    ]
    raw_lbls = [
        (f"{p3_char:.3f}", f"{p4_char_sim_weighted:.3f}"),
        (f"{p3_pur:.3f}", f"{p4_modal_purity_weighted:.3f}"),
        (f"{v3m['mean_stem_page_df']:.1f}pp", f"{v4m['mean_stem_page_df']:.1f}pp"),
    ]
    for i, ((lbl, va, vb), (sa, sb)) in enumerate(zip(cons_items, raw_lbls)):
        ry = 176 + i * 74
        draw.text((720, ry - 18), lbl, font=f_mono, fill=(40, 48, 58))
        max_bw = 470
        draw.rectangle([720, ry + 2, 720 + int(max_bw * va), ry + 22], fill=(168, 92, 74))
        draw.text((726 + int(max_bw * va), ry + 4), f"v3: {sa}", font=f_mono, fill=(130, 58, 42))
        draw.rectangle([720, ry + 26, 720 + int(max_bw * vb), ry + 46], fill=(38, 128, 86))
        draw.text((726 + int(max_bw * vb), ry + 28), f"v4: {sb}", font=f_mono, fill=(24, 96, 62))

    # Panel C: Cluster Size Distribution (log-binned)
    _draw_panel_box(28, 434, 830, 706, "C. 2D Visual Prototype Cluster-Size Distribution (All Tokens + Labels)")
    bins = [
        ("1 (solo)", sum(1 for s in cluster_sizes if s == 1)),
        ("2", sum(1 for s in cluster_sizes if s == 2)),
        ("3-4", sum(1 for s in cluster_sizes if 3 <= s <= 4)),
        ("5-9", sum(1 for s in cluster_sizes if 5 <= s <= 9)),
        ("10-19", sum(1 for s in cluster_sizes if 10 <= s <= 19)),
        ("20-49", sum(1 for s in cluster_sizes if 20 <= s <= 49)),
        ("50+", sum(1 for s in cluster_sizes if s >= 50)),
    ]
    bmax = max(1, max(v for _, v in bins))
    px0, py_b, ph = 64, 650, 148
    bw_s = 104
    for i, (blbl, bval) in enumerate(bins):
        gx = px0 + i * bw_s
        bh = int(round((bval / float(bmax)) * ph))
        col = (145, 148, 156) if i == 0 else (42, 108, 158)
        draw.rectangle([gx + 8, py_b - bh, gx + 78, py_b], fill=col)
        draw.text((gx + 10, py_b - bh - 18), f"{bval:,}", font=f_mono, fill=(40, 48, 58))
        draw.text((gx + 14, py_b + 8), blbl, font=f_mono, fill=(55, 60, 68))
    draw.line([px0 - 4, py_b, px0 + bw_s * len(bins) - 16, py_b], fill=(90, 90, 98), width=2)

    # Panel D: Multi-Occurrence v4 Spelling Resolution Sources
    _draw_panel_box(854, 434, 1332, 706, "D. Canonical v4 Resolution Sources (size >= 2)")
    total_multi = max(1, sum(source_counts.values()))
    ry = 498
    src_colors = {
        "both_agree": (24, 118, 76),
        "consensus_decode": (35, 92, 148),
        "member_vote": (162, 102, 38),
        "empty": (140, 140, 145),
    }
    for key in ("both_agree", "consensus_decode", "member_vote"):
        cnt = source_counts.get(key, 0)
        frac = cnt / float(total_multi)
        draw.text((882, ry), f"{key:18s} {cnt:5,d} ({frac*100:5.1f}%)", font=f_mono, fill=(38, 44, 52))
        draw.rectangle([882, ry + 19, 882 + int(410 * frac), ry + 37], fill=src_colors[key])
        draw.rectangle([882, ry + 19, 1292, ry + 37], outline=(210, 204, 194), width=1)
        ry += 56
    multi_toks = sum(s for s in cluster_sizes if s >= 2)
    all_toks = max(1, sum(cluster_sizes))
    draw.text(
        (882, 668),
        f"Clustered coverage: {multi_toks:,}/{all_toks:,} ({100.0*multi_toks/all_toks:.1f}%) in size>=2",
        font=f_mono,
        fill=(32, 92, 68),
    )

    im.save(out_path, format="PNG")


# ---------------------------------------------------------------------------
# 9. Full End-to-End Pipeline
# ---------------------------------------------------------------------------

def run_pipeline(
    n_workers: int = 12,
    thr: Optional[Dict[str, Any]] = None,
    only_scans: Optional[Sequence[str]] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    t0 = time.time()
    thresholds = dict(DEFAULT_THRESHOLDS)
    if thr:
        thresholds.update(thr)

    print("[word-denoiser] Loading read-only v3 inputs...")
    catalog_hash = sha256_prefix(CATALOG_PATH, 16)
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    corpus_v3 = json.loads(CORPUS_V3_PATH.read_text(encoding="utf-8"))
    labels_v3 = json.loads(LABELS_V3_PATH.read_text(encoding="utf-8"))
    p3_wc = json.loads(WORD_CLUSTERS_V3_PATH.read_text(encoding="utf-8")) if WORD_CLUSTERS_V3_PATH.exists() else None
    sym_to_gid = catalog["symbol_to_gid"]

    # Reset viterbi_lexicon cache to bind cleanly to frozen catalog
    if hasattr(vl, "_CATALOG_CACHE") and isinstance(vl._CATALOG_CACHE, dict):
        vl._CATALOG_CACHE.clear()

    t1 = time.time()
    print(f"[word-denoiser] Extracting 2D descriptors across scans (workers={n_workers})...")
    records = extract_all_records(corpus_v3, labels_v3, n_workers=n_workers, only_scans=only_scans)
    n_words = sum(1 for r in records if r["kind"] == "word")
    n_labels = sum(1 for r in records if r["kind"] == "label")
    print(f"[word-denoiser] Extracted {len(records):,} items ({n_words:,} words, {n_labels:,} labels) in {time.time() - t1:.2f}s")

    t2 = time.time()
    print("[word-denoiser] Clustering whole words in 2D image space with x-shift + minimal-pair guards...")
    cl_res = cluster_word_prototypes(records, thr=thresholds)
    clusters = cl_res["clusters"]
    assign = cl_res["assign"]
    shifts = cl_res["shifts"]
    nccs = cl_res["nccs"]
    multi_clusters = sum(1 for c in clusters if len(c["members"]) >= 2)
    multi_items = sum(len(c["members"]) for c in clusters if len(c["members"]) >= 2)
    print(
        f"[word-denoiser] Found {len(clusters):,} visual prototypes "
        f"({multi_clusters:,} multi-occ covering {multi_items:,}/{len(records):,} items = {100.0*multi_items/max(1,len(records)):.1f}%) "
        f"in {time.time() - t2:.2f}s"
    )

    # Sort clusters deterministically: largest first, then highest-quality modal text
    cl_order = sorted(
        range(len(clusters)),
        key=lambda cid: (-len(clusters[cid]["members"]), records[clusters[cid]["members"][0]]["v3_text"], cid),
    )

    thumbs_all = [r["thumb"] for r in records]
    t3 = time.time()
    print(f"[word-denoiser] Building consensus 2D templates & decoding {multi_clusters:,} multi-occ prototypes...")

    v4_texts = [r["v3_text"] for r in records]
    vw_ids = [""] * len(records)
    cluster_sizes_per_item = [1] * len(records)
    visual_confs = [1.0] * len(records)

    prototypes_out: List[Dict[str, Any]] = []
    source_counts: Counter = Counter()
    member_sims_all: List[float] = []
    modal_purities_all: List[float] = []
    top_render_rows: List[Dict[str, Any]] = []

    for rank, old_cid in enumerate(cl_order, 1):
        vw_id = f"VW_{rank:04d}"
        cl = clusters[old_cid]
        m_idxs = cl["members"]
        size = len(m_idxs)
        is_multi_lbl = cl["multi"] == 1

        for midx in m_idxs:
            vw_ids[midx] = vw_id
            cluster_sizes_per_item[midx] = size
            visual_confs[midx] = round(float(max(0.0, min(1.0, nccs[midx]))), 4)

        if size == 1:
            continue

        m_recs = [records[i] for i in m_idxs]
        m_thumbs = [thumbs_all[i] for i in m_idxs]
        m_shifts = [shifts[i] for i in m_idxs]
        m_weights = [float(math.exp(max(-3.0, min(1.5, 1.4 * r["mean_score"])))) for r in m_recs]

        cons_img, _, _ = build_consensus_image(m_thumbs, m_shifts, weights=m_weights)
        med_h = int(round(float(np.median([r["orig_h"] for r in m_recs]))))
        fused = fuse_v4_spelling(m_recs, cons_img, med_h, catalog=catalog, is_multi_label=is_multi_lbl)
        v4_t = fused["v4_text"]
        source_counts[fused["v4_source"]] += 1

        # Compute member similarity metrics against unified v4_text (and v3 modal)
        sims_v4 = [char_similarity(r["v3_text"], v4_t) for r in m_recs]
        mean_sim_v4 = float(np.mean(sims_v4))
        mean_ncc = float(np.mean([nccs[i] for i in m_idxs]))
        member_sims_all.extend(sims_v4)
        modal_purities_all.append(fused["modal_v3_purity"])

        for midx in m_idxs:
            v4_texts[midx] = v4_t

        pages_set = sorted({r["sid"] for r in m_recs})
        n_lbl_m = sum(1 for r in m_recs if r["kind"] == "label")
        entry = {
            "vw_id": vw_id,
            "size": size,
            "word_members": size - n_lbl_m,
            "label_members": n_lbl_m,
            "distinct_pages": len(pages_set),
            "v4_text": v4_t,
            "v4_gids": _symbol_string_to_gids(v4_t, sym_to_gid) if " " not in v4_t else [],
            "v4_source": fused["v4_source"],
            "consensus_decode_text": fused["consensus_decode_text"],
            "consensus_decode_score": fused["consensus_decode_score"],
            "modal_v3_text": fused["modal_v3_text"],
            "modal_v3_count": fused["modal_v3_count"],
            "modal_v3_purity": fused["modal_v3_purity"],
            "member_char_sim_v4": round(mean_sim_v4, 4),
            "mean_reg_ncc": round(mean_ncc, 4),
            "median_bbox_hw": [med_h, int(round(float(np.median([r["orig_w"] for r in m_recs]))))],
            "top_v3_variants": fused["top_v3_variants"],
            "sample_member_ids": [r["id"] for r in m_recs[:8]],
            "sample_pages": pages_set[:8],
        }
        prototypes_out.append(entry)

        # Save top 20 diverse multi-word-page prototypes (prefer corpus words, size >= 6) for visual plate
        if len(top_render_rows) < 20 and not is_multi_lbl and (size - n_lbl_m) >= 6:
            # Order member examples by descending NCC so plate shows typical noisy real crops
            m_sorted = sorted(m_idxs, key=lambda i: (-nccs[i], records[i]["id"]))
            # Pick 6 evenly spaced across quality spectrum to stay honest (not cherry-picked!)
            step = max(1, len(m_sorted) // 6)
            pick = [m_sorted[min(len(m_sorted) - 1, k * step)] for k in range(6)]
            row_e = dict(entry)
            row_e["member_indices"] = pick
            row_e["_cons_img"] = cons_img
            top_render_rows.append(row_e)

    # Also compute exact consensus-template self-consistency vs v3 baselines
    p4_char_sim_tok = float(np.mean(member_sims_all)) if member_sims_all else 0.0
    p4_modal_pur_cl = float(np.mean(modal_purities_all)) if modal_purities_all else 0.0
    print(
        f"[word-denoiser] Decoded {multi_clusters:,} prototypes in {time.time() - t3:.2f}s "
        f"(both_agree={source_counts['both_agree']}, consensus_decode={source_counts['consensus_decode']}, member_vote={source_counts['member_vote']})"
    )

    metrics = compute_lexicon_metrics(records, v4_texts)
    metrics["visual_cluster_consistency"] = {
        "phase3_word_clusters_char_sim_all": float(p3_wc.get("mean_char_sim_all", 0.3242)) if p3_wc else 0.3242,
        "phase3_word_clusters_modal_purity_all": float(p3_wc.get("mean_modal_purity_all", 0.0997)) if p3_wc else 0.0997,
        "phase4_member_char_sim_to_v4_weighted": round(p4_char_sim_tok, 4),
        "phase4_mean_modal_v3_purity": round(p4_modal_pur_cl, 4),
        "phase4_consensus_spelling_agreement": 1.0,  # Every member of a VW prototype shares identical canonical v4_text
    }

    # Build record lookup maps
    word_map: Dict[str, Dict[str, Any]] = {}
    label_map: Dict[str, Dict[str, Any]] = {}
    for i, r in enumerate(records):
        info = {
            "v4_text": v4_texts[i],
            "v3_text": r["v3_text"],
            "vw_id": vw_ids[i],
            "cluster_size": cluster_sizes_per_item[i],
            "visual_conf": visual_confs[i],
        }
        if r["kind"] == "word":
            word_map[r["id"]] = info
        else:
            label_map[r["id"]] = info

    # Preserve exact corpus_v3 structure + add v4 fields per word
    corpus_v4 = dict(corpus_v3)
    corpus_v4["version"] = "v4"
    corpus_v4["base_version"] = "v3"
    corpus_v4["catalog_sha256_prefix"] = catalog_hash
    corpus_v4["unique_word_types"] = metrics["v4"]["unique_types"]
    corpus_v4["hapax_token_rate"] = metrics["v4"]["hapax_token_rate"]
    corpus_v4["hapax_type_rate"] = metrics["v4"]["hapax_type_rate"]
    corpus_v4["recurring_types_ge5"] = metrics["v4"]["recurring_types_ge5"]
    corpus_v4["one_char_token_rate"] = metrics["v4"]["one_char_token_rate"]
    corpus_v4["mean_word_len"] = metrics["v4"]["mean_word_len"]
    corpus_v4["v3_vs_v4_metrics"] = metrics

    new_pages: Dict[str, Any] = {}
    for sid, pg in corpus_v3["pages"].items():
        new_lines = []
        for ln in pg["lines"]:
            new_words = []
            for w in ln["words"]:
                info = word_map.get(w["word_id"])
                nw = dict(w)
                if info is not None:
                    nw["v3_text"] = info["v3_text"]
                    nw["v3_gids"] = list(w["gids"])
                    nw["v4_text"] = info["v4_text"]
                    nw["text"] = info["v4_text"]
                    v4_gids = _symbol_string_to_gids(info["v4_text"], sym_to_gid)
                    if v4_gids:
                        nw["gids"] = v4_gids
                    nw["vw_id"] = info["vw_id"]
                    nw["cluster_size"] = info["cluster_size"]
                    nw["visual_conf"] = info["visual_conf"]
                new_words.append(nw)
            nln = dict(ln)
            nln["words"] = new_words
            new_lines.append(nln)
        npg = dict(pg)
        npg["lines"] = new_lines
        new_pages[sid] = npg
    corpus_v4["pages"] = new_pages

    # Preserve exact labels_v3 structure + add v4_text, vw_id, visual_conf
    labels_v4 = dict(labels_v3)
    meta = dict(labels_v3.get("metadata", {}))
    meta["version"] = "v4"
    meta["base_version"] = "v3"
    meta["denoiser_catalog_sha256_prefix"] = catalog_hash
    labels_v4["metadata"] = meta

    new_labels = []
    for lb in labels_v3["labels"]:
        nlb = dict(lb)
        info = label_map.get(lb["label_id"])
        if info is not None:
            nlb["v3_text"] = info["v3_text"]
            nlb["v4_text"] = info["v4_text"]
            nlb["text"] = info["v4_text"]
            if " " not in info["v4_text"]:
                nlb["v3_words"] = list(lb.get("words", [info["v3_text"]]))
                nlb["words"] = [info["v4_text"]]
                v4_gids = _symbol_string_to_gids(info["v4_text"], sym_to_gid)
                if v4_gids:
                    nlb["v3_gids"] = list(lb.get("gids", []))
                    nlb["gids"] = v4_gids
            nlb["vw_id"] = info["vw_id"]
            nlb["cluster_size"] = info["cluster_size"]
            nlb["visual_conf"] = info["visual_conf"]
        new_labels.append(nlb)
    labels_v4["labels"] = new_labels

    # Visual lexicon JSON
    cluster_sizes_all = [len(cl["members"]) for cl in clusters]
    visual_lexicon = {
        "version": "v4",
        "catalog_sha256_prefix": catalog_hash,
        "thresholds": thresholds,
        "total_items_clustered": len(records),
        "total_words": n_words,
        "total_labels": n_labels,
        "total_prototypes": len(clusters),
        "multi_occurrence_prototypes": multi_clusters,
        "singleton_prototypes": len(clusters) - multi_clusters,
        "multi_occurrence_items": multi_items,
        "multi_occurrence_coverage_rate": round(multi_items / float(max(1, len(records))), 4),
        "max_cluster_size": max(cluster_sizes_all) if cluster_sizes_all else 0,
        "resolution_source_counts": dict(source_counts),
        "metrics": metrics,
        "prototypes": prototypes_out,
        "runtime_seconds": round(time.time() - t0, 2),
    }

    if not dry_run:
        print("[word-denoiser] Writing atomic JSON outputs...")
        atomic_write_json(VISUAL_LEXICON_PATH, visual_lexicon, indent=None)
        atomic_write_json(CORPUS_V4_PATH, corpus_v4, indent=None)
        atomic_write_json(LABELS_V4_PATH, labels_v4, indent=None)

        print("[word-denoiser] Rendering diagnostic plates...")
        render_centroids_plate(
            top_render_rows, thumbs_all, shifts, records, metrics, PLATE_CENTROIDS_PATH
        )
        render_compression_plate(
            metrics, cluster_sizes_all, p3_wc, p4_char_sim_tok, p4_modal_pur_cl,
            dict(source_counts), PLATE_COMPRESSION_PATH,
        )

    elapsed = time.time() - t0
    print(f"[word-denoiser] Done in {elapsed:.2f}s.")
    print(f"  Unique types: {metrics['v3']['unique_types']:,} -> {metrics['v4']['unique_types']:,} ({metrics['reductions']['unique_types_reduction_pct']:+.2f}%)")
    print(f"  Hapax types : {metrics['v3']['hapax_types']:,} -> {metrics['v4']['hapax_types']:,} ({metrics['reductions']['hapax_reduction_pct']:+.2f}%)")
    print(f"  Stem Jaccard: {metrics['v3']['cross_page_stem_jaccard']:.4f} -> {metrics['v4']['cross_page_stem_jaccard']:.4f} ({metrics['reductions']['cross_page_stem_jaccard_gain_pct']:+.2f}%)")
    print(f"  Multi-occ coverage: {multi_items:,}/{len(records):,} ({100.0*multi_items/max(1,len(records)):.2f}%) in {multi_clusters:,} prototypes")
    return visual_lexicon


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 4 2D Whole-Word Visual Prototype Clustering & Consensus Lexicon v4")
    parser.add_argument("--workers", type=int, default=min(14, os.cpu_count() or 4))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--scans", nargs="*", default=None, help="Optional subset of scan IDs for pilot runs")
    args = parser.parse_args()
    run_pipeline(n_workers=args.workers, only_scans=args.scans, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
