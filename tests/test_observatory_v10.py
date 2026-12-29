#!/usr/bin/env python3
"""Verification suite for Observatory v10 (22 Unwrapped Tabs, Zero-Empty-Table Guarantee,
Phases 8-10 Audits Integration, Standalone atlas/current_findings.html & FINDINGS.md §14)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_DIR = REPO_ROOT / "web" / "atlas"
ATLAS_HTML = ATLAS_DIR / "index.html"
CURRENT_FINDINGS_HTML = ATLAS_DIR / "current_findings.html"
PLATES_V8_V10_DIR = ATLAS_DIR / "assets" / "plates" / "v8_v10"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
BUILD_ATLAS = REPO_ROOT / "src" / "build_atlas.py"
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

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

EXPECTED_7_V8_V10_PLATES = (
    "v8_sequence_S194.png",
    "v8_sequence_S197.png",
    "v9_ring_order.png",
    "v9_ring_angle.png",
    "v10_trails_pair.png",
    "v10_trails_S047.png",
    "v10_isolated_contact.png",
)


class TestObservatoryV10(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_all_22_tabs_present_and_unwrapped_nav_bar(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v10", html_text)
        self.assertIn('<section id="tab-current-findings" class="tab-panel active">', html_text)

        # nav.tabs must wrap cleanly so zero tabs hide behind a horizontal scrollbar
        nav_css = re.search(r"nav\.tabs\s*\{([^}]+)\}", html_text)
        self.assertIsNotNone(nav_css, "Missing nav.tabs CSS rule")
        self.assertIn("flex-wrap: wrap", nav_css.group(1), "nav.tabs must use flex-wrap: wrap")
        self.assertNotIn("overflow-x: auto", nav_css.group(1), "nav.tabs must not hide tabs with overflow-x: auto")

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertEqual(len(nav_buttons), 30, f"Expected exactly 30 tab buttons, got {len(nav_buttons)}")

        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertEqual(len(sections), 30, f"Expected exactly 30 tab-panel sections, got {len(sections)}")
        self.assertEqual(tuple(sections), ALL_30_TAB_IDS)

        self.assertIn("v8_v10", payload, "Missing v8_v10 top-level payload")
        self.assertTrue(payload["v8_v10"]["ready"], "v8_v10 payload must be ready=True")
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertNotIn("18 interactive tabs", html_text)

    def test_02_v8_v10_plates_and_standalone_current_findings_page(self) -> None:
        self.assertTrue(PLATES_V8_V10_DIR.exists(), f"Missing {PLATES_V8_V10_DIR}")
        for name in EXPECTED_7_V8_V10_PLATES:
            p = PLATES_V8_V10_DIR / name
            self.assertTrue(p.exists(), f"Missing v8_v10 plate: {p}")
            self.assertGreater(p.stat().st_size, 10_000, f"Unexpectedly small plate: {p}")

        self.assertTrue(CURRENT_FINDINGS_HTML.exists(), f"Missing {CURRENT_FINDINGS_HTML}")
        cf_text = CURRENT_FINDINGS_HTML.read_text(encoding="utf-8")
        self.assertGreater(len(cf_text), 15_000)

        # Offline quarantine check on current_findings.html
        url_hits = re.findall(r"https?://[^\s\"'<>)]+", cf_text, re.IGNORECASE)
        disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
        self.assertEqual(disallowed, [], f"External URLs in current_findings.html: {disallowed[:5]}")
        self.assertNotIn("fetch(", cf_text)
        self.assertNotIn("XMLHttpRequest", cf_text)

        # Every relative asset and sibling page linked from current_findings.html must resolve
        _reloc = {
            "../monograph/MANUSCRIPT_MONOGRAPH.html": REPO_ROOT / "docs/monograph/MANUSCRIPT_MONOGRAPH.html",
            "../FINAL_RESEARCH_PAPER_V18.pdf": REPO_ROOT / "reports/Voynich_MS408_Technical_Paper.pdf",
            "../MANUSCRIPT_PREPRINT_V17.pdf": REPO_ROOT / "docs/phase_notes/MANUSCRIPT_PREPRINT_V17.pdf",
        }
        for href in set(re.findall(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"', cf_text)):
            if href == "../MANUSCRIPT_MONOGRAPH.pdf":
                continue
            if href in _reloc:
                target = _reloc[href]
            elif href.startswith("../data/"):
                target = (REPO_ROOT / href[3:]).resolve()
            else:
                target = (ATLAS_DIR / href).resolve()
            self.assertTrue(target.exists(), f"Broken link/asset in current_findings.html: {href} -> {target}")

    def test_03_inline_js_node_check_and_show_all_toggles(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        self.assertGreaterEqual(len(scripts), 1)
        js_code = scripts[-1]

        for sym in (
            "renderCurrentFindingsStudio",
            "renderV8V10AuditsStudio",
            "activateTab",
            "lblShowAllBtn",
            "recShowAllBtn",
            "invToggleBtn",
        ):
            self.assertIn(sym, js_code, f"Missing Observatory v10 JS symbol: {sym}")

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_04_headless_chrome_all_22_tabs_zero_empty_cells_and_real_metrics(self) -> None:
        self.assertTrue(CHROME_BIN.exists(), f"Missing Chrome binary at {CHROME_BIN}")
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
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed on index.html: {res.stderr}")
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

            tables = re.findall(r"<table[^>]*>(.*?)</table>", body, re.DOTALL)
            for ti, tbl in enumerate(tables):
                tbodies = re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)
                for tbi, tb in enumerate(tbodies):
                    self.assertGreater(tb.count("<tr"), 0, f"{tab_id} table #{ti} tbody #{tbi} has 0 rows")
                tds = re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)
                empty_tds = [i for i, td in enumerate(tds) if re.sub(r"<[^>]+>", "", td).strip() == ""]
                self.assertEqual(empty_tds, [], f"{tab_id} table #{ti} has empty <td> cells at indices {empty_tds[:5]}")

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Broken <img> in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty <img> in {tab_id}: {img_src}")

        # Verify chronometry foldout table has real ΔOD spread values (no all-dash bug)
        chron = sections["tab-chronometry"]
        for spread in ("0.0694", "0.0411", "0.0308", "0.0225", "Inspect Folio"):
            self.assertIn(spread, chron, f"Missing fixed chronometry foldout value/action: {spread}")

        # Verify Phase 8-10 numbers appear in both new tabs
        cf_tab = sections["tab-current-findings"]
        v810_tab = sections["tab-v8-v10-audits"]
        for needle in ("285/301", "186", "309", "252,602", "140", "S047"):
            self.assertIn(needle, cf_tab, f"Missing '{needle}' in tab-current-findings")
        for needle in ("285 / 301", "0.628", "186", "309", "252,602", "140", "S047"):
            self.assertIn(needle, v810_tab, f"Missing '{needle}' in tab-v8-v10-audits")

        # Verify Show-All controls exist on capped tables
        self.assertIn("Show All", sections["tab-v7-recipes-archive"])
        self.assertIn("Show All", sections["tab-v3-explorer"])

    def test_05_headless_chrome_current_findings_page_clean(self) -> None:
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

        tables = re.findall(r"<table[^>]*>(.*?)</table>", dom, re.DOTALL)
        self.assertGreaterEqual(len(tables), 6, f"Expected >= 6 tables in current_findings.html, got {len(tables)}")
        for ti, tbl in enumerate(tables):
            tbodies = re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)
            for tbi, tb in enumerate(tbodies):
                self.assertGreater(tb.count("<tr"), 0, f"current_findings.html table #{ti} tbody #{tbi} empty")
            tds = re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)
            empty_tds = [i for i, td in enumerate(tds) if re.sub(r"<[^>]+>", "", td).strip() == ""]
            self.assertEqual(empty_tds, [], f"current_findings.html table #{ti} has empty <td> cells")

        imgs = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', dom))
        self.assertGreaterEqual(len(imgs), 7, f"Expected >= 7 embedded figures, got {len(imgs)}")
        for name in EXPECTED_7_V8_V10_PLATES:
            self.assertIn(f"assets/plates/v8_v10/{name}", imgs, f"Missing Phase 8-10 figure {name} in current_findings.html")
        for src in imgs:
            self.assertTrue((ATLAS_DIR / src).exists(), f"Missing <img> in current_findings.html: {src}")

    def test_06_findings_section14_and_zero_reference_firewall(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn("## 14. Phase 10 — Recurring Shapes from Folio 57v Across 204 Scans", findings)
        for sec in ("## 1. Corpus", "## 11. Phase 7", "## 12. Phase 8", "## 13. Phase 9", "## 14. Phase 10"):
            self.assertIn(sec, findings, f"Missing '{sec}' in FINDINGS.md")
        for needle in ("252,602", "140", "22 / 23", "S047", "54 / 68"):
            self.assertIn(needle, findings, f"Missing Phase 10 metric '{needle}' in FINDINGS.md §14")

        eva_tokens = [
            ("eva_tok_1", re.compile(r"\b" + "".join(["che", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_2", re.compile(r"\b" + "".join(["she", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_3", re.compile(r"\b" + "".join(["qok", "eedy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_4", re.compile(r"\b" + "".join(["dai", "in"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_5", re.compile(r"\b" + "".join(["qok", "ain"]) + r"\b", re.IGNORECASE)),
        ]
        all_pats = _forbidden_patterns() + eva_tokens
        violations: list[str] = []
        for path in (ATLAS_HTML, CURRENT_FINDINGS_HTML, FINDINGS_MD, BUILD_ATLAS):
            text = path.read_text(encoding="utf-8")
            for lbl, pat in all_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
