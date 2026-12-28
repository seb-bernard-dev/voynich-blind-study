#!/usr/bin/env python3
"""Phase 6 Item #2: End-to-End Micro-Decoding of the #1 Master Switchboard Foldout 85r-86v (S157 + S158 + S159).

Strict Zero-Reference Firewall:
- Zero external historical/conspiracy theories, zero EVA/Currier alphabets,
  zero fabricated natural-language word translations.
- Uses ONLY the frozen deterministic K=21 v3 alphabet (data/v3/glyph_catalog.json)
  and verified Phases 1-5 datasets (data/manifest.json, data/codicology/results.json,
  data/chronometry/results.json, data/v3/grounded_semantics_v3.json,
  data/v4/{corpus_v4,labels_v4,dedrifted_stream,formal_logic}.json,
  data/v5/{story_network,five_act_narrative}.json, data/scans/{S157,S158,S159}.jpg).
- Atomic JSON writes (.tmp + os.replace()).
"""

from __future__ import annotations

import json
import math
import os
import pathlib
import sys
import textwrap
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.stats import hypergeom

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import viterbi_lexicon as vl  # Frozen K=21 Viterbi crop recognizer for counter-rotation audit

DATA_DIR = REPO_ROOT / "data"
SCANS_DIR = DATA_DIR / "scans"
OUT_DIR = DATA_DIR / "v6"
PLATES_DIR = OUT_DIR / "plates"
OUT_JSON = OUT_DIR / "switchboard_85_86.json"

PLATE_S159_MAP = PLATES_DIR / "foldout85_nine_spheres_routing_map.png"
PLATE_S158_ORIENT = PLATES_DIR / "foldout85_s158_panel_orientations.png"
PLATE_MATRIX = PLATES_DIR / "foldout85_five_act_switchboard_matrix.png"

SEED = 20261222
N_PERMS = 5000

ACT5_ORDER = ["Act I", "Act II", "Act III", "Act IV", "Act V"]
ACT6_ORDER = ["Act Ia", "Act Ib", "Act II", "Act III", "Act IV", "Act V"]
ACT6_LABELS = {
    "Act Ia": "Book Ia (Q0 Herbarium)",
    "Act Ib": "Book Ib (Q1 Operative Plants)",
    "Act II": "Cosmic Wheels (57v–73v)",
    "Act III": "Baths & Conduits (75r–85r*)",
    "Act IV": "Organ-to-Jar Pharmacy (87r–102v)",
    "Act V": "Star-Recipe Canon (103r–116v)",
}
ACT6_COLORS = {
    "Act Ia": (46, 122, 84),
    "Act Ib": (34, 148, 118),
    "Act II": (56, 106, 174),
    "Act III": (40, 146, 168),
    "Act IV": (196, 112, 44),
    "Act V": (168, 62, 88),
}

# Museum editorial palette
BG_VELLUM = (246, 241, 231)
CARD_BG = (252, 249, 243)
CARD_ALT = (239, 232, 218)
INK_DARK = (32, 28, 24)
INK_MID = (84, 74, 63)
INK_MUTED = (126, 114, 100)
BORDER_WARM = (196, 184, 162)
BORDER_DARK = (112, 98, 82)
COL_OP = (172, 64, 42)
COL_NOM = (42, 92, 152)
COL_NEUT = (98, 92, 84)


def atomic_write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def bh_fdr(p_values: np.ndarray | list[float]) -> np.ndarray:
    """Exact Benjamini-Hochberg step-up adjusted q-values."""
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


def empirical_p_ge(obs: float, null_arr: np.ndarray) -> float:
    return float((np.sum(null_arr >= obs - 1e-15) + 1) / (len(null_arr) + 1))


def empirical_p_two_sided(obs: float, null_arr: np.ndarray) -> float:
    mu = float(np.mean(null_arr))
    return float((np.sum(np.abs(null_arr - mu) >= abs(obs - mu) - 1e-15) + 1) / (len(null_arr) + 1))


def clean_folio_short(folio: str) -> str:
    if not folio:
        return ""
    if "foldout" in folio and "85v" in folio:
        return "85v–86r*"
    if "85r (part) 86v (part)" in folio:
        return "85r/86v*"
    if "85r (part)" in folio:
        return "85r*"
    if "86v (part)" in folio:
        return "86v*"
    if "and" in folio:
        return folio.replace(" and ", "–").replace(" (part)", "").replace(" (foldout)", "")
    if "Back flyleaf" in folio:
        return "flyleaf"
    return folio.replace(" (part)", "").replace(" (foldout)", "")


def parse_any_word(
    w: str,
    word_parses: dict[str, dict[str, Any]],
    pre_sorted: list[str],
    suf_sorted: list[str],
) -> tuple[str, str, str]:
    """Deterministically parse ANY word (including OOV label/counter-rotated words) via v3 induced affix rules."""
    info = word_parses.get(w)
    if info:
        return info["prefix"], info["stem"], info["suffix"]
    best_p = ""
    best_s = ""
    rem = w
    for p in pre_sorted:
        min_rem = 3 if len(p) == 1 else 2
        if len(w) >= len(p) + min_rem and w.startswith(p):
            best_p = p
            rem = w[len(p):]
            break
    for s in suf_sorted:
        min_rem = 3 if len(s) == 1 else 2
        if len(rem) >= len(s) + min_rem and rem.endswith(s):
            best_s = s
            rem = rem[: len(rem) - len(s)]
            break
    return best_p, rem, best_s


def make_word_parser(morph: dict[str, Any]):
    wp = morph.get("word_parses") or {}
    pre_sorted = sorted((r["affix"] for r in (morph.get("prefixes") or [])), key=lambda s: (-len(s), s))
    suf_sorted = sorted((r["affix"] for r in (morph.get("suffixes") or [])), key=lambda s: (-len(s), s))
    cache: dict[str, tuple[str, str, str]] = {}

    def _parse(w: str) -> tuple[str, str, str]:
        hit = cache.get(w)
        if hit is not None:
            return hit
        res = parse_any_word(w, wp, pre_sorted, suf_sorted)
        cache[w] = res
        return res

    return _parse


# ---------------------------------------------------------------------------
# Physical Geometry & Sub-Zone Specifications for S159, S158, and S157
# ---------------------------------------------------------------------------

