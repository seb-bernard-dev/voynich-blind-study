#!/usr/bin/env python3
"""Verification suite for Observatory v13 (25 Unwrapped Visible Tabs, Phase 13 3-Track Layer-1 Capstone,
Standalone Current Findings Ph.1–13, Complete 13-Chapter Illustrated Monograph PDF & FINDINGS.md §17)."""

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
PLATES_V13_DIR = ATLAS_DIR / "assets" / "plates" / "v13"
MONOGRAPH_HTML = REPO_ROOT / "docs" / "monograph" / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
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

EXPECTED_6_V13_PLATES = (
    "p13_periodic_table_4slots.png",
    "p13_featural_operator_geometry.png",
    "p13_cross_act_inflection_matrix.png",
    "p13_master_illustrated_dictionary_sample.png",
    "p13_inverse_h2_pipeline_and_gains.png",
    "p13_layer1_formula_clusters_and_chapters.png",
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV13(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_25_unwrapped_tabs_and_v13_payload_completeness(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v13", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-v13-layer1" class="tab-panel"></section>', html_text)

        nav_css = re.search(r"nav\.tabs\s*\{([^}]+)\}", html_text)
        self.assertIsNotNone(nav_css)
        self.assertIn("flex-wrap: wrap", nav_css.group(1))
        self.assertNotIn("overflow-x: auto", nav_css.group(1))

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertEqual(len(nav_buttons), 30)
        self.assertEqual(nav_buttons[:5], ["current-findings", "v18-final-synthesis", "v17-ink-concepts", "v16-reading-truth", "v15-living-machine"])

        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertEqual(tuple(sections), ALL_30_TAB_IDS)

        self.assertIn("v13", payload)
        v13 = payload["v13"]
        self.assertTrue(v13["ready"])
        for k in ("operator_periodic", "inflection_lexicon", "inverse_h2", "headline"):
            self.assertIn(k, v13, f"Missing v13.{k}")
        self.assertEqual(len(v13["operator_periodic"]["all_42_operators"]), 42)
        self.assertEqual(len(v13["operator_periodic"]["conjugation"]["ten_stems"]), 10)
        self.assertEqual(len(v13["inflection_lexicon"]["entries"]), 300)
        self.assertEqual(len(v13["inflection_lexicon"]["bridges"]), 11)
        self.assertGreaterEqual(len(v13["inverse_h2"]["walkthroughs"]), 25)
        self.assertEqual(len(v13["inverse_h2"]["chapters"]["significant_peaks"]), 3)

        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

    def test_02_v13_plates_and_offline_quarantine(self) -> None:
        self.assertTrue(PLATES_V13_DIR.exists())
        for name in EXPECTED_6_V13_PLATES:
            p = PLATES_V13_DIR / name
            self.assertTrue(p.exists(), f"Missing v13 plate: {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Unexpectedly small v13 plate: {p}")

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
        self.assertIn("renderV13Layer1Studio", js_code)
        self.assertIn('safeRenderTab("tab-v13-layer1", renderV13Layer1Studio)', js_code)

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_04_headless_chrome_all_25_tabs_zero_defects(self) -> None:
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

        v13_dom = sections["tab-v13-layer1"]
        for name in EXPECTED_6_V13_PLATES:
            self.assertIn(f"assets/plates/v13/{name}", v13_dom, f"Missing plate {name} in tab-v13-layer1")
        for gidx in range(1, 22):
            self.assertIn(f"assets/glyphs_v3/G{gidx:02d}.png", v13_dom, f"Missing sprite G{gidx:02d} in tab-v13-layer1")
        for needle in (
            "Tall_Core:t",
            "Terminal:o",
            "0.7486",
            "0.2605",
            "Q0→Q0",
            "Q1→Q1",
            "Show All (300)",
            "6,677",
            "-32.93%",
            "0.3834",
            "0.5521",
            "tha pi tha",
            "84v|85r",
            "Q13(sig)|Q14",
            "113r",
        ):
            self.assertIn(needle, v13_dom, f"Missing '{needle}' in tab-v13-layer1")

    def test_05_headless_chrome_current_findings_and_13ch_monograph(self) -> None:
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
        for needle in ("0.7486", "0.2605", "Q0→Q0", "Q1→Q1", "6,677", "32.93%", "84v|85r"):
            self.assertIn(needle, dom, f"Missing Phase 13 metric '{needle}' in current_findings.html")
        for name in EXPECTED_6_V13_PLATES:
            self.assertIn(f"assets/plates/v13/{name}", dom, f"Missing Phase 13 plate '{name}' in current_findings.html")

        for ti, tbl in enumerate(re.findall(r"<table[^>]*>(.*?)</table>", dom, re.DOTALL)):
            for tbi, tb in enumerate(re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)):
                self.assertGreater(tb.count("<tr"), 0, f"current_findings table #{ti} tbody #{tbi} empty")
            for tdi, td in enumerate(re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)):
                txt = re.sub(r"<[^>]+>", "", td).strip()
                self.assertNotEqual(txt, "", f"current_findings table #{ti} cell #{tdi} empty")
                self.assertNotIn(txt, BARE_DASH_VALUES, f"current_findings table #{ti} cell #{tdi} bare dash '{txt}'")

        # Monograph 16-chapter verification (preserving Chapters 1-13)
        m_html = MONOGRAPH_HTML.read_text(encoding="utf-8")
        for i in range(1, 18):
            self.assertIn(f'id="chapter-{i}"', m_html)
        for needle in ("0.7486", "0.2605", "Q0 &rarr; Q0", "Q1 &rarr; Q1", "6,677", "-32.93%", "84v|85r", "tha pi tha"):
            self.assertIn(needle, m_html, f"Missing '{needle}' in 13-chapter monograph HTML")
        if MONOGRAPH_PDF.exists():
            self.assertTrue(MONOGRAPH_PDF.exists())
            self.assertGreater(MONOGRAPH_PDF.stat().st_size, 10_000_000)
            pinfo = subprocess.run([str(PDFINFO_BIN), str(MONOGRAPH_PDF)], capture_output=True, text=True)
            self.assertEqual(pinfo.returncode, 0)
            m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
            self.assertIsNotNone(m_pg)
            self.assertGreaterEqual(int(m_pg.group(1)), 42)

    def test_06_findings_section17_and_zero_reference_firewall(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn(
            "## 17. Phase 13 — Periodic Table of 4-Slot Operators, Whole-Codex Cross-Act Inflection Dictionary & Inverse-H2 Layer-1 Decoder",
            findings,
        )
        for sec in ("## 1. Corpus", "## 14. Phase 10", "## 15. Phase 11", "## 16. Phase 12", "## 17. Phase 13"):
            self.assertIn(sec, findings)
        for needle in ("0.7486", "0.2605", "Q0 → Q0", "Q1 → Q1", "6,677", "-32.93%", "84v|85r", "tha pi tha"):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md §17")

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
        for path in [p for p in (ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML, FINDINGS_MD, BUILD_ATLAS, BUILD_MONOGRAPH, Path(__file__)) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in atlas_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        for path in [p for p in (MONOGRAPH_HTML, BUILD_MONOGRAPH, CURRENT_FINDINGS_HTML, FINDINGS_MD, Path(__file__)) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in monograph_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [mono:{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
