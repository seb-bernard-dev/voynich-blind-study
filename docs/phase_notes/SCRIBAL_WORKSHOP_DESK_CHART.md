# Reconstructing the Scribes' 1-Page Physical Workshop Desk Chart

**Zero-Reference Quarantine Statement:** Every matrix coordinate, spectral permutation, Minimum Description Length (MDL) bit count, Benjamini-Hochberg false-discovery-rate (`BH FDR`) $q$-value, and operational line trace in this study is derived **100% deterministically** from our frozen `K = 21` whole-glyph Viterbi `v3` catalog ([glyph_catalog.json](file:///Users/sebastienbernard/manuscrpipt/data/v3/glyph_catalog.json), SHA-256 prefix `aa2e0195d532f419`), real manuscript glyph sprites ([G01.png](file:///Users/sebastienbernard/manuscrpipt/atlas/assets/glyphs_v3/G01.png)–[G21.png](file:///Users/sebastienbernard/manuscrpipt/atlas/assets/glyphs_v3/G21.png)), and verified Phases 1–5 datasets ([corpus_v4.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/corpus_v4.json), [labels_v4.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/labels_v4.json), [formal_logic.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/formal_logic.json), [transducer_models.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/transducer_models.json), [dedrifted_stream.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/dedrifted_stream.json), [digital_twin.json](file:///Users/sebastienbernard/manuscrpipt/data/v5/digital_twin.json), [five_act_narrative.json](file:///Users/sebastienbernard/manuscrpipt/data/v5/five_act_narrative.json), and [results.json](file:///Users/sebastienbernard/manuscrpipt/data/codicology/results.json)). Zero external transcription alphabets, zero web queries, zero modern authorship speculations, and zero fabricated natural-language word translations are used.

- **Primary Pipeline & Machine-Readable Output:** [workshop_desk_chart.py](file:///Users/sebastienbernard/manuscrpipt/src/workshop_desk_chart.py) $\rightarrow$ [desk_chart.json](file:///Users/sebastienbernard/manuscrpipt/data/v6/desk_chart.json)
- **Verification Suite:** [test_desk_chart.py](file:///Users/sebastienbernard/manuscrpipt/tests/test_desk_chart.py)
- **High-Resolution Proof Plates:**
  1. Printable 1-Page Scribal Workshop Key Sheet (`2400 × 1860 px`): [chart_printable_key_sheet.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_printable_key_sheet.png)
  2. Matrix Seriation, MDL Compression Tournament & 438-Axiom Emergence (`2200 × 1440 px`): [chart_seriation_blocks.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_seriation_blocks.png)
  3. Three-Hand Footprints (`Q0`, `Q1`, `Q2`) & 3-Zone Line Cursor Profiles (`2200 × 1440 px`): [chart_scribe_overlays_Q0_Q1_Q2.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_scribe_overlays_Q0_Q1_Q2.png)

---

## 1. The Mechanical Paradox & Executive Verdict

Phases 1–5 established four hard empirical facts (`[T1]`) across the `205` content scans (`7,266` lines, `36,002` denoised `v4` tokens, `9,961` unique surface word types, plus `1,079` pure-ink diagram labels containing `1,153` label tokens):

1. **Three Physical Quill Hands (`k = 3`):** Contiguous physical hand clusters `Q0` (`92` scans, `14,191` tokens), `Q1` (`96` scans, `18,813` tokens), and `Q2` (`17` scans, `2,998` tokens, fine `2.00 px` nib) collaborated across sewn gatherings (`z = -5.91, p = 9.99e-04`).
2. **Extreme 4D Coordinate Sparsity:** Under disjoint positional decomposition `(Onset_Slot, Tall_Core_Slot, Medial_Nucleus_Slot, Terminal_Slot)` over `[16 × 7 × 389 × 22] = 958,496` theoretical coordinate cells, the entire `36,002`-word corpus occupies only **`7,768` unique 4D tuples** (`99.1896%` = **`99.19%` sparse**, excess sparsity `p = 0.0002`, Total Correlation `3.610 bits`).
3. **Near-Deterministic Boolean Compliance:** Across **`438` non-tautological pairwise Boolean exclusion axioms** (`Slot_A = x => Slot_B != y` at `BH FDR q < 0.001, support >= 100, satisfaction >= 99%`), all three hands maintain **`99.73%` global compliance** (`99.7271%`: `Q0 = 99.73%`, `Q1 = 99.72%`, `Q2 = 99.67%`).
4. **Line-Reset Packet Ergonomics:** Cross-validated transducer tournaments prove that morphological state resets at every physical line break (`M2_word_reset` / `M1_grille_6slot`, `p = 2.42e-09`), while rigid sequential 2D table-walks fail (`15.47%` local steps, `p = 6.42e-19`).

**The Human Factors Problem:** How did three human scribes maintain `99.73%` simultaneous obedience to `438` abstract cross-slot Boolean exclusions across `36,002` handwritten words without memorizing a 438-rule algebraic textbook or flipping through a 7,768-entry dictionary?

### Executive Verdict (`[T1 / T2]`)

* **`[T1]` Physical Block-Contiguity Proof:** Unfolding the 4D slot tensor into a **Two-Stage Coupled Orthogonal Workshop Desk Chart**—**Lower Deck (`Table A`: `100` active `(Onset × Tall_Core)` rows × `30` shared `Medial_Nucleus` columns)** docked vertically beneath **Upper Deck (`Table B^T`: `22` `Terminal` rows × the exact same `30` `Medial_Nucleus` columns)**—and applying joint Dhillon spectral co-clustering + 2-opt boundary refinement collapses 2D interior transitions from `2,126.5 ± 58.3` (5,000-permutation null) to **`1,156` transitions** (**`z = -16.64, p = 0.000200, BH FDR q = 0.000200`**).
* **`[T1]` MDL Compression Victory (`3.97×` vs. 438 Rules, `92.36×` vs. Lexicon, `3.52×` vs. 1-Table Grid):** Exact 2D Kadane Minimum-Rectangle decomposition compresses the entire legal workshop grammar into just **`18` contiguous axis-aligned rectangles** (`13` on Table A + `5` on Table B = **`380.26 bits`** of pure rectangular block geometry, or **`1,671.1 bits`** for the complete printed 1-page sheet including all row/column glyph headers and 3-zone cursor bounds). That single 1-page sheet requires **`3.97×` fewer bits** than memorizing `438` explicit Boolean exclusions (`6,633.7 bits`), **`92.36×` fewer bits** than an explicit `7,768`-tuple lexicon (`154,353.4 bits`), and **`3.52×` fewer two-part cell MDL bits** (`2,311.51` vs. `8,135.85 bits`, saving **`5,824.34 bits`**) than an unfactored 1-Table 2D grid at identical nucleus resolution (`100 × 469`).
* **`[T1 / T2]` Automatic Geometric Emergence of the `438` Boolean Exclusions:** Constructed **100% blind** from token density (zero circular input from the `438` rules), the shaded off-block zones of the reconstructed 1-page Desk Chart enforce **`364 / 438` (`83.11%`)** of all Boolean axioms as **strict `100%` zero-path physical exclusions** (including **`248 / 257` = `96.50%`** of all `Medial_Nucleus <-> Terminal` rules), shade `>= 95%` of subgrid cells on **`411 / 438` (`93.84%`)** rules, and automatically achieve `>= 99.0%` token satisfaction on **`438 / 438` (`100.0%`)** rules (mean compliance **`99.93%`**, exceeding the raw manuscript's `99.73%`).
* **`[T1 / T2]` One Shared Master Key Sheet + Three Scribe Cursor Windows:** Across `Q0`, `Q1`, and `Q2`, **`94.59%`** of Table A (`612 / 647`) and **`97.60%`** of Table B (`285 / 292`) active cells are shared by `>= 2` hands (covering **`99.60%`** and **`99.91%`** of active corpus tokens; 3-way sharing `z = +38.45, q = 0.000200`). Encoding **one unified Master Desk Chart + 3 lightweight scribe masks** saves **`2,134.87 bits` (`-31.40%`)** losslessly over three separate scribe charts.

---

## 2. Exact 4D Tuple Accounting & Coupled Orthogonal L-Chart Geometry (`[T1]`)

Every word token $w$ in `corpus_v4.json` (`36,002` tokens) and `labels_v4.json` (`1,079` label records, `1,153` word tokens) maps deterministically via `decompose_word_4d()` into four disjoint positional slots:

| Coordinate Axis | Cardinality | Domain Inventory (`K = 21` Frozen `v3` Symbols) | Empirical Entropy |
|---|---:|---|---:|
| **Slot 1: `Onset_Slot`** | `16` | `NONE` (`Ø`) + 15 non-tall glyphs: `a, c, d, e, g, h, i, l, m, n, o, q, r, u, w` | `2.8189 bits` |
| **Slot 2: `Tall_Core_Slot`** | `7` | `NONE` (`Ø`) + 6 tall anchor glyphs: `b [G07], f [G13], k [G09], p [G12], s [G18], t [G10]` | `2.4679 bits` |
| **Slot 3: `Medial_Nucleus_Slot`** | `389` | `NONE` (`Ø`) + `28` high-mass primary nuclei (`76.91%` of corpus; `100%` of medial axioms) + `360` rare composite nuclei (`OTHER_NUCLEI`) | `5.3973 bits` |
| **Slot 4: `Terminal_Slot`** | `22` | `NONE` (`Ø`) + all `21` canonical `v3` glyphs (`G01`–`G21`) | `3.5815 bits` |

### Zero-Drop Corpus & Label Accounting (`[T1]`)

- **Corpus v4 Total (`36,002` tokens across `205` scans, `7,266` lines):**
  - *By Layout Context:* `paragraph = 35,503` (`98.61%`), `polar_ring = 266` (`0.74%`), `diagram_label = 233` (`0.65%`).
  - *By Physical Quill Cluster:* `Q0 = 14,191` (`39.42%`, `3,896` unique 4D tuples), `Q1 = 18,813` (`52.26%`, `5,141` tuples), `Q2 = 2,998` (`8.33%`, `1,385` tuples).
  - *By Physical Line-Position Zone:* `initial = 6,280` (`17.44%`), `medial = 22,456` (`62.37%`), `final = 6,280` (`17.44%`), `singleton = 986` (`2.74%`).
  - *By Tier-1 Register Class:* `operational = 13,036` (`36.21%`), `nominal = 10,846` (`30.13%`), `neutral = 12,120` (`33.66%`).
- **Diagram Labels v4 (`1,079` pure-ink records, `1,153` word tokens):** Occupy `859` unique 4D tuples (`381` shared directly with `corpus_v4`; remaining ultra-short or rotated diagram tags follow the identical `K = 21` 4D decomposition across `9` visual object roles: `botanical_tag = 378`, `wheel_free_figure = 223`, `mini_root_bulb = 152`, `wheel_star = 123`, `jar_vessel = 61`, `conduit_figure = 47`, `mini_leaf_flower = 39`, `wheel_center_emblem = 31`, `wheel_tub_figure = 25`).
- **Composite Prefix-Core Rows (`16 × 7 = 112` theoretical pairs):** Exactly **`100` rows** are attested (`>= 1` token), while **`12` rows are strictly empty (`0` tokens)**: the trivial empty tuple `('NONE','NONE')` plus `11` unattested onset-tall collisions (`d+b, d+f, d+k, d+p, d+s, m+b, m+k, m+s, m+t, w+f, w+s`). The top `40` Prefix-Core rows displayed on the main printable sheet ([chart_printable_key_sheet.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_printable_key_sheet.png)) cover **`34,121 / 36,002` (`94.78%`)** of all corpus tokens, while all `100` active rows + `12` empty rows are preserved zero-drop in [desk_chart.json](file:///Users/sebastienbernard/manuscrpipt/data/v6/desk_chart.json).

### Nine Deterministic Topological Nucleus Families (`F0`–`F8`)

Grouping the `389` `Medial_Nucleus` values purely by frozen `v3` glyph class (`vowels = {a,e,i,o,u}`, `tall = {b,f,k,p,s,t}`, bench `h [G05]`, loop `q [G06]`, minim `c [G08]`) reveals the morphological bridge connecting left stems to right terminals:

| Family ID | Structural Class | Unique Nuclei | Corpus Tokens | Corpus Share | Primary Chart Columns (`30`-Col Bridge) |
|---|---|---:|---:|---:|---|
| **`F0_ZERO`** | Zero Medial (`Ø`) | `1` | `10,239` | `28.44%` | `NONE` |
| **`F6_VOWEL`** | Pure Sukhotin Vocalic | `25` | `7,400` | `20.55%` | `e, a, i, u, ie, ai, ia, ae, ii` |
| **`F4_HV`** | Bench-Initial `hV` Ligatures | `19` | `4,123` | `11.45%` | `ha, h, hu, hi, he` |
| **`F7_TALL_MED`** | Compound Internal-Tall | `124` | `3,395` | `9.43%` | `k, b, ik` (+ `OTHER_NUCLEI`) |
| **`F5_VC`** | Minim-Final `-c` Bridges | `19` | `3,052` | `8.48%` | `c, uc, ec, ac, ic` |
| **`F2_VQ`** | Pre-Coda `-q` (`-qo` Builders) | `20` | `3,016` | `8.38%` | `iq, aq, q, eq` |
| **`F8_CONS_OTHER`** | Liquid / Consonant Bridges | `179` | `2,592` | `7.20%` | Consolidated in `OTHER_NUCLEI` |
| **`F1_HQ`** | Bench-Loop `hq` (`-hqo` Bridge) | `1` | `1,175` | `3.26%` | `hq` |
| **`F3_HC`** | Bench-Minim `hc` (`-hcd` Bridge) | `1` | `1,010` | `2.81%` | `hc` |

---

## 3. 1-Table vs. 2-Stage Coupled Desk Chart: Seriation & MDL Tournament (`[T1]`)

Why does a **2-Stage Coupled Orthogonal L-Chart** (`Table A` docked beneath `Table B^T` along one shared `30`-column `Medial_Nucleus` axis) dramatically outperform an unfolded **1-Table 2D Grid** (`Prefix-Core × [Nucleus × Terminal]`)?

In Phase 4's mutual information tensor, `Medial_Nucleus` and `Terminal` exhibit the strongest pairwise coupling in the codex (`MI = 1.0184 bits`, `NMI = 0.2843`, accounting for **`257 / 438` = `58.68%`** of all Boolean exclusions), whereas direct long-range coupling between `{Onset, Tall_Core}` and `Terminal` is `3.5×–5.4×` weaker (`NMI = 0.0524` and `0.0821`, only `22 / 438` = `5.02%` of exclusions). When `(Medial_Nucleus × Terminal)` is unfolded horizontally into a 1-Table column header (`469` active Primary-Nucleus–Terminal columns, or `2,642` full rhyme columns), every single `Medial <-> Terminal` exclusion is duplicated redundantly across all `100` `Prefix-Core` rows. Factoring the lookup into **Stage 1 (`Table A: 100 × 30`)** coupled vertically into **Stage 2 (`Table B^T: 22 × 30`)** eliminates that duplication on a single physical page (`3,000 + 660 = 3,660` total cells vs. `46,900` cells!).

### Head-to-Head MDL Bit-Compression Tournament (`[T1]`)

| Candidate Workshop Model | Rectangles ($K$) | Pure Block Geometry | Physical Desk / Rulebook Cost | Two-Part Cell MDL (`Model + Exceptions`) | Lossless 4D Support (`7,768` of `958,496`) | Verdict |
|---|---:|---:|---:|---:|---:|---|
| **`M0` Raw `7,768`-Tuple Lexicon List** | — | — | `154,353.4 bits` | `65,118.5 bits` *(comb)* | `154,353.4 bits` *(explicit)* | Physically implausible (`92.4×` costlier) |
| **`M1` Explicit `438` Boolean Rules** | — | — | `6,633.7 bits` | `6,633.7 bits` *(rules only)* | `71,744.4 bits` *(leaves `87.4%` unscoped)* | Cognitively implausible (`3.97×` costlier) |
| **`M2a` 1-Table Seriated Grid (`100×469` Primary)** | `60` | `1,759.2 bits` | `8,924.9 bits` | `8,135.85 bits` | `58,232.1 bits` | Redundant column replication (`3.52×` cell MDL) |
| **`M2b` 1-Table Seriated Grid (`100×168` Family)** | `42` | `1,109.8 bits` | `3,500.3 bits` | `5,151.85 bits` | `58,232.1 bits` | Coarse family pooling (`2.23×` cell MDL) |
| **`M3` 2-Stage Coupled L-Chart + 3-Zone Cursor** | **`18`** | **`380.26 bits`** | **`1,671.1 bits`** | **`2,311.51 bits`** | **`58,011.6 bits`** *(prism `-95.09%`)* | **OVERALL WINNER (`[T1]`)** |

* **Additional Corpus-Stream Compression from the 3-Zone Line Cursor Grille:** Conditioning word selection across the `35,016` multi-word line tokens on the 3-position mechanical cursor (`Line-Start` $\rightarrow$ `Medial` $\rightarrow$ `Line-End`) yields **`0.04180 bits/word`** (`1,463.6 bits` saved) on `Prefix-Core` and **`0.02889 bits/word`** (`1,011.6 bits` saved) on `Terminal`, saving **`2,475.2 bits`** across the codex stream (`q_bh = 0.000200`).

---

## 4. 5,000-Trial Permutation Null Tests & Exact BH Step-Up FDR (`[T1]`)

To prove that the rectangular block contiguity of the seriated Desk Chart, the 3-zone line-cursor locking, and the 3-hand master core overlap cannot arise by chance, we ran `5,000` Monte Carlo permutation trials per test (`seed = 20260601`, exact Phipson-Smyth $p = (k+1)/(5000+1)$, unified 8-test Benjamini-Hochberg step-up `q_bh`):

| Test ID | Hypothesis Tested (`5,000` Permutations) | Observed | Null Mean ± SD | $z$-Score | Exact $p$ | BH FDR $q_{\text{BH}}$ | Status |
|---|---|---:|---:|---:|---:|---:|---|
| `table_a_boundary_contiguity` | Table A (`100×30`) 2D boundary transitions | `846` | `1,593.0 ± 49.3` | **`-15.14`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `table_b_boundary_contiguity` | Locked-axis Table B (`30×22`) transitions | `310` | `533.5 ± 26.8` | **`-8.33`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `coupled_lchart_joint_contiguity` | Joint Coupled L-Chart (`Table A + Table B`) transitions | `1,156` | `2,126.5 ± 58.3` | **`-16.64`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `single_table_family_100x168_contiguity` | 1-Table (`100×168` Family-Terminal) transitions | `2,092` | `4,259.7 ± 89.1` | **`-24.32`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `single_table_primary_100x469_contiguity` | 1-Table (`100×469` Primary-Terminal) transitions | `2,847` | `5,547.0 ± 94.4` | **`-28.59`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `line_cursor_prefix_core_locking` | Within-line `I(Line_Zone; Prefix_Core)` (`35,016` tok) | `0.04180 b` | `0.01259 ± 0.00076 b` | **`+38.53`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `line_cursor_terminal_locking` | Within-line `I(Line_Zone; Terminal)` (`35,016` tok) | `0.02889 b` | `0.01081 ± 0.00074 b` | **`+24.52`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |
| `scribe_master_chart_sharing` | 3-way `Q0 ∩ Q1 ∩ Q2` shared cells on Table A support | `403 cells` | `103.7 ± 7.8 cells` | **`+38.45`** | `0.000200` | **`0.000200`** | **`[T1]` Pass** |

---

## 5. Blind Geometric Emergence of the `438` Boolean Exclusions (`[T1 / T2]`)

Crucially, our physical workshop legality mask (`workshop_legal_mask`: `count >= 3` in `36,002` tokens and not a `< 1.5%` conditional collision depleted `< 0.30×` below marginal independence) was constructed **without reading or referencing a single one of the `438` Boolean exclusions**. When evaluated blind against all `438` verified axioms from [formal_logic.json](file:///Users/sebastienbernard/manuscrpipt/data/v4/formal_logic.json):

| Unordered Slot Pair | Physical Chart Location | Verified Axioms | Strict `100%` Zero-Path Shaded | `>= 95%` Subgrid Shaded | `>= 99.0%` Automatic Token Compliance |
|---|---|---:|---:|---:|---:|
| **`Medial_Nucleus <-> Terminal`** | Upper Deck (`Table B^T` Coda Grid) | `257` | **`248 / 257` (`96.50%`)** | **`248 / 257` (`96.50%`)** | **`257 / 257` (`100.0%`)** |
| **`Onset <-> Medial_Nucleus`** | Lower Deck (`Table A` Stem Grid) | `106` | **`80 / 106` (`75.47%`)** | **`90 / 106` (`84.91%`)** | **`106 / 106` (`100.0%`)** |
| **`Tall_Core <-> Medial_Nucleus`** | Lower Deck (`Table A` Stem Grid) | `49` | **`22 / 49` (`44.90%`)** | **`47 / 49` (`95.92%`)** | **`49 / 49` (`100.0%`)** |
| **`Onset <-> Terminal`** | Coupled Bridge + Prefix-Terminal Mask | `17` | **`12 / 17` (`70.59%`)** | **`17 / 17` (`100.0%`)** | **`17 / 17` (`100.0%`)** |
| **`Tall_Core <-> Terminal`** | Coupled Bridge + Prefix-Terminal Mask | `5` | `0 / 5` (`0.00%`) | **`5 / 5` (`100.0%`)** | **`5 / 5` (`100.0%`)** |
| **`Onset <-> Tall_Core`** | Lower Deck Left Row Header (`112` Rows) | `4` | **`2 / 4` (`50.00%`)** | **`4 / 4` (`100.0%`)** | **`4 / 4` (`100.0%`)** |
| **TOTAL (`438` AXIOMS)** | **1-Page Coupled Workshop Desk Chart** | **`438`** | **`364 / 438` (`83.11%`)** | **`411 / 438` (`93.84%`)** | **`438 / 438` (`100.0%`, mean `99.93%`)** |

**Mechanical Explanation of Phase 4's `#1` Boolean Axiom (`Terminal=o => Medial!=hc`, `0` vs. `309.5` expected, `q = 5.81e-168`):** On Upper Deck `Table B^T` ([chart_printable_key_sheet.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_printable_key_sheet.png)), the `-q` nuclei (`F1_HQ: hq` and `F2_VQ: iq, aq, q, eq`) sit at the far-right/operational block locked to terminal `-o` (`1,070 / 1,175 = 91.1%` of `hq` and `2,542 / 3,016 = 84.3%` of `Vq` emit `-o`, forming `-hqo, -iqo, -aqo, -qo`), whereas the `-c` minim nuclei (`F3_HC: hc` and `F5_VC: c, uc, ec, ac, ic`) sit in the opposing closed-coda rectangle locked to `-d` and `-c` (`736 / 1,010 = 72.9%` of `hc` emits `-d`), where the `-o` row is **completely shaded gray**. A scribe moving vertically from column `hc` into Upper Deck `Table B^T` never sees `-o` as an unshaded square.

---

## 6. One Master Chart + Three Scribe Cursor Masks (`Q0, Q1, Q2`) & 3-Zone Line Slider (`[T1 / T2]`)

### Unified Master Chart vs. Three Separate Scribe Codebooks

| Quill Hand | Codex Assignment | Scans | Tokens | 4D Tuples | 438-Axiom Compliance | Master Token Coverage | Table A Active Window | Table B Active Window | `Op / Nom` Ratio | `-qo` Rate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Q0`** | Book Ia Botanical, Act IV Jars, Act V Star-Canon | `92` | `14,191` | `3,896` | **`99.73%`** | `94.79%` | `605 / 647` (`93.51%`) | `283 / 292` (`96.92%`) | `0.990` | `6.91%` |
| **`Q1`** | Book Ib Operative Botanical & Act III Conduits | `96` | `18,813` | `5,141` | **`99.72%`** | `94.41%` | `636 / 647` (`98.30%`) | `289 / 292` (`98.97%`) | **`1.549`** | **`13.34%`** |
| **`Q2`** | Act II Cosmic Wheels (fine `2.00 px` nib) | `17` | `2,998` | `1,385` | **`99.67%`** | `95.03%` | **`421 / 647` (`65.07%`)** | **`217 / 292` (`74.32%`)** | `0.492` | `4.04%` |

- **Lossless Scribe-Mask MDL Proof:** Across minimum-support thresholds `>= 1, 2, 3`, encoding **1 Unified Master Chart + 3 Scribe Sub-Window Masks** beats **3 Separate Scribe Charts** by **`1,650.5 bits` (`-17.85%`)**, **`2,109.8 bits` (`-27.31%`)**, and **`2,134.9 bits` (`-31.40%`, `4,664.9` vs. `6,799.7 bits`)**. All three hands worked from **one shared workshop grammar** while focusing their quills on section-appropriate register windows (`Q1` operational `-qo` surge `1.93×` over `Q0` and `3.30×` over `Q2`; `Q2` tight `65.1%` nominal wheel-label sub-window enriched in `r- [2.64×]`, `g- [2.34×]`, `a- [1.77×]`, `i- [1.56×]`).

### The 3-Zone Line-Position Cursor Slider (`35,016` Multi-Word Line Tokens)

1. **Zone 1 — Paragraph-Init & Line-Start (`OPEN`, `pos = 0`, `6,280` tokens):** Paragraph openers elevate tall/header mastheads (`b- = 14.04% [3.52× vs. medial]`, `a- = 16.98% [1.90×]`, `k- = 9.83% [1.68×]`, `t- = 8.29%`, `s- = 1.60% [3.14×]`). Across all line starts, citation openers `b- / l- / g- / s-` hit **`18.23%`** vs. `8.91%` medial (`2.05×`), while `-qo` is suppressed (`6.18%`).
2. **Zone 2 — Line-Medial Operational Engine (`0 < pos < L-1`, `22,456` tokens):** Sliding the cursor into the line interior activates the operational action rows: crossbar bench `p- [G12]` jumps from `5.99%` $\rightarrow$ **`13.49%` (`2.25×`)**, loop-stem opener `t- [G10]` jumps from `9.25%` $\rightarrow$ **`14.64%` (`1.58×`)**, `e- / eh-` rises to **`20.99%`**, and Upper Deck `-qo` doubles from `6.18%` $\rightarrow$ **`12.47%` (`2.02×`)**.
3. **Zone 3 — Line-End Cadence & State Reset (`CLOSE`, `pos = L-1`, `6,280` tokens):** Reaching the right margin strips away prefixes (**`97.56%`** unprefixed bare stems in `dedrifted_stream.json`), suppresses `-qo` back to `6.54%`, elevates cadence closers `-a / -k / -n / -r / -h` from `19.09%` $\rightarrow$ **`32.32%` (`1.69×`)**, and resets the cursor back to Zone 1 for the next line.

---

## 7. Step-by-Step Operational Walkthrough: How a Scribe Composed & Read a Line

To use [chart_printable_key_sheet.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_printable_key_sheet.png) manually, a scribe performs **three physical eye-hand movements per word** (zero rule checks):
1. **Check Left Cursor Zone (`Start` $\rightarrow$ `Medial` $\rightarrow$ `End`)** and pick an active `(Onset, Tall_Core)` row in **Lower Deck (`Table A`)**.
2. **Scan horizontally along that row** to any **unshaded legal square** in column $m$ (`Medial_Nucleus`).
3. **Glance straight UP column $m$ into Upper Deck (`Table B^T`)** to pick an **unshaded legal Terminal** (`-Terminal`), then advance the line cursor.

### Walkthrough Trace 1 — Hand `Q1` Operative Process Line (`S140`, Folio `77`, Line `10`, Act III)
Attested `corpus_v4` line: `leftqo ahaqo thit peqacd aiqo kiquccd kafem piqo`

| Pos & Cursor | Attested Word | Glyph Sprite GIDs | 4D Slot Tuple `(Onset, Tall, Medial, Term)` | Table A `[Row, Col]` | Table B `[Col, Term]` | Mechanical Desk-Chart Action |
|---|---|---|---|---:|---:|---|
| `W1 [INITIAL]` | **`leftqo`** | `G16 G01 G13 G10 G06 G04` | `(l, f, eq, o)` | `[1, 6]` | `[6, 20]` | Zone-1 `l-` opener + `f` core $\rightarrow$ `F2_VQ` col `eq` $\rightarrow$ straight up into `-o` (`-qo` operational block). |
| `W2 [MEDIAL]` | **`ahaqo`** | `G03 G05 G03 G06 G04` | `(a, Ø, hq, o)` | `[42, 29]` | `[29, 20]` | Slide cursor to Zone-2; row `(a, Ø)` $\rightarrow$ col `hq` (`F1_HQ`) $\rightarrow$ locked `-o` (`-hqo`, `91.1%` lock). |
| `W3 [MEDIAL]` | **`thit`** | `G10 G05 G02 G10` | `(Ø, t, hi, t)` | `[12, 23]` | `[23, 18]` | Medial `t- [G10]` verb surge $\rightarrow$ `F4_HV` col `hi` $\rightarrow$ legal `-t` terminal. |
| `W4 [MEDIAL]` | **`peqacd`** | `G12 G01 G06 G03 G08 G19` | `(Ø, p, ec, d)` | `[66, 7]` | `[7, 4]` | Medial `p- [G12]` bench surge $\rightarrow$ `F5_VC` minim col `ec` (`-o` shaded!) $\rightarrow$ closed `-d` block (`-cd`). |
| `W5 [MEDIAL]` | **`aiqo`** | `G03 G02 G06 G04` | `(a, Ø, iq, o)` | `[42, 14]` | `[14, 20]` | Row `(a, Ø)` $\rightarrow$ `F2_VQ` col `iq` $\rightarrow$ locked `-o` (`-iqo` operational coda). |
| `W6 [MEDIAL]` | **`kiquccd`** | `G09 G02 G06 G14 G08 G08 G19` | `(Ø, k, ic, d)` | `[67, 2]` | `[2, 4]` | Gallows row `(Ø, k)` $\rightarrow$ `F5_VC` col `ic` $\rightarrow$ closed `-d` block (`-ccd`, `-o` forbidden). |
| `W7 [MEDIAL]` | **`kafem`** | `G09 G03 G13 G01 G21` | `(Ø, k, ae, m)` | `[67, 11]` | `[11, 6]` | Row `(Ø, k)` *(same row echoed!)* $\rightarrow$ vocalic col `ae` (`F6_VOWEL`) $\rightarrow$ `-m [G21]` cadence terminal. |
| `W8 [FINAL]` | **`piqo`** | `G12 G02 G06 G04` | `(Ø, p, iq, o)` | `[66, 14]` | `[14, 20]` | Row `(Ø, p)` $\rightarrow$ col `iq` $\rightarrow$ `-o`; line packet ends and cursor resets to Zone 1! |

### Walkthrough Trace 2 — Hand `Q0` Botanical Line (`S005`, Folio `1`, Line `18`, Book Ia)
Attested `corpus_v4` line: `iii ef peca pief quf kaiib ba he`

- **`W1 [INITIAL]` `iii`** (`G02 G02 G02`, `(i, Ø, i, i)`, `TA=[29, 3]`, `TB=[3, 19]`, `nominal`): Zone-1 nominal `i-` citation header across `F6_VOWEL` into `-i`.
- **`W2 [MEDIAL]` `ef`** (`G01 G13`, `(e, f, Ø, Ø)`, `TA=[9, 17]`, `TB=[17, 7]`): Compact zero-medial (`F0_ZERO`) bridge particle.
- **`W3 [MEDIAL]` `peca`** (`G12 G01 G08 G03`, `(Ø, p, ec, a)`, `TA=[66, 7]`, `TB=[7, 10]`, `operational`) $\rightarrow$ **`W4 [MEDIAL]` `pief`** (`G12 G02 G01 G13`, `(Ø, p, ie, f)`, `TA=[66, 10]`, `TB=[10, 3]`, `operational`): Two consecutive medial words holding row `(Ø, p)` (`TA` row `66`) while stepping laterally from `ec -> -a` to `ie -> -f`!
- **`W5 [MEDIAL]` `quf`** (`G06 G14 G13`, `(q, f, u, Ø)`, `TA=[68, 9]`, `TB=[9, 7]`, `nominal`) $\rightarrow$ **`W6 [MEDIAL]` `kaiib`** (`G09 G03 G02 G02 G07`, `(Ø, k, ai, b)`, `TA=[67, 5]`, `TB=[5, 12]`) $\rightarrow$ **`W7 [MEDIAL]` `ba`** (`G07 G03`, `(Ø, b, Ø, a)`, `TA=[65, 17]`, `TB=[17, 10]`, `nominal`) $\rightarrow$ **`W8 [FINAL]` `he`** (`G05 G01`, `(h, Ø, Ø, e)`, `TA=[30, 17]`, `TB=[17, 21]`): Closes on unprefixed `F0_ZERO` cadence particle `he`, resetting the line cursor.

### Walkthrough Trace 3 — Hand `Q2` Cosmic Wheel Line (`S124`, Folio `68`, Line `0`, Act II)
Attested `corpus_v4` line: `ehie ai iii hpeg r ki i acc`

- Written in `Q2`'s fine `2.00 px` nib inside its compact `65.07%` nominal Table A sub-window: opens on `ehie` (`(e, Ø, hi, e)`, `TA=[10, 23]`, `TB=[23, 21]`), steps through `F0_ZERO` / `F6_VOWEL` nominal index tokens `ai` (`(a, Ø, Ø, i)`), `iii` (`(i, Ø, i, i)`), `hpeg` (`(h, p, e, g)`), single-glyph index markers `r`, `ki`, `i`, and terminates at the right margin on closed minim coda `acc` (`(a, Ø, c, c)`, `TA=[42, 0]`, `TB=[0, 5]`).

---

## 8. Epistemic Boundaries (`[T1] / [T2] / [T3]`)

- **`[T1 — Proven Mathematical & Statistical Structure]`:** The 4D coordinate sparsity (`7,768 / 958,496 = 99.19%`), the `8/8` `5,000`-permutation BH FDR locks (`q_bh = 0.000200`), the `18`-rectangle MDL compression superiority of the Coupled Dual-Table over raw lexicon lists (`92.36×`), `438` explicit pairwise rules (`3.97×`), and 1-Table grids (`3.52×` two-part cell MDL), the blind emergence of `364 / 438` (`83.11%`) strict zero-path exclusions and `438 / 438` (`100.0%`) `>= 99%`-compliant rules (`99.93%` mean compliance), and the `-31.40%` (`2,134.9 bits`) lossless savings of a single shared Master Chart across `Q0`, `Q1`, and `Q2`.
- **`[T2 — Convergent Production Mechanism]`:** The three collaborating scribes enforced identical orthographic exclusions and line-boundary packet resets by operating a shared two-stage tabular lookup and line-position grille architecture rather than memorizing `438` separate algebraic constraints.
- **`[T3 — Controlled Physical Reconstruction & Unsolved Boundary]`:** While the logical topology, row/column block seriation, and 3-zone cursor mechanics of [chart_printable_key_sheet.png](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/chart_printable_key_sheet.png) are uniquely constrained up to block-preserving row/column symmetries, whether the physical workshop artifact was inscribed on a single vellum sheet, a wooden desk tablet, or a coupled pasteboard grille—and what external vernacular plant, star, vessel, or pharmaceutical concepts each stem denotes—cannot be uniquely fixed without an external bilingual key.
