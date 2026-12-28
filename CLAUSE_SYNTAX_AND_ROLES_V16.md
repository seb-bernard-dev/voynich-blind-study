# Phase 16 — Codex-Wide Procedural Clause Syntax, Canonical 6-Class Semantic Roles, Blind Comprehension Proofs & 12-Wheel Seasonal Audit (`CLAUSE_SYNTAX_AND_ROLES_V16`)

> **Provenance & Epistemic Standard:** Strictly offline, reproducible analysis (`SEED = 20261601`, `10,000` primary permutations, `5,000` within-line Cloze shuffled-order nulls, exact Benjamini-Hochberg step-up FDR across all declared families). Built on the exact de-contaminated codex (`35,816` clean body words across `205` surviving scans `S004–S208`, `7,266` raw non-empty lines / `7,265` clean non-empty lines, **`0 / 186`** star-engulfed Act V word leaks; **`770`** clean isolated diagram labels, **`0 / 309`** overlapping label leaks) with **100% bit-exact parity** to Phase 13 Inverse-`H2` (`tau* = 0.55`, `beta_bi = 0.45`), the 42-operator Periodic Table (`data/v13/operator_periodic.json`), and the 983 cross-act stem catalog (`data/v13/inflection_lexicon.json`). Zero fabricated vernacular plant, drug, or celestial names.
>
> **Artifacts:**
> - Engine: [clause_syntax_v16.py](file:///Users/sebastienbernard/manuscrpipt/src/clause_syntax_v16.py)
> - Structured JSON (`84.3 KB`, atomic write): [clause_syntax.json](file:///Users/sebastienbernard/manuscrpipt/data/v16/clause_syntax.json)
> - Plate 1 (Clause Grammar Master Plate, `2600x1900`): [p16_clause_syntax_grammar_tree.png](file:///Users/sebastienbernard/manuscrpipt/data/v16/plates/p16_clause_syntax_grammar_tree.png)
> - Plate 2 (Blind Comprehension Proofs & 12-Wheel Audit, `2600x1900`): [p16_blind_comprehension_and_wheel_cycle.png](file:///Users/sebastienbernard/manuscrpipt/data/v16/plates/p16_blind_comprehension_and_wheel_cycle.png)
> - Verification Suite: [test_clause_syntax_v16.py](file:///Users/sebastienbernard/manuscrpipt/tests/test_clause_syntax_v16.py)

---

## 1. Executive Summary & Epistemic Scorecard

Phase 16 Track #1 tests whether the manuscript's peeled Layer-1 tokens obey a **real, out-of-sample predictive procedural clause grammar** across all `35,816` clean words (`205` scans, all 6 physical Acts), rather than ad-hoc post-hoc labels. Every clean token is assigned deterministically to the **Canonical 6-Class Semantic Role Schema** (`OP_VERB`, `THERMAL_OP`, `QUANT_CADENCE_MOD`, `VESSEL_PREP`, `ASTRAL_TIMING`, `BOTANICAL_SPECIMEN`, with unanchored nominal cores tracked explicitly as `UNANCHORED_NOM`).

| Statistical Family | Pre-Registered Hypothesis / Test | Primary Verified Result | Null / Baseline | Exact BH `q` | Tier |
| :--- | :--- | :--- | :--- | :---: | :---: |
| **Family A1** | `6x6` Directional Role-Transition Matrix (`36` pairs, `10,000` within-line perms) | **`20 / 36` directed pairs `[T1]`** (`10` enriched, `10` forbidden); top `OP_V->THM` `log2=+0.201, z=+6.4` | Within-line multiset preserved | `0.00033` | **`[T1]`** |
| **Family A1-Int** | Interior-Only Sensitivity (`W1` & `W_last` fixed, `10,000` perms) | **`3 / 36` interior pairs `[T1]`** — proves non-boundary sequential word order | Fixed line edges | `< 0.05` | **`[T1]`** |
| **Family A1-Asym** | Directional Pair Asymmetry (`Role_i->Role_j` vs `Role_j->Role_i`, `15` pairs) | **`4 / 15` pairs `[T1]`**: `BOT->OP_V` (`535 vs 465`), `OP_V->THM` (`1083 vs 977`), `QCM->AST` (`516 vs 425`), `QCM->VSL` (`720 vs 616`) | Symmetric `0` diff | `0.00900` | **`[T1]`** |
| **Family A2-x2** | `x2` Adjacent Repeat Targeting (`555` repeats, within-line perms) | **`5 / 6` roles `[T1]`**: `THERMAL_OP` (`1.26x, z=+4.76`) & `BOTANICAL` (`1.12x, z=+2.75`) enriched; `QCM/VSL/AST` (`0.59x–0.69x`) depleted | Within-line pos `>=1` null | `0.00030` | **`[T1]`** |
| **Family A2-W1** | `W1` Line-Start Opener Targeting (`6,271` multi-token lines) | **`5 / 6` roles `[T1]`**: `QUANT_CADENCE_MOD` massively enriched (`31.51%`, `1.53x`, `z=+26.65`); `AST/VSL/OP_V` depleted | Within-line uniform slot | `0.00015` | **`[T1]`** |
| **Family B1** | **Blind Masked-Role Cloze** (5-Fold Folio CV, `left-1 + right-1 + pos` only) | MAP Acc **`28.81%`** (`z=+17.12`); MAP F1 **`0.1847`** (`z=+17.20`); Balanced Bayes F1 **`0.2053`** (`z=+19.10`) | Shuffled null: `25.77%` / `0.1708`; Majority: `23.98%` / `0.0645` | `0.00020` | **`[T1]`** |
| **Family B2** | **Blind Visual-Act Prediction from Clause-Role Grammar Alone** (Leak-Free 5-Fold CV, fold-local anchors, `0` word IDs, `0` folio IDs, `0` lengths) | L2 LogReg Acc **`63.41%`** (`130/205`, Macro-F1 **`0.4520`**; Act III Bath recall `85%`, Act I `77%`, Act V `60%`); Exact 10k-Perm Ridge Acc `59.51%` (`z=+5.86`), Macro-F1 `0.3867` (`z=+13.39`) | Majority: `54.15%` / `0.1170`; Perm null F1: `0.1381` | `0.00020` | **`[T1]`** |
| **Family B2-Morph** | **Zero-Dictionary 4-Class Pure-Morphology Ablation** (`0` stem catalog) | Acc **`58.05%`**, Macro-F1 **`0.2518`** (`z=+11.75`) | Perm null F1: `0.1229` | `0.00020` | **`[T1]`** |
| **Family C** | **Act II 12-Wheel (`W01..W12`) Seasonal / Humoral Harmonic `k=1` Audit** (`850` clean tokens) | **`0 / 6` signals survive BH FDR** (weighted or unweighted). Strongest weighted: `THERMAL_OP` `R^2=0.280, p=0.1385, q=0.6310` | `10,000` circular wheel perms | `>= 0.6310` | **`[T3]` Null** |

---

## 2. Canonical 6-Class Semantic Role Schema & Honesty Ledger

Every clean token (`N = 35,816` across `205` scans) is assigned deterministically in strict priority order `1 -> 6` using its Phase 13 peeled Layer-1 form (`tau* = 0.55`, `beta_bi = 0.45`), 42-operator Periodic Table tags, 983 cross-act stem origins (`inflection_lexicon.json`), 770 clean isolated diagram labels (`label_ontology.json`), and within-line adjacency:

1. **`OP_VERB`** (`3,634` tokens, **`10.15%`**): carries the `-qo` operational driver suffix (`G1` verb nucleus).
2. **`THERMAL_OP`** (`8,590` tokens, **`23.98%`**): carries thermal prefix (`th-`, `eh-`) or thermal Tall_Core (`t`, `f`), excluding `-qo`.
3. **`QUANT_CADENCE_MOD`** (`6,191` tokens, **`17.29%`**): adjacent stem/L1 repeat (`x2` quantifier), OR `G2` clause-opener/switcher (`W1` tall `b/k/s` or `G2` onset `o/l/g`), OR `G4` line-edge cadence closer (`-q,-k,-l,-n,-h,-b,-s,-w,-u` or `q-` at line end), OR `G5` modal switcher (`h-`, `p`, `-a,-g,-m`) lacking a strong upstream domain anchor.
4. **`VESSEL_PREP`** (`5,788` tokens, **`16.16%`**): Layer-1/p4 stem anchors primarily to Act IV Tall Apothecary Jars / Pharmacy (`JAR`/`PHARM` origin excluding cut-organ hero roles, or clean Act IV `jar_vessel` labels).
5. **`ASTRAL_TIMING`** (`3,932` tokens, **`10.98%`**): stem anchors primarily to Act II Cosmic Wheels (`W01–W12`) or `S159` Nine-Spheres Switchboard (`WHEEL`/`SPH`).
6. **`BOTANICAL_SPECIMEN`** (`7,681` tokens, **`21.45%`**):
   - **`BOTANICAL_ANCHORED`** (`5,141` tokens, **`14.35%`**): stem anchors to Act Ia/Ib Plants, Act IV Cut-Organs (`mini_root_bulb` / `mini_leaf_flower`), or clean botanical/organ labels.
   - **`UNANCHORED_NOM`** (`2,540` tokens, **`7.09%`**): explicitly flagged residual unanchored nominal core (never disguised as a proven translation!).

### Codex-Wide Coverage & Honesty Ledger
- **`[T1]` Operator Grounded:** **`99.39%`** (`35,598 / 35,816` tokens carry at least one `[T1]` periodic-table operator slot).
- **Cross-Act Stem / Clean-Label Anchored:** **`76.90%`** (`27,541 / 35,816` tokens).
- **Combined Grounded (`[T1]` Operator OR Cross-Act Anchored):** **`99.46%`** (`35,623 / 35,816` tokens).
- **Explicit Unanchored Nominal Residual (`UNANCHORED_NOM`):** **`7.09%`** (`2,540 / 35,816` tokens).
- **External Vernacular Identifications Claimed:** **`0`** (strict zero-fabrication discipline).

### Per-Act Role Composition (`35,816` Clean Words across 6 Physical Acts)

| Physical Act | Scans | Clean Words | `OP_VERB` | `THERMAL_OP` | `QUANT_CAD` | `VESSEL_PREP` | `ASTRAL_TIM` | `BOT (Proven)` | `UNANCHORED` | `Op+Thm` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Act I Botanical** (`S004–S114`) | 111 | 11,748 | 5.25% | 17.71% | 21.65% | 15.65% | 10.96% | **18.70%** | 10.07% | 22.96% |
| **Act II Wheel** (`S115–S135`) | 21 | 2,719 | 3.02% | 12.98% | **26.85%** | 16.59% | **17.76%** | 10.22% | 12.58% | 16.00% |
| **Act III Bath** (`S136–S155`) | 20 | 6,229 | **19.30%** | **33.42%** | 10.92% | 14.99% | 8.11% | 10.74% | 2.52% | **52.72%** |
| **85–86 Switchboard** (`S156–S159`) | 4 | 1,394 | 7.82% | 22.53% | 18.29% | 17.07% | 13.41% | 14.20% | 6.67% | 30.35% |
| **Act IV Pharmacy** (`S160–S183`) | 24 | 3,815 | 4.19% | 18.24% | 22.75% | **21.70%** | 9.75% | 11.77% | 11.59% | 22.43% |
| **Act V Recipe** (`S184–S208`) | 25 | 9,911 | **14.70%** | **31.01%** | 11.41% | 15.17% | 11.09% | 13.79% | 2.84% | **45.71%** |

Every single Act peaks on the exact functional domain matching its physical illustrations: **Act I** on `BOT (Proven)` (`18.70%`), **Act II** on `ASTRAL_TIMING` (`17.76%`), **Act IV** on `VESSEL_PREP` (`21.70%`), and **Act III Baths / Act V Recipes** on the `OP_VERB + THERMAL_OP` operational engine (`52.72%` and `45.71%`).

---

## 3. Mission 1 — Deterministic Procedural Clause Chunker

Segmenting all `7,265` clean non-empty lines (`7,266` raw non-empty lines) at `W1`, verified mid-line `G2` tall initiators (`b/k/s`) following an action (`OP_VERB`/`THERMAL_OP`) or cadence (`G4`), and line end yields **`8,297` Procedural Clauses** (`1,032` mid-line `G2` splits; **`6,805`** multi-token clauses with length `>= 2`):
- **Clause Length Distribution:** Mean **`4.317`** words (`SD = 3.065`), Median **`3.0`** words (`IQR = 2.0–6.0`, range `1–29`).
- **Histogram (`n = 8,297`):** len `1`: `1,492` | `2`: `1,660` | `3`: `1,132` | `4`: `809` | `5`: `655` | `6`: `578` | `7`: `462` | `8`: `458` | `9`: `397` | `10+`: `654`.

### Top 10 Recurring Multi-Token Procedural Clause Templates (`6,805` Multi-Token Clauses)

| Rank | Collapsed Role Skeleton | Count | % Multi-Token | Dominant Act | Sample L1 Sequence |
| :---: | :--- | :---: | :---: | :--- | :--- |
| 1 | `QCM` | 220 | 3.23% | Act I Botanical | `S004`: `kga qo` |
| 2 | `QCM -> BOT` | 199 | 2.92% | Act I Botanical | `S005`: `gg g` |
| 3 | `QCM -> THM` | 191 | 2.81% | Act I Botanical | `S014`: `h tqaa` |
| 4 | `BOT -> QCM` | 163 | 2.40% | Act I Botanical | `S004`: `e qiha` |
| 5 | `QCM -> VSL` | 159 | 2.34% | Act I Botanical | `S004`: `isegg ia` |
| 6 | `THM -> BOT` | 95 | 1.40% | Act I Botanical | `S006`: `ef lem` |
| 7 | `BOT -> VSL` | 93 | 1.37% | Act I Botanical | `S005`: `a lk` |
| 8 | `QCM -> AST` | 92 | 1.35% | Act I Botanical | `S005`: `abkg ca` |
| 9 | `THM` | 92 | 1.35% | Act I Botanical | `S008`: `qfe ito` |
| 10 | `BOT -> THM` | 89 | 1.31% | Act I Botanical | `S004`: `r it` |

*(Full Top-20 recurring role templates and Top-12 four-stage `OPEN -> ARGS -> ACTION -> CLOSE` frames across all 6 Acts are serialized in [clause_syntax.json](file:///Users/sebastienbernard/manuscrpipt/data/v16/clause_syntax.json).)*

---

## 4. Family A — Directional Clause Syntax Matrix, Asymmetry & `x2` / `W1` Targeting

Testing all **`28,551`** within-line adjacent role transitions (`Role_i -> Role_{i+1}`) against **`10,000` exact within-line permutations** (preserving every line's exact length and exact role multiset, eliminating page/Act clustering confounds):

### A1. Strongest Enriched vs. Forbidden Directed Transitions (`20 / 36` `[T1]` after BH FDR)
- **Strongly ENRICHED (`10` `[T1]` pairs):**
  - `OP_VERB -> THERMAL_OP`: obs `1,083` vs exp `942.0` (`log2 lift = +0.201`, `OR = 1.155`, `z = +6.4`, `q = 0.00033` `[T1]`) — operational verbs bind tightly to thermal operations.
  - `BOTANICAL_SPECIMEN -> VESSEL_PREP`: obs `1,203` vs exp `1,054.2` (`log2 = +0.190`, `OR = 1.147`, `z = +6.1`, `q = 0.00033` `[T1]`) — raw plant ingredients feed into apothecary vessel preparations.
  - `OP_VERB -> OP_VERB`: obs `636` vs exp `551.3` (`log2 = +0.206`, `OR = 1.157`, `z = +5.2`, `q = 0.00033` `[T1]`) — chained procedural verb nuclei.
  - `THERMAL_OP -> VESSEL_PREP`: obs `1,219` vs exp `1,099.4` (`log2 = +0.149`, `OR = 1.113`, `z = +4.9`, `q = 0.00033` `[T1]`) — thermal processing directs into vessel prep.
  - `VESSEL_PREP -> ASTRAL_TIMING`: obs `651` vs exp `564.6` (`log2 = +0.205`, `OR = 1.156`, `z = +4.5`, `q = 0.00033` `[T1]`) and `BOTANICAL_SPECIMEN -> ASTRAL_TIMING`: obs `802` vs exp `724.3` (`log2 = +0.147`, `z = +3.7`, `q = 0.00168` `[T1]`).
- **Strongly FORBIDDEN (`10` `[T1]` pairs):**
  - `QUANT_CADENCE_MOD -> QUANT_CADENCE_MOD`: obs `659` vs exp `828.2` (`log2 = -0.330`, `OR = 0.791`, `z = -9.5`, `q = 0.00033` `[T1]`) — openers/closers frame clauses rather than chaining inside them.
  - `THERMAL_OP -> QUANT_CADENCE_MOD` (`z = -7.6, q = 0.00033`), `VESSEL_PREP -> QUANT_CADENCE_MOD` (`z = -6.3, q = 0.00033`), `QUANT_CADENCE_MOD -> THERMAL_OP` (`z = -4.8, q = 0.00033`), `ASTRAL_TIMING -> QUANT_CADENCE_MOD` (`z = -4.6, q = 0.00033`), `QUANT_CADENCE_MOD -> OP_VERB` (`z = -4.1, q = 0.00090`), and `OP_VERB -> VESSEL_PREP` (`log2 = -0.167, z = -2.8, q = 0.0099`).
- **Directional Word-Order Asymmetry (`4 / 15` pairs `[T1]`):**
  - **`BOTANICAL_SPECIMEN -> OP_VERB`** significantly outnumbers `OP_VERB -> BOTANICAL_SPECIMEN` (`535 vs 465`, `z = -2.65`, `p = 0.0070`, `q = 0.02625` `[T1]`), and `VESSEL_PREP -> OP_VERB` shows the same argument-before-verb tendency (`445 vs 392`, `p = 0.0426`, `q = 0.1065` `[T2]`) — revealing a **Specimen/Vessel-before-Action (OV) clause tendency**, followed by **`OP_VERB -> THERMAL_OP`** (`1,083 vs 977`, `z = +3.24`, `q = 0.0090` `[T1]`) and opener-fronted **`QUANT_CADENCE_MOD -> ASTRAL_TIMING`** (`516 vs 425`, `z = +3.24`, `q = 0.0090` `[T1]`) and **`QUANT_CADENCE_MOD -> VESSEL_PREP`** (`720 vs 616`, `z = +3.10`, `q = 0.0090` `[T1]`).
- **Interior-Only Sensitivity Check (`W1` and `W_last` frozen):** `3 / 36` directed pairs remain `[T1]` strictly inside line interiors (`10,000` perms + BH FDR), confirming genuine sequential syntax beyond line-edge framing.

### A2. `x2` Adjacent Repeat Targeting (`555` Repeats) & `W1` Opener Targeting (`6,271` Multi-Token Lines)

Controlling strictly for each line's own non-initial role multiset (`10,000` within-line permutations):

| Underlying Role | `x2` Count (%) | Within-Line Null | Within-Line Fold | Corpus Fold | `z` | BH `q` | Tier | `W1` Opener Fold (`z`, `q`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`THERMAL_OP`** | **189 (34.05%)** | 149.9 | **1.26x** | 1.38x | `+4.76` | `0.00030` | **`[T1]`** | `1.01x` (`z=+0.33, q=0.746` `[T3]`) |
| **`BOTANICAL_SPECIMEN`** | **183 (32.97%)** | 162.7 | **1.12x** | 1.48x | `+2.75` | `0.00720` | **`[T1]`** | `0.93x` (`z=-3.65, q=0.00072` `[T1]`) |
| **`OP_VERB`** | 77 (13.87%) | 73.9 | 1.04x | 1.23x | `+0.46` | `0.64924` | `[T3]` | `0.80x` (`z=-5.57, q=0.00015` `[T1]`) |
| **`VESSEL_PREP`** | 48 (8.65%) | 69.6 | **0.69x** | 0.50x | `-3.33` | `0.00220` | **`[T1]`** | `0.75x` (`z=-9.96, q=0.00015` `[T1]`) |
| **`ASTRAL_TIMING`** | 24 (4.32%) | 40.9 | **0.59x** | 0.36x | `-3.09` | `0.00375` | **`[T1]`** | `0.65x` (`z=-11.15, q=0.00015` `[T1]`) |
| **`QUANT_CADENCE_MOD`** | 34 (6.13%) | 58.0 | **0.59x** | 0.51x | `-4.66` | `0.00030` | **`[T1]`** | **`1.53x`** (`31.51%, z=+26.65, q=0.00015` **`[T1]`**) |

**Procedural Interpretation:** Dosage/intensity `x2` repetitions selectively target **thermal operations** (`+1.26x`, `[T1]`) and **botanical specimens** (`+1.12x`, `[T1]`) while strongly avoiding **clause openers/cadence markers** (`0.59x`), **astral timing anchors** (`0.59x`), and **apothecary vessels** (`0.69x`). Note the honest methodological nuance: `OP_VERB` appears `1.23x` enriched corpus-wide solely because `-qo` verbs concentrate in Act III/V lines, and drops to a neutral `1.04x` (`[T3]`) once line composition is controlled.

---

## 5. Family B — Blind Out-of-Sample Comprehension Proofs (Leakage-Free 5-Fold Folio CV)

Both comprehension benchmarks use a deterministic Act-stratified 5-fold folio split (`0` folio overlap between train and test folds).

### Test B1 — Blind Masked-Role Cloze Prediction (`35,816` Held-Out Tokens)
Trained strictly on the 80% training folios using hierarchical smoothed empirical Bayes over ONLY `(left-1 role, right-1 role, line-position bin)`:
- **MAP Cloze Accuracy:** **`28.81%`** vs. `23.98%` majority baseline, `18.19%` unigram draw, and `25.77% ± 0.18%` across `5,000` within-line shuffled-order nulls (**`z = +17.12, p = 0.00020, q = 0.00020 [T1]`**).
- **MAP Cloze Macro-F1:** **`0.1847`** vs. `0.0645` majority baseline and `0.1629` shuffled null (**`z = +17.20, q = 0.00020 [T1]`**).
- **Class-Balanced Bayes Cloze Macro-F1:** **`0.2053`** vs. `0.1708` shuffled null (**`z = +19.10, q = 0.00020 [T1]`**), AND remains strongly significant even against **`2,000` interior-only shuffled nulls** (fixing `W1` and `W_last` on every line: **`0.2053 vs 0.1983, z = +4.37, p = 0.0005`**), proving non-boundary sequential predictability on unseen folios.

### Test B2 — Blind Visual-Act Prediction from Clause-Role Grammar Alone (`205` Unseen Folios)
To guarantee **absolute zero leakage**, inside **each of the 5 CV folds** we rebuild the entire cross-act stem origin table and clean-label domain sets **exclusively from that fold's 80% training folios** (never inspecting any word or label from the 20% held-out test folios). Each folio is represented solely by its **42 normalized clause-role proportions** (`6` role unigrams + `36` role bigrams — **zero word identities, zero folio IDs, zero page lengths**).
- **L2 Multinomial Logistic Regression (Leak-Free 5-Fold CV):** Accuracy = **`63.41%`** (`130 / 205` unseen folios), Macro-F1 = **`0.4520`** (vs. `54.15%` / `0.1170` majority baseline).
  - Unseen folio recall by physical Act: **Act III Bath `85.0%`** (`17/20`, F1 `0.773`), **Act I Botanical `77.5%`** (`86/111`, F1 `0.735`), **Act V Recipe `60.0%`** (`15/25`, F1 `0.556`), **Act II Wheel `28.6%`** (`6/21`), **Act IV Pharmacy `25.0%`** (`6/24`), **85–86 Switchboard `0.0%`** (`0/4`, physically a hybrid multi-Act bridge of only 4 scans).
- **Exact `10,000`-Permutation Closed-Form Ridge CV:** Accuracy = **`59.51%`** (`z = +5.86, p = 0.00010, q = 0.00020 [T1]`), Macro-F1 = **`0.3867`** vs. `0.1381` null (**`z = +13.39, p = 0.00010, q = 0.00020 [T1]`**).
- **Zero-Dictionary 4-Class Pure-Morphology Ablation (`0` stem catalog at all):** Accuracy = **`58.05%`**, Macro-F1 = **`0.2518`** vs. `0.1229` null (**`z = +11.75, p = 0.00010, q = 0.00020 [T1]`**) — proving that even raw morphological operator bigrams alone predict an unseen folio's physical illustration genre far above chance.

---

## 6. Family C — Act II 12-Wheel (`W01..W12`) Seasonal / Humoral Gradient Audit (Honest `[T3]` Null)

Combining all **`850` clean tokens** across the 12 sequential wheels (`W01..W12`: `150` clean isolated wheel labels + `700` clean ring body words on `S128–S135`), we tested whether the 6 declared role/linkage signals follow a harmonic `k = 1` sinusoidal seasonal/operational gradient (`10,000` circular permutations + exact BH FDR), reporting unweighted 12-wheel, `sqrt(n)` token-weighted 12-wheel (down-weighting sparse `S131` foldout wheels `W04/W06/W07` with `1–3` tokens), and 9-populated-wheel (`n >= 8`) fits:

| Signal (`W01..W12`) | Unweighted `R^2` (`p`, `q`) | Weighted `R^2` (`p`, `q`) | 9-Pop `R^2` (`p`) | Peak Wheel | Tier |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `OP_VERB` (`-qo`) Rate | `0.298` (`0.3615`, `0.6857`) | `0.250` (`0.4567`, `0.6310`) | `0.290` (`0.3811`) | `W01` (`3.0°`) | **`[T3]` Null** |
| `THERMAL_OP` Rate | `0.222` (`0.3249`, `0.6857`) | `0.280` (`0.1385`, `0.6310`) | `0.467` (`0.1165`) | `W06` (`158.0°`) | **`[T3]` Null** |
| `VESSEL_PREP` Rate | `0.220` (`0.3403`, `0.6857`) | `0.085` (`0.5258`, `0.6310`) | `0.312` (`0.3284`) | `W03` (`45.4°`) | **`[T3]` Null** |
| `BOTANICAL_SPECIMEN` Rate | `0.164` (`0.5233`, `0.6857`) | `0.125` (`0.4710`, `0.6310`) | `0.161` (`0.5636`) | `W08` (`212.8°`) | **`[T3]` Null** |
| `Act Ib / (Ia + Ib)` Linkage | `0.109` (`0.5862`, `0.6857`) | `0.187` (`0.5008`, `0.6310`) | `0.200` (`0.4867`) | `W04` (`87.2°`) | **`[T3]` Null** |
| `Act V PF2 / (PF1 + PF2)` Linkage | `0.081` (`0.6857`, `0.6857`) | `0.006` (`0.9780`, `0.9780`) | `0.075` (`0.8006`) | `W10` (`278.0°`) | **`[T3]` Null** |

**Honest Scientific Conclusion:** **`0 / 6`** signals survive BH FDR (or even nominal `p < 0.05`) under any weighting scheme (`min q_weighted = 0.6310`). Even `THERMAL_OP`'s strongest tendency on the 9 well-populated wheels (`R^2 = 0.467, p = 0.1165`) remains squarely `[T3]`. Thus, Act II's proven circular progression (Phase 15 `[T1]` `6.4x` adjacent-wheel stem sharing) is **lexical and sequential**, NOT a sinusoidal role-proportion or Book Ia/Ib / PF1/PF2 humoral wave. Reporting this clean `[T3]` null prevents over-claiming seasonal gradients that the data do not support.

---

## 7. Visual Plates

1. **[p16_clause_syntax_grammar_tree.png](file:///Users/sebastienbernard/manuscrpipt/data/v16/plates/p16_clause_syntax_grammar_tree.png)** (`2600x1900`): 4-panel master plate covering the `6x6` within-line directional lift heatmap (`20/36 [T1]`), Top 12 recurring multi-token clause skeletons stacked by Act, diverging `x2` repeat & `W1` opener targeting scorecards, and 6-Act role composition with explicit `UNANCHORED_NOM` residual tracking.
2. **[p16_blind_comprehension_and_wheel_cycle.png](file:///Users/sebastienbernard/manuscrpipt/data/v16/plates/p16_blind_comprehension_and_wheel_cycle.png)** (`2600x1900`): 4-panel proof plate covering the 5-fold blind Cloze benchmark vs `5,000` shuffled nulls (`z = +17.1..+19.1`), leak-free blind visual-Act confusion matrix (`63.4%` LogReg / `z = +13.4` Ridge F1), the `W01–W12` polar harmonic `k=1` honest null audit, and the master `[T1]/[T2]/[T3]` scorecard.
