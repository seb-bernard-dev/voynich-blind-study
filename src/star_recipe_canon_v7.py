#!/usr/bin/env python3
"""Phase 7 Frontier #3: Full Algorithmic Alignment & Procedure Grammar of the Act V Star-Keyed Recipe Canon.

100% Zero-Reference scientific reconstruction across all 24 Act V pages (S184..S207, ff.103r-116v, Quire 20).

Read-only verified inputs:
  - data/v3/glyph_catalog.json
  - data/v3/grounded_semantics_v3.json
  - data/v4/{corpus_v4,labels_v4,dedrifted_stream,formal_logic}.json
  - data/v5/story_network.json
  - data/v6/{desk_chart,switchboard_85_86}.json
  - data/codicology/results.json
  - data/scans/S184.jpg..S207.jpg

Owned outputs:
  - data/v7/star_recipe_canon.json (atomic .tmp + fsync + os.replace)
  - data/v7/plates/canon_act5_star_segmentation_overview.png
  - data/v7/plates/canon_recipe_slot_grammar_alignment.png
  - data/v7/plates/canon_protocol_families_and_provenance.png
  - ACT_V_306_STAR_RECIPE_CANON.md
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import pathlib
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial.distance import cdist
from scipy.stats import hypergeom, spearmanr

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SCANS_DIR = DATA_DIR / "scans"
V7_DIR = DATA_DIR / "v7"
PLATES_DIR = V7_DIR / "plates"

OUT_JSON = V7_DIR / "star_recipe_canon.json"
OUT_MD = REPO_ROOT / "ACT_V_306_STAR_RECIPE_CANON.md"
PLATE_1 = PLATES_DIR / "canon_act5_star_segmentation_overview.png"
PLATE_2 = PLATES_DIR / "canon_recipe_slot_grammar_alignment.png"
PLATE_3 = PLATES_DIR / "canon_protocol_families_and_provenance.png"

SEED = 20261223
N_PERMS = 10000

ACT5_START = 184
ACT5_END = 207  # inclusive: S184..S207 (24 pages)

UPSTREAM_ACTS = [
    "Act Ia (Botanical Q0)",
    "Act Ib (Botanical Q1)",
    "Act II (Wheels)",
    "Act III (Baths)",
    "85-86 Switchboard",
    "Act IV (Jars)",
]

UPSTREAM_SHORT = {
    "Act Ia (Botanical Q0)": "Act Ia\nBot. Q0",
    "Act Ib (Botanical Q1)": "Act Ib\nBot. Q1",
    "Act II (Wheels)": "Act II\nWheels",
    "Act III (Baths)": "Act III\nBaths",
    "85-86 Switchboard": "85-86\nSwitch.",
    "Act IV (Jars)": "Act IV\nJars",
}

STAGE_NAMES = [
    "S1: Entry-Header",
    "S2: Intake/Setup",
    "S3: Medial Action",
    "S4: Secondary Process",
    "S5: Terminal Cadence",
]

GRAMMAR_STATES = [
    "G0_HEADER_INIT",
    "G1_OPERATOR_FRAME",
    "G2_NOMINAL_SUBSTRATE",
    "G3_PROCESS_MODIFIER",
    "G4_CADENCE_CLOSE",
]

GRAMMAR_SHORT = {
    "G0_HEADER_INIT": "Header / Tall-Init",
    "G1_OPERATOR_FRAME": "Operator Frame",
    "G2_NOMINAL_SUBSTRATE": "Nominal Substrate",
    "G3_PROCESS_MODIFIER": "Process Modifier",
    "G4_CADENCE_CLOSE": "Cadence Closer",
}

OP_POS_SET = frozenset({"OP_VERB_CLAUSE", "OP_ASPECT_FORM"})
NOM_POS_SET = frozenset({"NOM_CITATION", "CONTENT_STEM", "RARE_LEXEME"})
GALLOWS_CHARS = frozenset({"p", "t", "k", "f"})


# ---------------------------------------------------------------------------
# Atomic I/O & Exact Statistical Primitives
# ---------------------------------------------------------------------------

def atomic_write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    """Atomically write JSON via .tmp + fsync + os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def bh_fdr(p_values: np.ndarray | Sequence[float]) -> np.ndarray:
    """Exact Benjamini-Hochberg step-up adjusted q-values preserving input order."""
    ps = np.asarray(p_values, dtype=np.float64)
    m = ps.size
    if m == 0:
        return np.array([], dtype=np.float64)
    ps = np.clip(ps, 0.0, 1.0)
    order = np.argsort(ps, kind="mergesort")
    ranked = ps[order]
    adj = ranked * (m / np.arange(1, m + 1, dtype=np.float64))
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    adj = np.clip(adj, 0.0, 1.0)
    qs = np.empty(m, dtype=np.float64)
    qs[order] = adj
    return qs


