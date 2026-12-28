#!/usr/bin/env python3
"""Unit tests for Phase 21 Stage 2 (`pro-publish-kit-v21`).

Verifies the complete Open-Science / GitHub / Zenodo / Cloudflare Pages turnkey
publishing kit while guaranteeing Chamber-1 (`RELEASE_SHA256_V18.txt`, 23/23 OK)
and Stage-1 (`PUBLIC_RELEASE_SHA256_V20.txt`, 12/12 OK) remain 100% untouched:

  1. All 8 root open-science/config/manifest files + builder script exist cleanly
  2. `README.md` badges, FR-CA summary, Human-Directed AI & Python 3.13 disclosure,
     Yale Beinecke MS 408 attribution, exact reproduction commands & BibTeX/CFF
  3. `CITATION.cff` strict CFF 1.2.0 metadata & attributions
  4. `.zenodo.json` valid official Zenodo deposit schema (EN + FR-CA + Yale link)
  5. `LICENSE` dual MIT + CC BY 4.0 + Yale public-domain facsimile disclaimer
  6. `.gitignore` live `git check-ignore --no-index` verification + `wrangler.jsonc` JSONC
  7. `PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md` all 4 steps + polite outreach templates
  8. `publish_kit/cloudflare_pages/og-preview.jpg` exact 1200x630 RGB JPEG < 300 KB
  9. Cloudflare Pages hard bundle audit (< 25 MiB every file, < 24 MiB every PDF,
     0 forbidden files, `_redirects`, `_headers`, `robots.txt`, `index.html`,
     `monograph-download.html`, all 5 web PDFs, all 6 atlas HTMLs & `atlas/assets/`)
 10. 100% relative `href`/`src` link resolution inside `publish_kit/cloudflare_pages/`
     and root `public_edition/index.html` untouched
 11. Live Headless Chrome `--dump-dom` verification of Cloudflare Pages portal in EN
     and `#lang=fr` (+ `monograph-download.html`) including live rendered link audit
 12. Cryptographic SHA-256 verification of `PUBLIC_RELEASE_SHA256_V21.txt`,
     `PUBLIC_RELEASE_SHA256_V20.txt` (12/12 OK), and `RELEASE_SHA256_V18.txt` (23/23 OK)
"""

from __future__ import annotations

import json
import posixpath
import re
import subprocess
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
CF_DIR = REPO_ROOT / "publish_kit" / "cloudflare_pages"

README_PATH = REPO_ROOT / "README.md"
CITATION_PATH = REPO_ROOT / "CITATION.cff"
ZENODO_PATH = REPO_ROOT / ".zenodo.json"
LICENSE_PATH = REPO_ROOT / "LICENSE"
GITIGNORE_PATH = REPO_ROOT / ".gitignore"
WRANGLER_PATH = REPO_ROOT / "wrangler.jsonc"
GUIDE_PATH = REPO_ROOT / "PUBLISHING_GUIDE_CLOUDFLARE_GITHUB_ZENODO.md"
SHA21_PATH = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V21.txt"
SHA20_PATH = REPO_ROOT / "PUBLIC_RELEASE_SHA256_V20.txt"
SHA18_PATH = REPO_ROOT / "RELEASE_SHA256_V18.txt"

CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
YALE_URL = (
    "https://beinecke.library.yale.edu/beinecke/collections/"
    "beinecke-cipher-voynich-manuscript"
)

CF_MAX_BYTES = 25 * 1024 * 1024  # 26,214,400 B
PDF_MAX_BYTES = 24 * 1024 * 1024  # 25,165,824 B
OG_MAX_BYTES = 300 * 1024        # 307,200 B

WEB_PDFS = (
    "VOYNICH_QUICK_STORY_EN.pdf",
    "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
    "VOYNICH_FINAL_HUMAN_REPORT.pdf",
    "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
    "FINAL_RESEARCH_PAPER_V18.pdf",
)

