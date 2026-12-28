# Phase 18 Track #1: Peeled Layer-1 Syllabic, Phonemic & Featural Sound-Value Cryptanalysis

**Generated (UTC):** `2026-12-28T05:13:05Z` | **Seed:** `20261801` | **Restarts:** `24` | **Null Permutations:** `10,000` + Exact BH Step-Up FDR

## 1. Executive Summary & Honest Cryptographic Verdict

> **Headline Verdict (`T1_T3_COMPOSITIONAL_OPERATORS_NOT_TRANSPARENT_SYLLABARY`):** DECISIVE CRYPTOGRAPHIC DISTINCTION [T1/T3]: The exact same 24-restart solver recovers 89.5% exact (94.5% token-weighted) slot sound values on the Layer-2-wrapped Planted 4-Slot ROM Control (z_unif=+15.13, 24-restart agree=93.5%, H_slot=0.197 bits, lex=30.3%), yet achieves 0/14 Dual-Gate Sound Locks on the Real Peeled Layer-1 Manuscript. Although Layer-1 peeling improves cross-entropy over Unpeeled Raw Surface by +0.0403 bits/sym and aligns 4-slot CV transitions above shuffled nulls (z_fm=+5.27), independent restarts scatter across degenerate optima (best S2 H_slot=1.785 bits/slot, agree=51.8%, lex=5.32%), and NMF-8 featural constraints degrade fit by +0.6843 bits/sym — proving the 4 slots act as compositional/taxonomic operators rather than a transparent phonetic syllabary.

