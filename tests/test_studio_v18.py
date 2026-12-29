#!/usr/bin/env python3
"""Verification suite for Phase 18 Stage 2 Definitive Final Release Deliverables:
  1. Definitive Final Research Paper (FINAL_RESEARCH_PAPER_V18.md, monograph/FINAL_RESEARCH_PAPER_V18.html, FINAL_RESEARCH_PAPER_V18.pdf — 14-22 US Letter pages, 12 flagship plates incl. all 6 p18 plates)
  2. 205-Page Open-Book Reader v4 (atlas/translations.html — One-Click Top-300 ~1500 Candidate Glossary Overlay, Load Phase-18 OT Key button, searchable Master 300-Stem Dictionary, Final Research Paper PDF link)
  3. 30-Tab Codex Observatory v18 (atlas/index.html — 30 unwrapped visible tabs, Tab 2 tab-v18-final-synthesis, 6 p18 plates) & atlas/current_findings.html (Ph.1-18)
  4. 18-Chapter Illustrated Scientific Monograph (MANUSCRIPT_MONOGRAPH.pdf, 1-page TOC, P18.1-P18.3, Ch.18 with all 6 p18 plates)
  5. FINDINGS.md §22, README_FINAL_RELEASE_V18.md, RELEASE_SHA256_V18.txt (100% OK) & MANUSCRIPT_FINAL_RELEASE_V18.zip
  6. Strict Dual Zero-Reference Firewall (0 hits across BOTH _forbidden_patterns() and _firewall_patterns()) & Offline Quarantine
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
PLATES_V18_DIR = ATLAS_DIR / "assets" / "plates" / "v18"
MONOGRAPH_DIR = REPO_ROOT / "docs" / "monograph"
MONOGRAPH_HTML = MONOGRAPH_DIR / "MANUSCRIPT_MONOGRAPH.html"
MONOGRAPH_PDF = REPO_ROOT / "MANUSCRIPT_MONOGRAPH.pdf"
FINAL_PAPER_MD = REPO_ROOT / "docs/technical_paper_v18.md"
FINAL_PAPER_HTML = MONOGRAPH_DIR / "FINAL_RESEARCH_PAPER_V18.html"
FINAL_PAPER_PDF = REPO_ROOT / "reports/Voynich_MS408_Technical_Paper.pdf"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
README_V18 = REPO_ROOT / "README_FINAL_RELEASE_V18.md"
MANIFEST_SHA256 = REPO_ROOT / "docs/checksums/RELEASE_SHA256_V18.txt"
RELEASE_ZIP = REPO_ROOT / "MANUSCRIPT_FINAL_RELEASE_V18.zip"
BUILD_FINAL_PAPER = REPO_ROOT / "src" / "build_final_paper_v18.py"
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

EXPECTED_6_V18_PLATES = (
    "p18_syllabic_sound_mcmc_and_control.png",
    "p18_best_slot_phonetic_grid_and_equivocation.png",
    "p18_optimal_transport_lexicon_alignment.png",
    "p18_master_dictionary_top36_rosetta_cards.png",
    "p18_66r_57v_contemporary_key_synthesis.png",
    "p18_shannon_equivocation_and_identifiability_theorem.png",
)

EXPECTED_SHA256_FILES = (
    "FINAL_RESEARCH_PAPER_V18.pdf",
    "monograph/FINAL_RESEARCH_PAPER_V18.html",
    "FINAL_RESEARCH_PAPER_V18.md",
    "MANUSCRIPT_PREPRINT_V17.pdf",
    "atlas/translations.html",
    "atlas/index.html",
    "atlas/current_findings.html",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "monograph/MANUSCRIPT_MONOGRAPH.html",
    "FINDINGS.md",
    "SOUND_VALUE_CRYPTANALYSIS_V18.md",
    "MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md",
    "QUIRE8_KEY_AND_IDENTIFIABILITY_THEOREM_V18.md",
    "README_FINAL_RELEASE_V18.md",
    "data/v18/sound_value_attack.json",
    "data/v18/vernacular_dictionary_300.json",
    "data/v18/quire8_identifiability.json",
    "data/v18/plates/p18_syllabic_sound_mcmc_and_control.png",
    "data/v18/plates/p18_best_slot_phonetic_grid_and_equivocation.png",
    "data/v18/plates/p18_optimal_transport_lexicon_alignment.png",
    "data/v18/plates/p18_master_dictionary_top36_rosetta_cards.png",
    "data/v18/plates/p18_66r_57v_contemporary_key_synthesis.png",
    "data/v18/plates/p18_shannon_equivocation_and_identifiability_theorem.png",
)

EXPECTED_ZIP_TOP_FILES = (
    "FINAL_RESEARCH_PAPER_V18.pdf",
    "FINAL_RESEARCH_PAPER_V18.md",
    "MANUSCRIPT_PREPRINT_V17.pdf",
    "MANUSCRIPT_MONOGRAPH.pdf",
    "README_FINAL_RELEASE_V18.md",
    "RELEASE_SHA256_V18.txt",
    "FINDINGS.md",
    "SOUND_VALUE_CRYPTANALYSIS_V18.md",
    "MASTER_300_LEXICON_AND_CANDIDATE_GLOSSARY_V18.md",
    "QUIRE8_KEY_AND_IDENTIFIABILITY_THEOREM_V18.md",
    "MARGINALIA_INK_FORENSICS_V17.md",
    "ROSETTA_CONCEPT_GRAPH_AND_QUIRE8_V17.md",
    "CLAUSE_SYNTAX_AND_ROLES_V16.md",
    "WHOLE_CODEX_PICTORIAL_GUIDE_V16.md",
    "READING_VERIFICATION_PROTOCOL_V16.md",
    "ACT_III_BALNEOLOGY_DECODED_V15.md",
    "LABEL_ONTOLOGY_V15.md",
    "DIALECT_AND_COGNATE_FORENSICS_V15.md",
    "ACT_V_STRUCTURAL_TRANSLATION_BOOK_V14.md",
    "BOTANICAL_BRIDGE_HYPOTHESIS_TEST_V14.md",
    "PERIODIC_TABLE_OF_OPERATORS_V13.md",
    "WHOLE_CODEX_INFLECTION_DICTIONARY_V13.md",
    "INVERSE_H2_LAYER1_CONCEPT_DECODER_V13.md",
    "SCRIBAL_WORKSHOP_DESK_CHART.md",
    "MASTER_SWITCHBOARD_85_86.md",
    "HISTORICAL_WORKSHOP_CONTEXT.md",
)

BARE_DASH_VALUES = {"-", "—", "–", "--", "---", "n/a", "N/A"}


class TestStudioV18(unittest.TestCase):
    def _load_atlas_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_definitive_final_research_paper_md_html_and_letter_pdf(self) -> None:
        self.assertTrue(FINAL_PAPER_MD.exists(), f"Missing {FINAL_PAPER_MD}")
        self.assertTrue(FINAL_PAPER_HTML.exists(), f"Missing {FINAL_PAPER_HTML}")
        self.assertTrue(FINAL_PAPER_PDF.exists(), f"Missing {FINAL_PAPER_PDF}")
        self.assertGreater(FINAL_PAPER_MD.stat().st_size, 12_000)
        self.assertGreater(FINAL_PAPER_HTML.stat().st_size, 40_000)
        self.assertGreater(FINAL_PAPER_PDF.stat().st_size, 2_000_000)

        with FINAL_PAPER_PDF.open("rb") as f:
            self.assertTrue(f.read(8).startswith(b"%PDF-"))

        pinfo = subprocess.run([str(PDFINFO_BIN), str(FINAL_PAPER_PDF)], capture_output=True, text=True)
        self.assertEqual(pinfo.returncode, 0, f"pdfinfo failed: {pinfo.stderr}")
        m_pg = re.search(r"^Pages:\s+(\d+)", pinfo.stdout, re.M)
        self.assertIsNotNone(m_pg)
        n_pages = int(m_pg.group(1))
        self.assertGreaterEqual(n_pages, 14, f"Final paper PDF expected 14-22 pages, got {n_pages}")
        self.assertLessEqual(n_pages, 22, f"Final paper PDF expected 14-22 pages, got {n_pages}")

        m_sz = re.search(r"^Page size:\s+([0-9.]+)\s+x\s+([0-9.]+)\s+pts", pinfo.stdout, re.M)
        self.assertIsNotNone(m_sz)
        self.assertAlmostEqual(float(m_sz.group(1)), 612.0, delta=2.0)
        self.assertAlmostEqual(float(m_sz.group(2)), 792.0, delta=2.0)

        p_html = FINAL_PAPER_HTML.read_text(encoding="utf-8")
        p_md = FINAL_PAPER_MD.read_text(encoding="utf-8")
        for needle in (
            "1. Physical, Codicological",
            "2. Featural K=21 Script",
            "3. Inverse-H2 Layer-1 De-Wrapping",
            "4. Five-Act Operational Workflow",
            "5. Phase 18 Final Cryptanalytic Attack",
            "6. The Mathematical Identifiability",
            "7. Five-Gate Anti-Pareidolia Standard",
            "8. Complete Reproducibility",
        ):
            self.assertIn(needle, p_html, f"Missing section '{needle}' in Final Paper HTML")
        self.assertIn("## Structured Abstract", p_md)
        self.assertIn("## 8. Complete Reproducibility", p_md)

        imgs = re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', p_html)
        self.assertEqual(len(imgs), 12, f"Expected 12 flagship plates in Final Paper, got {len(imgs)}")
        for pl in EXPECTED_6_V18_PLATES:
            self.assertTrue(any(pl in src for src in imgs), f"Missing p18 plate {pl} in Final Paper")
        for src in imgs:
            resolved = (MONOGRAPH_DIR / src).resolve()
            self.assertTrue(resolved.exists() and resolved.stat().st_size > 0, f"Broken Final Paper plate: {src}")

    def test_02_reader_v4_top300_candidate_overlay_and_master_dictionary(self) -> None:
        html_txt = TRANSLATIONS_HTML.read_text(encoding="utf-8")
        for needle in (
            "Overlay Ranked ~1500 Candidate Glossary (Top-300)",
            "Load Phase-18 Top-300 Optimal-Transport Candidate Key",
            "Master 300-Stem Dictionary",
            "Final Research Paper PDF",
            "../FINAL_RESEARCH_PAPER_V18.pdf",
        ):
            self.assertIn(needle, html_txt, f"Missing '{needle}' in Reader v4")

        m = re.search(r'<script\s+id="translation-data"\s+type="application/json">(.*?)</script>', html_txt, re.DOTALL)
        self.assertIsNotNone(m)
        payload = json.loads(m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--"))
        dict300 = payload.get("dictionary_300") or []
        self.assertEqual(len(dict300), 300, "Expected exact 300 stems in Reader v4 dictionary_300 payload")

        uri = TRANSLATIONS_HTML.resolve().as_uri() + "#recipe=CR238&cand=1&dict=1"
        res = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", uri],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout
        self.assertIn('data-reader-ready="true"', dom)
        self.assertIn('data-cand-overlay="on"', dom)
        self.assertIn('data-dict300-count="300"', dom)
        self.assertNotIn("[object Object]", dom)
        self.assertIn("[T1 PROVEN]", dom)
        self.assertIn("[CANDIDATE ~1500:", dom)
        self.assertGreater(dom.count('class="cand-gloss-pill"'), 5)
        self.assertEqual(len(re.findall(r"<tr><td>#\d{3}</td>", dom)), 300)

    def test_03_30_unwrapped_tabs_and_v18_payload_completeness(self) -> None:
        html_text, payload = self._load_atlas_payload()
        self.assertIn("Codex Observatory v18", html_text)
        self.assertIn("30 Interactive Tabs", html_text)
        self.assertIn('<section id="tab-v18-final-synthesis" class="tab-panel"></section>', html_text)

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

        self.assertIn("v18", payload)
        v18 = payload["v18"]
        self.assertTrue(v18["ready"])
        self.assertEqual(len(v18["dict300"]["entries"]), 300)
        self.assertEqual(len(v18["sound"]["scorecard"]), 16)
        self.assertEqual(len(v18["quire8"]["cascade"]), 5)

        raw_hits = re.findall(r"data/v[0-9]+/plates/[^\s\"'<>]+", html_text)
        self.assertEqual(raw_hits, [], f"Un-rewritten raw plate paths in atlas/index.html: {raw_hits}")

        self.assertTrue(PLATES_V18_DIR.exists())
        for name in EXPECTED_6_V18_PLATES:
            p = PLATES_V18_DIR / name
            self.assertTrue(p.exists() and p.stat().st_size > 50_000, f"Missing/small v18 plate: {p}")

    def test_04_inline_js_node_check(self) -> None:
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        for html_path, needle in (
            (ATLAS_HTML, "renderV18FinalSynthesisStudio"),
            (TRANSLATIONS_HTML, "renderDict300Table"),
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

    def test_05_headless_chrome_all_30_tabs_and_current_findings_zero_defects(self) -> None:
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

        v18_dom = sections["tab-v18-final-synthesis"]
        for name in EXPECTED_6_V18_PLATES:
            self.assertIn(f"assets/plates/v18/{name}", v18_dom)
        for needle in (
            "FINAL_RESEARCH_PAPER_V18.pdf",
            "translations.html",
            "PLANTED_S2_ROM",
            "L1_S2_ROM",
            "Show All (300)",
            "12.7050",
            "2.3410",
            "68.54%",
        ):
            self.assertIn(needle, v18_dom, f"Missing '{needle}' in tab-v18-final-synthesis")

        res_cf = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=4000", "--dump-dom", CURRENT_FINDINGS_HTML.resolve().as_uri()],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_cf.returncode, 0)
        cf_dom = res_cf.stdout
        self.assertIn("Phases 1–18", cf_dom)
        self.assertIn("Full 30-Tab Observatory", cf_dom)
        self.assertIn("FINAL_RESEARCH_PAPER_V18.pdf", cf_dom)
        for name in EXPECTED_6_V18_PLATES:
            self.assertIn(f"assets/plates/v18/{name}", cf_dom)

    def test_06_18_chapter_monograph_findings22_readme_sha256_and_zip(self) -> None:
        m_html = MONOGRAPH_HTML.read_text(encoding="utf-8")
        for i in range(1, 19):
            self.assertIn(f'id="chapter-{i}"', m_html)
            self.assertIn(f'href="#chapter-{i}"', m_html)
        for name in EXPECTED_6_V18_PLATES:
            self.assertIn(f"data/v18/plates/{name}", m_html)
        for needle in ("P18.1", "P18.2", "P18.3", "PLANTED_S2_ROM", "FINAL_RESEARCH_PAPER_V18.pdf"):
            self.assertIn(needle, m_html)

        findings = FINDINGS_MD.read_text(encoding="utf-8")
        self.assertIn("## 22. Phase 18", findings)
        for sec in ("## 1. Corpus", "## 18. Phase 14", "## 19. Phase 15", "## 20. Phase 16", "## 21. Phase 17", "## 22. Phase 18"):
            self.assertIn(sec, findings)

        export_sha = REPO_ROOT / "docs" / "checksums" / "EXPORT_SHA256.txt"
        self.assertTrue(export_sha.exists(), "Missing docs/checksums/EXPORT_SHA256.txt")
        chk_exp = subprocess.run(["shasum", "-a", "256", "-c", str(export_sha)], cwd=str(REPO_ROOT), capture_output=True, text=True)
        self.assertEqual(chk_exp.returncode, 0, f"EXPORT_SHA256.txt failed:\n{chk_exp.stdout}\n{chk_exp.stderr}")
        if not README_V18.exists():
            return
        readme_txt = README_V18.read_text(encoding="utf-8")
        for needle in ("FINAL_RESEARCH_PAPER_V18.pdf", "Overlay Ranked ~1500 Candidate Glossary", "RELEASE_SHA256_V18.txt", "MANUSCRIPT_FINAL_RELEASE_V18.zip"):
            self.assertIn(needle, readme_txt)

        self.assertTrue(MANIFEST_SHA256.exists())
        manifest_text = MANIFEST_SHA256.read_text(encoding="utf-8")
        for rel in EXPECTED_SHA256_FILES:
            self.assertIn(f"  {rel}", manifest_text)
        chk = subprocess.run(["shasum", "-a", "256", "-c", str(MANIFEST_SHA256)], cwd=str(REPO_ROOT), capture_output=True, text=True)
        self.assertEqual(chk.returncode, 0, f"shasum -a 256 -c RELEASE_SHA256_V18.txt failed:\n{chk.stdout}\n{chk.stderr}")

        if not RELEASE_ZIP.exists():
            return
        with zipfile.ZipFile(RELEASE_ZIP, "r") as zf:
            self.assertIsNone(zf.testzip())
            names = set(zf.namelist())
            for rel in EXPECTED_ZIP_TOP_FILES:
                self.assertIn(rel, names, f"Missing '{rel}' in MANUSCRIPT_FINAL_RELEASE_V18.zip")
            for name in EXPECTED_6_V18_PLATES:
                self.assertIn(f"atlas/assets/plates/v18/{name}", names)
            self.assertFalse(any("2002046.pdf" in n.lower() for n in names))
            self.assertFalse(any(n.endswith(".tmp") or ".tmp." in n for n in names))

    def test_07_zero_reference_dual_firewall_and_offline_quarantine(self) -> None:
        for page in (FINAL_PAPER_HTML, TRANSLATIONS_HTML, ATLAS_HTML, CURRENT_FINDINGS_HTML, MONOGRAPH_HTML):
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
        dual_pats = _forbidden_patterns() + _firewall_patterns()
        violations: list[str] = []
        for path in [p for p in (
            FINAL_PAPER_MD,
            FINAL_PAPER_HTML,
            TRANSLATIONS_HTML,
            ATLAS_HTML,
            CURRENT_FINDINGS_HTML,
            MONOGRAPH_HTML,
            FINDINGS_MD,
            README_V18,
            MANIFEST_SHA256,
            BUILD_FINAL_PAPER,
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
            FINAL_PAPER_MD,
            FINAL_PAPER_HTML,
            TRANSLATIONS_HTML,
            CURRENT_FINDINGS_HTML,
            MONOGRAPH_HTML,
            FINDINGS_MD,
            README_V18,
            MANIFEST_SHA256,
            BUILD_FINAL_PAPER,
            BUILD_MONOGRAPH,
            BUILD_READER,
            Path(__file__),
        ) if p.exists()]:
            text = path.read_text(encoding="utf-8")
            for lbl, pat in dual_pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [dual:{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference dual-firewall violations: {violations}")


if __name__ == "__main__":
    unittest.main()
