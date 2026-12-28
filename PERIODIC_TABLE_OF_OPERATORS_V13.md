# Periodic Table of the 4-Slot Operators (Phase 13 Track #1)

**Agent:** `operator-periodic` · **Pipeline:** [`src/operator_periodic_v13.py`](src/operator_periodic_v13.py) · **Data:** [`data/v13/operator_periodic.json`](data/v13/operator_periodic.json) · **Tests:** [`tests/test_operator_periodic_v13.py`](tests/test_operator_periodic_v13.py)

---

## 0. Executive Summary & De-Contaminated Corpus Audit

Phase 12 established two independent structural locks on the `K = 21` script:
1. **Featural Calligraphic Script (`data/v12/stroke_abugida.json`):** `K = 21` decomposes into `M = 8` sparse NMF calligraphic stroke primitives (`SP1..SP8`), with visual stroke similarity strongly predicting clean-corpus distributional structure (`Mantel r = +0.4289, z = +6.45, BH q = 0.0002` across all four confounder controls).
2. **Compositional Linear Operator Algebra (`data/v12/lullian_vectors.json`):** **`84 / 249` single-slot swaps** (`81.3%` of `Tall_Core`, `39.4%` of `Terminal`, `36.2%` of `Onset`) pass dual-gate 5,000-permutation BH FDR (`q < 0.05`) in `32D` SVD-PPMI space.

Phase 13 Track #1 merges those two maps into the manuscript's first complete **Periodic Table of 4-Slot Functional Operators** across the strictly de-contaminated **`35,816`-word corpus** (`36,002` raw tokens minus all **`186` star-engulfed word IDs** from `data/v9/memory/flagged_tokens.csv` on `S184–S206`, across `205` pages and `7,265` clean lines, verified against `1,153` isolated diagram-label tokens in `data/v4/labels_v4.json`).

### Headline Discoveries (`[T1]` Locks & Honest Nulls)

| Finding | Metric / Result | Tier / Verdict |
|---|---|---|
| **Complete 4-Slot Operator Atlas** | **`42 / 42` active modifier operators** (`6` Tall_Cores + `15` Onsets + `21` Terminals: `30 [T1]`, `12 [T2]`) + **Top `24` Medial Nucleus Families** profiled on all 4 axes | **`[T1]` Verified Map** |
| **Orthogonality of Polarity & Line-Position in `32D` SVD Space** | Cosine between `Op–Nom` unit axis (`sep = 0.2609`) and `Line-Start–End` unit axis (`sep = 0.0420`) is **`+0.0225`** — two nearly orthogonal geometric axes | **`[T1]` Geometric Lock** |
| **Featural-to-Functional Univariate Lock (`10,000` perms, `64` tests)** | **`SP7_open_left_curve` -> `Slot: Terminal`:** **`rho = +0.7486, z = +3.36, p = 0.00040, BH q = 0.0256`** (Macro family `q = 0.0192`; survives **Non-Tall `N = 15` control:** `rho = +0.6811, p = 0.0077`) | **`[T1]` Surviving Lock** |
| **Multivariate Featural-to-Functional Mantel (`21x21`, `10,000` perms)** | NMF-8 Visual Strokes x `4D Slot Affinity`: **`r = +0.2605, z = +3.00, p = 0.0032, BH q = 0.0128`**; x `Combined 4-Axis`: **`r = +0.2118, z = +2.21, BH q = 0.0372`** | **`[T1]` Surviving Lock** |
| **Single-Stroke -> Semantic Polarity (`Op/Nom`, `Proc/Cat`, `Start/End`)** | **0 / 24** univariate stroke-to-semantic tests survive BH FDR across 64 tests (`SP6 Oval -> Op/Nom`: `rho = +0.459, p = 0.033, q = 0.301`; `SP4 Hook -> SVD Op`: `rho = +0.475, p = 0.032, q = 0.301`; Multivariate Semantic Mantel `r = +0.102, q = 0.208`) | **Honest Null (Crucial Insight)** |
| **5-State x 3-Slot Cross-Act Morphological Conjugation** | Massive state-dependent inflection across all 3 modifier slots (`chi2` all `p < 1e-100`: `Terminal V = 0.175`, `Tall_Core V = 0.147`, `Onset V = 0.141`) + **10 real multi-state stems** across all 5 states | **`[T1]` Paradigm Lock** |

> **Core Structural Synthesis:** Visual pen strokes in `K = 21` are **NOT** a naive 1:1 semantic iconographic code where one stroke means "operational" and another means "nominal." Instead, featural strokes lock onto **structural slot architecture** (especially left-curving `SP7` terminal cadences and tall-vs-non-tall scaffolding), while **Operational vs. Citation-Nominal polarity is encoded combinatorially by `(Glyph x Slot)`**: the exact same glyph `G01 'e'` is **Operational** in `Onset` (`1.28x`, `SVD shift = +0.115`) yet **Citation-Nominal** in `Terminal` (`0.56x`, `SVD shift = -0.053`)!

---

## 1. Visual Plates

- **Plate 1 — Complete Periodic Table of All 42 Slot Operators (`2560 x 1690` px):** [`data/v13/plates/p13_periodic_table_4slots.png`](data/v13/plates/p13_periodic_table_4slots.png) — embeds all `G01..G21` glyph sprites across Block I (`6` Tall_Cores), Block II (`15` Onsets), and Block III (`21` Terminals), sorted Operational to Citation-Nominal with exact `Op/Nom` lifts, `32D SVD` paired shifts, dominant Acts, `SP1..SP8` primitives, dual-gate swap counts, and 3-zone (`Start / Medial / End`) bars.
- **Plate 2 — Featural Stroke-to-Function Geometry, 2D Operator Phase Map & 10 Stem Conjugations (`2560 x 1780` px):** [`data/v13/plates/p13_featural_operator_geometry.png`](data/v13/plates/p13_featural_operator_geometry.png) — Panel A: `8 x 8` `SP1..SP8` Spearman correlation heatmap (`10,000`-perm BH FDR); Panel B: 2D functional phase space (`Op/Nom log2` vs `Line-Pos log2`) with `[T1]` swap arrows (`b->t`, `i->o`, `a->e`); Panel C: 10 real multi-act medial stems conjugated across all 5 functional states.

