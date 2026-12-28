#!/usr/bin/env python3
"""Phase 14 Track #1 (`formulary-translator`):
Complete Zero-Fabrication Layer-1 Structural Translation Book of All 324
Star-De-Contaminated Act V Recipes (CR001..CR324, Folios 103r-116r, S184-S206).

Fuses Four Verified Layer-1 Resources Per Clean Token:
  1. data/v11/closed_crib.json         — exact 324 clean recipe boundaries, 0/186 star leaks.
  2. data/v13/inverse_h2.json          — exact Inverse-H2 Layer-1 de-wrapper (tau* = 0.55).
  3. data/v13/operator_periodic.json   — exact 42-operator periodic table (Onset/Tall/Terminal).
  4. data/v13/inflection_lexicon.json  — exact 983 clean cross-act stems (top 300 ranked dict)
                                         + S159 Sphere R1..R9 coordinates (switchboard_85_86.json).

Strict Scientific, Firewall & De-Contamination Standards:
  - Python 3.13 + PIL, numpy, scipy, stdlib ONLY (no matplotlib/cv2/sklearn).
  - ZERO web calls, ZERO forbidden patterns from tests/test_atlas.py::_forbidden_patterns(),
    ZERO invented English or vernacular plant/drug names.
  - 5,000-permutation tests with exact Benjamini-Hochberg step-up FDR q-values.
  - Atomic JSON write (.tmp + os.replace()) to data/v14/formulary_324.json (< 2.5 MB).

Run from workspace root:
    python3 -B src/formulary_translation_v14.py
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
import textwrap
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from scipy import stats

from src.inflection_lexicon_v13 import (
    ACT5_RECIPE_SCANS,
    CATALOG_ORIGINS,
    PROC_SUBACTS,
    load_and_decontaminate,
)
from src.inverse_h2_v13 import (
    load_codex_with_metadata,
    run_cv_inverse_h2,
    word_to_stem_skeleton,
)
from src.nomenclator_1500_v11 import (
    TALL_SET_CODEX,
    atomic_write_json,
    decompose_word_4d,
)

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCANS_DIR = DATA / "scans"
GLYPH_SPRITES_DIR = ROOT / "atlas" / "assets" / "glyphs_v3"

V14_DIR = DATA / "v14"
PLATES_DIR = V14_DIR / "plates"
OUT_JSON = V14_DIR / "formulary_324.json"
PLATE_OVERVIEW = PLATES_DIR / "p14_formulary_324_overview.png"
PLATE_SAMPLES = PLATES_DIR / "p14_sample_translated_recipes.png"
BOOK_MD = ROOT / "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md"

SEED = 14012026
N_PERM = 5000
TOP_FLAGSHIP_N = 30

# Archival museum vellum palette
BG_VELLUM = (246, 241, 231)
CARD_BG = (253, 250, 244)
CARD_ALT = (240, 235, 223)
HEADER_BG = (28, 30, 34)
INK_DARK = (26, 28, 32)
INK_MID = (74, 72, 66)
INK_MUTED = (118, 112, 102)
BORDER_SOFT = (202, 193, 176)
BORDER_DARK = (128, 118, 102)

COL_FOREST = (34, 108, 66)
COL_FOREST_BG = (224, 241, 230)
COL_TEAL = (20, 118, 118)
COL_TEAL_BG = (220, 240, 240)
COL_CRIMSON = (170, 44, 38)
COL_CRIMSON_BG = (250, 228, 226)
COL_GOLD = (182, 116, 20)
COL_GOLD_BG = (252, 240, 214)
COL_INDIGO = (46, 72, 148)
COL_INDIGO_BG = (226, 233, 250)
COL_PLUM = (118, 54, 128)
COL_PLUM_BG = (242, 228, 245)
COL_SLATE = (86, 98, 112)
COL_SLATE_BG = (232, 236, 240)
COL_OCHRE = (186, 134, 42)
COL_OCHRE_BG = (250, 241, 218)

ORIGIN_COLORS = {
    "Act Ia": COL_FOREST,
    "Act Ib": (28, 138, 102),
    "Act II": COL_GOLD,
    "S159": COL_PLUM,
    "Act IV": COL_TEAL,
}
ARCHETYPE_ORDER = (
    "Plant+Jar Compounding Protocol",
    "Bath-Conduit Thermal Decoction",
    "Astral-Timed Procedure",
    "High-Cadence Micro-Formula",
)
ARCHETYPE_SHORT = {
    "Plant+Jar Compounding Protocol": "Plant+Jar Compounding",
    "Bath-Conduit Thermal Decoction": "Bath-Conduit Thermal",
    "Astral-Timed Procedure": "Astral-Timed Procedure",
    "High-Cadence Micro-Formula": "High-Cadence Micro",
}
ARCHETYPE_COLORS = {
    "Plant+Jar Compounding Protocol": COL_FOREST,
    "Bath-Conduit Thermal Decoction": COL_CRIMSON,
    "Astral-Timed Procedure": COL_GOLD,
    "High-Cadence Micro-Formula": COL_INDIGO,
}
PIGMENT_ORDER = ("red_painted", "ochre_wash", "unpainted_ink")
PIGMENT_LABELS = {
    "red_painted": "Red-Painted Star",
    "ochre_wash": "Ochre-Wash Star",
    "unpainted_ink": "Unpainted Ink Star",
}
PIGMENT_COLORS = {
    "red_painted": COL_CRIMSON,
    "ochre_wash": COL_OCHRE,
    "unpainted_ink": COL_SLATE,
}


# ---------------------------------------------------------------------------
# Exact Statistics: BH Step-Up FDR & Permutation Helpers
# ---------------------------------------------------------------------------

def bh_fdr(p_values: Sequence[float]) -> list[float]:
    """Exact Benjamini-Hochberg step-up FDR q-values."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(float(p) for p in p_values), key=lambda kv: kv[1])
    q_sorted = [0.0] * m
    running_min = 1.0
    for rank_rev in range(m - 1, -1, -1):
        rank = rank_rev + 1
        val = indexed[rank_rev][1] * m / rank
        if val < running_min:
            running_min = val
        q_sorted[rank_rev] = min(1.0, max(0.0, running_min))
    out = [0.0] * m
    for pos, (orig_idx, _) in enumerate(indexed):
        out[orig_idx] = round(q_sorted[pos], 6)
    return out


def evidence_tier(p_val: float, q_val: float) -> str:
    if q_val < 0.05:
        return "[T1]"
    if p_val < 0.05:
        return "[T2]"
    return "[T3]"


def perm_chi2_contingency(
    row_labels: np.ndarray,
    col_labels: np.ndarray,
    n_rows: int,
    n_cols: int,
    n_perm: int,
    rng: np.random.Generator,
) -> tuple[float, float, float]:
    """Exact permutation Chi-square test of independence + Cramer's V."""
    n = len(row_labels)

    def _chi2(r_idx: np.ndarray, c_idx: np.ndarray) -> float:
        obs = np.zeros((n_rows, n_cols), dtype=np.float64)
        np.add.at(obs, (r_idx, c_idx), 1.0)
        rs = obs.sum(axis=1, keepdims=True)
        cs = obs.sum(axis=0, keepdims=True)
        exp = (rs * cs) / max(1.0, float(n))
        mask = exp > 0
        return float(np.sum(((obs[mask] - exp[mask]) ** 2) / exp[mask]))

    obs_chi2 = _chi2(row_labels, col_labels)
    cramers_v = math.sqrt(obs_chi2 / max(1.0, float(n) * max(1, min(n_rows, n_cols) - 1)))
    ge = 0
    for _ in range(n_perm):
        perm_c = rng.permutation(col_labels)
        if _chi2(row_labels, perm_c) >= obs_chi2 - 1e-12:
            ge += 1
    p_val = (ge + 1) / (n_perm + 1)
    return obs_chi2, cramers_v, p_val


def perm_two_group_diff(
    vals: np.ndarray,
    mask_a: np.ndarray,
    n_perm: int,
    rng: np.random.Generator,
) -> tuple[float, float, float, float]:
    """Two-sided permutation test for difference in means (Group A - Group B)."""
    na = int(mask_a.sum())
    nb = len(vals) - na
    if na == 0 or nb == 0:
        return 0.0, 0.0, 0.0, 1.0
    mean_a = float(vals[mask_a].mean())
    mean_b = float(vals[~mask_a].mean())
    obs_diff = mean_a - mean_b
    tot = float(vals.sum())
    inv_na = 1.0 / na
    inv_nb = 1.0 / nb
    ge = 0
    for _ in range(n_perm):
        idx = rng.choice(len(vals), size=na, replace=False)
        sa = float(vals[idx].sum())
        d = sa * inv_na - (tot - sa) * inv_nb
        if abs(d) >= abs(obs_diff) - 1e-12:
            ge += 1
    return mean_a, mean_b, obs_diff, (ge + 1) / (n_perm + 1)


def perm_multi_group_anova_f(
    vals: np.ndarray,
    groups: np.ndarray,
    n_groups: int,
    n_perm: int,
    rng: np.random.Generator,
) -> tuple[float, float]:
    """Permutation one-way ANOVA F-statistic (equivalent to between-group SS)."""
    n = len(vals)
    grand = float(vals.mean())
    counts = np.bincount(groups, minlength=n_groups).astype(np.float64)
    valid = counts > 0

    def _ssb(g: np.ndarray) -> float:
        sums = np.bincount(g, weights=vals, minlength=n_groups)
        means = np.zeros(n_groups, dtype=np.float64)
        means[valid] = sums[valid] / counts[valid]
        return float(np.sum(counts[valid] * ((means[valid] - grand) ** 2)))

    obs_ssb = _ssb(groups)
    sst = float(np.sum((vals - grand) ** 2))
    ssw = max(1e-12, sst - obs_ssb)
    df_b = max(1, int(valid.sum()) - 1)
    df_w = max(1, n - int(valid.sum()))
    obs_f = (obs_ssb / df_b) / (ssw / df_w)

    ge = 0
    for _ in range(n_perm):
        pg = rng.permutation(groups)
        if _ssb(pg) >= obs_ssb - 1e-12:
            ge += 1
    return obs_f, (ge + 1) / (n_perm + 1)


def perm_spearman(
    x: np.ndarray,
    y: np.ndarray,
    n_perm: int,
    rng: np.random.Generator,
) -> tuple[float, float]:
    """Two-sided permutation test for Spearman rank correlation."""
    rx = stats.rankdata(x)
    ry = stats.rankdata(y)
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    denom = float(np.linalg.norm(rx) * np.linalg.norm(ry))
    if denom < 1e-12:
        return 0.0, 1.0
    obs_rho = float(np.dot(rx, ry) / denom)
    ge = 0
    for _ in range(n_perm):
        py = rng.permutation(ry)
        r = float(np.dot(rx, py) / denom)
        if abs(r) >= abs(obs_rho) - 1e-12:
            ge += 1
    return obs_rho, (ge + 1) / (n_perm + 1)


# ---------------------------------------------------------------------------
# Stage 1 & 2: Load & Fuse All Four Verified Layer-1 Resources
# ---------------------------------------------------------------------------

def classify_star_pigment_from_scan(sid: str, mx: int, my: int, visual_red: bool) -> str:
    """Fallback pixel-level pigment classification for the 8 stars without a close v7 bbox match."""
    if visual_red:
        return "red_painted"
    img_path = SCANS_DIR / f"{sid}.jpg"
    if not img_path.exists():
        return "unpainted_ink"
    with Image.open(img_path) as im:
        w, h = im.size
        x0, y0 = max(0, mx - 24), max(0, my - 24)
        x1, y1 = min(w, mx + 24), min(h, my + 24)
        crop = np.asarray(im.crop((x0, y0, x1, y1)).convert("RGB"), dtype=np.float32)
    r, g, b = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    dark = (r + g + b) / 3.0 < 185.0
    if int(dark.sum()) < 20:
        return "unpainted_ink"
    rg_diff = float(np.mean(r[dark] - g[dark]))
    gb_diff = float(np.mean(g[dark] - b[dark]))
    if rg_diff > 28.0:
        return "red_painted"
    if rg_diff > 10.0 and gb_diff > 18.0:
        return "ochre_wash"
    return "unpainted_ink"


def assign_s159_sphere(bbox: Sequence[int] | None, spheres: list[dict[str, Any]]) -> str:
    """Map an S159 token/label bbox to its exact verified Sphere R1..R9."""
    if not bbox or len(bbox) < 4:
        return "R5"
    cx = float(bbox[0]) + float(bbox[2]) / 2.0
    cy = float(bbox[1]) + float(bbox[3]) / 2.0
    for sp in spheres:
        bx = sp["bbox_px"]
        if bx[0] <= cx <= bx[2] and bx[1] <= cy <= bx[3]:
            return str(sp["short_id"])
    # Nearest sphere center fallback
    best = min(
        spheres,
        key=lambda sp: math.hypot(
            cx - (sp["bbox_px"][0] + sp["bbox_px"][2]) / 2.0,
            cy - (sp["bbox_px"][1] + sp["bbox_px"][3]) / 2.0,
        ),
    )
    return str(best["short_id"])


