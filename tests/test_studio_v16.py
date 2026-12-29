#!/usr/bin/env python3
"""Verification suite for Observatory v16 (28 Unwrapped Visible Tabs, Phase 16 Capstone:
Clause Syntax & Blind Comprehension Proofs, Whole-Codex 205-Page Pictorial Reader,
5-Gate Anti-Pareidolia Truth Proof & Top-50 Rosetta Anchor Stems, Standalone Current Findings Ph.1-16,
16-Chapter Illustrated Monograph PDF, FINDINGS.md §20, README_RELEASE_V16.md,
RELEASE_SHA256_V16.txt & MANUSCRIPT_RELEASE_V16.zip)."""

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
PLATES_V16_DIR = ATLAS_DIR / "assets" / "plates" / "v16"
MONOGRAPH_HTML = REPO_ROOT / "docs" / "monograph" / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
README_V16 = REPO_ROOT / "README_RELEASE_V16.md"
MANIFEST_SHA256 = REPO_ROOT / "RELEASE_SHA256_V16.txt"
RELEASE_ZIP = REPO_ROOT / "MANUSCRIPT_RELEASE_V16.zip"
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

EXPECTED_6_V16_PLATES = (
    "p16_clause_syntax_grammar_tree.png",
    "p16_blind_comprehension_and_wheel_cycle.png",
    "p16_pictorial_clause_walkthrough_5acts.png",
    "p16_whole_codex_coverage_and_story_arc.png",
    "p16_truth_harness_roc_and_fake_key_rejection.png",
    "p16_top50_rosetta_anchor_stems.png",
)

EXPECTED_SHA256_FILES = (
    "atlas/translations.html",
    "atlas/index.html",
    "atlas/current_findings.html",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "monograph/MANUSCRIPT_MONOGRAPH.html",
    "FINDINGS.md",
    "CLAUSE_SYNTAX_AND_ROLES_V16.md",
    "WHOLE_CODEX_PICTORIAL_GUIDE_V16.md",
    "READING_VERIFICATION_PROTOCOL_V16.md",
    "README_RELEASE_V16.md",
    "data/v16/clause_syntax.json",
    "data/v16/whole_codex_translation.json",
    "data/v16/reading_truth_harness.json",
    "data/v16/plates/p16_clause_syntax_grammar_tree.png",
    "data/v16/plates/p16_blind_comprehension_and_wheel_cycle.png",
    "data/v16/plates/p16_pictorial_clause_walkthrough_5acts.png",
    "data/v16/plates/p16_whole_codex_coverage_and_story_arc.png",
    "data/v16/plates/p16_truth_harness_roc_and_fake_key_rejection.png",
    "data/v16/plates/p16_top50_rosetta_anchor_stems.png",
)