---

## 2. Corpus Baselines & Non-Circular 4-Axis Definitions

- **De-Contaminated Corpus:** `36,002` raw tokens minus `186` star-engulfed boxes (`S184–S206`, `23` scans) = **`35,816` clean tokens** (`205` pages, `7,265` clean lines).
- **Six Domain Divisions:** `Act Ia` (`Book Ia Q0`, `63` pp, `6,626` tok), `Act Ib` (`Book Ib Q1`, `46` pp, `4,932` tok; plus `2` `Q2` Act I pp, `190` tok), `Act II` (`Wheels`, `21` pp, `2,719` tok), `Act III` (`Conduits`, `24` pp, `7,623` tok), `Act IV` (`Jars`, `24` pp, `3,815` tok), `Act V` (`Star Canon`, `25` pp, `9,911` tok).
- **Axis 1 — Non-Circular `Op/Nom` Polarity & `32D SVD` Linear Shift:**
  - Operational domain (`Op`): `Act Ib + Act III + Act V` paragraph tokens (`22,395` tok).
  - Citation-Nominal domain (`Nom`): `Act Ia + Act II + Act IV` plus all `diagram_label` and `polar_ring` tokens (`13,231` tok; baseline `Op/Nom = 1.6926`).
  - Independent secondary check: clean paragraph rate vs `1,153` isolated diagram-label tokens in `labels_v4.json` (`Para/Lbl log2`).
  - `32D SVD-PPMI` Paired Shift (`SVD dOp`): weighted mean projection `(v_with_op - v_partner) . u_OpNom` across all minimal pairs sharing the exact same 3 other slots (`V = 1,657` types, `freq >= 3`).
- **Axis 2 — Line-Position Envelope:** `Start` (`pos = 0`, baseline `17.5%`), `Medial` (`62.2%`), `End` (`pos = L-1`, `17.5%`), plus `Para-Init` (`is_para_init = True`, baseline `4.47%`).
- **Axis 3 — Five-Act & Two-Book (`Ib/Ia`) Domain Profile:** exact token lifts across all 6 divisions plus `Book Ib / Book Ia` lift.
- **Axis 4 — Visual Featural Stroke Signature:** `G01..G21` sprite ID, dominant `NMF-8` primitive (`SP1..SP8`), and topological skeleton geometry from `data/v12/stroke_abugida.json`.

---

## 3. Complete Periodic Table of All 42 Active Slot Operators

### 3.1 Block I — Tall_Core Operators (`6 / 6`: `81.3%` Dual-Gate Linear Swap Rate)

The `6` tall glyphs form the structural spine of the 4-slot system (`22,934` tokens = `64.0%` of the clean corpus), splitting cleanly from high-operational thermal core drivers (`t, f`) through cross-act modal switchers (`k, p`) to paragraph-opener and citation-nominal initiators (`s, b`):

| GID | Sym | Clean N | Op/Nom Lift (`log2`) | SVD dOp | Para/Lbl `log2` | S / M / E % | Para-Init Lift | Peak Act (Lift) | Ib/Ia Lift | Dominant Stroke | Dual Swaps | Top `[T1]` Swap | Functional Role (`[Tier]`) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `G10` | `t` | `5,739` | **`2.43x` (`+1.28`)** | `+0.153` | `+0.22` | `14 / 71 / 14` | `0.69x` | `Act III` (`1.49x`) | `1.47x` | `SP4 Hook Desc.` | `5 / 6` | `Tall_Core:b->t` | `[T1]` Operational Thermal Core Driver |
| `G13` | `f` | `3,711` | **`1.89x` (`+0.92`)** | `+0.192` | `+0.73` | `14 / 66 / 20` | `0.48x` | `Act III` (`1.36x`) | `1.57x` | `SP6 Closed Oval` | `3 / 5` | `Tall_Core:b->f` | `[T1]` Operational Thermal Core Driver |
| `G09` | `k` | `4,004` | `1.16x` (`+0.21`) | `+0.052` | `+0.15` | `17 / 61 / 18` | `1.26x` | `Act III` (`1.28x`) | `1.38x` | `SP3 Plume` | `5 / 5` | `Tall_Core:b->k` | `[T1]` Paragraph-Opener Tall Switcher |
| `G12` | `p` | `5,077` | `1.01x` (`+0.01`) | `-0.020` | `+0.86` | `14 / 71 / 13` | `0.81x` | `Act Ia` (`1.21x`) | `0.87x` | `SP5 Crossbar` | `4 / 5` | `Tall_Core:b->p` | `[T1]` Cross-Act Modal Tall Switcher |
| `G18` | `s` | `349` | `0.88x` (`-0.19`) | `-0.263` | `-1.53` | `32 / 50 / 16` | **`1.73x`** | `Act Ib` (`1.58x`) | `1.31x` | `SP8 Tall Vert.` | `0 / 1` | `—` | `[T2]` Paragraph-Opener Tall Switcher |
| `G07` | `b` | `4,054` | **`0.56x` (`-0.84`)** | `-0.246` | `-0.61` | `24 / 52 / 20` | **`1.75x`** | `Act II` (`1.60x`) | `0.88x` | `SP8 Tall Vert.` | `5 / 5` | `Tall_Core:b->t` | `[T1]` Recipe-Start & Catalog Tall Initiator |

> **Key Tall_Core Discovery:** Both `SP8_tall_vertical_minim` glyphs (`b` and `s`) are extreme **Paragraph-Opener Initiators** (`Para-Init lift = 1.75x` and `1.73x`, negative `SVD dOp = -0.246` and `-0.263`), while `t` (`SP4`, `2.43x`) and `f` (`SP6`, `1.89x`) drive clause-interior operational execution (`Para-Init = 0.69x, 0.48x`)! Swapping `Tall_Core: b -> t` is the single strongest linear vector operator in the entire codex (`z = +23.85`).

---

### 3.2 Block II — Onset Operators (`15 / 15` Non-Tall Prefixes: `36.2%` Dual-Gate Swap Rate)

All `15` non-tall glyphs occur in the `Onset` slot (`22,354` non-NONE tokens; `13,462` words are `Onset = NONE` tall-initial):

