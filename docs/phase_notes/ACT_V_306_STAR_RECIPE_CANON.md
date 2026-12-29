# Phase 7 Frontier #3 — Act V Star-Keyed Recipe Canon: Zero-Drop Algorithmic Alignment, 5-Slot Procedure Grammar & Upstream Provenance

> **Strict Zero-Reference Protocol**: Every measurement, optical star boundary, pigment classification, 10,000-permutation exact Benjamini-Hochberg FDR test, unsupervised cluster, and upstream codex linkage in this dossier is derived exclusively from local verified Phase 3–6 artifacts (`data/v3/`, `data/v4/`, `data/v5/`, `data/v6/`, `data/codicology/`) and native-resolution scans (`data/scans/S184.jpg..S207.jpg`). Zero external theories, zero external transcription alphabets, and zero fabricated glosses are used.

## 1. Executive Headline Metrics

| Metric | Verified Value | Audit Verification |
| :--- | :--- | :--- |
| **Act V Codex Span** | `S184..S207` (24 pages, Quire 20 `ff.103r–116v`, center bifolium `ff.109–110` excised) | Matches codicology & Site G6 |
| **Zero-Drop Word Accounting** | **`10,094 / 10,094` (`100.00%`)** | Exact `word_id` SHA-256 prefix `3fc231fe94d0a509` |
| **Discrete Canon Entries** | **`346` entries** (`327` star-keyed + `19` unstarred blocks/coda) | `R001..R346` |
| **Optical Star Pigment Mix** | `117` Red-Painted, `90` Ochre-Wash, `120` Unpainted Ink | Center-hub RGB excess vs local vellum |
| **Execution-Time Pipeline (`t in [0,1]`)** | **`3 / 12` signals `[T1]`** (`BH q < 0.05`, 10,000 perms) | Multi-line starred recipes (`N=319`) |
| **Header vs Interior Line-Opener Control** | **`9` structural features & `3` stems `[T1]`** (`BH q < 0.05`) | Strict within-recipe line-initial control |
| **Canonical 5-Slot Formula Grammar** | **`Delta H = 0.2527` bits (`12.9%`)** | `z = +327.31`, `p = 0.0001` (10,000 shuffles) |
| **Unsupervised Protocol Families** | **Optimal `K = 3`** (Silhouette `0.1487`, BIC `12107.6`) | Evaluated across `K = 3..7` |
| **Quire-20 / Hand / Pigment Spatial FDR** | **`6 / 12` tests `[T1]`** (`BH q < 0.05`, 10,000 perms) | Folio, hand, alternation & upstream tests |
| **Real Upstream Provenance Coverage** | **`342 / 346` (`98.8%`)** linked via rare IDF stems (`df <= 25`) | Zero synthetic/modulo assignment |

## 2. Zero-Drop Star-Entry Segmentation & Optical Pigment Classification (`S184..S207`)

Act V occupies the entire 14-leaf septenion **Quire 20** (`ff.103r–116v`), whose innermost conjugate bifolium (`ff.109–110`, Site G6) was physically excised, dividing the surviving canon into two balanced 12-page halves: **Pre-Excision (`ff.103r–108v`, `S184..S195`)** and **Post-Excision (`ff.111r–116v`, `S196..S207`)**.

To eliminate column-1 tall-gallows false positives and capture gutter-shaded recto margins (`S200`, `S202`, `S204`), our optical detector:
1. Fits a robust per-page linear slope `x_left(y)` to the physical prose column from `corpus_v4.json`.
2. Explicitly masks all prose word bounding boxes (`bx >= x_left(y) - 18px`) so tall initial glyphs cannot trigger margin detections.
3. Detects radial star components in the left-margin corridor using Gaussian-normalized darkness, redness, and yellowness channels, splitting vertically touching stars and merging fragmented rays.
4. Measures optical pigment strictly within each star's **inner 56% center hub** relative to the local vellum 85th-percentile reflectance (`dRG`, `dYB`, `dDark`), cleanly resolving `red_painted`, `ochre_wash`, and `unpainted_ink` stars.
5. Assigns every `corpus_v4` word across `S184..S207` (`10,094` words total) with **100.00% zero-drop accounting** to discrete numbered entries `R001..R346` (`327` star-keyed recipes + `19` unstarred blocks including the lower prose block on `116r/S206` and the 50-word terminal coda on `116v/S207`).

