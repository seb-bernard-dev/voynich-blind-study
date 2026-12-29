# Artifact 2002046 — 15 Complete 5-Tier Interlinear Decoded Passages

> **Phase 3 Update Available:** For the upgraded **Viterbi v3** operational clause translations, **25 Structured Operational Decoding Cards** (all 5 genres + `S207`), **`1,079`** verified diagram labels, **`29` BH FDR `q < 0.05` Tier-1 laws**, and **`3` verified cross-folio hyperlinks**, see [USABLE_DECIPHERMENT_GUIDE.md](file:///Users/sebastienbernard/manuscrpipt/USABLE_DECIPHERMENT_GUIDE.md) and **Observatory v3** ([atlas/index.html](file:///Users/sebastienbernard/manuscrpipt/atlas/index.html)). *All 15 verified Phase 2 5-tier interlinear passages below are preserved intact.*

**Strict Tabula Rasa Quarantine:** All canonical transcriptions, morpheme parses, POS tags, agreement/transformation labels, and functional glosses derive strictly from our verified Phase 2 empirical pipeline (`data/lang/{alphabet,corpus,morphology,syntax,semantics}.json`). Zero external historical theories, pre-existing transcription alphabets, or outside language dictionaries were used.

## Reading Guide & Honest Confidence Key

Every line/clause across all **15 passages** displays **5 aligned tiers**:
1. **(1) Scan / Line / Context** — Native scan ID, folio, line index, and extraction context (`paragraph`, `polar_ring`, or `diagram_label`).
2. **(2) Canonical Word Text** — Transcribed in our deterministic `K = 21` grapheme alphabet.
3. **(3) Morpheme Segmentation** — `[PFX-ROOT<INF>[xN]-SFX]` induced via Harris branching entropy + MDL.
4. **(4) POS & Agreement/Transform Role** — `POS_k / REL` where `AGR:*` = shared affix frame, `TX:*` = shared root with shifting affixes, `REP` = exact repetition, `¶INIT` = paragraph start, `@object` = tagged diagram label anchor.
5. **(5) Grounded Functional Gloss [Tier 1/2/3]** — Strictly tagged: **Tier 1** = visual/minimal-pair/positional anchor (BH FDR `q < 0.05`); **Tier 2** = empirical distributional/structural lock (`p < 0.01`); **Tier 3** = exploratory working hypothesis.

> **Upstream Label-Filter Caveat (Stage-1 Audit Transparency):** On the cleaned 251-label pure-ink subset in `corpus.json`, a small number of monochrome line-drawing boxes (`S165 raii`, `S011 iiiiii`, `S159 aiidd`, `S167 aiid`, `S129 ranr`) slipped past the purely geometric/chromatic ink filter; we note this transparently and do not claim any visual-anchor Tier 1 semantic bindings (`Tier 1 = 0`).

### Interlinear Proof Plates
- [interlinear_botanical.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/interlinear_botanical.png)
- [interlinear_catalog_jars.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/interlinear_catalog_jars.png)
- [interlinear_wheel.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/interlinear_wheel.png)
- [interlinear_conduit.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/interlinear_conduit.png)
- [interlinear_starred_recipes.png](file:///Users/sebastienbernard/manuscrpipt/data/lang/plates/interlinear_starred_recipes.png)

### Passage Index (15 Total)
| ID | Genre Group | Scan (Folio) | Lines Shown | Tokens | Tier 1 / 2 / 3 | AGR / TX / REP |
|---|---|---|---:|---:|---|---|
| **P01** | Botanical Monograph | `S015` (6v) | 12 | 61 | 0 / 16 / 45 | 3 / 0 / 0 |
| **P02** | Botanical Monograph | `S019` (8v) | 12 | 44 | 0 / 9 / 35 | 3 / 0 / 0 |
| **P03** | Botanical Monograph | `S080` (40r) | 12 | 61 | 0 / 10 / 51 | 3 / 0 / 1 |
| **P04** | Catalog Spread (Jars & Roots) | `S163` (88v and 89r) | 14 | 58 | 0 / 7 / 51 | 4 / 0 / 0 |
| **P05** | Catalog Spread (Jars & Roots) | `S182` (102v (part)) | 12 | 67 | 0 / 12 / 55 | 4 / 0 / 0 |
| **P06** | Radial Wheel Instrument | `S115` (57v) | 4 | 71 | 0 / 8 / 63 | 2 / 1 / 0 |
| **P07** | Radial Wheel Instrument | `S128` (70v (part)) | 12 | 59 | 0 / 8 / 51 | 1 / 0 / 0 |
| **P08** | Radial Wheel Instrument | `S129` (70v (part)) | 6 | 61 | 0 / 11 / 50 | 4 / 0 / 0 |
| **P09** | Conduit / Immersion Process | `S143` (78v) | 12 | 87 | 0 / 11 / 76 | 11 / 0 / 0 |
| **P10** | Conduit / Immersion Process | `S145` (79v) | 12 | 98 | 0 / 11 / 87 | 13 / 0 / 0 |
| **P11** | Conduit / Immersion Process | `S158` (86v (part) (part of 85-86 foldout)) | 12 | 119 | 0 / 20 / 99 | 8 / 0 / 1 |
| **P12** | Star-Indexed Recipe | `S205` (115v) | 12 | 116 | 0 / 19 / 97 | 9 / 0 / 0 |
| **P13** | Star-Indexed Recipe | `S206` (116r) | 12 | 116 | 0 / 16 / 100 | 7 / 0 / 1 |
| **P14** | Star-Indexed Recipe | `S199` (112v) | 12 | 111 | 0 / 7 / 104 | 6 / 1 / 0 |
| **P15** | Hybrid / Secondary Script Forensics | `S207` (116v) | 10 | 45 | 0 / 6 / 39 | 0 / 0 / 0 |

---

## P01: S015 (6v) — Full-Page Botanical Monograph — Opening Topic Stem & Organ Clauses

- **Group:** Botanical Monograph · **Codicology Genre:** `botanical_single` · **Quill Cluster:** `Q0` · **Full Page:** 149 words / 40 lines
- **Topic Stems:** `an` (4×, TF-IDF 7.312), `ppen` (2×, TF-IDF 6.989), `yi` (2×, TF-IDF 5.669), `ypexeneh` (1×, TF-IDF 5.635), `tppaedr` (1×, TF-IDF 5.635), `tiannaara` (1×, TF-IDF 5.635)

#### (1) S015 (6v) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`i`** | **`pr`** |
| **(3) Morph** | `i` | `pr` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | LOCK: — line initial… [Tier 2] |

#### (1) S015 (6v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`pre`** | **`t`** | **`tiannaara`** | **`t`** | **`lii`** | **`ined`** | **`aiaipeal`** | **`a`** | **`enair`** | **`anit`** | **`eppenl`** |
| **(3) Morph** | `pre` | `t` | `tiannaara[x2]` | `t` | `li[x2]-i` | `ine-d` | `aiaipeal<p>` | `a` | `e-nai-r` | `an-it` | `e-ppen<p>[x2]-l` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | LOCK: — line initial… [Tier 2] | unlisted(Topic) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Topic) [Tier 3] | ~starred-lean + [x2] + s:LOCK: — line fina… [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | p:~starred-lean + LOCK: — genre lock bo… + <p> + [x2] + s:~star… [Tier 2] |

#### (1) S015 (6v) L002 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`eaat`** | **`anet`** | **`enaxal`** | **`meihrenaor`** | **`enaeaeaidddop`** | **`rana`** | **`eaeaad`** | **`dao`** |
| **(3) Morph** | `eaat[x2]` | `an-et` | `e-naa<x>-l` | `meihrenaor` | `enaeaeaidddop[x3]` | `rana` | `e-aeaa[x2]-d` | `d-ao` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_7/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | LOCK: — genre lock bo… + s:~botanical-lean [Tier 2] | p:~starred-lean + ~starred-lean + <x> + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + [x3] [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line fina… + unlisted(Line-Final) [Tier 2] |

#### (1) S015 (6v) L008 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`hidd`** | **`eaddrr`** | **`d`** | **`r`** | **`h`** | **`eppeei`** | **`eppl`** | **`rr`** | **`e`** | **`d`** |
| **(3) Morph** | `hidd[x2]` | `e-addr[x2]-r` | `d` | `r` | `h` | `e-pee<p>[x2]-i` | `ep<p>[x2]-l` | `rr[x2]` | `e` | `d` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | ~botanical-lean + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:LOCK: — line f… [Tier 3] | LOCK: — genre lock bo… + <p> + [x2] + s:~starred-lean [Tier 2] | LOCK: — line final ca… + [x2] [Tier 2] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S015 (6v) L011 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`eaaer`** | **`adaer`** | **`addddt`** | **`hpal`** | **`her`** |
| **(3) Morph** | `e-aae[x2]-r` | `a-dae-r` | `addddt[x4]` | `ha<p>-l` | `he-r` |
| **(4) POS/Role** | `POS_2/INIT\|¶INIT` | `POS_8/AGR:sfx` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | p:~starred-lean + LOCK: — genre lock bo… + [x2] + s:~starred-le… [Tier 2] | p:~starred-lean + ~multi-plant + s:~starred-lean [Tier 3] | unlisted(Core) + [x4] [Tier 3] | ~botanical-lean + <p> + s:~starred-lean [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] |

#### (1) S015 (6v) L013 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`aaea`** | **`aiaed`** | **`eppenl`** |
| **(3) Morph** | `aaea[x2]` | `a-iaed` | `e-ppen<p>[x2]-l` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | ~multi-plant + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) [Tier 3] | p:~starred-lean + LOCK: — genre lock bo… + <p> + [x2] + s:~star… [Tier 2] |

#### (1) S015 (6v) L014 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`aappaad`** | **`an`** | **`q`** | **`e`** | **`ae`** | **`e`** | **`in`** | **`de`** |
| **(3) Morph** | `a-appaad<p>[x2]` | `an` | `q` | `e` | `ae` | `e` | `in` | `de` |
| **(4) POS/Role** | `POS_8/INIT` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:~starred-lean + unlisted(Clause-Initial) + <p> + [x2] [Tier 3] | LOCK: — genre lock bo… [Tier 2] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | ~botanical-lean [Tier 3] | unlisted(Topic) [Tier 3] | ~botanical-lean [Tier 3] | ~multi-plant [Tier 3] |

#### (1) S015 (6v) L018 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`l`** | **`lhdirr`** | **`d`** |
| **(3) Morph** | `l` | `lhdirr[x2]` | `d` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Core) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S015 (6v) L031 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`haaed`** | **`eaeaad`** | **`exadr`** | **`adaadd`** |
| **(3) Morph** | `h-aae[x2]-d` | `e-aeaa[x2]-d` | `e-xadr` | `a-daadd[x2]` |
| **(4) POS/Role** | `POS_7/INIT` | `POS_7/AGR:sfx` | `POS_2/AGR:pfx` | `POS_8/SEQ` |
| **(5) Gloss** | p:~botanical-lean + LOCK: — genre lock bo… + [x2] + s:~starred-… [Tier 2] | p:~starred-lean + ~bot-topic linked to… + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] |

#### (1) S015 (6v) L033 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`dfp`** | **`y`** | **`ayi`** |
| **(3) Morph** | `d-fp` | `y` | `a-yi` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | p:LOCK: — line fina… + unlisted(Topic) [Tier 2] | unlisted(Topic) [Tier 3] | p:~starred-lean + LOCK: — line initial… [Tier 2] |

#### (1) S015 (6v) L034 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`yi`** | **`yd`** |
| **(3) Morph** | `yi` | `yd` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… [Tier 2] | unlisted(Line-Final) [Tier 3] |

#### (1) S015 (6v) L036 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`ppaid`** | **`d`** |
| **(3) Morph** | `paid<p>[x2]` | `d` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | unlisted(Topic) [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S015 (folio 6v, genre `botanical_single`, quill `Q0`) contains 149 total words across 40 extracted lines. This passage displays 12 representative lines (61 tokens; contexts: paragraph=12). Dominant POS classes: POS_1(24), POS_3(13), POS_2(5). Observed adjacent structural links: 3 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `an` (4×), `ppen` (2×), `yi` (2×), `ypexeneh` (1×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 16, Tier 3 = 45.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Specimen pages typically open with concise header clauses containing bursty page-specific stems, followed by shorter line-packet continuations. Specific root meanings remain exploratory distributional hypotheses rather than proven translations.

---

## P02: S019 (8v) — Full-Page Botanical Monograph — Label-Rich Specimen & Clause Sequence

- **Group:** Botanical Monograph · **Codicology Genre:** `botanical_single` · **Quill Cluster:** `Q0` · **Full Page:** 153 words / 42 lines
- **Topic Stems:** `ane` (6×, TF-IDF 11.743), `ia` (5×, TF-IDF 11.004), `ani` (3×, TF-IDF 9.455), `anaad` (2×, TF-IDF 7.58), `aine` (3×, TF-IDF 7.073), `uerifer` (1×, TF-IDF 7.043)

#### (1) S019 (8v) L037 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`her`** |
| **(3) Morph** | `he-r` |
| **(4) POS/Role** | `POS_5/INIT\|@miniature_leaf` |
| **(5) Gloss** | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] |

#### (1) S019 (8v) L038 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`hrdd`** |
| **(3) Morph** | `h-rdd[x2]` |
| **(4) POS/Role** | `POS_6/INIT\|@miniature_leaf` |
| **(5) Gloss** | p:~botanical-lean + ~starred-lean + [x2] [Tier 3] |

#### (1) S019 (8v) L039 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`aiaer`** |
| **(3) Morph** | `a-iae-r` |
| **(4) POS/Role** | `POS_8/INIT\|@miniature_leaf` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S019 (8v) L040 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`en`** | **`ie`** |
| **(3) Morph** | `en` | `ie` |
| **(4) POS/Role** | `POS_3/INIT\|@miniature_leaf` | `POS_1/SEQ\|@miniature_leaf` |
| **(5) Gloss** | LOCK: — genre lock bo… [Tier 2] | ~starred-lean [Tier 3] |

#### (1) S019 (8v) L041 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`ein`** | **`odd`** |
| **(3) Morph** | `ein` | `od[x2]-d` |
| **(4) POS/Role** | `POS_6/INIT\|@miniature_leaf` | `POS_7/SEQ\|@miniature_leaf` |
| **(5) Gloss** | unlisted(Line-Final) [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] |

#### (1) S019 (8v) L000 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ainaer`** | **`aaaard`** | **`aer`** | **`anu`** | **`ep`** | **`ped`** | **`aier`** |
| **(3) Morph** | `a-inae-r` | `a-aaar[x4]-d` | `aer` | `a-nu` | `ep` | `pe-d` | `aie-r` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_7/AGR:pfx` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~multi-plant + [x4] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… [Tier 3] | LOCK: — genre lock bo… [Tier 2] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | ~multi-plant + s:~starred-lean [Tier 3] |

#### (1) S019 (8v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`ai`** | **`ddd`** | **`u`** | **`eiddo`** | **`addddo`** |
| **(3) Morph** | `ai` | `ddd[x3]` | `u` | `e-iddo[x2]` | `add[x4]-ddo` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | ~bot-topic linked to… [Tier 3] | ~starred-lean + [x3] [Tier 3] | unlisted(Line-Final) [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | ~multi-plant + [x4] + s:~starred-lean [Tier 3] |

#### (1) S019 (8v) L007 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`anaadr`** | **`lner`** | **`enidddd`** |
| **(3) Morph** | `anaad[x2]-r` | `lne-r` | `eniddd[x4]-d` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_5/AGR:frame` | `POS_7/SEQ` |
| **(5) Gloss** | unlisted(Linking) + [x2] + s:~starred-lean [Tier 3] | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Citation) + [x4] + s:~starred-lean [Tier 3] |

#### (1) S019 (8v) L029 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`raner`** | **`euprc`** | **`hddy`** | **`exdd`** |
| **(3) Morph** | `r-ane-r` | `euprc<p>` | `h-ddy[x2]` | `e-xdd[x2]` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_2/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | unlisted(Core) + <p> [Tier 3] | p:~botanical-lean + unlisted(Line-Final) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] |