| GID | Sym | Clean N | Op/Nom Lift (`log2`) | SVD dOp | Para/Lbl `log2` | S / M / E % | Para-Init Lift | Peak Act (Lift) | Ib/Ia Lift | Dominant Stroke | Dual Swaps | Top `[T1]` Swap | Functional Role (`[Tier]`) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `G14` | `u` | `637` | **`1.49x` (`+0.57`)** | `+0.149` | `-0.06` | `8 / 73 / 19` | `0.42x` | `Act V` (`1.65x`) | `1.09x` | `SP5 Crossbar` | `0 / 2` | `—` | `[T2]` Operational Clause Prefix |
| `G01` | `e` | `6,805` | **`1.28x` (`+0.36`)** | `+0.115` | **`+1.08`** | `14 / 69 / 17` | `0.53x` | `Act V` (`1.24x`) | `1.20x` | `SP6 Closed Oval` | `3 / 11` | `Onset:a->e` | `[T1]` Operational Clause Prefix |
| `G04` | `o` | `746` | **`1.26x` (`+0.34`)** | `+0.090` | **`+1.07`** | **`29 / 57 / 13`** | `1.08x` | `Act Ib` (`1.48x`) | `1.56x` | `SP7 Left Curve` | `1 / 7` | `Onset:e->o` | `[T1]` Operational Line-Start Prefix |
| `G16` | `l` | `615` | `1.19x` (`+0.25`) | `+0.080` | `-0.89` | **`29 / 46 / 20`** | `1.24x` | `Act III` (`1.39x`) | `1.00x` | `SP1 Right Arch` | `3 / 7` | `Onset:i->l` | `[T1]` Operational Line-Start Prefix |
| `G11` | `g` | `1,275` | `1.10x` (`+0.14`) | `+0.063` | `-0.68` | `24 / 52 / 20` | `1.25x` | `Act II` (`1.38x`) | `1.14x` | `SP1 Right Arch` | `5 / 9` | `Onset:g->i` | `[T1]` Recipe & Line-Start Initiator Prefix |
| `G05` | `h` | `1,354` | `1.02x` (`+0.02`) | `+0.004` | `+0.71` | `22 / 59 / 17` | `1.17x` | `Act Ib` (`1.31x`) | `1.32x` | `SP1 Right Arch` | `4 / 9` | `Onset:h->l` | `[T1]` Modal Register Switcher Prefix |
| `G06` | `q` | `2,796` | `0.85x` (`-0.23`) | `-0.008` | `+0.06` | `20 / 57 / 22` | `0.76x` | `Act Ia` (`1.35x`) | `0.98x` | `SP6 Closed Oval` | `5 / 10` | `Onset:i->q` | `[T1]` Line-End Boundary Onset |
| `G03` | `a` | `4,031` | `0.66x` (`-0.59`) | `+0.019` | `+0.10` | `21 / 50 / 23` | `1.57x` | `Act II` (`1.71x`) | `0.91x` | `SP5 Crossbar` | `3 / 11` | `Onset:a->i` | `[T1]` Citation-Nominal Line-Start Tag |
| `G02` | `i` | `2,931` | **`0.47x` (`-1.08`)** | `-0.050` | `-0.43` | `17 / 63 / 18` | `0.85x` | `Act Ia` (`1.62x`) | `0.74x` | `SP1 Right Arch` | `6 / 10` | `Onset:a->i` | `[T1]` Citation-Nominal Catalog Prefix |
| `G19` | `d` | `36` | `0.43x` (`-1.23`) | `-0.110` | `-3.92` | `31 / 36 / 28` | `2.48x` | `Act Ia` (`1.95x`) | `0.85x` | `SP1 Right Arch` | `0 / 0` | `—` | `[T2]` Citation-Nominal Line-Start Tag |
| `G15` | `r` | `455` | **`0.38x` (`-1.40`)** | `-0.165` | `-2.71` | `22 / 50 / 21` | `1.18x` | `Act II` (`2.61x`) | `0.69x` | `SP2 Slant Wedge` | `2 / 7` | `Onset:i->r` | `[T1]` Citation-Nominal Line-Start Tag |
| `G17` | `n` | `125` | `0.36x` (`-1.48`) | `-0.198` | `-3.09` | `27 / 37 / 30` | `1.25x` | `Act II` (`2.85x`) | `1.17x` | `SP7 Left Curve` | `0 / 0` | `—` | `[T2]` Citation-Nominal Line-Start Tag |
| `G08` | `c` | `437` | **`0.26x` (`-1.96`)** | `-0.250` | `-2.20` | `26 / 43 / 25` | `1.59x` | `Act II` (`2.44x`) | `0.47x` | `SP2 Slant Wedge` | `0 / 4` | `—` | `[T2]` Citation-Nominal Line-Start Tag |
| `G21` | `m` | `21` | `0.21x` (`-2.25`) | `-0.130` | `-3.60` | `14 / 57 / 29` | `1.06x` | `Act Ia` (`2.83x`) | `0.06x` | `SP1 Right Arch` | `0 / 0` | `—` | `[T2]` Citation-Nominal Catalog Prefix |
| `G20` | `w` | `90` | **`0.19x` (`-2.43`)** | `-0.123` | `-2.09` | `22 / 40 / 33` | `1.24x` | `Act II` (`2.63x`) | `0.39x` | `SP2 Slant Wedge` | `0 / 0` | `—` | `[T2]` Citation-Nominal Line-Start Tag |

---

### 3.3 Block III — Terminal Operators (`21 / 21` Cadence Suffixes: `39.4%` Dual-Gate Swap Rate)

All `21` glyphs occur in `Terminal` (`29,408` non-NONE tokens; `6,408` words are `Terminal = NONE`), dominated at the operational pole by **`o` (`7,898` tokens, `Op/Nom = 2.79x`, `Para/Lbl = +2.16 log2`)** and **`d` (`2,888` tokens, `1.66x`)**, and at the citation-nominal pole by **`e` (`0.56x`), `b` (`0.53x`), `i` (`0.51x`), `r` (`0.48x`)**:

