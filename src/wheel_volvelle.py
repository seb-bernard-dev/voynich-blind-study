#!/usr/bin/env python3
"""
Phase 4 — Attack 2: Radial Wheels (S115–S135, S041, S159) as Physical
Volvelle / Combinatory Lookup Keys.

Empirically tests three falsifiable hypotheses purely from extracted glyph
transcriptions, polar pixel geometry, and statistical permutation controls:

  1. Rotatable Concentric Volvelle Alignment Test (5,000 perms + BH FDR):
     Bins tokens/labels by (ring_depth, angle_deg) and sweeps angular offsets
     delta_theta in [0, 360) in 5-deg steps to test whether radially aligned
     tuples across inner/outer rings generate attested body-paragraph compound
     words (prefix+core+suffix / u+v), adjacent collocations, or shared stems
     significantly above ring-shuffled max-statistic nulls.

  2. Angular Step / Cipher-Cylinder Transition Test (5,000 perms + BH FDR):
     Tests whether adjacent word pairs (w_t, w_{t+1}) in body paragraphs
     (S145 conduits, S184..S206 starred recipes, S163..S183 jar catalogs,
     and full non-wheel body corpus) correspond to fixed angular steps
     (theta -> theta + delta_theta) along wheel rings/labels.

  3. Wheel-Sector <-> Starred-Paragraph Index Mapping (5,000 perms + BH FDR):
     Tests whether the starred paragraphs (S184..S206) align by sequence
     order (incl. circular phase), rare-stem signature, or structural
     transition signature with the radial sectors of S115..S135.

Strict quarantine: zero external alphabets, historical theories, or hardcoded
linguistic labels. All JSON outputs are written atomically (.tmp + os.replace).
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
V3_DIR = DATA_DIR / "v3"
V4_DIR = DATA_DIR / "v4"
PLATES_DIR = V4_DIR / "plates"

WHEEL_SCANS: Tuple[str, ...] = (
    "S041",
    "S115",
    "S122",
    "S123",
    "S124",
    "S125",
    "S126",
    "S127",
    "S128",
    "S129",
    "S130",
    "S131",
    "S132",
    "S133",
    "S134",
    "S135",
    "S159",
)
WHEEL_SCAN_SET = set(WHEEL_SCANS)
CORE_VOLVELLE_SCANS = tuple(f"S{i:03d}" for i in range(115, 136) if f"S{i:03d}" in WHEEL_SCAN_SET)
STARRED_SCANS = tuple(f"S{i:03d}" for i in range(184, 207))
JAR_SCANS = tuple(f"S{i:03d}" for i in range(163, 184))
CONDUIT_SCANS = tuple(f"S{i:03d}" for i in range(136, 159))

DELTA_STEP_DEG = 5.0
N_OFFSETS = int(round(360.0 / DELTA_STEP_DEG))  # 72
OFFSET_GRID = np.arange(N_OFFSETS, dtype=np.float64) * DELTA_STEP_DEG
DEFAULT_N_PERMS = 5000


# ---------------------------------------------------------------------------
# Utilities: Atomic I/O, BH FDR, Circular Stats
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, payload: Any) -> None:
    """Atomically write JSON via sibling .tmp file and os.replace()."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, path)


def benjamini_hochberg(p_values: Sequence[float]) -> List[float]:
    """Exact step-up Benjamini-Hochberg FDR adjustment, preserving input order."""
    m = len(p_values)
    if m == 0:
        return []
    arr = np.asarray(p_values, dtype=np.float64)
    arr = np.clip(arr, 0.0, 1.0)
    order = np.argsort(arr)
    ranked = arr[order]
    ranks = np.arange(1, m + 1, dtype=np.float64)
    adj = ranked * (m / ranks)
    # Enforce monotonicity from largest p downward
    for i in range(m - 2, -1, -1):
        if adj[i] > adj[i + 1]:
            adj[i] = adj[i + 1]
    adj = np.clip(adj, 0.0, 1.0)
    out = np.empty(m, dtype=np.float64)
    out[order] = adj
    return [float(x) for x in out]


def mc_pvalue(null_vals: np.ndarray, obs: float) -> float:
    """Exact Phipson-Smyth upper-tail Monte Carlo permutation p-value."""
    n = int(null_vals.size)
    if n == 0:
        return 1.0
    ge = int(np.sum(null_vals >= obs - 1e-12))
    return float((ge + 1) / (n + 1))


