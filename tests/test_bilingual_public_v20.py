#!/usr/bin/env python3
"""Unit tests for Phase 20 Stage-2 Bilingual Public Deliverables (`public-bilingual-studio`).

Verifies:
  1. All Stage-2 deliverables exist with expected size ranges and zero stray .tmp files
  2. Quick Story PDFs (`VOYNICH_QUICK_STORY_EN.pdf` & `VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`):
     3–5 US Letter (612x792 pts) pages, recipes CR238 & CR014, Sébastien Bernard & Yale Beinecke MS 408
  3. Full Canadian French Flagship Report (`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`):
     22–30 US Letter (612x792 pts) pages, Prologue + Chapters 1–7, 0,4742, 6,92, Yale & Sébastien Bernard
  4. All 3 new HTML documents offline hygiene, 14 plates in FR report, 0 broken imgs, 0 empty/dash cells,
     authentic Canadian French accents & zero English boilerplate leaks in FR HTMLs
  5. Upgraded Bilingual `public_edition/index.html` offline hygiene, sticky language toggle, all 4 Public PDF
     buttons + blind observatory links, Yale & Sébastien Bernard credits, and `node --check` exit 0
  6. Headless Chrome `--dump-dom` on `public_edition/index.html` (default English `data-lang="en"`):
     `data-portal-ready="true"`, `data-render-errors="0"`, 0 `[object Object]`, 0 empty/dash cells, 0 broken imgs
  7. Headless Chrome `--dump-dom` on `public_edition/index.html#lang=fr` (Canadian French `data-lang="fr"`,
     `<html lang="fr-CA">`): live French translation across hero/quick-story/7 chapters/18 passages/10 pillars/
     18 phases/14 plates/footer, zero EN boilerplate leaks, 0 `[object Object]`, 0 empty/dash cells, 0 broken imgs
  8. Zero cryptic internal code leaks & zero invented EN/FR botanical species names across all Stage-2 deliverables
  9. `README_BILINGUAL_PUBLIC_V20.md` & `PUBLIC_RELEASE_SHA256_V20.txt` (`shasum -a 256 -c` 12/12 OK)
 10. Compact `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (< 85 MB, `testzip() is None`, 0 raw 2002046.pdf, 0 .tmp,
     100% of referenced `atlas/assets/...` and `plates/...` images resolve offline inside the zip)
 11. Chamber-1 Frozen Blind Vault (`RELEASE_SHA256_V18.txt` 23/23 OK) AND Phase 19 English Flagship Report
     (`VOYNICH_FINAL_HUMAN_REPORT.pdf`/`.md`/`.html`) remain strictly 100% untouched
"""

from __future__ import annotations

import hashlib
import html
import posixpath
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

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

REPO_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = REPO_ROOT / "public_edition"

QUICK_EN_HTML = PUB_DIR / "VOYNICH_QUICK_STORY_EN.html"
QUICK_EN_PDF = REPO_ROOT / "VOYNICH_QUICK_STORY_EN.pdf"
QUICK_FR_HTML = PUB_DIR / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.html"
QUICK_FR_PDF = REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf"
REPORT_FR_HTML = PUB_DIR / "VOYNICH_RAPPORT_FINAL_FR_CA.html"
REPORT_FR_PDF = REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"
PORTAL_HTML = PUB_DIR / "index.html"
README_V20 = REPO_ROOT / "README_BILINGUAL_PUBLIC_V20.md"
SHA256_V20 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
SHARE_ZIP_V20 = REPO_ROOT / "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip"
V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
V19_SHA256 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V19.txt"

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PDFINFO_BIN = Path("/opt/homebrew/bin/pdfinfo")
PDFTOTEXT_BIN = Path("/opt/homebrew/bin/pdftotext")
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")

BARE_DASH_VALUES = {"", "-", "—", "–", "--", "---", "n/a", "N/A"}

EXPECTED_V19_PLATES = (
    "v19_voynich_5section_human_reading_spread.png",
    "v19_starred_recipes_human_vs_guild_reading.png",
    "v19_blind_vs_century_of_scholarship_matrix.png",
    "v19_the_18_phase_detective_journey_timeline.png",
)

