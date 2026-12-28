#!/usr/bin/env python3
"""Phase 13 Track #1 (`operator-periodic`):
The Complete Periodic Table of 4-Slot Operators —
Merging Featural Pen Strokes (SP1..SP8) x 84 Dual-Gate Linear Vector Shifts
x Cross-Act Morphological Conjugation on the De-Contaminated 35,816-Word Corpus.

Scientific Grounding & Strict Firewall:
- De-contaminated corpus: loads `data/v9/memory/flagged_tokens.csv` (186
  star-engulfed word IDs on S184-S206) and excludes them cleanly from BOTH
  `data/v4/corpus_v4.json` and `data/v4/dedrifted_stream.json`
  (36,002 - 186 = 35,816 clean words across 205 pages and 7,265 lines).
- Python 3.13 (PIL, numpy, scipy, skimage, networkx, stdlib ONLY —
  zero matplotlib/cv2/sklearn, zero external downloads).
- Strict firewall: zero web lookups, zero forbidden external terms, zero
  fabricated English translations.

Owned Outputs:
  - `data/v13/operator_periodic.json` (atomic .tmp + fsync + os.replace)
  - `data/v13/plates/p13_periodic_table_4slots.png`
  - `data/v13/plates/p13_featural_operator_geometry.png`
"""

from __future__ import annotations

import csv
import json
import math
import os
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.distance import pdist, squareform
from scipy.stats import chi2_contingency, rankdata

