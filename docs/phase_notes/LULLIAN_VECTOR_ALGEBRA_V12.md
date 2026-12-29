# Phase 12 Frontier #1: 4-Slot Lullian Compositional Vector Algebra & Non-Indo-European Constructed-Language Typology Test

**Epistemic Tier:** `[T1 — Proven Compositional Linear Subspace & Empirical Typological Falsification of Semitic Root-and-Pattern and Isolating Archetypes]`  
**Owned Artifacts:**
- Implementation: [src/lullian_vectors_v12.py](src/lullian_vectors_v12.py)
- Machine-Readable Results: [data/v12/lullian_vectors.json](data/v12/lullian_vectors.json)
- Unit Verification Suite: [tests/test_lullian_vectors_v12.py](tests/test_lullian_vectors_v12.py)
- Plate 1 (Minimal-Pair Vector Algebra & Analogy Arrows): [data/v12/plates/p12_slot_vector_analogies.png](data/v12/plates/p12_slot_vector_analogies.png)
- Plate 2 (5-Archetype Typology & Consonant/Vowel Decoupling): [data/v12/plates/p12_templatic_typology_map.png](data/v12/plates/p12_templatic_typology_map.png)

---

## 1. Executive Summary & Scientific Verdict `[T1]`

Phase 11 proved that all four disjoint morphological slots `(Onset, Tall_Core, Medial_Nucleus, Terminal)` carry statistically independent page-bound topical payload (`+1,734.7` excess bits across the 4D word-tuple, `+538.1` bits of multi-slot combinatorial synergy, zero dummy cover slots). Phase 12 Frontier #1 tests **two structural hypotheses rarely examined by traditional substitution-cipher analyses**, strictly via linear algebra, information theory, exact 5,000-permutation controls, and Benjamini-Hochberg (BH) step-up False Discovery Rate (`q < 0.05`) on the de-contaminated clean corpus (**35,816 clean words** = `36,002` raw tokens minus all `186` star-engulfed word IDs on `S184–S206` across `205` folios and `7,265` lines):

1. **Hypothesis A — Lullian / Philosophical 4-Axis Compositional Vector Algebra (Proven Linear Subspace; Pure Additive Matrix Falsified) `[T1]`:**
   - Across all **249 single-slot minimal-pair swap families** (`n >= 10` shared 3-slot base stems) in a 32-dimensional Truncated-SVD Positive Pointwise Mutual Information (PPMI) contextual embedding (`V = 1,657` 4D word-tuple types with `freq >= 3`, covering `81.19%` of clean tokens):
     - **115 / 249 swaps (46.2%)** achieve statistically significant vector-shift consistency against `5,000` within-slot-frequency-matched random-pair permutations (`BH q_freq < 0.05`).
     - **84 / 249 swaps (33.7%)** survive a **second, strictly harder Base-Stem Cancellation control** (`5,000` permutations pairing the exact same `A`-words and `B`-words randomly without matching their 3-slot base stems, `BH q_base < 0.05`) — proving that cancelling the shared 3-slot stem genuinely tightens the transformation vector `v(B, base_i) - v(A, base_i)` beyond marginal slot centroid differences!
     - **Every single one of the 4 slots** contributes dual-gate compositional linear operators (**Tall_Core `13/16` (`81.3%`)**, **Terminal `37/94` (`39.4%`)**, **Onset `17/47` (`36.2%`)**, **Medial_Nucleus `17/92` (`18.5%`)**), positive held-out Leave-One-Out (LOO) analogy percentile-rank gains (`+2.87%` to `+6.44%` above unshifted base words), positive unique 5-fold CV additive `Delta R^2`, and positive local-window-only (`±2` words, zero Act/Page/Pos columns) shift consistency.
     - **Honest Structural Ceiling:** A pure 4-slot additive linear reconstruction `v(o, tc, m, trm) ≈ b + u_o + u_tc + u_m + u_trm` explains **`10.35%`** of held-out embedding variance (`5-fold CV R^2 = 0.1035`, `z = +53.56`, `p = 0.0010` vs `1,000` permutations; centered cosine `+0.3100`), leaving **`89.65%`** in non-additive multi-slot lexical specificity. This **falsifies** a pure orthogonal Lullian/philosophical concept matrix (where our matched Lullian control yields `R^2 = 0.3801`, `86.8%` base-cancellation, `91.5%` orthogonality) while **proving** a genuine 4-axis linear semantic/grammatical modifier subspace embedded inside a predominantly lexicalized 4-slot lexicon.

