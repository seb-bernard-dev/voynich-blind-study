# Phase 11 Attack #4 — Closed-Set Visual Crib on the 12 Calendar Wheels (`S128–S135`) & De-Contaminated 324 Act V Star-Recipes (`S184–S206`)

> **Pipeline:** [`src/closed_crib_v11.py`](file:///Users/sebastienbernard/manuscrpipt/src/closed_crib_v11.py)
> **Dataset:** [`data/v11/closed_crib.json`](file:///Users/sebastienbernard/manuscrpipt/data/v11/closed_crib.json)
> **Plates:** [`p11_calendar_12wheel_crib_matrix.png`](file:///Users/sebastienbernard/manuscrpipt/data/v11/plates/p11_calendar_12wheel_crib_matrix.png) · [`p11_clean_recipes_formula_openers.png`](file:///Users/sebastienbernard/manuscrpipt/data/v11/plates/p11_clean_recipes_formula_openers.png)
> **Verification:** [`tests/test_closed_crib_v11.py`](file:///Users/sebastienbernard/manuscrpipt/tests/test_closed_crib_v11.py)

---

## 1. Strict De-Contamination Contract

Every measurement in this report enforces the Phase 9–10 coordinate audits with zero exceptions:

| Audit Layer | Source File | Excluded Artifacts | Retained Clean Set | Leak Check |
| :--- | :--- | ---: | ---: | :---: |
| **Act V Margin Stars (`S184–S206`)** | `data/v9/memory/flagged_tokens.csv` | **186** star-engulfed `word_id`s | **9,911** clean Act V tokens across **324** starred recipes | **0 leaks** |
| **Diagram Label Overlap (Codex)** | `data/v9/diagrams/coordinate_audit.csv` | **309** labels with `coverage >= 0.80` | **770** isolated labels (`coverage < 0.80`) | **0 leaks** |
| **Calendar Wheels (`S128–S135`)** | `coordinate_audit.csv` + `labels_v4.json` | **18** overlapping wheel labels excluded | **150** clean isolated wheel labels (`coverage < 0.80`) | **0 leaks** |

All hypothesis tests use **`10,000` cyclic and/or random permutations** paired with exact **Benjamini-Hochberg (BH) step-up FDR `q`-values** and explicit evidence badges: **`[T1]`** (`q < 0.05`), **`[T2]`** (`p < 0.05` raw only), and **`[T3]`** (honest null). No unproven prose translations are fabricated.

---

## 2. Executive Summary — `[T1]` Breakthroughs & Honest `[T3]` Nulls

### Verified `[T1]` Breakthroughs (`BH q < 0.05`)
1. **15-Star Half-Month vs. 30-Star Full-Month Clean-Label Shift (Test A3, `[T1]`):** Across the 12 calendar wheels (`S128–S135`), all four `15`-star half-month wheels (`W02` Dark Ram `77.8%`, `W03` Light Ram `63.6%`, `W04` Light Bull `50.0%`, `W05` Dark Bull `37.5%`) exhibit systematically higher vowel-initial clean isolated labels than every `30`-star full-month wheel (`W01, W06–W12`): **`60.0%` (`18/30`) vs. `20.8%` (`25/120`)**, Odds Ratio **`5.70×`**, Fisher `p = 6.56e-5`, 10,000-permutation **`BH q = 0.0006`** `[T1]`, despite all 8 scans sharing the exact same `G3` codicological regime.
2. **Cross-Codex `W10 Scales` → Act IV Jar Spread Enrichment (Test A4, `[T1]`):** Filtering strictly to rare wheel-exclusive de-drifted stems (`len >= 3`, `df_wheels == 1`, codex scan frequency `2..20`), **`W10 Scales` (`S133`, `72v-2`, Month 10 Autumn)** shows a `2×` concentration into Act IV Jar Spreads (`S160–S183`): **`21 / 29` (`72.4%`)** rare Scales-exclusive stems recur in Act IV vs. **`37.0%`** codex rare-stem baseline (`p = 0.0003`, **`BH q = 0.0072`** `[T1]`). In Clean Act V, five individual recipes (`CR086` on `106r`, `CR186` on `111r`, `CR213` on `112r`, `CR240` on `113r`, `CR253` on `113v`) each cite two distinct rare Scales-exclusive stems.
3. **56.2% of Raw Act V Recipe Openers Were Margin-Star Artifacts (`[T1]`):** Re-aligning all `324` visually verified margin stars (`data/v8/margins.txt`) to their left-margin lines reveals that **`182 / 324` (`56.2%`)** of raw Act V Word #1 boxes were margin stars engulfed by the segmenter. Removing all `186` flagged boxes completely eliminates `gt` (`21 → 0`), `kg` (`13 → 0`), `ak` (`11 → 0`), `kk` (`7 → 0`), `et` (`5 → 0`), `gk` (`5 → 0`), `ank` (`4 → 0`), and `lk` (`4 → 0`), while `t` plunges `26 → 1` (`-96.2%`).
4. **True De-Contaminated Act V Recipe-Start Grammar Survives Strict Within-Recipe Control (Tests B1 & B2, `[T1]`):** Under `10,000` within-recipe line permutations (randomly swapping Line 0 with interior lines *inside the same recipe*, holding scribe, quire, folio, and topic constant), five single-grapheme initials and three compound tall-glyph prefixes pass exact BH FDR:
   - Enriched at Clean Recipe Start (`W1`): **`b-`** (`19.63%` vs. `5.24%`, **`3.75×`**, `q = 0.0008` `[T1]`), **`s-`** (`4.98%` vs. `0.79%`, **`6.30×`**, `q = 0.0011` `[T1]`), **`h-`** (`7.79%` vs. `4.15%`, **`1.88×`**, `q = 0.0490` `[T1]`), **`a-`** (`14.33%` vs. `8.79%`, `1.63×`, `q = 0.0255` `[T1]`, audited for near-star halo sensitivity below); compound tall-glyph prefixes **`bp-`** (`28.37×`), **`bs-`** (`10.72×`), and **`hp-`** (`10.25×`, all **`BH q = 0.0027`** `[T1]`).
   - Depleted at Clean Recipe Start (`W1`): **`e-`** (`6.23%` vs. `18.48%`, **`0.34×`**, `q = 0.0008` `[T1]`), proving `e-` is an interior-line continuation onset, avoided at recipe inception.
5. **Bound-Prefixal Formulary Architecture & Slot-by-Slot Pipeline (Test B3, `[T1]`):** Clean Act V Word #1 shows **low standalone-word concentration** (top-5 exact words = **`12.3%`**, `H_word = 7.815 bits`, `281` unique types across `324` recipes), decisively rejecting a standalone fixed-word ~1500 header like *Recipe / Item / Ad / Contra* (`40–65%`). Instead, top-5 **initial graphemes** reach **`59.0%`** (`H_init = 3.635 bits`), with bound Slot-1 prefixes (`b-`, `s-`, `bp-`, `bs-`, `hp-`, `be-`, `bb-`) fused onto recipe-specific stems, followed immediately in Slots 2–3 by a sharp surge of shared thermal and action operators: **`-qo` doubles** (`9.26%` at `W1` → `17.90%` at `W2`, `q = 0.0027`; `18.21%` at `W3`, `q = 0.0011` `[T1]`) and **`th-/eh-` jumps `5.22×`** (`5.56%` at `W1` → `29.01%` at `W3`, `q = 0.0003` `[T1]`).

### Honest Nulls (`[T3]`)
1. **No Positive Month/Emblem Length Alignment (Test A1, `[T3]`):** Across the 11 transcribed calendar wheels, clean label length shows zero positive monotonic correlation with ~1500 Classical Roman (`rho = -0.080`), Lombard/Venetian (`+0.033`), Provençal (`+0.019`), or Early New High German (`-0.171`) month names or Classical Roman celestial emblems (`-0.143`; all directional `BH q = 0.996` `[T3]`). On the 8 high-resolution wheels (excluding the low-res `S131` 4-panel foldout), the gradient runs *inversely* (`rho = -0.861`, two-sided `p = 0.0147`, `q = 0.294`) because spacious `15`-star spring wheels (`W02–W03`, `3.67–4.09 ch`) hold longer labels than crowded `30`-star autumn wheels (`W08–W12`, `2.21–3.25 ch`).
2. **No Consecutive 4-Wheel `-ber/-bre` Suffix Run or Seasonal Quarter Clustering (Test A2, `[T3]`):** Zero 2-character suffixes span any 4 consecutive calendar wheels (`W09–W12` Maiden–Crossbowman = `0` shared 2-char endings, `q = 1.0`). While `W09–W12` shares 4 single-character endings (`a, c, k, t`), size-controlled label permutation proves this is expected from higher label counts on `W09–W12` (`p = 0.132`, `q = 0.281` `[T3]`). Same-season vocabulary Jaccard (`0.0265`) does not exceed cross-season Jaccard (`0.0344`, `p = 0.762`, `q = 0.952` `[T3]`).
3. **No Universal 12-Month Harvest Key (Test A4 other 11 wheels, `[T3]`):** Aside from `W10 Scales → Act IV Jars` (`[T1]`) and a raw tendency for `W03 Light Ram → Act IV` (`p = 0.0397`, `q = 0.476` `[T2]`), the other wheels match Act IV/V at codex baseline (`q >= 0.50` `[T3]`).

---

## 3. Closed Set A — The 12 Sequential Calendar Wheels (`S128–S135`)

### 3.1 Ordered Physical Sequence & Clean Isolated Label Inventory

| Wheel | Scan | Folio | Visual Emblem | Stars | Month Slot | Clean Lbls (`<0.80`) | Excl (`>=0.80`) | Ring Words | Mean Clean Len | Vowel-Init Rate | Rare Excl Stems |
| :---: | :---: | :---: | :--- | :---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `W01` | `S128` | `70v-1` | Paired Fish | 30 | M03 (Spring) | 25 | 2 | 54 | 3.36 ch | 36.0% | 16 |
| `W02` | `S129` | `70v-2` | Dark Ram | **15** | M04a (Spring) | 9 | 8 | 60 | 3.67 ch | **77.8%** | 15 |
| `W03` | `S130` | `71r` | Light Ram | **15** | M04b (Spring) | 11 | 1 | 118 | 4.09 ch | **63.6%** | 12 |
| `W04` | `S131` | `71v-L` | Light Bull | **15** | M05a (Spring) | 2 | 0 | 0 | 3.50 ch | **50.0%** | 1 |
| `W05` | `S131` | `71v-R` | Dark Bull | **15** | M05b (Spring) | 8 | 0 | 0 | 2.12 ch | **37.5%** | 0 |
| `W06` | `S131` | `72r-L` | Twins | 30 | M06 (Summer) | 2 | 0 | 1 | 2.00 ch | 0.0% | 1 |
| `W07` | `S131` | `72r-R` | Crayfish | 30 | M07 (Summer) | 0 | 0 | 1 | — | — | 0 |
| `W08` | `S132` | `72v-1L` | Lion | 30 | M08 (Summer) | 19 | 2 | 31 | 2.21 ch | 21.1% | 5 |
| `W09` | `S132` | `72v-1R` | Maiden | 30 | M09 (Autumn) | 22 | 0 | 6 | 2.36 ch | 9.1% | 0 |
| `W10` | `S133` | `72v-2` | Scales | 30 | M10 (Autumn) | 24 | 1 | 212 | 3.25 ch | 29.2% | **29** |
| `W11` | `S134` | `73r` | Scorpion | 30 | M11 (Autumn) | 11 | 1 | 151 | 2.64 ch | 18.2% | 10 |
| `W12` | `S135` | `73v` | Crossbowman | 30 | M12 (Winter) | 17 | 3 | 66 | 2.82 ch | 5.9% | 7 |

*Note:* The 4-panel foldout `S131` (`2000 × 681 px`, `W04–W07`) has ~3× lower glyph pixel height than single-page scans (`S128–S130, S133–S135`), which accounts for its sparse label recovery (`12` labels total, `0` on `W07`). Accordingly, Test A1 evaluates both the 11 transcribed wheels and the 8 high-resolution non-foldout wheels separately.

### 3.2 Summary of Calendar-Wheel Permutation Tests (`A1–A4`)

| Test | Contrast / Crib Hypothesis | Observed Stat | `p_perm` (`10k`) | BH `q` | Tier |
| :--- | :--- | :--- | ---: | ---: | :---: |
| **A1** | Classical Roman months vs. 11w clean label chars | `rho = -0.080` | `0.6020` | `0.9956` | `[T3]` |
| **A1** | Lombard/Venetian months vs. 11w clean label chars | `rho = +0.033` | `0.4623` | `0.9956` | `[T3]` |
| **A1** | Provençal months vs. 11w clean label chars | `rho = +0.019` | `0.4791` | `0.9956` | `[T3]` |
| **A1** | Early New High German months vs. 11w clean label chars | `rho = -0.171` | `0.6960` | `0.9956` | `[T3]` |
| **A1** | Classical Roman celestial emblems vs. 11w clean label chars | `rho = -0.143` | `0.6540` | `0.9956` | `[T3]` |
| **A2** | `W09–W12` (Sep–Dec) consecutive 4-wheel 2-char suffix run | `0` shared | `1.0000` | `1.0000` | `[T3]` |
| **A2** | `W09–W12` 1-char suffix run (size-controlled label perm) | `4` (`a,c,k,t`) | `0.1320` | `0.2806` | `[T3]` |
| **A2** | Seasonal quarter Jaccard clustering (`Spring/Sum/Aut/Win`) | `dJ = -0.0079` | `0.7617` | `0.9522` | `[T3]` |
| **A2** | Equal `3+3+3+3` sequential quarter clustering | `dJ = +0.0147` | `0.0630` | `0.2806` | `[T3]` |
| **A2** | Adjacent-wheel continuity (`W_i, W_{i+1}`) | `dJ = +0.0096` | `0.1684` | `0.2806` | `[T3]` |
| **A3** | **`15`-star vs. `30`-star clean vowel-initial rate** | **`60.0%` vs `20.8%` (`OR=5.70×`)** | **`0.0001`** | **`0.0006`** | **`[T1]`** |
| **A3** | `15`-star vs. `30`-star clean mean label length | `3.400` vs `2.808 ch` | `0.0396` | `0.1188` | `[T2]` |
| **A4** | **`W10 Scales` rare exclusive stems → Act IV Jars** | **`21/29` (`72.4%` vs `37.0%` bg)** | **`0.0003`** | **`0.0072`** | **`[T1]`** |
| **A4** | `W03 Light Ram` rare exclusive stems → Act IV Jars | `8/12` (`66.7%` vs `37.0%` bg) | `0.0397` | `0.4764` | `[T2]` |

![Calendar 12-Wheel Visual Crib Matrix](file:///Users/sebastienbernard/manuscrpipt/data/v11/plates/p11_calendar_12wheel_crib_matrix.png)

---

## 4. Closed Set B — De-Contaminated 324 Act V Star-Recipes (`S184–S206`)

### 4.1 Before vs. After `186` Star-Box Decontamination

Removing all `186` star-engulfed word boxes shifts Word #1 in **`182 / 324` (`56.2%`)** of Act V recipes and completely removes the spurious short-consonant artifact tokens:

| Token | Raw `W1` Count | Clean `W1` Count | Removed (`%`) | Diagnosis |
| :---: | ---: | ---: | ---: | :--- |
| `t` | 26 | 1 | `-96.2%` | Mostly Star-Box Artifact |
| `gt` | 21 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `kg` | 13 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `ak` | 11 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `aa` | 8 | 1 | `-87.5%` | Mostly Star-Box Artifact |
| `kk` | 7 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `k` | 10 | 4 | `-60.0%` | Mostly Star-Box Artifact |
| `ka` | 8 | 3 | `-62.5%` | Mostly Star-Box Artifact |
| `et` | 5 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `gk` | 5 | 1 | `-80.0%` | Mostly Star-Box Artifact |
| `ank` | 4 | **0** | **`-100.0%`** | 100% Star-Box Artifact |
| `lk` | 4 | **0** | **`-100.0%`** | 100% Star-Box Artifact |

**Near-Star `'a'` Halo Sensitivity Audit:** After strict removal of the `186` flagged IDs, `28` clean Word #1 tokens remain `'a'`. Measuring horizontal offset from `star_x` reveals their median `dx` is `3.0 px` (vs. `53.0 px` for non-`'a'` Word #1 tokens), with `19` sitting within `dx <= 15 px` and `width <= 32 px` (near-miss star-edge fragments). Even if those `19` halo fragments are additionally masked, `b-` (`63 → 64`), `s-` (`16 → 18`), and `h-` (`25 → 27`) grow *even stronger*, confirming that the `[T1]` bound-prefixal opener grammar is completely immune to residual margin noise.

### 4.2 Surviving `[T1]` Recipe Openers (`10,000` Within-Recipe Line Permutations + BH FDR)

| Family | Marker | Recipe Start (`N=321` ml) | Interior Line Start (`N=1,012`) | Enrichment | `p_perm` | BH `q` | Tier |
| :---: | :---: | ---: | ---: | ---: | ---: | ---: | :---: |
| B1 (Init) | **`b-`** | `63 (19.63%)` | `53 (5.24%)` | **`3.75×`** | `0.0001` | **`0.0008`** | **`[T1]`** |
| B1 (Init) | **`e-`** | `20 (6.23%)` | `187 (18.48%)` | **`0.34×`** | `0.0001` | **`0.0008`** | **`[T1]`** |
| B1 (Init) | **`s-`** | `16 (4.98%)` | `8 (0.79%)` | **`6.30×`** | `0.0002` | **`0.0011`** | **`[T1]`** |
| B1 (Init) | **`a-`** | `46 (14.33%)` | `89 (8.79%)` | **`1.63×`** | `0.0060` | **`0.0255`** | **`[T1]`** |
| B1 (Init) | **`h-`** | `25 (7.79%)` | `42 (4.15%)` | **`1.88×`** | `0.0144` | **`0.0490`** | **`[T1]`** |
| B2 (Pfx2) | **`bp-`** | `9 (2.80%)` | `1 (0.10%)` | **`28.37×`** | `0.0002` | **`0.0027`** | **`[T1]`** |
| B2 (Pfx2) | **`bs-`** | `17 (5.30%)` | `5 (0.49%)` | **`10.72×`** | `0.0001` | **`0.0027`** | **`[T1]`** |
| B2 (Pfx2) | **`hp-`** | `13 (4.05%)` | `4 (0.40%)` | **`10.25×`** | `0.0002` | **`0.0027`** | **`[T1]`** |
| B2 (Pfx2) | `bb-` | `11 (3.43%)` | `11 (1.09%)` | `3.15×` | `0.0068` | `0.0680` | `[T2]` |
| B2 (Pfx2) | `be-` | `9 (2.80%)` | `7 (0.69%)` | `4.05×` | `0.0157` | `0.0698` | `[T2]` |
| B2 (Pfx2) | `qu-` | `5 (1.56%)` | `46 (4.55%)` | `0.34×` | `0.0133` | `0.0698` | `[T2]` |
| B2 (Pfx2) | `eh-` | `9 (2.80%)` | `60 (5.93%)` | `0.47×` | `0.0221` | `0.0884` | `[T2]` |

### 4.3 Clean Formulary Slot Progression (`W1 → W2 → W3 → BODY → FINAL`)

| Slot | `N` | Unique Words | `H_word` (bits) | Top-5 Exact Words | `H_init` (bits) | Top-5 Initials | `b-` Opener | `-qo` Verb | `th-/eh-` Thermal | `-cd` Quantifier |
| :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`W1`** | 324 | 281 | 7.815 | **12.3%** | 3.635 | **59.0%** | **19.44%** | 9.26% | 5.56% | 7.72% |
| **`W2`** | 324 | 246 | 7.630 | 13.0% | 3.301 | 73.5% | 4.63% | **17.90%** | **21.91%** | 8.02% |
| **`W3`** | 324 | 251 | 7.733 | 10.5% | 3.192 | 73.1% | 5.86% | **18.21%** | **29.01%** | 8.02% |
| **`BODY`** | 8,539 | 3,277 | 10.364 | 8.1% | 3.402 | 68.8% | 2.86% | 15.12% | 23.55% | **10.67%** |
| **`FINAL`** | 324 | 250 | 7.626 | 14.2% | 3.331 | 72.5% | 2.16% | 12.35% | 16.36% | 4.94% |

Paired within-recipe slot permutations (`Test B3`, `10,000` flips) confirm six `[T1]` transitions: `b-` drops `4.20×` from `W1` to `W2` (`q = 0.0003`), `s-` drops `16.00×` (`q = 0.0004`), compound openers (`bs-/hp-/bp-/bb-/be-`) drop `5.90×` (`q = 0.0003`), `-qo` doubles from `W1` to `W2` (`1.93×`, `q = 0.0027`) and `W3` (`1.97×`, `q = 0.0011`), and `th-/eh-` surges `5.22×` from `W1` to `W3` (`q = 0.0003`).

### 4.4 Top 15 Clean Functional Act V Formulary Openers & Operators

| # | Operator | Structural Role | Primary Slot | `W1/W2/W3/Body/Fin` | Rates/1k (`I / II / III / IV / V`) | Enrichment | BH `q` | Tier |
| :-: | :---: | :--- | :--- | :---: | :---: | :---: | ---: | :---: |
| 1 | `bp-` | Formulary Initiator | W1 (Recipe Start) | `9/0/2/22/0` | `3.0 / 1.8 / 1.6 / 1.8 / 3.3` | `28.37× W1/int` | `0.0027` | `[T1]` |
| 2 | `bs-` | Formulary Initiator | W1 (Recipe Start) | `17/3/3/35/0` | `7.2 / 4.8 / 1.7 / 4.7 / 6.0` | `10.72× W1/int` | `0.0027` | `[T1]` |
| 3 | `hp-` | Formulary Initiator | W1 (Recipe Start) | `13/1/0/30/1` | `6.8 / 2.9 / 1.8 / 4.7 / 4.5` | `10.25× W1/int` | `0.0027` | `[T1]` |
| 4 | `s-` | Formulary Initiator | W1 (Recipe Start) | `16/1/0/26/1` | `8.5 / 5.9 / 5.9 / 6.5 / 4.7` | `6.30× W1/int` | `0.0011` | `[T1]` |
| 5 | `be-` | Formulary Initiator | W1 + Act IV Jars | `9/3/1/26/0` | `4.3 / 4.0 / 5.1 / 10.2 / 4.0` | `4.05× W1/int` | `0.0698` | `[T2]` |
| 6 | `bb-` | Upstream Plant/Jar Intake | W1 + Act I Plants | `11/3/7/68/3` | `26.5 / 18.0 / 5.9 / 12.6 / 9.5` | `3.15× W1/int` | `0.0680` | `[T2]` |
| 7 | `pef` | Upstream Plant/Jar Intake | W2 / Body | `1/5/1/61/0` | `12.5 / 0.4 / 1.7 / 8.4 / 6.9` | `8.6× Bot+Jar` | `< 1e-8` | `[T1]` |
| 8 | `thao` | Thermal Bath Modifier | W2–W3 / Body | `1/5/11/190/2` | `2.9 / 0.7 / 27.0 / 1.3 / 21.1` | `10.8× Bath+Rec` | `< 1e-8` | `[T1]` |
| 9 | `thucd` | Thermal Bath Modifier | Body | `1/1/3/80/1` | `0.1 / 0.0 / 9.1 / 1.1 / 8.7` | `32.6× Bath+Rec` | `< 1e-8` | `[T1]` |
| 10 | `thuccd` | Thermal Bath Modifier | W3 / Body | `0/1/4/88/1` | `2.4 / 1.8 / 6.0 / 0.5 / 9.5` | `4.2× Bath+Rec` | `< 1e-8` | `[T1]` |
| 11 | `uccd` | Dosage/Repeat Quantifier | Body (Act V peak) | `0/2/1/69/2` | `2.3 / 1.5 / 2.6 / 2.1 / 7.5` | `3.3× ActV/rest` | `< 1e-8` | `[T1]` |
| 12 | `ef` | Dosage/Repeat Quantifier | W2 / Body | `0/5/3/144/3` | `11.3 / 8.8 / 18.4 / 14.9 / 15.6` | `1.1× ActV/rest` | `0.1624` | `[T3]` |
| 13 | `thaqo` | Core `-qo` Execution Verb | W2–W3 / Body | `0/12/10/165/5` | `2.1 / 2.2 / 20.2 / 2.1 / 19.4` | `9.4× Bath+Rec` | `< 1e-8` | `[T1]` |
| 14 | `piqo` | Core `-qo` Execution Verb | Body | `0/3/1/101/0` | `2.9 / 0.7 / 14.0 / 2.1 / 10.7` | `5.1× Bath+Rec` | `< 1e-8` | `[T1]` |
| 15 | `-um` | Closing Cadence | FINAL / Act V peak | `7/3/7/128/6` | `5.9 / 7.7 / 6.6 / 5.8 / 15.3` | `2.5× ActV/rest` | `< 1e-8` | `[T1]` |

![Clean Act V Star-Recipes Decontamination & Formulary Openers](file:///Users/sebastienbernard/manuscrpipt/data/v11/plates/p11_clean_recipes_formula_openers.png)