| Benchmark | Exact Slot Recovery | Tok-Weighted Recovery | Held-Out `H3` (b/sym) | `z_uniform` | `z_freq_matched` | `BH q_fm` | Held-Out Lexicon Hit | 24-Restart Agree | Posterior `H_slot` | Dual-Gate Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `PLANTED_S2_ROM` | 89.5% | 94.5% | `3.0504` | `+15.13` | `+7.84` | `0.0001` | `30.30%` | `93.5%` | `0.197 b` | `[T1] CALIBRATION_LOCK` |
| `PLANTED_S1_ROM` | 100.0% | 100.0% | `2.9025` | `+19.16` | `+9.31` | `0.0001` | `57.03%` | `100.0%` | `0.000 b` | `[T1] CALIBRATION_LOCK` |
| `RAW_S1_ROM` | — | — | `4.2398` | `+7.98` | `+5.56` | `0.0001` | `2.41%` | `56.1%` | `1.705 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `RAW_S1_VOL` | — | — | `4.3202` | `+7.94` | `+4.91` | `0.0001` | `3.34%` | `60.5%` | `1.540 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `RAW_S1_DEU` | — | — | `4.3149` | `+8.14` | `+4.99` | `0.0001` | `2.52%` | `38.9%` | `2.232 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S1_ROM` | — | — | `4.1710` | `+7.18` | `+5.10` | `0.0001` | `4.42%` | `53.2%` | `1.708 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S1_VOL` | — | — | `4.3407` | `+6.69` | `+4.20` | `0.0001` | `7.13%` | `48.2%` | `1.819 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S1_DEU` | — | — | `4.2423` | `+7.64` | `+4.95` | `0.0001` | `5.31%` | `42.9%` | `2.141 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S2_ROM` | — | — | `3.1482` | `+6.98` | `+5.27` | `0.0001` | `5.32%` | `51.8%` | `1.785 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S2_VOL` | — | — | `3.2783` | `+6.66` | `+5.89` | `0.0001` | `5.34%` | `44.9%` | `2.000 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S2_DEU` | — | — | `3.1935` | `+7.23` | `+5.45` | `0.0001` | `6.87%` | `49.5%` | `1.845 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S2C_ROM` | — | — | `3.1666` | `+6.70` | `+4.78` | `0.0001` | `5.99%` | `47.2%` | `1.912 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S2C_VOL` | — | — | `3.2917` | `+6.29` | `+6.23` | `0.0001` | `6.89%` | `42.4%` | `2.044 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S3_ROM` | — | — | `4.9616` | `+2.68` | `+2.65` | `0.0032` | `1.11%` | `81.5%` | `0.645 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |
| `L1_S3_VOL` | — | — | `5.0777` | `+2.37` | `+2.08` | `0.0258` | `2.37%` | `89.1%` | `0.376 b` | `[T1] NULL_REJECTED` |
| `L1_S3_DEU` | — | — | `4.7677` | `+3.88` | `+3.51` | `0.0007` | `1.93%` | `84.5%` | `0.669 b` | `[T1/T3] DEGENERATE_PHONOTACTIC` |

## 2. Corpus Hygiene, Bit-Exact Inverse-H2 Parity & Held-Out Split `[T1]`

- **De-Contaminated Body Corpus:** Exact `35,816` clean body words across `205` scans (`S004..S208`), excluding all `186` star-engulfed Act V word IDs from `data/v9/memory/flagged_tokens.csv`.
- **Clean Isolated Diagram Labels:** Exact `770` labels (`coverage < 0.80` in `data/v9/diagrams/coordinate_audit.csv`).
- **Bit-Exact Phase 13 Inverse-`H2` Layer-1 Stream (`tau* = 0.55`, `beta_bi = 0.45`):** Exact `6,677` clean Layer-1 types (down from `9,955` raw types), with `action_counts` verified bit-for-bit against `data/v13/inverse_h2.json`.
- **Strict Stratified 60/40 Folio Split (`data/v16/reading_truth_harness.json`):** Exact `122` train scans (`21,615` tokens) for all 24-restart SA+2-opt fitting, and `83` completely untouched test scans (`14,201` tokens) for out-of-sample cross-entropy, lexicon hit rate, and `10,000`-permutation null testing.
- **Firewall-Clean ~1500 Reference Registers:**
  - `ROM` (*Learned Article-less Romance / Early-Modern Compendium Register*): `4,153` tokens, `1,844` types, native `H3 = 2.7743` b/sym.
  - `VOL` (*Cisalpine / Po-Valley Vernacular Register / Volgare*): `3,770` tokens, `1,137` types, native `H3 = 2.5968` b/sym.
  - `DEU` (*Upper-Germanic Guild Vernacular*): `3,347` tokens, `1,256` types, native `H3 = 2.5720` b/sym.

## 3. Mandatory Planted Positive Control Calibration `[T1]`

Before touching the real manuscript, the exact same 24-restart Simulated Annealing + exhaustive 2-opt solver was calibrated on a real held-out `ROM` apothecary corpus encoded through a secret 4-slot syllabic/tachygraphic cipher (`Onset [15]`, `Tall_Core [6]`, `Medial [15]`, `Terminal [21]`), wrapped with simulated Layer-2 boundary and adjacent-word echo noise (`523` events), and peeled blindly via unsupervised Inverse-`H2` (`275` peels):

- **Planted 4-Slot Control (`PLANTED_S2_ROM`):** Exact recovery = **`89.5%` (`51/57`)**, token-weighted recovery = **`94.5%`**, held-out `z_uniform = +15.13`, `z_freq_matched = +7.84`, held-out lexicon hit = **`30.30%`** (`50.03%` against full `ROM` lexicon), 24-restart modal agreement = **`93.5%`**, mean posterior entropy = **`0.197` bits/slot**.
- **Per-Slot Calibration Breakdown:** `Onset = 86.7%` (`H=0.000b`), `Tall_Core = 100.0%` (`H=0.000b`), `Medial = 100.0%` (`H=0.000b`), `Terminal = 81.0%` (`H=0.534b`).
- **Companion 1-to-1 Control (`PLANTED_S1_ROM`):** Exact recovery = **`100.0%`**, `24`-restart agreement = **`100.0%`**, `H_slot = 0.000` bits, held-out lexicon hit = **`57.03%`**.

## 4. Real Manuscript Sound-Value Attacks (`S1`, `S2`, `S2C`, `S3` × `ROM / VOL / DEU`)

### 4.1 Layer-1 Peeling Lift (`RAW_S1` vs `L1_S1`) `[T1]`

| Register | Raw `H3_test` | Peeled L1 `H3_test` | Peeling Gain (`ΔH3`) | Raw Lex % | L1 Lex % | Raw `H_slot` | L1 `H_slot` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ROM` | `4.2398` | `4.1710` | `+0.0688` b/s | `2.41%` | `4.42%` | `1.705 b` | `1.708 b` |
| `VOL` | `4.3202` | `4.3407` | `-0.0205` b/s | `3.34%` | `7.13%` | `1.540 b` | `1.819 b` |
| `DEU` | `4.3149` | `4.2423` | `+0.0726` b/s | `2.52%` | `5.31%` | `2.232 b` | `2.141 b` |

### 4.2 Regime S3 (`Featural Stroke-Phonetic`, NMF-8 Constrained) `[T1]`

Constraining visually similar `NMF-8` stroke-sharing glyphs (`data/v12/stroke_abugida.json`: `SP1..SP8`) to share articulatory manner/place classes **strictly degrades** held-out generalization across all three ~1500 registers:

