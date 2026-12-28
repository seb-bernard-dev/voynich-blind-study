# Phase 15 Track #2: Clean 770-Label Structural Ontology (`label-ontology`)

**Strict Clean-Label & De-Contamination Audit:**
- **Diagram Labels:** `1,079` raw entries in `data/v9/diagrams/coordinate_audit.csv` minus `309` word-overlapping labels (`coverage >= 0.80`) = **`770` strictly clean isolated diagram labels** (`0/309` overlap leaks).
- **Body Corpus:** `36,002` raw words minus `186` star-engulfed Act V word IDs (`data/v9/memory/flagged_tokens.csv`) = **`35,816` strictly clean body words** (`0/186` star leaks) across `205` content scans and `324` clean Act V recipes (`CR001–CR324`).
- **Layer-1 De-Wrapper & Operators:** Exact 5-fold folio-grouped out-of-fold Phase 13 Inverse-`H2` de-wrapper (`tau = 0.55`, `beta_bigram = 0.45`, verified bit-identical on all `35,816` body words against `data/v13/inverse_h2.json`) fused with the complete `42`-Operator Periodic Table (`data/v13/operator_periodic.json`).
- **Statistical Rigor:** Deterministic `SEED = 20261502`, `10,000` permutations (both unstratified and strictly within-page / within-wheel), exact Benjamini-Hochberg step-up FDR `q`-values, and explicit epistemic tiers: **`[T1]`** (`BH q < 0.05`), **`[T2]`** (nominal `p < 0.05`, `q >= 0.05`), **`[T3]`** (honest null, `p >= 0.05`).

**Artifacts & Plates:**
- Structured JSON: `data/v15/label_ontology.json` (`347.8 KB`, atomic `.tmp` + `os.replace`)
- Plate 1: `data/v15/plates/p15_act4_jar_vs_organ_ontology.png` (`2600 × 1900`)
- Plate 2: `data/v15/plates/p15_act2_wheel_cyclic_structure.png` (`2600 × 1900`)
- Pipeline & Tests: `src/label_ontology_v15.py`, `tests/test_label_ontology_v15.py`

---

## Executive Verdict: Eight `[T1]` Structural Discoveries & Three Honest Nulls

Applying strict clean-label hygiene and Phase 13 Layer-1 de-wrapping across all `770` isolated diagram labels establishes **eight `[T1]` (`BH q < 0.05`) structural laws** while cleanly separating genuine grammatical architecture from directional or null hypotheses:

1. **Act IV Pharmaceutical-Form Masthead Lock Replicates & Strengthens on Clean Labels (`[T1]`):**
   Removing all overlapping labels (`coverage >= 0.80`) leaves **`55` clean Tall Apothecary Jar labels** and **`130` clean Detached Cut-Organ labels** (`98` roots/bulbs + `32` leaves/flowers) across `12` pharmacy spreads (`11` mixed spreads spanning Scribes `Q0` [5 scans], `Q1` [4 scans], and `Q2` [3 scans]). Strictly within-page (`10,000` permutations, which simultaneously controls for page layout and scribe), Tall Jars preserve a **`+20.3 pp` Raw `Tall_Core` masthead enrichment** (`81.8%` vs. `61.5%`, `p_within = 0.0104`, **`q_BH = 0.0496 [T1]`**) — strengthening Phase 7's uncleaned `80.3% vs. 58.6%` result — and retain **`+19.0 pp` Layer-1 `Tall_Core` enrichment** even after Inverse-`H2` de-wrapping (`78.2%` vs. `59.2%`, `p_within = 0.0124`, **`q_BH = 0.0496 [T1]`**). Two `[T2]` structural companions reinforce this split: Jars elevate `Tall-Initial` glyphs (`47.3%` vs. `30.0%`, `p_within = 0.0330`, `q = 0.0660`), whereas Cut-Organs carry markedly higher `G3_Citation_Nominal` operator rates (`57.7%` vs. `40.0%`, `p_within = 0.0283`, `q = 0.0660`).