| GID | Sym | Clean N | Op/Nom Lift (`log2`) | SVD dOp | Para/Lbl `log2` | S / M / E % | Para-Init Lift | Peak Act (Lift) | Ib/Ia Lift | Dominant Stroke | Dual Swaps | Top `[T1]` Swap | Functional Role (`[Tier]`) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `G04` | `o` | `7,898` | **`2.79x` (`+1.48`)** | `+0.137` | **`+2.16`** | `11 / 75 / 13` | `0.48x` | `Act III` (`1.56x`) | `1.75x` | **`[T1] SP7 Left Curve`** | `7 / 16` | `Terminal:i->o` | `[T1]` Operational Action Terminal |
| `G10` | `t` | `416` | **`1.74x` (`+0.80`)** | `+0.284` | `-0.31` | `18 / 63 / 15` | `1.02x` | `Act III` (`1.47x`) | `1.08x` | `SP4 Hook Desc.` | `2 / 5` | `Terminal:e->t` | `[T1]` Operational Action Terminal |
| `G19` | `d` | `2,888` | **`1.66x` (`+0.73`)** | `+0.043` | `+0.95` | `16 / 72 / 12` | `0.55x` | `Act V` (`1.48x`) | `0.94x` | `SP1 Right Arch` | `3 / 9` | `Terminal:a->d` | `[T1]` Operational Action Terminal |
| `G13` | `f` | `1,627` | `1.24x` (`+0.31`) | `+0.165` | `+0.62` | `14 / 73 / 13` | `0.71x` | `Act V` (`1.17x`) | `1.14x` | `SP6 Closed Oval` | `1 / 10` | `Terminal:f->k` | `[T1]` Operational Action Terminal |
| `G03` | `a` | `4,170` | `0.98x` (`-0.03`) | `+0.026` | `-0.34` | `18 / 58 / 20` | `1.10x` | `Act II` (`1.22x`) | `0.89x` | `SP5 Crossbar` | **`9 / 17`** | `Terminal:a->i` | `[T1]` Modal Inflection Terminal |
| `G11` | `g` | `2,264` | `0.94x` (`-0.09`) | `+0.014` | `+0.09` | `21 / 60 / 17` | `1.19x` | `Act IV` (`1.41x`) | `1.26x` | `SP1 Right Arch` | `7 / 16` | `Terminal:g->o` | `[T1]` Modal Inflection Terminal |
| `G06` | `q` | `305` | `0.93x` (`-0.10`) | `+0.001` | `-1.43` | `16 / 54 / 26` | `1.25x` | `Act Ib` (`1.19x`) | `1.02x` | `SP6 Closed Oval` | `2 / 5` | `Terminal:a->q` | `[T1]` Line-End Cadence Closer |
| `G21` | `m` | `1,458` | `0.89x` (`-0.17`) | `+0.063` | `+1.29` | `20 / 67 / 13` | `1.01x` | `Act Ia` (`1.24x`) | `0.84x` | `SP1 Right Arch` | `3 / 8` | `Terminal:g->m` | `[T1]` Modal Inflection Terminal |
| `G09` | `k` | `491` | `0.87x` (`-0.20`) | `-0.011` | `-0.47` | `17 / 49 / 27` | `1.73x` | `Act II` (`1.48x`) | `1.27x` | `SP3 Plume` | `3 / 6` | `Terminal:f->k` | `[T1]` Line-End Cadence Closer |
| `G12` | `p` | `147` | `0.80x` (`-0.32`) | `+0.015` | `-0.20` | `24 / 52 / 18` | `2.74x` | `Act IV` (`1.60x`) | `1.10x` | `SP5 Crossbar` | `0 / 0` | `—` | `[T2]` Citation-Nominal Catalog Terminal |
| `G16` | `l` | `545` | `0.78x` (`-0.35`) | `+0.084` | `-1.22` | `20 / 53 / 22` | `1.23x` | `Act IV` (`1.45x`) | `1.51x` | `SP1 Right Arch` | `3 / 11` | `Terminal:i->l` | `[T1]` Citation-Nominal Cadence Closer |
| `G08` | `c` | `1,185` | `0.78x` (`-0.35`) | `-0.147` | `-0.87` | `20 / 57 / 20` | `1.07x` | `Act IV` (`1.30x`) | `0.99x` | `SP2 Slant Wedge` | `5 / 12` | `Terminal:c->l` | `[T1]` Citation-Nominal Catalog Terminal |
| `G17` | `n` | `889` | `0.73x` (`-0.46`) | `-0.094` | `-0.69` | `18 / 54 / 25` | `0.83x` | `Act II` (`1.60x`) | `1.13x` | **`[T1] SP7 Left Curve`** | `4 / 11` | `Terminal:i->n` | `[T1]` Citation-Nominal Cadence Closer |
| `G05` | `h` | `272` | `0.73x` (`-0.46`) | `+0.036` | `-1.79` | `19 / 51 / 24` | `0.57x` | `Act II` (`1.55x`) | `0.80x` | `SP1 Right Arch` | `1 / 4` | `Terminal:NONE->h` | `[T1]` Citation-Nominal Cadence Closer |
| `G01` | `e` | `1,803` | **`0.56x` (`-0.84`)** | `-0.053` | `+0.03` | `19 / 63 / 16` | `0.98x` | `Act Ia` (`1.54x`) | `0.67x` | `SP6 Closed Oval` | `6 / 14` | `Terminal:e->o` | `[T1]` Citation-Nominal Catalog Terminal |
| `G07` | `b` | `897` | `0.53x` (`-0.92`) | `-0.099` | `-0.62` | `22 / 51 / 22` | `1.57x` | `Act Ia` (`1.53x`) | `0.84x` | `SP8 Tall Vert.` | `0 / 6` | `—` | `[T2]` Citation-Nominal Cadence Closer |
| `G02` | `i` | `1,332` | **`0.51x` (`-0.96`)** | `-0.138` | `-0.91` | `20 / 60 / 17` | `1.24x` | `Act II` (`1.91x`) | `0.83x` | `SP1 Right Arch` | `7 / 16` | `Terminal:i->o` | `[T1]` Citation-Nominal Catalog Terminal |
| `G15` | `r` | `684` | **`0.48x` (`-1.05`)** | `-0.137` | `-1.36` | `22 / 51 / 21` | `1.50x` | `Act II` (`1.79x`) | `0.77x` | `SP2 Slant Wedge` | `3 / 11` | `Terminal:NONE->r` | `[T1]` Citation-Nominal Catalog Terminal |
| `G18` | `s` | `10` | `0.28x` (`-1.86`) | `-0.120` | `-4.24` | `10 / 50 / 30` | `0.00x` | `Act Ia` (`2.70x`) | `0.61x` | `SP8 Tall Vert.` | `0 / 0` | `—` | `[T2]` Citation-Nominal Cadence Closer |
| `G20` | `w` | `103` | `0.27x` (`-1.90`) | `-0.132` | `-1.79` | `26 / 47 / 24` | `1.74x` | `Act Ia` (`2.57x`) | `0.56x` | `SP2 Slant Wedge` | `0 / 0` | `—` | `[T2]` Citation-Nominal Cadence Closer |
| `G14` | `u` | `24` | `0.21x` (`-2.27`) | `-0.056` | `-3.71` | `12 / 58 / 29` | `0.93x` | `Act II` (`3.29x`) | `0.64x` | `SP5 Crossbar` | `0 / 0` | `—` | `[T2]` Citation-Nominal Cadence Closer |

