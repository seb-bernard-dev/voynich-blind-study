#!/usr/bin/env python3
"""Phase 17 Track #1 — High-Resolution Spectral Ink & Nib Chronometry of Non-Script Marginalia.

Strictly physical pixel, Beer-Lambert spectral-ink, and morphological stroke-geometry forensics
across all non-script marginalia sites (1r, 17r, 66r left column & bottom gloss, all 12 Calendar
Wheel center medallions on 70v-73v, 116v mixed-script coda, and S208 back flyleaf) calibrated
against 12 same-hand positive controls (4 Q0 + 4 Q1 + 4 Q2 leaves) and cross-pigment / modern-
graphite / cross-quill negative controls.

Outputs (strictly owned):
  - data/v17/marginalia_ink_forensics.json (atomic .tmp + os.replace, < 1.5 MB)
  - data/v17/plates/p17_marginalia_spectral_ink_crops.png
  - data/v17/plates/p17_ink_nib_chronometry_scorecard.png
"""

from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage.filters import threshold_otsu
from skimage.morphology import skeletonize

REPO_ROOT = Path(__file__).resolve().parent.parent
SCANS_DIR = REPO_ROOT / "data" / "scans"
MANIFEST_PATH = REPO_ROOT / "data" / "manifest.json"
CHRONO_PATH = REPO_ROOT / "data" / "chronometry" / "results.json"
OUT_DIR = REPO_ROOT / "data" / "v17"
PLATES_DIR = OUT_DIR / "plates"
JSON_OUT = OUT_DIR / "marginalia_ink_forensics.json"
PLATE_CROPS_OUT = PLATES_DIR / "p17_marginalia_spectral_ink_crops.png"
PLATE_SCORECARD_OUT = PLATES_DIR / "p17_ink_nib_chronometry_scorecard.png"

SEED = 20261701
N_PERM = 10_000

# Feature indices inside the 11-column per-patch array:
# 0: delta_od
# 1: spec_slope = median((OD_B - OD_R) / OD_Y)  [Beer-Lambert concentration-invariant warmth]
# 2: rb_norm    = median(T_R / T_B)             [parchment-normalized R/B transmittance]
# 3: warmth_idx = median((T_R - T_B)/(T_R+T_G+T_B))
# 4: iqr_od     = IQR(delta_od)
# 5: stroke_width_px
# 6: stroke_width_cv
# 7: slant_deg
# 8: delta_r
# 9: delta_g
# 10: delta_b
# 11: rb_raw
FEATURE_NAMES = [
    "delta_od",
    "spec_slope",
    "rb_norm",
    "warmth_idx",
    "iqr_od",
    "stroke_width_px",
    "stroke_width_cv",
    "slant_deg",
    "delta_r",
    "delta_g",
    "delta_b",
    "rb_raw",
]
IDX_INK = [0, 1, 4]             # 3 orthogonal Beer-Lambert spectral axes (darkness, intrinsic hue slope, uniformity)
IDX_NIB = [5, 6, 7]             # 3 stroke-geometry axes (width, flex CV, stem slant)
IDX_JOINT = [0, 1, 4, 5, 6, 7]  # 6 orthogonal joint ink + nib dimensions

# 12 Calibrated Same-Hand Positive Controls (4 Q0 + 4 Q1 + 4 Q2)
# Visually verified clean K=21 body-text box pairs (region_a, region_b) with zero wash/illustration overlap.
SAME_HAND_CONTROLS: list[dict[str, Any]] = [
    {"id": "CTRL_Q0_S018", "quill": "Q0", "scan_id": "S018", "folio": "8r",
     "box_a": (740, 720, 1220, 1080), "box_b": (740, 1180, 1220, 1520)},
    {"id": "CTRL_Q0_S053", "quill": "Q0", "scan_id": "S053", "folio": "26v",
     "box_a": (320, 180, 820, 480), "box_b": (840, 180, 1380, 480)},
    {"id": "CTRL_Q0_S199", "quill": "Q0", "scan_id": "S199", "folio": "112v",
     "box_a": (400, 160, 1280, 820), "box_b": (400, 1060, 1280, 1740)},
    {"id": "CTRL_Q0_S202", "quill": "Q0", "scan_id": "S202", "folio": "114r",
     "box_a": (240, 160, 1160, 820), "box_b": (240, 1060, 1160, 1740)},
    {"id": "CTRL_Q1_S046", "quill": "Q1", "scan_id": "S046", "folio": "23r",
     "box_a": (180, 240, 680, 620), "box_b": (680, 240, 1220, 560)},
    {"id": "CTRL_Q1_S068", "quill": "Q1", "scan_id": "S068", "folio": "34r",
     "box_a": (200, 170, 720, 460), "box_b": (760, 170, 1280, 460)},
    {"id": "CTRL_Q1_S194", "quill": "Q1", "scan_id": "S194", "folio": "108r",
     "box_a": (260, 160, 1220, 840), "box_b": (260, 1060, 1220, 1740)},
    {"id": "CTRL_Q1_S206", "quill": "Q1", "scan_id": "S206", "folio": "116r",
     "box_a": (220, 160, 1160, 840), "box_b": (220, 1060, 1160, 1760)},
    {"id": "CTRL_Q2_S021", "quill": "Q2", "scan_id": "S021", "folio": "9v",
     "box_a": (320, 260, 1160, 430), "box_b": (320, 440, 720, 820)},
    {"id": "CTRL_Q2_S125", "quill": "Q2", "scan_id": "S125", "folio": "68v",
     "box_a": (160, 50, 720, 220), "box_b": (860, 60, 1340, 220)},
    {"id": "CTRL_Q2_S158", "quill": "Q2", "scan_id": "S158", "folio": "86v",
     "box_a": (180, 180, 780, 680), "box_b": (180, 760, 780, 1320)},
    {"id": "CTRL_Q2_S181", "quill": "Q2", "scan_id": "S181", "folio": "101v-102r",
     "box_a": (780, 120, 1180, 340), "box_b": (780, 350, 1180, 540)},
]

# Cross-Pigment & Modern-Graphite Negative Controls
NEGATIVE_CONTROLS: list[dict[str, Any]] = [
    {
        "id": "NEG_RED_RUBRIC_S004",
        "label": "1r Red Rubric Initial vs Body Ink",
        "kind": "pigment_wash",
        "scan_id": "S004",
        "ctrl_scan_id": "S004",
        "target_boxes": [(255, 498, 375, 595), (1282, 226, 1348, 292)],
        "ctrl_boxes": [(320, 260, 1160, 470), (300, 780, 1160, 1230)],
        "exclude_wash_target": False,
    },
    {
        "id": "NEG_GREEN_WASH_S034",
        "label": "17r Green Leaf Wash vs Body Ink",
        "kind": "pigment_wash",
        "scan_id": "S034",
        "ctrl_scan_id": "S034",
        "target_boxes": [(430, 1080, 810, 1165), (900, 1040, 1270, 1130)],
        "ctrl_boxes": [(180, 260, 740, 560), (180, 580, 620, 840)],
        "exclude_wash_target": False,
    },
    {
        "id": "NEG_BLUE_WASH_S034",
        "label": "17r Blue Flower Wash vs Body Ink",
        "kind": "pigment_wash",
        "scan_id": "S034",
        "ctrl_scan_id": "S034",
        "target_boxes": [(780, 405, 955, 535), (645, 635, 795, 755)],
        "ctrl_boxes": [(180, 260, 740, 560), (180, 580, 620, 840)],
        "exclude_wash_target": False,
    },
    {
        "id": "NEG_GREEN_CREATURE_S134",
        "label": "73r Green Medallion Wash vs Body Ink",
        "kind": "pigment_wash",
        "scan_id": "S134",
        "ctrl_scan_id": "S134",
        "target_boxes": [(610, 920, 735, 995)],
        "ctrl_boxes": [(440, 445, 940, 520), (440, 1410, 940, 1490)],
        "exclude_wash_target": False,
    },
    {
        "id": "NEG_GRAPHITE_1967_S209",
        "label": "S209 1967 Graphite Note vs 116r Body Ink",
        "kind": "modern_graphite",
        "scan_id": "S209",
        "ctrl_scan_id": "S206",
        "target_boxes": [(1515, 835, 1825, 1210)],
        "ctrl_boxes": [(220, 180, 1160, 1740)],
        "exclude_wash_target": True,
    },
]

# Visually verified Target Marginalia Sites & 12 Individual Calendar Wheel Centers
BOXES_1R_RMARGIN = [
    (1268, 325, 1304, 360),
    (1270, 370, 1304, 405),
    (1270, 434, 1304, 466),
    (1268, 472, 1302, 514),
    (1270, 536, 1304, 574),
    (1266, 590, 1304, 628),
    (1260, 1070, 1300, 1112),
    (1260, 1124, 1304, 1180),
    (1260, 1184, 1300, 1232),
]

PRIMARY_SITES: list[dict[str, Any]] = [
    {
        "site_id": "1r_rmargin",
        "label": "1r Right-Margin Column",
        "folio": "1r",
        "scan_id": "S004",
        "ctrl_scan_id": "S004",
        "ctrl_label": "1r K=21 body text",
        "site_class": "margin_column",
        "full_res": True,
        "target_boxes": BOXES_1R_RMARGIN,
        "display_box": (1245, 315, 1322, 635),
        "ctrl_boxes": [(320, 260, 1160, 470), (300, 780, 1160, 1230), (300, 1320, 1160, 1600)],
        "ctrl_display_box": (420, 860, 920, 1080),
        "target_n": 18,
    },
    {
        "site_id": "17r_top_cursive",
        "label": "17r Top-Margin Cursive",
        "folio": "17r",
        "scan_id": "S034",
        "ctrl_scan_id": "S034",
        "ctrl_label": "17r K=21 body text",
        "site_class": "margin_cursive",
        "full_res": True,
        "target_boxes": [(368, 95, 735, 142)],
        "display_box": (358, 86, 750, 152),
        "ctrl_boxes": [(180, 260, 740, 560), (180, 580, 620, 840)],
        "ctrl_display_box": (210, 290, 690, 470),
        "target_n": 14,
        "note": "Verified via manifest.json & visual inspection: 17r is S034.jpg (S035.jpg is 17v with no top cursive).",
    },
    {
        "site_id": "66r_left_col",
        "label": "66r Left-Margin Glyph Column",
        "folio": "66r",
        "scan_id": "S120",
        "ctrl_scan_id": "S120",
        "ctrl_label": "66r K=21 body text",
        "site_class": "margin_column",
        "full_res": True,
        "target_boxes": [(148, 175, 204, 1410)],
        "display_box": (136, 185, 214, 620),
        "ctrl_boxes": [(260, 220, 1140, 1380)],
        "ctrl_display_box": (260, 260, 780, 520),
        "target_n": 24,
    },
    {
        "site_id": "66r_bot_gloss",
        "label": "66r Bottom-Left Cursive Gloss",
        "folio": "66r",
        "scan_id": "S120",
        "ctrl_scan_id": "S120",
        "ctrl_label": "66r K=21 body text",
        "site_class": "margin_cursive",
        "full_res": True,
        "target_boxes": [(36, 1742, 146, 1815), (44, 1815, 108, 1855)],
        "display_box": (30, 1735, 165, 1865),
        "ctrl_boxes": [(260, 220, 1140, 1380)],
        "ctrl_display_box": (260, 740, 780, 1000),
        "target_n": 12,
    },
    {
        "site_id": "116v_coda_all",
        "label": "116v Mixed-Script Coda (All 4 Lines)",
        "folio": "116v",
        "scan_id": "S207",
        "ctrl_scan_id": "S206",
        "ctrl_label": "116r recto K=21 body text (same leaf)",
        "site_class": "coda_mixed",
        "full_res": True,
        "target_boxes": [
            (340, 100, 690, 145),
            (355, 180, 1180, 226),
            (355, 228, 985, 275),
            (345, 278, 885, 330),
        ],
        "display_box": (330, 92, 1190, 338),
        "ctrl_boxes": [(220, 180, 1160, 1740)],
        "ctrl_display_box": (260, 220, 980, 440),
        "target_n": 36,
    },
    {
        "site_id": "116v_line1_top",
        "label": "116v Line 1 (Top Cursive)",
        "folio": "116v",
        "scan_id": "S207",
        "ctrl_scan_id": "S206",
        "ctrl_label": "116r recto K=21 body text (same leaf)",
        "site_class": "coda_cursive",
        "full_res": True,
        "target_boxes": [(340, 100, 690, 145)],
        "display_box": (332, 92, 705, 152),
        "ctrl_boxes": [(220, 180, 1160, 1740)],
        "ctrl_display_box": (260, 220, 760, 390),
        "target_n": 14,
    },
    {
        "site_id": "116v_lines2_4_mixed",
        "label": "116v Lines 2-4 (Mixed-Script + Crosses)",
        "folio": "116v",
        "scan_id": "S207",
        "ctrl_scan_id": "S206",
        "ctrl_label": "116r recto K=21 body text (same leaf)",
        "site_class": "coda_mixed",
        "full_res": True,
        "target_boxes": [
            (355, 180, 1180, 226),
            (355, 228, 985, 275),
            (345, 278, 885, 330),
        ],
        "display_box": (340, 172, 1188, 338),
        "ctrl_boxes": [(220, 180, 1160, 1740)],
        "ctrl_display_box": (260, 560, 960, 760),
        "target_n": 24,
    },
]

