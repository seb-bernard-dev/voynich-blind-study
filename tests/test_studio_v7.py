#!/usr/bin/env python3
"""Verification suite for Offline Codex Observatory v7 (20 Tabs), Monograph v7 (10 Chapters), and FINDINGS.md §11."""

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
V7_DATA = REPO_ROOT / "data" / "v7"
V7_PLATES_SRC = V7_DATA / "plates"
V7_PLATES_DST = ATLAS_DIR / "assets" / "plates" / "v7"
MONOGRAPH_HTML = REPO_ROOT / "docs" / "monograph" / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
CAPSTONE_MD = REPO_ROOT / "docs/phase_notes/THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md"
BUILD_ATLAS = REPO_ROOT / "src" / "build_atlas.py"
BUILD_MONOGRAPH = REPO_ROOT / "src" / "build_monograph.py"
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

ALL_20_TAB_IDS = (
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

EXPECTED_12_V7_PLATES = (
    "archive_apothecary_vessel_and_crossbow_typology.png",
    "archive_architectural_merlon_and_turret_forensics.png",
    "archive_sister_manuscript_hunting_protocol.png",
    "canon_act5_star_segmentation_overview.png",
    "canon_protocol_families_and_provenance.png",
    "canon_recipe_slot_grammar_alignment.png",
    "ghost_excision_boundary_forensics.png",
    "ghost_flanking_gutter_and_offset_audit.png",
    "ghost_orphan_stem_tomography_map.png",
    "tax_botanical_jar_feature_atlas.png",
    "tax_desk_chart_visual_locks.png",
    "tax_label_patch_grounding.png",
)


class TestObservatoryV7Studio(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_all_20_tabs_present_and_zero_drop(self) -> None:
        html_text, payload = self._load_payload()
        for ver in ("Codex Observatory v7", "Codex Observatory v6", "Codex Observatory v5", "Codex Observatory v4", "Codex Observatory v3"):
            self.assertIn(ver, html_text, f"Missing version marker: {ver}")

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertGreaterEqual(len(nav_buttons), 20, f"Expected >= 20 tab buttons in #tab-nav, got {len(nav_buttons)}")

        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertGreaterEqual(len(sections), 20, f"Expected >= 20 tab-panel sections, got {len(sections)}")
        for tab_id in ALL_20_TAB_IDS:
            self.assertIn(tab_id, sections, f"Missing tab panel {tab_id}")

        self.assertIn("v7", payload, "Missing v7 top-level payload")
        self.assertTrue(payload["v7"]["ready"], "v7 payload must be ready=True")

    def test_02_v7_payload_parity_across_all_4_frontiers(self) -> None:
        _, payload = self._load_payload()
        v7 = payload["v7"]

        vt = v7["visual_taxonomy"]
        self.assertEqual(vt["headline_verdict"]["macro_205_sig_pairs"], 9)
        self.assertEqual(vt["headline_verdict"]["stratified_205_sig_pairs"], 0)
        self.assertEqual(len(vt["desk_chart_blocks_meta"]), 18)
        self.assertEqual(len(vt["permutation_test_families"]), 13)

        gf = v7["ghost_folios"]
        self.assertEqual(gf["accounting_ledger"]["missing_folio_count"], 14)
        self.assertEqual(len(gf["excision_sites"]), 6)
        self.assertEqual(gf["boundary_permutation_proof"]["n_significant_fdr_005"], 7)

        rc = v7["star_recipe_canon"]
        self.assertEqual(rc["summary"]["n_words_total"], 10_094)
        self.assertGreaterEqual(rc["summary"]["n_entries"], 250)
        self.assertEqual(len(rc["recipes"]), rc["summary"]["n_entries"])

        ad = v7["archival_dossier"]
        self.assertEqual(len(ad["regional_milieu_tournament"]["rankings"]), 6)
        self.assertEqual(ad["regional_milieu_tournament"]["rankings"][0]["milieu_id"], "M1")
        self.assertGreaterEqual(len(ad["authentication_protocol_60s"]["track_1_lost_1page_desk_chart"]["checkpoints"]), 5)

    def test_03_all_12_v7_plates_packaged_nonblank_and_resolved(self) -> None:
        src_plates = sorted(p.name for p in V7_PLATES_SRC.glob("*.png"))
        self.assertEqual(tuple(src_plates), EXPECTED_12_V7_PLATES)
        for name in EXPECTED_12_V7_PLATES:
            dst = V7_PLATES_DST / name
            self.assertTrue(dst.exists(), f"Missing copied v7 plate: {dst}")
            self.assertGreater(dst.stat().st_size, 50_000, f"v7 plate looks blank/truncated: {dst} ({dst.stat().st_size} B)")

        _, payload = self._load_payload()
        v7_refs = payload["plates"].get("v7") or []
        self.assertEqual(len(v7_refs), 12)
        for ref in v7_refs:
            self.assertTrue((ATLAS_DIR / ref["path"]).exists(), f"Broken v7 plate ref: {ref['path']}")

    def test_04_inline_js_node_syntax_and_interactive_symbols(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        self.assertGreaterEqual(len(scripts), 1)
        js_code = scripts[-1]

        for sym in (
            "renderV7TaxonomyGhostsStudio",
            "renderV7RecipesArchiveStudio",
            "window.__v7TaxState",
            "window.__v7RecipeState",
            "Desk-Chart Visual-Taxonomic Grounding Explorer",
            "Tomographic Inspector",
            "Formulary Browser",
            "Archival Hunting Dossier",
        ):
            self.assertIn(sym, js_code, f"Missing Phase 7 interactive JS symbol: {sym}")

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_05_headless_chrome_live_dom_all_20_tabs_populated(self) -> None:
        self.assertTrue(CHROME_BIN.exists(), f"Missing Google Chrome binary at {CHROME_BIN}")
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
        self.assertEqual(res.returncode, 0, f"Headless Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout

        self.assertIn('data-render-errors="0"', dom, "Observatory v7 reported non-zero JS render errors")
        m_tabs = re.search(r'data-tabs-rendered="(\d+)"', dom)
        self.assertIsNotNone(m_tabs, "Missing data-tabs-rendered attribute on <body>")
        self.assertGreaterEqual(int(m_tabs.group(1)), 20, f"Expected >= 20 tabs rendered, got {m_tabs.group(1)}")

        sections = {
            m.group(1): m.group(2)
            for m in re.finditer(
                r'<section\b[^>]*\bid="(tab-[^"]+)"[^>]*>(.*?)</section>',
                dom,
                re.DOTALL,
            )
        }
        self.assertTrue(set(ALL_20_TAB_IDS).issubset(set(sections.keys())), f"Missing Phase 1-7 tabs: {set(ALL_20_TAB_IDS) - set(sections.keys())}")

        for tab_id in ALL_20_TAB_IDS:
            body = sections[tab_id]
            self.assertGreater(len(body), 1500, f"Rendered section {tab_id} is too short ({len(body)} chars)")
            card_count = len(re.findall(r'class="[^"]*\bcard\b', body))
            self.assertGreaterEqual(card_count, 1, f"Rendered section {tab_id} has 0 .card blocks")
            self.assertNotIn("Awaiting", body, f"Rendered section {tab_id} contains 'Awaiting' placeholder")
            self.assertNotIn("Dataset Missing", body, f"Rendered section {tab_id} contains missing-dataset fallback")
            self.assertNotIn("Render error in ", body, f"Rendered section {tab_id} caught a JS error")

            for idx, tb in enumerate(re.findall(r"<tbody[^>]*>(.*?)</tbody>", body, re.DOTALL)):
                self.assertGreater(tb.count("<tr"), 0, f"Rendered section {tab_id} tbody #{idx} has 0 rows")

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Missing rendered <img> asset in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty rendered <img> asset in {tab_id}: {img_src}")

    def test_06_findings_section11_capstone_banner_and_monograph_ch9_ch10(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn(
            "## 11. Phase 7 — Visual-Taxonomic Desk-Chart Grounding, 14 Ghost-Folio Tomography, 306 Star-Recipe Canon & Archival Dossier",
            findings,
        )
        for needle in ("B_R05", "Tall_Core", "7 / 7", "10,094", "96.88%", "M1"):
            self.assertIn(needle, findings, f"Missing Phase 7 metric '{needle}' in FINDINGS.md §11")

        cap_top = CAPSTONE_MD.read_text(encoding="utf-8")[:2800]
        for doc in (
            "VISUAL_TAXONOMY_OF_THE_DESK_CHART.md",
            "EXCISED_GHOST_FOLIOS_TOMOGRAPHY.md",
            "ACT_V_306_STAR_RECIPE_CANON.md",
            "ARCHIVAL_HUNTING_DOSSIER_1450_1520.md",
            "Codex Observatory v7",
        ):
            self.assertIn(doc, cap_top, f"Missing '{doc}' in Capstone Navigation Banner")

        mono_html = MONOGRAPH_HTML.read_text(encoding="utf-8")
        for sec_id in ("chapter-9", "chapter-10"):
            self.assertIn(f'id="{sec_id}"', mono_html, f"Missing {sec_id} in Monograph HTML")
        if MONOGRAPH_PDF.exists():
            self.assertGreater(MONOGRAPH_PDF.stat().st_size, 5_000_000)

    def test_07_zero_reference_firewall_clean(self) -> None:
        eva_tokens = [
            ("eva_tok_1", re.compile(r"\b" + "".join(["che", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_2", re.compile(r"\b" + "".join(["she", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_3", re.compile(r"\b" + "".join(["qok", "eedy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_4", re.compile(r"\b" + "".join(["dai", "in"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_5", re.compile(r"\b" + "".join(["qok", "ain"]) + r"\b", re.IGNORECASE)),
        ]
        atlas_pats = _forbidden_patterns() + eva_tokens
        mono_pats = _forbidden_patterns() + _firewall_patterns()
        violations: list[str] = []
        for path in (ATLAS_HTML, FINDINGS_MD, CAPSTONE_MD, BUILD_ATLAS):
            txt = path.read_text(encoding="utf-8")
            for lbl, pat in atlas_pats:
                m = pat.search(txt)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        for path in (MONOGRAPH_HTML, BUILD_MONOGRAPH):
            txt = path.read_text(encoding="utf-8")
            for lbl, pat in mono_pats:
                m = pat.search(txt)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
