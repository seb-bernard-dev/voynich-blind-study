#!/usr/bin/env python3
"""Verification suite for Observatory v11 (23 Unwrapped Tabs, Phase 11 4-Attack Decoding Suite,
Zero Empty/Bare-Dash Table Cells, 8 Proof Plates, Standalone Current Findings Ph.1-11 & FINDINGS.md §15)."""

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
PLATES_V11_DIR = ATLAS_DIR / "assets" / "plates" / "v11"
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

EXPECTED_8_V11_PLATES = (
    "p11_ring57_glyph_alignment.png",
    "p11_ring57_alberti_and_chart_test.png",
    "p11_slot_stego_substreams.png",
    "p11_slot_stego_language_fit.png",
    "p11_nomenclator_entropy_space.png",
    "p11_abbreviation_slot_mapping.png",
    "p11_calendar_12wheel_crib_matrix.png",
    "p11_clean_recipes_formula_openers.png",
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV11(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_23_unwrapped_tabs_payload_and_zero_raw_plate_paths(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v11", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-current-findings" class="tab-panel active">', html_text)
        self.assertIn('<section id="tab-v11-decoding" class="tab-panel"></section>', html_text)

        # nav.tabs wraps cleanly with zero horizontal scroll
        nav_css = re.search(r"nav\.tabs\s*\{([^}]+)\}", html_text)
        self.assertIsNotNone(nav_css, "Missing nav.tabs CSS rule")
        self.assertIn("flex-wrap: wrap", nav_css.group(1))
        self.assertNotIn("overflow-x: auto", nav_css.group(1))

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertEqual(len(nav_buttons), 30, f"Expected exactly 30 tab buttons, got {len(nav_buttons)}")
        self.assertEqual(nav_buttons[0], "current-findings")
        self.assertEqual(nav_buttons[1], "v18-final-synthesis")
        self.assertEqual(nav_buttons[2], "v17-ink-concepts")
        self.assertEqual(nav_buttons[3], "v16-reading-truth")
        self.assertEqual(nav_buttons[4], "v15-living-machine")
        self.assertEqual(nav_buttons[5], "v14-formulary-botany")
        self.assertEqual(nav_buttons[6], "v13-layer1")
        self.assertEqual(nav_buttons[7], "v12-frontiers")
        self.assertEqual(nav_buttons[8], "v11-decoding")

        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertEqual(tuple(sections), ALL_30_TAB_IDS)

        # Verify v11 payload completeness
        self.assertIn("v11", payload, "Missing v11 top-level payload")
        v11 = payload["v11"]
        self.assertTrue(v11["ready"], "v11 payload must be ready=True")
        for key in ("ring57", "slot_stego", "nomenclator", "closed_crib", "headline"):
            self.assertIn(key, v11, f"Missing v11.{key}")
        self.assertEqual(len(v11["ring57"]["assignments"]), 17)
        self.assertEqual(len(v11["slot_stego"]["payload_decomposition"]["slot_decomposition"]), 4)
        self.assertEqual(len(v11["nomenclator"]["models_ranked"]), 15)
        self.assertEqual(len(v11["nomenclator"]["affix_table"]), 29)
        self.assertEqual(len(v11["closed_crib"]["wheels"]), 12)
        self.assertEqual(len(v11["closed_crib"]["top15_clean_lexicon"]), 15)

        # Zero un-rewritten raw data/v*/plates/ paths anywhere in atlas/index.html
        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Found un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

    def test_02_v11_plates_and_offline_quarantine(self) -> None:
        self.assertTrue(PLATES_V11_DIR.exists(), f"Missing {PLATES_V11_DIR}")
        for name in EXPECTED_8_V11_PLATES:
            p = PLATES_V11_DIR / name
            self.assertTrue(p.exists(), f"Missing v11 plate: {p}")
            self.assertGreater(p.stat().st_size, 50_000, f"Unexpectedly small v11 plate: {p}")

        for page in (ATLAS_HTML, CURRENT_FINDINGS_HTML):
            txt = page.read_text(encoding="utf-8")
            url_hits = re.findall(r"https?://[^\s\"'<>)]+", txt, re.IGNORECASE)
            disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
            self.assertEqual(disallowed, [], f"External URLs in {page.name}: {disallowed[:5]}")
            self.assertNotIn("fetch(", txt, f"fetch( detected in {page.name}")
            self.assertNotIn("XMLHttpRequest", txt, f"XMLHttpRequest detected in {page.name}")

    def test_03_inline_js_node_check(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        self.assertGreaterEqual(len(scripts), 1)
        js_code = scripts[-1]
        self.assertIn("renderV11DecodingStudio", js_code)
        self.assertIn('safeRenderTab("tab-v11-decoding", renderV11DecodingStudio)', js_code)

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_04_headless_chrome_all_23_tabs_zero_empty_or_bare_dash_cells(self) -> None:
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
                for tdi, td in enumerate(tds):
                    txt = re.sub(r"<[^>]+>", "", td).strip()
                    has_img = "<img" in td
                    self.assertFalse(txt == "" and not has_img, f"{tab_id} table #{ti} cell #{tdi} is empty")
                    self.assertNotIn(txt, BARE_DASH_VALUES, f"{tab_id} table #{ti} cell #{tdi} is bare dash '{txt}'")

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Broken <img> in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty <img> in {tab_id}: {img_src}")

        # Verify Tab 23 (tab-v11-decoding) renders all 8 v11 plates, sprites, and key verified numbers
        v11_dom = sections["tab-v11-decoding"]
        for name in EXPECTED_8_V11_PLATES:
            self.assertIn(f"assets/plates/v11/{name}", v11_dom, f"Missing plate {name} in tab-v11-decoding")
        self.assertIn("assets/glyphs_v3/G01.png", v11_dom)
        for needle in (
            "0.8040",
            "G13+G04",
            "0.5221",
            "1734.7",
            "Medial Nucleus Slot",
            "Multi-Slot Synergy",
            "E3_ROM",
            "39.3%",
            "5.70",
            "72.4%",
            "bp-",
            "bs-",
            "hp-",
            "CR086",
        ):
            self.assertIn(needle, v11_dom, f"Missing '{needle}' in rendered tab-v11-decoding")

        # Verify tab-current-findings reflects Phases 1-16 (preserving all Phase 11 metrics)
        cf_dom = sections["tab-current-findings"]
        for needle in ("Phases 1–18", "0.8040", "1734.7", "5.70", "72.4%", "Phase 11.4"):
            self.assertIn(needle, cf_dom, f"Missing '{needle}' in rendered tab-current-findings")

    def test_05_headless_chrome_current_findings_page_ph1_11_clean(self) -> None:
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
        for needle in ("0.8040", "1734.7", "39.3%", "5.70", "72.4%", "bp-"):
            self.assertIn(needle, dom, f"Missing Phase 11 metric '{needle}' in current_findings.html")

        tables = re.findall(r"<table[^>]*>(.*?)</table>", dom, re.DOTALL)
        self.assertGreaterEqual(len(tables), 8, f"Expected >= 8 tables in current_findings.html, got {len(tables)}")
        for ti, tbl in enumerate(tables):
            for tbi, tb in enumerate(re.findall(r"<tbody[^>]*>(.*?)</tbody>", tbl, re.DOTALL)):
                self.assertGreater(tb.count("<tr"), 0, f"current_findings.html table #{ti} tbody #{tbi} empty")
            for tdi, td in enumerate(re.findall(r"<td[^>]*>(.*?)</td>", tbl, re.DOTALL)):
                txt = re.sub(r"<[^>]+>", "", td).strip()
                self.assertNotEqual(txt, "", f"current_findings.html table #{ti} cell #{tdi} empty")
                self.assertNotIn(txt, BARE_DASH_VALUES, f"current_findings.html table #{ti} cell #{tdi} bare dash '{txt}'")

        imgs = set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', dom))
        self.assertGreaterEqual(len(imgs), 11, f"Expected >= 11 embedded figures in current_findings.html, got {len(imgs)}")
        for src in imgs:
            self.assertTrue((ATLAS_DIR / src).exists(), f"Missing <img> in current_findings.html: {src}")

    def test_06_findings_section15_and_zero_reference_firewall(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn(
            "## 15. Phase 11 — Folio 57v Key-Ring Rosetta, Single-Slot Steganography, ~1500 Nomenclator & Closed-Set Crib Decoding",
            findings,
        )
        # Ensure sections 1-14 remain intact
        for sec in ("## 1. Corpus", "## 10. Phase 6", "## 11. Phase 7", "## 12. Phase 8", "## 13. Phase 9", "## 14. Phase 10"):
            self.assertIn(sec, findings, f"Missing '{sec}' in FINDINGS.md")
        for needle in ("0.8040", "G13(f)+G04(o)", "+0.5221", "+1,734.7", "39.3%", "5.70×", "72.4%", "182 / 324", "bp-"):
            self.assertIn(needle, findings, f"Missing Phase 11 metric '{needle}' in FINDINGS.md §15")

        eva_tokens = [
            ("eva_tok_1", re.compile(r"\b" + "".join(["che", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_2", re.compile(r"\b" + "".join(["she", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_3", re.compile(r"\b" + "".join(["qok", "eedy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_4", re.compile(r"\b" + "".join(["dai", "in"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_5", re.compile(r"\b" + "".join(["qok", "ain"]) + r"\b", re.IGNORECASE)),
        ]
        all_pats = _forbidden_patterns() + eva_tokens
        violations: list[str] = []
        for path in (ATLAS_HTML, CURRENT_FINDINGS_HTML, FINDINGS_MD, BUILD_ATLAS, Path(__file__)):
            text = path.read_text(encoding="utf-8")
            for lbl, pat in all_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