2. **Hypothesis B — Non-Indo-European & Constructed-Language Morphological Typology Profile `[T1]`:**
   - **Non-Concatenative Semitic-Style Root-and-Pattern is Decisively FALSIFIED `[T1]`:** Across `5,000` exact permutations + BH FDR, the codex exhibits **zero Consonant-Skeleton vs Vowel-Pattern double dissociation** between Topic (`Page_Topic`, `Act_Topic`) and Grammatical Position (`Line_Position`, `Prev_Word_Terminal`, `Next_Word_Onset`):
     - Canonical 5-Vowel partition `{a, e, i, o, u}`: **Templatic Double-Dissociation Index `DDI = -0.134 bits`** (20-fold unbiased delete-block folio jackknife 95% CI **`[-0.380, +0.112]`**; per-bit excess topic NMI `C = 0.0260` vs `V = 0.0329`, line-position NMI `C = 0.0084` vs `V = 0.0097`).
     - Data-driven Sukhotin partition (`{a, d, e, i, n, o, s, t, u}`): **`DDI = +0.131 bits`** (topic excess MI `C = 0.2035b` vs `V = 0.2036b`; ratio `0.999`).
     - Structural 4D split (`Frame = Onset+Tall_Core` vs `Nucleus+Coda = Medial+Terminal`): **`DDI = +0.422 bits`**.
     - By contrast, our matched 35,816-token **Semitic-type Templatic positive control (`ARCH3_TEMPLATIC_SEMITIC`)** produces **`DDI = +12.983 bits`** (`C_topic = 0.4656` vs `V_topic = 0.0077`; `V_syntax = 0.3701` vs `C_syntax = 0.0028`), confirming overwhelming statistical power to detect root-and-pattern decoupling if it existed.
   - **Isolating / Positional Analytic (`ARCH5`) & Pure Agglutinative (`ARCH2`) are Decisively FALSIFIED `[T1]`:** Isolating Analytic produces `0` minimal-pair swaps per `1,000` vocab types (`Add R^2 = -0.088`, `Orthog = 48.2%`) vs the codex's **`150.3` swaps/1k** (`Orthog = 74.7%`). Pure Agglutinative concentrates topic in a single root slot (`Topic Evenness = 0.038`) and hits `96.7%` orthogonality (`d = 5.12`), whereas the codex spreads topic nearly uniformly across **all 4 slots (`Topic Evenness = 0.975`)**.
   - **Hybrid Typological Placement:** Across the standardized 8-metric typology space, the codex sits closest to **`ARCH1_FUSIO_INFLECTIONAL` (`d = 2.28`)** and **`ARCH4_LULLIAN_MATRIX` (`d = 2.54`)**, occupying a **distinct hybrid geometry**: a **Constrained 4-Slot Combinatorial Lexicon** (`74.7%` 4-slot orthogonality, ultra-even `0.975` 4-slot topical balance, `84/249` dual-gate linear slot operators, and `89.7%` non-additive multi-slot lexicalization).

---

## 2. Corpus De-Contamination & Experimental Controls

All analyses operate strictly on the Phase 9–11 de-contaminated corpus without a single flagged token retained:

| Corpus Audit Parameter | Verified Value |
| :--- | ---: |
| Raw `corpus_v4.json` / `dedrifted_stream.json` tokens | `36,002` |
| Flagged star-engulfed word IDs loaded (`data/v9/memory/flagged_tokens.csv`) | `186` |
| Excluded star-engulfed tokens (`S184–S206`, `23` scans) | `186` |
| **Clean de-contaminated corpus tokens** | **`35,816`** |
| Content pages (`205` folios) / Non-empty clean lines | `205` / `7,265` |
| Primary 4D word-tuple vocabulary (`freq >= 3`) | `1,657` (`81.19%` token coverage) |
| Sensitivity surface-word vocabulary (`v4_text`, `freq >= 3`) | `1,691` (`76.17%` token coverage) |
| Truncated-SVD PPMI embedding dimensionality | `d = 32` (`top singular value = 219.9`) |

---

## 3. Hypothesis A: 4-Slot Compositional Vector Algebra (`5,000` Perms + BH FDR)

### 3.1 Embedding Construction & Dual Permutation Gates

