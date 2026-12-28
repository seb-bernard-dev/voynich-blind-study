# The Voynich Manuscript (*Beinecke MS 408*) — Phase 19 Public Scientific Edition

**Direction Credit:** Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation  
**Source Manuscript:** *Beinecke MS 408 ("The Voynich Manuscript")*, **Beinecke Rare Book and Manuscript Library, Yale University** (`New Haven, Connecticut, USA`)  
**Digital Facsimile ID:** `2002046` · **Official Collection URL:** <https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript>  
**Release Date:** `2026-12-28` · **Blind Proof Vault Baseline:** `638 / 638` Frozen Blind Tests (`80` Suites) + Phase 19 Public Verification Suite

> **Institutional Acknowledgment:** This investigation was made possible by the Beinecke Rare Book and Manuscript Library, Yale University, which placed the high-resolution public-domain digital facsimile of Beinecke MS 408 (Digital Facsimile ID 2002046) in open online access for scholars and independent researchers worldwide. We gratefully credit Yale University and the Beinecke Library as the institutional steward of Beinecke MS 408.

---

## Two-Chamber Scientific Architecture (Zero Bias, Zero Hallucination)

- **Chamber 1 — Permanently Frozen Blind Proof Vault (Phases 1–18 · `638 / 638` Tests):** All primary physical, paleographic, grammatical, cryptanalytic, and information-theoretic proofs (`atlas/`, `FINDINGS.md`, `MANUSCRIPT_MONOGRAPH.pdf`, `FINAL_RESEARCH_PAPER_V18.*`, `data/v3..v18/`) were produced inside an automated zero-reference firewall (no EVA, no prior Voynich scholarship, no external dictionary) and remain **100% unmodified**.
- **Chamber 2 — Phase 19 Public Edition (This Release):** Unmasks the manuscript as *The Voynich Manuscript (Beinecke MS 408)*, honors Yale University's Beinecke Library, delivers fluent illustrated human translations separating `[T1 PROVEN]` structure from `[T3 BOUNDED CANDIDATE]` `~1500` apothecary readings, and maps all 18 blind phases against one century of classical Voynich scholarship.
- **Human-Directed AI Research Experiment & Local Compute Disclosure:** Conceived and directed by **Sébastien Bernard** (born from a long-standing independent curiosity about *Beinecke MS 408*), coordinating multi-agent specialist and read-only verifier swarms predominantly powered by Google's **Gemini** family (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**), complemented by exploratory/cross-check audit work (Phases 8–10) with **OpenAI** (**Astra**). Nearly all quantitative measurements, image/spectral forensics, `10,000`-permutation BH FDR tests, Inverse-`H2` peeling, Optimal Transport alignments, and **`692+` automated unit tests** ran locally on Sébastien's macOS computer in open-source **Python 3.13** (**NumPy**, **SciPy**, **Pillow (PIL)**, **scikit-image**, **NetworkX**), **Poppler** (`pdfinfo`, `pdftoppm`, `pdftotext`), **Node.js**, and **Headless Chrome**. *No AI opinion or intuition was ever accepted on faith* — deterministic local code, read-only verifiers, planted positive controls, and our `0 / 100` fake-key Anti-Pareidolia Harness decided every verdict.

---

## Quick Start — Exploring the Public Edition Offline

1. **Interactive Public Magazine & Human Translation Portal (Recommended Starting Point):**
   Open [`public_edition/index.html`](public_edition/index.html) directly in any modern browser (works 100% offline right out of the zip bundle!).
   - Smooth-scroll 7-chapter illustrated story with full-screen lightbox zoom across all 14 museum plates.
   - Interactive **18-Passage Human Translation Explorer** (Herbal, Astronomical Wheels, Bathhouse, Rosettes & 66r Key, Pharmaceutical Jars, and 5 Quire-20 Starred Recipes) with section filters, instant search, real *Beinecke MS 408* thumbnails, inline plant/jar miniatures, `[T1]` Proven Operational English, and `[T3]` Bounded `~1500` Guild Overlay.
   - Interactive **10-Point Blind vs. Classical Scholarship Concordance** and **18-Phase Detective Timeline**.
   - 1-click links to every PDF, reader, and blind observatory tool.

2. **Flagship Human-Readable Illustrated Monograph (`20–30` US Letter Pages):**
   Open [`VOYNICH_FINAL_HUMAN_REPORT.pdf`](VOYNICH_FINAL_HUMAN_REPORT.pdf) (or browse [`public_edition/VOYNICH_FINAL_HUMAN_REPORT.html`](public_edition/VOYNICH_FINAL_HUMAN_REPORT.html) / [`VOYNICH_FINAL_HUMAN_REPORT.md`](VOYNICH_FINAL_HUMAN_REPORT.md)).
   - Synthesizes all `205` surviving folios, `35,816` clean words, `324` starred recipes, Two-Layer `H2` (`RMS-z = 0.4742`), `-81.6%` uncertainty collapse, and `6.92×` Botanical Species Automorphism Barrier with **14 embedded museum figures** (all 4 new `v19_*.png` plates + 10 cornerstone proof plates).

3. **205-Page Interactive Open-Book Reader & Live Key-Tester:**
   Open [`atlas/translations.html`](atlas/translations.html) to browse all `205` folios and `324` recipes with one-click Top-300 `~1500` Candidate Glossary Overlay and the live 5-Gate Anti-Pareidolia `"Test Your Own Key"` sandbox.

4. **30-Tab Sealed Blind Scientific Observatory & Blind Technical Monographs:**
   - [`atlas/index.html`](atlas/index.html) — Complete 30-Tab Offline Codex Observatory (Chamber 1 frozen vault).
   - [`FINAL_RESEARCH_PAPER_V18.pdf`](FINAL_RESEARCH_PAPER_V18.pdf) — 15-Page Blind Technical Paper.
   - [`MANUSCRIPT_MONOGRAPH.pdf`](MANUSCRIPT_MONOGRAPH.pdf) — 57-Page 18-Chapter Blind Scientific Monograph.

5. **Companion Phase 19 & Phase 18 Markdown Reference Books:**
   - [`VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md`](VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md) — Complete 18-Passage Illustrated Reader Guide (`public_edition/data/human_translations_18.json`).
   - [`BLIND_VS_CLASSICAL_VOYNICH_SCHOLARSHIP_V19.md`](BLIND_VS_CLASSICAL_VOYNICH_SCHOLARSHIP_V19.md) — Complete 10-Point Scholarship Concordance & 18-Phase Ledger (`public_edition/data/scholarship_concordance_v19.json`).
   - [`MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md`](MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md) — Full Top-300 Optimal-Transport Candidate Glossary.

---

## Independent Verification & Cryptographic Checksums

Verify every single automated test (all `638` frozen Chamber-1 blind tests + all Phase 19 public-edition tests):

```bash
python3 -m unittest discover -s tests -v
```

Verify 100% SHA-256 cryptographic integrity of the Phase 19 Public Edition:

```bash
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V19.txt
```

Verify the self-contained offline share archive (`VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip`) without unpacking:

```bash
python3 -c "import zipfile; z = zipfile.ZipFile('VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip'); assert z.testzip() is None; print('ZIP OK:', len(z.namelist()), 'files')"
```

*(Note: Raw source scan `2002046.pdf` is excluded from `VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip`; official high-resolution facsimiles are hosted directly by Yale University's Beinecke Rare Book and Manuscript Library at <https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript>.)*