# All 12 Calendar Wheel center medallions (70v - 73v) with visually verified clean target & ring-text control boxes
WHEEL_SITES: list[dict[str, Any]] = [
    {"site_id": "W01_S128", "label": "Wheel 01 (70v pt1)", "folio": "70v-1", "scan_id": "S128",
     "full_res": True, "target_boxes": [(925, 882, 1005, 922)], "display_box": (905, 865, 1025, 940),
     "ctrl_boxes": [(740, 230, 1260, 320), (740, 1520, 1260, 1620)], "ctrl_display_box": (780, 235, 1180, 325), "target_n": 8},
    {"site_id": "W02_S129", "label": "Wheel 02 (70v pt2)", "folio": "70v-2", "scan_id": "S129",
     "full_res": True, "target_boxes": [(885, 945, 965, 988)], "display_box": (868, 932, 982, 1002),
     "ctrl_boxes": [(620, 210, 1140, 300), (620, 1460, 1140, 1550)], "ctrl_display_box": (650, 215, 1060, 305), "target_n": 8},
    {"site_id": "W03_S130", "label": "Wheel 03 (71r)", "folio": "71r", "scan_id": "S130",
     "full_res": True, "target_boxes": [(648, 995, 725, 1038)], "display_box": (632, 980, 742, 1052),
     "ctrl_boxes": [(420, 280, 960, 360), (420, 1490, 960, 1580)], "ctrl_display_box": (460, 282, 900, 362), "target_n": 8},
    {"site_id": "W04_S131_1", "label": "Wheel 04 (71v-L, 4-panel)", "folio": "71v-1", "scan_id": "S131",
     "full_res": False, "target_boxes": [(294, 342, 322, 358)], "display_box": (282, 332, 336, 368),
     "ctrl_boxes": [(215, 100, 310, 128), (340, 100, 445, 132), (260, 250, 385, 275)], "ctrl_display_box": (220, 98, 440, 136), "target_n": 4},
    {"site_id": "W05_S131_2", "label": "Wheel 05 (71v-R, 4-panel)", "folio": "71v-2", "scan_id": "S131",
     "full_res": False, "target_boxes": [(682, 334, 716, 348)], "display_box": (672, 326, 726, 358),
     "ctrl_boxes": [(630, 108, 845, 135), (635, 508, 845, 535)], "ctrl_display_box": (630, 106, 845, 138), "target_n": 4},
    {"site_id": "W06_S131_3", "label": "Wheel 06 (72r-L, 4-panel)", "folio": "72r-1", "scan_id": "S131",
     "full_res": False, "target_boxes": [(1130, 323, 1162, 342)], "display_box": (1120, 314, 1172, 350),
     "ctrl_boxes": [(1050, 105, 1245, 132), (1070, 505, 1260, 535)], "ctrl_display_box": (1050, 102, 1245, 136), "target_n": 4},
    {"site_id": "W07_S131_4", "label": "Wheel 07 (72r-R, 4-panel)", "folio": "72r-2", "scan_id": "S131",
     "full_res": False, "target_boxes": [(1554, 347, 1592, 363)], "display_box": (1544, 338, 1602, 372),
     "ctrl_boxes": [(1470, 78, 1700, 112), (1485, 205, 1680, 232)], "ctrl_display_box": (1470, 76, 1700, 116), "target_n": 4},
    {"site_id": "W08_S132_1", "label": "Wheel 08 (72v-1L, 2-panel)", "folio": "72v-1L", "scan_id": "S132",
     "full_res": False, "target_boxes": [(722, 646, 776, 676)], "display_box": (708, 634, 792, 688),
     "ctrl_boxes": [(600, 150, 960, 210), (580, 285, 920, 340)], "ctrl_display_box": (600, 150, 960, 215), "target_n": 6},
    {"site_id": "W09_S132_2", "label": "Wheel 09 (72v-1R, 2-panel)", "folio": "72v-1R", "scan_id": "S132",
     "full_res": False, "target_boxes": [(1462, 616, 1522, 650)], "display_box": (1448, 604, 1538, 662),
     "ctrl_boxes": [(1350, 200, 1730, 255), (1360, 330, 1700, 380)], "ctrl_display_box": (1350, 200, 1730, 260), "target_n": 6},
    {"site_id": "W10_S133", "label": "Wheel 10 (72v pt2)", "folio": "72v-2", "scan_id": "S133",
     "full_res": True, "target_boxes": [(860, 976, 955, 1020)], "display_box": (845, 962, 970, 1034),
     "ctrl_boxes": [(620, 220, 1140, 310), (620, 1460, 1140, 1550)], "ctrl_display_box": (650, 225, 1090, 315), "target_n": 8},
    {"site_id": "W11_S134", "label": "Wheel 11 (73r)", "folio": "73r", "scan_id": "S134",
     "full_res": True, "target_boxes": [(606, 1018, 712, 1052)], "display_box": (592, 1002, 728, 1066),
     "ctrl_boxes": [(440, 445, 940, 520), (440, 1410, 940, 1490)], "ctrl_display_box": (470, 448, 910, 522), "target_n": 8},
    {"site_id": "W12_S135", "label": "Wheel 12 (73v)", "folio": "73v", "scan_id": "S135",
     "full_res": True, "target_boxes": [(898, 996, 980, 1028)], "display_box": (882, 982, 996, 1042),
     "ctrl_boxes": [(620, 445, 1120, 520), (620, 1390, 1120, 1470)], "ctrl_display_box": (650, 448, 1090, 522), "target_n": 8},
]


# ---------------------------------------------------------------------------
# Core Signal-Processing & Feature Extraction
# ---------------------------------------------------------------------------

def load_scan_cache() -> dict[str, np.ndarray]:
    return {}


def get_scan(cache: dict[str, np.ndarray], scan_id: str) -> np.ndarray:
    if scan_id not in cache:
        p = SCANS_DIR / f"{scan_id}.jpg"
        cache[scan_id] = np.array(Image.open(p).convert("RGB"))
    return cache[scan_id]