The primary `d = 32` embedding factorizes the sparse PPMI matrix built over directional within-line co-occurrence windows (`D-2, D-1, D+1, D+2`; weight `1.0` at `|d|=1`, `0.5` at `|d|=2`) combined with document-context indicators (`205` pages, `5` Acts, scribal regimes, and `5` line-position bins). Every single-slot minimal-pair family `(A -> B)` with `n >= 10` shared 3-slot base stems is evaluated by:
1. **Vector-Shift Consistency (`shift_cos`)**: Exact mean pairwise cosine similarity among the `n` unit-normalized difference vectors `u_i = (v(B, base_i) - v(A, base_i)) / ||·||`.
2. **Gate 1 — Frequency-Matched Random-Pair Null (`5,000` perms, BH `q_freq < 0.05`)**: Samples `5,000` random length-`n` word-pair sets matched to `(A, B)` across 10 log-frequency strata.
3. **Gate 2 — Strict Base-Stem Cancellation Null (`5,000` perms, BH `q_base < 0.05`)**: Retains the exact `A`-words and `B`-words (preserving identical marginal slot centroids `mu_A, mu_B`) while randomly permuting their pairing so shared 3-slot stems no longer cancel. Swaps passing **both** gates are classified as **`COMPOSITIONAL_LINEAR_OPERATOR`**; swaps passing Gate 1 only are **`MACRO_CENTROID_SHIFT`** (section/register centroid differences without base-stem cancellation).
4. **Held-Out Leave-One-Out (LOO) Analogy Retrieval**: Predicts `v(B, base_j)` from `normalize(v(A, base_j) + mean_shift_{-j})` and measures paired improvement over the unshifted source word `v(A, base_j)` across all `V = 1,657` vocabulary items.

### 3.2 Slot-Level Compositional Scorecard

| Slot | Swaps (`n>=10`) | Gate 1: `q_freq<0.05` | **Dual-Gate Compositional** | Macro-Centroid Only | Mean Shift `cos` | Unmatched `cos` | Local-Win Only `cos` | LOO Pct Rank (`Unsh -> Shifted`) | LOO Top-10 Acc | Unique Additive `Delta R^2` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| **Tall_Core** | `16` | `16` (`100.0%`) | **`13` (`81.3%`)** | `3` | `0.0751` | `0.0637` | `0.0356` | `61.3% -> 67.8%` (`+6.44%`) | `2.52%` | **`+0.0249`** |
| **Terminal** | `94` | `44` (`46.8%`) | **`37` (`39.4%`)** | `7` | `0.0491` | `0.0323` | `0.0243` | `68.9% -> 71.8%` (`+2.87%`) | **`3.93%`** | **`+0.0124`** |
| **Onset** | `47` | `24` (`51.1%`) | **`17` (`36.2%`)** | `7` | `0.0474` | `0.0345` | `0.0191` | `68.4% -> 71.5%` (`+3.07%`) | `3.15%` | **`+0.0139`** |
| **Medial_Nucleus** | `92` | `31` (`33.7%`) | **`17` (`18.5%`)** | `14` | `0.0479` | `0.0381` | `0.0259` | `63.0% -> 67.2%` (`+4.21%`) | `2.13%` | **`+0.0177`** |
| **ALL 4 SLOTS** | **`249`** | **`115` (`46.2%`)** | **`84` (`33.7%`)** | **`31`** | **`0.0500`** | **`0.0365`** | **`0.0246`** | **`+2.87%` to `+6.44%`** | **`2.1%–3.9%`** | **Full `R^2 = 0.1035`** |

*Surface-Word Sensitivity Check (`v4_text`, `freq >= 3`, `V = 1,691`)*: Independently replicates the same 4-slot hierarchy (`102/222` swaps pass `q_freq < 0.05`; `74/222` pass the dual base-stem cancellation gate across all 4 slots: `19` Onset, `9` Tall_Core, `12` Medial, `34` Terminal).

### 3.3 Top `[T1]` Dual-Gate Compositional Linear Operators vs Macro-Centroid Shifts

