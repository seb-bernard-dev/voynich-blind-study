#!/usr/bin/env python3
"""Phase 20 Stage 2 — Bilingual Public Publisher (`public-bilingual-studio`).

Builds the complete, 100% offline-ready, Bilingual (English & Canadian French fr-CA)
Public Edition of The Voynich Manuscript (Beinecke MS 408) strictly inside Chamber 2
without modifying ANY Chamber-1 Phase 1–18 blind proof file OR Phase 19's English
Flagship Report (`VOYNICH_FINAL_HUMAN_REPORT.pdf`/`.md`/`.html`):

  1. public_edition/VOYNICH_QUICK_STORY_EN.html -> VOYNICH_QUICK_STORY_EN.pdf (3–5 Letter pages)
  2. public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html -> VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf (3–5 Letter pages)
  3. public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html -> VOYNICH_RAPPORT_FINAL_FR_CA.pdf (22–30 Letter pages)
  4. public_edition/index.html (Upgraded Bilingual English | Français (CA) Interactive Portal)
  5. README_BILINGUAL_PUBLIC_V20.md
  6. PUBLIC_RELEASE_SHA256_V20.txt (generated LAST, 100% shasum OK)
  7. VOYNICH_BILINGUAL_SHARE_PACK_V20.zip (compact < 85 MB offline-ready share pack, generated VERY LAST)

All bilingual strings, verified statistics, 5-minute stories, 8 chapters, 18 illustrated
passages, 10 scholarship concordance pillars, 18-phase detective journey, 14 museum plates,
and localized tables load dynamically from Stage-1 verified `public_edition/data/bilingual_content_v20.json`.

Run from workspace root:
    python3 -B src/build_bilingual_public_v20.py
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import posixpath
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.build_bilingual_content_v20 import (
    BEINECKE_URL,
    DIRECTION_CREDIT_EN,
    DIRECTION_CREDIT_FR,
    FORBIDDEN_EN_LEAKS_IN_FR,
    FORBIDDEN_PROSE_PATTERNS,
    FORBIDDEN_SPECIES_NAMES,
    FORBIDDEN_SPECIES_NAMES_FR,
    YALE_REPO_FR,
)

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------

PUB_DIR = REPO_ROOT / "public_edition"
BILINGUAL_JSON = PUB_DIR / "data" / "bilingual_content_v20.json"

OUT_QUICK_EN_HTML = PUB_DIR / "VOYNICH_QUICK_STORY_EN.html"
OUT_QUICK_EN_PDF = REPO_ROOT / "VOYNICH_QUICK_STORY_EN.pdf"
OUT_QUICK_FR_HTML = PUB_DIR / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.html"
OUT_QUICK_FR_PDF = REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"
OUT_REPORT_FR_HTML = PUB_DIR / "VOYNICH_RAPPORT_FINAL_FR_CA.html"
OUT_REPORT_FR_PDF = REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"
OUT_PORTAL_HTML = PUB_DIR / "index.html"
OUT_README_MD = REPO_ROOT / "README_BILINGUAL_PUBLIC_V20.md"
OUT_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
OUT_ZIP = REPO_ROOT / "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip"

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
DEFAULT_LINKEDIN_URL = "https://www.linkedin.com/in/s%C3%A9bastien-bernard-a739a730/"

# ---------------------------------------------------------------------------
# Utility Helpers
# ---------------------------------------------------------------------------


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _load_json(path: Path) -> Any:
    if not path.is_file():
        raise FileNotFoundError(f"Required input JSON missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _format_inline_italics(text: str) -> str:
    """Escape HTML and convert *italic* and `code` markdown tokens cleanly."""
    escaped = _esc(text)
    escaped = re.sub(r"`([^`\n]+)`", r"<code>\1</code>", escaped)
    return re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", escaped)


def _safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", r"<\/").replace("<!--", r"<\!--")


def _fmt_fr_num(val: float, decimals: int = 2) -> str:
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "\u00a0").replace(".", ",")


def _fmt_fr_int(val: int) -> str:
    return f"{val:,}".replace(",", "\u00a0")


def _fr_plural(count: int, singular: str, plural: str) -> str:
    return singular if count <= 1 else plural


def _strip_tags(html_text: str) -> str:
    no_style = re.sub(r"<style\b[^>]*>.*?</style>", " ", html_text, flags=re.S | re.I)
    no_script = re.sub(r"<script\b[^>]*>.*?</script>", " ", no_style, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", no_script))


def _self_audit_prose(text: str, label: str, check_fr_leaks: bool = False) -> None:
    for pat in FORBIDDEN_PROSE_PATTERNS:
        if pat in text:
            raise ValueError(f"Cryptic internal code leak '{pat}' detected in {label}")
    low = text.lower()
    for sp in FORBIDDEN_SPECIES_NAMES:
        if re.search(rf"\b{re.escape(sp)}\b", low):
            raise ValueError(f"Invented EN botanical species name '{sp}' detected in {label}")
    for sp_fr in FORBIDDEN_SPECIES_NAMES_FR:
        if re.search(rf"\b{re.escape(sp_fr)}\b", low):
            raise ValueError(f"Invented FR botanical species name '{sp_fr}' detected in {label}")
    if check_fr_leaks:
        visible = _strip_tags(text)
        for leak in FORBIDDEN_EN_LEAKS_IN_FR:
            if leak in visible:
                raise ValueError(f"English boilerplate leak '{leak}' detected in visible text of {label}")


def _self_audit_html_offline(html_text: str, label: str) -> None:
    if re.search(r"<script[^>]+src=", html_text, re.IGNORECASE):
        raise ValueError(f"External <script src=...> forbidden in {label}")
    if re.search(r"<link[^>]+href=['\"]https?://", html_text, re.IGNORECASE):
        raise ValueError(f"External <link href=http...> forbidden in {label}")
    if re.search(r"<img[^>]+src=['\"]https?://", html_text, re.IGNORECASE):
        raise ValueError(f"External <img src=http...> forbidden in {label}")
    if "fetch(" in html_text or "XMLHttpRequest" in html_text:
        raise ValueError(f"Network fetch/XHR forbidden in {label}")


def _verify_html_images(html_text: str, label: str) -> None:
    clean = re.sub(r"<script\b[^>]*>.*?</script>", "", html_text, flags=re.S | re.I)
    for src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', clean)):
        if src.startswith("http"):
            raise ValueError(f"External img forbidden in {label}: {src}")
        resolved = (PUB_DIR / src).resolve()
        if not resolved.is_file() or resolved.stat().st_size < 500:
            raise FileNotFoundError(f"Broken or empty img in {label}: {src} -> {resolved}")


# ---------------------------------------------------------------------------
# 1. FUN, ILLUSTRATED 5-MINUTE QUICK STORY (EN & FR-CA, 3–5 US LETTER PAGES)
# ---------------------------------------------------------------------------

QUICK_STORY_CSS = """
@page {
  size: letter;
  margin: 0.38in 0.44in 0.38in 0.44in;
}
:root {
  --ink: #1a202c;
  --ink-soft: #4a5568;
  --muted: #64748b;
  --navy: #1b365d;
  --navy-deep: #132744;
  --emerald: #1e563f;
  --emerald-bg: #f3f8f5;
  --gold: #9a732e;
  --gold-bright: #b58d42;
  --gold-bg: #fcf9f2;
  --crimson: #8b2c2c;
  --crimson-bg: #fdf5f5;
  --parchment: #faf8f4;
  --parchment-deep: #f4f0e6;
  --border: #e2dcd0;
  --serif: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
  --sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  --mono: "SF Mono", Menlo, Consolas, monospace;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #e9e2d4;
  color: var(--ink);
  font-family: var(--serif);
  font-size: 9.2pt;
  line-height: 1.40;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
.sheet {
  max-width: 8.5in;
  margin: 18px auto;
  background: #ffffff;
  padding: 0.38in 0.44in;
  box-shadow: 0 12px 38px rgba(15, 31, 54, 0.16);
}
@media print {
  html, body { background: #ffffff; }
  .sheet { max-width: none; margin: 0; padding: 0; box-shadow: none; }
}
.page-break {
  page-break-before: always;
  break-before: page;
}

/* ---- MASTHEAD & HERO ---- */
.qs-masthead {
  background: #1b365d;
  color: #faf8f4;
  border-radius: 4pt;
  padding: 9pt 13pt 8pt;
  margin-bottom: 5.5pt;
  border-bottom: 2.2pt solid var(--gold-bright);
}
.qs-kicker-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-family: var(--sans);
  font-size: 6.9pt;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: #e6d2a4;
  margin-bottom: 3.5pt;
}
.qs-time-pill {
  background: rgba(255, 255, 255, 0.12);
  border: 0.6pt solid rgba(230, 210, 164, 0.55);
  color: #faf8f4;
  padding: 1.5pt 7pt;
  border-radius: 3pt;
  font-size: 6.7pt;
}
.qs-masthead h1 {
  margin: 0 0 3.5pt;
  font-family: var(--serif);
  font-size: 15.2pt;
  line-height: 1.15;
  color: #ffffff;
  font-weight: 700;
}
.qs-subtitle {
  margin: 0 0 4.5pt;
  font-family: var(--serif);
  font-style: italic;
  font-size: 8.5pt;
  line-height: 1.28;
  color: #e5e0d5;
}
.qs-tagline {
  font-family: var(--sans);
  font-size: 6.9pt;
  font-weight: 600;
  color: #f3e6c8;
  background: rgba(19, 39, 68, 0.55);
  display: inline-block;
  padding: 2pt 7pt;
  border-radius: 2.5pt;
}

.qs-credit-strip {
  display: grid;
  grid-template-columns: 1fr 1.3fr;
  gap: 6pt;
  margin-bottom: 5.5pt;
  font-family: var(--sans);
  font-size: 6.9pt;
  line-height: 1.26;
}
.qs-credit-pill {
  background: var(--parchment);
  border: 0.7pt solid var(--border);
  border-left: 3pt solid var(--navy);
  border-radius: 4pt;
  padding: 3.8pt 6.8pt;
}
.qs-credit-pill.yale { border-left-color: var(--gold); }
.qs-credit-pill strong { color: var(--navy); }

/* ---- SECTION HEADINGS ---- */
.qs-sec-head {
  display: flex;
  align-items: center;
  gap: 8pt;
  border-bottom: 1.6pt solid var(--navy);
  padding-bottom: 2.5pt;
  margin: 5pt 0 4.5pt;
  break-after: avoid;
  page-break-after: avoid;
}
.qs-sec-head h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: 12.2pt;
  line-height: 1.15;
  color: var(--navy-deep);
}
.qs-sec-intro {
  margin: 0 0 5.5pt;
  font-family: var(--sans);
  font-size: 8.1pt;
  color: var(--ink-soft);
  line-height: 1.32;
}

/* ---- INTRO STORY + HERO FOLIO ---- */
.qs-intro-grid {
  display: grid;
  grid-template-columns: 1.54fr 1fr;
  gap: 9pt;
  align-items: start;
  margin-bottom: 5pt;
}
.qs-intro-text p {
  margin: 0 0 3.6pt;
  text-align: left;
  font-size: 8.15pt;
  line-height: 1.30;
}
.qs-intro-text p.lead {
  font-size: 8.55pt;
  line-height: 1.32;
  color: #151c27;
}
.qs-hero-card {
  background: #172334;
  border-radius: 5pt;
  padding: 5pt;
  color: #f3ecdc;
  border: 0.8pt solid #8a7859;
}
.qs-hero-card img.main-folio {
  width: 100%;
  height: 1.72in;
  object-fit: cover;
  border-radius: 3pt;
  border: 0.6pt solid #aa956e;
  display: block;
  margin-bottom: 3.5pt;
}
.qs-mini-gallery {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2.5pt;
  margin-bottom: 3.5pt;
}
.qs-mini-gallery img {
  width: 100%;
  height: 0.44in;
  object-fit: cover;
  border-radius: 2pt;
  border: 0.5pt solid #8d7a59;
  display: block;
}
.qs-hero-cap {
  font-family: var(--sans);
  font-size: 6.35pt;
  line-height: 1.24;
  color: #e5dac2;
  margin: 0;
}

.qs-verdict-box {
  background: linear-gradient(90deg, var(--emerald-bg) 0%, #f7fcf9 100%);
  border: 0.85pt solid #8bc9b0;
  border-left: 3.5pt solid var(--emerald);
  border-radius: 4.5pt;
  padding: 5.5pt 8.5pt;
  margin: 3pt 0 5.5pt;
  break-inside: avoid;
}
.qs-verdict-box h3 {
  margin: 0 0 2pt;
  font-family: var(--sans);
  font-size: 7.4pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--emerald);
}
.qs-verdict-box p {
  margin: 0;
  font-size: 8.2pt;
  line-height: 1.31;
  color: var(--navy-deep);
  font-weight: 600;
}

/* ---- COMPACT SIGNED AUTHOR'S NOTE ON PAGE 1 ---- */
.qs-author-note {
  background: linear-gradient(180deg, #fbf6ea 0%, #f6eddc 100%);
  border: 0.9pt solid #cbb78e;
  border-left: 3.5pt solid var(--gold);
  border-radius: 4.5pt;
  padding: 6pt 8.5pt 5.5pt;
  margin: 0;
  break-inside: avoid;
}
.qs-author-note-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 0.55pt solid #d9c8a5;
  padding-bottom: 2.2pt;
  margin-bottom: 4pt;
}
.qs-author-note-head h3 {
  margin: 0;
  font-family: var(--serif);
  font-size: 9.4pt;
  color: var(--navy-deep);
}
.qs-author-note-head span {
  font-family: var(--sans);
  font-size: 6.3pt;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--gold);
}
.qs-author-note-cols {
  column-count: 2;
  column-gap: 11pt;
}
.qs-author-note-cols p {
  margin: 0 0 3.2pt;
  font-family: var(--serif);
  font-size: 6.85pt;
  line-height: 1.26;
  color: #262c36;
  text-align: left;
  break-inside: avoid;
}
.qs-author-note-cols p:last-child { margin-bottom: 0; }
.qs-author-note-footer {
  margin-top: 4pt;
  padding-top: 3.5pt;
  border-top: 0.55pt dashed #ccb892;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 6pt;
  font-family: var(--serif);
  font-size: 7.4pt;
  color: var(--navy-deep);
}
.qs-author-note-footer em {
  color: var(--ink-soft);
  white-space: nowrap;
}

/* ---- 5 AMAZING DISCOVERY CARDS ---- */
.discovery-card {
  display: grid;
  grid-template-columns: 1.40in 1fr;
  gap: 10pt;
  align-items: start;
  background: var(--parchment);
  border: 0.8pt solid var(--border);
  border-radius: 5pt;
  padding: 8pt 10pt;
  margin-bottom: 8.5pt;
  break-inside: avoid;
}
.discovery-media img {
  width: 100%;
  height: 1.62in;
  object-fit: cover;
  border-radius: 3.5pt;
  border: 0.7pt solid #9c8b6e;
  display: block;
  margin-bottom: 3.5pt;
}
.discovery-media .cap {
  font-family: var(--sans);
  font-size: 6.5pt;
  line-height: 1.24;
  color: var(--muted);
}
.discovery-top {
  display: flex;
  align-items: center;
  gap: 6pt;
  margin-bottom: 3pt;
}
.discovery-num {
  width: 17pt;
  height: 17pt;
  border-radius: 50%;
  background: var(--navy);
  color: #fdf6e6;
  font-family: var(--sans);
  font-size: 8.5pt;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.discovery-badge {
  font-family: var(--sans);
  font-size: 6.7pt;
  font-weight: 800;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--gold);
  background: #ffffff;
  border: 0.5pt solid #d9be89;
  border-radius: 3pt;
  padding: 1pt 5pt;
}
.discovery-body h3 {
  margin: 0 0 4pt;
  font-family: var(--serif);
  font-size: 10.7pt;
  line-height: 1.20;
  color: var(--navy-deep);
}
.discovery-analogy {
  background: #ffffff;
  border-left: 2.5pt solid var(--gold-bright);
  padding: 3.5pt 7pt;
  margin: 0 0 5pt;
  font-family: var(--sans);
  font-size: 8.2pt;
  font-style: italic;
  color: #6b470f;
  border-radius: 0 3pt 3pt 0;
}
.discovery-body p.story {
  margin: 0 0 5pt;
  font-size: 8.95pt;
  line-height: 1.40;
  color: var(--ink);
}
.proof-pill {
  display: inline-block;
  font-family: var(--mono);
  font-size: 7.0pt;
  font-weight: 700;
  background: var(--emerald-bg);
  color: var(--emerald);
  border: 0.5pt solid #94cfb6;
  border-radius: 3pt;
  padding: 1.8pt 6pt;
}

/* ---- SHOWCASE PLATE BANNER ---- */
.qs-plate-banner {
  background: var(--parchment);
  border: 0.8pt solid var(--border);
  border-radius: 5pt;
  padding: 5pt 6pt;
  margin: 4pt 0 7pt;
  break-inside: avoid;
}
.qs-plate-banner img {
  width: 100%;
  max-height: 1.62in;
  object-fit: contain;
  background: #ffffff;
  border-radius: 3pt;
  display: block;
  margin: 0 auto 3pt;
}
.qs-plate-banner.tall img { max-height: 2.75in; }
.qs-plate-banner .cap {
  font-family: var(--sans);
  font-size: 6.8pt;
  color: var(--ink-soft);
  text-align: center;
}

/* ---- 2 REAL RECIPES (BOTH FIT CRISP ON PAGE 4) ---- */
.recipe-card {
  background: #fffdf8;
  border: 0.9pt solid #c8b899;
  border-top: 2.8pt solid var(--crimson);
  border-radius: 5pt;
  padding: 6pt 8pt;
  margin-bottom: 6.5pt;
  break-inside: avoid;
}
.recipe-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 5pt;
  border-bottom: 0.6pt solid var(--border);
  padding-bottom: 2.5pt;
  margin-bottom: 4.5pt;
}
.recipe-head h3 {
  margin: 0;
  font-family: var(--serif);
  font-size: 9.8pt;
  color: var(--navy-deep);
}
.recipe-star-tag {
  font-family: var(--sans);
  font-size: 6.7pt;
  font-weight: 800;
  background: var(--crimson-bg);
  color: var(--crimson);
  border: 0.5pt solid #e3a7a6;
  padding: 1pt 5.5pt;
  border-radius: 3pt;
}
.recipe-grid {
  display: grid;
  grid-template-columns: 1.15in 1fr;
  gap: 8pt;
  align-items: start;
}
.recipe-media img.folio {
  width: 100%;
  height: 1.28in;
  object-fit: cover;
  border-radius: 3pt;
  border: 0.6pt solid #9c8b6e;
  display: block;
  margin-bottom: 3.5pt;
}
.recipe-crops {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 2pt;
}
.recipe-crop-item {
  text-align: center;
  font-family: var(--sans);
  font-size: 5.5pt;
  color: var(--muted);
  line-height: 1.12;
}
.recipe-crop-item img {
  width: 100%;
  height: 0.34in;
  object-fit: cover;
  border-radius: 2pt;
  border: 0.4pt solid #b2a286;
  display: block;
  margin-bottom: 1.5pt;
}
.recipe-intro {
  margin: 0 0 3.5pt;
  font-size: 7.9pt;
  line-height: 1.30;
  color: var(--ink-soft);
}
.recipe-metrics {
  font-family: var(--mono);
  font-size: 6.5pt;
  color: var(--navy);
  background: #f1f4f9;
  padding: 1.5pt 5.5pt;
  border-radius: 3pt;
  display: inline-block;
  margin-bottom: 3.5pt;
}
.recipe-steps {
  margin: 0 0 4pt 11pt;
  padding: 0;
  font-size: 7.65pt;
  line-height: 1.28;
  list-style: disc;
}
.recipe-steps li { margin-bottom: 1.9pt; }
.guild-glimpse {
  background: var(--gold-bg);
  border: 0.6pt solid #e2c58a;
  border-left: 3pt solid var(--gold);
  border-radius: 3pt;
  padding: 3.8pt 6.5pt;
  font-family: var(--sans);
  font-size: 7.25pt;
  line-height: 1.28;
  color: #5a3a0b;
}