### Per-Page Segmentation & Pigment Ledger (`S184..S207`)

| Scan | Folio | Side | Hand | Bifolium | Words | Entries | Starred | Unstarred | Red | Ochre | Unpainted Ink |
| :--- | :--- | :---: | :---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `S184` | `103r` | r | `Q0` | B1 | 378 | 19 | 19 | 0 | 7 | 4 | 8 |
| `S185` | `103v` | v | `Q1` | B1 | 401 | 14 | 14 | 0 | 6 | 3 | 5 |
| `S186` | `104r` | r | `Q1` | B2 | 410 | 15 | 13 | 2 | 7 | 1 | 5 |
| `S187` | `104v` | v | `Q1` | B2 | 473 | 13 | 13 | 0 | 7 | 0 | 6 |
| `S188` | `105r` | r | `Q1` | B3 | 333 | 14 | 12 | 2 | 3 | 0 | 9 |
| `S189` | `105v` | v | `Q1` | B3 | 355 | 10 | 10 | 0 | 3 | 1 | 6 |
| `S190` | `106r` | r | `Q0` | B4 | 434 | 16 | 16 | 0 | 6 | 7 | 3 |
| `S191` | `106v` | v | `Q0` | B4 | 438 | 15 | 14 | 1 | 7 | 6 | 1 |
| `S192` | `107r` | r | `Q1` | B5 | 508 | 15 | 15 | 0 | 6 | 8 | 1 |
| `S193` | `107v` | v | `Q0` | B5 | 430 | 15 | 15 | 0 | 7 | 3 | 5 |
| `S194` | `108r` | r | `Q1` | B6 | 455 | 16 | 16 | 0 | 5 | 7 | 4 |
| `S195` | `108v` | v | `Q0` | B6 | 536 | 16 | 16 | 0 | 3 | 7 | 6 |
| `S196` | `111r` | r | `Q0` | B6 | 506 | 19 | 18 | 1 | 5 | 9 | 4 |
| `S197` | `111v` | v | `Q1` | B6 | 550 | 19 | 17 | 2 | 7 | 4 | 6 |
| `S198` | `112r` | r | `Q0` | B5 | 385 | 13 | 12 | 1 | 4 | 6 | 2 |
| `S199` | `112v` | v | `Q0` | B5 | 410 | 14 | 12 | 2 | 4 | 5 | 3 |
| `S200` | `113r` | r | `Q0` | B4 | 507 | 14 | 14 | 0 | 3 | 5 | 6 |
| `S201` | `113v` | v | `Q1` | B4 | 497 | 16 | 16 | 0 | 7 | 2 | 7 |
| `S202` | `114r` | r | `Q0` | B3 | 382 | 15 | 15 | 0 | 4 | 7 | 4 |
| `S203` | `114v` | v | `Q0` | B3 | 365 | 13 | 13 | 0 | 4 | 1 | 8 |
| `S204` | `115r` | r | `Q1` | B2 | 456 | 14 | 13 | 1 | 5 | 4 | 4 |
| `S205` | `115v` | v | `Q0` | B2 | 399 | 15 | 14 | 1 | 3 | 0 | 11 |
| `S206` | `116r` | r | `Q1` | B1 | 436 | 15 | 10 | 5 | 4 | 0 | 6 |
| `S207` | `116v` | v | `Q0` | B1 | 50 | 1 | 0 | 1 | 0 | 0 | 0 |

Visual plate: [canon_act5_star_segmentation_overview.png](data/v7/plates/canon_act5_star_segmentation_overview.png).

