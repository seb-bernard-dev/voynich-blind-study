# Phase 14 Track #2 — Firewalled `[T3]` Botanical-Morphology & ~1500 Herbal-Archetype Alignment Test (`48` Balanced Act I Plants)

> **Epistemic Firewall Declaration (`[T3 — Controlled Visual-Botanical Bridge Probe]`):**
> All botanical-habit and ~1500 herbal-class terminology in this report is explicitly firewalled as **`[T3 — Controlled Visual-Botanical Bridge Probe]`**, constructed strictly atop objective `[T1/T2]` non-text pixel-geometric scan measurements (`0 px` text-box leakage across all `48` scans) and the de-contaminated Layer-1 corpus (`35,816` clean body words after excluding `186` Act V star-engulfed boxes; `770` clean isolated diagram labels after excluding `309` overlapping labels; `324` clean Act V star-recipes). Zero external transcription alphabets, zero web lookups, and zero fabricated vernacular plant or drug identifications are used anywhere.

---

## 1. Executive Verdict

**Verdict Code:** `HONEST_WITHIN_SCRIBE_NULL_WITH_T1_BOOK_PIGMENT_SPLIT`

1. **Decisive Honest Null Closure of the Internal Visual-Botanical Bridge (`[T3]`):**
   Across the `48` clearest, balanced single-specimen `Act I` plant folios (`24 Book Ia Q0` + `24 Book Ib Q1`) partitioned into `6` reproducible botanical-habit archetypes (`B1..B6`, every class `n >= 5`), **zero (`0`) within-scribe linguistic or recipe-routing bridge tests survive `10,000`-permutation Benjamini-Hochberg FDR (`q < 0.05`)**:
   - **Test 1 (Archetype → Layer-1 Inverse-`H2` Lexical Clustering, `1,128` pairs):** Global within-scribe stratified `p = 0.3620` (`z = +0.28`; unstratified `p = 0.1997`); strictly within-scribe pairs (`552` pairs) `p = 0.3461` (`delta = +0.00673`); per-archetype cohesion **`0 / 6`** pass within-scribe BH FDR (`q >= 0.625`).
   - **Test 2 (Archetype → Downstream Act III / Act IV / Act V `PF1` vs `PF2` Routing, `324` clean recipes):** **`0 / 6`** downstream targets pass within-scribe BH FDR (`q >= 0.199`). Only `Act V PF1 - PF2` protocol bias exhibits a sub-threshold nominal flicker (`within-scribe p = 0.0332`, failing BH FDR at `q = 0.1992`).
   - **Test 3b (Archetype → `42` Periodic-Table Operators Within-Scribe):** **`0 / 42`** operators pass unstratified or within-scribe BH FDR (`min within-scribe q = 0.8021`).

2. **Real Physical Codicological Discovery (`[T1]` — Book Ia vs Book Ib Blue-Floral Pigment Split):**
   Between the matched `24 Book Ia (Q0)` and `24 Book Ib (Q1)` plant folios, **all non-floral anatomical geometries are statistically indistinguishable (`p > 0.49`, `q >= 0.97`)** — root bulbousness (`1.07x`), root fibrousness (`1.19x`), leaf serration (`1.01x`), foliage pad thickness (`0.98x`), stem branch count (`1.05x`), plant height (`0.99x`), and green/red/ochre wash totals (`0.92x..1.26x`). **Yet `Book Ib (Q1)` carries a massive `[T1]` mineral-blue inflorescence enrichment:**
   - **Top-Zone Blue Floral Pigment (`flower_blue_top`):** `Book Ib 11.11%` vs `Book Ia 1.15%` — **`9.64×` enrichment** (`Cohen's d = +1.24`, `10,000`-perm `p = 0.00010`, BH `q = 0.00070`, MWU `p = 5.27 × 10^-6`, `[T1]`).
   - **Total Blue Wash Area (`total_blue_wash_frac`):** `Book Ib 0.58%` vs `Book Ia 0.15%` — **`3.75×` enrichment** (`d = +0.94`, `perm q = 0.00070`, MWU `p = 1.75 × 10^-4`, `[T1]`).
   - **Top Inflorescence Chroma (`flower_chroma_top`):** `Book Ib 16.52%` vs `Book Ia 8.27%` — **`2.00×` enrichment** (`d = +0.75`, `perm q = 0.03465`, MWU `p = 4.02 × 10^-3`, `[T1]`).
   - **Top Flower Radial Symmetry (`flower_radial_symmetry`):** `Book Ib 0.300` vs `Book Ia 0.261` — **`1.15×`** (`d = +0.80`, `perm q = 0.03465`, MWU `p = 1.26 × 10^-2`, `[T1]`).
   - Meanwhile, the `6 × 2` categorical archetype contingency (`B1..B6 × Book Ia/Ib`) is non-significant (`chi² = 7.40`, `perm p = 0.2114`, `Cramér's V = 0.39`), with `B3_Radial_Composite_Flower` (`0 Q0 / 5 Q1`) accounting for nearly all of the chi-square mass due to Book Ib's blue-painted flower heads.

