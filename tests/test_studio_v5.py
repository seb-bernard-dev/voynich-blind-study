#!/usr/bin/env python3
"""Verification suite for Observatory v5 (Phase 5 Studio), THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md, and docs."""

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
V5_DATA = REPO_ROOT / "data" / "v5"
V5_PLATES_SRC = V5_DATA / "plates"
V5_PLATES_DST = ATLAS_DIR / "assets" / "plates" / "v5"
CAPSTONE_MD = REPO_ROOT / "docs/phase_notes/THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md"
FINDINGS_MD = REPO_ROOT / "docs/phase_notes/FINDINGS.md"
NEW_LOGIC_MD = REPO_ROOT / "docs/phase_notes/NEW_LOGIC_AND_CRYPTANALYSIS.md"
GUIDE_MD = REPO_ROOT / "docs/phase_notes/USABLE_DECIPHERMENT_GUIDE.md"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_atlas.py"


class TestObservatoryV5Studio(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_v5_tabs_default_active_and_phase14_preserved(self) -> None:
        html_text, payload = self._load_payload()
        self.assertIn("Codex Observatory v5", html_text)
        self.assertIn("Codex Observatory v4", html_text)
        self.assertIn("Codex Observatory v3", html_text)
        self.assertIn('<section id="tab-current-findings" class="tab-panel active">', html_text)
        self.assertIn('id="tab-v5-story"', html_text)
        self.assertIn('id="tab-v5-twin"', html_text)
        for tab_id in (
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
        ):
            self.assertIn(f'id="{tab_id}"', html_text, f"Missing panel {tab_id}")
        self.assertIn("v5", payload, "Missing v5 top-level payload")
        self.assertTrue(payload["v5"]["ready"], "v5 payload must be ready=True")

    def test_v5_payload_parity_and_browser_generator_weights(self) -> None:
        _, payload = self._load_payload()
        v5 = payload["v5"]
        sn = json.loads((V5_DATA / "story_network.json").read_text(encoding="utf-8"))
        nar = json.loads((V5_DATA / "five_act_narrative.json").read_text(encoding="utf-8"))
        tw = json.loads((V5_DATA / "digital_twin.json").read_text(encoding="utf-8"))

        # Story network parity
        self.assertEqual(len(v5["story"]["story_pathways"]), 12)
        self.assertEqual(
            v5["story"]["headline_summary"]["hub_rank_1"]["scan_id"],
            sn["headline_summary"]["hub_rank_1"]["scan_id"],
        )
        self.assertEqual(v5["story"]["headline_summary"]["hub_rank_1"]["scan_id"], "S158")
        self.assertEqual(v5["story"]["headline_summary"]["s159_foldout_rank"], 21)
        self.assertEqual(len(v5["narrative"]["acts"]), len(nar["acts"]))
        self.assertEqual(len(v5["narrative"]["acts"]), 5)
        self.assertEqual(len(v5["narrative"]["storyboard_cards"]), 12)
        self.assertEqual(len(v5["narrative"]["s159_hub"]["spheres"]), 9)

        # Digital Twin & 1,000-twin payload parity
        t2_src = tw["twelve_invariant_benchmark"]["models"]["Twin2_LineResetSlotGridTwin"]
        t2_dst = v5["twin"]["twelve_invariant_benchmark"]["models"]["Twin2_LineResetSlotGridTwin"]
        self.assertAlmostEqual(t2_dst["rms_z_scale"], t2_src["rms_z_scale"], places=4)
        self.assertLess(t2_dst["rms_z_scale"], 1.2)
        self.assertEqual(v5["twin"]["semantic_payload_1000_twins"]["n_sig_fdr_005_twin"], 4)
        self.assertEqual(v5["twin"]["semantic_payload_1000_twins"]["n_sig_fdr_005_rq_shuf"], 4)
        self.assertEqual(len(v5["twin"]["semantic_payload_1000_twins"]["metrics"]), 5)

        # Browser generator weights compact and valid for offline JS synthesis
        bw = v5["twin"]["browser_generator_weights"]
        bw_bytes = len(json.dumps(bw).encode("utf-8"))
        self.assertLess(bw_bytes, 120_000)
        for key in ("regime_labels", "act_labels", "slot_marginals", "top_boolean_exclusions", "regime_pools", "act_pools"):
            self.assertIn(key, bw, f"Missing browser_generator_weights.{key}")
        self.assertEqual(len(bw["slot_marginals"]), 5)
        self.assertEqual(len(bw["top_boolean_exclusions"]), 40)

    def test_v5_plates_packaged_and_resolved(self) -> None:
        src_plates = sorted(p.name for p in V5_PLATES_SRC.glob("*.png"))
        self.assertEqual(len(src_plates), 10, f"Expected 10 v5 plates, found {len(src_plates)}: {src_plates}")
        for name in src_plates:
            dst = V5_PLATES_DST / name
            self.assertTrue(dst.exists(), f"Missing copied v5 plate: {dst}")
            self.assertGreater(dst.stat().st_size, 50_000)

        _, payload = self._load_payload()
        v5_refs = payload["plates"].get("v5") or []
        self.assertEqual(len(v5_refs), 10)
        for ref in v5_refs:
            self.assertTrue((ATLAS_DIR / ref["path"]).exists(), f"Broken v5 plate ref: {ref['path']}")

    def test_offline_quarantine_and_js_syntax(self) -> None:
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

    def test_capstone_volume_and_phase5_doc_banners(self) -> None:
        self.assertTrue(CAPSTONE_MD.exists(), "Missing THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md")
        cap = CAPSTONE_MD.read_text(encoding="utf-8")
        for needle in (
            "## Chapter 1",
            "## Chapter 2",
            "## Chapter 3",
            "## Chapter 4",
            "## Chapter 5",
            "0.316",
            "17.739",
            "0.0263",
            "1,602.0",
            "99.9%",
            "0.9986",
            "335",
            "0.5622",
            "S158",
            "S159",
            "12,077",
            "P01",
            "P12",
            "Q0",
            "Q1",
            "Q2",
            "[T1/T2]",
            "[T3]",
        ):
            self.assertIn(needle, cap, f"Missing '{needle}' in THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md")

        findings = FINDINGS_MD.read_text(encoding="utf-8")
        for needle in ("## 6. Phase 2", "## 7. Phase 3", "## 8. Phase 4", "## 9. Phase 5", "THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md"):
            self.assertIn(needle, findings, f"Missing '{needle}' in FINDINGS.md")

        self.assertIn("Phase 5 Grand Conclusion Available", NEW_LOGIC_MD.read_text(encoding="utf-8")[:1200])
        guide_top = GUIDE_MD.read_text(encoding="utf-8")[:1000]
        self.assertIn("Phase 5 Capstone Available", guide_top)
        self.assertIn("Phase 4 Update Available", guide_top)
        self.assertIn("NEW_LOGIC_AND_CRYPTANALYSIS.md", guide_top)

    def test_zero_external_knowledge_leakage_across_v5_studio(self) -> None:
        patterns = _forbidden_patterns()
        violations: list[str] = []
        for path in (ATLAS_HTML, CAPSTONE_MD, FINDINGS_MD, NEW_LOGIC_MD, GUIDE_MD, BUILD_SCRIPT):
            text = path.read_text(encoding="utf-8")
            for label, pat in patterns:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Tabula rasa leakage detected: {violations}")


if __name__ == "__main__":
    unittest.main()