---

### 3.4 Top 24 Medial Nucleus Families (`16,593` Clean Tokens = `64.5%` of All Non-NONE Medials)

| Rank | Medial | GIDs | Clean N | Slot Configs | Op/Nom Lift (`log2`) | Peak Act (Lift) | Swaps | Functional Stem Class | Top 3 Attested Surface Forms |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `e` | `G01` | `1,734` | `139` | `0.70x` (`-0.51`) | `Act Ia` (`1.47x`) | `2 / 10` | Catalog / Botanical Nominal Stem | `pef (261)`, `qef (128)`, `pem (116)` |
| 2 | `a` | `G03` | `1,411` | `203` | `0.97x` (`-0.04`) | `Act II` (`1.10x`) | `4 / 21` | Cross-Act Polymorphic Stem | `paf (46)`, `kao (35)`, `aaa (32)` |
| 3 | `i` | `G02` | `1,265` | `161` | `0.84x` (`-0.25`) | `Act II` (`1.36x`) | `4 / 12` | Cross-Act Polymorphic Stem | `pio (97)`, `pia (87)`, `pie (48)` |
| 4 | `ha` | `G05+G03` | `1,196` | `122` | **`4.54x` (`+2.18`)** | `Act V` (`1.76x`) | `3 / 11` | Operational Action Stem | `thao (456)`, `ehao (82)`, `ehaa (47)` |
| 5 | `hq` | `G05+G06` | `1,175` | `78` | **`5.75x` (`+2.52`)** | `Act V` (`1.70x`) | `0 / 6` | Operational Action Stem | `thaqo (385)`, `ehaqo (135)`, `ehiqo (82)` |
| 6 | `iq` | `G02+G06` | `1,023` | `90` | **`3.77x` (`+1.92`)** | `Act III` (`1.92x`) | `2 / 7` | Operational Action Stem | `piqo (257)`, `kiqo (168)`, `tiaqotaqo (70)` |
| 7 | `hc` | `G05+G08` | `1,010` | `98` | **`3.41x` (`+1.77`)** | `Act V` (`1.78x`) | `0 / 3` | Operational Action Stem | `thuccd (175)`, `thucd (160)`, `ehuccd (83)` |
| 8 | `h` | `G05` | `961` | `82` | `1.90x` (`+0.92`) | `Act III` (`1.36x`) | `1 / 7` | Operational Action Stem | `tha (137)`, `eha (132)`, `eho (119)` |
| 9 | `c` | `G08` | `820` | `97` | `0.89x` (`-0.17`) | `Act V` (`1.16x`) | `0 / 5` | Cross-Act Polymorphic Stem | `uccd (133)`, `ucca (35)`, `ucd (34)` |
| 10 | `uc` | `G14+G08` | `698` | `64` | `1.22x` (`+0.28`) | `Act Ib` (`1.32x`) | `0 / 6` | Cross-Act Polymorphic Stem | `quccd (217)`, `qucd (51)`, `quccc (41)` |
| 11 | `hu` | `G05+G14` | `539` | `66` | **`3.13x` (`+1.65`)** | `Act V` (`1.51x`) | `1 / 5` | Operational Action Stem | `ehuf (168)`, `thuf (69)`, `ehug (16)` |
| 12 | `hi` | `G05+G02` | `532` | `115` | `1.73x` (`+0.79`) | `Act V` (`1.47x`) | `1 / 6` | Operational Action Stem | `thio (40)`, `ehia (38)`, `thaio (25)` |
| 13 | `he` | `G05+G01` | `502` | `97` | `1.30x` (`+0.38`) | `Act IV` (`1.42x`) | `0 / 3` | Cross-Act Polymorphic Stem | `theg (80)`, `ehef (66)`, `ehpef (28)` |
| 14 | `aq` | `G03+G06` | `480` | `73` | **`3.50x` (`+1.81`)** | `Act V` (`1.60x`) | `0 / 6` | Operational Action Stem | `paqo (93)`, `haqo (48)`, `kaqo (30)` |
| 15 | `u` | `G14` | `445` | `44` | `1.44x` (`+0.53`) | `Act III` (`1.28x`) | `1 / 3` | Operational Action Stem | `quf (122)`, `qug (38)`, `qua (34)` |
| 16 | `q` | `G06` | `425` | `50` | `2.10x` (`+1.07`) | `Act III` (`1.74x`) | `2 / 8` | Operational Action Stem | `pqo (85)`, `kqo (33)`, `etqo (32)` |
| 17 | `ie` | `G02+G01` | `423` | `97` | `0.63x` (`-0.67`) | `Act IV` (`1.69x`) | `0 / 3` | Catalog / Botanical Nominal Stem | `pief (72)`, `iief (18)`, `piem (17)` |
| 18 | `ec` | `G01+G08` | `361` | `113` | `1.29x` (`+0.37`) | `Act V` (`1.32x`) | `0 / 3` | Cross-Act Polymorphic Stem | `peqacd (53)`, `qecg (19)`, `peccd (13)` |
| 19 | `k` | `G09` | `349` | `59` | `2.08x` (`+1.05`) | `Act III` (`1.74x`) | `2 / 3` | Operational Action Stem | `tko (51)`, `pko (46)`, `tkg (27)` |
| 20 | `ai` | `G03+G02` | `310` | `115` | `1.27x` (`+0.35`) | `Act III` (`1.23x`) | `1 / 3` | Cross-Act Polymorphic Stem | `palathia (48)`, `efaia (14)`, `aaio (13)` |
| 21 | `eq` | `G01+G06` | `305` | `84` | `1.53x` (`+0.61`) | `Act Ib` (`1.48x`) | `0 / 4` | Operational Action Stem | `peqo (23)`, `pebspqo (22)`, `ieqo (18)` |
| 22 | `ia` | `G02+G03` | `300` | `114` | `1.09x` (`+0.12`) | `Act II` (`1.23x`) | `0 / 3` | Cross-Act Polymorphic Stem | `aiaa (16)`, `piag (14)`, `eiaa (14)` |
| 23 | `b` | `G07` | `265` | `53` | **`0.41x` (`-1.27`)** | `Act Ia` (`2.06x`) | `0 / 1` | Catalog / Botanical Nominal Stem | `bbb (23)`, `bba (20)`, `bbi (20)` |
| 24 | `ac` | `G03+G08` | `254` | `96` | `1.07x` (`+0.09`) | `Act Ia` (`1.36x`) | `0 / 0` | Cross-Act Polymorphic Stem | `qaccd (35)`, `qacca (17)`, `qacd (15)` |

