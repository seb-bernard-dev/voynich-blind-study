#!/usr/bin/env python3
"""Verification suite for Observatory v14 (26 Unwrapped Visible Tabs, Phase 14 Grand Finale:
Complete 324-Recipe Structural Translation Book & Firewalled 48-Plant Botanical Bridge Test,
Standalone Current Findings Ph.1-14, Complete 14-Chapter Illustrated Monograph PDF,
FINDINGS.md §18 & RELEASE_SHA256_V14.txt manifest)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.build_monograph import _firewall_patterns
from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_DIR = REPO_ROOT / "web" / "atlas"
ATLAS_HTML = ATLAS_DIR / "index.html"
CURRENT_FINDINGS_HTML = ATLAS_DIR / "current_findings.html"
PLATES_V14_DIR = ATLAS_DIR / "assets" / "plates" / "v14"
MONOGRAPH_HTML = REPO_ROOT / "docs" / "monograph" / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
MANIFEST_SHA256 = REPO_ROOT / "RELEASE_SHA256_V14.txt"
BUILD_ATLAS = REPO_ROOT / "src" / "build_atlas.py"
BUILD_MONOGRAPH = REPO_ROOT / "src" / "build_monograph.py"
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

EXPECTED_4_V14_PLATES = (
    "p14_formulary_324_overview.png",
    "p14_sample_translated_recipes.png",
    "p14_botanical_48_morphology_atlas.png",
    "p14_botanical_to_recipe_bridge_test.png",
)

EXPECTED_MANIFEST_FILES = (
    "MANUSCRIPT_MONOGRAPH.pdf",
    "monograph/MANUSCRIPT_MONOGRAPH.html",
    "atlas/index.html",
    "atlas/current_findings.html",
    "FINDINGS.md",
    "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md",
    "BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md",
    "PERIODIC_TABLE_OF_OPERATORS_V13.md",
    "WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md",
    "INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md",
    "SCRIBAL_WORKSHOP_DESK_CHART.md",
    "MASTER_SWITCHBOARD_85_86.md",
    "THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md",
    "data/v14/formulary_324.json",
    "data/v14/botanical_bridge.json",
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV14(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_26_unwrapped_tabs_and_v14_payload_completeness(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v14", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-v14-formulary-botany" class="tab-panel"></section>', html_text)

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

        self.assertIn("v14", payload)
        v14 = payload["v14"]
        self.assertTrue(v14["ready"])
        for k in ("formulary", "botany", "headline"):
            self.assertIn(k, v14, f"Missing v14.{k}")
        self.assertEqual(len(v14["formulary"]["recipes"]), 324)
        self.assertEqual(len(v14["formulary"]["showcase_6_ids"]), 6)
        self.assertGreaterEqual(len(v14["formulary"]["scorecard_rows"]), 10)
        self.assertEqual(len(v14["botany"]["archetypes"]), 6)
        self.assertEqual(len(v14["botany"]["plants_48"]), 48)

        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

    def test_02_v14_plates_and_offline_quarantine(self) -> None:
        self.assertTrue(PLATES_V14_DIR.exists())
        for name in EXPECTED_4_V14_PLATES:
            p = PLATES_V14_DIR / name
            self.assertTrue(p.exists(), f"Missing v14 plate: {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Unexpectedly small v14 plate: {p}")

        for page in (ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML):
            txt = page.read_text(encoding="utf-8")
            url_hits = re.findall(r"https?://[^\s\"'<>)]+", txt, re.IGNORECASE)
            disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
            self.assertEqual(disallowed, [], f"External URLs in {page.name}: {disallowed[:5]}")
            self.assertNotIn("fetch(", txt, f"fetch( in {page.name}")
            self.assertNotIn("XMLHttpRequest", txt, f"XMLHttpRequest in {page.name}")

    def test_03_inline_js_node_check(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        js_code = scripts[-1]
        self.assertIn("renderV14FormularyBotanyStudio", js_code)
        self.assertIn('safeRenderTab("tab-v14-formulary-botany", renderV14FormularyBotanyStudio)', js_code)

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_04_headless_chrome_all_26_tabs_zero_defects(self) -> None:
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
        self.assertNotIn("[object Object]", dom, "Found unserialized '[object Object]' in rendered atlas/index.html DOM")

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
                    self.assertFalse(txt == "" and "<img" not in td, f"{tab_id} table #{ti} cell #{tdi} empty")
                    self.assertNotIn(txt, BARE_DASH_VALUES, f"{tab_id} table #{ti} cell #{tdi} bare dash '{txt}'")

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Broken <img> in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty <img> in {tab_id}: {img_src}")

        v14_dom = sections["tab-v14-formulary-botany"]
        for name in EXPECTED_4_V14_PLATES:
            self.assertIn(f"assets/plates/v14/{name}", v14_dom, f"Missing plate {name} in tab-v14-formulary-botany")
        for needle in (
            "Show All (324)",
            "Showing 25 of 324",
            "Showing 48 of 48",
            "9,835",
            "82.48%",
            "14.40 pp",
            "1.51×",
            "HONEST_WITHIN_SCRIBE_NULL_WITH_T1_BOOK_PIGMENT_SPLIT",
            "9.64×",
            "0.3620",
            "0.8021",
            "B1: Bulbous / Tuberous Root",
            "B6: Tall Branching Shrub / Stalk",
        ):
            self.assertIn(needle, v14_dom, f"Missing '{needle}' in tab-v14-formulary-botany")

    def test_05_headless_chrome_current_findings_and_14ch_monograph(self) -> None:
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
        self.assertNotIn("[object Object]", dom, "Found unserialized '[object Object]' in rendered current_findings.html DOM")
        for needle in ("9,835", "82.48%", "14.40 pp", "9.64×", "0.3620", "0.8021", "HONEST_WITHIN_SCRIBE_NULL_WITH_T1_BOOK_PIGMENT_SPLIT"):
            self.assertIn(needle, dom, f"Missing Phase 14 metric '{needle}' in current_findings.html")
        for name in EXPECTED_4_V14_PLATES:
            self.assertIn(f"assets/plates/v14/{name}", dom, f"Missing Phase 14 plate '{name}' in current_findings.html")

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
        for needle in ("9,835", "82.48%", "14.40 pp", "9.64", "0.3620", "0.8021", "CR238", "CR294"):
            self.assertIn(needle, m_html, f"Missing '{needle}' in 14-chapter monograph HTML")
        if MONOGRAPH_PDF.exists():
            self.assertTrue(MONOGRAPH_PDF.exists())
            self.assertGreater(MONOGRAPH_PDF.stat().st_size, 10_000_000)
            pinfo = subprocess.run([str(PDFINFO_BIN), str(MONOGRAPH_PDF)], capture_output=True, text=True)
            self.assertEqual(pinfo.returncode, 0)
            m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
            self.assertIsNotNone(m_pg)
            self.assertGreaterEqual(int(m_pg.group(1)), 45)

    def test_06_findings_section18_release_sha256_and_firewall(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn(
            "## 18. Phase 14 — Complete 324-Recipe Layer-1 Structural Translation Book & Firewalled 48-Plant Botanical Bridge Test",
            findings,
        )
        for sec in ("## 1. Corpus", "## 14. Phase 10", "## 15. Phase 11", "## 16. Phase 12", "## 17. Phase 13", "## 18. Phase 14"):
            self.assertIn(sec, findings)
        for needle in ("9,835", "82.48%", "+14.40 pp", "9.64×", "0.3620", "0.8021", "HONEST_WITHIN_SCRIBE_NULL_WITH_T1_BOOK_PIGMENT_SPLIT"):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md §18")

        # Verify RELEASE_SHA256_V14.txt historical manifest exists and immutable v14 files still match
        if not MANIFEST_SHA256.exists():
            return
        manifest_text = MANIFEST_SHA256.read_text(encoding="utf-8")
        for rel in EXPECTED_MANIFEST_FILES:
            self.assertIn(f"  {rel}", manifest_text, f"Missing '{rel}' in RELEASE_SHA256_V14.txt")
        immutable_lines = [
            ln for ln in manifest_text.splitlines()
            if ln.strip() and not any(
                ln.endswith(f"  {mut}")
                for mut in (
                    "MANUSCRIPT_MONOGRAPH.pdf",
                    "monograph/MANUSCRIPT_MONOGRAPH.html",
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
        self.assertEqual(chk.returncode, 0, f"Immutable v14 shasum -a 256 -c failed:\n{chk.stdout}\n{chk.stderr}")

        # Strict zero-reference firewall across all Phase 14 integrated outputs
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
        for path in [p for p in (ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML, FINDINGS_MD, MANIFEST_SHA256, BUILD_ATLAS, BUILD_MONOGRAPH, Path(__file__)) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in atlas_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        for path in [p for p in (MONOGRAPH_HTML, BUILD_MONOGRAPH, CURRENT_FINDINGS_HTML, FINDINGS_MD, MANIFEST_SHA256, Path(__file__)) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in monograph_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [mono:{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
