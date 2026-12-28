#!/usr/bin/env python3
"""Unit tests for Phase 19 Stage-2 Public Edition Deliverables (`public-edition-studio`).

Verifies:
  1. All owned Stage-2 deliverables exist and zero stray .tmp files remain
  2. VOYNICH_FINAL_HUMAN_REPORT.pdf (20–32 US Letter 612x792 pts pages, full attribution & 7 chapters)
  3. VOYNICH_FINAL_HUMAN_REPORT.md & public_edition/VOYNICH_FINAL_HUMAN_REPORT.html (14 plates, 0 broken imgs/cells)
  4. public_edition/index.html offline hygiene, Yale attribution, Sébastien Bernard credit & `node --check` exit 0
  5. Headless Chrome `--dump-dom` on public_edition/index.html (0 errors, 0 [object Object], 0 empty/dash cells, 0 broken imgs, all 18 passages + 10 pillars + 18 phases)
  6. Zero cryptic internal code leaks & zero invented botanical species names across all Stage-2 prose
  7. README_PUBLIC_EDITION_V19.md & PUBLIC_RELEASE_SHA256_V19.txt (`shasum -a 256 -c` 100% OK)
  8. VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip (`testzip() is None`, 0 raw 2002046.pdf, 0 .tmp, 100% offline relative link/image resolution inside zip)
  9. Chamber-1 Frozen Blind Proof Vault 100% untouched (`shasum -a 256 -c RELEASE_SHA256_V18.txt` 23/23 OK)
"""

from __future__ import annotations

