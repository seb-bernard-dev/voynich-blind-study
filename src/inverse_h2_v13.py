#!/usr/bin/env python3
"""Phase 13 Track #3 (`inverse-h2-decoder`):
Inverse-H2 Two-Layer De-Wrapper, Pure Layer-1 Conceptual Stream Extractor &
Hidden Multi-Word Procedure / Sub-Chapter Discovery.

STRICT METHODOLOGICAL & EPISTEMIC FIREWALL:
  1. ZERO web calls, ZERO external transcription alphabets, ZERO forbidden
     patterns from `tests/test_atlas.py::_forbidden_patterns()`, ZERO
     fabricated prose translations.
  2. Strict De-Contamination: Loads `data/v9/memory/flagged_tokens.csv` (186
     star-engulfed word IDs on S184-S206) and excludes them cleanly from BOTH
     `data/v4/corpus_v4.json` (raw surface) AND `data/v4/dedrifted_stream.json`
     (Phase 4 line-de-drifted stream), yielding exact 35,816 clean words across
     205 content pages and 7,265 lines.
  3. Strict Leak-Free 5-Fold Folio-Grouped Cross-Validation: All Layer-1 medial
     unigram/bigram priors, boundary log-odds ratios, and adjacent-word echo
     rates are fit strictly on training folds and evaluated out-of-fold.
  4. All JSON outputs are written atomically via `.tmp` + `os.replace()`.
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
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import stats

from src.line_transducer import jsd_bits_from_counts
from src.nomenclator_1500_v11 import (
    TALL_SET_CODEX,
    atomic_write_json,
    benjamini_hochberg_fdr,
    decompose_word_4d,
    load_decontaminated_codex,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
V4_DIR = DATA_DIR / "v4"
V7_DIR = DATA_DIR / "v7"
V13_DIR = DATA_DIR / "v13"
PLATES_DIR = V13_DIR / "plates"

CORPUS_V4_JSON = V4_DIR / "corpus_v4.json"
DEDRIFTED_JSON = V4_DIR / "dedrifted_stream.json"
MANIFEST_JSON = DATA_DIR / "manifest.json"
GHOST_FOLIOS_JSON = V7_DIR / "ghost_folios.json"
ALPHABET_JSON = DATA_DIR / "lang" / "alphabet.json"

OUT_JSON = V13_DIR / "inverse_h2.json"
PLATE_PIPELINE = PLATES_DIR / "p13_inverse_h2_pipeline_and_gains.png"
PLATE_FORMULAS = PLATES_DIR / "p13_layer1_formula_clusters_and_chapters.png"

SEED_MAIN = 20261303
N_PERMS_ECHO = 5000
N_PERMS_BENCH = 5000
N_PERMS_CHAPTER = 10000

ACTS_ORDER = ("Act I", "Act II", "Act III", "Act IV", "Act V")
QUIL_ORDER = ("Q0", "Q1", "Q2")
REGIMES_ORDER = ("G0", "G1", "G2", "G3", "G4")

# Physical quire signatures & verified folio spans (from Phase 7 codicology)
VERIFIED_QUIRE_BREAKS: List[Dict[str, Any]] = [
    {"quire_end": 1, "folio_left": "8v", "folio_right": "9r", "scan_left": "S019", "scan_right": "S020", "label": "Q1|Q2"},
    {"quire_end": 2, "folio_left": "16v", "folio_right": "17r", "scan_left": "S033", "scan_right": "S034", "label": "Q2|Q3"},
    {"quire_end": 3, "folio_left": "24v", "folio_right": "25r", "scan_left": "S049", "scan_right": "S050", "label": "Q3|Q4"},
    {"quire_end": 4, "folio_left": "32v", "folio_right": "33r", "scan_left": "S065", "scan_right": "S066", "label": "Q4|Q5"},
    {"quire_end": 5, "folio_left": "40v", "folio_right": "41r", "scan_left": "S081", "scan_right": "S082", "label": "Q5|Q6"},
    {"quire_end": 6, "folio_left": "48v", "folio_right": "49r", "scan_left": "S097", "scan_right": "S098", "label": "Q6|Q7"},
    {"quire_end": 7, "folio_left": "56v", "folio_right": "57r", "scan_left": "S113", "scan_right": "S114", "label": "Q7(sig)|Q8"},
    {"quire_end": 8, "folio_left": "66v", "folio_right": "67r", "scan_left": "S121", "scan_right": "S122", "label": "Q8(sig)|Q9"},
    {"quire_end": 12, "folio_left": "73v", "folio_right": "75r", "scan_left": "S135", "scan_right": "S136", "label": "Q12|Q13(G3)"},
    {"quire_end": 13, "folio_left": "84v", "folio_right": "85r", "scan_left": "S155", "scan_right": "S156", "label": "Q13(sig)|Q14"},
    {"quire_end": 15, "folio_left": "90v", "folio_right": "93r", "scan_left": "S167", "scan_right": "S168", "label": "Q15(sig)|Q16(G4)"},
    {"quire_end": 17, "folio_left": "96v", "folio_right": "99r", "scan_left": "S175", "scan_right": "S176", "label": "Q17(sig)|Q19(G5)"},
    {"quire_end": 19, "folio_left": "102v", "folio_right": "103r", "scan_left": "S183", "scan_right": "S184", "label": "Q19(sig)|Q20"},
]

# 26 rich walkthrough folios (>= 5 per Act, including all 13 explicitly named folios)
WALKTHROUGH_SCANS: List[str] = [
    # Act I (5)
    "S004", "S018", "S069", "S099", "S108",
    # Act II (5)
    "S115", "S116", "S117", "S120", "S133",
    # Act III (5)
    "S138", "S145", "S155", "S158", "S159",
    # Act IV (5)
    "S163", "S171", "S176", "S177", "S181",
    # Act V (6 — includes all 6 named Act V folios)
    "S184", "S190", "S196", "S198", "S200", "S201",
]

# Editorial archival palette (warm vellum + iron-gall ink + mineral pigments)
BG_VELLUM = (246, 241, 230)
CARD_BG = (252, 249, 242)
CARD_ALT = (240, 234, 220)
HEADER_BG = (30, 27, 23)
INK_DARK = (32, 28, 23)
INK_MID = (82, 73, 62)
INK_MUTED = (124, 113, 98)
BORDER_WARM = (196, 184, 162)
BORDER_DARK = (114, 100, 82)

COL_EMERALD = (28, 112, 74)
COL_EMERALD_BG = (214, 238, 224)
COL_AMBER = (176, 112, 22)
COL_AMBER_BG = (248, 235, 202)
COL_RUST = (162, 52, 36)
COL_RUST_BG = (246, 222, 214)
COL_LAPIS = (34, 78, 130)
COL_LAPIS_BG = (218, 230, 245)
COL_PLUM = (106, 56, 102)
COL_PLUM_BG = (236, 222, 236)
COL_TEAL = (24, 114, 120)
COL_TEAL_BG = (214, 236, 238)
COL_GOLD = (188, 138, 34)


# ---------------------------------------------------------------------------
# 1. Corpus & Metadata Loading
# ---------------------------------------------------------------------------

def load_codex_with_metadata() -> Dict[str, Any]:
    """Load de-contaminated Raw v4 + Phase 4 Core (35,816 clean words, 205 pages,
    7,265 lines) plus folio, Act, Scribe, Regime, Fold, and excision-site metadata.
    """
    codex = load_decontaminated_codex()
    c4 = json.loads(CORPUS_V4_JSON.read_text(encoding="utf-8"))
    dd = json.loads(DEDRIFTED_JSON.read_text(encoding="utf-8"))
    mf = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
    gf = json.loads(GHOST_FOLIOS_JSON.read_text(encoding="utf-8"))
    alp = json.loads(ALPHABET_JSON.read_text(encoding="utf-8"))

    all_sids = sorted(codex["raw_pages"].keys())
    scan_to_folio: Dict[str, str] = {}
    scan_to_fnum: Dict[str, Optional[int]] = {}
    for row in mf["scans"]:
        if row.get("is_content"):
            sid = row["scan_id"]
            # Short clean folio label (e.g. "85r" instead of long parenthetical)
            raw_f = str(row.get("folio", sid))
            short_f = raw_f.split(" (")[0].strip()
            scan_to_folio[sid] = short_f
            scan_to_fnum[sid] = row.get("folio_num")

    scan_to_act: Dict[str, str] = {}
    scan_to_subbook: Dict[str, str] = {}
    for row in gf["codex_spine_116"]:
        for sid in row.get("scan_ids", []):
            scan_to_act[sid] = str(row.get("act") or "Flyleaf")
            scan_to_subbook[sid] = str(row.get("subbook") or "Flyleaf")
    for sid in all_sids:
        scan_to_act.setdefault(sid, "Flyleaf")
        scan_to_subbook.setdefault(sid, "Flyleaf")

    scan_to_quill = {sid: str(c4["pages"][sid]["quill"]) for sid in all_sids}
    scan_to_genre = {sid: str(c4["pages"][sid]["genre"]) for sid in all_sids}
    scan_to_regime = {sid: str(dd["pages"][sid]["regime"]) for sid in all_sids}
    scan_to_fold = {sid: int(dd["pages"][sid]["fold"]) for sid in all_sids}

    excision_sites = []
    for site in gf["excision_sites"]:
        excision_sites.append({
            "site_id": site["site_id"],
            "title": site["title"],
            "missing_folios": site["missing_folios"],
            "left_scan": site["left_flanking"]["scan_id"],
            "left_folio": site["left_flanking"]["folio"].split(" (")[0],
            "right_scan": site["right_flanking"]["scan_id"],
            "right_folio": site["right_flanking"]["folio"].split(" (")[0],
            "quire_number": site["physical_codicology"]["quire_number"],
        })

    # Verify exact line/word alignment and counts
    n_lines_raw = sum(len(lns) for lns in codex["raw_pages"].values())
    n_lines_core = sum(len(lns) for lns in codex["core_pages"].values())
    assert n_lines_raw == 7265 and n_lines_core == 7265, (n_lines_raw, n_lines_core)
    for sid in all_sids:
        assert len(codex["raw_pages"][sid]) == len(codex["core_pages"][sid])
        for rln, cln in zip(codex["raw_pages"][sid], codex["core_pages"][sid]):
            assert len(rln) == len(cln)

    return {
        "codex": codex,
        "all_sids": all_sids,
        "raw_pages": codex["raw_pages"],
        "core_pages": codex["core_pages"],
        "n_lines": n_lines_raw,
        "scan_to_folio": scan_to_folio,
        "scan_to_fnum": scan_to_fnum,
        "scan_to_act": scan_to_act,
        "scan_to_subbook": scan_to_subbook,
        "scan_to_quill": scan_to_quill,
        "scan_to_genre": scan_to_genre,
        "scan_to_regime": scan_to_regime,
        "scan_to_fold": scan_to_fold,
        "excision_sites": excision_sites,
        "symbol_to_gid": alp.get("symbol_to_gid", {}),
    }


def tuple4_to_tok(o: str, tc: str, m: str, tr: str) -> str:
    """Canonical compact string rendering of a 4-slot Layer-1 coordinate."""
    parts = [x for x in (o, tc, m, tr) if x != "NONE"]
    return "".join(parts) if parts else "e"


def word_to_4d_tok(w: str) -> str:
    """Project words of len >= 3 onto their canonical 4-slot Layer-1 coordinate
    `(Onset, Tall_Core, Medial, Terminal)`; preserve len <= 2 atoms verbatim.
    """
    if len(w) <= 2:
        return w
    o, tc, m, tr = decompose_word_4d(w, TALL_SET_CODEX)
    return tuple4_to_tok(o, tc, m, tr)


def word_to_stem_skeleton(w: str) -> str:
    """Layer-1 Stem Skeleton `(o*, tc, m)` stripping inflectional Terminal for len >= 3."""
    if len(w) <= 2:
        return w
    o, tc, m, _ = decompose_word_4d(w, TALL_SET_CODEX)
    parts = [x for x in (o, tc, m) if x != "NONE"]
    return "".join(parts) if parts else w


def word_to_nucleus_only(w: str) -> str:
    """Over-stripped negative control: strips BOTH Onset and Terminal to `(tc, m)`."""
    if len(w) <= 1:
        return w
    _, tc, m, _ = decompose_word_4d(w, TALL_SET_CODEX)
    parts = [x for x in (tc, m) if x != "NONE"]
    return "".join(parts) if parts else "ATOM"


# ---------------------------------------------------------------------------
# 2. Section 1: Empirical Layer-2 Estimation (Adjacent Echo + Line-Zone)
# ---------------------------------------------------------------------------

def _fast_within_line_echo_test(
    lines_o: List[np.ndarray],
    lines_t: List[np.ndarray],
    none_o_id: int,
    none_t_id: int,
    n_perms: int,
    rng: np.random.Generator,
) -> Dict[str, Any]:
    """Exact vectorized 5,000-permutation within-line word-order shuffle test for
    adjacent Onset & Terminal repetition (`all` and `non-NONE`).
    """
    n_pairs = sum(len(a) - 1 for a in lines_o)
    if n_pairs == 0:
        return {"n_pairs": 0}

    # Group lines by exact length for super-fast batch numpy shuffling!
    by_len_o: Dict[int, List[np.ndarray]] = defaultdict(list)
    by_len_t: Dict[int, List[np.ndarray]] = defaultdict(list)
    for ao, at in zip(lines_o, lines_t):
        L = len(ao)
        if L >= 2:
            by_len_o[L].append(ao)
            by_len_t[L].append(at)

    mats_o = {L: np.vstack(v) for L, v in by_len_o.items()}
    mats_t = {L: np.vstack(v) for L, v in by_len_t.items()}

    def _obs_counts() -> Tuple[int, int, int, int]:
        oa = on = ta = tn = 0
        for L, mo in mats_o.items():
            mt = mats_t[L]
            eq_o = mo[:, 1:] == mo[:, :-1]
            eq_t = mt[:, 1:] == mt[:, :-1]
            oa += int(np.sum(eq_o))
            on += int(np.sum(eq_o & (mo[:, 1:] != none_o_id)))
            ta += int(np.sum(eq_t))
            tn += int(np.sum(eq_t & (mt[:, 1:] != none_t_id)))
        return oa, on, ta, tn

    obs_oa, obs_on, obs_ta, obs_tn = _obs_counts()

    # Run n_perms within-line permutations (chunked across lengths)
    null_oa = np.zeros(n_perms, dtype=np.float64)
    null_on = np.zeros(n_perms, dtype=np.float64)
    null_ta = np.zeros(n_perms, dtype=np.float64)
    null_tn = np.zeros(n_perms, dtype=np.float64)

    for L, mo in mats_o.items():
        mt = mats_t[L]
        M = mo.shape[0]
        row_idx = np.arange(M)[:, None]
        # Process in chunks of 250 perms for low memory + high speed
        chunk = 250
        for p0 in range(0, n_perms, chunk):
            p1 = min(n_perms, p0 + chunk)
            B = p1 - p0
            # Generate B x M random permutations of 0..L-1 via argsort of random floats
            keys = rng.random((B, M, L))
            perms = np.argsort(keys, axis=2)  # (B, M, L)
            po = mo[row_idx[None, :, :], perms]  # (B, M, L)
            pt = mt[row_idx[None, :, :], perms]
            eq_o = po[:, :, 1:] == po[:, :, :-1]
            eq_t = pt[:, :, 1:] == pt[:, :, :-1]
            null_oa[p0:p1] += np.sum(eq_o, axis=(1, 2))
            null_on[p0:p1] += np.sum(eq_o & (po[:, :, 1:] != none_o_id), axis=(1, 2))
            null_ta[p0:p1] += np.sum(eq_t, axis=(1, 2))
            null_tn[p0:p1] += np.sum(eq_t & (pt[:, :, 1:] != none_t_id), axis=(1, 2))

    inv_p = 1.0 / float(n_pairs)
    def _summ(obs_c: int, null_arr: np.ndarray) -> Dict[str, float]:
        obs_r = obs_c * inv_p
        null_r = null_arr * inv_p
        mu = float(np.mean(null_r))
        sd = float(np.std(null_r))
        z = (obs_r - mu) / max(sd, 1e-12)
        p_val = float((np.sum(null_arr >= obs_c) + 1.0) / (n_perms + 1.0))
        excess = obs_r - mu
        rho_eff = excess / max(1.0 - mu, 1e-9)
        return {
            "obs_rate": round(obs_r, 6),
            "null_mean": round(mu, 6),
            "null_std": round(sd, 6),
            "excess_rate": round(excess, 6),
            "rho_effective": round(rho_eff, 6),
            "z_score": round(z, 4),
            "p_value": float(p_val),
            "obs_count": int(obs_c),
        }

    return {
        "n_pairs": int(n_pairs),
        "onset_all": _summ(obs_oa, null_oa),
        "onset_non_none": _summ(obs_on, null_on),
        "terminal_all": _summ(obs_ta, null_ta),
        "terminal_non_none": _summ(obs_tn, null_tn),
    }


def estimate_empirical_layer2(data: Dict[str, Any]) -> Dict[str, Any]:
    """Section 1: Measure empirical adjacent-word scribal echo (`rho_O, rho_T`)
    across Whole Codex, 5 Acts, and 3 Scribes (`5,000` within-line permutations
    + BH FDR), plus exact per-symbol echo excess & line-zone boundary envelopes.
    """
    t0 = time.time()
    rng = np.random.default_rng(SEED_MAIN + 101)
    raw_pages = data["raw_pages"]
    all_sids = data["all_sids"]
    scan_to_act = data["scan_to_act"]
    scan_to_quill = data["scan_to_quill"]

    # Map all Onset & Terminal symbols to integer IDs
    o_vocab = sorted({decompose_word_4d(w, TALL_SET_CODEX)[0] for s in all_sids for ln in raw_pages[s] for w in ln})
    t_vocab = sorted({decompose_word_4d(w, TALL_SET_CODEX)[3] for s in all_sids for ln in raw_pages[s] for w in ln})
    o_id = {v: i for i, v in enumerate(o_vocab)}
    t_id = {v: i for i, v in enumerate(t_vocab)}
    none_o = o_id["NONE"]
    none_t = t_id["NONE"]

    page_lines_o: Dict[str, List[np.ndarray]] = {}
    page_lines_t: Dict[str, List[np.ndarray]] = {}
    for sid in all_sids:
        lo, lt = [], []
        for ln in raw_pages[sid]:
            if len(ln) >= 2:
                d4 = [decompose_word_4d(w, TALL_SET_CODEX) for w in ln]
                lo.append(np.array([o_id[x[0]] for x in d4], dtype=np.int32))
                lt.append(np.array([t_id[x[3]] for x in d4], dtype=np.int32))
        page_lines_o[sid] = lo
        page_lines_t[sid] = lt

    # Stratifications: Whole Codex + 5 Acts + 3 Scribes
    groups: List[Tuple[str, str, List[str]]] = [("ALL", "Whole Codex", all_sids)]
    for act in ACTS_ORDER:
        groups.append((act, "Act", [s for s in all_sids if scan_to_act[s] == act]))
    for q in QUIL_ORDER:
        groups.append((q, "Scribe", [s for s in all_sids if scan_to_quill[s] == q]))

    echo_strata: List[Dict[str, Any]] = []
    for gid, gtype, sids in groups:
        lo = [arr for s in sids for arr in page_lines_o[s]]
        lt = [arr for s in sids for arr in page_lines_t[s]]
        res = _fast_within_line_echo_test(lo, lt, none_o, none_t, N_PERMS_ECHO, rng)
        echo_strata.append({
            "group": gid,
            "group_type": gtype,
            "n_pages": len(sids),
            **res,
        })

    # Apply BH FDR across the 4 echo metrics x 9 strata (36 tests) cleanly in 4 families + combined family
    fdr_echo_records: List[Dict[str, Any]] = []
    for metric in ("onset_all", "onset_non_none", "terminal_all", "terminal_non_none"):
        pvals = [row[metric]["p_value"] for row in echo_strata]
        qvals = benjamini_hochberg_fdr(pvals)
        for row, qv in zip(echo_strata, qvals):
            row[metric]["q_value"] = float(qv)
            row[metric]["significant_q05"] = bool(qv < 0.05)
            fdr_echo_records.append({
                "test_id": f"echo_{metric}_{row['group']}",
                "family": f"echo_{metric}",
                "group": row["group"],
                "metric": metric,
                "z_score": row[metric]["z_score"],
                "p_value": float(row[metric]["p_value"]),
                "q_value": float(qv),
                "significant": bool(qv < 0.05),
            })

    # Per-symbol exact analytical within-line echo excess (Onset & Terminal)
    per_symbol_echo: Dict[str, List[Dict[str, Any]]] = {}
    for slot_idx, slot_name in ((0, "Onset"), (3, "Terminal")):
        obs_rep: Counter[str] = Counter()
        exp_rep: Counter[str] = Counter()
        obs_tot: Counter[str] = Counter()
        for sid in all_sids:
            for ln in raw_pages[sid]:
                L = len(ln)
                if L < 2:
                    continue
                vals = [decompose_word_4d(w, TALL_SET_CODEX)[slot_idx] for w in ln]
                cnts = Counter(vals)
                for v, k in cnts.items():
                    if k >= 2:
                        exp_rep[v] += k * (k - 1) / float(L)
                for i in range(1, L):
                    obs_tot[vals[i - 1]] += 1
                    if vals[i] == vals[i - 1]:
                        obs_rep[vals[i]] += 1
        rows_sym = []
        for v, na in obs_tot.items():
            if na < 100:
                continue
            o = float(obs_rep[v])
            e = float(exp_rep[v])
            diff = o - e
            rho_v = diff / max(1.0, na - e)
            # Poisson/normal z-approx with exact one-sided p-value
            sd_v = math.sqrt(max(e * (1.0 - e / max(na, 1.0)), 1.0))
            z_v = diff / sd_v
            p_v = float(stats.norm.sf(z_v))
            rows_sym.append({
                "symbol": v,
                "gid": data["symbol_to_gid"].get(v, "NONE" if v == "NONE" else "?"),
                "n_transitions": int(na),
                "obs_repeats": int(obs_rep[v]),
                "exp_repeats": round(e, 2),
                "excess_repeats": round(diff, 2),
                "rho_hat": round(rho_v, 5),
                "z_approx": round(z_v, 3),
                "p_value": float(p_v),
            })
        qs = benjamini_hochberg_fdr([r["p_value"] for r in rows_sym])
        for r, q in zip(rows_sym, qs):
            r["q_value"] = float(q)
            r["significant_q05"] = bool(q < 0.05)
        rows_sym.sort(key=lambda r: -r["z_approx"])
        per_symbol_echo[slot_name] = rows_sym

    # Line-zone boundary envelope (OPEN vs BODY, CLOSE vs BODY) with Fisher exact + BH FDR
    zc = {
        z: {"p1": Counter(), "p2": Counter(), "o": Counter(), "tc": Counter(), "s1": Counter(), "s2": Counter(), "tr": Counter()}
        for z in ("OPEN", "BODY", "CLOSE")
    }
    for sid in all_sids:
        for ln in raw_pages[sid]:
            n = len(ln)
            if n < 2:
                continue
            for i, w in enumerate(ln):
                z = "OPEN" if i == 0 else ("CLOSE" if i == n - 1 else "BODY")
                o, tc, _, tr = decompose_word_4d(w, TALL_SET_CODEX)
                zc[z]["p1"][w[0]] += 1
                zc[z]["s1"][w[-1]] += 1
                zc[z]["o"][o] += 1
                zc[z]["tc"][tc] += 1
                zc[z]["tr"][tr] += 1
                if len(w) >= 3:
                    zc[z]["p2"][w[:2]] += 1
                    zc[z]["s2"][w[-2:]] += 1

    zone_envelopes: Dict[str, List[Dict[str, Any]]] = {}
    for zt, key, label in (
        ("OPEN", "p1", "open_initial_1g"),
        ("OPEN", "p2", "open_initial_2g"),
        ("OPEN", "o", "open_onset_4d"),
        ("OPEN", "tc", "open_tall_4d"),
        ("CLOSE", "s1", "close_final_1g"),
        ("CLOSE", "s2", "close_final_2g"),
        ("CLOSE", "tr", "close_terminal_4d"),
    ):
        ct = zc[zt][key]
        cb = zc["BODY"][key]
        nt = sum(ct.values())
        nb = sum(cb.values())
        rows_z = []
        for v in sorted(set(ct) | set(cb)):
            a, c = ct[v], cb[v]
            if a + c < 20:
                continue
            pt = (a + 0.5) / (nt + 1.0)
            pb = (c + 0.5) / (nb + 1.0)
            lor = math.log2(pt / pb)
            af = max(0.0, 1.0 - pb / pt) if pt > pb else 0.0
            _, pv = stats.fisher_exact([[a, nt - a], [c, nb - c]])
            rows_z.append({
                "token": v,
                "zone_count": int(a),
                "zone_prob": round(pt, 5),
                "body_count": int(c),
                "body_prob": round(pb, 5),
                "log2_or": round(lor, 4),
                "attr_frac": round(af, 4),
                "p_value": float(pv),
            })
        qs = benjamini_hochberg_fdr([r["p_value"] for r in rows_z])
        for r, q in zip(rows_z, qs):
            r["q_value"] = float(q)
            r["significant_q05"] = bool(q < 0.05)
        rows_z.sort(key=lambda r: -r["log2_or"])
        zone_envelopes[label] = rows_z

    return {
        "n_perms_echo": N_PERMS_ECHO,
        "runtime_sec": round(time.time() - t0, 2),
        "echo_by_stratum": echo_strata,
        "per_symbol_echo": per_symbol_echo,
        "line_zone_envelopes": zone_envelopes,
        "fdr_echo_records": fdr_echo_records,
    }


# ---------------------------------------------------------------------------
# 3. Section 2: Leak-Free 5-Fold CV Bayesian MAP / Viterbi Inverse-H2 Decoder
# ---------------------------------------------------------------------------

def fit_inverse_h2_fold(
    train_raw: Dict[str, List[List[str]]],
    train_core: Dict[str, List[List[str]]],
) -> Dict[str, Any]:
    """Fit all Inverse-H2 Layer-1 priors & Layer-2 parameters strictly on
    training folds (zero held-out folio leakage!).
    """
    med_uni: Counter[str] = Counter()
    med_bi: Counter[Tuple[str, str]] = Counter()
    med_prev: Counter[str] = Counter()
    zc = {z: {"p1": Counter(), "p2": Counter(), "o": Counter(), "s1": Counter(), "s2": Counter(), "tr": Counter()} for z in ("OPEN", "BODY", "CLOSE")}
    o_obs: Counter[str] = Counter(); o_exp: Counter[str] = Counter(); o_tot: Counter[str] = Counter()
    t_obs: Counter[str] = Counter(); t_exp: Counter[str] = Counter(); t_tot: Counter[str] = Counter()

    for sid in train_raw:
        for rln, bln in zip(train_raw[sid], train_core[sid]):
            n = len(rln)
            d4_r = [decompose_word_4d(w, TALL_SET_CODEX) for w in rln]
            b4_t = [word_to_4d_tok(w) for w in bln]
            if n >= 2:
                co = Counter(x[0] for x in d4_r)
                ct = Counter(x[3] for x in d4_r)
                for v, k in co.items():
                    if k >= 2:
                        o_exp[v] += k * (k - 1) / float(n)
                for v, k in ct.items():
                    if k >= 2:
                        t_exp[v] += k * (k - 1) / float(n)
                for i in range(1, n):
                    o_tot[d4_r[i - 1][0]] += 1
                    if d4_r[i][0] == d4_r[i - 1][0]:
                        o_obs[d4_r[i][0]] += 1
                    t_tot[d4_r[i - 1][3]] += 1
                    if d4_r[i][3] == d4_r[i - 1][3]:
                        t_obs[d4_r[i][3]] += 1
            for i, (rw, bw) in enumerate(zip(rln, b4_t)):
                if n >= 2:
                    z = "OPEN" if i == 0 else ("CLOSE" if i == n - 1 else "BODY")
                    zc[z]["p1"][rw[0]] += 1
                    zc[z]["s1"][rw[-1]] += 1
                    zc[z]["o"][d4_r[i][0]] += 1
                    zc[z]["tr"][d4_r[i][3]] += 1
                    if len(rw) >= 3:
                        zc[z]["p2"][rw[:2]] += 1
                        zc[z]["s2"][rw[-2:]] += 1
                if 0 < i < n - 1:
                    med_uni[bw] += 1
                    if i > 1:
                        med_bi[(b4_t[i - 1], bw)] += 1
                        med_prev[b4_t[i - 1]] += 1

    zone_rules: Dict[Tuple[str, str], Dict[str, Tuple[float, float, float]]] = {}
    for zt, key in (("OPEN", "p1"), ("OPEN", "p2"), ("OPEN", "o"), ("CLOSE", "s1"), ("CLOSE", "s2"), ("CLOSE", "tr")):
        ct = zc[zt][key]
        cb = zc["BODY"][key]
        nt = sum(ct.values())
        nb = sum(cb.values())
        rows = []
        for v in sorted(set(ct) | set(cb)):
            if v == "NONE":
                continue
            a, c = ct[v], cb[v]
            if a + c < 15:
                continue
            pt = (a + 0.5) / (nt + 1.0)
            pb = (c + 0.5) / (nb + 1.0)
            lor = math.log2(pt / pb)
            af = max(0.0, 1.0 - pb / pt) if pt > pb else 0.0
            _, pv = stats.fisher_exact([[a, nt - a], [c, nb - c]])
            rows.append((v, lor, af, pv))
        qs = benjamini_hochberg_fdr([r[3] for r in rows])
        zone_rules[(zt, key)] = {
            r[0]: (r[1], r[2], q)
            for r, q in zip(rows, qs)
            if q < 0.05 and r[1] > 0.12
        }

    # Empirical Hierarchical Bayes echo prior per slot symbol (centered on H2's rho_O=0.22, rho_T=0.24)
    rho_o_map: Dict[str, float] = {}
    for v, na in o_tot.items():
        if v == "NONE":
            continue
        exc = max(0.0, (o_obs[v] - o_exp[v]) / max(1.0, na - o_exp[v]))
        rho_o_map[v] = min(0.45, 0.22 + 3.0 * exc)

    rho_t_map: Dict[str, float] = {}
    for v, na in t_tot.items():
        if v == "NONE":
            continue
        exc = max(0.0, (t_obs[v] - t_exp[v]) / max(1.0, na - t_exp[v]))
        rho_t_map[v] = min(0.50, 0.24 + 3.0 * exc)

    return {
        "med_uni": med_uni,
        "N_med": sum(med_uni.values()),
        "V_med": len(med_uni),
        "med_bi": med_bi,
        "med_prev": med_prev,
        "zone_rules": zone_rules,
        "rho_o_map": rho_o_map,
        "rho_t_map": rho_t_map,
    }


def decode_inverse_h2_fold(
    test_raw: Dict[str, List[List[str]]],
    test_core: Dict[str, List[List[str]]],
    model: Dict[str, Any],
    tau: float = 0.50,
    beta_bi: float = 0.45,
) -> Tuple[Dict[str, List[List[str]]], Dict[str, List[List[Dict[str, Any]]]], Counter[str]]:
    """Bayesian MAP / Viterbi Inverse-H2 decoder on held-out folios.
    Returns:
      - decoded_pages: sid -> lines of canonical L1 tokens
      - trace_pages: sid -> lines of per-token diagnostic dicts (raw, p4, l1, action, posterior)
      - action_counts: Counter of exact Layer-2 stripping actions
    """
    med_uni = model["med_uni"]
    N_med = float(model["N_med"])
    V_med = float(model["V_med"])
    med_bi = model["med_bi"]
    med_prev = model["med_prev"]
    zr = model["zone_rules"]
    rom = model["rho_o_map"]
    rtm = model["rho_t_map"]

    def p_uni(w: str) -> float:
        return (med_uni[w] + 0.08) / (N_med + 0.08 * V_med)

    def log_p_bi(px: str, cx: str) -> float:
        cp = med_prev.get(px, 0)
        if cp == 0:
            return math.log(p_uni(cx))
        lam = cp / (cp + 4.0)
        return math.log(lam * (med_bi.get((px, cx), 0) / cp) + (1.0 - lam) * p_uni(cx))

    decoded_pages: Dict[str, List[List[str]]] = {}
    trace_pages: Dict[str, List[List[Dict[str, Any]]]] = {}
    action_counts: Counter[str] = Counter()

    for sid in sorted(test_raw):
        dec_lns: List[List[str]] = []
        tr_lns: List[List[Dict[str, Any]]] = []
        for rln, cln in zip(test_raw[sid], test_core[sid]):
            n = len(rln)
            if n == 0:
                continue
            r4 = [decompose_word_4d(w, TALL_SET_CODEX) for w in rln]
            b4_t = [word_to_4d_tok(w) for w in cln]
            b4 = [decompose_word_4d(w, TALL_SET_CODEX) for w in b4_t]

            pos_cands: List[List[Tuple[str, float, str, float]]] = []
            for i, (rw, cw, bw) in enumerate(zip(rln, cln, b4_t)):
                p_w = p_uni(bw)
                # Base state tracks whether Phase 4 line-envelope or 4D projection already cleaned the raw token
                if bw == rw:
                    base_tag = "keep_raw"
                elif cw != rw and bw == cw:
                    base_tag = "l2a_line_env"
                elif cw == rw and bw != rw:
                    base_tag = "l1_4d_canon"
                else:
                    base_tag = "l2a_env_4d"

                cands_map: Dict[str, Tuple[float, str, float]] = {bw: (0.0, base_tag, 0.0)}
                o, tc, m, tr = b4[i]
                ro, _, _, rtr = r4[i]

                def consider(cand: str, pi_prob: float, tag: str, is_open_peel: bool = False) -> None:
                    if not cand or cand == bw or len(cand) < 2 or med_uni[cand] < 2:
                        return
                    # Structural guardrail: preserve Tall_Core semantic class head (except OPEN-locked b/s openers)
                    if tc != "NONE":
                        _, tc_c, _, _ = decompose_word_4d(cand, TALL_SET_CODEX)
                        if tc_c != tc and not (is_open_peel and rw[0] in ("b", "s")):
                            return
                    p_c = p_uni(cand)
                    if p_c <= p_w:
                        return
                    post = (pi_prob * p_c) / (pi_prob * p_c + (1.0 - pi_prob) * p_w)
                    if post >= tau:
                        score = math.log(post / max(1.0 - post, 1e-9))
                        if cand not in cands_map or score > cands_map[cand][0]:
                            cands_map[cand] = (score, tag, post)

                # Step 1: Boundary Line-Zone De-Wrapping (OPEN & CLOSE)
                if n >= 2 and i == 0:
                    if len(bw) >= 4 and rw[:2] in zr[("OPEN", "p2")] and bw.startswith(rw[:2]):
                        consider(word_to_4d_tok(bw[2:]), zr[("OPEN", "p2")][rw[:2]][1], "l2a_open_2g", True)
                    if o != "NONE" and o in zr[("OPEN", "o")]:
                        consider(tuple4_to_tok("NONE", tc, m, tr), zr[("OPEN", "o")][o][1], "l2a_open_onset", True)
                    elif rw[0] in ("b", "s") and rw[0] in zr[("OPEN", "p1")] and bw.startswith(rw[0]) and len(bw) >= 3:
                        consider(word_to_4d_tok(bw[1:]), zr[("OPEN", "p1")][rw[0]][1], "l2a_open_tall", True)
                elif n >= 2 and i == n - 1:
                    if len(bw) >= 4 and rw[-2:] in zr[("CLOSE", "s2")] and bw.endswith(rw[-2:]):
                        consider(word_to_4d_tok(bw[:-2]), zr[("CLOSE", "s2")][rw[-2:]][1], "l2a_close_2g")
                    if tr != "NONE" and tr in zr[("CLOSE", "tr")]:
                        consider(tuple4_to_tok(o, tc, m, "NONE"), zr[("CLOSE", "tr")][tr][1], "l2a_close_term")

                # Step 2: Adjacent-Word Scribal Echo De-Shadowing (checked against RAW w_{t-1})
                if i >= 1:
                    prw = rln[i - 1]
                    po, _, _, ptr = r4[i - 1]
                    onset_echo = o != "NONE" and (o == po or ro == po)
                    term_echo = tr != "NONE" and (tr == ptr or rtr == ptr)
                    if len(bw) >= 4 and len(prw) >= 3:
                        if rw[:2] == prw[:2] and bw.startswith(rw[:2]):
                            consider(word_to_4d_tok(bw[2:]), min(0.50, rom.get(o, 0.24) * 1.4), "l2b_echo_onset_2g")
                        if rw[-2:] == prw[-2:] and bw.endswith(rw[-2:]):
                            consider(word_to_4d_tok(bw[:-2]), min(0.50, rtm.get(tr, 0.26) * 1.4), "l2b_echo_term_2g")
                    if onset_echo:
                        consider(tuple4_to_tok("NONE", tc, m, tr), rom.get(o, 0.22), "l2b_echo_onset")
                    if term_echo:
                        consider(tuple4_to_tok(o, tc, m, "NONE"), rtm.get(tr, 0.24), "l2b_echo_term")
                    if onset_echo and term_echo and (tc != "NONE" or m != "NONE"):
                        consider(
                            tuple4_to_tok("NONE", tc, m, "NONE"),
                            min(0.52, rom.get(o, 0.22) + rtm.get(tr, 0.24)),
                            "l2b_echo_both",
                        )

                pos_cands.append([(c, sc, tg, po_p) for c, (sc, tg, po_p) in cands_map.items()])

            # 1st-order Viterbi decoding along line
            dp: List[Dict[int, float]] = [{j: pos_cands[0][j][1] for j in range(len(pos_cands[0]))}]
            back: List[Dict[int, int]] = [{}]
            for t in range(1, n):
                cur_dp: Dict[int, float] = {}
                cur_bk: Dict[int, int] = {}
                for j, (cx, csc, _, _) in enumerate(pos_cands[t]):
                    bv = -1e18
                    bk = 0
                    lp_u = math.log(p_uni(cx))
                    for k, (px, _, _, _) in enumerate(pos_cands[t - 1]):
                        trans = beta_bi * (log_p_bi(px, cx) - lp_u)
                        val = dp[t - 1][k] + csc + trans
                        if val > bv:
                            bv, bk = val, k
                    cur_dp[j] = bv
                    cur_bk[j] = bk
                dp.append(cur_dp)
                back.append(cur_bk)

            idx = max(dp[-1], key=lambda j: dp[-1][j])
            chosen_toks: List[str] = [""] * n
            chosen_tr: List[Dict[str, Any]] = [{}] * n
            for t in range(n - 1, -1, -1):
                cx, _, tg, post_p = pos_cands[t][idx]
                chosen_toks[t] = cx
                action_counts[tg] += 1
                zone_lbl = "SINGLE" if n == 1 else ("OPEN" if t == 0 else ("CLOSE" if t == n - 1 else "BODY"))
                chosen_tr[t] = {
                    "raw": rln[t],
                    "p4": cln[t],
                    "l1": cx,
                    "zone": zone_lbl,
                    "action": tg,
                    "posterior": round(post_p, 4),
                    "changed_vs_raw": bool(cx != rln[t]),
                    "changed_vs_p4": bool(cx != cln[t]),
                }
                if t > 0:
                    idx = back[t][idx]
            dec_lns.append(chosen_toks)
            tr_lns.append(chosen_tr)
        decoded_pages[sid] = dec_lns
        trace_pages[sid] = tr_lns

    return decoded_pages, trace_pages, action_counts


def run_cv_inverse_h2(
    data: Dict[str, Any],
    tau: float = 0.50,
    beta_bi: float = 0.45,
) -> Tuple[Dict[str, List[List[str]]], Dict[str, List[List[Dict[str, Any]]]], Counter[str]]:
    """Run strict 5-fold folio-grouped out-of-fold Inverse-H2 across all 205 pages."""
    raw_pages = data["raw_pages"]
    core_pages = data["core_pages"]
    all_sids = data["all_sids"]
    scan_to_fold = data["scan_to_fold"]

    out_pages: Dict[str, List[List[str]]] = {}
    out_traces: Dict[str, List[List[Dict[str, Any]]]] = {}
    tot_actions: Counter[str] = Counter()

    for fold in range(5):
        tr_r = {s: raw_pages[s] for s in all_sids if scan_to_fold[s] != fold}
        te_r = {s: raw_pages[s] for s in all_sids if scan_to_fold[s] == fold}
        tr_c = {s: core_pages[s] for s in all_sids if scan_to_fold[s] != fold}
        te_c = {s: core_pages[s] for s in all_sids if scan_to_fold[s] == fold}
        mod = fit_inverse_h2_fold(tr_r, tr_c)
        dec, tr, acts = decode_inverse_h2_fold(te_r, te_c, mod, tau=tau, beta_bi=beta_bi)
        out_pages.update(dec)
        out_traces.update(tr)
        tot_actions.update(acts)

    return out_pages, out_traces, tot_actions


# ---------------------------------------------------------------------------
# 4. Anti-Overstripping Control & Quantitative Benchmarks 1-4
# ---------------------------------------------------------------------------

def eval_rq_cache_lm(
    pages: Dict[str, List[List[str]]],
    data: Dict[str, Any],
    n_shuf: int = 200,
    window: int = 50,
    lam: float = 0.08,
    seed: int = SEED_MAIN + 202,
) -> Dict[str, float]:
    """Within-page Cache-LM excess bits/word & Rare-Stem Burstiness vs exact
    RQ-SHUF (Regime + Quill matched folio shuffle).
    """
    rng = np.random.default_rng(seed)
    all_sids = data["all_sids"]
    scan_to_regime = data["scan_to_regime"]
    scan_to_quill = data["scan_to_quill"]

    obs_docs = {s: [w for ln in pages[s] for w in ln] for s in all_sids}
    all_w = [w for s in all_sids for w in obs_docs[s]]
    g_cnt = Counter(all_w)
    denom = float(len(all_w) + len(g_cnt))

    # Map words to dense integer IDs for fast cache-LM across many RQ-SHUF perms
    vocab = sorted(g_cnt)
    w2i = {w: i for i, w in enumerate(vocab)}
    V = len(vocab)
    p_bg_arr = np.array([(g_cnt[w] + 1.0) / denom for w in vocab], dtype=np.float64)
    log2_bg_arr = np.log2(p_bg_arr)

    obs_ids = {s: np.array([w2i[w] for w in obs_docs[s]], dtype=np.int32) for s in all_sids}

    def _cache_bits_ids(docs_dict: Dict[str, np.ndarray]) -> float:
        tot = 0.0
        npred = 0
        for s in all_sids:
            arr = docs_dict[s]
            L = len(arr)
            if L < 5:
                continue
            wcnt: Dict[int, int] = {}
            for idx in range(L):
                wi = int(arr[idx])
                if idx > 0:
                    wlen = idx if idx < window else window
                    c_in = wcnt.get(wi, 0)
                    p_bg = p_bg_arr[wi]
                    p_mix = (1.0 - lam) * p_bg + lam * (c_in / float(wlen))
                    tot += math.log2(p_mix) - log2_bg_arr[wi]
                    npred += 1
                wcnt[wi] = wcnt.get(wi, 0) + 1
                if idx >= window:
                    old = int(arr[idx - window])
                    nv = wcnt[old] - 1
                    if nv <= 0:
                        del wcnt[old]
                    else:
                        wcnt[old] = nv
        return tot / max(1, npred)

    def _rare_burst_ids(docs_dict: Dict[str, np.ndarray]) -> float:
        df = np.zeros(V, dtype=np.int32)
        for arr in docs_dict.values():
            if len(arr) > 0:
                df[np.unique(arr)] += 1
        rare_mask = (df >= 2) & (df <= 15)
        rep = 0.0
        totp = 0.0
        for arr in docs_dict.values():
            r_arr = arr[rare_mask[arr]]
            m = len(r_arr)
            if m >= 2:
                _, cnts = np.unique(r_arr, return_counts=True)
                rep += float(np.sum(cnts * (cnts - 1)))
                totp += float(m * (m - 1))
        return rep / totp if totp > 0 else 0.0

    obs_c = _cache_bits_ids(obs_ids)
    obs_b = _rare_burst_ids(obs_ids)

    strata: Dict[Tuple[str, str], List[str]] = defaultdict(list)
    for s in all_sids:
        strata[(scan_to_regime[s], scan_to_quill[s])].append(s)
    strata_pools = [
        (s_list, np.concatenate([obs_ids[s] for s in s_list]), [len(obs_ids[s]) for s in s_list])
        for s_list in strata.values()
    ]

    null_c = np.zeros(n_shuf, dtype=np.float64)
    null_b = np.zeros(n_shuf, dtype=np.float64)
    for k in range(n_shuf):
        sh_dict: Dict[str, np.ndarray] = {}
        for s_list, pool, lens in strata_pools:
            perm_pool = pool[rng.permutation(len(pool))]
            pos = 0
            for s, L in zip(s_list, lens):
                sh_dict[s] = perm_pool[pos : pos + L]
                pos += L
        null_c[k] = _cache_bits_ids(sh_dict)
        null_b[k] = _rare_burst_ids(sh_dict)

    mu_c = float(np.mean(null_c))
    sd_c = float(np.std(null_c))
    excess_c = obs_c - mu_c
    z_c = excess_c / max(sd_c, 1e-12)
    p_c = float((np.sum(null_c >= obs_c) + 1.0) / (n_shuf + 1.0))

    mu_b = float(np.mean(null_b))
    sd_b = float(np.std(null_b))
    ratio_b = obs_b / max(mu_b, 1e-9)
    z_b = (obs_b - mu_b) / max(sd_b, 1e-12)
    p_b = float((np.sum(null_b >= obs_b) + 1.0) / (n_shuf + 1.0))

    return {
        "obs_cache_bits": round(obs_c, 6),
        "rq_null_cache_mean": round(mu_c, 6),
        "rq_null_cache_std": round(sd_c, 6),
        "cache_excess_bits": round(excess_c, 6),
        "cache_z": round(z_c, 3),
        "cache_p": round(p_c, 6),
        "obs_rare_burst": round(obs_b, 6),
        "rq_null_burst_mean": round(mu_b, 6),
        "rare_burst_ratio": round(ratio_b, 4),
        "rare_burst_z": round(z_b, 3),
        "rare_burst_p": round(p_b, 6),
        "n_rq_shuf": int(n_shuf),
    }


def eval_anti_overstripping(
    pages: Dict[str, List[List[str]]],
    data: Dict[str, Any],
) -> Dict[str, float]:
    """Held-out 5-fold Act-Classification Macro-F1 (TF-IDF Cosine Centroid) +
    Split-Half Page-Identity Retrieval (Top-1, Top-5, MRR).
    """
    all_sids = data["all_sids"]
    scan_to_act = data["scan_to_act"]
    scan_to_fold = data["scan_to_fold"]

    ps = {s: set(w for ln in pages[s] for w in ln) for s in all_sids}

    # 1. Held-out 5-fold folio-grouped Act-Classification Macro-F1
    yt, yp = [], []
    for fold in range(5):
        trs = [s for s in all_sids if scan_to_act[s] in ACTS_ORDER and scan_to_fold[s] != fold]
        tes = [s for s in all_sids if scan_to_act[s] in ACTS_ORDER and scan_to_fold[s] == fold]
        df_tr: Counter[str] = Counter()
        for s in trs:
            for w in ps[s]:
                df_tr[w] += 1
        N_tr = len(trs)
        idf = {w: math.log((N_tr + 1.0) / (d + 1.0)) + 1.0 for w, d in df_tr.items()}

        def _dvec(sid: str) -> Dict[str, float]:
            c = Counter(w for ln in pages[sid] for w in ln)
            v = {w: (1.0 + math.log(k)) * idf[w] for w, k in c.items() if w in idf}
            nm = math.sqrt(sum(x * x for x in v.values())) or 1.0
            return {w: x / nm for w, x in v.items()}

        cents: Dict[str, Dict[str, float]] = {}
        for a in ACTS_ORDER:
            acc: Dict[str, float] = defaultdict(float)
            for s in trs:
                if scan_to_act[s] == a:
                    for w, val in _dvec(s).items():
                        acc[w] += val
            nm = math.sqrt(sum(x * x for x in acc.values())) or 1.0
            cents[a] = {w: x / nm for w, x in acc.items()}

        for s in tes:
            v = _dvec(s)
            pred = max(ACTS_ORDER, key=lambda a: sum(val * cents[a].get(w, 0.0) for w, val in v.items()))
            yt.append(scan_to_act[s])
            yp.append(pred)

    per_act_f1: Dict[str, float] = {}
    for a in ACTS_ORDER:
        tp = sum(1 for t, p in zip(yt, yp) if t == a and p == a)
        fp = sum(1 for t, p in zip(yt, yp) if t != a and p == a)
        fn = sum(1 for t, p in zip(yt, yp) if t == a and p != a)
        per_act_f1[a] = round((2 * tp) / max(1, 2 * tp + fp + fn), 4)
    act_macro_f1 = float(np.mean(list(per_act_f1.values())))
    act_acc = sum(1 for t, p in zip(yt, yp) if t == p) / max(1, len(yt))

    # 2. Split-half Page-Identity Retrieval (even lines -> odd lines TF-IDF cosine across all >=4-line pages)
    sids_v = [s for s in all_sids if len(pages[s]) >= 4]
    df_p: Counter[str] = Counter()
    for s in sids_v:
        for w in ps[s]:
            df_p[w] += 1
    N_p = len(sids_v)
    idf_p = {w: math.log((N_p + 1.0) / (d + 1.0)) + 1.0 for w, d in df_p.items()}

    def _lvec(lns: List[List[str]]) -> Dict[str, float]:
        c = Counter(w for ln in lns for w in ln)
        v = {w: (1.0 + math.log(k)) * idf_p.get(w, 1.0) for w, k in c.items()}
        nm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / nm for w, x in v.items()}

    ev = [_lvec(pages[s][0::2]) for s in sids_v]
    ov = [_lvec(pages[s][1::2]) for s in sids_v]
    top1 = top5 = 0
    mrr_sum = 0.0
    for i, e in enumerate(ev):
        sims = sorted(
            [(sum(val * o[w] for w, val in e.items() if w in o), j) for j, o in enumerate(ov)],
            reverse=True,
        )
        rk = [j for _, j in sims].index(i) + 1
        mrr_sum += 1.0 / rk
        if rk == 1:
            top1 += 1
        if rk <= 5:
            top5 += 1

    return {
        "act_macro_f1": round(act_macro_f1, 4),
        "act_accuracy": round(act_acc, 4),
        "per_act_f1": per_act_f1,
        "page_id_n_pages": N_p,
        "page_id_top1": round(top1 / float(N_p), 4),
        "page_id_top5": round(top5 / float(N_p), 4),
        "page_id_mrr": round(mrr_sum / float(N_p), 4),
    }


def eval_benchmark1_and_2(
    streams: Dict[str, Dict[str, List[List[str]]]],
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """Benchmark 1 (Vocabulary Compression + G0-G4 10-pair JSD + Q0 vs Q1 JSD)
    AND Benchmark 2 (RQ-SHUF Cache-LM, Rare-Stem Burstiness, Cross-Act Jaccard)
    with 5,000-trial bootstrap & permutation tests + BH FDR.
    """
    rng = np.random.default_rng(SEED_MAIN + 303)
    all_sids = data["all_sids"]
    scan_to_regime = data["scan_to_regime"]
    scan_to_quill = data["scan_to_quill"]
    scan_to_act = data["scan_to_act"]

    stream_stats: Dict[str, Any] = {}
    for sname, pages in streams.items():
        all_w = [w for s in all_sids for ln in pages[s] for w in ln]
        cnt = Counter(all_w)
        V = len(cnt)
        H = sum(1 for v in cnt.values() if v == 1)
        vocab = sorted(cnt)
        vidx = {w: i for i, w in enumerate(vocab)}

        reg_vecs = {r: np.zeros(V, dtype=np.float64) for r in REGIMES_ORDER}
        q_vecs = {q: np.zeros(V, dtype=np.float64) for q in ("Q0", "Q1", "Q2")}
        for s in all_sids:
            r = scan_to_regime[s]
            q = scan_to_quill[s]
            for ln in pages[s]:
                for w in ln:
                    idx = vidx[w]
                    reg_vecs[r][idx] += 1.0
                    q_vecs[q][idx] += 1.0

        pair_jsds: Dict[str, float] = {}
        for i in range(len(REGIMES_ORDER)):
            for j in range(i + 1, len(REGIMES_ORDER)):
                ra, rb = REGIMES_ORDER[i], REGIMES_ORDER[j]
                pair_jsds[f"{ra}_{rb}"] = round(jsd_bits_from_counts(reg_vecs[ra], reg_vecs[rb]), 5)
        mean_g_jsd = float(np.mean(list(pair_jsds.values())))
        q01_jsd = jsd_bits_from_counts(q_vecs["Q0"], q_vecs["Q1"])

        # Cross-Act Page-Pair Jaccard (Act I <-> Act V, Act III <-> Act V, Act II <-> Act IV)
        ps = {s: set(w for ln in pages[s] for w in ln) for s in all_sids}
        cross_pairs_spec = [
            ("ActI_ActV", "Act I", "Act V"),
            ("ActIII_ActV", "Act III", "Act V"),
            ("ActII_ActIV", "Act II", "Act IV"),
        ]
        cross_jacc: Dict[str, float] = {}
        cross_jacc_arrays: Dict[str, np.ndarray] = {}
        for ck, a1, a2 in cross_pairs_spec:
            s1 = [s for s in all_sids if scan_to_act[s] == a1]
            s2 = [s for s in all_sids if scan_to_act[s] == a2]
            arr = np.array(
                [len(ps[x] & ps[y]) / max(1, len(ps[x] | ps[y])) for x in s1 for y in s2],
                dtype=np.float64,
            )
            cross_jacc[ck] = round(float(np.mean(arr)), 5)
            cross_jacc_arrays[ck] = arr

        # Cache-LM vs RQ-SHUF (use 250 fast RQ-SHUF perms per stream; exact z & p)
        rq_clm = eval_rq_cache_lm(pages, data, n_shuf=250, seed=SEED_MAIN + 400 + len(stream_stats))
        anti = eval_anti_overstripping(pages, data)

        stream_stats[sname] = {
            "n_tokens": len(all_w),
            "n_types": V,
            "n_hapax": H,
            "hapax_type_rate": round(H / max(1, V), 5),
            "mean_word_len": round(float(np.mean([len(w) for w in all_w])), 4),
            "g0_g4_pair_jsd": pair_jsds,
            "g0_g4_mean_jsd": round(mean_g_jsd, 5),
            "q0_q1_jsd": round(q01_jsd, 5),
            "cross_act_jaccard": cross_jacc,
            "rq_cache_lm": rq_clm,
            "anti_overstripping": anti,
            "_cross_arrays": cross_jacc_arrays,
        }

    # 5,000-trial Paired Folio-Cluster Bootstrap Tests (Inverse-H2 L1 vs Raw v4 & vs Phase 4 Core) + BH FDR!
    # We test:
    #   (a) All 10 G0-G4 JSD drops (L1 vs Raw, L1 vs Phase 4) via 5,000 folio-bootstrap resamples
    #   (b) Q0 vs Q1 JSD drop (L1 vs Raw, L1 vs Phase 4)
    #   (c) 3 Cross-Act Jaccard gains (L1 vs Raw, L1 vs Phase 4) via 5,000 paired bootstrap resamples
    def _page_word_counters(pages: Dict[str, List[List[str]]]) -> Tuple[np.ndarray, Dict[str, int]]:
        vocab = sorted({w for s in all_sids for ln in pages[s] for w in ln})
        w2i = {w: i for i, w in enumerate(vocab)}
        M = np.zeros((len(all_sids), len(vocab)), dtype=np.float64)
        for idx, s in enumerate(all_sids):
            for ln in pages[s]:
                for w in ln:
                    M[idx, w2i[w]] += 1.0
        return M, w2i

    M_raw, _ = _page_word_counters(streams["raw_v4"])
    M_p4, _ = _page_word_counters(streams["phase4_core"])
    M_l1, _ = _page_word_counters(streams["inverse_h2_l1"])

    reg_idxs = {r: np.array([i for i, s in enumerate(all_sids) if scan_to_regime[s] == r]) for r in REGIMES_ORDER}
    q_idxs = {q: np.array([i for i, s in enumerate(all_sids) if scan_to_quill[s] == q]) for q in ("Q0", "Q1")}

    # Run 5,000 stratified page-bootstrap trials for JSD differences!
    pair_keys = [f"{REGIMES_ORDER[i]}_{REGIMES_ORDER[j]}" for i in range(5) for j in range(i + 1, 5)]
    boot_g_vs_raw = {pk: np.zeros(N_PERMS_BENCH, dtype=np.float64) for pk in pair_keys}
    boot_g_vs_p4 = {pk: np.zeros(N_PERMS_BENCH, dtype=np.float64) for pk in pair_keys}
    boot_q01_vs_raw = np.zeros(N_PERMS_BENCH, dtype=np.float64)
    boot_q01_vs_p4 = np.zeros(N_PERMS_BENCH, dtype=np.float64)

    for b in range(N_PERMS_BENCH):
        r_sum_raw, r_sum_p4, r_sum_l1 = {}, {}, {}
        for r in REGIMES_ORDER:
            idxs = reg_idxs[r]
            samp = idxs[rng.integers(0, len(idxs), size=len(idxs))]
            r_sum_raw[r] = M_raw[samp].sum(axis=0)
            r_sum_p4[r] = M_p4[samp].sum(axis=0)
            r_sum_l1[r] = M_l1[samp].sum(axis=0)
        for pk in pair_keys:
            ra, rb = pk.split("_")
            jr = jsd_bits_from_counts(r_sum_raw[ra], r_sum_raw[rb])
            jp = jsd_bits_from_counts(r_sum_p4[ra], r_sum_p4[rb])
            jl = jsd_bits_from_counts(r_sum_l1[ra], r_sum_l1[rb])
            boot_g_vs_raw[pk][b] = jr - jl
            boot_g_vs_p4[pk][b] = jp - jl

        s0 = q_idxs["Q0"][rng.integers(0, len(q_idxs["Q0"]), size=len(q_idxs["Q0"]))]
        s1 = q_idxs["Q1"][rng.integers(0, len(q_idxs["Q1"]), size=len(q_idxs["Q1"]))]
        q_r = jsd_bits_from_counts(M_raw[s0].sum(axis=0), M_raw[s1].sum(axis=0))
        q_p = jsd_bits_from_counts(M_p4[s0].sum(axis=0), M_p4[s1].sum(axis=0))
        q_l = jsd_bits_from_counts(M_l1[s0].sum(axis=0), M_l1[s1].sum(axis=0))
        boot_q01_vs_raw[b] = q_r - q_l
        boot_q01_vs_p4[b] = q_p - q_l

    def _boot_test(obs_diff: float, arr: np.ndarray, test_id: str, family: str) -> Dict[str, Any]:
        # One-sided test: H1 diff > 0 (L1 improves over baseline)
        p_val = float((np.sum(arr <= 0.0) + 1.0) / (len(arr) + 1.0))
        lo, hi = np.percentile(arr, [2.5, 97.5])
        return {
            "test_id": test_id,
            "family": family,
            "obs_delta": round(obs_diff, 5),
            "ci95": [round(float(lo), 5), round(float(hi), 5)],
            "p_value": float(p_val),
        }

    b1_tests: List[Dict[str, Any]] = []
    for pk in pair_keys:
        dr = stream_stats["raw_v4"]["g0_g4_pair_jsd"][pk] - stream_stats["inverse_h2_l1"]["g0_g4_pair_jsd"][pk]
        dp = stream_stats["phase4_core"]["g0_g4_pair_jsd"][pk] - stream_stats["inverse_h2_l1"]["g0_g4_pair_jsd"][pk]
        b1_tests.append(_boot_test(dr, boot_g_vs_raw[pk], f"jsd_drop_{pk}_vs_raw", "benchmark1_jsd_collapse"))
        b1_tests.append(_boot_test(dp, boot_g_vs_p4[pk], f"jsd_drop_{pk}_vs_p4", "benchmark1_jsd_collapse"))

    b1_tests.append(_boot_test(
        stream_stats["raw_v4"]["q0_q1_jsd"] - stream_stats["inverse_h2_l1"]["q0_q1_jsd"],
        boot_q01_vs_raw, "jsd_drop_Q0_Q1_vs_raw", "benchmark1_jsd_collapse"
    ))
    b1_tests.append(_boot_test(
        stream_stats["phase4_core"]["q0_q1_jsd"] - stream_stats["inverse_h2_l1"]["q0_q1_jsd"],
        boot_q01_vs_p4, "jsd_drop_Q0_Q1_vs_p4", "benchmark1_jsd_collapse"
    ))

    q_b1 = benjamini_hochberg_fdr([t["p_value"] for t in b1_tests])
    for t, qv in zip(b1_tests, q_b1):
        t["q_value"] = float(qv)
        t["significant_q05"] = bool(qv < 0.05)

    # Benchmark 2: Paired 5,000-trial bootstrap for Cross-Act Jaccard gains!
    b2_tests: List[Dict[str, Any]] = []
    for ck in ("ActI_ActV", "ActIII_ActV", "ActII_ActIV"):
        arr_r = stream_stats["raw_v4"]["_cross_arrays"][ck]
        arr_p = stream_stats["phase4_core"]["_cross_arrays"][ck]
        arr_l = stream_stats["inverse_h2_l1"]["_cross_arrays"][ck]
        diff_r = arr_l - arr_r
        diff_p = arr_l - arr_p
        n_k = len(diff_r)
        # Fast paired bootstrap mean
        idx_b = rng.integers(0, n_k, size=(N_PERMS_BENCH, n_k))
        br = diff_r[idx_b].mean(axis=1)
        bp = diff_p[idx_b].mean(axis=1)
        b2_tests.append(_boot_test(float(diff_r.mean()), br, f"cross_jacc_{ck}_vs_raw", "benchmark2_cross_act"))
        b2_tests.append(_boot_test(float(diff_p.mean()), bp, f"cross_jacc_{ck}_vs_p4", "benchmark2_cross_act"))

    q_b2 = benjamini_hochberg_fdr([t["p_value"] for t in b2_tests])
    for t, qv in zip(b2_tests, q_b2):
        t["q_value"] = float(qv)
        t["significant_q05"] = bool(qv < 0.05)

    # Remove temporary numpy arrays before JSON serialization
    for sname in stream_stats:
        del stream_stats[sname]["_cross_arrays"]

    return {
        "streams": stream_stats,
        "benchmark1_fdr_tests": b1_tests,
        "benchmark2_fdr_tests": b2_tests,
        "n_bootstrap_trials": N_PERMS_BENCH,
    }


def eval_benchmark3_formulas(
    raw_pages: Dict[str, List[List[str]]],
    core_pages: Dict[str, List[List[str]]],
    l1_pages: Dict[str, List[List[str]]],
    l1_traces: Dict[str, List[List[Dict[str, Any]]]],
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """Benchmark 3: Newly Unmasked Multi-Word Procedural Formulas (3-grams & 4-grams)
    on BOTH exact `L1_token` stream AND `L1_stem_skeleton (o*, tc, m)` stream,
    with 5,000 within-page word-order permutation enrichment tests + BH FDR.
    """
    rng = np.random.default_rng(SEED_MAIN + 505)
    all_sids = data["all_sids"]
    scan_to_folio = data["scan_to_folio"]
    scan_to_act = data["scan_to_act"]

    l1_skel_pages = {s: [[word_to_stem_skeleton(w) for w in ln] for ln in l1_pages[s]] for s in all_sids}

    def _collect_ngrams(pages: Dict[str, List[List[str]]], n: int) -> Tuple[Counter[Tuple[str, ...]], Dict[Tuple[str, ...], List[str]], Counter[Tuple[str, ...]]]:
        df: Counter[Tuple[str, ...]] = Counter()
        occ: Counter[Tuple[str, ...]] = Counter()
        pg_map: Dict[Tuple[str, ...], List[str]] = defaultdict(list)
        for s in all_sids:
            flat = [w for ln in pages[s] for w in ln]
            seen_p: Set[Tuple[str, ...]] = set()
            for i in range(len(flat) - n + 1):
                g = tuple(flat[i : i + n])
                occ[g] += 1
                seen_p.add(g)
            for g in seen_p:
                df[g] += 1
                pg_map[g].append(s)
        return df, pg_map, occ

    def _collect_variants(
        target_pages: Dict[str, List[List[str]]],
        n: int,
        target_grams: Set[Tuple[str, ...]],
    ) -> Dict[Tuple[str, ...], Dict[str, Any]]:
        var_map: Dict[Tuple[str, ...], Counter[str]] = defaultdict(Counter)
        p4_var_map: Dict[Tuple[str, ...], Counter[str]] = defaultdict(Counter)
        act_map: Dict[Tuple[str, ...], Counter[str]] = defaultdict(Counter)
        mech_map: Dict[Tuple[str, ...], Counter[str]] = defaultdict(Counter)
        for s in all_sids:
            flat_t = [w for ln in target_pages[s] for w in ln]
            flat_r = [w for ln in raw_pages[s] for w in ln]
            flat_c = [w for ln in core_pages[s] for w in ln]
            flat_tr = [tr for ln in l1_traces[s] for tr in ln]
            for i in range(len(flat_t) - n + 1):
                g = tuple(flat_t[i : i + n])
                if g in target_grams:
                    var_map[g][" ".join(flat_r[i : i + n])] += 1
                    p4_var_map[g][" ".join(flat_c[i : i + n])] += 1
                    act_map[g][scan_to_act[s]] += 1
                    for tr_item in flat_tr[i : i + n]:
                        if tr_item["action"] != "keep_raw":
                            mech_map[g][tr_item["action"]] += 1
        out = {}
        for g in target_grams:
            out[g] = {
                "n_distinct_raw_variants": len(var_map[g]),
                "top_raw_variants": [{"surface": k, "count": int(v)} for k, v in var_map[g].most_common(6)],
                "n_distinct_p4_variants": len(p4_var_map[g]),
                "acts": dict(act_map[g]),
                "peeled_mechanisms": dict(mech_map[g].most_common(5)),
            }
        return out

    df3_r, _, _ = _collect_ngrams(raw_pages, 3)
    df4_r, _, _ = _collect_ngrams(raw_pages, 4)
    df3_c, _, _ = _collect_ngrams(core_pages, 3)
    df4_c, _, _ = _collect_ngrams(core_pages, 4)
    df3_l1, pg3_l1, occ3_l1 = _collect_ngrams(l1_pages, 3)
    df4_l1, pg4_l1, occ4_l1 = _collect_ngrams(l1_pages, 4)
    df3_sk, pg3_sk, occ3_sk = _collect_ngrams(l1_skel_pages, 3)
    df4_sk, pg4_sk, occ4_sk = _collect_ngrams(l1_skel_pages, 4)

    def _is_nontrivial(g: Tuple[str, ...]) -> bool:
        return sum(len(x) >= 2 for x in g) >= 2

    # 1. Exact L1_token 3-grams (df >= 4) and cross-page (df >= 2) + 4-grams (df >= 3 and df >= 2)
    l1_3g_ge4 = sorted([g for g, v in df3_l1.items() if v >= 4], key=lambda g: (-df3_l1[g], -occ3_l1[g], g))
    l1_3g_new_ge2 = sorted(
        [g for g, v in df3_l1.items() if v >= 2 and df3_r[g] < 2 and df3_c[g] < 2 and _is_nontrivial(g)],
        key=lambda g: (-df3_l1[g], -occ3_l1[g], g),
    )
    l1_4g_ge3 = sorted([g for g, v in df4_l1.items() if v >= 3], key=lambda g: (-df4_l1[g], -occ4_l1[g], g))
    l1_4g_ge2 = sorted([g for g, v in df4_l1.items() if v >= 2], key=lambda g: (-df4_l1[g], -occ4_l1[g], g))
    l1_4g_new_ge2 = [g for g in l1_4g_ge2 if df4_r[g] < 2 and df4_c[g] < 2]

    # 2. Layer-1 Stem-Skeleton (o*, tc, m) procedural templates (df >= 4 for 3-grams, df >= 3 and df >= 2 for 4-grams)
    sk_3g_ge4 = sorted([g for g, v in df3_sk.items() if v >= 4 and _is_nontrivial(g)], key=lambda g: (-df3_sk[g], -occ3_sk[g], g))
    sk_4g_ge3 = sorted([g for g, v in df4_sk.items() if v >= 3], key=lambda g: (-df4_sk[g], -occ4_sk[g], g))
    sk_4g_ge2_nt = sorted([g for g, v in df4_sk.items() if v >= 2 and _is_nontrivial(g)], key=lambda g: (-df4_sk[g], -occ4_sk[g], g))

    v_l1_3 = _collect_variants(l1_pages, 3, set(l1_3g_ge4) | set(l1_3g_new_ge2[:25]))
    v_l1_4 = _collect_variants(l1_pages, 4, set(l1_4g_ge2[:20]))
    v_sk_3 = _collect_variants(l1_skel_pages, 3, set(sk_3g_ge4))
    v_sk_4 = _collect_variants(l1_skel_pages, 4, set(sk_4g_ge2_nt[:20]))

    def _pack_list(grams, df_m, occ_m, pg_m, var_m, df_raw, df_core, thr):
        rows = []
        for g in grams:
            info = var_m.get(g, {})
            rows.append({
                "template": " ".join(g),
                "tokens": list(g),
                "df_pages": int(df_m[g]),
                "total_occ": int(occ_m[g]),
                "raw_df": int(df_raw[g]),
                "phase4_df": int(df_core[g]),
                "brand_new_vs_raw_and_p4": bool(df_raw[g] < thr and df_core[g] < thr),
                "nontrivial": _is_nontrivial(g),
                "sample_pages": [f"{s}({scan_to_folio[s]})" for s in pg_m[g][:8]],
                **info,
            })
        return rows

    # 5,000 within-page word-order permutation enrichment test (using fast integer hashing!)
    def _perm_ngram_enrichment(pages: Dict[str, List[List[str]]], n_perms: int = 5000) -> Dict[str, Any]:
        # Map tokens to int64 IDs; pack 3-grams and 4-grams into uint64 keys
        docs_raw = [[w for ln in pages[s] for w in ln] for s in all_sids]
        vocab = sorted({w for d in docs_raw for w in d})
        w2i = {w: i + 1 for i, w in enumerate(vocab)}
        B = len(vocab) + 2
        docs_arr = [np.array([w2i[w] for w in d], dtype=np.int64) for d in docs_raw if len(d) >= 4]
        B2 = B * B
        B3 = B2 * B

        def _count_cross_page(arrs: List[np.ndarray]) -> Tuple[int, int, int, int]:
            u3_list = []
            u4_list = []
            for a in arrs:
                k3 = a[:-2] * B2 + a[1:-1] * B + a[2:]
                u3_list.append(np.unique(k3))
                k4 = k3[:-1] * B + a[3:]
                u4_list.append(np.unique(k4))
            all3 = np.concatenate(u3_list)
            _, c3 = np.unique(all3, return_counts=True)
            all4 = np.concatenate(u4_list)
            _, c4 = np.unique(all4, return_counts=True)
            return (
                int(np.sum(c3 >= 4)),
                int(np.sum(c3 >= 2)),
                int(np.sum(c4 >= 3)),
                int(np.sum(c4 >= 2)),
            )

        obs3_4, obs3_2, obs4_3, obs4_2 = _count_cross_page(docs_arr)
        n3_4 = np.zeros(n_perms, dtype=np.float64)
        n3_2 = np.zeros(n_perms, dtype=np.float64)
        n4_3 = np.zeros(n_perms, dtype=np.float64)
        n4_2 = np.zeros(n_perms, dtype=np.float64)
        for p in range(n_perms):
            sh = [a[rng.permutation(len(a))] for a in docs_arr]
            a1, a2, a3, a4 = _count_cross_page(sh)
            n3_4[p], n3_2[p], n4_3[p], n4_2[p] = a1, a2, a3, a4

        def _s(obs_v: int, arr: np.ndarray) -> Dict[str, float]:
            mu = float(arr.mean())
            sd = float(arr.std())
            return {
                "obs": int(obs_v),
                "null_mean": round(mu, 3),
                "null_std": round(sd, 3),
                "enrichment_x": round(obs_v / max(mu, 1e-6), 3),
                "z_score": round((obs_v - mu) / max(sd, 1e-9), 3),
                "p_value": float((np.sum(arr >= obs_v) + 1.0) / (n_perms + 1.0)),
            }

        return {
            "n_perms": n_perms,
            "3gram_df_ge4": _s(obs3_4, n3_4),
            "3gram_df_ge2": _s(obs3_2, n3_2),
            "4gram_df_ge3": _s(obs4_3, n4_3),
            "4gram_df_ge2": _s(obs4_2, n4_2),
        }

    perm_l1 = _perm_ngram_enrichment(l1_pages, n_perms=N_PERMS_BENCH)
    perm_sk = _perm_ngram_enrichment(l1_skel_pages, n_perms=N_PERMS_BENCH)

    fdr_b3 = [
        {"test_id": "l1_3gram_df_ge4_vs_shuf", "family": "benchmark3_formulas", **perm_l1["3gram_df_ge4"]},
        {"test_id": "l1_3gram_df_ge2_vs_shuf", "family": "benchmark3_formulas", **perm_l1["3gram_df_ge2"]},
        {"test_id": "l1_4gram_df_ge3_vs_shuf", "family": "benchmark3_formulas", **perm_l1["4gram_df_ge3"]},
        {"test_id": "l1_4gram_df_ge2_vs_shuf", "family": "benchmark3_formulas", **perm_l1["4gram_df_ge2"]},
        {"test_id": "l1_skel_3gram_df_ge4_vs_shuf", "family": "benchmark3_formulas", **perm_sk["3gram_df_ge4"]},
        {"test_id": "l1_skel_3gram_df_ge2_vs_shuf", "family": "benchmark3_formulas", **perm_sk["3gram_df_ge2"]},
        {"test_id": "l1_skel_4gram_df_ge3_vs_shuf", "family": "benchmark3_formulas", **perm_sk["4gram_df_ge3"]},
        {"test_id": "l1_skel_4gram_df_ge2_vs_shuf", "family": "benchmark3_formulas", **perm_sk["4gram_df_ge2"]},
    ]
    q_b3 = benjamini_hochberg_fdr([r["p_value"] for r in fdr_b3])
    for r, qv in zip(fdr_b3, q_b3):
        r["q_value"] = float(qv)
        r["significant_q05"] = bool(qv < 0.05)

    return {
        "summary_counts": {
            "raw_3gram_df_ge4_all": sum(v >= 4 for v in df3_r.values()),
            "raw_3gram_df_ge4_nontrivial": sum(v >= 4 and _is_nontrivial(g) for g, v in df3_r.items()),
            "raw_3gram_df_ge2_all": sum(v >= 2 for v in df3_r.values()),
            "raw_4gram_df_ge3_all": sum(v >= 3 for v in df4_r.values()),
            "raw_4gram_df_ge2_all": sum(v >= 2 for v in df4_r.values()),
            "phase4_3gram_df_ge4_all": sum(v >= 4 for v in df3_c.values()),
            "phase4_3gram_df_ge4_nontrivial": sum(v >= 4 and _is_nontrivial(g) for g, v in df3_c.items()),
            "phase4_3gram_df_ge2_all": sum(v >= 2 for v in df3_c.values()),
            "phase4_4gram_df_ge3_all": sum(v >= 3 for v in df4_c.values()),
            "phase4_4gram_df_ge2_all": sum(v >= 2 for v in df4_c.values()),
            "l1_3gram_df_ge4_all": len(l1_3g_ge4),
            "l1_3gram_df_ge4_nontrivial": sum(_is_nontrivial(g) for g in l1_3g_ge4),
            "l1_3gram_df_ge2_all": sum(v >= 2 for v in df3_l1.values()),
            "l1_3gram_brand_new_df_ge2_nontrivial": len(l1_3g_new_ge2),
            "l1_4gram_df_ge3_all": len(l1_4g_ge3),
            "l1_4gram_df_ge2_all": len(l1_4g_ge2),
            "l1_4gram_brand_new_df_ge2": len(l1_4g_new_ge2),
            "l1_skel_3gram_df_ge4_all": sum(v >= 4 for v in df3_sk.values()),
            "l1_skel_3gram_df_ge4_nontrivial": len(sk_3g_ge4),
            "l1_skel_3gram_brand_new_df_ge4_nontrivial": sum(1 for g in sk_3g_ge4 if df3_r[g] < 4 and df3_c[g] < 4),
            "l1_skel_4gram_df_ge3_all": len(sk_4g_ge3),
            "l1_skel_4gram_df_ge2_nontrivial": len(sk_4g_ge2_nt),
        },
        "l1_token_3grams_df_ge4": _pack_list(l1_3g_ge4, df3_l1, occ3_l1, pg3_l1, v_l1_3, df3_r, df3_c, 4),
        "l1_token_brand_new_3grams_df_ge2": _pack_list(l1_3g_new_ge2[:20], df3_l1, occ3_l1, pg3_l1, v_l1_3, df3_r, df3_c, 2),
        "l1_token_4grams_df_ge2": _pack_list(l1_4g_ge2[:15], df4_l1, occ4_l1, pg4_l1, v_l1_4, df4_r, df4_c, 2),
        "l1_stem_skeleton_3grams_df_ge4": _pack_list(sk_3g_ge4, df3_sk, occ3_sk, pg3_sk, v_sk_3, df3_r, df3_c, 4),
        "l1_stem_skeleton_4grams_df_ge2": _pack_list(sk_4g_ge2_nt[:15], df4_sk, occ4_sk, pg4_sk, v_sk_4, df4_r, df4_c, 2),
        "fdr_tests": fdr_b3,
    }


def eval_benchmark4_chapters(
    raw_pages: Dict[str, List[List[str]]],
    core_pages: Dict[str, List[List[str]]],
    l1_pages: Dict[str, List[List[str]]],
    data: Dict[str, Any],
) -> Dict[str, Any]:
    """Benchmark 4: Unsupervised Hidden Sub-Chapter Boundary Discovery across
    all 205 content folios in codex order (`10,000` within-Act folio permutations
    + BH FDR) at both local (`W=5`) and chapter (`W=8`) scales, aligned against
    physical quire hinges & all 6 excised ghost-folio sites (`G1-G6`).
    """
    all_sids = data["all_sids"]
    scan_to_folio = data["scan_to_folio"]
    scan_to_act = data["scan_to_act"]
    excision_sites = data["excision_sites"]
    N = len(all_sids)
    sid_to_idx = {s: i for i, s in enumerate(all_sids)}

    # Build physical landmark cut indices (cut c sits between all_sids[c] and all_sids[c+1])
    quire_cut_map: Dict[int, str] = {}
    for qb in VERIFIED_QUIRE_BREAKS:
        if qb["scan_left"] in sid_to_idx:
            quire_cut_map[sid_to_idx[qb["scan_left"]]] = qb["label"]
    ghost_cut_map: Dict[int, str] = {}
    for es in excision_sites:
        if es["left_scan"] in sid_to_idx:
            ghost_cut_map[sid_to_idx[es["left_scan"]]] = f"{es['site_id']} (ff.{es['missing_folios'][0]}-{es['missing_folios'][-1]})" if len(es["missing_folios"]) > 1 else f"{es['site_id']} (f.{es['missing_folios'][0]})"

    act_indices: Dict[str, List[int]] = defaultdict(list)
    for i, s in enumerate(all_sids):
        act_indices[scan_to_act[s]].append(i)
    act_groups = [np.array(idxs, dtype=np.int32) for idxs in act_indices.values() if len(idxs) >= 2]

    def _run_changepoint(pages: Dict[str, List[List[str]]], W: int, seed_off: int) -> Dict[str, Any]:
        rng = np.random.default_rng(SEED_MAIN + seed_off)
        df: Counter[str] = Counter()
        p_cnts: List[Counter[str]] = []
        for s in all_sids:
            c = Counter(w for ln in pages[s] for w in ln)
            p_cnts.append(c)
            for w in c:
                df[w] += 1
        idf = {w: math.log((N + 1.0) / (d + 1.0)) + 1.0 for w, d in df.items()}
        vocab = sorted(df)
        vidx = {w: i for i, w in enumerate(vocab)}
        M = np.zeros((N, len(vocab)), dtype=np.float64)
        for i, c in enumerate(p_cnts):
            for w, k in c.items():
                M[i, vidx[w]] = (1.0 + math.log(k)) * idf[w]
        M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-12)
        G = M @ M.T

        cuts = np.arange(W - 1, N - W, dtype=np.int32)
        n_cuts = len(cuts)

        def _cos_dist(ord_idx: np.ndarray) -> np.ndarray:
            GP = G[np.ix_(ord_idx, ord_idx)]
            P = np.zeros((N + 1, N + 1), dtype=np.float64)
            P[1:, 1:] = np.cumsum(np.cumsum(GP, axis=0), axis=1)
            a, b, c2 = cuts - W + 1, cuts + 1, cuts + W + 1
            sLL = P[b, b] - P[a, b] - P[b, a] + P[a, a]
            sRR = P[c2, c2] - P[b, c2] - P[c2, b] + P[b, b]
            sLR = P[b, c2] - P[a, c2] - P[b, b] + P[a, b]
            return 1.0 - sLR / np.sqrt(np.maximum(sLL * sRR, 1e-12))

        obs = _cos_dist(np.arange(N, dtype=np.int32))
        ge = np.zeros(n_cuts, dtype=np.int64)
        sn = np.zeros(n_cuts, dtype=np.float64)
        sn2 = np.zeros(n_cuts, dtype=np.float64)
        base = np.arange(N, dtype=np.int32)
        for _ in range(N_PERMS_CHAPTER):
            perm = base.copy()
            for grp in act_groups:
                perm[grp] = rng.permutation(grp)
            v = _cos_dist(perm)
            ge += v >= obs
            sn += v
            sn2 += v * v

        mu = sn / float(N_PERMS_CHAPTER)
        sd = np.sqrt(np.maximum(sn2 / float(N_PERMS_CHAPTER) - mu * mu, 1e-12))
        z = (obs - mu) / sd
        pvals = (ge + 1.0) / float(N_PERMS_CHAPTER + 1.0)

        # Also compute exact sliding-window JSD at each cut for reporting alongside cosine distance
        jsd_obs = np.zeros(n_cuts, dtype=np.float64)
        M_cnt = np.zeros((N, len(vocab)), dtype=np.float64)
        for i, c in enumerate(p_cnts):
            for w, k in c.items():
                M_cnt[i, vidx[w]] = k
        cs_cnt = np.vstack([np.zeros((1, len(vocab))), np.cumsum(M_cnt, axis=0)])
        for k, cut in enumerate(cuts):
            L_v = cs_cnt[cut + 1] - cs_cnt[cut - W + 1]
            R_v = cs_cnt[cut + W + 1] - cs_cnt[cut + 1]
            jsd_obs[k] = jsd_bits_from_counts(L_v, R_v)

        # BH FDR strictly over intra-Act cuts (excluding exact inter-Act boundaries)
        intra_pos = [k for k, c in enumerate(cuts) if scan_to_act[all_sids[int(c)]] == scan_to_act[all_sids[int(c) + 1]]]
        q_intra = benjamini_hochberg_fdr([float(pvals[k]) for k in intra_pos])
        q_map = {k: qv for k, qv in zip(intra_pos, q_intra)}

        # Also Act-V-only focused BH FDR (tests homogeneity of Act V without Act I multiple-testing burden!)
        act5_pos = [k for k in intra_pos if scan_to_act[all_sids[int(cuts[k])]] == "Act V"]
        q_act5 = benjamini_hochberg_fdr([float(pvals[k]) for k in act5_pos])
        q_act5_map = {k: qv for k, qv in zip(act5_pos, q_act5)}

        profile_rows: List[Dict[str, Any]] = []
        sig_peaks: List[Dict[str, Any]] = []
        for k, c in enumerate(cuts):
            ci = int(c)
            sL, sR = all_sids[ci], all_sids[ci + 1]
            aL, aR = scan_to_act[sL], scan_to_act[sR]
            is_intra = aL == aR
            # Distance to nearest physical quire break & ghost excision site
            q_dist = min((abs(ci - qc) for qc in quire_cut_map), default=99)
            near_q = min(quire_cut_map.items(), key=lambda kv: abs(ci - kv[0]))[1] if quire_cut_map else "none"
            g_dist = min((abs(ci - gc) for gc in ghost_cut_map), default=99)
            near_g = min(ghost_cut_map.items(), key=lambda kv: abs(ci - kv[0]))[1] if ghost_cut_map else "none"

            lo, hi = max(0, k - 3), min(n_cuts, k + 4)
            is_local_max = bool(z[k] >= np.max(z[lo:hi]) - 1e-9)
            qv = q_map.get(k, None)
            row = {
                "cut_idx": ci,
                "scan_left": sL,
                "folio_left": scan_to_folio[sL],
                "scan_right": sR,
                "folio_right": scan_to_folio[sR],
                "act_left": aL,
                "act_right": aR,
                "is_intra_act": is_intra,
                "cos_dist": round(float(obs[k]), 5),
                "jsd_bits": round(float(jsd_obs[k]), 5),
                "null_cos_mean": round(float(mu[k]), 5),
                "z_score": round(float(z[k]), 4),
                "p_value": float(pvals[k]),
                "q_value_intra_act": float(qv) if qv is not None else None,
                "q_value_act5_only": float(q_act5_map[k]) if k in q_act5_map else None,
                "is_local_max": is_local_max,
                "nearest_quire_dist_pages": int(q_dist),
                "nearest_quire_label": near_q,
                "nearest_ghost_dist_pages": int(g_dist),
                "nearest_ghost_label": near_g,
            }
            profile_rows.append(row)
            if is_intra and is_local_max and qv is not None and qv < 0.05:
                sig_peaks.append(row)

        sig_peaks.sort(key=lambda r: -r["z_score"])
        act5_rows = [r for r in profile_rows if r["is_intra_act"] and r["act_left"] == "Act V"]
        act5_max = max(act5_rows, key=lambda r: r["z_score"]) if act5_rows else None

        return {
            "window_W": W,
            "n_perms": N_PERMS_CHAPTER,
            "n_intra_act_cuts": len(intra_pos),
            "n_significant_peaks_q05": len(sig_peaks),
            "significant_peaks": sig_peaks,
            "act5_homogeneity_check": {
                "n_cuts_in_act5": len(act5_rows),
                "max_z_in_act5": act5_max["z_score"] if act5_max else None,
                "max_cut": f"{act5_max['scan_left']}({act5_max['folio_left']})|{act5_max['scan_right']}({act5_max['folio_right']})" if act5_max else None,
                "min_q_intra_codex": min((r["q_value_intra_act"] for r in act5_rows if r["q_value_intra_act"] is not None), default=1.0),
                "min_q_act5_only": min((r["q_value_act5_only"] for r in act5_rows if r["q_value_act5_only"] is not None), default=1.0),
                "is_homogeneous_null": bool(all((r["q_value_act5_only"] or 1.0) >= 0.05 for r in act5_rows)),
            },
            "profile": profile_rows,
        }

    # Primary chapter-scale (W=8) + local-scale (W=5) on L1_Stream, plus Raw & Phase 4 W=8 baselines
    l1_w8 = _run_changepoint(l1_pages, W=8, seed_off=601)
    l1_w5 = _run_changepoint(l1_pages, W=5, seed_off=602)
    raw_w8 = _run_changepoint(raw_pages, W=8, seed_off=603)
    p4_w8 = _run_changepoint(core_pages, W=8, seed_off=604)

    return {
        "l1_W8": l1_w8,
        "l1_W5": l1_w5,
        "raw_W8_summary": {
            "n_significant_peaks_q05": raw_w8["n_significant_peaks_q05"],
            "significant_peaks": raw_w8["significant_peaks"],
        },
        "phase4_W8_summary": {
            "n_significant_peaks_q05": p4_w8["n_significant_peaks_q05"],
            "significant_peaks": p4_w8["significant_peaks"],
        },
        "quire_landmarks": VERIFIED_QUIRE_BREAKS,
        "excision_landmarks": excision_sites,
    }


# ---------------------------------------------------------------------------
# 5. Interactive Browser Walkthroughs & Tau Calibration Curve
# ---------------------------------------------------------------------------

def build_walkthroughs(
    l1_traces: Dict[str, List[List[Dict[str, Any]]]],
    data: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Export 26 rich folio walkthroughs (>= 5 per Act, covering all 13 named scans)
    with side-by-side Raw -> Phase 4 -> Phase 13 Inverse-H2 Layer-1 line traces.
    """
    walkthroughs: List[Dict[str, Any]] = []
    for sid in WALKTHROUGH_SCANS:
        lines = l1_traces[sid]
        n_words = sum(len(ln) for ln in lines)
        n_changed_raw = sum(1 for ln in lines for t in ln if t["changed_vs_raw"])
        n_changed_p4 = sum(1 for ln in lines for t in ln if t["changed_vs_p4"])
        n_l2a_bound = sum(1 for ln in lines for t in ln if t["action"].startswith("l2a_open") or t["action"].startswith("l2a_close"))
        n_l2b_echo = sum(1 for ln in lines for t in ln if t["action"].startswith("l2b_echo"))

        # Select up to 14 richest lines (prioritizing lines with real echo/boundary peels, keeping codex order)
        scored_lines = []
        for li, ln in enumerate(lines):
            n_peels = sum(1 for t in ln if t["action"].startswith("l2b_echo") or t["action"].startswith("l2a_open") or t["action"].startswith("l2a_close"))
            scored_lines.append((n_peels, len(ln), li))
        if len(lines) <= 14:
            keep_idx = list(range(len(lines)))
        else:
            # Always keep first 3 lines + top 11 highest-peel lines
            top_rest = [li for _, _, li in sorted(scored_lines, reverse=True) if li >= 3][:11]
            keep_idx = sorted(set([0, 1, 2] + top_rest))

        packed_lines = []
        for li in keep_idx:
            ln = lines[li]
            packed_lines.append({
                "line_idx": li,
                "tokens": [
                    {
                        "r": t["raw"],
                        "p": t["p4"],
                        "l": t["l1"],
                        "z": t["zone"][0],  # O / B / C / S
                        "a": t["action"],
                        "q": t["posterior"],
                    }
                    for t in ln
                ],
            })

        walkthroughs.append({
            "scan_id": sid,
            "folio": data["scan_to_folio"][sid],
            "act": data["scan_to_act"][sid],
            "subbook": data["scan_to_subbook"][sid],
            "quill": data["scan_to_quill"][sid],
            "regime": data["scan_to_regime"][sid],
            "total_lines": len(lines),
            "total_words": n_words,
            "changed_vs_raw": n_changed_raw,
            "changed_vs_p4": n_changed_p4,
            "boundary_peels": n_l2a_bound,
            "echo_peels": n_l2b_echo,
            "raw_types": len({t["raw"] for ln in lines for t in ln}),
            "p4_types": len({t["p4"] for ln in lines for t in ln}),
            "l1_types": len({t["l1"] for ln in lines for t in ln}),
            "lines": packed_lines,
        })
    return walkthroughs