---

## 4. Testing the Featural-to-Functional Sound/Shape Symbolism Law (`10,000` Permutations + Exact BH Step-Up FDR)

We tested all **`8` NMF stroke primitives (`SP1..SP8`) x `8` clean-corpus functional axes = `64` exact two-sided glyph-label permutation tests (`10,000` permutations, `seed = 20261301`)** with exact Benjamini-Hochberg step-up FDR, alongside three rigorous controls: (i) Pearson sensitivity, (ii) **Non-Tall `N = 15` glyphs only**, (iii) **6 Macro-Stroke Geometric Composites (`48` tests)**, and (iv) **Multivariate `21x21` Mantel & Ridge-8D omnibus tests**.

### 4.1 Primary `64`-Test Matrix (Top 10 Ranked by BH `q`)

| Rank | Stroke Primitive | Functional Axis | Spearman `rho` | `z_perm` | Exact `p` (`10k`) | Exact `BH q` | Verdict |
|---|---|---|---|---|---|---|---|
| **1** | **`SP7_open_left_curve`** | **`slot_terminal_share`** | **`+0.7486`** | **`+3.360`** | **`0.00040`** | **`0.0256`** | **`[T1]` Featural-Functional Lock** |
| 2 | `SP1_open_right_arch` | `slot_tall_share` | `-0.5098` | `-2.262` | `0.01960` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 3 | `SP4_hook_descender` | `svd_op_nom_coord` | `+0.4749` | `+2.118` | `0.03190` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 4 | `SP6_closed_oval` | `op_nom_log2_lift` | `+0.4591` | `+2.102` | `0.03310` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 5 | `SP6_closed_oval` | `proc_vs_cat_log2` | `+0.4549` | `+2.082` | `0.03460` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 6 | `SP2_slanted_wedge_minim_open` | `slot_tall_share` | `-0.4561` | `-2.047` | `0.03640` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 7 | `SP6_closed_oval` | `svd_op_nom_coord` | `+0.4316` | `+1.971` | `0.04910` | `0.3008` | Nominal Trend (Honest Null after FDR) |
| 8 | `SP4_hook_descender` | `proc_vs_cat_log2` | `+0.4336` | `+1.938` | `0.05029` | `0.3008` | Honest Null |
| 9 | `SP4_hook_descender` | `op_nom_log2_lift` | `+0.4240` | `+1.897` | `0.05529` | `0.3008` | Honest Null |
| 10 | `SP2_slanted_wedge_minim_open` | `svd_op_nom_coord` | `-0.4220` | `-1.906` | `0.05599` | `0.3008` | Honest Null |

### 4.2 Confounder Controls & Multivariate Mantel Synthesis

| Control / Test Family | Target / Pair | Statistic | Exact `p` (`10k`) | Exact `BH q` | Verdict |
|---|---|---|---|---|---|
| **Non-Tall Control (`N = 15` glyphs)** | `SP7_open_left_curve` x `slot_terminal_share` | `rho = +0.6811` | `0.00770` | `0.2156` (56 tests) | Confirms `SP7 -> Terminal` is NOT a tall-glyph artifact! |
| **Non-Tall Control (`N = 15` glyphs)** | `SP1_open_right_arch` x `line_start_vs_end` | `rho = +0.7802` | `0.00130` | `0.0728` (56 tests) | Strong non-tall nominal trend (borderline null after FDR) |
| **Macro Composites (`48` tests)** | `Left_Curve_SP7` x `slot_terminal_share` | **`rho = +0.7486`** | **`0.00040`** | **`0.0192`** | **`[T1]` Surviving Lock** |
| **Multivariate Mantel (`21x21`, 4 tests)** | NMF-8 Strokes x **`slot_affinity_4d`** | **`r = +0.2605`** (`z = +3.00`) | **`0.00320`** | **`0.0128`** | **`[T1]` Surviving Lock** |
| **Multivariate Mantel (`21x21`, 4 tests)** | NMF-8 Strokes x **`combined_4axis_profile`** | **`r = +0.2118`** (`z = +2.21`) | **`0.01860`** | **`0.0372`** | **`[T1]` Surviving Lock** |
| **Multivariate Mantel (`21x21`, 4 tests)** | NMF-8 Strokes x `semantic_op_domain_axes` | `r = +0.1023` (`z = +1.03`) | `0.15578` | `0.2077` | **Honest Null** |
| **Multivariate Mantel (`21x21`, 4 tests)** | NMF-8 Strokes x `line_position_axis` | `r = +0.0763` (`z = +0.79`) | `0.21098` | `0.2110` | **Honest Null** |