def circ_diff_deg(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Signed circular difference (a - b) wrapped to [0, 360)."""
    return (a - b) % 360.0


def circ_dist_deg(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Unsigned shortest angular distance on the circle in [0, 180]."""
    d = np.abs(a - b) % 360.0
    return np.minimum(d, 360.0 - d)


def word_text(rec: Dict[str, Any]) -> str:
    """Prefer v4_text when present and non-empty, else fallback to text."""
    t = rec.get("v4_text")
    if isinstance(t, str) and t:
        return t
    t2 = rec.get("text")
    return t2 if isinstance(t2, str) else ""


def word_stem_fallback(
    w: str,
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
) -> Tuple[str, str, str]:
    """Decompose word into (prefix, stem, suffix) using empirical v3 lexicon rules."""
    if not w:
        return ("", "", "")
    p = word_parses.get(w)
    if isinstance(p, dict) and p.get("stem"):
        return (str(p.get("prefix", "")), str(p.get("stem", "")), str(p.get("suffix", "")))
    pfx = ""
    rest = w
    for cand in prefixes:
        if len(rest) > len(cand) and rest.startswith(cand):
            pfx = cand
            rest = rest[len(cand):]
            break
    sfx = ""
    for cand in suffixes:
        if len(rest) > len(cand) and rest.endswith(cand):
            sfx = cand
            rest = rest[:-len(cand)]
            break
    return (pfx, rest if rest else w, sfx)


# ---------------------------------------------------------------------------
# Data Loading (v4 preferred, clean v3 fallback)
# ---------------------------------------------------------------------------

def load_inputs(
    prefer_v4: bool = True,
) -> Dict[str, Any]:
    """Load corpus, labels, morphology parses, chronometry wheel geometry, optional dedrifted stream."""
    corpus_path = V4_DIR / "corpus_v4.json" if (prefer_v4 and (V4_DIR / "corpus_v4.json").exists()) else V3_DIR / "corpus_v3.json"
    labels_path = V4_DIR / "labels_v4.json" if (prefer_v4 and (V4_DIR / "labels_v4.json").exists()) else V3_DIR / "labels_v3.json"
    sem_path = V3_DIR / "grounded_semantics_v3.json"
    chrono_path = DATA_DIR / "chronometry" / "results.json"
    dedrift_path = V4_DIR / "dedrifted_stream.json"

    with open(corpus_path, encoding="utf-8") as f:
        corpus = json.load(f)
    with open(labels_path, encoding="utf-8") as f:
        labels_doc = json.load(f)

    word_parses: Dict[str, Dict[str, Any]] = {}
    prefixes: List[str] = []
    suffixes: List[str] = []
    if sem_path.exists():
        with open(sem_path, encoding="utf-8") as f:
            sem = json.load(f)
        vm = sem.get("v3_morphology", {})
        word_parses = vm.get("word_parses", {}) or {}
        prefixes = sorted(
            [str(x["affix"]) for x in vm.get("prefixes", []) if x.get("affix")],
            key=len,
            reverse=True,
        )
        suffixes = sorted(
            [str(x["affix"]) for x in vm.get("suffixes", []) if x.get("affix")],
            key=len,
            reverse=True,
        )

    wheel_geoms: Dict[str, Dict[str, Any]] = {}
    if chrono_path.exists():
        with open(chrono_path, encoding="utf-8") as f:
            ch = json.load(f)
        for w in ch.get("test2_circular_wheels", {}).get("wheels", []):
            sid = w.get("scan_id")
            if sid:
                wheel_geoms[sid] = w.get("geometry", {}) or {}

    dedrifted: Optional[Dict[str, Any]] = None
    dedrift_map: Dict[str, str] = {}
    if dedrift_path.exists():
        try:
            with open(dedrift_path, encoding="utf-8") as f:
                dedrifted = json.load(f)
            # Support flexible schema (tokens list, word_id map, or pages dict)
            if isinstance(dedrifted.get("tokens"), list):
                for rec in dedrifted["tokens"]:
                    wid = rec.get("word_id")
                    core = rec.get("core_stem") or rec.get("residual_stem") or rec.get("core") or rec.get("stem")
                    if wid and isinstance(core, str) and core:
                        dedrift_map[wid] = core
            elif isinstance(dedrifted.get("by_word_id"), dict):
                for wid, val in dedrifted["by_word_id"].items():
                    if isinstance(val, str) and val:
                        dedrift_map[wid] = val
                    elif isinstance(val, dict):
                        core = val.get("core_stem") or val.get("residual_stem") or val.get("core") or val.get("stem")
                        if isinstance(core, str) and core:
                            dedrift_map[wid] = core
            elif isinstance(dedrifted.get("pages"), dict):
                for pg in dedrifted["pages"].values():
                    for ln in pg.get("lines", []):
                        for rec in ln.get("words", []):
                            wid = rec.get("word_id")
                            core = rec.get("core_stem") or rec.get("residual_stem") or rec.get("core") or rec.get("stem")
                            if wid and isinstance(core, str) and core:
                                dedrift_map[wid] = core
        except Exception:
            dedrifted = None
            dedrift_map = {}

    return {
        "corpus_path": str(corpus_path),
        "labels_path": str(labels_path),
        "corpus_version": corpus.get("version", corpus_path.stem),
        "dedrifted_path": str(dedrift_path) if dedrifted is not None and dedrift_map else None,
        "dedrift_map": dedrift_map,
        "corpus": corpus,
        "labels": labels_doc.get("labels", []),
        "word_parses": word_parses,
        "prefixes": prefixes,
        "suffixes": suffixes,
        "wheel_geoms": wheel_geoms,
    }


# ---------------------------------------------------------------------------
# Wheel Geometry & Polar Token Extraction
# ---------------------------------------------------------------------------

def _fit_wheel_center_from_labels(label_pts: Sequence[Dict[str, Any]]) -> Optional[Tuple[float, float, float]]:
    """Recover (cx, cy, r_outer) from labels that carry bbox, radial_norm_r, and angle_deg."""
    xs, ys, rs, angs = [], [], [], []
    for l in label_pts:
        bb = l.get("bbox")
        r = l.get("radial_norm_r")
        a = l.get("angle_deg")
        if not bb or r is None or a is None or float(r) < 0.08:
            continue
        xs.append(bb[0] + bb[2] * 0.5)
        ys.append(bb[1] + bb[3] * 0.5)
        rs.append(float(r))
        angs.append(math.radians(float(a)))
    if len(xs) < 2:
        return None
    X = np.asarray(xs, dtype=np.float64)
    Y = np.asarray(ys, dtype=np.float64)
    R = np.asarray(rs, dtype=np.float64)
    C = np.cos(angs)
    S = np.sin(angs)
    # Solve X_i = cx + r_outer * R_i * cos(a_i), Y_i = cy + r_outer * R_i * sin(a_i)
    A = np.zeros((2 * len(X), 3), dtype=np.float64)
    b = np.zeros(2 * len(X), dtype=np.float64)
    A[0::2, 0] = 1.0
    A[0::2, 2] = R * C
    b[0::2] = X
    A[1::2, 1] = 1.0
    A[1::2, 2] = R * S
    b[1::2] = Y
    try:
        sol, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
        cx, cy, r_outer = float(sol[0]), float(sol[1]), float(sol[2])
        if r_outer > 20.0 and np.isfinite(cx) and np.isfinite(cy):
            return (cx, cy, r_outer)
    except Exception:
        return None
    return None


def _assign_ring_bins_3(r_norm: float) -> int:
    """Standardized 3-ring radial depth across wheels: 0=inner, 1=mid, 2=outer."""
    if r_norm < 0.55:
        return 0
    if r_norm < 0.85:
        return 1
    return 2


def extract_wheel_tokens(
    corpus: Dict[str, Any],
    labels: Sequence[Dict[str, Any]],
    wheel_geoms: Dict[str, Dict[str, Any]],
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
    dedrift_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Build unified polar token catalog for all 17 verified wheel scans.

    Each sub-wheel is keyed as f"{scan_id}_W{wheel_idx}". Tokens include both
    labels_v3/v4 (with exact radial_norm_r, angle_deg, sector_idx) and corpus
    polar_ring / diagram_label / wheel-interior words projected onto the same
    physical wheel centers.
    """
    dedrift_map = dedrift_map or {}
    subwheels: Dict[str, Dict[str, Any]] = {}
    all_tokens: List[Dict[str, Any]] = []

    # 1. Group labels with polar coordinates by (scan_id, wheel_idx)
    labels_by_scan: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for l in labels:
        sid = l.get("scan_id")
        if sid in WHEEL_SCAN_SET:
            labels_by_scan[sid].append(l)

    centers_by_scan: Dict[str, List[Tuple[str, float, float, float]]] = defaultdict(list)

    for sid in WHEEL_SCANS:
        l_list = labels_by_scan.get(sid, [])
        by_widx: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for l in l_list:
            if l.get("radial_norm_r") is not None and l.get("angle_deg") is not None:
                widx = int((l.get("obj_traits") or {}).get("wheel_idx", 0))
                by_widx[widx].append(l)

        geom = wheel_geoms.get(sid, {})
        for widx, pts in sorted(by_widx.items()):
            wkey = f"{sid}_W{widx}"
            fit = _fit_wheel_center_from_labels(pts)
            if fit is None and geom.get("center_x") is not None and geom.get("r_outer"):
                fit = (float(geom["center_x"]), float(geom["center_y"]), float(geom["r_outer"]))
            if fit is None:
                continue
            cx, cy, r_outer = fit
            # Prefer chronometry center for single-wheel scans if fit residual is large
            if len(by_widx) == 1 and geom.get("is_wheel") and geom.get("r_outer"):
                gcx, gcy, gro = float(geom["center_x"]), float(geom["center_y"]), float(geom["r_outer"])
                if math.hypot(gcx - cx, gcy - cy) < 0.25 * max(r_outer, gro):
                    cx, cy, r_outer = gcx, gcy, max(r_outer, gro)

            centers_by_scan[sid].append((wkey, cx, cy, r_outer))
            subwheels[wkey] = {
                "wheel_key": wkey,
                "scan_id": sid,
                "wheel_idx": widx,
                "cx": round(cx, 2),
                "cy": round(cy, 2),
                "r_outer": round(r_outer, 2),
                "ring_radii": [round(float(x), 1) for x in geom.get("ring_radii", [])] if len(by_widx) == 1 else [],
                "tokens": [],
            }

        # Fallback for scans with chronometry geometry but no radial labels (e.g. S041)
        if not centers_by_scan[sid] and geom.get("center_x") is not None and geom.get("r_outer"):
            wkey = f"{sid}_W0"
            cx, cy, r_outer = float(geom["center_x"]), float(geom["center_y"]), float(geom["r_outer"])
            centers_by_scan[sid].append((wkey, cx, cy, r_outer))
            subwheels[wkey] = {
                "wheel_key": wkey,
                "scan_id": sid,
                "wheel_idx": 0,
                "cx": round(cx, 2),
                "cy": round(cy, 2),
                "r_outer": round(r_outer, 2),
                "ring_radii": [round(float(x), 1) for x in geom.get("ring_radii", [])],
                "tokens": [],
            }

    # Helper to track bboxes for deduplication per scan
    seen_bboxes: Dict[str, List[Tuple[float, float, str]]] = defaultdict(list)

    # 2. Insert label tokens first (carry richer role metadata)
    for sid in WHEEL_SCANS:
        wlist = centers_by_scan.get(sid, [])
        if not wlist:
            continue
        for l in labels_by_scan.get(sid, []):
            txt = word_text(l).strip()
            if not txt:
                continue
            bb = l.get("bbox")
            if not bb:
                continue
            bx, by = bb[0] + bb[2] * 0.5, bb[1] + bb[3] * 0.5
            r_norm = l.get("radial_norm_r")
            ang = l.get("angle_deg")
            widx = int((l.get("obj_traits") or {}).get("wheel_idx", 0))
            wkey = f"{sid}_W{widx}"
            if wkey not in subwheels or r_norm is None or ang is None:
                # Assign nearest subwheel
                best = min(wlist, key=lambda t: math.hypot(bx - t[1], by - t[2]))
                wkey, cx, cy, r_outer = best
                dx, dy = bx - cx, by - cy
                r_norm = math.hypot(dx, dy) / max(r_outer, 1.0)
                ang = (math.degrees(math.atan2(dy, dx))) % 360.0
            else:
                r_norm = float(r_norm)
                ang = float(ang) % 360.0

            # Multi-word label handling: keep individual whitespace-split tokens if any
            subwords = [sw for sw in txt.split() if sw]
            for j, sw in enumerate(subwords):
                pfx, stem, sfx = word_stem_fallback(sw, word_parses, prefixes, suffixes)
                rec = {
                    "token_id": f"{l.get('label_id', 'L')}_{j}",
                    "scan_id": sid,
                    "wheel_key": wkey,
                    "source": "label",
                    "object_role": l.get("object_role", "wheel_label"),
                    "text": sw,
                    "prefix": pfx,
                    "stem": stem,
                    "suffix": sfx,
                    "core": dedrift_map.get(l.get("label_id", ""), stem),
                    "angle_deg": float(ang),
                    "radial_norm_r": float(r_norm),
                    "ring_3": _assign_ring_bins_3(float(r_norm)),
                    "ring_native": -1,  # filled below
                    "sector_idx": int(l["sector_idx"]) if l.get("sector_idx") is not None else int(ang // 30.0) % 12,
                    "line_idx": -1,
                    "cx": float(bx),
                    "cy": float(by),
                }
                subwheels[wkey]["tokens"].append(rec)
                all_tokens.append(rec)
                seen_bboxes[sid].append((bx, by, sw))

    # 3. Project corpus polar_ring, diagram_label, and wheel-scan words
    pages = corpus.get("pages", {})
    for sid in WHEEL_SCANS:
        pg = pages.get(sid)
        wlist = centers_by_scan.get(sid, [])
        if not pg or not wlist:
            continue
        is_single_main_wheel = len(wlist) == 1 and sid in ("S115", "S128", "S129", "S135")
        for ln in pg.get("lines", []):
            ctx = ln.get("context", "paragraph")
            lidx = int(ln.get("line_idx", -1))
            if ctx not in ("polar_ring", "diagram_label") and not is_single_main_wheel:
                continue
            for w in ln.get("words", []):
                txt = word_text(w).strip()
                bb = w.get("bbox")
                if not txt or not bb:
                    continue
                bx, by = bb[0] + bb[2] * 0.5, bb[1] + bb[3] * 0.5
                # Deduplicate near-identical label bbox + text
                is_dup = False
                for sx, sy, st in seen_bboxes[sid]:
                    if st == txt and math.hypot(bx - sx, by - sy) < 18.0:
                        is_dup = True
                        break
                if is_dup:
                    continue
                # Assign nearest subwheel within 1.40 * r_outer
                best = min(wlist, key=lambda t: math.hypot(bx - t[1], by - t[2]))
                wkey, cx, cy, r_outer = best
                dx, dy = bx - cx, by - cy
                dist = math.hypot(dx, dy)
                r_norm = dist / max(r_outer, 1.0)
                if r_norm > 1.40 and ctx != "polar_ring":
                    continue
                ang = (math.degrees(math.atan2(dy, dx))) % 360.0
                pfx, stem, sfx = word_stem_fallback(txt, word_parses, prefixes, suffixes)
                wid = w.get("word_id", "")
                rec = {
                    "token_id": wid or f"{sid}_L{lidx}_{int(bx)}_{int(by)}",
                    "scan_id": sid,
                    "wheel_key": wkey,
                    "source": ctx,
                    "object_role": ctx,
                    "text": txt,
                    "prefix": pfx,
                    "stem": stem,
                    "suffix": sfx,
                    "core": dedrift_map.get(wid, stem),
                    "angle_deg": float(ang),
                    "radial_norm_r": float(r_norm),
                    "ring_3": _assign_ring_bins_3(float(r_norm)),
                    "ring_native": lidx if ctx == "polar_ring" else -1,
                    "sector_idx": int(ang // 30.0) % 12,
                    "line_idx": lidx,
                    "cx": float(bx),
                    "cy": float(by),
                }
                subwheels[wkey]["tokens"].append(rec)
                all_tokens.append(rec)
                seen_bboxes[sid].append((bx, by, txt))

    # 4. Assign native concentric ring indices per subwheel using polar_ring bands or radial quantiles
    for wkey, sw in subwheels.items():
        toks = sw["tokens"]
        if not toks:
            sw["n_rings_native"] = 0
            continue
        # Separate polar_ring line_idx clusters by their mean radius (inner->outer)
        pr_lines: Dict[int, List[float]] = defaultdict(list)
        for t in toks:
            if t["source"] == "polar_ring" and t["line_idx"] >= 0:
                pr_lines[t["line_idx"]].append(t["radial_norm_r"])
        if len(pr_lines) >= 2:
            # Sort rings inner->outer
            sorted_l = sorted(pr_lines.items(), key=lambda kv: float(np.median(kv[1])))
            ring_centers = [float(np.median(vals)) for _, vals in sorted_l]
            line_to_ridx = {lidx: i for i, (lidx, _) in enumerate(sorted_l)}
            for t in toks:
                if t["source"] == "polar_ring" and t["line_idx"] in line_to_ridx:
                    t["ring_native"] = line_to_ridx[t["line_idx"]]
                else:
                    # Assign to nearest concentric band
                    t["ring_native"] = int(np.argmin([abs(t["radial_norm_r"] - c) for c in ring_centers]))
            sw["n_rings_native"] = len(ring_centers)
            sw["native_ring_radii_norm"] = [round(c, 3) for c in ring_centers]
        else:
            # Quantile 3-ring split if spread is broad, else 2-ring split
            rs = np.array([t["radial_norm_r"] for t in toks], dtype=np.float64)
            spread = float(np.percentile(rs, 90) - np.percentile(rs, 10))
            if len(toks) >= 12 and spread >= 0.30:
                q1, q2 = float(np.percentile(rs, 33.3)), float(np.percentile(rs, 66.7))
                for t in toks:
                    t["ring_native"] = 0 if t["radial_norm_r"] < q1 else (1 if t["radial_norm_r"] < q2 else 2)
                sw["n_rings_native"] = 3
                sw["native_ring_radii_norm"] = [
                    round(float(np.median(rs[rs < q1])), 3) if np.any(rs < q1) else 0.0,
                    round(float(np.median(rs[(rs >= q1) & (rs < q2)])), 3) if np.any((rs >= q1) & (rs < q2)) else 0.0,
                    round(float(np.median(rs[rs >= q2])), 3) if np.any(rs >= q2) else 0.0,
                ]
            elif len(toks) >= 6 and spread >= 0.15:
                med = float(np.median(rs))
                for t in toks:
                    t["ring_native"] = 0 if t["radial_norm_r"] < med else 1
                sw["n_rings_native"] = 2
                sw["native_ring_radii_norm"] = [
                    round(float(np.median(rs[rs < med])), 3),
                    round(float(np.median(rs[rs >= med])), 3),
                ]
            else:
                for t in toks:
                    t["ring_native"] = 0
                sw["n_rings_native"] = 1
                sw["native_ring_radii_norm"] = [round(float(np.median(rs)), 3)]

        sw["n_tokens"] = len(toks)
        sw["n_polar_ring"] = sum(1 for t in toks if t["source"] == "polar_ring")
        sw["n_labels"] = sum(1 for t in toks if t["source"] == "label")

    return {
        "subwheels": subwheels,
        "all_tokens": all_tokens,
        "summary": {
            "n_wheel_scans_targeted": len(WHEEL_SCANS),
            "n_subwheels": len(subwheels),
            "n_total_tokens": len(all_tokens),
            "n_label_tokens": sum(1 for t in all_tokens if t["source"] == "label"),
            "n_polar_ring_tokens": sum(1 for t in all_tokens if t["source"] == "polar_ring"),
            "n_other_wheel_tokens": sum(1 for t in all_tokens if t["source"] not in ("label", "polar_ring")),
        },
    }


# ---------------------------------------------------------------------------
# Body Corpus Reference Builder (strictly non-wheel pages)
# ---------------------------------------------------------------------------

def build_body_reference(
    corpus: Dict[str, Any],
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
    dedrift_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Extract attested body words (freq>=2), adjacent bigrams, and section word sequences."""
    dedrift_map = dedrift_map or {}
    body_word_freq: Counter[str] = Counter()
    body_bigrams: Counter[Tuple[str, str]] = Counter()
    body_skip2: Counter[Tuple[str, str]] = Counter()
    section_pairs: Dict[str, List[Tuple[str, str]]] = {
        "s145_conduits": [],
        "conduit_all": [],
        "starred_recipes": [],
        "jar_catalogs": [],
        "all_body": [],
    }
    section_core_pairs: Dict[str, List[Tuple[str, str]]] = {k: [] for k in section_pairs}
    # Also collect attested stem+suffix / prefix+stem words for Test 1
    body_stem_freq: Counter[str] = Counter()

    pages = corpus.get("pages", {})
    for sid, pg in sorted(pages.items()):
        if sid in WHEEL_SCAN_SET:
            continue
        genre = pg.get("genre", "")
        is_s145 = sid == "S145"
        is_conduit = sid in CONDUIT_SCANS or genre == "conduit_figures"
        is_starred = sid in STARRED_SCANS
        is_jar = sid in JAR_SCANS or genre == "miniature_grid_catalog"

        for ln in pg.get("lines", []):
            ctx = ln.get("context", "paragraph")
            if ctx != "paragraph":
                continue
            ws = ln.get("words", [])
            txts = [word_text(w).strip() for w in ws]
            cores = [dedrift_map.get(w.get("word_id", ""), "") or word_stem_fallback(t, word_parses, prefixes, suffixes)[1] for w, t in zip(ws, txts)]
            for t in txts:
                if t:
                    body_word_freq[t] += 1
                    _, st, _ = word_stem_fallback(t, word_parses, prefixes, suffixes)
                    if st:
                        body_stem_freq[st] += 1
            for i in range(len(txts) - 1):
                a, b = txts[i], txts[i + 1]
                if not a or not b:
                    continue
                body_bigrams[(a, b)] += 1
                ca, cb = cores[i], cores[i + 1]
                section_pairs["all_body"].append((a, b))
                if ca and cb:
                    section_core_pairs["all_body"].append((ca, cb))
                if is_s145:
                    section_pairs["s145_conduits"].append((a, b))
                    if ca and cb:
                        section_core_pairs["s145_conduits"].append((ca, cb))
                if is_conduit:
                    section_pairs["conduit_all"].append((a, b))
                    if ca and cb:
                        section_core_pairs["conduit_all"].append((ca, cb))
                if is_starred:
                    section_pairs["starred_recipes"].append((a, b))
                    if ca and cb:
                        section_core_pairs["starred_recipes"].append((ca, cb))
                if is_jar:
                    section_pairs["jar_catalogs"].append((a, b))
                    if ca and cb:
                        section_core_pairs["jar_catalogs"].append((ca, cb))
            for i in range(len(txts) - 2):
                a, c = txts[i], txts[i + 2]
                if a and c:
                    body_skip2[(a, c)] += 1

    attested_words_ge2 = {w for w, cnt in body_word_freq.items() if cnt >= 2}
    attested_words_ge1 = set(body_word_freq.keys())
    attested_bigrams_set = {bg for bg, cnt in body_bigrams.items() if cnt >= 1}
    attested_bigrams_ge2 = {bg for bg, cnt in body_bigrams.items() if cnt >= 2}

    return {
        "body_word_freq": body_word_freq,
        "body_stem_freq": body_stem_freq,
        "attested_words_ge2": attested_words_ge2,
        "attested_words_ge1": attested_words_ge1,
        "body_bigrams": body_bigrams,
        "attested_bigrams_set": attested_bigrams_set,
        "attested_bigrams_ge2": attested_bigrams_ge2,
        "section_pairs": section_pairs,
        "section_core_pairs": section_core_pairs,
    }


# ---------------------------------------------------------------------------
# TEST 1: Rotatable Concentric Volvelle Alignment Test (Vectorized 5,000 Perms)
# ---------------------------------------------------------------------------

def _build_pair_matrices(
    inner_toks: Sequence[Dict[str, Any]],
    outer_toks: Sequence[Dict[str, Any]],
    attested_words: set,
    attested_bigrams: set,
    tol_deg: float = 10.0,
) -> Dict[str, Any]:
    """
    Precompute (n_in, n_out) binary hit matrices and (72, n_in, n_out) angular
    alignment incidence masks (or sparse index lists per offset delta_theta).
    """
    n_in = len(inner_toks)
    n_out = len(outer_toks)
    ang_in = np.array([t["angle_deg"] for t in inner_toks], dtype=np.float64)
    ang_out = np.array([t["angle_deg"] for t in outer_toks], dtype=np.float64)

    # Precompute hit matrices for (i, j)
    hit_compound = np.zeros((n_in, n_out), dtype=np.float64)
    hit_colloc = np.zeros((n_in, n_out), dtype=np.float64)
    hit_stem = np.zeros((n_in, n_out), dtype=np.float64)

    for i, ti in enumerate(inner_toks):
        wi = ti["text"]
        si = ti["stem"]
        pi = ti["prefix"]
        for j, tj in enumerate(outer_toks):
            wj = tj["text"]
            sj = tj["stem"]
            xj = tj["suffix"]
            # Compound: direct concatenation (u+v or v+u) or prefix+core / core+suffix
            c_hit = (
                (wi + wj) in attested_words
                or (wj + wi) in attested_words
                or (pi and sj and (pi + sj) in attested_words and len(pi + sj) > max(len(pi), len(sj)))
                or (si and xj and (si + xj) in attested_words and len(si + xj) > max(len(si), len(xj)))
            )
            if c_hit:
                hit_compound[i, j] = 1.0
            # Collocation: attested adjacent bigram in either radial order
            if (wi, wj) in attested_bigrams or (wj, wi) in attested_bigrams:
                hit_colloc[i, j] = 1.0
            # Shared non-trivial stem (len >= 2)
            if len(si) >= 2 and si == sj:
                hit_stem[i, j] = 1.0

    # Build sparse alignment mask list for each offset d in OFFSET_GRID
    # Pair (i, j) aligns at delta_theta iff circ_dist(ang_out[j] - delta_theta, ang_in[i]) <= tol_deg
    # Vectorized over all 72 offsets:
    diff_ij = (ang_out[None, :] - ang_in[:, None]) % 360.0  # (n_in, n_out)
    # Use distance to each offset in [0..355]
    masks = np.zeros((N_OFFSETS, n_in, n_out), dtype=np.float64)
    for k, dt in enumerate(OFFSET_GRID):
        d = np.abs(diff_ij - dt)
        d = np.minimum(d, 360.0 - d)
        masks[k] = (d <= tol_deg).astype(np.float64)

    pair_counts = masks.sum(axis=(1, 2))  # (72,)
    return {
        "hit_compound": hit_compound,
        "hit_colloc": hit_colloc,
        "hit_stem": hit_stem,
        "masks": masks,
        "pair_counts": pair_counts,
        "n_in": n_in,
        "n_out": n_out,
    }


def run_ring_pair_alignment_test(
    name: str,
    inner_toks: Sequence[Dict[str, Any]],
    outer_toks: Sequence[Dict[str, Any]],
    attested_words: set,
    attested_bigrams: set,
    tol_deg: float = 10.0,
    n_perms: int = DEFAULT_N_PERMS,
    rng: Optional[np.random.Generator] = None,
) -> Dict[str, Any]:
    """
    Evaluate rotatable concentric volvelle alignment across all 72 angular offsets
    using fast vectorized ring-shuffle max-statistic permutation nulls.
    """
    rng = rng or np.random.default_rng(42)
    n_in = len(inner_toks)
    n_out = len(outer_toks)
    if n_in < 4 or n_out < 4:
        return {"name": name, "skipped": True, "reason": "too_few_tokens", "n_in": n_in, "n_out": n_out}

    mats = _build_pair_matrices(inner_toks, outer_toks, attested_words, attested_bigrams, tol_deg=tol_deg)
    masks = mats["masks"]  # (72, n_in, n_out)
    counts = mats["pair_counts"]  # (72,)
    valid = counts >= 3.0
    if int(np.sum(valid)) < 12:
        return {"name": name, "skipped": True, "reason": "sparse_angle_coverage", "n_in": n_in, "n_out": n_out}

    inv_counts = np.where(valid, 1.0 / np.maximum(counts, 1.0), 0.0)
    # Reshape masks to (72, n_in * n_out) for blindingly fast matrix-vector products
    # Note: permuting tokens within the outer ring permutes columns of hit matrix H!
    H_comp = mats["hit_compound"]
    H_coll = mats["hit_colloc"]
    H_stem = mats["hit_stem"]
    H_total = H_comp + H_coll + H_stem

    def _sweep(H: np.ndarray) -> np.ndarray:
        return np.tensordot(masks, H, axes=([1, 2], [0, 1])) * inv_counts

    obs_comp = _sweep(H_comp)
    obs_coll = _sweep(H_coll)
    obs_stem = _sweep(H_stem)
    obs_tot = _sweep(H_total)

    # Best angular offsets
    idx_comp = int(np.argmax(np.where(valid, obs_comp, -1.0)))
    idx_coll = int(np.argmax(np.where(valid, obs_coll, -1.0)))
    idx_stem = int(np.argmax(np.where(valid, obs_stem, -1.0)))
    idx_tot = int(np.argmax(np.where(valid, obs_tot, -1.0)))

    # Collect example hit pairs at best composite offset
    examples = []
    if obs_tot[idx_tot] > 0:
        m_best = masks[idx_tot]
        ii, jj = np.where((m_best > 0) & (H_total > 0))
        for i, j in zip(ii[:12], jj[:12]):
            wi = inner_toks[i]["text"]
            wj = outer_toks[j]["text"]
            examples.append({
                "inner": wi,
                "outer": wj,
                "inner_deg": round(inner_toks[i]["angle_deg"], 1),
                "outer_deg": round(outer_toks[j]["angle_deg"], 1),
                "compound": bool(H_comp[i, j] > 0),
                "colloc": bool(H_coll[i, j] > 0),
                "shared_stem": bool(H_stem[i, j] > 0),
            })

    # Fast vectorized ring-shuffle max-stat null:
    # Permuting outer ring tokens maps H[:, j] -> H[:, perm[j]], which is equivalent
    # to permuting axis 2 of masks! Better yet, flatten (n_in, n_out) and compute via
    # BLAS matmul in chunks of 250 permutations.
    M_flat = masks.reshape(N_OFFSETS, n_in * n_out)
    # Apply only valid rows for speed
    valid_idx = np.where(valid)[0]
    M_v = M_flat[valid_idx]  # (K_v, n_in * n_out)
    inv_v = inv_counts[valid_idx][:, None]  # (K_v, 1)

    def _perm_null(H: np.ndarray, obs_vec: np.ndarray) -> Dict[str, Any]:
        obs_max = float(np.max(obs_vec[valid_idx]))
        obs_zero = float(obs_vec[0])
        if obs_max <= 0.0 and float(H.sum()) == 0.0:
            return {
                "obs_max": 0.0,
                "obs_zero": 0.0,
                "null_max_mean": 0.0,
                "null_max_p95": 0.0,
                "null_max_p99": 0.0,
                "null_curve_mean": [0.0] * N_OFFSETS,
                "null_curve_p95": [0.0] * N_OFFSETS,
                "p_max": 1.0,
                "p_zero_vs_rot": 1.0,
                "p_zero_vs_shuffle": 1.0,
            }
        # Precompute permuted columns in batches of 200
        # For each perm, permute outer ring indices (and independently inner ring for full symmetry)
        null_max = np.empty(n_perms, dtype=np.float64)
        null_zero = np.empty(n_perms, dtype=np.float64)
        # Keep running curves for plotting (exact for composite)
        sum_curve = np.zeros(len(valid_idx), dtype=np.float64)
        track_p95 = name.startswith("POOLED") or name.startswith("S115") or name.startswith("S128") or name.startswith("SYNTH")
        all_curves = np.empty((len(valid_idx), n_perms), dtype=np.float64) if track_p95 else None

        batch = 250
        for start in range(0, n_perms, batch):
            end = min(start + batch, n_perms)
            bsz = end - start
            P_mat = np.empty((n_in * n_out, bsz), dtype=np.float64)
            for b in range(bsz):
                pi = rng.permutation(n_in)
                po = rng.permutation(n_out)
                P_mat[:, b] = H[np.ix_(pi, po)].ravel()
            scores = (M_v @ P_mat) * inv_v  # (K_v, bsz)
            null_max[start:end] = np.max(scores, axis=0)
            if valid[0]:
                zpos = int(np.where(valid_idx == 0)[0][0])
                null_zero[start:end] = scores[zpos, :]
            else:
                null_zero[start:end] = 0.0
            sum_curve += scores.sum(axis=1)
            if all_curves is not None:
                all_curves[:, start:end] = scores

        # Angular-rotation null: compare delta_theta=0 against all 72 offsets of obs_vec
        p_zero_rot = mc_pvalue(obs_vec[valid_idx], obs_zero) if valid[0] else 1.0
        p_zero_shuf = mc_pvalue(null_zero, obs_zero) if valid[0] else 1.0
        p_max = mc_pvalue(null_max, obs_max)

        curve_mean = np.zeros(N_OFFSETS, dtype=np.float64)
        curve_mean[valid_idx] = sum_curve / n_perms
        curve_p95 = np.zeros(N_OFFSETS, dtype=np.float64)
        if all_curves is not None:
            curve_p95[valid_idx] = np.percentile(all_curves, 95, axis=1)
        else:
            curve_p95[valid_idx] = float(np.percentile(null_max, 95))

        return {
            "obs_max": round(obs_max, 5),
            "obs_zero": round(obs_zero, 5),
            "null_max_mean": round(float(np.mean(null_max)), 5),
            "null_max_p95": round(float(np.percentile(null_max, 95)), 5),
            "null_max_p99": round(float(np.percentile(null_max, 99)), 5),
            "z_max": round(float((obs_max - np.mean(null_max)) / (np.std(null_max) + 1e-9)), 3),
            "p_max": float(p_max),
            "p_zero_vs_rot": float(p_zero_rot),
            "p_zero_vs_shuffle": float(p_zero_shuf),
            "null_curve_mean": [round(float(x), 5) for x in curve_mean],
            "null_curve_p95": [round(float(x), 5) for x in curve_p95],
        }

    # To keep runtime snappy while running exact 5,000 perms on every metric:
    res_comp = _perm_null(H_comp, obs_comp)
    res_coll = _perm_null(H_coll, obs_coll)
    res_stem = _perm_null(H_stem, obs_stem)
    res_tot = _perm_null(H_total, obs_tot)

    return {
        "name": name,
        "skipped": False,
        "n_in": n_in,
        "n_out": n_out,
        "tol_deg": tol_deg,
        "n_perms": n_perms,
        "n_valid_offsets": int(np.sum(valid)),
        "mean_pairs_per_offset": round(float(np.mean(counts[valid])), 2),
        "best_offset_deg": {
            "compound": float(OFFSET_GRID[idx_comp]),
            "colloc": float(OFFSET_GRID[idx_coll]),
            "shared_stem": float(OFFSET_GRID[idx_stem]),
            "composite": float(OFFSET_GRID[idx_tot]),
        },
        "curves": {
            "offsets_deg": [float(x) for x in OFFSET_GRID],
            "pair_counts": [int(x) for x in counts],
            "compound": [round(float(x), 5) for x in obs_comp],
            "colloc": [round(float(x), 5) for x in obs_coll],
            "shared_stem": [round(float(x), 5) for x in obs_stem],
            "composite": [round(float(x), 5) for x in obs_tot],
        },
        "metrics": {
            "compound": res_comp,
            "colloc": res_coll,
            "shared_stem": res_stem,
            "composite": res_tot,
        },
        "examples_at_best_composite": examples,
    }


def run_test1_volvelle_alignment(
    wheel_data: Dict[str, Any],
    body_ref: Dict[str, Any],
    n_perms: int = DEFAULT_N_PERMS,
    seed: int = 20260401,
) -> Dict[str, Any]:
    """Run Test 1 across multi-ring wheels and pooled standardized 3-ring composite."""
    rng = np.random.default_rng(seed)
    subwheels = wheel_data["subwheels"]
    att_words = body_ref["attested_words_ge2"]
    att_bigrams = body_ref["attested_bigrams_set"]

    tests: List[Dict[str, Any]] = []

    # A. Pooled standardized 3-ring pairs across all verified wheel scans
    #    (aligning rings relative to each wheel's physical 12 o'clock / top axis)
    #    Wait: only pool pairs within the SAME wheel when computing angular offset matches!
    #    Do that by keeping wheel-specific token lists and building a block-diagonal pair matrix.
    #    Even better: run per-wheel ring pairs directly for every wheel with sufficient tokens.
    multi_ring_keys = sorted(
        k for k, sw in subwheels.items()
        if sw.get("n_tokens", 0) >= 12 and sw.get("n_rings_native", 0) >= 2
    )

    for wkey in multi_ring_keys:
        sw = subwheels[wkey]
        toks = sw["tokens"]
        by_ring: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for t in toks:
            by_ring[t["ring_native"]].append(t)
        r_ids = sorted(k for k, v in by_ring.items() if len(v) >= 4)
        if len(r_ids) < 2:
            continue
        # Test adjacent ring pairs (inner->mid, mid->outer) AND innermost->outermost if 3+ rings
        pairs_to_test = [(r_ids[i], r_ids[i + 1]) for i in range(len(r_ids) - 1)]
        if len(r_ids) >= 3:
            pairs_to_test.append((r_ids[0], r_ids[-1]))
        for ra, rb in pairs_to_test:
            res = run_ring_pair_alignment_test(
                name=f"{wkey}_R{ra}_vs_R{rb}",
                inner_toks=by_ring[ra],
                outer_toks=by_ring[rb],
                attested_words=att_words,
                attested_bigrams=att_bigrams,
                tol_deg=10.0,
                n_perms=n_perms,
                rng=rng,
            )
            if not res.get("skipped"):
                tests.append(res)

    # B. Cross-wheel POOLED test (block-diagonal across all multi-ring wheels simultaneously!
    #    A global physical volvelle offset delta_theta should boost alignment across wheels!)
    pooled_blocks = []
    for wkey in multi_ring_keys:
        sw = subwheels[wkey]
        by_r3: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for t in sw["tokens"]:
            by_r3[t["ring_native"]].append(t)
        r_ids = sorted(k for k, v in by_r3.items() if len(v) >= 4)
        if len(r_ids) >= 2:
            # Innermost vs outermost for each multi-ring wheel
            pooled_blocks.append((wkey, by_r3[r_ids[0]], by_r3[r_ids[-1]]))

    pooled_result = _run_pooled_volvelle_test(
        "POOLED_INNER_VS_OUTER_NATIVE",
        pooled_blocks,
        att_words,
        att_bigrams,
        tol_deg=10.0,
        n_perms=n_perms,
        rng=rng,
    )
    if not pooled_result.get("skipped"):
        tests.insert(0, pooled_result)

    # C. Also pooled adjacent rings across polar_ring wheels specifically (S115, S128, S129, S135)
    polar_blocks = []
    for wkey in ("S115_W0", "S128_W0", "S129_W0", "S135_W0"):
        sw = subwheels.get(wkey)
        if not sw:
            continue
        by_r: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for t in sw["tokens"]:
            if t["source"] == "polar_ring":
                by_r[t["ring_native"]].append(t)
        r_ids = sorted(k for k, v in by_r.items() if len(v) >= 5)
        for i in range(len(r_ids) - 1):
            polar_blocks.append((f"{wkey}_R{r_ids[i]}_{r_ids[i+1]}", by_r[r_ids[i]], by_r[r_ids[i + 1]]))
    polar_pooled = _run_pooled_volvelle_test(
        "POOLED_POLAR_RING_ADJACENT",
        polar_blocks,
        att_words,
        att_bigrams,
        tol_deg=10.0,
        n_perms=n_perms,
        rng=rng,
    )
    if not polar_pooled.get("skipped"):
        tests.insert(1, polar_pooled)

    # C2. Pooled figure/star labels vs circular polar_ring text on concentric wheels
    lbl_vs_ring_blocks = []
    for wkey in ("S115_W0", "S122_W0", "S127_W2", "S128_W0", "S129_W0", "S135_W0"):
        sw = subwheels.get(wkey)
        if not sw:
            continue
        lbls = [t for t in sw["tokens"] if t["source"] == "label"]
        prs = [t for t in sw["tokens"] if t["source"] == "polar_ring"]
        if len(lbls) >= 4 and len(prs) >= 8:
            lbl_vs_ring_blocks.append((wkey, lbls, prs))
    lbl_ring_pooled = _run_pooled_volvelle_test(
        "POOLED_LABELS_VS_POLAR_RINGS",
        lbl_vs_ring_blocks,
        att_words,
        att_bigrams,
        tol_deg=10.0,
        n_perms=n_perms,
        rng=rng,
    )
    if not lbl_ring_pooled.get("skipped"):
        tests.insert(2, lbl_ring_pooled)

    # D. BH FDR across ALL (test, metric) pairs
    fdr_entries = []
    for t in tests:
        for mname in ("compound", "colloc", "shared_stem", "composite"):
            m = t["metrics"][mname]
            fdr_entries.append({
                "test": t["name"],
                "metric": mname,
                "best_offset_deg": t["best_offset_deg"][mname],
                "obs_max": m["obs_max"],
                "null_max_p95": m["null_max_p95"],
                "z_max": m.get("z_max", 0.0),
                "p_max": m["p_max"],
                "p_zero_vs_shuffle": m["p_zero_vs_shuffle"],
                "p_zero_vs_rot": m["p_zero_vs_rot"],
            })
    qs = benjamini_hochberg([e["p_max"] for e in fdr_entries])
    q_zeros = benjamini_hochberg([e["p_zero_vs_shuffle"] for e in fdr_entries])
    for e, q, qz in zip(fdr_entries, qs, q_zeros):
        e["q_max_fdr"] = round(q, 6)
        e["q_zero_fdr"] = round(qz, 6)

    # Inject q values back into each test
    q_lookup = {(e["test"], e["metric"]): (e["q_max_fdr"], e["q_zero_fdr"]) for e in fdr_entries}
    for t in tests:
        for mname in ("compound", "colloc", "shared_stem", "composite"):
            qm, qz = q_lookup[(t["name"], mname)]
            t["metrics"][mname]["q_max_fdr"] = qm
            t["metrics"][mname]["q_zero_fdr"] = qz

    fdr_sorted = sorted(fdr_entries, key=lambda x: (x["q_max_fdr"], x["p_max"]))
    n_sig_05 = sum(1 for e in fdr_entries if e["q_max_fdr"] < 0.05)
    n_sig_01 = sum(1 for e in fdr_entries if e["q_max_fdr"] < 0.01)

    return {
        "n_perms": n_perms,
        "offset_step_deg": DELTA_STEP_DEG,
        "tol_deg": 10.0,
        "n_ring_pair_tests": len(tests),
        "n_fdr_hypotheses": len(fdr_entries),
        "n_significant_q05": n_sig_05,
        "n_significant_q01": n_sig_01,
        "top_hits": fdr_sorted[:15],
        "tests": tests,
        "fdr_table": fdr_sorted,
    }


def _run_pooled_volvelle_test(
    name: str,
    blocks: Sequence[Tuple[str, Sequence[Dict[str, Any]], Sequence[Dict[str, Any]]]],
    attested_words: set,
    attested_bigrams: set,
    tol_deg: float,
    n_perms: int,
    rng: np.random.Generator,
) -> Dict[str, Any]:
    """Pool multiple independent wheel ring-pairs using block-level within-ring shuffles."""
    valid_blocks = []
    for bname, in_toks, out_toks in blocks:
        if len(in_toks) < 4 or len(out_toks) < 4:
            continue
        mats = _build_pair_matrices(in_toks, out_toks, attested_words, attested_bigrams, tol_deg=tol_deg)
        valid_blocks.append((bname, in_toks, out_toks, mats))
    if not valid_blocks:
        return {"name": name, "skipped": True, "reason": "no_valid_blocks"}

    total_counts = np.zeros(N_OFFSETS, dtype=np.float64)
    obs_comp_sum = np.zeros(N_OFFSETS, dtype=np.float64)
    obs_coll_sum = np.zeros(N_OFFSETS, dtype=np.float64)
    obs_stem_sum = np.zeros(N_OFFSETS, dtype=np.float64)
    obs_tot_sum = np.zeros(N_OFFSETS, dtype=np.float64)

    for _, _, _, mats in valid_blocks:
        ms = mats["masks"]
        total_counts += mats["pair_counts"]
        obs_comp_sum += np.tensordot(ms, mats["hit_compound"], axes=([1, 2], [0, 1]))
        obs_coll_sum += np.tensordot(ms, mats["hit_colloc"], axes=([1, 2], [0, 1]))
        obs_stem_sum += np.tensordot(ms, mats["hit_stem"], axes=([1, 2], [0, 1]))
        obs_tot_sum += np.tensordot(ms, mats["hit_compound"] + mats["hit_colloc"] + mats["hit_stem"], axes=([1, 2], [0, 1]))

    inv_c = 1.0 / np.maximum(total_counts, 1.0)
    obs_comp = obs_comp_sum * inv_c
    obs_coll = obs_coll_sum * inv_c
    obs_stem = obs_stem_sum * inv_c
    obs_tot = obs_tot_sum * inv_c

    # Flatten each block's mask for batched permutation summing
    flat_blocks = []
    for _, _, _, mats in valid_blocks:
        n_in, n_out = mats["n_in"], mats["n_out"]
        flat_blocks.append((
            mats["masks"].reshape(N_OFFSETS, n_in * n_out),
            mats["hit_compound"],
            mats["hit_colloc"],
            mats["hit_stem"],
            n_in,
            n_out,
        ))

    def _pooled_perm(m_idx: int, obs_vec: np.ndarray) -> Dict[str, Any]:
        obs_max = float(np.max(obs_vec))
        obs_zero = float(obs_vec[0])
        null_curves = np.zeros((N_OFFSETS, n_perms), dtype=np.float64)
        batch = 250
        for start in range(0, n_perms, batch):
            end = min(start + batch, n_perms)
            bsz = end - start
            acc = np.zeros((N_OFFSETS, bsz), dtype=np.float64)
            for M_flat, Hc, Hl, Hs, n_in, n_out in flat_blocks:
                H = (Hc, Hl, Hs, Hc + Hl + Hs)[m_idx]
                if float(H.sum()) == 0.0:
                    continue
                P_mat = np.empty((n_in * n_out, bsz), dtype=np.float64)
                for b in range(bsz):
                    pi = rng.permutation(n_in)
                    po = rng.permutation(n_out)
                    P_mat[:, b] = H[np.ix_(pi, po)].ravel()
                acc += M_flat @ P_mat
            null_curves[:, start:end] = acc * inv_c[:, None]
        null_max = np.max(null_curves, axis=0)
        null_zero = null_curves[0, :]
        return {
            "obs_max": round(obs_max, 5),
            "obs_zero": round(obs_zero, 5),
            "null_max_mean": round(float(np.mean(null_max)), 5),
            "null_max_p95": round(float(np.percentile(null_max, 95)), 5),
            "null_max_p99": round(float(np.percentile(null_max, 99)), 5),
            "z_max": round(float((obs_max - np.mean(null_max)) / (np.std(null_max) + 1e-9)), 3),
            "p_max": float(mc_pvalue(null_max, obs_max)),
            "p_zero_vs_rot": float(mc_pvalue(obs_vec, obs_zero)),
            "p_zero_vs_shuffle": float(mc_pvalue(null_zero, obs_zero)),
            "null_curve_mean": [round(float(x), 5) for x in np.mean(null_curves, axis=1)],
            "null_curve_p95": [round(float(x), 5) for x in np.percentile(null_curves, 95, axis=1)],
        }

    # Examples at best composite offset
    idx_tot = int(np.argmax(obs_tot))
    examples = []
    for bname, in_toks, out_toks, mats in valid_blocks:
        H_t = mats["hit_compound"] + mats["hit_colloc"] + mats["hit_stem"]
        ii, jj = np.where((mats["masks"][idx_tot] > 0) & (H_t > 0))
        for i, j in zip(ii[:3], jj[:3]):
            examples.append({
                "wheel_pair": bname,
                "inner": in_toks[i]["text"],
                "outer": out_toks[j]["text"],
                "compound": bool(mats["hit_compound"][i, j] > 0),
                "colloc": bool(mats["hit_colloc"][i, j] > 0),
                "shared_stem": bool(mats["hit_stem"][i, j] > 0),
            })

    return {
        "name": name,
        "skipped": False,
        "n_blocks": len(valid_blocks),
        "n_in": sum(len(b[1]) for b in valid_blocks),
        "n_out": sum(len(b[2]) for b in valid_blocks),
        "tol_deg": tol_deg,
        "n_perms": n_perms,
        "n_valid_offsets": N_OFFSETS,
        "mean_pairs_per_offset": round(float(np.mean(total_counts)), 2),
        "best_offset_deg": {
            "compound": float(OFFSET_GRID[int(np.argmax(obs_comp))]),
            "colloc": float(OFFSET_GRID[int(np.argmax(obs_coll))]),
            "shared_stem": float(OFFSET_GRID[int(np.argmax(obs_stem))]),
            "composite": float(OFFSET_GRID[idx_tot]),
        },
        "curves": {
            "offsets_deg": [float(x) for x in OFFSET_GRID],
            "pair_counts": [int(x) for x in total_counts],
            "compound": [round(float(x), 5) for x in obs_comp],
            "colloc": [round(float(x), 5) for x in obs_coll],
            "shared_stem": [round(float(x), 5) for x in obs_stem],
            "composite": [round(float(x), 5) for x in obs_tot],
        },
        "metrics": {
            "compound": _pooled_perm(0, obs_comp),
            "colloc": _pooled_perm(1, obs_coll),
            "shared_stem": _pooled_perm(2, obs_stem),
            "composite": _pooled_perm(3, obs_tot),
        },
        "examples_at_best_composite": examples[:15],
    }


# ---------------------------------------------------------------------------
# TEST 2: Angular Step / Cipher-Cylinder Transition Test (5,000 perms + BH FDR)
# ---------------------------------------------------------------------------

def run_angular_step_test(
    name: str,
    pairs: Sequence[Tuple[str, str]],
    word_angles: Dict[str, List[float]],
    n_bins: int = 36,  # 10-deg bins
    n_perms: int = DEFAULT_N_PERMS,
    rng: Optional[np.random.Generator] = None,
    use_stems: bool = False,
) -> Dict[str, Any]:
    """
    Test whether adjacent body-text word pairs (w_t, w_{t+1}) map to fixed
    angular steps (theta_{t+1} - theta_t) mod 360 along wheel rings/labels.

    Fast vectorized permutation null: maps vocab words on the wheel to random
    angle permutations (preserving exact edge multiplicities & angle distribution).
    """
    rng = rng or np.random.default_rng(43)
    vocab = sorted(word_angles.keys())
    w2i = {w: i for i, w in enumerate(vocab)}
    n_v = len(vocab)
    if n_v < 5:
        return {"name": name, "skipped": True, "reason": "wheel_vocab_too_small", "n_wheel_vocab": n_v}

    # Build sparse weighted directed bigram counts between distinct wheel words
    # (also track self-loops separately so stutter repetitions can't mimic dtheta=0)
    edge_weights: Counter[Tuple[int, int]] = Counter()
    n_self_loops = 0
    for a, b in pairs:
        ia = w2i.get(a)
        ib = w2i.get(b)
        if ia is not None and ib is not None:
            if ia == ib:
                n_self_loops += 1
            else:
                edge_weights[(ia, ib)] += 1

    n_pairs = int(sum(edge_weights.values()))
    if n_pairs < 15:
        return {
            "name": name,
            "skipped": True,
            "reason": "too_few_mapped_pairs",
            "n_wheel_vocab": n_v,
            "n_mapped_pairs": n_pairs,
            "n_self_loops": n_self_loops,
        }

    # Representative angle per word on the wheel: circular mean angle (or first if singleton)
    # Using all occurrences weighted by 1/(deg_a*deg_b) for exactness when computing histogram,
    # and circular-mean angle array for fast 5,000-perm vectorization.
    # For single-wheel tokens most words appear once; for pooled multi-occurrence words,
    # exact pair-occurrence sampling handles ambiguity cleanly without artificial circular averaging.
    src_idx = np.array([k[0] for k in edge_weights.keys()], dtype=np.int32)
    dst_idx = np.array([k[1] for k in edge_weights.keys()], dtype=np.int32)
    w_arr = np.array(list(edge_weights.values()), dtype=np.float64)
    w_tot = float(w_arr.sum())

    # Exact all-occurrence unit-circle mean vector per word:
    # sum_{aa in A, ab in B} exp(i*(ab - aa)) / (|A|*|B|) == u_vec[B] * conj(u_vec[A]).
    # This eliminates arbitrary first-occurrence ordering bias completely!
    u_vec = np.array(
        [np.mean(np.exp(1j * np.deg2rad(word_angles[w]))) for w in vocab],
        dtype=np.complex128,
    )
    u_re = u_vec.real
    u_im = u_vec.imag
    # Representative angle for histogram binning: circular mean angle
    prim_ang = (np.rad2deg(np.angle(u_vec))) % 360.0
    bin_width = 360.0 / n_bins

    # Exact weighted histogram from all occurrences (1 / (deg_a * deg_b))
    hist_all_occ = np.zeros(n_bins, dtype=np.float64)
    tot_all_occ = 0.0
    for (ia, ib), cnt in edge_weights.items():
        as_a = word_angles[vocab[ia]]
        as_b = word_angles[vocab[ib]]
        ww = cnt / (len(as_a) * len(as_b))
        for aa in as_a:
            for ab in as_b:
                dt = (ab - aa) % 360.0
                bi = min(int(dt / bin_width), n_bins - 1)
                hist_all_occ[bi] += ww
                tot_all_occ += ww
    if tot_all_occ > 0:
        hist_all_occ /= tot_all_occ

    # Primary circular-mean histogram (fast 5,000-perm vectorization, order-invariant!)
    dtheta_obs = (prim_ang[dst_idx] - prim_ang[src_idx]) % 360.0
    bin_obs = np.minimum((dtheta_obs / bin_width).astype(np.int32), n_bins - 1)
    hist_obs = np.bincount(bin_obs, weights=w_arr, minlength=n_bins) / w_tot

    # Primary metrics:
    # 1. Exact all-occurrence Rayleigh resultant R = |sum w * u_vec[dst] * conj(u_vec[src])| / w_tot
    z_vec = u_vec[dst_idx] * np.conj(u_vec[src_idx])
    z_tot = np.sum(w_arr * z_vec)
    R_obs = float(np.abs(z_tot) / w_tot)
    mean_step_deg = float((np.rad2deg(np.angle(z_tot))) % 360.0)
    # 2. Peak 10-deg bin fraction (detects multimodal/step-specific clustering too!)
    peak_bin_idx = int(np.argmax(hist_obs))
    peak_obs = float(hist_obs[peak_bin_idx])
    peak_step_deg = float((peak_bin_idx + 0.5) * bin_width)
    # 3. Non-zero fixed step peak (excluding |dtheta| <= 10 deg locality)
    nz_mask = np.ones(n_bins, dtype=bool)
    nz_mask[0] = False
    nz_mask[-1] = False
    nz_peak_idx = int(np.argmax(np.where(nz_mask, hist_obs, -1.0)))
    nz_peak_obs = float(hist_obs[nz_peak_idx])
    nz_step_deg = float((nz_peak_idx + 0.5) * bin_width)
    # 4. Circular locality fraction (|dtheta| <= 20 deg)
    dist_zero = np.minimum(dtheta_obs, 360.0 - dtheta_obs)
    loc_obs = float(np.sum(w_arr[dist_zero <= 20.0]) / w_tot)

    # Fast 5,000-perm word->angle shuffle null (using exact all-occurrence u_vec)
    null_R = np.empty(n_perms, dtype=np.float64)
    null_peak = np.empty(n_perms, dtype=np.float64)
    null_nz_peak = np.empty(n_perms, dtype=np.float64)
    null_loc = np.empty(n_perms, dtype=np.float64)
    null_hist_sum = np.zeros(n_bins, dtype=np.float64)

    inv_w = 1.0 / w_tot
    for p in range(n_perms):
        perm = rng.permutation(n_v)
        pa = prim_ang[perm]
        ur = u_re[perm]
        ui = u_im[perm]
        # Exact complex product: u[dst] * conj(u[src]) = (ur_d*ur_s + ui_d*ui_s) + i*(ui_d*ur_s - ur_d*ui_s)
        c_sum = float(np.dot(w_arr, ur[dst_idx] * ur[src_idx] + ui[dst_idx] * ui[src_idx]))
        s_sum = float(np.dot(w_arr, ui[dst_idx] * ur[src_idx] - ur[dst_idx] * ui[src_idx]))
        null_R[p] = math.hypot(c_sum, s_sum) * inv_w
        # Histogram
        dt = (pa[dst_idx] - pa[src_idx]) % 360.0
        bi = np.minimum((dt / bin_width).astype(np.int32), n_bins - 1)
        h = np.bincount(bi, weights=w_arr, minlength=n_bins) * inv_w
        null_hist_sum += h
        null_peak[p] = float(h.max())
        null_nz_peak[p] = float(h[nz_mask].max())
        dz = np.minimum(dt, 360.0 - dt)
        null_loc[p] = float(w_arr[dz <= 20.0].sum()) * inv_w

    null_hist_mean = null_hist_sum / n_perms

    return {
        "name": name,
        "skipped": False,
        "use_stems": use_stems,
        "n_wheel_vocab": n_v,
        "n_mapped_pairs": n_pairs,
        "n_unique_edges": len(edge_weights),
        "n_self_loops_excluded": n_self_loops,
        "n_bins": n_bins,
        "bin_width_deg": bin_width,
        "n_perms": n_perms,
        "best_step_rayleigh_deg": round(mean_step_deg, 1),
        "best_step_peak_deg": round(peak_step_deg, 1),
        "best_step_nonzero_deg": round(nz_step_deg, 1),
        "hist_obs": [round(float(x), 5) for x in hist_obs],
        "hist_all_occ": [round(float(x), 5) for x in hist_all_occ],
        "hist_null_mean": [round(float(x), 5) for x in null_hist_mean],
        "metrics": {
            "rayleigh_R": {
                "obs": round(R_obs, 5),
                "null_mean": round(float(np.mean(null_R)), 5),
                "null_p95": round(float(np.percentile(null_R, 95)), 5),
                "z": round(float((R_obs - np.mean(null_R)) / (np.std(null_R) + 1e-9)), 3),
                "p": float(mc_pvalue(null_R, R_obs)),
            },
            "peak_bin_frac": {
                "obs": round(peak_obs, 5),
                "null_mean": round(float(np.mean(null_peak)), 5),
                "null_p95": round(float(np.percentile(null_peak, 95)), 5),
                "z": round(float((peak_obs - np.mean(null_peak)) / (np.std(null_peak) + 1e-9)), 3),
                "p": float(mc_pvalue(null_peak, peak_obs)),
            },
            "nonzero_peak_bin": {
                "obs": round(nz_peak_obs, 5),
                "null_mean": round(float(np.mean(null_nz_peak)), 5),
                "null_p95": round(float(np.percentile(null_nz_peak, 95)), 5),
                "z": round(float((nz_peak_obs - np.mean(null_nz_peak)) / (np.std(null_nz_peak) + 1e-9)), 3),
                "p": float(mc_pvalue(null_nz_peak, nz_peak_obs)),
            },
            "locality_20deg": {
                "obs": round(loc_obs, 5),
                "null_mean": round(float(np.mean(null_loc)), 5),
                "null_p95": round(float(np.percentile(null_loc, 95)), 5),
                "z": round(float((loc_obs - np.mean(null_loc)) / (np.std(null_loc) + 1e-9)), 3),
                "p": float(mc_pvalue(null_loc, loc_obs)),
            },
        },
    }


def run_test2_angular_transitions(
    wheel_data: Dict[str, Any],
    body_ref: Dict[str, Any],
    n_perms: int = DEFAULT_N_PERMS,
    seed: int = 20260402,
) -> Dict[str, Any]:
    """Run Test 2 across body sections against pooled wheels, wheel labels, and key individual wheels."""
    rng = np.random.default_rng(seed)
    subwheels = wheel_data["subwheels"]
    all_tokens = wheel_data["all_tokens"]

    # Build word -> list of angles dictionaries
    def _build_angle_map(tokens: Sequence[Dict[str, Any]], key: str = "text") -> Dict[str, List[float]]:
        m: Dict[str, List[float]] = defaultdict(list)
        for t in tokens:
            val = t.get(key, "")
            if val:
                m[val].append(float(t["angle_deg"]))
        return dict(m)

    scopes = [
        ("pooled_all_wheels", _build_angle_map(all_tokens, "text"), False),
        ("pooled_wheel_labels", _build_angle_map([t for t in all_tokens if t["source"] == "label"], "text"), False),
        ("pooled_polar_rings", _build_angle_map([t for t in all_tokens if t["source"] == "polar_ring"], "text"), False),
        ("pooled_core_stems", _build_angle_map(all_tokens, "core"), True),
    ]
    # Add rich individual wheels
    for wkey in ("S115_W0", "S128_W0", "S129_W0", "S135_W0", "S124_W2", "S127_W0", "S132_W0", "S132_W1"):
        sw = subwheels.get(wkey)
        if sw and sw.get("n_tokens", 0) >= 15:
            scopes.append((wkey, _build_angle_map(sw["tokens"], "text"), False))

    sections = ("s145_conduits", "conduit_all", "starred_recipes", "jar_catalogs", "all_body")
    tests: List[Dict[str, Any]] = []
    for sec in sections:
        for sc_name, ang_map, is_stem in scopes:
            pair_list = body_ref["section_core_pairs"][sec] if is_stem else body_ref["section_pairs"][sec]
            res = run_angular_step_test(
                name=f"{sec}__{sc_name}",
                pairs=pair_list,
                word_angles=ang_map,
                n_bins=36,
                n_perms=n_perms,
                rng=rng,
                use_stems=is_stem,
            )
            if not res.get("skipped"):
                tests.append(res)

    # BH FDR across ALL (test, metric) hypotheses
    fdr_entries = []
    for t in tests:
        for mname in ("rayleigh_R", "peak_bin_frac", "nonzero_peak_bin", "locality_20deg"):
            m = t["metrics"][mname]
            fdr_entries.append({
                "test": t["name"],
                "metric": mname,
                "best_step_deg": t["best_step_rayleigh_deg"] if mname == "rayleigh_R" else (
                    t["best_step_peak_deg"] if mname == "peak_bin_frac" else (
                        t["best_step_nonzero_deg"] if mname == "nonzero_peak_bin" else 0.0
                    )
                ),
                "n_mapped_pairs": t["n_mapped_pairs"],
                "obs": m["obs"],
                "null_mean": m["null_mean"],
                "null_p95": m["null_p95"],
                "z": m["z"],
                "p": m["p"],
            })
    qs = benjamini_hochberg([e["p"] for e in fdr_entries])
    for e, q in zip(fdr_entries, qs):
        e["q_fdr"] = round(q, 6)

    q_lookup = {(e["test"], e["metric"]): e["q_fdr"] for e in fdr_entries}
    for t in tests:
        for mname in ("rayleigh_R", "peak_bin_frac", "nonzero_peak_bin", "locality_20deg"):
            t["metrics"][mname]["q_fdr"] = q_lookup[(t["name"], mname)]

    fdr_sorted = sorted(fdr_entries, key=lambda x: (x["q_fdr"], x["p"]))
    return {
        "n_perms": n_perms,
        "n_tests": len(tests),
        "n_fdr_hypotheses": len(fdr_entries),
        "n_significant_q05": sum(1 for e in fdr_entries if e["q_fdr"] < 0.05),
        "n_significant_q01": sum(1 for e in fdr_entries if e["q_fdr"] < 0.01),
        "top_hits": fdr_sorted[:15],
        "tests": tests,
        "fdr_table": fdr_sorted,
    }


# ---------------------------------------------------------------------------
# TEST 3: Wheel-Sector <-> Starred-Paragraph Index Mapping (5,000 perms + BH FDR)
# ---------------------------------------------------------------------------

def _extract_starred_paragraphs(
    corpus: Dict[str, Any],
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
    dedrift_map: Optional[Dict[str, str]] = None,
    mode: str = "para_init",
) -> List[Dict[str, Any]]:
    """
    Extract ordered starred paragraphs across S184..S206.
    mode='para_init': split on is_para_init flag (primary).
    mode='ygap35': sensitivity split on vertical gap > 35 px between consecutive lines.
    """
    dedrift_map = dedrift_map or {}
    paragraphs: List[Dict[str, Any]] = []
    pages = corpus.get("pages", {})

    for sid in STARRED_SCANS:
        pg = pages.get(sid)
        if not pg:
            continue
        lns = [ln for ln in pg.get("lines", []) if ln.get("context", "paragraph") == "paragraph" and ln.get("words")]
        lns.sort(key=lambda ln: ln["words"][0]["bbox"][1] if ln["words"][0].get("bbox") else ln.get("line_idx", 0))
        cur_words: List[Dict[str, Any]] = []
        prev_y: Optional[float] = None
        for ln in lns:
            ws = ln["words"]
            cur_y = float(ws[0]["bbox"][1]) if ws[0].get("bbox") else None
            split_here = False
            if cur_words:
                if mode == "para_init":
                    split_here = bool(ws[0].get("is_para_init"))
                elif mode == "ygap35" and cur_y is not None and prev_y is not None:
                    split_here = (cur_y - prev_y) > 35.0
            if split_here:
                paragraphs.append(_pack_para(sid, len(paragraphs), cur_words, word_parses, prefixes, suffixes, dedrift_map))
                cur_words = []
            cur_words.extend(ws)
            prev_y = cur_y
        if cur_words:
            paragraphs.append(_pack_para(sid, len(paragraphs), cur_words, word_parses, prefixes, suffixes, dedrift_map))
    return paragraphs


def _pack_para(
    scan_id: str,
    idx: int,
    words: Sequence[Dict[str, Any]],
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
    dedrift_map: Dict[str, str],
) -> Dict[str, Any]:
    txts = [word_text(w).strip() for w in words if word_text(w).strip()]
    stems = []
    n_pfx = n_sfx = n_qo = 0
    for w, t in zip(words, txts):
        pfx, st, sfx = word_stem_fallback(t, word_parses, prefixes, suffixes)
        core = dedrift_map.get(w.get("word_id", ""), "") or st
        if core:
            stems.append(core)
        if pfx:
            n_pfx += 1
        if sfx:
            n_sfx += 1
        if sfx == "qo" or t.endswith("qo"):
            n_qo += 1
    n = max(len(txts), 1)
    mean_len = float(np.mean([len(t) for t in txts])) if txts else 0.0
    rep_ratio = 1.0 - (len(set(stems)) / max(len(stems), 1)) if stems else 0.0
    return {
        "para_idx": idx,
        "scan_id": scan_id,
        "n_words": len(txts),
        "texts": txts,
        "stems": stems,
        "struct_vec": [
            round(mean_len / 8.0, 4),
            round(n_pfx / n, 4),
            round(n_sfx / n, 4),
            round(n_qo / n, 4),
            round(rep_ratio, 4),
        ],
    }


def _pack_sector(
    label: str,
    scan_id: str,
    sector_idx: int,
    toks: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    txts = [t["text"] for t in toks if t["text"]]
    stems = [t["core"] or t["stem"] for t in toks if (t["core"] or t["stem"])]
    n_pfx = sum(1 for t in toks if t["prefix"])
    n_sfx = sum(1 for t in toks if t["suffix"])
    n_qo = sum(1 for t in toks if t["suffix"] == "qo" or t["text"].endswith("qo"))
    n = max(len(txts), 1)
    mean_len = float(np.mean([len(t) for t in txts])) if txts else 0.0
    rep_ratio = 1.0 - (len(set(stems)) / max(len(stems), 1)) if stems else 0.0
    return {
        "sector_label": label,
        "scan_id": scan_id,
        "sector_idx": sector_idx,
        "n_tokens": len(txts),
        "texts": txts,
        "stems": stems,
        "struct_vec": [
            round(mean_len / 8.0, 4),
            round(n_pfx / n, 4),
            round(n_sfx / n, 4),
            round(n_qo / n, 4),
            round(rep_ratio, 4),
        ],
    }


def _tfidf_cosine_matrix(
    docs_a: Sequence[Sequence[str]],
    docs_b: Sequence[Sequence[str]],
    min_df: int = 2,
) -> Tuple[np.ndarray, List[str]]:
    """Compute exact L2-normalized TF-IDF cosine similarity matrix (len(a), len(b))."""
    df: Counter[str] = Counter()
    for d in docs_a:
        for t in set(d):
            df[t] += 1
    for d in docs_b:
        for t in set(d):
            df[t] += 1
    vocab = sorted(t for t, c in df.items() if c >= min_df)
    if not vocab:
        return np.zeros((len(docs_a), len(docs_b)), dtype=np.float64), []
    v2i = {t: i for i, t in enumerate(vocab)}
    n_docs = len(docs_a) + len(docs_b)
    idf = np.array([math.log((n_docs + 1.0) / (df[t] + 1.0)) + 1.0 for t in vocab], dtype=np.float64)

    def _mat(docs: Sequence[Sequence[str]]) -> np.ndarray:
        M = np.zeros((len(docs), len(vocab)), dtype=np.float64)
        for i, d in enumerate(docs):
            c = Counter(d)
            for t, cnt in c.items():
                j = v2i.get(t)
                if j is not None:
                    M[i, j] = cnt * idf[j]
        norms = np.linalg.norm(M, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return M / norms

    A = _mat(docs_a)
    B = _mat(docs_b)
    return A @ B.T, vocab


def run_test3_sector_paragraph_mapping(
    wheel_data: Dict[str, Any],
    corpus: Dict[str, Any],
    word_parses: Dict[str, Dict[str, Any]],
    prefixes: Sequence[str],
    suffixes: Sequence[str],
    dedrift_map: Optional[Dict[str, str]] = None,
    n_perms: int = DEFAULT_N_PERMS,
    seed: int = 20260403,
) -> Dict[str, Any]:
    """
    Test whether starred paragraphs (S184..S206) align by sequence order,
    rare-stem signature, or structural transition signature with radial sectors
    of S115..S135.
    """
    rng = np.random.default_rng(seed)
    paragraphs = _extract_starred_paragraphs(corpus, word_parses, prefixes, suffixes, dedrift_map, mode="para_init")
    paragraphs_ygap = _extract_starred_paragraphs(corpus, word_parses, prefixes, suffixes, dedrift_map, mode="ygap35")

    # Filter wheel tokens strictly to S115..S135
    core_tokens = [t for t in wheel_data["all_tokens"] if t["scan_id"] in CORE_VOLVELLE_SCANS]

    # 1. Build 12 canonical clock sectors (30 deg each) across S115..S135
    clock_buckets: List[List[Dict[str, Any]]] = [[] for _ in range(12)]
    for t in core_tokens:
        clock_buckets[int(t["sector_idx"]) % 12].append(t)
    clock_sectors = [_pack_sector(f"CLOCK_{k:02d}", "S115-S135", k, b) for k, b in enumerate(clock_buckets)]

    # 2. Build sequential (folio, sector_idx) sectors across S115..S135
    seq_map: Dict[Tuple[str, int], List[Dict[str, Any]]] = defaultdict(list)
    for t in core_tokens:
        seq_map[(t["scan_id"], int(t["sector_idx"]) % 12)].append(t)
    seq_sectors = [
        _pack_sector(f"{sid}_SEC{k:02d}", sid, k, toks)
        for (sid, k), toks in sorted(seq_map.items())
        if len(toks) >= 2
    ]

    # Bin starred paragraphs into 12 equal sequential bands to match 12 clock sectors
    n_p = len(paragraphs)
    p_bands: List[Dict[str, Any]] = []
    for k in range(12):
        lo = int(round(k * n_p / 12.0))
        hi = int(round((k + 1) * n_p / 12.0))
        chunk = paragraphs[lo:hi]
        stems = [s for p in chunk for s in p["stems"]]
        txts = [w for p in chunk for w in p["texts"]]
        svec = np.mean([p["struct_vec"] for p in chunk], axis=0).tolist() if chunk else [0.0] * 5
        p_bands.append({
            "band_idx": k,
            "para_range": [lo, max(lo, hi - 1)],
            "n_paras": len(chunk),
            "texts": txts,
            "stems": stems,
            "struct_vec": [round(float(x), 4) for x in svec],
        })

    # Compute 12x12 stem similarity matrix (bands vs clock sectors)
    S_12_stem, vocab_12 = _tfidf_cosine_matrix(
        [b["stems"] for b in p_bands],
        [s["stems"] for s in clock_sectors],
        min_df=2,
    )

    # Compute 12x12 structural cosine similarity matrix (z-scored across rows/cols!)
    def _zscore_cos(va: Sequence[Sequence[float]], vb: Sequence[Sequence[float]]) -> np.ndarray:
        A = np.asarray(va, dtype=np.float64)
        B = np.asarray(vb, dtype=np.float64)
        A = (A - A.mean(axis=0, keepdims=True)) / (A.std(axis=0, keepdims=True) + 1e-9)
        B = (B - B.mean(axis=0, keepdims=True)) / (B.std(axis=0, keepdims=True) + 1e-9)
        An = A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
        Bn = B / np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-9)
        return An @ Bn.T

    S_12_struct = _zscore_cos(
        [b["struct_vec"] for b in p_bands],
        [s["struct_vec"] for s in clock_sectors],
    )

    # Full (n_para x n_seq_sectors) stem similarity matrix
    S_full_stem, vocab_full = _tfidf_cosine_matrix(
        [p["stems"] for p in paragraphs],
        [s["stems"] for s in seq_sectors],
        min_df=2,
    )

    # Test 3a: 12-sector circular-shift sequence alignment (stem & struct)
    def _circ_shift_test(mat: np.ndarray, metric_name: str) -> Dict[str, Any]:
        K = mat.shape[0]
        shift_means = np.array([float(np.mean([mat[i, (i + sh) % K] for i in range(K)])) for sh in range(K)])
        best_sh = int(np.argmax(shift_means))
        obs_max = float(shift_means[best_sh])
        obs_diag = float(shift_means[0])
        null_max = np.empty(n_perms, dtype=np.float64)
        null_diag = np.empty(n_perms, dtype=np.float64)
        idx = np.arange(K)
        for p in range(n_perms):
            perm = rng.permutation(K)
            pm = mat[:, perm]
            sm = [float(np.mean(pm[idx, (idx + sh) % K])) for sh in range(K)]
            null_max[p] = max(sm)
            null_diag[p] = sm[0]
        return {
            "name": metric_name,
            "best_shift": best_sh,
            "shift_profile": [round(float(x), 5) for x in shift_means],
            "obs_diag": round(obs_diag, 5),
            "obs_max": round(obs_max, 5),
            "null_max_mean": round(float(np.mean(null_max)), 5),
            "null_max_p95": round(float(np.percentile(null_max, 95)), 5),
            "z_max": round(float((obs_max - np.mean(null_max)) / (np.std(null_max) + 1e-9)), 3),
            "p_diag": float(mc_pvalue(null_diag, obs_diag)),
            "p_max": float(mc_pvalue(null_max, obs_max)),
        }

    t3_clock_stem = _circ_shift_test(S_12_stem, "clock12_stem_seq_order")
    t3_clock_struct = _circ_shift_test(S_12_struct, "clock12_struct_seq_order")

    # Test 3b: Sequential proportional index alignment on (N_para x N_seq_sectors)
    #          Each paragraph i aligns to proportional sector j = floor(i * N_sec / N_para)
    n_s = len(seq_sectors)
    prop_j = np.minimum((np.arange(n_p) * n_s / max(n_p, 1)).astype(np.int32), max(n_s - 1, 0))
    if n_p >= 10 and n_s >= 5 and S_full_stem.size > 0:
        obs_prop = float(np.mean(S_full_stem[np.arange(n_p), prop_j]))
        # Permute sector ordering (preserving marginal sector size & stem distribution)
        null_prop = np.empty(n_perms, dtype=np.float64)
        row_arange = np.arange(n_p)
        for p in range(n_perms):
            perm = rng.permutation(n_s)
            null_prop[p] = float(np.mean(S_full_stem[row_arange, perm[prop_j]]))
        p_prop = float(mc_pvalue(null_prop, obs_prop))
        t3_prop_stem = {
            "name": "sequential_prop_stem_alignment",
            "n_paragraphs": n_p,
            "n_sectors": n_s,
            "obs": round(obs_prop, 5),
            "null_mean": round(float(np.mean(null_prop)), 5),
            "null_p95": round(float(np.percentile(null_prop, 95)), 5),
            "z": round(float((obs_prop - np.mean(null_prop)) / (np.std(null_prop) + 1e-9)), 3),
            "p": p_prop,
        }
        # Test 3c: Structural vector proportional alignment
        S_full_struct = _zscore_cos(
            [p["struct_vec"] for p in paragraphs],
            [s["struct_vec"] for s in seq_sectors],
        )
        obs_ps = float(np.mean(S_full_struct[row_arange, prop_j]))
        null_ps = np.empty(n_perms, dtype=np.float64)
        for p in range(n_perms):
            perm = rng.permutation(n_s)
            null_ps[p] = float(np.mean(S_full_struct[row_arange, perm[prop_j]]))
        t3_prop_struct = {
            "name": "sequential_prop_struct_alignment",
            "n_paragraphs": n_p,
            "n_sectors": n_s,
            "obs": round(obs_ps, 5),
            "null_mean": round(float(np.mean(null_ps)), 5),
            "null_p95": round(float(np.percentile(null_ps, 95)), 5),
            "z": round(float((obs_ps - np.mean(null_ps)) / (np.std(null_ps) + 1e-9)), 3),
            "p": float(mc_pvalue(null_ps, obs_ps)),
        }

        # Test 3d: Diagonal monotonicity (Spearman-like correlation between para index and argmax sector)
        row_max = np.max(S_full_stem, axis=1)
        has_hit = row_max > 0
        if int(np.sum(has_hit)) >= 10:
            arg_j = np.argmax(S_full_stem[has_hit], axis=1).astype(np.float64)
            p_pos = np.where(has_hit)[0].astype(np.float64)
            # Pearson r of standardized ranks
            def _fast_r(x: np.ndarray, y: np.ndarray) -> float:
                xc = x - x.mean()
                yc = y - y.mean()
                denom = math.sqrt(float(np.dot(xc, xc) * np.dot(yc, yc)))
                return float(np.dot(xc, yc) / denom) if denom > 1e-12 else 0.0

            obs_r = abs(_fast_r(p_pos, arg_j))
            null_r = np.empty(n_perms, dtype=np.float64)
            for p in range(n_perms):
                null_r[p] = abs(_fast_r(p_pos, rng.permutation(arg_j)))
            t3_argmax_corr = {
                "name": "best_match_order_correlation",
                "n_active_paras": int(np.sum(has_hit)),
                "obs_abs_r": round(obs_r, 5),
                "null_mean": round(float(np.mean(null_r)), 5),
                "null_p95": round(float(np.percentile(null_r, 95)), 5),
                "z": round(float((obs_r - np.mean(null_r)) / (np.std(null_r) + 1e-9)), 3),
                "p": float(mc_pvalue(null_r, obs_r)),
            }
        else:
            t3_argmax_corr = {"name": "best_match_order_correlation", "skipped": True, "p": 1.0}

        # Top matched (paragraph, wheel_sector) pairs by rare-stem cosine
        flat_idx = np.argsort(S_full_stem.ravel())[::-1][:15]
        top_matches = []
        for fi in flat_idx:
            pi, sj = divmod(int(fi), n_s)
            score = float(S_full_stem[pi, sj])
            if score <= 0:
                break
            shared = sorted(set(paragraphs[pi]["stems"]) & set(seq_sectors[sj]["stems"]))
            top_matches.append({
                "para_idx": pi,
                "para_scan": paragraphs[pi]["scan_id"],
                "sector_label": seq_sectors[sj]["sector_label"],
                "cosine": round(score, 4),
                "shared_stems": shared[:8],
            })
    else:
        t3_prop_stem = {"name": "sequential_prop_stem_alignment", "skipped": True, "p": 1.0}
        t3_prop_struct = {"name": "sequential_prop_struct_alignment", "skipped": True, "p": 1.0}
        t3_argmax_corr = {"name": "best_match_order_correlation", "skipped": True, "p": 1.0}
        top_matches = []

    # BH FDR across all Test 3 hypotheses
    hyps = [
        ("clock12_stem_seq_order_max", t3_clock_stem["p_max"]),
        ("clock12_stem_seq_order_diag", t3_clock_stem["p_diag"]),
        ("clock12_struct_seq_order_max", t3_clock_struct["p_max"]),
        ("clock12_struct_seq_order_diag", t3_clock_struct["p_diag"]),
        ("sequential_prop_stem_alignment", t3_prop_stem["p"]),
        ("sequential_prop_struct_alignment", t3_prop_struct["p"]),
        ("best_match_order_correlation", t3_argmax_corr["p"]),
    ]
    qs = benjamini_hochberg([p for _, p in hyps])
    fdr_table = [{"hypothesis": h, "p": float(p), "q_fdr": round(q, 6)} for (h, p), q in zip(hyps, qs)]

    # Downsampled visualization matrix (36 para bands x n_s sectors or 12x12)
    return {
        "n_perms": n_perms,
        "n_starred_paragraphs": n_p,
        "n_starred_paragraphs_ygap35": len(paragraphs_ygap),
        "n_core_wheel_tokens": len(core_tokens),
        "n_seq_sectors": n_s,
        "n_vocab_12": len(vocab_12),
        "n_vocab_full": len(vocab_full),
        "n_significant_q05": sum(1 for e in fdr_table if e["q_fdr"] < 0.05),
        "clock12_stem_test": t3_clock_stem,
        "clock12_struct_test": t3_clock_struct,
        "sequential_prop_stem": t3_prop_stem,
        "sequential_prop_struct": t3_prop_struct,
        "best_match_order_corr": t3_argmax_corr,
        "fdr_table": fdr_table,
        "clock12_stem_matrix": [[round(float(v), 4) for v in row] for row in S_12_stem],
        "clock12_struct_matrix": [[round(float(v), 4) for v in row] for row in S_12_struct],
        "top_matches": top_matches,
    }


# ---------------------------------------------------------------------------
# Publication-Grade Plate Rendering via PIL / numpy (Zero Matplotlib)
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial Bold.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
        ]
    )
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _lerp_color(t: float, c0: Tuple[int, int, int], c1: Tuple[int, int, int]) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c0[0] + (c1[0] - c0[0]) * t),
        int(c0[1] + (c1[1] - c0[1]) * t),
        int(c0[2] + (c1[2] - c0[2]) * t),
    )