- **`L1_S3_ROM`:** `H3_test = 4.9616` vs unconstrained `S1` `4.1710` (featural penalty = **`+0.7906` b/sym**), held-out lexicon hit = `1.11%`, `H_slot = 0.645` bits.
- **`L1_S3_VOL`:** `H3_test = 5.0777` vs unconstrained `S1` `4.3407` (featural penalty = **`+0.7370` b/sym**), held-out lexicon hit = `2.37%`, `H_slot = 0.376` bits.
- **`L1_S3_DEU`:** `H3_test = 4.7677` vs unconstrained `S1` `4.2423` (featural penalty = **`+0.5254` b/sym**), held-out lexicon hit = `1.93%`, `H_slot = 0.669` bits.

### 4.3 Targeted Inflectional & Compound Ending Audit (`-cd`, `-qo`, `-n`, `-m`) `[T1/T3]`

| L1 Ending | L1 Count (% Corpus) | Best `[T3]` `ROM` Ending | 24-Restart Agreement | Posterior `H_slot` | Top-3 Restart Candidates |
|---|---:|---|---:|---:|---|
| `-cd` | `2,365` (`6.60%`) | `-nem` | `50.0%` | `2.292 b` | `-nem` (12/24), `-um` (4/24), `-is` (2/24) |
| `-qo` | `1,793` (`5.01%`) | `-mat` | `25.0%` | `3.126 b` | `-lis` (6/24), `-mat` (4/24), `-nis` (3/24) |
| `-n` | `722` (`2.02%`) | `-a` | `25.0%` | `2.959 b` | `-ae` (6/24), `-s` (4/24), `-am` (3/24) |
| `-m` | `1,196` (`3.34%`) | `-s` | `41.7%` | `2.336 b` | `-s` (10/24), `-t` (4/24), `-m` (4/24) |
| `-a` | `7,129` (`19.90%`) | `-um` | `87.5%` | `0.544 b` | `-um` (21/24), `-is` (3/24) |
| `-o` | `3,891` (`10.86%`) | `-at` | `41.7%` | `2.158 b` | `-is` (10/24), `-at` (6/24), `-um` (3/24) |

Promoting `-cd` and `-qo` to dedicated atomic inflectional terminal ligatures (`S2C`) confirms non-uniqueness: in `ROM`, `-cd -> -em` (`H = 2.486` bits, agree `33.3%`) and `-qo -> -am` (`H = 2.688` bits); in `VOL`, `-cd -> -no` (`H = 2.688` bits) and `-qo -> -la` (`H = 3.068` bits).

## 5. Highest-Scoring `[T3 HYPOTHESIS]` 4-Slot Syllabic Table (`ROM`) with Exact Posterior Equivocation

> **Epistemic Warning:** Because `L1_S2_ROM` fails the Dual-Gate Sound-Lock criterion (mean `H_slot = 1.785` bits/slot, agreement `51.8%`, lexicon hit `5.32%`), the table below is published strictly as a **non-unique `[T3 HYPOTHESIS]` baseline**, NOT a phonetic decipherment.

### Onset Slot (`L1_S2_ROM` — Mean Agree `51.7%`, Mean `H_slot = 1.736` bits)

| Glyph | `GID` | L1 Slot Count | Best `[T3]` Sound | Modal `[T3]` Sound | 24-Restart Agree | Posterior `H_slot` | Phase 13 Functional Role |
|---|---|---:|---|---|---:|---:|---|
| `e` | `G01` | `6,408` | `'ca'` | `'ca'` | `54.2%` | `1.382 b` | Operational Clause Prefix |
| `a` | `G03` | `4,223` | `'in'` | `'de'` | `54.2%` | `1.196 b` | Citation-Nominal Line-Start Tag |
| `i` | `G02` | `3,125` | `'de'` | `'re'` | `33.3%` | `2.084 b` | Citation-Nominal Catalog Prefix |
| `q` | `G06` | `2,605` | `'vi'` | `'vi'` | `41.7%` | `2.132 b` | Line-End Boundary Onset |
| `h` | `G05` | `1,653` | `'re'` | `'re'` | `20.8%` | `2.919 b` | Modal Register Switcher Prefix |
| `u` | `G14` | `1,132` | `'co'` | `'co'` | `45.8%` | `2.234 b` | Operational Clause Prefix |
| `g` | `G11` | `1,071` | `'a'` | `'re'` | `41.7%` | `1.986 b` | Recipe & Line-Start Initiator Prefix |
| `l` | `G16` | `550` | `'e'` | `'e'` | `37.5%` | `2.298 b` | Operational Line-Start Prefix |
| `o` | `G04` | `544` | `'ma'` | `'a'` | `37.5%` | `1.848 b` | Operational Line-Start Prefix |
| `c` | `G08` | `539` | `'i'` | `'i'` | `58.3%` | `1.749 b` | Citation-Nominal Line-Start Tag |
| `r` | `G15` | `495` | `'sa'` | `'sa'` | `45.8%` | `2.151 b` | Citation-Nominal Line-Start Tag |
| `n` | `G17` | `157` | `'m'` | `'m'` | `62.5%` | `1.643 b` | Citation-Nominal Line-Start Tag |
| `w` | `G20` | `99` | `'o'` | `'o'` | `75.0%` | `1.041 b` | Citation-Nominal Line-Start Tag |
| `d` | `G19` | `38` | `'r'` | `'r'` | `70.8%` | `1.123 b` | Citation-Nominal Line-Start Tag |
| `m` | `G21` | `21` | `'v'` | `'v'` | `95.8%` | `0.250 b` | Citation-Nominal Catalog Prefix |