def _collapse_runs(s: str) -> str:
    if not s:
        return ""
    out = [s[0]]
    for ch in s[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


def decompose_word_4d(word: str, tall_set: set[str]) -> tuple[str, str, str, str]:
    """Exact disjoint 4D coordinate decomposition matching Phase 4/6/7 Desk Chart."""
    n = len(word)
    if n == 0:
        return ("NONE", "NONE", "NONE", "NONE")
    tall_positions = [i for i, ch in enumerate(word) if ch in tall_set]
    if tall_positions:
        t_idx = tall_positions[0]
        tall_slot = word[t_idx]
        if t_idx > 0:
            onset_slot = word[0]
            onset_end = 1
        else:
            onset_slot = "NONE"
            onset_end = 0
        if n - 1 > t_idx:
            term_slot = word[n - 1]
            term_start = n - 1
        else:
            term_slot = "NONE"
            term_start = n
        med_chars = [word[i] for i in range(n) if i != t_idx and onset_end <= i < term_start]
        if not med_chars:
            med_slot = "NONE"
        elif len(med_chars) == 1:
            med_slot = med_chars[0]
        else:
            med_slot = _collapse_runs("".join(med_chars))
            if len(med_slot) > 2:
                med_slot = med_slot[0] + med_slot[-1]
        return (onset_slot, tall_slot, med_slot, term_slot)
    if n == 1:
        return (word[0], "NONE", "NONE", "NONE")
    if n == 2:
        return (word[0], "NONE", "NONE", word[1])
    med = _collapse_runs(word[1:-1])
    if len(med) > 2:
        med = med[0] + med[-1]
    return (word[0], "NONE", med, word[-1])


def build_desk_chart_mapper(desk_chart: dict[str, Any]) -> tuple[set[str], dict[tuple[str, str], int], dict[str, int], dict[str, int], list[tuple[str, int, int, int, int]], list[tuple[str, int, int, int, int]]]:
    """Construct fast lookup from 4D word coordinates onto the 18 contiguous Desk-Chart MDL blocks."""
    cdt = desk_chart["coupled_dual_table"]
    ser_rows = cdt["seriated_rows"]
    ser_nuc = cdt["seriated_nuclei"]
    ser_term = cdt["seriated_terminals"]

    # Extract tall_set from seriated_rows
    tall_set = set()
    row_to_idx: dict[tuple[str, str], int] = {}
    for idx, r_label in enumerate(ser_rows):
        if isinstance(r_label, dict):
            on, tc = r_label.get("onset", "NONE"), r_label.get("tall_core", "NONE")
        elif isinstance(r_label, list) and len(r_label) == 2:
            on, tc = r_label[0], r_label[1]
        else:
            s = str(r_label)
            if "|" in s:
                on, tc = s.split("|", 1)
            elif len(s) == 2:
                on, tc = s[0], s[1]
            else:
                on, tc = "NONE", s
        row_to_idx[(on, tc)] = idx
        if tc not in ("NONE", "", "OTHER"):
            tall_set.add(tc)
    if not tall_set:
        tall_set = {"b", "f", "k", "p", "s", "t"}

    nuc_to_idx = {
        (str(x["nucleus"]) if isinstance(x, dict) else str(x)): (int(x["seriated_col_idx"]) if isinstance(x, dict) and "seriated_col_idx" in x else i)
        for i, x in enumerate(ser_nuc)
    }
    term_to_idx = {
        (str(x["terminal"]) if isinstance(x, dict) else str(x)): (int(x["seriated_term_idx"]) if isinstance(x, dict) and "seriated_term_idx" in x else i)
        for i, x in enumerate(ser_term)
    }

    a_rects = []
    for i, r in enumerate(cdt["table_a"]["mdl_rectangles"]["rectangles"], start=1):
        a_rects.append((f"A_R{i:02d}", int(r["r0"]), int(r["r1"]), int(r["c0"]), int(r["c1"])))
    b_rects = []
    for i, r in enumerate(cdt["table_b"]["mdl_rectangles"]["rectangles"], start=1):
        b_rects.append((f"B_R{i:02d}", int(r["r0"]), int(r["r1"]), int(r["c0"]), int(r["c1"])))

    return tall_set, row_to_idx, nuc_to_idx, term_to_idx, a_rects, b_rects


def map_word_to_desk_blocks(
    word: str,
    tall_set: set[str],
    row_to_idx: dict[tuple[str, str], int],
    nuc_to_idx: dict[str, int],
    term_to_idx: dict[str, int],
    a_rects: list[tuple[str, int, int, int, int]],
    b_rects: list[tuple[str, int, int, int, int]],
) -> tuple[str | None, str | None, bool]:
    """Return (table_a_block, table_b_block, has_tall_core) for a surface token."""
    on, tc, med, term = decompose_word_4d(word, tall_set)
    has_tall = tc != "NONE"
    ri = row_to_idx.get((on, tc))
    ni = nuc_to_idx.get(med, nuc_to_idx.get("OTHER"))
    ti = term_to_idx.get(term, term_to_idx.get("OTHER"))

    a_blk = None
    if ri is not None and ni is not None:
        for name, r0, r1, c0, c1 in a_rects:
            if r0 <= ri <= r1 and c0 <= ni <= c1:
                a_blk = name
                break
    b_blk = None
    if ni is not None and ti is not None:
        for name, r0, r1, c0, c1 in b_rects:
            if r0 <= ni <= r1 and c0 <= ti <= c1:
                b_blk = name
                break
    return a_blk, b_blk, has_tall


# ---------------------------------------------------------------------------
# 1. Zero-Drop Star-Entry Segmentation & Center-Hub Pigment Classification
# ---------------------------------------------------------------------------

def get_physical_rows(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge fragmented corpus_v4 line segments sharing the same physical baseline."""
    raw = []
    for l in lines:
        ws = sorted(l["words"], key=lambda w: w["bbox"][0])
        if not ws:
            continue
        ym = float(np.median([w["bbox"][1] + w["bbox"][3] / 2.0 for w in ws]))
        yh = float(np.median([w["bbox"][3] for w in ws]))
        x0 = min(w["bbox"][0] for w in ws)
        x1 = max(w["bbox"][0] + w["bbox"][2] for w in ws)
        raw.append({"line_indices": [l["line_idx"]], "words": list(ws), "ym": ym, "yh": yh, "x0": x0, "x1": x1})
    raw.sort(key=lambda r: (r["ym"], r["x0"]))
    rows: list[dict[str, Any]] = []
    for r in raw:
        if rows:
            prev = rows[-1]
            x_overlap = min(prev["x1"], r["x1"]) - max(prev["x0"], r["x0"])
            if abs(r["ym"] - prev["ym"]) < 15.5 and x_overlap < 40:
                prev["line_indices"].extend(r["line_indices"])
                prev["words"].extend(r["words"])
                prev["words"].sort(key=lambda w: w["bbox"][0])
                prev["ym"] = float(np.median([w["bbox"][1] + w["bbox"][3] / 2.0 for w in prev["words"]]))
                prev["x0"] = min(prev["x0"], r["x0"])
                prev["x1"] = max(prev["x1"], r["x1"])
                continue
        rows.append(r)
    return rows


def detect_page_stars(
    sid: str,
    c4_lines: list[dict[str, Any]],
    side: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Prose-masked, slope-tracked, gutter-aware optical star detector & center-hub pigment classifier."""
    rows = get_physical_rows(c4_lines)
    if sid == "S207" or not rows:
        return [], rows

    img = Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB")
    rgb = np.asarray(img, dtype=np.float32)
    H, W, _ = rgb.shape

    # 1. Fit robust linear left-margin slope x_left(y) from main prose rows
    pts_y, pts_x = [], []
    for r in rows:
        if len(r["words"]) >= 4 and r["x1"] >= 650 and r["words"][0]["bbox"][0] < 540:
            pts_y.append(r["ym"])
            pts_x.append(float(r["words"][0]["bbox"][0]))
    if len(pts_y) < 4:
        for r in rows:
            if len(r["words"]) >= 2 and r["words"][0]["bbox"][0] < 540:
                pts_y.append(r["ym"])
                pts_x.append(float(r["words"][0]["bbox"][0]))
    pts_y_a = np.asarray(pts_y, dtype=np.float64)
    pts_x_a = np.asarray(pts_x, dtype=np.float64)
    if len(pts_y_a) >= 4:
        # Fit initial slope across all prose-start rows (wider band handles slanted pages like S199)
        med_x = float(np.median(pts_x_a))
        inlier = np.abs(pts_x_a - med_x) <= 140.0
        if int(inlier.sum()) >= 3:
            slope, intercept = np.polyfit(pts_y_a[inlier], pts_x_a[inlier], 1)
            pred = slope * pts_y_a + intercept
            inlier2 = np.abs(pts_x_a - pred) < 38.0
            if int(inlier2.sum()) >= 3:
                slope, intercept = np.polyfit(pts_y_a[inlier2], pts_x_a[inlier2], 1)
        else:
            slope, intercept = 0.0, med_x
    else:
        slope, intercept = 0.0, (190.0 if side == "r" else 285.0)
    slope = float(np.clip(slope, -0.22, 0.22))
    intercept = float(intercept)

    # 2. Strict prose word mask: mask every non-initial word (wi >= 1) and every word at/right of sloped prose margin
    prose_mask = np.zeros((H, W), dtype=bool)
    for r in rows:
        for wi, w in enumerate(r["words"]):
            bx, by, bw, bh = w["bbox"]
            yloc = by + bh / 2.0
            if wi >= 1 or bx >= (slope * yloc + intercept) - 18.0:
                prose_mask[max(0, by - 3):min(H, by + bh + 3), max(0, bx - 3):min(W, bx + bw + 3)] = True

    # 3. Local background-normalized darkness, redness, yellowness
    gray = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    redness = rgb[:, :, 0] - 0.5 * (rgb[:, :, 1] + rgb[:, :, 2])
    yellowness = 0.5 * (rgb[:, :, 0] + rgb[:, :, 1]) - rgb[:, :, 2]

    def _smooth_bg(arr: np.ndarray) -> np.ndarray:
        sm = Image.fromarray(arr, mode="F").resize((W // 4, H // 4), Image.Resampling.BILINEAR)
        blur = ndimage.gaussian_filter(np.asarray(sm, dtype=np.float32), sigma=(9.5, 7.0))
        return np.asarray(Image.fromarray(blur, mode="F").resize((W, H), Image.Resampling.BILINEAR), dtype=np.float32)

    bg_gray = _smooth_bg(gray)
    bg_red = _smooth_bg(redness)
    bg_yel = _smooth_bg(yellowness)

    dark_diff = bg_gray - gray
    red_diff = redness - bg_red
    yel_diff = yellowness - bg_yel

    y_top = max(60, int(min(r["ym"] for r in rows) - 55))
    y_bot = min(H - 60, int(max(r["ym"] for r in rows) + 55))

    # 4. Left-margin star corridor tracking both sloped text wall and physical leaf/gutter boundary
    star_region = np.zeros((H, W), dtype=bool)
    yy = np.arange(H, dtype=np.float64)
    x_prose_y = slope * yy + intercept

    for bi in range(12):
        ya = int(y_top + (y_bot - y_top) * (bi / 12.0))
        yb = int(y_top + (y_bot - y_top) * ((bi + 1) / 12.0))
        ymid = 0.5 * (ya + yb)
        xw_band = int(round(slope * ymid + intercept)) - 4
        col_g = np.median(gray[ya:yb, :max(10, xw_band)], axis=0)
        if side == "r" and xw_band < 165:
            hi_g = max(22, xw_band - 46)
            x_leaf = int(np.argmin(col_g[:hi_g])) + 4 if hi_g > 22 else 20
        else:
            bright = col_g > 58.0
            x_leaf, run = 10, 0
            for xi in range(len(bright)):
                if bright[xi]:
                    run += 1
                    if run >= 10:
                        x_leaf = max(10, xi - 9 + 6)
                        break
                else:
                    run = 0
        span = 128 if side == "v" else (88 if xw_band < 165 else 112)
        for y in range(ya, yb):
            xw = int(round(x_prose_y[y])) - 4
            xl = max(x_leaf, xw - span)
            if xw > xl + 20:
                star_region[y, xl:xw] = True

    star_region &= (~prose_mask)

    fg = star_region & ((dark_diff > 18.0) | (red_diff > 11.0) | ((yel_diff > 10.5) & (dark_diff > 5.0)))
    fg = ndimage.binary_opening(fg, structure=np.ones((2, 2), dtype=bool))
    fg_closed = ndimage.binary_closing(fg, structure=np.ones((6, 6), dtype=bool))

    lbl, n_cc = ndimage.label(fg_closed)
    raw = []
    for cid in range(1, n_cc + 1):
        ys, xs = np.where(lbl == cid)
        if len(ys) < 115:
            continue
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
        bw, bh = x1 - x0 + 1, y1 - y0 + 1
        if bw < 24 or bh < 24 or (bh > 140 and bw < 28):
            continue
        raw.append({
            "x_min": x0, "x_max": x1, "y_min": y0, "y_max": y1,
            "bw": bw, "bh": bh, "area": int(len(ys)),
            "cx": float(np.mean(xs)), "cy": float(np.mean(ys)),
        })

    # Split vertically touching stars (bh >= 86)
    split_c = []
    for c in raw:
        if c["bh"] >= 86:
            segs = [(c["y_min"], c["y_max"])]
            for _ in range(3):
                new_segs, did = [], False
                for ya, yb in segs:
                    if yb - ya + 1 >= 86:
                        prof = np.convolve(
                            fg[ya:yb + 1, c["x_min"]:c["x_max"] + 1].sum(axis=1).astype(float),
                            np.ones(7) / 7.0,
                            mode="same",
                        )
                        lo, hi = 24, len(prof) - 24
                        if hi > lo and float(prof[lo:hi].min()) < 16.0:
                            sp = ya + lo + int(np.argmin(prof[lo:hi]))
                            new_segs.extend([(ya, sp), (sp + 1, yb)])
                            did = True
                            continue
                    new_segs.append((ya, yb))
                segs = new_segs
                if not did:
                    break
            for ya, yb in segs:
                ys2, xs2 = np.where(fg[ya:yb + 1, c["x_min"]:c["x_max"] + 1])
                if len(ys2) >= 95:
                    xa, xb = c["x_min"] + int(xs2.min()), c["x_min"] + int(xs2.max())
                    y_a, y_b = ya + int(ys2.min()), ya + int(ys2.max())
                    if (xb - xa + 1) >= 22 and (y_b - y_a + 1) >= 22:
                        split_c.append({
                            "x_min": xa, "x_max": xb, "y_min": y_a, "y_max": y_b,
                            "bw": xb - xa + 1, "bh": y_b - y_a + 1, "area": int(len(ys2)),
                            "cx": float(c["x_min"] + np.mean(xs2)), "cy": float(ya + np.mean(ys2)),
                        })
        else:
            split_c.append(c)

    # Merge fragmented star rays
    split_c.sort(key=lambda c: c["cy"])
    merged: list[dict[str, Any]] = []
    for c in split_c:
        if merged:
            m = merged[-1]
            comb_bh = max(m["y_max"], c["y_max"]) - min(m["y_min"], c["y_min"]) + 1
            if abs(c["cy"] - m["cy"]) < 32 and comb_bh <= 86 and abs(c["cx"] - m["cx"]) < 52:
                ta = m["area"] + c["area"]
                m["cx"] = (m["cx"] * m["area"] + c["cx"] * c["area"]) / ta
                m["cy"] = (m["cy"] * m["area"] + c["cy"] * c["area"]) / ta
                m["x_min"], m["x_max"] = min(m["x_min"], c["x_min"]), max(m["x_max"], c["x_max"])
                m["y_min"], m["y_max"] = min(m["y_min"], c["y_min"]), max(m["y_max"], c["y_max"])
                m["bw"], m["bh"] = m["x_max"] - m["x_min"] + 1, m["y_max"] - m["y_min"] + 1
                m["area"] = ta
                continue
        merged.append(c)

    # Filter genuine radial stars and classify center-hub optical pigment vs local vellum baseline
    stars = []
    for c in merged:
        if min(abs(c["cy"] - r["ym"]) for r in rows) > 48.0:
            continue
        if c["bw"] < 25 or c["bh"] < 25 or c["area"] < 180:
            continue
        aspect = c["bw"] / float(c["bh"])
        if aspect < 0.45 or aspect > 1.9:
            continue
        p_dark = dark_diff[c["y_min"]:c["y_max"] + 1, c["x_min"]:c["x_max"] + 1]
        p_red = red_diff[c["y_min"]:c["y_max"] + 1, c["x_min"]:c["x_max"] + 1]
        if float(np.percentile(p_dark, 95)) < 32.0 and float(np.percentile(p_red, 95)) < 16.0:
            continue
        p_gray = gray[c["y_min"]:c["y_max"] + 1, c["x_min"]:c["x_max"] + 1]
        gy = float(np.abs(np.diff(p_gray, axis=0)).mean())
        gx = float(np.abs(np.diff(p_gray, axis=1)).mean())
        if gy / max(gx, 1e-4) < 0.55 or gx / max(gy, 1e-4) < 0.45:
            continue

        y0, y1, x0, x1 = c["y_min"], c["y_max"] + 1, c["x_min"], c["x_max"] + 1
        ref = rgb[max(0, y0 - 24):min(H, y1 + 24), max(0, x0 - 18):min(W, x1 + 24)]
        vr, vg, vb = [float(np.percentile(ref[:, :, ch], 85)) for ch in range(3)]

        # Inner 56% center hub where red/ochre pigment washes concentrate
        hy0, hy1 = int(y0 + 0.22 * c["bh"]), int(y1 - 0.22 * c["bh"])
        hx0, hx1 = int(x0 + 0.22 * c["bw"]), int(x1 - 0.22 * c["bw"])
        hub = rgb[hy0:max(hy0 + 2, hy1), hx0:max(hx0 + 2, hx1)]

        rg_ex = (hub[:, :, 0] - hub[:, :, 1]) - (vr - vg)
        yb_ex = (0.5 * (hub[:, :, 0] + hub[:, :, 1]) - hub[:, :, 2]) - (0.5 * (vr + vg) - vb)
        d_dark = ((vr + vg + vb) / 3.0) - hub.mean(axis=2)

        p75_rg = float(np.percentile(rg_ex, 75))
        p90_rg = float(np.percentile(rg_ex, 90))
        p75_yb = float(np.percentile(yb_ex, 75))
        p50_dk = float(np.percentile(d_dark, 50))
        r_frac = float(np.mean((rg_ex > 10.5) & (d_dark > 15.0)))
        o_frac = float(np.mean((yb_ex > 8.5) & (rg_ex >= 2.0) & (rg_ex <= 13.0) & (d_dark > 10.0)))

        if p75_rg >= 11.5 or (p90_rg >= 15.5 and r_frac >= 0.18) or (p50_dk >= 44.0 and p90_rg >= 11.5):
            c["pigment"] = "red_painted"
        elif (p75_yb >= 9.5 and o_frac >= 0.18) or (p75_rg >= 6.5 and p75_yb >= 8.0 and p50_dk >= 22.0):
            c["pigment"] = "ochre_wash"
        else:
            c["pigment"] = "unpainted_ink"

        c["color_metrics"] = {
            "dRG_p75": round(p75_rg, 2),
            "dRG_p90": round(p90_rg, 2),
            "dYB_p75": round(p75_yb, 2),
            "dDark_p50": round(p50_dk, 2),
            "red_hub_frac": round(r_frac, 3),
            "ochre_hub_frac": round(o_frac, 3),
        }
        stars.append(c)

    # Deduplicate by nearest physical text row
    row_to_star: dict[int, dict[str, Any]] = {}
    for st in stars:
        best_ri = int(np.argmin([abs(st["cy"] - r["ym"]) for r in rows]))
        if best_ri not in row_to_star or st["area"] > row_to_star[best_ri]["area"]:
            row_to_star[best_ri] = st
    dedup = [row_to_star[ri] for ri in sorted(row_to_star.keys())]
    return dedup, rows


def run_star_segmentation(
    c4: dict[str, Any],
    cod_map: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int, int, str]:
    """Segment all 24 Act V pages (S184..S207) into zero-drop numbered entries R001..R_N."""
    entries: list[dict[str, Any]] = []
    per_page_summary: list[dict[str, Any]] = []
    tot_words = 0
    assigned_words = 0
    all_word_ids: list[str] = []

    for sn in range(ACT5_START, ACT5_END + 1):
        sid = f"S{sn:03d}"
        c4_pg = c4["pages"][sid]
        c4_lines = c4_pg["lines"]
        page_w_tot = sum(len(l["words"]) for l in c4_lines)
        tot_words += page_w_tot
        side = cod_map[sid]["side"]
        folio = cod_map[sid]["folio"]
        hand = c4_pg["quill"]
        folio_num = int("".join(ch for ch in folio if ch.isdigit()))
        quire_half = "Quire20_PreGap_103_108" if folio_num <= 108 else "Quire20_PostGap_111_116"
        # Bifolium pair in 14-leaf Quire 20: f + conjugate_f = 219 (103+116=219 .. 109+110=219)
        conj_f = 219 - folio_num
        bifolium_id = f"B{min(folio_num, conj_f) - 102}"  # B1 (103/116) .. B6 (108/111); B7 (109/110 excised)

        stars, rows = detect_page_stars(sid, c4_lines, side)

        # Map each star to its anchor row index
        row_to_star: dict[int, dict[str, Any]] = {}
        for st in stars:
            ri = int(np.argmin([abs(st["cy"] - r["ym"]) for r in rows]))
            row_to_star[ri] = st
        starred_ris = set(row_to_star.keys())

        unstarred_starts: list[int] = []
        if sid == "S207":
            if rows:
                unstarred_starts = [0]
        elif rows:
            if 0 not in starred_ris:
                if 1 in starred_ris and (row_to_star[1]["cy"] - rows[0]["ym"]) < 34.0 and len(rows[0]["words"]) >= 4:
                    row_to_star[0] = row_to_star.pop(1)
                    starred_ris = set(row_to_star.keys())
                else:
                    unstarred_starts.append(0)
            dys = [rows[i]["ym"] - rows[i - 1]["ym"] for i in range(1, len(rows))]
            med_dy = float(np.median(dys)) if dys else 30.0
            page_x1 = float(np.percentile([r["x1"] for r in rows], 85))
            for ri in range(1, len(rows)):
                if ri in starred_ris or (ri - 1) in starred_ris:
                    continue
                if any(abs(st["cy"] - rows[ri]["ym"]) <= 44.0 for st in stars):
                    continue
                dy = rows[ri]["ym"] - rows[ri - 1]["ym"]
                prev_short = rows[ri - 1]["x1"] < (page_x1 - 240.0)
                w_first = rows[ri]["words"][0] if rows[ri]["words"] else None
                has_gal = False
                if w_first and w_first.get("text"):
                    t = w_first["text"]
                    has_gal = t[0] in "ptkfb" or (len(t) >= 2 and t[1] in "ptkf")
                if dy >= 1.85 * med_dy or (prev_short and dy >= 1.35 * med_dy and has_gal and len(rows[ri]["words"]) >= 6):
                    unstarred_starts.append(ri)

        entry_starts = sorted(set(starred_ris) | set(unstarred_starts)) if sid != "S207" else ([0] if rows else [])
        if not entry_starts and rows:
            entry_starts = [0]

        page_entries_cnt = 0
        page_star_cnt = 0
        page_pig = Counter()
        page_assigned = 0

        for idx_s, ri in enumerate(entry_starts):
            ri_end = entry_starts[idx_s + 1] if idx_s + 1 < len(entry_starts) else len(rows)
            entry_rows = rows[ri:ri_end]
            line_word_lists = [r["words"] for r in entry_rows]
            flat_words = [w for r in entry_rows for w in r["words"]]
            page_assigned += len(flat_words)
            assigned_words += len(flat_words)
            all_word_ids.extend(w["word_id"] for w in flat_words)

            has_star = ri in starred_ris
            st_obj = row_to_star.get(ri) if has_star else None
            pig_cls = st_obj["pigment"] if st_obj else "unstarred"
            if has_star:
                page_star_cnt += 1
                page_pig[pig_cls] += 1
            page_entries_cnt += 1

            entries.append({
                "recipe_id": f"R{len(entries) + 1:03d}",
                "scan_id": sid,
                "folio": folio,
                "folio_num": folio_num,
                "side": side,
                "hand": hand,
                "quire": 20,
                "bifolium_id": bifolium_id,
                "quire_half": quire_half,
                "has_star": has_star,
                "entry_type": "starred_recipe" if has_star else ("terminal_coda" if sid == "S207" else "unstarred_block"),
                "pigment_class": pig_cls,
                "star_bbox": [st_obj["x_min"], st_obj["y_min"], st_obj["x_max"], st_obj["y_max"]] if st_obj else None,
                "star_color_metrics": st_obj["color_metrics"] if st_obj else None,
                "n_lines": len(entry_rows),
                "n_words": len(flat_words),
                "line_word_counts": [len(lw) for lw in line_word_lists],
                "_line_words": line_word_lists,  # transient, stripped before JSON save
            })

        assert page_assigned == page_w_tot, f"Page {sid} zero-drop mismatch: {page_assigned} != {page_w_tot}"
        per_page_summary.append({
            "scan_id": sid,
            "folio": folio,
            "folio_num": folio_num,
            "side": side,
            "hand": hand,
            "bifolium_id": bifolium_id,
            "quire_half": quire_half,
            "n_words": page_w_tot,
            "n_entries": page_entries_cnt,
            "n_starred": page_star_cnt,
            "n_unstarred": page_entries_cnt - page_star_cnt,
            "red_painted": int(page_pig["red_painted"]),
            "ochre_wash": int(page_pig["ochre_wash"]),
            "unpainted_ink": int(page_pig["unpainted_ink"]),
        })

    assert tot_words == assigned_words, f"Global zero-drop failure: {assigned_words} != {tot_words}"
    assert len(all_word_ids) == len(set(all_word_ids)), "Duplicate word_id assigned across entries!"
    wid_sha = hashlib.sha256(",".join(sorted(all_word_ids)).encode("utf-8")).hexdigest()[:16]
    return entries, per_page_summary, tot_words, assigned_words, wid_sha


# ---------------------------------------------------------------------------
# 2. Upstream Provenance Index (Real Rare IDF-Weighted Stem/Core Sharing)
# ---------------------------------------------------------------------------

def classify_upstream_act(sid: str, quill: str) -> str | None:
    sn = int(sid[1:])
    if not (4 <= sn <= 183):
        return None
    if sn <= 114:
        return "Act Ia (Botanical Q0)" if quill == "Q0" else "Act Ib (Botanical Q1)"
    if sn <= 135:
        return "Act II (Wheels)"
    if sn <= 156:
        return "Act III (Baths)"
    if sn <= 159:
        return "85-86 Switchboard"
    return "Act IV (Jars)"


def build_upstream_index(
    c4: dict[str, Any],
    ds: dict[str, Any],
    labels_v4: dict[str, Any],
    cod_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Build codex-wide IDF weights and upstream act/folio rare-stem profiles (S004..S183)."""
    stem_page_df: Counter[str] = Counter()
    core_page_df: Counter[str] = Counter()
    n_pages = len(ds["pages"])

    # Scan-level stem & core sets
    page_stems: dict[str, Counter[str]] = {}
    page_cores: dict[str, Counter[str]] = {}
    for sid, pg in ds["pages"].items():
        sc: Counter[str] = Counter()
        cc: Counter[str] = Counter()
        for l in pg["lines"]:
            for t in l["tokens"]:
                st = t.get("stem", "")
                cr = t.get("core", "")
                if len(st) >= 2:
                    sc[st] += 1
                if len(cr) >= 2:
                    cc[cr] += 1
        page_stems[sid] = sc
        page_cores[sid] = cc
        for s in sc:
            stem_page_df[s] += 1
        for c in cc:
            core_page_df[c] += 1

    # Diagram label tokens from labels_v4 give a 1.5x specificity bonus when shared
    label_stems_by_scan: dict[str, set[str]] = defaultdict(set)
    for rec in labels_v4.get("labels", []):
        sid = rec.get("scan_id", "")
        txt = rec.get("v3_text") or rec.get("text") or ""
        if sid and len(txt) >= 2:
            label_stems_by_scan[sid].add(txt)
            # Also add simple stripped stem (strip leading eh/th/e/t/p and trailing qo/o)
            for pfx in ("eh", "th", "pi", "ef", "pe", "e", "t", "p", "q", "g", "a", "o", "b", "k"):
                if txt.startswith(pfx) and len(txt) - len(pfx) >= 3:
                    label_stems_by_scan[sid].add(txt[len(pfx):])
                    break

    # Rare/informative catalog stems: df <= 25 across 205 pages (high topical specificity)
    rare_stem_idf: dict[str, float] = {}
    for st, df in stem_page_df.items():
        if 2 <= df <= 25:
            rare_stem_idf[st] = math.log((n_pages + 1.0) / (df + 1.0))

    rare_core_idf: dict[str, float] = {}
    for cr, df in core_page_df.items():
        if 2 <= df <= 25:
            rare_core_idf[cr] = math.log((n_pages + 1.0) / (df + 1.0))

    # Build upstream act & folio vectors over rare stems + rare cores
    act_stem_weights: dict[str, dict[str, float]] = {a: defaultdict(float) for a in UPSTREAM_ACTS}
    act_norms: dict[str, float] = {}
    scan_meta: dict[str, dict[str, Any]] = {}
    scan_stem_weights: dict[str, dict[str, float]] = {}
    scan_norms: dict[str, float] = {}

    for sn in range(4, 184):
        sid = f"S{sn:03d}"
        if sid not in c4["pages"] or sid not in ds["pages"]:
            continue
        q = c4["pages"][sid]["quill"]
        act = classify_upstream_act(sid, q)
        if not act:
            continue
        scan_meta[sid] = {
            "scan_id": sid,
            "folio": cod_map[sid]["folio"],
            "act": act,
            "hand": q,
        }
        sw: dict[str, float] = {}
        lbls = label_stems_by_scan.get(sid, set())
        for st, cnt in page_stems[sid].items():
            idf = rare_stem_idf.get(st)
            if idf is not None:
                bonus = 1.5 if st in lbls else 1.0
                w = (1.0 + math.log(cnt)) * idf * bonus
                sw[f"s:{st}"] = w
                act_stem_weights[act][f"s:{st}"] += w
        for cr, cnt in page_cores[sid].items():
            idf = rare_core_idf.get(cr)
            if idf is not None:
                w = 0.6 * (1.0 + math.log(cnt)) * idf
                sw[f"c:{cr}"] = w
                act_stem_weights[act][f"c:{cr}"] += w
        scan_stem_weights[sid] = sw
        scan_norms[sid] = math.sqrt(sum(v * v for v in sw.values())) + 1e-9

    # Normalize act vectors (sublinear TF on act totals * IDF -> cosine norm so 85-86 Switchboard & Act II are fairly scaled!)
    act_norm_vecs: dict[str, dict[str, float]] = {}
    for act in UPSTREAM_ACTS:
        raw_v = act_stem_weights[act]
        # Dampen act-volume dominance via log(1 + raw_weight) so act size (3 scans vs 63 scans) doesn't distort cosine
        damped = {k: math.log1p(v) for k, v in raw_v.items()}
        norm = math.sqrt(sum(v * v for v in damped.values())) + 1e-9
        act_norm_vecs[act] = {k: v / norm for k, v in damped.items()}
        act_norms[act] = norm

    # Set of all rare upstream stems (df <= 25 and occurring in S004..S183)
    upstream_rare_stems = {
        k[2:] for act in UPSTREAM_ACTS for k in act_stem_weights[act] if k.startswith("s:")
    }

    return {
        "rare_stem_idf": rare_stem_idf,
        "rare_core_idf": rare_core_idf,
        "act_norm_vecs": act_norm_vecs,
        "scan_stem_weights": scan_stem_weights,
        "scan_norms": scan_norms,
        "scan_meta": scan_meta,
        "upstream_rare_stems": upstream_rare_stems,
        "stem_page_df": stem_page_df,
    }


def score_recipe_provenance(
    r_tokens: list[dict[str, Any]],
    up_idx: dict[str, Any],
) -> tuple[dict[str, float], dict[str, int], str, list[dict[str, Any]]]:
    """Compute genuine rare-stem IDF-cosine provenance of one recipe against all 6 upstream acts & top 3 folios."""
    rare_stem_idf = up_idx["rare_stem_idf"]
    rare_core_idf = up_idx["rare_core_idf"]
    r_stems = Counter(t["stem"] for t in r_tokens if len(t.get("stem", "")) >= 2)
    r_cores = Counter(t["core"] for t in r_tokens if len(t.get("core", "")) >= 2)

    r_vec: dict[str, float] = {}
    for st, cnt in r_stems.items():
        idf = rare_stem_idf.get(st)
        if idf is not None:
            r_vec[f"s:{st}"] = (1.0 + math.log(cnt)) * idf
    for cr, cnt in r_cores.items():
        idf = rare_core_idf.get(cr)
        if idf is not None:
            r_vec[f"c:{cr}"] = 0.6 * (1.0 + math.log(cnt)) * idf

    r_norm = math.sqrt(sum(v * v for v in r_vec.values()))
    act_scores: dict[str, float] = {}
    act_shared_cnts: dict[str, int] = {}

    if r_norm < 1e-9:
        for act in UPSTREAM_ACTS:
            act_scores[act] = 0.0
            act_shared_cnts[act] = 0
        return act_scores, act_shared_cnts, "Unlinked_Endogenous", []

    for act in UPSTREAM_ACTS:
        avec = up_idx["act_norm_vecs"][act]
        dot = 0.0
        sh_stems = 0
        for k, rv in r_vec.items():
            av = avec.get(k)
            if av is not None:
                dot += rv * av
                if k.startswith("s:"):
                    sh_stems += 1
        act_scores[act] = round(dot / r_norm, 5)
        act_shared_cnts[act] = sh_stems

    best_act = max(UPSTREAM_ACTS, key=lambda a: (act_scores[a], act_shared_cnts[a]))
    if act_scores[best_act] <= 0.0:
        best_act = "Unlinked_Endogenous"

    # Top 3 specific upstream folios by rare-stem/core cosine
    folio_hits = []
    for sid, svec in up_idx["scan_stem_weights"].items():
        dot = 0.0
        shared_s = []
        for k, rv in r_vec.items():
            sv = svec.get(k)
            if sv is not None:
                dot += rv * sv
                if k.startswith("s:"):
                    shared_s.append((rv * sv, k[2:]))
        if dot > 0.0 and shared_s:
            cos = dot / (r_norm * up_idx["scan_norms"][sid])
            shared_s.sort(reverse=True)
            sm = up_idx["scan_meta"][sid]
            folio_hits.append((
                cos,
                len(shared_s),
                {
                    "scan_id": sid,
                    "folio": sm["folio"],
                    "act": sm["act"],
                    "cosine": round(cos, 4),
                    "n_shared_rare_stems": len(shared_s),
                    "shared_stems": [s for _, s in shared_s[:6]],
                },
            ))
    folio_hits.sort(key=lambda x: (x[0], x[1]), reverse=True)
    top_folios = [item[2] for item in folio_hits[:3]]
    return act_scores, act_shared_cnts, best_act, top_folios


# ---------------------------------------------------------------------------
# 3. Token Enrichment, Execution-Time Pipeline, Controlled FDR & 5-Slot Grammar
# ---------------------------------------------------------------------------

def assign_grammar_state(tok: dict[str, Any], is_recipe_first_word: bool, is_recipe_last_word: bool) -> str:
    """Purely morphological 5-state functional role assignment (zero fabricated glosses)."""
    slot = tok.get("slot", "MEDIAL")
    wpos = tok.get("word_pos", "CONTENT_STEM")
    pfx = tok.get("pfx", "")
    sfx = tok.get("sfx", "")
    has_tall = bool(tok.get("has_tall_core"))
    v3t = tok.get("v3_text", "")
    starts_gal = bool(v3t) and (v3t[0] in GALLOWS_CHARS or (len(v3t) >= 2 and v3t[1] in GALLOWS_CHARS))

    if is_recipe_first_word or wpos == "HEADER_OPEN" or (slot == "OPEN" and (starts_gal or has_tall)):
        return "G0_HEADER_INIT"
    if is_recipe_last_word or wpos == "CADENCE_CLOSER" or slot == "CLOSE":
        return "G4_CADENCE_CLOSE"
    if wpos in OP_POS_SET or sfx == "qo" or pfx in ("eh", "th"):
        return "G1_OPERATOR_FRAME"
    if wpos in NOM_POS_SET:
        return "G2_NOMINAL_SUBSTRATE"
    return "G3_PROCESS_MODIFIER"


def compute_execution_pipeline_and_fdr(
    recipes: list[dict[str, Any]],
    dd_map: dict[str, dict[str, Any]],
    word_pos_map: dict[str, str],
    desk_mapper: tuple,
    up_idx: dict[str, Any],
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Compute per-recipe enrichment, t=[0,1] execution curves, controlled Line-0 vs Interior FDR, and 5-Slot Grammar."""
    tall_set, row_to_idx, nuc_to_idx, term_to_idx, a_rects, b_rects = desk_mapper
    upstream_rare_stems = up_idx["upstream_rare_stems"]

    # Enrich every token in every recipe
    for r in recipes:
        enriched_lines: list[list[dict[str, Any]]] = []
        flat_toks: list[dict[str, Any]] = []
        block_ctr: Counter[str] = Counter()
        stem_ctr: Counter[str] = Counter()

        for li, lw in enumerate(r["_line_words"]):
            eline: list[dict[str, Any]] = []
            for wi, w in enumerate(lw):
                wid = w["word_id"]
                dt = dd_map.get(wid, {})
                v3t = dt.get("v3_text") or w.get("v3_text") or w.get("text") or ""
                pfx = dt.get("pfx", "")
                stem = dt.get("stem", v3t)
                sfx = dt.get("sfx", "")
                core = dt.get("core", stem)
                slot = dt.get("slot", "MEDIAL")
                surp = float(dt.get("surprise_bits", 0.0))
                wpos = word_pos_map.get(v3t, "CONTENT_STEM")
                a_blk, b_blk, has_tall = map_word_to_desk_blocks(
                    v3t, tall_set, row_to_idx, nuc_to_idx, term_to_idx, a_rects, b_rects
                )
                if a_blk:
                    block_ctr[a_blk] += 1
                if b_blk:
                    block_ctr[b_blk] += 1
                if len(stem) >= 2:
                    stem_ctr[stem] += 1

                tok = {
                    "word_id": wid,
                    "v3_text": v3t,
                    "pfx": pfx,
                    "stem": stem,
                    "sfx": sfx,
                    "core": core,
                    "slot": slot,
                    "word_pos": wpos,
                    "surprise_bits": surp,
                    "a_block": a_blk,
                    "b_block": b_blk,
                    "has_tall_core": has_tall,
                    "is_gallows_init": bool(v3t) and (v3t[0] in GALLOWS_CHARS),
                    "is_qo": (sfx == "qo") or v3t.endswith("qo") or v3t.startswith("qo"),
                    "is_eh_th": pfx in ("eh", "th"),
                    "is_op": wpos in OP_POS_SET,
                    "is_nom": wpos in NOM_POS_SET,
                    "is_rare_upstream": stem in upstream_rare_stems,
                    "line_idx_in_recipe": li,
                    "pos_in_line": wi,
                }
                eline.append(tok)
                flat_toks.append(tok)
            enriched_lines.append(eline)

        # Mark adjacent repetition / stem-echo cascade
        n_tok = len(flat_toks)
        for ti, tok in enumerate(flat_toks):
            prev_same = ti > 0 and (
                (len(tok["stem"]) >= 2 and tok["stem"] == flat_toks[ti - 1]["stem"])
                or (len(tok["core"]) >= 2 and tok["core"] == flat_toks[ti - 1]["core"])
            )
            tok["is_repeat_cascade"] = prev_same
            tok["g_state"] = assign_grammar_state(tok, ti == 0, ti == n_tok - 1)

        op_cnt = sum(1 for t in flat_toks if t["is_op"])
        nom_cnt = sum(1 for t in flat_toks if t["is_nom"])
        qo_cnt = sum(1 for t in flat_toks if t["is_qo"])
        ehth_cnt = sum(1 for t in flat_toks if t["is_eh_th"])
        tall_cnt = sum(1 for t in flat_toks if t["has_tall_core"])
        rep_cnt = sum(1 for t in flat_toks if t["is_repeat_cascade"])
        a_op_cnt = sum(1 for t in flat_toks if t["a_block"] in ("A_R04", "A_R12", "A_R03"))
        b_nom_cnt = sum(1 for t in flat_toks if t["b_block"] in ("B_R02", "B_R03"))

        r["op_count"] = op_cnt
        r["nom_count"] = nom_cnt
        r["op_nom"] = round((op_cnt + 1.0) / (nom_cnt + 1.0), 4)
        r["qo_rate"] = round(qo_cnt / max(1, n_tok), 4)
        r["eh_th_rate"] = round(ehth_cnt / max(1, n_tok), 4)
        r["tall_init_rate"] = round(tall_cnt / max(1, n_tok), 4)
        r["repeat_cascade_rate"] = round(rep_cnt / max(1, n_tok), 4)
        r["desk_a_op_share"] = round(a_op_cnt / max(1, n_tok), 4)
        r["desk_b_nom_share"] = round(b_nom_cnt / max(1, n_tok), 4)
        r["mean_surprise_bits"] = round(float(np.mean([t["surprise_bits"] for t in flat_toks])) if flat_toks else 0.0, 3)
        r["desk_chart_top_blocks"] = [{"block": b, "count": int(c)} for b, c in block_ctr.most_common(4)]
        r["top_stems"] = [s for s, _ in stem_ctr.most_common(8)]
        r["opener_word"] = flat_toks[0]["v3_text"] if flat_toks else ""
        r["opener_stem"] = flat_toks[0]["stem"] if flat_toks else ""
        r["closer_word"] = flat_toks[-1]["v3_text"] if flat_toks else ""

        # Compact 5-stage structural trace per recipe
        stage_trace = []
        for si in range(5):
            lo = int(math.floor(si * n_tok / 5.0))
            hi = int(math.floor((si + 1) * n_tok / 5.0))
            seg = flat_toks[lo:hi] if hi > lo else flat_toks[min(lo, n_tok - 1):min(lo + 1, n_tok)]
            dom_state = Counter(t["g_state"] for t in seg).most_common(1)[0][0] if seg else "G2_NOMINAL_SUBSTRATE"
            stage_trace.append({
                "stage": STAGE_NAMES[si],
                "n_tok": len(seg),
                "dom_state": dom_state,
                "sample_tokens": [t["v3_text"] for t in seg[:3]],
            })
        r["stage_trace"] = stage_trace

        # Real upstream provenance
        act_sc, act_cnts, prim_act, top_fols = score_recipe_provenance(flat_toks, up_idx)
        r["upstream_act_scores"] = act_sc
        r["upstream_act_shared_counts"] = act_cnts
        r["primary_upstream_act"] = prim_act
        r["provenance"] = prim_act
        r["top_upstream_folios"] = top_fols

        r["_enriched_lines"] = enriched_lines
        r["_flat_toks"] = flat_toks

    # ------------------------------------------------------------------
    # A. Normalized Execution-Time Pipeline t in [0.0, 1.0] (10,000 perms + BH FDR)
    # ------------------------------------------------------------------
    multiline_starred = [r for r in recipes if r["has_star"] and r["n_lines"] >= 2 and r["n_words"] >= 8]

    signal_specs = [
        ("gallows_init_rate", "Gallows Opener (p/t/k/f)", lambda t: 1.0 if t["is_gallows_init"] else 0.0),
        ("tall_core_rate", "Desk-Chart Tall-Core Cell", lambda t: 1.0 if t["has_tall_core"] else 0.0),
        ("op_rate", "Operational Class (Op)", lambda t: 1.0 if t["is_op"] else 0.0),
        ("nom_rate", "Nominal Substrate (Nom)", lambda t: 1.0 if t["is_nom"] else 0.0),
        ("qo_rate", "-qo Operational Burst", lambda t: 1.0 if t["is_qo"] else 0.0),
        ("eh_th_rate", "eh-/th- Operator Prefix", lambda t: 1.0 if t["is_eh_th"] else 0.0),
        ("repeat_cascade_rate", "Adjacent Stem-Echo Cascade", lambda t: 1.0 if t["is_repeat_cascade"] else 0.0),
        ("rare_upstream_rate", "Rare Upstream Act I-IV Stem", lambda t: 1.0 if t["is_rare_upstream"] else 0.0),
        ("desk_a_op_rate", "Desk-Chart Op Quadrant (A_R04/R12)", lambda t: 1.0 if t["a_block"] in ("A_R04", "A_R12") else 0.0),
        ("desk_b_nom_rate", "Desk-Chart Closed-Coda (B_R02/R03)", lambda t: 1.0 if t["b_block"] in ("B_R02", "B_R03") else 0.0),
        ("word_len", "Word Length (graphemes)", lambda t: float(len(t["v3_text"]))),
        ("surprise_bits", "De-Drifted Token Surprise (bits)", lambda t: float(t["surprise_bits"])),
    ]

    # Pre-aggregate per-recipe values into 5 stages and 10 deciles
    n_ms = len(multiline_starred)
    n_sig = len(signal_specs)
    stage_mat = np.zeros((n_ms, 5, n_sig), dtype=np.float64)
    decile_mat = np.zeros((n_ms, 10, n_sig), dtype=np.float64)

    for ri_idx, r in enumerate(multiline_starred):
        toks = r["_flat_toks"]
        nt = len(toks)
        vals = np.zeros((nt, n_sig), dtype=np.float64)
        for ti, tok in enumerate(toks):
            for si, (_, _, fn) in enumerate(signal_specs):
                vals[ti, si] = fn(tok)
        ts = np.linspace(0.0, 1.0 - 1e-9, nt)
        b5 = np.minimum((ts * 5.0).astype(int), 4)
        b10 = np.minimum((ts * 10.0).astype(int), 9)
        for k in range(5):
            m = b5 == k
            stage_mat[ri_idx, k, :] = vals[m].mean(axis=0) if np.any(m) else np.nan
        for k in range(10):
            m = b10 == k
            decile_mat[ri_idx, k, :] = vals[m].mean(axis=0) if np.any(m) else np.nan

    # Mean curves across recipes
    stage_means = np.nanmean(stage_mat, axis=0)   # (5, n_sig)
    decile_means = np.nanmean(decile_mat, axis=0) # (10, n_sig)

    # 10,000-permutation test across the 5 stage means per recipe:
    # Under null (no positional structure across t), within each recipe the 5 stage values are exchangeable.
    # Test statistic = F-like between-stage variance across the 5 stages (sum_k (mean_k - grand_mean)^2)
    # Vectorized over N_PERMS = 10,000!
    stage_clean = np.where(np.isnan(stage_mat), np.nanmean(stage_mat, axis=1, keepdims=True), stage_mat)
    # Center each recipe across its 5 stages so only positional contrast remains
    stage_centered = stage_clean - stage_clean.mean(axis=1, keepdims=True)  # (n_ms, 5, n_sig)
    obs_stage_means = stage_centered.mean(axis=0)  # (5, n_sig)
    obs_var = np.sum(obs_stage_means ** 2, axis=0) # (n_sig,)

    # Pre-generate all 5! = 120 permutations of [0,1,2,3,4] and index randomly for blazing speed!
    from itertools import permutations
    perms_5 = np.array(list(permutations(range(5))), dtype=np.int32)  # (120, 5)
    null_vars = np.empty((N_PERMS, n_sig), dtype=np.float64)
    batch_sz = 500
    for b0 in range(0, N_PERMS, batch_sz):
        bs = min(batch_sz, N_PERMS - b0)
        # pick random permutation index for each (perm_trial, recipe)
        p_idx = rng.integers(0, 120, size=(bs, n_ms))
        perm_orders = perms_5[p_idx]  # (bs, n_ms, 5)
        # Gather: for each stage k in 0..4, sum stage_centered[r, perm_orders[b, r, k], s]
        acc = np.zeros((bs, 5, n_sig), dtype=np.float64)
        rec_arange = np.arange(n_ms)[None, :]
        for k in range(5):
            gathered = stage_centered[rec_arange, perm_orders[:, :, k], :]  # (bs, n_ms, n_sig)
            acc[:, k, :] = gathered.mean(axis=1)
        null_vars[b0:b0 + bs, :] = np.sum(acc ** 2, axis=1)

    p_exec = (np.sum(null_vars >= obs_var[None, :], axis=0) + 1.0) / (N_PERMS + 1.0)
    q_exec = bh_fdr(p_exec)

    decile_x = np.linspace(0.05, 0.95, 10)
    execution_signals = []
    for si, (key, label, _) in enumerate(signal_specs):
        col_dec = decile_means[:, si]
        if float(np.std(col_dec)) < 1e-12:
            rho, sp_p = 0.0, 1.0
        else:
            rho, sp_p = spearmanr(decile_x, col_dec)
        s_vals = [round(float(x), 5) for x in stage_means[:, si]]
        d_vals = [round(float(x), 5) for x in decile_means[:, si]]
        peak_stage = STAGE_NAMES[int(np.argmax(stage_means[:, si]))]
        trough_stage = STAGE_NAMES[int(np.argmin(stage_means[:, si]))]
        null_m = float(null_vars[:, si].mean())
        null_s = float(null_vars[:, si].std(ddof=1)) + 1e-12
        z_pos = float((obs_var[si] - null_m) / null_s)
        execution_signals.append({
            "signal": key,
            "label": label,
            "stage_means": s_vals,
            "decile_means": d_vals,
            "peak_stage": peak_stage,
            "trough_stage": trough_stage,
            "s1_vs_s3_ratio": round(float((stage_means[0, si] + 1e-6) / (stage_means[2, si] + 1e-6)), 3),
            "s5_vs_s3_ratio": round(float((stage_means[4, si] + 1e-6) / (stage_means[2, si] + 1e-6)), 3),
            "decile_spearman_rho": round(float(rho), 4),
            "decile_spearman_p": round(float(sp_p), 6),
            "positional_z": round(z_pos, 3),
            "p_perm": float(p_exec[si]),
            "q_bh": float(q_exec[si]),
            "sig_fdr_05": bool(q_exec[si] < 0.05),
        })

    # ------------------------------------------------------------------
    # B. Controlled Recipe-First-Line Opener vs Recipe-Interior-Line Opener (10,000 perms + BH FDR)
    # ------------------------------------------------------------------
    # Strictly compare Line 0 word-0 vs Line >= 1 word-0 (controlling for line-initial position!)
    # AND also compare Line 0 full-line tokens vs Interior full-line tokens for stems.
    # For each starred multi-line recipe, we have L_r lines; exactly 1 line is Line 0 (header), L_r-1 are interior.
    # Permutation null: within EACH starred multi-line recipe, randomly pick which 1 of its L_r lines is the header!
    # This strictly controls for recipe length, hand, folio, and line-initial position!
    ctrl_recipes = [r for r in recipes if r["has_star"] and r["n_lines"] >= 2]
    n_ctrl = len(ctrl_recipes)

    opener_feature_specs = [
        ("gallows_ptkf", "Any Gallows Opener (p/t/k/f)", lambda t: 1.0 if t["is_gallows_init"] else 0.0),
        ("opener_t", "t-Opener (G10 loop-stem)", lambda t: 1.0 if t["v3_text"].startswith("t") else 0.0),
        ("opener_p", "p-Opener (G12 gallows)", lambda t: 1.0 if t["v3_text"].startswith("p") else 0.0),
        ("opener_f", "f-Opener (G13 gallows)", lambda t: 1.0 if t["v3_text"].startswith("f") else 0.0),
        ("opener_k", "k-Opener (G09 gallows)", lambda t: 1.0 if t["v3_text"].startswith("k") else 0.0),
        ("tall_core_cell", "Desk-Chart Tall-Core Row", lambda t: 1.0 if t["has_tall_core"] else 0.0),
        ("desk_A_R12", "Desk-Chart Block A_R12 (Tall-Core)", lambda t: 1.0 if t["a_block"] == "A_R12" else 0.0),
        ("desk_A_R04", "Desk-Chart Block A_R04 (Bench-Loop)", lambda t: 1.0 if t["a_block"] == "A_R04" else 0.0),
        ("desk_A_R03", "Desk-Chart Block A_R03 (Tall-Init)", lambda t: 1.0 if t["a_block"] == "A_R03" else 0.0),
        ("pfx_eh_th", "eh-/th- Operator Prefix", lambda t: 1.0 if t["is_eh_th"] else 0.0),
        ("sfx_qo", "-qo Operational Suffix/Form", lambda t: 1.0 if t["is_qo"] else 0.0),
        ("pos_op", "Operational POS (Op)", lambda t: 1.0 if t["is_op"] else 0.0),
        ("pos_nom", "Nominal POS (Nom)", lambda t: 1.0 if t["is_nom"] else 0.0),
        ("rare_upstream", "Rare Upstream Act I-IV Stem", lambda t: 1.0 if t["is_rare_upstream"] else 0.0),
    ]
    n_of = len(opener_feature_specs)

    # Flatten all line-openers with recipe index and line_idx_in_recipe
    rec_offsets = []
    rec_lengths = []
    line_opener_feats = []
    line_opener_stems = []
    cur = 0
    for r in ctrl_recipes:
        elines = [el for el in r["_enriched_lines"] if el]
        if len(elines) < 2:
            continue
        rec_offsets.append(cur)
        rec_lengths.append(len(elines))
        for el in elines:
            w0 = el[0]
            line_opener_feats.append([fn(w0) for _, _, fn in opener_feature_specs])
            line_opener_stems.append(w0["stem"] if len(w0["stem"]) >= 2 else "")
            cur += 1

    rec_offsets_a = np.asarray(rec_offsets, dtype=np.int32)
    rec_lengths_a = np.asarray(rec_lengths, dtype=np.int32)
    n_eff_ctrl = len(rec_offsets_a)
    tot_lines = cur
    feat_mat = np.asarray(line_opener_feats, dtype=np.float64)  # (tot_lines, n_of)

    obs_hdr_sum = feat_mat[rec_offsets_a].sum(axis=0)  # Line 0 is at rec_offsets_a
    tot_feat_sum = feat_mat.sum(axis=0)
    obs_int_sum = tot_feat_sum - obs_hdr_sum
    n_hdr_lines = float(n_eff_ctrl)
    n_int_lines = float(tot_lines - n_eff_ctrl)

    obs_hdr_rate = obs_hdr_sum / n_hdr_lines
    obs_int_rate = obs_int_sum / n_int_lines
    obs_diff = obs_hdr_rate - obs_int_rate

    # Vectorized 10,000 within-recipe line permutations (randomly choose 1 header line per recipe)
    # Using uniform integer draw in [0, L_r) per recipe!
    u_rand = rng.random((N_PERMS, n_eff_ctrl))
    pick_in_rec = (u_rand * rec_lengths_a[None, :]).astype(np.int32)
    pick_global = rec_offsets_a[None, :] + pick_in_rec  # (N_PERMS, n_eff_ctrl)

    null_hdr_sums = np.empty((N_PERMS, n_of), dtype=np.float64)
    for b0 in range(0, N_PERMS, 500):
        bs = min(500, N_PERMS - b0)
        null_hdr_sums[b0:b0 + bs, :] = feat_mat[pick_global[b0:b0 + bs]].sum(axis=1)

    null_hdr_rates = null_hdr_sums / n_hdr_lines
    null_int_rates = (tot_feat_sum[None, :] - null_hdr_sums) / n_int_lines
    null_diffs = null_hdr_rates - null_int_rates

    # Two-sided exact permutation p-values
    p_feat = (np.sum(np.abs(null_diffs) >= np.abs(obs_diff)[None, :] - 1e-12, axis=0) + 1.0) / (N_PERMS + 1.0)
    q_feat = bh_fdr(p_feat)

    opener_feature_results = []
    for fi, (fid, flbl, _) in enumerate(opener_feature_specs):
        nm = float(null_diffs[:, fi].mean())
        ns = float(null_diffs[:, fi].std(ddof=1)) + 1e-12
        z_val = float((obs_diff[fi] - nm) / ns)
        rr = float((obs_hdr_rate[fi] + 1e-4) / (obs_int_rate[fi] + 1e-4))
        opener_feature_results.append({
            "feature_id": fid,
            "label": flbl,
            "header_count": int(obs_hdr_sum[fi]),
            "header_n": int(n_hdr_lines),
            "header_rate": round(float(obs_hdr_rate[fi]), 5),
            "interior_count": int(obs_int_sum[fi]),
            "interior_n": int(n_int_lines),
            "interior_rate": round(float(obs_int_rate[fi]), 5),
            "rate_ratio": round(rr, 3),
            "log2_rr": round(math.log2(rr), 3),
            "z_score": round(z_val, 3),
            "direction": "header_enriched" if obs_diff[fi] >= 0 else "interior_enriched",
            "p_perm": float(p_feat[fi]),
            "q_bh": float(q_feat[fi]),
            "sig_fdr_05": bool(q_feat[fi] < 0.05),
        })
    opener_feature_results.sort(key=lambda x: (x["q_bh"], -abs(x["z_score"])))

    # Stem-level Header-Line vs Interior-Line Opener Battery (top 50 stems occurring >= 6 times at line-initial)
    stem_line_ctr = Counter(s for s in line_opener_stems if s)
    top_opener_stems = [s for s, c in stem_line_ctr.most_common(50) if c >= 6]
    n_st = len(top_opener_stems)
    stem_to_col = {s: i for i, s in enumerate(top_opener_stems)}
    stem_mat = np.zeros((tot_lines, n_st), dtype=np.float64)
    for li_g, s in enumerate(line_opener_stems):
        col = stem_to_col.get(s)
        if col is not None:
            stem_mat[li_g, col] = 1.0

    obs_st_hdr = stem_mat[rec_offsets_a].sum(axis=0)
    tot_st = stem_mat.sum(axis=0)
    obs_st_int = tot_st - obs_st_hdr
    obs_st_diff = (obs_st_hdr / n_hdr_lines) - (obs_st_int / n_int_lines)

    null_st_hdr = np.empty((N_PERMS, n_st), dtype=np.float64)
    for b0 in range(0, N_PERMS, 500):
        bs = min(500, N_PERMS - b0)
        null_st_hdr[b0:b0 + bs, :] = stem_mat[pick_global[b0:b0 + bs]].sum(axis=1)
    null_st_diff = (null_st_hdr / n_hdr_lines) - ((tot_st[None, :] - null_st_hdr) / n_int_lines)
    p_st_perm = (np.sum(np.abs(null_st_diff) >= np.abs(obs_st_diff)[None, :] - 1e-12, axis=0) + 1.0) / (N_PERMS + 1.0)
    q_st_perm = bh_fdr(p_st_perm)

    # Also compute exact hypergeometric p & BH q for cross-validation
    p_st_hyp = [
        float(hypergeom.sf(int(obs_st_hdr[i]) - 1, int(tot_lines), int(tot_st[i]), int(n_hdr_lines)))
        if obs_st_diff[i] >= 0
        else float(hypergeom.cdf(int(obs_st_hdr[i]), int(tot_lines), int(tot_st[i]), int(n_hdr_lines)))
        for i in range(n_st)
    ]
    q_st_hyp = bh_fdr(p_st_hyp)

    opener_stem_results = []
    for i, st in enumerate(top_opener_stems):
        hr = float(obs_st_hdr[i] / n_hdr_lines)
        ir = float(obs_st_int[i] / n_int_lines)
        rr = (hr + 1e-4) / (ir + 1e-4)
        z_v = float((obs_st_diff[i] - null_st_diff[:, i].mean()) / (null_st_diff[:, i].std(ddof=1) + 1e-12))
        opener_stem_results.append({
            "stem": st,
            "header_count": int(obs_st_hdr[i]),
            "interior_count": int(obs_st_int[i]),
            "total_line_opener_count": int(tot_st[i]),
            "header_rate": round(hr, 5),
            "interior_rate": round(ir, 5),
            "rate_ratio": round(rr, 3),
            "log2_rr": round(math.log2(rr), 3),
            "z_score": round(z_v, 3),
            "direction": "header_enriched" if obs_st_diff[i] >= 0 else "interior_enriched",
            "p_perm": float(p_st_perm[i]),
            "q_bh": float(q_st_perm[i]),
            "p_hypergeom": float(p_st_hyp[i]),
            "q_hypergeom": float(q_st_hyp[i]),
            "sig_fdr_05": bool(q_st_perm[i] < 0.05),
        })
    opener_stem_results.sort(key=lambda x: (x["q_bh"], -abs(x["z_score"])))

    # ------------------------------------------------------------------
    # C. Canonical 5-Slot Recipe Formula Grammar & Transition Matrix + Idioms
    # ------------------------------------------------------------------
    st_idx_map = {s: i for i, s in enumerate(GRAMMAR_STATES)}
    trans_counts = np.zeros((5, 5), dtype=np.int64)
    state_counts = np.zeros(5, dtype=np.int64)

    starred_seqs: list[np.ndarray] = []
    bigram_ctr: Counter[tuple[str, str]] = Counter()
    bigram_rec_df: dict[tuple[str, str], set[str]] = defaultdict(set)
    bigram_stage_pos: dict[tuple[str, str], list[float]] = defaultdict(list)
    trigram_ctr: Counter[tuple[str, str, str]] = Counter()
    trigram_rec_df: dict[tuple[str, str, str], set[str]] = defaultdict(set)

    for r in recipes:
        if not r["has_star"]:
            continue
        toks = r["_flat_toks"]
        nt = len(toks)
        if nt < 2:
            continue
        seq = np.array([st_idx_map[t["g_state"]] for t in toks], dtype=np.int32)
        starred_seqs.append(seq)
        for s_i in seq:
            state_counts[s_i] += 1
        for a, b in zip(seq[:-1], seq[1:]):
            trans_counts[a, b] += 1

        # De-drifted stem idioms (skip 1-char stems)
        for i in range(nt - 1):
            s1, s2 = toks[i]["stem"], toks[i + 1]["stem"]
            if len(s1) >= 2 and len(s2) >= 2:
                bg = (s1, s2)
                bigram_ctr[bg] += 1
                bigram_rec_df[bg].add(r["recipe_id"])
                bigram_stage_pos[bg].append(i / max(1.0, nt - 1.0))
        for i in range(nt - 2):
            s1, s2, s3 = toks[i]["stem"], toks[i + 1]["stem"], toks[i + 2]["stem"]
            if len(s1) >= 2 and len(s2) >= 2 and len(s3) >= 2:
                tg = (s1, s2, s3)
                trigram_ctr[tg] += 1
                trigram_rec_df[tg].add(r["recipe_id"])

    def _entropy_from_counts(tc: np.ndarray) -> tuple[float, float, float]:
        tot_t = float(tc.sum())
        row_s = tc.sum(axis=1).astype(np.float64)
        col_s = tc.sum(axis=0).astype(np.float64)
        p_next = col_s / tot_t
        h_uni = -float(np.sum(p_next[p_next > 0] * np.log2(p_next[p_next > 0])))
        h_cond = 0.0
        for i in range(5):
            if row_s[i] > 0:
                p_row = tc[i] / row_s[i]
                h_row = -float(np.sum(p_row[p_row > 0] * np.log2(p_row[p_row > 0])))
                h_cond += (row_s[i] / tot_t) * h_row
        return h_uni, h_cond, h_uni - h_cond

    h_uni, h_cond, h_red = _entropy_from_counts(trans_counts)
    trans_probs = trans_counts / np.maximum(trans_counts.sum(axis=1, keepdims=True), 1)

    # 10,000-permutation null for conditional entropy reduction (shuffle interior tokens within each recipe,
    # keeping length and exact state multiset per recipe fixed; or shuffle entire recipe sequence!)
    # We test BOTH: full-sequence within-recipe order shuffle (tests full 5-slot grammar ordering)
    # and interior-only order shuffle (tests G1/G2/G3 transition grammar excluding fixed start/end).
    # Pre-concatenate into flat array with boundaries for fast numpy permutation
    flat_all = np.concatenate(starred_seqs)
    seq_lens = np.array([len(s) for s in starred_seqs], dtype=np.int32)
    # Use vectorized index shuffle within each recipe via random keys + lexsort? Even faster:
    # For 314 recipes totaling ~9500 tokens, doing 2000 or 10000 shuffles in a compact loop over slices?
    # Let's vectorize cleanly with a fixed-length padded matrix (n_rec x max_len) or block shuffle!
    n_seq = len(starred_seqs)
    max_len = int(seq_lens.max())
    # Actually 10,000 permutations of ~9,500 tokens via random keys + grouped argsort or direct padded sort:
    # Even simpler & exact: shuffle all pairs across recipes keeping each recipe's own state counts:
    # For each recipe of length L, permuting its tokens independently is equivalent to drawing without replacement.
    # Let's do fast vectorized numpy batching on recipes padded to max_len (only ~120 cols max -> 314x120 = 37k entries):
    pad_mat = np.full((n_seq, max_len), -1, dtype=np.int16)
    for i, s in enumerate(starred_seqs):
        pad_mat[i, :len(s)] = s
    valid_mask = pad_mat >= 0  # (n_seq, max_len)
    valid_next = valid_mask[:, :-1] & valid_mask[:, 1:]

    null_h_red = np.empty(N_PERMS, dtype=np.float64)
    # Batch 100 trials at a time -> 100 iterations, takes < 1.5 seconds!
    rec_idx_grid = np.arange(n_seq)[:, None]
    for trial in range(N_PERMS):
        keys = rng.random((n_seq, max_len))
        keys[~valid_mask] = 2.0  # keep padding strictly at end
        ord_idx = np.argsort(keys, axis=1)
        shuf = pad_mat[rec_idx_grid, ord_idx]
        a = shuf[:, :-1][valid_next]
        b = shuf[:, 1:][valid_next]
        pair_code = a * 5 + b
        bc = np.bincount(pair_code, minlength=25).reshape(5, 5)
        _, _, red_t = _entropy_from_counts(bc)
        null_h_red[trial] = red_t

    p_gram = float((np.sum(null_h_red >= h_red) + 1.0) / (N_PERMS + 1.0))
    z_gram = float((h_red - null_h_red.mean()) / (null_h_red.std(ddof=1) + 1e-12))

    # Top recurring multi-word de-drifted idioms
    top_bigrams = []
    for bg, cnt in bigram_ctr.most_common(25):
        n_rec = len(bigram_rec_df[bg])
        if n_rec < 4:
            continue
        mean_t = float(np.mean(bigram_stage_pos[bg]))
        modal_st = STAGE_NAMES[min(4, int(mean_t * 5.0))]
        top_bigrams.append({
            "idiom": f"{bg[0]} + {bg[1]}",
            "tokens": list(bg),
            "count": int(cnt),
            "n_recipes": int(n_rec),
            "mean_exec_t": round(mean_t, 3),
            "modal_stage": modal_st,
        })
        if len(top_bigrams) >= 15:
            break

    top_trigrams = []
    for tg, cnt in trigram_ctr.most_common(15):
        n_rec = len(trigram_rec_df[tg])
        if n_rec < 3:
            continue
        top_trigrams.append({
            "idiom": f"{tg[0]} + {tg[1]} + {tg[2]}",
            "tokens": list(tg),
            "count": int(cnt),
            "n_recipes": int(n_rec),
        })
        if len(top_trigrams) >= 10:
            break

    return {
        "execution_pipeline_t0_t1": {
            "n_multiline_starred_recipes": n_ms,
            "n_permutations": N_PERMS,
            "stages": STAGE_NAMES,
            "decile_centers": [round(float(x), 2) for x in decile_x],
            "signals": execution_signals,
            "n_sig_fdr_05": sum(1 for x in execution_signals if x["sig_fdr_05"]),
        },
        "entry_header_vs_interior_line_fdr": {
            "control_design": "Within-recipe line-initial control: Recipe Line-0 Opener vs Interior Line (>=1) Openers (10,000 within-recipe line permutations + exact BH step-up FDR)",
            "n_controlled_recipes": int(n_eff_ctrl),
            "n_header_lines": int(n_hdr_lines),
            "n_interior_lines": int(n_int_lines),
            "n_permutations": N_PERMS,
            "feature_battery": opener_feature_results,
            "n_features_sig_fdr_05": sum(1 for x in opener_feature_results if x["sig_fdr_05"]),
            "stem_battery": opener_stem_results,
            "n_stems_sig_fdr_05": sum(1 for x in opener_stem_results if x["sig_fdr_05"]),
        },
        "five_slot_grammar": {
            "states": GRAMMAR_STATES,
            "state_labels": GRAMMAR_SHORT,
            "state_counts": {GRAMMAR_STATES[i]: int(state_counts[i]) for i in range(5)},
            "transition_counts": trans_counts.tolist(),
            "transition_probs": [[round(float(x), 4) for x in row] for row in trans_probs],
            "unigram_entropy_bits": round(h_uni, 5),
            "conditional_entropy_bits": round(h_cond, 5),
            "entropy_reduction_bits": round(h_red, 5),
            "entropy_reduction_pct": round(100.0 * h_red / max(h_uni, 1e-9), 2),
            "null_entropy_reduction_mean_bits": round(float(null_h_red.mean()), 5),
            "null_entropy_reduction_std_bits": round(float(null_h_red.std(ddof=1)), 5),
            "z_score": round(z_gram, 3),
            "p_perm": p_gram,
            "n_permutations": N_PERMS,
            "top_de_drifted_bigrams": top_bigrams,
            "top_de_drifted_trigrams": top_trigrams,
        },
    }


# ---------------------------------------------------------------------------
# 4. Unsupervised Protocol Family Clustering (K=3..7 Silhouette + BIC) & Quire/Hand FDR
# ---------------------------------------------------------------------------

def kmeans_pp(X: np.ndarray, k: int, n_init: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, float]:
    """Deterministic multi-start K-means++ in pure numpy."""
    n, d = X.shape
    best_inertia = float("inf")
    best_labels = np.zeros(n, dtype=np.int32)
    best_centers = np.zeros((k, d), dtype=np.float64)

    for _ in range(n_init):
        # K-means++ initialization
        centers = np.empty((k, d), dtype=np.float64)
        c0 = int(rng.integers(0, n))
        centers[0] = X[c0]
        dist_sq = np.sum((X - centers[0]) ** 2, axis=1)
        for ci in range(1, k):
            tot = float(dist_sq.sum())
            if tot <= 1e-12:
                idx = int(rng.integers(0, n))
            else:
                probs = dist_sq / tot
                idx = int(rng.choice(n, p=probs))
            centers[ci] = X[idx]
            d_new = np.sum((X - centers[ci]) ** 2, axis=1)
            dist_sq = np.minimum(dist_sq, d_new)

        labels = np.zeros(n, dtype=np.int32)
        for _it in range(80):
            dists = cdist(X, centers, metric="sqeuclidean")
            new_labels = np.argmin(dists, axis=1).astype(np.int32)
            if np.array_equal(new_labels, labels):
                break
            labels = new_labels
            for ci in range(k):
                mask = labels == ci
                if np.any(mask):
                    centers[ci] = X[mask].mean(axis=0)
                else:
                    centers[ci] = X[int(rng.integers(0, n))]
        inertia = float(np.sum((X - centers[labels]) ** 2))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels.copy()
            best_centers = centers.copy()

    return best_labels, best_centers, best_inertia


def compute_silhouette(X: np.ndarray, labels: np.ndarray) -> float:
    """Exact mean Silhouette coefficient in pure numpy/scipy."""
    D = cdist(X, X, metric="euclidean")
    n = X.shape[0]
    uniq = np.unique(labels)
    if len(uniq) < 2:
        return 0.0
    sil = np.zeros(n, dtype=np.float64)
    for i in range(n):
        ci = labels[i]
        same = labels == ci
        n_same = int(same.sum())
        a_i = float(D[i, same].sum() / (n_same - 1)) if n_same > 1 else 0.0
        b_i = float("inf")
        for cj in uniq:
            if cj == ci:
                continue
            other = labels == cj
            m_d = float(D[i, other].mean())
            if m_d < b_i:
                b_i = m_d
        denom = max(a_i, b_i)
        sil[i] = (b_i - a_i) / denom if denom > 1e-12 else 0.0
    return float(sil.mean())


def compute_kmeans_bic(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:
    """Exact spherical Gaussian BIC for K-means model selection (lower is better)."""
    n, d = X.shape
    k = centers.shape[0]
    rss = float(np.sum((X - centers[labels]) ** 2))
    var = max(rss / max(1, n * d), 1e-12)
    # Spherical Gaussian log-likelihood with cluster mixture weights
    ll = 0.0
    for ci in range(k):
        nk = int(np.sum(labels == ci))
        if nk == 0:
            continue
        ll += nk * math.log(nk / n) - 0.5 * nk * d * math.log(2.0 * math.pi * var)
    ll -= 0.5 * rss / var
    n_params = k * d + (k - 1) + 1
    return float(-2.0 * ll + n_params * math.log(n))


def cluster_protocol_families_and_spatial_fdr(
    recipes: list[dict[str, Any]],
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Select optimal K in 3..7 via Silhouette & BIC, name families from data, and run 10,000-perm Quire/Hand FDR."""
    feat_names = [
        "log1p_words",
        "log_op_nom",
        "qo_rate",
        "eh_th_rate",
        "tall_init_rate",
        "desk_a_op_share",
        "pigment_code",
        "up_Act_Ia",
        "up_Act_Ib",
        "up_Act_II",
        "up_Act_III",
        "up_Switch8586",
        "up_Act_IV",
    ]
    X_raw = []
    for r in recipes:
        pig_v = 1.0 if r["pigment_class"] == "red_painted" else (0.5 if r["pigment_class"] == "ochre_wash" else (0.0 if r["has_star"] else -0.5))
        up_sc = r["upstream_act_scores"]
        up_tot = sum(up_sc.values()) + 1e-9
        X_raw.append([
            math.log1p(r["n_words"]),
            math.log(max(r["op_nom"], 0.05)),
            r["qo_rate"],
            r["eh_th_rate"],
            r["tall_init_rate"],
            r["desk_a_op_share"],
            pig_v,
            up_sc[UPSTREAM_ACTS[0]] / up_tot,
            up_sc[UPSTREAM_ACTS[1]] / up_tot,
            up_sc[UPSTREAM_ACTS[2]] / up_tot,
            up_sc[UPSTREAM_ACTS[3]] / up_tot,
            up_sc[UPSTREAM_ACTS[4]] / up_tot,
            up_sc[UPSTREAM_ACTS[5]] / up_tot,
        ])
    X_raw_a = np.asarray(X_raw, dtype=np.float64)
    mu = X_raw_a.mean(axis=0)
    sd = X_raw_a.std(axis=0) + 1e-9
    X_std = (X_raw_a - mu) / sd
    # Modestly weight core structural grammar & length vs 6 upstream act fractions so both shape clusters cleanly
    weights = np.array([1.25, 1.35, 1.20, 1.05, 1.00, 1.05, 1.15, 0.70, 0.70, 0.70, 0.75, 0.70, 0.75], dtype=np.float64)
    Xw = X_std * weights[None, :]

    model_selection = []
    best_solutions: dict[int, tuple[np.ndarray, np.ndarray, float, float, float]] = {}
    for k in range(3, 8):
        labels, centers, inertia = kmeans_pp(Xw, k, n_init=30, rng=rng)
        sil = compute_silhouette(Xw, labels)
        bic = compute_kmeans_bic(Xw, labels, centers)
        min_sz = int(min(np.bincount(labels, minlength=k)))
        model_selection.append({
            "k": k,
            "silhouette": round(sil, 4),
            "bic": round(bic, 2),
            "inertia": round(inertia, 2),
            "min_cluster_size": min_sz,
        })
        best_solutions[k] = (labels, centers, inertia, sil, bic)

    # Select optimal K using combined normalized Silhouette + BIC criterion (preferring K >= 4 with well-populated clusters >= 15)
    sils = np.array([m["silhouette"] for m in model_selection])
    bics = np.array([m["bic"] for m in model_selection])
    sil_n = (sils - sils.min()) / (sils.max() - sils.min() + 1e-9)
    bic_n = (bics.max() - bics) / (bics.max() - bics.min() + 1e-9)
    comp = 0.60 * sil_n + 0.40 * bic_n
    for i, m in enumerate(model_selection):
        m["composite_score"] = round(float(comp[i]), 4)
    # Choose best valid K with min_cluster_size >= 15 (fallback to overall max)
    valid_idxs = [i for i, m in enumerate(model_selection) if m["min_cluster_size"] >= 15]
    best_i = max(valid_idxs, key=lambda i: comp[i]) if valid_idxs else int(np.argmax(comp))
    opt_k = model_selection[best_i]["k"]
    opt_labels, _, _, opt_sil, opt_bic = best_solutions[opt_k]

    # Order clusters by descending size and assign descriptive data-driven names from empirical centroids
    raw_sizes = Counter(int(c) for c in opt_labels)
    ordered_old = [cid for cid, _ in raw_sizes.most_common()]
    remap = {old_c: new_c for new_c, old_c in enumerate(ordered_old)}
    labels = np.array([remap[int(c)] for c in opt_labels], dtype=np.int32)

    # Global means for relative signature naming
    g_len = float(np.mean([r["n_words"] for r in recipes]))
    g_op = float(np.mean([r["op_nom"] for r in recipes]))
    g_qo = float(np.mean([r["qo_rate"] for r in recipes]))

    family_profiles = []
    used_names: set[str] = set()
    family_name_by_id: dict[int, str] = {}

    for fid in range(opt_k):
        idxs = [i for i, c in enumerate(labels) if c == fid]
        sub = [recipes[i] for i in idxs]
        m_len = float(np.mean([r["n_words"] for r in sub]))
        m_lines = float(np.mean([r["n_lines"] for r in sub]))
        m_op = float(np.mean([r["op_nom"] for r in sub]))
        m_qo = float(np.mean([r["qo_rate"] for r in sub]))
        m_ehth = float(np.mean([r["eh_th_rate"] for r in sub]))
        m_tall = float(np.mean([r["tall_init_rate"] for r in sub]))
        m_aop = float(np.mean([r["desk_a_op_share"] for r in sub]))
        star_rate = float(np.mean([1.0 if r["has_star"] else 0.0 for r in sub]))
        red_rate = float(np.mean([1.0 if r["pigment_class"] == "red_painted" else 0.0 for r in sub]))
        och_rate = float(np.mean([1.0 if r["pigment_class"] == "ochre_wash" else 0.0 for r in sub]))
        ink_rate = float(np.mean([1.0 if r["pigment_class"] == "unpainted_ink" else 0.0 for r in sub]))
        q0_share = float(np.mean([1.0 if r["hand"] == "Q0" else 0.0 for r in sub]))

        # Dominant upstream act by mean score relative to global
        act_means = {
            a: float(np.mean([r["upstream_act_scores"][a] for r in sub]))
            for a in UPSTREAM_ACTS
        }
        g_act_means = {
            a: float(np.mean([r["upstream_act_scores"][a] for r in recipes]))
            for a in UPSTREAM_ACTS
        }
        act_lift = {a: act_means[a] / max(g_act_means[a], 1e-6) for a in UPSTREAM_ACTS}
        top_lift_act = max(UPSTREAM_ACTS, key=lambda a: act_lift[a])
        short_act_tag = {
            "Act Ia (Botanical Q0)": "Botanical-Ia",
            "Act Ib (Botanical Q1)": "Botanical-Ib",
            "Act II (Wheels)": "Wheel-II",
            "Act III (Baths)": "Conduit-III",
            "85-86 Switchboard": "Switchboard-85/86",
            "Act IV (Jars)": "Jar-Compounding-IV",
        }[top_lift_act]

        # Build data-driven descriptive protocol name
        if star_rate < 0.55:
            base_name = f"Unstarred / Coda & {short_act_tag} Prose"
        elif m_op >= g_op * 1.25 and m_qo >= g_qo * 1.15:
            base_name = f"High-Op -qo Burst ({short_act_tag})"
        elif red_rate >= 0.55:
            base_name = f"Red-Starred {short_act_tag} Protocol"
        elif m_len >= g_len * 1.30:
            base_name = f"Extended Multi-Stage {short_act_tag}"
        elif m_op < g_op * 0.85:
            base_name = f"Nominal-Heavy {short_act_tag} Index"
        elif ink_rate >= 0.50:
            base_name = f"Unpainted-Star {short_act_tag} Core"
        else:
            base_name = f"Balanced {short_act_tag} Procedure"

        fname = f"PF{fid + 1}: {base_name}"
        if fname in used_names:
            fname = f"PF{fid + 1}: {base_name} (L={m_len:.0f}w)"
        used_names.add(fname)
        family_name_by_id[fid] = fname

        prim_counts = Counter(r["primary_upstream_act"] for r in sub)
        family_profiles.append({
            "family_id": fid + 1,
            "name": fname,
            "n_recipes": len(sub),
            "pct_recipes": round(100.0 * len(sub) / len(recipes), 2),
            "mean_words": round(m_len, 2),
            "mean_lines": round(m_lines, 2),
            "mean_op_nom": round(m_op, 3),
            "mean_qo_rate": round(m_qo, 4),
            "mean_eh_th_rate": round(m_ehth, 4),
            "mean_tall_init_rate": round(m_tall, 4),
            "mean_desk_a_op_share": round(m_aop, 4),
            "starred_pct": round(100.0 * star_rate, 1),
            "red_painted_pct": round(100.0 * red_rate, 1),
            "ochre_wash_pct": round(100.0 * och_rate, 1),
            "unpainted_ink_pct": round(100.0 * ink_rate, 1),
            "hand_q0_pct": round(100.0 * q0_share, 1),
            "hand_q1_pct": round(100.0 * (1.0 - q0_share), 1),
            "dominant_lifted_upstream_act": top_lift_act,
            "dominant_act_lift": round(act_lift[top_lift_act], 3),
            "upstream_act_mean_scores": {a: round(act_means[a], 4) for a in UPSTREAM_ACTS},
            "upstream_act_lift": {a: round(act_lift[a], 3) for a in UPSTREAM_ACTS},
            "primary_upstream_act_counts": dict(prim_counts),
        })

    for i, r in enumerate(recipes):
        fid = int(labels[i])
        r["protocol_family_id"] = fid + 1
        r["protocol_family"] = family_name_by_id[fid]

    # ------------------------------------------------------------------
    # Quire / Folio Run / Scribe Hand (Q0 vs Q1) & Pigment Spatial Clustering (10,000 perms + BH FDR)
    # ------------------------------------------------------------------
    def _chi2_stat(x: np.ndarray, y: np.ndarray, nx: int, ny: int) -> float:
        ct = np.bincount(x * ny + y, minlength=nx * ny).reshape(nx, ny).astype(np.float64)
        rs = ct.sum(axis=1, keepdims=True)
        cs = ct.sum(axis=0, keepdims=True)
        n_tot = float(ct.sum())
        exp = (rs @ cs) / max(n_tot, 1.0)
        m = exp > 0
        return float(np.sum(((ct[m] - exp[m]) ** 2) / exp[m]))

    def _perm_chi2(x: np.ndarray, y: np.ndarray, nx: int, ny: int) -> tuple[float, float, float, float]:
        obs = _chi2_stat(x, y, nx, ny)
        n_tot = len(x)
        cramers_v = math.sqrt(obs / max(1.0, n_tot * max(1, min(nx, ny) - 1)))
        null_s = np.empty(N_PERMS, dtype=np.float64)
        for t in range(N_PERMS):
            yp = rng.permutation(y)
            null_s[t] = _chi2_stat(x, yp, nx, ny)
        p = float((np.sum(null_s >= obs - 1e-12) + 1.0) / (N_PERMS + 1.0))
        z = float((obs - null_s.mean()) / (null_s.std(ddof=1) + 1e-12))
        return obs, cramers_v, z, p

    # Arrays over ALL recipes
    fam_arr = labels.astype(np.int32)
    hand_arr = np.array([0 if r["hand"] == "Q0" else 1 for r in recipes], dtype=np.int32)
    half_arr = np.array([0 if r["quire_half"] == "Quire20_PreGap_103_108" else 1 for r in recipes], dtype=np.int32)
    scan_ids_u = sorted({r["scan_id"] for r in recipes})
    scan_map = {s: i for i, s in enumerate(scan_ids_u)}
    scan_arr = np.array([scan_map[r["scan_id"]] for r in recipes], dtype=np.int32)
    up_act_u = UPSTREAM_ACTS + ["Unlinked_Endogenous"]
    up_map = {a: i for i, a in enumerate(up_act_u)}
    up_arr = np.array([up_map.get(r["primary_upstream_act"], len(UPSTREAM_ACTS)) for r in recipes], dtype=np.int32)

    # Arrays over STARRED recipes only
    star_idxs = [i for i, r in enumerate(recipes) if r["has_star"]]
    pig_u = ["red_painted", "ochre_wash", "unpainted_ink"]
    pig_map = {p: i for i, p in enumerate(pig_u)}
    s_pig = np.array([pig_map[recipes[i]["pigment_class"]] for i in star_idxs], dtype=np.int32)
    s_hand = hand_arr[star_idxs]
    s_half = half_arr[star_idxs]
    s_fam = fam_arr[star_idxs]
    s_scan_ids_u = sorted({recipes[i]["scan_id"] for i in star_idxs})
    s_scan_map = {s: i for i, s in enumerate(s_scan_ids_u)}
    s_scan = np.array([s_scan_map[recipes[i]["scan_id"]] for i in star_idxs], dtype=np.int32)

    spatial_tests = []

    # 1. Protocol Family x Scribe Hand (Q0 vs Q1)
    c2, cv, z, p = _perm_chi2(fam_arr, hand_arr, opt_k, 2)
    spatial_tests.append({
        "test_id": "family_x_hand",
        "label": "Protocol Family x Scribe Hand (Q0 vs Q1)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 2. Protocol Family x Quire-20 Half (Pre-Gap 103-108 vs Post-Gap 111-116)
    c2, cv, z, p = _perm_chi2(fam_arr, half_arr, opt_k, 2)
    spatial_tests.append({
        "test_id": "family_x_quire20_half",
        "label": "Protocol Family x Quire-20 Half (103-108 vs 111-116)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 3. Protocol Family x Folio/Page Concentration (24 pages)
    c2, cv, z, p = _perm_chi2(fam_arr, scan_arr, opt_k, len(scan_ids_u))
    spatial_tests.append({
        "test_id": "family_x_folio",
        "label": "Protocol Family x Folio Concentration (24 pages)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 4. Protocol Family adjacent-recipe same-family clustering (folio runs)
    obs_adj_fam = float(np.mean(fam_arr[:-1] == fam_arr[1:]))
    null_adj_fam = np.empty(N_PERMS, dtype=np.float64)
    for t in range(N_PERMS):
        fp = rng.permutation(fam_arr)
        null_adj_fam[t] = float(np.mean(fp[:-1] == fp[1:]))
    p_af = float((np.sum(null_adj_fam >= obs_adj_fam - 1e-12) + 1.0) / (N_PERMS + 1.0))
    z_af = float((obs_adj_fam - null_adj_fam.mean()) / (null_adj_fam.std(ddof=1) + 1e-12))
    spatial_tests.append({
        "test_id": "family_adjacent_runs",
        "label": "Protocol Family Consecutive-Entry Run Clustering",
        "metric": "adj_match_rate", "obs": round(obs_adj_fam, 4), "effect_size_v": round(obs_adj_fam - float(null_adj_fam.mean()), 4),
        "z_score": round(z_af, 3), "p_perm": p_af,
    })

    # 5. Star Pigment x Scribe Hand (Q0 vs Q1)
    c2, cv, z, p = _perm_chi2(s_pig, s_hand, 3, 2)
    spatial_tests.append({
        "test_id": "pigment_x_hand",
        "label": "Star Pigment Class x Scribe Hand (Q0 vs Q1)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 6. Star Pigment x Quire-20 Half
    c2, cv, z, p = _perm_chi2(s_pig, s_half, 3, 2)
    spatial_tests.append({
        "test_id": "pigment_x_quire20_half",
        "label": "Star Pigment Class x Quire-20 Half (Pre vs Post Excision)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 7. Star Pigment x Folio/Page Concentration (23 starred pages)
    c2, cv, z, p = _perm_chi2(s_pig, s_scan, 3, len(s_scan_ids_u))
    spatial_tests.append({
        "test_id": "pigment_x_folio",
        "label": "Star Pigment Class x Folio Concentration (23 starred pages)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 8. Star Pigment Within-Page Alternation vs Clustering (two-sided test on same-page adjacent match rate!)
    same_page_mask = s_scan[:-1] == s_scan[1:]
    obs_pig_adj = float(np.mean(s_pig[:-1][same_page_mask] == s_pig[1:][same_page_mask]))
    # Permute pigment labels WITHIN each page
    page_groups = [np.where(s_scan == pi)[0] for pi in range(len(s_scan_ids_u))]
    null_pig_adj = np.empty(N_PERMS, dtype=np.float64)
    tmp_p = s_pig.copy()
    for t in range(N_PERMS):
        for g in page_groups:
            tmp_p[g] = rng.permutation(s_pig[g])
        null_pig_adj[t] = float(np.mean(tmp_p[:-1][same_page_mask] == tmp_p[1:][same_page_mask]))
    nm_p = float(null_pig_adj.mean())
    p_pa = float((np.sum(np.abs(null_pig_adj - nm_p) >= abs(obs_pig_adj - nm_p) - 1e-12) + 1.0) / (N_PERMS + 1.0))
    z_pa = float((obs_pig_adj - nm_p) / (null_pig_adj.std(ddof=1) + 1e-12))
    spatial_tests.append({
        "test_id": "pigment_within_page_alternation",
        "label": "Star Pigment Within-Page Alternation vs Clustering",
        "metric": "within_page_adj_match", "obs": round(obs_pig_adj, 4),
        "effect_size_v": round(obs_pig_adj - nm_p, 4), "z_score": round(z_pa, 3), "p_perm": p_pa,
    })

    # 9. Star Pigment x Protocol Family
    c2, cv, z, p = _perm_chi2(s_pig, s_fam, 3, opt_k)
    spatial_tests.append({
        "test_id": "pigment_x_family",
        "label": "Star Pigment Class x Protocol Family",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 10. Primary Upstream Act x Scribe Hand (Q0 vs Q1)
    c2, cv, z, p = _perm_chi2(up_arr, hand_arr, len(up_act_u), 2)
    spatial_tests.append({
        "test_id": "upstream_act_x_hand",
        "label": "Primary Upstream Act x Scribe Hand (Q0 vs Q1)",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    # 11. Scribe Hand (Q0 vs Q1) Op/Nom difference (two-sided mean diff)
    op_arr = np.array([r["op_nom"] for r in recipes], dtype=np.float64)
    obs_op_diff = float(op_arr[hand_arr == 0].mean() - op_arr[hand_arr == 1].mean())
    null_op_diff = np.empty(N_PERMS, dtype=np.float64)
    n_q0 = int(np.sum(hand_arr == 0))
    for t in range(N_PERMS):
        perm = rng.permutation(op_arr)
        null_op_diff[t] = float(perm[:n_q0].mean() - perm[n_q0:].mean())
    p_op = float((np.sum(np.abs(null_op_diff) >= abs(obs_op_diff) - 1e-12) + 1.0) / (N_PERMS + 1.0))
    z_op = float((obs_op_diff - null_op_diff.mean()) / (null_op_diff.std(ddof=1) + 1e-12))
    spatial_tests.append({
        "test_id": "op_nom_q0_vs_q1",
        "label": "Recipe Op/Nom Ratio Difference (Hand Q0 vs Q1)",
        "metric": "mean_diff_q0_minus_q1", "obs": round(obs_op_diff, 4),
        "effect_size_v": round(obs_op_diff, 4), "z_score": round(z_op, 3), "p_perm": p_op,
    })

    # 12. Protocol Family x Upstream Act (6-act affinity enrichment matrix)
    c2, cv, z, p = _perm_chi2(fam_arr, up_arr, opt_k, len(up_act_u))
    spatial_tests.append({
        "test_id": "family_x_upstream_act",
        "label": "Protocol Family x Primary Upstream Act",
        "metric": "chi2", "obs": round(c2, 3), "effect_size_v": round(cv, 4), "z_score": round(z, 3), "p_perm": p,
    })

    q_sp = bh_fdr([t["p_perm"] for t in spatial_tests])
    for t, qv in zip(spatial_tests, q_sp):
        t["q_bh"] = float(qv)
        t["sig_fdr_05"] = bool(qv < 0.05)

    # Also compute cell-level Family x Upstream Act permutation z-scores & BH q for Plate 3 heatmap!
    n_acts = len(UPSTREAM_ACTS)
    score_mat = np.array([[r["upstream_act_scores"][a] for a in UPSTREAM_ACTS] for r in recipes], dtype=np.float64)
    obs_cell_means = np.zeros((opt_k, n_acts), dtype=np.float64)
    for fid in range(opt_k):
        obs_cell_means[fid] = score_mat[fam_arr == fid].mean(axis=0)

    null_cell = np.empty((N_PERMS, opt_k, n_acts), dtype=np.float64)
    fam_sizes = [int(np.sum(fam_arr == fid)) for fid in range(opt_k)]
    cuts = np.cumsum([0] + fam_sizes)
    for t in range(N_PERMS):
        perm_idx = rng.permutation(len(recipes))
        sp_m = score_mat[perm_idx]
        for fid in range(opt_k):
            null_cell[t, fid] = sp_m[cuts[fid]:cuts[fid + 1]].mean(axis=0)

    cell_mu = null_cell.mean(axis=0)
    cell_sd = null_cell.std(axis=0, ddof=1) + 1e-12
    cell_z = (obs_cell_means - cell_mu) / cell_sd
    cell_p = (np.sum(np.abs(null_cell - cell_mu[None, :, :]) >= np.abs(obs_cell_means - cell_mu)[None, :, :] - 1e-12, axis=0) + 1.0) / (N_PERMS + 1.0)
    cell_q = bh_fdr(cell_p.ravel()).reshape(opt_k, n_acts)

    heatmap_cells = []
    for fid in range(opt_k):
        for ai, act in enumerate(UPSTREAM_ACTS):
            heatmap_cells.append({
                "family_id": fid + 1,
                "family_name": family_name_by_id[fid],
                "upstream_act": act,
                "mean_cosine": round(float(obs_cell_means[fid, ai]), 5),
                "null_mean": round(float(cell_mu[fid, ai]), 5),
                "z_score": round(float(cell_z[fid, ai]), 3),
                "p_perm": float(cell_p[fid, ai]),
                "q_bh": float(cell_q[fid, ai]),
                "sig_fdr_05": bool(cell_q[fid, ai] < 0.05),
            })

    return {
        "protocol_families": {
            "feature_names": feat_names,
            "model_selection_k3_to_k7": model_selection,
            "selected_k": opt_k,
            "selected_silhouette": round(opt_sil, 4),
            "selected_bic": round(opt_bic, 2),
            "families": family_profiles,
            "family_x_upstream_heatmap": heatmap_cells,
        },
        "quire_hand_clustering_fdr": {
            "n_permutations": N_PERMS,
            "tests": spatial_tests,
            "n_sig_fdr_05": sum(1 for t in spatial_tests if t["sig_fdr_05"]),
        },
    }


# ---------------------------------------------------------------------------
# 5. Publication-Grade High-Res PIL Plates (2200 x 1450, Parchment/Slate Palette)
# ---------------------------------------------------------------------------

BG_PARCHMENT = (247, 243, 234)
CARD_BG = (253, 251, 246)
CARD_BORDER = (196, 187, 168)
HEADER_SLATE = (30, 42, 56)
HEADER_GOLD = (232, 198, 128)
TEXT_DARK = (32, 37, 44)
TEXT_MUTED = (95, 102, 112)
GRID_LINE = (224, 218, 204)

COL_RED = (182, 54, 48)
COL_OCHRE = (204, 142, 42)
COL_INK = (66, 98, 134)
COL_UNSTAR = (146, 148, 152)
COL_TEAL = (44, 132, 126)
COL_PLUM = (132, 68, 118)
COL_GREEN = (62, 136, 86)
COL_GOLD_BADGE = (212, 156, 44)

FAMILY_PALETTE = [
    (52, 118, 148),
    (184, 72, 58),
    (198, 140, 44),
    (74, 140, 96),
    (128, 76, 138),
    (96, 104, 122),
    (168, 102, 62),
]


def load_font(size: int, bold: bool = False, serif: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        paths = [
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Courier New.ttf",
            "/System/Library/Fonts/Supplemental/Andale Mono.ttf",
        ]
    elif serif:
        paths = [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Georgia.ttf",
        ]
    else:
        paths = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def draw_header_banner(
    draw: ImageDraw.ImageDraw,
    W: int,
    title: str,
    subtitle: str,
    badge: str,
) -> int:
    H_HDR = 104
    draw.rectangle([0, 0, W, H_HDR], fill=HEADER_SLATE)
    draw.rectangle([0, H_HDR - 4, W, H_HDR], fill=HEADER_GOLD)
    f_title = load_font(28, bold=True, serif=True)
    f_sub = load_font(15, bold=False)
    f_badge = load_font(14, bold=True, mono=True)
    draw.text((32, 18), title, fill=(250, 247, 238), font=f_title)
    draw.text((32, 58), subtitle, fill=(204, 212, 222), font=f_sub)
    bw = int(draw.textlength(badge, font=f_badge)) + 26
    bx0 = W - bw - 30
    draw.rounded_rectangle([bx0, 28, W - 30, 68], radius=6, fill=(46, 64, 84), outline=HEADER_GOLD, width=2)
    draw.text((bx0 + 13, 40), badge, fill=HEADER_GOLD, font=f_badge)
    return H_HDR


def draw_panel_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    subtitle: str = "",
) -> tuple[int, int, int, int]:
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=CARD_BG, outline=CARD_BORDER, width=2)
    draw.rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + 38], fill=(238, 232, 218))
    draw.line([x0 + 2, y0 + 38, x1 - 2, y0 + 38], fill=CARD_BORDER, width=1)
    f_pt = load_font(16, bold=True)
    f_ps = load_font(12, bold=False)
    draw.text((x0 + 14, y0 + 10), title, fill=HEADER_SLATE, font=f_pt)
    if subtitle:
        tw = draw.textlength(title, font=f_pt)
        avail = (x1 - x0) - tw - 38
        if avail > 60:
            draw.text((x0 + 24 + tw, y0 + 13), _trunc(draw, subtitle, f_ps, avail), fill=TEXT_MUTED, font=f_ps)
    return (x0 + 14, y0 + 46, x1 - 14, y1 - 12)


def draw_footer(draw: ImageDraw.ImageDraw, W: int, H: int, left_text: str, right_text: str) -> None:
    f_ft = load_font(12, mono=True)
    draw.line([24, H - 30, W - 24, H - 30], fill=CARD_BORDER, width=1)
    draw.text((28, H - 23), left_text, fill=TEXT_MUTED, font=f_ft)
    rw = draw.textlength(right_text, font=f_ft)
    draw.text((W - rw - 28, H - 23), right_text, fill=TEXT_MUTED, font=f_ft)


def _trunc(draw: ImageDraw.ImageDraw, txt: str, font: ImageFont.ImageFont, max_w: float) -> str:
    if draw.textlength(txt, font=font) <= max_w:
        return txt
    while len(txt) > 3 and draw.textlength(txt + "...", font=font) > max_w:
        txt = txt[:-1]
    return txt + "..."


def render_plate_1(payload: dict[str, Any], recipes: list[dict[str, Any]]) -> None:
    """Plate 1: All 24 Act V Pages, Real Cropped Marginal Star Galleries, Q0/Q1 Hand Runs & Zero-Drop Accounting."""
    W, H = 2200, 1460
    im = Image.new("RGB", (W, H), BG_PARCHMENT)
    draw = ImageDraw.Draw(im)

    seg = payload["segmentation_summary"]
    meta = payload["metadata"]
    draw_header_banner(
        draw, W,
        "PLATE 7.7 — ACT V STAR-KEYED RECIPE CANON: ZERO-DROP SEGMENTATION & OPTICAL PIGMENT AUDIT",
        f"Quire 20 (S184..S207, ff.103r–116v; center bifolium ff.109–110 excised) | {seg['n_entries_total']} Entries ({seg['n_starred']} Star-Keyed + {seg['n_unstarred']} Unstarred) | {seg['n_words_assigned']:,}/{seg['n_words_total']:,} Words (100.0% Zero-Drop)",
        "ZERO-REF | 10,000 PERMS | EXACT BH FDR",
    )

    # Panel A (Top): 24-page stacked bar chart + word-count overlay + Q0/Q1 hand ribbon + excision gap
    pa = draw_panel_box(
        draw, (24, 120, W - 24, 575),
        "A. ZERO-DROP ENTRY & PIGMENT PROFILE ACROSS ALL 24 ACT V PAGES (QUIRE 20: ff.103r–116v)",
        "Stacked bars = entry counts per page | Slate curve = verified corpus_v4 word count | Bottom ribbon = Q0/Q1 Scribe Hand",
    )
    pages = seg["per_page"]
    px0, py0, px1, py1 = pa
    chart_x0, chart_x1 = px0 + 62, px1 - 74
    chart_y0, chart_y1 = py0 + 28, py1 - 72
    chart_w = chart_x1 - chart_x0
    chart_h = chart_y1 - chart_y0

    f_ax = load_font(12, bold=True)
    f_sm = load_font(11)
    f_tiny = load_font(10, mono=True)

    # Legend top-right of Panel A
    leg_items = [
        ("Red-Painted Star", COL_RED),
        ("Ochre-Wash Star", COL_OCHRE),
        ("Unpainted-Ink Star", COL_INK),
        ("Unstarred Block/Coda", COL_UNSTAR),
        ("Words / Page (right axis)", HEADER_SLATE),
    ]
    lx = chart_x0 + 10
    for lbl, col in leg_items:
        draw.rectangle([lx, py0 + 4, lx + 14, py0 + 18], fill=col)
        draw.text((lx + 20, py0 + 4), lbl, fill=TEXT_DARK, font=f_sm)
        lx += int(draw.textlength(lbl, font=f_sm)) + 44

    max_entries = max(max(p["n_entries"] for p in pages), 20)
    y_ticks = [0, 5, 10, 15, 20, 25]
    max_y = max(25, ((max_entries // 5) + 1) * 5)
    for yt in y_ticks:
        if yt > max_y:
            continue
        yy = int(chart_y1 - (yt / max_y) * chart_h)
        draw.line([chart_x0, yy, chart_x1, yy], fill=GRID_LINE, width=1)
        draw.text((chart_x0 - 30, yy - 7), f"{yt:2d}", fill=TEXT_MUTED, font=f_tiny)
    draw.text((px0 + 2, chart_y0 + chart_h // 2 - 12), "Entries", fill=TEXT_DARK, font=f_ax)

    # Right axis for word count
    max_w = 600
    for wt in [0, 150, 300, 450, 600]:
        yy = int(chart_y1 - (wt / max_w) * chart_h)
        draw.text((chart_x1 + 8, yy - 7), f"{wt}", fill=HEADER_SLATE, font=f_tiny)
    draw.text((chart_x1 + 40, chart_y0 + chart_h // 2 - 12), "Words", fill=HEADER_SLATE, font=f_ax)

    # 24 page slots with extra gap after index 11 (S195=108v -> excised ff.109-110 -> S196=111r)
    gap_extra = 28
    slot_w = (chart_w - gap_extra) / 24.0
    bar_w = max(24, int(slot_w * 0.62))
    word_pts = []
    gap_x = 0

    for i, pg in enumerate(pages):
        extra = gap_extra if i >= 12 else 0
        cx = chart_x0 + (i + 0.5) * slot_w + extra
        if i == 11:
            gap_x = int(chart_x0 + 12.0 * slot_w + gap_extra * 0.5)
        bx0, bx1 = int(cx - bar_w / 2), int(cx + bar_w / 2)

        # Stacked bars: red, ochre, ink, unstarred
        segs_bar = [
            (pg["red_painted"], COL_RED),
            (pg["ochre_wash"], COL_OCHRE),
            (pg["unpainted_ink"], COL_INK),
            (pg["n_unstarred"], COL_UNSTAR),
        ]
        cur_y = chart_y1
        for cnt, col in segs_bar:
            if cnt <= 0:
                continue
            bh = int(round((cnt / max_y) * chart_h))
            draw.rectangle([bx0, cur_y - bh, bx1, cur_y], fill=col, outline=(245, 242, 236), width=1)
            cur_y -= bh

        # Entry count label above bar
        tot_s = f"{pg['n_entries']}"
        tw = draw.textlength(tot_s, font=f_tiny)
        draw.text((cx - tw / 2, cur_y - 15), tot_s, fill=TEXT_DARK, font=f_tiny)

        # Word count point
        wy = int(chart_y1 - (pg["n_words"] / max_w) * chart_h)
        word_pts.append((int(cx), wy))

        # Folio label & scan id
        fl = pg["folio"]
        fw = draw.textlength(fl, font=f_ax)
        draw.text((cx - fw / 2, chart_y1 + 6), fl, fill=TEXT_DARK, font=f_ax)
        sw = draw.textlength(pg["scan_id"], font=f_tiny)
        draw.text((cx - sw / 2, chart_y1 + 22), pg["scan_id"], fill=TEXT_MUTED, font=f_tiny)

        # Hand ribbon (Q0 = warm slate teal, Q1 = muted terracotta)
        h_col = (58, 124, 128) if pg["hand"] == "Q0" else (188, 96, 62)
        draw.rounded_rectangle([bx0 - 3, chart_y1 + 40, bx1 + 3, chart_y1 + 62], radius=4, fill=h_col)
        hw = draw.textlength(pg["hand"], font=f_tiny)
        draw.text((cx - hw / 2, chart_y1 + 45), pg["hand"], fill=(255, 255, 255), font=f_tiny)

    # Draw excision vertical dashed line between 108v and 111r
    for dy in range(chart_y0, chart_y1 + 62, 12):
        draw.line([gap_x, dy, gap_x, min(dy + 6, chart_y1 + 62)], fill=COL_RED, width=2)
    ex_lbl = "EXCISED ff.109–110"
    ew = draw.textlength(ex_lbl, font=f_tiny)
    draw.rounded_rectangle([gap_x - ew / 2 - 6, chart_y0 - 2, gap_x + ew / 2 + 6, chart_y0 + 16], radius=4, fill=(252, 236, 234), outline=COL_RED, width=1)
    draw.text((gap_x - ew / 2, chart_y0 + 1), ex_lbl, fill=COL_RED, font=f_tiny)

    # Draw word-count polyline on top
    for i in range(len(word_pts) - 1):
        if i == 11:
            continue  # break line cleanly across excision gap
        draw.line([word_pts[i], word_pts[i + 1]], fill=HEADER_SLATE, width=2)
    for x, y in word_pts:
        draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255), outline=HEADER_SLATE, width=2)

    draw.line([chart_x0, chart_y1, chart_x1, chart_y1], fill=TEXT_DARK, width=2)

    # Panel B (Middle): REAL Cropped Marginal Star Galleries (3 rows x 12 real scan crops)
    pb = draw_panel_box(
        draw, (24, 592, W - 24, 1080),
        "B. REAL OPTICAL MARGIN-STAR CROPS EXTRACTED DIRECTLY FROM ACT V SCANS (S184..S206)",
        "Center-hub RGB contrast calibrated against local vellum baseline (dRG = red-green excess, dYB = yellow-blue excess)",
    )
    bx0, by0, bx1, by1 = pb

    # Cache opened scans only as needed for the 36 showcase stars
    scan_img_cache: dict[str, Image.Image] = {}
    pig_rows = [
        ("RED-PAINTED STARS", "red_painted", COL_RED, "dRG_p75 >= 11.5 or dark crimson hub"),
        ("OCHRE-WASH STARS", "ochre_wash", COL_OCHRE, "Warm yellow-ochre hub wash (dYB_p75 >= 8.0)"),
        ("UNPAINTED-INK STARS", "unpainted_ink", COL_INK, "Hollow pen-ink outlines on vellum"),
    ]
    n_show = 12
    row_h = (by1 - by0 - 12) // 3
    lbl_col_w = 248
    cell_w = (bx1 - bx0 - lbl_col_w) // n_show
    thumb_sz = min(92, cell_w - 22, row_h - 46)

    for r_idx, (r_title, p_key, p_col, r_desc) in enumerate(pig_rows):
        ry0 = by0 + r_idx * row_h + 6
        # Left category label card
        draw.rounded_rectangle([bx0, ry0 + 4, bx0 + lbl_col_w - 14, ry0 + row_h - 10], radius=6, fill=(244, 240, 230), outline=p_col, width=2)
        draw.rectangle([bx0, ry0 + 4, bx0 + 8, ry0 + row_h - 10], fill=p_col)
        cnt_cls = seg["pigment_counts"].get(p_key, 0)
        pct_cls = 100.0 * cnt_cls / max(1, seg["n_starred"])
        draw.text((bx0 + 18, ry0 + 16), r_title, fill=p_col, font=load_font(14, bold=True))
        draw.text((bx0 + 18, ry0 + 38), f"N = {cnt_cls} ({pct_cls:.1f}% of stars)", fill=TEXT_DARK, font=load_font(14, bold=True, mono=True))
        draw.text((bx0 + 18, ry0 + 62), _trunc(draw, r_desc, f_sm, lbl_col_w - 38), fill=TEXT_MUTED, font=f_sm)

        # Pick 12 representative stars spread across distinct folios, sorted by optical clarity
        cands = [r for r in recipes if r["has_star"] and r["pigment_class"] == p_key and r["star_bbox"]]
        if p_key == "red_painted":
            cands.sort(key=lambda r: -r["star_color_metrics"]["dRG_p75"])
        elif p_key == "ochre_wash":
            cands.sort(key=lambda r: -r["star_color_metrics"]["dYB_p75"])
        else:
            cands.sort(key=lambda r: abs(r["star_color_metrics"]["dRG_p75"]) + abs(r["star_color_metrics"]["dYB_p75"]))
        picked = []
        seen_sids: set[str] = set()
        for r in cands:
            if r["scan_id"] not in seen_sids:
                picked.append(r)
                seen_sids.add(r["scan_id"])
            if len(picked) >= n_show:
                break
        if len(picked) < n_show:
            for r in cands:
                if r not in picked:
                    picked.append(r)
                if len(picked) >= n_show:
                    break

        for ci, r in enumerate(picked[:n_show]):
            cx0 = bx0 + lbl_col_w + ci * cell_w + (cell_w - thumb_sz) // 2
            cy0 = ry0 + 4
            sid = r["scan_id"]
            if sid not in scan_img_cache:
                scan_img_cache[sid] = Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB")
            sc_im = scan_img_cache[sid]
            sw_i, sh_i = sc_im.size
            x0, y0, x1, y1 = r["star_bbox"]
            pad = 12
            # Make square crop centered on star
            mx, my = (x0 + x1) // 2, (y0 + y1) // 2
            half = max((x1 - x0) // 2, (y1 - y0) // 2) + pad
            crop = sc_im.crop((max(0, mx - half), max(0, my - half), min(sw_i, mx + half), min(sh_i, my + half)))
            crop_rs = crop.resize((thumb_sz, thumb_sz), Image.Resampling.LANCZOS)
            im.paste(crop_rs, (cx0, cy0))
            draw.rectangle([cx0 - 1, cy0 - 1, cx0 + thumb_sz + 1, cy0 + thumb_sz + 1], outline=p_col, width=2)
            # Caption below crop
            cap1 = f"{r['recipe_id']} ({r['folio']})"
            m = r["star_color_metrics"]
            cap2 = f"dRG:{m['dRG_p75']:+.0f} dYB:{m['dYB_p75']:+.0f}"
            cw1 = draw.textlength(cap1, font=f_tiny)
            cw2 = draw.textlength(cap2, font=f_tiny)
            draw.text((cx0 + thumb_sz / 2 - cw1 / 2, cy0 + thumb_sz + 4), cap1, fill=TEXT_DARK, font=f_tiny)
            draw.text((cx0 + thumb_sz / 2 - cw2 / 2, cy0 + thumb_sz + 18), cap2, fill=TEXT_MUTED, font=f_tiny)

    # Panel C (Bottom): Quire-20 & Hand Spatial Clustering FDR Summary + Zero-Drop Ledger
    pc_l = draw_panel_box(
        draw, (24, 1096, 1340, H - 40),
        "C. QUIRE-20, HAND (Q0/Q1) & PIGMENT SPATIAL CLUSTERING (10,000 PERMS + EXACT BH FDR)",
        "Exact permutation tests controlling non-random folio, hand, and alternation structure",
    )
    lx0, ly0, lx1, ly1 = pc_l
    sp_tests = payload["quire_hand_clustering_fdr"]["tests"]
    f_th = load_font(12, bold=True)
    f_td = load_font(12, mono=True)
    cols_x = [lx0 + 8, lx0 + 475, lx0 + 620, lx0 + 750, lx0 + 875, lx0 + 1015, lx0 + 1155]
    headers = ["Spatial / Codicological Hypothesis Test", "Observed", "Effect / V", "Z-Score", "Perm p", "BH q", "Tier"]
    draw.rectangle([lx0, ly0, lx1, ly0 + 24], fill=(234, 228, 214))
    for cx, h_t in zip(cols_x, headers):
        draw.text((cx, ly0 + 5), h_t, fill=HEADER_SLATE, font=f_th)

    row_step = 20
    for ti, t in enumerate(sp_tests[:12]):
        ry = ly0 + 26 + ti * row_step
        if ti % 2 == 1:
            draw.rectangle([lx0, ry - 1, lx1, ry + row_step - 1], fill=(248, 245, 238))
        draw.text((cols_x[0], ry + 1), _trunc(draw, t["label"], load_font(12), 455), fill=TEXT_DARK, font=load_font(12))
        draw.text((cols_x[1], ry + 1), f"{t['obs']:.3f}", fill=TEXT_DARK, font=f_td)
        draw.text((cols_x[2], ry + 1), f"{t['effect_size_v']:+.3f}", fill=TEXT_DARK, font=f_td)
        z_col = COL_RED if abs(t["z_score"]) >= 2.5 else TEXT_DARK
        draw.text((cols_x[3], ry + 1), f"{t['z_score']:+.2f}", fill=z_col, font=f_td)
        draw.text((cols_x[4], ry + 1), f"{t['p_perm']:.4f}", fill=TEXT_MUTED, font=f_td)
        q_col = COL_GREEN if t["sig_fdr_05"] else TEXT_MUTED
        draw.text((cols_x[5], ry + 1), f"{t['q_bh']:.4f}", fill=q_col, font=f_td)
        badge_t = "[T1 FDR]" if t["sig_fdr_05"] else "[Null]"
        b_bg = (224, 242, 230) if t["sig_fdr_05"] else (238, 236, 230)
        b_fg = COL_GREEN if t["sig_fdr_05"] else TEXT_MUTED
        draw.rounded_rectangle([cols_x[6], ry, cols_x[6] + 92, ry + 17], radius=4, fill=b_bg)
        draw.text((cols_x[6] + 8, ry + 2), badge_t, fill=b_fg, font=load_font(10, bold=True, mono=True))

    # Panel D (Bottom-Right): Key Accounting & Codicology Callout Box
    pc_r = draw_panel_box(
        draw, (1356, 1096, W - 24, H - 40),
        "D. CANON ACCOUNTING & QUIRE-20 FORENSICS",
    )
    rx0, ry0, rx1, ry1 = pc_r
    bullets = [
        ("Zero-Drop Word Coverage:", f"{seg['n_words_assigned']:,} / {seg['n_words_total']:,} (100.00%, SHA:{seg['word_ids_sha256']})"),
        ("Discrete Numbered Entries:", f"{seg['n_entries_total']} total ({seg['n_starred']} star-keyed + {seg['n_unstarred']} unstarred/coda)"),
        ("Quire 20 Architecture:", "14-leaf septenion (ff.103r–116v); center bifolium ff.109–110 excised"),
        ("Pre-Gap vs Post-Gap Half:", f"ff.103r–108v: {seg['pre_gap_entries']} entries | ff.111r–116v: {seg['post_gap_entries']} entries"),
        ("Scribe Hand Split:", f"Hand Q0: {meta['q0_entries']} entries ({meta['q0_pages']} pp) | Hand Q1: {meta['q1_entries']} entries ({meta['q1_pages']} pp)"),
        ("Optical Star Pigment Mix:", f"Red: {seg['pigment_counts']['red_painted']} | Ochre: {seg['pigment_counts']['ochre_wash']} | Unpainted Ink: {seg['pigment_counts']['unpainted_ink']}"),
        ("Mean Starred Recipe Size:", f"{seg['mean_starred_words']:.1f} words / {seg['mean_starred_lines']:.2f} lines (median {seg['median_starred_words']:.0f}w)"),
        ("Unstarred Blocks:", "116r (S206) bottom prose block + 116v (S207) 50-word terminal coda"),
    ]
    for bi, (k, v) in enumerate(bullets):
        yy = ry0 + 6 + bi * 32
        draw.text((rx0 + 6, yy), k, fill=HEADER_SLATE, font=load_font(13, bold=True))
        draw.text((rx0 + 210, yy), _trunc(draw, v, load_font(13), rx1 - rx0 - 216), fill=TEXT_DARK, font=load_font(13))

    draw_footer(
        draw, W, H,
        "Source: src/star_recipe_canon_v7.py -> data/v7/star_recipe_canon.json | 100% Zero-Reference Optical & Statistical Reconstruction",
        f"Phase 7 Frontier #3 | Plate 1 of 3 | Seed {SEED}",
    )
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    im.save(PLATE_1)


def render_plate_2(payload: dict[str, Any]) -> None:
    """Plate 2: Normalized Execution-Time Curves (t=0->1), Controlled Header vs Interior [T1] Proof Bars, 5-Stage State Machine & Top Idioms."""
    W, H = 2200, 1460
    im = Image.new("RGB", (W, H), BG_PARCHMENT)
    draw = ImageDraw.Draw(im)

    ep = payload["execution_pipeline_t0_t1"]
    ctrl = payload["entry_header_vs_interior_line_fdr"]
    gr = payload["five_slot_grammar"]

    draw_header_banner(
        draw, W,
        "PLATE 7.8 — INTERNAL ALGORITHMIC EXECUTION PIPELINE & CANONICAL 5-SLOT RECIPE GRAMMAR",
        f"Multi-Line Starred Recipes (N={ep['n_multiline_starred_recipes']}) Aligned on Relative Time t in [0,1] | Line-Initial Controlled FDR | Entropy Reduction: {gr['entropy_reduction_bits']:.3f} bits ({gr['entropy_reduction_pct']:.1f}%, z={gr['z_score']:+.1f})",
        f"T1 SIGNALS: {ep['n_sig_fdr_05']}/{len(ep['signals'])} EXEC | {ctrl['n_features_sig_fdr_05']} FEAT | {ctrl['n_stems_sig_fdr_05']} STEMS",
    )

    f_ax = load_font(12, bold=True)
    f_sm = load_font(11)
    f_tiny = load_font(10, mono=True)
    f_td = load_font(12, mono=True)

    # Panel A (Top-Left): Normalized Execution-Time Curves (t = 0 -> 1)
    pa = draw_panel_box(
        draw, (24, 120, 1130, 745),
        "A. NORMALIZED EXECUTION-TIME TRAJECTORIES (t = 0.0 -> 1.0)",
        "Z-scored decile trajectories across 5 stages (10,000 perms)",
    )
    ax0, ay0, ax1, ay1 = pa
    plot_x0, plot_x1 = ax0 + 62, ax1 - 24
    plot_y0, plot_y1 = ay0 + 64, ay1 - 54
    plot_w, plot_h = plot_x1 - plot_x0, plot_y1 - plot_y0

    # Shaded 5 stage vertical bands
    stage_bg = [(245, 236, 224), (236, 243, 240), (242, 240, 246), (244, 240, 228), (236, 238, 245)]
    stage_short = ["S1: Header", "S2: Intake", "S3: Medial", "S4: Process", "S5: Cadence"]
    for si in range(5):
        sx0 = int(plot_x0 + si * plot_w / 5.0)
        sx1 = int(plot_x0 + (si + 1) * plot_w / 5.0)
        draw.rectangle([sx0, plot_y0, sx1, plot_y1], fill=stage_bg[si])
        draw.line([sx0, plot_y0, sx0, plot_y1], fill=CARD_BORDER, width=1)
        tw = draw.textlength(stage_short[si], font=f_ax)
        draw.text(((sx0 + sx1) / 2 - tw / 2, plot_y0 + 6), stage_short[si], fill=TEXT_MUTED, font=f_ax)

    # Plot 5 key structural curves (z-normalized across their own 10 deciles so all trajectories share clean scale)
    sig_map = {s["signal"]: s for s in ep["signals"]}
    curves = [
        ("gallows_init_rate", "Gallows Opener (p/t/k/f)", COL_RED),
        ("tall_core_rate", "Desk-Chart Tall-Core", COL_OCHRE),
        ("op_rate", "Operational Class (Op)", COL_TEAL),
        ("qo_rate", "-qo Operational Burst", COL_INK),
        ("rare_upstream_rate", "Rare Upstream Act I–IV Stem", COL_PLUM),
    ]

    # Compute z-scored deciles
    z_curves = []
    y_min_z, y_max_z = -2.2, 2.8
    for key, lbl, col in curves:
        s = sig_map[key]
        arr = np.array(s["decile_means"], dtype=np.float64)
        z_arr = (arr - arr.mean()) / (arr.std() + 1e-9)
        y_min_z = min(y_min_z, float(z_arr.min()) - 0.3)
        y_max_z = max(y_max_z, float(z_arr.max()) + 0.3)
        z_curves.append((key, lbl, col, z_arr, s))

    # Horizontal gridlines (z = -2, -1, 0, +1, +2)
    for zv in [-2, -1, 0, 1, 2]:
        if y_min_z <= zv <= y_max_z:
            yy = int(plot_y1 - ((zv - y_min_z) / (y_max_z - y_min_z)) * plot_h)
            draw.line([plot_x0, yy, plot_x1, yy], fill=(175, 170, 160) if zv == 0 else GRID_LINE, width=2 if zv == 0 else 1)
            draw.text((plot_x0 - 38, yy - 7), f"{zv:+d}σ", fill=TEXT_MUTED, font=f_tiny)

    # Legend in two tidy rows above plot
    for ci, (key, lbl, col, z_arr, s) in enumerate(z_curves):
        lx = plot_x0 + (ci % 3) * 335
        ly = ay0 + 4 + (ci // 3) * 26
        draw.line([lx, ly + 8, lx + 22, ly + 8], fill=col, width=4)
        star_m = "*" if s["sig_fdr_05"] else ""
        ltxt = f"{lbl} (ρ={s['decile_spearman_rho']:+.2f}, q={s['q_bh']:.3f}{star_m})"
        draw.text((lx + 28, ly + 1), ltxt, fill=TEXT_DARK, font=f_sm)

    # Draw curves
    xs_dec = [int(plot_x0 + (d + 0.5) * plot_w / 10.0) for d in range(10)]
    for key, lbl, col, z_arr, s in z_curves:
        pts = [
            (xs_dec[d], int(plot_y1 - ((z_arr[d] - y_min_z) / (y_max_z - y_min_z)) * plot_h))
            for d in range(10)
        ]
        for i in range(9):
            draw.line([pts[i], pts[i + 1]], fill=col, width=3)
        for x, y in pts:
            draw.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col, outline=(255, 255, 255), width=1)

    draw.rectangle([plot_x0, plot_y0, plot_x1, plot_y1], outline=TEXT_DARK, width=2)
    for d in range(10):
        lbl = f"{(d + 0.5) / 10.0:.2f}"
        tw = draw.textlength(lbl, font=f_tiny)
        draw.text((xs_dec[d] - tw / 2, plot_y1 + 8), lbl, fill=TEXT_MUTED, font=f_tiny)
    draw.text((plot_x0 + plot_w // 2 - 140, plot_y1 + 28), "Normalized Execution Time t in [0.0, 1.0] (Entry Start -> Cadence)", fill=TEXT_DARK, font=f_ax)

    # Panel B (Top-Right): Controlled Recipe-First-Line vs Interior-Line Opener [T1] Proof Bars
    pb = draw_panel_box(
        draw, (1146, 120, W - 24, 745),
        "B. CONTROLLED RECIPE-HEADER vs INTERIOR OPENER [T1]",
        f"N={ctrl['n_header_lines']} headers vs {ctrl['n_interior_lines']} interior lines",
    )
    bx0, by0, bx1, by1 = pb
    feats = ctrl["feature_battery"][:12]
    bar_x0 = bx0 + 265
    bar_x1 = bx1 - 190
    bar_mid = (bar_x0 + bar_x1) // 2
    max_abs_lr = max(2.2, max(abs(f["log2_rr"]) for f in feats) + 0.3)

    draw.text((bx0 + 6, by0 + 4), "Morphological / Desk-Chart Feature", fill=HEADER_SLATE, font=f_ax)
    draw.text((bar_x0 + 4, by0 + 4), "<- Interior", fill=COL_INK, font=f_sm)
    hdr_t = "Header ->"
    draw.text((bar_x1 - draw.textlength(hdr_t, font=f_sm) - 4, by0 + 4), hdr_t, fill=COL_RED, font=f_sm)
    draw.text((bar_x1 + 10, by0 + 4), "log2RR | BH q", fill=HEADER_SLATE, font=f_ax)

    draw.line([bar_mid, by0 + 26, bar_mid, by1 - 24], fill=TEXT_DARK, width=2)
    step_y = (by1 - by0 - 54) // len(feats)
    for idx, f in enumerate(feats):
        ry = by0 + 30 + idx * step_y
        if idx % 2 == 1:
            draw.rectangle([bx0, ry - 2, bx1, ry + step_y - 4], fill=(248, 245, 238))
        draw.text((bx0 + 6, ry + 7), _trunc(draw, f["label"], load_font(12, bold=f["sig_fdr_05"]), 252), fill=TEXT_DARK, font=load_font(12, bold=f["sig_fdr_05"]))
        lr = f["log2_rr"]
        px_len = int(round((abs(lr) / max_abs_lr) * ((bar_x1 - bar_x0) / 2.0 - 8)))
        col = (COL_RED if lr >= 0 else COL_INK) if f["sig_fdr_05"] else (172, 168, 160)
        if lr >= 0:
            draw.rectangle([bar_mid, ry + 5, bar_mid + px_len, ry + step_y - 10], fill=col)
        else:
            draw.rectangle([bar_mid - px_len, ry + 5, bar_mid, ry + step_y - 10], fill=col)
        star_s = " [T1]" if f["sig_fdr_05"] else ""
        stat_s = f"{lr:+.2f} | {f['q_bh']:.4f}{star_s}"
        draw.text((bar_x1 + 10, ry + 7), stat_s, fill=(COL_GREEN if f["sig_fdr_05"] else TEXT_MUTED), font=load_font(11, bold=f["sig_fdr_05"], mono=True))

    # Bottom scale for Panel B
    for tick in [-2, -1, 0, 1, 2]:
        tx = int(bar_mid + (tick / max_abs_lr) * ((bar_x1 - bar_x0) / 2.0 - 8))
        tl = f"{tick:+d}" if tick != 0 else "0"
        draw.text((tx - 8, by1 - 18), tl, fill=TEXT_MUTED, font=f_tiny)

    # Panel C (Bottom-Left): Canonical 5-Stage Recipe State Machine Transition Diagram
    pc = draw_panel_box(
        draw, (24, 762, 1250, H - 40),
        "C. CANONICAL 5-SLOT RECIPE FORMULA STATE MACHINE & EMPIRICAL TRANSITION MATRIX",
        f"Conditional Entropy Reduction: Delta H = {gr['entropy_reduction_bits']:.4f} bits ({gr['entropy_reduction_pct']:.1f}%), z = {gr['z_score']:+.1f}, p = {gr['p_perm']:.4f}",
    )
    cx0, cy0, cx1, cy1 = pc

    # Left sub-area: Directed 5-node state machine flow diagram; Right sub-area: Exact 5x5 probability heatmap!
    flow_x0, flow_x1 = cx0 + 8, cx0 + 695
    flow_y0, flow_y1 = cy0 + 8, cy1 - 8
    node_centers = [
        (flow_x0 + 102, flow_y0 + 78),   # G0 Header
        (flow_x0 + 355, flow_y0 + 66),   # G1 Operator Frame
        (flow_x0 + 355, flow_y0 + 305),  # G2 Nominal Substrate
        (flow_x0 + 108, flow_y0 + 358),  # G3 Process Modifier
        (flow_x0 + 595, flow_y0 + 188),  # G4 Cadence Closer
    ]
    node_cols = [COL_RED, COL_TEAL, COL_OCHRE, COL_PLUM, COL_INK]
    tp = np.array(gr["transition_probs"], dtype=np.float64)

    # Draw edges with P >= 0.08
    for i in range(5):
        for j in range(5):
            if i == j or tp[i, j] < 0.08:
                continue
            p_ij = tp[i, j]
            x_a, y_a = node_centers[i]
            x_b, y_b = node_centers[j]
            dx, dy = x_b - x_a, y_b - y_a
            dist = math.hypot(dx, dy) + 1e-6
            ux, uy = dx / dist, dy / dist
            # Offset perpendicular cleanly so i->j and j->i never overlap
            px, py = -uy * 16, ux * 16
            sx, sy = x_a + ux * 74 + px, y_a + uy * 36 + py
            ex, ey = x_b - ux * 74 + px, y_b - uy * 36 + py
            lw = max(1, int(round(p_ij * 9)))
            ecol = node_cols[i]
            draw.line([(sx, sy), (ex, ey)], fill=ecol, width=lw)
            ang = math.atan2(ey - sy, ex - sx)
            ah = 10
            p1 = (ex - ah * math.cos(ang - 0.4), ey - ah * math.sin(ang - 0.4))
            p2 = (ex - ah * math.cos(ang + 0.4), ey - ah * math.sin(ang + 0.4))
            draw.polygon([(ex, ey), p1, p2], fill=ecol)
            # Position label at 44% along edge + extra perpendicular clearance
            frac = 0.44 if i < j else 0.56
            mx = sx + (ex - sx) * frac + px * 0.65
            my = sy + (ey - sy) * frac + py * 0.65
            plbl = f"{p_ij:.2f}"
            pw = draw.textlength(plbl, font=f_tiny)
            draw.rounded_rectangle([mx - pw / 2 - 4, my - 8, mx + pw / 2 + 4, my + 8], radius=3, fill=CARD_BG, outline=ecol, width=1)
            draw.text((mx - pw / 2, my - 6), plbl, fill=ecol, font=f_tiny)

    # Draw the 5 rounded state nodes on top
    for i, (nx, ny) in enumerate(node_centers):
        sname = GRAMMAR_STATES[i]
        slbl = GRAMMAR_SHORT[sname]
        cnt = gr["state_counts"][sname]
        self_p = tp[i, i]
        box_w, box_h = 152, 62
        draw.rounded_rectangle([nx - box_w // 2, ny - box_h // 2, nx + box_w // 2, ny + box_h // 2], radius=10, fill=node_cols[i], outline=HEADER_SLATE, width=2)
        t1 = f"G{i}: {slbl}"
        t2 = f"n={cnt:,} | loop={self_p:.2f}"
        draw.text((nx - draw.textlength(t1, font=load_font(12, bold=True)) / 2, ny - 19), t1, fill=(255, 255, 255), font=load_font(12, bold=True))
        draw.text((nx - draw.textlength(t2, font=f_tiny) / 2, ny + 4), t2, fill=(242, 238, 228), font=f_tiny)

    # Entropy KPI banner inside Panel C bottom-left
    kpi_y = flow_y1 - 84
    draw.rounded_rectangle([flow_x0 + 6, kpi_y, flow_x1 - 6, flow_y1 - 4], radius=6, fill=(240, 235, 222), outline=CARD_BORDER, width=1)
    f_kpi = load_font(11, mono=True)
    draw.text((flow_x0 + 16, kpi_y + 9), "INFORMATION-THEORETIC GRAMMAR PROOF (10,000 WITHIN-RECIPE SHUFFLES)", fill=HEADER_SLATE, font=load_font(12, bold=True))
    draw.text((flow_x0 + 16, kpi_y + 31), f"H(S)={gr['unigram_entropy_bits']:.4f}b -> H(S_t+1|S_t)={gr['conditional_entropy_bits']:.4f}b | Delta H={gr['entropy_reduction_bits']:.4f}b ({gr['entropy_reduction_pct']:.1f}%)", fill=TEXT_DARK, font=f_kpi)
    draw.text((flow_x0 + 16, kpi_y + 52), f"Order-Shuffled Null={gr['null_entropy_reduction_mean_bits']:.4f} +/- {gr['null_entropy_reduction_std_bits']:.4f}b | Z={gr['z_score']:+.2f}, p={gr['p_perm']:.4f}", fill=COL_GREEN, font=f_kpi)

    # Right sub-area of Panel C: Exact 5x5 Transition Probability Matrix Heatmap
    hm_x0 = flow_x1 + 56
    hm_y0 = cy0 + 48
    cell_sz = 84
    draw.text((hm_x0 + 60, cy0 + 6), "Empirical P(State_t+1 | State_t)", fill=HEADER_SLATE, font=load_font(13, bold=True))
    short_codes = ["G0\nHdr", "G1\nOp", "G2\nNom", "G3\nMod", "G4\nCls"]
    for j in range(5):
        draw.text((hm_x0 + j * cell_sz + 24, hm_y0 - 22), f"->G{j}", fill=TEXT_DARK, font=f_ax)
        draw.text((hm_x0 - 44, hm_y0 + j * cell_sz + 32), f"G{j}->", fill=TEXT_DARK, font=f_ax)
    for i in range(5):
        for j in range(5):
            v = tp[i, j]
            # Warm parchment -> deep teal/slate ramp
            r_c = int(248 - v * 195)
            g_c = int(244 - v * 118)
            b_c = int(234 - v * 92)
            x_c = hm_x0 + j * cell_sz
            y_c = hm_y0 + i * cell_sz
            draw.rectangle([x_c, y_c, x_c + cell_sz - 2, y_c + cell_sz - 2], fill=(r_c, g_c, b_c), outline=CARD_BORDER, width=1)
            tcol = (255, 255, 255) if v > 0.36 else TEXT_DARK
            vs = f"{v:.3f}"
            draw.text((x_c + cell_sz / 2 - draw.textlength(vs, font=load_font(13, bold=True, mono=True)) / 2, y_c + 24), vs, fill=tcol, font=load_font(13, bold=True, mono=True))
            cnt_s = f"({gr['transition_counts'][i][j]})"
            draw.text((x_c + cell_sz / 2 - draw.textlength(cnt_s, font=f_tiny) / 2, y_c + 46), cnt_s, fill=tcol, font=f_tiny)

    # Panel D (Bottom-Right): Top Recurring Multi-Word De-Drifted Operational Idioms + Top Header Stems
    pd = draw_panel_box(
        draw, (1266, 762, W - 24, H - 40),
        "D. TOP RECURRING DE-DRIFTED OPERATIONAL IDIOMS & HEADER STEMS",
        "Cross-recipe multi-word idioms & FDR-verified entry-opening stems",
    )
    dx0, dy0, dx1, dy1 = pd
    # Subtable 1: Top 12 bigrams
    cols_d = [dx0 + 8, dx0 + 48, dx0 + 275, dx0 + 355, dx0 + 445, dx0 + 530]
    hdr_d = ["#", "De-Drifted Bigram Idiom", "Freq", "Recipes", "Mean t", "Modal Stage"]
    draw.rectangle([dx0, dy0, dx1, dy0 + 24], fill=(234, 228, 214))
    for cx, ht in zip(cols_d, hdr_d):
        draw.text((cx, dy0 + 5), ht, fill=HEADER_SLATE, font=f_ax)
    bigrams = gr["top_de_drifted_bigrams"][:11]
    for bi, bg in enumerate(bigrams):
        ry = dy0 + 28 + bi * 24
        if bi % 2 == 1:
            draw.rectangle([dx0, ry - 2, dx1, ry + 21], fill=(248, 245, 238))
        draw.text((cols_d[0], ry + 2), f"{bi + 1:2d}", fill=TEXT_MUTED, font=f_td)
        draw.text((cols_d[1], ry + 2), _trunc(draw, bg["idiom"], load_font(12, bold=True, mono=True), 218), fill=HEADER_SLATE, font=load_font(12, bold=True, mono=True))
        draw.text((cols_d[2], ry + 2), f"{bg['count']:3d}", fill=TEXT_DARK, font=f_td)
        draw.text((cols_d[3], ry + 2), f"{bg['n_recipes']:3d}", fill=TEXT_DARK, font=f_td)
        draw.text((cols_d[4], ry + 2), f"{bg['mean_exec_t']:.2f}", fill=COL_TEAL, font=f_td)
        draw.text((cols_d[5], ry + 2), bg["modal_stage"], fill=TEXT_MUTED, font=f_sm)

    # Subtable 2: Top Header-Enriched & Interior-Enriched Line-Opener Stems (Controlled FDR)
    sy0 = dy0 + 306
    draw.line([dx0, sy0 - 6, dx1, sy0 - 6], fill=CARD_BORDER, width=2)
    draw.text((dx0 + 8, sy0), "TOP CONTROLLED HEADER vs INTERIOR LINE-OPENER STEMS (BH FDR)", fill=HEADER_SLATE, font=f_ax)
    stems_show = ctrl["stem_battery"][:10]
    scols = [dx0 + 8, dx0 + 165, dx0 + 275, dx0 + 380, dx0 + 495, dx0 + 615]
    shdrs = ["De-Drifted Stem", "Hdr / Int", "Rate Ratio", "Z-Score", "BH q", "Direction"]
    draw.rectangle([dx0, sy0 + 22, dx1, sy0 + 44], fill=(234, 228, 214))
    for cx, ht in zip(scols, shdrs):
        draw.text((cx, sy0 + 26), ht, fill=HEADER_SLATE, font=f_ax)
    for si, st in enumerate(stems_show):
        ry = sy0 + 48 + si * 23
        if si % 2 == 1:
            draw.rectangle([dx0, ry - 2, dx1, ry + 20], fill=(248, 245, 238))
        draw.text((scols[0], ry + 2), st["stem"], fill=HEADER_SLATE, font=load_font(12, bold=True, mono=True))
        draw.text((scols[1], ry + 2), f"{st['header_count']:2d} / {st['interior_count']:3d}", fill=TEXT_DARK, font=f_td)
        draw.text((scols[2], ry + 2), f"{st['rate_ratio']:.2f}x", fill=TEXT_DARK, font=f_td)
        draw.text((scols[3], ry + 2), f"{st['z_score']:+.2f}", fill=(COL_RED if st["z_score"] > 2 else COL_INK), font=f_td)
        draw.text((scols[4], ry + 2), f"{st['q_bh']:.4f}", fill=(COL_GREEN if st["sig_fdr_05"] else TEXT_MUTED), font=f_td)
        d_lbl = "HEADER [T1]" if (st["sig_fdr_05"] and st["direction"] == "header_enriched") else ("INTERIOR [T1]" if st["sig_fdr_05"] else st["direction"].replace("_enriched", ""))
        d_col = COL_RED if "HEADER" in d_lbl else (COL_INK if "INTERIOR" in d_lbl else TEXT_MUTED)
        draw.text((scols[5], ry + 2), d_lbl, fill=d_col, font=load_font(11, bold=st["sig_fdr_05"], mono=True))

    draw_footer(
        draw, W, H,
        "Source: src/star_recipe_canon_v7.py -> data/v7/star_recipe_canon.json | Controlled 10,000-Permutation Exact BH Step-Up FDR",
        f"Phase 7 Frontier #3 | Plate 2 of 3 | Seed {SEED}",
    )
    im.save(PLATE_2)


def render_plate_3(payload: dict[str, Any], recipes: list[dict[str, Any]]) -> None:
    """Plate 3: Protocol Family Clustering (K=3..7), Upstream 6-Act Provenance Heatmap & 6 Annotated Star-Recipe Trace Cards."""
    W, H = 2200, 1460
    im = Image.new("RGB", (W, H), BG_PARCHMENT)
    draw = ImageDraw.Draw(im)

    pf = payload["protocol_families"]
    up_sum = payload["upstream_provenance_summary"]
    opt_k = pf["selected_k"]
    fams = pf["families"]

    draw_header_banner(
        draw, W,
        "PLATE 7.9 — PROTOCOL FAMILIES, UPSTREAM PROVENANCE & ANNOTATED RECIPE TRACES",
        f"Optimal K={opt_k} Protocol Families (Silhouette={pf['selected_silhouette']:.3f}, BIC={pf['selected_bic']:.1f}) | Real Rare-Stem IDF-Cosine Linkage to Acts I–IV & 85–86 Switchboard ({up_sum['linked_pct']:.1f}% Linked)",
        f"K={opt_k} FAMILIES | 6 UPSTREAM ACTS | 6 TRACE CARDS",
    )

    f_ax = load_font(12, bold=True)
    f_sm = load_font(11)
    f_tiny = load_font(10, mono=True)
    f_td = load_font(12, mono=True)

    # Panel A (Top-Left): Model Selection (K=3..7) + Protocol Family Centroid Table
    pa = draw_panel_box(
        draw, (24, 120, 1080, 690),
        "A. PROTOCOL FAMILY MODEL SELECTION (K=3..7 SILHOUETTE & BIC) & CLUSTER PROFILES",
        "Standardized structural, pigment, Desk-Chart & upstream affinity features",
    )
    ax0, ay0, ax1, ay1 = pa

    # Top half of Panel A: Dual-axis K=3..7 Silhouette & BIC chart
    ms = pf["model_selection_k3_to_k7"]
    cx0, cy0, cx1, cy1 = ax0 + 60, ay0 + 26, ax1 - 74, ay0 + 198
    cw, ch = cx1 - cx0, cy1 - cy0
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(250, 248, 242), outline=CARD_BORDER, width=1)
    ks = [m["k"] for m in ms]
    sils = [m["silhouette"] for m in ms]
    bics = [m["bic"] for m in ms]
    s_lo, s_hi = min(sils) - 0.03, max(sils) + 0.03
    b_lo, b_hi = min(bics) - 120, max(bics) + 120

    # Legend
    draw.line([cx0 + 10, ay0 + 10, cx0 + 34, ay0 + 10], fill=COL_TEAL, width=3)
    draw.text((cx0 + 40, ay0 + 3), "Mean Silhouette (higher better, left axis)", fill=COL_TEAL, font=f_sm)
    draw.line([cx0 + 320, ay0 + 10, cx0 + 344, ay0 + 10], fill=COL_RED, width=3)
    draw.text((cx0 + 350, ay0 + 3), "Spherical BIC (lower better, right axis)", fill=COL_RED, font=f_sm)

    xs_k = [int(cx0 + (i + 0.5) * cw / len(ks)) for i in range(len(ks))]
    s_pts, b_pts = [], []
    for i, m in enumerate(ms):
        sy = int(cy1 - ((m["silhouette"] - s_lo) / max(s_hi - s_lo, 1e-6)) * ch)
        by = int(cy1 - ((m["bic"] - b_lo) / max(b_hi - b_lo, 1e-6)) * ch)
        s_pts.append((xs_k[i], sy))
        b_pts.append((xs_k[i], by))
        if m["k"] == opt_k:
            draw.rectangle([xs_k[i] - 32, cy0 + 2, xs_k[i] + 32, cy1 - 2], fill=(232, 244, 238))
            draw.text((xs_k[i] - 26, cy0 + 4), f"OPT K={opt_k}", fill=COL_GREEN, font=load_font(10, bold=True, mono=True))
        draw.text((xs_k[i] - 12, cy1 + 5), f"K={m['k']}", fill=TEXT_DARK, font=f_ax)

    for i in range(len(ks) - 1):
        draw.line([s_pts[i], s_pts[i + 1]], fill=COL_TEAL, width=3)
        draw.line([b_pts[i], b_pts[i + 1]], fill=COL_RED, width=3)
    for i, (sx, sy) in enumerate(s_pts):
        draw.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=COL_TEAL, outline=(255, 255, 255), width=1)
        s_txt = f"{sils[i]:.3f}"
        sw_t = draw.textlength(s_txt, font=f_tiny)
        lx_s = sx - sw_t / 2 - 14
        ly_s = sy - 19
        draw.rounded_rectangle([lx_s - 3, ly_s - 1, lx_s + sw_t + 3, ly_s + 12], radius=2, fill=(250, 248, 242))
        draw.text((lx_s, ly_s), s_txt, fill=COL_TEAL, font=f_tiny)
    for i, (bx, by) in enumerate(b_pts):
        draw.rectangle([bx - 4, by - 4, bx + 4, by + 4], fill=COL_RED, outline=(255, 255, 255), width=1)
        b_txt = f"{bics[i]:.0f}"
        bw_t = draw.textlength(b_txt, font=f_tiny)
        lx_b = bx - bw_t / 2 + 16
        ly_b = by + 8
        draw.rounded_rectangle([lx_b - 3, ly_b - 1, lx_b + bw_t + 3, ly_b + 12], radius=2, fill=(250, 248, 242))
        draw.text((lx_b, ly_b), b_txt, fill=COL_RED, font=f_tiny)

    # Bottom half of Panel A: Cluster Profile Table
    ty0 = cy1 + 32
    tcols = [ax0 + 6, ax0 + 365, ax0 + 425, ax0 + 495, ax0 + 575, ax0 + 660, ax0 + 755, ax0 + 860]
    thdrs = ["Protocol Family (Data-Driven Name)", "N", "Words", "Op/Nom", "-qo%", "Red/Och/Ink", "Q0/Q1%", "Top Act Lift"]
    draw.rectangle([ax0, ty0, ax1, ty0 + 24], fill=(234, 228, 214))
    for cx, ht in zip(tcols, thdrs):
        draw.text((cx, ty0 + 5), ht, fill=HEADER_SLATE, font=f_ax)

    row_h = min(46, (ay1 - ty0 - 30) // max(1, len(fams)))
    for fi, fam in enumerate(fams):
        ry = ty0 + 28 + fi * row_h
        if fi % 2 == 1:
            draw.rectangle([ax0, ry - 2, ax1, ry + row_h - 4], fill=(248, 245, 238))
        fcol = FAMILY_PALETTE[fi % len(FAMILY_PALETTE)]
        draw.rectangle([ax0 + 4, ry + 5, ax0 + 12, ry + row_h - 10], fill=fcol)
        draw.text((tcols[0] + 14, ry + 10), _trunc(draw, fam["name"], load_font(12, bold=True), 342), fill=HEADER_SLATE, font=load_font(12, bold=True))
        draw.text((tcols[1], ry + 10), f"{fam['n_recipes']:3d}", fill=TEXT_DARK, font=f_td)
        draw.text((tcols[2], ry + 10), f"{fam['mean_words']:5.1f}", fill=TEXT_DARK, font=f_td)
        draw.text((tcols[3], ry + 10), f"{fam['mean_op_nom']:.2f}", fill=COL_TEAL, font=f_td)
        draw.text((tcols[4], ry + 10), f"{100 * fam['mean_qo_rate']:4.1f}%", fill=TEXT_DARK, font=f_td)
        draw.text((tcols[5], ry + 10), f"{fam['red_painted_pct']:.0f}/{fam['ochre_wash_pct']:.0f}/{fam['unpainted_ink_pct']:.0f}", fill=TEXT_MUTED, font=f_tiny)
        draw.text((tcols[6], ry + 10), f"{fam['hand_q0_pct']:.0f}/{fam['hand_q1_pct']:.0f}", fill=TEXT_DARK, font=f_td)
        lift_s = f"{fam['dominant_act_lift']:.2f}x"
        draw.text((tcols[7], ry + 10), lift_s, fill=COL_RED if fam["dominant_act_lift"] >= 1.25 else TEXT_DARK, font=load_font(12, bold=True, mono=True))

    # Panel B (Top-Right): Protocol Families x Upstream 6-Act & 85-86 Switchboard Provenance Heatmap
    pb = draw_panel_box(
        draw, (1096, 120, W - 24, 690),
        "B. PROTOCOL FAMILIES x UPSTREAM 6-ACT & 85–86 SWITCHBOARD PROVENANCE HEATMAP",
        "Cell color = 10,000-perm Z-score of rare-stem IDF-cosine | * = BH FDR q < 0.05",
    )
    hx0, hy0, hx1, hy1 = pb
    hm_cells = {(c["family_id"], c["upstream_act"]): c for c in pf["family_x_upstream_heatmap"]}

    grid_x0 = hx0 + 235
    grid_x1 = hx1 - 16
    grid_y0 = hy0 + 54
    grid_y1 = hy1 - 86
    cw_h = (grid_x1 - grid_x0) // len(UPSTREAM_ACTS)
    ch_h = (grid_y1 - grid_y0) // opt_k

    for ai, act in enumerate(UPSTREAM_ACTS):
        xc = grid_x0 + ai * cw_h + cw_h // 2
        lines_a = UPSTREAM_SHORT[act].split("\n")
        for li, ln in enumerate(lines_a):
            lw_t = draw.textlength(ln, font=f_ax)
            draw.text((xc - lw_t / 2, hy0 + 10 + li * 16), ln, fill=HEADER_SLATE, font=f_ax)

    for fi, fam in enumerate(fams):
        yc = grid_y0 + fi * ch_h
        fcol = FAMILY_PALETTE[fi % len(FAMILY_PALETTE)]
        draw.rectangle([hx0 + 4, yc + 8, hx0 + 12, yc + ch_h - 8], fill=fcol)
        draw.text((hx0 + 18, yc + ch_h // 2 - 14), _trunc(draw, fam["name"], load_font(12, bold=True), 210), fill=TEXT_DARK, font=load_font(12, bold=True))
        draw.text((hx0 + 18, yc + ch_h // 2 + 4), f"n={fam['n_recipes']} ({fam['pct_recipes']:.1f}%)", fill=TEXT_MUTED, font=f_tiny)

        for ai, act in enumerate(UPSTREAM_ACTS):
            cell = hm_cells[(fam["family_id"], act)]
            zv = cell["z_score"]
            z_clip = max(-4.0, min(4.0, zv)) / 4.0
            if z_clip >= 0:
                # Warm parchment -> rich crimson/terracotta
                rc = int(248 - z_clip * 62)
                gc = int(244 - z_clip * 172)
                bc = int(234 - z_clip * 174)
            else:
                # Warm parchment -> deep slate-blue
                t = -z_clip
                rc = int(248 - t * 184)
                gc = int(244 - t * 136)
                bc = int(234 - t * 88)
            x_c = grid_x0 + ai * cw_h
            draw.rectangle([x_c + 2, yc + 2, x_c + cw_h - 2, yc + ch_h - 2], fill=(rc, gc, bc), outline=CARD_BORDER, width=1)
            if cell["sig_fdr_05"]:
                draw.rectangle([x_c + 4, yc + 4, x_c + cw_h - 4, yc + ch_h - 4], outline=HEADER_GOLD, width=2)
            tcol = (255, 255, 255) if abs(z_clip) > 0.52 else TEXT_DARK
            s1 = f"z={zv:+.2f}" + ("*" if cell["sig_fdr_05"] else "")
            s2 = f"cos={cell['mean_cosine']:.3f}"
            draw.text((x_c + cw_h / 2 - draw.textlength(s1, font=load_font(13, bold=True, mono=True)) / 2, yc + ch_h // 2 - 16), s1, fill=tcol, font=load_font(13, bold=True, mono=True))
            draw.text((x_c + cw_h / 2 - draw.textlength(s2, font=f_tiny) / 2, yc + ch_h // 2 + 4), s2, fill=tcol, font=f_tiny)

    # Bottom provenance summary strip inside Panel B
    sy_b = grid_y1 + 14
    draw.rounded_rectangle([hx0 + 4, sy_b, hx1 - 4, hy1 - 4], radius=6, fill=(240, 235, 222), outline=CARD_BORDER, width=1)
    p_cnts = up_sum["primary_act_counts"]
    summary_line1 = "Primary Upstream Act Assignments across Canon (Real Rare-Stem IDF-Cosine, ZERO Modulo):"
    summary_line2 = "  |  ".join(f"{a.split(' ')[0]} {a.split(' ')[1]}: {p_cnts.get(a, 0)}" for a in UPSTREAM_ACTS)
    draw.text((hx0 + 16, sy_b + 10), summary_line1, fill=HEADER_SLATE, font=load_font(12, bold=True))
    draw.text((hx0 + 16, sy_b + 34), _trunc(draw, summary_line2, f_td, hx1 - hx0 - 32), fill=TEXT_DARK, font=f_td)

    # Panel C (Bottom, full width): 6 Complete Annotated Star-Recipe Structural Trace Cards
    pc = draw_panel_box(
        draw, (24, 706, W - 24, H - 40),
        "C. SIX ANNOTATED STAR-RECIPE STRUCTURAL TRACE CARDS (REAL STAR CROPS, 5-STAGE GRAMMAR & UPSTREAM PROVENANCE)",
        "Curated exemplars spanning Protocol Families, Optical Star Pigments, Hands Q0/Q1 & Upstream Codex Acts",
    )
    cx0, cy0, cx1, cy1 = pc

    showcase_ids = [s["recipe_id"] for s in payload["sample_annotated_recipes"][:6]]
    rec_by_id = {r["recipe_id"]: r for r in recipes}
    cards = [rec_by_id[rid] for rid in showcase_ids if rid in rec_by_id]

    card_cols = 3
    card_rows = 2
    gap_x, gap_y = 16, 14
    cw_c = (cx1 - cx0 - gap_x * (card_cols - 1)) // card_cols
    ch_c = (cy1 - cy0 - gap_y * (card_rows - 1)) // card_rows

    scan_cache: dict[str, Image.Image] = {}
    st_cols = [COL_RED, COL_TEAL, COL_OCHRE, COL_PLUM, COL_INK]

    for idx, r in enumerate(cards[:6]):
        col_i = idx % card_cols
        row_i = idx // card_cols
        x0 = cx0 + col_i * (cw_c + gap_x)
        y0 = cy0 + row_i * (ch_c + gap_y)
        x1 = x0 + cw_c
        y1 = y0 + ch_c
        fcol = FAMILY_PALETTE[(r["protocol_family_id"] - 1) % len(FAMILY_PALETTE)]

        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(252, 249, 242), outline=fcol, width=2)
        draw.rectangle([x0 + 2, y0 + 2, x1 - 2, y0 + 34], fill=fcol)
        hdr_txt = f"{r['recipe_id']} | Folio {r['folio']} ({r['scan_id']}) | Hand {r['hand']} | {r['n_lines']}L, {r['n_words']}w"
        draw.text((x0 + 12, y0 + 9), hdr_txt, fill=(255, 255, 255), font=load_font(13, bold=True))

        # Real star thumbnail on top-left inside card
        th_sz = 84
        tx0, ty0_c = x0 + 12, y0 + 44
        if r["star_bbox"]:
            sid = r["scan_id"]
            if sid not in scan_cache:
                scan_cache[sid] = Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB")
            sc_im = scan_cache[sid]
            sw_i, sh_i = sc_im.size
            bx_a, by_a, bx_b, by_b = r["star_bbox"]
            mx, my = (bx_a + bx_b) // 2, (by_a + by_b) // 2
            half = max((bx_b - bx_a) // 2, (by_b - by_a) // 2) + 12
            crop = sc_im.crop((max(0, mx - half), max(0, my - half), min(sw_i, mx + half), min(sh_i, my + half)))
            im.paste(crop.resize((th_sz, th_sz), Image.Resampling.LANCZOS), (tx0, ty0_c))
            pcol = COL_RED if r["pigment_class"] == "red_painted" else (COL_OCHRE if r["pigment_class"] == "ochre_wash" else COL_INK)
            draw.rectangle([tx0 - 1, ty0_c - 1, tx0 + th_sz + 1, ty0_c + th_sz + 1], outline=pcol, width=2)
        else:
            draw.rectangle([tx0, ty0_c, tx0 + th_sz, ty0_c + th_sz], fill=(235, 230, 220), outline=COL_UNSTAR, width=2)
            draw.text((tx0 + 10, ty0_c + 34), "UNSTARRED", fill=TEXT_MUTED, font=f_tiny)

        # Metadata block right of star thumbnail
        mx0 = tx0 + th_sz + 14
        mw = x1 - mx0 - 10
        draw.text((mx0, ty0_c), _trunc(draw, r["protocol_family"], load_font(12, bold=True), mw), fill=HEADER_SLATE, font=load_font(12, bold=True))
        draw.text((mx0, ty0_c + 19), f"Pigment: {r['pigment_class']} | Op/Nom={r['op_nom']:.2f} | -qo={100*r['qo_rate']:.1f}%", fill=TEXT_DARK, font=f_sm)
        draw.text((mx0, ty0_c + 37), _trunc(draw, f"Primary Upstream: {r['primary_upstream_act']}", load_font(11, bold=True), mw), fill=COL_RED, font=load_font(11, bold=True))
        top_f = r["top_upstream_folios"][:2]
        f_str = ", ".join(f"{f['folio']}({f['scan_id']}:{f['cosine']:.2f})" for f in top_f) if top_f else "Endogenous"
        draw.text((mx0, ty0_c + 54), _trunc(draw, f"Top Folios: {f_str}", f_tiny, mw), fill=TEXT_MUTED, font=f_tiny)
        sh_st = top_f[0]["shared_stems"][:4] if top_f else r["top_stems"][:4]
        draw.text((mx0, ty0_c + 70), _trunc(draw, f"Linked Rare Stems: {', '.join(sh_st)}", f_tiny, mw), fill=COL_TEAL, font=f_tiny)

        # 5-stage execution ribbon across bottom of card
        rib_y0 = ty0_c + th_sz + 14
        rib_h = y1 - rib_y0 - 10
        seg_w = (cw_c - 24) // 5
        for si, st in enumerate(r["stage_trace"]):
            sx0 = x0 + 12 + si * seg_w
            sx1 = sx0 + seg_w - 4
            scol = st_cols[si]
            draw.rounded_rectangle([sx0, rib_y0, sx1, rib_y0 + rib_h], radius=5, fill=(244, 240, 232), outline=scol, width=1)
            draw.rectangle([sx0 + 1, rib_y0 + 1, sx1 - 1, rib_y0 + 20], fill=scol)
            st_lbl = f"S{si + 1} ({st['n_tok']}w)"
            draw.text((sx0 + 6, rib_y0 + 4), st_lbl, fill=(255, 255, 255), font=load_font(10, bold=True, mono=True))
            dom_s = st["dom_state"].split("_")[0]
            draw.text((sx0 + 6, rib_y0 + 25), f"Role: {dom_s}", fill=HEADER_SLATE, font=load_font(10, bold=True))
            toks_s = st["sample_tokens"][:3]
            for ti_s, tk in enumerate(toks_s):
                draw.text((sx0 + 6, rib_y0 + 41 + ti_s * 15), _trunc(draw, tk, f_tiny, seg_w - 14), fill=TEXT_DARK, font=f_tiny)

    draw_footer(
        draw, W, H,
        "Source: src/star_recipe_canon_v7.py -> data/v7/star_recipe_canon.json | Real Rare-Stem IDF-Cosine Upstream Provenance (ZERO Modulo)",
        f"Phase 7 Frontier #3 | Plate 3 of 3 | Seed {SEED}",
    )
    im.save(PLATE_3)


# ---------------------------------------------------------------------------
# 6. Comprehensive Scientific Report Generator (ACT_V_306_STAR_RECIPE_CANON.md)
# ---------------------------------------------------------------------------

def write_markdown_report(payload: dict[str, Any]) -> None:
    seg = payload["segmentation_summary"]
    meta = payload["metadata"]
    ep = payload["execution_pipeline_t0_t1"]
    ctrl = payload["entry_header_vs_interior_line_fdr"]
    gr = payload["five_slot_grammar"]
    pf = payload["protocol_families"]
    sp = payload["quire_hand_clustering_fdr"]
    up = payload["upstream_provenance_summary"]
    samples = payload["sample_annotated_recipes"]

    lines: list[str] = []
    lines.append("# Phase 7 Frontier #3 — Act V Star-Keyed Recipe Canon: Zero-Drop Algorithmic Alignment, 5-Slot Procedure Grammar & Upstream Provenance")
    lines.append("")
    lines.append("> **Strict Zero-Reference Protocol**: Every measurement, optical star boundary, pigment classification, 10,000-permutation exact Benjamini-Hochberg FDR test, unsupervised cluster, and upstream codex linkage in this dossier is derived exclusively from local verified Phase 3–6 artifacts (`data/v3/`, `data/v4/`, `data/v5/`, `data/v6/`, `data/codicology/`) and native-resolution scans (`data/scans/S184.jpg..S207.jpg`). Zero external theories, zero external transcription alphabets, and zero fabricated glosses are used.")
    lines.append("")
    lines.append("## 1. Executive Headline Metrics")
    lines.append("")
    lines.append("| Metric | Verified Value | Audit Verification |")
    lines.append("| :--- | :--- | :--- |")
    lines.append(f"| **Act V Codex Span** | `S184..S207` (24 pages, Quire 20 `ff.103r–116v`, center bifolium `ff.109–110` excised) | Matches codicology & Site G6 |")
    lines.append(f"| **Zero-Drop Word Accounting** | **`{seg['n_words_assigned']:,} / {seg['n_words_total']:,}` (`100.00%`)** | Exact `word_id` SHA-256 prefix `{seg['word_ids_sha256']}` |")
    lines.append(f"| **Discrete Canon Entries** | **`{seg['n_entries_total']}` entries** (`{seg['n_starred']}` star-keyed + `{seg['n_unstarred']}` unstarred blocks/coda) | `R001..R{seg['n_entries_total']:03d}` |")
    lines.append(f"| **Optical Star Pigment Mix** | `{seg['pigment_counts']['red_painted']}` Red-Painted, `{seg['pigment_counts']['ochre_wash']}` Ochre-Wash, `{seg['pigment_counts']['unpainted_ink']}` Unpainted Ink | Center-hub RGB excess vs local vellum |")
    lines.append(f"| **Execution-Time Pipeline (`t in [0,1]`)** | **`{ep['n_sig_fdr_05']} / {len(ep['signals'])}` signals `[T1]`** (`BH q < 0.05`, 10,000 perms) | Multi-line starred recipes (`N={ep['n_multiline_starred_recipes']}`) |")
    lines.append(f"| **Header vs Interior Line-Opener Control** | **`{ctrl['n_features_sig_fdr_05']}` structural features & `{ctrl['n_stems_sig_fdr_05']}` stems `[T1]`** (`BH q < 0.05`) | Strict within-recipe line-initial control |")
    lines.append(f"| **Canonical 5-Slot Formula Grammar** | **`Delta H = {gr['entropy_reduction_bits']:.4f}` bits (`{gr['entropy_reduction_pct']:.1f}%`)** | `z = {gr['z_score']:+.2f}`, `p = {gr['p_perm']:.4f}` (10,000 shuffles) |")
    lines.append(f"| **Unsupervised Protocol Families** | **Optimal `K = {pf['selected_k']}`** (Silhouette `{pf['selected_silhouette']:.4f}`, BIC `{pf['selected_bic']:.1f}`) | Evaluated across `K = 3..7` |")
    lines.append(f"| **Quire-20 / Hand / Pigment Spatial FDR** | **`{sp['n_sig_fdr_05']} / {len(sp['tests'])}` tests `[T1]`** (`BH q < 0.05`, 10,000 perms) | Folio, hand, alternation & upstream tests |")
    lines.append(f"| **Real Upstream Provenance Coverage** | **`{up['n_linked']} / {seg['n_entries_total']}` (`{up['linked_pct']:.1f}%`)** linked via rare IDF stems (`df <= 25`) | Zero synthetic/modulo assignment |")
    lines.append("")

    lines.append("## 2. Zero-Drop Star-Entry Segmentation & Optical Pigment Classification (`S184..S207`)")
    lines.append("")
    lines.append("Act V occupies the entire 14-leaf septenion **Quire 20** (`ff.103r–116v`), whose innermost conjugate bifolium (`ff.109–110`, Site G6) was physically excised, dividing the surviving canon into two balanced 12-page halves: **Pre-Excision (`ff.103r–108v`, `S184..S195`)** and **Post-Excision (`ff.111r–116v`, `S196..S207`)**.")
    lines.append("")
    lines.append("To eliminate column-1 tall-gallows false positives and capture gutter-shaded recto margins (`S200`, `S202`, `S204`), our optical detector:")
    lines.append("1. Fits a robust per-page linear slope `x_left(y)` to the physical prose column from `corpus_v4.json`.")
    lines.append("2. Explicitly masks all prose word bounding boxes (`bx >= x_left(y) - 18px`) so tall initial glyphs cannot trigger margin detections.")
    lines.append("3. Detects radial star components in the left-margin corridor using Gaussian-normalized darkness, redness, and yellowness channels, splitting vertically touching stars and merging fragmented rays.")
    lines.append("4. Measures optical pigment strictly within each star's **inner 56% center hub** relative to the local vellum 85th-percentile reflectance (`dRG`, `dYB`, `dDark`), cleanly resolving `red_painted`, `ochre_wash`, and `unpainted_ink` stars.")
    lines.append("5. Assigns every `corpus_v4` word across `S184..S207` (`10,094` words total) with **100.00% zero-drop accounting** to discrete numbered entries `R001..R" + f"{seg['n_entries_total']:03d}` (`{seg['n_starred']}` star-keyed recipes + `{seg['n_unstarred']}` unstarred blocks including the lower prose block on `116r/S206` and the 50-word terminal coda on `116v/S207`).")
    lines.append("")
    lines.append("### Per-Page Segmentation & Pigment Ledger (`S184..S207`)")
    lines.append("")
    lines.append("| Scan | Folio | Side | Hand | Bifolium | Words | Entries | Starred | Unstarred | Red | Ochre | Unpainted Ink |")
    lines.append("| :--- | :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for pg in seg["per_page"]:
        lines.append(
            f"| `{pg['scan_id']}` | `{pg['folio']}` | {pg['side']} | `{pg['hand']}` | {pg['bifolium_id']} | "
            f"{pg['n_words']} | {pg['n_entries']} | {pg['n_starred']} | {pg['n_unstarred']} | "
            f"{pg['red_painted']} | {pg['ochre_wash']} | {pg['unpainted_ink']} |"
        )
    lines.append("")
    lines.append("Visual plate: [canon_act5_star_segmentation_overview.png](data/v7/plates/canon_act5_star_segmentation_overview.png).")
    lines.append("")

    lines.append("## 3. Internal Algorithmic Execution Pipeline (`t in [0.0, 1.0]`) & Controlled Header vs Interior Line-Opener FDR")
    lines.append("")
    lines.append(f"Normalizing all `{ep['n_multiline_starred_recipes']}` multi-line starred recipes (`>= 2` lines, `>= 8` words) onto relative execution time `t in [0.0, 1.0]` across 5 procedural stages (`S1: Entry-Header`, `S2: Intake/Setup`, `S3: Medial Action`, `S4: Secondary Process`, `S5: Terminal Cadence`) and testing within-recipe stage exchangeability over **10,000 exact permutations** with exact Benjamini-Hochberg step-up FDR reveals strong, ordered internal procedural staging (`{ep['n_sig_fdr_05']}/{len(ep['signals'])}` signals `[T1]` at `BH q < 0.05`):")
    lines.append("")
    lines.append("| Execution Signal | S1 Header | S2 Intake | S3 Medial | S4 Process | S5 Cadence | Peak Stage | Decile `rho` | Pos `z` | Perm `p` | Exact `BH q` | Status |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | ---: | :---: |")
    for s in ep["signals"]:
        st = "**[T1]**" if s["sig_fdr_05"] else "[Null]"
        sm = s["stage_means"]
        lines.append(
            f"| {s['label']} | {sm[0]:.4f} | {sm[1]:.4f} | {sm[2]:.4f} | {sm[3]:.4f} | {sm[4]:.4f} | "
            f"{s['peak_stage']} | {s['decile_spearman_rho']:+.3f} | {s['positional_z']:+.2f} | "
            f"{s['p_perm']:.4f} | {s['q_bh']:.4f} | {st} |"
        )
    lines.append("")

    lines.append("### Controlled Recipe-First-Line Opener vs Recipe-Interior-Line Opener (`10,000` Permutations + BH FDR)")
    lines.append("")
    lines.append(f"Because manuscript lines exhibit generic line-initial formatting, a rigorous proof of recipe-header grammar must compare **Line-0 Openers (`N = {ctrl['n_header_lines']}`)** strictly against **Interior Line (`>= 1`) Openers (`N = {ctrl['n_interior_lines']}`)** using within-recipe line permutations (preserving each recipe's exact line count, hand, and folio). Out of `{len(ctrl['feature_battery'])}` structural features, **`{ctrl['n_features_sig_fdr_05']}` survive exact BH FDR (`q < 0.05`)**:")
    lines.append("")
    lines.append("| Structural Opener Feature | Header Rate | Interior Rate | Rate Ratio | `log2(RR)` | `z` | Perm `p` | Exact `BH q` | Direction |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |")
    for f in ctrl["feature_battery"]:
        tag = "**[T1]** " if f["sig_fdr_05"] else ""
        lines.append(
            f"| {f['label']} | {f['header_rate']:.4f} ({f['header_count']}) | {f['interior_rate']:.4f} ({f['interior_count']}) | "
            f"{f['rate_ratio']:.2f}x | {f['log2_rr']:+.2f} | {f['z_score']:+.2f} | {f['p_perm']:.4f} | {f['q_bh']:.4f} | {tag}{f['direction']} |"
        )
    lines.append("")

    lines.append("#### Top Controlled Line-Opener De-Drifted Stems (from 50-Stem Battery)")
    lines.append("")
    lines.append("| De-Drifted Stem | Header Cnt | Interior Cnt | Rate Ratio | `z` | Perm `p` | Exact `BH q` | Direction |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |")
    for st in ctrl["stem_battery"][:12]:
        tag = "**[T1]** " if st["sig_fdr_05"] else ""
        lines.append(
            f"| `{st['stem']}` | {st['header_count']} | {st['interior_count']} | {st['rate_ratio']:.2f}x | "
            f"{st['z_score']:+.2f} | {st['p_perm']:.4f} | {st['q_bh']:.4f} | {tag}{st['direction']} |"
        )
    lines.append("")

    lines.append("## 4. Canonical 5-Slot Recipe Formula Grammar & Recurring Operational Idioms")
    lines.append("")
    lines.append(f"Mapping all starred-recipe tokens onto five purely morphological functional states (`G0_HEADER_INIT`, `G1_OPERATOR_FRAME`, `G2_NOMINAL_SUBSTRATE`, `G3_PROCESS_MODIFIER`, `G4_CADENCE_CLOSE`) yields a sharply constrained first-order state machine:")
    lines.append(f"- **Unigram State Entropy**: `H(S) = {gr['unigram_entropy_bits']:.4f}` bits")
    lines.append(f"- **Conditional Transition Entropy**: `H(S_t+1 | S_t) = {gr['conditional_entropy_bits']:.4f}` bits")
    lines.append(f"- **Empirical Entropy Reduction**: **`Delta H = {gr['entropy_reduction_bits']:.4f}` bits (`{gr['entropy_reduction_pct']:.1f}%`)** vs within-recipe order-shuffled null `{gr['null_entropy_reduction_mean_bits']:.4f} +/- {gr['null_entropy_reduction_std_bits']:.4f}` bits (**`z = {gr['z_score']:+.2f}`**, **`p = {gr['p_perm']:.4f}`** over 10,000 permutations).")
    lines.append("")
    lines.append("### Empirical `5 x 5` Transition Probability Matrix `P(State_t+1 | State_t)`")
    lines.append("")
    lines.append("| From \\ To | `G0_HEADER_INIT` | `G1_OPERATOR_FRAME` | `G2_NOMINAL_SUBSTRATE` | `G3_PROCESS_MODIFIER` | `G4_CADENCE_CLOSE` |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for i, sname in enumerate(gr["states"]):
        row_s = " | ".join(f"{gr['transition_probs'][i][j]:.3f} ({gr['transition_counts'][i][j]})" for j in range(5))
        lines.append(f"| `{sname}` | {row_s} |")
    lines.append("")

    lines.append("### Top Recurring Multi-Word De-Drifted Operational Idioms")
    lines.append("")
    lines.append("| Rank | De-Drifted Bigram Idiom | Total Freq | Distinct Recipes | Mean Execution `t` | Modal Stage |")
    lines.append("| ---: | :--- | ---: | ---: | ---: | :--- |")
    for idx, bg in enumerate(gr["top_de_drifted_bigrams"][:12], start=1):
        lines.append(f"| {idx} | `{bg['idiom']}` | {bg['count']} | {bg['n_recipes']} | {bg['mean_exec_t']:.3f} | {bg['modal_stage']} |")
    lines.append("")
    lines.append("Visual plate: [canon_recipe_slot_grammar_alignment.png](data/v7/plates/canon_recipe_slot_grammar_alignment.png).")
    lines.append("")

    lines.append("## 5. Unsupervised Pharmaceutical Protocol Families (`K=3..7` Silhouette & BIC) & Quire/Hand Organization")
    lines.append("")
    lines.append("Clustering all Act V entries on 13 standardized morphological, Desk-Chart, pigment, and upstream-act affinity features across `K in {3, 4, 5, 6, 7}` (30 deterministic K-means++ restarts per `K`) selects **`K = " + f"{pf['selected_k']}`** (Silhouette = `" + f"{pf['selected_silhouette']:.4f}`, BIC = `{pf['selected_bic']:.1f}`):")
    lines.append("")
    lines.append("| `K` | Mean Silhouette | Spherical BIC | Inertia | Min Cluster Size | Composite Score |")
    lines.append("| :---: | ---: | ---: | ---: | ---: | ---: |")
    for m in pf["model_selection_k3_to_k7"]:
        mark = " **(Selected)**" if m["k"] == pf["selected_k"] else ""
        lines.append(f"| {m['k']}{mark} | {m['silhouette']:.4f} | {m['bic']:.1f} | {m['inertia']:.1f} | {m['min_cluster_size']} | {m['composite_score']:.4f} |")
    lines.append("")

    lines.append("### Protocol Family Centroid Profiles")
    lines.append("")
    lines.append("| Family | `N` (`%`) | Mean Words / Lines | `Op/Nom` | `-qo` Rate | Red / Ochre / Ink `%` | `Q0 / Q1 %` | Top Lifted Upstream Act |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :--- |")
    for fam in pf["families"]:
        lines.append(
            f"| **{fam['name']}** | {fam['n_recipes']} ({fam['pct_recipes']:.1f}%) | "
            f"{fam['mean_words']:.1f}w / {fam['mean_lines']:.1f}L | {fam['mean_op_nom']:.2f} | "
            f"{100 * fam['mean_qo_rate']:.1f}% | {fam['red_painted_pct']:.0f} / {fam['ochre_wash_pct']:.0f} / {fam['unpainted_ink_pct']:.0f} | "
            f"{fam['hand_q0_pct']:.0f} / {fam['hand_q1_pct']:.0f} | {fam['dominant_lifted_upstream_act']} ({fam['dominant_act_lift']:.2f}x) |"
        )
    lines.append("")

    lines.append("### Quire-20, Folio Run, Scribe Hand (`Q0` vs `Q1`) & Pigment Spatial Clustering (`10,000` Perms + BH FDR)")
    lines.append("")
    lines.append("| Codicological / Spatial Test | Metric | Observed | Effect / `V` | `z` | Perm `p` | Exact `BH q` | Status |")
    lines.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: |")
    for t in sp["tests"]:
        st = "**[T1]**" if t["sig_fdr_05"] else "[Null]"
        lines.append(
            f"| {t['label']} | `{t['metric']}` | {t['obs']:.4f} | {t['effect_size_v']:+.4f} | "
            f"{t['z_score']:+.2f} | {t['p_perm']:.4f} | {t['q_bh']:.4f} | {st} |"
        )
    lines.append("")

    lines.append("## 6. Real Recipe-by-Recipe Upstream Codex Provenance Index (Acts I–IV & `85–86` Switchboard)")
    lines.append("")
    lines.append(f"Using rare codex-wide stems and cores (`2 <= df <= 25` across 205 scans, weighted by smooth IDF and a `1.5x` specificity bonus for `labels_v4` diagram labels), **`{up['n_linked']} / {seg['n_entries_total']}` (`{up['linked_pct']:.1f}%`)** Act V entries link directly to verified upstream pages across `S004..S183` (zero modulo or synthetic assignment):")
    lines.append("")
    lines.append("| Upstream Act | Recipes Primarily Linked | Share of Canon | Mean Rare-Stem IDF Cosine | Top Linked Upstream Folios |")
    lines.append("| :--- | ---: | ---: | ---: | :--- |")
    for act in UPSTREAM_ACTS:
        cnt = up["primary_act_counts"].get(act, 0)
        pct = 100.0 * cnt / max(1, seg["n_entries_total"])
        mcos = up["mean_act_cosines"].get(act, 0.0)
        top_f = ", ".join(f"`{x['folio']}` ({x['scan_id']}, {x['n_hits']} hits)" for x in up["top_upstream_folios_by_act"].get(act, [])[:3])
        lines.append(f"| **{act}** | {cnt} | {pct:.1f}% | {mcos:.4f} | {top_f} |")
    lines.append("")

    lines.append("### Six Showcase Annotated Star-Recipe Traces")
    lines.append("")
    for r in samples[:6]:
        f_links = ", ".join(f"`{f['folio']}` ({f['scan_id']}, cos={f['cosine']:.2f}, stems: {', '.join(f['shared_stems'][:3])})" for f in r["top_upstream_folios"][:2])
        tr_str = " -> ".join(f"`{s['stage'].split(':')[0]}:{s['dom_state'].split('_')[0]}`[{', '.join(s['sample_tokens'][:2])}]" for s in r["stage_trace"])
        lines.append(f"- **`{r['recipe_id']}` (`{r['folio']}` / `{r['scan_id']}`, Hand `{r['hand']}`, `{r['pigment_class']}`, `{r['n_lines']}L/{r['n_words']}w`, `Op/Nom={r['op_nom']:.2f}`, `-qo={100*r['qo_rate']:.1f}%`)** — *{r['protocol_family']}*")
        lines.append(f"  - **Primary Upstream**: `{r['primary_upstream_act']}` | Top Folios: {f_links or 'Endogenous'}")
        lines.append(f"  - **5-Stage Trace**: {tr_str}")
    lines.append("")
    lines.append("Visual plate: [canon_protocol_families_and_provenance.png](data/v7/plates/canon_protocol_families_and_provenance.png).")
    lines.append("")
    lines.append("## 7. Reproducibility & Verification")
    lines.append("")
    lines.append(f"- Generator script: `src/star_recipe_canon_v7.py` (deterministic seed `{SEED}`, `N_PERMS = {N_PERMS}`)")
    lines.append("- Structured dataset: `data/v7/star_recipe_canon.json` (atomic `.tmp` + `os.replace()`)")
    lines.append("- Verification suite: `python3 -m unittest tests/test_recipe_canon_v7.py -v`")
    lines.append("")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main Orchestrator
# ---------------------------------------------------------------------------

def select_showcase_recipes(recipes: list[dict[str, Any]], opt_k: int) -> list[dict[str, Any]]:
    """Select 6 diverse, high-clarity annotated star recipes covering all protocol families & upstream acts."""
    chosen: list[dict[str, Any]] = []
    used_ids: set[str] = set()
    used_acts: set[str] = set()

    # First pick best multi-line starred exemplar from each protocol family (preferring distinct primary upstream acts & rich links)
    for fid in range(1, opt_k + 1):
        cands = [
            r for r in recipes
            if r["protocol_family_id"] == fid and r["has_star"] and r["star_bbox"] and 18 <= r["n_words"] <= 55 and r["top_upstream_folios"]
        ]
        if not cands:
            cands = [r for r in recipes if r["protocol_family_id"] == fid and r["has_star"] and r["star_bbox"] and r["n_words"] >= 12]
        if not cands:
            cands = [r for r in recipes if r["protocol_family_id"] == fid and r["n_words"] >= 12]
        if not cands:
            cands = [r for r in recipes if r["protocol_family_id"] == fid]
        cands.sort(
            key=lambda r: (
                1 if r["primary_upstream_act"] not in used_acts else 0,
                r["top_upstream_folios"][0]["cosine"] if r["top_upstream_folios"] else 0.0,
                r["n_lines"],
            ),
            reverse=True,
        )
        if cands:
            pick = cands[0]
            chosen.append(pick)
            used_ids.add(pick["recipe_id"])
            used_acts.add(pick["primary_upstream_act"])

    # Fill up to 6 with strongest remaining starred exemplar linked to an unrepresented upstream act (e.g. 85-86 Switchboard)
    while len(chosen) < 6:
        rem = [
            r for r in recipes
            if r["recipe_id"] not in used_ids and r["has_star"] and r["star_bbox"] and 18 <= r["n_words"] <= 55 and r["top_upstream_folios"]
        ]
        rem.sort(
            key=lambda r: (
                1 if r["primary_upstream_act"] not in used_acts else 0,
                1 if r["pigment_class"] == "red_painted" else 0,
                r["top_upstream_folios"][0]["cosine"],
            ),
            reverse=True,
        )
        if not rem:
            break
        pick = rem[0]
        chosen.append(pick)
        used_ids.add(pick["recipe_id"])
        used_acts.add(pick["primary_upstream_act"])

    return chosen[:6]


def run_pipeline() -> None:
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    print("[1/6] Loading verified Phase 3–6 local datasets...")
    with (DATA_DIR / "v4" / "corpus_v4.json").open(encoding="utf-8") as fh:
        c4 = json.load(fh)
    with (DATA_DIR / "v4" / "dedrifted_stream.json").open(encoding="utf-8") as fh:
        ds = json.load(fh)
    with (DATA_DIR / "v4" / "labels_v4.json").open(encoding="utf-8") as fh:
        labels_v4 = json.load(fh)
    with (DATA_DIR / "v3" / "grounded_semantics_v3.json").open(encoding="utf-8") as fh:
        gs3 = json.load(fh)
    with (DATA_DIR / "v6" / "desk_chart.json").open(encoding="utf-8") as fh:
        desk_chart = json.load(fh)
    with (DATA_DIR / "codicology" / "results.json").open(encoding="utf-8") as fh:
        cod_map = {x["scan_id"]: x for x in json.load(fh)["per_scan"]}

    dd_map: dict[str, dict[str, Any]] = {}
    for sn in range(ACT5_START, ACT5_END + 1):
        sid = f"S{sn:03d}"
        for l in ds["pages"][sid]["lines"]:
            for t in l["tokens"]:
                dd_map[t["word_id"]] = t

    word_pos_map: dict[str, str] = gs3["v3_morphology"]["word_pos"]
    desk_mapper = build_desk_chart_mapper(desk_chart)

    print("[2/6] Running zero-drop optical star segmentation & center-hub pigment classification (S184..S207)...")
    recipes, per_page, tot_words, assigned_words, wid_sha = run_star_segmentation(c4, cod_map)
    n_starred = sum(1 for r in recipes if r["has_star"])
    n_unstarred = len(recipes) - n_starred
    pig_counts = Counter(r["pigment_class"] for r in recipes if r["has_star"])
    print(f"      -> {len(recipes)} entries ({n_starred} starred + {n_unstarred} unstarred), {assigned_words}/{tot_words} words (100.0% zero-drop)")
    print(f"      -> Pigments: {dict(pig_counts)}")

    print("[3/6] Building real codex-wide rare-stem IDF upstream provenance index (S004..S183)...")
    up_idx = build_upstream_index(c4, ds, labels_v4, cod_map)

    print("[4/6] Running execution-time alignment, controlled Line-0 vs Interior FDR (10,000 perms), and 5-slot grammar...")
    exec_out = compute_execution_pipeline_and_fdr(recipes, dd_map, word_pos_map, desk_mapper, up_idx, rng)

    print("[5/6] Running K=3..7 protocol family clustering (Silhouette + BIC) and Quire-20/Hand spatial FDR...")
    clust_out = cluster_protocol_families_and_spatial_fdr(recipes, rng)

    # Summarize upstream provenance across canon
    prim_act_counts = Counter(r["primary_upstream_act"] for r in recipes)
    n_linked = sum(cnt for act, cnt in prim_act_counts.items() if act != "Unlinked_Endogenous")
    mean_act_cos = {
        a: round(float(np.mean([r["upstream_act_scores"][a] for r in recipes])), 5)
        for a in UPSTREAM_ACTS
    }
    folio_hit_ctr: dict[str, Counter[tuple[str, str]]] = {a: Counter() for a in UPSTREAM_ACTS}
    for r in recipes:
        for tf in r["top_upstream_folios"]:
            if tf["act"] in folio_hit_ctr:
                folio_hit_ctr[tf["act"]][(tf["scan_id"], tf["folio"])] += 1
    top_folios_by_act = {
        a: [{"scan_id": s, "folio": f, "n_hits": int(c)} for (s, f), c in folio_hit_ctr[a].most_common(5)]
        for a in UPSTREAM_ACTS
    }

    # Strip transient private keys before JSON serialization (keep JSON crisp < 4 MB)
    clean_recipes = []
    for r in recipes:
        cr = {k: v for k, v in r.items() if not k.startswith("_")}
        clean_recipes.append(cr)

    showcase = select_showcase_recipes(clean_recipes, clust_out["protocol_families"]["selected_k"])

    starred_w = [r["n_words"] for r in clean_recipes if r["has_star"]]
    starred_l = [r["n_lines"] for r in clean_recipes if r["has_star"]]

    payload: dict[str, Any] = {
        "metadata": {
            "phase": "Phase 7 Frontier #3 — Act V Star-Keyed Recipe Canon",
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "script": "src/star_recipe_canon_v7.py",
            "strict_zero_reference": True,
            "seed": SEED,
            "n_permutations": N_PERMS,
            "act5_scan_range": "S184..S207",
            "n_pages": 24,
            "n_recipes": len(clean_recipes),
            "n_starred_recipes": n_starred,
            "n_unstarred_entries": n_unstarred,
            "n_words": assigned_words,
            "q0_entries": sum(1 for r in clean_recipes if r["hand"] == "Q0"),
            "q1_entries": sum(1 for r in clean_recipes if r["hand"] == "Q1"),
            "q0_pages": sum(1 for p in per_page if p["hand"] == "Q0"),
            "q1_pages": sum(1 for p in per_page if p["hand"] == "Q1"),
            "runtime_seconds": round(time.time() - t0, 2),
        },
        "segmentation_summary": {
            "n_words_total": tot_words,
            "n_words_assigned": assigned_words,
            "zero_drop_pct": round(100.0 * assigned_words / max(1, tot_words), 4),
            "word_ids_sha256": wid_sha,
            "n_entries_total": len(clean_recipes),
            "n_starred": n_starred,
            "n_unstarred": n_unstarred,
            "pigment_counts": {
                "red_painted": int(pig_counts["red_painted"]),
                "ochre_wash": int(pig_counts["ochre_wash"]),
                "unpainted_ink": int(pig_counts["unpainted_ink"]),
            },
            "pre_gap_entries": sum(1 for r in clean_recipes if r["quire_half"] == "Quire20_PreGap_103_108"),
            "post_gap_entries": sum(1 for r in clean_recipes if r["quire_half"] == "Quire20_PostGap_111_116"),
            "mean_starred_words": round(float(np.mean(starred_w)), 2),
            "median_starred_words": round(float(np.median(starred_w)), 1),
            "mean_starred_lines": round(float(np.mean(starred_l)), 2),
            "per_page": per_page,
        },
        "execution_pipeline_t0_t1": exec_out["execution_pipeline_t0_t1"],
        "entry_header_vs_interior_line_fdr": exec_out["entry_header_vs_interior_line_fdr"],
        "five_slot_grammar": exec_out["five_slot_grammar"],
        "protocol_families": clust_out["protocol_families"],
        "quire_hand_clustering_fdr": clust_out["quire_hand_clustering_fdr"],
        "upstream_provenance_summary": {
            "method": "Rare codex-wide stem & core IDF-cosine (2 <= df <= 25 across 205 scans, 1.5x labels_v4 specificity bonus, sublinear act-size normalization)",
            "n_rare_upstream_stems_vocab": len(up_idx["upstream_rare_stems"]),
            "n_linked": int(n_linked),
            "n_unlinked": int(len(clean_recipes) - n_linked),
            "linked_pct": round(100.0 * n_linked / max(1, len(clean_recipes)), 2),
            "primary_act_counts": dict(prim_act_counts),
            "mean_act_cosines": mean_act_cos,
            "top_upstream_folios_by_act": top_folios_by_act,
        },
        "sample_annotated_recipes": showcase,
        "recipes": clean_recipes,
    }

    print("[6/6] Writing atomic JSON, 3 publication-grade PIL plates, and ACT_V_306_STAR_RECIPE_CANON.md...")
    atomic_write_json(OUT_JSON, payload)
    render_plate_1(payload, clean_recipes)
    render_plate_2(payload)
    render_plate_3(payload, clean_recipes)
    write_markdown_report(payload)

    sz_mb = OUT_JSON.stat().st_size / (1024 * 1024)
    print(f"DONE in {time.time() - t0:.2f}s | JSON: {sz_mb:.2f} MB | Optimal K={clust_out['protocol_families']['selected_k']} | Plates written to {PLATES_DIR}")


if __name__ == "__main__":
    run_pipeline()