---

## 2. Selection & Zero-Leakage 3-Zone Morphology of the `48` Balanced Act I Plants

From the `108` Act I `Q0/Q1` botanical folios in `data/v7/visual_taxonomy.json` cross-checked against `data/codicology/results.json` and `data/manifest.json`, we excluded all foldouts, sparse/damaged pages, non-`botanical_single` layouts, and pages with `< 40` text boxes, then selected the top **`24` Book Ia (`Q0`)** and top **`24` Book Ib (`Q1`)** folios via the deterministic clarity score:
`clarity_score = 0.45 * layout_confidence + 2.00 * draw_frac_of_nontext + 0.35 * paint_share_of_draw`.

All `48` folios were visually audited on a contact sheet before finalization and measured directly from `data/scans/*.jpg` using native-resolution padded text masks (`pad = 6 px` across every `corpus_v4` word bbox and `labels_v4` bbox), verifying **`0 px` total text leakage across all 48 scans**. Each plant was partitioned vertically into **Top Inflorescence (`30%`)**, **Mid Foliage/Stem (`45%`)**, and **Bottom Root System (`25%`)**, then classified strictly via z-standardized linear composite rules (zero manual overrides) into `6` objective botanical-habit archetypes (`B1..B6`):

| Archetype (`[T3]` Habit Class) | `n` (`Q0` / `Q1`) | Mean Root Bulbous | Mean Root Fibrous | Mean Top Chroma | Mean Top Blue | Mean Leaf Serr. | Mean Pad Thick | Exemplar Folios (Plate 1) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`B1_Bulbous_Tuberous_Root`** | `6` (`3 / 3`) | `0.0210` | `75.8` | `11.4%` | `2.9%` | `15.47` | `0.049` | `S111 (55v)`, `S026 (13r)`, `S032 (16r)`, `S104 (52r)` |
| **`B2_Branched_Fibrous_Taproot`** | `9` (`6 / 3`) | `0.0030` | `447.8` | `16.8%` | `6.4%` | `13.51` | `0.042` | `S078 (39r)`, `S047 (23v)`, `S067 (33v)`, `S019 (8v)` |
| **`B3_Radial_Composite_Flower`** | `5` (`0 / 5`) | `0.0110` | `175.1` | `29.7%` | `24.4%` | `18.61` | `0.047` | `S009 (3v)`, `S036 (18r)`, `S038 (19r)`, `S080 (40r)` |
| **`B4_Divided_Serrated_Foliage`** | `6` (`2 / 4`) | `0.0082` | `237.7` | `8.3%` | `5.7%` | `21.96` | `0.043` | `S072 (36r)`, `S014 (6r)`, `S114 (57r)`, `S079 (39v)` |
| **`B5_Broad_Fleshy_Pad_Aquatic`** | `12` (`7 / 5`) | `0.0123` | `137.7` | `4.7%` | `2.7%` | `8.14` | `0.095` | `S012 (5r)`, `S007 (2v)`, `S054 (27r)`, `S076 (38r)` |
| **`B6_Tall_Branching_Shrub_Stalk`** | `10` (`6 / 4`) | `0.0135` | `135.6` | `12.0%` | `3.1%` | `7.34` | `0.032` | `S053 (26v)`, `S055 (27v)`, `S070 (35r)`, `S098 (49r)` |

