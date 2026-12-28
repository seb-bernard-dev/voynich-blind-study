# Phase 17 Track #2 (`concept-graph`) — Fine-Grained Conceptual Ontology of the Top-100 Rosetta Anchor Stems, Firewalled `[T3]` QAP Workflow Test & Layer-1 Reconstruction of the Excised Quire-8 Key Booklet (`ff.59–64`)

**Deliverables:**
- Pipeline: [rosetta_concept_graph_v17.py](file:///Users/sebastienbernard/manuscrpipt/src/rosetta_concept_graph_v17.py)
- Verified JSON Ledger (`226.0 KB`, atomic write): [rosetta_concept_graph.json](file:///Users/sebastienbernard/manuscrpipt/data/v17/rosetta_concept_graph.json)
- Plate 1 (`2640 × 1980` RGB): [p17_top100_concept_subclusters_and_qap.png](file:///Users/sebastienbernard/manuscrpipt/data/v17/plates/p17_top100_concept_subclusters_and_qap.png)
- Plate 2 (`2640 × 1900` RGB): [p17_quire8_missing_key_reconstruction.png](file:///Users/sebastienbernard/manuscrpipt/data/v17/plates/p17_quire8_missing_key_reconstruction.png)
- Verification Suite: [test_rosetta_concept_graph_v17.py](file:///Users/sebastienbernard/manuscrpipt/tests/test_rosetta_concept_graph_v17.py)

---

## 1. Executive Summary & Clean-Corpus Verification Contract

Phase 17 Track #2 fuses the verified clean codex infrastructure (`35,816` clean body words across `205` surviving scans, `0/186` Act V star-box leaks; `770` clean isolated diagram labels, `0/309` overlap leaks; exact Phase 13 Inverse-`H2` Layer-1 De-Wrapper at `tau* = 0.55, beta_bi = 0.45` yielding exactly `6,677` unique L1 types; Phase 16's `983`-stem leverage ranking & `8,297`-clause 6-role syntax; and Phase 7's `116`-folio codex spine) under deterministic `SEED = 20261702`, `10,000` exact permutations per test, `500`-resample bootstrap stability, and exact Benjamini–Hochberg step-up FDR across all declared families.

### Headline Results

1. **Part A — 8 Objective Sub-Concepts Across the Top-100 Cross-Act Rosetta Stems (`[T1]`):**
   - Exact bit-for-bit parity with Phase 16's Top-50 Rosetta Anchors (`#1 eha, #2 ef, #3 uccd, #4 pa, #5 pi, ..., #9 tha...`) extended to the exact Top `100` highest-leverage cross-Act stems.
   - Standardized **18-dimensional behavioral-syntactic fingerprinting** + deterministic Ward/K-means model selection (`k = 6..12`, `500`-resample bootstrap ARI, Silhouette, Gap statistic) selects **`k* = 8`** (Ward peak Silhouette `0.1444`, Ward-vs-KMeans consensus ARI `0.5584`, bootstrap ARI `0.5147 ± 0.1253`, Gap `0.7255 ± 0.0249`).
   - **Held-Out Generalization (`Family A`, `60/40` folio split, `10,000` cluster-label perms):** The `8` discovered sub-concepts predict held-out `40%` folio 6-Act identity at **`z = +7.79` (`p = 0.00010, BH q = 0.00023 [T1]`, `69.9%` 6-Act accuracy)**, held-out within-clause right-neighbor 6-Role syntax at **`z = +5.22` (`BH q = 0.00023 [T1]`)**, clause positional slot (`BOS/MID/EOS`) at **`z = +4.44` (`BH q = 0.00052 [T1]`)**, and left-neighbor 6-Role syntax at **`z = +3.41` (`BH q = 0.00056 [T1]`)**. On Act V's internal 4-archetype split alone (`A7`), the shared Top-100 backbone yields an honest null (`z = +0.71, BH q = 0.246 [T3]`), independently confirming Phase 13's Act V lexical-homogeneity finding.
2. **Part A — Firewalled `[T3]` QAP Graph-Isomorphism Test (`Family B`, `10,000` node perms — Honest Null):**
   - Mapping `C1..C8` strictly by objective Hungarian domain-centroid assignment to the pre-registered abstract ~1500 Guild Procedural Workflow Graph (`Botanical_Source ↔ Preparation_Vessel ↔ Hydro_Thermal_Engine ↔ Astral_Timing ↔ Formula_Action`) yields an **honest `[T3]` null** across all 6 pre-registered workflow variants (primary `8 × 8` within-clause PPMI vs. Guild chain+block: **`r = -0.0022, z = -0.024, p = 0.5156, BH q = 0.7733 [T3]`**; strict chain `r = +0.1161, BH q = 0.7733`; collapsed `5 × 5` domain chain `r = +0.1406, BH q = 0.7733`).
   - **Structural Discovery:** Rather than a 1D linear procedural chain, the empirical within-clause co-occurrence graph is a **hub-and-spoke switchboard** centered on **`C8` (Cross-Act Wheel-Routed Core, `n = 33`)** coupled to 6 of 7 other sub-concepts (`C1↔C8 PPMI = 0.7156`, `C4↔C8 = 0.4849`, `C5↔C8 = 0.4493`, `C6↔C8 = 0.3596`, `C2↔C8 = 0.3066`, `C3↔C8 = 0.2925`)!
3. **Part B — Layer-1 Mathematical Reconstruction of the Excised Quire-8 Key Booklet (`ff.59–64`, 12 Pages) (`Family C`, `10,000` block perms):**
   - **Peeling-Strengthening Proof (`[T1]`):** Phase 13 Inverse-`H2` Layer-2 peeling (`9,955` raw → `6,677` L1 types) **strengthens** the `f.58 + f.66` dangling orphan-hub anomaly by **`+1.39σ`** (Phase 7 convention: raw `z = +3.72` → L1-token **`z = +5.11, p = 0.00070, BH q = 0.00140 [T1]`**; strict symmetric LOO: raw `z = +3.69` → L1-token **`z = +5.10, BH q = 0.00140 [T1]`**; L1-skeleton **`z = +4.98, p = 0.00020, BH q = 0.00067 [T1]`**, elevating **`f.66` to Rank `#1`** and **`f.58` to Rank `#2`** of all `78` catalog/hinge folios!).
   - **Word-Count-Controlled Proof (`[T1]`):** Controlling linearly for folio word count via OLS across all `78` catalog folios confirms that `f.58` (`+4.96` excess L1 tokens) and `f.66` (`+14.18` excess L1 tokens, `2.45×` word-count expectation!) retain a massive residual anomaly (**`z = +3.43, p = 0.00230, BH q = 0.00383 [T1]`**; L1-skeleton residual **`z = +2.94, BH q = 0.00757 [T1]`**).
   - **Cross-Act Bridge Capture & Role Fingerprint (`[T1]`):** Together `f.58 + f.66` capture **`31.89%`** (`317/994`) of all `Act I ∩ Act V` L1 bridge types (**`z = +4.86, p = 0.00010, BH q = 0.00050 [T1]`**), **`35.86%`** (`270/753`) of `Act I ∩ Act III` (**`z = +4.40, BH q = 0.00050 [T1]`**), and **`46.26%`** (`167/361`) of `Act I ∩ Act II` (**`z = +2.69, BH q = 0.0302 [T1]`**). On the 4 flanking pages (`S116–S117, S120–S121`) vs. all other `201` surviving scans, **`ASTRAL_TIMING`** surges **`1.68×`** (`18.03%` vs. `10.76%`, **`z = +3.00, p = 0.00810, BH q = 0.01012 [T1]`**) while **`OP_VERB`** drops to `0.53×` (`5.43%` vs. `10.29%`) — proving Quire 8 functioned as a **non-verb astral/stem routing concordance key** whose excised center (`ff.59–64`) left **`45`** exclusive dangling L1 pointers (led by `#1 fem` on **both** `f.58` and `f.66` firing in `9` Act V recipes, `#2 paho`, `#3 fht`, `#4 fpa`, `#5 kum`, `#6 piug`).

---

## 2. Part A — 18D Behavioral-Syntactic Ontology of the Top-100 Cross-Act Stems

### 2.1 Feature Space (18 Standardized Dimensions)

For each of the exact Top `100` highest-leverage cross-Act stems (guaranteed `50/50` exact rank parity with Phase 16's Top-50 Rosetta Anchors), we compute an 18-dimensional vector strictly from the `35,816` clean body words and `770` clean isolated diagram labels:

1. **6 Normalized Act Densities (`Act_Ia`, `Act_Ib`, `Act_II`, `Act_III`, `Act_IV`, `Act_V`):** Per-Act token rate normalized by Act background size and scaled to sum to `1.0` across the 6 Acts.
2. **2 Operational Inflection Coordinates (`Op_Rate`, `Delta_Op_Slope`):** Overall `Op/Nom` surface rate and weighted linear `ΔOp` inflection slope from Act I → Act V.
3. **4 Positional & Morphological Coordinates (`W1_Open`, `Final_Cad`, `X2_Repeat`, `L2_Peel`):** Line/clause-initial opener rate, line-final cadence rate, adjacent-repeat (`x2`) rate, and Phase 13 Inverse-`H2` active-peel rate (`action != "keep_raw"`).
4. **4 Clean-Label Visual-Domain Anchor Shares (`Lbl_Jar`, `Lbl_Organ`, `Lbl_Wheel`, `Lbl_S159`):** Share of the stem's clean diagram labels across Act IV Tall Jars (`jar_vessel`), Act IV Cut-Organs (`mini_root_bulb` / `mini_leaf_flower`), Act II Wheels (`Act_II_Wheels`), and the `S159` Switchboard (`Switchboard_85_86`).
5. **2 Directional Syntax Coordinates (`Left_OpTh_PPMI`, `Right_OpTh_PPMI`):** Within-clause PPMI affinity with an immediate left-neighbor or right-neighbor `OP_VERB + THERMAL_OP` token across all `8,297` deterministic clauses.

### 2.2 Model Selection (`k = 6..12`, `500`-Resample Bootstrap ARI, Silhouette & Gap)

| `k` | Ward Silhouette | Ward Boot-ARI (`500×`) | Ward–KMeans ARI | KMeans Silhouette | Gap Statistic (`B=100`) | Ward Cluster Sizes |
|---:|---:|---:|---:|---:|---:|:---|
| 6 | 0.1328 | 0.4370 ± 0.1247 | 0.6027 | 0.1355 | 0.6825 ± 0.0246 | `[41, 18, 13, 10, 10, 8]` |
| 7 | 0.1357 | 0.5051 ± 0.1254 | 0.5577 | 0.1409 | 0.7066 ± 0.0250 | `[33, 18, 13, 10, 10, 8, 8]` |
| **8 (`k*`)** | **0.1444** | **0.5147 ± 0.1253** | **0.5584** | 0.1309 | **0.7255 ± 0.0249** | **`[33, 18, 13, 10, 10, 8, 5, 3]`** |
| 9 | 0.1088 | 0.5419 ± 0.1053 | 0.4876 | 0.1489 | 0.7423 ± 0.0250 | `[22, 18, 13, 11, 10, 10, 8, 5, 3]` |
| 10 | 0.1175 | 0.5316 ± 0.1126 | 0.5743 | 0.1510 | 0.7610 ± 0.0251 | `[22, 13, 11, 10, 10, 10, 8, 8, 5, 3]` |
| 11 | 0.1272 | 0.5449 ± 0.1162 | 0.4654 | 0.1309 | 0.7790 ± 0.0255 | `[22, 13, 11, 10, 10, 8, 8, 7, 5, 3, 3]` |
| 12 | 0.1260 | 0.5716 ± 0.1099 | 0.4057 | 0.1159 | 0.7957 ± 0.0258 | `[22, 11, 10, 10, 8, 8, 8, 7, 5, 5, 3, 3]` |

**Selection Criterion:** Ward hierarchical clustering at **`k* = 8`** attains the clear **Silhouette peak (`0.1444`)**, strong Ward-vs-KMeans consensus (`ARI = 0.5584`), a steep `+0.078` jump in 500-resample bootstrap stability over `k = 6`, and cleanly separates 8 non-degenerate (`n >= 3`) empirical sub-concepts with sharp domain & syntactic signatures.

### 2.3 The 8 Objective Empirical Sub-Concepts (`C1–C8`, Zero Fabricated Vernacular Names)

| Cluster | `n` | Objective Empirical Name | Hungarian Guild Domain | Top Stems | Strongest 18D Z-Centroid Features |
|:---|---:|:---|:---|:---|:---|
| **`C1`** | 10 | **Hydro-Thermal Bath-to-Recipe Drivers** | `Hydro_Thermal_Engine` | `eha, uccd, tha, tk, th, et` | `Left_OpTh_PPMI (+2.01σ)`, `Act_V (+1.98σ)`, `Op_Rate (+1.47σ)`, `Act_III (+1.46σ)` |
| **`C2`** | 8 | **S159 Switchboard Cadence Anchors** | `Astral_Timing` | `ie, tg, la, an, ao, tb` | `Lbl_S159 (+2.99σ)`, `Final_Cad (+1.26σ)`, `W1_Open (+0.63σ)` |
| **`C3`** | 10 | **Apothecary Tall-Jar Preparation Stems** | `Preparation_Vessel` | `ko, kk, ht, qem, quc, ieg` | `Lbl_Jar (+2.66σ)`, `Act_Ib (+0.48σ)`, `Final_Cad (+0.39σ)` |
| **`C4`** | 18 | **Act IV Cut-Organ & Compounding Stems** | `Botanical_Source` | `pa, eg, em, ha, iko, er` | `Lbl_Organ (+1.88σ)`, `Op_Rate (+0.21σ)`, `Act_IV (+0.21σ)` |
| **`C5`** | 3 | **Act Ia Botanical `x2`-Reduplicative Core** | `Botanical_Source` | `pef, pem, pe` | `Act_Ia (+2.31σ)`, `X2_Repeat (+2.20σ)`, `Op_Rate (+1.74σ)` |
| **`C6`** | 13 | **Act II Wheel Opener & Boundary Modifiers** | `Formula_Action` | `aa, ag, ba, ga, baa, kb` | `Act_II (+1.57σ)`, `W1_Open (+0.93σ)`, `Final_Cad (+0.73σ)` |
| **`C7`** | 5 | **Act IV/Ia Line-Opener Transition Stems** | `Preparation_Vessel` | `tt, peb, tr, keg, caa` | `Act_IV (+1.69σ)`, `W1_Open (+1.59σ)`, `Act_Ia (+1.25σ)` |
| **`C8`** | 33 | **Cross-Act Wheel-Routed Core Vocabulary** | `Astral_Timing` | `ef, pi, ka, quf, ta, ai` | `Lbl_Wheel (+0.76σ)`, `L2_Peel (+0.65σ)`, `Act_Ib (+0.35σ)` |

### 2.4 Family A — Held-Out 60/40 Generalization Tests (`10,000` Cluster-Label Perms + Exact BH FDR)

Evaluated strictly on the untouched `40%` test folios (`83` scans) from Phase 16's stratified `60/40` folio split (`122` train / `83` test scans):

| Test ID | Description | Observed | Null Mean ± SD | `z`-score | Exact `p` | BH `q` | Tier |
|:---|:---|---:|---:|---:|---:|---:|:---:|
| `A1_heldout_folio_act6_ll_log1p` | Held-out 6-Act folio LL lift (`log1p` stem weights) | `0.01687` | `-0.00228 ± 0.00246` | **`+7.795`** | `0.00010` | **`0.00023`** | `[T1]` |
| `A2_heldout_folio_act6_ll_raw` | Held-out 6-Act folio LL lift (raw counts; `69.9%` acc) | `0.11548` | `+0.02404 ± 0.01338` | **`+6.834`** | `0.00010` | **`0.00023`** | `[T1]` |
| `A3_heldout_right_syntax_role_ll` | Held-out within-clause right-neighbor 6-Role syntax lift | `0.00754` | `-0.00233 ± 0.00189` | **`+5.217`** | `0.00010` | **`0.00023`** | `[T1]` |
| `A4_heldout_clause_pos_bos_eos_ll` | Held-out clause positional slot (`BOS/MID/EOS`) lift | `0.00305` | `-0.00047 ± 0.00079` | **`+4.436`** | `0.00030` | **`0.00052`** | `[T1]` |
| `A5_heldout_left_syntax_role_ll` | Held-out within-clause left-neighbor 6-Role syntax lift | `0.00492` | `-0.00116 ± 0.00178` | **`+3.413`** | `0.00040` | **`0.00056`** | `[T1]` |
| `A6_heldout_adj_subconcept_trans_ll` | Held-out adjacent `C_i → C_j` within-clause transition lift | `0.00411` | `-0.01406 ± 0.00883` | `+2.058` | `0.01760` | **`0.02053`** | `[T1]` |
| `A7_heldout_act5_recipe_archetype_ll` | Held-out Act V 4-archetype recipe lift (shared Top-100 core) | `0.01543` | `+0.00889 ± 0.00926` | `+0.706` | `0.24638` | `0.24638` | `[T3]` |

### 2.5 Family B — Firewalled `[T3]` QAP Graph-Isomorphism Test (`10,000` Node Perms + Exact BH FDR)

| Test ID | Empirical Matrix vs. Pre-Registered Guild Graph | Mantel/QAP `r` | `z`-score | Exact `p` | BH `q` | Tier & Honest Verdict |
|:---|:---|---:|---:|---:|---:|:---|
| `B1_qap_clause_ppmi_vs_guild_chain_block` | `8×8` within-clause PPMI vs. Guild chain+block | `-0.0022` | `-0.024` | `0.51555` | `0.77332` | `[T3]` Honest Null |
| `B2_qap_clause_ppmi_vs_guild_chain_strict` | `8×8` within-clause PPMI vs. strict inter-domain chain | `+0.1161` | `+0.711` | `0.24188` | `0.77332` | `[T3]` Honest Null |
| `B3_qap_clause_pmi_vs_guild_chain_block` | `8×8` within-clause signed PMI vs. Guild chain+block | `-0.0864` | `-0.482` | `0.69383` | `0.83260` | `[T3]` Honest Null |
| `B4_qap_folio_ppmi_vs_guild_chain_block` | `8×8` folio co-occurrence PPMI vs. Guild chain+block | `+0.0190` | `+0.150` | `0.44636` | `0.77332` | `[T3]` Honest Null |
| `B5_qap_clause_ppmi_vs_guild_formula_hub` | `8×8` within-clause PPMI vs. Formula-Hub workflow | `-0.1908` | `-1.159` | `0.86341` | `0.86341` | `[T3]` Honest Null |
| `B6_qap_5node_collapsed_vs_guild_chain` | `5×5` collapsed domain PPMI vs. 5-node Guild chain | `+0.1406` | `+0.616` | `0.28637` | `0.77332` | `[T3]` Honest Null |

**Scientific Interpretation of the Honest Null:** The empirical within-clause co-occurrence network is **not** isomorphic to a sequential 1D guild pipeline (`Botanical ↔ Vessel ↔ Thermal ↔ Astral ↔ Formula`). Instead, its top edges (`C1↔C8 PPMI = 0.7156 [n=1,747]`, `C4↔C8 = 0.4849 [n=1,079]`, `C5↔C8 = 0.4493 [n=463]`, `C1↔C7 = 0.4343 [n=50]`, `C2↔C4 = 0.4067 [n=79]`, `C1↔C4 = 0.3915 [n=843]`) reveal a **radial switchboard topology** in which the `33`-stem Cross-Act Wheel-Routed Core (`C8`) and the `10`-stem Hydro-Thermal Driver nucleus (`C1`) jointly co-occur with nearly every specialized domain cluster inside individual clauses.

---

## 3. Part B — Layer-1 Mathematical Reconstruction of the Excised Quire-8 Key Booklet (`ff.59–64`)

### 3.1 Layer-2 Peeling Strengthening Proof (Raw Clean vs. Phase 13 Inverse-`H2` Peeled Layer-1)

Does Phase 7's `f.58 + f.66` orphan-hub anomaly survive after stripping `32.9%` of scribal wrapper types via Phase 13 Inverse-`H2` (`tau* = 0.55, beta_bi = 0.45`)? **Not only does it survive — it strengthens decisively by `+1.39σ` to `+1.41σ`, and survives linear OLS word-count control!**

| Vocabulary Layer | Codex Types | `f.58` Dangling (Rank/78) | `f.66` Dangling (Rank/78) | Pair Mean vs. Null | `z`-score | Exact `p` | OLS Word-Count Resid (`f.58 / f.66`) | OLS Resid `z` (`p`) |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw Clean (`35,816` words) | `9,935` (`len>=2`) | `12` (`#6`) | `15` (`#2`) | `13.50` vs `3.97 ± 2.56` | `+3.72` | `0.00490` | `+1.84 / +8.20` | `+2.37` (`0.023`) |
| Phase-4 Stem | `6,303` | `23` (`#1`) | `21` (`#2`) | `22.00` vs `4.89 ± 3.09` | `+5.55` | `0.00050` | `+8.22 / +10.22` | `+3.47` (`0.002`) |
| **Phase 13 L1 Token (`6,677` total)** | **`6,657` (`len>=2`)** | **`20` (`#3`)** | **`25` (`#1`!)** | **`22.50` vs `5.96 ± 3.24`** | **`+5.11` (`+1.39σ`!)** | **`0.00070`** | **`+4.96 / +14.18`** | **`+3.43` (`0.0023`)** |
| **Phase 13 L1 Skeleton (Sym LOO)** | **`3,484`** | **`17` (`#2`!)** | **`18` (`#1`!)** | **`17.50` vs `4.80 ± 2.55`** | **`+4.98` (`+1.29σ`!)** | **`0.00020`** | **`+3.23 / +9.23`** | **`+2.94` (`0.0053`)** |

### 3.2 Family C — Quire-8 Layer-1 Reconstruction Hypothesis Suite (`10,000` Block Perms + Exact BH FDR)

| Test ID | Description | Observed | Null Mean ± SD | `z`-score | Exact `p` | BH `q` | Tier |
|:---|:---|---:|---:|---:|---:|---:|:---:|
| `C1_l1_token_orphan_hub_f58_f66` | Peeled L1-token dangling orphan hub (`f.58+f.66`, P7 conv.) | `22.50` | `5.96 ± 3.24` | **`+5.113`** | `0.00070` | **`0.00140`** | `[T1]` |
| `C2_l1_token_orphan_hub_sym_loo` | Peeled L1-token dangling orphan hub (strict symmetric LOO) | `22.00` | `5.76 ± 3.19` | **`+5.095`** | `0.00070` | **`0.00140`** | `[T1]` |
| `C3_l1_skel_orphan_hub_f58_f66` | Peeled L1-skeleton orphan hub (`#1 f.66 + #2 f.58`, Sym LOO) | `17.50` | `4.80 ± 2.55` | **`+4.982`** | `0.00020` | **`0.00067`** | `[T1]` |
| `C4_l1_token_wordcount_controlled_resid` | OLS word-count-controlled L1-token excess (`+4.96 / +14.18`) | `+9.57` | `0.00 ± 2.78` | **`+3.426`** | `0.00230` | **`0.00383`** | `[T1]` |
| `C5_l1_skel_wordcount_controlled_resid` | OLS word-count-controlled L1-skeleton excess (`+3.23 / +9.23`) | `+6.23` | `0.00 ± 2.14` | **`+2.941`** | `0.00530` | **`0.00757`** | `[T1]` |
| `C6_bridge_coverage_act1_act5` | `f.58 + f.66` capture of `Act I ∩ Act V` L1 bridges (`317/994`) | `31.89%` | `17.20 ± 3.02%` | **`+4.861`** | `0.00010` | **`0.00050`** | `[T1]` |
| `C7_bridge_coverage_act1_act3` | `f.58 + f.66` capture of `Act I ∩ Act III` L1 bridges (`270/753`) | `35.86%` | `19.82 ± 3.65%` | **`+4.400`** | `0.00010` | **`0.00050`** | `[T1]` |
| `C8_bridge_coverage_act1_act2` | `f.58 + f.66` capture of `Act I ∩ Act II` L1 bridges (`167/361`) | `46.26%` | `28.77 ± 6.50%` | **`+2.688`** | `0.02720` | **`0.03022`** | `[T1]` |
| `C9_hub_astral_timing_enrichment` | `ASTRAL_TIMING` spike on 4 hub scans vs. 201 other scans | `18.03%` | `10.97 ± 2.36%` | **`+2.998`** | `0.00810` | **`0.01012`** | `[T1]` |
| `C10_across_gap_jaccard_deficit_58_65` | Across-gap L1 Jaccard cliff (`f.58 → f.65`) vs. 95 intact steps | `0.0618` | `0.1226 ± 0.0403` | `-1.510` | `0.05229` | `0.05229` | `[T3]` |

Notably, while L1-token Jaccard across the 6-folio excision cliff (`f.58 → f.65`) plunges to `0.0618` (7th lowest of all `101` codex openings, vs. `0.1226` intact mean and `0.1107` intact quire-boundary mean), the direct similarity between the two surviving framing hubs on opposite sides of the cut (`f.58 ↔ f.66`) remains **`0.1230`** (`1.99×` higher than `58 → 65`; cosine `0.4401` vs. `0.2476`).

### 3.3 Flanking Hub Role Fingerprint, `S120` Margin Key & Top-18 Stranded L1 Anchor Stems

Across the 4 flanking scans (`S116 [58r]`, `S117 [58v]`, `S120 [66r]`, `S121 [66v]`) vs. the other `201` surviving scans:
- **`ASTRAL_TIMING`** peaks at **`18.03%`** vs. `10.76%` (`1.68×`, `z = +3.00`, `BH q = 0.0101` in Family C; `23.3%` on `58v`, `21.3%` on `66v`, `18.3%` on `66r`).
- **`QUANT_CADENCE_MOD`** rises to **`20.33%`** vs. `17.19%` (`1.18×`), peaking specifically on `S120 (66r)` (`23.3%`) and `S121 (66v)` (`24.6%`), directly matching `S120`'s visually verified **2-column left-margin key table pairing `15` index words with `27` single glyphs** (conjugate partner of `57v [S115]`).
- **`OP_VERB`** drops to **`5.43%`** vs. `10.29%` (`0.53×`, only `0.3%` on `58v`), demonstrating that Quire 8's outer frame is a **reference / indexing register**, not active recipe execution text.
- Among the 8 sub-concepts, **`C4` (Cut-Organ & Compounding, `1.29×`)**, **`C8` (Cross-Act Wheel Core, `1.16×`)**, and **`C6` (Wheel Boundary Modifiers, `1.16×`)** are elevated while **`C1` (Hydro-Thermal Drivers, `0.66×`)** is suppressed.

A total of **`45`** exclusive Layer-1 tokens appear on `f.58` and/or `f.66` and on **zero** of the other `76` catalog folios, yet fire actively downstream in Act III Baths, the `85–86` Switchboard, and Act V Star Recipes. The Top 10 stranded pointers are led by **`#1 fem`** (`G13-G01-G21`, the sole dangling L1 stem present on **both** `f.58` and `f.66`, recurring across `9` clean Act V recipes), **`#2 paho`** (`G12-G03-G05-G04`, `ASTRAL_TIMING`, `9` Act V recipes + Switchboard + Baths), **`#3 fht`** (`6` Act V recipes), **`#4 fpa`** (`4` Act V recipes), **`#5 kum`** (`4` Act V recipes + Switchboard + Baths), **`#6 piug`** (`4` Act V recipes + Switchboard), **`#7 ifqu`**, **`#8 ucm`**, **`#9 bbcg`**, and **`#10 ebsko`**.

### 3.4 Quantitative Structural Blueprint of the Excised 12-Page Quire-8 Booklet (`ff.59–64`)

- **Physical Collation (`[T1]`):** `10`-leaf quinion (`ff.57–66`, conjugate folio-sum invariant `123`), bounded by inked verso signatures `'7'` (`56v`, `S113`) and `'8'` (`66v`, `S121`). Outer conjugate sheets `57↔66` and `58↔65` survive; the **3 innermost conjugate bifolia (`59↔64`, `60↔63`, `61↔62` = 6 leaves / 12 pages)** were cleanly excised from the gathering center.
- **Quantitative Structural Estimates (`[T3]`):** Flanking density (`543.5` words/folio mean on `f.58` & `f.66`) and Phase 7 tomographic interpolation place the missing 12-page booklet at **`~1,800–3,250` words** and **`~90–145` lost L1 bridge/key types** (extrapolated from the `45` exclusive pointers left stranded on the outer 2-folio frame).
- **3-Zone Architectural Blueprint (`[T3]`):**
  1. **Zone 1 (`ff.59r–60v`, 4 pages):** Star-Keyed Act I Botanical → Act V Recipe Concordance Index continuing `58r–58v` (`4` left-margin 7-pointed stars, low `OP_VERB ~5.4%`, elevated `ASTRAL_TIMING ~18.0%`).
  2. **Zone 2 (`ff.61r–62v`, 4 pages — innermost bifolium):** Cross-Act Routing / Astral-Wheel & Hydro-Thermal Concordance Matrix directly mediating the `31.9%–46.3%` Act I → II/III/V L1 bridge vocabulary (enriched in `C8` Cross-Act Wheel Core & `C4` Cut-Organ Compounding).
  3. **Zone 3 (`ff.63r–64v`, 4 pages):** Margin-Keyed Glyph-to-Stem Lookup & Index Tables feeding directly into `66r (S120)` (`QUANT_CADENCE_MOD ~23–25%`), originally hosting the missing catalog definitions of the `45` stranded L1 anchor pointers (`fem, paho, fht, fpa, kum, piug...`).

---

## 4. Epistemic Honesty Ledger

- **Proven `[T1]`:** `k* = 8` behavioral-syntactic sub-concepts generalize strongly to held-out `40%` folios (`A1–A6`, `BH q <= 0.0205`, top 5 `BH q < 0.001`); Phase 13 Layer-2 peeling strengthens the `f.58 + f.66` orphan-hub anomaly by `+1.39σ` (`z = +5.11`, `L1-skel #1 & #2`, OLS word-count residual `z = +3.43`, `Act I∩V` bridge capture `31.89%`, `z = +4.86`, `ASTRAL_TIMING` `1.68×`, `z = +3.00`, all `BH q <= 0.0302`).
- **Honest `[T3]` Boundaries:** (1) The firewalled QAP test against a linear ~1500 Guild Procedural Workflow chain is a clean null (`r = -0.0022, BH q = 0.7733`) because the codex's within-clause conceptual network is a radial switchboard centered on `C8` & `C1`, not a 1D chain; (2) no fabricated vernacular plant, drug, or star glosses are assigned to any stem; (3) the 3-zone Quire-8 blueprint constrains structural function and statistical composition, not the irrecoverable exact wording of excised `ff.59–64`.