EXPECTED_ZIP_TOP_FILES_V20 = (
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


def _strip_scripts(html_text: str) -> str:
    return re.sub(r"<script\b[^>]*>.*?</script>", "", html_text, flags=re.S | re.I)


def _strip_styles_and_scripts(html_text: str) -> str:
    no_js = _strip_scripts(html_text)
    no_css = re.sub(r"<style\b[^>]*>.*?</style>", "", no_js, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", no_css))


def _resolve_zip_rel(base_dir: str, rel_ref: str) -> str:
    clean = rel_ref.split("#", 1)[0].split("?", 1)[0]
    return posixpath.normpath(posixpath.join(base_dir, clean))


def _inspect_pdf(pdf_path: Path) -> tuple[int, float, float, str]:
    with pdf_path.open("rb") as fh:
        assert fh.read(8).startswith(b"%PDF-"), f"Invalid PDF header in {pdf_path}"
    pinfo = subprocess.run([str(PDFINFO_BIN), str(pdf_path)], capture_output=True, text=True)
    assert pinfo.returncode == 0, f"pdfinfo failed on {pdf_path}: {pinfo.stderr}"
    m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
    m_sz = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", pinfo.stdout, re.M)
    assert m_pg and m_sz, f"Missing page count/size in pdfinfo output for {pdf_path}"
    ptxt = subprocess.run([str(PDFTOTEXT_BIN), str(pdf_path), "-"], capture_output=True, text=True)
    assert ptxt.returncode == 0, f"pdftotext failed on {pdf_path}: {ptxt.stderr}"
    norm_txt = re.sub(r"\s+", " ", ptxt.stdout)
    return int(m_pg.group(1)), float(m_sz.group(1)), float(m_sz.group(2)), norm_txt


class TestBilingualPublicV20(unittest.TestCase):
    def test_01_all_stage2_deliverables_exist_and_zero_tmp_files(self) -> None:
        for path, min_size in (
            (QUICK_EN_HTML, 20_000),
            (QUICK_EN_PDF, 500_000),
            (QUICK_FR_HTML, 22_000),
            (QUICK_FR_PDF, 500_000),
            (REPORT_FR_HTML, 90_000),
            (REPORT_FR_PDF, 5_000_000),
            (PORTAL_HTML, 300_000),
            (README_V20, 2_500),
            (SHA256_V20, 600),
            (SHARE_ZIP_V20, 40_000_000),
        ):
            self.assertTrue(path.is_file(), f"Missing Stage-2 deliverable: {path}")
            self.assertGreater(path.stat().st_size, min_size, f"Unexpectedly small file: {path}")

        tmp_pub = list(PUB_DIR.rglob("*.tmp*"))
        tmp_root = [p for p in REPO_ROOT.iterdir() if p.is_file() and ".tmp" in p.name]
        self.assertEqual(tmp_pub, [], f"Leftover temp files in public_edition/: {tmp_pub}")
        self.assertEqual(tmp_root, [], f"Leftover temp files in repo root: {tmp_root}")

    def test_02_quick_story_pdfs_en_and_fr_ca_page_count_letter_and_content(self) -> None:
        n_en, w_en, h_en, txt_en = _inspect_pdf(QUICK_EN_PDF)
        self.assertGreaterEqual(n_en, 3, f"EN Quick Story expected 3–5 pages, got {n_en}")
        self.assertLessEqual(n_en, 5, f"EN Quick Story expected 3–5 pages, got {n_en}")
        self.assertAlmostEqual(w_en, 612.0, delta=2.0)
        self.assertAlmostEqual(h_en, 792.0, delta=2.0)
        for needle in (
            "The 600-Year-Old Secret Book",
            "Five Amazing Things We Actually Proved",
            "CR238",
            "CR014",
            "thaqo thaqo",
            "Directed by Sébastien Bernard",
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "2002046",
            "-81.6%",
            "6.92",
        ):
            self.assertIn(needle, txt_en, f"Missing '{needle}' in VOYNICH_QUICK_STORY_EN.pdf")

        n_fr, w_fr, h_fr, txt_fr = _inspect_pdf(QUICK_FR_PDF)
        self.assertGreaterEqual(n_fr, 3, f"FR-CA Quick Story expected 3–5 pages, got {n_fr}")
        self.assertLessEqual(n_fr, 5, f"FR-CA Quick Story expected 3–5 pages, got {n_fr}")
        self.assertAlmostEqual(w_fr, 612.0, delta=2.0)
        self.assertAlmostEqual(h_fr, 792.0, delta=2.0)
        for needle in (
            "Le livre secret vieux de 600 ans",
            "Cinq découvertes étonnantes",
            "CR238",
            "CR014",
            "thaqo thaqo",
            "Dirigé par Sébastien Bernard",
            "Beinecke MS 408",
            "Bibliothèque Beinecke de livres rares et de manuscrits, Université Yale",
            "2002046",
            "-81,6 %",
            "6,92",
        ):
            self.assertIn(needle, txt_fr, f"Missing '{needle}' in VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf")

    def test_03_french_flagship_report_pdf_letter_and_page_range(self) -> None:
        n_pg, w, h, txt = _inspect_pdf(REPORT_FR_PDF)
        self.assertGreaterEqual(n_pg, 22, f"FR Flagship Report expected 22–30 pages, got {n_pg}")
        self.assertLessEqual(n_pg, 30, f"FR Flagship Report expected 22–30 pages, got {n_pg}")
        self.assertAlmostEqual(w, 612.0, delta=2.0)
        self.assertAlmostEqual(h, 792.0, delta=2.0)

        for needle in (
            "Dévoiler le manuscrit de Voynich",
            "Beinecke MS 408",
            YALE_REPO_FR,
            "Dirigé par Sébastien Bernard",
            "2002046",
            "PROLOGUE ET VERDICT EXÉCUTIF",
            "Six cents ans sous nos yeux",
            "Sous le microscope numérique",
            "Graffiti ultérieurs contre la propre clé du scribe",
            "Percer le moteur à deux couches",
            "Ce que le livre enseigne réellement",
            "Lire le manuscrit de Voynich aujourd'hui",
            "Découverte à l'aveugle contre un siècle d'études",
            "Pourquoi ce n'est pas un alphabet phonétique",
            "0,4742",
            "6,92",
            "-81,6 %",
        ):
            self.assertIn(needle, txt, f"Missing '{needle}' in VOYNICH_RAPPORT_FINAL_FR_CA.pdf")

    def test_04_new_html_docs_offline_plates_images_and_french_hygiene(self) -> None:
        for html_path, is_fr in (
            (QUICK_EN_HTML, False),
            (QUICK_FR_HTML, True),
            (REPORT_FR_HTML, True),
        ):
            raw = html_path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"<script[^>]+src=", raw, re.I))
            self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", raw, re.I))
            self.assertIsNone(re.search(r"<img[^>]+src=['\"]https?://", raw, re.I))
            self.assertNotIn("fetch(", raw)
            self.assertNotIn("XMLHttpRequest", raw)
            self.assertIn(BEINECKE_URL, raw)

            clean = _strip_scripts(raw)
            imgs = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', clean))
            self.assertGreater(len(imgs), 5, f"Too few images in {html_path.name}")
            for src in imgs:
                resolved = (PUB_DIR / src).resolve()
                self.assertTrue(resolved.is_file() and resolved.stat().st_size > 500, f"Broken img in {html_path.name}: {src}")

            for td in re.findall(r"<td[^>]*>(.*?)</td>", clean, re.S):
                if "<img" in td:
                    continue
                val = re.sub(r"<[^>]+>", "", td).strip()
                self.assertNotIn(val, BARE_DASH_VALUES, f"Empty/bare-dash <td> in {html_path.name}: '{val}'")

            if is_fr:
                self.assertIn('<html lang="fr-CA">', raw)
                visible = _strip_styles_and_scripts(raw)
                for ch in ("é", "è", "ê", "à", "ç", "«", "»"):
                    self.assertIn(ch, visible, f"Missing French char '{ch}' in {html_path.name}")
                for leak in FORBIDDEN_EN_LEAKS_IN_FR:
                    self.assertNotIn(leak, visible, f"English boilerplate leak '{leak}' in {html_path.name}")

        # FR flagship HTML must embed all 14 museum plates including all 4 v19 plates
        fr_rep = REPORT_FR_HTML.read_text(encoding="utf-8")
        fig_blocks = re.findall(r'<figure\s+class="museum-plate[^"]*">(.*?)</figure>', fr_rep, re.S)
        self.assertEqual(len(fig_blocks), 14, f"Expected 14 museum plates in FR report HTML, got {len(fig_blocks)}")
        for pl in EXPECTED_V19_PLATES:
            self.assertIn(f"plates/{pl}", fr_rep)

    def test_05_bilingual_portal_offline_toggle_links_and_node_check(self) -> None:
        raw = PORTAL_HTML.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"<script[^>]+src=", raw, re.I))
        self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", raw, re.I))
        self.assertIsNone(re.search(r"<img[^>]+src=['\"]https?://", raw, re.I))
        self.assertNotIn("fetch(", raw)
        self.assertNotIn("XMLHttpRequest", raw)

        unesc = html.unescape(raw)
        for needle in (
            'id="lang-toggle"',
            'data-lang-btn="en"',
            'data-lang-btn="fr"',
            "Français (CA)",
            DIRECTION_CREDIT_EN,
            DIRECTION_CREDIT_FR,
            "Beinecke Rare Book and Manuscript Library, Yale University",
            YALE_REPO_FR,
            BEINECKE_URL,
            "../VOYNICH_QUICK_STORY_EN.pdf",
            "../VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
            "../VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "../VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
            "../atlas/translations.html",
            "../atlas/index.html",
            "../FINAL_RESEARCH_PAPER_V18.pdf",
            "../MANUSCRIPT_MONOGRAPH.pdf",
        ):
            self.assertIn(needle, unesc, f"Missing '{needle}' in public_edition/index.html")

        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', raw, re.S)
        self.assertGreater(len(scripts), 0)
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(scripts[-1])
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed on bilingual portal JS: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def _dump_portal_dom(self, suffix: str = "") -> str:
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
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed for {uri}: {res.stderr}")
        return res.stdout

    def _assert_portal_dom_healthy(self, dom: str, expected_lang: str, expected_html_lang: str) -> None:
        self.assertIn(f'<html lang="{expected_html_lang}">', dom)
        self.assertIn(f'data-lang="{expected_lang}"', dom)
        self.assertIn('data-portal-ready="true"', dom)
        self.assertIn('data-render-errors="0"', dom)
        self.assertIn('data-passages-count="18"', dom)
        self.assertIn('data-pillars-count="10"', dom)
        self.assertIn('data-journey-count="18"', dom)
        self.assertIn('data-plates-count="14"', dom)
        self.assertIn('data-quick-discoveries="5"', dom)
        self.assertIn('data-quick-recipes="2"', dom)
        self.assertNotIn("[object Object]", dom)

        dom_no_js = _strip_scripts(dom)
        rendered_pids = re.findall(r'data-passage-id="(P\d{2})"', dom_no_js)
        self.assertEqual(rendered_pids, [f"P{i:02d}" for i in range(1, 19)])
        self.assertEqual(len(re.findall(r'data-quick-discovery="\d+"', dom_no_js)), 5)
        self.assertEqual(len(re.findall(r'data-quick-recipe="CR\d+"', dom_no_js)), 2)

        tds = re.findall(r"<td[^>]*>(.*?)</td>", dom_no_js, re.S)
        self.assertGreater(len(tds), 200)
        for td in tds:
            txt = re.sub(r"<[^>]+>", "", td).strip()
            self.assertNotIn(txt, BARE_DASH_VALUES, f"Empty/bare-dash <td> in portal DOM ({expected_lang}): '{txt}'")

        imgs = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', dom_no_js))
        self.assertGreater(len(imgs), 50)
        for src in imgs:
            self.assertFalse(src.startswith("http"), f"External img in DOM ({expected_lang}): {src}")
            resolved = (PUB_DIR / src).resolve()
            self.assertTrue(resolved.is_file() and resolved.stat().st_size > 500, f"Broken img in DOM ({expected_lang}): {src}")

    def test_06_chrome_dump_dom_default_english(self) -> None:
        dom = self._dump_portal_dom("")
        self._assert_portal_dom_healthy(dom, expected_lang="en", expected_html_lang="en")
        visible = _strip_styles_and_scripts(dom)
        for needle in (
            "The 5-Minute Story for Everyone",
            "5-Min Quick Story (EN PDF)",
            "Histoire en 5 min (FR-CA PDF)",
            "Full Illustrated Report (EN PDF)",
            "Rapport complet (FR-CA PDF)",
            "Directed by Sébastien Bernard",
            "Showing 18 / 18 passages",
        ):
            self.assertIn(needle, visible, f"Missing English DOM text: '{needle}'")

    def test_07_chrome_dump_dom_canadian_french_hash(self) -> None:
        dom = self._dump_portal_dom("#lang=fr")
        self._assert_portal_dom_healthy(dom, expected_lang="fr", expected_html_lang="fr-CA")
        visible = _strip_styles_and_scripts(dom)
        for needle in (
            "L'histoire en 5 minutes pour tous",
            "Le livre secret vieux de 600 ans",
            "Dirigé par Sébastien Bernard",
            YALE_REPO_FR,
            "Histoire en 5 min (PDF FR-CA)",
            "Rapport complet (PDF FR-CA)",
            "Affichage de 18 / 18 passages",
            "5 pages FR-CA",
            "0 verbe",
            "1 verbe",
            "Dévoiler le manuscrit de Voynich",
        ):
            self.assertIn(needle, visible, f"Missing Canadian French DOM text: '{needle}'")
        self.assertNotIn("4 pages FR-CA", visible)
        self.assertIsNone(re.search(r"\b0 verbes\b", visible), "French pluralization defect: '0 verbes'")
        self.assertIsNone(re.search(r"\b1 verbes\b", visible), "French pluralization defect: '1 verbes'")
        self.assertNotIn("Plate Preview", visible, "Untranslated English lightbox title in FR DOM")
        for leak in FORBIDDEN_EN_LEAKS_IN_FR:
            self.assertNotIn(leak, visible, f"English boilerplate leak '{leak}' in French rendered DOM!")

        # Regression check (#314): query ?lang=fr paired with a section anchor (#translations)
        # AND hashchange on section anchors must keep French active (never reset back to English!)
        dom_anchor = self._dump_portal_dom("?lang=fr#translations")
        self._assert_portal_dom_healthy(dom_anchor, expected_lang="fr", expected_html_lang="fr-CA")
        portal_src = PORTAL_HTML.read_text(encoding="utf-8")
        self.assertIn("detectExplicitHashLang", portal_src)
        self.assertNotIn("4-Page EN PDF", portal_src)
        self.assertNotIn("4 pages FR-CA", portal_src)

    def test_08_zero_cryptic_codes_and_zero_invented_species_all_stage2(self) -> None:
        for path in (QUICK_EN_HTML, QUICK_FR_HTML, REPORT_FR_HTML, PORTAL_HTML, README_V20):
            txt = path.read_text(encoding="utf-8")
            for pat in FORBIDDEN_PROSE_PATTERNS:
                self.assertNotIn(pat, txt, f"Cryptic code leak '{pat}' in {path.name}")
            low = txt.lower()
            for sp in FORBIDDEN_SPECIES_NAMES:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(sp)}\b", low),
                    f"Hallucinated EN species '{sp}' in {path.name}",
                )
            for sp_fr in FORBIDDEN_SPECIES_NAMES_FR:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(sp_fr)}\b", low),
                    f"Hallucinated FR species '{sp_fr}' in {path.name}",
                )

    def test_09_readme_and_sha256_manifest_v20_100_percent_ok(self) -> None:
        readme = README_V20.read_text(encoding="utf-8")
        for needle in (
            DIRECTION_CREDIT_EN,
            DIRECTION_CREDIT_FR,
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            YALE_REPO_FR,
            BEINECKE_URL,
            "VOYNICH_QUICK_STORY_EN.pdf",
            "5-page illustrated PDF",
            "PDF illustré de 5 pages",
            "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
            "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
            "public_edition/index.html#lang=fr",
            "PUBLIC_RELEASE_SHA256_V20.txt",
            "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip",
            "python3 -m unittest discover -s tests -v",
        ):
            self.assertIn(needle, readme, f"Missing '{needle}' in README_BILINGUAL_PUBLIC_V20.md")

        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(SHA256_V20)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt failed:\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 12, f"Expected 12 OK SHA-256 lines in v20 manifest, got {len(ok_lines)}")

    def test_10_compact_bilingual_share_zip_integrity_size_and_offline_images(self) -> None:
        zip_mb = SHARE_ZIP_V20.stat().st_size / (1024 * 1024)
        self.assertLess(zip_mb, 85.0, f"Compact share pack must be < 85 MB, got {zip_mb:.2f} MB")

        with zipfile.ZipFile(SHARE_ZIP_V20, "r") as zf:
            self.assertIsNone(zf.testzip(), "Corrupt CRC inside VOYNICH_BILINGUAL_SHARE_PACK_V20.zip")
            names = set(zf.namelist())
            for rel in EXPECTED_ZIP_TOP_FILES_V20:
                self.assertIn(rel, names, f"Missing top file '{rel}' in compact share pack")
            for pl in EXPECTED_V19_PLATES:
                self.assertIn(f"public_edition/plates/{pl}", names)
            for pub_html in (
                "public_edition/index.html",
                "public_edition/VOYNICH_QUICK_STORY_EN.html",
                "public_edition/VOYNICH_HISTOIRE_RAPIDE_FR_CA.html",
                "public_edition/VOYNICH_RAPPORT_FINAL_FR_CA.html",
                "public_edition/VOYNICH_FINAL_HUMAN_REPORT.html",
                "public_edition/data/bilingual_content_v20.json",
            ):
                self.assertIn(pub_html, names, f"Missing '{pub_html}' in compact share pack")

            self.assertFalse(any("2002046.pdf" in n.lower() for n in names), "Raw 2002046.pdf must not be zipped")
            self.assertFalse(any(".tmp" in n for n in names), "Temp file found inside compact share pack")
            self.assertFalse(any(n.endswith(".DS_Store") for n in names), ".DS_Store found inside compact share pack")

            # Every image referenced in EVERY public_edition/*.html (static <img> + JSON payload) must resolve in zip!
            for html_path in (PORTAL_HTML, QUICK_EN_HTML, QUICK_FR_HTML, REPORT_FR_HTML):
                raw = html_path.read_text(encoding="utf-8")
                clean = _strip_scripts(raw)
                for src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', clean)):
                    arc = _resolve_zip_rel("public_edition", src)
                    self.assertIn(arc, names, f"Image '{src}' (-> '{arc}') from {html_path.name} missing in zip!")
                for rel_img in set(re.findall(r'"((?:\.\./atlas/assets|plates)/[^"]+\.(?:png|jpg))"', raw)):
                    arc = _resolve_zip_rel("public_edition", rel_img)
                    self.assertIn(arc, names, f"JSON image '{rel_img}' (-> '{arc}') from {html_path.name} missing in zip!")

    def test_11_chamber1_and_v19_english_report_strictly_untouched(self) -> None:
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(V18_SHA256)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"Chamber-1 RELEASE_SHA256_V18.txt check failed!\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 23, f"Expected 23/23 untouched Chamber-1 files, got {len(ok_lines)}")

        v19_hashes: dict[str, str] = {}
        for ln in V19_SHA256.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                digest, rel = ln.split(None, 1)
                v19_hashes[rel.strip()] = digest.strip()
        for rel in (
            "VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "VOYNICH_FINAL_HUMAN_REPORT.md",
            "public_edition/VOYNICH_FINAL_HUMAN_REPORT.html",
        ):
            actual = hashlib.sha256((REPO_ROOT / rel).read_bytes()).hexdigest()
            self.assertEqual(actual, v19_hashes[rel], f"Forbidden modification detected in {rel}!")


if __name__ == "__main__":
    unittest.main()