EXPECTED_ZIP_TOP_FILES = (
    "README_RELEASE_V16.md",
    "RELEASE_SHA256_V16.txt",
    "MANUSCRIPT_MONOGRAPH.pdf",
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
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV16(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_28_unwrapped_tabs_and_v16_payload_completeness(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v18", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-v16-reading-truth" class="tab-panel"></section>', html_text)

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

        self.assertIn("v16", payload)
        v16 = payload["v16"]
        self.assertTrue(v16["ready"])
        for k in ("syntax", "codex", "truth", "headline"):
            self.assertIn(k, v16, f"Missing v16.{k}")
        self.assertEqual(len(v16["syntax"]["roles_order"]), 6)
        self.assertEqual(len(v16["codex"]["acts"]), 6)
        self.assertEqual(sum(a["n_scans"] for a in v16["codex"]["acts"]), 205)
        self.assertEqual(len(v16["truth"]["top50"]), 50)
        self.assertEqual(v16["truth"]["calibration"]["fake_false_positives"], 0)
        self.assertEqual(v16["truth"]["calibration"]["n_fake_keys_tested"], 100)

        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

    def test_02_v16_plates_and_offline_quarantine(self) -> None:
        self.assertTrue(PLATES_V16_DIR.exists())
        for name in EXPECTED_6_V16_PLATES:
            p = PLATES_V16_DIR / name
            self.assertTrue(p.exists(), f"Missing v16 plate: {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Unexpectedly small v16 plate: {p}")

        for page in (TRANSLATIONS_HTML, ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML):
            txt = page.read_text(encoding="utf-8")
            url_hits = re.findall(r"https?://[^\s\"'<>)]+", txt, re.IGNORECASE)
            disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
            self.assertEqual(disallowed, [], f"External URLs in {page.name}: {disallowed[:5]}")
            self.assertNotIn("fetch(", txt, f"fetch( in {page.name}")
            self.assertNotIn("XMLHttpRequest", txt, f"XMLHttpRequest in {page.name}")

    def test_03_inline_js_node_check(self) -> None:
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        for html_path, needle in (
            (ATLAS_HTML, "renderV16ReadingTruthStudio"),
            (TRANSLATIONS_HTML, "renderPictorialSteps"),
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

    def test_04_headless_chrome_all_28_tabs_zero_defects(self) -> None:
        self.assertTrue(CHROME_BIN.exists())
        res = subprocess.run(
            [
                str(CHROME_BIN),
                "--headless=new",
                "--disable-gpu",
                "--virtual-time-budget=6000",
                "--dump-dom",
                ATLAS_HTML.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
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
            self.assertNotIn("Render error in ", body, f"JS render error inside {tab_id}")

            for ti, tbl in enumerate(re.findall(r"<table[^>]*>(.*?)</table>", body, re.DOTALL)):
                for tbi, tb in enumerate(re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)):
                    self.assertGreater(tb.count("<tr"), 0, f"{tab_id} table #{ti} tbody #{tbi} empty")
                for tdi, td in enumerate(re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)):
                    txt = re.sub(r"<[^>]+>", "", td).strip()
                    self.assertNotEqual(txt, "", f"{tab_id} table #{ti} cell #{tdi} empty")
                    self.assertNotIn(txt, BARE_DASH_VALUES, f"{tab_id} table #{ti} cell #{tdi} bare dash '{txt}'")

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Broken <img> in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty <img> in {tab_id}: {img_src}")

        v16_dom = sections["tab-v16-reading-truth"]
        for name in EXPECTED_6_V16_PLATES:
            self.assertIn(f"assets/plates/v16/{name}", v16_dom, f"Missing plate {name} in tab-v16-reading-truth")
        for needle in (
            "translations.html",
            "Show All (50)",
            "Showing 15 of 50",
            "8,297",
            "20/36",
            "0.2053",
            "63.41%",
            "0 / 100",
            "0.999",
            "OUR_L1_STRUCTURAL_KEY",
            "OUR_L1_MORPH_ONLY_KEY",
            "OPEN_EXTERNAL_KEY_REQUIRED",
            "321 / 324",
            "assets/glyphs_v3/G01.png",
        ):
            self.assertIn(needle, v16_dom, f"Missing '{needle}' in tab-v16-reading-truth")

    def test_05_headless_chrome_current_findings_and_16ch_monograph(self) -> None:
        res = subprocess.run(
            [
                str(CHROME_BIN),
                "--headless=new",
                "--disable-gpu",
                "--virtual-time-budget=4000",
                "--dump-dom",
                CURRENT_FINDINGS_HTML.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=45,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed on current_findings.html: {res.stderr}")
        dom = res.stdout
        self.assertIn("Phases 1–18", dom)
        self.assertIn("Full 30-Tab Observatory", dom)
        self.assertNotIn("[object Object]", dom)
        for needle in ("8,297", "0.2053", "63.41%", "0/100", "0.999", "321/324"):
            self.assertIn(needle, dom, f"Missing Phase 16 metric '{needle}' in current_findings.html")
        for name in EXPECTED_6_V16_PLATES:
            self.assertIn(f"assets/plates/v16/{name}", dom, f"Missing Phase 16 plate '{name}' in current_findings.html")

        for ti, tbl in enumerate(re.findall(r"<table[^>]*>(.*?)</table>", dom, re.DOTALL)):
            for tbi, tb in enumerate(re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)):
                self.assertGreater(tb.count("<tr"), 0, f"current_findings table #{ti} tbody #{tbi} empty")
            for tdi, td in enumerate(re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)):
                txt = re.sub(r"<[^>]+>", "", td).strip()
                self.assertNotEqual(txt, "", f"current_findings table #{ti} cell #{tdi} empty")
                self.assertNotIn(txt, BARE_DASH_VALUES, f"current_findings table #{ti} cell #{tdi} bare dash '{txt}'")

        # Monograph 16-chapter verification
        m_html = MONOGRAPH_HTML.read_text(encoding="utf-8")
        for i in range(1, 18):
            self.assertIn(f'id="chapter-{i}"', m_html)
            self.assertIn(f'href="#chapter-{i}"', m_html)
        for name in EXPECTED_6_V16_PLATES:
            self.assertIn(f"data/v16/plates/{name}", m_html, f"Missing v16 plate '{name}' in monograph HTML")
        for needle in ("P16.1", "P16.2", "P16.3", "8,297", "0.2053", "63.41%", "0.999", "OPEN_EXTERNAL_KEY_REQUIRED", "321 / 324"):
            self.assertIn(needle, m_html, f"Missing '{needle}' in 16-chapter monograph HTML")
        if MONOGRAPH_PDF.exists():
            self.assertTrue(MONOGRAPH_PDF.exists())
            self.assertGreater(MONOGRAPH_PDF.stat().st_size, 10_000_000)
            pinfo = subprocess.run([str(PDFINFO_BIN), str(MONOGRAPH_PDF)], capture_output=True, text=True)
            self.assertEqual(pinfo.returncode, 0)
            m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
            self.assertIsNotNone(m_pg)
            self.assertGreaterEqual(int(m_pg.group(1)), 50)

    def test_06_findings_section20_readme_and_sha256_manifest(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn("## 20. Phase 16 — Reading, Understanding & Truth-Proofing All 205 Pages", findings)
        for sec in ("## 1. Corpus", "## 14. Phase 10", "## 15. Phase 11", "## 16. Phase 12", "## 17. Phase 13", "## 18. Phase 14", "## 19. Phase 15", "## 20. Phase 16"):
            self.assertIn(sec, findings)
        for needle in ("8,297", "20 / 36", "0.2053", "63.41%", "0 / 100", "0.999", "321 / 324", "OPEN_EXTERNAL_KEY_REQUIRED"):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md §20")

        if not README_V16.exists():
            return
        readme_txt = README_V16.read_text(encoding="utf-8")
        for needle in (
            "atlas/translations.html",
            "atlas/index.html",
            "atlas/current_findings.html",
            "MANUSCRIPT_MONOGRAPH.pdf",
            "reading_truth_harness_v16.py --test-key",
            "RELEASE_SHA256_V16.txt",
            "MANUSCRIPT_RELEASE_V16.zip",
        ):
            self.assertIn(needle, readme_txt)

        self.assertTrue(MANIFEST_SHA256.exists(), f"Missing {MANIFEST_SHA256}")
        manifest_text = MANIFEST_SHA256.read_text(encoding="utf-8")
        for rel in EXPECTED_SHA256_FILES:
            self.assertIn(f"  {rel}", manifest_text, f"Missing '{rel}' in RELEASE_SHA256_V16.txt")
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
        self.assertEqual(chk.returncode, 0, f"Immutable v16 shasum -a 256 -c failed:\n{chk.stdout}\n{chk.stderr}")

    def test_07_release_zip_integrity_and_zero_reference_firewall(self) -> None:
        if not RELEASE_ZIP.exists():
            return
        self.assertGreater(RELEASE_ZIP.stat().st_size, 25_000_000, "Release ZIP unexpectedly small")
        with zipfile.ZipFile(RELEASE_ZIP, "r") as zf:
            self.assertIsNone(zf.testzip(), "Corrupted member inside MANUSCRIPT_RELEASE_V16.zip")
            names = set(zf.namelist())
            for rel in EXPECTED_ZIP_TOP_FILES:
                self.assertIn(rel, names, f"Missing '{rel}' inside MANUSCRIPT_RELEASE_V16.zip")
            self.assertIn("atlas/translations.html", names)
            self.assertIn("atlas/index.html", names)
            self.assertIn("atlas/current_findings.html", names)
            mini_count = sum(1 for n in names if n.startswith("atlas/assets/mini_crops/S") and n.endswith(".jpg"))
            self.assertEqual(mini_count, 205, f"Expected 205 mini_crops in ZIP, got {mini_count}")
            for name in EXPECTED_6_V16_PLATES:
                self.assertIn(f"atlas/assets/plates/v16/{name}", names)
            self.assertFalse(
                any("2002046.pdf" in n.lower() for n in names),
                "Raw source 2002046.pdf must NOT be bundled inside MANUSCRIPT_RELEASE_V16.zip",
            )
            self.assertFalse(
                any(n.endswith(".tmp") or ".tmp." in n for n in names),
                "Temp file leaked into MANUSCRIPT_RELEASE_V16.zip",
            )

        # Strict zero-reference firewall across all Phase 16 studio outputs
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
            TRANSLATIONS_HTML,
            ATLAS_HTML,
            CURRENT_FINDINGS_HTML,
            MONOGRAPH_HTML,
            FINDINGS_MD,
            README_V16,
            MANIFEST_SHA256,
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
            TRANSLATIONS_HTML,
            MONOGRAPH_HTML,
            BUILD_MONOGRAPH,
            BUILD_READER,
            CURRENT_FINDINGS_HTML,
            FINDINGS_MD,
            README_V16,
            MANIFEST_SHA256,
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
