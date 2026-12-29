#!/usr/bin/env python3
"""Verification suite for Observatory v3 (Phase 3 Studio), master synthesis, and doc banners."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_atlas import _forbidden_patterns

REPO_ROOT = Path(__file__).resolve().parent.parent
ATLAS_HTML = REPO_ROOT / "web" / "atlas" / "index.html"
ATLAS_DIR = REPO_ROOT / "web" / "atlas"
V3_PLATES_SRC = REPO_ROOT / "data" / "v3" / "plates"
V3_PLATES_DST = ATLAS_DIR / "assets" / "plates" / "v3"
V3_GLYPHS_DST = ATLAS_DIR / "assets" / "glyphs_v3"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
GRAMMAR_MD = REPO_ROOT / "docs/phase_notes/GRAMMAR_AND_LEXICON.md"
READINGS_MD = REPO_ROOT / "docs/phase_notes/DECODED_READINGS.md"
GUIDE_MD = REPO_ROOT / "docs/phase_notes/USABLE_DECIPHERMENT_GUIDE.md"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_atlas.py"


class TestObservatoryV3Studio(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_v3_studio_tabs_and_preserved_phase12_views(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v3", html_text)
        for tab_id in (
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
        ):
            self.assertIn(f'id="{tab_id}"', html_text, f"Missing panel {tab_id}")
        self.assertIn("v3", payload, "Missing v3 top-level payload")
        # Ensure no raw JSON dump in S207 forensics card
        self.assertNotIn("JSON.stringify(sf)", html_text)

    def test_v3_payload_matches_verified_data(self) -> None:
        _, payload = self._load_payload()
        v3 = payload["v3"]
        gs = json.loads((REPO_ROOT / "data" / "v3" / "grounded_semantics_v3.json").read_text(encoding="utf-8"))
        cg = json.loads((REPO_ROOT / "data" / "v3" / "cross_index_graph.json").read_text(encoding="utf-8"))
        lbl = json.loads((REPO_ROOT / "data" / "v3" / "labels_v3.json").read_text(encoding="utf-8"))
        op = json.loads((REPO_ROOT / "data" / "v3" / "operational_readings.json").read_text(encoding="utf-8"))
        gc = json.loads((REPO_ROOT / "data" / "v3" / "glyph_catalog.json").read_text(encoding="utf-8"))

        self.assertEqual(len(v3["glyphs"]), gc["num_graphemes"])
        self.assertEqual(len(v3["labels"]), lbl["metadata"]["total_labels"])
        self.assertGreaterEqual(len(v3["labels"]), 900)
        self.assertEqual(len(v3["dictionary"]), gs["dictionary"]["tier_counts"]["total"])
        self.assertEqual(len(v3["tier1_entries"]), gs["dictionary"]["tier_counts"]["tier_1"])
        # Strict honesty: every Tier-1 entry in embedded payload has BH FDR q < 0.05
        for e in v3["tier1_entries"]:
            self.assertEqual(e["t"], 1)
            self.assertIsNotNone(e["q"])
            self.assertLess(float(e["q"]), 0.05, f"Non-FDR T1 entry in atlas: {e}")

        self.assertEqual(len(v3["graph"]["edges"]), len(cg["edges"]))
        for ed in v3["graph"]["edges"]:
            self.assertTrue(ed["sig_fdr"])
            self.assertLess(float(ed["q"]), 0.05)

        self.assertEqual(len(v3["cards"]), len(op["cards"]))
        self.assertEqual(len(v3["cards"]), 25)
        self.assertEqual(len(v3["pages_clauses"]), 205)

    def test_v3_plates_and_glyph_sprites_packaged(self) -> None:
        src_plates = sorted(p.name for p in V3_PLATES_SRC.glob("*.png"))
        self.assertGreaterEqual(len(src_plates), 15)
        for name in src_plates:
            dst = V3_PLATES_DST / name
            self.assertTrue(dst.exists(), f"Missing copied v3 plate: {dst}")
            self.assertGreater(dst.stat().st_size, 10_000)

        _, payload = self._load_payload()
        for g in payload["v3"]["glyphs"]:
            srel = g.get("sprite_rel")
            self.assertTrue(srel, f"Missing sprite_rel for {g.get('gid')}")
            self.assertTrue((ATLAS_DIR / srel).exists(), f"Missing sprite PNG: {srel}")
        self.assertEqual(len(list(V3_GLYPHS_DST.glob("*.png"))), len(payload["v3"]["glyphs"]))

    def test_inline_js_syntax_and_offline_quarantine(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        # Zero external URLs (allow standard SVG namespace only)
        url_hits = re.findall(r"(?:https?://[^\s\"'<>)]+|//(?:cdn|fonts|unpkg|jsdelivr|cdnjs)[^\s\"'<>)]+)", html_text, re.IGNORECASE)
        disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
        self.assertEqual(disallowed, [], f"Disallowed external URLs: {disallowed[:5]}")
        self.assertNotIn("fetch(", html_text)

        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        self.assertGreaterEqual(len(scripts), 1)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(scripts[-1])
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run(["node", "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_master_docs_updated_and_banners_present(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        for needle in (
            "## 6. Phase 2",
            "## 7. Phase 3",
            "USABLE_DECIPHERMENT_GUIDE.md",
            "36,002",
            "1,079",
            "Tier 1 = 29",
            "S112",
            "S179",
            "S123",
            "S190",
            "S124",
            "S064",
        ):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md")

        for doc in (GRAMMAR_MD, READINGS_MD):
            top = doc.read_text(encoding="utf-8")[:1200]
            self.assertIn("Phase 3 Update Available", top, f"Missing Phase 3 banner in {doc.name}")
            self.assertIn("USABLE_DECIPHERMENT_GUIDE.md", top, f"Missing guide link in {doc.name}")

    def test_zero_external_knowledge_leakage_across_v3_studio(self) -> None:
        patterns = _forbidden_patterns()
        violations: list[str] = []
        for path in (ATLAS_HTML, FINDINGS_MD, GRAMMAR_MD, READINGS_MD, GUIDE_MD, BUILD_SCRIPT):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Tabula rasa leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