#### (1) S019 (8v) L031 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ener`** | **`eprer`** | **`reppeddoi`** | **`ainer`** | **`pper`** | **`anir`** | **`eppaaa`** | **`rpoindd`** | **`ahi`** | **`i`** |
| **(3) Morph** | `ener` | `e-pre-r` | `reppeddoi<p>[x2]` | `aine-r` | `per<p>[x2]` | `ani-r` | `e-paaa<p>[x3]` | `rpoindd<p>[x2]` | `ahi` | `i` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + LOCK: — line initial… + s:~starred-lean [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | ~starred-lean + <p> + [x2] [Tier 3] | ~bot-topic linked to… + s:~starred-lean [Tier 3] | p:~starred-lean + ~botanical-lean + <p> + [x3] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S019 (8v) L034 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`aner`** | **`anaadr`** | **`iiaid`** |
| **(3) Morph** | `ane-r` | `anaad[x2]-r` | `i-iaid[x2]` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_5/AGR:frame` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | unlisted(Linking) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Topic) + [x2] [Tier 3] |

#### (1) S019 (8v) L036 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`hidu`** | **`r`** | **`n`** | **`add`** | **`hiddq`** |
| **(3) Morph** | `h-idu` | `r` | `n` | `add[x2]` | `h-iddq[x2]` |
| **(4) POS/Role** | `POS_6/INIT\|¶INIT` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:~botanical-lean + ~bot-topic linked to… [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Line-Final) [Tier 3] | ~multi-plant + [x2] [Tier 3] | p:~botanical-lean + unlisted(Core) + [x2] [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S019 (folio 8v, genre `botanical_single`, quill `Q0`) contains 153 total words across 42 extracted lines. This passage displays 12 representative lines (44 tokens; contexts: diagram_label=5, paragraph=7). Dominant POS classes: POS_3(12), POS_5(9), POS_6(6). Observed adjacent structural links: 3 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `ane` (6×), `ia` (5×), `ani` (3×), `anaad` (2×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 9, Tier 3 = 35.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Specimen pages typically open with concise header clauses containing bursty page-specific stems, followed by shorter line-packet continuations. Specific root meanings remain exploratory distributional hypotheses rather than proven translations.

---

## P03: S080 (40r) — Full-Page Botanical Monograph — Q1-Hand Specimen & Preparation Clauses

- **Group:** Botanical Monograph · **Codicology Genre:** `botanical_single` · **Quill Cluster:** `Q1` · **Full Page:** 142 words / 34 lines
- **Topic Stems:** `iiy` (3×, TF-IDF 12.076), `riidro` (2×, TF-IDF 8.764), `xe` (4×, TF-IDF 8.739), `nr` (2×, TF-IDF 7.686), `ppeaaexaael` (1×, TF-IDF 7.043), `pailppaeaed` (1×, TF-IDF 7.043)

#### (1) S080 (40r) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`ir`** | **`errd`** |
| **(3) Morph** | `ir` | `e-rrd[x2]` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_2/SEQ` |
| **(5) Gloss** | ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] |

