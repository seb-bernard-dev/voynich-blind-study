#!/usr/bin/env python3
"""Phase 19 Track #1 (`human-translator-v19`):
Public Human-Readable Illustrated Translations of The Voynich Manuscript (Beinecke MS 408).

Builds:
  1. public_edition/data/human_translations_18.json  (atomic .tmp + os.replace)
  2. public_edition/plates/v19_voynich_5section_human_reading_spread.png  (2640x2160 RGB)
  3. public_edition/plates/v19_starred_recipes_human_vs_guild_reading.png (2640x2240 RGB)
  4. VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md

STRICT TWO-CHAMBER & SCIENTIFIC HONESTY RULES:
  - Chamber 1 (Frozen Blind Proof Vault) is strictly READ-ONLY. Never modifies any file
    in atlas/, data/v3..v18/, FINDINGS.md, monograph/, FINAL_RESEARCH_PAPER_V18.*, or
    Phase 1-18 tests.
  - Chamber 2 (Phase 19 Public Edition) explicitly names The Voynich Manuscript
    (Beinecke MS 408) with proper archival attribution to Beinecke Rare Book and
    Manuscript Library, Yale University.
  - ZERO hallucinated or invented botanical species names.
  - ZERO cryptic internal computer codes (no BOT-Ib:S100, [THM:th-], herba_spec_XX, etc.)
    in human-readable Layer B or Layer C prose.
  - 100% exact numeric parity against Phases 14-18 JSONs.
  - Pure Python 3.13 + PIL + numpy + stdlib (no matplotlib, cv2, fitz, sklearn).

Run from workspace root:
    python3 -B src/build_human_translations_v19.py
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.reading_truth_harness_v16 import TruthHarnessEngine

# ---------------------------------------------------------------------------
# Paths, Constants & Archival Attribution
# ---------------------------------------------------------------------------

BEINECKE_CREDIT = (
    "Beinecke MS 408, courtesy of Beinecke Rare Book and Manuscript Library, "
    "Yale University"
)
BEINECKE_URL = (
    "https://beinecke.library.yale.edu/beinecke/collections/"
    "beinecke-cipher-voynich-manuscript"
)

PUB_DIR = ROOT / "public_edition"
PUB_DATA_DIR = PUB_DIR / "data"
PUB_PLATES_DIR = PUB_DIR / "plates"

OUT_JSON = PUB_DATA_DIR / "human_translations_18.json"
OUT_PLATE_5SEC = PUB_PLATES_DIR / "v19_voynich_5section_human_reading_spread.png"
OUT_PLATE_RECIPES = PUB_PLATES_DIR / "v19_starred_recipes_human_vs_guild_reading.png"
OUT_GUIDE_MD = ROOT / "VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md"

T1_TAG = "[T1 VERIFIED STRUCTURE — Zero Hallucination]"
T3_TAG = "[T3 CANDIDATE OVERLAY — Uncertainty Explicitly Bounded]"

# Museum Archival Parchment Palette
BG_VELLUM = (246, 241, 231)
CARD_BG = (253, 250, 244)
CARD_ALT = (241, 236, 224)
HEADER_BG = (24, 29, 36)
FOOTER_BG = (30, 34, 41)
INK_DARK = (24, 27, 32)
INK_MID = (64, 62, 56)
INK_MUTED = (112, 106, 96)
BORDER_SOFT = (204, 194, 176)
BORDER_MED = (156, 145, 126)

COL_HERBAL = (28, 106, 66)
COL_HERBAL_BG = (232, 245, 237)
COL_WHEEL = (168, 106, 18)
COL_WHEEL_BG = (252, 244, 224)
COL_BATH = (22, 104, 128)
COL_BATH_BG = (228, 243, 247)
COL_HUB = (96, 52, 134)
COL_HUB_BG = (243, 234, 248)
COL_PHARM = (158, 52, 36)
COL_PHARM_BG = (251, 235, 232)
COL_RECIPE_T1 = (24, 96, 62)
COL_RECIPE_T1_BG = (237, 246, 240)
COL_RECIPE_T3 = (156, 86, 16)
COL_RECIPE_T3_BG = (253, 245, 229)
COL_RED_STAR = (178, 36, 34)
COL_OCHRE_STAR = (188, 132, 22)
COL_BARRIER_RED = (176, 36, 36)

# Cryptic internal code tokens forbidden in human prose
FORBIDDEN_PROSE_PATTERNS: tuple[str, ...] = (
    "BOT-Ia:",
    "BOT-Ib:",
    "[THM:",
    "[VERB:",
    "[INIT:",
    "[PHARM:",
    "[SPH:",
    "[JAR:",
    "[ORGAN:",
    "OP_VERB",
    "THERMAL_OP",
    "QUANT_CADENCE_MOD",
    "VESSEL_PREP",
    "ASTRAL_TIMING",
    "BOTANICAL_SPECIMEN",
    "UNANCHORED_NOM",
    "herba_spec_",
    "herb-Ia-",
    "herb-Ib-",
    "L2A_",
    "L2B_",
    "[S0",
    "[S1",
    "[S2",
)

# Commonly hallucinated botanical species names strictly forbidden
FORBIDDEN_SPECIES_NAMES: tuple[str, ...] = (
    "sunflower",
    "helianthus",
    "coriander",
    "coriandrum",
    "borage",
    "borago",
    "castor",
    "ricinus",
    "cannabis",
    "hemp",
    "papaver",
    "poppy",
    "mandrake",
    "mandragora",
    "hellebore",
    "helleborus",
    "centaurea",
    "cornflower",
    "hypericum",
    "valerian",
    "rosemary",
    "lavender",
    "chamomile",
    "dandelion",
    "gentian",
    "thistle",
    "nettle",
    "yarrow",
    "wormwood",
    "artemisia",
    "ginger",
    "saffron",
    "fennel",
    "anise",
    "thyme",
    "oregano",
    "marigold",
    "calendula",
    "comfrey",
    "plantain",
    "burdock",
    "chicory",
    "madder",
    "woad",
)

CATEGORY_HUMAN_LABELS: dict[str, str] = {
    "G1_HYDRO_THERMAL_OPS": "Thermal & Bath Operations",
    "G2_FORMULA_OPENERS_VERBS": "Recipe Openers & Actions",
    "G3_VESSELS_AND_FORMS": "Apothecary Vessels & Forms",
    "G4_BOTANICAL_ORGANS": "Cut Plant Parts & Organs",
    "G5_CADENCE_DOSAGE_CLOSERS": "Dosage & Cadence Markers",
    "G6_ASTRAL_CALENDAR_TIMING": "Calendar & Timing Cycles",
    "G7_OPERATIVE_PREP_ACTIONS": "Compounding & Prep Verbs",
    "G8_BOTANICAL_SPECIMEN_SLOTS": "Unidentified Plant Species Slots",
}

STAGE_HUMAN_LABELS: dict[str, str] = {
    "OPEN": "Opening Trigger & Primary Citations",
    "THERMAL PROCESS": "Thermal Processing Stage",
    "REPEAT / DOSE": "Repeated Dosage & Action Cadence",
    "TIMING / CYCLE": "Calendar & Cycle Alignment",
    "COMPOUND / TRANSFER": "Compounding & Downstream Routing",
    "CLOSE": "Closing Cadence & Linkages",
}

# Verified visual descriptions strictly grounded in pixel measurements & visual inspection
# (ZERO invented botanical species names!)
VERIFIED_PLANT_PHRASES: dict[str, str] = {
    "S004": "the opening herbal treatise on Folio 1r",
    "S005": "the ochre-topped branched-taproot herb on Folio 1v",
    "S006": "the branching-stalk catalog herb on Folio 2r",
    "S007": "the broad-leaf operative herb on Folio 2v",
    "S008": "the catalog herb on Folio 3r",
    "S010": "the catalog herb on Folio 4r",
    "S014": "the serrated-leaf catalog herb on Folio 6r",
    "S017": "the catalog herb on Folio 7v",
    "S018": "the catalog herb on Folio 8r",
    "S019": "the branched-taproot catalog herb on Folio 8v",
    "S025": "the rust-flowered branching-stalk herb on Folio 11v",
    "S029": "the broad-leaf catalog herb on Folio 14v",
    "S030": "the catalog herb on Folio 15r",
    "S032": "the bulbous-rooted rust-spiked herb on Folio 16r",
    "S036": "the blue radial-flowered herb on Folio 18r",
    "S037": "the divided-leaf operative herb on Folio 18v",
    "S038": "the blue radial-flowered herb on Folio 19r",
    "S044": "the operative herb on Folio 22r",
    "S050": "the tall branching-stalk catalog herb on Folio 25r",
    "S052": "the catalog herb on Folio 26r",
    "S068": "the operative herb on Folio 34r",
    "S069": "the operative herb on Folio 34v",
    "S072": "the serrated-leaf catalog herb on Folio 36r",
    "S076": "the broad-leaf catalog herb on Folio 38r",
    "S078": "the blue-flowered taproot herb on Folio 39r",
    "S079": "the blue-flowered divided-leaf herb on Folio 39v",
    "S085": "the broad-leaf catalog herb on Folio 42v",
    "S086": "the operative herb on Folio 43r",
    "S096": "the operative herb on Folio 48r",
    "S098": "the tall branching-stalk herb on Folio 49r",
    "S100": "the blue-flowered branching herb on Folio 50r",
    "S101": "the blue-flowered broad-leaf herb on Folio 50v",
    "S110": "the operative herb on Folio 55r",
    "S116": "the catalog herb on Folio 58r",
}

VERIFIED_SPHERE_NAMES: dict[str, str] = {
    "R1": "Northwest Sphere R1 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R2": "North Radial Sphere R2 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R3": "West Battlement Sphere R3 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R4": "West-Central Sphere R4 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R5": "Central Hub Sphere R5 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R6": "East Sphere R6 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R7": "Southwest Sphere R7 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R8": "South Radial Sphere R8 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
    "R9": "Southeast Citadel Sphere R9 of the Nine-Sphere Rosettes map on Foldout 85v–86r",
}

# ---------------------------------------------------------------------------
# Upstream Data Loading & Human-Readable Reference Formatting
# ---------------------------------------------------------------------------


def _load_json(rel_path: str) -> Any:
    with open(ROOT / rel_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_upstream_sources() -> dict[str, Any]:
    return {
        "formulary": _load_json("data/v14/formulary_324.json"),
        "botanical": _load_json("data/v14/botanical_bridge.json"),
        "balneo": _load_json("data/v15/balneo_decoded.json"),
        "labels": _load_json("data/v15/label_ontology.json"),
        "wct": _load_json("data/v16/whole_codex_translation.json"),
        "marginalia": _load_json("data/v17/marginalia_ink_forensics.json"),
        "vdict": _load_json("data/v18/vernacular_dictionary_300.json"),
        "quire8": _load_json("data/v18/quire8_identifiability.json"),
        "scales": _load_json("data/v12/scales_thread.json"),
        "archival": _load_json("data/v7/archival_dossier.json"),
        "corpus_v4": _load_json("data/v4/corpus_v4.json"),
    }


def humanize_ref(ref: dict[str, Any]) -> tuple[str, str]:
    """Return (natural_english_phrase, short_caption) for an inline folio reference."""
    sc = ref["scan_id"]
    fol = ref["folio"]
    dom = ref["domain"]
    lbl = ref.get("label", "")

    if dom in ("BOT-Ia", "BOT-Ib"):
        phrase = VERIFIED_PLANT_PHRASES.get(
            sc,
            f"the {'operative' if dom == 'BOT-Ib' else 'catalog'} herb on Folio {fol}",
        )
        short = f"Folio {fol} Herb"
        return phrase, short

    if dom == "JAR":
        if sc == "S163":
            return "the tall apothecary jar spread on Folio 88v–89r", "88v–89r Jars"
        if sc == "S176":
            return "the lathe-turned apothecary jars on Folio 99r", "99r Jars"
        if sc == "S179":
            return "the tall apothecary jar spread on Folio 100v–101r", "100v–101r Jars"
        return f"the apothecary jar page on Folio {fol}", f"{fol} Jars"

    if dom == "ORGAN":
        if sc == "S163":
            return "the cut-root spread on Folio 88v–89r", "88v–89r Roots"
        if sc in ("S180", "S181"):
            return "the cut-root apothecary spread on Folio 101v", "101v Roots"
        return f"the cut-root rows on Folio {fol}", f"{fol} Roots"

    if dom == "PHARM":
        if sc == "S163":
            return "the pharmaceutical jar-and-root foldout on Folio 88v–89r", "88v–89r Pharm."
        return f"the pharmaceutical spread on Folio {fol}", f"{fol} Pharm."

    if dom == "SPH":
        m = re.search(r"R(\d)", lbl)
        if m:
            rkey = f"R{m.group(1)}"
            return VERIFIED_SPHERE_NAMES.get(
                rkey, f"Sphere {rkey} of Foldout 85v–86r"
            ), f"85v–86r {rkey}"
        return "the Nine-Sphere Rosettes map on Foldout 85v–86r", "85v–86r Map"

    if dom == "WHEEL":
        if sc == "S115":
            return "the concentric 4×17 key ring on Folio 57v", "57v Key Ring"
        if sc == "S120":
            return "the key-index column page on Folio 66r", "66r Key Col."
        if sc == "S127":
            return "the three-panel radial star-wheel foldout on Folio 69v–70r", "69v–70r Wheels"
        if sc == "S133":
            return "the Scales calendar wheel on Folio 72v", "72v Scales"
        return f"the astronomical wheel on Folio {fol}", f"{fol} Wheel"

    if dom == "BATH":
        if sc == "S136":
            return "the opening green-stream conduit bath on Folio 75r", "75r Bath"
        if sc == "S145":
            return "the green-pool immersion bath on Folio 79v", "79v Bath"
        if sc == "S155":
            return "the closing blue-conduit bath on Folio 84v", "84v Bath"
        if sc == "S140":
            return "the blue-conduit bathhouse page on Folio 77r", "77r Bath"
        if sc == "S144":
            return "the green-pool bathhouse page on Folio 79r", "79r Bath"
        return f"the bathhouse conduit page on Folio {fol}", f"{fol} Bath"

    if dom == "RECIPE":
        m = re.search(r"(CR\d+)", lbl)
        rid = m.group(1) if m else "a starred recipe"
        return f"starred recipe {rid} on Folio {fol}", f"{rid} ({fol})"

    return f"Folio {fol}", f"Folio {fol}"


def domain_to_human(dom: str) -> str:
    return {
        "BOT-Ia": "Herbal Catalog (Book Ia)",
        "BOT-Ib": "Operative Herbal (Book Ib)",
        "JAR": "Apothecary Jar",
        "ORGAN": "Cut Botanical Root / Organ",
        "PHARM": "Pharmaceutical Spread",
        "SPH": "Nine-Sphere Rosettes Map",
        "WHEEL": "Astronomical / Calendar Wheel",
        "BATH": "Bathhouse Conduit",
        "RECIPE": "Quire-20 Starred Recipe",
    }.get(dom, "Manuscript Folio")


def join_human_list(items: list[str]) -> str:
    # Preserve order and deduplicate
    seen: set[str] = set()
    uniq: list[str] = []
    for x in items:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    if not uniq:
        return ""
    if len(uniq) == 1:
        return uniq[0]
    if len(uniq) == 2:
        return f"{uniq[0]} and {uniq[1]}"
    return ", ".join(uniq[:-1]) + f", and {uniq[-1]}"


def convert_wct_step_to_human(
    step: dict[str, Any],
    context_kind: str,
    own_folio: str,
) -> dict[str, Any]:
    """Translate a Phase 16 structural step cleanly into fluent natural English
    with ZERO internal computer codes and ZERO invented species names."""
    stage = step["stage"]
    raw_plain = step["plain_step"]
    refs = step.get("inline_refs", [])
    ref_phrases = [humanize_ref(r)[0] for r in refs]
    joined = join_human_list(ref_phrases)

    # Extract verified quantitative cues from the exact Phase 16 step text
    m_qo = re.search(r"-qo\s*[×x](\d+)", raw_plain)
    m_thm = re.search(r"(?:thermal|th-/t-core|phase)\s*(?:\(|)[×x](\d+)", raw_plain)
    m_rep = re.search(r"\([×x](\d+)\)", raw_plain)
    m_unanc = re.search(r"(\d+(?:/\d+)?)\s+unanchored local roots", raw_plain)
    has_qo = ("-qo" in raw_plain)
    has_thm = ("thermal" in raw_plain.lower() or "th-/t-core" in raw_plain.lower() or "th-" in raw_plain)

    n_qo = int(m_qo.group(1)) if m_qo else (1 if has_qo else 0)
    n_thm = int(m_thm.group(1)) if m_thm else (1 if has_thm else 0)
    n_rep = int(m_rep.group(1)) if (stage == "REPEAT / DOSE" and m_rep) else 0

    if stage == "OPEN":
        subject = {
            "herbal": "Open the herbal entry on its clause-opening trigger",
            "wheel": "Open the astronomical-wheel commentary on its clause-opening trigger",
            "bath": "Open the bathhouse-conduit passage on its clause-opening trigger",
            "rosettes": "Open the Nine-Sphere Rosettes routing block on its clause-opening trigger",
            "keyframe": "Open the key-indexed commentary on its clause-opening trigger",
            "pharmacy": "Open the pharmaceutical compounding entry on its clause-opening trigger",
            "recipe": "Open this starred recipe on its clause-opening trigger",
        }.get(context_kind, "Open the passage on its clause-opening trigger")

        if joined:
            if n_qo > 1:
                sent = (
                    f"{subject}, cross-linking {joined} across {n_qo} active "
                    f"action steps under a thermal modifier."
                )
            elif n_qo == 1:
                sent = (
                    f"{subject}, cross-linking {joined} with an active thermal "
                    f"operation."
                )
            elif n_thm > 1:
                sent = (
                    f"{subject}, linking {joined} under {n_thm} opening thermal "
                    f"markers."
                )
            else:
                sent = f"{subject}, linking {joined}."
        else:
            if n_thm > 1:
                sent = (
                    f"{subject}, indexing the nine-sphere layout under {n_thm} "
                    f"opening thermal markers."
                )
            else:
                sent = f"{subject}, framing the section's structural layout."
        if m_unanc:
            sent += (
                f" ({m_unanc.group(1)} local stems remain unanchored outside the "
                f"cross-section bridge.)"
            )

    elif stage == "REPEAT / DOSE":
        rep_phrase = (
            f"Execute a {n_rep}-fold repeated dosage or action cadence"
            if n_rep > 1
            else "Repeat the dosage or action cadence"
        )
        driver = (
            "under an active heated operation"
            if (has_qo and has_thm)
            else ("with an active operational verb" if has_qo else (
                "with a thermal modifier" if has_thm else "in rhythmic sequence"
            ))
        )
        if joined:
            sent = f"{rep_phrase} {driver}, cross-referencing {joined}."
        else:
            sent = f"{rep_phrase} {driver}."
        if m_unanc:
            sent += f" ({m_unanc.group(1)} local stems remain unanchored.)"

    elif stage == "THERMAL PROCESS":
        if n_qo > 1 and n_thm > 1:
            sent = (
                f"Carry out a sustained heated sequence ({n_qo} active action "
                f"verbs and {n_thm} thermal markers) combining {joined}."
            )
        elif n_qo == 1 and n_thm > 1:
            sent = (
                f"Run a heat-driven action step ({n_thm} thermal markers) "
                f"combining {joined}."
            )
        elif n_thm > 1:
            sent = (
                f"Apply {n_thm} thermal processing markers while joining {joined}."
            )
        else:
            sent = f"Apply thermal processing while combining {joined}."

    elif stage == "TIMING / CYCLE":
        if "Downstream Timing" in raw_plain:
            m_lab = re.search(r"carries (\d+) clean isolated", raw_plain)
            m_ring = re.search(r"\((\d+) inner, (\d+) outer ring\)", raw_plain)
            if m_lab and m_ring:
                sent = (
                    f"This calendar wheel bears {m_lab.group(1)} isolated ring "
                    f"labels ({m_ring.group(1)} inner and {m_ring.group(2)} outer) "
                    f"whose stems feed directly into downstream Quire-20 starred "
                    f"recipes such as {joined}."
                )
            elif m_lab:
                sent = (
                    f"This wheel bears {m_lab.group(1)} isolated ring labels "
                    f"whose vocabulary feeds directly into downstream starred "
                    f"recipes such as {joined}."
                )
            else:
                sent = (
                    f"The folio's running commentary feeds directly into "
                    f"downstream starred recipes including {joined}."
                )
        elif joined:
            thm_tail = f" under {n_thm} thermal marker" + ("s" if n_thm != 1 else "") if n_thm else ""
            sent = f"Align the procedural timing cycle with {joined}{thm_tail}."
        else:
            sent = "Mark an internal calendar-timing clause governing the cycle."
        if m_unanc:
            sent += f" ({m_unanc.group(1)} local stems remain unanchored.)"

    elif stage == "COMPOUND / TRANSFER":
        if "Downstream Formulary Routing" in raw_plain:
            m_tot = re.search(r"(\d+) linked total", raw_plain)
            tot_str = f" ({m_tot.group(1)} linked recipes in the codex index)" if m_tot else ""
            sent = (
                f"Downstream supply routing: this folio's cross-section stems "
                f"carry forward directly into {joined}{tot_str}."
            )
        elif "Apothecary Inventory" in raw_plain:
            m_inv = re.search(
                r"(\d+) clean Tall-Jar labels and (\d+) Cut-Organ labels", raw_plain
            )
            m_sup = re.search(r"(\d+) linked", raw_plain)
            if m_inv:
                sup_str = f" ({m_sup.group(1)} linked recipes total)" if m_sup else ""
                sent = (
                    f"Apothecary supply routing: {m_inv.group(1)} isolated "
                    f"tall-jar labels and {m_inv.group(2)} isolated cut-root "
                    f"labels on Folio {own_folio} feed straight into Quire-20 "
                    f"starred recipes including {joined}{sup_str}."
                )
            else:
                sent = f"Compound and route the vessel preparation into {joined}."
        else:
            sent = (
                f"Compound and transfer the vessel preparation under thermal "
                f"control, linking {joined}."
            )

    else:  # CLOSE
        if "Hydraulic Conduit Link" in raw_plain:
            m_par = re.search(r"(\d+) decoded paragraphs", raw_plain)
            par_str = f" across {m_par.group(1)} structured paragraphs" if m_par else ""
            sent = (
                f"Downstream formulary link: this folio's operational vocabulary"
                f"{par_str} carries directly into Quire-20 starred recipes "
                f"including {joined}."
            )
        elif has_qo and n_thm > 1:
            sent = (
                f"Bring the heated operational sequence to a close ({n_thm} "
                f"thermal markers) while citing {joined}, ending on a formal "
                f"clause-closing cadence."
            )
        elif n_thm > 1:
            sent = (
                f"Finish the thermal phase ({n_thm} thermal markers) citing "
                f"{joined} at the end of the clause."
            )
        else:
            sent = f"Close the clause while citing {joined}."

    return {
        "step_num": step["step_num"],
        "stage_label": STAGE_HUMAN_LABELS.get(stage, stage.title()),
        "confidence_tag": "[T1 VERIFIED]",
        "human_sentence": sent,
        "cited_folios_human": [humanize_ref(r)[0] for r in refs],
    }


# ---------------------------------------------------------------------------
# Phase 18 Top-300 Guild Alignment Overlay & Fluent ~1500 Candidate Prose
# ---------------------------------------------------------------------------


def compute_guild_overlay_for_tokens(
    tokens: list[dict[str, Any]],
    wid_to_tr: dict[str, dict[str, Any]],
    d_by_stem: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Bit-exact Phase 18 Top-300 guild alignment calculation."""
    matched_hs: list[float] = []
    matched_entries: list[dict[str, Any]] = []
    term_counts: Counter[tuple[str, str, str, float]] = Counter()
    cat_counts: Counter[str] = Counter()

    for tok in tokens:
        st = tok["stem"]
        tr = wid_to_tr[tok["item_id"]]
        entry = d_by_stem.get(st)
        if entry is not None:
            h_bits = float(entry["equivocation_bits"])
            matched_hs.append(h_bits)
            cat_human = CATEGORY_HUMAN_LABELS.get(
                entry["top1_category"], entry["top1_category_short"]
            )
            cat_counts[cat_human] += 1
            term_counts[
                (
                    entry["top1_term_raw"],
                    entry["top1_gloss"],
                    cat_human,
                    h_bits,
                )
            ] += 1
            matched_entries.append(
                {
                    "raw_token": tr["raw"],
                    "stem": st,
                    "term_raw": entry["top1_term_raw"],
                    "gloss": entry["top1_gloss"],
                    "category_human": cat_human,
                    "equivocation_bits": round(h_bits, 4),
                    "is_species_slot": entry["top1_category"]
                    == "G8_BOTANICAL_SPECIMEN_SLOTS",
                }
            )

    n_words = len(tokens)
    n_matched = len(matched_hs)
    cov_pct = round(100.0 * n_matched / max(1, n_words), 1)
    mean_h = round(float(np.mean(matched_hs)), 4) if matched_hs else 0.0
    geom_syn = round(float(2.0 ** mean_h), 2) if matched_hs else 0.0

    top_terms = []
    for (term_raw, gloss, cat_h, h_b), cnt in term_counts.most_common(6):
        is_slot = term_raw.startswith("herba_spec_")
        if is_slot:
            slot_num = term_raw.replace("herba_spec_", "")
            disp_term = f"unidentified plant simple (slot #{slot_num})"
            disp_gloss = "exact botanical species locked behind 7.14-bit barrier"
        else:
            disp_term = term_raw
            disp_gloss = gloss
        top_terms.append(
            {
                "display_term": disp_term,
                "english_gloss": disp_gloss,
                "category_human": cat_h,
                "equivocation_bits": round(h_b, 2),
                "occurrences": cnt,
            }
        )

    return {
        "n_clean_words": n_words,
        "n_top300_matched": n_matched,
        "top300_coverage_pct": cov_pct,
        "mean_equivocation_bits": mean_h,
        "geom_mean_effective_synonyms": geom_syn,
        "top_matched_guild_terms": top_terms,
        "category_distribution": dict(cat_counts.most_common()),
        "ordered_matches": matched_entries,
    }