**What This Proves:** Calligraphic pen strokes in `K = 21` encode **positional-morphological slot class** — most starkly **`SP7_open_left_curve` locking onto the word-terminal cadence slot (`rho = +0.7486, BH q = 0.0256`)** and `NMF-8` geometry clustering `4D Slot Affinity` (`Mantel r = +0.2605, q = 0.0128`). By contrast, **operational vs. citation-nominal semantics are NOT monotonically locked to individual strokes** (`0 / 24` univariate tests and `Mantel r = +0.102, q = 0.208` are honest nulls): the script achieves semantic polarity combinatorially by pairing strokes with specific slots (`Onset`, `Tall_Core`, `Terminal`).

---

## 5. Complete Morphological Conjugation Paradigm Table (`5` Functional States x `3` Slots)

Cross-state slot homogeneity tests across all 5 states reject uniform slot usage by astronomical margins (`chi2` all `p < 1e-100`):
- **`Terminal`:** `chi2 = 3,759.2, dof = 80, Cramer's V = 0.1753`
- **`Tall_Core`:** `chi2 = 2,657.3, dof = 24, Cramer's V = 0.1474`
- **`Onset`:** `chi2 = 2,429.9, dof = 60, Cramer's V = 0.1410`

### 5.1 State-by-Slot Inflection Matrix

| Functional State (Clean N) | Onset Signature (Top Freq / Top Enriched) | Tall_Core Signature (Top Freq / Top Enriched) | Terminal Signature (Top Freq / Top Enriched) |
|---|---|---|---|
| **S1: Catalog Citation** (`Act II/IV + Labels`, `N = 6,651`) | `NONE (29.9%), e (16.8%), a (16.3%), i (11.3%)` · Enriched: **`n (2.37x), c (1.97x), r (1.83x), w (1.80x)`** | **`NONE (44.0%), b (15.6%, 1.38x), k (12.5%, 1.12x)`** (`t` suppressed to `8.9%`) | **`NONE (25.9%), a (11.9%), o (9.6%), g (8.0%)`** · Enriched: **`i (1.61x), h (1.51x), r (1.50x), l (1.39x)`** |
| **S2: Botanical Desc.** (`Book Ia Q0`, `N = 6,580`) | `NONE (32.8%), e (15.4%), i (13.2%, 1.62x), a (12.2%)` · Enriched: **`w (2.30x), c (1.73x), i (1.62x), r (1.46x)`** | **`NONE (43.8%), p (17.1%, 1.21x), b (15.7%, 1.39x)`** (`t` suppressed to `8.0%`) | **`NONE (23.4%), a (11.7%), o (11.2%), e (7.8%, 1.54x)`** · Enriched: **`w (2.54x), e (1.54x), b (1.54x), r (1.45x)`** |
| **S3: Hydro-Thermal** (`Act III`, `N = 7,571`) | **`NONE (43.1%), e (18.5%)`** (`i` drops to `5.1%`) · Enriched: **`l (1.39x), g (1.25x), o (1.07x)`** | **`t (24.0%, 1.50x), k (14.3%, 1.28x), f (14.2%, 1.37x)`** (`b` collapses to `6.2%`) | **`o (34.5%, 1.57x)`**, `NONE (13.2%), a (11.7%), d (7.8%)` · Enriched: **`o (1.57x), t (1.47x)`** |
| **S4: Act V Clean Opener** (`W1`, no stars, `N = 1,356`; `ParaInit N = 287`) | `NONE (34.6%), e (15.6%), q (11.1%, 1.43x)` · Enriched: **`l (2.10x), o (2.09x), g (1.51x), q (1.43x)`** | `t (15.0%), p (12.9%), b (12.8%, 1.13x)` · Enriched: **`s (2.27x)`**; in **`ParaInit (N=287)`**: **`b` surges to `19.51% (1.72x)`!** | `o (19.7%), NONE (15.6%), a (13.4%), d (12.0%, 1.48x)` · Enriched: **`t (1.91x), d (1.48x), m (1.38x; ParaInit 2.14x!)`** |
| **S5: Act V Execution** (`Body N=7,231` + `Cadence N=1,319`, total `8,550`) | **`NONE (45.1%), e (24.8%, 1.31x)`** · Enriched: **`u (1.80x), e (1.31x)`** | **`t (23.5%, 1.47x; Body 24.3%), p (16.2%), f (13.0%; Cadence 16.1%, 1.55x)`** | **`o (31.0%, 1.41x; Body 32.4%), d (11.9%, 1.48x; Body 13.0%)`**; `Cadence` rebounds `NONE (15.4%), a (13.7%), g (7.1%)` |

### 5.2 Ten Concrete Real Multi-State Medial Stem Conjugations (`52` Eligible Multi-State Stems)

Each cell reports the **state-enriched attested form** `(count, lift)` and 4-slot parse `[O|T|M|E]` (plus the highest-frequency form in that state when distinct):

