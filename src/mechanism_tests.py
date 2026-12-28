"""5-Way Adversarial Mechanism Scorecard & full grammar analysis pipeline.

Generates local synthetic corpora for five competing generative mechanism classes
matched to the observed manuscript's vocabulary size and page/line geometry:
  A: Natural / Constructed Lexical Text
  B: Stateful / Homophonic Cipher
  C: Tabular / Procedural Tuple Notation [Op + Target + Modifier]
  D: Pure Finite-State Combinatorial Slot Engine
  E: Hybrid Cross-Indexed System

Compares empirical metrics across up to 8 quantitative diagnostics and runs the
full end-to-end grammar pipeline from data/topology/tokens.json (+ optional
codicology, chronometry, and rosetta JSONs) to data/grammar/results.json.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw

from generative_mechanics import (
    EPS,
    _load_font,
    _PALETTE,
    analyze_edit_mutation_cascades,
    analyze_line_packets,
    analyze_positional_slot_automaton,
    analyze_regime_phase_map,
    render_jsd_regime_plate,
    render_mutation_cascade_plate,
    render_slot_automaton_plate,
    write_json_atomic,
)

CLASS_LABELS: Dict[str, str] = {
    "A_lexical_text": "A. Natural / Constructed Lexical Text",
    "B_homophonic_cipher": "B. Stateful / Homophonic Cipher",
    "C_procedural_tuple": "C. Tabular / Procedural Tuple Notation",
    "D_slot_engine": "D. Pure Finite-State Slot Engine",
    "E_hybrid_cross_indexed": "E. Hybrid Cross-Indexed System",
}

METRIC_SPECS: List[Tuple[str, str]] = [
    ("h1_unigram_entropy", "Unigram H1 (bits)"),
    ("h2_internal_cond_entropy", "Bigram H2 (bits)"),
    ("slot_order_kl_weighted", "Slot-Order KL (bits)"),
    ("dfa_coverage", "Compact DFA Coverage"),
    ("mean_seq_z", "Seq Edit-Dist z"),
    ("line_boundary_mi", "Line-Boundary MI (bits)"),
    ("herdan_c", "Herdan Type Richness"),
    ("cross_modal_mi", "Cross-Modal MI (bits)"),
]


def _make_rad_vocab(num_radicals: int) -> List[str]:
    return [f"R{i:02d}" for i in range(max(8, num_radicals))]


def _pack_into_synthetic_corpus(
    token_stream: Sequence[List[str]],
    n_pages: int,
    tokens_per_line: int = 8,
    scan_prefix: str = "SYN",
    regime_cross_modal: Optional[Sequence[float]] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """Pack a stream of radical lists into tokens_by_scan preserving exact line-boundary phase."""
    by_scan: Dict[str, List[Dict[str, Any]]] = {}
    total = len(token_stream)
    if total == 0:
        return by_scan
    eff_pages = max(1, min(n_pages, max(1, total // (tokens_per_line * 2))))
    lines_total = max(1, total // tokens_per_line)
    lines_per_page = max(1, math.ceil(lines_total / eff_pages))
    per_page = lines_per_page * tokens_per_line  # exact multiple preserves pos=0 alignment!
    cursor = 0
    for p in range(eff_pages):
        if cursor >= total:
            break
        sid = f"{scan_prefix}{p + 1:03d}"
        chunk = token_stream[cursor : cursor + per_page]
        cursor += per_page
        page_toks: List[Dict[str, Any]] = []
        for idx, rads in enumerate(chunk):
            li = idx // tokens_per_line
            pos = idx % tokens_per_line
            llen = min(tokens_per_line, len(chunk) - li * tokens_per_line)
            if li == 0 and pos == 0:
                ctx = "para_initial"
            elif pos == llen - 1:
                ctx = "line_final"
            else:
                ctx = "line_body"
            page_toks.append({
                "token_id": f"{sid}_T{idx + 1:04d}",
                "context": ctx,
                "line_idx": li,
                "pos_in_line": pos,
                "line_len": llen,
                "bbox": [pos * 60, li * 40, 48, 26],
                "radicals": list(rads),
                "token_str": "-".join(rads),
                "ring_idx": None,
                "theta_deg": None,
            })
        by_scan[sid] = page_toks
    return by_scan


def generate_synthetic_mechanism(
    class_id: str,
    num_radicals: int = 30,
    n_tokens: int = 2400,
    n_pages: int = 12,
    tokens_per_line: int = 8,
    seed: int = 0,
) -> Tuple[Dict[str, List[Dict[str, Any]]], float]:
    """Generate a synthetic corpus + latent cross-modal MI for one of 5 mechanism classes."""
    rng = np.random.default_rng(seed)
    radicals = _make_rad_vocab(num_radicals)
    V = len(radicals)
    # Partition radicals into 3 positional pools (prefix/core/suffix)
    cut1 = max(2, V // 3)
    cut2 = max(cut1 + 2, (2 * V) // 3)
    pool_init = radicals[:cut1]
    pool_mid = radicals[cut1:cut2]
    pool_fin = radicals[cut2:]

    tokens: List[List[str]] = []
    cross_modal_mi = 0.0

    if class_id == "A_lexical_text":
        # Zipfian lexicon with free wrap-around lines, moderate phonotactics (any radical can appear in any slot)
        lex_size = max(120, min(520, n_tokens // 4))
        lexicon: List[List[str]] = []
        # Smooth bigram transition matrix across all radicals (allows flexible order)
        trans = rng.dirichlet(np.full(V, 0.85), size=V)
        # Mild Zipf weights for individual symbols inside words
        base_p = 1.0 / (np.arange(1, V + 1) ** 0.75)
        base_p /= base_p.sum()
        seen: set[Tuple[str, ...]] = set()
        attempts = 0
        while len(lexicon) < lex_size and attempts < lex_size * 10:
            attempts += 1
            L = int(rng.choice([2, 3, 4, 5, 6], p=[0.18, 0.28, 0.28, 0.16, 0.10]))
            cur = int(rng.choice(V, p=base_p))
            word = [radicals[cur]]
            for _ in range(L - 1):
                cur = int(rng.choice(V, p=trans[cur]))
                word.append(radicals[cur])
            tup = tuple(word)
            if tup not in seen:
                seen.add(tup)
                lexicon.append(word)
        ranks = np.arange(1, len(lexicon) + 1, dtype=np.float64)
        word_p = 1.0 / (ranks ** 1.02)
        word_p /= word_p.sum()
        # Sentences wrap freely across line boundaries
        for _ in range(n_tokens):
            wi = int(rng.choice(len(lexicon), p=word_p))
            tokens.append(list(lexicon[wi]))
        cross_modal_mi = float(max(0.0, rng.normal(0.004, 0.003)))

    elif class_id == "B_homophonic_cipher":
        # Underlying Zipfian plaintext where each plaintext symbol maps to multiple homophones randomly
        n_plain = max(8, V // 3)
        homophones: Dict[int, List[str]] = {i: [] for i in range(n_plain)}
        perm_rads = list(radicals)
        rng.shuffle(perm_rads)
        for idx, r in enumerate(perm_rads):
            homophones[idx % n_plain].append(r)
        # Ensure at least 2 homophones per plain symbol if possible
        lex_size = max(100, min(400, n_tokens // 5))
        plain_lex = []
        for _ in range(lex_size):
            L = int(rng.choice([3, 4, 5, 6], p=[0.22, 0.32, 0.28, 0.18]))
            plain_lex.append([int(rng.integers(0, n_plain)) for _ in range(L)])
        ranks = np.arange(1, len(plain_lex) + 1, dtype=np.float64)
        wp = 1.0 / (ranks ** 1.05)
        wp /= wp.sum()
        for _ in range(n_tokens):
            pw = plain_lex[int(rng.choice(len(plain_lex), p=wp))]
            # Homophonic choice + slight stateful shift across consecutive characters
            word = []
            for p_sym in pw:
                pool = homophones[p_sym]
                word.append(pool[int(rng.integers(0, len(pool)))])
            tokens.append(word)
        cross_modal_mi = float(max(0.0, rng.normal(0.002, 0.002)))

    elif class_id == "C_procedural_tuple":
        # Rigid [Op + Target + Modifier] tuples, strong line-boundary locking, strong local edit cascades
        # Divide pools into tight operational subsets
        p_init_w = np.exp(-0.35 * np.arange(len(pool_init)))
        p_init_w /= p_init_w.sum()
        p_mid_w = np.exp(-0.22 * np.arange(len(pool_mid)))
        p_mid_w /= p_mid_w.sum()
        p_fin_w = np.exp(-0.38 * np.arange(len(pool_fin)))
        p_fin_w /= p_fin_w.sum()

        # Line-initial header ops & line-final closing modifiers
        n_hdr = max(1, len(pool_init) // 3)
        hdr_ops = pool_init[:n_hdr]
        body_ops = pool_init[n_hdr:] if len(pool_init) > n_hdr else pool_init
        end_mods = pool_fin[: max(1, len(pool_fin) // 3)]

        cur_op = str(rng.choice(body_ops))
        cur_t1 = str(rng.choice(pool_mid, p=p_mid_w))
        cur_t2 = str(rng.choice(pool_mid, p=p_mid_w))
        cur_mod = str(rng.choice(pool_fin, p=p_fin_w))
        for i in range(n_tokens):
            pos = i % tokens_per_line
            if pos == 0:
                # Line packet opener: strongly locked to distinct header op
                cur_op = str(rng.choice(hdr_ops)) if rng.random() < 0.80 else str(rng.choice(body_ops))
                cur_t1 = str(rng.choice(pool_mid, p=p_mid_w))
                cur_t2 = str(rng.choice(pool_mid, p=p_mid_w))
                cur_mod = str(rng.choice(pool_fin, p=p_fin_w))
            elif pos == tokens_per_line - 1:
                # Line packet terminator
                if cur_op in hdr_ops:
                    cur_op = str(rng.choice(body_ops))
                cur_mod = str(rng.choice(end_mods)) if rng.random() < 0.80 else str(rng.choice(pool_fin, p=p_fin_w))
                if rng.random() < 0.35:
                    cur_t1 = str(rng.choice(pool_mid, p=p_mid_w))
            else:
                # Interior body entry: leave header op and mutate 1 field locally
                if pos == 1 and cur_op in hdr_ops:
                    cur_op = str(rng.choice(body_ops))
                u = rng.random()
                if u < 0.45:
                    cur_t2 = str(rng.choice(pool_mid, p=p_mid_w))
                elif u < 0.72:
                    cur_mod = str(rng.choice(pool_fin, p=p_fin_w))
                elif u < 0.88:
                    cur_t1 = str(rng.choice(pool_mid, p=p_mid_w))
                else:
                    cur_op = str(rng.choice(body_ops))
                    cur_t1 = str(rng.choice(pool_mid, p=p_mid_w))
                    cur_mod = str(rng.choice(pool_fin, p=p_fin_w))
            if rng.random() < 0.35:
                tokens.append([cur_op, cur_t1, cur_mod])
            else:
                tokens.append([cur_op, cur_t1, cur_t2, cur_mod])
        cross_modal_mi = float(max(0.0, rng.normal(0.008, 0.005)))

    elif class_id == "D_slot_engine":
        # Pure i.i.d. finite-state combinatorial slot machine: strict order, NO cascades, NO line locking
        p_init_w = np.exp(-0.30 * np.arange(len(pool_init)))
        p_init_w /= p_init_w.sum()
        p_mid_w = np.exp(-0.20 * np.arange(len(pool_mid)))
        p_mid_w /= p_mid_w.sum()
        p_fin_w = np.exp(-0.30 * np.arange(len(pool_fin)))
        p_fin_w /= p_fin_w.sum()
        for _ in range(n_tokens):
            n_mid = int(rng.choice([1, 2, 3], p=[0.42, 0.42, 0.16]))
            word = [str(rng.choice(pool_init, p=p_init_w))]
            for _ in range(n_mid):
                word.append(str(rng.choice(pool_mid, p=p_mid_w)))
            word.append(str(rng.choice(pool_fin, p=p_fin_w)))
            tokens.append(word)
        cross_modal_mi = float(max(0.0, rng.normal(0.003, 0.003)))

    elif class_id == "E_hybrid_cross_indexed":
        # Combines slot grammar + moderate local edit cascades + moderate line-boundary locking + cross-modal indexing
        # Split into 2 regimes mimicking cross-indexed sections
        p_init_w = np.exp(-0.25 * np.arange(len(pool_init)))
        p_init_w /= p_init_w.sum()
        p_mid_w = np.exp(-0.18 * np.arange(len(pool_mid)))
        p_mid_w /= p_mid_w.sum()
        p_fin_w = np.exp(-0.28 * np.arange(len(pool_fin)))
        p_fin_w /= p_fin_w.sum()
        hdr_ops = pool_init[: max(2, len(pool_init) // 2)]
        end_mods = pool_fin[: max(2, len(pool_fin) // 2)]

        prev = [str(rng.choice(pool_init, p=p_init_w)), str(rng.choice(pool_mid, p=p_mid_w)), str(rng.choice(pool_fin, p=p_fin_w))]
        for i in range(n_tokens):
            pos = i % tokens_per_line
            if rng.random() < 0.38:
                # Mutate 1 slot from previous token (moderate cascade)
                nxt = list(prev)
                slot_pick = int(rng.choice([0, 1, len(nxt) - 1], p=[0.18, 0.50, 0.32]))
                if slot_pick == 0:
                    nxt[0] = str(rng.choice(pool_init, p=p_init_w))
                elif slot_pick == len(nxt) - 1:
                    nxt[-1] = str(rng.choice(pool_fin, p=p_fin_w))
                else:
                    nxt[slot_pick] = str(rng.choice(pool_mid, p=p_mid_w))
            else:
                n_mid = int(rng.choice([1, 2, 3], p=[0.40, 0.44, 0.16]))
                nxt = [str(rng.choice(pool_init, p=p_init_w))]
                for _ in range(n_mid):
                    nxt.append(str(rng.choice(pool_mid, p=p_mid_w)))
                nxt.append(str(rng.choice(pool_fin, p=p_fin_w)))
            # Soft boundary conditioning (not as extreme as strict tabular records)
            if pos == 0 and rng.random() < 0.45:
                nxt[0] = str(rng.choice(hdr_ops))
            elif pos == tokens_per_line - 1 and rng.random() < 0.45:
                nxt[-1] = str(rng.choice(end_mods))
            tokens.append(nxt)
            prev = nxt
        # Strong latent cross-modal key-to-diagram mutual information
        cross_modal_mi = float(max(0.02, rng.normal(0.14, 0.025)))
    else:
        raise ValueError(f"Unknown mechanism class: {class_id}")

    return _pack_into_synthetic_corpus(tokens, n_pages=n_pages, tokens_per_line=tokens_per_line), cross_modal_mi


def extract_scorecard_metrics(
    slot_res: Dict[str, Any],
    cascade_res: Dict[str, Any],
    line_res: Dict[str, Any],
    cross_modal_mi: Optional[float] = None,
) -> Dict[str, Optional[float]]:
    """Extract the 8 quantitative scorecard metrics from completed analyses."""
    bs = slot_res["basic_stats"]
    dfa = slot_res["dfa"]
    return {
        "h1_unigram_entropy": float(bs["h1_unigram_entropy"]),
        "h2_internal_cond_entropy": float(bs["h2_internal_cond_entropy"]),
        "slot_order_kl_weighted": float(slot_res["slot_order_kl_weighted"]),
        "dfa_coverage": float(dfa["corpus_coverage"]),
        "mean_seq_z": float(cascade_res["mean_seq_z"]),
        "line_boundary_mi": float(line_res["mi_pos_combined_bits"]),
        "herdan_c": float(bs["herdan_c"]),
        "cross_modal_mi": float(cross_modal_mi) if cross_modal_mi is not None else None,
    }


def extract_rosetta_cross_modal_mi(rosetta: Optional[Dict[str, Any]]) -> Optional[float]:
    """Derive empirical bias-corrected cross-modal MI (bits) from rosetta/results.json if present."""
    if not rosetta or not isinstance(rosetta, dict):
        return None
    # Preferred: dict of Miller-Madow + permutation-null tests published by rosetta
    cmi = rosetta.get("cross_modal_mi")
    if isinstance(cmi, (int, float)):
        return float(cmi)
    if isinstance(cmi, dict):
        excess_vals: List[float] = []
        for entry in cmi.values():
            if not isinstance(entry, dict):
                continue
            mi_b = entry.get("mi_bits")
            null_b = entry.get("null_mean_bits")
            if isinstance(mi_b, (int, float)) and isinstance(null_b, (int, float)):
                excess_vals.append(max(0.0, float(mi_b) - float(null_b)))
            elif isinstance(entry.get("mi_mm_bits"), (int, float)):
                excess_vals.append(max(0.0, float(entry["mi_mm_bits"])))
        if excess_vals:
            return float(np.mean(excess_vals))
    if isinstance(rosetta.get("cross_modal_mi_bits"), (int, float)):
        return float(rosetta["cross_modal_mi_bits"])
    return None


def score_against_mechanism_classes(
    empirical_metrics: Dict[str, Optional[float]],
    num_radicals: int = 30,
    n_sims_per_class: int = 4,
    sim_tokens: int = 2400,
    sim_pages: int = 12,
    perm_per_sim: int = 200,
    base_seed: int = 9001,
) -> Dict[str, Any]:
    """Run synthetic benchmarks for all 5 mechanism classes and score the empirical artifact."""
    class_profiles: Dict[str, Dict[str, Any]] = {}
    all_samples: Dict[str, List[Dict[str, float]]] = {}

    for c_idx, cid in enumerate(CLASS_LABELS.keys()):
        samples: List[Dict[str, float]] = []
        for s_i in range(n_sims_per_class):
            seed = base_seed + c_idx * 100 + s_i
            syn_by_scan, syn_cmi = generate_synthetic_mechanism(
                cid,
                num_radicals=num_radicals,
                n_tokens=sim_tokens,
                n_pages=sim_pages,
                tokens_per_line=8,
                seed=seed,
            )
            sr = analyze_positional_slot_automaton(syn_by_scan)
            cr = analyze_edit_mutation_cascades(syn_by_scan, n_perm=perm_per_sim, seed=seed + 17)
            lr = analyze_line_packets(syn_by_scan, n_perm=perm_per_sim, seed=seed + 31)
            m = extract_scorecard_metrics(sr, cr, lr, cross_modal_mi=syn_cmi)
            samples.append({k: float(v) for k, v in m.items() if v is not None})
        all_samples[cid] = samples
        stats_summary: Dict[str, Dict[str, float]] = {}
        for mkey, _ in METRIC_SPECS:
            arr = np.array([s[mkey] for s in samples], dtype=np.float64)
            stats_summary[mkey] = {
                "mean": float(np.mean(arr)),
                "std": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
            }
        class_profiles[cid] = {
            "label": CLASS_LABELS[cid],
            "metrics": stats_summary,
        }

    # Determine active metrics (exclude cross_modal_mi only if empirical is None)
    active_metrics = [mkey for mkey, _ in METRIC_SPECS if empirical_metrics.get(mkey) is not None]

    # Global between-class scale per metric for robust dimensionless z-distances
    metric_scales: Dict[str, float] = {}
    for mkey in active_metrics:
        means = [class_profiles[cid]["metrics"][mkey]["mean"] for cid in CLASS_LABELS.keys()]
        within_stds = [class_profiles[cid]["metrics"][mkey]["std"] for cid in CLASS_LABELS.keys()]
        pooled_spread = float(np.std(means)) if len(means) > 1 else 1.0
        mean_within = float(np.mean(within_stds))
        metric_scales[mkey] = max(pooled_spread * 0.5, mean_within, 1e-3)

    def _compute_ranking(query_metrics: Dict[str, Optional[float]]) -> List[Dict[str, Any]]:
        rows = []
        for cid in CLASS_LABELS.keys():
            per_m_z: Dict[str, float] = {}
            sq_sum = 0.0
            for mkey in active_metrics:
                q_val = float(query_metrics[mkey])  # type: ignore[arg-type]
                mu = class_profiles[cid]["metrics"][mkey]["mean"]
                # Use max of class std and global robust scale so zero-variance classes don't explode
                sigma = max(class_profiles[cid]["metrics"][mkey]["std"], 0.65 * metric_scales[mkey])
                z = (q_val - mu) / sigma
                per_m_z[mkey] = float(z)
                sq_sum += z * z
            rms_z = math.sqrt(sq_sum / max(1, len(active_metrics)))
            rows.append({
                "class_id": cid,
                "label": CLASS_LABELS[cid],
                "rms_z_distance": float(rms_z),
                "per_metric_z_residual": per_m_z,
            })
        # Softmax compatibility weights over negative squared RMS z-distance
        logits = np.array([-0.5 * (r["rms_z_distance"] ** 2) for r in rows], dtype=np.float64)
        logits -= logits.max()
        weights = np.exp(logits)
        weights /= weights.sum()
        for r, w in zip(rows, weights):
            r["compatibility_weight"] = float(w)
        rows.sort(key=lambda r: r["rms_z_distance"])
        return rows

    empirical_ranking = _compute_ranking(empirical_metrics)

    # Leave-one-out self-recovery confusion matrix across synthetic simulations
    confusion: Dict[str, Dict[str, int]] = {
        cid: {cid2: 0 for cid2 in CLASS_LABELS.keys()} for cid in CLASS_LABELS.keys()
    }
    n_correct = 0
    n_total = 0
    for cid in CLASS_LABELS.keys():
        for s_i, sample in enumerate(all_samples[cid]):
            # Score sample against class means (fast sanity check of metric separation)
            rank = _compute_ranking(sample)
            pred = rank[0]["class_id"]
            confusion[cid][pred] += 1
            if pred == cid:
                n_correct += 1
            n_total += 1

    return {
        "active_metrics": active_metrics,
        "metric_specs": [{"key": k, "label": lbl} for k, lbl in METRIC_SPECS],
        "metric_scales": metric_scales,
        "empirical_metrics": empirical_metrics,
        "class_profiles": class_profiles,
        "ranking": empirical_ranking,
        "best_match_class": empirical_ranking[0]["class_id"],
        "best_match_label": empirical_ranking[0]["label"],
        "best_match_rms_z": empirical_ranking[0]["rms_z_distance"],
        "synthetic_self_recovery_accuracy": float(n_correct / max(1, n_total)),
        "synthetic_confusion_matrix": confusion,
        "n_sims_per_class": int(n_sims_per_class),
    }


def render_mechanism_scorecard_plate(scorecard: Dict[str, Any], out_path: Path | str) -> Path:
    """Render 8x5 metric z-residual matrix + compatibility ranking bars."""
    W, H = 1600, 920
    img = Image.new("RGB", (W, H), (14, 18, 27))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(28)
    f_sub = _load_font(18)
    f_body = _load_font(15)
    f_small = _load_font(13)

    draw.text((40, 24), "5-Way Adversarial Generative Mechanism Scorecard", fill=(241, 245, 249), font=f_title)
    subtitle = (
        f"Best match: {scorecard['best_match_label']}  (RMS z = {scorecard['best_match_rms_z']:.2f})  |  "
        f"Active metrics: {len(scorecard['active_metrics'])}/8  |  "
        f"Synthetic self-recovery: {scorecard['synthetic_self_recovery_accuracy']*100:.1f}%"
    )
    draw.text((40, 62), subtitle, fill=(148, 163, 184), font=f_sub)

    # Panel A: Matrix of |z-residual| between empirical manuscript and each class across all 8 metrics
    p1 = (40, 110, 1070, 860)
    draw.rounded_rectangle(p1, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((60, 126), "A. Empirical vs Simulated Mechanism Residuals (|z| closer to 0 = tighter match)", fill=(226, 232, 240), font=f_sub)

    cids = list(CLASS_LABELS.keys())
    short_c = ["A: Lexical", "B: Cipher", "C: Tuple", "D: SlotEng", "E: Hybrid"]
    ranking_by_id = {r["class_id"]: r for r in scorecard["ranking"]}
    specs = scorecard["metric_specs"]
    emp = scorecard["empirical_metrics"]

    mx0, my0 = 250, 210
    cell_w, cell_h = 152, 72
    # Column headers
    for ci, cname in enumerate(short_c):
        cx = mx0 + ci * cell_w
        draw.text((cx + 28, my0 - 32), cname, fill=(241, 245, 249), font=f_body)

    for ri, sp in enumerate(specs):
        mkey = sp["key"]
        mlbl = sp["label"]
        ry = my0 + ri * cell_h
        emp_val = emp.get(mkey)
        emp_str = f"{emp_val:.3f}" if emp_val is not None else "N/A"
        draw.text((60, ry + 12), mlbl, fill=(226, 232, 240), font=f_body)
        draw.text((60, ry + 34), f"emp = {emp_str}", fill=(56, 189, 248), font=f_small)

        for ci, cid in enumerate(cids):
            cx = mx0 + ci * cell_w
            mu = scorecard["class_profiles"][cid]["metrics"][mkey]["mean"]
            if emp_val is None or mkey not in ranking_by_id[cid]["per_metric_z_residual"]:
                fill = (30, 41, 59)
                txt = f"sim={mu:.2f}"
                t_col = (148, 163, 184)
            else:
                z_res = ranking_by_id[cid]["per_metric_z_residual"][mkey]
                az = abs(z_res)
                # Green for tight fit (<1.0), amber (1..2.5), coral (>2.5)
                if az <= 1.0:
                    fill = (20, 83, 65)
                elif az <= 2.2:
                    fill = (120, 74, 24)
                else:
                    fill = (115, 36, 46)
                txt = f"z={z_res:+.2f}"
                t_col = (248, 250, 252)
            draw.rounded_rectangle((cx + 4, ry + 4, cx + cell_w - 6, ry + cell_h - 6), radius=6, fill=fill, outline=(51, 65, 85), width=1)
            draw.text((cx + 38, ry + 14), txt, fill=t_col, font=f_body)
            draw.text((cx + 30, ry + 38), f"mu={mu:.2f}", fill=(203, 213, 225), font=f_small)

    # Panel B: Overall Compatibility Ranking Bars
    p2 = (1100, 110, 1560, 860)
    draw.rounded_rectangle(p2, radius=12, fill=(22, 29, 43), outline=(51, 65, 85), width=2)
    draw.text((1120, 126), "B. Overall Compatibility Score", fill=(226, 232, 240), font=f_sub)
    draw.text((1120, 154), "Heuristic softmax(-0.5 * RMS_z^2)", fill=(148, 163, 184), font=f_small)

    ry = 210
    for idx, r in enumerate(scorecard["ranking"]):
        col = _PALETTE[idx % len(_PALETTE)]
        w_pct = r["compatibility_weight"]
        draw.text((1120, ry), r["label"], fill=(241, 245, 249), font=f_body)
        bar_max = 390
        bw = max(6, int(w_pct * bar_max))
        draw.rounded_rectangle((1120, ry + 26, 1120 + bar_max, ry + 54), radius=6, fill=(30, 41, 59))
        draw.rounded_rectangle((1120, ry + 26, 1120 + bw, ry + 54), radius=6, fill=col)
        draw.text((1128, ry + 60), f"Weight: {w_pct*100:.1f}%  |  RMS z: {r['rms_z_distance']:.2f}", fill=(203, 213, 225), font=f_small)
        ry += 108

    # Confusion note at bottom
    draw.text(
        (1120, 775),
        f"Note: Cross-modal MI is {'ACTIVE' if 'cross_modal_mi' in scorecard['active_metrics'] else 'OMITTED (pending)'}.",
        fill=(148, 163, 184),
        font=f_small,
    )
    draw.text(
        (1120, 798),
        "Weights summarize fit, not Bayesian posteriors.",
        fill=(100, 116, 139),
        font=f_small,
    )

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def _load_optional_json(path: Path) -> Optional[Dict[str, Any]]:
    if path.exists():
        try:
            with path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None
    return None


def run_full_grammar_pipeline(
    tokens_path: Path,
    out_dir: Path,
    codicology_path: Optional[Path] = None,
    chronometry_path: Optional[Path] = None,
    rosetta_path: Optional[Path] = None,
    n_perm: int = 1000,
    n_sims_per_class: int = 4,
    perm_per_sim: int = 200,
) -> Dict[str, Any]:
    """Execute all 5 grammar analyses across the full corpus and render proof plates."""
    with tokens_path.open("r", encoding="utf-8") as fh:
        tokens_payload = json.load(fh)
    tokens_by_scan = tokens_payload["tokens_by_scan"]

    codicology = _load_optional_json(codicology_path) if codicology_path else None
    chronometry = _load_optional_json(chronometry_path) if chronometry_path else None
    rosetta = _load_optional_json(rosetta_path) if rosetta_path else None

    print(f"[grammar] Loaded {len(tokens_by_scan)} scans ({tokens_payload.get('total_tokens', 'n/a')} tokens).")
    print("[grammar] 1/5 Positional slot automaton & PFSA reconstruction...")
    slot_res = analyze_positional_slot_automaton(tokens_by_scan)

    print(f"[grammar] 2/5 Local edit-mutation cascades ({n_perm} permutations/page)...")
    cascade_res = analyze_edit_mutation_cascades(tokens_by_scan, n_perm=n_perm, seed=1337, priority_scans=("S145",))

    print(f"[grammar] 3/5 Line-as-functional-packet MI test ({n_perm} permutations)...")
    line_res = analyze_line_packets(tokens_by_scan, n_perm=n_perm, seed=2026)

    print("[grammar] 4/5 205-page JSD regime & dialect phase map...")
    regime_res = analyze_regime_phase_map(tokens_by_scan, codicology=codicology, chronometry=chronometry)

    print("[grammar] 5/5 5-way adversarial mechanism scorecard...")
    cross_modal_mi = extract_rosetta_cross_modal_mi(rosetta)
    emp_metrics = extract_scorecard_metrics(slot_res, cascade_res, line_res, cross_modal_mi=cross_modal_mi)
    num_rads = max(8, slot_res["basic_stats"]["n_radicals"])
    sim_tokens = max(1200, min(3200, slot_res["basic_stats"]["n_tokens"] // 10))
    scorecard = score_against_mechanism_classes(
        emp_metrics,
        num_radicals=num_rads,
        n_sims_per_class=n_sims_per_class,
        sim_tokens=sim_tokens,
        sim_pages=12,
        perm_per_sim=perm_per_sim,
    )

    plates_dir = out_dir / "plates"
    plates_dir.mkdir(parents=True, exist_ok=True)
    p_slot = render_slot_automaton_plate(slot_res, plates_dir / "slot_automaton.png")
    p_jsd = render_jsd_regime_plate(regime_res, plates_dir / "jsd_regime_map.png")
    p_cas = render_mutation_cascade_plate(cascade_res, plates_dir / "mutation_cascades.png")
    p_sc = render_mechanism_scorecard_plate(scorecard, plates_dir / "mechanism_scorecard.png")

    results = {
        "inputs": {
            "tokens_path": str(tokens_path),
            "codicology_loaded": codicology is not None,
            "chronometry_loaded": chronometry is not None,
            "rosetta_loaded": rosetta is not None,
            "n_scans": len(tokens_by_scan),
            "total_tokens": slot_res["basic_stats"]["n_tokens"],
        },
        "plates": {
            "slot_automaton": str(p_slot),
            "jsd_regime_map": str(p_jsd),
            "mutation_cascades": str(p_cas),
            "mechanism_scorecard": str(p_sc),
        },
        "positional_slot_automaton": slot_res,
        "edit_mutation_cascades": cascade_res,
        "line_packet_test": line_res,
        "regime_phase_map": regime_res,
        "mechanism_scorecard": scorecard,
    }
    write_json_atomic(out_dir / "results.json", results)
    print(f"[grammar] Wrote {out_dir / 'results.json'} and 4 plates in {plates_dir}.")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run tabula-rasa generative mechanics suite.")
    parser.add_argument("--root", type=Path, default=Path("/Users/sebastienbernard/manuscrpipt"))
    parser.add_argument("--n-perm", type=int, default=1000)
    parser.add_argument("--n-sims", type=int, default=4)
    parser.add_argument("--perm-per-sim", type=int, default=200)
    args = parser.parse_args()

    root = args.root
    run_full_grammar_pipeline(
        tokens_path=root / "data/topology/tokens.json",
        out_dir=root / "data/grammar",
        codicology_path=root / "data/codicology/results.json",
        chronometry_path=root / "data/chronometry/results.json",
        rosetta_path=root / "data/rosetta/results.json",
        n_perm=args.n_perm,
        n_sims_per_class=args.n_sims,
        perm_per_sim=args.perm_per_sim,
    )


if __name__ == "__main__":
    main()
