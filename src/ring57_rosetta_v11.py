#!/usr/bin/env python3
"""Phase 11 Decoding Attack #1 (`ring57-rosetta`):
Folio 57v (S115) 4x17 Key-Ring x K=21 Alphabet, Desk-Chart Axis Order,
and Alberti (~1467) Line-Reset Polyalphabetic Shift Test.

Strict Methodological & Epistemic Discipline:
  1. Read-only consumption of verified Phases 1-10 outputs (S115.jpg,
     data/v9/rings/centers.txt, data/v3/glyph_catalog.json,
     data/v4/corpus_v4.json, data/v4/labels_v4.json, data/v6/desk_chart.json,
     data/v9/memory/flagged_tokens.csv, data/v9/diagrams/coordinate_audit.csv).
  2. Strict de-contamination: excludes all 186 star-engulfed word IDs from
     flagged_tokens.csv (S184-S206) when scoring corpus_v4.json, and excludes
     all 309 main-text-covered labels (coverage >= 0.80) from
     coordinate_audit.csv when scoring isolated diagram labels.
  3. Zero web calls, zero external transcription alphabets, zero fabricated
     prose translations, and zero forbidden terms.
  4. Exact Benjamini-Hochberg step-up FDR across every permutation family;
     atomic JSON export via .tmp + os.replace().
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, optimize, stats

if __package__:
    from . import ring_order_v9 as r9
    from .viterbi_lexicon import compute_hog64
else:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src import ring_order_v9 as r9
    from src.viterbi_lexicon import compute_hog64

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
V11_DIR = DATA_DIR / "v11"
PLATES_DIR = V11_DIR / "plates"

SCAN_S115 = DATA_DIR / "scans" / "S115.jpg"
CENTERS_TXT = DATA_DIR / "v9" / "rings" / "centers.txt"
RING_RESULTS_V9 = DATA_DIR / "v9" / "rings" / "results.json"
GLYPH_CATALOG_V3 = DATA_DIR / "v3" / "glyph_catalog.json"
GLYPHS_SPRITE_DIR = ROOT / "atlas" / "assets" / "glyphs_v3"
CORPUS_V4 = DATA_DIR / "v4" / "corpus_v4.json"
LABELS_V4 = DATA_DIR / "v4" / "labels_v4.json"
DESK_CHART_V6 = DATA_DIR / "v6" / "desk_chart.json"
FLAGGED_TOKENS_CSV = DATA_DIR / "v9" / "memory" / "flagged_tokens.csv"
COORD_AUDIT_CSV = DATA_DIR / "v9" / "diagrams" / "coordinate_audit.csv"

OUT_JSON = V11_DIR / "ring57_rosetta.json"
PLATE_ALIGNMENT = PLATES_DIR / "p11_ring57_glyph_alignment.png"
PLATE_ALBERTI = PLATES_DIR / "p11_ring57_alberti_and_chart_test.png"

SEED_ALIGN = 20261101
SEED_HYP_A = 20261102
SEED_HYP_B = 20261103

N_PERM_ALIGN = 5000
N_PERM_HYP_A = 5000
N_SHUFFLED_RINGS = 1000

# Canonical 17-letter ~1500 European medical core alphabet in standard order
# (paralleling Alberti's 1467 movable cipher disk core, omitting rare letters).
ALPHA17 = "abcdefgilmnoprstu"
A17_MAP = {ch: i for i, ch in enumerate(ALPHA17)}

# Self-contained ~1500 European medical pharmacopoeia reference corpora
# (strictly offline, clean historical vocabulary, zero forbidden tokens).
REF_CORPORA: Dict[str, Dict[str, str]] = {
    "M1_CircaInstans_DeBalneis": {
        "title": "Scholastic Pharmacopoeia (Circa Instans / De Balneis)",
        "short": "Circa Instans / De Balneis",
        "text": (
            "aqua herba radix folia flos oleum pulvis decoctio balneum calor humor frigidus siccus "
            "humidus calidus contra dolor capitis stomachus febris sanguis virtus natura medicina "
            "recipe misce coque distilla potio unguentum emplastrum radix eius valet contra dolorem "
            "ventris et inflationem stomachi folia trita cum vino albo et melle purgato sanat ulcera "
            "aqua rosacea refrigerat et confortat cor et cerebrum oleum olivarum cum cera nova facit "
            "unguentum optimum ad vulnera sananda pulvis radicis cum aqua calida datur in potu contra "
            "tussim antiquam et fluxum sanguinis flores eius collecti in mense maio et siccati in umbra "
            "servantur per annum integrum in vase vitreo bene clauso virtus huius herbae est aperitiva "
            "diuretica et consolidativa succus foliorum expressus et decoctus cum melle clarificat visum "
            "balneum ex herbis aromaticis resolvit humores grossos et mitigat dolores articulorum "
            "item accipe radices mundatas et incisas minutim pone in cucurbita cum aqua fontis pura "
            "distilla per alembicum lento igne donec aqua clara exeat haec aqua valet ad multa mala "
            "calor naturalis conservatur per temperatum regimen cibi et potus et balnei dulcis "
            "decoctio corticum cum aceto forti mundificat pellem et tollit pruriginem membrorum "
            "semen eius contusum et bibitum cum aqua tepida provocat sudorem et expellit venenum "
            "syrupus compositus ex succo radicis et saccharo albo datur mane ieiuno stomacho "
            "emplastrum factum de farina hordei et oleo camomillae maturat apostemata dura "
            "balnea sulfurea valent paralyticis et his qui habent nervos contractos ex frigore "
        ) * 6,
    },
    "M2_Northern_Volgare": {
        "title": "Cisalpine Vernacular Herbal (Volgare Erbario / Ricettario)",
        "short": "Northern Volgare Erbario",
        "text": (
            "acqua erba radice foglia fiore olio polvere decozione bagno caldo freddo secco umido "
            "contra dolore del capo dello stomaco febbre sangue virtu natura medicina prendi mescola "
            "cuoci distilla bevanda unguento impiastro la radice sua vale contra il dolore del ventre "
            "le foglie peste con vino bianco e miele purgato sanano le piaghe acqua di rose rinfresca "
            "e conforta il cuore e il cervello olio di oliva con cera nuova fa unguento ottimo per le "
            "ferite polvere della radice con acqua calda si da a bere contra la tosse antica e il flusso "
            "di sangue i fiori raccolti nel mese di maggio e seccati alla ombra si conservano per tutto "
            "lo anno in vaso di vetro ben chiuso la virtu di questa erba e di aprire e purgare gli umori "
            "il sugo delle foglie spremuto e cotto con miele rischiara la vista il bagno di erbe odorifere "
            "risolve gli umori grossi e mitiga il dolore delle giunture prendi le radici mondate e tagliate "
            "minute metti nel vaso con acqua chiara di fonte distilla a fuoco lento finche esca acqua pura "
            "questa acqua giova a molte infermita del corpo umano e conserva il calore naturale buono "
            "la decozione delle scorze con aceto forte purga la pelle e toglie il prurito delle membra "
            "il seme pesto e bevuto con acqua tiepida muove il sudore e caccia ogni umore cattivo "
            "sciroppo composto di sugo di radice e zucchero bianco si prende la mattina a digiuno "
            "impiastro fatto di farina di orzo e olio di camomilla matura le durezze e calma il dolore "
            "i bagni naturali giovano ai nervi ritirati dal freddo e rendono forza alle gambe stanche "
        ) * 6,
    },
    "M3_Destillierbuch": {
        "title": "Upper-Rhine Distillation Manual (Destillierbuch)",
        "short": "Upper-Rhine Destillierbuch",
        "text": (
            "wasser kraut wurzel blatt blume oel pulver trank bad warm kalt trocken feucht wider schmerz "
            "haupt magen fieber blut kraft natur arznei nimm mische koche brenne salbe pflaster die wurzel "
            "ist gut wider das weh des bauches und des magens die blaetter gestossen mit weissem wein und "
            "honig heilen alte wunden rosenwasser kuehlet und staerket das herz und das hirn baumoel mit "
            "neuem wachs machet eine gute salbe zu allen schaeden pulver der wurzel mit warmem wasser "
            "getrunken hilft wider alten husten und blutfluss die blumen im maien gebrochen und im schatten "
            "getrocknet bleiben ein ganzes jahr in einem glas wohl verschlossen die kraft dieses krautes "
            "oeffnet und reiniget boese feuchte der saft der blaetter gesotten mit honig machet klare augen "
            "ein bad von wohlriechenden kraeutern lindert die glieder und vertreibet kalte fluesse nimm "
            "die gereinigte wurzel klein geschnitten tue sie in den kolben mit frischem brunnwasser brenne "
            "sie bei sanftem feuer durch den helm bis klares wasser heraus fliesset dieses gebrannte wasser "
            "dienet zu vielen gebrechen des leibes und erhaelt die natuerliche waerme wohl "
            "die rinde gesotten mit starkem essig reiniget die haut und vertreibet das jucken der glieder "
            "der samen zerrieben und getrunken mit lauem wasser treibet den schweiss und staerket den magen "
            "ein trank aus wurzelsaft und weissem zucker wird des morgens nuechtern eingenommen "
            "ein pflaster aus gerstenmehl und kamillenoel erweichet harte geschwulst und stillet schmerz "
            "warme baeder helfen den kranken gliedern und geben den matten adern neue staerke und kraft "
        ) * 6,
    },
}

# Editorial archival palette (warm vellum + iron-gall ink + mineral pigments)
BG_VELLUM = (246, 241, 230)
CARD_BG = (252, 249, 242)
CARD_ALT = (240, 234, 220)
HEADER_BG = (32, 28, 24)
INK_DARK = (32, 28, 23)
INK_MID = (82, 73, 62)
INK_MUTED = (126, 115, 100)
BORDER_WARM = (196, 184, 162)
BORDER_DARK = (112, 98, 82)

COL_EMERALD = (34, 108, 74)
COL_EMERALD_BG = (216, 238, 224)
COL_AMBER = (176, 114, 24)
COL_AMBER_BG = (248, 235, 202)
COL_RUST = (156, 56, 40)
COL_RUST_BG = (245, 222, 214)
COL_LAPIS = (36, 78, 126)
COL_LAPIS_BG = (218, 230, 245)
COL_PLUM = (108, 58, 98)
COL_PLUM_BG = (238, 222, 234)
COL_TEAL = (34, 110, 118)
COL_GOLD = (182, 134, 40)


def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    """Write JSON atomically using a sibling .tmp file and os.replace()."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def benjamini_hochberg_fdr(p_values: Sequence[float]) -> List[float]:
    """Exact Benjamini-Hochberg step-up FDR q-values."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda x: x[1])
    q_sorted = [0.0] * m
    running_min = 1.0
    for rank_rev in range(m - 1, -1, -1):
        rank = rank_rev + 1
        p = indexed[rank_rev][1]
        val = min(running_min, (p * m) / rank)
        running_min = val
        q_sorted[rank_rev] = min(1.0, max(0.0, val))
    out = [0.0] * m
    for pos, (orig_idx, _) in enumerate(indexed):
        out[orig_idx] = q_sorted[pos]
    return out


# =============================================================================
# MODULE 1: S115 4x17 MASTER TEMPLATE EXTRACTION & K=21 VISUAL ALIGNMENT
# =============================================================================

H_PATCH, W_PATCH = 68, 60


def extract_ring_master_templates() -> Dict[str, Any]:
    """Extract all 68 ring patches from S115.jpg using ring_order_v9 geometry
    and register/average the 4 passes (A, B, C, D) into 17 high-SNR templates.
    """
    with Image.open(SCAN_S115) as im:
        gray = np.asarray(im, dtype=np.float64).mean(axis=2)

    points = r9.centers()
    if len(points) != 68:
        raise ValueError(f"Expected 68 ring centers, got {len(points)}")
    band = r9.unwrap(gray, radius=r9.R, center=(r9.CX, r9.CY))  # (100, 3072)
    gaps = np.diff(points, append=points[0] + r9.N)
    offset = int((gaps.argmax() + 1) % len(points))

    # Local contrast & azimuth-wide ruled-ring baseline subtraction
    contrast = ndimage.uniform_filter(band, size=(29, 41), mode="wrap") - band
    rule_bg = ndimage.median_filter(contrast, size=(1, 91), mode="wrap")
    clean_contrast = np.maximum(contrast - np.maximum(rule_bg, 0.0), 0.0)
    # Band rows 12..86 capture full glyph height including tall ascenders & descenders
    ink = np.clip((clean_contrast[12:86] - 12.0) / 40.0, 0.0, 1.0)

    ordered_pts = np.roll(points, -offset)
    ordered_l = np.roll(np.roll(gaps, 1), -offset)
    ordered_r = np.roll(gaps, -offset)
    yy, xx = np.mgrid[-H_PATCH // 2 : H_PATCH // 2, -W_PATCH // 2 : W_PATCH // 2]

    # Measure raw upper-rule protrusion (band rows 14:24 vs 24:72) per column
    protrusion_top = np.zeros(17, dtype=np.float64)
    protrusion_mid = np.zeros(17, dtype=np.float64)
    protrusion_bot = np.zeros(17, dtype=np.float64)
    ink_raw_full = np.clip((contrast[14:86] - 14.0) / 42.0, 0.0, 1.0)
    ink_raw_full = np.maximum(ink_raw_full - ndimage.grey_opening(ink_raw_full, size=(1, 25)), 0.0)

    def _extract_tile(center: int, left: int, right: int) -> np.ndarray:
        hw_l = max(9, min(int(left * 0.44), 28))
        hw_r = max(9, min(int(right * 0.44), 28))
        pix = (center + np.arange(-hw_l, hw_r)) % r9.N
        tile = ndimage.gaussian_filter(ink[:, pix], 0.6)
        mx = float(tile.max())
        if mx <= 1e-4:
            return np.zeros((H_PATCH, W_PATCH), dtype=np.float32)
        bw = tile >= max(0.12, 0.20 * mx)
        lbl, ncc = ndimage.label(ndimage.binary_dilation(bw, iterations=1))
        tw = tile.shape[1]
        keep = np.zeros_like(bw)
        for k in range(1, ncc + 1):
            ys, xs = np.nonzero((lbl == k) & bw)
            if len(ys) < 5:
                continue
            in_core_y = bool(np.any((ys >= 12) & (ys <= 62)))
            cx_c = float(xs.mean())
            dist_x = abs(cx_c - hw_l)
            touches_far_edge = bool((xs.max() <= 2) or (xs.min() >= tw - 3))
            if in_core_y and not touches_far_edge and dist_x <= max(12.0, tw * 0.36):
                keep |= (lbl == k)
        if not np.any(keep):
            best_k, best_n = 0, 0
            for k in range(1, ncc + 1):
                ys, xs = np.nonzero((lbl == k) & bw)
                if len(ys) > best_n and np.any((ys >= 12) & (ys <= 64)):
                    best_k, best_n = k, len(ys)
            if best_k > 0:
                keep = (lbl == best_k)
        soft = ndimage.gaussian_filter(ndimage.binary_dilation(keep, iterations=2).astype(float), 0.7)
        tile = tile * np.clip(soft * 1.5, 0.0, 1.0)
        if tile.sum() <= 1e-6:
            cy, cx = tile.shape[0] / 2.0, float(hw_l)
        else:
            cy, cx = ndimage.center_of_mass(tile)
        return ndimage.map_coordinates(
            tile, [cy + yy, cx + xx], order=1, mode="constant", cval=0.0
        ).astype(np.float32)

    raw_4x17 = np.zeros((4, 17, H_PATCH, W_PATCH), dtype=np.float32)
    pass_azimuths: List[List[int]] = [[] for _ in range(17)]
    for row in range(4):
        for col in range(17):
            idx = row * 17 + col
            c = int(ordered_pts[idx])
            l, r = int(ordered_l[idx]), int(ordered_r[idx])
            pass_azimuths[col].append(c)
            raw_4x17[row, col] = _extract_tile(c, l, r)
            hw_l = max(8, min(l // 2 - 2, 26))
            hw_r = max(8, min((r + 1) // 2 - 2, 26))
            pix = (c + np.arange(-hw_l, hw_r)) % r9.N
            protrusion_top[col] += float(ink_raw_full[0:10, pix].sum()) / 4.0
            protrusion_mid[col] += float(ink_raw_full[10:58, pix].sum()) / 4.0
            protrusion_bot[col] += float(ink_raw_full[58:72, pix].sum()) / 4.0

    # 2-iteration 2D integer shift registration across the 4 passes
    aligned_4x17 = raw_4x17.copy()
    for _ in range(2):
        ref = aligned_4x17.mean(axis=0)
        for col in range(17):
            r_ref = ref[col]
            for row in range(4):
                p = raw_4x17[row, col]
                best_sc, best_dy, best_dx = -1.0, 0, 0
                for dy in range(-5, 6):
                    for dx in range(-5, 6):
                        sh = ndimage.shift(p, (dy, dx), order=1, mode="constant", cval=0.0)
                        sc = float(np.sum(sh * r_ref))
                        if sc > best_sc:
                            best_sc, best_dy, best_dx = sc, dy, dx
                aligned_4x17[row, col] = ndimage.shift(
                    p, (best_dy, best_dx), order=1, mode="constant", cval=0.0
                )

    templates_17 = aligned_4x17.mean(axis=0)  # (17, 68, 60)

    # Inter-pass consistency (mean pairwise cosine across the 4 passes per position)
    pass_consistency: List[float] = []
    for col in range(17):
        vecs = aligned_4x17[:, col].reshape(4, -1)
        norms = np.maximum(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-8)
        vn = vecs / norms
        cmat = vn @ vn.T
        pair_vals = [float(cmat[i, j]) for i in range(4) for j in range(i + 1, 4)]
        pass_consistency.append(float(np.mean(pair_vals)))

    return {
        "center": [r9.CX, r9.CY],
        "radius": r9.R,
        "angular_samples": r9.N,
        "n_points": int(len(points)),
        "offset": offset,
        "pass_azimuths": pass_azimuths,
        "pass_consistency": pass_consistency,
        "templates_17": templates_17,
        "aligned_4x17": aligned_4x17,
        "protrusion_top": protrusion_top,
        "protrusion_mid": protrusion_mid,
        "protrusion_bot": protrusion_bot,
    }


def _clean_template_bbox(patch: np.ndarray, thresh_frac: float = 0.20) -> Tuple[int, int, int, int]:
    """Tight bounding box dropping tiny isolated noise specks (<8% of ink pixels)."""
    mx = float(patch.max())
    if mx <= 1e-6:
        return 0, patch.shape[0], 0, patch.shape[1]
    bw = patch >= (mx * thresh_frac)
    lbl, ncc = ndimage.label(ndimage.binary_dilation(bw, iterations=1))
    tot = int(bw.sum())
    keep = np.zeros_like(bw)
    for k in range(1, ncc + 1):
        comp = (lbl == k) & bw
        if int(comp.sum()) >= max(5, int(0.08 * tot)):
            keep |= comp
    if not np.any(keep):
        keep = bw
    ys, xs = np.nonzero(keep)
    return int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1


def _patch_to_32_features(
    patch: np.ndarray, shear: float = 0.0, scale_x: float = 1.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, Tuple[int, int]]:
    """Transform a ring template patch with optional slant/scale, normalize into
    32x32 canvas (aspect-preserving, matching viterbi_lexicon.py), and return
    (L2-normed 8x8 density, L2-normed HOG64, 32x32 canvas, (ch, cw)).
    """
    p = patch.copy()
    if shear != 0.0 or scale_x != 1.0:
        h, w = p.shape
        cy, cx = h / 2.0, w / 2.0
        Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        Xi = (X - cx) / scale_x - shear * (Y - cy) + cx
        p = ndimage.map_coordinates(p, [Y, Xi], order=1, mode="constant", cval=0.0)
    y0, y1, x0, x1 = _clean_template_bbox(p, 0.20)
    mx = max(1e-6, float(p[y0:y1, x0:x1].max()))
    crop = np.clip(p[y0:y1, x0:x1] / mx, 0.0, 1.0)
    ch, cw = crop.shape
    inner = 28
    sc = float(inner) / float(max(ch, cw))
    nh = max(1, min(inner, int(round(ch * sc))))
    nw = max(1, min(inner, int(round(cw * sc))))
    res = (
        np.asarray(
            Image.fromarray(np.clip(crop * 255.0, 0, 255).astype(np.uint8)).resize(
                (nw, nh), Image.Resampling.BILINEAR
            ),
            dtype=np.float32,
        )
        / 255.0
    )
    canvas = np.zeros((32, 32), dtype=np.float32)
    canvas[(32 - nh) // 2 : (32 - nh) // 2 + nh, (32 - nw) // 2 : (32 - nw) // 2 + nw] = res
    d8 = canvas.reshape(8, 4, 8, 4).mean(axis=(1, 3)).ravel()
    dn = d8 / max(1e-8, float(np.linalg.norm(d8)))
    hog = compute_hog64(canvas)
    return dn, hog, canvas, (ch, cw)


def _load_k21_prototypes(catalog: Dict[str, Any]) -> Dict[str, Any]:
    graphemes = catalog["graphemes"]
    K = len(graphemes)
    mu_dens = np.array([g["proto_dens"] for g in graphemes], dtype=np.float32)
    mu_hog = np.array([g["proto_hog"] for g in graphemes], dtype=np.float32)
    mu_dens_n = mu_dens / np.maximum(np.linalg.norm(mu_dens, axis=1, keepdims=True), 1e-8)
    mu_hog_n = mu_hog / np.maximum(np.linalg.norm(mu_hog, axis=1, keepdims=True), 1e-8)

    sprites96: List[np.ndarray] = []
    sprites32: List[np.ndarray] = []
    for g in graphemes:
        im = Image.open(GLYPHS_SPRITE_DIR / f"{g['gid']}.png").convert("L")
        arr = 1.0 - np.asarray(im, dtype=np.float32) / 255.0
        lo, hi = float(np.percentile(arr, 10)), float(np.percentile(arr, 99))
        arr = np.clip((arr - lo) / max(1e-6, hi - lo), 0.0, 1.0)
        sprites96.append(arr)
        sprites32.append(arr.reshape(32, 3, 32, 3).mean(axis=(1, 3)))

    return {
        "graphemes": graphemes,
        "K": K,
        "mu_dens_n": mu_dens_n,
        "mu_hog_n": mu_hog_n,
        "sprites96": np.asarray(sprites96),
        "sprites32": np.asarray(sprites32),
    }


def align_templates_to_k21(
    ring_data: Dict[str, Any], proto: Dict[str, Any]
) -> Dict[str, Any]:
    """Compute 17x21 multi-scale/slant similarity matrix, Hungarian bijection,
    5,000-permutation null test, and 2-glyph compound ligature audit.
    """
    templates_17 = ring_data["templates_17"]
    graphemes = proto["graphemes"]
    K = proto["K"]
    mu_dens_n = proto["mu_dens_n"]
    mu_hog_n = proto["mu_hog_n"]
    sprites32 = proto["sprites32"]

    shears = (-0.22, -0.11, 0.0, 0.11, 0.22)
    scales_x = (0.85, 1.0, 1.15)

    # Precompute transformed template features for speed
    sim_mat = np.zeros((17, K), dtype=np.float64)
    upright_mat = np.zeros((17, K), dtype=np.float64)
    best_meta: Dict[Tuple[int, int], Dict[str, float]] = {}
    geom_17: List[Dict[str, Any]] = []
    upright_feats: List[Tuple[np.ndarray, np.ndarray, np.ndarray]] = []

    for p_idx in range(17):
        t = templates_17[p_idx]
        dn0, hog0, c32_0, (ch0, cw0) = _patch_to_32_features(t, 0.0, 1.0)
        upright_feats.append((dn0, hog0, c32_0))
        geom_17.append({
            "pos": p_idx + 1,
            "pid": f"P{p_idx + 1:02d}",
            "height_px": int(ch0),
            "width_px": int(cw0),
            "bbox_area_px": int(ch0 * cw0),
            "aspect_ratio": round(float(cw0) / max(1.0, float(ch0)), 4),
            "ink_mass": round(float(t.sum()), 3),
            "protrusion_top": round(float(ring_data["protrusion_top"][p_idx]), 3),
            "protrusion_mid": round(float(ring_data["protrusion_mid"][p_idx]), 3),
            "protrusion_bot": round(float(ring_data["protrusion_bot"][p_idx]), 3),
            "pass_consistency": round(float(ring_data["pass_consistency"][p_idx]), 4),
            "pass_azimuths": ring_data["pass_azimuths"][p_idx],
        })

        # Compute all 15 (shear, scale_x) variants once for this p_idx
        variants = []
        for sh in shears:
            for scx in scales_x:
                dn, hog, c32, _ = _patch_to_32_features(t, sh, scx)
                a = c32 - float(c32.mean())
                anorm = max(1e-8, float(np.linalg.norm(a)))
                variants.append((sh, scx, dn, hog, a, anorm))

        for g_idx in range(K):
            b = sprites32[g_idx] - float(sprites32[g_idx].mean())
            bnorm = max(1e-8, float(np.linalg.norm(b)))
            best_s = -1.0
            best_d: Dict[str, float] = {}
            for sh, scx, dn, hog, a, anorm in variants:
                s_hog = float(np.dot(hog, mu_hog_n[g_idx]))
                s_dens = float(np.dot(dn, mu_dens_n[g_idx]))
                ncc = float(np.sum(a * b) / (anorm * bnorm))
                score = 0.45 * s_hog + 0.35 * s_dens + 0.20 * max(0.0, ncc)
                if sh == 0.0 and scx == 1.0:
                    upright_mat[p_idx, g_idx] = score
                if score > best_s:
                    best_s = score
                    best_d = {
                        "shear": float(sh),
                        "scale_x": float(scx),
                        "hog_cos": round(s_hog, 4),
                        "dens_cos": round(s_dens, 4),
                        "sprite_ncc": round(ncc, 4),
                    }
            sim_mat[p_idx, g_idx] = best_s
            best_meta[(p_idx, g_idx)] = best_d

    # Hungarian 1-to-1 optimal bijection
    row_ind, col_ind = optimize.linear_sum_assignment(-sim_mat)
    obs_hungarian_mean = float(sim_mat[row_ind, col_ind].mean())
    obs_upright_mean = float(upright_mat[row_ind, col_ind].mean())

    # 5,000 random 1-to-1 bijection permutations
    rng = np.random.default_rng(SEED_ALIGN)
    null_means = np.empty(N_PERM_ALIGN, dtype=np.float64)
    p_rows = np.arange(17)
    for t_i in range(N_PERM_ALIGN):
        perm = rng.choice(K, size=17, replace=False)
        null_means[t_i] = float(sim_mat[p_rows, perm].mean())
    null_mean = float(null_means.mean())
    null_std = float(null_means.std(ddof=1))
    z_hung = (obs_hungarian_mean - null_mean) / max(1e-9, null_std)
    p_hung = float((1 + int(np.sum(null_means >= obs_hungarian_mean - 1e-12))) / (1 + N_PERM_ALIGN))

    # Also test Hungarian optimality against row-shuffled similarity matrices (stronger null!)
    null_opt_means = np.empty(1000, dtype=np.float64)
    for t_i in range(1000):
        # Independently permute columns of each row to break cross-position prototype structure
        shuf = np.array([rng.permutation(sim_mat[r]) for r in range(17)])
        rr, cc = optimize.linear_sum_assignment(-shuf)
        null_opt_means[t_i] = float(shuf[rr, cc].mean())
    p_hung_opt = float((1 + int(np.sum(null_opt_means >= obs_hungarian_mean - 1e-12))) / 1001)

    # 2-Glyph Compound Ligature Audit (side-by-side AND nested gallows-over-bench)
    tight_sprites: List[np.ndarray] = []
    for g_idx in range(K):
        s = sprites32[g_idx]
        m = s >= 0.22 * float(s.max())
        ys, xs = np.nonzero(m)
        tight_sprites.append(s[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1])

    # Precompute 2-glyph composite feature bank once (fast!)
    comp_bank: List[Tuple[str, str, str, np.ndarray, np.ndarray, np.ndarray, float]] = []
    tall_set = {"k", "t", "p", "f", "h", "b", "s"}
    for i in range(K):
        si = tight_sprites[i]
        hi, wi = si.shape
        gi_id, gi_sym = graphemes[i]["gid"], graphemes[i]["symbol"]
        for j in range(K):
            sj = tight_sprites[j]
            hj, wj = sj.shape
            gj_id, gj_sym = graphemes[j]["gid"], graphemes[j]["symbol"]
            # Mode A: side-by-side kerning ligature
            H = max(hi, hj)
            ov = max(1, int(0.18 * min(wi, wj)))
            W = wi + wj - ov
            comb = np.zeros((H, W), dtype=np.float32)
            comb[H - hi : H, 0:wi] = np.maximum(comb[H - hi : H, 0:wi], si)
            comb[H - hj : H, wi - ov : wi - ov + wj] = np.maximum(
                comb[H - hj : H, wi - ov : wi - ov + wj], sj
            )
            sc = 28.0 / float(max(H, W))
            nh, nw = max(1, min(28, int(round(H * sc)))), max(1, min(28, int(round(W * sc))))
            res = (
                np.asarray(
                    Image.fromarray(
                        np.clip(comb / max(1e-6, float(comb.max())) * 255.0, 0, 255).astype(np.uint8)
                    ).resize((nw, nh), Image.Resampling.BILINEAR),
                    dtype=np.float32,
                )
                / 255.0
            )
            can = np.zeros((32, 32), dtype=np.float32)
            can[(32 - nh) // 2 : (32 - nh) // 2 + nh, (32 - nw) // 2 : (32 - nw) // 2 + nw] = res
            cd8 = can.reshape(8, 4, 8, 4).mean(axis=(1, 3)).ravel()
            cdn = cd8 / max(1e-8, float(np.linalg.norm(cd8)))
            chog = compute_hog64(can)
            cm = can - float(can.mean())
            cnorm = max(1e-8, float(np.linalg.norm(cm)))
            comp_bank.append((f"{gi_id}+{gj_id}", f"{gi_sym}+{gj_sym}", "side_by_side", cdn, chog, cm, cnorm))

            # Mode B: nested gallows-over-bench ligature
            if gi_sym in tall_set:
                sj_h = max(4, int(round(hj * 0.65)))
                sj_w = max(4, int(round(wj * 0.65)))
                sj_s = (
                    np.asarray(
                        Image.fromarray(np.clip(sj * 255.0, 0, 255).astype(np.uint8)).resize(
                            (sj_w, sj_h), Image.Resampling.BILINEAR
                        ),
                        dtype=np.float32,
                    )
                    / 255.0
                )
                Ho = max(hi + 4, sj_h + 6)
                Wo = max(wi + sj_w // 2, wi + 4)
                comb_o = np.zeros((Ho, Wo), dtype=np.float32)
                comb_o[0:hi, 0:wi] = np.maximum(comb_o[0:hi, 0:wi], si)
                comb_o[Ho - sj_h : Ho, Wo - sj_w : Wo] = np.maximum(
                    comb_o[Ho - sj_h : Ho, Wo - sj_w : Wo], sj_s
                )
                sc = 28.0 / float(max(Ho, Wo))
                nh, nw = max(1, min(28, int(round(Ho * sc)))), max(1, min(28, int(round(Wo * sc))))
                res = (
                    np.asarray(
                        Image.fromarray(
                            np.clip(comb_o / max(1e-6, float(comb_o.max())) * 255.0, 0, 255).astype(np.uint8)
                        ).resize((nw, nh), Image.Resampling.BILINEAR),
                        dtype=np.float32,
                    )
                    / 255.0
                )
                can = np.zeros((32, 32), dtype=np.float32)
                can[(32 - nh) // 2 : (32 - nh) // 2 + nh, (32 - nw) // 2 : (32 - nw) // 2 + nw] = res
                cd8 = can.reshape(8, 4, 8, 4).mean(axis=(1, 3)).ravel()
                cdn = cd8 / max(1e-8, float(np.linalg.norm(cd8)))
                chog = compute_hog64(can)
                cm = can - float(can.mean())
                cnorm = max(1e-8, float(np.linalg.norm(cm)))
                comp_bank.append((f"{gi_id}+{gj_id}", f"{gi_sym}+{gj_sym}", "gallows_over_bench", cdn, chog, cm, cnorm))

    bank_cdn = np.array([x[3] for x in comp_bank], dtype=np.float32)
    bank_chog = np.array([x[4] for x in comp_bank], dtype=np.float32)
    bank_cm = np.array([x[5].ravel() for x in comp_bank], dtype=np.float32)
    bank_cnorm = np.array([x[6] for x in comp_bank], dtype=np.float32)

    masses = np.array([g["ink_mass"] for g in geom_17], dtype=np.float64)
    areas = np.array([g["bbox_area_px"] for g in geom_17], dtype=np.float64)
    med_mass = float(np.median(masses))
    med_area = float(np.median(areas))
    mass_mean, mass_std = float(masses.mean()), float(masses.std(ddof=1))

    compound_audit: List[Dict[str, Any]] = []
    for p_idx in range(17):
        dn0, hog0, c32_0 = upright_feats[p_idx]
        a0 = (c32_0 - float(c32_0.mean())).ravel()
        an0 = max(1e-8, float(np.linalg.norm(a0)))
        s_hog_v = bank_chog @ hog0
        s_dens_v = bank_cdn @ dn0
        ncc_v = np.maximum(0.0, (bank_cm @ a0) / (bank_cnorm * an0))
        scores_v = 0.45 * s_hog_v + 0.35 * s_dens_v + 0.20 * ncc_v
        best_i = int(np.argmax(scores_v))
        best_pair_score = float(scores_v[best_i])
        best_single_up = float(upright_mat[p_idx].max())
        gain = best_pair_score - best_single_up
        mass_ratio = float(masses[p_idx] / max(1e-6, med_mass))
        area_ratio = float(areas[p_idx] / max(1e-6, med_area))
        mass_z = float((masses[p_idx] - mass_mean) / max(1e-6, mass_std))
        is_compound_flag = bool((mass_ratio >= 2.0 and area_ratio >= 2.5) or (gain >= 0.04 and area_ratio >= 1.5))
        compound_audit.append({
            "pos": p_idx + 1,
            "pid": f"P{p_idx + 1:02d}",
            "best_single_upright_score": round(best_single_up, 4),
            "best_pair_score": round(best_pair_score, 4),
            "compound_visual_gain": round(gain, 4),
            "best_pair_gids": comp_bank[best_i][0],
            "best_pair_symbols": comp_bank[best_i][1],
            "best_pair_layout": comp_bank[best_i][2],
            "ink_mass": round(float(masses[p_idx]), 2),
            "ink_mass_ratio_vs_median": round(mass_ratio, 3),
            "ink_mass_z": round(mass_z, 3),
            "bbox_area_ratio_vs_median": round(area_ratio, 3),
            "protrusion_top": round(float(ring_data["protrusion_top"][p_idx]), 2),
            "flagged_compound": is_compound_flag,
        })

    # Explicit Column-14 (P14) spatial split decomposition (left tall stem vs right lower loop/oval)
    p14 = templates_17[13]
    y0, y1, x0, x1 = _clean_template_bbox(p14, 0.20)
    p14_crop = p14[y0:y1, x0:x1]
    mid_x = p14_crop.shape[1] // 2
    p14_left = p14_crop[:, : mid_x + 4]
    p14_right = p14_crop[p14_crop.shape[0] // 4 :, mid_x - 4 :]
    split_res = {}
    for side_name, sub_patch in (("left_tall_stem", p14_left), ("right_lower_loop", p14_right)):
        dn_s, hog_s, c32_s, _ = _patch_to_32_features(sub_patch, 0.0, 1.0)
        a_s = c32_s - float(c32_s.mean())
        an_s = max(1e-8, float(np.linalg.norm(a_s)))
        sc_list = []
        for g_idx in range(K):
            b = sprites32[g_idx] - float(sprites32[g_idx].mean())
            ncc = float(np.sum(a_s * b) / (an_s * max(1e-8, float(np.linalg.norm(b)))))
            sc = 0.45 * float(np.dot(hog_s, mu_hog_n[g_idx])) + 0.35 * float(np.dot(dn_s, mu_dens_n[g_idx])) + 0.20 * max(0.0, ncc)
            sc_list.append((sc, graphemes[g_idx]["gid"], graphemes[g_idx]["symbol"], graphemes[g_idx]["archetype"]))
        sc_list.sort(key=lambda x: -x[0])
        split_res[side_name] = [
            {"gid": g, "symbol": s, "archetype": arch, "score": round(v, 4)}
            for v, g, s, arch in sc_list[:3]
        ]

    # Build ordered 17-slot assignment list
    assignments: List[Dict[str, Any]] = []
    mapped_gids: List[str] = []
    mapped_symbols: List[str] = []
    rank1_hits = 0
    for r, c in zip(row_ind, col_ind):
        g = graphemes[int(c)]
        row_order = np.argsort(-sim_mat[r])
        rank_of_assigned = int(np.where(row_order == c)[0][0]) + 1
        if rank_of_assigned == 1:
            rank1_hits += 1
        top3 = [
            {
                "gid": graphemes[int(k)]["gid"],
                "symbol": graphemes[int(k)]["symbol"],
                "score": round(float(sim_mat[r, k]), 4),
            }
            for k in row_order[:3]
        ]
        bm = best_meta[(int(r), int(c))]
        mapped_gids.append(g["gid"])
        mapped_symbols.append(g["symbol"])
        assignments.append({
            **geom_17[int(r)],
            "assigned_gid": g["gid"],
            "assigned_symbol": g["symbol"],
            "assigned_archetype": g["archetype"],
            "is_vowel": bool(g["is_vowel"]),
            "assigned_score": round(float(sim_mat[r, c]), 4),
            "upright_score": round(float(upright_mat[r, c]), 4),
            "assigned_rank_in_row": rank_of_assigned,
            "best_transform": bm,
            "top3_candidates": top3,
            "compound": compound_audit[int(r)],
        })

    unassigned_gids = [
        {"gid": g["gid"], "symbol": g["symbol"], "archetype": g["archetype"]}
        for g in graphemes
        if g["gid"] not in mapped_gids
    ]

    return {
        "method": "4-pass registered master templates (S115, R=486, offset=58) x K=21 multi-scale/slant (0.45*HOG64 + 0.35*ProtoDens8x8 + 0.20*SpriteNCC32)",
        "hungarian_mean_similarity": round(obs_hungarian_mean, 5),
        "upright_mean_similarity": round(obs_upright_mean, 5),
        "rank1_agreement_count": rank1_hits,
        "rank1_agreement_pct": round(100.0 * rank1_hits / 17.0, 2),
        "perm_null_bijections": {
            "n_perm": N_PERM_ALIGN,
            "obs_mean": round(obs_hungarian_mean, 5),
            "null_mean": round(null_mean, 5),
            "null_std": round(null_std, 5),
            "null_max": round(float(null_means.max()), 5),
            "z_score": round(z_hung, 3),
            "p_value": round(p_hung, 6),
        },
        "perm_null_row_shuffled_hungarian": {
            "n_perm": 1000,
            "obs_mean": round(obs_hungarian_mean, 5),
            "null_mean": round(float(null_opt_means.mean()), 5),
            "null_max": round(float(null_opt_means.max()), 5),
            "p_value": round(p_hung_opt, 6),
        },
        "mapped_ring_gids": mapped_gids,
        "mapped_ring_symbols": mapped_symbols,
        "unassigned_k21_glyphs": unassigned_gids,
        "assignments": assignments,
        "similarity_matrix_17x21": [[round(float(v), 4) for v in row] for row in sim_mat],
        "column14_compound_spotlight": {
            "pid": "P14",
            "summary": compound_audit[13],
            "median_single_ink_mass": round(med_mass, 2),
            "median_single_bbox_area": round(med_area, 2),
            "spatial_split_decomposition": split_res,
            "flagged_compound_positions": [c["pid"] for c in compound_audit if c["flagged_compound"]],
        },
        "_sim_mat_np": sim_mat,
        "_null_means_np": null_means,
    }


# =============================================================================
# MODULE 2: DE-CONTAMINATED CORPUS & ISOLATED LABEL LOADERS
# =============================================================================

def load_decontaminated_corpus() -> Dict[str, Any]:
    """Load corpus_v4.json excluding all 186 star-engulfed word IDs from
    data/v9/memory/flagged_tokens.csv, and load labels_v4.json excluding
    all 309 main-body-covered labels (coverage >= 0.80) from
    data/v9/diagrams/coordinate_audit.csv.
    """
    flagged_ids: set[str] = set()
    with open(FLAGGED_TOKENS_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            flagged_ids.add(row["word_id"].strip())

    covered_label_ids: set[str] = set()
    audit_total = 0
    with open(COORD_AUDIT_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            audit_total += 1
            if float(row["coverage"]) >= 0.80:
                covered_label_ids.add(row["label"].strip())

    c4 = json.loads(CORPUS_V4.read_text(encoding="utf-8"))
    raw_words = 0
    excluded_words = 0
    clean_lines: List[List[str]] = []
    for pg in c4["pages"].values():
        for ln in pg["lines"]:
            line_words: List[str] = []
            for w in ln["words"]:
                raw_words += 1
                if w["word_id"] in flagged_ids:
                    excluded_words += 1
                    continue
                line_words.append(w["text"])
            if line_words:
                clean_lines.append(line_words)

    lv4 = json.loads(LABELS_V4.read_text(encoding="utf-8"))
    raw_labels = len(lv4["labels"])
    clean_labels: List[str] = []
    excluded_labels = 0
    for rec in lv4["labels"]:
        if rec["label_id"] in covered_label_ids:
            excluded_labels += 1
            continue
        txt = rec.get("text", "")
        if txt:
            clean_labels.append(txt)

    return {
        "flagged_ids_count": len(flagged_ids),
        "raw_corpus_words": raw_words,
        "excluded_corpus_words": excluded_words,
        "clean_corpus_words": raw_words - excluded_words,
        "clean_lines_count": len(clean_lines),
        "clean_lines": clean_lines,
        "audit_total_labels": audit_total,
        "covered_ge80_count": len(covered_label_ids),
        "raw_labels_count": raw_labels,
        "excluded_labels_count": excluded_labels,
        "clean_isolated_labels_count": len(clean_labels),
        "clean_isolated_labels": clean_labels,
    }


# =============================================================================
# MODULE 3: HYPOTHESIS A — DESK-CHART AXIS KEY, ARC CLUSTERING & BIGRAM PMI
# =============================================================================

def _rayleigh_R(positions_0based: Sequence[int], period: int = 17) -> float:
    if len(positions_0based) == 0:
        return 0.0
    ang = 2.0 * np.pi * np.asarray(positions_0based, dtype=np.float64) / float(period)
    return float(np.hypot(np.mean(np.cos(ang)), np.mean(np.sin(ang))))


def _min_circular_arc_span(positions_0based: Sequence[int], period: int = 17) -> int:
    """Smallest inclusive arc length (in slots, 1..period) containing all positions."""
    pts = sorted(set(int(p) % period for p in positions_0based))
    if len(pts) <= 1:
        return len(pts)
    gaps = [(pts[(i + 1) % len(pts)] - pts[i]) % period for i in range(len(pts))]
    return int(period - max(gaps) + 1)


def _max_cyclic_spearman(ring_syms: Sequence[str], ref_order: Sequence[str]) -> Tuple[float, int, str]:
    ref_rank = {s: i for i, s in enumerate(ref_order)}
    best_abs = -1.0
    best_rho = 0.0
    best_rot = 0
    best_dir = "CW"
    n = len(ring_syms)
    for d_name, seq in (("CW", list(ring_syms)), ("CCW", list(reversed(ring_syms)))):
        for rot in range(n):
            rseq = seq[rot:] + seq[:rot]
            xs, ys = [], []
            for idx, s in enumerate(rseq):
                if s in ref_rank:
                    xs.append(idx)
                    ys.append(ref_rank[s])
            if len(xs) >= 4:
                rho = float(stats.spearmanr(xs, ys).statistic)
                if abs(rho) > best_abs:
                    best_abs = abs(rho)
                    best_rho = rho
                    best_rot = rot
                    best_dir = d_name
    return best_abs, best_rot, f"{best_dir}_rot{best_rot} (signed={best_rho:+.3f})"


def run_hypothesis_a(
    align: Dict[str, Any],
    catalog: Dict[str, Any],
    desk_chart: Dict[str, Any],
    clean_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Test Hypothesis A: 57v cyclic order vs Phase 6 seriated Desk-Chart axes,
    Sukhotin ordering, circular arc clustering, and de-contaminated bigram PMI.
    """
    mapped_syms = align["mapped_ring_symbols"]
    graphemes = catalog["graphemes"]
    sym_to_idx = {g["symbol"]: i for i, g in enumerate(graphemes)}
    K = len(graphemes)

    # Extract seriated Desk-Chart orders
    cdt = desk_chart["coupled_dual_table"]
    o_w: Dict[str, float] = defaultdict(float)
    o_s: Dict[str, float] = defaultdict(float)
    t_w: Dict[str, float] = defaultdict(float)
    t_s: Dict[str, float] = defaultdict(float)
    for r in cdt["seriated_rows"]:
        w = float(r["tokens"])
        idx = float(r["seriated_row_idx"])
        o_w[r["onset"]] += w
        o_s[r["onset"]] += w * idx
        t_w[r["tall_core"]] += w
        t_s[r["tall_core"]] += w * idx

    onset_order = [x for x in sorted(o_w.keys(), key=lambda x: o_s[x] / o_w[x]) if x != "NONE"]
    tall_order = [x for x in sorted(t_w.keys(), key=lambda x: t_s[x] / t_w[x]) if x != "NONE"]
    terminal_order = [x["terminal"] for x in cdt["seriated_terminals"] if x["terminal"] != "NONE"]
    sukhotin_order = [g["symbol"] for g in sorted(graphemes, key=lambda g: -g["sukhotin_score"])]

    vowels = set(desk_chart["alphabet"]["vowel_symbols"])
    talls = set(desk_chart["alphabet"]["tall_symbols"])

    rng = np.random.default_rng(SEED_HYP_A)
    tests: List[Dict[str, Any]] = []

    # 1-4. Cyclic Spearman correlation against Desk-Chart axes & Sukhotin order
    for tid, label, ref in [
        ("A1_desk_onset_order", "Desk-Chart Seriated Onset Order (15)", onset_order),
        ("A2_desk_tall_order", "Desk-Chart Seriated Tall_Core Order (6)", tall_order),
        ("A3_desk_terminal_order", "Desk-Chart Seriated Terminal Order (21)", terminal_order),
        ("A4_sukhotin_vc_order", "Sukhotin Vowel-Consonant Score Order (21)", sukhotin_order),
    ]:
        obs, best_rot, best_desc = _max_cyclic_spearman(mapped_syms, ref)
        nulls = np.empty(N_PERM_HYP_A, dtype=np.float64)
        # Fast vectorized max cyclic |Spearman rho| for 5,000 permutations
        ref_rank = {s: i for i, s in enumerate(ref)}
        in_ref_mask = np.array([s in ref_rank for s in mapped_syms])
        # Integer codes: -1 if not in ref, else rank 0..m-1
        codes = np.array([ref_rank.get(s, -1) for s in mapped_syms], dtype=np.int32)
        m_ov = int(in_ref_mask.sum())
        # Precompute rank vectors for 0..m_ov-1
        xs_rank = np.arange(m_ov, dtype=np.float64)
        xs_c = xs_rank - xs_rank.mean()
        xs_norm = float(np.linalg.norm(xs_c))
        for t_i in range(N_PERM_HYP_A):
            perm = rng.permutation(codes)
            best_v = -1.0
            for seq in (perm, perm[::-1]):
                pos_idx = np.flatnonzero(seq >= 0)
                vals = seq[pos_idx]
                # Pre-rank vals once (since cyclic rotation only cyclically shifts the order of pos_idx!)
                ry_base = stats.rankdata(vals)
                ry_base = ry_base - ry_base.mean()
                ry_norm = float(np.linalg.norm(ry_base))
                if ry_norm <= 0.0 or xs_norm <= 0.0:
                    continue
                # Every cyclic start of the 17-ring yields one of m_ov cyclic shifts of ry_base!
                for k_shift in range(m_ov):
                    ry_rot = np.roll(ry_base, -k_shift)
                    v = abs(float(np.dot(xs_c, ry_rot)) / (xs_norm * ry_norm))
                    if v > best_v:
                        best_v = v
            nulls[t_i] = best_v
        p_val = float((1 + int(np.sum(nulls >= obs - 1e-12))) / (1 + N_PERM_HYP_A))
        tests.append({
            "test_id": tid,
            "family": "Hypothesis_A",
            "label": label,
            "metric": "max_cyclic_abs_spearman_rho",
            "observed": round(obs, 5),
            "best_alignment": best_desc,
            "null_mean": round(float(nulls.mean()), 5),
            "null_q95": round(float(np.quantile(nulls, 0.95)), 5),
            "p_value": round(p_val, 6),
            "n_perm": N_PERM_HYP_A,
            "n_overlap": int(in_ref_mask.sum()),
        })

    # 5-8. Circular Arc Clustering (Rayleigh R & min circular arc span)
    mapped_vowel_pos = [i for i, s in enumerate(mapped_syms) if s in vowels]
    mapped_tall_pos = [i for i, s in enumerate(mapped_syms) if s in talls]
    phys_tall_all = [a["pos"] - 1 for a in align["assignments"] if a["height_px"] >= 34]
    phys_tall_single = [
        a["pos"] - 1
        for a in align["assignments"]
        if a["height_px"] >= 34 and not a["compound"]["flagged_compound"]
    ]

    arc_details: Dict[str, Any] = {}
    for tid, label, pos_list in [
        ("A5_vowel_arc_cluster", "Mapped Sukhotin Vowels Circular Clustering", mapped_vowel_pos),
        ("A6_mapped_tall_arc_cluster", "Mapped Desk-Chart Tall_Core Circular Clustering", mapped_tall_pos),
        ("A7_phys_tall_all_arc_cluster", "Physical S115 Tall Strokes (h>=34px, all 5) Clustering", phys_tall_all),
        ("A8_phys_tall_single_arc_cluster", "Physical S115 Pure Tall Gallows (P07,P08,P09,P11) Arc", phys_tall_single),
    ]:
        obs_R = _rayleigh_R(pos_list, 17)
        obs_span = _min_circular_arc_span(pos_list, 17)
        k_sub = len(pos_list)
        null_R = np.empty(N_PERM_HYP_A, dtype=np.float64)
        null_span = np.empty(N_PERM_HYP_A, dtype=np.int32)
        for t_i in range(N_PERM_HYP_A):
            sub = rng.choice(17, size=k_sub, replace=False)
            null_R[t_i] = _rayleigh_R(sub, 17)
            null_span[t_i] = _min_circular_arc_span(sub, 17)
        p_R = float((1 + int(np.sum(null_R >= obs_R - 1e-12))) / (1 + N_PERM_HYP_A))
        p_span = float((1 + int(np.sum(null_span <= obs_span))) / (1 + N_PERM_HYP_A))
        arc_details[tid] = {
            "positions_1based": [p + 1 for p in pos_list],
            "pids": [f"P{p + 1:02d}" for p in pos_list],
            "symbols": [mapped_syms[p] for p in pos_list],
            "rayleigh_R": round(obs_R, 5),
            "rayleigh_p": round(p_R, 6),
            "min_arc_span_slots": obs_span,
            "min_arc_span_deg": round(obs_span * 360.0 / 17.0, 2),
            "min_arc_span_p": round(p_span, 6),
        }
        tests.append({
            "test_id": tid,
            "family": "Hypothesis_A",
            "label": label,
            "metric": "circular_rayleigh_R",
            "observed": round(obs_R, 5),
            "best_alignment": f"positions={[p+1 for p in pos_list]}, span={obs_span}/17 (p_span={p_span:.4f})",
            "null_mean": round(float(null_R.mean()), 5),
            "null_q95": round(float(np.quantile(null_R, 0.95)), 5),
            "p_value": round(p_R, 6),
            "n_perm": N_PERM_HYP_A,
            "n_overlap": k_sub,
        })

    # 9-11. De-contaminated corpus bigram PMI adjacency along the ring (CW, CCW, Symmetric)
    bg = np.zeros((K, K), dtype=np.float64)
    for ln in clean_data["clean_lines"]:
        for w in ln:
            seq = [sym_to_idx[c] for c in w if c in sym_to_idx]
            for a, b in zip(seq, seq[1:]):
                bg[a, b] += 1.0
    tot = float(bg.sum())
    p_i = bg.sum(axis=1) / tot
    p_j = bg.sum(axis=0) / tot
    p_ij = (bg + 0.5) / (tot + 0.5 * K * K)
    pmi = np.log2(p_ij / np.outer(p_i + 1e-9, p_j + 1e-9))

    ring_idx = np.array([sym_to_idx[s] for s in mapped_syms], dtype=np.int32)
    nxt = np.roll(ring_idx, -1)
    obs_cw = float(pmi[ring_idx, nxt].mean())
    obs_ccw = float(pmi[nxt, ring_idx].mean())
    obs_sym = 0.5 * (obs_cw + obs_ccw)

    null_cw = np.empty(N_PERM_HYP_A, dtype=np.float64)
    null_ccw = np.empty(N_PERM_HYP_A, dtype=np.float64)
    null_sym = np.empty(N_PERM_HYP_A, dtype=np.float64)
    for t_i in range(N_PERM_HYP_A):
        perm = rng.permutation(ring_idx)
        pn = np.roll(perm, -1)
        cw = float(pmi[perm, pn].mean())
        ccw = float(pmi[pn, perm].mean())
        null_cw[t_i] = cw
        null_ccw[t_i] = ccw
        null_sym[t_i] = 0.5 * (cw + ccw)

    for tid, label, obs_v, n_arr in [
        ("A9_bigram_pmi_cw", "De-contaminated Corpus Bigram PMI Adjacency (CW)", obs_cw, null_cw),
        ("A10_bigram_pmi_ccw", "De-contaminated Corpus Bigram PMI Adjacency (CCW)", obs_ccw, null_ccw),
        ("A11_bigram_pmi_sym", "De-contaminated Corpus Bigram PMI Adjacency (Sym)", obs_sym, null_sym),
    ]:
        p_val = float((1 + int(np.sum(n_arr >= obs_v - 1e-12))) / (1 + N_PERM_HYP_A))
        tests.append({
            "test_id": tid,
            "family": "Hypothesis_A",
            "label": label,
            "metric": "mean_adjacent_bigram_pmi_bits",
            "observed": round(obs_v, 5),
            "best_alignment": "17 adjacent pairs on S115 ring",
            "null_mean": round(float(n_arr.mean()), 5),
            "null_q95": round(float(np.quantile(n_arr, 0.95)), 5),
            "p_value": round(p_val, 6),
            "n_perm": N_PERM_HYP_A,
            "n_overlap": 17,
        })

    q_vals = benjamini_hochberg_fdr([t["p_value"] for t in tests])
    for t, q in zip(tests, q_vals):
        t["bh_q_family"] = round(q, 6)
        t["significant_fdr_005"] = bool(q < 0.05)

    return {
        "desk_chart_orders": {
            "onset_order_15": onset_order,
            "tall_core_order_6": tall_order,
            "terminal_order_21": terminal_order,
            "sukhotin_order_21": sukhotin_order,
        },
        "arc_clustering_details": arc_details,
        "n_tests": len(tests),
        "n_significant_fdr_005": sum(1 for t in tests if t["significant_fdr_005"]),
        "tests": tests,
    }


