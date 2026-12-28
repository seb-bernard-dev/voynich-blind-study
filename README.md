# Unmasking the Voynich Manuscript (*Beinecke MS 408*)

### An 18-Phase Independent Blind Computational & Forensic Investigation — Bilingual Public Edition (`EN` | `FR-CA`)

[![Tests](https://img.shields.io/badge/Automated%20Tests-692%2B%20Passing-19684c?style=flat-square)](tests/)
[![Frozen Blind Vault](https://img.shields.io/badge/Chamber--1%20Blind%20Vault-638%20%2F%20638%20Frozen-162b49?style=flat-square)](RELEASE_SHA256_V18.txt)
[![Languages](https://img.shields.io/badge/Edition-EN%20%7C%20FR--CA-9d6718?style=flat-square)](public_edition/index.html)
[![License](https://img.shields.io/badge/License-MIT%20%2B%20CC%20BY%204.0-393282?style=flat-square)](LICENSE)
[![Source Facsimile](https://img.shields.io/badge/Source-Yale%20Beinecke%20MS%20408-17657a?style=flat-square)](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript)
[![Live Interactive Site](https://img.shields.io/badge/Live%20Interactive%20Site-voynich--blind--study.pages.dev-f38020?style=flat-square)](https://voynich-blind-study.pages.dev/)
[![Zenodo DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25727580.svg)](https://doi.org/10.5281/zenodo.25727580)

**Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation**  
**Source Manuscript:** *Beinecke MS 408 ("The Voynich Manuscript")*, **Beinecke Rare Book and Manuscript Library, Yale University** (Digital Facsimile ID `2002046` · [Official Yale Collection Portal](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript))  
**Contact & Open Archive:** [`sbernard-qc@proton.me`](mailto:sbernard-qc@proton.me) · [LinkedIn](https://www.linkedin.com/in/s%C3%A9bastien-bernard-a739a730/) · [GitHub Repository](https://github.com/seb-bernard-dev/voynich-blind-study) · [GitHub Releases (`v1.0.0`)](https://github.com/seb-bernard-dev/voynich-blind-study/releases/tag/v1.0.0) · [Zenodo Archive](https://zenodo.org/)  
**Version:** `1.0.0` · **Release Date:** `2026-12-28` · **Zenodo DOI:** [`10.5281/zenodo.25727580`](https://doi.org/10.5281/zenodo.25727580)

> **Résumé en français canadien (`fr-CA`) :**  
> Conçue et dirigée par **Sébastien Bernard**, cette enquête informatique et forensique menée en **18 phases à l'aveugle** sur les `205` folios survivants du manuscrit de Voynich (*Beinecke MS 408*, Université Yale) prouve que l'ouvrage n'est pas un canular aléatoire, mais un **compendium médico-astrologique, balnéologique et apothicaire** (`G7`, Jaccard `97.22` %) issu d'un milieu cisalpin / de la vallée du Pô (`~1450–1510`), rédigé dans une écriture compositionnelle à deux couches (`H2`, `RMS-z = 0.4742`, `12/12` invariants à `< 1σ`) dont le cahier-clé de 12 pages (**Quire 8**, ff. 59–64) a été excisé chirurgicalement (`7/7` tests FDR, `z = +4.95`).  
> **« Ce travail est une exploration, et non une déclaration de découverte. »** — *Sébastien Bernard*  
> **Lire directement en français (CA) :** [Histoire illustrée en 5 minutes (`PDF`)](VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf) · [Rapport complet illustré (`27 p., PDF`)](VOYNICH_RAPPORT_FINAL_FR_CA.pdf) · [Portail interactif bilingue (`#lang=fr`)](public_edition/index.html#lang=fr) *(ou `/fr` sur le site Cloudflare Pages)*.

---

## A Note from the Author

> I have been fascinated by the mysteries surrounding the Voynich Manuscript since I was young.
>
> I approach this investigation not as a professional cryptographer, historian, or linguist, but as an independent thinker, programmer, entrepreneur, and technologist passionate about pushing the boundaries of modern tools.
>
> This project is an orchestrated experiment driven by curiosity, unconventional thinking, technological exploration, and practical problem-solving. My intention in publishing these findings is not to claim that I have deciphered the manuscript, but rather to share empirical observations, explore alternative hypotheses, raise new questions, and contribute constructively to the broader research effort.
>
> I have tremendous respect for the researchers, scholars, and independent investigators who have devoted their time and expertise to studying this extraordinary manuscript. My work is not intended to undermine their contributions or dismiss existing theories.
>
> Some of these observations may prove meaningful, while others may ultimately prove mistaken. I welcome constructive criticism, independent verification, and open discussion. Ultimately, this is my perspective on one of history's most enduring unsolved mysteries, explored through the lens of modern technology and intellectual curiosity.
>
> **This is an exploration, not a declaration of discovery.**  
> — *Sébastien Bernard*

<details>
<summary><strong>Mot de l'auteur (Version intégrale en français canadien)</strong></summary>

> Les mystères qui entourent le manuscrit de Voynich me fascinent depuis ma jeunesse.
>
> J'aborde cette enquête non pas à titre de cryptographe, d'historien ou de linguiste professionnel, mais comme penseur indépendant, programmeur, entrepreneur et passionné de technologie animé par le désir de repousser les limites des outils modernes.
>
> Ce projet est une expérience orchestrée, portée par la curiosité, une approche non conventionnelle, l'exploration technologique et l'expérience pratique en résolution de problèmes. Mon intention en publiant ces résultats n'est pas de prétendre avoir déchiffré le manuscrit, mais plutôt de partager des observations empiriques, d'explorer des hypothèses alternatives, de soulever de nouvelles questions et de contribuer de façon constructive à l'effort collectif de recherche.
>
> J'éprouve un immense respect pour les chercheurs, les universitaires et les enquêteurs indépendants qui consacrent leur temps et leur expertise à l'étude de ce manuscrit extraordinaire. Ce travail ne vise nullement à diminuer leurs contributions ni à écarter les théories existantes.
>
> Certaines de ces observations se révéleront peut-être utiles, tandis que d'autres pourront s'avérer inexactes. J'accueille avec ouverture les critiques constructives, les vérifications indépendantes et la discussion ouverte. En somme, il s'agit simplement de ma perspective sur l'une des énigmes les plus fascinantes de l'histoire, explorée à travers le prisme de la technologie moderne et de la curiosité intellectuelle.
>
> **Ce travail est une exploration, et non une déclaration de découverte.**  
> — *Sébastien Bernard*

</details>

---

## What Was Discovered — Plain-English & Scientific Summary

This project used a strict **Two-Chamber Scientific Architecture** to eliminate confirmation bias and pareidolia:

- **Chamber 1 — Permanently Frozen Blind Proof Vault (Phases 1–18 · `638 / 638` automated unit tests across `80` suites):** Every physical, paleographic, grammatical, cryptanalytic, and information-theoretic measurement was produced inside an automated zero-reference firewall (no EVA transcription, no prior Voynich literature, no external historical guesses). All Chamber-1 deliverables (`atlas/`, `FINDINGS.md`, `FINAL_RESEARCH_PAPER_V18.*`, `MANUSCRIPT_MONOGRAPH.pdf`, `data/v3..v18/`) are cryptographically frozen ([`RELEASE_SHA256_V18.txt`](RELEASE_SHA256_V18.txt), `23/23 OK`).
- **Chamber 2 — Public Attribution, Bilingual Edition & Pro Publishing Kit (Phases 19–22):** Unmasks *Beinecke MS 408* to honor Yale University's Beinecke Library, delivers fluent illustrated English & Canadian French (`fr-CA`) translations separating **`[T1 PROVEN]`** operational structure from **`[T3 BOUNDED CANDIDATE]`** `~1500` apothecary readings, maps all 18 blind phases against a century of classical scholarship, and packages a turnkey automated GitHub + Zenodo + Cloudflare Pages release.

### Cornerstone Verified Findings (All Dynamically Verified from Chamber-1 JSONs)

| Pillar | Plain-English Finding | Headline Verified Metric |
| :--- | :--- | :--- |
| **1. Origin & Genre** | Not random gibberish — matches an integrated **Medico-Astrological Balneo-Spagyric & Apothecary Guild Compendium** from the **Po-Valley / Sub-Alpine Cisalpine milieu (`~1450–1510`)** | Genre `G7` Jaccard `97.22%` (`100%` MC win rate); Milieu `M1` `96.88%` (`q = 0.0012`); swallowtail merlons `p = 0.0138` |
| **2. Physical Production** | Illustrations were drawn **first**, text was written **strictly left-to-right** wrapping ink contours, and pigment washes were brushed **last** | Drawing-first `r = 0.9796` (`p = 2.61e-08`); LTR recto `z = +19.19`, verso `z = +17.94`; wash-last `p = 3.92e-15` |
| **3. Scribes & Currier A/B** | **Five workshop sub-hands (`W1–W5`)** bound strongly to quires (`z = +20.88`), while the apparent "two-language" split in Acts II/IV/V **vanishes completely** once topic/section is controlled | Residual cross-scribe excess JSD `-0.00439` (`q = 0.8821`, null!); blue-blossom botanical split `9.64×` (`q = 0.00070`) |
| **4. Compositional Script** | A **21-grapheme featural / compositional writing system** built from `8` stroke primitives, `42` periodic slot modifiers, and an `18`-block desk-chart grammar | Visual-vs-contextual Mantel `r = 0.4289` (`z = +6.45`); `f.57v` ring period `17` (`z = +6.73`); desk-chart token compliance `99.93%` |
| **5. Hoax Falsified & Two-Layer `H2`** | Falsifies random hoax/gibberish (`1,000` Digital Twins) and matches all `12/12` empirical corpus invariants via a **Two-Layer Compositional Encoder (`H2`)** | Meaningful posterior `99.86%` (`+1602.0` cache-LM bits, Allan `z = +14.28`); `H2` pooled `RMS-z = 0.4742` (`12/12` within `1σ`) |
| **6. Excised 12-Page Key (`Quire 8`)** | `14` missing leaves (`6` gaps) were removed surgically at sub-book hinges — anchored by the excised **12-page Quire 8 (`ff.59–64`)**, leaving `45` stranded hub pointers on `f.58` & `f.66` | `7/7` FDR-significant (`78.6%` vs `8.9%` null, `z = +4.95`); L1 peeled dangling peak `z = +5.113` |
| **7. Ink Forensics (`f.66r` vs Zodiac)** | Spectral-ink & nib-width Mahalanobis forensics prove all `12/12` zodiac month names are **later foreign additions**, whereas **`f.66r`'s left-column key** was written in the **original scribe's own ink** | Zodiac wheels `DM = 8.81` (`0/12` contemporary); `f.66r` left column `DM = 2.75` (`<= p95 = 3.27`); `f.66r` bottom gloss `DM = 10.82` |
| **8. Whole-Book 5-Act Unity** | A unified five-act pharmacopoeia (`35,816` clean words, `324` starred recipes, `770` isolated labels) where bathhouse scenes directly supply Quire-20 recipes | Blind masked-role Cloze `z = +19.10` (`q = 0.0002`); blind visual-Act classifier `63.41%`; Act III -> Act V `28` `[T1]` supply stems |
| **9. Honest Phonetic Falsification** | **Zero** simple alphabetic or syllabic Romance/Latin sound-value cipher locks survive dual-gate testing — even though the exact same MCMC solver recovers `89.5%` on planted syllabic controls | `0/14` real locks vs `89.5%` planted S2 exact recovery (`H_slot = 1.7851` bits) |
| **10. Identifiability Theorem & Shield** | Internal structure collapses token uncertainty by **`-81.6%`** (`12.705 -> 2.341` bits/type), proves a **`6.92×` Botanical Species Automorphism Barrier** (`7.14` bits), and admits **`0 / 100`** fake keys (`100%` rejected) | Anti-Pareidolia Harness `0/100` fake positives (`ROC AUC = 0.999`); `k_min = 18` optimal cribs; **Gate 5 external archival key honestly declared OPEN** |

---

## Human-Directed AI Research Experiment & Local Python Compute Disclosure

In the same spirit of radical transparency that governed our Two-Chamber Blindfold Firewall, we state clearly how human scientific direction, deterministic local workstation code, and multi-agent AI swarms worked together on *Beinecke MS 408*:

1. **Human Conception & Direction:** Conceived and directed by **Sébastien Bernard** — born from a long-standing independent curiosity about *Beinecke MS 408*, and a drive to test how far modern multi-agent AI and reproducible computational forensics can go without bias or hallucination.
2. **Local Workstation Execution (Deterministic Open-Source Python 3.13):** Nearly all quantitative measurements, image & pigment forensics, spectral-ink chronometry, `10,000`-permutation Benjamini–Hochberg FDR tests, Inverse-`H2` peeling, Optimal Transport alignments, museum plate synthesis, and **`692+` automated unit tests** ran **locally on Sébastien's macOS computer** using reproducible open-source **Python 3.13** scripts (**NumPy**, **SciPy**, **Pillow (PIL)**, **scikit-image**, **NetworkX**), **Poppler** (`pdfinfo`, `pdftoppm`, `pdftotext`), **Node.js**, and **Headless Chrome**.
3. **Multi-Agent AI Swarms Credited:** Coordinated under Sébastien Bernard's direction as specialist and read-only verifier swarms applying diverse analytical methods — predominantly powered by Google's **Gemini** model family (**Gemini Helium**, **Gemini Neon**, and **Gemini Carbon**), complemented by a small percentage of exploratory and cross-check audit work (Phases 8–10) performed with **OpenAI** (**Astra**).
4. **Zero-Faith Verification Principle:** *No AI opinion or intuition was ever accepted on faith.* AI agents formulated hypotheses and wrote deterministic local Python code, while independent read-only verifiers, planted positive controls (`89.5%` / `97.33%`), and our pre-registered **`0 / 100` fake-key Anti-Pareidolia Harness** (`ROC AUC = 0.999`) decided every single scientific verdict.

---

## Institutional Attribution — Yale University Beinecke Library

> **Institutional Acknowledgment:** This investigation was made possible by the **Beinecke Rare Book and Manuscript Library, Yale University**, which placed the high-resolution public-domain digital facsimile of **Beinecke MS 408** (*"The Voynich Manuscript"*, Digital Facsimile ID **`2002046`**) in open online access for scholars and independent researchers worldwide:  
> <https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript>
>
> We gratefully credit Yale University and the Beinecke Library as the institutional steward of *Beinecke MS 408*. To respect Yale's institutional hosting and keep this repository lightweight, the raw source facsimile (`2002046.pdf`, `118 MB`) is **explicitly excluded via `.gitignore`** and is **never redistributed** in Git or Cloudflare Pages — please download the official high-resolution facsimile directly from Yale's Beinecke Digital Collections.

---

## Bilingual PDFs & Interactive Portals (`EN` & `FR-CA`)

| Deliverable | Audience & Language | Size | Access Path |
| :--- | :--- | :---: | :--- |
| **Interactive Bilingual Magazine & Translation Portal** | General Public & Scholars (`EN` & `FR-CA` live toggle) | Web | [`public_edition/index.html`](public_edition/index.html) · [Direct `FR-CA`](public_edition/index.html#lang=fr) |
| **5-Minute Illustrated Quick Story (English)** | Zero-jargon 5-page overview (`EN`) | `6.19 MiB` | [`VOYNICH_QUICK_STORY_EN.pdf`](VOYNICH_QUICK_STORY_EN.pdf) · [MD](VOYNICH_QUICK_STORY_EN.md) |
| **Histoire illustrée en 5 minutes (Français CA)** | Synthèse grand public en 5 pages (`FR-CA`) | `6.25 MiB` | [`VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`](VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf) · [MD](VOYNICH_HISTOIRE_RAPIDE_FR_CA.md) |
| **Flagship Illustrated Report (English)** | Complete 27-page illustrated synthesis, 14 plates (`EN`) | `21.14 MiB` | [`VOYNICH_FINAL_HUMAN_REPORT.pdf`](VOYNICH_FINAL_HUMAN_REPORT.pdf) · [MD](VOYNICH_FINAL_HUMAN_REPORT.md) |
| **Rapport complet illustré (Français CA)** | Synthèse complète de 27 pages, 14 planches (`FR-CA`) | `21.07 MiB` | [`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`](VOYNICH_RAPPORT_FINAL_FR_CA.pdf) · [MD](VOYNICH_RAPPORT_FINAL_FR_CA.md) |
| **15-Page Frozen Blind Scientific Paper (Chamber 1)** | Technical cryptanalytic paper, strictly untouched (`EN`) | `11.57 MiB` | [`FINAL_RESEARCH_PAPER_V18.pdf`](FINAL_RESEARCH_PAPER_V18.pdf) · [MD](FINAL_RESEARCH_PAPER_V18.md) |
| **205-Page Interactive Reader & Key-Tester** | Every folio + 324 recipes + live 5-gate sandbox (Chamber 1) | Web | [`atlas/translations.html`](atlas/translations.html) |
| **30-Tab Sealed Blind Observatory** | Full Phase 1–18 forensic workbench (Chamber 1) | Web | [`atlas/index.html`](atlas/index.html) |
| **57-Page 18-Chapter Blind Monograph (Archival)** | Complete Chamber-1 monograph (Zenodo / GitHub Releases) | `73.94 MiB` | Attached on GitHub Release `v1.0.0` & Zenodo *(excluded from Git & Cloudflare 25 MiB limit)* |

Explore the interactive bilingual edition live at **[voynich-blind-study.pages.dev](https://voynich-blind-study.pages.dev/)** (**[Français (CA)](https://voynich-blind-study.pages.dev/fr)**) — including the 205-page **[Interactive Reader](https://voynich-blind-study.pages.dev/reader)** and 30-tab **[Blind Observatory](https://voynich-blind-study.pages.dev/observatory)**.

---

## Independent Reproduction & Verification Commands

All proofs run deterministically on Python 3.13 (`numpy`, `scipy`, `Pillow`, `scikit-image`, `networkx`, and stdlib):

```bash
# 1. Run the complete automated test suite (638 frozen Chamber-1 blind tests + all Chamber-2 tests = 692+ tests)
python3 -m unittest discover -s tests -v

# 2. Test ANY proposed lexical or semantic Voynich key against our 5-Gate Anti-Pareidolia Harness (0/100 false positives)
python3 src/reading_truth_harness_v16.py --test-key <candidate.json>

# 3. Verify cryptographic SHA-256 integrity of Chamber 1 (Frozen Blind Vault) and Chamber 2 (Public Editions)
shasum -a 256 -c RELEASE_SHA256_V18.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V21.txt

# 4. Rebuild the turnkey Cloudflare Pages static bundle & Open-Science kit locally
python3 -B src/build_publish_kit_v21.py

# 5. Run the safe local dry-run audit & spotless GitHub export staging
./scripts/publish_all.sh --dry-run
```

---

## How to Cite (`CITATION.cff` & BibTeX)

Machine-readable citation metadata is provided in [`CITATION.cff`](CITATION.cff) (CFF 1.2.0) and [`.zenodo.json`](.zenodo.json) (Zenodo DOI deposit schema).

```bibtex
@techreport{bernard2026voynich,
  author      = {Bernard, S{\'e}bastien},
  title       = {Unmasking the Voynich Manuscript (Beinecke MS 408): An 18-Phase Blind Computational \& Forensic Investigation (Bilingual Public Edition EN / FR-CA)},
  year        = {2026},
  month       = dec,
  version     = {1.0.0},
  doi         = {10.5281/zenodo.25727580},
  url         = {https://doi.org/10.5281/zenodo.25727580},
  institution = {Independent Research (Canada)},
  note        = {Human-Directed AI Research Experiment executed locally in open-source Python 3.13 (NumPy, SciPy, Pillow, scikit-image, NetworkX) with Google Gemini (Helium, Neon, Carbon) and OpenAI (Astra) multi-agent swarms; source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript Library, Yale University.}
}
```

---

## Dual Open-Science License

- **Code (`src/`, `tests/`, web/HTML builders):** [MIT License](LICENSE)
- **Reports, Translations, Museum Plates & Derived Datasets:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE)
- **Source Manuscript Imagery (*Beinecke MS 408*):** Public-domain facsimile courtesy of the **Beinecke Rare Book and Manuscript Library, Yale University**; no copyright is claimed over Yale's facsimile imagery.