## 3. Internal Algorithmic Execution Pipeline (`t in [0.0, 1.0]`) & Controlled Header vs Interior Line-Opener FDR

Normalizing all `319` multi-line starred recipes (`>= 2` lines, `>= 8` words) onto relative execution time `t in [0.0, 1.0]` across 5 procedural stages (`S1: Entry-Header`, `S2: Intake/Setup`, `S3: Medial Action`, `S4: Secondary Process`, `S5: Terminal Cadence`) and testing within-recipe stage exchangeability over **10,000 exact permutations** with exact Benjamini-Hochberg step-up FDR reveals strong, ordered internal procedural staging (`3/12` signals `[T1]` at `BH q < 0.05`):

| Execution Signal | S1 Header | S2 Intake | S3 Medial | S4 Process | S5 Cadence | Peak Stage | Decile `rho` | Pos `z` | Perm `p` | Exact `BH q` | Status |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: | ---: | :---: |
| Gallows Opener (p/t/k/f) | 0.3568 | 0.3613 | 0.3583 | 0.3520 | 0.3694 | S5: Terminal Cadence | +0.200 | -0.98 | 0.8721 | 0.8721 | [Null] |
| Desk-Chart Tall-Core Cell | 0.7149 | 0.7009 | 0.6872 | 0.6761 | 0.6598 | S1: Entry-Header | -0.891 | +3.37 | 0.0079 | 0.0316 | **[T1]** |
| Operational Class (Op) | 0.3312 | 0.3532 | 0.3818 | 0.3569 | 0.3511 | S3: Medial Action | -0.079 | +1.67 | 0.0679 | 0.1570 | [Null] |
| Nominal Substrate (Nom) | 0.5260 | 0.5517 | 0.5300 | 0.5674 | 0.5557 | S4: Secondary Process | +0.600 | +1.41 | 0.0916 | 0.1570 | [Null] |
| -qo Operational Burst | 0.1249 | 0.1701 | 0.1518 | 0.1621 | 0.1516 | S2: Intake/Setup | +0.091 | +3.72 | 0.0073 | 0.0316 | **[T1]** |
| eh-/th- Operator Prefix | 0.0719 | 0.0612 | 0.0685 | 0.0652 | 0.0702 | S1: Entry-Header | +0.139 | -0.72 | 0.7447 | 0.8124 | [Null] |
| Adjacent Stem-Echo Cascade | 0.0059 | 0.0077 | 0.0133 | 0.0113 | 0.0105 | S3: Medial Action | +0.382 | +0.44 | 0.2638 | 0.3517 | [Null] |
| Rare Upstream Act I-IV Stem | 0.2526 | 0.2874 | 0.2599 | 0.2888 | 0.2727 | S4: Secondary Process | +0.370 | +1.44 | 0.0887 | 0.1570 | [Null] |
| Desk-Chart Op Quadrant (A_R04/R12) | 0.1580 | 0.1767 | 0.2033 | 0.1838 | 0.1797 | S3: Medial Action | +0.091 | +2.66 | 0.0214 | 0.0642 | [Null] |
| Desk-Chart Closed-Coda (B_R02/R03) | 0.1599 | 0.1649 | 0.1646 | 0.1810 | 0.1638 | S4: Secondary Process | +0.079 | -0.25 | 0.5138 | 0.6166 | [Null] |
| Word Length (graphemes) | 4.2505 | 4.4676 | 4.5365 | 4.4302 | 4.3804 | S3: Medial Action | -0.042 | +4.64 | 0.0021 | 0.0252 | **[T1]** |
| De-Drifted Token Surprise (bits) | 14.7555 | 14.7282 | 15.0253 | 14.3337 | 14.5394 | S3: Medial Action | -0.321 | +0.47 | 0.2546 | 0.3517 | [Null] |

### Controlled Recipe-First-Line Opener vs Recipe-Interior-Line Opener (`10,000` Permutations + BH FDR)