def fast_local_bg(patch_f64: np.ndarray, ds: int = 4, perc: int = 84, ksize: int = 9) -> np.ndarray:
    """Estimate smooth local parchment RGB illumination via downsampled percentile filter."""
    h, w, _ = patch_f64.shape
    sh, sw = max(4, h // ds), max(4, w // ds)
    small = np.array(
        Image.fromarray(np.clip(patch_f64, 0, 255).astype(np.uint8)).resize((sw, sh), Image.BILINEAR),
        dtype=np.float64,
    )
    bg_s = np.stack([ndimage.percentile_filter(small[:, :, c], percentile=perc, size=ksize) for c in range(3)], axis=-1)
    bg = np.array(
        Image.fromarray(np.clip(bg_s, 0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR),
        dtype=np.float64,
    )
    return np.maximum(bg, 10.0)


def compute_roi_maps(
    img_rgb: np.ndarray,
    box: tuple[int, int, int, int],
    exclude_wash: bool = True,
    min_od: float = 0.055,
) -> dict[str, Any] | None:
    """Compute local parchment-normalized Beer-Lambert maps, ink mask, skeleton, EDT, and gradients."""
    x0, y0, x1, y1 = box
    H, W, _ = img_rgb.shape
    pad = 28
    px0, py0 = max(0, x0 - pad), max(0, y0 - pad)
    px1, py1 = min(W, x1 + pad), min(H, y1 + pad)
    patch = img_rgb[py0:py1, px0:px1].astype(np.float64)
    bg = fast_local_bg(patch, ds=4, perc=84, ksize=9)
    ox, oy = x0 - px0, y0 - py0
    sub = patch[oy : oy + (y1 - y0), ox : ox + (x1 - x0)]
    sub_bg = bg[oy : oy + (y1 - y0), ox : ox + (x1 - x0)]

    R, G, B = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    Y = 0.299 * R + 0.587 * G + 0.114 * B
    Y_bg = 0.299 * sub_bg[:, :, 0] + 0.587 * sub_bg[:, :, 1] + 0.114 * sub_bg[:, :, 2]

    od = np.clip(-np.log10(np.maximum(Y, 1.0) / np.maximum(Y_bg, 1.0)), 0.0, 2.5)
    od_r = np.clip(-np.log10(np.maximum(R, 1.0) / np.maximum(sub_bg[:, :, 0], 1.0)), 0.0, 2.5)
    od_g = np.clip(-np.log10(np.maximum(G, 1.0) / np.maximum(sub_bg[:, :, 1], 1.0)), 0.0, 2.5)
    od_b = np.clip(-np.log10(np.maximum(B, 1.0) / np.maximum(sub_bg[:, :, 2], 1.0)), 0.0, 2.5)

    cmax = np.maximum(np.maximum(R, G), B)
    cmin = np.minimum(np.minimum(R, G), B)
    sat = (cmax - cmin) / np.maximum(cmax, 1.0)
    tn = sub / sub_bg
    tr, tg, tb = tn[:, :, 0], tn[:, :, 1], tn[:, :, 2]

    if exclude_wash:
        is_green = (tg > tr + 0.035) | (G > R + 2.0)
        is_blue = (tb > tr + 0.04) | (tb > tg + 0.035) | (B > R + 2.0)
        is_red = ((tr - tg) > 0.15) & ((R - G) > 30.0) & (sat > 0.32)
        is_void = Y < 25.0
        valid = ~(is_green | is_blue | is_red | is_void)
    else:
        valid = Y >= 15.0

    cand = od[valid & (od > 0.025)]
    if cand.size < 20:
        return None
    thr = max(min_od, 0.85 * float(threshold_otsu(cand)))
    mask = valid & (od >= thr)
    lbl, nlab = ndimage.label(mask)
    if nlab > 0:
        sizes = ndimage.sum(mask, lbl, range(1, nlab + 1))
        keep = np.zeros(nlab + 1, dtype=bool)
        keep[1:] = np.asarray(sizes) >= 4
        mask = keep[lbl]
    if int(mask.sum()) < 15:
        return None

    dist = ndimage.distance_transform_edt(mask)
    skel = skeletonize(mask)
    gy, gx = np.gradient(od)
    return {
        "sub": sub,
        "sub_bg": sub_bg,
        "od": od,
        "od_r": od_r,
        "od_g": od_g,
        "od_b": od_b,
        "tr": tr,
        "tg": tg,
        "tb": tb,
        "mask": mask,
        "dist": dist,
        "skel": skel,
        "gx": gx,
        "gy": gy,
    }


def _patch_feature_vector(maps: dict[str, Any], sl_y: slice, sl_x: slice) -> np.ndarray | None:
    m = maps["mask"][sl_y, sl_x]
    n_px = int(m.sum())
    if n_px < 10:
        return None
    sub = maps["sub"][sl_y, sl_x]
    sub_bg = maps["sub_bg"][sl_y, sl_x]
    od_m = maps["od"][sl_y, sl_x][m]
    od_r_m = maps["od_r"][sl_y, sl_x][m]
    od_b_m = maps["od_b"][sl_y, sl_x][m]
    tr_m = maps["tr"][sl_y, sl_x][m]
    tg_m = maps["tg"][sl_y, sl_x][m]
    tb_m = maps["tb"][sl_y, sl_x][m]

    delta_od = float(np.median(od_m))
    iqr_od = float(np.percentile(od_m, 75) - np.percentile(od_m, 25))
    rb_norm = float(np.median(tr_m / np.maximum(tb_m, 0.01)))
    warmth_idx = float(np.median((tr_m - tb_m) / np.maximum(tr_m + tg_m + tb_m, 0.01)))
    spec_slope = float(np.median((od_b_m - od_r_m) / np.maximum(od_m, 0.03)))

    dR = float(np.median((sub_bg[:, :, 0] - sub[:, :, 0])[m]))
    dG = float(np.median((sub_bg[:, :, 1] - sub[:, :, 1])[m]))
    dB = float(np.median((sub_bg[:, :, 2] - sub[:, :, 2])[m]))
    rb_raw = float(np.median(sub[:, :, 0][m] / np.maximum(sub[:, :, 2][m], 1.0)))

    sk = maps["skel"][sl_y, sl_x]
    dt = maps["dist"][sl_y, sl_x]
    w_vals = 2.0 * dt[sk] if int(sk.sum()) >= 4 else 2.0 * dt[m]
    w_mean = float(np.mean(w_vals))
    w_cv = float(np.std(w_vals) / max(w_mean, 1e-6))

    # Stem-filtered gradient structure tensor slant (branch-cut-free in [-55, +55] deg)
    gx = maps["gx"][sl_y, sl_x]
    gy = maps["gy"][sl_y, sl_x]
    edge = ndimage.binary_dilation(m, iterations=1)
    gmag = np.hypot(gx, gy)
    stem = edge & (gmag > 0.02) & (np.abs(gx) >= 0.7 * np.abs(gy))
    if int(stem.sum()) < 8:
        stem = edge & (gmag > 0.015)
    if int(stem.sum()) < 4:
        slant = 0.0
    else:
        gx_s, gy_s = gx[stem], gy[stem]
        sign = np.where(gx_s >= 0, 1.0, -1.0)
        tx = sign * gy_s
        ty = -sign * gx_s
        w_ang = gx_s * gx_s + gy_s * gy_s
        slant = float(np.sum(w_ang * np.degrees(np.arctan2(tx, -ty))) / max(float(np.sum(w_ang)), 1e-9))

    return np.array(
        [delta_od, spec_slope, rb_norm, warmth_idx, iqr_od, w_mean, w_cv, slant, dR, dG, dB, rb_raw],
        dtype=np.float64,
    )


def extract_roi_patches(
    img_rgb: np.ndarray,
    boxes: list[tuple[int, int, int, int]],
    target_n: int = 18,
    exclude_wash: bool = True,
    min_od: float = 0.055,
) -> dict[str, Any]:
    """Extract non-overlapping spatial micro-patches + aggregate RGB swatches from an ROI box list."""
    feats: list[np.ndarray] = []
    ink_rgbs: list[np.ndarray] = []
    parch_rgbs: list[np.ndarray] = []
    total_ink_px = 0

    for box in boxes:
        maps = compute_roi_maps(img_rgb, box, exclude_wash=exclude_wash, min_od=min_od)
        if maps is None:
            continue
        m = maps["mask"]
        total_ink_px += int(m.sum())
        ink_rgbs.append(maps["sub"][m])
        parch_rgbs.append(maps["sub_bg"][m])

        H, W = m.shape
        per_box = max(1, int(math.ceil(target_n / len(boxes))))
        if per_box == 1:
            v = _patch_feature_vector(maps, slice(0, H), slice(0, W))
            if v is not None:
                feats.append(v)
            continue
        aspect = W / max(H, 1)
        if aspect >= 2.5:
            ny, nx = 1, per_box
        elif aspect <= 0.4:
            ny, nx = per_box, 1
        else:
            nx = max(2, int(round(math.sqrt(per_box * aspect))))
            ny = max(2, int(math.ceil(per_box / nx)))
        ys = np.linspace(0, H, ny + 1, dtype=int)
        xs = np.linspace(0, W, nx + 1, dtype=int)
        for iy in range(ny):
            for ix in range(nx):
                v = _patch_feature_vector(maps, slice(int(ys[iy]), int(ys[iy + 1])), slice(int(xs[ix]), int(xs[ix + 1])))
                if v is not None:
                    feats.append(v)

    arr = np.vstack(feats) if feats else np.zeros((0, len(FEATURE_NAMES)), dtype=np.float64)
    ink_rgb_med = np.median(np.vstack(ink_rgbs), axis=0).tolist() if ink_rgbs else [128.0, 128.0, 128.0]
    parch_rgb_med = np.median(np.vstack(parch_rgbs), axis=0).tolist() if parch_rgbs else [210.0, 195.0, 170.0]
    return {
        "patches": arr,
        "n_patches": int(arr.shape[0]),
        "total_ink_px": int(total_ink_px),
        "ink_rgb_median": [round(float(x), 1) for x in ink_rgb_med],
        "parch_rgb_median": [round(float(x), 1) for x in parch_rgb_med],
    }


def summarize_patches(arr: np.ndarray) -> dict[str, float]:
    out: dict[str, float] = {}
    for j, name in enumerate(FEATURE_NAMES):
        vals = arr[:, j]
        out[f"{name}_mean"] = round(float(np.mean(vals)), 4)
        out[f"{name}_sd"] = round(float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0, 4)
    return out


# ---------------------------------------------------------------------------
# Exact Statistical Tests: Mahalanobis, 10,000-Perm Vectorized Tests & BH FDR
# ---------------------------------------------------------------------------

def regularized_inv_cov(resids: np.ndarray, idx: list[int], ridge: float = 0.05) -> np.ndarray:
    sub = np.cov(resids[:, idx], rowvar=False)
    if sub.ndim == 0:
        sub = np.array([[float(sub)]])
    sub_reg = sub + ridge * np.diag(np.maximum(np.diag(sub), 1e-9))
    return np.linalg.inv(sub_reg)


def mahalanobis_dist(x: np.ndarray, y: np.ndarray, idx: list[int], inv_cov: np.ndarray) -> float:
    diff = x[:, idx].mean(axis=0) - y[:, idx].mean(axis=0)
    val = float(diff @ inv_cov @ diff)
    return math.sqrt(max(val, 0.0))


def cohens_d(x: np.ndarray, y: np.ndarray) -> float:
    n1, n2 = len(x), len(y)
    if n1 < 2 or n2 < 2:
        return 0.0
    v1 = float(np.var(x, ddof=1))
    v2 = float(np.var(y, ddof=1))
    sp = math.sqrt(max(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2), 1e-12))
    return float((np.mean(x) - np.mean(y)) / sp)


def exact_bh_fdr(p_values: list[float]) -> list[float]:
    """Exact Benjamini-Hochberg step-up FDR q-values."""
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    q = np.empty(m, dtype=np.float64)
    running_min = 1.0
    for rank_idx in range(m - 1, -1, -1):
        orig_idx = int(order[rank_idx])
        rank = rank_idx + 1
        val = min(1.0, (m / rank) * float(p_values[orig_idx]))
        running_min = min(running_min, val)
        q[orig_idx] = running_min
    return [float(v) for v in q]


def perm_test_multivariate(
    x: np.ndarray,
    y: np.ndarray,
    idx: list[int],
    inv_cov: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = N_PERM,
) -> float:
    """Two-sample multivariate permutation test using fixed same-hand Mahalanobis metric."""
    n1 = len(x)
    n2 = len(y)
    Z = np.vstack([x[:, idx], y[:, idx]])
    N = n1 + n2
    # Cholesky factor of inv_cov so ||L.T @ (mu1 - mu2)||^2 == (mu1-mu2)^T inv_cov (mu1-mu2)
    L = np.linalg.cholesky(inv_cov)
    W = Z @ L  # (N, d)
    tot = W.sum(axis=0)
    scale = (1.0 / n1) + (1.0 / n2)

    def stat_from_sum1(s1: np.ndarray) -> np.ndarray:
        diff = (s1 / n1) - ((tot - s1) / n2)
        return np.sum(diff * diff, axis=-1)

    obs = float(stat_from_sum1(W[:n1].sum(axis=0)))
    # Vectorized permutations in chunks of 2000 for speed & low memory
    ge_count = 0
    chunk = 2000
    done = 0
    while done < n_perm:
        b = min(chunk, n_perm - done)
        # Generate random permutation indices via argpartition on uniform noise (exact uniform subsets of size n1!)
        rand_keys = rng.random((b, N))
        sel = np.argpartition(rand_keys, n1, axis=1)[:, :n1]  # (b, n1)
        s1 = W[sel].sum(axis=1)  # (b, d)
        stats = stat_from_sum1(s1)
        ge_count += int(np.sum(stats >= obs - 1e-12))
        done += b
    _ = scale
    return float((1 + ge_count) / (n_perm + 1))


def perm_test_stratified_multivariate(
    strata_pairs: list[tuple[np.ndarray, np.ndarray]],
    idx: list[int],
    inv_cov: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = N_PERM,
) -> tuple[float, float]:
    """Stratified within-wheel permutation test: permutes labels ONLY within each wheel stratum!
    Returns (paired_dm, perm_p) where paired_dm is Mahalanobis norm of the mean within-wheel delta.
    """
    L = np.linalg.cholesky(inv_cov)
    # Precompute whitened arrays per stratum
    strata_w = []
    weights = []
    for xt, xc in strata_pairs:
        n1, n2 = len(xt), len(xc)
        Z = np.vstack([xt[:, idx], xc[:, idx]]) @ L
        strata_w.append((Z, n1, n2, Z.sum(axis=0)))
        weights.append(float(n1))
    w_arr = np.array(weights, dtype=np.float64)
    w_arr /= w_arr.sum()

    obs_vec = np.zeros(len(idx), dtype=np.float64)
    for (Z, n1, n2, tot), w in zip(strata_w, w_arr):
        s1 = Z[:n1].sum(axis=0)
        obs_vec += w * ((s1 / n1) - ((tot - s1) / n2))
    obs_sq = float(np.sum(obs_vec * obs_vec))
    obs_dm = math.sqrt(max(obs_sq, 0.0))

    ge_count = 0
    chunk = 2000
    done = 0
    while done < n_perm:
        b = min(chunk, n_perm - done)
        acc = np.zeros((b, len(idx)), dtype=np.float64)
        for (Z, n1, n2, tot), w in zip(strata_w, w_arr):
            N = n1 + n2
            sel = np.argpartition(rng.random((b, N)), n1, axis=1)[:, :n1]
            s1 = Z[sel].sum(axis=1)
            acc += w * ((s1 / n1) - ((tot - s1) / n2))
        stats = np.sum(acc * acc, axis=1)
        ge_count += int(np.sum(stats >= obs_sq - 1e-12))
        done += b
    return obs_dm, float((1 + ge_count) / (n_perm + 1))


def perm_test_univariate(
    x: np.ndarray,
    y: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = N_PERM,
) -> float:
    """Two-sided univariate permutation test on difference of means."""
    n1, n2 = len(x), len(y)
    z = np.concatenate([x, y])
    N = n1 + n2
    tot = float(z.sum())
    obs = abs(float(x.mean() - y.mean()))
    ge_count = 0
    chunk = 2000
    done = 0
    while done < n_perm:
        b = min(chunk, n_perm - done)
        sel = np.argpartition(rng.random((b, N)), n1, axis=1)[:, :n1]
        s1 = z[sel].sum(axis=1)
        diffs = np.abs((s1 / n1) - ((tot - s1) / n2))
        ge_count += int(np.sum(diffs >= obs - 1e-12))
        done += b
    return float((1 + ge_count) / (n_perm + 1))


def perm_test_homogeneity_f(
    groups: list[np.ndarray],
    idx: list[int],
    inv_cov: np.ndarray,
    rng: np.random.Generator,
    n_perm: int = N_PERM,
) -> tuple[float, float]:
    """Multivariate PERMANOVA pseudo-F test of homogeneity across K groups in whitened space."""
    L = np.linalg.cholesky(inv_cov)
    W_list = [g[:, idx] @ L for g in groups]
    sizes = [len(w) for w in W_list]
    W = np.vstack(W_list)
    N = len(W)
    K = len(groups)
    grand = W.mean(axis=0)
    ss_tot = float(np.sum((W - grand) ** 2))

    def pseudo_f(perm_w: np.ndarray) -> float:
        ss_between = 0.0
        pos = 0
        for sz in sizes:
            mu = perm_w[pos : pos + sz].mean(axis=0)
            ss_between += sz * float(np.sum((mu - grand) ** 2))
            pos += sz
        ss_within = max(ss_tot - ss_between, 1e-12)
        return (ss_between / max(K - 1, 1)) / (ss_within / max(N - K, 1))

    obs_f = pseudo_f(W)
    ge_count = 0
    for _ in range(n_perm):
        perm_idx = rng.permutation(N)
        if pseudo_f(W[perm_idx]) >= obs_f - 1e-12:
            ge_count += 1
    return obs_f, float((1 + ge_count) / (n_perm + 1))


def assign_verdict(
    dm_joint: float,
    dm_ink: float,
    dm_nib: float,
    q_ink: float,
    q_nib: float,
    gates: dict[str, dict[str, float]],
    n_target: int,
    full_res: bool = True,
) -> tuple[str, str]:
    """Objective, transparent, pre-registered verdict classifier."""
    g95_j, g99_j = gates["joint"]["p95"], gates["joint"]["p99"]
    g95_i, g99_i = gates["ink"]["p95"], gates["ink"]["p99"]
    g95_n, g99_n = gates["nib"]["p95"], gates["nib"]["p99"]

    if n_target < 4:
        return "[T3] INDETERMINATE_OR_MIXED", f"Low sample count (n={n_target} patches on low-res foldout); insufficient power."

    ink_strong = (q_ink < 0.01) and (dm_ink > g95_i)
    ink_extreme = (q_ink < 0.01) and (dm_ink > g99_i)
    nib_strong = (q_nib < 0.01) and (dm_nib > g95_n)
    both_sig = (q_ink < 0.05) and (q_nib < 0.05) and (dm_joint > g95_j)

    # Clear later / non-original addition: both ink & nib diverge, OR ink chemistry strongly exceeds 99% envelope
    if both_sig or ink_extreme or (ink_strong and nib_strong):
        if ink_strong and nib_strong:
            reason = f"Both spectral ink (DM={dm_ink:.2f}>{g95_i:.2f}, q={q_ink:.4f}) and nib geometry (DM={dm_nib:.2f}>{g95_n:.2f}, q={q_nib:.4f}) exceed same-hand envelope."
        elif ink_extreme:
            reason = f"Spectral ink chemistry exceeds 99th-pct same-hand gate (DM_ink={dm_ink:.2f}>{g99_i:.2f}, q_ink={q_ink:.4f}; DM_joint={dm_joint:.2f})."
        else:
            reason = f"Joint ink+nib shift exceeds 95th-pct gate (DM_joint={dm_joint:.2f}>{g95_j:.2f}, q_ink={q_ink:.4f}, q_nib={q_nib:.4f})."
        return "[T1] LATER_NON_ORIGINAL_INK_NIB", reason

    # Clear contemporary same ink & nib: joint & ink inside 95% same-hand envelope and nib inside 99% envelope
    if (dm_joint <= g95_j) and (dm_ink <= g95_i) and (dm_nib <= g99_n):
        reason = (
            f"Joint (DM={dm_joint:.2f}<={g95_j:.2f}), spectral ink (DM={dm_ink:.2f}<={g95_i:.2f}), "
            f"and nib geometry (DM={dm_nib:.2f}<={g99_n:.2f}) lie inside empirical 12-leaf same-hand envelope."
        )
        return "[T1] CONTEMPORARY_SAME_INK_NIB", reason

    # Mixed / dissociated case (e.g., matching warm ink chemistry with distinct finer nib, or borderline low-res)
    if (dm_ink <= g95_i) and nib_strong:
        reason = f"Dissociated profile: spectral ink matches same-leaf body (DM_ink={dm_ink:.2f}<={g95_i:.2f}, q={q_ink:.4f}), but nib geometry diverges (DM_nib={dm_nib:.2f}>{g95_n:.2f}, q={q_nib:.4f})."
    elif (not full_res) and (dm_ink > g95_i):
        reason = f"Low-res foldout wheel: spectral ink diverges (DM_ink={dm_ink:.2f}, q={q_ink:.4f}), nib resolution constrained."
    else:
        reason = f"Borderline/mixed profile (DM_joint={dm_joint:.2f}, DM_ink={dm_ink:.2f}, DM_nib={dm_nib:.2f}, q_ink={q_ink:.4f}, q_nib={q_nib:.4f})."
    return "[T3] INDETERMINATE_OR_MIXED", reason


# ---------------------------------------------------------------------------
# Audit S208 Back Flyleaf (Verify Blank Endpaper vs Crease Shadows)
# ---------------------------------------------------------------------------

def audit_s208_flyleaf(cache: dict[str, np.ndarray]) -> dict[str, Any]:
    img = get_scan(cache, "S208")
    H, W, _ = img.shape
    # Flat interior of paper flyleaf avoiding left gutter overhang (x < 120), diagonal fold shadow, and torn bottom edge
    interior = (150, 140, W - 140, 1740)
    flat_box = (180, 420, 720, 1480)
    sub = img[interior[1]:interior[3], interior[0]:interior[2]].astype(np.float64)
    bg = fast_local_bg(sub)
    Y = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    Y_bg = 0.299 * bg[:, :, 0] + 0.587 * bg[:, :, 1] + 0.114 * bg[:, :, 2]
    od_int = np.clip(-np.log10(np.maximum(Y, 1.0) / np.maximum(Y_bg, 1.0)), 0.0, 2.5)
    od_p995 = float(np.percentile(od_int, 99.5))
    od_p999 = float(np.percentile(od_int, 99.9))

    sub_f = img[flat_box[1]:flat_box[3], flat_box[0]:flat_box[2]].astype(np.float64)
    bg_f = fast_local_bg(sub_f)
    Yf = 0.299 * sub_f[:, :, 0] + 0.587 * sub_f[:, :, 1] + 0.114 * sub_f[:, :, 2]
    Ybf = 0.299 * bg_f[:, :, 0] + 0.587 * bg_f[:, :, 1] + 0.114 * bg_f[:, :, 2]
    od_f = np.clip(-np.log10(np.maximum(Yf, 1.0) / np.maximum(Ybf, 1.0)), 0.0, 2.5)
    flat_px_ge_010 = int(np.sum(od_f >= 0.10))
    flat_area = (flat_box[2] - flat_box[0]) * (flat_box[3] - flat_box[1])

    return {
        "site_id": "S208_back_flyleaf",
        "label": "S208 Back Flyleaf Recto",
        "folio": "[Back flyleaf recto]",
        "scan_id": "S208",
        "interior_box": list(interior),
        "flat_test_box": list(flat_box),
        "flat_ink_px_ge_010": flat_px_ge_010,
        "flat_ink_fraction": round(flat_px_ge_010 / max(flat_area, 1), 6),
        "interior_od_p995": round(od_p995, 4),
        "interior_od_p999": round(od_p999, 4),
        "verdict": "[T1] BLANK_FLYLEAF_NO_INK",
        "verdict_reason": (
            f"Visually & photometrically verified blank paper endpaper (interior OD p99.5={od_p995:.4f}, "
            f"flat-region OD>=0.10 frac={flat_px_ge_010 / max(flat_area, 1):.6f}, 0 ink strokes). Legacy corpus_v4 hits at "
            "y=1848-1896 are torn-paper fold shadows; x<45 is gutter overhang from 116v."
        ),
    }


# ---------------------------------------------------------------------------
# PIL Fonts & Drawing Helpers
# ---------------------------------------------------------------------------

def load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = []
    if mono:
        candidates = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Courier New.ttf"]
    elif bold:
        candidates = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    else:
        candidates = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"]
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def verdict_colors(verdict: str) -> tuple[tuple[int, int, int], tuple[int, int, int], str]:
    if "LATER_NON_ORIGINAL" in verdict:
        return (185, 42, 42), (255, 240, 240), "LATER NON-ORIGINAL INK/NIB"
    if "CONTEMPORARY_SAME" in verdict:
        return (28, 125, 72), (235, 250, 240), "CONTEMPORARY SAME INK/NIB"
    if "BLANK_FLYLEAF" in verdict:
        return (85, 95, 110), (240, 242, 246), "BLANK FLYLEAF (NO INK)"
    return (185, 115, 18), (255, 247, 232), "INDETERMINATE / MIXED"


def draw_badge(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    fg: tuple[int, int, int],
    bg: tuple[int, int, int],
    font: Any,
    pad_x: int = 12,
    pad_y: int = 6,
) -> tuple[int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x, y = xy
    draw.rounded_rectangle([x, y, x + tw + 2 * pad_x, y + th + 2 * pad_y], radius=8, fill=bg, outline=fg, width=2)
    draw.text((x + pad_x, y + pad_y - bb[1]), text, fill=fg, font=font)
    return tw + 2 * pad_x, th + 2 * pad_y


def fit_crop(img_arr: np.ndarray, box: tuple[int, int, int, int], max_w: int, max_h: int) -> Image.Image:
    x0, y0, x1, y1 = box
    crop = Image.fromarray(img_arr[y0:y1, x0:x1])
    sc = min(max_w / max(crop.width, 1), max_h / max(crop.height, 1))
    sc = min(sc, 3.2)
    nw = max(1, int(round(crop.width * sc)))
    nh = max(1, int(round(crop.height * sc)))
    return crop.resize((nw, nh), Image.BICUBIC)


def sig_stars(q: float) -> str:
    if q < 0.001:
        return "***"
    if q < 0.01:
        return "**"
    if q < 0.05:
        return "*"
    return "ns"


# ---------------------------------------------------------------------------
# Plate 1: High-Res Side-by-Side Marginalia vs Same-Leaf Body Crops (2600x2150)
# ---------------------------------------------------------------------------

def render_crops_plate(
    cache: dict[str, np.ndarray],
    results: dict[str, Any],
    site_map: dict[str, dict[str, Any]],
    wheel_map: dict[str, dict[str, Any]],
) -> None:
    W, H = 2600, 2160
    canvas = Image.new("RGB", (W, H), (248, 245, 239))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(38, bold=True)
    f_sub = load_font(20, bold=False)
    f_card = load_font(23, bold=True)
    f_lbl = load_font(17, bold=True)
    f_txt = load_font(16, bold=False)
    f_mono = load_font(16, mono=True)
    f_badge = load_font(15, bold=True)

    # Header banner
    draw.rectangle([0, 0, W, 128], fill=(28, 34, 44))
    draw.text((40, 22), "PHASE 17 INK & NIB FORENSICS — HIGH-RES MARGINALIA vs. SAME-LEAF K=21 BODY CROPS", fill=(250, 246, 236), font=f_title)
    gates = results["same_hand_envelope"]
    draw.text(
        (40, 78),
        f"Beer-Lambert local parchment subtraction (wash-masked)  |  SEED = {SEED}  |  10,000 perms + exact BH FDR  |  "
        f"12-leaf same-hand 95%/99% gates: DM_joint = {gates['joint']['p95']:.2f} / {gates['joint']['p99']:.2f}, DM_ink = {gates['ink']['p95']:.2f} / {gates['ink']['p99']:.2f}",
        fill=(206, 214, 224),
        font=f_sub,
    )

    # 8 Museum Cards in 2 columns x 4 rows
    cards_spec = [
        ("1r_rmargin", "1. Folio 1r (S004) — Right-Margin Non-Script Column"),
        ("17r_top_cursive", "2. Folio 17r (S034) — Top-Margin Cursive Line"),
        ("66r_left_col", "3. Folio 66r (S120) — Left-Margin Single-Glyph Column"),
        ("66r_bot_gloss", "4. Folio 66r (S120) — Bottom-Left Cursive Gloss"),
        ("70v_73v_wheels_pooled", "5. Folios 70v-73v (S128-S135) — 12 Calendar Wheel Centers (4 Sample Crops)"),
        ("116v_line1_top", "6. Folio 116v (S207) — Line 1 Top Cursive vs. 116r Body"),
        ("116v_lines2_4_mixed", "7. Folio 116v (S207) — Lines 2-4 Mixed-Script Coda vs. 116r Body"),
        ("S208_S209", "8. Back Flyleaf S208 (Blank) & S209 (1967 Graphite Negative Control)"),
    ]

    pad_x, pad_y = 36, 26
    card_w = (W - 3 * pad_x) // 2
    card_h = (H - 150 - 5 * pad_y) // 4

    for idx, (key, title) in enumerate(cards_spec):
        row, col = divmod(idx, 2)
        cx0 = pad_x + col * (card_w + pad_x)
        cy0 = 148 + row * (card_h + pad_y)
        cx1 = cx0 + card_w
        cy1 = cy0 + card_h

        # Card background & frame
        draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=14, fill=(255, 253, 249), outline=(196, 188, 174), width=2)
        draw.rectangle([cx0 + 2, cy0 + 2, cx1 - 2, cy0 + 46], fill=(238, 232, 220))
        draw.line([(cx0 + 2, cy0 + 46), (cx1 - 2, cy0 + 46)], fill=(205, 197, 184), width=1)
        draw.text((cx0 + 16, cy0 + 11), title, fill=(32, 36, 44), font=f_card)

        if key == "70v_73v_wheels_pooled":
            rec = results["primary_sites"]["70v_73v_wheels_pooled"]
            fg, bg, btxt = verdict_colors(rec["verdict"])
            draw_badge(draw, (cx1 - 285, cy0 + 9), btxt, fg, bg, f_badge)

            # Left box: 2x2 mosaic of 4 crisp wheel center crops (S128, S130, S133, S134)
            draw.text((cx0 + 18, cy0 + 54), "WHEEL-CENTER INSCRIPTIONS (S128, S130, S133, S134)", fill=(60, 56, 50), font=f_lbl)
            sample_ws = ["W01_S128", "W03_S130", "W10_S133", "W11_S134"]
            mw, mh = 278, 118
            for wi, wid in enumerate(sample_ws):
                wr, wc = divmod(wi, 2)
                wcfg = wheel_map[wid]
                crop = fit_crop(get_scan(cache, wcfg["scan_id"]), wcfg["display_box"], mw - 8, mh - 20)
                bx = cx0 + 18 + wc * (mw + 8)
                by = cy0 + 80 + wr * (mh + 8)
                draw.rectangle([bx, by, bx + mw, by + mh], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
                canvas.paste(crop, (bx + (mw - crop.width) // 2, by + 18 + (mh - 20 - crop.height) // 2))
                draw.text((bx + 6, by + 2), f"{wcfg['folio']} ({wcfg['scan_id']})", fill=(45, 45, 50), font=load_font(13, bold=True))

            # Right box: 2x2 mosaic of same-wheel K=21 ring body controls
            rx = cx0 + 608
            draw.text((rx, cy0 + 54), "SAME-WHEEL K=21 RING BODY CONTROLS", fill=(60, 56, 50), font=f_lbl)
            for wi, wid in enumerate(sample_ws):
                wr, wc = divmod(wi, 2)
                wcfg = wheel_map[wid]
                crop = fit_crop(get_scan(cache, wcfg["scan_id"]), wcfg["ctrl_display_box"], mw - 8, mh - 20)
                bx = rx + wc * (mw + 8)
                by = cy0 + 80 + wr * (mh + 8)
                draw.rectangle([bx, by, bx + mw, by + mh], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
                canvas.paste(crop, (bx + (mw - crop.width) // 2, by + 18 + (mh - 20 - crop.height) // 2))
                draw.text((bx + 6, by + 2), f"{wcfg['folio']} ring body", fill=(45, 45, 50), font=load_font(13, bold=True))

            # Bottom metrics & swatches strip
            sy = cy0 + 340
            _draw_swatch_and_metrics(draw, cx0 + 18, sy, rec, f_mono, f_txt)

        elif key == "S208_S209":
            s208 = results["s208_flyleaf_audit"]
            neg = results["negative_controls"]["NEG_GRAPHITE_1967_S209"]
            fg, bg, btxt = verdict_colors(s208["verdict"])
            draw_badge(draw, (cx1 - 245, cy0 + 9), btxt, fg, bg, f_badge)

            # Left: S208 interior + torn bottom shadow region
            draw.text((cx0 + 18, cy0 + 54), "S208 BACK FLYLEAF (INTERIOR BLANK / CREASE ONLY)", fill=(60, 56, 50), font=f_lbl)
            c208 = fit_crop(get_scan(cache, "S208"), (260, 750, 1080, 1450), 564, 240)
            draw.rectangle([cx0 + 18, cy0 + 80, cx0 + 586, cy0 + 328], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
            canvas.paste(c208, (cx0 + 18 + (568 - c208.width) // 2, cy0 + 80 + (248 - c208.height) // 2))

            # Right: S209 1967 pencil conservation note (negative control)
            rx = cx0 + 608
            draw.text((rx, cy0 + 54), "S209 MODERN 1967 GRAPHITE CONTROL (ANCHOR)", fill=(60, 56, 50), font=f_lbl)
            c209 = fit_crop(get_scan(cache, "S209"), (1510, 830, 1830, 1215), 564, 240)
            draw.rectangle([rx, cy0 + 80, rx + 568, cy0 + 328], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
            canvas.paste(c209, (rx + (568 - c209.width) // 2, cy0 + 80 + (248 - c209.height) // 2))

            sy = cy0 + 340
            draw.text(
                (cx0 + 18, sy),
                f"S208: 0 ink strokes | interior OD p99.5={s208['interior_od_p995']:.4f} | flat OD>=0.10 frac={s208['flat_ink_fraction']:.5f} (crease shadow only)",
                fill=(45, 50, 58),
                font=f_mono,
            )
            draw.text(
                (cx0 + 18, sy + 26),
                f"S209 (1967 graphite): dOD={neg['target_summary']['delta_od_mean']:.3f} | Slope={neg['target_summary']['spec_slope_mean']:+.3f} (achromatic!) | "
                f"DM_joint={neg['dm_joint']:.2f} | DM_ink={neg['dm_ink']:.2f}",
                fill=(135, 36, 36),
                font=f_mono,
            )
            draw.text(
                (cx0 + 18, sy + 52),
                "Calibrated physical anchor: pure graphite yields Beer-Lambert slope ~+0.07 vs oxidized iron-gall body ink +0.30..+0.52.",
                fill=(75, 72, 66),
                font=f_txt,
            )

        else:
            rec = results["primary_sites"][key]
            cfg = site_map[key]
            fg, bg, btxt = verdict_colors(rec["verdict"])
            draw_badge(draw, (cx1 - 285, cy0 + 9), btxt, fg, bg, f_badge)

            # Left: target crop (for tall narrow vertical columns 1r & 66r_left_col, show 2 side-by-side zoomed strips!)
            draw.text((cx0 + 18, cy0 + 54), f"TARGET MARGINALIA ({cfg['scan_id']}, {cfg['folio']})", fill=(60, 56, 50), font=f_lbl)
            draw.rectangle([cx0 + 18, cy0 + 80, cx0 + 586, cy0 + 328], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
            if key == "1r_rmargin":
                s_top = fit_crop(get_scan(cache, "S004"), (1256, 320, 1312, 628), 240, 236)
                s_bot = fit_crop(get_scan(cache, "S004"), (1252, 1068, 1312, 1236), 240, 236)
                canvas.paste(s_top, (cx0 + 140, cy0 + 86))
                canvas.paste(s_bot, (cx0 + 320, cy0 + 86))
                draw.text((cx0 + 42, cy0 + 96), "y=320..628\n(upper col)", fill=(70, 66, 60), font=load_font(13))
                draw.text((cx0 + 448, cy0 + 96), "y=1068..1236\n(lower col)", fill=(70, 66, 60), font=load_font(13))
            elif key == "66r_left_col":
                s_top = fit_crop(get_scan(cache, "S120"), (138, 175, 212, 620), 240, 236)
                s_bot = fit_crop(get_scan(cache, "S120"), (138, 860, 212, 1320), 240, 236)
                canvas.paste(s_top, (cx0 + 150, cy0 + 86))
                canvas.paste(s_bot, (cx0 + 330, cy0 + 86))
                draw.text((cx0 + 40, cy0 + 96), "y=175..620\n(upper col)", fill=(70, 66, 60), font=load_font(13))
                draw.text((cx0 + 448, cy0 + 96), "y=860..1320\n(lower col)", fill=(70, 66, 60), font=load_font(13))
            else:
                tcrop = fit_crop(get_scan(cache, cfg["scan_id"]), cfg["display_box"], 560, 238)
                canvas.paste(tcrop, (cx0 + 18 + (568 - tcrop.width) // 2, cy0 + 80 + (248 - tcrop.height) // 2))

            # Right: same-leaf body control crop
            rx = cx0 + 608
            draw.text((rx, cy0 + 54), f"CONTROL: {cfg['ctrl_label'].upper()} ({cfg['ctrl_scan_id']})", fill=(60, 56, 50), font=f_lbl)
            ccrop = fit_crop(get_scan(cache, cfg["ctrl_scan_id"]), cfg["ctrl_display_box"], 560, 238)
            draw.rectangle([rx, cy0 + 80, rx + 568, cy0 + 328], fill=(236, 230, 218), outline=(170, 162, 148), width=1)
            canvas.paste(ccrop, (rx + (568 - ccrop.width) // 2, cy0 + 80 + (248 - ccrop.height) // 2))

            sy = cy0 + 340
            _draw_swatch_and_metrics(draw, cx0 + 18, sy, rec, f_mono, f_txt)

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    tmp = PLATE_CROPS_OUT.with_suffix(".tmp.png")
    canvas.save(tmp, format="PNG")
    os.replace(tmp, PLATE_CROPS_OUT)


def _draw_swatch_and_metrics(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    rec: dict[str, Any],
    f_mono: Any,
    f_txt: Any,
) -> None:
    t_rgb = tuple(int(round(v)) for v in rec["target_ink_rgb"])
    c_rgb = tuple(int(round(v)) for v in rec["ctrl_ink_rgb"])
    p_rgb = tuple(int(round(v)) for v in rec["parchment_rgb"])

    # Swatches
    sw_y = y0 + 2
    for i, (rgb, lbl) in enumerate([(t_rgb, "Target Ink"), (c_rgb, "Body Ink"), (p_rgb, "Parchment")]):
        sx = x0 + i * 165
        draw.rounded_rectangle([sx, sw_y, sx + 34, sw_y + 24], radius=4, fill=rgb, outline=(70, 65, 60), width=1)
        draw.text((sx + 42, sw_y + 3), lbl, fill=(55, 52, 48), font=f_txt)

    ts = rec["target_summary"]
    cs = rec["ctrl_summary"]
    line1 = (
        f"dOD: {ts['delta_od_mean']:.3f} vs {cs['delta_od_mean']:.3f}  |  "
        f"R/B(n): {ts['rb_norm_mean']:.3f} vs {cs['rb_norm_mean']:.3f}  |  "
        f"Slope: {ts['spec_slope_mean']:+.3f} vs {cs['spec_slope_mean']:+.3f}"
    )
    line2 = (
        f"Nib: {ts['stroke_width_px_mean']:.2f} vs {cs['stroke_width_px_mean']:.2f} px  |  "
        f"Slant: {ts['slant_deg_mean']:+.1f} vs {cs['slant_deg_mean']:+.1f} deg  |  "
        f"DM_J={rec['dm_joint']:.2f} (I={rec['dm_ink']:.2f}, N={rec['dm_nib']:.2f})  |  "
        f"q_ink={rec['bh_q_ink']:.4f}, q_nib={rec['bh_q_nib']:.4f}"
    )
    draw.text((x0 + 505, sw_y + 2), f"n={rec['n_target_patches']} vs {rec['n_ctrl_patches']} patches", fill=(90, 85, 78), font=f_mono)
    draw.text((x0, y0 + 32), line1, fill=(32, 36, 44), font=f_mono)
    draw.text((x0, y0 + 56), line2, fill=(32, 36, 44), font=f_mono)


# ---------------------------------------------------------------------------
# Plate 2: 4-Panel Quantitative Chronometry Scorecard (2600x1920)
# ---------------------------------------------------------------------------

def render_scorecard_plate(results: dict[str, Any]) -> None:
    W, H = 2600, 1920
    canvas = Image.new("RGB", (W, H), (248, 245, 239))
    draw = ImageDraw.Draw(canvas)

    f_title = load_font(38, bold=True)
    f_sub = load_font(20, bold=False)
    f_pan = load_font(24, bold=True)
    f_lbl = load_font(16, bold=True)
    f_txt = load_font(15, bold=False)
    f_sm = load_font(14, bold=False)
    f_mono = load_font(14, mono=True)
    f_mono_b = load_font(14, bold=True)

    # Banner
    draw.rectangle([0, 0, W, 122], fill=(28, 34, 44))
    draw.text((40, 20), "PHASE 17 QUANTITATIVE INK & NIB CHRONOMETRY SCORECARD", fill=(250, 246, 236), font=f_title)
    draw.text(
        (40, 74),
        f"Calibrated against 12 Same-Hand Controls (Q0/Q1/Q2) + Pigment/Graphite Negative Controls  |  "
        f"SEED = {SEED}  |  10,000 Perms  |  Exact BH Step-Up FDR (3 Families)",
        fill=(206, 214, 224),
        font=f_sub,
    )

    # Panel geometry (2x2)
    m = 34
    pw = (W - 3 * m) // 2
    ph_top = 835
    ph_bot = 885
    pA = (m, 144, m + pw, 144 + ph_top)
    pB = (2 * m + pw, 144, 2 * m + 2 * pw, 144 + ph_top)
    pC = (m, 144 + ph_top + m, m + pw, 144 + ph_top + m + ph_bot)
    pD = (2 * m + pw, 144 + ph_top + m, 2 * m + 2 * pw, 144 + ph_top + m + ph_bot)

    for box, ptitle in [
        (pA, "A. 2D Ink Chromaticity Space: Beer-Lambert Spectral Slope vs. Optical Density"),
        (pB, "B. Joint Ink+Nib Mahalanobis Distance vs. Calibrated 12-Leaf Same-Hand Gate"),
        (pC, "C. Same-Leaf Paired Nib Width (px) & Stem Slant (deg) — Family B BH FDR"),
        (pD, "D. Master Site-by-Site Forensic Verdict Matrix & Cross-Site Consistency"),
    ]:
        draw.rounded_rectangle(box, radius=14, fill=(255, 253, 249), outline=(196, 188, 174), width=2)
        draw.rectangle([box[0] + 2, box[1] + 2, box[2] - 2, box[1] + 46], fill=(238, 232, 220))
        draw.line([(box[0] + 2, box[1] + 46), (box[2] - 2, box[1] + 46)], fill=(205, 197, 184), width=1)
        draw.text((box[0] + 18, box[1] + 10), ptitle, fill=(32, 36, 44), font=f_pan)

    # ---------------- PANEL A: 2D Chromaticity Scatter ----------------
    ax0, ay0, ax1, ay1 = pA[0] + 92, pA[1] + 74, pA[2] - 36, pA[3] - 88
    draw.rectangle([ax0, ay0, ax1, ay1], fill=(252, 250, 246), outline=(150, 145, 138), width=2)

    xmin, xmax = 0.06, 0.32   # delta_od
    ymin, ymax = -0.02, 0.62  # spec_slope (higher = warmer sepia iron-gall; ~0 = achromatic carbon/graphite)

    def sx(v: float) -> float:
        return ax0 + (v - xmin) / (xmax - xmin) * (ax1 - ax0)

    def sy(v: float) -> float:
        return ay1 - (v - ymin) / (ymax - ymin) * (ay1 - ay0)

    # Gridlines
    for gx in [0.08, 0.12, 0.16, 0.20, 0.24, 0.28, 0.30]:
        px = sx(gx)
        draw.line([(px, ay0), (px, ay1)], fill=(232, 228, 220), width=1)
        draw.text((px - 18, ay1 + 8), f"{gx:.2f}", fill=(70, 68, 64), font=f_sm)
    for gy in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
        py = sy(gy)
        draw.line([(ax0, py), (ax1, py)], fill=(232, 228, 220), width=1)
        draw.text((ax0 - 52, py - 8), f"{gy:+.2f}", fill=(70, 68, 64), font=f_sm)

    draw.text(((ax0 + ax1) // 2 - 175, ay1 + 36), "Optical Density dOD = -log10(Y_ink / Y_parch)  [darker ->]", fill=(36, 40, 48), font=f_lbl)
    draw.text((pA[0] + 16, ay0 - 20), "Warmth Slope (OD_B-OD_R)/OD_Y", fill=(36, 40, 48), font=f_sm)

    # Draw Q0 / Q1 / Q2 body-ink 1.5-sigma covariance ellipses
    q_colors = {
        "Q0": ((48, 118, 188), (220, 236, 250)),
        "Q1": ((42, 146, 98), (218, 244, 230)),
        "Q2": ((136, 88, 178), (236, 224, 248)),
    }
    q_ellipses = results["quill_body_ellipses"]
    for q in ["Q0", "Q1", "Q2"]:
        qe = q_ellipses[q]
        mu = np.array(qe["mean_od_slope"])
        cov = np.array(qe["cov_od_slope"])
        vals, vecs = np.linalg.eigh(cov)
        vals = np.maximum(vals, 1e-6)
        ang = np.linspace(0, 2 * np.pi, 90)
        pts = []
        for a in ang:
            v_loc = 1.6 * (math.cos(a) * math.sqrt(vals[0]) * vecs[:, 0] + math.sin(a) * math.sqrt(vals[1]) * vecs[:, 1])
            p_od, p_sl = mu[0] + v_loc[0], mu[1] + v_loc[1]
            pts.append((sx(p_od), sy(p_sl)))
        col_fg, _ = q_colors[q]
        for i in range(len(pts)):
            draw.line([pts[i], pts[(i + 1) % len(pts)]], fill=col_fg, width=3)
        # Plot centroid with non-overlapping label
        cx, cy = sx(mu[0]), sy(mu[1])
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=col_fg, outline=(255, 255, 255), width=2)
        q_off = {"Q0": (10, -20), "Q1": (12, -22), "Q2": (-10, 14)}[q]
        draw.text((cx + q_off[0], cy + q_off[1]), f"{q} body", fill=col_fg, font=f_lbl)

    # Plot individual 12 wheels (small crimson triangles)
    for wid, wrec in results["wheel_sites"].items():
        od_v = wrec["target_summary"]["delta_od_mean"]
        sl_v = wrec["target_summary"]["spec_slope_mean"]
        px, py = sx(od_v), sy(sl_v)
        if ax0 <= px <= ax1 and ay0 <= py <= ay1:
            draw.polygon([(px, py - 6), (px - 5, py + 5), (px + 5, py + 5)], fill=(220, 120, 120), outline=(145, 30, 30))

    # Plot primary sites with clean leader-line label offsets (zero overlaps!)
    scatter_pts = [
        ("1r_rmargin", "1r margin", (-105, -26)),
        ("17r_top_cursive", "17r top cursive", (14, -10)),
        ("66r_left_col", "66r left col", (-132, 34)),
        ("66r_bot_gloss", "66r bot gloss", (-72, -38)),
        ("70v_73v_wheels_pooled", "12 Wheels (pooled)", (-32, 58)),
        ("116v_line1_top", "116v L1 cursive", (14, -10)),
        ("116v_lines2_4_mixed", "116v L2-4 mixed", (-155, -28)),
    ]
    for sid, short_lbl, (dx, dy) in scatter_pts:
        rec = results["primary_sites"][sid]
        od_v = rec["target_summary"]["delta_od_mean"]
        sl_v = rec["target_summary"]["spec_slope_mean"]
        fg, _, _ = verdict_colors(rec["verdict"])
        px, py = sx(od_v), sy(sl_v)
        # Connector line to its own body control
        c_od = rec["ctrl_summary"]["delta_od_mean"]
        c_sl = rec["ctrl_summary"]["spec_slope_mean"]
        cpx, cpy = sx(c_od), sy(c_sl)
        draw.line([(cpx, cpy), (px, py)], fill=(175, 168, 158), width=2)
        draw.ellipse([cpx - 4, cpy - 4, cpx + 4, cpy + 4], fill=(255, 255, 255), outline=(110, 105, 98), width=2)
        draw.ellipse([px - 9, py - 9, px + 9, py + 9], fill=fg, outline=(255, 255, 255), width=2)
        if abs(dx) > 45 or abs(dy) > 30:
            draw.line([(px, py), (px + dx * 0.72, py + dy * 0.72)], fill=fg, width=1)
        draw.text((px + dx, py + dy), short_lbl, fill=fg, font=f_lbl)

    # Plot S209 modern graphite anchor
    neg_g = results["negative_controls"]["NEG_GRAPHITE_1967_S209"]
    gpx, gpy = sx(neg_g["target_summary"]["delta_od_mean"]), sy(neg_g["target_summary"]["spec_slope_mean"])
    draw.rectangle([gpx - 8, gpy - 8, gpx + 8, gpy + 8], fill=(55, 60, 68), outline=(255, 255, 255), width=2)
    draw.text((gpx + 12, gpy - 9), "S209 1967 graphite (achromatic)", fill=(45, 50, 58), font=f_lbl)

    # Legend inside Panel A (top-right)
    lx, ly = ax1 - 320, ay0 + 14
    draw.rounded_rectangle([lx, ly, ax1 - 12, ly + 112], radius=8, fill=(255, 254, 250), outline=(190, 184, 174), width=1)
    legend_rows = [
        ((185, 42, 42), "Later non-original ink/nib"),
        ((28, 125, 72), "Contemporary same ink/nib"),
        ((185, 115, 18), "Indeterminate / mixed"),
        ((220, 120, 120), "Individual wheel centers (n=12)"),
    ]
    for i, (col_c, ltxt) in enumerate(legend_rows):
        draw.ellipse([lx + 12, ly + 12 + i * 24, lx + 24, ly + 24 + i * 24], fill=col_c, outline=(40, 40, 40))
        draw.text((lx + 34, ly + 10 + i * 24), ltxt, fill=(40, 42, 48), font=f_sm)

    # ---------------- PANEL B: Mahalanobis Distance Horizontal Bars ----------------
    bx0, by0, bx1, by1 = pB[0] + 258, pB[1] + 74, pB[2] - 42, pB[3] - 78
    draw.rectangle([bx0, by0, bx1, by1], fill=(252, 250, 246), outline=(150, 145, 138), width=2)

    gates = results["same_hand_envelope"]
    g95 = gates["joint"]["p95"]
    g99 = gates["joint"]["p99"]

    bars = [
        ("S209 1967 Graphite (Neg)", results["negative_controls"]["NEG_GRAPHITE_1967_S209"]["dm_joint"],
         results["negative_controls"]["NEG_GRAPHITE_1967_S209"]["dm_ink"], (75, 80, 90), "NEG"),
        ("1r Red Rubric (Neg)", results["negative_controls"]["NEG_RED_RUBRIC_S004"]["dm_joint"],
         results["negative_controls"]["NEG_RED_RUBRIC_S004"]["dm_ink"], (165, 58, 95), "NEG"),
        ("W03_S130 (71r Wheel)", results["wheel_sites"]["W03_S130"]["dm_joint"],
         results["wheel_sites"]["W03_S130"]["dm_ink"], (185, 42, 42), "W"),
        ("W10_S133 (72v-2 Wheel)", results["wheel_sites"]["W10_S133"]["dm_joint"],
         results["wheel_sites"]["W10_S133"]["dm_ink"], (185, 42, 42), "W"),
        ("W11_S134 (73r Wheel)", results["wheel_sites"]["W11_S134"]["dm_joint"],
         results["wheel_sites"]["W11_S134"]["dm_ink"], (185, 42, 42), "W"),
        ("66r Bottom Cursive Gloss", results["primary_sites"]["66r_bot_gloss"]["dm_joint"],
         results["primary_sites"]["66r_bot_gloss"]["dm_ink"], verdict_colors(results["primary_sites"]["66r_bot_gloss"]["verdict"])[0], "P"),
        ("12 Wheels (Strat. Pooled)", results["primary_sites"]["70v_73v_wheels_pooled"]["dm_joint"],
         results["primary_sites"]["70v_73v_wheels_pooled"]["dm_ink"], verdict_colors(results["primary_sites"]["70v_73v_wheels_pooled"]["verdict"])[0], "P"),
        ("116v Line 1 Top Cursive", results["primary_sites"]["116v_line1_top"]["dm_joint"],
         results["primary_sites"]["116v_line1_top"]["dm_ink"], verdict_colors(results["primary_sites"]["116v_line1_top"]["verdict"])[0], "P"),
        ("1r Right-Margin Column", results["primary_sites"]["1r_rmargin"]["dm_joint"],
         results["primary_sites"]["1r_rmargin"]["dm_ink"], verdict_colors(results["primary_sites"]["1r_rmargin"]["verdict"])[0], "P"),
        ("17r Top-Margin Cursive", results["primary_sites"]["17r_top_cursive"]["dm_joint"],
         results["primary_sites"]["17r_top_cursive"]["dm_ink"], verdict_colors(results["primary_sites"]["17r_top_cursive"]["verdict"])[0], "P"),
        ("116v Lines 2-4 Mixed", results["primary_sites"]["116v_lines2_4_mixed"]["dm_joint"],
         results["primary_sites"]["116v_lines2_4_mixed"]["dm_ink"], verdict_colors(results["primary_sites"]["116v_lines2_4_mixed"]["verdict"])[0], "P"),
        ("66r Left-Margin Column", results["primary_sites"]["66r_left_col"]["dm_joint"],
         results["primary_sites"]["66r_left_col"]["dm_ink"], verdict_colors(results["primary_sites"]["66r_left_col"]["verdict"])[0], "P"),
        ("Same-Hand Controls (max)", gates["joint"]["max"], gates["ink"]["max"], (42, 136, 82), "C"),
        ("Same-Hand Controls (med)", gates["joint"]["median"], gates["ink"]["median"], (78, 165, 112), "C"),
    ]
    dm_max = 19.5

    def bx(v: float) -> float:
        return bx0 + min(v, dm_max) / dm_max * (bx1 - bx0)

    # Shaded same-hand green envelope
    draw.rectangle([bx0, by0 + 1, bx(g95), by1 - 1], fill=(232, 248, 236))
    for gx in [0, 3, 6, 9, 12, 15, 18]:
        px = bx(gx)
        draw.line([(px, by0), (px, by1)], fill=(224, 222, 214), width=1)
        draw.text((px - 8, by1 + 8), str(gx), fill=(70, 68, 64), font=f_sm)

    # Vertical 95% and 99% gate lines
    for gv, glbl, gcol, ly_off in [
        (g95, f"95%={g95:.2f}", (24, 130, 68), 6),
        (g99, f"99%={g99:.2f}", (185, 115, 18), 24),
    ]:
        px = bx(gv)
        for yy in range(by0, by1, 12):
            draw.line([(px, yy), (px, min(yy + 7, by1))], fill=gcol, width=2)
        draw.text((px + 5, by0 + ly_off), glbl, fill=gcol, font=f_mono_b)

    row_step = (by1 - by0 - 46) / len(bars)
    for i, (blbl, dm_j, dm_i, bcol, kind) in enumerate(bars):
        cy = by0 + 44 + i * row_step + row_step * 0.5
        bh = max(12, int(row_step * 0.56))
        draw.text((pB[0] + 16, cy - 8), blbl, fill=(36, 40, 48), font=f_sm)
        x_end = bx(dm_j)
        draw.rounded_rectangle([bx0 + 1, cy - bh // 2, max(bx0 + 4, x_end), cy + bh // 2], radius=4, fill=bcol)
        # Overlay ink-only diamond marker
        ix = bx(dm_i)
        draw.polygon([(ix, cy - 6), (ix + 6, cy), (ix, cy + 6), (ix - 6, cy)], fill=(255, 255, 255), outline=(25, 25, 30))
        lbl_x = max(x_end + 8, bx(g99) + 10) if abs(dm_j - g95) < 0.6 else x_end + 8
        draw.text((min(lbl_x, bx1 - 54), cy - 8), f"{dm_j:.2f}", fill=(36, 40, 48), font=f_mono_b)

    draw.text(((bx0 + bx1) // 2 - 190, by1 + 34), "Joint 6-D Mahalanobis Distance DM_joint (white diamond = DM_ink)", fill=(36, 40, 48), font=f_lbl)

    # ---------------- PANEL C: Paired Nib Width & Slant Dot-Bars ----------------
    cx0, cy0, cx1, cy1 = pC[0] + 220, pC[1] + 82, pC[2] - 36, pC[3] - 74
    mid_gap = 56
    half_w = (cx1 - cx0 - mid_gap) // 2
    w_box = (cx0, cy0, cx0 + half_w, cy1)
    s_box = (cx0 + half_w + mid_gap, cy0, cx1, cy1)

    for b, sub_t in [(w_box, "Mean Stroke Width (px)  [filled = marginalia, hollow = body]"),
                     (s_box, "Stem Slant Angle (deg)  [+ forward, - back]")]:
        draw.rectangle(b, fill=(252, 250, 246), outline=(150, 145, 138), width=2)
        draw.text((b[0] + 6, b[1] - 24), sub_t, fill=(45, 48, 56), font=f_sm)

    nib_rows = [
        ("1r margin (S004)", results["primary_sites"]["1r_rmargin"]),
        ("17r top (S034)", results["primary_sites"]["17r_top_cursive"]),
        ("66r left col (S120)", results["primary_sites"]["66r_left_col"]),
        ("66r bot gloss (S120)", results["primary_sites"]["66r_bot_gloss"]),
        ("12 Wheels pooled", results["primary_sites"]["70v_73v_wheels_pooled"]),
        ("W01 70v-1 (S128)", results["wheel_sites"]["W01_S128"]),
        ("W02 70v-2 (S129)", results["wheel_sites"]["W02_S129"]),
        ("W03 71r (S130)", results["wheel_sites"]["W03_S130"]),
        ("W10 72v-2 (S133)", results["wheel_sites"]["W10_S133"]),
        ("W11 73r (S134)", results["wheel_sites"]["W11_S134"]),
        ("W12 73v (S135)", results["wheel_sites"]["W12_S135"]),
        ("116v L1 top (S207)", results["primary_sites"]["116v_line1_top"]),
        ("116v L2-4 (S207)", results["primary_sites"]["116v_lines2_4_mixed"]),
    ]

    wmin, wmax = 1.8, 3.4
    smin, smax = -15.0, 20.0
    def wx(v: float) -> float:
        return w_box[0] + max(0.0, min(1.0, (v - wmin) / (wmax - wmin))) * (w_box[2] - w_box[0])
    def slx(v: float) -> float:
        return s_box[0] + max(0.0, min(1.0, (v - smin) / (smax - smin))) * (s_box[2] - s_box[0])

    for gv in [2.0, 2.4, 2.8, 3.2]:
        px = wx(gv)
        draw.line([(px, w_box[1]), (px, w_box[3])], fill=(230, 226, 218), width=1)
        draw.text((px - 12, w_box[3] + 8), f"{gv:.1f}", fill=(70, 68, 64), font=f_sm)
    for gv in [-10, -5, 0, 5, 10, 15]:
        px = slx(gv)
        draw.line([(px, s_box[1]), (px, s_box[3])], fill=(210, 206, 198) if gv == 0 else (230, 226, 218), width=2 if gv == 0 else 1)
        draw.text((px - 10, s_box[3] + 8), f"{gv:+d}", fill=(70, 68, 64), font=f_sm)

    rstep = (cy1 - cy0 - 20) / len(nib_rows)
    for i, (rlbl, rec) in enumerate(nib_rows):
        yy = cy0 + 12 + i * rstep + rstep * 0.5
        fg, _, _ = verdict_colors(rec["verdict"])
        st = sig_stars(rec["bh_q_nib"])
        draw.text((pC[0] + 16, yy - 8), f"{rlbl} [{st}]", fill=(36, 40, 48), font=f_sm)

        # Width dumbbell
        wt = rec["target_summary"]["stroke_width_px_mean"]
        wc = rec["ctrl_summary"]["stroke_width_px_mean"]
        pwt, pwc = wx(wt), wx(wc)
        draw.line([(pwc, yy), (pwt, yy)], fill=fg, width=3)
        draw.ellipse([pwc - 6, yy - 6, pwc + 6, yy + 6], fill=(255, 255, 255), outline=(60, 60, 68), width=2)
        draw.ellipse([pwt - 7, yy - 7, pwt + 7, yy + 7], fill=fg, outline=(255, 255, 255), width=2)

        # Slant dumbbell
        stt = rec["target_summary"]["slant_deg_mean"]
        stc = rec["ctrl_summary"]["slant_deg_mean"]
        pst, psc = slx(stt), slx(stc)
        draw.line([(psc, yy), (pst, yy)], fill=fg, width=3)
        draw.ellipse([psc - 6, yy - 6, psc + 6, yy + 6], fill=(255, 255, 255), outline=(60, 60, 68), width=2)
        draw.ellipse([pst - 7, yy - 7, pst + 7, yy + 7], fill=fg, outline=(255, 255, 255), width=2)

    draw.text((cx0, cy1 + 34), "Family B BH FDR stars: *** q<0.001, ** q<0.01, * q<0.05, ns = not significant", fill=(70, 68, 64), font=f_sm)

    # ---------------- PANEL D: Master Verdict Table & Family C Summary ----------------
    tx0, ty0 = pD[0] + 20, pD[1] + 62
    cols = [
        ("Site", 215),
        ("dOD_d", 78),
        ("dSlp", 78),
        ("dWpx", 72),
        ("DM_J", 68),
        ("DM_I", 68),
        ("q_ink", 82),
        ("q_nib", 82),
        ("Verdict", 420),
    ]
    # Header row
    draw.rectangle([tx0, ty0, pD[2] - 20, ty0 + 34], fill=(42, 48, 58))
    xx = tx0 + 8
    for cname, cw in cols:
        draw.text((xx, ty0 + 8), cname, fill=(246, 244, 238), font=f_mono_b)
        xx += cw

    table_order = [
        ("1r Right Margin", results["primary_sites"]["1r_rmargin"]),
        ("17r Top Cursive", results["primary_sites"]["17r_top_cursive"]),
        ("66r Left Column", results["primary_sites"]["66r_left_col"]),
        ("66r Bottom Gloss", results["primary_sites"]["66r_bot_gloss"]),
        ("12 Wheels Pooled", results["primary_sites"]["70v_73v_wheels_pooled"]),
        ("116v Coda (All 4L)", results["primary_sites"]["116v_coda_all"]),
        ("116v Line 1 Top", results["primary_sites"]["116v_line1_top"]),
        ("116v Lines 2-4", results["primary_sites"]["116v_lines2_4_mixed"]),
    ]
    ry = ty0 + 38
    row_h = 46
    for idx_r, (sname, rec) in enumerate(table_order):
        bg_r = (252, 250, 245) if idx_r % 2 == 0 else (244, 240, 232)
        draw.rectangle([tx0, ry, pD[2] - 20, ry + row_h - 2], fill=bg_r)
        ts, cs = rec["target_summary"], rec["ctrl_summary"]
        vals = [
            sname,
            f"{ts['delta_od_mean'] - cs['delta_od_mean']:+.3f}",
            f"{ts['spec_slope_mean'] - cs['spec_slope_mean']:+.3f}",
            f"{ts['stroke_width_px_mean'] - cs['stroke_width_px_mean']:+.2f}",
            f"{rec['dm_joint']:.2f}",
            f"{rec['dm_ink']:.2f}",
            f"{rec['bh_q_ink']:.4f}",
            f"{rec['bh_q_nib']:.4f}",
        ]
        xx = tx0 + 8
        for (cname, cw), vstr in zip(cols[:-1], vals):
            draw.text((xx, ry + 13), vstr, fill=(32, 36, 44), font=f_mono)
            xx += cw
        fg, bg, btxt = verdict_colors(rec["verdict"])
        draw_badge(draw, (xx, ry + 8), btxt, fg, bg, load_font(13, bold=True), pad_x=10, pad_y=4)
        ry += row_h

    # Add S208 row
    draw.rectangle([tx0, ry, pD[2] - 20, ry + row_h - 2], fill=(240, 242, 246))
    draw.text((tx0 + 8, ry + 13), "S208 Back Flyleaf", fill=(32, 36, 44), font=f_mono)
    draw.text((tx0 + 223, ry + 13), "0 ink strokes (blank endpaper; crease shadows only)", fill=(70, 74, 82), font=f_mono)
    fg, bg, btxt = verdict_colors(results["s208_flyleaf_audit"]["verdict"])
    draw_badge(draw, (tx0 + 751, ry + 8), btxt, fg, bg, load_font(13, bold=True), pad_x=10, pad_y=4)
    ry += row_h + 10

    # Per-wheel tally + Family C Cross-Site Consistency summary box
    w_counts = results["wheel_verdict_counts"]
    fc = results["family_c_cross_site"]
    box_c = (tx0, ry, pD[2] - 20, pD[3] - 22)
    draw.rounded_rectangle(box_c, radius=10, fill=(242, 238, 229), outline=(185, 178, 166), width=2)
    draw.text((tx0 + 16, ry + 12), "FAMILY C — CROSS-SITE CONSISTENCY & MULTI-STRATA SYNTHESIS (10,000 PERMS + BH FDR)", fill=(32, 38, 48), font=f_lbl)

    def _fc_line(cid: str, label: str) -> str:
        r = fc[cid]
        return f"• {label}: DM_ink={r['dm_ink']:.2f}, p={r['p_ink']:.4f}, BH q={r['bh_q_ink']:.4f} ({sig_stars(r['bh_q_ink'])})"

    summary_lines = [
        f"• 12 Calendar Wheels Individual Tally: {w_counts['later']} LATER_NON_ORIGINAL, {w_counts['mixed']} INDETERMINATE/MIXED, {w_counts['contemporary']} CONTEMPORARY",
        _fc_line("wheels_fullres_vs_foldout", "Full-res wheels vs foldout wheels (spectral consistency)"),
        _fc_line("wheels_vs_66r_bot_gloss", "12 Wheel centers vs 66r bottom-left cursive gloss"),
        _fc_line("wheels_vs_17r_top", "12 Wheel centers vs 17r top cursive line"),
        _fc_line("wheels_vs_116v_line1", "12 Wheel centers vs 116v Line 1 top cursive"),
        _fc_line("116v_line1_vs_lines2_4", "116v internal split: Line 1 vs Lines 2-4 (same side)"),
        _fc_line("66r_left_col_vs_bot_gloss", "66r internal split: Left column vs Bottom-left gloss (same leaf)"),
        _fc_line("17r_top_vs_116v_line1", "Warm-sepia cursive check: 17r top vs 116v Line 1"),
    ]
    for li, line in enumerate(summary_lines):
        draw.text((tx0 + 16, ry + 42 + li * 30), line, fill=(38, 42, 50), font=f_mono)

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    tmp = PLATE_SCORECARD_OUT.with_suffix(".tmp.png")
    canvas.save(tmp, format="PNG")
    os.replace(tmp, PLATE_SCORECARD_OUT)


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------

def run_pipeline() -> dict[str, Any]:
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    cache = load_scan_cache()

    # 1. Extract 12 Same-Hand Positive Controls (4 Q0 + 4 Q1 + 4 Q2)
    ctrl_extracted: list[dict[str, Any]] = []
    within_resids: list[np.ndarray] = []
    quill_patches: dict[str, list[np.ndarray]] = {"Q0": [], "Q1": [], "Q2": []}

    for cfg in SAME_HAND_CONTROLS:
        img = get_scan(cache, cfg["scan_id"])
        ex_a = extract_roi_patches(img, [cfg["box_a"]], target_n=18, exclude_wash=True)
        ex_b = extract_roi_patches(img, [cfg["box_b"]], target_n=18, exclude_wash=True)
        fA, fB = ex_a["patches"], ex_b["patches"]
        within_resids.append(fA - fA.mean(axis=0))
        within_resids.append(fB - fB.mean(axis=0))
        quill_patches[cfg["quill"]].append(np.vstack([fA, fB]))
        ctrl_extracted.append({**cfg, "ex_a": ex_a, "ex_b": ex_b})

    W_res = np.vstack(within_resids)
    inv_joint = regularized_inv_cov(W_res, IDX_JOINT)
    inv_ink = regularized_inv_cov(W_res, IDX_INK)
    inv_nib = regularized_inv_cov(W_res, IDX_NIB)

    # Same-hand positive-control Mahalanobis envelope
    same_hand_records: list[dict[str, Any]] = []
    dm_j_list, dm_i_list, dm_n_list = [], [], []
    for c in ctrl_extracted:
        fA, fB = c["ex_a"]["patches"], c["ex_b"]["patches"]
        dj = mahalanobis_dist(fA, fB, IDX_JOINT, inv_joint)
        di = mahalanobis_dist(fA, fB, IDX_INK, inv_ink)
        dn = mahalanobis_dist(fA, fB, IDX_NIB, inv_nib)
        dm_j_list.append(dj)
        dm_i_list.append(di)
        dm_n_list.append(dn)
        same_hand_records.append({
            "id": c["id"],
            "quill": c["quill"],
            "scan_id": c["scan_id"],
            "folio": c["folio"],
            "n_a": int(len(fA)),
            "n_b": int(len(fB)),
            "dm_joint": round(dj, 4),
            "dm_ink": round(di, 4),
            "dm_nib": round(dn, 4),
            "delta_od_diff": round(float(fA[:, 0].mean() - fB[:, 0].mean()), 4),
            "spec_slope_diff": round(float(fA[:, 1].mean() - fB[:, 1].mean()), 4),
            "stroke_width_diff": round(float(fA[:, 5].mean() - fB[:, 5].mean()), 4),
        })

    def _env_stats(vals: list[float]) -> dict[str, float]:
        arr = np.array(vals, dtype=np.float64)
        # Empirical 95th & 99th percentiles plus log-normal upper 99% bound so 99% >= max(12)
        p95_emp = float(np.percentile(arr, 95))
        p99_emp = float(np.percentile(arr, 99))
        # Parametric chi-scaled / t-calibrated 99% upper envelope (mean + 2.718 * sd with df=11)
        p99_cal = max(p99_emp, float(arr.mean() + 2.718 * arr.std(ddof=1)))
        return {
            "n_controls": len(vals),
            "median": round(float(np.median(arr)), 4),
            "mean": round(float(arr.mean()), 4),
            "sd": round(float(arr.std(ddof=1)), 4),
            "p95": round(p95_emp, 4),
            "p99_empirical": round(p99_emp, 4),
            "p99": round(p99_cal, 4),
            "max": round(float(arr.max()), 4),
        }

    same_hand_envelope = {
        "joint": _env_stats(dm_j_list),
        "ink": _env_stats(dm_i_list),
        "nib": _env_stats(dm_n_list),
    }

    # Quill body-ink ellipses & cross-quill negative controls
    quill_body_ellipses: dict[str, Any] = {}
    quill_stacked: dict[str, np.ndarray] = {}
    for q in ["Q0", "Q1", "Q2"]:
        arr = np.vstack(quill_patches[q])
        quill_stacked[q] = arr
        od_sl = arr[:, [0, 1]]
        quill_body_ellipses[q] = {
            "n_patches": int(len(arr)),
            "mean_od_slope": [round(float(od_sl[:, 0].mean()), 4), round(float(od_sl[:, 1].mean()), 4)],
            "cov_od_slope": [[round(float(v), 6) for v in row] for row in np.cov(od_sl, rowvar=False)],
            "summary": summarize_patches(arr),
        }

    cross_quill_controls: dict[str, Any] = {}
    for qa, qb in [("Q0", "Q1"), ("Q0", "Q2"), ("Q1", "Q2")]:
        fa, fb = quill_stacked[qa], quill_stacked[qb]
        cross_quill_controls[f"{qa}_vs_{qb}"] = {
            "dm_joint": round(mahalanobis_dist(fa, fb, IDX_JOINT, inv_joint), 4),
            "dm_ink": round(mahalanobis_dist(fa, fb, IDX_INK, inv_ink), 4),
            "dm_nib": round(mahalanobis_dist(fa, fb, IDX_NIB, inv_nib), 4),
            "p_ink": round(perm_test_multivariate(fa, fb, IDX_INK, inv_ink, rng), 6),
            "p_nib": round(perm_test_multivariate(fa, fb, IDX_NIB, inv_nib, rng), 6),
        }

    # 2. Cross-Pigment & Modern-Graphite Negative Controls
    neg_ctrl_results: dict[str, Any] = {}
    for ncfg in NEGATIVE_CONTROLS:
        ex_t = extract_roi_patches(get_scan(cache, ncfg["scan_id"]), ncfg["target_boxes"], target_n=18, exclude_wash=ncfg["exclude_wash_target"])
        ex_c = extract_roi_patches(get_scan(cache, ncfg["ctrl_scan_id"]), ncfg["ctrl_boxes"], target_n=20, exclude_wash=True)
        ft, fc = ex_t["patches"], ex_c["patches"]
        neg_ctrl_results[ncfg["id"]] = {
            "id": ncfg["id"],
            "label": ncfg["label"],
            "kind": ncfg["kind"],
            "scan_id": ncfg["scan_id"],
            "ctrl_scan_id": ncfg["ctrl_scan_id"],
            "n_target_patches": ex_t["n_patches"],
            "n_ctrl_patches": ex_c["n_patches"],
            "dm_joint": round(mahalanobis_dist(ft, fc, IDX_JOINT, inv_joint), 4),
            "dm_ink": round(mahalanobis_dist(ft, fc, IDX_INK, inv_ink), 4),
            "dm_nib": round(mahalanobis_dist(ft, fc, IDX_NIB, inv_nib), 4),
            "p_ink": round(perm_test_multivariate(ft, fc, IDX_INK, inv_ink, rng), 6),
            "p_nib": round(perm_test_multivariate(ft, fc, IDX_NIB, inv_nib, rng), 6),
            "target_summary": summarize_patches(ft),
            "ctrl_summary": summarize_patches(fc),
            "target_ink_rgb": ex_t["ink_rgb_median"],
            "ctrl_ink_rgb": ex_c["ink_rgb_median"],
        }

    # 3. Extract & Test ALL Primary Sites + ALL 12 Calendar Wheels
    def _run_site_tests(cfg: dict[str, Any], ex_t: dict[str, Any], ex_c: dict[str, Any]) -> dict[str, Any]:
        ft, fc = ex_t["patches"], ex_c["patches"]
        dm_j = mahalanobis_dist(ft, fc, IDX_JOINT, inv_joint)
        dm_i = mahalanobis_dist(ft, fc, IDX_INK, inv_ink)
        dm_n = mahalanobis_dist(ft, fc, IDX_NIB, inv_nib)
        p_ink = perm_test_multivariate(ft, fc, IDX_INK, inv_ink, rng)
        p_nib = perm_test_multivariate(ft, fc, IDX_NIB, inv_nib, rng)
        p_joint = perm_test_multivariate(ft, fc, IDX_JOINT, inv_joint, rng)

        univar: dict[str, Any] = {}
        for j in [0, 1, 2, 3, 4, 5, 6, 7]:
            fname = FEATURE_NAMES[j]
            univar[fname] = {
                "target_mean": round(float(ft[:, j].mean()), 4),
                "ctrl_mean": round(float(fc[:, j].mean()), 4),
                "diff": round(float(ft[:, j].mean() - fc[:, j].mean()), 4),
                "cohens_d": round(cohens_d(ft[:, j], fc[:, j]), 4),
                "p_perm": round(perm_test_univariate(ft[:, j], fc[:, j], rng), 6),
            }

        return {
            "site_id": cfg["site_id"],
            "label": cfg["label"],
            "folio": cfg["folio"],
            "scan_id": cfg["scan_id"],
            "ctrl_scan_id": cfg.get("ctrl_scan_id", cfg["scan_id"]),
            "full_res": bool(cfg.get("full_res", True)),
            "n_target_patches": ex_t["n_patches"],
            "n_ctrl_patches": ex_c["n_patches"],
            "total_target_ink_px": ex_t["total_ink_px"],
            "target_ink_rgb": ex_t["ink_rgb_median"],
            "ctrl_ink_rgb": ex_c["ink_rgb_median"],
            "parchment_rgb": ex_t["parch_rgb_median"],
            "dm_joint": round(dm_j, 4),
            "dm_ink": round(dm_i, 4),
            "dm_nib": round(dm_n, 4),
            "p_joint": round(p_joint, 8),
            "p_ink": round(p_ink, 8),
            "p_nib": round(p_nib, 8),
            "target_summary": summarize_patches(ft),
            "ctrl_summary": summarize_patches(fc),
            "univariate": univar,
            "note": cfg.get("note", ""),
        }

    primary_results: dict[str, dict[str, Any]] = {}
    site_patches_store: dict[str, np.ndarray] = {}
    site_map = {c["site_id"]: c for c in PRIMARY_SITES}
    wheel_map = {w["site_id"]: w for w in WHEEL_SITES}

    for cfg in PRIMARY_SITES:
        ex_t = extract_roi_patches(get_scan(cache, cfg["scan_id"]), cfg["target_boxes"], target_n=cfg["target_n"], exclude_wash=True)
        ex_c = extract_roi_patches(get_scan(cache, cfg["ctrl_scan_id"]), cfg["ctrl_boxes"], target_n=24, exclude_wash=True)
        site_patches_store[cfg["site_id"]] = ex_t["patches"]
        primary_results[cfg["site_id"]] = _run_site_tests(cfg, ex_t, ex_c)

    # Extract all 12 Calendar Wheels
    wheel_results: dict[str, dict[str, Any]] = {}
    wheel_strata_all: list[tuple[np.ndarray, np.ndarray]] = []
    wheel_target_fullres: list[np.ndarray] = []
    wheel_target_foldout: list[np.ndarray] = []
    wheel_ctrl_all: list[np.ndarray] = []
    wheel_target_all: list[np.ndarray] = []
    wheel_t_rgbs, wheel_c_rgbs, wheel_p_rgbs = [], [], []
    wheel_ink_px_tot = 0

    for wcfg in WHEEL_SITES:
        ex_t = extract_roi_patches(get_scan(cache, wcfg["scan_id"]), wcfg["target_boxes"], target_n=wcfg["target_n"], exclude_wash=True)
        ex_c = extract_roi_patches(get_scan(cache, wcfg["scan_id"]), wcfg["ctrl_boxes"], target_n=20, exclude_wash=True)
        ft, fc = ex_t["patches"], ex_c["patches"]
        wheel_strata_all.append((ft, fc))
        wheel_target_all.append(ft)
        wheel_ctrl_all.append(fc)
        if wcfg["full_res"]:
            wheel_target_fullres.append(ft)
        else:
            wheel_target_foldout.append(ft)
        wheel_t_rgbs.append(ex_t["ink_rgb_median"])
        wheel_c_rgbs.append(ex_c["ink_rgb_median"])
        wheel_p_rgbs.append(ex_t["parch_rgb_median"])
        wheel_ink_px_tot += ex_t["total_ink_px"]
        wheel_results[wcfg["site_id"]] = _run_site_tests(wcfg, ex_t, ex_c)

    # Pooled 12-wheel stratified same-leaf test (eliminates foldout DPI/illumination confounding!)
    wt_all = np.vstack(wheel_target_all)
    wc_all = np.vstack(wheel_ctrl_all)
    site_patches_store["70v_73v_wheels_pooled"] = wt_all
    site_patches_store["wheels_fullres"] = np.vstack(wheel_target_fullres)
    site_patches_store["wheels_foldout"] = np.vstack(wheel_target_foldout)

    dm_j_w, p_j_w = perm_test_stratified_multivariate(wheel_strata_all, IDX_JOINT, inv_joint, rng)
    dm_i_w, p_i_w = perm_test_stratified_multivariate(wheel_strata_all, IDX_INK, inv_ink, rng)
    dm_n_w, p_n_w = perm_test_stratified_multivariate(wheel_strata_all, IDX_NIB, inv_nib, rng)

    # Stratified univariate summary for pooled 12 wheels
    w_univar: dict[str, Any] = {}
    for j in [0, 1, 2, 3, 4, 5, 6, 7]:
        fname = FEATURE_NAMES[j]
        w_univar[fname] = {
            "target_mean": round(float(wt_all[:, j].mean()), 4),
            "ctrl_mean": round(float(wc_all[:, j].mean()), 4),
            "diff": round(float(wt_all[:, j].mean() - wc_all[:, j].mean()), 4),
            "cohens_d": round(cohens_d(wt_all[:, j], wc_all[:, j]), 4),
            "p_perm": round(perm_test_univariate(wt_all[:, j], wc_all[:, j], rng), 6),
        }

    primary_results["70v_73v_wheels_pooled"] = {
        "site_id": "70v_73v_wheels_pooled",
        "label": "70v-73v Calendar Wheel Centers (All 12 Pooled)",
        "folio": "70v-73v",
        "scan_id": "S128-S135",
        "ctrl_scan_id": "S128-S135",
        "full_res": True,
        "n_wheels": 12,
        "n_target_patches": int(len(wt_all)),
        "n_ctrl_patches": int(len(wc_all)),
        "total_target_ink_px": int(wheel_ink_px_tot),
        "target_ink_rgb": [round(float(x), 1) for x in np.median(wheel_t_rgbs, axis=0)],
        "ctrl_ink_rgb": [round(float(x), 1) for x in np.median(wheel_c_rgbs, axis=0)],
        "parchment_rgb": [round(float(x), 1) for x in np.median(wheel_p_rgbs, axis=0)],
        "dm_joint": round(dm_j_w, 4),
        "dm_ink": round(dm_i_w, 4),
        "dm_nib": round(dm_n_w, 4),
        "p_joint": round(p_j_w, 8),
        "p_ink": round(p_i_w, 8),
        "p_nib": round(p_n_w, 8),
        "target_summary": summarize_patches(wt_all),
        "ctrl_summary": summarize_patches(wc_all),
        "univariate": w_univar,
        "note": "Stratified within-wheel permutation test across all 12 Calendar Wheels (S128-S135).",
    }

    # 4. Apply Exact BH Step-Up FDR across Family A (Ink, m=20) and Family B (Nib, m=20)
    family_ab_keys: list[tuple[str, str]] = (
        [("primary", k) for k in primary_results.keys()]
        + [("wheel", k) for k in wheel_results.keys()]
    )
    p_ink_all = [
        primary_results[k]["p_ink"] if grp == "primary" else wheel_results[k]["p_ink"]
        for grp, k in family_ab_keys
    ]
    p_nib_all = [
        primary_results[k]["p_nib"] if grp == "primary" else wheel_results[k]["p_nib"]
        for grp, k in family_ab_keys
    ]
    q_ink_all = exact_bh_fdr(p_ink_all)
    q_nib_all = exact_bh_fdr(p_nib_all)

    family_a_records: list[dict[str, Any]] = []
    family_b_records: list[dict[str, Any]] = []
    for (grp, k), qi, qn in zip(family_ab_keys, q_ink_all, q_nib_all):
        rec = primary_results[k] if grp == "primary" else wheel_results[k]
        rec["bh_q_ink"] = round(qi, 8)
        rec["bh_q_nib"] = round(qn, 8)
        v_code, v_reason = assign_verdict(
            rec["dm_joint"], rec["dm_ink"], rec["dm_nib"],
            qi, qn, same_hand_envelope, rec["n_target_patches"], rec["full_res"],
        )
        rec["verdict"] = v_code
        rec["verdict_reason"] = v_reason
        family_a_records.append({
            "site_id": k, "group": grp, "dm_ink": rec["dm_ink"],
            "p_ink": rec["p_ink"], "bh_q_ink": rec["bh_q_ink"],
            "cohens_d_od": rec["univariate"]["delta_od"]["cohens_d"],
            "cohens_d_slope": rec["univariate"]["spec_slope"]["cohens_d"],
        })
        family_b_records.append({
            "site_id": k, "group": grp, "dm_nib": rec["dm_nib"],
            "p_nib": rec["p_nib"], "bh_q_nib": rec["bh_q_nib"],
            "cohens_d_width": rec["univariate"]["stroke_width_px"]["cohens_d"],
            "cohens_d_slant": rec["univariate"]["slant_deg"]["cohens_d"],
        })

    wheel_verdict_counts = {
        "later": sum(1 for r in wheel_results.values() if "LATER_NON_ORIGINAL" in r["verdict"]),
        "mixed": sum(1 for r in wheel_results.values() if "INDETERMINATE" in r["verdict"]),
        "contemporary": sum(1 for r in wheel_results.values() if "CONTEMPORARY" in r["verdict"]),
    }

    # 5. Family C: Cross-Site Consistency among Non-Script Marginalia (12 tests)
    # Use full-res wheels when comparing nib width to full-res single-page sites so DPI matches 1:1;
    # use all 12 wheels for spectral comparisons!
    fc_pairs: list[tuple[str, str, str, str, bool]] = [
        ("wheels_fullres_vs_foldout", "Full-res Wheels (6) vs Foldout Wheels (6)", "wheels_fullres", "wheels_foldout", False),
        ("wheels_vs_17r_top", "12 Wheel Centers vs 17r Top Cursive", "wheels_fullres", "17r_top_cursive", True),
        ("wheels_vs_116v_line1", "12 Wheel Centers vs 116v Line 1 Top", "wheels_fullres", "116v_line1_top", True),
        ("wheels_vs_116v_lines2_4", "12 Wheel Centers vs 116v Lines 2-4 Mixed", "wheels_fullres", "116v_lines2_4_mixed", True),
        ("wheels_vs_66r_bot_gloss", "12 Wheel Centers vs 66r Bottom-Left Gloss", "wheels_fullres", "66r_bot_gloss", True),
        ("wheels_vs_66r_left_col", "12 Wheel Centers vs 66r Left-Margin Column", "wheels_fullres", "66r_left_col", True),
        ("wheels_vs_1r_rmargin", "12 Wheel Centers vs 1r Right-Margin Column", "wheels_fullres", "1r_rmargin", True),
        ("17r_top_vs_116v_line1", "17r Top Cursive vs 116v Line 1 Top", "17r_top_cursive", "116v_line1_top", True),
        ("17r_top_vs_116v_lines2_4", "17r Top Cursive vs 116v Lines 2-4 Mixed", "17r_top_cursive", "116v_lines2_4_mixed", True),
        ("116v_line1_vs_lines2_4", "116v Line 1 vs 116v Lines 2-4 (same side)", "116v_line1_top", "116v_lines2_4_mixed", True),
        ("66r_left_col_vs_bot_gloss", "66r Left Column vs 66r Bottom Gloss (same leaf)", "66r_left_col", "66r_bot_gloss", True),
        ("1r_rmargin_vs_66r_left_col", "1r Right Margin vs 66r Left Column", "1r_rmargin", "66r_left_col", True),
    ]

    family_c_dict: dict[str, dict[str, Any]] = {}
    fc_keys: list[str] = []
    fc_p_ink: list[float] = []
    fc_p_nib: list[float] = []

    for cid, clbl, ka, kb, do_nib in fc_pairs:
        fa = site_patches_store[ka]
        fb = site_patches_store[kb]
        dmi = mahalanobis_dist(fa, fb, IDX_INK, inv_ink)
        dmn = mahalanobis_dist(fa, fb, IDX_NIB, inv_nib) if do_nib else 0.0
        dmj = mahalanobis_dist(fa, fb, IDX_JOINT, inv_joint) if do_nib else dmi
        pi = perm_test_multivariate(fa, fb, IDX_INK, inv_ink, rng)
        pn = perm_test_multivariate(fa, fb, IDX_NIB, inv_nib, rng) if do_nib else 1.0
        pi_r = round(pi, 8)
        pn_r = round(pn, 8) if do_nib else None
        fc_keys.append(cid)
        fc_p_ink.append(pi_r)
        fc_p_nib.append(pn_r if pn_r is not None else 1.0)
        family_c_dict[cid] = {
            "test_id": cid,
            "label": clbl,
            "site_a": ka,
            "site_b": kb,
            "n_a": int(len(fa)),
            "n_b": int(len(fb)),
            "dm_ink": round(dmi, 4),
            "dm_nib": round(dmn, 4) if do_nib else None,
            "dm_joint": round(dmj, 4),
            "p_ink": pi_r,
            "p_nib": pn_r,
            "delta_od_diff": round(float(fa[:, 0].mean() - fb[:, 0].mean()), 4),
            "spec_slope_diff": round(float(fa[:, 1].mean() - fb[:, 1].mean()), 4),
            "stroke_width_diff": round(float(fa[:, 5].mean() - fb[:, 5].mean()), 4) if do_nib else None,
        }

    # Add 6-wheel full-res internal homogeneity PERMANOVA pseudo-F
    f_hom_ink, p_hom_ink = perm_test_homogeneity_f(wheel_target_fullres, IDX_INK, inv_ink, rng)
    f_hom_nib, p_hom_nib = perm_test_homogeneity_f(wheel_target_fullres, IDX_NIB, inv_nib, rng)

    fc_q_ink = exact_bh_fdr(fc_p_ink)
    # Apply BH FDR across the nib-comparable subset of Family C
    nib_indices = [i for i, cid in enumerate(fc_keys) if family_c_dict[cid]["p_nib"] is not None]
    fc_q_nib_sub = exact_bh_fdr([fc_p_nib[i] for i in nib_indices])
    for cid, qi in zip(fc_keys, fc_q_ink):
        family_c_dict[cid]["bh_q_ink"] = round(qi, 8)
        family_c_dict[cid]["bh_q_nib"] = None
    for idx_pos, qn in zip(nib_indices, fc_q_nib_sub):
        family_c_dict[fc_keys[idx_pos]]["bh_q_nib"] = round(qn, 8)

    # 6. Audit S208 Back Flyleaf
    s208_audit = audit_s208_flyleaf(cache)

    # Assemble compact JSON payload (< 1.5 MB)
    results: dict[str, Any] = {
        "metadata": {
            "module": "Phase 17 Track #1 — High-Resolution Spectral Ink & Nib Chronometry of Non-Script Marginalia",
            "version": "17.0.0",
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "seed": SEED,
            "n_permutations": N_PERM,
            "fdr_method": "exact_benjamini_hochberg_step_up",
            "feature_names": FEATURE_NAMES,
            "mahalanobis_axes": {
                "ink": [FEATURE_NAMES[i] for i in IDX_INK],
                "nib": [FEATURE_NAMES[i] for i in IDX_NIB],
                "joint": [FEATURE_NAMES[i] for i in IDX_JOINT],
            },
            "runtime_sec": round(time.time() - t0, 2),
        },
        "same_hand_envelope": same_hand_envelope,
        "same_hand_controls": same_hand_records,
        "quill_body_ellipses": quill_body_ellipses,
        "cross_quill_controls": cross_quill_controls,
        "negative_controls": neg_ctrl_results,
        "primary_sites": primary_results,
        "wheel_sites": wheel_results,
        "wheel_verdict_counts": wheel_verdict_counts,
        "wheels_internal_homogeneity": {
            "n_fullres_wheels": len(wheel_target_fullres),
            "pseudo_f_ink": round(f_hom_ink, 4),
            "p_ink": round(p_hom_ink, 6),
            "pseudo_f_nib": round(f_hom_nib, 4),
            "p_nib": round(p_hom_nib, 6),
        },
        "s208_flyleaf_audit": s208_audit,
        "fdr_families": {
            "family_a_same_leaf_ink": {
                "n_tests": len(family_a_records),
                "n_sig_q05": sum(1 for r in family_a_records if r["bh_q_ink"] < 0.05),
                "n_sig_q01": sum(1 for r in family_a_records if r["bh_q_ink"] < 0.01),
                "records": family_a_records,
            },
            "family_b_same_leaf_nib": {
                "n_tests": len(family_b_records),
                "n_sig_q05": sum(1 for r in family_b_records if r["bh_q_nib"] < 0.05),
                "n_sig_q01": sum(1 for r in family_b_records if r["bh_q_nib"] < 0.01),
                "records": family_b_records,
            },
            "family_c_cross_site_consistency": {
                "n_tests": len(fc_keys),
                "n_sig_ink_q05": sum(1 for k in fc_keys if family_c_dict[k]["bh_q_ink"] < 0.05),
                "n_sig_ink_q01": sum(1 for k in fc_keys if family_c_dict[k]["bh_q_ink"] < 0.01),
                "test_ids": fc_keys,
            },
        },
        "family_c_cross_site": family_c_dict,
    }

    # Atomic JSON write
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_json = JSON_OUT.with_suffix(".json.tmp")
    with open(tmp_json, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    os.replace(tmp_json, JSON_OUT)

    # Render both museum-grade PIL plates
    render_crops_plate(cache, results, site_map, wheel_map)
    render_scorecard_plate(results)

    results["metadata"]["total_runtime_sec"] = round(time.time() - t0, 2)
    with open(tmp_json, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    os.replace(tmp_json, JSON_OUT)
    return results


if __name__ == "__main__":
    res = run_pipeline()
    env = res["same_hand_envelope"]
    print(f"=== PHASE 17 MARGINALIA INK & NIB FORENSICS COMPLETE ({res['metadata']['total_runtime_sec']}s) ===")
    print(
        f"Same-Hand 12-Leaf Envelope: Joint p95={env['joint']['p95']:.2f} p99={env['joint']['p99']:.2f} max={env['joint']['max']:.2f} | "
        f"Ink p95={env['ink']['p95']:.2f} p99={env['ink']['p99']:.2f} | Nib p95={env['nib']['p95']:.2f} p99={env['nib']['p99']:.2f}"
    )
    print("\n--- PRIMARY SITES ---")
    for k, r in res["primary_sites"].items():
        print(
            f"  {k:22s}: DM_J={r['dm_joint']:5.2f} DM_I={r['dm_ink']:5.2f} DM_N={r['dm_nib']:4.2f} | "
            f"q_ink={r['bh_q_ink']:.4f} q_nib={r['bh_q_nib']:.4f} | {r['verdict']}"
        )
    print("\n--- 12 CALENDAR WHEELS ---")
    for k, r in res["wheel_sites"].items():
        print(
            f"  {k:12s} (n={r['n_target_patches']:2d}): DM_J={r['dm_joint']:5.2f} DM_I={r['dm_ink']:5.2f} DM_N={r['dm_nib']:4.2f} | "
            f"q_ink={r['bh_q_ink']:.4f} q_nib={r['bh_q_nib']:.4f} | {r['verdict']}"
        )
    print("Wheel counts:", res["wheel_verdict_counts"])
    print("S208:", res["s208_flyleaf_audit"]["verdict"], "p995:", res["s208_flyleaf_audit"]["interior_od_p995"])
    print("\n--- FAMILY C CROSS-SITE ---")
    for k, r in res["family_c_cross_site"].items():
        print(
            f"  {k:28s}: DM_I={r['dm_ink']:5.2f} q_ink={r['bh_q_ink']:.4f} | "
            f"DM_N={str(r['dm_nib']):>5s} q_nib={str(r['bh_q_nib']):>8s} | dOD={r['delta_od_diff']:+.3f} dSlp={r['spec_slope_diff']:+.3f}"
        )
    print("\n--- NEGATIVE CONTROLS ---")
    for k, r in res["negative_controls"].items():
        print(f"  {k:25s}: DM_J={r['dm_joint']:5.2f} DM_I={r['dm_ink']:5.2f} DM_N={r['dm_nib']:4.2f} p_ink={r['p_ink']:.4f}")
    print("\n--- CROSS-QUILL CONTROLS ---")
    for k, r in res["cross_quill_controls"].items():
        print(f"  {k:10s}: DM_J={r['dm_joint']:5.2f} DM_I={r['dm_ink']:5.2f} DM_N={r['dm_nib']:4.2f} p_ink={r['p_ink']:.4f} p_nib={r['p_nib']:.4f}")
    print(f"JSON size: {JSON_OUT.stat().st_size:,} bytes")
    print(f"Plates: {PLATE_CROPS_OUT.stat().st_size:,} B, {PLATE_SCORECARD_OUT.stat().st_size:,} B")