Visual reference plate: [`p14_botanical_48_morphology_atlas.png`](data/v14/plates/p14_botanical_48_morphology_atlas.png) (`2400 × 2240` px, showcasing `24` real cropped exemplars).

---

## 3. Complete `10,000`-Permutation & Exact BH Step-Up FDR Results

### Test 1 — Botanical Archetype → Layer-1 Inverse-`H2` Lexical Clustering (`1,128` Pairs)

Using out-of-fold 5-fold cross-validated Layer-1 Inverse-`H2` tokens (`tau = 0.55`, `beta = 0.45`, `6,677` L1 stem types across all `205` clean pages), we computed pairwise TF-IDF cosine similarity across all `48 × 47 / 2 = 1,128` plant pairs (`187` same-archetype vs `941` cross-archetype; `552` strictly within-scribe pairs):

| Test 1 Comparison | Same Mean Cos | Cross Mean Cos | Delta (`Same - Cross`) | Unstratified `p` (`z`) | Within-Scribe `p` (`z`) | Within-Scribe BH `q` | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Global All Pairs (`1,128`)** | `0.09509` | `0.09150` | `+0.00359` | `0.1997` (`+0.79`) | `0.3620` (`+0.28`) | — | **NULL `[T3]`** |
| **Strictly Within-Scribe Pairs (`552`)** | `0.10221` | `0.09549` | `+0.00673` | — | `0.3461` (`+0.34`) | — | **NULL `[T3]`** |
| *Confound Baseline: Same vs Cross Scribe* | `0.09662` | `0.08777` | `+0.00885` | — | — | — | *Scribe Dialect* |
| `B1_Bulbous_Tuberous_Root` (`15` pairs) | `0.05921` | `0.07835` | `-0.01914` | `0.9465` | `0.9483` | `0.9483` | **NULL `[T3]`** |
| `B2_Branched_Fibrous_Taproot` (`36` pairs) | `0.10877` | `0.10021` | `+0.00856` | `0.1950` | `0.3126` | `0.6251` | **NULL `[T3]`** |
| `B3_Radial_Composite_Flower` (`10` pairs) | `0.08740` | `0.08856` | `-0.00116` | `0.4285` | `0.2766` | `0.6251` | **NULL `[T3]`** |
| `B4_Divided_Serrated_Foliage` (`15` pairs) | `0.07681` | `0.08423` | `-0.00743` | `0.6334` | `0.5569` | `0.8354` | **NULL `[T3]`** |
| `B5_Broad_Fleshy_Pad_Aquatic` (`66` pairs) | `0.10714` | `0.09596` | `+0.01118` | `0.1342` | `0.1806` | `0.6251` | **NULL `[T3]`** |
| `B6_Tall_Branching_Shrub_Stalk` (`45` pairs) | `0.08624` | `0.09360` | `-0.00736` | `0.7196` | `0.7769` | `0.9323` | **NULL `[T3]`** |

**Interpretation:** Same-scribe pairs (`Q0-Q0` and `Q1-Q1`) share substantially higher Layer-1 lexical similarity (`+0.00885`) than cross-scribe pairs, confirming the strong `Book Ia / Book Ib` scribal dialect divide. Once archetype labels are permuted strictly within `Q0` and within `Q1`, same-habit plant pairs show **zero statistically significant Layer-1 lexical clustering** (`p = 0.3620`, `0/6` archetypes at `q < 0.05`).

---

### Test 2 — Botanical Archetype → Downstream Act III / Act IV / Act V `PF1` vs `PF2` Routing (`324` Clean Recipes)

Tracing all `1,628` rare clean stems (`2 <= df <= 35`, `len >= 2`) plus `257` rare grounded dictionary stems (`IDF >= 1.5` from `data/v13/inflection_lexicon.json`) into Act III Thermal Baths (`S136..S157`), Act IV Cut-Organ/Jar Spreads (`S160..S183`), and the exact `324` de-contaminated Act V star-recipes (`168 PF1`, `154 PF2`, `2 PF3`, `0/186` star-box leaks):