def make_honest_boundary_box(
    mean_h: float,
    geom_syn: float,
    n_matched: int,
    n_words: int,
    cov_pct: float,
    barrier_bits: float,
    context_note: str,
) -> str:
    return (
        f"Honest Scientific Boundary: {n_matched} of {n_words} clean words "
        f"({cov_pct:.1f}%) align to the Phase 18 Top-300 Northern Italian "
        f"apothecary guild lexicon with a mean synonym equivocation of "
        f"H = {mean_h:.2f} bits (~{geom_syn:.1f} statistically plausible "
        f"candidate equivalents per matched stem). {context_note} Operational "
        f"clause structure, action counts, and folio cross-references are "
        f"[T1] verified; individual ~1500 Latin/Volgare word glosses remain "
        f"[T3] experimental candidates, and exact botanical species names stay "
        f"locked behind the {barrier_bits:.2f}-bit Automorphism Barrier until "
        f"the excised 12-page Quire-8 key (Folios 59–64) or a contemporary "
        f"archival sister glossary is recovered."
    )


# ---------------------------------------------------------------------------
# Curated Vivid Natural-English Narratives & ~1500 Guild Candidate Readings
# (100% Grounded in Verified Phase 14-18 JSON Metrics — Zero Hallucination!)
# ---------------------------------------------------------------------------