### Tall_Core Slot (`L1_S2_ROM` — Mean Agree `66.7%`, Mean `H_slot = 0.891` bits)

| Glyph | `GID` | L1 Slot Count | Best `[T3]` Sound | Modal `[T3]` Sound | 24-Restart Agree | Posterior `H_slot` | Phase 13 Functional Role |
|---|---|---:|---|---|---:|---:|---|
| `t` | `G10` | `5,318` | `'p'` | `'p'` | `58.3%` | `0.980 b` | Operational Thermal Core Driver |
| `k` | `G09` | `5,202` | `'s'` | `'c'` | `50.0%` | `1.207 b` | Paragraph-Opener Tall Switcher |
| `p` | `G12` | `5,201` | `'d'` | `'d'` | `37.5%` | `1.561 b` | Cross-Act Modal Tall Switcher |
| `b` | `G07` | `4,933` | `'c'` | `'s'` | `54.2%` | `1.601 b` | Recipe-Start & Catalog Tall Initiator |
| `f` | `G13` | `3,773` | `'t'` | `'t'` | `100.0%` | `0.000 b` | Operational Thermal Core Driver |
| `s` | `G18` | `785` | `'f'` | `'f'` | `100.0%` | `0.000 b` | Paragraph-Opener Tall Switcher |

### Medial Slot (`L1_S2_ROM` — Mean Agree `57.5%`, Mean `H_slot = 1.634` bits)

| Glyph | `GID` | L1 Slot Count | Best `[T3]` Sound | Modal `[T3]` Sound | 24-Restart Agree | Posterior `H_slot` | Phase 13 Functional Role |
|---|---|---:|---|---|---:|---:|---|
| `h` | `G05` | `5,066` | `'r'` | `'r'` | `50.0%` | `1.325 b` | Medial Root Nucleus |
| `i` | `G02` | `4,350` | `'i'` | `'i'` | `66.7%` | `1.351 b` | Medial Root Nucleus |
| `c` | `G08` | `4,107` | `'n'` | `'n'` | `62.5%` | `1.643 b` | Medial Root Nucleus |
| `a` | `G03` | `3,110` | `'e'` | `'e'` | `45.8%` | `2.234 b` | Medial Root Nucleus |
| `e` | `G01` | `3,044` | `'u'` | `'u'` | `66.7%` | `1.189 b` | Medial Root Nucleus |
| `q` | `G06` | `2,442` | `'m'` | `'l'` | `29.2%` | `2.818 b` | Medial Root Nucleus |
| `u` | `G14` | `2,072` | `'a'` | `'a'` | `33.3%` | `2.485 b` | Medial Root Nucleus |
| `r` | `G15` | `670` | `'b'` | `'b'` | `41.7%` | `2.138 b` | Medial Root Nucleus |
| `g` | `G11` | `625` | `'l'` | `'m'` | `41.7%` | `2.190 b` | Medial Root Nucleus |
| `l` | `G16` | `420` | `'h'` | `'h'` | `62.5%` | `1.643 b` | Medial Root Nucleus |
| `n` | `G17` | `292` | `'o'` | `'o'` | `70.8%` | `1.123 b` | Medial Root Nucleus |
| `o` | `G04` | `238` | `'g'` | `'g'` | `37.5%` | `2.385 b` | Medial Root Nucleus |
| `w` | `G20` | `151` | `'v'` | `'v'` | `70.8%` | `1.158 b` | Medial Root Nucleus |
| `d` | `G19` | `44` | `'x'` | `'x'` | `91.7%` | `0.414 b` | Medial Root Nucleus |
| `m` | `G21` | `35` | `'q'` | `'q'` | `91.7%` | `0.414 b` | Medial Root Nucleus |