| Operator Swap (`A -> B`) | Shared Bases `n` | Shift `cos` | Unmatched `cos` | `z_freq` (`q_freq`) | `z_base` (`q_base`) | Local-Only `cos` | LOO Pct Rank (`Unsh -> Sh`) | Behavioral Shift (`Act / Line-Init / Line-Final`) | Functional Classification |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :--- | :--- |
| **`Tall_Core: b -> t`** | `69` | `0.1119` | `0.0980` | `+23.85` (`0.0014`) | `+4.30` (`0.0013`) | `0.0547` | `59.3% -> 67.3%` | `Act V (+0.149)`, `Init -0.088`, `Fin -0.069` | **Topical + Discourse Modifier** |
| **`Terminal: i -> o`** | `50` | `0.1077` | `0.0931` | `+14.95` (`0.0014`) | `+4.38` (`0.0021`) | `0.0470` | `52.1% -> 65.9%` | `Act III (+0.108)`, `Init -0.074`, `Fin -0.007` | **Grammatical / Positional Affix (`98%` +e1)** |
| **`Tall_Core: b -> k`** | `65` | `0.0737` | `0.0563` | `+14.40` (`0.0014`) | `+5.50` (`0.0013`) | `0.0343` | `71.5% -> 75.2%` | `Act I (-0.129)`, `Init -0.084`, `Fin -0.070` | **Conceptual / Section Modifier** |
| **`Tall_Core: b -> p`** | `59` | `0.0823` | `0.0712` | `+13.20` (`0.0014`) | `+3.71` (`0.0021`) | `0.0424` | `53.8% -> 62.0%` | `Act V (+0.075)`, `Init -0.170`, `Fin -0.044` | **Strong Line-Initial De-Opener** |
| **`Onset: a -> i`** | `78` | `0.0478` | `0.0373` | `+11.28` (`0.0014`) | `+5.27` (`0.0013`) | `0.0149` | `68.3% -> 73.4%` | `Act I (+0.128)`, `Init +0.034`, `Fin +0.010` | **Prefixal / Topical Modifier (`85%` +e1)** |
| **`Medial: NONE -> ha`** | `39` | `0.1083` | `0.0970` | `+11.12` (`0.0014`) | `+2.82` (`0.0095`) | `0.0917` | `56.0% -> 68.1%` | `Act V (+0.230)`, `Init -0.040`, `Fin -0.097` | **High-Local-Grammar Nucleus Shift** |
| **`Terminal: e -> o`** | `68` | `0.0645` | `0.0513` | `+10.60` (`0.0014`) | `+6.60` (`0.0013`) | `0.0287` | `59.1% -> 66.2%` | `Act III (+0.096)`, `Init -0.067`, `Fin +0.008` | **Inflectional Cadence Operator** |
| **`Tall_Core: k -> p`** | `77` | `0.0456` | `0.0361` | `+10.16` (`0.0014`) | `+4.89` (`0.0013`) | `0.0111` | `64.4% -> 70.4%` | `Act I (+0.119)`, `Init -0.019`, `Fin -0.022` | **Conceptual / Botanical Axis Shift** |
| **`Onset: g -> i`** | `32` | `0.1004` | `0.0740` | `+9.71` (`0.0014`) | `+4.92` (`0.0021`) | `0.0458` | `60.5% -> 68.0%` | `Act I (+0.210)`, `Init -0.057`, `Fin -0.005` | **Prefixal Section Modifier** |
| **`Terminal: a -> i`** | `56` | `0.0555` | `0.0399` | `+8.75` (`0.0014`) | `+6.40` (`0.0013`) | `0.0269` | `69.3% -> 75.1%` | `Act IV (+0.068)`, `Init +0.030`, `Fin -0.057` | **Coda Inflectional Operator** |
| **`Medial: NONE -> a`** | `83` | `0.0494` | `0.0373` | `+8.59` (`0.0014`) | `+6.22` (`0.0013`) | `0.0426` | `72.0% -> 73.4%` | `Act V (+0.082)`, `Init +0.007`, `Fin -0.051` | **Nucleus Expansion Operator (`93%` +e1)** |
| *Contrast: `Medial: NONE -> ec`* | `12` | `0.2664` | `0.2689` | `+9.49` (`0.0014`) | `-0.18` (`0.618`) | `0.2221` | `—` | `Act V (+0.188)` | **Macro-Centroid Only (Zero Base Cancel!)** |