def build_fused_resources() -> dict[str, Any]:
    """Load, verify, and fuse all four Phase 11-13 Layer-1 resources."""
    # 1. De-contaminated corpus + exact 324 Act V recipes (Phase 11 & 13)
    ds = load_and_decontaminate()
    pages = ds["pages"]
    flagged_ids: set[str] = ds["flagged_ids"]
    all_tokens = ds["all_tokens"]
    folio_by_scan = {
        sid: str(f).split(" (")[0].strip() for sid, f in ds["folio_by_scan"].items()
    }
    sym_to_gid: dict[str, str] = ds["alpha"]["symbol_to_gid"]

    with (DATA / "v9/memory/flagged_tokens.csv").open(encoding="utf-8") as fh:
        flagged_rows = list(csv.DictReader(fh))
    flagged_by_sm: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in flagged_rows:
        flagged_by_sm[(row["scan"], int(row["mark"]))].append(row)

    closed_crib = json.loads((DATA / "v11/closed_crib.json").read_text(encoding="utf-8"))
    cc_recs = closed_crib["closed_set_b_clean_act5_recipes"]["recipes_summary"]
    if len(cc_recs) != 324:
        raise RuntimeError(f"Expected 324 recipes in closed_crib.json, got {len(cc_recs)}")

    # Load v8 margin coordinates
    v8_marks: dict[str, list[tuple[int, int, bool]]] = {}
    for raw_line in (DATA / "v8/margins.txt").read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        sid = parts[0]
        marks = []
        for tok in parts[1:]:
            red = tok.endswith("+")
            xs, ys = tok.rstrip("+").split(",")
            marks.append((int(xs), int(ys), red))
        v8_marks[sid] = marks

    # Load v7 star_recipe_canon for verified 3-class star pigments & bifolium metadata
    v7_canon = json.loads((DATA / "v7/star_recipe_canon.json").read_text(encoding="utf-8"))
    v7_by_scan: dict[str, list[tuple[float, float, dict[str, Any]]]] = defaultdict(list)
    scan_meta_v7: dict[str, dict[str, Any]] = {}
    for r7 in v7_canon["recipes"]:
        scan_meta_v7.setdefault(
            r7["scan_id"],
            {
                "bifolium_id": r7.get("bifolium_id", ""),
                "quire_half": r7.get("quire_half", ""),
                "folio_num": r7.get("folio_num"),
                "side": r7.get("side", ""),
            },
        )
        sb = r7.get("star_bbox")
        if sb:
            cx = (sb[0] + sb[2]) / 2.0 if sb[2] > sb[0] else sb[0] + sb[2] / 2.0
            cy = (sb[1] + sb[3]) / 2.0 if sb[3] > sb[1] else sb[1] + sb[3] / 2.0
            v7_by_scan[r7["scan_id"]].append((cx, cy, r7))

    # 2. Exact Inverse-H2 Layer-1 De-Wrapper (tau* = 0.55, beta_bi = 0.45)
    ih2_data = load_codex_with_metadata()
    dec_pages, tr_pages, ih2_actions = run_cv_inverse_h2(ih2_data, tau=0.55, beta_bi=0.45)
    ih2_json = json.loads((DATA / "v13/inverse_h2.json").read_text(encoding="utf-8"))
    if dict(ih2_actions) != ih2_json["inverse_h2_model"]["action_counts"]:
        raise RuntimeError("Inverse-H2 action counts diverged from verified data/v13/inverse_h2.json!")

    wid_to_ih2: dict[str, dict[str, Any]] = {}
    for sid in ih2_data["all_sids"]:
        clean_lines = [
            [w for w in line["words"] if w["word_id"] not in flagged_ids]
            for line in pages[sid]["lines"]
        ]
        clean_lines = [cw for cw in clean_lines if cw]
        if len(clean_lines) != len(tr_pages[sid]):
            raise RuntimeError(f"Line alignment mismatch on {sid}")
        for cw_ln, tr_ln in zip(clean_lines, tr_pages[sid]):
            for w, tr in zip(cw_ln, tr_ln):
                if w["text"] != tr["raw"]:
                    raise RuntimeError(f"Word alignment mismatch on {w['word_id']}: {w['text']} vs {tr['raw']}")
                wid_to_ih2[w["word_id"]] = tr

    # 3. Exact 42-Operator Periodic Table (Phase 13 Track #1)
    op_json = json.loads((DATA / "v13/operator_periodic.json").read_text(encoding="utf-8"))
    op_map: dict[tuple[str, str], dict[str, Any]] = {
        (o["slot"], o["symbol"]): o for o in op_json["periodic_table"]["all_42_operators"]
    }

    # 4. Exact 983 Clean Cross-Act Stems + Top 300 Ranked Dictionary + S159 R1..R9 Spheres
    il_json = json.loads((DATA / "v13/inflection_lexicon.json").read_text(encoding="utf-8"))
    top300_by_stem: dict[str, dict[str, Any]] = {e["stem"]: e for e in il_json["dictionary_entries"]}
    sb_json = json.loads((DATA / "v6/switchboard_85_86.json").read_text(encoding="utf-8"))
    s159_spheres: list[dict[str, Any]] = sb_json["s159_spheres"]
    s159_sphere_titles = {sp["short_id"]: sp["title"] for sp in s159_spheres}

    cat_sub_set = set(CATALOG_ORIGINS) | {"Act I_Q2"}
    proc_sub_set = set(PROC_SUBACTS)
    stem_tot = Counter(t["stem"] for t in all_tokens)
    stem_cat = Counter(t["stem"] for t in all_tokens if t["subact"] in cat_sub_set)
    stem_proc = Counter(t["stem"] for t in all_tokens if t["subact"] in proc_sub_set)
    cross983_set = {
        s for s, c in stem_tot.items()
        if len(s) >= 2 and c >= 3 and stem_cat[s] >= 1 and stem_proc[s] >= 1
    }
    if len(cross983_set) != 983:
        raise RuntimeError(f"Expected 983 cross-act stems, got {len(cross983_set)}")

    origin_bg = Counter()
    for t in all_tokens:
        sa = "Act Ia" if t["subact"] == "Act I_Q2" else t["subact"]
        if sa in CATALOG_ORIGINS:
            origin_bg[sa] += 1

    by_stem_all: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in all_tokens:
        if t["stem"] in cross983_set:
            by_stem_all[t["stem"]].append(t)

    stem_catalog: dict[str, dict[str, Any]] = {}
    for st, toks in by_stem_all.items():
        in_baths = any(t["subact"] in ("Act III Baths", "S158") for t in toks)
        if st in top300_by_stem:
            e = top300_by_stem[st]
            origin = e["primary_catalog_origin"]
            hero_sid = e["hero_source_scan"]
            hero_folio = str(e["hero_folio"]).split(" (")[0].strip()
            hero_role = e.get("hero_object_role")
            hero_bbox = e.get("hero_bbox")
            sphere_id = assign_s159_sphere(hero_bbox, s159_spheres) if origin == "S159" else None
            stem_catalog[st] = {
                "stem": st,
                "primary_origin": origin,
                "hero_scan": hero_sid,
                "hero_folio": hero_folio,
                "hero_role": hero_role,
                "s159_sphere": sphere_id,
                "has_clean_label": bool(e.get("has_clean_isolated_label")),
                "in_top300": True,
                "dict_rank": int(e["rank"]),
                "in_baths_conduit": in_baths,
                "structural_role_tag": e.get("structural_role_tag", ""),
            }
        else:
            cat_toks = [t for t in toks if t["subact"] in cat_sub_set]
            oc = Counter()
            olc = Counter()
            for t in cat_toks:
                o = "Act Ia" if t["subact"] == "Act I_Q2" else t["subact"]
                oc[o] += 1
                if t["source_kind"] == "clean_label":
                    olc[o] += 1
            origin = max(
                oc.keys(),
                key=lambda o: (
                    (oc[o] / max(1, origin_bg[o])) * (1.0 + 0.75 * min(2, olc[o])),
                    oc[o],
                ),
            )
            cat_lbls = [
                t for t in cat_toks
                if t["source_kind"] == "clean_label"
                and ("Act Ia" if t["subact"] == "Act I_Q2" else t["subact"]) == origin
            ]
            if cat_lbls:
                hero_tok = cat_lbls[0]
            else:
                orig_scans = Counter(
                    t["scan_id"] for t in cat_toks
                    if ("Act Ia" if t["subact"] == "Act I_Q2" else t["subact"]) == origin
                )
                top_sid = orig_scans.most_common(1)[0][0]
                hero_tok = next(t for t in cat_toks if t["scan_id"] == top_sid)
            hero_sid = hero_tok["scan_id"]
            hero_folio = folio_by_scan.get(hero_sid, hero_sid)
            hero_role = hero_tok.get("object_role")
            hero_bbox = hero_tok.get("bbox")
            sphere_id = assign_s159_sphere(hero_bbox, s159_spheres) if origin == "S159" else None
            stem_catalog[st] = {
                "stem": st,
                "primary_origin": origin,
                "hero_scan": hero_sid,
                "hero_folio": hero_folio,
                "hero_role": hero_role,
                "s159_sphere": sphere_id,
                "has_clean_label": any(t["source_kind"] == "clean_label" for t in toks),
                "in_top300": False,
                "dict_rank": None,
                "in_baths_conduit": in_baths,
                "structural_role_tag": f"Cross-Act {origin} Stem",
            }

    # Re-segment exact 324 clean Act V recipes keeping full line/word structure & exact parity
    body_by_wid = {t["item_id"]: t for t in ds["body_tokens"]}

    def left_y(line: dict[str, Any]) -> float:
        w0 = min(line["words"], key=lambda w: w["bbox"][0])
        return float(w0["bbox"][1] + w0["bbox"][3] / 2.0)

    def left_x(line: dict[str, Any]) -> int:
        return int(min(w["bbox"][0] for w in line["words"]))

    raw_recipes: list[dict[str, Any]] = []
    rec_counter = 0
    for sid in ACT5_RECIPE_SCANS:
        marks = v8_marks.get(sid, [])
        lines = sorted([l for l in pages[sid]["lines"] if l["words"]], key=left_y)
        long_lx = sorted(left_x(l) for l in lines if len(l["words"]) >= 3)
        margin_x = long_lx[len(long_lx) // 2] if long_lx else 200
        wid_to_li = {w["word_id"]: li for li, l in enumerate(lines) for w in l["words"]}

        starts: list[tuple[int, int, int, int, bool]] = []
        for m_idx, (mx, my, mred) in enumerate(marks, 1):
            fl = flagged_by_sm.get((sid, m_idx))
            if fl:
                s_li = wid_to_li[fl[0]["word_id"]]
            else:
                cands = [i for i, l in enumerate(lines) if left_x(l) <= margin_x + 250] or list(range(len(lines)))
                s_li = min(cands, key=lambda i: abs(left_y(lines[i]) - my))
            starts.append((s_li, m_idx, mx, my, mred))
        starts.sort(key=lambda t: (t[0], t[3]))

        quill = str(pages[sid]["quill"])
        folio = folio_by_scan.get(sid, "")
        smeta = scan_meta_v7.get(sid, {})
        fnum = smeta.get("folio_num") or int("".join(ch for ch in folio if ch.isdigit()) or "0")

        for idx, (s_li, m_idx, mx, my, mred) in enumerate(starts):
            rec_counter += 1
            rid = f"CR{rec_counter:03d}"
            e_li = starts[idx + 1][0] if idx + 1 < len(starts) else len(lines)
            rec_lines = lines[s_li:e_li] if e_li > s_li else [lines[s_li]]

            clean_lines_words: list[list[dict[str, Any]]] = []
            excised_words: list[dict[str, Any]] = []
            for ln in rec_lines:
                sorted_ws = sorted(ln["words"], key=lambda w: w["bbox"][0])
                cws = []
                for w in sorted_ws:
                    if w["word_id"] in flagged_ids:
                        excised_words.append({
                            "word_id": w["word_id"],
                            "raw_text": w["text"],
                            "bbox": w["bbox"],
                        })
                    else:
                        cws.append(w)
                if cws:
                    clean_lines_words.append(cws)

            flat_clean = [w for ln in clean_lines_words for w in ln]

            # Match verified 3-class star pigment
            cands_v7 = v7_by_scan.get(sid, [])
            star_pigment = None
            bifolium_id = smeta.get("bifolium_id", "")
            quire_half = smeta.get("quire_half", "Quire20_PreGap_103_108" if fnum <= 108 else "Quire20_PostGap_111_116")
            if cands_v7:
                best_v7 = min(cands_v7, key=lambda t: math.hypot(t[0] - mx, t[1] - my))
                if math.hypot(best_v7[0] - mx, best_v7[1] - my) <= 45.0:
                    star_pigment = str(best_v7[2]["pigment_class"])
                    bifolium_id = str(best_v7[2].get("bifolium_id", bifolium_id))
                    quire_half = str(best_v7[2].get("quire_half", quire_half))
            if star_pigment not in PIGMENT_ORDER:
                star_pigment = classify_star_pigment_from_scan(sid, mx, my, mred)

            raw_recipes.append({
                "recipe_id": rid,
                "scan_id": sid,
                "folio": folio,
                "folio_num": int(fnum),
                "hand": quill,
                "bifolium_id": bifolium_id,
                "quire_half": quire_half,
                "mark_idx": m_idx,
                "star_coords": [int(mx), int(my)],
                "visual_red": bool(mred),
                "star_pigment": star_pigment,
                "excised_words": excised_words,
                "clean_lines_words": clean_lines_words,
                "flat_clean_words": flat_clean,
                "n_lines": len(clean_lines_words),
                "n_clean_words": len(flat_clean),
                "clean_w1_id": flat_clean[0]["word_id"] if flat_clean else "",
            })

    # Assert exact 100% parity with data/v11/closed_crib.json AND 0/186 flagged leaks!
    if len(raw_recipes) != 324:
        raise RuntimeError(f"Expected 324 recipes, got {len(raw_recipes)}")
    leak_count = 0
    for r_loc, r_cc in zip(raw_recipes, cc_recs):
        if (
            r_loc["recipe_id"] != r_cc["recipe_id"]
            or r_loc["scan_id"] != r_cc["scan_id"]
            or r_loc["n_clean_words"] != r_cc["n_clean_words"]
            or r_loc["clean_w1_id"] != r_cc["clean_w1_id"]
            or r_loc["visual_red"] != bool(r_cc["visual_red"])
        ):
            raise RuntimeError(f"Parity mismatch at {r_loc['recipe_id']} vs {r_cc['recipe_id']}")
        for w in r_loc["flat_clean_words"]:
            if w["word_id"] in flagged_ids:
                leak_count += 1
    if leak_count != 0:
        raise RuntimeError(f"CRITICAL: {leak_count} flagged star-box words leaked into clean recipes!")

    return {
        "raw_recipes": raw_recipes,
        "body_by_wid": body_by_wid,
        "wid_to_ih2": wid_to_ih2,
        "op_map": op_map,
        "stem_catalog": stem_catalog,
        "s159_sphere_titles": s159_sphere_titles,
        "sym_to_gid": sym_to_gid,
        "flagged_ids": flagged_ids,
        "ih2_actions_codex": dict(ih2_actions),
    }


# ---------------------------------------------------------------------------
# Stage 3: Token-Level & Recipe-Level Zero-Fabrication Structural Translation
# ---------------------------------------------------------------------------

def _source_short_tag(info: dict[str, Any]) -> str:
    """Compact verified upstream source tag (zero invented plant/drug names!)."""
    orig = info["primary_origin"]
    sid = info["hero_scan"]
    role = info.get("hero_role") or ""
    if orig == "Act Ia":
        return f"BOT-Ia:{sid}"
    if orig == "Act Ib":
        return f"BOT-Ib:{sid}"
    if orig == "Act II":
        return f"WHEEL:{sid}"
    if orig == "S159":
        sp = info.get("s159_sphere") or "R5"
        return f"SPH:S159-{sp}"
    if orig == "Act IV":
        if role == "jar_vessel":
            return f"JAR:{sid}"
        if role in ("mini_root_bulb", "mini_leaf_flower"):
            return f"ORG:{sid}"
        return f"PHARM:{sid}"
    return f"SRC:{sid}"


def _source_prose_label(info: dict[str, Any]) -> str:
    """Human-readable verified upstream catalog citation (strictly folio/scan/visual-domain)."""
    orig = info["primary_origin"]
    sid = info["hero_scan"]
    fol = info["hero_folio"]
    role = info.get("hero_role") or ""
    if orig == "Act Ia":
        return f"Act Ia Plant {sid} ({fol})"
    if orig == "Act Ib":
        return f"Act Ib Operative Plant {sid} ({fol})"
    if orig == "Act II":
        return f"Act II Wheel {sid} ({fol})"
    if orig == "S159":
        sp = info.get("s159_sphere") or "R5"
        return f"S159 Sphere {sp}"
    if orig == "Act IV":
        if role == "jar_vessel":
            return f"Act IV Jar {sid} ({fol})"
        if role in ("mini_root_bulb", "mini_leaf_flower"):
            return f"Act IV Cut-Organ {sid} ({fol})"
        return f"Act IV Pharmacy {sid} ({fol})"
    return f"{orig} {sid} ({fol})"


def _classify_recipe_archetype(
    n_words: int,
    qo_rate: float,
    th_rate: float,
    cad_rate: float,
    astral_share: float,
    astral_count: int,
) -> str:
    """Assign each recipe to one of four mutually exclusive Translated Procedural Archetypes."""
    if qo_rate >= 0.18 or (qo_rate >= 0.12 and th_rate >= 0.50):
        return "Bath-Conduit Thermal Decoction"
    if astral_share >= 0.27 and astral_count >= 5:
        return "Astral-Timed Procedure"
    if n_words <= 22 or (cad_rate >= 0.16 and qo_rate < 0.12):
        return "High-Cadence Micro-Formula"
    return "Plant+Jar Compounding Protocol"


def _build_plain_structural_reading(
    rec_meta: dict[str, Any],
    tok_recs: list[dict[str, Any]],
    archetype: str,
    n_qo: int,
    n_th: int,
    n_baths: int,
    n_cad: int,
    n_rep_runs: int,
    n_active_peels: int,
    linked_by_origin: dict[str, list[dict[str, Any]]],
) -> str:
    """Generate a crisp, 100% honest 1-2 sentence Structural English reading
    grounded exclusively in verified Phase 1-13 tokens, operators, and upstream folios.
    ZERO invented English/vernacular plant or drug names.
    """
    w1 = tok_recs[0]
    wf = tok_recs[-1]

    # 1. Opening clause (exact recipe initiator + star-excision transparency)
    w1_pfx = w1["surface"][:2] if len(w1["surface"]) >= 3 else w1["surface"]
    if w1["is_initiator"] and w1["tall_core"] in ("b", "k", "s"):
        init_desc = f"tall recipe-opener `{w1['tall_core']}` (`{w1['surface']}` -> L1 `{w1['l1']}`)"
    elif w1["is_thermal"]:
        init_desc = f"thermal opener `{w1_pfx}-` (`{w1['surface']}` -> L1 `{w1['l1']}`)"
    elif w1["is_qo"]:
        init_desc = f"operational `-qo` opener (`{w1['surface']}` -> L1 `{w1['l1']}`)"
    else:
        role_w1 = w1["primary_op_role"] or "clause opener"
        init_desc = f"{role_w1.lower()} `{w1['surface']}` (L1 `{w1['l1']}`)"

    if w1["source_prose"]:
        init_desc += f" linked to {w1['source_prose']}"

    exc_note = ""
    if rec_meta["excised_words"]:
        ew = rec_meta["excised_words"][0]
        exc_note = f" [star-box `{ew['raw_text']}` excised at W0]"

    # 2. Upstream catalog citations (top distinct verified folios per domain)
    cite_parts: list[str] = []
    bot_list = linked_by_origin["Act Ib"] + linked_by_origin["Act Ia"]
    pharm_list = linked_by_origin["Act IV"]
    astral_list = linked_by_origin["Act II"] + linked_by_origin["S159"]

    if bot_list:
        top_b = ", ".join(x["label"] for x in bot_list[:2])
        extra = f" (+{len(bot_list) - 2} more)" if len(bot_list) > 2 else ""
        cite_parts.append(f"{len(bot_list)} botanical folio{'s' if len(bot_list) != 1 else ''} ({top_b}{extra})")
    if pharm_list:
        top_p = ", ".join(x["label"] for x in pharm_list[:2])
        extra = f" (+{len(pharm_list) - 2} more)" if len(pharm_list) > 2 else ""
        cite_parts.append(f"{len(pharm_list)} pharmacy folio{'s' if len(pharm_list) != 1 else ''} ({top_p}{extra})")
    if astral_list:
        top_a = ", ".join(x["label"] for x in astral_list[:2])
        extra = f" (+{len(astral_list) - 2} more)" if len(astral_list) > 2 else ""
        cite_parts.append(f"{len(astral_list)} timing/sphere source{'s' if len(astral_list) != 1 else ''} ({top_a}{extra})")

    if cite_parts:
        cite_clause = "cites " + "; ".join(cite_parts)
    else:
        cite_clause = "operates solely on procedural operators without cross-act catalog stems"

    # 3. Operational, thermal, repetition & Layer-2 peel clause
    if n_qo >= 6:
        tempo_str = f"executes a high-tempo sequence of {n_qo} `-qo` operational verbs and {n_th} thermal (`th-/eh-`/`t,f`) operators"
    elif n_qo >= 1:
        tempo_str = f"executes {n_qo} `-qo` operational verb{'s' if n_qo != 1 else ''} with {n_th} thermal (`th-/eh-`/`t,f`) step{'s' if n_th != 1 else ''}"
    else:
        tempo_str = f"runs a nominal-index sequence with 0 `-qo` bursts and {n_th} thermal (`th-/eh-`/`t,f`) marker{'s' if n_th != 1 else ''}"

    extras: list[str] = []
    if n_baths >= 6:
        extras.append(f"{n_baths} Act III/S158 conduit-shared stems")
    if n_rep_runs >= 1:
        extras.append(f"{n_rep_runs} adjacent stem-repetition run{'s' if n_rep_runs != 1 else ''}")
    if n_active_peels >= 1:
        extras.append(f"{n_active_peels} Layer-2 boundary/echo peel{'s' if n_active_peels != 1 else ''} stripped")
    extra_clause = (" (" + ", ".join(extras) + ")") if extras else ""

    # 4. Closing cadence
    if wf["terminal"] != "NONE" and wf["terminal_group"] == "G4_Cadence_Closer":
        close_clause = f"and closes on verified G4 cadence terminal `-{wf['terminal']}` (`{wf['surface']}` -> L1 `{wf['l1']}`)."
    elif wf["is_qo"]:
        close_clause = f"and terminates directly on operational verb `-qo` (`{wf['surface']}` -> L1 `{wf['l1']}`)."
    elif wf["terminal"] != "NONE":
        close_clause = f"and closes on `{wf['surface']}` (L1 `{wf['l1']}`, terminal `-{wf['terminal']}`)."
    else:
        close_clause = f"and closes on bare atom `{wf['surface']}` (L1 `{wf['l1']}`)."

    s1 = f"{archetype} ({len(tok_recs)} clean words{exc_note}): opens with {init_desc} and {cite_clause}."
    s2 = f"Structurally, it {tempo_str}{extra_clause}, {close_clause}"
    return f"{s1} {s2}"


def translate_all_324_recipes(res: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fuse all four Layer-1 resources to translate ALL 324 clean Act V recipes."""
    raw_recipes = res["raw_recipes"]
    body_by_wid = res["body_by_wid"]
    wid_to_ih2 = res["wid_to_ih2"]
    op_map = res["op_map"]
    stem_catalog = res["stem_catalog"]
    sym_to_gid = res["sym_to_gid"]

    translated: list[dict[str, Any]] = []
    motif_seqs_per_recipe: list[list[str]] = []

    global_tot_tokens = 0
    global_t1_op_or_stem = 0
    global_any_op = 0
    global_t1_op = 0
    global_stem983 = 0
    global_stem983_exact = 0
    global_stem300 = 0
    global_dual = 0
    global_l1_modified = 0
    global_l2_active_peels = 0
    global_action_counts: Counter[str] = Counter()
    global_origin_counts: Counter[str] = Counter()
    global_archetype_counts: Counter[str] = Counter()
    global_pigment_counts: Counter[str] = Counter()
    global_hand_counts: Counter[str] = Counter()
    global_coarse_tag_counts: Counter[str] = Counter()

    for r in raw_recipes:
        tok_recs: list[dict[str, Any]] = []
        coarse_seq: list[str] = []
        gloss_tags: list[str] = []
        origin_counter: Counter[str] = Counter()
        linked_seen: dict[str, dict[str, dict[str, Any]]] = {
            "Act Ia": {}, "Act Ib": {}, "Act II": {}, "S159": {}, "Act IV": {}
        }

        n_t1_or_stem = 0
        n_any_op = 0
        n_t1_op = 0
        n_stem983 = 0
        n_stem300 = 0
        n_dual = 0
        n_l1_mod = 0
        n_active_peels = 0
        n_qo = 0
        n_th = 0
        n_cad = 0
        n_baths = 0
        n_rep_runs = 0
        prev_stem = None
        in_rep = False

        tok_idx = 0
        for l_idx, line_ws in enumerate(r["clean_lines_words"]):
            for w_idx, w in enumerate(line_ws):
                wid = w["word_id"]
                btok = body_by_wid[wid]
                tr = wid_to_ih2[wid]
                surf = w["text"]
                l1_tok = tr["l1"]
                action = tr["action"]
                stem_p4 = btok["stem"]
                l1_skel = word_to_stem_skeleton(l1_tok)

                # Decompose L1 token (fallback to surface if needed) for 42-operator periodic table
                o, tc, m, term = decompose_word_4d(l1_tok, TALL_SET_CODEX)
                ops_found = [
                    op_map[k] for k in (("onset", o), ("tall", tc), ("terminal", term)) if k in op_map
                ]
                if not ops_found:
                    o2, tc2, m2, term2 = decompose_word_4d(surf, TALL_SET_CODEX)
                    ops_found = [
                        op_map[k] for k in (("onset", o2), ("tall", tc2), ("terminal", term2)) if k in op_map
                    ]
                    o, tc, m, term = o2, tc2, m2, term2

                has_any_op = len(ops_found) > 0
                has_t1_op = any(x["evidence_tier"] == "[T1]" for x in ops_found)
                onset_op = op_map.get(("onset", o))
                tall_op = op_map.get(("tall", tc))
                term_op = op_map.get(("terminal", term))

                # Cross-act stem lookup (exact stem first, then L1 peeled stem skeleton)
                matched_stem = None
                stem_match_mode = None
                if stem_p4 in stem_catalog:
                    matched_stem = stem_p4
                    stem_match_mode = "exact_stem"
                elif l1_skel in stem_catalog:
                    matched_stem = l1_skel
                    stem_match_mode = "l1_skeleton"

                src_info = stem_catalog[matched_stem] if matched_stem else None
                in_983 = src_info is not None
                in_300 = bool(src_info and src_info["in_top300"])
                if src_info:
                    orig = src_info["primary_origin"]
                    origin_counter[orig] += 1
                    global_origin_counts[orig] += 1
                    if src_info["in_baths_conduit"]:
                        n_baths += 1
                    s_key = (
                        f"S159-{src_info['s159_sphere']}"
                        if orig == "S159"
                        else f"{src_info['hero_scan']}"
                    )
                    if s_key not in linked_seen[orig]:
                        linked_seen[orig][s_key] = {
                            "scan_id": src_info["hero_scan"],
                            "folio": src_info["hero_folio"],
                            "origin": orig,
                            "short_tag": _source_short_tag(src_info),
                            "label": _source_prose_label(src_info),
                            "count": 0,
                            "in_top300": src_info["in_top300"],
                        }
                    linked_seen[orig][s_key]["count"] += 1

                # Functional operator flags
                is_qo = (surf.endswith("qo") and len(surf) > 2) or (l1_tok.endswith("qo") and len(l1_tok) > 2)
                is_thermal = (
                    (surf.startswith(("th", "eh")) and len(surf) > 2)
                    or tc in ("t", "f")
                )
                is_initiator = (
                    tok_idx == 0
                    or (tall_op is not None and tall_op["periodic_group"] == "G2_Initiator_Switcher")
                    or (w_idx == 0 and onset_op is not None and onset_op["periodic_group"] == "G2_Initiator_Switcher")
                )
                is_cadence = (
                    term_op is not None and term_op["periodic_group"] == "G4_Cadence_Closer"
                )
                is_modal = (
                    (onset_op is not None and onset_op["periodic_group"] == "G5_Balanced_Bridge")
                    or (tall_op is not None and tall_op["periodic_group"] == "G5_Balanced_Bridge")
                )
                is_active_peel = action.startswith(("l2a_open", "l2a_close", "l2b_echo"))
                is_l1_mod = bool(tr["changed_vs_raw"])

                # Repetition / quantifier run detection
                cur_stem_key = matched_stem or stem_p4
                is_repeat = bool(prev_stem is not None and cur_stem_key == prev_stem and len(cur_stem_key) >= 2)
                if is_repeat and not in_rep:
                    n_rep_runs += 1
                    in_rep = True
                elif not is_repeat:
                    in_rep = False
                prev_stem = cur_stem_key

                # Choose primary structural role & coarse motif tag
                op_tag = None
                primary_op_role = None
                if tok_idx == 0:
                    pfx_s = surf[:2] if len(surf) >= 3 else surf
                    op_tag = f"INIT:{pfx_s}-"
                    coarse_tag = "INIT"
                    primary_op_role = (
                        tall_op["functional_role_label"] if tall_op
                        else (onset_op["functional_role_label"] if onset_op else "Recipe Initiator")
                    )
                elif is_qo:
                    op_tag = "VERB:-qo"
                    coarse_tag = "VERB_QO"
                    primary_op_role = "Operational Verb (-qo)"
                elif is_thermal:
                    thm_sym = surf[:2] + "-" if surf.startswith(("th", "eh")) and len(surf) > 2 else f"{tc}-core"
                    op_tag = f"THM:{thm_sym}"
                    coarse_tag = "THERMAL"
                    primary_op_role = "Thermal Core Operator"
                elif is_cadence and (w_idx == len(line_ws) - 1 or tok_idx == r["n_clean_words"] - 1):
                    op_tag = f"CAD:-{term}"
                    coarse_tag = "CADENCE"
                    primary_op_role = term_op["functional_role_label"]
                elif is_initiator:
                    sw_sym = tc if tc in ("b", "k", "s") else f"{o}-"
                    op_tag = f"SW:{sw_sym}"
                    coarse_tag = "SWITCH"
                    primary_op_role = (
                        tall_op["functional_role_label"] if tall_op
                        else (onset_op["functional_role_label"] if onset_op else "Clause Switcher")
                    )
                elif is_modal:
                    md_sym = f"{o}-" if onset_op and onset_op["periodic_group"] == "G5_Balanced_Bridge" else tc
                    op_tag = f"MOD:{md_sym}"
                    coarse_tag = "MODAL"
                    primary_op_role = "Modal Switcher"
                elif is_cadence:
                    op_tag = f"CAD:-{term}"
                    coarse_tag = "CADENCE"
                    primary_op_role = term_op["functional_role_label"]
                else:
                    if onset_op:
                        op_tag = f"NOM:{o}-" if onset_op["periodic_group"] == "G3_Citation_Nominal" else f"OP:{o}-"
                        primary_op_role = onset_op["functional_role_label"]
                    elif term_op:
                        op_tag = f"TERM:-{term}"
                        primary_op_role = term_op["functional_role_label"]
                    else:
                        op_tag = "ATOM"
                        primary_op_role = "Bare Atom"
                    coarse_tag = "NOMINAL"

                # Override coarse motif tag to domain-specific tag when non-verb/non-init/non-cadence stem
                if coarse_tag in ("NOMINAL", "MODAL", "SWITCH") and src_info is not None:
                    if src_info["primary_origin"] in ("Act Ia", "Act Ib"):
                        coarse_tag = "BOT_REF"
                    elif src_info["primary_origin"] == "Act IV":
                        coarse_tag = "PHARM_REF"
                    elif src_info["primary_origin"] in ("Act II", "S159"):
                        coarse_tag = "ASTRAL_REF"

                src_short = _source_short_tag(src_info) if src_info else None
                src_prose = _source_prose_label(src_info) if src_info else None
                if src_short and op_tag:
                    if op_tag.startswith(("NOM:", "TERM:", "OP:", "ATOM")):
                        full_gloss = f"[{src_short}]"
                    else:
                        full_gloss = f"[{op_tag}|{src_short}]"
                elif src_short:
                    full_gloss = f"[{src_short}]"
                else:
                    full_gloss = f"[{op_tag}]"
                if is_repeat:
                    full_gloss = full_gloss[:-1] + "|x2]"

                # Accumulate counts
                global_tot_tokens += 1
                global_action_counts[action] += 1
                global_coarse_tag_counts[coarse_tag] += 1
                if has_any_op:
                    n_any_op += 1
                    global_any_op += 1
                if has_t1_op:
                    n_t1_op += 1
                    global_t1_op += 1
                if in_983:
                    n_stem983 += 1
                    global_stem983 += 1
                    if stem_match_mode == "exact_stem":
                        global_stem983_exact += 1
                if in_300:
                    n_stem300 += 1
                    global_stem300 += 1
                if has_t1_op or in_983:
                    n_t1_or_stem += 1
                    global_t1_op_or_stem += 1
                if has_any_op and in_983:
                    n_dual += 1
                    global_dual += 1
                if is_l1_mod:
                    n_l1_mod += 1
                    global_l1_modified += 1
                if is_active_peel:
                    n_active_peels += 1
                    global_l2_active_peels += 1
                if is_qo:
                    n_qo += 1
                if is_thermal:
                    n_th += 1
                if is_cadence:
                    n_cad += 1

                gloss_tags.append(full_gloss)
                coarse_seq.append(coarse_tag)
                tok_recs.append({
                    "word_id": wid,
                    "line_idx": l_idx,
                    "word_in_line": w_idx,
                    "surface": surf,
                    "l1": l1_tok,
                    "stem": matched_stem or stem_p4,
                    "gids": [sym_to_gid[ch] for ch in surf if ch in sym_to_gid],
                    "bbox": w["bbox"],
                    "l2_action": action,
                    "is_active_peel": is_active_peel,
                    "l2_posterior": tr["posterior"],
                    "onset": o,
                    "tall_core": tc,
                    "medial": m,
                    "terminal": term,
                    "terminal_group": term_op["periodic_group"] if term_op else None,
                    "primary_op_role": primary_op_role,
                    "has_t1_op": has_t1_op,
                    "is_qo": is_qo,
                    "is_thermal": is_thermal,
                    "is_initiator": is_initiator,
                    "is_cadence": is_cadence,
                    "is_repeat": is_repeat,
                    "source_origin": src_info["primary_origin"] if src_info else None,
                    "source_scan": src_info["hero_scan"] if src_info else None,
                    "source_folio": src_info["hero_folio"] if src_info else None,
                    "source_short": src_short,
                    "source_prose": src_prose,
                    "in_top300_dict": in_300,
                    "dict_rank": src_info["dict_rank"] if src_info else None,
                    "coarse_tag": coarse_tag,
                    "gloss": full_gloss,
                })
                tok_idx += 1

        nw = max(1, r["n_clean_words"])
        tot_src = sum(origin_counter.values())
        bot_cnt = origin_counter["Act Ia"] + origin_counter["Act Ib"]
        pharm_cnt = origin_counter["Act IV"]
        astral_cnt = origin_counter["Act II"] + origin_counter["S159"]
        qo_rate = n_qo / nw
        th_rate = n_th / nw
        cad_rate = n_cad / nw
        astral_share = astral_cnt / max(1, tot_src)
        bot_share = bot_cnt / max(1, tot_src)
        pharm_share = pharm_cnt / max(1, tot_src)

        archetype = _classify_recipe_archetype(
            r["n_clean_words"], qo_rate, th_rate, cad_rate, astral_share, astral_cnt
        )
        global_archetype_counts[archetype] += 1
        global_pigment_counts[r["star_pigment"]] += 1
        global_hand_counts[r["hand"]] += 1

        # Sort linked upstream sources by citation count descending within each origin
        linked_by_origin: dict[str, list[dict[str, Any]]] = {}
        for orig in ("Act Ia", "Act Ib", "Act II", "S159", "Act IV"):
            items = sorted(
                linked_seen[orig].values(),
                key=lambda x: (-x["count"], not x["in_top300"], x["scan_id"]),
            )
            linked_by_origin[orig] = items

        flat_sources = sorted(
            [item for lst in linked_by_origin.values() for item in lst],
            key=lambda x: (-x["count"], not x["in_top300"], x["origin"], x["scan_id"]),
        )

        plain_reading = _build_plain_structural_reading(
            r, tok_recs, archetype, n_qo, n_th, n_baths, n_cad, n_rep_runs, n_active_peels, linked_by_origin
        )

        clean_surface_text = " ".join(t["surface"] for t in tok_recs)
        l1_peeled_text = " ".join(t["l1"] for t in tok_recs)
        structural_gloss_line = " ".join(gloss_tags)

        excised_star_word = (
            {
                "word_id": r["excised_words"][0]["word_id"],
                "raw_text": r["excised_words"][0]["raw_text"],
                "bbox": r["excised_words"][0]["bbox"],
            }
            if r["excised_words"]
            else None
        )

        motif_seqs_per_recipe.append(coarse_seq)
        translated.append({
            "recipe_id": r["recipe_id"],
            "scan_id": r["scan_id"],
            "folio": r["folio"],
            "folio_num": r["folio_num"],
            "hand": r["hand"],
            "bifolium_id": r["bifolium_id"],
            "quire_half": r["quire_half"],
            "mark_idx": r["mark_idx"],
            "star_coords": r["star_coords"],
            "visual_red": r["visual_red"],
            "star_pigment": r["star_pigment"],
            "excised_star_word": excised_star_word,
            "n_clean_words": r["n_clean_words"],
            "n_lines": r["n_lines"],
            "protocol_family": archetype,
            "token_grounding_pct": round(100.0 * n_t1_or_stem / nw, 2),
            "any_op_grounding_pct": round(100.0 * n_any_op / nw, 2),
            "t1_op_grounding_pct": round(100.0 * n_t1_op / nw, 2),
            "cross_act_stem_grounding_pct": round(100.0 * n_stem983 / nw, 2),
            "top300_dict_grounding_pct": round(100.0 * n_stem300 / nw, 2),
            "dual_grounding_pct": round(100.0 * n_dual / nw, 2),
            "n_l1_peels": n_active_peels,
            "n_l1_total_modified": n_l1_mod,
            "metrics": {
                "n_qo_verbs": n_qo,
                "qo_rate": round(qo_rate, 4),
                "n_thermal_ops": n_th,
                "thermal_rate": round(th_rate, 4),
                "n_cadence_closers": n_cad,
                "cadence_rate": round(cad_rate, 4),
                "n_baths_conduit_stems": n_baths,
                "n_repetition_runs": n_rep_runs,
                "origin_counts": {k: int(origin_counter[k]) for k in ("Act Ia", "Act Ib", "Act II", "S159", "Act IV")},
                "bot_share": round(bot_share, 4),
                "pharm_share": round(pharm_share, 4),
                "astral_share": round(astral_share, 4),
                "l2_active_peel_rate": round(n_active_peels / nw, 4),
            },
            "linked_sources": {
                "by_origin": {
                    orig: [x["label"] for x in items[:5]]
                    for orig, items in linked_by_origin.items()
                    if items
                },
                "top_cited": [x["label"] for x in flat_sources[:8]],
                "n_unique_upstream_folios": len(flat_sources),
            },
            "clean_surface_text": clean_surface_text,
            "l1_peeled_text": l1_peeled_text,
            "structural_gloss_line": structural_gloss_line,
            "plain_structural_reading": plain_reading,
            "_all_tokens": tok_recs,  # stripped after selecting top 30 flagship + plates
        })

    global_summary = {
        "n_recipes": len(translated),
        "total_clean_recipe_words": global_tot_tokens,
        "unique_clean_word_ids": len({t["word_id"] for rec in translated for t in rec["_all_tokens"]}),
        "shared_line_note": "CR003 & CR004 on S184 (103r) share 7-word header line S184_L007 due to stacked marginal stars (exact parity with closed_crib.json 9,835 slots).",
        "flagged_star_ids_excluded": 186,
        "flagged_star_leak_count": 0,
        "recipes_with_excised_star_box": sum(1 for rec in translated if rec["excised_star_word"] is not None),
        "global_any_42op_grounding_pct": round(100.0 * global_any_op / max(1, global_tot_tokens), 2),
        "global_t1_op_or_stem_grounding_pct": round(100.0 * global_t1_op_or_stem / max(1, global_tot_tokens), 2),
        "global_t1_op_grounding_pct": round(100.0 * global_t1_op / max(1, global_tot_tokens), 2),
        "global_cross_act_983_grounding_pct": round(100.0 * global_stem983 / max(1, global_tot_tokens), 2),
        "global_cross_act_983_exact_pct": round(100.0 * global_stem983_exact / max(1, global_tot_tokens), 2),
        "global_top300_dict_grounding_pct": round(100.0 * global_stem300 / max(1, global_tot_tokens), 2),
        "global_dual_grounding_pct": round(100.0 * global_dual / max(1, global_tot_tokens), 2),
        "global_l1_total_modified": global_l1_modified,
        "global_l1_total_modified_pct": round(100.0 * global_l1_modified / max(1, global_tot_tokens), 2),
        "global_l2_active_peels": global_l2_active_peels,
        "global_l2_active_peels_pct": round(100.0 * global_l2_active_peels / max(1, global_tot_tokens), 2),
        "act5_l2_action_counts": dict(global_action_counts),
        "origin_citation_counts": {k: int(global_origin_counts[k]) for k in ("Act Ia", "Act Ib", "Act II", "S159", "Act IV")},
        "archetype_counts": {k: int(global_archetype_counts[k]) for k in ARCHETYPE_ORDER},
        "star_pigment_counts": {k: int(global_pigment_counts[k]) for k in PIGMENT_ORDER},
        "hand_counts": dict(global_hand_counts),
        "coarse_tag_counts": dict(global_coarse_tag_counts),
        "_motif_seqs": motif_seqs_per_recipe,
    }
    return translated, global_summary


# ---------------------------------------------------------------------------
# Stage 4: 5,000-Permutation Statistical Template & Correlation Analysis
# ---------------------------------------------------------------------------

def run_statistical_analysis(
    recipes: list[dict[str, Any]],
    motif_seqs: list[list[str]],
    op_map: dict[tuple[str, str], dict[str, Any]],
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Run 5,000-permutation statistical tests with exact BH Step-Up FDR across 5 families."""
    n = len(recipes)
    arch_idx = np.array([ARCHETYPE_ORDER.index(r["protocol_family"]) for r in recipes], dtype=np.int64)
    pig_idx = np.array([PIGMENT_ORDER.index(r["star_pigment"]) for r in recipes], dtype=np.int64)
    red_mask = np.array([bool(r["visual_red"]) for r in recipes], dtype=bool)
    q0_mask = np.array([r["hand"] == "Q0" for r in recipes], dtype=bool)
    fnum_arr = np.array([r["folio_num"] for r in recipes], dtype=np.float64)
    pregap_mask = fnum_arr <= 108.5

    # Continuous feature arrays across all 324 recipes
    feat_arrays = {
        "n_clean_words": ("Clean Word Count", np.array([r["n_clean_words"] for r in recipes], dtype=np.float64)),
        "qo_rate": ("-qo Operational Verb Rate", np.array([r["metrics"]["qo_rate"] for r in recipes], dtype=np.float64)),
        "thermal_rate": ("Thermal Operator Rate (th/eh/t/f)", np.array([r["metrics"]["thermal_rate"] for r in recipes], dtype=np.float64)),
        "cadence_rate": ("G4 Cadence Closer Rate", np.array([r["metrics"]["cadence_rate"] for r in recipes], dtype=np.float64)),
        "bot_share": ("Botanical Source Share (Act Ia+Ib)", np.array([r["metrics"]["bot_share"] for r in recipes], dtype=np.float64)),
        "pharm_share": ("Pharmacy Source Share (Act IV)", np.array([r["metrics"]["pharm_share"] for r in recipes], dtype=np.float64)),
        "astral_share": ("Astral/Sphere Share (Act II+S159)", np.array([r["metrics"]["astral_share"] for r in recipes], dtype=np.float64)),
        "cross_act_stem_pct": ("Cross-Act Stem Grounding (%)", np.array([r["cross_act_stem_grounding_pct"] for r in recipes], dtype=np.float64)),
        "l2_peel_rate": ("Active L2 Boundary/Echo Peel Rate", np.array([r["metrics"]["l2_active_peel_rate"] for r in recipes], dtype=np.float64)),
    }

    # --- Family 1: Marginal Star Pigment (Red vs Ochre vs Unpainted Ink + visual_red) ---
    fam1: list[dict[str, Any]] = []
    chi2_p, v_p, p_p = perm_chi2_contingency(arch_idx, pig_idx, 4, 3, N_PERM, rng)
    fam1.append({
        "test_id": "F1_omnibus_archetype_x_3pigment",
        "description": "Omnibus 4 Archetypes x 3 Star Pigments (Red / Ochre / Unpainted Ink)",
        "stat_name": "chi2",
        "statistic": round(chi2_p, 4),
        "effect_size": round(v_p, 4),
        "effect_label": f"Cramer V={v_p:.3f}",
        "p_value": round(p_p, 6),
    })
    chi2_r, v_r, p_r = perm_chi2_contingency(arch_idx, red_mask.astype(np.int64), 4, 2, N_PERM, rng)
    fam1.append({
        "test_id": "F1_omnibus_archetype_x_visual_red",
        "description": "Omnibus 4 Archetypes x Visual Red vs Non-Red Star (v8/closed_crib)",
        "stat_name": "chi2",
        "statistic": round(chi2_r, 4),
        "effect_size": round(v_r, 4),
        "effect_label": f"Cramer V={v_r:.3f}",
        "p_value": round(p_r, 6),
    })
    for fk, (flbl, arr) in feat_arrays.items():
        f_stat, p_f = perm_multi_group_anova_f(arr, pig_idx, 3, N_PERM, rng)
        means = {PIGMENT_ORDER[i]: round(float(arr[pig_idx == i].mean()), 4) for i in range(3)}
        fam1.append({
            "test_id": f"F1_pigment3_{fk}",
            "description": f"{flbl} across 3 Star Pigments (Red / Ochre / Ink)",
            "stat_name": "F",
            "statistic": round(f_stat, 4),
            "group_means": means,
            "effect_label": f"R={means['red_painted']:.3f}, O={means['ochre_wash']:.3f}, I={means['unpainted_ink']:.3f}",
            "p_value": round(p_f, 6),
        })
    qs1 = bh_fdr([r["p_value"] for r in fam1])
    for r, qv in zip(fam1, qs1):
        r["q_value"] = qv
        r["tier"] = evidence_tier(r["p_value"], qv)

    # --- Family 2: Scribe Hand (Q0 vs Q1) ---
    fam2: list[dict[str, Any]] = []
    chi2_h, v_h, p_h = perm_chi2_contingency(arch_idx, q0_mask.astype(np.int64), 4, 2, N_PERM, rng)
    fam2.append({
        "test_id": "F2_omnibus_archetype_x_hand",
        "description": "Omnibus 4 Archetypes x Scribe Hand (Q0 vs Q1)",
        "stat_name": "chi2",
        "statistic": round(chi2_h, 4),
        "effect_size": round(v_h, 4),
        "effect_label": f"Cramer V={v_h:.3f}",
        "p_value": round(p_h, 6),
    })
    for ai, aname in enumerate(ARCHETYPE_ORDER):
        is_a = (arch_idx == ai).astype(np.float64)
        m_q0, m_q1, diff, pv = perm_two_group_diff(is_a, q0_mask, N_PERM, rng)
        fam2.append({
            "test_id": f"F2_hand_arch_{ai+1}",
            "description": f"Share of {ARCHETYPE_SHORT[aname]} in Q0 vs Q1",
            "stat_name": "delta_Q0_minus_Q1",
            "statistic": round(diff, 4),
            "mean_Q0": round(m_q0, 4),
            "mean_Q1": round(m_q1, 4),
            "effect_label": f"Q0={100*m_q0:.1f}% vs Q1={100*m_q1:.1f}%",
            "p_value": round(pv, 6),
        })
    for fk, (flbl, arr) in feat_arrays.items():
        m_q0, m_q1, diff, pv = perm_two_group_diff(arr, q0_mask, N_PERM, rng)
        fam2.append({
            "test_id": f"F2_hand_{fk}",
            "description": f"{flbl}: Scribe Q0 vs Scribe Q1",
            "stat_name": "delta_Q0_minus_Q1",
            "statistic": round(diff, 4),
            "mean_Q0": round(m_q0, 4),
            "mean_Q1": round(m_q1, 4),
            "effect_label": f"Q0={m_q0:.3f} vs Q1={m_q1:.3f}",
            "p_value": round(pv, 6),
        })
    qs2 = bh_fdr([r["p_value"] for r in fam2])
    for r, qv in zip(fam2, qs2):
        r["q_value"] = qv
        r["tier"] = evidence_tier(r["p_value"], qv)

    # --- Family 3: Quire 20 Position (103r-116r Spearman + Pre-Gap 103-108 vs Post-Gap 111-116) ---
    fam3: list[dict[str, Any]] = []
    chi2_g, v_g, p_g = perm_chi2_contingency(arch_idx, pregap_mask.astype(np.int64), 4, 2, N_PERM, rng)
    fam3.append({
        "test_id": "F3_omnibus_archetype_pre_vs_post_gap",
        "description": "Omnibus 4 Archetypes: Pre-Gap (103r-108v) vs Post-Gap (111r-116r)",
        "stat_name": "chi2",
        "statistic": round(chi2_g, 4),
        "effect_size": round(v_g, 4),
        "effect_label": f"Cramer V={v_g:.3f}",
        "p_value": round(p_g, 6),
    })
    for fk, (flbl, arr) in feat_arrays.items():
        rho, pv = perm_spearman(fnum_arr, arr, N_PERM, rng)
        fam3.append({
            "test_id": f"F3_folio_rho_{fk}",
            "description": f"{flbl} trend along Quire 20 (103r -> 116r)",
            "stat_name": "spearman_rho",
            "statistic": round(rho, 4),
            "effect_label": f"rho={rho:+.3f}",
            "p_value": round(pv, 6),
        })
    for fk in ("qo_rate", "thermal_rate", "bot_share", "pharm_share", "astral_share", "n_clean_words"):
        flbl, arr = feat_arrays[fk]
        m_pre, m_post, diff, pv = perm_two_group_diff(arr, pregap_mask, N_PERM, rng)
        fam3.append({
            "test_id": f"F3_gap_split_{fk}",
            "description": f"{flbl}: Pre-Gap (103-108) vs Post-Gap (111-116)",
            "stat_name": "delta_pre_minus_post",
            "statistic": round(diff, 4),
            "mean_pre": round(m_pre, 4),
            "mean_post": round(m_post, 4),
            "effect_label": f"Pre={m_pre:.3f} vs Post={m_post:.3f}",
            "p_value": round(pv, 6),
        })
    qs3 = bh_fdr([r["p_value"] for r in fam3])
    for r, qv in zip(fam3, qs3):
        r["q_value"] = qv
        r["tier"] = evidence_tier(r["p_value"], qv)

    # --- Family 4: Layer-1 Translated Procedural Motif Ordering (5,000 within-recipe permutations) ---
    # Mine all 2-tag & 3-tag observed motifs first
    bi_counts: Counter[tuple[str, str]] = Counter()
    tri_counts: Counter[tuple[str, str, str]] = Counter()
    bi_rec_df: Counter[tuple[str, str]] = Counter()
    tri_rec_df: Counter[tuple[str, str, str]] = Counter()
    for seq in motif_seqs:
        seen_b: set[tuple[str, str]] = set()
        seen_t: set[tuple[str, str, str]] = set()
        for i in range(len(seq) - 1):
            bg = (seq[i], seq[i + 1])
            bi_counts[bg] += 1
            seen_b.add(bg)
            if i < len(seq) - 2:
                tg = (seq[i], seq[i + 1], seq[i + 2])
                tri_counts[tg] += 1
                seen_t.add(tg)
        for bg in seen_b:
            bi_rec_df[bg] += 1
        for tg in seen_t:
            tri_rec_df[tg] += 1

    # Test 10 canonical procedural bigram/trigram transitions via within-recipe word-order shuffles
    # (keeping INIT fixed at slot 0 when testing INIT -> X, or shuffling interior slots 1..L-1)
    target_motifs = [
        ("M01_THERMAL_to_VERB_QO", ("THERMAL", "VERB_QO"), "Thermal -> Operational Verb (-qo)"),
        ("M02_BOT_to_VERB_QO", ("BOT_REF", "VERB_QO"), "Botanical Citation -> Operational Verb (-qo)"),
        ("M03_PHARM_to_VERB_QO", ("PHARM_REF", "VERB_QO"), "Pharmacy Citation -> Operational Verb (-qo)"),
        ("M04_VERB_QO_to_CADENCE", ("VERB_QO", "CADENCE"), "Operational Verb (-qo) -> Cadence Closer"),
        ("M05_BOT_to_PHARM", ("BOT_REF", "PHARM_REF"), "Botanical Citation -> Pharmacy Citation"),
        ("M06_ASTRAL_to_VERB_QO", ("ASTRAL_REF", "VERB_QO"), "Astral/Sphere Citation -> Operational Verb (-qo)"),
        ("M07_VERB_QO_to_VERB_QO", ("VERB_QO", "VERB_QO"), "Consecutive -qo Action Cascade"),
        ("M08_THERMAL_to_THERMAL", ("THERMAL", "THERMAL"), "Consecutive Thermal Operator Cascade"),
        ("M09_THERMAL_to_BOT", ("THERMAL", "BOT_REF"), "Thermal Operator -> Botanical Citation"),
        ("M10_BOT_to_CADENCE", ("BOT_REF", "CADENCE"), "Botanical Citation -> Cadence Closer"),
    ]
    # Encode tags as small ints for super-fast vectorized within-recipe interior shuffles
    all_tags = sorted({t for seq in motif_seqs for t in seq})
    t2i = {t: i for i, t in enumerate(all_tags)}
    int_seqs = [np.array([t2i[t] for t in seq], dtype=np.int16) for seq in motif_seqs]
    target_pairs = [(t2i.get(a, -1), t2i.get(b, -1)) for _, (a, b), _ in target_motifs]

    obs_m = np.zeros(len(target_motifs), dtype=np.int64)
    for arr in int_seqs:
        if len(arr) < 2:
            continue
        a0, a1 = arr[:-1], arr[1:]
        for mi, (ta, tb) in enumerate(target_pairs):
            obs_m[mi] += int(np.sum((a0 == ta) & (a1 == tb)))

    # Shuffle interior tokens (preserving INIT at position 0) across 5,000 permutations
    perm_counts = np.zeros((N_PERM, len(target_motifs)), dtype=np.int64)
    for p_i in range(N_PERM):
        tot_p = np.zeros(len(target_motifs), dtype=np.int64)
        for arr in int_seqs:
            if len(arr) < 3:
                continue
            # Shuffle slots 1..end (slot 0 is always INIT)
            sh = arr.copy()
            sh[1:] = rng.permutation(sh[1:])
            a0, a1 = sh[:-1], sh[1:]
            for mi, (ta, tb) in enumerate(target_pairs):
                tot_p[mi] += int(np.sum((a0 == ta) & (a1 == tb)))
        perm_counts[p_i] = tot_p

    fam4: list[dict[str, Any]] = []
    for mi, (mid, (ta_s, tb_s), desc) in enumerate(target_motifs):
        obs_v = int(obs_m[mi])
        null_mean = float(perm_counts[:, mi].mean())
        null_sd = float(perm_counts[:, mi].std(ddof=1)) if N_PERM > 1 else 1.0
        z_val = (obs_v - null_mean) / max(null_sd, 1e-6)
        # Two-sided permutation p-value (tests both enrichment and structural avoidance!)
        p_hi = float((np.sum(perm_counts[:, mi] >= obs_v) + 1) / (N_PERM + 1))
        p_lo = float((np.sum(perm_counts[:, mi] <= obs_v) + 1) / (N_PERM + 1))
        p_two = min(1.0, 2.0 * min(p_hi, p_lo))
        ratio = obs_v / max(null_mean, 1e-6)
        direction = "Enriched" if obs_v >= null_mean else "Avoided"
        fam4.append({
            "test_id": mid,
            "motif": f"[{ta_s}] -> [{tb_s}]",
            "description": desc,
            "observed": obs_v,
            "recipe_df": int(bi_rec_df[(ta_s, tb_s)]),
            "null_mean": round(null_mean, 2),
            "lift_ratio": round(ratio, 3),
            "z_score": round(z_val, 2),
            "direction": direction,
            "p_value": round(p_two, 6),
        })
    qs4 = bh_fdr([r["p_value"] for r in fam4])
    for r, qv in zip(fam4, qs4):
        r["q_value"] = qv
        r["tier"] = evidence_tier(r["p_value"], qv)

    # --- Family 5: Internal Layer-1 Structural Template Laws (5,000 within-recipe permutations) ---
    rec_arrays = []
    for r in recipes:
        toks = r["_all_tokens"]
        L = len(toks)
        g2 = np.array([1 if (t["tall_core"] in ("b", "k", "s") or t["onset"] in ("g", "o", "l")) else 0 for t in toks], dtype=np.int8)
        tall_op = np.array([1 if (t["surface"] and t["surface"][0] in ("b", "p", "k", "s")) else 0 for t in toks], dtype=np.int8)
        th = np.array([1 if t["is_thermal"] else 0 for t in toks], dtype=np.int8)
        qo = np.array([1 if t["is_qo"] else 0 for t in toks], dtype=np.int8)
        scad = np.array([
            1 if (op_map.get(("terminal", decompose_word_4d(t["surface"], TALL_SET_CODEX)[3]), {}).get("periodic_group") == "G4_Cadence_Closer") else 0
            for t in toks
        ], dtype=np.int8)
        pharm = np.array([1 if t["source_origin"] == "Act IV" else 0 for t in toks], dtype=np.int8)
        st_ids = {s: i for i, s in enumerate({t["stem"] for t in toks})}
        l1_ids = {s: i for i, s in enumerate({t["l1"] for t in toks})}
        st_arr = np.array([st_ids[t["stem"]] for t in toks], dtype=np.int16)
        l1_arr = np.array([l1_ids[t["l1"]] for t in toks], dtype=np.int16)
        t0_m = np.array([int(3 * i / L) == 0 for i in range(L)], dtype=bool)
        t2_m = np.array([int(3 * i / L) == 2 for i in range(L)], dtype=bool)
        rec_arrays.append((L, g2, tall_op, th, qo, scad, pharm, st_arr, l1_arr, t0_m, t2_m))

    law_keys = (
        "T01_w1_tall_opener_lock",
        "T02_g2_initiator_decay",
        "T03_w1_qo_suppression",
        "T04_thermal_progression_rise",
        "T05_adjacent_l1_repetition",
        "T06_adjacent_stem_repetition",
        "T07_pharmacy_progression_rise",
        "T08_wend_surface_cadence",
    )

    def _eval_template_laws(permute: bool) -> dict[str, float]:
        s_g2_0 = n0 = s_g2_2 = n2 = 0
        s_th_0 = s_th_2 = 0
        s_ph_0 = s_ph_12 = n12 = 0
        s_w1_qo = s_bd_qo = n_w1 = n_bd = 0
        s_w1_tall = s_bd_tall = 0
        s_we_cad = s_nwe_cad = 0
        s_adj_st = s_adj_l1 = 0
        for L, g2, tall_op, th, qo, scad, pharm, st_arr, l1_arr, t0_m, t2_m in rec_arrays:
            if permute:
                p = rng.permutation(L)
                g2 = g2[p]; tall_op = tall_op[p]; th = th[p]; qo = qo[p]
                scad = scad[p]; pharm = pharm[p]; st_arr = st_arr[p]; l1_arr = l1_arr[p]
            s_g2_0 += int(g2[t0_m].sum()); n0 += int(t0_m.sum())
            s_g2_2 += int(g2[t2_m].sum()); n2 += int(t2_m.sum())
            s_th_0 += int(th[t0_m].sum()); s_th_2 += int(th[t2_m].sum())
            s_ph_0 += int(pharm[t0_m].sum()); s_ph_12 += int(pharm[~t0_m].sum()); n12 += int((~t0_m).sum())
            s_w1_qo += int(qo[0]); s_bd_qo += int(qo[1:].sum()); n_w1 += 1; n_bd += (L - 1)
            s_w1_tall += int(tall_op[0]); s_bd_tall += int(tall_op[1:].sum())
            s_we_cad += int(scad[-1]); s_nwe_cad += int(scad[:-1].sum())
            s_adj_st += int(np.sum(st_arr[1:] == st_arr[:-1]))
            s_adj_l1 += int(np.sum(l1_arr[1:] == l1_arr[:-1]))
        return {
            "T01_w1_tall_opener_lock": s_w1_tall / n_w1 - s_bd_tall / n_bd,
            "T02_g2_initiator_decay": s_g2_0 / n0 - s_g2_2 / n2,
            "T03_w1_qo_suppression": s_w1_qo / n_w1 - s_bd_qo / n_bd,
            "T04_thermal_progression_rise": s_th_2 / n2 - s_th_0 / n0,
            "T05_adjacent_l1_repetition": float(s_adj_l1),
            "T06_adjacent_stem_repetition": float(s_adj_st),
            "T07_pharmacy_progression_rise": s_ph_12 / n12 - s_ph_0 / n0,
            "T08_wend_surface_cadence": s_we_cad / n_w1 - s_nwe_cad / n_bd,
        }

    obs_laws = _eval_template_laws(False)
    perm_laws = {k: np.empty(N_PERM, dtype=np.float64) for k in law_keys}
    for pi in range(N_PERM):
        res_p = _eval_template_laws(True)
        for k in law_keys:
            perm_laws[k][pi] = res_p[k]

    law_meta = {
        "T01_w1_tall_opener_lock": ("W1 Tall-Opener (b/p/k/s) Concentration vs Body", "delta_pp"),
        "T02_g2_initiator_decay": ("G2 Initiator-Switcher Decay (Opening vs Closing Third)", "delta_pp"),
        "T03_w1_qo_suppression": ("W1 Operational -qo Verb Suppression vs Body", "delta_pp"),
        "T04_thermal_progression_rise": ("Thermal Operator (th/eh/t/f) Rise (Opening -> Closing)", "delta_pp"),
        "T05_adjacent_l1_repetition": ("Adjacent Exact Layer-1 Repetition Cascade (x2 Runs)", "ratio"),
        "T06_adjacent_stem_repetition": ("Adjacent Stem-Repetition Quantifier Cascade (x2 Runs)", "ratio"),
        "T07_pharmacy_progression_rise": ("Act IV Pharmacy Citation Rise (Body/Close vs Open)", "delta_pp"),
        "T08_wend_surface_cadence": ("Recipe-Final Surface G4 Cadence Closer vs Non-Final", "delta_pp"),
    }
    fam5: list[dict[str, Any]] = []
    for k in law_keys:
        desc, mode = law_meta[k]
        ov = obs_laws[k]
        arr_p = perm_laws[k]
        nm = float(arr_p.mean())
        nsd = float(arr_p.std(ddof=1)) if N_PERM > 1 else 1.0
        zv = (ov - nm) / max(nsd, 1e-9)
        p_hi = float((np.sum(arr_p >= ov - 1e-12) + 1) / (N_PERM + 1))
        p_lo = float((np.sum(arr_p <= ov + 1e-12) + 1) / (N_PERM + 1))
        p_two = min(1.0, 2.0 * min(p_hi, p_lo))
        if mode == "ratio":
            eff_lbl = f"Obs={int(ov)} vs Null={nm:.1f} ({ov/max(nm,1e-6):.2f}x)"
        else:
            eff_lbl = f"Delta={100*ov:+.2f} pp (z={zv:+.2f})"
        fam5.append({
            "test_id": k,
            "description": desc,
            "stat_name": "count" if mode == "ratio" else "delta_rate",
            "statistic": round(ov, 4),
            "null_mean": round(nm, 4),
            "z_score": round(zv, 2),
            "effect_label": eff_lbl,
            "p_value": round(p_two, 6),
        })
    qs5 = bh_fdr([r["p_value"] for r in fam5])
    for r, qv in zip(fam5, qs5):
        r["q_value"] = qv
        r["tier"] = evidence_tier(r["p_value"], qv)

    # Contingency tables for summary & plotting
    arch_x_pig = {
        a: {p: 0 for p in PIGMENT_ORDER} for a in ARCHETYPE_ORDER
    }
    arch_x_hand = {
        a: {"Q0": 0, "Q1": 0} for a in ARCHETYPE_ORDER
    }
    arch_x_gap = {
        a: {"PreGap_103_108": 0, "PostGap_111_116": 0} for a in ARCHETYPE_ORDER
    }
    for r in recipes:
        a = r["protocol_family"]
        arch_x_pig[a][r["star_pigment"]] += 1
        arch_x_hand[a][r["hand"]] += 1
        gkey = "PreGap_103_108" if r["folio_num"] <= 108 else "PostGap_111_116"
        arch_x_gap[a][gkey] += 1

    # Top recurring 2-tag and 3-tag procedural motifs
    top_2motifs = [
        {"motif": f"[{a}] -> [{b}]", "count": int(c), "recipe_df": int(bi_rec_df[(a, b)])}
        for (a, b), c in bi_counts.most_common(15)
    ]
    top_3motifs = [
        {"motif": f"[{a}] -> [{b}] -> [{c}]", "count": int(cnt), "recipe_df": int(tri_rec_df[(a, b, c)])}
        for (a, b, c), cnt in tri_counts.most_common(15)
    ]

    return {
        "n_permutations": N_PERM,
        "seed": SEED,
        "contingencies": {
            "archetype_x_pigment": arch_x_pig,
            "archetype_x_hand": arch_x_hand,
            "archetype_x_quire_half": arch_x_gap,
        },
        "top_procedural_motifs_2tag": top_2motifs,
        "top_procedural_motifs_3tag": top_3motifs,
        "fdr_families": {
            "family1_star_pigment": fam1,
            "family2_scribe_hand": fam2,
            "family3_quire20_position": fam3,
            "family4_motif_ordering": fam4,
            "family5_internal_template_laws": fam5,
        },
    }


# ---------------------------------------------------------------------------
# Stage 5: Flagship Selection & Markdown Book Writer
# ---------------------------------------------------------------------------

def select_flagship_recipes(recipes: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    """Select 30 flagship recipes (full token arrays in JSON) and 6 hero showcase
    recipes (for Plate 2) spanning Q0/Q1, Red/Ochre/Ink stars, and all 4 archetypes.
    """
    def richness(r: dict[str, Any]) -> float:
        nw = r["n_clean_words"]
        len_ok = 1.0 if 16 <= nw <= 44 else 0.4
        return (
            len_ok * 50.0
            + r["dual_grounding_pct"] * 0.4
            + r["top300_dict_grounding_pct"] * 0.3
            + min(r["n_l1_peels"], 5) * 4.5
            + min(r["linked_sources"]["n_unique_upstream_folios"], 12) * 1.2
            + (3.0 if r["excised_star_word"] is not None else 0.0)
        )

    # Pick 6 showcase recipes covering Q0/Q1, all 3 star pigments, all 4 archetypes
    showcase_specs = [
        ("Plant+Jar Compounding Protocol", "Q0", "red_painted"),
        ("Bath-Conduit Thermal Decoction", "Q1", "red_painted"),
        ("Astral-Timed Procedure", "Q0", "ochre_wash"),
        ("High-Cadence Micro-Formula", "Q1", "unpainted_ink"),
        ("Plant+Jar Compounding Protocol", "Q1", "ochre_wash"),
        ("Bath-Conduit Thermal Decoction", "Q0", "unpainted_ink"),
    ]
    showcase_ids: list[str] = []
    used_scans: set[str] = set()
    for arch, hand, pig in showcase_specs:
        cands = [
            r for r in recipes
            if r["protocol_family"] == arch
            and r["hand"] == hand
            and r["star_pigment"] == pig
            and r["recipe_id"] not in showcase_ids
            and 14 <= r["n_clean_words"] <= 46
        ]
        if not cands:
            cands = [
                r for r in recipes
                if r["protocol_family"] == arch
                and r["hand"] == hand
                and r["recipe_id"] not in showcase_ids
            ]
        if not cands:
            cands = [r for r in recipes if r["recipe_id"] not in showcase_ids]
        # Prefer distinct scans for visual diversity
        cands.sort(key=lambda r: (r["scan_id"] in used_scans, -richness(r)))
        chosen = cands[0]
        showcase_ids.append(chosen["recipe_id"])
        used_scans.add(chosen["scan_id"])

    # Fill up to 30 flagship recipes balanced across archetypes
    flagship_ids = list(showcase_ids)
    remaining = sorted(
        [r for r in recipes if r["recipe_id"] not in flagship_ids],
        key=lambda r: -richness(r),
    )
    for r in remaining:
        if len(flagship_ids) >= TOP_FLAGSHIP_N:
            break
        flagship_ids.append(r["recipe_id"])

    return flagship_ids, showcase_ids


def write_translation_book_md(
    recipes: list[dict[str, Any]],
    summary: dict[str, Any],
    stats_res: dict[str, Any],
    showcase_ids: list[str],
) -> None:
    """Write ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md covering ALL 324 clean recipes."""
    lines: list[str] = []
    lines.append("# ACT V: Complete Zero-Fabrication Layer-1 Structural Translation Book (All 324 Clean Star-Recipes)")
    lines.append("")
    lines.append("**Phase 14 Track #1 (`formulary-translator`)** | **Corpus**: Quire 20 (`103r–116r`, `S184–S206`, missing bifolium `109–110`) | **Strict De-Contamination**: `0 / 186` star-box leaks verified")
    lines.append("")
    lines.append("## 1. How to Read This Structural Translation Book")
    lines.append("")
    lines.append("Every recipe entry in this book (`CR001–CR324`) is a **100% honest Structural English translation** fused exclusively from four verified Phase 11–13 datasets, with **zero fabricated plant names, zero invented drug glosses, and zero external alphabet leakage**:")
    lines.append("")
    lines.append("1. **De-Contaminated Recipe Boundaries (`data/v11/closed_crib.json`)**: Exact `324` Act V star-recipes (`9,835` clean recipe-word slots; `0 / 186` star-engulfed boxes from `data/v9/memory/flagged_tokens.csv` retained). Whenever a marginal star engulfed raw `W0`, the excised star-box token is explicitly noted in brackets (`[star-box excised]`) and removed before translation.")
    lines.append("2. **Inverse-`H2` Layer-1 De-Wrapper (`data/v13/inverse_h2.json`, `tau* = 0.55`)**: Peels Layer-2 line-boundary envelopes (`l2a_open_*`, `l2a_close_*`) and adjacent scribal echoes (`l2b_echo_*`) off every clean Act V token, recovering its canonical Layer-1 conceptual form.")
    lines.append("3. **42-Operator Periodic Table (`data/v13/operator_periodic.json`)**: Maps every token's `Onset`, `Tall_Core`, and `Terminal` onto its verified functional role:")
    lines.append("   - `[INIT:...]` / `[SW:...]` — Recipe-Start & Paragraph-Opener Initiators (`b`, `k`, `s`, `g-`, `o-`, `l-`, Group G2)")
    lines.append("   - `[THM:...]` — Operational Thermal Core Drivers (`th-`, `eh-`, `t`, `f`, Group G1)")
    lines.append("   - `[VERB:-qo]` — Procedural Action Verb Suffix (`-qo`, Group G1 Operational Driver)")
    lines.append("   - `[CAD:-x]` — Line-End Cadence Closers (`-q`, `-k`, `-l`, `-n`, `-h`, `-b`, `-s`, `-w`, `-u`, Group G4)")
    lines.append("   - `[MOD:...]` — Modal Register Switchers (`h-`, `p`, `-a`, `-g`, `-m`, Group G5)")
    lines.append("   - `[NOM:...]` — Citation-Nominal Catalog Tags (`a-`, `i-`, `d-`, `r-`, `n-`, `c-`, `m-`, `w-`, Group G3)")
    lines.append("   - `|x2]` — Consecutive stem-repetition / dosage iteration run")
    lines.append("4. **Cross-Act Grounded Stem Lexicon (`data/v13/inflection_lexicon.json`, `983` cross-act stems / Top `300` ranked dictionary + `S159` Spheres `R1–R9`)**: Links Act V stems directly back to their verified upstream visual-domain catalog origins:")
    lines.append("   - `BOT-Ia:Sxxx` — Act Ia Catalog Plant (`Q0` herbal folio)")
    lines.append("   - `BOT-Ib:Sxxx` — Act Ib Operative Plant (`Q1` prepared-herbal folio)")
    lines.append("   - `WHEEL:Sxxx` — Act II Cosmic / Calendar Wheel (`S115–S135`)")
    lines.append("   - `SPH:S159-Rk` — S159 Nine-Spheres Switchboard (`R1–R9`)")
    lines.append("   - `JAR:Sxxx` / `ORG:Sxxx` / `PHARM:Sxxx` — Act IV Tall Pharmacy Jar, Cut-Organ (Root/Bulb/Leaf), or Apothecary Entry (`S160–S183`)")
    lines.append("")

    # Section 2: Global Coverage & Archetype Summary
    lines.append("## 2. Global Grounding Coverage & Translated Archetypes (`324 / 324` Recipes)")
    lines.append("")
    lines.append("| Metric | Value | Scope / Contract |")
    lines.append("|---|---:|---|")
    lines.append(f"| Clean Star-Recipes Translated | **{summary['n_recipes']} / 324** (100.0%) | Exact parity with `closed_crib.json` (`CR001–CR324`) |")
    lines.append(f"| Clean Recipe-Word Slots | **{summary['total_clean_recipe_words']:,}** ({summary['unique_clean_word_ids']:,} unique IDs) | `0 / 186` flagged star-box leaks (`{summary['recipes_with_excised_star_box']}` recipes had W0 star-box excised) |")
    lines.append(f"| 42-Operator Grounding (Any `[T1]/[T2]`) | **{summary['global_any_42op_grounding_pct']:.2f}%** | Onset / Tall_Core / Terminal mapped to verified 42-operator periodic table |")
    lines.append(f"| Strict `[T1]` Operator OR Cross-Act Stem | **{summary['global_t1_op_or_stem_grounding_pct']:.2f}%** | `[T1]` (`q < 0.05`) operator or verified 983 cross-act stem |")
    lines.append(f"| Cross-Act Stem Grounding (`983` Stems) | **{summary['global_cross_act_983_grounding_pct']:.2f}%** | `{summary['global_cross_act_983_exact_pct']:.2f}%` exact stem + L1 peeled skeleton; `{summary['global_top300_dict_grounding_pct']:.2f}%` in Top-300 dictionary |")
    lines.append(f"| Dual Grounded (Operator AND Cross-Act Stem) | **{summary['global_dual_grounding_pct']:.2f}%** | Simultaneously carries verified functional operator + upstream catalog citation |")
    lines.append(f"| Inverse-`H2` Normalized Tokens (`tau* = 0.55`) | **{summary['global_l1_total_modified']:,}** ({summary['global_l1_total_modified_pct']:.2f}%) | Includes **{summary['global_l2_active_peels']:,}** ({summary['global_l2_active_peels_pct']:.2f}%) explicit boundary-wrapper & adjacent-echo peels |")
    lines.append("")

    lines.append("### Upstream Visual-Domain Citation Share Across All 324 Recipes")
    lines.append("")
    tot_c = sum(summary["origin_citation_counts"].values())
    lines.append("| Upstream Catalog Domain | Act V Citations | Share of Grounded Citations |")
    lines.append("|---|---:|---:|")
    for orig in ("Act Ib", "Act IV", "Act Ia", "Act II", "S159"):
        c = summary["origin_citation_counts"][orig]
        lines.append(f"| **{orig}** | {c:,} | {100.0 * c / max(1, tot_c):.2f}% |")
    lines.append("")

    lines.append("### Four Translated Procedural Archetypes (`324` Recipes)")
    lines.append("")
    lines.append("| Archetype | Recipes | Share | Red Star | Ochre Star | Ink Star | Hand `Q0` | Hand `Q1` |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    c_pig = stats_res["contingencies"]["archetype_x_pigment"]
    c_hnd = stats_res["contingencies"]["archetype_x_hand"]
    for arch in ARCHETYPE_ORDER:
        cnt = summary["archetype_counts"][arch]
        lines.append(
            f"| **{arch}** | {cnt} | {100.0 * cnt / 324.0:.1f}% | "
            f"{c_pig[arch]['red_painted']} | {c_pig[arch]['ochre_wash']} | {c_pig[arch]['unpainted_ink']} | "
            f"{c_hnd[arch]['Q0']} | {c_hnd[arch]['Q1']} |"
        )
    lines.append("")

    # Section 3: 5,000-Permutation BH FDR Statistical Scorecard
    lines.append("## 3. `5,000`-Permutation Statistical Scorecard (Exact Benjamini-Hochberg Step-Up FDR)")
    lines.append("")
    lines.append("Evidence tiers: **`[T1]`** = BH FDR `q < 0.05` (verified structural law), **`[T2]`** = raw `p < 0.05` only (exploratory), **`[T3]`** = honest null (`p >= 0.05`).")
    lines.append("")

    fam_titles = [
        ("family5_internal_template_laws", "Family 5: Internal Layer-1 Structural Template Laws (`5,000` Within-Recipe Shuffles)"),
        ("family1_star_pigment", "Family 1: Marginal Star Pigment (`Red` vs `Ochre` vs `Unpainted Ink`)"),
        ("family2_scribe_hand", "Family 2: Scribe Hand (`Q0` vs `Q1`)"),
        ("family3_quire20_position", "Family 3: Quire 20 Position (`103r–116r` & Pre-Gap `103–108` vs Post-Gap `111–116`)"),
        ("family4_motif_ordering", "Family 4: Layer-1 Translated Procedural Motif Ordering (`5,000` Within-Recipe Shuffles)"),
    ]
    for fkey, ftitle in fam_titles:
        rows = stats_res["fdr_families"][fkey]
        n_t1 = sum(1 for x in rows if x["tier"] == "[T1]")
        lines.append(f"### {ftitle} — `{n_t1} / {len(rows)}` `[T1]`")
        lines.append("")
        if fkey == "family4_motif_ordering":
            lines.append("| Tier | Motif | Obs | Null Mean | Lift | z-Score | Direction | Raw `p` | BH `q` |")
            lines.append("|---|---|---:|---:|---:|---:|---|---:|---:|")
            for x in sorted(rows, key=lambda r: (r["q_value"], r["p_value"])):
                lines.append(
                    f"| **{x['tier']}** | `{x['motif']}` ({x['description']}) | {x['observed']} | "
                    f"{x['null_mean']:.1f} | {x['lift_ratio']:.2f}x | {x['z_score']:+.2f} | {x['direction']} | "
                    f"{x['p_value']:.6f} | {x['q_value']:.6f} |"
                )
        else:
            lines.append("| Tier | Test | Effect Summary | Stat | Raw `p` | BH `q` |")
            lines.append("|---|---|---|---:|---:|---:|")
            for x in sorted(rows, key=lambda r: (r["q_value"], r["p_value"])):
                lines.append(
                    f"| **{x['tier']}** | {x['description']} | {x['effect_label']} | "
                    f"{x['statistic']:.4f} | {x['p_value']:.6f} | {x['q_value']:.6f} |"
                )
        lines.append("")

    # Showcase pointer
    lines.append("## 4. Plates & Flagship Illustrated Showcases")
    lines.append("")
    lines.append(f"- **Overview Plate**: `data/v14/plates/p14_formulary_324_overview.png` — Full 324-recipe structural anatomy across `103r–116r`, archetype distributions, grounding breakdown, and `5,000`-perm BH FDR scorecard.")
    lines.append(f"- **Sample Recipes Plate**: `data/v14/plates/p14_sample_translated_recipes.png` — Parchment strips, `G01–G21` glyph sprites, Layer-1 peeled tokens, and Structural English readings for flagship recipes: `{', '.join(showcase_ids)}`.")
    lines.append("")

    # Section 5: Complete Folio-by-Folio Translation Catalog of ALL 324 Recipes
    lines.append("## 5. Complete Folio-by-Folio Structural Translation Catalog (`CR001–CR324`)")
    lines.append("")
    by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in recipes:
        by_scan[rec["scan_id"]].append(rec)

    prev_fnum = None
    for sid in ACT5_RECIPE_SCANS:
        recs = by_scan.get(sid, [])
        if not recs:
            continue
        f0 = recs[0]
        if prev_fnum is not None and f0["folio_num"] - prev_fnum > 1:
            lines.append("> **CODICOLOGICAL GAP**: Missing Bifolium `109–110` (Excision Site between `108v [S195]` and `111r [S196]`).")
            lines.append("")
        prev_fnum = f0["folio_num"]

        lines.append(f"### Folio `{f0['folio']}` (`{sid}`) — Hand `{f0['hand']}` | `{len(recs)}` Clean Star-Recipes | Bifolium `{f0['bifolium_id']}`")
        lines.append("")
        for rec in recs:
            pig_lbl = PIGMENT_LABELS[rec["star_pigment"]]
            exc_tag = (
                f" | Excised Star-Box: `{rec['excised_star_word']['raw_text']}` (`{rec['excised_star_word']['word_id']}`)"
                if rec["excised_star_word"]
                else ""
            )
            star_badge = " ★FLAGSHIP" if rec["recipe_id"] in showcase_ids else ""
            lines.append(
                f"#### `{rec['recipe_id']}`{star_badge} — {rec['protocol_family']} "
                f"(`{rec['n_clean_words']}` words, `{rec['n_lines']}` lines | {pig_lbl} | "
                f"Ground: `{rec['token_grounding_pct']:.1f}%` T1 / `{rec['cross_act_stem_grounding_pct']:.1f}%` X-Act | "
                f"L1 Peels: `{rec['n_l1_peels']}`{exc_tag})"
            )
            lines.append(f"- **Plain Structural Reading**: {rec['plain_structural_reading']}")
            src_str = ", ".join(rec["linked_sources"]["top_cited"]) if rec["linked_sources"]["top_cited"] else "None"
            lines.append(f"- **Linked Upstream Folios**: {src_str}")
            lines.append(f"- **Clean Surface**: `{rec['clean_surface_text']}`")
            lines.append(f"- **Layer-1 Peeled**: `{rec['l1_peeled_text']}`")
            lines.append(f"- **Structural Gloss**: `{rec['structural_gloss_line']}`")
            lines.append("")

    BOOK_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Stage 6: Museum-Grade High-Resolution PIL Plates (>= 2200px wide)
# ---------------------------------------------------------------------------

def _load_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    paths = {
        "serif_bold": "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "serif": "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "sans_bold": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "sans": "/System/Library/Fonts/Supplemental/Arial.ttf",
        "mono_bold": "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        "mono": "/System/Library/Fonts/Supplemental/Courier New.ttf",
    }
    p = paths.get(kind, paths["sans"])
    if os.path.exists(p):
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _draw_rounded_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int] = CARD_BG,
    outline: tuple[int, int, int] = BORDER_SOFT,
    radius: int = 12,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    pad_x: int = 10,
    pad_y: int = 4,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    w = tw + 2 * pad_x
    h = th + 2 * pad_y + 2
    draw.rounded_rectangle((x, y, x + w, y + h), radius=8, fill=bg, outline=outline or fg, width=1)
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)
    return w


def render_overview_plate(
    recipes: list[dict[str, Any]],
    summary: dict[str, Any],
    stats_res: dict[str, Any],
) -> None:
    """Render Plate 1: p14_formulary_324_overview.png (2400 x 1680 px)."""
    W, H = 2400, 1680
    img = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(img)

    f_title = _load_font("serif_bold", 34)
    f_sub = _load_font("sans", 19)
    f_h2 = _load_font("serif_bold", 22)
    f_b16 = _load_font("sans_bold", 16)
    f_r15 = _load_font("sans", 15)
    f_b14 = _load_font("sans_bold", 14)
    f_r13 = _load_font("sans", 13)
    f_m13 = _load_font("mono_bold", 13)
    f_r12 = _load_font("sans", 12)
    f_kpi_v = _load_font("serif_bold", 28)
    f_kpi_l = _load_font("sans_bold", 13)

    # Top archival header banner
    draw.rectangle((0, 0, W, 138), fill=HEADER_BG)
    draw.text(
        (36, 20),
        "ACT V FORMULARY: COMPLETE ZERO-FABRICATION LAYER-1 STRUCTURAL TRANSLATION (324 RECIPES)",
        font=f_title,
        fill=(250, 245, 232),
    )
    draw.text(
        (36, 66),
        "Fusing Closed-Crib De-Contamination (0/186 Star Leaks) + Inverse-H2 (tau*=0.55) + 42-Operator Periodic Table + 983 Cross-Act Stems (S184-S206, 103r-116r)",
        font=f_sub,
        fill=(206, 198, 180),
    )
    # 5 KPI strip pills inside header
    kpis = [
        ("324 / 324", "Clean Recipes Translated", COL_FOREST),
        ("0 / 186", "Star-Box Leaks Verified", COL_TEAL),
        (f"{summary['global_t1_op_or_stem_grounding_pct']:.1f}%", "[T1] Op / Stem Grounded", COL_INDIGO),
        (f"{summary['global_cross_act_983_grounding_pct']:.1f}%", "Cross-Act Stem Grounded", COL_GOLD),
        (f"{summary['global_l2_active_peels']:,}", "Active L2 Boundary/Echo Peels", COL_CRIMSON),
    ]
    kx = 36
    for val, lbl, col in kpis:
        draw.rounded_rectangle((kx, 98, kx + 450, 130), radius=6, fill=(44, 46, 52), outline=col, width=2)
        draw.text((kx + 14, 102), val, font=f_b16, fill=(252, 246, 224))
        draw.text((kx + 125, 104), lbl, font=f_r15, fill=(214, 208, 194))
        kx += 468

    # ------------------------------------------------------------------
    # Panel A (Top-Left): Folio-by-Folio Upstream Source Anatomy (103r-116r)
    # ------------------------------------------------------------------
    pa = (32, 160, 1520, 860)
    _draw_rounded_card(draw, pa)
    draw.text((54, 178), "A. Folio-by-Folio Structural Anatomy Across Quire 20 (103r–116r, All 324 Recipes)", font=f_h2, fill=INK_DARK)
    draw.text(
        (54, 208),
        "Proportional upstream visual-domain source share per folio (Act Ia, Act Ib, Act IV Jars/Organs, Act II Wheels, S159 Spheres), Scribe Hand ribbon (Q0/Q1), and Excision Gap (109–110).",
        font=f_r13,
        fill=INK_MUTED,
    )

    # Legend for Panel A
    lx = 54
    ly = 236
    for orig, lbl in [
        ("Act Ia", "Act Ia Plants (Q0)"),
        ("Act Ib", "Act Ib Operative Plants (Q1)"),
        ("Act IV", "Act IV Jars/Cut-Organs"),
        ("Act II", "Act II Cosmic Wheels"),
        ("S159", "S159 Nine Spheres"),
    ]:
        draw.rectangle((lx, ly + 2, lx + 16, ly + 16), fill=ORIGIN_COLORS[orig])
        draw.text((lx + 22, ly), lbl, font=f_b14, fill=INK_DARK)
        lx += 235

    by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in recipes:
        by_scan[r["scan_id"]].append(r)

    chart_x0, chart_y0 = 90, 286
    chart_x1, chart_y1 = 1490, 742
    chart_h = chart_y1 - chart_y0
    # Horizontal grid lines (0%, 25%, 50%, 75%, 100%)
    for pct in (0, 25, 50, 75, 100):
        gy = chart_y1 - int(chart_h * pct / 100.0)
        draw.line((chart_x0, gy, chart_x1, gy), fill=(224, 218, 206), width=1)
        draw.text((48, gy - 8), f"{pct:3d}%", font=f_r12, fill=INK_MUTED)

    # 23 scans + 1 excision gap slot between S195 (108v) and S196 (111r)
    n_slots = len(ACT5_RECIPE_SCANS) + 1
    slot_w = (chart_x1 - chart_x0 - 20) / n_slots
    bar_w = int(slot_w * 0.72)

    orig_stack_order = ("Act Ia", "Act Ib", "Act IV", "Act II", "S159")
    slot_i = 0
    for sid in ACT5_RECIPE_SCANS:
        if sid == "S196":
            # Draw Missing Bifolium 109-110 gap marker
            gx0 = int(chart_x0 + 10 + slot_i * slot_w)
            gx1 = gx0 + bar_w
            draw.rectangle((gx0, chart_y0, gx1, chart_y1), fill=(244, 232, 228), outline=COL_CRIMSON, width=2)
            # Vertical label text
            draw.text((gx0 + 5, chart_y0 + 140), "GAP", font=f_b14, fill=COL_CRIMSON)
            draw.text((gx0 + 4, chart_y0 + 162), "109-", font=f_b14, fill=COL_CRIMSON)
            draw.text((gx0 + 4, chart_y0 + 182), "110", font=f_b14, fill=COL_CRIMSON)
            slot_i += 1

        recs = by_scan[sid]
        bx0 = int(chart_x0 + 10 + slot_i * slot_w)
        bx1 = bx0 + bar_w
        oc = Counter()
        for r in recs:
            for k, v in r["metrics"]["origin_counts"].items():
                oc[k] += v
        tot = max(1, sum(oc.values()))
        cur_y = chart_y1
        for orig in orig_stack_order:
            h_seg = int(round(chart_h * oc[orig] / tot))
            if h_seg > 0:
                draw.rectangle((bx0, cur_y - h_seg, bx1, cur_y), fill=ORIGIN_COLORS[orig])
                cur_y -= h_seg
        draw.rectangle((bx0, chart_y0, bx1, chart_y1), outline=BORDER_DARK, width=1)

        # Recipe count above bar
        draw.text((bx0 + 8, chart_y0 - 20), f"{len(recs)}", font=f_b14, fill=INK_DARK)

        # Hand ribbon below bar
        hand = recs[0]["hand"]
        h_col = COL_FOREST if hand == "Q0" else COL_INDIGO
        draw.rounded_rectangle((bx0, chart_y1 + 8, bx1, chart_y1 + 28), radius=4, fill=h_col)
        draw.text((bx0 + 8, chart_y1 + 11), hand, font=f_r12, fill=(255, 255, 255))

        # Folio & scan label
        fol = recs[0]["folio"]
        draw.text((bx0 + 2, chart_y1 + 34), fol, font=f_b14, fill=INK_DARK)
        draw.text((bx0 + 2, chart_y1 + 52), sid, font=f_r12, fill=INK_MUTED)

        # Mean -qo rate badge
        m_qo = float(np.mean([r["metrics"]["qo_rate"] for r in recs]))
        draw.text((bx0 + 2, chart_y1 + 70), f"{int(round(100*m_qo)):2d}%", font=f_r12, fill=COL_CRIMSON)
        slot_i += 1

    draw.text((44, chart_y1 + 70), "-qo:", font=f_b14, fill=COL_CRIMSON)
    draw.text((44, chart_y1 + 11), "Hand:", font=f_b14, fill=INK_DARK)

    # ------------------------------------------------------------------
    # Panel B (Top-Right): Translated Procedural Archetype Distribution
    # ------------------------------------------------------------------
    pb = (1544, 160, 2368, 860)
    _draw_rounded_card(draw, pb)
    draw.text((1566, 178), "B. Translated Procedural Archetypes (324 Recipes)", font=f_h2, fill=INK_DARK)
    draw.text(
        (1566, 208),
        "Breakdown of all 324 Layer-1 translated protocols by Star Pigment (Red / Ochre / Ink) & Scribe Hand (Q0 / Q1).",
        font=f_r13,
        fill=INK_MUTED,
    )

    c_pig = stats_res["contingencies"]["archetype_x_pigment"]
    c_hnd = stats_res["contingencies"]["archetype_x_hand"]
    ay = 248
    for arch in ARCHETYPE_ORDER:
        cnt = summary["archetype_counts"][arch]
        pct = 100.0 * cnt / 324.0
        acol = ARCHETYPE_COLORS[arch]
        draw.rounded_rectangle((1566, ay, 2346, ay + 132), radius=10, fill=CARD_ALT, outline=BORDER_SOFT, width=1)
        draw.rectangle((1566, ay + 8, 1576, ay + 124), fill=acol)
        draw.text((1590, ay + 10), arch, font=f_b16, fill=INK_DARK)
        draw.text((2160, ay + 10), f"{cnt:3d} ({pct:4.1f}%)", font=f_b16, fill=acol)

        # Star Pigment stacked horizontal bar
        draw.text((1590, ay + 40), "Stars:", font=f_b14, fill=INK_MID)
        bx = 1656
        bw_tot = 440
        for pig in PIGMENT_ORDER:
            pc = c_pig[arch][pig]
            seg_w = int(round(bw_tot * pc / max(1, cnt)))
            if seg_w > 0:
                draw.rectangle((bx, ay + 38, bx + seg_w, ay + 62), fill=PIGMENT_COLORS[pig])
                if seg_w >= 34:
                    draw.text((bx + 6, ay + 42), f"{pc}", font=f_r12, fill=(255, 255, 255))
                bx += seg_w
        draw.text(
            (2110, ay + 41),
            f"R:{c_pig[arch]['red_painted']}  O:{c_pig[arch]['ochre_wash']}  I:{c_pig[arch]['unpainted_ink']}",
            font=f_r12,
            fill=INK_MID,
        )

        # Scribe Hand stacked horizontal bar
        draw.text((1590, ay + 78), "Hand:", font=f_b14, fill=INK_MID)
        q0c, q1c = c_hnd[arch]["Q0"], c_hnd[arch]["Q1"]
        w_q0 = int(round(bw_tot * q0c / max(1, cnt)))
        w_q1 = bw_tot - w_q0
        draw.rectangle((1656, ay + 76, 1656 + w_q0, ay + 100), fill=COL_FOREST)
        draw.rectangle((1656 + w_q0, ay + 76, 1656 + bw_tot, ay + 100), fill=COL_INDIGO)
        if w_q0 >= 40:
            draw.text((1664, ay + 80), f"Q0: {q0c}", font=f_r12, fill=(255, 255, 255))
        if w_q1 >= 40:
            draw.text((1656 + w_q0 + 8, ay + 80), f"Q1: {q1c}", font=f_r12, fill=(255, 255, 255))
        draw.text((2110, ay + 79), f"Q0={100*q0c/max(1,cnt):.0f}% / Q1={100*q1c/max(1,cnt):.0f}%", font=f_r12, fill=INK_MID)
        ay += 146

    # Mini legend at bottom of Panel B
    draw.rectangle((1566, 834, 1580, 848), fill=COL_CRIMSON)
    draw.text((1586, 832), "Red Star", font=f_r13, fill=INK_DARK)
    draw.rectangle((1670, 834, 1684, 848), fill=COL_OCHRE)
    draw.text((1690, 832), "Ochre Star", font=f_r13, fill=INK_DARK)
    draw.rectangle((1790, 834, 1804, 848), fill=COL_SLATE)
    draw.text((1810, 832), "Unpainted Ink", font=f_r13, fill=INK_DARK)
    draw.rectangle((1936, 834, 1950, 848), fill=COL_FOREST)
    draw.text((1956, 832), "Hand Q0", font=f_r13, fill=INK_DARK)
    draw.rectangle((2046, 834, 2060, 848), fill=COL_INDIGO)
    draw.text((2066, 832), "Hand Q1", font=f_r13, fill=INK_DARK)

    # ------------------------------------------------------------------
    # Panel C (Bottom-Left): Grounding Coverage & Top Translated Motifs
    # ------------------------------------------------------------------
    pc = (32, 884, 1140, 1648)
    _draw_rounded_card(draw, pc)
    draw.text((54, 902), "C. Layer-1 Token Grounding & Procedural Motif Enrichment", font=f_h2, fill=INK_DARK)
    draw.text((54, 932), "Clean Act V recipe tokens (N = 9,835 slots, 0/186 star leaks) & top tested Layer-1 structural transitions.", font=f_r13, fill=INK_MUTED)

    bars = [
        ("Verified 42-Operator Periodic Table (Any)", summary["global_any_42op_grounding_pct"], COL_TEAL),
        ("Strict [T1] Operator OR 983 Cross-Act Stem", summary["global_t1_op_or_stem_grounding_pct"], COL_FOREST),
        ("Cross-Act Stem Grounded (983 Stems)", summary["global_cross_act_983_grounding_pct"], COL_GOLD),
        ("Dual Grounded (Operator AND Cross-Act Stem)", summary["global_dual_grounding_pct"], COL_INDIGO),
        ("Inverse-H2 Normalized vs Raw (L1+L2)", summary["global_l1_total_modified_pct"], COL_PLUM),
        ("Top-300 Ranked Dictionary Stems", summary["global_top300_dict_grounding_pct"], COL_OCHRE),
        ("Active Boundary-Wrapper & Echo Peels", summary["global_l2_active_peels_pct"], COL_CRIMSON),
    ]
    by = 968
    for lbl, val, col in bars:
        draw.text((54, by + 3), lbl, font=f_b14, fill=INK_DARK)
        bx0, bx1 = 448, 1020
        draw.rounded_rectangle((bx0, by, bx1, by + 24), radius=6, fill=CARD_ALT, outline=BORDER_SOFT)
        fw = int(round((bx1 - bx0) * min(100.0, val) / 100.0))
        if fw > 4:
            draw.rounded_rectangle((bx0, by, bx0 + fw, by + 24), radius=6, fill=col)
        draw.text((bx1 + 12, by + 3), f"{val:5.1f}%", font=f_b14, fill=col)
        by += 36

    # Internal Layer-1 Template Laws table inside bottom of Panel C
    draw.line((54, 1236, 1118, 1236), fill=BORDER_SOFT, width=2)
    draw.text((54, 1248), "Internal Layer-1 Structural Template Laws (5,000 Within-Recipe Shuffles, BH FDR)", font=f_b16, fill=INK_DARK)
    t_rows = sorted(stats_res["fdr_families"]["family5_internal_template_laws"], key=lambda x: (x["q_value"], -abs(x["z_score"])))[:8]
    my = 1280
    draw.rectangle((54, my, 1118, my + 28), fill=(232, 226, 212))
    draw.text((64, my + 6), "Tier", font=f_b14, fill=INK_DARK)
    draw.text((130, my + 6), "Internal Recipe Template Law (All 324 Recipes)", font=f_b14, fill=INK_DARK)
    draw.text((625, my + 6), "Effect Summary", font=f_b14, fill=INK_DARK)
    draw.text((875, my + 6), "Raw p", font=f_b14, fill=INK_DARK)
    draw.text((985, my + 6), "BH q-val", font=f_b14, fill=INK_DARK)
    my += 32
    for idx_m, mr in enumerate(t_rows):
        if idx_m % 2 == 1:
            draw.rectangle((54, my - 2, 1118, my + 34), fill=CARD_ALT)
        t_bg = COL_FOREST_BG if mr["tier"] == "[T1]" else (COL_GOLD_BG if mr["tier"] == "[T2]" else COL_SLATE_BG)
        t_fg = COL_FOREST if mr["tier"] == "[T1]" else (COL_GOLD if mr["tier"] == "[T2]" else COL_SLATE)
        _draw_pill(draw, 60, my + 2, mr["tier"], f_b14, t_bg, t_fg, pad_x=6, pad_y=2)
        ds_m = mr["description"]
        if len(ds_m) > 54:
            ds_m = ds_m[:51] + "..."
        draw.text((130, my + 6), ds_m, font=f_r13, fill=INK_DARK)
        draw.text((625, my + 6), mr["effect_label"], font=f_m13, fill=t_fg)
        draw.text((875, my + 6), f"{mr['p_value']:.4f}", font=f_m13, fill=INK_MID)
        draw.text((985, my + 6), f"{mr['q_value']:.4f}", font=f_m13, fill=t_fg)
        my += 39

    # ------------------------------------------------------------------
    # Panel D (Bottom-Right): 5,000-Permutation BH FDR Statistical Scorecard
    # ------------------------------------------------------------------
    pd = (1164, 884, 2368, 1648)
    _draw_rounded_card(draw, pd)
    draw.text((1186, 902), "D. 5,000-Permutation BH FDR Scorecard (Stars, Hands & Quire 20)", font=f_h2, fill=INK_DARK)
    draw.text(
        (1186, 932),
        "Key [T1] discoveries and honest [T3] nulls across Star Pigment, Scribe Hand (Q0/Q1), and Quire 20 Position/Excision Gap.",
        font=f_r13,
        fill=INK_MUTED,
    )

    # Curate top 15 most informative tests across Families 1, 2, 3 (omnibus + strongest hits + honest nulls)
    f1 = stats_res["fdr_families"]["family1_star_pigment"]
    f2 = stats_res["fdr_families"]["family2_scribe_hand"]
    f3 = stats_res["fdr_families"]["family3_quire20_position"]

    def pick_top(fam: list[dict[str, Any]], k: int, tag: str) -> list[tuple[str, dict[str, Any]]]:
        omni = [x for x in fam if "omnibus" in x["test_id"]]
        rest = sorted([x for x in fam if "omnibus" not in x["test_id"]], key=lambda r: (r["q_value"], r["p_value"]))
        out = [(tag, x) for x in omni[:1]]
        for x in rest:
            if len(out) >= k:
                break
            out.append((tag, x))
        return out

    score_rows = pick_top(f1, 5, "STARS") + pick_top(f2, 5, "HAND") + pick_top(f3, 5, "QUIRE")
    sy = 968
    draw.rectangle((1186, sy, 2346, sy + 28), fill=(232, 226, 212))
    draw.text((1194, sy + 6), "Tier", font=f_b14, fill=INK_DARK)
    draw.text((1258, sy + 6), "Fam", font=f_b14, fill=INK_DARK)
    draw.text((1334, sy + 6), "Hypothesis Tested (324 Clean Recipes)", font=f_b14, fill=INK_DARK)
    draw.text((1850, sy + 6), "Effect", font=f_b14, fill=INK_DARK)
    draw.text((2126, sy + 6), "Raw p", font=f_b14, fill=INK_DARK)
    draw.text((2236, sy + 6), "BH q", font=f_b14, fill=INK_DARK)
    sy += 34

    fam_cols = {"STARS": COL_CRIMSON, "HAND": COL_INDIGO, "QUIRE": COL_TEAL}
    for idx_s, (ftag, row) in enumerate(score_rows):
        if idx_s % 2 == 1:
            draw.rectangle((1186, sy - 3, 2346, sy + 36), fill=CARD_ALT)
        t_bg = COL_FOREST_BG if row["tier"] == "[T1]" else (COL_GOLD_BG if row["tier"] == "[T2]" else COL_SLATE_BG)
        t_fg = COL_FOREST if row["tier"] == "[T1]" else (COL_GOLD if row["tier"] == "[T2]" else COL_SLATE)
        _draw_pill(draw, 1192, sy + 2, row["tier"], f_b14, t_bg, t_fg, pad_x=6, pad_y=2)
        draw.text((1258, sy + 7), ftag, font=f_b14, fill=fam_cols[ftag])
        desc_s = row["description"]
        if len(desc_s) > 64:
            desc_s = desc_s[:61] + "..."
        draw.text((1334, sy + 7), desc_s, font=f_r13, fill=INK_DARK)
        eff_s = row["effect_label"]
        if len(eff_s) > 32:
            eff_s = eff_s[:29] + "..."
        draw.text((1850, sy + 7), eff_s, font=f_m13, fill=INK_MID)
        draw.text((2126, sy + 7), f"{row['p_value']:.4f}", font=f_m13, fill=INK_MID)
        draw.text((2236, sy + 7), f"{row['q_value']:.4f}", font=f_m13, fill=t_fg)
        sy += 42

    # Footer
    draw.text(
        (36, H - 24),
        "Phase 14 Track #1 (formulary-translator) | Zero-Fabrication Structural English | Exact Parity: closed_crib.json (324 recipes, 9,835 slots, 0/186 star leaks) & inverse_h2.json (tau*=0.55)",
        font=f_r12,
        fill=INK_MUTED,
    )

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    img.save(PLATE_OVERVIEW, format="PNG")


def _load_glyph_sprite(gid: str, target_h: int = 24) -> Image.Image | None:
    p = GLYPH_SPRITES_DIR / f"{gid}.png"
    if not p.exists():
        return None
    with Image.open(p) as im:
        g = im.convert("RGB")
        w, h = g.size
        nw = max(8, int(round(w * target_h / max(1, h))))
        return g.resize((nw, target_h), Image.Resampling.LANCZOS)


def _crop_recipe_parchment_strip(rec: dict[str, Any], out_w: int, out_h: int) -> Image.Image:
    """Crop the real parchment scan strip covering the marginal star + opening 1-2 lines."""
    scan_path = SCANS_DIR / f"{rec['scan_id']}.jpg"
    if not scan_path.exists():
        return Image.new("RGB", (out_w, out_h), CARD_ALT)

    toks = rec["_all_tokens"]
    first_lines = [t for t in toks if t["line_idx"] <= 1] or toks[:10]
    mx, my = rec["star_coords"]
    xs0 = [t["bbox"][0] for t in first_lines] + [mx - 36]
    ys0 = [t["bbox"][1] for t in first_lines] + [my - 36]
    xs1 = [t["bbox"][0] + t["bbox"][2] for t in first_lines] + [mx + 36]
    ys1 = [t["bbox"][1] + t["bbox"][3] for t in first_lines] + [my + 36]
    if rec["excised_star_word"]:
        eb = rec["excised_star_word"]["bbox"]
        xs0.append(eb[0]); ys0.append(eb[1])
        xs1.append(eb[0] + eb[2]); ys1.append(eb[1] + eb[3])

    with Image.open(scan_path) as im:
        sw, sh = im.size
        x0 = max(0, min(xs0) - 24)
        y0 = max(0, min(ys0) - 20)
        x1 = min(sw, max(xs1) + 28)
        y1 = min(sh, max(ys1) + 22)
        crop = im.crop((x0, y0, x1, y1)).convert("RGB")

    # Draw subtle indicator on star and excised star-box before scaling
    cdraw = ImageDraw.Draw(crop)
    sx, sy = mx - x0, my - y0
    cdraw.ellipse((sx - 24, sy - 24, sx + 24, sy + 24), outline=PIGMENT_COLORS[rec["star_pigment"]], width=4)
    if rec["excised_star_word"]:
        eb = rec["excised_star_word"]["bbox"]
        ex0, ey0 = eb[0] - x0, eb[1] - y0
        cdraw.rectangle((ex0 - 2, ey0 - 2, ex0 + eb[2] + 2, ey0 + eb[3] + 2), outline=COL_CRIMSON, width=3)

    # Fit into (out_w, out_h) preserving aspect ratio
    cw, ch = crop.size
    scale = min(out_w / max(1, cw), out_h / max(1, ch))
    nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (out_w, out_h), (235, 228, 212))
    ox = (out_w - nw) // 2
    oy = (out_h - nh) // 2
    canvas.paste(resized, (ox, oy))
    return canvas


def render_sample_recipes_plate(
    recipes: list[dict[str, Any]],
    showcase_ids: list[str],
) -> None:
    """Render Plate 2: p14_sample_translated_recipes.png (2400 x 2320 px)
    Showcasing 6 flagship translated recipes across Q0/Q1, Red/Ochre/Ink stars, and all 4 archetypes.
    """
    W, H = 2400, 2320
    img = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(img)

    f_title = _load_font("serif_bold", 34)
    f_sub = _load_font("sans", 18)
    f_h2 = _load_font("serif_bold", 21)
    f_b15 = _load_font("sans_bold", 15)
    f_r15 = _load_font("sans", 15)
    f_b13 = _load_font("sans_bold", 13)
    f_r13 = _load_font("sans", 13)
    f_m13 = _load_font("mono_bold", 13)
    f_m12 = _load_font("mono", 12)
    f_r12 = _load_font("sans", 12)

    draw.rectangle((0, 0, W, 118), fill=HEADER_BG)
    draw.text(
        (36, 18),
        "FLAGSHIP LAYER-1 STRUCTURAL TRANSLATIONS: 6 DE-CONTAMINATED ACT V RECIPES",
        font=f_title,
        fill=(250, 245, 232),
    )
    draw.text(
        (36, 64),
        "Real parchment strips (marginal stars circled; excised star-boxes boxed red) + G01-G21 glyph sprites + Inverse-H2 peeled Layer-1 tokens + Verified Structural English",
        font=f_sub,
        fill=(206, 198, 180),
    )

    # Color key strip at y=126
    legend_items = [
        ("INIT / SW", COL_INDIGO_BG, COL_INDIGO),
        ("THERMAL (th/eh/t/f)", COL_CRIMSON_BG, COL_CRIMSON),
        ("VERB:-qo", (245, 214, 210), (146, 26, 22)),
        ("BOT-Ia / BOT-Ib", COL_FOREST_BG, COL_FOREST),
        ("JAR / ORG / PHARM", COL_TEAL_BG, COL_TEAL),
        ("WHEEL / SPH:S159", COL_GOLD_BG, COL_GOLD),
        ("CADENCE CLOSER", COL_PLUM_BG, COL_PLUM),
        ("L2 PEEL STRIPPED", COL_OCHRE_BG, (148, 86, 10)),
    ]
    lx = 36
    for lbl, bg, fg in legend_items:
        pw = _draw_pill(draw, lx, 128, lbl, f_b13, bg, fg, pad_x=10, pad_y=4)
        lx += pw + 12

    rec_by_id = {r["recipe_id"]: r for r in recipes}
    card_h = 338
    y_cur = 172

    for rid in showcase_ids:
        rec = rec_by_id[rid]
        _draw_rounded_card(draw, (32, y_cur, W - 32, y_cur + card_h), radius=12)
        acol = ARCHETYPE_COLORS[rec["protocol_family"]]
        draw.rectangle((32, y_cur + 10, 42, y_cur + card_h - 10), fill=acol)

        # Card Header Row
        hx = 56
        hy = y_cur + 12
        draw.text(
            (hx, hy),
            f"{rec['recipe_id']}  |  Folio {rec['folio']} ({rec['scan_id']})",
            font=f_h2,
            fill=INK_DARK,
        )
        px = 390
        px += _draw_pill(draw, px, hy + 1, rec["protocol_family"], f_b13, CARD_ALT, acol) + 10
        h_col = COL_FOREST if rec["hand"] == "Q0" else COL_INDIGO
        px += _draw_pill(draw, px, hy + 1, f"Hand {rec['hand']}", f_b13, CARD_ALT, h_col) + 10
        p_col = PIGMENT_COLORS[rec["star_pigment"]]
        px += _draw_pill(draw, px, hy + 1, PIGMENT_LABELS[rec["star_pigment"]], f_b13, CARD_ALT, p_col) + 10
        px += _draw_pill(
            draw, px, hy + 1,
            f"Ground {rec['token_grounding_pct']:.0f}% T1 / {rec['cross_act_stem_grounding_pct']:.0f}% X-Act",
            f_b13, COL_FOREST_BG, COL_FOREST,
        ) + 10
        px += _draw_pill(draw, px, hy + 1, f"{rec['n_l1_peels']} L2 Peels", f_b13, COL_OCHRE_BG, (148, 86, 10)) + 10
        if rec["excised_star_word"]:
            _draw_pill(
                draw, px, hy + 1,
                f"Excised W0: {rec['excised_star_word']['raw_text']}",
                f_b13, COL_CRIMSON_BG, COL_CRIMSON,
            )

        # Left column: Real parchment crop strip
        strip_x, strip_y, strip_w, strip_h = 56, y_cur + 50, 740, 128
        strip = _crop_recipe_parchment_strip(rec, strip_w, strip_h)
        img.paste(strip, (strip_x, strip_y))
        draw.rectangle((strip_x, strip_y, strip_x + strip_w, strip_y + strip_h), outline=BORDER_DARK, width=2)
        draw.text((strip_x + 4, strip_y + strip_h + 4), "Parchment crop: marginal star circled; red box = excised star-glyph (if present)", font=f_r12, fill=INK_MUTED)

        # Right column: Interlinear token tiles (first 8 clean tokens) with G01-G21 sprites
        tx0 = 816
        ty0 = y_cur + 50
        toks = rec["_all_tokens"]
        # Pick first 7 tokens + final token (if > 8 tokens) so opener, middle, and closer are all visible!
        if len(toks) > 8:
            show_toks = toks[:7] + [toks[-1]]
            has_gap = True
        else:
            show_toks = toks[:8]
            has_gap = False

        tile_w = 184
        tile_gap = 8
        for ti, tok in enumerate(show_toks):
            tx = tx0 + ti * (tile_w + tile_gap)
            # Determine tile color from coarse tag / source
            ct = tok["coarse_tag"]
            if ct == "INIT":
                tbg, tfg = COL_INDIGO_BG, COL_INDIGO
            elif ct == "VERB_QO":
                tbg, tfg = (248, 222, 218), (146, 26, 22)
            elif ct == "THERMAL":
                tbg, tfg = COL_CRIMSON_BG, COL_CRIMSON
            elif ct == "CADENCE":
                tbg, tfg = COL_PLUM_BG, COL_PLUM
            elif ct == "BOT_REF":
                tbg, tfg = COL_FOREST_BG, COL_FOREST
            elif ct == "PHARM_REF":
                tbg, tfg = COL_TEAL_BG, COL_TEAL
            elif ct == "ASTRAL_REF":
                tbg, tfg = COL_GOLD_BG, COL_GOLD
            else:
                tbg, tfg = CARD_ALT, INK_MID

            bdr = (182, 116, 20) if tok["is_active_peel"] else BORDER_SOFT
            bdr_w = 2 if tok["is_active_peel"] else 1
            draw.rounded_rectangle((tx, ty0, tx + tile_w, ty0 + 132), radius=8, fill=tbg, outline=bdr, width=bdr_w)

            # Position label (W1..W7, W_end)
            pos_lbl = "W_end" if (has_gap and ti == 7) else f"W{ti+1}"
            draw.text((tx + 6, ty0 + 4), pos_lbl, font=f_r12, fill=INK_MUTED)
            if tok["is_active_peel"]:
                draw.text((tx + tile_w - 48, ty0 + 4), "PEEL", font=f_b13, fill=(148, 86, 10))

            # Render glyph sprites (up to 6 glyphs scaled cleanly)
            sx_sp = tx + 8
            sy_sp = ty0 + 22
            for gid in tok["gids"][:6]:
                sp = _load_glyph_sprite(gid, target_h=24)
                if sp is not None and sx_sp + sp.width <= tx + tile_w - 6:
                    # Multiply dark ink over tile bg for crisp parchment-like sprite blending
                    bg_patch = Image.new("RGB", sp.size, tbg)
                    blended = ImageChops.darker(bg_patch, sp)
                    img.paste(blended, (sx_sp, sy_sp))
                    sx_sp += sp.width + 2

            # Surface & L1 peeled strings
            surf_s = tok["surface"][:14]
            l1_s = tok["l1"][:14]
            draw.text((tx + 8, ty0 + 52), f"raw: {surf_s}", font=f_m12, fill=INK_DARK)
            l1_col = (148, 86, 10) if tok["l1"] != tok["surface"] else INK_MUTED
            draw.text((tx + 8, ty0 + 70), f"L1 : {l1_s}", font=f_m13, fill=l1_col)

            # Gloss tag (wrapped/trimmed cleanly)
            g_s = tok["gloss"]
            if len(g_s) > 22:
                g_s = g_s[:20] + "..]"
            draw.text((tx + 8, ty0 + 96), g_s, font=f_b13, fill=tfg)

        # Bottom row of card: Plain Structural English Reading + Linked Sources (full text, zero clipping)
        ry = y_cur + 200
        draw.rounded_rectangle((56, ry, W - 56, y_cur + card_h - 12), radius=8, fill=CARD_ALT, outline=BORDER_SOFT)
        wrapped = textwrap.wrap(f"STRUCTURAL READING: {rec['plain_structural_reading']}", width=212)
        for li, wline in enumerate(wrapped[:4]):
            draw.text((70, ry + 10 + li * 21), wline, font=f_b13 if li == 0 else f_r13, fill=INK_DARK)
        src_line = "LINKED UPSTREAM CATALOGS: " + (", ".join(rec["linked_sources"]["top_cited"][:7]) or "Procedural operators only")
        if len(src_line) > 212:
            src_line = src_line[:209] + "..."
        draw.text((70, y_cur + card_h - 32), src_line, font=f_r13, fill=COL_TEAL)

        y_cur += card_h + 15

    draw.text(
        (36, H - 22),
        "Phase 14 Track #1 (formulary-translator) | Zero-Fabrication Structural English Showcase | 6 Flagship Clean Act V Recipes spanning Q0/Q1, Red/Ochre/Ink Stars & All 4 Archetypes",
        font=f_r12,
        fill=INK_MUTED,
    )
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    img.save(PLATE_SAMPLES, format="PNG")


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    t0 = time.time()
    rng = np.random.default_rng(SEED)

    print("[formulary-translator] Stage 1-2: Loading & fusing 4 verified Layer-1 resources...")
    res = build_fused_resources()

    print("[formulary-translator] Stage 3: Translating all 324 clean Act V recipes...")
    recipes, global_summary = translate_all_324_recipes(res)
    motif_seqs = global_summary.pop("_motif_seqs")

    print("[formulary-translator] Stage 4: Running 5,000-permutation BH FDR analysis...")
    stats_res = run_statistical_analysis(recipes, motif_seqs, res["op_map"], rng)

    print("[formulary-translator] Stage 5: Selecting flagship 30 + showcase 6 recipes...")
    flagship_ids, showcase_ids = select_flagship_recipes(recipes)
    flagship_set = set(flagship_ids)

    print("[formulary-translator] Stage 6: Writing ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md...")
    write_translation_book_md(recipes, global_summary, stats_res, showcase_ids)

    print("[formulary-translator] Stage 7: Rendering 2 museum-grade high-res PIL plates...")
    render_overview_plate(recipes, global_summary, stats_res)
    render_sample_recipes_plate(recipes, showcase_ids)

    # Compact JSON serialization (< 2.5 MB): keep full token arrays for top 30 flagship recipes only
    json_recipes: list[dict[str, Any]] = []
    for rec in recipes:
        entry = {k: v for k, v in rec.items() if k != "_all_tokens"}
        if rec["recipe_id"] in flagship_set:
            entry["is_flagship"] = True
            entry["tokens"] = [
                {
                    "word_id": t["word_id"],
                    "line_idx": t["line_idx"],
                    "surface": t["surface"],
                    "l1": t["l1"],
                    "stem": t["stem"],
                    "gids": t["gids"],
                    "l2_action": t["l2_action"],
                    "is_active_peel": t["is_active_peel"],
                    "primary_op_role": t["primary_op_role"],
                    "source_short": t["source_short"],
                    "source_prose": t["source_prose"],
                    "in_top300_dict": t["in_top300_dict"],
                    "gloss": t["gloss"],
                }
                for t in rec["_all_tokens"]
            ]
        else:
            entry["is_flagship"] = False
        json_recipes.append(entry)

    # Collect headline [T1] breakthroughs & honest [T3] nulls
    t1_hits = []
    honest_nulls = []
    for fk, rows in stats_res["fdr_families"].items():
        for row in rows:
            item = {
                "family": fk,
                "test_id": row["test_id"],
                "description": row["description"],
                "p_value": row["p_value"],
                "q_value": row["q_value"],
                "tier": row["tier"],
            }
            if row["tier"] == "[T1]":
                t1_hits.append(item)
            elif "omnibus" in row["test_id"] or row["q_value"] >= 0.25:
                honest_nulls.append(item)

    payload = {
        "metadata": {
            "phase": "Phase 14",
            "track_id": "formulary-translator",
            "title": "Complete Zero-Fabrication Layer-1 Structural Translation Book of All 324 Clean Act V Recipes",
            "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "seed": SEED,
            "n_permutations": N_PERM,
            "tau_inverse_h2": 0.55,
            "beta_bigram_inverse_h2": 0.45,
            "strict_zero_reference_firewall": True,
            "decontamination_contract": {
                "flagged_csv": "data/v9/memory/flagged_tokens.csv",
                "flagged_word_ids_excluded": 186,
                "flagged_leak_count": 0,
                "closed_crib_parity_verified": True,
                "inverse_h2_action_parity_verified": True,
            },
            "runtime_seconds": round(time.time() - t0, 2),
            "outputs": {
                "json": "data/v14/formulary_324.json",
                "book_md": "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md",
                "plate_overview": "data/v14/plates/p14_formulary_324_overview.png",
                "plate_samples": "data/v14/plates/p14_sample_translated_recipes.png",
            },
        },
        "global_summary": global_summary,
        "headline_verdict": {
            "n_t1_breakthroughs": len(t1_hits),
            "t1_breakthroughs": t1_hits[:20],
            "honest_null_highlights": honest_nulls[:10],
        },
        "statistical_analysis": stats_res,
        "flagship_30_ids": flagship_ids,
        "showcase_6_ids": showcase_ids,
        "recipes": json_recipes,
    }

    print("[formulary-translator] Writing data/v14/formulary_324.json atomically...")
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    tmp_json = OUT_JSON.with_suffix(".json.tmp")
    tmp_json.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp_json, OUT_JSON)
    sz_mb = OUT_JSON.stat().st_size / (1024 * 1024)
    print(f"[formulary-translator] DONE in {time.time() - t0:.2f}s | JSON size: {sz_mb:.2f} MB | T1 hits: {len(t1_hits)}")
    print("  Archetypes:", global_summary["archetype_counts"])
    print("  Grounding :", {
        "any_42op": global_summary["global_any_42op_grounding_pct"],
        "t1_or_stem": global_summary["global_t1_op_or_stem_grounding_pct"],
        "xact_983": global_summary["global_cross_act_983_grounding_pct"],
        "top300": global_summary["global_top300_dict_grounding_pct"],
        "active_peels": global_summary["global_l2_active_peels"],
    })
    for h in t1_hits:
        print(f"  [T1] {h['family']} | {h['test_id']}: p={h['p_value']:.6f}, q={h['q_value']:.6f} ({h['description']})")


if __name__ == "__main__":
    main()