#### (1) S080 (40r) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`fr`** | **`deh`** | **`id`** | **`ild`** |
| **(3) Morph** | `fr` | `deh` | `id` | `il-d` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_7/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | ~bot-topic linked to… [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S080 (40r) L002 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`pailppaeaed`** | **`irtsgrl`** | **`ranaar`** | **`di`** |
| **(3) Morph** | `pailppaeaed<p>[x2]` | `irtsgrl<t>` | `ranaa[x2]-r` | `di` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | unlisted(Core) + <t> [Tier 2] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | LOCK: — line initial… [Tier 2] |

#### (1) S080 (40r) L007 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`q`** | **`ddd`** | **`epped`** | **`afrdrhex`** | **`epparr`** | **`ah`** | **`meppir`** | **`eker`** |
| **(3) Morph** | `q` | `ddd[x3]` | `eppe<p>[x2]-d` | `afrdrhex<f>` | `e-par<p>[x2]-r` | `ah` | `me-pi<p>[x2]-r` | `e-ke-r` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_5/SEQ` | `POS_2/AGR:sfx` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~starred-lean + [x3] [Tier 3] | unlisted(Citation) + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <f> [Tier 3] | p:~starred-lean + ~botanical-lean + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | p:~starred-lean + LOCK: — line initial… + <p> + [x2] + s:~starr… [Tier 2] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] |

#### (1) S080 (40r) L008 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ddda`** | **`aonapfehad`** | **`hidro`** | **`ied`** | **`arexer`** | **`exeirdq`** | **`exer`** | **`exil`** | **`eaar`** | **`eh`** |
| **(3) Morph** | `ddd[x3]-a` | `aonapfehad<p>` | `h-idro` | `ied` | `a-rexe<x>-r` | `exeirdq<x>` | `e-xe-r` | `ei<x>-l` | `eaa[x2]-r` | `eh` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_5/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~starred-lean + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~botanical-lean + unlisted(Topic) [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + s:~starred-l… [Tier 3] | unlisted(Core) + <x> [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + <x> + s:~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] |

#### (1) S080 (40r) L015 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`ppeaaexaael`** | **`hradr`** | **`idor`** |
| **(3) Morph** | `ppeaaexaael<p>[x2]` | `h-rad-r` | `ido-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_5/SEQ` | `POS_5/AGR:sfx` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | p:~botanical-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S080 (40r) L016 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`i`** | **`i`** | **`ranae`** | **`enaed`** | **`er`** | **`ido`** | **`adapir`** | **`hiddu`** | **`hl`** |
| **(3) Morph** | `i` | `i` | `rana-e` | `e-nae-d` | `er` | `ido` | `adapir<p>` | `h-iddu[x2]` | `hl` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_1/REP` | `POS_1/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~botanical-lean + ~starred-lean + [x2] [Tier 3] | LOCK: — line final ca… [Tier 2] |

#### (1) S080 (40r) L021 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rp`** | **`sp`** | **`eanea`** | **`xed`** | **`add`** | **`exdd`** | **`epfaaa`** | **`epfidtehe`** |
| **(3) Morph** | `rp` | `sp` | `e-anea` | `xed` | `add[x2]` | `e-xdd[x2]` | `e-paaa<f>[x3]` | `epfidtehe<p>` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_2/AGR:frame` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… [Tier 2] | unlisted(Topic) [Tier 3] | p:~starred-lean + ~multi-plant [Tier 3] | unlisted(Core) [Tier 3] | ~multi-plant + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | p:~starred-lean + ~botanical-lean + <f> + [x3] [Tier 3] | unlisted(Line-Final) + <p> [Tier 3] |

#### (1) S080 (40r) L022 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`i`** | **`rr`** | **`eyr`** |
| **(3) Morph** | `i` | `rr[x2]` | `e-yr` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_2/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | LOCK: — line final ca… + [x2] [Tier 2] | p:~starred-lean + ~starred-lean [Tier 3] |

#### (1) S080 (40r) L026 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`p`** | **`pp`** | **`aiii`** |
| **(3) Morph** | `p` | `pp[x2]` | `a-iii[x3]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | LOCK: — genre lock bo… + [x2] [Tier 2] | p:~starred-lean + LOCK: — line initial… + [x3] [Tier 2] |

#### (1) S080 (40r) L027 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`yy`** | **`aei`** | **`pp`** |
| **(3) Morph** | `yy[x2]` | `a-ei` | `pp[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… + [x2] [Tier 2] | p:~starred-lean + ~starred-lean [Tier 3] | LOCK: — genre lock bo… + [x2] [Tier 2] |

#### (1) S080 (40r) L028 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`y`** | **`iiy`** | **`ey`** | **`y`** |
| **(3) Morph** | `y` | `iiy[x2]` | `ey` | `y` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S080 (folio 40r, genre `botanical_single`, quill `Q1`) contains 142 total words across 34 extracted lines. This passage displays 12 representative lines (61 tokens; contexts: paragraph=12). Dominant POS classes: POS_1(22), POS_3(14), POS_2(7). Observed adjacent structural links: 3 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 1 exact repetitions (REP). Highest TF-IDF topic stems on page: `iiy` (3×), `riidro` (2×), `xe` (4×), `nr` (2×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 10, Tier 3 = 51.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Specimen pages typically open with concise header clauses containing bursty page-specific stems, followed by shorter line-packet continuations. Specific root meanings remain exploratory distributional hypotheses rather than proven translations.

---

## P04: S163 (88v and 89r) — Tiered-Jar & Miniature-Root Catalog Spread — 16 Pure-Ink Labels + Text Blocks

- **Group:** Catalog Spread (Jars & Roots) · **Codicology Genre:** `miniature_grid_catalog` · **Quill Cluster:** `Q2` · **Full Page:** 284 words / 74 lines
- **Topic Stems:** `ea` (7×, TF-IDF 16.496), `eidd` (3×, TF-IDF 12.496), `deee` (2×, TF-IDF 11.269), `dad` (4×, TF-IDF 9.827), `ied` (3×, TF-IDF 9.291), `ddd` (4×, TF-IDF 9.139)

#### (1) S163 (88v and 89r) L062 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`rnu`** | **`r`** |
| **(3) Morph** | `r-nu` | `r` |
| **(4) POS/Role** | `POS_3/INIT\|@miniature_leaf` | `POS_1/SEQ\|@miniature_leaf` |
| **(5) Gloss** | p:LOCK: — line init… + ~bot-topic linked to… [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S163 (88v and 89r) L063 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`aaira`** |
| **(3) Morph** | `aaira[x2]` |
| **(4) POS/Role** | `POS_6/INIT\|@miniature_leaf` |
| **(5) Gloss** | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S163 (88v and 89r) L064 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`rrer`** | **`ira`** |
| **(3) Morph** | `rrer[x2]` | `i-ra` |
| **(4) POS/Role** | `POS_1/INIT\|@miniature_root` | `POS_3/SEQ\|@miniature_root` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | p:~starred-lean + ~bot-topic linked to… [Tier 3] |

#### (1) S163 (88v and 89r) L065 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`haddd`** |
| **(3) Morph** | `haddd[x3]` |
| **(4) POS/Role** | `POS_6/INIT\|@tiered_jar` |
| **(5) Gloss** | ~starred-lean + [x3] [Tier 3] |

#### (1) S163 (88v and 89r) L066 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`aiiaa`** |
| **(3) Morph** | `a-iiaa[x2]` |
| **(4) POS/Role** | `POS_8/INIT\|@miniature_leaf` |
| **(5) Gloss** | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] |

#### (1) S163 (88v and 89r) L067 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`dqtadl`** |
| **(3) Morph** | `dqtadl<t>` |
| **(4) POS/Role** | `POS_3/INIT\|@miniature_leaf` |
| **(5) Gloss** | unlisted(Core) + <t> [Tier 2] |

#### (1) S163 (88v and 89r) L000 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`erad`** | **`rriddo`** | **`aeiilhd`** | **`aed`** | **`dds`** |
| **(3) Morph** | `e-rad` | `r-riddo[x2]` | `aeiilhd[x2]` | `aed` | `d-ds[x2]` |
| **(4) POS/Role** | `POS_2/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + [x2] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~botanical-lean [Tier 3] | p:LOCK: — line fina… + unlisted(Line-Final) + [x2] [Tier 2] |

#### (1) S163 (88v and 89r) L001 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`aaaaar`** | **`redi`** |
| **(3) Morph** | `aaaaa[x5]-r` | `redi` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_3/SEQ` |
| **(5) Gloss** | ~starred-lean + [x5] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] |

#### (1) S163 (88v and 89r) L009 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`iiedd`** | **`edfddeladd`** | **`dd`** | **`ih`** | **`dedd`** | **`dddd`** | **`di`** |
| **(3) Morph** | `i-ied[x2]-d` | `edfddeladd<f>[x2]` | `dd[x2]` | `ih` | `d-edd[x2]` | `dddd[x4]` | `di` |
| **(4) POS/Role** | `POS_7/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | LOCK: — line final ca… + [x2] [Tier 2] | LOCK: — line final ca… [Tier 2] | p:LOCK: — line fina… + ~starred-lean + [x2] [Tier 3] | ~starred-lean + [x4] [Tier 3] | LOCK: — line initial… [Tier 2] |

#### (1) S163 (88v and 89r) L012 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`qedendiyl`** | **`aiaair`** | **`aiedd`** | **`eed`** | **`rx`** | **`ad`** |
| **(3) Morph** | `qedendiyl` | `a-iaai[x2]-r` | `a-ied[x2]-d` | `eed[x2]` | `rx` | `ad` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_7/AGR:pfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~botanical-lean + [x2] [Tier 3] | ~starred-lean [Tier 3] | ~bot-topic linked to… [Tier 3] |

#### (1) S163 (88v and 89r) L021 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`he`** | **`aeaed`** | **`iaaad`** | **`aid`** | **`era`** | **`lixaaad`** | **`deee`** | **`aa`** |
| **(3) Morph** | `he` | `a-eae-d` | `i-aaad[x3]` | `aid` | `era` | `li-xaaad[x3]` | `deee[x3]` | `aa[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_7/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + ~bot-topic linked to… + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | unlisted(Core) + [x3] [Tier 3] | ~multi-plant + [x2] [Tier 3] |

#### (1) S163 (88v and 89r) L022 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`pea`** | **`aeaed`** | **`aea`** | **`a`** | **`ddda`** | **`ade`** | **`aaaiepad`** | **`ddir`** |
| **(3) Morph** | `p-ea` | `a-eae-d` | `aea` | `a` | `ddd[x3]-a` | `a-de` | `aaaiepad<p>[x3]` | `ddir[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_7/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:LOCK: — para init… + ~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… + s:~starred-lean [Tier 3] | ~multi-plant [Tier 3] | unlisted(Core) [Tier 3] | ~starred-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~multi-plant [Tier 3] | unlisted(Core) + <p> + [x3] [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S163 (88v and 89r) L041 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`mixaddu`** | **`meadedee`** | **`daeagrd`** | **`adah`** | **`iara`** | **`dddddi`** | **`eied`** | **`d`** |
| **(3) Morph** | `mi-xa[x2]-ddu` | `meadedee[x2]` | `daeagrd` | `a-dah` | `iara` | `ddddd[x5]-i` | `e-ied` | `d` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:~starred-lean + unlisted(Core) + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) + [x5] + s:LOCK: — line fina… [Tier 2] | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S163 (88v and 89r) L056 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`aire`** | **`adai`** | **`aaiddd`** | **`aaaaea`** | **`r`** | **`ie`** |
| **(3) Morph** | `a-ire` | `a-dai` | `a-aidd[x3]-d` | `a-aaae[x4]-a` | `r` | `ie` |
| **(4) POS/Role** | `POS_8/INIT` | `POS_8/AGR:frame` | `POS_7/AGR:pfx` | `POS_8/AGR:pfx` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) [Tier 3] | p:~starred-lean + ~multi-plant + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~multi-plant + [x4] + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | ~starred-lean [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S163 (folio 88v and 89r, genre `miniature_grid_catalog`, quill `Q2`) contains 284 total words across 74 extracted lines. This passage displays 14 representative lines (58 tokens; contexts: diagram_label=6, paragraph=8). Dominant POS classes: POS_3(19), POS_1(15), POS_6(9). Observed adjacent structural links: 4 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `ea` (7×), `eidd` (3×), `deee` (2×), `dad` (4×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 7, Tier 3 = 51. Across the full 251-label corpus, 3 same-page and 24 cross-page morphological minimal pairs were mined; no object-class affix anchor reached BH FDR q < 0.05 on the cleaned pure-ink subset.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): The spread pairs isolated pure-ink `diagram_label` words with multi-line descriptive blocks. Frame-sharing pairs suggest indexed catalog entries, though no container-vs-root affix contrast survived BH FDR correction on the cleaned label set.

---

## P05: S182 (102v (part)) — Botanical/Root Catalog Spread — Organ Labels & Multi-Line Recipe Blocks

- **Group:** Catalog Spread (Jars & Roots) · **Codicology Genre:** `botanical_single` · **Quill Cluster:** `Q1` · **Full Page:** 287 words / 56 lines
- **Topic Stems:** `et` (5×, TF-IDF 13.322), `dp` (3×, TF-IDF 9.713), `ii` (5×, TF-IDF 9.372), `edde` (2×, TF-IDF 8.497), `rd` (5×, TF-IDF 8.466), `aee` (2×, TF-IDF 7.526)

#### (1) S182 (102v (part)) L053 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`eadfnag`** |
| **(3) Morph** | `eadfnag<f>` |
| **(4) POS/Role** | `POS_3/INIT\|@tiered_jar` |
| **(5) Gloss** | unlisted(Core) + <f> [Tier 3] |

#### (1) S182 (102v (part)) L054 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`e`** | **`ha`** |
| **(3) Morph** | `e` | `ha` |
| **(4) POS/Role** | `POS_1/INIT\|@miniature_leaf` | `POS_3/SEQ\|@miniature_leaf` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~botanical-lean [Tier 3] |

#### (1) S182 (102v (part)) L055 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`eritehit`** |
| **(3) Morph** | `eritehit<t>` |
| **(4) POS/Role** | `POS_3/INIT\|@miniature_leaf` |
| **(5) Gloss** | unlisted(Core) + <t> [Tier 2] |

#### (1) S182 (102v (part)) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`adiciad`** | **`aiiii`** |
| **(3) Morph** | `adiciad` | `a-iiii[x4]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:~starred-lean + LOCK: — genre lock bo… + [x4] [Tier 2] |

#### (1) S182 (102v (part)) L001 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`eiea`** | **`eie`** |
| **(3) Morph** | `e-iea` | `eie` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] |

#### (1) S182 (102v (part)) L004 [paragraph]
| Tier | W1 | W2 | W3 | W4 |
|---|---|---|---|---|
| **(2) Text** | **`sp`** | **`pp`** | **`h`** | **`sa`** |
| **(3) Morph** | `sp` | `pp[x2]` | `h` | `sa` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | LOCK: — genre lock bo… + [x2] [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S182 (102v (part)) L009 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`q`** | **`aiaaaer`** | **`hainer`** | **`aaaea`** | **`adixao`** | **`aaaehl`** | **`anppsal`** | **`aiappaihhar`** |
| **(3) Morph** | `q` | `a-iaaae[x3]-r` | `h-aine-r` | `a-aaea[x3]` | `adixao<x>` | `aaaeh[x3]-l` | `anppsal<p>[x2]` | `aiappaihhar<p>[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_5/AGR:sfx` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x3] + s:~starred-… [Tier 3] | p:~botanical-lean + LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | p:~starred-lean + ~multi-plant + [x3] [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Relational) + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S182 (102v (part)) L012 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ne`** | **`m`** | **`hrenset`** | **`aas`** | **`xaaer`** | **`exaaal`** | **`adexaera`** | **`daeaxeaaia`** | **`hrepiaqd`** | **`aaaaea`** | **`acieog`** | **`ppihi`** | **`r`** | **`aid`** | **`hlr`** |
| **(3) Morph** | `ne` | `m` | `hrenset` | `a-as[x2]` | `xaae[x2]-r` | `exaaa<x>[x3]-l` | `a-dexaer<x>-a` | `daeaxeaaia<x>[x2]` | `hrepiaqd<p>` | `a-aaae[x4]-a` | `acieog` | `pih<p>[x2]-i` | `r` | `aid` | `hl-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_5/SEQ` | `POS_4/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… [Tier 2] | unlisted(Line-Final) [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] | unlisted(Linking) + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + <x> + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + s:~starred-l… [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~multi-plant + [x4] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | ~starred-lean + <p> + [x2] + s:LOCK: — line fina… [Tier 3] | unlisted(Topic) [Tier 3] | ~starred-lean [Tier 3] | LOCK: — line final ca… + s:~starred-lean [Tier 2] |

#### (1) S182 (102v (part)) L038 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`ii`** | **`aeea`** | **`eranaal`** | **`rrp`** | **`ic`** |
| **(3) Morph** | `ii[x2]` | `aee[x2]-a` | `e-ranaa[x2]-l` | `r-rp[x2]` | `ic` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — line initial… + [x2] [Tier 2] | unlisted(Core) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + LOCK: — line initial… + [x2] [Tier 2] | LOCK: — line initial… [Tier 2] |

#### (1) S182 (102v (part)) L045 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 |
|---|---|---|---|---|---|
| **(2) Text** | **`u`** | **`aeea`** | **`aiaaer`** | **`ddad`** | **`drd`** |
| **(3) Morph** | `u` | `aee[x2]-a` | `a-iaae[x2]-r` | `d-dad[x2]` | `d-rd` |
| **(4) POS/Role** | `POS_6/INIT\|¶INIT` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` | `POS_6/AGR:frame` |
| **(5) Gloss** | unlisted(Line-Final) [Tier 3] | unlisted(Core) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line fina… + ~multi-plant + [x2] [Tier 3] | p:LOCK: — line fina… + LOCK: — line initial… [Tier 2] |

#### (1) S182 (102v (part)) L046 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`euaadgt`** | **`enaae`** | **`epfaaa`** | **`a`** | **`et`** | **`adaed`** | **`epfaer`** | **`errne`** | **`ei`** | **`a`** | **`enerped`** | **`i`** | **`r`** |
| **(3) Morph** | `euaadgt[x2]` | `e-naae[x2]` | `e-paaa<f>[x3]` | `a` | `et` | `a-dae-d` | `e-pfae<f>-r` | `errne[x2]` | `ei` | `a` | `enerped<p>` | `i` | `r` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_2/SEQ` | `POS_2/AGR:frame` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | p:~starred-lean + ~botanical-lean + <f> + [x3] [Tier 3] | unlisted(Core) [Tier 3] | LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + ~multi-plant + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) + <f> + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S182 (102v (part)) L049 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rera`** | **`a`** | **`aaaar`** | **`aeaer`** | **`l`** | **`eraaaer`** | **`erpa`** | **`an`** | **`r`** |
| **(3) Morph** | `r-era` | `a` | `a-aaar[x4]` | `a-eae-r` | `l` | `eraaae[x3]-r` | `era<p>` | `an` | `r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_8/AGR:pfx` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~multi-plant + [x4] [Tier 3] | p:~starred-lean + ~bot-topic linked to… + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Linking) + [x3] + s:~starred-lean [Tier 3] | ~starred-lean + <p> [Tier 3] | LOCK: — genre lock bo… [Tier 2] | unlisted(Topic) [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S182 (folio 102v (part), genre `botanical_single`, quill `Q1`) contains 287 total words across 56 extracted lines. This passage displays 12 representative lines (67 tokens; contexts: diagram_label=3, paragraph=9). Dominant POS classes: POS_3(21), POS_1(20), POS_8(9). Observed adjacent structural links: 4 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `et` (5×), `dp` (3×), `ii` (5×), `edde` (2×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 12, Tier 3 = 55.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): The spread pairs isolated pure-ink `diagram_label` words with multi-line descriptive blocks. Frame-sharing pairs suggest indexed catalog entries, though no container-vs-root affix contrast survived BH FDR correction on the cleaned label set.

---

## P06: S115 (57v) — Radial Wheel Instrument — Concentric Ring Polar Clauses & Divider Layout

- **Group:** Radial Wheel Instrument · **Codicology Genre:** `radial_wheel` · **Quill Cluster:** `Q1` · **Full Page:** 71 words / 4 lines
- **Topic Stems:** `sr` (2×, TF-IDF 7.111), `qi` (2×, TF-IDF 6.385), `iq` (2×, TF-IDF 6.3), `yteiaaq` (1×, TF-IDF 5.635), `tppdhadm` (1×, TF-IDF 5.635), `rffcp` (1×, TF-IDF 5.635)

#### (1) S115 (57v) L000 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`d`** | **`p`** | **`in`** |
| **(3) Morph** | `d` | `p` | `in` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | ~botanical-lean [Tier 3] |

#### (1) S115 (57v) L001 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 | W18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`uprer`** | **`rde`** | **`rxaaar`** | **`hxshis`** | **`irea`** | **`aaaheasq`** | **`aarr`** | **`hnehadre`** | **`ppane`** | **`dpahet`** | **`hir`** | **`heddu`** | **`iddq`** | **`exit`** | **`aedd`** | **`daddqddppie`** | **`eranae`** | **`disaad`** |
| **(3) Morph** | `uprer<p>` | `rde` | `raaa<x>[x3]-r` | `hxshis<x>` | `irea` | `aaaheasq[x3]` | `a-ar[x2]-r` | `h-nehadr-e` | `pane<p>[x2]` | `d-pah-et` | `hir` | `he[x2]-ddu` | `iddq[x2]` | `ex-it` | `a-edd[x2]` | `daddqddppie<p>[x2]` | `e-rana-e` | `disaad[x2]` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Core) + <p> [Tier 3] | LOCK: — line initial… [Tier 2] | ~starred-lean + <x> + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + [x3] [Tier 3] | p:~starred-lean + ~multi-plant + [x2] + s:~starred-lean [Tier 3] | p:~botanical-lean + unlisted(Core) + s:~starred-lean [Tier 3] | ~botanical-lean + <p> + [x2] [Tier 3] | p:LOCK: — line fina… + ~starred-lean + s:~botanical-lean [Tier 3] | ~botanical-lean [Tier 3] | LOCK: — genre lock bo… + [x2] + s:~starred-lean [Tier 2] | unlisted(Line-Final) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S115 (57v) L002 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`sa`** | **`eda`** | **`perd`** | **`x`** | **`aar`** | **`rrddr`** | **`di`** | **`sr`** | **`eaahe`** | **`pai`** | **`errer`** | **`mixaal`** | **`cf`** | **`ld`** | **`sr`** | **`rffcp`** | **`asd`** |
| **(3) Morph** | `sa` | `eda` | `per-d` | `x` | `aa[x2]-r` | `r-rdd[x2]-r` | `di` | `sr` | `e-aahe[x2]` | `pai` | `e-rrer[x2]` | `mi-xaa[x2]-l` | `cf` | `ld` | `sr` | `rffcp<f>[x2]` | `a-sd` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_1/SEQ` | `POS_5/SEQ` | `POS_5/AGR:sfx` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | ~multi-plant + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | LOCK: — line initial… [Tier 2] | unlisted(Topic) [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | unlisted(Topic) [Tier 3] | p:~starred-lean + unlisted(Operational) + [x2] [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] |

#### (1) S115 (57v) L003 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 | W18 | W19 | W20 | W21 | W22 | W23 | W24 | W25 | W26 | W27 | W28 | W29 | W30 | W31 | W32 | W33 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`yteiaaq`** | **`rhe`** | **`siq`** | **`exia`** | **`erre`** | **`tppdhadm`** | **`aa`** | **`haa`** | **`qir`** | **`hhir`** | **`arnr`** | **`eidd`** | **`asmry`** | **`hegra`** | **`epaddy`** | **`iiia`** | **`aaain`** | **`hea`** | **`riaer`** | **`erp`** | **`ha`** | **`anhsg`** | **`erpia`** | **`erar`** | **`irr`** | **`rnaer`** | **`raddddo`** | **`aqi`** | **`re`** | **`aaaeh`** | **`iq`** | **`lq`** | **`exaae`** |
| **(3) Morph** | `yteiaaq<t>[x2]` | `r-he` | `s-iq` | `e-xia` | `erre[x2]` | `tppdhadm<p>[x2]` | `aa[x2]` | `h-aa[x2]` | `qi-r` | `h-hir[x2]` | `a-rn-r` | `eidd[x2]` | `asmry` | `h-egr-a` | `epaddy<p>[x2]` | `iiia[x3]` | `aaain[x3]` | `he-a` | `r-iae-r` | `erp` | `ha` | `anhsg` | `erpia<p>` | `era-r` | `ir[x2]-r` | `r-naer` | `radd[x4]-ddo` | `a-qi` | `re` | `aaaeh[x3]` | `iq` | `lq` | `exaae<x>[x2]` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/TX:pfx` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_5/SEQ` | `POS_5/AGR:frame` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <t> + [x2] [Tier 2] | p:LOCK: — line init… + LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… [Tier 2] | unlisted(Line-Final) + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~multi-plant + [x2] [Tier 3] | p:~botanical-lean + ~multi-plant + [x2] [Tier 3] | ~catalog-lean + s:~starred-lean [Tier 3] | p:~botanical-lean + ~botanical-lean + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | unlisted(Core) [Tier 3] | p:~botanical-lean + unlisted(Core) + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Topic) + [x3] [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | ~botanical-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Line-Final) + <p> [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean [Tier 3] | ~starred-lean + [x4] + s:~starred-lean [Tier 3] | p:~starred-lean + ~catalog-lean [Tier 3] | ~starred-lean [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] | ~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | ~starred-lean + <x> + [x2] [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S115 (folio 57v, genre `radial_wheel`, quill `Q1`) contains 71 total words across 4 extracted lines. This passage displays 4 representative lines (71 tokens; contexts: paragraph=1, polar_ring=3). Dominant POS classes: POS_3(27), POS_1(15), POS_6(11). Observed adjacent structural links: 2 agreement pairs (AGR:*), 1 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `sr` (2×), `qi` (2×), `iq` (2×), `yteiaaq` (1×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 8, Tier 3 = 63.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Concentric `polar_ring` lines carry shorter, frame-repeating sequences distinct from dense prose, matching the verified stem-level segregation between radial wheels and starred catalog paragraphs. Individual glosses reflect genre-leaning distributional tendencies rather than decoded lexical nouns.

---

## P07: S128 (70v (part)) — Radial Wheel Instrument — Polar Arcs, Center Emblem & Figure/Star Labels

- **Group:** Radial Wheel Instrument · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q1` · **Full Page:** 59 words / 12 lines
- **Topic Stems:** `rexicr` (1×, TF-IDF 5.635), `rehiadu` (1×, TF-IDF 5.635), `ipiiird` (1×, TF-IDF 5.635), `iiaqei` (1×, TF-IDF 5.635), `iencppair` (1×, TF-IDF 5.635), `hefpaac` (1×, TF-IDF 5.635)

#### (1) S128 (70v (part)) L000 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`rf`** | **`p`** | **`adder`** |
| **(3) Morph** | `rf` | `p` | `a-dde[x2]-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] |

#### (1) S128 (70v (part)) L001 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`pp`** | **`enr`** |
| **(3) Morph** | `pp[x2]` | `en-r` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_5/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… + [x2] [Tier 2] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] |

#### (1) S128 (70v (part)) L002 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`p`** | **`fi`** | **`p`** |
| **(3) Morph** | `p` | `fi` | `p` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S128 (70v (part)) L003 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 | W18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`eranae`** | **`hadddi`** | **`airddrq`** | **`empeeddu`** | **`eraaarppcp`** | **`iiaqei`** | **`eddddo`** | **`ipiiird`** | **`eeiedae`** | **`aeaie`** | **`anaiirrfaar`** | **`exarr`** | **`etaegpri`** | **`eaae`** | **`hdddddr`** | **`hpal`** | **`idaal`** | **`haddd`** |
| **(3) Morph** | `e-rana-e` | `haddd[x3]-i` | `airddrq[x2]` | `empeeddu<p>[x2]` | `eraaarppcp<p>[x3]` | `iiaqei[x2]` | `edd[x4]-ddo` | `ipiiird<p>[x3]` | `eeiedae[x2]` | `a-eai-e` | `anaiirrfaar<f>[x2]` | `e-xarr[x2]` | `etaegpri<t>` | `e-aae[x2]` | `h-dddddr[x5]` | `ha<p>-l` | `i-daa[x2]-l` | `haddd[x3]` |
| **(4) POS/Role** | `POS_2/INIT` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x3] + s:LOCK: — line fina… [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + [x4] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) + [x2] [Tier 3] | unlisted(Core) + <t> [Tier 2] | p:~starred-lean + LOCK: — genre lock bo… + [x2] [Tier 2] | p:~botanical-lean + unlisted(Line-Final) + [x5] [Tier 3] | ~botanical-lean + <p> + s:~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + [x3] [Tier 3] |

#### (1) S128 (70v (part)) L004 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 | W18 | W19 | W20 | W21 | W22 | W23 | W24 | W25 | W26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`anae`** | **`hefpaac`** | **`yir`** | **`iencppair`** | **`eppaehsr`** | **`anereddii`** | **`ranahar`** | **`aiiiaid`** | **`rexicr`** | **`aaadrd`** | **`exaaa`** | **`eaddd`** | **`epperdpssr`** | **`epaeyehar`** | **`aea`** | **`rehiadu`** | **`eeeaddq`** | **`exadrer`** | **`errne`** | **`ers`** | **`hit`** | **`egai`** | **`exsiaq`** | **`fhar`** | **`eppaarl`** | **`egsoepraar`** |
| **(3) Morph** | `a-nae` | `hefpaac<f>[x2]` | `yi-r` | `iencppair<p>[x2]` | `e-ppaehs<p>[x2]-r` | `anereddii[x2]` | `r-anaha-r` | `a-iiiai[x3]-d` | `rexicr<x>` | `a-aadr[x3]-d` | `exaaa<x>[x3]` | `eaddd[x3]` | `epperdpssr<p>[x2]` | `epaeyehar<p>` | `aea` | `rehiadu` | `eeeaddq[x3]` | `e-xadre-r` | `errne[x2]` | `e-rs` | `h-it` | `e-gai` | `exsiaq<x>` | `fhar` | `eppaar<p>[x2]-l` | `egsoepraar<p>[x2]` |
| **(4) POS/Role** | `POS_8/INIT` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | LOCK: — line initial… + s:~starred-lean [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) + <p> + [x2] + s:~starr… [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Citation) + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <x> [Tier 3] | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] | ~starred-lean + <x> + [x3] [Tier 3] | unlisted(Core) + [x3] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | ~multi-plant [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + [x3] [Tier 3] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~botanical-lean [Tier 3] | p:~botanical-lean + LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Relational) + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S128 (70v (part)) L005 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`aerer`** |
| **(3) Morph** | `aerer` |
| **(4) POS/Role** | `POS_3/INIT\|@wheel_figure_star` |
| **(5) Gloss** | unlisted(Core) [Tier 3] |

#### (1) S128 (70v (part)) L006 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`exidda`** |
| **(3) Morph** | `eidd<x>[x2]-a` |
| **(4) POS/Role** | `POS_3/INIT\|@margin_tag` |
| **(5) Gloss** | ~starred-lean + <x> + [x2] + s:~starred-lean [Tier 3] |

#### (1) S128 (70v (part)) L007 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`adear`** |
| **(3) Morph** | `a-dea-r` |
| **(4) POS/Role** | `POS_8/INIT\|@wheel_figure_star` |
| **(5) Gloss** | p:~starred-lean + unlisted(Clause-Initial) + s:~starred-lean [Tier 3] |

#### (1) S128 (70v (part)) L008 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`adrrd`** |
| **(3) Morph** | `a-drr[x2]-d` |
| **(4) POS/Role** | `POS_7/INIT\|@wheel_emblem` |
| **(5) Gloss** | p:~starred-lean + LOCK: — line initial… + [x2] + s:~starred-lean [Tier 2] |

#### (1) S128 (70v (part)) L009 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`aided`** |
| **(3) Morph** | `a-ide-d` |
| **(4) POS/Role** | `POS_7/INIT\|@wheel_emblem` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S128 (70v (part)) L010 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`syi`** |
| **(3) Morph** | `sy-i` |
| **(4) POS/Role** | `POS_6/INIT\|@wheel_figure_star` |
| **(5) Gloss** | unlisted(Line-Final) + s:LOCK: — line fina… [Tier 2] |

#### (1) S128 (70v (part)) L011 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`rira`** |
| **(3) Morph** | `rira` |
| **(4) POS/Role** | `POS_1/INIT\|@margin_tag` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S128 (folio 70v (part), genre `dense_text_starred`, quill `Q1`) contains 59 total words across 12 extracted lines. This passage displays 12 representative lines (59 tokens; contexts: paragraph=3, polar_ring=2, diagram_label=7). Dominant POS classes: POS_3(24), POS_1(8), POS_2(7). Observed adjacent structural links: 1 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `rexicr` (1×), `rehiadu` (1×), `ipiiird` (1×), `iiaqei` (1×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 8, Tier 3 = 51.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Concentric `polar_ring` lines carry shorter, frame-repeating sequences distinct from dense prose, matching the verified stem-level segregation between radial wheels and starred catalog paragraphs. Individual glosses reflect genre-leaning distributional tendencies rather than decoded lexical nouns.

---

## P08: S129 (70v (part)) — Radial Wheel Instrument — Multi-Ring Polar Sentences & Cyclic Frame Series

- **Group:** Radial Wheel Instrument · **Codicology Genre:** `radial_wheel` · **Quill Cluster:** `Q1` · **Full Page:** 61 words / 6 lines
- **Topic Stems:** `uuiesrr` (1×, TF-IDF 5.635), `urrriahr` (1×, TF-IDF 5.635), `ufpaehadr` (1×, TF-IDF 5.635), `reddetda` (1×, TF-IDF 5.635), `qshcst` (1×, TF-IDF 5.635), `qrifdddidr` (1×, TF-IDF 5.635)

#### (1) S129 (70v (part)) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`rr`** | **`qed`** |
| **(3) Morph** | `rr[x2]` | `qe-d` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_7/SEQ` |
| **(5) Gloss** | LOCK: — line final ca… + [x2] [Tier 2] | unlisted(Citation) + s:~starred-lean [Tier 3] |

#### (1) S129 (70v (part)) L001 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`fp`** | **`c`** |
| **(3) Morph** | `fp` | `c` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S129 (70v (part)) L002 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`mq`** | **`didad`** | **`eranaal`** | **`urer`** | **`rexaaar`** | **`exsidr`** | **`etelarsf`** | **`pprfef`** | **`drepp`** |
| **(3) Morph** | `mq` | `didad` | `e-ranaa[x2]-l` | `ure-r` | `r-exaaa<x>[x3]-r` | `exsidr<x>` | `etelarsf<t>` | `pprfef<p>[x2]` | `d-repp<p>[x2]` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_5/SEQ` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Linking) + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + <x> + [x3] + s:~starred-… [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <t> [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | p:LOCK: — line fina… + unlisted(Core) + <p> + [x2] [Tier 2] |

#### (1) S129 (70v (part)) L003 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`radh`** | **`anaeh`** | **`lexaahar`** | **`uuiesrr`** | **`rpir`** | **`erfesqiddo`** | **`arexaal`** | **`exadrer`** | **`anaar`** | **`erfl`** | **`aaaaa`** | **`cfricrae`** | **`upridd`** | **`exer`** |
| **(3) Morph** | `r-adh` | `a-naeh` | `le-xaaha[x2]-r` | `uuiesrr[x2]` | `ri<p>-r` | `erfesqiddo<f>[x2]` | `a-rexaa<x>[x2]-l` | `e-xadre-r` | `anaa[x2]-r` | `erf-l` | `aaaaa[x5]` | `cfricrae<f>` | `upridd<p>[x2]` | `e-xe-r` |
| **(4) POS/Role** | `POS_6/INIT` | `POS_8/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_2/SEQ` | `POS_5/AGR:sfx` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + <p> + s:~starred-lean [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + [x2] + s:~st… [Tier 3] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Relational) + s:~starred-lean [Tier 3] | ~starred-lean + [x5] [Tier 3] | unlisted(Core) + <f> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S129 (70v (part)) L004 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 | W18 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`oit`** | **`errr`** | **`ranr`** | **`cqarpr`** | **`qshcst`** | **`apr`** | **`pdyriar`** | **`anerir`** | **`dtyrttr`** | **`reddetda`** | **`eaet`** | **`adrhraat`** | **`rh`** | **`urrriahr`** | **`anaaad`** | **`qrifdddidr`** | **`d`** | **`ipctyaae`** |
| **(3) Morph** | `oit` | `e-rr[x3]-r` | `ran-r` | `cqarpr<p>` | `qshcst` | `ar<p>` | `pdyriar` | `aneri-r` | `dtyrttr<t>[x2]` | `reddetda<t>[x2]` | `ea-et` | `adrhraat[x2]` | `rh` | `urrriahr[x3]` | `anaaa[x3]-d` | `qrifdddidr<f>[x3]` | `d` | `ipctyaae<p>[x2]` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_2/SEQ` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Core) [Tier 3] | p:~starred-lean + LOCK: — line final ca… + [x3] + s:~starred-le… [Tier 2] | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) [Tier 3] | ~multi-plant + <p> [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Core) + <t> + [x2] [Tier 2] | unlisted(Core) + <t> + [x2] [Tier 2] | ~starred-lean + s:~botanical-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | LOCK: — line final ca… [Tier 2] | unlisted(Core) + [x3] [Tier 3] | LOCK: — genre lock de… + [x3] + s:~starred-lean [Tier 2] | unlisted(Core) + <f> + [x3] [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S129 (70v (part)) L005 [polar_ring]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`anaxaar`** | **`kidra`** | **`ede`** | **`drseyag`** | **`aaae`** | **`hddddi`** | **`agpaae`** | **`ufpaehadr`** | **`aaaehl`** | **`edsadhdq`** | **`aiqdlrsdd`** | **`hainer`** | **`aaar`** | **`heddd`** | **`araer`** | **`hadddr`** |
| **(3) Morph** | `anaaa<x>[x2]-r` | `kidra` | `ede` | `drseyag` | `aaae[x3]` | `hdddd[x4]-i` | `a-gpaa<p>[x2]-e` | `ufpaehadr<f>` | `aaaeh[x3]-l` | `edsadhdq` | `aiqdlrsdd[x2]` | `h-aine-r` | `aaar[x3]` | `h-eddd[x3]` | `a-rae-r` | `haddd[x3]-r` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_5/AGR:sfx` |
| **(5) Gloss** | LOCK: — genre lock de… + <x> + [x2] + s:~starred-lean [Tier 2] | unlisted(Core) [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | ~multi-plant + [x3] [Tier 3] | ~starred-lean + [x4] + s:LOCK: — line fina… [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <f> [Tier 3] | unlisted(Relational) + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~botanical-lean + LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | ~multi-plant + [x3] [Tier 3] | p:~botanical-lean + ~starred-lean + [x3] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x3] + s:~starred-lean [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S129 (folio 70v (part), genre `radial_wheel`, quill `Q1`) contains 61 total words across 6 extracted lines. This passage displays 6 representative lines (61 tokens; contexts: paragraph=2, polar_ring=4). Dominant POS classes: POS_3(30), POS_5(10), POS_1(5). Observed adjacent structural links: 4 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `uuiesrr` (1×), `urrriahr` (1×), `ufpaehadr` (1×), `reddetda` (1×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 11, Tier 3 = 50.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Concentric `polar_ring` lines carry shorter, frame-repeating sequences distinct from dense prose, matching the verified stem-level segregation between radial wheels and starred catalog paragraphs. Individual glosses reflect genre-leaning distributional tendencies rather than decoded lexical nouns.

---

## P09: S143 (78v) — Conduit / Immersion Process Page — Operational Clauses & Cascading Transitions

- **Group:** Conduit / Immersion Process · **Codicology Genre:** `conduit_figures` · **Quill Cluster:** `Q1` · **Full Page:** 243 words / 36 lines
- **Topic Stems:** `iah` (4×, TF-IDF 13.863), `er` (9×, TF-IDF 11.976), `rikh` (2×, TF-IDF 11.269), `xahl` (4×, TF-IDF 10.977), `irixahm` (2×, TF-IDF 9.883), `et` (3×, TF-IDF 7.993)

#### (1) S143 (78v) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`anaehe`** | **`y`** |
| **(3) Morph** | `a-naeh-e` | `y` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S143 (78v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`radprhdg`** | **`exyieher`** | **`mixdhl`** | **`ppenl`** | **`aaciar`** | **`edrer`** | **`hetatfiarm`** | **`likhl`** |
| **(3) Morph** | `radprhdg<p>` | `exyieher<x>` | `mixdhl<x>` | `ppen<p>[x2]-l` | `a-acia[x2]-r` | `edre-r` | `hetatfiarm<t>` | `likhl<k>` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_8/SEQ` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <x> [Tier 3] | LOCK: — genre lock bo… + <p> + [x2] + s:~starred-lean [Tier 2] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Core) + <t> [Tier 2] | unlisted(Line-Final) + <k> [Tier 3] |

#### (1) S143 (78v) L002 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ranaahl`** | **`irdrahmrpaqahdr`** | **`hpnye`** | **`uxahl`** | **`xahl`** | **`aiaaer`** | **`meredmhir`** |
| **(3) Morph** | `r-anaah[x2]-l` | `irdrahmrpaqahdr<p>` | `hpnye<p>` | `uxahl<x>` | `xahl` | `a-iaae[x2]-r` | `meredmhir` |
| **(4) POS/Role** | `POS_4/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + LOCK: — genre lock de… + [x2] + s:~starr… [Tier 2] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + <x> [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] |

#### (1) S143 (78v) L005 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`arer`** | **`erxdal`** | **`eraidu`** | **`ip`** | **`aaarar`** | **`er`** | **`enaaxl`** | **`hi`** |
| **(3) Morph** | `are-r` | `e-rxda<x>-l` | `era-idu` | `ip` | `aaara[x3]-r` | `er` | `enaal<x>[x2]` | `hi` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | ~multi-plant + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Relational) + <x> + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | unlisted(Linking) + [x3] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S143 (78v) L006 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`r`** | **`lpd`** | **`eaahl`** | **`et`** | **`eppal`** | **`exsal`** | **`ranal`** | **`arixerrdeexahl`** | **`mifrdeli`** |
| **(3) Morph** | `r` | `lp-d` | `e-aah[x2]-l` | `et` | `epa<p>[x2]-l` | `e-xsa-l` | `rana-l` | `arixerrdeexahl<x>[x2]` | `mifrdeli<f>` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_7/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_4/AGR:sfx` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~botanical-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | LOCK: — genre lock bo… [Tier 2] | ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Line-Final) + <f> [Tier 3] |

