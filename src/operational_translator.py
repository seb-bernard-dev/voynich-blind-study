#!/usr/bin/env python3
"""Phase 3 Operational Clause Parser, 25 Decoding Cards & Practitioner's Guide.

Strictly tabula rasa: derives every clause chunk, entity state chain,
multiplicity count, cross-reference table, and [T1]/[T2]/[T3] badge purely from
empirical Phase 1/2/3 artifacts inside this repository. Zero external knowledge.
"""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
V3_DIR = DATA_DIR / "v3"
PLATES_DIR = V3_DIR / "plates"

MANIFEST_PATH = DATA_DIR / "manifest.json"
CODICOLOGY_PATH = DATA_DIR / "codicology" / "results.json"
CHRONOMETRY_PATH = DATA_DIR / "chronometry" / "results.json"
PHASE2_SEMANTICS_PATH = DATA_DIR / "lang" / "semantics.json"
GLYPH_CATALOG_PATH = V3_DIR / "glyph_catalog.json"
CORPUS_V3_PATH = V3_DIR / "corpus_v3.json"
LABELS_V3_PATH = V3_DIR / "labels_v3.json"
SEMANTICS_V3_PATH = V3_DIR / "grounded_semantics_v3.json"
CROSS_INDEX_PATH = V3_DIR / "cross_index_graph.json"

OUTPUT_JSON_PATH = V3_DIR / "operational_readings.json"
OUTPUT_GUIDE_PATH = REPO_ROOT / "USABLE_DECIPHERMENT_GUIDE.md"

PLATE_NAMES = (
    "translator_cheat_sheet.png",
    "translator_jar_recipe_card.png",
    "translator_conduit_state_machine.png",
    "translator_starred_prescription_card.png",
)

# Six canonical operational phrase-chunk labels
CHUNK_HEADER = "[HEADER/TOPIC]"
CHUNK_ACTION = "[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX]"
CHUNK_RELATIONAL = "[RELATIONAL/CONTAINER + ENTITY]"
CHUNK_CONNECTOR = "[CONNECTOR PARTICLE]"
CHUNK_CLOSER = "[CADENCE CLOSER]"
CHUNK_CITATION = "[CITATION_LABEL]"

VALID_CHUNK_TYPES = (
    CHUNK_HEADER,
    CHUNK_ACTION,
    CHUNK_RELATIONAL,
    CHUNK_CLOSER,
    CHUNK_CONNECTOR,
    CHUNK_CITATION,
)

# Pinned high-signal card folios requested for each genre
PINNED_BOTANICAL = ["S015", "S045", "S080"]
PINNED_CATALOG = ["S163", "S164", "S182"]
PINNED_WHEEL = ["S115", "S128", "S129", "S132"]
PINNED_CONDUIT = ["S143", "S145", "S158"]
PINNED_STARRED = ["S199", "S205", "S206"]
INTERNAL_HYBRID_SID = "S207"

GENRE_LABELS = {
    "botanical_single": "Botanical Monograph",
    "miniature_grid_catalog": "Jar-and-Root Catalog Spread",
    "radial_wheel": "Radial Wheel",
    "conduit_figures": "Conduit / Hydro-Thermal Process",
    "dense_text_starred": "Star-Indexed Compound Prescription",
}


# ---------------------------------------------------------------------------
# Atomic I/O & typography helpers
# ---------------------------------------------------------------------------

def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with open(tmp_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp_path, path)


