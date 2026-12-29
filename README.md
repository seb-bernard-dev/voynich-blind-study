# Beinecke MS 408 (The Voynich Manuscript): An Independent Computational & Forensic Study

[![Tests](https://img.shields.io/badge/Tests-732%2B%20Passing-1e563f?style=flat-square)](tests/) [![Blind Suite](https://img.shields.io/badge/Blind%20Suite-638%2F638%20Frozen-1b365d?style=flat-square)](docs/checksums/RELEASE_SHA256_V18.txt) [![Edition](https://img.shields.io/badge/Edition-EN%20%7C%20FR--CA-9a732e?style=flat-square)](web/public_edition/index.html) [![License](https://img.shields.io/badge/License-MIT%20%2B%20CC%20BY%204.0-4a5568?style=flat-square)](LICENSE) [![Live Site](https://img.shields.io/badge/Live%20Site-voynich--blind--study.pages.dev-1b365d?style=flat-square)](https://voynich-blind-study.pages.dev/) [![Zenodo DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25727580.svg)](https://doi.org/10.5281/zenodo.25727580)

**Author & Contact:** Sébastien Bernard · [`sbernard-qc@proton.me`](mailto:sbernard-qc@proton.me) · [LinkedIn](https://www.linkedin.com/in/s%C3%A9bastien-bernard-a739a730/) · Version `1.1.0` (`2026-12-29`)  
**Source Facsimile:** *Beinecke MS 408*, [Beinecke Rare Book and Manuscript Library, Yale University](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript) (Digital Facsimile ID `2002046`, raw PDF excluded)  
**Live Bilingual Site & Archive:** [voynich-blind-study.pages.dev](https://voynich-blind-study.pages.dev/) ([Français (CA) `/fr`](https://voynich-blind-study.pages.dev/fr)) · [Zenodo DOI `10.5281/zenodo.25727580`](https://doi.org/10.5281/zenodo.25727580) *(Concept DOI [`10.5281/zenodo.25727579`](https://doi.org/10.5281/zenodo.25727579))* · [GitHub Releases](https://github.com/seb-bernard-dev/voynich-blind-study/releases/tag/v1.1.0)

> **Résumé en français canadien (`fr-CA`) :** Beinecke MS 408 (Le manuscrit de Voynich) : Étude informatique et forensique indépendante. Étude informatique et forensique à l'aveugle (18 phases, `205` folios, `638/638` tests figés) dirigée par **Sébastien Bernard** : profil médico-astrologique, balnéologique et apothicaire cisalpin (`~1450–1510`), encodage compositionnel à deux couches (`H2`, `RMS-z = 0,4742`), excision chirurgicale du cahier 8 (`z = +4,95`), et barrière mathématique botanique de `7,14` bits laissant la porte 5 honnêtement ouverte.  
> **Lire en français (CA) :** [Synthèse en 5 minutes (`PDF`)](reports/Voynich_MS408_Synthese_FR_CA.pdf) · [Étude complète (`27 p., PDF`)](reports/Voynich_MS408_Etude_FR_CA.pdf) · [Portail interactif (`#lang=fr`)](web/public_edition/index.html#lang=fr)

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
<summary><strong>Mot de l'auteur (Français canadien)</strong></summary>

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

## Summary of Empirical Findings & Limits

| Domain | Verified Empirical Finding or Honest Limit | Key Quantitative Metric |
| :--- | :--- | :--- |
| **1. Origin & Stratigraphy** | Aligns with a Cisalpine / Po-Valley medico-astrological bathhouse & apothecary compendium (`~1450–1510`); illustrations drawn first, text written left-to-right, pigment washes applied last | Genre `G7` Jaccard `97.22%`, Milieu `M1` `96.88%` (`q = 0.0012`); drawing-first `p = 2.61e-08`, wash-last `p = 3.92e-15` |
| **2. Scribes & Currier A/B** | Five quire-locked workshop hands (`W1–W5`); apparent cross-scribe "two-language" divergence across Acts II/IV/V disappears once topic/section is controlled | Quire NMI `z = +20.88`; residual excess JSD `-0.00439` (`q = 0.8821`); Act I blue-floral split `9.64×` |
| **3. Compositional Script (`H2`)** | Random hoax falsified across `1,000` Digital Twins; 21-grapheme featural writing system reproduced across all 12 empirical invariants by a Two-Layer Compositional Encoder (`H2`) | Meaningful posterior `99.86%`; Mantel `r = 0.4289` (`z = +6.45`); `H2` `RMS-z = 0.4742` (`12/12` within `1σ`) |
| **4. Excised Quire 8 & Ink Forensics** | Surgical excision of the 12-page key (`Quire 8`, ff. 59–64) leaves `45` stranded pointers on `f.58`/`f.66`; all `12/12` zodiac wheel month names are later foreign ink, whereas `f.66r` left-column key is original scribe ink | Hinge excision `7/7` FDR (`z = +4.95`, peeled `z = +5.113`); zodiac `DM = 8.81` vs `f.66r` left column `DM = 2.75` (`<= p95 = 3.27`) |
| **5. Whole-Book 5-Act Unity** | Unified five-act pharmacopoeia (`205` folios, `35,816` clean body tokens, `324` starred recipes, `770` isolated labels) with Act III bathhouse scenes supplying Act V recipes | Masked-role Cloze `z = +19.10` (`q = 0.0002`); blind visual-Act classifier `63.41%`; `28` `[T1]` bath-to-recipe supply stems |
| **6. Honest Limits & Shield** | Simple phonetic Romance/Latin ciphers fail despite `89.5%` planted recovery; internal structure cuts equivocation by `-81.6%` but hits a rare botanical species automorphism barrier — **Gate 5 external archival key remains OPEN** | `0/14` phonetic locks; `7.14`-bit / `6.92×` species barrier; Anti-Pareidolia Harness admits **`0 / 100`** fake keys (`ROC AUC = 0.999`) |

## Repository Structure

```text
.
├── README.md          # Study overview, findings, methodology & verification
├── LICENSE            # Dual MIT (code) + CC BY 4.0 (reports/data) + Yale disclaimer
├── CITATION.cff       # Machine-readable CFF 1.2.0 citation metadata
├── .zenodo.json       # Zenodo archival deposit schema (EN / FR-CA)
├── .gitignore         # Excludes raw Yale facsimile (2002046.pdf) & >50 MiB archives
├── reports/           # 5 publication PDFs (EN/FR-CA Full Study, 5-Min Summary, V18 Paper)
├── docs/              # Scholarship concordance, folio case studies, phase notes & checksums
├── src/               # Deterministic open-source Python 3.13 analysis & verification pipelines
├── data/              # Derived JSON/CSV datasets & analytical plates (raw scans excluded)
├── web/               # Offline bilingual interactive portal & 205-folio structural workbench
└── tests/             # 638 frozen blind unit tests (80 suites) + export integrity suite
```

**Direct Publications:** [Full Study EN (`27 pp., 21.15 MiB`)](reports/Voynich_MS408_Study_EN.pdf) · [5-Min Summary EN (`5 pp., 6.18 MiB`)](reports/Voynich_MS408_Summary_EN.pdf) · [Étude complète FR-CA (`27 p., 21.08 MiB`)](reports/Voynich_MS408_Etude_FR_CA.pdf) · [Synthèse FR-CA (`5 p., 6.18 MiB`)](reports/Voynich_MS408_Synthese_FR_CA.pdf) · [Technical Paper V18 (`15 pp., 11.57 MiB`)](reports/Voynich_MS408_Technical_Paper.pdf) · [Scholarship Concordance](docs/scholarship_concordance.md) · [Folio Case Studies](docs/folio_case_studies.md) · [Interactive Portal](web/public_edition/index.html) · [205-Folio Workbench](web/atlas/translations.html) · [Archival Monograph (`73.94 MiB`, GitHub Releases)](https://github.com/seb-bernard-dev/voynich-blind-study/releases/tag/v1.1.0)

## Methodology & AI Disclosure

- **Human Direction:** Conceived and directed by **Sébastien Bernard** as an independent open-science computational experiment separating blind empirical measurement (Phases 1–18, zero external transcriptions or prior Voynich literature) from post-hoc public attribution and scholarship comparison.
- **Deterministic Local Execution (Python 3.13):** Nearly all statistical measurements, image stratigraphy, spectral-ink chronometry, `10,000`-permutation BH FDR tests, Inverse-`H2` peeling, Optimal Transport alignments, and automated unit tests executed **locally on macOS** using open-source **Python 3.13** (**NumPy**, **SciPy**, **Pillow (PIL)**, **scikit-image**, **NetworkX**), Poppler, Node.js, and Headless Chrome.
- **Multi-Agent AI Swarms Credited:** Specialist coding and independent read-only verifier swarms were predominantly powered by Google's **Gemini** model family (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**), complemented by exploratory and cross-check audit work (Phases 8–10) with **OpenAI** (**Astra**).
- **Zero-Faith Verification Principle:** No AI opinion or intuition was ever accepted on faith — every claim required deterministic local code, planted positive controls (`89.5%` / `97.33%`), and verification against our **`0 / 100`** fake-key Anti-Pareidolia Harness (`ROC AUC = 0.999`).

## Verification Commands

```bash
# Run the full local verification suite (Python 3.13: numpy, scipy, Pillow, scikit-image, networkx)
python3 -m unittest discover -s tests

# Benchmark any candidate lexical key against the 5-Gate Anti-Pareidolia Harness (0/100 fake positives)
python3 src/reading_truth_harness_v16.py --test-key <candidate.json>
```

**Institutional Attribution & Dual License:** Source manuscript imagery derives from the public-domain digital facsimile of *Beinecke MS 408* (ID `2002046`), courtesy of the **[Beinecke Rare Book and Manuscript Library, Yale University](https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript)**; the raw `118 MB` facsimile (`2002046.pdf`) is never redistributed and should be obtained directly from Yale. Code (`src/`, `tests/`) is licensed under the **[MIT License](LICENSE)**; reports, plates, and derived datasets are licensed under **[CC BY 4.0](LICENSE)** (see [`CITATION.cff`](CITATION.cff) and [`.zenodo.json`](.zenodo.json)).

```bibtex
@techreport{bernard2026voynich,
  author      = {Bernard, S{\'e}bastien},
  title       = {Beinecke MS 408 (The Voynich Manuscript): An Independent Computational \& Forensic Study},
  year        = {2026},
  month       = dec,
  version     = {1.1.0},
  doi         = {10.5281/zenodo.25727580},
  url         = {https://doi.org/10.5281/zenodo.25727580},
  institution = {Independent Research (Canada)},
  note        = {Local Python 3.13 + Google Gemini (Helium, Neon, Carbon) and OpenAI (Astra) multi-agent verification; source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript Library, Yale University.}
}
```
