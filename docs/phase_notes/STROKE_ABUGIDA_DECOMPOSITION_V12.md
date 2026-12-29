# Phase 12 Frontier #3 — Sub-Glyph Stroke-Primitive & Featural *Abugida* Decomposition (`K = 21`) + `438` Boolean Rules Collapse Test

**Module**: [`src/stroke_abugida_v12.py`](file:///Users/sebastienbernard/manuscrpipt/src/stroke_abugida_v12.py)  
**Machine-Readable Results**: [`data/v12/stroke_abugida.json`](file:///Users/sebastienbernard/manuscrpipt/data/v12/stroke_abugida.json)  
**Verification Suite**: [`tests/test_stroke_abugida_v12.py`](file:///Users/sebastienbernard/manuscrpipt/tests/test_stroke_abugida_v12.py)  
**Publication Plates**:
- Plate 1 — Stroke-Primitive Matrix & Featural-Script Mantel Law: [`p12_stroke_primitive_matrix.png`](file:///Users/sebastienbernard/manuscrpipt/data/v12/plates/p12_stroke_primitive_matrix.png)
- Plate 2 — `438` Boolean Rules Collapse & Base-Stroke Skeleton Cryptanalysis: [`p12_boolean_rule_collapse.png`](file:///Users/sebastienbernard/manuscrpipt/data/v12/plates/p12_boolean_rule_collapse.png)

---

## Executive `[T1]` Verdict Summary

| Scientific Hypothesis Tested | Primary Statistic | Null Calibration & BH FDR | `[T1]` Verdict |
|---|---|---|---|
| **Test 1 — Featural-Script Law** (Visual stroke geometry predicts contextual bigram distribution across `K = 21`) | Combined Visual vs. Contextual Bigram PPMI: **`Mantel r = +0.4289`**, **`Spearman rho = +0.4115`** (`z = +6.45`); Unsupervised NMF-8 basis: **`r = +0.3771`**; Topo z-Euc vs. 4D Slot-Role: **`r = +0.3488`** | `10,000` glyph-label permutations: **`p = 0.0001`**, **`BH q = 0.0002`**. Survives ALL 4 confounder controls (Tall-Stratified `q = 0.0002`, Non-Tall 15 `r = +0.4579`, Non-Tall Core 11 `r = +0.3607`, and Crisp Q75 `r = +0.4148` > Noisy Q25 `r = +0.3192`) | **CONFIRMED (`[T1]`)** |
| **Test 2 — `438` Boolean Rules Collapse into `< 25` Stroke-Level Laws** | Across `K_base = 8..12` visual stroke families: Top-24 (`< 25`) laws cover only **`48–55 / 438` (`11.0%–12.6%`)**; MDL saves **`462.6–636.3` bits** (`8.5%–11.8%` of `5,413.2` bits); Binary NMF-8 primitive laws yield only **`4` laws covering `10 / 438` (`2.28%`)** | `5,000` random equal-sized glyph partitions + `5,000` binary-matrix permutations: **`0 / 26` tests pass `BH q < 0.05`** (`q = 0.715–0.895`). Single-glyph subset (`160/438`): `0 / 5` pass (`q = 0.715`) | **FALSIFIED (`[T1]`)** |
| **Test 3 — Hidden Phonetic / Natural-Language *Abugida* Base Layer (`K_base = 8..13`)** | Stripping stroke modifiers reduces `H1 - H2` excess monotonically from **`0.671` bits (`K = 21`)** to **`0.215–0.457` bits (`K = 8..13`)**; weakens Sukhotin V-C contrast (`+0.111 -> +0.072..+0.087`); drops cross-word MI (`0.059 -> 0.015..0.027` bits) | Held-out 80/20 folio-split (`163` train / `42` test pages) SA MCMC against 3 c. 1500 European reference models (`1,000` shuffled nulls + BH FDR): **`0 / 21` Base-Stroke Skeleton fits pass positive-gain gate** (all strictly negative: **`-0.198` to `-0.055` bits/sym**) | **FALSIFIED (`[T1]`)** |

### Mechanistic Synthesis: A **Featural-Yet-Load-Bearing** Calligraphic Architecture

Combining all three `[T1]` findings resolves the sub-glyph hypothesis with sharp precision:
1. **The script is genuinely featural at the stroke-to-context level (`[T1]` confirmed).** Unlike an arbitrary alphabetic cipher (where visual pen shape has zero correlation with contextual usage, `Mantel r ~ 0`), glyphs built from shared elementary pen strokes (`open_right_arch`, `slanted_wedge_minim`, `tall_vertical_minim`, `wide_crossbar`, `closed_oval`, `open_left_curve`) share strongly overlapping contextual bigram distributions (`r = +0.4289`, `BH q = 0.0002`). This is **not** an OCR/Viterbi misclassification artifact—the correlation is **stronger** on the top quartile of highest-confidence words (`r = +0.4148`, `rho = +0.4182`) than on the lowest-confidence quartile (`r = +0.3192`, `rho = +0.2509`)—and it persists even inside the `11` high-frequency non-tall core glyphs (`r = +0.3607`, `q = 0.0043`).
2. **Yet the script is NOT a redundant calligraphic *abugida* whose stroke modifiers can be stripped away (`[T1]` falsified).** Calligraphic modifiers (`overhead_plume`, `hook_descender`, `crossbar_bench`, `tall_ascender`, `second_loop`) are **combinatorially load-bearing** inside the 4D Boolean slot-exclusion grammar. Collapsing visually similar glyphs does **not** compress the `438` Boolean rules better than random equal-sized partitions (`0 / 26` tests pass `BH q < 0.05`), and projecting the `35,816`-word corpus onto a reduced `K_base = 8..13` Base-Stroke Skeleton destroys `32%–68%` of sequential bigram structure (`H1 - H2`) while failing completely (`0 / 21`) to uncover any hidden c. 1500 European natural-language base layer.

---

## 0. De-Contaminated Corpus Audit

All corpus analyses strictly load [`data/v9/memory/flagged_tokens.csv`](file:///Users/sebastienbernard/manuscrpipt/data/v9/memory/flagged_tokens.csv) and exclude all **`186`** star-engulfed word IDs (`S184`–`S206`) from both [`data/v4/corpus_v4.json`](file:///Users/sebastienbernard/manuscrpipt/data/v4/corpus_v4.json) and [`data/v4/dedrifted_stream.json`](file:///Users/sebastienbernard/manuscrpipt/data/v4/dedrifted_stream.json):

- **Raw Phase 4 words**: `36,002` across `205` content scans (`7,266` raw lines)
- **Excluded star-engulfed tokens**: `186` (exact `100%` match; zero flagged IDs retained)
- **Clean de-contaminated corpus**: **`35,816` words** (`205` pages)

---

## 1. Objective Sub-Glyph Stroke-Primitive Extraction (`G01..G21`)

All `21` frozen glyphs were decomposed using four objective, zero-handcrafted visual/topological modalities:
1. `proto_dens` (`64D` = `8x8` prototype ink-density field from [`data/v3/glyph_catalog.json`](file:///Users/sebastienbernard/manuscrpipt/data/v3/glyph_catalog.json))
2. `proto_hog` (`64D` Histogram of Oriented Gradients)
3. `topo_mean` (`20D` empirical topological descriptors: Betti-1 loops, ovality, arch/bench/gallows/plume/minim/hook scores, relative ascender/descender/width, leg count)
4. **Morphological Skeleton Analysis** (`skimage.morphology.skeletonize`, `euler_number`, connected components, topological holes, endpoints, branchpoints, bounding span, and vertical/horizontal ink-mass profiles) executed directly on every `96x96` frozen glyph sprite in `atlas/assets/glyphs_v3/G01.png .. G21.png`.

### Multi-Restart Sparse NMF Reconstruction Curve (`M = 6..9`)

| Rank `M` | Reconstruction `R^2` | Cosine Fidelity | Frobenius Rel. Err. | Mean Active Primitives / Glyph | Zero-Primitive Glyphs |
|---:|---:|---:|---:|---:|---:|
| `6` | `0.84847` | `0.95849` | `0.28770` | `1.476` | `0` |
| `7` | `0.87671` | `0.96649` | `0.25951` | `1.286` | `1` |
| **`8` (Primary)** | **`0.89821`** | **`0.97256`** | **`0.23579`** | **`1.381`** | **`0`** |
| `9` | `0.91741` | `0.97793` | `0.21240` | `1.381` | `0` |

### The `M = 8` Unsupervised Calligraphic Stroke Primitives (`SP1..SP8`)

| Primitive ID | Top-Loading Topological Features | Active Glyphs (`W_norm >= 0.35`) |
|---|---|---|
| `SP1_open_right_arch` | `right_arch_score`, `open_right` | `G02(i:1.00)`, `G21(m:0.91)`, `G19(d:0.83)`, `G16(l:0.73)`, `G11(g:0.60)`, `G05(h:0.40)`, `G15(r:0.40)` |
| `SP2_slanted_wedge_minim_open` | `four_standalone`, `open_right` | `G08(c:1.00)`, `G20(w:0.97)`, `G21(m:0.49)`, `G15(r:0.48)`, `G02(i:0.47)` |
| `SP3_overhead_plume` | `plume_overhead_score`, `rel_ascender`, `gallows_2leg_score` | `G09(k:1.00)`, `G06(q:0.42)` |
| `SP4_hook_descender` | `hook_9_score`, `rel_descender`, `loops_b1` | `G10(t:1.00)` |
| `SP5_wide_crossbar` | `rel_width`, `bench_crossbar_score`, `n_legs` | `G12(p:1.00)`, `G14(u:0.69)`, `G03(a:0.54)`, `G01(e:0.45)` |
| `SP6_closed_oval` | `oval_o_score`, `loops_b1` | `G13(f:1.00)`, `G01(e:0.98)`, `G06(q:0.79)`, `G14(u:0.54)` |
| `SP7_open_left_curve` | `open_left`, `four_standalone` | `G17(n:1.00)`, `G04(o:0.88)`, `G19(d:0.38)` |
| `SP8_tall_vertical_minim` | `gallows_1leg_score`, `minim_vert_score` | `G18(s:1.00)`, `G07(b:0.90)`, `G05(h:0.37)` |

### Top Featural Minimal Pairs (Shared Base Stroke + Modifier Contrast)

| Glyph Pair | Visual Cos. | HOG Cos. | NMF-8 Cos. | Clean Ctx PPMI Cos. | 4D Slot-Role Cos. | Structural Contrast |
|---|---:|---:|---:|---:|---:|---|
| **`G07(b)` — `G18(s)`** | `+0.791` | `+0.901` | `+0.947` | **`+0.738`** | **`+0.793`** | Tall vertical minim vs. footed vertical minim |
| **`G03(a)` — `G12(p)`** | `+0.747` | `+0.859` | `+0.905` | **`+0.399`** | `+0.116` | Arched double-body vs. flat crossbar bench |
| **`G08(c)` — `G20(w)`** | `+0.734` | `+0.894` | `+0.918` | **`+0.308`** | **`+0.897`** | Short slanted minim allographic pair |
| **`G15(r)` — `G20(w)`** | `+0.585` | `+0.800` | `+0.769` | **`+0.486`** | **`+0.992`** | Top-hooked short curve vs. bare slanted minim |
| **`G03(a)` — `G14(u)`** | `+0.546` | `+0.854` | `+0.860` | **`+0.332`** | **`+0.790`** | Arched double-body vs. oval-tailed arch (`+SP6`) |
| **`G07(b)` — `G17(n)`** | `+0.508` | `+0.861` | `+0.575` | **`+0.490`** | `+0.308` | Tall vertical minim vs. left-curved descender minim |
| **`G12(p)` — `G14(u)`** | `+0.433` | `+0.714` | `+0.777` | **`+0.322`** | `+0.143` | Crossbar bench vs. closed-oval base (`+SP6`) |
| **`G11(g)` — `G21(m)`** | `+0.422` | `+0.815` | `+0.773` | **`+0.488`** | `+0.264` | Open-right curved hooks (`SP1` + `SP2`) |

---

## 2. Test 1 — The Featural-Script Law (`10,000` Permutations + BH Step-Up FDR)

Every visual similarity representation was tested against clean-corpus (`35,816` words) distributional similarity matrices via **`10,000` exact glyph-label permutations** with unified Benjamini-Hochberg step-up FDR control across all `15` primary and confounder-control tests:

| Test ID | Visual Matrix vs. Distributional Matrix | `n` | Mantel `r` | Spearman `rho` | `z`-score | `p` (`10k` perms) | `BH q` | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **`T1_vis_comb_vs_ctx_ppmi`** | **Combined Visual (Topo+HOG+Dens) vs. Ctx PPMI** | `21` | **`+0.4289`** | **`+0.4115`** | **`+6.45`** | **`0.0001`** | **`0.0002`** | **PASS (`q<0.001`)** |
| `T1_vis_skel_vs_ctx_ppmi` | Full Visual+Skeleton vs. Ctx PPMI | `21` | `+0.4287` | `+0.4073` | `+6.50` | `0.0001` | `0.0002` | PASS (`q<0.001`) |
| `T1_nmf8_vs_ctx_ppmi` | Unsupervised NMF-8 Stroke Basis vs. Ctx PPMI | `21` | `+0.3771` | `+0.3535` | `+5.02` | `0.0001` | `0.0002` | PASS (`q<0.001`) |
| `T1_hog_vs_ctx_ppmi` | HOG Gradient Shape vs. Ctx PPMI | `21` | `+0.3366` | `+0.3719` | `+4.22` | `0.0001` | `0.0002` | PASS (`q<0.001`) |
| `T1_dens_vs_ctx_ppmi` | `8x8` Ink Density Prototype vs. Ctx PPMI | `21` | `+0.2183` | `+0.2334` | `+2.73` | `0.0037` | `0.0043` | PASS (`q<0.01`) |
| `T1_vis_comb_vs_ctx_prob` | Combined Visual vs. Ctx Bigram Probabilities | `21` | `+0.2284` | `+0.2248` | `+4.22` | `0.0005` | `0.0007` | PASS (`q<0.001`) |
| `T1_topo_euc_vs_slot4` | Topological z-Euc vs. 4D Slot-Role Distribution | `21` | `+0.3488` | `+0.3402` | `+3.56` | `0.0010` | `0.0014` | PASS (`q<0.01`) |
| `T1_vis_comb_vs_slot4` | Combined Visual vs. 4D Slot-Role Distribution | `21` | `+0.1008` | `+0.1121` | `+1.57` | `0.0716` | `0.0767` | NS |
| `T1_vis_comb_vs_raw_pos` | Combined Visual vs. Raw Word-Edge Position | `21` | `+0.0754` | `+0.0852` | `+1.33` | `0.0986` | `0.0986` | NS |
| **`C1_tall_stratified_ctx_ppmi`** | **Ctrl 1: Tall-Stratified Perm (within Tall & Non-Tall)** | `21` | **`+0.4289`** | **`+0.4115`** | **`+6.54`** | **`0.0001`** | **`0.0002`** | **PASS (`q<0.001`)** |
| **`C2_nontall_15_ctx_ppmi`** | **Ctrl 2: `15` Non-Tall Glyphs Only (Ctx PPMI)** | `15` | **`+0.4579`** | **`+0.4565`** | **`+4.68`** | **`0.0001`** | **`0.0002`** | **PASS (`q<0.001`)** |
| **`C3_highfreq_16_ctx_ppmi`** | **Ctrl 3a: High-Freq Core Glyphs (`count >= 2500`)** | `16` | **`+0.3457`** | **`+0.3618`** | **`+3.83`** | **`0.0002`** | **`0.0003`** | **PASS (`q<0.001`)** |
| **`C3_nontall_core_11_ctx_ppmi`** | **Ctrl 3b: Non-Tall High-Freq Core (`n = 11`)** | `11` | **`+0.3607`** | **`+0.3766`** | **`+2.67`** | **`0.0035`** | **`0.0043`** | **PASS (`q<0.01`)** |
| **`C4_ocr_hiQ75_ctx_ppmi`** | **Ctrl 4a: Crisp Top-Quartile Words (`Q75` Score)** | `21` | **`+0.4148`** | **`+0.4182`** | **`+6.20`** | **`0.0001`** | **`0.0002`** | **PASS (`q<0.001`)** |
| `C4_ocr_loQ25_ctx_ppmi` | Ctrl 4b: Noisy Bottom-Quartile Words (`Q25` Score) | `21` | `+0.3192` | `+0.2509` | `+4.71` | `0.0002` | `0.0003` | Lower than Q75 |

**Why this rules out every major confounder**:
1. **No parser circularity**: Permuting strictly within `tall_set` and within `non_tall` (`C1`) leaves `z = +6.54`, `q = 0.0002`, and restricting solely to the `15` non-tall glyphs (`C2`) actually **increases** the correlation to `r = +0.4579` (`rho = +0.4565`, `q = 0.0002`).
2. **No rare-allograph artifact**: Dropping all low-frequency glyphs (`count < 2,500`) and all tall glyphs leaves `11` high-frequency non-tall core glyphs (`C3b`), which still show `r = +0.3607` (`rho = +0.3766`, `q = 0.0043`).
3. **No OCR/Viterbi confusion artifact**: If visually similar glyphs shared contexts merely because the Phase 3 segmenter confused them on degraded ink, the correlation would be stronger in low-confidence words (`Q25`) and weaker in high-confidence crisp words (`Q75`). The exact opposite holds: **`Q75` (`r = +0.4148`, `rho = +0.4182`) strongly beats `Q25` (`r = +0.3192`, `rho = +0.2509`)**!

---

## 3. Test 2 — Do the `438` Boolean Rules Collapse Into `< 25` Stroke-Level Laws? (`5,000` Random Partitions + BH FDR)

We reproduced all **`438`** verified Phase 4 Boolean exclusions from [`data/v4/formal_logic.json`](file:///Users/sebastienbernard/manuscrpipt/data/v4/formal_logic.json) (`1,931` eligible tested, `438` verified, `273` unique forbidden cells; consisting of `160` single-glyph rules and `278` rules involving 2-character `Medial_Nucleus_Slot` values) and confirmed near-exact invariance on the de-contaminated `35,816`-word corpus (`1,932` eligible, `439` verified, identical **`273`** unique forbidden cells).

Baseline Minimum Description Length (MDL) to encode all `438` glyph-slot rules directly is **`5,413.19` bits**. We evaluated exact clean-corpus rule collapse onto hierarchical visual stroke-family partitions (`K_base = 8..12`) and onto binary NMF-8 stroke-primitive laws (`Slot_A has SP_i => Slot_B lacks SP_j`), each calibrated against **`5,000` random equal-sized glyph partitions** (`26` unified BH FDR tests):

| Visual Partition | Sizes | Clean `>=99%` Cov. (Null Mean +/- SD) | `z` / `BH q` | MDL Bits Saved (%) (Null Mean) | `z` / `BH q` | Top-24 (`<25` Laws) Cov. (%) (Null) | `BH q` | Single-Glyph `160` Cov. (Null) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`K_base = 8`** | `[4,4,3,3,2,2,2,1]` | `165` (`117.0 +/- 39.8`) | `+1.21` / `0.715` | `636.3b` (`11.8%`) (`511.0b`) | `+0.63` / `0.715` | **`55` (`12.6%`)** (`53.2`) | `0.715` | `17` (`21.4`) |
| **`K_base = 9`** | `[4,4,3,2,2,2,2,1,1]` | `187` (`142.4 +/- 44.1`) | `+1.01` / `0.715` | `536.6b` (`9.9%`) (`539.4b`) | `-0.01` / `0.715` | **`52` (`11.9%`)** (`54.2`) | `0.715` | `26` (`29.0`) |
| **`K_base = 10`** | `[4,4,3,2,2,2,1,1,1,1]` | `207` (`159.0 +/- 48.7`) | `+0.99` / `0.715` | `566.3b` (`10.5%`) (`532.2b`) | `+0.18` / `0.715` | **`52` (`11.9%`)** (`54.1`) | `0.715` | `35` (`35.3`) |
| **`K_base = 11`** | `[4,3,3,2,2,2,1,1,1,1,1]` | `226` (`189.9 +/- 50.0`) | `+0.72` / `0.715` | `573.7b` (`10.6%`) (`547.8b`) | `+0.14` / `0.715` | **`50` (`11.4%`)** (`54.1`) | `0.804` | `38` (`43.8`) |
| **`K_base = 12`** | `[3,3,3,2,2,2,1,1,1,1,1,1]` | `276` (`222.0 +/- 50.2`) | `+1.08` / `0.715` | `462.6b` (`8.5%`) (`553.2b`) | `-0.51` / `0.715` | **`48` (`11.0%`)** (`53.4`) | `0.895` | `60` (`53.4`) |
| **Binary NMF-8 Laws** | `M = 8` primitives | **`4` valid laws -> `10 / 438` (`2.28%`)** | `+0.23` / `0.715` | Null mean: `8.4 +/- 7.1` rules | — | — | — | — |

**Key `[T1]` Finding**: **`0 / 26`** collapse metrics pass `BH q < 0.05`. Fewer than `25` stroke-family laws explain at most `12.6%` (`55 / 438`) of the Boolean rules—identical to random equal-sized partitions (`53.2 / 438`). Even the `4` valid binary stroke-primitive exclusion laws (`Medial has SP8_tall_vertical_minim => Onset lacks SP8_tall_vertical_minim`, plus `3` laws forbidding `Terminal` `SP4_hook_descender` after medial oval/plume/crossbar) cover only `10 / 438` (`2.28%`, `BH q = 0.715`). Thus, the `438` slot exclusions operate at the **full modified-glyph level**, not a coarse `< 25`-rule base-stroke quotient.

---

## 4. Test 3 — Reduced Base-Stroke Skeleton Stream (`K_base = 8..13`) Cryptanalysis

Collapsing visually clustered glyphs (`K = 21 -> K_base in {8..13}`) on the de-contaminated `35,816`-word corpus (plus `K_base = 10` on the Phase 4 line-de-drifted core stream) was evaluated across `1,000` within-page shuffled nulls and held-out 80/20 folio-split (`163` train / `42` test pages, zero recto/verso overlap) multi-restart Simulated Annealing MCMC against 3 c. 1500 European reference bigram models (`L1_SCHOLASTIC_1500`, `L2_CISALPINE_1500`, `L3_UPPER_ALPINE_1500`):

| Stream | `K` | `H1` (bits) | `H2` (bits) | `H1-H2` Excess | `IC` | Sukh. V-C Excess | Cross-Word MI | L1 Held-Out Gain | L2 Held-Out Gain | L3 Held-Out Gain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *Ref: L1 Scholastic Vulgate* | `21` | `3.925` | `3.377` | `0.453` | `0.0745` | `+0.2415` | — | — | — | — |
| *Ref: L2 Cisalpine Vernacular* | `21` | `3.897` | `3.272` | `0.525` | `0.0789` | `+0.2614` | — | — | — | — |
| *Ref: L3 Upper-Alpine Deutsch* | `21` | `3.959` | `3.190` | `0.666` | `0.0813` | `+0.1249` | — | — | — | — |
| `K21_Full_Surface` (Baseline) | `21` | `4.034` | `3.358` | `0.671` | `0.0706` | `+0.1107` | `0.0589` | `-0.0417` | `-0.0792` | `+0.0734` |
| `K21_Full_Core` (De-Drifted) | `21` | `4.039` | `3.418` | `0.615` | `0.0709` | `+0.1036` | `0.0277` | `-0.0602` | `-0.1282` | `-0.1212` |
| `K13_Skeleton_Surface` | `13` | `3.430` | `2.971` | `0.457` | `0.1090` | `+0.0858` | `0.0269` | `-0.1003` | `-0.1040` | `-0.0788` |
| `K12_Skeleton_Surface` | `12` | `3.323` | `2.931` | `0.390` | `0.1148` | `+0.0873` | `0.0233` | `-0.1104` | `-0.1354` | `-0.1641` |
| `K11_Skeleton_Surface` | `11` | `3.173` | `2.868` | `0.303` | `0.1305` | `+0.0873` | `0.0205` | `-0.1395` | `-0.1259` | `-0.1275` |
| `K10_Skeleton_Surface` | `10` | `3.122` | `2.821` | `0.299` | `0.1326` | `+0.0861` | `0.0196` | `-0.1219` | `-0.1964` | `-0.1180` |
| `K09_Skeleton_Surface` | `9` | `3.008` | `2.736` | `0.270` | `0.1392` | `+0.0734` | `0.0173` | `-0.1551` | `-0.1811` | `-0.1901` |
| `K08_Skeleton_Surface` | `8` | `2.909` | `2.692` | `0.215` | `0.1442` | `+0.0723` | `0.0154` | `-0.0554` | `-0.1038` | `-0.1881` |
| `K10_Skeleton_Core` (De-Drifted) | `10` | `3.110` | `2.837` | `0.272` | `0.1358` | `+0.0621` | `0.0098` | `-0.1979` | `-0.0896` | `-0.1466` |

**Key `[T1]` Finding**:
- Every structural indicator of phonotactic organization **degrades** when stroke modifiers are stripped (`H1 - H2`: `0.671 -> 0.215` bits; Sukhotin V-C contrast: `+0.1107 -> +0.0723`; cross-word MI: `0.0589 -> 0.0154` bits; de-drifted `K10_Skeleton_Core`: `0.0098` bits).
- Held-out c. 1500 European MCMC gains are **strictly negative across all `21 / 21` Base-Stroke Skeleton tests** (`-0.1979` to `-0.0554` bits/sym; **`0 / 21`** pass the positive-gain language gate; even full-surface `K = 21`'s minor `+0.0734` bit consonant-cluster overlap with L3 collapses to `-0.1212` bits/sym once line-drift wrappers are stripped in `K21_Full_Core`).
- Stripping calligraphic stroke modifiers does **not** uncover a hidden phonetic or syllabic natural-language base layer.

---

## 5. Reproducibility & Quality Audit

- **Deterministic pipeline**: `python3 -m src.stroke_abugida_v12` (fixed seed `20261203`, atomic `.tmp` + `fsync` + `os.replace()` JSON writes).
- **Zero-warning, zero-firewall execution**: Verified via `python3 -m unittest tests.test_stroke_abugida_v12` (`9` unit tests checking `186` star-box exclusions, all `21` glyphs, `10,000`-perm Mantel + `4` confounder controls, exact BH FDR recomputation across all `5` FDR families with `max_diff <= 1e-6`, `438` rule reproduction + `5,000`-perm partition collapse, `K_base = 8..13` MCMC + `1,000`-shuffle nulls, high-res non-blank plates, and zero forbidden-term hits).