| Downstream Routing Target | Overall Mean | ANOVA `F`-ratio | Unstrat `p` (`q_BH`) | Within-Scribe `p` (`q_BH`) | Scribe Confound (`Q0` vs `Q1` MWU `q_BH`) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Act III Thermal Baths** (Rare TF-IDF) | `0.09246` | `0.2450` | `0.0898` (`0.2658`) | `0.1092` (`0.2526`) | `0.0853 vs 0.0996` (`0.3030`) | **NULL `[T3]`** |
| **Act IV Cut-Organ / Jars** (Rare TF-IDF) | `0.13775` | `0.1936` | `0.1734` (`0.2658`) | `0.1684` (`0.2526`) | `0.1528 vs 0.1227` (**`0.0333`**) | **NULL `[T3]`** |
| **Act V `PF1` Nominal Index** (Rare TF-IDF) | `0.10459` | `0.1921` | `0.1772` (`0.2658`) | `0.1600` (`0.2526`) | `0.1040 vs 0.1052` (`0.9261`) | **NULL `[T3]`** |
| **Act V `PF2` High-Op `-qo` Burst** (Rare TF-IDF) | `0.08785` | `0.1046` | `0.4990` (`0.4990`) | `0.4866` (`0.4866`) | `0.0825 vs 0.0932` (`0.3030`) | **NULL `[T3]`** |
| **Act V `PF1 - PF2` Protocol Bias** | `+0.01674` | `0.3206` | `0.0343` (`0.2058`) | `0.0332` (`0.1992`) | `+0.0214 vs +0.0120` (`0.2808`) | **NULL `[T3]`** |
| **Rare Grounded `PF1 / (PF1+PF2)` Share** | `0.55606` | `0.1405` | `0.3395` (`0.4074`) | `0.3519` (`0.4222`) | `0.5703 vs 0.5418` (`0.2808`) | **NULL `[T3]`** |

**Interpretation:** While `Book Ia (Q0)` routes significantly more strongly into Act IV Cut-Organ/Jar spreads than `Book Ib (Q1)` (`0.1528 vs 0.1227`, MWU `p = 0.00555`, BH `q = 0.0333`), **within the same scribe, `0 / 6` botanical-archetype routing tests survive BH FDR (`q < 0.05`)**.

---

### Test 3 — `Book Ia (Q0)` vs `Book Ib (Q1)` Morphology Split & `42`-Operator Within-Scribe Audit

#### Test 3a: `Book Ia (Q0, n=24)` vs `Book Ib (Q1, n=24)` Objective Morphology (`14` Pixel Features, `10,000` Perms + BH FDR)

| Objective Pixel Feature | `Book Ia (Q0)` Mean | `Book Ib (Q1)` Mean | Ratio (`Q1 / Q0`) | Cohen's `d` | `10,000`-Perm `p` (`q_BH`) | MWU `p` (`q_BH`) | Tier |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Top-Zone Blue Floral Pigment** | `0.01152` | `0.11106` | **`9.64×`** | `+1.24` | `0.00010` (**`0.00070`**) | `5.27e-06` (`7.38e-05`) | **`[T1]`** |
| **Total Blue Wash Area** | `0.00154` | `0.00579` | **`3.75×`** | `+0.94` | `0.00010` (**`0.00070`**) | `1.75e-04` (`1.22e-03`) | **`[T1]`** |
| **Top Inflorescence Chroma (B+R+O)** | `0.08267` | `0.16516` | **`2.00×`** | `+0.75` | `0.00990` (**`0.03465`**) | `4.02e-03` (`1.88e-02`) | **`[T1]`** |
| **Top Flower Radial Symmetry** | `0.26138` | `0.29998` | **`1.15×`** | `+0.80` | `0.00800` (**`0.03465`**) | `1.26e-02` (`4.40e-02`) | **`[T1]`** |
| Total Green Wash Area | `0.11084` | `0.10192` | `0.92×` | `-0.31` | `0.28927` (`0.80996`) | `2.52e-01` (`7.07e-01`) | `[T3]` |
| Root Fibrousness Index | `186.45` | `221.70` | `1.19×` | `+0.21` | `0.49315` (`0.97110`) | `9.59e-01` (`9.67e-01`) | `[T3]` |
| Mid-Zone Stem Branch Count | `11.48` | `12.08` | `1.05×` | `+0.17` | `0.56134` (`0.97110`) | `4.96e-01` (`9.43e-01`) | `[T3]` |
| Total Ochre Wash Area | `0.01127` | `0.01417` | `1.26×` | `+0.16` | `0.59994` (`0.97110`) | `2.52e-01` (`7.07e-01`) | `[T3]` |
| Plant Vertical Folio Span | `0.92486` | `0.91904` | `0.99×` | `-0.13` | `0.71443` (`0.97110`) | `9.67e-01` (`9.67e-01`) | `[T3]` |
| Root Bulbousness Index | `0.01083` | `0.01163` | `1.07×` | `+0.10` | `0.72073` (`0.97110`) | `8.53e-01` (`9.67e-01`) | `[T3]` |
| Mid-Zone Foliage Pad Thickness | `0.05510` | `0.05412` | `0.98×` | `-0.03` | `0.91011` (`0.97110`) | `5.99e-01` (`9.43e-01`) | `[T3]` |
| Bottom Root Pigment Fraction | `0.34588` | `0.33915` | `0.98×` | `-0.03` | `0.91101` (`0.97110`) | `7.97e-01` (`9.67e-01`) | `[T3]` |
| Total Red/Rust Wash Area | `0.01439` | `0.01412` | `0.98×` | `-0.02` | `0.95740` (`0.97110`) | `4.15e-01` (`9.43e-01`) | `[T3]` |
| Leaf Serration / Lobing Index | `12.675` | `12.752` | `1.01×` | `+0.01` | `0.97110` (`0.97110`) | `8.61e-01` (`9.67e-01`) | `[T3]` |