**Key Structural Discovery on Slot Roles:**
- **`Tall_Core`** acts as the **highest-purity linear conceptual/discourse operator** (`16/16` pass Gate 1, `13/16` pass Gate 2, highest unique additive `Delta R^2 = +0.0249`, highest LOO percentile gain `+6.44%`, and strongest Topic-to-Line-Position ratio `6.9x`). Notably, swapping `b -> t/k/p/f` consistently shifts words away from line-initial opener positions (`Init -0.084` to `-0.170`) while pivoting between Act I and Act V.
- **`Terminal`** acts as the **most productive compositional inflectional/cadence operator** (`37/94` dual-gate operators, highest Top-10 retrieval `3.93%`, highest `Next_Word_Onset` syntactic coupling `0.0528` bits; `Terminal: i -> o` achieves `98.0%` positive `+e1` arrow alignment!).
- **`Onset`** functions as a **moderate prefixal/positional modifier** (`17/47` dual-gate, `+3.07%` LOO gain).
- **`Medial_Nucleus`** shows the **highest lexicalized/macro-register diversity** (`388` unique values, `H = 5.41` bits; `14/31` significant swaps are pure Macro-Centroid shifts such as `NONE -> ec` and `NONE -> hq` that shift globally into Act V without base-stem cancellation, while core expansions like `NONE -> a` and `NONE -> ha` remain truly compositional).

![Minimal-Pair Vector Algebra and Parallel Analogy Arrows](data/v12/plates/p12_slot_vector_analogies.png)

---

## 4. Hypothesis B: Non-Indo-European & Constructed-Language Typology (`5,000` Perms)

### 4.1 Consonant-Skeleton vs Vowel-Pattern Decoupling Test

A genuine non-concatenative **Semitic-type root-and-pattern** morphology encodes lexical/topical meaning inside an intercalated consonantal skeleton (`C1-C2-C3`) while encoding grammatical role/position inside the interleaved vowel/CV template — producing a large positive **Templatic Double-Dissociation Index** `DDI = log2((NMI_C,Topic / NMI_V,Topic) * (NMI_V,Syntax / NMI_C,Syntax))`. Testing all 60 `(Feature x Target)` cells against `5,000` exact permutations + BH step-up FDR yields a decisive falsification:

| Partition / Control System | `C -> Page_Topic` (Excess NMI/bit) | `V -> Page_Topic` (Excess NMI/bit) | `C -> Line_Pos` (Excess NMI/bit) | `V -> Line_Pos` (Excess NMI/bit) | **`DDI` (Normalized Bits)** | Verdict |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **Clean Codex — Sukhotin Data-Driven V/C** (`V = {a,d,e,i,n,o,s,t,u}`) | `0.0281` (`0.2035b`) | `0.0294` (`0.2036b`) | `0.0082` (`0.0591b`) | `0.0094` (`0.0648b`) | **`+0.131`** | **Symmetric (Zero Split)** |
| **Clean Codex — Canonical 5-Vowel** (`V = {a,e,i,o,u}`) | `0.0260` (`0.2173b`) | `0.0329` (`0.1812b`) | `0.0084` (`0.0702b`) | `0.0097` (`0.0533b`) | **`-0.134`** (`95% CI [-0.38, +0.11]`) | **Symmetric (Zero Split)** |
| **Clean Codex — 4D Structural Split** (`Frame` vs `Nucleus+Coda`) | `0.0446` (`0.2138b`) | `0.0299` (`0.2383b`) | `0.0103` (`0.0492b`) | `0.0092` (`0.0734b`) | **`+0.422`** | **Mild / Non-Templatic** |
| **Positive Control: `ARCH3_TEMPLATIC_SEMITIC`** (`35,816` tok) | **`0.4656`** | `0.0077` | `0.0028` | **`0.3701`** | **`+12.983`** | **Massive Semitic Split** |
| Control: `ARCH4_LULLIAN_MATRIX` (`35,816` tok) | `0.1892` | `0.1263` | `0.0042` | `0.0052` | `+0.882` | Mild / Balanced |
| Control: `ARCH1_FUSIO_INFLECTIONAL` (`35,816` tok) | `0.2104` | `0.1124` | `0.0612` | `0.0636` | `+0.959` | Mild / Fusional |

### 4.2 4-Slot Orthogonality & 5 Formal Typological Archetypes

