#!/usr/bin/env python3
"""Unit tests for Phase 22 Stage 2 (`launch-automator-v22`).

Verifies:
  1. Zero family/daughter/teen/adolescent leaks across ALL 4 PDFs (`pdftotext`),
     all public HTMLs/MDs, `README.md`, `.zenodo.json`, `CITATION.cff`,
     `PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md`, and `LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`.
  2. User Addendum #335 signed Author's Note / Mot de l'auteur signature lines across
     all 4 EN/FR PDFs, `README.md`, `LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`, and
     live EN / `#lang=fr` portal DOM.
  3. Live Headless Chrome `--dump-dom` on `http://127.0.0.1:8765/public_edition/index.html`,
     `#lang=fr`, and `http://127.0.0.1:8765/publish_kit/cloudflare_pages/public_edition/index.html`
     verifying `#contact-archive`, `Contact & Archive`/`Contact et archives` nav pill,
     `mailto:sbernard-qc@proton.me`, `0` occurrences of `giscus`/`giscus_config.json`,
     `0` render errors, and sticky French preserved.
  4. `LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md` completeness (all 7 sections, Yale Beinecke
     MS 408 attribution, Sébastien Bernard + Python 3.13 + Gemini Helium/Neon/Carbon + OpenAI
     Astra, `7.14`-bit barrier, `0/100` anti-pareidolia harness, zero hype phrases).
  5. `scripts/publish_all.sh` executable + `scripts/publish_release_v22.py` stdlib-only.
  6. `./scripts/publish_all.sh --dry-run --skip-tests` exits `0`, spotless `publish_kit/github_export/`
     (`0` forbidden files, max `< 35 MiB`, single-commit `main`), and valid Cloudflare bundle.
  7. `--releases-base-url` and `--zenodo-doi` CLI end-to-end verification with clean default restore.
  8. Invalid `--set-doi bad-doi` fails nonzero in both `publish_all.sh` and `build_publish_kit_v21.py`.
  9. `.gitignore` blocks `output/handoff/`, `publish_kit/`, and `scripts/.publish_state.json`.
 10. `PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md` automation docs + `PUBLIC_RELEASE_SHA256_V21.txt`,
     `V20`, and frozen Chamber-1 `V18` (`23/23 OK`).
"""

from __future__ import annotations

import ast
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = REPO_ROOT / "public_edition"
CF_DIR = REPO_ROOT / "publish_kit" / "cloudflare_pages"
EXPORT_DIR = REPO_ROOT / "publish_kit" / "github_export"

BUILD_KIT_SCRIPT = REPO_ROOT / "src" / "build_publish_kit_v21.py"
PUBLISH_PY = REPO_ROOT / "scripts" / "publish_release_v22.py"
PUBLISH_SH = REPO_ROOT / "scripts" / "publish_all.sh"

LAUNCH_KIT_MD = REPO_ROOT / "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md"
GUIDE_MD = REPO_ROOT / "PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md"
README_MD = REPO_ROOT / "README.md"
CITATION_CFF = REPO_ROOT / "CITATION.cff"
ZENODO_JSON = REPO_ROOT / ".zenodo.json"
CONTACT_EMAIL = "sbernard-qc@proton.me"
LINKEDIN_URL = "https://www.linkedin.com/in/s%C3%A9bastien-bernard-a739a730/"

SHA18 = REPO_ROOT / "RELEASE_SHA256_V18.txt"
SHA20 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
SHA21 = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V21.txt"

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PDFTOTEXT_BIN = Path("/opt/homebrew/bin/pdftotext")

YALE_URL = (
    "https://beinecke.library.yale.edu/beinecke/collections/"
    "beinecke-cipher-voynich-manuscript"
)

EN_AUTHOR_CLOSING = "This is an exploration, not a declaration of discovery."
FR_AUTHOR_CLOSING = "Ce travail est une exploration, et non une déclaration de découverte."