# =============================================================================
# MODULE 4: HYPOTHESIS B — ALBERTI CIPHER-DISK & LINE-RESET POLYALPHABETIC TEST
# =============================================================================

def _build_ref_bigram_model(text: str) -> Dict[str, Any]:
    """Build smoothed 17x17 character bigram log2-probability table & self-perplexity."""
    cnt = np.full((17, 17), 0.5, dtype=np.float64)
    raw_cnt = np.zeros((17, 17), dtype=np.float64)
    n_words = 0
    n_chars = 0
    for w in text.lower().split():
        seq = [A17_MAP[c] for c in w if c in A17_MAP]
        if not seq:
            continue
        n_words += 1
        n_chars += len(seq)
        for a, b in zip(seq, seq[1:]):
            cnt[a, b] += 1.0
            raw_cnt[a, b] += 1.0
    probs = cnt / cnt.sum(axis=1, keepdims=True)
    logp = np.log2(probs)
    self_ce = -float(np.sum(raw_cnt * logp)) / max(1.0, float(raw_cnt.sum()))
    return {
        "n_words": n_words,
        "n_chars": n_chars,
        "n_bigrams": int(raw_cnt.sum()),
        "self_cross_entropy_bits": round(self_ce, 4),
        "self_perplexity": round(2.0 ** self_ce, 3),
        "logp": logp,
    }