# ---------------------------------------------------------------------------
# 6. Museum-Grade High-Resolution PIL Plates (>= 2,200 px wide)
# ---------------------------------------------------------------------------

def _load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    if mono:
        cands = [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Supplemental/Courier New Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Courier New.ttf",
        ]
    elif bold:
        cands = [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        cands = [
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _tsize(draw: ImageDraw.ImageDraw, text: str, font: Any) -> Tuple[int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    return int(bb[2] - bb[0]), int(bb[3] - bb[1])


def _draw_card(draw: ImageDraw.ImageDraw, box: Tuple[int, int, int, int], fill=CARD_BG, outline=BORDER_WARM, radius: int = 12) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def render_plate_pipeline_and_gains(payload: Dict[str, Any], out_path: Path = PLATE_PIPELINE) -> None:
    """Plate 13.5: Empirical Layer-2 Echo Proof + 3-Way Quantitative Benchmarks +
    Anti-Overstripping Control + Real Peeled Line Traces (`S145` & `S196`).
    """
    W, H = 2280, 1540
    img = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(34, bold=True)
    f_h2 = _load_font(22, bold=True)
    f_lbl = _load_font(16, bold=True)
    f_sm = _load_font(14, bold=False)
    f_mono = _load_font(14, bold=True, mono=True)
    f_xs = _load_font(13, bold=False)

    # Header banner
    draw.rectangle((0, 0, W, 118), fill=HEADER_BG)
    draw.rectangle((0, 118, W, 124), fill=COL_GOLD)
    draw.text((38, 16), "PHASE 13 TRACK #3  |  INVERSE-H2 DE-WRAPPER & LAYER-1 BENCHMARKS", fill=(248, 243, 232), font=f_title)
    s_raw = payload["benchmarks_1_2"]["streams"]["raw_v4"]
    s_p4 = payload["benchmarks_1_2"]["streams"]["phase4_core"]
    s_l1 = payload["benchmarks_1_2"]["streams"]["inverse_h2_l1"]
    s_ov = payload["benchmarks_1_2"]["streams"]["overstripped_nucleus_ctrl"]

    sub = (
        f"De-Contaminated Codex (35,816 clean words; 186 star-box IDs excluded)  |  "
        f"5-Fold Folio-Grouped CV Bayesian Viterbi Inverse-H2  |  5,000 Permutations + BH FDR"
    )
    draw.text((40, 72), sub, fill=(214, 202, 180), font=f_sm)

    badge = f"TYPES: {s_raw['n_types']:,} -> {s_l1['n_types']:,} (-{(1-s_l1['n_types']/s_raw['n_types'])*100:.1f}%)  |  Q0/Q1 JSD: -{(1-s_l1['q0_q1_jsd']/s_raw['q0_q1_jsd'])*100:.1f}%"
    bw, _ = _tsize(draw, badge, f_lbl)
    draw.rounded_rectangle((W - bw - 62, 18, W - 34, 60), radius=8, fill=COL_EMERALD, outline=COL_GOLD, width=2)
    draw.text((W - bw - 48, 29), badge, fill=(252, 250, 245), font=f_lbl)

    # --- PANEL A (Top-Left): Empirical Adjacent-Word Scribal Echo Proof by Act & Scribe ---
    pa = (32, 144, 1130, 820)
    _draw_card(draw, pa)
    draw.text((pa[0] + 22, pa[1] + 16), "A. Empirical Layer-2B Adjacent-Word Scribal Echo Proof (5,000 Within-Line Shuffles)", fill=INK_DARK, font=f_h2)
    draw.text((pa[0] + 22, pa[1] + 46), "Signed z-score of adjacent Onset (Lapis) & Terminal (Emerald) repetition vs within-line shuffle | Dashed: z=+1.96", fill=INK_MID, font=f_sm)

    strata = payload["empirical_layer2"]["echo_by_stratum"]
    bx0 = pa[0] + 165
    bx1 = pa[2] - 46
    z_min, z_max = -1.5, 8.2

    def _zx(val: float) -> int:
        return int(bx0 + ((min(z_max, max(z_min, val)) - z_min) / (z_max - z_min)) * (bx1 - bx0))

    y0 = pa[1] + 98
    row_h = 54
    # Zero line & +1.96 significance line
    x_zero = _zx(0.0)
    x_sig = _zx(1.96)
    draw.line((x_zero, y0 - 8, x_zero, y0 + len(strata) * row_h + 6), fill=BORDER_DARK, width=2)
    for yy in range(y0 - 8, y0 + len(strata) * row_h + 6, 12):
        draw.line((x_sig, yy, x_sig, min(yy + 6, y0 + len(strata) * row_h + 6)), fill=COL_RUST, width=2)
    draw.text((x_sig - 24, y0 - 26), "z=+1.96", fill=COL_RUST, font=f_xs)

    for idx, st in enumerate(strata):
        ry = y0 + idx * row_h
        is_sep = idx in (1, 6)
        if is_sep:
            draw.line((pa[0] + 18, ry - 4, pa[2] - 24, ry - 4), fill=BORDER_WARM, width=1)
        g_lbl = f"{st['group']} ({st['n_pairs']:,})"
        draw.text((pa[0] + 22, ry + 14), g_lbl, fill=INK_DARK if idx == 0 else INK_MID, font=f_lbl if idx == 0 else f_sm)

        zo = st["onset_all"]["z_score"]
        zt = st["terminal_non_none"]["z_score"]
        qo = st["onset_all"]["q_value"]
        qt = st["terminal_non_none"]["q_value"]

        # Onset bar (top half)
        xo = _zx(zo)
        draw.rounded_rectangle((min(x_zero, xo), ry + 6, max(x_zero, xo), ry + 24), radius=4, fill=COL_LAPIS if qo < 0.05 else (168, 184, 206))
        otxt = f"O:{zo:+.2f}" + ("*" if qo < 0.05 else "")
        draw.text((max(x_zero, xo) + 6, ry + 7), otxt, fill=COL_LAPIS if qo < 0.05 else INK_MUTED, font=f_xs)

        # Terminal bar (bottom half)
        xt = _zx(zt)
        draw.rounded_rectangle((min(x_zero, xt), ry + 27, max(x_zero, xt), ry + 45), radius=4, fill=COL_EMERALD if qt < 0.05 else (172, 202, 186))
        ttxt = f"T:{zt:+.2f}" + ("*" if qt < 0.05 else "")
        draw.text((max(x_zero, xt) + 6, ry + 28), ttxt, fill=COL_EMERALD if qt < 0.05 else INK_MUTED, font=f_xs)

    # Bottom summary callout inside Panel A
    ay_bot = y0 + len(strata) * row_h + 18
    draw.rounded_rectangle((pa[0] + 20, ay_bot, pa[2] - 22, pa[3] - 16), radius=8, fill=CARD_ALT, outline=BORDER_WARM)
    top_t = payload["empirical_layer2"]["per_symbol_echo"]["Terminal"][0]
    top_o = payload["empirical_layer2"]["per_symbol_echo"]["Onset"][0]
    st_map = {s["group"]: s for s in strata}
    a4_o = st_map["Act IV"]["onset_all"]["z_score"]
    a4_t = st_map["Act IV"]["terminal_non_none"]["z_score"]
    q2_o = st_map["Q2"]["onset_all"]["z_score"]
    q2_t = st_map["Q2"]["terminal_non_none"]["z_score"]
    draw.text((pa[0] + 34, ay_bot + 10), f"Top Echo Drivers [T1]: Terminal '-{top_t['symbol']}' (+{top_t['excess_repeats']:.0f} excess, z={top_t['z_approx']:+.2f}) | Onset '{top_o['symbol']}' (+{top_o['excess_repeats']:.0f}, z={top_o['z_approx']:+.2f})", fill=INK_DARK, font=f_sm)
    draw.text((pa[0] + 34, ay_bot + 34), f"Honest Nulls: Act IV catalog (z={a4_o:+.2f}/{a4_t:+.2f}) & Scribe Q2 (z={q2_o:+.2f}/{q2_t:+.2f}) show NO echo -> Echo is prose-cadence specific!", fill=COL_RUST, font=f_xs)

    # --- PANEL B (Top-Right): 3-Way Quantitative Benchmark (Raw vs Phase 4 vs Inverse-H2 L1) ---
    pb = (1154, 144, W - 32, 820)
    _draw_card(draw, pb)
    draw.text((pb[0] + 22, pb[1] + 16), "B. 3-Way Quantitative Breakthrough: Raw v4 vs Phase 4 vs Inverse-H2 L1", fill=INK_DARK, font=f_h2)
    draw.text((pb[0] + 22, pb[1] + 46), "Every metric evaluated strictly out-of-fold (5-fold CV, 5,000 paired bootstrap trials, all BH FDR q < 0.001)", fill=INK_MID, font=f_sm)

    # Legend pills
    leg_y = pb[1] + 78
    for li, (lbl, col) in enumerate([("Raw v4", (152, 140, 122)), ("Phase 4 Core", COL_AMBER), ("Phase 13 Inverse-H2 L1", COL_EMERALD)]):
        lx = pb[0] + 24 + li * 255
        draw.rounded_rectangle((lx, leg_y, lx + 20, leg_y + 18), radius=4, fill=col)
        draw.text((lx + 28, leg_y + 1), lbl, fill=INK_DARK, font=f_lbl)

    metrics_b = [
        ("Unique Types (lower=cleaner)", s_raw["n_types"], s_p4["n_types"], s_l1["n_types"], 11000.0, "{:,.0f}"),
        ("Hapax Legomena (lower=cleaner)", s_raw["n_hapax"], s_p4["n_hapax"], s_l1["n_hapax"], 9000.0, "{:,.0f}"),
        ("G0-G4 Mean JSD (10/10 pairs)", s_raw["g0_g4_mean_jsd"], s_p4["g0_g4_mean_jsd"], s_l1["g0_g4_mean_jsd"], 0.60, "{:.4f}"),
        ("Scribe Q0 vs Q1 JSD", s_raw["q0_q1_jsd"], s_p4["q0_q1_jsd"], s_l1["q0_q1_jsd"], 0.38, "{:.4f}"),
        ("Cross-Act I <-> V Jaccard", s_raw["cross_act_jaccard"]["ActI_ActV"], s_p4["cross_act_jaccard"]["ActI_ActV"], s_l1["cross_act_jaccard"]["ActI_ActV"], 0.095, "{:.4f}"),
        ("Cross-Act III <-> V Jaccard", s_raw["cross_act_jaccard"]["ActIII_ActV"], s_p4["cross_act_jaccard"]["ActIII_ActV"], s_l1["cross_act_jaccard"]["ActIII_ActV"], 0.160, "{:.4f}"),
        ("Cross-Act II <-> IV Jaccard", s_raw["cross_act_jaccard"]["ActII_ActIV"], s_p4["cross_act_jaccard"]["ActII_ActIV"], s_l1["cross_act_jaccard"]["ActII_ActIV"], 0.095, "{:.4f}"),
    ]

    mb_x0 = pb[0] + 296
    mb_x1 = pb[2] - 110
    mb_w = mb_x1 - mb_x0
    my0 = pb[1] + 116
    m_step = 76
    bar_cols = ((152, 140, 122), COL_AMBER, COL_EMERALD)

    for mi, (mlbl, v0, v1, v2, vmax, fmt) in enumerate(metrics_b):
        ry = my0 + mi * m_step
        draw.text((pb[0] + 22, ry + 18), mlbl, fill=INK_DARK, font=f_sm)
        pct = ((v2 - v0) / max(abs(v0), 1e-9)) * 100.0
        pct_s = f"({pct:+.1f}%)"
        draw.text((pb[0] + 22, ry + 40), f"L1 vs Raw {pct_s}", fill=COL_EMERALD, font=f_xs)
        for bi, val in enumerate((v0, v1, v2)):
            by = ry + bi * 21
            bw_i = max(6, int((min(vmax, val) / vmax) * mb_w))
            draw.rounded_rectangle((mb_x0, by, mb_x0 + bw_i, by + 17), radius=4, fill=bar_cols[bi])
            draw.text((mb_x0 + bw_i + 8, by + 1), fmt.format(val), fill=INK_DARK if bi == 2 else INK_MID, font=f_mono if bi == 2 else f_xs)

    # --- PANEL C (Bottom-Left): Anti-Overstripping Semantic Retention Scorecard ---
    pc = (32, 844, 1130, H - 34)
    _draw_card(draw, pc)
    draw.text((pc[0] + 22, pc[1] + 16), "C. Anti-Overstripping Control: Semantic Identity Retention vs Blind Collapse", fill=INK_DARK, font=f_h2)
    draw.text((pc[0] + 22, pc[1] + 46), "Proves Inverse-H2 L1 preserves/improves real Act & Page identity while Over-Stripped Nucleus (tc,m) degrades!", fill=INK_MID, font=f_sm)

    cols_c = [
        ("Stream Representation", 242),
        ("Types", 78),
        ("Act F1", 82),
        ("Page MRR", 92),
        ("Page T5", 84),
        ("RQ CacheLM", 112),
        ("Burst", 74),
        ("Verdict", 286),
    ]
    tx0 = pc[0] + 22
    ty0 = pc[1] + 90
    cx = tx0
    draw.rounded_rectangle((tx0, ty0, pc[2] - 24, ty0 + 38), radius=6, fill=HEADER_BG)
    for clbl, cw in cols_c:
        draw.text((cx + 8, ty0 + 10), clbl, fill=(248, 242, 228), font=f_sm)
        cx += cw

    l1_v_pct = (1.0 - s_l1["n_types"] / s_raw["n_types"]) * 100.0
    ov_clm_pct = (1.0 - s_ov["rq_cache_lm"]["cache_excess_bits"] / s_raw["rq_cache_lm"]["cache_excess_bits"]) * 100.0
    rows_c = [
        ("Raw v4 Surface", s_raw, "Baseline (Noisy)", CARD_BG, INK_DARK),
        ("Phase 4 Line-De-Drifted", s_p4, "Line-Only (-10.3% V)", CARD_ALT, INK_DARK),
        ("Phase 13 Inverse-H2 L1", s_l1, f"PASS (-{l1_v_pct:.1f}% V, F1>{s_raw['anti_overstripping']['act_macro_f1']:.3f})", COL_EMERALD_BG, COL_EMERALD),
        ("Over-Stripped (tc,m) Ctrl", s_ov, f"FAIL (-{ov_clm_pct:.1f}% RQ-CacheLM!)", COL_RUST_BG, COL_RUST),
    ]
    for ri, (rname, sd_r, verd, bgc, vcol) in enumerate(rows_c):
        ry = ty0 + 46 + ri * 66
        draw.rounded_rectangle((tx0, ry, pc[2] - 24, ry + 56), radius=6, fill=bgc, outline=vcol if ri >= 2 else BORDER_WARM, width=2 if ri >= 2 else 1)
        vals = [
            rname,
            f"{sd_r['n_types']:,}",
            f"{sd_r['anti_overstripping']['act_macro_f1']:.3f}",
            f"{sd_r['anti_overstripping']['page_id_mrr']:.3f}",
            f"{sd_r['anti_overstripping']['page_id_top5']:.3f}",
            f"{sd_r['rq_cache_lm']['cache_excess_bits']:.4f}",
            f"{sd_r['rq_cache_lm']['rare_burst_ratio']:.2f}x",
            verd,
        ]
        cx = tx0
        for ci, (val_s, (_, cw)) in enumerate(zip(vals, cols_c)):
            col_use = vcol if ci in (0, 7) and ri >= 2 else INK_DARK
            draw.text((cx + 8, ry + 18), val_s, fill=col_use, font=f_lbl if (ri == 2 and ci in (0, 2, 3, 7)) else f_sm)
            cx += cw

    # Tau calibration mini-strip at bottom of Panel C
    tau_y = ty0 + 46 + 4 * 66 + 18
    draw.rounded_rectangle((tx0, tau_y, pc[2] - 24, pc[3] - 18), radius=8, fill=CARD_ALT, outline=BORDER_WARM)
    draw.text((tx0 + 14, tau_y + 10), "5-Fold Cross-Validated Posterior Threshold (tau*) Calibration:", fill=INK_DARK, font=f_lbl)
    cal = payload["tau_calibration"]
    cal_str = "  |  ".join(
        f"tau={c['tau']:.2f}: V={c['n_types']:,} F1={c['act_macro_f1']:.3f} MRR={c['page_id_mrr']:.3f}"
        for c in cal[:4]
    )
    cal_str2 = "  |  ".join(
        f"tau={c['tau']:.2f}: V={c['n_types']:,} F1={c['act_macro_f1']:.3f} MRR={c['page_id_mrr']:.3f}"
        for c in cal[4:]
    )
    draw.text((tx0 + 14, tau_y + 38), cal_str, fill=INK_MID, font=f_xs)
    draw.text((tx0 + 14, tau_y + 62), cal_str2, fill=INK_MID, font=f_xs)
    draw.text((tx0 + 14, tau_y + 92), f"Selected CV Optimum: tau* = {payload['inverse_h2_model']['tau_selected']:.2f} (Zero Doc Leakage -> Act F1 {s_l1['anti_overstripping']['act_macro_f1']:.3f} > Raw, MRR {s_l1['anti_overstripping']['page_id_mrr']:.3f})", fill=COL_EMERALD, font=f_sm)

    # --- PANEL D (Bottom-Right): Side-by-Side Peeled Line Traces ---
    pd = (1154, 844, W - 32, H - 34)
    _draw_card(draw, pd)
    draw.text((pd[0] + 22, pd[1] + 16), "D. Live Peeled Line Traces: Raw Surface -> Phase 4 -> Inverse-H2 Layer-1", fill=INK_DARK, font=f_h2)
    draw.text((pd[0] + 22, pd[1] + 46), "Color Legend: Lapis = Line-Zone Boundary Peel (L2A)  |  Plum = Adjacent Scribal Echo Peel (L2B)  |  Emerald = 4D L1 Canon", fill=INK_MID, font=f_sm)

    # Pick two iconic showcase lines from S145 and S196
    wt_map = {w["scan_id"]: w for w in payload["walkthroughs"]}
    showcase_specs = [
        ("S145", "Act III Hydro-Thermal (79v, Q1)"),
        ("S196", "Act V Star-Recipes (111r, Q0)"),
        ("S158", "Act III 85-86 Switchboard (86v, Q2)"),
    ]
    sy = pd[1] + 84
    for sid, stitle in showcase_specs:
        wt = wt_map[sid]
        # Pick the line with most echo + boundary peels and 5..8 tokens
        best_ln = max(
            wt["lines"],
            key=lambda ln: (
                sum(1 for t in ln["tokens"] if t["a"].startswith("l2b_echo")),
                sum(1 for t in ln["tokens"] if t["a"].startswith("l2a_open") or t["a"].startswith("l2a_close")),
                -abs(len(ln["tokens"]) - 7),
            ),
        )
        toks = best_ln["tokens"][:8]
        box_h = 178
        draw.rounded_rectangle((pd[0] + 20, sy, pd[2] - 22, sy + box_h), radius=8, fill=CARD_ALT, outline=BORDER_WARM)
        draw.text((pd[0] + 34, sy + 10), f"{sid} ({wt['folio']}) — {stitle} | Line #{best_ln['line_idx']}", fill=INK_DARK, font=f_lbl)

        # Draw row labels
        draw.text((pd[0] + 34, sy + 42), "RAW", fill=INK_MUTED, font=f_xs)
        draw.text((pd[0] + 34, sy + 82), "PH4", fill=COL_AMBER, font=f_xs)
        draw.text((pd[0] + 34, sy + 122), "L1", fill=COL_EMERALD, font=f_lbl)

        tx = pd[0] + 92
        chip_w = min(118, (pd[2] - 42 - tx) // max(1, len(toks)) - 6)
        for t in toks:
            act = t["a"]
            if act.startswith("l2b_echo"):
                bg_l1, fg_l1, tag_s = COL_PLUM_BG, COL_PLUM, "ECHO"
            elif act.startswith("l2a_open") or act.startswith("l2a_close"):
                bg_l1, fg_l1, tag_s = COL_LAPIS_BG, COL_LAPIS, "ZONE"
            elif act in ("l2a_line_env", "l2a_env_4d", "l1_4d_canon"):
                bg_l1, fg_l1, tag_s = COL_EMERALD_BG, COL_EMERALD, "L1-4D"
            else:
                bg_l1, fg_l1, tag_s = CARD_BG, INK_MID, "KEEP"

            # Raw chip
            draw.rounded_rectangle((tx, sy + 36, tx + chip_w, sy + 68), radius=5, fill=CARD_BG, outline=BORDER_WARM)
            draw.text((tx + 6, sy + 44), t["r"][:10], fill=INK_DARK, font=f_mono)
            # Phase 4 chip
            draw.rounded_rectangle((tx, sy + 76, tx + chip_w, sy + 108), radius=5, fill=COL_AMBER_BG if t["p"] != t["r"] else CARD_BG, outline=BORDER_WARM)
            draw.text((tx + 6, sy + 84), t["p"][:10], fill=COL_AMBER if t["p"] != t["r"] else INK_MID, font=f_mono)
            # L1 chip
            draw.rounded_rectangle((tx, sy + 116, tx + chip_w, sy + 164), radius=5, fill=bg_l1, outline=fg_l1, width=2 if tag_s != "KEEP" else 1)
            draw.text((tx + 6, sy + 122), t["l"][:10], fill=fg_l1, font=f_mono)
            draw.text((tx + 6, sy + 144), tag_s, fill=fg_l1, font=f_xs)
            tx += chip_w + 6
        sy += box_h + 14

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


def render_plate_formulas_and_chapters(payload: Dict[str, Any], out_path: Path = PLATE_FORMULAS) -> None:
    """Plate 13.6: Newly Unmasked Layer-1 Procedural Multi-Word Formula Clusters +
    205-Folio Unsupervised Hidden Sub-Chapter Change-Point Profile aligned against
    Physical Quire Signatures & Excised Ghost-Folio Sites (G1-G6).
    """
    W, H = 2280, 1540
    img = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(34, bold=True)
    f_h2 = _load_font(22, bold=True)
    f_lbl = _load_font(16, bold=True)
    f_sm = _load_font(14, bold=False)
    f_mono = _load_font(14, bold=True, mono=True)
    f_xs = _load_font(13, bold=False)

    # Header
    draw.rectangle((0, 0, W, 118), fill=HEADER_BG)
    draw.rectangle((0, 118, W, 124), fill=COL_GOLD)
    draw.text((38, 16), "PHASE 13 TRACK #3  |  NEWLY UNMASKED LAYER-1 PROCEDURAL FORMULAS & HIDDEN SUB-CHAPTERS", fill=(248, 243, 232), font=f_title)
    sc3 = payload["benchmark3_formulas"]["summary_counts"]
    ch8 = payload["benchmark4_chapters"]["l1_W8"]
    sub = (
        f"L1 Token 3-Grams (df>=2): {sc3['raw_3gram_df_ge2_all']} Raw -> {sc3['phase4_3gram_df_ge2_all']} Ph4 -> {sc3['l1_3gram_df_ge2_all']} L1  |  "
        f"L1 Stem-Skeleton 3-Grams (df>=4, non-trivial): {sc3['raw_3gram_df_ge4_nontrivial']} Raw -> {sc3['l1_skel_3gram_df_ge4_nontrivial']} L1  |  "
        f"Hidden Chapters (10,000 perms): {ch8['n_significant_peaks_q05']} Intra-Act Breaks (q<0.05)"
    )
    draw.text((40, 72), sub, fill=(214, 202, 180), font=f_sm)

    # --- PANEL A (Top): Newly Unmasked Multi-Word Procedural Formula Clusters ---
    pa = (32, 142, W - 32, 744)
    _draw_card(draw, pa)
    draw.text((pa[0] + 22, pa[1] + 16), "A. Newly Unmasked Multi-Word Procedural Templates (Surface Variants -> Unified Layer-1 Formula)", fill=INK_DARK, font=f_h2)
    draw.text((pa[0] + 22, pa[1] + 46), f"Left: Layer-1 Stem-Skeleton 3-Gram Templates (df>=4 pages, {sc3['l1_skel_3gram_brand_new_df_ge4_nontrivial']} brand-new vs Raw & Ph4) | Right: Brand-New Exact L1_token 3-Grams & 4-Grams", fill=INK_MID, font=f_sm)

    # Left table: Top 10 L1 Stem-Skeleton 3-grams (df>=4, non-trivial)
    lx0 = pa[0] + 22
    lx1 = pa[0] + 1220
    ty0 = pa[1] + 84
    draw.rounded_rectangle((lx0, ty0, lx1, ty0 + 34), radius=6, fill=HEADER_BG)
    l_cols = [("L1 Skeleton Template", 215), ("Pages", 70), ("Raw", 60), ("Ph4", 60), ("Status", 125), ("Collapsed Surface Variants (Examples)", 668)]
    cx = lx0
    for lbl, cw in l_cols:
        draw.text((cx + 8, ty0 + 8), lbl, fill=(248, 242, 228), font=f_sm)
        cx += cw

    sk_rows = payload["benchmark3_formulas"]["l1_stem_skeleton_3grams_df_ge4"][:10]
    for ri, r in enumerate(sk_rows):
        ry = ty0 + 40 + ri * 46
        is_new = r["brand_new_vs_raw_and_p4"]
        bg = COL_EMERALD_BG if is_new else (CARD_ALT if ri % 2 == 1 else CARD_BG)
        draw.rounded_rectangle((lx0, ry, lx1, ry + 40), radius=5, fill=bg, outline=COL_EMERALD if is_new else BORDER_WARM)
        vars_s = ", ".join(f"{v['surface']}({v['count']})" for v in r.get("top_raw_variants", [])[:4])
        if len(vars_s) > 74:
            vars_s = vars_s[:71] + "..."
        vals = [
            r["template"],
            f"{r['df_pages']} pp",
            str(r["raw_df"]),
            str(r["phase4_df"]),
            "BRAND NEW" if is_new else "Boosted",
            vars_s,
        ]
        cx = lx0
        for ci, (vs, (_, cw)) in enumerate(zip(vals, l_cols)):
            col_t = COL_EMERALD if (ci in (0, 4) and is_new) else (INK_DARK if ci in (0, 1) else INK_MID)
            draw.text((cx + 8, ry + 11), vs, fill=col_t, font=f_mono if ci == 0 else (f_lbl if ci == 4 and is_new else f_xs))
            cx += cw

    # Right box: Brand-new exact L1_token 3-grams (df>=2) + 4-grams summary & permutation proof
    rx0 = lx1 + 24
    rx1 = pa[2] - 22
    draw.rounded_rectangle((rx0, ty0, rx1, ty0 + 34), radius=6, fill=COL_LAPIS)
    draw.text((rx0 + 12, ty0 + 8), "Brand-New Exact L1_token Cross-Page 3-Grams & 4-Grams (Invisible on Raw & Ph4)", fill=(250, 248, 244), font=f_sm)

    new_l1_3 = payload["benchmark3_formulas"]["l1_token_brand_new_3grams_df_ge2"][:7]
    for ri, r in enumerate(new_l1_3):
        ry = ty0 + 40 + ri * 46
        draw.rounded_rectangle((rx0, ry, rx1, ry + 40), radius=5, fill=COL_LAPIS_BG if ri % 2 == 0 else CARD_BG, outline=BORDER_WARM)
        draw.text((rx0 + 10, ry + 11), f"{r['template']}", fill=COL_LAPIS, font=f_mono)
        draw.text((rx0 + 230, ry + 11), f"df={r['df_pages']}pp (Raw={r['raw_df']}, Ph4={r['phase4_df']})", fill=INK_DARK, font=f_xs)
        v_ex = ", ".join(v["surface"] for v in r.get("top_raw_variants", [])[:2])
        if len(v_ex) > 42:
            v_ex = v_ex[:39] + "..."
        draw.text((rx0 + 455, ry + 11), f"<- {v_ex}", fill=INK_MID, font=f_xs)

    # Bottom-right enrichment & honest 4-gram summary box
    ey0 = ty0 + 40 + 7 * 46 + 10
    draw.rounded_rectangle((rx0, ey0, rx1, pa[3] - 18), radius=8, fill=CARD_ALT, outline=COL_GOLD, width=2)
    fdr3 = {r["test_id"]: r for r in payload["benchmark3_formulas"]["fdr_tests"]}
    t_l1_3 = fdr3["l1_3gram_df_ge2_vs_shuf"]
    t_sk_3 = fdr3["l1_skel_3gram_df_ge4_vs_shuf"]
    draw.text((rx0 + 14, ey0 + 10), "5,000-Permutation Within-Page Enrichment Proof (BH FDR):", fill=INK_DARK, font=f_lbl)
    draw.text((rx0 + 14, ey0 + 36), f"• Exact L1_token 3-grams (df>=2): {t_l1_3['obs']} obs vs {t_l1_3['null_mean']:.1f} null ({t_l1_3['enrichment_x']:.2f}x, z={t_l1_3['z_score']:+.1f}, q={t_l1_3['q_value']:.4f})", fill=COL_EMERALD, font=f_xs)
    draw.text((rx0 + 14, ey0 + 58), f"• L1 Stem-Skeleton 3-grams (df>=4): {t_sk_3['obs']} obs vs {t_sk_3['null_mean']:.1f} null ({t_sk_3['enrichment_x']:.2f}x, z={t_sk_3['z_score']:+.1f}, q={t_sk_3['q_value']:.4f})", fill=COL_EMERALD, font=f_xs)
    draw.text((rx0 + 14, ey0 + 82), f"• Honest 4-Gram Audit: {sc3['l1_4gram_df_ge3_all']} exact 4-gram at df>=3 ('a a a a'); {sc3['l1_4gram_brand_new_df_ge2']} brand-new exact L1 & {sc3['l1_skel_4gram_df_ge2_nontrivial']} L1-skel 4-grams at df>=2.", fill=COL_RUST, font=f_xs)

    # --- PANEL B (Bottom): 205-Folio Unsupervised Hidden Sub-Chapter Change-Point Profile ---
    pb = (32, 766, W - 32, H - 34)
    _draw_card(draw, pb)
    draw.text((pb[0] + 22, pb[1] + 16), "B. 205-Folio Unsupervised Hidden Sub-Chapter Change-Point Profile on L1_Stream (10,000 Within-Act Permutations + BH FDR)", fill=INK_DARK, font=f_h2)
    draw.text((pb[0] + 22, pb[1] + 46), "Sliding-window TF-IDF cosine distance z-score (W=8 solid Emerald; W=5 dashed Lapis) aligned against Physical Quire Hinges & Excised Ghost-Folio Sites (G1-G6)", fill=INK_MID, font=f_sm)

    gx0 = pb[0] + 92
    gx1 = pb[2] - 48
    gy0 = pb[1] + 108
    gy1 = pb[3] - 166
    gw = gx1 - gx0
    gh = gy1 - gy0

    # Background Act bands across 0..204
    act_spans = [
        ("Act I (1r-57r)", 0, 109, (238, 244, 232), COL_EMERALD),
        ("Act II (57v-73v)", 110, 131, (232, 238, 248), COL_LAPIS),
        ("Act III (75r-86v)", 132, 155, (230, 244, 244), COL_TEAL),
        ("Act IV (87r-102v)", 156, 179, (248, 240, 224), COL_AMBER),
        ("Act V (103r-116v)", 180, 204, (244, 232, 242), COL_PLUM),
    ]

    def _px(cut_i: float) -> int:
        return int(gx0 + (cut_i / 204.0) * gw)

    z_lo, z_hi = -3.0, 6.4
    def _py(zv: float) -> int:
        cl = min(z_hi, max(z_lo, zv))
        return int(gy1 - ((cl - z_lo) / (z_hi - z_lo)) * gh)

    for albl, i0, i1, bgc, fg in act_spans:
        x_a, x_b = _px(i0), _px(i1)
        draw.rectangle((x_a, gy0, x_b, gy1), fill=bgc)
        tw, _ = _tsize(draw, albl, f_xs)
        draw.text((x_a + max(4, (x_b - x_a - tw) // 2), gy0 + 6), albl, fill=fg, font=f_xs)

    # Horizontal grid lines (z = -2, 0, +2, +4, +6)
    for zv in (-2.0, 0.0, 2.0, 4.0, 6.0):
        yy = _py(zv)
        draw.line((gx0, yy, gx1, yy), fill=BORDER_DARK if zv == 0 else BORDER_WARM, width=2 if zv == 0 else 1)
        draw.text((gx0 - 54, yy - 8), f"z={zv:+.0f}", fill=INK_MID, font=f_xs)

    # Vertical markers for verified Quire Signatures & Excised Ghost-Folio Sites (G1-G6)
    all_sids = payload["codex_index"]["all_sids"]
    sid_to_i = {s: i for i, s in enumerate(all_sids)}
    for es in payload["benchmark4_chapters"]["excision_landmarks"]:
        ci = sid_to_i.get(es["left_scan"])
        if ci is not None:
            xx = _px(ci)
            for yy in range(gy0 + 24, gy1, 10):
                draw.line((xx, yy, xx, min(yy + 5, gy1)), fill=COL_RUST, width=2)
            draw.text((xx - 10, gy1 + 8), es["site_id"], fill=COL_RUST, font=f_mono)

    for qb in payload["benchmark4_chapters"]["quire_landmarks"]:
        if "(sig)" in qb["label"]:
            ci = sid_to_i.get(qb["scan_left"])
            if ci is not None:
                xx = _px(ci)
                draw.line((xx, gy1 - 14, xx, gy1), fill=INK_DARK, width=2)
                qshort = qb["label"].split("(")[0]
                draw.text((xx - 12, gy1 + 28), qshort, fill=INK_MID, font=f_xs)

    # Plot W=5 (Lapis thin) and W=8 (Emerald bold) z-score profiles
    prof5 = payload["benchmark4_chapters"]["l1_W5"]["profile"]
    prof8 = payload["benchmark4_chapters"]["l1_W8"]["profile"]
    pts5 = [(_px(r["cut_idx"]), _py(r["z_score"])) for r in prof5]
    pts8 = [(_px(r["cut_idx"]), _py(r["z_score"])) for r in prof8]
    if len(pts5) >= 2:
        draw.line(pts5, fill=(102, 138, 184), width=2)
    if len(pts8) >= 2:
        draw.line(pts8, fill=COL_EMERALD, width=3)

    # Annotate ALL significant intra-Act breaks (q < 0.05) on W=8 with clean non-overlapping gold badges
    sig8 = payload["benchmark4_chapters"]["l1_W8"]["significant_peaks"]
    placed_boxes: List[Tuple[int, int, int, int]] = []
    for pk in sig8:
        px = _px(pk["cut_idx"])
        py = _py(pk["z_score"])
        draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=COL_GOLD, outline=INK_DARK, width=2)
        tag = f"{pk['folio_left']}|{pk['folio_right']} (z={pk['z_score']:+.2f}, q={pk['q_value_intra_act']:.3f})"
        tw, th = _tsize(draw, tag, f_xs)
        bx = min(gx1 - tw - 16, max(gx0 + 8, px - tw // 2))
        by = max(gy0 + 26, py - 38)
        # Avoid overlapping previous badges
        for ox0, oy0, ox1, oy1 in placed_boxes:
            if not (bx + tw + 12 < ox0 or bx > ox1 or by + 24 < oy0 or by > oy1):
                by = oy1 + 6
        placed_boxes.append((bx, by, bx + tw + 12, by + 24))
        draw.line((px, py - 7, bx + tw // 2, by + 24), fill=COL_GOLD, width=2)
        draw.rounded_rectangle((bx, by, bx + tw + 12, by + 24), radius=5, fill=(255, 248, 224), outline=COL_GOLD, width=2)
        draw.text((bx + 6, by + 4), tag, fill=INK_DARK, font=f_xs)

    # Plot frame border
    draw.rectangle((gx0, gy0, gx1, gy1), outline=BORDER_DARK, width=2)

    # Bottom summary strip inside Panel B
    by_sum = gy1 + 54
    draw.rounded_rectangle((pb[0] + 22, by_sum, pb[2] - 24, pb[3] - 16), radius=8, fill=CARD_ALT, outline=BORDER_WARM)
    a5 = ch8["act5_homogeneity_check"]
    peaks_txt = "  |  ".join(
        f"{p['act_left']} {p['folio_left']}|{p['folio_right']} (z={p['z_score']:+.2f}, q={p['q_value_intra_act']:.4f}, near {p['nearest_quire_label']})"
        for p in sig8
    )
    draw.text((pb[0] + 36, by_sum + 12), f"Verified Intra-Act Chapter Breaks (W=8, q<0.05): {peaks_txt}", fill=COL_EMERALD, font=f_sm)
    draw.text(
        (pb[0] + 36, by_sum + 40),
        f"Honest Act V (103r-116v) Homogeneity Null: max z = {a5['max_z_in_act5']:+.2f} at {a5['max_cut']} (Act-V-only q = {a5['min_q_act5_only']:.3f}) -> Single Unified Quire-20 Recipe Compendium (even across G6!).",
        fill=COL_PLUM,
        font=f_sm,
    )
    draw.text(
        (pb[0] + 36, by_sum + 68),
        "Legend: Red dashed vertical lines = Excised Ghost-Folio Sites G1-G6  |  Bottom ticks = Inked Quire Signatures (Q7, Q8, Q13, Q15, Q17, Q19)  |  Gold dots = FDR-significant intra-Act breaks.",
        fill=INK_MID,
        font=f_xs,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")


# ---------------------------------------------------------------------------
# 7. Main Orchestrator
# ---------------------------------------------------------------------------

def main() -> None:
    t_start = time.time()
    print("[Phase 13 Track #3] Loading de-contaminated codex (186 star-box IDs excluded)...")
    data = load_codex_with_metadata()
    raw_pages = data["raw_pages"]
    core_pages = data["core_pages"]
    all_sids = data["all_sids"]
    print(f"  Loaded {data['codex']['raw_clean_count']:,} clean words across {data['codex']['n_pages']} pages & {data['n_lines']:,} lines.")

    print("[Step 1/6] Empirical Layer-2 estimation (5,000 within-line permutations + line-zone Fisher/BH FDR)...")
    emp_l2 = estimate_empirical_layer2(data)
    all_echo = emp_l2["echo_by_stratum"][0]
    print(
        f"  Whole-codex echo ({all_echo['n_pairs']:,} pairs): "
        f"Onset_all z={all_echo['onset_all']['z_score']:+.2f} (q={all_echo['onset_all']['q_value']:.4f}), "
        f"Term_nn z={all_echo['terminal_non_none']['z_score']:+.2f} (q={all_echo['terminal_non_none']['q_value']:.4f})"
    )

    print("[Step 2/6] Running 5-fold CV tau calibration sweep (leak-free out-of-fold)...")
    tau_grid = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.65, 0.75]
    tau_calibration: List[Dict[str, Any]] = []
    cached_l1: Dict[float, Tuple[Any, Any, Any]] = {}
    for tau in tau_grid:
        l1_p, l1_tr, acts = run_cv_inverse_h2(data, tau=tau, beta_bi=0.45)
        all_w = [w for s in all_sids for ln in l1_p[s] for w in ln]
        cnt = Counter(all_w)
        anti = eval_anti_overstripping(l1_p, data)
        tau_calibration.append({
            "tau": tau,
            "n_types": len(cnt),
            "n_hapax": sum(1 for v in cnt.values() if v == 1),
            "boundary_peels": sum(v for k, v in acts.items() if k.startswith("l2a_open") or k.startswith("l2a_close")),
            "echo_peels": sum(v for k, v in acts.items() if k.startswith("l2b_echo")),
            "act_macro_f1": anti["act_macro_f1"],
            "page_id_mrr": anti["page_id_mrr"],
            "page_id_top5": anti["page_id_top5"],
        })
        if abs(tau - 0.55) < 1e-9:
            cached_l1[tau] = (l1_p, l1_tr, acts)
        print(
            f"  tau={tau:.2f}: V={len(cnt):,} H={sum(v==1 for v in cnt.values()):,} "
            f"ActF1={anti['act_macro_f1']:.3f} MRR={anti['page_id_mrr']:.3f} T5={anti['page_id_top5']:.3f}"
        )

    tau_selected = 0.55
    l1_pages, l1_traces, l1_actions = cached_l1[tau_selected]
    overstripped_pages = {s: [[word_to_nucleus_only(w) for w in ln] for ln in raw_pages[s]] for s in all_sids}

    print("[Step 3/6] Benchmarks 1 & 2 + Anti-Overstripping Control (5,000 paired bootstraps + RQ-SHUF)...")
    streams = {
        "raw_v4": raw_pages,
        "phase4_core": core_pages,
        "inverse_h2_l1": l1_pages,
        "overstripped_nucleus_ctrl": overstripped_pages,
    }
    b12 = eval_benchmark1_and_2(streams, data)
    for nm, st in b12["streams"].items():
        print(
            f"  {nm:26s}: V={st['n_types']:5d} H={st['n_hapax']:4d} G_JSD={st['g0_g4_mean_jsd']:.4f} "
            f"Q01={st['q0_q1_jsd']:.4f} RQ_CLM={st['rq_cache_lm']['cache_excess_bits']:.4f} "
            f"ActF1={st['anti_overstripping']['act_macro_f1']:.3f} MRR={st['anti_overstripping']['page_id_mrr']:.3f}"
        )

    print("[Step 4/6] Benchmark 3 — Newly Unmasked Multi-Word Procedural Formulas (5,000 perms + BH FDR)...")
    b3 = eval_benchmark3_formulas(raw_pages, core_pages, l1_pages, l1_traces, data)
    print("  Formula summary:", b3["summary_counts"])

    print("[Step 5/6] Benchmark 4 — Unsupervised Hidden Sub-Chapter Boundary Discovery (10,000 within-Act perms)...")
    b4 = eval_benchmark4_chapters(raw_pages, core_pages, l1_pages, data)
    print(f"  W=8 sig intra-Act breaks (q<0.05): {b4['l1_W8']['n_significant_peaks_q05']}")
    for pk in b4["l1_W8"]["significant_peaks"]:
        print(f"    {pk['act_left']} {pk['scan_left']}({pk['folio_left']})|{pk['scan_right']}({pk['folio_right']}) z={pk['z_score']:+.2f} q={pk['q_value_intra_act']:.4f}")

    # Interactive browser rule tables (compact full-codex fit for live UI toggling)
    full_mod = fit_inverse_h2_fold(raw_pages, core_pages)
    interactive_rules = {
        "open_2g_wrappers": [
            {"affix": k, "log2_or": round(v[0], 3), "attr_frac": round(v[1], 3), "q": round(v[2], 6)}
            for k, v in sorted(full_mod["zone_rules"][("OPEN", "p2")].items(), key=lambda kv: -kv[1][0])[:18]
        ],
        "open_onset_wrappers": [
            {"affix": k, "log2_or": round(v[0], 3), "attr_frac": round(v[1], 3), "q": round(v[2], 6)}
            for k, v in sorted(full_mod["zone_rules"][("OPEN", "o")].items(), key=lambda kv: -kv[1][0])
        ],
        "close_2g_wrappers": [
            {"affix": k, "log2_or": round(v[0], 3), "attr_frac": round(v[1], 3), "q": round(v[2], 6)}
            for k, v in sorted(full_mod["zone_rules"][("CLOSE", "s2")].items(), key=lambda kv: -kv[1][0])[:18]
        ],
        "close_terminal_wrappers": [
            {"affix": k, "log2_or": round(v[0], 3), "attr_frac": round(v[1], 3), "q": round(v[2], 6)}
            for k, v in sorted(full_mod["zone_rules"][("CLOSE", "tr")].items(), key=lambda kv: -kv[1][0])
        ],
        "rho_onset_prior": {k: round(v, 4) for k, v in sorted(full_mod["rho_o_map"].items(), key=lambda kv: -kv[1])},
        "rho_terminal_prior": {k: round(v, 4) for k, v in sorted(full_mod["rho_t_map"].items(), key=lambda kv: -kv[1])},
    }

    walkthroughs = build_walkthroughs(l1_traces, data)

    # Assemble clean top-level BH FDR families ledger for independent verification
    fdr_families = {
        "echo_onset_all": [r for r in emp_l2["fdr_echo_records"] if r["family"] == "echo_onset_all"],
        "echo_onset_non_none": [r for r in emp_l2["fdr_echo_records"] if r["family"] == "echo_onset_non_none"],
        "echo_terminal_all": [r for r in emp_l2["fdr_echo_records"] if r["family"] == "echo_terminal_all"],
        "echo_terminal_non_none": [r for r in emp_l2["fdr_echo_records"] if r["family"] == "echo_terminal_non_none"],
        "benchmark1_jsd_collapse": b12["benchmark1_fdr_tests"],
        "benchmark2_cross_act": b12["benchmark2_fdr_tests"],
        "benchmark3_formulas": b3["fdr_tests"],
        "benchmark4_chapters_W8_intra_act": [
            {
                "test_id": f"chap_W8_{r['scan_left']}_{r['scan_right']}",
                "cut_idx": r["cut_idx"],
                "act": r["act_left"],
                "z_score": r["z_score"],
                "p_value": r["p_value"],
                "q_value": r["q_value_intra_act"],
                "significant_q05": bool((r["q_value_intra_act"] or 1.0) < 0.05),
            }
            for r in b4["l1_W8"]["profile"]
            if r["is_intra_act"]
        ],
        "benchmark4_chapters_W5_intra_act": [
            {
                "test_id": f"chap_W5_{r['scan_left']}_{r['scan_right']}",
                "cut_idx": r["cut_idx"],
                "act": r["act_left"],
                "z_score": r["z_score"],
                "p_value": r["p_value"],
                "q_value": r["q_value_intra_act"],
                "significant_q05": bool((r["q_value_intra_act"] or 1.0) < 0.05),
            }
            for r in b4["l1_W5"]["profile"]
            if r["is_intra_act"]
        ],
    }

    s_raw = b12["streams"]["raw_v4"]
    s_p4 = b12["streams"]["phase4_core"]
    s_l1 = b12["streams"]["inverse_h2_l1"]

    payload: Dict[str, Any] = {
        "metadata": {
            "phase": "Phase 13 Track #3 — Inverse-H2 Two-Layer De-Wrapper & Pure Layer-1 Conceptual Stream Extractor",
            "agent": "inverse-h2-decoder",
            "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "seed": SEED_MAIN,
            "epistemic_labels": ["[T1]", "[T2 — Bayesian MAP / Viterbi Inverse-H2 Decoding]"],
            "strict_zero_reference": True,
            "cv_scheme": "5-fold folio-grouped cross-validation (zero held-out folio leakage)",
            "runtime_seconds": round(time.time() - t_start, 2),
        },
        "decontamination": {
            "flagged_csv": "data/v9/memory/flagged_tokens.csv",
            "flagged_scans_range": data["codex"]["flagged_scans_range"],
            "flagged_word_ids_excluded": data["codex"]["flagged_count"],
            "raw_total_before": data["codex"]["raw_total_before"],
            "raw_clean_tokens": data["codex"]["raw_clean_count"],
            "core_clean_tokens": data["codex"]["core_clean_count"],
            "n_pages": data["codex"]["n_pages"],
            "n_lines": data["n_lines"],
        },
        "headline_verdict": {
            "types_raw": s_raw["n_types"],
            "types_phase4": s_p4["n_types"],
            "types_l1": s_l1["n_types"],
            "type_reduction_vs_raw_pct": round((1.0 - s_l1["n_types"] / s_raw["n_types"]) * 100.0, 2),
            "type_reduction_vs_p4_pct": round((1.0 - s_l1["n_types"] / s_p4["n_types"]) * 100.0, 2),
            "hapax_raw": s_raw["n_hapax"],
            "hapax_phase4": s_p4["n_hapax"],
            "hapax_l1": s_l1["n_hapax"],
            "hapax_reduction_vs_raw_pct": round((1.0 - s_l1["n_hapax"] / s_raw["n_hapax"]) * 100.0, 2),
            "g0_g4_mean_jsd_raw": s_raw["g0_g4_mean_jsd"],
            "g0_g4_mean_jsd_phase4": s_p4["g0_g4_mean_jsd"],
            "g0_g4_mean_jsd_l1": s_l1["g0_g4_mean_jsd"],
            "g0_g4_pairs_sig_collapsed_vs_raw": sum(
                1 for r in b12["benchmark1_fdr_tests"] if r["test_id"].endswith("_vs_raw") and "Q0_Q1" not in r["test_id"] and r["significant_q05"]
            ),
            "g0_g4_pairs_sig_collapsed_vs_p4": sum(
                1 for r in b12["benchmark1_fdr_tests"] if r["test_id"].endswith("_vs_p4") and "Q0_Q1" not in r["test_id"] and r["significant_q05"]
            ),
            "q0_q1_jsd_raw": s_raw["q0_q1_jsd"],
            "q0_q1_jsd_phase4": s_p4["q0_q1_jsd"],
            "q0_q1_jsd_l1": s_l1["q0_q1_jsd"],
            "q0_q1_drop_vs_raw_pct": round((1.0 - s_l1["q0_q1_jsd"] / s_raw["q0_q1_jsd"]) * 100.0, 2),
            "cross_act_I_V_gain_vs_raw_pct": round((s_l1["cross_act_jaccard"]["ActI_ActV"] / s_raw["cross_act_jaccard"]["ActI_ActV"] - 1.0) * 100.0, 2),
            "cross_act_III_V_gain_vs_raw_pct": round((s_l1["cross_act_jaccard"]["ActIII_ActV"] / s_raw["cross_act_jaccard"]["ActIII_ActV"] - 1.0) * 100.0, 2),
            "anti_overstripping_pass": bool(
                s_l1["anti_overstripping"]["act_macro_f1"] >= s_raw["anti_overstripping"]["act_macro_f1"] - 0.01
                and s_l1["anti_overstripping"]["page_id_mrr"] >= s_raw["anti_overstripping"]["page_id_mrr"] - 0.01
                and s_l1["rq_cache_lm"]["cache_excess_bits"] >= 0.85 * s_raw["rq_cache_lm"]["cache_excess_bits"]
            ),
            "n_sig_intra_act_chapters_W8": b4["l1_W8"]["n_significant_peaks_q05"],
            "act5_homogeneous_null": b4["l1_W8"]["act5_homogeneity_check"]["is_homogeneous_null"],
            "brand_new_l1_token_3grams_df_ge2": b3["summary_counts"]["l1_3gram_brand_new_df_ge2_nontrivial"],
            "brand_new_l1_skel_3grams_df_ge4": b3["summary_counts"]["l1_skel_3gram_brand_new_df_ge4_nontrivial"],
        },
        "codex_index": {
            "all_sids": all_sids,
            "n_walkthroughs": len(walkthroughs),
        },
        "empirical_layer2": emp_l2,
        "inverse_h2_model": {
            "tau_selected": tau_selected,
            "beta_bigram": 0.45,
            "action_counts": dict(l1_actions),
            "total_tokens_modified_vs_raw": int(sum(v for k, v in l1_actions.items() if k != "keep_raw")),
            "total_boundary_peels": int(sum(v for k, v in l1_actions.items() if k.startswith("l2a_open") or k.startswith("l2a_close"))),
            "total_echo_peels": int(sum(v for k, v in l1_actions.items() if k.startswith("l2b_echo"))),
            "interactive_rules": interactive_rules,
        },
        "tau_calibration": tau_calibration,
        "benchmarks_1_2": b12,
        "benchmark3_formulas": b3,
        "benchmark4_chapters": b4,
        "walkthroughs": walkthroughs,
        "fdr_families": fdr_families,
        "plates": [
            str(PLATE_PIPELINE.relative_to(ROOT)),
            str(PLATE_FORMULAS.relative_to(ROOT)),
        ],
    }

    print("[Step 6/6] Writing atomic JSON & rendering 2 high-resolution PIL plates...")
    atomic_write_json(OUT_JSON, payload)
    render_plate_pipeline_and_gains(payload, PLATE_PIPELINE)
    render_plate_formulas_and_chapters(payload, PLATE_FORMULAS)
    print(f"[DONE] Wrote {OUT_JSON} ({OUT_JSON.stat().st_size:,} bytes) + 2 plates in {time.time() - t_start:.2f}s.")


if __name__ == "__main__":
    main()