def load_json(path: Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_font(style: str = "sans", size: int = 16, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates: list[tuple[str, int]] = []
    if style == "mono":
        if bold:
            candidates = [
                ("/System/Library/Fonts/Supplemental/Courier New Bold.ttf", 0),
                ("/System/Library/Fonts/Menlo.ttc", 1),
            ]
        else:
            candidates = [
                ("/System/Library/Fonts/Menlo.ttc", 0),
                ("/System/Library/Fonts/Supplemental/Courier New.ttf", 0),
            ]
    elif style == "serif":
        if bold:
            candidates = [
                ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", 0),
                ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
            ]
        else:
            candidates = [
                ("/System/Library/Fonts/Supplemental/Georgia.ttf", 0),
                ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
            ]
    else:
        if bold:
            candidates = [
                ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
                ("/System/Library/Fonts/Helvetica.ttc", 1),
            ]
        else:
            candidates = [
                ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
                ("/System/Library/Fonts/Helvetica.ttc", 0),
            ]
    for path, idx in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=idx)
            except OSError:
                try:
                    return ImageFont.truetype(path, size=size)
                except OSError:
                    continue
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Strict Tier badge & clean zero-truncation gloss helpers
# ---------------------------------------------------------------------------

def normalize_tier(raw_tier: Any) -> str:
    """Map dictionary tier metadata strictly to 'T1', 'T2', or 'T3' (never promote)."""
    if raw_tier is None:
        return "T3"
    s = str(raw_tier).strip().lower()
    if s in ("tier 1", "t1", "1", "tier1", "[t1]"):
        return "T1"
    if s in ("tier 2", "t2", "2", "tier2", "[t2]"):
        return "T2"
    return "T3"


def tier_rank(tier: str) -> int:
    t = normalize_tier(tier)
    return 1 if t == "T1" else (2 if t == "T2" else 3)


def format_tier_badge(raw_tier: Any) -> str:
    return f"[{normalize_tier(raw_tier)}]"


def clean_gloss(text: str, max_len: int = 110) -> str:
    """Clean functional gloss without mid-word slicing or broken punctuation."""
    if not text:
        return "unassigned stem"
    s = re.sub(r"\s+", " ", str(text)).strip()
    s = s.replace("|", "/").replace("`", "")
    s = re.sub(r"\s*\.{3,}$", "", s).strip()
    if len(s) <= max_len:
        return s
    for delim in ("; ", " · ", ", ", " / ", " "):
        cut = s.rfind(delim, 0, max_len)
        if cut >= max(24, max_len // 2):
            return s[:cut].rstrip(" ,;:-/·+")
    ws = s.rfind(" ", 0, max_len)
    if ws > 0:
        return s[:ws].rstrip(" ,;:-/·+")
    return s.rstrip(" ,;:-/·+")


def fmt_q(val: Any) -> str:
    if val is None or val == "":
        return "—"
    try:
        fv = float(val)
    except (TypeError, ValueError):
        return str(val)
    if math.isnan(fv):
        return "—"
    if fv == 0.0:
        return "0.0000"
    if fv < 0.0001:
        return f"{fv:.2e}"
    return f"{fv:.4f}"


def fmt_num(val: Any, digits: int = 3) -> str:
    if val is None or val == "":
        return "—"
    try:
        fv = float(val)
    except (TypeError, ValueError):
        return str(val)
    if math.isnan(fv):
        return "—"
    return f"{fv:.{digits}f}"


def best_evidence_dict(entry: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(entry, dict):
        return {}
    t1_list = entry.get("tier1_evidence")
    if isinstance(t1_list, list) and t1_list and isinstance(t1_list[0], dict):
        return t1_list[0]
    ev = entry.get("evidence")
    if isinstance(ev, dict):
        return ev
    return entry


# ---------------------------------------------------------------------------
# Dictionary & Morpheme Index Builder (read-only adapter over semantics v3)
# ---------------------------------------------------------------------------

def _iter_dictionary_entries(semantics: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    """Yield (category, key, entry_dict) across grounded_semantics_v3.json."""
    out: list[tuple[str, str, dict[str, Any]]] = []
    dic = semantics.get("dictionary", semantics.get("semantic_dictionary", {}))
    if isinstance(dic, dict):
        for cat, block in dic.items():
            if cat in ("tier_counts", "tier_definitions", "summary", "metadata"):
                continue
            if isinstance(block, dict):
                for key, val in block.items():
                    if isinstance(val, dict):
                        form = str(val.get("symbol", val.get("form", val.get("morpheme", key))))
                        out.append((cat, form, val))
            elif isinstance(block, list):
                for val in block:
                    if isinstance(val, dict):
                        key = str(
                            val.get(
                                "symbol",
                                val.get(
                                    "form",
                                    val.get("label", val.get("morpheme", val.get("stem", ""))),
                                ),
                            )
                        )
                        if key:
                            out.append((cat, key, val))
    return out


def build_lexicon_index(semantics: dict[str, Any]) -> dict[str, Any]:
    """Build fast lookup tables strictly preserving exact Tier 1/2/3 ratings."""
    prefixes: dict[str, dict[str, Any]] = {}
    suffixes: dict[str, dict[str, Any]] = {}
    particles: dict[str, dict[str, Any]] = {}
    quantifiers: dict[str, dict[str, Any]] = {}
    stems: dict[str, dict[str, Any]] = {}
    all_entries: list[dict[str, Any]] = []

    for cat, key, entry in _iter_dictionary_entries(semantics):
        cl = cat.lower()
        item = dict(entry)
        item["form"] = key
        item.setdefault("symbol", key)
        item["category"] = cat
        item["tier_norm"] = normalize_tier(entry.get("tier", entry.get("badge", entry.get("confidence_tier", "T3"))))
        all_entries.append(item)
        if "prefix" in cl:
            prefixes[key] = item
        elif "suffix" in cl:
            suffixes[key] = item
        elif "particle" in cl or "connector" in cl or "function" in cl:
            particles[key] = item
        elif "quant" in cl or "mult" in cl:
            quantifiers[key] = item
        elif "stem" in cl or "root" in cl:
            stems[key] = item
        else:
            stems.setdefault(key, item)

    morph = semantics.get("v3_morphology", semantics)
    word_parses = morph.get("word_parses", {}) if isinstance(morph.get("word_parses"), dict) else {}
    word_pos = morph.get("word_pos", {}) if isinstance(morph.get("word_pos"), dict) else {}

    tier_counts = Counter(e["tier_norm"] for e in all_entries)
    return {
        "prefixes": prefixes,
        "suffixes": suffixes,
        "particles": particles,
        "quantifiers": quantifiers,
        "stems": stems,
        "word_parses": word_parses,
        "word_pos": word_pos,
        "all_entries": all_entries,
        "tier_counts": {
            "T1": int(tier_counts.get("T1", 0)),
            "T2": int(tier_counts.get("T2", 0)),
            "T3": int(tier_counts.get("T3", 0)),
        },
        "sorted_prefixes": sorted(prefixes.keys(), key=lambda x: (-len(x), x)),
        "sorted_suffixes": sorted(suffixes.keys(), key=lambda x: (-len(x), x)),
    }


def _short_gloss(entry: dict[str, Any] | None, fallback: str) -> str:
    if not isinstance(entry, dict):
        return fallback
    raw = (
        entry.get("functional_gloss")
        or entry.get("gloss")
        or entry.get("functional_role")
        or entry.get("role")
        or ""
    )
    if not raw:
        return fallback
    s = str(raw).strip()
    replacements = {
        "Operational Verb / Process Prefix": "action-op",
        "Citation Nominal Prefix": "nom-pfx",
        "Operational Aspect / State Suffix": "aspect/state",
        "Nominal Citation / Case Suffix": "nom-sfx",
        "Clause-Interior Function Particle": "connector",
        "Standalone Label / Tag Token": "label-tag",
        "Operational Clause Stem": "op-stem",
        "Nominal / Citation Stem": "citation-stem",
        "Exploratory ungrounded morpheme (insufficient FDR evidence)": "stem",
        "Length-sensitive paragraph operational skew (not robust length-matched)": "para-skew",
    }
    if s in replacements:
        return replacements[s]
    if s.startswith("Genre-skewed ("):
        m = re.search(r"Genre-skewed \(([^,)]+)", s)
        if m:
            g = m.group(1).strip().replace(" ", "_")
            return f"genre:{g}"
    if "Exploratory" in s or "insufficient" in s:
        return "stem"
    if "Length-sensitive" in s:
        return "para-skew"
    if "positional lock" in s.lower() or s.lower().startswith("structural "):
        sl = s.lower()
        if "line final" in sl or "line-final" in sl:
            return "line-final-lock"
        if "line init" in sl or "line-init" in sl:
            return "line-init-lock"
        if "para init" in sl or "para-init" in sl:
            return "para-init-lock"
        return "pos-lock"
    return clean_gloss(s, max_len=40)


def _entry_role_text(entry: dict[str, Any] | None) -> str:
    if not isinstance(entry, dict):
        return ""
    for field in ("functional_gloss", "direction", "role", "functional_role", "slot", "pos", "gloss"):
        val = entry.get(field)
        if val:
            return str(val)
    return ""


def parse_word(word: str, lex: dict[str, Any]) -> dict[str, Any]:
    """Segment a v3 word into (prefix, stem, suffix) with exact grounded tiers."""
    w = str(word).strip()
    if not w:
        return {
            "word": "",
            "prefix": "",
            "stem": "",
            "suffix": "",
            "morph": "",
            "pos": "UNK",
            "tier": "T3",
            "component_tiers": {},
            "gloss": "empty",
            "is_particle": False,
            "is_action": False,
            "is_relational": False,
            "is_closer": False,
            "is_citation": False,
            "object_class": "",
            "evidence_note": "",
        }

    p_entry = lex["particles"].get(w)
    wp = lex["word_parses"].get(w)

    prefix = ""
    stem = w
    suffix = ""
    if isinstance(wp, dict):
        prefix = str(wp.get("prefix", "") or "")
        stem = str(wp.get("stem", wp.get("root", w)) or w)
        suffix = str(wp.get("suffix", "") or "")
    elif isinstance(wp, (list, tuple)) and len(wp) == 3:
        prefix, stem, suffix = str(wp[0] or ""), str(wp[1] or w), str(wp[2] or "")
    elif not p_entry:
        for px in lex["sorted_prefixes"]:
            if px and len(w) > len(px) and w.startswith(px):
                prefix = px
                stem = w[len(px):]
                break
        for sx in lex["sorted_suffixes"]:
            if sx and len(stem) > len(sx) and stem.endswith(sx):
                suffix = sx
                stem = stem[: -len(sx)]
                break

    px_entry = lex["prefixes"].get(prefix) if prefix else None
    sx_entry = lex["suffixes"].get(suffix) if suffix else None
    st_entry = lex["stems"].get(stem) or lex["stems"].get(w)

    px_role = _entry_role_text(px_entry).lower()
    sx_role = _entry_role_text(sx_entry).lower()
    st_role = _entry_role_text(st_entry).lower()
    part_role = _entry_role_text(p_entry).lower()
    pos_raw = str(lex["word_pos"].get(w, (st_entry or {}).get("pos", "")) or "")
    pos_l = pos_raw.lower()

    # Check empirical profile for container/relational & line-final closer signals
    prof_px = (px_entry or {}).get("profile", {}) if isinstance(px_entry, dict) else {}
    prof_sx = (sx_entry or {}).get("profile", {}) if isinstance(sx_entry, dict) else {}
    prof_st = (st_entry or {}).get("profile", {}) if isinstance(st_entry, dict) else {}

    is_particle = (
        ("function_particle" in pos_l)
        or (bool(p_entry) and ("connector" in part_role or "clause-interior" in part_role or "particle" in part_role))
        or ("connector" in part_role)
    )
    is_action = (
        ("paragraph_operational" in px_role)
        or (
            "op_verb" in pos_l
            and "label_nominal" not in px_role
            and "citation nominal" not in px_role
        )
        or any(kw in px_role for kw in ("operational verb", "process prefix", "action operator", "action_op"))
    )
    is_relational = (
        any(kw in txt for txt in (px_role, part_role, pos_l) for kw in ("relat", "container", "vessel", "jar", "locat", "prepos"))
        or (prof_px.get("top_genre") == "miniature_grid_catalog" and float(prof_px.get("top_genre_rr") or 0) >= 1.2)
    )
    is_closer = (
        ("cadence_closer" in pos_l)
        or any(kw in sx_role for kw in ("closer", "cadence", "line-final", "line_final", "terminal"))
        or (float(prof_sx.get("line_final_rate") or 0) >= 0.30 and float(prof_sx.get("line_final_baseline") or 0.20) <= 0.22)
    )
    is_citation = (
        ("content_stem" in pos_l)
        or ("label_nominal" in st_role)
        or ("label_nominal" in part_role)
        or ("citation" in st_role)
        or ("nominal" in st_role)
        or ("label-tag" in part_role)
        or (prof_st.get("top_genre") in ("miniature_grid_catalog", "botanical_single") and float(prof_st.get("top_genre_rr") or 0) >= 1.55)
    )

    obj_class = ""
    for src in (st_entry, px_entry, sx_entry):
        if isinstance(src, dict):
            oc = src.get("object_class") or src.get("dominant_role") or src.get("anchor_class")
            if oc:
                obj_class = str(oc)
                break

    # Exact component tiers (NEVER promote!)
    component_tiers: dict[str, str] = {}
    if px_entry:
        component_tiers["prefix"] = px_entry["tier_norm"]
    if st_entry:
        component_tiers["stem"] = st_entry["tier_norm"]
    if sx_entry:
        component_tiers["suffix"] = sx_entry["tier_norm"]
    if p_entry:
        component_tiers["particle"] = p_entry["tier_norm"]

    if component_tiers:
        best_tier = min(component_tiers.values(), key=tier_rank)
    else:
        best_tier = "T3"

    morph_parts = []
    if prefix:
        morph_parts.append(f"{prefix}-")
    morph_parts.append(stem if stem else w)
    if suffix:
        morph_parts.append(f"-{suffix}")
    morph_str = "".join(morph_parts)

    # Assemble crisp, honest component-tagged reading (every morpheme shows its OWN tier!)
    reading_parts: list[str] = []
    if p_entry and not prefix and not suffix:
        pt = component_tiers["particle"]
        reading_parts.append(f"{_short_gloss(p_entry, 'connector')}({w}) [{pt}]")
    else:
        if prefix:
            px_t = component_tiers.get("prefix", "T3")
            reading_parts.append(f"{_short_gloss(px_entry, f'{prefix}-')} [{px_t}]")
        if stem:
            st_t = component_tiers.get("stem", "T3")
            if st_entry:
                reading_parts.append(f"{_short_gloss(st_entry, stem)}({stem}) [{st_t}]")
            else:
                reading_parts.append(f"stem({stem}) [T3]")
        if suffix:
            sx_t = component_tiers.get("suffix", "T3")
            reading_parts.append(f"{_short_gloss(sx_entry, f'-{suffix}')} [{sx_t}]")

    if is_particle:
        pos_label = "PARTICLE"
    elif is_action and suffix:
        pos_label = "OP_VERB+STEM+STATE"
    elif is_action:
        pos_label = "OP_VERB+STEM"
    elif is_relational:
        pos_label = "REL/CONT+ENTITY"
    elif is_closer:
        pos_label = "CADENCE_CLOSER"
    elif pos_raw:
        pos_label = pos_raw.upper()[:20]
    else:
        pos_label = "CONTENT_STEM"

    return {
        "word": w,
        "prefix": prefix,
        "stem": stem,
        "suffix": suffix,
        "morph": morph_str,
        "pos": pos_label,
        "tier": best_tier,
        "component_tiers": component_tiers,
        "gloss": clean_gloss(" + ".join(reading_parts), max_len=140),
        "is_particle": is_particle,
        "is_action": is_action,
        "is_relational": is_relational,
        "is_closer": is_closer,
        "is_citation": is_citation,
        "object_class": obj_class,
        "evidence_note": _short_evidence_note(px_entry, sx_entry, p_entry, st_entry),
    }


def _short_evidence_note(*entries: dict[str, Any] | None) -> str:
    for e in entries:
        if not isinstance(e, dict):
            continue
        if normalize_tier(e.get("tier", e.get("badge"))) == "T1":
            ev = best_evidence_dict(e)
            q = ev.get("q", e.get("q"))
            fam = ev.get("family", e.get("family", ""))
            if q is not None:
                return f"{fam} q={fmt_q(q)}" if fam else f"q={fmt_q(q)}"
    return ""


# ---------------------------------------------------------------------------
# Operational Clause & Entity State-Chain Parser
# ---------------------------------------------------------------------------

def detect_multiplicity(words: list[str]) -> list[int]:
    """Return adjacent repeat run multiplicity [1..4+] for each token position."""
    n = len(words)
    if n == 0:
        return []
    mult = [1] * n
    i = 0
    while i < n:
        j = i + 1
        while j < n and words[j] == words[i]:
            j += 1
        run_len = j - i
        if run_len >= 2:
            for k in range(i, j):
                mult[k] = run_len
        i = j
    return mult


def classify_token_chunk(
    tok: dict[str, Any],
    idx: int,
    line_len: int,
    is_para_start: bool = False,
    is_label_line: bool = False,
) -> str:
    """Assign each parsed token to one of the 6 Functional Phrase Chunk types."""
    if is_label_line:
        return CHUNK_CITATION
    if tok["is_particle"] and not tok["is_action"]:
        return CHUNK_CONNECTOR
    if idx == 0 and (is_para_start or (not tok["is_action"] and not tok["is_relational"] and line_len >= 3)):
        return CHUNK_HEADER
    if tok["is_action"]:
        return CHUNK_ACTION
    if tok["is_relational"]:
        return CHUNK_RELATIONAL
    if idx == line_len - 1 and (tok["is_closer"] or line_len >= 3):
        return CHUNK_CLOSER
    if tok["is_closer"]:
        return CHUNK_CLOSER
    if tok["is_citation"] or tok["object_class"]:
        return CHUNK_CITATION
    if idx == 0:
        return CHUNK_HEADER
    if tok["is_citation"] and not tok["is_action"]:
        return CHUNK_CITATION
    return CHUNK_ACTION if (tok["prefix"] and tok["is_action"]) else CHUNK_CITATION


def parse_line_into_chunks(
    words: list[str],
    lex: dict[str, Any],
    line_idx: int = 0,
    is_para_start: bool = False,
    is_label_line: bool = False,
    label_role: str = "",
) -> dict[str, Any]:
    """Parse one manuscript line into grouped Functional Phrase Chunks + multiplicity."""
    clean_words = [str(w).strip() for w in words if str(w).strip()]
    mults = detect_multiplicity(clean_words)
    parsed_tokens = [parse_word(w, lex) for w in clean_words]

    chunks: list[dict[str, Any]] = []
    for i, tok in enumerate(parsed_tokens):
        ctype = classify_token_chunk(
            tok,
            idx=i,
            line_len=len(parsed_tokens),
            is_para_start=is_para_start,
            is_label_line=is_label_line,
        )
        m = mults[i]
        m_tag = f"[x{m}]"
        if (
            chunks
            and chunks[-1]["chunk_type"] == ctype
            and ctype in (CHUNK_ACTION, CHUNK_RELATIONAL, CHUNK_CITATION, CHUNK_CONNECTOR)
            and len(chunks[-1]["tokens"]) < 2
            and not is_label_line
        ):
            chunks[-1]["tokens"].append(tok)
            chunks[-1]["words"].append(tok["word"])
            chunks[-1]["multiplicity"] = max(chunks[-1]["multiplicity"], m)
            chunks[-1]["mult_tag"] = f"[x{chunks[-1]['multiplicity']}]"
            if tier_rank(tok["tier"]) < tier_rank(chunks[-1]["tier"]):
                chunks[-1]["tier"] = tok["tier"]
        else:
            chunks.append(
                {
                    "chunk_type": ctype,
                    "tokens": [tok],
                    "words": [tok["word"]],
                    "multiplicity": m,
                    "mult_tag": m_tag,
                    "tier": tok["tier"],
                    "pos_slot": tok["pos"],
                }
            )

    for ch in chunks:
        ch["v3_spelling"] = " ".join(ch["words"])
        ch["morph_breakdown"] = " · ".join(t["morph"] for t in ch["tokens"])
        gloss_items = []
        seen_w = set()
        for t in ch["tokens"]:
            key = (t["word"], t["gloss"])
            if key in seen_w:
                continue
            seen_w.add(key)
            gloss_items.append(t["gloss"])
        g_txt = " ; ".join(gloss_items)
        if ch["multiplicity"] >= 2:
            g_txt = f"{g_txt} {ch['mult_tag']}"
        if label_role:
            g_txt = f"{label_role}: {g_txt}"
        ch["grounded_reading"] = clean_gloss(g_txt, max_len=140)
        ch["tier_badge"] = format_tier_badge(ch["tier"])

    stem_counts = Counter(t["stem"] for t in parsed_tokens if t["stem"])
    repeated_stems = {s: c for s, c in stem_counts.items() if c >= 2}
    max_mult = max(mults) if mults else 0
    stem_mult_max = max(repeated_stems.values()) if repeated_stems else 1

    return {
        "line_idx": line_idx,
        "is_para_start": is_para_start,
        "is_label_line": is_label_line,
        "label_role": label_role,
        "n_words": len(clean_words),
        "words": clean_words,
        "tokens": parsed_tokens,
        "chunks": chunks,
        "multiplicity_max": int(max_mult),
        "stem_multiplicity_max": int(stem_mult_max),
        "repeated_stems": repeated_stems,
    }


def extract_entity_state_chains(
    parsed_lines: list[dict[str, Any]],
    known_entity_stems: set[str] | None = None,
    min_mentions: int = 2,
) -> list[dict[str, Any]]:
    """Track intra-paragraph Entity State Chains:
    Entity_X [source/citation] -> Action(Entity_X) -> Entity_X [terminal state].
    """
    entity_set = known_entity_stems or set()
    blocks: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for pl in parsed_lines:
        if pl.get("is_label_line"):
            if cur:
                blocks.append(cur)
                cur = []
            blocks.append([pl])
            continue
        if pl.get("is_para_start") and cur:
            blocks.append(cur)
            cur = [pl]
        else:
            cur.append(pl)
    if cur:
        blocks.append(cur)

    chains: list[dict[str, Any]] = []
    for b_idx, block in enumerate(blocks):
        if len(block) == 1 and block[0].get("is_label_line"):
            continue
        events_by_stem: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for pl in block:
            li = pl["line_idx"]
            for ch in pl["chunks"]:
                ctype = ch["chunk_type"]
                for t in ch["tokens"]:
                    stem = t["stem"]
                    if not stem or len(stem) < 2 or t["is_particle"]:
                        continue
                    if ctype == CHUNK_ACTION or t["is_action"]:
                        state = "Action"
                        op = f"{t['prefix']}-" if t["prefix"] else "op"
                    elif ctype == CHUNK_CLOSER or t["is_closer"]:
                        state = f"terminal({t['suffix'] or 'close'})"
                    elif ctype == CHUNK_RELATIONAL or t["is_relational"]:
                        state = f"container({t['prefix'] or t['word']})"
                    elif ctype == CHUNK_HEADER:
                        state = "source/topic"
                    else:
                        state = "citation"
                    events_by_stem[stem].append(
                        {
                            "line_idx": li,
                            "word": t["word"],
                            "state": state,
                            "op": op if state == "Action" else "",
                            "tier": t["tier"],
                        }
                    )
        for stem, evs in events_by_stem.items():
            if len(evs) < min_mentions and stem not in entity_set:
                continue
            if len(evs) < 2:
                continue
            steps: list[str] = []
            for e in evs[:6]:
                if e["state"] == "Action":
                    steps.append(f"{e['op']}({stem})")
                else:
                    steps.append(f"{stem} [{e['state']}]")
            compact_steps: list[str] = []
            for st in steps:
                if not compact_steps or compact_steps[-1] != st:
                    compact_steps.append(st)
            if len(compact_steps) < 2:
                compact_steps = [f"{stem} [x{len(evs)}]"]
            has_action = any(e["state"] == "Action" for e in evs)
            has_terminal = any(e["state"].startswith("terminal") for e in evs)
            best_tier = min((e["tier"] for e in evs), key=tier_rank)
            chains.append(
                {
                    "block_idx": b_idx,
                    "stem": stem,
                    "mentions": len(evs),
                    "line_range": [evs[0]["line_idx"], evs[-1]["line_idx"]],
                    "has_action": has_action,
                    "has_terminal": has_terminal,
                    "tier": best_tier,
                    "chain_text": " -> ".join(compact_steps),
                    "events": evs[:8],
                }
            )
    chains.sort(key=lambda c: (-(int(c["has_action"]) + int(c["has_terminal"])), -c["mentions"], c["stem"]))
    return chains


# ---------------------------------------------------------------------------
# Corpus / Label / Cross-Index schema adapters
# ---------------------------------------------------------------------------

def _extract_page_lines(page_obj: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize line lists from corpus_v3.json cleanly."""
    raw_lines = page_obj.get("lines", [])
    out: list[dict[str, Any]] = []
    if isinstance(raw_lines, list):
        for i, ln in enumerate(raw_lines):
            if isinstance(ln, dict):
                raw_words = ln.get("words") or ln.get("tokens") or []
                is_para_init = bool(ln.get("is_para_start", ln.get("para_start", False)))
                label_role = str(ln.get("label_role", ln.get("object_role", "")) or "")
                words: list[str] = []
                if isinstance(raw_words, list):
                    for w in raw_words:
                        if isinstance(w, dict):
                            txt = str(w.get("text", w.get("word", w.get("v3", "")))).strip()
                            if txt:
                                words.append(txt)
                            if w.get("is_para_init"):
                                is_para_init = True
                            if not label_role and w.get("nearest_object_type"):
                                label_role = str(w["nearest_object_type"])
                        elif isinstance(w, str) and w.strip():
                            words.append(w.strip())
                elif isinstance(raw_words, str):
                    words = raw_words.split()
                if not words and isinstance(ln.get("text"), str):
                    words = ln["text"].split()
                ctx = str(ln.get("context", ln.get("line_type", ln.get("kind", "")))).lower()
                if i == 0 and ctx == "paragraph":
                    is_para_init = True
                out.append(
                    {
                        "line_idx": int(ln.get("line_idx", ln.get("idx", i))),
                        "words": words,
                        "context": ctx or "paragraph",
                        "is_para_start": is_para_init,
                        "is_label_line": ctx in ("diagram_label", "label"),
                        "label_role": label_role,
                        "bbox": ln.get("bbox"),
                    }
                )
            elif isinstance(ln, str):
                out.append(
                    {
                        "line_idx": i,
                        "words": ln.split(),
                        "context": "paragraph",
                        "is_para_start": i == 0,
                        "is_label_line": False,
                        "label_role": "",
                        "bbox": None,
                    }
                )
    return out


def normalize_corpus_pages(corpus: dict[str, Any]) -> dict[str, dict[str, Any]]:
    pages_raw = corpus.get("pages", corpus.get("scans", {}))
    pages: dict[str, dict[str, Any]] = {}
    if isinstance(pages_raw, dict):
        for sid, pobj in pages_raw.items():
            if isinstance(pobj, dict):
                pages[str(sid)] = pobj
    return pages


def normalize_labels_by_scan(labels_data: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    raw = labels_data.get("labels", [])
    if isinstance(raw, list):
        for lbl in raw:
            if isinstance(lbl, dict) and lbl.get("scan_id"):
                by_scan[str(lbl["scan_id"])].append(lbl)
    return dict(by_scan)


def normalize_cross_edges(cross_data: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """Return (verified_fdr_edges, near_threshold_edges, edges_by_scan)."""
    verified: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for e in cross_data.get("edges", []) or []:
        if isinstance(e, dict) and e.get("source") and e.get("target"):
            eid = str(e.get("id", f"{e['source']}<->{e['target']}"))
            if eid not in seen_ids:
                verified.append(dict(e))
                seen_ids.add(eid)

    near: list[dict[str, Any]] = []
    for fam, elist in (cross_data.get("edges_by_family_top") or {}).items():
        if not isinstance(elist, list):
            continue
        for e in elist:
            if not isinstance(e, dict) or not e.get("source") or not e.get("target"):
                continue
            eid = str(e.get("id", f"{e['source']}<->{e['target']}"))
            if eid in seen_ids or e.get("sig_fdr"):
                continue
            q = e.get("q")
            if q is not None and float(q) < 0.15:
                ne = dict(e)
                ne["sig_fdr"] = False
                near.append(ne)
                seen_ids.add(eid)

    near.sort(key=lambda x: (float(x.get("q", 1.0)), -float(x.get("enrichment", 0.0))))

    by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in verified + near:
        by_scan[str(e["source"])].append(e)
        by_scan[str(e["target"])].append(e)
    for sid in by_scan:
        by_scan[sid].sort(key=lambda x: (0 if x.get("sig_fdr") else 1, float(x.get("q", 1.0))))
    return verified, near, dict(by_scan)


# ---------------------------------------------------------------------------
# Full 205-page clause parser
# ---------------------------------------------------------------------------

def parse_all_pages(
    manifest: dict[str, Any],
    codicology: dict[str, Any],
    corpus: dict[str, Any],
    labels_by_scan: dict[str, list[dict[str, Any]]],
    lex: dict[str, Any],
    known_stems: set[str],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    cod_by_scan = {p["scan_id"]: p for p in codicology.get("per_scan", []) if isinstance(p, dict)}
    corpus_pages = normalize_corpus_pages(corpus)

    full_parsed: dict[str, dict[str, Any]] = {}
    pages_clauses: dict[str, dict[str, Any]] = {}

    content_scans = [s for s in manifest.get("scans", []) if s.get("is_content")]
    for sc in content_scans:
        sid = sc["scan_id"]
        cod = cod_by_scan.get(sid, {})
        layout_class = str(cod.get("layout_class", "unknown"))
        pobj = corpus_pages.get(sid, {})
        raw_lines = _extract_page_lines(pobj)

        parsed_lines: list[dict[str, Any]] = []
        chunk_counter: Counter[str] = Counter()
        total_words = 0
        max_mult = 1
        for rl in raw_lines:
            pl = parse_line_into_chunks(
                rl["words"],
                lex,
                line_idx=rl["line_idx"],
                is_para_start=rl["is_para_start"],
                is_label_line=rl["is_label_line"],
                label_role=rl["label_role"],
            )
            parsed_lines.append(pl)
            total_words += pl["n_words"]
            max_mult = max(max_mult, pl["multiplicity_max"])
            for ch in pl["chunks"]:
                chunk_counter[ch["chunk_type"]] += 1

        chains = extract_entity_state_chains(parsed_lines, known_entity_stems=known_stems)
        page_labels = labels_by_scan.get(sid, [])

        full_parsed[sid] = {
            "scan_id": sid,
            "folio": sc["folio"],
            "width": sc["width"],
            "height": sc["height"],
            "is_foldout": bool(sc.get("is_foldout", False)),
            "layout_class": layout_class,
            "n_lines": len(parsed_lines),
            "n_words": total_words,
            "n_labels": len(page_labels),
            "chunk_counts": dict(chunk_counter),
            "multiplicity_max": max_mult,
            "parsed_lines": parsed_lines,
            "entity_chains": chains,
            "labels": page_labels,
        }

        compact_lines = []
        for pl in parsed_lines[:40]:
            compact_lines.append(
                {
                    "li": pl["line_idx"],
                    "t": " ".join(pl["words"]),
                    "m": pl["multiplicity_max"],
                    "c": [
                        {
                            "ty": ch["chunk_type"],
                            "w": ch["v3_spelling"],
                            "mo": ch["morph_breakdown"],
                            "g": clean_gloss(ch["grounded_reading"], max_len=104),
                            "tr": ch["tier"],
                        }
                        for ch in pl["chunks"]
                    ],
                }
            )
        pages_clauses[sid] = {
            "scan_id": sid,
            "folio": sc["folio"],
            "layout_class": layout_class,
            "is_foldout": bool(sc.get("is_foldout", False)),
            "n_lines": len(parsed_lines),
            "n_words": total_words,
            "n_chunks": int(sum(chunk_counter.values())),
            "n_chains": len(chains),
            "n_labels": len(page_labels),
            "multiplicity_max": max_mult,
            "chunk_counts": dict(chunk_counter),
            "top_chains": [
                {
                    "stem": c["stem"],
                    "mentions": c["mentions"],
                    "tier": c["tier"],
                    "chain": c["chain_text"],
                }
                for c in chains[:6]
            ],
            "lines": compact_lines,
        }

    return full_parsed, pages_clauses


# ---------------------------------------------------------------------------
# 25 Structured Operational Decoding Cards Builder
# ---------------------------------------------------------------------------

def select_25_card_scans(
    full_parsed: dict[str, dict[str, Any]],
    edges_by_scan: dict[str, list[dict[str, Any]]],
    semantics: dict[str, Any],
    cross_data: dict[str, Any],
) -> list[tuple[str, str]]:
    """Deterministically select exact 25 cards (5 per genre incl. internal S207)."""
    selected: list[tuple[str, str]] = []
    used: set[str] = set()

    def _add(sid: str, genre_label: str) -> None:
        if sid in full_parsed and sid not in used:
            selected.append((sid, genre_label))
            used.add(sid)

    # Pre-reserve ALL pinned IDs across genres so Phase-1 layout misclassifications (e.g. S182, S128, S158)
    # never collide with extra candidate picks!
    all_pinned = set(
        PINNED_BOTANICAL
        + PINNED_CATALOG
        + PINNED_WHEEL
        + PINNED_CONDUIT
        + PINNED_STARRED
        + [INTERNAL_HYBRID_SID]
    )
    reserved: set[str] = set(all_pinned)

    # 1. Botanical (5): S015, S045, S080 + verified S112 + highest near-threshold
    for sid in PINNED_BOTANICAL:
        _add(sid, "botanical_single")
    bot_cands = []
    for sid, p in full_parsed.items():
        if p["layout_class"] != "botanical_single" or sid in reserved:
            continue
        es = edges_by_scan.get(sid, [])
        n_fdr = sum(1 for e in es if e.get("sig_fdr"))
        bot_cands.append((n_fdr, len(es), p["n_words"], sid))
    bot_cands.sort(reverse=True)
    for *_, sid in bot_cands[:2]:
        _add(sid, "botanical_single")
        reserved.add(sid)

    # 2. Jar-and-Root Catalog (5): S163, S164, S182 + 2 rich catalog spreads (prioritizing S179 verified link & jar richness)
    for sid in PINNED_CATALOG:
        _add(sid, "miniature_grid_catalog")
    cat_cands = []
    for sid, p in full_parsed.items():
        if p["layout_class"] != "miniature_grid_catalog" or sid in reserved:
            continue
        es = edges_by_scan.get(sid, [])
        n_fdr = sum(1 for e in es if e.get("sig_fdr"))
        jar_cnt = sum(1 for l in p["labels"] if "jar" in str(l.get("object_role", "")).lower())
        cat_cands.append((n_fdr, jar_cnt, len(p["labels"]), p["n_words"], sid))
    cat_cands.sort(reverse=True)
    for *_, sid in cat_cands[:2]:
        _add(sid, "miniature_grid_catalog")
        reserved.add(sid)

    # 3. Radial Wheels (5): S115, S128, S129, S132 + 1 richest remaining wheel
    for sid in PINNED_WHEEL:
        _add(sid, "radial_wheel")
    whl_cands = [
        (len(p["labels"]), len(edges_by_scan.get(sid, [])), p["n_words"], sid)
        for sid, p in full_parsed.items()
        if p["layout_class"] == "radial_wheel" and sid not in reserved
    ]
    whl_cands.sort(reverse=True)
    for *_, sid in whl_cands[:1]:
        _add(sid, "radial_wheel")
        reserved.add(sid)

    # 4. Conduit / Hydro-Thermal (5): S143, S145, S158 + 2 richest remaining
    for sid in PINNED_CONDUIT:
        _add(sid, "conduit_figures")
    con_cands = [
        (len(p["entity_chains"]), p["n_words"], len(edges_by_scan.get(sid, [])), sid)
        for sid, p in full_parsed.items()
        if p["layout_class"] == "conduit_figures" and sid not in reserved
    ]
    con_cands.sort(reverse=True)
    for *_, sid in con_cands[:2]:
        _add(sid, "conduit_figures")
        reserved.add(sid)

    # 5. Star-Indexed Compound Prescriptions (5): S199, S205, S206 + #1 highest-multiplexing (S187) + S207
    for sid in PINNED_STARRED:
        _add(sid, "dense_text_starred")
    mux_test = semantics.get("recipe_multiplexing_test", {})
    top_mux_sids = [
        str(el.get("scan_id"))
        for el in (mux_test.get("top_multiplexing_recipes") or [])
        if isinstance(el, dict) and el.get("scan_id")
    ]
    mux_pick = None
    for sid in top_mux_sids:
        if sid in full_parsed and sid not in reserved and sid != INTERNAL_HYBRID_SID:
            mux_pick = sid
            break
    if not mux_pick:
        star_cands = [
            (len(edges_by_scan.get(sid, [])), len(p["entity_chains"]), p["n_words"], sid)
            for sid, p in full_parsed.items()
            if p["layout_class"] == "dense_text_starred" and sid not in reserved and sid != INTERNAL_HYBRID_SID
        ]
        star_cands.sort(reverse=True)
        if star_cands:
            mux_pick = star_cands[0][-1]
    if mux_pick:
        _add(mux_pick, "dense_text_starred")
        reserved.add(mux_pick)
    _add(INTERNAL_HYBRID_SID, "dense_text_starred")

    return selected


def build_card(
    card_idx: int,
    sid: str,
    genre: str,
    page: dict[str, Any],
    cod_page: dict[str, Any],
    chron_page: dict[str, Any],
    edges_by_scan: dict[str, list[dict[str, Any]]],
    cod_by_scan: dict[str, dict[str, Any]],
    manifest_by_scan: dict[str, dict[str, Any]],
    lex: dict[str, Any],
    s207_forensics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    card_id = f"C{card_idx:02d}"
    is_s207 = sid == INTERNAL_HYBRID_SID
    folio = page["folio"]
    title = f"{GENRE_LABELS.get(genre, genre)} — {folio} ({sid})"
    if is_s207:
        title = f"Internal '+'-Formula Hybrid Folio — {folio} ({sid})"

    lf = cod_page.get("layer_fractions", {}) or {}
    feats = cod_page.get("layout_features", {}) or {}
    apparatus = {
        "scan_id": sid,
        "folio": folio,
        "width": page["width"],
        "height": page["height"],
        "is_foldout": page["is_foldout"],
        "layout_class": cod_page.get("layout_class", page["layout_class"]),
        "layout_confidence": cod_page.get("layout_confidence"),
        "pigment_fractions": {k: round(float(v), 5) for k, v in lf.items() if isinstance(v, (int, float))},
        "star_count": int(feats.get("star_count", 0) or 0),
        "n_lines": page["n_lines"],
        "n_words": page["n_words"],
        "n_labels": page["n_labels"],
        "scribe_cluster": chron_page.get("scribe_cluster", chron_page.get("cluster_id")),
        "mean_delta_od": chron_page.get("mean_delta_od"),
    }

    xrefs: dict[str, list[dict[str, Any]]] = defaultdict(list)
    n_fdr_edges = 0
    for e in edges_by_scan.get(sid, [])[:16]:
        other = e["target"] if e["source"] == sid else e["source"]
        other_meta = manifest_by_scan.get(other, {})
        other_layout = cod_by_scan.get(other, {}).get("layout_class", "unknown")
        is_sig = bool(e.get("sig_fdr"))
        if is_sig:
            n_fdr_edges += 1
        xrefs[other_layout].append(
            {
                "scan_id": other,
                "folio": other_meta.get("folio", other),
                "layout_class": other_layout,
                "relation": e.get("edge_type", e.get("family", "shared_stem")),
                "sig_fdr": is_sig,
                "enrichment": e.get("enrichment"),
                "q": e.get("q"),
                "p": e.get("p"),
                "shared_stems": list(e.get("shared_stems") or [])[:8],
            }
        )

    interlinear_rows: list[dict[str, Any]] = []
    tier_tally: Counter[str] = Counter()
    chunk_tally: Counter[str] = Counter()
    for pl in page["parsed_lines"]:
        for ch in pl["chunks"]:
            tier_tally[ch["tier"]] += 1
            chunk_tally[ch["chunk_type"]] += 1
            if len(interlinear_rows) < 18 and pl["n_words"] > 0:
                interlinear_rows.append(
                    {
                        "line_idx": pl["line_idx"],
                        "v3_spelling": ch["v3_spelling"],
                        "morpheme_breakdown": ch["morph_breakdown"],
                        "operational_slot": f"{ch['chunk_type']} ({ch['pos_slot']})",
                        "chunk_type": ch["chunk_type"],
                        "multiplicity": ch["mult_tag"],
                        "grounded_reading": ch["grounded_reading"],
                        "tier": ch["tier"],
                        "tier_badge": ch["tier_badge"],
                    }
                )

    paired_labels: list[dict[str, Any]] = []
    sector_labels: list[dict[str, Any]] = []
    for lbl in page["labels"][:48]:
        txt = str(lbl.get("text", "") or " ".join(lbl.get("words", []))).strip()
        if not txt:
            continue
        first_tok = parse_word(txt.split()[0], lex)
        row = {
            "label_id": str(lbl.get("label_id", "")),
            "text": txt,
            "object_role": str(lbl.get("object_role", "label")),
            "morph": first_tok["morph"],
            "tier": first_tok["tier"],
            "tier_badge": format_tier_badge(first_tok["tier"]),
            "reading": clean_gloss(first_tok["gloss"], max_len=84),
            "traits": lbl.get("obj_traits", {}),
        }
        if genre == "radial_wheel":
            row["sector_idx"] = lbl.get("sector_idx")
            row["angle_deg"] = lbl.get("angle_deg")
            row["radial_norm_r"] = lbl.get("radial_norm_r")
            sector_labels.append(row)
        else:
            paired_labels.append(row)
    if genre == "radial_wheel":
        sector_labels.sort(key=lambda r: (
            999 if r.get("sector_idx") is None else int(r["sector_idx"]),
            999.0 if r.get("angle_deg") is None else float(r["angle_deg"]),
        ))

    n_t1 = int(tier_tally.get("T1", 0))
    n_t2 = int(tier_tally.get("T2", 0))
    n_t3 = int(tier_tally.get("T3", 0))
    n_edges = sum(len(v) for v in xrefs.values())
    top_chain = page["entity_chains"][0]["chain_text"] if page["entity_chains"] else "No recurring multi-step chain detected"
    proven_mech = (
        f"Page geometry holds {page['n_lines']} lines / {page['n_words']} v3 tokens "
        f"({page['n_labels']} harvested diagram labels; max adjacent multiplicity [x{page['multiplicity_max']}]; "
        f"{len(page['entity_chains'])} intra-paragraph entity state chains). "
        f"Chunk best-morpheme tiers: [T1]={n_t1}, [T2]={n_t2}, [T3]={n_t3}. "
        f"Hyperlinks attached: {n_fdr_edges} verified BH FDR q<0.05 ({n_edges - n_fdr_edges} near-threshold q<0.15)."
    )
    if is_s207 and s207_forensics:
        ovp = s207_forensics.get("optical_vs_primary", {})
        w = ovp.get("warmth", {})
        sw = ovp.get("stroke_width_px", {})
        od = ovp.get("delta_od", {})
        proven_mech += (
            f" Upper '+'-formula block: {s207_forensics.get('n_lines_detected', 4)} lines, "
            f"{s207_forensics.get('n_plus_segments_total', 23)} '+'-delimited segments; "
            f"ink warmth={fmt_num(w.get('mean_s207'), 4)} vs {fmt_num(w.get('mean_primary'), 4)} "
            f"(d={fmt_num(w.get('cohens_d'), 3)}, p={fmt_q(w.get('p'))}); "
            f"stroke width={fmt_num(sw.get('mean_s207'), 3)} vs {fmt_num(sw.get('mean_primary'), 3)} px "
            f"(d={fmt_num(sw.get('cohens_d'), 3)}, p={fmt_q(sw.get('p'))}); "
            f"DeltaOD={fmt_num(od.get('mean_s207'), 4)} vs {fmt_num(od.get('mean_primary'), 4)} "
            f"(p={fmt_q(od.get('p'))})."
        )
    working_reading = (
        f"Operational reading treats {folio} as a {GENRE_LABELS.get(genre, genre).lower()} "
        f"with {chunk_tally.get(CHUNK_HEADER, 0)} headers, {chunk_tally.get(CHUNK_ACTION, 0)} action clauses, "
        f"{chunk_tally.get(CHUNK_RELATIONAL, 0)} relational/container phrases, "
        f"{chunk_tally.get(CHUNK_CONNECTOR, 0)} connectors, {chunk_tally.get(CHUNK_CLOSER, 0)} cadence closers, "
        f"and {chunk_tally.get(CHUNK_CITATION, 0)} citation/label chunks. "
        f"Lead tracked chain: {top_chain}."
    )
    epistemic_note = (
        "Component-level [T1] badges mark strictly verified 5,000-permutation BH FDR q < 0.05 morphemes "
        "from grounded_semantics_v3.json; accompanying stems remain [T3] unless individually promoted. "
        "Near-threshold cross-links (0.05 <= q < 0.15) are labeled non-T1."
    )

    return {
        "card_id": card_id,
        "scan_id": sid,
        "folio": folio,
        "genre": genre,
        "genre_label": GENRE_LABELS.get(genre, genre),
        "title": title,
        "apparatus_profile": apparatus,
        "cross_references": dict(xrefs),
        "n_cross_references": n_edges,
        "n_fdr_cross_references": n_fdr_edges,
        "interlinear_rows": interlinear_rows,
        "paired_labels": paired_labels,
        "sector_labels": sector_labels,
        "entity_chains": page["entity_chains"][:8],
        "chunk_counts": dict(chunk_tally),
        "tier_counts": {"T1": n_t1, "T2": n_t2, "T3": n_t3},
        "multiplicity_max": page["multiplicity_max"],
        "synthesis": {
            "proven_mechanics_t1_t2": proven_mech,
            "working_reading_t3": working_reading,
            "epistemic_note": epistemic_note,
        },
        "s207_forensics": s207_forensics if is_s207 else None,
    }


# ---------------------------------------------------------------------------
# Practitioner's Guide Markdown Generator (USABLE_DECIPHERMENT_GUIDE.md)
# ---------------------------------------------------------------------------

def _render_guide_markdown(
    glyph_catalog: dict[str, Any],
    semantics: dict[str, Any],
    cross_data: dict[str, Any],
    verified_edges: list[dict[str, Any]],
    near_edges: list[dict[str, Any]],
    lex: dict[str, Any],
    cards: list[dict[str, Any]],
    pages_clauses: dict[str, dict[str, Any]],
) -> str:
    lines: list[str] = []
    tc = lex["tier_counts"]
    n_t1, n_t2, n_t3 = tc["T1"], tc["T2"], tc["T3"]
    total_words = sum(p["n_words"] for p in pages_clauses.values())
    total_chunks = sum(p["n_chunks"] for p in pages_clauses.values())
    total_chains = sum(p["n_chains"] for p in pages_clauses.values())
    total_labels = sum(p["n_labels"] for p in pages_clauses.values())
    mc = semantics.get("monte_carlo_type1_calibration", {})

    lines.append("# Usable Decipherment Guide (Phase 3 — Viterbi v3)")
    lines.append("")
    lines.append("> **Strict Tabula Rasa & Epistemic Contract:** Every symbol, grammatical rule, cross-folio link, and `[T1]`/`[T2]`/`[T3]` badge in this guide derives 100% empirically from `2002046.pdf` with zero external dictionaries, zero historical hypotheses, and zero outside transcription alphabets. **`[T1]`** = verified `5,000`-permutation BH FDR `q < 0.05` (with exact `family`, `metric`, `obs`, `null_mean`, `p`, `q`, `n`); **`[T2]`** = empirical structural/distributional lock; **`[T3]`** = exploratory working reading.")
    lines.append("")
    lines.append(f"**Corpus Snapshot (frozen K={glyph_catalog.get('num_graphemes', 21)}):** `205` content scans (`1r`–`116v`), `{total_words:,}` v3 tokens, `{total_labels:,}` harvested pure-ink diagram labels, `{total_chunks:,}` operational phrase chunks, `{total_chains:,}` intra-paragraph entity state chains, **`{len(verified_edges)}`** verified BH FDR `q < 0.05` cross-section hyperlinks (+ `{len(near_edges)}` near-threshold `q < 0.15` candidates).  ")
    by_kind = ((semantics.get("dictionary") or {}).get("tier_counts") or {}).get("by_kind") or {}
    t1_px_n = (by_kind.get("prefixes") or {}).get("tier_1", 0)
    t1_sx_n = (by_kind.get("suffixes") or {}).get("tier_1", 0)
    t1_pt_n = (by_kind.get("particles") or {}).get("tier_1", 0)
    t1_st_n = (by_kind.get("top_350_stems") or {}).get("tier_1", 0)
    lines.append(f"**Dictionary Tier Tally (`grounded_semantics_v3.json`, `{n_t1 + n_t2 + n_t3}` entries):** **`[T1]` = {n_t1}** (`{t1_px_n}` prefixes, `{t1_sx_n}` suffixes, `{t1_pt_n}` particles, `{t1_st_n}` stems) | **`[T2]` = {n_t2}** | **`[T3]` = {n_t3}**.  ")
    if mc:
        lines.append(f"**MC Type-I Calibration (`n={mc.get('n_trials', 5000)}`, `alpha={mc.get('alpha', 0.05)}`):** `rand={mc.get('randomized_exact_type1_rate')}`, `strict={mc.get('strict_discrete_type1_rate')}`, `FWER(50 tests)={mc.get('bh_fdr_global_null_fwer_50tests')}`, `calibrated_ok={mc.get('calibrated_ok')}`.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # PART 1: ALL 39 Proven Tier 1 Entries + 4 Experiment Summaries
    lines.append("## Part 1: Proven `Tier 1` (`BH FDR q < 0.05`) Grammatical & Grounded Laws")
    lines.append("")
    t1_entries = [e for e in lex["all_entries"] if e["tier_norm"] == "T1"]
    t1_entries.sort(key=lambda e: (float(best_evidence_dict(e).get("q", 1.0) or 1.0), e.get("category", ""), e.get("form", "")))
    lines.append(f"All **{len(t1_entries)}** dictionary entries below survived `5,000`-permutation Benjamini-Hochberg FDR `q < 0.05` against exact empirical corpus nulls in `grounded_semantics_v3.json` (zero promotions):")
    lines.append("")
    lines.append("| Category | Form | Direction | Functional Role | Family | Metric | Obs | Null | p | BH q | n |")
    lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |")
    for e in t1_entries:
        ev = best_evidence_dict(e)
        role = clean_gloss(str(e.get("functional_gloss", e.get("category", ""))), max_len=48)
        direc = str(ev.get("direction", e.get("direction", "—")))
        lines.append(
            f"| `{e.get('category', '')}` | **`{e.get('form', '')}`** `[T1]` | `{direc}` | {role} | "
            f"`{ev.get('family', '—')}` | `{ev.get('metric', '—')}` | {fmt_num(ev.get('obs'), 4)} | "
            f"{fmt_num(ev.get('null_mean'), 4)} | {fmt_q(ev.get('p'))} | **{fmt_q(ev.get('q'))}** | {ev.get('n', '—')} |"
        )
    lines.append("")

    ro = semantics.get("noun_vs_verb_rosetta", {})
    lines.append("### 1.1 Experiment 1 — Static Diagram Labels vs. Operational Clauses (Bidirectional Rosetta Contrast)")
    lines.append(
        f"- Sample: `{ro.get('n_label_words', '—')}` static diagram-label words vs `{ro.get('n_para_interior_words', '—')}` clause-interior paragraph words across `{ro.get('n_paired_pages', '—')}` paired pages (`vocab_jaccard={fmt_num(ro.get('vocab_jaccard'), 4)}`). All OOV label words are parsed with the exact same `parse_any_word()` stripping rule as paragraph words."
    )
    t1_op_px = [e["symbol"] for e in (semantics.get("dictionary") or {}).get("prefixes", []) if e.get("tier") == 1 and e.get("direction") == "paragraph_operational"]
    t1_nm_px = [e["symbol"] for e in (semantics.get("dictionary") or {}).get("prefixes", []) if e.get("tier") == 1 and e.get("direction") == "label_nominal"]
    t1_op_sx = [e["symbol"] for e in (semantics.get("dictionary") or {}).get("suffixes", []) if e.get("tier") == 1 and e.get("direction") == "paragraph_operational"]
    t1_nm_sx = [e["symbol"] for e in (semantics.get("dictionary") or {}).get("suffixes", []) if e.get("tier") == 1 and e.get("direction") == "label_nominal"]
    lines.append(
        f"- **Bidirectional Affix Split (length-matched BH FDR `q < 0.05`):** "
        f"Operational prefixes (`{', '.join(t1_op_px)}`) vs nominal prefixes (`{', '.join(t1_nm_px)}`); "
        f"operational suffixes (`{', '.join(t1_op_sx)}`) vs nominal suffixes (`{', '.join(t1_nm_sx)}`). "
        f"Loop-stem opener (`G10 't'`, `4o` ligature) is operational-enriched in both codex-wide and length-matched checks; `17/21` initial graphemes replicate direction in `corpus_v3` `diagram_label` (`n=233`)."
    )
    lines.append("")

    oc = semantics.get("object_class_anchors", {})
    lines.append("### 1.2 Experiment 2 — Object-Class, Same-Spread Minimal Pairs & Botanical Visual Traits")
    sig_oc = oc.get("n_sig_fdr_by_family") or {}
    lines.append(f"- **Object-Class FDR Significant:** **`{sum(sig_oc.values())}`** (`{sig_oc}`; `botanical_tag` enriched `q` prefix `8.8% vs 1.9%, q = 0.0216` plus `obj_class_initials`: enriched `q`, `p`, depleted `t`, `q = 0.012`). Same-spread minimal pairs: **`{oc.get('same_page_minimal_pairs_count', 0)}`** (`{oc.get('same_page_cross_role_pairs_count', 0)}` cross-role).")
    bv = semantics.get("botanical_visual_tests", {})
    lines.append(f"- **Botanical Visual-Trait Grounding (`n={bv.get('n_botanical_pages', 101)}` pages):** **`{sum((bv.get('n_sig_fdr_by_family') or {}).values())}` FDR-significant** (honest near-threshold non-T1 correlations only; closest `q ~ 0.08`).")
    lines.append("")

    csum = cross_data.get("summary", {})
    lines.append("### 1.3 Experiment 3 — Codex Cross-Section Hyperlink Graph")
    lines.append(f"- Rare-stem universe: `M = {csum.get('M_rare_stem_universe', '—')}` stems (`df {csum.get('rare_stem_df_range', [2, 18])}`), `{csum.get('n_cross_section_rare_bigrams', '—')}` cross-section rare bigrams.")
    v_str = "; ".join(f"`{e['source']}<->{e['target']}` ({fmt_num(e.get('enrichment'), 2)}x, q={fmt_q(e.get('q'))})" for e in verified_edges)
    lines.append(f"- Verified BH FDR `q < 0.05` hyperlinks: **`{len(verified_edges)}`** ({v_str}). Near-threshold (`0.05 <= q < 0.15`, **non-T1**): `{len(near_edges)}` pairs listed separately in Part 3.")
    lines.append("")

    mx = semantics.get("recipe_multiplexing_test", {})
    lines.append("### 1.4 Experiment 4 — Compound Recipe Multiplexing Test (Honest Reversal / Null)")
    lines.append("| Test | n(A) | n(B) | Mean A | Mean B | Diff | Cohen d | p | BH q | FDR < 0.05 |")
    lines.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |")
    for t in mx.get("tests", []):
        lines.append(
            f"| `{t.get('id')}` | {t.get('n_a')} | {t.get('n_b')} | {fmt_num(t.get('mean_a'), 2)} | {fmt_num(t.get('mean_b'), 2)} | "
            f"{fmt_num(t.get('diff'), 2)} | {fmt_num(t.get('cohens_d'), 2)} | {fmt_q(t.get('p'))} | **{fmt_q(t.get('q'))}** | `{'YES' if t.get('sig_fdr') else 'NO'}` |"
        )
    lines.append("")
    mx_by_id = {t.get("id"): t for t in (mx.get("tests") or [])}
    mr = mx_by_id.get("starred_vs_bot_rare_bots", {})
    mh = mx_by_id.get("starred_vs_bot_home_bots", {})
    lines.append(
        f"> **Honest Interpretation:** Starred recipes do **NOT** multiplex *more* rare botanical stems than botanical monographs — "
        f"they show significantly **fewer** rare botanical stems per 40 words "
        f"(`{fmt_num(mr.get('mean_a'), 2)} vs {fmt_num(mr.get('mean_b'), 2)}, q = {fmt_q(mr.get('q'))}`) "
        f"and fewer distinct home botanicals "
        f"(`{fmt_num(mh.get('mean_a'), 2)} vs {fmt_num(mh.get('mean_b'), 2)}, q = {fmt_q(mh.get('q'))}`), "
        f"consistent with denser reuse of core/procedural vocabulary inside starred recipes rather than broad rare-stem mixing."
    )
    lines.append("")
    lines.append("---")
    lines.append("")

    # PART 2: Field Guide
    lines.append("## Part 2: Field Guide to Reading Any Manuscript Page")
    lines.append("")
    lines.append("### 2.1 Frozen K=21 Viterbi v3 Glyph Cheat-Sheet")
    lines.append(f"*Symbol assignment rule:* {glyph_catalog.get('symbol_assignment_rule', '100% deterministic Sukhotin + topological rule.')}")
    lines.append("")
    glyphs = glyph_catalog.get("graphemes", [])
    lines.append("| Symbol | Glyph ID | Sukhotin Role | Count | Freq % | Rel. Width | Archetype |")
    lines.append("| :---: | :--- | :--- | ---: | ---: | ---: | :--- |")
    for g in glyphs:
        role = "vowel" if g.get("is_vowel") else "consonant"
        lines.append(
            f"| **`{g.get('symbol')}`** | `{g.get('gid')}` | `{role}` | {g.get('count')} | {fmt_num(g.get('freq_pct'), 2)}% | "
            f"{fmt_num(g.get('width_mean'), 2)} | `{g.get('archetype', 'prototype')}` |"
        )
    lines.append("")
    lines.append("### 2.2 The Six Operational Phrase Chunks")
    lines.append("")
    lines.append("| Chunk Tag | Operational Function | Reading Rule |")
    lines.append("| :--- | :--- | :--- |")
    lines.append(f"| `{CHUNK_HEADER}` | Opening topic or paragraph header | Identifies the subject/formula entry introduced at line or paragraph start. |")
    lines.append(f"| `{CHUNK_ACTION}` | Operational verb/process prefix + stem + state suffix | Paragraph-enriched `[T1]` prefix acts on a target stem toward an aspect/state suffix. |")
    lines.append(f"| `{CHUNK_RELATIONAL}` | Relational/container marker + entity | Marks vessel, medium, locative, or catalog-skewed source attachment. |")
    lines.append(f"| `{CHUNK_CONNECTOR}` | High-frequency short connector particle | Chains adjacent clauses inside a procedural paragraph. |")
    lines.append(f"| `{CHUNK_CLOSER}` | Line-final / paragraph-final cadence closer | Closes a clause line or seals a terminal entity state. |")
    lines.append(f"| `{CHUNK_CITATION}` | Diagram/jar/root/wheel label or citation noun | Static referent tag anchored to drawn jars, roots, leaves, stars, or figures. |")
    lines.append("")
    lines.append("### 2.3 Multiplicity Tags & Entity State Chains")
    lines.append("- **Multiplicity `[x1..x4]`:** Consecutive identical tokens on a line are tagged `[x2]`, `[x3]`, `[x4+]`; recurring stems within a line are tracked separately in `stem_multiplicity_max`.")
    lines.append("- **Entity State Chains:** Recurring stems inside each paragraph block are traced as `Entity_X [source/citation] -> op(Entity_X) -> Entity_X [terminal]`.")
    lines.append("")
    lines.append("---")
    lines.append("")

    # PART 3: Cross-Reference Atlas
    lines.append("## Part 3: The Codex Cross-Reference Atlas")
    lines.append("")
    lines.append(f"### 3.1 Verified BH FDR `q < 0.05` Hyperlinks (**{len(verified_edges)}**)")
    lines.append("")
    lines.append("| Source | Target | Relation | Shared / Exp | Enrichment | Shared Stems | p | BH q |")
    lines.append("| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: |")
    for e in verified_edges:
        sh = ", ".join(str(x) for x in (e.get("shared_stems") or [])[:8])
        lines.append(
            f"| `{e['source']}` ({e.get('source_folio', '')}) | `{e['target']}` ({e.get('target_folio', '')}) | "
            f"`{e.get('edge_type', e.get('family'))}` | {e.get('n_shared')} / {fmt_num(e.get('expected'), 2)} | "
            f"**{fmt_num(e.get('enrichment'), 2)}x** | `{sh}` | {fmt_q(e.get('p'))} | **{fmt_q(e.get('q'))}** |"
        )
    lines.append("")
    lines.append(f"### 3.2 Near-Threshold Candidates (`0.05 <= q < 0.15` — **Exploratory, NOT Tier 1**)")
    lines.append("")
    lines.append("| Source | Target | Relation | Shared / Exp | Enrichment | Shared Stems | p | BH q |")
    lines.append("| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: |")
    for e in near_edges[:25]:
        sh = ", ".join(str(x) for x in (e.get("shared_stems") or [])[:6])
        lines.append(
            f"| `{e['source']}` ({e.get('source_folio', '')}) | `{e['target']}` ({e.get('target_folio', '')}) | "
            f"`{e.get('edge_type', e.get('family'))}` | {e.get('n_shared')} / {fmt_num(e.get('expected'), 2)} | "
            f"{fmt_num(e.get('enrichment'), 2)}x | `{sh}` | {fmt_q(e.get('p'))} | {fmt_q(e.get('q'))} |"
        )
    lines.append("")
    bgs = cross_data.get("cross_section_rare_bigrams_top") or []
    if bgs:
        lines.append("### 3.3 Top Recurring Cross-Section Rare Bigrams (Descriptive)")
        lines.append("")
        lines.append("| Bigram | Pages | Sections | Sample Scans |")
        lines.append("| :--- | ---: | :--- | :--- |")
        for b in bgs[:12]:
            lines.append(
                f"| **`{b.get('bigram')}`** | {b.get('n_pages')} | {', '.join(b.get('sections', []))} | `{', '.join(b.get('pages', [])[:6])}` |"
            )
        lines.append("")
    lines.append("---")
    lines.append("")

    # PART 4: 25 Structured Operational Decoding Cards
    lines.append("## Part 4: 25 Structured Operational Decoding Cards")
    lines.append("")
    for card in cards:
        ap = card["apparatus_profile"]
        syn = card["synthesis"]
        lines.append(f"### {card['card_id']}: {card['title']}")
        lines.append("")
        lines.append(
            f"**(a) Apparatus / Visual Profile:** `{ap['width']}x{ap['height']}` px (`{'foldout' if ap['is_foldout'] else 'portrait'}`) · "
            f"layout=`{ap['layout_class']}` · `{ap['n_lines']}` lines / `{ap['n_words']}` words · "
            f"`{ap['n_labels']}` harvested labels · stars=`{ap['star_count']}` · max adj. multiplicity=`[x{card['multiplicity_max']}]`."
        )
        pf = ap.get("pigment_fractions", {})
        if pf:
            pf_str = ", ".join(f"{k}={v:.3f}" for k, v in list(pf.items())[:6])
            lines.append(f"- Pigment layers: {pf_str}")
        lines.append("")

        lines.append("**(b) Cross-Referenced Folios (`cross_index_graph.json`):**")
        if card["cross_references"]:
            for grp, elist in card["cross_references"].items():
                refs = ", ".join(
                    f"`{x['scan_id']}` ({x['folio']}, {fmt_num(x.get('enrichment'), 1)}x, q={fmt_q(x['q'])}, `{'T1-FDR' if x['sig_fdr'] else 'near-q<0.15'}`)"
                    for x in elist[:5]
                )
                lines.append(f"- `{grp}`: {refs}")
        else:
            lines.append("- None reaching `q < 0.15` for this folio.")
        lines.append("")

        if card["paired_labels"]:
            lines.append("**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**")
            lines.append("")
            lines.append("| Label ID | Role | v3 Text | Morph | Best Tier | Reading |")
            lines.append("| :--- | :--- | :--- | :--- | :---: | :--- |")
            for r in card["paired_labels"][:14]:
                lines.append(f"| `{r['label_id']}` | `{r['object_role']}` | **`{r['text']}`** | `{r['morph']}` | `{r['tier_badge']}` | {r['reading']} |")
            lines.append("")

        if card["sector_labels"]:
            lines.append("**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**")
            lines.append("")
            lines.append("| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |")
            lines.append("| :---: | ---: | :--- | :--- | :--- | :---: | :--- |")
            for r in card["sector_labels"][:18]:
                sec = r["sector_idx"] if r.get("sector_idx") is not None else "—"
                ang = f"{float(r['angle_deg']):.1f}°" if r.get("angle_deg") is not None else "—"
                lines.append(f"| `{sec}` | {ang} | `{r['object_role']}` | **`{r['text']}`** | `{r['morph']}` | `{r['tier_badge']}` | {r['reading']} |")
            lines.append("")

        lines.append("**(c) Clean Clause-Chunked Interlinear Table:**")
        lines.append("")
        lines.append("| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |")
        lines.append("| :---: | :--- | :--- | :--- | :--- |")
        for r in card["interlinear_rows"][:18]:
            lines.append(
                f"| {r['line_idx']} | **`{r['v3_spelling']}`** | `{r['morpheme_breakdown']}` | `{r['operational_slot']}` | {r['grounded_reading']} |"
            )
        lines.append("")

        if card["entity_chains"]:
            lines.append("**Tracked Intra-Paragraph Entity State Chains:**")
            for ch in card["entity_chains"][:5]:
                lines.append(f"- **`{ch['stem']}`** (`x{ch['mentions']}`, lines `{ch['line_range'][0]}–{ch['line_range'][1]}`, `[{ch['tier']}]`): `{ch['chain_text']}`")
            lines.append("")

        lines.append("**(d) Plain-Language Operational Synthesis:**")
        lines.append(f"- **Proven Mechanics `[T1/T2]`:** {syn['proven_mechanics_t1_t2']}")
        lines.append(f"- **Working Operational Reading `[T3]`:** {syn['working_reading_t3']}")
        lines.append("")
        lines.append("---")
        lines.append("")

    # PART 5: Honest Epistemic Boundary
    lines.append("## Part 5: Honest Epistemic Boundary")
    lines.append("")
    lines.append(f"- **Proven empirically (`[T1]` BH FDR `q < 0.05`):** Frozen `K={glyph_catalog.get('num_graphemes', 21)}` whole-glyph alphabet (`repeat_ge4 = 0.00525`, `S145` opener `G10 't' = 18.40%`), **`{n_t1}`** dictionary entries (`{t1_px_n}` prefixes, `{t1_sx_n}` suffixes, `{t1_pt_n}` particles, `{t1_st_n}` stems) from 5,000-permutation length-matched BH FDR `q < 0.05`, **bidirectional** operational-vs-nominal affix split (`17/21` initial directions replicate in `corpus_v3` `diagram_label`), **`{sum(sig_oc.values())}`** object-class enrichments on `botanical_tag` (`q = 0.012–0.0216`), **`{len(verified_edges)}`** verified cross-section hyperlinks ({v_str}), and the honest Exp 4 reversal showing starred recipes contain *fewer* rare botanical stems per 40 words than botanical monographs (`2.96 vs 4.31, q = 0.0060`).")
    lines.append(f"- **Distributional locks (`[T2]`):** **`{n_t2}`** dictionary entries showing strong empirical genre skew or positional locks without direct visual-anchor FDR significance.")
    lines.append(f"- **Unpinned without external reference (`[T3]`):** Spoken phonetic values, natural-language lexical meanings of **`{n_t3}`** Tier-3 entries, botanical species identifications, and **`{sum((bv.get('n_sig_fdr_by_family') or {}).values())}`** FDR-significant botanical visual-trait correlations.")
    lines.append("- **Honest Upstream Visual-Audit Caveats (`verifier-v3a`):** In the 100-crop stratified label gallery (`labels_gallery_100.png`), `~91–92/100` crops are genuine handwritten ink words (~8 residual faint lines/stars/arcs). On `S163` (`40` boxes), `~36–37` are genuine words (2 root lines + 1 red jar base + 1 borderline); on `S128` (`27` boxes), `~22–23` are genuine words (face/stars/drawing residual). Wheel `<=2`-char collapse fell from `65.3%` to `33.6%` after upright orientation search.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4 Crisp PIL Plates (zero overlap, clean editorial layout)
# ---------------------------------------------------------------------------

def _canvas(w: int, h: int, bg: tuple[int, int, int] = (247, 243, 234)) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (w, h), bg)
    return img, ImageDraw.Draw(img)


def _draw_header(draw: ImageDraw.ImageDraw, w: int, title: str, subtitle: str) -> int:
    draw.rectangle([0, 0, w, 98], fill=(28, 36, 48))
    draw.text((34, 18), title, fill=(247, 243, 234), font=load_font("serif", 28, bold=True))
    draw.text((34, 58), subtitle, fill=(195, 210, 224), font=load_font("sans", 15))
    return 116


def _tier_color(tier: str) -> tuple[int, int, int]:
    t = normalize_tier(tier)
    if t == "T1":
        return (22, 128, 72)
    if t == "T2":
        return (35, 92, 168)
    return (148, 102, 34)


def _safe_thumb(scan_path: Path, max_w: int, max_h: int) -> Image.Image | None:
    if not scan_path.exists():
        return None
    try:
        im = Image.open(scan_path).convert("RGB")
        im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        return im
    except OSError:
        return None


def _draw_wrapped(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font: Any, fill: tuple[int, int, int], max_w: int, line_h: int, max_lines: int = 3) -> int:
    words = text.split()
    if not words:
        return xy[1]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = cur + " " + w
        bb = draw.textbbox((0, 0), cand, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    lines.append(cur)
    y = xy[1]
    for ln in lines[:max_lines]:
        draw.text((xy[0], y), ln, fill=fill, font=font)
        y += line_h
    return y


def _fit_text(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int) -> str:
    s = str(text)
    if draw.textbbox((0, 0), s, font=font)[2] <= max_w:
        return s
    words = s.split()
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textbbox((0, 0), cand, font=font)[2] <= max_w:
            cur = cand
        else:
            break
    return cur.rstrip(" ,;:-/·+") if cur else s


def render_cheat_sheet_plate(out_path: Path, glyph_catalog: dict[str, Any], lex: dict[str, Any]) -> None:
    W, H = 1600, 1080
    img, draw = _canvas(W, H)
    y = _draw_header(
        draw, W,
        "Viterbi v3 Practitioner's Cheat-Sheet (Frozen K=21)",
        f"Deterministic Alphabet | Tier Counts: T1={lex['tier_counts']['T1']} (BH FDR q<0.05) | T2={lex['tier_counts']['T2']} | T3={lex['tier_counts']['T3']} | 6 Operational Phrase Chunks",
    )

    f_h = load_font("sans", 18, bold=True)
    f_b = load_font("sans", 13)
    f_m = load_font("mono", 14, bold=True)
    f_s = load_font("sans", 12)

    # Left panel: All 21 graphemes
    draw.rounded_rectangle([30, y, 760, H - 34], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((52, y + 18), "1. Frozen K=21 Whole-Glyph & Ligature Inventory", fill=(28, 36, 48), font=f_h)
    gy = y + 54
    for g in glyph_catalog.get("graphemes", [])[:21]:
        sym = str(g.get("symbol", "?"))
        gid = str(g.get("gid", ""))
        role = "vowel" if g.get("is_vowel") else "consonant"
        cnt = g.get("count", "")
        fpct = fmt_num(g.get("freq_pct"), 1)
        arch = str(g.get("archetype", "prototype"))
        col = (35, 92, 168) if role == "vowel" else (84, 72, 58)
        draw.rounded_rectangle([50, gy, 92, gy + 28], radius=5, fill=col)
        draw.text((64, gy + 5), sym, fill=(255, 255, 255), font=f_m)
        draw.text((104, gy + 6), f"{gid:<4} {role:<9} n={str(cnt):<6} ({fpct:>4}%)  {arch}", fill=(42, 46, 52), font=f_s)
        gy += 39

    # Right top panel: Stratified Top Tier-1 BH FDR q<0.05 morphemes (prefixes, suffixes, particles, stems)
    draw.rounded_rectangle([790, y, W - 30, y + 510], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((812, y + 18), "2. Representative Tier-1 Morphemes (BH FDR q<0.05)", fill=(28, 36, 48), font=f_h)
    t1_all = [e for e in lex["all_entries"] if e["tier_norm"] == "T1"]
    t1_by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in t1_all:
        t1_by_cat[str(e.get("category", ""))].append(e)
    for k in t1_by_cat:
        t1_by_cat[k].sort(key=lambda e: (float(best_evidence_dict(e).get("q", 1.0) or 1.0), e.get("form", "")))
    picked_t1: list[dict[str, Any]] = []
    for cat, lim in (("prefixes", 4), ("suffixes", 4), ("particles", 3), ("top_350_stems", 3)):
        picked_t1.extend(t1_by_cat.get(cat, [])[:lim])
    ey = y + 56
    for e in picked_t1[:13]:
        draw.rounded_rectangle([812, ey, 856, ey + 24], radius=4, fill=_tier_color("T1"))
        draw.text((821, ey + 4), "[T1]", fill=(255, 255, 255), font=load_font("mono", 11, bold=True))
        ev = best_evidence_dict(e)
        cat = str(e.get("category", "")).replace("top_350_", "")
        form = str(e.get("form", ""))
        gloss = _short_gloss(e, cat)
        draw.text((870, ey + 4), cat, fill=(84, 82, 76), font=f_s)
        draw.text((962, ey + 3), form, fill=(24, 34, 46), font=f_m)
        draw.text((1034, ey + 4), _fit_text(draw, gloss, f_b, 230), fill=(36, 40, 46), font=f_b)
        draw.text((1280, ey + 4), f"q={fmt_q(ev.get('q'))}", fill=(22, 112, 62), font=f_s)
        draw.text((1400, ey + 4), f"n={ev.get('n', '—')}", fill=(84, 82, 76), font=f_s)
        ey += 33
    if not picked_t1:
        draw.text((812, ey + 8), "No dictionary entries reached Tier 1 (BH FDR q < 0.05) in this run.", fill=(110, 96, 80), font=f_b)

    # Right bottom panel: 6 Operational Phrase Chunks
    py = y + 534
    draw.rounded_rectangle([790, py, W - 30, H - 34], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((812, py + 18), "3. Six Operational Phrase Chunks", fill=(28, 36, 48), font=f_h)
    chunk_specs = [
        (CHUNK_HEADER, "Opening line / paragraph topic anchor"),
        (CHUNK_ACTION, "Action prefix [T1] + stem + aspect/state suffix"),
        (CHUNK_RELATIONAL, "Relational / container marker + entity"),
        (CHUNK_CONNECTOR, "Clause-interior connector particle"),
        (CHUNK_CLOSER, "Line-final or terminal state closer"),
        (CHUNK_CITATION, "Static diagram / jar / root / wheel label"),
    ]
    cy = py + 56
    for tag, desc in chunk_specs:
        draw.text((812, cy), tag, fill=(28, 72, 128), font=load_font("mono", 13, bold=True))
        draw.text((812, cy + 20), desc, fill=(65, 68, 74), font=f_s)
        cy += 50

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def render_jar_recipe_plate(out_path: Path, card: dict[str, Any], manifest_by_scan: dict[str, dict[str, Any]]) -> None:
    W, H = 1600, 990
    img, draw = _canvas(W, H)
    y = _draw_header(
        draw, W,
        f"Jar-and-Root Catalog Card — {card['card_id']}: {card['folio']} ({card['scan_id']})",
        f"{card['apparatus_profile']['n_labels']} harvested labels (~36-37 genuine on S163) | {card['n_fdr_cross_references']} T1-FDR + {card['n_cross_references'] - card['n_fdr_cross_references']} near-threshold links",
    )

    f_h = load_font("sans", 18, bold=True)
    f_m = load_font("mono", 12, bold=True)
    f_s = load_font("sans", 12)

    draw.rounded_rectangle([30, y, 660, y + 360], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    thumb = _safe_thumb(Path(manifest_by_scan.get(card["scan_id"], {}).get("image_path", "")), 600, 324)
    if thumb:
        img.paste(thumb, (48 + (600 - thumb.width) // 2, y + 18 + (324 - thumb.height) // 2))

    draw.rounded_rectangle([690, y, W - 30, y + 360], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((712, y + 16), "Paired Jar / Root / Leaf Labels (labels_v3.json)", fill=(28, 36, 48), font=f_h)
    ly = y + 52
    for r in card["paired_labels"][:10]:
        col = _tier_color(r["tier"])
        draw.rounded_rectangle([710, ly, 752, ly + 22], radius=4, fill=col)
        draw.text((718, ly + 3), r["tier_badge"], fill=(255, 255, 255), font=load_font("mono", 11, bold=True))
        draw.text((764, ly + 3), r["object_role"], fill=(72, 70, 64), font=f_s)
        draw.text((905, ly + 3), _fit_text(draw, r["text"], f_m, 110), fill=(24, 34, 46), font=f_m)
        draw.text((1025, ly + 3), _fit_text(draw, r["reading"], f_s, W - 1070), fill=(36, 40, 46), font=f_s)
        ly += 29

    by = y + 382
    draw.rounded_rectangle([30, by, W - 30, H - 30], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((52, by + 16), "Clause-Chunked Interlinear Reading (Exact Component Tiers)", fill=(28, 36, 48), font=f_h)
    ry = by + 52
    draw.text((52, ry), "Line", fill=(90, 86, 78), font=f_m)
    draw.text((104, ry), "v3 Spelling", fill=(90, 86, 78), font=f_m)
    draw.text((310, ry), "Morpheme", fill=(90, 86, 78), font=f_m)
    draw.text((505, ry), "Operational Slot", fill=(90, 86, 78), font=f_m)
    draw.text((870, ry), "Component-Tagged Functional Reading", fill=(90, 86, 78), font=f_m)
    ry += 26
    for row in card["interlinear_rows"][:10]:
        col = _tier_color(row["tier"])
        draw.text((52, ry), f"L{row['line_idx']:<2}", fill=(60, 60, 64), font=f_m)
        draw.text((104, ry), _fit_text(draw, row["v3_spelling"], f_m, 196), fill=(24, 34, 46), font=f_m)
        draw.text((310, ry), _fit_text(draw, row["morpheme_breakdown"], f_s, 184), fill=(72, 66, 58), font=f_s)
        draw.text((505, ry), _fit_text(draw, row["chunk_type"], f_s, 350), fill=(32, 82, 132), font=f_s)
        draw.text((870, ry), _fit_text(draw, row["grounded_reading"], f_s, W - 915), fill=col, font=f_s)
        ry += 29

    _draw_wrapped(draw, (52, H - 80), card["synthesis"]["proven_mechanics_t1_t2"], f_s, (58, 60, 64), W - 104, 18, max_lines=2)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def render_conduit_state_plate(out_path: Path, card: dict[str, Any], manifest_by_scan: dict[str, dict[str, Any]]) -> None:
    W, H = 1600, 990
    img, draw = _canvas(W, H)
    y = _draw_header(
        draw, W,
        f"Conduit State-Machine Card — {card['card_id']}: {card['folio']} ({card['scan_id']})",
        f"{len(card['entity_chains'])} tracked intra-paragraph chains | {card['apparatus_profile']['n_words']} v3 tokens | Action-prefix transitions",
    )

    f_h = load_font("sans", 18, bold=True)
    f_m = load_font("mono", 12, bold=True)
    f_s = load_font("sans", 12)

    draw.rounded_rectangle([30, y, 495, H - 30], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    thumb = _safe_thumb(Path(manifest_by_scan.get(card["scan_id"], {}).get("image_path", "")), 430, H - y - 96)
    if thumb:
        img.paste(thumb, (48 + (430 - thumb.width) // 2, y + 20 + (H - y - 96 - thumb.height) // 2))
    draw.text((48, H - 62), f"{card['scan_id']} · {card['folio']} · {card['apparatus_profile']['width']}×{card['apparatus_profile']['height']}px", fill=(102, 94, 82), font=f_s)

    draw.rounded_rectangle([525, y, W - 30, y + 400], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((548, y + 16), "Tracked Intra-Paragraph Entity State-Transition Chains", fill=(28, 36, 48), font=f_h)
    cy = y + 56
    for ch in card["entity_chains"][:6]:
        col = _tier_color(ch["tier"])
        draw.rounded_rectangle([546, cy, W - 54, cy + 46], radius=7, fill=(241, 237, 226), outline=col, width=2)
        draw.text((562, cy + 6), f"ENTITY {ch['stem']}  (x{ch['mentions']}, L{ch['line_range'][0]}-{ch['line_range'][1]})  [{ch['tier']}]", fill=col, font=f_m)
        draw.text((562, cy + 25), _fit_text(draw, ch["chain_text"], f_s, W - 635), fill=(32, 36, 42), font=f_s)
        cy += 55

    by = y + 422
    draw.rounded_rectangle([525, by, W - 30, H - 30], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((548, by + 16), "Interlinear Operational Clauses", fill=(28, 36, 48), font=f_h)
    ry = by + 54
    for row in card["interlinear_rows"][:10]:
        col = _tier_color(row["tier"])
        draw.text((548, ry), f"L{row['line_idx']:<2}", fill=(60, 60, 64), font=f_m)
        draw.text((594, ry), _fit_text(draw, row["v3_spelling"], f_m, 165), fill=(24, 34, 46), font=f_m)
        draw.text((768, ry), _fit_text(draw, row["chunk_type"], f_s, 305), fill=(32, 82, 132), font=f_s)
        draw.text((1082, ry), _fit_text(draw, row["grounded_reading"], f_s, W - 1128), fill=col, font=f_s)
        ry += 30

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def render_starred_prescription_plate(
    out_path: Path,
    main_card: dict[str, Any],
    s207_card: dict[str, Any] | None,
    manifest_by_scan: dict[str, dict[str, Any]],
) -> None:
    W, H = 1600, 990
    img, draw = _canvas(W, H)
    y = _draw_header(
        draw, W,
        f"Star-Indexed Prescription Card — {main_card['card_id']}: {main_card['folio']} ({main_card['scan_id']})",
        f"stars={main_card['apparatus_profile']['star_count']} | {main_card['apparatus_profile']['n_words']} v3 tokens | Exp 4 note: starred rare_bots df<=8 = 2.96 vs 4.31 bot (q=0.0060)",
    )

    f_h = load_font("sans", 18, bold=True)
    f_m = load_font("mono", 12, bold=True)
    f_s = load_font("sans", 12)

    draw.rounded_rectangle([30, y, 470, H - 30], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    thumb = _safe_thumb(Path(manifest_by_scan.get(main_card["scan_id"], {}).get("image_path", "")), 406, H - y - 96)
    if thumb:
        img.paste(thumb, (48 + (406 - thumb.width) // 2, y + 20 + (H - y - 96 - thumb.height) // 2))
    draw.text((48, H - 62), f"{main_card['scan_id']} · {main_card['folio']} · {main_card['apparatus_profile']['width']}×{main_card['apparatus_profile']['height']}px", fill=(102, 94, 82), font=f_s)

    draw.rounded_rectangle([500, y, W - 30, y + 210], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((522, y + 16), "Cross-Referenced Folios (FDR q<0.05 vs Near-Threshold q<0.15)", fill=(28, 36, 48), font=f_h)
    xy = y + 54
    for grp, elist in list(main_card["cross_references"].items())[:4]:
        refs = ", ".join(f"{e['scan_id']}({e['folio']}, q={fmt_q(e['q'])}, {'T1' if e['sig_fdr'] else 'near'})" for e in elist[:4])
        draw.text((522, xy), _fit_text(draw, f"{grp}: {refs}", f_s, W - 570), fill=(40, 48, 56), font=f_s)
        xy += 32
    if not main_card["cross_references"]:
        draw.text((522, xy), "No cross-folio links reached q < 0.15 on this folio (Exp 4 shows denser core vocabulary reuse).", fill=(110, 102, 90), font=f_s)

    my = y + 232
    draw.rounded_rectangle([500, my, W - 30, my + 375], radius=10, fill=(255, 253, 248), outline=(212, 202, 184), width=2)
    draw.text((522, my + 16), "Clause-Chunked Prescription Lines (Exact Component Tiers)", fill=(28, 36, 48), font=f_h)
    ry = my + 54
    for row in main_card["interlinear_rows"][:10]:
        col = _tier_color(row["tier"])
        draw.text((522, ry), f"L{row['line_idx']:<2}", fill=(60, 60, 64), font=f_m)
        draw.text((568, ry), _fit_text(draw, row["v3_spelling"], f_m, 165), fill=(24, 34, 46), font=f_m)
        draw.text((742, ry), _fit_text(draw, row["chunk_type"], f_s, 300), fill=(32, 82, 132), font=f_s)
        draw.text((1050, ry), _fit_text(draw, row["grounded_reading"], f_s, W - 1096), fill=col, font=f_s)
        ry += 30

    sy = my + 397
    draw.rounded_rectangle([500, sy, W - 30, H - 30], radius=10, fill=(241, 237, 226), outline=(148, 102, 34), width=2)
    if s207_card:
        draw.text((522, sy + 16), f"Internal '+'-Formula Forensic Callout — {s207_card['folio']} ({s207_card['scan_id']})", fill=(98, 62, 18), font=f_h)
        _draw_wrapped(draw, (522, sy + 52), s207_card["synthesis"]["proven_mechanics_t1_t2"], f_s, (46, 42, 38), W - 570, 20, max_lines=5)
    else:
        draw.text((522, sy + 16), "Epistemic Note", fill=(98, 62, 18), font=f_h)
        _draw_wrapped(draw, (522, sy + 52), main_card["synthesis"]["epistemic_note"], f_s, (46, 42, 38), W - 570, 20, max_lines=5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


# ---------------------------------------------------------------------------
# End-to-End Pipeline Runner
# ---------------------------------------------------------------------------

def run_pipeline() -> dict[str, Any]:
    required = [
        MANIFEST_PATH,
        CODICOLOGY_PATH,
        GLYPH_CATALOG_PATH,
        CORPUS_V3_PATH,
        LABELS_V3_PATH,
        SEMANTICS_V3_PATH,
        CROSS_INDEX_PATH,
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required upstream files: {missing}")

    manifest = load_json(MANIFEST_PATH)
    codicology = load_json(CODICOLOGY_PATH)
    chronometry = load_json(CHRONOMETRY_PATH) if CHRONOMETRY_PATH.exists() else {}
    phase2_sem = load_json(PHASE2_SEMANTICS_PATH) if PHASE2_SEMANTICS_PATH.exists() else {}
    glyph_catalog = load_json(GLYPH_CATALOG_PATH)
    corpus = load_json(CORPUS_V3_PATH)
    labels_data = load_json(LABELS_V3_PATH)
    semantics = load_json(SEMANTICS_V3_PATH)
    cross_data = load_json(CROSS_INDEX_PATH)

    manifest_by_scan = {s["scan_id"]: s for s in manifest.get("scans", []) if s.get("is_content")}
    cod_by_scan = {p["scan_id"]: p for p in codicology.get("per_scan", []) if isinstance(p, dict)}
    chron_raw = chronometry.get("per_page", {})
    chron_by_scan = (
        {p["scan_id"]: p for p in chron_raw if isinstance(p, dict) and p.get("scan_id")}
        if isinstance(chron_raw, list)
        else (chron_raw if isinstance(chron_raw, dict) else {})
    )
    s207_forensics = (phase2_sem.get("s207_and_wheel_center_forensics") or {}).get("s207")

    lex = build_lexicon_index(semantics)
    labels_by_scan = normalize_labels_by_scan(labels_data)
    verified_edges, near_edges, edges_by_scan = normalize_cross_edges(cross_data)

    known_stems: set[str] = set()
    for e in verified_edges + near_edges:
        for st in e.get("shared_stems") or []:
            known_stems.add(str(st))

    full_parsed, pages_clauses = parse_all_pages(
        manifest=manifest,
        codicology=codicology,
        corpus=corpus,
        labels_by_scan=labels_by_scan,
        lex=lex,
        known_stems=known_stems,
    )

    picked = select_25_card_scans(full_parsed, edges_by_scan, semantics, cross_data)
    cards = [
        build_card(
            card_idx=idx,
            sid=sid,
            genre=genre,
            page=full_parsed[sid],
            cod_page=cod_by_scan.get(sid, {}),
            chron_page=chron_by_scan.get(sid, {}),
            edges_by_scan=edges_by_scan,
            cod_by_scan=cod_by_scan,
            manifest_by_scan=manifest_by_scan,
            lex=lex,
            s207_forensics=s207_forensics if sid == INTERNAL_HYBRID_SID else None,
        )
        for idx, (sid, genre) in enumerate(picked, start=1)
    ]

    summary = {
        "n_pages_parsed": len(pages_clauses),
        "n_cards": len(cards),
        "genre_counts": dict(Counter(c["genre"] for c in cards)),
        "total_tokens": sum(p["n_words"] for p in pages_clauses.values()),
        "total_chunks": sum(p["n_chunks"] for p in pages_clauses.values()),
        "total_chains": sum(p["n_chains"] for p in pages_clauses.values()),
        "total_labels": sum(p["n_labels"] for p in pages_clauses.values()),
        "verified_fdr_cross_edges": len(verified_edges),
        "near_threshold_cross_edges": len(near_edges),
        "dictionary_tier_counts": lex["tier_counts"],
    }

    payload = {
        "metadata": {
            "phase": "Phase 3",
            "generator": "src/operational_translator.py",
            "tabula_rasa": True,
            "tier_policy": "Exact match to grounded_semantics_v3.json (zero promotions)",
            "catalog_k_graphemes": glyph_catalog.get("num_graphemes"),
        },
        "summary": summary,
        "cards": cards,
        "pages_clauses": pages_clauses,
    }
    atomic_write_json(OUTPUT_JSON_PATH, payload)

    guide_md = _render_guide_markdown(
        glyph_catalog=glyph_catalog,
        semantics=semantics,
        cross_data=cross_data,
        verified_edges=verified_edges,
        near_edges=near_edges,
        lex=lex,
        cards=cards,
        pages_clauses=pages_clauses,
    )
    atomic_write_text(OUTPUT_GUIDE_PATH, guide_md)

    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    render_cheat_sheet_plate(PLATES_DIR / "translator_cheat_sheet.png", glyph_catalog, lex)

    jar_card = next((c for c in cards if c["scan_id"] == "S163"), next((c for c in cards if c["genre"] == "miniature_grid_catalog"), cards[0]))
    render_jar_recipe_plate(PLATES_DIR / "translator_jar_recipe_card.png", jar_card, manifest_by_scan)

    conduit_card = next((c for c in cards if c["scan_id"] == "S145"), next((c for c in cards if c["genre"] == "conduit_figures"), cards[0]))
    render_conduit_state_plate(PLATES_DIR / "translator_conduit_state_machine.png", conduit_card, manifest_by_scan)

    star_card = next((c for c in cards if c["scan_id"] == "S199"), next((c for c in cards if c["genre"] == "dense_text_starred" and c["scan_id"] != INTERNAL_HYBRID_SID), cards[-1]))
    s207_card = next((c for c in cards if c["scan_id"] == INTERNAL_HYBRID_SID), None)
    render_starred_prescription_plate(PLATES_DIR / "translator_starred_prescription_card.png", star_card, s207_card, manifest_by_scan)

    return summary


if __name__ == "__main__":
    res = run_pipeline()
    print(json.dumps(res, indent=2))
