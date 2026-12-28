# Artifact 2002046 — Phase 15 Complete Offline Scientific Release (`v15`)

This release packages the complete, 100% offline, zero-reference empirical investigation of the 214-page early-modern illustrated codex (`2002046.pdf`, `205` surviving content scans) across **Phases 1 through 15**, including the interactive 27-tab HTML5 Observatory, the 15-Chapter Illustrated Scientific Monograph PDF, all capstone structural translation and forensic reports, and cryptographic SHA-256 verification manifests.

> **Offline & Epistemic Guarantee:** Every HTML viewer, chart, glyph sprite, and PDF plate runs directly via `file://` with **zero external URLs**, **zero network calls**, **zero external transcription schemes**, and **zero fabricated vernacular word glosses**.

---

## Quick Start — Opening the Deliverables

1. **Interactive Codex Observatory v15 (27 Unwrapped Visible Tabs):**
   Open [`atlas/index.html`](atlas/index.html) directly in any modern browser (Chrome, Safari, Firefox, Edge — no local web server needed).
   - **Tab 1 — `Current Findings (Ph.1–15)`:** Executive scorecard, self-audit ledger, and clickable 34-milestone master table across Phases 1–15.
   - **Tab 2 — `Phase 15: Living Machine & Cognate Rosetta`:**
     * *Panel 1:* Act III Hydraulic Baths (`75r–84v`) & `85–86` Switchboard Visual-to-Layer-1 Reader (`24` scans, `7,623` clean words, `188` paragraphs, `6/6 [T1]` single-scribe `Q1` control on `S156 85r*`, `28/28 [T1]` Act V supply).
     * *Panel 2:* Clean `770`-Label Structural Ontology Explorer (Act IV within-page Jar vs Cut-Organ `Tall_Core +20.3 pp [T1]`, Act II `12`-Wheel Circular Mantel `r = +0.3175 [T1]` & Outer-ring Onset contraction `-20.9 pp [T1]`).
     * *Panel 3:* Residual `69%` `Q0 ↔ Q1` Layer-1 Resolution (`86.09%` hapax floor, Acts II+IV+V exact zero excess, `0/447` cognate rules `[T3]`, Quire-locked `k = 5` workshop sub-hands `W1–W5`) + click-to-zoom gallery of all `6` Phase 15 plates.
   - **Tabs 3–27:** Complete preserved interactive archives from Phases 1–14 (324 Translated Act V Recipes, 48-Plant Botanical Bridge Test, 42-Operator Periodic Table, 300-Stem Inflection Dictionary, Inverse-`H2` Decoder, Two-Layer Hybrid Tournament, 1-Page Desk Chart, 85–86 Switchboard, Raw-Pixel Audits, and Codex Map).

2. **Standalone Plain-Language Reader Guide (Phases 1–15):**
   Open [`atlas/current_findings.html`](atlas/current_findings.html) for a fast, single-page plain-language synthesis with direct deep-links into every tab and raw-pixel viewer.

3. **15-Chapter Illustrated Scientific Monograph PDF:**
   Open [`MANUSCRIPT_MONOGRAPH.pdf`](MANUSCRIPT_MONOGRAPH.pdf) (compiled via Headless Chrome vector print-to-PDF; clickable 1-page Table of Contents `#chapter-1..#chapter-15`, embedded `G01–G21` glyph sprites, cumulative Proof Ledger in Chapter 8, and all 6 Phase 15 plates in Chapter 15).

4. **Capstone Structural Translation Books & Forensic Reports (Markdown):**
   - [`FINDINGS.md`](FINDINGS.md) — Cumulative technical findings across `§§1–19` (Phases 1–15).
   - [`ACT_III_BALNEOLOGY_DECODED_V15.md`](ACT_III_BALNEOLOGY_DECODED_V15.md) — Complete 24-scan / 188-paragraph Layer-1 structural reading of Act III Hydraulic Baths (`75r–84v`) & the `85r–86v` Switchboard.
   - [`LABEL_ONTOLOGY_V15.md`](LABEL_ONTOLOGY_V15.md) — Clean `770`-label structural ontology (Act IV Jars vs Cut-Organs & Act II `12`-Wheel cycles).
   - [`DIALECT_AND_COGNATE_FORENSICS_V15.md`](DIALECT_AND_COGNATE_FORENSICS_V15.md) — Resolution of the residual `69%` `Q0 vs Q1` Layer-1 enigma, Cognate Rosetta audit, and Quire-locked `k = 5` workshop sub-hands.
   - [`ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md`](ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md) — Complete structural translation of all `324` clean Act V star-recipes (`9,835` slots).
   - [`BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md`](BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md) — Firewalled `[T3]` 48-plant botanical-morphology bridge test & `[T1]` Book Ib `9.64×` blue-floral split.
   - [`PERIODIC_TABLE_OF_OPERATORS_V13.md`](PERIODIC_TABLE_OF_OPERATORS_V13.md), [`WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md`](WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md), [`INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md`](INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md) — Phase 13 Layer-1 operator grammar, 300-stem dictionary & Inverse-`H2` decoder.
   - [`SCRIBAL_WORKSHOP_DESK_CHART.md`](SCRIBAL_WORKSHOP_DESK_CHART.md), [`MASTER_SWITCHBOARD_85_86.md`](MASTER_SWITCHBOARD_85_86.md), [`HISTORICAL_WORKSHOP_CONTEXT.md`](HISTORICAL_WORKSHOP_CONTEXT.md) — Physical Desk Chart, Switchboard micro-decoding, and historical workshop context.

---

## Verifying Cryptographic Integrity (SHA-256)

From the root of the workspace (or the unpacked release directory containing `data/v15/`), verify all 19 flagship Phase 14+15 deliverables against [`RELEASE_SHA256_V15.txt`](RELEASE_SHA256_V15.txt):

```bash
shasum -a 256 -c RELEASE_SHA256_V15.txt
```

Every line must report `OK`. On Linux, run `sha256sum -c RELEASE_SHA256_V15.txt`.

To verify the portable release bundle [`MANUSCRIPT_RELEASE_V15.zip`](MANUSCRIPT_RELEASE_V15.zip) without extracting:

```bash
python3 -c "import zipfile; z = zipfile.ZipFile('MANUSCRIPT_RELEASE_V15.zip'); assert z.testzip() is None; print('ZIP OK:', len(z.namelist()), 'files')"
```

*(Note: The original source scan `2002046.pdf` is intentionally excluded from `MANUSCRIPT_RELEASE_V15.zip` to keep the portable bundle lightweight and cleanly separated from raw source media.)*
