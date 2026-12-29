# Phase 7 Frontier #1: Visual-Taxonomic Grounding of the 1-Page Scribal Desk Chart

This document presents the **100% Zero-Reference Visual-Taxonomic Grounding** of the 1-Page Coupled Desk Chart (reconstructed in Phase 6). It details the rigorous 10,000-permutation statistical audit of morphological, geometric, and chromatic features extracted from all 205 illustrated manuscript scans, demonstrating how the scribal workshop deployed the grammar of the Desk Chart.

## 1. Direct Pixel & Geometric Visual Feature Extraction (Strict Text Masking)

To test whether the 18 MDL blocks of the Desk Chart carry semantic or visual-taxonomic meaning, we first extracted objective physical measurements directly from the high-resolution codex scans (`S004..S208`).

Crucially, this extraction employed **Strict Text Masking**: every single one of the 36,002 corpus words and 1,079 diagram labels was masked out with a conservative 6px padding. 
- **0px Leakage Verified**: Exhaustive validation confirms that zero text-box pixels leaked into the non-text illustration masks used for chromatic unmixing.
- **Act I Botanical Morphology (112 plant pages)**: Measured top inflorescence wash palette (blue/red), mid-zone foliage density and serration index, and bottom-zone root morphology (compact/bulbous vs branched/fibrous).
- **Act II Wheels (26 pages)**: Measured spoke/sector geometry, radial wash palette, and exact normalized radial ring zone (`center_core`, `inner_ring`, `outer_rim`) for 402 wheel diagram labels.
- **Act III Baths/Conduits (20 pages)**: Quantified green pool dominance vs blue conduit flow.
- **Act IV Organ-to-Jar Pharmacy (16 pages)**: Extracted native-resolution 160x160 non-text local neighborhoods around all 252 label bboxes, classifying Central Tall Apothecary Vessel Labels vs Detached Cut-Organ Row Labels based on layout coordinates.

## 2. Rigorous Controlled Permutation Testing & The Macro Confound

Raw codex-wide correlation tests (comparing Desk-Chart block distributions against visual features) yield massive false positives (Macro BH q < 0.05). However, these are driven purely by macroscopic shifts in **Scribe Hand** and **Thematic Act** (e.g., Scribe Q1 favoring Act III green pools and a specific linguistic register).

To establish genuine visual-taxonomic locks, we ran **10,000 Exact Stratified Permutations**, permuting page and label linguistic assignments **strictly within identical (Act x Quill) strata**, and computing exact Benjamini-Hochberg (BH) Step-Up FDR `q`-values.

### Honest [T1] Null Discoveries
When controlling for the exact Scribe and Act:
1. **No Color Cipher**: The raw associations between painted flower/root colors or green wash pools and specific Desk-Chart blocks entirely vanish (BH q >= 0.44). The 18 MDL blocks **do not** encode paint palette or visual taxonomy.
2. **Uniform Botanical Morphology**: Root shape (bulbous vs fibrous) and leaf contour do not lock onto specific slot families or top 60 de-drifted stems (BH q >= 0.24). The scribes utilized a uniform grammar regardless of the specific plant depicted.

## 3. [T1] Surviving Intra-Act IV Pharmacy Locks

The 10,000-permutation audit revealed precise, statistically significant architectural locks inside Act IV:

### A. Same-Scribe Page-Layout Shift (Whole-Plant vs Organ-to-Jar)
Holding Act IV and Scribe (Q0/Q1/Q2) constant across 24 intercalated folios:
- Switching from a Whole-Plant folio (12 pages) to an Organ-to-Jar Pharmacy spread (12 pages) suppresses the closed-coda **Table B Block B_R05** from 10.6% to 6.5% (r=-0.668, z=-3.00, BH q=0.0108).
- A rigorous paragraph-only control (excluding all labels) confirms this shift in the prose itself (BH q=0.0180).

### B. Within-Page Container vs Detached-Ingredient Label Lock
Permuting the 252 Act IV labels strictly within each identical page (eliminating all page-level confounds):
- **Central/Left Tall Apothecary Vessel labels** carry a Tall-Core glyph (t, b, k, f, p, h, s) on **80.3%** of labels.
- In contrast, the adjacent **Cut-Root and Leaf labels** carry a Tall-Core glyph on only **58.6%** of labels.
- This Within-Page structural disparity is highly significant (z = +2.79, p = 0.0075, BH FDR q = 0.0450).
- The Tall-Initial masthead rate (Ø + Tall_Core) rises from 29.3% on plant organs to 45.9% on storage vessels, confirming that specific coordinates on the Desk Chart systematically distinguish containers from their ingredients on the exact same folio.

## 4. Visual Evidence Plates

The results of this analysis are fully documented in three high-resolution museum-grade plates:
1. **`tax_desk_chart_visual_locks.png`**: The 1-Page Desk Chart highlighting Macro unstratified heatmaps vs Strict Within-(Act x Scribe) Nulls, plus the surviving Act IV B_R05 layout shift.
2. **`tax_botanical_jar_feature_atlas.png`**: High-res real scan crops illustrating the extracted botanical morphology zones (Act I) and Organ-to-Jar tiers (Act IV).
3. **`tax_label_patch_grounding.png`**: Comprehensive 1,079-label spatial and chromatic grounding scorecard, detailing the Act IV Jar vs Organ Tall-Core lock, Act II Wheel Rings, and S159 Sphere-vs-Pipe analysis.