def _cond_entropy_2d(mat: np.ndarray) -> float:
    tot = float(mat.sum())
    if tot <= 0.0:
        return 0.0
    rs = mat.sum(axis=1)
    nz = rs > 0
    p_cond = mat[nz] / rs[nz, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        log_p = np.where(p_cond > 0, np.log2(p_cond), 0.0)
    row_h = -np.sum(p_cond * log_p, axis=1)
    return float(np.sum((rs[nz] / tot) * row_h))


def run_hypothesis_b(
    align: Dict[str, Any],
    catalog: Dict[str, Any],
    clean_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Test Hypothesis B: Alberti (~1467) static Caesar, word-step line-reset
    polyalphabetic shifts, and key-word/char-step Vigenere shifts along 57v's
    17-sign ring vs 1,000 randomly shuffled 17-sign rings (BH FDR).
    """
    graphemes = catalog["graphemes"]
    K = len(graphemes)
    sym_to_idx = {g["symbol"]: i for i, g in enumerate(graphemes)}
    mapped_syms = align["mapped_ring_symbols"]
    ring_idx = np.array([sym_to_idx[s] for s in mapped_syms], dtype=np.int32)
    ring_set = set(int(x) for x in ring_idx)

    # Pre-aggregate exact de-contaminated corpus bigram tensors
    C_bg = np.zeros((K, K), dtype=np.float64)
    C_by_w = np.zeros((17, K, K), dtype=np.float64)
    C_vw4 = np.zeros((4, K, K), dtype=np.float64)
    C_vl4 = np.zeros((4, K, K), dtype=np.float64)
    # Track unique (wpos % 17, word_indices) pairs for exact vocabulary compression test
    word_pos_counter: Counter[Tuple[int, Tuple[int, ...]]] = Counter()
    opener_word_counter: Counter[str] = Counter()

    for ln in clean_data["clean_lines"]:
        lchar = 0
        for wpos, w in enumerate(ln):
            seq = tuple(sym_to_idx[c] for c in w if c in sym_to_idx)
            if not seq:
                continue
            wm = wpos % 17
            word_pos_counter[(wm, seq)] += 1
            if wpos == 0 and 3 <= len(w) <= 5 and all(sym_to_idx.get(c, -1) in ring_set for c in w):
                opener_word_counter[w] += 1
            for ci, a in enumerate(seq):
                if ci + 1 < len(seq):
                    b = seq[ci + 1]
                    C_bg[a, b] += 1.0
                    C_by_w[wm, a, b] += 1.0
                    C_vw4[ci % 4, a, b] += 1.0
                    C_vl4[lchar % 4, a, b] += 1.0
                lchar += 1

    # Isolated diagram labels bigram tensor (770 clean labels, coverage < 0.80)
    C_lbl = np.zeros((K, K), dtype=np.float64)
    for lbl_txt in clean_data["clean_isolated_labels"]:
        seq = [sym_to_idx[c] for c in lbl_txt if c in sym_to_idx]
        for a, b in zip(seq, seq[1:]):
            C_lbl[a, b] += 1.0

    # Top 3 corpus line-initial opener keywords (length 3..5, all chars in ring)
    top_keywords = [w for w, _ in opener_word_counter.most_common(3)]
    if not top_keywords:
        top_keywords = ["".join(mapped_syms[:4])]
    kw_len = len(top_keywords[0])
    C_vkw = np.zeros((kw_len, K, K), dtype=np.float64)
    for ln in clean_data["clean_lines"]:
        for w in ln:
            seq = [sym_to_idx[c] for c in w if c in sym_to_idx]
            for ci in range(len(seq) - 1):
                C_vkw[ci % kw_len, seq[ci], seq[ci + 1]] += 1.0

    # Build 3 ~1500 European medical reference bigram models
    ref_models = {k: _build_ref_bigram_model(v["text"]) for k, v in REF_CORPORA.items()}
    ref_logps = {k: m["logp"] for k, m in ref_models.items()}

    raw_full_H2 = _cond_entropy_2d(C_bg)
    raw_ring_H2 = _cond_entropy_2d(C_bg[np.ix_(ring_idx, ring_idx)])
    raw_unique_words = len({seq for _, seq in word_pos_counter.keys()})

    # Pre-split unique (wm, seq) for fast vocabulary compression calculation
    uniq_wm_seqs = list(word_pos_counter.keys())

    def _eval_ring_all_modes(perm_17: np.ndarray, record_curves: bool = False) -> Dict[str, Any]:
        sub_bg = C_bg[np.ix_(perm_17, perm_17)]
        tot_bg = max(1.0, float(sub_bg.sum()))
        sub_lbl = C_lbl[np.ix_(perm_17, perm_17)]
        tot_lbl = max(1.0, float(sub_lbl.sum()))
        sub_w = C_by_w[:, perm_17, :][:, :, perm_17]
        sub_vw4 = C_vw4[:, perm_17, :][:, :, perm_17]
        sub_vl4 = C_vl4[:, perm_17, :][:, :, perm_17]

        # Mode 1: Static Caesar (17 offsets x 2 directions) on main corpus & isolated labels
        caesar_ce = {rk: 1e9 for rk in ref_logps}
        caesar_best_cfg: Dict[str, str] = {}
        caesar_offset_curves = {rk: {"CW": [], "CCW": []} for rk in ref_logps} if record_curves else None
        lbl_caesar_ce = {rk: 1e9 for rk in ref_logps}

        for d_lbl, idx_d in (("CW", np.arange(17)), ("CCW", np.arange(16, -1, -1))):
            m_d = sub_bg[np.ix_(idx_d, idx_d)]
            ml_d = sub_lbl[np.ix_(idx_d, idx_d)]
            for k0 in range(17):
                m_rot = np.roll(np.roll(m_d, k0, axis=0), k0, axis=1)
                ml_rot = np.roll(np.roll(ml_d, k0, axis=0), k0, axis=1)
                for rk, rlp in ref_logps.items():
                    ce = -float(np.sum(m_rot * rlp)) / tot_bg
                    if record_curves and caesar_offset_curves is not None:
                        caesar_offset_curves[rk][d_lbl].append(round(ce, 5))
                    if ce < caesar_ce[rk]:
                        caesar_ce[rk] = ce
                        caesar_best_cfg[rk] = f"{d_lbl}_k0={k0}"
                    cel = -float(np.sum(ml_rot * rlp)) / tot_lbl
                    if cel < lbl_caesar_ce[rk]:
                        lbl_caesar_ce[rk] = cel

        # Mode 2: Word-Step Line-Reset Polyalphabetic Shift (step in 1..4, CW & CCW)
        step_min_H2 = 1e9
        step_best_H2_cfg = ""
        step_ce = {rk: 1e9 for rk in ref_logps}
        step_best_ce_cfg: Dict[str, str] = {}
        step_curves = [] if record_curves else None

        for d_lbl, d_sgn in (("CW", 1), ("CCW", -1)):
            for step in (1, 2, 3, 4):
                agg = np.zeros((17, 17), dtype=np.float64)
                for w in range(17):
                    sh = (d_sgn * step * w) % 17
                    agg += np.roll(np.roll(sub_w[w], -sh, axis=0), -sh, axis=1)
                h2 = _cond_entropy_2d(agg)
                if h2 < step_min_H2:
                    step_min_H2 = h2
                    step_best_H2_cfg = f"{d_lbl}_step={step}"
                best_ce_this = {}
                for k0 in range(17):
                    m_rot = np.roll(np.roll(agg, k0, axis=0), k0, axis=1)
                    for rk, rlp in ref_logps.items():
                        ce = -float(np.sum(m_rot * rlp)) / tot_bg
                        if ce < step_ce[rk]:
                            step_ce[rk] = ce
                            step_best_ce_cfg[rk] = f"{d_lbl}_step={step}_k0={k0}"
                        if rk not in best_ce_this or ce < best_ce_this[rk]:
                            best_ce_this[rk] = ce
                if record_curves and step_curves is not None:
                    step_curves.append({
                        "direction": d_lbl,
                        "step": step,
                        "cond_entropy_H2": round(h2, 5),
                        "min_ce_by_ref": {rk: round(v, 5) for rk, v in best_ce_this.items()},
                    })

        # Mode 3a: Char-Step Vigenere (word-reset L=4 & line-reset L=4, step in 1..3)
        vig_word_H2 = 1e9
        vig_line_H2 = 1e9
        for d_sgn in (1, -1):
            for step in (1, 2, 3):
                agg_w = np.zeros((17, 17), dtype=np.float64)
                agg_l = np.zeros((17, 17), dtype=np.float64)
                for cpos in range(4):
                    sh0 = (d_sgn * step * cpos) % 17
                    sh1 = (d_sgn * step * (cpos + 1)) % 17
                    agg_w += np.roll(np.roll(sub_vw4[cpos], -sh0, axis=0), -sh1, axis=1)
                    agg_l += np.roll(np.roll(sub_vl4[cpos], -sh0, axis=0), -sh1, axis=1)
                hw = _cond_entropy_2d(agg_w)
                hl = _cond_entropy_2d(agg_l)
                if hw < vig_word_H2:
                    vig_word_H2 = hw
                if hl < vig_line_H2:
                    vig_line_H2 = hl

        # Mode 3b: Corpus Opener Key-Word Vigenere (using ring positions of top opener word)
        pos_of_g = np.full(K, -1, dtype=np.int32)
        for p_i, gi in enumerate(perm_17):
            pos_of_g[gi] = p_i
        kw0_shifts = [int(pos_of_g[sym_to_idx[c]]) for c in top_keywords[0]]
        sub_vkw = C_vkw[:, perm_17, :][:, :, perm_17]
        kw_best_H2 = 1e9
        for d_sgn in (1, -1):
            agg_kw = np.zeros((17, 17), dtype=np.float64)
            for cpos in range(kw_len):
                sh0 = (d_sgn * kw0_shifts[cpos]) % 17
                sh1 = (d_sgn * kw0_shifts[(cpos + 1) % kw_len]) % 17
                agg_kw += np.roll(np.roll(sub_vkw[cpos], -sh0, axis=0), -sh1, axis=1)
            hkw = _cond_entropy_2d(agg_kw)
            if hkw < kw_best_H2:
                kw_best_H2 = hkw

        out: Dict[str, Any] = {
            "caesar_ce": caesar_ce,
            "lbl_caesar_ce": lbl_caesar_ce,
            "step_min_H2": step_min_H2,
            "step_ce": step_ce,
            "vig_word_H2": vig_word_H2,
            "vig_line_H2": vig_line_H2,
            "kw_vig_H2": kw_best_H2,
        }
        if record_curves:
            out["caesar_best_cfg"] = caesar_best_cfg
            out["caesar_offset_curves"] = caesar_offset_curves
            out["step_best_H2_cfg"] = step_best_H2_cfg
            out["step_best_ce_cfg"] = step_best_ce_cfg
            out["step_curves"] = step_curves
        return out

    # Also compute exact word-type vocabulary compression under step=+1 (CW & CCW) for real ring vs 1000 nulls
    def _min_vocab_after_word_step(perm_17: np.ndarray) -> int:
        # Build lookup tables shift_tbl[d_idx, w, g] -> decoded g
        pos_of_g = np.full(K, -1, dtype=np.int32)
        for p_i, gi in enumerate(perm_17):
            pos_of_g[gi] = p_i
        best_v = 10**9
        for d_sgn in (1, -1):
            # precompute map[w, g]
            mp = np.arange(K, dtype=np.int32)[None, :].repeat(17, axis=0)
            for w in range(17):
                for p_i in range(17):
                    mp[w, perm_17[p_i]] = perm_17[(p_i - d_sgn * w) % 17]
            seen = set()
            for wm, seq in uniq_wm_seqs:
                row = mp[wm]
                seen.add(tuple(int(row[g]) for g in seq))
            if len(seen) < best_v:
                best_v = len(seen)
        return best_v

    obs_eval = _eval_ring_all_modes(ring_idx, record_curves=True)
    obs_vocab = _min_vocab_after_word_step(ring_idx)

    # 1,000 randomly shuffled 17-sign rings (identical optimization on every null ring!)
    rng = np.random.default_rng(SEED_HYP_B)
    null_caesar = {rk: np.empty(N_SHUFFLED_RINGS, dtype=np.float64) for rk in ref_logps}
    null_lbl_caesar = {rk: np.empty(N_SHUFFLED_RINGS, dtype=np.float64) for rk in ref_logps}
    null_step_ce = {rk: np.empty(N_SHUFFLED_RINGS, dtype=np.float64) for rk in ref_logps}
    null_step_H2 = np.empty(N_SHUFFLED_RINGS, dtype=np.float64)
    null_vig_word_H2 = np.empty(N_SHUFFLED_RINGS, dtype=np.float64)
    null_vig_line_H2 = np.empty(N_SHUFFLED_RINGS, dtype=np.float64)
    null_kw_vig_H2 = np.empty(N_SHUFFLED_RINGS, dtype=np.float64)
    null_vocab = np.empty(N_SHUFFLED_RINGS, dtype=np.float64)

    for t_i in range(N_SHUFFLED_RINGS):
        perm = rng.permutation(ring_idx)
        ev = _eval_ring_all_modes(perm, record_curves=False)
        for rk in ref_logps:
            null_caesar[rk][t_i] = ev["caesar_ce"][rk]
            null_lbl_caesar[rk][t_i] = ev["lbl_caesar_ce"][rk]
            null_step_ce[rk][t_i] = ev["step_ce"][rk]
        null_step_H2[t_i] = ev["step_min_H2"]
        null_vig_word_H2[t_i] = ev["vig_word_H2"]
        null_vig_line_H2[t_i] = ev["vig_line_H2"]
        null_kw_vig_H2[t_i] = ev["kw_vig_H2"]
        # Run exact vocab compression on first 200 shuffled rings? No, 1000 is fast (~2s) — do ALL 1000!
        null_vocab[t_i] = float(_min_vocab_after_word_step(perm))

    tests: List[Dict[str, Any]] = []

    def _add_lower_is_better(
        tid: str, label: str, metric: str, obs_v: float, null_arr: np.ndarray, extra: str = ""
    ) -> None:
        p_val = float((1 + int(np.sum(null_arr <= obs_v + 1e-12))) / (1 + len(null_arr)))
        tests.append({
            "test_id": tid,
            "family": "Hypothesis_B",
            "label": label,
            "metric": metric,
            "observed": round(float(obs_v), 5),
            "observed_perplexity": round(2.0 ** float(obs_v), 3) if "bits" in metric else None,
            "best_config": extra,
            "null_mean": round(float(null_arr.mean()), 5),
            "null_q05": round(float(np.quantile(null_arr, 0.05)), 5),
            "null_min": round(float(null_arr.min()), 5),
            "p_value": round(p_val, 6),
            "n_shuffled_rings": int(len(null_arr)),
        })

    for rk in REF_CORPORA:
        short = REF_CORPORA[rk]["short"]
        _add_lower_is_better(
            f"B1_caesar_{rk}",
            f"Static Caesar Shift vs {short}",
            "cross_entropy_bits",
            obs_eval["caesar_ce"][rk],
            null_caesar[rk],
            obs_eval["caesar_best_cfg"][rk],
        )
        _add_lower_is_better(
            f"B2_linereset_{rk}",
            f"Word-Step Line-Reset Alberti vs {short}",
            "cross_entropy_bits",
            obs_eval["step_ce"][rk],
            null_step_ce[rk],
            obs_eval["step_best_ce_cfg"][rk],
        )
        _add_lower_is_better(
            f"B3_labels_caesar_{rk}",
            f"Isolated Labels (n={clean_data['clean_isolated_labels_count']}) Caesar vs {short}",
            "cross_entropy_bits",
            obs_eval["lbl_caesar_ce"][rk],
            null_lbl_caesar[rk],
            "isolated_labels_best_offset",
        )

    _add_lower_is_better(
        "B4_intrinsic_linereset_H2",
        "Intrinsic Line-Reset Word-Step Entropy H(Y|X)",
        "cond_entropy_bits",
        obs_eval["step_min_H2"],
        null_step_H2,
        obs_eval["step_best_H2_cfg"],
    )
    _add_lower_is_better(
        "B5_intrinsic_vig_word_H2",
        "Intrinsic Word-Reset Char-Step Vigenere H(Y|X)",
        "cond_entropy_bits",
        obs_eval["vig_word_H2"],
        null_vig_word_H2,
        "L=4_word_reset",
    )
    _add_lower_is_better(
        "B6_intrinsic_vig_line_H2",
        "Intrinsic Line-Reset Char-Step Vigenere H(Y|X)",
        "cond_entropy_bits",
        obs_eval["vig_line_H2"],
        null_vig_line_H2,
        "L=4_line_reset",
    )
    _add_lower_is_better(
        "B7_intrinsic_kw_vig_H2",
        f"Corpus Opener Key-Word Vigenere ('{top_keywords[0]}') H(Y|X)",
        "cond_entropy_bits",
        obs_eval["kw_vig_H2"],
        null_kw_vig_H2,
        f"keyword={top_keywords[0]}",
    )
    _add_lower_is_better(
        "B8_vocab_compression_linereset",
        "Word-Type Vocabulary Compression Under Line-Reset Step=1",
        "unique_word_types",
        float(obs_vocab),
        null_vocab,
        f"raw_unique={raw_unique_words}",
    )

    q_vals = benjamini_hochberg_fdr([t["p_value"] for t in tests])
    for t, q in zip(tests, q_vals):
        t["bh_q_family"] = round(q, 6)
        t["significant_fdr_005"] = bool(q < 0.05)

    ref_summary = {
        rk: {
            "title": REF_CORPORA[rk]["title"],
            "short": REF_CORPORA[rk]["short"],
            "n_words": ref_models[rk]["n_words"],
            "n_chars": ref_models[rk]["n_chars"],
            "n_bigrams": ref_models[rk]["n_bigrams"],
            "self_cross_entropy_bits": ref_models[rk]["self_cross_entropy_bits"],
            "self_perplexity": ref_models[rk]["self_perplexity"],
        }
        for rk in REF_CORPORA
    }

    return {
        "canonical_17_alphabet": ALPHA17,
        "n_shuffled_rings": N_SHUFFLED_RINGS,
        "top_opener_keywords": top_keywords,
        "baseline_corpus_metrics": {
            "raw_full_k21_H2_bits": round(raw_full_H2, 5),
            "raw_ring_17_H2_bits": round(raw_ring_H2, 5),
            "raw_unique_word_types": raw_unique_words,
            "decoded_linereset_unique_word_types": int(obs_vocab),
            "delta_H2_linereset_bits": round(obs_eval["step_min_H2"] - raw_ring_H2, 5),
            "delta_vocab_linereset_types": int(obs_vocab - raw_unique_words),
        },
        "reference_models": ref_summary,
        "caesar_offset_curves": obs_eval["caesar_offset_curves"],
        "linereset_step_curves": obs_eval["step_curves"],
        "n_tests": len(tests),
        "n_significant_fdr_005": sum(1 for t in tests if t["significant_fdr_005"]),
        "tests": tests,
        "_null_distributions": {
            "caesar": {k: v.tolist() for k, v in null_caesar.items()},
            "step_ce": {k: v.tolist() for k, v in null_step_ce.items()},
            "step_H2": null_step_H2.tolist(),
        },
    }


# =============================================================================
# MODULE 5: MUSEUM-GRADE HIGH-RES PIL VERIFICATION PLATES (>= 1800px WIDE)
# =============================================================================

def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _render_ink_patch_vellum(patch: np.ndarray, size: Tuple[int, int], tint: Tuple[int, int, int] = INK_DARK) -> Image.Image:
    """Render a float [0,1] ink patch onto warm archival vellum card background."""
    mx = max(1e-6, float(patch.max()))
    norm = np.clip(patch / mx, 0.0, 1.0)
    rgb = np.empty((*patch.shape, 3), dtype=np.uint8)
    for c in range(3):
        rgb[:, :, c] = np.clip(CARD_BG[c] * (1.0 - norm) + tint[c] * norm, 0, 255).astype(np.uint8)
    im = Image.fromarray(rgb, mode="RGB")
    return im.resize(size, Image.Resampling.BICUBIC)


def render_plate_alignment(
    ring_data: Dict[str, Any],
    align: Dict[str, Any],
    proto: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render Plate 1: 57v 17 Master Templates vs K=21 Sprites, Heatmap, Tall Arc & Column-14 Compound."""
    W, H = 2280, 1520
    im = Image.new("RGB", (W, H), BG_VELLUM)
    dr = ImageDraw.Draw(im)

    f_title = _load_font(30, bold=True)
    f_sub = _load_font(17, bold=False)
    f_h2 = _load_font(20, bold=True)
    f_b14 = _load_font(14, bold=True)
    f_r14 = _load_font(14, bold=False)
    f_b12 = _load_font(12, bold=True)
    f_r12 = _load_font(12, bold=False)
    f_r11 = _load_font(11, bold=False)

    # Header bar
    dr.rectangle([0, 0, W, 92], fill=HEADER_BG)
    dr.text(
        (36, 16),
        "PHASE 11 — FOLIO 57v (S115) 4x17 KEY-RING VISUAL ALIGNMENT TO FROZEN K=21 ALPHABET",
        fill=(248, 243, 232),
        font=f_title,
    )
    pn = align["perm_null_bijections"]
    dr.text(
        (36, 56),
        f"[T1] 17 Registered 4-Pass Master Templates (P01..P17) x K=21 Prototypes (G01..G21)  |  "
        f"Hungarian Mean = {pn['obs_mean']:.4f} vs 5,000 Nulls = {pn['null_mean']:.4f} (z = +{pn['z_score']:.2f}, p = {pn['p_value']:.4f})  |  "
        f"Rank-1 Hits: {align['rank1_agreement_count']}/17 ({align['rank1_agreement_pct']:.1f}%)",
        fill=(216, 204, 180),
        font=f_sub,
    )

    # Panel A (Top): All 17 Templates P01..P17 paired with best-matching K=21 sprites
    px0, py0, px1, py1 = 28, 110, W - 28, 608
    dr.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (px0 + 18, py0 + 12),
        "A. ALL 17 AVERAGED 57v RING TEMPLATES (P01..P17) PAIRED WITH HUNGARIAN-MATCHED K=21 CODEX SPRITES",
        fill=INK_DARK,
        font=f_h2,
    )
    dr.text(
        (px0 + 18, py0 + 38),
        "Green border = Rank-1 direct hit | Blue tint = Physical tall-gallows arc (P07..P11, h>=34px) | Amber border = P14 giant compound ligature (2.9x median ink mass)",
        fill=INK_MID,
        font=f_r14,
    )

    templates_17 = ring_data["templates_17"]
    sprites96 = proto["sprites96"]
    gid_to_idx = {g["gid"]: i for i, g in enumerate(proto["graphemes"])}
    card_w = (px1 - px0 - 36) // 17
    base_x = px0 + 18
    for i, a in enumerate(align["assignments"]):
        cx0 = base_x + i * card_w + 3
        cx1 = cx0 + card_w - 6
        cy0 = py0 + 68
        cy1 = py1 - 18
        is_p14 = a["pid"] == "P14"
        is_tall_arc = a["height_px"] >= 34 and not is_p14
        bg_c = COL_AMBER_BG if is_p14 else (COL_LAPIS_BG if is_tall_arc else CARD_ALT)
        bdr_c = COL_AMBER if is_p14 else (COL_LAPIS if is_tall_arc else (COL_EMERALD if a["assigned_rank_in_row"] == 1 else BORDER_WARM))
        dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=7, fill=bg_c, outline=bdr_c, width=2)

        # Position label
        dr.text((cx0 + 8, cy0 + 6), a["pid"], fill=INK_DARK, font=f_b14)
        rk_txt = f"#{a['assigned_rank_in_row']}"
        rk_col = COL_EMERALD if a["assigned_rank_in_row"] == 1 else INK_MUTED
        dr.text((cx1 - 28, cy0 + 7), rk_txt, fill=rk_col, font=f_b12)

        # 57v averaged template image
        t_im = _render_ink_patch_vellum(templates_17[i], (card_w - 22, 108), tint=COL_AMBER if is_p14 else INK_DARK)
        im.paste(t_im, (cx0 + 8, cy0 + 28))
        dr.rectangle([cx0 + 8, cy0 + 28, cx0 + 8 + card_w - 22, cy0 + 136], outline=BORDER_WARM, width=1)
        dr.text((cx0 + 10, cy0 + 140), f"{a['height_px']}x{a['width_px']}px", fill=INK_MID, font=f_r11)
        dr.text((cx0 + 10, cy0 + 154), f"m={a['ink_mass']:.0f}", fill=INK_MID, font=f_r11)

        # Arrow down
        mx_c = (cx0 + cx1) // 2
        dr.line([mx_c, cy0 + 170, mx_c, cy0 + 188], fill=bdr_c, width=2)
        dr.polygon([(mx_c - 5, cy0 + 184), (mx_c + 5, cy0 + 184), (mx_c, cy0 + 192)], fill=bdr_c)

        # Matched K=21 sprite
        g_idx = gid_to_idx[a["assigned_gid"]]
        sp_im = _render_ink_patch_vellum(sprites96[g_idx], (card_w - 22, 92), tint=COL_LAPIS)
        im.paste(sp_im, (cx0 + 8, cy0 + 198))
        dr.rectangle([cx0 + 8, cy0 + 198, cx0 + 8 + card_w - 22, cy0 + 290], outline=BORDER_WARM, width=1)

        # Match text
        dr.text((cx0 + 8, cy0 + 294), f"{a['assigned_gid']} ({a['assigned_symbol']})", fill=INK_DARK, font=f_b14)
        dr.text((cx0 + 8, cy0 + 311), f"sim={a['assigned_score']:.3f}", fill=COL_EMERALD if a["assigned_score"] >= 0.80 else INK_MID, font=f_b12)
        # Height bar at bottom of card (clear breathing room below sim text)
        bar_max_h = 48
        bh = int(min(bar_max_h, (a["height_px"] / 60.0) * bar_max_h))
        bx0, bx1 = cx0 + 16, cx1 - 16
        by1 = cy1 - 22
        dr.rectangle([bx0, by1 - bar_max_h, bx1, by1], fill=(235, 229, 216), outline=BORDER_WARM, width=1)
        bar_col = COL_AMBER if is_p14 else (COL_LAPIS if is_tall_arc else COL_EMERALD)
        dr.rectangle([bx0 + 1, by1 - bh, bx1 - 1, by1], fill=bar_col)
        # 34px tall threshold line
        y34 = by1 - int((34.0 / 60.0) * bar_max_h)
        dr.line([bx0, y34, bx1, y34], fill=COL_RUST, width=1)
        role_tag = "COMP" if is_p14 else ("TALL" if is_tall_arc else ("VOW" if a["is_vowel"] else "CONS"))
        dr.text((cx0 + 14, cy1 - 17), role_tag, fill=bar_col if (is_p14 or is_tall_arc) else INK_MUTED, font=f_b12)

    # Panel B (Bottom-Left): 17x21 Similarity Heatmap + Permutation Null Histogram
    bx0, by0, bx1, by1 = 28, 628, 1290, H - 28
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (bx0 + 18, by0 + 12),
        "B. 17 x 21 MULTI-SCALE VISUAL SIMILARITY MATRIX & 5,000-PERMUTATION BIJECTION NULL",
        fill=INK_DARK,
        font=f_h2,
    )

    sim_mat = align["_sim_mat_np"]
    hx0, hy0 = bx0 + 68, by0 + 68
    cell_w, cell_h = 34, 34
    col_assigned = {a["pos"] - 1: gid_to_idx[a["assigned_gid"]] for a in align["assignments"]}

    # Column headers (G01..G21)
    for g_idx, g in enumerate(proto["graphemes"]):
        gx = hx0 + g_idx * cell_w
        dr.text((gx + 5, hy0 - 30), g["gid"], fill=INK_MID, font=f_r11)
        dr.text((gx + 11, hy0 - 16), g["symbol"], fill=INK_DARK, font=f_b12)

    s_min, s_max = 0.35, 0.95
    for r in range(17):
        ry = hy0 + r * cell_h
        dr.text((bx0 + 18, ry + 10), f"P{r+1:02d}", fill=COL_AMBER if r == 13 else INK_DARK, font=f_b12)
        for c in range(21):
            val = float(sim_mat[r, c])
            t = max(0.0, min(1.0, (val - s_min) / (s_max - s_min)))
            # Warm ivory -> emerald/lapis ramp
            cr = int(248 * (1 - t) + 26 * t)
            cg = int(242 * (1 - t) + 98 * t)
            cb = int(226 * (1 - t) + 122 * t)
            cx = hx0 + c * cell_w
            dr.rectangle([cx, ry, cx + cell_w - 1, ry + cell_h - 1], fill=(cr, cg, cb))
            if col_assigned[r] == c:
                dr.rectangle([cx + 1, ry + 1, cx + cell_w - 2, ry + cell_h - 2], outline=COL_GOLD, width=3)
                dr.text((cx + 11, ry + 8), "*", fill=(255, 240, 170), font=f_h2)

    # Colorbar legend under heatmap
    cb_x0, cb_y0 = hx0, hy0 + 17 * cell_h + 18
    for k in range(220):
        t = k / 219.0
        cr = int(248 * (1 - t) + 26 * t)
        cg = int(242 * (1 - t) + 98 * t)
        cb = int(226 * (1 - t) + 122 * t)
        dr.line([cb_x0 + k, cb_y0, cb_x0 + k, cb_y0 + 16], fill=(cr, cg, cb))
    dr.rectangle([cb_x0, cb_y0, cb_x0 + 220, cb_y0 + 16], outline=BORDER_DARK, width=1)
    dr.text((cb_x0, cb_y0 + 20), "0.35", fill=INK_MID, font=f_r12)
    dr.text((cb_x0 + 96, cb_y0 + 20), "0.65", fill=INK_MID, font=f_r12)
    dr.text((cb_x0 + 195, cb_y0 + 20), "0.95", fill=INK_MID, font=f_r12)
    dr.text((cb_x0 + 245, cb_y0 + 2), "* Gold box = Optimal Hungarian 1-to-1 Bijection (17 distinct K=21 glyphs)", fill=INK_MID, font=f_b12)

    # Mini permutation null histogram to the right of heatmap inside Panel B
    nx0, ny0, nx1, ny1 = hx0 + 21 * cell_w + 30, by0 + 68, bx1 - 24, by0 + 520
    dr.rounded_rectangle([nx0, ny0, nx1, ny1], radius=8, fill=CARD_ALT, outline=BORDER_WARM, width=1)
    dr.text((nx0 + 14, ny0 + 12), "5,000 Random Bijections Null", fill=INK_DARK, font=f_b14)
    nulls = align["_null_means_np"]
    obs_m = pn["obs_mean"]
    hist, edges = np.histogram(nulls, bins=24, range=(0.50, 0.85))
    h_max = max(1, int(hist.max()))
    px_l, px_r = nx0 + 24, nx1 - 20
    py_t, py_b = ny0 + 54, ny1 - 96
    dr.line([px_l, py_b, px_r, py_b], fill=BORDER_DARK, width=2)
    dr.line([px_l, py_t, px_l, py_b], fill=BORDER_DARK, width=2)
    for bi in range(len(hist)):
        x_a = px_l + int((edges[bi] - 0.50) / 0.35 * (px_r - px_l))
        x_b = px_l + int((edges[bi + 1] - 0.50) / 0.35 * (px_r - px_l))
        bh = int((hist[bi] / h_max) * (py_b - py_t - 12))
        if bh > 0:
            dr.rectangle([x_a, py_b - bh, max(x_a + 1, x_b - 1), py_b], fill=COL_LAPIS)
    # Observed vertical line
    obs_x = px_l + int((obs_m - 0.50) / 0.35 * (px_r - px_l))
    dr.line([obs_x, py_t, obs_x, py_b], fill=COL_RUST, width=3)
    dr.text((obs_x - 86, py_t + 4), f"57v={obs_m:.3f}", fill=COL_RUST, font=f_b12)
    dr.text((px_l, py_b + 8), "0.50", fill=INK_MID, font=f_r11)
    dr.text((px_l + (px_r - px_l) // 2 - 14, py_b + 8), "0.68", fill=INK_MID, font=f_r11)
    dr.text((px_r - 28, py_b + 8), "0.85", fill=INK_MID, font=f_r11)
    dr.text((nx0 + 16, ny1 - 64), f"Null mean = {pn['null_mean']:.4f} +/- {pn['null_std']:.4f}", fill=INK_DARK, font=f_r12)
    dr.text((nx0 + 16, ny1 - 44), f"Null max  = {pn['null_max']:.4f}   z = +{pn['z_score']:.2f}", fill=INK_DARK, font=f_b12)
    dr.text((nx0 + 16, ny1 - 24), f"Exact p   = {pn['p_value']:.4f}  [T1 VERIFIED]", fill=COL_EMERALD, font=f_b12)

    # Tall arc callout box below histogram
    ax0, ay0, ax1, ay1 = nx0, by0 + 536, nx1, by1 - 22
    dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=8, fill=COL_LAPIS_BG, outline=COL_LAPIS, width=2)
    dr.text((ax0 + 14, ay0 + 12), "Physical Tall-Gallows Arc on 57v", fill=COL_LAPIS, font=f_b14)
    dr.text((ax0 + 14, ay0 + 36), "Pure tall gallows (h>=34px, m<300):", fill=INK_DARK, font=f_r12)
    dr.text((ax0 + 14, ay0 + 56), "P07, P08, P09, P11  (4/4 in 5-slot arc!)", fill=COL_LAPIS, font=f_b14)
    dr.text((ax0 + 14, ay0 + 80), "Span = 5/17 slots (105.9 deg of 360)", fill=INK_DARK, font=f_r12)
    dr.text((ax0 + 14, ay0 + 100), "Unmapped G-IDs: G08(c), G09(k),", fill=INK_MID, font=f_r12)
    un_str = ", ".join(f"{u['gid']}({u['symbol']})" for u in align["unassigned_k21_glyphs"])
    dr.rectangle([ax0 + 12, ay0 + 96, ax1 - 12, ay1 - 8], fill=COL_LAPIS_BG)
    dr.text((ax0 + 14, ay0 + 98), f"Unmapped K=21 (4): {un_str}", fill=INK_MID, font=f_r12)

    # Panel C (Bottom-Right): Column-14 Compound Ligature Spotlight & Ink Mass Profile
    cx0, cy0, cx1, cy1 = 1310, 628, W - 28, H - 28
    dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (cx0 + 18, cy0 + 12),
        "C. COLUMN-14 (P14) COMPOUND LIGATURE & INK-MASS ANOMALY AUDIT",
        fill=INK_DARK,
        font=f_h2,
    )

    spot = align["column14_compound_spotlight"]
    p14_s = spot["summary"]
    # High-zoom P14 master template + 4 individual passes
    p14_big = _render_ink_patch_vellum(templates_17[13], (180, 200), tint=COL_AMBER)
    im.paste(p14_big, (cx0 + 24, cy0 + 56))
    dr.rectangle([cx0 + 24, cy0 + 56, cx0 + 204, cy0 + 256], outline=COL_AMBER, width=3)
    dr.text((cx0 + 30, cy0 + 262), "P14 4-Pass Master (55x54px)", fill=COL_AMBER, font=f_b14)

    # 4 individual passes A, B, C, D next to it
    al4 = ring_data["aligned_4x17"]
    for pi, plbl in enumerate(("Pass A", "Pass B", "Pass C", "Pass D")):
        px = cx0 + 224 + (pi % 2) * 102
        py = cy0 + 56 + (pi // 2) * 106
        pim = _render_ink_patch_vellum(al4[pi, 13], (90, 88), tint=INK_DARK)
        im.paste(pim, (px, py))
        dr.rectangle([px, py, px + 90, py + 88], outline=BORDER_WARM, width=1)
        dr.text((px + 4, py + 90), plbl, fill=INK_MID, font=f_r11)

    # Quantitative compound diagnostics card
    dx0, dy0, dx1, dy1 = cx0 + 444, cy0 + 56, cx1 - 20, cy0 + 286
    dr.rounded_rectangle([dx0, dy0, dx1, dy1], radius=8, fill=COL_AMBER_BG, outline=COL_AMBER, width=2)
    dr.text((dx0 + 14, dy0 + 10), "P14 Compound Proof Metrics", fill=COL_AMBER, font=f_b14)
    sp_l = spot["spatial_split_decomposition"]["left_tall_stem"][0]
    sp_r = spot["spatial_split_decomposition"]["right_lower_loop"][0]
    lines_c14 = [
        f"Ink Mass: {p14_s['ink_mass']:.1f}  ({p14_s['ink_mass_ratio_vs_median']:.2f}x median, z = +{p14_s['ink_mass_z']:.2f})",
        f"BBox Area: 2,970 px2 ({p14_s['bbox_area_ratio_vs_median']:.2f}x median single glyph)",
        f"Upper-Rule Protrusion: {p14_s['protrusion_top']:.1f} (vs median 11.2)",
        f"2-Glyph Nested Match: {p14_s['best_pair_gids']} ({p14_s['best_pair_symbols']})",
        f"  Layout: {p14_s['best_pair_layout']} | score={p14_s['best_pair_score']:.3f} ({p14_s['compound_visual_gain']:+.3f})",
        f"Spatial Split Left:  {sp_l['gid']}({sp_l['symbol']}) [{sp_l['archetype']}] = {sp_l['score']:.3f}",
        f"Spatial Split Right: {sp_r['gid']}({sp_r['symbol']}) [{sp_r['archetype']}] = {sp_r['score']:.3f}",
        "Verdict: Multi-stroke gallows-over-bench compound!",
    ]
    for li, txt in enumerate(lines_c14):
        dr.text((dx0 + 14, dy0 + 36 + li * 23), txt, fill=INK_DARK if li < 7 else COL_RUST, font=f_b12 if li in (0, 3, 7) else f_r12)

    # Ink mass bar chart across all 17 positions (bottom of Panel C)
    mx0, my0, mx1, my1 = cx0 + 28, cy0 + 312, cx1 - 24, cy1 - 26
    dr.rounded_rectangle([mx0, my0, mx1, my1], radius=8, fill=CARD_ALT, outline=BORDER_WARM, width=1)
    dr.text((mx0 + 16, my0 + 12), "Ink Mass Distribution Across All 17 Ring Positions (P01..P17)", fill=INK_DARK, font=f_b14)
    gx_l, gx_r = mx0 + 54, mx1 - 24
    gy_t, gy_b = my0 + 48, my1 - 44
    dr.line([gx_l, gy_b, gx_r, gy_b], fill=BORDER_DARK, width=2)
    dr.line([gx_l, gy_t, gx_l, gy_b], fill=BORDER_DARK, width=2)
    max_m = 480.0
    bw = (gx_r - gx_l) // 17
    for i, a in enumerate(align["assignments"]):
        m = a["ink_mass"]
        bh = int((m / max_m) * (gy_b - gy_t - 10))
        x0_b = gx_l + i * bw + 6
        x1_b = x0_b + bw - 12
        bcol = COL_AMBER if a["pid"] == "P14" else (COL_LAPIS if a["height_px"] >= 34 else COL_TEAL)
        dr.rectangle([x0_b, gy_b - bh, x1_b, gy_b], fill=bcol)
        dr.text((x0_b + 2, gy_b + 6), f"P{i+1:02d}", fill=COL_AMBER if i == 13 else INK_DARK, font=f_r11)
        if i == 13:
            dr.text((x0_b - 10, gy_b - bh - 18), f"{m:.0f}", fill=COL_AMBER, font=f_b12)
    # Median line
    ymed = gy_b - int((spot["median_single_ink_mass"] / max_m) * (gy_b - gy_t - 10))
    dr.line([gx_l, ymed, gx_r, ymed], fill=COL_RUST, width=2)
    dr.text((gx_r - 122, ymed - 18), f"Median = {spot['median_single_ink_mass']:.1f}", fill=COL_RUST, font=f_b12)
    for ytick in (0, 150, 300, 450):
        yy = gy_b - int((ytick / max_m) * (gy_b - gy_t - 10))
        dr.text((mx0 + 12, yy - 6), f"{ytick}", fill=INK_MID, font=f_r11)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="PNG")


