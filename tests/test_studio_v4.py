#!/usr/bin/env python3
"""Verification suite for Observatory v4 (Phase 4 Studio), NEW_LOGIC_AND_CRYPTANALYSIS.md, and docs."""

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
V4_DATA = REPO_ROOT / "data" / "v4"
V4_PLATES_SRC = V4_DATA / "plates"
V4_PLATES_DST = ATLAS_DIR / "assets" / "plates" / "v4"
V4_WORDS_DST = ATLAS_DIR / "assets" / "words_v4"
NEW_LOGIC_MD = REPO_ROOT / "docs/phase_notes/NEW_LOGIC_AND_CRYPTANALYSIS.md"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
GUIDE_MD = REPO_ROOT / "docs/phase_notes/USABLE_DECIPHERMENT_GUIDE.md"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_atlas.py"


class TestObservatoryV4Studio(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_v4_studio_tabs_and_preserved_phase123_views(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v4", html_text)
        self.assertIn("Codex Observatory v3", html_text)
        for tab_id in (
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
        ):
            self.assertIn(f'id="{tab_id}"', html_text, f"Missing panel {tab_id}")
        self.assertIn("v4", payload, "Missing v4 top-level payload")
        self.assertTrue(payload["v4"]["ready"], "v4 payload must be ready=True")

    def test_v4_payload_parity_with_verified_data(self) -> None:
        _, payload = self._load_payload()
        v4 = payload["v4"]
        vl = json.loads((V4_DATA / "visual_lexicon.json").read_text(encoding="utf-8"))
        tm = json.loads((V4_DATA / "transducer_models.json").read_text(encoding="utf-8"))
        vv = json.loads((V4_DATA / "volvelle_results.json").read_text(encoding="utf-8"))
        fl = json.loads((V4_DATA / "formal_logic.json").read_text(encoding="utf-8"))
        cc = json.loads((V4_DATA / "cipher_crib_results.json").read_text(encoding="utf-8"))

        # Stream pool exact 205-scan / 36,002-token parity
        self.assertEqual(len(v4["stream_pages"]), 205)
        total_stream_toks = sum(pg["n"] for pg in v4["stream_pages"].values())
        self.assertEqual(total_stream_toks, 36_002)

        # Denoiser parity
        self.assertEqual(v4["headline"]["v4_types"], vl["metrics"]["v4"]["unique_types"])
        self.assertEqual(v4["headline"]["v3_types"], vl["metrics"]["v3"]["unique_types"])
        self.assertEqual(len(v4["denoiser"]["prototypes"]), 24)

        # Transducer / Kasiski parity
        self.assertEqual(len(v4["transducer"]["regime_pairs"]), 10)
        for p in v4["transducer"]["regime_pairs"]:
            self.assertLess(float(p["q_core_vs_rand"]), 0.05)
        self.assertEqual(
            v4["transducer"]["kasiski_summary"]["core_3gram_cross_page"],
            tm["kasiski_discovery"]["summary_counts"]["core_3gram_cross_page"],
        )

        # Volvelle exact clean null
        self.assertEqual(v4["volvelle"]["t1_n_sig"], vv["test1_volvelle_alignment"]["n_significant_q05"])
        self.assertEqual(v4["volvelle"]["t2_n_sig"], vv["test2_angular_transitions"]["n_significant_q05"])
        self.assertEqual(v4["volvelle"]["t3_n_sig"], vv["test3_sector_paragraph_mapping"]["n_significant_q05"])
        self.assertEqual(v4["headline"]["volvelle_sig"], 0)
        self.assertGreaterEqual(len(v4["volvelle"]["wheels"]), 5)

        # Formal logic parity
        self.assertEqual(
            v4["logic"]["n_exclusions"],
            fl["coordinate_tensor"]["boolean_exclusions"]["n_verified_axioms"],
        )
        self.assertEqual(
            v4["logic"]["n_raw_control"],
            fl["coordinate_tensor"]["disjoint_raw_position_control"]["n_verified_axioms"],
        )
        self.assertEqual(len(v4["logic"]["trs_rules"]), 24)

        # Cipher & crib parity
        self.assertEqual(
            v4["cipher"]["streams"]["raw_corpus"]["masked_winner"],
            cc["streams"]["raw_corpus"]["masked_topology_winner"],
        )
        self.assertEqual(
            v4["cipher"]["streams"]["dedrifted_stream"]["masked_winner"],
            cc["streams"]["dedrifted_stream"]["masked_topology_winner"],
        )
        self.assertEqual(v4["cipher"]["streams"]["raw_corpus"]["masked_winner"], "STATEFUL_SLOT_GRID")
        self.assertEqual(v4["cipher"]["streams"]["dedrifted_stream"]["masked_winner"], "STATEFUL_SLOT_GRID")

    def test_v4_plates_and_word_sprites_packaged(self) -> None:
        src_plates = sorted(p.name for p in V4_PLATES_SRC.glob("*.png"))
        self.assertEqual(len(src_plates), 11, f"Expected 11 v4 plates, found {len(src_plates)}: {src_plates}")
        for name in src_plates:
            dst = V4_PLATES_DST / name
            self.assertTrue(dst.exists(), f"Missing copied v4 plate: {dst}")
            self.assertGreater(dst.stat().st_size, 10_000)

        _, payload = self._load_payload()
        for p in payload["v4"]["denoiser"]["prototypes"]:
            srel = p.get("sprite_rel")
            self.assertTrue(srel, f"Missing sprite_rel for {p.get('vw_id')}")
            self.assertTrue((ATLAS_DIR / srel).exists(), f"Missing word centroid sprite: {srel}")
        self.assertEqual(len(list(V4_WORDS_DST.glob("*.png"))), 24)

    def test_inline_js_syntax_and_offline_quarantine(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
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

    def test_phase4_docs_complete_and_banners_present(self) -> None:
        self.assertTrue(NEW_LOGIC_MD.exists(), "Missing NEW_LOGIC_AND_CRYPTANALYSIS.md")
        nl = NEW_LOGIC_MD.read_text(encoding="utf-8")
        for needle in (
            "## Part 1:",
            "## Part 2:",
            "## Part 3:",
            "## Part 4:",
            "## Part 5:",
            "9,961",
            "7,996",
            "14.5059",
            "15.7749",
            "0 / 315",
            "438",
            "246",
            "52.75",
            "STATEFUL_SLOT_GRID",
            "4.1595",
            "4.2830",
            "0.2500",
        ):
            self.assertIn(needle, nl, f"Missing '{needle}' in NEW_LOGIC_AND_CRYPTANALYSIS.md")

        findings = FINDINGS_MD.read_text(encoding="utf-8")
        for needle in ("## 6. Phase 2", "## 7. Phase 3", "## 8. Phase 4", "NEW_LOGIC_AND_CRYPTANALYSIS.md"):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md")

        guide_top = GUIDE_MD.read_text(encoding="utf-8")[:1000]
        self.assertIn("Phase 4 Update Available", guide_top)
        self.assertIn("NEW_LOGIC_AND_CRYPTANALYSIS.md", guide_top)

    def test_zero_external_knowledge_leakage_across_v4_studio(self) -> None:
        patterns = _forbidden_patterns()
        violations: list[str] = []
        for path in (ATLAS_HTML, NEW_LOGIC_MD, FINDINGS_MD, GUIDE_MD, BUILD_SCRIPT):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Tabula rasa leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