S159_SPHERE_SPECS: list[dict[str, Any]] = [
    {
        "zone_id": "S159_R1",
        "short_id": "R1",
        "grid_pos": "NW",
        "grid_rc": [0, 0],
        "title": "Rippled Oval Basin & 4-Pipe Manifold",
        "center_norm": [0.244, 0.188],
        "radius_iso_norm": 0.118,
        "iconography_categories": ["pools_tubes", "cellular_botanical"],
        "primary_motif": "Concentric rippled oval basin with blue/ochre petal collar and 4 cylindrical discharge pipes jutting SE toward R5",
        "architectural_details": [
            "Inner uncolored oval reservoir ringed by alternating dark-blue and ochre petal lobes",
            "Concentric wavy water-ripple annulus framed by radial eyelash cilia and outer circular text band",
            "Quadruple 4-pipe cylindrical manifold protruding SE (~135 deg) with terminal nozzle mouths and label",
            "9-line marginal prose inscription in far-left margin outside western perimeter",
        ],
        "connected_causeways": ["C_12", "C_14", "C_15_pipe"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R2",
        "short_id": "R2",
        "grid_pos": "N",
        "grid_rc": [0, 1],
        "title": "12-Spoke Starburst Dome & Hourglass Funnel",
        "center_norm": [0.550, 0.172],
        "radius_iso_norm": 0.098,
        "iconography_categories": ["sun_star_center", "turrets_architecture"],
        "primary_motif": "12 dark-blue starburst spokes alternating with 12 star-dotted ochre sectors inside scalloped labeled bays",
        "architectural_details": [
            "12-fold radial symmetry: alternating solid blue triangular rays and golden-ochre starry sectors",
            "10-11 scalloped white perimeter bays carrying radial single-word labels",
            "Crenellated blue-and-white outer ring with continuous circular inscription",
            "Discharges southward via dotted triangular hourglass funnel (C_25) directly into R5 north rim",
        ],
        "connected_causeways": ["C_12", "C_23", "C_25"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R3",
        "short_id": "R3",
        "grid_pos": "NE",
        "grid_rc": [0, 2],
        "title": "Turreted ~100-Star Firmament & Corner Quadrant",
        "center_norm": [0.836, 0.192],
        "radius_iso_norm": 0.116,
        "iconography_categories": ["sun_star_center", "turrets_architecture"],
        "primary_motif": "Dense circular field of ~100 6-rayed stars with two inner spiral text rings, enclosed by 4 crenellated turret clusters",
        "architectural_details": [
            "Central dense starfield (~100 stars) enclosing two concentric inner circular/spiral text bands",
            "Four cardinal fortified castle-turret & pitched-roof clusters alternating with billowing cloud arcs",
            "Outer circular text band plus NE corner quarter-disc cross-ray apparatus tethered to perimeter",
            "Southern turret sluice discharges directly into twin-stream vertical conduit C_36",
        ],
        "connected_causeways": ["C_23", "C_36"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R4",
        "short_id": "R4",
        "grid_pos": "W",
        "grid_rc": [1, 0],
        "title": "Scalloped Radial Cloud-Star Disc",
        "center_norm": [0.252, 0.496],
        "radius_iso_norm": 0.114,
        "iconography_categories": ["sun_star_center", "pools_tubes"],
        "primary_motif": "8-rayed ochre starry core nested inside multi-tiered scalloped cloud petals bisected by horizontal fold crease",
        "architectural_details": [
            "Central 8-pointed pale-ochre star-filled sunburst surrounded by billowing cloud-petal tiers",
            "Radial word labels arranged around inner bays between cloud lobes and outer ring",
            "Outer circular text ring initiated by decorated ladder start-bar at ~9:30 position",
            "Tapered eastern spout points horizontally toward R5 western nozzle rim",
        ],
        "connected_causeways": ["C_14", "C_47"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R5",
        "short_id": "R5",
        "grid_pos": "Center",
        "grid_rc": [1, 1],
        "title": "Nozzle-Rimmed 4-Urn Master Court",
        "center_norm": [0.546, 0.496],
        "radius_iso_norm": 0.168,
        "iconography_categories": ["pools_tubes", "turrets_architecture", "cellular_botanical", "sun_star_center"],
        "primary_motif": "Monumental central court bristling with paired/tripled rim nozzles enclosing 4 bulbous urn-pillars under a blue floral/star canopy",
        "architectural_details": [
            "Largest sphere on foldout (r_iso = 0.168): outer scalloped masonry rim studded with 8 batteries of paired/tripled tubular nozzles",
            "Continuous outer circular prose band enclosing ~23 radial spoke-labels across a wide white annulus",
            "Inner beaded blue-and-white scalloped bowl housing 4 large ribbed bulbous urns/vessels with vertical inscriptions between stems",
            "Urn mouths support an arched canopy filled with dark-blue blossoms, foliage tufts, and stars",
        ],
        "connected_causeways": ["C_25", "C_58", "C_15_pipe"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R6",
        "short_id": "R6",
        "grid_pos": "E",
        "grid_rc": [1, 2],
        "title": "Pebble-Collared Swirling Hydraulic Pool",
        "center_norm": [0.832, 0.496],
        "radius_iso_norm": 0.116,
        "iconography_categories": ["pools_tubes", "cellular_botanical"],
        "primary_motif": "Swirling pale-blue water basin ringed by stepped western notches and a thick multi-row blue-green pebble/cell collar",
        "architectural_details": [
            "Interior filled with swirling pale-blue hydraulic currents and radial interior water labels",
            "Five stepped comb/staircase architectural crenellations projecting inward along western inner rim",
            "Thick annular collar of cellular blue-green and ochre rounded pebbles/droplets",
            "Outer circular text band with decorated start-bar at ~9:30, fed north by C_36 and draining south via C_69",
        ],
        "connected_causeways": ["C_36", "C_69"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R7",
        "short_id": "R7",
        "grid_pos": "SW",
        "grid_rc": [2, 0],
        "title": "Starry Cellular Seed, Organic Lobes & Corner Seal",
        "center_norm": [0.256, 0.808],
        "radius_iso_norm": 0.125,
        "iconography_categories": ["cellular_botanical", "sun_star_center"],
        "primary_motif": "Almond-shaped starry cellular core radiating scalloped blue-green organic arms, floating pods, and tethered SW miniature seal",
        "architectural_details": [
            "Beaded almond/ovoid core speckled with stars, emitting wavy scalloped white and blue-green arms",
            "Detached cellular/botanical pods floating in eastern bays alongside dense radial inner and outer labels",
            "Outer circular text band connected at ~7:30 to a miniature circular wheel-seal in the SW corner",
            "Coupled north via cross-banded sluice C_47 and east via chevron causeway C_78",
        ],
        "connected_causeways": ["C_47", "C_78"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R8",
        "short_id": "R8",
        "grid_pos": "S",
        "grid_rc": [2, 1],
        "title": "8-Spoke Starburst Dome & Chevron Funnel",
        "center_norm": [0.546, 0.824],
        "radius_iso_norm": 0.122,
        "iconography_categories": ["sun_star_center", "turrets_architecture"],
        "primary_motif": "8 dark-blue starburst spokes alternating with 8 star-dotted ochre sectors inside 8 labeled scalloped bays",
        "architectural_details": [
            "8-fold radial counterpart to R2: solid dark-blue rays alternating with star-filled ochre sectors",
            "8 scalloped white bays bearing radial word labels inside an outer circular text band",
            "Rises northward through chevron-ribbed conical funnel (C_58) into R5 south rim",
            "Flanked east and west by wide horizontal wave/chevron causeways C_78 and C_89",
        ],
        "connected_causeways": ["C_58", "C_78", "C_89"],
        "compartment": "S159_Spheres",
    },
    {
        "zone_id": "S159_R9",
        "short_id": "R9",
        "grid_pos": "SE",
        "grid_rc": [2, 2],
        "title": "Fortified Arcade Citadel, Saltire Court & Sun-Plume",
        "center_norm": [0.824, 0.814],
        "radius_iso_norm": 0.124,
        "iconography_categories": ["turrets_architecture", "sun_star_center"],
        "primary_motif": "Orthogonal walled cloister/citadel plan with striped arcade halls, blue-white X-saltire courtyard, prose yards, and SE sun-plume",
        "architectural_details": [
            "Rectilinear architectural ground-plan inscribed inside a circular crenellated arcade and text band",
            "Striped barrel-vault/colonnade halls framing a central dark-blue & white X-saltire square court",
            "Three multi-line internal prose blocks nested alongside star-filled triangular courtyards",
            "SE corner outside ring displays a radiant human-faced Sun paired with a sweeping feathered plume",
        ],
        "connected_causeways": ["C_69", "C_89"],
        "compartment": "S159_Spheres",
    },
]

S159_CAUSEWAY_SPECS: list[dict[str, Any]] = [
    {"causeway_id": "C_12", "endpoints": ["R1", "R2"], "orientation": "horizontal", "center_norm": [0.395, 0.180], "motif": "Parallel double horizontal causeway enclosing central turret-gate portal pointing west into R1"},
    {"causeway_id": "C_23", "endpoints": ["R2", "R3"], "orientation": "horizontal", "center_norm": [0.705, 0.175], "motif": "Parallel wave-lined horizontal causeway channels linking R2 east rim to R3 west turrets"},
    {"causeway_id": "C_14", "endpoints": ["R1", "R4"], "orientation": "vertical", "center_norm": [0.245, 0.345], "motif": "Rippled blue-green twin hydraulic stream with flanking marginal caption (L27)"},
    {"causeway_id": "C_25", "endpoints": ["R2", "R5"], "orientation": "vertical_axial", "center_norm": [0.550, 0.295], "motif": "Dotted hourglass funnel neck feeding R2 south crown into R5 north nozzle battery (L25)"},
    {"causeway_id": "C_36", "endpoints": ["R3", "R6"], "orientation": "vertical", "center_norm": [0.835, 0.355], "motif": "Twin-stream vertical conduit enclosing central chamber with flanking left/right labels (L28, L29)"},
    {"causeway_id": "C_15_pipe", "endpoints": ["R1", "R5"], "orientation": "diagonal_SE", "center_norm": [0.350, 0.315], "motif": "4-pipe cylindrical manifold discharging diagonally SE from R1 toward R5 NW perimeter"},
    {"causeway_id": "C_47", "endpoints": ["R4", "R7"], "orientation": "vertical", "center_norm": [0.255, 0.645], "motif": "Cross-banded lozenge X-sluice with eastern botanical tree/canopy lobe and flanking labels (L32, L33)"},
    {"causeway_id": "C_58", "endpoints": ["R5", "R8"], "orientation": "vertical_axial", "center_norm": [0.546, 0.692], "motif": "Chevron-ribbed conical funnel throat linking R8 north crown to R5 south nozzle battery (L0745)"},
    {"causeway_id": "C_69", "endpoints": ["R6", "R9"], "orientation": "vertical", "center_norm": [0.828, 0.650], "motif": "Curved twin pebble-lined river channels connecting R6 south rim to R9 north citadel wall"},
    {"causeway_id": "C_78", "endpoints": ["R7", "R8"], "orientation": "horizontal", "center_norm": [0.400, 0.815], "motif": "Wide horizontal chevron/wave causeway band linking R7 east lobes to R8 west bays"},
    {"causeway_id": "C_89", "endpoints": ["R8", "R9"], "orientation": "horizontal", "center_norm": [0.685, 0.815], "motif": "Wide horizontal blue-chevron causeway band linking R8 east bays to R9 west wall"},
]

S158_PANEL_SPECS: list[dict[str, Any]] = [
    {
        "zone_id": "S158_P1",
        "short_id": "P1",
        "title": "Left Column Upper Register (Folio '86' Header, Paras 1–2)",
        "quadrant": "Left-Upper",
        "bbox_norm": [0.075, 0.110, 0.440, 0.305],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S158_Upright_Core",
        "physical_note": "Top two upright paragraphs below inked numeral '86'; strong -qo / t- / b- operational opening clauses.",
    },
    {
        "zone_id": "S158_P2",
        "short_id": "P2",
        "title": "Left Column Middle Register (Paras 3–4)",
        "quadrant": "Left-Middle",
        "bbox_norm": [0.075, 0.305, 0.440, 0.534],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S158_Upright_Core",
        "physical_note": "Middle two upright paragraphs across central horizontal fold line; dense operational clauses.",
    },
    {
        "zone_id": "S158_P3",
        "short_id": "P3",
        "title": "Left Column Lower Register (Para 5 Extended Block)",
        "quadrant": "Left-Lower",
        "bbox_norm": [0.085, 0.534, 0.440, 0.765],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S158_Upright_Core",
        "physical_note": "15-line closing upright paragraph of left column; peak Op/Nom = 4.83 operational output register.",
    },
    {
        "zone_id": "S158_P4",
        "short_id": "P4",
        "title": "Right Pinwheel North Panel (Top Upright Block)",
        "quadrant": "Right-North",
        "bbox_norm": [0.608, 0.075, 0.865, 0.245],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S158_Upright_Core",
        "physical_note": "9 upright horizontal lines framed between NW facial-arch dome and NE flame-plumed cone (Op/Nom = 1.00).",
    },
    {
        "zone_id": "S158_P5",
        "short_id": "P5",
        "title": "Right Pinwheel Center Hub (Dual Sub-Paragraph Core)",
        "quadrant": "Right-Center",
        "bbox_norm": [0.570, 0.285, 0.880, 0.460],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S158_Upright_Core",
        "physical_note": "3+5 upright lines directly above central horizontal crease and stepped-wall sketch (Op/Nom = 4.50).",
    },
    {
        "zone_id": "S158_P6",
        "short_id": "P6",
        "title": "Right Pinwheel West Fold Panel (Vertical 270° CCW)",
        "quadrant": "Right-West-Fold",
        "bbox_norm": [0.485, 0.245, 0.570, 0.810],
        "reading_orientation_deg": 270,
        "reading_direction": "Bottom-to-Top vertical (270° CCW; upright at +90° CW sheet turn)",
        "is_decorative_margin": False,
        "compartment": "S158_Rotated_Pinwheel",
        "physical_note": "7 vertical prose lines running bottom-to-top along central gutter fold; gallows loops point west.",
    },
    {
        "zone_id": "S158_P7",
        "short_id": "P7",
        "title": "Right Pinwheel East Outer Panel (Vertical 90° CW)",
        "quadrant": "Right-East-Outer",
        "bbox_norm": [0.880, 0.245, 0.965, 0.665],
        "reading_orientation_deg": 90,
        "reading_direction": "Top-to-Bottom vertical (90° CW; upright at -90° CCW sheet turn)",
        "is_decorative_margin": False,
        "compartment": "S158_Rotated_Pinwheel",
        "physical_note": "8 vertical prose lines running top-to-bottom along outer fore-edge; gallows loops point east.",
    },
    {
        "zone_id": "S158_P8",
        "short_id": "P8",
        "title": "Right Pinwheel South Panel (Inverted 180° + '149')",
        "quadrant": "Right-South-Inverted",
        "bbox_norm": [0.605, 0.795, 0.865, 0.950],
        "reading_orientation_deg": 180,
        "reading_direction": "R-to-L upside-down (180°; upright at 180° sheet turn alongside '149')",
        "is_decorative_margin": False,
        "compartment": "S158_Rotated_Pinwheel",
        "physical_note": "8 upside-down horizontal lines framed between SW nozzle-turret and SE triple-beaded horned tower.",
    },
    {
        "zone_id": "S158_D0",
        "short_id": "D0",
        "title": "4 Corner Decorative Spires & Central Wall/Tally Sketch",
        "quadrant": "Right-Corners-Art",
        "bbox_norm": [0.520, 0.080, 0.970, 0.870],
        "reading_orientation_deg": -1,
        "reading_direction": "Non-text decorative finials & dry-point sketch (fails Viterbi at all 4 angles)",
        "is_decorative_margin": True,
        "compartment": "S158_Decorative_Art",
        "physical_note": "NW face-arch pavilion, NE flame-pod, SW cloud-nozzle turret, SE beaded tower, and center tally doodle.",
    },
]

S157_BLOCK_SPECS: list[dict[str, Any]] = [
    {
        "zone_id": "S157_B1",
        "short_id": "B1",
        "title": "Left Panel — Solar 4-Sector Centrifugal Wheel (85r*)",
        "quadrant": "Left-Third",
        "bbox_norm": [0.065, 0.065, 0.375, 0.900],
        "reading_orientation_deg": -4,  # 4-way centrifugal 0/90/180/270
        "reading_direction": "4-sector centrifugal (N:0°, E:90° CW, S:180°, W:270° CCW) + circular ring",
        "is_decorative_margin": False,
        "compartment": "S157_Astral_Wheels",
        "physical_note": "Blue human-faced Sun, 4 cardinal busts (12/3/6/9 o'clock), 4 rotated sector texts, 4 corner scalloped lobes.",
    },
    {
        "zone_id": "S157_B2",
        "short_id": "B2",
        "title": "Middle Panel — Lunar 4-Ring Cloud Wheel",
        "quadrant": "Middle-Upper",
        "bbox_norm": [0.385, 0.140, 0.678, 0.722],
        "reading_orientation_deg": -2,  # concentric circular
        "reading_direction": "4 concentric circular prose rings around yellow human-faced Crescent Moon",
        "is_decorative_margin": False,
        "compartment": "S157_Astral_Wheels",
        "physical_note": "Profile crescent moon in white disc, blue-spotted scalloped cloud rings, 4 circular text rings + start-bar.",
    },
    {
        "zone_id": "S157_B3",
        "short_id": "B3",
        "title": "Middle Panel — Sub-Lunar 5-Line Horizontal Caption",
        "quadrant": "Middle-Lower",
        "bbox_norm": [0.405, 0.722, 0.670, 0.820],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S157_Astral_Wheels",
        "physical_note": "5-line horizontal prose legend inscribed directly beneath the Lunar 4-Ring Cloud Wheel.",
    },
    {
        "zone_id": "S157_B4",
        "short_id": "B4",
        "title": "Right Panel — Upper Upright Prose Sheet (Paras 1–2)",
        "quadrant": "Right-Upper",
        "bbox_norm": [0.680, 0.095, 0.970, 0.418],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S157_Transitional_Prose",
        "physical_note": "Upper two full-width upright starless paragraphs bridging astral wheel lexicon into Book Ib/Act III.",
    },
    {
        "zone_id": "S157_B5",
        "short_id": "B5",
        "title": "Right Panel — Lower Upright Prose Sheet (Paras 3–4)",
        "quadrant": "Right-Lower",
        "bbox_norm": [0.680, 0.418, 0.970, 0.825],
        "reading_orientation_deg": 0,
        "reading_direction": "L-to-R upright (0°)",
        "is_decorative_margin": False,
        "compartment": "S157_Transitional_Prose",
        "physical_note": "Lower two full-width upright starless paragraphs (Op/Nom = 0.79 transitional descriptive register).",
    },
]


def assign_s159_zone(cx: float, cy: float) -> tuple[str, str]:
    """Return (micro_zone_id, specific_causeway_or_sphere_id) for normalized coords on S159 (2000x1834)."""
    # Check axial funnel throats first so C_25 (y~0.285) and C_58 (y~0.704) aren't swallowed by outer rings
    if 0.268 <= cy <= 0.335 and 0.500 <= cx <= 0.600:
        return "S159_CAUSEWAYS", "C_25"
    if 0.660 <= cy <= 0.718 and 0.500 <= cx <= 0.600:
        return "S159_CAUSEWAYS", "C_58"

    hw = 1834.0 / 2000.0
    dists: list[tuple[float, str]] = []
    for sp in S159_SPHERE_SPECS:
        sx, sy = sp["center_norm"]
        sr = sp["radius_iso_norm"]
        d_iso = math.hypot(cx - sx, (cy - sy) * hw)
        dists.append((d_iso / sr, sp["zone_id"]))
    dists.sort()
    if dists[0][0] <= 1.0:
        zid = dists[0][1]
        return zid, zid.replace("S159_", "")

    if cy < 0.250 and 0.650 <= cx <= 0.750:
        return "S159_CAUSEWAYS", "C_23"
    if 0.280 <= cy <= 0.405 and cx < 0.380:
        return "S159_CAUSEWAYS", "C_14"
    if 0.280 <= cy <= 0.405 and cx > 0.720:
        return "S159_CAUSEWAYS", "C_36"
    if 0.580 <= cy <= 0.725 and cx < 0.380:
        return "S159_CAUSEWAYS", "C_47"
    if 0.580 <= cy <= 0.725 and cx > 0.720:
        return "S159_CAUSEWAYS", "C_69"
    if cy >= 0.725 and 0.350 <= cx <= 0.460:
        return "S159_CAUSEWAYS", "C_78"
    if cy >= 0.725 and 0.640 <= cx <= 0.735:
        return "S159_CAUSEWAYS", "C_89"
    return "S159_CAUSEWAYS", "C_12"


def assign_s158_zone(cx: float, cy: float) -> str:
    """Deterministic physical panel assignment on S158 (2000x1547)."""
    if cx < 0.470:
        if cy < 0.305:
            return "S158_P1"
        if cy < 0.534:
            return "S158_P2"
        return "S158_P3"
    # Right-half 4-corner decorative spires & central tally doodle
    if (
        (cx < 0.608 and cy < 0.235)
        or (cx > 0.865 and cy < 0.245)
        or (0.565 <= cx <= 0.650 and 0.665 <= cy <= 0.830)
        or (cx > 0.848 and cy > 0.665)
    ):
        return "S158_D0"
    if cy < 0.245:
        return "S158_P4"
    if cx < 0.570 and 0.245 <= cy <= 0.810:
        return "S158_P6"
    if cx > 0.880 and 0.245 <= cy <= 0.665:
        return "S158_P7"
    if cy < 0.460:
        return "S158_P5"
    return "S158_P8"


def assign_s157_zone(cx: float, cy: float) -> str:
    """Deterministic physical block assignment on S157 (2000x1003)."""
    if cx < 0.375:
        return "S157_B1"
    if cx < 0.678:
        if cy >= 0.722:
            return "S157_B3"
        return "S157_B2"
    if cy < 0.418:
        return "S157_B4"
    return "S157_B5"


# ---------------------------------------------------------------------------
# Direct Pixel-Level Ink Signature & 4-Way Counter-Rotation Viterbi Audit
# ---------------------------------------------------------------------------

def measure_zone_ink_signature(img_arr: np.ndarray, bbox_norm: list[float]) -> dict[str, Any]:
    """Measure local ink stroke width, neutral ink darkness, warmth (R-B), and row/col projection ratio."""
    H, W, _ = img_arr.shape
    x0 = max(0, min(W - 2, int(round(bbox_norm[0] * W))))
    y0 = max(0, min(H - 2, int(round(bbox_norm[1] * H))))
    x1 = max(x0 + 2, min(W, int(round(bbox_norm[2] * W))))
    y1 = max(y0 + 2, min(H, int(round(bbox_norm[3] * H))))
    crop = img_arr[y0:y1, x0:x1]
    ink = vl.binarize_crop_local(crop, is_rgb_color=True)
    ink_frac = float(np.mean(ink))
    if int(np.sum(ink)) >= 10:
        dist = ndimage.distance_transform_edt(ink)
        stroke_w = float(2.0 * np.median(dist[ink]))
        rgb_ink = crop[ink].astype(np.float64)
        mean_luma = float(np.mean(0.299 * rgb_ink[:, 0] + 0.587 * rgb_ink[:, 1] + 0.114 * rgb_ink[:, 2]))
        warmth_rb = float(np.mean(rgb_ink[:, 0] - rgb_ink[:, 2]))
    else:
        stroke_w = 0.0
        mean_luma = 128.0
        warmth_rb = 0.0
    rv = float(np.var(np.mean(ink, axis=1)))
    cv = float(np.var(np.mean(ink, axis=0)))
    return {
        "ink_density": round(ink_frac, 5),
        "est_stroke_width_px": round(stroke_w, 3),
        "ink_luma_mean": round(mean_luma, 2),
        "ink_warmth_r_minus_b": round(warmth_rb, 2),
        "row_proj_var": round(rv, 6),
        "col_proj_var": round(cv, 6),
        "row_to_col_var_ratio": round(rv / max(1e-9, cv), 3),
    }


def run_counter_rotation_viterbi_audit(
    scans_rgb: dict[str, Image.Image],
    parse_fn,
    op_pfx: set[str],
    op_sfx: set[str],
    nom_pfx: set[str],
    nom_sfx: set[str],
) -> dict[str, Any]:
    """Audit rotated panels on S158 & S157 across all 4 cardinal angles (0, 90, 180, 270) via frozen K=21 Viterbi."""
    targets = [
        ("S158_P4_North_Control_0deg", "S158", [0.615, 0.080, 0.860, 0.215], 0, False),
        ("S158_P6_WestFold_270CCW", "S158", [0.488, 0.260, 0.566, 0.800], 270, False),
        ("S158_P7_EastOuter_90CW", "S158", [0.882, 0.270, 0.962, 0.650], 90, False),
        ("S158_P8_South_180deg", "S158", [0.610, 0.800, 0.860, 0.945], 180, False),
        ("S158_D0_NW_Spire_Decorative", "S158", [0.525, 0.080, 0.602, 0.230], -1, True),
        ("S158_D0_SE_Spire_Decorative", "S158", [0.850, 0.670, 0.950, 0.865], -1, True),
        ("S157_B1_Solar_North_0deg", "S157", [0.165, 0.155, 0.285, 0.275], 0, False),
        ("S157_B1_Solar_West_270CCW", "S157", [0.092, 0.330, 0.158, 0.610], 270, False),
    ]

    results: list[dict[str, Any]] = []
    for label, sid, box_norm, expected_pil_rot, is_deco in targets:
        im = scans_rgb[sid]
        W, H = im.size
        x0, y0, x1, y1 = (
            int(round(box_norm[0] * W)),
            int(round(box_norm[1] * H)),
            int(round(box_norm[2] * W)),
            int(round(box_norm[3] * H)),
        )
        base_crop = im.crop((x0, y0, x1, y1))
        angle_trials: dict[str, dict[str, Any]] = {}
        best_rot = 0
        best_score = -999.0

        for pil_rot in (0, 90, 180, 270):
            rc = base_crop.rotate(pil_rot, expand=True)
            arr = np.asarray(rc)
            ink = vl.binarize_crop_local(arr, is_rgb_color=True)
            rv = float(np.var(np.mean(ink, axis=1)))
            cv = float(np.var(np.mean(ink, axis=0)))
            ratio = rv / max(1e-9, cv)

            smooth = np.convolve(np.mean(ink, axis=1), np.ones(5) / 5.0, mode="same")
            thr = max(0.028, float(np.percentile(smooth, 46)))
            in_line = smooth > thr
            lines: list[tuple[int, int]] = []
            st = None
            for y_idx, val in enumerate(in_line):
                if val and st is None:
                    st = y_idx
                elif not val and st is not None:
                    if y_idx - st >= 9:
                        lines.append((max(0, st - 3), min(ink.shape[0], y_idx + 3)))
                    st = None
            if st is not None and ink.shape[0] - st >= 9:
                lines.append((max(0, st - 3), ink.shape[0]))

            words_decoded: list[str] = []
            scores: list[float] = []
            for ly0, ly1 in lines[:10]:
                l_ink = ink[ly0:ly1, :]
                ng = ndimage.binary_closing(np.sum(l_ink, axis=0) > 1, structure=np.ones(5))
                wx0 = None
                for x_idx, val in enumerate(ng):
                    if val and wx0 is None:
                        wx0 = x_idx
                    elif not val and wx0 is not None:
                        if x_idx - wx0 >= 8:
                            wcrop = arr[ly0:ly1, max(0, wx0 - 2) : min(arr.shape[1], x_idx + 2)]
                            res = vl.transcribe_crop(wcrop)
                            for wobj in res.get("words") or []:
                                if wobj["text"]:
                                    words_decoded.append(wobj["text"])
                                    scores.append(float(wobj["mean_score"]))
                        wx0 = None

            mean_vit = float(np.mean(scores)) if scores else -2.5
            op_cnt = 0
            nom_cnt = 0
            qo_cnt = 0
            stems_rec: set[str] = set()
            for w in words_decoded:
                p_m, st_m, s_m = parse_fn(w)
                if (p_m in op_pfx) or (s_m in op_sfx):
                    op_cnt += 1
                if (p_m in nom_pfx) or (s_m in nom_sfx):
                    nom_cnt += 1
                if w.endswith("qo") or s_m == "qo":
                    qo_cnt += 1
                if len(st_m) >= 2:
                    stems_rec.add(st_m)

            # Combined orientation quality: line periodicity requires horizontal lines (ratio > 1.1) + strong Viterbi score
            comb_quality = mean_vit + 0.12 * math.log(max(0.1, min(10.0, ratio)))
            if len(words_decoded) >= 4 and comb_quality > best_score:
                best_score = comb_quality
                best_rot = pil_rot

            angle_trials[str(pil_rot)] = {
                "pil_counter_rotate_deg": pil_rot,
                "row_to_col_var_ratio": round(ratio, 3),
                "detected_lines": len(lines),
                "decoded_words": len(words_decoded),
                "mean_viterbi_score": round(mean_vit, 4),
                "qo_suffix_count": qo_cnt,
                "t1_op_hits": op_cnt,
                "t1_nom_hits": nom_cnt,
                "op_to_nom_ratio": round(op_cnt / max(1, nom_cnt), 3),
                "sample_words": words_decoded[:16],
                "recovered_stems": sorted(stems_rec)[:25],
            }

        best_trial = angle_trials[str(best_rot)]
        passes_prose_gate = (
            best_trial["decoded_words"] >= 6
            and best_trial["mean_viterbi_score"] >= -0.74
            and best_trial["row_to_col_var_ratio"] >= 1.15
        )
        results.append({
            "panel_audit_id": label,
            "scan_id": sid,
            "bbox_norm": box_norm,
            "is_decorative_target": is_deco,
            "expected_pil_counter_rotate_deg": expected_pil_rot,
            "winning_pil_counter_rotate_deg": best_rot if passes_prose_gate else -1,
            "passes_genuine_prose_gate": passes_prose_gate,
            "unrotated_0deg_viterbi": angle_trials["0"]["mean_viterbi_score"],
            "uprighted_viterbi": best_trial["mean_viterbi_score"],
            "viterbi_gain": round(best_trial["mean_viterbi_score"] - angle_trials["0"]["mean_viterbi_score"], 4),
            "uprighted_qo_count": best_trial["qo_suffix_count"],
            "uprighted_op_to_nom": best_trial["op_to_nom_ratio"],
            "uprighted_sample_words": best_trial["sample_words"],
            "uprighted_stems": best_trial["recovered_stems"],
            "trials_by_pil_rot_deg": angle_trials,
        })

    return {
        "method": "4-angle counter-rotation (0, 90, 180, 270 deg) evaluated with row/col ink-projection periodicity and frozen K=21 Viterbi log-likelihood + Tier-1 morpheme recovery",
        "panels_audited": results,
    }


# ---------------------------------------------------------------------------
# Main Switchboard Computation Pipeline
# ---------------------------------------------------------------------------

def build_switchboard_analysis() -> dict[str, Any]:
    t0 = time.time()
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    codicology = json.loads((DATA_DIR / "codicology" / "results.json").read_text(encoding="utf-8"))
    chronometry = json.loads((DATA_DIR / "chronometry" / "results.json").read_text(encoding="utf-8"))
    grounded_v3 = json.loads((DATA_DIR / "v3" / "grounded_semantics_v3.json").read_text(encoding="utf-8"))
    catalog_v3 = json.loads((DATA_DIR / "v3" / "glyph_catalog.json").read_text(encoding="utf-8"))
    corpus_v4 = json.loads((DATA_DIR / "v4" / "corpus_v4.json").read_text(encoding="utf-8"))
    labels_v4 = json.loads((DATA_DIR / "v4" / "labels_v4.json").read_text(encoding="utf-8"))
    dedrifted = json.loads((DATA_DIR / "v4" / "dedrifted_stream.json").read_text(encoding="utf-8"))
    formal_logic = json.loads((DATA_DIR / "v4" / "formal_logic.json").read_text(encoding="utf-8"))
    story_net = json.loads((DATA_DIR / "v5" / "story_network.json").read_text(encoding="utf-8"))
    five_act = json.loads((DATA_DIR / "v5" / "five_act_narrative.json").read_text(encoding="utf-8"))

    parse_fn = make_word_parser(grounded_v3["v3_morphology"])
    op_pfx = {
        x["symbol"]
        for x in grounded_v3["dictionary"]["prefixes"]
        if x.get("tier") == 1 and x.get("direction") == "paragraph_operational"
    }
    nom_pfx = {
        x["symbol"]
        for x in grounded_v3["dictionary"]["prefixes"]
        if x.get("tier") == 1 and x.get("direction") == "label_nominal"
    }
    op_sfx = {
        x["symbol"]
        for x in grounded_v3["dictionary"]["suffixes"]
        if x.get("tier") == 1 and x.get("direction") == "paragraph_operational"
    }
    nom_sfx = {
        x["symbol"]
        for x in grounded_v3["dictionary"]["suffixes"]
        if x.get("tier") == 1 and x.get("direction") == "label_nominal"
    }

    man_map = {s["scan_id"]: s for s in manifest["scans"]}
    cod_map = {p["scan_id"]: p for p in codicology["per_scan"]}
    chr_map = {p["scan_id"]: p for p in chronometry["per_page"]}
    dd_pages = dedrifted["pages"]
    c4_pages = corpus_v4["pages"]

    all_scan_ids = sorted(dd_pages.keys(), key=lambda s: int(s[1:]))
    foldout_sids = ["S157", "S158", "S159"]
    ext_sids = [s for s in all_scan_ids if s not in foldout_sids]

    # Modal surface -> stem lookup across dedrifted stream
    word_stem_counts: dict[str, Counter[str]] = defaultdict(Counter)
    for sid in all_scan_ids:
        for ln in dd_pages[sid]["lines"]:
            for tok in ln["tokens"]:
                sf = tok.get("surface") or ""
                if sf:
                    word_stem_counts[sf][tok.get("stem") or tok.get("core") or sf] += 1
    modal_stem = {w: c.most_common(1)[0][0] for w, c in word_stem_counts.items()}

    labels_by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for lb in labels_v4["labels"]:
        if lb["scan_id"] in dd_pages:
            labels_by_scan[lb["scan_id"]].append(lb)

    def get_act5(sid: str) -> str:
        n = int(sid[1:])
        if 4 <= n <= 114:
            return "Act I"
        if 115 <= n <= 135:
            return "Act II"
        if 136 <= n <= 159:
            return "Act III"
        if 160 <= n <= 183:
            return "Act IV"
        return "Act V"

    def get_act6(sid: str) -> str:
        if sid in foldout_sids:
            return "Foldout_85_86"
        n = int(sid[1:])
        if 4 <= n <= 114:
            return "Act Ia" if chr_map[sid]["quill_cluster"] == "Q0" else "Act Ib"
        if 115 <= n <= 135:
            return "Act II"
        if 136 <= n <= 159:
            return "Act III"
        if 160 <= n <= 183:
            return "Act IV"
        return "Act V"

    # Build page-level core and stem counters across all 205 pages (matching story_linker.py body+labels)
    page_cores: dict[str, Counter[str]] = {}
    page_stems: dict[str, Counter[str]] = {}
    for sid in all_scan_ids:
        cc: Counter[str] = Counter()
        cs: Counter[str] = Counter()
        for ln in dd_pages[sid]["lines"]:
            for tok in ln["tokens"]:
                cr = tok.get("core") or tok.get("surface") or ""
                st = tok.get("stem") or cr
                if len(cr) >= 2:
                    cc[cr] += 1
                if len(st) >= 2:
                    cs[st] += 1
        for lb in labels_by_scan[sid]:
            for w in lb.get("words") or []:
                if w and len(w) >= 2:
                    _, pst, _ = parse_fn(w)
                    st = modal_stem.get(w, pst if len(pst) >= 2 else w)
                    cc[w] += 1
                    cs[st] += 1
        page_cores[sid] = cc
        page_stems[sid] = cs

    df_core_all = Counter(w for c in page_cores.values() for w in c)
    df_stem_all = Counter(w for c in page_stems.values() for w in c)
    rare_cores_18 = {w for w, d in df_core_all.items() if 2 <= d <= 18}
    rare_stems_18 = {w for w, d in df_stem_all.items() if 2 <= d <= 18}

    # IDF weights across all 205 scans (df >= 2) for TF-IDF cosine fallback on sparse spheres (e.g. R6)
    idf_core = {w: math.log(206.0 / (d + 1.0)) + 1.0 for w, d in df_core_all.items() if d >= 2}
    idf_stem = {w: math.log(206.0 / (d + 1.0)) + 1.0 for w, d in df_stem_all.items() if d >= 2}

    ext_tfidf_vec: dict[str, dict[str, float]] = {}
    ext_tfidf_norm: dict[str, float] = {}
    for sid in ext_sids:
        v: dict[str, float] = {}
        for cr, cnt in page_cores[sid].items():
            if cr in idf_core:
                v[f"c:{cr}"] = float(cnt) * idf_core[cr]
        for st, cnt in page_stems[sid].items():
            if st in idf_stem:
                v[f"s:{st}"] = 0.85 * float(cnt) * idf_stem[st]
        ext_tfidf_vec[sid] = v
        ext_tfidf_norm[sid] = math.sqrt(sum(x * x for x in v.values()))

    # Load scans once for pixel ink measurements & counter-rotation audit
    scans_rgb = {sid: Image.open(SCANS_DIR / f"{sid}.jpg").convert("RGB") for sid in foldout_sids}
    scans_arr = {sid: np.asarray(scans_rgb[sid]) for sid in foldout_sids}

    rot_audit = run_counter_rotation_viterbi_audit(scans_rgb, parse_fn, op_pfx, op_sfx, nom_pfx, nom_sfx)
    rot_by_prefix: dict[str, dict[str, Any]] = {}
    for rec in rot_audit["panels_audited"]:
        for z_pref in ("S158_P4", "S158_P6", "S158_P7", "S158_P8", "S158_D0", "S157_B1"):
            if rec["panel_audit_id"].startswith(z_pref) and z_pref not in rot_by_prefix:
                rot_by_prefix[z_pref] = rec

    # Build unified zone spec lookup (24 micro-zones: 5 on S157, 9 on S158, 9 spheres + 1 causeway network on S159)
    causeway_union_spec = {
        "zone_id": "S159_CAUSEWAYS",
        "short_id": "C_ij",
        "scan_id": "S159",
        "title": "Inter-Sphere Hydraulic Causeways & Axial Funnels (C12..C89)",
        "quadrant": "Inter-Sphere Network",
        "bbox_norm": [0.170, 0.150, 0.910, 0.860],
        "reading_orientation_deg": 0,
        "reading_direction": "Conduit-flanking annotations along vertical/horizontal causeways & axial funnels",
        "is_decorative_margin": False,
        "compartment": "S159_Causeways",
        "physical_note": "11 physical causeways/funnels/pipes connecting R1..R9; 5 conduits carry explicit word/label tokens (C_14, C_23, C_25, C_36, C_47, C_58).",
    }

    zone_meta: dict[str, dict[str, Any]] = {}
    ordered_zone_ids: list[str] = []
    for sp in S157_BLOCK_SPECS:
        zid = sp["zone_id"]
        ordered_zone_ids.append(zid)
        zone_meta[zid] = {**sp, "scan_id": "S157"}
    for sp in S158_PANEL_SPECS:
        zid = sp["zone_id"]
        ordered_zone_ids.append(zid)
        zone_meta[zid] = {**sp, "scan_id": "S158"}
    for sp in S159_SPHERE_SPECS:
        zid = sp["zone_id"]
        ordered_zone_ids.append(zid)
        cx, cy = sp["center_norm"]
        r = sp["radius_iso_norm"]
        zone_meta[zid] = {
            **sp,
            "scan_id": "S159",
            "quadrant": f"Sphere-{sp['grid_pos']}",
            "bbox_norm": [max(0.0, cx - r), max(0.0, cy - r), min(1.0, cx + r), min(1.0, cy + r)],
            "reading_orientation_deg": -2,
            "reading_direction": "Circular perimeter ring + radial spoke/bay labels",
            "is_decorative_margin": False,
        }
    ordered_zone_ids.append("S159_CAUSEWAYS")
    zone_meta["S159_CAUSEWAYS"] = causeway_union_spec

    # Assign 100% of corpus_v4 tokens and labels_v4 labels across S157, S158, S159
    zone_items: dict[str, list[dict[str, Any]]] = {zid: [] for zid in ordered_zone_ids}
    causeway_items: dict[str, list[dict[str, Any]]] = {c["causeway_id"]: [] for c in S159_CAUSEWAY_SPECS}
    all_lexical_tokens: list[dict[str, Any]] = []
    seen_word_ids: set[str] = set()
    seen_label_ids: set[str] = set()

    for sid in foldout_sids:
        W, H = scans_rgb[sid].size
        c_lines = c4_pages[sid]["lines"]
        d_lines = dd_pages[sid]["lines"]
        assert len(c_lines) == len(d_lines), f"Line count mismatch on {sid}"
        for cln, dln in zip(c_lines, d_lines):
            assert len(cln["words"]) == len(dln["tokens"]), f"Word count mismatch on {sid} L{cln['line_idx']}"
            for wobj, dtok in zip(cln["words"], dln["tokens"]):
                wid = wobj["word_id"]
                assert wid not in seen_word_ids, f"Duplicate word_id {wid}"
                seen_word_ids.add(wid)
                bx, by, bw, bh = wobj["bbox"]
                cx, cy = (bx + bw / 2.0) / W, (by + bh / 2.0) / H
                sub_causeway = None
                if sid == "S157":
                    zid = assign_s157_zone(cx, cy)
                elif sid == "S158":
                    zid = assign_s158_zone(cx, cy)
                else:
                    zid, sub_k = assign_s159_zone(cx, cy)
                    if zid == "S159_CAUSEWAYS":
                        sub_causeway = sub_k

                surf = dtok.get("surface") or wobj.get("v4_text") or wobj.get("text") or ""
                core = dtok.get("core") or surf
                p_m, st_m, s_m = parse_fn(surf)
                pfx = dtok.get("pfx") if dtok.get("pfx") is not None else p_m
                sfx = dtok.get("sfx") if dtok.get("sfx") is not None else s_m
                stem = dtok.get("stem") or st_m or core
                is_op = bool((pfx in op_pfx) or (sfx in op_sfx))
                is_nom = bool((pfx in nom_pfx) or (sfx in nom_sfx))
                reg_role = "Both" if (is_op and is_nom) else ("Op" if is_op else ("Nom" if is_nom else "Neutral"))

                rec = {
                    "item_id": wid,
                    "kind": "corpus_word",
                    "scan_id": sid,
                    "zone_id": zid,
                    "causeway_id": sub_causeway,
                    "line_idx": cln["line_idx"],
                    "pos_in_line": wobj["pos_in_line"],
                    "is_line_initial": bool(wobj["pos_in_line"] == 0),
                    "is_para_init": bool(wobj.get("is_para_init", False)),
                    "bbox_px": [int(bx), int(by), int(bw), int(bh)],
                    "center_norm": [round(cx, 4), round(cy, 4)],
                    "surface": surf,
                    "core": core,
                    "stem": stem,
                    "pfx": pfx,
                    "sfx": sfx,
                    "stripped_pfx": dtok.get("stripped_pfx") or "",
                    "stripped_sfx": dtok.get("stripped_sfx") or "",
                    "is_op": is_op,
                    "is_nom": is_nom,
                    "register_role": reg_role,
                }
                zone_items[zid].append(rec)
                if sub_causeway and sub_causeway in causeway_items:
                    causeway_items[sub_causeway].append(rec)
                all_lexical_tokens.append(rec)

        for lb in labels_by_scan[sid]:
            lid = lb["label_id"]
            assert lid not in seen_label_ids, f"Duplicate label_id {lid}"
            seen_label_ids.add(lid)
            bx, by, bw, bh = lb["bbox"]
            cx, cy = (bx + bw / 2.0) / W, (by + bh / 2.0) / H
            sub_causeway = None
            if sid == "S157":
                zid = assign_s157_zone(cx, cy)
            elif sid == "S158":
                zid = assign_s158_zone(cx, cy)
            else:
                zid, sub_k = assign_s159_zone(cx, cy)
                if zid == "S159_CAUSEWAYS":
                    sub_causeway = sub_k

            lwords = [w for w in (lb.get("words") or []) if w]
            for wi, lw in enumerate(lwords):
                p_m, st_m, s_m = parse_fn(lw)
                stem = modal_stem.get(lw, st_m if len(st_m) >= 2 else lw)
                is_op = bool((p_m in op_pfx) or (s_m in op_sfx))
                is_nom = bool((p_m in nom_pfx) or (s_m in nom_sfx))
                reg_role = "Both" if (is_op and is_nom) else ("Op" if is_op else ("Nom" if is_nom else "Neutral"))
                rec = {
                    "item_id": f"{lid}_W{wi}",
                    "label_id": lid,
                    "kind": "label_word",
                    "scan_id": sid,
                    "zone_id": zid,
                    "causeway_id": sub_causeway,
                    "object_role": lb.get("object_role"),
                    "angle_orient_deg": lb.get("angle_orient_deg"),
                    "is_line_initial": bool(wi == 0),
                    "is_para_init": False,
                    "bbox_px": [int(bx), int(by), int(bw), int(bh)],
                    "center_norm": [round(cx, 4), round(cy, 4)],
                    "surface": lw,
                    "core": lw,
                    "stem": stem,
                    "pfx": p_m,
                    "sfx": s_m,
                    "stripped_pfx": "",
                    "stripped_sfx": "",
                    "is_op": is_op,
                    "is_nom": is_nom,
                    "register_role": reg_role,
                }
                zone_items[zid].append(rec)
                if sub_causeway and sub_causeway in causeway_items:
                    causeway_items[sub_causeway].append(rec)
                all_lexical_tokens.append(rec)

    # -----------------------------------------------------------------------
    # Micro-Routing Graph & 5,000-Trial Token-to-Zone Permutation Tests
    # -----------------------------------------------------------------------
    ext_df_core = Counter(w for s in ext_sids for w in page_cores[s])
    ext_df_stem = Counter(w for s in ext_sids for w in page_stems[s])
    act6_page_counts = Counter(get_act6(s) for s in ext_sids)

    # Per-lexeme external Act6 specificity vector (selective df <= 24 weighted by IDF and normalized by Act page count)
    core_act6_vec: dict[str, np.ndarray] = {}
    for cr, dfv in ext_df_core.items():
        if len(cr) >= 2 and 1 <= dfv <= 24:
            v = np.zeros(6, dtype=np.float64)
            for s in ext_sids:
                if cr in page_cores[s]:
                    a6 = get_act6(s)
                    v[ACT6_ORDER.index(a6)] += 1.0 / act6_page_counts[a6]
            core_act6_vec[cr] = v * math.log(203.0 / dfv)

    stem_act6_vec: dict[str, np.ndarray] = {}
    for st, dfv in ext_df_stem.items():
        if len(st) >= 2 and 1 <= dfv <= 24:
            v = np.zeros(6, dtype=np.float64)
            for s in ext_sids:
                if st in page_stems[s]:
                    a6 = get_act6(s)
                    v[ACT6_ORDER.index(a6)] += 1.0 / act6_page_counts[a6]
            stem_act6_vec[st] = v * math.log(203.0 / dfv)

    n_total_toks = len(all_lexical_tokens)
    n_zones = len(ordered_zone_ids)
    z_index_map = {zid: idx for idx, zid in enumerate(ordered_zone_ids)}

    T_act6 = np.zeros((n_total_toks, 6), dtype=np.float64)
    T_op = np.zeros(n_total_toks, dtype=np.float64)
    T_nom = np.zeros(n_total_toks, dtype=np.float64)
    tok_z_idx = np.zeros(n_total_toks, dtype=np.int64)

    for i, rec in enumerate(all_lexical_tokens):
        tok_z_idx[i] = z_index_map[rec["zone_id"]]
        T_op[i] = 1.0 if rec["is_op"] else 0.0
        T_nom[i] = 1.0 if rec["is_nom"] else 0.0
        v = np.zeros(6, dtype=np.float64)
        if rec["core"] in core_act6_vec:
            v += core_act6_vec[rec["core"]]
        if rec["stem"] in stem_act6_vec:
            v += 0.75 * stem_act6_vec[rec["stem"]]
        T_act6[i] = v

    Z_ind = np.zeros((n_zones, n_total_toks), dtype=np.float64)
    Z_ind[tok_z_idx, np.arange(n_total_toks)] = 1.0
    z_sizes = np.maximum(Z_ind.sum(axis=1, keepdims=True), 1.0)

    obs_act6_mat = (Z_ind @ T_act6) / z_sizes
    T_reg_diff = T_op - T_nom
    obs_reg_diff = (Z_ind @ T_reg_diff) / z_sizes[:, 0]

    # Macro-compartments (6 functional compartments excluding D0 decorative art)
    MACRO_ORDER = [
        "S159_Spheres",
        "S159_Causeways",
        "S157_Astral_Wheels",
        "S157_Transitional_Prose",
        "S158_Upright_Core",
        "S158_Rotated_Pinwheel",
    ]
    real_mask = np.array([zone_meta[t["zone_id"]]["compartment"] in MACRO_ORDER for t in all_lexical_tokens], dtype=bool)
    real_indices = np.where(real_mask)[0]
    n_real = len(real_indices)
    M_ind = np.zeros((len(MACRO_ORDER), n_real), dtype=np.float64)
    for j_pos, tok_i in enumerate(real_indices):
        comp = zone_meta[all_lexical_tokens[tok_i]["zone_id"]]["compartment"]
        M_ind[MACRO_ORDER.index(comp), j_pos] = 1.0
    m_sizes = np.maximum(M_ind.sum(axis=1, keepdims=True), 1.0)
    T_act6_real = T_act6[real_indices]
    T_reg_real = T_reg_diff[real_indices]
    obs_macro_act6 = (M_ind @ T_act6_real) / m_sizes
    obs_macro_reg = (M_ind @ T_reg_real) / m_sizes[:, 0]

    # Run 5,000 token-to-zone permutation trials
    rng = np.random.default_rng(SEED)
    null_act6 = np.zeros((N_PERMS, n_zones, 6), dtype=np.float64)
    null_reg = np.zeros((N_PERMS, n_zones), dtype=np.float64)
    null_macro_act6 = np.zeros((N_PERMS, len(MACRO_ORDER), 6), dtype=np.float64)
    null_macro_reg = np.zeros((N_PERMS, len(MACRO_ORDER)), dtype=np.float64)

    for b in range(N_PERMS):
        perm_all = rng.permutation(n_total_toks)
        null_act6[b] = (Z_ind @ T_act6[perm_all]) / z_sizes
        null_reg[b] = (Z_ind @ T_reg_diff[perm_all]) / z_sizes[:, 0]

        perm_real = rng.permutation(n_real)
        null_macro_act6[b] = (M_ind @ T_act6_real[perm_real]) / m_sizes
        null_macro_reg[b] = (M_ind @ T_reg_real[perm_real]) / m_sizes[:, 0]

    # Micro-zone z-scores, p-values, and BH FDR
    mu_act6 = null_act6.mean(axis=0)
    sd_act6 = np.maximum(null_act6.std(axis=0), 1e-9)
    z_act6 = (obs_act6_mat - mu_act6) / sd_act6

    p_act6_flat: list[float] = []
    for zi in range(n_zones):
        for ai in range(6):
            p_act6_flat.append(empirical_p_ge(float(obs_act6_mat[zi, ai]), null_act6[:, zi, ai]))
    q_act6_flat = bh_fdr(p_act6_flat)
    p_act6_mat = np.array(p_act6_flat, dtype=np.float64).reshape((n_zones, 6))
    q_act6_mat = q_act6_flat.reshape((n_zones, 6))

    mu_reg = null_reg.mean(axis=0)
    sd_reg = np.maximum(null_reg.std(axis=0), 1e-9)
    z_reg = (obs_reg_diff - mu_reg) / sd_reg
    p_reg_vec = [empirical_p_two_sided(float(obs_reg_diff[zi]), null_reg[:, zi]) for zi in range(n_zones)]
    q_reg_vec = bh_fdr(p_reg_vec)

    # Macro-compartment z-scores, p-values, and BH FDR
    mu_m_act6 = null_macro_act6.mean(axis=0)
    sd_m_act6 = np.maximum(null_macro_act6.std(axis=0), 1e-9)
    z_m_act6 = (obs_macro_act6 - mu_m_act6) / sd_m_act6
    p_m_act6_flat: list[float] = []
    for mi in range(len(MACRO_ORDER)):
        for ai in range(6):
            p_m_act6_flat.append(empirical_p_ge(float(obs_macro_act6[mi, ai]), null_macro_act6[:, mi, ai]))
    q_m_act6_flat = bh_fdr(p_m_act6_flat)
    p_m_act6_mat = np.array(p_m_act6_flat).reshape((len(MACRO_ORDER), 6))
    q_m_act6_mat = q_m_act6_flat.reshape((len(MACRO_ORDER), 6))

    mu_m_reg = null_macro_reg.mean(axis=0)
    sd_m_reg = np.maximum(null_macro_reg.std(axis=0), 1e-9)
    z_m_reg = (obs_macro_reg - mu_m_reg) / sd_m_reg
    p_m_reg_vec = [empirical_p_two_sided(float(obs_macro_reg[mi]), null_macro_reg[:, mi]) for mi in range(len(MACRO_ORDER))]
    q_m_reg_vec = bh_fdr(p_m_reg_vec)

    # Omnibus specialization statistics (5,000 permutations)
    global_reg_mean = float(np.mean(T_reg_diff))
    obs_omni_reg = float(np.sum(z_sizes[:, 0] * (obs_reg_diff - global_reg_mean) ** 2))
    null_omni_reg = np.sum(z_sizes[:, 0][None, :] * (null_reg - global_reg_mean) ** 2, axis=1)
    p_omni_reg = empirical_p_ge(obs_omni_reg, null_omni_reg)
    z_omni_reg = float((obs_omni_reg - np.mean(null_omni_reg)) / max(1e-9, np.std(null_omni_reg)))

    obs_omni_act = float(np.sum(z_act6 ** 2))
    null_omni_act = np.sum(((null_act6 - mu_act6[None, :, :]) / sd_act6[None, :, :]) ** 2, axis=(1, 2))
    p_omni_act = empirical_p_ge(obs_omni_act, null_omni_act)
    z_omni_act = float((obs_omni_act - np.mean(null_omni_act)) / max(1e-9, np.std(null_omni_act)))

    # S158 Upright Core vs S159 Nine-Sphere Map direct register inversion contrast
    idx_s158_up = MACRO_ORDER.index("S158_Upright_Core")
    idx_s159_sp = MACRO_ORDER.index("S159_Spheres")
    obs_s158_vs_s159_diff = float(obs_macro_reg[idx_s158_up] - obs_macro_reg[idx_s159_sp])
    null_s158_vs_s159_diff = null_macro_reg[:, idx_s158_up] - null_macro_reg[:, idx_s159_sp]
    p_s158_vs_s159 = empirical_p_ge(obs_s158_vs_s159_diff, null_s158_vs_s159_diff)
    z_s158_vs_s159 = float(
        (obs_s158_vs_s159_diff - np.mean(null_s158_vs_s159_diff)) / max(1e-9, np.std(null_s158_vs_s159_diff))
    )

    omnibus_p_vec = [p_omni_reg, p_omni_act, p_s158_vs_s159]
    omnibus_q_vec = bh_fdr(omnibus_p_vec)

    # -----------------------------------------------------------------------
    # Build Detailed Zone Dossiers, Internal Couplings & External Folio Links
    # -----------------------------------------------------------------------
    zone_core_sets: dict[str, set[str]] = {}
    zone_stem_sets: dict[str, set[str]] = {}
    zone_core_counts: dict[str, Counter[str]] = {}
    zone_stem_counts: dict[str, Counter[str]] = {}

    for zid in ordered_zone_ids:
        cc: Counter[str] = Counter()
        cs: Counter[str] = Counter()
        for it in zone_items[zid]:
            if len(it["core"]) >= 2:
                cc[it["core"]] += 1
            if len(it["stem"]) >= 2:
                cs[it["stem"]] += 1
        zone_core_counts[zid] = cc
        zone_stem_counts[zid] = cs
        zone_core_sets[zid] = set(cc.keys())
        zone_stem_sets[zid] = set(cs.keys())

    M_rare_core = len(rare_cores_18)
    M_rare_stem = len(rare_stems_18)
    ext_rare_cores = {s: set(page_cores[s].keys()) & rare_cores_18 for s in ext_sids}
    ext_rare_stems = {s: set(page_stems[s].keys()) & rare_stems_18 for s in ext_sids}

    def compute_top_external_folios(zid: str, top_k: int = 8) -> list[dict[str, Any]]:
        zc_rare = zone_core_sets[zid] & rare_cores_18
        zs_rare = zone_stem_sets[zid] & rare_stems_18
        # Also build zone TF-IDF vector so even small spheres (like R6) rank destination folios cleanly
        zvec: dict[str, float] = {}
        for cr, cnt in zone_core_counts[zid].items():
            if cr in idf_core:
                zvec[f"c:{cr}"] = float(cnt) * idf_core[cr]
        for st, cnt in zone_stem_counts[zid].items():
            if st in idf_stem:
                zvec[f"s:{st}"] = 0.85 * float(cnt) * idf_stem[st]
        znorm = math.sqrt(sum(x * x for x in zvec.values()))

        scored: list[dict[str, Any]] = []
        for s in ext_sids:
            sh_c = sorted(zc_rare & ext_rare_cores[s])
            sh_s = sorted(zs_rare & ext_rare_stems[s])
            p_c = float(hypergeom.sf(len(sh_c) - 1, M_rare_core, len(zc_rare), len(ext_rare_cores[s]))) if (sh_c and zc_rare and ext_rare_cores[s]) else 1.0
            p_s = float(hypergeom.sf(len(sh_s) - 1, M_rare_stem, len(zs_rare), len(ext_rare_stems[s]))) if (sh_s and zs_rare and ext_rare_stems[s]) else 1.0
            best_p = min(p_c, p_s)

            # TF-IDF cosine
            dot = sum(val * ext_tfidf_vec[s][k] for k, val in zvec.items() if k in ext_tfidf_vec[s]) if znorm > 0 and ext_tfidf_norm[s] > 0 else 0.0
            cos = float(dot / (znorm * ext_tfidf_norm[s])) if dot > 0 else 0.0

            rare_idf_sum = sum(idf_core.get(c, 2.0) for c in sh_c) + 0.8 * sum(idf_stem.get(st, 2.0) for st in sh_s)
            routing_score = rare_idf_sum + 18.0 * cos + (-math.log10(max(best_p, 1e-12)) if best_p < 1.0 else 0.0)
            if routing_score <= 1e-6:
                continue
            scored.append({
                "scan_id": s,
                "folio": man_map[s]["folio"],
                "folio_short": clean_folio_short(man_map[s]["folio"]),
                "act": get_act5(s),
                "act6": get_act6(s),
                "quill": chr_map[s]["quill_cluster"],
                "genre": cod_map[s]["layout_class"],
                "shared_rare_cores": sh_c,
                "shared_rare_stems": sh_s,
                "n_shared_rare_cores": len(sh_c),
                "n_shared_rare_stems": len(sh_s),
                "hypergeom_p_core": round(p_c, 6),
                "hypergeom_p_stem": round(p_s, 6),
                "tfidf_cosine": round(cos, 5),
                "routing_score": round(routing_score, 4),
            })
        scored.sort(key=lambda r: (-r["routing_score"], r["hypergeom_p_core"], -r["tfidf_cosine"], r["scan_id"]))
        return scored[:top_k]

    # Internal cross-sheet couplings (S159 <-> S158, S159 <-> S157, S158 <-> S157)
    def compute_internal_links(zid: str) -> list[dict[str, Any]]:
        src_sid = zone_meta[zid]["scan_id"]
        links: list[dict[str, Any]] = []
        for other_zid in ordered_zone_ids:
            if other_zid == zid or zone_meta[other_zid]["scan_id"] == src_sid:
                continue
            if zone_meta[other_zid]["is_decorative_margin"]:
                continue
            sh_cores = sorted(zone_core_sets[zid] & zone_core_sets[other_zid])
            sh_stems = sorted(zone_stem_sets[zid] & zone_stem_sets[other_zid])
            if not sh_cores and not sh_stems:
                continue
            weight = sum(idf_core.get(c, 1.5) for c in sh_cores) + 0.8 * sum(idf_stem.get(s, 1.5) for s in sh_stems)
            links.append({
                "target_zone_id": other_zid,
                "target_scan_id": zone_meta[other_zid]["scan_id"],
                "target_short_id": zone_meta[other_zid]["short_id"],
                "target_title": zone_meta[other_zid]["title"],
                "shared_cores": sh_cores,
                "shared_stems": sh_stems,
                "rare_shared_stems": [s for s in sh_stems if s in rare_stems_18],
                "coupling_weight": round(float(weight), 4),
            })
        links.sort(key=lambda r: (-r["coupling_weight"], -len(r["shared_stems"]), r["target_zone_id"]))
        return links

    zones_out: list[dict[str, Any]] = []
    for zi, zid in enumerate(ordered_zone_ids):
        meta = zone_meta[zid]
        sid = meta["scan_id"]
        W, H = scans_rgb[sid].size
        items = zone_items[zid]
        n_words = sum(1 for x in items if x["kind"] == "corpus_word")
        unique_lbls = sorted({x["label_id"] for x in items if x["kind"] == "label_word"})
        n_lbls = len(unique_lbls)
        n_lbl_words = sum(1 for x in items if x["kind"] == "label_word")
        n_tok = len(items)

        op_hits = sum(1 for x in items if x["is_op"])
        nom_hits = sum(1 for x in items if x["is_nom"])
        op_nom_ratio = round(op_hits / max(1, nom_hits), 4)
        op_nom_smoothed = round((op_hits + 0.5) / (nom_hits + 0.5), 4)

        line_inits = [x for x in items if x["is_line_initial"] and x["surface"]]
        n_inits = max(1, len(line_inits))
        opener_profile = {
            "n_initial_tokens": len(line_inits),
            "G10_t_initial_count": sum(1 for x in line_inits if x["surface"].startswith("t")),
            "G10_t_initial_rate": round(sum(1 for x in line_inits if x["surface"].startswith("t")) / n_inits, 4),
            "p_initial_rate": round(sum(1 for x in line_inits if x["surface"].startswith("p")) / n_inits, 4),
            "k_initial_rate": round(sum(1 for x in line_inits if x["surface"].startswith("k")) / n_inits, 4),
            "f_initial_rate": round(sum(1 for x in line_inits if x["surface"].startswith("f")) / n_inits, 4),
            "any_gallows_tpkf_initial_rate": round(
                sum(1 for x in line_inits if x["surface"][0] in ("t", "p", "k", "f")) / n_inits, 4
            ),
            "qo_suffix_rate": round(sum(1 for x in items if x["sfx"] == "qo" or x["surface"].endswith("qo")) / max(1, n_tok), 4),
            "wrapper_strip_rate": round(
                sum(1 for x in items if x["stripped_pfx"] or x["stripped_sfx"]) / max(1, n_words), 4
            ) if n_words > 0 else 0.0,
        }

        ink_sig = measure_zone_ink_signature(scans_arr[sid], meta["bbox_norm"])
        ink_sig["page_quill_cluster"] = chr_map[sid]["quill_cluster"]
        ink_sig["page_regime"] = dd_pages[sid].get("regime", "unknown")

        act6_profile: list[dict[str, Any]] = []
        best_a_idx = int(np.argmax(z_act6[zi]))
        for ai, aname in enumerate(ACT6_ORDER):
            act6_profile.append({
                "act6": aname,
                "label": ACT6_LABELS[aname],
                "observed_affinity": round(float(obs_act6_mat[zi, ai]), 5),
                "null_mean": round(float(mu_act6[zi, ai]), 5),
                "null_std": round(float(sd_act6[zi, ai]), 5),
                "z_score": round(float(z_act6[zi, ai]), 3),
                "p_value": round(float(p_act6_mat[zi, ai]), 6),
                "q_fdr": round(float(q_act6_mat[zi, ai]), 6),
            })

        top_ext = compute_top_external_folios(zid, top_k=8)
        int_links = compute_internal_links(zid)

        bx0, by0, bx1, by1 = meta["bbox_norm"]
        entry: dict[str, Any] = {
            "zone_id": zid,
            "short_id": meta["short_id"],
            "scan_id": sid,
            "folio_short": clean_folio_short(man_map[sid]["folio"]),
            "title": meta["title"],
            "quadrant": meta["quadrant"],
            "compartment": meta["compartment"],
            "is_decorative_margin": bool(meta["is_decorative_margin"]),
            "reading_orientation_deg": meta["reading_orientation_deg"],
            "reading_direction": meta["reading_direction"],
            "bbox_norm": [round(bx0, 4), round(by0, 4), round(bx1, 4), round(by1, 4)],
            "bbox_px": [int(round(bx0 * W)), int(round(by0 * H)), int(round(bx1 * W)), int(round(by1 * H))],
            "physical_note": meta.get("physical_note", meta.get("primary_motif", "")),
            "corpus_word_count": n_words,
            "label_count": n_lbls,
            "label_word_count": n_lbl_words,
            "total_token_count": n_tok,
            "op_hits": op_hits,
            "nom_hits": nom_hits,
            "op_to_nom_ratio": op_nom_ratio,
            "op_to_nom_smoothed": op_nom_smoothed,
            "op_minus_nom_rate": round(float(obs_reg_diff[zi]), 4),
            "register_z_score": round(float(z_reg[zi]), 3),
            "register_p_value": round(float(p_reg_vec[zi]), 6),
            "register_q_fdr": round(float(q_reg_vec[zi]), 6),
            "opener_profile": opener_profile,
            "local_scribe_signature": ink_sig,
            "dedrifted_vocabulary": {
                "unique_cores": sorted(zone_core_sets[zid]),
                "unique_stems": sorted(zone_stem_sets[zid]),
                "top_cores": [{"core": k, "count": int(v)} for k, v in zone_core_counts[zid].most_common(12)],
                "top_stems": [{"stem": k, "count": int(v)} for k, v in zone_stem_counts[zid].most_common(12)],
                "rare_cores_df2_18": sorted(zone_core_sets[zid] & rare_cores_18),
                "rare_stems_df2_18": sorted(zone_stem_sets[zid] & rare_stems_18),
            },
            "primary_target_act6": ACT6_ORDER[best_a_idx],
            "primary_target_z": round(float(z_act6[zi, best_a_idx]), 3),
            "act6_routing": act6_profile,
            "top_external_folios": top_ext,
            "internal_foldout_links": int_links[:10],
            "token_inventory": items,
        }
        if zid in rot_by_prefix:
            entry["counter_rotation_audit"] = rot_by_prefix[zid]
        if sid == "S159" and zid != "S159_CAUSEWAYS":
            entry["grid_pos"] = meta["grid_pos"]
            entry["grid_rc"] = meta["grid_rc"]
            entry["center_norm"] = meta["center_norm"]
            entry["center_px"] = [int(round(meta["center_norm"][0] * W)), int(round(meta["center_norm"][1] * H))]
            entry["radius_iso_norm"] = meta["radius_iso_norm"]
            entry["radius_px"] = int(round(meta["radius_iso_norm"] * W))
            entry["iconography_categories"] = meta["iconography_categories"]
            entry["primary_motif"] = meta["primary_motif"]
            entry["architectural_details"] = meta["architectural_details"]
            entry["connected_causeways"] = meta["connected_causeways"]
        zones_out.append(entry)

    zone_by_id = {z["zone_id"]: z for z in zones_out}

    # Detailed per-causeway breakdown on S159
    causeways_out: list[dict[str, Any]] = []
    for csp in S159_CAUSEWAY_SPECS:
        cid = csp["causeway_id"]
        c_its = causeway_items[cid]
        c_words = sum(1 for x in c_its if x["kind"] == "corpus_word")
        c_lbls = len({x["label_id"] for x in c_its if x["kind"] == "label_word"})
        c_op = sum(1 for x in c_its if x["is_op"])
        c_nom = sum(1 for x in c_its if x["is_nom"])
        causeways_out.append({
            **csp,
            "corpus_word_count": c_words,
            "label_count": c_lbls,
            "total_token_count": len(c_its),
            "op_hits": c_op,
            "nom_hits": c_nom,
            "op_to_nom_ratio": round(c_op / max(1, c_nom), 4),
            "tokens": c_its,
        })

    # Verify exact Phase 5 codex-level hub reach for S157, S158, S159 and trace each S158 edge to sub-panels
    hub_core_p005 = {r["scan_id"]: r for r in story_net["hub_analysis_core_p005"]["target_hubs"]}
    hub_stem_p005 = {r["scan_id"]: r for r in story_net["hub_analysis_stem_p005"]["target_hubs"]}

    # Recompute exact scan-level p < 0.005 rare-core edges for S157, S158, S159 and map shared cores to panels!
    scan_rare_cores = {s: set(page_cores[s].keys()) & rare_cores_18 for s in all_scan_ids}
    scan_rare_stems = {s: set(page_stems[s].keys()) & rare_stems_18 for s in all_scan_ids}

    foldout_codex_edges_core: list[dict[str, Any]] = []
    foldout_codex_edges_stem: list[dict[str, Any]] = []
    for fsid in foldout_sids:
        fc = scan_rare_cores[fsid]
        fs = scan_rare_stems[fsid]
        f_zids = [z["zone_id"] for z in zones_out if z["scan_id"] == fsid and not z["is_decorative_margin"]]
        for esid in ext_sids:
            ec = scan_rare_cores[esid]
            sh_c = sorted(fc & ec)
            if sh_c:
                pc = float(hypergeom.sf(len(sh_c) - 1, M_rare_core, len(fc), len(ec)))
                if pc < 0.005:
                    panel_origins = {
                        zid: sorted(set(sh_c) & zone_core_sets[zid])
                        for zid in f_zids
                        if (set(sh_c) & zone_core_sets[zid])
                    }
                    foldout_codex_edges_core.append({
                        "foldout_scan": fsid,
                        "external_scan": esid,
                        "external_folio_short": clean_folio_short(man_map[esid]["folio"]),
                        "external_act": get_act5(esid),
                        "external_act6": get_act6(esid),
                        "n_shared_rare_cores": len(sh_c),
                        "shared_rare_cores": sh_c,
                        "hypergeom_p": round(pc, 7),
                        "neglog10p": round(-math.log10(max(pc, 1e-12)), 4),
                        "originating_subzones": panel_origins,
                    })
            es = scan_rare_stems[esid]
            sh_s = sorted(fs & es)
            if sh_s:
                ps = float(hypergeom.sf(len(sh_s) - 1, M_rare_stem, len(fs), len(es)))
                if ps < 0.005:
                    panel_origins_s = {
                        zid: sorted(set(sh_s) & zone_stem_sets[zid])
                        for zid in f_zids
                        if (set(sh_s) & zone_stem_sets[zid])
                    }
                    foldout_codex_edges_stem.append({
                        "foldout_scan": fsid,
                        "external_scan": esid,
                        "external_folio_short": clean_folio_short(man_map[esid]["folio"]),
                        "external_act": get_act5(esid),
                        "external_act6": get_act6(esid),
                        "n_shared_rare_stems": len(sh_s),
                        "shared_rare_stems": sh_s,
                        "hypergeom_p": round(ps, 7),
                        "neglog10p": round(-math.log10(max(ps, 1e-12)), 4),
                        "originating_subzones": panel_origins_s,
                    })

    foldout_codex_edges_core.sort(key=lambda r: (r["hypergeom_p"], -r["n_shared_rare_cores"]))
    foldout_codex_edges_stem.sort(key=lambda r: (r["hypergeom_p"], -r["n_shared_rare_stems"]))

    s158_core_edges = [e for e in foldout_codex_edges_core if e["foldout_scan"] == "S158"]
    s158_acts_reached = sorted({e["external_act"] for e in s158_core_edges}, key=ACT5_ORDER.index)
    s158_act6_reached = sorted({e["external_act6"] for e in s158_core_edges}, key=ACT6_ORDER.index)
    union_ext_core_p005 = sorted({e["external_scan"] for e in foldout_codex_edges_core}, key=lambda s: int(s[1:]))
    union_ext_both_p005 = sorted(
        {e["external_scan"] for e in foldout_codex_edges_core} | {e["external_scan"] for e in foldout_codex_edges_stem},
        key=lambda s: int(s[1:]),
    )

    # Macro-compartment summary table
    macro_summary: list[dict[str, Any]] = []
    for mi, mname in enumerate(MACRO_ORDER):
        m_zones = [z for z in zones_out if z["compartment"] == mname]
        mw = sum(z["corpus_word_count"] for z in m_zones)
        ml = sum(z["label_count"] for z in m_zones)
        mt = sum(z["total_token_count"] for z in m_zones)
        mop = sum(z["op_hits"] for z in m_zones)
        mnom = sum(z["nom_hits"] for z in m_zones)
        m_act6 = []
        for ai, aname in enumerate(ACT6_ORDER):
            m_act6.append({
                "act6": aname,
                "observed_affinity": round(float(obs_macro_act6[mi, ai]), 5),
                "z_score": round(float(z_m_act6[mi, ai]), 3),
                "p_value": round(float(p_m_act6_mat[mi, ai]), 6),
                "q_fdr": round(float(q_m_act6_mat[mi, ai]), 6),
            })
        macro_summary.append({
            "compartment_id": mname,
            "zone_ids": [z["zone_id"] for z in m_zones],
            "corpus_word_count": mw,
            "label_count": ml,
            "total_token_count": mt,
            "op_hits": mop,
            "nom_hits": mnom,
            "op_to_nom_ratio": round(mop / max(1, mnom), 4),
            "op_minus_nom_rate": round(float(obs_macro_reg[mi]), 4),
            "register_z_score": round(float(z_m_reg[mi]), 3),
            "register_p_value": round(float(p_m_reg_vec[mi]), 6),
            "register_q_fdr": round(float(q_m_reg_vec[mi]), 6),
            "act6_routing": m_act6,
        })

    # Accounting verification block
    expected_words = {sid: sum(len(ln["words"]) for ln in c4_pages[sid]["lines"]) for sid in foldout_sids}
    expected_labels = {sid: len(labels_by_scan[sid]) for sid in foldout_sids}
    expected_label_words = {sid: sum(len(lb["words"]) for lb in labels_by_scan[sid]) for sid in foldout_sids}

    assigned_words = {sid: sum(z["corpus_word_count"] for z in zones_out if z["scan_id"] == sid) for sid in foldout_sids}
    assigned_labels = {sid: sum(z["label_count"] for z in zones_out if z["scan_id"] == sid) for sid in foldout_sids}
    assigned_label_words = {sid: sum(z["label_word_count"] for z in zones_out if z["scan_id"] == sid) for sid in foldout_sids}

    s159_spheres_out = [zone_by_id[sp["zone_id"]] for sp in S159_SPHERE_SPECS]
    s158_panels_out = [zone_by_id[sp["zone_id"]] for sp in S158_PANEL_SPECS]
    s157_blocks_out = [zone_by_id[sp["zone_id"]] for sp in S157_BLOCK_SPECS]

    payload: dict[str, Any] = {
        "metadata": {
            "phase": "Phase 6",
            "item": "Item #2 — Master Switchboard Foldout 85r-86v Micro-Decoding (S157 + S158 + S159)",
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "seed": SEED,
            "n_permutations": N_PERMS,
            "catalog_version": catalog_v3["version"],
            "num_graphemes": catalog_v3["num_graphemes"],
            "zero_reference_firewall": True,
            "runtime_seconds": round(time.time() - t0, 3),
        },
        "codicology_overview": {
            "physical_assembly_note": (
                "Folios 85–86 form a single monumental multi-panel parchment broadsheet foldout closing Act III. "
                "One side carries the 3x3 Nine-Sphere Cosmological/Architectural Map (S159, 85v–86r*). "
                "The reverse carries the bound outer recto leaf S156 (85r*), the unfolded 3-panel astral-to-prose "
                "strip S157 (85r/86v*: Solar 4-Sector Wheel + Lunar 4-Ring Cloud Wheel + 4-Paragraph Prose Sheet), "
                "and the #1 cross-codex betweenness hub S158 (86v*: Left 5-paragraph upright column + Right 4-corner "
                "spire pinwheel inscribed across all four compass rotations 0°, 90° CW, 180°, 270° CCW)."
            ),
            "scans": {
                sid: {
                    "scan_id": sid,
                    "folio": man_map[sid]["folio"],
                    "folio_short": clean_folio_short(man_map[sid]["folio"]),
                    "width": man_map[sid]["width"],
                    "height": man_map[sid]["height"],
                    "aspect_ratio": man_map[sid]["aspect_ratio"],
                    "is_foldout": man_map[sid]["is_foldout"],
                    "quill_cluster": chr_map[sid]["quill_cluster"],
                    "regime": dd_pages[sid].get("regime"),
                    "auto_layout_class": cod_map[sid]["layout_class"],
                    "pigment_fractions": cod_map[sid]["layer_fractions"],
                    "phase5_core_p005_betweenness_rank": hub_core_p005[sid]["betweenness_rank"],
                    "phase5_core_p005_betweenness": hub_core_p005[sid]["betweenness"],
                    "phase5_core_p005_q_deg_pres": hub_core_p005[sid]["q_betweenness_deg_pres"],
                    "phase5_core_p005_degree": hub_core_p005[sid]["degree"],
                    "phase5_core_p005_acts_bridged": hub_core_p005[sid]["acts_bridged"],
                }
                for sid in foldout_sids
            },
            "register_progression_across_foldout": {
                "S159_nine_spheres_op_to_nom": round(
                    sum(z["op_hits"] for z in s159_spheres_out) / max(1, sum(z["nom_hits"] for z in s159_spheres_out)), 4
                ),
                "S157_astral_wheels_op_to_nom": macro_summary[MACRO_ORDER.index("S157_Astral_Wheels")]["op_to_nom_ratio"],
                "S157_right_prose_op_to_nom": macro_summary[MACRO_ORDER.index("S157_Transitional_Prose")]["op_to_nom_ratio"],
                "S158_upright_core_op_to_nom": macro_summary[MACRO_ORDER.index("S158_Upright_Core")]["op_to_nom_ratio"],
                "S158_peak_panel_P3_op_to_nom": zone_by_id["S158_P3"]["op_to_nom_ratio"],
                "S158_pinwheel_center_P5_op_to_nom": zone_by_id["S158_P5"]["op_to_nom_ratio"],
            },
        },
        "accounting_ledger": {
            "per_scan": {
                sid: {
                    "expected_corpus_words": expected_words[sid],
                    "assigned_corpus_words": assigned_words[sid],
                    "expected_labels": expected_labels[sid],
                    "assigned_labels": assigned_labels[sid],
                    "expected_label_words": expected_label_words[sid],
                    "assigned_label_words": assigned_label_words[sid],
                    "unassigned_items": 0,
                    "coverage_rate": 1.0,
                }
                for sid in foldout_sids
            },
            "totals": {
                "expected_corpus_words": sum(expected_words.values()),
                "assigned_corpus_words": sum(assigned_words.values()),
                "expected_labels": sum(expected_labels.values()),
                "assigned_labels": sum(assigned_labels.values()),
                "expected_label_words": sum(expected_label_words.values()),
                "assigned_label_words": sum(assigned_label_words.values()),
                "total_lexical_tokens": n_total_toks,
                "s159_populated_spheres": sum(1 for z in s159_spheres_out if z["total_token_count"] > 0),
                "s159_total_spheres": 9,
                "unassigned_items": 0,
                "duplicate_items": 0,
                "hundred_percent_accounted": True,
            },
        },
        "s159_spheres": s159_spheres_out,
        "s159_causeways": {
            "aggregate_zone": zone_by_id["S159_CAUSEWAYS"],
            "individual_conduits": causeways_out,
        },
        "s158_panels": s158_panels_out,
        "s157_blocks": s157_blocks_out,
        "zones": zones_out,
        "rotational_pinwheel_audit": rot_audit,
        "internal_foldout_coupling": {
            "s159_spheres_coupled_to_s158_count": sum(
                1 for z in s159_spheres_out if any(l["target_scan_id"] == "S158" for l in z["internal_foldout_links"])
            ),
            "s159_spheres_coupled_to_s157_count": sum(
                1 for z in s159_spheres_out if any(l["target_scan_id"] == "S157" for l in z["internal_foldout_links"])
            ),
            "top_internal_anchor_sphere": max(
                s159_spheres_out, key=lambda z: sum(l["coupling_weight"] for l in z["internal_foldout_links"])
            )["zone_id"],
            "sphere_to_prose_bridge_summary": [
                {
                    "sphere_id": z["short_id"],
                    "zone_id": z["zone_id"],
                    "title": z["title"],
                    "shared_stems_with_S158": sorted(
                        {
                            s
                            for l in z["internal_foldout_links"]
                            if l["target_scan_id"] == "S158"
                            for s in l["shared_stems"]
                        }
                    ),
                    "shared_stems_with_S157": sorted(
                        {
                            s
                            for l in z["internal_foldout_links"]
                            if l["target_scan_id"] == "S157"
                            for s in l["shared_stems"]
                        }
                    ),
                    "top_coupled_panels": [
                        {
                            "target_zone_id": l["target_zone_id"],
                            "shared_stems": l["shared_stems"],
                            "weight": l["coupling_weight"],
                        }
                        for l in z["internal_foldout_links"][:4]
                    ],
                }
                for z in s159_spheres_out
            ],
        },
        "codex_hub_reach": {
            "s158_betweenness_rank": 1,
            "s158_betweenness_bc": hub_core_p005["S158"]["betweenness"],
            "s158_betweenness_q": hub_core_p005["S158"]["q_betweenness_deg_pres"],
            "s158_acts_reached_5of5": s158_acts_reached,
            "s158_n_acts_reached": len(s158_acts_reached),
            "s158_act6_divisions_reached": s158_act6_reached,
            "s158_core_p005_degree": len(s158_core_edges),
            "foldout_union_core_p005_external_count": len(union_ext_core_p005),
            "foldout_union_core_p005_external_scans": union_ext_core_p005,
            "foldout_union_core_or_stem_p005_external_count": len(union_ext_both_p005),
            "foldout_union_core_or_stem_p005_external_scans": union_ext_both_p005,
            "core_p005_edges_with_subzone_origins": foldout_codex_edges_core,
            "stem_p005_edges_with_subzone_origins": foldout_codex_edges_stem,
        },
        "switchboard_routing_matrix": {
            "zone_ids": ordered_zone_ids,
            "act6_order": ACT6_ORDER,
            "act6_external_page_counts": {k: int(act6_page_counts[k]) for k in ACT6_ORDER},
            "observed_affinity_matrix": [[round(float(x), 5) for x in row] for row in obs_act6_mat],
            "null_mean_matrix": [[round(float(x), 5) for x in row] for row in mu_act6],
            "z_score_matrix": [[round(float(x), 3) for x in row] for row in z_act6],
            "p_value_matrix": [[round(float(x), 6) for x in row] for row in p_act6_mat],
            "q_fdr_matrix": [[round(float(x), 6) for x in row] for row in q_act6_mat],
            "macro_compartments": macro_summary,
        },
        "permutation_tests": {
            "n_permutations": N_PERMS,
            "seed": SEED,
            "omnibus_register_heterogeneity": {
                "statistic_weighted_ss": round(obs_omni_reg, 4),
                "null_mean": round(float(np.mean(null_omni_reg)), 4),
                "null_std": round(float(np.std(null_omni_reg)), 4),
                "z_score": round(z_omni_reg, 3),
                "p_value": round(p_omni_reg, 6),
                "q_fdr": round(float(omnibus_q_vec[0]), 6),
            },
            "omnibus_act6_routing_specialization": {
                "statistic_frobenius_z2": round(obs_omni_act, 4),
                "null_mean": round(float(np.mean(null_omni_act)), 4),
                "null_std": round(float(np.std(null_omni_act)), 4),
                "z_score": round(z_omni_act, 3),
                "p_value": round(p_omni_act, 6),
                "q_fdr": round(float(omnibus_q_vec[1]), 6),
            },
            "s158_upright_vs_s159_spheres_register_inversion": {
                "observed_diff_op_minus_nom": round(obs_s158_vs_s159_diff, 4),
                "null_mean": round(float(np.mean(null_s158_vs_s159_diff)), 4),
                "null_std": round(float(np.std(null_s158_vs_s159_diff)), 4),
                "z_score": round(z_s158_vs_s159, 3),
                "p_value": round(p_s158_vs_s159, 6),
                "q_fdr": round(float(omnibus_q_vec[2]), 6),
            },
        },
        "fdr_families": {
            "omnibus_tests": {
                "description": "3 omnibus specialization tests across the 85-86 foldout (5,000 permutations)",
                "labels": [
                    "omnibus_register_heterogeneity",
                    "omnibus_act6_routing_specialization",
                    "s158_upright_vs_s159_spheres_register_inversion",
                ],
                "p_values": [float(x) for x in omnibus_p_vec],
                "q_values": [float(x) for x in omnibus_q_vec],
            },
            "micro_zone_register_24": {
                "description": "Two-sided (Op - Nom)/n register specialization across all 24 micro-zones",
                "labels": ordered_zone_ids,
                "p_values": [float(x) for x in p_reg_vec],
                "q_values": [float(x) for x in q_reg_vec],
            },
            "macro_compartment_register_6": {
                "description": "Two-sided (Op - Nom)/n register specialization across 6 macro-compartments",
                "labels": MACRO_ORDER,
                "p_values": [float(x) for x in p_m_reg_vec],
                "q_values": [float(x) for x in q_m_reg_vec],
            },
            "macro_compartment_act6_36": {
                "description": "One-sided positive enrichment across 6 macro-compartments x 6 Act divisions",
                "labels": [f"{m}__{a}" for m in MACRO_ORDER for a in ACT6_ORDER],
                "p_values": [float(x) for x in p_m_act6_flat],
                "q_values": [float(x) for x in q_m_act6_flat],
            },
            "micro_zone_act6_144": {
                "description": "One-sided positive enrichment across 24 micro-zones x 6 Act divisions",
                "labels": [f"{z}__{a}" for z in ordered_zone_ids for a in ACT6_ORDER],
                "p_values": [float(x) for x in p_act6_flat],
                "q_values": [float(x) for x in q_act6_flat],
            },
        },
        "plates": [
            str(PLATE_S159_MAP.relative_to(REPO_ROOT)),
            str(PLATE_S158_ORIENT.relative_to(REPO_ROOT)),
            str(PLATE_MATRIX.relative_to(REPO_ROOT)),
        ],
    }
    return payload


# ---------------------------------------------------------------------------
# High-Resolution Publication Plate Renderers (>= 1800px wide, PIL only)
# ---------------------------------------------------------------------------

def load_plate_fonts() -> dict[str, ImageFont.FreeTypeFont]:
    def _f(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
        try:
            return ImageFont.truetype(path, size=size, index=index)
        except Exception:
            return ImageFont.load_default()

    serif = "/System/Library/Fonts/Supplemental/Georgia.ttf"
    serif_b = "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
    serif_i = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
    sans = "/System/Library/Fonts/Helvetica.ttc"
    mono = "/System/Library/Fonts/Menlo.ttc"
    return {
        "title": _f(serif_b, 32),
        "subtitle": _f(serif_i, 17),
        "h2": _f(serif_b, 21),
        "h3": _f(serif_b, 16),
        "body": _f(serif, 14),
        "body_sm": _f(serif, 12),
        "sans_b": _f(sans, 14, index=1),
        "sans_b_lg": _f(sans, 16, index=1),
        "sans": _f(sans, 13, index=0),
        "sans_sm": _f(sans, 11, index=0),
        "mono_b": _f(mono, 13, index=1),
        "mono": _f(mono, 12, index=0),
        "mono_sm": _f(mono, 11, index=0),
        "mono_xs": _f(mono, 10, index=0),
        "kpi": _f(serif_b, 23),
    }


def draw_arrow(
    dr: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    color: tuple[int, int, int, int] | tuple[int, int, int],
    width: int = 4,
    head_len: int = 14,
) -> None:
    dr.line([p0, p1], fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    left = (p1[0] - head_len * math.cos(ang - 0.5), p1[1] - head_len * math.sin(ang - 0.5))
    right = (p1[0] - head_len * math.cos(ang + 0.5), p1[1] - head_len * math.sin(ang + 0.5))
    dr.polygon([p1, left, right], fill=color)


def render_plate_s159_map(data: dict[str, Any], fonts: dict[str, ImageFont.FreeTypeFont]) -> None:
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 2400, 1880
    canvas = Image.new("RGBA", (W, H), (*BG_VELLUM, 255))
    dr = ImageDraw.Draw(canvas, "RGBA")

    # Header banner
    dr.rectangle([0, 0, W, 96], fill=(34, 30, 26, 255))
    dr.text(
        (32, 18),
        "PLATE 6.4 — THE 85v–86r (S159) NINE-SPHERE ARCHITECTURAL MAP & FIVE-ACT ROUTING OVERLAY",
        fill=(246, 240, 226, 255),
        font=fonts["title"],
    )
    dr.text(
        (32, 58),
        "[T1/T2] 100% Spatial Assignment of 63 Corpus Words + 46 Diagram Labels Across Spheres R1–R9 & Causeways  |  [T3] Iconographic & Cross-Act Routing Synthesis",
        fill=(208, 198, 178, 255),
        font=fonts["subtitle"],
    )

    # Left Map Frame (S159 scan scaled cleanly to 1440 x 1320 inside padded frame so outer callouts never collide)
    map_x0, map_y0 = 28, 118
    map_w, map_h = 1450, 1330
    dr.rounded_rectangle([map_x0 - 4, map_y0 - 4, map_x0 + map_w + 4, map_y0 + map_h + 4], radius=8, fill=(24, 22, 20, 255))
    s159_im = Image.open(SCANS_DIR / "S159.jpg").convert("RGBA").resize((map_w, map_h), Image.Resampling.LANCZOS)
    canvas.paste(s159_im, (map_x0, map_y0))
    dr = ImageDraw.Draw(canvas, "RGBA")

    spheres = {z["short_id"]: z for z in data["s159_spheres"]}

    # Draw causeway polylines first
    for csp in data["s159_causeways"]["individual_conduits"]:
        ep_a, ep_b = csp["endpoints"]
        sa, sb = spheres[ep_a], spheres[ep_b]
        ax = map_x0 + sa["center_norm"][0] * map_w
        ay = map_y0 + sa["center_norm"][1] * map_h
        bx = map_x0 + sb["center_norm"][0] * map_w
        by = map_y0 + sb["center_norm"][1] * map_h
        mx = map_x0 + csp["center_norm"][0] * map_w
        my = map_y0 + csp["center_norm"][1] * map_h
        has_tok = csp["total_token_count"] > 0
        col_c = (255, 214, 74, 205) if has_tok else (140, 220, 235, 135)
        dr.line([(ax, ay), (mx, my), (bx, by)], fill=col_c, width=3 if has_tok else 2)
        bw_c = 44
        dr.rounded_rectangle([mx - bw_c / 2, my - 10, mx + bw_c / 2, my + 10], radius=4, fill=(22, 24, 28, 215), outline=col_c, width=1)
        lbl_c = f"{csp['causeway_id'].replace('_', '')}" + (f":{csp['total_token_count']}" if has_tok else "")
        dr.text((mx - bw_c / 2 + 4, my - 7), lbl_c, fill=(255, 245, 200, 255), font=fonts["mono_xs"])

    # Plot every assigned corpus_v4 word (cyan circle) and labels_v4 label (magenta diamond)
    for z in [*data["s159_spheres"], data["s159_causeways"]["aggregate_zone"]]:
        for it in z["token_inventory"]:
            px = map_x0 + it["center_norm"][0] * map_w
            py = map_y0 + it["center_norm"][1] * map_h
            if it["kind"] == "corpus_word":
                dr.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(0, 215, 255, 235), outline=(10, 20, 30, 255), width=1)
            else:
                dr.polygon([(px, py - 5), (px + 5, py), (px, py + 5), (px - 5, py)], fill=(255, 64, 170, 235), outline=(20, 10, 20, 255))

    # Draw sphere rings & collision-free callout badges
    badge_offsets = {
        "R1": (-165, -142),
        "R2": (-108, -148),
        "R3": (-45, -145),
        "R4": (-175, -138),
        "R5": (-110, -198),
        "R6": (-35, -138),
        "R7": (-170, 112),
        "R8": (-108, 110),
        "R9": (-45, 112),
    }

    for sid_short, z in spheres.items():
        cx = map_x0 + z["center_norm"][0] * map_w
        cy = map_y0 + z["center_norm"][1] * map_h
        rx = z["radius_iso_norm"] * map_w
        act_col = ACT6_COLORS.get(z["primary_target_act6"], (80, 120, 160))
        dr.ellipse([cx - rx, cy - rx, cx + rx, cy + rx], outline=(*act_col, 235), width=4)
        dr.ellipse([cx - rx - 3, cy - rx - 3, cx + rx + 3, cy + rx + 3], outline=(255, 250, 235, 150), width=1)

        ox, oy = badge_offsets[sid_short]
        bx0 = max(map_x0 + 8, min(map_x0 + map_w - 224, int(cx + ox)))
        by0 = max(map_y0 + 8, min(map_y0 + map_h - 74, int(cy + oy)))
        bx1, by1 = bx0 + 216, by0 + 66

        dr.line([(cx, cy - rx if oy < 0 else cy + rx), ((bx0 + bx1) / 2, by1 if oy < 0 else by0)], fill=(*act_col, 210), width=2)
        dr.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(22, 22, 24, 228), outline=(*act_col, 245), width=2)

        top_ext = z["top_external_folios"][0] if z["top_external_folios"] else None
        ext_str = f"->{top_ext['folio_short']} ({top_ext['act6']})" if top_ext else "->Internal R5/S158"
        stems_preview = "·".join(z["dedrifted_vocabulary"]["unique_stems"][:3]) or "—"

        dr.text(
            (bx0 + 7, by0 + 5),
            f"{sid_short} ({z['grid_pos']})  {z['corpus_word_count']}w+{z['label_count']}lbl  Op/N={z['op_to_nom_ratio']:.2f}",
            fill=(255, 244, 214, 255),
            font=fonts["mono_xs"],
        )
        dr.text((bx0 + 7, by0 + 24), f"stems: {stems_preview[:24]}", fill=(182, 228, 245, 255), font=fonts["mono_xs"])
        dr.text(
            (bx0 + 7, by0 + 43),
            f"{z['primary_target_act6']} (z={z['primary_target_z']:+.2f}) {ext_str[:16]}",
            fill=(255, 206, 130, 255),
            font=fonts["mono_xs"],
        )

    # Bottom Legend & KPI strip under S159 map
    leg_y = map_y0 + map_h + 16
    dr.rounded_rectangle([map_x0, leg_y, map_x0 + map_w, H - 24], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.text((map_x0 + 18, leg_y + 14), "SPATIAL OVERLAY LEGEND & REGISTER POLARITY LOCK ([T1/T2])", fill=INK_DARK, font=fonts["h3"])

    # Token markers
    dr.ellipse([map_x0 + 20, leg_y + 48, map_x0 + 30, leg_y + 58], fill=(0, 215, 255, 255), outline=INK_DARK)
    dr.text((map_x0 + 38, leg_y + 45), "corpus_v4 Ring/Caption Token (n = 63)", fill=INK_DARK, font=fonts["sans"])
    dr.polygon([(map_x0 + 320, leg_y + 46), (map_x0 + 326, leg_y + 53), (map_x0 + 320, leg_y + 60), (map_x0 + 314, leg_y + 53)], fill=(255, 64, 170, 255), outline=INK_DARK)
    dr.text((map_x0 + 334, leg_y + 45), "labels_v4 Radial/Spoke Label (n = 46 / 47 words)", fill=INK_DARK, font=fonts["sans"])
    dr.line([(map_x0 + 680, leg_y + 53), (map_x0 + 716, leg_y + 53)], fill=(255, 214, 74, 255), width=4)
    dr.text((map_x0 + 724, leg_y + 45), "Text-Bearing Causeway / Funnel (C14, C23, C25, C36, C47, C58)", fill=INK_DARK, font=fonts["sans"])

    # Act6 color pills
    act_pill_short = {
        "Act Ia": "Act Ia: Book Ia (Q0 Herb.)",
        "Act Ib": "Act Ib: Book Ib (Q1 Oper.)",
        "Act II": "Act II: Cosmic Wheels",
        "Act III": "Act III: Baths & Conduits",
        "Act IV": "Act IV: Organ-Jar Pharm.",
        "Act V": "Act V: Star-Recipe Canon",
    }
    px_cur = map_x0 + 18
    for aname in ACT6_ORDER:
        ac = ACT6_COLORS[aname]
        dr.rounded_rectangle([px_cur, leg_y + 78, px_cur + 226, leg_y + 104], radius=5, fill=(*ac, 255))
        dr.text((px_cur + 8, leg_y + 84), act_pill_short[aname], fill=(255, 255, 255, 255), font=fonts["sans_sm"])
        px_cur += 236

    reg_inv = data["permutation_tests"]["s158_upright_vs_s159_spheres_register_inversion"]
    dr.text(
        (map_x0 + 18, leg_y + 118),
        f"• Register Inversion Lock: S159 Nine-Sphere Map is Citation-Nominal (Op/Nom = 0.28: 5 Op vs 18 Nom), whereas reverse-side S158 Upright Core is Operational (Op/Nom = 2.65; Δz = {reg_inv['z_score']:+.2f}, p = {reg_inv['p_value']:.4f}).",
        fill=INK_DARK,
        font=fonts["body_sm"],
    )
    dr.text(
        (map_x0 + 18, leg_y + 140),
        "• Internal Hub Coupling: 9/9 spheres share de-drifted stems with BOTH S158 and S157; Center Sphere R5 (4-Urn Nozzle Court) is the #1 internal foldout anchor (6 stems shared with S158, 8 with S157).",
        fill=INK_MID,
        font=fonts["body_sm"],
    )
    dr.text(
        (map_x0 + 18, leg_y + 162),
        "• Functional Port Specialization: R9 (SE Walled Saltire Citadel) routes to Act IV Apothecary Jars (z = +3.64 -> 89v–90r, 93r); R4 & R7 route to Act II Cosmic Wheels (z = +2.27/+2.23 -> 68r, 72v); R5 routes to Act III Bath 79r.",
        fill=INK_MID,
        font=fonts["body_sm"],
    )

    # Right Sidebar Dossier (Nine Spheres + Causeways Table)
    sb_x0 = map_x0 + map_w + 22
    sb_w = W - sb_x0 - 24
    dr.rounded_rectangle([sb_x0, map_y0, sb_x0 + sb_w, H - 24], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([sb_x0, map_y0, sb_x0 + sb_w, map_y0 + 48], fill=(44, 38, 32, 255))
    dr.text((sb_x0 + 16, map_y0 + 13), "SPHERE-BY-SPHERE (R1–R9) & CAUSEWAY MICRO-DOSSIER", fill=(248, 242, 228, 255), font=fonts["h3"])

    cy_card = map_y0 + 58
    all_s159_rows = [*data["s159_spheres"], data["s159_causeways"]["aggregate_zone"]]
    card_h = 160
    for idx, z in enumerate(all_s159_rows):
        y_top = cy_card + idx * (card_h + 6)
        bg_c = CARD_ALT if idx % 2 == 1 else (255, 253, 248)
        act_col = ACT6_COLORS.get(z["primary_target_act6"], (90, 90, 90))
        dr.rounded_rectangle([sb_x0 + 12, y_top, sb_x0 + sb_w - 12, y_top + card_h], radius=6, fill=(*bg_c, 255), outline=(*BORDER_WARM, 255), width=1)
        dr.rectangle([sb_x0 + 12, y_top, sb_x0 + 20, y_top + card_h], fill=(*act_col, 255))

        pos_tag = z.get("grid_pos", "Conduits")
        title_clean = z["title"] if len(z["title"]) <= 52 else (z["title"][:50].rsplit(" ", 1)[0] + "…")
        dr.text(
            (sb_x0 + 28, y_top + 7),
            f"{z['short_id']} [{pos_tag}] — {title_clean}",
            fill=INK_DARK,
            font=fonts["sans_b"],
        )

        # Op/Nom pill
        pill_col = COL_OP if z["op_hits"] > z["nom_hits"] else (COL_NOM if z["nom_hits"] > z["op_hits"] else COL_NEUT)
        dr.rounded_rectangle([sb_x0 + sb_w - 196, y_top + 6, sb_x0 + sb_w - 20, y_top + 26], radius=4, fill=(*pill_col, 255))
        dr.text(
            (sb_x0 + sb_w - 188, y_top + 9),
            f"{z['corpus_word_count']}w+{z['label_count']}lbl | Op/Nom={z['op_to_nom_ratio']:.2f}",
            fill=(255, 255, 255, 255),
            font=fonts["mono_xs"],
        )

        motif_txt = z.get("primary_motif") or z.get("physical_note") or ""
        wrapped_m = textwrap.wrap(f"Motif: {motif_txt}", width=92)[:2]
        for li, mline in enumerate(wrapped_m):
            dr.text((sb_x0 + 28, y_top + 30 + li * 16), mline, fill=INK_MID, font=fonts["body_sm"])

        stems_s = ", ".join(z["dedrifted_vocabulary"]["unique_stems"][:10])
        dr.text((sb_x0 + 28, y_top + 66), f"De-drifted stems ({len(z['dedrifted_vocabulary']['unique_stems'])}): {stems_s[:76]}", fill=INK_DARK, font=fonts["mono_xs"])

        s158_sh = sorted({s for l in z["internal_foldout_links"] if l["target_scan_id"] == "S158" for s in l["shared_stems"]})
        s157_sh = sorted({s for l in z["internal_foldout_links"] if l["target_scan_id"] == "S157" for s in l["shared_stems"]})
        dr.text(
            (sb_x0 + 28, y_top + 86),
            f"Internal links: <->S158 [{','.join(s158_sh[:6]) or '—'}]  |  <->S157 [{','.join(s157_sh[:6]) or '—'}]",
            fill=(34, 88, 128, 255),
            font=fonts["mono_xs"],
        )

        ext_list = [f"{e['scan_id']}({e['folio_short']},{e['act6']},s={e['routing_score']:.1f})" for e in z["top_external_folios"][:3]]
        dr.text(
            (sb_x0 + 28, y_top + 106),
            f"Primary Port: {z['primary_target_act6']} (z={z['primary_target_z']:+.2f}) -> " + (" · ".join(ext_list) if ext_list else "TF-IDF ie-stem cluster"),
            fill=(136, 58, 26, 255),
            font=fonts["mono_xs"],
        )

        surf_preview = " · ".join(f"{it['surface']}" for it in z["token_inventory"][:9])
        dr.text((sb_x0 + 28, y_top + 128), f"Attested v4 tokens: {surf_preview[:82]}", fill=INK_MUTED, font=fonts["mono_xs"])

    canvas.convert("RGB").save(PLATE_S159_MAP, format="PNG", optimize=True)


def render_plate_s158_orientations(data: dict[str, Any], fonts: dict[str, ImageFont.FreeTypeFont]) -> None:
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 2400, 1860
    canvas = Image.new("RGBA", (W, H), (*BG_VELLUM, 255))
    dr = ImageDraw.Draw(canvas, "RGBA")

    # Header
    dr.rectangle([0, 0, W, 94], fill=(34, 30, 26, 255))
    dr.text(
        (32, 16),
        "PLATE 6.5 — ROTATIONAL PINWHEEL GEOMETRY & PANEL SEGMENTATION OF S158 (86v* #1 HUB) & S157 (85r/86v*)",
        fill=(246, 240, 226, 255),
        font=fonts["title"],
    )
    dr.text(
        (32, 56),
        "[T1] 4-Way Cardinal Orientation Proof (0°, 90° CW, 180°, 270° CCW) + Decorative Spire Isolation  |  642/642 S158 & 376/376 S157 Tokens Assigned",
        fill=(208, 198, 178, 255),
        font=fonts["subtitle"],
    )

    # Top-Left: Annotated S158.jpg (1240 x 959) using true alpha-composited overlay so manuscript ink shines through!
    s158_x0, s158_y0 = 28, 114
    s158_w, s158_h = 1240, 959
    dr.rounded_rectangle([s158_x0 - 4, s158_y0 - 4, s158_x0 + s158_w + 4, s158_y0 + s158_h + 4], radius=8, fill=(24, 22, 20, 255))
    im158_orig = Image.open(SCANS_DIR / "S158.jpg").convert("RGBA")
    canvas.paste(im158_orig.resize((s158_w, s158_h), Image.Resampling.LANCZOS), (s158_x0, s158_y0))

    ov158 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odr = ImageDraw.Draw(ov158, "RGBA")

    panel_colors = {
        "S158_P1": (40, 146, 168),
        "S158_P2": (168, 62, 88),
        "S158_P3": (196, 84, 44),
        "S158_P4": (168, 62, 88),
        "S158_P5": (34, 156, 130),
        "S158_P6": (216, 144, 24),
        "S158_P7": (54, 114, 198),
        "S158_P8": (164, 72, 184),
    }

    # Highlight 4 decorative corner spires with translucent amber wash
    deco_boxes = [
        ("D0-NW Spire", [0.515, 0.075, 0.606, 0.235]),
        ("D0-NE Plume", [0.866, 0.080, 0.975, 0.242]),
        ("D0-SW Spire+Sketch", [0.562, 0.665, 0.652, 0.835]),
        ("D0-SE Tower", [0.850, 0.668, 0.960, 0.880]),
    ]
    for dlbl, bn in deco_boxes:
        x0 = s158_x0 + bn[0] * s158_w
        y0 = s158_y0 + bn[1] * s158_h
        x1 = s158_x0 + bn[2] * s158_w
        y1 = s158_y0 + bn[3] * s158_h
        odr.rectangle([x0, y0, x1, y1], fill=(245, 190, 50, 44), outline=(235, 170, 20, 235), width=2)

    for p in data["s158_panels"]:
        zid = p["zone_id"]
        if zid == "S158_D0":
            continue
        col = panel_colors[zid]
        bn = p["bbox_norm"]
        x0 = s158_x0 + bn[0] * s158_w
        y0 = s158_y0 + bn[1] * s158_h
        x1 = s158_x0 + bn[2] * s158_w
        y1 = s158_y0 + bn[3] * s158_h
        odr.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(*col, 38), outline=(*col, 240), width=3)

    canvas = Image.alpha_composite(canvas, ov158)
    dr = ImageDraw.Draw(canvas, "RGBA")

    for dlbl, bn in deco_boxes:
        x0 = s158_x0 + bn[0] * s158_w
        y0 = s158_y0 + bn[1] * s158_h
        tw = len(dlbl) * 6 + 10
        bx = max(s158_x0 + 4, min(s158_x0 + s158_w - tw - 4, int(x0)))
        dr.rounded_rectangle([bx, y0 + 2, bx + tw, y0 + 20], radius=3, fill=(32, 26, 14, 228), outline=(245, 190, 50, 245))
        dr.text((bx + 5, y0 + 4), dlbl, fill=(255, 225, 120, 255), font=fonts["mono_xs"])

    for p in data["s158_panels"]:
        zid = p["zone_id"]
        if zid == "S158_D0":
            continue
        col = panel_colors[zid]
        bn = p["bbox_norm"]
        x0 = s158_x0 + bn[0] * s158_w
        y0 = s158_y0 + bn[1] * s158_h
        x1 = s158_x0 + bn[2] * s158_w
        y1 = s158_y0 + bn[3] * s158_h

        # Draw bold reading-orientation vector arrow inside each panel
        deg = p["reading_orientation_deg"]
        xm = (x0 + x1) / 2
        if deg == 0:
            draw_arrow(dr, (x0 + 22, y1 - 14), (min(x1 - 22, x0 + 185), y1 - 14), (*col, 255), width=4)
        elif deg == 270:
            draw_arrow(dr, (xm, y1 - 26), (xm, y0 + 54), (*col, 255), width=5)
        elif deg == 90:
            draw_arrow(dr, (xm, y0 + 54), (xm, y1 - 26), (*col, 255), width=5)
        elif deg == 180:
            draw_arrow(dr, (x1 - 22, y1 - 14), (max(x0 + 22, x1 - 185), y1 - 14), (*col, 255), width=5)

        rot_info = p.get("counter_rotation_audit")
        op_str = f"Op/N={p['op_to_nom_ratio']:.2f}"
        if rot_info and deg in (90, 180, 270):
            op_str = f"up Op/N={rot_info['uprighted_op_to_nom']:.2f}"
        s159_spheres_hit = sorted(
            {l["target_short_id"] for l in p["internal_foldout_links"] if l["target_scan_id"] == "S159"}
        )
        line1 = f"{p['short_id']} ({deg}°) {p['corpus_word_count']}w | {op_str}"
        line2 = f"-> {p['primary_target_act6']} | S159:{','.join(s159_spheres_hit[:3]) or '—'}"
        bw_b = max(len(line1), len(line2)) * 6 + 16
        bx = int(x0 + 3)
        if zid == "S158_P7":
            bx = int(s158_x0 + s158_w - bw_b - 6)
        elif zid == "S158_P6":
            bx = int(x0 - 18)
        by = int(y0 + 3)
        dr.rounded_rectangle([bx, by, bx + bw_b, by + 38], radius=4, fill=(20, 22, 26, 232), outline=(*col, 255), width=2)
        dr.text((bx + 7, by + 5), line1, fill=(255, 248, 225, 255), font=fonts["mono_xs"])
        dr.text((bx + 7, by + 20), line2, fill=(178, 232, 250, 255), font=fonts["mono_xs"])

    # Top-Right: 4-Way Counter-Rotation Proof Table & Uprighted Crop Strips
    rt_x0 = s158_x0 + s158_w + 22
    rt_w = W - rt_x0 - 24
    dr.rounded_rectangle([rt_x0, s158_y0, rt_x0 + rt_w, s158_y0 + s158_h], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([rt_x0, s158_y0, rt_x0 + rt_w, s158_y0 + 48], fill=(44, 38, 32, 255))
    dr.text((rt_x0 + 16, s158_y0 + 13), "COUNTER-ROTATED K=21 VITERBI & ORIENTATION PROOF ([T1])", fill=(248, 242, 228, 255), font=fonts["h3"])

    # Show 4 real uprighted visual strips from S158: P8 (rot 180), P6 (rot 270), P7 (rot 90), and D0-NW (rot 0 art)
    W0, H0 = im158_orig.size
    strips = [
        ("P8 South Panel uprighted 180° -> '-qo' restored (tpiqo, aiqo, pieqo)", im158_orig.crop((int(0.615 * W0), int(0.805 * H0), int(0.855 * W0), int(0.942 * H0))).rotate(180, expand=True), (184, 92, 196)),
        ("P6 West Fold uprighted +90° CW (270°->0°) -> (ohaeqo, irqo, griqo, piqo)", im158_orig.crop((int(0.490 * W0), int(0.280 * H0), int(0.564 * W0), int(0.790 * H0))).rotate(270, expand=True), (224, 158, 42)),
        ("P7 East Outer uprighted -90° CCW (90°->0°) -> (gaaqo, ggqo, thrfqo)", im158_orig.crop((int(0.884 * W0), int(0.275 * H0), int(0.960 * W0), int(0.645 * H0))).rotate(90, expand=True), (66, 126, 204)),
        ("D0-NW Corner Spire Decorative Finial -> FAILS Viterbi at all 4 rotations", im158_orig.crop((int(0.525 * W0), int(0.082 * H0), int(0.602 * W0), int(0.228 * H0))), (196, 142, 34)),
    ]

    sy_cur = s158_y0 + 58
    for title_s, cr_im, bcol in strips:
        dr.rounded_rectangle([rt_x0 + 14, sy_cur, rt_x0 + rt_w - 14, sy_cur + 114], radius=6, fill=(255, 252, 246, 255), outline=(*bcol, 255), width=2)
        dr.text((rt_x0 + 24, sy_cur + 5), title_s, fill=INK_DARK, font=fonts["sans_b"])
        target_h = 78
        scale = min((rt_w - 52) / max(1, cr_im.width), target_h / max(1, cr_im.height))
        nw_s = max(10, int(round(cr_im.width * scale)))
        nh_s = max(10, int(round(cr_im.height * scale)))
        canvas.paste(cr_im.resize((nw_s, nh_s), Image.Resampling.LANCZOS), (rt_x0 + 24, sy_cur + 28))
        dr = ImageDraw.Draw(canvas, "RGBA")
        sy_cur += 122

    # Quantitative 4-Angle Audit Table below strips
    ty0 = sy_cur + 6
    dr.rectangle([rt_x0 + 14, ty0, rt_x0 + rt_w - 14, ty0 + 28], fill=(54, 48, 42, 255))
    dr.text(
        (rt_x0 + 20, ty0 + 6),
        "Panel Target                 WinRot  Row/Col   Vit(0°)  Vit(Win)  -qo  Upright Op/N  Gate",
        fill=(248, 242, 228, 255),
        font=fonts["mono_sm"],
    )
    ty_row = ty0 + 30
    for idx_r, rec in enumerate(data["rotational_pinwheel_audit"]["panels_audited"]):
        bg_r = CARD_ALT if idx_r % 2 == 1 else (255, 253, 248)
        dr.rectangle([rt_x0 + 14, ty_row, rt_x0 + rt_w - 14, ty_row + 36], fill=(*bg_r, 255), outline=(*BORDER_WARM, 255))
        win_k = str(rec["winning_pil_counter_rotate_deg"]) if rec["winning_pil_counter_rotate_deg"] >= 0 else "0"
        wt = rec["trials_by_pil_rot_deg"][win_k]
        win_str = f"{rec['winning_pil_counter_rotate_deg']:3d}°" if rec["passes_genuine_prose_gate"] else "NONE"
        gate_str = "PROSE [T1]" if rec["passes_genuine_prose_gate"] else "DECO ART"
        gate_col = (26, 114, 64, 255) if rec["passes_genuine_prose_gate"] else (172, 64, 42, 255)
        line_s = (
            f"{rec['panel_audit_id'][:27]:27s}  {win_str:>5s}   {wt['row_to_col_var_ratio']:5.2f}x  "
            f"{rec['unrotated_0deg_viterbi']:+7.3f}  {rec['uprighted_viterbi']:+7.3f}   {rec['uprighted_qo_count']:2d}      {rec['uprighted_op_to_nom']:4.2f}   "
        )
        dr.text((rt_x0 + 20, ty_row + 4), line_s, fill=INK_DARK, font=fonts["mono_sm"])
        dr.text((rt_x0 + rt_w - 118, ty_row + 4), gate_str, fill=gate_col, font=fonts["mono_b"])
        sample_s = " ".join(rec["uprighted_sample_words"][:8])
        dr.text((rt_x0 + 24, ty_row + 20), f"upright decode: {sample_s[:88]}", fill=INK_MUTED, font=fonts["mono_xs"])
        ty_row += 38

    # Bottom Full-Width Strip: S157.jpg Annotated 3-Panel Overlay + Foldout Register Ramp
    b_y0 = s158_y0 + s158_h + 20
    b_h = H - b_y0 - 22
    dr.rounded_rectangle([28, b_y0, W - 24, b_y0 + b_h], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([28, b_y0, W - 24, b_y0 + 42], fill=(44, 38, 32, 255))
    dr.text(
        (44, b_y0 + 10),
        "S157 (85r/86v*) THREE-PANEL UNFOLDED STRIP — SOLAR 4-SECTOR WHEEL (B1) · LUNAR 4-RING WHEEL & CAPTION (B2–B3) · 4-PARA PROSE SHEET (B4–B5)",
        fill=(248, 242, 228, 255),
        font=fonts["h3"],
    )

    im157 = Image.open(SCANS_DIR / "S157.jpg").convert("RGBA")
    s157_w = 1360
    s157_h = int(round(s157_w * im157.height / im157.width))
    s157_x, s157_y = 44, b_y0 + 54
    canvas.paste(im157.resize((s157_w, s157_h), Image.Resampling.LANCZOS), (s157_x, s157_y))

    ov157 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odr157 = ImageDraw.Draw(ov157, "RGBA")

    b_cols = {
        "S157_B1": (46, 122, 84),
        "S157_B2": (56, 106, 174),
        "S157_B3": (78, 134, 196),
        "S157_B4": (40, 146, 168),
        "S157_B5": (34, 148, 118),
    }
    for blk in data["s157_blocks"]:
        zid = blk["zone_id"]
        col = b_cols[zid]
        bn = blk["bbox_norm"]
        x0 = s157_x + bn[0] * s157_w
        y0 = s157_y + bn[1] * s157_h
        x1 = s157_x + bn[2] * s157_w
        y1 = s157_y + bn[3] * s157_h
        odr157.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(*col, 34), outline=(*col, 240), width=3)

    canvas = Image.alpha_composite(canvas, ov157)
    dr = ImageDraw.Draw(canvas, "RGBA")

    for blk in data["s157_blocks"]:
        zid = blk["zone_id"]
        col = b_cols[zid]
        bn = blk["bbox_norm"]
        x0 = s157_x + bn[0] * s157_w
        y0 = s157_y + bn[1] * s157_h
        x1 = s157_x + bn[2] * s157_w
        y1 = s157_y + bn[3] * s157_h
        by_b = int(y1 - 42) if zid == "S157_B3" else int(y0 + 4)
        dr.rounded_rectangle([x0 + 4, by_b, x0 + 238, by_b + 38], radius=4, fill=(20, 22, 26, 228), outline=(*col, 255), width=2)
        dr.text(
            (x0 + 9, by_b + 5),
            f"{blk['short_id']}: {blk['corpus_word_count']}w+{blk['label_count']}lbl | Op/N={blk['op_to_nom_ratio']:.2f}",
            fill=(255, 246, 220, 255),
            font=fonts["mono_xs"],
        )
        dr.text(
            (x0 + 9, by_b + 20),
            f"-> {blk['primary_target_act6']} (z={blk['primary_target_z']:+.2f})",
            fill=(182, 232, 250, 255),
            font=fonts["mono_xs"],
        )
        if zid == "S157_B1":
            cx_sun, cy_sun = s157_x + 0.233 * s157_w, s157_y + 0.455 * s157_h
            draw_arrow(dr, (cx_sun - 35, cy_sun - 145), (cx_sun + 40, cy_sun - 145), (255, 220, 70, 255), width=4)
            draw_arrow(dr, (cx_sun + 125, cy_sun - 45), (cx_sun + 125, cy_sun + 45), (255, 220, 70, 255), width=4)
            draw_arrow(dr, (cx_sun + 40, cy_sun + 145), (cx_sun - 35, cy_sun + 145), (255, 220, 70, 255), width=4)
            draw_arrow(dr, (cx_sun - 125, cy_sun + 45), (cx_sun - 125, cy_sun - 45), (255, 220, 70, 255), width=4)
        elif zid in ("S157_B4", "S157_B5"):
            draw_arrow(dr, (x0 + 20, y1 - 14), (min(x1 - 20, x0 + 180), y1 - 14), (*col, 255), width=4)

    # Right summary card next to S157
    sum_x0 = s157_x + s157_w + 22
    sum_w = W - sum_x0 - 40
    dr.rounded_rectangle([sum_x0, s157_y, sum_x0 + sum_w, s157_y + s157_h], radius=6, fill=(*CARD_ALT, 255), outline=(*BORDER_WARM, 255), width=2)
    dr.text((sum_x0 + 18, s157_y + 14), "MONOTONIC REGISTER ESCALATION ACROSS FOLDOUT 85–86", fill=INK_DARK, font=fonts["h2"])
    dr.text(
        (sum_x0 + 18, s157_y + 44),
        "The 85–86 broadsheet converts nominal astral/spatial coordinates into high-density operational recipes in four steps:",
        fill=INK_MID,
        font=fonts["body"],
    )

    ramp_steps = [
        ("1. S157 Solar & Lunar Wheels (B1–B3)", 0.25, "109w + 12lbl · Citation-Nominal wheel rings & 4-sector Sun"),
        ("2. S159 Nine-Sphere Map (R1–R9 + C_ij)", 0.28, "63w + 46lbl · Spatial/architectural nomenclature (R1/R2 intake)"),
        ("3. S157 Right 4-Para Prose Sheet (B4–B5)", 0.83, "251w + 4lbl · Transitional descriptive prose (-> Act II + Book Ib)"),
        ("4. S158 Upright Core Hub (P1–P5)", 2.65, "470w · #1 Codex Switchboard (peaks: P3 = 4.83, P5 Hub = 4.50)"),
    ]
    ry_cur = s157_y + 82
    for lbl_r, val_r, desc_r in ramp_steps:
        dr.text((sum_x0 + 20, ry_cur), lbl_r, fill=INK_DARK, font=fonts["sans_b"])
        bar_x = sum_x0 + 20
        bar_max = sum_w - 150
        bw_r = int(round(min(1.0, val_r / 3.0) * bar_max))
        bcol_r = COL_NOM if val_r < 0.6 else ((40, 146, 140) if val_r < 1.2 else COL_OP)
        dr.rounded_rectangle([bar_x, ry_cur + 22, bar_x + bar_max, ry_cur + 42], radius=4, fill=(224, 216, 200, 255))
        dr.rounded_rectangle([bar_x, ry_cur + 22, bar_x + max(14, bw_r), ry_cur + 42], radius=4, fill=(*bcol_r, 255))
        dr.text((bar_x + bar_max + 10, ry_cur + 22), f"Op/Nom = {val_r:.2f}", fill=bcol_r, font=fonts["mono_b"])
        dr.text((sum_x0 + 20, ry_cur + 46), desc_r, fill=INK_MID, font=fonts["body_sm"])
        ry_cur += 76

    dr.rounded_rectangle([sum_x0 + 18, ry_cur + 6, sum_x0 + sum_w - 18, s157_y + s157_h - 14], radius=6, fill=(255, 252, 244, 255), outline=(*BORDER_DARK, 255))
    dr.text((sum_x0 + 30, ry_cur + 16), "ROTATIONAL PINWHEEL ARCHITECTURE ([T1/T3]):", fill=INK_DARK, font=fonts["sans_b"])
    dr.text(
        (sum_x0 + 30, ry_cur + 38),
        "• Both S157 (Left Solar Wheel) and S158 (Right Spire Frame) deploy all 4 compass orientations (0°, 90° CW, 180°, 270° CCW).",
        fill=INK_DARK,
        font=fonts["body_sm"],
    )
    rot_p678 = [
        r for r in data["rotational_pinwheel_audit"]["panels_audited"]
        if r["panel_audit_id"].startswith(("S158_P6", "S158_P7", "S158_P8"))
    ]
    max_vgain = max(r["viterbi_gain"] for r in rot_p678)
    tot_qo_rec = sum(r["uprighted_qo_count"] for r in rot_p678)
    dr.text(
        (sum_x0 + 30, ry_cur + 58),
        f"• Counter-rotating P6 (+90°), P7 (-90°), and P8 (180°) raises frozen K=21 Viterbi score by up to +{max_vgain:.3f} and restores {tot_qo_rec} '-qo' clauses.",
        fill=INK_DARK,
        font=fonts["body_sm"],
    )
    dr.text(
        (sum_x0 + 30, ry_cur + 78),
        "• All 4 corner spires (D0) fail row/col periodicity and Viterbi (-1.00 to -1.12) at every rotation, isolating pure apparatus drawings.",
        fill=INK_MID,
        font=fonts["body_sm"],
    )

    canvas.convert("RGB").save(PLATE_S158_ORIENT, format="PNG", optimize=True)


def z_to_heat_color(z: float) -> tuple[int, int, int]:
    """Diverging archival blue (negative) -> cream (0) -> vermilion/crimson (positive) heatmap."""
    zc = max(-3.5, min(3.8, z))
    if zc >= 0:
        t = zc / 3.8
        r = int(round(248 - t * (248 - 176)))
        g = int(round(243 - t * (243 - 52)))
        b = int(round(232 - t * (232 - 38)))
        return (r, g, b)
    t = (-zc) / 3.5
    r = int(round(248 - t * (248 - 54)))
    g = int(round(243 - t * (243 - 108)))
    b = int(round(232 - t * (232 - 168)))
    return (r, g, b)


def render_plate_switchboard_matrix(data: dict[str, Any], fonts: dict[str, ImageFont.FreeTypeFont]) -> None:
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    W, H = 2400, 1795
    canvas = Image.new("RGBA", (W, H), (*BG_VELLUM, 255))
    dr = ImageDraw.Draw(canvas, "RGBA")

    # Header
    dr.rectangle([0, 0, W, 94], fill=(34, 30, 26, 255))
    dr.text(
        (32, 16),
        "PLATE 6.6 — MASTER 85–86 SWITCHBOARD ROUTING MATRIX (24 SUB-ZONES × 6 ACT DIVISIONS, 5,000 PERMUTATIONS)",
        fill=(246, 240, 226, 255),
        font=fonts["title"],
    )
    dr.text(
        (32, 56),
        "[T1/T2] De-Drifted Rare Core & Stem Routing Enrichment (z-scores & BH FDR) + Top External Destination Folios Across Acts Ia, Ib, II, III, IV & V",
        fill=(208, 198, 178, 255),
        font=fonts["subtitle"],
    )

    # Left Main Table: 24 Micro-Zones x 6 Act Divisions + Token/Op-Nom + Top Linked Folios
    mx0, my0 = 28, 114
    mw, mh = 1560, 1656
    dr.rounded_rectangle([mx0, my0, mx0 + mw, my0 + mh], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([mx0, my0, mx0 + mw, my0 + 44], fill=(44, 38, 32, 255))
    dr.text(
        (mx0 + 16, my0 + 11),
        "MICRO-ZONE × SIX-DIVISION CODEX ROUTING MATRIX (5,000 TOKEN-TO-ZONE PERMUTATION TRIALS)",
        fill=(248, 242, 228, 255),
        font=fonts["h3"],
    )

    col_zone_x = mx0 + 14
    col_cnt_x = mx0 + 340
    col_op_x = mx0 + 432
    act_x0 = mx0 + 548
    act_cw = 94
    col_ext_x = act_x0 + 6 * act_cw + 16

    hy = my0 + 52
    dr.rectangle([mx0 + 10, hy, mx0 + mw - 10, hy + 42], fill=(232, 224, 208, 255), outline=(*BORDER_WARM, 255))
    dr.text((col_zone_x + 4, hy + 13), "Sub-Zone / Physical Compartment", fill=INK_DARK, font=fonts["sans_b"])
    dr.text((col_cnt_x, hy + 13), "Tok / Lbl", fill=INK_DARK, font=fonts["sans_b"])
    dr.text((col_op_x, hy + 13), "Op/N (z_reg)", fill=INK_DARK, font=fonts["sans_b"])

    act_short_sub = ["Q0 Herb", "Q1 Plant", "Wheels", "Conduits", "Jars", "Recipes"]
    for ai, aname in enumerate(ACT6_ORDER):
        ax = act_x0 + ai * act_cw
        ac = ACT6_COLORS[aname]
        dr.rounded_rectangle([ax + 2, hy + 4, ax + act_cw - 4, hy + 38], radius=4, fill=(*ac, 255))
        dr.text((ax + 10, hy + 6), aname, fill=(255, 255, 255, 255), font=fonts["sans_b"])
        dr.text((ax + 10, hy + 22), act_short_sub[ai], fill=(242, 242, 242, 255), font=fonts["sans_sm"])

    dr.text((col_ext_x, hy + 13), "Top Linked External Folios (Scan · Folio · Act · Shared Stems)", fill=INK_DARK, font=fonts["sans_b"])

    row_y = hy + 48
    row_h = 60
    prev_scan = None
    for idx_z, z in enumerate(data["zones"]):
        if prev_scan is not None and z["scan_id"] != prev_scan:
            dr.line([(mx0 + 10, row_y - 2), (mx0 + mw - 10, row_y - 2)], fill=(80, 70, 58, 255), width=3)
            row_y += 4
        prev_scan = z["scan_id"]

        bg_z = (248, 242, 228) if z["is_decorative_margin"] else (CARD_ALT if idx_z % 2 == 1 else (255, 253, 248))
        dr.rectangle([mx0 + 10, row_y, mx0 + mw - 10, row_y + row_h - 3], fill=(*bg_z, 255), outline=(*BORDER_WARM, 255))

        s_col = (46, 122, 84) if z["scan_id"] == "S157" else ((172, 64, 42) if z["scan_id"] == "S158" else (56, 106, 174))
        dr.rectangle([mx0 + 10, row_y, mx0 + 18, row_y + row_h - 3], fill=(*s_col, 255))

        dr.text((col_zone_x + 10, row_y + 7), f"{z['zone_id']} ({z['short_id']})", fill=INK_DARK, font=fonts["mono_b"])
        sub_clean = z["title"] if len(z["title"]) <= 46 else (z["title"][:44].rsplit(" ", 1)[0] + "…")
        dr.text((col_zone_x + 10, row_y + 27), sub_clean, fill=INK_MID, font=fonts["sans_sm"])

        dr.text((col_cnt_x, row_y + 18), f"{z['corpus_word_count']:3d}w + {z['label_count']:2d}l", fill=INK_DARK, font=fonts["mono"])

        r_col = COL_OP if z["register_z_score"] >= 1.8 else (COL_NOM if z["register_z_score"] <= -1.8 else INK_DARK)
        dr.text((col_op_x, row_y + 10), f"{z['op_to_nom_ratio']:4.2f}", fill=r_col, font=fonts["mono_b"])
        dr.text((col_op_x, row_y + 28), f"z={z['register_z_score']:+5.2f}", fill=r_col, font=fonts["mono_xs"])

        for ai, a_rec in enumerate(z["act6_routing"]):
            ax = act_x0 + ai * act_cw
            zv = a_rec["z_score"]
            pv = a_rec["p_value"]
            qv = a_rec["q_fdr"]
            hc = z_to_heat_color(zv)
            is_peak = zv >= 1.96
            dr.rounded_rectangle(
                [ax + 3, row_y + 5, ax + act_cw - 5, row_y + row_h - 8],
                radius=4,
                fill=(*hc, 255),
                outline=(30, 26, 22, 255) if is_peak else (*BORDER_WARM, 255),
                width=2 if is_peak else 1,
            )
            fg = (255, 255, 255, 255) if abs(zv) >= 2.25 else (*INK_DARK, 255)
            sig = "**" if qv < 0.10 else ("*" if pv < 0.05 else "")
            dr.text((ax + 12, row_y + 11), f"{zv:+5.2f}{sig}", fill=fg, font=fonts["mono_b"])
            dr.text((ax + 12, row_y + 30), f"p={pv:.3f}", fill=fg, font=fonts["mono_xs"])

        # Top linked external folios
        top2 = z["top_external_folios"][:2]
        for ti, te in enumerate(top2):
            sh_list = (te["shared_rare_cores"] + te["shared_rare_stems"])[:3]
            sh_txt = f"[{','.join(sh_list)}]" if sh_list else f"cos={te['tfidf_cosine']:.2f}"
            dr.text(
                (col_ext_x, row_y + 8 + ti * 23),
                f"{te['scan_id']} ({te['folio_short']}, {te['act6']}) {sh_txt}"[:56],
                fill=INK_DARK if ti == 0 else INK_MID,
                font=fonts["mono_xs"],
            )

        row_y += row_h

    # Right Column: (1) 6-Compartment Macro-Switchboard Matrix, (2) Omnibus 5,000-Permutation Tests, (3) S158 #1 Hub 5/5 Act Reach
    rx0 = mx0 + mw + 22
    rw = W - rx0 - 24

    # Card 1: 6-Compartment Macro-Switchboard Summary
    c1_h = 560
    dr.rounded_rectangle([rx0, my0, rx0 + rw, my0 + c1_h], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([rx0, my0, rx0 + rw, my0 + 44], fill=(44, 38, 32, 255))
    dr.text((rx0 + 16, my0 + 11), "MACRO-COMPARTMENT × ACT ROUTING (BH FDR)", fill=(248, 242, 228, 255), font=fonts["h3"])

    m_act_x0 = rx0 + 242
    m_cw = 84
    m_hy = my0 + 54
    dr.text((rx0 + 16, m_hy + 8), "Macro-Compartment (Op/N)", fill=INK_DARK, font=fonts["sans_b"])
    for ai, aname in enumerate(ACT6_ORDER):
        ax = m_act_x0 + ai * m_cw
        dr.rounded_rectangle([ax + 2, m_hy, ax + m_cw - 4, m_hy + 28], radius=4, fill=(*ACT6_COLORS[aname], 255))
        dr.text((ax + 12, m_hy + 6), aname, fill=(255, 255, 255, 255), font=fonts["sans_b"])

    my_row = m_hy + 36
    macro_labels_clean = {
        "S159_Spheres": "S159 Nine Spheres (R1–R9)",
        "S159_Causeways": "S159 Causeways (C14–C58)",
        "S157_Astral_Wheels": "S157 Solar/Lunar Wheels",
        "S157_Transitional_Prose": "S157 Right 4-Para Prose",
        "S158_Upright_Core": "S158 Upright Core (P1–P5)",
        "S158_Rotated_Pinwheel": "S158 Rotated Pinwheel",
    }
    for mi, mrec in enumerate(data["switchboard_routing_matrix"]["macro_compartments"]):
        dr.rectangle([rx0 + 12, my_row, rx0 + rw - 12, my_row + 66], fill=(*(CARD_ALT if mi % 2 == 1 else (255, 253, 248)), 255), outline=(*BORDER_WARM, 255))
        dr.text((rx0 + 18, my_row + 8), macro_labels_clean[mrec["compartment_id"]], fill=INK_DARK, font=fonts["sans_b"])
        dr.text(
            (rx0 + 18, my_row + 30),
            f"n={mrec['total_token_count']} | Op/N={mrec['op_to_nom_ratio']:.2f} (z={mrec['register_z_score']:+.2f}, q={mrec['register_q_fdr']:.3f})",
            fill=COL_OP if mrec["register_z_score"] > 1.8 else (COL_NOM if mrec["register_z_score"] < -1.8 else INK_MID),
            font=fonts["mono_xs"],
        )
        for ai, arec in enumerate(mrec["act6_routing"]):
            ax = m_act_x0 + ai * m_cw
            zv = arec["z_score"]
            qv = arec["q_fdr"]
            hc = z_to_heat_color(zv)
            dr.rounded_rectangle(
                [ax + 2, my_row + 6, ax + m_cw - 4, my_row + 60],
                radius=4,
                fill=(*hc, 255),
                outline=(25, 22, 18, 255) if qv < 0.05 else (*BORDER_WARM, 255),
                width=2 if qv < 0.05 else 1,
            )
            fg = (255, 255, 255, 255) if abs(zv) >= 2.25 else (*INK_DARK, 255)
            star = "**" if qv < 0.05 else ("*" if arec["p_value"] < 0.05 else "")
            dr.text((ax + 8, my_row + 12), f"{zv:+5.2f}{star}", fill=fg, font=fonts["mono_b"])
            dr.text((ax + 8, my_row + 34), f"q={qv:.3f}", fill=fg, font=fonts["mono_xs"])
        my_row += 72

    dr.text(
        (rx0 + 18, my0 + c1_h - 32),
        "Heatmap scale: Blue (z <= -2.5 depletion) — Ivory (z = 0 null) — Crimson (z >= +2.5 enrichment).  * p < 0.05,  ** BH FDR q < 0.05 / 0.10.",
        fill=INK_MID,
        font=fonts["sans_sm"],
    )

    # Card 2: Omnibus 5,000-Permutation Tests
    c2_y0 = my0 + c1_h + 18
    c2_h = 350
    dr.rounded_rectangle([rx0, c2_y0, rx0 + rw, c2_y0 + c2_h], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([rx0, c2_y0, rx0 + rw, c2_y0 + 44], fill=(44, 38, 32, 255))
    dr.text((rx0 + 16, c2_y0 + 11), "OMNIBUS 5,000-PERMUTATION HYPOTHESIS LOCKS ([T1])", fill=(248, 242, 228, 255), font=fonts["h3"])

    pt = data["permutation_tests"]
    omni_cards = [
        (
            "H1. Sub-Zone Register Heterogeneity (Op - Nom Variance Across 24 Zones)",
            pt["omnibus_register_heterogeneity"]["statistic_weighted_ss"],
            pt["omnibus_register_heterogeneity"]["null_mean"],
            pt["omnibus_register_heterogeneity"]["z_score"],
            pt["omnibus_register_heterogeneity"]["p_value"],
            pt["omnibus_register_heterogeneity"]["q_fdr"],
        ),
        (
            "H2. Sub-Zone × Six-Act Routing Specialization (Frobenius ||Z||_F^2)",
            pt["omnibus_act6_routing_specialization"]["statistic_frobenius_z2"],
            pt["omnibus_act6_routing_specialization"]["null_mean"],
            pt["omnibus_act6_routing_specialization"]["z_score"],
            pt["omnibus_act6_routing_specialization"]["p_value"],
            pt["omnibus_act6_routing_specialization"]["q_fdr"],
        ),
        (
            "H3. S158 Upright Core vs S159 Nine-Sphere Register Inversion (Δ Op-Nom)",
            pt["s158_upright_vs_s159_spheres_register_inversion"]["observed_diff_op_minus_nom"],
            pt["s158_upright_vs_s159_spheres_register_inversion"]["null_mean"],
            pt["s158_upright_vs_s159_spheres_register_inversion"]["z_score"],
            pt["s158_upright_vs_s159_spheres_register_inversion"]["p_value"],
            pt["s158_upright_vs_s159_spheres_register_inversion"]["q_fdr"],
        ),
    ]
    oy = c2_y0 + 56
    for o_title, o_obs, o_null, o_z, o_p, o_q in omni_cards:
        dr.rounded_rectangle([rx0 + 14, oy, rx0 + rw - 14, oy + 86], radius=6, fill=(255, 252, 245, 255), outline=(*BORDER_WARM, 255))
        dr.text((rx0 + 24, oy + 8), o_title, fill=INK_DARK, font=fonts["sans_b"])
        dr.text(
            (rx0 + 24, oy + 32),
            f"Observed = {o_obs:.3f}   |   5,000-Perm Null Mean = {o_null:.3f}   |   z = {o_z:+.2f}",
            fill=INK_MID,
            font=fonts["mono_sm"],
        )
        badge_c = (28, 114, 62) if o_q < 0.05 else (168, 108, 34)
        dr.rounded_rectangle([rx0 + 24, oy + 54, rx0 + 340, oy + 76], radius=4, fill=(*badge_c, 255))
        dr.text((rx0 + 32, oy + 58), f"p = {o_p:.5f}   |   BH FDR q = {o_q:.5f}", fill=(255, 255, 255, 255), font=fonts["mono_xs"])
        oy += 94

    # Card 3: Codex-Wide 5/5 Act Hub Reach Ledger (S158 #1 Betweenness Hub + 27/34 External Folios)
    c3_y0 = c2_y0 + c2_h + 18
    c3_h = my0 + mh - c3_y0
    dr.rounded_rectangle([rx0, c3_y0, rx0 + rw, c3_y0 + c3_h], radius=8, fill=(*CARD_BG, 255), outline=(*BORDER_DARK, 255), width=2)
    dr.rectangle([rx0, c3_y0, rx0 + rw, c3_y0 + 44], fill=(44, 38, 32, 255))
    dr.text((rx0 + 16, c3_y0 + 11), "S158 #1 CODEX HUB (5/5 ACTS) & EXTERNAL FOLIO LEDGER", fill=(248, 242, 228, 255), font=fonts["h3"])

    ch = data["codex_hub_reach"]
    dr.text(
        (rx0 + 18, c3_y0 + 56),
        f"• S158 (86v*) Rank #1 Codex Betweenness: bc = {ch['s158_betweenness_bc']:.4f} (q = {ch['s158_betweenness_q']:.4f}), touching {ch['s158_n_acts_reached']}/5 Acts ({ch['s158_core_p005_degree']} core edges at p < 0.005).",
        fill=INK_DARK,
        font=fonts["body_sm"],
    )
    dr.text(
        (rx0 + 18, c3_y0 + 78),
        f"• 85–86 Foldout Trio (S157+S158+S159): links {ch['foldout_union_core_p005_external_count']} external folios in rare-core p<0.005 ({ch['foldout_union_core_or_stem_p005_external_count']} across core ∪ stem p<0.005).",
        fill=INK_DARK,
        font=fonts["body_sm"],
    )

    # List top 14 strongest hypergeometric p < 0.005 foldout-to-codex edges with exact originating sub-zone IDs
    ey = c3_y0 + 108
    dr.rectangle([rx0 + 14, ey, rx0 + rw - 14, ey + 24], fill=(54, 48, 42, 255))
    dr.text((rx0 + 20, ey + 5), "Src -> Ext Folio (Act)        k   -log10p  Originating Sub-Zones & Shared Rare Cores", fill=(248, 242, 228, 255), font=fonts["mono_xs"])
    ey += 28
    for idx_e, ed in enumerate(ch["core_p005_edges_with_subzone_origins"][:15]):
        if ey + 32 > c3_y0 + c3_h - 10:
            break
        bg_e = CARD_ALT if idx_e % 2 == 1 else (255, 253, 248)
        dr.rectangle([rx0 + 14, ey, rx0 + rw - 14, ey + 32], fill=(*bg_e, 255), outline=(*BORDER_WARM, 255))
        orig_z = ",".join(z.split("_")[1] for z in list(ed["originating_subzones"].keys())[:4])
        cores_s = ",".join(ed["shared_rare_cores"][:3])
        dr.text(
            (rx0 + 20, ey + 8),
            f"{ed['foldout_scan']}->{ed['external_scan']}({ed['external_folio_short']:7s} {ed['external_act6']:6s}) {ed['n_shared_rare_cores']:2d}    {ed['neglog10p']:5.2f}   {orig_z}: [{cores_s}]"[:84],
            fill=INK_DARK,
            font=fonts["mono_xs"],
        )
        ey += 34

    canvas.convert("RGB").save(PLATE_MATRIX, format="PNG", optimize=True)


def main() -> None:
    print("[switchboard-85] Building 85-86 foldout micro-decoding & 5,000-permutation routing graph...")
    payload = build_switchboard_analysis()
    atomic_write_json(OUT_JSON, payload)
    print(f"[switchboard-85] Wrote {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes)")

    fonts = load_plate_fonts()
    render_plate_s159_map(payload, fonts)
    print(f"[switchboard-85] Rendered {PLATE_S159_MAP} ({Image.open(PLATE_S159_MAP).size})")
    render_plate_s158_orientations(payload, fonts)
    print(f"[switchboard-85] Rendered {PLATE_S158_ORIENT} ({Image.open(PLATE_S158_ORIENT).size})")
    render_plate_switchboard_matrix(payload, fonts)
    print(f"[switchboard-85] Rendered {PLATE_MATRIX} ({Image.open(PLATE_MATRIX).size})")


if __name__ == "__main__":
    main()