/* ---- WHAT IS STILL SECRET, AI DISCLOSURE & CREDITS (PAGE 5) ---- */
.secret-box {
  background: linear-gradient(180deg, #faf7ef 0%, #ffffff 100%);
  border: 0.9pt solid var(--border);
  border-left: 3.5pt solid var(--navy);
  border-radius: 5pt;
  padding: 5.2pt 8.2pt;
  margin-bottom: 4.5pt;
  break-inside: avoid;
}
.secret-box p {
  margin: 0 0 3.0pt;
  font-size: 7.75pt;
  line-height: 1.29;
}
.secret-box p:last-child { margin-bottom: 0; }
.secret-box p.lead {
  font-weight: 700;
  color: var(--navy-deep);
  font-size: 8.15pt;
}
.scorecard-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4.5pt;
  margin: 3.5pt 0 4.5pt;
  break-inside: avoid;
}
.score-tile {
  background: #ffffff;
  border: 0.7pt solid var(--border);
  border-top: 2pt solid var(--emerald);
  border-radius: 4pt;
  padding: 3.6pt 6.5pt;
  font-family: var(--sans);
  font-size: 7.05pt;
  font-weight: 700;
  color: var(--navy);
  line-height: 1.22;
}
.quest-callout {
  background: linear-gradient(90deg, var(--gold-bg) 0%, #fffdf6 100%);
  border: 0.8pt solid #dbb978;
  border-left: 3.5pt solid var(--gold);
  border-radius: 4.5pt;
  padding: 4.2pt 7.5pt;
  margin-bottom: 4.5pt;
  font-family: var(--sans);
  font-size: 7.2pt;
  line-height: 1.26;
  color: #4f340a;
  break-inside: avoid;
}
.folio-strip-banner {
  background: #172334;
  border-radius: 4.5pt;
  padding: 4pt 6pt 3.2pt;
  margin-bottom: 4.5pt;
  border: 0.7pt solid #8a7859;
  break-inside: avoid;
}
.folio-strip-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 4.5pt;
  margin-bottom: 2.2pt;
}
.folio-strip-item {
  text-align: center;
  font-family: var(--sans);
  font-size: 5.8pt;
  color: #efe5cf;
}
.folio-strip-item img {
  width: 100%;
  height: 0.56in;
  object-fit: cover;
  border-radius: 2pt;
  border: 0.5pt solid #9c8b6e;
  display: block;
  margin-bottom: 1.5pt;
}
.folio-strip-cap {
  font-family: var(--sans);
  font-size: 5.9pt;
  color: #d8ccb3;
  text-align: center;
}
.ai-qs-box {
  background: linear-gradient(180deg, #f3f5fc 0%, #ffffff 100%);
  border: 0.85pt solid #adb9d8;
  border-left: 3.5pt solid #393282;
  border-radius: 4.5pt;
  padding: 5pt 7.5pt;
  margin-bottom: 4.5pt;
  break-inside: avoid;
}
.ai-qs-box h3 {
  margin: 0 0 3.2pt;
  font-family: var(--sans);
  font-size: 7.75pt;
  font-weight: 800;
  letter-spacing: 0.01em;
  color: #24215a;
}
.ai-qs-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4pt;
}
.ai-qs-item {
  background: #ffffff;
  border: 0.5pt solid #cdd6ea;
  border-radius: 3pt;
  padding: 3.3pt 5.5pt;
  font-family: var(--sans);
  font-size: 6.45pt;
  line-height: 1.24;
  color: var(--ink);
}
.ai-qs-item strong { color: var(--navy-deep); }
.ai-qs-item code {
  font-family: var(--mono);
  font-size: 6.1pt;
  background: #eff2f8;
  color: var(--navy);
  padding: 0 1.8pt;
  border-radius: 1.5pt;
  white-space: nowrap;
}
.qs-footer-card {
  background: var(--navy-deep);
  color: #f3ecdc;
  border-radius: 4.5pt;
  padding: 5.8pt 8.5pt;
  font-family: var(--sans);
  font-size: 6.75pt;
  line-height: 1.26;
  border-top: 2.2pt solid var(--gold-bright);
  break-inside: avoid;
}
.qs-footer-card h3 {
  margin: 0 0 2.8pt;
  font-size: 7.35pt;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #f3ce83;
}
.qs-footer-card p { margin: 0 0 2.3pt; }
.qs-footer-card a { color: #f6d58f; text-decoration: underline; word-break: break-all; }
"""


def build_quick_story_html(data: dict[str, Any], lang: str) -> str:
    """Build gorgeous 4-page illustrated Quick Story HTML for 'en' or 'fr_ca'."""
    is_fr = lang == "fr_ca"
    qs = data["quick_story"][lang]
    html_lang = "fr-CA" if is_fr else "en"
    intro = qs["intro"]
    credits = qs["credits"]
    secret = qs["still_secret"]

    analogy_lbl = "Image simple :" if is_fr else "Everyday analogy:"
    proof_lbl = "Preuve vérifiée :" if is_fr else "Verified proof:"
    colon = " :" if is_fr else ":"
    scorecard_lbl = "Le bilan honnête en chiffres exacts" if is_fr else "The Exact Honest Scorecard"
    credits_banner_lbl = (
        "Crédits officiels et remerciements — Bibliothèque Beinecke, Université Yale"
        if is_fr
        else "Official Credits & Attribution — Beinecke Library, Yale University"
    )
    plate_caption = (
        "Planches illustrées de lecture humaine et recettes étoilées du cahier 20 (Beinecke MS 408, Bibliothèque Beinecke, Université Yale)."
        if is_fr
        else "Illustrated human reading spread and Quire-20 starred recipes (Beinecke MS 408, Beinecke Rare Book and Manuscript Library, Yale University)."
    )
    manuscript_short = (
        "Beinecke MS 408, Bibliothèque Beinecke, Université Yale."
        if is_fr
        else "Beinecke MS 408, Yale Beinecke Library."
    )

    intro_paras_html = "\n".join(f"<p>{_format_inline_italics(p)}</p>" for p in intro["paragraphs"])

    # Discovery cards (split cleanly: Cards 1–3 on Page 2, Cards 4–5 on top of Page 3, or compactly all 5!)
    def _disc_card(d: dict[str, Any]) -> str:
        return f"""
        <div class="discovery-card">
          <div class="discovery-media">
            <img src="{_esc(d['image'])}" alt="{_esc(d['title'])}" />
            <div class="cap">{_esc(d['image_caption'])}</div>
          </div>
          <div class="discovery-body">
            <div class="discovery-top">
              <span class="discovery-num">{d['num']}</span>
              <span class="discovery-badge">{_esc(d['badge'])}</span>
            </div>
            <h3>{_esc(d['title'])}</h3>
            <div class="discovery-analogy"><strong>{_esc(analogy_lbl)}</strong> {_esc(d['analogy'])}</div>
            <p class="story">{_format_inline_italics(d['story'])}</p>
            <div class="proof-pill">{_esc(proof_lbl)} {_esc(d['proof_pill'])}</div>
          </div>
        </div>
        """

    disc_123_html = "\n".join(_disc_card(d) for d in qs["discoveries"][:3])
    disc_45_html = "\n".join(_disc_card(d) for d in qs["discoveries"][3:])

    five_strip_items = (
        [
            ("../atlas/assets/thumbs/S100.jpg", "Folio 50r · Herbier"),
            ("../atlas/assets/thumbs/S133.jpg", "Folio 72v · Roue"),
            ("../atlas/assets/thumbs/S136.jpg", "Folio 75r · Bains"),
            ("../atlas/assets/thumbs/S163.jpg", "88v–89r · Pots"),
            ("../atlas/assets/thumbs/S200.jpg", "Folio 113r · Recettes"),
        ]
        if is_fr
        else [
            ("../atlas/assets/thumbs/S100.jpg", "Folio 50r · Herbal"),
            ("../atlas/assets/thumbs/S133.jpg", "Folio 72v · Wheel"),
            ("../atlas/assets/thumbs/S136.jpg", "Folio 75r · Baths"),
            ("../atlas/assets/thumbs/S163.jpg", "88v–89r · Jars"),
            ("../atlas/assets/thumbs/S200.jpg", "Folio 113r · Recipes"),
        ]
    )
    five_strip_html = "\n".join(
        f'<div class="folio-strip-item"><img src="{src}" alt="{_esc(lbl)}" /><span>{_esc(lbl)}</span></div>'
        for src, lbl in five_strip_items
    )
    five_acts_plate_cap = (
        "Les cinq actes illustrés de Beinecke MS 408 — herbes, roues, bains, pots et recettes (Bibliothèque Beinecke, Université Yale)."
        if is_fr
        else "All five illustrated acts of Beinecke MS 408 — herbs, wheels, baths, jars, and starred recipes (Beinecke Library, Yale University)."
    )
    disc_cont_heading = (
        "2. Cinq découvertes étonnantes (suite — découvertes 4 et 5)"
        if is_fr
        else "2. Five Amazing Things We Proved (Discoveries 4 & 5)"
    )

    def _fmt_recipe_step(st: str) -> str:
        m = re.match(r"^((?:Step|Étape)\s+\d+\s*\([^)]+\)\s*:)(.*)$", st)
        if m:
            return f"<strong>{_esc(m.group(1))}</strong>{_format_inline_italics(m.group(2))}"
        return _format_inline_italics(st)

    def _recipe_card(r: dict[str, Any]) -> str:
        steps_li = "\n".join(f"<li>{_fmt_recipe_step(st)}</li>" for st in r["steps"])
        crops_html = "\n".join(
            f'<div class="recipe-crop-item"><img src="{_esc(c["src"])}" alt="{_esc(c["label"])}" />'
            f'<span>{_esc(c["label"])}</span></div>'
            for c in r["inline_crops"][:3]
        )
        return f"""
        <div class="recipe-card">
          <div class="recipe-head">
            <h3>{_esc(r['title'])}</h3>
            <span class="recipe-star-tag">{_esc(r['star_label'])}</span>
          </div>
          <div class="recipe-grid">
            <div class="recipe-media">
              <img class="folio" src="{_esc(r['image'])}" alt="{_esc(r['recipe_id'])} Folio {_esc(r['folio'])}" />
              <div class="recipe-crops">{crops_html}</div>
            </div>
            <div>
              <div class="recipe-metrics">{_esc(r['metrics_pill'])}</div>
              <p class="recipe-intro">{_format_inline_italics(r['intro'])}</p>
              <ul class="recipe-steps">{steps_li}</ul>
              <div class="guild-glimpse">{_format_inline_italics(r['guild_glimpse'])}</div>
            </div>
          </div>
        </div>
        """

    recipes_html = "\n".join(_recipe_card(r) for r in qs["recipes"])
    secret_paras_html = "\n".join(f"<p>{_format_inline_italics(p)}</p>" for p in secret["body_paragraphs"])
    score_tiles_html = "\n".join(f'<div class="score-tile">{_esc(kf)}</div>' for kf in secret["key_facts"])
    ai_block = data["ai_transparency"][lang]
    ai_qs_items_html = "\n".join(
        f'<div class="ai-qs-item"><strong>{_esc(p["heading"])}{colon}</strong> {_format_inline_italics(p["body"])}</div>'
        for p in ai_block["pillars"]
    )
    an_block = data["author_note"][lang]
    an_qs_paras_html = "\n".join(f"<p>{_esc(p)}</p>" for p in an_block["paragraphs"])

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(qs['title'])}</title>
  <style>{QUICK_STORY_CSS}</style>
</head>
<body>
<article class="sheet">

  <!-- ==================== PAGE 1: MASTHEAD & INTRO ==================== -->
  <section id="qs-intro">
    <div class="qs-masthead">
      <div class="qs-kicker-row">
        <span>{_esc(qs['kicker'])}</span>
        <span class="qs-time-pill">{_esc(qs['reading_time'])}</span>
      </div>
      <h1>{_esc(qs['title'])}</h1>
      <p class="qs-subtitle">{_esc(qs['subtitle'])}</p>
      <div class="qs-tagline">{_esc(qs['tagline'])}</div>
    </div>

    <div class="qs-credit-strip">
      <div class="qs-credit-pill">
        <strong>{_esc(credits['direction_heading'])}{colon}</strong><br/>
        {_esc(credits['direction_text'])}
      </div>
      <div class="qs-credit-pill yale">
        <strong>{_esc(credits['yale_heading'])}{colon}</strong><br/>
        {_esc(credits['manuscript_line'])}
      </div>
    </div>

    <div class="qs-sec-head" style="margin-top:6pt;">
      <h2>{_esc(intro['heading'])}</h2>
    </div>

    <div class="qs-intro-grid">
      <div class="qs-intro-text">
        <p class="lead">{_format_inline_italics(intro['lead'])}</p>
        {intro_paras_html}
      </div>
      <div class="qs-hero-card">
        <img class="main-folio" src="{_esc(intro['hero_image'])}" alt="Folio 50r — Beinecke MS 408" />
        <div class="qs-mini-gallery">
          <img src="../atlas/assets/thumbs/S136.jpg" alt="Folio 75r" />
          <img src="../atlas/assets/thumbs/S159.jpg" alt="Foldout 85v-86r" />
          <img src="../atlas/assets/thumbs/S163.jpg" alt="Foldout 88v-89r" />
          <img src="../atlas/assets/thumbs/S200.jpg" alt="Folio 113r" />
        </div>
        <p class="qs-hero-cap">{_esc(intro['hero_caption'])}</p>
      </div>
    </div>

    <div class="qs-verdict-box">
      <h3>{_esc(intro['callout_title'])}</h3>
      <p>{_format_inline_italics(intro['callout_body'])}</p>
    </div>

    <div class="qs-author-note">
      <div class="qs-author-note-head">
        <h3>{_esc(an_block['title'])}</h3>
        <span>{_esc(an_block['kicker'])}</span>
      </div>
      <div class="qs-author-note-cols">
        {an_qs_paras_html}
      </div>
      <div class="qs-author-note-footer">
        <strong>{_esc(an_block['closing'])}</strong>
        <em>&mdash; {_esc(an_block['signature'])}</em>
      </div>
    </div>
  </section>

  <!-- ==================== PAGE 2: DISCOVERIES 1–3 ==================== -->
  <section id="qs-discoveries-a" class="page-break">
    <div class="qs-sec-head" style="margin-top:0;">
      <h2>{_esc(qs['discoveries_heading'])}</h2>
    </div>
    <p class="qs-sec-intro">{_esc(qs['discoveries_intro'])}</p>
    {disc_123_html}
  </section>

  <!-- ==================== PAGE 3: DISCOVERIES 4–5 + 5-SECTION PLATE ==================== -->
  <section id="qs-discoveries-b" class="page-break">
    <div class="qs-sec-head" style="margin-top:0;">
      <h2>{_esc(disc_cont_heading)}</h2>
    </div>
    {disc_45_html}

    <div class="qs-plate-banner tall" style="margin-top:8pt;">
      <img src="plates/v19_voynich_5section_human_reading_spread.png" alt="Beinecke MS 408 Five-Section Spread" />
      <div class="cap">{_esc(five_acts_plate_cap)}</div>
    </div>
  </section>

  <!-- ==================== PAGE 4: TWO REAL VOYNICH RECIPES ==================== -->
  <section id="qs-recipes" class="page-break">
    <div class="qs-sec-head" style="margin-top:0;">
      <h2>{_esc(qs['recipes_heading'])}</h2>
    </div>
    <p class="qs-sec-intro">{_esc(qs['recipes_intro'])}</p>

    <div class="qs-plate-banner">
      <img src="plates/v19_starred_recipes_human_vs_guild_reading.png" alt="Beinecke MS 408 Starred Recipes" />
      <div class="cap">{_esc(plate_caption)}</div>
    </div>

    {recipes_html}
  </section>

  <!-- ==================== PAGE 5: WHAT IS STILL SECRET & CREDITS ==================== -->
  <section id="qs-secret" class="page-break">
    <div class="qs-sec-head" style="margin-top:0;">
      <h2>{_esc(secret['heading'])}</h2>
    </div>

    <div class="secret-box">
      <p class="lead">{_format_inline_italics(secret['lead'])}</p>
      {secret_paras_html}
    </div>

    <div class="qs-sec-head" style="margin-top:4pt;margin-bottom:3.5pt;">
      <h2 style="font-size:10.6pt;">{_esc(scorecard_lbl)}</h2>
    </div>
    <div class="scorecard-grid">
      {score_tiles_html}
    </div>

    <div class="quest-callout">
      {_format_inline_italics(secret['archival_quest'])}
    </div>

    <div class="folio-strip-banner">
      <div class="folio-strip-grid">{five_strip_html}</div>
      <div class="folio-strip-cap">{_esc(manuscript_short)}</div>
    </div>

    <div class="ai-qs-box">
      <h3>{_esc(ai_block['title'])}</h3>
      <div class="ai-qs-grid">{ai_qs_items_html}</div>
    </div>

    <footer class="qs-footer-card">
      <h3>{_esc(credits_banner_lbl)}</h3>
      <p><strong>{_esc(credits['direction_heading'])}{colon}</strong> {_esc(credits['direction_text'])}</p>
      <p><strong>{_esc(credits['yale_heading'])}{colon}</strong> {_esc(credits['manuscript_line'])}</p>
      <p>{_esc(credits['yale_text'])}</p>
      <p style="margin-bottom:0;"><strong>URL{colon}</strong> <a href="{_esc(credits['url'])}">{_esc(credits['url'])}</a></p>
    </footer>
  </section>

</article>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 2. FULL CANADIAN FRENCH FLAGSHIP ILLUSTRATED REPORT (22–30 US LETTER PAGES)
# ---------------------------------------------------------------------------

REPORT_FR_CSS = """
@page {
  size: letter;
  margin: 0.48in 0.50in 0.50in 0.50in;
}
:root {
  --ink: #1a202c;
  --ink-soft: #4a5568;
  --muted: #64748b;
  --navy: #1b365d;
  --navy-deep: #132744;
  --emerald: #1e563f;
  --emerald-bg: #f3f8f5;
  --gold: #9a732e;
  --gold-bg: #fcf9f2;
  --indigo: #2e3f68;
  --indigo-bg: #f4f6fa;
  --crimson: #8b2c2c;
  --crimson-bg: #fdf5f5;
  --teal: #1e5466;
  --teal-bg: #f2f7f9;
  --parchment: #faf8f4;
  --parchment-deep: #f4f0e6;
  --line: #e2dcd0;
  --line-cool: #d8dee8;
  --serif: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
  --sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
  --mono: "SF Mono", Menlo, Consolas, monospace;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #e8e2d5;
  color: var(--ink);
  font-family: var(--serif);
  font-size: 9.05pt;
  line-height: 1.40;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
.book {
  max-width: 8.5in;
  margin: 18px auto;
  background: #ffffff;
  padding: 0.46in 0.50in;
  box-shadow: 0 12px 38px rgba(15, 31, 54, 0.18);
}
@media print {
  html, body { background: #ffffff; }
  .book { max-width: none; margin: 0; padding: 0; box-shadow: none; }
}

/* ---- COVER PAGE ---- */
.cover-page {
  min-height: 9.95in;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: #faf8f4;
  border: 1pt solid #d8d0c1;
  border-top: 3pt solid var(--navy);
  padding: 19pt 21pt 17pt;
  page-break-after: always;
  break-after: page;
}
.cover-masthead {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8pt;
  border-bottom: 0.9pt solid #dfd7c7;
  padding-bottom: 7pt;
  font-family: var(--sans);
  font-size: 6.5pt;
  font-weight: 700;
  letter-spacing: 0.055em;
  text-transform: uppercase;
  color: var(--ink-soft);
  white-space: nowrap;
}
.cover-pill {
  background: #ffffff;
  color: var(--navy);
  border: 0.7pt solid #cfd7e3;
  padding: 2pt 7pt;
  border-radius: 2pt;
  font-size: 6.4pt;
  white-space: nowrap;
}
.cover-title-block { margin: 11pt 0 7pt; }
.cover-kicker {
  font-family: var(--sans);
  font-size: 8.2pt;
  font-weight: 800;
  letter-spacing: 0.10em;
  text-transform: uppercase;
  color: var(--gold);
  margin: 0 0 5pt;
}
h1.cover-title {
  margin: 0 0 7pt;
  font-family: var(--serif);
  font-size: 20pt;
  line-height: 1.15;
  font-weight: 700;
  color: var(--navy-deep);
  letter-spacing: -0.012em;
}
.cover-subtitle {
  margin: 0;
  font-family: var(--serif);
  font-style: italic;
  font-size: 10.3pt;
  line-height: 1.36;
  color: var(--ink-soft);
}
.cover-gallery {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 5pt;
  margin: 9pt 0 5pt;
  padding: 7pt;
  background: #1a2434;
  border-radius: 4pt;
}
.cover-thumb {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2.5pt;
}
.cover-thumb img {
  width: 100%;
  height: 1.15in;
  object-fit: cover;
  border-radius: 2pt;
  border: 0.6pt solid #8a7859;
  display: block;
}
.cover-thumb span {
  font-family: var(--sans);
  font-size: 6.3pt;
  color: #efe5cf;
  text-align: center;
}
.cover-gallery-credit {
  font-family: var(--sans);
  font-size: 6.8pt;
  color: var(--muted);
  text-align: center;
  margin: 0 0 8pt;
}
.cover-verdict-summary {
  background: #ffffff;
  border: 0.8pt solid var(--line);
  border-left: 3.5pt solid var(--emerald);
  padding: 7.5pt 10.5pt;
  margin: 4pt 0 8pt;
  font-size: 8.75pt;
  line-height: 1.40;
}
.cover-verdict-summary strong { color: var(--navy); }
.cover-kpi-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 6pt;
  margin: 0 0 9pt;
}
.cover-kpi {
  background: #ffffff;
  border: 0.7pt solid var(--line);
  border-top: 2.2pt solid var(--navy);
  border-radius: 3pt;
  padding: 5pt 4pt;
  text-align: center;
}
.cover-kpi .val {
  font-family: var(--mono);
  font-size: 9.5pt;
  font-weight: 800;
  color: var(--navy);
}
.cover-kpi .lbl {
  font-family: var(--sans);
  font-size: 6.6pt;
  color: var(--ink-soft);
  margin-top: 2pt;
  line-height: 1.2;
}
.cover-credits-wrap {
  display: flex;
  flex-direction: column;
  gap: 6pt;
}
.direction-banner {
  background: var(--navy);
  color: #ffffff;
  padding: 7pt 11pt;
  border-radius: 3pt;
  font-family: var(--sans);
  font-size: 8.6pt;
  font-weight: 700;
  text-align: center;
  letter-spacing: 0.015em;
}
.archival-credit-box {
  background: var(--parchment-deep);
  border: 0.9pt solid #b89f6d;
  border-radius: 3pt;
  padding: 7pt 10pt;
  font-family: var(--sans);
  font-size: 7.4pt;
  line-height: 1.34;
  color: var(--ink);
}
.archival-credit-box strong { color: var(--navy); }
.archival-credit-box a { color: var(--navy); text-decoration: underline; word-break: break-all; }

/* ---- CHAPTER HEADERS & EDITORIAL TYPOGRAPHY ---- */
.chapter-break {
  page-break-before: always;
  break-before: page;
}
.chapter-banner {
  background: linear-gradient(90deg, var(--parchment) 0%, #ffffff 100%);
  border-top: 2.2pt solid var(--navy);
  border-bottom: 0.8pt solid var(--line);
  padding: 6.5pt 10pt 6pt;
  margin: 2pt 0 7.5pt;
  break-after: avoid;
  page-break-after: avoid;
}
.chapter-kicker {
  font-family: var(--sans);
  font-size: 7.1pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.09em;
  color: var(--gold);
  margin: 0 0 2pt;
}
h2.chapter-title {
  margin: 0;
  font-family: var(--serif);
  font-size: 14pt;
  line-height: 1.18;
  font-weight: 700;
  color: var(--navy-deep);
}
.chapter-deck {
  margin: 3pt 0 0;
  font-family: var(--sans);
  font-size: 8.0pt;
  color: var(--ink-soft);
  line-height: 1.31;
}
h3.sub-head {
  margin: 8pt 0 3.5pt;
  font-family: var(--sans);
  font-size: 9.3pt;
  font-weight: 800;
  color: var(--navy);
  border-left: 2.8pt solid var(--emerald);
  padding-left: 6pt;
  break-after: avoid;
  page-break-after: avoid;
}
p {
  margin: 0 0 4.5pt;
  text-align: justify;
  hyphens: auto;
}
p.lead {
  font-size: 9.65pt;
  line-height: 1.43;
  color: #151c27;
}
p.lead::first-letter {
  font-size: 21pt;
  float: left;
  line-height: 0.86;
  padding-right: 4pt;
  padding-top: 2pt;
  font-weight: 700;
  color: var(--navy);
}
ul, ol {
  margin: 2.5pt 0 4.5pt 14pt;
  padding: 0;
}
li {
  margin-bottom: 1.8pt;
  text-align: justify;
}
code {
  font-family: var(--mono);
  font-size: 7.7pt;
  background: #f2f4f8;
  color: var(--navy);
  padding: 0.5pt 2.5pt;
  border-radius: 2pt;
}

/* ---- BADGES & CALLOUTS ---- */
.badge {
  display: inline-block;
  font-family: var(--sans);
  font-size: 6.6pt;
  font-weight: 800;
  letter-spacing: 0.03em;
  padding: 1pt 4.5pt;
  border-radius: 2.5pt;
  vertical-align: middle;
  white-space: nowrap;
}
.badge.t1 { background: var(--emerald-bg); color: var(--emerald); border: 0.5pt solid #8bc9b0; }
.badge.t2 { background: var(--indigo-bg); color: var(--indigo); border: 0.5pt solid #b5b0e4; }
.badge.t3 { background: var(--gold-bg); color: var(--gold); border: 0.5pt solid #e0be7c; }
.badge.refuted { background: var(--crimson-bg); color: var(--crimson); border: 0.5pt solid #e3a7a6; }
.badge.teal { background: var(--teal-bg); color: var(--teal); border: 0.5pt solid #96cbd9; }

.pull-quote {
  background: var(--parchment);
  border-left: 3.2pt solid var(--gold);
  border-top: 0.5pt solid var(--line);
  border-right: 0.5pt solid var(--line);
  border-bottom: 0.5pt solid var(--line);
  padding: 5.5pt 9pt;
  margin: 4.5pt 0 5.5pt;
  font-style: italic;
  font-size: 8.75pt;
  line-height: 1.36;
  color: var(--navy-deep);
  break-inside: avoid;
}
.callout {
  background: var(--emerald-bg);
  border: 0.6pt solid #9ad3bc;
  border-left: 3.2pt solid var(--emerald);
  border-radius: 3pt;
  padding: 5.5pt 8.5pt;
  margin: 4.5pt 0 5.5pt;
  font-size: 8.1pt;
  line-height: 1.34;
  break-inside: avoid;
}
.callout.gold {
  background: var(--gold-bg);
  border-color: #e2c58a;
  border-left-color: var(--gold);
}
.callout.navy {
  background: #f4f7fb;
  border-color: #c2cfe0;
  border-left-color: var(--navy);
}
.callout h4 {
  margin: 0 0 3pt;
  font-family: var(--sans);
  font-size: 8.2pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--navy);
}
.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 7.5pt;
  margin: 4pt 0 5.5pt;
  break-inside: avoid;
}
.card-box {
  background: #fbfcfd;
  border: 0.6pt solid var(--line-cool);
  border-radius: 3pt;
  padding: 5.5pt 7.5pt;
  font-size: 7.9pt;
  line-height: 1.32;
}
.card-box p, .card-box li { text-align: left; hyphens: none; }
.card-box.yes { border-top: 2.2pt solid var(--emerald); background: #f8fdfb; }
.card-box.no { border-top: 2.2pt solid var(--crimson); background: #fefafa; }
.card-box h4 {
  margin: 0 0 4pt;
  font-family: var(--sans);
  font-size: 8.3pt;
  font-weight: 800;
  color: var(--navy);
}

/* ---- TABLES ---- */
table.data-table {
  width: 100%;
  border-collapse: collapse;
  margin: 4.5pt 0 6pt;
  font-family: var(--sans);
  font-size: 6.85pt;
  line-height: 1.24;
}
table.data-table thead { display: table-header-group; }
table.data-table tr { break-inside: avoid; }
table.data-table th {
  background: var(--navy);
  color: #ffffff;
  font-weight: 700;
  text-align: left;
  padding: 3pt 4pt;
  border: 0.4pt solid var(--navy);
}
table.data-table td {
  padding: 2.3pt 4pt;
  border-bottom: 0.4pt solid var(--line-cool);
  border-left: 0.3pt solid #e8edf3;
  border-right: 0.3pt solid #e8edf3;
  vertical-align: top;
}
table.data-table tbody tr:nth-child(even) { background: #f9fafc; }
table.data-table th.num, table.data-table td.num {
  text-align: right;
  font-family: var(--mono);
  white-space: nowrap;
}
table.data-table th.ctr, table.data-table td.ctr { text-align: center; }

/* ---- MUSEUM FIGURES ---- */
figure.museum-plate {
  margin: 5pt 0 6pt;
  background: var(--parchment);
  border: 0.7pt solid var(--line);
  border-radius: 3pt;
  padding: 4.5pt 5pt;
  break-inside: avoid;
}
figure.museum-plate img {
  width: 100%;
  height: auto;
  max-height: 2.95in;
  object-fit: contain;
  display: block;
  margin: 0 auto 3.5pt;
  background: #ffffff;
  border: 0.4pt solid #dfd5c2;
}
figure.museum-plate.tall img { max-height: 3.95in; }
figure.museum-plate figcaption {
  font-family: var(--sans);
  font-size: 7.1pt;
  line-height: 1.29;
  color: var(--ink-soft);
  text-align: left;
}
figure.museum-plate figcaption strong { color: var(--navy); }

/* ---- CHAPTER 5 ILLUSTRATED TRANSLATION SPREADS ---- */
.spread-card {
  background: #fffdf9;
  border: 0.8pt solid #cbbda2;
  border-radius: 4pt;
  padding: 5pt 6.5pt;
  margin: 4.5pt 0 5pt;
  break-inside: avoid;
}
.spread-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 6pt;
  border-bottom: 0.7pt solid var(--line);
  padding-bottom: 2.5pt;
  margin-bottom: 4pt;
}
.spread-title {
  font-family: var(--sans);
  font-size: 8.15pt;
  font-weight: 800;
  color: var(--navy);
}
.spread-meta {
  font-family: var(--mono);
  font-size: 6.5pt;
  color: var(--muted);
  white-space: nowrap;
}
.spread-body {
  display: grid;
  grid-template-columns: 1.15in 1fr;
  gap: 6pt;
  align-items: start;
}
.spread-visuals {
  display: flex;
  flex-direction: column;
  gap: 3pt;
}
.spread-visuals img.folio-thumb {
  width: 100%;
  height: 1.28in;
  object-fit: cover;
  border-radius: 2.5pt;
  border: 0.6pt solid #9c8d71;
  display: block;
}
.mini-strip {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2pt;
}
.mini-item img.mini-crop {
  width: 100%;
  height: 0.30in;
  object-fit: cover;
  border-radius: 1.5pt;
  border: 0.4pt solid #b2a286;
  display: block;
}
.mini-credit {
  font-family: var(--sans);
  font-size: 5.7pt;
  color: var(--muted);
  line-height: 1.18;
}
.spread-tracks {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 5.5pt;
}
.track-box {
  border-radius: 3pt;
  padding: 4pt 5.5pt;
  font-size: 7.15pt;
  line-height: 1.30;
}
.track-box.t1-box {
  background: var(--emerald-bg);
  border: 0.5pt solid #9fd4be;
  border-left: 2.4pt solid var(--emerald);
}
.track-box.t3-box {
  background: var(--gold-bg);
  border: 0.5pt solid #e2c58a;
  border-left: 2.4pt solid var(--gold);
}
.track-box h5 {
  margin: 0 0 2.5pt;
  font-family: var(--sans);
  font-size: 6.6pt;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.track-box.t1-box h5 { color: var(--emerald); }
.track-box.t3-box h5 { color: var(--gold); }
.track-box p { margin: 0 0 3pt; text-align: left; hyphens: none; }
.track-box .stat-line {
  font-family: var(--mono);
  font-size: 6.3pt;
  color: var(--ink-soft);
  margin-top: 2pt;
}
.terms-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 2.5pt;
  margin-top: 2.5pt;
}
.term-pill {
  font-family: var(--sans);
  font-size: 6.2pt;
  background: #ffffff;
  border: 0.4pt solid #d8bc82;
  border-radius: 2pt;
  padding: 0.8pt 3pt;
  color: #5b3c0b;
}
.ai-disclosure-box {
  background: linear-gradient(180deg, #f4f6fc 0%, #ffffff 100%);
  border: 0.9pt solid #aebbd8;
  border-left: 3.4pt solid var(--indigo);
  border-radius: 4pt;
  padding: 6.5pt 8.5pt;
  margin: 5pt 0 7pt;
  break-inside: avoid;
}
.ai-disclosure-lead {
  font-family: var(--sans);
  font-size: 7.45pt;
  line-height: 1.31;
  color: var(--ink-soft);
  margin: 0 0 5pt;
  text-align: left;
  hyphens: none;
}
.ai-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 5.5pt;
  margin-bottom: 5pt;
}
.ai-card {
  background: #ffffff;
  border: 0.55pt solid #cdd6ea;
  border-top: 2pt solid var(--indigo);
  border-radius: 3pt;
  padding: 4.5pt 6.5pt;
  font-family: var(--sans);
  font-size: 7.1pt;
  line-height: 1.29;
  color: var(--ink);
}
.ai-card h4 {
  margin: 0 0 2.5pt;
  font-size: 7.3pt;
  font-weight: 800;
  color: var(--navy-deep);
}
.ai-card p {
  margin: 0;
  text-align: left;
  hyphens: none;
}
.ai-card code {
  white-space: nowrap;
}
.ai-verdict-bar {
  background: var(--emerald-bg);
  border: 0.6pt solid #92cdb5;
  border-left: 2.8pt solid var(--emerald);
  border-radius: 3pt;
  padding: 4pt 7pt;
  font-family: var(--sans);
  font-size: 7.2pt;
  line-height: 1.29;
  color: #124432;
  text-align: left;
}
.author-note-box {
  background: linear-gradient(180deg, #fbf6ea 0%, #f7efe0 100%);
  border: 1pt solid #cbb78e;
  border-left: 4pt solid var(--gold);
  border-radius: 4.5pt;
  padding: 9pt 12pt 8.5pt;
  margin: 0 0 11pt;
  break-inside: avoid;
  page-break-inside: avoid;
}
.author-note-kicker {
  font-family: var(--sans);
  font-size: 6.9pt;
  font-weight: 800;
  letter-spacing: 0.10em;
  text-transform: uppercase;
  color: var(--gold);
  margin: 0 0 2pt;
}
.author-note-box h3 {
  margin: 0 0 6pt;
  font-family: var(--serif);
  font-size: 12.2pt;
  color: var(--navy-deep);
  border-bottom: 0.6pt solid #d9c8a5;
  padding-bottom: 3.5pt;
}
.author-note-box p {
  margin: 0 0 4.5pt;
  font-family: var(--serif);
  font-size: 8.4pt;
  line-height: 1.37;
  color: #262c36;
  text-align: left;
  hyphens: none;
}
.author-note-closing {
  margin: 6pt 0 0;
  padding-top: 5pt;
  border-top: 0.6pt dashed #ccb892;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6pt;
  font-family: var(--serif);
  font-size: 8.7pt;
  color: var(--navy-deep);
}
.author-note-sig {
  font-style: italic;
  color: var(--ink-soft);
  white-space: nowrap;
}
.report-colophon {
  margin-top: 9pt;
  padding-top: 6pt;
  border-top: 1.2pt solid var(--navy);
  font-family: var(--sans);
  font-size: 7.0pt;
  color: var(--muted);
  display: flex;
  justify-content: space-between;
  gap: 8pt;
}
"""


def _badge_for_tone(label: str, tone: str) -> str:
    cls_map = {"forest": "t1", "indigo": "t2", "crimson": "refuted", "teal": "teal", "gold": "t3"}
    return f'<span class="badge {cls_map.get(tone, "t1")}">{_esc(label)}</span>'


def build_flagship_report_fr_html(data: dict[str, Any]) -> str:
    """Build full Canadian French (fr-CA) Flagship Illustrated Report HTML (22–30 US Letter pages)."""
    meta = data["metadata"]
    vm = meta["verified_metrics"]
    corp = vm["corpus"]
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
    attr_fr = meta["attribution_fr_ca"]
    today_str = meta["release_date"]

    plates_by_num = {pl["fig_num"]: pl for pl in data["plates_14"]}
    passages_by_id = {p["passage_id"]: p for p in data["passages_18"]}

    def _plate_fr(fig_num: str, tall: bool = False) -> str:
        pl = plates_by_num[fig_num]
        fr = pl["fr_ca"]
        cls = "museum-plate tall" if tall else "museum-plate"
        return (
            f'<figure class="{cls}">'
            f'<img src="{_esc(pl["pub_rel"])}" alt="Figure {pl["fig_num"]} : {_esc(fr["title"])}" />'
            f'<figcaption><strong>Figure {pl["fig_num"]} · {_esc(fr["title"])}.</strong> '
            f'{_esc(fr["caption"])}</figcaption>'
            f"</figure>"
        )

    def _spread_card_fr(p: dict[str, Any]) -> str:
        fr = p["fr_ca"]
        m = p["t1_metrics"]
        u = p["t3_uncertainty"]
        minis_html = "".join(
            f'<div class="mini-item"><img class="mini-crop" src="{_esc(ing["mini_rel"])}" '
            f'alt="{_esc(ing["short_caption_fr_ca"])}" /></div>'
            for ing in p["ingredients"][:4]
        )
        n_w = int(m["n_clean_words"])
        n_v = int(m["n_qo_verbs"])
        n_th = int(m["n_thermal_ops"])
        w_lbl = _fr_plural(n_w, "mot", "mots")
        v_lbl = _fr_plural(n_v, "verbe d'action", "verbes d'action")
        th_lbl = _fr_plural(n_th, "op. therm.", "op. therm.")
        if p["passage_type"] == "starred_recipe":
            reps = m.get("doubled_repeats") or []
            extra_rep = (" · Doublé : " + ", ".join(r["pair"] for r in reps)) if reps else ""
            stat_b = f"{n_w} {w_lbl} · {n_v} {v_lbl} · {n_th} {th_lbl} · {fr['star_color']}{extra_rep}"
            meta_badge = f"{p['recipe_id']} · Folio {p['folio']} ({p['scan_id']}) · {fr['protocol_family']}"
        else:
            stat_b = (
                f"{n_w} {w_lbl} · {m['n_lines']} lignes · {n_v} {v_lbl} · {n_th} {th_lbl} · "
                f"{_fmt_fr_num(float(m['pct_t1_cross_act']), 1)} % transversal"
            )
            meta_badge = f"{p['passage_id']} · Folio {p['folio']} ({p['scan_id']}) · {fr['section_title']}"

        terms_html = "".join(
            f'<span class="term-pill"><strong>{_esc(t["display_term"])}</strong> '
            f'({_esc(t["gloss"])}, H={_fmt_fr_num(float(t["equivocation_bits"]), 2)} b)</span>'
            for t in fr["t3_terms"][:4]
        )
        forensic_note = fr["t1_highlights"][0] if fr["t1_highlights"] else ""

        return f"""
<div class="spread-card">
  <div class="spread-header">
    <div class="spread-title">{_esc(fr["title"])}</div>
    <div class="spread-meta">{_esc(meta_badge)}</div>
  </div>
  <div class="spread-body">
    <div class="spread-visuals">
      <img class="folio-thumb" src="{_esc(p['thumb_rel'])}" alt="Beinecke MS 408 Folio {_esc(p['folio'])}" />
      <div class="mini-strip">{minis_html}</div>
      <div class="mini-credit">Beinecke MS 408 (Folio {_esc(p['folio'])}), Bibliothèque Beinecke, Université Yale.</div>
    </div>
    <div class="spread-tracks">
      <div class="track-box t1-box">
        <h5>[T1] Structure opérationnelle prouvée</h5>
        <p>{_format_inline_italics(fr["t1_narrative"])}</p>
        <p><strong>Preuve clé :</strong> {_format_inline_italics(forensic_note)}</p>
        <div class="stat-line">{_esc(stat_b)}</div>
      </div>
      <div class="track-box t3-box">
        <h5>[T3] Surcouche d'atelier vers 1500 (bornée)</h5>
        <p>{_format_inline_italics(fr["t3_reading"])}</p>
        <div class="terms-pills">{terms_html}</div>
        <div class="stat-line">Accord Top-300 : {u["n_top300_matched"]}/{u["n_clean_words"]} ({_fmt_fr_num(float(u["top300_coverage_pct"]), 1)} %) · H moyen = {_fmt_fr_num(float(u["mean_equivocation_bits"]), 2)} bits (~{_fmt_fr_num(float(u["geom_mean_effective_synonyms"]), 1)} équiv.) · Barrière espèces = {_fmt_fr_num(float(u["botanical_automorphism_barrier_bits"]), 2)} bits</div>
      </div>
    </div>
  </div>
</div>
"""

    def _compact_row_fr(p: dict[str, Any]) -> str:
        fr = p["fr_ca"]
        m = p["t1_metrics"]
        u = p["t3_uncertainty"]
        n_w = int(m["n_clean_words"])
        n_v = int(m["n_qo_verbs"])
        n_th = int(m["n_thermal_ops"])
        v_lbl = _fr_plural(n_v, "verbe", "verbes")
        return (
            f"<tr>"
            f'<td class="ctr"><img src="{_esc(p["thumb_rel"])}" alt="Folio {_esc(p["folio"])}" '
            f'style="width:35pt;height:43pt;object-fit:cover;border:0.5pt solid #9c8d71;border-radius:2pt;display:block;margin:0 auto;" /></td>'
            f'<td><strong>{_esc(p["passage_id"])} · Folio {_esc(p["folio"])}</strong><br/>'
            f'<span style="color:#556070;">{_esc(fr["section_title"])}</span><br/>'
            f'<code>{n_w} mots · {n_v} {v_lbl} · {n_th} therm.</code></td>'
            f'<td>{_format_inline_italics(fr["t1_headline"])}</td>'
            f'<td>{_format_inline_italics(fr["t3_reading"])}<br/>'
            f'<span style="font-family:var(--mono);font-size:6.3pt;color:#7a4e0f;">'
            f'H = {_fmt_fr_num(float(u["mean_equivocation_bits"]), 2)} b (~{_fmt_fr_num(float(u["geom_mean_effective_synonyms"]), 1)} équiv., '
            f'{_fmt_fr_num(float(u["top300_coverage_pct"]), 1)} % Top-300 ; espèces verrouillées à 7,14 b)</span></td>'
            f"</tr>"
        )

    # Ink table rows
    ink_rows_html = []
    for row in data["tables"]["ink_forensics"]:
        fr_r = row["fr_ca"]
        tone = row["tone"]
        b_cls = "t1" if tone == "forest" else ("t3" if tone == "gold" else "refuted")
        ink_rows_html.append(
            f"<tr>"
            f"<td><strong>{_esc(fr_r['label'])}</strong></td>"
            f'<td class="ctr"><code>{_esc(row["folio"])}</code></td>'
            f'<td class="num">{_fmt_fr_num(float(row["dm_ink"]), 2)}</td>'
            f'<td class="num">{_fmt_fr_num(float(row["dm_nib"]), 2)}</td>'
            f'<td class="num"><strong>{_fmt_fr_num(float(row["dm_joint"]), 2)}</strong></td>'
            f'<td class="ctr"><span class="badge {b_cls}">{_esc(fr_r["tier"])} · {_esc(fr_r["verdict"])}</span></td>'
            f"</tr>"
        )

    # 5-Act workflow table rows
    workflow_rows_html = []
    for row in data["tables"]["five_act_workflow"]:
        fr_r = row["fr_ca"]
        workflow_rows_html.append(
            f"<tr>"
            f"<td><strong>{_esc(fr_r['stage'])}</strong></td>"
            f'<td><code>{_esc(fr_r["folios"])}</code></td>'
            f'<td class="num"><strong>{_esc(fr_r["op_nom"])}</strong></td>'
            f"<td>{_format_inline_italics(fr_r['role'])}</td>"
            f"</tr>"
        )

    # Chapter 5 spreads
    featured_folio_ids = ["P03", "P06", "P07", "P10", "P11", "P12"]
    companion_folio_ids = ["P01", "P02", "P04", "P05", "P08", "P09", "P13"]
    recipe_ids = ["P14", "P15", "P16", "P17", "P18"]

    featured_folios_html = "\n".join(_spread_card_fr(passages_by_id[pid]) for pid in featured_folio_ids)
    companion_folios_html = "\n".join(_compact_row_fr(passages_by_id[pid]) for pid in companion_folio_ids)
    recipes_spreads_html = "\n".join(_spread_card_fr(passages_by_id[pid]) for pid in recipe_ids)

    # Chapter 6 concordance rows
    conc_rows_html = []
    for pil in data["concordance_10"]:
        fr_p = pil["fr_ca"]
        conc_rows_html.append(
            f"<tr>"
            f'<td class="ctr"><strong>{pil["pillar_num"]:02d}</strong></td>'
            f'<td><strong>{_esc(fr_p["title"])}</strong><br/>'
            f'{_badge_for_tone(fr_p["verdict_badge"], pil["badge_tone"])} '
            f'<span class="badge t3">{_esc(pil["epistemic_tier"])}</span></td>'
            f'<td>{_esc(fr_p["classical_scholarship"])}</td>'
            f'<td><strong>{_esc(fr_p["headline_metric"])}</strong><br/>{_esc(fr_p["convergence_vs_advance"])}</td>'
            f"</tr>"
        )

    # Chapter 6 18-phase detective journey rows
    journey_rows_html = []
    for ph in data["timeline_18"]:
        fr_t = ph["fr_ca"]
        journey_rows_html.append(
            f"<tr>"
            f'<td class="ctr"><strong>P{ph["phase"]:02d}</strong></td>'
            f'<td><strong>{_esc(fr_t["title"])}</strong><br/><span style="color:#646e7d;">{_esc(fr_t["epoch"])}</span></td>'
            f'<td>{_esc(fr_t["breakthrough"])}</td>'
            f'<td>{_esc(fr_t["honest_falsification"])}</td>'
            f'<td class="num">+{ph["tests_added"]} / <strong>{ph["tests_cumulative"]}</strong></td>'
            f"</tr>"
        )

    # Chapter 7 Shannon Equivocation cascade rows
    casc_rows_html = []
    for idx, st in enumerate(data["tables"]["equivocation_stages"]):
        fr_s = st["fr_ca"]
        tr_style = ' style="background:#eef8f3;"' if idx == len(data["tables"]["equivocation_stages"]) - 1 else ""
        casc_rows_html.append(
            f"<tr{tr_style}>"
            f'<td><strong>{_esc(fr_s["stage"])}</strong></td>'
            f'<td>{_esc(fr_s["description"])}</td>'
            f'<td class="num"><strong>{_esc(fr_s["h_tok"])}</strong></td>'
            f'<td class="num">{_esc(fr_s["reduction"])}</td>'
            f'<td class="num"><strong>{_esc(fr_s["act5_lt1"])}</strong></td>'
            f"</tr>"
        )

    # Cover 6 authentic Beinecke MS 408 thumbs (French captions)
    cover_thumbs_fr = [
        ("S004", "Folio 1r · Ouverture"),
        ("S100", "Folio 50r · Plante n° 1"),
        ("S133", "Folio 72v · Roue"),
        ("S136", "Folio 75r · Bains"),
        ("S159", "85v–86r · Rosettes"),
        ("S200", "Folio 113r · Recettes"),
    ]
    cover_thumbs_html = "\n".join(
        f'<div class="cover-thumb">'
        f'<img src="../atlas/assets/thumbs/{sc}.jpg" alt="Beinecke MS 408 {_esc(lbl)}" />'
        f"<span>{_esc(lbl)}</span></div>"
        for sc, lbl in cover_thumbs_fr
    )

    missing_list_str = ", ".join(str(x) for x in corp["missing_folios_list"])
    hand_labels_str = ", ".join(p3["hand_labels"])
    ai_fr = data["ai_transparency"]["fr_ca"]
    ai_fr_cards_html = "\n".join(
        f'<div class="ai-card"><h4>{_esc(pil["heading"])}</h4><p>{_format_inline_italics(pil["body"])}</p></div>'
        for pil in ai_fr["pillars"]
    )
    an_fr = data["author_note"]["fr_ca"]
    an_fr_paras_html = "\n".join(f"      <p>{_esc(p)}</p>" for p in an_fr["paragraphs"])

    return f"""<!DOCTYPE html>
<html lang="fr-CA">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Beinecke MS 408 (Le manuscrit de Voynich) : Étude informatique et forensique indépendante</title>
  <style>{REPORT_FR_CSS}</style>
</head>
<body>
<article class="book">

  <!-- ==================== PAGE COUVERTURE ==================== -->
  <section class="cover-page">
    <div>
      <div class="cover-masthead">
        <span>Publication de recherche en science ouverte &middot; Étude complète (fr-CA)</span>
        <span class="cover-pill">BEINECKE MS 408 &middot; {corp['total_content_scans']} FOLIOS &middot; {corp['blind_tests_total']} TESTS AVEUGLES</span>
      </div>

      <div class="cover-title-block">
        <p class="cover-kicker">Codicologie informatique, chronométrie des encres et identifiabilité statistique</p>
        <h1 class="cover-title">Beinecke MS 408 (<em>Le manuscrit de Voynich</em>) : Étude informatique et forensique indépendante</h1>
        <p class="cover-subtitle">Analyse empirique de 205 folios, chronométrie des encres, structure d'écriture à deux couches et limites statistiques d'identifiabilité</p>
      </div>

      <div class="cover-gallery">
        {cover_thumbs_html}
      </div>
      <p class="cover-gallery-credit">Planches authentiques tirées du fac-similé numérique de <em>Beinecke MS 408 (« Le manuscrit de Voynich »)</em>, {YALE_REPO_FR} (identifiant de fac-similé numérique 2002046).</p>

      <div class="cover-verdict-summary">
        <strong>La réponse claire et nette :</strong> Après 18 phases menées strictement les yeux bandés (<code>{corp['blind_tests_total']}</code> tests automatisés répartis dans <code>{corp['blind_test_files_total']}</code> suites, zéro littérature sur le Voynich, zéro transcription EVA), le verdict est sans équivoque. <em>Beinecke MS 408</em> <strong>n'est pas un canular</strong> (<code>{_fmt_fr_num(p5['meaningful_posterior_pct'], 2)} %</code> de probabilité a posteriori de texte sensé) et <strong>n'est pas un simple alphabet phonétique</strong> (<code>0/{p9['real_attacks_tested']}</code> verrou sonore réel contre <code>{_fmt_fr_num(p9['planted_s2_exact_pct'], 1)} %–{int(round(p9['planted_s1_exact_pct']))} %</code> sur témoins implantés). Il s'agit d'un <strong>véritable manuel d'atelier d'apothicaire et de bains thermaux (<em>balnéo-spagyrique</em>) d'Italie du Nord</strong>, rédigé en une seule langue par cinq scribes dans une <strong>écriture compositionnelle à deux couches</strong> (<code>RMS-z = {_fmt_fr_num(p5['h2_rms_z_pooled'], 4)}</code>), dont le livret-clé central de 12 pages (cahier 8, <code>ff. 59–64</code>) a été découpé chirurgicalement il y a des siècles. Le décodage interne élimine <strong><code>-{_fmt_fr_num(p10['internal_equivocation_drop_pct'], 1)} %</code></strong> de l'incertitude sur les mots — révélant tout le plan opérationnel en cinq actes — tout en prouvant exactement où s'arrête la mathématique et où commence la chasse archivistique au cahier 8.
      </div>

      <div class="cover-kpi-grid">
        <div class="cover-kpi"><div class="val">{corp['total_content_scans']} / {corp['clean_starred_recipes']}</div><div class="lbl">Folios survivants et recettes étoilées</div></div>
        <div class="cover-kpi"><div class="val">{corp['blind_tests_total']} / {corp['blind_tests_total']}</div><div class="lbl">Tests à l'aveugle figés réussis</div></div>
        <div class="cover-kpi"><div class="val">RMS-z {_fmt_fr_num(p5['h2_rms_z_pooled'], 4)}</div><div class="lbl">Accord exact du moteur H2 (12/12 &le; 1&sigma;)</div></div>
        <div class="cover-kpi"><div class="val">-{_fmt_fr_num(p10['internal_equivocation_drop_pct'], 1)} %</div><div class="lbl">Incertitude éliminée (12,71&rarr;2,34 b)</div></div>
        <div class="cover-kpi"><div class="val">{p10['fake_false_positives']} / {p10['fake_keys_tested']}</div><div class="lbl">Fausses clés acceptées (AUC {_fmt_fr_num(p10['harness_roc_auc'], 3)})</div></div>
      </div>
    </div>

    <div class="cover-credits-wrap">
      <div class="direction-banner">{_esc(DIRECTION_CREDIT_FR)}</div>
      <div class="archival-credit-box">
        <strong>Manuscrit source :</strong> <em>Beinecke MS 408 (« Le manuscrit de Voynich »)</em>, <strong>{_esc(YALE_REPO_FR)}</strong> (New Haven, Connecticut, États-Unis) &middot; <strong>Identifiant de fac-similé numérique :</strong> <code>{attr_fr['digital_facsimile_id']}</code> &middot; <strong>Portail officiel :</strong> <a href="{_esc(BEINECKE_URL)}">{_esc(BEINECKE_URL)}</a>.<br/>
        <strong>Date de publication :</strong> {today_str} &middot; <strong>Norme épistémique :</strong> Séparation stricte entre preuves mathématiques et physiques <code>[T1 PROUVÉ]</code> et lectures candidates bornées <code>[T3]</code> &middot; Zéro biais, zéro nom d'espèce botanique inventé.
      </div>
    </div>
  </section>

  <!-- ==================== PROLOGUE ET VERDICT EXÉCUTIF ==================== -->
  <section id="prologue">
    <div class="author-note-box">
      <p class="author-note-kicker">{_esc(an_fr['kicker'])}</p>
      <h3>{_esc(an_fr['title'])}</h3>
{an_fr_paras_html}
      <div class="author-note-closing">
        <strong>{_esc(an_fr['closing'])}</strong>
        <span class="author-note-sig">&mdash; {_esc(an_fr['signature'])}</span>
      </div>
    </div>

    <div class="chapter-banner">
      <p class="chapter-kicker">Prologue et verdict exécutif</p>
      <h2 class="chapter-title">Six cents ans sous nos yeux — Pourquoi nous avons porté un bandeau logiciel</h2>
      <p class="chapter-deck">Comment le verrouillage de 18 phases informatiques dans un coffre-fort sans référence a dissipé un siècle de biais de confirmation et révélé la vraie nature de Beinecke MS 408.</p>
    </div>

    <p class="lead">Peu de livres dans l'histoire humaine ont autant séduit et dérouté les esprits brillants que <em>Beinecke MS 408</em>, ce petit codex en peau de veau connu dans le monde entier sous le nom de manuscrit de Voynich. Conservé aujourd'hui à la Bibliothèque Beinecke de livres rares et de manuscrits de l'Université Yale, il compte 205 pages peintes survivantes débordant de racines et de fleurs impossibles à identifier d'un commun accord, de douze roues calendaires entourées de baigneuses, de bassins thermaux verts, d'une grande carte dépliante à neuf sphères hérissée de remparts en queue d'aronde, d'étagères de grands pots d'apothicaire et de 324 recettes étoilées — rédigées dans une écriture souple et fluide qui donne l'illusion exaspérante d'avoir été tracée d'un seul jet.</p>

    <p>Depuis plus d'un siècle, dès que le libraire antiquaire Wilfrid Voynich fit connaître le manuscrit en 1912, les propositions de déchiffrement ont suivi la même tragédie prévisible. Un chercheur choisit sa langue favorite — latin, italien, hébreu, arabe, allemand, turc ou nahuatl —, emprunte la transcription ASCII moderne (EVA), ajuste ses règles d'orthographe jusqu'à ce que quelques mots d'herbier paraissent familiers, puis crie victoire. Quelques semaines plus tard, la lecture s'effondre sous l'examen indépendant, car des substitutions libres de lettres peuvent tordre des mots courts pour leur faire dire presque n'importe quoi.</p>

    <p>Nous avons suivi exactement le chemin inverse. Sous la direction de Sébastien Bernard, nous avons bâti un protocole strict d'<strong>analyse à l'aveugle sans référence externe</strong> imposé par logiciel. Tout au long des phases 1 à 18 — soit <strong><code>{corp['blind_tests_total']}</code> tests automatisés répartis dans <code>{corp['blind_test_files_total']}</code> suites</strong> — l'ensemble de notre code a travaillé avec un bandeau obligatoire. Un contrôle automatisé rejetait toute exécution contenant le nom moderne du manuscrit, le moindre jeton EVA, toute attribution historique ou tout dictionnaire spéculatif. Chaque mesure — de l'ordre d'application de l'encre et de la peinture sur le parchemin jusqu'aux 21 graphèmes atomiques, aux cinq mains de scribes, au moteur d'écriture à deux couches, aux 8 297 propositions syntaxiques et aux bornes finales de Shannon — a dû surgir directement des pixels bruts, résister à des milliers de permutations aléatoires et franchir le contrôle du taux de faux positifs de Benjamini–Hochberg.</p>

    <div class="pull-quote">
      « Dans la chambre 1 (phases 1 à 18), nos programmes ignoraient même le mot Voynich. C'est uniquement après que les 638 tests à l'aveugle ont été scellés pour de bon que nous avons ouvert la chambre 2 afin d'honorer la Bibliothèque Beinecke de l'Université Yale, publier des traductions accessibles et comparer ce que la machine aveugle avait trouvé face à un siècle d'études. »
    </div>

    <div class="two-col">
      <div class="card-box yes">
        <h4>Ce qu'EST vraiment Beinecke MS 408 <span class="badge t1">[T1 PROUVÉ]</span></h4>
        <ul>
          <li><strong>Un véritable manuel technique d'atelier :</strong> Un recueil cohérent en cinq actes d'Italie du Nord / zone cisalpine vers 1450–1520, dédié aux bains thermaux (<em>balnéo-spagyriques</em>) et à l'apothicairerie (<code>{_fmt_fr_num(p1['genre_jaccard_pct'], 1)} %</code> d'accord de genre ; <code>{_fmt_fr_num(p1['milieu_jaccard_pct'], 1)} %</code> d'accord cisalpin).</li>
          <li><strong>Une seule et même langue unifiée :</strong> Rédigé par <code>k = {p3['k_subhands']}</code> mains d'atelier affectées par cahiers dans UNE seule langue d'opérateurs — mettant fin au débat vieux de 50 ans « langue A contre langue B » (<code>EXCESS = {_fmt_fr_num(p3['acts_245_excess_jsd'], 5)}</code>, <code>q = {_fmt_fr_num(p3['acts_245_q'], 4)}</code> hors de l'herbier).</li>
          <li><strong>Un moteur compositionnel à deux couches (<code>H2</code>) :</strong> Fondé sur <code>{p4['k_graphemes']}</code> glyphes à traits (<code>r = +{_fmt_fr_num(p4['featural_mantel_r'], 4)}</code>), une grille d'atelier de <code>{p4['desk_chart_blocks']}</code> blocs sur une page (<code>{_fmt_fr_num(p4['desk_chart_token_compliance_pct'], 2)} %</code> de conformité) et un vrai contenu thématique enveloppé d'échos de ligne et de mots voisins (<code>RMS-z = {_fmt_fr_num(p5['h2_rms_z_pooled'], 4)}</code>).</li>
          <li><strong>Un livre privé de sa clé de 12 pages :</strong> Le cahier 8 (<code>ff. 59–64</code>) a été découpé chirurgicalement entre les pages-clés survivantes <code>57v</code> et <code>66r</code> (<code>7/7</code> preuves d'excision, pic décapé <code>z = +{_fmt_fr_num(p6['l1_dangling_z'], 3)}</code>).</li>
        </ul>
      </div>
      <div class="card-box no">
        <h4>Ce que N'EST PAS Beinecke MS 408 <span class="badge refuted">[RÉFUTÉ]</span></h4>
        <ul>
          <li><strong>Ni un canular ni du charabia :</strong> Réfuté face à <code>{_fmt_fr_int(p5['n_digital_twins'])}</code> jumeaux numériques (<code>{_fmt_fr_num(p5['meaningful_posterior_pct'], 2)} %</code> de probabilité a posteriori de sens réel, <code>+{_fmt_fr_int(int(round(p5['cache_lm_excess_bits'])))}</code> bits Cache-LM, Allan <code>z = +{_fmt_fr_num(p5['allan_factor_z'], 2)}</code>).</li>
          <li><strong>Pas un alphabet phonétique transparent :</strong> Le solveur MCMC calibré de la phase 18 retrouve <code>{_fmt_fr_num(p9['planted_s2_exact_pct'], 1)} %–{int(round(p9['planted_s1_exact_pct']))} %</code> sur des témoins implantés, mais <strong><code>0/{p9['real_attacks_tested']}</code></strong> verrou phonétique réel en roman, en volgare ou en allemand.</li>
          <li><strong>Non annoté par son auteur dans les roues ou au folio 116v :</strong> Les <code>12</code> noms de mois au centre des roues (<code>DM = {_fmt_fr_num(p7['wheels_pooled_dm_joint'], 2)}</code>), la marge droite de <code>1r</code> (<code>{_fmt_fr_num(p7['f1r_dm_joint'], 2)}</code>), la glose au bas de <code>66r</code> (<code>{_fmt_fr_num(p7['f66r_bot_dm_joint'], 2)}</code>) et le folio <code>116v</code> (<code>{_fmt_fr_num(p7['f116v_line1_dm_joint'], 2)}</code>) sont des graffiti ultérieurs prouvés.</li>
          <li><strong>Impossible à identifier à l'espèce végétale de l'intérieur seul :</strong> Les plantes rares restent derrière une <strong>barrière d'automorphisme de <code>{_fmt_fr_num(p10['rare_botanical_h_bits'], 2)}</code> bits (<code>{_fmt_fr_num(p10['automorphism_barrier_ratio'], 2)}&times;</code>)</strong> tant que des ancres du cahier 8 ne sont pas retrouvées.</li>
        </ul>
      </div>
    </div>

    <div class="callout navy">
      <h4>Notre contrat d'honnêteté scientifique — Comment lire chaque affirmation de ce rapport</h4>
      <p style="margin-bottom:0;">Tout au long de cette monographie, chaque énoncé porte un niveau transparent : <span class="badge t1">[T1 PROUVÉ]</span> désigne les lois physiques, statistiques ou structurelles vérifiées directement sur les scans sous contrôle BH-FDR (zéro hallucination) ; <span class="badge t2">[T2 EXPLORATOIRE]</span> marque les motifs empiriques forts à confirmer en archives ; et <span class="badge t3">[T3 SURCOUCHE CANDIDATE]</span> signale les gloses expérimentales d'apothicairerie vers 1500, toujours accompagnées de leur incertitude exacte de Shannon (<code>H</code> bits). Nous n'inventons <strong>aucun nom d'espèce botanique</strong> et ne présentons jamais une hypothèse comme une traduction prouvée.</p>
    </div>
  </section>

  <!-- ==================== CHAPITRE 1 ==================== -->
  <section id="ch1" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 1 &middot; Forensique physique et codicologique</p>
      <h2 class="chapter-title">Sous le microscope numérique : cinq scribes, trois couches d'atelier et un vol chirurgical</h2>
      <p class="chapter-deck">Avant même de déchiffrer un seul signe, le parchemin en peau de veau raconte la discipline d'un atelier médiéval — et la trace d'une mutilation ciblée.</p>
    </div>

    <p class="lead">Tout manuscrit matériel garde en mémoire l'ordre exact des mains qui l'ont façonné. Un scribe qui contourne une feuille déjà dessinée laisse une tension géométrique mesurable en marge ; un enlumineur qui pose un lavis vert de cuivre ou bleu d'azurite par-dessus une encre ferro-gallique sèche crée un mélange chromatique caractéristique aux croisements ; une plume poussée de gauche à droite imprime une asymétrie de ligne de base même après correction de l'ombre de reliure. Dès la phase 1, nous avons transformé les scans haute résolution de l'Université Yale couvrant les <strong><code>{corp['total_content_scans']}</code> folios de contenu survivants</strong> (dont <code>{corp['foldout_count']}</code> dépliants) en laboratoire forensique numérique.</p>

    <h3 class="sub-head">1.1 La chaîne de montage d'atelier en trois temps <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Les codicologues ont longtemps débattu à l'œil nu pour savoir si l'illustrateur ou le scribe avait travaillé en premier et si les lavis colorés avaient précédé ou suivi l'écriture. La mesure au pixel près du suivi de contour et des croisements encre-peinture sur <code>{p2['drawing_n_pages']}</code> folios illustrés tranche les trois étapes d'un coup. En premier viennent les <strong>dessins au trait brun des plantes et schémas</strong> : les lignes de texte épousent les contours irréguliers des racines, tiges et pétales avec une précision remarquable (corrélation <code>r = {_fmt_fr_num(p2['drawing_contour_track_r'], 4)}</code>, Wilcoxon <code>p = 2,61e-08</code>). En deuxième vient <strong>l'écriture courante strictement de gauche à droite</strong> : après contrôle rigoureux de l'ombre de reliure, l'inclinaison en dents de scie verrouille le sens gauche-droite sur les rectos (<code>z = +{_fmt_fr_num(p2['ltr_recto_z'], 2)}</code>) comme sur les versos (<code>z = +{_fmt_fr_num(p2['ltr_verso_z'], 2)}</code> ; combiné <code>z = +{_fmt_fr_num(p2['ltr_pooled_z'], 2)}</code>, <code>p = 0,0005</code>), écartant nettement l'écriture droite-gauche ou boustrophédon (<code>p = 0,96</code>). En troisième et dernier viennent les <strong>lavis de pigments</strong> — vert, bleu, ocre et rouge rouille — posés par-dessus l'encre déjà sèche dans les quatre teintes mesurées (<code>{p2['paint_wash_n_pages']}</code> pages, Wilcoxon <code>p = 3,92e-15</code>).</p>

    {_plate_fr("1")}

    <h3 class="sub-head">1.2 Cinq mains d'atelier liées aux cahiers et hygiène impitoyable du corpus <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p><em>Beinecke MS 408</em> est-il le carnet isolé d'un génie excentrique ou l'œuvre coordonnée d'un atelier de guilde? Le regroupement paléographique multimodal à l'aveugle — combinant géométrie des traits, proportions des glyphes, interlignes et texture locale d'opérateurs par cahier sans jamais consulter d'études antérieures — retrouve <strong><code>k = {p3['k_subhands']}</code> mains d'atelier distinctes et verrouillées par cahiers</strong> (<code>{hand_labels_str}</code> ; stabilité bootstrap <code>ARI = {_fmt_fr_num(p3['bootstrap_ari'], 4)}</code>, verrouillage par cahier <code>NMI = {_fmt_fr_num(p3['quire_nmi'], 4)}</code>, <code>z = +{_fmt_fr_num(p3['quire_nmi_z'], 2)}</code>, <code>ARI z = +{_fmt_fr_num(p3['quire_ari_z'], 2)}</code>). Plusieurs copistes formés ont ainsi travaillé ensemble selon un même standard de scriptorium.</p>

    <p>Tout aussi crucial, nous avons vérifié notre propre segmentation optique sans complaisance. En phase 8, un recensement au pixel près a confirmé les <strong><code>{corp['clean_starred_recipes']}</code> étoiles en marge gauche</strong> de la section des recettes (cahier 20), révélant une étonnante alternance de couleur de <code>94,7 %</code> (<code>285/301</code>) entre étoiles rouges et étoiles ocre (<code>p = 2,25e-62</code>). Cet audit a repéré en phase 9 un défaut caché : <code>{corp['flagged_star_boxes_removed']}</code> étoiles marginales avaient été englobées dans la première boîte de mot de leur ligne. Leur retrait a produit un corpus impeccable de <strong><code>{_fmt_fr_int(corp['clean_body_tokens'])}</code> mots propres</strong> sur <code>{_fmt_fr_int(corp['clean_lines'])}</code> lignes (<code>{_fmt_fr_int(corp['clean_recipe_words'])}</code> mots de recettes). Un audit géométrique équivalent aux phases 10 et 15 a éliminé <code>309</code> boîtes de schémas en chevauchement, isolant <strong><code>{corp['clean_isolated_labels']}</code> étiquettes de schémas strictement propres</strong>.</p>

    <h3 class="sub-head">1.3 La scène de crime dans la reliure : excision chirurgicale du cahier 8 de 12 pages <span class="badge t1">[T1 / T2]</span></h3>
    <p>Il y a des siècles, quelqu'un a ouvert <em>Beinecke MS 408</em> avec une lame — ou défait soigneusement une couture — et prélevé <strong><code>{p6['missing_leaves']}</code> feuillets</strong> répartis sur <code>{p6['excision_sites']}</code> lacunes structurelles (folios <code>{missing_list_str}</code>). La plus grande brèche siège en plein cœur du codex : l'intégralité du <strong>cahier 8 de 12 pages (folios <code>59–64</code>)</strong>, autrefois logé entre les folios <code>57v–58v</code> à la fin de l'herbier et le folio <code>66r</code> à l'entrée des roues calendaires.</p>

    <p>Le cahier 8 a-t-il disparu par simple usure ou fil cassé? En phase 7, <code>{_fmt_fr_int(p6['n_perms'])}</code> permutations conservant la taille exacte des lacunes (<code>[1, 6, 1, 2, 2, 2]</code>) ont rendu un verdict forensique sans appel : <strong><code>{p6['tests_sig_fdr']}/{p6['tests_total']}</code> tests d'excision franchissent le seuil FDR</strong>. Pas moins de <strong><code>{_fmt_fr_num(p6['hinge_weighted_obs_pct'], 1)} %</code></strong> des feuillets manquants tombent pile sur des charnières structurelles entre sous-livres contre <code>{_fmt_fr_num(p6['hinge_weighted_null_pct'], 1)} %</code> par hasard (<code>z = +{_fmt_fr_num(p6['hinge_weighted_z'], 2)}</code>, <code>q = {_fmt_fr_num(p6['hinge_weighted_q'], 4)}</code>), avec <code>{_fmt_fr_num(p6['post_act1_concentration_pct'], 1)} %</code> concentrés après l'acte I. Mieux encore : lorsque la phase 17 a décapé les échos de couche 2, l'anomalie lexicale bordant le cahier 8 ne s'est pas estompée — elle s'est <em>renforcée</em> de <code>z = +{_fmt_fr_num(p6['raw_dangling_z'], 3)}</code> à <strong><code>z = +{_fmt_fr_num(p6['l1_dangling_z'], 3)}</code> (<code>p = {_fmt_fr_num(p6['l1_dangling_p'], 4)}</code>)</strong>. Les folios <code>66</code> (rang n° 1, <code>{p6['f66_dangling_l1']}</code> pointeurs orphelins) et <code>58</code> (rang n° 2 squelette, <code>{p6['f58_dangling_l1']}</code> pointeurs orphelins) conservent <strong><code>{p6['total_q8_stranded_pointers']}</code> pointeurs pivots exclusifs abandonnés</strong> visant directement le vide laissé par le cahier 8 — le livret-clé de 12 pages du manuscrit.</p>

    {_plate_fr("2")}
  </section>

  <!-- ==================== CHAPITRE 2 ==================== -->
  <section id="ch2" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 2 &middot; Chronométrie spectrale des encres et des plumes</p>
      <h2 class="chapter-title">Graffiti ultérieurs contre la propre clé du scribe : résoudre l'énigme des marginalia</h2>
      <p class="chapter-deck">Comment la spectroscopie optique calibrée sur le même feuillet a mis fin à un siècle de fausses pierres de Rosette — et révélé la colonne verticale du folio 66r.</p>
    </div>

    <p class="lead">Pendant plus de cent ans, les déchiffreurs pleins d'espoir se sont rués sur les rares endroits de <em>Beinecke MS 408</em> où apparaît une écriture européenne reconnaissable : les noms de mois d'allure française ou occitane (<em>mars</em>, <em>abril</em>, <em>may</em>…) inscrits au centre des douze roues zodiacales (<code>ff. 70v–73v</code>), les mystérieuses lignes aux accents allemands et latins de la dernière page <code>116v</code> (<em>michiton oladabas…</em>) et quelques notes marginales sur <code>1r</code>, <code>17r</code> et au bas de <code>66r</code>. Si l'auteur original les avait tracées, elles pouvaient livrer la clé ; si des propriétaires ultérieurs les avaient griffonnées des générations plus tard, les poursuivre revenait à perdre un siècle.</p>

    <h3 class="sub-head">2.1 Forensique spectrale sur le même feuillet : laisser parler l'encre ferro-gallique <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>En phase 17, nous avons tranché la question physiquement plutôt qu'à l'instinct paléographique. Comme le vieillissement du parchemin et l'éclairage varient d'une feuille à l'autre, comparer des encres entre pages distinctes peut tromper. Nous avons donc conçu un <strong>profileur calibré de densité optique de Beer–Lambert et de largeur de plume sur le même feuillet</strong> : sur chaque feuille suspecte, l'annotation est mesurée face à l'encre originale du corps de texte située quelques millimètres plus loin sur le <em>même morceau de parchemin</em>, avec une enveloppe témoin établie sur <code>{p7['same_hand_control_leaves']}</code> feuillets de même main (95e centile : distance de Mahalanobis conjointe <code>DM_joint &le; {_fmt_fr_num(p7['same_hand_p95_dm_joint'], 2)}</code>).</p>

    <p>Le verdict est l'un des plus nets de toute l'enquête. Tous les « indices européens » célèbres échouent massivement au test d'encre contemporaine : <strong>les <code>{p7['wheels_total_count']}/{p7['wheels_total_count']}</code> noms de mois au centre des roues</strong> s'écartent lourdement de la chimie d'encre du scribe (<code>DM_joint = {_fmt_fr_num(p7['wheels_pooled_dm_joint'], 2)}</code>, <code>{p7['wheels_contemporary_count']}/{p7['wheels_total_count']}</code> contemporains), tout comme la colonne droite du folio <code>1r</code> (<code>DM_joint = {_fmt_fr_num(p7['f1r_dm_joint'], 2)}</code>), la glose cursive au bas du folio <code>66r</code> (<code>DM_joint = {_fmt_fr_num(p7['f66r_bot_dm_joint'], 2)}</code>) et les deux bandes du texte final du folio <code>116v</code> (<code>DM_joint = {_fmt_fr_num(p7['f116v_line1_dm_joint'], 2)}</code> et <code>{_fmt_fr_num(p7['f116v_lines2_4_dm_joint'], 2)}</code> ; tous à <code>q &le; 0,001</code>). Seule la ligne cursive pâlie en haut du folio <code>17r</code> demeure honnêtement mixte (<code>[T3]</code> : encre proche, plume différente à <code>DM_joint = {_fmt_fr_num(p7['f17r_dm_joint'], 2)}</code>).</p>

    <p>Une seule exception spectaculaire a jailli des données : la <strong>colonne verticale de <code>{p7['f66r_glyph_count']}</code> glyphes isolés descendant le long de la marge gauche du folio <code>66r</code></strong> — le feuillet précis qui suit le cahier 8 arraché — correspond presque au centième de pixel à l'encre et à la plume du corps de texte original (<strong><code>DM_joint = {_fmt_fr_num(p7['f66r_left_col_dm_joint'], 2)} &lt; {_fmt_fr_num(p7['same_hand_p95_dm_joint'], 2)}</code></strong> ; largeur de trait <strong><code>{_fmt_fr_num(p7['f66r_left_col_stroke_px'], 2)} px</code> contre <code>{_fmt_fr_num(p7['f66r_body_stroke_px'], 2)} px</code></strong>).</p>

    <table class="data-table">
      <thead>
        <tr>
          <th>Site marginal ou clé étudié</th>
          <th class="ctr">Folio(s)</th>
          <th class="num">DM_ink</th>
          <th class="num">DM_nib</th>
          <th class="num">DM_joint</th>
          <th class="ctr">Verdict de phase 17 (témoin p95 &le; {_fmt_fr_num(p7['same_hand_p95_dm_joint'], 2)})</th>
        </tr>
      </thead>
      <tbody>
        {"".join(ink_rows_html)}
      </tbody>
    </table>

    {_plate_fr("3")}

    <h3 class="sub-head">2.2 Les deux couvertures survivantes : l'anneau du folio 57v et la colonne de 34 glyphes de 66r <span class="badge t1">[T1 / T2]</span></h3>
    <p>Dès que la spectroscopie a certifié la colonne verticale du folio <code>66r</code> comme une encre originale de l'atelier, une symétrie saisissante s'est imposée. Juste <em>avant</em> le cahier 8 arraché (<code>ff. 59–64</code>) se trouve le <strong>folio <code>57v</code></strong>, dont le schéma circulaire renferme un anneau répétitif <strong><code>4 &times; {p4['ring57_period']}</code> glyphes isolés</strong> (alignement sur notre alphabet aveugle <code>K = 21</code> : <code>z = +{_fmt_fr_num(p4['ring57_z'], 2)}</code>, cosinus <code>{_fmt_fr_num(p4['ring57_sim'], 3)}</code>). Juste <em>après</em> le cahier 8 arraché se trouve le <strong>folio <code>66r</code></strong>, portant <code>{p7['f66r_glyph_count']}</code> glyphes isolés en marge verticale.</p>

    <p>Lorsque la phase 18 a extrait ces <code>{p7['f66r_glyph_count']}</code> glyphes pour les confronter à l'anneau du folio <code>57v</code>, le recouvrement s'est révélé indiscutable : <strong><code>33</code> glyphes sur <code>34</code> (<code>{_fmt_fr_num(p7['f66r_in_57v_ring_pct'], 1)} %</code>)</strong> appartiennent à l'inventaire exact de <code>17</code> glyphes du folio <code>57v</code> (<code>q = {_fmt_fr_num(p7['f66r_in_57v_ring_q'], 4)}</code>), avec un verrouillage visuel de <code>{_fmt_fr_num(p7['f66r_visual_lock_sim'], 4)}</code> (<strong><code>z = +{_fmt_fr_num(p7['f66r_visual_lock_z'], 2)}</code></strong>), une poussée de <strong><code>{_fmt_fr_num(p7['f66r_g2_onset_lift'], 2)}&times;</code></strong> en glyphes d'attaque et une entropie serrée d'inventaire-clé (<code>H = {_fmt_fr_num(p7['f66r_entropy_bits'], 3)}</code> bits). Sans jamais surinterpréter, nos tests nuls prouvent aussi que <code>66r</code> n'est <em>pas</em> une copie cyclique de <code>57v</code> (<code>q = {_fmt_fr_num(p7['f66r_cyclic_null_q'], 4)}</code>) ni un acrostiche des premières lettres de ligne (<code>q = {_fmt_fr_num(p7['f66r_acrostic_null_q'], 4)}</code>). Ensemble, <code>57v</code> et <code>66r</code> forment le cadre-clé contemporain survivant du livret volé du cahier 8.</p>

    {_plate_fr("4")}
  </section>

  <!-- ==================== CHAPITRE 3 ==================== -->
  <section id="ch3" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 3 &middot; Architecture de l'écriture et moteur à deux couches</p>
      <h2 class="chapter-title">Percer le moteur à deux couches (H2) et clore le débat vieux de 50 ans « langue A contre langue B »</h2>
      <p class="chapter-deck">Pourquoi les traits de plume encodent des rôles grammaticaux, pourquoi les thèses de canular s'effondrent et comment le décapage de la couche 2 unifie Currier A et B en une seule langue.</p>
    </div>

    <p class="lead">En ouvrant n'importe quelle page de <em>Beinecke MS 408</em>, l'œil perçoit un paradoxe qui hante les linguistes depuis les années 1940. D'un côté, les mots suivent la loi de Zipf comme une vraie langue humaine et varient nettement selon les illustrations. D'un autre côté, la suite des signes à l'intérieur d'un mot est si rigide que les mots voisins semblent se faire écho en cadence, faisant chuter l'entropie conditionnelle bien en dessous d'une prose européenne ordinaire. Comment un texte peut-il se comporter à la fois comme un ouvrage technique sensé et comme une table mécanique?</p>

    <h3 class="sub-head">3.1 Vingt et un glyphes à traits et la grille d'atelier sur une seule page <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Une bonne part de la confusion venait de la façon dont on transcrivait le manuscrit. Depuis les années 1990, EVA découpe des ligatures complexes en chaînes arbitraires de deux ou trois lettres ASCII. En travaillant uniquement sur les pixels par segmentation de Viterbi sans référence, nous avons dérivé <strong><code>K = {p4['k_graphemes']}</code> graphèmes atomiques</strong> (<code>G01–G21</code>). La colonne 14 du folio <code>57v</code> fournit la preuve matérielle que les formes potence-sur-banc sont des ligatures composées uniques (<code>{_fmt_fr_num(p4['col14_ink_mass_ratio'], 2)}&times;</code> la masse d'encre médiane, <code>{_fmt_fr_num(p4['col14_bbox_area_ratio'], 2)}&times;</code> la surface englobante, <code>z = +{_fmt_fr_num(p4['col14_ink_mass_z'], 2)}</code>).</p>

    <p>Plus étonnant encore : en phase 12, la décomposition des <code>21</code> glyphes en <code>{p4['nmf_rank']}</code> traits élémentaires de plume par factorisation matricielle non négative (<code>R&sup2; = {_fmt_fr_num(p4['nmf8_r2'], 4)}</code>, cosinus <code>{_fmt_fr_num(p4['nmf8_cosine'], 4)}</code>) a révélé que les signes partageant les mêmes coups de plume occupent systématiquement des positions grammaticales apparentées — la <strong>loi de l'écriture à traits</strong> (Mantel <strong><code>r = +{_fmt_fr_num(p4['featural_mantel_r'], 4)}</code>, <code>z = +{_fmt_fr_num(p4['featural_mantel_z'], 2)}</code>, <code>q = {_fmt_fr_num(p4['featural_mantel_q'], 4)}</code></strong> ; plus forte sur les glyphes à haute confiance <code>{_fmt_fr_num(p4['ocr_hi_r'], 4)}</code> que sur les bruyants <code>{_fmt_fr_num(p4['ocr_lo_r'], 4)}</code>, excluant tout artefact optique). Comme le hangeul coréen ou la sténographie de Pitman, la géométrie visuelle du script a été conçue délibérément! À travers les quatre cases ordonnées d'un mot — <em>Attaque, Noyau haut, Médian, Terminal</em> — ses <code>{p4['n_operators_periodic']}</code> opérateurs grammaticaux s'organisent en véritable <strong>tableau périodique</strong> (<code>{p4['dual_gate_swaps']}/{p4['tested_swaps']}</code> déplacements vectoriels ; le trait <code>SP7</code> verrouille l'affinité terminale à <code>&rho; = +{_fmt_fr_num(p4['sp7_terminal_rho'], 4)}</code>, <code>q = {_fmt_fr_num(p4['sp7_terminal_q'], 4)}</code>). Mieux encore, les <code>{p4['desk_chart_axioms']}</code> exclusions booléennes se compriment sur une <strong>grille d'atelier de <code>{p4['desk_chart_blocks']}</code> blocs tenant sur une seule page</strong> et atteignant <strong><code>{_fmt_fr_num(p4['desk_chart_token_compliance_pct'], 2)} %</code> de conformité des mots</strong> (compression de <code>{_fmt_fr_num(p4['desk_chart_comp_vs_rules'], 2)}&times;</code>).</p>

    {_plate_fr("5")}

    <h3 class="sub-head">3.2 Réfuter le canular et découvrir l'architecture à deux couches H2 <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>En 2004, l'informaticien Gordon Rugg avait montré qu'une grille perforée de Cardan glissée sur un tableau de syllabes reproduit le squelette des mots du Voynich, alimentant la thèse d'un canular de la Renaissance dénué de sens. En phase 5, nous avons mis cette hypothèse à l'épreuve de <strong><code>{_fmt_fr_int(p5['n_digital_twins'])}</code> jumeaux numériques appariés par scribe et par section</strong>. La génération de charabia sans mémoire s'est effondrée : un contenu thématique porteur de sens remporte <strong><code>{_fmt_fr_num(p5['meaningful_posterior_pct'], 2)} %</code> de probabilité bayésienne a posteriori</strong> (facteur de Bayes <code>+{_fmt_fr_num(p5['log2_bf_meaningful_vs_hoax'], 1)}</code> log<sub>2</sub>), porté par <strong><code>+{_fmt_fr_int(int(round(p5['cache_lm_excess_bits'])))}</code> bits Cache-LM</strong> de cohérence thématique à longue portée (<code>z = +{_fmt_fr_num(p5['cache_lm_z_twins'], 2)}</code> contre jumeaux, <code>z = +{_fmt_fr_num(p5['cache_lm_z_rqshuf'], 2)}</code> contre lignes mélangées), un regroupement multi-échelle (facteur d'Allan <strong><code>z = +{_fmt_fr_num(p5['allan_factor_z'], 2)}</code>, <code>q = {_fmt_fr_num(p5['allan_factor_q'], 4)}</code></strong>) et <strong><code>+{_fmt_fr_num(p5['slot4d_synergy_bits'], 1)}</code> bits (<code>{_fmt_fr_num(p5['slot4d_synergy_pct'], 1)} %</code>)</strong> de synergie combinatoire entre les quatre cases, prouvant que toutes les quatre portent une charge sémantique réelle.</p>

    <p>Comment expliquer alors l'allure tabulaire de la surface? Le tournoi génératif à 8 modèles de la phase 12 résout l'énigme d'un trait. Chaque modèle à une seule couche échoue. Seul le <strong>moteur à deux couches <code>H2</code></strong> — un vrai lexique conceptuel de couche 1 encodé via la grille de 18 blocs et enveloppé d'une fine couche 2 de mise en forme scribale (réinitialisations de début de ligne et échos morphologiques entre mots voisins) — atteint <strong><code>{p5['h2_invariants_within_1sigma']}/{p5['h2_invariants_total']}</code> invariants statistiques à moins de <code>1&sigma;</code></strong> avec <strong><code>RMS-z = {_fmt_fr_num(p5['h2_rms_z_pooled'], 4)}</code></strong> (<code>{int(round(p5['h2_boot_win_pct']))} %</code> des victoires bootstrap), loin devant le canular sans mémoire <code>H8</code> (<code>RMS-z = {_fmt_fr_num(p5['h8_null_rms_z_pooled'], 4)}</code>).</p>

    {_plate_fr("6")}

    <h3 class="sub-head">3.3 Décaper l'enveloppe et clore pour de bon « langue A contre langue B » <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Une fois le moteur <code>H2</code> élucidé, nous avons bâti en phase 13 un <strong>décapeur inverse-<code>H2</code> non supervisé</strong> pour retirer à l'aveugle les échos de couche 2 et les marques de début de ligne. Instantanément, le corpus gagne en netteté : les formes uniques se contractent de <strong><code>-{_fmt_fr_num(p8['inverse_h2_type_reduction_pct'], 2)} %</code></strong> (de <code>{_fmt_fr_int(p8['inverse_h2_types_raw'])}</code> formes brutes à <strong><code>{_fmt_fr_int(p8['inverse_h2_types_l1'])}</code> radicaux propres de couche 1</strong>), rapprochant 10 paires de sections sur 10.</p>

    <p>Est alors venu le moment qui a tranché un mystère vieux d'un demi-siècle. Depuis que le cryptanalyste Prescott Currier avait repéré en 1976 deux régimes statistiques baptisés « langue A » (notre <code>Q0</code> aveugle) et « langue B » (<code>Q1</code>), les chercheurs se demandaient si le codex renfermait deux langues européennes, deux dialectes ou deux chiffres distincts. En phase 15, le test de <code>Q0</code> contre <code>Q1</code> sur les radicaux décapés, corrigé pour la loi de Zipf, a livré un résultat stupéfiant : <strong><code>{_fmt_fr_num(p3['hapax_floor_share_pct'], 2)} %</code></strong> de la divergence brute A/B n'était que le plancher zipfien d'échantillon fini! Sur les roues calendaires, les pots pharmaceutiques et les recettes étoilées réunis (actes II, IV et V), les langues A et B affichent une <strong>divergence linguistique excédentaire exactement nulle</strong> (<strong><code>EXCESS = {_fmt_fr_num(p3['acts_245_excess_jsd'], 5)}</code>, <code>z = {_fmt_fr_num(p3['acts_245_z'], 2)}</code>, <code>q = {_fmt_fr_num(p3['acts_245_q'], 4)}</code></strong> ; <code>0/447</code> règle orthographique FDR). Cent pour cent de la scission réelle réside dans l'herbier (livre Ia contre livre Ib, <code>z = +{_fmt_fr_num(p3['act1_ia_vs_ib_z'], 2)}</code>, <code>q = {_fmt_fr_num(p3['act1_ia_vs_ib_q'], 4)}</code>), calquée sur un bond de <strong><code>{_fmt_fr_num(p3['blue_floral_fold'], 2)}&times;</code></strong> des lavis floraux bleus (<code>q = {_fmt_fr_num(p3['blue_floral_q'], 5)}</code>). <em>Beinecke MS 408</em> ne cache pas deux langues : il réunit <strong>une seule langue d'atelier</strong> combinant deux livrets botaniques sources.</p>

    {_plate_fr("7")}
  </section>

  <!-- ==================== CHAPITRE 4 ==================== -->
  <section id="ch4" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 4 &middot; Unité fonctionnelle et milieu historique</p>
      <h2 class="chapter-title">Ce que le livre enseigne réellement : le flux de travail balnéo-spagyrique en cinq actes de l'Italie du Nord</h2>
      <p class="chapter-deck">Des racines coupées aux roues calendaires, aux bains thermaux hydrauliques, aux grands pots albarelli et aux 324 recettes étoilées — un seul manuel technique vivant.</p>
    </div>

    <p class="lead">Faute de pouvoir lire le texte, des générations d'observateurs ont pris <em>Beinecke MS 408</em> pour un assemblage disparate — des plantes cousues à la hâte à des baigneuses, des roues célestes et des pots en céramique. Pourtant, dès que l'on suit la circulation du vocabulaire décapé de couche 1 de la page 1 à la page 205, les illustrations s'emboîtent comme les rouages d'une horloge : le codex forme un seul <strong>pipeline continu de médecine thermale et de préparation pharmaceutique en cinq actes</strong>.</p>

    <h3 class="sub-head">4.1 Où et quand? Quand la forensique des pixels retrouve l'Italie du Nord <span class="badge t1">[T1 / T3]</span></h3>
    <p>En travaillant uniquement sur les pixels sans jamais ouvrir de livres d'histoire de l'art, la phase 7 a mesuré deux signatures culturelles concrètes dans les traits à l'encre. Sur le grand dépliant des neuf sphères en rosettes (<code>85v–86r</code>, forteresse ouest R3), la géométrie des contours confirme <strong><code>4/4</code> créneaux gibelins bifides en queue d'aronde</strong> (entaille en V moyenne de <code>{_fmt_fr_num(p1['merlon_notch_ratio'], 3)}</code> contre <code>0,000</code> pour un créneau plat, permutation <code>p = {_fmt_fr_num(p1['merlon_p'], 4)}</code>) — signature architecturale indubitable de l'Italie du Nord et du couloir subalpin. Parallèlement, les récipients de l'acte IV séparent les coupes tournées évasées <em>confettiere</em> (évasement <code>{_fmt_fr_num(p1['vessel_b1_flare'], 2)}&times;</code>) des grands pots d'apothicaire cylindriques <em>albarelli</em> (<code>{_fmt_fr_num(p1['vessel_b2_flare'], 2)}&times;</code>, <code>q = {_fmt_fr_num(p1['vessel_bh_q'], 4)}</code>). Dans les tournois bayésiens, le <strong>genre <code>G7</code> — Recueil d'atelier médico-astrologique balnéo-spagyrique et d'apothicaire</strong> remporte <code>{int(round(p1['genre_mc_win_rate_pct']))} %</code> des tirages Monte-Carlo (<code>{_fmt_fr_num(p1['genre_jaccard_pct'], 1)} %</code> Jaccard, <code>{_fmt_fr_num(p1['genre_posterior_tempered_pct'], 1)} %</code> a posteriori) et le <strong>milieu <code>M1</code> — Cercle d'atelier cisalpin / plaine du Pô</strong> arrive n° 1 (<code>{_fmt_fr_num(p1['milieu_jaccard_pct'], 1)} %</code> Jaccard pondéré, <code>{_fmt_fr_num(p1['milieu_posterior_tempered_pct'], 1)} %</code> a posteriori, <code>q = {_fmt_fr_num(p1['milieu_row_perm_q'], 4)}</code>), réfutant la thèse d'un faux baroque après 1550 (<code>0,0 %</code> de victoires). En toute transparence, notre fenêtre stylistique d'atelier (<code>~1450–1510</code>) suit légèrement le radiocarbone 2009 du parchemin (<code>1404–1438</code>), ce qui concorde pleinement avec du parchemin stocké ou un dessin de guilde alpine conservateur.</p>

    <h3 class="sub-head">4.2 Suivre le battement en cinq actes sur les 205 folios <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Chaque grande section remplit une fonction mesurable dans un même flux opératoire, révélé par le <strong>ratio Opérationnel / Nominal (action contre inventaire)</strong> grimpant de <code>{_fmt_fr_num(p8['op_nom_act2'], 2)}</code> dans les roues calendaires à <code>{_fmt_fr_num(p8['op_nom_act5'], 2)}</code> dans les recettes étoilées :</p>

    <table class="data-table">
      <thead>
        <tr>
          <th>Étape du flux de travail</th>
          <th>Folios survivants</th>
          <th class="num">Op / Nom</th>
          <th>Rôle fonctionnel prouvé et liens transversaux [T1]</th>
        </tr>
      </thead>
      <tbody>
        {"".join(workflow_rows_html)}
      </tbody>
    </table>

    <h3 class="sub-head">4.3 Preuve aveugle hors échantillon : prédire les mots masqués et les images cachées <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Comment prouver que cette grammaire en cinq actes est bien réelle et non une illusion? En phase 16, nous avons lancé deux tests hors échantillon impitoyables sur les <strong><code>{_fmt_fr_int(p8['n_clauses'])}</code> propositions grammaticales</strong> (<code>{p8['t1_directed_transitions']}/36</code> transitions dirigées prouvées à <code>[T1]</code>). D'abord, lors d'un <strong>test à trous masqué à 5 plis</strong>, la grammaire devine le rôle fonctionnel d'un mot caché d'après ses voisins seuls et écrase les témoins mélangés à <strong><code>z = +{_fmt_fr_num(p8['cloze_z'], 2)}</code> (<code>q = {_fmt_fr_num(p8['cloze_q'], 4)}</code>)</strong>. Ensuite, un <strong>classifieur visuel à l'aveugle</strong> privé de toute image devine le type d'illustration peinte sur des pages inédites (herbier, roue, bain, pharmacie ou recette) uniquement d'après la syntaxe du texte : il obtient <strong><code>{_fmt_fr_num(p8['blind_act_accuracy_pct'], 2)} %</code> de justesse</strong> (permutation <strong><code>z = +{_fmt_fr_num(p8['blind_act_ridge_f1_z'], 2)}</code></strong>). Même les yeux bandés, le texte de Voynich prédit les images peintes à côté de lui.</p>

    {_plate_fr("8")}
  </section>

  <!-- ==================== CHAPITRE 5 ==================== -->
  <section id="ch5" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 5 &middot; Traductions illustrées accessibles</p>
      <h2 class="chapter-title">Lire le manuscrit de Voynich aujourd'hui : planches illustrées dans les cinq sections</h2>
      <p class="chapter-deck">Fac-similés authentiques sur parchemin, vignettes de plantes et de pots cités, structure opérationnelle prouvée [T1] et surcouche expérimentale d'atelier vers 1500 [T3].</p>
    </div>

    <p class="lead">Tout lecteur se pose la même question passionnante : <em>Que dit réellement une page du manuscrit de Voynich lorsqu'on l'ouvre?</em> Ci-dessous, pour la première fois dans une édition bilingue rigoureusement vérifiée de bout en bout, vous pouvez parcourir <em>Beinecke MS 408</em> à travers chacune de ses cinq sections — du folio <code>1r</code> jusqu'aux recettes étoilées du cahier 20 — sans aucun code informatique cryptique ni aucun nom d'espèce botanique inventé.</p>

    <div class="callout gold">
      <h4>Comment lire chaque planche illustrée ci-dessous</h4>
      <p style="margin-bottom:0;">Chaque fiche présente <strong>deux voies nettement séparées</strong> à côté des fac-similés authentiques de <em>Beinecke MS 408</em> et des miniatures citées (tous crédités à la Bibliothèque Beinecke de l'Université Yale) : à gauche en émeraude, <strong><code>[T1]</code> Structure opérationnelle prouvée</strong> ne rapporte que les décomptes d'actions vérifiés, les étapes thermiques ou de dosage, les preuves d'encre et les liens entre folios (zéro spéculation). À droite en ambre, <strong><code>[T3]</code> Surcouche d'atelier vers 1500</strong> montre ce que donne la lecture à travers notre lexique d'apothicairerie d'Italie du Nord de phase 18, en affichant l'équivocation exacte en bits de Shannon (<code>H</code>) et en rappelant que les espèces végétales exactes restent verrouillées derrière la <strong>barrière d'automorphisme de <code>7,14</code> bits</strong> tant que le cahier 8 n'est pas retrouvé.</p>
    </div>

    {_plate_fr("9", tall=True)}

    <h3 class="sub-head">5.1 Six folios phares : herbes, roues calendaires, bains, rosettes, colonne-clé 66r et pots</h3>
    {featured_folios_html}

    <h3 class="sub-head">5.2 Sept folios compagnons (complétant les 13 lectures illustrées de folios)</h3>
    <table class="data-table">
      <thead>
        <tr>
          <th class="ctr" style="width:48pt;">Fac-similé</th>
          <th style="width:118pt;">Folio et décomptes</th>
          <th style="width:36%;">[T1] Lecture opérationnelle prouvée</th>
          <th>[T3] Surcouche d'atelier vers 1500 et incertitude</th>
        </tr>
      </thead>
      <tbody>
        {companion_folios_html}
      </tbody>
    </table>
    <p style="font-family:var(--sans);font-size:6.9pt;color:var(--muted);margin-top:-4pt;">Tous les fac-similés et miniatures reproduisent <em>Beinecke MS 408 (« Le manuscrit de Voynich »)</em>, avec l'aimable autorisation de la Bibliothèque Beinecke de livres rares et de manuscrits, Université Yale (identifiant 2002046). Les 18 passages complets étape par étape sont aussi consultables et filtrables en français dans <code>public_edition/index.html#lang=fr</code>.</p>

    <h3 class="sub-head">5.3 Dans le carnet de l'apothicaire : cinq recettes étoilées du cahier 20</h3>
    <p>Dans le dernier cahier de <em>Beinecke MS 408</em> (<code>ff. 103r–116r</code>), les grandes illustrations cèdent la place à des rangées d'étoiles rouges et ocre alternantes en marge gauche. C'est ici que converge toute la chaîne en cinq actes : chaque étoile ouvre une formule nerveuse de 23 à 41 mots rappelant des folios précis d'herbes, de roues, de bains et de pots — en doublant parfois un opérateur clé de chauffe ou de dosage (<code>thaqo thaqo</code>, <code>ef ef</code>) pour marquer l'insistance.</p>

    {_plate_fr("10", tall=True)}

    {recipes_spreads_html}
  </section>

  <!-- ==================== CHAPITRE 6 ==================== -->
  <section id="ch6" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 6 &middot; Recoupement historique objectif (1912–2026)</p>
      <h2 class="chapter-title">Découverte à l'aveugle contre un siècle d'études sur le manuscrit de Voynich</h2>
      <p class="chapter-deck">Retirer le bandeau après 638 tests vérifiés : où la science indépendante a rejoint les chercheurs, où des débats de 50 ans ont pris fin et où les pistes classiques ont échoué.</p>
    </div>

    <p class="lead">L'un des tests les plus exigeants en science est la convergence indépendante. Comme les phases 1 à 18 ont été exécutées derrière un pare-feu strict sans référence — sans importer EVA, sans charger l'identification antérieure des scribes, sans présupposer une origine nord-italienne, ni canular ni chiffre —, l'ouverture de la chambre 2 a offert une expérience naturelle rare, exempte de biais. Que se passe-t-il lorsqu'une chaîne informatique redécouvre <em>Beinecke MS 408</em> à partir de ses seuls pixels et pose ses résultats face à plus d'un siècle de recherche classique?</p>

    <p>Le tableau en dix piliers ci-dessous parle de lui-même. Sur la provenance et la paléographie, la forensique aveugle rejoint puissamment la science moderne — retrouvant l'architecture gibeline d'Italie du Nord et <code>k = 5</code> mains d'atelier par cahiers de façon autonome. Sur quatre impasses tenaces — l'ordre de fabrication, « langue A contre langue B » de Currier, l'authenticité des marginalia et l'unité du livre entier — nos tests aveugles remplacent le débat qualitatif par des preuves FDR exactes. Enfin, sur deux fausses routes séduisantes — le canular par grille de Cardan et le déchiffrement phonétique transparent — les jumeaux numériques et les témoins implantés ferment définitivement la porte.</p>

    {_plate_fr("11", tall=True)}

    <table class="data-table">
      <thead>
        <tr>
          <th class="ctr" style="width:24pt;">N°</th>
          <th style="width:130pt;">Pilier du débat et verdict</th>
          <th style="width:32%;">Recherche classique (1912–aujourd'hui)</th>
          <th>Preuve à l'aveugle et percée décisive (phases 1–18)</th>
        </tr>
      </thead>
      <tbody>
        {"".join(conc_rows_html)}
      </tbody>
    </table>

    <h3 class="sub-head">6.1 Journal de vérification à l'aveugle en 18 phases : auto-audit continu (44 &rarr; 638 tests)</h3>
    <p>La vraie science ne cache ni ses impasses ni ses erreurs initiales — elle les consigne pour que chacun puisse faire confiance à ce qui résiste. Chaque phase de notre coffre-fort aveugle a ajouté ses tests automatisés (grimpant sans interruption de <code>44</code> tests en phase 1 à <strong><code>{corp['blind_tests_total']}</code> tests à l'aveugle figés dans <code>{corp['blind_test_files_total']}</code> fichiers</strong> en phase 18), tout en documentant chaque réfutation honnête — du nettoyage de <code>186</code> boîtes engloutissant des étoiles en phase 9 jusqu'à l'échec honnête de prédiction d'étoiles masquées en phase 8 (<code>p = 0,5004</code>) et aux <code>0/14</code> verrous phonétiques de la phase 18.</p>

    {_plate_fr("12", tall=True)}

    <table class="data-table">
      <thead>
        <tr>
          <th class="ctr" style="width:28pt;">Ph.</th>
          <th style="width:118pt;">Jalon et époque</th>
          <th style="width:39%;">Percée principale vérifiée</th>
          <th>Réfutation honnête / auto-audit</th>
          <th class="num" style="width:52pt;">Tests (+&Delta;/&Sigma;)</th>
        </tr>
      </thead>
      <tbody>
        {"".join(journey_rows_html)}
      </tbody>
    </table>
  </section>

  <!-- ==================== CHAPITRE 7 ==================== -->
  <section id="ch7" class="chapter-break">
    <div class="chapter-banner">
      <p class="chapter-kicker">Chapitre 7 &middot; Limites cryptanalytiques, bouclier anti-paréidolie et chasse archivistique</p>
      <h2 class="chapter-title">Pourquoi ce n'est pas un alphabet phonétique, notre bouclier à 5 verrous et la chasse au cahier 8 disparu</h2>
      <p class="chapter-deck">Le théorème mathématique final bornant ce que le décodage interne peut prouver — et la liste de vérification en 60 secondes pour retrouver le cahier-clé de 12 pages en Italie du Nord.</p>
    </div>

    <p class="lead">Si nous avons prouvé la nature de <em>Beinecke MS 408</em>, extrait ses 21 glyphes à traits, décapé son moteur à deux couches, unifié Currier A et B, décodé ses 8 297 propositions et traduit 18 passages couvrant toutes les sections, pourquoi ne pouvons-nous toujours pas désigner la plante bleue du folio <code>50r</code> par un nom d'espèce moderne certain à 100 %? La phase 18 a répondu à cette question avec une netteté mathématique rare.</p>

    <h3 class="sub-head">7.1 Pourquoi chaque déchiffrement phonétique simple s'est effondré <span class="badge refuted">[RÉFUTÉ]</span></h3>
    <p>Avant d'écarter une lecture phonétique, il fallait vérifier que les échos de couche 2 ne masquaient pas un simple chiffre sonore sous-jacent. En phase 18, nous avons lancé un <strong>solveur MCMC de valeurs sonores à 24 redémarrages sur la couche 1 décapée</strong> en testant les modèles roman, volgare nord-italien et allemand. Sur un témoin positif réaliste — un vrai texte roman enveloppé par notre moteur exact <code>H2</code> puis décapé à l'aveugle — le solveur l'a percé sans difficulté, retrouvant <strong><code>{_fmt_fr_num(p9['planted_s2_exact_pct'], 1)} %</code> exacts</strong> (<strong><code>{_fmt_fr_num(p9['planted_s2_weighted_pct'], 1)} %</code> pondérés</strong> ; <strong><code>{int(round(p9['planted_s1_exact_pct']))} %</code></strong> sur S1).</p>

    <p>Lancé ensuite sur le véritable <em>Beinecke MS 408</em> décapé à travers <code>{p9['real_attacks_tested']}</code> hypothèses linguistiques et syllabiques, le même solveur a rendu un verdict sans appel : <strong><code>{p9['real_dual_gate_locks']}/{p9['real_attacks_tested']}</code> verrous sonores double-porte</strong>. Même le meilleur essai roman plafonne au bruit lexical aléatoire (<code>{_fmt_fr_num(p9['l1_s2_rom_lex_pct'], 2)} %</code>), diverge entre redémarrages indépendants (seulement <code>{_fmt_fr_num(p9['l1_s2_rom_agree_pct'], 1)} %</code> d'accord, entropie <strong><code>H_slot = {_fmt_fr_num(p9['l1_s2_rom_h_slot_bits'], 2)}</code> bits</strong>) et imposer une lecture phonétique à nos traits NMF-8 <em>dégrade</em> l'entropie croisée de <strong><code>+{_fmt_fr_num(p9['s3_featural_penalty_bits'], 3)}</code> bit/symbole</strong>. Un siècle de déchiffrements phonétiques a échoué pour une raison simple : les quatre cases d'un mot sont des <strong>champs d'opérateurs taxonomiques compositionnels</strong>, et non un alphabet parlé transparent.</p>

    {_plate_fr("13")}

    <h3 class="sub-head">7.2 Le bouclier anti-paréidolie à 5 verrous et le théorème d'identifiabilité de Shannon <span class="badge t1">[T1 PROUVÉ]</span></h3>
    <p>Pour bannir l'auto-illusion pour de bon, la phase 16 a établi un <strong>banc de vérification anti-paréidolie ouvert à 5 verrous</strong> (<code>src/reading_truth_harness_v16.py</code> et en direct dans <code>atlas/translations.html</code>). Éprouvé contre <code>{p10['fake_keys_tested']}</code> fausses clés adverses réalistes, il n'accepte que <strong><code>{p10['fake_false_positives']}/{p10['fake_keys_tested']}</code> fausses clés (<code>0,0 %</code> de faux positifs ; <code>ROC AUC = {_fmt_fr_num(p10['harness_roc_auc'], 3)}</code>)</strong>. Notre ontologie d'atelier vers 1500 par transport optimal de la phase 18 franchit les verrous 1 à 3 à l'aveugle (<code>z = +{_fmt_fr_num(p10['ot_real_gate1_z'], 2)}</code>, <code>+{_fmt_fr_num(p10['ot_real_gate2_z'], 2)}</code>, <code>+{_fmt_fr_num(p10['ot_real_gate3_z'], 2)}</code>, tous à <code>q = 0,0001</code>) tout en laissant honnêtement le <strong>verrou 5 (clé bilingue archivistique) OUVERT</strong>.</p>

    <p>Pourquoi le verrou 5 est-il mathématiquement indispensable? Notre <strong>théorème d'équivocation et d'identifiabilité lexicale de Shannon</strong> calcule l'incertitude exacte restante sur les <code>{_fmt_fr_int(p8['inverse_h2_types_l1'])}</code> radicaux de couche 1 et les <code>{_fmt_fr_int(corp['clean_body_tokens'])}</code> mots courants à travers une cascade monotone en cinq étapes. Les contraintes internes éliminent déjà un remarquable <strong><code>-{_fmt_fr_num(p10['internal_equivocation_drop_pct'], 1)} %</code></strong> de l'incertitude (de <code>{_fmt_fr_num(p10['stage0_h_tok'], 3)}</code> à <strong><code>{_fmt_fr_num(p10['stage4_h_tok'], 3)}</code> bits/mot</strong>, <code>z = {_fmt_fr_num(p10['stage4_z'], 2)}</code>). Les moteurs grammaticaux fréquents tombent à <strong><code>{_fmt_fr_num(p10['func_drivers_h_bits'], 2)}</code> bit/mot</strong> et les pivots centraux à <strong><code>{_fmt_fr_num(p10['rosetta_hubs_h_bits'], 2)}</code> bit/mot</strong>. Mais les espèces botaniques rares d'un seul folio de l'acte I restent piégées derrière une <strong>barrière d'automorphisme de <code>{_fmt_fr_num(p10['rare_botanical_h_bits'], 2)}</code> bits — <code>{_fmt_fr_num(p10['automorphism_barrier_ratio'], 2)}&times;</code> plus haute</strong> (<code>z = +{_fmt_fr_num(p10['automorphism_barrier_z'], 2)}</code>) : deux plantes rares jouant exactement le même rôle structural sont interchangeables sans violer aucune règle interne! Briser cette symétrie exige des ancres bilingues externes : seulement <strong><code>k_min = {p10['k_min_optimal_50pct']}</code> ancres pivots optimales</strong> (ou <code>{p10['k_min_freq_50pct']}</code> par fréquence — à peine <code>1,3 à 2,9</code> pages du cahier 8 arraché) déverrouilleraient plus de la moitié des recettes sous <code>1,0</code> bit, et retrouver le cahier 8 complet de 12 pages (<code>168</code> entrées) déverrouillerait <strong><code>{_fmt_fr_num(p10['quire8_168_act5_pct'], 2)} %</code></strong> de l'acte V (<code>z = +{_fmt_fr_num(p10['quire8_168_z'], 2)}</code>).</p>

    <table class="data-table">
      <thead>
        <tr>
          <th>Étape</th>
          <th>Couche de contrainte interne ajoutée</th>
          <th class="num">H_tok (bits/mot)</th>
          <th class="num">Réduction</th>
          <th class="num">Acte V &lt; 1,0 bit</th>
        </tr>
      </thead>
      <tbody>
        {"".join(casc_rows_html)}
      </tbody>
    </table>

    {_plate_fr("14")}

    <h3 class="sub-head">7.3 La chasse à la clé arrachée : liste de vérification archivistique en 60 secondes (Italie du Nord)</h3>
    <div class="two-col">
      <div class="card-box yes">
        <h4>Ce que les archivistes doivent chercher (Padoue, Venise, Milan, vallées alpines, ~1420–1520)</h4>
        <ol style="margin-bottom:0;">
          <li><strong>Format matériel :</strong> Feuillets volants en peau de veau ou gardes de reliure près de <code>165 &times; 235 mm</code> portant le numéro de cahier <code>8</code> ou de folios <code>59–64</code>, en encre ferro-gallique brun-noir de largeur de trait voisine de <code>2,90 px</code>.</li>
          <li><strong>Colonne-clé marginale verticale :</strong> Une colonne verticale à l'extrême gauche de glyphes isolés correspondant à l'anneau de <code>17</code> glyphes du folio <code>57v</code> (comme sur le feuillet compagnon survivant <code>66r</code>, <code>33/34 = 97,1 %</code>) accompagnée de gloses en latin ou en volgare.</li>
          <li><strong>Les 10 principaux radicaux pivots :</strong> Radicaux structuraux à 4 cases de fort levier (familles <code>eh</code>, <code>ef</code>, <code>uc</code>, <code>pa</code>, <code>pi</code>, <code>eg</code>, <code>ka</code>, <code>aa</code>, <code>th</code>, <code>tk</code>) indexés près de pots d'apothicaire, termes de bains ou simples végétaux.</li>
          <li><strong>Vérification instantanée en 60 secondes :</strong> Saisissez toute table de gloses dans notre outil hors ligne <code>atlas/translations.html</code> ou lancez <code>python3 src/reading_truth_harness_v16.py --test-key candidate.json</code> pour tester les verrous 1 à 3 sur-le-champ.</li>
        </ol>
      </div>
      <div class="card-box">
        <h4>Remerciements institutionnels et reproductibilité ouverte</h4>
        <p>{_esc(attr_fr['acknowledgment_statement'])}</p>
        <p><strong>Citation recommandée des images sources :</strong> <em>Le manuscrit de Voynich</em>, <strong>Beinecke MS 408</strong>, {_esc(YALE_REPO_FR)} (identifiant de fac-similé numérique <code>2002046</code>, <a href="{_esc(BEINECKE_URL)}" style="color:var(--navy);">{_esc(BEINECKE_URL)}</a>).</p>
        <p><strong>Direction du projet :</strong> {_esc(DIRECTION_CREDIT_FR)}.</p>
        <p style="margin-bottom:0;"><strong>Vérifier chaque résultat localement :</strong> Décompressez l'ensemble hors ligne et exécutez :<br/>
        <code>python3 -m unittest discover -s tests -v</code><br/>
        Confirmant la réussite à 100 % des <code>{corp['blind_tests_total']}</code> tests aveugles figés de la chambre 1 et des tests publics bilingues, puis contrôlez les empreintes via <code>shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt</code>.</p>
      </div>
    </div>

    <h3 class="sub-head">7.4 {_esc(ai_fr['title'])}</h3>
    <div class="ai-disclosure-box">
      <p class="ai-disclosure-lead">{_format_inline_italics(ai_fr['lead'])}</p>
      <div class="ai-grid">
        {ai_fr_cards_html}
      </div>
      <div class="ai-verdict-bar">{_format_inline_italics(ai_fr['verdict_bar'])}</div>
    </div>

    <footer class="report-colophon">
      <span><strong>Beinecke MS 408 (Le manuscrit de Voynich) : Étude informatique et forensique indépendante</strong> &middot; {_esc(DIRECTION_CREDIT_FR)}</span>
      <span>{_esc(YALE_REPO_FR)} (ID 2002046) &middot; {today_str}</span>
    </footer>
  </section>

</article>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 3. UPGRADED BILINGUAL INTERACTIVE PUBLIC PORTAL (public_edition/index.html)
# ---------------------------------------------------------------------------


def build_bilingual_portal_html(data: dict[str, Any], linkedin_url: str = DEFAULT_LINKEDIN_URL) -> str:
    """Build calm, authoritative 5-section Bilingual Editorial Publication (`public_edition/index.html`).

    Defaults to English (`data-lang="en"`) and switches seamlessly to Canadian French
    (`data-lang="fr"`, `<html lang="fr-CA">`) whenever `#lang=fr` / `?lang=fr` is present
    or the user clicks the top-bar `Français (CA)` toggle. Preserves `#lang=fr` across all
    section jumps and methodology tabs.
    """
    ui_en = data["ui"]["en"]
    hero_en = ui_en["hero"]
    meta = data["metadata"]
    attr_en = meta["attribution_en"]
    rep_en = ui_en["reports"]

    cta_static_html = "".join(
        f'<a class="btn btn-{"primary" if btn["style"] == "primary" else "secondary"}" '
        f'href="{_esc(btn["href"])}">{_esc(btn["label"])}</a>'
        for btn in ui_en["cta_buttons"]
    )

    quiet_links_static_html = ' <span class="sep" aria-hidden="true">&middot;</span> '.join(
        f'<a href="{_esc(lk["href"])}" target="_blank" rel="noopener">{_esc(lk["label"])}</a>'
        for lk in hero_en["quiet_links"]
    )

    kpi_static_html = "".join(
        f'<div class="metric-item"><div class="metric-val">{_esc(k["value"])}</div>'
        f'<div class="metric-lbl">{_esc(k["label"])}</div></div>'
        for k in ui_en["kpi_cards"]
    )

    # Static fallback list for #reports left column (includes ../MANUSCRIPT_MONOGRAPH.pdf for Stage-2 CF rewrite)
    docs_static_html = []
    for doc in rep_en["documents"]:
        alt_part = (
            f' <a class="doc-alt" href="{_esc(doc["alt_href"])}">{_esc(doc["alt_label"])}</a>'
            if doc.get("alt_href")
            else ""
        )
        docs_static_html.append(
            f'<li class="doc-row">'
            f'<div><div class="doc-title">{_esc(doc["title"])}</div>'
            f'<div class="doc-meta">{_esc(doc["meta"])}</div></div>'
            f'<div class="doc-actions"><a class="doc-link" href="{_esc(doc["href"])}">{_esc(doc["action_label"])}</a>{alt_part}</div>'
            f"</li>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(ui_en['page_title'])}</title>
  <style>
    :root {{
      --bg: #faf8f4;
      --surface: #ffffff;
      --surface-subtle: #f5f1e8;
      --border: #e2dcd0;
      --border-strong: #cfc6b5;
      --ink: #1a202c;
      --ink-secondary: #4a5568;
      --ink-muted: #64748b;
      --navy: #1b365d;
      --navy-hover: #132744;
      --gold: #9a732e;
      --gold-tint: #fcf9f2;
      --gold-border: #e5d8bc;
      --sage: #1e563f;
      --sage-tint: #f3f8f5;
      --sage-border: #c5ddd0;
      --rose: #8b2c2c;
      --rose-tint: #fdf5f5;
      --rose-border: #e6c8c8;
      --slate-tint: #f3f5f9;
      --slate-border: #ccd5e3;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
      --shadow-hover: 0 4px 12px rgba(15, 23, 42, 0.07);
      --serif: Georgia, "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, serif;
      --sans: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      --mono: "SF Mono", ui-monospace, Menlo, Consolas, monospace;
      --radius: 6px;
      --max-w: 1040px;
    }}
    *, *::before, *::after {{ box-sizing: border-box; }}
    html {{
      scroll-behavior: smooth;
      scroll-padding-top: 76px;
    }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--serif);
      font-size: 16px;
      line-height: 1.65;
      overflow-x: clip;
      -webkit-font-smoothing: antialiased;
    }}
    a {{
      color: var(--navy);
      text-underline-offset: 3px;
      text-decoration-thickness: 1px;
    }}
    a:hover {{ color: var(--navy-hover); }}
    :focus-visible {{
      outline: 2px solid var(--navy);
      outline-offset: 2px;
    }}
    code {{
      font-family: var(--mono);
      font-size: 0.84em;
      background: var(--surface-subtle);
      color: var(--ink);
      padding: 1px 5px;
      border-radius: 3px;
    }}

    .container {{
      max-width: var(--max-w);
      margin: 0 auto;
      padding-inline: clamp(18px, 3.2vw, 32px);
    }}

    /* ---- SINGLE-ROW EDITORIAL HEADER ---- */
    header.site-header {{
      position: sticky;
      top: 0;
      z-index: 90;
      background: rgba(250, 248, 244, 0.95);
      border-bottom: 1px solid var(--border);
      backdrop-filter: blur(10px);
    }}
    .site-header-inner {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 0 clamp(16px, 2.8vw, 28px);
      min-height: 58px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      font-family: var(--sans);
    }}
    .site-brand {{
      display: inline-flex;
      align-items: baseline;
      gap: 6px;
      text-decoration: none;
      white-space: nowrap;
      flex-shrink: 0;
      color: var(--ink);
      font-size: 0.86rem;
      letter-spacing: -0.01em;
    }}
    .site-brand strong {{
      font-family: var(--serif);
      font-weight: 700;
      color: var(--navy);
      font-size: 0.94rem;
    }}
    .site-brand .brand-sep {{ color: var(--border-strong); }}
    .site-brand #brand-edition {{
      color: var(--ink-secondary);
      font-weight: 500;
      font-size: 0.78rem;
    }}

    nav.site-nav {{
      display: flex;
      align-items: center;
      flex-wrap: nowrap;
      gap: 16px;
      white-space: nowrap;
      overflow-x: auto;
      scrollbar-width: none;
      min-width: 0;
    }}
    nav.site-nav::-webkit-scrollbar {{ display: none; }}
    nav.site-nav a {{
      color: var(--ink-secondary);
      text-decoration: none;
      font-size: 0.81rem;
      font-weight: 500;
      padding: 6px 1px;
      border-bottom: 2px solid transparent;
      transition: color 0.15s, border-color 0.15s;
      flex-shrink: 0;
    }}
    nav.site-nav a:hover {{
      color: var(--navy);
      border-bottom-color: var(--gold);
    }}

    .lang-toggle {{
      display: inline-flex;
      align-items: center;
      background: #efeae0;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 2px;
      flex-shrink: 0;
    }}
    .lang-btn {{
      font-family: var(--sans);
      font-size: 0.74rem;
      font-weight: 600;
      border: none;
      border-radius: 4px;
      padding: 4px 9px;
      cursor: pointer;
      background: transparent;
      color: var(--ink-secondary);
      white-space: nowrap;
      transition: background 0.15s, color 0.15s;
    }}
    .lang-btn.active {{
      background: var(--surface);
      color: var(--navy);
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
    }}
    .lang-btn:hover:not(.active) {{ color: var(--ink); }}

    /* ---- CALM EDITORIAL HERO ---- */
    section.hero {{
      padding: clamp(44px, 6vw, 68px) 0 clamp(36px, 5vw, 52px);
      border-bottom: 1px solid var(--border);
      background: var(--bg);
    }}
    .hero-kicker {{
      font-family: var(--sans);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--gold);
      margin: 0 0 14px;
    }}
    .hero h1 {{
      margin: 0 0 10px;
      font-family: var(--serif);
      font-size: clamp(2.0rem, 3.6vw, 2.75rem);
      font-weight: 700;
      line-height: 1.14;
      letter-spacing: -0.02em;
      color: var(--ink);
      max-width: 24ch;
    }}
    .hero-subtitle {{
      margin: 0 0 18px;
      font-family: var(--serif);
      font-style: italic;
      font-size: clamp(1.12rem, 1.8vw, 1.32rem);
      font-weight: 400;
      line-height: 1.38;
      color: var(--navy);
      max-width: 44ch;
    }}
    .hero-abstract {{
      margin: 0 0 16px;
      font-size: 1.0rem;
      line-height: 1.68;
      color: var(--ink-secondary);
      max-width: 68ch;
    }}
    .hero-attribution {{
      margin: 0 0 26px;
      font-family: var(--sans);
      font-size: 0.84rem;
      line-height: 1.5;
      color: var(--ink-muted);
    }}

    .hero-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      margin-bottom: 16px;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      font-family: var(--sans);
      font-size: 0.88rem;
      font-weight: 600;
      text-decoration: none;
      padding: 11px 18px;
      border-radius: var(--radius);
      border: 1px solid var(--navy);
      cursor: pointer;
      transition: background 0.15s, color 0.15s, border-color 0.15s, box-shadow 0.15s;
    }}
    .btn-primary {{
      background: var(--navy);
      color: #ffffff;
      border-color: var(--navy);
      box-shadow: var(--shadow);
    }}
    .btn-primary:hover {{
      background: var(--navy-hover);
      border-color: var(--navy-hover);
      color: #ffffff;
    }}
    .btn-secondary {{
      background: var(--surface);
      color: var(--navy);
      border-color: var(--border-strong);
      box-shadow: var(--shadow);
    }}
    .btn-secondary:hover {{
      border-color: var(--navy);
      background: #fdfcf9;
      color: var(--navy-hover);
    }}

    .hero-quiet-links {{
      font-family: var(--sans);
      font-size: 0.82rem;
      color: var(--ink-muted);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-bottom: 30px;
    }}
    .hero-quiet-links a {{
      color: var(--ink-secondary);
      text-decoration: underline;
      text-decoration-color: var(--border-strong);
    }}
    .hero-quiet-links a:hover {{
      color: var(--navy);
      text-decoration-color: var(--navy);
    }}
    .hero-quiet-links .sep {{ color: var(--border-strong); }}

    .metric-strip {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      border-top: 1px solid var(--border);
      padding-top: 20px;
      gap: 16px;
    }}
    .metric-item {{
      border-left: 1px solid var(--border);
      padding-left: 14px;
    }}
    .metric-item:first-child {{
      border-left: none;
      padding-left: 0;
    }}
    .metric-val {{
      font-family: var(--mono);
      font-size: 1.18rem;
      font-weight: 700;
      color: var(--navy);
      line-height: 1.2;
    }}
    .metric-lbl {{
      font-family: var(--sans);
      font-size: 0.78rem;
      color: var(--ink-secondary);
      margin-top: 4px;
      line-height: 1.3;
    }}

    /* ---- MAIN SECTIONS ---- */
    main {{ padding-bottom: 56px; }}
    section.ed-section {{
      padding-block: clamp(42px, 5.5vw, 64px);
      border-bottom: 1px solid var(--border);
    }}
    section.ed-section:last-of-type {{ border-bottom: none; }}
    .section-head {{
      margin-bottom: 28px;
      max-width: 720px;
    }}
    .section-kicker {{
      font-family: var(--sans);
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.11em;
      text-transform: uppercase;
      color: var(--gold);
      margin: 0 0 8px;
    }}
    .section-head h2 {{
      margin: 0 0 8px;
      font-family: var(--serif);
      font-size: clamp(1.5rem, 2.4vw, 1.9rem);
      font-weight: 700;
      line-height: 1.2;
      letter-spacing: -0.015em;
      color: var(--ink);
    }}
    .section-head p {{
      margin: 0;
      font-family: var(--sans);
      font-size: 0.93rem;
      line-height: 1.58;
      color: var(--ink-secondary);
    }}

    /* ---- SECTION 1: AUTHOR'S NOTE ---- */
    .author-note-card {{
      max-width: 780px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 3px solid var(--gold);
      border-radius: var(--radius);
      padding: clamp(22px, 3.5vw, 34px) clamp(22px, 4vw, 38px);
      box-shadow: var(--shadow);
    }}
    .author-note-kicker {{
      font-family: var(--sans);
      font-size: 0.71rem;
      font-weight: 700;
      letter-spacing: 0.10em;
      text-transform: uppercase;
      color: var(--gold);
      margin: 0 0 6px;
    }}
    .author-note-card h2 {{
      margin: 0 0 16px;
      font-family: var(--serif);
      font-size: 1.42rem;
      color: var(--ink);
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }}
    .author-note-card p {{
      margin: 0 0 13px;
      font-size: 0.98rem;
      line-height: 1.7;
      color: var(--ink);
    }}
    .author-note-closing {{
      margin-top: 20px;
      padding-top: 14px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 1.0rem;
      color: var(--navy);
    }}
    .author-note-closing em {{
      color: var(--ink-secondary);
      font-style: italic;
    }}

    /* ---- SECTION 2: 6 KEY FINDINGS + 14 PLATES DISCLOSURE ---- */
    .findings-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 20px;
      margin-bottom: 24px;
    }}
    .finding-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: box-shadow 0.16s, border-color 0.16s;
    }}
    .finding-card:hover {{
      box-shadow: var(--shadow-hover);
      border-color: var(--border-strong);
    }}
    .finding-media {{
      background: #fdfcf9;
      border-bottom: 1px solid var(--border);
      padding: 12px;
      cursor: zoom-in;
      position: relative;
    }}
    .finding-media img {{
      width: 100%;
      height: 196px;
      object-fit: contain;
      display: block;
      background: #ffffff;
      border-radius: 3px;
    }}
    .finding-zoom-tag {{
      position: absolute;
      right: 14px;
      bottom: 14px;
      font-family: var(--sans);
      font-size: 0.70rem;
      font-weight: 600;
      color: var(--navy);
      background: rgba(255, 255, 255, 0.94);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 2px 8px;
    }}
    .finding-body {{
      padding: 18px 20px 20px;
      display: flex;
      flex-direction: column;
      flex: 1;
    }}
    .finding-meta {{
      font-family: var(--sans);
      font-size: 0.71rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--gold);
      margin-bottom: 6px;
    }}
    .finding-body h3 {{
      margin: 0 0 9px;
      font-family: var(--serif);
      font-size: 1.12rem;
      line-height: 1.3;
      color: var(--ink);
    }}
    .finding-body p {{
      margin: 0 0 14px;
      font-family: var(--sans);
      font-size: 0.87rem;
      line-height: 1.58;
      color: var(--ink-secondary);
      flex: 1;
    }}
    .finding-metric {{
      font-family: var(--mono);
      font-size: 0.73rem;
      line-height: 1.45;
      color: var(--navy);
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 7px 10px;
    }}

    details.plates-disclosure {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
    }}
    details.plates-disclosure > summary {{
      list-style: none;
      cursor: pointer;
      padding: 14px 18px;
      font-family: var(--sans);
      font-size: 0.90rem;
      font-weight: 600;
      color: var(--navy);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      user-select: none;
    }}
    details.plates-disclosure > summary::-webkit-details-marker {{ display: none; }}
    details.plates-disclosure > summary::after {{
      content: "+";
      font-family: var(--mono);
      font-size: 1.1rem;
      color: var(--gold);
      font-weight: 600;
    }}
    details.plates-disclosure[open] > summary {{
      border-bottom: 1px solid var(--border);
    }}
    details.plates-disclosure[open] > summary::after {{
      content: "\\2212";
    }}
    .plates-grid {{
      padding: 18px;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
    }}
    .plate-card {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 10px;
      cursor: zoom-in;
      transition: border-color 0.15s, box-shadow 0.15s;
    }}
    .plate-card:hover {{
      border-color: var(--navy);
      box-shadow: var(--shadow-hover);
    }}
    .plate-card img {{
      width: 100%;
      height: 150px;
      object-fit: contain;
      background: #ffffff;
      border-radius: 3px;
      display: block;
      margin-bottom: 8px;
    }}
    .plate-card h4 {{
      margin: 0 0 4px;
      font-family: var(--sans);
      font-size: 0.80rem;
      line-height: 1.35;
      color: var(--ink);
    }}
    .plate-card p {{
      margin: 0;
      font-family: var(--sans);
      font-size: 0.72rem;
      line-height: 1.42;
      color: var(--ink-muted);
    }}

    /* ---- SECTION 3: SELECTED FOLIO CASE STUDIES ---- */
    .controls-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 20px;
      font-family: var(--sans);
    }}
    .filter-pills {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .pill-btn {{
      font-family: var(--sans);
      font-size: 0.80rem;
      font-weight: 500;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink-secondary);
      padding: 6px 12px;
      border-radius: 999px;
      cursor: pointer;
      transition: background 0.14s, color 0.14s, border-color 0.14s;
    }}
    .pill-btn:hover {{
      border-color: var(--navy);
      color: var(--navy);
    }}
    .pill-btn.active {{
      background: var(--navy);
      color: #ffffff;
      border-color: var(--navy);
      font-weight: 600;
    }}
    .search-group {{
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .search-input {{
      font-family: var(--sans);
      font-size: 0.84rem;
      padding: 7px 12px;
      border-radius: var(--radius);
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--ink);
      min-width: 230px;
    }}
    .search-input:focus {{
      outline: 2px solid var(--navy);
      outline-offset: 1px;
      border-color: var(--navy);
    }}
    .result-counter {{
      font-family: var(--sans);
      font-size: 0.80rem;
      color: var(--ink-muted);
    }}

    .passage-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px;
      margin-bottom: 18px;
      box-shadow: var(--shadow);
    }}
    .passage-head {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: baseline;
      gap: 10px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 12px;
      margin-bottom: 16px;
    }}
    .passage-head h3 {{
      margin: 0;
      font-family: var(--serif);
      font-size: 1.12rem;
      line-height: 1.3;
      color: var(--ink);
    }}
    .passage-badges {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      font-family: var(--sans);
    }}
    .p-badge {{
      font-size: 0.72rem;
      font-weight: 600;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      padding: 2px 8px;
      border-radius: 4px;
      color: var(--ink-secondary);
      white-space: normal;
      max-width: 100%;
      overflow-wrap: break-word;
    }}
    .passage-layout {{
      display: grid;
      grid-template-columns: 188px 1fr;
      gap: 20px;
      align-items: start;
    }}
    .passage-media img.hero-thumb {{
      width: 100%;
      height: 230px;
      object-fit: cover;
      border-radius: 4px;
      border: 1px solid var(--border-strong);
      cursor: zoom-in;
      display: block;
      margin-bottom: 8px;
    }}
    .mini-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 5px;
      margin-bottom: 7px;
    }}
    .mini-tile {{
      text-align: center;
      font-family: var(--sans);
      font-size: 0.64rem;
      color: var(--ink-muted);
      line-height: 1.2;
    }}
    .mini-tile img {{
      width: 100%;
      height: 46px;
      object-fit: cover;
      border-radius: 3px;
      border: 1px solid var(--border);
      display: block;
      margin-bottom: 2px;
      cursor: zoom-in;
    }}
    .yale-caption {{
      font-family: var(--sans);
      font-size: 0.69rem;
      color: var(--ink-muted);
      line-height: 1.35;
    }}

    .dual-tracks {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }}
    .track-panel {{
      border-radius: 5px;
      padding: 14px 16px;
      font-size: 0.89rem;
      line-height: 1.56;
    }}
    .track-panel.t1 {{
      background: var(--sage-tint);
      border: 1px solid var(--sage-border);
      border-left: 3px solid var(--sage);
    }}
    .track-panel.t3 {{
      background: var(--gold-tint);
      border: 1px solid var(--gold-border);
      border-left: 3px solid var(--gold);
    }}
    .track-panel h4 {{
      margin: 0 0 8px;
      font-family: var(--sans);
      font-size: 0.74rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }}
    .track-panel.t1 h4 {{ color: var(--sage); }}
    .track-panel.t3 h4 {{ color: var(--gold); }}
    .track-panel p {{
      margin: 0 0 10px;
      font-family: var(--sans);
      font-size: 0.85rem;
      color: var(--ink);
    }}
    .track-panel p.track-lead {{
      font-family: var(--serif);
      font-size: 0.90rem;
      font-weight: 600;
      color: var(--ink);
    }}
    .meter-wrap {{
      margin: 10px 0;
      font-family: var(--sans);
      font-size: 0.75rem;
      color: var(--ink-secondary);
    }}
    .meter-track {{
      height: 6px;
      background: #eadfc8;
      border-radius: 3px;
      overflow: hidden;
      margin-top: 4px;
    }}
    .meter-fill {{
      height: 100%;
      background: var(--gold);
    }}
    .boundary-box {{
      font-family: var(--sans);
      font-size: 0.75rem;
      line-height: 1.48;
      background: rgba(255, 255, 255, 0.75);
      border: 1px solid var(--gold-border);
      border-radius: 4px;
      padding: 8px 10px;
      margin-top: 10px;
      color: var(--ink-secondary);
    }}
    details.track-details {{
      margin-top: 10px;
      font-family: var(--sans);
    }}
    details.track-details > summary {{
      cursor: pointer;
      font-size: 0.77rem;
      font-weight: 600;
      color: var(--navy);
      padding: 4px 0;
    }}
    .step-list {{
      margin: 8px 0 8px 18px;
      padding: 0;
      font-size: 0.80rem;
      line-height: 1.48;
      color: var(--ink-secondary);
    }}
    .step-list li {{ margin-bottom: 5px; }}
    .forensic-note {{
      font-size: 0.76rem;
      line-height: 1.45;
      background: rgba(255, 255, 255, 0.8);
      border: 1px solid var(--sage-border);
      border-radius: 4px;
      padding: 7px 9px;
      margin-top: 6px;
      color: var(--ink-secondary);
    }}
    .folios-expand-row {{
      margin-top: 22px;
      text-align: center;
    }}

    /* ---- SECTION 4: ACCESSIBLE 3-TAB METHODOLOGY + RESPONSIVE TABLES ---- */
    .method-tablist {{
      display: flex;
      align-items: stretch;
      gap: 4px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 0;
      overflow-x: auto;
      scrollbar-width: none;
    }}
    .method-tablist::-webkit-scrollbar {{ display: none; }}
    .method-tab {{
      position: relative;
      appearance: none;
      background: transparent;
      border: none;
      padding: 12px 18px;
      font-family: var(--sans);
      font-size: 0.86rem;
      font-weight: 600;
      color: var(--ink-secondary);
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
      transition: color 0.15s;
    }}
    .method-tab:hover {{ color: var(--navy); }}
    .method-tab[aria-selected="true"] {{ color: var(--navy); }}
    .method-tab[aria-selected="true"]::after {{
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      bottom: -1px;
      height: 3px;
      background: var(--navy);
    }}

    .method-panel {{
      margin: 0;
      padding: 0;
      border: none;
    }}
    .tabpanel-inner {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: none;
      border-radius: 0 0 var(--radius) var(--radius);
      padding: 22px 24px 24px;
      box-shadow: var(--shadow);
    }}

    /* Responsive Tables with Container Queries */
    .table-wrapper {{
      container-type: inline-size;
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 5px;
      background: var(--surface);
      margin-top: 10px;
    }}
    table.ed-table {{
      width: 100%;
      border-collapse: collapse;
      font-family: var(--sans);
      font-size: 0.82rem;
      line-height: 1.48;
      text-align: left;
    }}
    table.ed-table thead th {{
      position: sticky;
      top: 0;
      z-index: 2;
      background: var(--surface-subtle);
      color: var(--navy);
      font-weight: 700;
      font-size: 0.76rem;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      padding: 10px 12px;
      border-bottom: 1px solid var(--border-strong);
      white-space: nowrap;
    }}
    table.ed-table td {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      vertical-align: top;
      color: var(--ink);
    }}
    table.ed-table tbody tr:last-child td {{ border-bottom: none; }}
    table.ed-table tbody tr:nth-child(even) {{ background: #fcfbf8; }}
    table.ed-table.compact {{ font-size: 0.74rem; }}
    table.ed-table.compact th,
    table.ed-table.compact td {{ padding: 6px 8px; }}

    @container (width < 680px) {{
      table.ed-table.stackable thead {{ display: none; }}
      table.ed-table.stackable,
      table.ed-table.stackable tbody,
      table.ed-table.stackable tr,
      table.ed-table.stackable td {{
        display: block;
        width: 100%;
      }}
      table.ed-table.stackable tr {{
        border-bottom: 1px solid var(--border-strong);
        padding: 10px 12px;
      }}
      table.ed-table.stackable tr:last-child {{ border-bottom: none; }}
      table.ed-table.stackable td {{
        border: none;
        padding: 4px 0;
      }}
      table.ed-table.stackable td::before {{
        content: attr(data-label);
        display: block;
        font-size: 0.70rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--ink-muted);
        margin-bottom: 2px;
      }}
    }}

    .verdict-chip {{
      display: inline-block;
      font-size: 0.68rem;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 3px;
      letter-spacing: 0.03em;
      margin-top: 4px;
    }}
    .verdict-chip.forest {{ background: var(--sage-tint); color: var(--sage); border: 1px solid var(--sage-border); }}
    .verdict-chip.indigo {{ background: var(--slate-tint); color: var(--navy); border: 1px solid var(--slate-border); }}
    .verdict-chip.crimson {{ background: var(--rose-tint); color: var(--rose); border: 1px solid var(--rose-border); }}
    .verdict-chip.teal {{ background: var(--gold-tint); color: var(--gold); border: 1px solid var(--gold-border); }}

    /* AI Methodology Grid inside Tab 2 */
    .ai-lead {{
      margin: 0 0 18px;
      font-family: var(--sans);
      font-size: 0.92rem;
      color: var(--ink-secondary);
      max-width: 72ch;
    }}
    .ai-grid {{
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 16px;
      margin-bottom: 16px;
    }}
    .ai-card {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-top: 2px solid var(--navy);
      border-radius: 5px;
      padding: 15px 17px;
      font-family: var(--sans);
      font-size: 0.85rem;
      line-height: 1.56;
      color: var(--ink-secondary);
    }}
    .ai-badge {{
      display: inline-block;
      font-size: 0.66rem;
      font-weight: 700;
      letter-spacing: 0.07em;
      text-transform: uppercase;
      color: var(--gold);
      margin-bottom: 5px;
    }}
    .ai-card h3 {{
      margin: 0 0 7px;
      font-family: var(--serif);
      font-size: 1.0rem;
      color: var(--ink);
    }}
    .ai-card p {{ margin: 0; }}
    .ai-verdict {{
      background: var(--sage-tint);
      border: 1px solid var(--sage-border);
      border-left: 3px solid var(--sage);
      border-radius: 5px;
      padding: 12px 15px;
      font-family: var(--sans);
      font-size: 0.85rem;
      font-weight: 600;
      color: var(--sage);
    }}

    /* ---- SECTION 5: REPORTS, REPRODUCIBLE CODE & CONTACT ---- */
    .reports-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 24px;
      align-items: start;
    }}
    .reports-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 22px 24px;
      box-shadow: var(--shadow);
      font-family: var(--sans);
    }}
    .reports-card h3 {{
      margin: 0 0 8px;
      font-family: var(--serif);
      font-size: 1.18rem;
      color: var(--ink);
    }}
    .reports-intro {{
      margin: 0 0 16px;
      font-size: 0.86rem;
      color: var(--ink-secondary);
      line-height: 1.52;
    }}
    ul.doc-list {{
      list-style: none;
      margin: 0 0 18px;
      padding: 0;
      border-top: 1px solid var(--border);
    }}
    li.doc-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 14px;
      padding: 12px 0;
      border-bottom: 1px solid var(--border);
    }}
    .doc-title {{
      font-weight: 600;
      font-size: 0.88rem;
      color: var(--ink);
    }}
    .doc-meta {{
      font-size: 0.76rem;
      color: var(--ink-muted);
      margin-top: 2px;
    }}
    .doc-actions {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }}
    .doc-link {{
      font-size: 0.79rem;
      font-weight: 600;
      color: var(--navy);
      background: var(--surface-subtle);
      border: 1px solid var(--border-strong);
      border-radius: 4px;
      padding: 5px 10px;
      text-decoration: none;
      white-space: nowrap;
    }}
    .doc-link:hover {{
      background: var(--navy);
      border-color: var(--navy);
      color: #ffffff;
    }}
    .doc-alt {{
      font-size: 0.76rem;
      color: var(--ink-muted);
      text-decoration: underline;
    }}

    .workbench-box {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 13px 15px;
    }}
    .workbench-box a.wb-main {{
      font-weight: 600;
      font-size: 0.87rem;
      color: var(--navy);
    }}
    .workbench-box p {{
      margin: 5px 0 8px;
      font-size: 0.79rem;
      line-height: 1.48;
      color: var(--ink-secondary);
    }}
    .workbench-box .wb-sub {{
      font-size: 0.76rem;
      color: var(--ink-muted);
    }}

    .bibtex-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 8px;
    }}
    .bibtex-label {{
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--ink-muted);
    }}
    .copy-controls {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
    }}
    .copy-btn {{
      font-family: var(--sans);
      font-size: 0.77rem;
      font-weight: 600;
      background: var(--surface);
      color: var(--navy);
      border: 1px solid var(--border-strong);
      border-radius: 4px;
      padding: 4px 10px;
      cursor: pointer;
    }}
    .copy-btn:hover {{
      border-color: var(--navy);
      background: var(--surface-subtle);
    }}
    .copy-tip {{
      font-size: 0.75rem;
      font-weight: 600;
      color: var(--sage);
      min-width: 1px;
    }}
    pre.bibtex-pre {{
      margin: 0 0 18px;
      padding: 12px 14px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 5px;
      overflow-x: auto;
      font-family: var(--mono);
      font-size: 0.74rem;
      line-height: 1.5;
      color: var(--ink);
    }}
    pre.bibtex-pre code {{
      background: transparent;
      padding: 0;
      font-size: inherit;
    }}

    .cli-box {{
      margin-bottom: 18px;
      padding: 12px 14px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 5px;
    }}
    .cli-box .bibtex-label {{ display: block; margin-bottom: 6px; }}
    .cli-box code {{
      display: block;
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 6px 9px;
      margin-top: 5px;
      font-size: 0.75rem;
      overflow-x: auto;
    }}

    .contact-block {{
      padding-top: 14px;
      border-top: 1px solid var(--border);
    }}
    .contact-block h4 {{
      margin: 0 0 6px;
      font-family: var(--serif);
      font-size: 0.98rem;
      color: var(--ink);
    }}
    .contact-block p {{
      margin: 0 0 12px;
      font-size: 0.81rem;
      line-height: 1.52;
      color: var(--ink-secondary);
    }}
    .contact-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .contact-chip {{
      font-size: 0.80rem;
      font-weight: 600;
      color: var(--navy);
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 6px 11px;
      text-decoration: none;
    }}
    .contact-chip:hover {{
      border-color: var(--navy);
      background: var(--surface);
    }}

    /* ---- QUIET EDITORIAL FOOTER ---- */
    footer.site-footer {{
      border-top: 1px solid var(--border);
      background: var(--surface-subtle);
      padding: 28px 0 36px;
      font-family: var(--sans);
      font-size: 0.80rem;
      line-height: 1.6;
      color: var(--ink-secondary);
    }}
    .footer-grid {{
      display: grid;
      grid-template-columns: 1.5fr 1fr;
      gap: 24px;
    }}
    .footer-grid h3 {{
      margin: 0 0 6px;
      font-family: var(--serif);
      font-size: 0.95rem;
      color: var(--ink);
    }}
    .footer-grid p {{ margin: 0 0 8px; }}

    /* ---- NATIVE DIALOG LIGHTBOX ---- */
    dialog.plate-lightbox {{
      padding: 0;
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      background: var(--surface);
      color: var(--ink);
      max-width: min(94vw, 1080px);
      max-height: 92vh;
      width: auto;
      box-shadow: 0 20px 50px rgba(15, 23, 42, 0.25);
    }}
    dialog.plate-lightbox:modal {{
      overscroll-behavior: contain;
    }}
    dialog.plate-lightbox::backdrop {{
      background: rgba(15, 23, 42, 0.72);
      backdrop-filter: blur(4px);
      overflow: hidden;
      overscroll-behavior: contain;
    }}
    .lightbox-inner {{
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-height: 90vh;
      overflow: auto;
    }}
    .lightbox-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
      font-family: var(--sans);
    }}
    .lightbox-top h3 {{
      margin: 0;
      font-family: var(--serif);
      font-size: 1.02rem;
      color: var(--ink);
    }}
    .lightbox-close {{
      font-family: var(--sans);
      font-size: 0.80rem;
      font-weight: 600;
      background: var(--surface-subtle);
      color: var(--navy);
      border: 1px solid var(--border-strong);
      border-radius: 4px;
      padding: 5px 12px;
      cursor: pointer;
      flex-shrink: 0;
    }}
    .lightbox-close:hover {{
      background: var(--navy);
      border-color: var(--navy);
      color: #ffffff;
    }}
    .lightbox-inner img {{
      max-width: 100%;
      max-height: 70vh;
      object-fit: contain;
      display: block;
      margin: 0 auto;
      background: #ffffff;
    }}
    .lightbox-cap {{
      margin: 0;
      font-family: var(--sans);
      font-size: 0.82rem;
      line-height: 1.5;
      color: var(--ink-secondary);
    }}

    .findings-grid > *,
    .reports-grid > *,
    .ai-grid > *,
    .dual-tracks > *,
    .passage-layout > *,
    .footer-grid > *,
    .metric-strip > * {{
      min-width: 0;
    }}
    .finding-metric,
    .hero-attribution,
    .hero-quiet-links a,
    .yale-caption,
    .footer-grid a {{
      overflow-wrap: anywhere;
    }}

    /* ---- RESPONSIVE BREAKPOINTS ---- */
    @media (max-width: 960px) {{
      html {{
        scroll-padding-top: 120px;
      }}
      .site-header-inner {{
        flex-wrap: wrap;
        padding-block: 10px;
        gap: 10px;
      }}
      nav.site-nav {{
        order: 3;
        width: 100%;
        padding-top: 6px;
        border-top: 1px solid var(--border);
        gap: 16px;
      }}
      .findings-grid,
      .reports-grid,
      .ai-grid,
      .dual-tracks,
      .footer-grid {{
        grid-template-columns: 1fr;
      }}
      .plates-grid {{
        grid-template-columns: repeat(2, 1fr);
      }}
      .passage-layout {{
        grid-template-columns: 1fr;
      }}
      .passage-media img.hero-thumb {{
        max-width: 240px;
      }}
      .metric-strip {{
        grid-template-columns: repeat(2, 1fr);
      }}
      .metric-item:nth-child(3) {{
        border-left: none;
        padding-left: 0;
      }}
    }}
    @media (max-width: 640px) {{
      .site-brand .brand-sep,
      .site-brand #brand-edition {{
        display: none;
      }}
      nav.site-nav {{
        flex-wrap: wrap;
        white-space: normal;
        overflow-x: visible;
        row-gap: 4px;
        column-gap: 14px;
      }}
      nav.site-nav a {{
        padding: 4px 1px;
      }}
      .method-tablist {{
        flex-wrap: wrap;
        overflow-x: visible;
        gap: 2px;
      }}
      .method-tab {{
        white-space: normal;
        text-align: left;
        padding: 10px 12px;
        font-size: 0.80rem;
        flex-shrink: 1;
      }}
      .hero-actions .btn {{
        width: 100%;
      }}
    }}
    @media (max-width: 540px) {{
      .plates-grid {{ grid-template-columns: 1fr; }}
      .search-input {{ min-width: 0; width: 100%; }}
      .passage-card {{ padding: 16px 14px; }}
      .tabpanel-inner {{ padding: 16px 14px; }}
      .reports-card {{ padding: 18px 16px; }}
      li.doc-row {{ flex-direction: column; align-items: flex-start; }}
    }}
  </style>
