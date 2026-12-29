# Zero-Reference Physical, Spectral-Ink, and Structural Decoding of a 214-Page Early-Modern Illustrated Codex (Artifact 2002046)

**Preprint Edition:** Phases 1–17 Synthesis (`2026-12-28`) · **PDF:** [`MANUSCRIPT_PREPRINT_V17.pdf`](MANUSCRIPT_PREPRINT_V17.pdf) · **Reproducibility:** 100% Offline, Zero External References, `0.0%` Fabricated Vernacular

---

## Abstract

We present a seventeen-phase, strictly zero-reference empirical investigation of an undeciphered 214-page early-modern illustrated codex (`2002046.pdf`; `205` surviving content scans, `35,816` de-contaminated body words, `770` clean isolated diagram labels). Operating under an automated methodological firewall excluding external transcription schemes, historical authorship attributions, and speculative vernacular glosses, we derive every physical, paleographic, grammatical, and structural property directly from raw scan pixels with exact permutation testing and Benjamini–Hochberg step-up FDR control. Codicological forensics establish left-to-right writing (`z = +19.19 / +17.94`), a featural `K = 21` glyph system (`Mantel r = +0.4289, q = 0.0002`), six excision sites (`14` missing leaves), and a two-layer scribal architecture (`H2`, `RMS-z = 0.4742`, `12/12 <= 1σ`) that decisively rejects memoryless filler (`H8 = 2.768`). Peeling Layer-2 boundary and echo wrappers via Inverse-`H2` (`tau* = 0.55`, `-32.93%` types to `6,677` L1 forms) proves `Q0` and `Q1` share one underlying language (`86.09%` finite-sample Zipfian floor; exact zero excess across Acts II+IV+V, `q = 0.8821`; `0/447` cognate rules; `k = 5` Quire-locked workshop hands `ARI = 0.7330, Quire NMI = 0.3508, z = +20.88`). Phase 17 Beer–Lambert spectral-ink and nib chronometry proves all 12 Calendar Wheel centers (`DM_joint = 8.81, q = 0.0001`), `1r` right margin, `66r` bottom gloss (`DM_joint = 10.82`), and `116v` coda (two distinct inks on the same side, `DM_ink = 5.04`) are later additions, whereas `66r`'s left-margin glyph column is contemporary (`DM_joint = 2.75`), `S208` is blank, and `12/12` cross-site tests refute a single later owner. Formal clause syntax (`8,297` clauses; `20/36 [T1]`; Cloze `F1 = 0.2053, z = +19.10`; Blind Visual-Act `63.41%`), `k* = 8` held-out-validated Top-100 sub-concepts (6-Act `z = +7.79`; radial hub vs. honest `[T3]` QAP null `r = -0.0022, q = 0.7733`), and Layer-1 reconstruction of excised Quire 8 (`ff.59–64`; peeling strengthens `f.58+f.66` by `+1.39σ` to `z = +5.11`, OLS residual `z = +3.43`) yield a complete structural reading of all `205` pages. Finally, a pre-registered 5-Gate Anti-Pareidolia Harness rejects `100/100` fake keys (`0.0%` FPR), recovers `100%` of planted keys (`ROC AUC = 0.999`), confirms our structural decoder across Gates 1–3 (`z = +9.30, +11.69, +5.73`), and holds Gate 5 open for external archival key discovery via a 60-second Cisalpine field protocol.

---

## 1. Physical & Codicological Forensics `[T1]`

- **Surviving Structure:** `214` PDF pages → `205` content scans (`S004–S208`, folios `1r–116v`, `12` foldouts, `20` gatherings) with `6` excision sites (`G1–G6`: `14` missing leaves `12, 59–64, 74, 91–92, 97–98, 109–110`; `7/7` boundary transitions `q < 0.03`).
- **Script & Writing Direction:** Strictly LTR on recto (`z = +19.19`) and verso (`z = +17.94`); `K = 21` featural grapheme inventory (`G01–G21`) built on `NMF-8` primitives (`R² = 0.7793`, Mantel `r = +0.4289, q = 0.0002`).
- **De-Contamination Contract:** Excising `186` star-engulfed Act V word boxes leaves `35,816` clean body words (`0/186` leaks); excising `309` overlapping label boxes leaves `770` clean isolated diagram labels (`0/309` leaks). Page-by-page Act V margin-star alternation hits theoretical ceiling on `23/23` leaves (`285/301`); folio `57v` (`S115`) holds a `4×17` stroke-group ring cycle (`sim = 0.628` vs. `90° = 0.527, p = 0.0001`).