2. **Act II 12-Wheel (`W01→W12`) Circular Lexical Progression Survives Cross-Scan Controls (`[T1]`):**
   Across the `150` strictly clean isolated labels on the `12` sequential calendar wheels (`11/12` populated; foldout wheel `W07` has `0` clean isolated labels), pairwise Layer-1 stem Jaccard similarity tracks circular calendar closeness `cos(2π |i-j| / 12)` at **`r = +0.3175`** (`p = 0.0066`, **`q_BH = 0.0132 [T1]`**). Critically, excluding all same-scan pairs on `S131` and `S132` (`51` strictly cross-scan wheel pairs) preserves **`r = +0.2858`** (`p = 0.0147`, **`q_BH = 0.0196 [T1]`**). Adjacent Lag-1 wheels share **`6.4×` more Layer-1 stems** (`Jaccard = 0.0640`) than opposite-season Lag-6 wheels (`0.0100`, `Δ = +0.0540`, `p = 0.0052`, **`q_BH = 0.0132 [T1]`**).
3. **Act II Inner-Ring vs. Outer-Ring Grammatical Contraction & Selective Onset Stripping (`[T1]`):**
   Separating the `150` clean 12-wheel labels at `norm_r = 0.75` into **Inner Ring (`r < 0.75`, `n = 83`)** vs. **Outer Ring (`r >= 0.75`, `n = 67`)** reveals a sharp, strictly within-wheel morphological contraction: Outer star-ring labels are **`0.73` glyphs shorter** in raw form (`2.522` vs. `3.253`, `p_within = 0.0002`, **`q_BH = 0.0024 [T1]`**), **`0.43` glyphs shorter** after Layer-1 de-wrapping (`2.209` vs. `2.639`, `p_within = 0.0023`, **`q_BH = 0.0138 [T1]`**), and drop their **`Onset` prefix slot by `-20.9 pp`** (`47.8%` vs. `68.7%`, `p_within = 0.0046`, **`q_BH = 0.0184 [T1]`**) — while retaining an unchanged `Terminal` slot (`79.1%` vs. `80.7%`, `p_within = 0.8243 [T3]`).
4. **Three Honest Nulls (`[T3]`):**
   - **Act IV Closed-vs-Open Lexicon Reuse & Routing:** Clean Tall Jars lean directionally toward higher cross-page L1 reuse (`60.0%` vs. `53.8%`), higher stem reuse (`76.4%` vs. `68.5%`), higher Thermal (`29.1%` vs. `20.0%`), and higher Act V PF2 share (`40.4%` vs. `34.1%`), while Cut-Organs lean toward higher rare Act I botanical anchoring (`18.5%` vs. `12.7%`); however, none of these reuse or downstream-routing contrasts clears significance (`p_within >= 0.1169`, `[T3]`).
   - **Act II Within-Wheel Angular Harmonics (`k = 2..15`):** Across `32` circular Fourier harmonic tests (`4` features × `8` frequencies across `9` wheels with `n >= 8`), **`0/32` survive BH FDR** (top `[T2]` nominal peaks: `Vowel-Initial` at `k = 15`, `p = 0.0087`, `q = 0.2784`; `G1 Op-Driver` at `k = 10`, `p = 0.0277`, `q = 0.4432`), and step-1 adjacent stem auto-repetition around the circle is null (`1/146 = 0.69%`, `p = 0.9258 [T3]`).
   - **Act III Baths (`n = 13`) & Folios `85–86` Switchboard (`n = 60`) Own-Page Anchoring:** Neither cohort anchors preferentially to prose stems on its exact own page compared to cross-page permutations (`Baths: 30.8%` vs. `31.4%` null, `p = 0.6964`; `Switchboard: 33.3%` vs. `40.7%` null, `p = 0.8882`, both `[T3]`). Instead, their clean stems are high-connectivity codex hubs spanning `5.69` and `5.22` body Acts on average (`84.6%` and `75.0%` spanning `5+` Acts).