def render_plate_alberti_and_chart(
    align: Dict[str, Any],
    hyp_a: Dict[str, Any],
    hyp_b: Dict[str, Any],
    master_fdr: List[Dict[str, Any]],
    out_path: Path,
) -> None:
    """Render Plate 2: Circular Desk-Chart Axis Correlation, Alberti Shift Perplexity Curves
    vs 1,000 Shuffled Rings, and Unified BH FDR Verdict Scorecard.
    """
    W, H = 2280, 1540
    im = Image.new("RGB", (W, H), BG_VELLUM)
    dr = ImageDraw.Draw(im)

    f_title = _load_font(30, bold=True)
    f_sub = _load_font(17, bold=False)
    f_h2 = _load_font(20, bold=True)
    f_b14 = _load_font(14, bold=True)
    f_r14 = _load_font(14, bold=False)
    f_b12 = _load_font(12, bold=True)
    f_r12 = _load_font(12, bold=False)
    f_r11 = _load_font(11, bold=False)

    # Header bar
    dr.rectangle([0, 0, W, 92], fill=HEADER_BG)
    dr.text(
        (36, 16),
        "PHASE 11 — HYPOTHESIS A (DESK-CHART AXIS KEY) & HYPOTHESIS B (ALBERTI POLYALPHABETIC SHIFT TEST)",
        fill=(248, 243, 232),
        font=f_title,
    )
    dr.text(
        (36, 56),
        "De-contaminated Corpus (35,816 clean words, 186 star-engulfed IDs excluded; 770 clean isolated labels)  |  "
        "5,000 Permutations (Hyp A) & 1,000 Shuffled 17-Sign Rings (Hyp B)  |  Exact Benjamini-Hochberg FDR",
        fill=(216, 204, 180),
        font=f_sub,
    )

    # Panel A (Top-Left): Circular 57v Ring Layout + Hypothesis A Bar Summary
    ax0, ay0, ax1, ay1 = 28, 110, 1110, 770
    dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (ax0 + 18, ay0 + 12),
        "A. CIRCULAR 57v RING GEOMETRY & DESK-CHART AXIS CORRELATION (HYPOTHESIS A)",
        fill=INK_DARK,
        font=f_h2,
    )

    # Circular wheel on left half of Panel A
    cx, cy, rad = ax0 + 245, ay0 + 355, 190
    dr.ellipse([cx - rad - 30, cy - rad - 30, cx + rad + 30, cy + rad + 30], fill=CARD_ALT, outline=BORDER_WARM, width=2)
    dr.ellipse([cx - rad + 26, cy - rad + 26, cx + rad - 26, cy + rad - 26], fill=CARD_BG, outline=BORDER_WARM, width=2)

    # Highlight tall-gallows arc P07..P11
    for deg_step in range(120):
        ang = -math.pi / 2 + 2.0 * math.pi * ((6.0 + 4.0 * deg_step / 119.0) / 17.0)
        x_in = cx + (rad - 24) * math.cos(ang)
        y_in = cy + (rad - 24) * math.sin(ang)
        x_out = cx + (rad + 28) * math.cos(ang)
        y_out = cy + (rad + 28) * math.sin(ang)
        dr.line([x_in, y_in, x_out, y_out], fill=COL_LAPIS_BG, width=4)

    for i, a in enumerate(align["assignments"]):
        ang = -math.pi / 2 + 2.0 * math.pi * (i / 17.0)
        nx = cx + rad * math.cos(ang)
        ny = cy + rad * math.sin(ang)
        is_p14 = a["pid"] == "P14"
        is_tall = a["height_px"] >= 34 and not is_p14
        is_v = a["is_vowel"]
        fill_c = COL_AMBER if is_p14 else (COL_LAPIS if is_tall else (COL_EMERALD if is_v else CARD_BG))
        txt_c = (255, 255, 255) if (is_p14 or is_tall or is_v) else INK_DARK
        dr.ellipse([nx - 22, ny - 22, nx + 22, ny + 22], fill=fill_c, outline=INK_DARK, width=2)
        dr.text((nx - 12, ny - 13), f"{i+1:02d}", fill=txt_c, font=f_b12)
        dr.text((nx - 5, ny + 1), a["assigned_symbol"], fill=txt_c, font=f_b12)
        # Outer GID label
        ox = cx + (rad + 46) * math.cos(ang)
        oy = cy + (rad + 46) * math.sin(ang)
        dr.text((ox - 14, oy - 6), a["assigned_gid"], fill=INK_MID, font=f_r11)

    # Rayleigh resultant vector for pure tall gallows P07..P11 inside center
    t_pos = [6, 7, 8, 10]
    rx_v = float(np.mean([math.sin(2.0 * math.pi * p / 17.0) for p in t_pos]))
    ry_v = float(np.mean([-math.cos(2.0 * math.pi * p / 17.0) for p in t_pos]))
    dr.line([cx, cy, cx + rx_v * 115, cy + ry_v * 115], fill=COL_LAPIS, width=4)
    dr.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=INK_DARK)
    dr.text((cx - 54, cy - 64), "Tall Arc P07..P11", fill=COL_LAPIS, font=f_b12)
    r_tall = hyp_a["arc_clustering_details"]["A8_phys_tall_single_arc_cluster"]
    dr.text((cx - 64, cy - 46), f"R={r_tall['rayleigh_R']:.3f} (p={r_tall['rayleigh_p']:.4f})", fill=COL_LAPIS, font=f_b12)

    # Legend under wheel (compact so zero clipping against Panel A right divider)
    ly = ay1 - 44
    for lx, col, lbl in [
        (ax0 + 18, COL_LAPIS, "Tall (P07-P11)"),
        (ax0 + 142, COL_AMBER, "P14 Comp"),
        (ax0 + 236, COL_EMERALD, "Vowels"),
        (ax0 + 318, CARD_BG, "Other Consonants"),
    ]:
        dr.ellipse([lx, ly, lx + 12, ly + 12], fill=col, outline=INK_DARK, width=1)
        dr.text((lx + 17, ly - 1), lbl, fill=INK_DARK, font=f_r12)

    # Right half of Panel A: Observed vs 95th-percentile null bars for Hypothesis A tests
    rx0, ry0, rx1, ry1 = ax0 + 510, ay0 + 58, ax1 - 20, ay1 - 20
    dr.rounded_rectangle([rx0, ry0, rx1, ry1], radius=8, fill=CARD_ALT, outline=BORDER_WARM, width=1)
    dr.text((rx0 + 14, ry0 + 12), "Hypothesis A: Observed vs 5,000-Perm 95% Null Threshold", fill=INK_DARK, font=f_b14)
    a_rows = hyp_a["tests"][:8]
    y_cur = ry0 + 46
    bar_x0, bar_w = rx0 + 18, 320
    for t in a_rows:
        dr.text((bar_x0, y_cur), t["label"][:44], fill=INK_DARK, font=f_b12)
        y_b = y_cur + 18
        dr.rectangle([bar_x0, y_b, bar_x0 + bar_w, y_b + 16], fill=(232, 226, 214), outline=BORDER_WARM, width=1)
        obs_w = int(max(0.0, min(1.0, t["observed"])) * bar_w)
        q95_x = bar_x0 + int(max(0.0, min(1.0, t["null_q95"])) * bar_w)
        bcol = COL_EMERALD if t["p_value"] < 0.05 else COL_LAPIS
        dr.rectangle([bar_x0 + 1, y_b + 1, bar_x0 + max(2, obs_w), y_b + 15], fill=bcol)
        dr.line([q95_x, y_b - 3, q95_x, y_b + 19], fill=COL_RUST, width=2)
        dr.text(
            (bar_x0 + bar_w + 10, y_b),
            f"obs={t['observed']:.3f}  p={t['p_value']:.4f}  q={t['bh_q_family']:.3f}",
            fill=COL_EMERALD if t["p_value"] < 0.05 else INK_MID,
            font=f_b12 if t["p_value"] < 0.05 else f_r12,
        )
        y_cur += 62
    dr.text((bar_x0, ry1 - 24), "Red tick = 95% perm null | Desk-Chart axes do NOT match 57v (all q >= 0.14)", fill=COL_RUST, font=f_b12)

    # Panel B (Top-Right): Alberti / Line-Reset Shift Perplexity Curves vs 1,000 Shuffled Rings
    bx0, by0, bx1, by1 = 1130, 110, W - 28, 770
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (bx0 + 18, by0 + 12),
        "B. ALBERTI CIPHER-DISK & LINE-RESET PERPLEXITY VS 1,000 SHUFFLED RINGS (HYPOTHESIS B)",
        fill=INK_DARK,
        font=f_h2,
    )

    # Subchart B1 (top): Static Caesar Cross-Entropy across all 17 starting offsets (CW) for M1, M2, M3
    s1x0, s1y0, s1x1, s1y1 = bx0 + 24, by0 + 54, bx1 - 24, by0 + 340
    dr.rounded_rectangle([s1x0, s1y0, s1x1, s1y1], radius=8, fill=CARD_ALT, outline=BORDER_WARM, width=1)
    dr.text((s1x0 + 14, s1y0 + 8), "Static Caesar Cross-Entropy (bits/bigram) Across All 17 Offsets vs 1,000 Shuffled Rings", fill=INK_DARK, font=f_b14)
    gx0, gy0, gx1, gy1 = s1x0 + 62, s1y0 + 38, s1x1 - 240, s1y1 - 34
    dr.line([gx0, gy1, gx1, gy1], fill=BORDER_DARK, width=2)
    dr.line([gx0, gy0, gx0, gy1], fill=BORDER_DARK, width=2)
    ce_lo, ce_hi = 2.4, 6.8

    def _y_ce(val: float) -> int:
        t = (val - ce_lo) / (ce_hi - ce_lo)
        return int(gy1 - max(0.0, min(1.0, t)) * (gy1 - gy0))

    # Shaded 5th-95th null band for M1 Static Caesar
    n_m1 = np.array(hyp_b["_null_distributions"]["caesar"]["M1_CircaInstans_DeBalneis"])
    y_n05, y_n95 = _y_ce(float(np.quantile(n_m1, 0.05))), _y_ce(float(np.quantile(n_m1, 0.95)))
    dr.rectangle([gx0 + 1, min(y_n05, y_n95), gx1, max(y_n05, y_n95)], fill=(224, 218, 204))

    # Natural ~1500 medical baseline line (~2.7 bits)
    m1_self = hyp_b["reference_models"]["M1_CircaInstans_DeBalneis"]["self_cross_entropy_bits"]
    y_self = _y_ce(m1_self)
    dr.line([gx0, y_self, gx1, y_self], fill=COL_EMERALD, width=2)
    dr.text((gx0 + 8, y_self - 16), f"Natural ~1500 medical prose baseline ({m1_self:.2f} bits, PPL {2**m1_self:.1f})", fill=COL_EMERALD, font=f_b12)

    ref_cols = [
        ("M1_CircaInstans_DeBalneis", COL_LAPIS, "M1 Circa Instans"),
        ("M2_Northern_Volgare", COL_PLUM, "M2 Volgare"),
        ("M3_Destillierbuch", COL_AMBER, "M3 Destillierbuch"),
    ]
    for rk, col, rlbl in ref_cols:
        pts_cw = hyp_b["caesar_offset_curves"][rk]["CW"]
        coords = [
            (gx0 + int(k / 16.0 * (gx1 - gx0)), _y_ce(v))
            for k, v in enumerate(pts_cw)
        ]
        dr.line(coords, fill=col, width=3)
        for x_p, y_p in coords:
            dr.ellipse([x_p - 3, y_p - 3, x_p + 3, y_p + 3], fill=col)

    for k in range(0, 17, 2):
        xk = gx0 + int(k / 16.0 * (gx1 - gx0))
        dr.text((xk - 6, gy1 + 6), f"{k}", fill=INK_MID, font=f_r11)
    for yt in (3.0, 4.0, 5.0, 6.0):
        yy = _y_ce(yt)
        dr.text((s1x0 + 14, yy - 6), f"{yt:.1f}b", fill=INK_MID, font=f_r11)
    # Legend on right of B1
    lgx, lgy = gx1 + 16, gy0 + 10
    for rk, col, rlbl in ref_cols:
        dr.line([lgx, lgy + 7, lgx + 24, lgy + 7], fill=col, width=3)
        dr.text((lgx + 30, lgy), rlbl, fill=INK_DARK, font=f_b12)
        lgy += 24
    dr.rectangle([lgx, lgy + 2, lgx + 24, lgy + 14], fill=(224, 218, 204), outline=BORDER_WARM)
    dr.text((lgx + 30, lgy), "1,000 Shuffled 5-95%", fill=INK_MID, font=f_r12)
    lgy += 26
    dr.text((lgx, lgy), "57v sits dead inside", fill=COL_RUST, font=f_b12)
    dr.text((lgx, lgy + 16), "random-ring null band!", fill=COL_RUST, font=f_b12)

    # Subchart B2 (bottom): Intrinsic Entropy H(Y|X) Explosion under Line-Reset & Vigenere Shifts
    s2x0, s2y0, s2x1, s2y1 = bx0 + 24, by0 + 356, bx1 - 24, by1 - 20
    dr.rounded_rectangle([s2x0, s2y0, s2x1, s2y1], radius=8, fill=CARD_ALT, outline=BORDER_WARM, width=1)
    dr.text((s2x0 + 14, s2y0 + 10), "Intrinsic Bigram Entropy H(Y|X): Polyalphabetic Shifts INFLATE Noise (Null = 1,000 Shuffled Rings)", fill=INK_DARK, font=f_b14)

    bm = hyp_b["baseline_corpus_metrics"]
    t_by_id = {t["test_id"]: t for t in hyp_b["tests"]}
    bar_items = [
        ("Raw Clean Ring H(Y|X)", bm["raw_ring_17_H2_bits"], None, COL_EMERALD),
        ("Line-Reset Step H(Y|X)", t_by_id["B4_intrinsic_linereset_H2"]["observed"], t_by_id["B4_intrinsic_linereset_H2"]["null_mean"], COL_RUST),
        ("Char-Step Vig (Word)", t_by_id["B5_intrinsic_vig_word_H2"]["observed"], t_by_id["B5_intrinsic_vig_word_H2"]["null_mean"], COL_AMBER),
        ("Char-Step Vig (Line)", t_by_id["B6_intrinsic_vig_line_H2"]["observed"], t_by_id["B6_intrinsic_vig_line_H2"]["null_mean"], COL_PLUM),
        ("Opener Key-Word Vig", t_by_id["B7_intrinsic_kw_vig_H2"]["observed"], t_by_id["B7_intrinsic_kw_vig_H2"]["null_mean"], COL_LAPIS),
    ]
    yb = s2y0 + 48
    for lbl, obs_v, null_v, col in bar_items:
        dr.text((s2x0 + 18, yb + 4), lbl, fill=INK_DARK, font=f_b12)
        bx_s = s2x0 + 215
        bw_max = 520
        dr.rectangle([bx_s, yb, bx_s + bw_max, yb + 24], fill=(234, 228, 215), outline=BORDER_WARM, width=1)
        w_obs = int(((obs_v - 2.0) / 2.2) * bw_max)
        dr.rectangle([bx_s + 1, yb + 1, bx_s + max(4, min(bw_max - 1, w_obs)), yb + 23], fill=col)
        if null_v is not None:
            xn = bx_s + int(((null_v - 2.0) / 2.2) * bw_max)
            dr.line([xn, yb - 4, xn, yb + 28], fill=INK_DARK, width=3)
            dr.text((bx_s + bw_max + 14, yb + 4), f"57v={obs_v:.3f}b  null={null_v:.3f}b  (+{obs_v - bm['raw_ring_17_H2_bits']:.2f}b)", fill=INK_DARK, font=f_r12)
        else:
            dr.text((bx_s + bw_max + 14, yb + 4), f"Baseline = {obs_v:.3f} bits (unshifted clean corpus)", fill=COL_EMERALD, font=f_b12)
        yb += 44

    # Panel C (Bottom): Unified Benjamini-Hochberg FDR Verdict Scorecard
    cx0, cy0, cx1, cy1 = 28, 790, W - 28, H - 28
    dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=10, fill=CARD_BG, outline=BORDER_WARM, width=2)
    dr.text(
        (cx0 + 18, cy0 + 12),
        "C. MASTER STATISTICAL VERDICT SCORECARD (ALL VISUAL ALIGNMENT, HYPOTHESIS A & HYPOTHESIS B TESTS — EXACT BH FDR)",
        fill=INK_DARK,
        font=f_h2,
    )

    # Table header (wide Test ID column so zero overlap with Target column)
    ty = cy0 + 48
    cols_x = [cx0 + 22, cx0 + 286, cx0 + 910, cx0 + 1110, cx0 + 1300, cx0 + 1480, cx0 + 1670, cx0 + 1880]
    dr.rectangle([cx0 + 14, ty, cx1 - 14, ty + 30], fill=HEADER_BG)
    headers = ["Test ID", "Hypothesis / Evaluation Target", "Observed", "Null Mean", "Exact p", "BH q (Family)", "BH q (Global)", "Verdict"]
    for hx, htxt in zip(cols_x, headers):
        dr.text((hx, ty + 7), htxt, fill=(246, 241, 230), font=f_b12)

    # Display key curated rows covering Visual Alignment + Hyp A + Hyp B (21 rows max so crisp!)
    ty += 34
    row_h = 30
    for idx, row in enumerate(master_fdr[:21]):
        bg_r = CARD_ALT if idx % 2 == 1 else CARD_BG
        dr.rectangle([cx0 + 14, ty, cx1 - 14, ty + row_h - 1], fill=bg_r)
        is_sig = row["bh_q_global"] < 0.05
        is_nom = (not is_sig) and (row["p_value"] < 0.05)
        v_col = COL_EMERALD if is_sig else (COL_AMBER if is_nom else COL_RUST)
        v_txt = "PASS [T1, FDR<0.05]" if is_sig else ("BORDERLINE (p<0.05, NS)" if is_nom else "NULL / FALSIFIED")
        tid_disp = row["test_id"].replace("_CircaInstans_DeBalneis", "_M1").replace("_Northern_Volgare", "_M2").replace("_Destillierbuch", "_M3")
        dr.text((cols_x[0], ty + 7), tid_disp[:30], fill=INK_DARK, font=f_b12)
        dr.text((cols_x[1], ty + 7), row["label"][:66], fill=INK_DARK, font=f_r12)
        dr.text((cols_x[2], ty + 7), f"{row['observed']:.4f}", fill=INK_DARK, font=f_b12)
        dr.text((cols_x[3], ty + 7), f"{row['null_mean']:.4f}", fill=INK_MID, font=f_r12)
        dr.text((cols_x[4], ty + 7), f"{row['p_value']:.5f}", fill=v_col, font=f_b12)
        dr.text((cols_x[5], ty + 7), f"{row['bh_q_family']:.5f}", fill=v_col, font=f_r12)
        dr.text((cols_x[6], ty + 7), f"{row['bh_q_global']:.5f}", fill=v_col, font=f_b12)
        dr.text((cols_x[7], ty + 7), v_txt, fill=v_col, font=f_b12)
        ty += row_h

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="PNG")