#### Test 3b: All `42` Periodic-Table Operators (`data/v13/operator_periodic.json`) × Botanical Archetypes `B1..B6`

- **Unstratified significant (`q < 0.05`):** **`0 / 42`** (min `q = 0.7648`)
- **Strict Within-Scribe significant (`q < 0.05`):** **`0 / 42`** (min `q = 0.8021`; lowest nominal within-scribe `p`: `Terminal:t p = 0.0211`, `Terminal:b p = 0.0579`, `Terminal:g p = 0.0773`)

Visual scorecard plate: [`p14_botanical_to_recipe_bridge_test.png`](data/v14/plates/p14_botanical_to_recipe_bridge_test.png) (`2400 × 1780` px).

---

## 4. Scientific Closure

This Phase 14 Track #2 probe delivers clean, final scientific closure on the internal visual-botanical bridge:

1. **What Is Physically Real (`[T1]`):** The `Book Ia (Q0)` vs `Book Ib (Q1)` workshop split extends into physical mineral illumination — `Book Ib` plants receive **`9.64×`** more top-zone blue pigment (`q = 0.00070`) and **`3.75×`** more total blue wash (`q = 0.00070`) while sharing identical root, leaf, and stalk drafting geometry with `Book Ia`.
2. **What Is Decisively Null (`[T3]`):** Controlling for the `Q0 / Q1` scribal divide, **neither Layer-1 Inverse-`H2` stems (`p = 0.3620`, `0/6` classes), nor downstream Act III / IV / V `PF1`-`PF2` recipe routing (`0/6` targets), nor any of the `42` morphological operators (`0/42`) lock onto individual botanical habits `B1..B6`**.
3. **Final Epistemic Boundary:** The codex's internal structural grammar, 4-slot operator system, and cross-Act stem indexing are verified `[T1]` architecture, while external vernacular plant naming remains rigorously unprovable from internal botanical morphology alone without an external bilingual key.

---

## 5. Reproducibility & Owned Deliverables

- Pipeline: [`src/botanical_bridge_v14.py`](src/botanical_bridge_v14.py) (`SEED = 20261402`, `N_PERMS = 10,000`)
- Machine-readable ledger: [`data/v14/botanical_bridge.json`](data/v14/botanical_bridge.json)
- Plates: [`data/v14/plates/p14_botanical_48_morphology_atlas.png`](data/v14/plates/p14_botanical_48_morphology_atlas.png), [`data/v14/plates/p14_botanical_to_recipe_bridge_test.png`](data/v14/plates/p14_botanical_to_recipe_bridge_test.png)
- Verification suite: [`tests/test_botanical_bridge_v14.py`](tests/test_botanical_bridge_v14.py)