#### (1) S143 (78v) L011 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`riahl`** | **`arikhl`** | **`edfqahl`** | **`rpaahl`** | **`gikarhleexrhl`** | **`eranahl`** |
| **(3) Morph** | `r-iah-l` | `a-rikh<k>-l` | `edfqahl<f>` | `raah<p>[x2]-l` | `gikarhleexrhl<k>[x2]` | `eranah-l` |
| **(4) POS/Role** | `POS_4/INIT\|¶INIT` | `POS_8/AGR:sfx` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <k> + s:~starred-l… [Tier 3] | unlisted(Core) + <f> [Tier 3] | LOCK: — genre lock de… + <p> + [x2] + s:~starred-lean [Tier 2] | unlisted(Core) + <k> + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S143 (78v) L014 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`hieprlr`** | **`iahl`** | **`irixahm`** | **`ripdrrn`** | **`adear`** | **`daahl`** | **`ilpfaahl`** | **`aiaa`** |
| **(3) Morph** | `hieprlr<p>` | `iah-l` | `irixahm<x>` | `ripdrrn<p>[x2]` | `a-dea-r` | `d-aah[x2]-l` | `i-lpfaah<p>[x2]-l` | `a-iaa[x2]` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + s:~starred-lean [Tier 3] | p:LOCK: — line fina… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Relational) + <p> + [x2] + s:~starre… [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] |