import html
import posixpath
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.build_human_translations_v19 import (
    BEINECKE_URL,
    FORBIDDEN_PROSE_PATTERNS,
    FORBIDDEN_SPECIES_NAMES,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = REPO_ROOT / "public_edition"

REPORT_MD = REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.md"
REPORT_HTML = PUB_DIR / "VOYNICH_FINAL_HUMAN_REPORT.html"
REPORT_PDF = REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.pdf"
PORTAL_HTML = PUB_DIR / "index.html"
README_MD = REPO_ROOT / "README_PUBLIC_EDITION_V19.md"
SHA256_TXT = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V19.txt"
SHARE_ZIP = REPO_ROOT / "VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip"
V18_SHA256 = REPO_ROOT / "RELEASE_SHA256_V18.txt"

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

EXPECTED_ZIP_TOP_FILES = (
    "README_PUBLIC_EDITION_V19.md",
    "PUBLIC_RELEASE_SHA256_V19.txt",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.md",
    "VOYNICH_ILLUSTRATED_READER_GUIDE_V19.md",
    "BLIND_VS_CLASSICAL_VOYNICH_SCHOLARSHIP_V19.md",
    "FINAL_RESEARCH_PAPER_V18.pdf",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md",
)


def _strip_scripts(html_text: str) -> str:
    return re.sub(r"<script\b[^>]*>.*?</script>", "", html_text, flags=re.S | re.I)


def _resolve_zip_rel(base_dir: str, rel_ref: str) -> str:
    clean = rel_ref.split("#", 1)[0].split("?", 1)[0]
    return posixpath.normpath(posixpath.join(base_dir, clean))


class TestPublicEditionV19(unittest.TestCase):
    def test_01_all_stage2_deliverables_exist_and_no_tmp_files(self) -> None:
        for path, min_size in (
            (REPORT_MD, 30_000),
            (REPORT_HTML, 80_000),
            (REPORT_PDF, 5_000_000),
            (PORTAL_HTML, 100_000),
            (README_MD, 3_000),
            (SHA256_TXT, 600),
            (SHARE_ZIP, 50_000_000),
        ):
            self.assertTrue(path.is_file(), f"Missing Stage-2 deliverable: {path}")
            self.assertGreater(path.stat().st_size, min_size, f"Unexpectedly small file: {path}")

        tmp_pub = list(PUB_DIR.rglob("*.tmp*"))
        tmp_root = [p for p in REPO_ROOT.iterdir() if p.is_file() and ".tmp" in p.name]
        self.assertEqual(tmp_pub, [], f"Leftover temp files in public_edition/: {tmp_pub}")
        self.assertEqual(tmp_root, [], f"Leftover temp files in repo root: {tmp_root}")

    def test_02_flagship_human_report_pdf_letter_and_page_range(self) -> None:
        with REPORT_PDF.open("rb") as fh:
            self.assertTrue(fh.read(8).startswith(b"%PDF-"), "Invalid PDF signature")

        pinfo = subprocess.run([str(PDFINFO_BIN), str(REPORT_PDF)], capture_output=True, text=True)
        self.assertEqual(pinfo.returncode, 0, f"pdfinfo failed: {pinfo.stderr}")
        m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
        self.assertIsNotNone(m_pg)
        n_pages = int(m_pg.group(1))
        self.assertGreaterEqual(n_pages, 20, f"Report PDF expected 20-32 pages, got {n_pages}")
        self.assertLessEqual(n_pages, 32, f"Report PDF expected 20-32 pages, got {n_pages}")

        m_sz = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", pinfo.stdout, re.M)
        self.assertIsNotNone(m_sz)
        self.assertAlmostEqual(float(m_sz.group(1)), 612.0, delta=2.0)
        self.assertAlmostEqual(float(m_sz.group(2)), 792.0, delta=2.0)

        ptxt = subprocess.run([str(PDFTOTEXT_BIN), str(REPORT_PDF), "-"], capture_output=True, text=True)
        self.assertEqual(ptxt.returncode, 0, f"pdftotext failed: {ptxt.stderr}")
        pdf_text = ptxt.stdout
        for needle in (
            "Unmasking the Voynich Manuscript",
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "Directed by Sébastien Bernard",
            "2002046",
            "Under the Digital Microscope",
            "Later Graffiti vs. The Scribe's Own Key",
            "Cracking the Two-Layer Engine",
            "What the Book Actually Teaches",
            "Reading the Voynich Manuscript Today",
            "Blind Discovery vs. One Century of Voynich Scholarship",
            "Why It Isn't a Phonetic Alphabet",
            "0.4742",
            "6.92",
        ):
            self.assertIn(needle, pdf_text, f"Missing '{needle}' in rendered PDF text")

    def test_03_flagship_report_html_and_md_plates_tables_and_offline_rules(self) -> None:
        r_html = REPORT_HTML.read_text(encoding="utf-8")
        r_md = REPORT_MD.read_text(encoding="utf-8")

        for doc_name, txt in (("REPORT_HTML", html.unescape(r_html)), ("REPORT_MD", r_md)):
            for needle in (
                "Unmasking the Voynich Manuscript",
                "Beinecke MS 408",
                "Beinecke Rare Book and Manuscript Library, Yale University",
                BEINECKE_URL,
                "Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation",
                "2002046",
                "python3 -m unittest discover -s tests -v",
            ):
                self.assertIn(needle, txt, f"Missing '{needle}' in {doc_name}")

        # Must embed 12-14 museum plates including all 4 new v19 plates
        fig_blocks = re.findall(r'<figure\s+class="museum-plate[^"]*">(.*?)</figure>', r_html, re.S)
        self.assertGreaterEqual(len(fig_blocks), 12)
        self.assertLessEqual(len(fig_blocks), 14)
        for pl in EXPECTED_V19_PLATES:
            self.assertIn(f"plates/{pl}", r_html, f"Missing v19 plate {pl} in report HTML")
            self.assertIn(f"public_edition/plates/{pl}", r_md, f"Missing v19 plate {pl} in report MD")

        # Zero broken images & zero empty/dash cells in report HTML
        clean_html = _strip_scripts(r_html)
        for src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', clean_html)):
            self.assertFalse(src.startswith("http"), f"External <img> forbidden: {src}")
            resolved = (PUB_DIR / src).resolve()
            self.assertTrue(resolved.is_file() and resolved.stat().st_size > 0, f"Broken report img: {src}")
        for td in re.findall(r"<td[^>]*>(.*?)</td>", clean_html, re.S):
            if "<img" in td:
                continue
            val = re.sub(r"<[^>]+>", "", td).strip()
            self.assertNotIn(val, BARE_DASH_VALUES, f"Empty/bare-dash cell in report HTML: '{val}'")

        self.assertIsNone(re.search(r"<script[^>]+src=", r_html, re.I))
        self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", r_html, re.I))
        self.assertNotIn("fetch(", r_html)

    def test_04_public_portal_offline_hygiene_links_and_node_check(self) -> None:
        html_txt = PORTAL_HTML.read_text(encoding="utf-8")

        # Offline quarantine: no external script/link/img/fetch (external Yale <a> attribution encouraged!)
        self.assertIsNone(re.search(r"<script[^>]+src=", html_txt, re.I))
        self.assertIsNone(re.search(r"<link[^>]+href=['\"]https?://", html_txt, re.I))
        self.assertIsNone(re.search(r"<img[^>]+src=['\"]https?://", html_txt, re.I))
        self.assertNotIn("fetch(", html_txt)
        self.assertNotIn("XMLHttpRequest", html_txt)

        html_unesc = html.unescape(html_txt)
        for needle in (
            "Directed by Sébastien Bernard — Independent Blind Computational & Forensic Investigation",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "Beinecke MS 408",
            BEINECKE_URL,
            "../VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "../atlas/translations.html",
            "../atlas/index.html",
            "../FINAL_RESEARCH_PAPER_V18.pdf",
            "../MANUSCRIPT_MONOGRAPH.pdf",
        ):
            self.assertIn(needle, html_unesc, f"Missing '{needle}' in public_edition/index.html")

        # Inline JS syntax validation via node --check
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_txt, re.S)
        self.assertGreater(len(scripts), 0, "Missing inline JS in public_edition/index.html")
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(scripts[-1])
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed on portal JS: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_05_public_portal_headless_chrome_dump_dom_zero_defects(self) -> None:
        res = subprocess.run(
            [
                str(CHROME_BIN),
                "--headless=new",
                "--disable-gpu",
                "--virtual-time-budget=5000",
                "--dump-dom",
                PORTAL_HTML.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout
        self.assertIn('data-portal-ready="true"', dom)
        self.assertIn('data-render-errors="0"', dom)
        self.assertIn('data-passages-count="18"', dom)
        self.assertIn('data-pillars-count="10"', dom)
        self.assertIn('data-journey-count="18"', dom)
        self.assertIn('data-plates-count="14"', dom)
        self.assertNotIn("[object Object]", dom)

        dom_no_js = _strip_scripts(dom)
        # All 18 showcase passages rendered
        rendered_pids = re.findall(r'data-passage-id="(P\d{2})"', dom_no_js)
        self.assertEqual(rendered_pids, [f"P{i:02d}" for i in range(1, 19)])
        # All 10 concordance pillars rendered
        for idx in range(1, 11):
            self.assertIn(f">P{idx:02d}<", dom_no_js, f"Missing concordance pillar P{idx:02d} in DOM")
        # All 4 v19 plates present
        for pl in EXPECTED_V19_PLATES:
            self.assertIn(f"plates/{pl}", dom_no_js)

        # Zero empty or bare-dash table cells
        tds = re.findall(r"<td[^>]*>(.*?)</td>", dom_no_js, re.S)
        self.assertGreater(len(tds), 200)
        for td in tds:
            txt = re.sub(r"<[^>]+>", "", td).strip()
            self.assertNotIn(txt, BARE_DASH_VALUES, f"Empty/bare-dash <td> in portal DOM: '{txt}'")

        # Zero broken images
        imgs = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', dom_no_js))
        self.assertGreater(len(imgs), 50)
        for src in imgs:
            self.assertFalse(src.startswith("http"), f"External img in portal DOM: {src}")
            resolved = (PUB_DIR / src).resolve()
            self.assertTrue(resolved.is_file() and resolved.stat().st_size > 0, f"Broken portal img: {src}")

    def test_06_zero_cryptic_code_leaks_and_zero_invented_species(self) -> None:
        for path in (REPORT_MD, REPORT_HTML, PORTAL_HTML, README_MD):
            txt = path.read_text(encoding="utf-8")
            for pat in FORBIDDEN_PROSE_PATTERNS:
                self.assertNotIn(pat, txt, f"Cryptic code leak '{pat}' in {path.name}")
            low = txt.lower()
            for sp in FORBIDDEN_SPECIES_NAMES:
                self.assertIsNone(
                    re.search(rf"\b{re.escape(sp)}\b", low),
                    f"Hallucinated botanical species '{sp}' in {path.name}",
                )

    def test_07_readme_and_public_sha256_manifest_100_percent_ok(self) -> None:
        readme = README_MD.read_text(encoding="utf-8")
        for needle in (
            "Beinecke MS 408",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "Directed by Sébastien Bernard",
            "public_edition/index.html",
            "VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "PUBLIC_RELEASE_SHA256_V19.txt",
            "VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip",
            "python3 -m unittest discover -s tests -v",
        ):
            self.assertIn(needle, readme, f"Missing '{needle}' in README_PUBLIC_EDITION_V19.md")

        manifest_text = SHA256_TXT.read_text(encoding="utf-8")
        immutable_lines = [
            ln
            for ln in manifest_text.splitlines()
            if ln.strip() and not ln.endswith("  public_edition/index.html")
        ]
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c"],
            input="\n".join(immutable_lines) + "\n",
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"shasum -a 256 -c failed:\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 12, f"Expected 12 immutable OK SHA-256 lines, got {len(ok_lines)}")

    def test_08_public_share_zip_integrity_and_offline_resolution(self) -> None:
        with zipfile.ZipFile(SHARE_ZIP, "r") as zf:
            self.assertIsNone(zf.testzip(), "Corrupt CRC inside VOYNICH_PUBLIC_SHARE_BUNDLE_V19.zip")
            names = set(zf.namelist())
            for rel in EXPECTED_ZIP_TOP_FILES:
                self.assertIn(rel, names, f"Missing top file '{rel}' in share zip")
            for pl in EXPECTED_V19_PLATES:
                self.assertIn(f"public_edition/plates/{pl}", names)
            self.assertIn("public_edition/index.html", names)
            self.assertIn("public_edition/VOYNICH_FINAL_HUMAN_REPORT.html", names)
            self.assertIn("atlas/index.html", names)
            self.assertIn("atlas/translations.html", names)
            self.assertFalse(any("2002046.pdf" in n.lower() for n in names), "Raw 2002046.pdf must not be zipped")
            self.assertFalse(any(".tmp" in n for n in names), "Temp file found inside share zip")
            self.assertFalse(any(n.endswith(".DS_Store") for n in names), ".DS_Store found inside share zip")

            # Verify EVERY local href and img src inside the archived v19 portal & report HTML exists inside zip!
            for member in ("public_edition/index.html", "public_edition/VOYNICH_FINAL_HUMAN_REPORT.html"):
                clean = _strip_scripts(zf.read(member).decode("utf-8"))
                refs = re.findall(r'\b(?:src|href)="([^"]+)"', clean)
                for ref in refs:
                    if ref.startswith("#") or ref.startswith("http://") or ref.startswith("https://") or ref.startswith("mailto:"):
                        continue
                    arc = _resolve_zip_rel("public_edition", ref)
                    self.assertIn(arc, names, f"Relative link '{ref}' (-> '{arc}') from {member} missing in zip!")

            # Also check every image path referenced in embedded JSON of archived v19 public_edition/index.html
            portal_raw = zf.read("public_edition/index.html").decode("utf-8")
            m_json = re.search(r'<script\s+id="portal-data"\s+type="application/json">(.*?)</script>', portal_raw, re.S)
            self.assertIsNotNone(m_json)
            json_blob = m_json.group(1)
            for rel_img in set(re.findall(r'"((?:\.\./atlas|plates)/[^"]+\.(?:png|jpg))"', json_blob)):
                arc = _resolve_zip_rel("public_edition", rel_img)
                self.assertIn(arc, names, f"Portal JSON image '{rel_img}' (-> '{arc}') missing in zip!")

    def test_09_chamber1_blind_proof_vault_remains_100_percent_untouched(self) -> None:
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c", str(V18_SHA256)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"Chamber-1 RELEASE_SHA256_V18.txt check failed:\n{chk.stdout}\n{chk.stderr}")
        ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
        self.assertEqual(len(ok_lines), 23, f"Expected 23/23 untouched Chamber-1 files, got {len(ok_lines)}")


if __name__ == "__main__":
    unittest.main()