FORBIDDEN_TONE_RE = re.compile(
    r"(?:daughter|ma fille|votre fille|\bteen\b|teenager|adolescen|young[- ]adult|jeune adulte)",
    re.IGNORECASE,
)

FORBIDDEN_HYPE_PHRASES = (
    "100% translated",
    "fully decoded",
    "completely decoded",
    "solved the voynich manuscript",
    "cracked the voynich code",
)

GITHUB_MAX_FILE_BYTES = 35 * 1024 * 1024
CF_MAX_FILE_BYTES = 25 * 1024 * 1024


FORBIDDEN_INTERNAL_SETUP_RE = re.compile(
    r"(?:giscus_config\.json|repo_id|category_id|enabled:\s*true|"
    r"READY AT PUBLICATION|ZERO-COST COMMUNITY|pre-wired|précâblé|"
    r"\bTODO\b|\bPLACEHOLDER\b|\bFIXME\b|Activate Upon Public|"
    r"MODULE COMMUNAUTAIRE SANS FRAIS|PRÊT À LA PUBLICATION)",
    re.IGNORECASE,
)


def _visible_dom_text(dom_html: str) -> str:
    txt = re.sub(r"<script\b[^>]*>.*?</script>", " ", dom_html, flags=re.S | re.I)
    txt = re.sub(r"<style\b[^>]*>.*?</style>", " ", txt, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", txt)
    return _norm_ws(txt)


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _pdf_text(pdf_path: Path) -> str:
    res = subprocess.run(
        [str(PDFTOTEXT_BIN), str(pdf_path), "-"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0, f"pdftotext failed on {pdf_path}: {res.stderr}"
    return _norm_ws(res.stdout)


def _dump_dom_url(url: str) -> str:
    res = subprocess.run(
        [
            str(CHROME_BIN),
            "--headless=new",
            "--disable-gpu",
            "--virtual-time-budget=5000",
            "--dump-dom",
            url,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0, f"Chrome --dump-dom failed for {url}: {res.stderr}"
    return res.stdout


def _http_get_text(url: str) -> tuple[int, str]:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return getattr(resp, "status", 200), resp.read().decode("utf-8")


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return


class _LocalHttpOrigin:
    """Use live http://127.0.0.1:8765 when available; otherwise spawn ephemeral local HTTP server."""

    def __init__(self) -> None:
        self.base_url = "http://127.0.0.1:8765"
        self._server: http.server.ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> str:
        try:
            code, _ = _http_get_text(f"{self.base_url}/public_edition/index.html")
            if code == 200:
                return self.base_url
        except (urllib.error.URLError, OSError):
            pass

        handler = functools.partial(_QuietHandler, directory=str(REPO_ROOT))
        self._server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.base_url = f"http://127.0.0.1:{port}"
        return self.base_url

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()


class TestPublishAutomationV22(unittest.TestCase):
    def test_01_zero_family_or_teen_tone_leaks_across_all_chamber2_docs_and_pdfs(self) -> None:
        pdf_targets = (
            REPO_ROOT / "VOYNICH_QUICK_STORY_EN.pdf",
            REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
            REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.pdf",
            REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
        )
        for pdf in pdf_targets:
            txt = _pdf_text(pdf)
            hits = FORBIDDEN_TONE_RE.findall(txt)
            self.assertEqual(hits, [], f"Forbidden tone leak in {pdf.name}: {hits}")

        text_targets = [
            README_MD,
            CITATION_CFF,
            ZENODO_JSON,
            GUIDE_MD,
            LAUNCH_KIT_MD,
            REPO_ROOT / "README_PUBLIC_EDITION_V19.md",
            REPO_ROOT / "README_BILINGUAL_PUBLIC_V20.md",
            REPO_ROOT / "VOYNICH_QUICK_STORY_EN.md",
            REPO_ROOT / "VOYNICH_HISTOIRE_RAPIDE_FR_CA.md",
            REPO_ROOT / "VOYNICH_FINAL_HUMAN_REPORT.md",
            REPO_ROOT / "VOYNICH_RAPPORT_FINAL_FR_CA.md",
            *sorted(PUB_DIR.glob("*.html")),
            CF_DIR / "index.html",
            CF_DIR / "monograph-download.html",
            CF_DIR / "public_edition" / "index.html",
        ]
        for path in text_targets:
            self.assertTrue(path.is_file(), f"Missing target file: {path}")
            txt = path.read_text(encoding="utf-8")
            hits = FORBIDDEN_TONE_RE.findall(txt)
            self.assertEqual(hits, [], f"Forbidden tone leak in {path.relative_to(REPO_ROOT)}: {hits}")

    def test_02_signed_author_note_present_across_pdfs_readme_launch_kit_and_portal(self) -> None:
        for pdf_name in ("VOYNICH_QUICK_STORY_EN.pdf", "VOYNICH_FINAL_HUMAN_REPORT.pdf"):
            txt = _pdf_text(REPO_ROOT / pdf_name)
            self.assertIn(EN_AUTHOR_CLOSING, txt, f"Missing EN Author's Note closing in {pdf_name}")
            self.assertIn("Sébastien Bernard", txt)

        for pdf_name in ("VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf", "VOYNICH_RAPPORT_FINAL_FR_CA.pdf"):
            txt = _pdf_text(REPO_ROOT / pdf_name)
            self.assertIn(FR_AUTHOR_CLOSING, txt, f"Missing FR-CA Mot de l'auteur closing in {pdf_name}")
            self.assertIn("Sébastien Bernard", txt)

        readme_txt = README_MD.read_text(encoding="utf-8")
        self.assertIn("A Note from the Author", readme_txt)
        self.assertIn(EN_AUTHOR_CLOSING, readme_txt)
        self.assertIn(FR_AUTHOR_CLOSING, readme_txt)

        lk_txt = LAUNCH_KIT_MD.read_text(encoding="utf-8")
        self.assertIn(EN_AUTHOR_CLOSING, lk_txt)
        self.assertIn(FR_AUTHOR_CLOSING, lk_txt)

        with _LocalHttpOrigin() as base:
            dom_en = _dump_dom_url(f"{base}/public_edition/index.html")
            self.assertIn('id="author-note"', dom_en)
            self.assertIn('data-author-note-ready="true"', dom_en)
            self.assertIn(EN_AUTHOR_CLOSING, dom_en)

            dom_fr = _dump_dom_url(f"{base}/public_edition/index.html#lang=fr")
            self.assertIn('<html lang="fr-CA">', dom_fr)
            self.assertIn('data-author-note-ready="true"', dom_fr)
            self.assertIn(FR_AUTHOR_CLOSING, dom_fr)

    def test_03_live_headless_chrome_http_portal_and_cf_bundle_contact_archive(self) -> None:
        # Option 1: zero Giscus config files and zero 'giscus' strings in portal HTMLs
        self.assertFalse((PUB_DIR / "giscus_config.json").exists(), "Legacy public_edition/giscus_config.json must be removed")
        self.assertFalse((CF_DIR / "public_edition" / "giscus_config.json").exists(), "CF bundle must not contain giscus_config.json")
        for portal_fp in (PUB_DIR / "index.html", CF_DIR / "public_edition" / "index.html"):
            raw_html = portal_fp.read_text(encoding="utf-8").lower()
            self.assertNotIn("giscus", raw_html, f"Forbidden 'giscus' reference in {portal_fp.relative_to(REPO_ROOT)}")
            self.assertNotIn("giscus_config.json", raw_html, f"Forbidden giscus_config.json ref in {portal_fp.relative_to(REPO_ROOT)}")

        with _LocalHttpOrigin() as base:
            checks = (
                (f"{base}/public_edition/index.html", '<html lang="en"', "Contact &amp; Archive", "LinkedIn Profile"),
                (f"{base}/public_edition/index.html#lang=fr", '<html lang="fr-CA"', "Contact et archives", "Profil LinkedIn"),
                (f"{base}/publish_kit/cloudflare_pages/public_edition/index.html", '<html lang="en"', "Contact &amp; Archive", "LinkedIn Profile"),
                (f"{base}/publish_kit/cloudflare_pages/public_edition/index.html#lang=fr", '<html lang="fr-CA"', "Contact et archives", "Profil LinkedIn"),
            )
            for url, expected_html_lang, expected_nav_label, expected_linkedin_label in checks:
                dom = _dump_dom_url(url)
                self.assertIn(expected_html_lang, dom, f"Wrong language attribute for {url}")
                self.assertIn('data-portal-ready="true"', dom, f"Portal not ready for {url}")
                self.assertIn('data-render-errors="0"', dom, f"Render errors for {url}")
                self.assertIn('data-contact-archive-ready="true"', dom, f"Contact archive not ready for {url}")
                self.assertIn('id="contact-archive"', dom, f"Missing #contact-archive for {url}")
                self.assertIn(f">{expected_nav_label}<", dom, f"Missing {expected_nav_label} nav pill for {url}")
                self.assertIn(f'href="mailto:{CONTACT_EMAIL}"', dom, f"Missing mailto Proton email link in {url}")
                self.assertIn('href="https://github.com/seb-bernard-dev/voynich-blind-study"', dom, f"Missing GitHub repo link in {url}")
                self.assertIn('href="../atlas/translations.html#recipe=CR238&amp;cand=1"', dom, f"Missing Key-Tester link in {url}")
                self.assertIn('href="https://zenodo.org/"', dom, f"Missing Zenodo archive link in {url}")
                self.assertIn(
                    f'href="{LINKEDIN_URL}" target="_blank" rel="noopener">{expected_linkedin_label}</a>',
                    dom,
                    f"Missing LinkedIn profile button in {url}",
                )
                self.assertNotIn("giscus", dom.lower(), f"Forbidden 'giscus' in rendered DOM for {url}")
                self.assertNotIn("[object Object]", dom, f"JS glitch in {url}")

            # Verify sticky French when jumping directly to #contact-archive&lang=fr
            dom_sticky = _dump_dom_url(
                f"{base}/publish_kit/cloudflare_pages/public_edition/index.html#contact-archive&lang=fr"
            )
            self.assertIn('<html lang="fr-CA">', dom_sticky)
            self.assertIn('data-lang="fr"', dom_sticky)
            self.assertIn('data-render-errors="0"', dom_sticky)
            self.assertIn(">Contact et archives<", dom_sticky)
            self.assertIn(f'href="mailto:{CONTACT_EMAIL}"', dom_sticky)
            self.assertIn(
                f'href="{LINKEDIN_URL}" target="_blank" rel="noopener">Profil LinkedIn</a>',
                dom_sticky,
            )

    def test_04_launch_kit_all_seven_sections_honesty_yale_and_ai_disclosure(self) -> None:
        self.assertTrue(LAUNCH_KIT_MD.is_file(), "Missing LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md")
        txt = LAUNCH_KIT_MD.read_text(encoding="utf-8")
        low = txt.lower()

        for section_heading in (
            "## 1. 1-Page Media / Press Note (`English`)",
            "## 2. Note de presse 1 page (`Français canadien — fr-CA`)",
            "## 3. `Show HN` Post (Hacker News)",
            "## 4. `Voynich.ninja` Specialist Forum Post",
            "## 5. Reddit Community Posts",
            "## 6. LinkedIn / X / Bluesky Launch Threads (`EN` & `FR-CA`)",
            "## 7. Exact Launch-Day Posting Checklist",
        ):
            self.assertIn(section_heading, txt, f"Launch Kit missing section: {section_heading}")

        for required_token in (
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "Beinecke MS 408",
            "2002046",
            YALE_URL,
            "Sébastien Bernard",
            CONTACT_EMAIL,
            LINKEDIN_URL,
            "Python 3.13",
            "Gemini Helium",
            "Gemini Neon",
            "Gemini Carbon",
            "OpenAI",
            "Astra",
            "7.14",
            "7,14",
            "0/100",
            "ROC AUC = 0.999",
            "Gate 5",
            "Show HN:",
            "/reader",
            "Voynich.ninja",
            "f.66r",
            "Q0 = Q1",
            "--test-key",
            "r/voynich",
            "r/MachineLearning",
            "r/artificial",
            "r/Quebec",
            "og-preview.jpg",
            "«",
            "»",
            EN_AUTHOR_CLOSING,
            FR_AUTHOR_CLOSING,
        ):
            self.assertIn(required_token, txt, f"Launch Kit missing required token: {required_token!r}")

        for hype in FORBIDDEN_HYPE_PHRASES:
            self.assertNotIn(hype, low, f"Forbidden hype phrase found in Launch Kit: {hype!r}")
        self.assertNotIn("[insert email]", low, "Placeholder [insert email] leaked in Launch Kit")
        self.assertNotIn("giscus", low, "Deprecated Giscus mention leaked in Launch Kit")

        # Verify Proton email & LinkedIn URL appear in both EN (Section 1) and FR-CA (Section 2) Press Notes
        sec1 = txt.split("## 1. 1-Page Media / Press Note", 1)[1].split("## 2.", 1)[0]
        self.assertIn(CONTACT_EMAIL, sec1, "Missing Proton email in EN Press Note (Section 1)")
        self.assertIn(LINKEDIN_URL, sec1, "Missing LinkedIn URL in EN Press Note (Section 1)")
        sec2 = txt.split("## 2. Note de presse", 1)[1].split("## 3.", 1)[0]
        self.assertIn(CONTACT_EMAIL, sec2, "Missing Proton email in FR-CA Press Note (Section 2)")
        self.assertIn(LINKEDIN_URL, sec2, "Missing LinkedIn URL in FR-CA Press Note (Section 2)")
        self.assertNotIn('"', sec2, "Straight ASCII double quote leaked into FR-CA Section 2 press note")
        sec5c = txt.split("### 5C. `r/Quebec`", 1)[1].split("## 6.", 1)[0]
        self.assertNotIn('"', sec5c, "Straight ASCII double quote leaked into FR-CA r/Quebec post")

        # Also verify Proton email & LinkedIn URL in README.md with zero [insert email] placeholders
        readme_txt = README_MD.read_text(encoding="utf-8")
        self.assertIn(CONTACT_EMAIL, readme_txt, "Missing Proton email in README.md")
        self.assertIn(LINKEDIN_URL, readme_txt, "Missing LinkedIn URL in README.md")
        self.assertNotIn("[insert email]", readme_txt.lower())

    def test_05_publish_all_script_executable_and_stdlib_only(self) -> None:
        self.assertTrue(PUBLISH_SH.is_file(), "Missing scripts/publish_all.sh")
        self.assertTrue(os.access(PUBLISH_SH, os.X_OK), "scripts/publish_all.sh must be executable (+x)")
        sh_txt = PUBLISH_SH.read_text(encoding="utf-8")
        self.assertTrue(sh_txt.startswith("#!/usr/bin/env bash"))
        self.assertIn("publish_release_v22.py", sh_txt)

        self.assertTrue(PUBLISH_PY.is_file(), "Missing scripts/publish_release_v22.py")
        tree = ast.parse(PUBLISH_PY.read_text(encoding="utf-8"))
        stdlib_names = set(sys.stdlib_module_names) | {"__future__"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".", 1)[0]
                    self.assertIn(top, stdlib_names, f"Non-stdlib import in publish_release_v22.py: {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".", 1)[0]
                self.assertIn(top, stdlib_names, f"Non-stdlib import in publish_release_v22.py: {node.module}")

    def test_06_dry_run_builds_spotless_github_export_and_single_commit_main(self) -> None:
        res = subprocess.run(
            [str(PUBLISH_SH), "--dry-run", "--skip-tests"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertEqual(res.returncode, 0, f"publish_all.sh --dry-run failed:\n{res.stdout}\n{res.stderr}")
        self.assertIn("DRY-RUN SUMMARY", res.stdout)

        # Audit publish_kit/github_export/ independently
        self.assertTrue(EXPORT_DIR.is_dir(), "Missing publish_kit/github_export/")
        self.assertTrue((EXPORT_DIR / ".git").is_dir(), "Missing .git inside publish_kit/github_export/")

        file_count = 0
        max_bytes = 0
        for root, dirs, files in os.walk(EXPORT_DIR):
            if ".git" in dirs:
                dirs.remove(".git")
            root_path = Path(root)
            for d in dirs:
                rel_d = (root_path / d).relative_to(EXPORT_DIR).as_posix()
                self.assertNotIn("__pycache__", rel_d)
                self.assertNotEqual(rel_d, "data/scans")
                self.assertNotEqual(d, "MANUSCRIPT_FINAL_RELEASE_V18")
                self.assertNotEqual(d, "publish_kit")
            for fn in files:
                fp = root_path / fn
                rel = fp.relative_to(EXPORT_DIR).as_posix()
                sz = fp.stat().st_size
                file_count += 1
                max_bytes = max(max_bytes, sz)
                self.assertNotEqual(fn, "2002046.pdf")
                self.assertNotEqual(fn, "MANUSCRIPT_MONOGRAPH.pdf")
                self.assertNotEqual(fn, ".DS_Store")
                self.assertNotEqual(fn, ".publish_state.json")
                self.assertNotIn(".tmp", fn)
                self.assertFalse(fn.endswith(".zip"), f"Forbidden zip in github_export: {rel}")
                self.assertLess(sz, GITHUB_MAX_FILE_BYTES, f"File >= 35 MiB in github_export: {rel}")

        self.assertGreater(file_count, 500)
        self.assertLess(max_bytes, GITHUB_MAX_FILE_BYTES)
        self.assertTrue(os.access(EXPORT_DIR / "scripts" / "publish_all.sh", os.X_OK))

        # Verify single commit on branch `main`
        branch = subprocess.run(
            ["git", "-C", str(EXPORT_DIR), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        commit_count = int(
            subprocess.run(
                ["git", "-C", str(EXPORT_DIR), "rev-list", "--count", "HEAD"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        )
        author = subprocess.run(
            ["git", "-C", str(EXPORT_DIR), "log", "-1", "--format=%an"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", str(EXPORT_DIR), "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        self.assertEqual(branch, "main")
        self.assertEqual(commit_count, 1)
        self.assertEqual(author, "Sébastien Bernard")
        self.assertEqual(status, "")

        # Verify Cloudflare bundle also stays < 25 MiB with zero giscus_config.json
        self.assertFalse((CF_DIR / "public_edition" / "giscus_config.json").exists())
        for fp in CF_DIR.rglob("*"):
            if fp.is_file():
                self.assertLess(fp.stat().st_size, CF_MAX_FILE_BYTES)

    def test_07_releases_base_url_and_zenodo_doi_rewrite_then_clean_default_restore(self) -> None:
        base_rel_url = "https://github.com/seb-bernard-dev/voynich-blind-study/releases/download/v1.0.0/"
        test_doi = "10.5281/zenodo.99999999"

        orig_root_portal = (PUB_DIR / "index.html").read_bytes()
        try:
            res = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(BUILD_KIT_SCRIPT),
                    "--releases-base-url",
                    base_rel_url,
                    "--zenodo-doi",
                    test_doi,
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(res.returncode, 0, f"Flagged build failed:\n{res.stdout}\n{res.stderr}")

            # 1. Portal inside CF bundle offloads heavy 21 MiB reports, keeps 6 MiB Quick Stories local!
            cf_portal = (CF_DIR / "public_edition" / "index.html").read_text(encoding="utf-8")
            self.assertIn(f"{base_rel_url}VOYNICH_FINAL_HUMAN_REPORT.pdf", cf_portal)
            self.assertIn(f"{base_rel_url}VOYNICH_RAPPORT_FINAL_FR_CA.pdf", cf_portal)
            self.assertNotIn("../VOYNICH_FINAL_HUMAN_REPORT.pdf", cf_portal)
            self.assertNotIn("../VOYNICH_RAPPORT_FINAL_FR_CA.pdf", cf_portal)
            self.assertIn("../VOYNICH_QUICK_STORY_EN.pdf", cf_portal)
            self.assertIn("../VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf", cf_portal)
            self.assertIn("../atlas/translations.html", cf_portal)

            # 2. monograph-download.html offloads Monograph, Offline Zip & both heavy reports + shows DOI!
            mono_html = (CF_DIR / "monograph-download.html").read_text(encoding="utf-8")
            self.assertIn(f"{base_rel_url}MANUSCRIPT_MONOGRAPH.pdf", mono_html)
            self.assertIn(f"{base_rel_url}VOYNICH_BILINGUAL_SHARE_PACK_V20.zip", mono_html)
            self.assertIn(f"{base_rel_url}VOYNICH_FINAL_HUMAN_REPORT.pdf", mono_html)
            self.assertIn(f"{base_rel_url}VOYNICH_RAPPORT_FINAL_FR_CA.pdf", mono_html)
            self.assertIn(f"https://doi.org/{test_doi}", mono_html)

            # 3. DOI stamped into README.md & CITATION.cff (without creating any giscus_config.json!)
            self.assertIn(f"https://doi.org/{test_doi}", README_MD.read_text(encoding="utf-8"))
            self.assertIn(f'doi: "{test_doi}"', CITATION_CFF.read_text(encoding="utf-8"))
            self.assertFalse((PUB_DIR / "giscus_config.json").exists())
            self.assertFalse((CF_DIR / "public_edition" / "giscus_config.json").exists())

            # 4. Root public_edition/index.html NEVER modified!
            self.assertEqual((PUB_DIR / "index.html").read_bytes(), orig_root_portal)
        finally:
            restore = subprocess.run(
                [sys.executable, "-B", str(BUILD_KIT_SCRIPT)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=120,
            )
            self.assertEqual(restore.returncode, 0, f"Default restore failed:\n{restore.stdout}\n{restore.stderr}")

        # Verify restored default local links inside CF bundle
        restored_portal = (CF_DIR / "public_edition" / "index.html").read_text(encoding="utf-8")
        self.assertIn("../VOYNICH_FINAL_HUMAN_REPORT.pdf", restored_portal)
        self.assertIn("../VOYNICH_RAPPORT_FINAL_FR_CA.pdf", restored_portal)

    def test_08_invalid_zenodo_doi_rejected_nonzero_by_both_cli_tools(self) -> None:
        before_readme = README_MD.read_bytes()
        before_cff = CITATION_CFF.read_bytes()

        for bad_doi in ("bad-doi", "10.5281/zenodo.abc", "https://doi.org/10.5281/zenodo.12345"):
            r1 = subprocess.run(
                [str(PUBLISH_SH), "--set-doi", bad_doi],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(r1.returncode, 0, f"publish_all.sh accepted invalid DOI: {bad_doi}")

            r2 = subprocess.run(
                [sys.executable, "-B", str(BUILD_KIT_SCRIPT), "--zenodo-doi", bad_doi],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(r2.returncode, 0, f"build_publish_kit_v21.py accepted invalid DOI: {bad_doi}")

        self.assertEqual(README_MD.read_bytes(), before_readme)
        self.assertEqual(CITATION_CFF.read_bytes(), before_cff)

    def test_09_gitignore_blocks_handoff_publish_kit_and_state_json(self) -> None:
        samples = [
            "output/handoff/test.md",
            "publish_kit/github_export/README.md",
            "publish_kit/cloudflare_pages/index.html",
            "scripts/.publish_state.json",
            "2002046.pdf",
            "data/scans/S001.jpg",
            "MANUSCRIPT_MONOGRAPH.pdf",
            "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip",
        ]
        res = subprocess.run(
            ["git", "check-ignore", "--no-index", *samples],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, f"git check-ignore failed: {res.stderr}")
        ignored = {ln.strip() for ln in res.stdout.splitlines() if ln.strip()}
        for s in samples:
            self.assertIn(s, ignored, f".gitignore failed to ignore {s}")

    def test_10_publishing_guide_automation_docs_and_all_sha256_manifests_ok(self) -> None:
        guide = GUIDE_MD.read_text(encoding="utf-8")
        for token in (
            "./scripts/publish_all.sh --dry-run",
            "./scripts/publish_all.sh --stage-a",
            "./scripts/publish_all.sh --stage-b",
            "./scripts/publish_all.sh --set-doi",
            "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md",
            "shareable French-Canadian landing URL",
        ):
            self.assertIn(token, guide, f"Publishing guide missing {token!r}")

        v21_txt = SHA21.read_text(encoding="utf-8")
        for entry in (
            "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md",
            "scripts/publish_release_v22.py",
            "scripts/publish_all.sh",
            "publish_kit/cloudflare_pages/public_edition/index.html",
        ):
            self.assertIn(entry, v21_txt, f"PUBLIC_RELEASE_SHA256_V21.txt missing {entry}")
        self.assertNotIn("giscus_config.json", v21_txt)

        for manifest, expected_ok in ((SHA18, 23), (SHA20, 12), (SHA21, 17)):
            chk = subprocess.run(
                ["shasum", "-a", "256", "-c", str(manifest)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(chk.returncode, 0, f"{manifest.name} failed:\n{chk.stdout}\n{chk.stderr}")
            ok_count = sum(1 for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK"))
            self.assertEqual(ok_count, expected_ok)

    def test_11_zero_internal_dev_setup_notes_in_rendered_portal_dom(self) -> None:
        with _LocalHttpOrigin() as base:
            targets = (
                (f"{base}/public_edition/index.html", "READ-ONLY MUSEUM EXHIBIT · OPEN SCIENCE"),
                (f"{base}/public_edition/index.html#lang=fr", "EXPOSITION EN LECTURE SEULE · SCIENCE OUVERTE"),
                (
                    f"{base}/publish_kit/cloudflare_pages/public_edition/index.html",
                    "READ-ONLY MUSEUM EXHIBIT · OPEN SCIENCE",
                ),
                (
                    f"{base}/publish_kit/cloudflare_pages/public_edition/index.html#lang=fr",
                    "EXPOSITION EN LECTURE SEULE · SCIENCE OUVERTE",
                ),
            )
            for url, expected_badge in targets:
                dom = _dump_dom_url(url)
                visible = _visible_dom_text(dom)
                hits = FORBIDDEN_INTERNAL_SETUP_RE.findall(visible)
                self.assertEqual(
                    hits,
                    [],
                    f"Internal developer setup text leaked into visible rendered DOM for {url}: {hits}",
                )
                self.assertIn(expected_badge, visible, f"Missing clean reader-facing badge in {url}")

    def test_12_zero_awkward_human_report_labels_in_public_surfaces(self) -> None:
        forbidden = (
            "Full Human Report",
            "Flagship Illustrated Human Report",
            "Flagship Human Report",
        )
        targets = (
            PUB_DIR / "index.html",
            README_MD,
            CF_DIR / "monograph-download.html",
        )
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            for phrase in forbidden:
                self.assertNotIn(phrase, txt, f"Found {phrase!r} in {path}")


if __name__ == "__main__":
    unittest.main()