---

## 1. Clean 770-Label Structural Table Across Codex Sections

Applying out-of-fold Inverse-`H2` de-wrapping (`tau = 0.55`) across all `770` clean isolated diagram labels leaves `359` tokens unchanged (`keep_raw`), projects `165` onto canonical 4D slots (`l1_4d_canon`), and actively strips Layer-2 boundary wrappers from `246` labels (`99` `l2a_open_onset`, `80` `l2a_close_term`, `29` `l2a_open_tall`, `20` `l2a_close_2g`, `18` `l2a_open_2g`).

| Codex Section | Clean Labels | Scans | Mean Raw Len | Mean L1 Len | Raw `Tall_Core` | L1 `Tall_Core` | Inv-`H2` Mod% | L1 Cross-Page% | Act V Recipe Hit% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Act I Botanical** (`S004–S114`) | `178` | `69` | `3.590` | `2.860` | `61.8%` | `59.6%` | `60.7%` | `39.3%` | `73.0%` |
| **Act II Cosmic & Calendar Wheels** (`S115–S135`) | `309` | `17` | `2.990` | `2.456` | `58.6%` | `56.0%` | `48.2%` | `54.1%` | `74.4%` |
| **Act III Thermal Baths** (`S136–S155`) | `13` | `10` | `3.692` | `2.923` | `69.2%` | `53.9%` | `69.2%` | `61.5%` | `84.6%` |
| **Folios `85–86` Switchboard** (`S157, S159`) | `60` | `2` | `3.117` | `2.517` | `46.7%` | `45.0%` | `51.7%` | `53.3%` | `73.3%` |
| **Act IV Apothecary** (`S160–S183`) | `200` | `20` | `3.310` | `2.735` | `67.0%` | `64.0%` | `53.5%` | `54.5%` | `77.0%` |
| **Act V Star-Recipes** (`S184–S208`) | `10` | `5` | `3.400` | `2.400` | `60.0%` | `60.0%` | `70.0%` | `40.0%` | `80.0%` |
| **Total Clean Isolated Labels** | **`770`** | **`123`** | **`3.235`** | **`2.634`** | **`60.8%`** | **`58.1%`** | **`53.4%`** | **`50.8%`** | **`74.9%`** |

---

## 2. Test Family A — Act IV Pharmaceutical-Form (Tall Jars) vs. Raw-Ingredient (Cut-Organs)

On the `12` Act IV pharmacy spreads (`S162–S165`, `S176–S183`, spanning Scribes `Q0` [5 scans], `Q1` [4 scans], and `Q2` [3 scans]), `185` clean isolated labels split cleanly into **`55` `jar_vessel`** labels and **`130` cut-organ** labels (`98` `mini_root_bulb` + `32` `mini_leaf_flower`; `11` spreads contain both classes, so within-page permutation simultaneously controls for both physical page layout and scribe).

### Subfamily A1 — Morphological & 42-Operator Structure (`10,000` Perms + BH FDR)

| Metric | Clean Jars (`n=55`) | Clean Organs (`n=130`) | Diff (Jar − Org) | `p_unstrat` (`q_u`) | `p_within` (`q_w`) | Within-Page Tier |
|---|---:|---:|---:|---:|---:|:---:|
| **Raw `Tall_Core` Masthead** | **`81.8%`** | **`61.5%`** | **`+20.3 pp`** | `0.0107` (`0.0720`) | **`0.0104` (`0.0496`)** | **`[T1]`** |
| **Layer-1 `Tall_Core` Masthead** | **`78.2%`** | **`59.2%`** | **`+19.0 pp`** | `0.0186` (`0.0720`) | **`0.0124` (`0.0496`)** | **`[T1]`** |
| `Tall-Initial` Glyph Share | `47.3%` | `30.0%` | `+17.3 pp` | `0.0271` (`0.0720`) | `0.0330` (`0.0660`) | `[T2]` |
| `G3` Citation-Nominal Share | `40.0%` | `57.7%` | `-17.7 pp` | `0.0360` (`0.0720`) | `0.0283` (`0.0660`) | `[T2]` |
| Thermal Operator (`th/eh/t/f`) | `29.1%` | `20.0%` | `+9.1 pp` | `0.1816` (`0.2905`) | `0.1528` (`0.2445`) | `[T3]` |
| Layer-1 Operational Polarity | `58.2%` | `55.4%` | `+2.8 pp` | `0.7429` (`0.7429`) | `0.7504` (`0.7975`) | `[T3]` |
| `-qo` Operational Verb Share | `1.8%` | `0.0%` | `+1.8 pp` | `0.3035` (`0.4046`) | `0.6019` (`0.7975`) | `[T3]` |
| `G2` Initiator/Switcher Share | `41.8%` | `38.5%` | `+3.4 pp` | `0.7360` (`0.7429`) | `0.7975` (`0.7975`) | `[T3]` |