Because manuscript lines exhibit generic line-initial formatting, a rigorous proof of recipe-header grammar must compare **Line-0 Openers (`N = 319`)** strictly against **Interior Line (`>= 1`) Openers (`N = 833`)** using within-recipe line permutations (preserving each recipe's exact line count, hand, and folio). Out of `14` structural features, **`9` survive exact BH FDR (`q < 0.05`)**:

| Structural Opener Feature | Header Rate | Interior Rate | Rate Ratio | `log2(RR)` | `z` | Perm `p` | Exact `BH q` | Direction |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| Operational POS (Op) | 0.1191 (38) | 0.2389 (199) | 0.50x | -1.00 | -4.32 | 0.0001 | 0.0014 | **[T1]** interior_enriched |
| k-Opener (G09 gallows) | 0.1473 (47) | 0.0720 (60) | 2.04x | +1.03 | +3.44 | 0.0005 | 0.0035 | **[T1]** header_enriched |
| Desk-Chart Block A_R04 (Bench-Loop) | 0.0251 (8) | 0.0792 (66) | 0.32x | -1.66 | -3.31 | 0.0008 | 0.0037 | **[T1]** interior_enriched |
| -qo Operational Suffix/Form | 0.0408 (13) | 0.1032 (86) | 0.40x | -1.34 | -3.69 | 0.0014 | 0.0049 | **[T1]** interior_enriched |
| Rare Upstream Act I-IV Stem | 0.2226 (71) | 0.3013 (251) | 0.74x | -0.44 | -2.63 | 0.0084 | 0.0235 | **[T1]** interior_enriched |
| f-Opener (G13 gallows) | 0.0063 (2) | 0.0300 (25) | 0.21x | -2.24 | -2.38 | 0.0204 | 0.0330 | **[T1]** interior_enriched |
| Nominal POS (Nom) | 0.5517 (176) | 0.6267 (522) | 0.88x | -0.18 | -2.34 | 0.0174 | 0.0330 | **[T1]** interior_enriched |
| p-Opener (G12 gallows) | 0.0157 (5) | 0.0492 (41) | 0.32x | -1.65 | -2.12 | 0.0209 | 0.0330 | **[T1]** interior_enriched |
| Desk-Chart Tall-Core Row | 0.7241 (231) | 0.6399 (533) | 1.13x | +0.18 | +2.09 | 0.0212 | 0.0330 | **[T1]** header_enriched |
| Desk-Chart Block A_R03 (Tall-Init) | 0.0408 (13) | 0.0768 (64) | 0.53x | -0.91 | -1.93 | 0.0375 | 0.0525 | interior_enriched |
| t-Opener (G10 loop-stem) | 0.1097 (35) | 0.0696 (58) | 1.57x | +0.66 | +1.87 | 0.0452 | 0.0575 | header_enriched |
| Any Gallows Opener (p/t/k/f) | 0.2790 (89) | 0.2209 (184) | 1.26x | +0.34 | +1.82 | 0.0506 | 0.0590 | header_enriched |
| Desk-Chart Block A_R12 (Tall-Core) | 0.0031 (1) | 0.0060 (5) | 0.53x | -0.92 | -0.52 | 0.6900 | 0.7431 | interior_enriched |
| eh-/th- Operator Prefix | 0.0219 (7) | 0.0240 (20) | 0.91x | -0.13 | -0.37 | 1.0000 | 1.0000 | interior_enriched |

#### Top Controlled Line-Opener De-Drifted Stems (from 50-Stem Battery)

| De-Drifted Stem | Header Cnt | Interior Cnt | Rate Ratio | `z` | Perm `p` | Exact `BH q` | Direction |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `kg` | 13 | 1 | 31.41x | +5.17 | 0.0001 | 0.0025 | **[T1]** header_enriched |
| `gt` | 14 | 7 | 5.17x | +4.29 | 0.0002 | 0.0025 | **[T1]** header_enriched |
| `ak` | 8 | 3 | 6.80x | +3.27 | 0.0038 | 0.0317 | **[T1]** header_enriched |
| `kk` | 6 | 4 | 3.86x | +2.70 | 0.0172 | 0.1055 | header_enriched |
| `pa` | 1 | 19 | 0.14x | -2.23 | 0.0211 | 0.1055 | interior_enriched |
| `aha` | 4 | 2 | 5.05x | +2.28 | 0.0420 | 0.1750 | header_enriched |
| `tha` | 0 | 10 | 0.01x | -2.06 | 0.0608 | 0.2025 | interior_enriched |
| `ka` | 10 | 10 | 2.60x | +1.81 | 0.0648 | 0.2025 | header_enriched |
| `eha` | 1 | 13 | 0.21x | -1.66 | 0.1265 | 0.2875 | interior_enriched |
| `et` | 5 | 4 | 3.22x | +1.56 | 0.1212 | 0.2875 | header_enriched |
| `quccd` | 1 | 14 | 0.19x | -1.51 | 0.1147 | 0.2875 | interior_enriched |
| `gk` | 4 | 4 | 2.58x | +1.21 | 0.2390 | 0.4979 | header_enriched |

## 4. Canonical 5-Slot Recipe Formula Grammar & Recurring Operational Idioms

Mapping all starred-recipe tokens onto five purely morphological functional states (`G0_HEADER_INIT`, `G1_OPERATOR_FRAME`, `G2_NOMINAL_SUBSTRATE`, `G3_PROCESS_MODIFIER`, `G4_CADENCE_CLOSE`) yields a sharply constrained first-order state machine:
- **Unigram State Entropy**: `H(S) = 1.9609` bits
- **Conditional Transition Entropy**: `H(S_t+1 | S_t) = 1.7082` bits
- **Empirical Entropy Reduction**: **`Delta H = 0.2527` bits (`12.9%`)** vs within-recipe order-shuffled null `0.0027 +/- 0.0008` bits (**`z = +327.31`**, **`p = 0.0001`** over 10,000 permutations).

### Empirical `5 x 5` Transition Probability Matrix `P(State_t+1 | State_t)`

| From \ To | `G0_HEADER_INIT` | `G1_OPERATOR_FRAME` | `G2_NOMINAL_SUBSTRATE` | `G3_PROCESS_MODIFIER` | `G4_CADENCE_CLOSE` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `G0_HEADER_INIT` | 0.002 (2) | 0.365 (337) | 0.499 (461) | 0.070 (65) | 0.063 (58) |
| `G1_OPERATOR_FRAME` | 0.001 (2) | 0.429 (1370) | 0.363 (1159) | 0.052 (167) | 0.155 (496) |
| `G2_NOMINAL_SUBSTRATE` | 0.004 (13) | 0.347 (1266) | 0.416 (1520) | 0.067 (244) | 0.167 (609) |
| `G3_PROCESS_MODIFIER` | 0.008 (5) | 0.265 (160) | 0.470 (284) | 0.098 (59) | 0.159 (96) |
| `G4_CADENCE_CLOSE` | 0.611 (576) | 0.065 (61) | 0.242 (228) | 0.073 (69) | 0.009 (9) |

### Top Recurring Multi-Word De-Drifted Operational Idioms

| Rank | De-Drifted Bigram Idiom | Total Freq | Distinct Recipes | Mean Execution `t` | Modal Stage |
| ---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `tha + tha` | 54 | 37 | 0.516 | S3: Medial Action |
| 2 | `eha + tha` | 15 | 13 | 0.413 | S3: Medial Action |
| 3 | `pa + tha` | 12 | 12 | 0.517 | S3: Medial Action |
| 4 | `piqo + tha` | 11 | 11 | 0.517 | S3: Medial Action |
| 5 | `pi + tha` | 11 | 11 | 0.538 | S3: Medial Action |
| 6 | `tha + piqo` | 9 | 8 | 0.523 | S3: Medial Action |
| 7 | `tha + eha` | 9 | 7 | 0.610 | S4: Secondary Process |
| 8 | `tha + uccd` | 9 | 9 | 0.582 | S3: Medial Action |
| 9 | `tk + tha` | 8 | 8 | 0.559 | S3: Medial Action |
| 10 | `pi + uccd` | 8 | 8 | 0.691 | S4: Secondary Process |
| 11 | `uccd + pa` | 8 | 8 | 0.449 | S3: Medial Action |
| 12 | `tha + kiqo` | 7 | 7 | 0.393 | S2: Intake/Setup |

Visual plate: [canon_recipe_slot_grammar_alignment.png](data/v7/plates/canon_recipe_slot_grammar_alignment.png).

## 5. Unsupervised Pharmaceutical Protocol Families (`K=3..7` Silhouette & BIC) & Quire/Hand Organization

Clustering all Act V entries on 13 standardized morphological, Desk-Chart, pigment, and upstream-act affinity features across `K in {3, 4, 5, 6, 7}` (30 deterministic K-means++ restarts per `K`) selects **`K = 3`** (Silhouette = `0.1487`, BIC = `12107.6`):

| `K` | Mean Silhouette | Spherical BIC | Inertia | Min Cluster Size | Composite Score |
| :---: | ---: | ---: | ---: | ---: | ---: |
| 3 **(Selected)** | 0.1487 | 12107.6 | 3248.2 | 11 | 0.9167 |
| 4 | 0.1257 | 12124.3 | 3030.7 | 11 | 0.5082 |
| 5 | 0.1061 | 12131.7 | 2849.7 | 8 | 0.2290 |
| 6 | 0.1010 | 12099.2 | 2695.3 | 8 | 0.4979 |
| 7 | 0.0917 | 12139.5 | 2605.4 | 8 | 0.0000 |

### Protocol Family Centroid Profiles

| Family | `N` (`%`) | Mean Words / Lines | `Op/Nom` | `-qo` Rate | Red / Ochre / Ink `%` | `Q0 / Q1 %` | Top Lifted Upstream Act |
| :--- | ---: | ---: | ---: | ---: | :---: | :---: | :--- |
| **PF1: Nominal-Heavy Botanical-Ia Index** | 173 (50.0%) | 30.5w / 3.8L | 0.49 | 9.2% | 37 / 27 / 32 | 56 / 44 | Act Ia (Botanical Q0) (1.11x) |
| **PF2: High-Op -qo Burst (Conduit-III)** | 162 (46.8%) | 29.5w / 3.5L | 0.99 | 21.3% | 32 / 26 / 39 | 51 / 49 | Act III (Baths) (1.03x) |
| **PF3: Unstarred / Coda & Switchboard-85/86 Prose** | 11 (3.2%) | 3.6w / 1.1L | 0.80 | 0.9% | 9 / 0 / 9 | 54 / 46 | 85-86 Switchboard (0.45x) |

### Quire-20, Folio Run, Scribe Hand (`Q0` vs `Q1`) & Pigment Spatial Clustering (`10,000` Perms + BH FDR)

| Codicological / Spatial Test | Metric | Observed | Effect / `V` | `z` | Perm `p` | Exact `BH q` | Status |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| Protocol Family x Scribe Hand (Q0 vs Q1) | `chi2` | 1.0050 | +0.0539 | -0.53 | 0.6234 | 0.7070 | [Null] |
| Protocol Family x Quire-20 Half (103-108 vs 111-116) | `chi2` | 2.9270 | +0.0920 | +0.48 | 0.2190 | 0.3285 | [Null] |
| Protocol Family x Folio Concentration (24 pages) | `chi2` | 88.7600 | +0.3581 | +4.16 | 0.0018 | 0.0043 | **[T1]** |
| Protocol Family Consecutive-Entry Run Clustering | `adj_match_rate` | 0.5884 | +0.1203 | +4.57 | 0.0001 | 0.0004 | **[T1]** |
| Star Pigment Class x Scribe Hand (Q0 vs Q1) | `chi2` | 7.5980 | +0.1524 | +2.80 | 0.0197 | 0.0394 | **[T1]** |
| Star Pigment Class x Quire-20 Half (Pre vs Post Excision) | `chi2` | 1.5830 | +0.0696 | -0.22 | 0.4652 | 0.6202 | [Null] |
| Star Pigment Class x Folio Concentration (23 starred pages) | `chi2` | 77.3110 | +0.3438 | +3.59 | 0.0013 | 0.0039 | **[T1]** |
| Star Pigment Within-Page Alternation vs Clustering | `within_page_adj_match` | 0.1513 | -0.2187 | -8.69 | 0.0001 | 0.0004 | **[T1]** |
| Star Pigment Class x Protocol Family | `chi2` | 2.3440 | +0.0599 | -0.67 | 0.6852 | 0.7070 | [Null] |
| Primary Upstream Act x Scribe Hand (Q0 vs Q1) | `chi2` | 8.4950 | +0.1567 | +0.78 | 0.1931 | 0.3285 | [Null] |
| Recipe Op/Nom Ratio Difference (Hand Q0 vs Q1) | `mean_diff_q0_minus_q1` | -0.0166 | -0.0166 | -0.37 | 0.7070 | 0.7070 | [Null] |
| Protocol Family x Primary Upstream Act | `chi2` | 148.3100 | +0.4629 | +25.82 | 0.0001 | 0.0004 | **[T1]** |

## 6. Real Recipe-by-Recipe Upstream Codex Provenance Index (Acts I–IV & `85–86` Switchboard)

Using rare codex-wide stems and cores (`2 <= df <= 25` across 205 scans, weighted by smooth IDF and a `1.5x` specificity bonus for `labels_v4` diagram labels), **`342 / 346` (`98.8%`)** Act V entries link directly to verified upstream pages across `S004..S183` (zero modulo or synthetic assignment):

| Upstream Act | Recipes Primarily Linked | Share of Canon | Mean Rare-Stem IDF Cosine | Top Linked Upstream Folios |
| :--- | ---: | ---: | ---: | :--- |
| **Act Ia (Botanical Q0)** | 44 | 12.7% | 0.0477 | `5r` (S012, 13 hits), `3r` (S008, 12 hits), `16r` (S032, 12 hits) |
| **Act Ib (Botanical Q1)** | 42 | 12.1% | 0.0507 | `41v` (S083, 13 hits), `52r` (S104, 10 hits), `43v` (S087, 9 hits) |
| **Act II (Wheels)** | 25 | 7.2% | 0.0390 | `65r` (S118, 11 hits), `58r` (S116, 7 hits), `58v` (S117, 6 hits) |
| **Act III (Baths)** | 168 | 48.6% | 0.0630 | `80r` (S146, 19 hits), `76r` (S138, 17 hits), `75r` (S136, 17 hits) |
| **85-86 Switchboard** | 33 | 9.5% | 0.0373 | `86v (part) (part of 85-86 foldout)` (S158, 16 hits), `85r (part) 86v (part) (part of 85-86 foldout)` (S157, 9 hits), `85v and 86r (foldout)` (S159, 7 hits) |
| **Act IV (Jars)** | 30 | 8.7% | 0.0461 | `99v` (S177, 9 hits), `100r` (S178, 7 hits), `90r` (S166, 7 hits) |

### Six Showcase Annotated Star-Recipe Traces

- **`R212` (`111v` / `S197`, Hand `Q1`, `ochre_wash`, `3L/29w`, `Op/Nom=0.53`, `-qo=13.8%`)** — *PF1: Nominal-Heavy Botanical-Ia Index*
  - **Primary Upstream**: `Act III (Baths)` | Top Folios: `71v and 72r` (S131, cos=0.39, stems: aaki), `80r` (S146, cos=0.10, stems: efem, haq)
  - **5-Stage Trace**: `S1:G1`[iigsa, ehicccd] -> `S2:G3`[eb, ucd] -> `S3:G1`[ohucd, thaa] -> `S4:G2`[fbsiko, haqf] -> `S5:G2`[aaki, iiem]
- **`R124` (`107r` / `S192`, Hand `Q1`, `ochre_wash`, `3L/32w`, `Op/Nom=0.68`, `-qo=15.6%`)** — *PF2: High-Op -qo Burst (Conduit-III)*
  - **Primary Upstream**: `Act Ia (Botanical Q0)` | Top Folios: `4r` (S010, cos=0.17, stems: nhuc, gnk), `22v` (S045, cos=0.10, stems: gnk)
  - **5-Stage Trace**: `S1:G2`[gnk, uapho] -> `S2:G2`[bsef, qum] -> `S3:G2`[akcd, ekf] -> `S4:G1`[thpqo, thuf] -> `S5:G2`[pio, piio]
- **`R142` (`107v` / `S193`, Hand `Q0`, `red_painted`, `1L/3w`, `Op/Nom=0.25`, `-qo=0.0%`)** — *PF3: Unstarred / Coda & Switchboard-85/86 Prose*
  - **Primary Upstream**: `85-86 Switchboard` | Top Folios: `94r` (S170, cos=0.16, stems: luccd), `87r` (S160, cos=0.14, stems: luccd)
  - **5-Stage Trace**: `S1:G0`[fbkofpao] -> `S2:G0`[fbkofpao] -> `S3:G2`[luccd] -> `S4:G2`[luccd] -> `S5:G4`[pt]
- **`R280` (`114r` / `S202`, Hand `Q0`, `red_painted`, `2L/21w`, `Op/Nom=0.31`, `-qo=4.8%`)** — *PF1: Nominal-Heavy Botanical-Ia Index*
  - **Primary Upstream**: `Act II (Wheels)` | Top Folios: `65r` (S118, cos=0.26, stems: qad), `19v` (S039, cos=0.10, stems: qad)
  - **5-Stage Trace**: `S1:G1`[ki, aao] -> `S2:G1`[kequmo, quf] -> `S3:G0`[qufefotkk, gt] -> `S4:G2`[aika, gkg] -> `S5:G2`[bgohaaa, qulg]
- **`R249` (`113r` / `S200`, Hand `Q0`, `red_painted`, `4L/36w`, `Op/Nom=0.94`, `-qo=16.7%`)** — *PF2: High-Op -qo Burst (Conduit-III)*
  - **Primary Upstream**: `Act IV (Jars)` | Top Folios: `28r` (S056, cos=0.16, stems: bbt, hpe, kka), `72v (part)` (S133, cos=0.10, stems: hrg, kka, la)
  - **5-Stage Trace**: `S1:G2`[t, bbtem] -> `S2:G1`[pehgcc, piem] -> `S3:G2`[pef, hrg] -> `S4:G1`[fhaiqo, bbbucca] -> `S5:G1`[uleqo, igtqucm]
- **`R044` (`104r` / `S186`, Hand `Q1`, `red_painted`, `3L/28w`, `Op/Nom=1.23`, `-qo=21.4%`)** — *PF2: High-Op -qo Burst (Conduit-III)*
  - **Primary Upstream**: `Act Ib (Botanical Q1)` | Top Folios: `54v` (S109, cos=0.13, stems: tqaa), `45r` (S090, cos=0.11, stems: euccd, hud)
  - **5-Stage Trace**: `S1:G1`[ehpit, khpaqo] -> `S2:G2`[efht, apa] -> `S3:G1`[gpaqo, thpiqo] -> `S4:G1`[ehuccc, peqe] -> `S5:G2`[tkiaf, aaag]

Visual plate: [canon_protocol_families_and_provenance.png](data/v7/plates/canon_protocol_families_and_provenance.png).

## 7. Reproducibility & Verification

- Generator script: `src/star_recipe_canon_v7.py` (deterministic seed `20261223`, `N_PERMS = 10000`)
- Structured dataset: `data/v7/star_recipe_canon.json` (atomic `.tmp` + `os.replace()`)
- Verification suite: `python3 -m unittest tests/test_recipe_canon_v7.py -v`
