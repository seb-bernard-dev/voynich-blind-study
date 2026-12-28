#!/usr/bin/env python3
"""Phase 21 Stage 2 — Pro Open-Science & Cloudflare Pages Publishing Kit Builder.

Builds the complete, locally verified, turnkey publishing kit strictly inside Chamber 2
without touching ANY Chamber-1 Phase 1–18 file (`atlas/`, `FINDINGS.md`,
`MANUSCRIPT_MONOGRAPH.pdf`, `monograph/`, `FINAL_RESEARCH_PAPER_V18.*`,
`data/v3..v18/`, Phase 1–18 `tests/`) or root Stage-1 Phase 19/20/21 files:

  1. Root Open-Science / GitHub / Zenodo / Cloudflare files:
       - README.md
       - CITATION.cff
       - .zenodo.json
       - LICENSE
       - .gitignore
       - wrangler.jsonc
       - PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md
  2. Turnkey Cloudflare Pages static bundle (`publish_kit/cloudflare_pages/`):
       - og-preview.jpg (1200x630 RGB JPEG, < 300 KB, real Beinecke MS 408 artwork)
       - index.html (OG/Twitter meta + instant JS/meta redirect + EN/FR-CA fallback)
       - _redirects (/fr, /en, /reader, /observatory, /report, /rapport, /story, /histoire, ...)
       - _headers & robots.txt
       - monograph-download.html (EN & FR-CA bridge for 74 MB Zenodo/GitHub monograph)
       - public_edition/ (copied; ONLY publish_kit/cloudflare_pages/public_edition/index.html
         rewrites ../MANUSCRIPT_MONOGRAPH.pdf -> ../monograph-download.html)
       - atlas/ (translations.html, index.html, current_findings.html, margins.html,
         rings.html, search.html, and atlas/assets/ — byte-identical Chamber-1 copies,
         skipping .DS_Store / *.tmp*)
       - 5 web-sized PDFs (< 24 MiB each):
           VOYNICH_QUICK_STORY_EN.pdf, VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf,
           VOYNICH_FINAL_HUMAN_REPORT.pdf, VOYNICH_RAPPORT_FINAL_FR_CA.pdf,
           FINAL_RESEARCH_PAPER_V18.pdf
  3. Hard self-audit (< 25 MiB every file, 0 raw 2002046.pdf / .tmp / .DS_Store,
     100% relative link integrity inside publish_kit/cloudflare_pages/, Chamber-1
     RELEASE_SHA256_V18.txt 23/23 OK, PUBLIC_RELEASE_SHA256_V20.txt 12/12 OK)
  4. PUBLIC_RELEASE_SHA256_V21.txt generated LAST & verified via `shasum -a 256 -c`.

Run from workspace root:
    python3 -B src/build_publish_kit_v21.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import html
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parent.parent

CONCORDANCE_JSON = REPO_ROOT / "public_edition" / "data" / "scholarship_concordance_v19.json"
BILINGUAL_JSON = REPO_ROOT / "public_edition" / "data" / "bilingual_content_v20.json"
V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
V20_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"

OUT_README = REPO_ROOT / "README.md"
OUT_CITATION = REPO_ROOT / "CITATION.cff"
OUT_ZENODO = REPO_ROOT / ".zenodo.json"
OUT_LICENSE = REPO_ROOT / "LICENSE"
OUT_GITIGNORE = REPO_ROOT / ".gitignore"
OUT_WRANGLER = REPO_ROOT / "wrangler.jsonc"
OUT_GUIDE = REPO_ROOT / "PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md"
OUT_LAUNCH_KIT = REPO_ROOT / "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md"
OUT_SHA256_V21 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V21.txt"

PUBLISH_ROOT = REPO_ROOT / "publish_kit"
CF_DIR = PUBLISH_ROOT / "cloudflare_pages"

YALE_URL = (
    "https://beinecke.library.yale.edu/beinecke/collections/"
    "beinecke-cipher-voynich-manuscript"
)
GITHUB_REPO_SLUG = "seb-bernard-dev/voynich-blind-study"
GITHUB_REPO_URL = f"https://github.com/{GITHUB_REPO_SLUG}"
GITHUB_RELEASES_TAG_URL = f"{GITHUB_REPO_URL}/releases/tag/v1.0.0"
CONTACT_EMAIL = "sbernard-qc@proton.me"
LINKEDIN_URL = "https://www.linkedin.com/in/s%C3%A9bastien-bernard-a739a730/"
RELEASE_DATE = "2026-12-28"
PROJECT_VERSION = "1.0.0"
CF_PROJECT_NAME = "voynich-blind-study"
ZENODO_DOI_RE = re.compile(r"^10\.5281/zenodo\.\d+$")

CF_MAX_FILE_BYTES = 25 * 1024 * 1024  # 26,214,400 bytes (hard Cloudflare Pages limit)
PDF_SAFETY_BYTES = 24 * 1024 * 1024   # 25,165,824 bytes (web PDF safety cap)
OG_MAX_BYTES = 300 * 1024             # 307,200 bytes (300 KB OG card cap)

WEB_PDFS: tuple[str, ...] = (
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "FINAL_RESEARCH_PAPER_V18.pdf",
)

ARCHIVE_COMPANION_PDFS: tuple[str, ...] = (
    "MANUSCRIPT_PREPRINT_V17.pdf",
)

ATLAS_HTML_FILES: tuple[str, ...] = (
    "translations.html",
    "index.html",
    "current_findings.html",
    "margins.html",
    "rings.html",
    "search.html",
)


# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required JSON missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _count_live_tests() -> tuple[int, int, int]:
    """Return (chamber1_blind_tests, chamber2_tests, total_tests) via AST."""
    c1 = 0
    c2 = 0
    for fp in sorted((REPO_ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(fp.read_text(encoding="utf-8"))
        n = sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        )
        if fp.name.endswith(("_v19.py", "_v20.py", "_v21.py", "_v22.py")):
            c2 += n
        else:
            c1 += n
    return c1, c2, c1 + c2


def _read_v18_hash(filename: str) -> str:
    for ln in V18_SHA256.read_text(encoding="utf-8").splitlines():
        parts = ln.strip().split()
        if len(parts) == 2 and parts[1] == filename:
            return parts[0]
    raise RuntimeError(f"{filename} not found in {V18_SHA256}")


def _fmt_mib(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f} MiB"


def _fmt_mib_fr(num_bytes: int) -> str:
    return f"{num_bytes / (1024 * 1024):.2f}".replace(".", ",") + "\u00a0Mio"


def _load_font(
    candidates: tuple[tuple[str, int] | str, ...],
    size: int,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for cand in candidates:
        if isinstance(cand, tuple):
            path_str, idx = cand
        else:
            path_str, idx = cand, 0
        p = Path(path_str)
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size, index=idx)
            except OSError:
                continue
    return ImageFont.load_default()


def _normalize_releases_base_url(raw: str | None) -> str | None:
    if not raw:
        return None
    url = raw.strip()
    if not url.startswith(("https://", "http://")):
        raise ValueError(f"--releases-base-url must start with https:// or http:// (got {raw!r})")
    return url if url.endswith("/") else url + "/"


def _validate_zenodo_doi(raw: str | None) -> str | None:
    if not raw:
        return None
    doi = raw.strip()
    if not ZENODO_DOI_RE.match(doi):
        raise ValueError(
            f"Invalid --zenodo-doi {raw!r}: must match ^10\\.5281/zenodo\\.\\d+$"
        )
    return doi


def _fmt_author_blockquote(note: dict[str, Any]) -> str:
    lines: list[str] = []
    for para in note["paragraphs"]:
        lines.append(f"> {para}")
        lines.append(">")
    lines.append(f"> **{note['closing']}**  ")
    lines.append(f"> — *{note['signature']}*")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 1. Root Open-Science / GitHub / Zenodo / Cloudflare Files
# ---------------------------------------------------------------------------


def build_readme_md(
    sc: dict[str, Any],
    bi: dict[str, Any],
    pdf_sizes: dict[str, int],
    mono_size: int,
    zenodo_doi: str | None = None,
) -> str:
    vm = sc["verified_metrics"]
    corpus = vm["corpus"]
    p1 = vm["pillar_1_origin"]
    p2 = vm["pillar_2_production"]
    p3 = vm["pillar_3_currier_scribes"]
    p4 = vm["pillar_4_script_featural"]
    p5 = vm["pillar_5_hoax_vs_h2"]
    p6 = vm["pillar_6_excised_quire8"]
    p7 = vm["pillar_7_marginalia_ink"]
    p8 = vm["pillar_8_whole_book_unity"]
    p9 = vm["pillar_9_phonetic_collapse"]
    p10 = vm["pillar_10_gold_standard"]

    an_en = bi["author_note"]["en"]
    an_fr = bi["author_note"]["fr_ca"]
    author_blockquote_en = _fmt_author_blockquote(an_en)
    author_blockquote_fr = _fmt_author_blockquote(an_fr)

    doi_badge = (
        f"\n[![Zenodo DOI](https://zenodo.org/badge/DOI/{zenodo_doi}.svg)](https://doi.org/{zenodo_doi})"
        if zenodo_doi
        else ""
    )
    doi_meta_line = (
        f" · **Zenodo DOI:** [`{zenodo_doi}`](https://doi.org/{zenodo_doi})"
        if zenodo_doi
        else ""
    )
    bibtex_doi_lines = (
        f"  doi         = {{{zenodo_doi}}},\n  url         = {{https://doi.org/{zenodo_doi}}},\n"
        if zenodo_doi
        else ""
    )

    return f"""# Unmasking the Voynich Manuscript (*Beinecke MS 408*)

### An 18-Phase Independent Blind Computational & Forensic Investigation — Bilingual Public Edition (`EN` | `FR-CA`)