### Subfamily A2 — Lexical Reuse & Cross-Act Provenance Routing (`10,000` Perms + BH FDR)

| Metric | Clean Jars (`n=55`) | Clean Organs (`n=130`) | Diff (Jar − Org) | `p_unstrat` (`q_u`) | `p_within` (`q_w`) | Within-Page Tier |
|---|---:|---:|---:|---:|---:|:---:|
| Cross-Page L1 Reuse (`>=2` scans) | `60.0%` | `53.8%` | `+6.2 pp` | `0.5245` (`0.8183`) | `0.6296` (`0.7878`) | `[T3]` |
| Cross-Page Stem Reuse (`>=2` scans) | `76.4%` | `68.5%` | `+7.9 pp` | `0.2949` (`0.8183`) | `0.5767` (`0.7878`) | `[T3]` |
| Raw Token Length (glyphs) | `3.218` | `3.308` | `-0.090` | `0.7028` (`0.8183`) | `0.6642` (`0.7878`) | `[T3]` |
| Inverse-`H2` Peel/Canon Rate | `54.5%` | `53.1%` | `+1.5 pp` | `0.8720` (`0.8720`) | `0.8714` (`0.8714`) | `[T3]` |
| Upstream Rare Act I Hit (`df<=5`) | `12.7%` | `18.5%` | `-5.7 pp` | `0.3998` (`0.8183`) | `0.3702` (`0.7878`) | `[T3]` |
| Act III Bath/Conduit Hit | `78.2%` | `74.6%` | `+3.6 pp` | `0.7160` (`0.8183`) | `0.6893` (`0.7878`) | `[T3]` |
| Downstream Act V PF1 Hit | `76.4%` | `70.0%` | `+6.4 pp` | `0.4665` (`0.8183`) | `0.4716` (`0.7878`) | `[T3]` |
| Downstream Act V PF2 Token Share | `40.4%` | `34.1%` | `+6.3 pp` | `0.1564` (`0.8183`) | `0.1169` (`0.7878`) | `[T3]` |

**Top Disjoint Clean Layer-1 Stems (`len >= 2`):**
- **Jar-Exclusive:** `th` (`2` jars / `2` scans; `494` Act III Bath tokens, `253` Act V recipes), `ko` (`2`/`2`; `44` Act III, `29` Act V), `tt` (`2`/`2`; `9` Act III, `8` Act V), `ap` (`2`/`2`; `12` Act III, `7` Act V), `rr` (`2`/`2`), `aa` (`1`/`1`; `89` Act V), `qf` (`1`/`1`; `86` Act III, `63` Act V), `ai` (`1`/`1`).
- **Cut-Organ-Exclusive:** `ha` (`3` organs / `3` scans; `99` Act I, `83` Act V), `er` (`3`/`3`; `37` Act I, `12` Act V), `ra` (`3`/`3`), `rt` (`3`/`2`), `eh` (`2`/`2`; `236` Act I, `172` Act V), `pe` (`2`/`2`; `513` Act I, `134` Act V), `ki` (`2`/`2`), `ac` (`2`/`2`).

