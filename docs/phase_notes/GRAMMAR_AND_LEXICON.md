# Artifact 2002046 — Reference Grammar & Top-300 Root Lexicon

> **Phase 3 Update Available:** For the upgraded whole-glyph **Viterbi v3** alphabet (`K = 21`, intact `4`-stems & benches), **`1,079`** verified diagram labels, **`29` BH FDR `q < 0.05` Tier-1 semantic & grammatical laws**, **`3` verified cross-folio hyperlinks**, and **25 Operational Decoding Cards**, see [USABLE_DECIPHERMENT_GUIDE.md](file:///Users/sebastienbernard/manuscrpipt/USABLE_DECIPHERMENT_GUIDE.md) and **Observatory v3** ([atlas/index.html](file:///Users/sebastienbernard/manuscrpipt/atlas/index.html)). *The complete verified Phase 2 reference volume below is preserved intact.*

**Strict Tabula Rasa Quarantine:** Every grapheme, Sukhotin vowel/consonant assignment, morpheme parse, POS class, statistical test, and dictionary gloss in this volume was induced strictly from the verified local empirical datasets derived from `/Users/sebastienbernard/manuscrpipt/2002046.pdf`. Zero external corpora, historical theories, or pre-existing transcription alphabets were consulted.

**Corpus Snapshot (`data/lang/corpus.json`):** **`40,531`** words · **`7,426`** lines (incl. `266` polar-ring words and **`251`** pure-ink diagram labels) · **`13,266`** unique word types · **`K = 21`** canonical graphemes.
**Quality Gates:** hapax token rate = **`0.2648`** (`< 0.28`), recurring types (`freq >= 5`) = **`1,813`** (`>= 1,200`), 1-character token rate = **`0.1160`** (`< 0.12`).
**EM Transparency Disclosure:** Pre-EM raw segmentation logged in `alphabet.json` (`types = 24,357`, `hapax_token_rate = 0.5385`, `types>=5 = 624`). Visual-first hapax-only lattice EM (`mode = hapax_only_visual_first`, `dist_ratio_max = 1.7`, `min_doc_freq = 2`) never alters any `freq >= 2` word and resolved **`12.85%`** (`25,699`) of ambiguous lone-hapax character slots.

---

## 1. Canonical Alphabet, Sukhotin Phonology & Sonority Law

**Deterministic Symbol Rule:** 100% deterministic internal rule: Sukhotin vowels ordered by (-round(loops_b1), freq_rank) -> ['a','e','i','o','u']; consonants ordered by (is_gallows, rel_descender>=0.30, crossbar_bridge>=0.22, round(loops_b1), freq_rank) -> ['y','s','q','c','h','d','r','l','n','m','g','x','t','k','p','f','b','v','z','w','j']. Zero external alphabets used.

| GID | Sym | Role | Sukhotin Score | Freq | Rel Freq | β₁ Loops | Ascender | Descender | Crossbar | Init% | Mid% | Final% |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `G01` | **`a`** | vowel | 51,785 | 43,464 | 21.73% | 0.06 | 0.06 | 0.03 | 0.22 | 22.4% | 69.9% | 6.2% |
| `G02` | **`d`** | consonant | -8,678 | 28,357 | 14.18% | 0.03 | 0.05 | 0.04 | 0.30 | 8.6% | 68.9% | 19.9% |
| `G03` | **`e`** | vowel | 21,928 | 25,344 | 12.67% | 0.43 | 0.05 | 0.04 | 0.39 | 31.8% | 53.2% | 13.6% |
| `G04` | **`r`** | consonant | -9,016 | 23,985 | 11.99% | 0.17 | 0.20 | 0.10 | 0.29 | 13.6% | 47.1% | 36.8% |
| `G05` | **`i`** | vowel | 12,187 | 19,393 | 9.70% | 0.24 | 0.04 | 0.03 | 0.35 | 16.4% | 68.8% | 11.6% |
| `G06` | **`p`** | gallows | -3,024 | 11,208 | 5.60% | 0.01 | 0.48 | 0.06 | 0.27 | 13.6% | 76.6% | 7.4% |
| `G07` | **`h`** | consonant | -3,815 | 9,493 | 4.75% | 0.69 | 0.36 | 0.03 | 0.14 | 22.6% | 67.5% | 8.1% |
| `G08` | **`l`** | consonant | 1,138 | 8,744 | 4.37% | 0.40 | 0.07 | 0.21 | 0.39 | 19.9% | 13.6% | 63.9% |
| `G09` | **`n`** | consonant | -9,794 | 7,852 | 3.93% | 0.04 | 0.04 | 0.02 | 0.45 | 2.8% | 90.9% | 5.6% |
| `G10` | **`x`** | gallows | -4,812 | 4,670 | 2.33% | 0.12 | 0.61 | 0.04 | 0.22 | 8.8% | 88.2% | 2.3% |
| `G11` | **`o`** | vowel | 1,797 | 2,706 | 1.35% | 0.02 | 0.03 | 0.02 | 0.19 | 12.3% | 33.6% | 49.6% |
| `G12` | **`u`** | vowel | 1,522 | 2,273 | 1.14% | 0.07 | 0.22 | 0.03 | 0.05 | 17.7% | 26.5% | 52.0% |
| `G13` | **`y`** | consonant | 17 | 2,028 | 1.01% | 0.10 | 0.12 | 0.07 | 0.18 | 18.5% | 44.1% | 25.2% |
| `G14` | **`m`** | consonant | -554 | 1,930 | 0.97% | 0.39 | 0.14 | 0.23 | 0.36 | 50.0% | 28.3% | 18.6% |
| `G15` | **`f`** | gallows | 250 | 1,571 | 0.79% | 0.08 | 0.41 | 0.10 | 0.23 | 13.7% | 74.2% | 7.6% |
| `G16` | **`t`** | gallows | 49 | 1,399 | 0.70% | 0.08 | 0.44 | 0.07 | 0.09 | 14.2% | 42.8% | 36.3% |
| `G17` | **`g`** | consonant | 88 | 1,493 | 0.75% | 0.04 | 0.35 | 0.09 | 0.24 | 2.8% | 64.0% | 31.3% |
| `G18` | **`s`** | consonant | 699 | 1,276 | 0.64% | 0.01 | 0.32 | 0.10 | 0.09 | 15.7% | 65.8% | 12.0% |
| `G19` | **`q`** | consonant | 288 | 1,217 | 0.61% | 0.03 | 0.29 | 0.10 | 0.12 | 15.4% | 37.8% | 37.6% |
| `G20` | **`c`** | consonant | 214 | 844 | 0.42% | 0.10 | 0.16 | 0.20 | 0.21 | 16.1% | 59.5% | 15.4% |
| `G21` | **`k`** | gallows | -855 | 746 | 0.37% | 0.09 | 0.62 | 0.02 | 0.19 | 8.2% | 91.0% | 0.0% |

- **Sukhotin Partition:** Vowels = `['a', 'e', 'i', 'o', 'u']`, Consonants = `['c', 'd', 'g', 'h', 'l', 'm', 'n', 'q', 'r', 's', 'y']`, Tall Gallows sub-tier = `['f', 'k', 'p', 't', 'x']` (ascender threshold = `0.402`).
- **Phonotactic Sonority Wave (`G=0, C=1, V=2`):** Global mean sonority = **`1.368`** (std `0.655`), wave variance = `0.0047` vs null `0.0000` (**`p = 0.0002`**).

| Word Position Bin | Rel Pos | Mean Sonority | SEM | N Chars |
|---:|---:|---:|---:|---:|
| Bin 0 | 0.05 | 1.523 | ±0.0049 | 16,346 |
| Bin 1 | 0.15 | 1.464 | ±0.0045 | 21,889 |
| Bin 2 | 0.25 | 1.307 | ±0.0053 | 19,019 |
| Bin 3 | 0.35 | 1.282 | ±0.0051 | 21,625 |
| Bin 4 | 0.45 | 1.306 | ±0.0075 | 10,530 |
| Bin 5 | 0.55 | 1.377 | ±0.0038 | 31,705 |
| Bin 6 | 0.65 | 1.440 | ±0.0049 | 15,961 |
| Bin 7 | 0.75 | 1.392 | ±0.0037 | 24,683 |
| Bin 8 | 0.85 | 1.343 | ±0.0044 | 16,225 |
| Bin 9 | 0.95 | 1.250 | ±0.0033 | 22,010 |

- **Visual Plates:** [canonical_alphabet.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/canonical_alphabet.png), [verified_diagram_labels.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/verified_diagram_labels.png), [morphology_quantifiers_sonority.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/morphology_quantifiers_sonority.png).

---

## 2. Morphological Grammar & Inflectional Paradigm Matrices

- **Harris Branching-Entropy + MDL Segmentation:** `13,266` unique types / `40,531` tokens → **`3,120`** segmented types (`23.5%`), **`16,285`** segmented tokens (`40.2%`), **`16`** prefixes, **`15`** suffixes, **`10,822`** stems.
- **MDL Accounting (honest report):** Baseline = `745,166.1` bits → Final = `745,339.2` bits (`ratio = 1.0002`, `bits_saved = -173.2` bits under the conservative 3-slot lexicon code; each retained affix is locally MDL-reducing given the remaining affix inventory).

### 2.1 Induced Prefix Inventory
| Prefix | Types | Tokens | Distinct Roots | H_succ | H_succ Jump | Sample Roots |
|---|---:|---:|---:|---:|---:|---|
| **`e-`** | 533 | 3,244 | 418 | 3.605 | +0.124 | `aaa, aaaad, aaad, aaae, aaaex` |
| **`a-`** | 535 | 3,198 | 394 | 3.226 | -0.255 | `aaaad, aaae, aaaeh, aaahad, aaapa` |
| **`r-`** | 197 | 781 | 188 | 3.586 | +0.104 | `aaahad, aaar, aaidi, addde, adh` |
| **`h-`** | 171 | 631 | 156 | 3.259 | -0.222 | `aa, aaa, aadr, aae, add` |
| **`i-`** | 154 | 538 | 143 | 3.531 | +0.050 | `aaa, aaad, aaaxad, aadr, aag` |
| **`d-`** | 134 | 388 | 127 | 3.481 | +0.000 | `aaaaa, aaaad, aae, aah, aahe` |
| **`li-`** | 128 | 434 | 119 | 3.307 | +0.337 | `aa, aaaah, aaar, aah, aane` |
| **`p-`** | 92 | 183 | 89 | 3.055 | -0.426 | `aaahi, aadr, ac, add, adrrad` |
| **`mi-`** | 87 | 197 | 83 | 3.313 | +0.840 | `aahag, adrd, ahi, aiia, an` |
| **`le-`** | 86 | 240 | 81 | 2.998 | +0.028 | `aehi, ait, axaa, axne, epi` |
| **`me-`** | 69 | 203 | 64 | 3.197 | +0.724 | `appe, da, dhidd, eddu, fanah` |
| **`xa-`** | 25 | 33 | 25 | 2.962 | +0.614 | `aaerir, aahi, ad, adia, adq` |
| **`n-`** | 18 | 39 | 18 | 3.664 | +0.183 | `adppan, aehe, cy, eadd, eppaa` |
| **`q-`** | 16 | 26 | 16 | 3.798 | +0.317 | `aaaaa, ddrq, drxadr, dxa, ede` |
| **`y-`** | 14 | 24 | 14 | 3.718 | +0.237 | `aaa, aadr, aea, ay, eraeah` |
| **`s-`** | 11 | 18 | 11 | 3.732 | +0.251 | `dide, haaah, iii, iq, is` |

### 2.2 Induced Suffix Inventory
| Suffix | Types | Tokens | Distinct Roots | H_pred | H_pred Jump | Sample Roots |
|---|---:|---:|---:|---:|---:|---|
| **`-r`** | 622 | 4,447 | 480 | 3.082 | -0.473 | `aa, aaaaa, aaaad, aaae, aaaha` |
| **`-l`** | 523 | 3,197 | 374 | 3.026 | -0.529 | `aa, aaa, aaaa, aaaaa, aaaah` |
| **`-d`** | 309 | 1,314 | 266 | 2.963 | -0.592 | `aaaaa, aaad, aaae, aaar, aadr` |
| **`-e`** | 185 | 799 | 170 | 3.377 | -0.177 | `aaea, aaep, aax, acia, adh` |
| **`-a`** | 166 | 651 | 156 | 3.318 | -0.237 | `aaaad, aaae, aaahad, aaahd, aaaxad` |
| **`-i`** | 121 | 393 | 115 | 3.479 | -0.076 | `aaaa, aaappa, aaara, aaerir, aaxdd` |
| **`-ddu`** | 103 | 306 | 94 | 2.318 | +0.689 | `aad, aaid, aappa, ad, aeahi` |
| **`-ddo`** | 109 | 375 | 90 | 2.225 | +0.751 | `aaa, aae, aari, add, aehi` |
| **`-p`** | 52 | 85 | 49 | 3.533 | -0.022 | `aaaaa, adod, aen, ana, anaa` |
| **`-ido`** | 29 | 77 | 27 | 3.471 | +1.996 | `ae, aeh, ager, an, anahi` |
| **`-idu`** | 28 | 72 | 27 | 3.358 | +1.729 | `aeih, aia, dr, dra, dy` |
| **`-iddq`** | 23 | 23 | 22 | 3.621 | +1.482 | `an, arex, dm, egp, ek` |
| **`-it`** | 18 | 34 | 18 | 3.409 | +0.816 | `aii, an, arex, ax, egp` |
| **`-et`** | 17 | 68 | 16 | 3.406 | +0.812 | `aa, aahe, an, area, dana` |
| **`-edu`** | 10 | 10 | 10 | 3.182 | +1.553 | `aai, ape, ddd, deppa, egp` |

### 2.3 Gallows-Infixation ("Superposition") Test
- **Empirical Verdict: DEPLETED (lexically bound, NOT freely optional infixes).** Single internal gallows `['f', 'k', 'p', 't', 'x']` mapping onto attested gallows-free bases: **`257/10205`** (`2.52%`) vs flank-recombination null **`5.02%`** (`z = -13.90`, depleted `p = 0.0002`).
- **Cluster-level (`G+`):** `402/7878` (`5.10%`) vs null `8.21%` (`z = -12.76`, depleted `p = 0.0002`). **Stem-level:** `93/8959` (`1.04%`) vs null `2.06%` (`z = -7.63`).

| Gallows | Events | Attested G-Free Base | Hit Rate | Null Mean | Enrichment | p_upper |
|---|---:|---:|---:|---:|---:|---:|
| `<f>` | 1,010 | 20 | 1.98% | 4.89% | 0.40× | 1.0000 |
| `<k>` | 506 | 24 | 4.74% | 7.82% | 0.61× | 1.0000 |
| `<p>` | 5,775 | 97 | 1.68% | 3.92% | 0.43× | 1.0000 |
| `<t>` | 571 | 6 | 1.05% | 6.09% | 0.17× | 1.0000 |
| `<x>` | 2,343 | 110 | 4.69% | 6.52% | 0.72× | 1.0000 |

### 2.4 Embedded Multiplicity Quantifiers (`1x / 2x / 3x / 4x / 5x+`)
- **Run-Length Counts (tokens):** `1x=151,333`, `2x=15,992`, `3x=3,801`, `4x=1,000`, `5x+=248` — strict Zipf monotonic = **`True`** (Spearman **`ρ = -1.000, p = 0`**).
- **Adjacent Repeat Null Test (5,000 perms):** observed = **`19.73%`** vs within-word shuffle null **`16.37%`** (`ratio = 1.205×`, **`z = +9.67, p = 0.0002`**).
- **Positional Slot Locking:** χ² vs uniform = **`6,060.3`** (`p = 0.000e+00`), concentrated in `0.4–0.8` medial-final stem positions.
- **Countable Feature Correlations:** `band_or_branch_count`: ρ=`+0.0601` (n=251, p=0.3439), `polar_wheel_ring_idx`: ρ=`+0.1182` (n=266, p=0.0518), `paragraph_line_step`: ρ=`+0.0085` (n=40,012, p=0.0984), `paragraph_rel_line_idx`: ρ=`-0.0075` (n=40,014, p=0.1430)

### 2.5 Attested Inflectional Paradigm Matrix (Top 40 Roots × Top 16 Frames)
- **Fill Density:** **`41.41%`** (`265/640`; core `20×10` = **`60.0%`**) vs `5,000`-perm marginal-preserving null **`13.20%`** (**`z = +30.77, p = 0.0002`**).
- **Prefix–Suffix Harmony MI:** All-types MI = `0.1977 b` (`z = +204.50`), All-tokens MI = `0.1029 b` (`z = +301.07`); Strictly non-empty `P+S`: Type MI = `0.1206 b` (`z = +2.56, p = 0.007998`), Token MI = `0.1171 b` (`z = +43.25, p = 0.0002`).

| Root | `∅-∅` | `∅-r` | `e-∅` | `∅-l` | `a-∅` | `∅-d` | `e-r` | `a-r` | `a-l` | `h-∅` | `∅-a` | `e-l` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`ane`** | 49 | 120 | 3 | 8 | · | 35 | 10 | 11 | · | 12 | · | · |
| **`he`** | 39 | 55 | 12 | 4 | 6 | 23 | 9 | · | · | · | 8 | · |
| **`ri`** | 68 | 17 | 10 | 3 | 14 | · | 11 | 7 | · | · | 9 | · |
| **`yi`** | 29 | 4 | · | 4 | 6 | 6 | 5 | · | · | · | 4 | · |
| **`rd`** | 75 | 16 | 5 | 3 | 10 | · | · | 8 | · | 9 | 7 | · |
| **`ra`** | 52 | 8 | · | 5 | 3 | · | · | 7 | 10 | 4 | · | · |
| **`rr`** | 94 | 11 | 24 | 6 | 11 | · | 15 | · | · | 7 | · | 5 |
| **`ih`** | 30 | · | 6 | 6 | 4 | 5 | · | · | 5 | · | 5 | · |
| **`an`** | 56 | 12 | 4 | 29 | 3 | 3 | · | · | · | 3 | · | · |
| **`ii`** | 130 | 16 | 9 | · | 14 | · | · | 13 | · | 8 | · | · |
| **`iae`** | 13 | 9 | · | · | 19 | · | 15 | 30 | · | · | 9 | · |
| **`re`** | 60 | 41 | 22 | · | · | 24 | 18 | · | · | · | 7 | · |
| **`eae`** | 11 | 19 | 8 | · | 9 | 8 | · | 18 | · | · | · | · |
| **`aia`** | 14 | 12 | 8 | 12 | · | · | 9 | · | 14 | · | · | 2 |
| **`did`** | 18 | · | · | · | 5 | 7 | · | · | · | 4 | · | · |
| **`nai`** | · | · | 6 | · | 7 | · | 9 | 13 | 7 | · | · | 13 |
| **`rh`** | 16 | 10 | · | 3 | 5 | 3 | · | · | 5 | 4 | · | · |
| **`ic`** | 8 | · | · | · | 4 | 4 | · | · | · | 4 | 3 | · |
| **`aae`** | 41 | 39 | 9 | 3 | · | 13 | 13 | · | · | · | · | · |
| **`had`** | 17 | 19 | 5 | · | · | 15 | · | · | · | · | 6 | · |
| **`iy`** | 44 | · | 3 | · | 8 | 2 | · | · | 2 | 3 | · | · |
| **`ied`** | 12 | 9 | 8 | · | 9 | 5 | · | · | · | · | · | · |
| **`aaar`** | 17 | 15 | · | · | 21 | 9 | · | · | 18 | · | · | · |
| **`aie`** | 21 | 20 | · | · | 5 | · | 13 | 8 | · | · | · | · |
| **`aadr`** | 6 | · | · | · | 16 | 16 | · | · | · | 5 | · | · |

*Showing top 25×12 core submatrix; full `40×16` matrix rendered in [morphology_paradigms.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/morphology_paradigms.png).*

---

## 3. Clause & Discourse Syntax

### 3.1 Unsupervised Functional Parts of Speech (`K = 8`)
| POS ID | Structural Title | Types | Tokens | Share | ¶-Init | Line-Init | Line-Final | Diag-Lbl | Prefixed | Suffixed | Gallows |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`POS_1`** | Topic/Header Initiator | 1,865 | 8,986 | 22.2% | 16.7% | 44.3% | 19.7% | 0.51% | 6% | 4% | 0% |
| **`POS_2`** | Operational Prefixed Predicate | 419 | 2,621 | 6.5% | 3.1% | 13.4% | 15.1% | 0.65% | 100% | 47% | 0% |
| **`POS_3`** | Core Entity/Ingredient Nominal | 7,295 | 13,881 | 34.2% | 1.8% | 7.5% | 6.5% | 0.58% | 7% | 9% | 0% |
| **`POS_4`** | Relational/Container Nominal | 438 | 2,687 | 6.6% | 2.0% | 9.9% | 10.3% | 0.30% | 40% | 100% | 0% |
| **`POS_5`** | Linking Particle/Operator | 431 | 2,995 | 7.4% | 3.9% | 16.9% | 15.0% | 0.80% | 24% | 100% | 0% |
| **`POS_6`** | Line-Final Cadence Closer | 2,031 | 5,155 | 12.7% | 2.4% | 9.8% | 55.0% | 0.76% | 11% | 7% | 0% |
| **`POS_7`** | Citation Label Nominal | 309 | 1,314 | 3.2% | 4.3% | 18.5% | 16.7% | 0.99% | 52% | 100% | 0% |
| **`POS_8`** | Clause-Initial Frame Marker | 478 | 2,892 | 7.1% | 3.1% | 12.8% | 14.3% | 0.83% | 100% | 55% | 0% |

### 3.2 Agreement vs Entity State-Transformation (`DUAL_GRAMMAR`)
| Relation Class | Observed | Null Mean | z-score | Ratio | p_upper | BH FDR q |
|---|---:|---:|---:|---:|---:|---:|
| `exact_repetition` | 170 | 63.5 | +13.83 | 2.68× | 0.0005 | 0.0008 |
| `agreement_full_frame` | 370 | 295.9 | +4.33 | 1.25× | 0.0005 | 0.0008 |
| `agreement_prefix_only` | 473 | 334.7 | +7.99 | 1.41× | 0.0005 | 0.0008 |
| `agreement_suffix_only` | 675 | 472.9 | +10.11 | 1.43× | 0.0005 | 0.0008 |
| `state_transformation` | 47 | 24.9 | +4.38 | 1.88× | 0.0005 | 0.0008 |
| `state_tx_prefix_shift` | 16 | 6.8 | +3.52 | 2.33× | 0.001999 | 0.002665 |
| `state_tx_suffix_shift` | 18 | 9.3 | +2.83 | 1.94× | 0.005497 | 0.006283 |
| `state_tx_circumfix_shift` | 13 | 8.8 | +1.40 | 1.47× | 0.1124 | 0.1124 |

### 3.3 Top Empirical State-Transition Laws (`p1-R-s1 → p2-R-s2`)
| From State | To State | Shift Type | Count | Lift | Examples |
|---|---|---|---:|---:|---|
| `∅-ROOT-∅` | `∅-ROOT-d` | `suffix_shift` | 3 | 11.4× | `ane→aned` (S006), `ane→aned` (S047), `lpp→lpd` (S198) |
| `∅-ROOT-∅` | `∅-ROOT-r` | `suffix_shift` | 3 | 3.1× | `ie→ier` (S071), `rh→rhr` (S108), `aa→aar` (S179) |
| `∅-ROOT-∅` | `a-ROOT-∅` | `prefix_shift` | 3 | 5.4× | `rd→ard` (S098), `rd→ard` (S112), `da→ada` (S199) |
| `∅-ROOT-r` | `∅-ROOT-∅` | `suffix_shift` | 2 | 0.4× | `aner→ane` (S035), `rer→re` (S183) |
| `∅-ROOT-∅` | `h-ROOT-∅` | `prefix_shift` | 2 | 13.8× | `iddu→hiddu` (S051), `aa→haa` (S115) |
| `∅-ROOT-l` | `∅-ROOT-e` | `suffix_shift` | 2 | 59.1× | `ranahl→ranahe` (S120), `aeaal→aeaae` (S195) |
| `∅-ROOT-e` | `∅-ROOT-i` | `suffix_shift` | 1 | 158.0× | `anee→anei` (S008) |
| `∅-ROOT-i` | `i-ROOT-∅` | `circumfix_shift` | 1 | 153.2× | `yii→iyi` (S014) |
| `a-ROOT-∅` | `a-ROOT-l` | `suffix_shift` | 1 | 26.9× | `anepp→aneppl` (S018) |
| `∅-ROOT-r` | `a-ROOT-∅` | `circumfix_shift` | 1 | 3.4× | `aaear→aaaea` (S028) |
| `∅-ROOT-r` | `h-ROOT-∅` | `circumfix_shift` | 1 | 13.0× | `aner→hane` (S056) |
| `a-ROOT-r` | `h-ROOT-r` | `prefix_shift` | 1 | 314.7× | `aaner→haner` (S064) |
| `∅-ROOT-∅` | `y-ROOT-∅` | `prefix_shift` | 1 | 182.3× | `yy→yyy` (S087) |
| `∅-ROOT-∅` | `r-ROOT-∅` | `prefix_shift` | 1 | 8.0× | `ii→rii` (S090) |
| `le-ROOT-∅` | `∅-ROOT-d` | `circumfix_shift` | 1 | 64.4× | `leppe→pped` (S094) |

### 3.4 Line-Packet Templates & 4-Stage Paragraph Discourse HMM
- **Line-Start vs Line-End POS χ²:** **`2,477.35`** (`p = 0.000e+00`), mean line length = `5.58` words.
- **Top RLE Line Templates:** `POS_1+` (164×, 2.27%), `POS_1+ POS_6` (96×, 1.33%), `POS_1 POS_3 POS_6` (73×, 1.01%), `POS_1 POS_3 POS_1` (67×, 0.93%), `POS_1 POS_3+ POS_6` (55×, 0.76%), `POS_1+ POS_3` (46×, 0.64%), `POS_1 POS_3+` (42×, 0.58%), `POS_3+ POS_6` (37×, 0.51%), `POS_1 POS_6+` (34×, 0.47%), `POS_1 POS_6 POS_1` (28×, 0.39%)
- **4-Stage Discourse HMM (`1,283` multi-line paragraphs):** ΔBIC vs 1-stage = **`+8801.86`**, line-order shuffle `z = +55.87` (`p = 0.003984`), pure-POS order shuffle `z = +3.70` (`p = 0.009901`).

| Stage | Share | Mean Dwell | Mean Line Len | Enriched POS (Lift) | Top Words |
|---|---:|---:|---:|---|---|
| **`S1`** Stage 1: Header/Topic | 20.6% | 1.00 | 5.56 | POS_1 (1.16×), POS_6 (1.03×), POS_3 (0.98×) | `a`(128), `r`(123), `d`(123), `i`(109), `er`(67) |
| **`S2`** Stage 2: Entity/Setup | 11.9% | 1.89 | 3.36 | POS_1 (2.83×), POS_6 (1.47×), POS_8 (0.55×) | `i`(158), `d`(155), `r`(128), `y`(65), `p`(63) |
| **`S3`** Stage 3: Iterated Operational Clauses | 55.9% | 3.51 | 6.64 | POS_4 (1.22×), POS_2 (1.17×), POS_5 (1.15×) | `a`(321), `er`(239), `d`(197), `r`(186), `i`(141) |
| **`S4`** Stage 4: Terminal Closer | 11.6% | 4.17 | 4.29 | POS_1 (1.71×), POS_6 (1.47×), POS_7 (1.38×) | `d`(105), `i`(86), `r`(78), `a`(55), `e`(53) |

### 3.5 Top Multi-Word PMI Collocations
| N-gram | POS Pattern | Count | Pages | PMI | NPMI | G² LLR |
|---|---|---:|---:|---:|---:|---:|
| **`i u`** | `POS_1 POS_6` | 8 | 7 | 2.922 | 0.243 | 16.46 |
| **`t r`** | `POS_1 POS_1` | 8 | 8 | 2.804 | 0.233 | 15.30 |
| **`p y`** | `POS_1 POS_1` | 8 | 8 | 2.618 | 0.218 | 13.38 |
| **`i i`** | `POS_1 POS_1` | 30 | 22 | 1.919 | 0.190 | 28.66 |
| **`i d`** | `POS_1 POS_1` | 32 | 30 | 1.801 | 0.180 | 26.99 |
| **`h d`** | `POS_3 POS_1` | 9 | 9 | 1.847 | 0.156 | 7.85 |
| **`d d`** | `POS_1 POS_1` | 31 | 24 | 1.545 | 0.154 | 18.98 |
| **`d dd`** | `POS_1 POS_6` | 9 | 9 | 1.757 | 0.148 | 7.09 |
| **`d p`** | `POS_1 POS_1` | 12 | 11 | 1.649 | 0.144 | 8.31 |
| **`e e`** | `POS_1 POS_1` | 8 | 5 | 1.680 | 0.140 | 5.70 |
| **`a r`** | `POS_3 POS_1` | 22 | 20 | 1.443 | 0.137 | 11.52 |
| **`p i`** | `POS_1 POS_1` | 10 | 9 | 1.597 | 0.137 | 6.44 |
| **`i p`** | `POS_1 POS_1` | 10 | 9 | 1.597 | 0.137 | 6.44 |
| **`y r`** | `POS_1 POS_1` | 9 | 9 | 1.555 | 0.131 | 5.47 |
| **`y i`** | `POS_1 POS_1` | 9 | 9 | 1.524 | 0.129 | 5.25 |

- **Visual Plates:** [syntax_pos_grammar.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/syntax_pos_grammar.png), [syntax_discourse_schema.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/syntax_discourse_schema.png).

---

## 4. Confidence-Graded Morpheme & Top-300 Productive Root Lexicon

**Tier Counts (`340` total entries):** **`Tier 1 = 0`** (Visual/Minimal-Pair/Positional Anchor, BH FDR `q < 0.05`), **`Tier 2 = 69`** (Distributional/Structural Lock vs empirical corpus baseline, `p < 0.01`), **`Tier 3 = 271`** (Exploratory Working Hypothesis).
- **Monte Carlo Type-I Calibration (`n_trials = 5,000`, α = 0.05):** randomized exact = `0.0488`, strict discrete = `0.0194`, BH-FDR 50-test global-null FWER = `0.0560` (calibrated = `True`).
- **Minimal Pairs (`n_diagram_labels = 251`):** `3` same-page + `24` cross-page pairs. **Taxonomic Radical Test:** **`15/20`** survive BH FDR `q < 0.05`.
- **Wheel-vs-Starred Stem Segregation:** Observed stem overlap = **`0.6667`** vs freq-matched null **`0.8528`** (`p_lower = 0.0002`, replicating Phase 1 raw-token depletion!).
- **Empirical Corpus Baselines Used for Tier 2 Locks:** `para_init=0.05588`, `line_init=0.18322`, `line_final=0.18322`, `diagram_label=0.00619`, genre shares `{'botanical_single': 0.29743, 'conduit_figures': 0.05672, 'dense_text_starred': 0.49703, 'miniature_grid_catalog': 0.11596, 'radial_wheel': 0.03286}`.
- **S207 (`116v`) Internal Forensics:** `4` lines, `23` `+`-segments, ink warmth `0.2505 vs 0.1662` (`d = 1.581`, `p = 0.0`), stroke width `2.3602 vs 2.7081 px` (`d = -0.472`, `p = 0.010432`), ΔOD `0.1672 vs 0.1698` (`p = 0.94146`; zero outside dictionary guesses).

### 4.1 Prefixes (16)
| Form | Tier | Freq (pp) | Frames | POS | Dom Genre | Anchor / Evidence | Gloss |
|---|---|---:|---:|---|---|---|---|
| **`e`** | **Tier 3** | 3,244 (203) | 15 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (53% of 3244 tok) |
| **`a`** | **Tier 3** | 3,198 (204) | 15 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (50% of 3198 tok) |
| **`r`** | **Tier 2** | 781 (182) | 13 | `POS_5` | `dense_text_starred` | line_initial_slot (p=4e-06) | Structurally locked prefix — line initial slot (25% vs 18% base) |
| **`h`** | **Tier 3** | 631 (186) | 14 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning prefix (41% of 631 tok) |
| **`i`** | **Tier 3** | 538 (150) | 13 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (61% of 538 tok) |
| **`li`** | **Tier 3** | 434 (119) | 12 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (69% of 434 tok) |
| **`d`** | **Tier 2** | 388 (142) | 13 | `POS_6` | `dense_text_starred` | line_final_cadence (p=0.0032) | Structurally locked prefix — line final cadence (24% vs 18% base) |
| **`le`** | **Tier 3** | 240 (90) | 10 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (63% of 240 tok) |
| **`me`** | **Tier 3** | 203 (77) | 11 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (68% of 203 tok) |
| **`mi`** | **Tier 3** | 197 (56) | 12 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (80% of 197 tok) |
| **`p`** | **Tier 2** | 183 (101) | 11 | `POS_1` | `dense_text_starred` | para_initial_header (p=0.00334) | Structurally locked prefix — para initial header (11% vs 6% base) |
| **`n`** | **Tier 3** | 39 (36) | 7 | `POS_5` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning prefix (44% of 39 tok) |
| **`xa`** | **Tier 3** | 33 (27) | 9 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (61% of 33 tok) |
| **`q`** | **Tier 3** | 26 (22) | 7 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (58% of 26 tok) |
| **`y`** | **Tier 3** | 24 (22) | 5 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning prefix (38% of 24 tok) |
| **`s`** | **Tier 3** | 18 (18) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning prefix (61% of 18 tok) |

### 4.2 Suffixes (15)
| Form | Tier | Freq (pp) | Frames | POS | Dom Genre | Anchor / Evidence | Gloss |
|---|---|---:|---:|---|---|---|---|
| **`r`** | **Tier 3** | 4,447 (204) | 17 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (51% of 4447 tok) |
| **`l`** | **Tier 3** | 3,197 (198) | 15 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (61% of 3197 tok) |
| **`d`** | **Tier 3** | 1,314 (195) | 15 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (49% of 1314 tok) |
| **`e`** | **Tier 3** | 799 (177) | 14 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (57% of 799 tok) |
| **`a`** | **Tier 3** | 651 (173) | 14 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (55% of 651 tok) |
| **`i`** | **Tier 2** | 393 (150) | 13 | `POS_6` | `dense_text_starred` | line_final_cadence (p=0.00102) | Structurally locked suffix — line final cadence (25% vs 18% base) |
| **`ddo`** | **Tier 3** | 375 (135) | 14 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (51% of 375 tok) |
| **`ddu`** | **Tier 3** | 306 (113) | 16 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (61% of 306 tok) |
| **`p`** | **Tier 3** | 85 (66) | 13 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning suffix (46% of 85 tok) |
| **`ido`** | **Tier 3** | 77 (48) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (73% of 77 tok) |
| **`idu`** | **Tier 3** | 72 (45) | 7 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (68% of 72 tok) |
| **`et`** | **Tier 3** | 68 (52) | 6 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning suffix (50% of 68 tok) |
| **`it`** | **Tier 3** | 34 (28) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (41% of 34 tok) |
| **`iddq`** | **Tier 3** | 23 (17) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (70% of 23 tok) |
| **`edu`** | **Tier 3** | 10 (9) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning suffix (60% of 10 tok) |

### 4.3 Gallows Infixes (5)
| Form | Tier | Freq (pp) | Frames | POS | Dom Genre | Anchor / Evidence | Gloss |
|---|---|---:|---:|---|---|---|---|
| **`p`** | **Tier 3** | 5,435 (200) | 121 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning gallows_infix (53% of 5435 tok) |
| **`x`** | **Tier 3** | 2,627 (190) | 74 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning gallows_infix (64% of 2627 tok) |
| **`f`** | **Tier 3** | 741 (159) | 38 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning gallows_infix (60% of 741 tok) |
| **`k`** | **Tier 3** | 418 (113) | 13 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning gallows_infix (67% of 418 tok) |
| **`t`** | **Tier 2** | 346 (122) | 5 | `POS_3` | `dense_text_starred` | line_final_cadence (p=0.000252) | Structurally locked gallows_infix — line final cadence (26% vs 18% base) |

### 4.4 Multiplicity Quantifiers (4)
| Form | Tier | Freq (pp) | Frames | POS | Dom Genre | Anchor / Evidence | Gloss |
|---|---|---:|---:|---|---|---|---|
| **`1x`** | **Tier 3** | 22,658 (205) | 127 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning quantifier (46% of 22658 tok) |
| **`2x`** | **Tier 3** | 12,881 (205) | 155 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning quantifier (53% of 12881 tok) |
| **`3x`** | **Tier 3** | 3,747 (204) | 89 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning quantifier (55% of 3747 tok) |
| **`4x+`** | **Tier 3** | 1,245 (193) | 47 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning quantifier (53% of 1245 tok) |

### 4.5 Top-300 Productive Root Lexicon
| Form | Tier | Freq (pp) | Frames | POS | Dom Genre | Anchor / Evidence | Gloss |
|---|---|---:|---:|---|---|---|---|
| **`ri`** | **Tier 3** | 276 (128) | 21 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 276 tok) |
| **`ane`** | **Tier 2** | 302 (118) | 16 | `POS_5` | `botanical_single` | genre_lock_botanical_single (p=0) | Structurally locked root — genre lock botanical single (59% vs 30% base) |
| **`rd`** | **Tier 2** | 187 (111) | 17 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00168) | Structurally locked root — line initial slot (27% vs 18% base) |
| **`ii`** | **Tier 2** | 259 (127) | 15 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00409) | Structurally locked root — line initial slot (25% vs 18% base) |
| **`an`** | **Tier 2** | 140 (89) | 16 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0) | Structurally locked root — genre lock botanical single (53% vs 30% base) |
| **`ra`** | **Tier 3** | 182 (99) | 14 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S006 (dense_text_starred) |
| **`ei`** | **Tier 3** | 107 (67) | 15 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 107 tok) |
| **`he`** | **Tier 2** | 192 (115) | 13 | `POS_5` | `botanical_single` | genre_lock_botanical_single (p=4e-06) | Structurally locked root — genre lock botanical single (45% vs 30% base) |
| **`ir`** | **Tier 3** | 225 (112) | 12 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 225 tok) |
| **`pi`** | **Tier 2** | 67 (52) | 15 | `POS_1` | `dense_text_starred` | line_initial_slot (p=2.3e-05) | Structurally locked root — line initial slot (40% vs 18% base) |
| **`xi`** | **Tier 2** | 86 (45) | 14 | `POS_5` | `dense_text_starred` | genre_lock_dense_text_starred (p=5.2e-05) | Structurally locked root — genre lock dense text starred (71% vs 50% base) |
| **`iae`** | **Tier 3** | 140 (89) | 11 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (40% of 140 tok) |
| **`ea`** | **Tier 3** | 140 (90) | 11 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (41% of 140 tok) |
| **`rad`** | **Tier 3** | 131 (77) | 11 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 131 tok) |
| **`re`** | **Tier 3** | 210 (108) | 10 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 210 tok) |
| **`rr`** | **Tier 2** | 202 (120) | 10 | `POS_1` | `dense_text_starred` | line_final_cadence (p=0.00038) | Structurally locked root — line final cadence (28% vs 18% base) |
| **`paa`** | **Tier 2** | 73 (51) | 12 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00197) | Structurally locked root — genre lock dense text starred (67% vs 50% base) |
| **`paaa`** | **Tier 3** | 103 (72) | 11 | `POS_2` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (40% of 103 tok) |
| **`di`** | **Tier 2** | 158 (88) | 10 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00382) | Structurally locked root — line initial slot (27% vs 18% base) |
| **`aae`** | **Tier 2** | 152 (100) | 10 | `POS_5` | `botanical_single` | genre_lock_botanical_single (p=0) | Structurally locked root — genre lock botanical single (50% vs 30% base) |
| **`had`** | **Tier 2** | 125 (93) | 10 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0.000512) | Structurally locked root — genre lock botanical single (44% vs 30% base) |
| **`rp`** | **Tier 2** | 80 (61) | 11 | `POS_1` | `botanical_single` | line_initial_slot (p=0.00367) | Structurally locked root — line initial slot (31% vs 18% base) |
| **`yi`** | **Tier 2** | 79 (57) | 11 | `POS_1` | `botanical_single` | line_initial_slot (p=0) | Structurally locked root — line initial slot (43% vs 18% base) |
| **`ex`** | **Tier 3** | 69 (51) | 11 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (49% of 69 tok) |
| **`per`** | **Tier 3** | 100 (74) | 10 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (39% of 100 tok) |
| **`eae`** | **Tier 3** | 96 (68) | 10 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S016 (dense_text_starred) |
| **`aia`** | **Tier 3** | 94 (63) | 10 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 94 tok) |
| **`ki`** | **Tier 2** | 56 (34) | 11 | `POS_2` | `dense_text_starred` | genre_lock_dense_text_starred (p=9.9e-05) | Structurally locked root — genre lock dense text starred (75% vs 50% base) |
| **`aaa`** | **Tier 2** | 106 (61) | 9 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00351) | Structurally locked root — genre lock dense text starred (63% vs 50% base) |
| **`iid`** | **Tier 2** | 64 (51) | 10 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00024) | Structurally locked root — line initial slot (38% vs 18% base) |
| **`li`** | **Tier 3** | 60 (49) | 10 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (55% of 60 tok) |
| **`iy`** | **Tier 2** | 78 (62) | 9 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00046) | Structurally locked root — line initial slot (35% vs 18% base) |
| **`aaar`** | **Tier 3** | 128 (80) | 8 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`iaa`** | **Tier 3** | 73 (55) | 9 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 73 tok) |
| **`add`** | **Tier 3** | 120 (76) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`ih`** | **Tier 2** | 70 (51) | 9 | `POS_6` | `dense_text_starred` | line_final_cadence (p=0.00108) | Structurally locked root — line final cadence (34% vs 18% base) |
| **`xahl`** | **Tier 3** | 68 (35) | 9 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (63% of 68 tok) |
| **`nai`** | **Tier 3** | 65 (48) | 9 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (66% of 65 tok) |
| **`ied`** | **Tier 3** | 63 (46) | 9 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 63 tok) |
| **`pp`** | **Tier 2** | 103 (76) | 8 | `POS_1` | `botanical_single` | genre_lock_botanical_single (p=1e-06) | Structurally locked root — genre lock botanical single (52% vs 30% base) |
| **`raah`** | **Tier 2** | 98 (54) | 8 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00132) | Structurally locked root — genre lock dense text starred (65% vs 50% base) |
| **`pr`** | **Tier 2** | 91 (66) | 8 | `POS_1` | `botanical_single` | line_initial_slot (p=0.00282) | Structurally locked root — line initial slot (31% vs 18% base) |
| **`era`** | **Tier 3** | 90 (64) | 8 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (38% of 90 tok) |
| **`aie`** | **Tier 3** | 90 (70) | 8 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`iii`** | **Tier 2** | 90 (62) | 8 | `POS_1` | `botanical_single` | line_initial_slot (p=0.00109) | Structurally locked root — line initial slot (32% vs 18% base) |
| **`er`** | **Tier 3** | 400 (147) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 400 tok) |
| **`da`** | **Tier 3** | 86 (55) | 8 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 86 tok) |
| **`aadr`** | **Tier 3** | 83 (62) | 8 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 83 tok) |
| **`ddd`** | **Tier 3** | 83 (57) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (49% of 83 tok) |
| **`xe`** | **Tier 3** | 79 (62) | 8 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (47% of 79 tok) |
| **`dp`** | **Tier 2** | 71 (49) | 8 | `POS_1` | `dense_text_starred` | line_final_cadence (p=0.000549) | Structurally locked root — line final cadence (35% vs 18% base) |
| **`iah`** | **Tier 3** | 70 (35) | 8 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (61% of 70 tok) |
| **`dae`** | **Tier 3** | 68 (45) | 8 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`did`** | **Tier 3** | 66 (48) | 8 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 66 tok) |
| **`anaaa`** | **Tier 2** | 120 (75) | 7 | `POS_5` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000985) | Structurally locked root — genre lock dense text starred (64% vs 50% base) |
| **`eidd`** | **Tier 3** | 63 (49) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 63 tok) |
| **`edd`** | **Tier 3** | 61 (48) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (34% of 61 tok) |
| **`ne`** | **Tier 2** | 59 (44) | 8 | `POS_5` | `botanical_single` | genre_lock_botanical_single (p=0.00134) | Structurally locked root — genre lock botanical single (49% vs 30% base) |
| **`paae`** | **Tier 2** | 58 (52) | 8 | `POS_2` | `botanical_single` | genre_lock_botanical_single (p=0.000949) | Structurally locked root — genre lock botanical single (50% vs 30% base) |
| **`et`** | **Tier 2** | 55 (38) | 8 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0.000803) | Structurally locked root — genre lock botanical single (51% vs 30% base) |
| **`pe`** | **Tier 2** | 54 (48) | 8 | `POS_1` | `botanical_single` | genre_lock_botanical_single (p=0.00335) | Structurally locked root — genre lock botanical single (48% vs 30% base) |
| **`nae`** | **Tier 3** | 95 (67) | 7 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (55% of 95 tok) |
| **`iddd`** | **Tier 3** | 53 (36) | 8 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 53 tok) |
| **`eaa`** | **Tier 3** | 93 (65) | 7 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 93 tok) |
| **`rh`** | **Tier 2** | 48 (41) | 8 | `POS_6` | `dense_text_starred` | line_final_cadence (p=0.00138) | Structurally locked root — line final cadence (38% vs 18% base) |
| **`aeaa`** | **Tier 3** | 84 (60) | 7 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S008 (dense_text_starred) |
| **`hl`** | **Tier 2** | 78 (59) | 7 | `POS_3` | `botanical_single` | line_final_cadence (p=0.00046) | Structurally locked root — line final cadence (35% vs 18% base) |
| **`mi`** | **Tier 3** | 44 (35) | 8 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (61% of 44 tok) |
| **`aa`** | **Tier 3** | 151 (96) | 6 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (botanical_single) |
| **`dad`** | **Tier 3** | 71 (47) | 7 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`aaae`** | **Tier 3** | 127 (73) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`ani`** | **Tier 3** | 62 (44) | 7 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S019 (dense_text_starred) |
| **`ep`** | **Tier 2** | 121 (74) | 6 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0.000188) | Structurally locked root — genre lock botanical single (45% vs 30% base) |
| **`hdd`** | **Tier 3** | 59 (46) | 7 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (42% of 59 tok) |
| **`naa`** | **Tier 3** | 58 (46) | 7 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 58 tok) |
| **`ire`** | **Tier 3** | 56 (45) | 7 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 56 tok) |
| **`ppad`** | **Tier 3** | 55 (44) | 7 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (49% of 55 tok) |
| **`eddd`** | **Tier 3** | 55 (44) | 7 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (51% of 55 tok) |
| **`ae`** | **Tier 3** | 108 (75) | 6 | `POS_1` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (37% of 108 tok) |
| **`raaa`** | **Tier 3** | 108 (64) | 6 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (61% of 108 tok) |
| **`anah`** | **Tier 2** | 105 (45) | 6 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=1.3e-05) | Structurally locked root — genre lock dense text starred (70% vs 50% base) |
| **`de`** | **Tier 3** | 104 (71) | 6 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`ede`** | **Tier 3** | 52 (42) | 7 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (40% of 52 tok) |
| **`aer`** | **Tier 3** | 99 (71) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (39% of 99 tok) |
| **`are`** | **Tier 3** | 50 (45) | 7 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`eri`** | **Tier 3** | 49 (39) | 7 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 49 tok) |
| **`od`** | **Tier 3** | 47 (36) | 7 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 47 tok) |
| **`eda`** | **Tier 3** | 44 (38) | 7 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (41% of 44 tok) |
| **`rana`** | **Tier 3** | 80 (61) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 80 tok) |
| **`adi`** | **Tier 3** | 42 (29) | 7 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`le`** | **Tier 3** | 40 (36) | 7 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (35% of 40 tok) |
| **`iddo`** | **Tier 3** | 71 (48) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 71 tok) |
| **`aine`** | **Tier 2** | 69 (52) | 6 | `POS_5` | `botanical_single` | genre_lock_botanical_single (p=0) | Structurally locked root — genre lock botanical single (67% vs 30% base) |
| **`rdd`** | **Tier 3** | 66 (54) | 6 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (55% of 66 tok) |
| **`ad`** | **Tier 3** | 147 (83) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S018 (dense_text_starred) |
| **`naae`** | **Tier 3** | 62 (42) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 62 tok) |
| **`en`** | **Tier 2** | 61 (49) | 6 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0.0011) | Structurally locked root — genre lock botanical single (49% vs 30% base) |
| **`drr`** | **Tier 2** | 60 (50) | 6 | `POS_6` | `dense_text_starred` | line_initial_slot (p=0.00161) | Structurally locked root — line initial slot (35% vs 18% base) |
| **`dddd`** | **Tier 3** | 60 (41) | 6 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 60 tok) |
| **`ic`** | **Tier 2** | 31 (27) | 7 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.00196) | Structurally locked root — line initial slot (42% vs 18% base) |
| **`pa`** | **Tier 3** | 31 (29) | 7 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 31 tok) |
| **`hir`** | **Tier 3** | 54 (43) | 6 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (37% of 54 tok) |
| **`aai`** | **Tier 3** | 54 (46) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`paahl`** | **Tier 2** | 54 (37) | 6 | `POS_3` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000644) | Structurally locked root — genre lock dense text starred (72% vs 50% base) |
| **`idr`** | **Tier 3** | 53 (41) | 6 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 53 tok) |
| **`hid`** | **Tier 3** | 52 (43) | 6 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (44% of 52 tok) |
| **`ie`** | **Tier 3** | 106 (72) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (38% of 106 tok) |
| **`aaaad`** | **Tier 3** | 48 (38) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 48 tok) |
| **`ana`** | **Tier 3** | 98 (62) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`it`** | **Tier 2** | 45 (39) | 6 | `POS_1` | `botanical_single` | genre_lock_botanical_single (p=0.00214) | Structurally locked root — genre lock botanical single (51% vs 30% base) |
| **`naer`** | **Tier 3** | 97 (58) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 97 tok) |
| **`ia`** | **Tier 3** | 95 (65) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S019 (dense_text_starred) |
| **`rl`** | **Tier 3** | 43 (32) | 6 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 43 tok) |
| **`dre`** | **Tier 3** | 42 (35) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (60% of 42 tok) |
| **`iea`** | **Tier 3** | 42 (32) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 42 tok) |
| **`riddo`** | **Tier 3** | 42 (31) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 42 tok) |
| **`dddu`** | **Tier 3** | 42 (32) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`raa`** | **Tier 3** | 24 (21) | 7 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 24 tok) |
| **`ai`** | **Tier 3** | 88 (67) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S019 (dense_text_starred) |
| **`iaae`** | **Tier 3** | 87 (62) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 87 tok) |
| **`aaaaa`** | **Tier 3** | 87 (60) | 5 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (61% of 87 tok) |
| **`oi`** | **Tier 3** | 39 (37) | 6 | `POS_1` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (44% of 39 tok) |
| **`ni`** | **Tier 3** | 38 (34) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 38 tok) |
| **`haddd`** | **Tier 3** | 78 (67) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (46% of 78 tok) |
| **`nh`** | **Tier 3** | 37 (27) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (51% of 37 tok) |
| **`hd`** | **Tier 3** | 36 (31) | 6 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 36 tok) |
| **`daa`** | **Tier 3** | 35 (27) | 6 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S026 (dense_text_starred) |
| **`pre`** | **Tier 2** | 34 (29) | 6 | `POS_2` | `dense_text_starred` | line_initial_slot (p=0.00047) | Structurally locked root — line initial slot (44% vs 18% base) |
| **`rddd`** | **Tier 3** | 34 (29) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 34 tok) |
| **`ine`** | **Tier 3** | 33 (30) | 6 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 33 tok) |
| **`ed`** | **Tier 3** | 195 (103) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 195 tok) |
| **`aaea`** | **Tier 3** | 66 (50) | 5 | `POS_8` | `botanical_single` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (botanical_single) |
| **`xai`** | **Tier 3** | 32 (27) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (72% of 32 tok) |
| **`aah`** | **Tier 3** | 64 (43) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 64 tok) |
| **`ur`** | **Tier 3** | 60 (45) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 60 tok) |
| **`hdddd`** | **Tier 3** | 60 (45) | 5 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (38% of 60 tok) |
| **`ene`** | **Tier 2** | 59 (45) | 5 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=2e-06) | Structurally locked root — genre lock botanical single (59% vs 30% base) |
| **`ha`** | **Tier 3** | 59 (43) | 5 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (39% of 59 tok) |
| **`xaa`** | **Tier 2** | 57 (39) | 5 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00328) | Structurally locked root — genre lock dense text starred (68% vs 50% base) |
| **`pane`** | **Tier 3** | 17 (17) | 7 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (47% of 17 tok) |
| **`eddo`** | **Tier 3** | 56 (45) | 5 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 56 tok) |
| **`radd`** | **Tier 3** | 56 (47) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 56 tok) |
| **`rde`** | **Tier 2** | 28 (20) | 6 | `POS_5` | `dense_text_starred` | line_initial_slot (p=0.00232) | Structurally locked root — line initial slot (43% vs 18% base) |
| **`xiddo`** | **Tier 3** | 28 (23) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 28 tok) |
| **`yy`** | **Tier 2** | 52 (43) | 5 | `POS_1` | `botanical_single` | genre_lock_botanical_single (p=0.00407) | Structurally locked root — genre lock botanical single (48% vs 30% base) |
| **`rae`** | **Tier 3** | 51 (41) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (37% of 51 tok) |
| **`aahe`** | **Tier 3** | 51 (38) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 51 tok) |
| **`xaddd`** | **Tier 2** | 49 (35) | 5 | `POS_2` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000608) | Structurally locked root — genre lock dense text starred (73% vs 50% base) |
| **`aid`** | **Tier 3** | 49 (43) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (47% of 49 tok) |
| **`hidd`** | **Tier 3** | 47 (39) | 5 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (47% of 47 tok) |
| **`xaaha`** | **Tier 2** | 47 (34) | 5 | `POS_2` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00135) | Structurally locked root — genre lock dense text starred (72% vs 50% base) |
| **`is`** | **Tier 3** | 24 (22) | 6 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 24 tok) |
| **`ar`** | **Tier 3** | 123 (73) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`ppadr`** | **Tier 3** | 46 (32) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 46 tok) |
| **`rid`** | **Tier 3** | 46 (39) | 5 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 46 tok) |
| **`naeh`** | **Tier 3** | 46 (38) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 46 tok) |
| **`xaah`** | **Tier 2** | 44 (29) | 5 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000167) | Structurally locked root — genre lock dense text starred (77% vs 50% base) |
| **`pde`** | **Tier 3** | 22 (22) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (55% of 22 tok) |
| **`aad`** | **Tier 3** | 42 (36) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (43% of 42 tok) |
| **`dy`** | **Tier 3** | 40 (37) | 5 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (35% of 40 tok) |
| **`aea`** | **Tier 3** | 40 (32) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`egp`** | **Tier 3** | 21 (17) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`rhi`** | **Tier 3** | 20 (16) | 6 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (40% of 20 tok) |
| **`ay`** | **Tier 2** | 37 (29) | 5 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.000404) | Structurally locked root — line initial slot (43% vs 18% base) |
| **`eai`** | **Tier 3** | 36 (32) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (72% of 36 tok) |
| **`ud`** | **Tier 3** | 35 (28) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (49% of 35 tok) |
| **`xal`** | **Tier 3** | 35 (27) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (63% of 35 tok) |
| **`ido`** | **Tier 3** | 35 (28) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (46% of 35 tok) |
| **`adh`** | **Tier 3** | 33 (30) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 33 tok) |
| **`ye`** | **Tier 2** | 32 (26) | 5 | `POS_1` | `dense_text_starred` | line_initial_slot (p=0.0008) | Structurally locked root — line initial slot (44% vs 18% base) |
| **`eah`** | **Tier 3** | 32 (23) | 5 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 32 tok) |
| **`xia`** | **Tier 2** | 32 (22) | 5 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00317) | Structurally locked root — genre lock dense text starred (75% vs 50% base) |
| **`anaha`** | **Tier 3** | 76 (51) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (63% of 76 tok) |
| **`eppaa`** | **Tier 3** | 31 (30) | 5 | `POS_4` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (48% of 31 tok) |
| **`lp`** | **Tier 3** | 31 (23) | 5 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (45% of 31 tok) |
| **`aaaa`** | **Tier 3** | 73 (57) | 4 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (55% of 73 tok) |
| **`iddu`** | **Tier 3** | 73 (53) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (47% of 73 tok) |
| **`par`** | **Tier 3** | 16 (16) | 6 | `POS_2` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (38% of 16 tok) |
| **`ddt`** | **Tier 3** | 27 (23) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 27 tok) |
| **`qi`** | **Tier 3** | 26 (22) | 5 | `POS_1` | `miniature_grid_catalog` | contextual_domain_hypothesis | Exploratory: miniature grid catalog-leaning root (31% of 26 tok) |
| **`edid`** | **Tier 3** | 26 (20) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 26 tok) |
| **`xid`** | **Tier 3** | 26 (24) | 5 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 26 tok) |
| **`exaaa`** | **Tier 3** | 59 (47) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 59 tok) |
| **`ndd`** | **Tier 3** | 25 (21) | 5 | `POS_8` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S005 (botanical_single) |
| **`pia`** | **Tier 3** | 14 (12) | 6 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 14 tok) |
| **`hiddo`** | **Tier 2** | 57 (46) | 4 | `POS_6` | `botanical_single` | genre_lock_botanical_single (p=0) | Structurally locked root — genre lock botanical single (67% vs 30% base) |
| **`ranah`** | **Tier 2** | 56 (33) | 4 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=2e-06) | Structurally locked root — genre lock dense text starred (80% vs 50% base) |
| **`iq`** | **Tier 3** | 24 (23) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (38% of 24 tok) |
| **`epa`** | **Tier 3** | 24 (20) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 24 tok) |
| **`anaa`** | **Tier 3** | 53 (41) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 53 tok) |
| **`sd`** | **Tier 3** | 23 (20) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 23 tok) |
| **`dd`** | **Tier 2** | 197 (101) | 3 | `POS_6` | `dense_text_starred` | line_final_cadence (p=9.9e-05) | Structurally locked root — line final cadence (29% vs 18% base) |
| **`exaae`** | **Tier 3** | 50 (39) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 50 tok) |
| **`io`** | **Tier 3** | 22 (19) | 5 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 22 tok) |
| **`anaah`** | **Tier 2** | 49 (32) | 4 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000201) | Structurally locked root — genre lock dense text starred (76% vs 50% base) |
| **`yr`** | **Tier 3** | 48 (40) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (33% of 48 tok) |
| **`eh`** | **Tier 3** | 48 (36) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 48 tok) |
| **`ee`** | **Tier 3** | 47 (36) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 47 tok) |
| **`aaeh`** | **Tier 3** | 47 (40) | 4 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (43% of 47 tok) |
| **`aaad`** | **Tier 3** | 46 (39) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 46 tok) |
| **`id`** | **Tier 3** | 161 (91) | 3 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S022 (dense_text_starred) |
| **`rrd`** | **Tier 3** | 44 (38) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 44 tok) |
| **`neh`** | **Tier 3** | 44 (33) | 4 | `POS_8` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (41% of 44 tok) |
| **`xadd`** | **Tier 3** | 20 (17) | 5 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 20 tok) |
| **`eraa`** | **Tier 2** | 20 (16) | 5 | `POS_4` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.000183) | Structurally locked root — genre lock dense text starred (90% vs 50% base) |
| **`ppae`** | **Tier 2** | 42 (35) | 4 | `POS_2` | `botanical_single` | genre_lock_botanical_single (p=0.000622) | Structurally locked root — genre lock botanical single (55% vs 30% base) |
| **`aeh`** | **Tier 3** | 19 (16) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 19 tok) |
| **`ry`** | **Tier 2** | 40 (35) | 4 | `POS_1` | `dense_text_starred` | line_final_cadence (p=0.00338) | Structurally locked root — line final cadence (38% vs 18% base) |
| **`ya`** | **Tier 3** | 17 (17) | 5 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (35% of 17 tok) |
| **`eddu`** | **Tier 3** | 17 (15) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (76% of 17 tok) |
| **`eranah`** | **Tier 3** | 36 (27) | 4 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (69% of 36 tok) |
| **`aaha`** | **Tier 3** | 35 (26) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (63% of 35 tok) |
| **`ide`** | **Tier 3** | 34 (26) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 34 tok) |
| **`ag`** | **Tier 3** | 34 (29) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S020 (dense_text_starred) |
| **`ga`** | **Tier 3** | 16 (13) | 5 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (69% of 16 tok) |
| **`dde`** | **Tier 3** | 33 (27) | 4 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 33 tok) |
| **`gpaa`** | **Tier 3** | 33 (29) | 4 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 33 tok) |
| **`eed`** | **Tier 3** | 33 (27) | 4 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (33% of 33 tok) |
| **`xaaad`** | **Tier 3** | 33 (29) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 33 tok) |
| **`xiddu`** | **Tier 3** | 31 (25) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (71% of 31 tok) |
| **`xsa`** | **Tier 3** | 15 (14) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (53% of 15 tok) |
| **`pd`** | **Tier 3** | 30 (28) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S005 (dense_text_starred) |
| **`eaaar`** | **Tier 3** | 30 (24) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (60% of 30 tok) |
| **`xae`** | **Tier 3** | 29 (26) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 29 tok) |
| **`iih`** | **Tier 3** | 14 (13) | 5 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 14 tok) |
| **`rdi`** | **Tier 3** | 14 (14) | 5 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 14 tok) |
| **`rx`** | **Tier 3** | 14 (12) | 5 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (71% of 14 tok) |
| **`raae`** | **Tier 3** | 90 (61) | 3 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (47% of 90 tok) |
| **`erid`** | **Tier 3** | 28 (24) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (71% of 28 tok) |
| **`na`** | **Tier 3** | 27 (23) | 4 | `POS_2` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S008 (botanical_single) |
| **`aaahad`** | **Tier 3** | 27 (24) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`eadd`** | **Tier 2** | 26 (22) | 4 | `POS_3` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00428) | Structurally locked root — genre lock dense text starred (77% vs 50% base) |
| **`rc`** | **Tier 3** | 26 (24) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (46% of 26 tok) |
| **`rra`** | **Tier 3** | 25 (23) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 25 tok) |
| **`aau`** | **Tier 3** | 25 (22) | 4 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 25 tok) |
| **`erri`** | **Tier 3** | 25 (22) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 25 tok) |
| **`ppenae`** | **Tier 3** | 24 (22) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 24 tok) |
| **`anea`** | **Tier 3** | 24 (19) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`xaar`** | **Tier 3** | 24 (19) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (62% of 24 tok) |
| **`ranaa`** | **Tier 3** | 70 (50) | 3 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 70 tok) |
| **`raaah`** | **Tier 2** | 69 (51) | 3 | `POS_2` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00151) | Structurally locked root — genre lock dense text starred (68% vs 50% base) |
| **`ddid`** | **Tier 3** | 23 (20) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (52% of 23 tok) |
| **`aehe`** | **Tier 3** | 23 (20) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 23 tok) |
| **`xadr`** | **Tier 3** | 23 (16) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (74% of 23 tok) |
| **`iai`** | **Tier 3** | 23 (21) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 23 tok) |
| **`xidu`** | **Tier 2** | 23 (17) | 4 | `POS_3` | `dense_text_starred` | genre_lock_dense_text_starred (p=0.00022) | Structurally locked root — genre lock dense text starred (87% vs 50% base) |
| **`anaaaa`** | **Tier 3** | 66 (46) | 3 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`rn`** | **Tier 3** | 22 (21) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (36% of 22 tok) |
| **`qd`** | **Tier 3** | 21 (21) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (48% of 21 tok) |
| **`ppen`** | **Tier 2** | 21 (16) | 4 | `POS_4` | `botanical_single` | genre_lock_botanical_single (p=2e-06) | Structurally locked root — genre lock botanical single (81% vs 30% base) |
| **`iaar`** | **Tier 3** | 57 (45) | 3 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 57 tok) |
| **`dm`** | **Tier 3** | 20 (18) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (65% of 20 tok) |
| **`hia`** | **Tier 3** | 20 (20) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 20 tok) |
| **`iadd`** | **Tier 3** | 20 (19) | 4 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 20 tok) |
| **`pah`** | **Tier 3** | 20 (16) | 4 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (60% of 20 tok) |
| **`gai`** | **Tier 3** | 10 (8) | 5 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (80% of 10 tok) |
| **`anahdd`** | **Tier 3** | 19 (14) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (74% of 19 tok) |
| **`adt`** | **Tier 3** | 19 (19) | 4 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (42% of 19 tok) |
| **`aaah`** | **Tier 3** | 53 (32) | 3 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`aed`** | **Tier 3** | 51 (40) | 3 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (41% of 51 tok) |
| **`dn`** | **Tier 3** | 18 (18) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 18 tok) |
| **`qa`** | **Tier 3** | 18 (17) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (44% of 18 tok) |
| **`gpe`** | **Tier 3** | 18 (16) | 4 | `POS_2` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (50% of 18 tok) |
| **`ek`** | **Tier 3** | 18 (15) | 4 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 18 tok) |
| **`idd`** | **Tier 3** | 49 (44) | 3 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (45% of 49 tok) |
| **`ridd`** | **Tier 3** | 6 (5) | 6 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (83% of 6 tok) |
| **`aidd`** | **Tier 3** | 47 (39) | 3 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`al`** | **Tier 3** | 47 (42) | 3 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (45% of 47 tok) |
| **`ro`** | **Tier 3** | 17 (16) | 4 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (35% of 17 tok) |
| **`nu`** | **Tier 3** | 17 (15) | 4 | `POS_8` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S018 (botanical_single) |
| **`pee`** | **Tier 3** | 9 (9) | 5 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 9 tok) |
| **`panh`** | **Tier 3** | 9 (8) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 9 tok) |
| **`pih`** | **Tier 3** | 9 (9) | 5 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 9 tok) |
| **`addr`** | **Tier 3** | 45 (38) | 3 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 45 tok) |
| **`ddr`** | **Tier 3** | 44 (34) | 3 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (68% of 44 tok) |
| **`ener`** | **Tier 2** | 43 (40) | 3 | `POS_3` | `botanical_single` | genre_lock_botanical_single (p=0.00261) | Structurally locked root — genre lock botanical single (51% vs 30% base) |
| **`anad`** | **Tier 3** | 16 (15) | 4 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (50% of 16 tok) |
| **`td`** | **Tier 2** | 16 (15) | 4 | `POS_7` | `botanical_single` | line_final_cadence (p=0.00076) | Structurally locked root — line final cadence (56% vs 18% base) |
| **`hh`** | **Tier 3** | 16 (15) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (56% of 16 tok) |
| **`dra`** | **Tier 3** | 16 (16) | 4 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (69% of 16 tok) |
| **`ap`** | **Tier 3** | 42 (40) | 3 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (40% of 42 tok) |
| **`idu`** | **Tier 3** | 42 (28) | 3 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: botanical topic root linked to S023 (dense_text_starred) |
| **`arad`** | **Tier 3** | 42 (35) | 3 | `POS_7` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (64% of 42 tok) |
| **`in`** | **Tier 3** | 42 (36) | 3 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (40% of 42 tok) |
| **`epi`** | **Tier 3** | 41 (31) | 3 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (54% of 41 tok) |
| **`rs`** | **Tier 3** | 15 (13) | 4 | `POS_1` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (47% of 15 tok) |
| **`kia`** | **Tier 3** | 15 (13) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (67% of 15 tok) |
| **`iiii`** | **Tier 2** | 39 (32) | 3 | `POS_1` | `botanical_single` | genre_lock_botanical_single (p=0.00389) | Structurally locked root — genre lock botanical single (51% vs 30% base) |
| **`exaah`** | **Tier 3** | 36 (26) | 3 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 36 tok) |
| **`nere`** | **Tier 3** | 36 (33) | 3 | `POS_8` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (39% of 36 tok) |
| **`adddo`** | **Tier 3** | 36 (29) | 3 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: multi-plant recipe-recurring root (dense_text_starred) |
| **`rm`** | **Tier 3** | 14 (14) | 4 | `POS_3` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (43% of 14 tok) |
| **`xdd`** | **Tier 3** | 14 (14) | 4 | `POS_2` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (57% of 14 tok) |
| **`fa`** | **Tier 3** | 14 (13) | 4 | `POS_6` | `botanical_single` | contextual_domain_hypothesis | Exploratory: botanical single-leaning root (43% of 14 tok) |
| **`inae`** | **Tier 3** | 35 (30) | 3 | `POS_8` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (43% of 35 tok) |
| **`il`** | **Tier 3** | 35 (29) | 3 | `POS_6` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (49% of 35 tok) |
| **`ida`** | **Tier 3** | 33 (29) | 3 | `POS_1` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (58% of 33 tok) |
| **`enah`** | **Tier 3** | 33 (22) | 3 | `POS_4` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (70% of 33 tok) |
| **`reddd`** | **Tier 3** | 13 (13) | 4 | `POS_3` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (62% of 13 tok) |
| **`xl`** | **Tier 3** | 13 (13) | 4 | `POS_5` | `dense_text_starred` | contextual_domain_hypothesis | Exploratory: dense text starred-leaning root (69% of 13 tok) |