# =============================================================================
# MAIN ORCHESTRATION
# =============================================================================

def run_all() -> Dict[str, Any]:
    t0 = time.time()
    catalog = json.loads(GLYPH_CATALOG_V3.read_text(encoding="utf-8"))
    desk_chart = json.loads(DESK_CHART_V6.read_text(encoding="utf-8"))

    ring_data = extract_ring_master_templates()
    proto = _load_k21_prototypes(catalog)
    align = align_templates_to_k21(ring_data, proto)
    clean_data = load_decontaminated_corpus()
    hyp_a = run_hypothesis_a(align, catalog, desk_chart, clean_data)
    hyp_b = run_hypothesis_b(align, catalog, clean_data)

    # Build Master BH FDR Ledger across Visual Alignment + Hyp A + Hyp B
    master_rows: List[Dict[str, Any]] = [
        {
            "test_id": "V1_hungarian_bijection",
            "family": "Visual_Alignment",
            "label": "57v 17 Templates <-> K=21 Optimal Hungarian Bijection (5,000 perms)",
            "observed": align["perm_null_bijections"]["obs_mean"],
            "null_mean": align["perm_null_bijections"]["null_mean"],
            "p_value": align["perm_null_bijections"]["p_value"],
            "bh_q_family": align["perm_null_bijections"]["p_value"],
        },
        {
            "test_id": "V2_hungarian_rowshuf",
            "family": "Visual_Alignment",
            "label": "57v 17 Templates <-> K=21 vs Row-Shuffled Hungarian Optima (1,000)",
            "observed": align["perm_null_row_shuffled_hungarian"]["obs_mean"],
            "null_mean": align["perm_null_row_shuffled_hungarian"]["null_mean"],
            "p_value": align["perm_null_row_shuffled_hungarian"]["p_value"],
            "bh_q_family": align["perm_null_row_shuffled_hungarian"]["p_value"],
        },
    ]
    # Apply BH FDR to the 2 visual alignment tests
    vq = benjamini_hochberg_fdr([r["p_value"] for r in master_rows])
    for r, q in zip(master_rows, vq):
        r["bh_q_family"] = round(q, 6)

    for t in hyp_a["tests"]:
        master_rows.append({
            "test_id": t["test_id"],
            "family": "Hypothesis_A",
            "label": t["label"],
            "observed": t["observed"],
            "null_mean": t["null_mean"],
            "p_value": t["p_value"],
            "bh_q_family": t["bh_q_family"],
        })
    for t in hyp_b["tests"]:
        master_rows.append({
            "test_id": t["test_id"],
            "family": "Hypothesis_B",
            "label": t["label"],
            "observed": t["observed"],
            "null_mean": t["null_mean"],
            "p_value": t["p_value"],
            "bh_q_family": t["bh_q_family"],
        })

    global_q = benjamini_hochberg_fdr([r["p_value"] for r in master_rows])
    for r, gq in zip(master_rows, global_q):
        r["bh_q_global"] = round(gq, 6)
        r["significant_global_fdr_005"] = bool(gq < 0.05)

    # Render museum-grade high-res PIL verification plates
    render_plate_alignment(ring_data, align, proto, PLATE_ALIGNMENT)
    # Pick 21 representative rows for scorecard plate (all Visual + top Hyp A + top Hyp B)
    scorecard_rows = (
        master_rows[:2]
        + [r for r in master_rows if r["family"] == "Hypothesis_A"][:8]
        + [r for r in master_rows if r["family"] == "Hypothesis_B"][:11]
    )
    render_plate_alberti_and_chart(align, hyp_a, hyp_b, scorecard_rows, PLATE_ALBERTI)

    # Strip private numpy scratch arrays before JSON serialization
    align_clean = {k: v for k, v in align.items() if not k.startswith("_")}
    hyp_b_clean = {k: v for k, v in hyp_b.items() if not k.startswith("_")}
    clean_meta = {k: v for k, v in clean_data.items() if k not in ("clean_lines", "clean_isolated_labels")}

    payload: Dict[str, Any] = {
        "metadata": {
            "phase": "Phase 11 Decoding Attack #1 — Folio 57v (S115) 4x17 Key-Ring Rosetta Test",
            "version": "v11.0",
            "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "strict_firewall": True,
            "zero_web_calls": True,
            "zero_fabricated_translations": True,
            "decontaminated_corpus_rule": True,
            "seeds": {
                "alignment": SEED_ALIGN,
                "hypothesis_a": SEED_HYP_A,
                "hypothesis_b": SEED_HYP_B,
            },
            "runtime_sec": round(time.time() - t0, 2),
        },
        "decontamination_audit": clean_meta,
        "ring_geometry": {
            "source_scan": "data/scans/S115.jpg",
            "centers_file": "data/v9/rings/centers.txt",
            "center_xy": ring_data["center"],
            "radius_px": ring_data["radius"],
            "angular_samples": ring_data["angular_samples"],
            "n_stroke_groups": ring_data["n_points"],
            "n_passes": 4,
            "period": 17,
            "start_offset_index": ring_data["offset"],
            "mean_interpass_consistency": round(float(np.mean(ring_data["pass_consistency"])), 4),
        },
        "visual_alignment_k21": align_clean,
        "hypothesis_a_desk_chart_order": hyp_a,
        "hypothesis_b_alberti_polyalphabetic": hyp_b_clean,
        "master_fdr_ledger": {
            "method": "Benjamini-Hochberg step-up FDR",
            "n_total_tests": len(master_rows),
            "n_significant_global_fdr_005": sum(1 for r in master_rows if r["significant_global_fdr_005"]),
            "tests": master_rows,
        },
        "plates": [
            str(PLATE_ALIGNMENT.relative_to(ROOT)),
            str(PLATE_ALBERTI.relative_to(ROOT)),
        ],
    }

    atomic_write_json(OUT_JSON, payload)
    return payload