![Act IV Jar vs Cut-Organ Ontology Plate](data/v15/plates/p15_act4_jar_vs_organ_ontology.png)

---

## 3. Test Family B — Act II 12-Wheel (`W01–W12`) Cyclic Grammar, Radial Contraction & Routing

Across `S128–S135`, `150` strictly clean isolated labels populate `11/12` wheels (`W07` Crayfish on foldout `S131` has `0` clean isolated labels).

### B1 — Sequential Circular Wheel Progression (`W01 → W12`)

| Test (`10,000` Perms) | Statistic | `p_perm` | `q_BH` | Tier |
|---|---:|---:|---:|:---:|
| **Circular Mantel: L1 Stem Jaccard vs. `cos(2π*lag/12)` (`11` wheels, `55` pairs)** | **`r = +0.3175`** | **`0.0066`** | **`0.0132`** | **`[T1]`** |
| **Circular Mantel Cross-Scan Control (excl. `S131`/`S132` same-scan pairs, `51` pairs)** | **`r = +0.2858`** | **`0.0147`** | **`0.0196`** | **`[T1]`** |
| **Circular Lag-1 Adjacent minus Lag-6 Opposite Wheel Stem Jaccard** | **`Δ = +0.0540`** | **`0.0052`** | **`0.0132`** | **`[T1]`** |
| Circular Mantel: `42`-Operator Profile Cosine vs. `cos(2π*lag/12)` | `r = +0.1772` | `0.0708` | `0.0708` | `[T3]` |

Mean pairwise clean L1 stem Jaccard decays steeply across circular lag: **Lag 1 = `0.0640`** (`0.0508` cross-scan) → **Lag 2 = `0.0432`** → **Lag 3 = `0.0569`** → **Lag 4 = `0.0304`** → **Lag 5 = `0.0234`** → **Lag 6 = `0.0100`** (`6.4×` Lag-1/Lag-6 ratio).

### B2 — Within-Wheel Angular Periodicity (`k = 2, 3, 4, 5, 6, 10, 12, 15`)

Pooling normalized circular Fourier power across all `9` wheels with `n >= 8` clean labels yields **`0/32` BH-FDR `[T1]` hits** and **`2/32` nominal `[T2]` peaks**:
- `Vowel-Initial` at `k = 15`: pooled power `16.414` vs. null `9.17` (`z = +2.76`, `p = 0.0087`, `q_BH = 0.2784 [T2]`)
- `G1 Op-Driver` at `k = 10`: pooled power `15.050` vs. null `9.00` (`z = +2.11`, `p = 0.0277`, `q_BH = 0.4432 [T2]`)
- Step-1 adjacent angular stem auto-repetition around the circle: `1/146` (`0.69%`, `p = 0.9258 [T3]`) — zero local ring stutter.

### B3 — Inner-Ring (`norm_r < 0.75`, `n=83`) vs. Outer-Ring (`norm_r >= 0.75`, `n=67`) Split