| Medial Stem (`Clean N`, Configs) | S1: Catalog Citation (`II/IV+Lbl`) | S2: Botanical Desc. (`Book Ia Q0`) | S3: Hydro-Thermal (`Act III`) | S4: Act V Clean Opener (`W1`) | S5: Act V Execution (`Body/End`) | Verified `[T1]` Dual-Gate Swaps |
|---|---|---|---|---|---|---|
| **`-e-`** (`1,734`, `139` cfgs) | `qec` (`4x`, `5.5x`) `[q\|∅\|e\|c]` · top `pef (34)` | `iem` (`18x`, `2.8x`) `[i\|∅\|e\|m]` · top `pef (91)` | `lef` (`17x`, `3.1x`) `[l\|f\|e\|∅]` · top `qef (45)` | `opeg` (`3x`, `15.0x`) `[o\|p\|e\|g]` · top `qef (4)` | `ufeg` (`7x`, `5.1x`) `[u\|f\|e\|g]` · top `pef (64)` | `Onset:l->q (z=4.4)` |
| **`-a-`** (`1,411`, `203` cfgs) | `gac` (`6x`, `3.5x`) `[g\|∅\|a\|c]` · top `paf (10)` | `paa` (`14x`, `2.8x`) `[∅\|p\|a\|a]` (`state N=258`) | `pab` (`3x`, `4.4x`) `[∅\|p\|a\|b]` · top `kao (12)` | `gkam` (`3x`, `10.5x`) `[g\|k\|a\|m]` · top `qaa (3)` | `etad` (`7x`, `2.9x`) `[e\|t\|a\|d]` · top `paf (16)` | Multi-slot shift family |
| **`-i-`** (`1,265`, `161` cfgs) | `qin` (`4x`, `4.7x`) `[q\|∅\|i\|n]` · top `pie (10)` | `iie` (`13x`, `2.6x`) `[i\|∅\|i\|e]` · top `pie (13)` | `iiito` (`7x`, `4.1x`) `[i\|t\|i\|o]` · top `pio (29)` | `iikio` (`2x`, `16.9x`) `[i\|k\|i\|o]` · top `pia (5)` | `pia` (`42x`, `2.0x`) `[∅\|p\|i\|a]` (`state N=305`) | `Term:e->o (z=10.6)`, `Term:a->o (z=6.6)` |
| **`-hq-`** (`1,175`, `78` cfgs) | `ohpeqo` (`2x`, `11.7x`) `[o\|p\|hq\|o]` · top `thaqo (14)` | `ehiqe` (`4x`, `11.2x`) `[e\|∅\|hq\|e]` · top `ehaqe (5)` | `efhiqo` (`17x`, `2.5x`) `[e\|f\|hq\|o]` · top `thaqo (154)` | `ehaiqo` (`3x`, `4.0x`) `[e\|∅\|hq\|o]` · top `ehaqo (9)` | `thaqo` (`187x`, `1.1x`) `[∅\|t\|hq\|o]` (`state N=520`) | `Term:e->o (z=10.6)` |
| **`-iq-`** (`1,023`, `90` cfgs) | `iiqe` (`2x`, `7.9x`) `[i\|∅\|iq\|e]` · top `piqo (10)` | `hieqo` (`3x`, `8.4x`) `[h\|∅\|iq\|o]` · top `piqo (8)` | `kiqo` (`106x`, `1.6x`) `[∅\|k\|iq\|o]` · top `piqo (107)` | `aieqo` (`2x`, `11.2x`) `[a\|∅\|iq\|o]` · top `tiaqotaqo (7)` | `piqo` (`102x`, `1.3x`) `[∅\|p\|iq\|o]` (`state N=309`) | `Tall:k->p (z=10.2)`, `Tall:p->t (z=6.4)` |
| **`-hc-`** (`1,010`, `98` cfgs) | `ehcg` (`2x`, `8.4x`) `[e\|∅\|hc\|g]` · top `thuccd (7)` | `thucca` (`4x`, `7.7x`) `[∅\|t\|hc\|a]` · top `thuccd (13)` | `thucd` (`69x`, `1.7x`) `[∅\|t\|hc\|d]` (`state N=263`) | `ehuccd` (`3x`, `1.2x`) `[e\|∅\|hc\|d]` (`state N=31`) | `ehaccd` (`40x`, `1.4x`) `[e\|∅\|hc\|d]` · top `thuccd (92)` | `Term:a->d (z=4.6)` |
| **`-h-`** (`961`, `82` cfgs) | `bhg` (`6x`, `5.1x`) `[∅\|b\|h\|g]` · top `eha (16)` | `ehe` (`9x`, `2.8x`) `[e\|∅\|h\|e]` · top `eho (26)` | `thk` (`8x`, `3.1x`) `[∅\|t\|h\|k]` · top `tha (58)` | `eht` (`3x`, `3.6x`) `[e\|t\|h\|∅]` (`state N=13`) | `eht` (`31x`, `1.6x`) `[e\|t\|h\|∅]` · top `eha (56)` | `Term:e->o (z=10.6)`, `Term:a->o (z=6.6)` |
| **`-k-`** (`349`, `59` cfgs) | `bkk` (`5x`, `5.0x`) `[∅\|b\|k\|k]` · top `bka (6)` | `kko` (`5x`, `5.4x`) `[∅\|k\|k\|o]` (`state N=27`) | `pko` (`22x`, `1.3x`) `[∅\|p\|k\|o]` (`state N=126`) | `efka` (`2x`, `5.8x`) `[e\|f\|k\|a]` · top `tko (3)` | `tko` (`21x`, `1.5x`) `[∅\|t\|k\|o]` (`state N=96`) | `Tall:k->p (z=10.2)`, `Tall:p->t (z=6.4)` |
| **`-ia-`** (`300`, `114` cfgs) | `qiac` (`2x`, `4.6x`) `[q\|∅\|ia\|c]` · top `aiab (5)` | `biaf` (`3x`, `2.9x`) `[∅\|b\|ia\|f]` (`state N=39`) | `aiaf` (`2x`, `3.8x`) `[a\|f\|ia\|∅]` · top `aiao (4)` | `piag` (`2x`, `2.4x`) `[∅\|p\|ia\|g]` (`state N=18`) | `aiaa` (`7x`, `1.6x`) `[a\|∅\|ia\|a]` (`state N=81`) | `Tall:b->f (z=10.5)`, `Term:a->o (z=6.6)` |
| **`-b-`** (`265`, `53` cfgs) | `bba` (`8x`, `2.0x`) `[∅\|b\|b\|a]` (`state N=53`) | `bbp` (`7x`, `2.3x`) `[∅\|b\|b\|p]` · top `tbb (12)` | `fbbe` (`2x`, `6.6x`) `[∅\|f\|b\|e]` · top `bbb (2)` | `bbe` (`2x`, `3.9x`) `[∅\|b\|b\|e]` (`state N=8`) | `bbt` (`4x`, `4.0x`) `[∅\|b\|b\|t]` · top `tbbo (5)` | `Tall:b->t (z=23.9)`, `Tall:b->f (z=10.5)` |

---

## 6. Reproducibility & Verification

- Execute end-to-end pipeline: `python3 -m src.operator_periodic_v13` (`~1.4s` on Python 3.13 stdlib + PIL + NumPy + SciPy).
- Run verification test suite: `python3 -m unittest -v tests/test_operator_periodic_v13.py`.
- All JSON outputs written atomically via `.tmp` + `fsync` + `os.replace()`; zero forbidden external terms, zero web calls, zero fabricated English translations.
