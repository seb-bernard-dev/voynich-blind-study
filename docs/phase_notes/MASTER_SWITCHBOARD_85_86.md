# Master Switchboard Micro-Decoding of the `85r–86v` Foldout (`S157 + S158 + S159`)

**Phase 6 Item #2 — End-to-End Physical, Rotational, Visual, and De-Drifted Lexical Decoding (100% Zero-Reference)**

- **Primary Script**: [`src/switchboard_85_86.py`](file:///Users/sebastienbernard/manuscrpipt/src/switchboard_85_86.py)
- **Dataset Ledger**: [`data/v6/switchboard_85_86.json`](file:///Users/sebastienbernard/manuscrpipt/data/v6/switchboard_85_86.json)
- **Publication Plates**:
  - [`data/v6/plates/foldout85_nine_spheres_routing_map.png`](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/foldout85_nine_spheres_routing_map.png) (`2400 × 1880 px`)
  - [`data/v6/plates/foldout85_s158_panel_orientations.png`](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/foldout85_s158_panel_orientations.png) (`2400 × 1860 px`)
  - [`data/v6/plates/foldout85_five_act_switchboard_matrix.png`](file:///Users/sebastienbernard/manuscrpipt/data/v6/plates/foldout85_five_act_switchboard_matrix.png) (`2400 × 1795 px`)
- **Verification Suite**: [`tests/test_switchboard_85.py`](file:///Users/sebastienbernard/manuscrpipt/tests/test_switchboard_85.py)

---

## 1. Executive Synthesis & Physical Architecture of the `85–86` Broadsheet

Folios `85r–86v` constitute a single monumental multi-panel parchment foldout closing **Act III (Vital Fluid Conduits & Baths)** and standing directly at the physical threshold of **Act IV (Organ-to-Jar Compounding, `87r–102v`)** and **Act V (Star-Indexed Recipe Canon, `103r–116v`)**. Phase 5 network topology established that **`S158` (`86v*`)** is the **`#1` cross-codex betweenness hub** across all `205` surviving content scans (`bc = 0.1860, BH FDR q = 0.0410`, directly bridging **`5/5` Acts** and **`6/6` Codex Divisions** via `19` hypergeometric `p < 0.005` rare-core links), while **`S159` (`85v–86r*`)** ranks **`#21`** (`bc = 0.0293`), and the `S157 + S158 + S159` foldout trio links **`27` distinct external folios** in `core_p005` (**`35` distinct external folios** across `core_p005 ∪ stem_p005`).

Micro-decoding all **`1,065` `corpus_v4` tokens** and **`62` `labels_v4` diagram labels (`63` label words = `1,128` total lexical instances, `100.00%` accounted across `24` physical sub-zones)** reveals why the `85–86` foldout dominates the codex's cross-reference graph:

1. **Physical Obverse vs. Reverse Division of Labor (`[T1/T2]` + `[T3]`)**:
   - **Obverse Broadsheet (`S159`, `85v–86r*`, `2000 × 1834 px`)**: A `3 × 3` networked architectural-cosmological map of **Nine Spheres (`R1..R9`)** joined by **11 hydraulic causeways, sluices, and axial funnels (`C_12..C_89`)**. Its lexicon operates overwhelmingly in **Citation-Nominal register (`Op/Nom = 0.28`, `5` Op vs `18` Nom across `R1..R9`, `z_reg = -3.45, BH FDR q = 0.0020`)**, naming spatial reservoirs, starburst domes, cellular seeds, and walled courts.
   - **Reverse Unfolded Strip (`S157`, `85r/86v*`, `2000 × 1003 px`, flanking bound recto `S156`)**: A 3-panel horizontal transition strip pairing **(a) a 4-sector centrifugal Solar Wheel (`B1`)** and **(b) a 4-ring Crescent-Moon Cloud Wheel + 5-line sub-lunar legend (`B2–B3`, combined `Op/Nom = 0.25, z_reg = -2.42, q = 0.0261`)** on the left/center with **(c) a 4-paragraph upright starless prose sheet (`B4–B5`, `Op/Nom = 0.82`)** on the right that converts astral wheel stems into descriptive prose.
   - **Reverse Pinwheel Switchboard (`S158`, `86v*`, `2000 × 1547 px`)**: Divided by a central vertical fold (`x ≈ 0.48`) into **(a) a 5-paragraph upright operational prose column (`P1–P3`, folio `"86"`, `366` words)** and **(b) a 4-corner spire-framed rotational pinwheel (`P4–P8`, `223` genuine prose words + `53` isolated decorative finial boxes `D0`)** inscribed across **all four cardinal orientations (`0°`, `90° CW`, `180°`, `270° CCW`)**. Its upright core (`P1–P5`, `470` words) leaps **`9.5×` in operational density** over `S159` to **`Op/Nom = 2.65` (`z_reg = +7.41, BH FDR q = 0.0012`)**, peaking at **`Op/Nom = 4.83`** in `P3` (`z_reg = +3.97`) and **`Op/Nom = 4.50`** in the central pinwheel hub `P5` (`z_reg = +3.68`).

2. **Three Omnibus `5,000`-Permutation Functional Specialization Locks (`[T1]`)**:
   - **H1 — Sub-Zone Register Heterogeneity (`24` zones)**: Observed weighted sum-of-squares `19.0451` vs null `5.2791 ± 1.5715` (**`z = +8.76, p = 0.0002, BH FDR q = 0.0003`**).
   - **H2 — Sub-Zone × Six-Act Routing Specialization (`24 × 6` matrix)**: Observed Frobenius `||Z||_F^2 = 269.5267` vs null `144.0000 ± 25.9786` (**`z = +4.83, p = 0.0004, BH FDR q = 0.0004`**).
   - **H3 — `S158` Upright Core vs `S159` Nine-Sphere Register Inversion**: Observed `Δ(Op - Nom)/n = +0.2811` vs null `+0.0007 ± 0.0525` (**`z = +5.34, p = 0.0002, BH FDR q = 0.0003`**).

---

## 2. Exact `100.00%` Token & Label Accounting Ledger (`[T1]`)

Every single `corpus_v4` token and `labels_v4` label across `S157`, `S158`, and `S159` is deterministically assigned via normalized pixel centroid `(cx, cy)` with **zero drops and zero duplicates**:

| Scan | Folio | `corpus_v4` Lines | `corpus_v4` Words (Assigned / Expected) | `labels_v4` Labels (Assigned / Expected) | `labels_v4` Words | Total Lexical Instances | Micro-Zones | Quill / Regime |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S157`** | `85r/86v*` | `106` | `360 / 360` (`100%`) | `16 / 16` (`100%`) | `16` | `376` | `5` (`B1..B5`) | `Q2` / `G3` |
| **`S158`** | `86v*` | `123` | `642 / 642` (`100%`) | `0 / 0` (`100%`) | `0` | `642` | `9` (`P1..P8 + D0`) | `Q2` / `G4` |
| **`S159`** | `85v–86r*` | `35` | `63 / 63` (`100%`) | `46 / 46` (`100%`) | `47` | `110` | `10` (`R1..R9 + C_ij`) | `Q2` / `G3` |
| **Total** | **`85r–86v`** | **`264`** | **`1,065 / 1,065` (`100%`)** | **`62 / 62` (`100%`)** | **`63`** | **`1,128`** | **`24` (`9/9` spheres > 0)** | **`Q2`** |

---

## 3. Sphere-by-Sphere Dossier of `S159` (`85v–86r*` Nine-Sphere Map, `R1..R9 + C_ij`)

All **9 spheres (`R1..R9`)** are populated (`100` lexical tokens across `R1..R9` + `10` tokens across text-bearing conduits `C_14, C_23, C_25, C_36, C_47, C_58` = `110` total lexical tokens):

| Zone | Grid | Center `(x, y)` & `r_iso` | Visual Iconography (`[T1]` Direct Scan Observation) | Words + Labels | `Op / Nom` (`Ratio`) | Key De-Drifted Stems | Internal `S158` / `S157` Stems | Primary External Port & Destination Folios |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| **`R1`** | `NW` | `(0.244, 0.188)` `r=0.118` | Rippled oval basin, blue/ochre petal collar, radial cilia, **4 cylindrical pipes** jutting SE toward `R5`, 9-line left margin note | `8w + 4l` (`12`) | `2 / 2` (`1.00`) | `acr, akkkkkla, akt, ba, gaq, iaiia, ka, kii, ta, ullib` | `S158`: `ba, ka, ta` · `S157`: `ka, kii, ta` | **Intake Port** -> `S149` (`81v`, Act III), `S069` (`34v`, Act Ib), `S015` (`6v`, Act Ia) |
| **`R2`** | `N` | `(0.550, 0.172)` `r=0.098` | **12-spoke dark-blue starburst** alternating with 12 starry ochre sectors, scalloped labeled bays, draining south via `C_25` | `6w + 2l` (`8`) | `2 / 0` (`2.00`) | `ao, bbc, kkkk` | `S158`: `ao` · `S157`: `ao, kkkk` | **Astral Intake** -> `S115` (`57v`, Act II), `S114` (`57r`, Act Ib), `S067` (`33v`, Act Ib) |
| **`R3`** | `NE` | `(0.836, 0.192)` `r=0.116` | **~100-star firmament** with 2 inner spiral text bands, **4 crenellated castle-turret clusters**, cloud arcs, NE corner quadrant | `20w + 2l` (`22`) | `0 / 3` (`0.00`) | `aa, aigi, bai, bi, cwaiacc, dalu, ggg, icc, ier, ir, irr, set, uccc` | `S158`: `aa, ggg, iiia, uccc` · `S157`: `aa, ier, ir, uccc` | **Act I/II Catalog** (`z=+0.90` Ia) -> `S009` (`3v`, Act Ib), `S011` (`4v`, Act Ia), `S019` (`8v`, Act Ia) |
| **`R4`** | `W` | `(0.252, 0.496)` `r=0.114` | **8-rayed ochre starry sunburst** inside multi-tier scalloped cloud lobes bisected by fold crease; eastern spout toward `R5` | `2w + 8l` (`11`) | `0 / 4` (`0.00`, `z=-2.63`) | `baa, biie, cac, gib, iaa, ibn, pa, qoa, ria, tr` | `S158`: `iaa, pa` · `S157`: `iaa, pa` | **Act II Wheel Port (`z=+2.28, p=0.029`)** -> `S124` (`68r`, Act II), `S179` (`100v–101r`, Act IV), `S117` (`58v`, Act II) |
| **`R5`** | `Center` | `(0.546, 0.496)` `r=0.168` | **Master Hub**: outer masonry rim with **8 batteries of paired/tripled tubular nozzles**, ~23 spoke labels, **4 bulbous urn-pillars** under blue floral/star canopy | `6w + 8l` (`14`) | `1 / 3` (`0.33`) | `aad, ai, an, bin, eta, igc, ikq, ka, kg, kk, kki, kla, tg` | **`#1` Anchor**: `S158` (`6`: `ai,an,eta,ka,kg,kk`) · `S157` (`8`: `ai,eta,ka,kg,kk,kki,kla,tg`) | **Act III Bath Hub** -> `S144` (`79r`, Act III), `S115` (`57v`, Act II), `S091` (`45v`, Act Ib) |
| **`R6`** | `E` | `(0.832, 0.496)` `r=0.116` | **Swirling pale-blue hydraulic pool**, 5 western stepped staircase notches, thick blue-green **pebble/droplet collar** | `0w + 2l` (`2`) | `0 / 1` (`0.00`) | `cbr, ie` | `S158`: `ie` · `S157`: `ie` | **Basin Node** -> `S011` (`4v`, Act Ia), `S004` (`1r`, Act Ia), `S113` (`56v`, Act Ia) |
| **`R7`** | `SW` | `(0.256, 0.808)` `r=0.125` | **Almond starry cellular seed** radiating wavy blue-green organic arms, floating pods, and **tethered SW miniature wheel-seal** | `6w + 9l` (`15`) | `0 / 3` (`0.00`) | `aie, ciic, ibb, ik, irq, ll, llgib, nbiccc, nheg, nsi, reh, rr, rrb` | `S158`: `rr` · `S157`: `ik, rr` | **Act II & Ia Port (`z=+2.24` II, `+1.86` Ia)** -> `S123` (`67v`, Act II), `S120` (`66r`, Act II), `S173` (`95v`, Act IV) |
| **`R8`** | `S` | `(0.546, 0.824)` `r=0.122` | **8-spoke dark-blue starburst** alternating with 8 starry ochre sectors & 8 labeled scalloped bays; feeds north via `C_58` | `0w + 2l` (`2`) | `0 / 0` (`0.00`) | `ac, cbc` | `S158`: `ac` · `S157`: `ac` | **Act II Wheel Port (`z=+2.60, p=0.045`)** -> `S070` (`35r`, Act Ib), `S004` (`1r`, Act Ia), `S128` (`70v`, Act II) |
| **`R9`** | `SE` | `(0.824, 0.814)` `r=0.124` | **Fortified arcade citadel ground-plan**, striped barrel vaults, **blue-white `X`-saltire square court**, 3 internal prose yards, **SE sun-face + plume** | `7w + 7l` (`14`) | `0 / 2` (`0.00`) | `aa, aag, bat, bt, crww, gii, hk, ike, ircliir, nng, rk, rr, uar` | `S158`: `aa, rr` · `S157`: `aa, aag, rr` | **Act IV Pharmacy Port (`z=+3.63, p=0.0024`)** -> `S165` (`89v–90r`, Act IV), `S169` (`93v`, Act IV), `S129` (`70v`, Act II) |
| **`C_ij`** | `Conduits` | `11` links (`6` w/ text) | `C_14` (`bbi, rr`), `C_23` (`dt`), `C_25` hourglass (`biie`), `C_36` twin conduit (`aabb, tio`), `C_47` X-sluice (`hiii, ig, b`), `C_58` chevron (`rgl`) | `8w + 2l` (`10`) | `0 / 0` (`0.00`) | `aabb, bbi, biie, dt, hiii, ig, rgl, rr, ti` | `S158`: `rr, ti` · `S157`: `ig, rr, ti` | **Act II/Ia/IV Conduits (`z=+2.70` II, `+2.47` Ia, `+1.87` IV)** -> `S085` (`42v`), `S170` (`94r`), `S098` (`49r`) |

> **[T1/T2] Discovery — Exact Origin of `S159`'s Codex-Wide Links**: In Phase 5 (`story_network.json`), `S159` exhibited strong whole-page links to `S124` (`68r`, Act II, `-log10 p = 4.28`), `S179` (`100v–101r`, Act IV, `-log10 p = 3.30`), `S165` (`89v–90r`, Act IV, `-log10 p = 2.69`), `S009` (`3v`, Act Ib, `-log10 p = 3.15`), and `S098` (`49r`, Act Ia, `-log10 p = 2.54`). Micro-segmentation resolves their exact spatial origins on the map: **`R4` (`W` Cloud-Star Disc)** drives the `S124` (`68r`) and `S179` (`100v–101r`) links via `baa, cac, ria`; **`R9` (`SE` Fortified Citadel)** drives the **Act IV Apothecary Jar** specialization (`z = +3.63`, `S165 89v–90r` and `S169 93v` via `hk, rk, ike`); **`R3` (`NE` Turreted Starfield)** drives `S009` (`3v`) via `ier, irr`; **`R5` (`Center` 4-Urn Nozzle Court)** links directly to **Act III Bath `S144` (`79r`)** via `kki, kla`; and **`C_ij` (`Causeways`)** drives `S098` (`49r`) and `S170` (`94r`) via `aabb, tio`!

---

## 4. Panel-by-Panel & Rotational Pinwheel Decoding of `S158` (`86v*` `#1` Hub) & `S157` (`85r/86v*`)

### 4.1 `S158` (`86v*`): Left Operational Column + Right 4-Corner Spire Rotational Pinwheel

Direct visual inspection and 4-angle pixel/Viterbi auditing reveal that the right half of `S158` (`x >= 0.47`) is framed by **four inward-pointing corner architectural/botanical finials** (**NW**: scale-roofed pavilion with tiny human faces peeking under scalloped arches; **NE**: scaled pod sprouting flame/leaf plumes; **SW**: cloud-skirted multi-tier nozzle turret matching `R5`'s rim nozzles on `S159`; **SE**: triple-beaded bulbous tower with twin horn spouts; **Center**: faint stepped masonry wall + 2-row loop tally sketch). Nested inside this frame are **five genuine prose blocks oriented across all four compass rotations (`0°, 90° CW, 180°, 270° CCW`)**:

| Zone | Physical Quadrant | Verified Orientation | Words | Frozen `0°` `Op/Nom` (`z_reg`) | Gallows `t/p/k/f` Init (`G10 't'`) | `-qo` Rate | Counter-Rotated `K=21` Viterbi Proof (`[T1]`) | Primary Act Port & Top Linked Folios |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **`S158_P1`** | Left-Upper (Folio `"86"`, Paras 1–2) | **`0°` L-to-R upright** | `107` | **`2.67`** (`+2.74`) | `16.7%` (`8.3%`) | `11.2%` | Upright baseline (`stroke = 2.66 px`) | **Act III (`z=+2.36`) & Act Ib (`z=+2.03`)** -> `S156` (`85r*`), `S144` (`79r`), `S193` (`107v`) |
| **`S158_P2`** | Left-Middle (Paras 3–4) | **`0°` L-to-R upright** | `131` | **`2.36`** (`+3.12`) | `6.7%` (`6.7%`) | `8.4%` | Upright baseline (`stroke = 2.62 px`) | **Act V Recipes (`z=+2.70, p=0.0056`)** -> `S193` (`107v`), `S192` (`107r`), `S201` (`113v`) |
| **`S158_P3`** | Left-Lower (Para 5, 15 lines) | **`0°` L-to-R upright** | `128` | **`4.83`** (`+3.97`) | `13.3%` (`6.7%`) | `16.4%` | Peak operational output column (`29 Op : 6 Nom`) | **Act III/IV/V Output** -> `S171` (`94v–95r`, Act IV), `S146` (`80r`, Act III), `S190` (`106r`, Act V) |
| **`S158_P4`** | Right-North (Top 9-line block) | **`0°` L-to-R upright** | `48` | **`1.00`** (`-0.31`) | `0.0%` (`0.0%`) | `10.4%` | Control `0°` wins (`Vit = -0.612`, `row/col = 3.80×`) | **Act V Recipes (`z=+2.28, p=0.017`)** -> `S201` (`113v`), `S199` (`112v`), `S142` (`78r`) |
| **`S158_P5`** | Right-Center Hub (3+5 lines) | **`0°` L-to-R upright** | `56` | **`4.50`** (`+3.68`) | **`62.5%`** (`12.5%`) | **`23.2%`** | Geometric pinwheel core (`18 Op : 4 Nom`) | **Act III (`z=+3.25, p=0.002`) & Act V (`z=+2.40, p=0.013`)** -> `S140` (`77r`), `S141` (`77v`), `S194` (`108r`) |
| **`S158_P6`** | Right-West Fold (7 vertical lines) | **`270° CCW` (bottom-to-top)** | `31` | `0.00` (unrot.) | `0.0%` (unrot.) | `0.0%` -> **restored** | **`+90° CW` turn (`PIL 270°`) wins**: `Vit -0.786 -> -0.619` (`+0.167`), `row/col = 2.05×`, **`5` `-qo` clauses restored** | Uprighted prose couples to `S133` (`72v`, Act II), `S010` (`4r`, Act Ia), `S207` (`116v`, Act V) |
| **`S158_P7`** | Right-East Outer (8 vertical lines) | **`90° CW` (top-to-bottom)** | `36` | `0.00` (unrot.) | `18.2%` (`12.1%`) | `0.0%` -> **restored** | **`-90° CCW` turn (`PIL 90°`) wins**: `Vit -0.789 -> -0.581` (`+0.209`), `row/col = 4.31×`, **`4` `-qo` clauses (`Op/N=1.40`)** | **Act II (`z=+3.20`), Act IV (`z=+3.11`), Act Ia (`z=+2.25`)** -> `S133` (`72v`), `S163` (`88v–89r`), `S179` (`100v–101r`) |
| **`S158_P8`** | Right-South (8 inverted lines + `"149"`) | **`180°` upside-down** | `52` | `0.00` (unrot.) | `10.0%` (`0.0%`) | `0.0%` -> **restored** | **`180°` turn wins**: `Vit -0.751 -> -0.626` (`+0.125`), `row/col = 1.64×`, **`3` `-qo` clauses (`Op/N=1.75`)** | Uprighted operational block -> `S134` (`73r`, Act II), `S052` (`26r`, Act Ia), `S133` (`72v`, Act II) |
| **`S158_D0`** | 4 Corner Spires & Wall/Tally Sketch | **Non-text decorative art** | `53` | `0.29` (`-1.78`) | — | `0.0%` | **FAILS prose gate at all 4 angles** (`NW Vit = -1.527`, `SE qo = 0` at `0°/90°/180°/270°`) | Isolated decorative apparatus boxes (`[T1]` false-positive filter) |

> **[T1] Rotational Pinwheel Theorem**: In unrotated `0°` coordinates, `P6`, `P7`, and `P8` appeared to have zero `-qo` operational suffixes (`op = 0`) because `0°` OCR sliced perpendicularly across `P6`/`P7`'s vertical lines and read `P8`'s `180°`-inverted lines upside-down (turning terminal `-qo` into initial `eq-`/`iqe-`). Counter-rotating `P6 (+90° CW)`, `P7 (-90° CCW)`, and `P8 (180°)` using the frozen `K=21` Viterbi catalog raises mean glyph log-likelihood by **`+0.125` to `+0.209`** and immediately restores **`12` `-qo` operational clauses** (`Op/Nom = 1.40` on `P7`, `1.75` on `P8`), while the **4 decorative corner spires (`D0`) fail at all 4 angles (`0` `-qo` clauses)**.

### 4.2 `S157` (`85r/86v*`): Three-Panel Astral-to-Prose Unfolded Strip (`B1..B5`)

| Block | Physical Panel | Verified Orientation | Words + Labels | `Op / Nom` (`Ratio`) | Key De-Drifted Stems | Primary External Port & Destination Folios |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **`S157_B1`** | Left Third — Solar 4-Sector Wheel (`85r*`) | **4-way centrifugal (`N:0°, E:90° CW, S:180°, W:270° CCW`)** around blue Human-Faced Sun & 4 cardinal busts (`W` sector `PIL 270°`: `row/col = 8.36×`, `Vit -0.773 -> -0.677`) | `18w + 0l` (`18`) | `0 / 0` (`0.00`) | `acn, ad, beg, et, ghqi, gnk, iir, inr, ipnf, ir, kgkk, nire` | **Act Ia (`z=+1.84, p=0.047`) & Act IV (`+1.25`)** -> `S171` (`94v–95r`, Act IV), `S133` (`72v`, Act II), `S181` (`101v–102r`, Act IV) |
| **`S157_B2`** | Middle Upper — Lunar 4-Ring Cloud Wheel | **4 concentric circular prose rings** around yellow profile Crescent Moon & blue-spotted cloud arches | `73w + 11l` (`84`) | `3 / 10` (`0.30`, `z=-2.11`) | `aa, ac, ae, ak, aka, akire, akn, anhe, bak, bb, bkkk, gi, iibsai, iiika` | **Act II Cosmic Wheels** -> `S125` (`68v`, Act II, `k=15` page lock!), `S197` (`111v`, Act V), `S134` (`73r`, Act II) |
| **`S157_B3`** | Middle Lower — Sub-Lunar 5-Line Caption | **`0°` L-to-R upright** horizontal legend beneath Lunar Wheel | `18w + 1l` (`19`) | `0 / 2` (`0.00`) | `am, efaa, eg, ehia, eq, et, fi, ge, hef, ig, iik, ki, la, pk, rc` | **Act II (`z=+1.76, p=0.056`)** -> `S093` (`46v`, Act Ib), `S134` (`73r`, Act II), `S117` (`58v`, Act II) |
| **`S157_B4`** | Right Upper — Upright Prose Sheet (Paras 1–2) | **`0°` L-to-R upright** (`4.8%` `-qo` suffix rate) | `102w + 2l` (`104`) | `11 / 12` (`0.92`) | `aa, aag, ad, aeh, ag, ahi, aiqa, ape, ata, eba, ebe, efg, ehcg, elucd` | **Act II (`z=+2.19, p=0.020`), Act Ib (`+1.58`), Act III (`+1.55`)** -> `S125` (`68v`), `S190` (`106r`), `S141` (`77v`) |
| **`S157_B5`** | Right Lower — Upright Prose Sheet (Paras 3–4) | **`0°` L-to-R upright** (`6.0%` `-qo` suffix rate, `9.3%` `G10 't'` opener) | `149w + 2l` (`151`) | `22 / 28` (`0.79`) | `aa, ae, ag, ah, ai, aik, ako, aqi, atg, bhpie, bkqef, cngc, egg, ehpef` | **Act III (`z=+1.09`) & Act V** -> `S198` (`112r`, Act V), `S127` (`69v–70r`, Act II), `S197` (`111v`, Act V) |

---

## 5. Internal `S157 <-> S158 <-> S159` Coupling & Five-Act Switchboard Ledger

### 5.1 Internal Vocabulary Flow Between the Map (`S159`) and Reverse Prose (`S158 / S157`) (`[T1/T2]`)
- **`9/9` spheres (`100%`)** on `S159` share de-drifted stems with **both `S158` and `S157`**.
- **Center Sphere `R5` (Nozzle-Rimmed 4-Urn Master Court)** is the **`#1` internal lexical anchor** of the entire foldout, sharing **`6` stems with `S158`** (`ai, an, eta, ka, kg, kk`) and **`8` stems with `S157`** (`ai, eta, ka, kg, kk, kki, kla, tg`), followed by **`R3` (NE Turreted Starfield)** (`aa, ggg, iiia, uccc` with `S158`; `aa, ier, ir, uccc` with `S157`) and **`R1` (NW 4-Pipe Basin)** (`ba, ka, ta` with `S158`; `ka, kii, ta` with `S157`).
- Visually and lexically, the reverse prose panels on `S157` and `S158` **operationalize** `S159`'s spatial map (`[T3]`): `S159` names the reservoirs, star-domes, cellular lobes, and fortified saltire court in Citation-Nominal grammar (`Op/Nom = 0.28`), `S157` bridges the Solar/Lunar wheels (`Op/Nom = 0.25`) into transitional prose (`Op/Nom = 0.82`), and `S158` wraps those stems in `-qo`, `eh-`, `th-`, and `t-/p-/k-` operational frames (`Op/Nom = 2.65`, BH FDR `q = 0.0012`) to dispatch procedures across all five Acts.

### 5.2 Macro-Compartment × Six-Act Routing Summary (`5,000` Permutations, BH FDR `q`-values, `[T1/T2]`)

| Macro-Compartment | Tokens | `Op/Nom` | Register `z` (`BH q`) | `Act Ia` (`Q0`) | `Act Ib` (`Q1`) | `Act II` (Wheels) | `Act III` (Baths) | `Act IV` (Jars) | `Act V` (Recipes) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`S159` Nine Spheres (`R1–R9`)** | `100` | **`0.28`** | **`-3.45`** (`0.0020`) | `-0.16` | `-0.78` | `+1.45` (`R4/R7/R8`) | `-1.80` (`R5->79r`) | `+0.64` (**`R9 z=+3.63`**) | `-2.34` |
| **`S159` Causeways (`C_14..C_58`)** | `10` | `0.00` | `-0.18` (`1.0000`) | **`+2.44*`** | `+0.98` | **`+2.73*`** | `-0.28` | `+1.83` | `-0.31` |
| **`S157` Astral Wheels (`B1–B3`)** | `121` | **`0.25`** | **`-2.42`** (`0.0261`) | `-0.79` (`B1 +1.84*`) | `-1.53` | `+1.19` (`S125 68v`) | `-2.57` | `+0.70` | `-2.12` |
| **`S157` Right Prose (`B4–B5`)** | `255` | `0.82` | `-2.05` (`0.0569`) | `+0.59` | `+1.54` | `+1.65` (`B4 +2.19*`) | **`+1.64*`** | `+0.51` | `+0.84` |
| **`S158` Upright Core (`P1–P5`)** | `470` | **`2.65`** | **`+7.41`** (**`0.0012`**) | `-0.81` | `+1.20` (`P1 +2.03*`) | `-4.52` | **`+2.93**` (`q=0.036`)** | `-1.89` | **`+4.43**` (`q=0.007`)** |
| **`S158` Rotated Pinwheel (`P6–P8`)** | `119` | `0.00` -> **`1.40–1.75` up.** | `-3.22` (unrot.) | `+0.69` (`P7 +2.25*`) | `-2.06` | `+1.57` (`P7 +3.20*`) | `-2.54` | `+0.44` (`P7 +3.11*`) | `-3.77` |

### 5.3 Top Codex-Wide Hypergeometric Hub Edges (`p < 0.005`) Traced to Sub-Zones (`[T1]`)

- **`S157 -> S125` (`68v`, Act II Cosmic Wheel)**: `k = 15` shared rare cores (`-log10 p = 6.49`), originating in `B1, B2, B3, B4` (`ahi, aik, ata`).
- **`S159 -> S124` (`68r`, Act II Star Sectors)**: `k = 6` shared rare cores (`-log10 p = 4.28`), originating in `R3, R4, R9, CAUSEWAYS` (`baa, baic, cac`).
- **`S157 -> S122` (`67r`, Act II Solar/Star Wheel)**: `k = 7` shared rare cores (`-log10 p = 3.86`), originating in `B1, B2, B4, B5` (`ec, gac, gat`).
- **`S158 -> S194` (`108r`, Act V Star-Recipe Canon)**: `k = 23` shared rare cores (`-log10 p = 3.64`), originating in `P1, P2, P3, P4` (`aig, aiqib, ait`).
- **`S158 -> S121` (`66v`, Act II Cosmic Margin/Wheel)**: `k = 10` shared rare cores (`-log10 p = 3.54`), originating in `P1, P2, P3, P7` (`aig, cb, cca`).
- **`S158 -> S133` (`72v`, Act II Star-Bearer Wheel)**: `k = 14` shared rare cores (`-log10 p = 3.45`), originating in `P1, P2, P3, P5` (`aab, aik, aq`).
- **`S159 -> S207` (`116v`, Act V Coda)**: `k = 3` shared rare cores (`-log10 p = 3.44`), originating in `R3, R4, R7` (`ggg, ibb, ria`).
- **`S158 -> S173` (`95v`, Act IV Organ-Jar Pharmacy)**: `k = 10` shared rare cores (`-log10 p = 3.29`), originating in `P2, P3, P4, P7` (`aab, aiqib, bkk`).
- **`S159 -> S009` (`3v`, Act Ib Operative Plant)**: `k = 4` shared rare cores (`-log10 p = 3.15`), originating in `R3, R9` (`bt, hk, ier`).
- **`S158 -> S053` (`26v`, Act Ia Q0 Herbarium)**: `k = 11` shared rare cores (`-log10 p = 2.94`), originating in `P1, P2, P3, P5` (`ata, bt, cn`).
- **`S158 -> S176` (`99r`, Act IV Multi-Jar Pharmacy)**: `k = 16` shared rare cores (`-log10 p = 2.91`), originating in `P1, P2, P3, P4` (`aab, aiki, akin`).
- **`S158 -> S151` (`82v`, Act III Hydro-Thermal Bath)**: `k = 13` shared rare stems (`-log10 p = 3.19` in `stem_p005`) + `S146` (`80r`, Act III) & `S148` (`81r`, Act III) in `core_p005`, completing **`S158`'s `5/5` Act & `6/6` Division reach**.

---

## 6. Epistemic Ledger (`[T1] / [T2] / [T3]`)

- **`[T1 — Direct Physical & Statistical Fact]`**: `100.00%` token/label assignment (`1,065` `corpus_v4` words + `62` `labels_v4` labels across `24` zones, `9/9` spheres populated); 4-way cardinal baseline rotation on `S158` (`0°, 90° CW, 180°, 270° CCW`) and `S157` (`B1` Solar Wheel) with counter-rotated frozen `K=21` Viterbi gains up to `+0.209` and `12` restored `-qo` clauses vs complete 4-angle rejection of decorative corner spires `D0`; omnibus register specialization (`z = +8.76, q = 0.0003`), Act-routing specialization (`z = +4.83, q = 0.0004`), and `S158` vs `S159` register inversion (`Op/Nom = 2.65` vs `0.28`, `z = +5.34, q = 0.0003`).
- **`[T2 — Replicated Cross-Codex Network Structure]`**: `S158` `#1` codex betweenness (`bc = 0.1860, q = 0.0410`, `5/5` Acts & `6/6` Divisions), `S158` Upright Core enrichment into **Act V Star-Recipes (`z = +4.43, BH FDR q = 0.007`)** and **Act III Baths (`z = +2.93, BH FDR q = 0.036`)**, **`S159_R9` enrichment into Act IV Jars (`z = +3.63, p = 0.0024`)**, **`S159_R4/R7/R8` enrichment into Act II Wheels (`z = +2.24` to `+2.60`)**, and **`9/9` `S159` spheres sharing stems with both `S158` and `S157`** (`R5` `#1` internal anchor).
- **`[T3 — Structural-Architectural Synthesis]`**: The `85–86` broadsheet functions as the workshop's master cross-indexing table: unfolded on one face (`S159`), it displays the static nine-sphere spatial/hydraulic/architectural taxonomy in Citation-Nominal labels (`Op/Nom = 0.28`); turned over (`S157 + S158`), it provides a 4-way table-rotatable operational switchboard (`Op/Nom = 2.65–4.83`) translating astral/spatial coordinates into hydro-thermal bath regimens (Act III), apothecary vessel compounding (Act IV), and star-indexed recipes (Act V). Zero natural-language phonetic glosses are claimed or required.