#### (1) S143 (78v) L015 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`rrp`** | **`arerppaarhdafir`** | **`anahl`** | **`erkahdl`** | **`ekeriahcarikidu`** | **`her`** |
| **(3) Morph** | `r-rp[x2]` | `arerppaarhdafir<p>[x2]` | `anah-l` | `erkahdl<k>` | `ekeriahcarikidu<k>` | `he-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + LOCK: — line initial… + [x2] [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | LOCK: — genre lock de… + s:~starred-lean [Tier 2] | unlisted(Core) + <k> [Tier 3] | unlisted(Core) + <k> [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] |

#### (1) S143 (78v) L018 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`mer`** | **`araahar`** | **`mid`** | **`praaer`** | **`anaahar`** | **`raahl`** | **`aiaperrerxihar`** |
| **(3) Morph** | `me-r` | `araahar[x2]` | `mi-d` | `p-raae[x2]-r` | `a-naaha[x2]-r` | `raah[x2]-l` | `aiaperrerxihar<p>[x2]` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_5/SEQ` | `POS_8/AGR:sfx` | `POS_4/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:LOCK: — para init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | LOCK: — genre lock de… + [x2] + s:~starred-lean [Tier 2] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S143 (78v) L026 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rhr`** | **`iahl`** | **`exaaal`** | **`apeppihrl`** | **`exaahl`** | **`eranahl`** | **`apippahmhl`** |
| **(3) Morph** | `rh-r` | `iah-l` | `exaaa<x>[x3]-l` | `apeppihrl<p>[x2]` | `exaah<x>[x2]-l` | `eranah-l` | `apippahmhl<p>[x2]` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line final ca… + s:~starred-lean [Tier 2] | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + <x> + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean + <x> + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S143 (78v) L030 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rlr`** | **`xid`** | **`idd`** | **`eer`** | **`ert`** | **`enaal`** | **`rlr`** | **`enahl`** | **`eadrxir`** | **`eradddo`** |
| **(3) Morph** | `rl-r` | `xid` | `idd[x2]` | `e-er[x2]` | `e-rt` | `enaal[x2]` | `rl-r` | `enah-l` | `e-adrxi<x>-r` | `e-rad[x3]-ddo` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_2/SEQ` | `POS_2/AGR:frame` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_4/SEQ` | `POS_2/SEQ` | `POS_2/AGR:pfx` |
| **(5) Gloss** | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) + <x> + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] |

#### (1) S143 (78v) L033 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`dir`** | **`anere`** | **`adddu`** | **`anaanrf`** | **`ed`** | **`asddio`** | **`exddr`** | **`errpidr`** | **`arexiddiddfl`** |
| **(3) Morph** | `di-r` | `a-nere` | `a-dddu[x3]` | `anaanrf[x2]` | `ed` | `asddio[x2]` | `e-xdd[x2]-r` | `errpidr<p>[x2]` | `arexiddiddfl<x>[x2]` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_8/SEQ` | `POS_8/AGR:frame` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… + s:~starred-lean [Tier 2] | p:~starred-lean + ~botanical-lean [Tier 3] | p:~starred-lean + ~multi-plant + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Line-Final) + <x> + [x2] [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S143 (folio 78v, genre `conduit_figures`, quill `Q1`) contains 243 total words across 36 extracted lines. This passage displays 12 representative lines (87 tokens; contexts: paragraph=12). Dominant POS classes: POS_3(26), POS_4(20), POS_5(10). Observed adjacent structural links: 11 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `iah` (4×), `er` (9×), `rikh` (2×), `xahl` (4×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 11, Tier 3 = 76.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Longer interior clauses concentrate operational POS_2/POS_4/POS_5 roles and local low-edit transitions, consistent with a procedural sequence notation. Root glosses remain exploratory structural labels pending independent external anchors.

---

## P10: S145 (79v) — Conduit / Immersion Process Page — High-Density Vessel Flow & State Sequence

- **Group:** Conduit / Immersion Process · **Codicology Genre:** `conduit_figures` · **Quill Cluster:** `Q1` · **Full Page:** 344 words / 54 lines
- **Topic Stems:** `lrpaaa` (2×, TF-IDF 11.269), `naaha` (3×, TF-IDF 8.78), `haaah` (2×, TF-IDF 8.764), `iexaah` (2×, TF-IDF 8.497), `nr` (2×, TF-IDF 7.686), `ppah` (2×, TF-IDF 7.378)

#### (1) S145 (79v) L000 [paragraph]
| Tier | W1 |
|---|---|
| **(2) Text** | **`iic`** |
| **(3) Morph** | `i-ic[x2]` |
| **(4) POS/Role** | `POS_6/INIT` |
| **(5) Gloss** | p:~starred-lean + LOCK: — line initial… + [x2] [Tier 2] |

#### (1) S145 (79v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`arddqaead`** | **`udppdddrd`** | **`erupairder`** | **`urrarddhdd`** | **`ddrrahuradd`** | **`eded`** |
| **(3) Morph** | `arddqaead[x2]` | `udppdddrd<p>[x3]` | `erupairder<p>` | `urrarddhdd[x2]` | `ddrrahuradd[x2]` | `ede-d` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + <p> + [x3] [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S145 (79v) L007 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`laaaaxaal`** | **`n`** | **`idra`** | **`erhl`** | **`irixaddd`** | **`aaahl`** | **`eraaahad`** | **`hddd`** | **`eppaaar`** |
| **(3) Morph** | `laaaaxaal<x>[x4]` | `n` | `idr-a` | `erh-l` | `irixaddd<x>[x3]` | `aaah[x3]-l` | `eraaaha[x3]-d` | `hdd[x3]-d` | `e-paaa<p>[x3]-r` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_7/SEQ` | `POS_7/AGR:frame` | `POS_2/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <x> + [x4] [Tier 3] | unlisted(Line-Final) [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Relational) + s:~starred-lean [Tier 3] | unlisted(Core) + <x> + [x3] [Tier 3] | ~multi-plant + [x3] + s:~starred-lean [Tier 3] | unlisted(Citation) + [x3] + s:~starred-lean [Tier 3] | ~botanical-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~botanical-lean + <p> + [x3] + s:~starred-lean [Tier 3] |

#### (1) S145 (79v) L009 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`arexahl`** | **`dpedpaar`** | **`anahar`** | **`ppahlddr`** | **`haaahl`** | **`arexaal`** | **`arerpaaarlrer`** |
| **(3) Morph** | `arexahl<x>` | `dpedpaar<p>[x2]` | `anaha-r` | `ppahlddr<p>[x2]` | `haaah[x3]-l` | `a-rexaa<x>[x2]-l` | `arerpaaarlrer<p>[x3]` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_8/AGR:sfx` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Relational) + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + [x2] + s:~st… [Tier 3] | unlisted(Line-Final) + <p> + [x3] [Tier 3] |

#### (1) S145 (79v) L021 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`drp`** | **`iahl`** | **`iexaahl`** | **`aheapadro`** | **`edrrpaaar`** | **`aihxadddd`** | **`hlrpaaap`** | **`lexidd`** |
| **(3) Morph** | `d-rp` | `iah-l` | `iexaah<x>[x2]-l` | `aheapadro<p>` | `edrrpaaar<p>[x3]` | `aihxadddd<x>[x4]` | `h-lrpaaa<p>[x3]-p` | `le-xidd[x2]` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:LOCK: — line fina… + LOCK: — line initial… [Tier 2] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Relational) + <x> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + <p> + [x3] [Tier 3] | unlisted(Core) + <x> + [x4] [Tier 3] | p:~botanical-lean + unlisted(Core) + <p> + [x3] + s:~botanical-… [Tier 3] | p:~starred-lean + unlisted(Core) + [x2] [Tier 3] |

#### (1) S145 (79v) L027 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`riiahl`** | **`ranaar`** | **`rappad`** | **`eyahdl`** | **`exiddddagppaaaderxdal`** | **`errl`** | **`addl`** | **`anrl`** |
| **(3) Morph** | `riiahl[x2]` | `ranaa[x2]-r` | `r-appa<p>[x2]-d` | `e-yahd-l` | `exiddddagppaaaderxdal<x>[x4]` | `e-rr[x2]-l` | `add[x2]-l` | `a-nr-l` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_5/SEQ` | `POS_7/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_8/AGR:sfx` |
| **(5) Gloss** | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + unlisted(Citation) + <p> + [x2] + s:~sta… [Tier 2] | p:~starred-lean + unlisted(Relational) + s:~starred-lean [Tier 3] | unlisted(Core) + <x> + [x4] [Tier 3] | p:~starred-lean + LOCK: — line final ca… + [x2] + s:~starred-le… [Tier 2] | ~multi-plant + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + s:~starred-lean [Tier 3] |

#### (1) S145 (79v) L035 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`apial`** | **`ppenaarr`** | **`meppedo`** | **`eprnahl`** | **`idppiratadl`** | **`rddippidr`** | **`exdddd`** | **`eppaidr`** |
| **(3) Morph** | `a-pia-l` | `ppenaarr<p>[x2]` | `meppedo<p>[x2]` | `eprnahl<p>` | `idppiratadl<p>[x2]` | `rddippidr<p>[x2]` | `e-xdddd[x4]` | `e-paid<p>[x2]-r` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_2/AGR:pfx` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) + [x4] [Tier 3] | p:~starred-lean + unlisted(Operational) + <p> + [x2] + s:~starr… [Tier 3] |

#### (1) S145 (79v) L036 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`y`** | **`hir`** | **`arairraaahl`** | **`adaau`** | **`sppaayl`** | **`mixaahl`** | **`eppal`** | **`prir`** | **`aaadrd`** | **`eraaer`** | **`ekl`** |
| **(3) Morph** | `y` | `hir` | `arairraaahl[x3]` | `adaau[x2]` | `sppaayl<p>[x2]` | `mixaah<x>[x2]-l` | `epa<p>[x2]-l` | `prir` | `a-aadr[x3]-d` | `e-raae[x2]-r` | `ek-l` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~botanical-lean [Tier 3] | unlisted(Core) + [x3] [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Relational) + <x> + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S145 (79v) L043 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rfaahe`** | **`mikai`** | **`riaal`** | **`liglgpanahrg`** | **`dda`** | **`anaahar`** | **`urfadddd`** | **`aaadrd`** | **`aiadd`** |
| **(3) Morph** | `rfaahe<f>[x2]` | `mi-kai` | `r-iaa[x2]-l` | `liglgpanahrg<p>` | `dda[x2]` | `a-naaha[x2]-r` | `urfadddd<f>[x4]` | `a-aadr[x3]-d` | `a-iadd[x2]` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_8/AGR:pfx` |
| **(5) Gloss** | unlisted(Topic) + <f> + [x2] [Tier 3] | p:~starred-lean + unlisted(Core) [Tier 3] | p:LOCK: — line init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | unlisted(Core) + <f> + [x4] [Tier 3] | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] |

#### (1) S145 (79v) L045 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ler`** | **`anaaar`** | **`pfiaqaar`** | **`id`** | **`eder`** | **`hida`** | **`dgpida`** | **`er`** | **`fhxaahl`** | **`mipfia`** |
| **(3) Morph** | `le-r` | `anaaa[x3]-r` | `pfiaqaar<f>[x2]` | `id` | `ede-r` | `hid-a` | `d-gpid<p>-a` | `er` | `fhxaahl<x>[x2]` | `mi-pia<f>` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_5/AGR:frame` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~starred-lean + s:~starred-lean [Tier 3] | LOCK: — genre lock de… + [x3] + s:~starred-lean [Tier 2] | unlisted(Core) + <f> + [x2] [Tier 3] | ~bot-topic linked to… [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | ~botanical-lean + s:~starred-lean [Tier 3] | p:LOCK: — line fina… + unlisted(Core) + <p> + s:~starred-lean [Tier 2] | ~starred-lean [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + <f> [Tier 3] |

#### (1) S145 (79v) L050 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`mix`** | **`hl`** | **`ddppil`** | **`enil`** | **`ed`** | **`udr`** | **`odddd`** | **`lor`** | **`eddo`** | **`aieexane`** | **`hed`** | **`arir`** |
| **(3) Morph** | `mix` | `hl` | `d-dppi<p>[x2]-l` | `e-ni-l` | `ed` | `ud-r` | `oddd[x4]-d` | `lo-r` | `eddo[x2]` | `aieexane<x>[x2]` | `he-d` | `a-ri-r` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_7/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Core) [Tier 3] | LOCK: — line final ca… [Tier 2] | p:LOCK: — line fina… + unlisted(Relational) + <p> + [x2] + s:~s… [Tier 2] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Citation) + [x4] + s:~starred-lean [Tier 3] | unlisted(Linking) + s:~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S145 (79v) L052 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`dh`** | **`liaarar`** | **`lixaal`** | **`ddppadei`** | **`rexaaar`** | **`haaahl`** | **`anahl`** | **`ddeddor`** | **`enia`** |
| **(3) Morph** | `dh` | `li-aara[x2]-r` | `li-xaa[x2]-l` | `ddppadei<p>[x2]` | `r-exaaa<x>[x3]-r` | `haaah[x3]-l` | `anah-l` | `ddeddor[x2]` | `e-ni-a` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_5/SEQ` | `POS_4/AGR:pfx` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_3/SEQ` | `POS_2/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:~starred-lean + unlisted(Linking) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | p:LOCK: — line init… + ~starred-lean + <x> + [x3] + s:~starred-… [Tier 3] | unlisted(Relational) + [x3] + s:~starred-lean [Tier 3] | LOCK: — genre lock de… + s:~starred-lean [Tier 2] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S145 (folio 79v, genre `conduit_figures`, quill `Q1`) contains 344 total words across 54 extracted lines. This passage displays 12 representative lines (98 tokens; contexts: paragraph=12). Dominant POS classes: POS_3(40), POS_4(17), POS_5(9). Observed adjacent structural links: 13 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `lrpaaa` (2×), `naaha` (3×), `haaah` (2×), `iexaah` (2×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 11, Tier 3 = 87.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Longer interior clauses concentrate operational POS_2/POS_4/POS_5 roles and local low-edit transitions, consistent with a procedural sequence notation. Root glosses remain exploratory structural labels pending independent external anchors.

---

## P11: S158 (86v (part) (part of 85-86 foldout)) — Multi-Orientation Foldout — High-Density Conduit/Process Blocks & Margin Text

- **Group:** Conduit / Immersion Process · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q2` · **Full Page:** 797 words / 127 lines
- **Topic Stems:** `ddddd` (4×, TF-IDF 16.417), `eh` (6×, TF-IDF 16.302), `rdad` (4×, TF-IDF 16.101), `eredd` (5×, TF-IDF 15.16), `rd` (7×, TF-IDF 14.815), `di` (6×, TF-IDF 13.794)

#### (1) S158 (86v (part) (part of 85-86 foldout)) L126 [diagram_label]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`id`** | **`aaar`** |
| **(3) Morph** | `id` | `aaar[x3]` |
| **(4) POS/Role** | `POS_6/INIT\|@margin_tag` | `POS_3/SEQ\|@margin_tag` |
| **(5) Gloss** | ~bot-topic linked to… [Tier 3] | ~multi-plant + [x3] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L000 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`rrrrir`** | **`aiahl`** | **`adaarrd`** | **`eride`** | **`edleniiidddae`** | **`ere`** | **`daddd`** | **`edddio`** | **`iddid`** | **`iddt`** | **`url`** |
| **(3) Morph** | `r-rrri[x4]-r` | `aiahl` | `adaarrd[x2]` | `erid-e` | `edleniiidddae[x3]` | `e-re` | `d-addd[x3]` | `e-dddio[x3]` | `iddid[x2]` | `iddt[x2]` | `ur-l` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + unlisted(Linking) + [x4] + s:~starred-le… [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + [x3] [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:LOCK: — line fina… + unlisted(Core) + [x3] [Tier 2] | p:~starred-lean + unlisted(Operational) + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`adda`** | **`adrcedrr`** | **`erfir`** | **`dne`** | **`heddor`** | **`reea`** | **`dertnasr`** | **`fddr`** | **`ur`** | **`dd`** | **`dit`** | **`adraiyunii`** |
| **(3) Morph** | `add[x2]-a` | `adrcedrr[x2]` | `e-rfir<f>` | `d-ne` | `h-eddo[x2]-r` | `reea[x2]` | `dertnasr<t>` | `fddr[x2]` | `ur` | `dd[x2]` | `dit` | `adraiyunii[x2]` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_5/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~multi-plant + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) + <f> [Tier 3] | p:LOCK: — line fina… + LOCK: — genre lock bo… [Tier 2] | p:~botanical-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + <t> [Tier 2] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean [Tier 3] | LOCK: — line final ca… + [x2] [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L012 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`reaiidhdd`** | **`hrdddo`** | **`ia`** | **`ddd`** | **`aiaad`** | **`ridr`** | **`anaaea`** | **`arexiaayam`** | **`ri`** | **`adie`** | **`diy`** | **`ddeedd`** |
| **(3) Morph** | `reaiidhdd[x2]` | `h-rd[x3]-ddo` | `ia` | `ddd[x3]` | `a-iaa[x2]-d` | `rid-r` | `a-naae[x2]-a` | `arexiaayam<x>[x2]` | `ri` | `adi-e` | `d-iy` | `d-deed[x2]-d` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_5/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_7/AGR:pfx` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | p:~botanical-lean + LOCK: — line initial… + [x3] + s:~starred-l… [Tier 2] | ~bot-topic linked to… [Tier 3] | ~starred-lean + [x3] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | ~starred-lean [Tier 3] | ~multi-plant + s:~starred-lean [Tier 3] | p:LOCK: — line fina… + LOCK: — line initial… [Tier 2] | p:LOCK: — line fina… + unlisted(Citation) + [x2] + s:~starred-l… [Tier 2] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L013 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`hiddd`** | **`enia`** | **`exaddd`** | **`lxidad`** | **`ulxiddh`** | **`ppaahar`** | **`eraaer`** | **`eea`** | **`iddu`** | **`erfdrnm`** | **`ii`** | **`e`** |
| **(3) Morph** | `hiddd[x3]` | `e-ni-a` | `e-xaddd[x3]` | `lxidad<x>` | `ulxiddh<x>[x2]` | `paaha<p>[x2]-r` | `e-raae[x2]-r` | `e-ea[x2]` | `iddu[x2]` | `erfdrnm<f>` | `ii[x2]` | `e` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_2/SEQ` | `POS_2/AGR:pfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_2/AGR:sfx` | `POS_2/AGR:pfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Core) + [x3] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x3] [Tier 2] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Linking) + <p> + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | ~starred-lean + [x2] [Tier 3] | unlisted(Core) + <f> [Tier 3] | LOCK: — line initial… + [x2] [Tier 2] | unlisted(Topic) [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L020 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`edadaerdamhadddu`** | **`eraaal`** | **`anai`** | **`anaxaar`** | **`ode`** | **`pad`** | **`epfl`** | **`rrci`** | **`e`** | **`aido`** | **`erxaahl`** |
| **(3) Morph** | `edadaerdamhadddu[x3]` | `e-raaa[x3]-l` | `a-nai` | `anaaa<x>[x2]-r` | `od-e` | `pa-d` | `e-pl<f>` | `r-rc[x2]-i` | `e` | `a-ido` | `e-raah<x>[x2]-l` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_4/SEQ` | `POS_8/SEQ` | `POS_5/SEQ` | `POS_1/SEQ` | `POS_7/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_8/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x3] [Tier 3] | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | LOCK: — genre lock de… + <x> + [x2] + s:~starred-lean [Tier 2] | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) + <f> [Tier 3] | p:LOCK: — line init… + ~starred-lean + [x2] + s:LOCK: — line fi… [Tier 3] | unlisted(Topic) [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + <x> + [x2] + s:~star… [Tier 2] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L025 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`epriddo`** | **`ei`** | **`arddd`** | **`uprer`** | **`aaemed`** | **`anaerl`** | **`arexer`** | **`aaaae`** | **`dddhmdddu`** | **`eddu`** |
| **(3) Morph** | `eri<p>[x2]-ddo` | `ei` | `a-rddd[x3]` | `uprer<p>` | `aaemed[x2]` | `a-naer-l` | `a-rexe<x>-r` | `a-aaae[x4]` | `dddhmdddu[x3]` | `eddu[x2]` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_1/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_8/AGR:pfx` | `POS_8/AGR:pfx` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + s:~starred-l… [Tier 3] | p:~starred-lean + ~multi-plant + [x4] [Tier 3] | unlisted(Core) + [x3] [Tier 3] | ~starred-lean + [x2] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L028 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`hadddd`** | **`arddd`** | **`aniadd`** | **`diidhad`** | **`anehl`** | **`repiae`** | **`eapneie`** | **`eid`** | **`addddo`** | **`hadddedag`** |
| **(3) Morph** | `haddd[x4]-d` | `a-rddd[x3]` | `aniadd[x2]` | `d-iidha[x2]-d` | `a-neh-l` | `r-epia<p>-e` | `eapneie<p>` | `e-id` | `add[x4]-ddo` | `hadddedag[x3]` |
| **(4) POS/Role** | `POS_7/INIT\|¶INIT` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~starred-lean + [x4] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:LOCK: — line fina… + unlisted(Citation) + [x2] + s:~starred-l… [Tier 2] | p:~starred-lean + ~botanical-lean + s:~starred-lean [Tier 3] | p:LOCK: — line init… + unlisted(Core) + <p> + s:~starred-lean [Tier 2] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~bot-topic linked to… [Tier 3] | ~multi-plant + [x4] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L029 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`raner`** | **`ad`** | **`aaed`** | **`iddd`** | **`erdadd`** | **`anaddd`** | **`saireid`** | **`adrdddr`** | **`ehid`** | **`eide`** | **`errir`** | **`ddre`** |
| **(3) Morph** | `r-ane-r` | `ad` | `aae[x2]-d` | `iddd[x3]` | `e-rdad[x2]-d` | `anaddd[x3]` | `saireid` | `adrdddr[x3]` | `e-hid` | `e-ide` | `erri[x2]-r` | `ddre[x2]` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_2/AGR:frame` | `POS_5/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | ~bot-topic linked to… [Tier 3] | LOCK: — genre lock bo… + [x2] + s:~starred-lean [Tier 2] | ~starred-lean + [x3] [Tier 3] | p:~starred-lean + unlisted(Citation) + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + [x3] [Tier 3] | p:~starred-lean + ~botanical-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L052 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`hidderd`** | **`iddeadaxteirrprddddi`** | **`eppadedu`** | **`anhddr`** | **`id`** | **`idde`** | **`a`** | **`inaa`** | **`ii`** | **`oe`** | **`p`** |
| **(3) Morph** | `hidderd[x2]` | `iddeadaxteirrprddddi<x>[x4]` | `e-ppad<p>[x2]-edu` | `a-nhddr[x2]` | `id` | `idde[x2]` | `a` | `inaa[x2]` | `ii[x2]` | `oe` | `p` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + <x> + [x4] [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] | ~bot-topic linked to… [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] | LOCK: — line initial… + [x2] [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L059 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ardr`** | **`r`** | **`r`** | **`d`** | **`rodhaiaag`** | **`hddtppaaifdr`** | **`ddeamndg`** | **`readdddd`** | **`ed`** | **`dddnquhl`** |
| **(3) Morph** | `a-rd-r` | `r` | `r` | `d` | `rodhaiaag[x2]` | `hddtppaaifdr<t>[x2]` | `ddeamndg[x2]` | `readddd[x5]-d` | `ed` | `dddnquhl[x3]` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_1/SEQ` | `POS_1/REP` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + LOCK: — line initial… + s:~starred-lean [Tier 2] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + <t> + [x2] [Tier 2] | unlisted(Core) + [x2] [Tier 3] | unlisted(Citation) + [x5] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] |

#### (1) S158 (86v (part) (part of 85-86 foldout)) L061 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`ds`** | **`ranaahl`** | **`aiiahad`** | **`rexaaar`** | **`anaehidr`** | **`exanay`** |
| **(3) Morph** | `ds` | `r-anaah[x2]-l` | `aiiahad[x2]` | `r-exaaa<x>[x3]-r` | `a-naehid-r` | `exanay<x>` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_8/AGR:sfx` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:LOCK: — line init… + LOCK: — genre lock de… + [x2] + s:~starr… [Tier 2] | unlisted(Core) + [x2] [Tier 3] | p:LOCK: — line init… + ~starred-lean + <x> + [x3] + s:~starred-… [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + s:~starred-lean [Tier 3] | unlisted(Line-Final) + <x> [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S158 (folio 86v (part) (part of 85-86 foldout), genre `dense_text_starred`, quill `Q2`) contains 797 total words across 127 extracted lines. This passage displays 12 representative lines (119 tokens; contexts: diagram_label=1, paragraph=11). Dominant POS classes: POS_3(44), POS_1(19), POS_6(12). Observed adjacent structural links: 8 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 1 exact repetitions (REP). Highest TF-IDF topic stems on page: `ddddd` (4×), `eh` (6×), `rdad` (4×), `eredd` (5×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 20, Tier 3 = 99.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Longer interior clauses concentrate operational POS_2/POS_4/POS_5 roles and local low-edit transitions, consistent with a procedural sequence notation. Root glosses remain exploratory structural labels pending independent external anchors.

---

## P12: S205 (115v) — Star-Indexed Dense Recipe Folio — Q0-Hand Sequential Entries

- **Group:** Star-Indexed Recipe · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q0` · **Full Page:** 410 words / 50 lines
- **Topic Stems:** `gfaahl` (3×, TF-IDF 11.066), `eranah` (3×, TF-IDF 8.987), `anaha` (3×, TF-IDF 8.912), `rana` (4×, TF-IDF 8.803), `ki` (3×, TF-IDF 8.318), `ra` (4×, TF-IDF 7.783)

#### (1) S205 (115v) L000 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`sdii`** | **`ppadahe`** | **`dtxiahl`** | **`orixaan`** | **`adppaddcq`** | **`riprah`** | **`aripdd`** | **`up`** | **`eriddu`** | **`mrpphdidd`** | **`er`** | **`redddder`** |
| **(3) Morph** | `sdii[x2]` | `ppadahe<p>[x2]` | `dtxiahl<t>` | `orixaan<x>[x2]` | `adppaddcq<p>[x2]` | `riprah<p>` | `a-ridd<p>[x2]` | `up` | `e-ri[x2]-ddu` | `mrpphdidd<p>[x2]` | `er` | `r-edddde[x4]-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <t> [Tier 2] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean [Tier 3] | p:LOCK: — line init… + unlisted(Linking) + [x4] + s:~starred-le… [Tier 2] |

#### (1) S205 (115v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`deprdeaaehad`** | **`lixaaad`** | **`arpreahdgarlprcrr`** | **`ler`** | **`anuhodrdd`** | **`irexachl`** | **`rrrrir`** | **`exaahe`** | **`xiar`** |
| **(3) Morph** | `deprdeaaehad<p>[x2]` | `li-xaaad[x3]` | `arpreahdgarlprcrr<p>[x2]` | `le-r` | `anuhodrdd[x2]` | `i-rexach<x>-l` | `r-rrri[x4]-r` | `exaah<x>[x2]-e` | `xia-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + unlisted(Relational) + <x> + s:~starred-lean [Tier 3] | p:LOCK: — line init… + unlisted(Linking) + [x4] + s:~starred-le… [Tier 2] | ~starred-lean + <x> + [x2] + s:~starred-lean [Tier 3] | LOCK: — genre lock de… + s:~starred-lean [Tier 2] |

#### (1) S205 (115v) L005 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ranahar`** | **`ehiddor`** | **`anhddr`** | **`arexaihii`** | **`lirpiddr`** | **`arepded`** | **`aiaae`** | **`eppaahl`** | **`aaerxiddu`** | **`ir`** |
| **(3) Morph** | `r-anaha-r` | `e-hiddo[x2]-r` | `a-nhddr[x2]` | `arexaihii<x>[x2]` | `li-ridd<p>[x2]-r` | `arepded<p>` | `a-iaae[x2]` | `e-paahl<p>[x2]` | `aaerxiddu<x>[x2]` | `ir` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_2/AGR:sfx` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock bo… + [x2] + s:~starred-le… [Tier 2] | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + <p> + [x2] [Tier 2] | unlisted(Core) + <x> + [x2] [Tier 3] | ~starred-lean [Tier 3] |

#### (1) S205 (115v) L008 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`prededea`** | **`anaeh`** | **`aiaaaer`** | **`eraaaer`** | **`epprinhe`** | **`mngper`** | **`rpaaacsr`** |
| **(3) Morph** | `prededea` | `a-naeh` | `a-iaaae[x3]-r` | `eraaae[x3]-r` | `epprinhe<p>[x2]` | `mngper<p>` | `rpaaacsr<p>[x3]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_8/AGR:pfx` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x3] + s:~starred-… [Tier 3] | unlisted(Linking) + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Line-Final) + <p> + [x3] [Tier 3] |

#### (1) S205 (115v) L016 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ni`** | **`pper`** | **`anaahar`** | **`aneapfaad`** | **`reextaahl`** | **`apiexaenl`** | **`rrair`** | **`aeido`** |
| **(3) Morph** | `ni` | `per<p>[x2]` | `a-naaha[x2]-r` | `aneapfaad<p>[x2]` | `reextaahl<x>[x2]` | `apiexaenl<p>` | `r-rair[x2]` | `ae-ido` |
| **(4) POS/Role** | `POS_6/INIT\|¶INIT` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | ~starred-lean [Tier 3] | ~starred-lean + <p> + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:LOCK: — line init… + unlisted(Line-Final) + [x2] [Tier 2] | ~botanical-lean + s:~starred-lean [Tier 3] |

#### (1) S205 (115v) L023 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ye`** | **`gfanahl`** | **`anirppaahl`** | **`dxianhl`** | **`aaaai`** | **`red`** | **`oaaa`** | **`adddo`** | **`eppoiahl`** | **`ipippnahhl`** | **`rad`** |
| **(3) Morph** | `ye` | `gfanahl<f>` | `anirppaahl<p>[x2]` | `dxianhl<x>` | `aaaa[x4]-i` | `re-d` | `oaa[x3]-a` | `adddo[x3]` | `eppoiahl<p>[x2]` | `ipippnahhl<p>[x2]` | `rad` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… [Tier 2] | unlisted(Core) + <f> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <x> [Tier 3] | ~starred-lean + [x4] + s:LOCK: — line fina… [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + [x3] + s:~starred-lean [Tier 3] | ~multi-plant + [x3] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean [Tier 3] |

#### (1) S205 (115v) L024 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ryr`** | **`aiddor`** | **`anahiido`** | **`mixaahad`** | **`aeehido`** | **`uxahldq`** | **`iexaahl`** | **`mikoahdg`** | **`lerpadr`** | **`rera`** |
| **(3) Morph** | `ry-r` | `a-iddo[x2]-r` | `anahi[x2]-ido` | `mi-xaaha[x2]-d` | `aeehido[x2]` | `uxahldq<x>` | `iexaah<x>[x2]-l` | `mikoahdg<k>` | `le-rad<p>-r` | `r-era` |
| **(4) POS/Role** | `POS_5/INIT` | `POS_8/AGR:sfx` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — line final ca… + s:~starred-lean [Tier 2] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Relational) + <x> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <k> [Tier 3] | p:~starred-lean + ~starred-lean + <p> + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean [Tier 3] |

#### (1) S205 (115v) L026 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`sre`** | **`eranae`** | **`anaa`** | **`hl`** | **`mngfaieppil`** | **`aedo`** | **`anaaaar`** | **`aafanaeh`** | **`prar`** | **`anepaahlrreparddii`** |
| **(3) Morph** | `sr-e` | `e-rana-e` | `anaa[x2]` | `hl` | `mngfaieppil<f>[x2]` | `a-edo` | `anaaaa[x4]-r` | `aafanaeh<f>[x2]` | `p-ra-r` | `anepaahlrreparddii<p>[x2]` |
| **(4) POS/Role** | `POS_6/INIT` | `POS_2/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Line-Final) + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | LOCK: — line final ca… [Tier 2] | unlisted(Core) + <f> + [x2] [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) [Tier 3] | ~multi-plant + [x4] + s:~starred-lean [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | p:LOCK: — para init… + ~bot-topic linked to… + s:~starred-lean [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S205 (115v) L033 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`penhide`** | **`eraaorfl`** | **`daaer`** | **`emdraair`** | **`aiaal`** | **`rerida`** | **`anaxl`** | **`rehidq`** | **`epandpur`** | **`erpir`** |
| **(3) Morph** | `penhide` | `eraaorfl<f>[x2]` | `d-aae[x2]-r` | `emdraair[x2]` | `a-iaa[x2]-l` | `r-erid-a` | `a-nax-l` | `rehidq` | `epandpur<p>` | `eri<p>-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Core) + <f> + [x2] [Tier 3] | p:LOCK: — line fina… + LOCK: — genre lock bo… + [x2] + s:~starr… [Tier 2] | unlisted(Core) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) + <p> [Tier 3] | ~starred-lean + <p> + s:~starred-lean [Tier 3] |

#### (1) S205 (115v) L034 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`exadrer`** | **`ekir`** | **`anahir`** | **`dereiaal`** | **`rpfaahl`** | **`ieal`** | **`aaagrahl`** | **`anaaal`** | **`xaaehidrd`** |
| **(3) Morph** | `e-xadre-r` | `e-ki-r` | `anahi-r` | `dereiaal[x2]` | `r-pfaah<f>[x2]-l` | `iea-l` | `aaagrahl[x3]` | `anaaa[x3]-l` | `xaaehidrd[x2]` |
| **(4) POS/Role** | `POS_2/INIT` | `POS_2/AGR:frame` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + s:~starred-lean [Tier 2] | unlisted(Linking) + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | p:LOCK: — line init… + unlisted(Relational) + <f> + [x2] + s:~s… [Tier 2] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) + [x3] [Tier 3] | LOCK: — genre lock de… + [x3] + s:~starred-lean [Tier 2] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S205 (115v) L037 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`enea`** | **`anaa`** | **`exar`** | **`aeaerpfaddu`** | **`anaaea`** | **`eaaaad`** | **`eranae`** | **`aidu`** | **`anaudel`** | **`reil`** |
| **(3) Morph** | `ene-a` | `anaa[x2]` | `e-xar` | `aeaerpfaddu<p>[x2]` | `a-naae[x2]-a` | `e-aaaad[x4]` | `e-rana-e` | `a-idu` | `anaudel` | `r-ei-l` |
| **(4) POS/Role** | `POS_3/INIT` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_2/SEQ` | `POS_2/AGR:pfx` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | ~starred-lean + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x4] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… [Tier 3] | unlisted(Core) [Tier 3] | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S205 (115v) L039 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`d`** | **`ppenae`** | **`ener`** | **`enappidd`** | **`erppaae`** | **`drpriahed`** | **`rppaahl`** | **`adtidhifld`** | **`er`** | **`rkiar`** |
| **(3) Morph** | `d` | `ppenae<p>[x2]` | `ener` | `enappidd<p>[x2]` | `erppaae<p>[x2]` | `drpriahed<p>` | `r-paahl<p>[x2]` | `adtidhifld<t>` | `er` | `r-kia-r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~starred-lean + <p> + [x2] [Tier 3] | LOCK: — genre lock bo… [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:LOCK: — line init… + LOCK: — genre lock de… + <p> + [x2] [Tier 2] | unlisted(Core) + <t> [Tier 2] | ~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + s:~starred-lean [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S205 (folio 115v, genre `dense_text_starred`, quill `Q0`) contains 410 total words across 50 extracted lines. This passage displays 12 representative lines (116 tokens; contexts: paragraph=12). Dominant POS classes: POS_3(57), POS_5(15), POS_8(12). Observed adjacent structural links: 9 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `gfaahl` (3×), `eranah` (3×), `anaha` (3×), `rana` (4×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 19, Tier 3 = 97.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Dense line-bounded packets open with POS_1 topic initiators, cycle through POS_3/POS_2/POS_5 interior frames, and close on POS_6 cadences—matching the 4-stage paragraph discourse schema. Any botanical-entry pairing remains a distributional working hypothesis.

---

## P13: S206 (116r) — Star-Indexed Dense Recipe Folio — Q1-Hand Closing Recipe Catalog

- **Group:** Star-Indexed Recipe · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q1` · **Full Page:** 486 words / 61 lines
- **Topic Stems:** `eaa` (5×, TF-IDF 14.391), `idu` (4×, TF-IDF 11.842), `an` (5×, TF-IDF 11.425), `ir` (5×, TF-IDF 10.462), `ar` (5×, TF-IDF 10.256), `xaa` (3×, TF-IDF 9.896)

#### (1) S206 (116r) L000 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`ii`** | **`c`** |
| **(3) Morph** | `ii[x2]` | `c` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — line initial… + [x2] [Tier 2] | unlisted(Topic) [Tier 3] |

#### (1) S206 (116r) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 |
|---|---|---|---|---|---|---|
| **(2) Text** | **`ppaapig`** | **`aaaar`** | **`lixiddo`** | **`eppii`** | **`n`** | **`nm`** |
| **(3) Morph** | `ppaapig<p>[x2]` | `a-aaar[x4]` | `li-xiddo[x2]` | `e-ppii<p>[x2]` | `n` | `nm` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | p:~starred-lean + ~multi-plant + [x4] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | p:~starred-lean + unlisted(Operational) + <p> + [x2] [Tier 3] | unlisted(Line-Final) [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S206 (116r) L007 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`aidu`** | **`erriahar`** | **`aaahl`** | **`emfal`** | **`aaahl`** | **`rpareddsd`** | **`epaal`** | **`eppaam`** |
| **(3) Morph** | `a-idu` | `e-rriaha[x2]-r` | `aaah[x3]-l` | `e-ma<f>-l` | `aaah[x3]-l` | `rpareddsd<p>[x2]` | `e-paa[x2]-l` | `eppaam<p>[x2]` |
| **(4) POS/Role** | `POS_8/INIT` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_4/AGR:sfx` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~bot-topic linked to… [Tier 3] | p:~starred-lean + unlisted(Operational) + [x2] + s:~starred-lean [Tier 3] | ~multi-plant + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Relational) + <f> + s:~starred-lean [Tier 3] | ~multi-plant + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) + <p> + [x2] [Tier 3] |

#### (1) S206 (116r) L011 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`di`** | **`an`** | **`ru`** | **`eaaaal`** | **`e`** | **`iaag`** | **`mippmahd`** | **`ihai`** | **`yodduaaaahg`** | **`aprerdyppaer`** | **`eapnard`** |
| **(3) Morph** | `di` | `an` | `ru` | `eaaaa[x4]-l` | `e` | `i-aag[x2]` | `mippmahd<p>[x2]` | `ihai` | `yodduaaaahg[x4]` | `aprerdyppaer<p>[x2]` | `eapnard<p>` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_4/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… [Tier 2] | LOCK: — genre lock bo… [Tier 2] | unlisted(Line-Final) [Tier 3] | unlisted(Relational) + [x4] + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | p:~starred-lean + unlisted(Core) + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Line-Final) [Tier 3] | unlisted(Core) + [x4] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Line-Final) + <p> [Tier 3] |

