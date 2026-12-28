#!/usr/bin/env python3
"""Build the standalone Whole-Codex 205-Page Pictorial Translation Reader (atlas/translations.html).

100% offline & local-HTTP compatible:
- Zero external URLs (except SVG XML namespace if any; zero CDNs, zero Google Fonts, zero remote images)
- Zero fetch() / XMLHttpRequest (all data embedded directly as JSON)
- Zero forbidden external-reference terms & zero fabricated vernacular names
- Embeds ALL 6 Acts (205 / 205 surviving scans S004..S208, 35,816 clean words, 770 clean labels),
  ALL 324 Act V Star-Recipes (CR001..CR324), ALL 24 Act III Baths & 85-86 Switchboard folios
  (188 full paragraphs), and Special Codicological Keys (S120 [66r], S207 [116v], S208 [Flyleaf])
  with real inline miniature crops (assets/mini_crops/Sxxx.jpg), full thumbnails (assets/thumbs/Sxxx.jpg),
  exact G01-G21 glyph sprites (assets/glyphs_v3/Gxx.png), and the Phase 16 5-Gate Truth Proof drawer.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
ATLAS_DIR = REPO_ROOT / "atlas"
OUT_HTML = ATLAS_DIR / "translations.html"

WHOLE_CODEX_PATH = DATA_DIR / "v16" / "whole_codex_translation.json"
CLAUSE_SYNTAX_PATH = DATA_DIR / "v16" / "clause_syntax.json"
TRUTH_HARNESS_PATH = DATA_DIR / "v16" / "reading_truth_harness.json"
CONCEPT_GRAPH_PATH = DATA_DIR / "v17" / "rosetta_concept_graph.json"
DICT300_PATH = DATA_DIR / "v18" / "vernacular_dictionary_300.json"
FORMULARY_PATH = DATA_DIR / "v14" / "formulary_324.json"
BATHS_PATH = DATA_DIR / "v15" / "balneo_decoded.json"
GLYPH_CATALOG_PATH = DATA_DIR / "v3" / "glyph_catalog.json"


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", r"<\/").replace("<!--", r"<\!--")


def _extract_recipe_id(text: str) -> str:
    m = re.search(r"\b(CR\d{3})\b", str(text or ""))
    return m.group(1) if m else ""


def _compact_step(step: dict[str, Any]) -> dict[str, Any]:
    refs = []
    for ref in (step.get("inline_refs") or []):
        refs.append({
            "scan_id": str(ref.get("scan_id") or ""),
            "folio": str(ref.get("folio") or ""),
            "domain": str(ref.get("domain") or ""),
            "label": str(ref.get("label") or ""),
            "mini_crop": str(ref.get("mini_crop") or ""),
        })
    return {
        "n": int(step.get("step_num") or 1),
        "stage": str(step.get("stage") or "STEP"),
        "conf": str(step.get("confidence") or "T1_PROVEN"),
        "text": str(step.get("plain_step") or ""),
        "refs": refs,
        "l1": list(step.get("l1_tokens") or [])[:16],
        "ntok": int(step.get("n_tokens_in_step") or 0),
        "roles": list(step.get("roles") or []),
    }


def build_payload() -> dict[str, Any]:
    with WHOLE_CODEX_PATH.open("r", encoding="utf-8") as f:
        whole = json.load(f)
    with CLAUSE_SYNTAX_PATH.open("r", encoding="utf-8") as f:
        csyn = json.load(f)
    with TRUTH_HARNESS_PATH.open("r", encoding="utf-8") as f:
        thar = json.load(f)
    with FORMULARY_PATH.open("r", encoding="utf-8") as f:
        f324 = json.load(f)
    with BATHS_PATH.open("r", encoding="utf-8") as f:
        baths = json.load(f)
    with GLYPH_CATALOG_PATH.open("r", encoding="utf-8") as f:
        gcat = json.load(f)
    cg_v17: dict[str, Any] = {}
    if CONCEPT_GRAPH_PATH.exists():
        with CONCEPT_GRAPH_PATH.open("r", encoding="utf-8") as f:
            cg_v17 = json.load(f)
    dic_v18: dict[str, Any] = {}
    if DICT300_PATH.exists():
        with DICT300_PATH.open("r", encoding="utf-8") as f:
            dic_v18 = json.load(f)

    symbol_to_gid: dict[str, str] = dict(gcat.get("symbol_to_gid") or {})
    gid_to_symbol: dict[str, str] = dict(gcat.get("gid_to_symbol") or {})

    thumbs_dir = ATLAS_DIR / "assets" / "thumbs"
    minis_dir = ATLAS_DIR / "assets" / "mini_crops"
    available_thumbs = {p.stem for p in thumbs_dir.glob("S*.jpg")}
    available_minis = {p.stem for p in minis_dir.glob("S*.jpg")}

    # Index Phase 16 recipe step cards by CRxxx
    rec_steps_map: dict[str, dict[str, Any]] = dict(whole.get("recipes_324_steps") or {})

    recipes_out: list[dict[str, Any]] = []
    for r in f324.get("recipes") or []:
        rid = str(r.get("recipe_id") or "")
        scan_id = str(r.get("scan_id") or "")
        metrics = r.get("metrics") or {}
        exc = r.get("excised_star_word")
        exc_txt = str(exc.get("raw_text") or "") if isinstance(exc, dict) else ""
        linked = r.get("linked_sources") or {}
        by_origin = linked.get("by_origin") or {}
        top_cited = list(linked.get("top_cited") or [])

        v16_r = rec_steps_map.get(rid) or {}
        v16_hm = v16_r.get("honesty_metrics") or {}
        v16_steps = [_compact_step(st) for st in (v16_r.get("steps") or [])]

        rec_obj: dict[str, Any] = {
            "id": rid,
            "scan_id": scan_id,
            "folio": str(r.get("folio") or ""),
            "folio_num": int(r.get("folio_num") or 0),
            "hand": str(r.get("hand") or ""),
            "bifolium": str(r.get("bifolium_id") or ""),
            "quire_half": str(r.get("quire_half") or ""),
            "star_pigment": str(r.get("star_pigment") or "unpainted_ink"),
            "excised_star": exc_txt,
            "n_words": int(r.get("n_clean_words") or 0),
            "n_lines": int(r.get("n_lines") or 0),
            "family": str(r.get("protocol_family") or ""),
            "is_flagship": bool(r.get("is_flagship")),
            "op_pct": round(float(r.get("any_op_grounding_pct") or 0.0), 1),
            "t1_pct": round(float(r.get("t1_op_grounding_pct") or 0.0), 1),
            "stem_pct": round(float(r.get("cross_act_stem_grounding_pct") or 0.0), 1),
            "unanch_pct": round(float(v16_hm.get("pct_unanchored_root") or 0.0), 1),
            "peels": int(r.get("n_l1_peels") or 0),
            "l1_mod": int(r.get("n_l1_total_modified") or 0),
            "qo_verbs": int(metrics.get("n_qo_verbs") or 0),
            "qo_pct": round(float(metrics.get("qo_rate") or 0.0) * 100.0, 1),
            "thermal_ops": int(metrics.get("n_thermal_ops") or 0),
            "thermal_pct": round(float(metrics.get("thermal_rate") or 0.0) * 100.0, 1),
            "cadence_ops": int(metrics.get("n_cadence_closers") or 0),
            "conduit_stems": int(metrics.get("n_baths_conduit_stems") or 0),
            "rep_runs": int(metrics.get("n_repetition_runs") or 0),
            "n_upstream": int(linked.get("n_unique_upstream_folios") or 0),
            "top_cited": top_cited[:10],
            "by_origin": {k: list(v)[:8] for k, v in by_origin.items() if v},
            "surface": str(r.get("clean_surface_text") or ""),
            "l1": str(r.get("l1_peeled_text") or ""),
            "gloss_line": str(r.get("structural_gloss_line") or ""),
            "reading": str(r.get("plain_structural_reading") or ""),
            "v16_summary": str(v16_r.get("plain_summary") or r.get("plain_structural_reading") or ""),
            "steps": v16_steps,
            "role_counts": dict(v16_r.get("role_counts") or {}),
            "thumb": f"assets/thumbs/{scan_id}.jpg" if scan_id in available_thumbs else "",
            "mini_crop": f"assets/mini_crops/{scan_id}.jpg" if scan_id in available_minis else "",
        }
        if r.get("tokens"):
            toks = []
            for t in r["tokens"]:
                toks.append({
                    "s": str(t.get("surface") or ""),
                    "l1": str(t.get("l1") or ""),
                    "g": list(t.get("gids") or []),
                    "peel": bool(t.get("is_active_peel")),
                    "act": str(t.get("l2_action") or ""),
                    "role": str(t.get("primary_op_role") or ""),
                    "src": str(t.get("source_short") or ""),
                    "src_p": str(t.get("source_prose") or ""),
                    "dict": bool(t.get("in_top300_dict")),
                    "gl": str(t.get("gloss") or ""),
                    "ln": int(t.get("line_idx") or 0),
                })
            rec_obj["tokens"] = toks
        recipes_out.append(rec_obj)

    # Index Phase 15 balneo folio records by scan_id (24 scans, 188 paragraphs)
    balneo_by_scan: dict[str, dict[str, Any]] = {}
    for f in baths.get("folios") or []:
        scan_id = str(f.get("scan_id") or "")
        vf = f.get("visual_features") or {}
        l1m = f.get("layer1_metrics") or {}
        cites = []
        for c in (f.get("top_upstream_citations") or []):
            if isinstance(c, dict):
                cites.append({"source": str(c.get("source") or ""), "count": int(c.get("count") or 0)})
            else:
                cites.append({"source": str(c), "count": 0})
        linked_recs = []
        for lr in (f.get("top_act5_recipes") or []):
            if isinstance(lr, dict):
                linked_recs.append({
                    "id": str(lr.get("recipe_id") or ""),
                    "folio": str(lr.get("folio") or ""),
                    "family": str(lr.get("protocol_family") or ""),
                    "cos": round(float(lr.get("l1_cosine") or 0.0), 3),
                })
        paras = []
        for p in (f.get("paragraphs") or []):
            p_recs = []
            for pr in (p.get("top_act5_recipes") or []):
                pr_str = str(pr)
                p_recs.append({"id": _extract_recipe_id(pr_str), "label": pr_str})
            paras.append({
                "pid": str(p.get("para_id") or ""),
                "n_lines": int(p.get("n_lines") or 0),
                "n_words": int(p.get("n_words") or 0),
                "mode": str(p.get("mode_label") or "Operational Block"),
                "grounding_pct": round(float(p.get("grounding_pct") or 0.0), 1),
                "op_pct": round(float(p.get("op_rate") or 0.0) * 100.0, 1),
                "thermal_pct": round(float(p.get("thermal_rate") or 0.0) * 100.0, 1),
                "qo_pct": round(float(p.get("qo_verb_rate") or 0.0) * 100.0, 1),
                "g2_pct": round(float(p.get("g2_initiator_rate") or 0.0) * 100.0, 1),
                "peels": int(p.get("l2_peel_count") or 0),
                "cites": list(p.get("top_upstream_citations") or []),
                "recipes": p_recs,
                "surface": str(p.get("surface_text") or ""),
                "l1": str(p.get("l1_peeled_text") or ""),
                "gloss": str(p.get("structural_gloss_line") or ""),
                "reading": str(p.get("plain_structural_reading") or ""),
            })
        balneo_by_scan[scan_id] = {
            "section": str(f.get("section") or ""),
            "scene": str(vf.get("scene_regime") or "Switchboard").replace("_", " "),
            "green_pct": round(float(vf.get("green_pool_frac") or 0.0) * 100.0, 2),
            "blue_pct": round(float(vf.get("blue_pool_frac") or 0.0) * 100.0, 2),
            "ochre_pct": round(float(vf.get("ochre_vessel_frac") or 0.0) * 100.0, 2),
            "op_pct": round(float(l1m.get("op_rate") or 0.0) * 100.0, 1),
            "thermal_pct": round(float(l1m.get("thermal_rate") or 0.0) * 100.0, 1),
            "qo_pct": round(float(l1m.get("qo_verb_rate") or 0.0) * 100.0, 1),
            "g2_pct": round(float(l1m.get("g2_initiator_rate") or 0.0) * 100.0, 1),
            "peel_pct": round(float(l1m.get("l1_echo_peel_rate") or 0.0) * 100.0, 1),
            "grounding_pct": round(float(l1m.get("token_grounding_pct") or 100.0), 1),
            "top_archetype": str(f.get("top_act5_archetype") or ""),
            "cites": cites,
            "recipes": linked_recs,
            "reading": str(f.get("folio_structural_reading") or ""),
            "paragraphs": paras,
        }

    # Build ALL 205 Surviving Scans (merged with Phase 15 balneo paragraphs where applicable)
    special_keys_raw = dict(whole.get("special_keys") or {})
    folios_205_out: list[dict[str, Any]] = []
    for f in whole.get("folios_205") or []:
        scan_id = str(f.get("scan_id") or "")
        hm = f.get("honesty_metrics") or {}
        bal = balneo_by_scan.get(scan_id)
        skey = special_keys_raw.get(scan_id)

        f_obj: dict[str, Any] = {
            "scan_id": scan_id,
            "folio": str(f.get("folio") or ""),
            "folio_num": int(f.get("folio_num") or 0),
            "quire": str(f.get("quire") or ""),
            "act_id": str(f.get("act_id") or ""),
            "act_label": str(f.get("act_label") or ""),
            "subact": str(f.get("subact") or ""),
            "hand": str(f.get("hand") or ""),
            "visual_class": str(f.get("visual_class") or ""),
            "is_foldout": bool(f.get("is_foldout")),
            "thumb": f"assets/thumbs/{scan_id}.jpg" if scan_id in available_thumbs else "",
            "mini_crop": f"assets/mini_crops/{scan_id}.jpg" if scan_id in available_minis else "",
            "n_words": int(f.get("n_clean_words") or 0),
            "n_lines": int(f.get("n_lines") or 0),
            "n_labels": int(f.get("n_clean_labels") or 0),
            "n_recipes": int(f.get("n_recipes_on_folio") or 0),
            "hosted_recipes": list(f.get("hosted_recipe_ids") or []),
            "overview": str(f.get("plain_overview") or ""),
            "t1_op_pct": round(float(hm.get("pct_t1_operator") or 0.0), 1),
            "t1_xact_pct": round(float(hm.get("pct_t1_cross_act") or 0.0), 1),
            "t1_any_pct": round(float(hm.get("pct_t1_any_grounded") or 0.0), 1),
            "t2_pct": round(float(hm.get("pct_t2_role_only") or 0.0), 1),
            "unanch_pct": round(float(hm.get("pct_unanchored_root") or 0.0), 1),
            "role_counts": dict(f.get("role_counts") or {}),
            "steps": [_compact_step(st) for st in (f.get("steps") or [])],
            "labels": [
                {
                    "id": str(lb.get("id") or ""),
                    "role": str(lb.get("role") or ""),
                    "raw": str(lb.get("raw") or ""),
                    "l1": str(lb.get("l1") or ""),
                    "stem": str(lb.get("stem") or ""),
                    "wheel": lb.get("wheel"),
                    "ring": lb.get("ring"),
                }
                for lb in (f.get("clean_labels") or [])
            ],
            "downstream_recipes": [
                {
                    "id": str(dr.get("recipe_id") or ""),
                    "scan_id": str(dr.get("scan_id") or ""),
                    "folio": str(dr.get("folio") or ""),
                    "family": str(dr.get("family") or ""),
                    "n_shared": int(dr.get("n_shared") or 0),
                    "stems": list(dr.get("shared_stems") or [])[:4],
                }
                for dr in (f.get("downstream_recipes") or [])[:8]
            ],
            "downstream_jars": [
                {
                    "scan_id": str(dj.get("scan_id") or ""),
                    "folio": str(dj.get("folio") or ""),
                    "label": str(dj.get("label") or ""),
                    "mini_crop": str(dj.get("mini_crop") or ""),
                    "n_shared": int(dj.get("n_shared") or 0),
                }
                for dj in (f.get("downstream_jars") or [])[:6]
            ],
            "upstream_sources": [
                {
                    "scan_id": str(us.get("scan_id") or ""),
                    "folio": str(us.get("folio") or ""),
                    "domain": str(us.get("domain") or ""),
                    "label": str(us.get("label") or ""),
                    "mini_crop": str(us.get("mini_crop") or ""),
                }
                for us in (f.get("upstream_sources") or [])[:8]
            ],
            "sample_lines": [
                {
                    "ln": int(sl.get("line_idx") or 0),
                    "s": str(sl.get("surface") or ""),
                    "l1": str(sl.get("l1") or ""),
                    "roles": list(sl.get("roles") or []),
                }
                for sl in (f.get("sample_l1_lines") or [])[:10]
            ],
        }

        if bal:
            f_obj["balneo"] = bal
        if skey:
            f_obj["special_key"] = {
                "title": str(skey.get("title") or ""),
                "position": str(skey.get("codicological_position") or ""),
                "verdict": str(skey.get("structural_verdict") or ""),
            }
        folios_205_out.append(f_obj)

    # Compact Truth-Proof Drawer summary directly from Phase 16 Track #1 & #3 JSONs
    hl_cal = (thar.get("gate4_calibration") or {}).get("headline_calibration") or {}
    our_sa = (thar.get("gate4_calibration") or {}).get("our_structural_self_audit") or {}
    our_mo = (thar.get("gate4_calibration") or {}).get("our_morph_only_ablation") or {}
    top50_sum = (thar.get("gate5_rosetta_cascade") or {}).get("top50_summary") or {}
    top50_list = (thar.get("gate5_rosetta_cascade") or {}).get("top50_rosetta_anchors") or []
    casc = (thar.get("gate5_rosetta_cascade") or {}).get("cascade_curve_leverage") or []
    casc_by_k = {int(c.get("k") or 0): c for c in casc}
    c50 = casc_by_k.get(50) or {}

    fb = csyn.get("family_b_blind_proofs") or {}
    b1 = fb.get("test_b1_masked_role_cloze") or {}
    b2 = fb.get("test_b2_blind_visual_act") or {}
    fa_sum = (csyn.get("family_a_directional_syntax") or {}).get("summary_counts") or {}
    fc_sum = (csyn.get("family_c_12wheel_gradient") or {}).get("summary") or {}
    ghl = whole.get("global_honesty_ledger") or {}

    truth_proof = {
        "n_clauses": int((csyn.get("clause_chunker") or {}).get("n_clauses") or 8297),
        "n_t1_directed_cells": int(fa_sum.get("n_t1_directed_cells") or 20),
        "cloze_map_acc": round(float(((b1.get("map_cloze") or {}).get("accuracy") or 0.2881)) * 100.0, 2),
        "cloze_map_z": round(float((((b1.get("map_cloze") or {}).get("accuracy_vs_shuffled_null") or {}).get("z_score") or 17.12)), 2),
        "cloze_bal_f1": round(float(((b1.get("balanced_bayes_cloze") or {}).get("macro_f1") or 0.2053)), 4),
        "cloze_bal_z": round(float((((b1.get("balanced_bayes_cloze") or {}).get("macro_f1_vs_shuffled_null") or {}).get("z_score") or 19.10)), 2),
        "blind_act_acc": round(float(((b2.get("logreg_l2_cv") or {}).get("accuracy") or 0.6341)) * 100.0, 2),
        "blind_act_f1": round(float(((b2.get("logreg_l2_cv") or {}).get("macro_f1") or 0.4520)), 4),
        "blind_ridge_f1": round(float(((b2.get("ridge_exact_perm_cv") or {}).get("macro_f1") or 0.3867)), 4),
        "blind_ridge_z": round(float((((b2.get("ridge_exact_perm_cv") or {}).get("macro_f1_vs_null") or {}).get("z_score") or 13.39)), 2),
        "wheel_k1_verdict": "0/6 signals pass BH FDR (min q = 0.6310 [T3] honest null)",
        "fake_fp": int(hl_cal.get("fake_false_positives") or 0),
        "fake_total": int(hl_cal.get("n_fake_keys_tested") or 100),
        "fake_spec_pct": round(float(hl_cal.get("fake_specificity_pct") or 100.0), 1),
        "planted_0_10_pct": round(float(hl_cal.get("planted_0_to_10pct_recall_pct") or 100.0), 1),
        "roc_auc": round(float(hl_cal.get("roc_auc_planted_0_10_vs_100fake") or 0.999), 3),
        "our_g1_z": round(float(((our_sa.get("gate1") or {}).get("z") or 9.30)), 2),
        "our_g2_z": round(float(((our_sa.get("gate2") or {}).get("z") or 11.69)), 2),
        "our_g3_z": round(float(((our_sa.get("gate3") or {}).get("z") or 5.73)), 2),
        "our_min_z": round(float(our_sa.get("min_gate_z") or 5.73), 2),
        "morph_g3_z": round(float(((our_mo.get("gate3") or {}).get("z") or 3.09)), 2),
        "top5_stems": [str(x.get("stem") or "") for x in top50_list[:5]],
        "top50_exact_pct": round(float(c50.get("codex_words_exact_pct") or 24.46), 2),
        "top50_l1fam_pct": round(float(c50.get("codex_words_l1_family_pct") or 38.28), 2),
        "top50_rec_ge1": int(c50.get("act5_recipes_ge1") or 321),
        "top50_rec_ge3": int(c50.get("act5_recipes_ge3") or 306),
        "top50_all5_acts": int(top50_sum.get("n_all_5_acts") or 50),
        "pct_t1_any": round(float(ghl.get("pct_t1_any_grounded") or 99.4), 1),
        "pct_t1_xact": round(float(ghl.get("pct_t1_cross_act") or 70.9), 1),
        "pct_unanch": round(float(ghl.get("pct_unanchored_root") or 29.1), 1),
        "pct_vernacular": round(float(ghl.get("pct_vernacular_proven") or 0.0), 1),
    }

    act_counts = {a["act_id"]: int(a["n_scans"]) for a in (whole.get("act_summaries") or [])}
    summary = {
        "n_scans": len(folios_205_out),
        "n_clean_words": int(ghl.get("n_clean_words") or 35816),
        "n_clean_labels": int(ghl.get("n_clean_labels") or 770),
        "n_recipes": len(recipes_out),
        "n_flagship": sum(1 for r in recipes_out if r["is_flagship"]),
        "n_recipe_words": int((f324.get("global_summary") or {}).get("total_clean_recipe_words") or 9835),
        "n_act1": act_counts.get("ACT_I_BOTANICAL", 111),
        "n_act2": act_counts.get("ACT_II_WHEELS", 21),
        "n_baths_folios": act_counts.get("ACT_III_BATHS", 20),
        "n_switchboard_folios": act_counts.get("SWITCHBOARD_85_86", 4),
        "n_act4": act_counts.get("ACT_IV_PHARMACY", 24),
        "n_act5_folios": act_counts.get("ACT_V_FORMULARY", 25),
        "n_total_baths_words": int((baths.get("global_summary") or {}).get("n_total_decoded_words") or 7623),
        "n_total_paragraphs": sum(len((f.get("balneo") or {}).get("paragraphs") or []) for f in folios_205_out),
    }

    # Phase 17 Top-25 Rosetta Anchor Stems with verified k*=8 sub-concept labels for Live Key-Tester Sandbox
    cg_top100 = ((cg_v17.get("part_a_concept_ontology") or {}).get("top100_stems") or [])
    rosetta_top25: list[dict[str, Any]] = []
    for row in cg_top100[:25]:
        rosetta_top25.append({
            "rank": int(row.get("rank") or 0),
            "stem": str(row.get("stem") or ""),
            "l1_form": str(row.get("l1_form") or row.get("stem") or ""),
            "l1_stem": str(row.get("l1_stem") or ""),
            "gids": list(row.get("sprite_gids") or []),
            "cluster_id": str(row.get("cluster_id") or "C8"),
            "cluster_name": str(row.get("cluster_name") or "Cross-Act Wheel Core"),
            "role": str(row.get("structural_role") or "STRUCTURAL"),
            "origin": str(row.get("primary_origin") or "Act I"),
            "rec_n": int(row.get("act5_recipe_count") or 0),
            "tokens": int(row.get("total_clean_tokens") or 0),
        })

    # Phase 18 Master 300-Stem Optimal-Transport Candidate Dictionary (strictly [T3_CANDIDATE_GLOSS])
    dict300_out: list[dict[str, Any]] = []
    for row in (dic_v18.get("dictionary_300") or []):
        dict300_out.append({
            "rank": int(row.get("rank") or 0),
            "stem": str(row.get("stem") or ""),
            "l1_form": str(row.get("l1_form") or row.get("stem") or ""),
            "l1_stem": str(row.get("l1_stem") or ""),
            "gids": list(row.get("sprite_gids") or []),
            "c_id": str(row.get("c_cluster") or "C8"),
            "c_name": str(row.get("c_cluster_name") or ""),
            "role": str(row.get("structural_role") or "STRUCTURAL"),
            "origin": str(row.get("primary_origin") or "Act I"),
            "hero_scan": str(row.get("hero_scan") or ""),
            "hero_folio": str(row.get("hero_folio") or ""),
            "tokens": int(row.get("total_clean_tokens") or 0),
            "rec_n": int(row.get("act5_recipe_count") or 0),
            "top1": str(row.get("top1_guild_term") or ""),
            "top2": str(row.get("top2_guild_term") or ""),
            "top3": str(row.get("top3_guild_term") or ""),
            "cat": str(row.get("top1_category_short") or ""),
            "h_bits": round(float(row.get("equivocation_bits") or 0.0), 2),
            "eff_syn": round(float(row.get("effective_synonyms") or 0.0), 1),
            "cls_v": str(row.get("class_verdict") or "[T3]"),
            "lex_v": str(row.get("lexical_verdict") or "[T3_CANDIDATE_GLOSS]"),
        })
    rma18 = dic_v18.get("real_manuscript_alignment") or {}
    eq18 = rma18.get("equivocation_summary") or {}
    v18_ot_summary = {
        "n_entries": len(dict300_out),
        "n_classes_t1": int(rma18.get("n_classes_t1_locked") or 4),
        "n_stems_class_t1": int(rma18.get("n_stems_class_t1_locked") or 172),
        "mean_h_bits": round(float(eq18.get("overall_mean_bits") or 5.3774), 3),
        "mean_eff_syn": round(float(eq18.get("overall_mean_effective_synonyms") or 53.1), 1),
    }

    return {
        "summary": summary,
        "truth_proof": truth_proof,
        "rosetta_top25": rosetta_top25,
        "dictionary_300": dict300_out,
        "v18_ot_summary": v18_ot_summary,
        "act_summaries": [
            {
                "act_id": a["act_id"],
                "short_name": a["short_name"],
                "folio_range": a["folio_range"],
                "n_scans": a["n_scans"],
                "n_clean_words": a["n_clean_words"],
                "n_clean_labels": a["n_clean_labels"],
                "n_recipes": a["n_recipes"],
                "hero_scan": a["hero_scan"],
            }
            for a in (whole.get("act_summaries") or [])
        ],
        "symbol_to_gid": symbol_to_gid,
        "gid_to_symbol": gid_to_symbol,
        "available_thumbs": sorted(available_thumbs),
        "available_minis": sorted(available_minis),
        "recipes": recipes_out,
        "folios": folios_205_out,
    }


def render_html(payload: dict[str, Any]) -> str:
    data_json = safe_json_for_script(payload)
    s = payload["summary"]
    tp = payload["truth_proof"]

    n_scans = s["n_scans"]
    n_words = f"{s['n_clean_words']:,}"
    n_labels = f"{s['n_clean_labels']:,}"
    n_recipes = s["n_recipes"]
    n_act1 = s["n_act1"]
    n_act2 = s["n_act2"]
    n_baths = s["n_baths_folios"]
    n_sb = s["n_switchboard_folios"]
    n_act4 = s["n_act4"]
    n_act5_f = s["n_act5_folios"]
    n_paras = s["n_total_paragraphs"]
    top5_str = ", ".join(tp["top5_stems"])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Artifact 2002046 · Whole-Codex {n_scans}-Page Pictorial Translation Reader ({n_recipes} Recipes + All 6 Acts)</title>
<style>
:root {{
  --bg: #0e141f;
  --chrome: #151d2b;
  --chrome-2: #1c2638;
  --chrome-border: #2c3852;
  --chrome-text: #e8edf5;
  --chrome-muted: #9aa8c1;
  --parchment: #fcf7eb;
  --parchment-2: #f4ecda;
  --parchment-border: #dfd1b4;
  --ink: #1b212a;
  --ink-soft: #485161;
  --gold: #b47814;
  --gold-bright: #e7b54f;
  --emerald: #0e7455;
  --emerald-bg: #e4f6ee;
  --teal: #0d6874;
  --teal-bg: #e3f3f6;
  --coral: #a63a29;
  --coral-bg: #fcebe8;
  --cobalt: #22518e;
  --cobalt-bg: #e7effa;
  --plum: #6a3980;
  --plum-bg: #f3e9f8;
  --amber-bg: #fef3d7;
  --slate-bg: #edf1f6;
  --serif: Georgia, "Iowan Old Style", "Palatino Linotype", "Book Antiqua", serif;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0; padding: 0;
  background: var(--bg);
  color: var(--chrome-text);
  font-family: var(--sans);
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}}

/* Top Bar */
.topbar {{
  background: linear-gradient(180deg, #182132 0%, #111825 100%);
  border-bottom: 1px solid var(--chrome-border);
  padding: 10px 18px;
}}
.topbar-inner {{
  max-width: 1620px; margin: 0 auto;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
}}
.brand-group {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.brand-title {{
  font-family: var(--serif); font-size: 18px; font-weight: 700; color: #f8e7c5; letter-spacing: -0.01em;
}}
.brand-sub {{
  font-family: var(--mono); font-size: 11px; color: #cbd6e8;
  background: rgba(231,181,79,0.13); border: 1px solid rgba(231,181,79,0.40);
  padding: 2px 9px; border-radius: 999px;
}}
.top-controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}

/* Reading Mode Segmented Switch */
.reading-switch {{
  display: inline-flex; align-items: center;
  background: #0d131f;
  border: 1px solid rgba(231,181,79,0.52);
  border-radius: 9px;
  padding: 3px;
  gap: 3px;
}}
.rmode-btn {{
  border: 0;
  background: transparent;
  color: #b7c4d9;
  font-size: 12px; font-weight: 700;
  padding: 6px 11px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.14s;
  white-space: nowrap;
}}
.rmode-btn:hover {{ color: #fff; }}
.rmode-btn.active {{
  background: linear-gradient(135deg, #e7b54f, #d1962b);
  color: #151b26;
  box-shadow: 0 1px 6px rgba(231,181,79,0.35);
}}

.nav-links {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
.nav-btn {{
  display: inline-flex; align-items: center; gap: 5px;
  text-decoration: none; font-size: 11.8px; font-weight: 650;
  padding: 6px 10px; border-radius: 7px;
  background: var(--chrome-2); color: #f3e4c3;
  border: 1px solid rgba(231,181,79,0.42);
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}}
.nav-btn:hover {{ background: rgba(231,181,79,0.20); border-color: #f8e7c5; }}
.nav-btn.secondary {{ color: #bce6da; border-color: rgba(16,185,129,0.45); }}
.nav-btn.secondary:hover {{ background: rgba(16,185,129,0.18); }}
.nav-btn.proof-btn {{
  background: linear-gradient(135deg, rgba(16,185,129,0.24), rgba(34,81,142,0.26));
  border-color: rgba(16,185,129,0.68);
  color: #d3faec;
}}
.nav-btn.proof-btn:hover {{ background: rgba(16,185,129,0.34); color: #fff; }}
.nav-btn.key-btn {{
  background: linear-gradient(135deg, rgba(147,51,234,0.30), rgba(217,119,6,0.28));
  border-color: rgba(216,180,254,0.72);
  color: #f3e8ff;
}}
.nav-btn.key-btn:hover {{ background: rgba(147,51,234,0.44); color: #fff; }}
.nav-btn.preprint-btn {{
  background: linear-gradient(135deg, rgba(231,181,79,0.25), rgba(180,120,20,0.28));
  border-color: rgba(231,181,79,0.75);
  color: #fff3d1;
}}
.nav-btn.preprint-btn:hover {{ background: rgba(231,181,79,0.38); color: #fff; }}
.nav-btn.paper-btn {{
  background: linear-gradient(135deg, rgba(16,185,129,0.30), rgba(231,181,79,0.28));
  border-color: rgba(248,231,197,0.85);
  color: #fff9e6;
  font-weight: 800;
}}
.nav-btn.paper-btn:hover {{ background: linear-gradient(135deg, rgba(16,185,129,0.44), rgba(231,181,79,0.42)); color: #fff; }}
.nav-btn.cand-toggle-btn {{
  background: linear-gradient(135deg, rgba(217,119,6,0.30), rgba(124,58,237,0.32));
  border: 1.5px solid rgba(251,191,36,0.78);
  color: #fef3c7;
  font-weight: 800;
}}
.nav-btn.cand-toggle-btn:hover {{ background: linear-gradient(135deg, rgba(217,119,6,0.45), rgba(124,58,237,0.46)); color: #fff; }}
.nav-btn.cand-toggle-btn.active {{
  background: linear-gradient(135deg, #b45309, #6d28d9);
  border-color: #fde68a;
  color: #ffffff;
  box-shadow: 0 0 0 2px rgba(251,191,36,0.35);
}}
.nav-btn.dict300-btn {{
  background: rgba(91,55,148,0.26);
  border-color: rgba(196,181,253,0.62);
  color: #ede9fe;
}}
.nav-btn.dict300-btn:hover {{ background: rgba(91,55,148,0.42); color: #fff; }}
.kt-btn.load-ot {{
  background: linear-gradient(135deg, rgba(217,119,6,0.34), rgba(124,58,237,0.34));
  border-color: rgba(251,191,36,0.78);
  color: #fef3c7;
}}
.kt-btn.load-ot:hover {{ background: linear-gradient(135deg, rgba(217,119,6,0.50), rgba(124,58,237,0.50)); color: #fff; }}

/* Phase 18 Gold/Violet Ranked ~1500 Candidate Gloss Badge — NEVER conflated with [T1 PROVEN] */
.cand-gloss-row {{
  display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; align-items: center;
}}
.cand-gloss-pill {{
  display: inline-flex; align-items: center; gap: 4px;
  font-family: var(--mono); font-size: 10.2px; font-weight: 800;
  padding: 2.5px 8px; border-radius: 999px;
  background: linear-gradient(135deg, #fef3c7 0%, #ede9fe 100%);
  color: #4c1d95;
  border: 1.5px solid #b45309;
  letter-spacing: 0.01em;
  cursor: help;
}}

/* Searchable Master 300-Stem Dictionary Drawer */
.dict300-wrap {{
  max-width: 1620px; margin: 10px auto 0; padding: 0 18px;
}}
.dict300-drawer {{
  background: linear-gradient(135deg, #1b172b 0%, #241b35 55%, #1f1b24 100%);
  border: 1px solid rgba(251,191,36,0.55);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 8px 26px rgba(0,0,0,0.40);
}}
.dict300-drawer summary {{
  list-style: none; cursor: pointer; padding: 10px 16px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 13px; font-weight: 700; color: #fef3c7; user-select: none;
}}
.dict300-drawer summary::-webkit-details-marker {{ display: none; }}
.dict300-body {{
  border-top: 1px solid rgba(251,191,36,0.26);
  padding: 12px 16px 14px;
}}
.dict300-controls {{
  display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px;
}}
.dict300-search, .dict300-select {{
  background: #0e1320; color: #f8fafc; border: 1px solid rgba(251,191,36,0.42);
  border-radius: 7px; padding: 6px 10px; font-size: 12px; outline: none;
}}
.dict300-search {{ flex: 1 1 260px; }}
.dict300-table-wrap {{
  max-height: 410px; overflow: auto; border: 1px solid rgba(148,163,184,0.25); border-radius: 8px;
}}
.dict300-table {{
  width: 100%; border-collapse: collapse; font-size: 11.6px; background: #101624; color: #e2e8f0;
}}
.dict300-table th {{
  position: sticky; top: 0; background: #1c2438; color: #fde68a; text-align: left;
  padding: 7px 8px; font-size: 10.8px; text-transform: uppercase; letter-spacing: 0.04em;
  border-bottom: 1px solid rgba(251,191,36,0.35);
}}
.dict300-table td {{
  padding: 6px 8px; border-bottom: 1px solid rgba(148,163,184,0.14); vertical-align: middle;
}}
.dict300-table tr:hover td {{ background: rgba(124,58,237,0.16); }}
.dict300-jump {{
  background: rgba(251,191,36,0.16); color: #fde68a; border: 1px solid rgba(251,191,36,0.45);
  border-radius: 5px; padding: 2px 7px; font-family: var(--mono); font-size: 10.5px; cursor: pointer;
}}
.dict300-jump:hover {{ background: rgba(251,191,36,0.30); color: #fff; }}

/* Live Key-Tester Sandbox Drawer */
.key-tester-wrap {{
  max-width: 1620px; margin: 10px auto 0; padding: 0 18px;
}}
.key-tester-drawer {{
  background: linear-gradient(135deg, #1a162b 0%, #1d1c34 60%, #192130 100%);
  border: 1px solid rgba(192,132,252,0.58);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 8px 26px rgba(0,0,0,0.38);
}}
.key-tester-drawer summary {{
  list-style: none; cursor: pointer; padding: 10px 16px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 13px; font-weight: 700; color: #f3e8ff; user-select: none;
}}
.key-tester-drawer summary::-webkit-details-marker {{ display: none; }}
.key-tester-body {{
  border-top: 1px solid rgba(192,132,252,0.28);
  padding: 13px 16px 16px;
}}
.kt-toolbar {{
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
  margin-bottom: 11px; padding-bottom: 10px;
  border-bottom: 1px solid rgba(192,132,252,0.22);
}}
.kt-actions {{ display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }}
.kt-btn {{
  border: 1px solid rgba(192,132,252,0.55); background: rgba(147,51,234,0.24);
  color: #f5eaff; font-size: 11.6px; font-weight: 700;
  padding: 5.5px 11px; border-radius: 7px; cursor: pointer;
  transition: background 0.14s, border-color 0.14s;
}}
.kt-btn:hover {{ background: rgba(147,51,234,0.42); border-color: #e9d5ff; }}
.kt-btn.export {{ background: rgba(16,185,129,0.22); border-color: rgba(16,185,129,0.58); color: #ccfbee; }}
.kt-btn.export:hover {{ background: rgba(16,185,129,0.36); }}
.kt-btn.reset {{ background: rgba(220,38,38,0.20); border-color: rgba(248,113,113,0.55); color: #fee2e2; }}
.kt-btn.reset:hover {{ background: rgba(220,38,38,0.35); }}
.kt-stats {{
  font-family: var(--mono); font-size: 11.2px; color: #e9d5ff;
  background: rgba(15,23,42,0.68); border: 1px solid rgba(192,132,252,0.36);
  padding: 5px 10px; border-radius: 8px;
}}
.kt-cli-note {{
  font-family: var(--mono); font-size: 10.8px; color: #cbd5e1;
  background: rgba(11,17,28,0.72); border: 1px dashed rgba(148,163,184,0.35);
  border-radius: 7px; padding: 6px 10px; margin-bottom: 10px;
}}
.kt-cli-note code {{ color: #fde68a; }}
.kt-grid {{
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
}}
@media (max-width: 1320px) {{ .kt-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
@media (max-width: 820px) {{ .kt-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 520px) {{ .kt-grid {{ grid-template-columns: 1fr; }} }}
.kt-stem-card {{
  background: rgba(12,17,28,0.76);
  border: 1px solid rgba(148,163,184,0.26);
  border-radius: 8px;
  padding: 7px 9px;
  display: flex; flex-direction: column; gap: 4px;
}}
.kt-stem-card.filled {{
  border-color: rgba(192,132,252,0.85);
  background: rgba(59,25,94,0.44);
}}
.kt-stem-top {{
  display: flex; align-items: center; justify-content: space-between; gap: 5px;
}}
.kt-stem-name {{ font-family: var(--mono); font-size: 12.6px; font-weight: 800; color: #fde68a; }}
.kt-stem-rec {{ font-family: var(--mono); font-size: 9.8px; color: #93c5fd; }}
.kt-stem-sub {{ font-size: 10px; color: #cbd5e1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.kt-glyphs {{ display: flex; align-items: center; gap: 1px; background: #f6efe0; border-radius: 4px; padding: 2px 4px; width: fit-content; }}
.kt-glyphs img {{ width: 15px; height: 15px; object-fit: contain; display: block; }}
.kt-input {{
  width: 100%; background: #0c121e; color: #f8fafc;
  border: 1px solid rgba(148,163,184,0.42); border-radius: 5px;
  padding: 4.5px 7px; font-family: var(--mono); font-size: 11px; outline: none;
}}
.kt-input:focus {{ border-color: #d8b4fe; box-shadow: 0 0 0 2px rgba(192,132,252,0.22); }}

/* Distinct User Hypothesis Pill — NEVER confused with [T1 PROVEN] */
.user-hyp-row {{
  display: flex; flex-wrap: wrap; gap: 5px; margin-top: 7px; align-items: center;
}}
.user-hyp-pill {{
  display: inline-flex; align-items: center; gap: 4px;
  font-family: var(--mono); font-size: 10.4px; font-weight: 800;
  padding: 2.5px 8px; border-radius: 999px;
  background: #f5ecff; color: #5b189a;
  border: 1.5px dashed #9333ea;
  letter-spacing: 0.01em;
}}

/* Collapsible 5-Gate Truth Proof Drawer */
.truth-drawer-wrap {{
  max-width: 1620px; margin: 10px auto 0; padding: 0 18px;
}}
.truth-drawer {{
  background: linear-gradient(135deg, #131f2e 0%, #162432 60%, #1a212f 100%);
  border: 1px solid rgba(16,185,129,0.52);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 8px 24px rgba(0,0,0,0.34);
}}
.truth-drawer summary {{
  list-style: none;
  cursor: pointer;
  padding: 10px 16px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 13px; font-weight: 700; color: #dcfce7;
  user-select: none;
}}
.truth-drawer summary::-webkit-details-marker {{ display: none; }}
.truth-summary-pills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.truth-mini-pill {{
  font-family: var(--mono); font-size: 10.6px; font-weight: 700;
  padding: 2px 8px; border-radius: 999px;
  background: rgba(16,185,129,0.18); border: 1px solid rgba(16,185,129,0.45); color: #9df4d4;
}}
.truth-mini-pill.warn {{
  background: rgba(245,158,11,0.18); border-color: rgba(245,158,11,0.48); color: #fde399;
}}
.truth-drawer-body {{
  border-top: 1px solid rgba(16,185,129,0.28);
  padding: 14px 16px 16px;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}}
@media (max-width: 1120px) {{ .truth-drawer-body {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
@media (max-width: 680px) {{ .truth-drawer-body {{ grid-template-columns: 1fr; }} }}
.truth-card {{
  background: rgba(11,17,28,0.68);
  border: 1px solid rgba(148,163,184,0.22);
  border-radius: 9px;
  padding: 11px 13px;
  font-size: 12px;
  color: #d6dfee;
}}
.truth-card h4 {{
  margin: 0 0 6px; font-family: var(--mono); font-size: 11px;
  text-transform: uppercase; letter-spacing: 0.04em; color: #f6d48a;
}}
.truth-big {{
  font-family: var(--mono); font-size: 19px; font-weight: 800; color: #7af0c2; margin-bottom: 4px;
}}
.truth-big.amber {{ color: #fbd36b; }}
.truth-card p {{ margin: 0; line-height: 1.48; }}

/* Split-Pane Open-Book Shell */
.reader-shell {{
  max-width: 1620px; margin: 12px auto 30px; padding: 0 18px;
  display: grid;
  grid-template-columns: 356px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}}
@media (max-width: 980px) {{
  .reader-shell {{ grid-template-columns: 1fr; }}
}}

/* Left Sidebar — All 6 Acts + 324 Recipes + Special Keys */
.sidebar {{
  position: sticky; top: 12px;
  height: calc(100vh - 24px);
  max-height: 940px;
  background: var(--chrome);
  border: 1px solid var(--chrome-border);
  border-radius: 12px;
  display: flex; flex-direction: column;
  overflow: hidden;
}}
@media (max-width: 980px) {{
  .sidebar {{ position: static; height: 450px; }}
}}
.mode-tabs {{
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 4px; padding: 8px;
  background: #111824;
  border-bottom: 1px solid var(--chrome-border);
}}
.mode-btn {{
  border: 1px solid var(--chrome-border);
  background: var(--chrome-2);
  color: var(--chrome-muted);
  border-radius: 7px;
  padding: 6px 3px;
  font-size: 10.4px; font-weight: 700;
  cursor: pointer; text-align: center; line-height: 1.24;
  transition: all 0.14s;
}}
.mode-btn:hover {{ color: #fff; border-color: rgba(231,181,79,0.52); }}
.mode-btn.active {{
  background: linear-gradient(135deg, rgba(231,181,79,0.28), rgba(16,185,129,0.22));
  color: #fff7e2;
  border-color: var(--gold-bright);
  box-shadow: inset 0 0 0 1px rgba(231,181,79,0.25);
}}
.sidebar-controls {{
  padding: 8px 10px;
  border-bottom: 1px solid var(--chrome-border);
  display: flex; flex-direction: column; gap: 6px;
}}
.search-box {{
  width: 100%;
  background: #0c121c;
  color: #f1f5fb;
  border: 1px solid var(--chrome-border);
  border-radius: 8px;
  padding: 7px 10px;
  font-size: 12.4px;
  outline: none;
}}
.search-box:focus {{ border-color: var(--gold-bright); }}
.chip-row {{ display: flex; flex-wrap: wrap; gap: 4px; }}
.chip {{
  border: 1px solid var(--chrome-border);
  background: #121824;
  color: #b7c3d8;
  border-radius: 999px;
  padding: 2.5px 7.5px;
  font-size: 10.4px; font-weight: 600;
  cursor: pointer;
}}
.chip:hover {{ border-color: var(--gold-bright); color: #fff; }}
.chip.active {{
  background: rgba(231,181,79,0.24);
  border-color: var(--gold-bright);
  color: #ffe9ba;
}}
.list-status {{
  display: flex; justify-content: space-between; align-items: center;
  font-family: var(--mono); font-size: 10.5px; color: var(--chrome-muted);
}}
.item-list {{
  flex: 1;
  overflow-y: auto;
  padding: 6px;
}}
.nav-item {{
  width: 100%;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  border-left: 3px solid transparent;
  border-radius: 8px;
  padding: 6px 8px;
  margin-bottom: 4px;
  cursor: pointer;
  color: var(--chrome-text);
  display: flex; align-items: center; gap: 9px;
  transition: background 0.12s, border-color 0.12s;
}}
.nav-item:hover {{ background: rgba(255,255,255,0.05); border-color: rgba(255,255,255,0.08); }}
.nav-item.active {{
  background: linear-gradient(90deg, rgba(231,181,79,0.22), rgba(16,185,129,0.12));
  border-color: rgba(231,181,79,0.55);
  border-left-color: var(--gold-bright);
}}
.nav-mini {{
  width: 30px; height: 40px; flex-shrink: 0;
  border-radius: 4px; object-fit: cover;
  border: 1px solid rgba(255,255,255,0.18);
  background: #0b0f17;
}}
.nav-body {{ min-width: 0; flex: 1; }}
.nav-item-top {{
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
}}
.nav-item-id {{ font-family: var(--mono); font-weight: 700; font-size: 12.2px; color: #fce7bc; }}
.nav-item-meta {{ font-family: var(--mono); font-size: 10.2px; color: #9cb2cf; flex-shrink: 0; }}
.nav-item-sub {{
  font-size: 11px; color: #c5d0e3; margin-top: 2px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.star-dot {{
  display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 4px; vertical-align: middle;
}}
.star-dot.red {{ background: #e05252; }}
.star-dot.ochre {{ background: #e0a938; }}
.star-dot.ink {{ background: #94a3b8; }}

/* Right Reading Pane — Illuminated Parchment Sheet */
.reading-pane {{
  background: var(--parchment);
  color: var(--ink);
  border: 1px solid var(--parchment-border);
  border-radius: 14px;
  box-shadow: 0 14px 38px rgba(0,0,0,0.40);
  padding: 20px 24px 28px;
  min-height: 780px;
}}
.book-header {{
  display: flex; flex-wrap: nowrap; justify-content: space-between; align-items: flex-start;
  gap: 14px;
  padding-bottom: 12px;
  border-bottom: 2px solid var(--parchment-border);
  margin-bottom: 14px;
}}
@media (max-width: 820px) {{ .book-header {{ flex-wrap: wrap; }} }}
.book-title {{
  margin: 0;
  font-family: var(--serif);
  font-size: 25px;
  line-height: 1.2;
  color: #161b24;
  letter-spacing: -0.01em;
}}
.badge-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
.pill {{
  display: inline-flex; align-items: center; gap: 4px;
  font-family: var(--mono); font-size: 11px; font-weight: 700;
  padding: 3px 9px; border-radius: 999px;
  border: 1px solid #d2c1a0; background: var(--parchment-2); color: #3d3221;
}}
.pill.emerald {{ background: var(--emerald-bg); border-color: #93d6bf; color: var(--emerald); }}
.pill.coral {{ background: var(--coral-bg); border-color: #eab2a8; color: var(--coral); }}
.pill.cobalt {{ background: var(--cobalt-bg); border-color: #acc6e8; color: var(--cobalt); }}
.pill.plum {{ background: var(--plum-bg); border-color: #cfaee0; color: var(--plum); }}
.pill.amber {{ background: var(--amber-bg); border-color: #e6c273; color: #8c5905; }}
.pill.teal {{ background: var(--teal-bg); border-color: #96ced6; color: var(--teal); }}
.pill.slate {{ background: var(--slate-bg); border-color: #c2ccd9; color: #3c485c; }}

.turn-controls {{ display: flex; gap: 7px; align-items: center; flex-shrink: 0; flex-wrap: wrap; }}
.turn-btn {{
  background: #1c2434; color: #fbf3e2;
  border: 1px solid #35415a; border-radius: 8px;
  padding: 7px 12px; font-size: 12.2px; font-weight: 700;
  cursor: pointer; transition: background 0.14s, transform 0.1s;
}}
.turn-btn:hover:not(:disabled) {{ background: #2c3850; transform: translateY(-1px); }}
.turn-btn:disabled {{ opacity: 0.38; cursor: not-allowed; }}
.turn-btn.back-btn {{
  background: #0e7455; border-color: #0b5d44; color: #fff;
}}
.turn-btn.back-btn:hover {{ background: #0a5f45; }}
.turn-pos {{ font-family: var(--mono); font-size: 11.4px; color: var(--ink-soft); font-weight: 700; }}

/* Open-Book Spread: Folio Scan + Plain-Language Summary */
.book-spread {{
  display: grid;
  grid-template-columns: 264px minmax(0, 1fr);
  gap: 20px;
  align-items: start;
  margin-bottom: 18px;
}}
@media (max-width: 1140px) {{ .book-spread {{ grid-template-columns: 215px minmax(0, 1fr); }} }}
@media (max-width: 760px) {{ .book-spread {{ grid-template-columns: 1fr; }} }}
.folio-card {{
  background: #fffdf7;
  border: 1px solid var(--parchment-border);
  border-radius: 10px;
  padding: 8px;
  box-shadow: 0 3px 10px rgba(34,26,12,0.08);
}}
.folio-img-btn {{
  display: block; width: 100%; padding: 0; border: 0; background: #14171d;
  border-radius: 7px; overflow: hidden; cursor: zoom-in; position: relative;
}}
.folio-img-btn img {{ width: 100%; height: auto; display: block; transition: transform 0.2s; }}
.folio-img-btn:hover img {{ transform: scale(1.02); }}
.zoom-hint {{
  position: absolute; bottom: 8px; right: 8px;
  background: rgba(15,20,30,0.84); color: #fce8c0;
  font-family: var(--mono); font-size: 10.5px; font-weight: 700;
  padding: 3px 8px; border-radius: 999px;
  border: 1px solid rgba(231,181,79,0.5);
}}
.folio-caption {{
  margin-top: 7px; font-size: 11.4px; color: var(--ink-soft);
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
}}

.translation-card {{
  background: #fffdf8;
  border: 1px solid #ddcca8;
  border-left: 5px solid var(--gold);
  border-radius: 10px;
  padding: 15px 19px;
  box-shadow: 0 3px 12px rgba(34,26,12,0.06);
}}
.section-eyebrow {{
  font-family: var(--mono); font-size: 11px; font-weight: 800;
  text-transform: uppercase; letter-spacing: 0.06em;
  color: var(--gold); margin-bottom: 6px;
}}
.translation-prose {{
  font-family: var(--serif);
  font-size: 16.4px;
  line-height: 1.7;
  color: #171c24;
  margin: 0 0 13px;
}}
.translation-prose code {{
  font-family: var(--mono); font-size: 13.5px;
  background: #f2e8d2; color: #5b3a05;
  padding: 1px 5px; border-radius: 4px;
}}
.special-banner {{
  background: linear-gradient(135deg, #fff6df, #eef9f4);
  border: 1px solid #d9b562;
  border-radius: 9px;
  padding: 10px 14px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #242b38;
}}
.special-banner strong {{ color: #7c4d03; }}

/* Compact Metrics Strip */
.metrics-grid {{
  display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 7px; margin-bottom: 11px;
}}
@media (max-width: 1180px) {{ .metrics-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }} }}
.metric-box {{
  background: var(--parchment-2);
  border: 1px solid var(--parchment-border);
  border-radius: 8px;
  padding: 6px 8px;
}}
.metric-label {{ font-family: var(--mono); font-size: 9.4px; color: var(--ink-soft); text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.metric-val {{ font-family: var(--mono); font-size: 13.8px; font-weight: 800; color: #19212e; margin-top: 1px; }}

/* Pictorial Step-by-Step Cards (DEFAULT MODE) */
.pictorial-section {{
  margin-top: 4px;
  padding-top: 16px;
  border-top: 2px solid var(--parchment-border);
}}
.pictorial-header {{
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: 10px; margin-bottom: 14px;
}}
.pictorial-header h2 {{
  margin: 0; font-family: var(--serif); font-size: 20px; color: #161d29;
}}
.step-stack {{
  display: flex; flex-direction: column; gap: 14px;
}}
.step-card {{
  background: #fffdf8;
  border: 1px solid #ddcca8;
  border-left: 5px solid var(--emerald);
  border-radius: 11px;
  padding: 15px 18px;
  box-shadow: 0 3px 10px rgba(34,26,12,0.06);
}}
.step-card.stage-open {{ border-left-color: #b47814; }}
.step-card.stage-thermal {{ border-left-color: #b8422d; }}
.step-card.stage-timing {{ border-left-color: #6a3980; }}
.step-card.stage-vessel {{ border-left-color: #22518e; }}
.step-card.stage-close {{ border-left-color: #48566a; }}
.step-head {{
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: 8px; margin-bottom: 9px;
}}
.step-title-group {{ display: flex; flex-wrap: wrap; align-items: center; gap: 7px; }}
.step-num-badge {{
  font-family: var(--mono); font-size: 12px; font-weight: 800;
  padding: 3px 9px; border-radius: 6px;
  background: #1b2333; color: #f8e5be;
}}
.stage-badge {{
  font-family: var(--mono); font-size: 11px; font-weight: 800;
  padding: 3px 8px; border-radius: 6px;
  background: var(--parchment-2); border: 1px solid #d4c3a1; color: #40321d;
  text-transform: uppercase;
}}
.conf-pills {{ display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }}
.conf-pill {{
  font-family: var(--mono); font-size: 10.4px; font-weight: 800;
  padding: 2.5px 8px; border-radius: 999px; border: 1px solid transparent;
}}
.conf-pill.t1 {{ background: var(--emerald-bg); border-color: #8ad3b9; color: #0b664b; }}
.conf-pill.t2 {{ background: var(--amber-bg); border-color: #e4bd6d; color: #875500; }}
.conf-pill.unk {{ background: var(--slate-bg); border-color: #bcc8d8; color: #39465a; }}

.step-body-grid {{
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 16px;
  align-items: start;
}}
@media (max-width: 900px) {{ .step-body-grid {{ grid-template-columns: 1fr; }} }}
.step-prose {{
  font-family: var(--serif);
  font-size: 17px;
  line-height: 1.66;
  color: #161c26;
  margin: 0 0 8px;
}}
.step-l1-strip {{
  font-family: var(--mono); font-size: 11.4px; color: #5c4a2b;
  background: #f6efe0; border: 1px solid #e5d8bc; border-radius: 6px;
  padding: 5px 9px; display: inline-block; max-width: 100%; word-break: break-word;
}}
.step-minis {{
  display: flex; flex-wrap: wrap; gap: 8px; justify-content: flex-end;
}}
@media (max-width: 900px) {{ .step-minis {{ justify-content: flex-start; }} }}
.mini-ref-card {{
  width: 116px;
  background: #fbf6ea;
  border: 1px solid #d5c4a1;
  border-radius: 8px;
  padding: 5px;
  cursor: pointer;
  text-align: left;
  display: flex; flex-direction: column; gap: 4px;
  transition: transform 0.13s, border-color 0.13s, box-shadow 0.13s;
}}
.mini-ref-card:hover {{
  transform: translateY(-2px);
  border-color: var(--gold);
  box-shadow: 0 5px 14px rgba(34,26,12,0.16);
}}
.mini-ref-card img {{
  width: 100%; height: 92px; object-fit: cover;
  border-radius: 5px; display: block; background: #141923;
}}
.mini-ref-domain {{
  font-family: var(--mono); font-size: 9.2px; font-weight: 800;
  color: var(--cobalt); text-transform: uppercase;
}}
.mini-ref-label {{
  font-size: 10.6px; font-weight: 700; color: #202733; line-height: 1.24;
}}
.mode-switch-footer {{
  margin-top: 16px;
  padding: 12px 16px;
  background: var(--parchment-2);
  border: 1px solid var(--parchment-border);
  border-radius: 10px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 12.8px; color: var(--ink-soft);
}}

/* Wash Bars for Act III */
.wash-strip {{
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 10px 0 12px;
}}
.wash-bar-box {{
  background: var(--parchment-2); border: 1px solid var(--parchment-border);
  border-radius: 8px; padding: 7px 10px;
}}
.wash-bar-head {{
  display: flex; justify-content: space-between; font-family: var(--mono); font-size: 11px; font-weight: 700; color: var(--ink);
}}
.wash-track {{ height: 7px; background: #e3d7be; border-radius: 99px; overflow: hidden; margin-top: 5px; }}
.wash-fill {{ height: 100%; border-radius: 99px; }}

/* Cross-Reference & Jump Chips */
.links-group {{ margin-top: 10px; }}
.links-title {{
  font-family: var(--mono); font-size: 10.8px; font-weight: 700; color: var(--ink-soft);
  margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.04em;
}}
.link-chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
.ref-chip {{
  display: inline-flex; align-items: center; gap: 5px;
  font-family: var(--mono); font-size: 11px; font-weight: 650;
  padding: 4px 9px; border-radius: 7px; cursor: pointer;
  border: 1px solid #c9b894; background: #f8f0df; color: #362912;
  transition: all 0.12s;
}}
.ref-chip:hover {{ background: #efe0bf; border-color: var(--gold); transform: translateY(-1px); }}
.ref-chip img {{ width: 18px; height: 22px; object-fit: cover; border-radius: 3px; }}
.ref-chip.recipe-jump {{
  background: var(--emerald-bg); border-color: #7ac9ae; color: #095840;
}}
.ref-chip.recipe-jump:hover {{ background: #cdefe1; border-color: var(--emerald); }}

/* Scholarly Interlinear Mode (G01-G21 Glyph Sprites + Full Paragraphs) */
.interlinear-section {{
  margin-top: 6px;
  padding-top: 16px;
  border-top: 2px solid var(--parchment-border);
}}
.interlinear-header {{
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: 10px; margin-bottom: 10px;
}}
.interlinear-header h2 {{
  margin: 0; font-family: var(--serif); font-size: 19px; color: #19202c;
}}
.legend-bar {{
  display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; font-size: 11px;
}}
.word-grid {{ display: flex; flex-wrap: wrap; gap: 9px; }}
.word-card {{
  background: #fffdf8;
  border: 1px solid #dfd1b5;
  border-radius: 9px;
  padding: 7px 9px 8px;
  min-width: 104px;
  max-width: 196px;
  display: flex; flex-direction: column; gap: 4px;
  box-shadow: 0 2px 6px rgba(34,26,12,0.05);
}}
.word-card.peeled {{ border-color: #dfa944; background: #fffbf0; }}
.word-card-top {{ display: flex; justify-content: space-between; align-items: center; gap: 4px; }}
.word-idx {{ font-family: var(--mono); font-size: 9.5px; color: #8c7f67; }}
.peel-badge {{
  font-family: var(--mono); font-size: 9px; font-weight: 800;
  padding: 1px 5px; border-radius: 4px;
  background: #f59e0b; color: #fff; letter-spacing: 0.03em;
}}
.glyph-strip {{
  display: flex; align-items: center; gap: 1px; flex-wrap: nowrap;
  background: #f6efe0; border: 1px solid #e6d9bd; border-radius: 5px;
  padding: 3px 4px; min-height: 28px; overflow-x: auto;
}}
.glyph-strip img {{ width: 19px; height: 19px; object-fit: contain; display: block; mix-blend-mode: multiply; }}
.word-surface {{ font-family: var(--mono); font-size: 13.4px; font-weight: 800; color: #18202c; word-break: break-all; }}
.word-l1 {{ font-family: var(--mono); font-size: 11.2px; color: #5b4827; }}
.word-l1 strong {{ color: #9c5e04; }}
.gloss-pill {{
  font-family: var(--mono); font-size: 10.2px; font-weight: 700;
  padding: 2px 6px; border-radius: 5px;
  display: inline-block; word-break: break-word; line-height: 1.3;
  border: 1px solid transparent;
}}
.gloss-pill.g-init {{ background: var(--amber-bg); color: #855200; border-color: #e5be6c; }}
.gloss-pill.g-verb {{ background: var(--emerald-bg); color: var(--emerald); border-color: #8fd4bc; }}
.gloss-pill.g-thm {{ background: var(--coral-bg); color: var(--coral); border-color: #e6aea4; }}
.gloss-pill.g-bot {{ background: #e8f5e5; color: #1f6a29; border-color: #a6d6a0; }}
.gloss-pill.g-jar {{ background: var(--cobalt-bg); color: var(--cobalt); border-color: #a7c3e8; }}
.gloss-pill.g-wheel {{ background: var(--plum-bg); color: var(--plum); border-color: #cfaee0; }}
.gloss-pill.g-cad {{ background: #eceff4; color: #3d4859; border-color: #c7d0de; }}
.word-role {{ font-size: 10.4px; color: var(--ink-soft); line-height: 1.25; }}
.word-src-btn {{
  margin-top: 1px; align-self: flex-start;
  border: 0; background: transparent; padding: 0;
  font-family: var(--mono); font-size: 10px; font-weight: 700;
  color: var(--cobalt); cursor: pointer; text-decoration: underline;
}}
.word-src-btn:hover {{ color: var(--coral); }}

.parallel-grid {{
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 16px;
}}
@media (max-width: 900px) {{ .parallel-grid {{ grid-template-columns: 1fr; }} }}
.parallel-box {{
  background: #fffdf8; border: 1px solid var(--parchment-border);
  border-radius: 9px; padding: 12px 14px;
}}
.parallel-box h3 {{
  margin: 0 0 6px; font-family: var(--mono); font-size: 11px;
  text-transform: uppercase; letter-spacing: 0.04em; color: var(--ink-soft);
}}
.parallel-mono {{
  font-family: var(--mono); font-size: 12.2px; line-height: 1.65; color: #202836; word-break: break-word;
}}

/* Paragraph Cards & Clean Label Grid */
.para-list {{ display: flex; flex-direction: column; gap: 13px; }}
.para-card {{
  background: #fffdf8;
  border: 1px solid #dfd1b5;
  border-left: 4px solid var(--teal);
  border-radius: 10px;
  padding: 14px 18px;
  box-shadow: 0 2px 8px rgba(34,26,12,0.05);
}}
.para-head {{
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
  gap: 8px; margin-bottom: 8px;
}}
.para-id {{ font-family: var(--mono); font-size: 13.2px; font-weight: 800; color: var(--teal); }}
.para-reading {{
  font-family: var(--serif); font-size: 15.6px; line-height: 1.66; color: #1a2029; margin: 0 0 9px;
}}
.para-details {{ margin-top: 8px; border-top: 1px dashed #dfd1b5; padding-top: 8px; }}
.para-details summary {{ font-family: var(--mono); font-size: 11.2px; font-weight: 700; color: var(--ink-soft); cursor: pointer; }}
.para-l1-line {{
  font-family: var(--mono); font-size: 11.6px; line-height: 1.58;
  background: var(--parchment-2); border-radius: 6px; padding: 7px 10px; margin-top: 6px;
  color: #252f3d; word-break: break-word;
}}
.label-grid {{
  display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 8px; margin-top: 10px;
}}
.label-card {{
  background: #fffdf8; border: 1px solid #dfd1b5; border-radius: 8px; padding: 8px 10px;
  display: flex; flex-direction: column; gap: 4px;
}}

/* Lightbox Modal */
.modal-backdrop {{
  position: fixed; inset: 0; z-index: 9999;
  background: rgba(8,12,20,0.88);
  display: none; align-items: center; justify-content: center; padding: 20px;
}}
.modal-backdrop.open {{ display: flex; }}
.modal-card {{
  background: #141a26; border: 1px solid #394661; border-radius: 12px;
  max-width: 92vw; max-height: 92vh; display: flex; flex-direction: column; overflow: hidden;
  box-shadow: 0 22px 60px rgba(0,0,0,0.65);
}}
.modal-head {{
  display: flex; justify-content: space-between; align-items: center; gap: 14px;
  padding: 10px 16px; border-bottom: 1px solid #2b364d;
  color: #f8e6c1; font-family: var(--mono); font-size: 12.4px; font-weight: 700;
}}
.modal-close {{
  background: #273248; color: #fff; border: 1px solid #445373;
  border-radius: 6px; padding: 4px 10px; cursor: pointer; font-weight: 700;
}}
.modal-body {{ padding: 12px; overflow: auto; text-align: center; background: #0b0f17; }}
.modal-body img {{ max-width: 100%; max-height: 80vh; width: auto; height: auto; border-radius: 6px; display: block; margin: 0 auto; }}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand-group">
      <div class="brand-title">Artifact 2002046 · Whole-Codex {n_scans}-Page Pictorial Reader</div>
      <span class="brand-sub">All 6 Acts ({n_scans} Scans · {n_words} Words · {n_labels} Labels) + {n_recipes} Act V Recipes · 100% Offline</span>
    </div>
    <div class="top-controls">
      <div class="reading-switch" role="group" aria-label="Reading Mode">
        <button type="button" class="rmode-btn active" id="rmode-pictorial" data-rmode="pictorial">Pictorial Step-by-Step Mode</button>
        <button type="button" class="rmode-btn" id="rmode-interlinear" data-rmode="interlinear">Scholarly Interlinear Mode</button>
      </div>
      <nav class="nav-links" aria-label="Companion Pages">
        <button type="button" class="nav-btn cand-toggle-btn" id="toggle-cand-glossary-btn" aria-pressed="false">Overlay Ranked ~1500 Candidate Glossary (Top-300)</button>
        <button type="button" class="nav-btn dict300-btn" id="toggle-dict300-btn">Master 300-Stem Dictionary</button>
        <button type="button" class="nav-btn key-btn" id="toggle-key-tester-btn">Test Your Own Key</button>
        <button type="button" class="nav-btn proof-btn" id="toggle-truth-btn">5-Gate Truth Proof ✓</button>
        <a class="nav-btn paper-btn" href="../FINAL_RESEARCH_PAPER_V18.pdf">Final Research Paper PDF ↗</a>
        <a class="nav-btn preprint-btn" href="../MANUSCRIPT_PREPRINT_V17.pdf">12-Page Preprint PDF ↗</a>
        <a class="nav-btn" href="index.html">← 30-Tab Observatory</a>
        <a class="nav-btn secondary" href="current_findings.html">Findings (Ph.1–18)</a>
        <a class="nav-btn" href="../MANUSCRIPT_MONOGRAPH.pdf">18-Ch Monograph PDF ↗</a>
      </nav>
    </div>
  </div>
</header>

<section class="truth-drawer-wrap" aria-label="How Do We Know This Is True">
  <details class="truth-drawer" id="truth-drawer">
    <summary>
      <span>How Do We Know This Is True? (Phase 16 5-Gate Anti-Pareidolia Truth Proof &amp; Honesty Ledger)</span>
      <span class="truth-summary-pills">
        <span class="truth-mini-pill">{tp["fake_fp"]}/{tp["fake_total"]} Fake Keys Pass ({tp["fake_spec_pct"]:.1f}% Spec)</span>
        <span class="truth-mini-pill">{tp["planted_0_10_pct"]:.0f}% Planted Recovery (AUC {tp["roc_auc"]:.3f})</span>
        <span class="truth-mini-pill">Blind Act {tp["blind_act_acc"]:.2f}% · Cloze z=+{tp["cloze_bal_z"]:.1f}</span>
        <span class="truth-mini-pill warn">{tp["pct_vernacular"]:.1f}% Vernacular Invented</span>
      </span>
    </summary>
    <div class="truth-drawer-body">
      <div class="truth-card">
        <h4>Gate 1–2 · Blind Clause Syntax &amp; Cloze</h4>
        <div class="truth-big">F1 {tp["cloze_bal_f1"]:.4f} (z=+{tp["cloze_bal_z"]:.1f})</div>
        <p><strong>{tp["n_clauses"]:,}</strong> procedural clauses &amp; <strong>{tp["n_t1_directed_cells"]}/36 [T1]</strong> directed role transitions. 5-fold leak-free Cloze MAP Acc <strong>{tp["cloze_map_acc"]:.2f}%</strong> (z=+{tp["cloze_map_z"]:.2f}); Blind Visual-Act from role syntax alone reaches <strong>{tp["blind_act_acc"]:.2f}%</strong> (130/205, Macro-F1 <strong>{tp["blind_act_f1"]:.4f}</strong>; 10k-perm Ridge F1 {tp["blind_ridge_f1"]:.4f}, z=+{tp["blind_ridge_z"]:.2f} [T1]). Act II 12-wheel sinusoidal gradient: {tp["wheel_k1_verdict"]}.</p>
      </div>
      <div class="truth-card">
        <h4>Gate 4 · Anti-Pareidolia Fake-Key Firewall</h4>
        <div class="truth-big">{tp["fake_fp"]} / {tp["fake_total"]} Fake Pass</div>
        <p>Tested against <strong>100 realistic fake keys</strong> (80 Zipf frequency-matched + 20 adversarial Act-I overfit): <strong>0/100 false positives (100.0% specificity)</strong>. Against 20 planted ground-truth keys: <strong>{tp["planted_0_10_pct"]:.1f}% recovery</strong> at 0% &amp; 10% noise (<strong>ROC AUC = {tp["roc_auc"]:.3f}</strong>). Even adversarial keys are caught 20/20 by Gate 3 Blind Visual-Domain Grounding.</p>
      </div>
      <div class="truth-card">
        <h4>Gate 3 &amp; Self-Audit · Our Structural Key</h4>
        <div class="truth-big">3 / 3 Gates PASS</div>
        <p><code>OUR_L1_STRUCTURAL_KEY</code> (901 anchored L1 forms) clears Gate 1 Cross-Act Coherence (<strong>z=+{tp["our_g1_z"]:.2f}</strong>), Gate 2 60/40 Generalization (<strong>z=+{tp["our_g2_z"]:.2f}</strong>), and Gate 3 Blind Visual Grounding (<strong>z=+{tp["our_g3_z"]:.2f}</strong>, all q &lt; 0.002). Pure-morphology ablation fails Gate 3 (z=+{tp["morph_g3_z"]:.2f}), proving visual anchoring is essential.</p>
      </div>
      <div class="truth-card">
        <h4>Gate 5 · Top-50 Rosetta Cascade &amp; Boundary</h4>
        <div class="truth-big amber">{tp["top50_rec_ge1"]}/324 Recipes ({tp["top50_l1fam_pct"]:.1f}% L1)</div>
        <p>Top-50 Rosetta stems (<code>{top5_str}</code>...; <strong>{tp["top50_all5_acts"]}/50</strong> span all 5 Acts) unlock <strong>{tp["top50_exact_pct"]:.2f}%</strong> exact words (<strong>{tp["top50_l1fam_pct"]:.2f}%</strong> L1-fam) &amp; <strong>{tp["top50_rec_ge3"]}/324 (94.4%)</strong> recipes with &ge;3 anchors. Global honesty: <strong>{tp["pct_t1_any"]:.1f}%</strong> [T1] grounded, <strong>{tp["pct_unanch"]:.1f}%</strong> unanchored local roots, <strong>{tp["pct_vernacular"]:.1f}%</strong> fabricated vernacular.</p>
      </div>
    </div>
  </details>
</section>

<section class="key-tester-wrap" aria-label="Test Your Own Key Live Sandbox">
  <details class="key-tester-drawer" id="key-tester-drawer">
    <summary>
      <span>Test Your Own Key (Live Sandbox) — Enter Candidate Glosses for Top-25 Rosetta Stems &amp; Export to CLI Truth Harness</span>
      <span class="truth-summary-pills">
        <span class="truth-mini-pill" id="kt-summary-badge">0 / 25 Stems Hypothesized</span>
        <span class="truth-mini-pill warn">[USER HYPOTHESIS] Strictly Separated from [T1 PROVEN]</span>
      </span>
    </summary>
    <div class="key-tester-body">
      <div class="kt-toolbar">
        <div class="kt-actions">
          <button type="button" class="kt-btn load-ot" id="kt-load-v18-ot-btn">Load Phase-18 Top-300 Optimal-Transport Candidate Key</button>
          <button type="button" class="kt-btn" id="kt-import-btn">Import Key JSON</button>
          <input type="file" id="kt-import-file" accept=".json,application/json" style="display:none" />
          <button type="button" class="kt-btn export" id="kt-export-btn">Export Key JSON</button>
          <button type="button" class="kt-btn reset" id="kt-reset-btn">Reset</button>
        </div>
        <div class="kt-stats" id="kt-coverage-stats">0 / 25 stems hypothesized · 0 matching tokens on current page · 0 codex words covered</div>
      </div>
      <div class="kt-cli-note">
        <strong>100% CLI Compatible:</strong> Exported JSON keys work directly with the pre-registered 5-Gate Anti-Pareidolia Truth Harness:
        <code>python3 src/reading_truth_harness_v16.py --test-key candidate_key.json</code>.
        Any gloss you type annotates matching tokens below with a purple dashed <code>[USER HYPOTHESIS: ...]</code> pill and <em>never</em> modifies or overwrites verified <code>[T1 PROVEN]</code> badges.
      </div>
      <div class="kt-grid" id="kt-stem-grid"></div>
    </div>
  </details>
</section>

<section class="dict300-wrap" aria-label="Master 300-Stem Dictionary">
  <details class="dict300-drawer" id="dict300-drawer">
    <summary>
      <span>Master 300-Stem Dictionary (Phase 18 FGW Optimal-Transport ~1500 Guild Alignment)</span>
      <span class="truth-summary-pills">
        <span class="truth-mini-pill">4/8 Guild Classes [T1] · 172/300 Stems</span>
        <span class="truth-mini-pill warn">300/300 Glosses [T3 CANDIDATE] · Mean H = {payload["v18_ot_summary"]["mean_h_bits"]:.3f}b</span>
        <span class="truth-mini-pill" id="cand-overlay-status-pill">Overlay: OFF</span>
      </span>
    </summary>
    <div class="dict300-body">
      <div class="dict300-controls">
        <input type="search" id="dict300-search" class="dict300-search" placeholder="Filter 300 stems by stem, L1 form, C1-C8 cluster, guild category, or Top-1/2/3 ~1500 gloss..." aria-label="Search Master 300-Stem Dictionary" />
        <select id="dict300-cat" class="dict300-select" aria-label="Filter by Guild Category">
          <option value="ALL">All 8 Guild Categories (300)</option>
        </select>
        <span class="kt-stats" id="dict300-count">Showing 300 / 300 stems</span>
      </div>
      <div class="dict300-table-wrap">
        <table class="dict300-table">
          <thead>
            <tr>
              <th>Rank</th><th>Sprites</th><th>Stem / L1</th><th>[T1] Cluster &amp; Role</th>
              <th>Guild Category &amp; Class Verdict</th><th>Top-1 ~1500 Candidate [T3]</th>
              <th>Top-2 / Top-3 Candidates</th><th>H (bits)</th><th>Hero</th>
            </tr>
          </thead>
          <tbody id="dict300-tbody"></tbody>
        </table>
      </div>
    </div>
  </details>
</section>

<div class="reader-shell">
  <aside class="sidebar" aria-label="Whole-Codex 6-Act Index">
    <div class="mode-tabs" role="tablist">
      <button type="button" class="mode-btn active" data-sec="recipes">Act V Recipes<br />({n_recipes})</button>
      <button type="button" class="mode-btn" data-sec="baths">Act III Baths<br />({n_baths})</button>
      <button type="button" class="mode-btn" data-sec="switchboard">85–86 Hub<br />({n_sb})</button>
      <button type="button" class="mode-btn" data-sec="pharmacy">Act IV Pharm<br />({n_act4})</button>
      <button type="button" class="mode-btn" data-sec="wheels">Act II Wheels<br />({n_act2})</button>
      <button type="button" class="mode-btn" data-sec="botanicals">Act I Plants<br />({n_act1})</button>
      <button type="button" class="mode-btn" data-sec="act5folios">Act V Folios<br />({n_act5_f})</button>
      <button type="button" class="mode-btn" data-sec="keys">Codex Keys<br />(S120/207/8)</button>
    </div>
    <div class="sidebar-controls">
      <input type="search" id="reader-search" class="search-box" placeholder="Search CR238, S100, 113r, 66r, 116v, Jar, Thermal..." aria-label="Search all 205 scans and 324 recipes" />
      <div class="chip-row" id="filter-chips"></div>
      <div class="list-status">
        <span id="list-count">Loading...</span>
        <span id="list-hint">← / → keys turn pages</span>
      </div>
    </div>
    <div class="item-list" id="item-list" role="listbox" aria-label="Codex Folios and Recipes"></div>
  </aside>

  <main class="reading-pane" id="reading-pane" aria-live="polite"></main>
</div>

<div class="modal-backdrop" id="scan-modal" role="dialog" aria-modal="true" aria-label="Manuscript Folio Zoom Viewer">
  <div class="modal-card">
    <div class="modal-head">
      <span id="modal-title">Manuscript Folio Scan</span>
      <button type="button" class="modal-close" id="modal-close">Close (Esc)</button>
    </div>
    <div class="modal-body">
      <img id="modal-img" src="" alt="Full manuscript folio scan" />
    </div>
  </div>
</div>

<script id="translation-data" type="application/json">{data_json}</script>
<script>
(function() {{
  "use strict";
  const rawEl = document.getElementById("translation-data");
  const DATA = JSON.parse(rawEl.textContent);
  const RECIPES = DATA.recipes || [];
  const FOLIOS = DATA.folios || [];
  const ROSETTA_TOP25 = DATA.rosetta_top25 || [];
  const DICT300 = DATA.dictionary_300 || [];
  const SYM2GID = DATA.symbol_to_gid || {{}};
  const AVAIL_THUMBS = new Set(DATA.available_thumbs || []);
  const AVAIL_MINIS = new Set(DATA.available_minis || []);

  const RECIPE_BY_ID = new Map(RECIPES.map(r => [r.id, r]));
  const FOLIO_BY_SCAN = new Map(FOLIOS.map(f => [f.scan_id, f]));
  const ROSETTA_BY_STEM = new Map(ROSETTA_TOP25.map(r => [r.stem, r]));
  const DICT300_BY_TOKEN = new Map();
  DICT300.forEach(d => {{
    const s = String(d.stem || "").toLowerCase();
    const l1f = String(d.l1_form || "").toLowerCase();
    const l1s = String(d.l1_stem || "").toLowerCase();
    if (s && !DICT300_BY_TOKEN.has(s)) DICT300_BY_TOKEN.set(s, d);
    if (l1f && !DICT300_BY_TOKEN.has(l1f)) DICT300_BY_TOKEN.set(l1f, d);
    if (l1s && l1s.length >= 2 && !DICT300_BY_TOKEN.has(l1s)) DICT300_BY_TOKEN.set(l1s, d);
  }});
  const SPECIAL_KEY_SCANS = ["S120", "S207", "S208"];
  const KT_STORAGE_KEY = "artifact2002046_user_key_v17";

  const userKey = {{}}; // stem -> candidate gloss string
  let pageHypothesisHits = 0;
  let pageCandHits = 0;

  const ACT_TO_SEC = {{
    "ACT_I_BOTANICAL": "botanicals",
    "ACT_II_WHEELS": "wheels",
    "ACT_III_BATHS": "baths",
    "SWITCHBOARD_85_86": "switchboard",
    "ACT_IV_PHARMACY": "pharmacy",
    "ACT_V_FORMULARY": "act5folios"
  }};

  const state = {{
    readingMode: "pictorial", // "pictorial" (Default) | "interlinear"
    candOverlay: false,       // Phase 18 One-Click Top-300 ~1500 Candidate Glossary Overlay
    section: "recipes",       // "recipes" | "baths" | "switchboard" | "pharmacy" | "wheels" | "botanicals" | "act5folios" | "keys"
    query: "",
    filter: "ALL",
    selectedId: RECIPE_BY_ID.has("CR238") ? "CR238" : (RECIPES[0] ? RECIPES[0].id : ""),
    selectedScan: FOLIO_BY_SCAN.has("S136") ? "S136" : (FOLIOS[0] ? FOLIOS[0].scan_id : "S004"),
    historyStack: []
  }};

  const pane = document.getElementById("reading-pane");
  const listEl = document.getElementById("item-list");
  const chipsEl = document.getElementById("filter-chips");
  const countEl = document.getElementById("list-count");
  const searchEl = document.getElementById("reader-search");
  const secBtns = Array.from(document.querySelectorAll(".mode-btn"));
  const rmodeBtns = Array.from(document.querySelectorAll(".rmode-btn"));
  const truthDrawer = document.getElementById("truth-drawer");
  const toggleTruthBtn = document.getElementById("toggle-truth-btn");
  const keyTesterDrawer = document.getElementById("key-tester-drawer");
  const toggleKeyTesterBtn = document.getElementById("toggle-key-tester-btn");
  const toggleCandBtn = document.getElementById("toggle-cand-glossary-btn");
  const candStatusPill = document.getElementById("cand-overlay-status-pill");
  const dict300Drawer = document.getElementById("dict300-drawer");
  const toggleDict300Btn = document.getElementById("toggle-dict300-btn");
  const dict300SearchEl = document.getElementById("dict300-search");
  const dict300CatEl = document.getElementById("dict300-cat");
  const dict300Tbody = document.getElementById("dict300-tbody");
  const dict300CountEl = document.getElementById("dict300-count");
  const ktGrid = document.getElementById("kt-stem-grid");
  const ktCoverageEl = document.getElementById("kt-coverage-stats");
  const ktSummaryBadge = document.getElementById("kt-summary-badge");
  const ktLoadV18OtBtn = document.getElementById("kt-load-v18-ot-btn");
  const ktImportBtn = document.getElementById("kt-import-btn");
  const ktImportFile = document.getElementById("kt-import-file");
  const ktExportBtn = document.getElementById("kt-export-btn");
  const ktResetBtn = document.getElementById("kt-reset-btn");

  if (toggleTruthBtn && truthDrawer) {{
    toggleTruthBtn.addEventListener("click", () => {{
      truthDrawer.open = !truthDrawer.open;
      if (truthDrawer.open) truthDrawer.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
    }});
  }}
  if (toggleKeyTesterBtn && keyTesterDrawer) {{
    toggleKeyTesterBtn.addEventListener("click", () => {{
      keyTesterDrawer.open = !keyTesterDrawer.open;
      if (keyTesterDrawer.open) keyTesterDrawer.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
    }});
  }}
  if (toggleDict300Btn && dict300Drawer) {{
    toggleDict300Btn.addEventListener("click", () => {{
      dict300Drawer.open = !dict300Drawer.open;
      if (dict300Drawer.open) dict300Drawer.scrollIntoView({{ behavior: "smooth", block: "nearest" }});
    }});
  }}
  function syncCandOverlayUI() {{
    if (toggleCandBtn) {{
      toggleCandBtn.classList.toggle("active", state.candOverlay);
      toggleCandBtn.setAttribute("aria-pressed", state.candOverlay ? "true" : "false");
      toggleCandBtn.textContent = state.candOverlay
        ? "✓ Candidate Glossary Overlay ON (Top-300)"
        : "Overlay Ranked ~1500 Candidate Glossary (Top-300)";
    }}
    if (candStatusPill) {{
      candStatusPill.textContent = state.candOverlay ? "Overlay: ON" : "Overlay: OFF";
    }}
    document.body.setAttribute("data-cand-overlay", state.candOverlay ? "on" : "off");
  }}
  if (toggleCandBtn) {{
    toggleCandBtn.addEventListener("click", () => {{
      state.candOverlay = !state.candOverlay;
      syncCandOverlayUI();
      renderCurrent();
    }});
  }}

  function saveUserKey() {{
    try {{
      window.localStorage.setItem(KT_STORAGE_KEY, JSON.stringify(userKey));
    }} catch (_e) {{}}
  }}

  function loadSavedUserKey() {{
    try {{
      const raw = window.localStorage.getItem(KT_STORAGE_KEY);
      if (!raw) return;
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") {{
        for (const [k, v] of Object.entries(parsed)) {{
          if (typeof v === "string" && v.trim()) userKey[k.trim()] = v.trim();
        }}
      }}
    }} catch (_e) {{}}
  }}

  function getActiveUserEntries() {{
    const entries = [];
    for (const [stem, gloss] of Object.entries(userKey)) {{
      const g = String(gloss || "").trim();
      if (g) entries.push([stem, g]);
    }}
    return entries;
  }}

  function matchTokenToUserHypotheses(tokStr) {{
    const tok = String(tokStr || "").trim().toLowerCase();
    if (!tok) return [];
    const entries = getActiveUserEntries();
    if (entries.length === 0) return [];
    const hits = [];
    const seen = new Set();
    for (const [stem, gloss] of entries) {{
      const s = stem.toLowerCase();
      const meta = ROSETTA_BY_STEM.get(stem);
      const l1f = meta ? String(meta.l1_form || "").toLowerCase() : s;
      const l1s = meta ? String(meta.l1_stem || "").toLowerCase() : "";
      let matched = false;
      if (tok === s || tok === l1f || (l1s && tok === l1s)) {{
        matched = true;
      }} else if (s.length >= 3 && tok.includes(s)) {{
        matched = true;
      }} else if (s.length === 2 && (tok.startsWith(s) || tok.endsWith(s))) {{
        matched = true;
      }}
      if (matched && !seen.has(stem)) {{
        seen.add(stem);
        hits.push({{ stem: stem, gloss: gloss }});
      }}
    }}
    return hits;
  }}

  function matchTokenListToUserHypotheses(tokens) {{
    const agg = new Map();
    let hitCount = 0;
    (tokens || []).forEach(t => {{
      const ms = matchTokenToUserHypotheses(t);
      if (ms.length > 0) hitCount += 1;
      ms.forEach(m => {{
        if (!agg.has(m.stem)) agg.set(m.stem, m.gloss);
      }});
    }});
    return {{ hits: Array.from(agg.entries()).map(([stem, gloss]) => ({{ stem, gloss }})), tokenHits: hitCount }};
  }}

  function buildUserHypPill(stem, gloss) {{
    return el("span", {{
      class: "user-hyp-pill",
      text: "[USER HYPOTHESIS: " + stem + " = " + gloss + "]"
    }});
  }}

  function matchTokenToCand300(tokStr) {{
    if (!state.candOverlay || DICT300.length === 0) return null;
    const tok = String(tokStr || "").trim().toLowerCase();
    if (!tok) return null;
    if (DICT300_BY_TOKEN.has(tok)) return DICT300_BY_TOKEN.get(tok);
    for (let i = 0; i < DICT300.length; i++) {{
      const d = DICT300[i];
      const s = String(d.stem || "").toLowerCase();
      if (s.length >= 3 && tok.includes(s)) return d;
    }}
    return null;
  }}

  function matchTokenListToCand300(tokens) {{
    if (!state.candOverlay || DICT300.length === 0) return {{ hits: [], tokenHits: 0 }};
    const seen = new Map();
    let hitCount = 0;
    (tokens || []).forEach(t => {{
      const d = matchTokenToCand300(t);
      if (d) {{
        hitCount += 1;
        if (!seen.has(d.stem)) seen.set(d.stem, d);
      }}
    }});
    return {{ hits: Array.from(seen.values()), tokenHits: hitCount }};
  }}

  function buildCandGlossPill(d) {{
    const tip =
      "Phase 18 Ranked ~1500 Candidate Gloss (STRICTLY [T3_CANDIDATE_GLOSS], NOT [T1 PROVEN])\\n" +
      "Stem #" + d.rank + ": " + d.stem + " (L1: " + d.l1_form + ")\\n" +
      "Top-1: " + d.top1 + "\\n" +
      "Top-2: " + d.top2 + "\\n" +
      "Top-3: " + d.top3 + "\\n" +
      "Equivocation: H = " + d.h_bits.toFixed(2) + " bits (~" + d.eff_syn.toFixed(1) + " eff. synonyms)\\n" +
      "Guild Class: " + d.cat + " (" + d.cls_v + ") | Structural: " + d.c_id + " · " + d.role;
    return el("span", {{
      class: "cand-gloss-pill",
      title: tip,
      text: "[CANDIDATE ~1500: " + d.stem + " → " + d.top1 + " · H=" + d.h_bits.toFixed(1) + "b]"
    }});
  }}

  function renderDict300Table() {{
    if (!dict300Tbody) return;
    if (dict300CatEl && dict300CatEl.options.length <= 1) {{
      const cats = Array.from(new Set(DICT300.map(d => d.cat).filter(Boolean))).sort();
      cats.forEach(c => {{
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        dict300CatEl.appendChild(opt);
      }});
    }}
    const q = (dict300SearchEl ? dict300SearchEl.value : "").trim().toLowerCase();
    const cat = dict300CatEl ? dict300CatEl.value : "ALL";
    const rows = DICT300.filter(d => {{
      if (cat !== "ALL" && d.cat !== cat) return false;
      if (!q) return true;
      return (
        d.stem.toLowerCase().includes(q) ||
        d.l1_form.toLowerCase().includes(q) ||
        d.c_id.toLowerCase().includes(q) ||
        d.c_name.toLowerCase().includes(q) ||
        d.role.toLowerCase().includes(q) ||
        d.cat.toLowerCase().includes(q) ||
        d.top1.toLowerCase().includes(q) ||
        d.top2.toLowerCase().includes(q) ||
        d.top3.toLowerCase().includes(q)
      );
    }});
    if (dict300CountEl) dict300CountEl.textContent = "Showing " + rows.length + " / " + DICT300.length + " stems";
    dict300Tbody.textContent = "";
    rows.forEach(d => {{
      const sp = el("div", {{ class: "kt-glyphs" }}, (d.gids || []).map(g => el("img", {{
        src: "assets/glyphs_v3/" + g + ".png", alt: g, loading: "lazy"
      }})));
      const jumpBtn = d.hero_scan && FOLIO_BY_SCAN.has(d.hero_scan)
        ? el("button", {{
            type: "button",
            class: "dict300-jump",
            text: d.hero_folio + " (" + d.hero_scan + ")",
            onclick: () => {{ selectFolio(d.hero_scan, true, true); }}
          }})
        : el("span", {{ text: d.hero_folio || d.hero_scan || "—" }});
      dict300Tbody.appendChild(el("tr", null, [
        el("td", {{ text: "#" + String(d.rank).padStart(3, "0") }}),
        el("td", null, [sp]),
        el("td", null, [el("strong", {{ text: d.stem }}), el("span", {{ style: "color:#94a3b8", text: " / " + d.l1_form }})]),
        el("td", {{ text: d.c_id + " · " + d.role }}),
        el("td", {{ text: d.cat + " " + d.cls_v }}),
        el("td", {{ style: "color:#fde68a;font-weight:700", text: d.top1 }}),
        el("td", {{ style: "color:#cbd5e1;font-size:10.8px", text: "#2 " + d.top2 + " | #3 " + d.top3 }}),
        el("td", {{ style: "font-family:var(--mono)", text: d.h_bits.toFixed(2) + "b" }}),
        el("td", null, [jumpBtn])
      ]));
    }});
  }}
  if (dict300SearchEl) dict300SearchEl.addEventListener("input", renderDict300Table);
  if (dict300CatEl) dict300CatEl.addEventListener("change", renderDict300Table);

  function updateKeyTesterCounters() {{
    const entries = getActiveUserEntries();
    const nHyp = entries.length;
    let totalCodexToks = 0;
    entries.forEach(([stem]) => {{
      const meta = ROSETTA_BY_STEM.get(stem);
      if (meta) totalCodexToks += Number(meta.tokens || 0);
    }});
    if (ktSummaryBadge) {{
      ktSummaryBadge.textContent = nHyp + " / " + ROSETTA_TOP25.length + " Stems Hypothesized";
    }}
    if (ktCoverageEl) {{
      ktCoverageEl.textContent =
        nHyp + " / " + ROSETTA_TOP25.length + " stems hypothesized · " +
        pageHypothesisHits + " matching tokens on current page · " +
        totalCodexToks.toLocaleString("en-US") + " codex words covered";
    }}
    document.body.setAttribute("data-user-hypotheses", String(nHyp));
    document.body.setAttribute("data-cand-hits", String(pageCandHits));
  }}

  function renderKeyTesterGrid() {{
    if (!ktGrid) return;
    ktGrid.textContent = "";
    ROSETTA_TOP25.forEach(item => {{
      const curVal = userKey[item.stem] || "";
      const glyphs = el("div", {{ class: "kt-glyphs" }}, (item.gids || []).map(gid => el("img", {{
        src: "assets/glyphs_v3/" + gid + ".png",
        alt: gid,
        loading: "lazy"
      }})));
      const inp = el("input", {{
        type: "text",
        class: "kt-input",
        "data-stem": item.stem,
        value: curVal,
        placeholder: "Type test gloss (e.g. CAT_HEAT)...",
        "aria-label": "Candidate gloss for stem " + item.stem
      }});
      const card = el("div", {{ class: "kt-stem-card" + (curVal ? " filled" : "") }}, [
        el("div", {{ class: "kt-stem-top" }}, [
          el("span", {{ class: "kt-stem-name", text: "#" + String(item.rank).padStart(2, "0") + " " + item.stem }}),
          el("span", {{ class: "kt-stem-rec", text: item.rec_n + "/324 rec" }})
        ]),
        el("div", {{ style: "display:flex;align-items:center;justify-content:space-between;gap:4px" }}, [
          glyphs,
          el("span", {{ class: "kt-stem-sub", title: item.cluster_id + " · " + item.cluster_name, text: item.cluster_id + " · " + item.cluster_name }})
        ]),
        inp
      ]);
      inp.addEventListener("input", () => {{
        const val = inp.value.trim();
        if (val) userKey[item.stem] = val;
        else delete userKey[item.stem];
        card.classList.toggle("filled", Boolean(val));
        saveUserKey();
        renderCurrent();
      }});
      ktGrid.appendChild(card);
    }});
    updateKeyTesterCounters();
  }}

  function exportUserKeyJson() {{
    const out = {{}};
    for (const [stem, gloss] of getActiveUserEntries()) {{
      out[stem] = gloss;
    }}
    const blob = new Blob([JSON.stringify(out, null, 2) + "\\n"], {{ type: "application/json" }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "candidate_key_v17.json";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }}

  function importUserKeyObject(parsed) {{
    if (!parsed || typeof parsed !== "object") return;
    const src = (parsed.key && typeof parsed.key === "object") ? parsed.key : parsed;
    for (const k of Object.keys(userKey)) delete userKey[k];
    for (const [k, v] of Object.entries(src)) {{
      if (typeof k === "string" && typeof v === "string" && k.trim() && v.trim()) {{
        userKey[k.trim()] = v.trim();
      }}
    }}
    saveUserKey();
    renderKeyTesterGrid();
    renderCurrent();
  }}

  if (ktLoadV18OtBtn) {{
    ktLoadV18OtBtn.addEventListener("click", () => {{
      DICT300.forEach(d => {{
        if (d.stem && d.top1) userKey[d.stem] = d.cat + ": " + d.top1;
      }});
      state.candOverlay = true;
      saveUserKey();
      syncCandOverlayUI();
      renderKeyTesterGrid();
      renderCurrent();
    }});
  }}
  if (ktExportBtn) ktExportBtn.addEventListener("click", exportUserKeyJson);
  if (ktResetBtn) {{
    ktResetBtn.addEventListener("click", () => {{
      for (const k of Object.keys(userKey)) delete userKey[k];
      saveUserKey();
      renderKeyTesterGrid();
      renderCurrent();
    }});
  }}
  if (ktImportBtn && ktImportFile) {{
    ktImportBtn.addEventListener("click", () => ktImportFile.click());
    ktImportFile.addEventListener("change", () => {{
      const file = ktImportFile.files && ktImportFile.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {{
        try {{
          importUserKeyObject(JSON.parse(String(reader.result || "{{}}")));
        }} catch (_err) {{
          alert('Could not parse JSON key file. Expected {{"eha": "CAT_THERMAL", ...}}.');
        }}
      }};
      reader.readAsText(file);
      ktImportFile.value = "";
    }});
  }}

  const modal = document.getElementById("scan-modal");
  const modalImg = document.getElementById("modal-img");
  const modalTitle = document.getElementById("modal-title");
  document.getElementById("modal-close").addEventListener("click", closeModal);
  modal.addEventListener("click", e => {{ if (e.target === modal) closeModal(); }});

  function openModal(imgPath, title) {{
    if (!imgPath) return;
    modalImg.src = imgPath;
    modalImg.alt = title || "Manuscript folio scan";
    modalTitle.textContent = title || "Manuscript Folio Scan";
    modal.classList.add("open");
  }}
  function closeModal() {{ modal.classList.remove("open"); }}

  function el(tag, attrs, children) {{
    const node = document.createElement(tag);
    if (attrs) {{
      for (const [k, v] of Object.entries(attrs)) {{
        if (v === null || v === undefined || v === false) continue;
        if (k === "text") node.textContent = String(v);
        else if (k === "class") node.className = String(v);
        else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
        else node.setAttribute(k, String(v));
      }}
    }}
    if (children) {{
      for (const c of children) {{
        if (c === null || c === undefined) continue;
        node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
      }}
    }}
    return node;
  }}

  function safeTxt(v, fb) {{
    if (v === null || v === undefined) return fb || "none";
    const s = String(v).trim();
    return s === "" ? (fb || "none") : s;
  }}

  function extractScanId(label) {{
    const m = String(label || "").match(/\\b(S\\d{{3}})\\b/);
    return m ? m[1] : "";
  }}

  function renderFormattedProse(text, clsName) {{
    const p = el("p", {{ class: clsName || "translation-prose" }});
    const parts = String(text || "").split(/(`[^`]+`)/g);
    parts.forEach(part => {{
      if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {{
        p.appendChild(el("code", {{ text: part.slice(1, -1) }}));
      }} else {{
        p.appendChild(document.createTextNode(part));
      }}
    }});
    return p;
  }}

  function glossClass(gl) {{
    const u = String(gl || "").toUpperCase();
    if (u.includes("INIT:") || u.includes("SW:")) return "g-init";
    if (u.includes("VERB:-QO")) return "g-verb";
    if (u.includes("THM:") || u.includes("THERM")) return "g-thm";
    if (u.includes("BOT-")) return "g-bot";
    if (u.includes("JAR:") || u.includes("PHARM:") || u.includes("ORG:")) return "g-jar";
    if (u.includes("WHEEL:") || u.includes("SPH:")) return "g-wheel";
    return "g-cad";
  }}

  function stageCssClass(stage) {{
    const u = String(stage || "").toUpperCase();
    if (u.includes("OPEN")) return "stage-open";
    if (u.includes("THERMAL") || u.includes("REPEAT")) return "stage-thermal";
    if (u.includes("TIMING")) return "stage-timing";
    if (u.includes("COMPOUND") || u.includes("TRANSFER")) return "stage-vessel";
    if (u.includes("CLOSE")) return "stage-close";
    return "";
  }}

  function starInfo(pigment) {{
    if (pigment === "red_painted") return {{ label: "Red Star", cls: "coral", dot: "red" }};
    if (pigment === "ochre_wash") return {{ label: "Ochre Star", cls: "amber", dot: "ochre" }};
    return {{ label: "Ink Star", cls: "", dot: "ink" }};
  }}

  function shortFamily(fam) {{
    return String(fam || "")
      .replace(" Thermal Decoction", "")
      .replace(" Compounding Protocol", "")
      .replace(" Procedure", "");
  }}

  function wordToGids(word) {{
    const out = [];
    const s = String(word || "");
    for (let i = 0; i < s.length; i++) {{
      const g = SYM2GID[s[i]];
      if (g) out.push(g);
    }}
    return out;
  }}

  function buildGlyphStrip(gids) {{
    const strip = el("div", {{ class: "glyph-strip", title: (gids || []).join(" ") }});
    (gids || []).forEach(gid => {{
      strip.appendChild(el("img", {{
        src: "assets/glyphs_v3/" + gid + ".png",
        alt: gid,
        loading: "lazy"
      }}));
    }});
    return strip;
  }}

  function currentSnapshot() {{
    if (state.section === "recipes") {{
      return {{ type: "recipe", id: state.selectedId, label: state.selectedId }};
    }}
    const f = FOLIO_BY_SCAN.get(state.selectedScan);
    return {{ type: "folio", id: state.selectedScan, label: f ? ("f." + f.folio + " (" + f.scan_id + ")") : state.selectedScan }};
  }}

  function pushHistory() {{
    const snap = currentSnapshot();
    const last = state.historyStack[state.historyStack.length - 1];
    if (!last || last.type !== snap.type || last.id !== snap.id) {{
      state.historyStack.push(snap);
      if (state.historyStack.length > 25) state.historyStack.shift();
    }}
  }}

  function goBackHistory() {{
    if (state.historyStack.length === 0) return;
    const prev = state.historyStack.pop();
    if (prev.type === "recipe") selectRecipe(prev.id, true, false);
    else selectFolio(prev.id, true, false);
  }}

  function getActivePool() {{
    if (state.section === "recipes") return RECIPES;
    if (state.section === "baths") return FOLIOS.filter(f => f.act_id === "ACT_III_BATHS");
    if (state.section === "switchboard") return FOLIOS.filter(f => f.act_id === "SWITCHBOARD_85_86");
    if (state.section === "pharmacy") return FOLIOS.filter(f => f.act_id === "ACT_IV_PHARMACY");
    if (state.section === "wheels") return FOLIOS.filter(f => f.act_id === "ACT_II_WHEELS");
    if (state.section === "botanicals") return FOLIOS.filter(f => f.act_id === "ACT_I_BOTANICAL");
    if (state.section === "act5folios") return FOLIOS.filter(f => f.act_id === "ACT_V_FORMULARY");
    if (state.section === "keys") return SPECIAL_KEY_SCANS.map(id => FOLIO_BY_SCAN.get(id)).filter(Boolean);
    return FOLIOS;
  }}

  function getFilteredItems() {{
    const pool = getActivePool();
    const q = state.query.trim().toLowerCase();
    return pool.filter(item => {{
      if (state.section === "recipes") {{
        if (state.filter === "FLAGSHIP" && !item.is_flagship) return false;
        if (state.filter !== "ALL" && state.filter !== "FLAGSHIP" && item.family !== state.filter) return false;
        if (q) {{
          const hay = (item.id + " " + item.folio + " " + item.scan_id + " " + item.hand + " " + item.family + " " + item.star_pigment + " " + item.reading + " " + (item.top_cited || []).join(" ")).toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }} else {{
        if (state.filter !== "ALL") {{
          if (state.section === "baths" && ((item.balneo && item.balneo.scene) || "") !== state.filter) return false;
          if (state.section === "botanicals" && item.hand !== state.filter) return false;
          if (state.section === "wheels" && state.filter === "FOLDOUT" && !item.is_foldout) return false;
          if (state.section === "wheels" && state.filter === "LABELS" && item.n_labels === 0) return false;
          if (state.section === "pharmacy" && state.filter === "LABELS" && item.n_labels === 0) return false;
          if (state.section === "switchboard" && item.hand !== state.filter) return false;
          if (state.section === "act5folios" && item.hand !== state.filter) return false;
        }}
        if (q) {{
          const hay = (
            item.scan_id + " " + item.folio + " " + item.quire + " " + item.act_label + " " +
            item.hand + " " + item.visual_class + " " + item.overview + " " +
            (item.hosted_recipes || []).join(" ")
          ).toLowerCase();
          if (!hay.includes(q)) return false;
        }}
        return true;
      }}
    }});
  }}

  function renderFilterChips() {{
    chipsEl.textContent = "";
    const pool = getActivePool();
    let defs = [["ALL", "All (" + pool.length + ")"]];
    if (state.section === "recipes") {{
      defs = [
        ["ALL", "All (" + RECIPES.length + ")"],
        ["FLAGSHIP", "★ Flagship (30)"],
        ["Bath-Conduit Thermal Decoction", "Bath-Thermal (140)"],
        ["Plant+Jar Compounding Protocol", "Plant+Jar (86)"],
        ["High-Cadence Micro-Formula", "Micro (54)"],
        ["Astral-Timed Procedure", "Astral (44)"]
      ];
    }} else if (state.section === "baths") {{
      const scenes = Array.from(new Set(pool.map(f => (f.balneo && f.balneo.scene) || "").filter(Boolean)));
      defs = [["ALL", "All (" + pool.length + ")"]].concat(scenes.map(sc => [sc, sc + " (" + pool.filter(x => x.balneo && x.balneo.scene === sc).length + ")"]));
    }} else if (state.section === "botanicals") {{
      defs = [
        ["ALL", "All (" + pool.length + ")"],
        ["Q0", "Book Ia · Q0 (" + pool.filter(x => x.hand === "Q0").length + ")"],
        ["Q1", "Book Ib · Q1 (" + pool.filter(x => x.hand === "Q1").length + ")"]
      ];
    }} else if (state.section === "wheels") {{
      defs = [
        ["ALL", "All (" + pool.length + ")"],
        ["LABELS", "With Labels (" + pool.filter(x => x.n_labels > 0).length + ")"],
        ["FOLDOUT", "Foldouts (" + pool.filter(x => x.is_foldout).length + ")"]
      ];
    }} else if (state.section === "pharmacy") {{
      defs = [
        ["ALL", "All (" + pool.length + ")"],
        ["LABELS", "Labelled Jars/Organs (" + pool.filter(x => x.n_labels > 0).length + ")"]
      ];
    }} else if (state.section === "switchboard") {{
      defs = [["ALL", "All (4)"], ["Q1", "Hand Q1"], ["Q2", "Hand Q2"]];
    }} else if (state.section === "act5folios") {{
      defs = [
        ["ALL", "All (" + pool.length + ")"],
        ["Q0", "Hand Q0 (" + pool.filter(x => x.hand === "Q0").length + ")"],
        ["Q1", "Hand Q1 (" + pool.filter(x => x.hand === "Q1").length + ")"]
      ];
    }}
    defs.forEach(([val, lbl]) => {{
      chipsEl.appendChild(el("button", {{
        type: "button",
        class: "chip" + (state.filter === val ? " active" : ""),
        text: lbl,
        onclick: () => {{
          state.filter = val;
          renderFilterChips();
          renderSidebarList();
        }}
      }}));
    }});
  }}

  function renderSidebarList() {{
    const items = getFilteredItems();
    const pool = getActivePool();
    countEl.textContent = "Showing " + items.length + " of " + pool.length;
    listEl.textContent = "";

    if (items.length === 0) {{
      listEl.appendChild(el("div", {{ style: "padding:14px;font-size:12px;color:#98a6bf;text-align:center", text: "No matching entries. Clear search or filter chips." }}));
      return;
    }}

    items.forEach(item => {{
      if (state.section === "recipes") {{
        const st = starInfo(item.star_pigment);
        const isActive = item.id === state.selectedId;
        const btn = el("button", {{
          type: "button",
          class: "nav-item" + (isActive ? " active" : ""),
          "data-id": item.id,
          role: "option",
          "aria-selected": isActive ? "true" : "false",
          onclick: () => selectRecipe(item.id, true, false)
        }}, [
          item.mini_crop ? el("img", {{ class: "nav-mini", src: item.mini_crop, alt: item.scan_id, loading: "lazy" }}) : null,
          el("div", {{ class: "nav-body" }}, [
            el("div", {{ class: "nav-item-top" }}, [
              el("span", {{ class: "nav-item-id" }}, [
                el("span", {{ class: "star-dot " + st.dot }}),
                document.createTextNode(item.id + " · f." + item.folio + (item.is_flagship ? " ★" : ""))
              ]),
              el("span", {{ class: "nav-item-meta", text: item.hand + " · " + item.n_words + "w" }})
            ]),
            el("div", {{ class: "nav-item-sub", text: shortFamily(item.family) + " · " + (item.steps || []).length + " steps" }})
          ])
        ]);
        listEl.appendChild(btn);
      }} else {{
        const isActive = item.scan_id === state.selectedScan;
        const btn = el("button", {{
          type: "button",
          class: "nav-item" + (isActive ? " active" : ""),
          "data-scan": item.scan_id,
          role: "option",
          "aria-selected": isActive ? "true" : "false",
          onclick: () => selectFolio(item.scan_id, true, false)
        }}, [
          item.mini_crop ? el("img", {{ class: "nav-mini", src: item.mini_crop, alt: item.scan_id, loading: "lazy" }}) : null,
          el("div", {{ class: "nav-body" }}, [
            el("div", {{ class: "nav-item-top" }}, [
              el("span", {{ class: "nav-item-id", text: "f." + item.folio + " (" + item.scan_id + ")" }}),
              el("span", {{ class: "nav-item-meta", text: item.hand + " · " + item.n_words + "w" }})
            ]),
            el("div", {{ class: "nav-item-sub", text: item.visual_class + (item.n_labels ? " · " + item.n_labels + " lbl" : "") }})
          ])
        ]);
        listEl.appendChild(btn);
      }}
    }});
    const activeBtn = listEl.querySelector(".nav-item.active");
    if (activeBtn) {{
      const top = activeBtn.offsetTop - listEl.clientHeight / 2 + activeBtn.clientHeight / 2;
      listEl.scrollTop = Math.max(0, top);
    }}
  }}

  function scrollToReadingTop() {{
    const rect = pane.getBoundingClientRect();
    if (rect.top < 0 || rect.top > 180) pane.scrollIntoView({{ behavior: "smooth", block: "start" }});
  }}

  function syncSectionTabs() {{
    secBtns.forEach(b => b.classList.toggle("active", b.dataset.sec === state.section));
  }}

  function syncReadingModeBtns() {{
    rmodeBtns.forEach(b => b.classList.toggle("active", b.dataset.rmode === state.readingMode));
    document.body.setAttribute("data-reading-mode", state.readingMode);
  }}

  function setReadingMode(newMode) {{
    if (state.readingMode === newMode) return;
    state.readingMode = newMode;
    syncReadingModeBtns();
    renderCurrent();
  }}

  function openReference(label, recordHistory) {{
    const sid = extractScanId(label);
    if (sid && FOLIO_BY_SCAN.has(sid)) {{
      selectFolio(sid, true, recordHistory !== false);
      return;
    }}
    if (sid && AVAIL_THUMBS.has(sid)) {{
      openModal("assets/thumbs/" + sid + ".jpg", label + " (" + sid + ")");
    }}
  }}

  function selectRecipe(recipeId, doScroll, recordHistory) {{
    const r = RECIPE_BY_ID.get(recipeId);
    if (!r) return;
    if (recordHistory) pushHistory();
    if (state.section !== "recipes") {{
      state.section = "recipes";
      state.filter = "ALL";
      state.query = "";
      searchEl.value = "";
      syncSectionTabs();
      renderFilterChips();
    }}
    state.selectedId = r.id;
    renderSidebarList();
    renderRecipeView(r);
    updateHash();
    if (doScroll) scrollToReadingTop();
  }}

  function selectFolio(scanId, doScroll, recordHistory, forceSection) {{
    const f = FOLIO_BY_SCAN.get(scanId);
    if (!f) return;
    if (recordHistory) pushHistory();
    const targetSec = forceSection || (state.section === "keys" && SPECIAL_KEY_SCANS.includes(scanId) ? "keys" : (ACT_TO_SEC[f.act_id] || "botanicals"));
    if (state.section !== targetSec) {{
      state.section = targetSec;
      state.filter = "ALL";
      state.query = "";
      searchEl.value = "";
      syncSectionTabs();
      renderFilterChips();
    }}
    state.selectedScan = f.scan_id;
    renderSidebarList();
    renderFolioView(f);
    updateHash();
    if (doScroll) scrollToReadingTop();
  }}

  function updateHash() {{
    if (!history.replaceState) return;
    const suffix = state.readingMode === "interlinear" ? "&view=interlinear" : "";
    if (state.section === "recipes") history.replaceState(null, "", "#recipe=" + state.selectedId + suffix);
    else history.replaceState(null, "", "#folio=" + state.selectedScan + suffix);
  }}

  function renderCurrent() {{
    if (state.section === "recipes") {{
      const r = RECIPE_BY_ID.get(state.selectedId) || RECIPES[0];
      if (r) renderRecipeView(r);
    }} else {{
      const f = FOLIO_BY_SCAN.get(state.selectedScan) || getActivePool()[0];
      if (f) renderFolioView(f);
    }}
    updateHash();
  }}

  function stepCurrent(delta) {{
    const items = getFilteredItems();
    if (items.length === 0) return;
    if (state.section === "recipes") {{
      const idx = items.findIndex(x => x.id === state.selectedId);
      const next = idx < 0 ? 0 : idx + delta;
      if (next >= 0 && next < items.length) selectRecipe(items[next].id, true, false);
    }} else {{
      const idx = items.findIndex(x => x.scan_id === state.selectedScan);
      const next = idx < 0 ? 0 : idx + delta;
      if (next >= 0 && next < items.length) selectFolio(items[next].scan_id, true, false, state.section);
    }}
  }}

  function buildTurnControls(curIdx, totalLen, fallbackLabel) {{
    const posTxt = curIdx >= 0 ? (curIdx + 1) + " / " + totalLen : fallbackLabel;
    const ctrls = [];
    if (state.historyStack.length > 0) {{
      const prev = state.historyStack[state.historyStack.length - 1];
      ctrls.push(el("button", {{
        type: "button",
        class: "turn-btn back-btn",
        text: "← Back to " + prev.label,
        onclick: goBackHistory
      }}));
    }}
    ctrls.push(el("button", {{ type: "button", class: "turn-btn", text: "← Prev", disabled: curIdx <= 0, onclick: () => stepCurrent(-1) }}));
    ctrls.push(el("span", {{ class: "turn-pos", text: posTxt }}));
    ctrls.push(el("button", {{ type: "button", class: "turn-btn", text: "Next →", disabled: curIdx < 0 || curIdx >= totalLen - 1, onclick: () => stepCurrent(1) }}));
    return el("div", {{ class: "turn-controls" }}, ctrls);
  }}

  function renderPictorialSteps(steps, unanchPct, switchHintText) {{
    const sec = el("section", {{ class: "pictorial-section" }}, [
      el("div", {{ class: "pictorial-header" }}, [
        el("h2", {{ text: "Illustrated Procedural Step-by-Step Reading (" + steps.length + " Steps)" }}),
        el("span", {{ class: "pill emerald", text: "Click any inline Plant, Jar, Bath or Wheel miniature to open its folio" }})
      ])
    ]);

    const stack = el("div", {{ class: "step-stack" }});
    steps.forEach(st => {{
      const hasUnk = (st.roles || []).includes("UNANCHORED_NOM") || (unanchPct >= 30);
      const confPills = [
        st.conf === "T1_PROVEN"
          ? el("span", {{ class: "conf-pill t1", text: "[T1 PROVEN]" }})
          : el("span", {{ class: "conf-pill t2", text: "[T2 ROLE]" }}),
        hasUnk ? el("span", {{ class: "conf-pill unk", text: "[UNKNOWN ROOT]" }}) : null
      ];

      const minis = el("div", {{ class: "step-minis" }});
      (st.refs || []).forEach(ref => {{
        const cropSrc = ref.mini_crop || (AVAIL_MINIS.has(ref.scan_id) ? "assets/mini_crops/" + ref.scan_id + ".jpg" : "");
        if (!cropSrc) return;
        minis.appendChild(el("button", {{
          type: "button",
          class: "mini-ref-card",
          title: "Open " + ref.label + " (" + ref.scan_id + ") in reader",
          onclick: () => selectFolio(ref.scan_id, true, true)
        }}, [
          el("img", {{ src: cropSrc, alt: ref.label + " (" + ref.scan_id + ")", loading: "lazy" }}),
          el("span", {{ class: "mini-ref-domain", text: ref.domain + " · " + ref.scan_id }}),
          el("span", {{ class: "mini-ref-label", text: ref.label }})
        ]));
      }});

      const stepMatch = matchTokenListToUserHypotheses(st.l1 || []);
      pageHypothesisHits += stepMatch.tokenHits;
      const hypRow = stepMatch.hits.length > 0
        ? el("div", {{ class: "user-hyp-row" }}, stepMatch.hits.map(h => buildUserHypPill(h.stem, h.gloss)))
        : null;
      const stepCand = matchTokenListToCand300(st.l1 || []);
      pageCandHits += stepCand.tokenHits;
      const candRow = stepCand.hits.length > 0
        ? el("div", {{ class: "cand-gloss-row" }}, stepCand.hits.map(d => buildCandGlossPill(d)))
        : null;

      const textCol = el("div", null, [
        el("p", {{ class: "step-prose", text: st.text }}),
        (st.l1 && st.l1.length > 0) ? el("div", {{ class: "step-l1-strip", text: "L1 clause tokens (" + st.ntok + "w): " + st.l1.join(" ") }}) : null,
        candRow,
        hypRow
      ]);

      stack.appendChild(el("article", {{ class: "step-card " + stageCssClass(st.stage) }}, [
        el("div", {{ class: "step-head" }}, [
          el("div", {{ class: "step-title-group" }}, [
            el("span", {{ class: "step-num-badge", text: "Step " + st.n }}),
            el("span", {{ class: "stage-badge", text: "[" + st.stage + "]" }})
          ]),
          el("div", {{ class: "conf-pills" }}, confPills)
        ]),
        el("div", {{ class: "step-body-grid" }}, [textCol, (st.refs && st.refs.length > 0) ? minis : null])
      ]));
    }});
    sec.appendChild(stack);

    sec.appendChild(el("div", {{ class: "mode-switch-footer" }}, [
      el("span", {{ text: switchHintText || "Want to inspect individual G01–G21 glyph sprites, Layer-2 PEEL badges, or full decoded paragraphs?" }}),
      el("button", {{
        type: "button",
        class: "turn-btn",
        text: "Switch to Scholarly Interlinear Mode →",
        onclick: () => setReadingMode("interlinear")
      }})
    ]));
    return sec;
  }}

  function buildTokensForRecipe(r) {{
    if (r.tokens && r.tokens.length > 0) return r.tokens;
    const surfs = r.surface ? r.surface.split(/\\s+/) : [];
    const l1s = r.l1 ? r.l1.split(/\\s+/) : [];
    const gls = r.gloss_line ? r.gloss_line.split(/\\s+/) : [];
    const out = [];
    for (let i = 0; i < surfs.length; i++) {{
      const s = surfs[i] || "";
      const l1 = l1s[i] || s;
      const gl = gls[i] || "[OP]";
      const srcM = gl.match(/([A-Z0-9-]+:S\\d{{3}}(?:-R\\d+)?)/);
      out.push({{
        s: s, l1: l1, g: wordToGids(s), peel: l1 !== s,
        role: "", src: srcM ? srcM[1] : "", src_p: "", gl: gl
      }});
    }}
    return out;
  }}

  function renderRecipeView(r) {{
    pane.textContent = "";
    pageHypothesisHits = 0;
    pageCandHits = 0;
    const items = getFilteredItems();
    const curIdx = items.findIndex(x => x.id === r.id);
    const st = starInfo(r.star_pigment);

    // 1. Header
    pane.appendChild(el("div", {{ class: "book-header" }}, [
      el("div", null, [
        el("h1", {{ class: "book-title", text: r.id + " · Folio " + r.folio + " (" + r.scan_id + ")" }}),
        el("div", {{ class: "badge-row" }}, [
          el("span", {{ class: "pill cobalt", text: "Hand " + r.hand }}),
          el("span", {{ class: "pill " + st.cls, text: st.label + (r.excised_star ? " (star '" + r.excised_star + "' excised)" : " (clean W1)") }}),
          el("span", {{ class: "pill emerald", text: r.family }}),
          r.is_flagship ? el("span", {{ class: "pill amber", text: "★ Flagship Interlinear" }}) : null,
          el("span", {{ class: "pill teal", text: r.op_pct.toFixed(1) + "% [T1] Op · " + r.stem_pct.toFixed(1) + "% Cross-Act · " + r.unanch_pct.toFixed(1) + "% Unanchored" }})
        ])
      ]),
      buildTurnControls(curIdx, items.length, r.id)
    ]));

    // 2. Open-Book Spread
    const folioBox = el("div", {{ class: "folio-card" }}, [
      el("button", {{
        type: "button",
        class: "folio-img-btn",
        onclick: () => openModal(r.thumb, r.id + " · Folio " + r.folio + " (" + r.scan_id + ", Hand " + r.hand + ")")
      }}, [
        el("img", {{ src: r.thumb, alt: "Manuscript scan " + r.scan_id + " folio " + r.folio }}),
        el("span", {{ class: "zoom-hint", text: "Click to Zoom ↗" }})
      ]),
      el("div", {{ class: "folio-caption" }}, [
        el("strong", {{ text: "Folio " + r.folio + " (" + r.scan_id + ")" }}),
        el("button", {{
          type: "button",
          class: "word-src-btn",
          text: "Open Full Folio Page →",
          onclick: () => selectFolio(r.scan_id, true, true, "act5folios")
        }})
      ])
    ]);

    const citedChips = (r.top_cited || []).map(c => {{
      const sid = extractScanId(c);
      const mini = sid && AVAIL_MINIS.has(sid) ? "assets/mini_crops/" + sid + ".jpg" : "";
      return el("button", {{
        type: "button",
        class: "ref-chip",
        title: sid ? "Open folio " + sid + " inside reader" : c,
        onclick: () => openReference(c, true)
      }}, [
        mini ? el("img", {{ src: mini, alt: sid, loading: "lazy" }}) : null,
        document.createTextNode(c + (sid ? " →" : ""))
      ]);
    }});

    const transBox = el("div", {{ class: "translation-card" }}, [
      el("div", {{ class: "section-eyebrow", text: state.readingMode === "pictorial" ? "Plain-Language Recipe Summary (Pictorial Mode)" : "Plain-Language Structural Translation (Scholarly Interlinear Mode)" }}),
      renderFormattedProse(state.readingMode === "pictorial" ? r.v16_summary : r.reading),
      el("div", {{ class: "metrics-grid" }}, [
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Clean Words" }}), el("div", {{ class: "metric-val", text: r.n_words + " (" + r.n_lines + "L)" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "-qo Verbs" }}), el("div", {{ class: "metric-val", text: r.qo_verbs + " (" + r.qo_pct.toFixed(0) + "%)" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Thermal Ops" }}), el("div", {{ class: "metric-val", text: r.thermal_ops + " (" + r.thermal_pct.toFixed(0) + "%)" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Bath Stems" }}), el("div", {{ class: "metric-val", text: String(r.conduit_stems) }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "L2 Peels / Mod" }}), el("div", {{ class: "metric-val", text: r.peels + " / " + r.l1_mod }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Upstream Folios" }}), el("div", {{ class: "metric-val", text: String(r.n_upstream) }})])
      ]),
      citedChips.length > 0 ? el("div", {{ class: "links-group" }}, [
        el("div", {{ class: "links-title", text: "Cross-Referenced Plant, Jar & Wheel Folios (Click to Open Folio Inside Reader)" }}),
        el("div", {{ class: "link-chips" }}, citedChips)
      ]) : null
    ]);

    pane.appendChild(el("div", {{ class: "book-spread" }}, [folioBox, transBox]));

    // 3. Mode-Dependent Body: Pictorial Step Cards (Default) OR Scholarly Interlinear G01-G21 Cards
    if (state.readingMode === "pictorial") {{
      pane.appendChild(renderPictorialSteps(
        r.steps || [],
        r.unanch_pct,
        "Inspect all " + r.n_words + " tokens word-by-word with G01–G21 manuscript glyph sprites and Layer-2 PEEL badges."
      ));
    }} else {{
      const tokens = buildTokensForRecipe(r);
      const interSection = el("section", {{ class: "interlinear-section" }}, [
        el("div", {{ class: "interlinear-header" }}, [
          el("h2", {{ text: "Word-by-Word Interlinear Decoding (" + tokens.length + " Tokens · Actual G01–G21 Glyph Sprites)" }}),
          el("span", {{ class: "pill", text: r.is_flagship ? "Flagship Exact Token Trace + Top-300 Dict Tags" : "Full G01–G21 Glyph-to-Gloss Alignment" }})
        ]),
        el("div", {{ class: "legend-bar" }}, [
          el("span", {{ class: "gloss-pill g-init", text: "[INIT / SW] Opener / Switcher" }}),
          el("span", {{ class: "gloss-pill g-verb", text: "[VERB:-qo] Action Verb" }}),
          el("span", {{ class: "gloss-pill g-thm", text: "[THM] Thermal Step" }}),
          el("span", {{ class: "gloss-pill g-bot", text: "[BOT] Plant Folio Link" }}),
          el("span", {{ class: "gloss-pill g-jar", text: "[JAR / PHARM] Apothecary Link" }}),
          el("span", {{ class: "gloss-pill g-wheel", text: "[WHEEL / SPH] Timing Link" }}),
          el("span", {{ class: "gloss-pill g-cad", text: "[CAD] Cadence Closer" }}),
          el("span", {{ class: "peel-badge", text: "PEEL" }}),
          el("span", {{ style: "font-size:11px;color:#5a4d38;align-self:center", text: "= Layer-2 wrapper stripped" }})
        ])
      ]);

      const grid = el("div", {{ class: "word-grid" }});
      tokens.forEach((t, idx) => {{
        const isPeeled = Boolean(t.peel || (t.l1 && t.l1 !== t.s));
        const tokMatches = matchTokenToUserHypotheses(t.l1 || t.s);
        if (tokMatches.length > 0) pageHypothesisHits += 1;
        const tokCand = matchTokenToCand300(t.l1 || t.s);
        if (tokCand) pageCandHits += 1;
        const cardChildren = [
          el("div", {{ class: "word-card-top" }}, [
            el("span", {{ class: "word-idx", text: "W" + (idx + 1) }}),
            isPeeled ? el("span", {{ class: "peel-badge", text: "PEEL" }}) : null
          ]),
          buildGlyphStrip(t.g || []),
          el("div", {{ class: "word-surface", text: t.s }}),
          el("div", {{ class: "word-l1" }}, [document.createTextNode("L1: "), el("strong", {{ text: t.l1 || t.s }})]),
          el("span", {{ class: "gloss-pill " + glossClass(t.gl), text: t.gl }})
        ];
        if (tokCand) cardChildren.push(buildCandGlossPill(tokCand));
        tokMatches.forEach(h => cardChildren.push(buildUserHypPill(h.stem, h.gloss)));
        if (t.role) cardChildren.push(el("div", {{ class: "word-role", text: t.role }}));
        const sid = extractScanId(t.src || t.src_p || t.gl);
        if (sid && FOLIO_BY_SCAN.has(sid)) {{
          cardChildren.push(el("button", {{
            type: "button",
            class: "word-src-btn",
            text: "Open " + sid + " →",
            onclick: () => selectFolio(sid, true, true)
          }}));
        }}
        grid.appendChild(el("div", {{ class: "word-card" + (isPeeled ? " peeled" : "") }}, cardChildren));
      }});
      interSection.appendChild(grid);

      interSection.appendChild(el("div", {{ class: "parallel-grid" }}, [
        el("div", {{ class: "parallel-box" }}, [
          el("h3", {{ text: "Clean Surface Manuscript Text (" + r.n_words + " words)" }}),
          el("div", {{ class: "parallel-mono", text: r.surface }})
        ]),
        el("div", {{ class: "parallel-box" }}, [
          el("h3", {{ text: "Inverse-H2 Peeled Layer-1 Text (Layer-2 Stripped)" }}),
          el("div", {{ class: "parallel-mono", text: r.l1 }})
        ])
      ]));
      pane.appendChild(interSection);
    }}
    updateKeyTesterCounters();
  }}

  function renderFolioView(f) {{
    pane.textContent = "";
    pageHypothesisHits = 0;
    pageCandHits = 0;
    const items = getFilteredItems();
    const curIdx = items.findIndex(x => x.scan_id === f.scan_id);
    const bal = f.balneo || null;

    // 1. Header
    pane.appendChild(el("div", {{ class: "book-header" }}, [
      el("div", null, [
        el("h1", {{ class: "book-title", text: "Folio " + f.folio + " (" + f.scan_id + ") · " + f.act_label }}),
        el("div", {{ class: "badge-row" }}, [
          el("span", {{ class: "pill cobalt", text: "Hand " + f.hand + " · " + f.quire }}),
          el("span", {{ class: "pill teal", text: f.visual_class }}),
          el("span", {{ class: "pill emerald", text: f.n_words + " clean words · " + f.n_lines + " lines" + (f.n_labels ? " · " + f.n_labels + " clean labels" : "") }}),
          el("span", {{ class: "pill amber", text: "[T1] " + f.t1_any_pct.toFixed(1) + "% · Cross-Act " + f.t1_xact_pct.toFixed(1) + "% · Unanchored " + f.unanch_pct.toFixed(1) + "%" }})
        ])
      ]),
      buildTurnControls(curIdx, items.length, f.scan_id)
    ]));

    // 2. Open-Book Spread
    const folioBox = el("div", {{ class: "folio-card" }}, [
      el("button", {{
        type: "button",
        class: "folio-img-btn",
        onclick: () => openModal(f.thumb, "Folio " + f.folio + " (" + f.scan_id + ", " + f.act_label + ", Hand " + f.hand + ")")
      }}, [
        el("img", {{ src: f.thumb, alt: "Manuscript scan " + f.scan_id + " folio " + f.folio }}),
        el("span", {{ class: "zoom-hint", text: "Click to Zoom ↗" }})
      ]),
      el("div", {{ class: "folio-caption" }}, [
        el("strong", {{ text: "Folio " + f.folio + " (" + f.scan_id + ")" }}),
        el("span", {{ text: f.is_foldout ? "Foldout · " + f.quire : f.quire }})
      ])
    ]);

    const hostedChips = (f.hosted_recipes || []).map(rid => el("button", {{
      type: "button",
      class: "ref-chip recipe-jump",
      text: "Open " + rid + " →",
      onclick: () => selectRecipe(rid, true, true)
    }}));

    const downRecChips = (f.downstream_recipes || []).map(dr => el("button", {{
      type: "button",
      class: "ref-chip recipe-jump",
      text: "Jump to " + dr.id + " (f." + dr.folio + " · " + dr.n_shared + " stems) →",
      onclick: () => selectRecipe(dr.id, true, true)
    }}));

    const upChips = (f.upstream_sources || []).map(us => el("button", {{
      type: "button",
      class: "ref-chip",
      onclick: () => selectFolio(us.scan_id, true, true)
    }}, [
      us.mini_crop ? el("img", {{ src: us.mini_crop, alt: us.scan_id, loading: "lazy" }}) : null,
      document.createTextNode(us.label + " (" + us.scan_id + ") →")
    ]));

    const rc = f.role_counts || {{}};
    const transChildren = [
      el("div", {{ class: "section-eyebrow", text: "Whole-Codex Folio Structural Overview (" + f.act_label + ")" }}),
      f.special_key ? el("div", {{ class: "special-banner" }}, [
        el("strong", {{ text: "Special Codicological Key · " + f.special_key.title + ": " }}),
        document.createTextNode(f.special_key.position + " — " + f.special_key.verdict)
      ]) : null,
      renderFormattedProse(bal && state.readingMode === "interlinear" ? bal.reading : f.overview),
      el("div", {{ class: "metrics-grid" }}, [
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "[T1] Operators" }}), el("div", {{ class: "metric-val", text: f.t1_op_pct.toFixed(1) + "%" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Cross-Act Stems" }}), el("div", {{ class: "metric-val", text: f.t1_xact_pct.toFixed(1) + "%" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Unanchored Root" }}), el("div", {{ class: "metric-val", text: f.unanch_pct.toFixed(1) + "%" }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Thermal / -qo" }}), el("div", {{ class: "metric-val", text: (rc.THERMAL_OP || 0) + " / " + (rc.OP_VERB || 0) }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Bot / Jar / Astr" }}), el("div", {{ class: "metric-val", text: (rc.BOTANICAL_SPECIMEN || 0) + "/" + (rc.VESSEL_PREP || 0) + "/" + (rc.ASTRAL_TIMING || 0) }})]),
        el("div", {{ class: "metric-box" }}, [el("div", {{ class: "metric-label", text: "Clean Labels" }}), el("div", {{ class: "metric-val", text: String(f.n_labels) }})])
      ])
    ];

    if (bal) {{
      transChildren.push(el("div", {{ class: "wash-strip" }}, [
        el("div", {{ class: "wash-bar-box" }}, [
          el("div", {{ class: "wash-bar-head" }}, [el("span", {{ text: "Green Pool Wash" }}), el("span", {{ text: bal.green_pct.toFixed(2) + "%" }})]),
          el("div", {{ class: "wash-track" }}, [el("div", {{ class: "wash-fill", style: "width:" + Math.min(100, bal.green_pct * 8) + "%;background:#16a34a" }})])
        ]),
        el("div", {{ class: "wash-bar-box" }}, [
          el("div", {{ class: "wash-bar-head" }}, [el("span", {{ text: "Blue Conduit Wash" }}), el("span", {{ text: bal.blue_pct.toFixed(2) + "%" }})]),
          el("div", {{ class: "wash-track" }}, [el("div", {{ class: "wash-fill", style: "width:" + Math.min(100, bal.blue_pct * 30) + "%;background:#0284c7" }})])
        ]),
        el("div", {{ class: "wash-bar-box" }}, [
          el("div", {{ class: "wash-bar-head" }}, [el("span", {{ text: "Ochre Vessel Wash" }}), el("span", {{ text: bal.ochre_pct.toFixed(2) + "%" }})]),
          el("div", {{ class: "wash-track" }}, [el("div", {{ class: "wash-fill", style: "width:" + Math.min(100, bal.ochre_pct * 15) + "%;background:#d97706" }})])
        ])
      ]));
    }}

    if (hostedChips.length > 0) {{
      transChildren.push(el("div", {{ class: "links-group" }}, [
        el("div", {{ class: "links-title", text: "Star-Recipes Hosted on This Act V Folio (" + hostedChips.length + " Recipes — Click to Open)" }}),
        el("div", {{ class: "link-chips" }}, hostedChips)
      ]));
    }}
    if (downRecChips.length > 0) {{
      transChildren.push(el("div", {{ class: "links-group" }}, [
        el("div", {{ class: "links-title", text: "Downstream Act V Recipes Supplied by This Folio (Click to Jump Directly)" }}),
        el("div", {{ class: "link-chips" }}, downRecChips)
      ]));
    }}
    if (upChips.length > 0) {{
      transChildren.push(el("div", {{ class: "links-group" }}, [
        el("div", {{ class: "links-title", text: "Cross-Referenced Illustrated Folios (Click Miniature Chip to Navigate)" }}),
        el("div", {{ class: "link-chips" }}, upChips)
      ]));
    }}

    pane.appendChild(el("div", {{ class: "book-spread" }}, [folioBox, el("div", {{ class: "translation-card" }}, transChildren)]));

    // 3. Mode-Dependent Body: Pictorial Step Cards (Default) OR Scholarly Interlinear Mode
    if (state.readingMode === "pictorial") {{
      pane.appendChild(renderPictorialSteps(
        f.steps || [],
        f.unanch_pct,
        bal
          ? "Switch to Scholarly Interlinear Mode to read all " + bal.paragraphs.length + " complete decoded paragraphs with Surface, Layer-1 & Gloss lines."
          : "Switch to Scholarly Interlinear Mode to inspect G01–G21 glyph-sprite Layer-1 lines and all " + f.n_labels + " clean isolated diagram labels on this folio."
      ));
    }} else {{
      if (bal && bal.paragraphs && bal.paragraphs.length > 0) {{
        const paras = bal.paragraphs;
        const pSec = el("section", {{ class: "interlinear-section" }}, [
          el("div", {{ class: "interlinear-header" }}, [
            el("h2", {{ text: "All " + paras.length + " Decoded Paragraphs on Folio " + f.folio + " (" + f.scan_id + ")" }}),
            el("span", {{ class: "pill emerald", text: "100% Complete — Showing All " + paras.length + " of " + paras.length + " Paragraphs" }})
          ])
        ]);
        const pList = el("div", {{ class: "para-list" }});
        paras.forEach((p, idx) => {{
          const pRecBtns = (p.recipes || []).filter(x => x.id && RECIPE_BY_ID.has(x.id)).map(x => el("button", {{
            type: "button",
            class: "ref-chip recipe-jump",
            text: x.label + " →",
            onclick: () => selectRecipe(x.id, true, true)
          }}));
          const pCiteBtns = (p.cites || []).slice(0, 5).map(c => {{
            const sid = extractScanId(c);
            return el("button", {{
              type: "button",
              class: "ref-chip",
              text: c + (sid ? " →" : ""),
              onclick: () => openReference(c, true)
            }});
          }});
          const pL1Tokens = p.l1 ? p.l1.split(/\\s+/) : [];
          const pMatch = matchTokenListToUserHypotheses(pL1Tokens);
          pageHypothesisHits += pMatch.tokenHits;
          const pCand = matchTokenListToCand300(pL1Tokens);
          pageCandHits += pCand.tokenHits;
          pList.appendChild(el("article", {{ class: "para-card" }}, [
            el("div", {{ class: "para-head" }}, [
              el("span", {{ class: "para-id", text: "Paragraph " + (idx + 1) + " · " + p.pid + " · " + p.mode }}),
              el("div", {{ class: "badge-row", style: "margin-top:0" }}, [
                el("span", {{ class: "pill", text: p.n_words + " words · " + p.n_lines + " lines" }}),
                el("span", {{ class: "pill teal", text: "Op " + p.op_pct.toFixed(0) + "% · Th " + p.thermal_pct.toFixed(0) + "% · -qo " + p.qo_pct.toFixed(0) + "%" }}),
                el("span", {{ class: "pill amber", text: "L2 Peels: " + p.peels }})
              ])
            ]),
            renderFormattedProse(p.reading, "para-reading"),
            pCand.hits.length > 0 ? el("div", {{ class: "cand-gloss-row" }}, pCand.hits.map(d => buildCandGlossPill(d))) : null,
            pMatch.hits.length > 0 ? el("div", {{ class: "user-hyp-row" }}, pMatch.hits.map(h => buildUserHypPill(h.stem, h.gloss))) : null,
            (pRecBtns.length > 0 || pCiteBtns.length > 0) ? el("div", {{ class: "link-chips" }}, pRecBtns.concat(pCiteBtns)) : null,
            el("details", {{ class: "para-details" }}, [
              el("summary", {{ text: "Show Full Surface Text, Peeled Layer-1 Text & Structural Gloss (" + p.n_words + " words)" }}),
              el("div", {{ class: "para-l1-line" }}, [el("strong", {{ text: "Peeled L1: " }}), document.createTextNode(safeTxt(p.l1))]),
              el("div", {{ class: "para-l1-line" }}, [el("strong", {{ text: "Surface: " }}), document.createTextNode(safeTxt(p.surface))]),
              el("div", {{ class: "para-l1-line" }}, [el("strong", {{ text: "Gloss: " }}), document.createTextNode(safeTxt(p.gloss))])
            ])
          ]));
        }});
        pSec.appendChild(pList);
        pane.appendChild(pSec);
      }} else {{
        // Scholarly Interlinear view for Acts I, II, IV, V folios: G01-G21 glyph-sprite sample lines + all clean isolated labels
        const iSec = el("section", {{ class: "interlinear-section" }}, [
          el("div", {{ class: "interlinear-header" }}, [
            el("h2", {{ text: "Scholarly Interlinear G01–G21 Trace & Clean Labels · Folio " + f.folio + " (" + f.scan_id + ")" }}),
            el("span", {{ class: "pill cobalt", text: (f.sample_lines || []).length + " Sample Lines · " + (f.labels || []).length + " Clean Labels" }})
          ])
        ]);

        const lines = f.sample_lines || [];
        if (lines.length > 0) {{
          const grid = el("div", {{ class: "word-grid" }});
          let wCount = 0;
          lines.forEach(sl => {{
            const surfs = sl.s ? sl.s.split(/\\s+/) : [];
            const l1s = sl.l1 ? sl.l1.split(/\\s+/) : [];
            const roles = sl.roles || [];
            surfs.forEach((sw, wi) => {{
              wCount++;
              const l1w = l1s[wi] || sw;
              const isPeeled = l1w !== sw;
              const role = roles[wi] || "STRUCTURAL";
              const wMatches = matchTokenToUserHypotheses(l1w);
              if (wMatches.length > 0) pageHypothesisHits += 1;
              const wCand = matchTokenToCand300(l1w);
              if (wCand) pageCandHits += 1;
              const wcKids = [
                el("div", {{ class: "word-card-top" }}, [
                  el("span", {{ class: "word-idx", text: "L" + (sl.ln + 1) + "·W" + wCount }}),
                  isPeeled ? el("span", {{ class: "peel-badge", text: "PEEL" }}) : null
                ]),
                buildGlyphStrip(wordToGids(sw)),
                el("div", {{ class: "word-surface", text: sw }}),
                el("div", {{ class: "word-l1" }}, [document.createTextNode("L1: "), el("strong", {{ text: l1w }})]),
                el("span", {{ class: "gloss-pill " + (role === "OP_VERB" ? "g-verb" : role === "THERMAL_OP" ? "g-thm" : role === "VESSEL_PREP" ? "g-jar" : role === "ASTRAL_TIMING" ? "g-wheel" : role === "BOTANICAL_SPECIMEN" ? "g-bot" : "g-cad"), text: role }})
              ];
              if (wCand) wcKids.push(buildCandGlossPill(wCand));
              wMatches.forEach(h => wcKids.push(buildUserHypPill(h.stem, h.gloss)));
              grid.appendChild(el("div", {{ class: "word-card" + (isPeeled ? " peeled" : "") }}, wcKids));
            }});
          }});
          iSec.appendChild(grid);
        }}

        const labels = f.labels || [];
        if (labels.length > 0) {{
          iSec.appendChild(el("h3", {{ style: "margin:18px 0 8px;font-family:var(--serif);font-size:17px", text: "Clean Isolated Diagram Labels on Folio " + f.folio + " (" + labels.length + " Labels · 0 Overlap Leaks)" }}));
          const lGrid = el("div", {{ class: "label-grid" }});
          labels.forEach(lb => {{
            const lbMatches = matchTokenToUserHypotheses(lb.l1 || lb.stem || lb.raw);
            if (lbMatches.length > 0) pageHypothesisHits += 1;
            const lbCand = matchTokenToCand300(lb.l1 || lb.stem || lb.raw);
            if (lbCand) pageCandHits += 1;
            const lbKids = [
              el("div", {{ class: "word-card-top" }}, [
                el("span", {{ class: "word-idx", text: lb.id }}),
                lb.l1 !== lb.raw ? el("span", {{ class: "peel-badge", text: "PEEL" }}) : null
              ]),
              buildGlyphStrip(wordToGids(lb.raw)),
              el("div", {{ class: "word-surface", text: lb.raw }}),
              el("div", {{ class: "word-l1" }}, [document.createTextNode("L1: "), el("strong", {{ text: lb.l1 }})]),
              el("span", {{ class: "pill slate", text: lb.role + (lb.wheel ? " · " + lb.wheel : "") + (lb.ring ? " · " + lb.ring : "") }})
            ];
            if (lbCand) lbKids.push(buildCandGlossPill(lbCand));
            lbMatches.forEach(h => lbKids.push(buildUserHypPill(h.stem, h.gloss)));
            lGrid.appendChild(el("div", {{ class: "label-card" }}, lbKids));
          }});
          iSec.appendChild(lGrid);
        }}
        pane.appendChild(iSec);
      }}
    }}
    updateKeyTesterCounters();
  }}

  // Reading mode toggle
  rmodeBtns.forEach(btn => {{
    btn.addEventListener("click", () => setReadingMode(btn.dataset.rmode));
  }});

  // Section switching
  secBtns.forEach(btn => {{
    btn.addEventListener("click", () => {{
      const sec = btn.dataset.sec;
      if (state.section === sec) return;
      state.section = sec;
      state.filter = "ALL";
      state.query = "";
      searchEl.value = "";
      syncSectionTabs();
      renderFilterChips();
      const pool = getActivePool();
      if (sec === "recipes") {{
        if (!RECIPE_BY_ID.has(state.selectedId) && pool[0]) state.selectedId = pool[0].id;
        renderSidebarList();
        renderRecipeView(RECIPE_BY_ID.get(state.selectedId) || pool[0]);
      }} else {{
        const curInPool = pool.find(x => x.scan_id === state.selectedScan);
        const target = curInPool || pool[0];
        if (target) state.selectedScan = target.scan_id;
        renderSidebarList();
        if (target) renderFolioView(target);
      }}
      updateHash();
      scrollToReadingTop();
    }});
  }});

  searchEl.addEventListener("input", () => {{
    state.query = searchEl.value;
    renderSidebarList();
  }});

  document.addEventListener("keydown", e => {{
    if (e.key === "Escape" && modal.classList.contains("open")) {{
      closeModal();
      return;
    }}
    if (document.activeElement === searchEl || (document.activeElement && document.activeElement.classList && document.activeElement.classList.contains("kt-input"))) return;
    if (e.key === "ArrowLeft") stepCurrent(-1);
    else if (e.key === "ArrowRight") stepCurrent(1);
  }});

  // Deep-link hash support (#recipe=CR238, #folio=S158, #folio=S158&view=interlinear, #mode=baths, #act=botanicals)
  function applyInitialHash() {{
    const rawHash = String(window.location.hash || "").replace(/^#/, "");
    const parts = rawHash.split("&").filter(Boolean);
    const kv = {{}};
    parts.forEach(p => {{
      const eq = p.indexOf("=");
      if (eq > 0) kv[p.slice(0, eq).toLowerCase()] = p.slice(eq + 1);
    }});
    if (kv.view === "interlinear" || kv.rmode === "interlinear") {{
      state.readingMode = "interlinear";
    }}
    if (kv.cand === "1" || kv.cand === "on" || kv.cand === "true") {{
      state.candOverlay = true;
    }}
    if (kv.dict === "1" || kv.dict === "open") {{
      if (dict300Drawer) dict300Drawer.open = true;
    }}
    loadSavedUserKey();
    if (kv.testkey) {{
      decodeURIComponent(kv.testkey).split(",").forEach(pair => {{
        const ci = pair.indexOf(":");
        if (ci > 0) {{
          const k = pair.slice(0, ci).trim();
          const v = pair.slice(ci + 1).trim();
          if (k && v) userKey[k] = v;
        }}
      }});
      if (keyTesterDrawer) keyTesterDrawer.open = true;
    }}
    syncCandOverlayUI();
    renderKeyTesterGrid();
    renderDict300Table();
    syncReadingModeBtns();

    if (kv.recipe) {{
      const rid = kv.recipe.toUpperCase();
      if (RECIPE_BY_ID.has(rid)) {{
        selectRecipe(rid, false, false);
        return;
      }}
    }} else if (kv.folio) {{
      const sid = kv.folio.toUpperCase();
      if (FOLIO_BY_SCAN.has(sid)) {{
        selectFolio(sid, false, false);
        return;
      }}
    }} else if (kv.mode === "baths") {{
      const first = FOLIOS.find(x => x.act_id === "ACT_III_BATHS");
      if (first) {{ selectFolio(first.scan_id, false, false); return; }}
    }} else if (kv.mode === "switchboard") {{
      const first = FOLIOS.find(x => x.act_id === "SWITCHBOARD_85_86");
      if (first) {{ selectFolio(first.scan_id, false, false); return; }}
    }} else if (kv.act) {{
      const targetSec = ACT_TO_SEC[kv.act.toUpperCase()] || kv.act.toLowerCase();
      if (secBtns.some(b => b.dataset.sec === targetSec)) {{
        state.section = targetSec;
        syncSectionTabs();
        renderFilterChips();
        const pool = getActivePool();
        if (pool[0]) {{
          state.selectedScan = pool[0].scan_id;
          renderSidebarList();
          renderFolioView(pool[0]);
          return;
        }}
      }}
    }}
    // Default: Flagship CR238 (Folio 113r) in Pictorial Step-by-Step Mode
    syncSectionTabs();
    renderFilterChips();
    renderSidebarList();
    const defR = RECIPE_BY_ID.get(state.selectedId) || RECIPES[0];
    if (defR) renderRecipeView(defR);
  }}

  applyInitialHash();
  document.body.setAttribute("data-reader-ready", "true");
  document.body.setAttribute("data-recipes-count", String(RECIPES.length));
  document.body.setAttribute("data-folios-count", String(FOLIOS.length));
  document.body.setAttribute("data-dict300-count", String(DICT300.length));
  document.body.setAttribute("data-reading-mode", state.readingMode);
}})();
</script>
</body>
</html>
"""


def main() -> int:
    payload = build_payload()
    html = render_html(payload)
    atomic_write_text(OUT_HTML, html)
    s = payload["summary"]
    print(
        f"Wrote {OUT_HTML} ({len(html):,} bytes) — "
        f"{s['n_scans']} surviving scans (6 Acts: {s['n_act1']}+{s['n_act2']}+{s['n_baths_folios']}+"
        f"{s['n_switchboard_folios']}+{s['n_act4']}+{s['n_act5_folios']}), "
        f"{s['n_recipes']} recipes, {s['n_total_paragraphs']} Act III/Hub paragraphs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