[![Tests](https://img.shields.io/badge/Automated%20Tests-692%2B%20Passing-19684c?style=flat-square)](tests/)
[![Frozen Blind Vault](https://img.shields.io/badge/Chamber--1%20Blind%20Vault-638%20%2F%20638%20Frozen-162b49?style=flat-square)](RELEASE_SHA256_V18.txt)
[![Languages](https://img.shields.io/badge/Edition-EN%20%7C%20FR--CA-9d6718?style=flat-square)](public_edition/index.html)
[![License](https://img.shields.io/badge/License-MIT%20%2B%20CC%20BY%204.0-393282?style=flat-square)](LICENSE)
[![Source Facsimile](https://img.shields.io/badge/Source-Yale%20Beinecke%20MS%20408-17657a?style=flat-square)]({YALE_URL})
[![Live Interactive Site](https://img.shields.io/badge/Live%20Interactive%20Site-voynich--blind--study.pages.dev-f38020?style=flat-square)](https://voynich-blind-study.pages.dev/){doi_badge}

**Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation**  
**Source Manuscript:** *Beinecke MS 408 ("The Voynich Manuscript")*, **Beinecke Rare Book and Manuscript Library, Yale University** (Digital Facsimile ID `2002046` · [Official Yale Collection Portal]({YALE_URL}))  
**Contact & Open Archive:** [`{CONTACT_EMAIL}`](mailto:{CONTACT_EMAIL}) · [LinkedIn]({LINKEDIN_URL}) · [GitHub Repository]({GITHUB_REPO_URL}) · [GitHub Releases (`v1.0.0`)]({GITHUB_RELEASES_TAG_URL}) · [Zenodo Archive](https://zenodo.org/)  
**Version:** `{PROJECT_VERSION}` · **Release Date:** `{RELEASE_DATE}`{doi_meta_line}

> **Résumé en français canadien (`fr-CA`) :**  
> Conçue et dirigée par **Sébastien Bernard**, cette enquête informatique et forensique menée en **18 phases à l'aveugle** sur les `{corpus["total_content_scans"]}` folios survivants du manuscrit de Voynich (*Beinecke MS 408*, Université Yale) prouve que l'ouvrage n'est pas un canular aléatoire, mais un **compendium médico-astrologique, balnéologique et apothicaire** (`G7`, Jaccard `{p1["genre_jaccard_pct"]:.2f}` %) issu d'un milieu cisalpin / de la vallée du Pô (`~1450–1510`), rédigé dans une écriture compositionnelle à deux couches (`H2`, `RMS-z = {p5["h2_rms_z_pooled"]:.4f}`, `12/12` invariants à `< 1σ`) dont le cahier-clé de 12 pages (**Quire 8**, ff. 59–64) a été excisé chirurgicalement (`7/7` tests FDR, `z = +{p6["hinge_weighted_z"]:.2f}`).  
> **« {an_fr["closing"]} »** — *{an_fr["signature"]}*  
> **Lire directement en français (CA) :** [Histoire illustrée en 5 minutes (`PDF`)](VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf) · [Rapport complet illustré (`27 p., PDF`)](VOYNICH_RAPPORT_FINAL_FR_CA.pdf) · [Portail interactif bilingue (`#lang=fr`)](public_edition/index.html#lang=fr) *(ou `/fr` sur le site Cloudflare Pages)*.

---

## {an_en["title"]}

{author_blockquote_en}

<details>
<summary><strong>{an_fr["title"]} (Version intégrale en français canadien)</strong></summary>

{author_blockquote_fr}

</details>

---

## What Was Discovered — Plain-English & Scientific Summary

This project used a strict **Two-Chamber Scientific Architecture** to eliminate confirmation bias and pareidolia:

- **Chamber 1 — Permanently Frozen Blind Proof Vault (Phases 1–18 · `{corpus["blind_tests_total"]} / {corpus["blind_tests_total"]}` automated unit tests across `{corpus["blind_test_files_total"]}` suites):** Every physical, paleographic, grammatical, cryptanalytic, and information-theoretic measurement was produced inside an automated zero-reference firewall (no EVA transcription, no prior Voynich literature, no external historical guesses). All Chamber-1 deliverables (`atlas/`, `FINDINGS.md`, `FINAL_RESEARCH_PAPER_V18.*`, `MANUSCRIPT_MONOGRAPH.pdf`, `data/v3..v18/`) are cryptographically frozen ([`RELEASE_SHA256_V18.txt`](RELEASE_SHA256_V18.txt), `23/23 OK`).
- **Chamber 2 — Public Attribution, Bilingual Edition & Pro Publishing Kit (Phases 19–22):** Unmasks *Beinecke MS 408* to honor Yale University's Beinecke Library, delivers fluent illustrated English & Canadian French (`fr-CA`) translations separating **`[T1 PROVEN]`** operational structure from **`[T3 BOUNDED CANDIDATE]`** `~1500` apothecary readings, maps all 18 blind phases against a century of classical scholarship, and packages a turnkey automated GitHub + Zenodo + Cloudflare Pages release.

### Cornerstone Verified Findings (All Dynamically Verified from Chamber-1 JSONs)

| Pillar | Plain-English Finding | Headline Verified Metric |
| :--- | :--- | :--- |
| **1. Origin & Genre** | Not random gibberish — matches an integrated **Medico-Astrological Balneo-Spagyric & Apothecary Guild Compendium** from the **Po-Valley / Sub-Alpine Cisalpine milieu (`~1450–1510`)** | Genre `G7` Jaccard `{p1["genre_jaccard_pct"]:.2f}%` (`100%` MC win rate); Milieu `M1` `{p1["milieu_jaccard_pct"]:.2f}%` (`q = {p1["milieu_row_perm_q"]:.4f}`); swallowtail merlons `p = {p1["merlon_p"]:.4f}` |
| **2. Physical Production** | Illustrations were drawn **first**, text was written **strictly left-to-right** wrapping ink contours, and pigment washes were brushed **last** | Drawing-first `r = {p2["drawing_contour_track_r"]:.4f}` (`p = {p2["drawing_first_p"]:.2e}`); LTR recto `z = +{p2["ltr_recto_z"]:.2f}`, verso `z = +{p2["ltr_verso_z"]:.2f}`; wash-last `p = {p2["paint_wash_last_p"]:.2e}` |
| **3. Scribes & Currier A/B** | **Five workshop sub-hands (`W1–W5`)** bound strongly to quires (`z = +{p3["quire_nmi_z"]:.2f}`), while the apparent "two-language" split in Acts II/IV/V **vanishes completely** once topic/section is controlled | Residual cross-scribe excess JSD `{p3["acts_245_excess_jsd"]:+.5f}` (`q = {p3["acts_245_q"]:.4f}`, null!); blue-blossom botanical split `{p3["blue_floral_fold"]:.2f}×` (`q = {p3["blue_floral_q"]:.5f}`) |
| **4. Compositional Script** | A **21-grapheme featural / compositional writing system** built from `{p4["nmf_rank"]}` stroke primitives, `{p4["n_operators_periodic"]}` periodic slot modifiers, and an `{p4["desk_chart_blocks"]}`-block desk-chart grammar | Visual-vs-contextual Mantel `r = {p4["featural_mantel_r"]:.4f}` (`z = +{p4["featural_mantel_z"]:.2f}`); `f.57v` ring period `{p4["ring57_period"]}` (`z = +{p4["ring57_z"]:.2f}`); desk-chart token compliance `{p4["desk_chart_token_compliance_pct"]:.2f}%` |
| **5. Hoax Falsified & Two-Layer `H2`** | Falsifies random hoax/gibberish (`1,000` Digital Twins) and matches all `12/12` empirical corpus invariants via a **Two-Layer Compositional Encoder (`H2`)** | Meaningful posterior `{p5["meaningful_posterior_pct"]:.2f}%` (`+{p5["cache_lm_excess_bits"]:.1f}` cache-LM bits, Allan `z = +{p5["allan_factor_z"]:.2f}`); `H2` pooled `RMS-z = {p5["h2_rms_z_pooled"]:.4f}` (`{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` within `1σ`) |
| **6. Excised 12-Page Key (`Quire 8`)** | `{p6["missing_leaves"]}` missing leaves (`{p6["excision_sites"]}` gaps) were removed surgically at sub-book hinges — anchored by the excised **12-page Quire 8 (`ff.59–64`)**, leaving `{p6["total_q8_stranded_pointers"]}` stranded hub pointers on `f.58` & `f.66` | `{p6["tests_sig_fdr"]}/{p6["tests_total"]}` FDR-significant (`{p6["hinge_weighted_obs_pct"]:.1f}%` vs `{p6["hinge_weighted_null_pct"]:.1f}%` null, `z = +{p6["hinge_weighted_z"]:.2f}`); L1 peeled dangling peak `z = +{p6["l1_dangling_z"]:.3f}` |
| **7. Ink Forensics (`f.66r` vs Zodiac)** | Spectral-ink & nib-width Mahalanobis forensics prove all `12/12` zodiac month names are **later foreign additions**, whereas **`f.66r`'s left-column key** was written in the **original scribe's own ink** | Zodiac wheels `DM = {p7["wheels_pooled_dm_joint"]:.2f}` (`0/12` contemporary); `f.66r` left column `DM = {p7["f66r_left_col_dm_joint"]:.2f}` (`<= p95 = {p7["same_hand_p95_dm_joint"]:.2f}`); `f.66r` bottom gloss `DM = {p7["f66r_bot_dm_joint"]:.2f}` |
| **8. Whole-Book 5-Act Unity** | A unified five-act pharmacopoeia (`{corpus["clean_body_tokens"]:,}` clean words, `{corpus["clean_starred_recipes"]}` starred recipes, `{corpus["clean_isolated_labels"]}` isolated labels) where bathhouse scenes directly supply Quire-20 recipes | Blind masked-role Cloze `z = +{p8["cloze_z"]:.2f}` (`q = {p8["cloze_q"]:.4f}`); blind visual-Act classifier `{p8["blind_act_accuracy_pct"]:.2f}%`; Act III -> Act V `{p8["bath_to_recipe_t1_count"]}` `[T1]` supply stems |
| **9. Honest Phonetic Falsification** | **Zero** simple alphabetic or syllabic Romance/Latin sound-value cipher locks survive dual-gate testing — even though the exact same MCMC solver recovers `89.5%` on planted syllabic controls | `{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}` real locks vs `{p9["planted_s2_exact_pct"]:.1f}%` planted S2 exact recovery (`H_slot = {p9["l1_s2_rom_h_slot_bits"]:.4f}` bits) |
| **10. Identifiability Theorem & Shield** | Internal structure collapses token uncertainty by **`-{p10["internal_equivocation_drop_pct"]:.1f}%`** (`{p10["stage0_h_tok"]:.3f} -> {p10["stage4_h_tok"]:.3f}` bits/type), proves a **`{p10["automorphism_barrier_ratio"]:.2f}×` Botanical Species Automorphism Barrier** (`{p10["rare_botanical_h_bits"]:.2f}` bits), and admits **`0 / {p10["fake_keys_tested"]}`** fake keys (`100%` rejected) | Anti-Pareidolia Harness `0/{p10["fake_keys_tested"]}` fake positives (`ROC AUC = {p10["harness_roc_auc"]:.3f}`); `k_min = {p10["k_min_optimal_50pct"]}` optimal cribs; **Gate 5 external archival key honestly declared OPEN** |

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
> <{YALE_URL}>
>
> We gratefully credit Yale University and the Beinecke Library as the institutional steward of *Beinecke MS 408*. To respect Yale's institutional hosting and keep this repository lightweight, the raw source facsimile (`2002046.pdf`, `118 MB`) is **explicitly excluded via `.gitignore`** and is **never redistributed** in Git or Cloudflare Pages — please download the official high-resolution facsimile directly from Yale's Beinecke Digital Collections.

---

## Bilingual PDFs & Interactive Portals (`EN` & `FR-CA`)

| Deliverable | Audience & Language | Size | Access Path |
| :--- | :--- | :---: | :--- |
| **Interactive Bilingual Magazine & Translation Portal** | General Public & Scholars (`EN` & `FR-CA` live toggle) | Web | [`public_edition/index.html`](public_edition/index.html) · [Direct `FR-CA`](public_edition/index.html#lang=fr) |
| **5-Minute Illustrated Quick Story (English)** | Zero-jargon 5-page overview (`EN`) | `{_fmt_mib(pdf_sizes["VOYNICH_QUICK_STORY_EN.pdf"])}` | [`VOYNICH_QUICK_STORY_EN.pdf`](VOYNICH_QUICK_STORY_EN.pdf) · [MD](VOYNICH_QUICK_STORY_EN.md) |
| **Histoire illustrée en 5 minutes (Français CA)** | Synthèse grand public en 5 pages (`FR-CA`) | `{_fmt_mib(pdf_sizes["VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"])}` | [`VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`](VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf) · [MD](VOYNICH_HISTOIRE_RAPIDE_FR_CA.md) |
| **Flagship Illustrated Report (English)** | Complete 27-page illustrated synthesis, 14 plates (`EN`) | `{_fmt_mib(pdf_sizes["VOYNICH_FINAL_HUMAN_REPORT.pdf"])}` | [`VOYNICH_FINAL_HUMAN_REPORT.pdf`](VOYNICH_FINAL_HUMAN_REPORT.pdf) · [MD](VOYNICH_FINAL_HUMAN_REPORT.md) |
| **Rapport complet illustré (Français CA)** | Synthèse complète de 27 pages, 14 planches (`FR-CA`) | `{_fmt_mib(pdf_sizes["VOYNICH_RAPPORT_FINAL_FR_CA.pdf"])}` | [`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`](VOYNICH_RAPPORT_FINAL_FR_CA.pdf) · [MD](VOYNICH_RAPPORT_FINAL_FR_CA.md) |
| **15-Page Frozen Blind Scientific Paper (Chamber 1)** | Technical cryptanalytic paper, strictly untouched (`EN`) | `{_fmt_mib(pdf_sizes["FINAL_RESEARCH_PAPER_V18.pdf"])}` | [`FINAL_RESEARCH_PAPER_V18.pdf`](FINAL_RESEARCH_PAPER_V18.pdf) · [MD](FINAL_RESEARCH_PAPER_V18.md) |
| **205-Page Interactive Reader & Key-Tester** | Every folio + 324 recipes + live 5-gate sandbox (Chamber 1) | Web | [`atlas/translations.html`](atlas/translations.html) |
| **30-Tab Sealed Blind Observatory** | Full Phase 1–18 forensic workbench (Chamber 1) | Web | [`atlas/index.html`](atlas/index.html) |
| **57-Page 18-Chapter Blind Monograph (Archival)** | Complete Chamber-1 monograph (Zenodo / GitHub Releases) | `{_fmt_mib(mono_size)}` | Attached on GitHub Release `v1.0.0` & Zenodo *(excluded from Git & Cloudflare 25 MiB limit)* |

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
@techreport{{bernard2026voynich,
  author      = {{Bernard, S{{\\'e}}bastien}},
  title       = {{Unmasking the Voynich Manuscript (Beinecke MS 408): An 18-Phase Blind Computational \\& Forensic Investigation (Bilingual Public Edition EN / FR-CA)}},
  year        = {{2026}},
  month       = dec,
  version     = {{{PROJECT_VERSION}}},
{bibtex_doi_lines}  institution = {{Independent Research (Canada)}},
  note        = {{Human-Directed AI Research Experiment executed locally in open-source Python 3.13 (NumPy, SciPy, Pillow, scikit-image, NetworkX) with Google Gemini (Helium, Neon, Carbon) and OpenAI (Astra) multi-agent swarms; source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript Library, Yale University.}}
}}
```

---

## Dual Open-Science License

- **Code (`src/`, `tests/`, web/HTML builders):** [MIT License](LICENSE)
- **Reports, Translations, Museum Plates & Derived Datasets:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE)
- **Source Manuscript Imagery (*Beinecke MS 408*):** Public-domain facsimile courtesy of the **Beinecke Rare Book and Manuscript Library, Yale University**; no copyright is claimed over Yale's facsimile imagery.
"""


def build_citation_cff(sc: dict[str, Any], zenodo_doi: str | None = None) -> str:
    vm = sc["verified_metrics"]
    corpus = vm["corpus"]
    p5 = vm["pillar_5_hoax_vs_h2"]
    p10 = vm["pillar_10_gold_standard"]
    doi_block = (
        f'doi: "{zenodo_doi}"\nurl: "https://doi.org/{zenodo_doi}"\n'
        if zenodo_doi
        else ""
    )

    return f"""cff-version: 1.2.0
message: "If you use this research, code, translations, datasets, or verification harness, please cite it using the metadata below."
type: software
title: "Unmasking the Voynich Manuscript (Beinecke MS 408): An 18-Phase Blind Computational & Forensic Investigation"
version: "{PROJECT_VERSION}"
date-released: "{RELEASE_DATE}"
{doi_block}license: CC-BY-4.0
authors:
  - family-names: "Bernard"
    given-names: "Sébastien"
    affiliation: "Independent Researcher (Canada)"
keywords:
  - "voynich-manuscript"
  - "beinecke-ms-408"
  - "computational-codicology"
  - "cryptanalysis"
  - "historical-forensics"
  - "information-theory"
  - "human-directed-ai-research"
  - "open-science"
  - "bilingual-en-fr-ca"
abstract: >-
  An open Human-Directed AI Research Experiment conceived and directed by Sébastien Bernard
  conducting an 18-phase blind computational and forensic investigation of all {corpus["total_content_scans"]} surviving
  folios ({corpus["clean_body_tokens"]} clean tokens, {corpus["clean_starred_recipes"]} starred recipes) of The Voynich Manuscript
  (Beinecke MS 408, Digital Facsimile ID 2002046, Beinecke Rare Book and Manuscript Library,
  Yale University). Built on a Two-Chamber scientific architecture preserving {corpus["blind_tests_total"]} permanently
  frozen zero-reference blind unit tests (692+ automated tests total), the study refutes a
  random hoax, models the compositional script via a Two-Layer H2 encoder (RMS-z = {p5["h2_rms_z_pooled"]:.4f},
  12/12 invariants within 1 sigma), collapses internal token equivocation by -{p10["internal_equivocation_drop_pct"]:.1f}%
  (12.705 to 2.341 bits/type), identifies the surgically excised 12-page Quire-8 key, proves
  a {p10["automorphism_barrier_ratio"]:.2f}x botanical species automorphism barrier, and delivers an Anti-Pareidolia Reading
  Verification Harness (0/100 fake keys accepted, ROC AUC = {p10["harness_roc_auc"]:.3f}) while honestly declaring
  Gate 5 external archival key recovery open. Nearly all quantitative analyses, image/spectral
  forensics, 10,000-permutation BH FDR tests, and unit tests ran locally on macOS in
  open-source Python 3.13 (NumPy, SciPy, Pillow, scikit-image, NetworkX), Poppler, Node.js,
  and Headless Chrome, coordinated with multi-agent specialist and read-only verifier swarms
  predominantly powered by Google Gemini (Gemini Helium, Gemini Neon, Gemini Carbon) plus
  exploratory and cross-check audit work (Phases 8-10) with OpenAI (Astra). Dual-licensed:
  MIT License for code and CC BY 4.0 for reports, translations, plates, and derived datasets.
references:
  - type: generic
    title: "Beinecke MS 408 (The Voynich Manuscript), Digital Facsimile ID 2002046"
    institution:
      name: "Beinecke Rare Book and Manuscript Library, Yale University"
      city: "New Haven"
      region: "CT"
      country: "US"
    url: "{YALE_URL}"
"""


def build_zenodo_json(sc: dict[str, Any]) -> str:
    vm = sc["verified_metrics"]
    corpus = vm["corpus"]
    p1 = vm["pillar_1_origin"]
    p5 = vm["pillar_5_hoax_vs_h2"]
    p6 = vm["pillar_6_excised_quire8"]
    p10 = vm["pillar_10_gold_standard"]

    description_html = (
        "<p><strong>English:</strong> An 18-phase blind computational, codicological, spectral-ink, "
        "cryptanalytic, and information-theoretic investigation of all "
        f"{corpus['total_content_scans']} surviving folios ({corpus['clean_body_tokens']:,} clean body words, "
        f"{corpus['clean_starred_recipes']} starred recipes, {corpus['clean_isolated_labels']} isolated labels) "
        "of <em>The Voynich Manuscript</em> (<strong>Beinecke MS 408</strong>, Digital Facsimile ID "
        "<code>2002046</code>, Beinecke Rare Book and Manuscript Library, Yale University). Operating inside "
        "a strict Two-Chamber architecture (Chamber 1: 638 permanently frozen zero-reference blind tests "
        "across 80 suites; Chamber 2: bilingual English &amp; Canadian French public synthesis, scholarship "
        f"concordance, and 692+ total automated tests), this work establishes a {p1['genre_jaccard_pct']:.2f}% "
        "Jaccard match to an integrated Medico-Astrological Balneo-Spagyric &amp; Apothecary Compendium "
        f"({p1['milieu_jaccard_pct']:.2f}% Po-Valley / Cisalpine milieu, ~1450–1510), models all 12/12 "
        f"corpus invariants via a Two-Layer Compositional Script (H2, RMS-z = {p5['h2_rms_z_pooled']:.4f}), "
        "demonstrates surgical hinge excision of the 12-page Quire-8 key (7/7 FDR tests, "
        f"z = +{p6['hinge_weighted_z']:.2f}), collapses internal equivocation by "
        f"-{p10['internal_equivocation_drop_pct']:.1f}% (12.705 to 2.341 bits/type), proves a "
        f"{p10['automorphism_barrier_ratio']:.2f}x Botanical Species Automorphism Barrier, and provides a "
        f"5-Gate Anti-Pareidolia Reading Verification Harness (0/100 fake keys accepted, ROC AUC = "
        f"{p10['harness_roc_auc']:.3f}) while honestly keeping Gate 5 external archival key confirmation open.</p>"
        "<p><strong>Human-Directed AI Research Experiment &amp; Local Compute Disclosure:</strong> Conceived "
        "and directed by <strong>Sébastien Bernard</strong>. Nearly all quantitative computations, spectral-ink "
        "and image forensics, 10,000-permutation BH FDR tests, Inverse-H2 peeling, Optimal Transport alignments, "
        "and 692+ automated unit tests were executed locally on Sébastien's macOS workstation in deterministic "
        "open-source <strong>Python 3.13</strong> (NumPy, SciPy, Pillow, scikit-image, NetworkX), Poppler, "
        "Node.js, and Headless Chrome. Multi-agent specialist and read-only verifier swarms were predominantly "
        "powered by Google's <strong>Gemini</strong> family (Gemini Helium, Gemini Neon, Gemini Carbon), "
        "complemented by exploratory and cross-check audit work (Phases 8–10) with <strong>OpenAI</strong> "
        "(Astra). No AI opinion or intuition was ever accepted on faith — deterministic local code, planted "
        "positive controls, and our 0/100 fake-key harness decided every verdict.</p>"
        "<p><strong>Français canadien (fr-CA) :</strong> Enquête informatique et forensique à l'aveugle en "
        "18 phases conçue et dirigée par <strong>Sébastien Bernard</strong> sur les "
        f"{corpus['total_content_scans']} folios survivants de <em>Beinecke MS 408</em> (Bibliothèque Beinecke "
        "de livres rares et de manuscrits, Université Yale, identifiant <code>2002046</code>). Expérience de "
        "recherche IA dirigée par un humain exécutée localement sur macOS en Python 3.13 open source (NumPy, "
        "SciPy, Pillow, scikit-image, NetworkX), Poppler, Node.js et Headless Chrome, avec des essaims "
        "multi-agents propulsés principalement par Google Gemini (Gemini Helium, Gemini Neon, Gemini Carbon) "
        "et des audits croisés exploratoires (phases 8 à 10) avec OpenAI (Astra). Aucune intuition d'IA n'a "
        "été acceptée sur parole : 638 tests aveugles gelés (692+ tests au total) et un bouclier "
        "anti-paréidolie à 0 / 100 fausses clés admises (ROC AUC = 0,999) garantissent chaque résultat.</p>"
    )

    payload = {
        "title": (
            "Unmasking the Voynich Manuscript (Beinecke MS 408): "
            "An 18-Phase Blind Computational & Forensic Investigation "
            "(Bilingual Public Edition EN / FR-CA)"
        ),
        "upload_type": "publication",
        "publication_type": "report",
        "publication_date": RELEASE_DATE,
        "version": PROJECT_VERSION,
        "language": "eng",
        "access_right": "open",
        "license": "cc-by-4.0",
        "creators": [
            {
                "name": "Bernard, Sébastien",
                "affiliation": "Independent Researcher (Canada)",
            }
        ],
        "description": description_html,
        "keywords": [
            "Voynich Manuscript",
            "Beinecke MS 408",
            "Computational Codicology",
            "Statistical Cryptanalysis",
            "Historical Forensics",
            "Information Theory",
            "Anti-Pareidolia Verification",
            "Human-Directed AI Research",
            "Open Science",
            "Bilingual English French-Canadian",
        ],
        "related_identifiers": [
            {
                "identifier": YALE_URL,
                "relation": "isSupplementTo",
                "resource_type": "other",
                "scheme": "url",
            }
        ],
        "notes": (
            "Two-Chamber Blind Proof Vault & Local Verification: Chamber 1 (Phases 1-18; "
            "638/638 frozen blind unit tests across 80 suites; RELEASE_SHA256_V18.txt 23/23 OK) "
            "operated under an automated zero-reference firewall and remains permanently untouched. "
            "Verify locally via `python3 -m unittest discover -s tests -v` (692+ tests) and "
            "`python3 src/reading_truth_harness_v16.py --test-key <candidate.json>`. "
            "Dual Open-Science License: MIT License for software/scripts (`src/`, `tests/`), "
            "CC BY 4.0 for reports, translations, plates, and derived JSON datasets. "
            "Yale University's raw public-domain facsimile (`2002046.pdf`) is intentionally excluded "
            "from redistribution; download directly from Yale Beinecke Digital Collections."
        ),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def build_license_txt() -> str:
    return f"""DUAL OPEN-SCIENCE LICENSE
Unmasking the Voynich Manuscript (Beinecke MS 408)
Directed by Sébastien Bernard — Release {PROJECT_VERSION} ({RELEASE_DATE})

This repository and archival deposit use a Dual Open-Science License designed to maximize
reproducibility for both software engineers and humanities/scientific researchers:

  1. SOFTWARE & CODE (`src/`, `tests/`, HTML/JS/CSS builders, build scripts):
     Licensed under the MIT License (below).

  2. REPORTS, TRANSLATIONS, PLATES, FIGURES, DOCUMENTATION & DERIVED DATASETS
     (`*.md`, `*.pdf`, `public_edition/`, `data/`, `atlas/`):
     Licensed under Creative Commons Attribution 4.0 International (CC BY 4.0) (below).

  3. THIRD-PARTY ARCHIVAL SOURCE IMAGERY (YALE UNIVERSITY BEINECKE MS 408):
     Public-domain manuscript facsimile courtesy of Yale University; explicitly disclaimed
     from any copyright claim by this project (see Section 3 below).

===============================================================================
SECTION 1 — MIT LICENSE (SOFTWARE, SCRIPTS, TESTS & INTERACTIVE BUILDERS)
===============================================================================

Copyright (c) 2026 Sébastien Bernard

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

===============================================================================
SECTION 2 — CREATIVE COMMONS ATTRIBUTION 4.0 INTERNATIONAL (CC BY 4.0)
            (REPORTS, TRANSLATIONS, MUSEUM PLATES & DERIVED JSON DATASETS)
===============================================================================

Copyright (c) 2026 Sébastien Bernard

All original prose, bilingual reports (English and Canadian French fr-CA),
translations, analytical figures, museum plates, scholarship concordances,
and derived JSON/CSV datasets in this release are licensed under the Creative
Commons Attribution 4.0 International License (CC BY 4.0).

To view a copy of the full legal code, visit:
  https://creativecommons.org/licenses/by/4.0/legalcode

Summary of your rights (not a substitute for the full license):
  - Share: copy and redistribute the material in any medium or format for any purpose,
    even commercially.
  - Adapt: remix, transform, and build upon the material for any purpose, even commercially.

Under the following terms:
  - Attribution: You must give appropriate credit to Sébastien Bernard (see `CITATION.cff`),
    provide a link to the license, and indicate if changes were made. You may do so in any
    reasonable manner, but not in any way that suggests the licensor endorses you or your use.
  - No additional restrictions: You may not apply legal terms or technological measures that
    legally restrict others from doing anything the license permits.

===============================================================================
SECTION 3 — THIRD-PARTY ARCHIVAL SOURCE DISCLAIMER (BEINECKE MS 408)
===============================================================================

This project makes NO claim of copyright over the underlying medieval manuscript
Beinecke MS 408 ("The Voynich Manuscript") or over Yale University's public-domain
digital facsimile (Digital Facsimile ID 2002046), held and made openly accessible by:

  Beinecke Rare Book and Manuscript Library, Yale University
  New Haven, Connecticut, USA
  {YALE_URL}

All folio thumbnails, miniature crops, and analytical excerpts derived from Yale
University's public-domain facsimile remain free of any copyright claim by this
project and must retain proper institutional credit to the Beinecke Rare Book and
Manuscript Library, Yale University. The raw master facsimile PDF (`2002046.pdf`)
is excluded from Git and web redistribution; obtain it directly from Yale University.
"""


def build_gitignore() -> str:
    return """# =============================================================================
# Open-Science & Archival Repository .gitignore
# Beinecke MS 408 — Independent Blind Computational & Forensic Investigation
# =============================================================================

# --- Raw Yale Beinecke Public-Domain Facsimile & High-Res Scan Dumps ---
# NEVER commit Yale's raw 118 MB PDF or extracted full-page scans to Git;
# researchers should download Beinecke MS 408 (ID 2002046) directly from Yale.
2002046.pdf
data/scans/

# --- Large Archival Bundles & >50 MB Monograph PDF ---
# Attached directly to GitHub Releases (v1.0.0) & Zenodo archival DOI instead
# of bloating Git history or exceeding GitHub/Cloudflare size limits.
MANUSCRIPT_MONOGRAPH.pdf
MANUSCRIPT_FINAL_RELEASE_V18/
*.zip

# --- Generated Turnkey Cloudflare Pages Deploy & Isolated GitHub Export ---
# Rebuilt deterministically on demand via: python3 -B src/build_publish_kit_v21.py
# and ./scripts/publish_all.sh --dry-run
publish_kit/
publish_kit/cloudflare_pages/

# --- Internal Workspace Handoffs & Local Publish State ---
output/handoff/
scripts/.publish_state.json

# --- Temporary Atomic-Write Files & OS Artifacts ---
*.tmp
*.tmp.*
.*.tmp.*
.DS_Store
**/.DS_Store
Thumbs.db

# --- Python, Test & Build Caches ---
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/
.mypy_cache/
.ruff_cache/
.venv/
venv/

# --- Cloudflare Wrangler & Node Local Caches ---
.wrangler/
node_modules/
"""


def build_wrangler_jsonc() -> str:
    return f"""{{
  // Cloudflare Pages turnkey static deployment configuration
  // Rebuild bundle locally: python3 -B src/build_publish_kit_v21.py
  // Deploy in one command:  npx wrangler pages deploy publish_kit/cloudflare_pages --project-name {CF_PROJECT_NAME}
  "name": "{CF_PROJECT_NAME}",
  "compatibility_date": "{RELEASE_DATE}",
  "pages_build_output_dir": "publish_kit/cloudflare_pages"
}}
"""


def build_publishing_guide(
    pdf_sizes: dict[str, int],
    mono_size: int,
    zip_v20_size: int,
) -> str:
    return f"""# Publishing Guide: GitHub, Zenodo DOI & Cloudflare Pages

**Prepared for:** Sébastien Bernard  
**Project:** *Unmasking the Voynich Manuscript (Beinecke MS 408)* — Bilingual Public Edition (`EN` & `FR-CA`)  
**Release Version:** `{PROJECT_VERSION}` · **Date:** `{RELEASE_DATE}`

Everything in this repository is already **100% locally verified, self-audited, and ready for automated 1-command publication**. No files have been pushed to GitHub or deployed live yet — you stay completely in control of when and where you publish!

For ready-to-publish media notes, `Show HN`, `Voynich.ninja`, Reddit (`r/voynich`, `r/MachineLearning`, `r/Quebec`), LinkedIn / X / Bluesky launch threads (`EN` & `FR-CA`), and the launch-day posting checklist, see **[`LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`](LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md)**.

---

## Turnkey Automated Publishing Engine (`./scripts/publish_all.sh`)

Instead of running manual git, GitHub CLI, and Wrangler steps by hand, use the deterministic stdlib-only publishing engine **`./scripts/publish_all.sh`** (wrapping [`scripts/publish_release_v22.py`](scripts/publish_release_v22.py)):

```bash
# 0. SAFE LOCAL DRY-RUN (DEFAULT — zero remote pushes, zero live deploys!):
#    Verifies V18/V20/V21 SHA-256 + unit tests, stages a spotless single-commit
#    GitHub export in publish_kit/github_export/ (< 35 MiB, 0 forbidden files),
#    rebuilds & audits publish_kit/cloudflare_pages/ (< 25 MiB), and checks gh/npx auth.
./scripts/publish_all.sh --dry-run

# 1. STAGE A — Build & audit spotless GitHub export, create/push public GitHub repo,
#    and deploy live to Cloudflare Pages ($0 static unlimited) + HTTP 200 smoke checks
#    (then prints the single browser URL needed before Stage B: Zenodo GitHub toggle):
./scripts/publish_all.sh --stage-a

# 2. STAGE B — After flipping Zenodo GitHub toggle ON for voynich-blind-study:
#    Cuts GitHub Release v1.0.0 uploading MANUSCRIPT_MONOGRAPH.pdf (74 MiB),
#    VOYNICH_BILINGUAL_SHARE_PACK_V20.zip (78 MiB), all 4 bilingual PDFs,
#    FINAL_RESEARCH_PAPER_V18.pdf & PUBLIC_RELEASE_SHA256_V21.txt, then rebuilds
#    Cloudflare Pages with --releases-base-url for $0 viral-proof PDF offloading!
./scripts/publish_all.sh --stage-b

# 3. STAMP LIVE ZENODO DOI — Once Zenodo mints 10.5281/zenodo.<ID> (~1–2 min):
#    Validates DOI format, stamps README.md, CITATION.cff, and monograph-download.html,
#    pushes main, and redeploys Cloudflare Pages!
./scripts/publish_all.sh --set-doi 10.5281/zenodo.XXXXXXX
```

*(The manual step-by-step reference below remains documented for full transparency and custom workflows.)*

---

## 0. What Zenodo Is & Why It's Perfect Here

**[Zenodo](https://zenodo.org)** is a free, permanent, open-science archival repository operated by **CERN** (the European Organization for Nuclear Research) in Geneva and funded by the European Commission / OpenAIRE.

Why Zenodo is the ideal permanent home for this investigation:
- **Permanent Citable DOI (`10.5281/zenodo.xxxxxxx`):** Gives your research a real, immutable academic Digital Object Identifier that never rots and is automatically indexed by **Google Scholar**, **DataCite**, and **OpenAIRE**.
- **50 GB Free per Deposit:** Easily hosts your full 57-page blind monograph (`MANUSCRIPT_MONOGRAPH.pdf`, `{_fmt_mib(mono_size)}`) and your self-contained offline bilingual share pack (`VOYNICH_BILINGUAL_SHARE_PACK_V20.zip`, `{_fmt_mib(zip_v20_size)}`), both of which exceed Cloudflare Pages' `25 MiB` per-file static limit and GitHub's `50 MB` soft git warning.
- **Automatic GitHub Release Webhook:** Once connected once, every time you click **"Publish Release"** on GitHub (`v1.0.0`, `v1.1.0`, etc.), Zenodo automatically snapshots the repo, reads your pre-configured [`.zenodo.json`](.zenodo.json) metadata, and mints a permanent DOI!
- **Respects Yale Beinecke Library:** Neither GitHub, Zenodo, nor Cloudflare Pages re-hosts Yale's raw `2002046.pdf` (`118 MB`). Instead, `.zenodo.json` links formally to Yale's official Beinecke portal with `relation: "isSupplementTo"`.

---

## Step 1 — Publish a Clean GitHub Repository

Before pushing, confirm that `.gitignore` cleanly blocks `2002046.pdf`, `data/scans/`, `*.zip`, `MANUSCRIPT_MONOGRAPH.pdf`, and generated `publish_kit/cloudflare_pages/` artifacts!

### 1.1 Pre-Flight Verification (Local)
```bash
cd /Users/sebastienbernard/manuscrpipt

# Confirm all 692+ automated tests pass & cryptographic hashes are 100% OK
python3 -m unittest discover -s tests -v
shasum -a 256 -c RELEASE_SHA256_V18.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V21.txt

# Confirm raw Yale PDF & large archives are strictly ignored by .gitignore
git check-ignore --no-index -v 2002046.pdf data/scans/S001.jpg MANUSCRIPT_MONOGRAPH.pdf VOYNICH_BILINGUAL_SHARE_PACK_V20.zip publish_kit/cloudflare_pages/index.html
```

> **Clean Public Git History (Recommended):** Because earlier local workspace commits may have tracked large files, either initialize a fresh public repository in a clean export directory (`git init -b main && git add . && git commit -m "Initial public release v1.0.0"`) **or** create a spotless orphan branch right here (keeps all workspace files untouched):
> ```bash
> # Option A — Fresh clean public history on orphan branch `main-public` (keeps workspace files untouched)
> git checkout --orphan main-public
> git rm -rf --cached .
> git add .
> git status --short   # Verify ZERO 2002046.pdf, ZERO *.zip, ZERO MANUSCRIPT_MONOGRAPH.pdf!
> git commit -m "Release v1.0.0: Unmasking the Voynich Manuscript (Beinecke MS 408) — Bilingual Open-Science Edition"
> ```

### 1.2 Create the GitHub Repository & Push
Using the GitHub CLI (`gh`) — or create an empty public repo named `voynich-blind-study` on <https://github.com/new> and push:

```bash
# If using GitHub CLI:
gh repo create voynich-blind-study --public --source=. --remote=origin --push

# Or manually with git:
git remote add origin https://github.com/<YOUR-GITHUB-USERNAME>/voynich-blind-study.git
git branch -M main
git push -u origin main
```

### 1.3 Create GitHub Release `v1.0.0` (Attach the 74 MB Monograph & Offline Bilingual Pack!)
GitHub Releases allows free binary assets up to `2 GB` per file — ideal for the two files excluded from Git history:
- `MANUSCRIPT_MONOGRAPH.pdf` (`{_fmt_mib(mono_size)}` — 57-page, 18-chapter Chamber-1 Frozen Blind Monograph)
- `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`{_fmt_mib(zip_v20_size)}` — complete 100% offline bilingual portal + all 4 public PDFs + blind paper)

```bash
gh release create v1.0.0 \
  MANUSCRIPT_MONOGRAPH.pdf \
  VOYNICH_BILINGUAL_SHARE_PACK_V20.zip \
  VOYNICH_QUICK_STORY_EN.pdf \
  VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf \
  VOYNICH_FINAL_HUMAN_REPORT.pdf \
  VOYNICH_RAPPORT_FINAL_FR_CA.pdf \
  FINAL_RESEARCH_PAPER_V18.pdf \
  PUBLIC_RELEASE_SHA256_V21.txt \
  --title "v1.0.0 — Unmasking the Voynich Manuscript (Beinecke MS 408) Bilingual Public Edition" \
  --notes "18-Phase Independent Blind Computational & Forensic Investigation directed by Sébastien Bernard. Includes 638/638 permanently frozen Chamber-1 blind tests (692+ total), English & Canadian French illustrated PDFs, 57-page archival blind monograph, and 100% offline bilingual share pack. Source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript Library, Yale University."
```

*(You can also create Release `v1.0.0` in the GitHub web UI under **Releases -> Draft a new release** and drag-and-drop those files into the asset box.)*

---

## Step 2 — Mint Your Permanent Zenodo DOI

You have two effortless ways to mint your CERN-hosted Zenodo DOI (`10.5281/zenodo.xxxxxxx`):

### Option A — Automatic GitHub-to-Zenodo Webhook (Recommended!)
1. Sign in to **[zenodo.org](https://zenodo.org)** using **"Log in with GitHub"**.
2. Click your profile menu -> **GitHub** (<https://zenodo.org/account/settings/github/>).
3. Flip the toggle **ON** next to your `voynich-blind-study` repository.
4. Now publish Release `v1.0.0` on GitHub (Step 1.3 above).
5. Within 1–2 minutes, Zenodo automatically ingests your repository **plus [`.zenodo.json`](.zenodo.json)** (pre-filled with your exact English + French-Canadian description, author credit, CC BY 4.0 license, keywords, and Yale Beinecke MS 408 `isSupplementTo` link!) and mints your permanent DOI!
6. Optional: click **Edit** on the Zenodo record to attach `MANUSCRIPT_MONOGRAPH.pdf` (`{_fmt_mib(mono_size)}`) and `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`{_fmt_mib(zip_v20_size)}`) directly onto the DOI landing page so anyone clicking your DOI can download the 57-page monograph immediately.

### Option B — Direct 3-Minute Zenodo Web Upload (No GitHub Hook Needed)
1. Go to **[zenodo.org/uploads/new](https://zenodo.org/uploads/new)**.
2. Drag-and-drop:
   - `VOYNICH_QUICK_STORY_EN.pdf` (`{_fmt_mib(pdf_sizes["VOYNICH_QUICK_STORY_EN.pdf"])}`)
   - `VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf` (`{_fmt_mib(pdf_sizes["VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"])}`)
   - `VOYNICH_FINAL_HUMAN_REPORT.pdf` (`{_fmt_mib(pdf_sizes["VOYNICH_FINAL_HUMAN_REPORT.pdf"])}`)
   - `VOYNICH_RAPPORT_FINAL_FR_CA.pdf` (`{_fmt_mib(pdf_sizes["VOYNICH_RAPPORT_FINAL_FR_CA.pdf"])}`)
   - `FINAL_RESEARCH_PAPER_V18.pdf` (`{_fmt_mib(pdf_sizes["FINAL_RESEARCH_PAPER_V18.pdf"])}`)
   - `MANUSCRIPT_MONOGRAPH.pdf` (`{_fmt_mib(mono_size)}`)
   - `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`{_fmt_mib(zip_v20_size)}`)
   - `RELEASE_SHA256_V18.txt`, `PUBLIC_RELEASE_SHA256_V20.txt`, `PUBLIC_RELEASE_SHA256_V21.txt`
3. Copy the title, creator (`Bernard, Sébastien`), description, keywords, license (`CC BY 4.0`), and Yale `related_identifiers` directly from [`.zenodo.json`](.zenodo.json).
4. Click **Publish** to receive your permanent `10.5281/zenodo.xxxxxxx` DOI!
5. *(Pro touch)* Paste the minted DOI badge into `README.md`, `CITATION.cff` (`doi: 10.5281/zenodo.xxxxxxx`), and the Zenodo link in `publish_kit/cloudflare_pages/monograph-download.html`!

---

## Step 3 — Deploy Live Bilingual Site to Cloudflare Pages

Your complete turnkey static website is pre-built and audited inside **`publish_kit/cloudflare_pages/`**:
- Every single file is strictly **`< 25 MiB`** (largest file: `VOYNICH_FINAL_HUMAN_REPORT.pdf` at `{_fmt_mib(pdf_sizes["VOYNICH_FINAL_HUMAN_REPORT.pdf"])}`).
- Includes custom `1200x630` Open Graph preview card (`og-preview.jpg`) so sharing links on iMessage, WhatsApp, LinkedIn, Reddit, or Substack shows crisp *Beinecke MS 408* folio artwork!
- Includes clean `_redirects` shortcuts, `_headers` security/cache rules, `robots.txt`, and `monograph-download.html` (zero 404s!).
- Configured via [`wrangler.jsonc`](wrangler.jsonc) (`name: "{CF_PROJECT_NAME}"`).

### Option A — Instant 1-Command CLI Deploy (`wrangler`)
```bash
# (Optional) Rebuild the static bundle fresh first
python3 -B src/build_publish_kit_v21.py

# Log in to Cloudflare once (opens browser)
npx wrangler login

# Deploy live in ONE command!
npx wrangler pages deploy publish_kit/cloudflare_pages --project-name {CF_PROJECT_NAME}
```

Cloudflare immediately gives you a fast global HTTPS URL:
- **Main Bilingual Portal (English default):** `https://{CF_PROJECT_NAME}.pages.dev/`
- **Direct French-Canadian Link (shareable French-Canadian landing URL):** `https://{CF_PROJECT_NAME}.pages.dev/fr`
- **All Built-In Friendly Shortcut URLs (`_redirects`):**
  - `/fr` -> Interactive Bilingual Portal directly in **Français (CA)** (`public_edition/index.html#lang=fr`)
  - `/en` -> Interactive Bilingual Portal in **English**
  - `/story` -> 5-Minute Illustrated Quick Story (`VOYNICH_QUICK_STORY_EN.pdf`)
  - `/histoire` -> Histoire illustrée en 5 minutes (`VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`)
  - `/report` -> 27-Page English Flagship Illustrated Report (`VOYNICH_FINAL_HUMAN_REPORT.pdf`)
  - `/rapport` -> Rapport complet illustré de 27 pages (`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`)
  - `/reader` -> 205-Page Interactive Open-Book Reader & Live Key-Tester (`atlas/translations.html`)
  - `/observatory` -> 30-Tab Frozen Blind Scientific Observatory (`atlas/index.html`)
  - `/paper` -> 15-Page Frozen Blind Technical Paper (`FINAL_RESEARCH_PAPER_V18.pdf`)
  - `/monograph` -> 57-Page Blind Monograph Archival Download Page (`monograph-download.html`)

### Option B — Cloudflare Dashboard (Drag-and-Drop or GitHub Auto-Deploy)
1. Open **[dash.cloudflare.com](https://dash.cloudflare.com)** -> **Workers & Pages** -> **Create** -> **Pages**.
2. **Direct Upload (zero build config):** Choose **Upload assets**, name the project `{CF_PROJECT_NAME}`, and drag-and-drop the entire `publish_kit/cloudflare_pages/` folder!
3. **Or Connect to GitHub:** Link your `voynich-blind-study` repo, set Build command to `python3 -B src/build_publish_kit_v21.py`, and Build output directory to `publish_kit/cloudflare_pages`.
4. **Optional Custom Domain:** In your Cloudflare Pages project -> **Custom domains** -> add e.g. `voynich.yourdomain.ca` (automatic HTTPS SSL certificate in ~60 seconds!).

---

## Step 4 — Ready-to-Send Polite Outreach Templates

Replace `[LIVE-SITE-URL]`, `[GITHUB-URL]`, and `[ZENODO-DOI-URL]` with your live links before sending.

### 4A. Respectful Scholarly Note to Yale University Beinecke Library Curators

> **To:** Beinecke Rare Book and Manuscript Library (`beinecke.library@yale.edu`)  
> **Subject:** Thank you for open access to Beinecke MS 408 — Independent Open-Science Computational Study  
>
> Dear Curators and Staff of the Beinecke Rare Book and Manuscript Library,
>
> I am writing simply to express my sincere gratitude to Yale University and the Beinecke Library for placing the high-resolution public-domain digital facsimile of **Beinecke MS 408** (Digital Facsimile ID `2002046`) in open online access for independent researchers worldwide.
>
> Inspired by a lifelong fascination with MS 408, I recently completed an 18-phase open-science computational and forensic investigation designed as a **Human-Directed AI Research Experiment**. To eliminate confirmation bias, Phases 1–18 ran inside a strict zero-reference blindfold firewall (zero prior Voynich transcriptions or literature), executing deterministic local Python 3.13 scripts (image stratigraphy, spectral-ink Mahalanobis forensics, 10,000-permutation FDR tests, information-theoretic modeling, and 638 frozen automated unit tests) with multi-agent AI swarms (Google Gemini and OpenAI) audited by read-only verifiers and planted positive controls.
>
> We have now released a bilingual (**English & Canadian French**) public edition and open archival deposit with prominent institutional attribution to Yale University and the Beinecke Library (and without redistributing Yale's raw master PDF):
> - Interactive Bilingual Edition: `[LIVE-SITE-URL]` (French: `[LIVE-SITE-URL]/fr`)
> - Permanent Archival Deposit (Zenodo DOI): `[ZENODO-DOI-URL]`
> - Open-Source Code & 692+ Verification Tests (GitHub): `[GITHUB-URL]`
>
> Our study stays strictly within verifiable boundaries — including reporting where internal statistical structure hits a mathematical identifiability barrier (`6.92×` botanical species automorphism) and leaving external lexical confirmation honestly open. Thank you again for preserving MS 408 and making rigorous independent inquiry possible.
>
> Warm regards,  
> **Sébastien Bernard**  
> Independent Researcher, Canada

---

### 4B. Scientific Post for Voynich.ninja / Malta Voynich Conference Community

> **Title:** *Two-Chamber Blind Computational & Forensic Study of Beinecke MS 408 (638 Frozen Blind Tests, Ink Chronometry, Equivocation Theorem & 0/100 Anti-Pareidolia CLI Harness)*
>
> Hi everyone,
>
> I'm sharing an open-science computational & forensic study of **Beinecke MS 408** (`205` surviving folios, `35,816` clean tokens, `324` starred recipes) structured around a **Two-Chamber Blindfold Firewall**:
> - **Chamber 1 (Phases 1–18, frozen, `638/638` unit tests):** Zero EVA, zero prior Voynich papers, zero external dictionaries — all analyses run locally in deterministic Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`).
> - **Chamber 2 (Phases 19–21):** Post-hoc concordance against classical scholarship (Currier, Davis, Zandbergen, Reddy/Knight, Lindemann/Bowern, etc.), bilingual EN/FR-CA edition, and full disclosure of our Human-Directed AI Research Experiment workflow (local Python compute + Gemini/OpenAI specialist & read-only verifier swarms — zero AI claims accepted without deterministic code & planted controls).
>
> **Headline verifiable results (plus honest negative results!):**
> 1. **Currier A/B & Hands:** 5 workshop sub-hands (`W1–W5`, quire NMI `z = +20.88`), while residual cross-scribe excess JSD in Acts II/IV/V collapses to **`-0.00439` (`q = 0.882`)** once topic/section is controlled.
> 2. **Spectral-Ink & Nib Chronometry:** All `12/12` zodiac wheel month names are statistically foreign additions (`DM = 8.81` vs same-hand `p95 = 3.27`), whereas **`f.66r`'s left-column key** matches the original scribe's ink (`DM = 2.75`, `97.1%` overlap with `f.57v` ring tokens).
> 3. **Excised 12-Page Quire 8 (`ff.59–64`):** `7/7` FDR-significant hinge-excision tests (`78.6%` vs `8.9%` null, `z = +4.95`); Layer-1 peeling boosts stranded pointers on `f.58` & `f.66` to `z = +5.113`.
> 4. **Honest Phonetic Collapse (`0/14`):** Simple alphabetic/syllabic Romance/Latin MCMC attacks yield **`0/14` dual-gate locks** despite `89.5%` exact recovery on planted syllabic controls — pointing instead to a Two-Layer Compositional Encoder (`H2`, `RMS-z = 0.4742`, `12/12` invariants within `1σ`).
> 5. **Shannon Equivocation & Open CLI Harness:** Internal structure drops token uncertainty **`-81.6%`** (`12.705 -> 2.341 bits/type`) and reveals a **`6.92×` Botanical Species Automorphism Barrier** — proving why *Gate 5* (external archival key) remains honestly OPEN. You can test **any** candidate lexical key locally with zero pareidolia (`0/100` fake keys accepted, `ROC AUC = 0.999`):
>    ```bash
>    python3 src/reading_truth_harness_v16.py --test-key candidate.json
>    ```
>
> - Interactive Bilingual Portal & 205-Page Reader: `[LIVE-SITE-URL]` (`/reader` · `/observatory`)
> - 15-Page Blind Paper (`FINAL_RESEARCH_PAPER_V18.pdf`): `[LIVE-SITE-URL]/paper`
> - Code, 692+ Tests & Data: `[GITHUB-URL]` · Zenodo DOI: `[ZENODO-DOI-URL]`
>
> Constructive critique, replication runs, and counter-tests via the `--test-key` harness are warmly welcomed!

---

### 4C. Social Posts — LinkedIn / Substack / Reddit (`EN` & `FR-CA`)

#### English (`LinkedIn` / `Substack` / `r/voynich` / `r/compsci`)
> For years, the 600-year-old **Voynich Manuscript** (*Beinecke MS 408*, Yale University) has fascinated me. Over the past weeks, I turned that long-standing curiosity into a full **Human-Directed AI Research Experiment** — running an 18-phase blind computational & forensic investigation directly on my local Mac in open-source Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), coordinating multi-agent Google Gemini & OpenAI swarms under one strict rule: **no AI opinion is ever accepted on faith.**
>
> Every single test ran blind (no prior Voynich books or transcriptions) and had to survive deterministic Python verification, planted positive controls, and a `0 / 100` fake-key Anti-Pareidolia Harness (`692+` automated tests total).
>
> **What we proved — and what we honestly falsified:**
> - Not a hoax (`99.86%` posterior): matches a `~1450–1510` Northern Italian medico-astrological bathhouse & apothecary guild compendium (`97.22%` Jaccard).
> - Drawings came first, text flowed left-to-right, paint washes came last (`p = 3.92e-15`).
> - All 12 zodiac month names were added later in foreign ink (`DM = 8.81`), while `f.66r`'s left-column key is in the **original scribe's ink** (`DM = 2.75`) — sitting right beside the **surgically excised 12-page Quire 8** (`z = +4.95`).
> - Simple phonetic ciphers fail (`0/14` vs `89.5%` planted control); instead, a Two-Layer Compositional Script (`H2`) reproduces `12/12` statistical invariants (`RMS-z = 0.4742`) and cuts uncertainty by `-81.6%` — while proving mathematically why external archival key recovery (Gate 5) remains honestly **open**.
>
> Everything is open-source, reproducible, and available in both **English** and **Canadian French**:
> - Interactive Bilingual Portal (start with the 5-minute illustrated story!): `[LIVE-SITE-URL]`
> - Version française (CA): `[LIVE-SITE-URL]/fr`
> - GitHub & 692+ Tests: `[GITHUB-URL]` · Permanent Zenodo DOI: `[ZENODO-DOI-URL]`
>
> Huge thanks to Yale University's Beinecke Rare Book and Manuscript Library for making MS 408 open to the world!

#### Français canadien (`LinkedIn` / `Substack` / `r/Quebec`)
> Depuis des années, le **manuscrit de Voynich** (*Beinecke MS 408*, Université Yale) — vieux de 600 ans et réputé indéchiffrable — suscite ma curiosité. J'ai décidé de transformer cette curiosité en une véritable **expérience de recherche IA dirigée par un humain** : 18 phases d'enquête informatique et forensique menées **totalement à l'aveugle** sur mon ordinateur macOS en **Python 3.13** open source (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), avec des essaims multi-agents Google Gemini et OpenAI soumis à une règle absolue : **aucune intuition d'IA n'est jamais acceptée sur parole.**
>
> Chaque résultat a été vérifié par du code local déterministe, des témoins positifs implantés et notre bouclier anti-paréidolie à `0 / 100` fausses clés admises (`692+` tests automatisés, dont `638` tests aveugles gelés).
>
> **Ce que l'enquête démontre — et ce qu'elle réfute honnêtement :**
> - Ce n'est pas un canular aléatoire : il s'agit d'un manuel médico-astrologique, balnéologique et apothicaire (`~1450–1510`, nord de l'Italie) composé en 5 actes cohérents.
> - Les 12 noms de mois des roues zodiacales ont été ajoutés plus tard avec une autre encre (`DM = 8,81`), tandis que la colonne clé du folio `f.66r` est bien de la **main et de l'encre d'origine** (`DM = 2,75`) — juste à côté du cahier-clé de 12 pages (**Quire 8**) retiré chirurgicalement!
> - Les déchiffrements phonétiques simples échouent (`0/14`) : le texte suit une écriture compositionnelle à deux couches (`H2`, `12/12` invariants statistiques reproduits) qui réduit l'incertitude de `-81,6 %` tout en prouvant mathématiquement pourquoi l'étape finale (clé externe d'archive) demeure honnêtement **ouverte**.
>
> L'édition complète est bilingue (**anglais** et **français canadien**) et gratuite — commencez par l'histoire illustrée en 5 minutes :
> - **Portail interactif en français (CA) :** `[LIVE-SITE-URL]/fr`
> - **Histoire illustrée en 5 minutes (PDF) :** `[LIVE-SITE-URL]/histoire`
> - **Code open source et 692+ tests (GitHub) :** `[GITHUB-URL]` · **DOI Zenodo :** `[ZENODO-DOI-URL]`
>
> Merci à la Bibliothèque Beinecke de l'Université Yale d'offrir MS 408 en libre accès au monde entier!

*(For the complete 7-part bilingual press note, `Show HN`, `Voynich.ninja`, Reddit `r/voynich` / `r/MachineLearning` / `r/Quebec`, LinkedIn / X / Bluesky threads paired with `og-preview.jpg`, and the exact Launch-Day Posting Checklist, open **[`LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`](LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md)**.)*
"""


def build_launch_kit_md(
    sc: dict[str, Any],
    bi: dict[str, Any],
    zenodo_doi: str | None = None,
) -> str:
    """Deterministically generate LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md with zero hardcoded drifting metrics."""
    vm = sc["verified_metrics"]
    corpus = vm["corpus"]
    p1 = vm["pillar_1_origin"]
    p2 = vm["pillar_2_production"]
    p3 = vm["pillar_3_currier_scribes"]
    p4 = vm["pillar_4_script_featural"]
    p5 = vm["pillar_5_hoax_vs_h2"]
    p6 = vm["pillar_6_excised_quire8"]
    p7 = vm["pillar_7_marginalia_ink"]
    p8 = vm["pillar_8_whole_book_unity"]
    p9 = vm["pillar_9_phonetic_collapse"]
    p10 = vm["pillar_10_gold_standard"]

    an_en = bi["author_note"]["en"]
    an_fr = bi["author_note"]["fr_ca"]

    live_url = f"https://{CF_PROJECT_NAME}.pages.dev"
    github_url = GITHUB_REPO_URL
    doi_url = f"https://doi.org/{zenodo_doi}" if zenodo_doi else "[ZENODO-DOI-URL]"

    def _fr_num(val: float, decimals: int = 2) -> str:
        return f"{val:.{decimals}f}".replace(".", ",")

    def _fr_int(val: int) -> str:
        return f"{val:,}".replace(",", "\u00a0")

    return f"""# Launch Kit: Press Notes, Community Posts & Social Threads (`EN` & `FR-CA`)

**Project:** *Unmasking the Voynich Manuscript (Beinecke MS 408)* — 18-Phase Independent Blind Computational & Forensic Investigation  
**Directed by:** Sébastien Bernard (Independent Researcher, Canada)  
**Source Manuscript:** *Beinecke MS 408*, **Beinecke Rare Book and Manuscript Library, Yale University** (Digital Facsimile ID `2002046` · <{YALE_URL}>)  
**Release Version:** `{PROJECT_VERSION}` · **Date:** `{RELEASE_DATE}` · **Visual Share Card:** `publish_kit/cloudflare_pages/og-preview.jpg` (`1200×630`)

> **Editorial Integrity Rules Built Into Every Draft Below:**
> 1. **Zero hype:** Never claim the manuscript has been cracked or completely translated — always state the **`{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical species barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×` automorphism limit), **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`** simple phonetic collapse, **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}`** Anti-Pareidolia Harness (`ROC AUC = {p10["harness_roc_auc"]:.3f}`), and that **Gate 5 (external archival key)** remains openly unsolved.
> 2. **Author's stance:** Every channel reflects Sébastien Bernard's signed framing — *"{an_en["closing"]}"* / *« {an_fr["closing"]} »*
> 3. **Full credit & transparency:** Prominent institutional attribution to **Yale University's Beinecke Rare Book and Manuscript Library** (raw `2002046.pdf` excluded from redistribution) plus explicit disclosure of local **macOS Python 3.13** deterministic execution and **Google Gemini** (`Gemini Helium`, `Gemini Neon`, `Gemini Carbon`) + **OpenAI** (`Astra`, Phases 8–10) multi-agent swarms under strict zero-faith verification.

---

## 1. 1-Page Media / Press Note (`English`)

**FOR IMMEDIATE RELEASE — `{RELEASE_DATE}`**  
**Contact:** Sébastien Bernard · Independent Researcher (Canada) · Email: [`{CONTACT_EMAIL}`](mailto:{CONTACT_EMAIL}) · LinkedIn: <{LINKEDIN_URL}> · GitHub: <{github_url}>

### Independent 18-Phase Blind Computational Study of the Voynich Manuscript (*Beinecke MS 408*) Maps Its Guild Structure, Excised 12-Page Key, and Mathematical Limits of Decipherment

**CANADA —** Independent researcher and technologist **Sébastien Bernard** has released an open-science, bilingual (**English & Canadian French**) computational and forensic investigation of **Beinecke MS 408** (*The Voynich Manuscript*), based on the public-domain high-resolution digital facsimile provided by the **Beinecke Rare Book and Manuscript Library, Yale University** (Digital Facsimile ID `2002046`).

Unlike traditional claims that announce a secret cipher breakthrough, this investigation ran its entire 18-phase core inside an automated **zero-reference blindfold firewall** — excluding all prior Voynich literature, EVA transcriptions, and external dictionaries — and permanently froze its **`{corpus["blind_tests_total"]} / {corpus["blind_tests_total"]}` automated blind unit tests** (across `{corpus["blind_test_files_total"]}` suites) before opening a public concordance layer.

> *"{an_en["closing"]}"* — **Sébastien Bernard**

#### Key Verifiable Findings — and Honest Boundaries
- **Not a random hoax (`{p5["meaningful_posterior_pct"]:.2f}%` posterior across `1,000` Digital Twins):** Across `{corpus["total_content_scans"]}` surviving folios (`{corpus["clean_body_tokens"]:,}` clean body tokens, `{corpus["clean_starred_recipes"]}` starred recipes, `{corpus["clean_isolated_labels"]}` isolated labels), the codex aligns with an integrated **Medico-Astrological Balneo-Spagyric & Apothecary Guild Compendium** (`G7`, Jaccard `{p1["genre_jaccard_pct"]:.2f}%`, `100%` Monte Carlo win rate) from a **Po-Valley / Sub-Alpine Cisalpine milieu (`~1450–1510`, `M1`, `{p1["milieu_jaccard_pct"]:.2f}%`, `q = {p1["milieu_row_perm_q"]:.4f}`)**.
- **Physical stratigraphy & original ink vs. later marginalia:** Illustrations were drawn first (`r = {p2["drawing_contour_track_r"]:.4f}`, `p = {p2["drawing_first_p"]:.2e}`), text flowed strictly left-to-right (recto `z = +{p2["ltr_recto_z"]:.2f}`), and pigment washes were applied last (`p = {p2["paint_wash_last_p"]:.2e}`). Spectral-ink and nib-width forensics establish that **all `{p7["wheels_total_count"]}/{p7["wheels_total_count"]}` zodiac wheel month names are later foreign additions** (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`, `{p7["wheels_contemporary_count"]}/{p7["wheels_total_count"]}` contemporary), whereas **`f.66r`'s left-column key** was written in the **original scribe's own ink** (`DM = {p7["f66r_left_col_dm_joint"]:.2f} <= p95 = {p7["same_hand_p95_dm_joint"]:.2f}`, `{p7["f66r_in_57v_ring_pct"]:.2f}%` overlap with `f.57v`).
- **A surgically excised 12-page key (`Quire 8`, ff. 59–64):** `{p6["tests_sig_fdr"]}/{p6["tests_total"]}` FDR-controlled permutation tests (`z = +{p6["hinge_weighted_z"]:.2f}`, `{p6["hinge_weighted_obs_pct"]:.1f}%` vs `{p6["hinge_weighted_null_pct"]:.1f}%` null) pinpoint missing leaves at sub-book hinges, leaving `{p6["total_q8_stranded_pointers"]}` stranded hub pointers on `f.58` and `f.66` (peeled `z = +{p6["l1_dangling_z"]:.3f}`).
- **Two-Layer Compositional Script (`H2`) & honest phonetic falsification:** Simple alphabetic and syllabic Romance/Latin cipher attacks yield **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}` dual-gate locks** — even though the exact same MCMC solver recovers `{p9["planted_s2_exact_pct"]:.1f}%` on planted syllabic controls. Instead, a **Two-Layer Compositional Encoder (`H2`)** reproduces `{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` empirical corpus invariants within `1σ` (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`).
- **Mathematical Identifiability Limit & Anti-Pareidolia Shield:** Internal structure eliminates **`-{p10["internal_equivocation_drop_pct"]:.1f}%`** of token uncertainty (`{p10["stage0_h_tok"]:.3f} -> {p10["stage4_h_tok"]:.3f}` bits/type), yet exposes a **`{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical species barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×` automorphism limit) proving why **Gate 5 (external archival key)** remains honestly **OPEN**. The study releases an open CLI **Anti-Pareidolia Verification Harness** admitting **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}`** fake keys (`ROC AUC = {p10["harness_roc_auc"]:.3f}`) so anyone can test candidate keys objectively.

#### Transparent Human-Directed AI & Local Open-Source Methodology
Conceived and directed by **Sébastien Bernard**, the project is an explicit **Human-Directed AI Research Experiment**. Nearly all measurements, image/spectral forensics, `10,000`-permutation BH FDR tests, and unit tests ran **locally on macOS in deterministic open-source Python 3.13** (`NumPy`, `SciPy`, `Pillow (PIL)`, `scikit-image`, `NetworkX`), Poppler, Node.js, and Headless Chrome. Multi-agent specialist and read-only verifier swarms were predominantly powered by Google's **Gemini** family (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**), complemented by exploratory and cross-check audit work (Phases 8–10) with **OpenAI** (**Astra**). **No AI opinion or intuition was ever accepted on faith** — deterministic local code, planted controls, and the `0/100` fake-key harness governed every verdict.

#### Institutional Credit & Open Access Links
All manuscript imagery derives from the public-domain digital facsimile of **Beinecke MS 408** (ID `2002046`), courtesy of the **Beinecke Rare Book and Manuscript Library, Yale University** (<{YALE_URL}>). Yale's raw master PDF (`2002046.pdf`) is never redistributed.
- **Interactive Bilingual Portal (`EN` | `FR-CA`):** <{live_url}> (French-Canadian direct: <{live_url}/fr>)
- **5-Minute Illustrated Story (`EN` / `FR-CA` PDFs):** <{live_url}/story> · <{live_url}/histoire>
- **205-Page Open-Book Reader & Live Key-Tester:** <{live_url}/reader> · **30-Tab Observatory:** <{live_url}/observatory>
- **Open-Source Code (`MIT`) & Datasets (`CC BY 4.0`):** <{github_url}> · **Permanent Zenodo DOI:** {doi_url}

---

## 2. Note de presse 1 page (`Français canadien — fr-CA`)

**POUR DIFFUSION IMMÉDIATE — `{RELEASE_DATE}`**  
**Contact :** Sébastien Bernard · Chercheur indépendant (Canada) · Courriel : [`{CONTACT_EMAIL}`](mailto:{CONTACT_EMAIL}) · LinkedIn : <{LINKEDIN_URL}> · GitHub : <{github_url}>

### Une enquête informatique à l'aveugle en 18 phases sur le manuscrit de Voynich (*Beinecke MS 408*) cartographie sa structure apothicaire, son cahier-clé excisé et les limites mathématiques du déchiffrement

**CANADA —** Le chercheur indépendant et technologue **Sébastien Bernard** publie aujourd'hui en libre accès et en version bilingue (**anglais** et **français canadien**) une enquête informatique et forensique sur **Beinecke MS 408** (le *manuscrit de Voynich*), réalisée à partir du fac-similé numérique du domaine public offert par la **Beinecke Rare Book and Manuscript Library, Yale University** (identifiant numérique `2002046`).

À contre-courant des annonces sensationnalistes, les 18 phases scientifiques du projet se sont déroulées derrière un **pare-feu à l'aveugle sans référence externe** — excluant toute transcription EVA, tout ouvrage antérieur sur Voynich et tout dictionnaire externe — avant de geler cryptographiquement ses **`{corpus["blind_tests_total"]} / {corpus["blind_tests_total"]}` tests unitaires aveugles** (`{corpus["blind_test_files_total"]}` suites) et d'ouvrir une édition publique bilingue.

> *« {an_fr["closing"]} »* — **Sébastien Bernard**

#### Constats vérifiables — et limites assumées avec rigueur
- **Ce n'est pas un canular aléatoire (probabilité a posteriori de `{_fr_num(p5["meaningful_posterior_pct"])}` % sur `1 000` jumeaux numériques) :** Sur `{corpus["total_content_scans"]}` folios survivants (`{_fr_int(corpus["clean_body_tokens"])}` mots nettoyés, `{corpus["clean_starred_recipes"]}` recettes étoilées, `{corpus["clean_isolated_labels"]}` étiquettes isolées), le codex correspond à un **compendium médico-astrologique, balnéologique et apothicaire** (`G7`, indice de Jaccard `{_fr_num(p1["genre_jaccard_pct"])}` %) d'un milieu cisalpin / de la vallée du Pô (`~1450–1510`, `M1`, `{_fr_num(p1["milieu_jaccard_pct"])}` %, `q = {_fr_num(p1["milieu_row_perm_q"], 4)}`).
- **Stratigraphie physique et chronométrie spectrale des encres :** Les dessins ont été tracés en premier (`r = {_fr_num(p2["drawing_contour_track_r"], 4)}`, `p = {p2["drawing_first_p"]:.2e}`), le texte a été écrit de gauche à droite (`z = +{_fr_num(p2["ltr_recto_z"])}` au recto) et les lavis pigmentaires appliqués en dernier (`p = {p2["paint_wash_last_p"]:.2e}`). Les **`{p7["wheels_total_count"]}/{p7["wheels_total_count"]}` noms de mois inscrits dans les roues zodiacales sont tous des ajouts ultérieurs étrangers** (`DM = {_fr_num(p7["wheels_pooled_dm_joint"])}`), alors que **la colonne clé à gauche du folio `f.66r` appartient à l'encre et à la plume d'origine** (`DM = {_fr_num(p7["f66r_left_col_dm_joint"])} <= p95 = {_fr_num(p7["same_hand_p95_dm_joint"])}`, chevauchement de `{_fr_num(p7["f66r_in_57v_ring_pct"])}` % avec la roue de `f.57v`).
- **Excision chirurgicale d'un cahier-clé de 12 pages (`Quire 8`, ff. 59–64) :** `{p6["tests_sig_fdr"]}/{p6["tests_total"]}` tests sous contrôle FDR (`z = +{_fr_num(p6["hinge_weighted_z"])}`, `{_fr_num(p6["hinge_weighted_obs_pct"], 1)}` % contre `{_fr_num(p6["hinge_weighted_null_pct"], 1)}` % sous hypothèse nulle) confirment le retrait ciblé aux charnières du codex, laissant `{p6["total_q8_stranded_pointers"]}` pointeurs orphelins sur `f.58` et `f.66` (`z = +{_fr_num(p6["l1_dangling_z"], 3)}` après décapage L1).
- **Écriture compositionnelle à deux couches (`H2`) et réfutation phonétique honnête :** Les attaques phonétiques simples (alphabétiques ou syllabiques romanes/latines) donnent **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}` verrouillages valides**, alors que le même solveur MCMC récupère `{_fr_num(p9["planted_s2_exact_pct"], 1)}` % sur des témoins syllabiques implantés. Un **encodeur compositionnel à deux couches (`H2`)** reproduit `{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` invariants empiriques à moins de `1σ` (`RMS-z = {_fr_num(p5["h2_rms_z_pooled"], 4)}`).
- **Barrière mathématique d'identifiabilité et bouclier anti-paréidolie :** La structure interne réduit l'incertitude de **`-{_fr_num(p10["internal_equivocation_drop_pct"], 1)}` %** (`{_fr_num(p10["stage0_h_tok"], 3)} -> {_fr_num(p10["stage4_h_tok"], 3)}` bits/type), mais démontre une **barrière botanique de `{_fr_num(p10["rare_botanical_h_bits"])}` bits** (facteur d'automorphisme `{_fr_num(p10["automorphism_barrier_ratio"])}×`) expliquant pourquoi **la porte 5 (clé externe d'archive)** demeure honnêtement **ouverte**. Le harnais CLI anti-paréidolie ouvert n'admet **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}`** fausses clés (`ROC AUC = {_fr_num(p10["harness_roc_auc"], 3)}`).

#### Transparence : expérience IA dirigée par un humain et calcul local en Python 3.13
Conçue et dirigée par **Sébastien Bernard**, cette étude est une **expérience de recherche IA dirigée par un humain**. La quasi-totalité des calculs, de la forensique d'image et d'encre, des tests à `10 000` permutations FDR et des tests unitaires ont été exécutés **localement sur poste macOS en Python 3.13 open source** (`NumPy`, `SciPy`, `Pillow (PIL)`, `scikit-image`, `NetworkX`), avec Poppler, Node.js et Headless Chrome. Les essaims multi-agents spécialistes et vérificateurs en lecture seule ont été propulsés principalement par la famille **Google Gemini** (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**), complétés par des audits croisés exploratoires (phases 8 à 10) avec **OpenAI** (**Astra**). **Aucune opinion ni intuition d'IA n'a jamais été acceptée sur parole.**

#### Attribution institutionnelle et liens en libre accès
Toutes les images proviennent du fac-similé du domaine public de **Beinecke MS 408** (identifiant `2002046`), gracieuseté de la **Beinecke Rare Book and Manuscript Library, Yale University** (<{YALE_URL}>). Le PDF maître de Yale (`2002046.pdf`) n'est jamais redistribué.
- **Portail interactif en français (CA) :** <{live_url}/fr> (version anglaise : <{live_url}>)
- **Histoire illustrée en 5 minutes (PDF FR-CA) :** <{live_url}/histoire> · **Rapport complet illustré (27 p.) :** <{live_url}/rapport>
- **Lecteur interactif de 205 pages et testeur de clés :** <{live_url}/reader> · **Observatoire à 30 onglets :** <{live_url}/observatory>
- **Code open source (`MIT`) et données (`CC BY 4.0`) :** <{github_url}> · **DOI Zenodo permanent :** {doi_url}

---

## 3. `Show HN` Post (Hacker News)

**Suggested Title:**  
`Show HN: Beinecke MS 408 — 18-Phase Blind Computational Study & 0/100 Anti-Pareidolia CLI`

**Post Body (first comment immediately after submitting `{live_url}`):**

> Hi HN,
>
> I'm sharing an open-source computational & forensic study of the Voynich Manuscript (*Beinecke MS 408*, Yale Beinecke Library, Digital Facsimile ID `2002046`) built around a strict **Two-Chamber Blindfold Firewall**:
>
> - **Chamber 1 (Phases 1–18, frozen, `{corpus["blind_tests_total"]}/{corpus["blind_tests_total"]}` automated blind unit tests across `{corpus["blind_test_files_total"]}` suites):** Zero EVA transcriptions, zero prior Voynich papers, zero external dictionaries. Every test ran locally on macOS in deterministic Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`) starting straight from folio pixels.
> - **Chamber 2 (Public Edition, `EN` & `FR-CA`):** Post-hoc concordance against classical scholarship, interactive 205-page folio/recipe reader, and a bilingual public edition.
>
> **Why I built it this way:** I am not a professional cryptographer or historian — I'm a programmer and technologist testing how far local Python forensics and human-directed multi-agent AI swarms (primarily Google **Gemini Helium / Neon / Carbon**, plus exploratory cross-check audits in Phases 8–10 with **OpenAI Astra**) can go under one rule: **no AI intuition is ever accepted on faith.** Every hypothesis had to survive deterministic local code, planted positive controls (`{p9["planted_s2_exact_pct"]:.1f}%` / `{p10["ot_planted_top3_pct"]:.2f}%`), and a `0/{p10["fake_keys_tested"]}` fake-key Anti-Pareidolia Harness (`ROC AUC = {p10["harness_roc_auc"]:.3f}`).
>
> **What survived — and what cleanly failed:**
> 1. **Hoax falsified (`{p5["meaningful_posterior_pct"]:.2f}%` posterior across `1,000` twins):** Matches a `~1450–1510` Po-Valley / Cisalpine medico-astrological bathhouse & apothecary compendium (`G7`, `{p1["genre_jaccard_pct"]:.2f}%` Jaccard) with drawings drawn first (`p = {p2["drawing_first_p"]:.2e}`), text written left-to-right, and washes applied last (`p = {p2["paint_wash_last_p"]:.2e}`).
> 2. **Spectral-ink chronometry:** All `{p7["wheels_total_count"]}/{p7["wheels_total_count"]}` zodiac wheel month names are later foreign ink (`DM = {p7["wheels_pooled_dm_joint"]:.2f}` vs same-hand `p95 = {p7["same_hand_p95_dm_joint"]:.2f}`), while `f.66r`'s left-column key is in the **original scribe's ink** (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`) right beside the surgically excised 12-page **Quire 8** (`z = +{p6["hinge_weighted_z"]:.2f}`, `{p6["total_q8_stranded_pointers"]}` stranded pointers, peeled `z = +{p6["l1_dangling_z"]:.3f}`).
> 3. **Honest negative results:** Simple Romance/Latin alphabetic & syllabic cipher MCMC attacks score **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`** dual-gate locks despite `{p9["planted_s2_exact_pct"]:.1f}%` recovery on planted controls. A Two-Layer Compositional Encoder (`H2`) fits `{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` invariants (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`) and cuts equivocation by `-{p10["internal_equivocation_drop_pct"]:.1f}%` (`{p10["stage0_h_tok"]:.3f} -> {p10["stage4_h_tok"]:.3f}` bits/type), yet hits a **`{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical species barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×` automorphism limit) — proving why **Gate 5 (external archival key)** remains honestly **OPEN**.
>
> **Try the live Key-Tester & CLI yourself:**
> - Browser 205-page reader & live 5-gate Key-Tester sandbox: <{live_url}/reader>
> - Run any candidate lexical key against the local `0/100` Anti-Pareidolia CLI:
>   ```bash
>   python3 src/reading_truth_harness_v16.py --test-key candidate.json
>   ```
> - Full code (`MIT`), datasets (`CC BY 4.0`), and `638` frozen blind tests: <{github_url}> · Zenodo DOI: {doi_url}
>
> *{an_en["closing"]}* — Sébastien Bernard  
> Credit to **Yale University's Beinecke Rare Book and Manuscript Library** for open access to MS 408 (`2002046.pdf` is excluded from the repo; fetch directly from Yale). Happy to answer technical questions or review counter-tests!

---

## 4. `Voynich.ninja` Specialist Forum Post

**Suggested Thread Title:**  
`Open-Science Blind Computational & Forensic Study of Beinecke MS 408 (638 Frozen Tests, f.66r vs 12 Wheel-Center Ink Chronometry, Q0 = Q1 Resolution & --test-key CLI)`

**Post Body:**

> Hello everyone,
>
> I'm sharing an open-science computational and forensic investigation of **Beinecke MS 408** (`{corpus["total_content_scans"]}` surviving folios, `{corpus["clean_body_tokens"]:,}` audited clean body tokens, `{corpus["clean_starred_recipes"]}` starred recipes, `{corpus["clean_isolated_labels"]}` isolated labels) conducted as a **Human-Directed AI Research Experiment** under a strict **Two-Chamber Blindfold Firewall**:
>
> - **Chamber 1 (Phases 1–18, frozen, `{corpus["blind_tests_total"]}/{corpus["blind_tests_total"]}` automated blind unit tests, `RELEASE_SHA256_V18.txt`):** No EVA transcription, no prior Voynich literature, no external historical guesses. Deterministic local **Python 3.13** scripts (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`) on macOS, with Google **Gemini** (`Helium`, `Neon`, `Carbon`) and **OpenAI** (`Astra`, Phases 8–10) specialist & read-only verifier swarms where every claim required local code + planted positive controls.
> - **Chamber 2 (Public Attribution & 10-Point Scholarship Concordance):** Maps our blind results post-hoc against Currier, Davis, Zandbergen, Reddy/Knight, Lindemann/Bowern, Montemurro/Zanette, and historical Italian balneology/apothecary scholarship — explicitly separating **`[T1 PROVEN]`** structural laws from **`[T3 BOUNDED CANDIDATE]`** readings and honest negative findings.
>
> **Four technical results that may be directly testable by forum members:**
> 1. **`f.66r` Left-Column Key vs. 12 Zodiac Wheel-Center Month Names (Ink & Nib Chronometry):** Mahalanobis joint spectral-ink + stroke-width distance against `{p7["same_hand_control_leaves"]}` same-hand control leaves (`p95 = {p7["same_hand_p95_dm_joint"]:.2f}`) confirms **all `{p7["wheels_total_count"]}/{p7["wheels_total_count"]}` zodiac wheel-center month names are non-contemporary foreign additions** (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`, `{p7["wheels_contemporary_count"]}/{p7["wheels_total_count"]}` contemporary; `f.66r` bottom gloss `DM = {p7["f66r_bot_dm_joint"]:.2f}`; `f.116v` line 1 `DM = {p7["f116v_line1_dm_joint"]:.2f}`). In sharp contrast, **`f.66r`'s left-column key (`{p7["f66r_glyph_count"]}` glyphs) falls cleanly inside original-scribe tolerances** (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`, stroke width `{p7["f66r_left_col_stroke_px"]:.2f} px` vs body `{p7["f66r_body_stroke_px"]:.2f} px`, `{p7["f66r_in_57v_ring_pct"]:.2f}%` inventory overlap with `f.57v`'s ring, `q = {p7["f66r_in_57v_ring_q"]:.4f}`).
> 2. **`Q0 = Q1` Single-Language Resolution (Currier A/B & `k = 5` Hands):** Blind multimodal clustering recovers **`k = {p3["k_subhands"]}` quire-locked workshop hands (`W1–W5`, quire NMI `z = +{p3["quire_nmi_z"]:.2f}`, ARI `{p3["bootstrap_ari"]:.3f}`)**. After Inverse-`H2` peeling of Layer-2 wrappers, `{p3["hapax_floor_share_pct"]:.2f}%` of raw `Q0/Q1` divergence is Zipfian hapax floor, and across Acts II + IV + V pooled **`Q0 = Q1` shows exact zero Layer-1 excess divergence** (`EXCESS = {p3["acts_245_excess_jsd"]:+.5f}`, `z = {p3["acts_245_z"]:.3f}`, `q = {p3["acts_245_q"]:.4f}`; `0/447` cognate rules pass FDR). All true within-Act split sits inside Act I (`Ia` vs `Ib`, `z = +{p3["act1_ia_vs_ib_z"]:.2f}`, `q = {p3["act1_ia_vs_ib_q"]:.4f}`), aligned with a `{p3["blue_floral_fold"]:.2f}×` blue-floral wash division (`q = {p3["blue_floral_q"]:.5f}`).
> 3. **Excised 12-Page `Quire 8` (`ff.59–64`) & Two-Layer `H2` Fit:** `{p6["tests_sig_fdr"]}/{p6["tests_total"]}` hinge-excision tests pass FDR (`{p6["hinge_weighted_obs_pct"]:.1f}%` vs `{p6["hinge_weighted_null_pct"]:.1f}%` null, `z = +{p6["hinge_weighted_z"]:.2f}`; `{p6["total_q8_stranded_pointers"]}` stranded pointers on `f.58` & `f.66`, peeled `z = +{p6["l1_dangling_z"]:.3f}`). Simple alphabetic/syllabic Romance/Latin MCMC attacks yield **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`** locks despite `{p9["planted_s2_exact_pct"]:.1f}%` planted recovery, whereas Two-Layer `H2` matches `{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` invariants (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`).
> 4. **Shannon Equivocation Theorem (`{p10["rare_botanical_h_bits"]:.2f}`-Bit Botanical Barrier) & Open `--test-key` CLI:** Internal structure reduces equivocation by `-{p10["internal_equivocation_drop_pct"]:.1f}%` (`{p10["stage0_h_tok"]:.3f} -> {p10["stage4_h_tok"]:.3f}` bits/type), but rare botanical labels retain **`{p10["rare_botanical_h_bits"]:.2f}` bits** (`{p10["automorphism_barrier_ratio"]:.2f}×` species automorphism barrier, `k_min = {p10["k_min_optimal_50pct"]}` optimal cribs for 50% `< 1 bit` Act-V collapse). Consequently **Gate 5 (external archival key)** is explicitly declared **OPEN**. Any researcher can benchmark a proposed glossary locally against our pre-registered `0/{p10["fake_keys_tested"]}` fake-key harness (`ROC AUC = {p10["harness_roc_auc"]:.3f}`):
>    ```bash
>    python3 src/reading_truth_harness_v16.py --test-key candidate.json
>    ```
>
> - **Interactive Bilingual Portal & 10-Point Scholarship Concordance:** <{live_url}> (`/fr` for Canadian French)
> - **205-Page Reader & Live Key-Tester:** <{live_url}/reader> · **30-Tab Blind Observatory:** <{live_url}/observatory>
> - **15-Page Frozen Blind Paper (`FINAL_RESEARCH_PAPER_V18.pdf`):** <{live_url}/paper>
> - **Code (`MIT`), Data (`CC BY 4.0`) & Tests:** <{github_url}> · **Zenodo DOI:** {doi_url}
>
> *{an_en["closing"]}* — **Sébastien Bernard**  
> Deep respect to all Voynich researchers whose decades of careful codicology and paleography make open cross-checking possible, and grateful attribution to **Yale University's Beinecke Library** for MS 408 (`2002046`). Constructive critique and replication tests are warmly welcomed!

---

## 5. Reddit Community Posts

### 5A. `r/voynich` (`English`)

**Title:** `I ran an 18-phase blind computational & forensic study of Beinecke MS 408 (638 frozen tests, ink chronometry, 0/100 anti-pareidolia CLI) — sharing everything open-source (EN & FR-CA)`

> Hi r/voynich,
>
> I'm an independent programmer and technologist sharing an open-science computational & forensic study of **Beinecke MS 408** (using Yale Beinecke Library's public-domain facsimile, ID `2002046` — raw PDF not redistributed).
>
> Before stating a single observation, I want to be crystal clear about my stance: **{an_en["closing"]}** I have tremendous respect for the scholars and independent investigators who have studied MS 408 for decades, and I am NOT claiming a complete translation or external cipher key.
>
> To avoid pareidolia, Phases 1–18 ran inside a **zero-reference blindfold firewall** (no EVA, no prior papers, no dictionaries), executing deterministic local **Python 3.13** scripts on macOS with multi-agent **Google Gemini** (`Helium`, `Neon`, `Carbon`) + **OpenAI** (`Astra`, Phases 8–10) swarms audited by read-only verifiers, planted positive controls, and `{corpus["blind_tests_total"]}` frozen blind tests.
>
> **Highlights (including honest negative results):**
> - **Hoax ruled out (`{p5["meaningful_posterior_pct"]:.2f}%` posterior):** Strongest fit to a `~1450–1510` Northern Italian medico-astrological bathhouse & apothecary guild compendium (`G7`, `{p1["genre_jaccard_pct"]:.2f}%` Jaccard).
> - **Ink forensics:** All `{p7["wheels_total_count"]}/{p7["wheels_total_count"]}` zodiac month names test as later foreign ink (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`), while **`f.66r`'s left-column key** matches the original scribe's ink (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`) right next to the surgically excised 12-page **Quire 8** (`z = +{p6["hinge_weighted_z"]:.2f}`).
> - **Honest boundaries:** Simple phonetic attacks score **`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`** locks (vs `{p9["planted_s2_exact_pct"]:.1f}%` on planted controls). Our Two-Layer `H2` model fits `{p5["h2_invariants_within_1sigma"]}/{p5["h2_invariants_total"]}` invariants (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`) and cuts uncertainty by `-{p10["internal_equivocation_drop_pct"]:.1f}%`, yet hits a **`{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×` automorphism limit) — leaving **Gate 5 (external archival key)** honestly **OPEN**.
> - **Open `--test-key` Anti-Pareidolia Harness (`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}` fake positives, `ROC AUC = {p10["harness_roc_auc"]:.3f}`):** Try the interactive 205-page reader & Key-Tester in your browser (<{live_url}/reader>) or run `python3 src/reading_truth_harness_v16.py --test-key candidate.json`.
>
> - **Start with the 5-Minute Illustrated Story (Portal):** <{live_url}> (Français CA: <{live_url}/fr>)
> - **Code, Tests & Data (GitHub):** <{github_url}> · **Zenodo DOI:** {doi_url}
>
> Grateful to **Yale University's Beinecke Rare Book and Manuscript Library** for making MS 408 openly accessible. Constructive criticism and independent replication runs are very welcome! — *Sébastien Bernard*

---

### 5B. `r/MachineLearning` / `r/artificial` (`English`)

**Title:** `[P] Two-Chamber Blindfold Firewall for Human-Directed AI Research: 18-Phase Forensic Study of Beinecke MS 408 with 638 Frozen Unit Tests & a 0/100 Anti-Pareidolia Harness`

> Sharing a methodological open-science experiment on preventing LLM confirmation bias and pareidolia in computational humanities / statistical cryptanalysis:
>
> When applying modern multi-agent LLMs to a notorious mystery like the Voynich Manuscript (*Beinecke MS 408*, Yale Beinecke Library, ID `2002046`), the #1 failure mode is **hallucinated pattern-matching** backed by memorized internet theories.
>
> To test whether disciplined software engineering can prevent that failure mode, I directed an 18-phase **Human-Directed AI Research Experiment** with three strict guardrails:
> 1. **Zero-Reference Blindfold Firewall (Chamber 1):** Phases 1–18 received zero EVA transcriptions, zero prior Voynich literature, and zero historical dictionaries — only raw page pixels and deterministic local **Python 3.13** pipelines (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`) executed locally on macOS.
> 2. **Multi-Agent Separation of Duties:** Specialist builders and independent **read-only verifier** agents — predominantly **Google Gemini** (`Gemini Helium`, `Gemini Neon`, `Gemini Carbon`), plus exploratory cross-check audits in Phases 8–10 with **OpenAI** (`Astra`) — could never declare a finding by prose. Every result required deterministic local code, `10,000`-permutation BH FDR control, and planted positive controls (`{p9["planted_s2_exact_pct"]:.1f}%` MCMC recovery; `{p10["ot_planted_top3_pct"]:.2f}%` Optimal Transport top-3 recovery).
> 3. **Pre-Registered Anti-Pareidolia Harness (`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}` FPR, `ROC AUC = {p10["harness_roc_auc"]:.3f}`):** Before testing any candidate reading, we calibrated a 5-gate verification suite against `{p10["fake_keys_tested"]}` synthetic fake keys (`0` false positives) and froze all `{corpus["blind_tests_total"]}` Chamber-1 unit tests (`RELEASE_SHA256_V18.txt`).
>
> **Outcome:** The pipeline ruled out a random hoax (`{p5["meaningful_posterior_pct"]:.2f}%` posterior), isolated `k = {p3["k_subhands"]}` workshop hands (`z = +{p3["quire_nmi_z"]:.2f}`), proved `12/12` zodiac wheel month names are later foreign ink (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`) while `f.66r` left column is original ink (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`), fit a Two-Layer `H2` compositional encoder (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`, `12/12` within `1σ`), AND honestly rejected simple phonetic ciphers (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`) while proving a **`{p10["rare_botanical_h_bits"]:.2f}`-bit botanical species automorphism barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×`) that keeps external key recovery (Gate 5) **OPEN**.
>
> *{an_en["closing"]}* — **Sébastien Bernard**
>
> - **Interactive Bilingual Portal & Methodology Disclosure:** <{live_url}>
> - **Open-Source Repo (`MIT` / `CC BY 4.0`) & CLI Harness:** <{github_url}> · **Zenodo DOI:** {doi_url}

---

### 5C. `r/Quebec` (`Français canadien — fr-CA`)

**Titre :** `J'ai mené une enquête informatique à l'aveugle en 18 phases sur le manuscrit de Voynich (Beinecke MS 408) et tout publié gratuitement en français québécois/canadien et en anglais`

> Salut r/Quebec!
>
> Je partage un projet indépendant de science ouverte que j'ai conçu et dirigé de chez moi au Canada sur l'un des livres les plus mystérieux du Moyen Âge : le **manuscrit de Voynich** (*Beinecke MS 408*, gracieuseté de la **Beinecke Rare Book and Manuscript Library, Yale University**, fac-similé numérique `2002046`).
>
> Avant toute chose, zéro exagération : **« {an_fr["closing"]} »** Je ne suis ni cryptographe ni historien de profession — je suis programmeur, entrepreneur et passionné de technologie, et je ne prétends absolument pas avoir trouvé la traduction complète du manuscrit.
>
> Pour éviter de voir des motifs imaginaires (paréidolie), j'ai monté une **expérience de recherche IA dirigée par un humain** avec une règle stricte : **aucune opinion d'IA n'est jamais acceptée sur parole.** Les 18 phases scientifiques ont roulé **à l'aveugle** (sans livres ni transcriptions existantes) en **Python 3.13** open source directement sur mon Mac (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), avec des essaims multi-agents propulsés surtout par **Google Gemini** (`Gemini Helium`, `Gemini Neon`, `Gemini Carbon`) et quelques audits croisés exploratoires (phases 8 à 10) avec **OpenAI** (`Astra`), le tout verrouillé par `{corpus["blind_tests_total"]}` tests unitaires aveugles gelés et un bouclier anti-paréidolie qui n'admet **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}`** fausses clés (`ROC AUC = {_fr_num(p10["harness_roc_auc"], 3)}`).
>
> **Ce que les données montrent — et où ça bloque honnêtement :**
> - Ce n'est pas un canular aléatoire (`{_fr_num(p5["meaningful_posterior_pct"])}` % sur `1 000` jumeaux numériques) : la structure colle à un manuel médico-astrologique, balnéologique et apothicaire du nord de l'Italie (`~1450–1510`).
> - La chronométrie spectrale des encres montre que les `12` noms de mois des roues zodiacales ont été ajoutés plus tard avec une encre étrangère (`DM = {_fr_num(p7["wheels_pooled_dm_joint"])}`), tandis que la colonne clé du folio `f.66r` est bel et bien de l'encre d'origine (`DM = {_fr_num(p7["f66r_left_col_dm_joint"])}`), juste à côté d'un cahier de 12 pages (**Quire 8**) retiré chirurgicalement (`z = +{_fr_num(p6["hinge_weighted_z"])}`).
> - Les déchiffrements phonétiques simples échouent (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`). Un modèle compositionnel à deux couches (`H2`, `RMS-z = {_fr_num(p5["h2_rms_z_pooled"], 4)}`) réduit l'incertitude de `-{_fr_num(p10["internal_equivocation_drop_pct"], 1)}` %, mais frappe une **barrière botanique mathématique de `{_fr_num(p10["rare_botanical_h_bits"])}` bits** (`{_fr_num(p10["automorphism_barrier_ratio"])}×`) — donc la clé externe d'archive (porte 5) reste honnêtement **ouverte**.
>
> Toute l'édition publique est gratuite et disponible en vrai français canadien (commencez par l'histoire illustrée en 5 minutes!) :
> - **Portail interactif en français (CA) :** <{live_url}/fr>
> - **Histoire illustrée en 5 minutes (PDF) :** <{live_url}/histoire>
> - **Lecteur de 205 pages et testeur de clés :** <{live_url}/reader>
> - **Code open source (`MIT`) et données (`CC BY 4.0`) :** <{github_url}> · **DOI Zenodo :** {doi_url}
>
> Merci à la Bibliothèque Beinecke de l'Université Yale de rendre *Beinecke MS 408* accessible à tous. Vos critiques constructives et vos tests indépendants sont les bienvenus! — *Sébastien Bernard*

---

## 6. LinkedIn / X / Bluesky Launch Threads (`EN` & `FR-CA`) — Paired with `og-preview.jpg`

> **Visual Attachment:** Attach **`publish_kit/cloudflare_pages/og-preview.jpg`** (`1200×630` *Beinecke MS 408* museum triptych card) on LinkedIn and on Post 1 of X / Bluesky threads (or verify the automatic Open Graph preview when pasting `{live_url}` / `{live_url}/fr`).

### 6A. LinkedIn Launch Post (`English`) — Pair with `og-preview.jpg`

> For years, the 600-year-old **Voynich Manuscript** (*Beinecke MS 408*, Beinecke Rare Book and Manuscript Library, Yale University) has fascinated scientists, cryptographers, and curious minds alike.
>
> Recently, I turned that curiosity into an open **Human-Directed AI Research Experiment**: an 18-phase blind computational & forensic investigation run locally on my macOS workstation in deterministic open-source **Python 3.13** (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), coordinating multi-agent **Google Gemini** (`Helium`, `Neon`, `Carbon`) and **OpenAI** (`Astra`, Phases 8–10) specialist and read-only verifier swarms under one non-negotiable rule: **no AI opinion or intuition is ever accepted on faith.**
>
> Every single Chamber-1 proof (`{corpus["blind_tests_total"]}/{corpus["blind_tests_total"]}` frozen blind unit tests) ran with zero prior Voynich books or transcriptions and had to pass planted controls plus our **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}` fake-key Anti-Pareidolia Harness** (`ROC AUC = {p10["harness_roc_auc"]:.3f}`).
>
> **What the numbers show — and where math draws an honest stop sign:**
> - Not a hoax (`{p5["meaningful_posterior_pct"]:.2f}%` posterior across `1,000` Digital Twins): fits a `~1450–1510` Northern Italian medico-astrological bathhouse & apothecary guild compendium (`{p1["genre_jaccard_pct"]:.2f}%` Jaccard).
> - Spectral-ink chronometry proves all `12/12` zodiac month names are later foreign additions (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`), while `f.66r`'s left-column key is in the **original scribe's ink** (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`) beside the surgically excised 12-page **Quire 8** (`z = +{p6["hinge_weighted_z"]:.2f}`).
> - Simple phonetic ciphers fail (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`). A Two-Layer Compositional Encoder (`H2`, `RMS-z = {p5["h2_rms_z_pooled"]:.4f}`, `12/12` invariants within `1σ`) cuts uncertainty by `-{p10["internal_equivocation_drop_pct"]:.1f}%`, yet proves a **`{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical barrier** (`{p10["automorphism_barrier_ratio"]:.2f}×`) keeping external key recovery (Gate 5) honestly **OPEN**.
>
> **"{an_en["closing"]}"** — *Sébastien Bernard*
>
> Start with the 5-minute illustrated story (bilingual `EN` & `FR-CA`), test your own candidate key in `/reader`, or run the open-source Python suite yourself:
> - Interactive Bilingual Portal (`EN` | `FR-CA`): {live_url}
> - Version française (CA): {live_url}/fr
> - Open-Source Code (`MIT`) & Data (`CC BY 4.0`): {github_url}
> - Permanent Archival DOI (Zenodo): {doi_url}
>
> Grateful institutional attribution to **Yale University's Beinecke Rare Book and Manuscript Library** for placing *Beinecke MS 408* (ID `2002046`) in open online access.

### 6B. LinkedIn Launch Post (`Français canadien — fr-CA`) — Pair with `og-preview.jpg`

> Depuis des années, le **manuscrit de Voynich** (*Beinecke MS 408*, Beinecke Rare Book and Manuscript Library, Université Yale) fascine autant les chercheurs que les esprits curieux.
>
> J'ai transformé cette curiosité en **expérience de recherche IA dirigée par un humain** : 18 phases d'enquête informatique et forensique menées **à l'aveugle** directement sur mon poste macOS en **Python 3.13** open source (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), avec des essaims multi-agents **Google Gemini** (`Helium`, `Neon`, `Carbon`) et **OpenAI** (`Astra`, phases 8 à 10) soumis à une règle absolue : **aucune intuition d'IA n'est jamais acceptée sur parole.**
>
> Résultat : `{corpus["blind_tests_total"]}` tests unitaires aveugles gelés, témoins positifs implantés et bouclier anti-paréidolie à **`{p10["fake_false_positives"]}/{p10["fake_keys_tested"]}` fausses clés admises** (`ROC AUC = {_fr_num(p10["harness_roc_auc"], 3)}`).
>
> **Ce qui tient la route — et ce qui demeure honnêtement ouvert :**
> - Ce n'est pas un canular (`{_fr_num(p5["meaningful_posterior_pct"])}` %) : profil d'un compendium médico-astrologique, balnéologique et apothicaire cisalpin (`~1450–1510`, Jaccard `{_fr_num(p1["genre_jaccard_pct"])}` %).
> - Les `12/12` noms de mois des roues zodiacales sont des ajouts ultérieurs (`DM = {_fr_num(p7["wheels_pooled_dm_joint"])}`), tandis que la colonne clé de `f.66r` est de l'encre d'origine (`DM = {_fr_num(p7["f66r_left_col_dm_joint"])}`), voisine du cahier-clé de 12 pages (**Quire 8**) retiré chirurgicalement (`z = +{_fr_num(p6["hinge_weighted_z"])}`).
> - Échec des chiffres phonétiques simples (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`) ; modèle compositionnel à deux couches (`H2`, `RMS-z = {_fr_num(p5["h2_rms_z_pooled"], 4)}`) réduisant l'incertitude de `-{_fr_num(p10["internal_equivocation_drop_pct"], 1)}` %, mais **barrière botanique mathématique de `{_fr_num(p10["rare_botanical_h_bits"])}` bits** (`{_fr_num(p10["automorphism_barrier_ratio"])}×`) laissant la porte 5 (clé externe d'archive) honnêtement **ouverte**.
>
> **« {an_fr["closing"]} »** — *Sébastien Bernard*
>
> Découvrez l'histoire illustrée en 5 minutes en français canadien :
> - Portail interactif (`FR-CA`) : {live_url}/fr
> - Histoire en 5 min (`PDF`) : {live_url}/histoire
> - Code open source (`MIT`) et données (`CC BY 4.0`) : {github_url} · DOI Zenodo : {doi_url}
>
> Merci à la Bibliothèque Beinecke de l'Université Yale pour le libre accès à *Beinecke MS 408* (`2002046`).

### 6C. X / Bluesky Thread (`English` — 6 Concise Posts, Attach `og-preview.jpg` to Post 1)

1. **1/6 [Attach `og-preview.jpg`]:** We just published an open-science 18-phase blind computational & forensic study of the Voynich Manuscript (*Beinecke MS 408*, Yale Beinecke Library) — bilingual `EN` & `FR-CA`, `{corpus["blind_tests_total"]}` frozen blind tests, and a `0/{p10["fake_keys_tested"]}` Anti-Pareidolia CLI. "{an_en["closing"]}" {live_url}
2. **2/6:** How it ran: a Human-Directed AI Research Experiment by Sébastien Bernard. Deterministic local Python 3.13 on macOS (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`) + Google Gemini (`Helium`/`Neon`/`Carbon`) & OpenAI (`Astra`, Phases 8–10) swarms. Rule #1: zero AI claims accepted on faith.
3. **3/6:** Hoax falsified (`{p5["meaningful_posterior_pct"]:.2f}%` posterior across `1,000` twins). Drawings came first (`p = {p2["drawing_first_p"]:.2e}`), text ran strictly LTR, washes came last (`p = {p2["paint_wash_last_p"]:.2e}`). Strongest match: `~1450–1510` Northern Italian medico-astrological bathhouse & apothecary compendium (`G7`, `{p1["genre_jaccard_pct"]:.2f}%`).
4. **4/6:** Ink & nib forensics: all `12/12` zodiac wheel month names are later foreign ink (`DM = {p7["wheels_pooled_dm_joint"]:.2f}`). Meanwhile `f.66r`'s left-column key is original scribe ink (`DM = {p7["f66r_left_col_dm_joint"]:.2f}`) right beside the surgically excised 12-page Quire 8 (`z = +{p6["hinge_weighted_z"]:.2f}`, `{p6["total_q8_stranded_pointers"]}` stranded pointers).
5. **5/6:** Honest limits matter most: simple phonetic ciphers fail (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}` vs `{p9["planted_s2_exact_pct"]:.1f}%` planted control). Two-Layer `H2` matches `12/12` invariants (`RMS-z = {p5["h2_rms_z_pooled"]:.4f}`) and drops uncertainty `-{p10["internal_equivocation_drop_pct"]:.1f}%`, yet hits a `{p10["rare_botanical_h_bits"]:.2f}`-bit rare botanical barrier (`{p10["automorphism_barrier_ratio"]:.2f}×`). Gate 5 stays OPEN.
6. **6/6:** Try the 5-min illustrated story ({live_url}/story), the 205-page reader & live Key-Tester ({live_url}/reader), or test any glossary locally with `0/100` fake positives (`ROC AUC = {p10["harness_roc_auc"]:.3f}`): {github_url} · DOI: {doi_url} · Credit: Yale Beinecke Library (`MS 408`, `2002046`).

### 6D. X / Bluesky Thread (`Français canadien — fr-CA` — 6 Posts, Joindre `og-preview.jpg` au Post 1)

1. **1/6 [Joindre `og-preview.jpg`] :** Publication en libre accès d'une enquête informatique à l'aveugle en 18 phases sur le manuscrit de Voynich (*Beinecke MS 408*, Université Yale) — édition bilingue `FR-CA` et `EN`, `{corpus["blind_tests_total"]}` tests aveugles gelés et bouclier anti-paréidolie `0/{p10["fake_keys_tested"]}`. « {an_fr["closing"]} » {live_url}/fr
2. **2/6 :** Expérience de recherche IA dirigée par un humain (Sébastien Bernard) : calculs déterministes locaux sur macOS en Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`) + essaims Google Gemini (`Helium`/`Neon`/`Carbon`) et OpenAI (`Astra`, phases 8–10). Aucune intuition d'IA acceptée sur parole.
3. **3/6 :** Canular réfuté (`{_fr_num(p5["meaningful_posterior_pct"])}` % sur `1 000` jumeaux). Dessins d'abord (`p = {p2["drawing_first_p"]:.2e}`), texte de gauche à droite, lavis à la fin (`p = {p2["paint_wash_last_p"]:.2e}`). Profil : manuel médico-astrologique, balnéologique et apothicaire cisalpin (`~1450–1510`, `{_fr_num(p1["genre_jaccard_pct"])}` %).
4. **4/6 :** Forensique des encres : les `12/12` noms de mois zodiacaux sont des ajouts ultérieurs (`DM = {_fr_num(p7["wheels_pooled_dm_joint"])}`), alors que la colonne clé de `f.66r` est de l'encre d'origine (`DM = {_fr_num(p7["f66r_left_col_dm_joint"])}`), juste à côté du cahier-clé de 12 pages Quire 8 excisé (`z = +{_fr_num(p6["hinge_weighted_z"])}`).
5. **5/6 :** Limites assumées : les chiffres phonétiques simples échouent (`{p9["real_dual_gate_locks"]}/{p9["real_attacks_tested"]}`). L'encodeur à deux couches `H2` (`RMS-z = {_fr_num(p5["h2_rms_z_pooled"], 4)}`) coupe l'incertitude de `-{_fr_num(p10["internal_equivocation_drop_pct"], 1)}` %, mais démontre une barrière botanique de `{_fr_num(p10["rare_botanical_h_bits"])}` bits (`{_fr_num(p10["automorphism_barrier_ratio"])}×`). Porte 5 : OUVERTE.
6. **6/6 :** Lisez l'histoire illustrée en 5 min ({live_url}/histoire), explorez les 205 pages ({live_url}/reader) ou testez vos propres clés (`0/100` faux positifs, `ROC AUC = {_fr_num(p10["harness_roc_auc"], 3)}`) : {github_url} · DOI : {doi_url} · Crédit : Bibliothèque Beinecke, Université Yale (`MS 408`).

---

## 7. Exact Launch-Day Posting Checklist

Execute strictly in order so every link, DOI badge, and PDF download is live before public traffic arrives:

- [ ] **T-30 min — Final Local Dry-Run & Verification:**
  - Run `./scripts/publish_all.sh --dry-run` (verifies `RELEASE_SHA256_V18.txt` `23/23 OK`, `V20` `12/12 OK`, `V21` OK, full unit test suite PASS, spotless `publish_kit/github_export/` single-commit `main` `< 35 MiB`, and `publish_kit/cloudflare_pages/` `< 25 MiB`).
- [ ] **T-20 min — Stage A Live Publish (GitHub + Cloudflare Pages):**
  - Run `./scripts/publish_all.sh --stage-a`.
  - Complete the **1 quick browser click** printed at the end of Stage A:
    1. Open `https://zenodo.org/account/settings/github/` and toggle **ON** for `voynich-blind-study`.
- [ ] **T-10 min — Stage B Release `v1.0.0` + `$0` Viral-Proof Heavy PDF Offload:**
  - Run `./scripts/publish_all.sh --stage-b` (uploads `MANUSCRIPT_MONOGRAPH.pdf`, `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip`, all 4 bilingual PDFs, `FINAL_RESEARCH_PAPER_V18.pdf`, and `PUBLIC_RELEASE_SHA256_V21.txt`, then redeploys Cloudflare Pages with `--releases-base-url`).
- [ ] **T-5 min — Stamp Permanent Zenodo DOI:**
  - Wait ~1–2 minutes for Zenodo to mint `10.5281/zenodo.<ID>`, then run:
    `./scripts/publish_all.sh --set-doi 10.5281/zenodo.<ID>`
  - Smoke-test live URLs in an incognito browser: `{live_url}`, `{live_url}/fr`, `{live_url}/story`, `{live_url}/histoire`, `{live_url}/reader`, `{live_url}/monograph`, and `#contact-archive` (confirm Contact & Open Archive card renders cleanly in EN & FR-CA!).
  - Replace `[ZENODO-DOI-URL]` in your copied posts with `https://doi.org/10.5281/zenodo.<ID>`.
- [ ] **T+0 — Respectful Courtesy Note to Yale Beinecke Library:**
  - Send the short thank-you note in `PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md` (Section 4A) to `beinecke.library@yale.edu`.
- [ ] **T+15 min — Specialist Peer Review (`Voynich.ninja`):**
  - Publish Section 4 on `Voynich.ninja` inviting independent scrutiny of `f.66r` ink chronometry, `Q0 = Q1`, and `--test-key` replications.
- [ ] **T+45 min — Technical Launch (`Show HN`):**
  - Submit `{live_url}` with the Section 3 title and immediately post the Section 3 technical context comment.
- [ ] **T+90 min — Reddit Communities (Staggered):**
  - Post Section 5A (`r/voynich`), Section 5B (`r/MachineLearning` or `r/artificial`), and Section 5C (`r/Quebec` in natural `fr-CA`).
- [ ] **T+120 min — LinkedIn, X & Bluesky (`EN` & `FR-CA`):**
  - Publish Section 6A/6B on LinkedIn and Section 6C/6D threads on X & Bluesky paired with **`publish_kit/cloudflare_pages/og-preview.jpg`**.
- [ ] **Post-Launch Follow-Up:**
  - Respond to direct correspondence at `{CONTACT_EMAIL}`, log any independently reproduced or falsified candidate keys submitted via `--test-key`, and keep Chamber 1 (`RELEASE_SHA256_V18.txt`) permanently frozen.
"""



# ---------------------------------------------------------------------------
# 2. Cloudflare Pages Static Assets (og-preview.jpg, index.html, etc.)
# ---------------------------------------------------------------------------


def build_og_preview_jpg(out_path: Path, sc: dict[str, Any]) -> tuple[int, int, int]:
    """Generate a museum-grade 1200x630 RGB JPEG Open Graph preview card (< 300 KB)."""
    W, H = 1200, 630
    vm = sc["verified_metrics"]
    corpus = vm["corpus"]
    p5 = vm["pillar_5_hoax_vs_h2"]
    p10 = vm["pillar_10_gold_standard"]

    # Rich deep archival navy gradient background
    img = Image.new("RGB", (W, H), (14, 30, 52))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        r = int(13 + 12 * t)
        g = int(27 + 17 * t)
        b = int(48 + 20 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Subtle outer double gold museum frame
    gold = (218, 173, 94)
    gold_dim = (138, 108, 58)
    cream = (249, 243, 230)
    cream_soft = (216, 206, 186)
    draw.rectangle([16, 16, W - 17, H - 17], outline=gold, width=2)
    draw.rectangle([24, 24, W - 25, H - 25], outline=gold_dim, width=1)

    # Fonts (macOS system Georgia & Helvetica Neue Bold / Medium)
    serif_bold = (
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    )
    serif_italic = (
        "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
    )
    sans_bold = (
        ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
        ("/System/Library/Fonts/Helvetica.ttc", 1),
        ("/System/Library/Fonts/Avenir Next.ttc", 0),
    )
    sans_med = (
        ("/System/Library/Fonts/HelveticaNeue.ttc", 10),
        ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
        "/System/Library/Fonts/Helvetica.ttc",
    )

    f_kicker = _load_font(sans_bold, 15)
    f_title = _load_font(serif_bold, 50)
    f_subtitle = _load_font(serif_italic, 20)
    f_chip_val = _load_font(sans_bold, 22)
    f_chip_lbl = _load_font(sans_bold, 12)
    f_credit_b = _load_font(sans_bold, 19)
    f_credit_s = _load_font(sans_med, 15)
    f_cap = _load_font(sans_bold, 12)

    # Left editorial panel (x = 54 .. 676; guaranteed >= 26px clean gutter before cards at x = 702)
    lx = 54
    max_left_x = 676

    def _draw_left_text(pos: tuple[int, int], text: str, font: Any, fill: tuple[int, int, int]) -> None:
        bb = draw.textbbox(pos, text, font=font)
        if bb[2] > max_left_x:
            raise AssertionError(f"OG left-column text overflows gutter ({bb[2]} > {max_left_x}): {text!r}")
        draw.text(pos, text, font=font, fill=fill)

    # Top kicker pill
    pill_text = "BEINECKE MS 408  ·  EN | FR-CA  ·  OPEN SCIENCE"
    pb = draw.textbbox((0, 0), pill_text, font=f_kicker)
    pw = (pb[2] - pb[0]) + 30
    draw.rounded_rectangle([lx, 48, lx + pw, 80], radius=16, fill=(28, 52, 84), outline=gold, width=1)
    _draw_left_text((lx + 15, 55), pill_text, font=f_kicker, fill=(242, 206, 132))

    # Main Title (2 crisp lines)
    _draw_left_text((lx, 102), "Unmasking the", font=f_title, fill=cream)
    _draw_left_text((lx, 158), "Voynich Manuscript", font=f_title, fill=(244, 211, 144))

    # Gold accent rule
    draw.rectangle([lx, 226, lx + 230, 230], fill=gold)

    # Subtitle (2 crisp lines, strictly inside gutter)
    _draw_left_text((lx, 246), "18-Phase Blind Computational & Forensic Investigation", font=f_subtitle, fill=cream)
    _draw_left_text((lx, 276), "Bilingual Public Edition  ·  Édition bilingue (EN / FR-CA)", font=f_subtitle, fill=cream_soft)

    # 3 KPI metric cards
    chips = [
        (f"{corpus['total_content_scans']} / {corpus['clean_starred_recipes']}", "FOLIOS & RECIPES"),
        (f"RMS-z {p5['h2_rms_z_pooled']:.3f}", "H2 TWO-LAYER FIT"),
        (f"0 / {p10['fake_keys_tested']}", "FAKE KEYS PASSED"),
    ]
    chip_w = 198
    chip_gap = 14
    chip_y = 330
    chip_h = 80
    for idx, (val, lbl) in enumerate(chips):
        cx = lx + idx * (chip_w + chip_gap)
        draw.rounded_rectangle(
            [cx, chip_y, cx + chip_w, chip_y + chip_h],
            radius=10,
            fill=(22, 43, 73),
            outline=(158, 128, 76),
            width=1,
        )
        _draw_left_text((cx + 15, chip_y + 13), val, font=f_chip_val, fill=(244, 211, 144))
        _draw_left_text((cx + 15, chip_y + 49), lbl, font=f_chip_lbl, fill=cream_soft)

    # Bottom attribution box
    draw.line([(lx, 444), (674, 444)], fill=gold_dim, width=1)
    _draw_left_text((lx, 462), "Directed by Sébastien Bernard", font=f_credit_b, fill=cream)
    _draw_left_text(
        (lx, 492),
        "Human-Directed AI Research · Local Python 3.13 + 692+ Verified Tests",
        font=f_credit_s,
        fill=(224, 198, 148),
    )
    _draw_left_text(
        (lx, 526),
        "Source Facsimile: Beinecke MS 408 (ID 2002046)",
        font=f_credit_s,
        fill=cream_soft,
    )
    _draw_left_text(
        (lx, 549),
        "Beinecke Rare Book and Manuscript Library, Yale University",
        font=f_credit_s,
        fill=cream_soft,
    )

    # Right Museum Folio Triptych (x = 702 .. 1152)
    def _place_folio_card(
        src_rel: str,
        box: tuple[int, int, int, int],
        caption: str,
    ) -> None:
        x0, y0, x1, y1 = box
        # Outer archival mat + gold border
        draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(245, 237, 220), outline=gold, width=2)
        pad = 7
        cap_h = 22
        iw = (x1 - x0) - 2 * pad
        ih = (y1 - y0) - 2 * pad - cap_h
        with Image.open(REPO_ROOT / src_rel) as src_im:
            src_rgb = src_im.convert("RGB")
            fitted = ImageOps.fit(src_rgb, (iw, ih), method=Image.Resampling.LANCZOS)
            img.paste(fitted, (x0 + pad, y0 + pad))
        draw.text((x0 + pad + 2, y1 - cap_h - 1), caption, font=f_cap, fill=(22, 43, 73))

    # Top row: S100 (portrait 242x320) + S159 (square-ish 320x293)
    _place_folio_card("atlas/assets/thumbs/S100.jpg", (702, 50, 898, 332), "f.50r · Herbal Folio")
    _place_folio_card("atlas/assets/thumbs/S159.jpg", (914, 50, 1152, 332), "f.85v–86r · Nine Rosettes")
    # Bottom row: S163 (panoramic 320x133 -> exact aspect match! Folio 88v-89r spread per data/manifest.json)
    _place_folio_card("atlas/assets/thumbs/S163.jpg", (702, 348, 1152, 578), "f.88v–89r · Apothecary Jars & Botanical Roots")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(f".{out_path.name}.tmp.{os.getpid()}")
    try:
        for q in (88, 84, 78):
            img.save(tmp, format="JPEG", quality=q, optimize=True, progressive=True)
            if tmp.stat().st_size < OG_MAX_BYTES:
                break
        os.replace(tmp, out_path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)

    sz = out_path.stat().st_size
    if sz >= OG_MAX_BYTES:
        raise RuntimeError(f"og-preview.jpg too large: {sz} bytes (>= {OG_MAX_BYTES})")
    return W, H, sz


def build_cf_root_index_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Unmasking the Voynich Manuscript (Beinecke MS 408) — Bilingual Public Edition (EN / FR-CA)</title>
  <meta name="description" content="An 18-phase blind computational &amp; forensic investigation of the Voynich Manuscript (Beinecke MS 408, Yale Beinecke Library) directed by Sébastien Bernard — local Python 3.13 + multi-agent AI swarms, 692+ verified tests, Bilingual EN &amp; Français (CA)." />

  <!-- Open Graph / Social Sharing Metadata -->
  <meta property="og:type" content="website" />
  <meta property="og:title" content="Unmasking the Voynich Manuscript (Beinecke MS 408) — EN | FR-CA" />
  <meta property="og:description" content="18-phase blind computational &amp; forensic investigation directed by Sébastien Bernard (local Python 3.13 + Gemini/OpenAI swarms, 692+ verified tests). 205 folios, 324 recipes, 0/100 fake keys. Source: Yale Beinecke Library." />
  <meta property="og:image" content="og-preview.jpg" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="Unmasking the Voynich Manuscript (Beinecke MS 408) — Bilingual Public Edition featuring Beinecke MS 408 folio artwork" />

  <!-- Twitter / X Large Card -->
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="Unmasking the Voynich Manuscript (Beinecke MS 408) — EN | FR-CA" />
  <meta name="twitter:description" content="18-phase blind computational &amp; forensic investigation directed by Sébastien Bernard. Bilingual EN &amp; Français (CA) edition + 205-page reader." />
  <meta name="twitter:image" content="og-preview.jpg" />

  <!-- Instant Redirect Fallback for Non-JS Agents -->
  <meta http-equiv="refresh" content="1; url=public_edition/index.html" />
  <script>
    (function () {{
      var h = window.location.hash || "";
      var q = window.location.search || "";
      if (!h && /(?:^|[?&])lang=fr(?:&|$)/i.test(q)) {{
        h = "#lang=fr";
      }}
      window.location.replace("public_edition/index.html" + h);
    }})();
  </script>
  <style>
    :root {{
      --bg: #f5efe2;
      --surface: #fffdf8;
      --navy: #0e1e34;
      --navy-mid: #162b49;
      --gold: #9d6718;
      --gold-bright: #e0b05c;
      --ink: #1a202c;
      --soft: #434c5c;
      --border: #d8ccb5;
      --serif: Georgia, "Palatino Linotype", Palatino, serif;
      --sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
      background: linear-gradient(155deg, #fbf6ea 0%, #efe3ca 100%);
      color: var(--ink);
      font-family: var(--serif);
    }}
    .card {{
      max-width: 780px;
      width: 100%;
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-top: 4px solid var(--gold);
      border-radius: 12px;
      box-shadow: 0 12px 36px rgba(14, 30, 52, 0.12);
      padding: 28px 30px;
    }}
    .kicker {{
      font-family: var(--sans);
      font-size: 0.76rem;
      font-weight: 800;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--gold);
      margin-bottom: 8px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 1.75rem;
      line-height: 1.2;
      color: var(--navy);
    }}
    p {{
      margin: 0 0 16px;
      color: var(--soft);
      line-height: 1.55;
    }}
    .preview {{
      width: 100%;
      height: auto;
      border-radius: 8px;
      border: 1px solid var(--border);
      margin-bottom: 18px;
      display: block;
    }}
    .btn-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 18px;
    }}
    .btn {{
      display: inline-block;
      font-family: var(--sans);
      font-weight: 800;
      font-size: 0.94rem;
      text-decoration: none;
      padding: 11px 20px;
      border-radius: 8px;
      transition: transform 0.12s, background 0.12s;
    }}
    .btn-primary {{
      background: var(--navy);
      color: #fdf5e4;
      border: 1.5px solid var(--navy);
    }}
    .btn-primary:hover {{ background: var(--navy-mid); }}
    .btn-gold {{
      background: var(--gold-bright);
      color: var(--navy);
      border: 1.5px solid var(--gold);
    }}
    .btn-gold:hover {{ background: #e8be74; }}
    .quick-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      font-family: var(--sans);
      font-size: 0.84rem;
    }}
    .quick-links a {{
      color: var(--navy-mid);
      font-weight: 700;
      text-decoration: none;
    }}
    .quick-links a:hover {{ text-decoration: underline; }}
    .credit {{
      margin-top: 14px;
      font-family: var(--sans);
      font-size: 0.78rem;
      color: #5d6674;
    }}
  </style>
</head>
<body>
  <main class="card">
    <div class="kicker">Beinecke MS 408 · Bilingual Public Edition · EN | FR-CA</div>
    <h1>Unmasking the Voynich Manuscript</h1>
    <p>Redirecting you to the Interactive Bilingual Public Portal — choose your preferred language immediately below if your browser does not redirect automatically.</p>
    <img class="preview" src="og-preview.jpg" width="1200" height="630" alt="Unmasking the Voynich Manuscript (Beinecke MS 408) — EN | FR-CA" />
    <div class="btn-row">
      <a class="btn btn-primary" href="public_edition/index.html">Enter Portal — English</a>
      <a class="btn btn-gold" href="public_edition/index.html#lang=fr">Accéder au portail — Français (CA)</a>
    </div>
    <nav class="quick-links" aria-label="Direct resources">
      <a href="VOYNICH_QUICK_STORY_EN.pdf">5-Min Quick Story (EN PDF)</a>
      <a href="VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf">Histoire en 5 min (FR-CA PDF)</a>
      <a href="atlas/translations.html">205-Page Interactive Reader</a>
      <a href="atlas/index.html">30-Tab Blind Observatory</a>
      <a href="monograph-download.html">57-Page Monograph Archive</a>
    </nav>
    <div class="credit">
      Directed by <strong>Sébastien Bernard</strong> · Human-Directed AI Research Experiment (Local Python 3.13 + Multi-Agent AI Swarms) ·
      Source Facsimile: <a href="{YALE_URL}">Beinecke Rare Book and Manuscript Library, Yale University</a> (<em>Beinecke MS 408</em>, ID <code>2002046</code>).
    </div>
  </main>
</body>
</html>
"""


def build_cf_redirects() -> str:
    return """# Cloudflare Pages clean bilingual & research shortcut URLs
/fr /public_edition/index.html#lang=fr 302
/en /public_edition/index.html 302
/reader /atlas/translations.html 302
/observatory /atlas/index.html 302
/report /VOYNICH_FINAL_HUMAN_REPORT.pdf 302
/rapport /VOYNICH_RAPPORT_FINAL_FR_CA.pdf 302
/story /VOYNICH_QUICK_STORY_EN.pdf 302
/histoire /VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf 302
/paper /FINAL_RESEARCH_PAPER_V18.pdf 302
/monograph /monograph-download.html 302
/MANUSCRIPT_MONOGRAPH.pdf /monograph-download.html 302
/monograph/MANUSCRIPT_MONOGRAPH.html /monograph-download.html 302
"""


def build_cf_headers() -> str:
    return """# Cloudflare Pages HTTP security & static asset caching headers
/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: SAMEORIGIN
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()

/*.pdf
  Content-Disposition: inline
  Cache-Control: public, max-age=86400

/atlas/assets/*
  Cache-Control: public, max-age=604800

/public_edition/plates/*
  Cache-Control: public, max-age=604800

/og-preview.jpg
  Cache-Control: public, max-age=86400
"""


def build_cf_robots_txt() -> str:
    return """User-agent: *
Allow: /
"""


def build_monograph_download_html(
    pdf_sizes: dict[str, int],
    mono_size: int,
    mono_sha256: str,
    zip_v20_size: int,
    releases_base_url: str | None = None,
    zenodo_doi: str | None = None,
) -> str:
    report_en_href = (
        f"{releases_base_url}VOYNICH_FINAL_HUMAN_REPORT.pdf"
        if releases_base_url
        else "VOYNICH_FINAL_HUMAN_REPORT.pdf"
    )
    report_fr_href = (
        f"{releases_base_url}VOYNICH_RAPPORT_FINAL_FR_CA.pdf"
        if releases_base_url
        else "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"
    )
    monograph_href = (
        f"{releases_base_url}MANUSCRIPT_MONOGRAPH.pdf"
        if releases_base_url
        else GITHUB_RELEASES_TAG_URL
    )
    zip_href = (
        f"{releases_base_url}VOYNICH_BILINGUAL_SHARE_PACK_V20.zip"
        if releases_base_url
        else GITHUB_RELEASES_TAG_URL
    )
    zenodo_btn_html = (
        f'<a class="btn btn-emerald" href="https://doi.org/{html.escape(zenodo_doi)}" target="_blank" rel="noopener">'
        f'Zenodo Archival DOI: {html.escape(zenodo_doi)}</a>'
        if zenodo_doi
        else '<a class="btn" href="https://zenodo.org/" target="_blank" rel="noopener">Zenodo Archival Deposit (CERN)</a>'
    )
    zenodo_badge_bar = (
        f'<div class="sha-bar" style="margin-top:10px;">'
        f'<strong>Permanent Zenodo Archival DOI / DOI archivistique permanent :</strong> '
        f'<a href="https://doi.org/{html.escape(zenodo_doi)}" target="_blank" rel="noopener">'
        f'<code>https://doi.org/{html.escape(zenodo_doi)}</code></a></div>'
        if zenodo_doi
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>57-Page Blind Monograph Archive — Unmasking the Voynich Manuscript (Beinecke MS 408)</title>
  <meta name="description" content="Archival download guide for the 74 MB 57-page Chamber-1 Blind Scientific Monograph (MANUSCRIPT_MONOGRAPH.pdf), plus direct web access to all 5 online PDFs and the 205-page interactive reader." />
  <style>
    :root {{
      --bg: #f5efe2;
      --surface: #fffdf8;
      --surface-alt: #f9f4e8;
      --navy: #0e1e34;
      --navy-mid: #162b49;
      --gold: #9d6718;
      --gold-bright: #e0b05c;
      --emerald: #19684c;
      --emerald-bg: #ebf7f1;
      --ink: #1a202c;
      --soft: #434c5c;
      --border: #d8ccb5;
      --serif: Georgia, "Palatino Linotype", Palatino, serif;
      --sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --mono: "SF Mono", Menlo, Consolas, monospace;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--serif);
      line-height: 1.58;
    }}
    header {{
      background: var(--navy);
      color: #f7f1e3;
      border-bottom: 3px solid var(--gold);
      padding: 14px 20px;
      font-family: var(--sans);
    }}
    .header-inner {{
      max-width: 1080px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .brand {{
      font-weight: 800;
      font-size: 0.92rem;
      color: #fdf5e4;
      text-decoration: none;
    }}
    .brand span {{ color: var(--gold-bright); }}
    .nav-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 0.84rem;
    }}
    .nav-links a {{
      color: #e6dfd0;
      text-decoration: none;
      padding: 5px 10px;
      border-radius: 5px;
      font-weight: 700;
    }}
    .nav-links a:hover {{ background: rgba(255, 255, 255, 0.14); color: #ffffff; }}
    main {{
      max-width: 1080px;
      margin: 28px auto 48px;
      padding: 0 20px;
    }}
    .hero-box {{
      background: var(--surface);
      border: 1.5px solid var(--border);
      border-top: 4px solid var(--gold);
      border-radius: 12px;
      padding: 26px 28px;
      margin-bottom: 24px;
      box-shadow: 0 8px 26px rgba(14, 30, 52, 0.08);
    }}
    .kicker {{
      font-family: var(--sans);
      font-size: 0.76rem;
      font-weight: 800;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--gold);
      margin-bottom: 8px;
    }}
    h1 {{
      margin: 0 0 12px;
      font-size: 1.72rem;
      color: var(--navy);
      line-height: 1.22;
    }}
    .bilingual-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
      margin-top: 16px;
    }}
    .lang-card {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 16px 18px;
    }}
    .lang-badge {{
      display: inline-block;
      font-family: var(--sans);
      font-size: 0.72rem;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      background: var(--navy);
      color: var(--gold-bright);
      padding: 3px 9px;
      border-radius: 999px;
      margin-bottom: 8px;
    }}
    .lang-card h2 {{
      margin: 0 0 8px;
      font-size: 1.08rem;
      color: var(--navy);
    }}
    .lang-card p {{
      margin: 0 0 10px;
      font-size: 0.94rem;
      color: var(--soft);
    }}
    .sha-bar {{
      margin-top: 16px;
      background: var(--emerald-bg);
      border: 1px solid #b8dfcd;
      border-radius: 8px;
      padding: 12px 16px;
      font-family: var(--sans);
      font-size: 0.84rem;
      color: #124835;
    }}
    .sha-bar code {{
      font-family: var(--mono);
      font-size: 0.78rem;
      word-break: break-all;
      background: rgba(255, 255, 255, 0.7);
      padding: 2px 5px;
      border-radius: 4px;
    }}
    .section-title {{
      font-size: 1.32rem;
      color: var(--navy);
      margin: 26px 0 12px;
      border-bottom: 1.5px solid var(--border);
      padding-bottom: 6px;
    }}
    .pdf-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
      gap: 14px;
    }}
    .pdf-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 10px;
    }}
    .pdf-card h3 {{
      margin: 0;
      font-size: 1.02rem;
      color: var(--navy);
    }}
    .pdf-meta {{
      font-family: var(--sans);
      font-size: 0.80rem;
      color: #5b6574;
    }}
    .pdf-card p {{
      margin: 0;
      font-size: 0.90rem;
      color: var(--soft);
    }}
    .btn {{
      display: inline-block;
      font-family: var(--sans);
      font-weight: 800;
      font-size: 0.86rem;
      text-decoration: none;
      padding: 9px 14px;
      border-radius: 7px;
      text-align: center;
      background: var(--navy);
      color: #fdf5e4;
    }}
    .btn:hover {{ background: var(--navy-mid); }}
    .btn-gold {{
      background: var(--gold-bright);
      color: var(--navy);
    }}
    .btn-gold:hover {{ background: #e8be74; }}
    .btn-emerald {{
      background: var(--emerald);
      color: #ffffff;
    }}
    .btn-emerald:hover {{ background: #14543d; }}
    .portal-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-top: 16px;
    }}
    footer {{
      margin-top: 34px;
      padding-top: 18px;
      border-top: 1px solid var(--border);
      font-family: var(--sans);
      font-size: 0.82rem;
      color: #5b6574;
    }}
    @media (max-width: 780px) {{
      .bilingual-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="header-inner">
      <a class="brand" href="public_edition/index.html">BEINECKE MS 408 <span>· VOYNICH BLIND STUDY</span></a>
      <nav class="nav-links" aria-label="Back to portals">
        <a href="public_edition/index.html">English Portal</a>
        <a href="public_edition/index.html#lang=fr">Portail Français (CA)</a>
        <a href="atlas/translations.html">205-Page Reader</a>
        <a href="atlas/index.html">30-Tab Observatory</a>
      </nav>
    </div>
  </header>

  <main>
    <section class="hero-box">
      <div class="kicker">Archival Download Notice · Avis de téléchargement archivistique</div>
      <h1>57-Page Chamber-1 Blind Scientific Monograph (<code>MANUSCRIPT_MONOGRAPH.pdf</code>)</h1>
      <div class="bilingual-grid">
        <div class="lang-card">
          <span class="lang-badge">English</span>
          <h2>Hosted on Zenodo &amp; GitHub Releases ({_fmt_mib(mono_size)})</h2>
          <p>
            The complete 57-page, 18-chapter Chamber-1 Frozen Blind Monograph
            (<code>MANUSCRIPT_MONOGRAPH.pdf</code>, <strong>{_fmt_mib(mono_size)}</strong>)
            exceeds Cloudflare Pages' <strong>25 MiB per-file static asset limit</strong>.
            To preserve every high-resolution forensic plate without recompression, it is archived
            in full on <strong>Zenodo</strong> (permanent CERN-hosted DOI) and
            <strong>GitHub Releases (<code>v{PROJECT_VERSION}</code>)</strong>.
          </p>
          <p>
            Meanwhile, all <strong>five web-sized PDFs</strong> (under 24 MiB each) and the complete
            <strong>205-page Interactive Reader</strong> &amp; <strong>30-Tab Observatory</strong>
            are hosted right here online for instant reading!
          </p>
        </div>
        <div class="lang-card">
          <span class="lang-badge">Français (CA)</span>
          <h2>Hébergée sur Zenodo et GitHub Releases ({_fmt_mib_fr(mono_size)})</h2>
          <p>
            La monographie scientifique aveugle complète de la Chambre 1 (57 pages, 18 chapitres,
            <code>MANUSCRIPT_MONOGRAPH.pdf</code>, <strong>{_fmt_mib_fr(mono_size)}</strong>)
            dépasse la limite statique de <strong>25&nbsp;Mio par fichier</strong> de Cloudflare Pages.
            Pour préserver chaque planche forensique haute résolution sans perte, elle est archivée
            intégralement sur <strong>Zenodo</strong> (DOI permanent hébergé au CERN) et dans
            <strong>GitHub Releases (<code>v{PROJECT_VERSION}</code>)</strong>.
          </p>
          <p>
            En attendant, les <strong>cinq PDF optimisés pour le web</strong> (&lt;&nbsp;24&nbsp;Mio chacun),
            le <strong>lecteur interactif de 205 pages</strong> et l'<strong>observatoire à 30 onglets</strong>
            sont accessibles instantanément en ligne ci-dessous!
          </p>
        </div>
      </div>

      <div class="sha-bar">
        <strong>Frozen Chamber-1 Integrity Check / Empreinte SHA-256 officielle (<code>RELEASE_SHA256_V18.txt</code>) :</strong><br />
        <code>{mono_sha256}  MANUSCRIPT_MONOGRAPH.pdf</code>
      </div>
      {zenodo_badge_bar}
      <div class="portal-row" style="margin-top:16px;">
        <a class="btn" id="monograph-download-btn" href="{html.escape(monograph_href)}" target="_blank" rel="noopener">Download 57-Page Blind Monograph ({_fmt_mib(mono_size)})</a>
        <a class="btn btn-gold" id="offline-zip-download-btn" href="{html.escape(zip_href)}" target="_blank" rel="noopener">Download Offline Bilingual Zip Pack ({_fmt_mib(zip_v20_size)})</a>
        {zenodo_btn_html}
      </div>
    </section>

    <h2 class="section-title">Read All 5 Web-Hosted PDFs Instantly / Lire les 5 PDF en ligne dès maintenant</h2>
    <section class="pdf-grid">
      <article class="pdf-card">
        <div>
          <h3>5-Minute Illustrated Quick Story (English)</h3>
          <div class="pdf-meta">VOYNICH_QUICK_STORY_EN.pdf · 5 Letter pages · {_fmt_mib(pdf_sizes["VOYNICH_QUICK_STORY_EN.pdf"])}</div>
          <p>Friendly, zero-jargon illustrated overview of what our 18-phase blind study proved and ruled out.</p>
        </div>
        <a class="btn" href="VOYNICH_QUICK_STORY_EN.pdf">Open Quick Story (EN PDF)</a>
      </article>

      <article class="pdf-card">
        <div>
          <h3>Histoire illustrée en 5 minutes (Français CA)</h3>
          <div class="pdf-meta">VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf · 5 pages Lettre · {_fmt_mib_fr(pdf_sizes["VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"])}</div>
          <p>Récit illustré clair et sans jargon en français canadien — idéal pour découvrir le projet rapidement.</p>
        </div>
        <a class="btn btn-gold" href="VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf">Ouvrir l'histoire (FR-CA PDF)</a>
      </article>

      <article class="pdf-card">
        <div>
          <h3>Flagship Illustrated Report (English)</h3>
          <div class="pdf-meta">VOYNICH_FINAL_HUMAN_REPORT.pdf · 27 Letter pages · 14 Plates · {_fmt_mib(pdf_sizes["VOYNICH_FINAL_HUMAN_REPORT.pdf"])}</div>
          <p>Complete readable &amp; scientific synthesis across all 205 folios, 18 translated passages, and 10 scholarship pillars.</p>
        </div>
        <a class="btn" id="report-en-download-btn" href="{html.escape(report_en_href)}">Open Full Report (EN PDF)</a>
      </article>

      <article class="pdf-card">
        <div>
          <h3>Rapport complet illustré (Français CA)</h3>
          <div class="pdf-meta">VOYNICH_RAPPORT_FINAL_FR_CA.pdf · 27 pages Lettre · 14 planches · {_fmt_mib_fr(pdf_sizes["VOYNICH_RAPPORT_FINAL_FR_CA.pdf"])}</div>
          <p>Synthèse illustrée complète en français canadien incluant les 18 passages traduits et le dévoilement IA / calcul local.</p>
        </div>
        <a class="btn btn-gold" id="report-fr-download-btn" href="{html.escape(report_fr_href)}">Ouvrir le rapport complet (FR-CA PDF)</a>
      </article>

      <article class="pdf-card">
        <div>
          <h3>15-Page Chamber-1 Frozen Blind Technical Paper</h3>
          <div class="pdf-meta">FINAL_RESEARCH_PAPER_V18.pdf · 15 pages · {_fmt_mib(pdf_sizes["FINAL_RESEARCH_PAPER_V18.pdf"])}</div>
          <p>Permanently untouched zero-reference scientific paper covering H2, ink forensics, phonetic collapse, and Shannon identifiability.</p>
        </div>
        <a class="btn" href="FINAL_RESEARCH_PAPER_V18.pdf">Open Blind Paper (PDF)</a>
      </article>
    </section>

    <h2 class="section-title">Interactive Portals &amp; 205-Page Reader / Portails interactifs</h2>
    <div class="portal-row">
      <a class="btn" href="public_edition/index.html">Interactive Bilingual Portal (English)</a>
      <a class="btn btn-gold" href="public_edition/index.html#lang=fr">Portail interactif bilingue (Français CA)</a>
      <a class="btn" href="atlas/translations.html">205-Page Interactive Reader &amp; Key-Tester</a>
      <a class="btn" href="atlas/index.html">30-Tab Sealed Blind Observatory</a>
    </div>

    <footer>
      <strong>Direction &amp; Open Methodology:</strong> Directed by <strong>Sébastien Bernard</strong> — Human-Directed AI Research Experiment executed locally in open-source Python 3.13 (NumPy, SciPy, Pillow, scikit-image, NetworkX) with Google Gemini (Helium, Neon, Carbon) and OpenAI (Astra) multi-agent swarms (692+ verified tests; 0/100 fake keys accepted).<br />
      <strong>Institutional Attribution:</strong> Source manuscript imagery from <em>Beinecke MS 408 ("The Voynich Manuscript")</em>, Digital Facsimile ID <code>2002046</code>, <a href="{YALE_URL}">Beinecke Rare Book and Manuscript Library, Yale University</a>.
    </footer>
  </main>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 3. Bundle Assembly & Hard Self-Audit
# ---------------------------------------------------------------------------


def _should_skip_name(name: str) -> bool:
    if name in (".DS_Store", "Thumbs.db", "__pycache__"):
        return True
    if ".tmp" in name or name.endswith((".pyc", ".pyo")):
        return True
    return False


def _copy_tree_clean(src: Path, dst: Path) -> int:
    """Recursively copy files from src -> dst, skipping OS junk and temp files."""
    count = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in sorted(dirs) if not _should_skip_name(d)]
        rel_root = Path(root).relative_to(src)
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for fn in sorted(files):
            if _should_skip_name(fn):
                continue
            src_fp = Path(root) / fn
            dst_fp = target_dir / fn
            shutil.copy2(src_fp, dst_fp)
            count += 1
    return count


def assemble_cloudflare_bundle(
    sc: dict[str, Any],
    pdf_sizes: dict[str, int],
    mono_size: int,
    mono_sha256: str,
    zip_v20_size: int,
    releases_base_url: str | None = None,
    zenodo_doi: str | None = None,
) -> dict[str, Any]:
    """Build publish_kit/cloudflare_pages/ cleanly and atomically."""
    PUBLISH_ROOT.mkdir(parents=True, exist_ok=True)
    if CF_DIR.exists():
        shutil.rmtree(CF_DIR)
    CF_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy public_edition/ cleanly
    n_pub = _copy_tree_clean(REPO_ROOT / "public_edition", CF_DIR / "public_edition")
    cf_giscus = CF_DIR / "public_edition" / "giscus_config.json"
    if cf_giscus.exists():
        cf_giscus.unlink()

    # 2. Rewrite ONLY inside publish_kit/cloudflare_pages/public_edition/index.html:
    #    - ../MANUSCRIPT_MONOGRAPH.pdf -> ../monograph-download.html
    #    - when --releases-base-url is provided, offload the two heavy 21 MiB reports
    #      to GitHub Releases while keeping 6 MiB Quick Stories, /reader, /observatory &
    #      all images served directly from Cloudflare Pages.
    cf_portal = CF_DIR / "public_edition" / "index.html"
    portal_txt = cf_portal.read_text(encoding="utf-8")
    n_rewrites = portal_txt.count("../MANUSCRIPT_MONOGRAPH.pdf")
    if n_rewrites < 1:
        raise RuntimeError("Expected at least one ../MANUSCRIPT_MONOGRAPH.pdf reference in portal HTML")
    portal_txt = portal_txt.replace("../MANUSCRIPT_MONOGRAPH.pdf", "../monograph-download.html")

    n_release_rewrites = 0
    if releases_base_url:
        for heavy_pdf in ("VOYNICH_FINAL_HUMAN_REPORT.pdf", "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"):
            src_ref = f"../{heavy_pdf}"
            cnt = portal_txt.count(src_ref)
            n_release_rewrites += cnt
            portal_txt = portal_txt.replace(src_ref, f"{releases_base_url}{heavy_pdf}")

    _atomic_write_text(cf_portal, portal_txt)

    # 3. Copy atlas/ (6 HTML pages + atlas/assets/ recursively, skipping .DS_Store)
    cf_atlas = CF_DIR / "atlas"
    cf_atlas.mkdir(parents=True, exist_ok=True)
    n_atlas_html = 0
    for fn in ATLAS_HTML_FILES:
        src_fp = REPO_ROOT / "atlas" / fn
        if not src_fp.is_file():
            raise FileNotFoundError(f"Expected atlas HTML missing: {src_fp}")
        shutil.copy2(src_fp, cf_atlas / fn)
        n_atlas_html += 1
    n_atlas_assets = _copy_tree_clean(REPO_ROOT / "atlas" / "assets", cf_atlas / "assets")

    # 4. Copy the 5 web-sized PDFs + Chamber-1 v17 preprint companion (< 24 MiB each)
    for pdf_name in (*WEB_PDFS, *ARCHIVE_COMPANION_PDFS):
        src_pdf = REPO_ROOT / pdf_name
        if not src_pdf.is_file():
            raise FileNotFoundError(f"Required web PDF missing: {src_pdf}")
        sz = src_pdf.stat().st_size
        if sz >= PDF_SAFETY_BYTES:
            raise RuntimeError(f"{pdf_name} exceeds 24 MiB cap: {sz:,} B")
        shutil.copy2(src_pdf, CF_DIR / pdf_name)

    # 5. Generate Cloudflare root assets
    og_w, og_h, og_bytes = build_og_preview_jpg(CF_DIR / "og-preview.jpg", sc)
    _atomic_write_text(CF_DIR / "index.html", build_cf_root_index_html())
    _atomic_write_text(CF_DIR / "_redirects", build_cf_redirects())
    _atomic_write_text(CF_DIR / "_headers", build_cf_headers())
    _atomic_write_text(CF_DIR / "robots.txt", build_cf_robots_txt())
    _atomic_write_text(
        CF_DIR / "monograph-download.html",
        build_monograph_download_html(
            pdf_sizes,
            mono_size,
            mono_sha256,
            zip_v20_size,
            releases_base_url=releases_base_url,
            zenodo_doi=zenodo_doi,
        ),
    )

    return {
        "public_edition_files": n_pub,
        "monograph_rewrites": n_rewrites,
        "release_pdf_rewrites": n_release_rewrites,
        "atlas_html_files": n_atlas_html,
        "atlas_asset_files": n_atlas_assets,
        "web_pdfs": len(WEB_PDFS),
        "og_size": (og_w, og_h),
        "og_bytes": og_bytes,
    }


def _resolve_cf_target(base_html: Path, raw_ref: str) -> Path | None:
    """Resolve a relative href/src against base_html inside CF_DIR; None for external/hash."""
    ref = raw_ref.strip()
    if not ref or ref.startswith(("http://", "https://", "#", "mailto:", "data:", "javascript:")):
        return None
    clean = ref.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return None
    if clean.startswith("/"):
        return (CF_DIR / clean.lstrip("/")).resolve()
    rel_parent = base_html.parent.relative_to(CF_DIR).as_posix()
    joined = posixpath.normpath(posixpath.join(rel_parent, clean))
    if joined.startswith(".."):
        return None  # escapes CF_DIR -> broken!
    return (CF_DIR / joined).resolve()


def self_audit_cloudflare_bundle() -> dict[str, Any]:
    """Hard self-audit of publish_kit/cloudflare_pages/."""
    all_files = [p for p in CF_DIR.rglob("*") if p.is_file()]
    if not all_files:
        raise RuntimeError("publish_kit/cloudflare_pages/ is empty!")

    max_file_size = 0
    max_file_name = ""
    forbidden_hits: list[str] = []

    for fp in all_files:
        sz = fp.stat().st_size
        rel = fp.relative_to(CF_DIR).as_posix()
        if sz > max_file_size:
            max_file_size = sz
            max_file_name = rel
        if sz >= CF_MAX_FILE_BYTES:
            raise AssertionError(
                f"Cloudflare 25 MiB limit violated: {rel} ({sz:,} B >= {CF_MAX_FILE_BYTES:,} B)"
            )
        if fp.suffix.lower() == ".pdf" and sz >= PDF_SAFETY_BYTES:
            raise AssertionError(f"PDF 24 MiB safety cap violated: {rel} ({sz:,} B)")
        if fp.name in ("2002046.pdf", "MANUSCRIPT_MONOGRAPH.pdf", ".DS_Store") or ".tmp" in fp.name or fp.suffix.lower() == ".zip":
            forbidden_hits.append(rel)

    if forbidden_hits:
        raise AssertionError(f"Forbidden files inside Cloudflare bundle: {forbidden_hits}")

    # Verify 100% of href/src attributes in root HTMLs + ALL public_edition/*.html resolve inside CF_DIR
    checked_htmls = [
        CF_DIR / "index.html",
        CF_DIR / "monograph-download.html",
        *sorted((CF_DIR / "public_edition").glob("*.html")),
    ]
    checked_links = 0
    broken_links: list[tuple[str, str]] = []

    for hp in checked_htmls:
        txt = hp.read_text(encoding="utf-8")
        attrs = re.findall(r"""(?:href|src)=["']([^"']+)["']""", txt)
        # Also audit rendered relative paths in embedded JS JSON of public_edition/index.html
        if hp == CF_DIR / "public_edition" / "index.html":
            attrs.extend(
                re.findall(
                    r"""["']((?:\.\./|plates/)[^"']+?\.(?:pdf|html|png|jpg|jpeg|svg|json))["']""",
                    txt,
                )
            )
            if "../MANUSCRIPT_MONOGRAPH.pdf" in txt:
                broken_links.append((hp.relative_to(CF_DIR).as_posix(), "../MANUSCRIPT_MONOGRAPH.pdf"))
        for raw_ref in attrs:
            ref = raw_ref.strip()
            if not ref or ref.startswith(("http://", "https://", "#", "mailto:", "data:", "javascript:")):
                continue
            checked_links += 1
            target = _resolve_cf_target(hp, ref)
            if target is None or not target.is_file() or not str(target).startswith(str(CF_DIR.resolve())):
                broken_links.append((hp.relative_to(CF_DIR).as_posix(), ref))

    if broken_links:
        raise AssertionError(f"Broken relative links in Cloudflare bundle: {broken_links[:10]}")

    # Verify every _redirects destination resolves inside CF_DIR
    redirect_lines = [
        ln.strip()
        for ln in (CF_DIR / "_redirects").read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    for ln in redirect_lines:
        parts = ln.split()
        if len(parts) < 3:
            raise AssertionError(f"Malformed _redirects rule: {ln}")
        dest_clean = parts[1].split("#", 1)[0].split("?", 1)[0].lstrip("/")
        if not (CF_DIR / dest_clean).is_file():
            raise AssertionError(f"_redirects target missing in CF bundle: {parts[1]}")

    # Verify atlas/ assets links resolve inside CF_DIR/atlas/
    for atlas_name in ("translations.html", "index.html", "current_findings.html"):
        atxt = (CF_DIR / "atlas" / atlas_name).read_text(encoding="utf-8", errors="ignore")
        for asset_ref in set(re.findall(r"""assets/[A-Za-z0-9_./-]+\.(?:png|jpg|jpeg|svg|webp|json)""", atxt)):
            if not (CF_DIR / "atlas" / asset_ref).is_file():
                raise AssertionError(f"Missing atlas asset in CF bundle: atlas/{asset_ref}")

    # Verify giscus_config.json is absent from CF_DIR and 0 giscus references in portal HTML
    cf_giscus = CF_DIR / "public_edition" / "giscus_config.json"
    if cf_giscus.exists():
        raise AssertionError("Forbidden giscus_config.json found inside publish_kit/cloudflare_pages/")
    cf_portal_txt = (CF_DIR / "public_edition" / "index.html").read_text(encoding="utf-8")
    if "giscus" in cf_portal_txt.lower():
        raise AssertionError("Forbidden 'giscus' reference found in publish_kit/cloudflare_pages/public_edition/index.html")

    # Verify Chamber-1 RELEASE_SHA256_V18.txt (23/23 OK) & Stage-1 V20 (12/12 OK) untouched
    for manifest, expected_ok in ((V18_SHA256, 23), (V20_SHA256, 12)):
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(manifest)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        if chk.returncode != 0:
            raise AssertionError(f"{manifest.name} verification failed!\n{chk.stdout}\n{chk.stderr}")
        n_ok = sum(1 for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK"))
        if n_ok != expected_ok:
            raise AssertionError(f"{manifest.name}: expected {expected_ok} OK, got {n_ok}")

    return {
        "total_files": len(all_files),
        "total_bytes": sum(p.stat().st_size for p in all_files),
        "max_file_name": max_file_name,
        "max_file_bytes": max_file_size,
        "checked_links": checked_links,
        "redirect_rules": len(redirect_lines),
    }


def write_sha256_manifest_v21() -> list[str]:
    """Generate PUBLIC_RELEASE_SHA256_V21.txt LAST and verify 100% OK via shasum."""
    manifest_targets = [
        "README.md",
        "CITATION.cff",
        ".zenodo.json",
        "LICENSE",
        ".gitignore",
        "wrangler.jsonc",
        "PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md",
        "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md",
        "scripts/publish_release_v22.py",
        "scripts/publish_all.sh",
        "publish_kit/cloudflare_pages/index.html",
        "publish_kit/cloudflare_pages/og-preview.jpg",
        "publish_kit/cloudflare_pages/_redirects",
        "publish_kit/cloudflare_pages/_headers",
        "publish_kit/cloudflare_pages/robots.txt",
        "publish_kit/cloudflare_pages/monograph-download.html",
        "publish_kit/cloudflare_pages/public_edition/index.html",
    ]
    lines: list[str] = []
    for rel in manifest_targets:
        fp = REPO_ROOT / rel
        if not fp.is_file():
            raise FileNotFoundError(f"Manifest target missing: {rel}")
        lines.append(f"{_sha256_file(fp)}  {rel}")
    _atomic_write_text(OUT_SHA256_V21, "\n".join(lines) + "\n")

    chk = subprocess.run(
        ["shasum", "-a", "256", "-c", str(OUT_SHA256_V21)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if chk.returncode != 0:
        raise RuntimeError(f"PUBLIC_RELEASE_SHA256_V21.txt self-check failed:\n{chk.stdout}\n{chk.stderr}")
    return manifest_targets


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build the Beinecke MS 408 Open-Science, Launch Kit & Cloudflare Pages bundle.",
    )
    parser.add_argument(
        "--releases-base-url",
        default=None,
        help=(
            "Optional GitHub Releases base URL (e.g. "
            "https://github.com/seb-bernard-dev/voynich-blind-study/releases/download/v1.0.0/). "
            "When provided, rewrites heavy 21 MiB report PDFs & Monograph/Zip buttons ONLY inside "
            "publish_kit/cloudflare_pages/public_edition/index.html and monograph-download.html."
        ),
    )
    parser.add_argument(
        "--zenodo-doi",
        default=None,
        help=(
            "Optional live Zenodo DOI matching ^10\\.5281/zenodo\\.\\d+$. "
            "When provided, stamps DOI badge & URL into README.md, CITATION.cff, "
            "and monograph-download.html."
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        releases_base_url = _normalize_releases_base_url(args.releases_base_url)
        zenodo_doi = _validate_zenodo_doi(args.zenodo_doi)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    sc = _load_json(CONCORDANCE_JSON)
    bi = _load_json(BILINGUAL_JSON)

    pdf_sizes = {name: (REPO_ROOT / name).stat().st_size for name in WEB_PDFS}
    mono_path = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
    mono_size = mono_path.stat().st_size
    mono_sha256 = _read_v18_hash("MANUSCRIPT_MONOGRAPH.pdf")
    zip_v20_size = (REPO_ROOT / "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip").stat().st_size

    # 1. Write root Open-Science / GitHub / Zenodo / Cloudflare / Launch Kit files
    _atomic_write_text(OUT_README, build_readme_md(sc, bi, pdf_sizes, mono_size, zenodo_doi=zenodo_doi))
    _atomic_write_text(OUT_CITATION, build_citation_cff(sc, zenodo_doi=zenodo_doi))
    _atomic_write_text(OUT_ZENODO, build_zenodo_json(sc))
    _atomic_write_text(OUT_LICENSE, build_license_txt())
    _atomic_write_text(OUT_GITIGNORE, build_gitignore())
    _atomic_write_text(OUT_WRANGLER, build_wrangler_jsonc())
    _atomic_write_text(OUT_GUIDE, build_publishing_guide(pdf_sizes, mono_size, zip_v20_size))
    _atomic_write_text(OUT_LAUNCH_KIT, build_launch_kit_md(sc, bi, zenodo_doi=zenodo_doi))

    # 2. Assemble turnkey Cloudflare Pages static bundle
    asm = assemble_cloudflare_bundle(
        sc,
        pdf_sizes,
        mono_size,
        mono_sha256,
        zip_v20_size,
        releases_base_url=releases_base_url,
        zenodo_doi=zenodo_doi,
    )

    # 3. Hard self-audit
    audit = self_audit_cloudflare_bundle()

    # 4. Generate & verify PUBLIC_RELEASE_SHA256_V21.txt LAST
    manifest_files = write_sha256_manifest_v21()

    c1, c2, tot = _count_live_tests()
    print("Phase 21/22 Pro Publishing & Launch Kit built & audited successfully!")
    print(f"  Root Open-Science files:  8 written + PUBLIC_RELEASE_SHA256_V21.txt ({len(manifest_files)}/{len(manifest_files)} OK)")
    print(f"  Cloudflare Pages bundle:  {audit['total_files']} files, {_fmt_mib(audit['total_bytes'])} total")
    print(f"  Largest file in bundle:   {audit['max_file_name']} ({audit['max_file_bytes']:,} B = {_fmt_mib(audit['max_file_bytes'])} < 25 MiB)")
    print(f"  OG preview card:          {asm['og_size'][0]}x{asm['og_size'][1]} RGB JPEG ({asm['og_bytes']:,} B < 300 KB)")
    print(f"  Monograph link rewrites:  {asm['monograph_rewrites']} (inside publish_kit/cloudflare_pages/public_edition/index.html ONLY)")
    if releases_base_url:
        print(f"  Releases PDF offload:     {asm['release_pdf_rewrites']} portal refs -> {releases_base_url}")
    if zenodo_doi:
        print(f"  Zenodo DOI stamped:       {zenodo_doi} (README.md, CITATION.cff, monograph-download.html)")
    print(f"  Relative links audited:   {audit['checked_links']} OK (0 broken); _redirects rules: {audit['redirect_rules']}")
    print(f"  Chamber-1 / Stage-1 SHA:  V18 23/23 OK · V20 12/12 OK · Live tests: {c1} blind + {c2} Chamber-2 = {tot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