#### (1) S206 (116r) L012 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ir`** | **`idddaiahr`** | **`pirp`** | **`ahl`** | **`eppaeaa`** | **`peppadduilxdhad`** | **`rxaahl`** | **`etanahdl`** | **`erxaddu`** | **`iril`** |
| **(3) Morph** | `ir` | `i-dddaiah[x3]-r` | `pirp` | `a-hl` | `e-ppaea<p>[x2]-a` | `peppadduilxdhad<p>[x2]` | `raah<x>[x2]-l` | `etanahdl<t>` | `e-ra<x>[x2]-ddu` | `i-ri-l` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` |
| **(5) Gloss** | ~starred-lean [Tier 3] | p:~starred-lean + unlisted(Linking) + [x3] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + LOCK: — line final ca… [Tier 2] | p:~starred-lean + unlisted(Operational) + <p> + [x2] + s:~starr… [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | LOCK: — genre lock de… + <x> + [x2] + s:~starred-lean [Tier 2] | unlisted(Core) + <t> [Tier 2] | p:~starred-lean + ~bot-topic linked to… + <x> + [x2] + s:~starr… [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] |

#### (1) S206 (116r) L025 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`aeai`** | **`anail`** | **`reai`** | **`aaahad`** | **`hrfadmd`** | **`ixadredu`** | **`e`** | **`l`** | **`eppal`** | **`id`** | **`anaaaar`** | **`l`** | **`ha`** |
| **(3) Morph** | `a-eai` | `a-nai-l` | `r-eai` | `aaahad[x3]` | `hrfadmd<f>` | `ixadr<x>-edu` | `e` | `l` | `epa<p>[x2]-l` | `id` | `anaaaa[x4]-r` | `l` | `ha` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_8/AGR:pfx` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_6/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean [Tier 3] | ~multi-plant + [x3] [Tier 3] | unlisted(Core) + <f> [Tier 3] | unlisted(Core) + <x> + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | ~bot-topic linked to… [Tier 3] | ~multi-plant + [x4] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | ~botanical-lean [Tier 3] |

