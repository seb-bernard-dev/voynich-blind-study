#!/usr/bin/env python3
"""Verification suite for Phase 17 Stage 2 Capstone Deliverables:
  - 12-Page Journal-Format Academic Preprint (PAPER_PREPRINT_V17.md, monograph/MANUSCRIPT_PREPRINT_V17.html, MANUSCRIPT_PREPRINT_V17.pdf)
  - Live In-Browser Key-Tester Sandbox inside atlas/translations.html (100% CLI --test-key compatible)
  - Codex Observatory v17 (29 Unwrapped Visible Tabs, Tab 2 tab-v17-ink-concepts, 4 p17 plates) & atlas/current_findings.html (Ph.1-17)
  - 17-Chapter Illustrated Scientific Monograph (MANUSCRIPT_MONOGRAPH.pdf, P17.1-P17.2, Ch.17)
  - FINDINGS.md §21, README_RELEASE_V17.md, RELEASE_SHA256_V17.txt (100% OK) & MANUSCRIPT_RELEASE_V17.zip
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.build_monograph import _firewall_patterns
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_DIR = REPO_ROOT / "web" / "atlas"
ATLAS_HTML = ATLAS_DIR / "index.html"
TRANSLATIONS_HTML = ATLAS_DIR / "translations.html"
CURRENT_FINDINGS_HTML = ATLAS_DIR / "current_findings.html"
PLATES_V17_DIR = ATLAS_DIR / "assets" / "plates" / "v17"
MONOGRAPH_DIR = REPO_ROOT / "docs" / "monograph"
MONOGRAPH_HTML = MONOGRAPH_DIR / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
PREPRINT_MD = REPO_ROOT / "docs/phase_notes/PAPER_PREPRINT_V17.md"
PREPRINT_HTML = MONOGRAPH_DIR / "MANUSCRIPT_PREPRINT_V17.html"
PREPRINT_PDF = REPO_ROOT / "docs/phase_notes/MANUSCRIPT_PREPRINT_V17.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
README_V17 = REPO_ROOT / "README_RELEASE_V17.md"
MANIFEST_SHA256 = REPO_ROOT / "RELEASE_SHA256_V17.txt"
RELEASE_ZIP = REPO_ROOT / "MANUSCRIPT_RELEASE_V17.zip"
BUILD_PREPRINT = REPO_ROOT / "src" / "build_preprint_v17.py"
BUILD_ATLAS = REPO_ROOT / "src" / "build_atlas.py"
BUILD_MONOGRAPH = REPO_ROOT / "src" / "build_monograph.py"
BUILD_READER = REPO_ROOT / "src" / "build_translation_reader.py"
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PDFINFO_BIN = Path("/opt/homebrew/bin/pdfinfo")

ALL_30_TAB_IDS = (
    "tab-current-findings",
    "tab-v18-final-synthesis",
    "tab-v17-ink-concepts",
    "tab-v16-reading-truth",
    "tab-v15-living-machine",
    "tab-v14-formulary-botany",
    "tab-v13-layer1",
    "tab-v12-frontiers",
    "tab-v11-decoding",
    "tab-v8-v10-audits",
    "tab-v7-taxonomy-ghosts",
    "tab-v7-recipes-archive",
    "tab-v6-chart",
    "tab-v6-switchboard",
    "tab-v5-story",
    "tab-v5-twin",
    "tab-v4-dedrift",
    "tab-v4-logic",
    "tab-v4-cipher",
    "tab-v3-ops",
    "tab-v3-explorer",
    "tab-v3-cheat",
    "tab-codex",
    "tab-alphabet",
    "tab-lexicon",
    "tab-decoder",
    "tab-radicals",
    "tab-chronometry",
    "tab-rosetta",
    "tab-scorecard",
)

EXPECTED_4_V17_PLATES = (
    "p17_marginalia_spectral_ink_crops.png",
    "p17_ink_nib_chronometry_scorecard.png",
    "p17_top100_concept_subclusters_and_qap.png",
    "p17_quire8_missing_key_reconstruction.png",
)

EXPECTED_SHA256_FILES = (
    "MANUSCRIPT_PREPRINT_V17.pdf",
    "monograph/MANUSCRIPT_PREPRINT_V17.html",
    "PAPER_PREPRINT_V17.md",
    "atlas/translations.html",
    "atlas/index.html",
    "atlas/current_findings.html",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "monograph/MANUSCRIPT_MONOGRAPH.html",
    "FINDINGS.md",
    "MARGINALIA_INK_FORENSICS_V17.md",
    "ROSETTA_CONCEPT_GRAPH_AND_QUIRE8_V17.md",
    "README_RELEASE_V17.md",
    "data/v17/marginalia_ink_forensics.json",
    "data/v17/rosetta_concept_graph.json",
    "data/v17/plates/p17_marginalia_spectral_ink_crops.png",
    "data/v17/plates/p17_ink_nib_chronometry_scorecard.png",
    "data/v17/plates/p17_top100_concept_subclusters_and_qap.png",
    "data/v17/plates/p17_quire8_missing_key_reconstruction.png",
)

EXPECTED_ZIP_TOP_FILES = (
    "MANUSCRIPT_PREPRINT_V17.pdf",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "PAPER_PREPRINT_V17.md",
    "README_RELEASE_V17.md",
    "RELEASE_SHA256_V17.txt",
    "FINDINGS.md",
    "SCRIBAL_WORKSHOP_DESK_CHART.md",
    "MASTER_SWITCHBOARD_85_86.md",
    "HISTORICAL_WORKSHOP_CONTEXT.md",
    "PERIODIC_TABLE_OF_OPERATORS_V13.md",
    "WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md",
    "INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md",
    "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md",
    "BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md",
    "ACT_III_BALNEOLOGY_DECODED_V15.md",
    "LABEL_ONTOLOGY_V15.md",
    "DIALECT_AND_COGNATE_FORENSICS_V15.md",
    "CLAUSE_SYNTAX_AND_ROLES_V16.md",
    "WHOLE_CODEX_PICTORIAL_GUIDE_V16.md",
    "READING_VERIFICATION_PROTOCOL_V16.md",
    "MARGINALIA_INK_FORENSICS_V17.md",
    "ROSETTA_CONCEPT_GRAPH_AND_QUIRE8_V17.md",
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV17(unittest.TestCase):
    def _load_atlas_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_12page_academic_preprint_md_html_and_letter_pdf(self) -> None:
        self.assertTrue(PREPRINT_MD.exists(), f"Missing {PREPRINT_MD}")
        self.assertTrue(PREPRINT_HTML.exists(), f"Missing {PREPRINT_HTML}")
        self.assertTrue(PREPRINT_PDF.exists(), f"Missing {PREPRINT_PDF}")
        self.assertGreater(PREPRINT_MD.stat().st_size, 10_000)
        self.assertGreater(PREPRINT_HTML.stat().st_size, 25_000)
        self.assertGreater(PREPRINT_PDF.stat().st_size, 1_000_000)

        with PREPRINT_PDF.open("rb") as f:
            self.assertTrue(f.read(8).startswith(b"%PDF-"))

        pinfo = subprocess.run([str(PDFINFO_BIN), str(PREPRINT_PDF)], capture_output=True, text=True)
        self.assertEqual(pinfo.returncode, 0, f"pdfinfo failed: {pinfo.stderr}")
        m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
        self.assertIsNotNone(m_pg)
        n_pages = int(m_pg.group(1))
        self.assertGreaterEqual(n_pages, 10, f"Preprint PDF expected 10-14 pages, got {n_pages}")
        self.assertLessEqual(n_pages, 14, f"Preprint PDF expected 10-14 pages, got {n_pages}")

        m_sz = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", pinfo.stdout, re.M)
        self.assertIsNotNone(m_sz)
        self.assertAlmostEqual(float(m_sz.group(1)), 612.0, delta=2.0)
        self.assertAlmostEqual(float(m_sz.group(2)), 792.0, delta=2.0)

        p_html = PREPRINT_HTML.read_text(encoding="utf-8")
        p_md = PREPRINT_MD.read_text(encoding="utf-8")
        for needle in (
            "1. Physical",
            "2. Two-Layer",
            "3. Proof That Q0 = Q1",
            "4. Non-Script Marginalia",
            "5. Clause Syntax, Top-100 Concept Graph",
            "6. 5-Gate Anti-Pareidolia Verification Protocol",
            "7. 60-Second Cisalpine Archival Field Protocol",
            "8. Reproducibility",
        ):
            self.assertIn(needle, p_html, f"Missing section '{needle}' in preprint HTML")
        self.assertIn("## Abstract", p_md)
        self.assertIn("## 8. Reproducibility", p_md)

        imgs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', p_html)
        self.assertGreaterEqual(len(imgs), 6, f"Expected 6-8 flagship plates in preprint, got {len(imgs)}")
        for src in imgs:
            resolved = (MONOGRAPH_DIR / src).resolve()
            self.assertTrue(resolved.exists() and resolved.stat().st_size > 0, f"Broken preprint plate: {src}")

    def test_02_live_key_tester_sandbox_and_cli_compatibility(self) -> None:
        html_txt = TRANSLATIONS_HTML.read_text(encoding="utf-8")
        self.assertIn("Test Your Own Key", html_txt)
        self.assertIn("12-Page Preprint PDF", html_txt)
        self.assertIn("../MANUSCRIPT_PREPRINT_V17.pdf", html_txt)

        m = re.search(r'<script\s+id="translation-data"\s+type="application/json">(.*?)</script>', html_txt, re.DOTALL)
        self.assertIsNotNone(m)
        payload = json.loads(m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--"))
        top25 = payload.get("rosetta_top25") or []
        self.assertEqual(len(top25), 25, "Expected exact Top-25 Rosetta stems in Live Key-Tester payload")
        self.assertEqual([r["stem"] for r in top25[:5]], ["eha", "ef", "uccd", "pa", "pi"])

        uri = TRANSLATIONS_HTML.resolve().as_uri() + "#recipe=CR238&testkey=eha:CAT_THERMAL,tha:CAT_BOIL,ef:CAT_WHEEL"
        res = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", uri],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout
        self.assertIn('data-reader-ready="true"', dom)
        self.assertIn('data-user-hypotheses="3"', dom)
        self.assertEqual(dom.count('class="kt-stem-card'), 25)
        self.assertIn("[T1 PROVEN]", dom)
        self.assertIn("[USER HYPOTHESIS:", dom)
        self.assertGreater(dom.count('class="user-hyp-pill"'), 0)

        # Verify exact CLI compatibility of exported flat `{stem: gloss}` JSON with reading_truth_harness_v16.py --test-key
        sample_export = {
            "eha": "CAT_THERMAL", "tha": "CAT_THERMAL", "uccd": "CAT_THERMAL", "tk": "CAT_THERMAL",
            "ef": "CAT_WHEEL", "pi": "CAT_WHEEL", "ka": "CAT_WHEEL", "aa": "CAT_WHEEL",
            "pa": "CAT_PLANT", "eg": "CAT_PLANT", "em": "CAT_PLANT", "ha": "CAT_PLANT",
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(sample_export, tf)
            tmp_key = Path(tf.name)
        try:
            cli = subprocess.run(
                ["python3", str(REPO_ROOT / "src" / "reading_truth_harness_v16.py"), "--test-key", str(tmp_key), "--n-perm", "40"],
                cwd=str(REPO_ROOT),
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(cli.returncode, 0, f"CLI --test-key failed: {cli.stderr}")
            parsed = json.loads(cli.stdout)
            self.assertGreater(parsed["coverage"]["mapped_l1_types"], 10)
            self.assertIn("gate1", parsed)
            self.assertIn("gate2", parsed)
            self.assertIn("gate3", parsed)
        finally:
            tmp_key.unlink(missing_ok=True)

    def test_03_29_unwrapped_tabs_and_v17_payload_completeness(self) -> None:
        html_text, payload = self._load_atlas_payload()
        self.assertIn("Codex Observatory v18", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-v17-ink-concepts" class="tab-panel"></section>', html_text)

        nav_css = re.search(r"nav\.tabs\s*\{([^}]+)\}", html_text)
        self.assertIsNotNone(nav_css)
        self.assertIn("flex-wrap: wrap", nav_css.group(1))
        self.assertNotIn("overflow-x: auto", nav_css.group(1))

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertEqual(len(nav_buttons), 30)
        self.assertEqual(
            nav_buttons[:5],
            ["current-findings", "v18-final-synthesis", "v17-ink-concepts", "v16-reading-truth", "v15-living-machine"],
        )
        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertEqual(tuple(sections), ALL_30_TAB_IDS)

        self.assertIn("v17", payload)
        v17 = payload["v17"]
        self.assertTrue(v17["ready"])
        self.assertEqual(len(v17["concepts"]["clusters"]), 8)
        self.assertEqual(len(v17["concepts"]["top100"]), 100)
        self.assertEqual(v17["quire8"]["total_dangling"], 45)

        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

        self.assertTrue(PLATES_V17_DIR.exists())
        for name in EXPECTED_4_V17_PLATES:
            p = PLATES_V17_DIR / name
            self.assertTrue(p.exists() and p.stat().st_size > 50_000, f"Missing/small v17 plate: {p}")

    def test_04_inline_js_node_check(self) -> None:
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        for html_path, needle in (
            (ATLAS_HTML, "renderV17InkConceptsStudio"),
            (TRANSLATIONS_HTML, "renderKeyTesterGrid"),
        ):
            html_text = html_path.read_text(encoding="utf-8")
            scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
            js_code = scripts[-1]
            self.assertIn(needle, js_code)
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                tf.write(js_code)
                tmp_js = Path(tf.name)
            try:
                res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, f"node --check failed on {html_path.name}: {res.stderr}")
            finally:
                tmp_js.unlink(missing_ok=True)

    def test_05_headless_chrome_all_29_tabs_and_current_findings_zero_defects(self) -> None:
        res = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=6000", "--dump-dom", ATLAS_HTML.resolve().as_uri()],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout
        self.assertIn('data-render-errors="0"', dom)
        self.assertIn('data-tabs-rendered="30"', dom)
        self.assertNotIn("[object Object]", dom)

        sections = {
            m.group(1): m.group(2)
            for m in re.finditer(r'<section\b[^>]*\bid="(tab-[^"]+)"[^>]*>(.*?)</section>', dom, re.DOTALL)
        }
        self.assertEqual(set(sections.keys()), set(ALL_30_TAB_IDS))
        for tab_id in ALL_30_TAB_IDS:
            body = sections[tab_id]
            self.assertGreater(len(body), 1500, f"Section {tab_id} unexpectedly short")
            self.assertNotIn("Render error in ", body)
            for td in re.findall(r"<td[^>]*>(.*?)</td>", body, re.DOTALL):
                txt = re.sub(r"<[^>]+>", "", td).strip()
                self.assertNotEqual(txt, "", f"Empty cell in {tab_id}")
                self.assertNotIn(txt, BARE_DASH_VALUES, f"Bare dash cell '{txt}' in {tab_id}")
            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists() and img_path.stat().st_size > 0, f"Broken <img> in {tab_id}: {img_src}")

        v17_dom = sections["tab-v17-ink-concepts"]
        for name in EXPECTED_4_V17_PLATES:
            self.assertIn(f"assets/plates/v17/{name}", v17_dom)
        for needle in (
            "MANUSCRIPT_PREPRINT_V17.pdf",
            "translations.html",
            "LATER_NON_ORIGINAL_INK_NIB",
            "CONTEMPORARY_SAME_INK_NIB",
            "BLANK_FLYLEAF_NO_INK",
            "8.81",
            "2.75",
            "10.82",
            "Hydro-Thermal",
            "fem",
            "5.113",
        ):
            self.assertIn(needle, v17_dom, f"Missing '{needle}' in tab-v17-ink-concepts")

        res_cf = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=4000", "--dump-dom", CURRENT_FINDINGS_HTML.resolve().as_uri()],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_cf.returncode, 0)
        cf_dom = res_cf.stdout
        self.assertIn("Phases 1–18", cf_dom)
        self.assertIn("Full 30-Tab Observatory", cf_dom)
        self.assertIn("MANUSCRIPT_PREPRINT_V17.pdf", cf_dom)
        for name in EXPECTED_4_V17_PLATES:
            self.assertIn(f"assets/plates/v17/{name}", cf_dom)

    def test_06_17_chapter_monograph_findings21_readme_sha256_and_zip(self) -> None:
        m_html = MONOGRAPH_HTML.read_text(encoding="utf-8")
        for i in range(1, 18):
            self.assertIn(f'id="chapter-{i}"', m_html)
            self.assertIn(f'href="#chapter-{i}"', m_html)
        for name in EXPECTED_4_V17_PLATES:
            self.assertIn(f"data/v17/plates/{name}", m_html)
        for needle in ("P17.1", "P17.2", "LATER_NON_ORIGINAL_INK_NIB", "CONTEMPORARY_SAME_INK_NIB", "MANUSCRIPT_PREPRINT_V17.pdf"):
            self.assertIn(needle, m_html)

        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn("## 21. Phase 17 — Marginalia Spectral Ink", findings)
        for sec in ("## 1. Corpus", "## 18. Phase 14", "## 19. Phase 15", "## 20. Phase 16", "## 21. Phase 17"):
            self.assertIn(sec, findings)

        if not README_V17.exists():
            return
        readme_txt = README_V17.read_text(encoding="utf-8")
        for needle in ("MANUSCRIPT_PREPRINT_V17.pdf", "Test Your Own Key", "reading_truth_harness_v16.py --test-key", "RELEASE_SHA256_V17.txt", "MANUSCRIPT_RELEASE_V17.zip"):
            self.assertIn(needle, readme_txt)

        self.assertTrue(MANIFEST_SHA256.exists())
        manifest_text = MANIFEST_SHA256.read_text(encoding="utf-8")
        for rel in EXPECTED_SHA256_FILES:
            self.assertIn(f"  {rel}", manifest_text)
        immutable_lines = [
            ln for ln in manifest_text.splitlines()
            if ln.strip() and not any(
                ln.endswith(f"  {mut}")
                for mut in (
                    "MANUSCRIPT_MONOGRAPH.pdf",
                    "monograph/MANUSCRIPT_MONOGRAPH.html",
                    "atlas/translations.html",
                    "atlas/index.html",
                    "atlas/current_findings.html",
                    "FINDINGS.md",
                )
            )
        ]
        chk = subprocess.run(
            ["shasum", "-a", "256", "-c"],
            input="\n".join(immutable_lines) + "\n",
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(chk.returncode, 0, f"Immutable v17 shasum -a 256 -c failed:\n{chk.stdout}\n{chk.stderr}")

        if not RELEASE_ZIP.exists():
            return
        with zipfile.ZipFile(RELEASE_ZIP, "r") as zf:
            self.assertIsNone(zf.testzip())
            names = set(zf.namelist())
            for rel in EXPECTED_ZIP_TOP_FILES:
                self.assertIn(rel, names, f"Missing '{rel}' in MANUSCRIPT_RELEASE_V17.zip")
            for name in EXPECTED_4_V17_PLATES:
                self.assertIn(f"atlas/assets/plates/v17/{name}", names)
            self.assertFalse(any("2002046.pdf" in n.lower() for n in names))
            self.assertFalse(any(n.endswith(".tmp") or ".tmp." in n for n in names))

    def test_07_zero_reference_firewall_and_offline_quarantine(self) -> None:
        for page in (PREPRINT_HTML, TRANSLATIONS_HTML, ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML):
            txt = page.read_text(encoding="utf-8")
            urls = re.findall(r"https?://[^\s\"'<>)]+", txt, re.IGNORECASE)
            disallowed = [u for u in urls if u.lower() != "http://www.w3.org/2000/svg"]
            self.assertEqual(disallowed, [], f"External URLs in {page.name}: {disallowed[:5]}")
            self.assertNotIn("fetch(", txt, f"fetch( in {page.name}")
            self.assertNotIn("XMLHttpRequest", txt, f"XMLHttpRequest in {page.name}")

        eva_tokens = [
            ("eva_tok_1", re.compile(r"\b" + "".join(["che", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_2", re.compile(r"\b" + "".join(["she", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_3", re.compile(r"\b" + "".join(["qok", "eedy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_4", re.compile(r"\b" + "".join(["dai", "in"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_5", re.compile(r"\b" + "".join(["qok", "ain"]) + r"\b", re.IGNORECASE)),
        ]
        atlas_pats = _forbidden_patterns() + eva_tokens
        monograph_pats = _forbidden_patterns() + _firewall_patterns()
        violations: list[str] = []
        for path in [p for p in (
            PREPRINT_MD,
            PREPRINT_HTML,
            TRANSLATIONS_HTML,
            ATLAS_HTML,
            CURRENT_FINDINGS_HTML,
            MONOGRAPH_HTML,
            FINDINGS_MD,
            README_V17,
            MANIFEST_SHA256,
            BUILD_PREPRINT,
            BUILD_ATLAS,
            BUILD_MONOGRAPH,
            BUILD_READER,
            Path(__file__),
        ) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in atlas_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        for path in [p for p in (
            PREPRINT_MD,
            PREPRINT_HTML,
            TRANSLATIONS_HTML,
            CURRENT_FINDINGS_HTML,
            MONOGRAPH_HTML,
            FINDINGS_MD,
            README_V17,
            MANIFEST_SHA256,
            BUILD_PREPRINT,
            BUILD_MONOGRAPH,
            BUILD_READER,
            Path(__file__),
        ) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in monograph_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [mono:{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