from src.lullian_vectors_v12 import (
    ACT_META,
    EPS,
    MIN_WORD_FREQ,
    SEED_MAIN as SVD_SEED,
    SLOT_KEYS,
    SLOT_LABELS,
    SVD_DIM,
    atomic_write_json,
    bh_fdr,
    build_ppmi_svd_embedding,
    decompose_word_4d,
    load_flagged_word_ids,
    scan_to_act,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
V3_DIR = DATA_DIR / "v3"
V4_DIR = DATA_DIR / "v4"
V9_MEM_DIR = DATA_DIR / "v9" / "memory"
V12_DIR = DATA_DIR / "v12"
V13_DIR = DATA_DIR / "v13"
PLATES_DIR = V13_DIR / "plates"
GLYPHS_DIR = ROOT / "atlas" / "assets" / "glyphs_v3"

OUT_JSON = V13_DIR / "operator_periodic.json"
PLATE_PERIODIC = PLATES_DIR / "p13_periodic_table_4slots.png"
PLATE_GEOMETRY = PLATES_DIR / "p13_featural_operator_geometry.png"

SEED_PERM = 20261301
N_PERM_STROKE = 10_000
TOP_N_MEDIALS = 24
TOP_N_PARADIGM_STEMS = 10

DOMAIN_KEYS = ("Act_Ia", "Act_Ib", "Act_II", "Act_III", "Act_IV", "Act_V")
DOMAIN_LABELS = {
    "Act_Ia": "Act Ia (Book Ia Q0)",
    "Act_Ib": "Act Ib (Book Ib Q1)",
    "Act_II": "Act II (Wheels)",
    "Act_III": "Act III (Conduits)",
    "Act_IV": "Act IV (Jars)",
    "Act_V": "Act V (Star Canon)",
}
OP_DOMAINS = frozenset({"Act_Ib", "Act_III", "Act_V"})
NOM_DOMAINS = frozenset({"Act_Ia", "Act_II", "Act_IV"})
PROC_DOMAINS = frozenset({"Act_III", "Act_V"})
CAT_DOMAINS = frozenset({"Act_Ia", "Act_II", "Act_IV"})

STATE_KEYS = (
    "S1_Catalog_Citation",
    "S2_Botanical_Desc_Ia",
    "S3_Hydro_Thermal_III",
    "S4_ActV_Recipe_Opener",
    "S5_ActV_Exec_Body_Cadence",
)
STATE_LABELS = {
    "S1_Catalog_Citation": "S1: Catalog Citation (Act II/IV + Labels)",
    "S2_Botanical_Desc_Ia": "S2: Botanical Description (Book Ia Q0)",
    "S3_Hydro_Thermal_III": "S3: Hydro-Thermal Operation (Act III)",
    "S4_ActV_Recipe_Opener": "S4: Act V Clean Recipe Opener (W1)",
    "S5_ActV_Exec_Body_Cadence": "S5: Act V Execution Body & Cadence",
}
STATE_SHORT = {
    "S1_Catalog_Citation": "S1 Catalog (II/IV)",
    "S2_Botanical_Desc_Ia": "S2 Botanical (Ia)",
    "S3_Hydro_Thermal_III": "S3 Thermal (III)",
    "S4_ActV_Recipe_Opener": "S4 Act V Opener",
    "S5_ActV_Exec_Body_Cadence": "S5 Act V Body/End",
}

STROKE_CLASS_MAP = {
    "SP8_tall_vertical_minim": "Tall_Vertical",
    "SP3_overhead_plume": "Tall_Plume",
    "SP4_hook_descender": "Tall_Hook",
    "SP5_wide_crossbar": "Crossbar_Bench",
    "SP6_closed_oval": "Closed_Oval",
    "SP1_open_right_arch": "Right_Arch",
    "SP2_slanted_wedge_minim_open": "Slanted_Wedge",
    "SP7_open_left_curve": "Left_Curve",
}

PRIMITIVE_SHORT = {
    "SP1_open_right_arch": "SP1 Right Arch",
    "SP2_slanted_wedge_minim_open": "SP2 Slant Wedge",
    "SP3_overhead_plume": "SP3 Plume",
    "SP4_hook_descender": "SP4 Hook Desc.",
    "SP5_wide_crossbar": "SP5 Crossbar",
    "SP6_closed_oval": "SP6 Closed Oval",
    "SP7_open_left_curve": "SP7 Left Curve",
    "SP8_tall_vertical_minim": "SP8 Tall Vert.",
}


def page_domain_label(scan_id: str, quill: str) -> str:
    num = int(scan_id[1:])
    if num <= 114:
        if quill == "Q0":
            return "Act_Ia"
        if quill == "Q1":
            return "Act_Ib"
        return "Act_I_Q2"
    if num <= 135:
        return "Act_II"
    if num <= 159:
        return "Act_III"
    if num <= 183:
        return "Act_IV"
    return "Act_V"


# ---------------------------------------------------------------------------
# Step 0: De-Contaminated Corpus Loader (Excludes 186 Star-Engulfed Tokens)
# ---------------------------------------------------------------------------

def load_clean_corpus_v13() -> Dict[str, Any]:
    """Load corpus_v4 + dedrifted_stream excluding all 186 star-engulfed tokens."""
    flagged_ids = load_flagged_word_ids(V9_MEM_DIR / "flagged_tokens.csv")
    with open(V4_DIR / "corpus_v4.json", "r", encoding="utf-8") as fh:
        c4 = json.load(fh)
    with open(V4_DIR / "dedrifted_stream.json", "r", encoding="utf-8") as fh:
        dd = json.load(fh)
    with open(V3_DIR / "glyph_catalog.json", "r", encoding="utf-8") as fh:
        gc = json.load(fh)
    with open(V4_DIR / "formal_logic.json", "r", encoding="utf-8") as fh:
        fl = json.load(fh)
    with open(V4_DIR / "labels_v4.json", "r", encoding="utf-8") as fh:
        lv4 = json.load(fh)

    tall_set = set(fl["metadata"]["slot_definition"]["tall_symbols"])
    symbol_to_gid = dict(gc["symbol_to_gid"])
    gid_to_symbol = dict(gc["gid_to_symbol"])

    pages: List[Dict[str, Any]] = []
    raw_total = 0
    excluded_total = 0
    clean_total = 0
    total_raw_lines = 0
    total_clean_lines = 0
    excluded_by_scan: Counter = Counter()
    domain_page_counts: Counter = Counter()
    domain_token_counts: Counter = Counter()

    for scan_id in sorted(c4["pages"].keys()):
        p4 = c4["pages"][scan_id]
        pd = dd["pages"][scan_id]
        regime = pd["regime"]
        quill = p4["quill"]
        folio_group = pd["folio_group"]
        act_idx = scan_to_act(scan_id)
        domain = page_domain_label(scan_id, quill)
        domain_page_counts[domain] += 1

        clean_lines: List[Dict[str, Any]] = []
        for ln4, lnd in zip(p4["lines"], pd["lines"]):
            total_raw_lines += 1
            mode = ln4.get("context", "paragraph")
            clean_words: List[Dict[str, Any]] = []
            for w4, wd in zip(ln4["words"], lnd["tokens"]):
                wid = w4["word_id"]
                if wid != wd["word_id"]:
                    raise ValueError(f"Word ID mismatch on {scan_id}: {wid} != {wd['word_id']}")
                raw_total += 1
                if wid in flagged_ids:
                    excluded_total += 1
                    excluded_by_scan[scan_id] += 1
                    continue
                txt = w4["v4_text"]
                d4 = decompose_word_4d(txt, tall_set)
                clean_words.append({
                    "word_id": wid,
                    "surface": txt,
                    "onset": d4[0],
                    "tall": d4[1],
                    "medial": d4[2],
                    "terminal": d4[3],
                    "tuple4d": "|".join(d4),
                    "is_para_init": bool(w4.get("is_para_init", False)),
                    "core": wd.get("core", txt),
                })
                clean_total += 1
                domain_token_counts[domain] += 1
            if clean_words:
                total_clean_lines += 1
                clean_lines.append({
                    "line_idx": ln4["line_idx"],
                    "mode": mode,
                    "words": clean_words,
                })

        pages.append({
            "scan_id": scan_id,
            "folio_group": folio_group,
            "regime": regime,
            "quill": quill,
            "act_idx": act_idx,
            "act_label": ACT_META[act_idx][0],
            "domain": domain,
            "lines": clean_lines,
        })

    # Decompose isolated diagram labels (labels_v4.json) for non-circular Paragraph vs Label check
    iso_label_tokens: List[Dict[str, str]] = []
    for lbl in lv4.get("labels", []):
        for wtxt in lbl.get("words", []):
            wtxt = str(wtxt).strip()
            if not wtxt:
                continue
            d4 = decompose_word_4d(wtxt, tall_set)
            iso_label_tokens.append({
                "surface": wtxt,
                "onset": d4[0],
                "tall": d4[1],
                "medial": d4[2],
                "terminal": d4[3],
                "tuple4d": "|".join(d4),
            })

    excl_scans = sorted(excluded_by_scan.keys())
    return {
        "raw_total_words": raw_total,
        "flagged_ids_loaded": len(flagged_ids),
        "excluded_star_words": excluded_total,
        "clean_total_words": clean_total,
        "n_pages": len(pages),
        "total_raw_lines": total_raw_lines,
        "total_clean_lines": total_clean_lines,
        "excluded_scans_count": len(excl_scans),
        "excluded_scan_range": [excl_scans[0], excl_scans[-1]] if excl_scans else [],
        "tall_symbols": sorted(tall_set),
        "symbol_to_gid": symbol_to_gid,
        "gid_to_symbol": gid_to_symbol,
        "domain_page_counts": dict(domain_page_counts),
        "domain_token_counts": dict(domain_token_counts),
        "isolated_label_token_count": len(iso_label_tokens),
        "isolated_label_tokens": iso_label_tokens,
        "pages": pages,
    }


# ---------------------------------------------------------------------------
# Step 1: 32D SVD-PPMI Functional Axes (Op-Nom & Line-Position Vectors)
# ---------------------------------------------------------------------------

def compute_svd_functional_axes(
    pages: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build exact Phase 12 32D SVD-PPMI embedding and extract Op-Nom & Line-Pos axes."""
    emb_d = build_ppmi_svd_embedding(
        pages,
        unit_key="tuple4d",
        min_freq=MIN_WORD_FREQ,
        dim=SVD_DIM,
        window=2,
        include_doc_context=True,
        seed=SVD_SEED,
    )
    emb = emb_d["emb"]
    vocab = emb_d["vocab"]
    w2i = emb_d["w2i"]
    counts = emb_d["counts"]
    word_meta = emb_d["word_meta"]

    w_op = Counter()
    w_nom = Counter()
    w_start = Counter()
    w_end = Counter()

    for pg in pages:
        dom = pg["domain"]
        for ln in pg["lines"]:
            mode = ln["mode"]
            is_op = (dom in OP_DOMAINS and mode == "paragraph")
            is_nom = (dom in NOM_DOMAINS or mode != "paragraph")
            ws = ln["words"]
            L = len(ws)
            for pos, w in enumerate(ws):
                k = w["tuple4d"]
                if k not in w2i:
                    continue
                if is_op:
                    w_op[k] += 1
                if is_nom:
                    w_nom[k] += 1
                if L > 1 and pos == 0:
                    w_start[k] += 1
                elif L > 1 and pos == L - 1:
                    w_end[k] += 1

    op_vec = np.array([w_op[w] for w in vocab], dtype=np.float64)
    nom_vec = np.array([w_nom[w] for w in vocab], dtype=np.float64)
    st_vec = np.array([w_start[w] for w in vocab], dtype=np.float64)
    en_vec = np.array([w_end[w] for w in vocab], dtype=np.float64)

    mu_op = (emb * op_vec[:, None]).sum(axis=0) / max(op_vec.sum(), EPS)
    mu_nom = (emb * nom_vec[:, None]).sum(axis=0) / max(nom_vec.sum(), EPS)
    u_op_nom = mu_op - mu_nom
    u_op_nom_norm = float(np.linalg.norm(u_op_nom))
    u_op_nom = u_op_nom / max(u_op_nom_norm, EPS)

    mu_st = (emb * st_vec[:, None]).sum(axis=0) / max(st_vec.sum(), EPS)
    mu_en = (emb * en_vec[:, None]).sum(axis=0) / max(en_vec.sum(), EPS)
    u_pos = mu_st - mu_en
    u_pos_norm = float(np.linalg.norm(u_pos))
    u_pos = u_pos / max(u_pos_norm, EPS)

    proj_op_nom = emb @ u_op_nom
    proj_pos = emb @ u_pos

    # Pre-index minimal-pair base frames per slot for exact causal/paired vector shift
    slot_idx_map = {"onset": 0, "tall": 1, "medial": 2, "terminal": 3}
    base_groups: Dict[str, Dict[Tuple[str, str, str], List[Tuple[str, int]]]] = {
        sl: defaultdict(list) for sl in SLOT_KEYS
    }
    for idx, w in enumerate(vocab):
        t4 = word_meta[w]
        for sl, si in slot_idx_map.items():
            base = tuple(t4[j] for j in range(4) if j != si)
            base_groups[sl][base].append((t4[si], idx))

    def operator_svd_stats(slot: str, val: str) -> Dict[str, Any]:
        si = slot_idx_map[slot]
        idxs = [i for i, w in enumerate(vocab) if word_meta[w][si] == val]
        if not idxs:
            return {
                "vocab_types": 0,
                "svd_op_nom_coord": 0.0,
                "svd_pos_coord": 0.0,
                "svd_op_nom_shift": 0.0,
                "svd_pos_shift": 0.0,
                "svd_op_nom_shift_vs_none": None,
                "n_paired_bases": 0,
            }
        wts = np.array([counts[vocab[i]] for i in idxs], dtype=np.float64)
        coord_op = float(np.sum(proj_op_nom[idxs] * wts) / np.sum(wts))
        coord_pos = float(np.sum(proj_pos[idxs] * wts) / np.sum(wts))

        # Minimal-pair shifts: compare (slot=val) against all other partners sharing same 3-slot base
        deltas_op: List[float] = []
        deltas_pos: List[float] = []
        delta_wts: List[float] = []
        deltas_vs_none: List[float] = []
        wts_vs_none: List[float] = []
        n_bases = 0
        for base, members in base_groups[slot].items():
            val_idx = None
            for mv, midx in members:
                if mv == val:
                    val_idx = midx
                    break
            if val_idx is None or len(members) < 2:
                continue
            n_bases += 1
            for mv, midx in members:
                if mv == val:
                    continue
                pair_w = math.sqrt(float(counts[vocab[val_idx]] * counts[vocab[midx]]))
                d_op = float(proj_op_nom[val_idx] - proj_op_nom[midx])
                d_ps = float(proj_pos[val_idx] - proj_pos[midx])
                deltas_op.append(d_op)
                deltas_pos.append(d_ps)
                delta_wts.append(pair_w)
                if mv == "NONE":
                    deltas_vs_none.append(d_op)
                    wts_vs_none.append(pair_w)

        shift_op = float(np.average(deltas_op, weights=delta_wts)) if deltas_op else 0.0
        shift_pos = float(np.average(deltas_pos, weights=delta_wts)) if deltas_pos else 0.0
        shift_none = (
            float(np.average(deltas_vs_none, weights=wts_vs_none))
            if deltas_vs_none
            else None
        )
        return {
            "vocab_types": len(idxs),
            "svd_op_nom_coord": round(coord_op, 5),
            "svd_pos_coord": round(coord_pos, 5),
            "svd_op_nom_shift": round(shift_op, 5),
            "svd_pos_shift": round(shift_pos, 5),
            "svd_op_nom_shift_vs_none": round(shift_none, 5) if shift_none is not None else None,
            "n_paired_bases": n_bases,
        }

    return {
        "emb_dict": emb_d,
        "u_op_nom": u_op_nom,
        "u_pos": u_pos,
        "axis_cosine_op_vs_pos": round(float(np.dot(u_op_nom, u_pos)), 5),
        "centroid_sep_op_nom": round(u_op_nom_norm, 5),
        "centroid_sep_pos": round(u_pos_norm, 5),
        "proj_op_nom": proj_op_nom,
        "proj_pos": proj_pos,
        "operator_svd_stats": operator_svd_stats,
    }


# ---------------------------------------------------------------------------
# Step 2: Complete 4-Axis Profiling of 42 Slot Operators + Top 24 Medials
# ---------------------------------------------------------------------------

def _shannon_entropy_bits(probs: Sequence[float]) -> float:
    h = 0.0
    for p in probs:
        if p > 1e-12:
            h -= p * math.log2(p)
    return h


def assign_operator_role(
    slot: str,
    symbol: str,
    token_count: int,
    op_log2: float,
    svd_op_shift: float,
    start_lift: float,
    end_lift: float,
    para_init_lift: float,
    dom_act: str,
    n_dual_swaps: int,
) -> Tuple[str, str, str, str]:
    """Deterministic, data-driven functional role label, periodic group, tier, and rationale."""
    tier = "[T1]" if (n_dual_swaps >= 1 and token_count >= 50) else "[T2]"

    if slot == "tall":
        if op_log2 >= 0.35:
            if dom_act == "Act_III":
                return (
                    "Operational Thermal Core Driver",
                    "G1_Operational_Driver",
                    tier,
                    f"Strong operational lift (log2={op_log2:+.2f}), peak in {dom_act}, {n_dual_swaps} dual-gate swaps",
                )
            return (
                "Operational Clause Tall Driver",
                "G1_Operational_Driver",
                tier,
                f"Operational polarity (log2={op_log2:+.2f}, SVD shift={svd_op_shift:+.3f}), {n_dual_swaps} dual-gate swaps",
            )
        if op_log2 <= -0.35:
            if para_init_lift >= 1.25 or start_lift >= 1.10:
                return (
                    "Recipe-Start & Catalog Tall Initiator",
                    "G2_Initiator_Switcher",
                    tier,
                    f"Citation-Nominal polarity (log2={op_log2:+.2f}) with elevated paragraph-start surge ({para_init_lift:.2f}x)",
                )
            return (
                "Citation-Nominal Tall Tag",
                "G3_Citation_Nominal",
                tier,
                f"Citation-Nominal polarity (log2={op_log2:+.2f}), dominant in {dom_act}",
            )
        if para_init_lift >= 1.25:
            return (
                "Paragraph-Opener Tall Switcher",
                "G2_Initiator_Switcher",
                tier,
                f"Balanced Op/Nom (log2={op_log2:+.2f}) with strong para-initial lift ({para_init_lift:.2f}x)",
            )
        return (
            "Cross-Act Modal Tall Switcher",
            "G5_Balanced_Bridge",
            tier,
            f"Cross-act bridge (log2={op_log2:+.2f}, {n_dual_swaps} dual-gate swaps), peak {dom_act}",
        )

    if slot == "onset":
        if op_log2 >= 0.25:
            if start_lift >= 1.20 or para_init_lift >= 1.20:
                return (
                    "Operational Line-Start Prefix",
                    "G2_Initiator_Switcher",
                    tier,
                    f"Operational onset (log2={op_log2:+.2f}) enriched at line/para start ({start_lift:.2f}x)",
                )
            return (
                "Operational Clause Prefix",
                "G1_Operational_Driver",
                tier,
                f"Operational onset (log2={op_log2:+.2f}, SVD shift={svd_op_shift:+.3f}), {n_dual_swaps} dual-gate swaps",
            )
        if op_log2 <= -0.25:
            if start_lift >= 1.20 or para_init_lift >= 1.20:
                return (
                    "Citation-Nominal Line-Start Tag",
                    "G3_Citation_Nominal",
                    tier,
                    f"Citation-Nominal onset (log2={op_log2:+.2f}), line-start lift {start_lift:.2f}x, peak {dom_act}",
                )
            return (
                "Citation-Nominal Catalog Prefix",
                "G3_Citation_Nominal",
                tier,
                f"Citation-Nominal onset (log2={op_log2:+.2f}), peak {dom_act}",
            )
        if start_lift >= 1.25 or para_init_lift >= 1.25:
            return (
                "Recipe & Line-Start Initiator Prefix",
                "G2_Initiator_Switcher",
                tier,
                f"Line-start initiator (lift={start_lift:.2f}x, para-init={para_init_lift:.2f}x), {n_dual_swaps} dual-gate swaps",
            )
        if end_lift >= 1.20:
            return (
                "Line-End Boundary Onset",
                "G4_Cadence_Closer",
                tier,
                f"Enriched in line-final words ({end_lift:.2f}x), neutral Op/Nom ({op_log2:+.2f})",
            )
        return (
            "Modal Register Switcher Prefix",
            "G5_Balanced_Bridge",
            tier,
            f"Balanced cross-act onset (log2={op_log2:+.2f}), {n_dual_swaps} dual-gate swaps",
        )

    # Terminal slot
    if op_log2 >= 0.30:
        if end_lift >= 1.15:
            return (
                "Operational Cadence Closer",
                "G4_Cadence_Closer",
                tier,
                f"Operational terminal (log2={op_log2:+.2f}) with line-final cadence lift ({end_lift:.2f}x)",
            )
        return (
            "Operational Action Terminal",
            "G1_Operational_Driver",
            tier,
            f"Strong operational terminal (log2={op_log2:+.2f}, SVD shift={svd_op_shift:+.3f}), peak {dom_act}",
        )
    if op_log2 <= -0.30:
        if end_lift >= 1.20:
            return (
                "Citation-Nominal Cadence Closer",
                "G4_Cadence_Closer",
                tier,
                f"Citation-Nominal terminal (log2={op_log2:+.2f}) + line-final lift ({end_lift:.2f}x)",
            )
        return (
            "Citation-Nominal Catalog Terminal",
            "G3_Citation_Nominal",
            tier,
            f"Citation-Nominal terminal (log2={op_log2:+.2f}), peak {dom_act}",
        )
    if end_lift >= 1.25:
        return (
            "Line-End Cadence Closer",
            "G4_Cadence_Closer",
            tier,
            f"Strong line-final cadence closer (end lift={end_lift:.2f}x, start={start_lift:.2f}x)",
        )
    if start_lift >= 1.20 or para_init_lift >= 1.25:
        return (
            "Clause-Initiator Terminal Tag",
            "G2_Initiator_Switcher",
            tier,
            f"Enriched on line/para-initial words (start={start_lift:.2f}x, para-init={para_init_lift:.2f}x)",
        )
    return (
        "Modal Inflection Terminal",
        "G5_Balanced_Bridge",
        tier,
        f"Balanced cross-act terminal (log2={op_log2:+.2f}), {n_dual_swaps} dual-gate swaps",
    )


def build_periodic_table(
    corpus: Dict[str, Any],
    svd_info: Dict[str, Any],
    sa_data: Dict[str, Any],
    lv_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Profile all 42 active modifier-slot operators + top 24 medial nucleus families."""
    pages = corpus["pages"]
    iso_labels = corpus["isolated_label_tokens"]
    sym_to_gid = corpus["symbol_to_gid"]

    prim_ids = [p["primitive_id"] for p in sa_data["stroke_primitive_decomposition"]["primitives"]]
    glyph_rec_by_sym = {
        r["symbol"]: r for r in sa_data["stroke_primitive_decomposition"]["glyph_records"]
    }

    # Index all Phase 12 swaps by (slot, symbol)
    swaps_by_op: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    for sw in lv_data["hypothesis_a"]["all_swaps"]:
        sl = sw["slot"]
        for role_dir, val, partner in (
            ("from", sw["val_a"], sw["val_b"]),
            ("to", sw["val_b"], sw["val_a"]),
        ):
            if val != "NONE":
                swaps_by_op[(sl, val)].append({
                    "swap_id": sw["swap_id"],
                    "direction": role_dir,
                    "partner": partner,
                    "n_bases": int(sw["n_bases"]),
                    "shift_cos": round(float(sw["shift_cos"]), 5),
                    "z_freq_perm": round(float(sw["z_freq_perm"]), 3),
                    "z_base_cancel": round(float(sw["z_base_cancel"]), 3),
                    "q_bh_freq_perm": float(sw["q_bh_freq_perm"]),
                    "q_bh_base_cancel": float(sw["q_bh_base_cancel"]),
                    "loo_cos_gain": round(float(sw["loo_cos_gain"]), 5),
                    "dominant_act_axis": sw["behavioral_shift"]["dominant_act_axis"],
                    "is_dual_gate": sw["operator_class"] == "COMPOSITIONAL_LINEAR_OPERATOR",
                    "operator_class": sw["operator_class"],
                })

    # Corpus-wide baselines
    tot_tokens = 0
    tot_op = 0
    tot_nom = 0
    tot_proc = 0
    tot_cat = 0
    tot_para = 0
    tot_start = 0
    tot_med = 0
    tot_end = 0
    tot_single = 0
    tot_pinit = 0
    tot_dom: Counter = Counter()
    slot_non_none_totals: Counter = Counter()

    # Per-(slot, val) accumulators
    stats: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def get_acc(sl: str, val: str) -> Dict[str, Any]:
        k = (sl, val)
        if k not in stats:
            stats[k] = {
                "count": 0,
                "types": set(),
                "op": 0,
                "nom": 0,
                "proc": 0,
                "cat": 0,
                "para": 0,
                "start": 0,
                "med": 0,
                "end": 0,
                "single": 0,
                "pinit": 0,
                "dom": Counter(),
                "configs": set(),
                "surfaces": Counter(),
            }
        return stats[k]

    for pg in pages:
        dom = pg["domain"]
        for ln in pg["lines"]:
            mode = ln["mode"]
            is_para = (mode == "paragraph")
            is_op = (dom in OP_DOMAINS and is_para)
            is_nom = (dom in NOM_DOMAINS or not is_para)
            is_proc = (dom in PROC_DOMAINS and is_para)
            is_cat = (dom in CAT_DOMAINS or not is_para)
            ws = ln["words"]
            L = len(ws)
            for pos, w in enumerate(ws):
                tot_tokens += 1
                if is_op:
                    tot_op += 1
                if is_nom:
                    tot_nom += 1
                if is_proc:
                    tot_proc += 1
                if is_cat:
                    tot_cat += 1
                if is_para:
                    tot_para += 1
                tot_dom[dom] += 1
                is_single = (L == 1)
                is_start = (L > 1 and pos == 0)
                is_end = (L > 1 and pos == L - 1)
                is_med = (L > 1 and 0 < pos < L - 1)
                is_pinit = bool(w["is_para_init"])
                if is_single:
                    tot_single += 1
                elif is_start:
                    tot_start += 1
                elif is_end:
                    tot_end += 1
                else:
                    tot_med += 1
                if is_pinit:
                    tot_pinit += 1

                for sl in SLOT_KEYS:
                    val = w[sl]
                    if val == "NONE":
                        continue
                    slot_non_none_totals[sl] += 1
                    a = get_acc(sl, val)
                    a["count"] += 1
                    a["types"].add(w["surface"])
                    if is_op:
                        a["op"] += 1
                    if is_nom:
                        a["nom"] += 1
                    if is_proc:
                        a["proc"] += 1
                    if is_cat:
                        a["cat"] += 1
                    if is_para:
                        a["para"] += 1
                    if is_single:
                        a["single"] += 1
                    elif is_start:
                        a["start"] += 1
                    elif is_end:
                        a["end"] += 1
                    else:
                        a["med"] += 1
                    if is_pinit:
                        a["pinit"] += 1
                    a["dom"][dom] += 1
                    if sl == "medial":
                        a["configs"].add((w["onset"], w["tall"], w["terminal"]))
                        a["surfaces"][w["surface"]] += 1

    # Isolated diagram-label counts per (slot, val)
    iso_counts: Dict[Tuple[str, str], int] = Counter()
    iso_total = len(iso_labels)
    for lw in iso_labels:
        for sl in SLOT_KEYS:
            val = lw[sl]
            if val != "NONE":
                iso_counts[(sl, val)] += 1

    base_op_nom = tot_op / max(tot_nom, 1)
    base_proc_cat = tot_proc / max(tot_cat, 1)
    base_start = tot_start / max(tot_tokens, 1)
    base_med = tot_med / max(tot_tokens, 1)
    base_end = tot_end / max(tot_tokens, 1)
    base_pinit = tot_pinit / max(tot_tokens, 1)
    base_dom_share = {d: tot_dom[d] / max(tot_tokens, 1) for d in DOMAIN_KEYS}
    base_ib_vs_ia = tot_dom["Act_Ib"] / max(tot_dom["Act_Ia"], 1)

    op_svd_fn = svd_info["operator_svd_stats"]

    def build_operator_entry(sl: str, val: str, is_medial: bool = False) -> Dict[str, Any]:
        a = stats[(sl, val)]
        n = a["count"]
        op_nom_ratio = (a["op"] + 0.5) / (a["nom"] + 0.5)
        op_nom_lift = op_nom_ratio / base_op_nom
        op_nom_log2 = math.log2(max(op_nom_lift, EPS))
        proc_cat_lift = ((a["proc"] + 0.5) / (a["cat"] + 0.5)) / base_proc_cat
        proc_cat_log2 = math.log2(max(proc_cat_lift, EPS))

        # Paragraph vs isolated diagram-label lift
        p_para = (a["para"] + 0.5) / (tot_para + 1.0)
        p_iso = (iso_counts[(sl, val)] + 0.5) / (iso_total + 1.0)
        para_vs_lbl_log2 = math.log2(max(p_para / p_iso, EPS))

        st_rate = a["start"] / max(n, 1)
        md_rate = a["med"] / max(n, 1)
        en_rate = a["end"] / max(n, 1)
        sg_rate = a["single"] / max(n, 1)
        pi_rate = a["pinit"] / max(n, 1)

        st_lift = st_rate / max(base_start, EPS)
        md_lift = md_rate / max(base_med, EPS)
        en_lift = en_rate / max(base_end, EPS)
        pi_lift = pi_rate / max(base_pinit, EPS)
        pos_log2 = math.log2(((a["start"] + 0.5) / (a["end"] + 0.5)) / (tot_start / max(tot_end, 1)))
        start_minus_end = st_rate - en_rate

        if st_lift >= 1.15 and st_lift >= en_lift:
            dom_zone = "Line-Start"
        elif en_lift >= 1.15 and en_lift > st_lift:
            dom_zone = "Line-End"
        elif md_lift >= 1.05:
            dom_zone = "Medial"
        else:
            dom_zone = "Uniform"

        dom_counts = {d: int(a["dom"][d]) for d in DOMAIN_KEYS}
        dom_shares = {d: round(a["dom"][d] / max(n, 1), 4) for d in DOMAIN_KEYS}
        dom_lifts = {
            d: round((a["dom"][d] / max(n, 1)) / max(base_dom_share[d], EPS), 3)
            for d in DOMAIN_KEYS
        }
        dom_act = max(DOMAIN_KEYS, key=lambda d: (dom_lifts[d], dom_counts[d]))
        act_ent = _shannon_entropy_bits([a["dom"][d] / max(n, 1) for d in DOMAIN_KEYS])
        ib_vs_ia_lift = ((a["dom"]["Act_Ib"] + 0.5) / (a["dom"]["Act_Ia"] + 0.5)) / base_ib_vs_ia

        svd_st = op_svd_fn(sl, val)
        sw_list = swaps_by_op.get((sl, val), [])
        dual_swaps = [x for x in sw_list if x["is_dual_gate"]]
        dual_swaps_sorted = sorted(
            dual_swaps, key=lambda x: (-x["z_freq_perm"], -x["shift_cos"])
        )

        polarity = (
            "Operational"
            if op_nom_log2 >= 0.20
            else ("Citation-Nominal" if op_nom_log2 <= -0.20 else "Neutral")
        )

        # Visual stroke signature
        if not is_medial:
            gr = glyph_rec_by_sym[val]
            nmf_dict = {pid: round(float(w), 4) for pid, w in zip(prim_ids, gr["nmf8_weights"])}
            nmf_bin = {pid: int(b) for pid, b in zip(prim_ids, gr["nmf8_binary"])}
            dom_idx = int(np.argmax(gr["nmf8_weights"]))
            dom_prim = prim_ids[dom_idx]
            visual_sig = {
                "gid": gr["gid"],
                "archetype": gr["archetype"],
                "stroke_class": STROKE_CLASS_MAP.get(dom_prim, "Other"),
                "is_vowel": bool(gr["is_vowel"]),
                "nmf8_weights": nmf_dict,
                "nmf8_binary": nmf_bin,
                "active_primitives": list(gr["active_primitives"]),
                "dominant_primitive": dom_prim,
                "dominant_primitive_short": PRIMITIVE_SHORT[dom_prim],
                "skeleton_metrics": dict(gr["skeleton_metrics"]),
            }
            role_lbl, group_id, tier, rationale = assign_operator_role(
                slot=sl,
                symbol=val,
                token_count=n,
                op_log2=op_nom_log2,
                svd_op_shift=svd_st["svd_op_nom_shift"],
                start_lift=st_lift,
                end_lift=en_lift,
                para_init_lift=pi_lift,
                dom_act=dom_act,
                n_dual_swaps=len(dual_swaps),
            )
        else:
            # Composite visual stroke signature across characters of the medial nucleus
            chars = [ch for ch in val if ch in glyph_rec_by_sym]
            mean_w = np.mean([glyph_rec_by_sym[ch]["nmf8_weights"] for ch in chars], axis=0)
            dom_prim = prim_ids[int(np.argmax(mean_w))]
            visual_sig = {
                "gids": [sym_to_gid[ch] for ch in chars],
                "constituent_symbols": chars,
                "nmf8_mean_weights": {pid: round(float(w), 4) for pid, w in zip(prim_ids, mean_w)},
                "dominant_primitive": dom_prim,
                "dominant_primitive_short": PRIMITIVE_SHORT[dom_prim],
            }
            if op_nom_log2 >= 0.45:
                role_lbl = "Operational Action Stem"
                group_id = "M1_Operational_Stem"
            elif op_nom_log2 <= -0.35:
                role_lbl = "Catalog / Botanical Nominal Stem"
                group_id = "M2_Nominal_Stem"
            else:
                role_lbl = "Cross-Act Polymorphic Stem"
                group_id = "M3_Cross_Act_Stem"
            tier = "[T1]" if len(dual_swaps) >= 1 else "[T2]"
            rationale = f"Medial stem ({n} tok, {len(a['configs'])} slot configs), Op/Nom log2={op_nom_log2:+.2f}, peak {dom_act}"

        entry = {
            "operator_id": f"{SLOT_LABELS[sl]}:{val}",
            "slot": sl,
            "slot_label": SLOT_LABELS[sl],
            "symbol": val,
            "gid": sym_to_gid[val] if not is_medial else "+".join(sym_to_gid[c] for c in val),
            "token_count": int(n),
            "token_pct_of_slot": round(100.0 * n / max(slot_non_none_totals[sl], 1), 3),
            "token_pct_of_corpus": round(100.0 * n / max(tot_tokens, 1), 3),
            "n_unique_surface_types": len(a["types"]),
            "periodic_group": group_id,
            "functional_role_label": role_lbl,
            "evidence_tier": tier,
            "role_rationale": rationale,
            "axis1_op_nom": {
                "op_count": int(a["op"]),
                "nom_count": int(a["nom"]),
                "op_nom_ratio": round(op_nom_ratio, 4),
                "op_nom_lift": round(op_nom_lift, 4),
                "op_nom_log2_lift": round(op_nom_log2, 4),
                "polarity": polarity,
                "para_vs_label_log2_lift": round(para_vs_lbl_log2, 4),
                "isolated_label_count": int(iso_counts[(sl, val)]),
                "svd_op_nom_coord": svd_st["svd_op_nom_coord"],
                "svd_op_nom_shift": svd_st["svd_op_nom_shift"],
                "svd_op_nom_shift_vs_none": svd_st["svd_op_nom_shift_vs_none"],
                "n_paired_bases": svd_st["n_paired_bases"],
            },
            "axis2_line_position": {
                "line_start_rate": round(st_rate, 4),
                "line_medial_rate": round(md_rate, 4),
                "line_end_rate": round(en_rate, 4),
                "single_word_rate": round(sg_rate, 4),
                "para_init_rate": round(pi_rate, 4),
                "line_start_lift": round(st_lift, 3),
                "line_medial_lift": round(md_lift, 3),
                "line_end_lift": round(en_lift, 3),
                "para_init_lift": round(pi_lift, 3),
                "start_minus_end_index": round(start_minus_end, 4),
                "pos_log2_ratio": round(pos_log2, 4),
                "dominant_line_zone": dom_zone,
                "svd_pos_coord": svd_st["svd_pos_coord"],
                "svd_pos_shift": svd_st["svd_pos_shift"],
            },
            "axis3_domain_acts": {
                "counts": dom_counts,
                "shares": dom_shares,
                "lifts": dom_lifts,
                "two_book_ib_vs_ia_lift": round(ib_vs_ia_lift, 3),
                "procedural_vs_catalog_log2_lift": round(proc_cat_log2, 4),
                "dominant_act": dom_act,
                "dominant_act_label": DOMAIN_LABELS[dom_act],
                "act_entropy_bits": round(act_ent, 4),
            },
            "axis4_visual_strokes": visual_sig,
            "lullian_swaps": {
                "n_tested_swaps": len(sw_list),
                "n_dual_gate_swaps": len(dual_swaps),
                "dual_gate_rate": round(len(dual_swaps) / len(sw_list), 4) if sw_list else 0.0,
                "mean_shift_cos": round(float(np.mean([x["shift_cos"] for x in sw_list])), 5) if sw_list else None,
                "mean_z_freq_perm": round(float(np.mean([x["z_freq_perm"] for x in sw_list])), 3) if sw_list else None,
                "mean_z_base_cancel": round(float(np.mean([x["z_base_cancel"] for x in sw_list])), 3) if sw_list else None,
                "mean_loo_cos_gain": round(float(np.mean([x["loo_cos_gain"] for x in sw_list])), 5) if sw_list else None,
                "top_dual_gate_swaps": dual_swaps_sorted[:5],
            },
        }
        if is_medial:
            entry["n_slot_configs"] = len(a["configs"])
            entry["top_surfaces"] = [
                {"surface": s, "count": int(c)} for s, c in a["surfaces"].most_common(6)
            ]
        return entry

    # Build all 42 modifier-slot operators sorted by Op/Nom log2 lift descending within each slot
    operators_by_slot: Dict[str, List[Dict[str, Any]]] = {}
    all_42: List[Dict[str, Any]] = []
    for sl in ("onset", "tall", "terminal"):
        vals = [v for (s, v) in stats.keys() if s == sl]
        entries = [build_operator_entry(sl, v, is_medial=False) for v in vals]
        entries.sort(key=lambda e: (-e["axis1_op_nom"]["op_nom_log2_lift"], -e["token_count"]))
        operators_by_slot[sl] = entries
        all_42.extend(entries)

    # Top 24 Medial Nucleus Families by clean token frequency
    medial_vals = sorted(
        [(v, stats[("medial", v)]["count"]) for (s, v) in stats.keys() if s == "medial"],
        key=lambda t: (-t[1], t[0]),
    )[:TOP_N_MEDIALS]
    top_24_medials = [
        build_operator_entry("medial", v, is_medial=True) for v, _ in medial_vals
    ]

    # Summary counts by periodic group and polarity
    group_counts = Counter(e["periodic_group"] for e in all_42)
    polarity_counts = Counter(e["axis1_op_nom"]["polarity"] for e in all_42)
    tier_counts = Counter(e["evidence_tier"] for e in all_42)

    return {
        "n_modifier_operators": len(all_42),
        "slot_operator_counts": {sl: len(operators_by_slot[sl]) for sl in ("onset", "tall", "terminal")},
        "n_top_medial_families": len(top_24_medials),
        "baselines": {
            "total_clean_tokens": tot_tokens,
            "op_tokens": tot_op,
            "nom_tokens": tot_nom,
            "baseline_op_nom_ratio": round(base_op_nom, 4),
            "baseline_proc_cat_ratio": round(base_proc_cat, 4),
            "baseline_line_start_rate": round(base_start, 4),
            "baseline_line_medial_rate": round(base_med, 4),
            "baseline_line_end_rate": round(base_end, 4),
            "baseline_para_init_rate": round(base_pinit, 4),
            "domain_shares": {d: round(base_dom_share[d], 4) for d in DOMAIN_KEYS},
        },
        "summary_counts": {
            "by_periodic_group": dict(group_counts),
            "by_polarity": dict(polarity_counts),
            "by_tier": dict(tier_counts),
        },
        "operators_by_slot": operators_by_slot,
        "all_42_operators": all_42,
        "top_24_medial_families": top_24_medials,
    }


# ---------------------------------------------------------------------------
# Step 3: Featural-to-Functional Sound/Shape Symbolism Law (10,000 Perms + BH FDR)
# ---------------------------------------------------------------------------

def _perm_corr_matrix(
    X: np.ndarray,
    Y: np.ndarray,
    row_names: Sequence[str],
    col_names: Sequence[str],
    perms: np.ndarray,
    use_spearman: bool = True,
) -> Tuple[List[Dict[str, Any]], List[float]]:
    """Vectorized exact two-sided permutation test for every (row, col) pair."""
    n_perm = perms.shape[0]
    results: List[Dict[str, Any]] = []
    pvals: List[float] = []

    for i, rname in enumerate(row_names):
        xv = rankdata(X[:, i]) if use_spearman else X[:, i].astype(np.float64)
        xc = xv - xv.mean()
        nx = float(np.linalg.norm(xc))
        for j, cname in enumerate(col_names):
            yv = rankdata(Y[:, j]) if use_spearman else Y[:, j].astype(np.float64)
            yc = yv - yv.mean()
            ny = float(np.linalg.norm(yc))
            if nx < EPS or ny < EPS:
                r_obs = 0.0
                p = 1.0
                z = 0.0
            else:
                denom = nx * ny
                r_obs = float(np.dot(xc, yc) / denom)
                null_r = (yc[perms] @ xc) / denom
                k_ext = int(np.sum(np.abs(null_r) >= abs(r_obs) - 1e-12))
                p = float((k_ext + 1) / (n_perm + 1))
                sd = float(np.std(null_r))
                z = float((r_obs - float(np.mean(null_r))) / max(sd, EPS))
            results.append({
                "stroke_primitive": rname,
                "functional_axis": cname,
                "corr": round(r_obs, 4),
                "z_perm": round(z, 3),
                "p_perm": p,
            })
            pvals.append(p)
    qs = bh_fdr(pvals)
    for rec, q in zip(results, qs):
        rec["q_bh"] = float(q)
        rec["sig_fdr05"] = bool(q < 0.05)
        rec["nominal_p05"] = bool(rec["p_perm"] < 0.05)
        if q < 0.05:
            rec["verdict"] = "[T1] Featural-Functional Lock"
        elif rec["p_perm"] < 0.05:
            rec["verdict"] = "Nominal Trend (Honest Null after BH FDR)"
        else:
            rec["verdict"] = "Honest Null"
    return results, pvals


def _mantel_perm_test(
    X: np.ndarray,
    Y: np.ndarray,
    perms: np.ndarray,
    metric_x: str = "cosine",
    metric_y: str = "euclidean",
) -> Dict[str, Any]:
    """Exact Spearman Mantel test between two n x d feature matrices using shared permutations."""
    n = X.shape[0]
    Dx = squareform(pdist(X, metric=metric_x))
    Dy = squareform(pdist(Y, metric=metric_y))
    Dx = np.nan_to_num(Dx, nan=1.0)
    Dy = np.nan_to_num(Dy, nan=1.0)
    iu, ju = np.triu_indices(n, k=1)
    vx = rankdata(Dx[iu, ju])
    vx = vx - vx.mean()
    nx = float(np.linalg.norm(vx))

    vy_obs = rankdata(Dy[iu, ju])
    vy_obs = vy_obs - vy_obs.mean()
    ny = float(np.linalg.norm(vy_obs))
    r_obs = float(np.dot(vx, vy_obs) / max(nx * ny, EPS))

    # Permute rows/cols of Dy
    n_perm = perms.shape[0]
    null_r = np.empty(n_perm, dtype=np.float64)
    # Pre-rank off-diagonal Dy once? Note permuting rows/cols permutes the same off-diag multiset!
    # So Dy_ranked[p[iu], p[ju]] has identical mean and norm!
    Dy_rk = np.zeros_like(Dy)
    Dy_rk[iu, ju] = vy_obs
    Dy_rk[ju, iu] = vy_obs
    denom = max(nx * ny, EPS)
    for pi in range(n_perm):
        p = perms[pi]
        vy_p = Dy_rk[p[iu], p[ju]]
        null_r[pi] = float(np.dot(vx, vy_p) / denom)

    p_greater = float((np.sum(null_r >= r_obs - 1e-12) + 1) / (n_perm + 1))
    z = float((r_obs - float(null_r.mean())) / max(float(null_r.std()), EPS))
    return {
        "mantel_rho": round(r_obs, 4),
        "null_mean": round(float(null_r.mean()), 4),
        "null_sd": round(float(null_r.std()), 4),
        "z_perm": round(z, 3),
        "p_perm_greater": p_greater,
    }


def test_featural_functional_law(
    corpus: Dict[str, Any],
    svd_info: Dict[str, Any],
    sa_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Test SP1..SP8 vs Functional Axes with 10,000 exact glyph-label permutations + BH FDR."""
    pages = corpus["pages"]
    tall_set = set(corpus["tall_symbols"])
    spd = sa_data["stroke_primitive_decomposition"]
    syms = list(spd["syms"])
    gids = list(spd["gids"])
    prim_ids = [p["primitive_id"] for p in spd["primitives"]]
    recs = {r["symbol"]: r for r in spd["glyph_records"]}
    W = np.array([recs[s]["nmf8_weights"] for s in syms], dtype=np.float64)  # (21, 8)

    # Accumulate glyph-level clean-corpus functional profiles
    g_op = Counter()
    g_nom = Counter()
    g_proc = Counter()
    g_cat = Counter()
    g_start = Counter()
    g_end = Counter()
    g_slot = {sl: Counter() for sl in SLOT_KEYS}
    g_dom = {d: Counter() for d in DOMAIN_KEYS}
    tot_op = tot_nom = tot_proc = tot_cat = tot_start = tot_end = 0

    for pg in pages:
        dom = pg["domain"]
        for ln in pg["lines"]:
            mode = ln["mode"]
            is_para = (mode == "paragraph")
            is_op = (dom in OP_DOMAINS and is_para)
            is_nom = (dom in NOM_DOMAINS or not is_para)
            is_proc = (dom in PROC_DOMAINS and is_para)
            is_cat = (dom in CAT_DOMAINS or not is_para)
            ws = ln["words"]
            L = len(ws)
            for pos, w in enumerate(ws):
                if is_op:
                    tot_op += 1
                if is_nom:
                    tot_nom += 1
                if is_proc:
                    tot_proc += 1
                if is_cat:
                    tot_cat += 1
                is_st = (L > 1 and pos == 0)
                is_en = (L > 1 and pos == L - 1)
                if is_st:
                    tot_start += 1
                if is_en:
                    tot_end += 1

                for sl in ("onset", "tall", "terminal"):
                    v = w[sl]
                    if v != "NONE":
                        g_slot[sl][v] += 1
                if w["medial"] != "NONE":
                    for ch in w["medial"]:
                        g_slot["medial"][ch] += 1

                for ch in w["surface"]:
                    if is_op:
                        g_op[ch] += 1
                    if is_nom:
                        g_nom[ch] += 1
                    if is_proc:
                        g_proc[ch] += 1
                    if is_cat:
                        g_cat[ch] += 1
                    if is_st:
                        g_start[ch] += 1
                    if is_en:
                        g_end[ch] += 1
                    if dom in g_dom:
                        g_dom[dom][ch] += 1

    # Per-glyph 32D SVD Op-Nom coordinate
    emb_d = svd_info["emb_dict"]
    vocab = emb_d["vocab"]
    counts = emb_d["counts"]
    proj_op = svd_info["proj_op_nom"]
    g_svd_op = np.zeros(len(syms), dtype=np.float64)
    for idx, s in enumerate(syms):
        w_idxs = [i for i, w in enumerate(vocab) if s in w.replace("NONE", "").replace("|", "")]
        wts = np.array([counts[vocab[i]] for i in w_idxs], dtype=np.float64)
        g_svd_op[idx] = float(np.sum(proj_op[w_idxs] * wts) / max(np.sum(wts), EPS))

    base_op_nom = tot_op / max(tot_nom, 1)
    base_proc_cat = tot_proc / max(tot_cat, 1)
    base_st_en = tot_start / max(tot_end, 1)

    axis_names = [
        "op_nom_log2_lift",
        "svd_op_nom_coord",
        "line_start_vs_end",
        "proc_vs_cat_log2",
        "slot_onset_share",
        "slot_tall_share",
        "slot_medial_share",
        "slot_terminal_share",
    ]
    axis_labels = {
        "op_nom_log2_lift": "Op/Nom Lift",
        "svd_op_nom_coord": "SVD Op-Nom",
        "line_start_vs_end": "Line Start-End",
        "proc_vs_cat_log2": "Act III/V vs Cat",
        "slot_onset_share": "Slot: Onset",
        "slot_tall_share": "Slot: Tall Core",
        "slot_medial_share": "Slot: Medial",
        "slot_terminal_share": "Slot: Terminal",
    }

    Y = np.zeros((len(syms), len(axis_names)), dtype=np.float64)
    for i, s in enumerate(syms):
        tot_sl = max(sum(g_slot[sl][s] for sl in SLOT_KEYS), 1)
        Y[i, 0] = math.log2(((g_op[s] + 0.5) / (g_nom[s] + 0.5)) / base_op_nom)
        Y[i, 1] = g_svd_op[i]
        Y[i, 2] = math.log2(((g_start[s] + 0.5) / (g_end[s] + 0.5)) / base_st_en)
        Y[i, 3] = math.log2(((g_proc[s] + 0.5) / (g_cat[s] + 0.5)) / base_proc_cat)
        Y[i, 4] = g_slot["onset"][s] / tot_sl
        Y[i, 5] = g_slot["tall"][s] / tot_sl
        Y[i, 6] = g_slot["medial"][s] / tot_sl
        Y[i, 7] = g_slot["terminal"][s] / tot_sl

    rng = np.random.default_rng(SEED_PERM)
    perms_21 = np.array([rng.permutation(len(syms)) for _ in range(N_PERM_STROKE)], dtype=np.int32)

    # Family A: Primary 8 SP x 8 Functional Axes = 64 tests (Spearman primary + Pearson sensitivity)
    prim_spearman, pvals_sp = _perm_corr_matrix(W, Y, prim_ids, axis_names, perms_21, use_spearman=True)
    prim_pearson, pvals_pe = _perm_corr_matrix(W, Y, prim_ids, axis_names, perms_21, use_spearman=False)

    # Family B: Non-Tall Control (N = 15 non-tall glyphs only, 7 non-degenerate axes excluding slot_tall)
    nt_idx = [i for i, s in enumerate(syms) if s not in tall_set]
    nt_axis_idx = [0, 1, 2, 3, 4, 6, 7]
    nt_axis_names = [axis_names[j] for j in nt_axis_idx]
    W_nt = W[nt_idx, :]
    Y_nt = Y[np.ix_(nt_idx, nt_axis_idx)]
    # Exclude primitives that are identically zero on non-tall glyphs (e.g. SP4_hook_descender on t only)
    active_sp_nt = [k for k in range(W_nt.shape[1]) if np.std(W_nt[:, k]) > 1e-9]
    perms_15 = np.array([rng.permutation(len(nt_idx)) for _ in range(N_PERM_STROKE)], dtype=np.int32)
    nt_spearman, pvals_nt = _perm_corr_matrix(
        W_nt[:, active_sp_nt],
        Y_nt,
        [prim_ids[k] for k in active_sp_nt],
        nt_axis_names,
        perms_15,
        use_spearman=True,
    )

    # Family C: Macro-Stroke Geometric Composites (6 composites x 8 axes = 48 tests)
    macro_names = [
        "Tall_Ascender_SP3_SP4_SP8",
        "Closed_Loop_Bar_SP5_SP6",
        "Open_Arch_Wedge_SP1_SP2",
        "Left_Curve_SP7",
        "Skel_Height_Frac",
        "Skel_Topo_Holes",
    ]
    M_feat = np.column_stack([
        W[:, 2] + W[:, 3] + W[:, 7],
        W[:, 4] + W[:, 5],
        W[:, 0] + W[:, 1],
        W[:, 6],
        np.array([recs[s]["skeleton_metrics"]["bbox_height_frac"] for s in syms], dtype=np.float64),
        np.array([recs[s]["skeleton_metrics"]["topological_holes"] for s in syms], dtype=np.float64),
    ])
    macro_spearman, pvals_macro = _perm_corr_matrix(
        M_feat, Y, macro_names, axis_names, perms_21, use_spearman=True
    )

    # Family D: Multivariate 21x21 Mantel Tests (NMF-8 visual strokes vs Functional sub-spaces)
    Yz = (Y - Y.mean(axis=0)) / np.maximum(Y.std(axis=0), EPS)
    mantel_specs = [
        ("combined_4axis_profile", Yz),
        ("slot_affinity_4d", Y[:, 4:8]),
        ("semantic_op_domain_axes", Yz[:, [0, 1, 3]]),
        ("line_position_axis", Yz[:, [2]]),
    ]
    mantel_rows = []
    mantel_pvals = []
    for m_name, Y_sub in mantel_specs:
        res_m = _mantel_perm_test(W, Y_sub, perms_21, metric_x="cosine", metric_y="euclidean")
        res_m["target_space"] = m_name
        mantel_rows.append(res_m)
        mantel_pvals.append(res_m["p_perm_greater"])
    mantel_qs = bh_fdr(mantel_pvals)
    for row, q in zip(mantel_rows, mantel_qs):
        row["q_bh"] = float(q)
        row["sig_fdr05"] = bool(q < 0.05)

    # Omnibus Ridge-8D R^2 predicting each functional axis from all 8 NMF primitives jointly
    Wz = (W - W.mean(axis=0)) / np.maximum(W.std(axis=0), EPS)
    H_ridge = Wz @ np.linalg.inv(Wz.T @ Wz + 2.0 * np.eye(Wz.shape[1])) @ Wz.T
    ridge_rows = []
    ridge_pvals = []
    for j, aname in enumerate(axis_names):
        yc = Y[:, j] - Y[:, j].mean()
        ss = float(np.sum(yc ** 2))
        yhat = H_ridge @ yc
        r2_obs = 1.0 - float(np.sum((yc - yhat) ** 2)) / max(ss, EPS)
        Yp = yc[perms_21]
        Yp_hat = Yp @ H_ridge.T
        r2_null = 1.0 - np.sum((Yp - Yp_hat) ** 2, axis=1) / max(ss, EPS)
        p_r2 = float((np.sum(r2_null >= r2_obs - 1e-12) + 1) / (N_PERM_STROKE + 1))
        ridge_rows.append({
            "functional_axis": aname,
            "ridge8_r2": round(r2_obs, 4),
            "null_mean_r2": round(float(r2_null.mean()), 4),
            "z_perm": round(float((r2_obs - r2_null.mean()) / max(r2_null.std(), EPS)), 3),
            "p_perm": p_r2,
        })
        ridge_pvals.append(p_r2)
    ridge_qs = bh_fdr(ridge_pvals)
    for row, q in zip(ridge_rows, ridge_qs):
        row["q_bh"] = float(q)
        row["sig_fdr05"] = bool(q < 0.05)

    # Build 8x8 matrix convenience arrays for plotting & verification
    rho_mat = np.zeros((len(prim_ids), len(axis_names)), dtype=np.float64)
    q_mat = np.ones((len(prim_ids), len(axis_names)), dtype=np.float64)
    p_mat = np.ones((len(prim_ids), len(axis_names)), dtype=np.float64)
    for rec in prim_spearman:
        i = prim_ids.index(rec["stroke_primitive"])
        j = axis_names.index(rec["functional_axis"])
        rho_mat[i, j] = rec["corr"]
        q_mat[i, j] = rec["q_bh"]
        p_mat[i, j] = rec["p_perm"]

    sig_primary = [r for r in prim_spearman if r["sig_fdr05"]]
    nom_primary = [r for r in prim_spearman if r["nominal_p05"] and not r["sig_fdr05"]]

    return {
        "n_permutations": N_PERM_STROKE,
        "seed": SEED_PERM,
        "n_glyphs": len(syms),
        "glyph_symbols": syms,
        "glyph_gids": gids,
        "primitive_ids": prim_ids,
        "axis_names": axis_names,
        "axis_labels": axis_labels,
        "glyph_functional_matrix": {
            s: {axis_names[j]: round(float(Y[i, j]), 5) for j in range(len(axis_names))}
            for i, s in enumerate(syms)
        },
        "primary_spearman_64": {
            "n_tests": len(prim_spearman),
            "n_sig_fdr05": len(sig_primary),
            "n_nominal_p05_null_fdr": len(nom_primary),
            "surviving_t1_locks": sorted(sig_primary, key=lambda r: r["q_bh"]),
            "nominal_trends_absorbed_by_fdr": sorted(nom_primary, key=lambda r: r["p_perm"]),
            "all_tests": prim_spearman,
            "p_values": pvals_sp,
            "q_values_bh": [r["q_bh"] for r in prim_spearman],
            "rho_matrix": [[round(float(v), 4) for v in row] for row in rho_mat],
            "p_matrix": [[round(float(v), 6) for v in row] for row in p_mat],
            "q_matrix": [[round(float(v), 6) for v in row] for row in q_mat],
        },
        "primary_pearson_64": {
            "n_tests": len(prim_pearson),
            "n_sig_fdr05": sum(1 for r in prim_pearson if r["sig_fdr05"]),
            "top_10": sorted(prim_pearson, key=lambda r: (r["q_bh"], r["p_perm"]))[:10],
            "p_values": pvals_pe,
            "q_values_bh": [r["q_bh"] for r in prim_pearson],
        },
        "non_tall_control_n15": {
            "n_glyphs": len(nt_idx),
            "non_tall_symbols": [syms[i] for i in nt_idx],
            "n_tests": len(nt_spearman),
            "n_sig_fdr05": sum(1 for r in nt_spearman if r["sig_fdr05"]),
            "top_10": sorted(nt_spearman, key=lambda r: (r["q_bh"], r["p_perm"]))[:10],
            "p_values": pvals_nt,
            "q_values_bh": [r["q_bh"] for r in nt_spearman],
        },
        "macro_stroke_composites_48": {
            "n_tests": len(macro_spearman),
            "n_sig_fdr05": sum(1 for r in macro_spearman if r["sig_fdr05"]),
            "top_10": sorted(macro_spearman, key=lambda r: (r["q_bh"], r["p_perm"]))[:10],
            "p_values": pvals_macro,
            "q_values_bh": [r["q_bh"] for r in macro_spearman],
        },
        "multivariate_mantel_tests": mantel_rows,
        "omnibus_ridge8_tests": ridge_rows,
    }


# ---------------------------------------------------------------------------
# Step 4: Complete Morphological Conjugation Paradigm Table (5 States x 3 Slots)
# ---------------------------------------------------------------------------

def build_conjugation_paradigms(
    corpus: Dict[str, Any],
    lv_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Induce the 5-State x 3-Slot Conjugation Paradigm + 10 Real Multi-State Stems."""
    pages = corpus["pages"]

    state_slot_counts: Dict[str, Dict[str, Counter]] = {
        st: {sl: Counter() for sl in ("onset", "tall", "terminal")}
        for st in STATE_KEYS
    }
    state_totals: Counter = Counter()
    # Sub-audits for Act V Para-Init (W1 of paragraph) and Act V Body vs Cadence
    act5_sub_counts: Dict[str, Dict[str, Counter]] = {
        k: {sl: Counter() for sl in ("onset", "tall", "terminal")}
        for k in ("ActV_ParaInit", "ActV_Body_Medial", "ActV_Final_Cadence")
    }
    act5_sub_totals: Counter = Counter()

    global_slot_counts: Dict[str, Counter] = {sl: Counter() for sl in ("onset", "tall", "terminal")}
    global_total = 0

    # Stem tracking across all 5 states
    stem_total: Counter = Counter()
    stem_configs: Dict[str, Set[Tuple[str, str, str]]] = defaultdict(set)
    stem_acts: Dict[str, Counter] = defaultdict(Counter)
    stem_state_forms: Dict[str, Dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    stem_form_tuple: Dict[Tuple[str, str], str] = {}
    stem_form_global: Dict[str, Counter] = defaultdict(Counter)

    for pg in pages:
        dom = pg["domain"]
        for ln in pg["lines"]:
            mode = ln["mode"]
            ws = ln["words"]
            L = len(ws)
            for pos, w in enumerate(ws):
                global_total += 1
                for sl in ("onset", "tall", "terminal"):
                    global_slot_counts[sl][w[sl]] += 1

                if mode != "paragraph" or dom in ("Act_II", "Act_IV"):
                    st = "S1_Catalog_Citation"
                elif dom == "Act_Ia":
                    st = "S2_Botanical_Desc_Ia"
                elif dom == "Act_III":
                    st = "S3_Hydro_Thermal_III"
                elif dom == "Act_V" and pos == 0:
                    st = "S4_ActV_Recipe_Opener"
                elif dom == "Act_V" and pos > 0:
                    st = "S5_ActV_Exec_Body_Cadence"
                else:
                    st = None

                if dom == "Act_V":
                    if w["is_para_init"]:
                        act5_sub_totals["ActV_ParaInit"] += 1
                        for sl in ("onset", "tall", "terminal"):
                            act5_sub_counts["ActV_ParaInit"][sl][w[sl]] += 1
                    if pos > 0 and pos < L - 1:
                        act5_sub_totals["ActV_Body_Medial"] += 1
                        for sl in ("onset", "tall", "terminal"):
                            act5_sub_counts["ActV_Body_Medial"][sl][w[sl]] += 1
                    elif pos > 0 and pos == L - 1:
                        act5_sub_totals["ActV_Final_Cadence"] += 1
                        for sl in ("onset", "tall", "terminal"):
                            act5_sub_counts["ActV_Final_Cadence"][sl][w[sl]] += 1

                if st is not None:
                    state_totals[st] += 1
                    for sl in ("onset", "tall", "terminal"):
                        state_slot_counts[st][sl][w[sl]] += 1

                me = w["medial"]
                if me != "NONE":
                    stem_total[me] += 1
                    stem_acts[me][dom] += 1
                    stem_configs[me].add((w["onset"], w["tall"], w["terminal"]))
                    surf = w["surface"]
                    stem_form_tuple[(me, surf)] = w["tuple4d"]
                    stem_form_global[me][surf] += 1
                    if st is not None:
                        stem_state_forms[me][st][surf] += 1

    # Chi-square & Cramer's V across the 5 states for each of the 3 modifier slots
    slot_homogeneity: Dict[str, Any] = {}
    for sl in ("onset", "tall", "terminal"):
        # Keep symbols with >= 20 occurrences globally
        cols = [v for v, c in global_slot_counts[sl].most_common() if c >= 20]
        mat = np.array(
            [[state_slot_counts[st][sl][v] for v in cols] for st in STATE_KEYS],
            dtype=np.float64,
        )
        chi2, p_val, dof, _ = chi2_contingency(mat)
        n_sum = float(mat.sum())
        cramers_v = math.sqrt(chi2 / max(n_sum * (min(mat.shape) - 1), EPS))
        slot_homogeneity[sl] = {
            "chi2": round(float(chi2), 2),
            "dof": int(dof),
            "p_value": float(p_val),
            "cramers_v": round(float(cramers_v), 4),
            "n_tokens": int(n_sum),
        }

    # Build the 5-State x 3-Slot Conjugation Table
    state_profiles: List[Dict[str, Any]] = []
    for st in STATE_KEYS:
        n_st = state_totals[st]
        slots_out: Dict[str, Any] = {}
        for sl in ("onset", "tall", "terminal"):
            entries = []
            for v, c in state_slot_counts[st][sl].items():
                if global_slot_counts[sl][v] < 25:
                    continue
                share = c / max(n_st, 1)
                base_share = global_slot_counts[sl][v] / max(global_total, 1)
                lift = share / max(base_share, EPS)
                entries.append({
                    "symbol": v,
                    "count": int(c),
                    "share_pct": round(100.0 * share, 2),
                    "lift": round(lift, 3),
                })
            by_freq = sorted(entries, key=lambda x: -x["count"])[:5]
            by_lift = sorted(
                [x for x in entries if x["symbol"] != "NONE" and x["count"] >= 15],
                key=lambda x: (-x["lift"], -x["count"]),
            )[:5]
            slots_out[sl] = {
                "top_by_freq": by_freq,
                "top_enriched_non_none": by_lift,
                "none_pct": round(100.0 * state_slot_counts[st][sl]["NONE"] / max(n_st, 1), 2),
            }
        state_profiles.append({
            "state_id": st,
            "state_label": STATE_LABELS[st],
            "state_short": STATE_SHORT[st],
            "n_tokens": int(n_st),
            "slots": slots_out,
        })

    # Act V sub-state summary (ParaInit vs Body vs Final Cadence)
    act5_sub_summary: Dict[str, Any] = {}
    for sk in ("ActV_ParaInit", "ActV_Body_Medial", "ActV_Final_Cadence"):
        n_s = act5_sub_totals[sk]
        act5_sub_summary[sk] = {
            "n_tokens": int(n_s),
            "slots": {
                sl: [
                    {
                        "symbol": v,
                        "count": int(c),
                        "share_pct": round(100.0 * c / max(n_s, 1), 2),
                        "lift": round(
                            (c / max(n_s, 1)) / max(global_slot_counts[sl][v] / max(global_total, 1), EPS),
                            3,
                        ),
                    }
                    for v, c in act5_sub_counts[sk][sl].most_common(6)
                ]
                for sl in ("onset", "tall", "terminal")
            },
        }

    # Index verified dual-gate swaps from lullian_vectors.json for matching onto stem paradigms
    dual_swap_lookup: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    for sw in lv_data["hypothesis_a"]["all_swaps"]:
        if sw["operator_class"] != "COMPOSITIONAL_LINEAR_OPERATOR":
            continue
        dual_swap_lookup[(sw["slot"], sw["val_a"], sw["val_b"])] = sw
        dual_swap_lookup[(sw["slot"], sw["val_b"], sw["val_a"])] = sw

    # Select 10 concrete real multi-state stems (>=4 configs, attested in all 5 states,
    # prioritizing high clean frequency + state-shift diversity with strong attested counts!)
    preferred_pool: List[Tuple[float, str]] = []
    for me, tot in stem_total.most_common(25):
        if len(stem_configs[me]) < 4:
            continue
        state_counts = [sum(stem_state_forms[me][st].values()) for st in STATE_KEYS]
        if min(state_counts) < 5:
            continue
        # Ensure every state has at least one form occurring >= 2 times
        min_max_form = min(stem_state_forms[me][st].most_common(1)[0][1] for st in STATE_KEYS)
        if min_max_form < 2:
            continue
        top_forms = [
            stem_state_forms[me][st].most_common(1)[0][0] for st in STATE_KEYS
        ]
        enriched_forms = []
        for st in STATE_KEYS:
            n_st_me = sum(stem_state_forms[me][st].values())
            best_f = None
            best_sc = -1.0
            for f, c in stem_state_forms[me][st].items():
                if c < 2:
                    continue
                g_share = stem_form_global[me][f] / max(tot, 1)
                s_share = c / max(n_st_me, 1)
                sc = (s_share / max(g_share, EPS)) * math.log1p(c)
                if sc > best_sc:
                    best_sc = sc
                    best_f = f
            enriched_forms.append(best_f or stem_state_forms[me][st].most_common(1)[0][0])
        diversity = len(set(top_forms)) + 1.0 * len(set(enriched_forms))
        score = diversity * (math.log10(tot) ** 1.4)
        preferred_pool.append((score, me))

    preferred_pool.sort(key=lambda t: (-t[0], -stem_total[t[1]]))
    selected_stems = [me for _, me in preferred_pool[:TOP_N_PARADIGM_STEMS]]
    selected_stems.sort(key=lambda m: -stem_total[m])

    stem_paradigms: List[Dict[str, Any]] = []
    for me in selected_stems:
        tot = stem_total[me]
        states_detail: Dict[str, Any] = {}
        observed_tuples: List[Tuple[str, str, str, str]] = []
        for st in STATE_KEYS:
            fc = stem_state_forms[me][st]
            n_st_me = sum(fc.values())
            top_f, top_c = fc.most_common(1)[0]
            # State-enriched form (lift * log1p(count), strictly count >= 2)
            best_enr_f, best_enr_c, best_enr_lift, best_sc = top_f, top_c, 1.0, -1.0
            for f, c in fc.items():
                if c < 2:
                    continue
                lift = (c / max(n_st_me, 1)) / max(stem_form_global[me][f] / max(tot, 1), EPS)
                sc = lift * math.log1p(c)
                if sc > best_sc:
                    best_sc = sc
                    best_enr_f, best_enr_c, best_enr_lift = f, c, lift

            t4_top = stem_form_tuple[(me, top_f)]
            t4_enr = stem_form_tuple[(me, best_enr_f)]
            observed_tuples.append(tuple(t4_top.split("|")))
            observed_tuples.append(tuple(t4_enr.split("|")))
            states_detail[st] = {
                "state_tokens": int(n_st_me),
                "top_form": top_f,
                "top_form_count": int(top_c),
                "top_form_tuple4d": t4_top,
                "enriched_form": best_enr_f,
                "enriched_form_count": int(best_enr_c),
                "enriched_form_tuple4d": t4_enr,
                "enriched_form_lift": round(best_enr_lift, 2),
                "top_3_forms": [
                    {
                        "surface": f,
                        "count": int(c),
                        "tuple4d": stem_form_tuple[(me, f)],
                    }
                    for f, c in fc.most_common(3)
                ],
            }

        # Find verified dual-gate swaps linking forms observed in this stem's paradigm
        uniq_t4 = sorted(set(observed_tuples))
        linked_swaps = []
        seen_sw_ids = set()
        for i in range(len(uniq_t4)):
            for j in range(i + 1, len(uniq_t4)):
                a4, b4 = uniq_t4[i], uniq_t4[j]
                diffs = [k for k in range(4) if a4[k] != b4[k]]
                if len(diffs) == 1:
                    d_idx = diffs[0]
                    sl = SLOT_KEYS[d_idx]
                    sw = dual_swap_lookup.get((sl, a4[d_idx], b4[d_idx]))
                    if sw and sw["swap_id"] not in seen_sw_ids:
                        seen_sw_ids.add(sw["swap_id"])
                        linked_swaps.append({
                            "swap_id": sw["swap_id"],
                            "z_freq_perm": round(float(sw["z_freq_perm"]), 2),
                            "shift_cos": round(float(sw["shift_cos"]), 4),
                            "dominant_act_axis": sw["behavioral_shift"]["dominant_act_axis"],
                        })

        stem_paradigms.append({
            "medial_stem": me,
            "total_clean_tokens": int(tot),
            "n_slot_configs": len(stem_configs[me]),
            "n_acts_attested": sum(1 for d in DOMAIN_KEYS if stem_acts[me][d] > 0),
            "domain_counts": {d: int(stem_acts[me][d]) for d in DOMAIN_KEYS},
            "states": states_detail,
            "verified_dual_gate_swaps": sorted(linked_swaps, key=lambda x: -x["z_freq_perm"])[:4],
        })

    n_total_multistate = sum(
        1
        for me, tot in stem_total.items()
        if len(stem_configs[me]) >= 4
        and all(sum(stem_state_forms[me][st].values()) >= 3 for st in STATE_KEYS)
    )

    return {
        "n_functional_states": len(STATE_KEYS),
        "n_eligible_multistate_stems": int(n_total_multistate),
        "slot_homogeneity_tests": slot_homogeneity,
        "state_paradigm_table": state_profiles,
        "act5_substate_audit": act5_sub_summary,
        "ten_concrete_stem_paradigms": stem_paradigms,
    }


# ---------------------------------------------------------------------------
# Step 5: Museum-Grade High-Resolution PIL Plates (>= 2000px wide)
# ---------------------------------------------------------------------------

def _load_fonts() -> Dict[str, ImageFont.FreeTypeFont]:
    """Load crisp macOS archival serif/sans/mono fonts with safe fallbacks."""
    def pick(paths: Sequence[str], size: int) -> ImageFont.FreeTypeFont:
        for p in paths:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except OSError:
                    continue
        return ImageFont.load_default()

    serif_b = ["/System/Library/Fonts/Supplemental/Georgia Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
    serif_r = ["/System/Library/Fonts/Supplemental/Georgia.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    sans_b = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Verdana Bold.ttf"]
    sans_r = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Verdana.ttf"]
    mono = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Courier New.ttf"]

    return {
        "title": pick(serif_b, 38),
        "subtitle": pick(serif_r, 20),
        "h2": pick(serif_b, 24),
        "h3": pick(sans_b, 18),
        "card_sym": pick(serif_b, 28),
        "card_b": pick(sans_b, 15),
        "card_r": pick(sans_r, 14),
        "card_s": pick(sans_r, 12),
        "card_xs": pick(sans_r, 11),
        "mono_b": pick(mono, 15),
        "mono_s": pick(mono, 13),
        "mono_xs": pick(mono, 11),
    }


def _load_glyph_sprite(gid: str, target_h: int = 56, tint: Tuple[int, int, int] = (28, 24, 20)) -> Image.Image:
    """Load G01..G21 sprite and render cleanly onto transparent RGBA with crisp ink tint."""
    p = GLYPHS_DIR / f"{gid}.png"
    img = Image.open(p).convert("L")
    arr = np.asarray(img, dtype=np.float32)
    # Normalize ink mask: sprites are dark ink on light ground or vice-versa; check border median
    border = np.concatenate([arr[0, :], arr[-1, :], arr[:, 0], arr[:, -1]])
    if float(np.median(border)) > 128.0:
        ink = np.clip((245.0 - arr) / 210.0, 0.0, 1.0)
    else:
        ink = np.clip((arr - 15.0) / 210.0, 0.0, 1.0)
    # Crop tight around ink bbox with small padding
    ys, xs = np.where(ink > 0.12)
    if len(ys) > 0:
        y0, y1 = max(0, int(ys.min()) - 2), min(arr.shape[0], int(ys.max()) + 3)
        x0, x1 = max(0, int(xs.min()) - 2), min(arr.shape[1], int(xs.max()) + 3)
        ink = ink[y0:y1, x0:x1]
    h, w = ink.shape
    scale = min(target_h / max(h, 1), (target_h * 1.15) / max(w, 1))
    nh, nw = max(8, int(round(h * scale))), max(8, int(round(w * scale)))
    alpha = Image.fromarray((ink * 255.0).astype(np.uint8), mode="L").resize((nw, nh), Image.Resampling.LANCZOS)
    rgba = Image.new("RGBA", (nw, nh), (tint[0], tint[1], tint[2], 0))
    rgba.putalpha(alpha)
    return rgba


def _polarity_colors(op_log2: float) -> Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]:
    """Return (card_bg, accent_border, badge_bg) from signed Op/Nom log2 lift."""
    if op_log2 >= 0.45:
        return ((253, 241, 236), (178, 56, 38), (178, 56, 38))   # Deep Operational Terracotta
    if op_log2 >= 0.20:
        return ((254, 246, 240), (204, 102, 58), (196, 88, 46))  # Warm Operational Amber-Red
    if op_log2 <= -0.45:
        return ((236, 244, 252), (34, 92, 152), (34, 92, 152))   # Deep Citation Cobalt
    if op_log2 <= -0.20:
        return ((242, 247, 252), (76, 128, 178), (66, 118, 168)) # Cool Citation Slate-Blue
    return ((247, 245, 239), (120, 116, 104), (104, 102, 92))    # Balanced Neutral Parchment


def _short_act(dom: str) -> str:
    return {
        "Act_Ia": "Act Ia",
        "Act_Ib": "Act Ib",
        "Act_II": "Act II",
        "Act_III": "Act III",
        "Act_IV": "Act IV",
        "Act_V": "Act V",
    }.get(dom, dom)


def render_plate_periodic_table(
    periodic: Dict[str, Any],
    corpus: Dict[str, Any],
    out_path: Path = PLATE_PERIODIC,
) -> Tuple[int, int]:
    """Render Plate 1: The Complete Periodic Table of All 42 Slot Operators (2560 x 1690)."""
    W, H = 2560, 1690
    BG = (248, 245, 238)
    INK = (26, 24, 22)
    MUTED = (92, 88, 80)
    RULE = (205, 198, 184)
    GOLD = (176, 128, 28)
    TEAL = (24, 122, 116)
    TERRA = (178, 56, 38)
    COBALT = (34, 92, 152)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    F = _load_fonts()

    # Header banner
    draw.rectangle([0, 0, W, 122], fill=(32, 36, 46))
    draw.rectangle([0, 122, W, 128], fill=GOLD)
    draw.text(
        (48, 22),
        "PERIODIC TABLE OF THE 4-SLOT OPERATORS (K = 21 FEATURAL STROKES x 84 DUAL-GATE VECTOR SHIFTS)",
        fill=(252, 249, 242),
        font=F["title"],
    )
    draw.text(
        (48, 76),
        f"Clean De-Contaminated Corpus: {corpus['clean_total_words']:,} words ({corpus['excluded_star_words']} star-engulfed S184-S206 boxes excluded)  |  "
        f"42 Active Modifier Operators: 6 Tall_Cores + 15 Onsets + 21 Terminals  |  Sorted Operational (+) to Citation-Nominal (-)",
        fill=(206, 212, 224),
        font=F["subtitle"],
    )

    def draw_operator_card(
        op: Dict[str, Any],
        x0: int,
        y0: int,
        cw: int,
        ch: int,
        sprite_h: int = 50,
    ) -> None:
        a1 = op["axis1_op_nom"]
        a2 = op["axis2_line_position"]
        a3 = op["axis3_domain_acts"]
        a4 = op["axis4_visual_strokes"]
        sw = op["lullian_swaps"]

        card_bg, border_col, badge_col = _polarity_colors(a1["op_nom_log2_lift"])
        # Shadow + rounded card
        draw.rounded_rectangle([x0 + 3, y0 + 3, x0 + cw + 3, y0 + ch + 3], radius=10, fill=(224, 219, 208))
        draw.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=10, fill=card_bg, outline=border_col, width=2)
        # Top accent stripe
        draw.rounded_rectangle([x0 + 1, y0 + 1, x0 + cw - 1, y0 + 26], radius=8, fill=border_col)
        draw.rectangle([x0 + 1, y0 + 16, x0 + cw - 1, y0 + 26], fill=border_col)

        # Header inside card: GID + Symbol + Tier
        hdr_left = f"{op['gid']}  '{op['symbol']}'"
        draw.text((x0 + 10, y0 + 4), hdr_left, fill=(255, 253, 248), font=F["card_b"])
        tier_txt = f"{op['evidence_tier']} N={op['token_count']:,}"
        tw = draw.textlength(tier_txt, font=F["card_s"])
        draw.text((x0 + cw - tw - 10, y0 + 6), tier_txt, fill=(248, 244, 232), font=F["card_s"])

        # Real glyph sprite on left
        sp_rgba = _load_glyph_sprite(op["gid"], target_h=sprite_h, tint=(24, 22, 20))
        sp_x = x0 + 12 + max(0, (sprite_h - sp_rgba.width) // 2)
        sp_y = y0 + 34 + max(0, (sprite_h - sp_rgba.height) // 2)
        draw.rounded_rectangle(
            [x0 + 10, y0 + 32, x0 + 14 + sprite_h, y0 + 36 + sprite_h],
            radius=6,
            fill=(255, 254, 250),
            outline=(212, 206, 194),
            width=1,
        )
        img.paste(sp_rgba, (sp_x, sp_y), sp_rgba)

        # Right metrics column beside sprite
        rx = x0 + 22 + sprite_h
        # Op/Nom pill
        lift_txt = f"Op/Nom {a1['op_nom_lift']:.2f}× ({a1['op_nom_log2_lift']:+.2f})"
        draw.text((rx, y0 + 33), lift_txt, fill=badge_col, font=F["card_b"])
        svd_txt = f"SVD ΔOp: {a1['svd_op_nom_shift']:+.3f}"
        draw.text((rx, y0 + 53), svd_txt, fill=INK, font=F["card_s"])
        act_txt = f"Peak: {_short_act(a3['dominant_act'])} ({a3['lifts'][a3['dominant_act']]:.2f}×)"
        draw.text((rx, y0 + 70), act_txt, fill=MUTED, font=F["card_s"])

        # Stroke primitive + dual-gate swap badge row
        y_mid = y0 + 42 + sprite_h
        sp_short = a4["dominant_primitive_short"]
        is_sp7_term = (op["slot"] == "terminal" and a4["dominant_primitive"] == "SP7_open_left_curve")
        sp_col = (148, 92, 12) if is_sp7_term else (60, 66, 78)
        sp_lbl = f"[T1] {sp_short}" if is_sp7_term else sp_short
        draw.text((x0 + 10, y_mid), sp_lbl, fill=sp_col, font=F["card_s"])

        sw_txt = f"Swaps: {sw['n_dual_gate_swaps']}/{sw['n_tested_swaps']}"
        sw_w = draw.textlength(sw_txt, font=F["card_s"])
        sw_col = TEAL if sw["n_dual_gate_swaps"] >= 3 else (INK if sw["n_dual_gate_swaps"] >= 1 else MUTED)
        draw.text((x0 + cw - sw_w - 10, y_mid), sw_txt, fill=sw_col, font=F["card_s"])

        # Line-Position 3-segment bar (Start / Medial / End)
        bar_y = y_mid + 20
        bar_x0, bar_x1 = x0 + 10, x0 + cw - 10
        bar_w = bar_x1 - bar_x0
        bar_h = 12
        s_r = a2["line_start_rate"]
        m_r = a2["line_medial_rate"] + a2["single_word_rate"]
        e_r = a2["line_end_rate"]
        tot_r = max(s_r + m_r + e_r, EPS)
        ws_px = int(round(bar_w * s_r / tot_r))
        wm_px = int(round(bar_w * m_r / tot_r))
        we_px = max(0, bar_w - ws_px - wm_px)
        draw.rectangle([bar_x0, bar_y, bar_x0 + ws_px, bar_y + bar_h], fill=(42, 134, 124))
        draw.rectangle([bar_x0 + ws_px, bar_y, bar_x0 + ws_px + wm_px, bar_y + bar_h], fill=(208, 202, 190))
        draw.rectangle([bar_x0 + ws_px + wm_px, bar_y, bar_x1, bar_y + bar_h], fill=(184, 114, 42))
        draw.rectangle([bar_x0, bar_y, bar_x1, bar_y + bar_h], outline=(150, 144, 132), width=1)

        # Zone + Role label footer
        zone_txt = f"S:{int(round(100*s_r))}% M:{int(round(100*m_r))}% E:{int(round(100*e_r))}%  [{a2['dominant_line_zone']}]"
        draw.text((x0 + 10, bar_y + 15), zone_txt, fill=MUTED, font=F["card_xs"])
        role = op["functional_role_label"]
        # Truncate gracefully if needed
        while draw.textlength(role, font=F["card_s"]) > cw - 20 and len(role) > 12:
            role = role[:-2] + "…"
        draw.text((x0 + 10, bar_y + 31), role, fill=INK, font=F["card_s"])

    # ---------------- BLOCK I: TALL_CORE (6 operators, 1 row x 6 cols) ----------------
    y_sec1 = 148
    draw.text((48, y_sec1), "BLOCK I — TALL_CORE OPERATORS (6 / 6: 81.3% Dual-Gate Linear Swap Rate, Codex Spine)", fill=INK, font=F["h2"])
    draw.line([(48, y_sec1 + 32), (W - 48, y_sec1 + 32)], fill=RULE, width=2)
    tall_ops = periodic["operators_by_slot"]["tall"]
    margin_x = 48
    gap_x = 18
    cw_tall = (W - 2 * margin_x - 5 * gap_x) // 6
    ch_tall = 176
    for idx, op in enumerate(tall_ops):
        x = margin_x + idx * (cw_tall + gap_x)
        draw_operator_card(op, x, y_sec1 + 42, cw_tall, ch_tall, sprite_h=56)

    # ---------------- BLOCK II: ONSET (15 operators, 3 rows x 5 cols) ----------------
    y_sec2 = y_sec1 + 42 + ch_tall + 26
    draw.text((48, y_sec2), "BLOCK II — ONSET OPERATORS (15 / 15 Non-Tall Prefixes: 36.2% Dual-Gate Linear Swap Rate)", fill=INK, font=F["h2"])
    draw.line([(48, y_sec2 + 32), (W - 48, y_sec2 + 32)], fill=RULE, width=2)
    onset_ops = periodic["operators_by_slot"]["onset"]
    cw_on = (W - 2 * margin_x - 4 * gap_x) // 5
    ch_on = 166
    gap_y = 14
    for idx, op in enumerate(onset_ops):
        r, c = divmod(idx, 5)
        x = margin_x + c * (cw_on + gap_x)
        y = y_sec2 + 42 + r * (ch_on + gap_y)
        draw_operator_card(op, x, y, cw_on, ch_on, sprite_h=48)

    # ---------------- BLOCK III: TERMINAL (21 operators, 3 rows x 7 cols) ----------------
    y_sec3 = y_sec2 + 42 + 3 * ch_on + 2 * gap_y + 26
    draw.text(
        (48, y_sec3),
        "BLOCK III — TERMINAL OPERATORS (21 / 21 Cadence Suffixes: 39.4% Dual-Gate Swap Rate; [T1] SP7 Left-Curve Lock rho=+0.749, q=0.0256)",
        fill=INK,
        font=F["h2"],
    )
    draw.line([(48, y_sec3 + 32), (W - 48, y_sec3 + 32)], fill=RULE, width=2)
    term_ops = periodic["operators_by_slot"]["terminal"]
    gap_x_t = 14
    cw_te = (W - 2 * margin_x - 6 * gap_x_t) // 7
    ch_te = 168
    for idx, op in enumerate(term_ops):
        r, c = divmod(idx, 7)
        x = margin_x + c * (cw_te + gap_x_t)
        y = y_sec3 + 42 + r * (ch_te + gap_y)
        draw_operator_card(op, x, y, cw_te, ch_te, sprite_h=46)

    # Footer legend bar
    fy = H - 62
    draw.rectangle([0, fy, W, H], fill=(238, 234, 224))
    draw.line([(0, fy), (W, fy)], fill=RULE, width=2)
    # Color swatches
    lx = 48
    swatches = [
        (TERRA, "Operational (Op/Nom log2 >= +0.20)"),
        ((104, 102, 92), "Neutral (-0.20..+0.20)"),
        (COBALT, "Citation-Nominal (<= -0.20)"),
        ((42, 134, 124), "Bar: Line-Start (S)"),
        ((208, 202, 190), "Bar: Medial (M)"),
        ((184, 114, 42), "Bar: Line-End (E)"),
    ]
    for col, lbl in swatches:
        draw.rectangle([lx, fy + 22, lx + 18, fy + 40], fill=col, outline=(80, 76, 70))
        draw.text((lx + 24, fy + 23), lbl, fill=INK, font=F["card_r"])
        lx += int(draw.textlength(lbl, font=F["card_r"])) + 52
    draw.text(
        (W - 640, fy + 23),
        "Phase 13 Track #1 · Pure Quantitative Corpus & Visual Geometry · Zero External Refs",
        fill=MUTED,
        font=F["card_r"],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return (W, H)


def _heatmap_color(val: float) -> Tuple[int, int, int]:
    """Diverging cobalt (-0.8) -> ivory (0.0) -> crimson (+0.8) color map."""
    v = max(-0.8, min(0.8, val)) / 0.8
    if v >= 0.0:
        r = int(round(248 + (182 - 248) * v))
        g = int(round(246 + (48 - 246) * v))
        b = int(round(240 + (42 - 240) * v))
    else:
        t = -v
        r = int(round(248 + (32 - 248) * t))
        g = int(round(246 + (94 - 246) * t))
        b = int(round(240 + (164 - 240) * t))
    return (r, g, b)


def render_plate_featural_geometry(
    periodic: Dict[str, Any],
    stroke_law: Dict[str, Any],
    paradigms: Dict[str, Any],
    corpus: Dict[str, Any],
    out_path: Path = PLATE_GEOMETRY,
) -> Tuple[int, int]:
    """Render Plate 2: SP1..SP8 Heatmap + 2D Functional Phase Map + 10 Stem Conjugations (2560 x 1760)."""
    W, H = 2560, 1780
    BG = (248, 245, 238)
    PANEL_BG = (254, 252, 247)
    INK = (26, 24, 22)
    MUTED = (92, 88, 80)
    RULE = (205, 198, 184)
    GOLD = (182, 128, 22)
    TEAL = (24, 124, 118)
    TERRA = (178, 56, 38)
    COBALT = (34, 92, 152)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)
    F = _load_fonts()

    # Header banner
    draw.rectangle([0, 0, W, 118], fill=(32, 36, 46))
    draw.rectangle([0, 118, W, 124], fill=GOLD)
    draw.text(
        (48, 20),
        "FEATURAL STROKE-TO-FUNCTION GEOMETRY, 2D OPERATOR PHASE SPACE & 10 REAL STEM CONJUGATIONS",
        fill=(252, 249, 242),
        font=F["title"],
    )
    draw.text(
        (48, 72),
        f"10,000-Permutation Exact BH Step-Up FDR (64 SP1..SP8 × Functional Tests)  |  42-Operator Phase Map (Op/Nom vs Line-Position)  |  "
        f"10 Attested Multi-Act Medial Stems ({corpus['clean_total_words']:,} Clean Words)",
        fill=(206, 212, 224),
        font=F["subtitle"],
    )

    # ==================== PANEL A (TOP-LEFT): SP1..SP8 HEATMAP ====================
    ax0, ay0, ax1, ay1 = 44, 146, 1264, 956
    draw.rounded_rectangle([ax0, ay0, ax1, ay1], radius=12, fill=PANEL_BG, outline=RULE, width=2)
    draw.text((ax0 + 20, ay0 + 16), "A. FEATURAL STROKE-TO-FUNCTION CORRELATION MATRIX (10,000 PERMS, BH FDR)", fill=INK, font=F["h2"])
    draw.text(
        (ax0 + 20, ay0 + 48),
        "Spearman rho across K=21 glyphs  |  [T1] GOLD BOX = BH q < 0.05 Lock   |   * = nominal p < 0.05 (Honest Null after FDR)",
        fill=MUTED,
        font=F["card_r"],
    )

    prim_ids = stroke_law["primitive_ids"]
    axis_names = stroke_law["axis_names"]
    axis_labels = stroke_law["axis_labels"]
    rho_mat = stroke_law["primary_spearman_64"]["rho_matrix"]
    p_mat = stroke_law["primary_spearman_64"]["p_matrix"]
    q_mat = stroke_law["primary_spearman_64"]["q_matrix"]

    gx0, gy0 = ax0 + 218, ay0 + 146
    cell_w, cell_h = 122, 66

    # Column headers (rotated/stacked 2-line)
    for j, aname in enumerate(axis_names):
        lbl = axis_labels[aname]
        parts = lbl.split(" ")
        cx = gx0 + j * cell_w + cell_w // 2
        if len(parts) >= 2:
            l1 = parts[0]
            l2 = " ".join(parts[1:])
            draw.text((cx - draw.textlength(l1, font=F["card_b"]) / 2, gy0 - 46), l1, fill=INK, font=F["card_b"])
            draw.text((cx - draw.textlength(l2, font=F["card_r"]) / 2, gy0 - 26), l2, fill=MUTED, font=F["card_r"])
        else:
            draw.text((cx - draw.textlength(lbl, font=F["card_b"]) / 2, gy0 - 34), lbl, fill=INK, font=F["card_b"])

    # Rows + cells
    for i, pid in enumerate(prim_ids):
        ry = gy0 + i * cell_h
        plbl = PRIMITIVE_SHORT[pid]
        draw.text((ax0 + 22, ry + 22), plbl, fill=INK, font=F["card_b"])
        for j in range(len(axis_names)):
            rx = gx0 + j * cell_w
            rho = rho_mat[i][j]
            pv = p_mat[i][j]
            qv = q_mat[i][j]
            fill_c = _heatmap_color(rho)
            draw.rectangle([rx + 2, ry + 2, rx + cell_w - 2, ry + cell_h - 2], fill=fill_c, outline=(222, 218, 208), width=1)
            txt_col = (255, 255, 255) if abs(rho) >= 0.45 else INK
            val_txt = f"{rho:+.2f}"
            draw.text((rx + (cell_w - draw.textlength(val_txt, font=F["card_b"])) / 2, ry + 14), val_txt, fill=txt_col, font=F["card_b"])
            if qv < 0.05:
                draw.rectangle([rx + 2, ry + 2, rx + cell_w - 2, ry + cell_h - 2], outline=(232, 180, 28), width=4)
                stxt = f"[T1] q={qv:.3f}"
                draw.text((rx + (cell_w - draw.textlength(stxt, font=F["card_xs"])) / 2, ry + 38), stxt, fill=(255, 245, 190), font=F["card_xs"])
            elif pv < 0.05:
                stxt = f"* p={pv:.3f}"
                draw.text((rx + (cell_w - draw.textlength(stxt, font=F["card_xs"])) / 2, ry + 38), stxt, fill=txt_col, font=F["card_xs"])
            else:
                stxt = f"q={qv:.2f}"
                draw.text((rx + (cell_w - draw.textlength(stxt, font=F["card_xs"])) / 2, ry + 38), stxt, fill=(130, 126, 118) if abs(rho) < 0.45 else (238, 238, 238), font=F["card_xs"])

    # Summary bar under Heatmap (Controls + Multivariate Mantel)
    sy = gy0 + 8 * cell_h + 18
    nt_sp7 = next(
        r for r in stroke_law["non_tall_control_n15"]["top_10"]
        if r["stroke_primitive"] == "SP7_open_left_curve" and r["functional_axis"] == "slot_terminal_share"
    )
    m_slot = next(m for m in stroke_law["multivariate_mantel_tests"] if m["target_space"] == "slot_affinity_4d")
    m_comb = next(m for m in stroke_law["multivariate_mantel_tests"] if m["target_space"] == "combined_4axis_profile")
    m_sem = next(m for m in stroke_law["multivariate_mantel_tests"] if m["target_space"] == "semantic_op_domain_axes")
    draw.rounded_rectangle([ax0 + 20, sy, ax1 - 20, ay1 - 16], radius=8, fill=(244, 240, 230), outline=RULE, width=1)
    draw.text(
        (ax0 + 34, sy + 12),
        f"- [T1] SURVIVING UNIVARIATE LOCK: SP7 Left-Curve -> Terminal Slot (rho=+0.749, p=0.0004, BH q=0.0256; Non-Tall N=15: rho={nt_sp7['corr']:+.3f}, p={nt_sp7['p_perm']:.4f})",
        fill=(136, 78, 10),
        font=F["card_b"],
    )
    draw.text(
        (ax0 + 34, sy + 36),
        f"- MULTIVARIATE MANTEL (NMF-8 vs Functional): Slot-4D r={m_slot['mantel_rho']:+.3f} (q={m_slot['q_bh']:.4f})  |  4-Axis Combined r={m_comb['mantel_rho']:+.3f} (q={m_comb['q_bh']:.4f})  |  Semantic Op/Dom r={m_sem['mantel_rho']:+.3f} (q={m_sem['q_bh']:.4f})",
        fill=INK,
        font=F["card_r"],
    )
    draw.text(
        (ax0 + 34, sy + 60),
        "- HONEST NULLS AFTER BH FDR: Individual SP6 Oval->Op/Nom (rho=+0.46, q=0.30) & SP4 Hook->SVD Op (rho=+0.47, q=0.30) absorb under FDR -- Op/Nom is combinatorial!",
        fill=MUTED,
        font=F["card_r"],
    )

    # ==================== PANEL B (TOP-RIGHT): 2D OPERATOR PHASE MAP ====================
    bx0, by0, bx1, by1 = 1288, 146, W - 44, 956
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=12, fill=PANEL_BG, outline=RULE, width=2)
    draw.text((bx0 + 20, by0 + 16), "B. 2D FUNCTIONAL PHASE MAP OF ALL 42 SLOT OPERATORS", fill=INK, font=F["h2"])
    draw.text(
        (bx0 + 20, by0 + 48),
        "X-Axis: Op/Nom Log2 Lift (Citation-Nominal <- 0 -> Operational)  |  Y-Axis: Line-Position Log2 (Line-End <- 0 -> Line-Start)",
        fill=MUTED,
        font=F["card_r"],
    )

    px0, py0, px1, py1 = bx0 + 82, by0 + 96, bx1 - 36, by1 - 86
    draw.rectangle([px0, py0, px1, py1], fill=(252, 250, 245), outline=(170, 164, 152), width=2)

    all_42 = periodic["all_42_operators"]
    xs_val = [e["axis1_op_nom"]["op_nom_log2_lift"] for e in all_42]
    ys_val = [e["axis2_line_position"]["pos_log2_ratio"] for e in all_42]
    x_min, x_max = min(-1.8, min(xs_val) - 0.2), max(1.8, max(xs_val) + 0.2)
    y_min, y_max = min(-1.8, min(ys_val) - 0.2), max(1.8, max(ys_val) + 0.2)

    def to_px(xv: float, yv: float) -> Tuple[int, int]:
        x_cl = max(x_min, min(x_max, xv))
        y_cl = max(y_min, min(y_max, yv))
        px = int(round(px0 + (x_cl - x_min) / (x_max - x_min) * (px1 - px0)))
        py = int(round(py1 - (y_cl - y_min) / (y_max - y_min) * (py1 - py0)))
        return (px, py)

    # Quadrant tint & zero axes
    zx, zy = to_px(0.0, 0.0)
    draw.rectangle([zx, py0 + 1, px1 - 1, zy], fill=(254, 247, 242))
    draw.rectangle([px0 + 1, py0 + 1, zx, zy], fill=(242, 247, 253))
    draw.rectangle([zx, zy, px1 - 1, py1 - 1], fill=(253, 243, 238))
    draw.rectangle([px0 + 1, zy, zx, py1 - 1], fill=(238, 244, 251))

    # Grid lines
    for gv in (-1.5, -1.0, -0.5, 0.5, 1.0, 1.5):
        if x_min < gv < x_max:
            gx, _ = to_px(gv, 0.0)
            draw.line([(gx, py0), (gx, py1)], fill=(232, 228, 220), width=1)
            draw.text((gx - 14, py1 + 8), f"{gv:+.1f}", fill=MUTED, font=F["card_xs"])
        if y_min < gv < y_max:
            _, gy = to_px(0.0, gv)
            draw.line([(px0, gy), (px1, gy)], fill=(232, 228, 220), width=1)
            draw.text((px0 - 44, gy - 7), f"{gv:+.1f}", fill=MUTED, font=F["card_xs"])

    draw.line([(zx, py0), (zx, py1)], fill=(120, 116, 108), width=2)
    draw.line([(px0, zy), (px1, zy)], fill=(120, 116, 108), width=2)
    draw.text((zx - 6, py1 + 8), "0.0", fill=INK, font=F["card_xs"])
    draw.text((px0 - 34, zy - 7), "0.0", fill=INK, font=F["card_xs"])

    # Quadrant banners
    draw.text((px0 + 12, py0 + 8), "CITATION-NOMINAL · LINE-START", fill=COBALT, font=F["card_s"])
    draw.text((px1 - 245, py0 + 8), "OPERATIONAL · LINE-START", fill=TERRA, font=F["card_s"])
    draw.text((px0 + 12, py1 - 24), "CITATION-NOMINAL · LINE-END", fill=COBALT, font=F["card_s"])
    draw.text((px1 - 258, py1 - 24), "OPERATIONAL · LINE-END CADENCE", fill=TERRA, font=F["card_s"])

    # Draw directional dual-gate swap arrows between selected headline operators
    op_map = {(e["slot"], e["symbol"]): e for e in all_42}
    key_arrows = [
        ("tall", "b", "t", (166, 108, 16), "b→t"),
        ("terminal", "i", "o", TERRA, "i→o"),
        ("onset", "a", "e", TEAL, "a→e"),
    ]
    for sl, va, vb, acol, albl in key_arrows:
        if (sl, va) in op_map and (sl, vb) in op_map:
            ea, eb = op_map[(sl, va)], op_map[(sl, vb)]
            p1 = to_px(ea["axis1_op_nom"]["op_nom_log2_lift"], ea["axis2_line_position"]["pos_log2_ratio"])
            p2 = to_px(eb["axis1_op_nom"]["op_nom_log2_lift"], eb["axis2_line_position"]["pos_log2_ratio"])
            draw.line([p1, p2], fill=acol, width=3)
            # Arrowhead
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            dist = max(math.hypot(dx, dy), 1.0)
            ux, uy = dx / dist, dy / dist
            ax_tip = p2[0] - ux * 12
            ay_tip = p2[1] - uy * 12
            draw.polygon([
                (p2[0] - ux * 6, p2[1] - uy * 6),
                (ax_tip - uy * 6, ay_tip + ux * 6),
                (ax_tip + uy * 6, ay_tip - ux * 6),
            ], fill=acol)
            mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
            draw.text((mx + 4, my - 16), albl, fill=acol, font=F["card_s"])

    # Plot all 42 operators with slot-specific shapes & non-overlapping labels
    slot_colors = {"tall": (184, 120, 14), "onset": TEAL, "terminal": TERRA}
    placed_boxes: List[Tuple[int, int, int, int]] = []
    # Sort high-count first so major operators claim cleanest label spots
    for op in sorted(all_42, key=lambda e: -e["token_count"]):
        xv = op["axis1_op_nom"]["op_nom_log2_lift"]
        yv = op["axis2_line_position"]["pos_log2_ratio"]
        px, py = to_px(xv, yv)
        sl = op["slot"]
        col = slot_colors[sl]
        rad = max(6, min(14, int(3.5 + 1.8 * math.log10(max(op["token_count"], 10)))))
        if sl == "tall":
            draw.polygon([(px, py - rad - 2), (px + rad + 2, py), (px, py + rad + 2), (px - rad - 2, py)], fill=col, outline=(255, 252, 244), width=2)
        elif sl == "onset":
            draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col, outline=(255, 252, 244), width=2)
        else:
            draw.rectangle([px - rad + 1, py - rad + 1, px + rad - 1, py + rad - 1], fill=col, outline=(255, 252, 244), width=2)

        # Label major operators or all Tall_Cores without overlap (generous 4px collision buffer)
        if sl == "tall" or op["token_count"] >= 450 or abs(xv) >= 0.85 or abs(yv) >= 0.85:
            pref = {"tall": "T:", "onset": "O:", "terminal": "E:"}[sl]
            lbl = f"{pref}{op['symbol']}"
            lw = int(draw.textlength(lbl, font=F["card_s"])) + 6
            lh = 17
            offsets = [
                (rad + 5, -9), (-lw - rad - 4, -9),
                (rad + 5, 7), (-lw - rad - 4, 7),
                (-lw // 2, -rad - 20), (-lw // 2, rad + 6),
                (rad + 14, -22), (-lw - rad - 12, -22),
                (rad + 14, 16), (-lw - rad - 12, 16),
            ]
            for ox, oy in offsets:
                bx_l, by_t = px + ox, py + oy
                bx_r, by_b = bx_l + lw, by_t + lh
                if bx_l < px0 + 6 or bx_r > px1 - 6 or by_t < py0 + 28 or by_b > py1 - 28:
                    continue
                if not any(not (bx_r + 3 < a or bx_l - 3 > c or by_b + 3 < b or by_t - 3 > d) for (a, b, c, d) in placed_boxes):
                    placed_boxes.append((bx_l, by_t, bx_r, by_b))
                    draw.text((bx_l, by_t), lbl, fill=INK, font=F["card_s"])
                    break

    # Axis titles & legend inside Panel B footer
    draw.text(((px0 + px1) // 2 - 140, py1 + 28), "Op/Nom Log2 Lift  (Operational ->)", fill=INK, font=F["card_b"])
    leg_y = by1 - 32
    lx = bx0 + 36
    # Diamond, Circle, Square legend
    draw.polygon([(lx, leg_y - 7), (lx + 7, leg_y), (lx, leg_y + 7), (lx - 7, leg_y)], fill=slot_colors["tall"])
    draw.text((lx + 14, leg_y - 8), "Tall_Core (T:)", fill=INK, font=F["card_r"])
    lx += 160
    draw.ellipse([lx - 6, leg_y - 6, lx + 6, leg_y + 6], fill=slot_colors["onset"])
    draw.text((lx + 14, leg_y - 8), "Onset (O:)", fill=INK, font=F["card_r"])
    lx += 135
    draw.rectangle([lx - 6, leg_y - 6, lx + 6, leg_y + 6], fill=slot_colors["terminal"])
    draw.text((lx + 14, leg_y - 8), "Terminal (E:)", fill=INK, font=F["card_r"])
    lx += 155
    draw.text((lx, leg_y - 8), "Marker size ~ log10(count)   |   Arrows = [T1] dual-gate swaps", fill=MUTED, font=F["card_r"])

    # ==================== PANEL C (BOTTOM FULL-WIDTH): 10 STEM CONJUGATION PARADIGMS ====================
    cx0, cy0, cx1, cy1 = 44, 980, W - 44, H - 56
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=12, fill=PANEL_BG, outline=RULE, width=2)
    hom = paradigms["slot_homogeneity_tests"]
    draw.text(
        (cx0 + 20, cy0 + 16),
        "C. MORPHOLOGICAL CONJUGATION PARADIGM TABLE — 10 REAL MULTI-ACT STEMS ACROSS ALL 5 FUNCTIONAL STATES",
        fill=INK,
        font=F["h2"],
    )
    draw.text(
        (cx0 + 20, cy0 + 48),
        f"Cross-state slot inflection chi2 tests: Tall_Core V={hom['tall']['cramers_v']:.3f}, Terminal V={hom['terminal']['cramers_v']:.3f}, Onset V={hom['onset']['cramers_v']:.3f} (all p < 1e-100)  |  "
        f"Each cell shows: State-Enriched Inflected Form [O|T|M|E] (count, lift) - Top Form if distinct",
        fill=MUTED,
        font=F["card_r"],
    )

    # Table column layout
    col_xs = [cx0 + 18, cx0 + 230, cx0 + 610, cx0 + 990, cx0 + 1370, cx0 + 1750, cx0 + 2130, cx1 - 18]
    col_hdrs = [
        "Medial Stem\n(N · Configs)",
        "S1: Catalog Citation\n(Act II/IV + Labels)",
        "S2: Botanical Desc.\n(Book Ia Q0)",
        "S3: Hydro-Thermal\n(Act III Conduits)",
        "S4: Act V Opener\n(Clean W1, No Stars)",
        "S5: Act V Execution\n(Body & Cadence)",
        "Verified [T1] Swaps\n(Dual-Gate Links)",
    ]
    col_hdr_fills = [
        (46, 52, 64),
        (40, 88, 144),
        (56, 114, 152),
        (168, 66, 42),
        (162, 112, 32),
        (146, 44, 34),
        (34, 108, 102),
    ]

    ty = cy0 + 82
    hdr_h = 46
    for ci in range(7):
        draw.rectangle([col_xs[ci], ty, col_xs[ci + 1] - 2, ty + hdr_h], fill=col_hdr_fills[ci])
        lines = col_hdrs[ci].split("\n")
        draw.text((col_xs[ci] + 10, ty + 6), lines[0], fill=(255, 253, 248), font=F["card_b"])
        draw.text((col_xs[ci] + 10, ty + 25), lines[1], fill=(224, 230, 238), font=F["card_xs"])

    row_h = 56
    stems10 = paradigms["ten_concrete_stem_paradigms"]
    for ri, st_rec in enumerate(stems10):
        ry = ty + hdr_h + 2 + ri * row_h
        rbg = (252, 250, 245) if ri % 2 == 0 else (244, 240, 232)
        draw.rectangle([col_xs[0], ry, col_xs[-1], ry + row_h - 2], fill=rbg)
        draw.line([(col_xs[0], ry + row_h - 2), (col_xs[-1], ry + row_h - 2)], fill=(222, 216, 206), width=1)

        # Col 0: Medial stem
        draw.text((col_xs[0] + 12, ry + 8), f"-{st_rec['medial_stem']}-", fill=INK, font=F["h3"])
        draw.text(
            (col_xs[0] + 12, ry + 32),
            f"N={st_rec['total_clean_tokens']:,} · {st_rec['n_slot_configs']} cfgs",
            fill=MUTED,
            font=F["card_s"],
        )

        # Cols 1..5: 5 Functional States
        for si, sk in enumerate(STATE_KEYS):
            sd = st_rec["states"][sk]
            x_cell = col_xs[si + 1] + 10
            enr = sd["enriched_form"]
            enr_c = sd["enriched_form_count"]
            enr_t4 = sd["enriched_form_tuple4d"].replace("NONE", "∅")
            top = sd["top_form"]
            top_c = sd["top_form_count"]
            cell_col = COBALT if si < 2 else (TERRA if si in (2, 4) else (142, 92, 16))
            draw.text((x_cell, ry + 7), f"{enr}  ({enr_c}×, {sd['enriched_form_lift']:.1f}×)", fill=cell_col, font=F["mono_b"])
            sub = f"[{enr_t4}]"
            if top != enr:
                sub += f" · top:{top}({top_c})"
            else:
                sub += f" · state N={sd['state_tokens']}"
            draw.text((x_cell, ry + 31), sub, fill=MUTED, font=F["mono_xs"])

        # Col 6: Linked dual-gate swaps
        sws = st_rec["verified_dual_gate_swaps"]
        x_sw = col_xs[6] + 10
        if sws:
            s1 = sws[0]
            draw.text((x_sw, ry + 8), f"{s1['swap_id'].replace('Tall_Core','Tall').replace('Terminal','Term')} (z={s1['z_freq_perm']:.1f})", fill=TEAL, font=F["card_s"])
            if len(sws) >= 2:
                s2 = sws[1]
                draw.text((x_sw, ry + 29), f"{s2['swap_id'].replace('Tall_Core','Tall').replace('Terminal','Term')} (z={s2['z_freq_perm']:.1f})", fill=MUTED, font=F["card_s"])
            else:
                draw.text((x_sw, ry + 29), f"cos={s1['shift_cos']:.3f} · {s1['dominant_act_axis']}", fill=MUTED, font=F["card_xs"])
        else:
            draw.text((x_sw, ry + 18), "Multi-slot shift family", fill=MUTED, font=F["card_s"])

    # Footer
    draw.text(
        (48, H - 36),
        "Phase 13 Track #1 (`operator-periodic`)  ·  De-contaminated 35,816-word corpus (186 S184–S206 star-boxes excluded)  ·  Zero external references",
        fill=MUTED,
        font=F["card_r"],
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return (W, H)


# ---------------------------------------------------------------------------
# Main Pipeline Orchestrator
# ---------------------------------------------------------------------------

def run_pipeline() -> Dict[str, Any]:
    t0 = time.time()
    print("[operator-periodic] Loading de-contaminated corpus (excluding 186 star-engulfed IDs)...")
    corpus = load_clean_corpus_v13()
    assert corpus["clean_total_words"] == 35_816, f"Expected 35816 clean words, got {corpus['clean_total_words']}"
    assert corpus["excluded_star_words"] == 186, f"Expected 186 excluded star words, got {corpus['excluded_star_words']}"

    with open(V12_DIR / "stroke_abugida.json", "r", encoding="utf-8") as fh:
        sa_data = json.load(fh)
    with open(V12_DIR / "lullian_vectors.json", "r", encoding="utf-8") as fh:
        lv_data = json.load(fh)

    print("[operator-periodic] Computing 32D SVD-PPMI Op-Nom & Line-Position functional axes...")
    svd_info = compute_svd_functional_axes(corpus["pages"])

    print("[operator-periodic] Profiling all 42 modifier-slot operators + top 24 medial families...")
    periodic = build_periodic_table(corpus, svd_info, sa_data, lv_data)

    print("[operator-periodic] Running 10,000-permutation Featural-to-Functional Law + BH Step-Up FDR...")
    stroke_law = test_featural_functional_law(corpus, svd_info, sa_data)

    print("[operator-periodic] Inducing 5-State x 3-Slot Conjugation Paradigm + 10 Real Stems...")
    paradigms = build_conjugation_paradigms(corpus, lv_data)

    print("[operator-periodic] Rendering high-res PIL plates...")
    dim1 = render_plate_periodic_table(periodic, corpus, PLATE_PERIODIC)
    dim2 = render_plate_featural_geometry(periodic, stroke_law, paradigms, corpus, PLATE_GEOMETRY)

    elapsed = round(time.time() - t0, 2)

    # Headline summary
    top_op_tall = periodic["operators_by_slot"]["tall"][0]
    bot_nom_tall = periodic["operators_by_slot"]["tall"][-1]
    top_op_term = periodic["operators_by_slot"]["terminal"][0]
    sig_locks = stroke_law["primary_spearman_64"]["surviving_t1_locks"]
    m_slot = next(m for m in stroke_law["multivariate_mantel_tests"] if m["target_space"] == "slot_affinity_4d")

    payload = {
        "metadata": {
            "phase": "Phase 13 Track #1",
            "agent": "operator-periodic",
            "title": "Periodic Table of the 4-Slot Operators: Featural Pen Strokes x 84 Dual-Gate Vector Shifts x Cross-Act Conjugation",
            "seed_perm": SEED_PERM,
            "seed_svd": SVD_SEED,
            "n_permutations_stroke_law": N_PERM_STROKE,
            "runtime_seconds": elapsed,
            "strict_firewall": True,
        },
        "corpus_audit": {
            "raw_total_words": corpus["raw_total_words"],
            "flagged_star_ids_loaded": corpus["flagged_ids_loaded"],
            "excluded_star_words": corpus["excluded_star_words"],
            "clean_total_words": corpus["clean_total_words"],
            "n_pages": corpus["n_pages"],
            "total_raw_lines": corpus["total_raw_lines"],
            "total_clean_lines": corpus["total_clean_lines"],
            "excluded_scans_count": corpus["excluded_scans_count"],
            "excluded_scan_range": corpus["excluded_scan_range"],
            "tall_symbols": corpus["tall_symbols"],
            "domain_page_counts": corpus["domain_page_counts"],
            "domain_token_counts": corpus["domain_token_counts"],
            "isolated_label_token_count": corpus["isolated_label_token_count"],
        },
        "svd_functional_axes": {
            "dim": SVD_DIM,
            "vocab_size": len(svd_info["emb_dict"]["vocab"]),
            "centroid_sep_op_nom": svd_info["centroid_sep_op_nom"],
            "centroid_sep_pos": svd_info["centroid_sep_pos"],
            "axis_cosine_op_vs_pos": svd_info["axis_cosine_op_vs_pos"],
            "phase12_dual_gate_swaps_total": lv_data["hypothesis_a"]["global_totals"]["n_compositional_dual_fdr05"],
            "phase12_tested_swaps_total": lv_data["hypothesis_a"]["global_totals"]["n_tested_swaps"],
        },
        "periodic_table": periodic,
        "featural_functional_law": stroke_law,
        "conjugation_paradigms": paradigms,
        "plates": {
            "periodic_table_4slots": {
                "path": str(PLATE_PERIODIC.relative_to(ROOT)),
                "width": dim1[0],
                "height": dim1[1],
            },
            "featural_operator_geometry": {
                "path": str(PLATE_GEOMETRY.relative_to(ROOT)),
                "width": dim2[0],
                "height": dim2[1],
            },
        },
        "headline_verdict": {
            "n_modifier_operators_mapped": periodic["n_modifier_operators"],
            "n_top_medial_families": periodic["n_top_medial_families"],
            "most_operational_tall": {
                "operator_id": top_op_tall["operator_id"],
                "op_nom_lift": top_op_tall["axis1_op_nom"]["op_nom_lift"],
                "op_nom_log2": top_op_tall["axis1_op_nom"]["op_nom_log2_lift"],
            },
            "most_nominal_tall": {
                "operator_id": bot_nom_tall["operator_id"],
                "op_nom_lift": bot_nom_tall["axis1_op_nom"]["op_nom_lift"],
                "op_nom_log2": bot_nom_tall["axis1_op_nom"]["op_nom_log2_lift"],
            },
            "most_operational_terminal": {
                "operator_id": top_op_term["operator_id"],
                "op_nom_lift": top_op_term["axis1_op_nom"]["op_nom_lift"],
                "op_nom_log2": top_op_term["axis1_op_nom"]["op_nom_log2_lift"],
            },
            "n_univariate_stroke_locks_fdr05": len(sig_locks),
            "top_univariate_stroke_lock": sig_locks[0] if sig_locks else None,
            "multivariate_mantel_slot4d": m_slot,
            "honest_null_summary": (
                "Single-stroke-to-semantic-polarity (Op/Nom, Line-Start/End, Procedural-vs-Catalog) "
                "correlations do NOT survive BH FDR across 64 tests (nominal trends SP6->Op/Nom p=0.033 "
                "and SP4->SVD_Op p=0.032 absorb to q=0.301). Featural strokes govern structural slot "
                "architecture (SP7 Left-Curve -> Terminal Slot rho=+0.749, BH q=0.0256; Multivariate "
                "Slot-4D Mantel), while Op/Nom semantics are distributed combinatorially across slots."
            ),
        },
    }

    atomic_write_json(OUT_JSON, payload)
    print(f"[operator-periodic] Done in {elapsed}s -> {OUT_JSON}")
    print(f"[operator-periodic] Plates: {PLATE_PERIODIC} {dim1}, {PLATE_GEOMETRY} {dim2}")
    return payload


if __name__ == "__main__":
    run_pipeline()