#### (1) S206 (116r) L026 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`iaadeiad`** | **`raii`** | **`aneddd`** | **`ar`** | **`xaai`** | **`aniahl`** | **`mhkaahdr`** | **`anaaadrq`** | **`iddd`** | **`irl`** | **`eraddu`** | **`ir`** |
| **(3) Morph** | `iaadeiad[x2]` | `raii[x2]` | `aneddd[x3]` | `ar` | `xaa[x2]-i` | `aniahl` | `mhkaahdr<k>[x2]` | `anaaadrq[x3]` | `iddd[x3]` | `ir-l` | `era[x2]-ddu` | `ir` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] | ~multi-plant [Tier 3] | LOCK: — genre lock de… + [x2] + s:LOCK: — line fina… [Tier 2] | unlisted(Core) [Tier 3] | unlisted(Core) + <k> + [x2] [Tier 3] | unlisted(Core) + [x3] [Tier 3] | ~starred-lean + [x3] [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] |

#### (1) S206 (116r) L030 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`eaal`** | **`riaal`** | **`aiehl`** | **`eriiu`** | **`erxaaar`** | **`xiddu`** | **`napcadaoad`** | **`iiea`** | **`l`** | **`pirpad`** | **`dddid`** |
| **(3) Morph** | `eaa[x2]-l` | `r-iaa[x2]-l` | `aieh-l` | `eriiu[x2]` | `erxaaa<x>[x3]-r` | `xiddu[x2]` | `napcadaoad<p>` | `i-iea[x2]` | `l` | `p-irpa<p>-d` | `d-ddid[x3]` |
| **(4) POS/Role** | `POS_4/INIT\|¶INIT` | `POS_4/AGR:sfx` | `POS_4/AGR:sfx` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:LOCK: — line init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Relational) + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Linking) + <x> + [x3] + s:~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~starred-lean + [x2] [Tier 3] | unlisted(Core) [Tier 3] | p:LOCK: — para init… + unlisted(Citation) + <p> + s:~starred-le… [Tier 2] | p:LOCK: — line fina… + ~starred-lean + [x3] [Tier 3] |

#### (1) S206 (116r) L035 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`iir`** | **`ir`** | **`lr`** | **`appner`** | **`dyidu`** | **`ederpil`** | **`rpanal`** | **`errl`** | **`iaaad`** | **`a`** | **`dpparadhrd`** |
| **(3) Morph** | `ii[x2]-r` | `ir` | `lr` | `a-ppne<p>[x2]-r` | `dy-idu` | `ederpil<p>` | `r-pana-l` | `e-rr[x2]-l` | `i-aaad[x3]` | `a` | `dpparadhrd<p>[x2]` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_4/AGR:sfx` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | LOCK: — line initial… + [x2] + s:~starred-lean [Tier 2] | ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <p> + [x2] + s:~st… [Tier 3] | ~botanical-lean + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:LOCK: — line init… + unlisted(Relational) + s:~starred-lean [Tier 2] | p:~starred-lean + LOCK: — line final ca… + [x2] + s:~starred-le… [Tier 2] | p:~starred-lean + ~starred-lean + [x3] [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S206 (116r) L036 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`xaal`** | **`iadradail`** | **`lid`** | **`iadu`** | **`anaag`** | **`u`** | **`rana`** | **`ar`** | **`hanal`** | **`p`** |
| **(3) Morph** | `xaa[x2]-l` | `iadradail` | `li-d` | `i-adu` | `anaag[x2]` | `u` | `rana` | `ar` | `h-ana-l` | `p` |
| **(4) POS/Role** | `POS_4/INIT\|¶INIT` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_4/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — genre lock de… + [x2] + s:~starred-lean [Tier 2] | unlisted(Core) [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Core) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Line-Final) [Tier 3] | ~starred-lean [Tier 3] | ~multi-plant [Tier 3] | p:~botanical-lean + ~multi-plant + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S206 (116r) L050 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`eap`** | **`aaddd`** | **`iaehtir`** | **`mixaddu`** | **`odahqiaq`** | **`exaddd`** | **`ael`** | **`eaal`** | **`or`** | **`rdddo`** | **`iad`** |
| **(3) Morph** | `e-ap` | `a-addd[x3]` | `iaehtir<t>` | `mi-xa[x2]-ddu` | `odahqiaq` | `e-xaddd[x3]` | `ae-l` | `eaa[x2]-l` | `or` | `rd[x3]-ddo` | `iad` |
| **(4) POS/Role** | `POS_2/INIT\|¶INIT` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_4/AGR:frame` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~botanical-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x3] [Tier 3] | unlisted(Core) + <t> [Tier 2] | p:~starred-lean + unlisted(Core) + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x3] [Tier 2] | ~botanical-lean + s:~starred-lean [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | LOCK: — line initial… + [x3] + s:~starred-lean [Tier 2] | unlisted(Line-Final) [Tier 3] |

#### (1) S206 (116r) L055 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`efexaraag`** | **`eaaehl`** | **`mixsda`** | **`exsdryeruxal`** | **`a`** | **`pai`** | **`erfaaar`** | **`u`** | **`eppad`** | **`eppad`** | **`i`** |
| **(3) Morph** | `efexaraag<f>[x2]` | `e-aaeh[x2]-l` | `mi-xsd-a` | `exsdryeruxal<x>` | `a` | `pai` | `erfaaar<f>[x3]` | `u` | `e-ppad<p>[x2]` | `e-ppad<p>[x2]` | `i` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_2/SEQ` | `POS_2/REP` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <f> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Core) + s:~starred-lean [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) + <f> + [x3] [Tier 3] | unlisted(Line-Final) [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] [Tier 3] | unlisted(Topic) [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S206 (folio 116r, genre `dense_text_starred`, quill `Q1`) contains 486 total words across 61 extracted lines. This passage displays 12 representative lines (116 tokens; contexts: paragraph=12). Dominant POS classes: POS_3(44), POS_4(19), POS_1(17). Observed adjacent structural links: 7 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 1 exact repetitions (REP). Highest TF-IDF topic stems on page: `eaa` (5×), `idu` (4×), `an` (5×), `ir` (5×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 16, Tier 3 = 100.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Dense line-bounded packets open with POS_1 topic initiators, cycle through POS_3/POS_2/POS_5 interior frames, and close on POS_6 cadences—matching the 4-stage paragraph discourse schema. Any botanical-entry pairing remains a distributional working hypothesis.

---

## P14: S199 (112v) — Compound Multi-Stem Starred Recipe Entry (Highest Botanical Topic-Stem Overlap)

- **Group:** Star-Indexed Recipe · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q0` · **Full Page:** 461 words / 78 lines
- **Topic Stems:** `ido` (3×, TF-IDF 8.882), `xedd` (2×, TF-IDF 8.497), `ir` (5×, TF-IDF 8.37), `iddd` (3×, TF-IDF 8.151), `iara` (2×, TF-IDF 8.051), `er` (6×, TF-IDF 7.984)

#### (1) S199 (112v) L076 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`iru`** |
| **(3) Morph** | `iru` |
| **(4) POS/Role** | `POS_6/INIT\|@margin_tag` |
| **(5) Gloss** | unlisted(Line-Final) [Tier 3] |

#### (1) S199 (112v) L077 [diagram_label]
| Tier | W1 |
|---|---|
| **(2) Text** | **`emixaaag`** |
| **(3) Morph** | `emixaaag<x>[x3]` |
| **(4) POS/Role** | `POS_3/INIT\|@margin_tag` |
| **(5) Gloss** | unlisted(Core) + <x> + [x3] [Tier 3] |

#### (1) S199 (112v) L000 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`aaair`** | **`aneddd`** | **`ru`** | **`d`** | **`e`** | **`daerd`** | **`praaer`** | **`eppaierr`** | **`irir`** | **`aedr`** | **`idm`** |
| **(3) Morph** | `a-aai[x3]-r` | `aneddd[x3]` | `ru` | `d` | `e` | `d-aer-d` | `p-raae[x2]-r` | `eppaierr<p>[x2]` | `i-ri-r` | `aed-r` | `i-dm` |
| **(4) POS/Role** | `POS_8/INIT\|¶INIT` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_1/SEQ` | `POS_7/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_5/AGR:sfx` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~multi-plant + [x3] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] | unlisted(Line-Final) [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Topic) [Tier 3] | p:LOCK: — line fina… + ~starred-lean + s:~starred-lean [Tier 3] | p:LOCK: — para init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | ~botanical-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] |

#### (1) S199 (112v) L001 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`diddd`** | **`er`** | **`ee`** | **`eppiaenl`** | **`mixaal`** | **`uxida`** | **`apuxadr`** | **`epraer`** | **`uaae`** | **`edadddo`** |
| **(3) Morph** | `d-iddd[x3]` | `er` | `ee[x2]` | `eppiaenl<p>[x2]` | `mi-xaa[x2]-l` | `uxida<x>` | `apuxadr<p>` | `e-prae-r` | `uaae[x2]` | `e-dad[x3]-ddo` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` |
| **(5) Gloss** | p:LOCK: — line fina… + ~starred-lean + [x3] [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean + [x2] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | p:~starred-lean + LOCK: — genre lock de… + [x2] + s:~starred-le… [Tier 2] | unlisted(Core) + <x> [Tier 3] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | unlisted(Topic) + [x2] [Tier 3] | p:~starred-lean + ~multi-plant + [x3] + s:~starred-lean [Tier 3] |

#### (1) S199 (112v) L006 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`reea`** | **`praa`** | **`eaaaad`** | **`mixihl`** | **`eadda`** | **`iddd`** | **`dgpiid`** | **`hpianh`** | **`agpaae`** |
| **(3) Morph** | `reea[x2]` | `praa[x2]` | `e-aaaad[x4]` | `mi-xih-l` | `eadd[x2]-a` | `iddd[x3]` | `d-gpii<p>[x2]-d` | `hpianh<p>` | `a-gpaa<p>[x2]-e` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_7/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Topic) + [x2] [Tier 3] | p:~starred-lean + ~starred-lean + [x4] [Tier 3] | p:~starred-lean + unlisted(Relational) + s:~starred-lean [Tier 3] | LOCK: — genre lock de… + [x2] + s:~starred-lean [Tier 2] | ~starred-lean + [x3] [Tier 3] | p:LOCK: — line fina… + unlisted(Citation) + <p> + [x2] + s:~sta… [Tier 2] | unlisted(Core) + <p> [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] |

#### (1) S199 (112v) L012 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`eraaal`** | **`apexal`** | **`rehl`** | **`anaaea`** | **`eanea`** | **`iddu`** | **`arr`** | **`rm`** |
| **(3) Morph** | `e-raaa[x3]-l` | `a-pexa<x>-l` | `reh-l` | `a-naae[x2]-a` | `e-anea` | `iddu[x2]` | `a-rr[x2]` | `rm` |
| **(4) POS/Role** | `POS_4/INIT` | `POS_8/AGR:sfx` | `POS_4/AGR:sfx` | `POS_8/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~starred-lean + [x3] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + <x> + s:~starred-l… [Tier 3] | unlisted(Relational) + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~multi-plant [Tier 3] | ~starred-lean + [x2] [Tier 3] | p:~starred-lean + LOCK: — line final ca… + [x2] [Tier 2] | ~botanical-lean [Tier 3] |

#### (1) S199 (112v) L052 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 |
|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ppfnohea`** | **`adda`** | **`aaihl`** | **`epihia`** | **`ensardip`** | **`arnr`** | **`ah`** | **`miexanada`** | **`pddrr`** | **`hpenaaurdral`** |
| **(3) Morph** | `ppfnohea<p>[x2]` | `add[x2]-a` | `aaih[x2]-l` | `e-pihi-a` | `ensardip` | `a-rn-r` | `ah` | `miexanada<x>` | `p-ddrr[x2]` | `hpenaaurdral<p>[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) + <p> + [x2] [Tier 3] | ~multi-plant + [x2] + s:~starred-lean [Tier 3] | unlisted(Relational) + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] | unlisted(Core) + <x> [Tier 3] | p:LOCK: — para init… + unlisted(Topic) + [x2] [Tier 2] | unlisted(Line-Final) + <p> + [x2] [Tier 3] |

#### (1) S199 (112v) L058 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`praaer`** | **`sd`** | **`id`** | **`yxxl`** | **`aiylddao`** | **`eaal`** | **`enahar`** | **`enax`** | **`aerad`** | **`lippahl`** | **`aeair`** |
| **(3) Morph** | `p-raae[x2]-r` | `sd` | `id` | `yxxl<x>[x2]` | `aiylddao[x2]` | `eaa[x2]-l` | `e-naha-r` | `e-nax` | `a-era-d` | `li-pah<p>[x2]-l` | `a-eair` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_6/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_4/SEQ` | `POS_2/SEQ` | `POS_2/AGR:pfx` | `POS_7/SEQ` | `POS_4/SEQ` | `POS_8/SEQ` |
| **(5) Gloss** | p:LOCK: — para init… + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | ~starred-lean [Tier 3] | ~bot-topic linked to… [Tier 3] | unlisted(Core) + <x> + [x2] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Operational) [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) [Tier 3] |