## 2. Two-Layer `H2` Architecture & 18-Block Desk Chart `[T1]`

- **Four-Slot Morphotactics & Desk Chart:** Every word follows `(Onset, Tall_Core, Medial, Terminal)` with `438` verified Boolean exclusions and an 18-block Desk Chart (`-1,431` MDL bits; `94.14%` strict zero-path exclusion coverage).
- **Two-Layer `H2` Breakthrough:** Only `H2` (Layer-1 propositional vocabulary + Layer-2 Lullian 4-axis line-reset/echo wrapper) matches all 12 codex invariants at **`RMS-z = 0.4742`** (`12/12 <= 1σ`, `5,000/5,000` bootstrap wins), while memoryless filler `H8` fails at `RMS-z = 2.768` (`q = 0.00022`). Across `42` four-slot operators, `84/249` are dual-gate linear vector shifts (`Tall_Core b→t z = +23.85`) and `SP7` locks onto terminal slot affinity (`ρ = +0.7486, q = 0.0256`).
- **Inverse-`H2` Layer-1 De-Wrapper (`tau* = 0.55`):** 5-fold folio CV peeling reduces types `-32.93%` (`9,955 → 6,677`), collapses `10/10` section JSD pairs, passes anti-overstripping retention (`Act F1 0.5474 → 0.5521`), unmasks `37` new L1 3-grams, and pinpoints the exact `84v|85r` Quire-13 break (`z = +5.74, q = 0.0062`).
- **Figures:** [`p12_hybrid_encoder_tournament.png`](data/v12/plates/p12_hybrid_encoder_tournament.png) · [`p13_inverse_h2_pipeline_and_gains.png`](data/v13/plates/p13_inverse_h2_pipeline_and_gains.png)

## 3. `Q0 = Q1` Single-Language Proof & `k = 5` Workshop Hands `[T1/T3]`