def build_all_18_passages(src: dict[str, Any], eng: TruthHarnessEngine) -> list[dict[str, Any]]:
    wct_by_scan = {f["scan_id"]: f for f in src["wct"]["folios_205"]}
    wct_recipes = src["wct"]["recipes_324_steps"]
    form_by_rid = {r["recipe_id"]: r for r in src["formulary"]["recipes"]}
    bal_by_scan = {f["scan_id"]: f for f in src["balneo"]["folios"]}
    bot_by_scan = {p["scan_id"]: p for p in src["botanical"]["plants_48"]}
    vdict_flag = {r["recipe_id"]: r for r in src["vdict"]["flagship_6_recipes"]}
    d_by_stem = {e["stem"]: e for e in src["vdict"]["dictionary_300"]}

    marg_prim = src["marginalia"]["primary_sites"]
    marg_wheels = src["marginalia"]["wheel_sites"]
    q8_pa = src["quire8"]["part_a_quire8_key_frames"]
    q8_pb = src["quire8"]["part_b_shannon_identifiability"]
    barrier_bits = float(q8_pb["bootstrap_cis_10k"]["rare_act1_botanical_species"]["mean"])

    # Exact citation count for Folio 50r across 324 recipes
    s100_form_count = sum(
        1
        for r in src["formulary"]["recipes"]
        if any(
            "S100" in item
            for items in r["linked_sources"]["by_origin"].values()
            for item in items
        )
    )

    # Index body tokens by scan and recipe for exact Phase 18 parity
    toks_by_scan: dict[str, list[dict[str, Any]]] = defaultdict(list)
    toks_by_rid: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in eng.ds["body_tokens"]:
        toks_by_scan[t["scan_id"]].append(t)
        if t.get("recipe_id"):
            toks_by_rid[t["recipe_id"]].append(t)

    # Collect inline visual ingredients helper
    def collect_ingredients(steps: list[dict[str, Any]], max_items: int = 8) -> list[dict[str, str]]:
        seen: set[tuple[str, str]] = set()
        out: list[dict[str, str]] = []
        for st in steps:
            for r in st.get("inline_refs", []):
                key = (r["scan_id"], r["domain"])
                if key in seen:
                    continue
                seen.add(key)
                phrase, short = humanize_ref(r)
                out.append(
                    {
                        "scan_id": r["scan_id"],
                        "folio": r["folio"],
                        "human_label": phrase,
                        "short_caption": short,
                        "domain_human": domain_to_human(r["domain"]),
                        "mini_crop_path": f"atlas/assets/mini_crops/{r['scan_id']}.jpg",
                    }
                )
                if len(out) >= max_items:
                    return out
        return out

    # Helper to construct a folio passage (P01-P13)
    def make_folio_passage(
        pid: str,
        section_id: str,
        section_title: str,
        scan_id: str,
        title: str,
        context_kind: str,
        visual_desc: str,
        headline: str,
        narrative_t1: str,
        guild_reading_t3: str,
        forensic_highlights: list[str],
        boundary_note: str,
        extra_metrics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        wf = wct_by_scan[scan_id]
        steps_human = [
            convert_wct_step_to_human(st, context_kind, wf["folio"])
            for st in wf["steps"]
        ]
        ingredients = collect_ingredients(wf["steps"])
        ov = compute_guild_overlay_for_tokens(
            toks_by_scan[scan_id], eng.wid_to_tr, d_by_stem
        )
        m_feeds = re.search(r"(?:feeds|supplies|links to) (\d+) Act V recipes", wf["plain_overview"])
        n_downstream = int(m_feeds.group(1)) if m_feeds else len(wf["downstream_recipes"])

        # Count step-level repeats
        step_repeats = []
        for st in wf["steps"]:
            if st["stage"] == "REPEAT / DOSE":
                mr = re.search(r"\([×x](\d+)\)", st["plain_step"])
                if mr:
                    step_repeats.append(f"Step {st['step_num']}: ×{mr.group(1)}")

        metrics = {
            "n_clean_words": wf["n_clean_words"],
            "n_lines": wf["n_lines"],
            "n_clean_labels": wf["n_clean_labels"],
            "n_qo_verbs": wf["role_counts"]["OP_VERB"],
            "n_thermal_ops": wf["role_counts"]["THERMAL_OP"],
            "n_cadence_mods": wf["role_counts"]["QUANT_CADENCE_MOD"],
            "n_vessel_prep": wf["role_counts"]["VESSEL_PREP"],
            "n_astral_timing": wf["role_counts"]["ASTRAL_TIMING"],
            "n_botanical_refs": wf["role_counts"]["BOTANICAL_SPECIMEN"],
            "pct_t1_operator": wf["honesty_metrics"]["pct_t1_operator"],
            "pct_t1_cross_act": wf["honesty_metrics"]["pct_t1_cross_act"],
            "downstream_recipes_count": n_downstream,
            "step_repeat_cadences": step_repeats,
        }
        if extra_metrics:
            metrics.update(extra_metrics)

        return {
            "passage_id": pid,
            "passage_type": "folio",
            "section_id": section_id,
            "section_title": section_title,
            "title": title,
            "folio": wf["folio"],
            "scan_id": scan_id,
            "quire": wf["quire"],
            "hand": wf["hand"],
            "layer_a_facsimile_and_visuals": {
                "thumb_path": f"atlas/assets/thumbs/{scan_id}.jpg",
                "mini_crop_path": f"atlas/assets/mini_crops/{scan_id}.jpg",
                "full_scan_path": f"data/scans/{scan_id}.jpg",
                "visual_description": visual_desc,
                "inline_visual_ingredients": ingredients,
                "archival_credit": BEINECKE_CREDIT,
                "beinecke_url": BEINECKE_URL,
            },
            "layer_b_proven_operational_english": {
                "epistemic_tag": T1_TAG,
                "headline": headline,
                "narrative_translation": narrative_t1,
                "step_by_step": steps_human,
                "forensic_highlights": forensic_highlights,
                "exact_verified_metrics": metrics,
            },
            "layer_c_guild_candidate_reading": {
                "epistemic_tag": T3_TAG,
                "guild_reading_english": guild_reading_t3,
                "top_matched_guild_terms": ov["top_matched_guild_terms"],
                "uncertainty_metrics": {
                    "n_clean_words": ov["n_clean_words"],
                    "n_top300_matched": ov["n_top300_matched"],
                    "top300_coverage_pct": ov["top300_coverage_pct"],
                    "mean_equivocation_bits": ov["mean_equivocation_bits"],
                    "geom_mean_effective_synonyms": ov["geom_mean_effective_synonyms"],
                    "botanical_automorphism_barrier_bits": round(barrier_bits, 4),
                },
                "honest_scientific_boundary_box": make_honest_boundary_box(
                    ov["mean_equivocation_bits"],
                    ov["geom_mean_effective_synonyms"],
                    ov["n_top300_matched"],
                    ov["n_clean_words"],
                    ov["top300_coverage_pct"],
                    barrier_bits,
                    boundary_note,
                ),
            },
        }

    # Exact forensic numbers extracted directly from upstream JSONs
    dm_1r = marg_prim["1r_rmargin"]["dm_joint"]          # 4.6411
    dm_1r_ink = marg_prim["1r_rmargin"]["dm_ink"]        # 2.9909
    dm_1r_nib = marg_prim["1r_rmargin"]["dm_nib"]        # 3.7
    dm_66r_col = marg_prim["66r_left_col"]["dm_joint"]   # 2.7513
    dm_66r_bot = marg_prim["66r_bot_gloss"]["dm_joint"]  # 10.8179
    dm_72v = marg_wheels["W10_S133"]["dm_joint"]         # 13.0175
    dm_72v_ink = marg_wheels["W10_S133"]["dm_ink"]       # 12.5263

    z_57v = q8_pa["frame_57v_summary"]["perm_z_score"]   # 6.732
    in_57v_cnt = q8_pa["frame_66r_summary"]["tokens_in_57v_ring_count"]  # 33
    n_66r_col = q8_pa["frame_66r_summary"]["n_vertical_column_glyphs"]   # 34
    in_57v_pct = q8_pa["frame_66r_summary"]["tokens_in_57v_ring_pct"]    # 97.06

    scales_gl = src["scales"]["grammatical_role_lock"]
    scales_ratio = scales_gl["family_a_cross_station_grammatical_shift"][0]["ratio"]  # 10.52
    scales_q = scales_gl["family_a_cross_station_grammatical_shift"][0]["q_value"]    # 0.0032

    merlon_p = src["archival"]["evidence_classes"]["class_a_architecture"][
        "merlon_contour_forensics"
    ]["perm_diff_vs_flat_rectangular_p"]  # 0.013797
    merlon_n = src["archival"]["evidence_classes"]["class_a_architecture"][
        "merlon_contour_forensics"
    ]["n_bifid_swallowtail_merlons"]  # 4

    s159_test = [
        t
        for t in src["balneo"]["statistical_families"]["family_d_act3_to_act5_supply"]["tests"]
        if t["scan_id"] == "S159"
    ][0]
    s159_astral_ratio = round(
        s159_test["archetype_means"]["Astral-Timed Procedure"]
        / s159_test["archetype_means"]["Bath-Conduit Thermal Decoction"],
        2,
    )  # 2.12

    jar_tc_pct = src["labels"]["family_a_act4_jar_vs_organ"]["phase7_clean_replication"]["clean_raw_jar_tc_pct"]  # 81.82
    org_tc_pct = src["labels"]["family_a_act4_jar_vs_organ"]["phase7_clean_replication"]["clean_raw_organ_tc_pct"]  # 61.54

    s032_red_pct = round(100.0 * bot_by_scan["S032"]["morphology"]["flower_red_top"], 1)  # 19.1
    s136_green_pct = round(100.0 * bal_by_scan["S136"]["visual_features"]["green_pool_frac"], 1)  # 8.6
    s145_green_pct = round(100.0 * bal_by_scan["S145"]["visual_features"]["green_pool_frac"], 1)  # 7.0
    s155_blue_pct = round(100.0 * bal_by_scan["S155"]["visual_features"]["blue_pool_frac"], 1)  # 2.4

    passages: list[dict[str, Any]] = []

    # -----------------------------------------------------------------------
    # SECTION 1 — HERBAL SECTION (3 folios: 1r, 16r, 50r)
    # -----------------------------------------------------------------------
    passages.append(
        make_folio_passage(
            pid="P01",
            section_id="SEC1_HERBAL",
            section_title="Section I — Herbal Section",
            scan_id="S004",
            title="Folio 1r — Opening Herbal Monograph & Later Right-Margin Note",
            context_kind="herbal",
            visual_desc=(
                "The weathered opening text-only recto of Beinecke MS 408, arranged in "
                "four spacious Book Ia paragraphs with enlarged rubricated initials, "
                "faint green leaf show-through from the plant painted on Folio 1v, and "
                "a narrow vertical right-margin column indicated by Phase 17 spectral "
                "forensics to be a later, non-original hand."
            ),
            headline=(
                "A four-paragraph opening monograph (292 clean words) that introduces "
                "the manuscript's cross-section vocabulary linking herbs, calendar "
                "wheels, the Rosettes map, and apothecary jars — while forensic ink "
                "chronometry strips away its later right-margin addition."
            ),
            narrative_t1=(
                "The codex opens on Folio 1r with a broad, nominal-rich introductory "
                "monograph (292 clean words across 50 lines, containing only 2 active "
                "action verbs and 11 thermal markers, alongside 70 calendar-timing "
                "and 50 botanical terms). Its opening clause establishes cross-links "
                "to Central Hub Sphere R5 of the Nine-Sphere Rosettes map on Foldout "
                "85v–86r, the broad-leaf catalog herb on Folio 38r, and the astronomical "
                "wheel on Folio 67v. The middle paragraphs move through a 2-fold and "
                "then 3-fold cadence of repeated dosage modifiers referencing the "
                "Rosettes spheres (R6 and R8), the astronomical wheels on Folios 68r–68v, "
                "and the tall apothecary jars and cut roots on Folios 88v–89r, 89v, and "
                "101v. The closing paragraph completes a pair of heated operations tied "
                "to Folio 70v and Folio 88v–89r; overall, 61.0% of its stems recur across "
                "later sections, feeding 37 Quire-20 starred recipes and 5 pharmaceutical "
                "spreads."
            ),
            guild_reading_t3=(
                "Read through the ~1500 Northern Italian apothecary guild overlay, Folio "
                "1r reads as a prefatory treatise on timing and careful preparation: it "
                "repeatedly invokes an unidentified catalog herb (botanical slot #42) "
                "paired with calendar day-nodes (*dies*) and zodiacal emblem-nodes "
                "(*signum*), advising the practitioner to work thoroughly (*bene*) across "
                "timed intervals before compounding into jars."
            ),
            forensic_highlights=[
                f"Phase 17 Ink & Nib Forensics [T1]: Scan-level measurements of the narrow vertical right-margin column on Folio 1r indicate LATER non-original ink and nib (joint Mahalanobis distance DM = {dm_1r:.2f}, ink = {dm_1r_ink:.2f}, nib = {dm_1r_nib:.2f}; well outside the 95th-percentile same-hand envelope of 3.27).",
                "Cross-Section Bridge [T1]: 98.3% of tokens carry verified operational/structural markers and 61.0% share cross-section stems linking directly into 37 starred recipes.",
            ],
            boundary_note=(
                "Folio 1r's opening cross-section vocabulary and the later date of its "
                "right-margin column are directly measured on the scans."
            ),
            extra_metrics={
                "right_margin_dm_joint": round(dm_1r, 2),
                "right_margin_verdict": "[T1] LATER_NON_ORIGINAL_INK_NIB",
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P02",
            section_id="SEC1_HERBAL",
            section_title="Section I — Herbal Section",
            scan_id="S032",
            title="Folio 16r — Bulbous-Root Herb with Star-Shaped Leaves & Rust-Red Spikes",
            context_kind="herbal",
            visual_desc=(
                "A vivid Book Ia single-specimen herbal folio depicting a thick, spreading "
                "ochre rhizome/bulbous root base supporting slender stems, deeply divided "
                "star-like palmate green leaves, and clustered rust-red flower spikes "
                f"({s032_red_pct:.1f}% top rust-red floral pigment, zero blue wash), "
                "flanked by three tidy Book Ia text blocks at upper left."
            ),
            headline=(
                "A compact Book Ia bulbous-root plant entry (104 clean words, 10 action "
                "verbs, 22 thermal steps) that routes its thick-rooted specimen straight "
                "into apothecary jar spreads and 14 Quire-20 starred recipes."
            ),
            narrative_t1=(
                "This concise herbal entry (104 clean words across 26 lines) opens on a "
                "clause trigger with 3 active action steps under thermal control, linking "
                "the bulbous-rooted plant directly to the apothecary jars on Folios 89v "
                "and 95v and the branching-stalk herb on Folio 2r. The central body "
                "alternates repeated dosage cadences (a 3-fold and a 2-fold cycle) with a "
                "concentrated heated processing sequence (3 active verbs and 5 thermal "
                "markers) referencing the tall apothecary jar spreads on Folios 88v–89r, "
                "99v, 101v, and 102v alongside companion herbs on Folios 2v, 7v, and 58r. "
                "It finishes with a final 4-marker heated close tied to Folio 88v–89r, "
                "passing its stems downstream into 14 Quire-20 starred recipes."
            ),
            guild_reading_t3=(
                "In the ~1500 apothecary guild overlay, the Folio 16r entry reads as a "
                "pressing-and-gentle-warming monograph: press the root firmly (*stringe*) "
                "together with an unidentified catalog simple (slot #28), maintain a "
                "gentle heat (*lentus*) without extraneous admixture (*sine*), and store "
                "the extract in tall apothecary jars."
            ),
            forensic_highlights=[
                f"Pixel-Measured Plant Anatomy [T1]: Classified in Phase 14's 48-plant balanced cohort under Bulbous/Tuberous Root (B1) with {s032_red_pct:.1f}% rust-red top floral pigment and 0.0% blue wash — exemplifying Book Ia's warm-earth palette.",
                "Honest Botanical Null [T3]: Controlling for scribal dialect eliminates any within-scribe plant-shape-to-word clustering (p = 0.362), proving visual root shape alone cannot unlock the plant's historical Latin species name.",
            ],
            boundary_note=(
                "Although Folio 16r's thick ochre rhizome and rust-red spikes are "
                "physically unmistakable, we intentionally refrain from guessing a "
                "modern botanical species name."
            ),
            extra_metrics={
                "botanical_archetype": "B1_Bulbous_Tuberous_Root",
                "flower_red_top_pct": s032_red_pct,
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P03",
            section_id="SEC1_HERBAL",
            section_title="Section I — Herbal Section",
            scan_id="S100",
            title="Folio 50r — Blue-Flowered Branching Operative Herb (#1 Most Cited Plant)",
            context_kind="herbal",
            visual_desc=(
                "A striking Book Ib operative herbal page painted with a broad radial "
                "crown of blue-and-ochre petals encircling a small central face medallion, "
                "paired blue-centered scalloped green leaves on branching stems, and "
                "spreading ochre-brown roots beneath a ten-line heading block in Hand Q1."
            ),
            headline=(
                "The #1 most cited plant across the entire Voynich Manuscript — linked "
                f"into {s100_form_count} of 324 Quire-20 starred recipes (215 codex-index "
                "links) — packed with 15 action verbs and 30 thermal markers in just 105 words."
            ),
            narrative_t1=(
                "Unlike the quieter catalog entries of Book Ia, Folio 50r is an intensely "
                "operative Book Ib workhorse: in just 105 clean words (28 lines), it packs "
                "15 active action verbs and 30 thermal markers (100.0% grounded operational "
                "structure, 66.7% cross-section stems). Its opening clause launches 4 "
                "active heated actions tying this blue-flowered herb straight to the cut "
                "roots on Folios 88v–89r and 101v and the tall jars on Folio 99v. Two "
                "successive heated processing stages (4 action verbs with 5 thermal "
                "markers, then 4 action verbs with 9 thermal markers) route the herb "
                "through the apothecary jar spreads on Folios 88v–89r, 99v, and 100v–101r "
                "and straight into the blue-conduit bathhouse page on Folio 77r. After a "
                "2-fold dosage cadence linked to Folios 88v–89r, 101v, and 2v, it closes "
                "on a 5-marker thermal finish citing Folio 68r and feeds downstream into "
                f"{s100_form_count} starred recipes across Quire 20."
            ),
            guild_reading_t3=(
                "Under the ~1500 Northern Italian guild overlay, Folio 50r reads like a "
                "master decoction staple: drive the whole herb (*herba*) and pared "
                "bark-rind (*cortex*) repeatedly to peak heat (*aestus*, five occurrences) "
                "across a calendar quarter-arc (*quadrans*), preparing an active thermal "
                "base drawn upon by two-thirds of the closing recipe formulary."
            ),
            forensic_highlights=[
                f"Manuscript's #1 Cited Botanical Hub [T1]: Primary origin of the highest-traffic botanical stems across Quire 20 — cited by {s100_form_count} / 324 starred recipes in Phase 14 (215 linked recipes in Phase 16's cross-act index).",
                "Book Ib Blue-Floral Pigment Split [T1]: Exemplifies Book Ib's 9.6× blue floral pigment enrichment over Book Ia (q = 0.0007, MWU p = 5.27e-06).",
            ],
            boundary_note=(
                "Folio 50r's status as the #1 cross-cited plant hub and its intense "
                "thermal-operative grammar are [T1] verified, yet its exact historical "
                "plant species name remains behind the 7.14-bit barrier."
            ),
            extra_metrics={
                "formulary_324_cited_recipes": s100_form_count,
                "rank_among_all_plants": 1,
            },
        )
    )

    # -----------------------------------------------------------------------
    # SECTION 2 — ASTRONOMICAL & CALENDAR WHEELS (3 folios: 57v, 69v-70r, 72v)
    # -----------------------------------------------------------------------
    passages.append(
        make_folio_passage(
            pid="P04",
            section_id="SEC2_WHEELS",
            section_title="Section II — Astronomical & Calendar Wheels",
            scan_id="S115",
            title="Folio 57v — Concentric 4×17 Repeating Key Ring (Front Cover of Quire 8)",
            context_kind="wheel",
            visual_desc=(
                "A full-page concentric circular diagram on the verso of Folio 57, "
                "comprising an inner floral hub, four cardinal figures/emblems, and "
                "outer concentric script rings — including the celebrated 68-glyph ring "
                "arranged as four exact non-repeating passes of 17 canonical manuscript "
                "glyphs, physically conjugate to Folio 66r across the excised Quire-8 core."
            ),
            headline=(
                f"The surviving front cover of the excised Quire-8 Key Frame: a 4×17 "
                f"periodic single-glyph inventory ring (z = +{z_57v:.2f} alignment to "
                f"the manuscript's 21-glyph script) paired with 70 circular ring words."
            ),
            narrative_t1=(
                "Folio 57v functions as a compact structural index wheel (70 clean words "
                "and 7 isolated ring labels, 100.0% grounded operators, with 65.7% "
                "specialized local vocabulary reflecting its key-ring role). Its opening "
                "clause keys radial cycle stems to the catalog herb on Folio 8r and the "
                "astronomical wheel on Folio 68r under 2 thermal markers. Two 2-fold "
                "cadence cycles and an intervening timing clause tie the wheel directly to "
                "Central Hub Sphere R5 of Foldout 85v–86r, the wheels on Folios 58v, 68r, "
                "and 68v, and the serrated-leaf herb on Folio 36r. The ring closes on 3 "
                "thermal markers citing the tall apothecary jars on Folio 88v–89r and cut "
                "roots on Folio 101v, routing directly into 22 starred recipes including "
                "CR210 and CR213 on Folio 112r."
            ),
            guild_reading_t3=(
                "In the ~1500 guild candidate overlay, Folio 57v's sparse circular glosses "
                "highlight indexing, purification, and lunar timing: mark the entry "
                "(*nota*), align with the new moon (*novilunium*), and drive a cleansing "
                "purge (*purga*) or rolling boil (*bullitio*) before moving into the main "
                "key tables."
            ),
            forensic_highlights=[
                f"4×17 Canonical Key Ring [T1]: Its 68 single-glyph ring tokens form four non-repeating passes of 17 unique script prototypes (Hungarian similarity 0.804, permutation z = +{z_57v:.2f}), matching 33/34 ({in_57v_pct:.1f}%) of Folio 66r's contemporary margin column.",
                "Conjugate Key Frame [T1]: Folio 57v and Folio 66r form the surviving outer parchment bifolium that originally bound the excised 12-page Quire-8 lookup booklet (Folios 59–64).",
            ],
            boundary_note=(
                "The 4×17 glyph-inventory structure and its conjugate bond to Folio 66r "
                "are [T1] verified; only 25.7% of its 70 short ring tokens appear in the "
                "Top-300 running-text guild dictionary."
            ),
            extra_metrics={
                "ring_alignment_z": round(z_57v, 2),
                "ring_structure": "4x17 non-repeating glyph inventory",
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P05",
            section_id="SEC2_WHEELS",
            section_title="Section II — Astronomical & Calendar Wheels",
            scan_id="S127",
            title="Foldout 69v–70r — Three-Panel Radial Star-Wheel Foldout",
            context_kind="wheel",
            visual_desc=(
                "A panoramic three-panel parchment foldout displaying three intricate "
                "concentric radial diagrams: a green-and-blue spoked rosette wheel at left, "
                "a scalloped blue petal-ring diagram at center, and an eight-pointed "
                "blue-washed star wheel at right beside a compact column of Hand Q2 prose."
            ),
            headline=(
                "A three-wheel astronomical timing broadsheet (152 clean words, 39 "
                "isolated ring labels) whose radial stems link the Rosettes map, "
                "apothecary jars, and 79 Quire-20 starred recipes."
            ),
            narrative_t1=(
                "Spread across three panels in Hand Q2 (152 clean words, 39 clean isolated "
                "labels, 98.0% grounded operators), Foldout 69v–70r is heavily weighted "
                "toward calendar-timing markers (38 tokens) and cadence modifiers (33 "
                "tokens). It opens with 3 thermal markers linking Central Hub Sphere R5 "
                "of Foldout 85v–86r, the wheel on Folio 67r, and the jars on Folio 88r. "
                "A 3-fold dosage cadence ties back to Folio 1r and Folio 3r, followed by "
                "timing alignments across West Battlement Sphere R3, Southwest Sphere R7, "
                "the wheel on Folio 73r, and the tall apothecary jars on Folios 88r and "
                "100v–101r. A closing 5-marker heated cycle locks onto Folios 58v, 68v, "
                "and 100v–101r, supplying timing vocabulary to 79 starred recipes."
            ),
            guild_reading_t3=(
                "Read through the ~1500 guild overlay, Foldout 69v–70r serves as a "
                "calendar dwell-time chart: tracking day-nodes (*dies*), emblem-nodes "
                "(*signum*), and prescribed dwell-spans (*spatium*) for steeping dried "
                "flower-spikes (*spica*) across the seasons."
            ),
            forensic_highlights=[
                "Rich Label Inventory [T1]: Carries 39 decontaminated isolated ring labels (zero overlap leakage) feeding 79 Quire-20 starred recipes.",
                "Cross-Act Timing Bridge [T1]: 58.6% of its stems recur in other manuscript sections, especially Astral-Timed recipes and tall-jar spreads.",
            ],
            boundary_note=(
                "Its radial timing role and 79 recipe links are [T1] verified; individual "
                "~1500 timing glosses remain [T3] candidates."
            ),
        )
    )

    passages.append(
        make_folio_passage(
            pid="P06",
            section_id="SEC2_WHEELS",
            section_title="Section II — Astronomical & Calendar Wheels",
            scan_id="S133",
            title="Folio 72v — Scales (Libra-Emblem) Calendar Wheel (W10)",
            context_kind="wheel",
            visual_desc=(
                "A circular zodiacal calendar wheel centering on a hanging pair of "
                "balance scales (the Libra emblem) inside a central medallion — with a "
                "conspicuously darker later non-original month inscription written below "
                "the scales — encircled by 10 inner and 20 outer star-bearing female figures."
            ),
            headline=(
                f"A landmark four-station proof wheel (212 clean words, 24 isolated ring "
                f"labels): its 29 rare stems undergo a {scales_ratio:.1f}× operational "
                f"register surge into Starred Recipes, while its center month gloss is "
                f"measured as later ink (DM = {dm_72v:.2f})."
            ),
            narrative_t1=(
                "On Folio 72v itself, the 212 clean words and 24 isolated ring labels "
                "(13 on the inner ring, 11 on the outer ring) are overwhelmingly nominal "
                "and calendrical: zero active action verbs appear on the page (0 `-qo` "
                "verbs, only 8 thermal markers, against 55 cadence and 52 timing tokens). "
                "Its clauses systematically index the cut roots and tall jars of Folio "
                "88v–89r, Folio 89v, Folio 96r, and Folio 102v alongside Spheres R3, R5, "
                "and R7 of Foldout 85v–86r and companion wheels on Folios 58v, 66r, 68v, "
                "69v–70r, and 70v. Crucially, when those exact same 29 rare Scales-wheel "
                "stems travel downstream into the Pharmaceutical jars and Quire-20 "
                "Starred Recipes, scribes attach operational prefixes and action endings "
                f"at a {scales_ratio:.1f}× higher rate (3.2% operational on Folio 72v → "
                "13.3% in Pharmacy → 33.9% in Starred Recipes) — proving these stems are "
                "real indexed materials and timings, not decorative gibberish."
            ),
            guild_reading_t3=(
                "Through the ~1500 apothecary guild overlay, the Scales wheel indexes "
                "calendar emblem-nodes (*signum*, nine occurrences) and seasonal arcs "
                "(*hiems*, winter-quadrant) paired with harvested flower-spikes (*spica*) "
                "and an unidentified catalog simple (slot #14), marking when those raw "
                "simples enter compounding jars."
            ),
            forensic_highlights=[
                f"10.5× Four-Station Grammatical Shift [T1]: The 29 rare stems of Wheel W10 jump {scales_ratio:.2f}× in operational register from Folio 72v (3.2%) → Pharmaceutical Jars (13.3%) → Quire-20 Starred Recipes (33.9%; pooled BH q = {scales_q:.4f}, paired within-stem q = 0.0147) and 2.86× in morphological affixation.",
                f"Later Center Month Ink Forensics [T1]: Phase 17 scan-level spectral ink chronometry indicates the darker Latin/Romance month name beneath the scales is a LATER non-original addition (DM_joint = {dm_72v:.2f}, DM_ink = {dm_72v_ink:.2f}; all 12 calendar-wheel centers pooled DM = 8.81).",
                "Circular Year Progression [T1]: Across all 11 populated calendar wheels, adjacent wheels share significantly more stems than opposite wheels (Circular Mantel r = 0.318, q = 0.013).",
            ],
            boundary_note=(
                "The 10.5× grammatical shift across sections and the later date of the "
                "center month inscription are [T1] verified; exact vernacular readings of "
                "the 24 ring labels remain [T3] candidates."
            ),
            extra_metrics={
                "w10_operational_shift_ratio": scales_ratio,
                "w10_operational_shift_q": scales_q,
                "center_month_dm_joint": round(dm_72v, 2),
                "center_month_verdict": "[T1] LATER_NON_ORIGINAL_INK_NIB",
                "inner_ring_labels": 13,
                "outer_ring_labels": 11,
            },
        )
    )

    # -----------------------------------------------------------------------
    # SECTION 3 — BIOLOGICAL / BALNEOLOGICAL BATHHOUSE (3 folios: 75r, 79v, 84v)
    # -----------------------------------------------------------------------
    passages.append(
        make_folio_passage(
            pid="P07",
            section_id="SEC3_BATHHOUSE",
            section_title="Section III — Biological / Balneological Bathhouse",
            scan_id="S136",
            title="Folio 75r — Opening Quire-13 Green-Stream Conduit Bath",
            context_kind="bath",
            visual_desc=(
                "The dramatic opening recto of the Quire-13 bathhouse quire: a funnel-like "
                "upper basin pours a cascading green-wash stream down the page center "
                "carrying small bathing figures into a rounded lower green immersion pool "
                f"({s136_green_pct:.1f}% green-pool wash), flanked on both sides by dense, "
                "continuous Hand Q1 prose."
            ),
            headline=(
                "The opening engine of the hydro-thermal bathhouse treatise (331 clean "
                "words, 68 action verbs, 137 thermal markers) — surging in heated "
                "operational language directly tied to Folio 50r and the apothecary jars."
            ),
            narrative_t1=(
                "Folio 75r plunges immediately into the highest operational density in the "
                "entire manuscript: 68 active action verbs and 137 thermal markers in 331 "
                "clean words across 3 structured paragraphs (100.0% grounded operators, "
                "77.6% cross-section stems). Its opening block launches 12 active heated "
                "actions drawing vocabulary from the cut roots on Folio 101v, the operative "
                "herb on Folio 34r, and the tall jars on Folio 99v. Four successive stages "
                "weave repeated dosage cadences (2-fold, 2-fold, and a climax 6-fold "
                "thermal cadence) around a 9-verb / 28-thermal-marker core that repeatedly "
                "cites the blue-flowered branching herb on Folio 50r alongside the jar and "
                "cut-root spreads on Folios 88v–89r, 99v, 100v–101r, and 101v, supplying "
                "direct hydro-thermal phrasing to Quire-20 recipes such as CR147, CR149, "
                "and CR167."
            ),
            guild_reading_t3=(
                "Under the ~1500 Northern Italian balneological guild overlay, Folio 75r "
                "reads like an intensive thermal-bath regimen: repeatedly driving the bath "
                "to peak heat (*aestus*, thirty occurrences), applying warm compresses "
                "(*fomentum*, eight occurrences), and steeping pared bark-rind (*cortex*, "
                "ten occurrences) with an unidentified catalog simple (slot #28)."
            ),
            forensic_highlights=[
                f"Peak Hydro-Thermal Operational Engine [T1]: 68 action verbs (20.5%) and 137 thermal markers (41.4%) in 331 clean words, paired with {s136_green_pct:.1f}% pixel-measured green mineral-pool wash.",
                "Direct Recipe Supply [T1]: Quire 13's bathhouse vocabulary maps at 2.04× higher cosine similarity onto Quire-20 Bath-Conduit Thermal Decoctions than the adjacent Rosettes foldout (ANOVA F = 23.10, q = 0.00012).",
            ],
            boundary_note=(
                "Folio 75r's extreme thermal/action grammar and its links to Folio 50r "
                "and Quire-20 thermal recipes are [T1] verified; individual ~1500 thermal "
                "nouns remain [T3] candidates."
            ),
            extra_metrics={
                "n_paragraphs": 3,
                "green_pool_wash_pct": s136_green_pct,
                "scene_regime": "Green_Mineral_Pool",
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P08",
            section_id="SEC3_BATHHOUSE",
            section_title="Section III — Biological / Balneological Bathhouse",
            scan_id="S145",
            title="Folio 79v — Green-Pool Immersion Bath",
            context_kind="bath",
            visual_desc=(
                "A mid-quire bathhouse verso featuring slender plumbing pipes descending "
                "along the left margin into a broad, undulating green-wash immersion "
                f"basin stretching across the lower border ({s145_green_pct:.1f}% green "
                "pool wash), while dense Hand Q1 prose occupies the main parchment field."
            ),
            headline=(
                "A sustained mid-quire immersion protocol (326 clean words, 66 action "
                "verbs, 121 thermal markers) linking the blue-flowered herb on Folio 50r, "
                "the Rosettes spheres, and the tall apothecary jars."
            ),
            narrative_t1=(
                "Written in the same fluent Hand Q1 as Folio 75r, Folio 79v sustains a "
                "relentless thermal-action cadence across 326 clean words (66 action verbs, "
                "121 thermal markers, 100.0% grounded operators, 77.3% cross-section stems). "
                "Its opening block executes 20 active heated actions connecting the "
                "blue-flowered branching herb on Folio 50r, South Radial Sphere R8 of "
                "Foldout 85v–86r, and the cut roots on Folio 101v. Mid-page stages alternate "
                "a 2-fold cadence, a heavy 8-verb / 30-thermal-marker processing sequence "
                "(citing Folios 99v, 34r, and 67r), and a 3-fold cadence (citing Folios "
                "101v, 69r, and 88v–89r). The folio closes on a 20-marker heated finale "
                "re-anchoring Folio 50r with the tall apothecary jars on Folios 99v and "
                "100v–101r, feeding directly into Quire-20 recipes CR147, CR149, and CR324."
            ),
            guild_reading_t3=(
                "In the ~1500 apothecary guild candidate reading, Folio 79v describes "
                "sustained warm immersion cycles: holding peak heat (*aestus*, nineteen "
                "occurrences) over steeped bark-rind (*cortex*, fourteen occurrences) and "
                "flower-spikes (*spica*, seven occurrences) measured across calendar "
                "quarter-arcs (*quadrans*, twelve occurrences)."
            ),
            forensic_highlights=[
                f"Sustained Bathhouse Grammar [T1]: 66 action verbs (20.2%) and 121 thermal markers (37.1%) across 2 decoded paragraphs, with {s145_green_pct:.1f}% green immersion-pool wash.",
                "Honest Scene-to-Text Audit [T3]: Within Quire 13's 20 single-hand Q1 pages, 0 of 48 pixel-to-word correlations survive FDR q < 0.05 — showing the entire bathhouse quire shares one unified hydro-thermal register rather than page-by-page picture captions.",
            ],
            boundary_note=(
                "Folio 79v's unified hydro-thermal grammar and cross-folio citations are "
                "[T1] verified; individual Latin/Volgare glosses remain [T3] candidates."
            ),
            extra_metrics={
                "n_paragraphs": 2,
                "green_pool_wash_pct": s145_green_pct,
                "scene_regime": "Green_Mineral_Pool",
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P09",
            section_id="SEC3_BATHHOUSE",
            section_title="Section III — Biological / Balneological Bathhouse",
            scan_id="S155",
            title="Folio 84v — Closing Quire-13 Blue-Conduit Bath (Before the 84v|85r Cliff)",
            context_kind="bath",
            visual_desc=(
                "The final verso of Quire 13, standing directly opposite the monumental "
                "Rosettes foldout: two oval blue-wash water pools stacked along the right "
                "side, connected by a serpentine blue conduit pipe that drains toward the "
                f"foot of the page ({s155_blue_pct:.1f}% blue-conduit wash, 0.2% green), "
                "bordered by 45 lines of dense Hand Q1 prose."
            ),
            headline=(
                "The climax of the bathhouse quire (295 clean words, 71 action verbs, "
                "110 thermal markers, 81.0% cross-section stems) — standing immediately "
                "before the sharpest linguistic genre cliff in Beinecke MS 408 (84v|85r)."
            ),
            narrative_t1=(
                "Folio 84v closes Quire 13 at full operational velocity: 71 active action "
                "verbs (24.1% of all words!) and 110 thermal markers across 295 clean "
                "words, with an extraordinary 81.0% cross-section stem share. Opening on "
                "11 active heated steps linking the cut roots on Folios 101v and 88v–89r "
                "with the blue-flowered herb on Folio 50r, it steps through three "
                "successive repeated dosage cadences (2-fold, 2-fold, and 3-fold) weaving "
                "Folio 50r together with Central Hub Sphere R5 of Foldout 85v–86r, the "
                "divided-leaf herb on Folio 18v, the operative herb on Folio 34r, and the "
                "tall apothecary jars on Folio 88v–89r. A 23-marker thermal close ties "
                "Folios 39r, 43r, and 99v into Quire-20 recipes CR147, CR149, and CR177 — "
                "and the very next leaf (85r) drops off a dramatic statistical cliff into "
                "the Rosettes switchboard register."
            ),
            guild_reading_t3=(
                "Read through the ~1500 guild overlay (60.7% Top-300 coverage — highest "
                "among all 13 showcase folios), Folio 84v outlines a vigorous sweating and "
                "thermal-wash finish: driving peak heat (*aestus*, twenty-three times) "
                "and sweat-purging (*suda*, nine times) over bark-rind (*cortex*, sixteen "
                "times) and an unidentified catalog simple (slot #8)."
            ),
            forensic_highlights=[
                "The 84v|85r Genre Cliff [T1]: Turning the page from Folio 84v to Folio 85r causes operational density to plunge from 52.8% → 27.3%, active -qo verbs from 19.3% → 7.8%, and thermal operators from 45.2% → 27.8% (19 / 20 tests BH q < 0.05, even controlling for single hand Q1 on 85r!).",
                f"Blue-Conduit Finale [T1]: Shifts physically to blue-wash plumbing ({s155_blue_pct:.1f}% blue vs 0.2% green) while maintaining peak 81.0% cross-section stem sharing.",
            ],
            boundary_note=(
                "The dramatic 84v|85r register cliff and Folio 84v's 71 active action "
                "verbs are [T1] verified; individual ~1500 Latin/Volgare terms remain [T3] "
                "experimental candidates."
            ),
            extra_metrics={
                "n_paragraphs": 3,
                "blue_conduit_wash_pct": s155_blue_pct,
                "scene_regime": "Blue_Conduit_Pool",
                "cliff_op_drop_pct": [52.8, 27.3],
                "cliff_qo_drop_pct": [19.3, 7.8],
            },
        )
    )

    # -----------------------------------------------------------------------
    # SECTION 4 — NINE-SPHERE ROSETTES MAP & ORIGINAL KEY FRAME (2 folios: 85v-86r, 66r)
    # -----------------------------------------------------------------------
    passages.append(
        make_folio_passage(
            pid="P10",
            section_id="SEC4_ROSETTES_KEYFRAME",
            section_title="Section IV — Nine-Sphere Rosettes Map & Original Key Frame",
            scan_id="S159",
            title="Foldout 85v–86r — Nine-Sphere Rosettes Master Map",
            context_kind="rosettes",
            visual_desc=(
                "The monumental six-panel parchment foldout of Beinecke MS 408: a 3×3 "
                "constellation of nine interconnected circular spheres linked by "
                "ornamented causeways, blue-and-ochre radial star hubs, architectural "
                "towers, and — on the West Sphere (R3) fortress wall — four pixel-measured "
                "V-notched Ghibelline swallowtail battlements."
            ),
            headline=(
                f"The manuscript's cosmological switchboard (63 clean running words, 44 "
                f"isolated map labels): carries {merlon_n}/4 Northern Italian Ghibelline "
                f"swallowtail battlements (p = {merlon_p:.4f}) and locks onto Astral-Timed "
                f"recipes at {s159_astral_ratio:.2f}× enrichment."
            ),
            narrative_t1=(
                "In stark contrast to the verb-packed bathhouse pages right before it, "
                "the Nine-Sphere Rosettes Master Map contains zero active action verbs "
                "(0 `-qo` verbs and only 3 thermal markers across 63 running words and 44 "
                "isolated labels, dominated by 24 timing-cycle markers and 21 cadence "
                "anchors). Rather than telling the reader how to boil or press, Foldout "
                "85v–86r acts as a grand architectural routing hub: its nine spheres and "
                "causeways cross-index the astronomical wheels (Folios 68r and 68v), the "
                "bathhouse pages (Folios 76r and 79r), and the tall apothecary jars "
                "(Folios 88r, 88v–89r, 89v, and 101v). Downstream in Quire 20, its "
                f"vocabulary peaks selectively on Astral-Timed Procedures at {s159_astral_ratio:.2f}× "
                "its similarity to Bath-Conduit recipes (CR055, CR056, CR137)."
            ),
            guild_reading_t3=(
                "Through the ~1500 Northern Italian guild overlay, the map's concise "
                "captions mark emblem-nodes (*signum*, three occurrences), measured "
                "spoon-doses (*cochlear*, three occurrences), sifting (*cribra*), and "
                "compounding checkpoints (*fiat*) that orient recipes across the nine-part "
                "cosmological scheme."
            ),
            forensic_highlights=[
                f"Ghibelline Swallowtail Battlements [T1/T2]: Counter-rotated 4× contour forensics on West Sphere R3's curtain wall measure {merlon_n}/4 bifid V-notched swallowtail merlons (mean V-notch ratio 0.486 vs 0.000 flat rectangular control, p = {merlon_p:.4f}) — an unmistakable Northern Italian / Alpine architectural signature.",
                f"2.12× Astral-Timed Recipe Lock [T1]: Foldout 85v–86r supplies Astral-Timed Quire-20 recipes at {s159_astral_ratio:.2f}× its affinity for Bath-Conduit recipes (cosine 0.1085 vs 0.0512, ANOVA F = 9.23, BH q = 0.00012).",
            ],
            boundary_note=(
                "The physical swallowtail battlements, 44 isolated map labels, and "
                "2.12× Astral-Timed recipe lock are physically measured; the exact "
                "allegorical or geographic meaning of each sphere remains outside "
                "internal statistical proof."
            ),
            extra_metrics={
                "swallowtail_merlons": f"{merlon_n}/4",
                "swallowtail_p": round(merlon_p, 4),
                "astral_timed_enrichment_ratio": s159_astral_ratio,
                "n_paragraphs": 6,
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P11",
            section_id="SEC4_ROSETTES_KEYFRAME",
            section_title="Section IV — Nine-Sphere Rosettes Map & Original Key Frame",
            scan_id="S120",
            title="Folio 66r — Original-Ink 34-Glyph Margin Key Column Flanking Excised Quire 8",
            context_kind="keyframe",
            visual_desc=(
                "The celebrated key-indexed recto immediately following the excised "
                "12-page Quire-8 booklet (Folios 59–64): 33 lines of Hand Q1 body text "
                "indexed on the left by 16 far-left words and a vertical column of 34 "
                "isolated manuscript glyphs written in the original scribe's ink, with a "
                "completely different later cursive gloss and sketch crowded into the "
                "bottom-left corner."
            ),
            headline=(
                f"The surviving back cover of the Quire-8 Key Frame (301 clean words): "
                f"its 34-glyph vertical margin key column matches contemporary original "
                f"ink (DM = {dm_66r_col:.2f}) with {in_57v_cnt}/{n_66r_col} ({in_57v_pct:.1f}%) "
                f"drawn from Folio 57v's ring — sharply contrasting with its later "
                f"bottom-left cursive gloss (DM = {dm_66r_bot:.2f})."
            ),
            narrative_t1=(
                "Folio 66r bridges the astronomical wheels and the operational core with "
                "301 clean words, 29 active action verbs, and 69 thermal markers (100.0% "
                "grounded operators, 64.1% cross-section stems). Its 34-glyph vertical "
                "left-margin column is NOT a random alphabet doodle and NOT a first-letter "
                "acrostic: 33 of its 34 symbols draw directly from Folio 57v's 17-glyph "
                "inventory ring while surging 3.7× in clause-opening initiator symbols, "
                "acting as a procedural key-index alongside 21 stranded cross-act pointers "
                "originally linked to the excised Folios 59–64. The body text executes "
                "five consecutive heated processing blocks (5, 2, 5, 9, and closing "
                "action steps with 69 thermal markers total) cross-linking Rosettes "
                "Spheres R3–R6, the blue-flowered herb on Folio 50r, the tall jars on "
                "Folios 88v–89r and 99v, and the wheel on Folio 58v, feeding downstream "
                "recipes CR005, CR007, CR027, and CR193."
            ),
            guild_reading_t3=(
                "In the ~1500 apothecary guild overlay, Folio 66r reads as a technical "
                "distillation-and-timing index: aligning calendar quarter-arcs "
                "(*quadrans*, seven times) with still-helm operations (*alembicus*, five "
                "times), dusting or sprinkling powders (*sparge*, four times), and peak "
                "heating (*aestus*, four times)."
            ),
            forensic_highlights=[
                f"Contemporary Original-Ink Proof [T1]: Phase 17 spectral ink and nib chronometry locks Folio 66r's 34-glyph vertical margin column INSIDE the original scribe's same-hand envelope (DM_joint = {dm_66r_col:.2f} vs 95th-pct threshold 3.27), while exposing the bottom-left cursive gloss as a LATER addition (DM_joint = {dm_66r_bot:.2f}!).",
                f"Conjugate 57v ↔ 66r Key-Frame Lock [T1]: {in_57v_cnt}/{n_66r_col} ({in_57v_pct:.1f}%) of Folio 66r's vertical column glyphs come from Folio 57v's 17-glyph ring (with K=21 glyphs G08/G18/G20 100% absent from both), and clause-opening glyphs surge 3.7× (z = +4.61, q = 0.001).",
                "Missing 12-Page Key Quantified [T1]: Phase 18 Shannon identifiability modeling indicates that recovering just the excised 12-page Quire-8 booklet (~144–180 entries) would collapse 67%–69% of all Quire-20 recipe tokens below 1 bit of ambiguity.",
            ],
            boundary_note=(
                "The contemporary ink of Folio 66r's 34-glyph column, the later date of "
                "its bottom-left cursive gloss, and its 97.1% overlap with Folio 57v are "
                "[T1] verified; without the missing Folios 59–64, individual word glosses "
                "remain [T3] candidates."
            ),
            extra_metrics={
                "margin_col_dm_joint": round(dm_66r_col, 2),
                "margin_col_verdict": "[T1] CONTEMPORARY_SAME_INK_NIB",
                "bottom_gloss_dm_joint": round(dm_66r_bot, 2),
                "bottom_gloss_verdict": "[T1] LATER_NON_ORIGINAL_INK_NIB",
                "column_in_57v_ring_count": in_57v_cnt,
                "column_total_glyphs": n_66r_col,
                "column_in_57v_ring_pct": round(in_57v_pct, 1),
            },
        )
    )

    # -----------------------------------------------------------------------
    # SECTION 5 — PHARMACEUTICAL JARS & CUT ROOTS (2 spreads: 88v-89r, 99r)
    # -----------------------------------------------------------------------
    passages.append(
        make_folio_passage(
            pid="P12",
            section_id="SEC5_PHARMACY",
            section_title="Section V — Pharmaceutical Jars & Cut Roots",
            scan_id="S163",
            title="Foldout 88v–89r — Tall Albarello & Pedestal Jars and Cut Roots",
            context_kind="pharmacy",
            visual_desc=(
                "A four-panel pharmaceutical foldout lined along the left margins of each "
                "panel with colorful columns of tall red-and-green banded albarello and "
                "turned pedestal apothecary vessels, paired across horizontal shelves with "
                "cut roots, tubers, rhizomes, and detached green leaves above short "
                "compounding paragraphs in Hand Q2."
            ),
            headline=(
                f"The manuscript's primary pharmaceutical supply foldout (195 clean words, "
                f"33 isolated labels: 7 Tall-Jar + 26 Cut-Organ) — anchoring the {jar_tc_pct:.1f}% "
                f"tall-core jar label signature and supplying 220 Quire-20 starred recipes."
            ),
            narrative_t1=(
                "Foldout 88v–89r is the single richest pharmaceutical cross-index in "
                "Beinecke MS 408: 195 clean body words paired with 33 decontaminated "
                "isolated labels (7 placed directly on tall apothecary jars and 26 next "
                "to cut roots and leaves), achieving 95.9% grounded operators and 61.5% "
                "cross-section stems. Its paragraphs open with a vessel-and-organ pairing "
                "cross-referencing Central Hub Sphere R5 of Foldout 85v–86r and the "
                "compounding spreads on Folios 100v–101r and 101v. Subsequent clauses "
                "pair a 2-fold dosage cadence with three thermal-processing blocks (6, 2, "
                "and 6 thermal markers) linking Rosettes Spheres R6–R7, calendar wheels "
                "on Folios 65r, 67v, and 70v, and neighboring apothecary jars on Folios "
                "89v, 99v, and 100v–101r — routing directly into 220 Quire-20 starred "
                "recipes including CR102, CR109, CR128, and CR324."
            ),
            guild_reading_t3=(
                "Read through the ~1500 apothecary guild overlay, Foldout 88v–89r reads "
                "as an apothecary shelf inventory of dried plant parts: indexing harvested "
                "flower-spikes (*spica*, twelve occurrences) and pared bark-rind (*cortex*, "
                "four occurrences) alongside an unidentified catalog simple (slot #23) "
                "sorted by calendar emblem-nodes (*signum*)."
            ),
            forensic_highlights=[
                f"81.8% Tall-Core Jar vs Cut-Organ Split [T1]: Across the Pharmaceutical section, isolated labels placed on Tall Apothecary Jars carry {jar_tc_pct:.1f}% tall-core masthead glyphs vs only {org_tc_pct:.1f}% on Cut-Organ labels (within-page permutation p = 0.0104, z = +2.45).",
                "Primary Formulary Supplier [T1]: Supplies cross-section vessel and root stems directly into 220 of 324 Quire-20 starred recipes.",
            ],
            boundary_note=(
                "The 81.8% vs 61.5% tall-jar vs cut-organ label morphology split and "
                "220 downstream recipe links are [T1] verified; exact apothecary jar "
                "contents remain [T3] candidates."
            ),
            extra_metrics={
                "tall_jar_labels_on_folio": 7,
                "cut_organ_labels_on_folio": 26,
                "section_jar_tall_core_pct": round(jar_tc_pct, 1),
                "section_organ_tall_core_pct": round(org_tc_pct, 1),
            },
        )
    )

    passages.append(
        make_folio_passage(
            pid="P13",
            section_id="SEC5_PHARMACY",
            section_title="Section V — Pharmaceutical Jars & Cut Roots",
            scan_id="S176",
            title="Folio 99r — Lathe-Turned Red-Banded Apothecary Jars & Cut Roots",
            context_kind="pharmacy",
            visual_desc=(
                "A clean, structured late-pharmaceutical recto featuring four stacked "
                "red-banded cylindrical lathe-turned apothecary jars along the left margin "
                "(painted in deep cinnabar-red sleeves with banded rims), paired with four "
                "rows of cut roots, tubers, and a large striped horizontal rhizome "
                "sprouting trailing green vine leaves above Hand Q0 compounding paragraphs."
            ),
            headline=(
                "A high-thermal pharmaceutical catalog recto (237 clean words, 15 isolated "
                "labels: 5 Tall-Jar + 10 Cut-Organ, 11 action verbs, 56 thermal markers) "
                "linking cut roots and apothecary vessels into 50 starred recipes."
            ),
            narrative_t1=(
                "Written in Hand Q0, Folio 99r blends visual specimen shelving with rich "
                "thermal compounding instructions: 237 clean words, 15 isolated labels "
                "(5 on the red-banded apothecary jars, 10 on the cut roots), 11 active "
                "action verbs, and 56 thermal markers (100.0% grounded operators, 73.4% "
                "cross-section stems). Opening on a heated vessel-and-organ pairing tied "
                "to Folio 89v, Folio 69r, and Central Hub Sphere R5 of Foldout 85v–86r, "
                "it runs three escalating heated sequences (2 verbs / 4 thermal markers; "
                "4 verbs / 17 thermal markers; 4 verbs / 10 thermal markers) linking the "
                "jar foldout on Folio 88v–89r, cut roots on Folio 101v, the operative herb "
                "on Folio 43r, and the key-frame pages on Folios 58v and 66r. A closing "
                "17-marker thermal wrap-up ties back to Folios 1v, 8v, and 88v–89r, "
                "feeding 50 starred recipes including CR048, CR049, CR079, and CR212."
            ),
            guild_reading_t3=(
                "In the ~1500 apothecary guild candidate reading, Folio 99r reads as a "
                "distillation-and-root preparation ledger: processing pared bark-rind "
                "(*cortex*, seven times) and an unidentified operative simple (slot #36) "
                "through a still-helm (*alembicus*, four times) timed to calendar "
                "emblem-nodes (*signum*, four times)."
            ),
            forensic_highlights=[
                "Early vs Late Vessel Typology [T1/T2]: Phase 7 vessel forensics separate early flared pedestal/finial jars (88v–90r, flare 1.60×) from late polychrome-banded cylindrical albarello sleeves on Folios 99r–101v (flare 1.15×, BH q = 0.054).",
                "High Cross-Act Density [T1]: 73.4% of Folio 99r's 237 clean words carry verified cross-section stems feeding 50 starred recipes.",
            ],
            boundary_note=(
                "Folio 99r's 15 isolated jar/root labels, 56 thermal markers, and 50 "
                "downstream recipe links are [T1] verified; exact botanical names of the "
                "cut roots remain behind the 7.14-bit Automorphism Barrier."
            ),
            extra_metrics={
                "tall_jar_labels_on_folio": 5,
                "cut_organ_labels_on_folio": 10,
            },
        )
    )

    # -----------------------------------------------------------------------
    # SECTION 6 — QUIRE-20 STARRED RECIPES (5 complete recipes)
    # -----------------------------------------------------------------------
    recipe_specs: list[dict[str, Any]] = [
        {
            "pid": "P14",
            "rid": "CR238",
            "title": "Recipe CR238 (Folio 113r) — Red-Star Plant & Jar Compounding Protocol",
            "visual_desc": (
                "A five-line starred paragraph mid-page on Folio 113r (Hand Q0), marked "
                "in the left margin by a hand-painted red eight-pointed star (its single "
                "star-overlapping margin glyph cleanly excised by Phase 11 decontamination "
                "to leave 41 pure recipe words)."
            ),
            "headline": (
                "A complete 41-word red-star compounding formula uniting the manuscript's "
                "#1 herb (Folio 50r) with the tall apothecary jars (Folio 88v–89r), "
                "opening with a doubled heated action repeat (thaqo thaqo, ×2)."
            ),
            "narrative_t1": (
                "Marked by a painted red star on Folio 113r, this 41-word, 5-line formula "
                "executes 5 active action verbs and 17 thermal processing steps with 90.2% "
                "cross-section stem grounding. It opens immediately on a clause trigger "
                "followed by a doubled heated action repeat (thaqo thaqo, ×2) and a third "
                "opening action verb tying the blue-flowered branching herb on Folio 50r, "
                "the tall apothecary jar spread on Folio 88v–89r, and the blue-flowered "
                "taproot herb on Folio 39r together. Two medial thermal stages (2 then 6 "
                "thermal markers) fold in the blue radial-flowered herb on Folio 19r, the "
                "branched-taproot herb on Folio 8v, and the cut roots and jars on Folios "
                "89v and 101v. A fourth heated sequence (2 action verbs and 4 thermal "
                "markers) combines the jars on Folio 88v–89r with the blue radial-flowered "
                "herb on Folio 18r and the operative herb on Folio 22r, before closing on "
                "a 2-marker thermal finish citing Folios 1r, 3r, and 16r."
            ),
            "guild_reading_t3": (
                "Take seed-berries (*granum*) and apply a doubled charge of peak heat "
                "(*aestus ×2*) to draw a cleansing sweat (*suda*) through a still-helm "
                "(*alembicus*) with an unidentified catalog simple (slot #21). Run a "
                "reflux cycle (*circula*) adding two further unidentified simples (slots "
                "#8 and #46) from an ointment-box (*pyxis*), returning to peak heat "
                "(*aestus*) inside tall apothecary jars (*albarello*). Apply a warm "
                "compress (*fomentum*) over pared bark-rind (*cortex*), bud-shoots "
                "(*gemma*), and an unidentified simple (slot #51); bring to a rolling boil "
                "(*bullitio*), reflux (*circula*) while stirring (*agita*), reflux once "
                "more during the summer quadrant (*aestas*) under a still-helm "
                "(*alembicus*) with a final unidentified simple (slot #36), then regulate "
                "(*tempera*) down to gentle heat (*lentus*)."
            ),
            "forensic_highlights": [
                "Exact Metric Parity [T1]: 41 clean words, 5 lines, 5 -qo action verbs, 17 thermal steps, 2 cadence closers, 1 doubled dosage repeat (thaqo thaqo at positions 2–3), 100.0% grounded operators, 90.2% cross-section stems.",
                "Phase 18 Exact Alignment [T3]: 27 / 41 words (65.9%) align to the Top-300 guild lexicon at mean H = 5.27 bits (~38.5 effective candidates per matched stem).",
            ],
            "boundary_note": (
                "All 41 words, 5 action verbs, 17 thermal markers, the doubled thaqo thaqo "
                "repeat, and every cited plant/jar folio are [T1] verified."
            ),
        },
        {
            "pid": "P15",
            "rid": "CR294",
            "title": "Recipe CR294 (Folio 115r) — Red-Star Bath-Conduit Thermal Decoction",
            "visual_desc": (
                "A four-line starred recipe in the middle of Folio 115r (Hand Q1), headed "
                "in the left margin by a painted red star and packed with 38 clean words "
                "exhibiting heavy bathhouse-style -qo action density."
            ),
            "headline": (
                "A high-energy 38-word red-star thermal decoction (10 action verbs, 15 "
                "thermal steps, doubled ef ef repeat) sharing 35 of 38 stems with the "
                "Quire-13 bathhouse conduits."
            ),
            "narrative_t1": (
                "Headed by a red star on Folio 115r in Hand Q1, this 38-word, 4-line "
                "decoction surges to 10 active action verbs (26.3% of the recipe!) and 15 "
                "thermal steps, with 35 of its 38 stems overlapping the Quire-13 bathhouse "
                "vocabulary. Opening on a heated trigger citing the tall apothecary jars "
                "on Folio 88v–89r alongside Folios 8r and 15r, it immediately launches a "
                "4-verb thermal block linking the branched-taproot herb on Folio 8v, the "
                "rust-flowered herb on Folio 11v, and Folio 48r. Two consecutive heated "
                "blocks (3 verbs, then 1 verb + 3 thermal markers) fold in the pharmacy "
                "spreads on Folios 87v, 88v–89r, and 89v and the blue radial-flowered herb "
                "on Folio 19r. The recipe finishes with a 2-fold doubled repeat (ef ef, "
                "×2) under an active heated driver linking the tall jars on Folios 99v and "
                "88v–89r with Folio 3r."
            ),
            "guild_reading_t3": (
                "Begin over gentle heat (*lentus*) to prepare the base (*praepara*) inside "
                "a still-helm (*alembicus*), then reflux (*circula*) and warm-dissolve "
                "(*solve*) an unidentified operative simple (slot #46). Drive to peak heat "
                "(*aestus*), temper to gentle heat (*lentus*) into an ointment-box "
                "(*pyxis*), alternate gentle and peak heat (*lentus*, *aestus*) in a tall "
                "apothecary jar (*albarello*) and ointment-box across a calendar "
                "quarter-arc (*quadrans*). Maintain a warm state (*calidus*) over gentle "
                "heat, purify by distillation (*rectifica*) with whole herb (*herba*), "
                "reflux again (*circula*), hold across a doubled quarter-arc (*quadrans ×2*) "
                "with an unidentified simple (slot #19), and finish under the still-helm "
                "(*alembicus*)."
            ),
            "forensic_highlights": [
                "Exact Metric Parity [T1]: 38 clean words, 4 lines, 10 -qo action verbs, 15 thermal steps, 4 cadence closers, 1 doubled repeat (ef ef at positions 32–33), 35 bathhouse-conduit stems.",
                "Phase 18 Exact Alignment [T3]: 24 / 38 words (63.2%) align to the Top-300 guild lexicon at mean H = 5.04 bits (~32.8 effective candidates per matched stem).",
            ],
            "boundary_note": (
                "All 38 words, 10 action verbs, 15 thermal markers, and the doubled ef ef "
                "cadence are [T1] verified."
            ),
        },
        {
            "pid": "P16",
            "rid": "CR211",
            "title": "Recipe CR211 (Folio 112r) — Ochre-Star Astral-Timed Procedure",
            "visual_desc": (
                "A four-line starred recipe on Folio 112r (Hand Q0), marked in the left "
                "margin by an ochre-washed star and containing 29 clean words heavily "
                "enriched in calendar-wheel and Rosettes cross-references."
            ),
            "headline": (
                "A 29-word ochre-star Astral-Timed procedure (3 action verbs, 15 thermal "
                "steps, 5 cadence closers) dedicating nearly a third of its upstream "
                "citations to astronomical wheels and the Rosettes map."
            ),
            "narrative_t1": (
                "Marked by an ochre-washed star on Folio 112r, this 29-word, 4-line "
                "protocol balances 15 thermal markers (51.7% of all words!) with 3 active "
                "action verbs, 5 formal cadence closers, and a 31.8% astral-wheel citation "
                "share (no consecutive word repeats). Opening on 2 heated actions linked "
                "to the tall apothecary jars on Folio 88v–89r, it steps into a 5-marker "
                "heated operation aligning the branched-taproot herb on Folio 8v with the "
                "wheels on Folios 58v and 68v. A third stage applies 4 thermal markers "
                "tying the blue radial-flowered herb on Folio 19r directly to the wheel on "
                "Folio 69r and Central Hub Sphere R5 of Foldout 85v–86r, before finishing "
                "with 3 closing thermal markers referencing the cut roots on Folio 88v–89r "
                "and herbs on Folios 4r and 55r."
            ),
            "guild_reading_t3": (
                "Grind with the pestle (*pistillum*), simmer-steep (*bolli*), and crush "
                "(*pista*) an unidentified operative simple (slot #46) together with "
                "flower-spikes (*spica*) and an unidentified catalog simple (slot #14) "
                "inside a tall apothecary jar (*albarello*). Combine seed-berries (*granum*) "
                "and simmer (*bolli*) during the summer quadrant (*aestas*) in a tall jar, "
                "measuring a single drop (*gutta*) with whole herb (*herba*), then raise "
                "the vapor (*sublima*) over a sand-bath (*arena*) at gentle heat (*lentus*)."
            ),
            "forensic_highlights": [
                "Exact Metric Parity [T1]: 29 clean words, 4 lines, 3 -qo action verbs, 15 thermal steps (51.7%), 5 cadence closers, 0 repetition runs, 31.8% astral-timing origin share.",
                "Phase 18 Exact Alignment [T3]: 16 / 29 words (55.2%) align to the Top-300 guild lexicon at mean H = 5.14 bits (~35.2 effective candidates per matched stem).",
            ],
            "boundary_note": (
                "All 29 words, 15 thermal markers, 3 action verbs, and wheel/Rosettes "
                "citations are [T1] verified."
            ),
        },
        {
            "pid": "P17",
            "rid": "CR143",
            "title": "Recipe CR143 (Folio 108r) — Ochre-Star Plant & Jar Compounding Protocol",
            "visual_desc": (
                "A four-line starred paragraph in the upper-middle register of Folio 108r "
                "(Hand Q1), headed by an ochre-washed star and comprising 26 clean words "
                "joining botanical simples with cut-root and jar spreads."
            ),
            "headline": (
                "A compact 26-word ochre-star compounding protocol (2 action verbs, 11 "
                "thermal steps, 4 cadence closers) evenly balancing botanical simples (50%) "
                "with pharmaceutical jars and wheels."
            ),
            "narrative_t1": (
                "Headed by an ochre-washed star on Folio 108r, this streamlined 26-word, "
                "4-line formula uses 2 active action verbs, 11 thermal markers, and 4 "
                "cadence closers (zero consecutive repeats), drawing exactly half of its "
                "cited stems from Herbal folios. Its opening heated action binds the cut "
                "roots on Folios 88v–89r and 101v with the serrated-leaf herb on Folio 6r. "
                "A medial 4-marker heated step adds the blue-flowered broad-leaf herb on "
                "Folio 50v, the operative herb on Folio 22r, and the tall branching-stalk "
                "herb on Folio 25r. Next, a vessel-transfer stage links the broad-leaf "
                "herb on Folio 42v, the radial star-wheel foldout on Folio 69v–70r, and "
                "the pharmacy spread on Folio 93v, closing on a 3-marker thermal finish "
                "citing Folios 34v, 55r, and 70v."
            ),
            "guild_reading_t3": (
                "Cleanse (*purga*) flower-spikes (*spica*) and pared bark-rind (*cortex*) "
                "and raise their vapor (*sublima*) alongside an unidentified catalog simple "
                "(slot #21) at the calendar emblem-node (*signum*). Apply peak heat "
                "(*aestus*), press tightly (*stringe*) into a warm compress (*fomentum*), "
                "inspect the mixture (*vide*), incorporate a second unidentified simple "
                "(slot #36), stir thoroughly (*agita*) through a reflux cycle (*circula*), "
                "sprinkle lightly (*sparge*), and finish with a gentle vapor rise (*sublima*)."
            ),
            "forensic_highlights": [
                "Exact Metric Parity [T1]: 26 clean words, 4 lines, 2 -qo action verbs, 11 thermal steps, 4 cadence closers, 0 repetition runs, 50.0% botanical / 33.3% pharmacy / 16.7% astral stem balance.",
                "Phase 18 Exact Alignment [T3]: 15 / 26 words (57.7%) align to the Top-300 guild lexicon at mean H = 5.62 bits (~49.3 effective candidates per matched stem).",
            ],
            "boundary_note": (
                "All 26 words, 2 action verbs, 11 thermal markers, and cross-folio links "
                "are [T1] verified; higher equivocation (H = 5.62 bits) reflects broader "
                "synonym spread among its preparation verbs."
            ),
        },
        {
            "pid": "P18",
            "rid": "CR014",
            "title": "Recipe CR014 (Folio 103r) — Red-Star Thermal Decoction with Doubled thaqo thaqo",
            "visual_desc": (
                "A crisp three-line starred recipe in the lower third of the opening "
                "Quire-20 recto, Folio 103r (Hand Q0), headed by a painted red star and "
                "featuring the iconic consecutive doubled verb-heat pair thaqo thaqo right "
                "on its opening line."
            ),
            "headline": (
                "A punchy 23-word red-star thermal decoction (8 action verbs — 34.8% "
                "action density! — 10 thermal steps) showcasing the iconic doubled dosage "
                "and heat command thaqo thaqo (×2) on the opening leaf of Quire 20."
            ),
            "narrative_t1": (
                "Opening Quire 20 on Folio 103r beneath a painted red star, this tight "
                "23-word, 3-line formula packs the highest action-verb rate of our five "
                "showcase recipes: 8 active `-qo` action verbs (34.8% of all words!) and "
                "10 thermal markers, anchored by the consecutive doubled heat-action pair "
                "thaqo thaqo (×2) at words 5–6. Its opening clause drives 4 active heated "
                "actions binding the blue-flowered branching herb on Folio 50r, the blue "
                "radial-flowered herb on Folio 19r, and the tall branching-stalk herb on "
                "Folio 49r. A second heated step folds in the cut roots on Folio 101v, the "
                "broad-leaf herb on Folio 14v, and Folio 34r; a third repeated thermal "
                "sequence (2 verbs, 2 thermal markers) pairs Folio 101v with the "
                "blue-flowered divided-leaf herb on Folio 39v and the radial star-wheel "
                "foldout on Folio 69v–70r, closing on a final 2-marker heated action "
                "joining the tall apothecary jars on Folio 100v–101r with Folios 34r and 43r."
            ),
            "guild_reading_t3": (
                "Place an unidentified catalog simple (slot #26) into a tall apothecary "
                "jar (*albarello*) and drive it twice in succession to peak heat (*aestus "
                "×2* — matching the doubled thaqo thaqo command). Hold through a seven-day "
                "cycle (*hebdomas*) with a cleansing wash (*lavatio*) over pared bark-rind "
                "(*cortex*), keyed to the calendar month-wheel (*mensis*). Work into a "
                "poultice-plaster (*emplastrum*), crush with the pestle (*pista*) adding "
                "fresh bark-rind (*cortex*) and flower-spikes (*spica*), give a final "
                "rinse (*lavatio*), and seal at the calendar emblem-node (*signum*)."
            ),
            "forensic_highlights": [
                "Iconic Doubled Dosage Command [T1]: Features consecutive doubled thaqo thaqo (×2 at word positions 5–6), part of Quire 20's systematic dosage/action repetition grammar.",
                "Exact Metric Parity [T1]: 23 clean words, 3 lines, 8 -qo action verbs (34.8%), 10 thermal steps (43.5%), 2 cadence closers, 1 doubled repeat run.",
                "Tightest Equivocation Among Showcase Recipes [T3]: 14 / 23 words (60.9%) align to the Top-300 guild lexicon at mean H = 4.91 bits (~30.0 effective candidates per matched stem).",
            ],
            "boundary_note": (
                "All 23 words, 8 action verbs, 10 thermal markers, the doubled thaqo thaqo "
                "repeat, and every cited folio are [T1] verified; CR014 achieves the tightest "
                "guild equivocation of all five showcase recipes (H = 4.91 bits)."
            ),
        },
    ]

    for spec in recipe_specs:
        rid = spec["rid"]
        rf = form_by_rid[rid]
        rw = wct_recipes[rid]
        ov = compute_guild_overlay_for_tokens(toks_by_rid[rid], eng.wid_to_tr, d_by_stem)

        # Verify bit-exact parity for the 4 recipes present in Phase 18 flagship_6_recipes
        if rid in vdict_flag:
            ref_v18 = vdict_flag[rid]
            assert ov["n_clean_words"] == ref_v18["n_clean_words"], f"Word parity fail {rid}"
            assert ov["n_top300_matched"] == ref_v18["n_top300_matched"], f"Match parity fail {rid}"
            assert abs(ov["mean_equivocation_bits"] - ref_v18["mean_equivocation_bits"]) < 1e-4, (
                f"H parity fail {rid}: {ov['mean_equivocation_bits']} vs {ref_v18['mean_equivocation_bits']}"
            )

        surfs = rf["clean_surface_text"].split()
        doubled_pairs = [
            {"position_1based": i + 1, "token": surfs[i], "pair": f"{surfs[i]} {surfs[i]}"}
            for i in range(len(surfs) - 1)
            if surfs[i] == surfs[i + 1] and len(surfs[i]) >= 2
        ]

        steps_human = [
            convert_wct_step_to_human(st, "recipe", rf["folio"])
            for st in rw["steps"]
        ]
        ingredients = collect_ingredients(rw["steps"], max_items=8)
        m = rf["metrics"]
        star_human = "Red Star" if rf["star_pigment"] == "red_painted" else "Ochre Star"

        passages.append(
            {
                "passage_id": spec["pid"],
                "passage_type": "starred_recipe",
                "recipe_id": rid,
                "section_id": "SEC6_RECIPES",
                "section_title": "Section VI — Quire-20 Starred Recipes",
                "title": spec["title"],
                "folio": rf["folio"],
                "scan_id": rf["scan_id"],
                "quire": "Q20",
                "hand": rf["hand"],
                "star_color": star_human,
                "star_pigment_code": rf["star_pigment"],
                "protocol_family": rf["protocol_family"],
                "layer_a_facsimile_and_visuals": {
                    "thumb_path": f"atlas/assets/thumbs/{rf['scan_id']}.jpg",
                    "mini_crop_path": f"atlas/assets/mini_crops/{rf['scan_id']}.jpg",
                    "full_scan_path": f"data/scans/{rf['scan_id']}.jpg",
                    "star_coords_px": rf["star_coords"],
                    "visual_description": spec["visual_desc"],
                    "inline_visual_ingredients": ingredients,
                    "archival_credit": BEINECKE_CREDIT,
                    "beinecke_url": BEINECKE_URL,
                },
                "layer_b_proven_operational_english": {
                    "epistemic_tag": T1_TAG,
                    "headline": spec["headline"],
                    "narrative_translation": spec["narrative_t1"],
                    "step_by_step": steps_human,
                    "forensic_highlights": spec["forensic_highlights"],
                    "exact_verified_metrics": {
                        "n_clean_words": rf["n_clean_words"],
                        "n_lines": rf["n_lines"],
                        "n_qo_verbs": m["n_qo_verbs"],
                        "qo_rate_pct": round(100.0 * m["qo_rate"], 1),
                        "n_thermal_ops": m["n_thermal_ops"],
                        "thermal_rate_pct": round(100.0 * m["thermal_rate"], 1),
                        "n_cadence_closers": m["n_cadence_closers"],
                        "n_baths_conduit_stems": m["n_baths_conduit_stems"],
                        "n_repetition_runs": m["n_repetition_runs"],
                        "doubled_repeats": doubled_pairs,
                        "pct_t1_operator": rf["t1_op_grounding_pct"],
                        "pct_t1_cross_act": rf["cross_act_stem_grounding_pct"],
                        "origin_counts": m["origin_counts"],
                    },
                },
                "layer_c_guild_candidate_reading": {
                    "epistemic_tag": T3_TAG,
                    "guild_reading_english": spec["guild_reading_t3"],
                    "top_matched_guild_terms": ov["top_matched_guild_terms"],
                    "uncertainty_metrics": {
                        "n_clean_words": ov["n_clean_words"],
                        "n_top300_matched": ov["n_top300_matched"],
                        "top300_coverage_pct": ov["top300_coverage_pct"],
                        "mean_equivocation_bits": ov["mean_equivocation_bits"],
                        "geom_mean_effective_synonyms": ov["geom_mean_effective_synonyms"],
                        "botanical_automorphism_barrier_bits": round(barrier_bits, 4),
                    },
                    "honest_scientific_boundary_box": make_honest_boundary_box(
                        ov["mean_equivocation_bits"],
                        ov["geom_mean_effective_synonyms"],
                        ov["n_top300_matched"],
                        ov["n_clean_words"],
                        ov["top300_coverage_pct"],
                        barrier_bits,
                        spec["boundary_note"],
                    ),
                },
            }
        )

    return passages


# ---------------------------------------------------------------------------
# Strict Zero-Leak / Zero-Hallucination Self-Audit
# ---------------------------------------------------------------------------


def audit_passages(passages: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify zero cryptic code leaks, zero invented botanical species names,
    and 100% existing image paths across all 18 passages."""
    assert len(passages) == 18, f"Expected 18 passages, got {len(passages)}"
    code_leaks: list[str] = []
    species_leaks: list[str] = []
    missing_images: list[str] = []

    for p in passages:
        pid = p["passage_id"]
        # Check images
        la = p["layer_a_facsimile_and_visuals"]
        for key in ("thumb_path", "mini_crop_path", "full_scan_path"):
            if not (ROOT / la[key]).is_file():
                missing_images.append(f"{pid}:{la[key]}")
        for ing in la["inline_visual_ingredients"]:
            if not (ROOT / ing["mini_crop_path"]).is_file():
                missing_images.append(f"{pid}:{ing['mini_crop_path']}")

        # Check all human prose fields
        lb = p["layer_b_proven_operational_english"]
        lc = p["layer_c_guild_candidate_reading"]
        prose_blobs = [
            p["title"],
            la["visual_description"],
            lb["headline"],
            lb["narrative_translation"],
            lc["guild_reading_english"],
            lc["honest_scientific_boundary_box"],
            *lb["forensic_highlights"],
            *[s["human_sentence"] for s in lb["step_by_step"]],
            *[ing["human_label"] for ing in la["inline_visual_ingredients"]],
        ]
        combined = "\n".join(prose_blobs)
        for pat in FORBIDDEN_PROSE_PATTERNS:
            if pat in combined:
                code_leaks.append(f"{pid}:{pat}")
        low = combined.lower()
        for sp in FORBIDDEN_SPECIES_NAMES:
            if re.search(rf"\b{re.escape(sp)}\b", low):
                species_leaks.append(f"{pid}:{sp}")

    if code_leaks:
        raise AssertionError(f"Cryptic code leak in human prose: {code_leaks}")
    if species_leaks:
        raise AssertionError(f"Invented botanical species leak: {species_leaks}")
    if missing_images:
        raise AssertionError(f"Missing image assets: {missing_images}")

    return {
        "n_passages_verified": len(passages),
        "cryptic_code_leaks": 0,
        "invented_species_leaks": 0,
        "missing_image_paths": 0,
    }


# ---------------------------------------------------------------------------
# Museum-Grade PIL Helpers (Pure PIL + numpy — ZERO Matplotlib)
# ---------------------------------------------------------------------------


def _load_font(size: int, bold: bool = False, serif: bool = False, italic: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if serif:
        if bold:
            cands = [
                "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
                "/System/Library/Fonts/NewYork.ttf",
            ]
        elif italic:
            cands = [
                "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
            ]
        else:
            cands = [
                "/System/Library/Fonts/Supplemental/Georgia.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
            ]
    else:
        if bold:
            cands = [
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/SFNS.ttf",
            ]
        elif italic:
            cands = [
                "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ]
        else:
            cands = [
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
                "/System/Library/Fonts/SFNS.ttf",
            ]
    for p in cands:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _text_w(draw: ImageDraw.ImageDraw, text: str, font: Any) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    return int(bb[2] - bb[0])


def _text_h(draw: ImageDraw.ImageDraw, text: str, font: Any) -> int:
    bb = draw.textbbox((0, 0), text, font=font)
    return int(bb[3] - bb[1])


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: Any,
    max_w: int,
    max_lines: int | None = None,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if _text_w(draw, cand, font) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while _text_w(draw, last + "…", font) > max_w and len(last) > 4:
            last = last.rsplit(" ", 1)[0] if " " in last else last[:-1]
        lines[-1] = last.rstrip(".,;:") + "…"
    return lines


def _strip_md(text: str) -> str:
    """Remove markdown emphasis markers for crisp PIL plate typography."""
    return text.replace("*", "").replace("`", "")


def _draw_wrapped(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: Any,
    fill: tuple[int, int, int],
    max_w: int,
    line_spacing: int = 4,
    max_lines: int | None = None,
) -> int:
    x, y = xy
    lines = _wrap_text(draw, text, font, max_w, max_lines=max_lines)
    lh = _text_h(draw, "Ag", font) + line_spacing
    for i, ln in enumerate(lines):
        draw.text((x, y + i * lh), ln, font=font, fill=fill)
    return y + len(lines) * lh


def _draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    font: Any,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    pad_x: int = 10,
    pad_y: int = 5,
) -> int:
    tw = _text_w(draw, text, font)
    th = _text_h(draw, "Ag", font)
    x2 = x + tw + 2 * pad_x
    y2 = y + th + 2 * pad_y
    draw.rounded_rectangle(
        (x, y, x2, y2),
        radius=8,
        fill=bg,
        outline=outline if outline else bg,
        width=1,
    )
    draw.text((x + pad_x, y + pad_y - 1), text, font=font, fill=fg)
    return x2


def _paste_fit(
    canvas: Image.Image,
    im: Image.Image,
    box: tuple[int, int, int, int],
    border_col: tuple[int, int, int] = BORDER_MED,
    bg: tuple[int, int, int] = (234, 227, 212),
    cover: bool = False,
) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x0, y0, x1, y1), fill=bg)
    src_im = im.convert("RGB")
    if cover:
        fitted = ImageOps.fit(src_im, (bw - 4, bh - 4), method=Image.Resampling.LANCZOS)
        canvas.paste(fitted, (x0 + 2, y0 + 2))
    else:
        fitted = ImageOps.contain(src_im, (bw - 4, bh - 4), method=Image.Resampling.LANCZOS)
        px = x0 + (bw - fitted.width) // 2
        py = y0 + (bh - fitted.height) // 2
        canvas.paste(fitted, (px, py))
    draw.rectangle((x0, y0, x1, y1), outline=border_col, width=2)


def _draw_eight_point_star(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    r_outer: int,
    r_inner: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] = INK_DARK,
) -> None:
    pts: list[tuple[float, float]] = []
    for i in range(16):
        ang = i * math.pi / 8.0 - math.pi / 2.0
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    draw.polygon(pts, fill=fill, outline=outline)


def _crop_parchment_margin_clean(im: Image.Image, crop_frac: tuple[float, float, float, float]) -> Image.Image:
    w, h = im.size
    return im.crop(
        (
            int(w * crop_frac[0]),
            int(h * crop_frac[1]),
            int(w * crop_frac[2]),
            int(h * crop_frac[3]),
        )
    )


# ---------------------------------------------------------------------------
# Plate 1: 5-Section Visual Human-Reading Spread (2640 x 2160 RGB)
# ---------------------------------------------------------------------------


def build_plate_5section_spread(passages: list[dict[str, Any]]) -> None:
    W, H = 2640, 2160
    canvas = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(canvas)

    p_by_scan = {p["scan_id"]: p for p in passages if p["passage_type"] == "folio"}

    f_title = _load_font(38, bold=True, serif=True)
    f_sub = _load_font(21, bold=False)
    f_badge = _load_font(17, bold=True)
    f_sec = _load_font(22, bold=True, serif=True)
    f_folio = _load_font(18, bold=True)
    f_body = _load_font(19, bold=False)
    f_body_b = _load_font(19, bold=True)
    f_small = _load_font(16, bold=False)
    f_small_b = _load_font(16, bold=True)
    f_tiny = _load_font(14, bold=True)
    f_foot = _load_font(16, bold=False)
    f_foot_b = _load_font(16, bold=True)

    # Header Banner
    draw.rectangle((0, 0, W, 152), fill=HEADER_BG)
    draw.rectangle((0, 148, W, 152), fill=(196, 154, 72))
    draw.text(
        (40, 24),
        "THE VOYNICH MANUSCRIPT (BEINECKE MS 408) — FIVE-SECTION HUMAN-READABLE SPREAD",
        font=f_title,
        fill=(250, 246, 236),
    )
    draw.text(
        (40, 82),
        "Fluent Natural-English [T1] Verified Operational Readings · Real Parchment Crops & Inline Ingredients · Zero Invented Species Names",
        font=f_sub,
        fill=(214, 206, 188),
    )
    p1_end = _draw_pill(draw, W - 515, 26, "PUBLIC EDITION · V19", f_badge, (186, 134, 42), (24, 28, 34))
    _draw_pill(draw, p1_end + 12, 26, "5 SECTIONS · 18 PASSAGES", f_badge, (44, 118, 82), (250, 248, 242))
    draw.text(
        (W - 515, 112),
        "Beinecke Rare Book & Manuscript Library, Yale University",
        font=f_small,
        fill=(188, 178, 156),
    )

    # Helper to draw a Top-Row Card (width 840, height 912)
    def draw_top_card(
        x0: int,
        y0: int,
        cw: int,
        ch: int,
        accent: tuple[int, int, int],
        accent_bg: tuple[int, int, int],
        sec_label: str,
        passage: dict[str, Any],
        crop_frac: tuple[float, float, float, float],
        facts: list[str],
        t1_summary: str,
        t3_summary: str,
    ) -> None:
        x1, y1 = x0 + cw, y0 + ch
        draw.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=CARD_BG, outline=BORDER_MED, width=2)
        # Card top bar
        draw.rounded_rectangle((x0, y0, x1, y0 + 54), radius=14, fill=accent)
        draw.rectangle((x0, y0 + 36, x1, y0 + 54), fill=accent)
        draw.text((x0 + 18, y0 + 13), sec_label, font=f_sec, fill=(252, 250, 244))

        # High-res crop on left
        scan_im = Image.open(ROOT / passage["layer_a_facsimile_and_visuals"]["full_scan_path"])
        cropped = _crop_parchment_margin_clean(scan_im, crop_frac)
        img_box = (x0 + 18, y0 + 68, x0 + 356, y0 + 492)
        _paste_fit(canvas, cropped, img_box, border_col=accent, cover=True)
        # Caption strip under crop
        draw.rectangle((x0 + 18, y0 + 494, x0 + 356, y0 + 518), fill=CARD_ALT)
        draw.text(
            (x0 + 26, y0 + 497),
            f"Beinecke MS 408 · Folio {passage['folio']} · Hand {passage['hand']}",
            font=f_tiny,
            fill=INK_MID,
        )

        # Right side of crop: Verified Facts + Inline Miniatures
        rx = x0 + 372
        rw = x1 - rx - 18
        draw.rounded_rectangle((rx, y0 + 68, rx + rw, y0 + 318), radius=10, fill=accent_bg, outline=accent, width=1)
        draw.text((rx + 12, y0 + 78), "VERIFIED [T1] MEASUREMENTS", font=f_small_b, fill=accent)
        fy = y0 + 106
        for fct in facts:
            fy = _draw_wrapped(draw, (rx + 12, fy), f"• {fct}", f_small, INK_DARK, rw - 24, line_spacing=3, max_lines=2) + 5

        # Inline cited miniatures (3 crops side by side)
        draw.text((rx, y0 + 330), "CITED INLINE INGREDIENTS / LINKS:", font=f_tiny, fill=INK_MUTED)
        ings = passage["layer_a_facsimile_and_visuals"]["inline_visual_ingredients"][:3]
        mw = (rw - 16) // 3
        for idx, ing in enumerate(ings):
            mx0 = rx + idx * (mw + 8)
            my0 = y0 + 352
            mini_im = Image.open(ROOT / ing["mini_crop_path"])
            _paste_fit(canvas, mini_im, (mx0, my0, mx0 + mw, my0 + 136), border_col=BORDER_MED, cover=True)
            cap = ing["short_caption"]
            if _text_w(draw, cap, f_tiny) > mw:
                cap = cap[:14] + "…"
            draw.text((mx0 + 2, my0 + 141), cap, font=f_tiny, fill=INK_MID)

        # Bottom half: Layer B [T1] Natural English Box
        t1_y0 = y0 + 530
        t1_y1 = y0 + 776
        draw.rounded_rectangle((x0 + 18, t1_y0, x1 - 18, t1_y1), radius=10, fill=COL_RECIPE_T1_BG, outline=COL_RECIPE_T1, width=2)
        _draw_pill(draw, x0 + 30, t1_y0 + 10, "LAYER B · [T1 VERIFIED NATURAL-ENGLISH READING]", f_tiny, COL_RECIPE_T1, (252, 250, 245), pad_x=8, pad_y=4)
        _draw_wrapped(
            draw,
            (x0 + 30, t1_y0 + 44),
            t1_summary,
            f_body,
            INK_DARK,
            cw - 60,
            line_spacing=5,
            max_lines=8,
        )

        # Bottom strip: Layer C [T3] Bounded Guild Summary
        t3_y0 = y0 + 788
        t3_y1 = y1 - 16
        draw.rounded_rectangle((x0 + 18, t3_y0, x1 - 18, t3_y1), radius=10, fill=COL_RECIPE_T3_BG, outline=COL_RECIPE_T3, width=1)
        um = passage["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
        _draw_pill(
            draw,
            x0 + 30,
            t3_y0 + 8,
            f"LAYER C · [T3] ~1500 GUILD OVERLAY  (H = {um['mean_equivocation_bits']:.2f} bits · {um['top300_coverage_pct']:.1f}% matched)",
            f_tiny,
            COL_RECIPE_T3,
            (254, 251, 245),
            pad_x=8,
            pad_y=3,
        )
        _draw_wrapped(
            draw,
            (x0 + 30, t3_y0 + 38),
            t3_summary,
            f_small,
            INK_MID,
            cw - 60,
            line_spacing=4,
            max_lines=3,
        )

    # TOP ROW: 3 Cards (50r, 72v, 75r)
    p50 = p_by_scan["S100"]
    m50 = p50["layer_b_proven_operational_english"]["exact_verified_metrics"]
    draw_top_card(
        36, 174, 840, 912, COL_HERBAL, COL_HERBAL_BG,
        "I · HERBAL SECTION — Folio 50r (#1 Most Cited Plant)",
        p50, (0.06, 0.04, 0.94, 0.96),
        [
            f"{m50['n_clean_words']} clean words · {m50['n_qo_verbs']} action verbs · {m50['n_thermal_ops']} thermal steps",
            f"#1 Cited Plant: {m50['formulary_324_cited_recipes']} / 324 starred recipes ({m50['downstream_recipes_count']} codex links)",
            f"{m50['pct_t1_cross_act']:.1f}% cross-section stems · Book Ib blue-floral wash",
            "Zero invented species names (7.14-bit species barrier)",
        ],
        (
            "An intensely active Book Ib herbal workhorse: opens on 4 heated actions linking "
            "this blue-flowered branching herb straight to the cut roots on Folios 88v–89r & "
            "101v and tall jars on Folio 99v. Two heavy thermal stages (4 verbs/5 thermal, "
            "then 4 verbs/9 thermal) route it through the apothecary jars and into the "
            "blue-conduit bathhouse page on Folio 77r, closing with a 2-fold dosage cadence "
            "and 5-marker thermal finish feeding 206 starred recipes."
        ),
        (
            "Candidate ~1500 guild terms: peak heat (aestus ×5), whole herb (herba ×3), "
            "bark-rind (cortex ×3), quarter-arc (quadrans ×2). Exact species unknown."
        ),
    )

    p72 = p_by_scan["S133"]
    m72 = p72["layer_b_proven_operational_english"]["exact_verified_metrics"]
    draw_top_card(
        900, 174, 840, 912, COL_WHEEL, COL_WHEEL_BG,
        "II · CALENDAR WHEELS — Folio 72v (Scales / Libra)",
        p72, (0.14, 0.11, 0.92, 0.87),
        [
            f"{m72['n_clean_words']} clean words · {m72['n_clean_labels']} ring labels (13 inner, 11 outer)",
            f"10.5× operational surge: 72v (3.2%) → Jars (13.3%) → Recipes (33.9%)",
            f"Center month ink MEASURED LATER [T1] (DM = {m72['center_month_dm_joint']:.2f})",
            "0 action verbs on page · 52 timing & 55 cadence tokens",
        ],
        (
            "A pure nominal calendar index around the central balance scales: zero action "
            "verbs appear on Folio 72v itself. Instead, its 24 isolated ring labels and "
            "clauses index the cut roots and jars of Folios 88v–89r, 89v, 96r, and 102v "
            "alongside Rosettes Spheres R3/R5/R7. When its 29 rare stems travel into "
            "Pharmacy and Starred Recipes, scribes attach operational verbs at a 10.5× "
            "higher rate (q = 0.0032), proving real cross-section material indexing."
        ),
        (
            "Candidate ~1500 guild terms: emblem-node (signum ×9), flower-spike (spica ×6), "
            "winter-quadrant (hiems ×4), unidentified simple slot #14 (×5)."
        ),
    )

    p75 = p_by_scan["S136"]
    m75 = p75["layer_b_proven_operational_english"]["exact_verified_metrics"]
    draw_top_card(
        1764, 174, 840, 912, COL_BATH, COL_BATH_BG,
        "III · BATHHOUSE CONDUITS — Folio 75r (Quire 13)",
        p75, (0.08, 0.03, 0.92, 0.96),
        [
            f"{m75['n_clean_words']} clean words · {m75['n_qo_verbs']} action verbs · {m75['n_thermal_ops']} thermal steps",
            f"{m75['pct_t1_cross_act']:.1f}% cross-section stems · {m75['green_pool_wash_pct']:.1f}% green-pool wash",
            "2.04× closer to Bath-Conduit recipes than Rosettes map",
            "Unified Q1 hydro-thermal register across all 20 bath pages",
        ],
        (
            "The opening thermal engine of Quire 13: launches 12 active heated actions "
            "drawing vocabulary from the cut roots on Folio 101v, the operative herb on "
            "Folio 34r, and tall jars on Folio 99v. Four successive stages weave 2-fold, "
            "2-fold, and 6-fold dosage cadences around a 9-verb / 28-thermal-marker core "
            "repeatedly citing Folio 50r's blue herb and the jars on Folios 88v–89r & "
            "100v–101r, supplying Quire-20 thermal decoctions (CR147, CR149, CR167)."
        ),
        (
            "Candidate ~1500 guild terms: peak heat (aestus ×30), bark-rind (cortex ×10), "
            "warm compress (fomentum ×8), unidentified simple slot #28 (×8)."
        ),
    )

    # BOTTOM ROW: 2 Wide Flagship Cards (width 1272 each, height 912, y=1108..2020)
    by0, bh = 1108, 912

    # --- Card 4: Section IV — Nine-Sphere Rosettes Map (85v-86r) & Key Frame (66r) ---
    x0, cw = 36, 1272
    x1, y1 = x0 + cw, by0 + bh
    p159 = p_by_scan["S159"]
    p66 = p_by_scan["S120"]
    m159 = p159["layer_b_proven_operational_english"]["exact_verified_metrics"]
    m66 = p66["layer_b_proven_operational_english"]["exact_verified_metrics"]

    draw.rounded_rectangle((x0, by0, x1, y1), radius=14, fill=CARD_BG, outline=BORDER_MED, width=2)
    draw.rounded_rectangle((x0, by0, x1, by0 + 54), radius=14, fill=COL_HUB)
    draw.rectangle((x0, by0 + 36, x1, by0 + 54), fill=COL_HUB)
    draw.text(
        (x0 + 18, by0 + 13),
        "IV · NINE-SPHERE ROSETTES MAP (85v–86r) & ORIGINAL KEY FRAME (66r)",
        font=f_sec,
        fill=(252, 250, 244),
    )

    # Left visual pair: 85v-86r FULL 9-sphere map (contain so all 9 spheres show!) + 66r vertical 34-glyph original-ink margin strip
    im159 = Image.open(ROOT / p159["layer_a_facsimile_and_visuals"]["full_scan_path"])
    _paste_fit(canvas, _crop_parchment_margin_clean(im159, (0.04, 0.01, 0.98, 0.98)), (x0 + 18, by0 + 68, x0 + 540, by0 + 492), border_col=COL_HUB, bg=(26, 24, 22), cover=False)
    draw.rectangle((x0 + 18, by0 + 494, x0 + 540, by0 + 518), fill=CARD_ALT)
    draw.text((x0 + 26, by0 + 497), "Foldout 85v–86r · Complete 3×3 Nine-Sphere Map (West R3 Battlements)", font=f_tiny, fill=INK_MID)

    im66 = Image.open(ROOT / p66["layer_a_facsimile_and_visuals"]["full_scan_path"])
    # Crop specifically the left margin of 66r showing the 34-glyph original-ink column!
    _paste_fit(canvas, _crop_parchment_margin_clean(im66, (0.02, 0.04, 0.34, 0.94)), (x0 + 554, by0 + 68, x0 + 738, by0 + 492), border_col=COL_HERBAL, cover=True)
    draw.rectangle((x0 + 554, by0 + 494, x0 + 738, by0 + 518), fill=COL_HERBAL_BG)
    draw.text((x0 + 560, by0 + 497), "66r 34-Glyph Key [T1]", font=f_tiny, fill=COL_HERBAL)

    # Right facts + mini-crops
    rx = x0 + 754
    rw = x1 - rx - 18
    draw.rounded_rectangle((rx, by0 + 68, rx + rw, by0 + 342), radius=10, fill=COL_HUB_BG, outline=COL_HUB, width=1)
    draw.text((rx + 12, by0 + 78), "VERIFIED [T1] HUB & KEY-FRAME FACTS", font=f_small_b, fill=COL_HUB)
    facts4 = [
        f"85v–86r: {m159['n_clean_words']} words, {m159['n_clean_labels']} labels · 4/4 Ghibelline swallowtail merlons (p = {m159['swallowtail_p']:.4f})",
        f"2.12× Astral-Timed recipe lock over Bath recipes (F = 9.23, q = 0.00012)",
        f"66r: 34-glyph margin key is ORIGINAL INK (DM = {m66['margin_col_dm_joint']:.2f}); 33/34 ({m66['column_in_57v_ring_pct']:.1f}%) inside 57v's ring",
        f"66r bottom-left cursive gloss is LATER INK (DM = {m66['bottom_gloss_dm_joint']:.2f}); flanks excised Quire-8 (ff.59–64)",
    ]
    fy = by0 + 106
    for fct in facts4:
        fy = _draw_wrapped(draw, (rx + 12, fy), f"• {fct}", f_small, INK_DARK, rw - 24, line_spacing=3, max_lines=2) + 6

    # 4 mini-crops below facts
    draw.text((rx, by0 + 354), "LINKED FOLIOS ACROSS THE HUB:", font=f_tiny, fill=INK_MUTED)
    hub_minis = [
        ("atlas/assets/mini_crops/S115.jpg", "57v Key Ring"),
        ("atlas/assets/mini_crops/S125.jpg", "68v Wheel"),
        ("atlas/assets/mini_crops/S138.jpg", "76r Bath"),
        ("atlas/assets/mini_crops/S163.jpg", "88v–89r Jars"),
    ]
    mw4 = (rw - 24) // 4
    for idx, (mp, cap) in enumerate(hub_minis):
        mx0 = rx + idx * (mw4 + 8)
        _paste_fit(canvas, Image.open(ROOT / mp), (mx0, by0 + 374, mx0 + mw4, by0 + 492), border_col=BORDER_MED, cover=True)
        draw.text((mx0 + 2, by0 + 497), cap, font=f_tiny, fill=INK_MID)

    # Bottom Layer B & C boxes for Card 4
    draw.rounded_rectangle((x0 + 18, by0 + 530, x1 - 18, by0 + 776), radius=10, fill=COL_RECIPE_T1_BG, outline=COL_RECIPE_T1, width=2)
    _draw_pill(draw, x0 + 30, by0 + 540, "LAYER B · [T1 VERIFIED NATURAL-ENGLISH READING — HUB & KEY FRAME]", f_tiny, COL_RECIPE_T1, (252, 250, 245), pad_x=8, pad_y=4)
    _draw_wrapped(
        draw,
        (x0 + 30, by0 + 574),
        (
            "Foldout 85v–86r drops to zero action verbs, operating as a grand nine-sphere "
            "architectural switchboard (24 timing and 21 cadence anchors) routing between "
            "astronomical wheels (68r–68v), bathhouse conduits (76r, 79r), and apothecary "
            "jars (88r–89v, 101v) while feeding Astral-Timed recipes at 2.12× enrichment. "
            "Paired with Folio 57v across the excised 12-page Quire-8 key booklet (ff.59–64), "
            "Folio 66r's contemporary-ink 34-glyph column indexes 301 words of heated "
            "commentary (29 action verbs, 69 thermal markers) tying Rosettes Spheres R3–R6, "
            "Folio 50r's blue herb, and Folio 88v–89r's jars directly into Quire 20."
        ),
        f_body,
        INK_DARK,
        cw - 60,
        line_spacing=5,
        max_lines=8,
    )

    draw.rounded_rectangle((x0 + 18, by0 + 788, x1 - 18, y1 - 16), radius=10, fill=COL_RECIPE_T3_BG, outline=COL_RECIPE_T3, width=1)
    u159 = p159["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
    u66 = p66["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
    _draw_pill(
        draw,
        x0 + 30,
        by0 + 796,
        f"LAYER C · [T3] ~1500 GUILD OVERLAY  (85v–86r H = {u159['mean_equivocation_bits']:.2f}b · 66r H = {u66['mean_equivocation_bits']:.2f}b)",
        f_tiny,
        COL_RECIPE_T3,
        (254, 251, 245),
        pad_x=8,
        pad_y=3,
    )
    _draw_wrapped(
        draw,
        (x0 + 30, by0 + 826),
        (
            "85v–86r candidate checkpoints: emblem-node (signum ×3), spoon-dose (cochlear ×3), "
            "sieve-sift (cribra ×2), make-form (fiat). 66r distillation index: quarter-arc "
            "(quadrans ×7), still-helm (alembicus ×5), sprinkle (sparge ×4), peak heat (aestus ×4). "
            "Recovering the missing 12-page Quire-8 booklet would unlock ~68% of recipe tokens below 1 bit."
        ),
        f_small,
        INK_MID,
        cw - 60,
        line_spacing=4,
        max_lines=3,
    )

    # --- Card 5: Section V — Pharmaceutical Jars & Cut Roots (88v-89r + 99r inset) ---
    x0, cw = 1332, 1272
    x1, y1 = x0 + cw, by0 + bh
    p163 = p_by_scan["S163"]
    p176 = p_by_scan["S176"]
    m163 = p163["layer_b_proven_operational_english"]["exact_verified_metrics"]
    m176 = p176["layer_b_proven_operational_english"]["exact_verified_metrics"]

    draw.rounded_rectangle((x0, by0, x1, y1), radius=14, fill=CARD_BG, outline=BORDER_MED, width=2)
    draw.rounded_rectangle((x0, by0, x1, by0 + 54), radius=14, fill=COL_PHARM)
    draw.rectangle((x0, by0 + 36, x1, by0 + 54), fill=COL_PHARM)
    draw.text(
        (x0 + 18, by0 + 13),
        "V · PHARMACEUTICAL JARS & CUT ROOTS — Spread 88v–89r (& Folio 99r)",
        font=f_sec,
        fill=(252, 250, 244),
    )

    # Wide crop of 88v-89r FULL 4-panel spread (contain so all 4 panels & jar columns show!)
    im163 = Image.open(ROOT / p163["layer_a_facsimile_and_visuals"]["full_scan_path"])
    _paste_fit(canvas, _crop_parchment_margin_clean(im163, (0.01, 0.01, 0.99, 0.99)), (x0 + 18, by0 + 68, x0 + 738, by0 + 362), border_col=COL_PHARM, bg=(28, 25, 22), cover=False)
    draw.rectangle((x0 + 18, by0 + 364, x0 + 738, by0 + 388), fill=CARD_ALT)
    draw.text((x0 + 26, by0 + 367), "Foldout 88v–89r · Complete 4-Panel Spread of Tall Jars & Cut-Root Shelves", font=f_tiny, fill=INK_MID)

    # Mini strip of 4 cited links under the wide spread
    draw.text((x0 + 18, by0 + 396), "COMPANION PHARMACEUTICAL SPREADS & CITED SOURCES:", font=f_tiny, fill=INK_MUTED)
    pharm_minis = [
        ("atlas/assets/mini_crops/S176.jpg", "99r Red Jars"),
        ("atlas/assets/mini_crops/S179.jpg", "100v–101r Jars"),
        ("atlas/assets/mini_crops/S180.jpg", "101v Cut Roots"),
        ("atlas/assets/mini_crops/S159.jpg", "85v–86r Map"),
        ("atlas/assets/mini_crops/S128.jpg", "70v Wheel"),
    ]
    mw5 = (720 - 32) // 5
    for idx, (mp, cap) in enumerate(pharm_minis):
        mx0 = x0 + 18 + idx * (mw5 + 8)
        _paste_fit(canvas, Image.open(ROOT / mp), (mx0, by0 + 414, mx0 + mw5, by0 + 494), border_col=BORDER_MED, cover=True)
        draw.text((mx0 + 2, by0 + 497), cap, font=f_tiny, fill=INK_MID)

    # Right side facts box for Section V
    rx = x0 + 754
    rw = x1 - rx - 18
    draw.rounded_rectangle((rx, by0 + 68, rx + rw, by0 + 516), radius=10, fill=COL_PHARM_BG, outline=COL_PHARM, width=1)
    draw.text((rx + 12, by0 + 78), "VERIFIED [T1] PHARMACY & JAR METRICS", font=f_small_b, fill=COL_PHARM)
    facts5 = [
        f"88v–89r: {m163['n_clean_words']} clean words · {m163['n_clean_labels']} isolated labels (7 Tall-Jar, 26 Cut-Organ)",
        f"Tall-Jar labels carry {m163['section_jar_tall_core_pct']:.1f}% tall-core masthead forms vs {m163['section_organ_tall_core_pct']:.1f}% on cut organs (p = 0.0104)",
        f"Supplies 220 / 324 starred recipes · {m163['n_thermal_ops']} thermal markers",
        f"99r (inset): {m176['n_clean_words']} words, 15 labels (5 Jar, 10 Organ), {m176['n_thermal_ops']} thermal markers, supplies 50 recipes",
        "Early pedestal jars (flare 1.60×) vs late banded sleeves (flare 1.15×)",
        "Zero invented apothecary drug or plant species names",
    ]
    fy = by0 + 106
    for fct in facts5:
        fy = _draw_wrapped(draw, (rx + 12, fy), f"• {fct}", f_small, INK_DARK, rw - 24, line_spacing=3, max_lines=2) + 8

    # Bottom Layer B & C boxes for Card 5
    draw.rounded_rectangle((x0 + 18, by0 + 530, x1 - 18, by0 + 776), radius=10, fill=COL_RECIPE_T1_BG, outline=COL_RECIPE_T1, width=2)
    _draw_pill(draw, x0 + 30, by0 + 540, "LAYER B · [T1 VERIFIED NATURAL-ENGLISH READING — PHARMACY SUPPLY]", f_tiny, COL_RECIPE_T1, (252, 250, 245), pad_x=8, pad_y=4)
    _draw_wrapped(
        draw,
        (x0 + 30, by0 + 574),
        (
            "Foldout 88v–89r serves as the codex's central apothecary shelf catalog: its "
            "7 tall-jar labels and 26 cut-root labels pair directly with 195 words of "
            "compounding prose. Opening with a vessel-and-organ pairing tied to Rosettes "
            "Sphere R5 and Folios 100v–101r & 101v, it steps through a 2-fold dosage "
            "cadence and three heated blocks (6, 2, and 6 thermal markers) linking "
            "calendar wheels (65r, 67v, 70v) and companion jars (89v, 99v, 100v–101r). "
            "Alongside Folio 99r's 56-thermal-marker lathe-turned jar catalog, these "
            "spreads feed 220+ starred recipes in Quire 20."
        ),
        f_body,
        INK_DARK,
        cw - 60,
        line_spacing=5,
        max_lines=8,
    )

    draw.rounded_rectangle((x0 + 18, by0 + 788, x1 - 18, y1 - 16), radius=10, fill=COL_RECIPE_T3_BG, outline=COL_RECIPE_T3, width=1)
    u163 = p163["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
    u176 = p176["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
    _draw_pill(
        draw,
        x0 + 30,
        by0 + 796,
        f"LAYER C · [T3] ~1500 GUILD OVERLAY  (88v–89r H = {u163['mean_equivocation_bits']:.2f}b · 99r H = {u176['mean_equivocation_bits']:.2f}b)",
        f_tiny,
        COL_RECIPE_T3,
        (254, 251, 245),
        pad_x=8,
        pad_y=3,
    )
    _draw_wrapped(
        draw,
        (x0 + 30, by0 + 826),
        (
            "88v–89r candidate shelf inventory: flower-spikes (spica ×12), pared bark-rind "
            "(cortex ×4), unidentified simple slot #23 (×4), emblem-node (signum ×2). "
            "99r adds still-helm distillation (alembicus ×4) with bark-rind (cortex ×7) — "
            "exact botanical species remain behind the 7.14-bit Automorphism Barrier."
        ),
        f_small,
        INK_MID,
        cw - 60,
        line_spacing=4,
        max_lines=3,
    )

    # Archival Footer Banner
    draw.rectangle((0, H - 118, W, H), fill=FOOTER_BG)
    draw.rectangle((0, H - 118, W, H - 114), fill=(196, 154, 72))
    draw.text(
        (40, H - 96),
        f"Archival Facsimile Attribution: The Voynich Manuscript ({BEINECKE_CREDIT})",
        font=f_foot_b,
        fill=(248, 242, 228),
    )
    draw.text(
        (40, H - 68),
        f"Official Digital Collection: {BEINECKE_URL}",
        font=f_foot,
        fill=(196, 206, 222),
    )
    draw.text(
        (40, H - 38),
        "Honest Scientific Boundary: Operational flow, action counts, ink forensics & cross-folio links are [T1] verified; individual ~1500 guild terms are [T3] candidates & plant species stay behind the 7.14-bit barrier.",
        font=f_small,
        fill=(216, 198, 158),
    )

    PUB_PLATES_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = OUT_PLATE_5SEC.with_suffix(".tmp.png")
    canvas.save(tmp_path, format="PNG", optimize=True)
    os.replace(tmp_path, OUT_PLATE_5SEC)


# ---------------------------------------------------------------------------
# Plate 2: 5 Quire-20 Starred Recipes — [T1] vs [T3] Side-by-Side (2640 x 2240 RGB)
# ---------------------------------------------------------------------------


def build_plate_starred_recipes(
    passages: list[dict[str, Any]],
    src: dict[str, Any],
) -> None:
    W, H = 2640, 2240
    canvas = Image.new("RGB", (W, H), BG_VELLUM)
    draw = ImageDraw.Draw(canvas)

    recipes = [p for p in passages if p["passage_type"] == "starred_recipe"]
    form_by_rid = {r["recipe_id"]: r for r in src["formulary"]["recipes"]}
    barrier_bits = float(
        src["quire8"]["part_b_shannon_identifiability"]["bootstrap_cis_10k"][
            "rare_act1_botanical_species"
        ]["mean"]
    )

    # Index exact word bboxes from corpus_v4 for crisp parchment recipe strips
    wid_to_bbox: dict[str, list[int]] = {}
    for pdata in src["corpus_v4"]["pages"].values():
        for ln in pdata["lines"]:
            for w in ln["words"]:
                wid_to_bbox[w["word_id"]] = w["bbox"]

    f_title = _load_font(36, bold=True, serif=True)
    f_sub = _load_font(20, bold=False)
    f_colhdr = _load_font(17, bold=True)
    f_rid = _load_font(22, bold=True, serif=True)
    f_body = _load_font(17, bold=False)
    f_body_b = _load_font(17, bold=True)
    f_small = _load_font(14, bold=False)
    f_small_b = _load_font(14, bold=True)
    f_tiny = _load_font(13, bold=True)
    f_foot = _load_font(16, bold=False)
    f_foot_b = _load_font(16, bold=True)

    # Header Banner
    draw.rectangle((0, 0, W, 146), fill=HEADER_BG)
    draw.rectangle((0, 142, W, 146), fill=(196, 154, 72))
    draw.text(
        (36, 22),
        "BEINECKE MS 408 · QUIRE-20 STARRED RECIPES: VERIFIED ENGLISH [T1] vs. ~1500 GUILD READING [T3]",
        font=f_title,
        fill=(250, 246, 236),
    )
    draw.text(
        (36, 78),
        "Real Parchment Strips · Inline Plant & Jar Miniatures · Exact Verified Word/Verb/Thermal Counts · Explicit Equivocation Uncertainty Bars",
        font=f_sub,
        fill=(214, 206, 188),
    )
    _draw_pill(draw, W - 390, 26, "5 FLAGSHIP RECIPES · V19", f_colhdr, (186, 134, 42), (24, 28, 34))
    draw.text(
        (W - 390, 108),
        "Zero Invented Species · Exact Phase 14–18 Parity",
        font=f_small,
        fill=(192, 182, 162),
    )

    # Column header band
    c1_x0, c1_x1 = 36, 706
    c2_x0, c2_x1 = 720, 1608
    c3_x0, c3_x1 = 1622, 2604
    draw.rounded_rectangle((c1_x0, 158, c1_x1, 196), radius=8, fill=(52, 58, 68))
    draw.text((c1_x0 + 16, 167), "LAYER A · PARCHMENT STRIP & INLINE MINIATURES", font=f_colhdr, fill=(248, 244, 236))
    draw.rounded_rectangle((c2_x0, 158, c2_x1, 196), radius=8, fill=COL_RECIPE_T1)
    draw.text((c2_x0 + 16, 167), "LAYER B · [T1 VERIFIED] NATURAL-ENGLISH OPERATIONAL READING", font=f_colhdr, fill=(248, 250, 246))
    draw.rounded_rectangle((c3_x0, 158, c3_x1, 196), radius=8, fill=COL_RECIPE_T3)
    draw.text((c3_x0 + 16, 167), "LAYER C · [T3 CANDIDATE] ~1500 APOTHECARY GUILD READING & H-BIT BAR", font=f_colhdr, fill=(254, 250, 242))

    # 5 Stacked Recipe Rows (y=206..2108, row_h=370, gap=13 -> 5*370+4*13=1902 -> ends 2108)
    row_h = 370
    row_gap = 13
    y_start = 206

    for idx, p in enumerate(recipes):
        ry0 = y_start + idx * (row_h + row_gap)
        ry1 = ry0 + row_h
        rid = p["recipe_id"]
        rf = form_by_rid[rid]
        m = p["layer_b_proven_operational_english"]["exact_verified_metrics"]
        um = p["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
        is_red = p["star_pigment_code"] == "red_painted"
        star_col = COL_RED_STAR if is_red else COL_OCHRE_STAR

        # Row backdrop
        draw.rounded_rectangle((c1_x0, ry0, c3_x1, ry1), radius=12, fill=CARD_BG, outline=BORDER_MED, width=2)

        # ---- COL 1: Metadata + Real Parchment Strip + 4 Inline Miniatures ----
        # Star emblem & title
        _draw_eight_point_star(draw, c1_x0 + 28, ry0 + 28, 16, 7, star_col, INK_DARK)
        draw.text(
            (c1_x0 + 52, ry0 + 13),
            f"{rid}  ·  Folio {p['folio']}  ·  {p['star_color']}  (Hand {p['hand']})",
            font=f_rid,
            fill=INK_DARK,
        )
        draw.text(
            (c1_x0 + 52, ry0 + 42),
            p["protocol_family"],
            font=f_small_b,
            fill=star_col,
        )

        # Compact metric pills
        px = c1_x0 + 14
        py = ry0 + 66
        px = _draw_pill(draw, px, py, f"{m['n_clean_words']} words", f_tiny, CARD_ALT, INK_DARK, BORDER_MED, 7, 3) + 6
        px = _draw_pill(draw, px, py, f"{m['n_qo_verbs']} -qo verbs", f_tiny, COL_BATH_BG, COL_BATH, COL_BATH, 7, 3) + 6
        px = _draw_pill(draw, px, py, f"{m['n_thermal_ops']} thermal", f_tiny, COL_PHARM_BG, COL_PHARM, COL_PHARM, 7, 3) + 6
        if m["doubled_repeats"]:
            rep_tok = m["doubled_repeats"][0]["pair"]
            _draw_pill(draw, px, py, f"×2: {rep_tok}", f_tiny, (254, 224, 224), COL_RED_STAR, COL_RED_STAR, 7, 3)
        else:
            _draw_pill(draw, px, py, f"{m['n_cadence_closers']} closers", f_tiny, COL_HUB_BG, COL_HUB, COL_HUB, 7, 3)

        # Crop REAL high-res parchment recipe strip (with star!)
        scan_im = Image.open(ROOT / p["layer_a_facsimile_and_visuals"]["full_scan_path"])
        sw, sh = scan_im.size
        xs, ys, x2s, y2s = [], [], [], []
        sx, sy = rf["star_coords"]
        xs.append(max(0, sx - 42))
        ys.append(max(0, sy - 34))
        x2s.append(min(sw, sx + 42))
        y2s.append(min(sh, sy + 34))
        for tok in rf["tokens"]:
            bb = wid_to_bbox.get(tok["word_id"])
            if bb:
                x, y, w, h = bb
                xs.append(max(0, x - 10))
                ys.append(max(0, y - 10))
                x2s.append(min(sw, x + w + 12))
                y2s.append(min(sh, y + h + 12))
        strip = scan_im.crop((min(xs), min(ys), max(x2s), max(y2s)))
        _paste_fit(canvas, strip, (c1_x0 + 14, ry0 + 100, c1_x1 - 14, ry0 + 226), border_col=star_col, bg=(232, 223, 206), cover=False)

        # 4 Inline Cited Miniatures
        draw.text((c1_x0 + 14, ry0 + 232), "INLINE CITED PLANTS, JARS & WHEELS:", font=f_tiny, fill=INK_MUTED)
        ings = p["layer_a_facsimile_and_visuals"]["inline_visual_ingredients"][:4]
        mw = (c1_x1 - c1_x0 - 28 - 24) // 4
        for j, ing in enumerate(ings):
            mx0 = c1_x0 + 14 + j * (mw + 8)
            _paste_fit(canvas, Image.open(ROOT / ing["mini_crop_path"]), (mx0, ry0 + 252, mx0 + mw, ry0 + 340), border_col=BORDER_MED, cover=True)
            cap = ing["short_caption"]
            if _text_w(draw, cap, f_tiny) > mw:
                cap = cap[:15] + "…"
            draw.text((mx0 + 2, ry0 + 344), cap, font=f_tiny, fill=INK_MID)

        # ---- COL 2: Layer B [T1] Verified Natural-English Operational Reading ----
        draw.rounded_rectangle((c2_x0, ry0 + 10, c2_x1, ry1 - 10), radius=10, fill=COL_RECIPE_T1_BG, outline=COL_RECIPE_T1, width=2)
        _draw_pill(
            draw,
            c2_x0 + 12,
            ry0 + 18,
            f"[T1 VERIFIED STRUCTURE]  ·  {m['pct_t1_operator']:.0f}% Operators  ·  {m['pct_t1_cross_act']:.1f}% Cross-Act Stems",
            f_tiny,
            COL_RECIPE_T1,
            (252, 250, 246),
            pad_x=8,
            pad_y=3,
        )
        _draw_wrapped(
            draw,
            (c2_x0 + 14, ry0 + 50),
            _strip_md(p["layer_b_proven_operational_english"]["narrative_translation"]),
            f_body,
            INK_DARK,
            (c2_x1 - c2_x0) - 28,
            line_spacing=5,
            max_lines=12,
        )

        # ---- COL 3: Layer C [T3] ~1500 Guild Candidate Reading + H Equivocation Meter ----
        draw.rounded_rectangle((c3_x0, ry0 + 10, c3_x1, ry1 - 10), radius=10, fill=COL_RECIPE_T3_BG, outline=COL_RECIPE_T3, width=2)
        _draw_pill(
            draw,
            c3_x0 + 12,
            ry0 + 18,
            f"[T3 CANDIDATE OVERLAY]  ·  Top-300 Match: {um['n_top300_matched']}/{um['n_clean_words']} ({um['top300_coverage_pct']:.1f}%)",
            f_tiny,
            COL_RECIPE_T3,
            (254, 251, 245),
            pad_x=8,
            pad_y=3,
        )
        _draw_wrapped(
            draw,
            (c3_x0 + 14, ry0 + 50),
            _strip_md(p["layer_c_guild_candidate_reading"]["guild_reading_english"]),
            f_body,
            INK_DARK,
            (c3_x1 - c3_x0) - 28,
            line_spacing=5,
            max_lines=9,
        )

        # Visual Equivocation Uncertainty Bar at bottom of Col 3
        bar_y0 = ry1 - 88
        bar_x0 = c3_x0 + 14
        bar_x1 = c3_x1 - 14
        draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, ry1 - 16), radius=8, fill=CARD_BG, outline=BORDER_MED, width=1)
        mean_h = um["mean_equivocation_bits"]
        geom_syn = um["geom_mean_effective_synonyms"]
        draw.text(
            (bar_x0 + 10, bar_y0 + 7),
            f"Honest Uncertainty Meter: Mean H = {mean_h:.2f} bits (~{geom_syn:.1f} eff. candidates/stem)  |  Species Barrier = {barrier_bits:.2f} bits",
            font=f_small_b,
            fill=INK_DARK,
        )
        # Draw horizontal gauge 0..8 bits
        gx0, gx1 = bar_x0 + 12, bar_x1 - 12
        gy0, gy1 = bar_y0 + 34, bar_y0 + 52
        draw.rounded_rectangle((gx0, gy0, gx1, gy1), radius=5, fill=(232, 227, 216), outline=BORDER_SOFT, width=1)
        fill_w = int((gx1 - gx0) * min(1.0, mean_h / 8.0))
        bar_col = (204, 134, 26) if mean_h < 5.3 else (196, 86, 30)
        draw.rounded_rectangle((gx0, gy0, gx0 + fill_w, gy1), radius=5, fill=bar_col)
        # Print H value inside bar cleanly
        draw.text((gx0 + 10, gy0 + 1), f"H = {mean_h:.2f} bits", font=f_tiny, fill=(254, 252, 248))
        # Vertical 7.14-bit Automorphism Barrier line
        bx = gx0 + int((gx1 - gx0) * (barrier_bits / 8.0))
        draw.line((bx, gy0 - 4, bx, gy1 + 4), fill=COL_BARRIER_RED, width=3)
        # Scale ticks 0, 2, 4, 6, 8
        for tick in (0, 2, 4, 6, 8):
            tx = gx0 + int((gx1 - gx0) * (tick / 8.0))
            lbl = f"{tick}b"
            tw = _text_w(draw, lbl, f_tiny)
            draw.text((max(gx0, min(gx1 - tw, tx - tw // 2)), gy1 + 3), lbl, font=f_tiny, fill=INK_MUTED)
        draw.text((bx + 6, gy0 + 1), "7.14b barrier", font=f_tiny, fill=COL_BARRIER_RED)

    # Archival Footer Banner
    draw.rectangle((0, H - 116, W, H), fill=FOOTER_BG)
    draw.rectangle((0, H - 116, W, H - 112), fill=(196, 154, 72))
    draw.text(
        (36, H - 96),
        f"Archival Facsimile Attribution: The Voynich Manuscript ({BEINECKE_CREDIT})",
        font=f_foot_b,
        fill=(248, 242, 228),
    )
    draw.text(
        (36, H - 68),
        f"Official Yale Beinecke Portal: {BEINECKE_URL}",
        font=f_foot,
        fill=(196, 206, 222),
    )
    draw.text(
        (36, H - 38),
        "Scientific Firewall: Layer B operational grammar, counts, repeats & cited folios are [T1] verified; Layer C ~1500 apothecary terms are [T3] candidates bounded by H equivocation & the 7.14-bit species barrier.",
        font=f_small,
        fill=(216, 198, 158),
    )

    PUB_PLATES_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = OUT_PLATE_RECIPES.with_suffix(".tmp.png")
    canvas.save(tmp_path, format="PNG", optimize=True)
    os.replace(tmp_path, OUT_PLATE_RECIPES)


# ---------------------------------------------------------------------------
# Reader Guide Markdown (VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md)
# ---------------------------------------------------------------------------


def build_reader_guide_markdown(
    passages: list[dict[str, Any]],
    barrier_bits: float,
) -> str:
    lines: list[str] = []
    lines.append("# The Voynich Manuscript (*Beinecke MS 408*): Illustrated Human-Readable Reader's Guide (v19)")
    lines.append("")
    lines.append(
        f"> **Archival Attribution:** All manuscript facsimiles, folio crops, and inline visual "
        f"ingredients are reproduced from **The Voynich Manuscript ({BEINECKE_CREDIT})**. "
        f"Official digital repository: <{BEINECKE_URL}>."
    )
    lines.append("")
    lines.append(
        "> **Two-Layer Scientific Reading Standard (Zero Hallucination):** Every one of the **18 showcase "
        "passages** below separates what is empirically verified from what remains boundedly experimental:"
    )
    lines.append(
        "> - **Layer A — Facsimile & Inline Visual Ingredients:** Exact manuscript scan, observed visual "
        "elements, and inline miniature crops of the actual plants, jars, baths, and calendar wheels cited in the text."
    )
    lines.append(
        f"> - **Layer B — `{T1_TAG}`:** Vivid, fluent natural-English operational translations built strictly "
        "from verified Phase 14–18 structural proofs (exact word counts, action verbs, thermal markers, dosage "
        "repeats, forensic ink dating, and cross-section folio links). **Zero invented plant species names.**"
    )
    lines.append(
        f"> - **Layer C — `{T3_TAG}`:** Readable ~1500 Northern Italian apothecary guild candidate readings "
        f"from Phase 18's Optimal-Transport Top-300 dictionary, paired with an **Honest Scientific Boundary Box** "
        f"reporting exact mean synonym equivocation (`H` bits) and the **`{barrier_bits:.2f}`-bit Automorphism "
        "Barrier** locking exact botanical species names until the excised 12-page Quire-8 key (`Folios 59–64`) "
        "or a contemporary archival sister glossary is discovered."
    )
    lines.append("")

    # Visual Overview Plates
    lines.append("## Flagship Visual Plates")
    lines.append("")
    lines.append("1. **Five-Section Human-Readable Illustrated Spread (`2640 × 2160`):** `public_edition/plates/v19_voynich_5section_human_reading_spread.png`")
    lines.append("2. **Quire-20 Starred Recipes: Verified Operational English `[T1]` vs. ~1500 Guild Reading `[T3]` (`2640 × 2240`):** `public_edition/plates/v19_starred_recipes_human_vs_guild_reading.png`")
    lines.append("")

    # Master 18-Passage Concordance Table
    lines.append("## Master Index of the 18 Showcase Passages")
    lines.append("")
    lines.append("| ID | Section | Folio / Recipe | Hand | Clean Words | `-qo` Verbs | Thermal Ops | Top-300 Match | Mean `H` (bits) | Signature Verified Highlight `[T1]` |")
    lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")

    short_highlights = {
        "P01": "Right-margin note measured later ink (DM = 4.64); feeds 37 recipes",
        "P02": "Bulbous-root rust-spiked Book Ia herb (19.1% red); feeds 14 recipes",
        "P03": "#1 most cited plant in MS 408 (206/324 recipes; 215 codex links)",
        "P04": "4×17 repeating key ring (z = +6.73); front cover of Quire-8 frame",
        "P05": "3-panel radial star-wheel foldout; 39 clean labels; feeds 79 recipes",
        "P06": "10.5× operational surge (q = 0.0032); center month ink LATER (DM = 13.02)",
        "P07": "Opening Quire-13 conduit bath (68 verbs, 137 thermal, 8.6% green wash)",
        "P08": "Green-pool immersion bath (66 verbs, 121 thermal, 77.3% cross-act)",
        "P09": "Blue-conduit bath (71 verbs) directly before 84v|85r genre cliff",
        "P10": "4/4 Ghibelline swallowtail merlons (p = 0.0138); 2.12× Astral-Timed lock",
        "P11": "34-glyph key column ORIGINAL ink (DM = 2.75, 97.1% in 57v) vs gloss (10.82)",
        "P12": "81.8% tall-core jar labels vs 61.5% cut organs; supplies 220 recipes",
        "P13": "Lathe-turned red-banded jars (56 thermal markers); supplies 50 recipes",
        "P14": "Red Star · Plant+Jar protocol · doubled thaqo thaqo (×2) repeat",
        "P15": "Red Star · Bath-Conduit decoction (10 verbs) · doubled ef ef (×2)",
        "P16": "Ochre Star · Astral-Timed procedure (51.7% thermal, 31.8% astral)",
        "P17": "Ochre Star · Plant+Jar compounding (50.0% botanical stem share)",
        "P18": "Red Star · 34.8% verb density · iconic doubled thaqo thaqo (×2)",
    }

    for p in passages:
        m = p["layer_b_proven_operational_english"]["exact_verified_metrics"]
        u = p["layer_c_guild_candidate_reading"]["uncertainty_metrics"]
        fol_col = (
            f"**{p['recipe_id']}** (Folio {p['folio']})"
            if p["passage_type"] == "starred_recipe"
            else f"Folio **{p['folio']}**"
        )
        lines.append(
            f"| {p['passage_id']} | {p['section_title'].split('—')[-1].strip()} | {fol_col} | {p['hand']} "
            f"| {m['n_clean_words']} | {m['n_qo_verbs']} | {m['n_thermal_ops']} "
            f"| {u['n_top300_matched']}/{u['n_clean_words']} ({u['top300_coverage_pct']:.1f}%) "
            f"| {u['mean_equivocation_bits']:.2f} | {short_highlights[p['passage_id']]} |"
        )
    lines.append("")

    # Detailed Passage-by-Passage Reader Guide Grouped by Section
    current_sec = None
    for p in passages:
        if p["section_id"] != current_sec:
            current_sec = p["section_id"]
            lines.append("---")
            lines.append("")
            lines.append(f"## {p['section_title']}")
            lines.append("")

        la = p["layer_a_facsimile_and_visuals"]
        lb = p["layer_b_proven_operational_english"]
        lc = p["layer_c_guild_candidate_reading"]
        m = lb["exact_verified_metrics"]
        u = lc["uncertainty_metrics"]

        lines.append(f"### {p['passage_id']}. {p['title']}")
        lines.append("")

        # Layer A
        lines.append("#### Layer A — Facsimile & Inline Visual Ingredients")
        lines.append(f"- **Manuscript Facsimile:** `{la['thumb_path']}` (miniature crop: `{la['mini_crop_path']}`) — *{la['archival_credit']}*.")
        lines.append(f"- **Observed Manuscript Page:** {la['visual_description']}")
        if la["inline_visual_ingredients"]:
            ing_str = "; ".join(
                f"{ing['human_label']} (`{ing['mini_crop_path']}`)"
                for ing in la["inline_visual_ingredients"][:6]
            )
            lines.append(f"- **Cited Inline Visual Links:** {ing_str}.")
        lines.append("")

        # Layer B
        lines.append(f"#### Layer B — Fluent Natural-English Operational Translation (`{lb['epistemic_tag']}`)")
        lines.append(f"**Headline:** {lb['headline']}")
        lines.append("")
        lines.append(lb["narrative_translation"])
        lines.append("")
        lines.append("**Verified Step-by-Step Operational Flow:**")
        for st in lb["step_by_step"]:
            lines.append(f"{st['step_num']}. **{st['stage_label']}** *({st['confidence_tag']})* — {st['human_sentence']}")
        lines.append("")
        lines.append("**Verified Forensic & Quantitative Highlights:**")
        for fh in lb["forensic_highlights"]:
            lines.append(f"- {fh}")
        lines.append(
            f"- **Exact Verified Counts:** {m['n_clean_words']} clean words, {m['n_lines']} lines, "
            f"{m['n_qo_verbs']} active `-qo` verbs, {m['n_thermal_ops']} thermal markers, "
            f"{m['pct_t1_operator']:.1f}% grounded operators, {m['pct_t1_cross_act']:.1f}% cross-section stems."
        )
        lines.append("")

        # Layer C
        lines.append(f"#### Layer C — Experimental ~1500 Northern Italian Apothecary Guild Reading (`{lc['epistemic_tag']}`)")
        lines.append(f"> {lc['guild_reading_english']}")
        lines.append("")
        if lc["top_matched_guild_terms"]:
            top_str = ", ".join(
                f"*{t['display_term']}* ({t['english_gloss']}, ×{t['occurrences']}, H={t['equivocation_bits']:.2f}b)"
                for t in lc["top_matched_guild_terms"][:5]
            )
            lines.append(f"- **Top Matched Phase 18 Guild Terms:** {top_str}.")
        lines.append("")
        lines.append(f"> **Honest Scientific Boundary Box (`H = {u['mean_equivocation_bits']:.2f}` bits · `~{u['geom_mean_effective_synonyms']:.1f}` effective candidates/stem):** {lc['honest_scientific_boundary_box']}")
        lines.append("")

    # Closing Attribution & Methodological Honesty Note
    lines.append("---")
    lines.append("")
    lines.append("## Archival Attribution & Epistemic Charter")
    lines.append("")
    lines.append(
        f"- **Repository Credit:** The Voynich Manuscript (**{BEINECKE_CREDIT}**), digitized at <{BEINECKE_URL}>."
    )
    lines.append(
        "- **Two-Chamber Scientific Discipline:** All quantitative metrics in this Public Edition "
        "are fused read-only from the frozen blind proof vault (`data/v14/` through `data/v18/`), "
        "preserving zero contamination and 100% parity with the 638 blind statistical tests."
    )
    lines.append(
        f"- **Why Exact Plant Species Remain Unnamed:** Phase 18's Shannon Identifiability Theorem "
        f"indicates that while operational and functional drivers collapse to `1.03` bits/token, rare "
        f"Herbal species nouns sit behind a **`{barrier_bits:.2f}`-bit Automorphism Barrier**. "
        "Naming specific modern species without recovering the excised 12-page Quire-8 key "
        "(`Folios 59–64`) or an external archival glossary would be pareidolia, not science."
    )
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main Driver
# ---------------------------------------------------------------------------


def main() -> None:
    t0 = time.time()
    print("[v19-human-translator] Loading verified Phase 14–18 upstream data (read-only)...")
    src = load_upstream_sources()
    eng = TruthHarnessEngine()

    print("[v19-human-translator] Building 18 vivid human-readable showcase passages...")
    passages = build_all_18_passages(src, eng)

    print("[v19-human-translator] Running zero-leak / zero-hallucination self-audit...")
    audit = audit_passages(passages)

    barrier_bits = float(
        src["quire8"]["part_b_shannon_identifiability"]["bootstrap_cis_10k"][
            "rare_act1_botanical_species"
        ]["mean"]
    )
    v18_mean_h = float(
        src["vdict"]["real_manuscript_alignment"]["equivocation_summary"]["overall_mean_bits"]
    )

    payload = {
        "metadata": {
            "phase": "Phase 19 Track #1 (human-translator-v19)",
            "edition": "Public Human-Readable Illustrated Edition of The Voynich Manuscript (Beinecke MS 408)",
            "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "manuscript_name": "The Voynich Manuscript (Beinecke MS 408)",
            "archival_credit": BEINECKE_CREDIT,
            "beinecke_url": BEINECKE_URL,
            "two_chamber_contract": {
                "chamber_1_blind_proof_vault_untouched": True,
                "chamber_2_public_human_edition": True,
                "zero_invented_botanical_species": True,
                "zero_cryptic_code_in_human_prose": True,
            },
            "epistemic_bounds": {
                "layer_b_tag": T1_TAG,
                "layer_c_tag": T3_TAG,
                "v18_top300_overall_mean_equivocation_bits": round(v18_mean_h, 4),
                "botanical_automorphism_barrier_bits": round(barrier_bits, 4),
                "excised_quire8_key_folios": "ff.59-64 (12 pages)",
            },
            "section_counts": {
                "SEC1_HERBAL": 3,
                "SEC2_WHEELS": 3,
                "SEC3_BATHHOUSE": 3,
                "SEC4_ROSETTES_KEYFRAME": 2,
                "SEC5_PHARMACY": 2,
                "SEC6_RECIPES": 5,
                "total_passages": 18,
            },
            "self_audit": audit,
            "plates": {
                "five_section_spread": "public_edition/plates/v19_voynich_5section_human_reading_spread.png",
                "starred_recipes_comparison": "public_edition/plates/v19_starred_recipes_human_vs_guild_reading.png",
            },
            "reader_guide_markdown": "VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md",
        },
        "passages_18": passages,
    }

    # Atomic write of human_translations_18.json
    PUB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_json = OUT_JSON.with_suffix(".json.tmp")
    with open(tmp_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp_json, OUT_JSON)
    print(f"[v19-human-translator] Wrote {OUT_JSON.relative_to(ROOT)} ({OUT_JSON.stat().st_size:,} bytes)")

    print("[v19-human-translator] Rendering Plate 1 (2640x2160 5-section spread)...")
    build_plate_5section_spread(passages)
    print(f"[v19-human-translator] Wrote {OUT_PLATE_5SEC.relative_to(ROOT)} ({OUT_PLATE_5SEC.stat().st_size:,} bytes)")

    print("[v19-human-translator] Rendering Plate 2 (2640x2240 starred recipes [T1] vs [T3])...")
    build_plate_starred_recipes(passages, src)
    print(f"[v19-human-translator] Wrote {OUT_PLATE_RECIPES.relative_to(ROOT)} ({OUT_PLATE_RECIPES.stat().st_size:,} bytes)")

    print("[v19-human-translator] Writing VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md...")
    md_text = build_reader_guide_markdown(passages, barrier_bits)
    # Self-audit the Markdown guide too!
    for pat in FORBIDDEN_PROSE_PATTERNS:
        assert pat not in md_text, f"Forbidden internal code '{pat}' leaked into Reader Guide!"
    low_md = md_text.lower()
    for sp in FORBIDDEN_SPECIES_NAMES:
        assert not re.search(rf"\b{re.escape(sp)}\b", low_md), (
            f"Forbidden invented species '{sp}' leaked into Reader Guide!"
        )
    tmp_md = OUT_GUIDE_MD.with_suffix(".md.tmp")
    with open(tmp_md, "w", encoding="utf-8") as f:
        f.write(md_text)
    os.replace(tmp_md, OUT_GUIDE_MD)
    print(f"[v19-human-translator] Wrote {OUT_GUIDE_MD.relative_to(ROOT)} ({OUT_GUIDE_MD.stat().st_size:,} bytes)")

    dt_sec = time.time() - t0
    print(f"[v19-human-translator] DONE in {dt_sec:.2f}s — 18/18 passages, 0 code leaks, 0 invented species.")


if __name__ == "__main__":
    main()
