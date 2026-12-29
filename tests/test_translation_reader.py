#!/usr/bin/env python3
"""Verification suite for the standalone Whole-Codex 205-Page Pictorial Translation Reader
(atlas/translations.html) and its Observatory integration in atlas/index.html & atlas/current_findings.html."""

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
TRANSLATIONS_HTML = ATLAS_DIR / "translations.html"
ATLAS_HTML = ATLAS_DIR / "index.html"
CURRENT_FINDINGS_HTML = ATLAS_DIR / "current_findings.html"
BUILD_READER = REPO_ROOT / "src" / "build_translation_reader.py"
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


class TestTranslationReader(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html = TRANSLATIONS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="translation-data"\s+type="application/json">(.*?)</script>', html, re.DOTALL)
        self.assertIsNotNone(m, "Embedded translation-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html, json.loads(raw)

    def test_01_outputs_exist_offline_clean_and_firewall(self) -> None:
        self.assertTrue(TRANSLATIONS_HTML.exists(), f"Missing {TRANSLATIONS_HTML}")
        self.assertGreater(TRANSLATIONS_HTML.stat().st_size, 2_000_000, "atlas/translations.html unexpectedly small")

        html = TRANSLATIONS_HTML.read_text(encoding="utf-8")
        urls = re.findall(r"(?:https?://[^\s\"'<>)]+|//(?:cdn|fonts|unpkg|jsdelivr|cdnjs)[^\s\"'<>)]+)", html, re.I)
        disallowed = [u for u in urls if u.lower() != "http://www.w3.org/2000/svg"]
        self.assertEqual(disallowed, [], f"External URLs found in translations.html: {disallowed[:5]}")
        self.assertNotIn("fetch(", html, "translations.html must not use fetch()")
        self.assertNotIn("XMLHttpRequest", html, "translations.html must not use XMLHttpRequest")

        pats = _forbidden_patterns() + _firewall_patterns()
        violations: list[str] = []
        for path in (BUILD_READER, TRANSLATIONS_HTML, Path(__file__)):
            text = path.read_text(encoding="utf-8")
            for lbl, pat in pats:
                m = pat.search(text)
                if m:
                    violations.append(f"{path.name} [{lbl}]: '{m.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference firewall violations: {violations}")

    def test_02_embedded_data_all_6_acts_205_scans_and_assets(self) -> None:
        _html, payload = self._load_payload()
        recipes = payload["recipes"]
        folios = payload["folios"]
        self.assertEqual(len(recipes), 324)
        self.assertEqual(sum(1 for r in recipes if r.get("is_flagship")), 30)
        self.assertEqual(len(folios), 205)

        act_counts: dict[str, int] = {}
        for f in folios:
            act_counts[f["act_id"]] = act_counts.get(f["act_id"], 0) + 1
        self.assertEqual(
            act_counts,
            {
                "ACT_I_BOTANICAL": 111,
                "ACT_II_WHEELS": 21,
                "ACT_III_BATHS": 20,
                "SWITCHBOARD_85_86": 4,
                "ACT_IV_PHARMACY": 24,
                "ACT_V_FORMULARY": 25,
            },
        )
        self.assertEqual(sum(len((f.get("balneo") or {}).get("paragraphs") or []) for f in folios), 188)

        for sid in ("S120", "S207", "S208"):
            fk = next((f for f in folios if f["scan_id"] == sid), None)
            self.assertIsNotNone(fk, f"Missing special key {sid}")
            self.assertIn("special_key", fk)

        cr238 = next((r for r in recipes if r["id"] == "CR238"), None)
        self.assertIsNotNone(cr238, "Missing flagship CR238")
        self.assertEqual(len(cr238.get("tokens") or []), 41)
        self.assertGreaterEqual(len(cr238.get("steps") or []), 3)

        for r in recipes:
            self.assertTrue(r["thumb"] and (ATLAS_DIR / r["thumb"]).exists(), f"Thumb missing for {r['id']}")
            self.assertTrue(r["mini_crop"] and (ATLAS_DIR / r["mini_crop"]).exists(), f"Mini-crop missing for {r['id']}")
        for f in folios:
            self.assertTrue(f["thumb"] and (ATLAS_DIR / f["thumb"]).exists(), f"Thumb missing for {f['scan_id']}")
            self.assertTrue(f["mini_crop"] and (ATLAS_DIR / f["mini_crop"]).exists(), f"Mini-crop missing for {f['scan_id']}")
        for gid in payload["gid_to_symbol"]:
            gp = ATLAS_DIR / "assets" / "glyphs_v3" / f"{gid}.png"
            self.assertTrue(gp.exists() and gp.stat().st_size > 0, f"Missing glyph sprite: {gp}")

    def test_03_inline_js_node_check(self) -> None:
        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        for html_path in (TRANSLATIONS_HTML, ATLAS_HTML):
            text = html_path.read_text(encoding="utf-8")
            scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', text, re.S)
            self.assertGreater(len(scripts), 0, f"No inline JS found in {html_path.name}")
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
                tf.write(scripts[-1])
                tmp_js = Path(tf.name)
            try:
                res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, f"node --check failed on {html_path.name}: {res.stderr}")
            finally:
                tmp_js.unlink(missing_ok=True)

    def test_04_headless_chrome_pictorial_and_interlinear_modes(self) -> None:
        self.assertTrue(CHROME_BIN.exists(), f"Chrome binary not found at {CHROME_BIN}")
        base_uri = TRANSLATIONS_HTML.resolve().as_uri()

        # 1. Default view -> Pictorial Step-by-Step Mode on Flagship CR238 (Folio 113r)
        res = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", base_uri],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res.returncode, 0, f"Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout
        self.assertIn('data-reader-ready="true"', dom)
        self.assertIn('data-recipes-count="324"', dom)
        self.assertIn('data-folios-count="205"', dom)
        self.assertIn('data-reading-mode="pictorial"', dom)
        self.assertNotIn("[object Object]", dom)
        self.assertIn("CR238 · Folio 113r (S200)", dom)
        self.assertIn("assets/thumbs/S200.jpg", dom)
        self.assertIn("assets/mini_crops/", dom)
        self.assertIn("[T1 PROVEN]", dom)
        self.assertIn("Step 1", dom)
        self.assertIn("How Do We Know This Is True?", dom)
        self.assertIn("0/100 Fake Keys Pass", dom)

        for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', dom)):
            if not img_src:
                continue
            p = (ATLAS_DIR / img_src).resolve()
            self.assertTrue(p.exists() and p.stat().st_size > 0, f"Broken <img> in translations.html: {img_src}")

        # 2. Scholarly Interlinear Mode on Flagship CR238 -> G01-G21 glyph sprites + PEEL badges
        res_il = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", base_uri + "#recipe=CR238&view=interlinear"],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_il.returncode, 0, f"Chrome --dump-dom interlinear CR238 failed: {res_il.stderr}")
        dom_il = res_il.stdout
        self.assertIn('data-reading-mode="interlinear"', dom_il)
        self.assertIn("PEEL", dom_il)
        glyph_imgs = re.findall(r"assets/glyphs_v3/G\d{2}\.png", dom_il)
        self.assertGreaterEqual(len(glyph_imgs), 80, f"Expected >=80 glyph sprites on CR238 interlinear, got {len(glyph_imgs)}")

        # 3. Switchboard S158 in Scholarly Interlinear Mode -> ALL 28 paragraphs uncapped!
        res_sb = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", base_uri + "#folio=S158&view=interlinear"],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_sb.returncode, 0, f"Chrome --dump-dom #folio=S158 failed: {res_sb.stderr}")
        dom_sb = res_sb.stdout
        self.assertIn("(S158)", dom_sb)
        self.assertIn("assets/thumbs/S158.jpg", dom_sb)
        para_cards = re.findall(r'class="para-card"', dom_sb)
        self.assertEqual(len(para_cards), 28, f"Expected all 28 paragraphs on S158, got {len(para_cards)}")

        # 4. Act I Botanical S004 in Pictorial Mode -> inline mini-crops & step cards
        res_b = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", base_uri + "#folio=S004"],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_b.returncode, 0, f"Chrome --dump-dom #folio=S004 failed: {res_b.stderr}")
        dom_b = res_b.stdout
        self.assertIn("Folio 1r (S004)", dom_b)
        self.assertIn("Act I Botanicals", dom_b)
        self.assertIn("assets/mini_crops/", dom_b)

        # 5. Phase 17 Live Key-Tester Sandbox & 12-Page Preprint Link
        res_kt = subprocess.run(
            [str(CHROME_BIN), "--headless=new", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", base_uri + "#recipe=CR238&testkey=eha:CAT_THERMAL,tha:CAT_BOIL,ef:CAT_WHEEL"],
            capture_output=True, text=True, timeout=45,
        )
        self.assertEqual(res_kt.returncode, 0, f"Chrome --dump-dom Live Key-Tester failed: {res_kt.stderr}")
        dom_kt = res_kt.stdout
        self.assertIn("Test Your Own Key", dom_kt)
        self.assertIn("12-Page Preprint PDF", dom_kt)
        self.assertIn('data-user-hypotheses="3"', dom_kt)
        self.assertEqual(dom_kt.count('class="kt-stem-card'), 25)
        self.assertIn("[T1 PROVEN]", dom_kt)
        self.assertIn("[USER HYPOTHESIS:", dom_kt)

    def test_05_atlas_and_current_findings_cta_and_click_ux(self) -> None:
        atlas_txt = ATLAS_HTML.read_text(encoding="utf-8")
        cf_txt = CURRENT_FINDINGS_HTML.read_text(encoding="utf-8")

        for name, txt in (("atlas/index.html", atlas_txt), ("atlas/current_findings.html", cf_txt)):
            self.assertIn("translations.html", txt, f"Missing translations.html link in {name}")
            self.assertIn("Open 205-Page Reader v4", txt, f"Missing v18 Reader v4 CTA text in {name}")
            self.assertIn("FINAL_RESEARCH_PAPER_V18.pdf", txt, f"Missing Final Paper PDF link in {name}")

        for needle in (
            "bDrawer.scrollIntoView",
            "flashBalneoDrawer",
            "Read Full Folio →",
            "Show All ${allParas.length} Paragraphs",
            "translations.html#folio=${f.scan_id}",
        ):
            self.assertIn(needle, atlas_txt, f"Missing Panel 1 click-UX feature '{needle}' in atlas/index.html")


if __name__ == "__main__":
    unittest.main()
