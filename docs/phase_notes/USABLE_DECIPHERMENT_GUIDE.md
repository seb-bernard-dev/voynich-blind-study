# Usable Decipherment Guide (Phase 3 — Viterbi v3)

> **Phase 5 Capstone Available:** For the final **5-Act Story, 1,000-Twin Semantic Payload Proof (`+0.0263 b/w`, `99.9%` posterior)**, and **Observatory v5** Live 4D Slot-Grid Synthesizer, see [THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md](file:///Users/sebastienbernard/manuscrpipt/THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md) ([atlas/index.html](file:///Users/sebastienbernard/manuscrpipt/atlas/index.html)). **Phase 4 Update Available:** For 2D whole-word prototype denoising (`corpus_v4`: `-12.82%` unique types), line-reset de-drifting (`10/10` regime collapse `q = 0.0002`, `25` masked Kasiski 3-grams), volvelle null (`0/315`), `438` Boolean slot-exclusion axioms, internal cribs, and held-out MCMC cipher benchmarks, see [NEW_LOGIC_AND_CRYPTANALYSIS.md](file:///Users/sebastienbernard/manuscrpipt/NEW_LOGIC_AND_CRYPTANALYSIS.md).

> **Strict Tabula Rasa & Epistemic Contract:** Every symbol, grammatical rule, cross-folio link, and `[T1]`/`[T2]`/`[T3]` badge in this guide derives 100% empirically from `2002046.pdf` with zero external dictionaries, zero historical hypotheses, and zero outside transcription alphabets. **`[T1]`** = verified `5,000`-permutation BH FDR `q < 0.05` (with exact `family`, `metric`, `obs`, `null_mean`, `p`, `q`, `n`); **`[T2]`** = empirical structural/distributional lock; **`[T3]`** = exploratory working reading.

**Corpus Snapshot (frozen K=21):** `205` content scans (`1r`–`116v`), `36,002` v3 tokens, `1,079` harvested pure-ink diagram labels, `28,769` operational phrase chunks, `1,580` intra-paragraph entity state chains, **`3`** verified BH FDR `q < 0.05` cross-section hyperlinks (+ `10` near-threshold `q < 0.15` candidates).  
**Dictionary Tier Tally (`grounded_semantics_v3.json`, `430` entries):** **`[T1]` = 29** (`14` prefixes, `6` suffixes, `5` particles, `4` stems) | **`[T2]` = 131** | **`[T3]` = 270**.  
**MC Type-I Calibration (`n=5000`, `alpha=0.05`):** `rand=0.0506`, `strict=0.0414`, `FWER(50 tests)=0.059`, `calibrated_ok=True`.

---

## Part 1: Proven `Tier 1` (`BH FDR q < 0.05`) Grammatical & Grounded Laws

All **29** dictionary entries below survived `5,000`-permutation Benjamini-Hochberg FDR `q < 0.05` against exact empirical corpus nulls in `grounded_semantics_v3.json` (zero promotions):

| Category | Form | Direction | Functional Role | Family | Metric | Obs | Null | p | BH q | n |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `prefixes` | **`eh`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0536 | 0.0518 | 0.0002 | **0.0007** | 26119 |
| `prefixes` | **`l`** `[T1]` | `label_nominal` | Citation Nominal Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0078 | 0.0084 | 0.0002 | **0.0007** | 26119 |
| `prefixes` | **`o`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0215 | 0.0207 | 0.0002 | **0.0007** | 26119 |
| `prefixes` | **`p`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0398 | 0.0386 | 0.0002 | **0.0007** | 26119 |
| `prefixes` | **`th`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0465 | 0.0445 | 0.0002 | **0.0007** | 26119 |
| `prefixes` | **`ef`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0173 | 0.0166 | 0.0004 | **0.0008** | 26119 |
| `prefixes` | **`k`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0299 | 0.0291 | 0.0004 | **0.0008** | 26119 |
| `prefixes` | **`tk`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0110 | 0.0105 | 0.0004 | **0.0008** | 26119 |
| `prefixes` | **`b`** `[T1]` | `label_nominal` | Citation Nominal Prefix | `rosetta_prefix_lenmatched` | `length_matched_para_vs_label` | 0.0267 | 0.0277 | 0.0002 | **0.0009** | 26119 |
| `suffixes` | **`b`** `[T1]` | `label_nominal` | Nominal Citation / Case Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0129 | 0.0140 | 0.0002 | **0.0009** | 26119 |
| `suffixes` | **`i`** `[T1]` | `label_nominal` | Nominal Citation / Case Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0113 | 0.0123 | 0.0002 | **0.0009** | 26119 |
| `suffixes` | **`n`** `[T1]` | `label_nominal` | Nominal Citation / Case Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0136 | 0.0141 | 0.0002 | **0.0009** | 26119 |
| `suffixes` | **`qo`** `[T1]` | `paragraph_operational` | Operational Aspect / State Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0512 | 0.0500 | 0.0002 | **0.0009** | 26119 |
| `prefixes` | **`pe`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0114 | 0.0109 | 0.0008 | **0.0012** | 26119 |
| `prefixes` | **`t`** `[T1]` | `paragraph_operational` | Operational Verb / Process Prefix | `rosetta_prefix_codex` | `para_int_vs_label_rate` | 0.0247 | 0.0240 | 0.0008 | **0.0012** | 26119 |
| `prefixes` | **`g`** `[T1]` | `label_nominal` | Citation Nominal Prefix | `rosetta_prefix_paired` | `within_page_paired_para_vs_label` | 0.0199 | 0.0207 | 0.0004 | **0.0036** | 18095 |
| `suffixes` | **`g`** `[T1]` | `label_nominal` | Nominal Citation / Case Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0124 | 0.0128 | 0.0014 | **0.0042** | 26119 |
| `suffixes` | **`r`** `[T1]` | `label_nominal` | Nominal Citation / Case Suffix | `rosetta_suffix_lenmatched` | `length_matched_para_vs_label` | 0.0042 | 0.0044 | 0.0014 | **0.0042** | 26119 |
| `prefixes` | **`i`** `[T1]` | `label_nominal` | Citation Nominal Prefix | `rosetta_prefix_lenmatched` | `length_matched_para_vs_label` | 0.0535 | 0.0543 | 0.0016 | **0.0048** | 26119 |
| `prefixes` | **`q`** `[T1]` | `label_nominal` | Citation Nominal Prefix | `rosetta_prefix_lenmatched` | `length_matched_para_vs_label` | 0.0384 | 0.0391 | 0.0024 | **0.0054** | 26119 |
| `particles` | **`a`** `[T1]` | `paragraph_operational` | Clause-Interior Function Particle | `rosetta_particle_paired` | `within_page_paired_para_vs_label` | 0.0313 | 0.0287 | 0.0002 | **0.0080** | 18095 |
| `top_350_stems` | **`a`** `[T1]` | `paragraph_operational` | Operational Clause Stem | `rosetta_stem_codex` | `para_int_vs_label_rate` | 0.0274 | 0.0263 | 0.0002 | **0.0080** | 26119 |
| `top_350_stems` | **`iqo`** `[T1]` | `paragraph_operational` | Operational Clause Stem | `rosetta_stem_codex` | `para_int_vs_label_rate` | 0.0161 | 0.0155 | 0.0002 | **0.0080** | 26119 |
| `top_350_stems` | **`ta`** `[T1]` | `label_nominal` | Nominal / Citation Stem | `rosetta_stem_codex` | `para_int_vs_label_rate` | 0.0019 | 0.0024 | 0.0002 | **0.0080** | 26119 |
| `particles` | **`c`** `[T1]` | `label_nominal` | Standalone Label / Tag Token | `rosetta_particle_codex` | `para_int_vs_label_rate` | 0.0017 | 0.0019 | 0.0010 | **0.0200** | 26119 |
| `particles` | **`i`** `[T1]` | `paragraph_operational` | Clause-Interior Function Particle | `rosetta_particle_paired` | `within_page_paired_para_vs_label` | 0.0085 | 0.0078 | 0.0016 | **0.0320** | 18095 |
| `particles` | **`k`** `[T1]` | `paragraph_operational` | Clause-Interior Function Particle | `rosetta_particle_paired` | `within_page_paired_para_vs_label` | 0.0111 | 0.0104 | 0.0028 | **0.0373** | 18095 |
| `particles` | **`p`** `[T1]` | `paragraph_operational` | Clause-Interior Function Particle | `rosetta_particle_paired` | `within_page_paired_para_vs_label` | 0.0079 | 0.0074 | 0.0044 | **0.0440** | 18095 |
| `top_350_stems` | **`i`** `[T1]` | `paragraph_operational` | Operational Clause Stem | `rosetta_stem_paired` | `within_page_paired_para_vs_label` | 0.0085 | 0.0078 | 0.0008 | **0.0480** | 18095 |

### 1.1 Experiment 1 — Static Diagram Labels vs. Operational Clauses (Bidirectional Rosetta Contrast)
- Sample: `1153` static diagram-label words vs `24966` clause-interior paragraph words across `156` paired pages (`vocab_jaccard=0.0327`). All OOV label words are parsed with the exact same `parse_any_word()` stripping rule as paragraph words.
- **Bidirectional Affix Split (length-matched BH FDR `q < 0.05`):** Operational prefixes (`eh, th, p, k, t, o, ef, pe, tk`) vs nominal prefixes (`i, q, b, g, l`); operational suffixes (`qo`) vs nominal suffixes (`b, n, g, i, r`). Loop-stem opener (`G10 't'`, `4o` ligature) is operational-enriched in both codex-wide and length-matched checks; `17/21` initial graphemes replicate direction in `corpus_v3` `diagram_label` (`n=233`).

### 1.2 Experiment 2 — Object-Class, Same-Spread Minimal Pairs & Botanical Visual Traits
- **Object-Class FDR Significant:** **`4`** (`{'obj_class_prefixes': 1, 'obj_class_suffixes': 0, 'obj_class_initials': 3, 'obj_class_stems': 0, 'jar_vs_root_contrast': 0}`; `botanical_tag` enriched `q` prefix `8.8% vs 1.9%, q = 0.0216` plus `obj_class_initials`: enriched `q`, `p`, depleted `t`, `q = 0.012`). Same-spread minimal pairs: **`75`** (`32` cross-role).
- **Botanical Visual-Trait Grounding (`n=101` pages):** **`0` FDR-significant** (honest near-threshold non-T1 correlations only; closest `q ~ 0.08`).

### 1.3 Experiment 3 — Codex Cross-Section Hyperlink Graph
- Rare-stem universe: `M = 1391` stems (`df [2, 18]`), `455` cross-section rare bigrams.
- Verified BH FDR `q < 0.05` hyperlinks: **`3`** (`S112<->S179` (8.88x, q=0.0413); `S123<->S190` (7.12x, q=0.0203); `S124<->S064` (11.71x, q=0.0330)). Near-threshold (`0.05 <= q < 0.15`, **non-T1**): `10` pairs listed separately in Part 3.

### 1.4 Experiment 4 — Compound Recipe Multiplexing Test (Honest Reversal / Null)
| Test | n(A) | n(B) | Mean A | Mean B | Diff | Cohen d | p | BH q | FDR < 0.05 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `starred_vs_bot_sig_stems` | 107 | 75 | 5.89 | 6.55 | -0.66 | -0.28 | 0.0704 | **0.1408** | `NO` |
| `jar_vs_bot_sig_stems` | 9 | 75 | 6.56 | 6.55 | 0.01 | 0.00 | 1.0000 | **1.0000** | `NO` |
| `starred_vs_bot_home_bots` | 107 | 75 | 9.74 | 11.71 | -1.97 | -0.42 | 0.0056 | **0.0168** | `YES` |
| `jar_vs_bot_home_bots` | 9 | 75 | 10.89 | 11.71 | -0.82 | -0.16 | 0.6575 | **0.7890** | `NO` |
| `starred_vs_bot_rare_bots` | 107 | 75 | 2.96 | 4.31 | -1.34 | -0.53 | 0.0010 | **0.0060** | `YES` |
| `jar_vs_bot_rare_bots` | 9 | 75 | 3.56 | 4.31 | -0.75 | -0.27 | 0.4695 | **0.7043** | `NO` |

> **Honest Interpretation:** Starred recipes do **NOT** multiplex *more* rare botanical stems than botanical monographs — they show significantly **fewer** rare botanical stems per 40 words (`2.96 vs 4.31, q = 0.0060`) and fewer distinct home botanicals (`9.74 vs 11.71, q = 0.0168`), consistent with denser reuse of core/procedural vocabulary inside starred recipes rather than broad rare-stem mixing.

---

## Part 2: Field Guide to Reading Any Manuscript Page

### 2.1 Frozen K=21 Viterbi v3 Glyph Cheat-Sheet
*Symbol assignment rule:* 100% deterministic internal rule: Sukhotin vowels sorted by (-round(loops_b1), -is_bench, -freq) -> [a,e,i,o,u]; consonants sorted by topological tier (0:2-leg_gallows, 1:1-leg_gallows, 2:loop_stem_opener, 3:crossbar_or_plumed_bench, 4:double_loop, 5:upper_loop_desc, 6:other), then (-has_descender, -round(loops_b1), -is_minim, -freq) -> [k,t,p,f,q,c,h,b,g,d,r,l,n,m,s,w,x,z,v,j]. Zero external tables.

| Symbol | Glyph ID | Sukhotin Role | Count | Freq % | Rel. Width | Archetype |
| :---: | :--- | :--- | ---: | ---: | ---: | :--- |
| **`e`** | `G01` | `vowel` | 15517 | 10.91% | 0.64 | `closed_oval` |
| **`i`** | `G02` | `vowel` | 15649 | 11.00% | 0.50 | `open_right_curve` |
| **`a`** | `G03` | `vowel` | 17708 | 12.45% | 0.92 | `arched_core` |
| **`o`** | `G04` | `vowel` | 8972 | 6.31% | 0.64 | `open_left_curve` |
| **`h`** | `G05` | `consonant` | 9107 | 6.40% | 0.83 | `open_right_curve` |
| **`q`** | `G06` | `consonant` | 8616 | 6.06% | 0.73 | `looped_core` |
| **`b`** | `G07` | `consonant` | 7613 | 5.35% | 0.32 | `open_right_curve` |
| **`c`** | `G08` | `consonant` | 9277 | 6.52% | 0.41 | `open_right_curve` |
| **`k`** | `G09` | `consonant` | 7452 | 5.24% | 1.43 | `gallows_2leg` |
| **`t`** | `G10` | `consonant` | 6664 | 4.68% | 1.58 | `loop_stem_opener` |
| **`g`** | `G11` | `consonant` | 5601 | 3.94% | 0.54 | `open_right_curve` |
| **`p`** | `G12` | `consonant` | 6039 | 4.25% | 1.44 | `crossbar_bench` |
| **`f`** | `G13` | `consonant` | 5962 | 4.19% | 0.68 | `upper_loop_desc` |
| **`u`** | `G14` | `vowel` | 4980 | 3.50% | 0.76 | `arched_core` |
| **`r`** | `G15` | `consonant` | 2641 | 1.86% | 0.66 | `open_left_curve` |
| **`l`** | `G16` | `consonant` | 2416 | 1.70% | 0.66 | `arched_core` |
| **`n`** | `G17` | `consonant` | 1854 | 1.30% | 0.47 | `open_left_curve` |
| **`s`** | `G18` | `consonant` | 1192 | 0.84% | 0.39 | `open_right_curve` |
| **`d`** | `G19` | `consonant` | 3038 | 2.14% | 0.73 | `open_left_curve` |
| **`w`** | `G20` | `consonant` | 562 | 0.40% | 0.53 | `open_right_curve` |
| **`m`** | `G21` | `consonant` | 1391 | 0.98% | 0.61 | `open_right_curve` |

### 2.2 The Six Operational Phrase Chunks

| Chunk Tag | Operational Function | Reading Rule |
| :--- | :--- | :--- |
| `[HEADER/TOPIC]` | Opening topic or paragraph header | Identifies the subject/formula entry introduced at line or paragraph start. |
| `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX]` | Operational verb/process prefix + stem + state suffix | Paragraph-enriched `[T1]` prefix acts on a target stem toward an aspect/state suffix. |
| `[RELATIONAL/CONTAINER + ENTITY]` | Relational/container marker + entity | Marks vessel, medium, locative, or catalog-skewed source attachment. |
| `[CONNECTOR PARTICLE]` | High-frequency short connector particle | Chains adjacent clauses inside a procedural paragraph. |
| `[CADENCE CLOSER]` | Line-final / paragraph-final cadence closer | Closes a clause line or seals a terminal entity state. |
| `[CITATION_LABEL]` | Diagram/jar/root/wheel label or citation noun | Static referent tag anchored to drawn jars, roots, leaves, stars, or figures. |

### 2.3 Multiplicity Tags & Entity State Chains
- **Multiplicity `[x1..x4]`:** Consecutive identical tokens on a line are tagged `[x2]`, `[x3]`, `[x4+]`; recurring stems within a line are tracked separately in `stem_multiplicity_max`.
- **Entity State Chains:** Recurring stems inside each paragraph block are traced as `Entity_X [source/citation] -> op(Entity_X) -> Entity_X [terminal]`.

---

## Part 3: The Codex Cross-Reference Atlas

### 3.1 Verified BH FDR `q < 0.05` Hyperlinks (**3**)

| Source | Target | Relation | Shared / Exp | Enrichment | Shared Stems | p | BH q |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: |
| `S112` (56r) | `S179` (100v and 101r) | `botanical_to_jar` | 6 / 0.68 | **8.88x** | `cr, ehp, gcc, gio, peb, rer` | 2.92e-05 | **0.0413** |
| `S123` (67v) | `S190` (106r) | `wheel_to_section` | 7 / 0.98 | **7.12x** | `apa, eki, euc, ghr, iri, rk, rt` | 1.17e-05 | **0.0203** |
| `S124` (68r) | `S064` (32r) | `wheel_to_section` | 5 / 0.43 | **11.71x** | `eti, kin, oha, peb, uaa` | 3.78e-05 | **0.0330** |

### 3.2 Near-Threshold Candidates (`0.05 <= q < 0.15` — **Exploratory, NOT Tier 1**)

| Source | Target | Relation | Shared / Exp | Enrichment | Shared Stems | p | BH q |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: |
| `S050` (25r) | `S163` (88v and 89r) | `botanical_to_jar` | 5 / 0.52 | 9.58x | `bab, gh, pc, qc, rb` | 0.0001 | 0.0768 |
| `S015` (6v) | `S179` (100v and 101r) | `botanical_to_jar` | 7 / 1.28 | 5.45x | `eccc, ehp, hie, pek, qia, qii` | 0.0002 | 0.0857 |
| `S071` (35v) | `S173` (95v) | `botanical_to_jar` | 5 / 0.63 | 7.90x | `gha, qia, qic, tge, wa` | 0.0003 | 0.0990 |
| `S113` (56v) | `S163` (88v and 89r) | `botanical_to_jar` | 4 / 0.43 | 9.37x | `bn, ehb, pc, raa` | 0.0006 | 0.1179 |
| `S005` (1v) | `S163` (88v and 89r) | `botanical_to_jar` | 5 / 0.74 | 6.80x | `bhg, cbg, gc, lk, qc` | 0.0006 | 0.1179 |
| `S175` (96v) | `S176` (99r) | `botanical_to_jar` | 5 / 0.76 | 6.54x | `egg, gio, gka, lem, pel` | 0.0007 | 0.1179 |
| `S182` (102v (part)) | `S163` (88v and 89r) | `botanical_to_jar` | 6 / 1.09 | 5.50x | `bab, bg, bia, cbg, gh, qc` | 0.0005 | 0.1179 |
| `S029` (14v) | `S193` (107v) | `botanical_to_recipe` | 6 / 0.96 | 6.28x | `gh, hpo, ng, pho, thp, ule` | 0.0002 | 0.1292 |
| `S008` (3r) | `S200` (113r) | `botanical_to_recipe` | 8 / 1.64 | 4.86x | `fi, gia, hr, iek, pel, puf` | 9.93e-05 | 0.1292 |
| `S174` (96r) | `S189` (105v) | `botanical_to_recipe` | 8 / 1.71 | 4.68x | `eki, hpa, kle, oka, qacd, qg` | 0.0002 | 0.1292 |

### 3.3 Top Recurring Cross-Section Rare Bigrams (Descriptive)

| Bigram | Pages | Sections | Sample Scans |
| :--- | ---: | :--- | :--- |
| **`ii iqo`** | 9 | botanical, conduit, jar_catalog, starred_recipe | `S052, S062, S093, S151, S171, S185` |
| **`pef uccd`** | 7 | botanical, jar_catalog, radial_wheel, starred_recipe | `S031, S084, S103, S108, S178, S193` |
| **`ef pef`** | 9 | botanical, jar_catalog, starred_recipe | `S013, S035, S176, S183, S189, S194` |
| **`iqo iqo`** | 9 | botanical, conduit, starred_recipe | `S067, S143, S148, S150, S154, S184` |
| **`iqo qo`** | 9 | botanical, conduit, starred_recipe | `S067, S100, S136, S143, S148, S184` |
| **`aqo aqo`** | 8 | botanical, conduit, starred_recipe | `S067, S096, S145, S187, S188, S190` |
| **`ef uccd`** | 8 | botanical, conduit, starred_recipe | `S013, S047, S078, S080, S151, S190` |
| **`ef iqo`** | 7 | botanical, conduit, starred_recipe | `S080, S097, S100, S143, S148, S193` |
| **`aqo iqo`** | 6 | botanical, conduit, starred_recipe | `S087, S136, S145, S148, S185, S196` |
| **`ef ccd`** | 5 | botanical, conduit, starred_recipe | `S015, S016, S143, S192, S199` |
| **`ef pa`** | 5 | botanical, jar_catalog, starred_recipe | `S020, S164, S183, S185, S194` |
| **`ua ef`** | 5 | botanical, conduit, starred_recipe | `S145, S148, S175, S187, S196` |

---

## Part 4: 25 Structured Operational Decoding Cards

### C01: Botanical Monograph — 6v (S015)

**(a) Apparatus / Visual Profile:** `1450x2000` px (`portrait`) · layout=`botanical_single` · `39` lines / `130` words · `3` harvested labels · stars=`49` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.829, dark_ink=0.099, green=0.062, rust_red=0.000, blue=0.006, ochre_wash=0.004

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `miniature_grid_catalog`: `S179` (100v and 101r, 5.5x, q=0.0857, `near-q<0.15`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0029` | `botanical_tag` | **`pul`** | `pul` | `[T3]` | stem(pul) [T3] |
| `L0030` | `botanical_tag` | **`bheia`** | `b-hei-a` | `[T1]` | nom-pfx [T1] + stem(hei) [T3] + stem [T3] |
| `L0031` | `botanical_tag` | **`iko`** | `iko` | `[T3]` | stem(iko) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`bl`** | `bl` | `[HEADER/TOPIC] (CADENCE_CLOSER)` | line-final-lock(bl) [T2] |
| 1 | **`bbe`** | `bbe` | `[HEADER/TOPIC] (CONTENT_STEM)` | genre:botanical_single(bbe) [T2] |
| 1 | **`lulp tt`** | `l-ulp · tt` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ulp) [T3] ; stem(tt) [T3] |
| 1 | **`krem`** | `k-rem` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:botanical_single(rem) [T2] |
| 1 | **`aiiwbaie paa`** | `a-iiwbai-e · paa` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(iiwbai) [T3] + stem [T3] ; stem(paa) [T3] |
| 1 | **`pul`** | `pul` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(pul) [T3] |
| 1 | **`ebbpo`** | `e-bbp-o` | `[CADENCE CLOSER] (CONTENT_STEM)` | para-skew [T2] + genre:botanical_single(bbp) [T2] + para-skew [T2] |
| 2 | **`eiil`** | `e-iil` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(iil) [T3] |
| 2 | **`pel`** | `pel` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:botanical_single(pel) [T2] |
| 2 | **`pito tkpiii`** | `p-ito · tk-pii-i` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ito) [T3] ; action-op [T1] + genre:botanical_single(pii) [T2] + nom-sfx [T1] |
| 2 | **`pieg ehucccd`** | `p-ieg · eh-ucccd` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ieg) [T3] ; action-op [T1] + stem(ucccd) [T3] |
| 2 | **`qpg`** | `qpg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(qpg) [T3] |
| 2 | **`pehp`** | `pe-hp` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(hp) [T3] |
| 2 | **`ccd`** | `ccd` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ccd) [T3] |
| 3 | **`baic`** | `b-aic` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(aic) [T3] |
| 3 | **`iig`** | `iig` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(iig) [T3] |
| 4 | **`kpekao pikreo`** | `k-pek-ao · p-ikre-o` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(pek) [T3] + para-skew [T2] ; action-op [T1] + stem(ikre) [T3] + para-skew [T2] |
| 4 | **`ii`** | `ii` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ii) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`aag`** (`x2`, lines `13–23`, `[T1]`): `aag [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 39 lines / 130 v3 tokens (3 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=38, [T2]=36, [T3]=38. Hyperlinks attached: 0 verified BH FDR q<0.05 (1 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 6v as a botanical monograph with 18 headers, 12 action clauses, 0 relational/container phrases, 24 connectors, 22 cadence closers, and 36 citation/label chunks. Lead tracked chain: aag [x2].

---

### C02: Botanical Monograph — 22v (S045)

**(a) Apparatus / Visual Profile:** `1501x2000` px (`portrait`) · layout=`miniature_grid_catalog` · `36` lines / `102` words · `5` harvested labels · stars=`29` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.787, dark_ink=0.128, green=0.043, rust_red=0.026, blue=0.002, ochre_wash=0.015

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0094` | `botanical_tag` | **`dew`** | `dew` | `[T3]` | stem(dew) [T3] |
| `L0095` | `botanical_tag` | **`qped`** | `q-ped` | `[T1]` | nom-pfx [T1] + stem(ped) [T3] |
| `L0096` | `botanical_tag` | **`btef`** | `b-t-ef` | `[T1]` | nom-pfx [T1] + line-init-lock(t) [T2] + para-skew [T2] |
| `L0097` | `botanical_tag` | **`luccds`** | `l-uccds` | `[T1]` | nom-pfx [T1] + stem(uccds) [T3] |
| `L0098` | `botanical_tag` | **`gnki`** | `g-nk-i` | `[T1]` | nom-pfx [T1] + stem(nk) [T3] + nom-sfx [T1] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`a t`** | `a · t` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] ; stem(t) [T3] |
| 1 | **`bolucclef`** | `b-oluccl-ef` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(oluccl) [T3] + para-skew [T2] |
| 1 | **`ebpum ebbo`** | `e-bpum · e-bbo` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bpum) [T3] ; para-skew [T2] + stem(bbo) [T3] |
| 1 | **`bbire`** | `b-bir-e` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(bir) [T2] + stem [T3] |
| 1 | **`ebskb`** | `e-bsk-b` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(bsk) [T3] + nom-sfx [T1] |
| 2 | **`qpe raa`** | `qpe · raa` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(qpe) [T3] ; stem(raa) [T3] |
| 3 | **`qtr`** | `qtr` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(qtr) [T3] |
| 3 | **`ehucc`** | `eh-ucc` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ucc) [T3] |
| 3 | **`ihehbii hpo`** | `i-hehbi-i · hpo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(hehbi) [T3] + nom-sfx [T1] ; stem(hpo) [T3] |
| 3 | **`ehpef`** | `eh-pef` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:botanical_single(pef) [T2] |
| 4 | **`hi`** | `hi` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(hi) [T3] |
| 4 | **`ef`** | `ef` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ef) [T3] |
| 4 | **`eta`** | `eta` | `[CADENCE CLOSER] (CONTENT_STEM)` | genre:dense_text_starred(eta) [T2] |
| 5 | **`the`** | `the` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(the) [T3] |
| 5 | **`hpem`** | `h-pem` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + genre:botanical_single(pem) [T2] |
| 5 | **`ehaicn`** | `eh-aic-n` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(aic) [T3] + nom-sfx [T1] |
| 5 | **`ke ekaioho`** | `ke · e-kaioh-o` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ke) [T3] ; para-skew [T2] + stem(kaioh) [T3] + para-skew [T2] |
| 5 | **`wb`** | `wb` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(wb) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ucc`** (`x2`, lines `3–6`, `[T1]`): `ucc [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 36 lines / 102 v3 tokens (5 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=42, [T2]=19, [T3]=29. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 22v as a botanical monograph with 22 headers, 8 action clauses, 0 relational/container phrases, 19 connectors, 12 cadence closers, and 29 citation/label chunks. Lead tracked chain: ucc [x2].

---

### C03: Botanical Monograph — 40r (S080)

**(a) Apparatus / Visual Profile:** `1496x2000` px (`portrait`) · layout=`botanical_single` · `34` lines / `125` words · `1` harvested labels · stars=`89` · max adj. multiplicity=`[x3]`.
- Pigment layers: vellum=0.776, dark_ink=0.126, green=0.079, rust_red=0.013, blue=0.004, ochre_wash=0.002

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0210` | `botanical_tag` | **`ugcd`** | `ugcd` | `[T3]` | stem(ugcd) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`tb`** | `tb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(tb) [T3] |
| 0 | **`lk`** | `lk` | `[CITATION_LABEL] (HEADER_OPEN)` | line-init-lock(lk) [T2] |
| 1 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 1 | **`rt`** | `rt` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(rt) [T3] |
| 1 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 1 | **`tg`** | `tg` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(tg) [T3] |
| 2 | **`biaf`** | `b-iaf` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(iaf) [T3] |
| 2 | **`sbieqoc ufqeqo`** | `sbieqoc · ufqe-qo` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(sbieqoc) [T3] ; stem(ufqe) [T3] + aspect/state [T1] |
| 2 | **`btk`** | `btk` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(btk) [T3] |
| 2 | **`ka`** | `ka` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ka) [T3] |
| 3 | **`tba`** | `tba` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(tba) [T3] |
| 3 | **`aabbo ebsaf`** | `aa-bbo · e-bsaf` | `[CITATION_LABEL] (RARE_LEXEME)` | stem [T3] + stem(bbo) [T3] ; para-skew [T2] + stem(bsaf) [T3] |
| 3 | **`kqo`** | `kqo` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:conduit_figures(kqo) [T2] |
| 3 | **`efbbiq`** | `ef-bbiq` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(bbiq) [T3] |
| 3 | **`ebgra`** | `e-bgr-a` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bgr) [T3] + stem [T3] |
| 3 | **`ulelquccd`** | `ulelquccd` | `[CADENCE CLOSER] (RARE_LEXEME)` | stem(ulelquccd) [T3] |
| 4 | **`oeheg ohum`** | `o-eh-eg · o-hum` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(eh) [T3] + stem [T3] ; action-op [T1] + stem(hum) [T3] |
| 4 | **`ehiqo`** | `eh-iqo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + op-stem(iqo) [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ef`** (`x3`, lines `8–10`, `[T1]`): `th-(ef) -> eh-(ef)`
- **`uccd`** (`x3`, lines `16–17`, `[T1]`): `uccd [citation] -> uccd [source/topic] -> eh-(uccd)`
- **`bs`** (`x2`, lines `7–7`, `[T1]`): `bs [citation] -> t-(bs)`
- **`iqo`** (`x2`, lines `4–5`, `[T1]`): `eh-(iqo) -> iqo [citation]`
- **`uccd`** (`x2`, lines `8–8`, `[T1]`): `uccd [source/topic] -> eh-(uccd)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 34 lines / 125 v3 tokens (1 harvested diagram labels; max adjacent multiplicity [x3]; 7 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=54, [T2]=23, [T3]=31. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 40r as a botanical monograph with 16 headers, 24 action clauses, 0 relational/container phrases, 23 connectors, 14 cadence closers, and 31 citation/label chunks. Lead tracked chain: th-(ef) -> eh-(ef).

---

### C04: Botanical Monograph — 56r (S112)

**(a) Apparatus / Visual Profile:** `1507x2000` px (`portrait`) · layout=`botanical_single` · `26` lines / `115` words · `7` harvested labels · stars=`94` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.829, dark_ink=0.121, green=0.015, rust_red=0.000, blue=0.025, ochre_wash=0.010

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `miniature_grid_catalog`: `S179` (100v and 101r, 8.9x, q=0.0413, `T1-FDR`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0293` | `botanical_tag` | **`i ra`** | `i` | `[T1]` | connector(i) [T1] |
| `L0294` | `botanical_tag` | **`ar`** | `ar` | `[T3]` | stem(ar) [T3] |
| `L0295` | `botanical_tag` | **`rreb`** | `rre-b` | `[T1]` | stem(rre) [T3] + nom-sfx [T1] |
| `L0296` | `botanical_tag` | **`pqe`** | `p-q-e` | `[T1]` | action-op [T1] + genre:botanical_single(q) [T2] + stem [T3] |
| `L0297` | `botanical_tag` | **`qucnab`** | `q-ucna-b` | `[T1]` | nom-pfx [T1] + stem(ucna) [T3] + nom-sfx [T1] |
| `L0298` | `botanical_tag` | **`bpeg`** | `b-peg` | `[T1]` | nom-pfx [T1] + stem(peg) [T3] |
| `L0299` | `botanical_tag` | **`haen`** | `h-ae-n` | `[T1]` | para-skew [T2] + stem(ae) [T3] + nom-sfx [T1] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`eba`** | `eba` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(eba) [T3] |
| 0 | **`ug`** | `ug` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ug) [T3] |
| 0 | **`c`** | `c` | `[CONNECTOR PARTICLE] (PARTICLE)` | label-tag(c) [T1] |
| 0 | **`iii`** | `iii` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(iii) [T3] |
| 0 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 0 | **`cliqg`** | `cliq-g` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(cliq) [T3] + nom-sfx [T1] |
| 0 | **`pe`** | `pe` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(pe) [T3] |
| 0 | **`apalk`** | `a-pal-k` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(pal) [T3] + genre:radial_wheel [T2] |
| 1 | **`g`** | `g` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(g) [T3] |
| 1 | **`iehpb`** | `i-ehp-b` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ehp) [T3] + nom-sfx [T1] |
| 1 | **`iaar`** | `i-aar` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(aar) [T2] |
| 2 | **`efo`** | `efo` | `[HEADER/TOPIC] (CADENCE_CLOSER)` | line-final-lock(efo) [T2] |
| 2 | **`er ro`** | `er · ro` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(er) [T3] ; stem(ro) [T3] |
| 2 | **`irohca`** | `i-rohc-a` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(rohc) [T3] + stem [T3] |
| 2 | **`iieg`** | `i-ieg` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(ieg) [T3] |
| 3 | **`ef`** | `ef` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ef) [T3] |
| 3 | **`iiiin`** | `i-iii-n` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iii) [T3] + nom-sfx [T1] |
| 3 | **`pe`** | `pe` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(pe) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`hef`** (`x2`, lines `15–15`, `[T1]`): `hef [citation] -> pe-(hef)`
- **`iii`** (`x2`, lines `0–3`, `[T1]`): `iii [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 26 lines / 115 v3 tokens (7 harvested diagram labels; max adjacent multiplicity [x1]; 2 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=42, [T2]=23, [T3]=30. Hyperlinks attached: 1 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 56r as a botanical monograph with 15 headers, 8 action clauses, 0 relational/container phrases, 25 connectors, 15 cadence closers, and 32 citation/label chunks. Lead tracked chain: hef [citation] -> pe-(hef).

---

### C05: Botanical Monograph — 32r (S064)

**(a) Apparatus / Visual Profile:** `1466x2000` px (`portrait`) · layout=`botanical_single` · `25` lines / `84` words · `3` harvested labels · stars=`62` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.815, dark_ink=0.086, green=0.090, rust_red=0.000, blue=0.002, ochre_wash=0.006

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `radial_wheel`: `S124` (68r, 11.7x, q=0.0330, `T1-FDR`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0162` | `botanical_tag` | **`hka`** | `h-k-a` | `[T2]` | para-skew [T2] + line-init-lock(k) [T2] + stem [T3] |
| `L0163` | `botanical_tag` | **`qiwrb`** | `q-iwr-b` | `[T1]` | nom-pfx [T1] + stem(iwr) [T3] + nom-sfx [T1] |
| `L0164` | `botanical_tag` | **`qebbin`** | `q-ebbi-n` | `[T1]` | nom-pfx [T1] + stem(ebbi) [T3] + nom-sfx [T1] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`tb`** | `tb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(tb) [T3] |
| 0 | **`ha`** | `ha` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ha) [T3] |
| 1 | **`ihpeaa`** | `i-hpe-aa` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(hpe) [T3] + stem [T3] |
| 1 | **`pohaqo`** | `p-oha-qo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(oha) [T3] + aspect/state [T1] |
| 1 | **`quaaqo`** | `q-uaa-qo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(uaa) [T3] + aspect/state [T1] |
| 1 | **`uca`** | `uca` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(uca) [T3] |
| 2 | **`iie`** | `iie` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(iie) [T3] |
| 2 | **`bbire`** | `b-bir-e` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(bir) [T2] + stem [T3] |
| 2 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 2 | **`aeba`** | `a-eba` | `[CADENCE CLOSER] (CONTENT_STEM)` | para-skew [T2] + stem(eba) [T3] |
| 3 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 3 | **`hem ebspem`** | `hem · e-bsp-em` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(hem) [T3] ; para-skew [T2] + genre:botanical_single(bsp) [T2] + stem [T3] |
| 3 | **`piem`** | `p-iem` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:botanical_single(iem) [T2] |
| 3 | **`akin`** | `a-kin` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(kin) [T3] |
| 3 | **`qiwr`** | `q-iwr` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(iwr) [T3] |
| 4 | **`qi`** | `qi` | `[HEADER/TOPIC] (CONTENT_STEM)` | genre:botanical_single(qi) [T2] |
| 4 | **`eham`** | `eh-am` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:botanical_single(am) [T2] |
| 4 | **`aanhpe`** | `aa-nhp-e` | `[CADENCE CLOSER] (RARE_LEXEME)` | stem [T3] + stem(nhp) [T3] + stem [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`bb`** (`x2`, lines `16–18`, `[T1]`): `p-(bb) -> bb [citation]`
- **`bbp`** (`x2`, lines `17–20`, `[T1]`): `bbp [source/topic] -> o-(bbp)`
- **`iin`** (`x2`, lines `18–20`, `[T1]`): `iin [x2]`
- **`uca`** (`x2`, lines `1–7`, `[T1]`): `uca [x2]`
- **`pef`** (`x2`, lines `5–7`, `[T1]`): `pef [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 25 lines / 84 v3 tokens (3 harvested diagram labels; max adjacent multiplicity [x1]; 5 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=38, [T2]=18, [T3]=19. Hyperlinks attached: 1 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 32r as a botanical monograph with 16 headers, 11 action clauses, 0 relational/container phrases, 9 connectors, 16 cadence closers, and 23 citation/label chunks. Lead tracked chain: p-(bb) -> bb [citation].

---

### C06: Jar-and-Root Catalog Spread — 88v and 89r (S163)

**(a) Apparatus / Visual Profile:** `2000x832` px (`foldout`) · layout=`miniature_grid_catalog` · `70` lines / `195` words · `40` harvested labels · stars=`44` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.813, dark_ink=0.109, green=0.046, rust_red=0.024, blue=0.000, ochre_wash=0.008

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `botanical_single`: `S050` (25r, 9.6x, q=0.0768, `near-q<0.15`), `S113` (56v, 9.4x, q=0.1179, `near-q<0.15`), `S005` (1v, 6.8x, q=0.1179, `near-q<0.15`), `S182` (102v (part), 5.5x, q=0.1179, `near-q<0.15`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0794` | `mini_leaf_flower` | **`kil`** | `k-i-l` | `[T1]` | action-op [T1] + op-stem(i) [T1] + stem [T3] |
| `L0795` | `mini_leaf_flower` | **`inh`** | `i-nh` | `[T1]` | nom-pfx [T1] + stem(nh) [T3] |
| `L0796` | `mini_leaf_flower` | **`et`** | `et` | `[T2]` | genre:dense_text_starred(et) [T2] |
| `L0797` | `mini_root_bulb` | **`td`** | `td` | `[T3]` | stem(td) [T3] |
| `L0798` | `mini_root_bulb` | **`bgt`** | `b-g-t` | `[T1]` | nom-pfx [T1] + stem(g) [T3] + genre:conduit_figures [T2] |
| `L0799` | `mini_root_bulb` | **`urabir`** | `urabi-r` | `[T1]` | stem(urabi) [T3] + nom-sfx [T1] |
| `L0800` | `mini_root_bulb` | **`eric`** | `e-ric` | `[T2]` | para-skew [T2] + stem(ric) [T3] |
| `L0801` | `mini_root_bulb` | **`aio`** | `aio` | `[T3]` | stem(aio) [T3] |
| `L0802` | `mini_root_bulb` | **`beqq`** | `b-eqq` | `[T1]` | nom-pfx [T1] + stem(eqq) [T3] |
| `L0803` | `jar_vessel` | **`ieg`** | `ieg` | `[T3]` | stem(ieg) [T3] |
| `L0804` | `mini_root_bulb` | **`egg`** | `egg` | `[T3]` | stem(egg) [T3] |
| `L0805` | `mini_leaf_flower` | **`ee`** | `e-e` | `[T2]` | para-skew [T2] + genre:botanical_single(e) [T2] |
| `L0806` | `mini_leaf_flower` | **`o h n`** | `o` | `[T2]` | genre:botanical_single(o) [T2] |
| `L0807` | `mini_root_bulb` | **`krt`** | `k-r-t` | `[T1]` | action-op [T1] + line-final-lock(r) [T2] + genre:conduit_figures [T2] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`iiepeg`** | `i-iep-eg` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(iep) [T3] + stem [T3] |
| 0 | **`epkb`** | `e-pkb` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(pkb) [T3] |
| 0 | **`ai`** | `ai` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ai) [T3] |
| 1 | **`ehi icca`** | `ehi · i-cca` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ehi) [T3] ; nom-pfx [T1] + genre:botanical_single(cca) [T2] |
| 2 | **`i`** | `i` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(i) [T1] |
| 2 | **`oebiei`** | `o-ebie-i` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ebie) [T3] + nom-sfx [T1] |
| 3 | **`raiege`** | `raieg-e` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem(raieg) [T3] + stem [T3] |
| 3 | **`beg ik`** | `beg · ik` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(beg) [T3] ; stem(ik) [T3] |
| 3 | **`g`** | `g` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(g) [T3] |
| 4 | **`eg`** | `eg` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:miniature_grid_catalog(eg) [T2] |
| 4 | **`bebb`** | `b-ebb` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(ebb) [T2] |
| 4 | **`bb`** | `bb` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(bb) [T2] |
| 4 | **`qc`** | `qc` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(qc) [T3] |
| 4 | **`ig`** | `ig` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ig) [T3] |
| 5 | **`bia`** | `bia` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(bia) [T3] |
| 5 | **`aa`** | `aa` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(aa) [T2] |
| 6 | **`qiiric`** | `q-iiric` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(iiric) [T3] |
| 6 | **`kegla`** | `k-egl-a` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(egl) [T3] + stem [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ebb`** (`x2`, lines `43–46`, `[T1]`): `ebb [terminal(close)] -> ebb [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 70 lines / 195 v3 tokens (40 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=48, [T2]=52, [T3]=75. Hyperlinks attached: 0 verified BH FDR q<0.05 (4 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 88v and 89r as a jar-and-root catalog spread with 28 headers, 10 action clauses, 0 relational/container phrases, 53 connectors, 19 cadence closers, and 65 citation/label chunks. Lead tracked chain: ebb [terminal(close)] -> ebb [citation].

---

### C07: Jar-and-Root Catalog Spread — 89v (part) (S164)

**(a) Apparatus / Visual Profile:** `2000x1812` px (`foldout`) · layout=`miniature_grid_catalog` · `44` lines / `123` words · `34` harvested labels · stars=`55` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.822, dark_ink=0.078, green=0.051, rust_red=0.024, blue=0.009, ochre_wash=0.015

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0834` | `jar_vessel` | **`kk rr`** | `kk` | `[T2]` | stem(kk) [T3] |
| `L0835` | `jar_vessel` | **`rrt`** | `rr-t` | `[T2]` | stem(rr) [T3] + genre:conduit_figures [T2] |
| `L0836` | `jar_vessel` | **`akk`** | `akk` | `[T3]` | stem(akk) [T3] |
| `L0837` | `mini_root_bulb` | **`afa`** | `a-f-a` | `[T2]` | para-skew [T2] + genre:botanical_single(f) [T2] + stem [T3] |
| `L0838` | `mini_root_bulb` | **`agtb`** | `a-gt-b` | `[T1]` | para-skew [T2] + line-init-lock(gt) [T2] + nom-sfx [T1] |
| `L0839` | `mini_root_bulb` | **`pem`** | `pem` | `[T2]` | genre:botanical_single(pem) [T2] |
| `L0840` | `mini_root_bulb` | **`k d g`** | `k` | `[T1]` | connector(k) [T1] |
| `L0841` | `jar_vessel` | **`r n`** | `r` | `[T2]` | genre:radial_wheel(r) [T2] |
| `L0842` | `mini_root_bulb` | **`nac`** | `nac` | `[T3]` | stem(nac) [T3] |
| `L0843` | `jar_vessel` | **`tawb`** | `t-aw-b` | `[T1]` | action-op [T1] + stem(aw) [T3] + nom-sfx [T1] |
| `L0844` | `jar_vessel` | **`aa`** | `aa` | `[T2]` | genre:radial_wheel(aa) [T2] |
| `L0845` | `mini_root_bulb` | **`t`** | `t` | `[T2]` | stem(t) [T3] |
| `L0846` | `mini_root_bulb` | **`raf`** | `raf` | `[T3]` | stem(raf) [T3] |
| `L0847` | `jar_vessel` | **`to`** | `to` | `[T3]` | stem(to) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **`acg`** | `acg` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(acg) [T3] |
| 2 | **`hr`** | `hr` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(hr) [T3] |
| 2 | **`rl`** | `rl` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(rl) [T3] |
| 3 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 3 | **`m`** | `m` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(m) [T3] |
| 3 | **`i ie`** | `i · ie` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(i) [T1] ; genre:botanical_single(ie) [T2] |
| 3 | **`c`** | `c` | `[CONNECTOR PARTICLE] (PARTICLE)` | label-tag(c) [T1] |
| 3 | **`gb`** | `gb` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(gb) [T3] |
| 4 | **`qc`** | `qc` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(qc) [T3] |
| 4 | **`ab`** | `ab` | `[CITATION_LABEL] (HEADER_OPEN)` | line-init-lock(ab) [T2] |
| 4 | **`cc`** | `cc` | `[CADENCE CLOSER] (CADENCE_CLOSER)` | line-final-lock(cc) [T2] |
| 5 | **`r pa`** | `r · pa` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(r) [T2] ; stem(pa) [T3] |
| 6 | **`t`** | `t` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(t) [T3] |
| 6 | **`abum gao`** | `a-bum · gao` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bum) [T3] ; stem(gao) [T3] |
| 6 | **`ehi`** | `ehi` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ehi) [T3] |
| 6 | **`f`** | `f` | `[CADENCE CLOSER] (CONTENT_STEM)` | genre:botanical_single(f) [T2] |
| 7 | **`q`** | `q` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(q) [T2] |
| 7 | **`hiel ebiea`** | `h-iel · e-bie-a` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(iel) [T3] ; para-skew [T2] + stem(bie) [T3] + stem [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`qaf`** (`x2`, lines `24–28`, `[T3]`): `qaf [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 44 lines / 123 v3 tokens (34 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=31, [T2]=38, [T3]=35. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 89v (part) as a jar-and-root catalog spread with 14 headers, 4 action clauses, 0 relational/container phrases, 45 connectors, 9 cadence closers, and 32 citation/label chunks. Lead tracked chain: qaf [x2].

---

### C08: Jar-and-Root Catalog Spread — 102v (part) (S182)

**(a) Apparatus / Visual Profile:** `1571x2000` px (`portrait`) · layout=`botanical_single` · `56` lines / `246` words · `22` harvested labels · stars=`52` · max adj. multiplicity=`[x3]`.
- Pigment layers: vellum=0.739, dark_ink=0.138, green=0.090, rust_red=0.010, blue=0.010, ochre_wash=0.013

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `miniature_grid_catalog`: `S163` (88v and 89r, 5.5x, q=0.1179, `near-q<0.15`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L1007` | `mini_leaf_flower` | **`ebbe`** | `e-bbe` | `[T2]` | para-skew [T2] + genre:botanical_single(bbe) [T2] |
| `L1008` | `mini_leaf_flower` | **`ingt`** | `i-ng-t` | `[T1]` | nom-pfx [T1] + stem(ng) [T3] + genre:conduit_figures [T2] |
| `L1009` | `mini_root_bulb` | **`k`** | `k` | `[T1]` | connector(k) [T1] |
| `L1010` | `mini_leaf_flower` | **`igel`** | `i-ge-l` | `[T1]` | nom-pfx [T1] + line-init-lock(ge) [T2] + stem [T3] |
| `L1011` | `mini_root_bulb` | **`pc`** | `pc` | `[T3]` | stem(pc) [T3] |
| `L1012` | `mini_leaf_flower` | **`emeiiio`** | `e-meiii-o` | `[T2]` | para-skew [T2] + stem(meiii) [T3] + para-skew [T2] |
| `L1013` | `mini_leaf_flower` | **`derem`** | `der-em` | `[T3]` | stem(der) [T3] + stem [T3] |
| `L1014` | `mini_root_bulb` | **`ira`** | `ira` | `[T3]` | stem(ira) [T3] |
| `L1015` | `mini_leaf_flower` | **`aittn`** | `a-itt-n` | `[T1]` | para-skew [T2] + stem(itt) [T3] + nom-sfx [T1] |
| `L1016` | `mini_root_bulb` | **`iegiic`** | `i-egiic` | `[T1]` | nom-pfx [T1] + stem(egiic) [T3] |
| `L1017` | `mini_leaf_flower` | **`rt`** | `rt` | `[T3]` | stem(rt) [T3] |
| `L1018` | `jar_vessel` | **`bap`** | `b-ap` | `[T1]` | nom-pfx [T1] + line-init-lock(ap) [T2] |
| `L1019` | `mini_leaf_flower` | **`elebcd`** | `e-lebcd` | `[T2]` | para-skew [T2] + stem(lebcd) [T3] |
| `L1020` | `mini_root_bulb` | **`aaagg`** | `aa-ag-g` | `[T1]` | stem [T3] + stem(ag) [T3] + nom-sfx [T1] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`ap`** | `ap` | `[HEADER/TOPIC] (HEADER_OPEN)` | line-init-lock(ap) [T2] |
| 0 | **`prpa`** | `p-rpa` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(rpa) [T3] |
| 1 | **`ttg`** | `ttg` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(ttg) [T3] |
| 1 | **`ia`** | `ia` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ia) [T3] |
| 2 | **`bt`** | `bt` | `[CADENCE CLOSER] (CADENCE_CLOSER)` | line-final-lock(bt) [T2] |
| 3 | **`it`** | `it` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(it) [T3] |
| 4 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 4 | **`li`** | `li` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(li) [T3] |
| 5 | **`pa`** | `pa` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(pa) [T3] |
| 5 | **`pg`** | `pg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(pg) [T3] |
| 6 | **`fb`** | `fb` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(fb) [T3] |
| 7 | **`iiem`** | `i-iem` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(iem) [T2] |
| 8 | **`ebhehppeiio`** | `e-bhehppeii-o` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(bhehppeii) [T3] + para-skew [T2] |
| 8 | **`cabi`** | `cab-i` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(cab) [T3] + nom-sfx [T1] |
| 8 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 9 | **`bektt`** | `b-ekt-t` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(ekt) [T3] + genre:conduit_figures [T2] |
| 9 | **`aaiel`** | `aa-iel` | `[CITATION_LABEL] (RARE_LEXEME)` | stem [T3] + stem(iel) [T3] |
| 9 | **`ehpi`** | `eh-pi` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(pi) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`el`** (`x3`, lines `39–48`, `[T2]`): `el [terminal(close)] -> el [citation] -> el [source/topic]`
- **`kg`** (`x2`, lines `44–45`, `[T3]`): `kg [citation] -> kg [terminal(close)]`
- **`pi`** (`x2`, lines `9–11`, `[T1]`): `eh-(pi) -> pi [citation]`
- **`aeg`** (`x2`, lines `40–44`, `[T3]`): `aeg [x2]`
- **`aii`** (`x2`, lines `34–37`, `[T1]`): `aii [source/topic] -> aii [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 56 lines / 246 v3 tokens (22 harvested diagram labels; max adjacent multiplicity [x3]; 7 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=74, [T2]=58, [T3]=71. Hyperlinks attached: 0 verified BH FDR q<0.05 (1 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 102v (part) as a jar-and-root catalog spread with 30 headers, 16 action clauses, 0 relational/container phrases, 57 connectors, 24 cadence closers, and 76 citation/label chunks. Lead tracked chain: el [terminal(close)] -> el [citation] -> el [source/topic].

---

### C09: Jar-and-Root Catalog Spread — 100v and 101r (S179)

**(a) Apparatus / Visual Profile:** `2000x992` px (`foldout`) · layout=`miniature_grid_catalog` · `43` lines / `229` words · `24` harvested labels · stars=`56` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.759, dark_ink=0.126, green=0.092, rust_red=0.006, blue=0.012, ochre_wash=0.006

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- `botanical_single`: `S112` (56r, 8.9x, q=0.0413, `T1-FDR`), `S015` (6v, 5.5x, q=0.0857, `near-q<0.15`)

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0959` | `jar_vessel` | **`tgn`** | `t-g-n` | `[T1]` | action-op [T1] + stem(g) [T3] + nom-sfx [T1] |
| `L0960` | `jar_vessel` | **`rth`** | `rth` | `[T3]` | stem(rth) [T3] |
| `L0961` | `jar_vessel` | **`ht`** | `ht` | `[T2]` | genre:dense_text_starred(ht) [T2] |
| `L0962` | `jar_vessel` | **`k`** | `k` | `[T1]` | connector(k) [T1] |
| `L0963` | `jar_vessel` | **`baa`** | `baa` | `[T3]` | stem(baa) [T3] |
| `L0964` | `jar_vessel` | **`t`** | `t` | `[T2]` | stem(t) [T3] |
| `L0965` | `jar_vessel` | **`raia`** | `rai-a` | `[T3]` | stem(rai) [T3] + stem [T3] |
| `L0966` | `mini_leaf_flower` | **`gegaai`** | `g-egaa-i` | `[T1]` | nom-pfx [T1] + stem(egaa) [T3] + nom-sfx [T1] |
| `L0967` | `jar_vessel` | **`rabbr`** | `rabb-r` | `[T1]` | stem(rabb) [T3] + nom-sfx [T1] |
| `L0968` | `jar_vessel` | **`laqo`** | `l-a-qo` | `[T1]` | nom-pfx [T1] + op-stem(a) [T1] + aspect/state [T1] |
| `L0969` | `jar_vessel` | **`tk`** | `tk` | `[T3]` | stem(tk) [T3] |
| `L0970` | `mini_root_bulb` | **`kn`** | `kn` | `[T3]` | stem(kn) [T3] |
| `L0971` | `jar_vessel` | **`rkh`** | `rkh` | `[T3]` | stem(rkh) [T3] |
| `L0972` | `mini_root_bulb` | **`rri`** | `rr-i` | `[T1]` | stem(rr) [T3] + nom-sfx [T1] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`rb`** | `rb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(rb) [T3] |
| 1 | **`ibgn`** | `i-bgn` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(bgn) [T3] |
| 1 | **`r`** | `r` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(r) [T2] |
| 1 | **`cr`** | `cr` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(cr) [T3] |
| 3 | **`etiao hk`** | `e-ti-ao · hk` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(ti) [T3] + para-skew [T2] ; stem(hk) [T3] |
| 4 | **`ehaieg`** | `eh-ai-eg` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ai) [T3] + stem [T3] |
| 5 | **`pebkiiik`** | `pe-bkiii-k` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(bkiii) [T3] + genre:radial_wheel [T2] |
| 5 | **`nb`** | `nb` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(nb) [T3] |
| 6 | **`le`** | `le` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(le) [T3] |
| 6 | **`icceqi`** | `i-cceq-i` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(cceq) [T3] + nom-sfx [T1] |
| 6 | **`ieg`** | `ieg` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ieg) [T3] |
| 7 | **`ieg`** | `ieg` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(ieg) [T3] |
| 7 | **`aiiem`** | `a-ii-em` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(ii) [T3] + stem [T3] |
| 7 | **`piehii peliicpe`** | `p-iehi-i · pe-liicp-e` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(iehi) [T3] + nom-sfx [T1] ; action-op [T1] + stem(liicp) [T3] + stem [T3] |
| 7 | **`aab`** | `aab` | `[CADENCE CLOSER] (CADENCE_CLOSER)` | line-final-lock(aab) [T2] |
| 8 | **`ihige`** | `i-hig-e` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(hig) [T3] + stem [T3] |
| 8 | **`iieg`** | `i-ieg` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ieg) [T3] |
| 8 | **`um ef`** | `um · ef` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:dense_text_starred(um) [T2] ; stem(ef) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`eg`** (`x3`, lines `27–30`, `[T1]`): `eg [x3]`
- **`ieg`** (`x3`, lines `6–8`, `[T1]`): `ieg [terminal(close)] -> ieg [source/topic] -> ieg [citation]`
- **`ieg`** (`x2`, lines `10–11`, `[T1]`): `ieg [citation] -> eh-(ieg)`
- **`ieg`** (`x2`, lines `26–29`, `[T1]`): `eh-(ieg) -> p-(ieg)`
- **`pec`** (`x2`, lines `32–34`, `[T3]`): `pec [terminal(close)] -> pec [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 43 lines / 229 v3 tokens (24 harvested diagram labels; max adjacent multiplicity [x2]; 11 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=78, [T2]=44, [T3]=60. Hyperlinks attached: 1 verified BH FDR q<0.05 (1 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 100v and 101r as a jar-and-root catalog spread with 26 headers, 27 action clauses, 0 relational/container phrases, 35 connectors, 25 cadence closers, and 69 citation/label chunks. Lead tracked chain: eg [x3].

---

### C10: Jar-and-Root Catalog Spread — 89v (part) and 90r (S165)

**(a) Apparatus / Visual Profile:** `2000x965` px (`foldout`) · layout=`miniature_grid_catalog` · `60` lines / `182` words · `15` harvested labels · stars=`35` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.783, dark_ink=0.121, green=0.055, rust_red=0.006, blue=0.018, ochre_wash=0.017

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0868` | `jar_vessel` | **`ac sl`** | `ac` | `[T3]` | stem(ac) [T3] |
| `L0869` | `jar_vessel` | **`spnb`** | `spn-b` | `[T1]` | stem(spn) [T3] + nom-sfx [T1] |
| `L0870` | `mini_root_bulb` | **`baeg`** | `b-a-eg` | `[T1]` | nom-pfx [T1] + op-stem(a) [T1] + stem [T3] |
| `L0871` | `jar_vessel` | **`ko`** | `ko` | `[T2]` | genre:conduit_figures(ko) [T2] |
| `L0872` | `jar_vessel` | **`gtr`** | `g-t-r` | `[T1]` | nom-pfx [T1] + line-init-lock(t) [T2] + nom-sfx [T1] |
| `L0873` | `mini_root_bulb` | **`aib`** | `a-i-b` | `[T1]` | para-skew [T2] + op-stem(i) [T1] + nom-sfx [T1] |
| `L0874` | `jar_vessel` | **`bk`** | `bk` | `[T3]` | stem(bk) [T3] |
| `L0875` | `jar_vessel` | **`iog`** | `i-o-g` | `[T1]` | nom-pfx [T1] + genre:botanical_single(o) [T2] + nom-sfx [T1] |
| `L0876` | `mini_root_bulb` | **`riqb`** | `riq-b` | `[T1]` | stem(riq) [T3] + nom-sfx [T1] |
| `L0877` | `jar_vessel` | **`agl`** | `a-g-l` | `[T2]` | para-skew [T2] + stem(g) [T3] + stem [T3] |
| `L0878` | `mini_root_bulb` | **`nng`** | `nn-g` | `[T1]` | stem(nn) [T3] + nom-sfx [T1] |
| `L0879` | `jar_vessel` | **`arp`** | `a-rp` | `[T2]` | para-skew [T2] + stem(rp) [T3] |
| `L0880` | `mini_root_bulb` | **`bbber`** | `b-bbe-r` | `[T1]` | nom-pfx [T1] + genre:botanical_single(bbe) [T2] + nom-sfx [T1] |
| `L0881` | `mini_root_bulb` | **`kai`** | `kai` | `[T3]` | stem(kai) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`ba`** | `ba` | `[HEADER/TOPIC] (CADENCE_CLOSER)` | line-final-lock(ba) [T2] |
| 0 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 1 | **`eheg`** | `eh-eg` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:miniature_grid_catalog(eg) [T2] |
| 1 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 1 | **`ib`** | `ib` | `[CADENCE CLOSER] (CADENCE_CLOSER)` | line-final-lock(ib) [T2] |
| 1 | **`b`** | `b` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(b) [T2] |
| 3 | **`em`** | `em` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(em) [T3] |
| 3 | **`thin`** | `th-in` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(in) [T3] |
| 4 | **`iie`** | `iie` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(iie) [T3] |
| 4 | **`thg`** | `thg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(thg) [T3] |
| 4 | **`pqem`** | `p-qem` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:botanical_single(qem) [T2] |
| 4 | **`tb icn`** | `tb · icn` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(tb) [T3] ; stem(icn) [T3] |
| 4 | **`aihn`** | `a-ihn` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(ihn) [T3] |
| 5 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 5 | **`aehef ira`** | `a-eh-ef · ira` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(eh) [T3] + para-skew [T2] ; stem(ira) [T3] |
| 5 | **`eq re`** | `eq · re` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(eq) [T3] ; genre:botanical_single(re) [T2] |
| 5 | **`bb`** | `bb` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(bb) [T2] |
| 6 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`eq`** (`x2`, lines `5–14`, `[T3]`): `eq [citation] -> eq [source/topic]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 60 lines / 182 v3 tokens (15 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=54, [T2]=47, [T3]=47. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 89v (part) and 90r as a jar-and-root catalog spread with 22 headers, 16 action clauses, 0 relational/container phrases, 42 connectors, 19 cadence closers, and 49 citation/label chunks. Lead tracked chain: eq [citation] -> eq [source/topic].

---

### C11: Radial Wheel — 57v (S115)

**(a) Apparatus / Visual Profile:** `1607x2000` px (`portrait`) · layout=`radial_wheel` · `4` lines / `70` words · `7` harvested labels · stars=`40` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.855, dark_ink=0.130, green=0.000, rust_red=0.003, blue=0.000, ochre_wash=0.012

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**

| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |
| :---: | ---: | :--- | :--- | :--- | :---: | :--- |
| `0` | 9.2° | `wheel_free_figure` | **`llbb`** | `l-lbb` | `[T1]` | nom-pfx [T1] + stem(lbb) [T3] |
| `3` | 95.5° | `wheel_star` | **`gha`** | `gha` | `[T3]` | stem(gha) [T3] |
| `5` | 166.3° | `wheel_free_figure` | **`cl`** | `c-l` | `[T3]` | stem(c) [T3] + stem [T3] |
| `6` | 195.2° | `wheel_free_figure` | **`kwr`** | `k-w-r` | `[T1]` | action-op [T1] + stem(w) [T3] + nom-sfx [T1] |
| `7` | 236.4° | `wheel_center_emblem` | **`cnw`** | `cnw` | `[T3]` | stem(cnw) [T3] |
| `8` | 260.0° | `wheel_free_figure` | **`pqo`** | `pqo` | `[T2]` | stem(pqo) [T3] |
| `10` | 325.1° | `wheel_center_emblem` | **`necrec`** | `necrec` | `[T3]` | stem(necrec) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 0 | **`itf`** | `itf` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(itf) [T3] |
| 1 | **`kkkbakr`** | `k-kkbak-r` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(kkbak) [T3] + nom-sfx [T1] |
| 1 | **`aat`** | `aat` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(aat) [T3] |
| 1 | **`kaikkhaat knwrkkcaakc`** | `k-aikkhaa-t · k-nwrkkcaakc` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(aikkhaa) [T3] + genre:conduit_figures [T2] ; action-op [T1] + stem(nwrkkcaakc) [T3] |
| 1 | **`bkkad lirblbblehgkbikl`** | `b-kkad · l-irblbblehgkbik-l` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(kkad) [T3] ; nom-pfx [T1] + stem(irblbblehgkbik) [T3] + stem [T3] |
| 1 | **`lkaahgl hapiahkkkpak`** | `l-kaahg-l · h-apiahkkkpa-k` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(kaahg) [T3] + stem [T3] ; para-skew [T2] + stem(apiahkkkpa) [T3] + genre:radial_wheel [T2] |
| 1 | **`katkgrl klkkkr`** | `k-atkgr-l · k-lkkk-r` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(atkgr) [T3] + stem [T3] ; action-op [T1] + stem(lkkk) [T3] + nom-sfx [T1] |
| 1 | **`wrkke chkrtkn`** | `wrkk-e · chkrtk-n` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(wrkk) [T3] + stem [T3] ; stem(chkrtk) [T3] + nom-sfx [T1] |
| 1 | **`hnhi kki`** | `h-nhi · kki` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(nhi) [T3] ; stem(kki) [T3] |
| 1 | **`hnhikb gkrlrdakklllhin`** | `h-nhik-b · g-krlrdakklllhi-n` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(nhik) [T3] + nom-sfx [T1] ; nom-pfx [T1] + stem(krlrdakklllhi) [T3] + nom-sfx [T1] |
| 1 | **`akhaaehk`** | `a-khaaeh-k` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(khaaeh) [T3] + genre:radial_wheel [T2] |
| 1 | **`qkaik`** | `q-kai-k` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(kai) [T3] + genre:radial_wheel [T2] |
| 2 | **`hqo`** | `hqo` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(hqo) [T3] |
| 2 | **`gk ahkkn`** | `gk · a-hkk-n` | `[CITATION_LABEL] (HEADER_OPEN)` | line-init-lock(gk) [T2] ; para-skew [T2] + stem(hkk) [T3] + nom-sfx [T1] |
| 2 | **`kk`** | `kk` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(kk) [T3] |
| 2 | **`kkkk`** | `k-kkk` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(kkk) [T3] |
| 2 | **`hakkqk bbbkhk`** | `h-akkq-k · b-bbkh-k` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(akkq) [T3] + genre:radial_wheel [T2] ; nom-pfx [T1] + stem(bbkh) [T3] + genre:radial_wheel [T2] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`tk`** (`x3`, lines `3–3`, `[T3]`): `tk [x3]`
- **`gk`** (`x2`, lines `2–2`, `[T2]`): `gk [x2]`
- **`kga`** (`x2`, lines `2–3`, `[T3]`): `kga [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 4 lines / 70 v3 tokens (7 harvested diagram labels; max adjacent multiplicity [x2]; 3 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=28, [T2]=11, [T3]=5. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 57v as a radial wheel with 2 headers, 7 action clauses, 0 relational/container phrases, 4 connectors, 3 cadence closers, and 28 citation/label chunks. Lead tracked chain: tk [x3].

---

### C12: Radial Wheel — 70v (part) (S128)

**(a) Apparatus / Visual Profile:** `2000x1912` px (`foldout`) · layout=`dense_text_starred` · `12` lines / `54` words · `27` harvested labels · stars=`45` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.891, dark_ink=0.101, green=0.002, rust_red=0.000, blue=0.003, ochre_wash=0.003

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**

| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |
| :---: | ---: | :--- | :--- | :--- | :---: | :--- |
| `0` | 1.1° | `wheel_free_figure` | **`qefbcmul`** | `q-efbcmu-l` | `[T1]` | nom-pfx [T1] + stem(efbcmu) [T3] + stem [T3] |
| `0` | 17.4° | `wheel_free_figure` | **`aac`** | `aa-c` | `[T3]` | stem [T3] + stem(c) [T3] |
| `1` | 40.0° | `wheel_free_figure` | **`nccbrcne`** | `nccbrcn-e` | `[T3]` | stem(nccbrcn) [T3] + stem [T3] |
| `1` | 51.0° | `wheel_star` | **`ag`** | `ag` | `[T3]` | stem(ag) [T3] |
| `2` | 69.5° | `wheel_free_figure` | **`qa`** | `qa` | `[T3]` | stem(qa) [T3] |
| `2` | 78.8° | `wheel_star` | **`ac`** | `ac` | `[T3]` | stem(ac) [T3] |
| `2` | 88.8° | `wheel_free_figure` | **`bcaiie`** | `b-caii-e` | `[T1]` | nom-pfx [T1] + stem(caii) [T3] + stem [T3] |
| `3` | 101.7° | `wheel_star` | **`baa`** | `baa` | `[T3]` | stem(baa) [T3] |
| `3` | 106.1° | `wheel_star` | **`lg`** | `l-g` | `[T1]` | nom-pfx [T1] + stem(g) [T3] |
| `3` | 114.5° | `wheel_star` | **`th`** | `th` | `[T3]` | stem(th) [T3] |
| `4` | 121.6° | `wheel_star` | **`aa`** | `aa` | `[T2]` | genre:radial_wheel(aa) [T2] |
| `5` | 168.4° | `wheel_free_figure` | **`ccduc`** | `ccduc` | `[T3]` | stem(ccduc) [T3] |
| `5` | 175.1° | `wheel_free_figure` | **`r ai`** | `r` | `[T2]` | genre:radial_wheel(r) [T2] |
| `5` | 176.3° | `wheel_free_figure` | **`grr`** | `g-r-r` | `[T1]` | nom-pfx [T1] + line-final-lock(r) [T2] + nom-sfx [T1] |
| `5` | 176.9° | `wheel_free_figure` | **`rean`** | `rea-n` | `[T1]` | stem(rea) [T3] + nom-sfx [T1] |
| `6` | 196.3° | `wheel_free_figure` | **`efuccd`** | `ef-uccd` | `[T1]` | action-op [T1] + stem(uccd) [T3] |
| `7` | 222.4° | `wheel_free_figure` | **`eir`** | `e-i-r` | `[T1]` | para-skew [T2] + op-stem(i) [T1] + nom-sfx [T1] |
| `7` | 238.0° | `wheel_star` | **`w w`** | `w` | `[T3]` | stem(w) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`blb`** | `blb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(blb) [T3] |
| 1 | **`aba`** | `aba` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(aba) [T3] |
| 2 | **`b`** | `b` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(b) [T2] |
| 3 | **`aiaiibo`** | `a-iaiib-o` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(iaiib) [T3] + para-skew [T2] |
| 3 | **`qubbi ikaeqn`** | `q-ubb-i · i-kaeq-n` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ubb) [T3] + nom-sfx [T1] ; nom-pfx [T1] + stem(kaeq) [T3] + nom-sfx [T1] |
| 3 | **`ehaiclibr`** | `eh-aiclib-r` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(aiclib) [T3] + nom-sfx [T1] |
| 3 | **`bh bbbqb`** | `bh · b-bbq-b` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(bh) [T3] ; nom-pfx [T1] + stem(bbq) [T3] + nom-sfx [T1] |
| 3 | **`qiao aiernrqb`** | `q-iao · a-iernrq-b` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iao) [T3] ; para-skew [T2] + stem(iernrq) [T3] + nom-sfx [T1] |
| 3 | **`drenthihnl giaf`** | `drenthihn-l · g-iaf` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(drenthihn) [T3] + stem [T3] ; nom-pfx [T1] + stem(iaf) [T3] |
| 3 | **`biihqeaa secke`** | `b-iihqe-aa · seck-e` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iihqe) [T3] + stem [T3] ; stem(seck) [T3] + stem [T3] |
| 3 | **`caehip bka`** | `caehip · bka` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(caehip) [T3] ; stem(bka) [T3] |
| 3 | **`igqkb`** | `i-gqk-b` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(gqk) [T3] + nom-sfx [T1] |
| 3 | **`ko`** | `ko` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:conduit_figures(ko) [T2] |
| 3 | **`irii`** | `i-rii` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(rii) [T3] |
| 3 | **`qucm`** | `q-ucm` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(ucm) [T3] |
| 4 | **`prbe`** | `p-rbe` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(rbe) [T3] |
| 4 | **`irerkkla`** | `i-rerkkl-a` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(rerkkl) [T3] + stem [T3] |
| 4 | **`ka`** | `ka` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ka) [T3] |

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 12 lines / 54 v3 tokens (27 harvested diagram labels; max adjacent multiplicity [x1]; 0 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=23, [T2]=11, [T3]=6. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 70v (part) as a radial wheel with 2 headers, 5 action clauses, 0 relational/container phrases, 4 connectors, 2 cadence closers, and 27 citation/label chunks. Lead tracked chain: No recurring multi-step chain detected.

---

### C13: Radial Wheel — 70v (part) (S129)

**(a) Apparatus / Visual Profile:** `1610x2000` px (`portrait`) · layout=`radial_wheel` · `6` lines / `60` words · `17` harvested labels · stars=`30` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.828, dark_ink=0.159, green=0.001, rust_red=0.001, blue=0.003, ochre_wash=0.008

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**

| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |
| :---: | ---: | :--- | :--- | :--- | :---: | :--- |
| `0` | 14.4° | `wheel_free_figure` | **`efefl`** | `ef-ef-l` | `[T1]` | action-op [T1] + stem(ef) [T3] + stem [T3] |
| `1` | 30.0° | `wheel_free_figure` | **`iii`** | `iii` | `[T3]` | stem(iii) [T3] |
| `1` | 31.6° | `wheel_free_figure` | **`eke`** | `e-k-e` | `[T2]` | para-skew [T2] + line-init-lock(k) [T2] + stem [T3] |
| `2` | 61.2° | `wheel_free_figure` | **`inafa`** | `i-naf-a` | `[T1]` | nom-pfx [T1] + stem(naf) [T3] + stem [T3] |
| `2` | 63.4° | `wheel_free_figure` | **`ieqin`** | `i-eqi-n` | `[T1]` | nom-pfx [T1] + stem(eqi) [T3] + nom-sfx [T1] |
| `2` | 71.2° | `wheel_free_figure` | **`kie`** | `kie` | `[T3]` | stem(kie) [T3] |
| `2` | 79.0° | `wheel_free_figure` | **`qcwccd`** | `q-cwccd` | `[T1]` | nom-pfx [T1] + stem(cwccd) [T3] |
| `3` | 95.7° | `wheel_free_figure` | **`ta`** | `ta` | `[T1]` | citation-stem(ta) [T1] |
| `3` | 105.1° | `wheel_free_figure` | **`uccc`** | `uccc` | `[T3]` | stem(uccc) [T3] |
| `3` | 111.2° | `wheel_free_figure` | **`iua`** | `i-u-a` | `[T1]` | nom-pfx [T1] + stem(u) [T3] + stem [T3] |
| `4` | 125.0° | `wheel_star` | **`ag`** | `ag` | `[T3]` | stem(ag) [T3] |
| `5` | 179.2° | `wheel_star` | **`aaac`** | `aa-ac` | `[T3]` | stem [T3] + stem(ac) [T3] |
| `6` | 202.8° | `wheel_star` | **`ban`** | `b-a-n` | `[T1]` | nom-pfx [T1] + op-stem(a) [T1] + nom-sfx [T1] |
| `7` | 237.5° | `wheel_free_figure` | **`ekiao`** | `e-ki-ao` | `[T2]` | para-skew [T2] + stem(ki) [T3] + para-skew [T2] |
| `9` | 283.9° | `wheel_free_figure` | **`pio`** | `pio` | `[T3]` | stem(pio) [T3] |
| `11` | 347.2° | `wheel_free_figure` | **`t`** | `t` | `[T2]` | stem(t) [T3] |
| `11` | 356.1° | `wheel_free_figure` | **`iraccd`** | `i-raccd` | `[T1]` | nom-pfx [T1] + stem(raccd) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`bb k`** | `bb · k` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(bb) [T2] ; connector(k) [T1] |
| 1 | **`qbb`** | `qbb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(qbb) [T3] |
| 2 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 2 | **`kn sbreit`** | `kn · sbrei-t` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(kn) [T3] ; stem(sbrei) [T3] + genre:conduit_figures [T2] |
| 2 | **`are`** | `are` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(are) [T3] |
| 2 | **`kk kk`** | `kk · kk` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(kk) [T3] [x2] |
| 2 | **`akk gkeg`** | `akk · g-keg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(akk) [T3] ; nom-pfx [T1] + stem(keg) [T3] |
| 2 | **`rk`** | `rk` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(rk) [T3] |
| 3 | **`gef`** | `gef` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(gef) [T3] |
| 3 | **`iiiegg`** | `i-iieg-g` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iieg) [T3] + nom-sfx [T1] |
| 3 | **`kckakgeg`** | `k-ckakg-eg` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ckakg) [T3] + stem [T3] |
| 3 | **`aqn bkk`** | `aqn · bkk` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(aqn) [T3] ; stem(bkk) [T3] |
| 3 | **`rcccleke kia`** | `rccclek-e · kia` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(rccclek) [T3] + stem [T3] ; stem(kia) [T3] |
| 3 | **`wkkka aiab`** | `wkkk-a · a-iab` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(wkkk) [T3] + stem [T3] ; para-skew [T2] + stem(iab) [T3] |
| 3 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 3 | **`qcf walcbiieab`** | `qcf · walcbiiea-b` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(qcf) [T3] ; stem(walcbiiea) [T3] + nom-sfx [T1] |
| 3 | **`ehbii`** | `eh-bii` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(bii) [T3] |
| 3 | **`tb`** | `tb` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(tb) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`iko`** (`x2`, lines `5–5`, `[T1]`): `p-(iko) -> k-(iko)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 6 lines / 60 v3 tokens (17 harvested diagram labels; max adjacent multiplicity [x2]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=22, [T2]=4, [T3]=12. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 70v (part) as a radial wheel with 2 headers, 4 action clauses, 0 relational/container phrases, 5 connectors, 4 cadence closers, and 23 citation/label chunks. Lead tracked chain: p-(iko) -> k-(iko).

---

### C14: Radial Wheel — 72v (part) (S132)

**(a) Apparatus / Visual Profile:** `2000x1270` px (`foldout`) · layout=`radial_wheel` · `23` lines / `37` words · `43` harvested labels · stars=`17` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.924, dark_ink=0.073, green=0.000, rust_red=0.000, blue=0.001, ochre_wash=0.002

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**

| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |
| :---: | ---: | :--- | :--- | :--- | :---: | :--- |
| `0` | 12.8° | `wheel_free_figure` | **`ka`** | `ka` | `[T2]` | stem(ka) [T3] |
| `0` | 29.5° | `wheel_free_figure` | **`el`** | `el` | `[T2]` | genre:botanical_single(el) [T2] |
| `1` | 31.0° | `wheel_free_figure` | **`th`** | `th` | `[T3]` | stem(th) [T3] |
| `1` | 31.9° | `wheel_free_figure` | **`roet`** | `roe-t` | `[T2]` | stem(roe) [T3] + genre:conduit_figures [T2] |
| `1` | 34.8° | `wheel_center_emblem` | **`baicc`** | `b-aicc` | `[T1]` | nom-pfx [T1] + stem(aicc) [T3] |
| `1` | 55.6° | `wheel_free_figure` | **`c`** | `c` | `[T1]` | label-tag(c) [T1] |
| `2` | 65.7° | `wheel_star` | **`tf`** | `tf` | `[T3]` | stem(tf) [T3] |
| `2` | 73.7° | `wheel_free_figure` | **`ta`** | `ta` | `[T1]` | citation-stem(ta) [T1] |
| `2` | 75.0° | `wheel_free_figure` | **`tq`** | `tq` | `[T3]` | stem(tq) [T3] |
| `2` | 77.6° | `wheel_star` | **`okb`** | `o-k-b` | `[T1]` | action-op [T1] + line-init-lock(k) [T2] + nom-sfx [T1] |
| `2` | 80.8° | `wheel_star` | **`rr r`** | `rr` | `[T3]` | stem(rr) [T3] |
| `2` | 82.6° | `wheel_center_emblem` | **`k`** | `k` | `[T1]` | connector(k) [T1] |
| `3` | 99.8° | `wheel_star` | **`lq`** | `l-q` | `[T1]` | nom-pfx [T1] + genre:botanical_single(q) [T2] |
| `3` | 104.6° | `wheel_free_figure` | **`t`** | `t` | `[T2]` | stem(t) [T3] |
| `3` | 108.6° | `wheel_free_figure` | **`i ab`** | `i` | `[T1]` | connector(i) [T1] |
| `3` | 117.4° | `wheel_free_figure` | **`e e`** | `e` | `[T2]` | genre:botanical_single(e) [T2] |
| `3` | 119.4° | `wheel_free_figure` | **`tn`** | `tn` | `[T3]` | stem(tn) [T3] |
| `4` | 131.4° | `wheel_free_figure` | **`nt`** | `n-t` | `[T2]` | stem(n) [T3] + genre:conduit_figures [T2] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`kai`** | `kai` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(kai) [T3] |
| 1 | **`e e`** | `e · e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] [x2] |
| 1 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 1 | **`bng`** | `bng` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(bng) [T3] |
| 2 | **`al`** | `al` | `[CITATION_LABEL] (HEADER_OPEN)` | line-init-lock(al) [T2] |
| 3 | **`a ag`** | `a · ag` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] ; stem(ag) [T3] |
| 4 | **`k a`** | `k · a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] ; connector(a) [T1] |
| 4 | **`p`** | `p` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(p) [T1] |
| 5 | **`a aa`** | `a · aa` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] ; genre:radial_wheel(aa) [T2] |
| 6 | **`caaia`** | `caai-a` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem(caai) [T3] + stem [T3] |
| 6 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 7 | **`ae`** | `ae` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ae) [T3] |
| 9 | **`ge`** | `ge` | `[HEADER/TOPIC] (HEADER_OPEN)` | line-init-lock(ge) [T2] |
| 10 | **`iig`** | `iig` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(iig) [T3] |
| 10 | **`bbhgn kga`** | `b-bhg-n · kga` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(bhg) [T3] + nom-sfx [T1] ; stem(kga) [T3] |
| 10 | **`i eg`** | `i · eg` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(i) [T1] ; genre:miniature_grid_catalog(eg) [T2] |
| 11 | **`ir`** | `ir` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ir) [T3] |
| 11 | **`hi`** | `hi` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(hi) [T3] |

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 23 lines / 37 v3 tokens (43 harvested diagram labels; max adjacent multiplicity [x2]; 0 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=12, [T2]=8, [T3]=11. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 72v (part) as a radial wheel with 4 headers, 0 action clauses, 0 relational/container phrases, 12 connectors, 1 cadence closers, and 14 citation/label chunks. Lead tracked chain: No recurring multi-step chain detected.

---

### C15: Radial Wheel — 85v and 86r (foldout) (S159)

**(a) Apparatus / Visual Profile:** `2000x1834` px (`foldout`) · layout=`radial_wheel` · `35` lines / `63` words · `46` harvested labels · stars=`75` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.823, dark_ink=0.143, green=0.001, rust_red=0.001, blue=0.021, ochre_wash=0.011

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Radial Wheel Sector-by-Sector Labels (`labels_v3.json`):**

| Sector | Angle | Role | v3 Text | Morph | Best Tier | Reading |
| :---: | ---: | :--- | :--- | :--- | :---: | :--- |
| `0` | 4.3° | `wheel_free_figure` | **`ike`** | `ike` | `[T3]` | stem(ike) [T3] |
| `0` | 13.4° | `wheel_star` | **`crww`** | `crww` | `[T3]` | stem(crww) [T3] |
| `0` | 18.9° | `wheel_free_figure` | **`iiaa`** | `i-i-aa` | `[T1]` | nom-pfx [T1] + op-stem(i) [T1] + stem [T3] |
| `0` | 24.4° | `wheel_free_figure` | **`uari`** | `uar-i` | `[T1]` | stem(uar) [T3] + nom-sfx [T1] |
| `1` | 38.8° | `wheel_center_emblem` | **`inhegi`** | `i-nheg-i` | `[T1]` | nom-pfx [T1] + stem(nheg) [T3] + nom-sfx [T1] |
| `1` | 41.4° | `wheel_free_figure` | **`bat`** | `b-a-t` | `[T1]` | nom-pfx [T1] + op-stem(a) [T1] + genre:conduit_figures [T2] |
| `1` | 42.0° | `wheel_free_figure` | **`ria`** | `ria` | `[T3]` | stem(ria) [T3] |
| `1` | 44.2° | `wheel_free_figure` | **`aciic`** | `a-ciic` | `[T2]` | para-skew [T2] + stem(ciic) [T3] |
| `1` | 59.3° | `wheel_tub_figure` | **`igc`** | `i-gc` | `[T1]` | nom-pfx [T1] + stem(gc) [T3] |
| `2` | 63.9° | `wheel_tub_figure` | **`kbbc`** | `k-bbc` | `[T1]` | action-op [T1] + stem(bbc) [T3] |
| `2` | 64.0° | `wheel_free_figure` | **`dalu`** | `dalu` | `[T3]` | stem(dalu) [T3] |
| `2` | 65.3° | `wheel_free_figure` | **`cbri`** | `cbr-i` | `[T1]` | stem(cbr) [T3] + nom-sfx [T1] |
| `2` | 67.2° | `wheel_free_figure` | **`rr`** | `rr` | `[T3]` | stem(rr) [T3] |
| `2` | 69.2° | `wheel_star` | **`ibing`** | `i-bin-g` | `[T1]` | nom-pfx [T1] + stem(bin) [T3] + nom-sfx [T1] |
| `2` | 85.0° | `wheel_free_figure` | **`thaktn`** | `th-akt-n` | `[T1]` | action-op [T1] + stem(akt) [T3] + nom-sfx [T1] |
| `2` | 87.1° | `wheel_center_emblem` | **`reh`** | `reh` | `[T3]` | stem(reh) [T3] |
| `2` | 87.5° | `wheel_free_figure` | **`ie`** | `ie` | `[T2]` | genre:botanical_single(ie) [T2] |
| `2` | 88.7° | `wheel_star` | **`cbc`** | `cbc` | `[T3]` | stem(cbc) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`b`** | `b` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(b) [T2] |
| 0 | **`kkkkkk`** | `k-kkkk-k` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(kkkk) [T3] + genre:radial_wheel [T2] |
| 1 | **`ullib`** | `ulli-b` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem(ulli) [T3] + nom-sfx [T1] |
| 1 | **`iaiiai`** | `i-aiia-i` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(aiia) [T3] + nom-sfx [T1] |
| 2 | **`t a`** | `t · a` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(t) [T3] ; connector(a) [T1] |
| 2 | **`r k`** | `r · k` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:radial_wheel(r) [T2] ; connector(k) [T1] |
| 3 | **`c`** | `c` | `[CONNECTOR PARTICLE] (PARTICLE)` | label-tag(c) [T1] |
| 3 | **`akkkkkla`** | `a-kkkkkl-a` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(kkkkkl) [T3] + stem [T3] |
| 4 | **`ba`** | `ba` | `[HEADER/TOPIC] (CADENCE_CLOSER)` | line-final-lock(ba) [T2] |
| 4 | **`ka`** | `ka` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ka) [T3] |
| 4 | **`kii`** | `kii` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(kii) [T3] |
| 5 | **`irr`** | `irr` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(irr) [T3] |
| 5 | **`ggg`** | `ggg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ggg) [T3] |
| 5 | **`ier`** | `ier` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ier) [T3] |
| 6 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 7 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 7 | **`rraiiarhiacggn`** | `rraiiarhiacgg-n` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(rraiiarhiacgg) [T3] + nom-sfx [T1] |
| 7 | **`i`** | `i` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(i) [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`kki`** (`x2`, lines `23–23`, `[T1]`): `k-(kki) -> kki [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 35 lines / 63 v3 tokens (46 harvested diagram labels; max adjacent multiplicity [x1]; 1 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=28, [T2]=12, [T3]=19. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 85v and 86r (foldout) as a radial wheel with 6 headers, 2 action clauses, 0 relational/container phrases, 18 connectors, 6 cadence closers, and 27 citation/label chunks. Lead tracked chain: k-(kki) -> kki [citation].

---

### C16: Conduit / Hydro-Thermal Process — 78v (S143)

**(a) Apparatus / Visual Profile:** `1533x2000` px (`portrait`) · layout=`conduit_figures` · `36` lines / `238` words · `1` harvested labels · stars=`2` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.813, dark_ink=0.154, green=0.025, rust_red=0.000, blue=0.003, ochre_wash=0.004

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0677` | `conduit_figure` | **`kka`** | `kka` | `[T3]` | stem(kka) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`taa`** | `taa` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(taa) [T3] |
| 1 | **`behqo`** | `b-eh-qo` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(eh) [T3] + aspect/state [T1] |
| 1 | **`ehpqo oeko`** | `eh-pqo · o-eko` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(pqo) [T2] ; action-op [T1] + genre:dense_text_starred(eko) [T2] |
| 1 | **`lbpo`** | `l-bpo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(bpo) [T3] |
| 1 | **`ta`** | `ta` | `[CONNECTOR PARTICLE] (PARTICLE)` | citation-stem(ta) [T1] |
| 1 | **`egef qelkaiqo`** | `e-gef · q-elkai-qo` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(gef) [T3] ; nom-pfx [T1] + stem(elkai) [T3] + aspect/state [T1] |
| 1 | **`thin`** | `th-in` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(in) [T3] |
| 2 | **`qaqo`** | `q-aqo` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + genre:conduit_figures(aqo) [T2] |
| 2 | **`thqnlaik`** | `th-qnlai-k` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(qnlai) [T3] + genre:radial_wheel [T2] |
| 2 | **`kqo`** | `kqo` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:conduit_figures(kqo) [T2] |
| 2 | **`ehao`** | `eh-ao` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ao) [T3] |
| 2 | **`hqo qufqef`** | `hqo · q-ufq-ef` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(hqo) [T3] ; nom-pfx [T1] + stem(ufq) [T3] + para-skew [T2] |
| 2 | **`agehnqug`** | `a-gehnqu-g` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(gehnqu) [T3] + nom-sfx [T1] |
| 3 | **`l`** | `l` | `[HEADER/TOPIC] (CONTENT_STEM)` | genre:botanical_single(l) [T2] |
| 3 | **`kqo iegiirefaio`** | `kqo · i-egiirefai-o` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:conduit_figures(kqo) [T2] ; nom-pfx [T1] + stem(egiirefai) [T3] + para-skew [T2] |
| 3 | **`tahaoaebqiqi`** | `t-ahaoaebqiq-i` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ahaoaebqiq) [T3] + nom-sfx [T1] |
| 4 | **`tabhqaobiikrefkgin`** | `t-abhqaobiikrefkgi-n` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(abhqaobiikrefkgi) [T3] + nom-sfx [T1] |
| 4 | **`ei aqo`** | `ei · aqo` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ei) [T3] ; genre:conduit_figures(aqo) [T2] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`af`** (`x3`, lines `25–30`, `[T1]`): `eh-(af) -> th-(af) -> af [citation]`
- **`iqo`** (`x3`, lines `14–14`, `[T1]`): `iqo [citation] -> th-(iqo) -> iqo [citation]`
- **`iqo`** (`x3`, lines `26–29`, `[T1]`): `iqo [citation] -> eh-(iqo) -> iqo [citation]`
- **`aao`** (`x2`, lines `25–26`, `[T1]`): `aao [citation] -> ef-(aao)`
- **`aqo`** (`x2`, lines `18–19`, `[T1]`): `aqo [citation] -> eh-(aqo)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 36 lines / 238 v3 tokens (1 harvested diagram labels; max adjacent multiplicity [x2]; 17 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=108, [T2]=41, [T3]=41. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 78v as a conduit / hydro-thermal process with 24 headers, 53 action clauses, 0 relational/container phrases, 29 connectors, 20 cadence closers, and 64 citation/label chunks. Lead tracked chain: eh-(af) -> th-(af) -> af [citation].

---

### C17: Conduit / Hydro-Thermal Process — 79v (S145)

**(a) Apparatus / Visual Profile:** `1514x2000` px (`portrait`) · layout=`conduit_figures` · `52` lines / `326` words · `1` harvested labels · stars=`25` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.790, dark_ink=0.164, green=0.041, rust_red=0.000, blue=0.002, ochre_wash=0.003

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0678` | `conduit_figure` | **`gka`** | `gka` | `[T3]` | stem(gka) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`ar`** | `ar` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(ar) [T3] |
| 1 | **`hggqiqo`** | `h-ggqi-qo` | `[HEADER/TOPIC] (OP_ASPECT_FORM)` | para-skew [T2] + stem(ggqi) [T3] + aspect/state [T1] |
| 1 | **`egbsemo`** | `e-gbsem-o` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(gbsem) [T3] + para-skew [T2] |
| 1 | **`kkbbeg`** | `k-kbb-eg` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(kbb) [T3] + stem [T3] |
| 1 | **`ebbiriqo ebbaegen`** | `e-bbiri-qo · e-bbaege-n` | `[CITATION_LABEL] (OP_ASPECT_FORM)` | para-skew [T2] + stem(bbiri) [T3] + aspect/state [T1] ; para-skew [T2] + stem(bbaege) [T3] + nom-sfx [T1] |
| 1 | **`ege`** | `ege` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ege) [T3] |
| 2 | **`ansaqibethpg`** | `a-nsaqibethp-g` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(nsaqibethp) [T3] + nom-sfx [T1] |
| 2 | **`oenbib`** | `o-enbi-b` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(enbi) [T3] + nom-sfx [T1] |
| 2 | **`iaie ahi`** | `i-aie · ahi` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(aie) [T3] ; stem(ahi) [T3] |
| 2 | **`aio`** | `aio` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(aio) [T3] |
| 2 | **`oehaqo`** | `o-eha-qo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + genre:conduit_figures(eha) [T2] + aspect/state [T1] |
| 3 | **`eko`** | `eko` | `[HEADER/TOPIC] (CONTENT_STEM)` | genre:dense_text_starred(eko) [T2] |
| 3 | **`thacd`** | `th-acd` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(acd) [T3] |
| 3 | **`aiiqo`** | `a-ii-qo` | `[CITATION_LABEL] (OP_ASPECT_FORM)` | para-skew [T2] + stem(ii) [T3] + aspect/state [T1] |
| 3 | **`okhkiqo thiggo`** | `o-khki-qo · th-igg-o` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(khki) [T3] + aspect/state [T1] ; action-op [T1] + stem(igg) [T3] + para-skew [T2] |
| 3 | **`qbulug`** | `q-bulu-g` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(bulu) [T3] + nom-sfx [T1] |
| 4 | **`qefkie`** | `q-efki-e` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(efki) [T3] + stem [T3] |
| 5 | **`fqkqo`** | `fqk-qo` | `[HEADER/TOPIC] (OP_ASPECT_FORM)` | stem(fqk) [T3] + aspect/state [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`eht`** (`x4`, lines `35–49`, `[T1]`): `eht [terminal(close)] -> eht [citation] -> o-(eht)`
- **`ai`** (`x3`, lines `9–32`, `[T1]`): `ai [source/topic] -> ai [terminal(qo)] -> eh-(ai)`
- **`aqo`** (`x7`, lines `5–22`, `[T1]`): `th-(aqo) -> k-(aqo) -> th-(aqo) -> aqo [citation] -> th-(aqo)`
- **`ucc`** (`x5`, lines `7–34`, `[T1]`): `th-(ucc) -> eh-(ucc) -> ucc [citation] -> t-(ucc)`
- **`iqo`** (`x4`, lines `10–33`, `[T1]`): `th-(iqo) -> k-(iqo)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 52 lines / 326 v3 tokens (1 harvested diagram labels; max adjacent multiplicity [x1]; 32 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=158, [T2]=41, [T3]=65. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 79v as a conduit / hydro-thermal process with 35 headers, 83 action clauses, 0 relational/container phrases, 28 connectors, 30 cadence closers, and 88 citation/label chunks. Lead tracked chain: eht [terminal(close)] -> eht [citation] -> o-(eht).

---

### C18: Conduit / Hydro-Thermal Process — 86v (part) (part of 85-86 foldout) (S158)

**(a) Apparatus / Visual Profile:** `2000x1547` px (`foldout`) · layout=`dense_text_starred` · `123` lines / `642` words · `0` harvested labels · stars=`171` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.827, dark_ink=0.169, green=0.000, rust_red=0.000, blue=0.001, ochre_wash=0.003

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`ahuf`** | `a-huf` | `[HEADER/TOPIC] (CONTENT_STEM)` | para-skew [T2] + stem(huf) [T3] |
| 0 | **`aha`** | `aha` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:dense_text_starred(aha) [T2] |
| 0 | **`kaqo`** | `k-aqo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(aqo) [T2] |
| 0 | **`fbpo kka`** | `fbp-o · kka` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(fbp) [T3] + para-skew [T2] ; stem(kka) [T3] |
| 0 | **`aeba ebe`** | `a-eba · ebe` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(eba) [T3] ; stem(ebe) [T3] |
| 0 | **`bhuc qsem`** | `b-huc · q-sem` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(huc) [T3] ; nom-pfx [T1] + stem(sem) [T3] |
| 0 | **`uccd`** | `uccd` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(uccd) [T3] |
| 0 | **`ebo`** | `ebo` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ebo) [T3] |
| 1 | **`etiqo`** | `e-ti-qo` | `[HEADER/TOPIC] (OP_ASPECT_FORM)` | para-skew [T2] + stem(ti) [T3] + aspect/state [T1] |
| 1 | **`thuc`** | `th-uc` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(uc) [T3] |
| 1 | **`ko`** | `ko` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:conduit_figures(ko) [T2] |
| 1 | **`ahug aeg`** | `a-hug · aeg` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(hug) [T3] ; stem(aeg) [T3] |
| 1 | **`khpk`** | `k-hpk` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(hpk) [T3] |
| 1 | **`huf`** | `huf` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(huf) [T3] |
| 1 | **`ef`** | `ef` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ef) [T3] |
| 1 | **`kf`** | `kf` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(kf) [T3] |
| 1 | **`ehef`** | `eh-ef` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ef) [T3] |
| 1 | **`enhqn`** | `e-nhq-n` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(nhq) [T3] + nom-sfx [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`uccc`** (`x3`, lines `14–19`, `[T1]`): `uccc [citation] -> t-(uccc) -> uccc [terminal(close)]`
- **`uc`** (`x2`, lines `29–30`, `[T1]`): `eh-(uc) -> uc [terminal(close)]`
- **`ucc`** (`x3`, lines `13–15`, `[T1]`): `eh-(ucc) -> ucc [citation] -> th-(ucc)`
- **`uccc`** (`x3`, lines `22–26`, `[T1]`): `uccc [citation] -> eh-(uccc)`
- **`ba`** (`x2`, lines `79–81`, `[T2]`): `ba [x2]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 123 lines / 642 v3 tokens (0 harvested diagram labels; max adjacent multiplicity [x2]; 22 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=252, [T2]=118, [T3]=132. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 86v (part) (part of 85-86 foldout) as a conduit / hydro-thermal process with 70 headers, 103 action clauses, 0 relational/container phrases, 85 connectors, 50 cadence closers, and 194 citation/label chunks. Lead tracked chain: uccc [citation] -> t-(uccc) -> uccc [terminal(close)].

---

### C19: Conduit / Hydro-Thermal Process — 75r (S136)

**(a) Apparatus / Visual Profile:** `1517x2000` px (`portrait`) · layout=`conduit_figures` · `73` lines / `331` words · `3` harvested labels · stars=`132` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.718, dark_ink=0.224, green=0.050, rust_red=0.001, blue=0.003, ochre_wash=0.003

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0659` | `conduit_figure` | **`lua`** | `l-u-a` | `[T1]` | nom-pfx [T1] + stem(u) [T3] + stem [T3] |
| `L0660` | `conduit_figure` | **`ar`** | `ar` | `[T3]` | stem(ar) [T3] |
| `L0661` | `conduit_figure` | **`tqa`** | `tqa` | `[T3]` | stem(tqa) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`bspqobelo`** | `b-spqobel-o` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(spqobel) [T3] + para-skew [T2] |
| 1 | **`ehtoeheb ponsp`** | `eh-toehe-b · p-onsp` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(toehe) [T3] + nom-sfx [T1] ; action-op [T1] + stem(onsp) [T3] |
| 1 | **`hug`** | `hug` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(hug) [T3] |
| 1 | **`kiqo`** | `k-iqo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + op-stem(iqo) [T1] |
| 2 | **`qer iriaa`** | `qer · i-ri-aa` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(qer) [T3] ; nom-pfx [T1] + stem(ri) [T3] + stem [T3] |
| 3 | **`aaef`** | `aa-ef` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem [T3] + stem(ef) [T3] |
| 3 | **`thpqo piqoha`** | `th-pqo · p-iqoh-a` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(pqo) [T2] ; action-op [T1] + stem(iqoh) [T3] + stem [T3] |
| 3 | **`baihaoaw`** | `b-aihaoaw` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(aihaoaw) [T3] |
| 4 | **`ahaat`** | `a-haa-t` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(haa) [T3] + genre:conduit_figures [T2] |
| 4 | **`tcd aiiqo`** | `tcd · a-ii-qo` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(tcd) [T3] ; para-skew [T2] + stem(ii) [T3] + aspect/state [T1] |
| 4 | **`gnacg`** | `g-nac-g` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(nac) [T3] + nom-sfx [T1] |
| 4 | **`efhum`** | `ef-hum` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(hum) [T3] |
| 5 | **`ohie`** | `o-hie` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(hie) [T3] |
| 5 | **`fkaha`** | `fkah-a` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(fkah) [T3] + stem [T3] |
| 5 | **`qo`** | `qo` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:conduit_figures(qo) [T2] |
| 5 | **`aio`** | `aio` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(aio) [T3] |
| 5 | **`aiethit`** | `a-iethi-t` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(iethi) [T3] + genre:conduit_figures [T2] |
| 6 | **`aaibkc`** | `aa-ibkc` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem [T3] + stem(ibkc) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ao`** (`x4`, lines `66–72`, `[T1]`): `tk-(ao) -> ao [terminal(close)] -> eh-(ao)`
- **`aqo`** (`x3`, lines `53–58`, `[T1]`): `eh-(aqo) -> th-(aqo) -> aqo [terminal(close)]`
- **`ki`** (`x2`, lines `30–37`, `[T1]`): `ki [terminal(close)] -> th-(ki)`
- **`iqo`** (`x6`, lines `1–24`, `[T1]`): `k-(iqo) -> iqo [citation] -> iqo [source/topic] -> t-(iqo) -> th-(iqo)`
- **`iio`** (`x4`, lines `6–41`, `[T1]`): `iio [citation] -> k-(iio) -> iio [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 73 lines / 331 v3 tokens (3 harvested diagram labels; max adjacent multiplicity [x1]; 32 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=156, [T2]=58, [T3]=65. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 75r as a conduit / hydro-thermal process with 46 headers, 85 action clauses, 0 relational/container phrases, 32 connectors, 32 cadence closers, and 84 citation/label chunks. Lead tracked chain: tk-(ao) -> ao [terminal(close)] -> eh-(ao).

---

### C20: Conduit / Hydro-Thermal Process — 82v (S151)

**(a) Apparatus / Visual Profile:** `1521x2000` px (`portrait`) · layout=`conduit_figures` · `46` lines / `302` words · `3` harvested labels · stars=`21` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.775, dark_ink=0.170, green=0.044, rust_red=0.002, blue=0.007, ochre_wash=0.002

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L0687` | `conduit_figure` | **`ehago`** | `eh-ag-o` | `[T1]` | action-op [T1] + stem(ag) [T3] + para-skew [T2] |
| `L0688` | `conduit_figure` | **`abh`** | `a-bh` | `[T2]` | para-skew [T2] + stem(bh) [T3] |
| `L0689` | `conduit_figure` | **`qcn`** | `qcn` | `[T3]` | stem(qcn) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`abb`** | `abb` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(abb) [T3] |
| 0 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 1 | **`sessef`** | `sess-ef` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem(sess) [T3] + para-skew [T2] |
| 1 | **`ekaao`** | `e-ka-ao` | `[CITATION_LABEL] (HEADER_OPEN)` | para-skew [T2] + line-init-lock(ka) [T2] + para-skew [T2] |
| 1 | **`thiiqo thaa`** | `th-ii-qo · th-aa` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ii) [T3] + aspect/state [T1] ; action-op [T1] + line-init-lock(aa) [T2] |
| 1 | **`iref`** | `i-ref` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + genre:botanical_single(ref) [T2] |
| 1 | **`tnsia`** | `t-nsi-a` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(nsi) [T3] + stem [T3] |
| 1 | **`ebbqef qeg`** | `e-bbq-ef · qeg` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bbq) [T3] + para-skew [T2] ; stem(qeg) [T3] |
| 1 | **`efhia`** | `ef-hia` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(hia) [T3] |
| 1 | **`k`** | `k` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(k) [T1] |
| 2 | **`tkqo`** | `tk-qo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(qo) [T2] |
| 2 | **`fkiqi`** | `fkiq-i` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(fkiq) [T3] + nom-sfx [T1] |
| 2 | **`pohef`** | `p-oh-ef` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(oh) [T3] + para-skew [T2] |
| 2 | **`qefikqo igiqogn`** | `q-efik-qo · i-giqog-n` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(efik) [T3] + aspect/state [T1] ; nom-pfx [T1] + stem(giqog) [T3] + nom-sfx [T1] |
| 2 | **`qiclkiqo irnhqo`** | `q-iclki-qo · i-rnh-qo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iclki) [T3] + aspect/state [T1] ; nom-pfx [T1] + stem(rnh) [T3] + aspect/state [T1] |
| 2 | **`iebcwo`** | `i-ebcw-o` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + stem(ebcw) [T3] + para-skew [T2] |
| 3 | **`apa`** | `apa` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(apa) [T3] |
| 3 | **`qucm egiriqo`** | `q-ucm · e-giri-qo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ucm) [T3] ; para-skew [T2] + stem(giri) [T3] + aspect/state [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ii`** (`x3`, lines `12–21`, `[T1]`): `p-(ii) -> ii [citation]`
- **`iqo`** (`x3`, lines `12–17`, `[T1]`): `iqo [citation] -> k-(iqo) -> p-(iqo)`
- **`iqo`** (`x3`, lines `23–29`, `[T1]`): `iqo [x3]`
- **`ucd`** (`x3`, lines `15–21`, `[T1]`): `eh-(ucd) -> th-(ucd)`
- **`uf`** (`x3`, lines `24–35`, `[T1]`): `th-(uf) -> eh-(uf)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 46 lines / 302 v3 tokens (3 harvested diagram labels; max adjacent multiplicity [x1]; 31 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=141, [T2]=44, [T3]=49. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 82v as a conduit / hydro-thermal process with 26 headers, 77 action clauses, 0 relational/container phrases, 25 connectors, 20 cadence closers, and 86 citation/label chunks. Lead tracked chain: p-(ii) -> ii [citation].

---

### C21: Star-Indexed Compound Prescription — 112v (S199)

**(a) Apparatus / Visual Profile:** `1441x2000` px (`portrait`) · layout=`dense_text_starred` · `76` lines / `410` words · `0` harvested labels · stars=`45` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.828, dark_ink=0.164, green=0.000, rust_red=0.001, blue=0.000, ochre_wash=0.008

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`eo`** | `eo` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(eo) [T3] |
| 0 | **`bieg`** | `b-ieg` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ieg) [T3] |
| 0 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 0 | **`iin biiieg`** | `iin · b-iii-eg` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(iin) [T3] ; nom-pfx [T1] + stem(iii) [T3] + stem [T3] |
| 0 | **`ehia`** | `eh-ia` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ia) [T3] |
| 0 | **`bii`** | `bii` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(bii) [T3] |
| 0 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 0 | **`ec`** | `ec` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(ec) [T3] |
| 1 | **`eccc`** | `e-ccc` | `[HEADER/TOPIC] (CONTENT_STEM)` | para-skew [T2] + stem(ccc) [T3] |
| 1 | **`ehiaa thiio`** | `eh-iaa · th-iio` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(iaa) [T3] ; action-op [T1] + stem(iio) [T3] |
| 1 | **`ehucc thag`** | `eh-ucc · th-ag` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ucc) [T3] ; action-op [T1] + stem(ag) [T3] |
| 1 | **`ebsieg ebbi`** | `e-bsi-eg · e-bbi` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bsi) [T3] + stem [T3] ; para-skew [T2] + stem(bbi) [T3] |
| 1 | **`ehicccd`** | `eh-icccd` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(icccd) [T3] |
| 2 | **`thiag`** | `th-iag` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(iag) [T3] |
| 2 | **`gkio`** | `g-kio` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(kio) [T3] |
| 2 | **`eg`** | `eg` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:miniature_grid_catalog(eg) [T2] |
| 2 | **`ehiio`** | `eh-iio` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(iio) [T3] |
| 2 | **`ghaeqo`** | `g-hae-qo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(hae) [T3] + aspect/state [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ako`** (`x2`, lines `55–55`, `[T1]`): `p-(ako) -> ako [terminal(close)]`
- **`uccd`** (`x2`, lines `19–25`, `[T1]`): `uccd [terminal(e)] -> ef-(uccd)`
- **`aqo`** (`x2`, lines `14–18`, `[T1]`): `aqo [x2]`
- **`aqo`** (`x2`, lines `52–54`, `[T1]`): `aqo [citation] -> eh-(aqo)`
- **`haa`** (`x2`, lines `60–68`, `[T1]`): `haa [source/topic] -> pe-(haa)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 76 lines / 410 v3 tokens (0 harvested diagram labels; max adjacent multiplicity [x2]; 14 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=171, [T2]=75, [T3]=79. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 112v as a star-indexed compound prescription with 47 headers, 93 action clauses, 0 relational/container phrases, 51 connectors, 35 cadence closers, and 99 citation/label chunks. Lead tracked chain: p-(ako) -> ako [terminal(close)].

---

### C22: Star-Indexed Compound Prescription — 115v (S205)

**(a) Apparatus / Visual Profile:** `1448x2000` px (`portrait`) · layout=`dense_text_starred` · `50` lines / `399` words · `1` harvested labels · stars=`107` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.802, dark_ink=0.193, green=0.000, rust_red=0.001, blue=0.000, ochre_wash=0.004

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L1073` | `botanical_tag` | **`mem`** | `m-em` | `[T3]` | stem(m) [T3] + stem [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`t`** | `t` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(t) [T3] |
| 0 | **`bsiiiqe`** | `b-siiiq-e` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(siiiq) [T3] + stem [T3] |
| 0 | **`ehaiqo thiqa`** | `eh-ai-qo · th-iqa` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ai) [T3] + aspect/state [T1] ; action-op [T1] + stem(iqa) [T3] |
| 0 | **`obsucr`** | `o-bsuc-r` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(bsuc) [T3] + nom-sfx [T1] |
| 0 | **`abbcb`** | `a-bbc-b` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(bbc) [T3] + nom-sfx [T1] |
| 0 | **`tbicc`** | `t-bicc` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(bicc) [T3] |
| 0 | **`eb`** | `eb` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(eb) [T3] |
| 0 | **`egecca absqaa`** | `e-gecc-a · a-bsq-aa` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(gecc) [T3] + stem [T3] ; para-skew [T2] + stem(bsq) [T3] + stem [T3] |
| 0 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 0 | **`leccdef`** | `l-eccd-ef` | `[CADENCE CLOSER] (NOM_CITATION)` | nom-pfx [T1] + line-init-lock(eccd) [T2] + para-skew [T2] |
| 1 | **`ehaeireqo`** | `eh-aeire-qo` | `[HEADER/TOPIC] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(aeire) [T3] + aspect/state [T1] |
| 1 | **`thaqo okiqotbqcc`** | `th-aqo · o-kiqotbqcc` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(aqo) [T2] ; action-op [T1] + stem(kiqotbqcc) [T3] |
| 1 | **`orc aequccc`** | `orc · a-equccc` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(orc) [T3] ; para-skew [T2] + stem(equccc) [T3] |
| 1 | **`thpqo`** | `th-pqo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + genre:conduit_figures(pqo) [T2] |
| 1 | **`iiqum`** | `i-iqum` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(iqum) [T3] |
| 1 | **`ehaqe tkcn`** | `eh-aqe · tk-cn` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(aqe) [T3] ; action-op [T1] + stem(cn) [T3] |
| 2 | **`haag`** | `h-aag` | `[HEADER/TOPIC] (CONTENT_STEM)` | para-skew [T2] + stem(aag) [T3] |
| 2 | **`thpqin phkab`** | `th-pqi-n · p-hka-b` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(pqi) [T3] + nom-sfx [T1] ; action-op [T1] + stem(hka) [T3] + nom-sfx [T1] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`iii`** (`x2`, lines `35–40`, `[T1]`): `iii [terminal(qo)] -> p-(iii)`
- **`aio`** (`x3`, lines `44–47`, `[T1]`): `aio [x3]`
- **`iao`** (`x3`, lines `24–27`, `[T1]`): `iao [x3]`
- **`iqo`** (`x3`, lines `23–24`, `[T1]`): `tk-(iqo) -> th-(iqo)`
- **`ucd`** (`x3`, lines `37–41`, `[T1]`): `ucd [citation] -> t-(ucd) -> th-(ucd)`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 50 lines / 399 v3 tokens (1 harvested diagram labels; max adjacent multiplicity [x2]; 18 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=202, [T2]=54, [T3]=44. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 115v as a star-indexed compound prescription with 33 headers, 97 action clauses, 0 relational/container phrases, 25 connectors, 36 cadence closers, and 109 citation/label chunks. Lead tracked chain: iii [terminal(qo)] -> p-(iii).

---

### C23: Star-Indexed Compound Prescription — 116r (S206)

**(a) Apparatus / Visual Profile:** `1351x2000` px (`portrait`) · layout=`dense_text_starred` · `61` lines / `436` words · `4` harvested labels · stars=`145` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.804, dark_ink=0.187, green=0.000, rust_red=0.001, blue=0.000, ochre_wash=0.008

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L1074` | `botanical_tag` | **`faiqo`** | `fai-qo` | `[T1]` | stem(fai) [T3] + aspect/state [T1] |
| `L1075` | `botanical_tag` | **`kcl`** | `k-c-l` | `[T1]` | action-op [T1] + stem(c) [T3] + stem [T3] |
| `L1076` | `botanical_tag` | **`hua`** | `hua` | `[T3]` | stem(hua) [T3] |
| `L1077` | `botanical_tag` | **`nto`** | `nt-o` | `[T2]` | stem(nt) [T3] + para-skew [T2] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`t`** | `t` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(t) [T3] |
| 1 | **`bhiqng`** | `b-hiqn-g` | `[HEADER/TOPIC] (NOM_CITATION)` | nom-pfx [T1] + stem(hiqn) [T3] + nom-sfx [T1] |
| 1 | **`ehiio okgcd`** | `eh-iio · o-kgcd` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(iio) [T3] ; action-op [T1] + stem(kgcd) [T3] |
| 1 | **`enho`** | `e-nho` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(nho) [T3] |
| 1 | **`go`** | `go` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(go) [T3] |
| 2 | **`ul`** | `ul` | `[HEADER/TOPIC] (CONTENT_STEM)` | genre:dense_text_starred(ul) [T2] |
| 2 | **`ucd lffelo`** | `ucd · l-ffel-o` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ucd) [T3] ; nom-pfx [T1] + stem(ffel) [T3] + para-skew [T2] |
| 2 | **`kiudcclp`** | `k-iudcclp` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(iudcclp) [T3] |
| 3 | **`eeceqaad`** | `e-eceqaad` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(eceqaad) [T3] |
| 3 | **`eko eht`** | `eko · eht` | `[CITATION_LABEL] (CONTENT_STEM)` | genre:dense_text_starred(eko) [T2] ; stem(eht) [T3] |
| 3 | **`t`** | `t` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(t) [T3] |
| 3 | **`luc`** | `luc` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(luc) [T3] |
| 3 | **`e`** | `e` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(e) [T2] |
| 3 | **`io pad`** | `io · pad` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(io) [T3] ; stem(pad) [T3] |
| 3 | **`ulehicd`** | `ulehicd` | `[CITATION_LABEL] (RARE_LEXEME)` | stem(ulehicd) [T3] |
| 3 | **`okeu`** | `o-keu` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(keu) [T3] |
| 4 | **`aai`** | `aai` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(aai) [T3] |
| 4 | **`ig ggiio`** | `ig · g-gii-o` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ig) [T3] ; nom-pfx [T1] + stem(gii) [T3] + para-skew [T2] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`ucd`** (`x2`, lines `32–34`, `[T1]`): `ucd [terminal(close)] -> th-(ucd)`
- **`ud`** (`x2`, lines `40–40`, `[T1]`): `th-(ud) -> ud [terminal(close)]`
- **`ao`** (`x2`, lines `41–49`, `[T1]`): `tk-(ao) -> ao [citation]`
- **`bt`** (`x2`, lines `20–24`, `[T2]`): `bt [x2]`
- **`eha`** (`x2`, lines `18–21`, `[T2]`): `eha [terminal(close)] -> eha [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 61 lines / 436 v3 tokens (4 harvested diagram labels; max adjacent multiplicity [x1]; 15 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=164, [T2]=84, [T3]=95. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 116r as a star-indexed compound prescription with 40 headers, 75 action clauses, 0 relational/container phrases, 50 connectors, 45 cadence closers, and 133 citation/label chunks. Lead tracked chain: ucd [terminal(close)] -> th-(ucd).

---

### C24: Star-Indexed Compound Prescription — 104v (S187)

**(a) Apparatus / Visual Profile:** `1482x2000` px (`portrait`) · layout=`dense_text_starred` · `55` lines / `473` words · `0` harvested labels · stars=`56` · max adj. multiplicity=`[x2]`.
- Pigment layers: vellum=0.803, dark_ink=0.189, green=0.000, rust_red=0.001, blue=0.000, ochre_wash=0.006

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`ika`** | `ika` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(ika) [T3] |
| 0 | **`bpqeccd fkaqo`** | `b-pqeccd · fka-qo` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(pqeccd) [T3] ; stem(fka) [T3] + aspect/state [T1] |
| 0 | **`eg ai`** | `eg · ai` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:miniature_grid_catalog(eg) [T2] ; stem(ai) [T3] |
| 0 | **`tbbpao`** | `t-bbp-ao` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + genre:botanical_single(bbp) [T2] + para-skew [T2] |
| 0 | **`ebaiqo`** | `e-bai-qo` | `[CITATION_LABEL] (OP_ASPECT_FORM)` | para-skew [T2] + stem(bai) [T3] + aspect/state [T1] |
| 0 | **`ef`** | `ef` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(ef) [T3] |
| 0 | **`ieg aqo`** | `ieg · aqo` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(ieg) [T3] ; genre:conduit_figures(aqo) [T2] |
| 0 | **`pieaucca piikehqul`** | `p-ieaucc-a · p-iikehqu-l` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ieaucc) [T3] + stem [T3] ; action-op [T1] + stem(iikehqu) [T3] + stem [T3] |
| 1 | **`akicccc`** | `a-kicccc` | `[HEADER/TOPIC] (RARE_LEXEME)` | para-skew [T2] + stem(kicccc) [T3] |
| 1 | **`tohik peikin`** | `t-ohi-k · pe-iki-n` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(ohi) [T3] + genre:radial_wheel [T2] ; action-op [T1] + stem(iki) [T3] + nom-sfx [T1] |
| 1 | **`etaccd`** | `e-taccd` | `[CITATION_LABEL] (CONTENT_STEM)` | para-skew [T2] + stem(taccd) [T3] |
| 1 | **`oqtc thaaqo`** | `o-qtc · th-aa-qo` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(qtc) [T3] ; action-op [T1] + line-init-lock(aa) [T2] + aspect/state [T1] |
| 1 | **`eka ar`** | `eka · ar` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(eka) [T3] ; stem(ar) [T3] |
| 1 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 1 | **`pk`** | `pk` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(pk) [T3] |
| 1 | **`ehucdelaf`** | `eh-ucdelaf` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM)` | action-op [T1] + stem(ucdelaf) [T3] |
| 2 | **`kef`** | `kef` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(kef) [T3] |
| 2 | **`pto`** | `pto` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(pto) [T3] |

**Tracked Intra-Paragraph Entity State Chains:**
- **`aaa`** (`x2`, lines `8–11`, `[T1]`): `k-(aaa) -> aaa [terminal(close)]`
- **`aqo`** (`x3`, lines `8–14`, `[T1]`): `aqo [citation] -> p-(aqo)`
- **`ie`** (`x3`, lines `26–32`, `[T1]`): `th-(ie) -> p-(ie) -> ie [citation]`
- **`ito`** (`x3`, lines `21–45`, `[T1]`): `ito [citation] -> tk-(ito) -> eh-(ito)`
- **`pa`** (`x3`, lines `24–44`, `[T1]`): `th-(pa) -> pa [citation]`

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 55 lines / 473 v3 tokens (0 harvested diagram labels; max adjacent multiplicity [x2]; 28 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=191, [T2]=70, [T3]=96. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15).
- **Working Operational Reading `[T3]`:** Operational reading treats 104v as a star-indexed compound prescription with 34 headers, 109 action clauses, 0 relational/container phrases, 53 connectors, 27 cadence closers, and 134 citation/label chunks. Lead tracked chain: k-(aaa) -> aaa [terminal(close)].

---

### C25: Internal '+'-Formula Hybrid Folio — 116v (S207)

**(a) Apparatus / Visual Profile:** `1453x2000` px (`portrait`) · layout=`dense_text_starred` · `18` lines / `50` words · `2` harvested labels · stars=`20` · max adj. multiplicity=`[x1]`.
- Pigment layers: vellum=0.888, dark_ink=0.100, green=0.000, rust_red=0.000, blue=0.000, ochre_wash=0.011

**(b) Cross-Referenced Folios (`cross_index_graph.json`):**
- None reaching `q < 0.15` for this folio.

**Paired Diagram / Jar / Root Labels (`labels_v3.json`):**

| Label ID | Role | v3 Text | Morph | Best Tier | Reading |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `L1078` | `botanical_tag` | **`grrea`** | `g-rre-a` | `[T1]` | nom-pfx [T1] + stem(rre) [T3] + stem [T3] |
| `L1079` | `botanical_tag` | **`bkb`** | `bkb` | `[T3]` | stem(bkb) [T3] |

**(c) Clean Clause-Chunked Interlinear Table:**

| Line | v3 Spelling | Morpheme Breakdown | Operational Slot | Grounded Functional Reading |
| :---: | :--- | :--- | :--- | :--- |
| 0 | **`cab`** | `cab` | `[HEADER/TOPIC] (RARE_LEXEME)` | stem(cab) [T3] |
| 0 | **`kga`** | `kga` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(kga) [T3] |
| 0 | **`a`** | `a` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] |
| 1 | **`kqibb`** | `k-qib-b` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(qib) [T3] + nom-sfx [T1] |
| 1 | **`arrria`** | `a-rrri-a` | `[CITATION_LABEL] (RARE_LEXEME)` | para-skew [T2] + stem(rrri) [T3] + stem [T3] |
| 1 | **`aernkri`** | `a-ernkr-i` | `[CADENCE CLOSER] (RARE_LEXEME)` | para-skew [T2] + stem(ernkr) [T3] + nom-sfx [T1] |
| 2 | **`bb a`** | `bb · a` | `[CONNECTOR PARTICLE] (PARTICLE)` | genre:botanical_single(bb) [T2] ; connector(a) [T1] |
| 3 | **`at`** | `at` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(at) [T3] |
| 3 | **`a p`** | `a · p` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(a) [T1] ; connector(p) [T1] |
| 4 | **`bn`** | `bn` | `[HEADER/TOPIC] (CONTENT_STEM)` | stem(bn) [T3] |
| 6 | **`tobasi`** | `t-obas-i` | `[ACTION_OP + TARGET_STEM + ASPECT/STATE_SFX] (OP_VERB+STEM+STATE)` | action-op [T1] + stem(obas) [T3] + nom-sfx [T1] |
| 6 | **`i r`** | `i · r` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(i) [T1] ; genre:radial_wheel(r) [T2] |
| 6 | **`iarig ah`** | `i-ari-g · ah` | `[CITATION_LABEL] (NOM_CITATION)` | nom-pfx [T1] + stem(ari) [T3] + nom-sfx [T1] ; stem(ah) [T3] |
| 6 | **`raa bibl`** | `raa · b-ibl` | `[CITATION_LABEL] (CONTENT_STEM)` | stem(raa) [T3] ; nom-pfx [T1] + stem(ibl) [T3] |
| 6 | **`p`** | `p` | `[CONNECTOR PARTICLE] (PARTICLE)` | connector(p) [T1] |
| 6 | **`n`** | `n` | `[CADENCE CLOSER] (CONTENT_STEM)` | stem(n) [T3] |
| 7 | **`ba`** | `ba` | `[CADENCE CLOSER] (CADENCE_CLOSER)` | line-final-lock(ba) [T2] |
| 7 | **`g`** | `g` | `[CONNECTOR PARTICLE] (PARTICLE)` | stem(g) [T3] |

**(d) Plain-Language Operational Synthesis:**
- **Proven Mechanics `[T1/T2]`:** Page geometry holds 18 lines / 50 v3 tokens (2 harvested diagram labels; max adjacent multiplicity [x1]; 0 intra-paragraph entity state chains). Chunk best-morpheme tiers: [T1]=18, [T2]=8, [T3]=15. Hyperlinks attached: 0 verified BH FDR q<0.05 (0 near-threshold q<0.15). Upper '+'-formula block: 4 lines, 23 '+'-delimited segments; ink warmth=0.2505 vs 0.1662 (d=1.581, p=0.0000); stroke width=2.360 vs 2.708 px (d=-0.472, p=0.0104); DeltaOD=0.1672 vs 0.1698 (p=0.9415).
- **Working Operational Reading `[T3]`:** Operational reading treats 116v as a star-indexed compound prescription with 8 headers, 3 action clauses, 0 relational/container phrases, 15 connectors, 4 cadence closers, and 11 citation/label chunks. Lead tracked chain: No recurring multi-step chain detected.

---

## Part 5: Honest Epistemic Boundary

- **Proven empirically (`[T1]` BH FDR `q < 0.05`):** Frozen `K=21` whole-glyph alphabet (`repeat_ge4 = 0.00525`, `S145` opener `G10 't' = 18.40%`), **`29`** dictionary entries (`14` prefixes, `6` suffixes, `5` particles, `4` stems) from 5,000-permutation length-matched BH FDR `q < 0.05`, **bidirectional** operational-vs-nominal affix split (`17/21` initial directions replicate in `corpus_v3` `diagram_label`), **`4`** object-class enrichments on `botanical_tag` (`q = 0.012–0.0216`), **`3`** verified cross-section hyperlinks (`S112<->S179` (8.88x, q=0.0413); `S123<->S190` (7.12x, q=0.0203); `S124<->S064` (11.71x, q=0.0330)), and the honest Exp 4 reversal showing starred recipes contain *fewer* rare botanical stems per 40 words than botanical monographs (`2.96 vs 4.31, q = 0.0060`).
- **Distributional locks (`[T2]`):** **`131`** dictionary entries showing strong empirical genre skew or positional locks without direct visual-anchor FDR significance.
- **Unpinned without external reference (`[T3]`):** Spoken phonetic values, natural-language lexical meanings of **`270`** Tier-3 entries, botanical species identifications, and **`0`** FDR-significant botanical visual-trait correlations.
- **Honest Upstream Visual-Audit Caveats (`verifier-v3a`):** In the 100-crop stratified label gallery (`labels_gallery_100.png`), `~91–92/100` crops are genuine handwritten ink words (~8 residual faint lines/stars/arcs). On `S163` (`40` boxes), `~36–37` are genuine words (2 root lines + 1 red jar base + 1 borderline); on `S128` (`27` boxes), `~22–23` are genuine words (face/stars/drawing residual). Wheel `<=2`-char collapse fell from `65.3%` to `33.6%` after upright orientation search.