ATLAS_HTMLS = (
    "translations.html",
    "index.html",
    "current_findings.html",
    "margins.html",
    "rings.html",
    "search.html",
)


def _dump_dom(html_path: Path, suffix: str = "") -> str:
    uri = html_path.resolve().as_uri() + suffix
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


def _resolve_rel_in_cf(base_html: Path, raw_ref: str) -> Path | None:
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
        return None
    return (CF_DIR / joined).resolve()


class TestPublishKitV21(unittest.TestCase):
    def test_01_root_open_science_files_exist_and_zero_tmp_files(self) -> None:
        required = (
            REPO_ROOT / "src" / "build_publish_kit_v21.py",
            README_PATH,
            CITATION_PATH,
            ZENODO_PATH,
            LICENSE_PATH,
            GITIGNORE_PATH,
            WRANGLER_PATH,
            GUIDE_PATH,
            SHA21_PATH,
        )
        for p in required:
            self.assertTrue(p.is_file(), f"Missing Phase 21 deliverable: {p}")
            self.assertGreater(p.stat().st_size, 100, f"Deliverable unexpectedly small: {p}")
        tmp_hits = list((REPO_ROOT / "publish_kit").rglob("*.tmp*"))
        self.assertEqual(tmp_hits, [], f"Leftover temp files in publish_kit/: {tmp_hits}")

    def test_02_readme_badges_bilingual_disclosure_yale_and_commands(self) -> None:
        txt = README_PATH.read_text(encoding="utf-8")
        for needle in (
            "692+",
            "638",
            "EN",
            "FR-CA",
            "MIT",
            "CC BY 4.0",
            "Résumé en français canadien",
            "Human-Directed AI Research Experiment & Local Python Compute Disclosure",
            "Sébastien Bernard",
            "sbernard-qc@proton.me",
            "Python 3.13",
            "NumPy",
            "SciPy",
            "Pillow",
            "scikit-image",
            "NetworkX",
            "Poppler",
            "Node.js",
            "Headless Chrome",
            "Gemini Helium",
            "Gemini Neon",
            "Gemini Carbon",
            "OpenAI",
            "Astra",
            "Phases 8–10",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            "Beinecke MS 408",
            "2002046",
            YALE_URL,
            "python3 -m unittest discover -s tests -v",
            "python3 src/reading_truth_harness_v16.py --test-key <candidate.json>",
            "VOYNICH_QUICK_STORY_EN.pdf",
            "VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf",
            "VOYNICH_FINAL_HUMAN_REPORT.pdf",
            "VOYNICH_RAPPORT_FINAL_FR_CA.pdf",
            "FINAL_RESEARCH_PAPER_V18.pdf",
            "public_edition/index.html",
            "public_edition/index.html#lang=fr",
            "atlas/translations.html",
            "atlas/index.html",
            "CITATION.cff",
            "@techreport{bernard2026voynich",
            "admits **`0 / 100`** fake keys",
        ):
            self.assertIn(needle, txt, f"README.md missing required token: {needle!r}")
        self.assertNotIn("rejects **`0 / 100`** fake keys", txt, "Inverted fake-key polarity in README.md")

    def test_03_citation_cff_valid_1_2_0_schema(self) -> None:
        txt = CITATION_PATH.read_text(encoding="utf-8")
        self.assertIn("cff-version: 1.2.0", txt)
        self.assertIn('version: "1.0.0"', txt)
        self.assertIn('date-released: "2026-12-28"', txt)
        self.assertIn("license: CC-BY-4.0", txt)
        self.assertIn('family-names: "Bernard"', txt)
        self.assertIn('given-names: "Sébastien"', txt)
        for token in (
            "Human-Directed AI Research Experiment",
            "Python 3.13",
            "NumPy",
            "SciPy",
            "Pillow",
            "scikit-image",
            "NetworkX",
            "Gemini Helium",
            "Gemini Neon",
            "Gemini Carbon",
            "OpenAI",
            "Astra",
            "Beinecke MS 408",
            "2002046",
            YALE_URL,
        ):
            self.assertIn(token, txt, f"CITATION.cff missing token: {token!r}")

    def test_04_zenodo_json_valid_official_schema(self) -> None:
        data = json.loads(ZENODO_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data["upload_type"], "publication")
        self.assertEqual(data["publication_type"], "report")
        self.assertEqual(data["license"], "cc-by-4.0")
        self.assertEqual(data["language"], "eng")
        self.assertEqual(data["publication_date"], "2026-12-28")
        self.assertEqual(data["creators"][0]["name"], "Bernard, Sébastien")
        self.assertGreaterEqual(len(data["keywords"]), 6)

        rel_ids = data["related_identifiers"]
        self.assertTrue(
            any(
                r.get("identifier") == YALE_URL and r.get("relation") == "isSupplementTo"
                for r in rel_ids
            ),
            "Missing Yale Beinecke MS 408 isSupplementTo related_identifier in .zenodo.json",
        )

        desc = data["description"]
        for token in (
            "Sébastien Bernard",
            "Python 3.13",
            "Gemini Helium",
            "Gemini Neon",
            "Gemini Carbon",
            "OpenAI",
            "Astra",
            "Français canadien",
            "Beinecke MS 408",
            "2002046",
        ):
            self.assertIn(token, desc, f".zenodo.json description missing: {token!r}")

        self.assertIn("Two-Chamber", data["notes"])
        self.assertIn("638/638", data["notes"])
        self.assertIn("python3 -m unittest discover -s tests -v", data["notes"])

    def test_05_license_dual_mit_ccby4_and_yale_disclaimer(self) -> None:
        txt = LICENSE_PATH.read_text(encoding="utf-8")
        for token in (
            "MIT LICENSE",
            "Permission is hereby granted, free of charge",
            "CREATIVE COMMONS ATTRIBUTION 4.0 INTERNATIONAL (CC BY 4.0)",
            "https://creativecommons.org/licenses/by/4.0/legalcode",
            "Sébastien Bernard",
            "NO claim of copyright",
            "Beinecke MS 408",
            "2002046",
            "Beinecke Rare Book and Manuscript Library, Yale University",
            YALE_URL,
        ):
            self.assertIn(token, txt, f"LICENSE missing required legal text: {token!r}")

    def test_06_gitignore_rules_and_wrangler_jsonc(self) -> None:
        # Live git check-ignore --no-index test on every required blocked path
        blocked_samples = [
            "2002046.pdf",
            "data/scans/S001.jpg",
            "MANUSCRIPT_MONOGRAPH.pdf",
            "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip",
            "publish_kit/cloudflare_pages/index.html",
            "publish_kit/github_export/README.md",
            "output/handoff/handoff.md",
            "scripts/.publish_state.json",
            ".DS_Store",
            "__pycache__/foo.pyc",
            ".pytest_cache/v",
            "sample.tmp",
            "sample.tmp.123",
        ]
        res = subprocess.run(
            ["git", "check-ignore", "--no-index", *blocked_samples],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, f"git check-ignore failed: {res.stderr}")
        ignored = {ln.strip() for ln in res.stdout.splitlines() if ln.strip()}
        for sample in blocked_samples:
            self.assertIn(sample, ignored, f".gitignore failed to block: {sample}")

        # Valid JSONC parsing of wrangler.jsonc
        raw = WRANGLER_PATH.read_text(encoding="utf-8")
        stripped = re.sub(r"^\s*//.*$", "", raw, flags=re.M)
        cfg = json.loads(stripped)
        self.assertEqual(cfg["name"], "voynich-blind-study")
        self.assertEqual(cfg["compatibility_date"], "2026-12-28")
        self.assertEqual(cfg["pages_build_output_dir"], "publish_kit/cloudflare_pages")

    def test_07_publishing_guide_all_steps_and_outreach_templates(self) -> None:
        txt = GUIDE_PATH.read_text(encoding="utf-8")
        for token in (
            "CERN",
            "10.5281/zenodo.xxxxxxx",
            "50 GB",
            "Google Scholar",
            "git init",
            "2002046.pdf",
            "v1.0.0",
            "MANUSCRIPT_MONOGRAPH.pdf",
            "VOYNICH_BILINGUAL_SHARE_PACK_V20.zip",
            ".zenodo.json",
            "npx wrangler pages deploy publish_kit/cloudflare_pages --project-name voynich-blind-study",
            "Cloudflare Dashboard",
            "/fr",
            "shareable French-Canadian landing URL",
            "./scripts/publish_all.sh --dry-run",
            "./scripts/publish_all.sh --stage-a",
            "./scripts/publish_all.sh --stage-b",
            "./scripts/publish_all.sh --set-doi",
            "LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md",
            "Beinecke Rare Book and Manuscript Library",
            "Voynich.ninja",
            "Malta",
            "LinkedIn",
            "Substack",
            "Reddit",
            "Français canadien",
        ):
            self.assertIn(token, txt, f"Publishing guide missing required topic: {token!r}")

    def test_08_og_preview_jpg_exact_dimensions_size_and_quality(self) -> None:
        og_path = CF_DIR / "og-preview.jpg"
        self.assertTrue(og_path.is_file(), "Missing og-preview.jpg")
        sz = og_path.stat().st_size
        self.assertGreater(sz, 20_000, "og-preview.jpg suspiciously tiny")
        self.assertLess(sz, OG_MAX_BYTES, f"og-preview.jpg exceeds 300 KB ({sz:,} B)")
        with Image.open(og_path) as im:
            self.assertEqual(im.size, (1200, 630))
            self.assertEqual(im.mode, "RGB")
            arr = np.asarray(im, dtype=np.float32)
            self.assertGreater(float(arr.std()), 35.0, "og-preview.jpg contrast too flat")
            # Confirm right-half artwork triptych has rich non-uniform pixel content
            right_half = arr[:, 700:, :]
            self.assertGreater(float(right_half.std()), 40.0, "OG right-side folio triptych missing")

    def test_09_cloudflare_bundle_hard_limits_and_required_files(self) -> None:
        self.assertTrue(CF_DIR.is_dir(), "Missing publish_kit/cloudflare_pages/")
        all_files = [p for p in CF_DIR.rglob("*") if p.is_file()]
        self.assertGreater(len(all_files), 700, "Cloudflare bundle missing expected atlas/public assets")

        for fp in all_files:
            sz = fp.stat().st_size
            rel = fp.relative_to(CF_DIR).as_posix()
            self.assertLess(sz, CF_MAX_BYTES, f"Cloudflare 25 MiB limit exceeded: {rel} ({sz:,} B)")
            if fp.suffix.lower() == ".pdf":
                self.assertLess(sz, PDF_MAX_BYTES, f"PDF 24 MiB safety cap exceeded: {rel} ({sz:,} B)")
            self.assertNotEqual(fp.name, "2002046.pdf", "Raw Yale PDF forbidden in Cloudflare bundle!")
            self.assertNotEqual(fp.name, "MANUSCRIPT_MONOGRAPH.pdf", "74 MB Monograph forbidden in CF bundle!")
            self.assertNotEqual(fp.name, ".DS_Store", f".DS_Store found in CF bundle: {rel}")
            self.assertNotIn(".tmp", fp.name, f"Temp file found in CF bundle: {rel}")
            self.assertNotEqual(fp.suffix.lower(), ".zip", f"Zip file forbidden in CF bundle: {rel}")

        # Required web PDFs (+ Chamber-1 v17 preprint for /reader & /observatory nav) and atlas HTMLs
        for pdf in (*WEB_PDFS, "MANUSCRIPT_PREPRINT_V17.pdf"):
            self.assertTrue((CF_DIR / pdf).is_file(), f"Missing web PDF in CF bundle: {pdf}")
        for ah in ATLAS_HTMLS:
            self.assertTrue((CF_DIR / "atlas" / ah).is_file(), f"Missing atlas HTML in CF bundle: {ah}")
        self.assertTrue((CF_DIR / "atlas" / "assets" / "thumbs" / "S100.jpg").is_file())

        # _redirects contains all 8 required routes + monograph HTML/PDF redirects & every target resolves inside CF_DIR
        redir_txt = (CF_DIR / "_redirects").read_text(encoding="utf-8")
        for rule in (
            "/fr /public_edition/index.html#lang=fr 302",
            "/en /public_edition/index.html 302",
            "/reader /atlas/translations.html 302",
            "/observatory /atlas/index.html 302",
            "/report /VOYNICH_FINAL_HUMAN_REPORT.pdf 302",
            "/rapport /VOYNICH_RAPPORT_FINAL_FR_CA.pdf 302",
            "/story /VOYNICH_QUICK_STORY_EN.pdf 302",
            "/histoire /VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf 302",
            "/MANUSCRIPT_MONOGRAPH.pdf /monograph-download.html 302",
            "/monograph/MANUSCRIPT_MONOGRAPH.html /monograph-download.html 302",
        ):
            self.assertIn(rule, redir_txt, f"Missing _redirects rule: {rule}")

        for ln in redir_txt.splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            dest = s.split()[1].split("#", 1)[0].split("?", 1)[0].lstrip("/")
            self.assertTrue((CF_DIR / dest).is_file(), f"_redirects target missing: {dest}")

        # _headers, robots.txt, index.html, monograph-download.html
        self.assertIn("X-Content-Type-Options: nosniff", (CF_DIR / "_headers").read_text(encoding="utf-8"))
        self.assertIn("Allow: /", (CF_DIR / "robots.txt").read_text(encoding="utf-8"))

        idx_txt = (CF_DIR / "index.html").read_text(encoding="utf-8")
        for token in ('property="og:image"', 'og-preview.jpg', 'twitter:card', 'public_edition/index.html', '#lang=fr'):
            self.assertIn(token, idx_txt, f"CF root index.html missing {token!r}")

        mono_txt = (CF_DIR / "monograph-download.html").read_text(encoding="utf-8")
        for token in (
            "25 MiB",
            "25&nbsp;Mio",
            "Zenodo",
            "GitHub Releases",
            *WEB_PDFS,
            "atlas/translations.html",
            "public_edition/index.html#lang=fr",
        ):
            self.assertIn(token, mono_txt, f"monograph-download.html missing {token!r}")

    def test_10_zero_broken_relative_links_and_root_portal_untouched(self) -> None:
        # Root public_edition/index.html MUST stay untouched (still links ../MANUSCRIPT_MONOGRAPH.pdf)
        root_portal = (REPO_ROOT / "public_edition" / "index.html").read_text(encoding="utf-8")
        self.assertIn("../MANUSCRIPT_MONOGRAPH.pdf", root_portal)

        # Cloudflare copy MUST have 0 remaining ../MANUSCRIPT_MONOGRAPH.pdf and >= 4 ../monograph-download.html
        cf_portal = (CF_DIR / "public_edition" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("../MANUSCRIPT_MONOGRAPH.pdf", cf_portal)
        self.assertGreaterEqual(cf_portal.count("../monograph-download.html"), 4)

        checked_htmls = [
            CF_DIR / "index.html",
            CF_DIR / "monograph-download.html",
            *sorted((CF_DIR / "public_edition").glob("*.html")),
        ]
        for hp in checked_htmls:
            txt = hp.read_text(encoding="utf-8")
            refs = re.findall(r"""(?:href|src)=["']([^"']+)["']""", txt)
            for raw_ref in refs:
                ref = raw_ref.strip()
                if not ref or ref.startswith(("http://", "https://", "#", "mailto:", "data:", "javascript:")):
                    continue
                target = _resolve_rel_in_cf(hp, ref)
                self.assertIsNotNone(target, f"Link escapes CF bundle in {hp.name}: {ref}")
                self.assertTrue(
                    target.is_file() and str(target).startswith(str(CF_DIR.resolve())),
                    f"Broken relative link in {hp.relative_to(CF_DIR)}: {ref}",
                )

    def test_11_headless_chrome_live_cf_portal_en_fr_and_monograph_page(self) -> None:
        cf_portal_path = CF_DIR / "public_edition" / "index.html"

        for label, suffix, expected_lang in (
            ("EN", "", '<html lang="en"'),
            ("FR-CA", "#lang=fr", '<html lang="fr-CA"'),
        ):
            dom = _dump_dom(cf_portal_path, suffix)
            self.assertIn(expected_lang, dom, f"Wrong <html lang> in CF portal ({label})")
            self.assertIn('data-portal-ready="true"', dom, f"CF portal not ready ({label})")
            self.assertIn('data-render-errors="0"', dom, f"CF portal render errors ({label})")
            self.assertIn('data-ai-disclosure-ready="true"', dom, f"AI disclosure missing ({label})")
            self.assertNotIn("[object Object]", dom, f"JS rendering glitch in CF portal ({label})")
            self.assertIn('href="../monograph-download.html"', dom, f"Monograph rewrite missing in live {label} DOM")
            self.assertNotIn('href="../MANUSCRIPT_MONOGRAPH.pdf"', dom, f"Broken monograph href in live {label} DOM")

            # Verify 100% of live rendered <a href> and <img src> (outside <script>) resolve inside CF_DIR!
            dom_no_js = re.sub(r"<script\b[^>]*>.*?</script>", " ", dom, flags=re.S | re.I)
            live_refs = re.findall(r'(?:href|src)="([^"]+)"', dom_no_js)
            checked = 0
            for raw_ref in set(live_refs):
                ref = raw_ref.strip()
                if not ref or ref.startswith(("http://", "https://", "#", "mailto:", "data:", "javascript:", "file://")):
                    continue
                checked += 1
                target = _resolve_rel_in_cf(cf_portal_path, ref)
                self.assertIsNotNone(target, f"Live DOM link escapes CF_DIR ({label}): {ref}")
                self.assertTrue(
                    target.is_file(),
                    f"Live DOM broken link in CF portal ({label}): {ref}",
                )
            self.assertGreater(checked, 60, f"Unexpectedly few live DOM links audited ({label}): {checked}")

        # Also live-render monograph-download.html in Chrome
        mono_dom = _dump_dom(CF_DIR / "monograph-download.html")
        self.assertIn("MANUSCRIPT_MONOGRAPH.pdf", mono_dom)
        self.assertIn("VOYNICH_RAPPORT_FINAL_FR_CA.pdf", mono_dom)

    def test_12_sha256_manifests_v21_v20_and_chamber1_v18_ok(self) -> None:
        for manifest, expected_ok in (
            (SHA21_PATH, 17),
            (SHA20_PATH, 12),
            (SHA18_PATH, 23),
        ):
            chk = subprocess.run(
                ["shasum", "-a", "256", "-c", str(manifest)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                chk.returncode,
                0,
                f"SHA-256 verification failed for {manifest.name}:\n{chk.stdout}\n{chk.stderr}",
            )
            ok_lines = [ln for ln in chk.stdout.splitlines() if ln.strip().endswith(": OK")]
            self.assertEqual(
                len(ok_lines),
                expected_ok,
                f"{manifest.name}: expected {expected_ok} OK lines, got {len(ok_lines)}",
            )


if __name__ == "__main__":
    unittest.main()