</head>
<body data-portal-ready="false" data-render-errors="0" data-lang="en">

  <header class="site-header">
    <div class="site-header-inner">
      <a class="site-brand" href="#top" id="brand-link">
        <strong>{_esc(ui_en['brand_prefix'])}</strong>
        <span class="brand-sep" aria-hidden="true">&middot;</span>
        <span id="brand-edition">{_esc(ui_en['brand_edition'])}</span>
      </a>
      <nav class="site-nav" id="nav-links" aria-label="Primary navigation">
        <a href="#author-note" data-nav="author_note">{_esc(ui_en['nav']['author_note'])}</a>
        <a href="#findings" data-nav="findings">{_esc(ui_en['nav']['findings'])}</a>
        <a href="#folios" data-nav="folios">{_esc(ui_en['nav']['folios'])}</a>
        <a href="#methodology" data-nav="methodology">{_esc(ui_en['nav']['methodology'])}</a>
        <a href="#reports" data-nav="reports">{_esc(ui_en['nav']['reports'])}</a>
      </nav>
      <div class="lang-toggle" id="lang-toggle" role="group" aria-label="Language">
        <button type="button" class="lang-btn active" data-lang-btn="en" aria-pressed="true">English</button>
        <button type="button" class="lang-btn" data-lang-btn="fr" aria-pressed="false">Français (CA)</button>
      </div>
    </div>
  </header>

  <section class="hero" id="top">
    <div class="container">
      <p class="hero-kicker" id="hero-kicker">{_esc(hero_en['kicker'])}</p>
      <h1 id="hero-title">{_esc(hero_en['title'])}</h1>
      <p class="hero-subtitle" id="hero-subtitle">{_esc(hero_en['subtitle'])}</p>
      <p class="hero-abstract" id="hero-abstract">{_esc(hero_en['abstract'])}</p>
      <p class="hero-attribution" id="hero-attribution">{_esc(hero_en['attribution_line'])}</p>

      <div class="hero-actions" id="hero-cta-grid">
        {cta_static_html}
      </div>

      <div class="hero-quiet-links" id="hero-quiet-links">
        {quiet_links_static_html}
      </div>

      <div class="metric-strip" id="hero-kpi-ribbon">
        {kpi_static_html}
      </div>
    </div>
  </section>

  <main>

    <!-- SECTION 1: AUTHOR'S NOTE -->
    <section class="ed-section" id="author-note" data-author-note-ready="true">
      <div class="container">
        <div id="author-note-container"></div>
      </div>
    </section>

    <!-- SECTION 2: KEY FINDINGS & HONEST LIMITS -->
    <section class="ed-section" id="findings">
      <div class="container">
        <div class="section-head">
          <p class="section-kicker" id="sec-findings-kicker">{_esc(ui_en['sections']['findings']['kicker'])}</p>
          <h2 id="sec-findings-title">{_esc(ui_en['sections']['findings']['title'])}</h2>
          <p id="sec-findings-sub">{_esc(ui_en['sections']['findings']['subtitle'])}</p>
        </div>

        <div class="findings-grid" id="findings-grid"></div>

        <details class="plates-disclosure" id="plates-disclosure">
          <summary id="plates-disclosure-summary">{_esc(ui_en['sections']['findings']['plates_disclosure'])}</summary>
          <div class="plates-grid" id="plates-gallery"></div>
        </details>
      </div>
    </section>

    <!-- SECTION 3: SELECTED FOLIO CASE STUDIES -->
    <section class="ed-section" id="folios">
      <div class="container">
        <div class="section-head">
          <p class="section-kicker" id="sec-folios-kicker">{_esc(ui_en['sections']['folios']['kicker'])}</p>
          <h2 id="sec-folios-title">{_esc(ui_en['sections']['folios']['title'])}</h2>
          <p id="sec-folios-sub">{_esc(ui_en['sections']['folios']['subtitle'])}</p>
        </div>

        <div class="controls-bar">
          <div class="filter-pills" id="sec-filters"></div>
          <div class="search-group">
            <input type="search" id="trans-search" class="search-input" placeholder="{_esc(ui_en['search_placeholder'])}" aria-label="{_esc(ui_en['search_aria'])}" />
            <span class="result-counter" id="trans-count">Showing 4 featured of 18 case studies</span>
          </div>
        </div>

        <div id="translations-container"></div>
        <div class="folios-expand-row" id="folios-expand-row"></div>
      </div>
    </section>

    <!-- SECTION 4: HISTORICAL CONTEXT & METHODOLOGY (3-TAB INTERFACE) -->
    <section class="ed-section" id="methodology">
      <div class="container">
        <div class="section-head">
          <p class="section-kicker" id="sec-methodology-kicker">{_esc(ui_en['sections']['methodology']['kicker'])}</p>
          <h2 id="sec-methodology-title">{_esc(ui_en['sections']['methodology']['title'])}</h2>
          <p id="sec-methodology-sub">{_esc(ui_en['sections']['methodology']['subtitle'])}</p>
        </div>

        <div class="method-tablist" id="method-tablist" role="tablist" aria-label="{_esc(ui_en['sections']['methodology']['tablist_label'])}">
          <button type="button" class="method-tab" role="tab" id="tab-scholarship" aria-controls="panel-scholarship" aria-selected="true" tabindex="0" data-tab="scholarship">{_esc(ui_en['sections']['methodology']['tabs'][0]['label'])}</button>
          <button type="button" class="method-tab" role="tab" id="tab-ai" aria-controls="panel-ai" aria-selected="false" tabindex="-1" data-tab="ai">{_esc(ui_en['sections']['methodology']['tabs'][1]['label'])}</button>
          <button type="button" class="method-tab" role="tab" id="tab-log" aria-controls="panel-log" aria-selected="false" tabindex="-1" data-tab="log">{_esc(ui_en['sections']['methodology']['tabs'][2]['label'])}</button>
        </div>

        <div class="method-panel" role="tabpanel" id="panel-scholarship" aria-labelledby="tab-scholarship" data-panel="scholarship">
          <div class="tabpanel-inner">
            <div class="controls-bar">
              <div class="filter-pills" id="pillar-filters"></div>
              <span class="result-counter" id="pillar-count">Showing 10 / 10 topics</span>
            </div>
            <div id="scholarship-container"></div>
          </div>
        </div>

        <div class="method-panel" role="tabpanel" id="panel-ai" aria-labelledby="tab-ai" data-panel="ai" hidden="until-found" data-ai-disclosure-ready="true">
          <div class="tabpanel-inner">
            <div id="ai-disclosure-container"></div>
          </div>
        </div>

        <div class="method-panel" role="tabpanel" id="panel-log" aria-labelledby="tab-log" data-panel="log" hidden="until-found">
          <div class="tabpanel-inner">
            <div class="controls-bar">
              <div class="filter-pills" id="epoch-filters"></div>
              <span class="result-counter" id="timeline-count">Showing 18 / 18 phases (638 blind tests total)</span>
            </div>
            <div id="timeline-container"></div>
          </div>
        </div>
      </div>
    </section>

    <!-- SECTION 5: REPORTS, REPRODUCIBLE CODE & CONTACT -->
    <section class="ed-section" id="reports" data-contact-archive-ready="true">
      <div class="container">
        <div class="section-head">
          <p class="section-kicker" id="sec-reports-kicker">{_esc(ui_en['sections']['reports']['kicker'])}</p>
          <h2 id="sec-reports-title">{_esc(ui_en['sections']['reports']['title'])}</h2>
          <p id="sec-reports-sub">{_esc(ui_en['sections']['reports']['subtitle'])}</p>
        </div>

        <div class="reports-grid">
          <div class="reports-card" id="reports-left-card">
            <h3 id="rep-pub-heading">{_esc(rep_en['publications_heading'])}</h3>
            <p class="reports-intro" id="rep-pub-intro">{_esc(rep_en['publications_intro'])}</p>
            <ul class="doc-list" id="reports-doc-list">
              {"".join(docs_static_html)}
            </ul>
            <div class="workbench-box" id="reports-workbench-box">
              <a class="wb-main" href="{_esc(rep_en['workbench_href'])}">{_esc(rep_en['workbench_label'])}</a>
              <p>{_esc(rep_en['workbench_note'])}</p>
              <div class="wb-sub"><a href="{_esc(rep_en['observatory_href'])}">{_esc(rep_en['observatory_label'])}</a></div>
            </div>
          </div>

          <div class="reports-card" id="reports-right-card">
            <h3 id="rep-cit-heading">{_esc(rep_en['citation_heading'])}</h3>
            <div class="bibtex-header">
              <span class="bibtex-label" id="rep-bibtex-label">{_esc(rep_en['bibtex_label'])}</span>
              <div class="copy-controls">
                <span class="copy-tip" id="copy-bibtex-tip" role="status" aria-live="polite"></span>
                <button type="button" class="copy-btn" id="copy-bibtex-btn" command="--copy" commandfor="portal-bibtex">{_esc(rep_en['copy_btn'])}</button>
              </div>
            </div>
            <pre class="bibtex-pre"><code id="portal-bibtex">{_esc(meta['bibtex'])}</code></pre>

            <div class="cli-box">
              <span class="bibtex-label" id="rep-cli-label">{_esc(rep_en['cli_label'])}</span>
              <code id="rep-cli-tests">{_esc(rep_en['cli_tests'])}</code>
              <code id="rep-cli-sha">{_esc(rep_en['cli_sha'])}</code>
            </div>

            <div class="contact-block" id="contact-archive-container"></div>
          </div>
        </div>
      </div>
    </section>

  </main>

  <footer class="site-footer" id="attribution">
    <div class="container">
      <div class="footer-grid">
        <div>
          <h3 id="ft-yale-title">{_esc(ui_en['footer']['yale_title'])}</h3>
          <p id="ft-yale-text">{_esc(attr_en['acknowledgment_statement'])}</p>
        </div>
        <div>
          <h3 id="ft-library-title">{_esc(ui_en['footer']['library_title'])}</h3>
          <p><strong id="ft-source-label">{_esc(ui_en['footer']['source_label'])}</strong> <span id="ft-source-line"><em>Beinecke MS 408 ("The Voynich Manuscript")</em>, Beinecke Rare Book and Manuscript Library, Yale University (ID <code>2002046</code>)</span></p>
          <p><strong id="ft-direction-label">{_esc(ui_en['footer']['direction_label'])}</strong> <span id="ft-direction-credit">{_esc(DIRECTION_CREDIT_EN)}</span></p>
          <p style="margin-bottom:0;"><a href="{_esc(BEINECKE_URL)}" target="_blank" rel="noopener">{_esc(BEINECKE_URL)}</a></p>
        </div>
      </div>
    </div>
  </footer>

  <!-- Native HTML Dialog Lightbox -->
  <dialog id="plate-lightbox" class="plate-lightbox" closedby="any" aria-labelledby="lightbox-title">
    <div class="lightbox-inner">
      <div class="lightbox-top">
        <h3 id="lightbox-title">{_esc(ui_en['lightbox']['default_title'])}</h3>
        <button type="button" class="lightbox-close" id="lb-close">{_esc(ui_en['lightbox']['close_btn'])}</button>
      </div>
      <img id="lb-img" src="plates/v19_voynich_5section_human_reading_spread.png" alt="Beinecke MS 408 Analytical Figure" />
      <p class="lightbox-cap" id="lb-cap"></p>
    </div>
  </dialog>

  <script id="portal-data" type="application/json">{_safe_json_for_script(data)}</script>
  <script>
  (function () {{
    "use strict";
    var dataEl = document.getElementById("portal-data");
    var DATA = JSON.parse(dataEl.textContent);
    var LINKEDIN_URL = {_safe_json_for_script(linkedin_url.strip())};
    var FEATURED_IDS = ["P03", "P07", "P11", "P14"];
    var renderErrors = 0;

    var currentLang = "en";
    var activeSec = "FEATURED";
    var searchQuery = "";
    var activeVerdict = "ALL";
    var activeEpoch = "ALL";
    var activeTab = "scholarship";

    function langKey() {{
      return currentLang === "fr" ? "fr_ca" : "en";
    }}

    function esc(s) {{
      return String(s == null ? "" : s)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }}

    function fmtItalics(s) {{
      return esc(s)
        .replace(/`([^`\\n]+)`/g, "<code>$1</code>")
        .replace(/\\*([^*\\n]+)\\*/g, "<em>$1</em>");
    }}

    function fmtNum(val, dec) {{
      var n = Number(val);
      var s = n.toFixed(dec);
      if (currentLang === "fr") return s.replace(".", ",");
      return s;
    }}

    function detectExplicitHashLang() {{
      var h = (window.location.hash || "").toLowerCase();
      if (/(?:^|[#&])lang=fr(?:[-_]ca)?(?:[#&]|$)/.test(h)) return "fr";
      if (/(?:^|[#&])lang=en(?:[#&]|$)/.test(h)) return "en";
      return null;
    }}

    function detectHashSectionId() {{
      var raw = (window.location.hash || "").replace(/^#/, "");
      if (!raw) return null;
      var parts = raw.split(/[&#]/);
      for (var i = 0; i < parts.length; i++) {{
        var p = parts[i];
        if (!p || /^lang=/i.test(p)) continue;
        if (/^[a-z0-9_-]+$/i.test(p)) return p;
      }}
      return null;
    }}

    function detectInitialLang() {{
      var hLang = detectExplicitHashLang();
      if (hLang) return hLang;
      var q = (window.location.search || "").toLowerCase();
      if (/(?:^|[?&])lang=fr(?:[-_]ca)?(?:&|$)/.test(q)) return "fr";
      if (/(?:^|[?&])lang=en(?:&|$)/.test(q)) return "en";
      return "en";
    }}

    // Native <dialog> Lightbox
    var lb = document.getElementById("plate-lightbox");
    var lbImg = document.getElementById("lb-img");
    var lbTitle = document.getElementById("lightbox-title");
    var lbCap = document.getElementById("lb-cap");
    function openLightbox(src, title, cap) {{
      var ui = DATA.ui[langKey()];
      lbImg.src = src;
      lbImg.alt = title || ui.lightbox.default_title;
      lbTitle.textContent = title || ui.lightbox.default_title;
      lbCap.textContent = cap || "";
      if (typeof lb.showModal === "function") {{
        if (!lb.open) lb.showModal();
      }} else {{
        lb.setAttribute("open", "");
      }}
    }}
    function closeLightbox() {{
      if (typeof lb.close === "function" && lb.open) {{
        lb.close();
      }} else {{
        lb.removeAttribute("open");
      }}
    }}
    document.getElementById("lb-close").addEventListener("click", closeLightbox);
    if (typeof HTMLDialogElement !== "undefined" && !("closedBy" in HTMLDialogElement.prototype)) {{
      lb.addEventListener("click", function (ev) {{
        if (ev.target !== lb) return;
        var rect = lb.getBoundingClientRect();
        var inside =
          ev.clientX >= rect.left && ev.clientX <= rect.right &&
          ev.clientY >= rect.top && ev.clientY <= rect.bottom;
        if (!inside) closeLightbox();
      }});
    }}

    function bindZoomables(root) {{
      if (!root) return;
      var nodes = root.querySelectorAll("[data-zoom-src]");
      for (var i = 0; i < nodes.length; i++) {{
        (function (el) {{
          el.addEventListener("click", function () {{
            openLightbox(
              el.getAttribute("data-zoom-src"),
              el.getAttribute("data-zoom-title"),
              el.getAttribute("data-zoom-caption")
            );
          }});
        }})(nodes[i]);
      }}
    }}

    // Accessible 3-Tab Controller with hidden="until-found" + beforematch sync
    var TAB_ORDER = ["scholarship", "ai", "log"];
    function activateTab(tabId, moveFocus) {{
      if (TAB_ORDER.indexOf(tabId) === -1) tabId = "scholarship";
      activeTab = tabId;
      for (var i = 0; i < TAB_ORDER.length; i++) {{
        var id = TAB_ORDER[i];
        var tabBtn = document.getElementById("tab-" + id);
        var panelEl = document.getElementById("panel-" + id);
        var isSel = id === tabId;
        if (tabBtn) {{
          tabBtn.setAttribute("aria-selected", isSel ? "true" : "false");
          tabBtn.setAttribute("tabindex", isSel ? "0" : "-1");
          if (isSel && moveFocus) tabBtn.focus();
        }}
        if (panelEl) {{
          if (isSel) {{
            panelEl.removeAttribute("hidden");
          }} else {{
            panelEl.setAttribute("hidden", "until-found");
          }}
        }}
      }}
    }}

    function wireTabs() {{
      var tablist = document.getElementById("method-tablist");
      tablist.addEventListener("click", function (ev) {{
        var btn = ev.target.closest('button[role="tab"]');
        if (!btn) return;
        activateTab(btn.getAttribute("data-tab"), false);
      }});
      tablist.addEventListener("keydown", function (ev) {{
        var idx = TAB_ORDER.indexOf(activeTab);
        if (ev.key === "ArrowRight") {{
          ev.preventDefault();
          activateTab(TAB_ORDER[(idx + 1) % TAB_ORDER.length], true);
        }} else if (ev.key === "ArrowLeft") {{
          ev.preventDefault();
          activateTab(TAB_ORDER[(idx + TAB_ORDER.length - 1) % TAB_ORDER.length], true);
        }} else if (ev.key === "Home") {{
          ev.preventDefault();
          activateTab(TAB_ORDER[0], true);
        }} else if (ev.key === "End") {{
          ev.preventDefault();
          activateTab(TAB_ORDER[TAB_ORDER.length - 1], true);
        }}
      }});
      for (var i = 0; i < TAB_ORDER.length; i++) {{
        (function (id) {{
          var panelEl = document.getElementById("panel-" + id);
          if (panelEl) {{
            panelEl.addEventListener("beforematch", function () {{
              activateTab(id, false);
            }});
          }}
        }})(TAB_ORDER[i]);
      }}
    }}

    // Copy BibTeX (command="--copy" + CommandEvent fallback)
    var copyTipTimer = null;
    function performCopyBibtex() {{
      var ui = DATA.ui[langKey()];
      var codeEl = document.getElementById("portal-bibtex");
      var tipEl = document.getElementById("copy-bibtex-tip");
      if (!codeEl || !tipEl) return;
      var text = codeEl.textContent || "";
      function showTip(msg) {{
        tipEl.textContent = msg;
        if (copyTipTimer) clearTimeout(copyTipTimer);
        copyTipTimer = setTimeout(function () {{ tipEl.textContent = ""; }}, 2200);
      }}
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {{
        navigator.clipboard.writeText(text).then(function () {{
          showTip(ui.reports.copied_tip);
        }}).catch(function () {{
          showTip(ui.reports.copy_failed_tip);
        }});
      }} else {{
        try {{
          var ta = document.createElement("textarea");
          ta.value = text;
          ta.setAttribute("readonly", "");
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
          showTip(ui.reports.copied_tip);
        }} catch (e) {{
          showTip(ui.reports.copy_failed_tip);
        }}
      }}
    }}

    function wireCopyBibtex() {{
      var bibEl = document.getElementById("portal-bibtex");
      var btnEl = document.getElementById("copy-bibtex-btn");
      if (bibEl) {{
        bibEl.addEventListener("command", function (ev) {{
          if (ev.command === "--copy") performCopyBibtex();
        }});
      }}
      if (!("CommandEvent" in window) && btnEl) {{
        btnEl.addEventListener("click", performCopyBibtex);
      }}
    }}

    function renderFilterGroup(groupId, attrName, mapObj, currentVal) {{
      var grp = document.getElementById(groupId);
      if (!grp) return;
      var keys = Object.keys(mapObj);
      var out = [];
      for (var i = 0; i < keys.length; i++) {{
        var k = keys[i];
        var cls = k === currentVal ? "pill-btn active" : "pill-btn";
        out.push('<button type="button" class="' + cls + '" ' + attrName + '="' + esc(k) + '">' + esc(mapObj[k]) + '</button>');
      }}
      grp.innerHTML = out.join("");
    }}

    function renderChromeAndHero() {{
      var lk = langKey();
      var ui = DATA.ui[lk];
      var h = ui.hero;

      document.documentElement.lang = ui.html_lang;
      document.body.dataset.lang = currentLang;
      document.title = ui.page_title;

      var toggleBtns = document.querySelectorAll("[data-lang-btn]");
      for (var b = 0; b < toggleBtns.length; b++) {{
        var isCur = toggleBtns[b].getAttribute("data-lang-btn") === currentLang;
        toggleBtns[b].classList.toggle("active", isCur);
        toggleBtns[b].setAttribute("aria-pressed", isCur ? "true" : "false");
      }}

      document.getElementById("brand-edition").textContent = ui.brand_edition;
      document.getElementById("nav-links").setAttribute(
        "aria-label",
        currentLang === "fr" ? "Navigation principale" : "Primary navigation"
      );
      document.getElementById("lang-toggle").setAttribute("aria-label", ui.lang_toggle_label);
      var navEls = document.querySelectorAll("#nav-links a[data-nav]");
      for (var n = 0; n < navEls.length; n++) {{
        var k = navEls[n].getAttribute("data-nav");
        if (ui.nav[k]) navEls[n].textContent = ui.nav[k];
      }}

      document.getElementById("hero-kicker").textContent = h.kicker;
      document.getElementById("hero-title").textContent = h.title;
      document.getElementById("hero-subtitle").textContent = h.subtitle;
      document.getElementById("hero-abstract").textContent = h.abstract;
      document.getElementById("hero-attribution").textContent = h.attribution_line;

      // EXACTLY 2 Hero PDF buttons strictly matching active language
      var ctaHtml = [];
      for (var c = 0; c < ui.cta_buttons.length; c++) {{
        var btn = ui.cta_buttons[c];
        var cls = btn.style === "primary" ? "btn btn-primary" : "btn btn-secondary";
        ctaHtml.push('<a class="' + cls + '" href="' + esc(btn.href) + '">' + esc(btn.label) + '</a>');
      }}
      document.getElementById("hero-cta-grid").innerHTML = ctaHtml.join("");

      var qLinks = [];
      for (var q = 0; q < h.quiet_links.length; q++) {{
        var ql = h.quiet_links[q];
        qLinks.push('<a href="' + esc(ql.href) + '" target="_blank" rel="noopener">' + esc(ql.label) + '</a>');
      }}
      document.getElementById("hero-quiet-links").innerHTML = qLinks.join(' <span class="sep" aria-hidden="true">&middot;</span> ');

      var kpiHtml = [];
      for (var kIdx = 0; kIdx < ui.kpi_cards.length; kIdx++) {{
        var tile = ui.kpi_cards[kIdx];
        kpiHtml.push(
          '<div class="metric-item"><div class="metric-val">' + esc(tile.value) + '</div>' +
          '<div class="metric-lbl">' + esc(tile.label) + '</div></div>'
        );
      }}
      document.getElementById("hero-kpi-ribbon").innerHTML = kpiHtml.join("");

      // Section headers
      var secIds = ["findings", "folios", "methodology", "reports"];
      for (var s = 0; s < secIds.length; s++) {{
        var sk = secIds[s];
        document.getElementById("sec-" + sk + "-kicker").textContent = ui.sections[sk].kicker;
        document.getElementById("sec-" + sk + "-title").textContent = ui.sections[sk].title;
        document.getElementById("sec-" + sk + "-sub").textContent = ui.sections[sk].subtitle;
      }}
      document.getElementById("plates-disclosure-summary").textContent = ui.sections.findings.plates_disclosure;

      // Methodology tab labels
      var tablistEl = document.getElementById("method-tablist");
      tablistEl.setAttribute("aria-label", ui.sections.methodology.tablist_label);
      for (var t = 0; t < ui.sections.methodology.tabs.length; t++) {{
        var td = ui.sections.methodology.tabs[t];
        var tBtn = document.getElementById("tab-" + td.id);
        if (tBtn) tBtn.textContent = td.label;
      }}

      var sInput = document.getElementById("trans-search");
      sInput.placeholder = ui.search_placeholder;
      sInput.setAttribute("aria-label", ui.search_aria);
      document.getElementById("lb-close").textContent = ui.lightbox.close_btn;
      document.getElementById("lightbox-title").textContent = ui.lightbox.default_title;

      renderFilterGroup("sec-filters", "data-sec", ui.filters.sections, activeSec);
      renderFilterGroup("pillar-filters", "data-verdict", ui.filters.verdicts, activeVerdict);
      renderFilterGroup("epoch-filters", "data-epoch", ui.filters.epochs, activeEpoch);

      // Footer
      var ft = ui.footer;
      document.getElementById("ft-yale-title").textContent = ft.yale_title;
      document.getElementById("ft-yale-text").textContent = ft.yale_text;
      document.getElementById("ft-source-label").textContent = ft.source_label;
      document.getElementById("ft-direction-label").textContent = ft.direction_label;
      document.getElementById("ft-direction-credit").textContent = h.director_credit;
      document.getElementById("ft-source-line").innerHTML =
        '<em>' + esc(h.source_title) + '</em>, ' + esc(h.source_repo) +
        ' (' + esc(h.source_id_label) + ' <code>2002046</code>)';
      document.getElementById("ft-library-title").textContent = ft.library_title;
    }}

    function renderAuthorNote() {{
      var lk = langKey();
      var an = DATA.author_note && DATA.author_note[lk];
      var wrap = document.getElementById("author-note-container");
      if (!an || !wrap) return;
      var paras = an.paragraphs.map(function (p) {{ return "<p>" + esc(p) + "</p>"; }}).join("");
      wrap.innerHTML =
        '<article class="author-note-card">' +
          '<p class="author-note-kicker">' + esc(an.kicker) + '</p>' +
          '<h2>' + esc(an.title) + '</h2>' +
          paras +
          '<div class="author-note-closing">' +
            '<strong>' + esc(an.closing) + '</strong>' +
            '<em>&mdash; ' + esc(an.signature) + '</em>' +
          '</div>' +
        '</article>';
    }}

    function renderFindingsAndPlates() {{
      var lk = langKey();
      var ui = DATA.ui[lk];
      var platesByNum = {{}};
      for (var p = 0; p < DATA.plates_14.length; p++) {{
        platesByNum[DATA.plates_14[p].fig_num] = DATA.plates_14[p];
      }}
      var cards = DATA.findings_6[lk];
      var out = [];
      for (var i = 0; i < cards.length; i++) {{
        var c = cards[i];
        var pl = platesByNum[c.fig_num];
        var plLoc = pl[lk];
        out.push(
          '<article class="finding-card" data-finding-id="' + esc(c.id) + '">' +
            '<div class="finding-media" data-zoom-src="' + esc(pl.pub_rel) + '" ' +
              'data-zoom-title="' + esc(ui.lightbox.figure_prefix + " " + pl.fig_num + ": " + plLoc.title) + '" ' +
              'data-zoom-caption="' + esc(plLoc.caption) + '">' +
              '<img src="' + esc(pl.pub_rel) + '" alt="' + esc(ui.lightbox.figure_prefix + " " + pl.fig_num + ": " + plLoc.title) + '" />' +
              '<span class="finding-zoom-tag">' + esc(ui.lightbox.fig_short + " " + pl.fig_num + " · " + ui.lightbox.zoom_hint) + '</span>' +
            '</div>' +
            '<div class="finding-body">' +
              '<div class="finding-meta">' + esc(c.num + " · " + c.tag) + '</div>' +
              '<h3>' + esc(c.title) + '</h3>' +
              '<p>' + esc(c.summary) + '</p>' +
              '<div class="finding-metric">' + esc(c.metric) + '</div>' +
            '</div>' +
          '</article>'
        );
      }}
      var fGrid = document.getElementById("findings-grid");
      fGrid.innerHTML = out.join("");
      bindZoomables(fGrid);

      // All 14 plates inside native <details>
      var gal = document.getElementById("plates-gallery");
      var pCards = [];
      for (var j = 0; j < DATA.plates_14.length; j++) {{
        var pl2 = DATA.plates_14[j];
        var loc2 = pl2[lk];
        pCards.push(
          '<div class="plate-card" data-zoom-src="' + esc(pl2.pub_rel) + '" ' +
            'data-zoom-title="' + esc(ui.lightbox.figure_prefix + " " + pl2.fig_num + ": " + loc2.title) + '" ' +
            'data-zoom-caption="' + esc(loc2.caption) + '">' +
            '<img src="' + esc(pl2.pub_rel) + '" alt="' + esc(ui.lightbox.figure_prefix + " " + pl2.fig_num + ": " + loc2.title) + '" />' +
            '<h4>' + esc(ui.lightbox.figure_prefix) + ' ' + esc(pl2.fig_num) + ' &middot; ' + esc(loc2.title) + '</h4>' +
            '<p>' + esc(loc2.caption) + '</p>' +
          '</div>'
        );
      }}
      gal.innerHTML = pCards.join("");
      bindZoomables(gal);
    }}

    function renderPassages() {{
      var lk = langKey();
      var ui = DATA.ui[lk];
      var lbl = ui.passage_card_labels;
      var wrap = document.getElementById("translations-container");
      var expRow = document.getElementById("folios-expand-row");
      var q = searchQuery.trim().toLowerCase();

      var list = DATA.passages_18.filter(function (p) {{
        if (!q) {{
          if (activeSec === "FEATURED") {{
            return FEATURED_IDS.indexOf(p.passage_id) !== -1;
          }}
          if (activeSec !== "ALL" && p.section_id !== activeSec) return false;
          return true;
        }}
        if (activeSec !== "ALL" && activeSec !== "FEATURED" && p.section_id !== activeSec) return false;
        var loc = p[lk];
        var hay = [
          p.passage_id, p.recipe_id, p.folio, p.scan_id,
          loc.title, loc.section_title, loc.t1_headline, loc.t1_narrative,
          loc.t3_reading, loc.t1_highlights.join(" "),
          loc.t3_terms.map(function (t) {{ return t.display_term + " " + t.gloss; }}).join(" ")
        ].join(" ").toLowerCase();
        return hay.indexOf(q) !== -1;
      }});

      var countTpl = (!q && activeSec === "FEATURED") ? ui.counter_featured_tpl : ui.counter_passages_tpl;
      document.getElementById("trans-count").textContent = countTpl
        .replace("{{shown}}", String(list.length))
        .replace("{{total}}", String(DATA.passages_18.length));

      if (!list.length) {{
        wrap.innerHTML = '<div class="passage-card"><p style="margin:0;font-family:var(--sans);color:var(--ink-secondary);">' + esc(ui.no_results_text) + '</p></div>';
        expRow.innerHTML = "";
        return;
      }}

      var htmlParts = [];
      for (var i = 0; i < list.length; i++) {{
        var p = list[i];
        var loc = p[lk];
        var m = p.t1_metrics;
        var u = p.t3_uncertainty;
        var pctBar = Math.min(100, Math.round((u.mean_equivocation_bits / u.botanical_automorphism_barrier_bits) * 100));

        var minis = [];
        for (var j = 0; j < p.ingredients.length; j++) {{
          var ing = p.ingredients[j];
          var sc = currentLang === "fr" ? ing.short_caption_fr_ca : ing.short_caption_en;
          var hl = currentLang === "fr" ? ing.human_label_fr_ca : ing.human_label_en;
          minis.push(
            '<div class="mini-tile">' +
            '<img src="' + esc(ing.mini_rel) + '" alt="' + esc(sc) + '" ' +
            'data-zoom-src="' + esc(ing.mini_rel) + '" data-zoom-title="' + esc(sc) + '" ' +
            'data-zoom-caption="' + esc(hl + " — " + loc.archival_credit) + '" />' +
            '<span>' + esc(sc) + '</span></div>'
          );
        }}

        var colonSp = currentLang === "fr" ? " :" : ":";
        var pctSp = currentLang === "fr" ? " %" : "%";
        var steps = [];
        for (var k = 0; k < loc.t1_steps.length; k++) {{
          var st = loc.t1_steps[k];
          steps.push('<li><strong>' + esc(st.stage_label) + colonSp + '</strong> ' + fmtItalics(st.human_sentence) + '</li>');
        }}

        var termRows = [];
        for (var r = 0; r < loc.t3_terms.length; r++) {{
          var t = loc.t3_terms[r];
          termRows.push(
            '<tr><td data-label="' + esc(lbl.col_term) + '"><strong>' + esc(t.display_term) + '</strong></td>' +
            '<td data-label="' + esc(lbl.col_gloss) + '">' + esc(t.gloss) + '</td>' +
            '<td data-label="' + esc(lbl.col_category) + '">' + esc(t.category) + '</td>' +
            '<td data-label="' + esc(lbl.col_h) + '" style="text-align:right;font-family:var(--mono);">' + fmtNum(t.equivocation_bits, 2) + ' b</td>' +
            '<td data-label="' + esc(lbl.col_cnt) + '" style="text-align:right;font-family:var(--mono);">' + esc(t.occurrences) + '</td></tr>'
          );
        }}

        var extraBadge = p.recipe_id
          ? '<span class="p-badge">' + esc(p.recipe_id) + ' &middot; ' + esc(loc.star_color) + '</span>'
          : '<span class="p-badge">' + esc(loc.section_title) + '</span>';

        var nWords = Number(m.n_clean_words);
        var nVerbs = Number(m.n_qo_verbs);
        var wUnit = (currentLang === "fr" ? (nWords <= 1 ? lbl.word_label : lbl.words_label) : (nWords === 1 ? lbl.word_label : lbl.words_label));
        var vUnit = (currentLang === "fr" ? (nVerbs <= 1 ? lbl.verb_label : lbl.verbs_label) : (nVerbs === 1 ? lbl.verb_label : lbl.verbs_label));

        htmlParts.push(
          '<article class="passage-card" data-passage-id="' + esc(p.passage_id) + '">' +
            '<div class="passage-head">' +
              '<h3>' + esc(p.passage_id) + ' &middot; ' + esc(loc.title) + '</h3>' +
              '<div class="passage-badges">' +
                extraBadge +
                '<span class="p-badge">' + esc(lbl.folio_label) + ' ' + esc(p.folio) + ' (' + esc(p.scan_id) + ')</span>' +
                '<span class="p-badge">' + esc(nWords) + ' ' + esc(wUnit) + ' &middot; ' + esc(nVerbs) + ' ' + esc(vUnit) + ' &middot; ' + esc(m.n_thermal_ops) + ' ' + esc(lbl.thermal_label) + '</span>' +
              '</div>' +
            '</div>' +
            '<div class="passage-layout">' +
              '<div class="passage-media">' +
                '<img class="hero-thumb" src="' + esc(p.thumb_rel) + '" alt="Beinecke MS 408 Folio ' + esc(p.folio) + '" ' +
                  'data-zoom-src="' + esc(p.thumb_rel) + '" data-zoom-title="Beinecke MS 408 — ' + esc(lbl.folio_label) + ' ' + esc(p.folio) + '" ' +
                  'data-zoom-caption="' + esc(loc.visual_description + " " + loc.archival_credit) + '" />' +
                '<div class="mini-grid">' + minis.join("") + '</div>' +
                '<div class="yale-caption">' + esc(loc.archival_credit) + '.</div>' +
              '</div>' +
              '<div class="dual-tracks">' +
                '<div class="track-panel t1">' +
                  '<h4>' + esc(lbl.t1_heading) + '</h4>' +
                  '<p class="track-lead">' + fmtItalics(loc.t1_headline) + '</p>' +
                  '<p>' + fmtItalics(loc.t1_narrative) + '</p>' +
                  '<details class="track-details">' +
                    '<summary>' + esc(lbl.steps_disclosure) + '</summary>' +
                    '<ol class="step-list">' + steps.join("") + '</ol>' +
                    '<div class="forensic-note"><strong>' + esc(lbl.forensic_highlights_label) + '</strong> ' + fmtItalics(loc.t1_highlights.join(" · ")) + '</div>' +
                  '</details>' +
                '</div>' +
                '<div class="track-panel t3">' +
                  '<h4>' + esc(lbl.t3_heading) + '</h4>' +
                  '<p>' + fmtItalics(loc.t3_reading) + '</p>' +
                  '<div class="meter-wrap">' +
                    '<strong>' + esc(lbl.uncertainty_meter_label) + '</strong> ' + esc(lbl.mean_h_label) + ' ' + fmtNum(u.mean_equivocation_bits, 2) + ' ' + esc(lbl.bits_label) +
                    ' (~' + fmtNum(u.geom_mean_effective_synonyms, 1) + ' ' + esc(lbl.equiv_per_stem_label) + '; ' + esc(lbl.top300_match_label) + ' ' + esc(u.n_top300_matched) + '/' + esc(u.n_clean_words) + ' = ' + fmtNum(u.top300_coverage_pct, 1) + pctSp + ') / ' + fmtNum(u.botanical_automorphism_barrier_bits, 2) + esc(lbl.species_barrier_label) +
                    '<div class="meter-track"><div class="meter-fill" style="width:' + pctBar + '%;"></div></div>' +
                  '</div>' +
                  '<details class="track-details">' +
                    '<summary>' + esc(lbl.terms_disclosure) + '</summary>' +
                    '<div tabindex="0" role="region" aria-label="' + esc(lbl.terms_disclosure) + '" class="table-wrapper">' +
                      '<table class="ed-table compact">' +
                        '<thead><tr><th>' + esc(lbl.col_term) + '</th><th>' + esc(lbl.col_gloss) + '</th><th>' + esc(lbl.col_category) + '</th><th style="text-align:right;">' + esc(lbl.col_h) + '</th><th style="text-align:right;">' + esc(lbl.col_cnt) + '</th></tr></thead>' +
                        '<tbody>' + termRows.join("") + '</tbody>' +
                      '</table>' +
                    '</div>' +
                  '</details>' +
                  '<div class="boundary-box">' + fmtItalics(loc.t3_boundary) + '</div>' +
                '</div>' +
              '</div>' +
            '</div>' +
          '</article>'
        );
      }}
      wrap.innerHTML = htmlParts.join("");
      bindZoomables(wrap);

      if (!q && activeSec === "FEATURED") {{
        expRow.innerHTML = '<button type="button" class="btn btn-secondary" id="show-all-folios-btn">' + esc(ui.show_all_folios_btn) + '</button>';
        document.getElementById("show-all-folios-btn").addEventListener("click", function () {{
          activeSec = "ALL";
          renderFilterGroup("sec-filters", "data-sec", DATA.ui[langKey()].filters.sections, activeSec);
          renderPassages();
        }});
      }} else if (!q && activeSec === "ALL") {{
        expRow.innerHTML = '<button type="button" class="btn btn-secondary" id="show-featured-folios-btn">' + esc(ui.show_featured_folios_btn) + '</button>';
        document.getElementById("show-featured-folios-btn").addEventListener("click", function () {{
          activeSec = "FEATURED";
          renderFilterGroup("sec-filters", "data-sec", DATA.ui[langKey()].filters.sections, activeSec);
          renderPassages();
        }});
      }} else {{
        expRow.innerHTML = "";
      }}
    }}

    function renderScholarship() {{
      var lk = langKey();
      var ui = DATA.ui[lk];
      var hdr = ui.table_headers.scholarship;
      var wrap = document.getElementById("scholarship-container");
      var list = DATA.concordance_10.filter(function (pil) {{
        return activeVerdict === "ALL" || pil.verdict_key === activeVerdict;
      }});
      document.getElementById("pillar-count").textContent = ui.counter_pillars_tpl
        .replace("{{shown}}", String(list.length))
        .replace("{{total}}", String(DATA.concordance_10.length));

      var rows = [];
      for (var i = 0; i < list.length; i++) {{
        var pil = list[i];
        var loc = pil[lk];
        rows.push(
          '<tr>' +
            '<td data-label="' + esc(hdr[0]) + '" style="font-weight:700;font-family:var(--mono);">P' + String(pil.pillar_num).padStart(2, "0") + '</td>' +
            '<td data-label="' + esc(hdr[1]) + '"><strong>' + esc(loc.title) + '</strong><br/>' +
              '<span class="verdict-chip ' + esc(pil.badge_tone) + '">' + esc(loc.verdict_badge) + '</span> ' +
              '<span style="font-family:var(--mono);font-size:0.70rem;color:var(--ink-muted);">' + esc(pil.epistemic_tier) + '</span></td>' +
            '<td data-label="' + esc(hdr[2]) + '">' + esc(loc.classical_scholarship) + '</td>' +
            '<td data-label="' + esc(hdr[3]) + '"><strong>' + esc(loc.headline_metric) + '</strong><br/>' + esc(loc.blind_discovery) + '</td>' +
            '<td data-label="' + esc(hdr[4]) + '">' + esc(loc.convergence_vs_advance) + '</td>' +
          '</tr>'
        );
      }}
      wrap.innerHTML =
        '<div tabindex="0" role="region" aria-label="' + esc(ui.sections.methodology.tabs[0].label) + '" class="table-wrapper">' +
          '<table class="ed-table stackable">' +
            '<thead><tr><th>' + esc(hdr[0]) + '</th><th>' + esc(hdr[1]) + '</th><th>' + esc(hdr[2]) + '</th><th>' + esc(hdr[3]) + '</th><th>' + esc(hdr[4]) + '</th></tr></thead>' +
            '<tbody>' + rows.join("") + '</tbody>' +
          '</table>' +
        '</div>';
    }}

    function renderAiDisclosure() {{
      var lk = langKey();
      var ai = DATA.ai_transparency[lk];
      var wrap = document.getElementById("ai-disclosure-container");
      var cards = [];
      for (var i = 0; i < ai.pillars.length; i++) {{
        var p = ai.pillars[i];
        cards.push(
          '<article class="ai-card" data-ai-pillar="' + esc(p.num) + '">' +
            '<span class="ai-badge">' + esc(p.badge) + '</span>' +
            '<h3>' + esc(p.heading) + '</h3>' +
            '<p>' + fmtItalics(p.body) + '</p>' +
          '</article>'
        );
      }}
      wrap.innerHTML =
        '<h3 style="margin:0 0 8px;font-family:var(--serif);font-size:1.18rem;color:var(--ink);">' + esc(ai.title) + '</h3>' +
        '<p class="ai-lead">' + fmtItalics(ai.lead) + '</p>' +
        '<div class="ai-grid">' + cards.join("") + '</div>' +
        '<div class="ai-verdict">' + fmtItalics(ai.verdict_bar) + '</div>';
    }}

    function renderTimeline() {{
      var lk = langKey();
      var ui = DATA.ui[lk];
      var hdr = ui.table_headers.timeline;
      var wrap = document.getElementById("timeline-container");
      var list = DATA.timeline_18.filter(function (ph) {{
        return activeEpoch === "ALL" || ph.epoch_key === activeEpoch;
      }});
      document.getElementById("timeline-count").textContent = ui.counter_timeline_tpl
        .replace("{{shown}}", String(list.length))
        .replace("{{total}}", String(DATA.timeline_18.length));

      var rows = [];
      for (var i = 0; i < list.length; i++) {{
        var ph = list[i];
        var loc = ph[lk];
        rows.push(
          '<tr>' +
            '<td data-label="' + esc(hdr[0]) + '" style="font-weight:700;font-family:var(--mono);">P' + String(ph.phase).padStart(2, "0") + '</td>' +
            '<td data-label="' + esc(hdr[1]) + '"><strong>' + esc(loc.title) + '</strong><br/><span style="font-size:0.73rem;color:var(--ink-muted);">' + esc(loc.epoch) + '</span></td>' +
            '<td data-label="' + esc(hdr[2]) + '">' + esc(loc.breakthrough) + '</td>' +
            '<td data-label="' + esc(hdr[3]) + '">' + esc(loc.honest_falsification) + '</td>' +
            '<td data-label="' + esc(hdr[4]) + '" style="text-align:right;font-family:var(--mono);white-space:nowrap;">+' + esc(ph.tests_added) + ' / <strong>' + esc(ph.tests_cumulative) + '</strong></td>' +
          '</tr>'
        );
      }}
      wrap.innerHTML =
        '<div tabindex="0" role="region" aria-label="' + esc(ui.sections.methodology.tabs[2].label) + '" class="table-wrapper">' +
          '<table class="ed-table stackable">' +
            '<thead><tr><th>' + esc(hdr[0]) + '</th><th>' + esc(hdr[1]) + '</th><th>' + esc(hdr[2]) + '</th><th>' + esc(hdr[3]) + '</th><th style="text-align:right;">' + esc(hdr[4]) + '</th></tr></thead>' +
            '<tbody>' + rows.join("") + '</tbody>' +
          '</table>' +
        '</div>';
    }}

    function renderReportsSection() {{
      var lk = langKey();
      var rep = DATA.ui[lk].reports;

      document.getElementById("rep-pub-heading").textContent = rep.publications_heading;
      document.getElementById("rep-pub-intro").textContent = rep.publications_intro;
      var docItems = [];
      for (var i = 0; i < rep.documents.length; i++) {{
        var d = rep.documents[i];
        var altHtml = d.alt_href ? ' <a class="doc-alt" href="' + esc(d.alt_href) + '">' + esc(d.alt_label) + '</a>' : "";
        docItems.push(
          '<li class="doc-row">' +
            '<div><div class="doc-title">' + esc(d.title) + '</div><div class="doc-meta">' + esc(d.meta) + '</div></div>' +
            '<div class="doc-actions"><a class="doc-link" href="' + esc(d.href) + '">' + esc(d.action_label) + '</a>' + altHtml + '</div>' +
          '</li>'
        );
      }}
      document.getElementById("reports-doc-list").innerHTML = docItems.join("");

      document.getElementById("reports-workbench-box").innerHTML =
        '<a class="wb-main" href="' + esc(rep.workbench_href) + '">' + esc(rep.workbench_label) + '</a>' +
        '<p>' + esc(rep.workbench_note) + '</p>' +
        '<div class="wb-sub"><a href="' + esc(rep.observatory_href) + '">' + esc(rep.observatory_label) + '</a></div>';

      document.getElementById("rep-cit-heading").textContent = rep.citation_heading;
      document.getElementById("rep-bibtex-label").textContent = rep.bibtex_label;
      document.getElementById("copy-bibtex-btn").textContent = rep.copy_btn;
      document.getElementById("portal-bibtex").textContent = currentLang === "fr" ? DATA.metadata.bibtex_fr_ca : DATA.metadata.bibtex;
      document.getElementById("rep-cli-label").textContent = rep.cli_label;
      document.getElementById("rep-cli-tests").textContent = rep.cli_tests;
      document.getElementById("rep-cli-sha").textContent = rep.cli_sha;

      var cLinks = [
        '<a class="contact-chip" href="' + esc(rep.email_href) + '">' + esc(rep.email_label) + '</a>'
      ];
      if (LINKEDIN_URL && /^https?:\\/\\//.test(LINKEDIN_URL)) {{
        cLinks.push('<a class="contact-chip" href="' + esc(LINKEDIN_URL) + '" target="_blank" rel="noopener">' + esc(rep.linkedin_label) + '</a>');
      }}
      cLinks.push(
        '<a class="contact-chip" href="' + esc(rep.github_href) + '" target="_blank" rel="noopener">' + esc(rep.github_label) + '</a>',
        '<a class="contact-chip" href="' + esc(rep.zenodo_href) + '" target="_blank" rel="noopener">' + esc(rep.zenodo_label) + '</a>',
        '<a class="contact-chip" href="' + esc(rep.yale_href) + '" target="_blank" rel="noopener">' + esc(rep.yale_label) + '</a>'
      );
      document.getElementById("contact-archive-container").innerHTML =
        '<h4>' + esc(rep.contact_heading) + '</h4>' +
        '<p>' + esc(rep.contact_note) + '</p>' +
        '<div class="contact-links">' + cLinks.join("") + '</div>';
    }}

    function renderAll() {{
      renderChromeAndHero();
      renderAuthorNote();
      renderFindingsAndPlates();
      renderPassages();
      renderScholarship();
      renderAiDisclosure();
      renderTimeline();
      renderReportsSection();
      activateTab(activeTab, false);
    }}

    function setLang(newLang, updateHash) {{
      var norm = (newLang === "fr" || newLang === "fr-ca" || newLang === "fr_ca") ? "fr" : "en";
      currentLang = norm;
      if (updateHash) {{
        var sec = detectHashSectionId();
        var nextHash = sec ? ("#" + sec + "&lang=" + norm) : ("#lang=" + norm);
        try {{
          window.history.replaceState(null, "", nextHash);
        }} catch (e) {{
          window.location.hash = nextHash;
        }}
      }}
      renderAll();
    }}

    function wireFilterGroup(groupId, attrName, onChange) {{
      var grp = document.getElementById(groupId);
      grp.addEventListener("click", function (ev) {{
        var btn = ev.target.closest("button.pill-btn");
        if (!btn) return;
        var all = grp.querySelectorAll("button.pill-btn");
        for (var i = 0; i < all.length; i++) all[i].classList.remove("active");
        btn.classList.add("active");
        onChange(btn.getAttribute(attrName));
      }});
    }}

    try {{
      currentLang = detectInitialLang();

      document.getElementById("lang-toggle").addEventListener("click", function (ev) {{
        var btn = ev.target.closest("button[data-lang-btn]");
        if (!btn) return;
        setLang(btn.getAttribute("data-lang-btn"), true);
      }});

      document.getElementById("nav-links").addEventListener("click", function (ev) {{
        var link = ev.target.closest("a[href^='#']");
        if (!link) return;
        var targetId = (link.getAttribute("href") || "").replace(/^#/, "");
        var targetEl = targetId ? document.getElementById(targetId) : null;
        if (currentLang === "fr" && targetEl) {{
          ev.preventDefault();
          targetEl.scrollIntoView({{ behavior: "smooth" }});
          try {{
            window.history.replaceState(null, "", "#" + targetId + "&lang=fr");
          }} catch (e) {{
            window.location.hash = targetId + "&lang=fr";
          }}
        }}
      }});

      window.addEventListener("hashchange", function () {{
        var explicit = detectExplicitHashLang();
        if (explicit && explicit !== currentLang) {{
          setLang(explicit, false);
        }}
      }});

      wireFilterGroup("sec-filters", "data-sec", function (val) {{
        activeSec = val;
        renderPassages();
      }});
      document.getElementById("trans-search").addEventListener("input", function (ev) {{
        searchQuery = ev.target.value || "";
        renderPassages();
      }});
      wireFilterGroup("pillar-filters", "data-verdict", function (val) {{
        activeVerdict = val;
        renderScholarship();
      }});
      wireFilterGroup("epoch-filters", "data-epoch", function (val) {{
        activeEpoch = val;
        renderTimeline();
      }});

      wireTabs();
      wireCopyBibtex();
      renderAll();

      var initSec = detectHashSectionId();
      if (initSec) {{
        var initTarget = document.getElementById(initSec);
        if (initTarget && typeof initTarget.scrollIntoView === "function") {{
          initTarget.scrollIntoView();
        }}
      }}
    }} catch (err) {{
      renderErrors += 1;
      console.error(err);
    }}

    document.body.setAttribute("data-render-errors", String(renderErrors));
    document.body.setAttribute("data-passages-count", String(DATA.passages_18.length));
    document.body.setAttribute("data-featured-count", String(FEATURED_IDS.length));
    document.body.setAttribute("data-pillars-count", String(DATA.concordance_10.length));
    document.body.setAttribute("data-journey-count", String(DATA.timeline_18.length));
    document.body.setAttribute("data-plates-count", String(DATA.plates_14.length));
    document.body.setAttribute("data-author-note-ready", "true");
    document.body.setAttribute("data-ai-disclosure-ready", "true");
    document.body.setAttribute("data-contact-archive-ready", "true");
    document.body.setAttribute("data-portal-ready", "true");
  }})();
  </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 4. BILINGUAL README, CHROME PDF RENDERER, SHA-256 MANIFEST & COMPACT ZIP
# ---------------------------------------------------------------------------


def build_bilingual_readme_md(data: dict[str, Any]) -> str:
    meta = data["metadata"]
    corp = meta["verified_metrics"]["corpus"]
    p5 = meta["verified_metrics"]["pillar_5_hoax_vs_h2"]
    p10 = meta["verified_metrics"]["pillar_10_gold_standard"]
    today_str = meta["release_date"]

    return f"""# The Voynich Manuscript (*Beinecke MS 408*) — Bilingual Public Edition (`English` & `Français (CA)`)

**Project Direction / Direction du projet :**  
- {DIRECTION_CREDIT_EN}  
- {DIRECTION_CREDIT_FR}

**Official Source Manuscript / Manuscrit source officiel :**  
- *Beinecke MS 408 ("The Voynich Manuscript")*, **Beinecke Rare Book and Manuscript Library, Yale University** (Digital Facsimile ID `2002046`)  
- *Beinecke MS 408 (« Le manuscrit de Voynich »)*, **{YALE_REPO_FR}** (identifiant de fac-similé numérique `2002046`)  
- **Official Collection URL / Portail officiel :** <{BEINECKE_URL}>  
- **Release Date / Date de publication :** `{today_str}` · **Verified Blind Proof Vault :** `{corp['blind_tests_total']} / {corp['blind_tests_total']}` frozen blind tests (`{corp['blind_test_files_total']}` suites) strictly untouched

> **Institutional Acknowledgment / Remerciements institutionnels :**  
> {meta['attribution_en']['acknowledgment_statement']}  
> {meta['attribution_fr_ca']['acknowledgment_statement']}

---

## Quick Start — English & Français (CA)

### 1. Five-Minute Executive Summaries / Synthèses illustrées en cinq minutes
- **English (5-page illustrated PDF):** [`VOYNICH_QUICK_STORY_EN.pdf`](VOYNICH_QUICK_STORY_EN.pdf) (also [`VOYNICH_QUICK_STORY_EN.md`](VOYNICH_QUICK_STORY_EN.md) & [`public_edition/VOYNICH_QUICK_STORY_EN.html`](public_edition/VOYNICH_QUICK_STORY_EN.html))
- **Français canadien (PDF illustré de 5 pages) :** [`VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`](VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf) (aussi [`VOYNICH_HISTOIRE_RAPIDE_FR_CA.md`](VOYNICH_HISTOIRE_RAPIDE_FR_CA.md) et [`public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html`](public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html))

### 2. Interactive Bilingual Research Publication Portal / Portail web bilingue interactif
- **English default:** Open [`public_edition/index.html`](public_edition/index.html) directly in any browser (100% offline!).
- **Direct Canadian French link / Lien direct en français (CA) :** Open [`public_edition/index.html#lang=fr`](public_edition/index.html#lang=fr) (or click **`Français (CA)`** in the top navigation bar to switch the entire publication live — hero, author's note, key findings, all 18 folio case studies, 3-tab methodology & verification log, 14 analytical figures, and BibTeX citation).

### 3. Complete Computational & Forensic Studies (`27` US Letter Pages, 14 Analytical Plates)
- **Full Study (English):** [`VOYNICH_FINAL_HUMAN_REPORT.pdf`](VOYNICH_FINAL_HUMAN_REPORT.pdf)
- **Étude complète en français canadien (`fr-CA`) :** [`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`](VOYNICH_RAPPORT_FINAL_FR_CA.pdf) (Markdown : [`VOYNICH_RAPPORT_FINAL_FR_CA.md`](VOYNICH_RAPPORT_FINAL_FR_CA.md) · HTML : [`public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html`](public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html))

### 4. Chamber-1 Frozen Blind Technical Paper (Strictly Untouched)
- [`FINAL_RESEARCH_PAPER_V18.pdf`](FINAL_RESEARCH_PAPER_V18.pdf) — 15-page blind zero-reference scientific paper (`RMS-z = {p5['h2_rms_z_pooled']:.4f}`, `-{p10['internal_equivocation_drop_pct']:.1f}%` equivocation drop, `0/100` fake keys accepted).
- *(In the full workspace repository, [`atlas/translations.html`](atlas/translations.html), [`atlas/index.html`](atlas/index.html), and [`MANUSCRIPT_MONOGRAPH.pdf`](MANUSCRIPT_MONOGRAPH.pdf) provide the complete 205-folio technical workbench, archival observatory, and 57-page blind monograph.)*

---

## Human-Directed AI Research Experiment & Local Compute Disclosure / Transparence IA et calcul local

- **English:** An open **Human-Directed AI Research Experiment** conceived and directed by **Sébastien Bernard** (born from a long-standing independent curiosity about *Beinecke MS 408*). Nearly all quantitative measurements, image/spectral forensics, `10,000`-permutation BH FDR tests, Inverse-`H2` peeling, Optimal Transport alignments, and **`692+` automated unit tests** ran locally on Sébastien's **macOS** computer in open-source **Python 3.13** (**NumPy**, **SciPy**, **Pillow (PIL)**, **scikit-image**, **NetworkX**), **Poppler** (`pdfinfo`, `pdftoppm`, `pdftotext`), **Node.js**, and **Headless Chrome**. Multi-agent specialist and read-only verifier swarms were predominantly powered by Google's **Gemini** family (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**), complemented by exploratory and cross-check audit work (Phases 8–10) with **OpenAI** (**Astra**). *No AI opinion or intuition was ever accepted on faith* — deterministic local code, read-only verifiers, planted positive controls, and our `0 / 100` fake-key Anti-Pareidolia Harness decided every verdict.
- **Français (CA) :** Expérience ouverte de recherche IA dirigée par un humain, conçue et dirigée par **Sébastien Bernard** (née d'une curiosité indépendante de longue date pour *Beinecke MS 408*). La quasi-totalité des calculs, analyses d'image et d'encre, tests à `10 000` permutations BH FDR, décapage inverse-`H2`, transport optimal et **`692+` tests unitaires automatisés** ont été exécutés localement sur le poste **macOS** de Sébastien en **Python 3.13** open source (**NumPy**, **SciPy**, **Pillow (PIL)**, **scikit-image**, **NetworkX**), **Poppler**, **Node.js** et **Headless Chrome**, avec des essaims multi-agents propulsés principalement par la famille **Gemini** de Google (**Gemini Helium**, **Gemini Neon**, **Gemini Carbon**) et un faible pourcentage d'audits exploratoires (phases 8 à 10) avec **OpenAI** (**Astra**). *Aucune opinion ni intuition d'IA n'a jamais été acceptée sur parole* — chaque verdict repose sur du code local déterministe, des vérificateurs en lecture seule, des témoins implantés et notre bouclier anti-paréidolie à `0 / 100` fausses clés admises.

---

## Compact Offline Share Pack & Independent Verification

The compact bilingual archive **`VOYNICH_BILINGUAL_SHARE_PACK_V20.zip`** (`< 85 MB`) bundles all four illustrated Public PDFs (EN & FR-CA Quick Stories + Full Reports), the 15-page Blind Technical Paper, all bilingual Markdown/HTML/JSON files, and every single Beinecke MS 408 thumbnail, mini crop, and museum plate referenced by `public_edition/*.html` so the interactive bilingual portal works **100% offline** out of the box (excluding raw `2002046.pdf`).

### Run Full Automated Verification (Chamber 1 + Phase 19 + Phase 20)
```bash
python3 -m unittest discover -s tests -v
```

### Verify Cryptographic SHA-256 Checksums
```bash
# Phase 20 Bilingual Public Edition (100% OK)
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt

# Chamber-1 Frozen Blind Proof Vault (23/23 OK — 100% untouched)
shasum -a 256 -c RELEASE_SHA256_V18.txt
```

### Verify Compact Share Pack Integrity
```bash
python3 -c "import zipfile; z = zipfile.ZipFile('VOYNICH_BILINGUAL_SHARE_PACK_V20.zip'); assert z.testzip() is None; print('ZIP OK:', len(z.namelist()), 'files')"
```
"""


def render_pdf_via_chrome(html_path: Path, pdf_path: Path) -> None:
    if not CHROME_BIN.exists():
        raise FileNotFoundError(f"Google Chrome not found at {CHROME_BIN}")
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_pdf = pdf_path.with_name(f".{pdf_path.name}.tmp.{os.getpid()}.pdf")
    cmd = [
        str(CHROME_BIN),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={tmp_pdf}",
        html_path.resolve().as_uri(),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
        if res.returncode != 0 or not tmp_pdf.exists() or tmp_pdf.stat().st_size < 100_000:
            raise RuntimeError(f"Headless Chrome print-to-pdf failed (rc={res.returncode}): {res.stderr}")
        os.replace(tmp_pdf, pdf_path)
    finally:
        if tmp_pdf.exists():
            tmp_pdf.unlink(missing_ok=True)


SHA256_MANIFEST_V20_FILES: tuple[str, ...] = (
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "VOYNICH_QUICK_STORY_EN.md",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.md",
    "VOYNICH_RAPPORT_FINAL_FR_CA.md",
    "public_edition/VOYNICH_QUICK_STORY_EN.html",
    "public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html",
    "public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html",
    "public_edition/index.html",
    "public_edition/data/bilingual_content_v20.json",
    "README_BILINGUAL_PUBLIC_V20.md",
)


def write_sha256_manifest_v20() -> None:
    lines: list[str] = []
    for rel in SHA256_MANIFEST_V20_FILES:
        path = REPO_ROOT / rel
        if not path.is_file():
            raise FileNotFoundError(f"Missing v20 manifest target: {path}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {rel}")
    _atomic_write_text(OUT_SHA256, "\n".join(lines) + "\n")


ZIP_V20_TOP_FILES: tuple[str, ...] = (
    "README_BILINGUAL_PUBLIC_V20.md",
    "PUBLIC_RELEASE_SHA256_V20.txt",
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "VOYNICH_QUICK_STORY_EN.md",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.md",
    "VOYNICH_RAPPORT_FINAL_FR_CA.md",
    "FINAL_RESEARCH_PAPER_V18.pdf",
)


def _collect_referenced_atlas_assets() -> list[str]:
    """Find EVERY exact `atlas/assets/...` image referenced anywhere in `public_edition/*.html`."""
    refs: set[str] = set()
    for html_fp in sorted(PUB_DIR.glob("*.html")):
        txt = html_fp.read_text(encoding="utf-8")
        # 1. Static HTML src/data-zoom-src attributes
        for m in re.findall(r'(?:src|data-zoom-src)="([^"]+)"', txt):
            if "atlas/assets/" in m:
                arc = posixpath.normpath(posixpath.join("public_edition", m.split("#", 1)[0].split("?", 1)[0]))
                if arc.startswith("atlas/assets/"):
                    refs.add(arc)
        # 2. Embedded JSON paths (e.g. "../atlas/assets/..." or "atlas/assets/...")
        for m in re.findall(r'"((?:\.\./)?atlas/assets/[^"]+\.(?:png|jpg|jpeg|webp))"', txt):
            if m.startswith("../"):
                arc = posixpath.normpath(posixpath.join("public_edition", m))
            else:
                arc = posixpath.normpath(m)
            if arc.startswith("atlas/assets/"):
                refs.add(arc)

    verified: list[str] = []
    for arc in sorted(refs):
        fp = REPO_ROOT / arc
        if not fp.is_file() or fp.stat().st_size == 0:
            raise FileNotFoundError(f"Referenced atlas asset missing: {arc}")
        verified.append(arc)
    return verified


def build_compact_share_zip_v20() -> tuple[int, int]:
    """Build compact (< 85 MB) offline-ready `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip`."""
    tmp_zip = OUT_ZIP.with_name(f".{OUT_ZIP.name}.tmp.{os.getpid()}.zip")
    atlas_assets = _collect_referenced_atlas_assets()
    seen: set[str] = set()
    count = 0
    try:
        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            def _add(arc: str) -> None:
                nonlocal count
                if arc in seen:
                    return
                fp = REPO_ROOT / arc
                if not fp.is_file():
                    raise FileNotFoundError(f"Missing zip member: {fp}")
                zf.write(fp, arcname=arc)
                seen.add(arc)
                count += 1

            for rel in ZIP_V20_TOP_FILES:
                _add(rel)

            for fp in sorted(PUB_DIR.rglob("*")):
                if not fp.is_file():
                    continue
                name = fp.name
                if name in (".DS_Store", "giscus_config.json") or ".tmp" in name or name.lower() == "2002046.pdf":
                    continue
                _add(fp.relative_to(REPO_ROOT).as_posix())

            for arc in atlas_assets:
                _add(arc)

        with zipfile.ZipFile(tmp_zip, "r") as chk:
            bad = chk.testzip()
            if bad is not None:
                raise RuntimeError(f"Zip CRC integrity check failed at member: {bad}")
        os.replace(tmp_zip, OUT_ZIP)
    finally:
        if tmp_zip.exists():
            tmp_zip.unlink(missing_ok=True)
    return count, len(atlas_assets)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Phase 20 Stage-2 Bilingual Public Deliverables")
    parser.add_argument("--no-pdf", action="store_true", help="Skip Chrome PDF rendering")
    parser.add_argument("--no-zip", action="store_true", help="Skip ZIP packaging")
    parser.add_argument(
        "--linkedin-url",
        default=DEFAULT_LINKEDIN_URL,
        help=(
            f"LinkedIn profile URL for the Contact & Open Archive card "
            f"(default: {DEFAULT_LINKEDIN_URL}; pass empty string to omit)."
        ),
    )
    args = parser.parse_args()

    # Remove deprecated Giscus config if present (Option 1: clean read-only museum exhibit)
    legacy_giscus = PUB_DIR / "giscus_config.json"
    if legacy_giscus.exists():
        legacy_giscus.unlink()

    data = _load_json(BILINGUAL_JSON)

    # 1. Build 5-Minute Quick Story HTMLs (EN & FR-CA)
    quick_en_html = build_quick_story_html(data, "en")
    quick_fr_html = build_quick_story_html(data, "fr_ca")
    _self_audit_prose(quick_en_html, "public_edition/VOYNICH_QUICK_STORY_EN.html", check_fr_leaks=False)
    _self_audit_prose(quick_fr_html, "public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html", check_fr_leaks=True)
    _self_audit_html_offline(quick_en_html, "public_edition/VOYNICH_QUICK_STORY_EN.html")
    _self_audit_html_offline(quick_fr_html, "public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html")
    _verify_html_images(quick_en_html, "public_edition/VOYNICH_QUICK_STORY_EN.html")
    _verify_html_images(quick_fr_html, "public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html")
    _atomic_write_text(OUT_QUICK_EN_HTML, quick_en_html)
    _atomic_write_text(OUT_QUICK_FR_HTML, quick_fr_html)
    print(f"[bilingual-v20] Wrote public_edition/{OUT_QUICK_EN_HTML.name} ({OUT_QUICK_EN_HTML.stat().st_size:,} B)")
    print(f"[bilingual-v20] Wrote public_edition/{OUT_QUICK_FR_HTML.name} ({OUT_QUICK_FR_HTML.stat().st_size:,} B)")

    # 2. Build Full Canadian French Flagship Report HTML
    report_fr_html = build_flagship_report_fr_html(data)
    _self_audit_prose(report_fr_html, "public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html", check_fr_leaks=True)
    _self_audit_html_offline(report_fr_html, "public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html")
    _verify_html_images(report_fr_html, "public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html")
    _atomic_write_text(OUT_REPORT_FR_HTML, report_fr_html)
    print(f"[bilingual-v20] Wrote public_edition/{OUT_REPORT_FR_HTML.name} ({OUT_REPORT_FR_HTML.stat().st_size:,} B)")

    # 3. Render all 3 new PDFs via Headless Chrome
    if not args.no_pdf:
        render_pdf_via_chrome(OUT_QUICK_EN_HTML, OUT_QUICK_EN_PDF)
        print(f"[bilingual-v20] Wrote {OUT_QUICK_EN_PDF.name} ({OUT_QUICK_EN_PDF.stat().st_size:,} B)")
        render_pdf_via_chrome(OUT_QUICK_FR_HTML, OUT_QUICK_FR_PDF)
        print(f"[bilingual-v20] Wrote {OUT_QUICK_FR_PDF.name} ({OUT_QUICK_FR_PDF.stat().st_size:,} B)")
        render_pdf_via_chrome(OUT_REPORT_FR_HTML, OUT_REPORT_FR_PDF)
        print(f"[bilingual-v20] Wrote {OUT_REPORT_FR_PDF.name} ({OUT_REPORT_FR_PDF.stat().st_size:,} B)")

    # 4. Build clean read-only Bilingual Portal (public_edition/index.html)
    portal_html = build_bilingual_portal_html(data, linkedin_url=args.linkedin_url.strip())
    _self_audit_prose(portal_html, "public_edition/index.html", check_fr_leaks=False)
    _self_audit_html_offline(portal_html, "public_edition/index.html")
    _verify_html_images(portal_html, "public_edition/index.html")
    _atomic_write_text(OUT_PORTAL_HTML, portal_html)
    print(f"[bilingual-v20] Wrote public_edition/{OUT_PORTAL_HTML.name} ({OUT_PORTAL_HTML.stat().st_size:,} B)")

    # 5. Build README_BILINGUAL_PUBLIC_V20.md
    readme_md = build_bilingual_readme_md(data)
    _self_audit_prose(readme_md, "README_BILINGUAL_PUBLIC_V20.md", check_fr_leaks=False)
    _atomic_write_text(OUT_README_MD, readme_md)
    print(f"[bilingual-v20] Wrote {OUT_README_MD.name} ({OUT_README_MD.stat().st_size:,} B)")

    # 6. Generate PUBLIC_RELEASE_SHA256_V20.txt LAST
    write_sha256_manifest_v20()
    print(f"[bilingual-v20] Wrote {OUT_SHA256.name} ({len(SHA256_MANIFEST_V20_FILES)} entries)")

    # 7. Package VOYNICH_BILINGUAL_SHARE_PACK_V20.zip VERY LAST
    if not args.no_zip:
        n_zip, n_atlas = build_compact_share_zip_v20()
        size_mb = OUT_ZIP.stat().st_size / (1024 * 1024)
        print(
            f"[bilingual-v20] Wrote {OUT_ZIP.name} "
            f"({OUT_ZIP.stat().st_size:,} B = {size_mb:.2f} MB, {n_zip} files incl. {n_atlas} referenced atlas assets)"
        )


if __name__ == "__main__":
    main()