Across the clean `35,816`-word corpus, the 4 disjoint slots carry individual entropies `H(Onset) = 2.818`, `H(Tall_Core) = 2.467`, `H(Medial) = 5.411`, `H(Terminal) = 3.583` (`sum = 14.278` bits) vs joint 4D entropy `H_joint = 10.659` bits, yielding **Total Correlation `TC = 3.619` bits** and **`74.66%` 4-slot orthogonality** (20-fold jackknife 95% CI `[74.18%, 75.13%]`). Adjacent slot pairs couple moderately (`Medial-Terminal NMI = 0.285`, `Onset-Tall = 0.198`, `Tall-Medial = 0.190`), whereas distant pairs are nearly free (`Onset-Terminal = 0.053`, `Tall-Terminal = 0.083`).

Comparing the clean codex against all **5 explicit mathematical typological archetypes** (each generated with exact matched layout: `35,816` tokens, `205` pages, `5` Acts, `7,265` lines, `21` symbols) across an 8-metric standardized feature space:

| System / Archetype (`35,816` matched tokens) | Add `R^2` | Shift `cos` | BaseFrac (`z>2.5`) | Orthog `%` | NonAdj NMI | Topic Evenness | `DDI_5V` | Minimal Pairs / `1k` | **Std Dist from Codex** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **CLEAN CODEX (`35,816` words)** | **`0.103`** | **`0.050`** | **`0.462`** | **`74.7%`** | **`0.105`** | **`0.975`** | **`-0.13`** | **`150.3`** | **`REF`** |
| `#1` `ARCH1_FUSIO_INFLECTIONAL` (Indo-European-type) | `0.283` | `0.372` | `0.473` | `72.3%` | `0.179` | `0.728` | `+0.96` | `145.4` | **`2.28`** |
| `#2` `ARCH4_LULLIAN_MATRIX` (4-Axis Philosophical Matrix) | `0.380` | `0.216` | `0.868` | `91.5%` | `0.033` | `0.893` | `+0.88` | `114.6` | **`2.54`** |
| `#3` `ARCH3_TEMPLATIC_SEMITIC` (Semitic Root-and-Pattern) | `0.062` | `0.107` | `0.395` | `60.4%` | `0.317` | `0.939` | **`+12.98`** | `46.5` | **`3.40`** |
| `#4` `ARCH5_ISOLATING_ANALYTIC` (Positional Analytic) | `-0.088` | `0.000` | `0.000` | `48.2%` | `0.409` | `0.917` | `-0.35` | **`0.0`** | **`3.45`** |
| `#5` `ARCH2_AGGLUTINATIVE` (Chained Transparent Affixes) | `0.498` | `0.478` | `0.147` | `96.7%` | `0.008` | **`0.038`** | `+2.34` | `435.7` | **`5.12`** |

![5-Archetype Morphological Typology Map and Consonant-Vowel Decoupling](data/v12/plates/p12_templatic_typology_map.png)

---

## 5. Honest Scientific Interpretation & Implications for Phase 12

1. **What is Decisively Falsified `[T1]`:**
   - **Semitic / Afroasiatic-type intercalated root-and-pattern morphology** (`Codex DDI = -0.13 bits` vs Semitic positive control `+12.98 bits`).
   - **Isolating / positional analytic morphology** (`Codex = 150.3` minimal-pair swaps/1k vs Isolating `0.0/1k`).
   - **Pure chained agglutinative morphology** (`Codex Topic Evenness = 0.975` vs Agglutinative `0.038`).
   - **Pure additive 4-axis Lullian philosophical calculus** (`Codex additive R^2 = 10.35%` vs Lullian matrix `38.0%`; `~89.65%` of contextual semantic variance is non-additive multi-slot lexicalization).
2. **What is Decisively Proven `[T1]`:**
   - **A genuine 4-slot linear compositional modifier subspace exists across ALL 4 slots:** `115/249` single-slot minimal-pair swaps beat `5,000` frequency-matched random permutations (`BH q < 0.05`), and **`84/249` survive strict base-stem cancellation** (`BH q_base < 0.05`), improving held-out LOO analogy retrieval across every slot (`+2.87%` to `+6.44%` percentile rank).
   - **Hybrid Grammar Blueprint:** The codex operates as a **Constrained 4-Slot Combinatorial Lexicon** sitting midway between **Fusio-Inflectional (`d = 2.28`)** and **Lullian 4-Axis Taxonomic Matrix (`d = 2.54`)** — combining Lullian-grade 4-slot topical balance (`0.975`) and linear slot operators (`Tall_Core` as top conceptual/discourse pivot, `Terminal` as top inflectional/cadence operator) with fusional-grade slot coupling (`74.7%` orthogonality) and ~`90%` whole-word multi-slot lexical specificity.