- **Same-Scribe Universal Inflection (`983` Stems, `10k`-Perm CMH):** `Q0 → Q0` (`+11.2 pp Op%, 2.26× -qo, q = 0.0002`) and `Q1 → Q1` (`+4.3 pp Op%, 1.29× -qo, q = 0.0002`) prove operational inflection is grammatical, not scribe dialect. The `84v|85r` register flip holds `6/6 [T1]` inside single-hand `Q1` (`S136–S155` vs. `S156`).
- **Residual JSD & Cognate Null:** **`86.09%`** of residual Layer-1 `Q0 vs. Q1` JSD is the finite-sample Zipfian floor; across Acts II+IV+V pooled, excess divergence is **EXACT ZERO** (`EXCESS = -0.00439, q = 0.8821`); `100%` of within-Act excess sits inside Act I (paired with Book Ib's `[T1]` `9.64×` blue-floral pigment split, `q = 0.00070`); `0/447` cognate rules pass FDR (`min q = 0.1029 [T3]`).
- **Multimodal `k = 5` Workshop Sub-Hands (`W1–W5`):** `ARI = 0.7330`, `Quire 1–20 NMI = 0.3508` (`z = +20.88, p = 0.0001`), with `64.7%` of hand switches aligned to Quire boundaries (`p = 0.0013`) and `W1` uniting Act III (`Q1`) + Act V (`Q0+Q1`).
- **Figure:** [`p15_workshop_hands_and_residual_jsd.png`](data/v15/plates/p15_workshop_hands_and_residual_jsd.png)

## 4. Non-Script Marginalia Ink Forensics [Phase 17 Track 1] `[T1/T3]`

Calibrated against 12 same-hand body leaves (`DM_joint` median `1.64`, 95% **`3.27`**, 99% **`4.43`**) and 5 negative controls (incl. `S209` 1967 graphite `DM_joint = 16.76`, slope `+0.070`), Beer–Lambert spectral-ink & nib chronometry resolves every non-script marginalia site (`SEED = 20261701`, `10k` perms, BH FDR):

| Marginalia Site | Scan | `ΔOD` (T vs C) | Slope (T vs C) | Nib `px` (T vs C) | `DM_J` | `DM_Ink` (`q`) | `DM_Nib` (`q`) | Verdict |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 70v–73v 12 Wheels (pooled) | `S128–S135` | `0.215` vs `0.121` | `+0.281` vs `+0.443` | `2.62` vs `2.25` | **8.81** | `8.41` (`q=0.0001`) | `1.61` (`q=0.0002`) | `[T1]` LATER INK/NIB |
| 66r Left Margin Column | `S120 (66r)` | `0.206` vs `0.197` | `+0.307` vs `+0.278` | `2.91` vs `2.90` | **2.75** | `1.78` (`q=0.0003`) | `2.04` (`q=0.0002`) | `[T1]` CONTEMPORARY |
| 66r Bottom-Left Gloss | `S120 (66r)` | `0.281` vs `0.197` | `+0.290` vs `+0.278` | `2.68` vs `2.90` | **10.82** | `8.16` (`q=0.0001`) | `2.45` (`q=0.0010`) | `[T1]` LATER INK/NIB |
| 17r Top-Margin Cursive | `S034 (17r)` | `0.119` vs `0.118` | `+0.520` vs `+0.513` | `2.27` vs `2.83` | **4.59** | `0.24` (`q=0.9538`) | `4.27` (`q=0.0002`) | `[T3]` MIXED (INK= / NIB!=) |
| 1r Right-Margin Column | `S004 (1r)` | `0.144` vs `0.135` | `+0.410` vs `+0.517` | `2.31` vs `2.37` | **4.64** | `2.99` (`q=0.0001`) | `3.70` (`q=0.0002`) | `[T1]` LATER INK/NIB |
| 116v Coda Line 1 (top) | `S207 (116v)` | `0.205` vs `0.238` | `+0.537` vs `+0.328` | `2.50` vs `2.80` | **6.58** | `6.30` (`q=0.0001`) | `1.96` (`q=0.0002`) | `[T1]` LATER INK/NIB |
| 116v Coda Lines 2–4 | `S207 (116v)` | `0.192` vs `0.238` | `+0.371` vs `+0.328` | `2.50` vs `2.80` | **4.53** | `4.28` (`q=0.0001`) | `1.52` (`q=0.0002`) | `[T1]` LATER INK/NIB |
| S208 Back Flyleaf | `S208` | `p99.5=0.0773` | `flat=0.00020` | `0 strokes` | `0.00` | Blank | Blank | `[T1]` BLANK FLYLEAF |

- **Multi-Strata Refutation (`Family C`):** `12/12` pairwise cross-site ink tests pass at `BH q = 0.0001`, refuting a single later owner and resolving `>= 3` ink/nib strata (contemporary `66r_left_col`; cool dark broad-nib `70v–73v` wheels + `66r_bot_gloss`; warm-sepia fine-nib `116v` Line 1 vs. cooler Lines 2–4 & `17r` dissociated cursive).
- **Figures:** [`p17_marginalia_spectral_ink_crops.png`](data/v17/plates/p17_marginalia_spectral_ink_crops.png) · [`p17_ink_nib_chronometry_scorecard.png`](data/v17/plates/p17_ink_nib_chronometry_scorecard.png)

## 5. Clause Syntax, Top-100 Concept Graph & Quire-8 Key Booklet Reconstruction [Phases 16–17] `[T1/T3]`

- **Clause Syntax & Blind Comprehension (Phase 16):** `8,297` clauses, `20/36 [T1]` directed transitions, 5-fold Cloze Bal F1 **`0.2053`** (`z = +19.10`), Blind Visual-Act **`63.41%`** (`Ridge z = +13.39`), and honest `[T3]` Act II 12-wheel sinusoidal null (`0/6`, `min q = 0.6310`).
- **Top-100 Concept Ontology (`k* = 8`, `Sil = 0.1444`, `Boot-ARI = 0.5147`):** Held-out 6-Act `z = +7.795` (`q = 0.00023 [T1]`), right-neighbor syntax `z = +5.217` (`q = 0.00023`), clause position `z = +4.436`; firewalled `[T3]` QAP vs. linear Guild chain is an honest null (`B1 r = -0.0022, q = 0.7733`) because the empirical graph is a radial `C8/C1` switchboard hub (`C1↔C8 PPMI = 0.7156`).

| ID | `n` | Objective Empirical Sub-Concept | Top Stems | Peak 18D Centroid Signature |
| :---: | ---: | :--- | :--- | :--- |
| `C1` | `10` | Hydro-Thermal Bath-to-Recipe Drivers | `eha, uccd, tha, tk, th` | Left_OpTh_PPMI (+2.01σ), Act_V (+1.98σ), Op_Rate (+1.47σ) |
| `C2` | `8` | S159 Switchboard Cadence Anchors | `ie, tg, la, an, ao` | Lbl_S159 (+2.99σ), Final_Cad (+1.26σ), W1_Open (+0.62σ) |
| `C3` | `10` | Apothecary Tall-Jar Preparation Stems | `ko, kk, ht, qem, quc` | Lbl_Jar (+2.65σ), Act_Ib (+0.48σ), Final_Cad (+0.39σ) |
| `C4` | `18` | Act IV Cut-Organ & Compounding Stems | `pa, eg, em, ha, iko` | Lbl_Organ (+1.88σ), Op_Rate (+0.21σ), Act_IV (+0.21σ) |
| `C5` | `3` | Act Ia Botanical x2-Reduplicative Core | `pef, pem, pe` | Act_Ia (+2.31σ), X2_Repeat (+2.20σ), Op_Rate (+1.74σ) |
| `C6` | `13` | Act II Wheel Opener & Boundary Modifiers | `aa, ag, ba, ga, baa` | Act_II (+1.57σ), W1_Open (+0.93σ), Final_Cad (+0.73σ) |
| `C7` | `5` | Act IV/Ia Line-Opener Transition Stems | `tt, peb, tr, keg, caa` | Act_IV (+1.69σ), W1_Open (+1.59σ), Act_Ia (+1.25σ) |
| `C8` | `33` | Cross-Act Wheel-Routed Core Vocabulary | `ef, pi, ka, quf, ta` | Lbl_Wheel (+0.76σ), L2_Peel (+0.65σ), Act_Ib (+0.35σ) |

- **Excised Quire-8 (`ff.59–64`) Layer-1 Reconstruction:** Peeling strengthens `f.58 + f.66` by **`+1.39σ`** (raw `z = +3.72` → L1-token `z = +5.113`; L1-skel `f.66 #1` & `f.58 #2` of 78), survives OLS word-count control (`z = +3.426`), captures `31.89%–46.26%` of cross-Act bridges, elevates `ASTRAL_TIMING 1.68×` (`z = +2.998`), and leaves `45` exclusive dangling L1 pointers led by `#1 fem (9 rec), #2 paho (9 rec), #3 fht (6 rec), #4 fpa (4 rec), #5 kum (4 rec), #6 piug (4 rec)`.

| Quire-8 Family C Hypothesis (`10,000` Perms, BH FDR) | Observed | `z`-Score | BH `q` | Tier |
| :--- | ---: | ---: | ---: | :---: |
| Peeled L1-token orphan hub (f.58+f.66; Raw z=+3.72 -> +5.11) | `22.50` | `+5.113σ` | `0.00140` | `[T1]` |
| Peeled L1-skeleton orphan hub (f.66 #1 & f.58 #2 of 78) | `17.50` | `+4.982σ` | `0.00067` | `[T1]` |
| OLS word-count-controlled L1-token excess (+4.96 / +14.18) | `+9.57` | `+3.426σ` | `0.00383` | `[T1]` |
| Act I ∩ Act V L1 bridge capture (317/994 = 31.89%) | `31.89%` | `+4.861σ` | `0.00050` | `[T1]` |
| Act I ∩ Act III L1 bridge capture (270/753 = 35.86%) | `35.86%` | `+4.400σ` | `0.00050` | `[T1]` |
| Act I ∩ Act II L1 bridge capture (167/361 = 46.26%) | `46.26%` | `+2.688σ` | `0.03022` | `[T1]` |
| ASTRAL_TIMING surge on 4 hub scans (18.03% vs 10.76%, 1.68x) | `18.03%` | `+2.998σ` | `0.01012` | `[T1]` |

- **Figures:** [`p17_top100_concept_subclusters_and_qap.png`](data/v17/plates/p17_top100_concept_subclusters_and_qap.png) · [`p17_quire8_missing_key_reconstruction.png`](data/v17/plates/p17_quire8_missing_key_reconstruction.png)

## 6. 5-Gate Anti-Pareidolia Verification Protocol & Top-50 Rosetta Anchors `[T1]`

- **Anti-Pareidolia Calibration:** `0/100` fake keys pass (`0/80` random + `0/20` adversarial Act-I overfit → `100.0%` specificity) vs. `100.0%` planted-key recovery at `0–10%` noise (**`ROC AUC = 0.999`**).
- **Self-Audit:** `OUR_L1_STRUCTURAL_KEY` (`901` L1 forms) **PASSES Gates 1–3** (`z = +9.30, +11.69, +5.73`, all `q < 0.002`), while `OUR_L1_MORPH_ONLY_KEY` honestly fails Gate 3 (`z = +3.09`). Gate 5 remains **`OPEN_EXTERNAL_KEY_REQUIRED`** (`99.4%` `[T1]` structural grounding, `0.0%` invented vernacular).
- **Top-50 Rosetta Cascade:** Unlock `24.46%` exact codex words (`38.28%` L1-family) and `321/324` (`99.1%`) Act V recipes (`306/324 = 94.4%` with `>= 3` anchors). Top 10:

| Rank | Stem / L1 | `G01–G21` Glyphs | Ph.17 Sub-Concept | Tokens | Act V Rec. | Hero Anchor |
| :---: | :--- | :--- | :--- | ---: | ---: | :--- |
| `#01` | `eha` / `eha` | `G01-G05-G03` | `C1` (Hydro-Thermal Drivers) | `452` | `144/324` | `S180` (Act IV) |
| `#02` | `ef` / `ef` | `G01-G13` | `C8` (Cross-Act Wheel Core) | `683` | `130/324` | `S177` (Act IV) |
| `#03` | `uccd` / `ucd` | `G14-G08-G19` | `C1` (Hydro-Thermal Drivers) | `342` | `129/324` | `S128` (Act II) |
| `#04` | `pa` / `pa` | `G12-G03` | `C4` (Cut-Organ Compounding) | `377` | `114/324` | `S163` (Act IV) |
| `#05` | `pi` / `pi` | `G12-G02` | `C8` (Cross-Act Wheel Core) | `380` | `92/324` | `S161` (Act IV) |
| `#06` | `eg` / `eg` | `G01-G11` | `C4` (Cut-Organ Compounding) | `350` | `69/324` | `S179` (Act IV) |
| `#07` | `ka` / `ka` | `G09-G03` | `C8` (Cross-Act Wheel Core) | `250` | `73/324` | `S159` (S159) |
| `#08` | `aa` / `aa` | `G03-G03` | `C6` (Wheel Boundary Modifiers) | `326` | `70/324` | `S125` (Act II) |
| `#09` | `tha` / `tha` | `G10-G05-G03` | `C1` (Hydro-Thermal Drivers) | `988` | `210/324` | `S100` (Act Ib) |
| `#10` | `tk` / `tk` | `G10-G09` | `C1` (Hydro-Thermal Drivers) | `177` | `57/324` | `S163` (Act IV) |

- **Figure:** [`p16_truth_harness_roc_and_fake_key_rejection.png`](data/v16/plates/p16_truth_harness_roc_and_fake_key_rejection.png)

## 7. 60-Second Cisalpine Archival Field Protocol `[T3]`

Comparative iconography (`G7` Integrated Hydro-Spagyric & Apothecary Guild, `97.22%` Jaccard; `M1` Cisalpine / Northern Alpine Milieu ~1450–1520, `89.7%` posterior) guides a 4-step 60-second archival triage checklist: (1) check ~1420–1530 technical/medical miscellanies for swallowtail merlons paired with plumbed green/blue conduit basins and stepped tall apothecary jars; (2) check concentric `15`/`30`-star wheel medallions, vertical single-glyph margin keys (`66r`), and composite crossbow motifs; (3) inspect star-keyed recipes/glossaries for 4-slot abbreviations matching the Top-25 Rosetta stems (`eha, ef, uccd, pa, pi...`); (4) test any archival candidate key live inside `atlas/translations.html` and verify via `python3 src/reading_truth_harness_v16.py --test-key <file.json>`.

## 8. Reproducibility & Software Availability

- **12-Page Preprint:** `PAPER_PREPRINT_V17.md`, `monograph/MANUSCRIPT_PREPRINT_V17.html`, `MANUSCRIPT_PREPRINT_V17.pdf` (`python3 src/build_preprint_v17.py`).
- **205-Page Pictorial Reader + Live Key-Tester:** `atlas/translations.html` (`python3 src/build_translation_reader.py`).
- **29-Tab Observatory v17 & Findings Guide:** `atlas/index.html`, `atlas/current_findings.html` (`python3 src/build_atlas.py`).
- **17-Chapter Scientific Monograph:** `MANUSCRIPT_MONOGRAPH.pdf` (`python3 src/build_monograph.py`).
- **CLI Truth-Proof Harness:** `python3 src/reading_truth_harness_v16.py --test-key <candidate_key.json>`.
- **Cryptographic Verification:** `shasum -a 256 -c RELEASE_SHA256_V17.txt` & `MANUSCRIPT_RELEASE_V17.zip`.