| Metric | Inner Ring (`n=83`) | Outer Ring (`n=67`) | Outer − Inner | `p_within` (`q_BH`) | Cont. `rho(r)` (`p_rho`) | Tier |
|---|---:|---:|---:|---:|---:|:---:|
| **Raw Token Length (glyphs)** | **`3.253`** | **`2.522`** | **`-0.731`** | **`0.0002` (`0.0024`)** | `-0.203` (`0.0043`) | **`[T1]`** |
| **Layer-1 Token Length (glyphs)** | **`2.639`** | **`2.209`** | **`-0.430`** | **`0.0023` (`0.0138`)** | `-0.162` (`0.0203`) | **`[T1]`** |
| **Has Non-Empty `Onset` Slot** | **`68.7%`** | **`47.8%`** | **`-20.9 pp`** | **`0.0046` (`0.0184`)** | `-0.180` (`0.0164`) | **`[T1]`** |
| Layer-1 Stem Length (glyphs) | `2.229` | `2.030` | `-0.199` | `0.0388` (`0.0931`) | `-0.096` (`0.2470`) | `[T2]` |
| Inverse-`H2` Peel/Canon Rate | `48.2%` | `31.3%` | `-16.8 pp` | `0.0328` (`0.0931`) | `-0.163` (`0.0337`) | `[T2]` |
| Has Non-Empty `Terminal` Slot | `80.7%` | `79.1%` | `-1.6 pp` | `0.8243` (`0.8243`) | `+0.037` (`0.7126`) | `[T3]` |
| `G2` Initiator/Switcher Share | `36.1%` | `20.9%` | `-15.2 pp` | `0.1154` (`0.2308`) | `-0.169` (`0.0644`) | `[T3]` |
| `G1` Operational-Driver Share | `44.6%` | `55.2%` | `+10.6 pp` | `0.2090` (`0.3582`) | `+0.097` (`0.2187`) | `[T3]` |
| Downstream Act V Recipe Hit | `77.1%` | `82.1%` | `+5.0 pp` | `0.5322` (`0.6387`) | `-0.011` (`0.8825`) | `[T3]` |

### B4 — `12`-Wheel × Downstream-Act Routing Matrix (`W10 Scales` Audit)

Extending Phase 11's `W10 Scales` audit across all `12` wheels shows broad downstream Act V integration across the full wheel cycle (`72%–100%` hit rates on `10/11` populated wheels; `W03 Light Ram` dips to `45.5%`):
- **`W10 Scales` (`S133`, `n = 24` clean labels, `20` unique L1 stems, `5` rare stems):** `81.0%` Act Ia, `81.0%` Act Ib, `76.2%` Act III Baths, `28.6%` Act IV Jars, `28.6%` Act IV Organs, and **`81.0%` Act V (`265/324` clean recipes linked)**.
- Highest Act IV Organ enrichment occurs on `W05 Dark Bull` (`75.0%`, `2.39×` lift, nominal `p = 0.0258`, `q_BH = 1.00 [T2]`), while `W09 Maiden` (`42.9%` Jars / `42.9%` Organs) and `W11 Scorpion` (`50.0%` Jars / `40.0%` Organs / `90.0%` Act V) form a late-calendar Act IV/V bridge.

![Act II 12-Wheel Cyclic Structure Plate](data/v15/plates/p15_act2_wheel_cyclic_structure.png)

---

## 4. Test Family C — Act III Baths (`n = 13`) & Folios `85–86` Switchboard (`n = 60`)

| Clean Label Cohort | `n` | Scans | Own-Page Stem Hit | Own-Page Null (`p_perm`) | Mean Body Acts | `5+` Acts | Act V Hit | Act V PF2 Share | L1 `Tall_Core` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Act III Baths** (`S136–S155`) | `13` | `10` | `30.8%` (`4/13`) | `31.4%` (`p=0.6964 [T3]`) | `5.692` | `84.6%` | `84.6%` | `27.8%` | `53.9%` |
| **Folios `85–86` Switchboard** (`S157, S159`) | `60` | `2` | `33.3%` (`20/60`) | `40.7%` (`p=0.8882 [T3]`) | `5.217` | `75.0%` | `73.3%` | `31.4%` | `45.0%` |
| **All Other Clean Labels** | `697` | `111` | `27.8%` | — | `5.040` | `70.0%` | `74.9%` | `33.1%` | `59.2%` |

Neither Act III Baths nor Switchboard `85–86` clean labels exhibit privileged own-page prose anchoring (`[T3]` null) or elevated Act V PF2 bias relative to the remaining clean label pool (`p >= 0.50 [T3]`). Notably, Switchboard `85–86` clean labels show a nominal drop in Layer-1 `Tall_Core` share (`45.0%` vs. `59.2%`, `p = 0.0420`, `q_BH = 0.4200 [T2]`) alongside high `G3_Citation_Nominal` saturation (`78.3%`), consistent with a compact cross-section index rather than a Tall-Core vessel header register.