### Terminal Slot (`L1_S2_ROM` — Mean Agree `43.6%`, Mean `H_slot = 2.183` bits)

| Glyph | `GID` | L1 Slot Count | Best `[T3]` Sound | Modal `[T3]` Sound | 24-Restart Agree | Posterior `H_slot` | Phase 13 Functional Role |
|---|---|---:|---|---|---:|---:|---|
| `a` | `G03` | `5,994` | `'um'` | `'um'` | `87.5%` | `0.544 b` | Modal Inflection Terminal |
| `o` | `G04` | `3,810` | `'at'` | `'is'` | `41.7%` | `2.158 b` | Operational Action Terminal |
| `i` | `G02` | `2,948` | `'is'` | `'at'` | `41.7%` | `1.784 b` | Citation-Nominal Catalog Terminal |
| `d` | `G19` | `2,872` | `'em'` | `'em'` | `50.0%` | `2.292 b` | Operational Action Terminal |
| `e` | `G01` | `2,540` | `'us'` | `'us'` | `54.2%` | `1.882 b` | Citation-Nominal Catalog Terminal |
| `g` | `G11` | `2,027` | `'t'` | `'am'` | `33.3%` | `2.685 b` | Modal Inflection Terminal |
| `c` | `G08` | `1,317` | `'ae'` | `'es'` | `33.3%` | `2.542 b` | Citation-Nominal Catalog Terminal |
| `f` | `G13` | `1,208` | `'m'` | `'m'` | `54.2%` | `2.216 b` | Operational Action Terminal |
| `m` | `G21` | `1,181` | `'s'` | `'s'` | `41.7%` | `2.336 b` | Modal Inflection Terminal |
| `b` | `G07` | `858` | `'am'` | `'it'` | `41.7%` | `2.467 b` | Citation-Nominal Cadence Closer |
| `k` | `G09` | `806` | `'er'` | `'er'` | `45.8%` | `2.234 b` | Line-End Cadence Closer |
| `h` | `G05` | `774` | `'ur'` | `'ur'` | `33.3%` | `1.947 b` | Citation-Nominal Cadence Closer |
| `r` | `G15` | `723` | `'as'` | `'ae'` | `29.2%` | `3.016 b` | Citation-Nominal Catalog Terminal |
| `n` | `G17` | `680` | `'a'` | `'ae'` | `25.0%` | `2.959 b` | Citation-Nominal Cadence Closer |
| `l` | `G16` | `562` | `'e'` | `'e'` | `25.0%` | `3.209 b` | Citation-Nominal Cadence Closer |
| `u` | `G14` | `497` | `'es'` | `'a'` | `29.2%` | `2.447 b` | Citation-Nominal Cadence Closer |
| `q` | `G06` | `424` | `'o'` | `'o'` | `41.7%` | `2.273 b` | Line-End Cadence Closer |
| `t` | `G10` | `394` | `'os'` | `'os'` | `33.3%` | `2.689 b` | Operational Action Terminal |
| `p` | `G12` | `393` | `'it'` | `'it'` | `33.3%` | `1.922 b` | Citation-Nominal Catalog Terminal |
| `w` | `G20` | `113` | `'r'` | `'r'` | `70.8%` | `1.043 b` | Citation-Nominal Cadence Closer |
| `s` | `G18` | `46` | `'i'` | `'i'` | `70.8%` | `1.206 b` | Citation-Nominal Cadence Closer |

## 6. Visual Plates & Artifacts

- **Plate 1:** [`p18_syllabic_sound_mcmc_and_control.png`](data/v18/plates/p18_syllabic_sound_mcmc_and_control.png) — 4-panel calibration, 24-restart convergence vs. equivocation, Raw-to-L1 peeling lift, and `10,000`-perm BH FDR scorecard.
- **Plate 2:** [`p18_best_slot_phonetic_grid_and_equivocation.png`](data/v18/plates/p18_best_slot_phonetic_grid_and_equivocation.png) — Real `G01–G21` 4-slot `[T3 HYPOTHESIS]` grid with per-glyph posterior entropy bars and honest verdict box.
- **JSON Artifact:** [`data/v18/sound_value_attack.json`](data/v18/sound_value_attack.json) — Atomic compact JSON (`< 2.0 MB`) with all verified metrics and FDR records.