def render_ring_alignment_plate(
    results: Dict[str, Any],
    wheel_data: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render volvelle_ring_alignment.png showing sweep curves, polar wheel maps, and FDR bars."""
    W, H = 1600, 1020
    BG = (14, 18, 26)
    PANEL = (22, 28, 40)
    GRID = (45, 55, 72)
    TXT = (232, 236, 245)
    MUTED = (148, 160, 182)
    ACC_BLUE = (72, 168, 255)
    ACC_GOLD = (248, 196, 68)
    ACC_TEAL = (64, 214, 178)
    ACC_RED = (242, 96, 104)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(24, bold=True)
    f_sub = _load_font(15)
    f_h = _load_font(15, bold=True)
    f_sm = _load_font(12)
    f_xs = _load_font(11)

    t1 = results["test1_volvelle_alignment"]
    meta = results["metadata"]

    draw.text((34, 20), "PHASE 4 · TEST 1 — ROTATABLE CONCENTRIC VOLVELLE ALIGNMENT SWEEP", fill=TXT, font=f_title)
    draw.text(
        (34, 52),
        f"Corpus: {meta['corpus_version']} | {t1['n_ring_pair_tests']} ring-pair sweeps | {t1['n_fdr_hypotheses']} BH FDR hypotheses | "
        f"5 deg steps × {t1['n_perms']:,} ring-shuffle perms | q<0.05 hits: {t1['n_significant_q05']}",
        fill=MUTED,
        font=f_sub,
    )

    # Panel A (Top-Left): Pooled Inner vs Outer Angular Sweep Curve
    px0, py0, px1, py1 = 34, 88, 980, 520
    draw.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=PANEL, outline=GRID, width=1)
    main_test = next((t for t in t1["tests"] if t["name"] == "POOLED_INNER_VS_OUTER_NATIVE"), t1["tests"][0] if t1["tests"] else None)
    if main_test:
        draw.text((px0 + 18, py0 + 14), f"A. Angular Offset Sweep — {main_test['name']}  (n_in={main_test['n_in']}, n_out={main_test['n_out']})", fill=TXT, font=f_h)
        gx0, gy0, gx1, gy1 = px0 + 68, py0 + 54, px1 - 28, py1 - 48
        offsets = np.asarray(main_test["curves"]["offsets_deg"], dtype=np.float64)
        c_tot = np.asarray(main_test["curves"]["composite"], dtype=np.float64)
        c_cmp = np.asarray(main_test["curves"]["compound"], dtype=np.float64)
        c_col = np.asarray(main_test["curves"]["colloc"], dtype=np.float64)
        c_stm = np.asarray(main_test["curves"]["shared_stem"], dtype=np.float64)
        n_mean = np.asarray(main_test["metrics"]["composite"]["null_curve_mean"], dtype=np.float64)
        n_p95 = np.asarray(main_test["metrics"]["composite"]["null_curve_p95"], dtype=np.float64)

        ymax = max(float(max(c_tot.max(), n_p95.max())), 0.05) * 1.18
        for k in range(5):
            yv = ymax * k / 4.0
            yy = gy1 - (gy1 - gy0) * (k / 4.0)
            draw.line([(gx0, yy), (gx1, yy)], fill=GRID, width=1)
            draw.text((px0 + 14, yy - 7), f"{yv:.3f}", fill=MUTED, font=f_xs)
        for ang in range(0, 361, 45):
            xx = gx0 + (gx1 - gx0) * (ang / 360.0)
            draw.line([(xx, gy0), (xx, gy1)], fill=GRID, width=1)
            draw.text((xx - 12, gy1 + 8), f"{ang}°", fill=MUTED, font=f_xs)

        def _pts(arr: np.ndarray) -> List[Tuple[float, float]]:
            return [(gx0 + (gx1 - gx0) * (a / 360.0), gy1 - (gy1 - gy0) * (v / ymax)) for a, v in zip(offsets, arr)]

        # Shaded null band [0, p95]
        poly = [(gx0, gy1)] + _pts(n_p95) + [(gx1, gy1)]
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.polygon(poly, fill=(148, 160, 182, 42))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)

        draw.line(_pts(n_mean), fill=(148, 160, 182), width=2)
        draw.line(_pts(n_p95), fill=ACC_RED, width=2)
        draw.line(_pts(c_cmp), fill=ACC_BLUE, width=2)
        draw.line(_pts(c_col), fill=ACC_TEAL, width=2)
        draw.line(_pts(c_stm), fill=(190, 130, 255), width=2)
        draw.line(_pts(c_tot), fill=ACC_GOLD, width=3)

        # Peak marker
        best_i = int(np.argmax(c_tot))
        bx, by = _pts(c_tot)[best_i]
        draw.ellipse([bx - 5, by - 5, bx + 5, by + 5], fill=ACC_GOLD, outline=TXT, width=1)
        m_tot = main_test["metrics"]["composite"]
        draw.text(
            (gx0 + 8, gy0 + 4),
            f"Best composite: {offsets[best_i]:.0f}° ({c_tot[best_i]:.4f}) | null p95={m_tot['null_max_p95']:.4f} | p_max={m_tot['p_max']:.4f}, q={m_tot['q_max_fdr']:.4f}",
            fill=ACC_GOLD,
            font=f_sm,
        )
        # Legend pill below x-axis
        lx, ly = gx0 + 18, py1 - 24
        for col, lbl in [
            (ACC_GOLD, "Composite"),
            (ACC_BLUE, "Compound"),
            (ACC_TEAL, "Colloc"),
            ((190, 130, 255), "Shared Stem"),
            (ACC_RED, "Null 95%"),
            (MUTED, "Null Mean"),
        ]:
            draw.line([(lx, ly + 6), (lx + 18, ly + 6)], fill=col, width=3)
            draw.text((lx + 24, ly), lbl, fill=TXT, font=f_xs)
            lx += 126

    # Panel B (Top-Right): Polar Ring Token Maps of S115 & S128
    rx0, ry0, rx1, ry1 = 1002, 88, W - 34, 520
    draw.rounded_rectangle([rx0, ry0, rx1, ry1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((rx0 + 18, ry0 + 14), "B. Extracted Polar Ring Maps (Inner -> Outer)", fill=TXT, font=f_h)
    ring_colors = [ACC_GOLD, ACC_TEAL, ACC_BLUE, (215, 135, 255), ACC_RED]
    for idx_w, wkey in enumerate(("S115_W0", "S128_W0")):
        sw = wheel_data["subwheels"].get(wkey)
        cx_p = rx0 + (rx1 - rx0) // 2
        cy_p = ry0 + 145 + idx_w * 195
        rad_max = 76
        draw.text((rx0 + 20, cy_p - rad_max - 18), f"{wkey} ({sw['n_tokens'] if sw else 0} tok, {sw['n_rings_native'] if sw else 0} rings)", fill=TXT, font=f_sm)
        for rr in (0.35, 0.65, 0.95):
            r = rad_max * rr
            draw.ellipse([cx_p - r, cy_p - r, cx_p + r, cy_p + r], outline=GRID, width=1)
        for deg in range(0, 360, 30):
            ang = math.radians(deg)
            draw.line([(cx_p, cy_p), (cx_p + rad_max * math.cos(ang), cy_p + rad_max * math.sin(ang))], fill=(34, 42, 56), width=1)
        if sw:
            for t in sw["tokens"]:
                rr = min(max(t["radial_norm_r"], 0.12), 1.12) / 1.12
                ang = math.radians(t["angle_deg"])
                tx = cx_p + rr * rad_max * math.cos(ang)
                ty = cy_p + rr * rad_max * math.sin(ang)
                col = ring_colors[t["ring_native"] % len(ring_colors)]
                draw.ellipse([tx - 3.5, ty - 3.5, tx + 3.5, ty + 3.5], fill=col)

    # Panel C (Bottom-Left): Top 12 Hypotheses Obs vs Null p95 Bars
    bx0, by0, bx1, by1 = 34, 542, 980, H - 28
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((bx0 + 18, by0 + 14), "C. Top Ring-Pair Volvelle Hypotheses — Observed Max vs Ring-Shuffle 95% Null (BH FDR)", fill=TXT, font=f_h)
    top = t1["top_hits"][:12]
    max_bar = max([max(e["obs_max"], e["null_max_p95"]) for e in top] + [0.05]) * 1.1
    row_h = 30
    m_abbr = {"compound": "cmp", "colloc": "col", "shared_stem": "stm", "composite": "TOT"}
    for i, e in enumerate(top):
        yy = by0 + 48 + i * row_h
        lbl = f"{e['test'][:24]} [{m_abbr.get(e['metric'], e['metric'][:3])}]"
        draw.text((bx0 + 18, yy + 4), lbl, fill=TXT, font=f_xs)
        bar_x0, bar_w = bx0 + 250, 415
        wo = bar_w * (e["obs_max"] / max_bar)
        wn = bar_w * (e["null_max_p95"] / max_bar)
        col = ACC_TEAL if e["q_max_fdr"] < 0.05 else ACC_BLUE
        draw.rectangle([bar_x0, yy + 5, bar_x0 + wo, yy + 19], fill=col)
        draw.line([(bar_x0 + wn, yy + 2), (bar_x0 + wn, yy + 22)], fill=ACC_RED, width=2)
        tag = f"obs={e['obs_max']:.3f}  p95={e['null_max_p95']:.3f}  @{e['best_offset_deg']:.0f}°  q={e['q_max_fdr']:.4f}"
        draw.text((bar_x0 + bar_w + 14, yy + 4), tag, fill=ACC_TEAL if e["q_max_fdr"] < 0.05 else MUTED, font=f_xs)

    # Panel D (Bottom-Right): Key Examples & Verdict Summary
    dx0, dy0, dx1, dy1 = 1002, 542, W - 34, H - 28
    draw.rounded_rectangle([dx0, dy0, dx1, dy1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((dx0 + 18, dy0 + 14), "D. Volvelle Alignment Verdict & Sample Hits", fill=TXT, font=f_h)
    verdict = "SIGNAL DETECTED" if t1["n_significant_q05"] > 0 else "CLEAN NULL (no offset beats FDR)"
    vcol = ACC_TEAL if t1["n_significant_q05"] > 0 else ACC_GOLD
    draw.rounded_rectangle([dx0 + 18, dy0 + 44, dx1 - 18, dy0 + 82], radius=6, fill=(28, 36, 52), outline=vcol, width=2)
    draw.text((dx0 + 30, dy0 + 54), f"Test 1 Verdict: {verdict}", fill=vcol, font=f_h)

    lines = [
        f"Wheel scans covered: {wheel_data['summary']['n_wheel_scans_targeted']} scans ({wheel_data['summary']['n_subwheels']} sub-wheels)",
        f"Total wheel polar tokens: {wheel_data['summary']['n_total_tokens']}",
        f"  Labels: {wheel_data['summary']['n_label_tokens']}  |  Polar rings: {wheel_data['summary']['n_polar_ring_tokens']}",
        f"Significant (q < 0.05): {t1['n_significant_q05']} / {t1['n_fdr_hypotheses']}",
        f"Significant (q < 0.01): {t1['n_significant_q01']} / {t1['n_fdr_hypotheses']}",
        "",
        "Sample aligned pairs at peak composite offset:",
    ]
    if main_test:
        for ex in main_test.get("examples_at_best_composite", [])[:9]:
            flags = ",".join(k for k, v in [("CMP", ex.get("compound")), ("COL", ex.get("colloc")), ("STM", ex.get("shared_stem"))] if v)
            lines.append(f"  {ex['inner']} + {ex['outer']}  [{flags}]")
    yy = dy0 + 96
    for ln in lines:
        draw.text((dx0 + 20, yy), ln, fill=TXT if not ln.startswith("  ") else MUTED, font=f_sm)
        yy += 21

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp.png")
    img.save(tmp_path, format="PNG")
    os.replace(tmp_path, out_path)


def render_transition_test_plate(
    results: Dict[str, Any],
    out_path: Path,
) -> None:
    """Render volvelle_transition_test.png showing polar step histograms, Test 3 heatmap, and scorecard."""
    W, H = 1600, 1020
    BG = (14, 18, 26)
    PANEL = (22, 28, 40)
    GRID = (45, 55, 72)
    TXT = (232, 236, 245)
    MUTED = (148, 160, 182)
    ACC_BLUE = (72, 168, 255)
    ACC_GOLD = (248, 196, 68)
    ACC_TEAL = (64, 214, 178)
    ACC_RED = (242, 96, 104)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    f_title = _load_font(24, bold=True)
    f_sub = _load_font(15)
    f_h = _load_font(15, bold=True)
    f_sm = _load_font(12)
    f_xs = _load_font(11)

    t2 = results["test2_angular_transitions"]
    t3 = results["test3_sector_paragraph_mapping"]
    meta = results["metadata"]

    draw.text((34, 20), "PHASE 4 · TESTS 2 & 3 — ANGULAR-STEP TRANSITIONS & STARRED-PARAGRAPH MAPPING", fill=TXT, font=f_title)
    draw.text(
        (34, 52),
        f"Corpus: {meta['corpus_version']} | Test 2: {t2['n_fdr_hypotheses']} BH FDR hyps ({t2['n_significant_q05']} q<0.05) | "
        f"Test 3: {t3['n_starred_paragraphs']} starred paras × {t3['n_seq_sectors']} sectors ({t3['n_significant_q05']} q<0.05)",
        fill=MUTED,
        font=f_sub,
    )

    # Top row: 4 polar rose plots of dtheta for key sections against pooled_all_wheels
    t2_by_name = {t["name"]: t for t in t2["tests"]}
    conduit_key = "s145_conduits__pooled_all_wheels" if "s145_conduits__pooled_all_wheels" in t2_by_name else "conduit_all__pooled_all_wheels"
    conduit_title = "S145 Conduits" if conduit_key.startswith("s145") else "Conduits (S136..S158)"
    target_roses = [
        (conduit_key, conduit_title),
        ("starred_recipes__pooled_all_wheels", "S184..S206 Starred"),
        ("jar_catalogs__pooled_all_wheels", "S163..S183 Jars"),
        ("all_body__pooled_all_wheels", "All Non-Wheel Body"),
    ]
    pw = 368
    for i, (key, title) in enumerate(target_roses):
        px0 = 34 + i * (pw + 19)
        py0, px1, py1 = 88, px0 + pw, 480
        draw.rounded_rectangle([px0, py0, px1, py1], radius=10, fill=PANEL, outline=GRID, width=1)
        draw.text((px0 + 16, py0 + 14), f"A{i+1}. {title}", fill=TXT, font=f_h)
        rec = t2_by_name.get(key)
        cx, cy = (px0 + px1) // 2, py0 + 205
        rmax = 122
        for frac in (0.33, 0.67, 1.0):
            r = rmax * frac
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GRID, width=1)
        for deg in range(0, 360, 45):
            ang = math.radians(deg)
            draw.line([(cx, cy), (cx + rmax * math.cos(ang), cy + rmax * math.sin(ang))], fill=(34, 42, 56), width=1)
        if rec:
            h_obs = np.asarray(rec["hist_obs"], dtype=np.float64)
            h_nul = np.asarray(rec["hist_null_mean"], dtype=np.float64)
            vmax = max(float(max(h_obs.max(), h_nul.max())), 0.04) * 1.15
            nb = len(h_obs)
            bw = 360.0 / nb
            for b in range(nb):
                a0 = b * bw
                a1 = (b + 1) * bw
                r_o = rmax * (h_obs[b] / vmax)
                pts = [(cx, cy)]
                for s in range(5):
                    aa = math.radians(a0 + (a1 - a0) * s / 4.0)
                    pts.append((cx + r_o * math.cos(aa), cy + r_o * math.sin(aa)))
                draw.polygon(pts, fill=ACC_BLUE, outline=BG)
            # Null mean curve
            n_pts = []
            for b in range(nb + 1):
                aa = math.radians((b + 0.5) * bw)
                rn = rmax * (h_nul[b % nb] / vmax)
                n_pts.append((cx + rn * math.cos(aa), cy + rn * math.sin(aa)))
            draw.line(n_pts, fill=ACC_RED, width=2)
            mr = rec["metrics"]["rayleigh_R"]
            mp = rec["metrics"]["peak_bin_frac"]
            draw.text((px0 + 16, py1 - 56), f"pairs={rec['n_mapped_pairs']:,} | R={mr['obs']:.4f} (q={mr['q_fdr']:.4f})", fill=ACC_TEAL if mr["q_fdr"] < 0.05 else MUTED, font=f_xs)
            draw.text((px0 + 16, py1 - 36), f"peak={mp['obs']:.4f} @{rec['best_step_peak_deg']:.0f}° (q={mp['q_fdr']:.4f})", fill=ACC_TEAL if mp["q_fdr"] < 0.05 else MUTED, font=f_xs)
            draw.text((px0 + 16, py1 - 18), "Blue=obs dtheta · Red=shuffled null", fill=MUTED, font=f_xs)
        else:
            draw.text((px0 + 60, cy), "Insufficient pairs", fill=MUTED, font=f_sm)

    # Bottom-Left: 12x12 Starred-Paragraph Band vs Wheel Clock-Sector Stem Heatmap
    hx0, hy0, hx1, hy1 = 34, 506, 610, H - 28
    draw.rounded_rectangle([hx0, hy0, hx1, hy1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((hx0 + 18, hy0 + 14), "B. Test 3: 12 Para Bands × 12 Wheel Sectors (Stem TF-IDF)", fill=TXT, font=f_h)
    mat = np.asarray(t3["clock12_stem_matrix"], dtype=np.float64)
    cell = 32
    mx0, my0 = hx0 + 82, hy0 + 58
    mmax = max(float(mat.max()), 0.05)
    for i in range(12):
        draw.text((mx0 - 52, my0 + i * cell + 9), f"P{i:02d}", fill=MUTED, font=f_xs)
        draw.text((mx0 + i * cell + 6, my0 - 20), f"S{i:02d}", fill=MUTED, font=f_xs)
        for j in range(12):
            v = mat[i, j] / mmax
            col = _lerp_color(v, (24, 34, 54), (248, 196, 68))
            x0, y0 = mx0 + j * cell, my0 + i * cell
            draw.rectangle([x0, y0, x0 + cell - 2, y0 + cell - 2], fill=col)
            if i == j:
                draw.rectangle([x0, y0, x0 + cell - 2, y0 + cell - 2], outline=ACC_TEAL, width=1)
    cs = t3["clock12_stem_test"]
    draw.text((hx0 + 18, hy1 - 30), f"diag={cs['obs_diag']:.4f} (p={cs['p_diag']:.4f}) | best shift={cs['best_shift']} ({cs['obs_max']:.4f}, p={cs['p_max']:.4f})", fill=MUTED, font=f_xs)

    # Bottom-Middle: Circular-Shift Profiles (Stem & Structural)
    sx0, sy0, sx1, sy1 = 632, 506, 1080, H - 28
    draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((sx0 + 18, sy0 + 14), "C. Test 3: Circular Phase-Shift Profiles", fill=TXT, font=f_h)
    prof_s = np.asarray(t3["clock12_stem_test"]["shift_profile"], dtype=np.float64)
    prof_t = np.asarray(t3["clock12_struct_test"]["shift_profile"], dtype=np.float64)
    gx0, gy0, gx1, gy1 = sx0 + 48, sy0 + 58, sx1 - 24, sy1 - 74
    ymin = min(float(prof_s.min()), float(prof_t.min()), -0.1)
    ymax = max(float(prof_s.max()), float(prof_t.max()), 0.25) * 1.15
    yrng = max(ymax - ymin, 1e-6)
    for k in range(5):
        yv = ymin + yrng * (k / 4.0)
        yy = gy1 - (gy1 - gy0) * (k / 4.0)
        draw.line([(gx0, yy), (gx1, yy)], fill=(34, 42, 56), width=1)
        draw.text((sx0 + 8, yy - 6), f"{yv:+.2f}", fill=MUTED, font=f_xs)
    yzero = gy1 - (gy1 - gy0) * ((0.0 - ymin) / yrng)
    draw.line([(gx0, yzero), (gx1, yzero)], fill=GRID, width=1)
    for sh in range(0, 12, 2):
        xx = gx0 + (gx1 - gx0) * (sh / 11.0)
        draw.line([(xx, gy0), (xx, gy1)], fill=(34, 42, 56), width=1)
        draw.text((xx - 4, gy1 + 6), f"{sh}", fill=MUTED, font=f_xs)
    pts_s = [(gx0 + (gx1 - gx0) * (sh / 11.0), gy1 - (gy1 - gy0) * ((v - ymin) / yrng)) for sh, v in enumerate(prof_s)]
    pts_t = [(gx0 + (gx1 - gx0) * (sh / 11.0), gy1 - (gy1 - gy0) * ((v - ymin) / yrng)) for sh, v in enumerate(prof_t)]
    draw.line(pts_s, fill=ACC_GOLD, width=3)
    draw.line(pts_t, fill=ACC_TEAL, width=3)
    for x, y in pts_s:
        draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=ACC_GOLD)
    for x, y in pts_t:
        draw.ellipse([x - 3, y - 3, x + 3, y + 3], fill=ACC_TEAL)
    draw.text((gx0 + 95, gy1 + 22), "Circular Sector Shift (×30°)", fill=MUTED, font=f_xs)
    draw.text((sx0 + 18, sy1 - 38), "Gold = Stem Cosine | Teal = Structural Cosine", fill=TXT, font=f_xs)
    st = t3["clock12_struct_test"]
    draw.text((sx0 + 18, sy1 - 20), f"Struct best shift={st['best_shift']} ({st['obs_max']:.3f}, p={st['p_max']:.4f})", fill=MUTED, font=f_xs)

    # Bottom-Right: Complete Test 2 & 3 FDR Scorecard
    cx0, cy0, cx1, cy1 = 1102, 506, W - 34, H - 28
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=10, fill=PANEL, outline=GRID, width=1)
    draw.text((cx0 + 18, cy0 + 14), "D. Top BH FDR Hits (Tests 2 & 3)", fill=TXT, font=f_h)
    yy = cy0 + 48
    draw.text((cx0 + 18, yy), "TEST 2 (Angular Step Cipher-Cylinder):", fill=ACC_BLUE, font=f_sm)
    yy += 22
    for e in t2["top_hits"][:9]:
        col = ACC_TEAL if e["q_fdr"] < 0.05 else MUTED
        draw.text((cx0 + 18, yy), f"{e['test'][:23]} · {e['metric'][:8]:8s} z={e['z']:+.2f} q={e['q_fdr']:.4f}", fill=col, font=f_xs)
        yy += 20
    yy += 12
    draw.text((cx0 + 18, yy), "TEST 3 (Wheel-Sector <-> Starred Paras):", fill=ACC_GOLD, font=f_sm)
    yy += 22
    for e in t3["fdr_table"]:
        col = ACC_TEAL if e["q_fdr"] < 0.05 else MUTED
        hshort = e["hypothesis"].replace("sequential_prop_", "seq_prop_").replace("best_match_order_", "best_match_")
        draw.text((cx0 + 18, yy), f"{hshort[:28]:28s} p={e['p']:.4f} q={e['q_fdr']:.4f}", fill=col, font=f_xs)
        yy += 20

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(".tmp.png")
    img.save(tmp_path, format="PNG")
    os.replace(tmp_path, out_path)


# ---------------------------------------------------------------------------
# Full Pipeline Runner
# ---------------------------------------------------------------------------

def run_pipeline(
    prefer_v4: bool = True,
    n_perms: int = DEFAULT_N_PERMS,
    out_json: Optional[Path] = None,
    render_plates: bool = True,
) -> Dict[str, Any]:
    """Execute complete Phase 4 Attack 2 radial wheel volvelle suite."""
    t0 = time.time()
    inp = load_inputs(prefer_v4=prefer_v4)
    wheel_data = extract_wheel_tokens(
        inp["corpus"],
        inp["labels"],
        inp["wheel_geoms"],
        inp["word_parses"],
        inp["prefixes"],
        inp["suffixes"],
        inp["dedrift_map"],
    )
    body_ref = build_body_reference(
        inp["corpus"],
        inp["word_parses"],
        inp["prefixes"],
        inp["suffixes"],
        inp["dedrift_map"],
    )

    test1 = run_test1_volvelle_alignment(wheel_data, body_ref, n_perms=n_perms)
    test2 = run_test2_angular_transitions(wheel_data, body_ref, n_perms=n_perms)
    test3 = run_test3_sector_paragraph_mapping(
        wheel_data,
        inp["corpus"],
        inp["word_parses"],
        inp["prefixes"],
        inp["suffixes"],
        inp["dedrift_map"],
        n_perms=n_perms,
    )

    elapsed = round(time.time() - t0, 2)
    any_sig = (
        test1["n_significant_q05"] > 0
        or test2["n_significant_q05"] > 0
        or test3["n_significant_q05"] > 0
    )

    plate_align = PLATES_DIR / "volvelle_ring_alignment.png"
    plate_trans = PLATES_DIR / "volvelle_transition_test.png"

    results = {
        "metadata": {
            "phase": "4_attack2_wheel_volvelle",
            "corpus_path": inp["corpus_path"],
            "labels_path": inp["labels_path"],
            "corpus_version": inp["corpus_version"],
            "dedrifted_stream_used": inp["dedrifted_path"] is not None,
            "dedrifted_path": inp["dedrifted_path"],
            "n_perms": n_perms,
            "offset_step_deg": DELTA_STEP_DEG,
            "elapsed_sec": elapsed,
            "wheel_scans": list(WHEEL_SCANS),
            "overall_verdict": (
                "VOLVELLE_OR_INDEX_SIGNAL_DETECTED"
                if any_sig
                else "CLEAN_NULL_NO_VOLVELLE_OR_INDEX_SIGNAL_AT_FDR_0.05"
            ),
            "plates": {
                "volvelle_ring_alignment": str(plate_align),
                "volvelle_transition_test": str(plate_trans),
            },
        },
        "wheel_extraction_summary": wheel_data["summary"],
        "subwheel_inventory": [
            {
                "wheel_key": sw["wheel_key"],
                "scan_id": sw["scan_id"],
                "wheel_idx": sw["wheel_idx"],
                "cx": sw["cx"],
                "cy": sw["cy"],
                "r_outer": sw["r_outer"],
                "n_tokens": sw["n_tokens"],
                "n_polar_ring": sw["n_polar_ring"],
                "n_labels": sw["n_labels"],
                "n_rings_native": sw["n_rings_native"],
            }
            for sw in sorted(wheel_data["subwheels"].values(), key=lambda x: x["wheel_key"])
        ],
        "body_reference_summary": {
            "n_attested_words_ge2": len(body_ref["attested_words_ge2"]),
            "n_attested_bigrams": len(body_ref["attested_bigrams_set"]),
            "section_pair_counts": {k: len(v) for k, v in body_ref["section_pairs"].items()},
        },
        "test1_volvelle_alignment": test1,
        "test2_angular_transitions": test2,
        "test3_sector_paragraph_mapping": test3,
    }

    if out_json is not None:
        atomic_write_json(out_json, results)
    if render_plates:
        render_ring_alignment_plate(results, wheel_data, plate_align)
        render_transition_test_plate(results, plate_trans)

    return results


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Phase 4 Attack 2: Radial Wheels as Physical Volvelle Keys")
    ap.add_argument("--perms", type=int, default=DEFAULT_N_PERMS, help="Permutation count per test")
    ap.add_argument("--prefer-v4", action="store_true", default=True, help="Use corpus_v4/labels_v4 when present")
    ap.add_argument("--force-v3", action="store_true", help="Force prototyping on v3 inputs")
    ap.add_argument("--out", type=str, default=str(V4_DIR / "volvelle_results.json"), help="Output JSON path")
    ap.add_argument("--no-plates", action="store_true", help="Skip rendering PNG plates")
    args = ap.parse_args()

    res = run_pipeline(
        prefer_v4=not args.force_v3,
        n_perms=args.perms,
        out_json=Path(args.out),
        render_plates=not args.no_plates,
    )
    meta = res["metadata"]
    t1 = res["test1_volvelle_alignment"]
    t2 = res["test2_angular_transitions"]
    t3 = res["test3_sector_paragraph_mapping"]
    print(f"[wheel-volvelle] done in {meta['elapsed_sec']}s | corpus={meta['corpus_version']} | dedrifted={meta['dedrifted_stream_used']}")
    print(f"  Verdict: {meta['overall_verdict']}")
    print(f"  Test 1 (Volvelle Alignment): {t1['n_significant_q05']}/{t1['n_fdr_hypotheses']} q<0.05")
    for h in t1["top_hits"][:3]:
        print(f"    - {h['test']} [{h['metric']}] @{h['best_offset_deg']:.0f}deg obs={h['obs_max']} p95={h['null_max_p95']} z={h['z_max']} p={h['p_max']:.4f} q={h['q_max_fdr']:.4f}")
    print(f"  Test 2 (Angular Step): {t2['n_significant_q05']}/{t2['n_fdr_hypotheses']} q<0.05")
    for h in t2["top_hits"][:3]:
        print(f"    - {h['test']} [{h['metric']}] @{h['best_step_deg']:.0f}deg obs={h['obs']} p95={h['null_p95']} z={h['z']} p={h['p']:.4f} q={h['q_fdr']:.4f}")
    print(f"  Test 3 (Sector<->Para): {t3['n_significant_q05']}/{len(t3['fdr_table'])} q<0.05")
    for h in t3["fdr_table"][:3]:
        print(f"    - {h['hypothesis']} p={h['p']:.4f} q={h['q_fdr']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