#### (1) S199 (112v) L061 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 | W12 | W13 | W14 | W15 | W16 | W17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`id`** | **`ra`** | **`mir`** | **`if`** | **`eddor`** | **`ekaneal`** | **`ir`** | **`anahar`** | **`aner`** | **`egpaddda`** | **`o`** | **`a`** | **`i`** | **`eido`** | **`ae`** | **`eaia`** | **`ff`** |
| **(3) Morph** | `id` | `ra` | `mi-r` | `if` | `eddo[x2]-r` | `ekaneal<k>` | `ir` | `anaha-r` | `ane-r` | `e-gpaddd<p>[x3]-a` | `o` | `a` | `i` | `e-ido` | `ae` | `e-aia` | `ff[x2]` |
| **(4) POS/Role** | `POS_6/INIT` | `POS_1/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_5/SEQ` | `POS_5/AGR:frame` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~bot-topic linked to… [Tier 3] | ~bot-topic linked to… [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <k> [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | LOCK: — genre lock bo… + s:~starred-lean [Tier 2] | p:~starred-lean + unlisted(Operational) + <p> + [x3] + s:~starr… [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Topic) [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | ~botanical-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S199 (112v) L068 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`perag`** | **`prir`** | **`da`** | **`ada`** | **`ppihl`** | **`aneppoiea`** | **`exaaa`** | **`liippihl`** | **`erpadeie`** | **`aiaidu`** | **`lixahl`** |
| **(3) Morph** | `perag` | `prir` | `da` | `a-da` | `pih<p>[x2]-l` | `aneppoiea<p>[x2]` | `exaaa<x>[x3]` | `liippihl<p>[x2]` | `erpadeie<p>` | `aia-idu` | `li-xahl` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_8/TX:pfx` | `POS_4/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | ~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | ~starred-lean + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | ~starred-lean + <x> + [x3] [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | unlisted(Core) + <p> [Tier 3] | ~starred-lean + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] |

#### (1) S199 (112v) L070 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`dr`** | **`len`** | **`dl`** | **`eiddi`** | **`epder`** | **`ppaeyr`** | **`fpradh`** | **`uppahidy`** | **`ep`** | **`anaahar`** | **`rdrpenhl`** |
| **(3) Morph** | `dr` | `len` | `dl` | `eidd[x2]-i` | `e-pde-r` | `ppaey<p>[x2]-r` | `fpradh<p>` | `uppahidy<p>[x2]` | `ep` | `a-naaha[x2]-r` | `rdrpenhl<p>` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_3/SEQ` | `POS_2/SEQ` | `POS_5/AGR:sfx` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Line-Final) [Tier 3] | ~starred-lean + [x2] + s:LOCK: — line fina… [Tier 3] | p:~starred-lean + ~starred-lean + s:~starred-lean [Tier 3] | unlisted(Linking) + <p> + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + <p> + [x2] [Tier 3] | LOCK: — genre lock bo… [Tier 2] | p:~starred-lean + unlisted(Clause-Initial) + [x2] + s:~starred-… [Tier 3] | unlisted(Line-Final) + <p> [Tier 3] |

#### (1) S199 (112v) L073 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`p`** | **`ced`** | **`aniddo`** | **`anapar`** | **`anakido`** | **`anadaih`** | **`anae`** | **`xcire`** | **`anhddr`** | **`exeddd`** | **`hadrhrr`** |
| **(3) Morph** | `p` | `ce-d` | `ani[x2]-ddo` | `a-naa<p>-r` | `anakido<k>` | `anadaih` | `a-nae` | `xcire` | `a-nhddr[x2]` | `e-xedd[x3]-d` | `hadrhrr[x2]` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_7/SEQ` | `POS_1/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_3/SEQ` | `POS_8/SEQ` | `POS_7/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | unlisted(Citation) + s:~starred-lean [Tier 3] | ~bot-topic linked to… + [x2] + s:~starred-lean [Tier 3] | p:~starred-lean + ~starred-lean + <p> + s:~starred-lean [Tier 3] | unlisted(Core) + <k> [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] | p:~starred-lean + unlisted(Clause-Initial) + [x2] [Tier 3] | p:~starred-lean + unlisted(Citation) + [x3] + s:~starred-lean [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

> **Proven Structural Facts (Tier 1–2):** Scan S199 (folio 112v, genre `dense_text_starred`, quill `Q0`) contains 461 total words across 78 extracted lines. This passage displays 12 representative lines (111 tokens; contexts: diagram_label=2, paragraph=10). Dominant POS classes: POS_3(35), POS_1(18), POS_6(14). Observed adjacent structural links: 6 agreement pairs (AGR:*), 1 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `ido` (3×), `xedd` (2×), `ir` (5×), `iddd` (3×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 7, Tier 3 = 104.
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Dense line-bounded packets open with POS_1 topic initiators, cycle through POS_3/POS_2/POS_5 interior frames, and close on POS_6 cadences—matching the 4-stage paragraph discourse schema. Any botanical-entry pairing remains a distributional working hypothesis.

---

## P15: S207 (116v) — Folio 116v Structural & Forensic Parse — Internal '+'-Delimited Secondary Block

- **Group:** Hybrid / Secondary Script Forensics · **Codicology Genre:** `dense_text_starred` · **Quill Cluster:** `Q0` · **Full Page:** 71 words / 20 lines
- **Topic Stems:** `ii` (5×, TF-IDF 9.372), `dp` (2×, TF-IDF 6.476), `ay` (2×, TF-IDF 5.853), `ra` (3×, TF-IDF 5.838), `ynedrrrndi` (1×, TF-IDF 5.635), `rrirdyp` (1×, TF-IDF 5.635)

#### (1) S207 (116v) L000 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`der`** | **`i`** | **`laierii`** |
| **(3) Morph** | `de-r` | `i` | `laierii[x2]` |
| **(4) POS/Role** | `POS_5/INIT\|¶INIT` | `POS_1/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | ~multi-plant + s:~starred-lean [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Line-Final) + [x2] [Tier 3] |

#### (1) S207 (116v) L001 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`aaaea`** | **`demddei`** | **`ynedrrrndi`** |
| **(3) Morph** | `a-aaea[x3]` | `demddei[x2]` | `ynedrrrndi[x3]` |
| **(4) POS/Role** | `POS_8/INIT` | `POS_3/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | p:~starred-lean + ~multi-plant + [x3] [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Line-Final) + [x3] [Tier 3] |

#### (1) S207 (116v) L002 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`dp`** | **`ri`** |
| **(3) Morph** | `dp` | `ri` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — line final ca… [Tier 2] | ~starred-lean [Tier 3] |

#### (1) S207 (116v) L004 [paragraph]
| Tier | W1 | W2 |
|---|---|---|
| **(2) Text** | **`rpd`** | **`r`** |
| **(3) Morph** | `rd<p>` | `r` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_1/SEQ` |
| **(5) Gloss** | LOCK: — line initial… + <p> [Tier 2] | unlisted(Topic) [Tier 3] |

#### (1) S207 (116v) L006 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 | W9 | W10 | W11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`ar`** | **`iiidiai`** | **`h`** | **`a`** | **`ra`** | **`a`** | **`ay`** | **`eaddrr`** | **`ndciicasq`** | **`rdddi`** | **`ql`** |
| **(3) Morph** | `ar` | `iiidiai[x3]` | `h` | `a` | `ra` | `a` | `ay` | `e-addr[x2]-r` | `ndciicasq[x2]` | `rddd[x3]-i` | `ql` |
| **(4) POS/Role** | `POS_1/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_2/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | ~multi-plant [Tier 3] | unlisted(Core) + [x3] [Tier 3] | unlisted(Core) [Tier 3] | unlisted(Core) [Tier 3] | ~bot-topic linked to… [Tier 3] | unlisted(Core) [Tier 3] | LOCK: — line initial… [Tier 2] | p:~starred-lean + ~starred-lean + [x2] + s:~starred-lean [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + [x3] + s:LOCK: — line fina… [Tier 3] | unlisted(Topic) [Tier 3] |

#### (1) S207 (116v) L007 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`n`** | **`ii`** | **`ai`** |
| **(3) Morph** | `n` | `ii[x2]` | `ai` |
| **(4) POS/Role** | `POS_6/INIT\|¶INIT` | `POS_1/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | unlisted(Line-Final) [Tier 3] | LOCK: — line initial… + [x2] [Tier 2] | ~bot-topic linked to… [Tier 3] |

#### (1) S207 (116v) L009 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 | W8 |
|---|---|---|---|---|---|---|---|---|
| **(2) Text** | **`dnde`** | **`idhprgdra`** | **`rrirdyp`** | **`n`** | **`ra`** | **`ada`** | **`eag`** | **`ii`** |
| **(3) Morph** | `d-nde` | `idhprgdra<p>` | `rrirdyp[x2]` | `n` | `ra` | `a-da` | `e-ag` | `ii[x2]` |
| **(4) POS/Role** | `POS_6/INIT` | `POS_3/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_8/SEQ` | `POS_2/SEQ` | `POS_1/SEQ` |
| **(5) Gloss** | p:LOCK: — line fina… + unlisted(Line-Final) [Tier 2] | unlisted(Core) + <p> [Tier 3] | unlisted(Core) + [x2] [Tier 3] | unlisted(Line-Final) [Tier 3] | ~bot-topic linked to… [Tier 3] | p:~starred-lean + ~starred-lean [Tier 3] | p:~starred-lean + ~bot-topic linked to… [Tier 3] | LOCK: — line initial… + [x2] [Tier 2] |

#### (1) S207 (116v) L011 [paragraph]
| Tier | W1 | W2 | W3 | W4 | W5 | W6 | W7 |
|---|---|---|---|---|---|---|---|
| **(2) Text** | **`iaai`** | **`ghdyeadexpde`** | **`e`** | **`mdrdda`** | **`mip`** | **`li`** | **`hr`** |
| **(3) Morph** | `iaai[x2]` | `ghdyeadexpde<x>` | `e` | `mdrdda[x2]` | `mi-p` | `li` | `hr` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_3/SEQ` | `POS_1/SEQ` | `POS_3/SEQ` | `POS_6/SEQ` | `POS_1/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Topic) + [x2] [Tier 3] | unlisted(Core) + <x> [Tier 3] | unlisted(Topic) [Tier 3] | unlisted(Core) + [x2] [Tier 3] | ~starred-lean + s:~botanical-lean [Tier 3] | ~starred-lean [Tier 3] | unlisted(Line-Final) [Tier 3] |

#### (1) S207 (116v) L014 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`a`** | **`mi`** | **`hd`** |
| **(3) Morph** | `a` | `mi` | `hd` |
| **(4) POS/Role** | `POS_3/INIT\|¶INIT` | `POS_1/SEQ` | `POS_6/SEQ` |
| **(5) Gloss** | unlisted(Core) [Tier 3] | ~starred-lean [Tier 3] | ~starred-lean [Tier 3] |

#### (1) S207 (116v) L016 [paragraph]
| Tier | W1 | W2 | W3 |
|---|---|---|---|
| **(2) Text** | **`e`** | **`dm`** | **`a`** |
| **(3) Morph** | `e` | `dm` | `a` |
| **(4) POS/Role** | `POS_1/INIT\|¶INIT` | `POS_6/SEQ` | `POS_3/SEQ` |
| **(5) Gloss** | unlisted(Topic) [Tier 3] | ~starred-lean [Tier 3] | unlisted(Core) [Tier 3] |

### Internal `+`-Segmented Hybrid Block Forensics (`S207` / `116v`)
| Line | BBox | `+`-Delims | Segments | ΔOD | Warmth | Stroke W (px) | Primary Cosine Ratio |
|---:|---|---:|---:|---:|---:|---:|---:|
| L1 | `[338, 108, 780, 27]` | 0 | 0 | 0.1744 | 0.3029 | 2.0 | 0.9309 |
| L2 | `[319, 183, 799, 49]` | 11 | 11 | 0.1959 | 0.2464 | 2.0 | 0.8904 |
| L3 | `[319, 229, 785, 41]` | 12 | 12 | 0.1693 | 0.2316 | 2.0 | 0.9115 |
| L4 | `[352, 280, 662, 35]` | 0 | 0 | 0.1756 | 0.2321 | 2.0 | 0.9341 |

> **Proven Structural Facts (Tier 1–2):** Scan S207 (folio 116v, genre `dense_text_starred`, quill `Q0`) contains 71 total words across 20 extracted lines. This passage displays 10 representative lines (45 tokens; contexts: paragraph=10). Dominant POS classes: POS_1(18), POS_3(12), POS_6(10). Observed adjacent structural links: 0 agreement pairs (AGR:*), 0 state-transformation shifts (TX:*), and 0 exact repetitions (REP). Highest TF-IDF topic stems on page: `ii` (5×), `dp` (2×), `ay` (2×), `ra` (3×). Confidence split in selected tokens: Tier 1 = 0, Tier 2 = 6, Tier 3 = 39. Internal secondary-script forensics (zero external dictionaries) detect 4 inscription lines and 23 `+`-delimited segments. Optical comparison vs primary script: ink warmth=0.2505 vs 0.1662 (d=1.581, p=0.0); stroke width=2.3602 vs 2.7081 px (d=-0.472, p=0.010432); DeltaOD=0.1672 vs 0.1698 (d=-0.055, p=0.94146).
>
> **Working Operational Reading (Tier 3 — Exploratory):** Working exploratory reading (Tier 3): Folio 116v combines primary-script marginal blocks with a warmer-toned, narrower-stroked secondary `+`-delimited inscription block. Because all analysis is strictly internal (zero outside language dictionaries), no lexical translation of the `+`-delimited segments is claimed; the block is parsed purely as a distinct physical ink stratum whose segment geometry partially overlaps the primary glyph feature space.

---

