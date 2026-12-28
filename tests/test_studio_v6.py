#!/usr/bin/env python3
"""Verification suite for Offline Observatory v6 (Phase 6 Studio), FINDINGS.md §10, and Capstone navigation."""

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
ATLAS_DIR = REPO_ROOT / "atlas"
ATLAS_HTML = ATLAS_DIR / "index.html"
V6_DATA = REPO_ROOT / "data" / "v6"
V6_PLATES_SRC = V6_DATA / "plates"
V6_PLATES_DST = ATLAS_DIR / "assets" / "plates" / "v6"
GLYPHS_V3_DST = ATLAS_DIR / "assets" / "glyphs_v3"
FINDINGS_MD = REPO_ROOT / "FINDINGS.md"
CAPSTONE_MD = REPO_ROOT / "THE_MANUSCRIPT_STORY_AND_FINAL_CONCLUSION.md"
BUILD_SCRIPT = REPO_ROOT / "src" / "build_atlas.py"
NODE_BIN_NVM = Path("/Users/sebastienbernard/.nvm/versions/node/v22.23.4/bin/node")
CHROME_BIN = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


ALL_18_TAB_IDS = (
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


class TestObservatoryV6Studio(unittest.TestCase):
    def _load_payload(self) -> tuple[str, dict]:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        m = re.search(r'<script\s+id="atlas-data"\s+type="application/json">(.*?)</script>', html_text, re.DOTALL)
        self.assertIsNotNone(m, "Embedded atlas-data JSON script block not found")
        raw = m.group(1).replace(r"<\/", "</").replace(r"<\!--", "<!--")
        return html_text, json.loads(raw)

    def test_01_all_18_tabs_present_and_zero_drop(self) -> None:
        html_text, payload = self._load_payload()
        for ver in ("Codex Observatory v6", "Codex Observatory v5", "Codex Observatory v4", "Codex Observatory v3"):
            self.assertIn(ver, html_text, f"Missing title/subtitle marker: {ver}")

        nav_buttons = re.findall(r'<button[^>]+data-tab="([^"]+)"', html_text)
        self.assertGreaterEqual(len(nav_buttons), 18, f"Expected >= 18 tab buttons in #tab-nav, got {len(nav_buttons)}: {nav_buttons}")

        sections = re.findall(r'<section\s+id="(tab-[^"]+)"\s+class="tab-panel(?:\s+active)?"', html_text)
        self.assertGreaterEqual(len(sections), 18, f"Expected >= 18 tab-panel sections, got {len(sections)}: {sections}")
        for tab_id in ALL_18_TAB_IDS:
            self.assertIn(tab_id, sections, f"Missing tab panel {tab_id}")

        self.assertIn("v6", payload, "Missing v6 top-level payload")
        self.assertTrue(payload["v6"]["ready"], "v6 payload must be ready=True")

    def test_02_v6_desk_chart_payload_parity_and_interactive_grid(self) -> None:
        _, payload = self._load_payload()
        dc_src = json.loads((V6_DATA / "desk_chart.json").read_text(encoding="utf-8"))
        dc = payload["v6"]["desk_chart"]

        self.assertEqual(dc["metadata"]["n_corpus_tokens"], 36_002)
        self.assertEqual(dc["metadata"]["n_unique_4d_tuples"], 7_768)
        self.assertEqual(dc["metadata"]["n_labels_v4_records"], 1_079)
        self.assertEqual(dc["metadata"]["n_verified_boolean_exclusions"], 438)

        ig = dc["interactive_grid"]
        self.assertEqual(ig["n_rows"], 36)
        self.assertEqual(ig["n_cols"], 36)
        self.assertEqual(len(ig["row_headers"]), 36)
        self.assertEqual(len(ig["col_headers"]), 36)
        self.assertEqual(len(ig["cells"]), 36)
        self.assertTrue(all(len(r) == 36 for r in ig["cells"]))
        self.assertGreaterEqual(len(ig["compose_examples"]), 100)

        bae = dc["boolean_axiom_explanation"]
        self.assertEqual(len(bae["all_438_axioms"]), 438)
        self.assertEqual(
            bae["summary"]["strict_zero_path_coupled_abc_count"],
            dc_src["boolean_axiom_explanation"]["summary"]["strict_zero_path_coupled_abc_count"],
        )
        self.assertEqual(payload["v6"]["headline"]["chart_mdl_rects"], 18)

        perm_tests = dc["permutation_null_tests"]["tests"]
        self.assertEqual(len(perm_tests), 8)
        for pt in perm_tests:
            self.assertLess(float(pt["q_bh"]), 0.05)

    def test_03_v6_switchboard_85_86_payload_parity(self) -> None:
        _, payload = self._load_payload()
        sb_src = json.loads((V6_DATA / "switchboard_85_86.json").read_text(encoding="utf-8"))
        sb = payload["v6"]["switchboard"]

        zones = sb["zones"]
        self.assertEqual(len(zones), 24)
        spheres = [z for z in zones if z["scan_id"] == "S159" and z["short_id"].startswith("R")]
        self.assertEqual(sorted(z["short_id"] for z in spheres), [f"R{i}" for i in range(1, 10)])
        self.assertTrue(all(z["total_token_count"] > 0 for z in spheres))

        tot = sb["accounting_ledger"]["totals"]
        self.assertEqual(tot["assigned_corpus_words"], 1_065)
        self.assertEqual(tot["assigned_labels"], 62)
        self.assertTrue(tot["hundred_percent_accounted"])
        self.assertEqual(len(sb["individual_conduits"]), 11)
        self.assertEqual(
            sb["codex_hub_reach"]["foldout_union_core_p005_external_count"],
            sb_src["codex_hub_reach"]["foldout_union_core_p005_external_count"],
        )
        for key in (
            "omnibus_register_heterogeneity",
            "omnibus_act6_routing_specialization",
            "s158_upright_vs_s159_spheres_register_inversion",
        ):
            self.assertLess(float(sb["permutation_tests"][key]["q_fdr"]), 0.05)

    def test_04_v6_genre_comparison_payload_parity(self) -> None:
        _, payload = self._load_payload()
        gc_src = json.loads((V6_DATA / "genre_comparison.json").read_text(encoding="utf-8"))
        gc = payload["v6"]["genre"]

        self.assertIn("T3", gc["metadata"]["epistemic_tier"])
        self.assertEqual(len(gc["features"]), 18)
        self.assertEqual(len(gc["genres"]), 7)
        self.assertEqual(len(gc["genre_scorecard"]), 7)
        self.assertEqual(gc["headline_summary"]["winning_genre_id"], "G7")
        self.assertAlmostEqual(
            gc["headline_summary"]["winner_jaccard"],
            gc_src["headline_summary"]["winner_jaccard"],
            places=4,
        )
        self.assertEqual(
            gc["monte_carlo_robustness"]["gaussian_prior_jitter_pm015"]["winner_win_rate_pct"],
            100.0,
        )
        self.assertEqual(len(gc["leave_one_act_out_sensitivity"]), 8)
        self.assertTrue(all(ab["winner_genre_id"] == "G7" for ab in gc["leave_one_act_out_sensitivity"]))

    def test_05_v6_interactive_js_state_objects_and_node_syntax(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        scripts = re.findall(r'<script(?![^>]*type="application/json")[^>]*>(.*?)</script>', html_text, re.S)
        self.assertGreaterEqual(len(scripts), 1)
        js_code = scripts[-1]

        for required_symbol in (
            "renderV6ChartStudio",
            "renderV6SwitchboardStudio",
            "window.__v6ChartState",
            "window.__v6SwitchboardState",
            "Scribe Grille Overlay:",
            "Line-Position Cursor:",
            "Register Mode:",
            "Compose Word & Line from the Scribal Workshop Desk Chart",
            "Interactive 85–86 Master Switchboard Explorer",
            "Controlled ~1450–1520 7-Genre Architectural Scorecard [T3]",
        ):
            self.assertIn(required_symbol, js_code, f"Missing interactive v6 JS symbol/UI label: {required_symbol}")

        node_bin = str(NODE_BIN_NVM) if NODE_BIN_NVM.exists() else (shutil.which("node") or "node")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tmp_js = Path(tf.name)
        try:
            res = subprocess.run([node_bin, "--check", str(tmp_js)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed: {res.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    def test_06_v6_plates_and_glyph_sprites_packaged_and_resolved(self) -> None:
        src_plates = sorted(p.name for p in V6_PLATES_SRC.glob("*.png"))
        expected_v6_plates = [
            "chart_printable_key_sheet.png",
            "chart_scribe_overlays_Q0_Q1_Q2.png",
            "chart_seriation_blocks.png",
            "foldout85_five_act_switchboard_matrix.png",
            "foldout85_nine_spheres_routing_map.png",
            "foldout85_s158_panel_orientations.png",
            "genre_feature_matrix_scorecard.png",
            "genre_five_act_parallel_architecture.png",
        ]
        self.assertEqual(src_plates, expected_v6_plates)
        for name in expected_v6_plates:
            dst = V6_PLATES_DST / name
            self.assertTrue(dst.exists(), f"Missing copied v6 plate: {dst}")
            self.assertGreater(dst.stat().st_size, 50_000)

        for idx in range(1, 22):
            g_png = GLYPHS_V3_DST / f"G{idx:02d}.png"
            self.assertTrue(g_png.exists(), f"Missing glyph sprite: {g_png}")

        html_text, payload = self._load_payload()
        v6_refs = payload["plates"].get("v6") or []
        self.assertEqual(len(v6_refs), 8)
        for ref in v6_refs:
            self.assertTrue((ATLAS_DIR / ref["path"]).exists(), f"Broken v6 plate ref: {ref['path']}")

        attr_assets = set(re.findall(r'(?:src|href)=["\'](assets/[^"\']+)["\']', html_text))
        for rel in attr_assets:
            self.assertTrue((ATLAS_DIR / rel).exists(), f"Broken HTML asset ref: {rel}")

    def test_07_monograph_offline_launch_links_resolve(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        for rel_href in ("../MANUSCRIPT_MONOGRAPH.pdf", "../monograph/MANUSCRIPT_MONOGRAPH.html"):
            self.assertIn(f'href="{rel_href}"', html_text, f"Missing offline monograph link {rel_href}")
            resolved = (ATLAS_DIR / rel_href).resolve()
            self.assertTrue(resolved.exists(), f"Monograph target missing on disk: {resolved}")
            self.assertGreater(resolved.stat().st_size, 10_000, f"Monograph target unexpectedly small: {resolved}")

    def test_08_offline_quarantine_zero_external_urls_and_fetch(self) -> None:
        html_text = ATLAS_HTML.read_text(encoding="utf-8")
        url_hits = re.findall(
            r"(?:https?://[^\s\"'<>)]+|//(?:cdn|fonts|unpkg|jsdelivr|cdnjs)[^\s\"'<>)]+)",
            html_text,
            re.IGNORECASE,
        )
        disallowed = [u for u in url_hits if u.lower() != "http://www.w3.org/2000/svg"]
        self.assertEqual(disallowed, [], f"Disallowed external URLs found: {disallowed[:5]}")
        self.assertNotIn("fetch(", html_text)
        self.assertNotIn("XMLHttpRequest", html_text)

    def test_09_findings_section10_and_capstone_navigation_banner(self) -> None:
        findings = FINDINGS_MD.read_text(encoding="utf-8")
        for sec in (
            "## 1. Corpus",
            "## 2. Verified",
            "## 3. Falsified",
            "## 4. Full",
            "## 5. Empirical",
            "## 6. Phase 2",
            "## 7. Phase 3",
            "## 8. Phase 4",
            "## 9. Phase 5",
            "## 10. Phase 6 — Workshop Desk Chart, 85-86 Master Switchboard, Historical Genre Match & Monograph",
        ):
            self.assertIn(sec, findings, f"Missing '{sec}' in FINDINGS.md")
        for metric in ("1,671.1", "364 / 438", "83.11%", "1,065 / 1,065", "97.22%", "MANUSCRIPT_MONOGRAPH.pdf"):
            self.assertIn(metric, findings, f"Missing Phase 6 metric/link '{metric}' in FINDINGS.md §10")

        cap_top = CAPSTONE_MD.read_text(encoding="utf-8")[:1800]
        for doc_link in (
            "MANUSCRIPT_MONOGRAPH.pdf",
            "SCRIBAL_WORKSHOP_DESK_CHART.md",
            "MASTER_SWITCHBOARD_85_86.md",
            "HISTORICAL_WORKSHOP_CONTEXT.md",
        ):
            self.assertIn(doc_link, cap_top, f"Missing '{doc_link}' in Capstone top Phase 6 banner")

    def test_10_zero_external_knowledge_and_eva_leakage(self) -> None:
        patterns = _forbidden_patterns()
        eva_tokens = [
            ("eva_tok_1", re.compile(r"\b" + "".join(["che", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_2", re.compile(r"\b" + "".join(["she", "dy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_3", re.compile(r"\b" + "".join(["qok", "eedy"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_4", re.compile(r"\b" + "".join(["dai", "in"]) + r"\b", re.IGNORECASE)),
            ("eva_tok_5", re.compile(r"\b" + "".join(["qok", "ain"]) + r"\b", re.IGNORECASE)),
        ]
        all_pats = patterns + eva_tokens
        violations: list[str] = []
        for path in (ATLAS_HTML, FINDINGS_MD, CAPSTONE_MD, BUILD_SCRIPT):
            text = path.read_text(encoding="utf-8")
            for label, pat in all_pats:
                hit = pat.search(text)
                if hit:
                    violations.append(f"{path.name}: {label} matched '{hit.group(0)}'")
        self.assertEqual(violations, [], f"Zero-reference / EVA leakage detected: {violations}")

    def test_11_headless_chrome_rendered_dom_all_18_tabs_populated(self) -> None:
        self.assertTrue(CHROME_BIN.exists(), f"Missing Google Chrome binary at {CHROME_BIN}")
        res = subprocess.run(
            [
                str(CHROME_BIN),
                "--headless=new",
                "--disable-gpu",
                "--virtual-time-budget=5000",
                "--dump-dom",
                ATLAS_HTML.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=45,
        )
        self.assertEqual(res.returncode, 0, f"Headless Chrome --dump-dom failed: {res.stderr}")
        dom = res.stdout

        self.assertIn('data-render-errors="0"', dom, "Observatory startup reported non-zero JS render errors")
        m_tabs = re.search(r'data-tabs-rendered="(\d+)"', dom)
        self.assertIsNotNone(m_tabs, "Missing data-tabs-rendered attribute on <body>")
        self.assertGreaterEqual(int(m_tabs.group(1)), 18, f"Expected >= 18 tabs rendered, got {m_tabs.group(1)}")

        sections = {
            m.group(1): m.group(2)
            for m in re.finditer(
                r'<section\b[^>]*\bid="(tab-[^"]+)"[^>]*>(.*?)</section>',
                dom,
                re.DOTALL,
            )
        }
        self.assertTrue(set(ALL_18_TAB_IDS).issubset(set(sections.keys())), f"Missing Phase 1-6 tabs: {set(ALL_18_TAB_IDS) - set(sections.keys())}")

        for tab_id in ALL_18_TAB_IDS:
            body = sections[tab_id]
            self.assertGreater(
                len(body),
                1500,
                f"Rendered section {tab_id} is unexpectedly short ({len(body)} chars)",
            )
            card_count = len(re.findall(r'class="[^"]*\bcard\b', body))
            self.assertGreaterEqual(card_count, 1, f"Rendered section {tab_id} contains zero .card elements")
            self.assertNotIn("Awaiting", body, f"Rendered section {tab_id} still contains an 'Awaiting' placeholder")
            self.assertNotIn("datasets not found", body, f"Rendered section {tab_id} shows missing dataset fallback")
            self.assertNotIn("Render error in ", body, f"Rendered section {tab_id} caught an internal JS render error")

            tbodies = re.findall(r"<tbody[^>]*>(.*?)</tbody>", body, re.DOTALL)
            for idx, tb in enumerate(tbodies):
                self.assertGreater(
                    tb.count("<tr"),
                    0,
                    f"Rendered section {tab_id} table tbody #{idx} has 0 rows",
                )

            for img_src in set(re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', body)):
                img_path = (ATLAS_DIR / img_src).resolve()
                self.assertTrue(img_path.exists(), f"Missing rendered <img> asset in {tab_id}: {img_src}")
                self.assertGreater(img_path.stat().st_size, 0, f"Empty rendered <img> asset in {tab_id}: {img_src}")


if __name__ == "__main__":
    unittest.main()