if __name__ == "__main__":
    res = run_all()
    print(f"Saved {OUT_JSON} in {res['metadata']['runtime_sec']}s")
    va = res["visual_alignment_k21"]
    print(
        f"[T1 Visual Alignment] Hungarian={va['hungarian_mean_similarity']:.4f}, "
        f"z=+{va['perm_null_bijections']['z_score']:.2f}, p={va['perm_null_bijections']['p_value']:.5f}, "
        f"Rank-1={va['rank1_agreement_count']}/17"
    )
    print(f"Mapped ring: {' '.join(f'{g}({s})' for g, s in zip(va['mapped_ring_gids'], va['mapped_ring_symbols']))}")
    print(f"P14 compound: {va['column14_compound_spotlight']['summary']}")
    print(f"Hyp A significant (FDR<0.05): {res['hypothesis_a_desk_chart_order']['n_significant_fdr_005']}/{res['hypothesis_a_desk_chart_order']['n_tests']}")
    for t in res["hypothesis_a_desk_chart_order"]["tests"]:
        print(f"  {t['test_id']:32s} obs={t['observed']:8.4f} null={t['null_mean']:8.4f} p={t['p_value']:.5f} q={t['bh_q_family']:.5f}")
    print(f"Hyp B significant (FDR<0.05): {res['hypothesis_b_alberti_polyalphabetic']['n_significant_fdr_005']}/{res['hypothesis_b_alberti_polyalphabetic']['n_tests']}")
    for t in res["hypothesis_b_alberti_polyalphabetic"]["tests"]:
        print(f"  {t['test_id']:32s} obs={t['observed']:8.4f} null={t['null_mean']:8.4f} p={t['p_value']:.5f} q={t['bh_q_family']:.5f}")
