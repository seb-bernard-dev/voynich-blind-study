#!/usr/bin/env python3
"""Unit tests for Phase 21 Track #1 (`ai-transparency-v21`).

Verifies Human-Directed AI Research Experiment, Local Workstation Python 3.13 Compute,
Multi-Agent AI Swarm Attribution (Gemini Helium / Neon / Carbon + OpenAI Astra), and
Zero-Faith Verification Disclosure across ALL English & Canadian French (`fr-CA`) public
deliverables:
  1. All 4 Public PDFs strictly < 24 MiB (< 25,165,824 B), US Letter (612x792 pts),
     and within exact page budgets (Quick Stories 3-5 pp; Full Reports 20-30 / 22-30 pp)
  2. English Flagship Report (PDF / MD / HTML) exact AI & Local Compute disclosure
  3. English 5-Minute Quick Story (PDF / MD / HTML) exact AI & Local Compute disclosure
  4. Canadian French 5-Minute Quick Story (PDF / MD / HTML) idiomatic `fr-CA` disclosure
  5. Canadian French Flagship Report (PDF / MD / HTML) idiomatic `fr-CA` disclosure
  6. `bilingual_content_v20.json` schema + live Headless Chrome `--dump-dom` on
     `public_edition/index.html` (EN) and `public_edition/index.html#lang=fr` (FR-CA)
  7. Regenerated SHA-256 manifests (`PUBLIC_RELEASE_SHA256_V19.txt` & `V20.txt`) and
     compact `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (< 85 MB, `testzip() is None`)
  8. Chamber-1 Frozen Blind Proof Vault (`RELEASE_SHA256_V18.txt`) 23/23 OK untouched
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import unittest
import zipfile
from pathlib import Path

from src.build_bilingual_content_v20 import FORBIDDEN_EN_LEAKS_IN_FR

REPO_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = REPO_ROOT / "public_edition"

QUICK_EN_PDF = REPO_ROOT / "VOYNICH_QUICK_STORY_EN.pdf"
QUICK_EN_MD = REPO_ROOT / "VOYNICH_QUICK_STORY_EN.md"
QUICK_EN_HTML = PUB_DIR / "VOYNICH_QUICK_STORY_EN.html"

QUICK_FR_PDF = REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"
QUICK_FR_MD = REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.md"
QUICK_FR_HTML = PUB_DIR / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.html"

REPORT_EN_PDF = REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.pdf"
REPORT_EN_MD = REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.md"
REPORT_EN_HTML = PUB_DIR / "VOYNICH_FINAL_HUMAN_REPORT.html"

REPORT_FR_PDF = REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"
REPORT_FR_MD = REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.md"
REPORT_FR_HTML = PUB_DIR / "VOYNICH_RAPPORT_FINAL_FR_CA.html"

PORTAL_HTML = PUB_DIR / "index.html"
BILINGUAL_JSON = PUB_DIR / "data" / "bilingual_content_v20.json"
V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
V19_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V19.txt"
V20_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
ZIP_V20 = REPO_ROOT / "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip"

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PDFINFO_BIN = Path("/opt/homebrew/bin/pdfinfo")
PDFTOTEXT_BIN = Path("/opt/homebrew/bin/pdftotext")

MAX_PDF_BYTES = 24 * 1024 * 1024  # 24 MiB = 25,165,824 bytes (safely under 25 MiB)

REQUIRED_EN_TOKENS = (
    "Human-Directed AI Research Experiment, Local Compute & Multi-Agent Methodology Disclosure",
    "Human-Directed AI Research Experiment",
    "Sébastien Bernard",
    "Beinecke MS 408",
    "macOS",
    "Python 3.13",
    "NumPy",
    "SciPy",
    "Pillow (PIL)",
    "scikit-image",
    "NetworkX",
    "Poppler",
    "pdfinfo",
    "pdftoppm",
    "pdftotext",
    "Node.js",
    "Headless Chrome",
    "10,000",
    "692+",
    "Gemini",
    "Gemini Helium",
    "Gemini Neon",
    "Gemini Carbon",
    "OpenAI",
    "Astra",
    "Phases 8–10",
    "No AI opinion or intuition was ever accepted on faith",
    "0 / 100",
    "Anti-Pareidolia Harness",
)

REQUIRED_FR_TOKENS = (
    "Expérience de recherche IA dirigée par un humain, calcul local et méthodologie multi-agents",
    "Sébastien Bernard",
    "Beinecke MS 408",
    "macOS",
    "Python 3.13",
    "NumPy",
    "SciPy",
    "Pillow (PIL)",
    "scikit-image",
    "NetworkX",
    "Poppler",
    "pdfinfo",
    "pdftoppm",
    "pdftotext",
    "Node.js",
    "Headless Chrome",
    "10 000",
    "692+",
    "Gemini",
    "Gemini Helium",
    "Gemini Neon",
    "Gemini Carbon",
    "OpenAI",
    "Astra",
    "phases 8 à 10",
    "Aucune opinion ni intuition d'IA n'a jamais été acceptée sur parole",
    "0 / 100",
    "anti-paréidolie",
)


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _strip_html_visible(html_text: str) -> str:
    no_js = re.sub(r"<script\b[^>]*>.*?</script>", " ", html_text, flags=re.S | re.I)
    no_css = re.sub(r"<style\b[^>]*>.*?</style>", " ", no_js, flags=re.S | re.I)
    return _norm_ws(html.unescape(re.sub(r"<[^>]+>", " ", no_css)))


def _inspect_pdf(pdf_path: Path) -> tuple[int, float, float, int, str]:
    size_bytes = pdf_path.stat().st_size
    pinfo = subprocess.run([str(PDFINFO_BIN), str(pdf_path)], capture_output=True, text=True)
    assert pinfo.returncode == 0, f"pdfinfo failed on {pdf_path}: {pinfo.stderr}"
    m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
    m_sz = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", pinfo.stdout, re.M)
    assert m_pg and m_sz, f"Missing page metrics from pdfinfo for {pdf_path}"
    ptxt = subprocess.run([str(PDFTOTEXT_BIN), str(pdf_path), "-"], capture_output=True, text=True)
    assert ptxt.returncode == 0, f"pdftotext failed on {pdf_path}: {ptxt.stderr}"
    return int(m_pg.group(1)), float(m_sz.group(1)), float(m_sz.group(2)), size_bytes, _norm_ws(ptxt.stdout)


def _dump_portal_dom(suffix: str = "") -> str:
    uri = PORTAL_HTML.resolve().as_uri() + suffix
    res = subprocess.run(
        [
            str(CHROME_BIN),
            "--headless=new",
            "--disable-gpu",
            "--virtual-time-budget=5000",
            "--dump-dom",
            uri,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0, f"Chrome --dump-dom failed for {uri}: {res.stderr}"
    return res.stdout


class TestAiTransparencyV21(unittest.TestCase):
    def test_01_all_four_pdfs_under_24_mib_letter_and_exact_page_ranges(self) -> None:
        specs = (
            (QUICK_EN_PDF, 3, 5),
            (QUICK_FR_PDF, 3, 5),
            (REPORT_EN_PDF, 20, 30),
            (REPORT_FR_PDF, 22, 30),
        )
        for pdf_path, min_pg, max_pg in specs:
            self.assertTrue(pdf_path.is_file(), f"Missing PDF: {pdf_path}")
            n_pg, w, h, n_bytes, _ = _inspect_pdf(pdf_path)
            self.assertGreaterEqual(n_pg, min_pg, f"{pdf_path.name} expected {min_pg}-{max_pg} pages, got {n_pg}")
            self.assertLessEqual(n_pg, max_pg, f"{pdf_path.name} expected {min_pg}-{max_pg} pages, got {n_pg}")
            self.assertAlmostEqual(w, 612.0, delta=2.0, msg=f"{pdf_path.name} width not US Letter")
            self.assertAlmostEqual(h, 792.0, delta=2.0, msg=f"{pdf_path.name} height not US Letter")
            self.assertLess(
                n_bytes,
                MAX_PDF_BYTES,
                f"{pdf_path.name} exceeds 24 MiB Cloudflare safety cap ({n_bytes:,} B >= {MAX_PDF_BYTES:,} B)",
            )

    def test_02_en_flagship_report_pdf_md_html_ai_disclosure(self) -> None:
        _, _, _, _, pdf_txt = _inspect_pdf(REPORT_EN_PDF)
        md_txt = _norm_ws(REPORT_EN_MD.read_text(encoding="utf-8"))
        html_txt = _strip_html_visible(REPORT_EN_HTML.read_text(encoding="utf-8"))

        for label, corpus in (
            ("VOYNICH_FINAL_HUMAN_REPORT.pdf", pdf_txt),
            ("VOYNICH_FINAL_HUMAN_REPORT.md", md_txt),
            ("public_edition/VOYNICH_FINAL_HUMAN_REPORT.html", html_txt),
        ):
            for needle in REQUIRED_EN_TOKENS:
                self.assertIn(needle, corpus, f"Missing EN AI-disclosure token '{needle}' in {label}")

    def test_03_quick_story_en_pdf_md_html_ai_disclosure(self) -> None:
        _, _, _, _, pdf_txt = _inspect_pdf(QUICK_EN_PDF)
        md_txt = _norm_ws(QUICK_EN_MD.read_text(encoding="utf-8"))
        html_txt = _strip_html_visible(QUICK_EN_HTML.read_text(encoding="utf-8"))

        for label, corpus in (
            ("VOYNICH_QUICK_STORY_EN.pdf", pdf_txt),
            ("VOYNICH_QUICK_STORY_EN.md", md_txt),
            ("public_edition/VOYNICH_QUICK_STORY_EN.html", html_txt),
        ):
            for needle in REQUIRED_EN_TOKENS:
                self.assertIn(needle, corpus, f"Missing EN AI-disclosure token '{needle}' in {label}")

    def test_04_quick_story_fr_ca_pdf_md_html_ai_disclosure(self) -> None:
        _, _, _, _, pdf_txt = _inspect_pdf(QUICK_FR_PDF)
        md_raw = QUICK_FR_MD.read_text(encoding="utf-8")
        md_txt = _norm_ws(md_raw)
        html_txt = _strip_html_visible(QUICK_FR_HTML.read_text(encoding="utf-8"))

        self.assertNotIn('"', md_raw, "Straight double quote forbidden in VOYNICH_HISTOIRE_RAPIDE_FR_CA.md")
        for label, corpus in (
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf", pdf_txt),
            ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.md", md_txt),
            ("public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html", html_txt),
        ):
            for needle in REQUIRED_FR_TOKENS:
                self.assertIn(needle, corpus, f"Missing FR-CA AI-disclosure token '{needle}' in {label}")
            for leak in FORBIDDEN_EN_LEAKS_IN_FR:
                self.assertNotIn(leak, corpus, f"English boilerplate leak '{leak}' in {label}")
            self.assertNotIn("rejetant 0 / 100", corpus.replace("`", ""), f"Inverted FR fake-key polarity in {label}")
            self.assertIn("0 / 100 fausses clés admises", corpus.replace("`", ""), f"Missing exact FR fake-key polarity in {label}")

    def test_05_french_flagship_report_pdf_md_html_ai_disclosure(self) -> None:
        _, _, _, _, pdf_txt = _inspect_pdf(REPORT_FR_PDF)
        md_raw = REPORT_FR_MD.read_text(encoding="utf-8")
        md_txt = _norm_ws(md_raw)
        html_txt = _strip_html_visible(REPORT_FR_HTML.read_text(encoding="utf-8"))

        self.assertNotIn('"', md_raw, "Straight double quote forbidden in VOYNICH_RAPPORT_FINAL_FR_CA.md")
        for label, corpus in (
            ("VOYNICH_RAPPORT_FINAL_FR_CA.pdf", pdf_txt),
            ("VOYNICH_RAPPORT_FINAL_FR_CA.md", md_txt),
            ("public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html", html_txt),
        ):
            for needle in REQUIRED_FR_TOKENS:
                self.assertIn(needle, corpus, f"Missing FR-CA AI-disclosure token '{needle}' in {label}")
            for leak in FORBIDDEN_EN_LEAKS_IN_FR:
                self.assertNotIn(leak, corpus, f"English boilerplate leak '{leak}' in {label}")
            self.assertNotIn("rejetant 0 / 100", corpus.replace("`", ""), f"Inverted FR fake-key polarity in {label}")
            self.assertIn("0 / 100 fausses clés admises", corpus.replace("`", ""), f"Missing exact FR fake-key polarity in {label}")

    def test_06_bilingual_json_and_live_portal_dom_en_and_fr_ca_ai_disclosure(self) -> None:
        data = json.loads(BILINGUAL_JSON.read_text(encoding="utf-8"))
        self.assertIn("ai_transparency", data)
        for lang in ("en", "fr_ca"):
            blk = data["ai_transparency"][lang]
            self.assertEqual(len(blk["pillars"]), 4)
            self.assertTrue(blk["title"])
            self.assertTrue(blk["verdict_bar"])

        # Live DOM in default English
        dom_en = _dump_portal_dom("")
        self.assertIn('data-portal-ready="true"', dom_en)
        self.assertIn('data-render-errors="0"', dom_en)
        self.assertIn('data-ai-disclosure-ready="true"', dom_en)
        self.assertNotIn("[object Object]", dom_en)
        self.assertEqual(len(re.findall(r'data-ai-pillar="[1-4]"', dom_en)), 4)
        vis_en = _strip_html_visible(dom_en)
        for needle in REQUIRED_EN_TOKENS:
            self.assertIn(needle, vis_en, f"Missing EN AI-disclosure token '{needle}' in portal DOM")

        # Live DOM in Canadian French (#lang=fr)
        dom_fr = _dump_portal_dom("#lang=fr")
        self.assertIn('<html lang="fr-CA">', dom_fr)
        self.assertIn('data-lang="fr"', dom_fr)
        self.assertIn('data-portal-ready="true"', dom_fr)
        self.assertIn('data-render-errors="0"', dom_fr)
        self.assertIn('data-ai-disclosure-ready="true"', dom_fr)
        self.assertNotIn("[object Object]", dom_fr)
        self.assertEqual(len(re.findall(r'data-ai-pillar="[1-4]"', dom_fr)), 4)
        vis_fr = _strip_html_visible(dom_fr)
        for needle in REQUIRED_FR_TOKENS:
            self.assertIn(needle, vis_fr, f"Missing FR-CA AI-disclosure token '{needle}' in #lang=fr portal DOM")
        for leak in FORBIDDEN_EN_LEAKS_IN_FR:
            self.assertNotIn(leak, vis_fr, f"English boilerplate leak '{leak}' in #lang=fr portal DOM")
        self.assertNotIn("rejetant 0 / 100", vis_fr, "Inverted FR fake-key polarity in #lang=fr portal DOM")
        self.assertIn("0 / 100 fausses clés admises", vis_fr, "Missing exact FR fake-key polarity in #lang=fr portal DOM")

    def test_07_sha256_manifests_and_compact_bilingual_zip_integrity(self) -> None:
        # v19 immutable lines (12/12 OK)
        v19_lines = [
            ln
            for ln in V19_SHA256.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.endswith("  public_edition/index.html")
        ]
        chk19 = subprocess.run(
            ["shasum", "-a", "256", "-c"],
            input="\n".join(v19_lines) + "\n",
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk19.returncode, 0, f"v19 SHA-256 check failed:\n{chk19.stdout}\n{chk19.stderr}")

        # v20 full manifest (12/12 OK)
        chk20 = subprocess.run(
            ["shasum", "-a", "256", "-c", str(V20_SHA256)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk20.returncode, 0, f"v20 SHA-256 check failed:\n{chk20.stdout}\n{chk20.stderr}")

        # Compact bilingual zip < 85 MB and CRC valid
        zip_mb = ZIP_V20.stat().st_size / (1024 * 1024)
        self.assertLess(zip_mb, 85.0, f"Bilingual zip exceeds 85 MB ({zip_mb:.2f} MB)")
        with zipfile.ZipFile(ZIP_V20, "r") as zf:
            self.assertIsNone(zf.testzip(), "Corrupt CRC inside VOYNICH_BILINGUAL_SHARE_PACK_V20.zip")

    def test_08_chamber1_frozen_blind_vault_23_of_23_untouched(self) -> None:
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(V18_SHA256)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"RELEASE_SHA256_V18.txt check failed:\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 23, f"Expected 23/23 untouched Chamber-1 files, got {len(ok_lines)}")


if __name__ == "__main__":
    unittest.main()
